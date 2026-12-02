# -*- coding: utf-8 -*-
"""Figures for logs/20261021_session.md.

usage (from relay_align/): python data/20261021/report_figures/make_figures.py
"""

import json
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

LOGS = Path(__file__).resolve().parents[2]
OUT = Path(__file__).resolve().parent
BLUE, ORANGE, INK, MUTED, GRID = "#2a78d6", "#eb6834", "#1f1f1e", "#6b6a63", "#e4e3dc"

plt.rcParams.update({"font.size": 10, "axes.edgecolor": MUTED, "axes.labelcolor": INK,
                     "xtick.color": MUTED, "ytick.color": MUTED, "axes.grid": True,
                     "grid.color": GRID, "grid.linewidth": 0.8, "axes.spines.top": False,
                     "axes.spines.right": False, "lines.linewidth": 2})

# ------------------------------------------------ 2. same flat, 11:57 vs 12:58
def shs(name):
    return json.loads((LOGS / "20261021" / name / "snapshot.json").read_text())["shs"]

a, b = shs("20261021_115702_snapshot"), shs("20261021_125854_snapshot")
keys = ["Z4", "Z5", "Z6", "Z7", "Z8", "Z11"]
va = [a["zernike_nm"][k] for k in keys] + [a["wavefront_corrected"]["RMS"] * 1000]
vb = [b["zernike_nm"][k] for k in keys] + [b["wavefront_corrected"]["RMS"] * 1000]
ea = [a["zernike_std_nm"][k] for k in keys] + [0]
eb = [b["zernike_std_nm"][k] for k in keys] + [0]
lab = keys + ["field 43\nRMS"]
x = np.arange(len(lab)); w = 0.38
fig, ax = plt.subplots(figsize=(7, 4.2))
ax.bar(x - w / 2 - 0.01, va, w, yerr=ea, color=BLUE, label="11:57 (before the user's checks)",
       error_kw={"ecolor": MUTED, "lw": 1})
ax.bar(x + w / 2 + 0.01, vb, w, yerr=eb, color=ORANGE, label="12:58 (after)", error_kw={"ecolor": MUTED, "lw": 1})
ax.axhline(0, color=MUTED, lw=1)
ax.set_xticks(x, lab); ax.set_ylabel("[nm] (Noll RMS)")
ax.set_title("Same KL flat held: SHS before / after the measurements on the bench\n"
             "(Z2/Z3 not shown: -11.6/-8.8 um -> -13.7/-9.1 um)", loc="left", color=INK, fontsize=10)
ax.legend(frameon=False)
fig.tight_layout(); fig.savefig(OUT / "shs_before_after_checks.png", dpi=120); plt.close(fig)

# ------------------------------------------------ 3. Z4 vs room temperature, the two stability runs
fig, axs = plt.subplots(1, 2, figsize=(9, 3.8), sharey=True)
for ax, run, col, title in ((axs[0], "20261019_173552_flat_stability", BLUE, "night 19-20 Oct"),
                            (axs[1], "20261020_101737_flat_stability", ORANGE, "day 20 Oct")):
    S = [json.loads(l) for l in (LOGS / run / "samples.jsonl").read_text().splitlines()]
    S = [s for s in S if s.get("field43_rms_nm")]
    T = np.array([np.mean([p["temp_c"] for p in s["thor"] if p["temp_c"] is not None]) for s in S])
    z4 = np.array([s["zernike_nm"]["Z4"] for s in S])
    k, q = np.polyfit(T, z4, 1); r = np.corrcoef(T, z4)[0, 1]
    ax.plot(T, z4, "o", ms=3, color=col, alpha=0.5, mew=0)
    tt = np.linspace(T.min(), T.max(), 10); ax.plot(tt, k * tt + q, color=INK, lw=1.5)
    ax.set_title(f"{title}: {k:+.0f} nm/K, r = {r:+.2f}", loc="left", color=INK, fontsize=10)
    ax.set_xlabel("mean Thor temperature [°C]")
axs[0].set_ylabel("Z4 [nm]")
fig.tight_layout(); fig.savefig(OUT / "z4_vs_temperature.png", dpi=120); plt.close(fig)
print("figures in", OUT)

# ------------------------------------------------ 4.-6. OpticStudio, ray aiming Real (zemax/design_scan.json, design_aperture.json)
# Model: v0 geometry with the optics as on the bench (DM 225.38 mm from both OAPs), LO path, 632.8 nm, no field lens,
# aperture = fiber cone (object-space NA) -> circular collimated beam; image at best focus (Quick Focus).
GREEN = "#1baf7a"
S = json.loads((OUT.parent / "zemax" / "design_scan.json").read_text())["rows"]
A = json.loads((OUT.parent / "zemax" / "design_aperture.json").read_text())["cases"]
des, lim = A["E967_F17.7"], A["limit_mask22.5_F17.7"]
d = np.array([r["d"] for r in S]); ext = np.array([r["extraction"] for r in S])

