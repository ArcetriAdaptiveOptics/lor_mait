"""2 Dec 2026, log 20261202 §2.5 (test T2 of plan reports/plans/20261202_fnumber_discrepancy.md). Stored data only.

Focus shift per unit SHS curvature, dx/dc, of every defocus-rate run with the three definitions of the SHS curvature c
at the time of best focus (c_definition_check.py: 'during' = line through the SHS readings taken during the GC scan,
evaluated at the focus; 'mean' = mean of before / after; 'interp' = before / after interpolated to the focus time),
against (i) the nominal 2 (f_c / p)^2 = 0.8889 mm per nm/lenslet^2 (f_c 50 mm, p 75 um) and (ii) the value predicted by
the tilt calibration T1, 2 (f_eff / p)^2 with f_eff = 49.82 +- 0.23 mm (tilt_104908/tilt_cal_analysis.out).
Also: F-numbers of 2 Dec by method.
usage: python t2_summary.py      Output: t2_summary.out / .png (next to this script)
"""
import re
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import numpy as np  # noqa: E402

HERE = Path(__file__).resolve().parent
P = 0.075  # lenslet pitch [mm]
FEFF, FEFF_SE = 49.82, 0.23
txt = (HERE / "c_definition_check.out").read_text()
rows = {}
for line in txt.splitlines():
    lab = line[:13].strip()
    d = {}
    for name in ("during", "mean", "interp"):
        m = re.search(name + r" ([\d.]+)\+-([\d.]+) \(dx/dc ([-+\d.]+)\+-([\d.]+)\)", line)
        if m:
            d[name] = tuple(float(v) for v in m.groups())
    rows[lab] = d
labels = {"11 Nov run 2": "11 Nov run 2\nno lens, lamp", "11 Nov run 3": "11 Nov run 3\nno lens, lamp",
          "25 Nov run 1": "25 Nov run 1\nlens, HeNe", "25 Nov run 2": "25 Nov run 2\nlens, HeNe",
          "1 Dec": "1 Dec\nlens, lamp", "2 Dec T2": "2 Dec T2\nlens, lamp"}
nom = 2 * (50 / P) ** 2 * 1e-6
tilt = 2 * (FEFF / P) ** 2 * 1e-6; tilt_se = tilt * 2 * FEFF_SE / FEFF
L = [f"nominal dx/dc {nom:.4f}; from T1 tilt calibration 2 (f_eff/p)^2 = {tilt:.4f} +- {tilt_se:.4f} mm per nm/lenslet^2"]
fig, ax = plt.subplots(1, 2, figsize=(14, 4.8), gridspec_kw={"width_ratios": [1.6, 1]})
cols = {"during": "C2", "mean": "C0", "interp": "C1"}
for i, lab in enumerate(labels):
    for j, name in enumerate(("during", "mean", "interp")):
        if name in rows.get(lab, {}):
            F, Fe, s, se = rows[lab][name]
            ax[0].errorbar(i + (j - 1) * 0.18, abs(s), yerr=se, fmt="o", color=cols[name],
                           label=f"c {name}" if i == 0 or (lab == "2 Dec T2" and name == "during" and i == 5 and False) else None)
            L.append(f"{lab:13s} {name:7s} |dx/dc| {abs(s):.4f} +- {se:.4f}  ratio to T1 {abs(s) / tilt:.4f}  F_DR {F:.3f} +- {Fe:.3f}")
ax[0].axhline(nom, color="k", ls="--", lw=1, label="nominal 2 (f_c/p)$^2$, f_c = 50 mm")
ax[0].axhspan(tilt - tilt_se, tilt + tilt_se, color="C3", alpha=0.2, label="2 (f_eff/p)$^2$ from the tilt calibration, 2 Dec")
ax[0].set_xticks(range(len(labels))); ax[0].set_xticklabels(list(labels.values()), fontsize=8)
ax[0].set_ylabel("|dx/dc| [mm of stage per nm/lenslet$^2$]")
ax[0].set_title("(a) focus shift per SHS curvature, three definitions of c (SLS201 lamp or HeNe as labelled)", fontsize=9)
h, lb = ax[0].get_legend_handles_labels(); ax[0].legend(h, lb, fontsize=7, loc="upper left"); ax[0].grid(alpha=0.3)
# (b) F by method, 2 Dec, field lens in, lamp
meth = [("defocus rate T2, c during", rows["2 Dec T2"]["during"][0], rows["2 Dec T2"]["during"][1], "C2"),
        ("defocus rate T2, c interpolated", rows["2 Dec T2"]["interp"][0], rows["2 Dec T2"]["interp"][1], "C1"),
        ("defocus rate 1 Dec, c interpolated", rows["1 Dec"]["interp"][0], rows["1 Dec"]["interp"][1], "C1"),
        ("tilt calibration T1, 2 Dec", 17.79, 0.08, "C3"),
        ("cone scan 1 Dec, Fresnel fit corrected\nfor its simulated bias (O4)", 17.79, 0.03, "C4")]
for k, (n, F, e, c) in enumerate(meth):
    ax[1].errorbar(F, k, xerr=e, fmt="o", color=c); L.append(f"F {n.replace(chr(10), ' ')}: {F:.3f} +- {e:.3f}")
ax[1].axvline(17.71, color="g", ls="--", lw=1, label="OpticStudio, design lens 17.71")
ax[1].axvspan(17.68, 17.88, color="0.8", alpha=0.5, label="expected 17.78 +- 0.10 (C-73)")
ax[1].set_yticks(range(len(meth))); ax[1].set_yticklabels([m[0] for m in meth], fontsize=7); ax[1].invert_yaxis()
ax[1].set_xlabel("output F-number, field lens in (statistical bars)")
ax[1].set_title("(b) F-number by method, 1-2 Dec 2026, field lens in, SLS201 lamp", fontsize=9)
ax[1].legend(fontsize=7, loc="lower right"); ax[1].grid(alpha=0.3)
fig.tight_layout(); fig.savefig(HERE / "t2_summary.png", dpi=110)
(HERE / "t2_summary.out").write_text("\n".join(L) + "\n")
print("\n".join(L))
