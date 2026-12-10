"""10 Dec 2026, Dummy LOR REF WFS: pupil by thresholds on the subaperture flux, the user's convention (12:56: "a low
and a high threshold; low = 3 x the value at the frame edges"). Frame: frame_end.fits of 20261210_124754_pupil_viewer
(Mono8, 74.7 us, whole sensor, PSM 5 V 5 V, after the mechanical centring). Steps: lattice of the spots
(lor_mait.dummy_wfs.shs.analyse); every lattice cell (square of one pitch around the spot position, extended over the
whole frame) gets its mean pixel value; edge level = mean pixel value of 50-px strips along the four frame edges;
low threshold = 3 x edge level; pupil = cells above it; centre = unweighted centroid of the pupil cells. The high
threshold is not applied yet (its meaning to be confirmed by the user). Writes pupil_threshold.json and .png here."""
import json, sys
from pathlib import Path
import numpy as np
from astropy.io import fits
OUT = Path(__file__).resolve().parent; ROOT = OUT.parents[2]; sys.path.insert(0, str(ROOT))
from lor_mait.dummy_wfs.shs import analyse
img = fits.getdata(ROOT / "data/20261210/20261210_124754_pupil_viewer/frame_end.fits").astype(float)
img[2711, 811] = np.median(img)                                  # hot pixel (dummy_wfs/CLAUDE.md)
r = analyse(img, 255.0)
sp, ij, A = r["spots"], r["ij"], r["A"]
x0 = (sp[:, :2] - ij @ A.T).mean(0)                              # lattice origin from the spots
w = 50
edge = np.concatenate([img[:w].ravel(), img[-w:].ravel(), img[:, :w].ravel(), img[:, -w:].ravel()])
b_mean, b_std = float(edge.mean()), float(edge.std())
P = r["pitch_px"]; h = int(P // 2)
cells = []
for i in range(-20, 21):
    for j in range(-20, 21):
        c = x0 + A @ np.array([i, j])
        x, y = int(round(c[0])), int(round(c[1]))
        if h <= x < img.shape[1] - h and h <= y < img.shape[0] - h:
            cells.append((i, j, c[0], c[1], float(img[y - h:y + h, x - h:x + h].mean())))
cells = np.array(cells)
low = 3 * b_mean
res = {"edge_mean_DN": b_mean, "edge_std_DN": b_std, "low_threshold_DN": low, "n_cells": int(len(cells))}
for name, thr in (("low_3x_edge", low), ("spotfinder_like_8pct", 0.08 * cells[:, 4].max())):
    m = cells[:, 4] > thr
    c = cells[m, 2:4].mean(0)
    res[name] = {"threshold_DN": float(thr), "n_cells": int(m.sum()), "centre_px": c.tolist(),
                 "centre_minus_sensor_lenslet": ((c - 2256) / P).tolist(),
                 "equiv_radius_lenslet": float(np.sqrt(m.sum() / np.pi))}
fc = r["pupil_px"]
res["flux_weighted_centre_px"] = fc
res["flux_weighted_minus_sensor_lenslet"] = ((np.array(fc) - 2256) / P).tolist()
print(json.dumps(res, indent=1))
json.dump(res, open(OUT / "pupil_threshold.json", "w"), indent=1)
import matplotlib; matplotlib.use("Agg"); import matplotlib.pyplot as plt
fig, ax = plt.subplots(1, 2, figsize=(13, 6))
v = np.log10(np.clip(cells[:, 4], 1e-3, None))
sc = ax[0].scatter(cells[:, 2], cells[:, 3], c=v, s=30, marker="s", cmap="magma"); plt.colorbar(sc, ax=ax[0], label="log10 mean DN in the cell")
m = cells[:, 4] > low
ax[0].plot(cells[m, 2], cells[m, 3], "s", mfc="none", mec="tab:green", ms=7, label=f"pupil: cell > 3 x edge ({low:.2f} DN), {m.sum()} cells")
ax[0].plot(*res["low_3x_edge"]["centre_px"], "g+", ms=16, mew=2, label="its centre")
ax[0].plot(*fc, "o", color="tab:red", ms=8, label="flux-weighted centre (viewer)")
ax[0].plot(2256, 2256, "kx", ms=12, label="sensor centre")
ax[0].invert_yaxis(); ax[0].set_aspect("equal"); ax[0].legend(fontsize=8, loc="lower left")
ax[0].set_xlabel("camera x (px)"); ax[0].set_ylabel("camera y (px)"); ax[0].set_title("lattice cells over the whole frame", fontsize=10)
ax[1].hist(cells[:, 4], bins=np.logspace(-2, 2.5, 60)); ax[1].set_xscale("log"); ax[1].axvline(low, color="tab:green", label="low = 3 x edge")
ax[1].axvline(b_mean, color="0.5", ls="--", label=f"edge level {b_mean:.3f} DN"); ax[1].legend(fontsize=8)
ax[1].set_xlabel("mean DN in the cell"); ax[1].set_ylabel("cells"); ax[1].set_title("cell levels", fontsize=10)
fig.suptitle("Dummy LOR, 10 Dec 2026 12:50, HeNe, PSM 5 V 5 V, Mono8 74.7 us: REF WFS pupil by thresholds", fontsize=11)
fig.tight_layout(); fig.savefig(OUT / "pupil_threshold.png", dpi=100)
