# -*- coding: utf-8 -*-
"""Centre distances of the 5-hole mask from the plain microscope photo (12 Nov 2026), corner holes cut by the border.

Each hole edge = contour of the smoothed grey image at level THR; contour points within 4 px of the photo border are
dropped (there the contour follows the border, not the hole); an ellipse is fitted to the rest (algebraic fit,
skimage). Repeated for THR = 15..45 to see how much the edge definition moves the centres.
Check against the user's microscope edge distances (las_mask_mark.jpg): hole widths between parallel tangents,
[10] C along the UL-LR diagonal 1429.78 um, [4]-[3] C along the UR-LL diagonal 2493.06 um, [13] UR along UR-LL
2540.30 um, [6]-[5] LL along UR-LL 2609.77 um; and the gaps [3] C-UR 5395.25, [5] C-LL 5365.02 um (my reading of the
marks). Scale: 2000 um bar = 238 px.
Output: mask5_centres.out / .json / .png
"""
import json
import warnings
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
from PIL import Image
from scipy import ndimage
from skimage import measure

warnings.filterwarnings("ignore")
OUT = Path(__file__).resolve().parent; ROOT = OUT.parents[2]
im = np.asarray(Image.open(ROOT / "data/photos/las_mask.jpg").convert("RGB")).astype(float)
g = ndimage.gaussian_filter(im.mean(2), 1.0); H, W = g.shape
UM = 2000.0 / 238
SEED = {"C": (765, 1005), "UL": (121, 380), "UR": (118, 1672), "LL": (1414, 333), "LR": (1407, 1629)}
THRS = (15, 20, 25, 30, 35, 40, 45)


def fit(thr):
    m = ndimage.binary_opening(g < thr, iterations=3); lab, _ = ndimage.label(m); out = {}
    for k, (y0, x0) in SEED.items():
        reg = ndimage.binary_fill_holes(lab == lab[y0, x0])
        c = max(measure.find_contours(np.pad(reg.astype(float), 1), 0.5), key=len) - 1
        keep = (c[:, 0] > 4) & (c[:, 0] < H - 5) & (c[:, 1] > 4) & (c[:, 1] < W - 5)
        p = c[keep][:, ::-1]
        e = measure.EllipseModel(); e.estimate(p)
        xc, yc, a, b, th = e.params
        out[k] = dict(xc=xc, yc=yc, a=a, b=b, th=th, n=int(keep.sum()), cut=float(1 - keep.mean()),
                      rms=float(np.sqrt(np.mean(e.residuals(p) ** 2))), pts=p)
    return out


def width(e, u):
    """distance between the two tangents of ellipse e perpendicular to unit vector u (um)."""
    c, s = np.cos(e["th"]), np.sin(e["th"])
    return 2 * np.sqrt((e["a"] * (u[0] * c + u[1] * s)) ** 2 + (e["b"] * (-u[0] * s + u[1] * c)) ** 2) * UM


def unit(e1, e2):
    v = np.array([e2["xc"] - e1["xc"], e2["yc"] - e1["yc"]]); return v / np.hypot(*v)


R, L = {}, [f"scale {UM:.4f} um/px"]
PAIRS = [("C", "UL"), ("C", "UR"), ("C", "LL"), ("C", "LR"), ("UL", "LR"), ("UR", "LL"), ("UL", "UR"), ("LL", "LR"),
         ("UL", "LL"), ("UR", "LR")]
for t in THRS:
    F = fit(t); R[t] = F
    d = {f"{p}-{q}": float(np.hypot(F[p]["xc"] - F[q]["xc"], F[p]["yc"] - F[q]["yc"]) * UM) for p, q in PAIRS}
    uD, uA = unit(F["UL"], F["LR"]), unit(F["UR"], F["LL"])
    chk = {"[10] C width UL-LR": (width(F["C"], uD), 1429.78), "[4]-[3] C width UR-LL": (width(F["C"], uA), 2493.06),
           "[13] UR width UR-LL": (width(F["UR"], uA), 2540.30), "[6]-[5] LL width UR-LL": (width(F["LL"], uA), 2609.77),
           "[3] gap C-UR": (d["C-UR"] - width(F["C"], uA) / 2 - width(F["UR"], uA) / 2, 5395.25),
           "[5] gap C-LL": (d["C-LL"] - width(F["C"], uA) / 2 - width(F["LL"], uA) / 2, 5365.02)}
    R[t] = dict(fit=F, d=d, chk={k: v[0] for k, v in chk.items()})
    L.append(f"\nthreshold {t}: " + ", ".join(f"{k} cut {F[k]['cut'] * 100:.0f}% rms {F[k]['rms']:.2f}px" for k in SEED))
    L.append("  centre distances (um): " + "  ".join(f"{k} {v:.0f}" for k, v in d.items()))
    L.append("  check vs user (mine - user, um): " + "  ".join(f"{k} {v[0] - v[1]:+.0f}" for k, v in chk.items()))
