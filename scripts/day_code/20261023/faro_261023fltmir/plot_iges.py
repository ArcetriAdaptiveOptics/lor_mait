"""Read back flat_target.igs (entity 110 lines, colour from the directory entry) and draw it in the table plane."""
from pathlib import Path
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
D = Path(__file__).resolve().parent
L = (D / "flat_target.igs").read_text().splitlines()
dent = [l for l in L if l[72] == "D"]
pdat = {}
for l in (l for l in L if l[72] == "P"):
    pdat.setdefault(int(l[64:72]), "")
    pdat[int(l[64:72])] += l[:64].strip()
COL = {2: "#d62728", 3: "#2ca02c", 4: "#2a78d6"}
fig, ax = plt.subplots(figsize=(6, 5.5))
for i in range(0, len(dent), 2):
    de = int(dent[i][73:80]); color = int(dent[i + 1][16:24])
    v = [float(x) for x in pdat[de].rstrip(";").split(",")[1:]]
    ax.plot([v[1], v[4]], [v[2], v[5]], color=COL[color], lw=1.5)
ax.set_aspect("equal"); ax.set_xlabel("Y [mm] (Coordinate System 1)"); ax.set_ylabel("Z [mm]")
ax.set_title("flat_target.igs read back: flat now (green), target (red), move (blue)\n(rim seen edge-on in the table plane)", loc="left", fontsize=9)
ax.grid(color="#e4e3dc", lw=0.6)
for s in ("top", "right"): ax.spines[s].set_visible(False)
fig.tight_layout(); fig.savefig(D / "flat_target_view.png", dpi=120)
print("entities read back:", len(dent) // 2)
