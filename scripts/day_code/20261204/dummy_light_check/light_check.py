"""Dummy LOR, REF WFS Alvium: where did the light go? (4 Dec 2026, after 14:40 -> 15:20 the spots vanished, log §9).

Exposure series 74.7 us .. 0.5 s (Mono8, full frame, gain 0 dB), 2 frames each after one discarded. For each frame:
max, 99.9 / 99.99 percentiles, pixels at 255, pixels > 20, and the background-subtracted flux (sum of img - median)
per microsecond of exposure. Reference: the 14:38 frame at 74.7 us (ref_wfs_143840_min_exposure.fits, spots
clipped -> its flux is a LOWER bound, so the attenuation computed here is a lower bound too).
Prediction written before the data: if the source is off or the beam blocked, flux/us at every exposure is
< 1e-3 of the 14:38 value and no spot grid appears even at 0.5 s; if a filter was added, the grid reappears at some
longer exposure with the same geometry. Outputs next to this script: light_check_<HHMMSS>.json, frames FITS at
74.7 us and at the longest exposure, figure light_check_<HHMMSS>.png. Camera left at 74.7 us (the default setup)."""
import json, sys, datetime as dt
from pathlib import Path
import numpy as np
OUT = Path(__file__).resolve().parent; ROOT = OUT.parents[2]; sys.path.insert(0, str(ROOT))
from lor_mait.dummy_wfs.alvium import ref_wfs_camera
from lor_mait.dummy_wfs.board_setup import apply_camera_setup
from astropy.io import fits
import matplotlib; matplotlib.use("Agg"); import matplotlib.pyplot as plt

ST = dt.datetime.now().strftime("%H%M%S")
EXPS = [74.7, 1000, 10000, 100000, 500000]
ref = fits.getdata(ROOT / "data/20261204/dummy_exposure/ref_wfs_143840_min_exposure.fits").astype(float)
ref_flux = float((ref - np.median(ref)).sum()) / 74.707
hot_ref = set(map(tuple, np.argwhere(ref >= 255)))

def stats(f, exp):
    m = float(np.median(f))
    return {"exposure_us": exp, "max": float(f.max()), "median": m, "p99_9": float(np.percentile(f, 99.9)),
            "p99_99": float(np.percentile(f, 99.99)), "n_255": int((f >= 255).sum()), "n_gt20": int((f > 20).sum()),
            "flux_per_us": float((f - m).sum()) / exp, "sat_xy": [list(map(int, p))[::-1] for p in np.argwhere(f >= 255)[:10]]}

cam = ref_wfs_camera(pixel_format=None, exposure_us=None); print(cam.open())
# 15:30 (user saw light in Vimba Viewer): every readable camera feature, as found at open (before any change)
def dump_features(c):
    d = {}
    for f in c.get_all_features():
        try:
            d[f.get_name()] = str(f.get())
        except Exception:
            pass
    return d
features_at_open = dump_features(cam.cam)
(OUT / f"features_at_open_{ST}.json").write_text(json.dumps(features_at_open, indent=1))
print("features at open:", {k: features_at_open.get(k) for k in ("ExposureTime", "Gain", "BlackLevel", "Gamma",
      "LUTEnable", "ContrastEnable", "PixelFormat", "TriggerMode", "AcquisitionMode", "BinningHorizontal",
      "ExposureAuto", "GainAuto", "Width", "Height", "DeviceTemperature")})
rows, keep = [], {}
try:
    for e in EXPS:
        rb = apply_camera_setup(cam, {"pixel_format": "Mono8", "exposure_us": e, "gain_db": 0.0, "roi": None})["read_back"]
        cam.grab()
        for k in range(2):
            f = cam.grab(); s = stats(f, rb["exposure_us"]); s["frame"] = k; rows.append(s)
            print(f"{rb['exposure_us']:9.1f} us  max {s['max']:5.0f}  p99.9 {s['p99_9']:5.1f}  p99.99 {s['p99_99']:5.1f}  "
                  f"n255 {s['n_255']:7d}  n>20 {s['n_gt20']:8d}  flux/us {s['flux_per_us']:10.2f}  sat {s['sat_xy'][:3]}")
        keep[e] = (f, rb["exposure_us"])
    T = float(cam.feature("DeviceTemperature").get())
finally:
    apply_camera_setup(cam, {"pixel_format": "Mono8", "exposure_us": 75, "gain_db": 0.0, "roi": None})
    cam.close()
for e in (EXPS[0], EXPS[-1]):
    f, ex = keep[e]; h = fits.Header(); h["BENCH"] = "Dummy LOR"; h["EXPTIME"] = (ex * 1e-6, "s"); h["CAMTEMP"] = T
    fits.PrimaryHDU(f.astype("uint8"), h).writeto(OUT / f"ref_wfs_{ST}_{ex:.0f}us.fits")
res = {"time": ST, "temperature_C": T, "ref_1438_flux_per_us_lower_bound": ref_flux,
       "ref_1438_n_255": len(hot_ref), "rows": rows,
       "attenuation_vs_1438_lower_bound": {str(r["exposure_us"]): (ref_flux / r["flux_per_us"] if r["flux_per_us"] > 0 else None) for r in rows if r["frame"] == 1}}
(OUT / f"light_check_{ST}.json").write_text(json.dumps(res, indent=1))
print("ref 14:38 flux/us (lower bound)", round(ref_flux, 1))
fig, ax = plt.subplots(1, 3, figsize=(16, 5.6))
for a, (img, title) in zip(ax, [(ref, "4 Dec 2026 14:38, Dummy LOR REF WFS, HeNe, 74.7 us"),
                                (keep[EXPS[0]][0], f"4 Dec 2026 {ST[:2]}:{ST[2:4]}, same camera and setup, 74.7 us"),
                                (keep[EXPS[-1]][0], f"4 Dec 2026 {ST[:2]}:{ST[2:4]}, same camera, {keep[EXPS[-1]][1]/1e3:.0f} ms")]):
    a.imshow(np.log10(1 + img), cmap="gray", vmin=0, vmax=np.log10(256)); a.set_title(title + "\nlog scale 0-255", fontsize=9)
    a.set_xlabel("x (px)"); a.set_ylabel("y (px)")
fig.tight_layout(); fig.savefig(OUT / f"light_check_{ST}.png", dpi=100)
