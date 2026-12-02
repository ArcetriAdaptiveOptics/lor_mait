# -*- coding: utf-8 -*-
"""Shadow of the central hole (45 deg holed flat) against the pupil centre in the defocused GC1350 frames, with the
field lens (17 Nov) and without it (11 Nov), log 20261117 §1.3.

Per frame (light minus shutter dark, smoothed 2 px): pupil = filled region above 50 % of the 99th percentile; its
centre = centroid of the filled mask, its radius R = sqrt(area / pi); hole = largest region below 55 % of the median
inside the pupil (closed and filled: far from focus the shadow is a dark ring around a bright diffraction spot), within 0.35 R of the pupil centre; offset hole - pupil centre in % of the pupil diameter (sensor
x, y). Frames at least 10 mm from the focus (beam >= 0.55 mm). On opposite sides of the focus the image is inverted,
so the offset changes sign.
usage: python gc_hole.py   -> gc_hole.out / .json / .png next to this script
"""
import json
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import numpy as np  # noqa: E402
from astropy.io import fits  # noqa: E402
from scipy import ndimage  # noqa: E402

OUT = Path(__file__).resolve().parent; ROOT = OUT.parents[2]
SCANS = {"17 Nov, field lens (focus 12.3 mm)": (ROOT / "data/20261117/state/fn_scan_fullFL_170856", 12.3),
         "11 Nov, no field lens (focus 7.2 mm)": (ROOT / "data/20261111/fnum/fn_scan_rep6_180631", 7.2)}
L, R, show = [], {}, {}
for name, (d, xf) in SCANS.items():
    rows = []
    for f in sorted(d.glob("x*.fits")):
        x = fits.getheader(f)["STAGEPOS"]
        if abs(x - xf) < 10:
            continue
        img = ndimage.gaussian_filter(fits.getdata(f).astype(float) - fits.getdata(d / "dark" / f.name).astype(float), 2)
        pup = ndimage.binary_fill_holes(img > 0.5 * np.percentile(img, 99))
        lab, n = ndimage.label(pup); pup = lab == (np.argmax(ndimage.sum(pup, lab, range(1, n + 1))) + 1)
        cy, cx = ndimage.center_of_mass(pup); rad = np.sqrt(pup.sum() / np.pi)
        Y, X = np.indices(img.shape); med = np.median(img[pup])
        hole = (img < 0.55 * med) & pup & (np.hypot(X - cx, Y - cy) < 0.35 * rad)
        hole = ndimage.binary_fill_holes(ndimage.binary_closing(hole, iterations=2))   # the shadow has a bright centre spot
        lab, n = ndimage.label(hole)
        if n == 0:
            continue
        k = np.argmax(ndimage.sum(hole, lab, range(1, n + 1))) + 1; hy, hx = ndimage.center_of_mass(lab == k)
        rows.append({"x_mm": x, "D_px": 2 * rad, "pupil_px": [cx, cy], "hole_px": [hx, hy],
                     "off_pct": [100 * (hx - cx) / (2 * rad), 100 * (hy - cy) / (2 * rad)]})
        if abs(x - 50) < 0.2 or abs(x) < 0.2:
            show[(name, round(x))] = (img, rows[-1])
    R[name] = rows
    for side, sel in (("before focus (stage < focus)", [r for r in rows if r["x_mm"] < xf]), ("after focus (stage > focus)", [r for r in rows if r["x_mm"] > xf])):
        if not sel:
            continue
        o = np.array([r["off_pct"] for r in sel])
        L.append(f"{name}, {side}: {len(sel)} frames {sel[0]['x_mm']:.0f}-{sel[-1]['x_mm']:.0f} mm, hole - pupil centre "
                 f"({o[:, 0].mean():+.2f}, {o[:, 1].mean():+.2f}) % of D, sd ({o[:, 0].std():.2f}, {o[:, 1].std():.2f})")
(OUT / "gc_hole.out").write_text("\n".join(L) + "\n", encoding="utf-8"); print("\n".join(L))
json.dump(R, open(OUT / "gc_hole.json", "w"), indent=1)
fig, ax = plt.subplots(1, len(show) + 1, figsize=(5 * (len(show) + 1), 5))
for a, ((name, x), (img, r)) in zip(ax, show.items()):
    cx, cy = r["pupil_px"]; h = 0.65 * r["D_px"]
    a.imshow(img, cmap="gray", vmin=0, vmax=np.percentile(img, 99.5)); a.set_xlim(cx - h, cx + h); a.set_ylim(cy + h, cy - h)
    a.plot(cx, cy, "o", mfc="none", color="#2ca02c", ms=12, mew=2, label="pupil centre")
    a.plot(*r["hole_px"], "x", color="#e67e22", ms=12, mew=2, label="hole shadow centre")
    a.set_title(f"{name.split(' (')[0]}, stage {x} mm\nhole - pupil ({r['off_pct'][0]:+.1f}, {r['off_pct'][1]:+.1f}) % of D", fontsize=9)
    a.legend(fontsize=7, loc="lower left"); a.set_xlabel("GC1350 x (px)"); a.set_ylabel("y (px)")
a = ax[-1]
for (name, rows), col in zip(R.items(), ("#c0392b", "#1f6fb5")):
    x = [r["x_mm"] for r in rows]; o = np.array([r["off_pct"] for r in rows])
    a.plot(x, o[:, 0], "o", color=col, ms=4, label=f"{name.split(' (')[0]}: x"); a.plot(x, o[:, 1], "s", mfc="none", color=col, ms=4, label=f"{name.split(' (')[0]}: y")
a.axhline(0, color="k", lw=0.6); a.set_xlabel("stage position (mm)"); a.set_ylabel("hole - pupil centre (% of pupil diameter)")
a.legend(fontsize=7); a.grid(alpha=.3); a.set_title("offset along the scans (far from focus)", fontsize=9)
fig.tight_layout(); fig.savefig(OUT / "gc_hole.png", dpi=95)
