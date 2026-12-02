"""[1 Dec 2026: unchanged copy of data/20261125/p2_defocus/p2_analysis_v4.py, log 20261201 §2.] Analysis of a P2 version-4 run (p2_run_v4.py; plan reports/plans/20261125_p2_defocus_fieldlens.md; log 20261125 §3).

Written 25 Nov 17:21, during run 1, before looking at its fit (only the per-state console lines had been seen).
Differences from p2_analysis_v2.py: v4 has no SHS map at every stage position (the wheel is at 6 during the GC scan),
only K maps before and K maps after each scan. Per state:
  - best focus x = vertex of ONE parabola through the whole r2 curve (primary, as v2); sharpness S vertex as cross-check;
  - c at the moment of best focus (primary) = linear interpolation between the mean c before and the mean c after the
    scan, at the fraction of the scan where x lies (the scan runs in increasing x at constant speed);
    cross-check: c = mean of before and after;
  - drift = c after - c before.
Line x = x0 + s c over the states (unweighted least squares, standard error from the residual scatter);
F = sqrt(|s| / (8 R^2)) with s in nm of stage per nm/lenslet^2 and R = rim radius in lenslets (rim_today.json);
equivalently a4 = c R^2 / (2 sqrt 3), rate = |da4/dx|, F = sqrt(1 / (16 sqrt 3 rate)).
Checks of the plan: slope SE <= 0.9 %; every focus bracketed; the zero-defocus foci agree within 3 SE of one focus.
usage: python p2_analysis_v4.py run_<HHMMSS>      Output: p2_analysis_v4.out / .json / .png in the run folder.
"""
import json
import sys
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import numpy as np  # noqa: E402

HERE = Path(__file__).resolve().parent; RUN = (HERE / sys.argv[1]).resolve()
rim = json.loads((HERE / "rim_today.json").read_text()); R = float(list(rim.values())[0]["R_mean"])
d = json.loads((RUN / "states.json").read_text()); ST = d["states"]; lines = []


def p(*a):
    t = " ".join(str(x) for x in a); print(t); lines.append(t)


def vert(x, y):
    q = np.polyfit(x, y, 2); return -q[1] / (2 * q[0]), q


def line(c, x):
    A = np.column_stack([np.ones_like(c), c]); coef, *_ = np.linalg.lstsq(A, x, rcond=None)
    res = x - A @ coef; dof = len(x) - 2; s2 = (res ** 2).sum() / dof
    cov = s2 * np.linalg.inv(A.T @ A); return coef, np.sqrt(np.diag(cov)), res


def fnum(s_mm):
    return np.sqrt(abs(s_mm) * 1e6 / (8 * R ** 2))


rows = []
for s in ST:
    z = np.load(RUN / f"gc_{s['k']:02d}_scan.npz"); x = z["x"]
    xr, qr = vert(x, z["r2"]); xs, qs = vert(x, z["S"])
    cb, ca = np.mean(s["shs_before"]["c"]), np.mean(s["shs_after"]["c"])
    f = float(np.clip((xr - x[0]) / (x[-1] - x[0]), 0, 1))
    inside = x[0] < xr < x[-1] and qr[0] > 0
    rows.append({"k": s["k"], "amp": s["amp"], "x_r2": xr, "x_S": xs, "c_interp": cb + f * (ca - cb), "c_mean": (cb + ca) / 2,
                 "c_before": cb, "c_after": ca, "drift": ca - cb, "frac": f, "bracketed": bool(inside),
                 "x_r2_console": s["x_r2"], "exposure_us": s["exposure_us"]})
p(f"run {RUN.name}: {len(rows)} states, R = {R:.4f} lenslets (rim fit), source {d.get('source')}, base {d['base']}")
p("  k  amp    x_r2 [mm]  x_S [mm]  c_before  c_after   drift   c_interp  bracketed")
for r in rows:
    p(f" {r['k']:2d} {r['amp']:+4d}  {r['x_r2']:9.4f} {r['x_S']:9.4f}  {r['c_before']:+8.4f} {r['c_after']:+8.4f} {r['drift']:+7.4f}  "
      f"{r['c_interp']:+8.4f}  {r['bracketed']}")
