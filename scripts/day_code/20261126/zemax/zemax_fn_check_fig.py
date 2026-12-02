"""Figure of the OpticStudio cross-check of the expected F-number (26 Nov 2026, log 20261126 §2).
Reads zemax_fn_check.json next to this script, writes zemax_fn_check.png."""
import json
from pathlib import Path
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import numpy as np  # noqa: E402
OUT = Path(__file__).resolve().parent
d = json.loads((OUT / "zemax_fn_check.json").read_text())
fig, ax = plt.subplots(1, 3, figsize=(15, 5))
for (tag, col) in (("field lens in (105 mm)", "tab:blue"), ("field lens out", "tab:gray")):
    r = d[tag]; a = np.array([(q["a_x_mm"] + q["a_y_mm"]) / 2 for q in r["rate_rows"]]) * 1e6
    dz = np.array([q["dz_mm"] for q in r["rate_rows"]])
    ax[0].plot(a, dz, "o-", color=col, label=f"{tag}: F from the rate {r['F_rate_mean']:.2f}\n"
               f"(WFNO {r['WFNO']:.2f})")
ax[0].set_xlabel("defocus added by a curved DM, wavefront at the pupil edge [nm]")
ax[0].set_ylabel("shift of best focus [mm]"); ax[0].legend(fontsize=8, loc="upper right")
ax[0].set_title("OpticStudio, 632.8 nm: simulated defocus-rate\nmeasurement (method of 25 Nov):\nF = sqrt(|focus shift / defocus| / 8)", fontsize=9)
p = d["field lens in (105 mm)"]["fl_position"]
ax[1].plot([q["fl_pos_mm"] for q in p], [q["WFNO"] for q in p], "o-", color="tab:blue")
ax[1].set_xlabel("field lens distance after the fold mirror [mm] (design 105)"); ax[1].set_ylabel("OpticStudio WFNO")
ax[1].set_ylim(17.6, 17.8)
ax[1].set_title("OpticStudio, 632.8 nm, field lens in:\nF hardly depends on where the lens sits (0.0005 per mm)", fontsize=9)
items = [("OpticStudio, field lens in,\nfibre-cone aperture", 17.707, 0, "tab:green"),
         ("expected on the bench: measured\nwithout lens (C-67, 17.0) x 1.048", 17.0 * d["ratio_WFNO"], 0.1 * d["ratio_WFNO"], "tab:purple"),
         ("measured 25 Nov 2026, HeNe,\nfield lens in (C-73)", 18.06, 0.2, "tab:blue")]
for i, (lab, v, e, col) in enumerate(items):
    ax[2].errorbar(v, i, xerr=e if e else None, fmt="o" if e else "D", color=col, capsize=4)
ax[2].set_yticks(range(3)); ax[2].set_yticklabels([q[0] for q in items], fontsize=8); ax[2].set_xlabel("output F-number")
ax[2].set_title("field lens in, 632.8 nm: model, model scaled to the\nbench pupil, measurement (error bars: total)", fontsize=9)
fig.suptitle("26 Nov 2026: OpticStudio cross-check of the output F-number with the field lens (632.8 nm)", weight="bold")
fig.tight_layout(); fig.savefig(OUT / "zemax_fn_check.png", dpi=100)
