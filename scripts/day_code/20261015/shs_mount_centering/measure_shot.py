"""Measure circle, crosshair, camera window and illuminated-pattern centre in the SHSWorks screenshot."""
import sys

import numpy as np
from PIL import Image, ImageDraw
from scipy import ndimage, optimize

path, out_npz, out_png = sys.argv[1:4]
img = Image.open(path).convert("RGB")
im = np.asarray(img).astype(int)
H, W, _ = im.shape
R, G, B = im[..., 0], im[..., 1], im[..., 2]
white = (R > 200) & (G > 200) & (B > 200)
dark = (R < 12) & (G < 12) & (B < 12)

# camera window: bounding box of the black region + the crosshair that splits it
filled = ndimage.binary_closing(dark | white, structure=np.ones((3, 3)), iterations=2)
lab, n = ndimage.label(dark)
big = np.argsort(ndimage.sum(dark, lab, range(1, n + 1)))[::-1][:2] + 1
ys, xs = np.nonzero(np.isin(lab, big))
x0, x1, y0, y1 = xs.min(), xs.max() + 1, ys.min(), ys.max()
x0 = min(x0, 304)                                          # left blob starts at the window edge
print(f"camera window: x {x0}..{x1} ({x1 - x0 + 1} px), y {y0}..{y1} ({y1 - y0 + 1} px)")

sub = white[y0:y1 + 1, x0:x1 + 1]
cols, rows = sub.sum(0), sub.sum(1)
cx = x0 + int(np.argmax(cols * (cols > 0.8 * (y1 - y0))))
cy = y0 + int(np.argmax(rows * (rows > 0.8 * (x1 - x0))))
print(f"crosshair x={cx}, y={cy}; window centre ({(x0 + x1) / 2:.1f}, {(y0 + y1) / 2:.1f})")

# circle fit on white ring pixels (not on the crosshair)
m = white.copy()
m[:, cx - 1:cx + 2] = False
m[cy - 1:cy + 2, :] = False
yy, xx = np.nonzero(m)
r0 = np.hypot(xx - 746, yy - 667)
sel = (r0 > 130) & (r0 < 160) & (xx > x0) & (xx < x1) & (yy > y0) & (yy < y1)
px, py = xx[sel].astype(float), yy[sel].astype(float)
res = optimize.least_squares(lambda p: np.hypot(px - p[0], py - p[1]) - p[2], [746, 667, 145])
ccx, ccy, rad = res.x
print(f"circle: centre ({ccx:.1f}, {ccy:.1f}) px, diameter {2 * rad:.1f} px")

# illuminated pattern = every lit pixel inside the window that is not an overlay line
lit = (R + G + B > 120)
lit[:y0, :] = lit[y1 + 1:, :] = False
lit[:, :x0] = lit[:, x1 + 1:] = False
lit[:, 1020:] = False                                      # strip covered by the wave-front window
lit[:, cx - 2:cx + 3] = False
lit[cy - 2:cy + 3, :] = False
ring = np.abs(np.hypot(*(np.indices(lit.shape)[::-1] - np.array([ccx, ccy])[:, None, None])) - rad) < 3
lit &= ~ring
for hx, hy in ((ccx - rad, ccy), (ccx + rad, ccy), (ccx, ccy - rad), (ccx, ccy + rad)):   # handles
    lit[int(hy) - 5:int(hy) + 6, int(hx) - 5:int(hx) + 6] = False
dens = ndimage.gaussian_filter(lit.astype(float), 10)
core = dens > 0.25 * dens.max()
ry, rx = np.nonzero(core)
mx, my = rx.mean(), ry.mean()
dxp, dyp = rx.max() - rx.min(), ry.max() - ry.min()
print(f"pattern: {lit.sum()} lit px; centre ({mx:.1f}, {my:.1f}) px; extent x {rx.min()}..{rx.max()} ({dxp} px), "
      f"y {ry.min()}..{ry.max()} ({dyp} px)")
np.savez(out_npz, x0=x0, x1=x1, y0=y0, y1=y1, cx=cx, cy=cy, ccx=ccx, ccy=ccy, rad=rad, mx=mx, my=my,
         dxp=dxp, dyp=dyp)

d = ImageDraw.Draw(img)
d.ellipse((ccx - rad, ccy - rad, ccx + rad, ccy + rad), outline=(0, 255, 0), width=2)
d.line((ccx - 12, ccy, ccx + 12, ccy), fill=(0, 255, 0), width=2)
d.line((ccx, ccy - 12, ccx, ccy + 12), fill=(0, 255, 0), width=2)
d.line((mx - 12, my, mx + 12, my), fill=(255, 0, 255), width=3)
d.line((mx, my - 12, mx, my + 12), fill=(255, 0, 255), width=3)
d.rectangle((rx.min(), ry.min(), rx.max(), ry.max()), outline=(255, 0, 255), width=1)
d.line((mx, my, ccx, ccy), fill=(255, 255, 0), width=2)
img.crop((x0 - 10, y0 - 10, x1 + 10, y1 + 10)).save(out_png)
