# -*- coding: utf-8 -*-
"""Dummy LOR, 4 Dec 2026: figures for the day log (sections 7-11) and the morning-routine page.

Outputs next to this script:
  dummy_overview.png    the bench chain (who drives what) and the four steps of the morning routine, with today's result
  centred_frame.png     REF WFS frame of the centred setup (routine run 20261204_155324): spots, lattice, pupil centre
  psm_first_motion.png  first PSM motion (15:37): light centroid vs voltage, axes A and B
  fco_first_sweep.png   first FCO moves (15:33): position error of the C-863 / L-505
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

import numpy as np
from astropy.io import fits

OUT = Path(__file__).resolve().parent
ROOT = OUT.parents[2]
DAY = OUT.parent
sys.path.insert(0, str(ROOT))
import matplotlib  # noqa: E402
matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
from matplotlib.patches import FancyBboxPatch, Circle  # noqa: E402
from lor_mait.dummy_wfs.shs import analyse  # noqa: E402

OK, WARN, GREY, BLUE = "#2e8b57", "#d98c00", "#9a9a9a", "#2a6fb0"


def box(ax, x, y, w, h, text, fc="#eef3fa", ec=BLUE, fs=8.5, weight="normal"):
    ax.add_patch(FancyBboxPatch((x, y), w, h, boxstyle="round,pad=0.02,rounding_size=0.08", fc=fc, ec=ec, lw=1.3))
    ax.text(x + w / 2, y + h / 2, text, ha="center", va="center", fontsize=fs, weight=weight, wrap=True)


def arrow(ax, x0, y0, x1, y1, text="", c="0.3"):
    ax.annotate("", (x1, y1), (x0, y0), arrowprops=dict(arrowstyle="->", color=c, lw=1.3))
    if text:
        ax.text((x0 + x1) / 2, (y0 + y1) / 2 + 0.12, text, ha="center", va="bottom", fontsize=7, color="0.25")


def overview():
    fig, ax = plt.subplots(figsize=(13, 7.2))
    ax.set_xlim(0, 13); ax.set_ylim(0, 7.2); ax.axis("off")
    ax.text(0.1, 6.95, "Dummy LOR (REF WFS / LO WFS mock-up), 4 Dec 2026: who drives what, and the morning routine",
            fontsize=12, weight="bold", va="top")
    # chain
    ax.text(0.1, 6.35, "Control chain (lab PC, env lor_mait)", fontsize=10, weight="bold", color=BLUE)
    box(ax, 0.2, 5.3, 2.2, 0.75, "Lab PC\nPython lor_mait")
    box(ax, 3.2, 5.55, 2.4, 0.6, "Tektronix AFG1062\n(USB, VISA) 0-10 V DC")
    box(ax, 6.3, 5.55, 2.3, 0.6, "2 x PI E-504.00F\ngain 10, knob 0")
    box(ax, 9.3, 5.55, 3.4, 0.6, "S-330 = PSM\n(pupil steering mirror, axes A, B)")
    box(ax, 3.2, 4.75, 2.4, 0.6, "PI C-863 Mercury\n(USB, PI GCS)")
    box(ax, 9.3, 4.75, 3.4, 0.6, "L-505 = FCO (focus compensator)\ntravel 0-26 mm, reference 13 mm")
    box(ax, 3.2, 3.95, 2.4, 0.6, "Ethernet 3, jumbo 9000\n192.168.35.x")
    box(ax, 9.3, 3.95, 3.4, 0.6, "Alvium G1-2040m = REF WFS camera\nafter the lenslet array (0.384 mm)")
    for y in (5.85, 5.05, 4.25):
        arrow(ax, 2.4, 5.67, 3.2, y)
    arrow(ax, 5.6, 5.85, 6.3, 5.85, "CH1 = A, CH2 = B")
    arrow(ax, 8.6, 5.85, 9.3, 5.85, "0-100 V")
    arrow(ax, 5.6, 5.05, 9.3, 5.05, "axis 1, mm")
    arrow(ax, 5.6, 4.25, 9.3, 4.25, "Vimba, Mono12")
    # routine
    ax.text(0.1, 3.35, "Morning routine (dummy_wfs/tools/morning_routine.bat): run 15:53, all steps OK",
            fontsize=10, weight="bold", color=BLUE)
    steps = [("1. FCO homing", "reference search (FRF)\nfound at 13.0 mm in 4.2 s", OK),
             ("2. PSM stretch", "3 end-to-end sweeps per axis\n0 <-> 10 V, 12 moves in 11.4 s\npiezo warm-up", OK),
             ("3. Board setup", "default setup 1554:\nFCO 0.0 mm (min |Z4|)\nPSM A 6.420 V, B 6.553 V\n"
              "Mono12, ROI 2496 x 2500, 82.5 us\nbrightest spot 0.75 of full scale", OK),
             ("4. Calibrations", "PSM: pupil vs voltage\n(2 x 2 matrix, 1552)\nFCO: Z4 vs position\n(-180 nm/mm, 1552)", OK)]
    for k, (t, d, c) in enumerate(steps):
        x = 0.2 + k * 3.2
        box(ax, x, 0.35, 2.9, 2.55, "", fc="white", ec=c)
        ax.text(x + 1.45, 2.6, t, ha="center", fontsize=10.5, weight="bold", color=c)
        ax.text(x + 1.45, 1.55, d, ha="center", va="center", fontsize=8.5)
        ax.add_patch(Circle((x + 2.65, 2.65), 0.12, color=c))
        if k < 3:
            arrow(ax, x + 2.9, 1.6, x + 3.2, 1.6)
    ax.text(0.2, 0.08, "Run folder data/20261204/20261204_155324_dummy_morning/ (run.log, routine.json, ref_wfs_frame.fits)."
            "  Green = OK. Devices of the other benches are never touched.", fontsize=7.5, color="0.35")
    fig.savefig(OUT / "dummy_overview.png", dpi=110, bbox_inches="tight"); plt.close(fig)


def centred():
    f = DAY / "20261204_155324_dummy_morning" / "ref_wfs_frame.fits"
    img = fits.getdata(f).astype(float)
    r = analyse(img, 4095, thr=0.03)
    sp, A, ij = r["spots"], r["A"], r["ij"]
    x0 = np.array(r["tt_px"])
    fig, ax = plt.subplots(1, 3, figsize=(16, 5.6), gridspec_kw={"width_ratios": [1.1, 1, 1]})
    ax[0].imshow(np.sqrt(np.clip(img, 0, None)), cmap="gray", origin="upper")
    ax[0].plot(sp[:, 0], sp[:, 1], "+", color="#ff5050", ms=5, mew=0.8)
    pc = np.array(r["pupil_px"])
    ax[0].plot(*pc, "o", mfc="none", mec="cyan", ms=14, mew=2)
    ax[0].set_title("4 Dec 2026 15:53, Dummy LOR REF WFS, HeNe\nsetup 1554: FCO 0 mm, PSM A 6.42 V B 6.55 V "
                    "(sqrt stretch)", fontsize=9)
    ax[0].set_xlabel("x (px, ROI [528, 784])"); ax[0].set_ylabel("y (px)")
    # zoom around the pupil centre with the lattice cells
    h = 1.6 * r["pitch_px"]
    ax[1].imshow(np.sqrt(np.clip(img, 0, None)), cmap="gray", origin="upper")
    base = np.round(np.linalg.solve(A, pc - x0))
    for i in np.arange(base[0] - 3, base[0] + 4):
        for j in np.arange(base[1] - 3, base[1] + 4):
            c0 = x0 + A @ np.array([i - 0.5, j - 0.5])
            cs = [c0, c0 + A[:, 0], c0 + A[:, 0] + A[:, 1], c0 + A[:, 1], c0]
            ax[1].plot([c[0] for c in cs], [c[1] for c in cs], "-", color="#ffd24d", lw=0.6)
    ax[1].plot(*pc, "o", mfc="none", mec="cyan", ms=16, mew=2, label="pupil centre (light-weighted)")
    ax[1].set_xlim(pc[0] - h, pc[0] + h); ax[1].set_ylim(pc[1] + h, pc[1] - h)
    ax[1].legend(loc="lower left", fontsize=8)
    fr = np.array(r["pupil_frac"])
    ax[1].set_title(f"zoom: lenslet cells (yellow) and pupil centre\nposition in the cell ({fr[0]:.2f}, {fr[1]:.2f}); "
                    "target (0.50, 0.50) = lenslet corner", fontsize=9)
    fl = sp[:, 2] / sp[:, 2].max()
    sc = ax[2].scatter(ij[:, 0], ij[:, 1], c=fl, s=95, marker="s", cmap="viridis")
    u = np.array(r["pupil_ij"])
    ax[2].plot(*u, "o", mfc="none", mec="red", ms=14, mew=2)
    ax[2].invert_yaxis(); ax[2].set_aspect("equal")
    ax[2].set_xlabel("lenslet index i"); ax[2].set_ylabel("lenslet index j")
    plt.colorbar(sc, ax=ax[2], label="spot flux / brightest")
    ax[2].set_title(f"flux per lenslet, {r['n_spots']} spots, pitch {r['pitch_px']:.2f} px\n"
                    f"(design 140.15 px: beam still converging, Z4 about -1.6 um)", fontsize=9)
    fig.tight_layout(); fig.savefig(OUT / "centred_frame.png", dpi=100); plt.close(fig)
    return r


def psm_first():
    fig, ax = plt.subplots(1, 2, figsize=(11, 4.2))
    for k, (run, axn) in enumerate((("20261204_153729_psm_move", "A"), ("20261204_153736_psm_move", "B"))):
        d = json.loads((DAY / run / "result.json").read_text(encoding="utf-8"))
        v = np.array([m["read_back"][axn] for m in d["moves"]])
        x = np.array([m["frame"]["x"] for m in d["moves"]]); y = np.array([m["frame"]["y"] for m in d["moves"]])
        ax[k].plot(v, x - x[2], "o-", label="x"); ax[k].plot(v, y - y[2], "s-", label="y")
        ax[k].set_xlabel(f"PSM {axn} (V at the AFG; other axis at 5 V)"); ax[k].set_ylabel("light centroid - value at 5 V (px)")
        ax[k].set_title(f"4 Dec 2026 15:37, Dummy LOR, HeNe, FCO 13 mm\nfirst PSM motion, axis {axn} (+-0.5 V, back to 5 V)",
                        fontsize=9)
        ax[k].grid(alpha=0.3); ax[k].legend()
    fig.tight_layout(); fig.savefig(OUT / "psm_first_motion.png", dpi=110); plt.close(fig)


def fco_first():
    pts = []
    for run in sorted(DAY.glob("20261204_1533*_fco_move")):
        d = json.loads((run / "result.json").read_text(encoding="utf-8"))
        pts += [(m["target"], m["error"] * 1e3) for m in d["moves"]]
    pts = np.array(pts)
    fig, ax = plt.subplots(figsize=(6.5, 3.8))
    ax.plot(pts[:, 0], pts[:, 1], "o")
    ax.axhline(0, color="0.5", lw=0.8)
    ax.set_xlabel("FCO target (mm)"); ax.set_ylabel("read back - target (um)")
    ax.set_title("4 Dec 2026 15:33, Dummy LOR FCO (L-505 on C-863)\nfirst moves: position error", fontsize=9)
    ax.grid(alpha=0.3); fig.tight_layout(); fig.savefig(OUT / "fco_first_sweep.png", dpi=110); plt.close(fig)
    return pts


if __name__ == "__main__":
    overview()
    r = centred()
    print({k: r[k] for k in ("pupil_frac", "pitch_px", "n_spots", "grid_rms_px", "max_over_fs")})
    psm_first()
    p = fco_first(); print("fco first moves", len(p), "max |error| um", np.abs(p[:, 1]).max())
