"""Figure for logs/20261022_session.md 5f: SHS F/# per plane vs the model with RoC from the re-measured distances."""
import json
from pathlib import Path
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
D = Path(__file__).resolve().parent
RD = json.loads((D / "zemax_roc_from_distances.json").read_text())
m, M = RD["model"], RD["measured"]
labels = ["tangential\n(SHS vertical)", "sagittal\n(SHS horizontal)", "mean / area-equivalent"]
mod = [m["f_tan"], m["f_sag"], m["wfno"]]; mea = [M["f_tan"], M["f_sag"], M["f_area"]]
x = np.arange(3); w = 0.36
fig, ax = plt.subplots(figsize=(7, 3.8))
ax.bar(x - w / 2 - 0.01, mod, w, color="#2a78d6", label=f"model, RoC {RD['R']:.1f} mm, d 660 mm, circular 19.3 mm mask")
ax.bar(x + w / 2 + 0.01, mea, w, color="#eb6834", label="SHS raw frame (step 0)")
for i in range(3):
    ax.text(x[i] - w / 2, mod[i] + 0.1, f"{mod[i]:.2f}", ha="center", fontsize=8)
    ax.text(x[i] + w / 2, mea[i] + 0.1, f"{mea[i]:.2f}\n(+{100 * (mea[i] / mod[i] - 1):.1f} %)", ha="center", fontsize=8)
ax.set_xticks(x, labels, fontsize=9); ax.set_ylabel("F/#"); ax.set_ylim(12, 16.2)
ax.set_title("Output F/#: SHS vs OpticStudio model (ray aiming Real, no field lens)", loc="left", fontsize=10)
ax.legend(frameon=False, fontsize=8, loc="upper right")
for s in ("top", "right"): ax.spines[s].set_visible(False)
ax.grid(axis="y", color="#e4e3dc", lw=0.8)
fig.tight_layout(); fig.savefig(D / "f_measured_vs_model.png", dpi=120)
