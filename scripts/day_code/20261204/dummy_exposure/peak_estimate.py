"""Dummy LOR, REF WFS (HeNe), 4 Dec 2026: how far above full scale are the brightest lenslet spots at the minimum
exposure? Own estimate: for spots with no saturated pixel, peak / flux (flux = sum in a 41x41 box, background 0) is
nearly the same for all spots (same spot shape); the peak of a saturated spot is estimated as its flux times the
median peak/flux of the unsaturated spots. The flux of a saturated spot is clipped, so the estimate is a
LOWER bound. Reads the frame of sat_map.py; writes peak_estimate.json next to this script."""
import json
from pathlib import Path
import numpy as np
from astropy.io import fits
from scipy import ndimage
OUT = Path(__file__).resolve().parent
img = fits.getdata(next(OUT.glob("ref_wfs_*_min_exposure.fits"))).astype(float)
# 14:45 correction: local maxima counted every pixel of a saturated plateau (1081 "spots"); one spot = one region
lab, n = ndimage.label(img > 40, structure=np.ones((3, 3)))
rows = []
for i, sl in enumerate(ndimage.find_objects(lab), start=1):
    cy, cx = [(s.start + s.stop) // 2 for s in sl]       # centre of the bounding box
    b = img[max(cy - 20, 0):cy + 21, max(cx - 20, 0):cx + 21]
    if b.sum() < 2000:
        continue                                        # side lobes of the spots, not spots
    rows.append({"x": int(cx), "y": int(cy), "peak": float(b.max()), "flux": float(b.sum()), "n_sat": int((b >= 255).sum())})
uns = [r for r in rows if r["n_sat"] == 0 and r["peak"] > 60]
ratio = float(np.median([r["peak"] / r["flux"] for r in uns])); spread = float(np.std([r["peak"] / r["flux"] for r in uns]) / ratio)
sat = [r for r in rows if r["n_sat"] > 0]
est = sorted((r["flux"] * ratio for r in sat), reverse=True)
res = {"n_spots": len(rows), "n_unsaturated_used": len(uns), "peak_over_flux_median": ratio, "relative_spread": spread,
       "n_saturated_spots": len(sat), "estimated_peaks_top5_lower_bound": [round(e) for e in est[:5]],
       "factor_over_full_scale_lower_bound": round(est[0] / 255, 2) if est else None}
(OUT / "peak_estimate.json").write_text(json.dumps(res, indent=1)); print(res)
