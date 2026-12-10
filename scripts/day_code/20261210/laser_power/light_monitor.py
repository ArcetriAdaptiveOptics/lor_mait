"""Dummy LOR, REF WFS (HeNe), 10 Dec 2026: is the laser power still changing after the switch-on of the morning?
(Brightest spot 0.31 of full scale at 11:49, 0.72 at 12:25 with the same camera settings; log 20261210 section 6.)
Camera as the default board setup (Mono12, pupil ROI, 82.465 us, gain 0), one frame every 2 s for --minutes (default
5). Per frame: total flux of the frame minus its median (all the spots are inside the ROI), and the peak = second
largest pixel (the largest is the hot pixel when it is in the frame) / full scale. Bench and pupil untouched (only the
camera is opened). Writes light_monitor_<HHMMSS>.json and .png here.
"""
import argparse
import datetime as dt
import json
import sys
import time
from pathlib import Path

import numpy as np
import yaml

OUT = Path(__file__).resolve().parent
ROOT = OUT.parents[2]
sys.path.insert(0, str(ROOT))
from lor_mait.dummy_wfs import board_setup as BS  # noqa: E402
from lor_mait.dummy_wfs.alvium import ref_wfs_camera  # noqa: E402
from lor_mait.paths import dummy_config  # noqa: E402

ap = argparse.ArgumentParser()
ap.add_argument("--minutes", type=float, default=5.0)
a = ap.parse_args()
cfg = yaml.safe_load(Path(dummy_config()).read_text(encoding="utf-8"))
sf = BS.pick_setup("default", cfg); spec = BS.load_setup(sf)["devices"]["ref_wfs_cam"]
ST = dt.datetime.now().strftime("%H%M%S")
cam = ref_wfs_camera(cfg, pixel_format=None, exposure_us=None); cam.open()
rows = []
try:
    rb = BS.apply_camera_setup(cam, spec)["read_back"]; fs = BS.full_scale(rb["pixel_format"])
    print("camera read back", rb, "| setup", sf.name, flush=True)
    t0 = time.time()
    while time.time() - t0 < a.minutes * 60:
        f = cam.grab().astype(float); s = np.partition(f.ravel(), -2)[-2:]
        r = {"t_s": round(time.time() - t0, 2), "clock": dt.datetime.now().strftime("%H:%M:%S"),
             "flux": float(f.sum() - np.median(f) * f.size), "peak_fs": float(s[0] / fs)}
        rows.append(r)
        print(f"{r['clock']}  {r['t_s']:6.1f} s  flux {r['flux']:.4e}  peak {r['peak_fs']:.3f} FS", flush=True)
        time.sleep(max(0.0, 2.0 - (time.time() - t0 - r["t_s"])))
finally:
    cam.close()
fl = np.array([r["flux"] for r in rows]); t = np.array([r["t_s"] for r in rows]) / 60
slope = np.polyfit(t, fl / fl.mean(), 1)[0] if len(t) > 2 else float("nan")
res = {"setup": sf.name, "camera": rb, "n": len(rows), "flux_mean": float(fl.mean()),
       "flux_rms_rel": float(fl.std() / fl.mean()), "flux_min_max_rel": [float(fl.min() / fl.mean()), float(fl.max() / fl.mean())],
       "trend_rel_per_min": float(slope), "peak_fs_mean": float(np.mean([r["peak_fs"] for r in rows])), "rows": rows}
json.dump(res, open(OUT / f"light_monitor_{ST}.json", "w"), indent=1)
import matplotlib; matplotlib.use("Agg"); import matplotlib.pyplot as plt  # noqa: E401,E402
fig, ax = plt.subplots(1, 2, figsize=(12, 4.2))
ax[0].plot(t, fl / fl.mean(), ".-"); ax[0].set_xlabel(f"minutes since {rows[0]['clock']}"); ax[0].set_ylabel("flux / mean")
ax[0].set_title(f"total flux: rms {100 * res['flux_rms_rel']:.2f} %, trend {100 * slope:+.2f} % per min", fontsize=10)
ax[1].plot(t, [r["peak_fs"] for r in rows], ".-", color="tab:orange"); ax[1].set_xlabel(f"minutes since {rows[0]['clock']}")
ax[1].set_ylabel("brightest spot / full scale"); ax[1].set_title("brightest spot (hot pixel excluded)", fontsize=10)
for x in ax:
    x.grid(alpha=0.3)
fig.suptitle(f"Dummy LOR, 10 Dec 2026, HeNe (switched on this morning), REF WFS Alvium {rb['pixel_format']} "
             f"{rb['exposure_us']:.1f} us, pupil ROI: laser power stability", fontsize=11)
fig.tight_layout(); fig.savefig(OUT / f"light_monitor_{ST}.png", dpi=110)
print(json.dumps({k: v for k, v in res.items() if k != "rows"}, default=float))
