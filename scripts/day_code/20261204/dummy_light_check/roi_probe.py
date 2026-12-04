"""Dummy LOR, REF WFS (HeNe), 4 Dec 2026: ROI of the whole lenslet pupil, and Mono12 minimum exposure with that ROI.
Pupil: regions of the 14:38 frame (Mono8, 74.7 us, the brightest light of the day) above 8 counts with >= 20 pixels;
ROI = bounding box + 120 px, width / offset snapped by the camera. Then Mono12 with that ROI: exposure range,
frame at the minimum (max / full scale, pixels at full scale), frame rate over 20 grabs. Writes roi_probe_<HHMMSS>.json."""
import json, sys, time, datetime as dt
from pathlib import Path
import numpy as np
from astropy.io import fits
from scipy import ndimage
OUT = Path(__file__).resolve().parent; ROOT = OUT.parents[2]; sys.path.insert(0, str(ROOT))
from lor_mait.dummy_wfs.alvium import ref_wfs_camera
from lor_mait.dummy_wfs.board_setup import apply_camera_setup
ST = dt.datetime.now().strftime("%H%M%S")
a = fits.getdata(OUT.parent / "dummy_exposure/ref_wfs_143840_min_exposure.fits").astype(float)
lab, n = ndimage.label(a > 8, structure=np.ones((3, 3)))
sizes = ndimage.sum(np.ones_like(a), lab, range(1, n + 1))
mask = np.isin(lab, [i + 1 for i, s in enumerate(sizes) if s >= 20]); ys, xs = np.nonzero(mask)
bb = [int(xs.min()), int(ys.min()), int(xs.max()), int(ys.max())]; m = 120
roi = [bb[0] - m, bb[1] - m, bb[2] - bb[0] + 2 * m, bb[3] - bb[1] + 2 * m]
print("pupil bbox", bb, "-> ROI asked", roi)
cam = ref_wfs_camera(pixel_format=None, exposure_us=None); cam.open()
try:
    r = apply_camera_setup(cam, {"pixel_format": "Mono12", "exposure_us": 50, "gain_db": 0.0, "roi": roi})
    lo, hi = cam.exposure_range_us(); rb = r["read_back"]
    cam.grab(); f = cam.grab()
    t = time.time()
    for _ in range(20):
        cam.grab()
    fps = 20 / (time.time() - t)
    out = {"time": ST, "pupil_bbox_1438": bb, "roi_asked": roi, "read_back": rb, "warnings": r["warnings"],
           "exposure_range_us": [lo, hi], "max_over_fs": float(f.max() / 4095), "n_full_scale": int((f >= 4095).sum()),
           "full_scale_xy_in_roi": [[int(x), int(y)] for y, x in np.argwhere(f >= 4095)[:10]], "frames_per_s_single_grab": fps}
    print(out)
finally:
    cam.close()
(OUT / f"roi_probe_{ST}.json").write_text(json.dumps(out, indent=1))
