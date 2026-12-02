# -*- coding: utf-8 -*-
"""Centres of the five holes of the 5-pin DM mask from the user's microscope photo (12 Nov 2026).

Input:  data/photos/las_mask.jpg (clean), data/photos/las_mask_mark.jpg (user's edge distances, for reference)
Method: holes = dark connected regions (grey < THR, opened 3 px); centre and axes from an ellipse fitted to the
        sub-pixel boundary (contour at grey level THR); scale from the 2000 um bar (blue pixels).
Output: mask5_holes.json / .out / .png next to this script.
"""
import json
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
from PIL import Image
from scipy import ndimage
from skimage import measure

OUT = Path(__file__).resolve().parent
ROOT = OUT.parents[2]
im = np.asarray(Image.open(ROOT / "data/photos/las_mask.jpg").convert("RGB")).astype(float)
g = ndimage.gaussian_filter(im.mean(2), 1.0)
blue = (im[..., 2] > 150) & (im[..., 0] < 80) & (im[..., 1] < 80)
xs = np.nonzero(blue)[1]
bar_px = xs.max() - xs.min() + 1
UM = 2000.0 / bar_px
L = [f"scale bar {bar_px} px = 2000 um -> {UM:.3f} um/px (+-1 px = +-{100 / bar_px:.2f} %)"]
NAMES = {"C": (765, 1005), "UL": (121, 380), "UR": (118, 1672), "LL": (1414, 333), "LR": (1407, 1629)}
res = {}
for thr in (20, 30, 40):
    m = ndimage.binary_opening(g < thr, iterations=3)
    lab, n = ndimage.label(m)
    for k, (y0, x0) in NAMES.items():
        reg = lab == lab[y0, x0]
        reg = ndimage.binary_fill_holes(reg)
        touches = bool(reg[0].any() or reg[-1].any() or reg[:, 0].any() or reg[:, -1].any())
        cs = measure.find_contours(np.pad(reg.astype(float), 1), 0.5)
        c = max(cs, key=len) - 1
        e = measure.EllipseModel(); e.estimate(c[:, ::-1])
        xc, yc, a, b, th = e.params
        res.setdefault(k, {})[thr] = dict(xc=xc, yc=yc, a=max(a, b), b=min(a, b), touches=touches,
                                          area_px=int(reg.sum()), contour=c)
for k in NAMES:
    for thr in (20, 30, 40):
        r = res[k][thr]
        L.append(f"{k:2s} thr {thr}: centre x {r['xc']:7.1f} y {r['yc']:7.1f} px, axes {2 * r['a'] * UM:6.0f} x "
                 f"{2 * r['b'] * UM:6.0f} um{'  TOUCHES IMAGE BORDER' if r['touches'] else ''}")
L.append("\ncentre distances (um), threshold 20 / 30 / 40:")
pairs = [("C", "UL"), ("C", "UR"), ("C", "LL"), ("C", "LR"), ("UL", "UR"), ("LL", "LR"), ("UL", "LL"), ("UR", "LR"),
         ("UL", "LR"), ("UR", "LL")]
dist = {}
for p, q in pairs:
    d = [np.hypot(res[p][t]["xc"] - res[q][t]["xc"], res[p][t]["yc"] - res[q][t]["yc"]) * UM for t in (20, 30, 40)]
    dist[f"{p}-{q}"] = d
    L.append(f"  {p:2s}-{q:2s} " + " / ".join(f"{x:7.0f}" for x in d) + f"   spread {max(d) - min(d):4.0f}")
(OUT / "mask5_holes.out").write_text("\n".join(L) + "\n", encoding="utf-8"); print("\n".join(L))
json.dump({"um_per_px": UM, "bar_px": int(bar_px),
           "holes": {k: {t: {kk: vv for kk, vv in r.items() if kk != "contour"} for t, r in v.items()} for k, v in res.items()},
           "dist_um": dist}, open(OUT / "mask5_holes.json", "w"), indent=1, default=float)
fig, ax = plt.subplots(figsize=(10, 7.5))
ax.imshow(im.astype(np.uint8))
for k, v in res.items():
    c = v[30]["contour"]; ax.plot(c[:, 1], c[:, 0], "-", color="#2ca02c", lw=1)
    ax.plot(v[30]["xc"], v[30]["yc"], "+", color="#ff7f0e", ms=14, mew=2)
    ax.text(v[30]["xc"] + 40, v[30]["yc"] - 40, k, color="#ff7f0e", fontsize=12, weight="bold")
for p, q in pairs[:4]:
    ax.plot([res[p][30]["xc"], res[q][30]["xc"]], [res[p][30]["yc"], res[q][30]["yc"]], "--", color="#ff7f0e", lw=1)
    ax.text((res[p][30]["xc"] + res[q][30]["xc"]) / 2, (res[p][30]["yc"] + res[q][30]["yc"]) / 2,
            f"{dist[f'{p}-{q}'][1]:.0f} µm", color="w", fontsize=10, bbox=dict(fc="k", alpha=0.6))
ax.set_title(f"5-pin mask (microscope photo of 12 Nov): hole edges (green, grey level 30) and centres (orange); "
             f"{UM:.2f} µm per pixel", fontsize=9)
ax.axis("off"); fig.tight_layout(); fig.savefig(OUT / "mask5_holes.png", dpi=110)
