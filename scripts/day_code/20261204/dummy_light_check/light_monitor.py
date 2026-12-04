"""Dummy LOR, REF WFS (HeNe), 4 Dec 2026: is the light still changing? One frame every 2 s for 3 min at 74.7 us
(Mono8, gain 0 dB, full frame). Per frame: flux in the pupil box (x 1000-3100, y 900-3100, minus the frame median),
max, pixels at 255 (the hot pixel at x 811, y 2711 is outside the box). Writes light_monitor_<HHMMSS>.json and .png."""
import json, sys, time, datetime as dt
from pathlib import Path
import numpy as np
OUT = Path(__file__).resolve().parent; ROOT = OUT.parents[2]; sys.path.insert(0, str(ROOT))
from lor_mait.dummy_wfs.alvium import ref_wfs_camera
from lor_mait.dummy_wfs.board_setup import apply_camera_setup
import matplotlib; matplotlib.use("Agg"); import matplotlib.pyplot as plt
ST = dt.datetime.now().strftime("%H%M%S")
cam = ref_wfs_camera(pixel_format=None, exposure_us=None); cam.open()
rows = []
try:
    rb = apply_camera_setup(cam, {"pixel_format": "Mono8", "exposure_us": 75, "gain_db": 0.0, "roi": None})["read_back"]
    t0 = time.time()
    while time.time() - t0 < 180:
        f = cam.grab(); box = f[900:3100, 1000:3100]
        r = {"t_s": round(time.time() - t0, 2), "flux": float(box.sum() - np.median(f) * box.size), "max": float(box.max()),
             "n255": int((box >= 255).sum())}
        rows.append(r); print(f"{r['t_s']:6.1f} s  flux {r['flux']:10.0f}  max {r['max']:4.0f}  n255 {r['n255']}", flush=True)
        time.sleep(max(0, 2 - (time.time() - t0 - r["t_s"])))
finally:
    cam.close()
fl = np.array([r["flux"] for r in rows])
res = {"start": ST, "exposure_us": rb["exposure_us"], "n": len(rows), "flux_mean": float(fl.mean()),
       "flux_rel_std": float(fl.std() / fl.mean()), "flux_min_max": [float(fl.min()), float(fl.max())], "rows": rows}
(OUT / f"light_monitor_{ST}.json").write_text(json.dumps(res, indent=1))
print({k: v for k, v in res.items() if k != "rows"})
fig, ax = plt.subplots(figsize=(8, 4))
ax.plot([r["t_s"] for r in rows], fl / fl.mean(), ".-")
ax.set_xlabel(f"time since {ST[:2]}:{ST[2:4]}:{ST[4:]} (s)"); ax.set_ylabel("flux in the pupil / mean")
ax.set_title("4 Dec 2026, Dummy LOR, REF WFS Alvium, HeNe, 74.7 us, Mono8: light stability", fontsize=9)
fig.tight_layout(); fig.savefig(OUT / f"light_monitor_{ST}.png", dpi=100)
