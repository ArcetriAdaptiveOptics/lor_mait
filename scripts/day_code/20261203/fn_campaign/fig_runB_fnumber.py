"""Figure of the F-number per method, campaign runs A (2 Dec 2026, SLS201 lamp) and B (3 Dec 2026, HeNe laser),
field lens in, final layout.

Values copied from the analysis outputs (log 20261202 §5.2 for run A, log 20261203 §3 for run B); expected bench value
17.78 +- 0.10 from OpticStudio (C-73). Cone scans of run A: Fresnel fit / beta 0.995 (bias simulated for the lamp, log
20261202 §1.5); the HeNe cone scan is shown uncorrected (record only: the edge fit is not valid with the HeNe, C-71,
no bias simulation for it). Error bars: statistical standard errors of the programs; tilt: f_eff error scaled to F.
Output: fig_runB_fnumber.png (copied to reports/fnumber_final_layout/fig/).
usage: python fig_runB_fnumber.py
"""
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

HERE = Path(__file__).resolve().parent

# (method, label, F, err, run): run "A" = 2 Dec lamp, "B" = 3 Dec HeNe; err None = no statistical error shown
rows = [
    ("Pupil rim (nominal 50 mm collimator)", "A1, A2", [17.864, 17.859], None, "A"),
    ("Pupil rim (nominal 50 mm collimator)", "B, 4 fits", [17.862, 17.866, 17.865, 17.867], None, "B"),
    ("Cone scan", "A1", 17.724 / 0.995, 0.036 / 0.995, "A"),
    ("Cone scan", "A2", 17.778 / 0.995, 0.040 / 0.995, "A"),
    ("Cone scan", "B (HeNe, record only)", 18.561, 0.082, "B"),
    ("Defocus rate, c interpolated", "A run 1", 17.955, 0.044, "A"),
    ("Defocus rate, c interpolated", "A run 2", 18.008, 0.042, "A"),
    ("Defocus rate, c interpolated", "B run 1", 18.096, 0.083, "B"),
    ("Defocus rate, c interpolated", "B run 2", 18.160, 0.066, "B"),
    ("Tilt calibration", "A", 17.747, 17.747 * 0.2759 / 49.6743, "A"),
    ("Tilt calibration", "B", 18.111, 18.111 * 0.4701 / 50.6980, "B"),
    ("Depth of focus (exploratory)", "B, F_def mean of axes", 18.190, None, "B"),
    ("OTF cut-off (pixel scale)", "B, fit", 18.417, None, "B"),
    ("PSF fit (pixel scale)", "B", 18.885, None, "B"),
]

fig, ax = plt.subplots(figsize=(9, 7.2))
ax.axvspan(17.68, 17.88, color="0.88", label="expected from OpticStudio, 17.78 ± 0.10")
ax.axvline(17.78, color="0.6", lw=1)
col = {"A": "tab:blue", "B": "tab:red"}
labels = []
for i, (m, lab, F, e, run) in enumerate(rows[::-1]):
    c = col[run]
    if isinstance(F, list):
        ax.plot(F, [i] * len(F), "s", color=c, mfc="white")
    else:
        ax.errorbar(F, i, xerr=e, fmt="o" if e else "s", color=c, capsize=3, mfc=c if e else "white")
    labels.append(f"{m}: {lab}")
ax.set_yticks(range(len(rows)), labels, fontsize=8)
ax.set_xlabel("Output F-number")
ax.plot([], [], "o", color="tab:blue", label="run A, 2 Dec 2026, SLS201 lamp, wheel 1")
ax.plot([], [], "o", color="tab:red", label="run B, 3 Dec 2026, HeNe 632.8 nm (SHS wheel 1, GC wheel 6)")
ax.legend(fontsize=8, loc="upper center", bbox_to_anchor=(0.35, -0.09), ncol=1, frameon=False)
ax.set_title("relay_align, 2-3 Dec 2026: output F-number per method and source\nfield lens in, final layout; "
             "open squares = no statistical error bar", fontsize=9)
ax.grid(axis="x", alpha=0.3)
fig.tight_layout()
fig.savefig(HERE / "fig_runB_fnumber.png", dpi=150)
for r in rows:
    print(f"{r[0]:40s} {r[1]:28s} {r[2] if isinstance(r[2], list) else f'{r[2]:.3f}'} {'' if r[3] is None else f'+- {r[3]:.3f}'}")
