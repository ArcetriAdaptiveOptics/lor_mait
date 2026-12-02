"""Ghost check on the step-0 camera-1 crop (20261022_131544_step0): centroid vs threshold, secondary peak."""
from pathlib import Path
import json
import numpy as np
from scipy import ndimage
D = Path(__file__).resolve().parent / "20261022_131544_step0"
crop = np.load(D / "cam1_spot_crop.npy").astype(float)
x0, y0 = json.loads((D / "summary.json").read_text())["cam1"]["crop_origin_px"]
bkg = np.median(np.concatenate([crop[:10].ravel(), crop[-10:].ravel(), crop[:, :10].ravel(), crop[:, -10:].ravel()]))
noise = np.std(crop[:10]); d = ndimage.median_filter(crop - bkg, 3); pk = d.max()
yy, xx = np.indices(d.shape)
for th in (0.02, 0.05, 0.1, 0.2, 0.5):
    w = np.where(d > th * pk, d, 0)
    print(f"threshold {th:4.2f} x peak: centroid ({(w*xx).sum()/w.sum()+x0:8.2f}, {(w*yy).sum()/w.sum()+y0:8.2f}) px")
py, px = np.unravel_index(np.argmax(d), d.shape)
m = d.copy(); m[np.hypot(yy - py, xx - px) < 5] = 0
sy, sx = np.unravel_index(np.argmax(m), m.shape)
print(f"main peak ({px + x0}, {py + y0}); secondary max outside r=5 px: ({sx + x0}, {sy + y0}), "
      f"{m.max() / pk:.3f} of peak, distance {np.hypot(sx - px, sy - py):.1f} px; noise {noise / pk:.4f} of peak")