TM = json.loads((OUT.parent / "zemax" / "today_mask.json").read_text())
tm = sorted([r for r in TM["rows"] if "f_sag" in r and r["d"] % 5 == 0], key=lambda r: r["d"])
fig, ax = plt.subplots(figsize=(7, 4.2))
ax.plot([r["d"] for r in tm], [(r["f_sag"] + r["f_tan"]) / 2 for r in tm], color=BLUE,
        label="model, today's DM mask 20.0 x 19.3 mm")
ax.errorbar([660], [14.33], yerr=[[0.18], [0.18]], fmt="o", ms=8, color=ORANGE, mec="white", mew=2, capsize=4,
            label="bench: SHS pupil 3.45-3.53 mm (F/14.15-14.5), d 660 mm (tape)")
ax.axhline(17.7, color=MUTED, lw=1, ls="--"); ax.text(632, 17.85, "F/17.7 (MORFEO)", color=MUTED, fontsize=9)
r660 = tm[-1]
ax.annotate(f"model F/{(r660['f_sag'] + r660['f_tan']) / 2:.2f}", (660, (r660['f_sag'] + r660['f_tan']) / 2), xytext=(-95, -4),
            textcoords="offset points", fontsize=9, color=INK)
ax.set_xlabel("intermediate focus (holed mirror) -> sphere, d [mm]"); ax.set_ylabel("working F/#")
ax.set_title("Output F/# vs sphere position, today's DM mask, no field lens (OpticStudio, ray aiming Real)", loc="left", color=INK, fontsize=10)
ax.legend(frameon=False, loc="upper right", fontsize=9)
fig.tight_layout(); fig.savefig(OUT / "zemax_fnumber_vs_sphere.png", dpi=120); plt.close(fig)

fig, ax = plt.subplots(figsize=(7, 4.2))
maj = np.array([r["mask_major_F17.7"] for r in S])
ax.plot(ext, maj, color=BLUE, label="DM mask major axis needed for F/17.7")
ax.axhline(22.5, color=MUTED, lw=1, ls="--"); ax.text(600, 22.65, "mask limit 22.5 mm (pupil stop on the DM)", color=MUTED, fontsize=9)
ax.axvline(967, color=MUTED, lw=1, ls=":"); ax.text(972, 23.6, "extraction >= 967 mm\n(mechanics)", color=MUTED, fontsize=9)
ax.axvspan(967, lim["extraction"], color=GREEN, alpha=0.12, lw=0)
ax.plot([des["extraction"]], [des["dm_foot_y"]], "o", ms=8, color=GREEN, mec="white", mew=2,
        label=f"design: extraction {des['extraction']:.0f} mm, mask {des['dm_foot_y']:.2f} x {des['dm_foot_x']:.2f} mm")
ax.plot([lim["extraction"]], [22.5], "o", ms=8, color=ORANGE, mec="white", mew=2,
        label=f"limit: extraction {lim['extraction']:.0f} mm with the 22.5 mm mask")
ax.set_xlabel("extraction, fold-mirror centre -> focus [mm]"); ax.set_ylabel("DM mask major axis [mm]")
ax.set_title("F/17.7 design window WITHOUT field lens: only the sphere and the DM mask change", loc="left", color=INK, fontsize=10)
ax.legend(frameon=False, loc="lower right", fontsize=9)
fig.tight_layout(); fig.savefig(OUT / "zemax_design_window.png", dpi=120); plt.close(fig)

fig, ax = plt.subplots(figsize=(7, 4.2))
for key, c, lab in (("xp_dm225", BLUE, "DM -> OAP2 225.38 mm (today)"), ("xp_dm243", ORANGE, "DM -> OAP2 243.4 mm (no-field-lens variant)")):
    xp = np.array([r[key] for r in S]); xp = np.where(np.abs(xp) > 45, np.nan, xp)
    ax.plot(d, xp, color=c, label=lab)
ax.plot([des["d"]], [des["expp_m"]], "o", ms=8, color=GREEN, mec="white", mew=2, label=f"step 1, DM unchanged: {des['expp_m']:.1f} m")
x14 = A["E967_F17.7_XPm14"]
ax.plot([x14["d"]], [-14], "o", ms=8, color=ORANGE, mec="white", mew=2, label="no-field-lens variant: -14 m")
ax.axhline(-14, color=MUTED, lw=1, ls="--"); ax.axhline(0, color=MUTED, lw=0.8)
ax.axvline(des["d"], color=MUTED, lw=1, ls=":")
ax.set_ylim(-45, 45)
ax.set_xlabel("intermediate focus -> sphere, d [mm]")
ax.set_ylabel("exit pupil from the focus [m]\n(< 0: before the focus)")
ax.set_title("Exit pupil vs sphere position, NO field lens (OpticStudio EXPP, ray aiming Real; |XP| > 45 m not drawn)", loc="left", color=INK, fontsize=9)
ax.legend(frameon=False, fontsize=9, loc="lower left")
fig.tight_layout(); fig.savefig(OUT / "zemax_exit_pupil_vs_sphere.png", dpi=120); plt.close(fig)
print("zemax figures done")
