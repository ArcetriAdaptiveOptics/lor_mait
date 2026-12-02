"""Figure for logs/20261022_session.md 5e: for each sphere RoC, the sphere distance d that reproduces the SHS F/#
and the resulting sphere -> focus distance, vs the tape measurements (OpticStudio data: zemax_roc_d_fit.json)."""
import json
from pathlib import Path
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
D = Path(__file__).resolve().parent
rows = json.loads((D / "zemax_roc_d_fit.json").read_text())["rows"]
R = np.array([r["R"] for r in rows])
BLUE, ORANGE, GREEN, MUTED, INK = "#2a78d6", "#eb6834", "#1baf7a", "#6b6a63", "#1f1f1e"
fig, axs = plt.subplots(1, 2, figsize=(11, 4.2), sharex=True)
for ax, key, tape, lab in ((axs[0], "d", 660, "intermediate focus -> sphere, d [mm]"),
                           (axs[1], "sphere_focus", 1260, "sphere -> final focus [mm]")):
    ax.axhspan(tape - 20, tape + 20, color=MUTED, alpha=0.15, lw=0)
    ax.axhline(tape, color=MUTED, lw=1, ls="--"); ax.text(R.min() + 1, tape + 3, f"first tape {tape} +- 20 mm", color=MUTED, fontsize=9)
    new = {"d": 660, "sphere_focus": 1255}[key]
    ax.axhline(new, color=INK, lw=1.2); ax.text(R.max() - 1, new + 2, f"re-measured {new} mm", color=INK, fontsize=9, ha="right")
    ax.axvspan(858, 866, color=GREEN, alpha=0.12, lw=0)
    ax.plot(R, [r["wfno"][key] for r in rows], "o-", color=BLUE, ms=5, label="SHS mean F/14.15")
    if key == "d":
        ax.plot(R, [r["f_tan"]["d"] for r in rows], "--", color=ORANGE, lw=1.5, label="SHS tangential F/14.65")
        ax.plot(R, [r["f_sag"]["d"] for r in rows], ":", color=ORANGE, lw=1.5, label="SHS sagittal F/13.69")
    ax.set_xlabel("sphere RoC [mm]"); ax.set_ylabel(lab)
    for s in ("top", "right"): ax.spines[s].set_visible(False)
    ax.grid(color="#e4e3dc", lw=0.8)
axs[0].text(859, axs[0].get_ylim()[0] + 2, "test report\n862 +- 4", color=GREEN, fontsize=9)
axs[0].legend(frameon=False, fontsize=8, loc="upper left")
axs[0].set_title("sphere position that reproduces the SHS F/#", loc="left", fontsize=10, color=INK)
axs[1].set_title("resulting final-focus distance", loc="left", fontsize=10, color=INK)
fig.suptitle("Sphere RoC vs bench distances (OpticStudio, ray aiming Real, circular 19.3 mm mask, no field lens)", fontsize=10)
RD = json.loads((D / "zemax_roc_from_distances.json").read_text())
axs[1].plot([RD["R"]], [RD["model"]["sphere_focus"]], "s", ms=8, color=INK)
axs[1].annotate(f"RoC from the re-measured distances: {RD['R']:.1f} mm", (RD["R"], RD["model"]["sphere_focus"]),
                xytext=(-20, -22), textcoords="offset points", fontsize=8, color=INK)
fig.tight_layout(); fig.savefig(D / "zemax_roc_fit.png", dpi=120)
