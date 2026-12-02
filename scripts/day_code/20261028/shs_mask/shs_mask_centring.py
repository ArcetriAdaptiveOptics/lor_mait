"""Centring of the hole shadow (45 deg holed mirror) in the pupil defined by the DM mask, from the SHS (read only:
no change of the SHSWorks settings or integration time).

Grabs: Zernikes (Noll RMS nm, Zemax sign, ShsWorksSensor), power-density map (field 40, one value per lenslet) and the
raw camera frame (field 33). On the lenslet map:
- pupil_stats (relay_align.lab.analysis): outer disc filled row by row, hole = largest dark blob near the centre,
  offset hole - pupil in % of the pupil diameter (the same numbers as shs.hole_dx_pct / hole_dy_pct in the GUI);
- outer edge: 50 % points on 180 radial profiles from the pupil centre (level inside = median 0.55-0.8 R), ellipse fit;
- hole: 50 % points on radial profiles from the hole centroid, circle fit.
Conversion to mm on the DM: pupil in beam space = sqrt(V x H_beam) of the new mask (20.2 mm, own calculation,
section 11 of the 28 Oct log); the SHS sees the pupil scaled, so % of pupil is the robust number.
Usage (from relay_align/): python data/20261028/shs_mask/shs_mask_centring.py [TAG]. Writes <TAG>_*.npy/.json/.png.
"""
import json
import sys
from datetime import datetime
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import yaml
from scipy import ndimage, optimize

OUT = Path(__file__).resolve().parent; ROOT = OUT.parents[2]; sys.path.insert(0, str(ROOT))
from relay_align.lab.analysis import pupil_stats  # noqa: E402
from relay_align.lab.devices import ShsWorksSensor  # noqa: E402
from relay_align.lab.vendor.read_write_big_bix import read_bix  # noqa: E402

TAG = sys.argv[1] if len(sys.argv) > 1 else datetime.now().strftime("shs_%H%M%S")
cfg = yaml.safe_load((ROOT / "lab" / "lab_config.yaml").read_text(encoding="utf-8"))["devices"]["shs"]
s = ShsWorksSensor(cfg); print(s.open())
try:
    z = s.zernikes_nm()
    imap = s.intensity_map()
    tmp = Path(cfg.get("temp_dir") or "C:/Users/Public/relay_align_tmp"); tmp.mkdir(parents=True, exist_ok=True)
    s._c.select_field(33); s._c.save_file(str(tmp / "raw33.bix"), "ORG")
    raw = np.ma.filled(read_bix(str(tmp / "raw33.bix"))[0].astype(float), 0)
finally:
    s.close()
np.save(OUT / f"{TAG}_intensity.npy", imap.astype(np.float32)); np.save(OUT / f"{TAG}_raw.npy", raw.astype(np.float32))
ps = pupil_stats(imap)
m = np.nan_to_num(imap); Y, X = np.indices(m.shape)


def edge_points(img, cx, cy, rmax, inside, outward=True, n=180):
    pts = []
    for a in np.linspace(0, 2 * np.pi, n, endpoint=False):
        r = np.arange(0, rmax, 0.1); xs, ys = cx + r * np.cos(a), cy + r * np.sin(a)
        ok = (xs >= 0) & (ys >= 0) & (xs <= img.shape[1] - 1) & (ys <= img.shape[0] - 1)
        p = ndimage.map_coordinates(img, [ys[ok], xs[ok]], order=1); r = r[ok]
        if not len(p):
            continue
        half = 0.5 * inside
        idx = np.nonzero(p < half)[0] if outward else np.nonzero(p > half)[0]
        if outward:
            idx = idx[r[idx] > 0.5 * rmax / 1.4]
        if len(idx):
            k = idx[0]
            if k > 0:
                f = (p[k - 1] - half) / (p[k - 1] - p[k] + 1e-12); rr = r[k - 1] + f * (r[k] - r[k - 1])
                pts.append((cx + rr * np.cos(a), cy + rr * np.sin(a)))
    return np.array(pts)


