"""Is the wiggle of the edge-diameter residuals (fine scan) an estimator effect? Re-analyse the saved images with three
smoothing widths (3, 5, 9 px) and two edge levels (50 % and 30 % of the step), fit each series with a straight line
over the same valid points, and compare slopes and residual patterns with the exposure steps and the beam centroid.
Usage: python fn_scan_edge_check.py <scan folder>. Writes edge_check.json / edge_check.png in the scan folder."""
import json
import sys
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
from astropy.io import fits
from scipy import ndimage

F = Path(sys.argv[1]); PIX = 4.65e-3
rows = [json.loads(l) for l in (F / "scan.jsonl").read_text().splitlines() if l.strip()]
ok = [r for r in rows if r["saturated_px"] == 0 and not r["saturated_at_min_exposure"] and r.get("d_edge_mm") and r["d_edge_mm"] > 0.5]


def diam(img, smooth, level):
    c = np.median(np.r_[img[:40, :40].ravel(), img[:40, -40:].ravel(), img[-40:, :40].ravel(), img[-40:, -40:].ravel()])
    sm = ndimage.uniform_filter(img - c, size=smooth)
    m = ndimage.binary_fill_holes(sm > 0.2 * np.percentile(sm, 99.9)); lab, n = ndimage.label(m)
    m = lab == (1 + np.argmax(ndimage.sum(m, lab, range(1, n + 1))))
    yy, xx = np.nonzero(m); cy, cx = yy.mean(), xx.mean(); r_out = np.sqrt(m.sum() / np.pi)
    ang = np.linspace(0, 2 * np.pi, 180, endpoint=False); rr = np.arange(0.4 * r_out, 1.35 * r_out + 4, 0.25); pts = []
    for a in ang:
        xs, ys = cx + rr * np.cos(a), cy + rr * np.sin(a)
        prof = ndimage.map_coordinates(sm, [ys, xs], order=1)
        lev_in = np.median(prof[(rr > 0.85 * r_out) & (rr < 0.94 * r_out)]); lev_out = np.median(prof[rr > 1.2 * r_out + 2])
        thr = lev_out + level * (lev_in - lev_out)
        k = np.where((prof[:-1] >= thr) & (prof[1:] < thr) & (rr[:-1] > 0.8 * r_out))[0]
        if k.size:
            i = k[0]; f = (prof[i] - thr) / (prof[i] - prof[i + 1]); r = rr[i] + f * (rr[i + 1] - rr[i])
            pts.append(r)
    return 2 * np.median(pts) * PIX


x = np.array([r["x_mm"] for r in ok]); exp_ = np.array([r["exposure_us"] for r in ok]); pk = np.array([r["peak_fraction"] for r in ok])
cen = np.array([r["centroid_px"] for r in ok])
variants = {f"s{s}_l{int(l * 100)}": (s, l) for s in (3, 5, 9) for l in (0.5, 0.3)}
res = {"x_mm": x.tolist(), "exposure_us": exp_.tolist(), "peak": pk.tolist(), "centroid_px": cen.tolist(), "variants": {}}
for name, (s, l) in variants.items():
    d = np.array([diam(fits.getdata(F / f"x{r['x_mm']:07.3f}.fits").astype(float), s, l) for r in ok])
    c = np.polyfit(x, d, 1); rsd = d - np.polyval(c, x)
    res["variants"][name] = {"d_mm": d.tolist(), "slope": c[0], "F": 1 / c[0], "x_focus": -c[1] / c[0], "rms_um": float(np.std(rsd) * 1e3),
                             "resid_um": (rsd * 1e3).tolist()}
    print(f"{name}: F/{1 / c[0]:.3f}  focus {-c[1] / c[0]:.2f} mm  rms {np.std(rsd) * 1e3:.1f} um")
r_pk = np.corrcoef(pk, res["variants"]["s5_l50"]["resid_um"])[0, 1]
print("correlation of the s5_l50 residual with the peak level:", round(r_pk, 2)); res["corr_resid_peak_s5_l50"] = float(r_pk)
print("centroid drift over the scan [px]:", np.round(cen[-1] - cen[0], 1))
(F / "edge_check.json").write_text(json.dumps(res, indent=1, default=float))
fig, ax = plt.subplots(2, 1, figsize=(9, 6), sharex=True)
for name, v in res["variants"].items():
    ax[0].plot(x, v["resid_um"], "-", lw=1.2, label=f"{name}: F/{v['F']:.2f}")
for xe in x[1:][np.diff(exp_) != 0]:
    for a_ in ax: a_.axvline(xe - 0.5, color="#cccccc", lw=0.8)
ax[0].set_ylabel("edge-diameter residual [um]"); ax[0].legend(frameon=False, fontsize=7, ncol=3)
ax[0].set_title("edge residuals for smoothing (s, px) and edge level (l, %); grey = exposure changes", loc="left", fontsize=9)
ax[1].plot(x, pk, "o-", color="#6b6a63", ms=3); ax[1].set_ylabel("peak / full scale"); ax[1].set_xlabel("stage position [mm]")
for a_ in ax:
    a_.grid(color="#e4e3dc", lw=0.6)
    for s_ in ("top", "right"): a_.spines[s_].set_visible(False)
fig.tight_layout(); fig.savefig(F / "edge_check.png", dpi=120)
