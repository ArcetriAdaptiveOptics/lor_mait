"""FARO arm session 2026-10-22 (CAM2 file lab/DMS board 261022.fcdx): layout plot and move analysis.

Reads features.json (fcdx_features.py). Coordinate System 1 = table frame: origin at the hole "Single Point Circle 1",
Z along Line 1 (hole 1 -> hole 2), X = table-plane normal (Plane 1); all features are planar lines/points in X = 0.
Writes layout.png, fiber_move.png and faro_summary.json.
"""
import json
import math
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

D = Path(__file__).resolve().parent
F = json.loads((D / "features.json").read_text())
G = {k.replace(" - Actual", ""): v["geometry"] for k, v in F.items()}
GROUP = {"lo fiber": ["Line 2", "Line 3", "Line 8", "Line 9", "Line 10", "Line 11"],
         "oap1": ["Line 4", "Line 5"], "dich": ["Line 6", "Line 7"]}
POINTS = {"Point 1": "lo fiber corner A, before", "Point 7": "lo fiber corner A, after", "Point 4": "target A (+7.85 Y)",
          "Point 5": "lo fiber corner B (Line 2 x Line 9)", "Point 6": "target B (+7.85 Y)", "Point 2": "oap1 corner", "Point 3": "dich corner"}
COL = {"lo fiber": "#2a78d6", "oap1": "#eb6834", "dich": "#1baf7a"}


def p(name):
    g = G[name]; return np.array([g["center.Y"], g["center.Z"]])


def axis_deg(name):          # direction of a planar line in the table plane, deg from +Z towards +Y
    g = G[name]; return math.degrees(math.atan2(g["axis.J"], g["axis.K"]))


holes = {n: (G[n]["center.Y"], G[n]["center.Z"]) for n in ("Single Point Circle 1", "Single Point Circle 2", "Single Point Circle 3")}
move = p("Point 7") - p("Point 1")
rot = {"Line 2 -> Line 11": ((axis_deg("Line 11") - axis_deg("Line 2") + 90) % 180) - 90,
       "Line 3 -> Line 10": ((axis_deg("Line 10") - axis_deg("Line 3") + 90) % 180) - 90}
summary = {
    "frame": "Coordinate System 1 (table): origin hole 1, Z along hole1->hole2, X normal to the table; mm",
    "holes": holes, "hole_spacing_1_2": float(np.hypot(*np.subtract(holes["Single Point Circle 2"], holes["Single Point Circle 1"]))),
    "hole_spacing_1_3": float(np.hypot(*np.subtract(holes["Single Point Circle 3"], holes["Single Point Circle 1"]))),
    "points": {k: p(k).tolist() for k in POINTS}, "fiber_move_YZ": move.tolist(), "fiber_move_norm": float(np.linalg.norm(move)),
    "target_move_Y": float(p("Point 4")[0] - p("Point 1")[0]), "residual_vs_target_YZ": (p("Point 7") - p("Point 4")).tolist(),
    "mount_rotation_deg": rot, "angle_1_deg": math.degrees(G["Angle 1"]["angleValue"]),
    "line_axes_deg_from_Z": {n: axis_deg(n) for v in GROUP.values() for n in v},
}
(D / "faro_summary.json").write_text(json.dumps(summary, indent=1))

fig, ax = plt.subplots(figsize=(8, 6.5))
for grp, lines in GROUP.items():
    for n in lines:
        g = G[n]
        ls = "--" if n in ("Line 10", "Line 11") else "-"
        ax.plot([g["start.Y"], g["end.Y"]], [g["start.Z"], g["end.Z"]], ls, color=COL[grp], lw=2)
        ax.text((g["start.Y"] + g["end.Y"]) / 2, (g["start.Z"] + g["end.Z"]) / 2, n.replace("Line ", "L"), fontsize=7, color=COL[grp])
for n, lab in POINTS.items():
    y, z = p(n); mk = "x" if "target" in lab else "o"
    ax.plot(y, z, mk, color="#1f1f1e", ms=6, mfc="none" if mk == "o" else None)
    off = {"Point 1": (-16, 6), "Point 4": (2, 7), "Point 7": (6, -11), "Point 5": (-16, 6), "Point 6": (6, -11)}.get(n, (5, 5))
    ax.annotate(n.replace("Point ", "P"), (y, z), xytext=off, textcoords="offset points", fontsize=8)
for n, (y, z) in holes.items():
    ax.plot(y, z, "s", color="#6b6a63", ms=5); ax.annotate(n.replace("Single Point Circle", "hole"), (y, z), xytext=(4, 4), textcoords="offset points", fontsize=7, color="#6b6a63")
ax.text(0.02, 0.98, "\n".join(f"{k.replace('Point ', 'P')}: {v}" for k, v in POINTS.items()) +
        "\nblue: lo fiber, orange: oap1, green: dich", transform=ax.transAxes, va="bottom", fontsize=7,
        bbox=dict(boxstyle="round", fc="white", ec="#e4e3dc"))
ax.set_aspect("equal"); ax.set_xlabel("Y [mm] (Coordinate System 1, table)"); ax.set_ylabel("Z [mm]")
ax.set_title("FARO arm 2026-10-22: mounts in the table plane (dashed: lo fiber after the move)", loc="left", fontsize=10)
ax.grid(color="#e4e3dc", lw=0.6)
for s in ("top", "right"): ax.spines[s].set_visible(False)
fig.tight_layout(); fig.savefig(D / "layout.png", dpi=120); plt.close(fig)

fig, ax = plt.subplots(figsize=(6, 5))
for n, ls in (("Line 2", "-"), ("Line 3", "-"), ("Line 11", "--"), ("Line 10", "--")):
    g = G[n]; ax.plot([g["start.Y"], g["end.Y"]], [g["start.Z"], g["end.Z"]], ls, color="#2a78d6", lw=2)
for n in ("Point 1", "Point 4", "Point 7"):
    y, z = p(n); ax.plot(y, z, "x" if n == "Point 4" else "o", color="#1f1f1e", ms=8, mfc="none")
    off = {"Point 1": (-60, 8), "Point 4": (-10, 10), "Point 7": (8, -16)}[n]
    ax.annotate(f"{n}: {POINTS[n]}", (y, z), xytext=off, textcoords="offset points", fontsize=8)
ax.set_xlim(p("Point 1")[0] - 15, p("Point 7")[0] + 15); ax.set_ylim(p("Point 1")[1] - 20, p("Point 1")[1] + 8)
ax.set_aspect("equal"); ax.set_xlabel("Y [mm]"); ax.set_ylabel("Z [mm]")
ax.set_title(f"lo fiber corner: move ({move[0]:+.3f}, {move[1]:+.3f}) mm, target +7.85 Y\n"
             f"mount rotation {rot['Line 2 -> Line 11']:+.2f} / {rot['Line 3 -> Line 10']:+.2f} deg (two edges)", loc="left", fontsize=9)
ax.grid(color="#e4e3dc", lw=0.6)
for s in ("top", "right"): ax.spines[s].set_visible(False)
fig.tight_layout(); fig.savefig(D / "fiber_move.png", dpi=120); plt.close(fig)
print(json.dumps({k: summary[k] for k in ("hole_spacing_1_2", "hole_spacing_1_3", "fiber_move_YZ", "fiber_move_norm",
                                          "target_move_Y", "residual_vs_target_YZ", "mount_rotation_deg", "angle_1_deg")}, indent=1))
