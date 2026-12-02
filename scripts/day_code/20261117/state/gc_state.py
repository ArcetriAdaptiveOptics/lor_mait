# -*- coding: utf-8 -*-
"""GC1350 with the field lens (17 Nov 2026, log 20261117 §1): best focus, spot position, beam path vs stage axis.

usage: python gc_state.py SCAN_DIR [REF_SCAN_DIR]
SCAN_DIR = fn_scan.py run of today (scan.jsonl: stage position, dark-subtracted centroid, second-moment sigma, 50 %
edge diameter per position). REF = a scan without the field lens (default: 11 Nov rep6, lamp, DM Fizeau flat settled,
log 20261111 §5).
(1) Best focus: straight lines D = |x - x_f| / F fitted to the 50 % edge diameter on both sides of the focus, points
    within 6 mm of the smallest second-moment sigma left out (there the edge estimator fails on the core + rings;
    17 Nov: 3 mm was not enough, 10-16 mm read 0.24-0.30 mm); x_f where the two lines
    cross; also the position of the smallest second-moment sigma.
(2) Beam path vs stage axis: straight-line fit of the centroid (sensor x, y; 4.65 um pixels) against the stage
    position, points with D_edge > 0.15 mm (away from focus, where the centroid of a saturating core is unreliable):
    the slope (um of lateral motion per mm of travel = mrad) is the angle between the beam's chief ray and the stage
    axis, in the camera frame. Centroid at the focus from the same lines.
Output: gc_state.out / .json / .png next to this script.
"""
import json
import sys
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import numpy as np  # noqa: E402

OUT = Path(__file__).resolve().parent; ROOT = OUT.parents[2]
PIX = 4.65e-3                                                    # mm
scan = Path(sys.argv[1]).resolve()
ref = Path(sys.argv[2]).resolve() if len(sys.argv) > 2 else ROOT / "data/20261111/fnum/fn_scan_rep6_180631"
L, R = [], {}


def load(d):
    rows = [json.loads(l) for l in open(d / "scan.jsonl")]
    rows = [r for r in rows if "centroid_px" in r]
    return {k: np.array([r.get(k) if r.get(k) is not None else np.nan for r in rows], float)
            for k in ("x_mm", "d_edge_mm", "sigma_mm", "saturated_px")} | {"c": np.array([r["centroid_px"] for r in rows])}


def lin(x, y):
    A = np.column_stack([x, np.ones_like(x)]); c, *_ = np.linalg.lstsq(A, y, rcond=None)
    r = y - A @ c; s2 = r @ r / max(len(x) - 2, 1); cov = s2 * np.linalg.inv(A.T @ A)
    return c, np.sqrt(np.diag(cov)), float(np.sqrt(s2))


def analyse(d, name):
    s = load(d); x, D = s["x_mm"], s["d_edge_mm"]
    xm = x[np.nanargmin(s["sigma_mm"])]
    far = np.isfinite(D) & (np.abs(x - xm) > 6)
    out = {"name": name, "dir": str(d.relative_to(ROOT)), "x_range": [float(x.min()), float(x.max())], "n": int(len(x))}
    lo, hi = far & (x < xm), far & (x > xm)
    if lo.sum() >= 2 and hi.sum() >= 2:
        (a1, b1), _, _ = lin(x[lo], D[lo]); (a2, b2), _, _ = lin(x[hi], D[hi])
        xf = (b2 - b1) / (a1 - a2); out.update(xf_edge=float(xf), F_lo=float(-1 / a1), F_hi=float(1 / a2), lines=[[a1, b1], [a2, b2]])
    else:
        (a, b), _, _ = lin(x[far], D[far]); xf = -b / a
        out.update(xf_edge=float(xf), F_one_side=float(abs(1 / a)), lines=[[a, b]])
    out["x_min_sigma"] = float(x[np.nanargmin(s["sigma_mm"])])
    ok = np.isfinite(D) & (D > 0.15)
    for k, j in (("x", 0), ("y", 1)):
        (m, q), (sm, _), rms = lin(x[ok], s["c"][ok, j] * PIX * 1000)        # um vs mm
        out[f"slope_{k}_um_per_mm"] = float(m); out[f"slope_{k}_se"] = float(sm); out[f"rms_{k}_um"] = rms
        out[f"cen_{k}_at_focus_px"] = float((m * out["xf_edge"] + q) / (PIX * 1000))
    out["angle_mrad"] = float(np.hypot(out["slope_x_um_per_mm"], out["slope_y_um_per_mm"]))
    out["_s"] = s
    return out


