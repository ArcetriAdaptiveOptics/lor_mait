"""DM-SHS rotation at --rot -3.4: residual astigmatism angles of the two modes and rotation part R = (m5 - m4)/2,
25 Nov (lamp; HeNe after the re-alignment, log 20261125 §2.1-2.2) and 26 Nov (lamp, two runs, dm_diff_110753 /
dm_diff_111458 .out, log 20261126 §3). Values copied from the consoles. Writes rot_summary.png / .out."""
from pathlib import Path
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import numpy as np  # noqa: E402
OUT = Path(__file__).resolve().parent
rows = [("25 Nov 15:06, lamp", -0.35, 0.12, +0.22, 0.16),
        ("25 Nov 19:05, HeNe (new tube),\nafter the re-alignment", -1.09, 0.13, +0.65, 0.19),
        ("26 Nov 11:08, lamp, run 1", -0.59, 0.14, +0.15, 0.10),
        ("26 Nov 11:15, lamp, run 2", -0.27, 0.14, -0.14, 0.10)]
fig, ax = plt.subplots(1, 2, figsize=(12, 4.5)); L = []
for i, (lab, a4, e4, a5, e5) in enumerate(rows):
    R, eR = (a5 - a4) / 2, np.hypot(e4, e5) / 2; S, eS = (a5 + a4) / 2, eR
    ax[0].errorbar(a4, i - 0.1, xerr=e4, fmt="o", color="tab:red", capsize=3, label="mode 4 (Z5, astigmatism 45)" if i == 0 else None)
    ax[0].errorbar(a5, i + 0.1, xerr=e5, fmt="s", color="tab:blue", capsize=3, label="mode 5 (Z6, astigmatism 0)" if i == 0 else None)
    ax[1].errorbar(R, i, xerr=eR, fmt="o", color="k", capsize=3)
    L.append(f"{lab.replace(chr(10), ' ')}: m4 {a4:+.2f}+-{e4:.2f}, m5 {a5:+.2f}+-{e5:.2f}, R {R:+.2f}+-{eR:.2f}, (m4+m5)/2 {S:+.2f}+-{eS:.2f}")
w = 1 / np.array([0.09, 0.09]) ** 2; Rs = np.array([(0.15 + 0.59) / 2, (-0.14 + 0.27) / 2])
L.append(f"26 Nov mean R {np.sum(w * Rs) / w.sum():+.3f} +- {1 / np.sqrt(w.sum()):.3f} (stat.); runs differ by {Rs[0] - Rs[1]:+.2f} +- 0.13")
for a in ax:
    a.set_yticks(range(len(rows))); a.set_yticklabels([r[0] for r in rows], fontsize=8); a.axvline(0, color="grey", lw=0.8)
ax[0].axvspan(-0.5, 0.5, color="tab:green", alpha=0.1, label="criterion |angle| < 0.5 deg")
ax[0].set_xlabel("residual astigmatism angle [deg]"); ax[0].legend(fontsize=8)
ax[0].set_title("DM-SHS, correction rotate -3.4 deg, A-B-A 120 nm, 8 frames per state", fontsize=9)
ax[1].set_xlabel("rotation part R = (mode 5 - mode 4) / 2 [deg]")
ax[1].set_title("rotation left after the -3.4 deg correction\n(optimum correction = -3.4 - R)", fontsize=9)
fig.suptitle("DM-SHS rotation test at -3.4 deg: 25 Nov (lamp, HeNe) and 26 Nov 2026 (lamp, two runs)", weight="bold")
fig.tight_layout(); fig.savefig(OUT / "rot_summary.png", dpi=100)
(OUT / "rot_summary.out").write_text("\n".join(L) + "\n"); print("\n".join(L))
