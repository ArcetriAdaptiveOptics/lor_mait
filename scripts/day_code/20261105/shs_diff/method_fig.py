"""Explanatory figure of the differential DM test (+ - + - +), from one real run (log 20261105 §15):
SLS201, run dm_diff_163739, ZernikeCmd mode 4 (astigmatism, read as Z5), A = 60 nm. No hardware.
Left: Z5 of every valid frame vs time, coloured by DM state, with the state means M1..M5.
Right: the three differences D1..D3 (each inner state minus the mean of its two neighbours), divided by 2A,
and their weighted mean = the response ratio R of the run.
Output: fig_method_pmpmp.png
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

r = json.loads((OUT / "dm_diff_163739.json").read_text())
run = next(x for x in r["runs"] if x["mode"] == 4 and x["A_nm"] == 60.0)
a = d.analyse_run(run); A = run["A_nm"]
t0 = run["states"][0]["rows"][0]["t"]
C = {1: "#2a78d6", -1: "#eb6834"}

plt.rcParams.update({"font.size": 10, "axes.spines.top": False, "axes.spines.right": False})
fig, ax = plt.subplots(1, 2, figsize=(12, 4.6), gridspec_kw={"width_ratios": [2.1, 1]})
M = []
for k, st in enumerate(run["states"]):
    rows = [x for x in st["rows"] if x["valid"]]
    t = np.array([(x["t"] - t0) / 60 for x in rows]); z = np.array([x["noll"]["Z5"] for x in rows])
    lab = {1: "DM state +A (flat + 60 nm of mode 4)", -1: "DM state -A (flat - 60 nm of mode 4)"}[st["sign"]]
    ax[0].plot(t, z, "o", ms=4, color=C[st["sign"]], alpha=0.55,
               label=lab if k < 2 else None)
    m = z.mean(); M.append(m)
    ax[0].hlines(m, t.min(), t.max(), color=C[st["sign"]], lw=2.5)
    ax[0].annotate(f"M{k + 1} = {m:+.0f} nm", (t.mean(), m), xytext=(0, 14 if m > 0 else -20),
                   textcoords="offset points", ha="center", fontsize=9, color=C[st["sign"]])
ax[0].axhline(0, color="k", lw=0.5)
ax[0].set_xlabel("time from the start of the run [min]")
ax[0].set_ylabel("Z5 measured by the SHS, one frame [nm RMS]")
ax[0].set_title("1. The DM switches between +A and -A, five times;\n    12 SHS frames per state, horizontal bar = state mean M",
                loc="left", fontsize=10)
ax[0].legend(frameon=False, fontsize=8.5, loc="center right")
ax[0].set_ylim(-140, 140)

g = np.abs(a["gain_each"]); ge = np.array(a["SE"])[:, d.ZK.index("Z5")] / (2 * A)
lab = ["D1 = M2 - (M1+M3)/2", "D2 = M3 - (M2+M4)/2", "D3 = M4 - (M3+M5)/2"]
ax[1].errorbar([0, 1, 2], g, ge, fmt="o", ms=7, color="#555", capsize=3)
ax[1].axhspan(abs(a["gain"]) - a["gain_se"], abs(a["gain"]) + a["gain_se"], color="#1baf7a", alpha=0.25)
ax[1].axhline(abs(a["gain"]), color="#1baf7a", lw=2,
              label=f"weighted mean R = {abs(a['gain']):.3f} ± {a['gain_se']:.3f}")
ax[1].axhline(1, color="k", ls=":", lw=1, label="R = 1 (SHS reads what the DM was told)")
ax[1].set_xticks([0, 1, 2]); ax[1].set_xticklabels(lab, fontsize=8, rotation=12)
ax[1].set_ylabel("|D| / 2A  (response ratio)")
ax[1].set_ylim(0.95, 1.45)
ax[1].set_title("2. Each inner state minus the mean of its\n    neighbours = response to a 2A step", loc="left", fontsize=10)
ax[1].legend(frameon=False, fontsize=8.5, loc="upper left")
fig.tight_layout(); fig.savefig(OUT / "fig_method_pmpmp.png", dpi=130)
print("M", [round(m, 1) for m in M], "R each", np.round(g, 3), "R", round(abs(a["gain"]), 4), "+-", round(a["gain_se"], 4))
