"""25 Nov 2026: cross-check of a P2 v4/v5 run: is focus against SHS defocus a straight line? Fits x = a + b c + q c^2
(all states, and without the first +200 state) and compares the slope at c = 0 with the straight-line slope.
usage: python p2_quadcheck.py run_<HHMMSS>   (reads p2_analysis_v4.json there; prints only)"""
import json, sys
import numpy as np
d = json.load(open(f"{sys.argv[1]}/p2_analysis_v4.json")); r = d["rows"]; R = d["R"]
c = np.array([q["c_interp"] for q in r]); x = np.array([q["x_r2"] for q in r])
first200 = [i for i, q in enumerate(r) if q["amp"] == 200][0]
for name, sel in (("all states", np.ones(len(r), bool)), (f"without state {first200}", np.arange(len(r)) != first200)):
    A = np.column_stack([np.ones(sel.sum()), c[sel], c[sel] ** 2]); co, *_ = np.linalg.lstsq(A, x[sel], rcond=None)
    e = x[sel] - A @ co; se = np.sqrt(np.diag((e @ e / (sel.sum() - 3)) * np.linalg.inv(A.T @ A)))
    co2, *_ = np.linalg.lstsq(A[:, :2], x[sel], rcond=None); e2 = x[sel] - A[:, :2] @ co2
    F = lambda s: np.sqrt(abs(s) * 1e6 / (8 * R * R))
    print(f"{name}: quadratic {1e3 * co[2]:+.1f} +- {1e3 * se[2]:.1f} um per (nm/lenslet^2)^2, slope at 0 {co[1]:.4f} -> F {F(co[1]):.3f}; "
          f"straight line F {F(co2[1]):.3f}; rms {1e3 * e.std(ddof=3):.1f} / {1e3 * e2.std(ddof=2):.1f} um")
