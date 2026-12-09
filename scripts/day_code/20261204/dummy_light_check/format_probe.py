"""Dummy LOR, REF WFS Alvium (HeNe), 4 Dec 2026: minimum exposure per pixel format, and at that minimum where the
pixels at full scale are (spots or isolated hot pixels). Spot area: regions above 10 % of full scale with at least 20
pixels (isolated hot pixels excluded); ROI proposal = their bounding box + 120 px. Writes format_probe_<HHMMSS>.json."""
import json, sys, datetime as dt
from pathlib import Path
import numpy as np
from scipy import ndimage
OUT = Path(__file__).resolve().parent; ROOT = OUT.parents[2]; sys.path.insert(0, str(ROOT))
from lor_mait.dummy_wfs.alvium import ref_wfs_camera
from lor_mait.dummy_wfs.board_setup import apply_camera_setup
ST = dt.datetime.now().strftime("%H%M%S"); res = {"time": ST, "formats": {}}
cam = ref_wfs_camera(pixel_format=None, exposure_us=None); cam.open()
try:
    for pf, fs in (("Mono8", 255), ("Mono10", 1023), ("Mono12", 4095)):
        cam.set_pixel_format(pf); lo, hi = cam.exposure_range_us()
        rb = apply_camera_setup(cam, {"pixel_format": pf, "exposure_us": lo, "gain_db": 0.0, "roi": None})["read_back"]
        cam.grab(); f = cam.grab()
        lab, n = ndimage.label(f > 0.10 * fs, structure=np.ones((3, 3)))
        sizes = ndimage.sum(np.ones_like(f), lab, range(1, n + 1))
        big = [i + 1 for i, s in enumerate(sizes) if s >= 20]
        mask = np.isin(lab, big)
        ys, xs = np.nonzero(mask)
        sat = np.argwhere(f >= fs)
        in_spot = int(sum(mask[y, x] for y, x in sat))
        bbox = [int(xs.min()), int(ys.min()), int(xs.max()), int(ys.max())] if len(xs) else None
        d = {"exposure_min_us": lo, "exposure_read_back": rb["exposure_us"], "max_over_fs": float(f.max() / fs),
             "max_in_spots_over_fs": float(f[mask].max() / fs) if mask.any() else None,
             "n_full_scale": int(len(sat)), "n_full_scale_in_spots": in_spot, "spot_bbox_x0y0x1y1": bbox,
             "n_spot_regions": len(big), "full_scale_xy": [[int(x), int(y)] for y, x in sat[:10]]}
        res["formats"][pf] = d; print(pf, d)
finally:
    cam.close()
(OUT / f"format_probe_{ST}.json").write_text(json.dumps(res, indent=1))
