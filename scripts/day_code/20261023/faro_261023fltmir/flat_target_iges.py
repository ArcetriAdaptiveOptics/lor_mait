"""IGES file (lines only) with the flat mirror outline now (green) and at the target (red), in Coordinate System 1 (mm).

Now = Circle 3 / Plane 4 of 'DMS board 261023fltmir.fcdx' (FARO, 12:17-12:18 CEST); target = now + 15.69 mm along the
OAP2 -> flat direction of the final design = (dX, dY, dZ) = (0, +7.845, +13.588), same orientation.
Drawn for each: the rim circle (72 segments), a cross through the centre in the mirror plane, the normal (15 mm);
plus the move vector (blue). Import in CAM2 as CAD with Coordinate System 1 active: the green outline must fall on
the real mirror before the red one is used as target. Writes flat_target.igs and flat_target.json.
"""
import datetime as dt
import json
from pathlib import Path

import numpy as np

D = Path(__file__).resolve().parent
G = {k.replace(" - Actual", ""): v["geometry"] for k, v in json.loads((D / "features.json").read_text()).items()}
c = G["Circle 3"]; p = G["Plane 4"]
centre = np.array([c["center.X"], c["center.Y"], c["center.Z"]])
normal = np.array([p["normal.I"], p["normal.J"], p["normal.K"]]); normal /= np.linalg.norm(normal)
radius = c["diameter"] / 2
move = np.array([0.0, 15.69 * 0.5, 15.69 * np.sqrt(3) / 2])
target = centre + move
u = np.cross(normal, [1.0, 0, 0]); u /= np.linalg.norm(u)      # in the mirror plane, ~ table plane direction
v = np.cross(normal, u)                                        # in the mirror plane, ~ height


def outline(cen):
    segs = []
    t = np.linspace(0, 2 * np.pi, 73)
    pts = [cen + radius * (np.cos(a) * u + np.sin(a) * v) for a in t]
    segs += [(pts[i], pts[i + 1]) for i in range(72)]
    segs += [(cen - radius * u, cen + radius * u), (cen - radius * v, cen + radius * v), (cen, cen + 15 * normal)]
    return segs


entities = [(s, 3) for s in outline(centre)] + [(s, 2) for s in outline(target)] + [((centre, target), 4)]

# ---------------------------------------------------------------- IGES writer (entity 110 = line)
def fmt(x):
    return f"{x:.6f}"


S = ["Flat mirror now (green) and target (red); Coordinate System 1; mm", "relay_align 2026-10-23"]
now = dt.datetime.now().strftime("%Y%m%d.%H%M%S")
gparams = ["1H,", "1H;", "13Hflat_target", "15Hflat_target.igs", "10Hrelay_align", "3H1.0", "32", "38", "6", "308", "15",
           "13Hflat_target", "1.0", "2", "2HMM", "1", "0.01", f"15H{now}", "0.001", "2000.0", "5Hlabot", "5HINAF",
           "11", "0", f"15H{now}"]


def wrap(tokens, width):
    """Join tokens with ',' ending with ';', breaking lines only after a delimiter."""
    lines, cur = [], ""
    for i, tok in enumerate(tokens):
        piece = tok + (";" if i == len(tokens) - 1 else ",")
        if len(cur) + len(piece) > width:
            lines.append(cur); cur = ""
        cur += piece
    lines.append(cur)
    return lines


Glines = wrap(gparams, 72)
Dlines, Plines = [], []
for k, ((a, b), color) in enumerate(entities):
    de = 2 * k + 1
    chunks = wrap(["110"] + [fmt(x) for x in (*a, *b)], 64)
    pstart = len(Plines) + 1
    for ch in chunks:
        Plines.append(f"{ch:<64}{de:>8}P{len(Plines) + 1:>7}")
    Dlines.append(f"{110:>8}{pstart:>8}{0:>8}{1:>8}{0:>8}{0:>8}{0:>8}{0:>8}{'00000000':>8}D{de:>7}")
    Dlines.append(f"{110:>8}{0:>8}{color:>8}{len(chunks):>8}{0:>8}{'':>8}{'':>8}{'':>8}{0:>8}D{de + 1:>7}")
out = [f"{s:<72}S{i + 1:>7}" for i, s in enumerate(S)]
out += [f"{g:<72}G{i + 1:>7}" for i, g in enumerate(Glines)]
out += Dlines + Plines
out.append(f"S{len(S):>7}G{len(Glines):>7}D{len(Dlines):>7}P{len(Plines):>7}{'':>40}T{1:>7}")
(D / "flat_target.igs").write_text("\n".join(out) + "\n")
info = {"centre_now_XYZ": centre.tolist(), "centre_target_XYZ": target.tolist(), "move_XYZ": move.tolist(),
        "normal": normal.tolist(), "rim_diameter": c["diameter"],
        "angle_face_to_Y_deg": float(np.degrees(G["Angle 3"]["angleValue"])),
        "split_on_mount_axes_mm": {"along_front_normal (negative = backwards)": float(move @ normal),
                                   "along_face_towards_+Y": float(move[1:] @ (np.array([-normal[2], normal[1]]) / np.linalg.norm(normal[1:])))}}
(D / "flat_target.json").write_text(json.dumps(info, indent=1))
print(json.dumps(info, indent=1)); print("IGES lines:", len(out), "entities:", len(entities))
