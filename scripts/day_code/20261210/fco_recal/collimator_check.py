"""9 Dec 2026, Dummy LOR REF WFS: collimator focal length f and lenslet position e from the curvature of the 15:53 FCO
scan (analyse_scan.json), with the lenslet pitch p = P(x_coll) and q = d/p = 35.6 +- 0.4 (log 20261209 §3.1).
Model (log §3.3): P = p (1 - q p u), u = dz / (f^2 - e dz), dz = 2 (x - xc); to second order in dz
u = dz / f^2 + e dz^2 / f^4, so dP/dx at xc = -2 q p^2 / f^2 and d2P/dx2 = -8 q p^2 e / f^4. Own derivation.
Also: an exact fit of the model (p, xc, f, e free with q fixed) on the 14 points. Writes collimator_check.json."""
import json
from pathlib import Path
import numpy as np
from scipy import optimize
OUT = Path(__file__).resolve().parent
import sys
SRC = sys.argv[1] if len(sys.argv) > 1 else "analyse_scan.json"   # 16:07 rescan: analyse_scan_160730_fco.json
a = json.load(open(OUT / SRC))
x = np.array([r["fco"] for r in a["rows"]]); P = np.array([r["pitch_all"] for r in a["rows"]]) * 2.74e-3
out = {}
# p, xc, f, e are degenerate on a parabola (three coefficients): xc is fixed at the shear-plate collimation position
# (user: about 8 mm; taken 8 +- 1 mm), q at 35.6 +- 0.4.
for xc in (7.0, 8.0, 9.0):
    for q in (35.2, 35.6, 36.0):
        def model(par):
            p, f, e = par
            dz = 2 * (x - xc)
            return p * (1 - q * p * dz / (f * f - e * dz)) - P
        r = optimize.least_squares(model, [0.384, 100, 0])
        J = r.jac; cov = np.linalg.inv(J.T @ J) * (r.fun @ r.fun) / (len(P) - 3)
        pe = np.sqrt(np.diag(cov))
        k = f"xc={xc},q={q}"
        out[k] = {"p_um": r.x[0] * 1e3, "p_err_um": pe[0] * 1e3, "f_mm": r.x[1], "f_err": pe[1], "e_mm": r.x[2],
                  "e_err": pe[2], "rms_px": float(np.std(r.fun) / 2.74e-3)}
        print(k, {kk: round(float(v), 3) for kk, v in out[k].items()})
json.dump(out, open(OUT / SRC.replace("analyse_scan", "collimator_check"), "w"), indent=1)
