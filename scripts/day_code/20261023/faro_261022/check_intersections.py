"""Check: corners computed from the measured planar lines vs the intersection points created in CAM2."""
import json
from pathlib import Path
import numpy as np

D = Path(__file__).resolve().parent
G = {k.replace(" - Actual", ""): v["geometry"] for k, v in json.loads((D / "features.json").read_text()).items()}


def line(n):
    g = G[n]
    return np.array([g["start.Y"], g["start.Z"]]), np.array([g["axis.J"], g["axis.K"]])


def corner(a, b):
    (p, u), (q, v) = line(a), line(b)
    t = np.linalg.solve(np.array([u, -v]).T, q - p)
    return p + t[0] * u


for a, b, pt in (("Line 2", "Line 3", "Point 1"), ("Line 4", "Line 5", "Point 2"), ("Line 6", "Line 7", "Point 3"),
                 ("Line 2", "Line 9", "Point 5"), ("Line 11", "Line 10", "Point 7")):
    mine = corner(a, b)
    cam = np.array([G[pt]["center.Y"], G[pt]["center.Z"]])
    print(f"{a} x {b}: computed ({mine[0]:.4f}, {mine[1]:.4f})  CAM2 {pt} ({cam[0]:.4f}, {cam[1]:.4f})  "
          f"difference {np.hypot(*(mine - cam)) * 1000:.2f} um")
