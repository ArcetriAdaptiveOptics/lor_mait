"""Figure for logs/20261022_session.md: Alvium intact frames vs camera data rate, with and without the SHS camera
streaming on the same NIC (2026-10-22, 12:15 and 12:23 CEST)."""
from pathlib import Path
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
OUT = Path(__file__).resolve().parent
labels = ["full frame\nlimit 30 MB/s", "full frame\nlimit 60 MB/s", "ROI 1024\n102 fps (~107 MB/s)", "full frame\nno limit (~122 MB/s)"]
shs_on = [(29, 29), (3, 30), (25, 626), (0, 51)]
shs_off = [None, None, (2044, 2044), (120, 120)]
x = np.arange(len(labels)); w = 0.38
fig, ax = plt.subplots(figsize=(7.5, 3.9))
ax.bar(x - w / 2 - 0.01, [100 * c / n for c, n in shs_on], w, color="#eb6834", label="SHS camera streaming (link at 127 MB/s)")
ax.bar([i + w / 2 + 0.01 for i, v in enumerate(shs_off) if v], [100 * c / n for v in shs_off if v for c, n in [v]], w,
       color="#2a78d6", label="SHS camera off the network")
for i, (c, n) in enumerate(shs_on):
    ax.text(i - w / 2, 100 * c / n + 2, f"{c}/{n}", ha="center", fontsize=8)
for i, v in enumerate(shs_off):
    if v:
        ax.text(i + w / 2, 102, f"{v[0]}/{v[1]}", ha="center", fontsize=8)
ax.set_xticks(x, labels, fontsize=8); ax.set_ylabel("intact frames [%]"); ax.set_ylim(0, 135)
ax.set_title("Alvium G1-2040m, intact frames vs data rate", loc="left", fontsize=10)
ax.legend(frameon=False, fontsize=8, loc="upper center", ncol=2)
for s in ("top", "right"): ax.spines[s].set_visible(False)
ax.grid(axis="y", color="#e4e3dc", lw=0.8)
fig.tight_layout(); fig.savefig(OUT / "alvium_intact_vs_rate.png", dpi=120)
