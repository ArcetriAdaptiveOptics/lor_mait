"""2 Dec 2026 (log 20261202 §1, plan test O2). Stored data only. Does the definition of the SHS curvature c at the
time of best focus change the defocus-rate F? Runs that recorded the SHS during the GC scan (11 Nov v2/v3: npz 'c', 't';
25 Nov / 1 Dec v4-v6: states 'c_scan', 't_scan' if present) are analysed with three definitions:
  (1) 'during': straight line through the SHS readings taken during the scan, evaluated at the time of best focus
      (11 Nov primary); (2) 'mean': mean of before and after; (3) 'interp': before/after interpolated to the scan
      fraction of best focus (25 Nov / 1 Dec primary). Best focus = one parabola through the whole r2 curve.
usage: python c_definition_check.py     Output: c_definition_check.out
"""
import json
from pathlib import Path
import numpy as np

HERE = Path(__file__).resolve().parent; D = HERE.parent.parent
RUNS = [("11 Nov run 2", "20261111/p2_defocus/run_144145", "20261111/p2_defocus/rim_today.json"),
        ("11 Nov run 3", "20261111/p2_defocus/run_152134", "20261111/p2_defocus/rim_today.json"),
        ("25 Nov run 1", "20261125/p2_defocus/run_171012", "20261125/p2_defocus/rim_today.json"),
        ("25 Nov run 2", "20261125/p2_defocus/run_173441", "20261125/p2_defocus/rim_today.json"),
        ("1 Dec", "20261201/fnum/run_143417", "20261201/fnum/rim_today.json"),
        ("2 Dec T2", "20261202/discrepancy/run_124214", "20261202/discrepancy/rim_today.json")]  # T2 added 13:10
lines = []


def p(t):
    print(t); lines.append(t)


def F_of(C, X, R):
    A = np.column_stack([np.ones_like(C), C]); coef, *_ = np.linalg.lstsq(A, X, rcond=None)
    r = X - A @ coef; s2 = (r ** 2).sum() / (len(X) - 2); se = np.sqrt(s2 * np.linalg.inv(A.T @ A)[1, 1])
    F = np.sqrt(abs(coef[1]) * 1e6 / (8 * R ** 2)); return F, F * 0.5 * se / abs(coef[1]), coef[1], se


for lab, run, rim in RUNS:
    rd = D / run; R = float(list(json.loads((D / rim).read_text()).values())[0]["R_mean"])
    ST = json.loads((rd / "states.json").read_text())["states"]; X, Cd, Cm, Ci, dd = [], [], [], [], []
    for s in ST:
        f = rd / f"gc_{s['k']:02d}_scan.npz"
        if not f.exists():
            continue
        z = np.load(f); x = z["x"]; q = np.polyfit(x, z["r2"], 2); xv = -q[1] / (2 * q[0])
        if not (x[0] < xv < x[-1] and q[0] > 0):
            continue
        cb, ca = np.mean(s["shs_before"]["c"]), np.mean(s["shs_after"]["c"]); fr = (xv - x[0]) / (x[-1] - x[0])
        if "c" in z.files and len(z["c"]) == len(x):
            cs = np.asarray(z["c"], float)
        elif s.get("c_scan"):
            cs = np.asarray(s["c_scan"], float); cs = cs if len(cs) == len(x) else None
        else:
            cs = None
        if cs is not None and np.all(np.isfinite(cs)):
            pp = np.polyfit(x, cs, 1); cd = float(np.polyval(pp, xv))
        else:
            cd = np.nan
        X.append(xv); Cd.append(cd); Cm.append((cb + ca) / 2); Ci.append(cb + fr * (ca - cb)); dd.append(cd - (cb + ca) / 2)
    X, Cd, Cm, Ci = map(np.array, (X, Cd, Cm, Ci))
    res = [f"{lab:13s} n {len(X):2d}"]
    for name, C in (("during", Cd), ("mean", Cm), ("interp", Ci)):
        if np.all(np.isfinite(C)):
            F, e, sl, sse = F_of(C, X, R); res.append(f"{name} {F:.3f}+-{e:.3f} (dx/dc {sl:+.4f}+-{sse:.4f})")
        else:
            res.append(f"{name}  n/a  ")
    if np.all(np.isfinite(Cd)):
        res.append(f"| c_during - c_mean: mean {np.mean(dd):+.4f} nm/lenslet^2")
    p("  ".join(res))
(HERE / "c_definition_check.out").write_text("\n".join(lines) + "\n")
