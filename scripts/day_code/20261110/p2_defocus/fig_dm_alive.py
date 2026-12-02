"""Figure for log 20261110 §3-4: (a) SHS Z4 for 4 DM commands (dm_alive.out); (b) lenslet pitch: assumed vs measured
(../p1_pitch/pitch_check.out, shs_fnumber_recompute.json). Writes fig_dm_alive.png."""
import json, re
from pathlib import Path
import matplotlib; matplotlib.use("Agg"); import matplotlib.pyplot as plt
OUT = Path(__file__).resolve().parent
rows = [re.search(r"\d\d:\d\d:\d\d  (.{14}) .*Z4\s+([+-][\d.]+)", l) for l in (OUT / "dm_alive.out").read_text().splitlines()]
rows = [(m.group(1).strip(), float(m.group(2))) for m in rows if m]
names = list(dict.fromkeys(r[0] for r in rows))
fig, ax = plt.subplots(1, 2, figsize=(12, 4.2))
for i, n in enumerate(names):
    v = [r[1] for r in rows if r[0] == n]; ax[0].plot([i] * len(v), v, "o", color="tab:blue")
ax[0].set_xticks(range(len(names))); ax[0].set_xticklabels(names); ax[0].set_ylabel("defocus Z4 seen by the SHS [nm RMS]")
ax[0].set_ylim(600, 720); ax[0].grid(alpha=.3)
ax[0].set_title("(a) DM commands, 10 Nov 19:15: the wavefront does not change", loc="left", fontsize=10)
j = json.loads((OUT.parent / "p1_pitch" / "shs_fnumber_recompute.json").read_text())
lab = ["old scripts\n3008 / 137", "nominal\n75 / 3.45", "measured, 6 Nov\nlamp frames", "measured, 6 Nov\ndiode frames"]
val = [3008 / 137, 75 / 3.45, j["lamp"]["pitch_px"], j["diode"]["pitch_px"]]
ax[1].bar(range(4), val, color=["tab:red", "tab:gray", "tab:blue", "tab:blue"])
for i, v in enumerate(val):
    ax[1].annotate(f"{v:.3f}", (i, v), textcoords="offset points", xytext=(0, 3), ha="center")
ax[1].set_xticks(range(4)); ax[1].set_xticklabels(lab, fontsize=8); ax[1].set_ylim(21.5, 22.1)
ax[1].set_ylabel("lenslet pitch on the SHS camera [pixels]"); ax[1].grid(axis="y", alpha=.3)
ax[1].set_title("(b) the old scripts used a pitch 1.05 % too large", loc="left", fontsize=10)
fig.tight_layout(); fig.savefig(OUT / "fig_dm_alive.png", dpi=90); print("saved")
