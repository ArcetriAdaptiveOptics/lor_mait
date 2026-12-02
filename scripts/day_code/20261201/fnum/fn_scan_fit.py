"""[1 Dec 2026: unchanged copy of data/20261118/fnum/fn_scan_fit.py, lamp cone scan with the field lens, log 20261201 §2.3.] Fit of a stage scan (fn_scan.py): F/# from the beam size vs camera position.

Valid points: not saturated, beam not touching the sensor border, edge found, and beam larger than DMIN (near the focus
the size is set by diffraction and aberrations, not by the cone). Single branch (the scan stays on one side of the
focus): D = s * (x - x_f), F/# = 1 / |s|. The F/# comes from the edge diameter (ellipse of the 50 % points, the
geometric definition). The second-moment radius is fitted too, as a check that the cone is straight: its slope gives an
F/# only through a D/sigma ratio that is not constant along the scan (different apparent focus for the two measures),
so the 'moments' F/# printed here (median D/sigma) is indicative only. Residuals and a sliding fit (window of WIN mm) show whether the cone is straight.
Usage: python fn_scan_fit.py <scan folder> [DMIN_mm] [WIN_mm]. Writes fit.json and fit.png in the scan folder.
"""
import json
import sys
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

F = Path(sys.argv[1]); DMIN = float(sys.argv[2]) if len(sys.argv) > 2 else 0.5; WIN = float(sys.argv[3]) if len(sys.argv) > 3 else 10.0
rows = [json.loads(l) for l in (F / "scan.jsonl").read_text().splitlines() if l.strip()]
ok = [r for r in rows if not r["saturated_at_min_exposure"] and r["saturated_px"] == 0 and not r.get("touches_border")
      and r.get("d_edge_mm") and r["d_edge_mm"] > DMIN]
x = np.array([r["x_mm"] for r in ok]); d = np.array([r["d_edge_mm"] for r in ok]); s = np.array([r["sigma_mm"] for r in ok])
k = np.median(d / s); sd = s * k


def line(xv, yv):
    A = np.column_stack([xv, np.ones_like(xv)]); c, res, *_ = np.linalg.lstsq(A, yv, rcond=None)
    r = yv - A @ c; cov = np.linalg.inv(A.T @ A) * (r @ r) / max(len(xv) - 2, 1)
    return c[0], c[1], np.sqrt(cov[0, 0]), r


se, be, ese, re = line(x, d); sm, bm, esm, rm = line(x, sd)
out = {"scan": F.name, "n_points": len(rows), "n_valid": len(ok), "DMIN_mm": DMIN, "x_range_mm": [float(x.min()), float(x.max())],
       "edge": {"slope": se, "slope_err": ese, "F": 1 / abs(se), "F_err": ese / se ** 2, "x_focus_mm": -be / se, "rms_resid_mm": float(np.std(re))},
       "moments": {"D_over_sigma": float(k), "slope": sm, "slope_err": esm, "F": 1 / abs(sm), "F_err": esm / sm ** 2,
                   "x_focus_mm": -bm / sm, "rms_resid_mm": float(np.std(rm))}}
# sliding fit
cen, Fe, Fm = [], [], []
for c0 in np.arange(x.min() + WIN / 2, x.max() - WIN / 2 + 1e-6, 1.0):
    sel = np.abs(x - c0) <= WIN / 2
    if sel.sum() >= 4:
        cen.append(c0); Fe.append(1 / abs(line(x[sel], d[sel])[0])); Fm.append(1 / abs(line(x[sel], sd[sel])[0]))
out["sliding"] = {"window_mm": WIN, "centre_mm": cen, "F_edge": Fe, "F_moments": Fm}
(F / "fit.json").write_text(json.dumps(out, indent=1, default=float))
print(json.dumps({k_: v for k_, v in out.items() if k_ != "sliding"}, indent=1, default=float))

BLUE, ORANGE, MUTED, GRID = "#2a78d6", "#eb6834", "#6b6a63", "#e4e3dc"
fig, ax = plt.subplots(1, 3, figsize=(14, 4), gridspec_kw={"width_ratios": [1.3, 1, 1]})
allx = np.array([r["x_mm"] for r in rows]); alld = np.array([r.get("d_edge_mm") or np.nan for r in rows])
ax[0].plot(allx, alld, "o", mfc="none", color=MUTED, ms=5, label="all positions")
ax[0].plot(x, d, "o", color=BLUE, ms=5, label=f"edge diameter (valid): F/{out['edge']['F']:.2f} +- {out['edge']['F_err']:.2f}")
ax[0].plot(x, sd, "s", color=ORANGE, ms=4, label=f"2nd moments x {k:.2f} (shape check; F/{out['moments']['F']:.2f} indicative)")
xx = np.linspace(min(allx.min(), out["edge"]["x_focus_mm"]), allx.max(), 50)
ax[0].plot(xx, se * xx + be, color=BLUE, lw=1); ax[0].plot(xx, sm * xx + bm, color=ORANGE, lw=1, ls="--")
ax[0].set_xlabel("stage position [mm]"); ax[0].set_ylabel("beam diameter [mm]"); ax[0].legend(frameon=False, fontsize=7.5)
ax[0].set_title("beam size vs stage position", loc="left", fontsize=9)
ax[1].plot(x, re * 1e3, "o", color=BLUE, ms=4, label="edge"); ax[1].plot(x, rm * 1e3, "s", color=ORANGE, ms=3, label="moments")
ax[1].axhline(0, color=MUTED, lw=0.8); ax[1].set_xlabel("stage position [mm]"); ax[1].set_ylabel("residual [um]")
ax[1].legend(frameon=False, fontsize=7.5); ax[1].set_title("residuals of the straight-line fit", loc="left", fontsize=9)
ax[2].plot(cen, Fe, "o-", color=BLUE, ms=4, label="edge"); ax[2].plot(cen, Fm, "s-", color=ORANGE, ms=3, label="moments")
ax[2].axhline(16.89, color=MUTED, ls=":", lw=1, label="target F/16.89")
ax[2].set_xlabel("window centre [mm]"); ax[2].set_ylabel("F/#"); ax[2].legend(frameon=False, fontsize=7.5)
ax[2].set_title(f"F/# in a sliding {WIN:.0f} mm window", loc="left", fontsize=9)
for a_ in ax:
    a_.grid(color=GRID, lw=0.6)
    for s_ in ("top", "right"): a_.spines[s_].set_visible(False)
fig.tight_layout(); fig.savefig(F / "fit.png", dpi=120)
