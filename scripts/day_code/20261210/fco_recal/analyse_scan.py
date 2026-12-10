"""Copied on 10 Dec 2026 from data/20261209/ for the recalibration after the FCO axis alignment (log 20261210 section 6).
FCO scan of 9 Dec 2026 15:53 (Dummy LOR, REF WFS, after the source and the FCO mount were moved): spot pitch vs
FCO, zero of Z4, lenslet pitch at the shear-plate collimation position, effect of the saturated spots.
Day script; reads 155320_fco/ (FITS cubes, scan.json) next to itself; writes analyse_scan.json and analyse_scan.png.

Method (own):
1. Each frame (mean of 3) is analysed twice with lor_mait.dummy_wfs.shs.analyse: (a) all spots; (b) only spots whose
   brightest pixel is below 0.95 of full scale (saturated spots out of the lattice fit). Spot pitch P (px).
2. P(x) fitted with a straight line and with a parabola (curvature from the lenslet position e behind the collimator
   back focal point, §3.3 of log 20261209); residuals.
3. Z4 = 0 where P = nominal p0 = 140.15 px; at the shear-plate collimation position x_coll = 8 +- 1 mm (user) the
   lenslet pitch is P(x_coll).
"""
import json
import sys
from pathlib import Path

import numpy as np
from astropy.io import fits
import matplotlib; matplotlib.use("Agg"); import matplotlib.pyplot as plt

OUT = Path(__file__).resolve().parent
ROOT = OUT.parents[2]
sys.path.insert(0, str(ROOT))
from lor_mait.dummy_wfs.shs import analyse, fit_grid, LensletArray  # noqa: E402

RUN = OUT / (sys.argv[1] if len(sys.argv) > 1 else "155320_fco")   # 16:07 rescan: 160730_fco
TAG = "" if RUN.name == "155320_fco" else "_" + RUN.name
P0 = 384.0 / 2.74
FS = 4095.0


def pitch_unsat(img):
    r = analyse(img, full_scale=FS, lenslet=LensletArray(), thr=0.03)
    sp = r["spots"]
    pk = []
    for x, y, *_ in sp:
        xi, yi = int(round(x)), int(round(y))
        pk.append(img[max(yi - 4, 0):yi + 5, max(xi - 4, 0):xi + 5].max())
    pk = np.array(pk)
    unsat = pk < 0.95 * FS
    # lattice indices from all spots (the saturated ones are the central ones: the unsaturated ones alone cannot seed
    # the lattice), then the lattice refitted on the unsaturated spots only
    g = fit_grid(sp)
    use = unsat & np.asarray(g["keep"])
    ij = np.asarray(g["ij"], float)
    M = np.c_[np.ones(use.sum()), ij[use]]
    coef, *_ = np.linalg.lstsq(M, sp[use, :2], rcond=None)
    a = coef[1:].T
    rms = float(np.sqrt(((sp[use, :2] - M @ coef) ** 2).sum(1).mean()))
    return r, float(np.mean(np.linalg.norm(a, axis=0))), int(use.sum()), int((~unsat).sum()), {"rms_px": rms}


d = json.load(open(RUN / "scan.json"))
rows = []
for p in d["points"]:
    img = fits.getdata(RUN / p["file"]).astype(float).mean(0)
    r, pu, nu, ns, g = pitch_unsat(img)
    rows.append({"fco": p["fco"], "pitch_all": r["pitch_px"], "pitch_unsat": pu, "n_unsat": nu, "n_sat_spots": ns,
                 "grid_rms_all": r["grid_rms_px"], "grid_rms_unsat": g["rms_px"],
                 "n_full_scale_px": int((img >= FS).sum())})
    print(f"FCO {p['fco']:5.1f}  P all {r['pitch_px']:.3f}  P unsat {pu:.3f} ({nu} spots, {ns} saturated)")
x = np.array([r["fco"] for r in rows])
res = {"rows": rows}
fig, ax = plt.subplots(1, 2, figsize=(13, 5))
for key, lab, mk in (("pitch_all", "all spots", "o"), ("pitch_unsat", "unsaturated spots only", "s")):
    P = np.array([r[key] for r in rows])
    c1 = np.polyfit(x, P, 1, cov=True)
    c2 = np.polyfit(x, P, 2)
    r1 = P - np.polyval(c1[0], x); r2 = P - np.polyval(c2, x)
    zero = (P0 - c1[0][1]) / c1[0][0]
    zero2 = [z.real for z in np.roots(c2 - np.array([0, 0, P0])) if abs(z.imag) < 1e-9 and -20 < z.real < 40]
    p_coll = np.polyval(c1[0], 8.0) * 2.74
    res[key] = {"slope_px_per_mm": c1[0][0], "slope_err": float(np.sqrt(c1[1][0, 0])), "intercept_px": c1[0][1],
                "rms_lin_px": float(r1.std(ddof=2)), "quad_coef": c2.tolist(), "rms_quad_px": float(r2.std(ddof=3)),
                "z4_zero_mm_lin": zero, "z4_zero_mm_quad": zero2, "P_at_8mm_px": float(np.polyval(c1[0], 8.0)),
                "p_um_at_x_coll_8": p_coll, "p_um_per_mm_of_x_coll": abs(c1[0][0]) * 2.74}
    print(key, json.dumps({k: v for k, v in res[key].items() if k != "quad_coef"}, default=float))
    ax[0].plot(x, P, mk, label=f"10 Dec {RUN.name[:2]}:{RUN.name[2:4]}, HeNe, {lab}")
    ax[1].plot(x, r1, mk + "-", label=f"{lab}: line, rms {r1.std(ddof=2):.3f} px")
ax[0].axhline(P0, color="k", ls=":", label="nominal lenslet pitch 384 um (140.15 px)")
ax[0].axvline(8.0, color="gray", ls="--", label="shear plate: collimated at about 8 mm (user)")
ax[0].set_xlabel("FCO position (mm)"); ax[0].set_ylabel("REF WFS spot pitch (px of 2.74 um)"); ax[0].legend(fontsize=8)
ax[0].set_title("Spot pitch vs FCO, 10 Dec 2026 (after the FCO axis alignment)")
ax[1].axhline(0, color="k", lw=0.5); ax[1].set_xlabel("FCO position (mm)"); ax[1].set_ylabel("residual of the straight line (px)")
ax[1].set_title("Residuals of a straight-line fit"); ax[1].legend(fontsize=8)
fig.suptitle(f"Dummy LOR REF WFS, FCO scan 10 Dec 2026 {RUN.name[:2]}:{RUN.name[2:4]}"
             + (({"122015_fco": " (after the FCO axis alignment, beam dimmed)"}.get(RUN.name, " (beam dimmed, no saturated spot)")) if TAG else " (about 120 spots saturated)")
             + ", Alvium Mono12 ROI [528, 784, 2496, 2500], 82.5 us, PSM A 6.174 B 6.722 V")
fig.tight_layout(); fig.savefig(OUT / f"analyse_scan{TAG}.png", dpi=90)
json.dump(res, open(OUT / f"analyse_scan{TAG}.json", "w"), indent=1, default=float)
