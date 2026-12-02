"""Figures for the 20-23 Oct summary (report for the supervisor). Run from relay_align/data/20261023/.

shs_maps_step1.png: SHS wavefront, piston/tip/tilt removed (SHSWorks field 43), same colour scale, for
  step 1 (LO, 13:58, before refocusing), step 1b (LO, 14:35, fiber refocused), step 1c (REF, 15:20).
faro_residuals.png: residual of each FARO-checked move vs its target and the in-plane rotation of the element;
  values from the session log 20261023_session.md (sections 3, 3c, 3d, 3i, 9b, 11c) and their JSON files.
"""
import json
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

D = Path(__file__).resolve().parents[1]
OUT = Path(__file__).resolve().parent
INK, MUTED, GRID, BLUE, ORANGE = "#1f1f1e", "#6b6a63", "#e4e3dc", "#2a78d6", "#eb6834"

# ------------------------------------------------------------------ SHS maps
runs = [("step 1 — LO, after the moves", "20261023_135811_step1"),
        ("step 1b — LO, fiber refocused", "20261023_143524_step1"),
        ("step 1c — REF, through the dichroic", "20261023_152022_step1")]
fig, axs = plt.subplots(1, 3, figsize=(11.5, 3.9), constrained_layout=True)
vmax = 1.5
for ax, (title, d) in zip(axs, runs):
    wf = np.load(D / d / "shs_field43.npy"); s = json.loads((D / d / "summary.json").read_text())["shs"]
    z = s["zernike_nm"]; rms = s["wavefront_corrected"]["RMS"] * 1000
    im = ax.imshow(wf, origin="lower", cmap="RdBu_r", vmin=-vmax, vmax=vmax, interpolation="nearest")
    ax.set_title(f"{title}\nRMS {rms:.0f} nm · Z4 {z['Z4']:+.0f} · Z6 {z['Z6']:+.0f} nm", fontsize=9, loc="left", color=INK)
    ax.set_xticks([]); ax.set_yticks([])
    for sp in ax.spines.values(): sp.set_visible(False)
cb = fig.colorbar(im, ax=axs, shrink=0.85, pad=0.01); cb.set_label("wavefront [µm]", color=MUTED); cb.outline.set_visible(False)
fig.suptitle("SHS wavefront without piston and tilt, same colour scale (±1.5 µm)", fontsize=10, x=0.01, ha="left", color=INK)
fig.savefig(OUT / "shs_maps_step1.png", dpi=130)

# ------------------------------------------------------------------ FARO residuals
# element, residual vs target [mm], in-plane rotation of the element [deg], note
rows = [("LO fiber", float(np.hypot(0.041, 0.017)), -0.38, "22 Oct"),
        ("dichroic", float(np.hypot(-0.098, 0.457)), -0.45, "0.46 mm along its normal"),
        ("OAP1", float(np.hypot(0.042, -0.029)), 0.001, ""),
        ("flat (DM position)", float(np.hypot(-0.15, 0.08)), 0.40, "2 correction steps"),
        ("REF fiber", float(np.hypot(-0.09, -0.16)), -0.06, "1 correction step"),
        ("sphere", 0.04, 0.05, "distance; axis vs original")]
fig, axs = plt.subplots(1, 2, figsize=(10.5, 3.6), constrained_layout=True, sharey=True)
y = np.arange(len(rows))[::-1]
for ax, k, col, lab, ref in ((axs[0], 1, BLUE, "residual vs target [mm]", 0.2), (axs[1], 2, ORANGE, "in-plane rotation [deg]", None)):
    v = [r[k] for r in rows]
    ax.barh(y, v, height=0.55, color=col)
    for yi, vi in zip(y, v):
        ax.text(vi + (0.008 if vi >= 0 else -0.008) * (1 if k == 1 else 3), yi, f"{vi:+.2f}" if k == 2 else f"{vi:.2f}",
                va="center", ha="left" if vi >= 0 else "right", fontsize=8, color=INK)
    if ref:
        ax.axvline(ref, color=MUTED, ls="--", lw=1); ax.text(ref, len(rows) - 0.35, " FARO probing repeatability ~0.2 mm", fontsize=7.5, color=MUTED, va="bottom")
    ax.axvline(0, color=MUTED, lw=0.8)
    ax.set_xlabel(lab, color=MUTED); ax.grid(axis="x", color=GRID, lw=0.6); ax.set_axisbelow(True)
    for sp in ("top", "right", "left"): ax.spines[sp].set_visible(False)
axs[0].set_yticks(y, [r[0] for r in rows]); axs[0].set_xlim(0, 0.55); axs[1].set_xlim(-0.62, 0.62)
fig.suptitle("FARO checks of the moves: final residual and rotation of each element", fontsize=10, x=0.01, ha="left", color=INK)
fig.savefig(OUT / "faro_residuals.png", dpi=130)
print("written", OUT)
