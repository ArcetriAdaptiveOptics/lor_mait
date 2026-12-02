"""2 Dec 2026, test O3 of plan reports/plans/20261202_fnumber_discrepancy.md (log 20261202 §1). Stored data only.
Hypothesis H3: the MTS50 axis is tilted to the beam reflected by pellicle 2 (GC in reflection since 18 Nov). Then the
spot walks sideways on the GC1350 by tan(theta) per mm of stage. Also the axis ratio of the spot (sensor tilt).
Data: centroid_px and axes_mm per stage position in scan.jsonl of the cone scans: 1 Dec (lens, GC in reflection),
11 Nov reps 6-7 (no lens, GC direct, Fizeau flat). Fit over positions >= 22 mm (diameter >= 0.5 mm, as the F fits).
usage: python cone_walk.py     Output: cone_walk.out / .png
"""
import json
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import numpy as np  # noqa: E402

HERE = Path(__file__).resolve().parent; D = HERE.parent.parent; PIX = 4.65e-3
SCANS = [("1 Dec rep1 (lens, GC reflected)", "20261201/fnum/fn_scan_fl_lamp_rep1_154435"),
         ("1 Dec rep2 (lens, GC reflected)", "20261201/fnum/fn_scan_fl_lamp_rep2_155441"),
         ("11 Nov rep6 (no lens, GC direct)", "20261111/fnum/fn_scan_rep6_180631"),
         ("11 Nov rep7 (no lens, GC direct)", "20261111/fnum/fn_scan_rep7_201500")]
lines = []; fig, ax = plt.subplots(1, 2, figsize=(12, 4.4))
for lab, sd in SCANS:
    rows = [json.loads(l) for l in (D / sd / "scan.jsonl").read_text().splitlines() if l.strip()]
    x = np.array([r["x_mm"] for r in rows]); c = np.array([r["centroid_px"] for r in rows]) * PIX
    ar = np.array([max(r["axes_mm"]) / min(r["axes_mm"]) for r in rows]); d = np.array([r["d_edge_mm"] for r in rows])
    sel = d >= 0.5
    px = np.polyfit(x[sel], c[sel, 0], 1); py = np.polyfit(x[sel], c[sel, 1], 1)
    tan = np.hypot(px[0], py[0]); th = np.degrees(np.arctan(tan))
    t = (f"{lab:34s} n {sel.sum():2d}: walk x {1e3 * px[0]:+7.2f}, y {1e3 * py[0]:+7.2f} um per mm -> theta {th:.2f} deg "
         f"(1/cos - 1 = {100 * (1 / np.cos(np.radians(th)) - 1):.3f} %); axis ratio median {np.median(ar[sel]):.4f}")
    print(t); lines.append(t)
    ax[0].plot(x, 1e3 * (c[:, 0] - c[sel, 0].mean()), ".-", label=lab + " x"); ax[0].plot(x, 1e3 * (c[:, 1] - c[sel, 1].mean()), ".--", label=lab + " y")
    ax[1].plot(x, ar, ".-", label=lab)
ax[0].set_xlabel("stage position [mm]"); ax[0].set_ylabel("spot centroid minus mean [um]"); ax[0].legend(fontsize=6)
ax[0].set_title("(a) sideways walk of the spot along the cone scan", fontsize=9)
ax[1].set_xlabel("stage position [mm]"); ax[1].set_ylabel("major / minor axis of the 50 % edge"); ax[1].legend(fontsize=7)
ax[1].set_title("(b) ellipticity of the spot", fontsize=9)
for a in ax:
    a.grid(alpha=0.3)
fig.tight_layout(); fig.savefig(HERE / "cone_walk.png", dpi=110); (HERE / "cone_walk.out").write_text("\n".join(lines) + "\n")
