"""SHS pupil diameter vs intensity threshold (snapshot 20261021_115702, KL flat held)."""
import sys
from pathlib import Path
import numpy as np
sys.path.insert(0, str(Path(__file__).resolve().parents[3]))
from relay_align.lab.analysis import pupil_stats
m = np.load(Path(__file__).resolve().parents[1] / "20261021_115702_snapshot" / "shs_intensity.npy")
m = np.nan_to_num(m.astype(float))
p90 = np.percentile(m[m > 0], 90)
for th in (0.05, 0.1, 0.2, 0.3, 0.5):
    s = pupil_stats(m, threshold=th)
    print(f"threshold {th:.2f} x p90: diameter {s.diameter_lenslets:.1f} lenslets = {s.diameter_lenslets*0.075:.2f} mm -> F/{50/(s.diameter_lenslets*0.075):.2f}")
yy, xx = np.indices(m.shape); lit = m > 0.3 * p90
cy, cx = yy[lit].mean(), xx[lit].mean(); r = np.hypot(yy - cy, xx - cx)
print("radial profile (lenslets: mean intensity / p90):")
for r0 in range(0, 30, 2):
    sel = (r >= r0) & (r < r0 + 2)
    print(f"  r {r0:2d}-{r0+2:2d}: {m[sel].mean()/p90:.2f}")

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
OUT = Path(__file__).resolve().parent
rb = np.arange(0, 30, 1.0); prof = [m[(r >= a) & (r < a + 1)].mean() / p90 for a in rb]
fig, ax = plt.subplots(figsize=(6.5, 3.6))
ax.plot(rb + 0.5, prof, "o-", color="#2a78d6", ms=5, lw=2)
for th in (0.3,):
    ax.axhline(th, color="#6b6a63", lw=1, ls="--"); ax.text(1, th + 0.03, "pupil threshold 0.3", color="#6b6a63", fontsize=9)
ax.axvline(47.1 / 2, color="#eb6834", lw=1, ls=":"); ax.text(47.1 / 2 + 0.4, 0.9, "radius 23.6 lenslets\n(3.53 mm diameter)", color="#1f1f1e", fontsize=9)
ax.set_xlabel("radius on the SHS [lenslets, 75 um]"); ax.set_ylabel("mean intensity / p90")
ax.set_title("SHS pupil radial profile, 11:57 (flat held): sharp edge", loc="left", fontsize=10)
for s in ("top", "right"): ax.spines[s].set_visible(False)
ax.grid(color="#e4e3dc", lw=0.8)
fig.tight_layout(); fig.savefig(OUT / "shs_pupil_edge_profile.png", dpi=120)
