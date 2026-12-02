"""Does the SHS pupil touch the border of the exported intensity map (i.e. is it clipped by the evaluation area)?"""
from pathlib import Path
import numpy as np
L = Path(__file__).resolve().parents[1]
for d in ("20261021/20261021_115702_snapshot", "20261022/20261022_131352_step0"):
    m = np.nan_to_num(np.load(L / d / "shs_intensity.npy").astype(float)); p = np.percentile(m[m > 0], 90)
    lit = m > 0.05 * p; r = np.nonzero(lit.any(1))[0]; c = np.nonzero(lit.any(0))[0]
    print(d.split("/")[-1], "array", m.shape, "lit rows", r.min(), "-", r.max(), "cols", c.min(), "-", c.max(),
          "| border max/p90: row0", round(m[0].max() / p, 2), "rowN", round(m[-1].max() / p, 2),
          "col0", round(m[:, 0].max() / p, 2), "colN", round(m[:, -1].max() / p, 2))
