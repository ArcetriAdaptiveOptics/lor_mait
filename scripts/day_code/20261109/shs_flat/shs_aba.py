"""SHS residual of the Fizeau flat (A) vs the SHS flat (B), interleaved A B A B A (6 Nov 2026, log 20261106 §15).
Same SHS setup for both (frozen configuration, exposure and dark as left by the flatten run; checked here): per state
K wave-front maps on one common mask (valid in 5 frames at A, eroded by one lenslet), piston / tip / tilt removed:
map RMS, PtV, own Noll fit Z2-Z22 (aberr_bench.fit_zernikes) and the SHSWorks Zernikes.
usage: python shs_aba.py A=FIZEAU.fits B=SHSFLAT.fits [K]  -> shs_aba_<HHMMSS>.json / .png / .out
The DM is reset to zero at the end (driver): the caller re-holds a flat.
"""
import datetime as dt
import json
import sys
import time
from pathlib import Path

import numpy as np
import yaml

OUT = Path(__file__).resolve().parent; ROOT = OUT.parents[2]
sys.path.insert(0, str(ROOT)); sys.path.insert(0, str(ROOT / "scripts")); sys.path.insert(0, str(OUT.parent / "strehl"))
import aberr_bench as ab  # noqa: E402
from dm_flatten_shs import ShsWavefront, rms  # noqa: E402
from relay_align.lab.devices import AlpaoDM  # noqa: E402

STAMP = dt.datetime.now().strftime("%H%M%S")
args = [x for x in sys.argv[1:] if "=" in x]; K = int(next((x for x in sys.argv[1:] if "=" not in x), 6))
cmds = dict(x.split("=", 1) for x in args); C = {k: ab.load_cmd(ROOT / v) for k, v in cmds.items()}
cfg = yaml.safe_load((ROOT / "lab" / "lab_config.yaml").read_text(encoding="utf-8"))


def p(*a):
    s = " ".join(str(x) for x in a); print(s, flush=True)
    with open(OUT / f"shs_aba_{STAMP}.out", "a") as fh:
        fh.write(s + "\n")


res = {"cmds": cmds, "K": K, "states": []}
dm = AlpaoDM(cfg["devices"]["dm"]); wfs = ShsWavefront(cfg["devices"]["shs"], 1); wfs.max_missing = 0.08
maps = {}
try:
    p("DM:", dm.open()); p("SHS:", wfs.open())
    dm.send(C["A"]); time.sleep(1.0); p("mask:", wfs.set_mask(n=5, erode=1), "points")
    for k, lab in enumerate("ABABA"):
        dm.send(C[lab]); time.sleep(1.0); wfs.acquire_map(1)                 # settle, drop one
        vs, zs, zsw = [], [], []
        for _ in range(K):
            v = wfs.acquire_map(1); vs.append(v); zsw.append(wfs.last_zernikes)
            m = wfs.to_map(v); zs.append(ab.fit_zernikes(m)[0])
        v = np.mean(vs, 0); maps.setdefault(lab, []).append(wfs.to_map(v))
        z = {key: float(np.mean([x[key] for x in zs])) for key in zs[0]}
        st = {"k": k, "cmd": lab, "rms_nm": rms(v), "ptv_nm": float(v.max() - v.min()),
              "rms_each_nm": [rms(x) for x in vs], "noise_nm": float(np.mean([rms(x - v) for x in vs]) * np.sqrt(K / (K - 1))),
              "zernike_own_nm": z, "zernike_shsworks_nm": {key: float(np.mean([x[key] for x in zsw])) for key in zsw[0]}}
        res["states"].append(st)
        p(f"[{k} {lab}] map RMS (PTT removed, mean of {K}) {st['rms_nm']:.1f} nm, PtV {st['ptv_nm']:.0f} nm, noise {st['noise_nm']:.1f} nm; "
          + " ".join(f"{key} {val:+.1f}" for key, val in z.items() if 4 <= int(key[1:]) <= 11))
finally:
    wfs.close(); dm.close(); p("DM reset to zero and released")
for lab in "AB":
    r = [s["rms_nm"] for s in res["states"] if s["cmd"] == lab]
    res[f"mean_rms_{lab}"] = float(np.mean(r)); p(f"{lab}: map RMS {np.mean(r):.1f} nm (states {['%.1f' % x for x in r]})")
(OUT / f"shs_aba_{STAMP}.json").write_text(json.dumps(res, indent=1))

import matplotlib; matplotlib.use("Agg"); import matplotlib.pyplot as plt   # noqa: E402
fig, ax = plt.subplots(1, 3, figsize=(15, 4.4))
mA, mB = np.nanmean(maps["A"], 0), np.nanmean(maps["B"], 0); lim = np.nanmax(np.abs(mA))
for a_, m, t in ((ax[0], mA, f"(a) Fizeau flat, {res['mean_rms_A']:.0f} nm RMS"), (ax[1], mB, f"(b) SHS flat, {res['mean_rms_B']:.0f} nm RMS")):
    im = a_.imshow(m, origin="lower", cmap="RdBu_r", vmin=-lim, vmax=lim); a_.set_title(t, loc="left", fontsize=10)
    a_.set_xlabel("lenslet"); a_.set_ylabel("lenslet"); fig.colorbar(im, ax=a_, label="wavefront [nm], piston/tip/tilt removed")
ks = [s["k"] for s in res["states"]]
ax[2].errorbar(ks, [s["rms_nm"] for s in res["states"]], [s["noise_nm"] / np.sqrt(K) for s in res["states"]], fmt="o-", capsize=3)
for s in res["states"]:
    ax[2].annotate(s["cmd"], (s["k"], s["rms_nm"]), textcoords="offset points", xytext=(5, 5))
ax[2].set_xlabel("state in time order"); ax[2].set_ylabel("map RMS [nm]"); ax[2].grid(alpha=.3)
ax[2].set_title(f"(c) A B A B A, mean of {K} maps per state", loc="left", fontsize=10)
fig.tight_layout(); fig.savefig(OUT / f"shs_aba_{STAMP}.png", dpi=90); p("saved", OUT / f"shs_aba_{STAMP}.png")
