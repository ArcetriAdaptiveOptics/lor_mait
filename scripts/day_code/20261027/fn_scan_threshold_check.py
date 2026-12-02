"""Top-hat thresholding vs the local-step edge on the fine scan: binarise each image at a fixed fraction of its peak
(5 px smoothing, background from the corners), area-equivalent diameter, straight-line fit -> F/# per threshold.
Also the ellipse axis ratio of the edge (scan.jsonl) along the scan. Usage: python fn_scan_threshold_check.py <scan>."""
import json
import sys
from pathlib import Path

import numpy as np
from astropy.io import fits
from scipy import ndimage

F = Path(sys.argv[1]); PIX = 4.65e-3
rows = [json.loads(l) for l in (F / "scan.jsonl").read_text().splitlines() if l.strip()]
ok = [r for r in rows if r["saturated_px"] == 0 and not r["saturated_at_min_exposure"] and r.get("d_edge_mm") and r["d_edge_mm"] > 0.5]
x = np.array([r["x_mm"] for r in ok])
TH = (0.05, 0.10, 0.15, 0.20, 0.30, 0.40, 0.50)
D = {t: [] for t in TH}
for r in ok:
    img = fits.getdata(F / f"x{r['x_mm']:07.3f}.fits").astype(float)
    c = np.median(np.r_[img[:40, :40].ravel(), img[:40, -40:].ravel(), img[-40:, :40].ravel(), img[-40:, -40:].ravel()])
    sm = ndimage.uniform_filter(img - c, 5); pk = np.percentile(sm, 99.9)
    for t in TH:
        m = ndimage.binary_fill_holes(sm > t * pk); lab, n = ndimage.label(m)
        m = lab == (1 + np.argmax(ndimage.sum(m, lab, range(1, n + 1))))
        D[t].append(2 * np.sqrt(m.sum() / np.pi) * PIX)
out = {"threshold_fraction_of_peak": {}}
for t in TH:
    d = np.array(D[t]); c = np.polyfit(x, d, 1); rs = d - np.polyval(c, x)
    out["threshold_fraction_of_peak"][str(t)] = {"F": 1 / c[0], "x_focus": -c[1] / c[0], "rms_um": float(np.std(rs) * 1e3)}
    print(f"threshold {t:.2f} x peak: F/{1 / c[0]:.3f}  focus {-c[1] / c[0]:.2f} mm  rms {np.std(rs) * 1e3:.1f} um")
ratio = np.array([r["axes_mm"][0] / r["axes_mm"][1] for r in ok if r.get("axes_mm")])
out["edge_axis_ratio"] = {"median": float(np.median(ratio)), "p16": float(np.percentile(ratio, 16)), "p84": float(np.percentile(ratio, 84))}
print("edge ellipse axis ratio major/minor: median %.4f (16-84 %%: %.4f-%.4f)" % (np.median(ratio), *np.percentile(ratio, [16, 84])))
(F / "threshold_check.json").write_text(json.dumps(out, indent=1, default=float))
