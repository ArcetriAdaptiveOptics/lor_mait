"""Robust re-analysis of the GC1350 beam images (gc1350_<label>_<time>.npy): heavier smoothing (9 px, against the
fringes), edge per radial profile as in gc1350_pupil.py, then a circle fitted to the edge points with outlier
rejection (3 MAD); diameter = 2 x median radius, error = 2 x 1.4826 MAD / sqrt(n). Position from the label
(posNmm_away = N mm away from the focus; the 1 mm step pos0 -> pos1mm_away was mostly sideways, see the log).
Usage: python gc1350_series.py [SERIES] (SERIES = label prefix, e.g. s2; default: first series, labels pos*).
Writes gc1350_series[_SERIES].json / .png."""
import glob
import json
import re
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
from scipy import ndimage

D = Path(__file__).resolve().parent
import sys
PIX = 4.65e-3
SER = sys.argv[1] if len(sys.argv) > 1 else ""
PAT = f"gc1350_{SER}pos*_*.npy" if SER else "gc1350_pos*_*.npy"
TAG = f"_{SER}" if SER else ""


def edge_points(img, smooth=9):
    sm = ndimage.uniform_filter(img, size=smooth)
    sm = sm - np.median(sm[: sm.shape[0] // 8, : sm.shape[1] // 8])
    m = ndimage.binary_fill_holes(sm > 0.2 * np.percentile(sm, 99.9))
    lab, n = ndimage.label(m); m = lab == (1 + np.argmax(ndimage.sum(m, lab, range(1, n + 1))))
    yy, xx = np.nonzero(m); cy, cx = yy.mean(), xx.mean(); r_out = np.sqrt(m.sum() / np.pi)
    ang = np.linspace(0, 2 * np.pi, 360, endpoint=False); rr = np.arange(0.5 * r_out, 1.3 * r_out, 0.25)
    pts = []
    for a in ang:
        xs, ys = cx + rr * np.cos(a), cy + rr * np.sin(a)
        if xs.min() < 1 or ys.min() < 1 or xs.max() > img.shape[1] - 2 or ys.max() > img.shape[0] - 2:
            continue
        prof = ndimage.map_coordinates(sm, [ys, xs], order=1)
        half = 0.5 * (np.median(prof[(rr > 0.88 * r_out) & (rr < 0.94 * r_out)]) + np.median(prof[(rr > 1.15 * r_out) & (rr < 1.3 * r_out)]))
        k = np.where((prof[:-1] >= half) & (prof[1:] < half) & (rr[:-1] > 0.9 * r_out))[0]
        if k.size:
            i = k[0]; f = (prof[i] - half) / (prof[i] - prof[i + 1]); r = rr[i] + f * (rr[i + 1] - rr[i])
            pts.append((cx + r * np.cos(a), cy + r * np.sin(a)))
    return np.array(pts)


def robust_circle(p):
    keep = np.ones(len(p), bool)
    for _ in range(5):
        q = p[keep]; A = np.column_stack([2 * q[:, 0], 2 * q[:, 1], np.ones(len(q))])
        xc, yc, c = np.linalg.lstsq(A, (q ** 2).sum(1), rcond=None)[0]
        r = np.hypot(p[:, 0] - xc, p[:, 1] - yc); med = np.median(r[keep]); mad = np.median(np.abs(r[keep] - med))
        keep = np.abs(r - med) < 3 * 1.4826 * mad
    return xc, yc, np.median(r[keep]), 1.4826 * np.median(np.abs(r[keep] - np.median(r[keep]))), keep.sum()


rows = []
for f in sorted(glob.glob(str(D / PAT))):
    lab = re.match(r"gc1350_(?:%s)?(.+)_(\d{6})\.npy" % SER, Path(f).name)
    z = 0.0 if lab.group(1) == "pos0" else float(re.match(r"pos(\d+(?:p\d+)?)mm", lab.group(1)).group(1).replace("p", "."))
    z = -z if "toward" in lab.group(1) else z                      # z = shift away from the focus
    p = edge_points(np.load(f).astype(float)); xc, yc, r, sr, n = robust_circle(p)
    rows.append({"file": Path(f).name, "label": lab.group(1), "z_away_mm": z, "d_mm": 2 * r * PIX,
                 "d_err_mm": 2 * sr / np.sqrt(n) * PIX, "edge_scatter_px": sr, "n_edge": int(n), "centre_px": [xc, yc]})
for r in rows:
    print(f"{r['label']:14s} z {r['z_away_mm']:4.1f}  D {r['d_mm']:.4f} +- {r['d_err_mm']:.4f} mm  scatter {r['edge_scatter_px']:.1f} px  n {r['n_edge']}  centre ({r['centre_px'][0]:.0f}, {r['centre_px'][1]:.0f})")
ax_rows = [r for r in rows if SER or r["label"] != "pos1mm_away"]   # first series: pos1mm_away was a sideways move
z = np.array([r["z_away_mm"] for r in ax_rows]); d = np.array([r["d_mm"] for r in ax_rows]); e = np.array([r["d_err_mm"] for r in ax_rows])
res = {"rows": rows}
if len(z) >= 2:
    w = 1 / e ** 2; A = np.column_stack([z, np.ones_like(z)]); cov = np.linalg.inv(A.T @ (A * w[:, None])); sl, b = cov @ A.T @ (w * d)
    res.update({"slope_mm_per_mm": float(sl), "slope_err": float(np.sqrt(cov[0, 0])), "F": float(1 / sl), "F_err": float(np.sqrt(cov[0, 0]) / sl ** 2),
                "focus_distance_from_pos0_mm": float(b / sl)})
    print(f"slope {sl:.4f} +- {np.sqrt(cov[0, 0]):.4f} mm/mm  ->  F/{1 / sl:.2f} +- {np.sqrt(cov[0, 0]) / sl ** 2:.2f};  pos0 at {b / sl:.1f} mm from the focus")
(D / f"gc1350_series{TAG}.json").write_text(json.dumps(res, indent=1, default=float))
fig, ax = plt.subplots(figsize=(6, 3.6))
ax.errorbar(z, d, e, fmt="o", color="#2a78d6", capsize=3, label="beam diameter (robust circle)")
if "F" in res:
    zz = np.linspace(z.min() - 0.5, z.max() + 0.5, 10); ax.plot(zz, res["slope_mm_per_mm"] * zz + b, color="#eb6834", label=f"fit: F/{res['F']:.2f} +- {res['F_err']:.2f}")
ax.set_xlabel("camera shift away from the focus [mm]"); ax.set_ylabel("beam diameter [mm]"); ax.legend(frameon=False, fontsize=8)
ax.grid(color="#e4e3dc", lw=0.6)
for s_ in ("top", "right"): ax.spines[s_].set_visible(False)
fig.tight_layout(); fig.savefig(D / f"gc1350_series{TAG}.png", dpi=120)
