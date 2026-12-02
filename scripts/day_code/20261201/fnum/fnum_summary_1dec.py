"""1 Dec 2026 (log 20261201 §2.4): summary figure of the output F-number with the field lens.
Values read from the analysis outputs of this folder; reference values typed from the reports (source given per row).
usage: python fnum_summary_1dec.py     Output: fnum_summary_1dec.png
"""
import json
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402

HERE = Path(__file__).resolve().parent
p2 = json.loads((HERE / "run_143417" / "p2_analysis_v4.json").read_text())["fits"]["primary: r2 focus, c interpolated"]
rows = [("defocus rate, lamp (1 Dec)", p2["F"], p2["F_se"], "C0")]
for r in ("rep1_154435", "rep2_155441"):
    j = json.loads((HERE / f"fresnel_fit_fn_scan_fl_lamp_{r}_blurfree_darkpix.json").read_text())
    b = list(j["bands"].values())[0]
    rows.append((f"cone scan + Fresnel fit, lamp, {r[:4]} (1 Dec)", b["F"], b["F_err"], "C1"))
rows += [("defocus rate, HeNe (25 Nov, C-73)", 18.056, 0.030, "C3"),            # output_fnumber §4.12
         ("SHS rim fit scale, lamp (1 Dec)", 17.853, 0.0, "C2"),               # rim_today.out
         ("SHS 50 % edge scale, lamp (1 Dec)", 17.99, 0.0, "C2")]              # pupil_quality_lamp_1430.json
fig, ax = plt.subplots(figsize=(9, 5.2))
for i, (lab, F, e, c) in enumerate(rows):
    ax.errorbar(F, i, xerr=e if e else None, fmt="o", color=c, capsize=3)
ax.axvspan(17.68, 17.88, color="0.85", label="expected bench 17.78 ± 0.10 (no-lens 17.0 × model ratio)")
ax.axvline(17.71, color="k", ls="--", lw=1, label="OpticStudio 17.71 (design lens)")
ax.axvline(17.66, color="k", ls=":", lw=1, label="OpticStudio 17.66 (lens as built)")
ax.set_yticks(range(len(rows))); ax.set_yticklabels([r[0] for r in rows], fontsize=8); ax.invert_yaxis()
ax.set_xlabel("output F-number, field lens in")
ax.set_title("Output F-number with the field lens: 1 Dec 2026 (SLS201 lamp), HeNe value of 25 Nov\n"
             "bars = statistical error only (systematic: SHS gain ±1 % for the defocus rate, ±0.5-1 % for the Fresnel fit)", fontsize=8)
ax.legend(fontsize=7, loc="upper center", bbox_to_anchor=(0.5, -0.15), ncol=2); ax.grid(axis="x", alpha=0.3)
fig.tight_layout(); fig.savefig(HERE / "fnum_summary_1dec.png", dpi=120)
for r in rows:
    print(f"{r[0]:45s} {r[1]:.3f} +- {r[2]:.3f}")
