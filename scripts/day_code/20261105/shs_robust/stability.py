"""Stability of the frozen SHS configuration (5 Nov 2026): gated frames for MINUTES minutes, nothing touched.
Every frame: grab + evaluate + gates of golden.yaml (code, 889 spots, Zernike diameter 2.600 mm, max grey 0.5-0.9 FS,
rec. error), camera TEM; Thor probes every 2 min; a new dark (shutter) every 10 min; one raw frame saved every 20.
Then: drift (linear fit, nm/h), white-noise sd, Allan deviation vs averaging time, correlation with temperature.
usage: python stability.py [MINUTES] [PERIOD_S]
Output: stability_<HHMMSS>.json/.out/.png, frames/stability_<HHMMSS>/
"""
import datetime as dt
import json
import sys
import time
from pathlib import Path

import numpy as np
import yaml

OUT = Path(__file__).resolve().parent; ROOT = OUT.parents[2]
sys.path.insert(0, str(ROOT)); sys.path.insert(0, str(ROOT.parent / "Thor"))
from relay_align.lab import shs_golden as sg
from relay_align.lab.shs_robust import PF, DialogWatch, ShsLink, noll_nm

MIN = float(sys.argv[1]) if len(sys.argv) > 1 else 40
PERIOD = float(sys.argv[2]) if len(sys.argv) > 2 else 15
ZK = ("Z4", "Z5", "Z6", "Z7", "Z8", "Z11")
cfg = yaml.safe_load((ROOT / "lab" / "lab_config.yaml").read_text())
g = sg.load(); stamp = dt.datetime.now().strftime("%H%M%S")
FR = OUT / "frames" / f"stability_{stamp}"; FR.mkdir(parents=True)
def thor():
    try:
        import pythor
        return {d["port"]: d["temp"] for d in pythor.get_thor_sensor_data("192.168.34.134") if d["connected"]}
    except Exception as e:                                  # noqa: BLE001
        return {"err": str(e)[:60]}
s = ShsLink(timeout_s=120); s.connect(); s.use_items(list(PF))
rows, thors, darks = [], [], []
with DialogWatch() as dw:
    bad = sg.check(s, g)
    if bad:
        raise SystemExit(f"golden differs: {bad}")
    t0 = time.time(); tlast_dark = tlast_thor = -1e9; i = 0
    while time.time() - t0 < MIN * 60:
        tn = time.time() - t0
        if tn - tlast_dark > 600:
            sg.take_dark(s, cfg["devices"]["shutter"]["serial"]); s.grab(); darks.append(tn); tlast_dark = tn
        if tn - tlast_thor > 120:
            thors.append({"t": tn, "T": thor()}); tlast_thor = tn
        if i % 20 == 0:
            s.grab_save(FR / f"frame_{i:04d}.big")
        else:
            s.grab()
        ev = s.evaluate(); why = sg.gate(ev, g)
        rows.append({"i": i, "t": time.time() - t0, "code": ev["code"], "valid": not why, "why": why,
                     "items": ev["items"], "noll": noll_nm(ev["zern_um"]) if ev["code"] == 1 else {}, "TEM": s.temperature()})
        if i % 20 == 0:
            r = rows[-1]
            print(f"{r['t']/60:5.1f} min #{i} {'ok' if r['valid'] else r['why']} " +
                  " ".join(f"{k} {v:.1f}" for k, v in r["noll"].items()) + f" TEM {r['TEM']}", flush=True)
        i += 1
        time.sleep(max(0.0, PERIOD - (time.time() - t0 - tn)))
    dialogs = dw.closed
s.close()
ok = [r for r in rows if r["valid"]]
t = np.array([r["t"] for r in ok]) / 3600; Z = np.array([[r["noll"][k] for k in ZK] for r in ok])
TEM = np.array([r["TEM"] for r in ok])
out = [f"stability {stamp}: {len(ok)}/{len(rows)} valid frames over {MIN:.0f} min, period {PERIOD:.0f} s, darks at {np.round(np.array(darks)/60,1).tolist()} min",
       f"rejections: {sorted({w for r in rows for w in r['why']})[:5]}", f"camera TEM {TEM.min()}-{TEM.max()} C"]
pT = sorted({p for th in thors for p in th["T"] if isinstance(p, int)})
Tb = {p: [th["T"].get(p) for th in thors] for p in pT}
out.append("Thor probes min-max [C]: " + ", ".join(f"{p}: {min(v):.2f}-{max(v):.2f}" for p, v in Tb.items()))
def allan(x, m):
    n = len(x) // m
    if n < 3:
        return np.nan
    a = x[:n * m].reshape(n, m).mean(1)
    return np.sqrt(0.5 * np.mean(np.diff(a) ** 2))
ms = [1, 2, 4, 8, 16, 32]
for j, k in enumerate(ZK):
    c = np.polyfit(t, Z[:, j], 1); r = Z[:, j] - np.polyval(c, t)
    out.append(f"{k:4s} mean {Z[:, j].mean():+7.1f} sd {Z[:, j].std(ddof=1):5.1f} drift {c[0]:+6.1f} nm/h  sd after drift {r.std(ddof=2):5.1f}"
               f"  Allan(tau = {', '.join(str(m) for m in ms)} frames) " + " ".join(f"{allan(Z[:, j], m):5.1f}" for m in ms))
print("\n".join(out))
res = {"rows": rows, "thor": thors, "darks": darks, "dialogs": dialogs, "summary": out, "golden_sha256": sg.sha256()}
(OUT / f"stability_{stamp}.json").write_text(json.dumps(res, indent=1, default=str))
(OUT / f"stability_{stamp}.out").write_text("\n".join(out) + "\n")
import matplotlib; matplotlib.use("Agg"); import matplotlib.pyplot as plt
fig, ax = plt.subplots(3, 1, figsize=(10, 10), sharex=True)
for j, k in enumerate(ZK):
    ax[0 if k in ("Z4", "Z5", "Z6") else 1].plot(t * 60, Z[:, j], ".-", ms=3, lw=0.5, label=k)
for a, l in zip(ax[:2], ("defocus, astigmatism", "coma, spherical")):
    a.set_ylabel("Noll RMS [nm]"); a.legend(ncol=3, fontsize=8); a.set_title(l); a.grid(alpha=0.3)
for p, v in Tb.items():
    ax[2].plot([th["t"] / 60 for th in thors], v, ".-", label=f"Thor {p}")
ax2 = ax[2].twinx(); ax2.plot(t * 60, TEM, "k--", lw=1, label="SHS camera"); ax2.set_ylabel("camera TEM [C]")
ax[2].set_ylabel("air T [C]"); ax[2].set_xlabel("time [min]"); ax[2].legend(ncol=4, fontsize=7); ax[2].grid(alpha=0.3)
for d in darks:
    for a in ax:
        a.axvline(d / 60, c="grey", lw=0.5, ls=":")
fig.suptitle(f"SHS frozen configuration, nothing touched, {stamp} ({len(ok)} valid frames; dotted: new dark)")
fig.tight_layout(); fig.savefig(OUT / f"stability_{stamp}.png", dpi=90)
