"""Analysis of the P2 run (plan reports/plans/20261110_p2_defocus_rate.md, log 20261110 §3).

Input: run_<HHMMSS>/states.json of p2_run.py (argument: the run folder).
Per state: c = defocus curvature of the SHS map (nm per lenslet^2; mean of the 2 x K maps before and after the GC scan,
error = their standard error), best focus x (mm, stage encoder) from the GC sharpness S.
a4 on the rim radius R (lenslets): a4 = c R^2 / (2 sqrt 3)  [Noll Z4 = sqrt3 (2 rho^2 - 1)].
Straight line x = x0 + s a4 (weighted least squares, errors from the residual scatter): F = sqrt(1 / (16 sqrt3 |da4/dx|)).
R = 19.460 +- 0.004 lenslets: rim fit of the 6 Nov lamp frames (data/20261107/fnum_checks/shs_rim.json, area-equivalent
radius, same mask). Drift: the residuals against time, and the zero-step repeats.
Output: p2_analysis.out / .png / .json in the run folder.
"""
import json
import sys
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import numpy as np  # noqa: E402

RUN = Path(sys.argv[1]).resolve()
R, R_ERR = 19.4273, 0.004   # rim fit of today (rim_today.json); 6 Nov: 19.460
d = json.loads((RUN / "states.json").read_text())
S = [s for s in d["states"] if s.get("x_S") is not None]
lines = []


def p(*a):
    t = " ".join(str(x) for x in a); print(t); lines.append(t)


amp = np.array([s["amp"] for s in S]); x = np.array([s["x_S"] for s in S]); xr = np.array([s["x_r2"] for s in S])
okS = np.array([s["ok_S"] for s in S])
cs = [np.array(s["shs_before"]["c"] + s["shs_after"]["c"]) for s in S]
c = np.array([v.mean() for v in cs]); ce = np.array([v.std(ddof=1) / np.sqrt(v.size) for v in cs])
drift_c = np.array([np.mean(s["shs_before"]["c"]) - np.mean(s["shs_after"]["c"]) for s in S])
a4 = c * R ** 2 / (2 * np.sqrt(3)); a4e = ce * R ** 2 / (2 * np.sqrt(3))
t = np.array([int(s["t"][:2]) * 60 + int(s["t"][3:5]) + int(s["t"][6:]) / 60 for s in S]); t -= t[0]
p(f"run {RUN.name}: {len(S)} states, focus bracketed (S) in {okS.sum()}; R = {R} lenslets")
for s_, a_, e_, x_, xr_, dc in zip(S, a4, a4e, x, xr, drift_c):
    p(f"  k {s_['k']:2d} amp {s_['amp']:+4d}: a4 {a_:+8.1f} +- {e_:4.1f} nm, best focus S {x_:.4f} mm, r2 {xr_:.4f} mm, "
      f"SHS c before-after {dc:+.4f} nm/lenslet^2")
use = okS
for name, xx in (("sharpness S", x), ("second moment r2", xr)):
    A = np.column_stack([np.ones(use.sum()), a4[use]])
    coef, res, *_ = np.linalg.lstsq(A, xx[use], rcond=None)
    r = xx[use] - A @ coef; dof = use.sum() - 2; s2 = (r ** 2).sum() / dof
    cov = s2 * np.linalg.inv(A.T @ A); slope, se = coef[1], np.sqrt(cov[1, 1])   # mm per nm
    rate = 1 / abs(slope) / 1e6 * 1e6                                              # nm of a4 per mm of focus
    rate = 1 / abs(slope)                                                          # nm per mm
    F = np.sqrt(1e6 / (16 * np.sqrt(3) * rate))
    Fe = 0.5 * F * np.hypot(se / abs(slope), 2 * R_ERR / R)
    p(f"{name}: slope {slope * 1e3:+.4f} +- {se * 1e3:.4f} um per nm of a4 ({se / abs(slope) * 100:.2f} %), "
      f"rate {rate:.2f} nm/mm, F = {F:.3f} +- {Fe:.3f} (statistics + R), residual rms {np.sqrt(s2) * 1e3:.1f} um (dof {dof})")
    if name.startswith("sharp"):
        res_main = {"slope_mm_per_nm": slope, "slope_se": se, "rate_nm_per_mm": rate, "F": F, "F_err_stat": Fe,
                    "resid_rms_um": np.sqrt(s2) * 1e3, "dof": int(dof), "x0": coef[0]}
        resid = r
