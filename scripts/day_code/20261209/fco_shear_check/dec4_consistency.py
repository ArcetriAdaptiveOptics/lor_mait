"""9 Dec 2026: are the 4 Dec FCO scans (old source / FCO mount) consistent with the collimator f and lenslet position e
found from the 9 Dec 15:53 scan (collimator_check.json, xc = 8 mm, q = 35.6)? Fits the 4 Dec spot pitches with
p, f fixed and (a) e fixed: free xc + scan offset; (b) e free. Writes dec4_consistency.json."""
import json
from pathlib import Path
import numpy as np
from scipy import optimize
OUT = Path(__file__).resolve().parent; ROOT = OUT.parents[2]
c = json.load(open(OUT / "collimator_check.json"))["xc=8.0,q=35.6"]
p, f, e9, q = c["p_um"] * 1e-3, c["f_mm"], c["e_mm"], 35.6
g, x, P = [], [], []
for gi, s in enumerate(("154931_fco", "154744_fco")):
    for pt in json.load(open(ROOT / f"data/20261204/dummy_calib/{s}/scan_v2.json"))["points"]:
        g.append(gi); x.append(pt["fco"]); P.append(pt["pitch_px"] * 2.74e-3)
g, x, P = map(np.array, (g, x, P))
def m(xc, e, off):
    dz = 2 * (x - xc)
    return p * (1 - q * p * dz / (f * f - e * dz)) + off * (g == 1)
out = {}
ra = optimize.least_squares(lambda v: m(v[0], e9, v[1]) - P, [-9, 0])
out["e_fixed"] = {"e_mm": e9, "xc_mm": ra.x[0], "offset_px": ra.x[1] / 2.74e-3, "rms_px": float(np.std(ra.fun) / 2.74e-3),
                  "max_resid_px": float(np.abs(ra.fun).max() / 2.74e-3)}
rb = optimize.least_squares(lambda v: m(v[0], v[1], v[2]) - P, [-9, 0, 0])
J = rb.jac; cov = np.linalg.inv(J.T @ J) * (rb.fun @ rb.fun) / (len(P) - 3)
out["e_free"] = {"e_mm": rb.x[1], "e_err": float(np.sqrt(cov[1, 1])), "xc_mm": rb.x[0], "offset_px": rb.x[2] / 2.74e-3,
                 "rms_px": float(np.std(rb.fun) / 2.74e-3)}
print(json.dumps(out, indent=1, default=float))
json.dump(out, open(OUT / "dec4_consistency.json", "w"), indent=1, default=float)
