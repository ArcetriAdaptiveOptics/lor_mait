"""Output F/# per plane: SHS (raw frame of 22 Oct, pupil edge at 50 % of the local step, 23 Oct log section 14) vs the
OpticStudio model with the RoC from the re-measured distances (22 Oct log 5f). Replaces 20261022/f_measured_vs_model.png,
whose SHS values came from counting lenslets above a 0.2 threshold (0.85 lenslet too large)."""
import json
from pathlib import Path
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
L = Path(__file__).resolve().parents[1]
RD = json.loads((L / "20261022" / "zemax_roc_from_distances.json").read_text())
E = json.loads((L / "20261023" / "shs_pupil_edge_check.json").read_text())
m = RD["model"]
major, minor = E["ellipse_axes_edge50_lenslets"]                 # major axis horizontal on the SHS (175 deg) = sagittal
F = lambda n: 50 / (n * 0.075)
labels = ["tangential\n(SHS vertical)", "sagittal\n(SHS horizontal)", "mean / area-equivalent"]
mod = [m["f_tan"], m["f_sag"], m["wfno"]]; mea = [F(minor), F(major), F(E["d_edge50_lenslets"])]
x = np.arange(3); w = 0.36
fig, ax = plt.subplots(figsize=(7, 3.8))
ax.bar(x - w / 2 - 0.01, mod, w, color="#2a78d6", label=f"model, RoC {RD['R']:.1f} mm, d 660 mm, circular 19.3 mm mask")
ax.bar(x + w / 2 + 0.01, mea, w, color="#eb6834", label="SHS raw frame (step 0), edge at 50 % of the step")
for i in range(3):
    ax.text(x[i] - w / 2, mod[i] + 0.1, f"{mod[i]:.2f}", ha="center", fontsize=8)
    ax.text(x[i] + w / 2, mea[i] + 0.1, f"{mea[i]:.2f}\n(+{100 * (mea[i] / mod[i] - 1):.1f} %)", ha="center", fontsize=8)
ax.set_xticks(x, labels, fontsize=9); ax.set_ylabel("F/#"); ax.set_ylim(12, 16.4)
ax.set_title("Output F/#: SHS vs OpticStudio model (ray aiming Real, no field lens)", loc="left", fontsize=10)
ax.legend(frameon=False, fontsize=8, loc="upper right")
for s in ("top", "right"): ax.spines[s].set_visible(False)
ax.grid(axis="y", color="#e4e3dc", lw=0.8)
fig.tight_layout(); fig.savefig(Path(__file__).resolve().parent / "f_measured_vs_model_edge50.png", dpi=120)
print([round(v, 2) for v in mod], [round(v, 2) for v in mea], [round(100 * (a / b - 1), 1) for a, b in zip(mea, mod)])
