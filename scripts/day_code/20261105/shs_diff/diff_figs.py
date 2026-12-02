"""Figures of the differential DM test (log 20261105 §14-15): gain vs amplitude (HeNe vs SLS201) and gain vs spot
level (SLS201). Reads the dm_diff_<stamp>.json files (analysis re-done with dm_diff.analyse_run).
Output: fig_diff_gain.png
"""
import json
import sys
from pathlib import Path

import matplotlib
import numpy as np

matplotlib.use("Agg")
import matplotlib.pyplot as plt

OUT = Path(__file__).resolve().parent; sys.path.insert(0, str(OUT))
import dm_diff as d

C = {"HeNe": "#eb6834", "SLS201": "#2a78d6"}
MK = {4: ("o", "Z5 (mode 4)"), 5: ("s", "Z6 (mode 5)")}


def gains(stamp, mode):
    r = json.loads((OUT / f"dm_diff_{stamp}.json").read_text())
    out = []
    for run in r["runs"]:
        if run["mode"] != mode:
            continue
        a = d.analyse_run(run)
        if a:
            mg = np.nanmedian([s["maxgray"] for s in run["states"]]) / 4095
            out.append((run["A_nm"], abs(a["gain"]), a["gain_se"], mg))
    return sorted(out)


plt.rcParams.update({"font.size": 10, "axes.spines.top": False, "axes.spines.right": False})
fig, ax = plt.subplots(1, 2, figsize=(11, 4.3))
for src, stamps in (("HeNe", ("141232", "144955")), ("SLS201", ("163739",))):
    for m, (mk, lab) in MK.items():
        pts = [x for s in stamps for x in gains(s, m)]
        A, g, e, _ = map(np.array, zip(*pts))
        off = {4: -1.5, 5: 1.5}[m]
        ax[0].errorbar(A + off, g, e, fmt=mk, ms=7, color=C[src], mfc=C[src] if m == 4 else "white", mew=1.5,
                       capsize=2, lw=1.2, ls="-" if src == "SLS201" else "none", label=f"{src}, {lab}")
ax[0].set_xlabel("amplitude A commanded to the DM [nm RMS]"); ax[0].set_ylabel("response ratio R = |measured| / commanded")
ax[0].set_title("(a) R vs DM amplitude: HeNe (orange) scatters with\nthe laser flux, the stable lamp (blue) gives a flat curve", loc="left")
ax[0].set_xticks([30, 60, 90, 120]); ax[0].set_ylim(0.95, 1.45); ax[0].grid(axis="y", color="#e6e5e0", lw=0.8)
ax[0].legend(frameon=False, fontsize=8.5, loc="lower right")
for m, (mk, lab) in MK.items():
    for A, ls in ((120.0, "-"), (60.0, "--")):
        pts = []
        for s in ("172721", "163739", "171023"):
            pts += [x for x in gains(s, m) if x[0] == A]
        _, g, e, mg = map(np.array, zip(*sorted(pts, key=lambda x: x[3])))
        ax[1].errorbar(mg, g, e, fmt=mk + ls, ms=7, color="#2a78d6" if A == 120 else "#1baf7a",
                       mfc="#2a78d6" if (A == 120 and m == 4) else ("#1baf7a" if m == 4 else "white"), mew=1.5,
                       capsize=2, lw=1.2, label=f"{lab}, A = {A:.0f} nm")
ax[1].set_xlabel("spot brightness: median max grey [fraction of full scale 4095]")
ax[1].set_title("(b) Lamp only: R vs brightness of the spots\n(threshold fixed at 450): within ±1.5 %, no trend", loc="left")
ax[1].set_ylim(0.95, 1.45); ax[1].grid(axis="y", color="#e6e5e0", lw=0.8)
ax[1].legend(frameon=False, fontsize=8.5, loc="lower right")
fig.tight_layout(); fig.savefig(OUT / "fig_diff_gain.png", dpi=130)
print("ok")
