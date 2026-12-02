# -*- coding: utf-8 -*-
"""[25 Nov 2026: copy (title: date and DM flat of 25 Nov) of data/20261118/fnum/focus_montage.py (log 20261125 §4).] GC1350 beam around focus, 18 Nov 2026 cone scan (log 20261118 §11): mean frame minus the shutter dark at the same
stage position, 0.5 x 0.5 mm around the centroid, each panel normalised to its own peak, plus second moments along the
camera x and y axes against the stage position (an astigmatic beam has its x and y minima at different positions:
two line foci).
usage: python focus_montage.py SCAN_FOLDER  -> focus_montage.png / .out next to this script"""
import sys
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import numpy as np  # noqa: E402
from astropy.io import fits  # noqa: E402

OUT = Path(__file__).resolve().parent; S = Path(sys.argv[1]).resolve(); PIX = 4.65e-3
files = sorted(S.glob("x*.fits"))


def load(f):
    img = fits.getdata(f).astype(float); d = S / "dark" / f.name
    return img - (fits.getdata(d).astype(float) if d.exists() else np.median(img)), fits.getheader(f)["STAGEPOS"]


xs, sx, sy = [], [], []
for f in files:
    d, x = load(f); w = np.where(d > 0.05 * d.max(), d, 0); Y, X = np.indices(d.shape); W = w.sum()
    cx, cy = (w * X).sum() / W, (w * Y).sum() / W
    xs.append(x); sx.append(np.sqrt((w * (X - cx) ** 2).sum() / W) * PIX); sy.append(np.sqrt((w * (Y - cy) ** 2).sum() / W) * PIX)
xs, sx, sy = map(np.array, (xs, sx, sy))
SHOW = [6, 8, 9, 10, 12, 14, 16, 18, 22]
fig = plt.figure(figsize=(15, 8)); gs = fig.add_gridspec(2, len(SHOW))
for i, xv in enumerate(SHOW):
    f = files[int(np.argmin([abs(load(ff)[1] - xv) for ff in files]))] if False else min(files, key=lambda ff: abs(float(ff.stem[1:]) - xv))
    d, x = load(f); cy, cx = np.unravel_index(np.argmax(d), d.shape); h = 54
    a = fig.add_subplot(gs[0, i]); a.imshow(d[max(cy - h, 0):cy + h, max(cx - h, 0):cx + h] / d.max(), cmap="magma", extent=[-h * PIX, h * PIX, h * PIX, -h * PIX])
    a.set_title(f"stage {x:.1f} mm", fontsize=9); a.set_xticks([-0.2, 0, 0.2]); a.set_yticks([-0.2, 0, 0.2]); a.tick_params(labelsize=7)
a = fig.add_subplot(gs[1, :])
a.plot(xs, 1e3 * sx, "o-", ms=3, color="#d62728", label="second-moment radius along GC x")
a.plot(xs, 1e3 * sy, "s-", ms=3, color="#1f6fb5", label="second-moment radius along GC y")
kx, ky = np.argmin(sx), np.argmin(sy)
a.axvline(xs[kx], color="#d62728", ls=":"); a.axvline(xs[ky], color="#1f6fb5", ls=":")
a.set_xlabel("stage position (mm)"); a.set_ylabel("radius (um)"); a.set_ylim(0, 400); a.grid(alpha=.3); a.legend(fontsize=9)
a.set_title(f"minimum along x at {xs[kx]:.1f} mm, along y at {xs[ky]:.1f} mm: separation {abs(xs[kx] - xs[ky]):.1f} mm", fontsize=10)
fig.suptitle("GC1350 beam through focus, 25 Nov 2026, HeNe (new tube), field lens in, GC in reflection on pellicle 2, DM on the Fizeau flat\n"
             "top: frames (mean - dark, 0.5 x 0.5 mm, each normalised to its peak); bottom: x and y widths against stage position",
             fontsize=11, weight="bold")
fig.tight_layout(rect=(0, 0, 1, 0.92)); fig.savefig(OUT / "focus_montage.png", dpi=90)
s = f"x minimum {xs[kx]:.2f} mm ({1e3 * sx[kx]:.0f} um), y minimum {xs[ky]:.2f} mm ({1e3 * sy[ky]:.0f} um), separation {abs(xs[kx] - xs[ky]):.2f} mm"
print(s); (OUT / "focus_montage.out").write_text(s + "\n", encoding="utf-8")
