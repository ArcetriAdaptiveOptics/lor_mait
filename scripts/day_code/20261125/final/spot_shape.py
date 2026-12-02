# -*- coding: utf-8 -*-
"""[25 Nov 2026: copy of data/20261118/state/spot_shape.py with the sets changed (log 20261125 §4).] Alvium spot shape: 18 Nov 16:15 (old HeNe tube) against 25 Nov 18:35 (new tube, final record before removal).
Mean frame minus dark, 41x41 px box on the centroid, pixels above 2 % of the peak: second-moment radius
r2 = sqrt(<dx^2 + dy^2>) (px), ellipticity e = (a - b) / (a + b) from the 2x2 moment matrix with the angle of the long
axis, peak fraction = peak / sum, all in Alvium px (2.74 um). Astigmatism or coma added upstream of the intermediate
focus (fibre off the OAP1 axis, DM tilt) would show as a larger r2, a higher e or a lower peak fraction.
usage: python spot_shape.py  -> spot_shape.out / .png next to this script"""
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import numpy as np  # noqa: E402
from astropy.io import fits  # noqa: E402

OUT = Path(__file__).resolve().parent; ROOT = OUT.parents[2]
SETS = [("18 Nov 2026 16:15, HeNe (old tube), field lens in,\nafter the re-alignment", ROOT / "data/20261118/state", "161550"),
        ("25 Nov 2026 18:35, HeNe (new tube), field lens in,\nDM Fizeau flat, final record", OUT, "183542")]
fig, ax = plt.subplots(1, 2, figsize=(10, 5)); L = []
for a, (lab, d, st) in zip(ax, SETS):
    m = fits.getdata(d / f"alvium_mean_{st}.fits").astype(float) - fits.getdata(d / f"alvium_dark_{st}.fits").astype(float)
    cy, cx = np.unravel_index(np.argmax(m), m.shape); H = 20; b = m[cy - H:cy + H + 1, cx - H:cx + H + 1].copy()
    b[b < 0.02 * b.max()] = 0; Y, X = np.indices(b.shape); w = b.sum()
    x0, y0 = (b * X).sum() / w, (b * Y).sum() / w; dx, dy = X - x0, Y - y0
    sxx, syy, sxy = (b * dx * dx).sum() / w, (b * dy * dy).sum() / w, (b * dx * dy).sum() / w
    ev, evec = np.linalg.eigh([[sxx, sxy], [sxy, syy]]); A, B = np.sqrt(ev[1]), np.sqrt(ev[0])
    ang = np.degrees(np.arctan2(evec[1, 1], evec[0, 1])); r2 = np.sqrt(sxx + syy); pf = b.max() / w
    s = (f"{lab.replace(chr(10), ' ')}: r2 {r2:.2f} px, axes {A:.2f} x {B:.2f} px, ellipticity {(A - B) / (A + B):.3f} "
         f"long axis {ang:+.0f} deg, peak fraction {pf:.3f}"); L.append(s); print(s)
    a.imshow(b[H - 10:H + 11, H - 10:H + 11] / b.max(), cmap="magma", extent=[-10.5, 10.5, 10.5, -10.5])
    a.set_title(f"{lab}\nr2 {r2:.2f} px, ellipticity {(A - B) / (A + B):.3f} at {ang:+.0f} deg, peak fraction {pf:.3f}", fontsize=9)
    a.set_xlabel("Alvium x - peak (px, 2.74 um)"); a.set_ylabel("Alvium y - peak (px)")
fig.suptitle("Alvium spot at the intermediate focus (mean of 20 frames - dark, normalised to the peak)", fontsize=11, weight="bold")
fig.tight_layout(rect=(0, 0, 1, 0.93)); fig.savefig(OUT / "spot_shape.png", dpi=100)
(OUT / "spot_shape.out").write_text("\n".join(L) + "\n", encoding="utf-8")
