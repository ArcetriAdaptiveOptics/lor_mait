"""Dummy LOR, REF WFS (HeNe), 4 Dec 2026: light at 15:23 vs 14:38, same exposure 74.7 us, Mono8, gain 0 dB.
Own computation: spots found in the 14:38 frame (regions > 40 counts, flux > 2000 in a 41 x 41 px box); for each spot
with no pixel at 255 in either frame, flux (sum of the box minus the frame median x box area) in both frames;
ratio 15:23 / 14:38 per spot; median and spread. Also the position shift of the spot grid (flux-weighted centroid
of each box), to see whether the beam moved. Writes spot_ratio.json next to this script."""
import json
from pathlib import Path
import numpy as np
from astropy.io import fits
from scipy import ndimage
OUT = Path(__file__).resolve().parent
a = fits.getdata(OUT.parent / "dummy_exposure/ref_wfs_143840_min_exposure.fits").astype(float)
b = fits.getdata(OUT / "ref_wfs_152305_75us.fits").astype(float)
ma, mb = np.median(a), np.median(b)
lab, n = ndimage.label(a > 40, structure=np.ones((3, 3)))
rows = []
for sl in ndimage.find_objects(lab):
    cy, cx = [(s.start + s.stop) // 2 for s in sl]
    ys, xs = slice(max(cy - 20, 0), cy + 21), slice(max(cx - 20, 0), cx + 21)
    ba, bb = a[ys, xs], b[ys, xs]
    fa, fb = ba.sum() - ma * ba.size, bb.sum() - mb * bb.size
    if fa < 2000 or ba.max() >= 255 or bb.max() >= 255 or fb <= 0:
        continue
    yy, xx = np.mgrid[ys, xs]
    ca = ((ba * yy).sum() / ba.sum(), (ba * xx).sum() / ba.sum()); cb = ((bb * yy).sum() / bb.sum(), (bb * xx).sum() / bb.sum())
    rows.append({"x": int(cx), "y": int(cy), "flux_1438": float(fa), "flux_1523": float(fb), "ratio": float(fb / fa),
                 "dx_px": float(cb[1] - ca[1]), "dy_px": float(cb[0] - ca[0])})
seen = set(); uniq = []
for r in sorted(rows, key=lambda r: -r["flux_1438"]):          # side lobes of one spot give overlapping boxes: keep one
    k = (round(r["x"] / 60), round(r["y"] / 60))
    if k not in seen:
        seen.add(k); uniq.append(r)
rat = np.array([r["ratio"] for r in uniq]); dx = np.array([r["dx_px"] for r in uniq]); dy = np.array([r["dy_px"] for r in uniq])
res = {"n_spots": len(uniq), "ratio_median": float(np.median(rat)), "ratio_p16_p84": [float(np.percentile(rat, 16)), float(np.percentile(rat, 84))],
       "shift_px_median": [float(np.median(dx)), float(np.median(dy))], "shift_px_std": [float(dx.std()), float(dy.std())], "spots": uniq}
(OUT / "spot_ratio.json").write_text(json.dumps(res, indent=1))
print({k: v for k, v in res.items() if k != "spots"})
