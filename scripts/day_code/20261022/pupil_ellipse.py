"""Ellipse fit of the SHS pupil (step 0, 20261022_131352_step0): outer edge from the lit lenslets."""
from pathlib import Path
import numpy as np
from scipy import ndimage
D = Path(__file__).resolve().parent / "20261022_131352_step0"
m = np.nan_to_num(np.load(D / "shs_intensity.npy").astype(float))
lit = m > 0.3 * np.percentile(m[m > 0], 90)
disc = ndimage.binary_fill_holes(ndimage.binary_closing(lit, iterations=2))
yy, xx = np.nonzero(disc)
cx, cy = xx.mean(), yy.mean()
cov = np.cov(np.vstack([xx - cx, yy - cy]))
ev, evec = np.linalg.eigh(cov)
axes = 4 * np.sqrt(ev)            # uniform ellipse: full axis = 4 sqrt(eigenvalue)
ang = np.degrees(np.arctan2(evec[1, 1], evec[0, 1]))
print(f"area-equivalent diameter {2 * np.sqrt(disc.sum() / np.pi):.2f} lenslets")
print(f"ellipse axes {axes[1]:.2f} x {axes[0]:.2f} lenslets (ratio {axes[0] / axes[1]:.3f}), major axis at {ang:.0f} deg from x")
print(f"extent: x {xx.max() - xx.min() + 1} lenslets, y {yy.max() - yy.min() + 1} lenslets; touches window: "
      f"top {yy.max() == m.shape[0] - 1}, bottom {yy.min() == 0}, left {xx.min() == 0}, right {xx.max() == m.shape[1] - 1}")
for a in axes[::-1]:
    print(f"  axis {a:.2f} lenslets = {a * 0.075:.3f} mm -> F/{50 / (a * 0.075):.2f}")