z = amp[use] == 0
p(f"zero-step repeats (S): {np.round(x[use][z], 4).tolist()} mm, sd {x[use][z].std(ddof=1) * 1e3:.1f} um "
  f"(residual rms of the line {res_main['resid_rms_um']:.1f} um)")
p(f"prediction: 126.5 nm/mm (F/16.89), 122.0 nm/mm (F/17.2); measured {res_main['rate_nm_per_mm']:.1f} nm/mm")
p("not included: stage scale (F ~ sqrt(scale); 10 Nov check: possibly 0.3-0.8 % short -> F 0.15-0.4 % smaller), SHS wavefront "
  "scale (lenslet focal length), R today vs 6 Nov")
(RUN / "p2_analysis.out").write_text("\n".join(lines) + "\n")
(RUN / "p2_analysis.json").write_text(json.dumps({"R": R, "a4": a4.tolist(), "x_S": x.tolist(), "x_r2": xr.tolist(),
                                                   "amp": amp.tolist(), "fit_S": res_main}, indent=1, default=float))
fig, ax = plt.subplots(1, 3, figsize=(16, 4.5))
ax[0].errorbar(a4[use], x[use], xerr=a4e[use], fmt="o", label="best focus from sharpness")
ax[0].plot(a4[use], xr[use], "x", color="tab:gray", label="best focus from second moment")
aa = np.linspace(a4.min(), a4.max(), 2); ax[0].plot(aa, res_main["x0"] + res_main["slope_mm_per_nm"] * aa, "r-",
                                                     label=f"fit: {res_main['rate_nm_per_mm']:.1f} nm/mm -> F/{res_main['F']:.2f}")
for F_, col in ((16.89, "tab:green"), (17.2, "tab:purple")):
    sl = 16 * np.sqrt(3) * F_ ** 2 / 1e6 * np.sign(res_main["slope_mm_per_nm"])
    ax[0].plot(aa, res_main["x0"] + sl * aa, ls="--", color=col, label=f"expected for F/{F_}")
ax[0].set_xlabel("defocus measured by the SHS, a4 on the rim radius [nm RMS]"); ax[0].set_ylabel("best focus of the GC1350 [mm]")
ax[0].set_title("(a) best focus against defocus", loc="left", fontsize=10); ax[0].legend(fontsize=8); ax[0].grid(alpha=.3)
ax[1].plot(t[use], resid * 1e3, "o-"); ax[1].axhline(0, color="k", lw=1)
for ti, ri, ai in zip(t[use], resid * 1e3, amp[use]):
    ax[1].annotate(f"{ai:+d}", (ti, ri), textcoords="offset points", xytext=(3, 3), fontsize=7)
ax[1].set_xlabel("time since the first state [min]"); ax[1].set_ylabel("best focus - straight line [um]")
ax[1].set_title("(b) residuals in time order (label: DM step)", loc="left", fontsize=10); ax[1].grid(alpha=.3)
ax[2].plot(amp, a4, "o"); ax[2].set_xlabel("DM defocus command [nm RMS of mirror surface]"); ax[2].set_ylabel("a4 measured by the SHS [nm]")
ax[2].set_title("(c) SHS response to the DM command", loc="left", fontsize=10); ax[2].grid(alpha=.3)
fig.tight_layout(); fig.savefig(RUN / "p2_analysis.png", dpi=90)
