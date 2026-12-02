"""Figure of the F-number per method, campaign run A (2 Dec 2026, SLS201 lamp, field lens in, final layout).

Values copied from the analysis outputs (log 20261202 §5.2); earlier values of 1-2 Dec from claims C-73 / C-74 and
log 20261202 §2; expected bench value 17.78 +- 0.10 from OpticStudio (C-73, output_fnumber §4.13).
Cone scans: Fresnel fit divided by beta = 0.995 (bias from simulation O4, log 20261202 §1.5); error bar = fit error / beta.
Output: fig_runA_fnumber.png (copied to reports/fnumber_final_layout/fig/).
usage: python fig_runA_fnumber.py
"""
import json
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

HERE = Path(__file__).resolve().parent
BETA = 0.995


def fresnel(scan):  # last line of the Fresnel-fit log: "... F/17.724 +- 0.036 ..."
    p = HERE / f"{scan}_fresnel.log"
    if not p.exists() or "F/" not in p.read_text():
        return None
    t = p.read_text().strip().splitlines()[-1].split("F/")[1].split()
    return float(t[0]) / BETA, float(t[2]) / BETA


def m3(run):
    j = json.load(open(HERE / f"{run}_v8" / "p2_analysis_v8.json"))
    return j


rows = []  # (label, F, err, group); group: 0 = run A today, 1 = earlier (1-2 Dec)
rows.append(("Pupil rim on the SHS, A1 (nominal 50 mm collimator)", 17.864, None, 0))
rows.append(("Pupil rim on the SHS, A2", 17.859, None, 0))
for lab, s in [("Cone scan, A1 (corrected)", "fn_scan_fnc_A1_far_163855"), ("Cone scan, A2 (corrected)", "fn_scan_fnc_A2_far_214921")]:
    v = fresnel(s)
    if v:
        rows.append((lab, v[0], v[1], 0))
rows.append(("Defocus rate, run 1", 17.965, 0.041, 0))
rows.append(("Defocus rate, run 2", 17.947, 0.027, 0))
rows.append(("Tilt calibration (all 36 states)", 17.747, 17.747 * 0.2759 / 49.6743, 0))
rows.append(("Tilt calibration T1, 2 Dec morning", 17.79, 0.08, 1))
rows.append(("Cone scan 1 Dec (corrected)", 17.79, None, 1))
rows.append(("Defocus rate T2, 2 Dec morning", 18.054, 0.029, 1))
rows.append(("Defocus rate 1 Dec", 17.992, 0.046, 1))

fig, ax = plt.subplots(figsize=(8.5, 6.0))
ax.axvspan(17.68, 17.88, color="0.88", label="expected from OpticStudio, 17.78 ± 0.10")
ax.axvline(17.78, color="0.6", lw=1)
for i, (lab, F, e, g) in enumerate(rows[::-1]):
    c = "tab:blue" if g == 0 else "tab:orange"
    ax.errorbar(F, i, xerr=e, fmt="o" if e else "s", color=c, capsize=3, mfc=c if e else "white")
ax.set_yticks(range(len(rows)), [r[0] for r in rows[::-1]], fontsize=8)
ax.set_xlabel("Output F-number")
ax.plot([], [], "o", color="tab:blue", label="run A, 2 Dec evening (lamp)")
ax.plot([], [], "o", color="tab:orange", label="earlier, 1-2 Dec (lamp)")
ax.legend(fontsize=8, loc="upper center", bbox_to_anchor=(0.4, -0.12), ncol=2, frameon=False)
ax.set_title("relay_align, 2 Dec 2026: output F-number per method\nfield lens in, final layout, SLS201 lamp, filter wheel 1", fontsize=9)
ax.grid(axis="x", alpha=0.3)
fig.tight_layout()
fig.savefig(HERE / "fig_runA_fnumber.png", dpi=150)
for r in rows:
    print(f"{r[0]:55s} {r[1]:.3f} {'' if r[2] is None else f'+- {r[2]:.3f}'}")