# summary: thresholds whose checks are closest to the user's edges
score = {t: np.sqrt(np.mean([(R[t]["chk"][k] - u) ** 2 for k, u in
                             (("[10] C width UL-LR", 1429.78), ("[4]-[3] C width UR-LL", 2493.06),
                              ("[13] UR width UR-LL", 2540.30), ("[6]-[5] LL width UR-LL", 2609.77))])) for t in THRS}
L.append("\nRMS of (my width - user width) per threshold: " + "  ".join(f"{t}: {s:.0f}" for t, s in score.items()))
GOOD = [t for t in THRS if max(e["rms"] for e in R[t]["fit"].values()) < 10]
L.append(f"\ncentre distances, mean and range over the edge levels where every ellipse fits within 10 px rms {GOOD} (um):")
summ = {}
for k in R[THRS[0]]["d"]:
    v = np.array([R[t]["d"][k] for t in GOOD]); summ[k] = [float(v.mean()), float(v.min()), float(v.max())]
    L.append(f"  {k:6s} {v.mean():8.0f}   range {v.min():.0f}-{v.max():.0f} ({v.max() - v.min():.0f})")
(OUT / "mask5_centres.out").write_text("\n".join(L) + "\n", encoding="utf-8"); print("\n".join(L))
json.dump({"um_per_px": UM, "summary_um": summ, "score": score,
           "per_threshold": {t: {"d": R[t]["d"], "chk": R[t]["chk"],
                                 "fit": {k: {kk: vv for kk, vv in e.items() if kk != "pts"} for k, e in R[t]["fit"].items()}}
                             for t in THRS}}, open(OUT / "mask5_centres.json", "w"), indent=1, default=float)
fig, ax = plt.subplots(figsize=(11, 8.3)); ax.imshow(im.astype(np.uint8))
tt = np.linspace(0, 2 * np.pi, 200)
for k, e in R[30]["fit"].items():
    ax.plot(e["pts"][:, 0], e["pts"][:, 1], ".", color="#2ca02c", ms=1.5)
    c, s = np.cos(e["th"]), np.sin(e["th"])
    ax.plot(e["xc"] + e["a"] * np.cos(tt) * c - e["b"] * np.sin(tt) * s, e["yc"] + e["a"] * np.cos(tt) * s + e["b"] * np.sin(tt) * c,
            "-", color="#ff7f0e", lw=1)
    ax.plot(e["xc"], e["yc"], "+", color="#ff7f0e", ms=14, mew=2); ax.text(e["xc"] + 40, e["yc"] + 70, k, color="#ff7f0e", fontsize=12, weight="bold")
for p, q in (("UL", "LR"), ("UR", "LL")):
    ax.plot([R[30]["fit"][p]["xc"], R[30]["fit"][q]["xc"]], [R[30]["fit"][p]["yc"], R[30]["fit"][q]["yc"]], "--", color="w", lw=0.8)
ax.set_xlim(-150, W + 150); ax.set_ylim(H + 150, -150)
ax.set_title(f"5-hole mask: edge points used (green, grey level 30, points on the photo border dropped), fitted ellipses and "
             f"centres (orange)\nUL-LR {summ['UL-LR'][0]:.0f} µm, UR-LL {summ['UR-LL'][0]:.0f} µm (mean over edge levels {GOOD[0]}-{GOOD[-1]})", fontsize=9)
fig.tight_layout(); fig.savefig(OUT / "mask5_centres.png", dpi=110)
