"""Analysis of a P2 version-2 run (p2_run_v2.py; plan reports/plans/20261110_p2_defocus_rate.md; log 20261111 §1).

Per DM state (one hold): the GC1350 focus scan gives the second-moment radius^2 (r2) and the sharpness S at 17 stage
positions; best focus x = vertex of ONE parabola through the whole curve (primary: r2, fixed before the run; S as a
cross-check). The SHS map taken at every stage position gives the defocus curvature c (nm per lenslet^2) against
time; the c at the moment of best focus = straight line of c against stage position, evaluated at x.
a4 = c R^2 / (2 sqrt 3) [nm RMS, Noll 4 on the rim radius R, lenslets; R from rim_today.json].
Line x = x0 + s a4 over the 16 states (unweighted least squares, error from the residual scatter):
rate = 1 / |s| [nm per mm], F = sqrt(1 / (16 sqrt 3 rate)).
usage: python p2_analysis_v2.py run_<HHMMSS>      Output: p2_analysis_v2.out / .json / .png in the run folder.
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


rows = []
for s in ST:
    z = np.load(RUN / f"gc_{s['k']:02d}_scan.npz"); x = z["x"]
    xr, qr = vert(x, z["r2"]); xs, qs = vert(x, z["S"])
    qc = np.polyfit(x, z["c"], 1); c_at = np.polyval(qc, xr); cres = z["c"] - np.polyval(qc, x)
    rows.append({"k": s["k"], "amp": s["amp"], "x_r2": xr, "x_S": xs, "c": c_at, "c_err": cres.std(ddof=2) / np.sqrt(len(x)),
                 "c_drift": qc[0] * (x[-1] - x[0]), "t": (z["t"][0] + z["t"][-1]) / 2,
                 "r2_resid": (z["r2"] - np.polyval(qr, x)).std(ddof=3)})
amp = np.array([r["amp"] for r in rows]); a4 = np.array([r["c"] for r in rows]) * R ** 2 / (2 * np.sqrt(3))
t = np.array([r["t"] for r in rows]); t = (t - t[0]) / 60
p(f"run {RUN.name}: {len(rows)} states, R = {R:.4f} lenslets")
for r, a in zip(rows, a4):
    p(f"  k {r['k']:2d} step {r['amp']:+4d}: a4 {a:+7.1f} nm (drift of c during the scan {r['c_drift']:+.3f} nm/lenslet^2), "
      f"best focus r2 {r['x_r2']:.4f} mm, S {r['x_S']:.4f} mm")
out = {"R": R, "a4": a4.tolist(), "amp": amp.tolist()}
for key, name in (("x_r2", "second moment (primary)"), ("x_S", "sharpness (cross-check)")):
    x = np.array([r[key] for r in rows]); A = np.column_stack([np.ones(len(x)), a4])
    coef, *_ = np.linalg.lstsq(A, x, rcond=None); res = x - A @ coef; dof = len(x) - 2; s2 = (res ** 2).sum() / dof
    se = np.sqrt(s2 * np.linalg.inv(A.T @ A)[1, 1]); rate = 1 / abs(coef[1]); F = np.sqrt(1e6 / (16 * np.sqrt(3) * rate))
    Fe = 0.5 * F * se / abs(coef[1])
    # quadratic term: is the relation straight?
    q3 = np.polyfit(a4, x, 2); A3 = np.column_stack([a4 ** 2, a4, np.ones(len(x))]); r3 = x - A3 @ q3
    q3e = np.sqrt((r3 ** 2).sum() / (len(x) - 3) * np.linalg.inv(A3.T @ A3)[0, 0])
    z0 = x[amp == 0]
    p(f"{name}: slope {coef[1] * 1e3:+.4f} +- {se * 1e3:.4f} um per nm ({se / abs(coef[1]) * 100:.2f} %), rate {rate:.2f} nm/mm, "
      f"F = {F:.3f} +- {Fe:.3f} (statistics only), residual rms {np.sqrt(s2) * 1e3:.1f} um (dof {dof}); "
      f"quadratic term {q3[0] * 1e6:+.3f} +- {q3e * 1e6:.3f} um per (100 nm)^2 x 1e-2; "
      f"zero-step residuals {np.round(res[amp == 0] * 1e3, 1).tolist()} um")
    out[key] = {"x": x.tolist(), "slope_mm_per_nm": coef[1], "slope_se": se, "x0": coef[0], "rate": rate, "F": F, "F_err": Fe,
                "resid_um": (res * 1e3).tolist(), "resid_rms_um": np.sqrt(s2) * 1e3}
p("prediction (plan): 126.5 nm/mm for F/16.89, 122.0 nm/mm for F/17.2; criterion: slope error <= 0.9 %")
(RUN / "p2_analysis_v2.out").write_text("\n".join(lines) + "\n")
(RUN / "p2_analysis_v2.json").write_text(json.dumps(out, indent=1, default=float))

fig, ax = plt.subplots(1, 4, figsize=(21, 4.8)); m = out["x_r2"]
for k, col in ((0, "tab:blue"), (1, "tab:red"), (3, "tab:green")):
    z = np.load(RUN / f"gc_{k:02d}_scan.npz"); xv, q = vert(z["x"], z["r2"]); xx = np.linspace(z["x"].min(), z["x"].max(), 50)
    ax[0].plot(z["x"], z["r2"], "o", color=col, label=f"DM step {ST[k]['amp']:+d} nm: best focus {xv:.3f} mm")
    ax[0].plot(xx, np.polyval(q, xx), "-", color=col); ax[0].axvline(xv, color=col, ls=":")
ax[0].set_xlabel("stage position [mm]"); ax[0].set_ylabel("spot size: second-moment radius squared [pixel^2]")
ax[0].set_title("(a) three focus scans and their parabolas", loc="left", fontsize=10); ax[0].legend(fontsize=8); ax[0].grid(alpha=.3)
x = np.array(m["x"]); aa = np.array([a4.min(), a4.max()])
ax[1].plot(a4, x, "o", label="measured (16 DM states)")
ax[1].plot(aa, m["x0"] + m["slope_mm_per_nm"] * aa, "r-", label=f"fit: {m['rate']:.1f} nm/mm -> F/{m['F']:.2f} +- {m['F_err']:.2f}")
ax[1].set_xlabel("defocus measured by the SHS during the scan [nm RMS]"); ax[1].set_ylabel("best focus of the GC1350 [mm]")
ax[1].set_title("(b) best focus against defocus", loc="left", fontsize=10); ax[1].legend(fontsize=8); ax[1].grid(alpha=.3)
ax[2].plot(a4, m["resid_um"], "o", label="measured - fitted line")
for F_, col in ((16.89, "tab:green"), (17.2, "tab:purple")):
    sl = -16 * np.sqrt(3) * F_ ** 2 / 1e6; al = np.linspace(a4.min(), a4.max(), 2)
    ax[2].plot(al, (sl - m["slope_mm_per_nm"]) * (al - a4.mean()) * 1e3, "--", color=col, label=f"where the points would lie for F/{F_}")
ax[2].axhline(0, color="r"); ax[2].set_xlabel("defocus measured by the SHS [nm RMS]"); ax[2].set_ylabel("best focus - fitted line [um]")
ax[2].set_title("(c) residuals (the two candidate F-numbers as dashed lines)", loc="left", fontsize=10); ax[2].legend(fontsize=8); ax[2].grid(alpha=.3)
for s in ST:
    z = np.load(RUN / f"gc_{s['k']:02d}_scan.npz")
    ax[3].plot(z["t"] - z["t"][0], (z["c"] - z["c"][0]) * R ** 2 / (2 * np.sqrt(3)), "-", lw=1,
               color={0: "k", 100: "tab:orange", 200: "tab:red", -100: "tab:cyan", -200: "tab:blue"}[s["amp"]])
ax[3].set_xlabel("time since the first stage position of the scan [s]"); ax[3].set_ylabel("change of the SHS defocus during one hold [nm RMS]")
ax[3].set_title("(d) the DM defocus drifts inside a hold (colour = DM step:\nblack 0, orange +100, red +200, cyan -100, blue -200)", loc="left", fontsize=10); ax[3].grid(alpha=.3)
fig.tight_layout(); fig.savefig(RUN / "p2_analysis_v2.png", dpi=90)
