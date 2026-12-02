"""REF fiber mount: split the +7.85 mm Y move (same as the LO fiber) on the two directions of the mount base.

FARO, CAM2 'DMS board 261023fiberref.fcdx' saved 14:47 CEST, four sides of the base measured 14:40-14:42 as planar lines,
re-projected on Plane 1 (table) by the operator (the 14:43 save had them on Plane 5, the flat face: copy in v1443/).
Sides: Line 24 and Line 26 parallel (direction a), Line 25 and Line 27 parallel (direction b), Coordinate System 1.
Writes ref_fiber_split.json and ref_fiber_split.png.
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
TARGET = np.array([7.85, 0.0])                                   # (dY, dZ)


def line(n):
    g = G[n]
    s = np.array([[g["start.Y"], g["start.Z"]], [g["end.Y"], g["end.Z"]]])
    u = np.array([g["axis.J"], g["axis.K"]]); return s, u / np.linalg.norm(u)


def mean_dir(names):
    us = [line(n)[1] for n in names]
    us = [u if u @ us[0] > 0 else -u for u in us]
    m = np.mean(us, axis=0); return m / np.linalg.norm(m)


a = mean_dir(["Line 24", "Line 26"]); b = mean_dir(["Line 25", "Line 27"])
a = a if a[0] > 0 else -a                                        # a: towards +Y (the Line 27 end of the base)
b = b if b[1] > 0 else -b                                        # b: towards +Z (the Line 24 side of the base)
mid = lambda n: line(n)[0].mean(axis=0)
B = np.array([a, b]).T
ca, cb = np.linalg.solve(B, TARGET)                              # exact also if the sides are not perpendicular
res = {
    "target_YZ": TARGET.tolist(),
    "dir_a_YZ (Line 24/26, towards the Line 27 end)": a.tolist(), "dir_b_YZ (Line 25/27, towards the Line 24 side)": b.tolist(),
    "angle_a_from_Y_deg": math.degrees(math.atan2(a[1], a[0])), "angle_b_from_Z_deg": math.degrees(math.atan2(-b[0], b[1])),
    "angle_between_sides_deg": math.degrees(math.acos(abs(a @ b))),
    "move_along_a_mm": float(ca), "move_along_b_mm": float(cb),
    "side_angles_deg": {n: math.degrees(math.atan2(*line(n)[1][::-1])) for n in ("Line 24", "Line 25", "Line 26", "Line 27")},
    "side_midpoints_YZ": {n: mid(n).tolist() for n in ("Line 24", "Line 25", "Line 26", "Line 27")},
}
(D / "ref_fiber_split.json").write_text(json.dumps(res, indent=1))
for k, v in res.items():
    print(k, np.round(v, 3) if not isinstance(v, dict) else {x: np.round(y, 3).tolist() for x, y in v.items()})

fig, ax = plt.subplots(figsize=(6.4, 5.2))
for n, col in (("Line 24", "#2a78d6"), ("Line 26", "#2a78d6"), ("Line 25", "#eb6834"), ("Line 27", "#eb6834")):
    s = line(n)[0]; ax.plot(s[:, 0], s[:, 1], color=col, lw=2.5); ax.text(*mid(n), " " + n, fontsize=8, color=col)
c = np.mean([mid(n) for n in ("Line 24", "Line 25", "Line 26", "Line 27")], axis=0)
k = 4.0                                                          # arrow scale for readability
ar = dict(head_width=1.6, length_includes_head=True)
ax.arrow(*c, *(k * TARGET), color="#1f1f1e", **ar)
ax.arrow(*c, *(k * ca * a), color="#2a78d6", **ar); ax.arrow(*(c + k * ca * a), *(k * cb * b), color="#eb6834", **ar)
ax.text(*(c + k * TARGET), f"  +{TARGET[0]:.2f} Y", fontsize=8)
ax.text(*(c + k * ca * a / 2 + [0, -5]), f"a: {ca:+.2f}", fontsize=8, color="#2a78d6", ha="center", va="top")
ax.text(*(c + k * ca * a + k * cb * b / 2), f"  b: {cb:+.2f}", fontsize=8, color="#eb6834")
ax.set_aspect("equal"); ax.set_xlabel("Y [mm]"); ax.set_ylabel("Z [mm]"); ax.grid(color="#e4e3dc", lw=0.6)
for s_ in ("top", "right"): ax.spines[s_].set_visible(False)
ax.set_title("REF fiber base (table plane): +7.85 mm Y split on the base sides (arrows x4)", loc="left", fontsize=9)
fig.tight_layout(); fig.savefig(D / "ref_fiber_split.png", dpi=120)
