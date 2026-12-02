"""Exit-pupil distance from the DM-tilt scan of exit_pupil.py (own analysis).
For each stage position x and each tilt axis, displacement vector D(x) = centroid(+tilt) - centroid(-tilt) per repeat
(the DM tilt acts as a field change; the differential cancels the stage-axis angle). Model: |D(s)| = delta (1 - s / L)
with s = x - x_focus (s > 0 upstream, towards the exit pupil). Linear fit of |D| vs x with the repeat scatter as
error: 1 / L = -slope / |D(x_focus)|. Frames touching the sensor border or with saturated pixels are flagged and
excluded from the fit.
Usage (from relay_align/): python data/20261030/pupil/exit_pupil_position.py <exit_pupil_HHMMSS folder> [X_FOCUS]
"""
import json
import sys
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

D = Path(sys.argv[1]); XF = float(sys.argv[2]) if len(sys.argv) > 2 else 3.19
res = json.loads((D / "tilt.json").read_text()); rows = res["rows"]; PIX = 4.65e-3
xs = sorted({r["x_mm"] for r in rows}); out = {"x_focus_mm": XF, "axes": {}}
fig, ax = plt.subplots(1, 2, figsize=(12, 4))
for k, (pl, mi) in enumerate((("+KL0", "-KL0"), ("+KL1", "-KL1"))):
    X, Dm, De, ok = [], [], [], []
    for x in xs:
        mags = []; bad = False
        for rep in sorted({r["rep"] for r in rows}):
            p = [r for r in rows if r["x_mm"] == x and r["rep"] == rep and r["tilt"] == pl]
            m = [r for r in rows if r["x_mm"] == x and r["rep"] == rep and r["tilt"] == mi]
            if not p or not m:
                continue
            mags.append(np.hypot(p[0]["cx"] - m[0]["cx"], p[0]["cy"] - m[0]["cy"]))
            bad |= p[0]["touches_border"] or m[0]["touches_border"] or p[0]["sat_px"] > 0 or m[0]["sat_px"] > 0
        X.append(x); Dm.append(np.mean(mags)); De.append(np.std(mags, ddof=1) / np.sqrt(len(mags)) if len(mags) > 1 else np.nan); ok.append(not bad)
    X, Dm, De, ok = map(np.array, (X, Dm, De, ok))
    sel = ok & (X >= XF + 5)                       # far from focus: the centroid of a defocused, aberrated spot is less biased
    name = pl[1:]
    if sel.sum() >= 3:
        w = 1 / np.maximum(De[sel], 0.1) ** 2
        A = np.column_stack([X[sel] - XF, np.ones(sel.sum())])
        cov = np.linalg.inv(A.T @ (A * w[:, None])); c = cov @ (A.T @ (w * Dm[sel]))
        r_ = Dm[sel] - A @ c; chi2 = float((r_ ** 2 * w).sum() / max(sel.sum() - 2, 1))
        cov *= max(chi2, 1.0)
        invL = -c[0] / c[1]; e_invL = np.sqrt(cov[0, 0]) / c[1]
        out["axes"][name] = {"points_used": int(sel.sum()), "delta_px": float(c[1]), "delta_um": float(c[1] * PIX * 1e3),
                             "slope_px_per_mm": float(c[0]), "slope_err": float(np.sqrt(cov[0, 0])), "inv_L_per_m": float(invL * 1e3),
                             "inv_L_err_per_m": float(e_invL * 1e3), "chi2_red": chi2}
        lo, hi = invL - 2 * e_invL, invL + 2 * e_invL
        print(f"{name}: delta {c[1]:.1f} px ({c[1] * PIX * 1e3:.0f} um), slope {c[0]:+.4f} +- {np.sqrt(cov[0, 0]):.4f} px/mm, "
              f"1/L = {invL * 1e3:+.3f} +- {e_invL * 1e3:.3f} 1/m (chi2_red {chi2:.1f}); 2-sigma range of L: "
              + ("|L| > %.1f m" % (1 / max(abs(lo), abs(hi)) / 1e3) if lo < 0 < hi else f"{1 / hi / 1e3:.1f} .. {1 / lo / 1e3:.1f} m"))
    a_ = ax[k]
    a_.errorbar(X[ok], Dm[ok], De[ok], fmt="o", label="valid"); a_.errorbar(X[~ok], Dm[~ok], De[~ok], fmt="x", color="#999", label="border / saturated")
    if name in out["axes"]:
        xx = np.linspace(XF, X.max(), 50); a_.plot(xx, out["axes"][name]["delta_px"] + out["axes"][name]["slope_px_per_mm"] * (xx - XF), "-")
        L19 = out["axes"][name]["delta_px"] * (1 - (xx - XF) / 19100); a_.plot(xx, L19, ":", label="model L = -19.1 m (no field lens)")
    a_.set_xlabel("stage x [mm] (upstream of the focus)"); a_.set_ylabel("|centroid(+tilt) - centroid(-tilt)| [px]")
    a_.set_title(f"DM tilt {name} +-{res['amp_um']} um", fontsize=9); a_.legend(fontsize=7); a_.grid(alpha=.3)
fig.tight_layout(); fig.savefig(D / "exit_pupil_position.png", dpi=105)
(D / "exit_pupil_position.json").write_text(json.dumps(out, indent=1))
