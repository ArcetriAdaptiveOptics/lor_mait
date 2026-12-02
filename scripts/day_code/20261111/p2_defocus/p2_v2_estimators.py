"""P2 version 2 (log 20261111 section 3): does the result depend on how the best focus is extracted?
Estimators of the best focus per DM state: whole-curve parabola of r2 (the primary of p2_analysis_v2.py); parabola of
r2 / of the sharpness S restricted to +-W mm around the extreme point (W = 0.45, 0.6, 0.75); the run's own 5-point
vertices (states.json). For each: line x = x0 + s a4 (a4 at that best focus), F and its statistical error; the same
with the states whose best focus lies more than 0.45 mm from the scan centre left out. Output p2_v2_estimators.out.
usage: python p2_v2_estimators.py run_<HHMMSS>"""
import json, sys
from pathlib import Path
import numpy as np
HERE = Path(__file__).resolve().parent; RUN = HERE / sys.argv[1]
R = float(list(json.loads((HERE / "rim_today.json").read_text()).values())[0]["R_mean"]); K = R ** 2 / (2 * np.sqrt(3))
ST = json.loads((RUN / "states.json").read_text())["states"]; Z = [np.load(RUN / f"gc_{s['k']:02d}_scan.npz") for s in ST]
lines = []
def p(t): print(t); lines.append(t)
def vert(x, y): q = np.polyfit(x, y, 2); return -q[1] / (2 * q[0])
def local(x, y, W, sign):
    i = np.argmax(sign * y); x0 = x[i]
    for _ in range(3):
        m = np.abs(x - x0) <= W + 1e-9; x0 = vert(x[m], y[m])
    return x0
def fit(xb, sel, deg=1):
    a4 = np.array([np.polyval(np.polyfit(z["x"], z["c"], deg), xv) for z, xv in zip(Z, xb)]) * K
    A = np.column_stack([np.ones(sel.sum()), a4[sel]]); c, *_ = np.linalg.lstsq(A, xb[sel], rcond=None)
    r = xb[sel] - A @ c; s2 = (r ** 2).sum() / (sel.sum() - 2); se = np.sqrt(s2 * np.linalg.inv(A.T @ A)[1, 1])
    F = np.sqrt(1e6 / (16 * np.sqrt(3)) * abs(c[1])); return F, 0.5 * F * se / abs(c[1]), np.sqrt(s2) * 1e3, se / abs(c[1]) * 100
est = {"r2 whole curve": np.array([vert(z["x"], z["r2"]) for z in Z]), "S whole curve": np.array([vert(z["x"], z["S"]) for z in Z])}
for W in (0.45, 0.6, 0.75):
    est[f"r2 within {W} mm"] = np.array([local(z["x"], z["r2"], W, -1) for z in Z])
    est[f"S within {W} mm"] = np.array([local(z["x"], z["S"], W, +1) for z in Z])
est["r2 run 5-point"] = np.array([s["x_r2"] for s in ST]); est["S run 5-point"] = np.array([s["x_S"] for s in ST])
off = est["r2 within 0.6 mm"] - np.array([z["x"].mean() for z in Z]); cen = np.abs(off) <= 0.45
p("best focus minus scan centre [mm], per state: " + " ".join(f"{o:+.2f}" for o in off))
p(f"states with the best focus within 0.45 mm of the scan centre: {cen.sum()} of {len(ST)} (k = {[s['k'] for s, c in zip(ST, cen) if c]})")
p(f"{'estimator':20s} | all 16 states: F, slope error %, residual rms um | centred states only: F, %, um")
for n, xb in est.items():
    a = fit(xb, np.ones(len(ST), bool)); b = fit(xb, cen)
    p(f"{n:20s} | {a[0]:.3f} +- {a[1]:.3f}, {a[3]:.2f} %, {a[2]:5.1f} | {b[0]:.3f} +- {b[1]:.3f}, {b[3]:.2f} %, {b[2]:5.1f}")
p("defocus at best focus from a quadratic (instead of a straight line) through the 17 SHS readings of each scan:")
for n in ("r2 whole curve", "S whole curve", "S within 0.75 mm"):
    a = fit(est[n], np.ones(len(ST), bool), 2); p(f"{n:20s} | {a[0]:.3f} +- {a[1]:.3f}, {a[3]:.2f} %, {a[2]:5.1f}")
amp = np.array([s["amp"] for s in ST])
for a_ in (200, 100, 0, -100, -200): p(f"step {a_:+4d}: best focus minus scan centre, mean {off[amp == a_].mean():+.2f} mm")
(RUN / "p2_v2_estimators.out").write_text("\n".join(lines) + "\n")