for d, name in ((scan, "17 Nov, field lens, HeNe"), (ref, "11 Nov, no field lens, lamp")):
    r = analyse(d, name); R[name] = r
    L.append(f"{name} ({r['dir']}, {r['n']} positions {r['x_range'][0]:.1f}-{r['x_range'][1]:.1f} mm):")
    L.append(f"  best focus (crossing of the 50 % edge lines) x_f = {r['xf_edge']:.2f} mm; smallest sigma at {r['x_min_sigma']:.1f} mm; "
             + (f"F from the slopes {r['F_lo']:.2f} / {r['F_hi']:.2f}" if "F_lo" in r else f"F one side {r['F_one_side']:.2f} (focus outside the scan: extrapolated)"))
    L.append(f"  spot at the focus ({r['cen_x_at_focus_px']:.1f}, {r['cen_y_at_focus_px']:.1f}) px")
    L.append(f"  centroid vs stage: x {r['slope_x_um_per_mm']:+.2f} ± {r['slope_x_se']:.2f} um/mm (rms {r['rms_x_um']:.1f} um), "
             f"y {r['slope_y_um_per_mm']:+.2f} ± {r['slope_y_se']:.2f} um/mm (rms {r['rms_y_um']:.1f} um) -> angle beam / stage axis "
             f"{r['angle_mrad']:.1f} mrad = {np.degrees(r['angle_mrad'] / 1000):.2f} deg")
(OUT / "gc_state.out").write_text("\n".join(L) + "\n", encoding="utf-8"); print("\n".join(L))
json.dump({k: {kk: vv for kk, vv in v.items() if kk != "_s"} for k, v in R.items()}, open(OUT / "gc_state.json", "w"), indent=1)

fig, ax = plt.subplots(1, 3, figsize=(17, 5))
for (name, r), col in zip(R.items(), ("#c0392b", "#1f6fb5")):
    s = r["_s"]; x = s["x_mm"]
    ax[0].plot(x, s["d_edge_mm"], "o", color=col, ms=4, label=f"{name}: focus {r['xf_edge']:.2f} mm")
    xx = np.linspace(min(x.min(), r["xf_edge"]), x.max(), 100)
    for a, b in r["lines"]:
        seg = xx[(a * xx + b) > 0]; ax[0].plot(seg, a * seg + b, "-", color=col, lw=0.8)
    for j, k, mk in ((0, "x", "o"), (1, "y", "s")):
        c = s["c"][:, j] * PIX * 1000; c = c - np.nanmean(c)
        ax[1].plot(x, c, mk, color=col, ms=4, mfc="none" if k == "y" else col,
                   label=f"{name}, sensor {k}: {r[f'slope_{k}_um_per_mm']:+.1f} µm/mm")
    ax[2].plot(r["cen_x_at_focus_px"], r["cen_y_at_focus_px"], "+", color=col, ms=16, mew=2, label=f"{name} ({r['cen_x_at_focus_px']:.0f}, {r['cen_y_at_focus_px']:.0f})")
    ax[2].plot(s["c"][:, 0], s["c"][:, 1], ".-", color=col, ms=3, lw=0.5)
ax[0].set_xlabel("stage position (mm; 0 = far from the relay)"); ax[0].set_ylabel("beam diameter, 50 % edge (mm)"); ax[0].set_ylim(0, None)
ax[0].set_title("(a) beam diameter through focus; lines = fits away from focus", fontsize=10); ax[0].legend(fontsize=8); ax[0].grid(alpha=.3)
ax[1].set_xlabel("stage position (mm)"); ax[1].set_ylabel("centroid minus its mean (µm)"); ax[1].legend(fontsize=7); ax[1].grid(alpha=.3)
ax[1].set_title("(b) spot centroid on the sensor vs stage position (filled: x, open: y)", fontsize=10)
ax[2].set_xlabel("sensor x (px, 4.65 µm)"); ax[2].set_ylabel("sensor y (px)"); ax[2].invert_yaxis(); ax[2].set_aspect("equal", "datalim")
ax[2].set_title("(c) centroid path along the scan; cross = at the focus", fontsize=10); ax[2].legend(fontsize=8); ax[2].grid(alpha=.3)
fig.suptitle("GC1350 on the stage: focus, spot position and beam direction, with the field lens (17 Nov) and without (11 Nov)", fontsize=11)
fig.tight_layout(rect=(0, 0, 1, 0.94)); fig.savefig(OUT / "gc_state.png", dpi=105)
