"""Known-aberration test of the frozen SHS configuration (A-24, 5 Nov 2026).

The DM holds the Fizeau flat plus +-A of one ZernikeCmd mode (bench/ZernikeCmd.fits, command per metre of modal
wavefront; mode index 3 and 4 = Noll Z4 / Z5 by the opticalib ordering, "guess" in scripts/zernike_shs_crosscheck.py).
For each spot level (exposure 32 ms = golden, and EXP2), interleaved states flat, +A m3, flat, -A m3, flat, +A m4,
flat, -A m4, flat; NB gated frames each, dark per exposure. Response of each state = state mean - mean of the two
neighbouring flats. Judged: (1) the response to +A and -A is antisymmetric (linearity), (2) the response is the same
at the two spot levels (flux independence of a non-zero signal), (3) cross-talk into the other terms.
The DM is taken over from dm_hold (STOP file -> DM to zero, released) and given back to a new dm_hold of the flat at
the end (one hardware owner at a time). Camera exposure restored to golden.
usage: python dm_known.py HOLD_FOLDER [A_nm] [EXP2_us] [NB]
Output: dm_known_<HHMMSS>.json/.out
"""
import datetime as dt
import json
import subprocess
import sys
import time
from pathlib import Path

import numpy as np
import yaml

OUT = Path(__file__).resolve().parent; ROOT = OUT.parents[2]; sys.path.insert(0, str(ROOT)); sys.path.insert(0, str(ROOT / "scripts"))
from dm_hold import load_cmd
from relay_align.lab import shs_golden as sg
from relay_align.lab.devices import AlpaoDM
from relay_align.lab.shs_robust import PF, DialogWatch, ShsLink, noll_nm

HOLD = Path(sys.argv[1]); A = float(sys.argv[2]) if len(sys.argv) > 2 else 150.0
EXP2 = float(sys.argv[3]) if len(sys.argv) > 3 else 22000.0; NB = int(sys.argv[4]) if len(sys.argv) > 4 else 8
FLAT = ROOT / "data" / "20261104" / "20261104_155713_dm_hold" / "flatPosition.fits"
ZK = ("Z4", "Z5", "Z6", "Z7", "Z8", "Z11")
cfg = yaml.safe_load((ROOT / "lab" / "lab_config.yaml").read_text())
g = sg.load(); E0 = g["camera"]["exposure_us"]
stamp = dt.datetime.now().strftime("%H%M%S"); log = []
def p(*a):
    s = " ".join(str(x) for x in a); print(s, flush=True); log.append(s)
flat, _ = load_cmd(FLAT)
from astropy.io import fits
Zc = fits.getdata(ROOT / "bench" / "ZernikeCmd.fits")
p(f"flat {FLAT.name}; ZernikeCmd {Zc.shape}; A {A} nm; exposures {E0:.0f} / {EXP2:.0f} us; NB {NB}")
states = [("flat", None, 0), ("+m3", 3, 1), ("flat", None, 0), ("-m3", 3, -1), ("flat", None, 0),
          ("+m4", 4, 1), ("flat", None, 0), ("-m4", 4, -1), ("flat", None, 0)]
def command(mode, sgn):
    c = flat.copy()
    if mode is not None:
        c = c + sgn * A * 1e-9 * Zc[mode]
    return c
for m in (3, 4):
    c = command(m, 1); p(f"mode {m}: command rms {np.std(A*1e-9*Zc[m]):.4f}, max |flat+cmd| {np.abs(c).max():.3f} (max_cmd {cfg['devices']['dm']['max_cmd']})")

# take over the DM from dm_hold
(HOLD / "STOP").write_text("dm_known.py takes the DM\n")
t0 = time.time()
while "released" not in (HOLD / "run.log").read_text() and time.time() - t0 < 30:
    time.sleep(0.5)
