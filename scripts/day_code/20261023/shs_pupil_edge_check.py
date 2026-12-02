"""Does counting partly lit edge lenslets bias the SHS pupil diameter? Check on the raw SHS frame of 22 Oct
(SHSWorks field 33, data/20261022/shs_raw/shs_raw_field33.npy, step-0 bench, flat mirror, sphere at 660 mm).

Three estimators of the outer beam edge:
1. as in 5c of the 22 Oct log: image smoothed over one lenslet, threshold 0.2 x p99.5, area-equivalent diameter;
2. same, threshold swept from 0.1 to 0.6 x p99.5;
3. sub-lenslet edge: along 180 radial profiles of the one-lenslet-smoothed image, the radius where the profile
   falls to half of its local level just inside the edge (50 % of the step = where a lenslet is half lit),
   then the area of that outline -> area-equivalent diameter, and an ellipse fit for the two axes.
For a sharp edge smoothed by a one-lenslet box the 50 % point sits on the true edge, so 3 is free of the
counting bias. Writes shs_pupil_edge_check.json / .png.
"""
import json
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
from scipy import ndimage

D = Path(__file__).resolve().parent
img = np.load(D.parent / "20261022" / "shs_raw" / "shs_raw_field33.npy").astype(float)
pitch = img.shape[1] / 137                                       # px per lenslet (as in shs_raw_frame.py)
sm = ndimage.uniform_filter(img, size=int(round(pitch)))
p995 = np.percentile(sm, 99.5)


def area_diam(thr):
    m = ndimage.binary_fill_holes(sm > thr * p995)
    lab, n = ndimage.label(m); m = lab == (1 + np.argmax(ndimage.sum(m, lab, range(1, n + 1))))
    return 2 * np.sqrt(m.sum() / np.pi) / pitch, m


d02, mask = area_diam(0.2)
sweep = {f"{t:.2f}": area_diam(t)[0] for t in np.arange(0.1, 0.61, 0.05)}
yy, xx = np.nonzero(mask); cy, cx = yy.mean(), xx.mean()
r_out = 0.5 * d02 * pitch

# radial profiles
ang = np.linspace(0, 2 * np.pi, 180, endpoint=False)
rr = np.arange(0.5 * r_out, 1.25 * r_out, 0.25)
edge, plateau, half = [], [], []
for a in ang:
    xs, ys = cx + rr * np.cos(a), cy + rr * np.sin(a)
    prof = ndimage.map_coordinates(sm, [ys, xs], order=1)
    inner = (rr > r_out - 3.0 * pitch) & (rr < r_out - 1.5 * pitch)
    lev = np.median(prof[inner])
    k = np.where((prof[:-1] >= 0.5 * lev) & (prof[1:] < 0.5 * lev) & (rr[:-1] > r_out - 1.5 * pitch))[0]
    if k.size == 0:
        edge.append(np.nan); plateau.append(lev); continue
    i = k[0]; f = (prof[i] - 0.5 * lev) / (prof[i] - prof[i + 1])
    edge.append(rr[i] + f * (rr[i + 1] - rr[i])); plateau.append(lev)
edge = np.array(edge); ok = np.isfinite(edge)
ex, ey = cx + edge[ok] * np.cos(ang[ok]), cy + edge[ok] * np.sin(ang[ok])
area = 0.5 * abs(np.dot(ex, np.roll(ey, 1)) - np.dot(ey, np.roll(ex, 1)))
d50 = 2 * np.sqrt(area / np.pi) / pitch
# ellipse fit (algebraic) for the two axes
A = np.column_stack([ex ** 2, ex * ey, ey ** 2, ex, ey]); c = np.linalg.lstsq(A, np.ones_like(ex), rcond=None)[0]
M = np.array([[c[0], c[1] / 2], [c[1] / 2, c[2]]]); x0 = np.linalg.solve(2 * M, -c[3:5])
k0 = 1 + x0 @ M @ x0; ev, evec = np.linalg.eigh(M / k0); axes = 2 / np.sqrt(ev) / pitch      # full axes, lenslets
major_deg = float(np.degrees(np.arctan2(evec[1, 0], evec[0, 0])) % 180)  # smallest eigenvalue = major axis, angle from image x
edge_lev = np.array(plateau) / p995

res = {"pitch_px": pitch, "d_area_thr0.2_lenslets": d02, "threshold_sweep_lenslets": sweep,
       "d_edge50_lenslets": d50, "ellipse_axes_edge50_lenslets": sorted(axes.tolist(), reverse=True), "major_axis_deg_from_x": major_deg,
       "edge_level_vs_p995_median": float(np.median(edge_lev)), "edge_points": int(ok.sum()),
       "edge_radius_rms_scatter_lenslets": float(np.nanstd(edge[ok] - np.sqrt(area / np.pi)) / pitch),
       "F_from_d_edge50 (f=50 mm)": 50 / (d50 * 0.075), "F_from_d_area_thr0.2": 50 / (d02 * 0.075)}
(D / "shs_pupil_edge_check.json").write_text(json.dumps(res, indent=1))
for k, v in res.items():
    print(k, {a: round(b, 2) for a, b in v.items()} if isinstance(v, dict) else (np.round(v, 3) if not isinstance(v, int) else v))

fig, ax = plt.subplots(1, 2, figsize=(11, 4.4))
ts = [float(t) for t in sweep]; ax[0].plot(ts, list(sweep.values()), "o-", color="#2a78d6", label="area above threshold")
ax[0].axhline(d50, color="#eb6834", lw=2, label=f"50 % edge (sub-lenslet): {d50:.2f}")
ax[0].set_xlabel("threshold [x p99.5 of the smoothed frame]"); ax[0].set_ylabel("pupil diameter [lenslets]")
ax[0].axvline(float(np.median(edge_lev)) / 2, color="#6b6a63", ls=":", lw=1)
ax[0].text(float(np.median(edge_lev)) / 2, ax[0].get_ylim()[0], " half of the edge level", fontsize=7.5, color="#6b6a63", va="bottom")
ax[0].legend(frameon=False, fontsize=8); ax[0].set_title("diameter vs counting threshold", loc="left", fontsize=9)
z = 2.2 * r_out
ax[1].imshow(np.sqrt(np.clip(img, 0, None)), cmap="gray"); ax[1].plot(ex, ey, "-", color="#eb6834", lw=1)
ax[1].set_xlim(cx - z / 2, cx + z / 2); ax[1].set_ylim(cy + z / 2, cy - z / 2); ax[1].set_xticks([]); ax[1].set_yticks([])
ax[1].set_title("raw SHS frame, 50 % edge outline", loc="left", fontsize=9)
for a_ in ax[:1]:
    a_.grid(color="#e4e3dc", lw=0.6)
    for s_ in ("top", "right"): a_.spines[s_].set_visible(False)
fig.tight_layout(); fig.savefig(D / "shs_pupil_edge_check.png", dpi=120)
