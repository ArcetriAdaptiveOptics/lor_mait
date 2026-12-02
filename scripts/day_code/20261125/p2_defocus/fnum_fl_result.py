"""Summary figure of the F-number with the field lens (25 Nov 2026, log 20261125 §3.5), for the report.

Left: best focus against SHS defocus curvature, both runs (run 1: 20 s settling, run 2: 120 s), with the run 2 line.
Right: F-number values: OpticStudio 17.71 (field lens, 632.8 nm), SHS pupil 18 Nov (17.91 / 18.01, ±1 % SHS scale,
log 20261118 §5), defocus rate run 1 and run 2 (statistical error bars; run 2 also with the ±0.7 % systematic band),
and the value without field lens (C-67, 17.0 ± 0.1) for scale.
Reads run_171012/ and run_173441/p2_analysis_v4.json. Output fnum_fl_result.png / .out next to this script.
"""
import json
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import numpy as np  # noqa: E402

OUT = Path(__file__).resolve().parent
runs = {"run 1 (20 s settling)": "run_171012", "run 2 (120 s settling)": "run_173441"}
fig, ax = plt.subplots(1, 2, figsize=(13, 5))
lines = []
for (lab, folder), col in zip(runs.items(), ("tab:orange", "tab:blue")):
    d = json.loads((OUT / folder / "p2_analysis_v4.json").read_text())
    c = np.array([r["c_interp"] for r in d["rows"]]); x = np.array([r["x_r2"] for r in d["rows"]])
    f = d["fits"]["primary: r2 focus, c interpolated"]
    ax[0].plot(c, x, "o", color=col, ms=5, label=f"25 Nov 2026, {lab}: F = {f['F']:.2f} ± {f['F_se']:.2f}")
    cc = np.linspace(c.min(), c.max(), 2); ax[0].plot(cc, f["x0"] + f["slope"] * cc, "-", color=col, lw=1)
    lines.append(f"{lab}: F {f['F']:.3f} +- {f['F_se']:.3f}, slope {f['slope']:.5f} +- {f['slope_se']:.5f}, rms {f['rms_um']:.1f} um")
ax[0].set_xlabel("SHS defocus curvature c [nm per lenslet$^2$]"); ax[0].set_ylabel("GC1350 stage position of best focus [mm]")
ax[0].set_title("25 Nov 2026, field lens in, HeNe (new tube), DM Fizeau flat + defocus steps\n"
                "best focus on the output camera against the defocus read by the SHS", fontsize=9)
ax[0].legend(fontsize=8)

f2 = json.loads((OUT / "run_173441" / "p2_analysis_v4.json").read_text())["fits"]["primary: r2 focus, c interpolated"]
f1 = json.loads((OUT / "run_171012" / "p2_analysis_v4.json").read_text())["fits"]["primary: r2 focus, c interpolated"]
items = [("OpticStudio model,\nfield lens, 632.8 nm", 17.71, 0, "tab:green"),
         ("SHS pupil 50 % edge,\n18 Nov (before DM move)", 17.91, 0.18, "tab:gray"),
         ("SHS pupil 50 % edge,\n18 Nov (after DM move)", 18.01, 0.18, "tab:gray"),
         ("defocus rate, 25 Nov,\nrun 1 (20 s settling)", f1["F"], f1["F_se"], "tab:orange"),
         ("defocus rate, 25 Nov,\nrun 2 (120 s settling)", f2["F"], f2["F_se"], "tab:blue"),
         ("without field lens,\ndefocus rate 11 Nov (C-67)", 17.0, 0.1, "black")]
for i, (lab, v, e, col) in enumerate(items):
    ax[1].errorbar(v, i, xerr=e if e else None, fmt="o" if e else "D", color=col, capsize=4)
ax[1].axvspan(f2["F"] * 0.993, f2["F"] * 1.007, color="tab:blue", alpha=0.15, label="run 2 systematic band ±0.7 %")
ax[1].axvline(17.71, color="tab:green", lw=1, ls="--")
ax[1].set_yticks(range(len(items))); ax[1].set_yticklabels([q[0] for q in items], fontsize=8)
ax[1].set_xlabel("output F-number"); ax[1].legend(fontsize=8, loc="center left")
ax[1].set_title("output F-number with the field lens (black: without, for scale)\n"
                "error bars: SHS scale ±1 % (grey), statistical (orange, blue)", fontsize=9)
fig.tight_layout(); fig.savefig(OUT / "fnum_fl_result.png", dpi=110)
(OUT / "fnum_fl_result.out").write_text("\n".join(lines) + "\n")
print("\n".join(lines))
