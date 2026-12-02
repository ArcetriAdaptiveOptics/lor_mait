"""Size ratio of the beam between two GC1350 images from second moments (independent of the edge definition):
background from the image corners, pixels below 2 % of the peak and outside a disc of 1.4 x the edge radius set to 0;
sigma_r = sqrt(<r^2>) about the centroid. F/# = shift / (D0 - D1) with D1 = D0 * sigma1 / sigma0 and D0 from the edge.
Usage: python gc1350_moments.py <label0> <label1> <shift_mm toward the focus>."""
import glob
import json
import sys
from pathlib import Path

import numpy as np
from scipy import ndimage

D = Path(__file__).resolve().parent


def load(label):
    f = sorted(glob.glob(str(D / f"gc1350_{label}_*.npy")))[-1]
    meta = json.loads(Path(f.replace(".npy", ".json")).read_text())
    return np.load(f).astype(float), meta


def sigma(img, meta):
    c = np.median(np.r_[img[:60, :60].ravel(), img[:60, -60:].ravel(), img[-60:, :60].ravel(), img[-60:, -60:].ravel()])
    w = ndimage.uniform_filter(img - c, 3); w[w < 0.02 * w.max()] = 0
    yy, xx = np.indices(w.shape); cx0, cy0 = meta["centre_px"]
    w[np.hypot(xx - cx0, yy - cy0) > 0.7 * meta["d_eq_px"] * 1.4] = 0
    t = w.sum(); cx, cy = (w * xx).sum() / t, (w * yy).sum() / t
    return float(np.sqrt((w * ((xx - cx) ** 2 + (yy - cy) ** 2)).sum() / t)), float(cx), float(cy), float(w.sum())


a, ma = load(sys.argv[1]); b, mb = load(sys.argv[2]); dz = float(sys.argv[3])
sa, sb = sigma(a, ma)[0], sigma(b, mb)[0]; ratio = sb / sa
out = {"labels": sys.argv[1:3], "shift_toward_focus_mm": dz, "sigma0_px": sa, "sigma1_px": sb, "ratio": ratio}
for name, d0 in (("edge_ellipse", ma["d_eq_mm"]),):
    out[f"F_{name}"] = dz / (d0 * (1 - ratio)); out[f"D0_{name}_mm"] = d0
out["L0_over_D0 (= F)"] = None
print(json.dumps(out, indent=1))
(D / f"gc1350_moments_{sys.argv[1]}_{sys.argv[2]}.json").write_text(json.dumps(out, indent=1))
