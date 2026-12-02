"""Explanatory figure for the output_fnumber report (8 Nov 2026, writing session, own computation, stored data only):
where each F/# method puts the "edge" of the beam on ONE simulated image profile of known F/#.

It reuses the forward model of data/20261107/fnum_triage/cone_sim.py (paraxial Debye integral, pupil intensity
profiles measured on the SHS on 6 Nov, hard rim at t = 1, hole shadow 0.104 of D, true F/17.17) without pixels or
noise, at one distance from focus, and marks on the radial profile:
  - the geometric (marginal-ray) radius R_g = z / (2 F): what OpticStudio's working F/# refers to and what the
    Fresnel fit recovers;
  - the 50 % edge: half-way between the level just inside the edge (median over 0.85-0.94 of the beam radius, as in
    analyse() of data/20261106/fnum/fn_scan.py) and the background;
  - the second-moment radius sqrt(2 <r^2>) (the ISO 11146 "D4sigma" / 2), which equals R_g only for a uniform pupil;
  - the radius where the intensity falls to 13.5 % (1/e^2) of the frame maximum (a simple threshold).
Illustration only: no number of the report comes from this script.
Writes edge_definitions.png and edge_definitions.json next to itself.
"""
import json
import sys
from pathlib import Path

import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

OUT = Path(__file__).resolve().parent
ROOT = OUT.parents[2]
sys.path.insert(0, str(ROOT / "data/20261107/fnum_triage"))
import cone_sim as cs   # noqa: E402  (module code is guarded by __main__)

Z = 30.0   # mm from focus (stage x ~ 36 mm on 6 Nov)


def marks(case):
    r, I_, Rg = cs.radial_intensity(case, Z)
    rho = r / Rg
    # 50 % of the local step (bench definition, 1-D version)
    r_out = Rg * 0.95
    for _ in range(3):
        inner = (r > 0.85 * r_out) & (r < 0.94 * r_out)
        level = np.median(I_[inner]); half = 0.5 * level
        k = np.where((I_[:-1] >= half) & (I_[1:] < half) & (r[:-1] > 0.88 * r_out))[0][0]
        r50 = r[k] + (I_[k] - half) / (I_[k] - I_[k + 1]) * (r[k + 1] - r[k])
        r_out = r50
    quarter = 0.25 * level
    k = np.where((I_[:-1] >= quarter) & (I_[1:] < quarter) & (r[:-1] > 0.88 * r_out))[0][0]
    r25 = r[k]
    # second moments within 1.4 x the beam radius (as the bench window)
    m = r < 1.4 * r50
    r2 = np.trapezoid(I_[m] * r[m] ** 3, r[m]) / np.trapezoid(I_[m] * r[m], r[m])
    r_mom = np.sqrt(2 * r2)
    # 13.5 % of the maximum (outermost crossing)
    thr = 0.135 * I_.max()
    k = np.where((I_[:-1] >= thr) & (I_[1:] < thr))[0][-1]
    r_thr = r[k]
    return dict(r=r, I=I_ / level, Rg=Rg, R50=r50, R25=r25, Rmom=r_mom, Rthr=r_thr, level=level)


cases = [("lamp_hole_halogen_blur10", "SLS201 lamp profile, halogen spectrum"),
         ("diode_hole_mono", "laser diode profile, 632 nm")]
fig, ax = plt.subplots(1, 3, figsize=(16, 4.8))
t = np.linspace(0, 1.05, 600)
for P, lab, c in [(cs.P_LAMP, "SLS201 lamp (SHS, 6 Nov)", "tab:orange"), (cs.P_DIODE, "laser diode (SHS, 6 Nov)", "tab:red"),
                  (cs.P_UNI, "uniform (ideal)", "0.5")]:
    v = P(t) * (t >= cs.HOLE) * (t <= 1)
    ax[0].plot(t, v, color=c, label=lab)
ax[0].set_xlabel("pupil radius / marginal-ray radius")
ax[0].set_ylabel("pupil intensity (relative)")
ax[0].set_title("(a) pupil intensity profiles used in the simulation\n(hard rim at 1, hole shadow in the centre)", fontsize=10)
ax[0].legend(fontsize=8); ax[0].grid(alpha=0.3)
summary = {}
for j, (case, title) in enumerate(cases):
    d = marks(case); a = ax[j + 1]
    a.plot(d["r"] / d["Rg"], d["I"], color="k", lw=1.2, label="simulated image profile")
    for key, lab, c, ls in [("Rg", "geometric edge R_g (marginal ray; Fresnel fit)", "tab:blue", "-"),
                            ("R50", "50 % of the local edge step", "tab:green", "--"),
                            ("Rmom", "second moments: sqrt(2<r^2>)", "tab:purple", "-."),
                            ("Rthr", "13.5 % of the image maximum", "tab:brown", ":")]:
        a.axvline(d[key] / d["Rg"], color=c, ls=ls, lw=1.6, label=f"{lab}: {d[key] / d['Rg']:.3f}")
    a.axhline(0.5, color="tab:green", lw=0.6, alpha=0.5); a.axhline(1.0, color="0.6", lw=0.6)
    a.set_xlim(0.6, 1.25); a.set_ylim(0, 1.6)
    a.set_xlabel("radius on the camera / geometric radius R_g")
    a.set_ylabel("intensity / level just inside the edge")
    a.set_title(f"({'bc'[j]}) {title}, {Z:.0f} mm from focus, true F/{cs.F_TRUE}\n"
                f"R_g = {d['Rg'] * 1e3:.0f} um; legend: radius / R_g", fontsize=10)
    a.legend(fontsize=7.5, loc="upper right"); a.grid(alpha=0.3)
    summary[case] = {k: float(d[k] / d["Rg"]) for k in ("R50", "R25", "Rmom", "Rthr")} | {"Rg_um": float(d["Rg"] * 1e3)}
fig.tight_layout()
fig.savefig(OUT / "edge_definitions.png", dpi=130)
(OUT / "edge_definitions.json").write_text(json.dumps({"z_mm": Z, "F_true": cs.F_TRUE, "radius_over_Rg": summary}, indent=1))
print(json.dumps(summary, indent=1))
