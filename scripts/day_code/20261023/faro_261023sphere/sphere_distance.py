"""Sphere in its original position vs the hole of the 45 deg holed mirror (FARO, CAM2 'DMS board 261023sphere.fcdx',
saved 15:30 CEST). Hole mir: Plane 6 (mirror face) + Single Point Circle 4 (hole, 15:27-15:28); sphere: Plane 7 +
Circle 5 (rim, 15:29). Coordinate System 1 (same frame as the 23 Oct moves). The intermediate focus is taken at the hole
centre (operator: the focus is very close to it). Vertex = rim centre + sag along the axis, sag from the rim radius and
RoC 862.4 mm (test report 862 +- 4 mm), assuming the rim circle lies on the optical surface edge.
Target: vertex 603.91 mm from the intermediate focus (final design, 20261021 section 2.9).
Writes sphere_distance.json and sphere_distance.png.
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
nn = lambda g: np.array([g["normal.I"], g["normal.J"], g["normal.K"]])
hole, hole_n = c3(G["Single Point Circle 4"]), nn(G["Plane 6"])
rim, axis, r = c3(G["Circle 5"]), nn(G["Plane 7"]), G["Circle 5"]["diameter"] / 2
axis = axis / np.linalg.norm(axis)
axis = axis if axis @ (hole - rim) > 0 else -axis                         # sphere axis pointing towards the hole
sag = ROC - math.sqrt(ROC ** 2 - r ** 2)
vertex = rim - sag * axis                                                  # concave: vertex behind the rim plane
v = vertex - hole
d_vertex, d_rim = float(np.linalg.norm(v)), float(np.linalg.norm(rim - hole))
along = float((hole - vertex) @ axis)                                      # hole distance along the sphere axis
lateral = (hole - vertex) - along * axis
res = {
    "hole_centre_XYZ": hole.tolist(), "hole_diameter": G["Single Point Circle 4"]["diameter"],
    "holed_mirror_normal": hole_n.tolist(), "holed_mirror_angle_to_table_normal_deg": math.degrees(math.acos(abs(hole_n[0]))),
    "sphere_rim_centre_XYZ": rim.tolist(), "sphere_rim_diameter": 2 * r, "sphere_axis_towards_hole": axis.tolist(),
    "sag_at_rim_mm": sag, "sphere_vertex_XYZ": vertex.tolist(),
    "distance_hole_to_rim_centre_mm": d_rim, "distance_hole_to_vertex_mm": d_vertex,
    "hole_along_sphere_axis_mm": along, "hole_off_sphere_axis_mm": lateral.tolist(),
    "angle_hole_line_vs_sphere_axis_deg": math.degrees(math.acos(min(1.0, along / d_vertex))),
    "target_vertex_distance_mm": TARGET, "move_towards_hole_mm": d_vertex - TARGET,
    "vertex_target_XYZ": (hole + TARGET * v / d_vertex).tolist(),
}
(D / "sphere_distance.json").write_text(json.dumps(res, indent=1))
for k, x in res.items():
    print(k, np.round(x, 3))

fig, ax = plt.subplots(figsize=(8, 3.6))
ax.plot(hole[2], hole[1], "o", color="#eb6834", label=f"hole centre (Z {hole[2]:.1f})")
ax.plot([rim[2]] * 2, [rim[1] - r, rim[1] + r], color="#2a78d6", lw=3, label=f"sphere rim (Z {rim[2]:.1f}, dia {2 * r:.1f})")
ax.plot(vertex[2], vertex[1], "s", color="#2a78d6", label=f"vertex (rim + sag {sag:.2f})")
tz = hole[2] + TARGET * v[2] / d_vertex
ax.plot([tz] * 2, [rim[1] - r, rim[1] + r], "--", color="#1f1f1e", lw=2, label=f"target vertex ({TARGET:.1f} from the hole)")
ax.annotate("", xy=(vertex[2], hole[1] - 70), xytext=(hole[2], hole[1] - 70), arrowprops=dict(arrowstyle="<->", color="#6b6a63"))
ax.text((hole[2] + vertex[2]) / 2, hole[1] - 66, f"{d_vertex:.1f} mm hole -> vertex", ha="center", fontsize=8, color="#6b6a63")
ax.set_xlabel("Z [mm]"); ax.set_ylabel("Y [mm]"); ax.grid(color="#e4e3dc", lw=0.6); ax.set_ylim(hole[1] - 90, hole[1] + 75)
ax.legend(frameon=False, fontsize=7, loc="upper left", ncol=2)
for s_ in ("top", "right"): ax.spines[s_].set_visible(False)
ax.set_title(f"sphere, original position: move {d_vertex - TARGET:.1f} mm towards the hole for {TARGET:.1f} mm", loc="left", fontsize=9)
fig.tight_layout(); fig.savefig(D / "sphere_distance.png", dpi=120)
