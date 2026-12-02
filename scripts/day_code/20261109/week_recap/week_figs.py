"""Recap figure of the week 2-8 Nov 2026: three results that have no plot in the reports.

Numbers copied from the day logs (no new analysis):
  (a) LO fiber moves, SHS astigmatism, HeNe, DM on the Fizeau flat: log 20261103 §4-8 (with the 17:58 correction)
  (b) filter wheel FW102C optical densities at 632.8 nm, interleaved method: log 20261104 §3
  (c) DM -> SHS rotation angle per azimuthal order, before / after the software rotation: log 20261106 §13
Output: week_numbers.png next to this script.
"""
from pathlib import Path

import matplotlib.pyplot as plt
import numpy as np

OUT = Path(__file__).resolve().parent

fig, ax = plt.subplots(1, 3, figsize=(16, 4.8))

# (a) fiber moves
steps = ["start\n17:33", "fiber y 'step 1'\n(did not move)\n17:46", "fiber y\nreal move\n17:55",
         "fiber x\n-100 um\n18:01", "nothing moved\n18:05"]
z5 = [146, 115, 163, 160, 170]
z6 = [105, 109, 33, 24, -5]
x = np.arange(len(steps))
w = 0.38
ax[0].bar(x - w / 2, z5, w, color="tab:red", label="astigmatism 45 deg (Z5)")
ax[0].bar(x + w / 2, z6, w, color="tab:blue", label="astigmatism 0 deg (Z6)")
ax[0].axhline(0, color="k", lw=0.8)
ax[0].set_xticks(x)
ax[0].set_xticklabels(steps, fontsize=8)
ax[0].set_ylabel("SHS astigmatism, Noll RMS of wavefront [nm]")
ax[0].set_title("(a) 3 Nov: moving the LO fiber (HeNe, DM on Fizeau flat)\n"
                "repeatability with nothing moved: Z5 +-10 nm, Z6 ~30 nm; SHS saturated", fontsize=9)
ax[0].legend(fontsize=8, loc="upper center", ncol=2)
ax[0].set_ylim(-15, 215)
ax[0].grid(axis="y", alpha=0.3)

# (b) filter wheel ODs
pos = np.arange(1, 7)
od = [0, 1.21, 1.52, 2.27, 2.95, 3.65]
ax[1].errorbar(pos, od, yerr=[0, 0.1, 0.1, 0.1, 0.1, 0.1], fmt="o", color="tab:green", capsize=4)
for p, v in zip(pos, od):
    ax[1].annotate(f"{v:.2f}", (p, v), textcoords="offset points", xytext=(8, -4), fontsize=9)
ax[1].set_xlabel("filter wheel position")
ax[1].set_ylabel("optical density at 632.8 nm")
ax[1].set_title("(b) 4 Nov: filter wheel FW102C, measured on the Alvium\n"
                "error bar +-0.1 (camera linearity not established better)", fontsize=9)
ax[1].set_xticks(pos)
ax[1].grid(alpha=0.3)

# (c) rotation
orders = ["coma\n(m = 1)", "astigmatism\n(m = 2)", "trefoil\n(m = 3)"]
before = [-3.17, 2.94, -2.95]
after = [-0.05, 0.03, -0.04]
x = np.arange(3)
ax[2].bar(x - w / 2, np.abs(before), w, color="tab:gray", label="command basis as calibrated")
ax[2].bar(x + w / 2, np.abs(after), w, color="tab:orange", label="basis rotated by -3 deg in software")
ax[2].axhline(0.3, color="k", ls="--", lw=1, label="pass criterion 0.3 deg (written before)")
for xi, v in zip(x, after):
    ax[2].annotate(f"{v:+.2f}", (xi + w / 2, abs(v)), textcoords="offset points", xytext=(0, 3),
                   ha="center", fontsize=9)
for xi, v in zip(x, before):
    ax[2].annotate(f"{v:+.2f}", (xi - w / 2, abs(v)), textcoords="offset points", xytext=(0, 3),
                   ha="center", fontsize=9)
ax[2].set_xticks(x)
ax[2].set_xticklabels(orders)
ax[2].set_ylabel("|rotation angle| DM -> SHS [deg]")
ax[2].set_title("(c) 6 Nov: DM seen rotated by the SHS, 120 nm commands\n"
                "SLS201 lamp, 12 frames per state", fontsize=9)
ax[2].legend(fontsize=8, loc="upper right")
ax[2].set_ylim(0, 4.2)
ax[2].grid(axis="y", alpha=0.3)

fig.tight_layout()
fig.savefig(OUT / "week_numbers.png", dpi=110)
print("wrote", OUT / "week_numbers.png")