X = np.array([r["x_r2"] for r in rows]); XS = np.array([r["x_S"] for r in rows])
out = {"R": R, "rows": rows, "fits": {}}
for name, xv, ckey in (("primary: r2 focus, c interpolated", X, "c_interp"), ("c mean of before/after", X, "c_mean"),
                       ("sharpness focus, c interpolated", XS, "c_interp"), ("c before only", X, "c_before"),
                       ("c after only", X, "c_after")):
    C = np.array([r[ckey] for r in rows]); coef, err, res = line(C, xv)
    F = fnum(coef[1]); dF = F * 0.5 * err[1] / abs(coef[1])
    p(f"{name:36s}: slope {coef[1]:+.5f} +- {err[1]:.5f} mm per nm/lenslet^2 ({100 * err[1] / abs(coef[1]):.2f} %), "
      f"x0 {coef[0]:.4f} mm, residual rms {1e3 * res.std(ddof=2):.1f} um -> F = {F:.3f} +- {dF:.3f}")
    out["fits"][name] = {"slope": coef[1], "slope_se": err[1], "x0": coef[0], "rms_um": 1e3 * res.std(ddof=2), "F": F, "F_se": dF}
z0 = [r for r in rows if r["amp"] == 0]
C = np.array([r["c_interp"] for r in rows]); coef, err, res = line(C, X)
r0 = [res[i] for i, r in enumerate(rows) if r["amp"] == 0]
p(f"zero-defocus states: x_r2 {[round(r['x_r2'], 4) for r in z0]}, c {[round(r['c_interp'], 3) for r in z0]}; residuals from the line "
  f"{[round(1e3 * v, 1) for v in r0]} um (single-focus scatter {1e3 * res.std(ddof=2):.1f} um)")
p(f"all bracketed: {all(r['bracketed'] for r in rows)}; |drift| mean {np.mean(np.abs([r['drift'] for r in rows])):.3f} nm/lenslet^2")
for Fm in (16.89, 17.71, 18.0):
    p(f"expected slope for F/{Fm}: {8 * Fm ** 2 * R ** 2 * 1e-6:.4f} mm per nm/lenslet^2")
(RUN / "p2_analysis_v4.json").write_text(json.dumps(out, indent=1, default=float))
(RUN / "p2_analysis_v4.out").write_text("\n".join(lines) + "\n")

fig, ax = plt.subplots(1, 2, figsize=(12, 4.8))
cs = np.array([r["c_interp"] for r in rows])
ax[0].plot(cs, X, "o", label="best focus (r2 parabola)")
cc = np.linspace(cs.min(), cs.max(), 2); ax[0].plot(cc, coef[0] + coef[1] * cc, "-", label=f"line: F = {fnum(coef[1]):.2f}")
ax[0].set_xlabel("SHS defocus curvature c [nm per lenslet$^2$]"); ax[0].set_ylabel("GC1350 stage position of best focus [mm]")
ax[0].set_title(f"{RUN.parent.parent.name} {RUN.name}, field lens in, {d.get('source')}, DM Fizeau flat + Noll 4\nbest focus on the GC1350 against SHS defocus", fontsize=9)   # 1 Dec: title from the run (was fixed to 25 Nov HeNe)
ax[0].legend(fontsize=8)
ax[1].plot(cs, 1e3 * res, "o"); ax[1].axhline(0, color="k", lw=0.5)
for r, v in zip(rows, res):
    ax[1].annotate(str(r["k"]), (r["c_interp"], 1e3 * v), fontsize=7)
ax[1].set_xlabel("c [nm per lenslet$^2$]"); ax[1].set_ylabel("residual from the line [um]")
ax[1].set_title("residuals, labelled with the state number (order of acquisition)", fontsize=9)
fig.tight_layout(); fig.savefig(RUN / "p2_analysis_v4.png", dpi=110)
