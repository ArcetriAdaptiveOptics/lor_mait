"""Beam size from phone photos on 1 mm graph paper (data/20261022/photos_beam, 2026-10-22 ~15:05-15:08 CEST).

For each photo: beam mask from the red excess (R - G) at half maximum; ellipse from the second moments of the mask;
local grid pitch (px per mm) along the image x and y from the FFT of the paper profiles in a box around the beam
(beam pixels excluded). Beam axes converted with the pitch along each axis (perspective only partly corrected).
Writes beam_photos/ (overlay PNG) and beam_photos.json next to this script.
"""
import json
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
from PIL import Image, ImageOps
from scipy import ndimage

SRC = Path(__file__).resolve().parents[2] / "data" / "20261022" / "photos_beam"
OUT = Path(__file__).resolve().parent / "beam_photos"; OUT.mkdir(exist_ok=True)


def pitch(profile):
    """Dominant period [px] of a 1D paper profile (grid lines), between 15 and 200 px."""
    p = profile - ndimage.uniform_filter1d(profile, 201)
    f = np.abs(np.fft.rfft(p * np.hanning(p.size)))
    fr = np.fft.rfftfreq(p.size)
    ok = (fr > 1 / 200) & (fr < 1 / 15)
    k = np.argmax(np.where(ok, f, 0))
    # parabolic refinement of the peak
    if 0 < k < f.size - 1:
        a, b, c = f[k - 1], f[k], f[k + 1]
        k = k + 0.5 * (a - c) / (a - 2 * b + c)
    return 1 / (k / p.size)


res = {}
for fn in sorted(SRC.glob("*.jpg")):
    im = np.asarray(ImageOps.exif_transpose(Image.open(fn))).astype(float)
    R, G = im[..., 0], im[..., 1]
    ex = ndimage.gaussian_filter(R - G, 3)
    mask = ex > 0.5 * np.percentile(ex, 99.9)
    lab, n = ndimage.label(mask)
    mask = lab == (1 + np.argmax(ndimage.sum(mask, lab, range(1, n + 1))))
    mask = ndimage.binary_fill_holes(mask)
    yy, xx = np.nonzero(mask)
    cy, cx = yy.mean(), xx.mean()
    cov = np.cov(np.vstack([xx - cx, yy - cy])); ev, evec = np.linalg.eigh(cov)
    ax_px = 4 * np.sqrt(ev)                         # minor, major (uniform ellipse)
    ang = np.degrees(np.arctan2(evec[1, 1], evec[0, 1]))
    wx, wy = np.ptp(xx), np.ptp(yy)
    # local grid pitch from the green channel around the beam, beam masked out
    half = int(1.2 * max(wx, wy))
    y0, y1 = max(int(cy) - half, 0), min(int(cy) + half, G.shape[0])
    x0, x1 = max(int(cx) - half, 0), min(int(cx) + half, G.shape[1])
    box = G[y0:y1, x0:x1].copy(); bm = ndimage.binary_dilation(mask[y0:y1, x0:x1], iterations=15)
    box[bm] = np.nan
    prof_x = np.nanmean(box, axis=0); prof_y = np.nanmean(box, axis=1)
    prof_x = np.nan_to_num(prof_x, nan=np.nanmean(prof_x)); prof_y = np.nan_to_num(prof_y, nan=np.nanmean(prof_y))
    px_mm_x, px_mm_y = pitch(prof_x), pitch(prof_y)
    r = {"image_px": list(im.shape[:2]), "centre_px": [cx, cy], "extent_x_mm": wx / px_mm_x, "extent_y_mm": wy / px_mm_y,
         "px_per_mm_x": px_mm_x, "px_per_mm_y": px_mm_y, "ellipse_axes_px": ax_px[::-1].tolist(), "ellipse_angle_deg": ang,
         "area_equivalent_mm": 2 * np.sqrt(mask.sum() / np.pi / (px_mm_x * px_mm_y))}
    res[fn.name] = r
    print(f"{fn.name}: grid {px_mm_x:.1f} px/mm (x), {px_mm_y:.1f} px/mm (y); beam x {r['extent_x_mm']:.1f} mm, "
          f"y {r['extent_y_mm']:.1f} mm, area-equivalent {r['area_equivalent_mm']:.1f} mm; ellipse axis ratio "
          f"{ax_px[0] / ax_px[1]:.3f}, major at {ang:.0f} deg")
    fig, ax = plt.subplots(figsize=(5, 6.5))
    ax.imshow(im.astype(np.uint8))
    ax.contour(mask, levels=[0.5], colors="#00e5ff", linewidths=1)
    ax.set_xlim(cx - half, cx + half); ax.set_ylim(cy + half, cy - half)
    ax.set_title(f"{fn.name}\nbeam {r['extent_x_mm']:.1f} (x) x {r['extent_y_mm']:.1f} (y) mm; grid {px_mm_x:.0f}/{px_mm_y:.0f} px/mm",
                 fontsize=8)
    fig.tight_layout(); fig.savefig(OUT / fn.name.replace(".jpg", "_overlay.png"), dpi=100); plt.close(fig)
(Path(__file__).resolve().parent / "beam_photos.json").write_text(json.dumps(res, indent=1, default=float))
