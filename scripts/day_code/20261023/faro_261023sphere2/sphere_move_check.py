"""Sphere moved towards the hole (FARO, CAM2 'DMS board 261023sphere2.fcdx' saved 15:43; re-measured in place at 15:47 and, after the tip/tilt, 15:51 CEST): before = Plane 7 +
Circle 5 (15:29), after = Plane 8 + Circle 6 (15:42), hole = Single Point Circle 4 (15:28), Coordinate System 1.
Vertex = rim centre + sag (RoC 862.4 mm) behind the rim plane, as in ../faro_261023sphere/sphere_distance.py.
Target: vertex 603.91 mm from the hole (intermediate focus). Writes sphere_move_check.json and sphere_move_check.png.
"""
import json
import math
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

D = Path(__file__).resolve().parent
G = {k.replace(" - Actual", ""): v["geometry"] for k, v in json.loads((D / "features.json").read_text()).items()}
ROC, TARGET = 862.4, 603.91
c3 = lambda g: np.array([g["center.X"], g["center.Y"], g["center.Z"]])
nn = lambda g: np.array([g["normal.I"], g["normal.J"], g["normal.K"]]) / np.linalg.norm([g["normal.I"], g["normal.J"], g["normal.K"]])
hole = c3(G["Single Point Circle 4"])


def state(circle, plane):
    rim, ax, r = c3(G[circle]), nn(G[plane]), G[circle]["diameter"] / 2
    ax = ax if ax @ (hole - rim) > 0 else -ax
    sag = ROC - math.sqrt(ROC ** 2 - r ** 2); vtx = rim - sag * ax
    along = float((hole - vtx) @ ax); lat = (hole - vtx) - along * ax
    return {"rim_XYZ": rim.tolist(), "rim_dia": 2 * r, "axis": ax.tolist(), "vertex_XYZ": vtx.tolist(),
            "hole_to_vertex_mm": float(np.linalg.norm(hole - vtx)), "hole_along_axis_mm": along,
            "hole_off_axis_XY_mm": lat[:2].tolist(), "axis_tilt_from_Z_XY_deg": [math.degrees(math.asin(-ax[0])), math.degrees(math.asin(-ax[1]))]}


b, a = state("Circle 5", "Plane 7"), state("Circle 6", "Plane 8")
res = {"before": b, "after": a, "vertex_move_XYZ": (np.array(a["vertex_XYZ"]) - np.array(b["vertex_XYZ"])).tolist(),
       "target_hole_to_vertex_mm": TARGET, "residual_mm (after - target, + = still too far)": a["hole_to_vertex_mm"] - TARGET,
       "axis_change_deg": math.degrees(math.acos(min(1.0, float(np.dot(a["axis"], b["axis"])))))}
(D / "sphere_move_check.json").write_text(json.dumps(res, indent=1))
for st in ("before", "after"):
    print(st, {k: np.round(v, 3).tolist() for k, v in res[st].items()})
for k in list(res)[2:]:
    print(k, np.round(res[k], 3))

fig, ax = plt.subplots(figsize=(8, 3.6))
ax.plot(hole[2], hole[1], "o", color="#eb6834", label=f"hole centre (Z {hole[2]:.1f})")
for st, col, ls in ((b, "#2a78d6", "-"), (a, "#eb6834", "--")):
    rim, r = st["rim_XYZ"], st["rim_dia"] / 2
    ax.plot([rim[2]] * 2, [rim[1] - r, rim[1] + r], ls, color=col, lw=3,
            label=f"{'before' if st is b else 'after'}: vertex {st['hole_to_vertex_mm']:.2f} mm from the hole")
sag = ROC - math.sqrt(ROC ** 2 - (a["rim_dia"] / 2) ** 2)                 # lines are rim planes: target drawn as rim plane too
tz = hole[2] + TARGET - sag
ax.axvline(tz, color="#1f1f1e", lw=1, ls=":", label=f"target rim plane (vertex {TARGET:.2f} mm from the hole)")
ax.set_xlim(hole[2] - 20, b["rim_XYZ"][2] + 20); ax.set_xlabel("Z [mm]"); ax.set_ylabel("Y [mm]"); ax.grid(color="#e4e3dc", lw=0.6); ax.set_ylim(hole[1] - 90, hole[1] + 80)
ax.legend(frameon=False, fontsize=7, loc="upper left")
for s_ in ("top", "right"): ax.spines[s_].set_visible(False)
ax.set_title(f"sphere moved: residual {res['residual_mm (after - target, + = still too far)']:+.2f} mm vs the target", loc="left", fontsize=9)
fig.tight_layout(); fig.savefig(D / "sphere_move_check.png", dpi=120)
