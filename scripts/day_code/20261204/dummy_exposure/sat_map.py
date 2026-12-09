"""Dummy LOR, REF WFS Alvium (HeNe), 4 Dec 2026: where the saturated pixels are at the minimum exposure (74.7 us).
Saves the frame (FITS), a figure (whole frame, log stretch, saturated pixels in red; zoom on the brightest area)
and sat_map.json with the saturated blobs (scipy.ndimage.label, 8-connectivity) next to this script."""
import json, sys, datetime as dt
from pathlib import Path
import numpy as np
OUT = Path(__file__).resolve().parent; ROOT = OUT.parents[2]; sys.path.insert(0, str(ROOT))
from lor_mait.dummy_wfs.alvium import ref_wfs_camera
from lor_mait.dummy_wfs.board_setup import apply_camera_setup
from astropy.io import fits
from scipy import ndimage
import matplotlib; matplotlib.use("Agg"); import matplotlib.pyplot as plt

cam = ref_wfs_camera(pixel_format=None, exposure_us=None); cam.open()
try:
    rb = apply_camera_setup(cam, {"pixel_format": "Mono8", "exposure_us": 50, "gain_db": 0.0, "roi": None})["read_back"]
    cam.grab(); img = cam.grab(); T = float(cam.feature("DeviceTemperature").get())
finally:
    cam.close()
st = dt.datetime.now().strftime("%H%M%S")
h = fits.Header(); h["BENCH"] = "Dummy LOR"; h["EXPTIME"] = (rb["exposure_us"] * 1e-6, "s"); h["SOURCE"] = "HeNe"; h["CAMTEMP"] = T
fits.PrimaryHDU(img.astype("uint8"), h).writeto(OUT / f"ref_wfs_{st}_min_exposure.fits")
sat = img >= 255
lab, n = ndimage.label(sat, structure=np.ones((3, 3)))
sizes = ndimage.sum(sat, lab, range(1, n + 1)); cms = ndimage.center_of_mass(sat, lab, range(1, n + 1))
lit = img > 20; nl = ndimage.label(lit, structure=np.ones((3, 3)))[1]
blobs = sorted([{"n_px": int(s), "y": round(c[0], 1), "x": round(c[1], 1)} for s, c in zip(sizes, cms)], key=lambda b: -b["n_px"])
res = {"exposure_us": rb["exposure_us"], "temperature_C": T, "n_saturated": int(sat.sum()), "n_saturated_blobs": int(n),
       "n_lit_blobs_gt20": int(nl), "frame_sum_over_255": float(img.sum() / 255), "largest_blobs": blobs[:20]}
(OUT / f"sat_map_{st}.json").write_text(json.dumps(res, indent=1))
print({k: v for k, v in res.items() if k != "largest_blobs"}); print("largest:", blobs[:8])
fig, ax = plt.subplots(1, 2, figsize=(13, 6.5))
ax[0].imshow(np.log10(1 + img), cmap="gray", origin="upper")
yy, xx = np.nonzero(sat); ax[0].plot(xx, yy, ",", color="red")
ax[0].set_title(f"4 Dec 2026, Dummy LOR, REF WFS Alvium, HeNe\nexposure {rb['exposure_us']:.1f} us (camera minimum), log scale; red = saturated (255)", fontsize=9)
b = blobs[0] if blobs else {"x": 2256, "y": 2256}; r = 150
y0, x0 = int(max(b["y"] - r, 0)), int(max(b["x"] - r, 0))
ax[1].imshow(img[y0:y0 + 2 * r, x0:x0 + 2 * r], cmap="gray", vmin=0, vmax=255, origin="upper", extent=(x0, x0 + 2 * r, y0 + 2 * r, y0))
ax[1].set_title(f"same frame, zoom around the largest saturated area (x {b['x']:.0f}, y {b['y']:.0f}), linear 0-255", fontsize=9)
for a in ax: a.set_xlabel("x (px)"); a.set_ylabel("y (px)")
fig.tight_layout(); fig.savefig(OUT / f"sat_map_{st}.png", dpi=110)
