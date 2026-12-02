"""2 Dec 2026 (log 20261202 §1; plan reports/plans/20261202_fnumber_discrepancy.md, test O1). Stored data only.

Question: the defocus rate (DR) and the lamp cone scan disagree by 1.6 % with the field lens (log 20261201 §2.4) but
agreed without it (11 Nov). Which link of the DR chain changed between 11 Nov (no lens, SHS in reflection, GC direct)
and 25 Nov / 1 Dec (lens in, SHS direct, GC in reflection on pellicle 2)?

The DR runs record, per DM state (Noll 4 amplitude 'amp', nm RMS of mirror surface): the best focus x on the GC1350
stage and the SHS curvature c (nm per lenslet^2). The DM wavefront over the fixed mask does not depend on the optics
after the DM, so (assuming the DM response is stable between the days):
  - dx/damp (stage mm per nm of command, SHS not used) scales as F^2:  ratio lens / no lens = (F_l / F_n)^2;
  - R^2 dc/damp (wavefront PV seen by the SHS per nm of command) should NOT change: a change = SHS gain / rim R;
  - dx/dc (mm per nm/lenslet^2) is an instrument constant, 2 (f_col / pitch)^2 = 0.889 mm per nm/lenslet^2 for the
    nominal 50 mm collimator and 75 um lenslets, independent of the beam F (own derivation, Newton's equation;
    in the plan): a change = SHS gain or GC vs SHS focus coupling or stage.
Best focus: vertex of one parabola through the whole r2 curve (primary of every run); c = mean of the SHS readings
before and after the scan (same for all runs, so the days compare like with like).
usage: python dm_response_compare.py      Output: dm_response_compare.out / .json / .png
"""
import json
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import numpy as np  # noqa: E402

HERE = Path(__file__).resolve().parent; D = HERE.parent.parent
RUNS = [("11 Nov run 2 (no lens, lamp)", "20261111/p2_defocus/run_144145", "20261111/p2_defocus/rim_today.json"),
        ("11 Nov run 3 (no lens, lamp)", "20261111/p2_defocus/run_152134", "20261111/p2_defocus/rim_today.json"),
        ("25 Nov run 1 (lens, HeNe)", "20261125/p2_defocus/run_171012", "20261125/p2_defocus/rim_today.json"),
        ("25 Nov run 2 (lens, HeNe)", "20261125/p2_defocus/run_173441", "20261125/p2_defocus/rim_today.json"),
        ("1 Dec (lens, lamp)", "20261201/fnum/run_143417", "20261201/fnum/rim_today.json"),
        ("2 Dec T2 (lens, lamp)", "20261202/discrepancy/run_124214", "20261202/discrepancy/rim_today.json")]  # T2 added 13:10
lines = []


def p(*a):
    t = " ".join(str(x) for x in a); print(t); lines.append(t)


def fit(x, y):
    A = np.column_stack([np.ones_like(x), x]); coef, *_ = np.linalg.lstsq(A, y, rcond=None)
    r = y - A @ coef; s2 = (r ** 2).sum() / (len(y) - 2); cov = s2 * np.linalg.inv(A.T @ A)
    return coef[1], np.sqrt(cov[1, 1]), coef[0]


