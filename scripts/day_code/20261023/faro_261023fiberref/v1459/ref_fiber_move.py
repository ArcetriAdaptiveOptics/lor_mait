"""REF fiber mount base before / after the move (FARO, CAM2 'DMS board 261023fiberref.fcdx' saved 14:59 CEST).
Planar lines on Plane 1 (table), Coordinate System 1: before = Line 24, 25, 26, 27 (14:40-14:42); after = Line 28, 29,
30, 31 (14:57), same sides in the same order. Target: +7.85 mm in Y, no rotation (split +6.95 a / +3.64 b, see
ref_fiber_split.py). Centre = intersection of the two mid-lines; rotation from the edge directions.
Writes ref_fiber_move.json and ref_fiber_move.png.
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
SIDES = {"before": ["Line 24", "Line 25", "Line 26", "Line 27"], "after": ["Line 28", "Line 29", "Line 30", "Line 31"]}
TARGET = np.array([7.85, 0.0])
a = np.array([0.886, -0.464]); a /= np.linalg.norm(a); b = np.array([-a[1], a[0]])      # base directions (section 9)


def line(n):
    g = G[n]; s = np.array([[g["start.Y"], g["start.Z"]], [g["end.Y"], g["end.Z"]]])
    u = np.array([g["axis.J"], g["axis.K"]]); return s.mean(axis=0), u / np.linalg.norm(u), s


def cross(l1, l2):
    t = np.linalg.solve(np.array([l1[1], -l2[1]]).T, l2[0] - l1[0]); return l1[0] + t[0] * l1[1]


def mid(l1, l2):
    v = l2[1] if l1[1] @ l2[1] > 0 else -l2[1]; w = l1[1] + v; return (l1[0] + l2[0]) / 2, w / np.linalg.norm(w), None


ang = lambda u: math.degrees(math.atan2(u[1], u[0])) % 180                      # direction angle in the YZ plane
res = {}
for st, names in SIDES.items():
    L = [line(n) for n in names]                                                # 0/2 = sides along a, 1/3 = along b
    res[st] = {"centre_YZ": cross(mid(L[0], L[2]), mid(L[1], L[3])).tolist(), "edge_angle_deg": [ang(l[1]) for l in L],
               "corners_YZ": [cross(L[i], L[(i + 1) % 4]).tolist() for i in range(4)]}
mv = np.array(res["after"]["centre_YZ"]) - np.array(res["before"]["centre_YZ"])
rot = [((x - y + 90) % 180) - 90 for x, y in zip(res["after"]["edge_angle_deg"], res["before"]["edge_angle_deg"])]
res.update({"move_YZ": mv.tolist(), "residual_YZ": (mv - TARGET).tolist(), "move_split_ab": [float(mv @ a), float(mv @ b)],
            "residual_split_ab": [float((mv - TARGET) @ a), float((mv - TARGET) @ b)],
            "rotation_per_side_deg": dict(zip(["24->28", "25->29", "26->30", "27->31"], rot)),
            "rotation_mean_deg": float(np.mean(rot)), "rotation_mean_without_27_31_deg": float(np.mean(rot[:3])),
            "corner_moves_YZ": [(np.array(p) - np.array(q)).tolist() for p, q in zip(res["after"]["corners_YZ"], res["before"]["corners_YZ"])]})
(D / "ref_fiber_move.json").write_text(json.dumps(res, indent=1))
for k in ("move_YZ", "residual_YZ", "move_split_ab", "residual_split_ab", "rotation_per_side_deg", "rotation_mean_deg",
          "rotation_mean_without_27_31_deg", "corner_moves_YZ"):
    print(k, np.round(list(res[k].values()) if isinstance(res[k], dict) else res[k], 3))

fig, ax = plt.subplots(figsize=(6.4, 5.2))
for st, col, ls in (("before", "#2a78d6", "-"), ("after", "#eb6834", "--")):
    for n in SIDES[st]:
        s = line(n)[2]; ax.plot(s[:, 0], s[:, 1], ls, color=col, lw=2)
    c = res[st]["centre_YZ"]; ax.plot(*c, "o", color=col, label=f"{st}: centre ({c[0]:.2f}, {c[1]:.2f})")
t = np.array(res["before"]["centre_YZ"]) + TARGET; ax.plot(*t, "x", color="#1f1f1e", ms=9, mew=2, label="target: before + 7.85 Y")
ax.set_aspect("equal"); ax.set_xlabel("Y [mm]"); ax.set_ylabel("Z [mm]"); ax.grid(color="#e4e3dc", lw=0.6)
ax.legend(frameon=False, fontsize=8, loc="lower left")
for s_ in ("top", "right"): ax.spines[s_].set_visible(False)
ax.set_title(f"REF fiber base: move ({mv[0]:+.2f}, {mv[1]:+.2f}) mm, rotation {res['rotation_mean_deg']:+.2f} deg",
             loc="left", fontsize=9)
fig.tight_layout(); fig.savefig(D / "ref_fiber_move.png", dpi=120)

# Per side: shift of each side along its own normal, measured at the midpoint of the side before the move
# (sides along a give the move along b, sides along b the move along a; a bad side shows up on its own).
per_side = {}
for nb, na in zip(SIDES["before"], SIDES["after"]):
    p, u, _ = line(nb); q, v, _ = line(na)
    nrm = np.array([-u[1], u[0]]); along = "b" if abs(u @ a) > 0.7 else "a"
    nrm = nrm if nrm @ (b if along == "b" else a) > 0 else -nrm
    t = np.linalg.solve(np.array([v, -nrm]).T, p - q)                          # after-line point on the normal through p
    per_side[f"{nb}->{na}"] = {"move_along": along, "shift_mm": float(((q + t[0] * v) - p) @ nrm)}
res["per_side_shift"] = per_side
# Line 31 is rotated by ~1 deg vs the other three sides (-0.095 deg): along a only Line 25 -> Line 29 is used.
ma, mb = per_side["Line 25->Line 29"]["shift_mm"], np.mean([per_side["Line 24->Line 28"]["shift_mm"], per_side["Line 26->Line 30"]["shift_mm"]])
res["move_ab_without_31"] = [float(ma), float(mb)]; res["move_YZ_without_31"] = (ma * a + mb * b).tolist()
res["correction_ab_without_31"] = [float(6.952 - ma), float(3.644 - mb)]
(D / "ref_fiber_move.json").write_text(json.dumps(res, indent=1))
for k, v in per_side.items():
    print(k, v["move_along"], round(v["shift_mm"], 3))
for k in ("move_ab_without_31", "move_YZ_without_31", "correction_ab_without_31"):
    print(k, np.round(res[k], 3))
