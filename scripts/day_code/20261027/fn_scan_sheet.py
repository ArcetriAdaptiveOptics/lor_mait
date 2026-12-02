"""Contact sheet of the frames of a stage scan (FITS files of fn_scan.py) as PNG, for the log: every STEP-th frame,
each cropped around the beam centroid to a common field and shown on a linear and on a sqrt stretch (edge and wings).
Usage: python fn_scan_sheet.py <scan folder> [EVERY]. Writes frames_sheet.png in the scan folder."""
import sys
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
from astropy.io import fits

F = Path(sys.argv[1]); EVERY = int(sys.argv[2]) if len(sys.argv) > 2 else 4; PIX = 4.65e-3
files = sorted(F.glob("x*.fits"))[::EVERY]
heads = [fits.getheader(f) for f in files]; imgs = [fits.getdata(f).astype(float) for f in files]
half = 0
for im in imgs:
    b = im - np.median(im[:40, :40]); yy, xx = np.nonzero(b > 0.1 * np.percentile(b, 99.9))
    half = max(half, int(0.6 * max(np.ptp(yy), np.ptp(xx)) + 20))
n = len(files); cols = min(n, 6); rows = int(np.ceil(n / cols))
fig, axs = plt.subplots(2 * rows, cols, figsize=(2.4 * cols, 2.55 * 2 * rows), squeeze=False)
for a_ in axs.ravel():
    a_.axis("off")
for i, (im, h) in enumerate(zip(imgs, heads)):
    b = im - np.median(np.r_[im[:40, :40].ravel(), im[-40:, -40:].ravel()])
    yy, xx = np.indices(b.shape); w = np.clip(b, 0, None); w[w < 0.05 * w.max()] = 0
    cy, cx = int((w * yy).sum() / w.sum()), int((w * xx).sum() / w.sum())
    y0, y1, x0, x1 = max(cy - half, 0), min(cy + half, b.shape[0]), max(cx - half, 0), min(cx + half, b.shape[1])
    crop = b[y0:y1, x0:x1]; ext = [0, (x1 - x0) * PIX, 0, (y1 - y0) * PIX]
    r, c = divmod(i, cols)
    for k, (img, title) in enumerate(((crop / 4095, "linear"), (np.sqrt(np.clip(crop, 0, None) / 4095), "sqrt"))):
        a_ = axs[2 * r + k, c]; a_.imshow(img, cmap="gray", origin="lower", extent=ext, vmin=0, vmax=img.max())
        a_.set_title(f"x {h['STAGEPOS']:.2f} mm, {h['EXPUS'] / 1000:.2f} ms ({title})" if k == 0 else f"({title})", fontsize=7)
        a_.axis("on"); a_.tick_params(labelsize=5)
fig.suptitle(f"{F.name}: GC1350 frames (dark-corner subtracted), axes in mm; source: {heads[0].get('SOURCE', '?')}", fontsize=9)
fig.tight_layout(); fig.savefig(F / "frames_sheet.png", dpi=95)
print("saved", F / "frames_sheet.png", n, "frames")
