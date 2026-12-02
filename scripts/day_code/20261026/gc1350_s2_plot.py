"""Second GC1350 run (26 Oct 16:58-17:09 CET): beam size vs camera shift towards the output focus, 0 to 25 mm in 5 mm
steps, broadband source, 23 mm ring. Left: beam diameter from the edge (ellipse, gc1350_pupil.py) and the size from the
second moments (gc1350_moments.py), scaled to the edge diameter at -25 mm so both sit on the same axis; linear fits.
Right: F/# from each estimator (edge: 1 / slope over -5..-25 mm; moments: L / D with the focus distance from the moment
fit without pos0). pos0 is shown but left out of the fits (beam partly off the 4.76 mm sensor height).
Writes gc1350_s2_plot.png."""
import glob
import json
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

D = Path(__file__).resolve().parent
f = lambda p: json.loads(Path(sorted(glob.glob(str(D / p)))[-1]).read_text())
labs = ["s2pos0"] + [f"s2pos{k}mm_toward" for k in (5, 10, 15, 20, 25)]
z = np.array([0, 5, 10, 15, 20, 25.0])                                   # shift towards the focus [mm]
d = np.array([f(f"gc1350_{l}_*.json")["d_eq_mm"] for l in labs])
r = np.array([1.0] + [f(f"gc1350_moments_s2pos0_{l}.json")["ratio"] for l in labs[1:]])
m = r * d[-1] / r[-1]                                                    # moment size, scaled to the edge at 25 mm
sel = slice(1, None)
be, ae = np.polyfit(z[sel], d[sel], 1); F_edge = -1 / be; L0_edge = -ae / be
bm, am = np.polyfit(z[sel], r[sel], 1); L0_mom = -am / bm                # r = am + bm z -> 0 at z = L0
F_mom = (L0_mom - z) / d

BLUE, ORANGE, INK, MUTED, GRID = "#2a78d6", "#eb6834", "#1f1f1e", "#6b6a63", "#e4e3dc"
fig, ax = plt.subplots(1, 2, figsize=(11, 4.3), gridspec_kw={"width_ratios": [1.25, 1]})
zz = np.linspace(-1, 27, 50)
ax[0].plot(z[sel], d[sel], "o", color=BLUE, ms=7, label="edge diameter (ellipse)")
ax[0].plot(z[0], d[0], "o", mfc="none", color=BLUE, ms=7, label="pos0 (beam partly off the sensor, not fitted)")
ax[0].plot(zz, ae + be * zz, color=BLUE, lw=1.2, ls="--", label=f"edge fit: F/{F_edge:.2f}, focus at {L0_edge:.1f} mm")
ax[0].plot(z[sel], m[sel], "s", color=ORANGE, ms=6, label="size from second moments (scaled at 25 mm)")
ax[0].plot(zz, (am + bm * zz) * d[-1] / r[-1], color=ORANGE, lw=1.2, ls="--", label=f"moment fit: focus at {L0_mom:.1f} mm")
ax[0].set_xlabel("camera shift towards the output focus [mm]"); ax[0].set_ylabel("beam diameter [mm]")
ax[0].legend(frameon=False, fontsize=7.5, loc="upper right"); ax[0].set_title("beam size vs camera position (GC1350, run 2)", loc="left", fontsize=9)
ax[1].plot(z[sel], F_mom[sel], "s-", color=ORANGE, ms=6, label="moments: L / D at each position")
ax[1].axhline(F_edge, color=BLUE, ls="--", lw=1.2, label=f"edge slope: F/{F_edge:.2f}")
ax[1].axhline(16.89, color=MUTED, ls=":", lw=1, label="target F/16.89 (HeNe, no field lens)")
for zi, Fi in zip(z[sel], F_mom[sel]):
    ax[1].text(zi, Fi - 0.12, f"{Fi:.2f}", ha="center", va="top", fontsize=7.5, color=INK)
ax[1].set_xlabel("camera shift towards the output focus [mm]"); ax[1].set_ylabel("F/#"); ax[1].set_ylim(16.0, 19.0)
ax[1].legend(frameon=False, fontsize=7.5, loc="upper right"); ax[1].set_title("F/# from the two estimators", loc="left", fontsize=9)
for a_ in ax:
    a_.grid(color=GRID, lw=0.6)
    for s_ in ("top", "right"): a_.spines[s_].set_visible(False)
fig.tight_layout(); fig.savefig(D / "gc1350_s2_plot.png", dpi=120)
print(f"edge: F/{F_edge:.2f}, focus at {L0_edge:.1f} mm from pos0; moments: focus at {L0_mom:.1f} mm, L/D", np.round(F_mom, 2))
