"""Quick look: azimuthally averaged radial profiles of the fine-scan images (elliptical radius), to see Fresnel fringes."""
import json, sys
from pathlib import Path
import numpy as np
from astropy.io import fits
from scipy import ndimage
import matplotlib; matplotlib.use("Agg"); import matplotlib.pyplot as plt
F = Path(sys.argv[1]); PIX = 4.65e-3
rows = [json.loads(l) for l in (F / "scan.jsonl").read_text().splitlines() if l.strip()]
fig, ax = plt.subplots(figsize=(10, 5))
for r in rows[::6]:
    if not r.get("d_edge_mm"): continue
    img = fits.getdata(F / f"x{r['x_mm']:07.3f}.fits").astype(float)
    img -= r["background"]
    cx, cy = r["centroid_px"]; Y, X = np.indices(img.shape)
    rr = np.hypot(X - cx, Y - cy) * PIX
    R = r["d_edge_mm"] / 2
    b = np.arange(0, 1.5 * R, 0.25 * PIX)
    k = np.digitize(rr.ravel(), b); s = np.bincount(k, img.ravel(), len(b) + 1); n = np.bincount(k, None, len(b) + 1)
    p = s[1:len(b)] / np.maximum(n[1:len(b)], 1)
    ax.plot(b[:-1] / R, p / np.median(p[(b[:-1] > 0.3 * R) & (b[:-1] < 0.6 * R)]), lw=1, label=f"x {r['x_mm']:.0f} mm, R {R:.3f} mm")
ax.set_xlabel("r / R_edge50"); ax.set_ylabel("I / I(0.3-0.6 R)"); ax.legend(fontsize=7); ax.grid(alpha=.3)
fig.savefig(Path(__file__).parent / "look_profiles.png", dpi=110)