p("dm_hold released:", "released" in (HOLD / "run.log").read_text())
dm = AlpaoDM(cfg["devices"]["dm"]); p(dm.open())
s = ShsLink(timeout_s=120); s.connect(); s.use_items(list(PF))
res = {"A_nm": A, "exposures": [E0, EXP2], "levels": []}
try:
    with DialogWatch() as dw:
        bad = sg.check(s, g)
        if bad:
            raise SystemExit(f"golden differs: {bad}")
        for exp in (E0, EXP2):
            s.set_cam("SHU", round(exp)); s.grab()
            dm.send(flat); time.sleep(1.0)
            sg.take_dark(s, cfg["devices"]["shutter"]["serial"]); s.grab()
            lev = {"exposure_us": exp, "states": []}
            for name, mode, sgn in states:
                dm.send(command(mode, sgn)); time.sleep(1.5); s.grab()
                rows = []
                for i in range(NB):
                    s.grab(); ev = s.evaluate(); why = sg.gate(ev, g)
                    rows.append({"valid": not why, "why": why, "items": ev["items"],
                                 "noll": noll_nm(ev["zern_um"]) if ev["code"] == 1 else {}})
                ok = [r for r in rows if r["valid"]]
                Z = np.array([[r["noll"][k] for k in ZK] for r in ok])
                st = {"name": name, "n": len(ok), "mean": Z.mean(0).tolist() if len(ok) else None,
                      "sem": (Z.std(0, ddof=1) / np.sqrt(len(ok))).tolist() if len(ok) > 1 else None,
                      "maxgray": float(np.median([r["items"].get("max_gray", np.nan) for r in rows])),
                      "why": [r["why"] for r in rows if not r["valid"]][:3]}
                lev["states"].append(st)
                p(f"  {exp/1000:4.0f} ms {name:5s} valid {len(ok)}/{NB} maxgray {st['maxgray']:.0f} "
                  + (" ".join(f"{k} {v:+7.1f}" for k, v in zip(ZK, st["mean"])) if st["mean"] else str(st["why"])))
            res["levels"].append(lev)
        res["dialogs"] = dw.closed
finally:
    s.set_cam("SHU", E0); s.grab(); s.close()
    dm.send(flat); dm.close()                                  # close() resets the DM to zero
    subprocess.Popen([sys.executable, str(ROOT / "scripts" / "dm_hold.py"), str(FLAT), "--note",
                      "Fizeau flat, re-held after dm_known.py (5 Nov)"], cwd=str(ROOT),
                     stdout=open(OUT / f"dm_hold_after_{stamp}.txt", "w"), stderr=subprocess.STDOUT)
    p("DM given back to a new dm_hold of the flat (see dm_hold_after_*.txt)")
# responses
p("\nresponse = state - mean of neighbouring flats [nm] (SE)")
for lev in res["levels"]:
    st = lev["states"]; lev["resp"] = {}
    for k in (1, 3, 5, 7):
        if not all(st[j]["sem"] for j in (k - 1, k, k + 1)):
            continue
        ref = (np.array(st[k - 1]["mean"]) + np.array(st[k + 1]["mean"])) / 2
        se = np.sqrt(np.square(st[k]["sem"]) + (np.square(st[k - 1]["sem"]) + np.square(st[k + 1]["sem"])) / 4)
        d = np.array(st[k]["mean"]) - ref; lev["resp"][st[k]["name"]] = {"d": d.tolist(), "se": se.tolist()}
        p(f"  {lev['exposure_us']/1000:4.0f} ms {st[k]['name']:4s} " + " ".join(f"{z} {x:+7.1f}({e:3.1f})" for z, x, e in zip(ZK, d, se)))
p("\nflux independence: response at the golden exposure - response at EXP2 [nm]")
r0, r1 = res["levels"][0]["resp"], res["levels"][1]["resp"]
for nme in r0:
    if nme in r1:
        d = np.array(r0[nme]["d"]) - np.array(r1[nme]["d"]); se = np.hypot(r0[nme]["se"], r1[nme]["se"])
        p(f"  {nme:4s} " + " ".join(f"{z} {x:+6.1f}({e:3.1f})" for z, x, e in zip(ZK, d, se)))
p("linearity: (+A response + -A response) / 2 [nm] (should be ~0 for a linear sensor and DM)")
for lev in res["levels"]:
    for m in ("m3", "m4"):
        a, b = lev["resp"].get("+" + m), lev["resp"].get("-" + m)
        if a and b:
            p(f"  {lev['exposure_us']/1000:4.0f} ms {m}: " + " ".join(f"{z} {(x+y)/2:+6.1f}" for z, x, y in zip(ZK, a["d"], b["d"])))
(OUT / f"dm_known_{stamp}.json").write_text(json.dumps(res, indent=1, default=str))
(OUT / f"dm_known_{stamp}.out").write_text("\n".join(log) + "\n")