out = {}; fig, ax = plt.subplots(1, 3, figsize=(15, 4.4))
p(f"{'run':30s} {'n':>2s} {'R':>7s} {'dx/damp um/nm':>16s} {'dc/damp':>18s} {'R2 dc/damp nm/nm':>18s} {'dx/dc mm/(nm/l2)':>18s} {'F_DR':>7s}")
for lab, run, rim in RUNS:
    rd = D / run
    if not (rd / "states.json").exists():
        p(f"{lab}: missing"); continue
    R = float(list(json.loads((D / rim).read_text()).values())[0]["R_mean"])
    ST = json.loads((rd / "states.json").read_text())["states"]; A, X, C = [], [], []
    for s in ST:
        f = rd / f"gc_{s['k']:02d}_scan.npz"
        if not f.exists():
            continue
        z = np.load(f); q = np.polyfit(z["x"], z["r2"], 2); xv = -q[1] / (2 * q[0])
        if not (z["x"][0] < xv < z["x"][-1] and q[0] > 0):
            continue
        A.append(s["amp"]); X.append(xv); C.append((np.mean(s["shs_before"]["c"]) + np.mean(s["shs_after"]["c"])) / 2)
    A, X, C = map(np.array, (A, X, C))
    sx, ex, _ = fit(A, X); sc, ec, _ = fit(A, C); sxc, exc, _ = fit(C, X)
    F = np.sqrt(abs(sxc) * 1e6 / (8 * R ** 2))
    out[lab] = {"n": len(A), "R": R, "dx_damp_um_per_nm": 1e3 * sx, "se": 1e3 * ex, "dc_damp": sc, "dc_damp_se": ec,
                "R2_dc_damp": R ** 2 * sc, "R2_dc_damp_se": R ** 2 * ec, "dx_dc": sxc, "dx_dc_se": exc, "F_DR": F}
    p(f"{lab:30s} {len(A):2d} {R:7.3f} {1e3 * sx:+8.4f} +- {1e3 * ex:.4f} {sc:+.6f} +- {ec:.6f} {R ** 2 * sc:+8.4f} +- {R ** 2 * ec:.4f}"
      f" {sxc:+8.4f} +- {exc:.4f} {F:7.3f}")
    ax[0].plot(A, X - X[A == 0].mean(), "o", ms=4, label=lab)
    ax[1].plot(A, R ** 2 * (C - C[A == 0].mean()), "o", ms=4, label=lab)
nl = [v for k, v in out.items() if "no lens" in k]; ln = [v for k, v in out.items() if "lens," in k and "no lens" not in k]
if nl and ln:
    def m(lst, key):
        return np.mean([v[key] for v in lst])
    for key, what in (("dx_damp_um_per_nm", "dx/damp (SHS not used): ratio = (F_lens / F_nolens)^2"),
                      ("R2_dc_damp", "R^2 dc/damp (SHS PV per command): expected ratio 1"),
                      ("dx_dc", "dx/dc (instrument constant): expected ratio 1")):
        r = m(ln, key) / m(nl, key)
        p(f"lens / no lens, {what}: {r:.4f}" + (f"  -> F ratio sqrt = {np.sqrt(abs(r)):.4f}" if key == "dx_damp_um_per_nm" else ""))
    p("for reference: F ratio cone scan 17.705 / 16.995 = 1.0418; defocus rate 17.992 / 17.029 = 1.0566; model (as built) 1.0456")
    p("nominal dx/dc = 2 (50 / 0.075)^2 nm = 0.8889 mm per nm/lenslet^2")
ax[0].set_xlabel("DM Noll 4 command [nm RMS mirror surface]"); ax[0].set_ylabel("best focus minus mean zero-state focus [mm]")
ax[0].set_title("(a) focus shift on the GC1350 stage (SHS not used)", fontsize=9)
ax[1].set_xlabel("DM Noll 4 command [nm RMS mirror surface]"); ax[1].set_ylabel("R$^2$ x SHS curvature change [nm]")
ax[1].set_title("(b) wavefront PV seen by the SHS per command", fontsize=9)
labs = list(out); ax[2].errorbar(range(len(labs)), [out[k]["dx_dc"] for k in labs], yerr=[out[k]["dx_dc_se"] for k in labs], fmt="o")
ax[2].axhline(-0.8889, color="k", ls="--", lw=1, label="nominal -0.889 (50 mm collimator, 75 um lenslets)")
ax[2].set_xticks(range(len(labs))); ax[2].set_xticklabels([k.replace(" (", "\n(") for k in labs], fontsize=7)
ax[2].set_ylabel("dx/dc [mm per nm/lenslet$^2$]"); ax[2].set_title("(c) focus shift per SHS curvature (instrument constant)", fontsize=9)
ax[2].legend(fontsize=7)
for a in ax[:2]:
    a.legend(fontsize=7); a.grid(alpha=0.3)
fig.tight_layout(); fig.savefig(HERE / "dm_response_compare.png", dpi=110)
(HERE / "dm_response_compare.json").write_text(json.dumps(out, indent=1, default=float))
(HERE / "dm_response_compare.out").write_text("\n".join(lines) + "\n")
