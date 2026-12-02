# -*- coding: utf-8 -*-
"""Output F-number with the field lens, 18 Nov 2026: every estimate of the day on one plot against the model
(log 20261118 §5, §11). Numbers typed from the day's outputs (sources in the labels):
SHS pupil 50 % edge: pupil_quality_hene_18nov.json (37.21 lenslets -> 17.91), pupil_quality_realigned_18nov.json
(37.02 -> 18.01); cone 50 % edge line on the far branch: fn_scan_run.txt via the fit in log §11 (18-50 mm 18.80,
25-50 mm 18.43, 30-50 mm 18.31); Fresnel fit 23-50 mm 18.91 (not valid, §11); OpticStudio 17.71 (output_fnumber §2.2);
without the field lens, lamp, 11 Nov: Fresnel 17.09, defocus rate 17.0 (C-67, C-68).
Output: fnum_fl_summary.png next to this script."""
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402

OUT = Path(__file__).resolve().parent
rows = [("SHS pupil, 50 % edge\n18 Nov 11:50, before the DM move", 17.91, 0.18, "#1f6fb5", "o"),
        ("SHS pupil, 50 % edge\n18 Nov 16:13, after the DM move", 18.01, 0.18, "#1f6fb5", "o"),
        ("cone scan, 50 % edge line, 30-50 mm\n(reads ~5 % slow, 11 Nov)", 18.31, None, "#e67e22", "s"),
        ("cone scan, 50 % edge line, 18-50 mm", 18.80, None, "#e67e22", "s"),
        ("cone scan, Fresnel fit 18-50 mm\nNOT VALID with HeNe (rings)", 18.91, 0.13, "#999999", "x")]
fig, ax = plt.subplots(figsize=(9, 5.4))
for i, (lab, v, e, c, m) in enumerate(rows):
    ax.errorbar(v, i, xerr=e, fmt=m, color=c, ms=9, capsize=4, mew=2)
    ax.annotate(f"{v:.2f}", (v, i), textcoords="offset points", xytext=(0, 9), ha="center", fontsize=8, color=c)
ax.axvline(17.71, color="#2ca02c", lw=2, label="OpticStudio, field lens in, 632.8 nm: 17.71")
ax.axvspan(17.0, 17.1, color="#bbbbbb", alpha=0.5, label="measured without the field lens, lamp, 11 Nov: 17.0-17.1")
ax.set_yticks(range(len(rows))); ax.set_yticklabels([r[0] for r in rows], fontsize=8); ax.invert_yaxis()
ax.set_xlabel("output F-number"); ax.set_xlim(16.8, 19.2); ax.grid(alpha=.3, axis="x"); ax.legend(fontsize=8, loc="upper center", bbox_to_anchor=(0.4, -0.13), ncol=2)
ax.set_title("Output F-number with the field lens, 18 Nov 2026, HeNe 632.8 nm: estimates of the day\n"
             "(error bars: SHS scale ±1 %, assumes the 50 mm SHS collimator; Fresnel fit error; edge lines: range shown by two points)", fontsize=10)
fig.tight_layout(); fig.savefig(OUT / "fnum_fl_summary.png", dpi=100)
