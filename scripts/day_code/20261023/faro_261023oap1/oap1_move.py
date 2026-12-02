"""OAP1 mount base before / after the +7.86 mm Y shift (FARO, CAM2 'DMS board 261023oap1.fcdx' saved 12:15 with the
lines projected on the table plane). Four sides of the base, planar lines in the table plane (Coordinate System 1):
before = Line 4 (left), Line 5 (top), Line 6 (bottom), Line 7 (right); after = Line 13, 12, 14, 15.
Centre = intersection of the two mid-lines (average of opposite sides); rotation from the edge directions.
Writes oap1_summary.json and oap1_move.png.
"""
import json
import math
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

D = Path(__file__).resolve().parent
G = {k.replace(" - Actual", ""): v["geometry"] for k, v in json.loads((D / "v2" / "features.json").read_text()).items()}
SIDES = {"before": {"left": "Line 4", "top": "Line 5", "bottom": "Line 6", "right": "Line 7"},
         "after": {"left": "Line 13", "top": "Line 12", "bottom": "Line 14", "right": "Line 15"}}
TARGET_Y = 7.85


def line(n):
    g = G[n]
    p = np.array([(g["start.Y"] + g["end.Y"]) / 2, (g["start.Z"] + g["end.Z"]) / 2])
    u = np.array([g["axis.J"], g["axis.K"]]); u /= np.linalg.norm(u)
    return p, u, np.array([[g["start.Y"], g["start.Z"]], [g["end.Y"], g["end.Z"]]])


def cross(a, b):
    (p, u, _), (q, v, _) = a, b
    t = np.linalg.solve(np.array([u, -v]).T, q - p)
    return p + t[0] * u


def mid(a, b):
    """Mid-line between two (anti)parallel edges: point midway, average direction."""
    (p, u, s1), (q, v, s2) = a, b
    if u @ v < 0:
        v = -v
    w = (u + v) / np.linalg.norm(u + v)
    return (p + q) / 2, w, None


res = {}
for state, s in SIDES.items():
    L = {k: line(n) for k, n in s.items()}
    corners = {"top-left": cross(L["top"], L["left"]), "top-right": cross(L["top"], L["right"]),
               "bottom-left": cross(L["bottom"], L["left"]), "bottom-right": cross(L["bottom"], L["right"])}
    centre = cross(mid(L["left"], L["right"]), mid(L["top"], L["bottom"]))
    ang = {k: math.degrees(math.atan2(*(L[k][1] if L[k][1][0] >= 0 else -L[k][1]))) for k in L}    # from +Z (vertical sides ~0, horizontal ~90)
    res[state] = {"lines": s, "centre_YZ": centre.tolist(), "corners_YZ": {k: v.tolist() for k, v in corners.items()},
                  "width_Y": float(abs((L["right"][0] - L["left"][0])[0])), "height_Z": float(abs((L["top"][0] - L["bottom"][0])[1])),
                  "edge_angle_deg": ang}
b, a = res["before"], res["after"]
move = np.array(a["centre_YZ"]) - np.array(b["centre_YZ"])
rot = {k: a["edge_angle_deg"][k] - b["edge_angle_deg"][k] for k in ("left", "right", "top", "bottom")}
res["move_YZ"] = move.tolist(); res["residual_vs_target_YZ"] = [move[0] - TARGET_Y, move[1]]
res["corner_moves_YZ"] = {k: (np.array(a["corners_YZ"][k]) - np.array(b["corners_YZ"][k])).tolist() for k in a["corners_YZ"]}
res["rotation_deg"] = rot; res["rotation_mean_deg"] = float(np.mean(list(rot.values())))
(D / "oap1_summary.json").write_text(json.dumps(res, indent=1))
print(json.dumps({k: res[k] for k in ("move_YZ", "residual_vs_target_YZ", "corner_moves_YZ", "rotation_deg", "rotation_mean_deg")}, indent=1))
print("before: centre", np.round(b["centre_YZ"], 3), "size", round(b["width_Y"], 3), "x", round(b["height_Z"], 3))
print("after : centre", np.round(a["centre_YZ"], 3), "size", round(a["width_Y"], 3), "x", round(a["height_Z"], 3))

fig, ax = plt.subplots(1, 2, figsize=(11, 4.6))
for state, col in (("before", "#2a78d6"), ("after", "#eb6834")):
    for k, n in SIDES[state].items():
        seg = line(n)[2]
        ax[0].plot(seg[:, 0], seg[:, 1], color=col, lw=2, ls="-" if state == "before" else "--")
    cy, cz = res[state]["centre_YZ"]
    ax[0].plot(cy, cz, "o", color=col, ms=7, label=f"{state}: centre ({cy:.2f}, {cz:.2f})")
tc = np.array(b["centre_YZ"]) + [TARGET_Y, 0]
ax[0].plot(*tc, "x", color="#1f1f1e", ms=9, label="target: before + 7.85 Y")
ax[0].set_aspect("equal"); ax[0].set_xlabel("Y [mm]"); ax[0].set_ylabel("Z [mm]")
ax[0].legend(frameon=False, fontsize=7, loc="center"); ax[0].set_title("OAP1 mount base, four sides (solid before, dashed after)", loc="left", fontsize=9)
k = list(res["corner_moves_YZ"]); mv = np.array([res["corner_moves_YZ"][x] for x in k])
x = np.arange(len(k))
ax[1].bar(x - 0.2, mv[:, 0], 0.38, color="#2a78d6", label="dY")
ax[1].bar(x + 0.2, mv[:, 1], 0.38, color="#eb6834", label="dZ")
ax[1].axhline(TARGET_Y, color="#6b6a63", ls="--", lw=1); ax[1].text(-0.4, TARGET_Y + 0.15, "target dY 7.85", fontsize=8, color="#6b6a63")
for i in range(len(k)):
    ax[1].text(x[i] - 0.2, mv[i, 0] + 0.1, f"{mv[i, 0]:.3f}", ha="center", fontsize=7)
    ax[1].text(x[i] + 0.2, mv[i, 1] + 0.1, f"{mv[i, 1]:+.3f}", ha="center", fontsize=7)
ax[1].set_xticks(x, k, fontsize=8); ax[1].set_ylabel("mm"); ax[1].legend(frameon=False, fontsize=8, loc="center right")
ax[1].set_title(f"corner moves; mean rotation {res['rotation_mean_deg']:+.3f} deg", loc="left", fontsize=9)
for a_ in ax:
    a_.grid(color="#e4e3dc", lw=0.6)
    for s_ in ("top", "right"): a_.spines[s_].set_visible(False)
fig.tight_layout(); fig.savefig(D / "oap1_move.png", dpi=120)
