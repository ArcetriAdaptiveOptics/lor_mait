"""F/# of the LED (and HeNe, when available) fine scans with every estimator used on 27 Oct: local-step edge at 50 / 30 %
(fn_scan_edge_check.py, smoothing 3/5/9 px), top-hat thresholds (fn_scan_threshold_check.py), Fresnel fit
(fresnel_fit.py, main spectrum), plus one profile showing where each estimator puts the edge.
Usage: python compare_estimators.py. Writes compare_estimators.png next to this script."""
import json
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
from astropy.io import fits
from scipy import ndimage

D = Path(__file__).resolve().parent; S = D.parent
SCANS = {"LED (MWWHF2, 780HP)": "fn_scan_diode2_fine_152940", "HeNe (630HP)": "fn_scan_fine_121858"}
BLUE, ORANGE, MUTED = "#2a78d6", "#eb6834", "#6b6a63"
fig, ax = plt.subplots(1, 2, figsize=(13, 4.6), gridspec_kw={"width_ratios": [1.4, 1]})
for k, (lab, sc) in enumerate(SCANS.items()):
    e = json.loads((S / sc / "edge_check.json").read_text())["variants"]
    t = json.loads((S / sc / "threshold_check.json").read_text())["threshold_fraction_of_peak"]
    fz = D / f"fresnel_fit_{sc}.json"
    names, vals = [], []
    for v in ("s3_l50", "s5_l50", "s9_l50", "s3_l30", "s5_l30", "s9_l30"):
        names.append(f"edge {v[-2:]} %, {v[1]} px"); vals.append(e[v]["F"])
    for th in ("0.05", "0.1", "0.2", "0.3", "0.5"):
        names.append(f"top-hat {th} x peak"); vals.append(t[th]["F"])
    if fz.exists():
        b = json.loads(fz.read_text())["bands"]; m = next(iter(b))
        names.append("Fresnel fit (source spectrum)"); vals.append(b[m]["F"])
    y = np.arange(len(names)) + (0.2 if k == 0 else -0.2)
    ax[0].barh(y, vals, height=0.38, color=BLUE if k == 0 else ORANGE, label=lab)
    for yi, v in zip(y, vals):
        if v < 19:
            ax[0].text(v + 0.03, yi, f"{v:.2f}", va="center", fontsize=6.5)
    ax[0].set_yticks(np.arange(len(names))); ax[0].set_yticklabels(names, fontsize=7.5)
ax[0].axvline(14.78, color=MUTED, ls="--", lw=1); ax[0].text(14.8, -0.9, "model, 23 mm stop: F/14.78", fontsize=7, color=MUTED)
ax[0].axvline(16.89, color=MUTED, ls=":", lw=1); ax[0].text(16.9, -0.9, "target F/16.89", fontsize=7, color=MUTED)
ax[0].set_xlim(14.5, 19); ax[0].invert_yaxis(); ax[0].set_xlabel("F/# (HeNe top-hat 0.3 and 0.5 off scale: 22.6, 41.2)")
ax[0].legend(frameon=False, fontsize=7.5, loc="lower right"); ax[0].set_title("same images, different edge estimators", loc="left", fontsize=9)
# one LED profile: where the estimators put the edge
fz = json.loads((D / "fresnel_fit_fn_scan_diode2_fine_152940.json").read_text()); b = fz["bands"][next(iter(fz["bands"]))]
i = int(np.argmin(np.abs(np.array(fz["x_mm"]) - 32)))
R50, Rg = fz["R50_mm"][i], b["Rg_mm"][i]
ax[1].axvline(R50, color=BLUE, lw=1.2, label=f"50 % of local step: {R50:.3f} mm")
ax[1].axvline(Rg, color=ORANGE, lw=1.6, label=f"Fresnel geometric radius R_g: {Rg:.3f} mm")
ax[1].set_title(f"LED, x = {fz['x_mm'][i]:.1f} mm: R_g / R50 = {Rg / R50:.3f}", loc="left", fontsize=9)
ax[1].set_xlabel("equivalent radius [mm]"); ax[1].legend(frameon=False, fontsize=7.5)
for a_ in ax:
    a_.grid(color="#e4e3dc", lw=0.6)
    for s_ in ("top", "right"): a_.spines[s_].set_visible(False)
# measured profile at that position (same elliptical-radius profile as fresnel_fit.py)
rows = [json.loads(l) for l in (S / "fn_scan_diode2_fine_152940" / "scan.jsonl").read_text().splitlines() if l.strip()]
r = min(rows, key=lambda q: abs(q["x_mm"] - fz["x_mm"][i]))
im = fits.getdata(S / "fn_scan_diode2_fine_152940" / f"x{r['x_mm']:07.3f}.fits").astype(float) - r["background"]
sm = ndimage.uniform_filter(im, 5); m = ndimage.binary_fill_holes(sm > 0.3 * np.percentile(sm, 99.9))
lab_, n = ndimage.label(m); m = lab_ == (1 + np.argmax(ndimage.sum(m, lab_, range(1, n + 1))))
yy, xx = np.nonzero(m); cy, cx = yy.mean(), xx.mean(); C = np.cov(np.vstack([xx - cx, yy - cy])); ev, V = np.linalg.eigh(C)
a, bb = np.sqrt(ev[::-1]); V = V[:, ::-1]; Y, X = np.indices(im.shape); dd = np.stack([X - cx, Y - cy], -1) @ V
re = np.sqrt((dd[..., 0] / a) ** 2 + (dd[..., 1] / bb) ** 2) * np.sqrt(a * bb) * 4.65e-3
edges = np.arange(0.5 * R50, 1.4 * R50, 0.5 * 4.65e-3); kk = np.digitize(re.ravel(), edges)
s = np.bincount(kk, im.ravel(), len(edges) + 1)[1:len(edges)]; nn = np.bincount(kk, None, len(edges) + 1)[1:len(edges)]
rc = 0.5 * (edges[1:] + edges[:-1]); g = nn > 5
ax[1].plot(rc[g], s[g] / nn[g], ".", color=MUTED, ms=2, label="measured profile")
ax[1].legend(frameon=False, fontsize=7.5)
fig.tight_layout(); fig.savefig(D / "compare_estimators.png", dpi=110)
print("saved", D / "compare_estimators.png")
