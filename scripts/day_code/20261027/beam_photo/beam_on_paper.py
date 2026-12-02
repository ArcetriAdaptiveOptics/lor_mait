"""Beam diameter before OAP2 from a phone photo on mm graph paper (user, 27 Oct): grid period from the 2-D FFT of
the lit area (red channel, high-pass), beam edge as the 50 % point of radial profiles (background-subtracted, smoothed),
ellipse fit. Usage: python beam_on_paper.py <photo>."""
import sys
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
from PIL import Image
from scipy import ndimage

P = Path(sys.argv[1]); OUT = Path(__file__).resolve().parent
im = np.asarray(Image.open(P)).astype(float); red = im[..., 0]
sm = ndimage.gaussian_filter(red, 15)
# beam: brightest blob
thr = 0.5 * (np.percentile(sm, 99.5) + np.median(sm)); m = sm > thr
lab, n = ndimage.label(m); m = lab == (1 + np.argmax(ndimage.sum(m, lab, range(1, n + 1))))
cy, cx = ndimage.center_of_mass(m); r0 = np.sqrt(m.sum() / np.pi)
# grid period inside the beam (high-pass, Hann window)
h = int(0.6 * r0); crop = red[int(cy) - h:int(cy) + h, int(cx) - h:int(cx) + h]
hp = crop - ndimage.gaussian_filter(crop, 12); w = np.outer(np.hanning(2 * h), np.hanning(2 * h))
Fp = np.abs(np.fft.fftshift(np.fft.fft2(hp * w))); c = h
per = {}
for ax_, name in ((1, "x"), (0, "y")):
    prof = Fp[c, c + 3:] if ax_ == 1 else Fp[c + 3:, c]
    # sum a few rows/cols around the axis for robustness
    prof = (Fp[c - 2:c + 3, c + 3:].sum(0) if ax_ == 1 else Fp[c + 3:, c - 2:c + 3].sum(1))
    k = np.argmax(prof[:len(prof) // 2]) + 3
    # parabolic refinement
    y0, y1, y2 = prof[k - 4], prof[k - 3], prof[k - 2]
    kk = k + 0.5 * (y0 - y2) / (y0 - 2 * y1 + y2)
    per[name] = 2 * h / kk
print("grid period [px]: x %.2f  y %.2f" % (per["x"], per["y"]))
# edge: radial profiles of the smoothed red channel (smoothing larger than the grid period)
sm2 = ndimage.gaussian_filter(red, 0.8 * max(per.values()))
bg = np.median(sm2[np.hypot(*np.indices(red.shape) - np.array([cy, cx])[:, None, None]) > 1.8 * r0])
pts = []
for a in np.linspace(0, 2 * np.pi, 360, endpoint=False):
    rr = np.arange(0.5 * r0, 1.5 * r0, 1.0); xs, ys = cx + rr * np.cos(a), cy + rr * np.sin(a)
    pr = ndimage.map_coordinates(sm2, [ys, xs], order=1)
    lin = np.median(pr[(rr > 0.75 * r0) & (rr < 0.85 * r0)]); lout = np.median(pr[rr > 1.3 * r0])
    t = 0.5 * (lin + lout); k = np.where((pr[:-1] >= t) & (pr[1:] < t) & (rr[:-1] > 0.85 * r0))[0]
    if k.size:
        i = k[0]; f = (pr[i] - t) / (pr[i] - pr[i + 1]); r = rr[i] + f
        pts.append((cx + r * np.cos(a) - cx, cy + r * np.sin(a) - cy))
p = np.array(pts); ex, ey = p[:, 0] / per["x"], p[:, 1] / per["y"]       # mm
A = np.column_stack([ex ** 2, ex * ey, ey ** 2, ex, ey]); cc = np.linalg.lstsq(A, np.ones_like(ex), rcond=None)[0]
M = np.array([[cc[0], cc[1] / 2], [cc[1] / 2, cc[2]]]); x0 = np.linalg.solve(2 * M, -cc[3:5])
ev, V = np.linalg.eigh(M / (1 + x0 @ M @ x0)); ax2 = 2 / np.sqrt(ev)
ang = np.degrees(np.arctan2(V[1, 0], V[0, 0]))
dx = np.ptp(ex); dy = np.ptp(ey)
print("beam ellipse axes [mm]: %.2f x %.2f (axis of the first at %.0f deg from image x); mean %.2f mm" % (ax2[0], ax2[1], ang, np.sqrt(ax2[0] * ax2[1])))
print("extent along image x / y [mm]: %.2f / %.2f" % (dx, dy))
fig, axs = plt.subplots(1, 2, figsize=(11, 5.5))
y0_, x0_ = int(cy - 1.6 * r0), int(cx - 1.6 * r0)
axs[0].imshow(im[y0_:int(cy + 1.6 * r0), x0_:int(cx + 1.6 * r0)].astype(np.uint8))
axs[0].plot(p[:, 0] + cx - x0_, p[:, 1] + cy - y0_, ".", color="#2a78d6", ms=2)
axs[0].set_title("photo (crop) and 50 % edge points", loc="left", fontsize=9); axs[0].axis("off")
axs[1].imshow(np.log1p(Fp), cmap="gray"); axs[1].set_title(f"FFT of the grid inside the beam: period x {per['x']:.1f}, y {per['y']:.1f} px",
                                                          loc="left", fontsize=9); axs[1].axis("off")
fig.suptitle(f"{P.name}: beam {ax2[0]:.2f} x {ax2[1]:.2f} mm (50 % edge), grid assumed 1 mm", fontsize=10)
fig.tight_layout(); fig.savefig(OUT / f"{P.stem}_analysis.png", dpi=100)