def ellipse_fit(p):
    x, y = p[:, 0], p[:, 1]
    A = np.column_stack([x * x, x * y, y * y, x, y]); c = np.linalg.lstsq(A, np.ones_like(x), rcond=None)[0]
    a, b, cc, d, e = c; M = np.array([[2 * a, b], [b, 2 * cc]]); x0, y0 = np.linalg.solve(M, [-d, -e])
    F = 1 - (a * x0 ** 2 + b * x0 * y0 + cc * y0 ** 2 + d * x0 + e * y0)
    ev, V = np.linalg.eigh(np.array([[a, b / 2], [b / 2, cc]]) / F)
    ax_ = 2 / np.sqrt(ev)                     # full axes
    return x0, y0, ax_, np.degrees(np.arctan2(V[1, 0], V[0, 0]))


lit = m > 0.3 * np.percentile(m[m > 0], 90)
pcx, pcy = X[lit].mean(), Y[lit].mean(); R = np.sqrt(lit.sum() / np.pi) * 1.05
rr = np.hypot(X - pcx, Y - pcy)
inside = np.median(m[(rr > 0.55 * R) & (rr < 0.8 * R)])
pe = edge_points(m, pcx, pcy, 1.4 * R, inside)
ex, ey, eax, eang = ellipse_fit(pe)
# hole: centroid from pupil_stats, then 50 % points outward from the hole centre
hcx = ex + ps.hole_dx_pct / 100 * ps.diameter_lenslets; hcy = ey + ps.hole_dy_pct / 100 * ps.diameter_lenslets
hp = edge_points(m, hcx, hcy, 0.35 * R, inside, outward=False)
if len(hp) > 10:
    res = optimize.least_squares(lambda q: np.hypot(hp[:, 0] - q[0], hp[:, 1] - q[1]) - q[2], [hcx, hcy, 2.0])
    hx, hy, hr = res.x
else:
    hx = hy = hr = np.nan
D = float(np.sqrt(eax[0] * eax[1]))
out = {"tag": TAG, "time": datetime.now().astimezone().isoformat(timespec="seconds"), "zernikes_nm": z,
       "pupil_stats": ps.__dict__,
       "edge_ellipse": {"centre_lenslet": [ex, ey], "axes_lenslets": eax.tolist(), "angle_deg": eang,
                        "axis_ratio": float(max(eax) / min(eax)), "diameter_mm_on_SHS": D * cfg["lenslet_pitch_mm"]},
       "hole_circle": {"centre_lenslet": [hx, hy], "diameter_lenslets": 2 * hr},
       "hole_minus_pupil_lenslets": [hx - ex, hy - ey],
       "hole_minus_pupil_pct": [100 * (hx - ex) / D, 100 * (hy - ey) / D],
       "hole_minus_pupil_mm_on_DM_beam": [20.2 * (hx - ex) / D, 20.2 * (hy - ey) / D]}
print(json.dumps(out, indent=1, default=float))
(OUT / f"{TAG}.json").write_text(json.dumps(out, indent=1, default=float))

fig, ax = plt.subplots(1, 2, figsize=(12, 5.6))
ax[0].imshow(m, cmap="gray", origin="upper")
t = np.linspace(0, 2 * np.pi, 200); ca, sa = np.cos(np.radians(eang)), np.sin(np.radians(eang))
u, v = eax[0] / 2 * np.cos(t), eax[1] / 2 * np.sin(t)
ax[0].plot(ex + u * ca - v * sa, ey + u * sa + v * ca, color="#eb6834", lw=1.2, label="pupil edge (50 %), ellipse")
ax[0].plot(pe[:, 0], pe[:, 1], ".", ms=2, color="#eb6834")
if np.isfinite(hr):
    ax[0].plot(hx + hr * np.cos(t), hy + hr * np.sin(t), color="#2a78d6", lw=1.2, label="hole edge (50 %), circle")
ax[0].plot(ex, ey, "+", ms=14, mew=2, color="#eb6834"); ax[0].plot(hx, hy, "x", ms=10, mew=2, color="#2a78d6")
ax[0].legend(fontsize=8, loc="lower right")
ax[0].set_title(f"SHS intensity per lenslet; hole - pupil = ({hx - ex:+.2f}, {hy - ey:+.2f}) lenslets "
                f"= ({out['hole_minus_pupil_pct'][0]:+.1f}, {out['hole_minus_pupil_pct'][1]:+.1f}) % pupil", fontsize=9)
ax[1].imshow(np.sqrt(np.clip(raw, 0, None)), cmap="gray"); ax[1].set_title("raw SHS frame (sqrt)", fontsize=9)
for a_ in ax:
    a_.set_xticks([]); a_.set_yticks([])
fig.tight_layout(); fig.savefig(OUT / f"{TAG}.png", dpi=105)
