"""Check of the flat-mirror move (FARO, CAM2 'DMS board 261023fltmir.fcdx' saved 12:43 CEST).

Before: Circle 3 (rim) + Plane 4 (face) [re-measured, values differ from the 12:27 save], mount edges Line 16-19;
after: Circle 4 + Plane 5, mount edges Line 20-23. Target: +15.69 mm along OAP2 -> flat = (dY, dZ) = (+7.845, +13.588),
orientation unchanged. Moves are split on the mount axes (along the face, towards +Y; backwards along the normal).
Frame check: a 22/23 Oct line (Line 2) compared with the 11:52 file. Writes flat_move_summary.json, flat_move_check.png.
"""
import json
import math
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

D = Path(__file__).resolve().parent
G = {k.replace(" - Actual", ""): v["geometry"] for k, v in json.loads((D / "v1243" / "features.json").read_text()).items()}
G1227 = {k.replace(" - Actual", ""): v["geometry"] for k, v in json.loads((D / "features.json").read_text()).items()}
G1152 = {k.replace(" - Actual", ""): v["geometry"] for k, v in json.loads((D.parent / "faro_261023" / "features.json").read_text()).items()}
TARGET = np.array([7.845, 15.69 * math.sqrt(3) / 2])
c3 = lambda g: np.array([g["center.X"], g["center.Y"], g["center.Z"]])
nn = lambda g: np.array([g["normal.I"], g["normal.J"], g["normal.K"]])
pre, post = c3(G["Circle 3"]), c3(G["Circle 4"])
npre, npost = nn(G["Plane 4"]), nn(G["Plane 5"])
f_dir = np.array([-npre[2], npre[1]]); f_dir /= np.linalg.norm(f_dir)          # along the face, towards +Y (Y, Z)
if f_dir[0] < 0:
    f_dir = -f_dir
b_dir = -npre[1:] / np.linalg.norm(npre[1:])                                  # backwards along the normal (Y, Z)
split = lambda v: (float(v @ f_dir), float(v @ b_dir))


def line(n):
    g = G[n]; p = np.array([(g["start.Y"] + g["end.Y"]) / 2, (g["start.Z"] + g["end.Z"]) / 2])
    u = np.array([g["axis.J"], g["axis.K"]]); return p, u / np.linalg.norm(u)


def centre(names):
    """Centre of a rectangle from its four sides: intersection of the two mid-lines."""
    L = [line(n) for n in names]
    def par(a, b):
        u = a[1] if a[1] @ b[1] > 0 else a[1]
        return (a[0] + b[0]) / 2, (a[1] + (b[1] if a[1] @ b[1] > 0 else -b[1])) / 2
    # pair the sides by direction
    ang = [abs(l[1][0]) for l in L]
    order = np.argsort(ang); sA, sB = [L[i] for i in order[:2]], [L[i] for i in order[2:]]
    (p, u), (q, v) = par(*sA), par(*sB)
    t = np.linalg.solve(np.array([u, -v]).T, q - p)
    return p + t[0] * u, [math.degrees(math.atan2(*(l[1] if l[1][1] >= 0 else -l[1]))) for l in L]


m_pre, a_pre = centre(["Line 16", "Line 17", "Line 18", "Line 19"])
m_post, a_post = centre(["Line 20", "Line 21", "Line 22", "Line 23"])
mv_c = (post - pre)[1:]; mv_m = m_post - m_pre
az = lambda v: math.degrees(math.atan2(v[1], v[2]))
res = {
    "rim_before_XYZ": pre.tolist(), "rim_after_XYZ": post.tolist(), "rim_move_XYZ": (post - pre).tolist(),
    "rim_before_1227_XYZ": c3(G1227["Circle 3"]).tolist(), "rim_before_remeasure_diff_XYZ": (pre - c3(G1227["Circle 3"])).tolist(),
    "face_angle_1227_vs_1243_deg": [math.degrees(G1227["Angle 3"]["angleValue"]), math.degrees(G["Angle 3"]["angleValue"])],
    "mount_centre_before_YZ": m_pre.tolist(), "mount_centre_after_YZ": m_post.tolist(), "mount_move_YZ": mv_m.tolist(),
    "target_YZ": TARGET.tolist(), "rim_residual_YZ": (mv_c - TARGET).tolist(), "mount_residual_YZ": (mv_m - TARGET).tolist(),
    "split_axes": "(along the face towards +Y, backwards along the normal)",
    "target_split": split(TARGET), "rim_move_split": split(mv_c), "mount_move_split": split(mv_m),
    "rim_residual_split": split(mv_c - TARGET), "mount_residual_split": split(mv_m - TARGET),
    "face_in_plane_rotation_deg": az(npost) - az(npre), "face_tilt_change_deg": math.degrees(math.asin(npost[0]) - math.asin(npre[0])),
    "mount_edge_angles_before_after": [a_pre, a_post],
    "frame_check_Line2_start_1152_vs_1243": [[G1152["Line 2"]["start.Y"], G1152["Line 2"]["start.Z"]], [G["Line 2"]["start.Y"], G["Line 2"]["start.Z"]]],
    "correction_YZ": (TARGET - mv_c).tolist(), "correction_split": split(TARGET - mv_c),
}
(D / "flat_move_summary.json").write_text(json.dumps(res, indent=1))
for k in ("rim_move_XYZ", "mount_move_YZ", "target_YZ", "rim_residual_YZ", "mount_residual_YZ", "target_split", "rim_move_split",
          "mount_move_split", "rim_residual_split", "correction_YZ", "correction_split", "face_in_plane_rotation_deg", "face_tilt_change_deg",
          "rim_before_remeasure_diff_XYZ", "face_angle_1227_vs_1243_deg", "frame_check_Line2_start_1152_vs_1243"):
    print(k, np.round(res[k], 3) if not isinstance(res[k], str) else res[k])

fig, ax = plt.subplots(1, 2, figsize=(11, 4.6))
for names, col, ls in ((["Line 16", "Line 17", "Line 18", "Line 19"], "#2a78d6", "-"), (["Line 20", "Line 21", "Line 22", "Line 23"], "#eb6834", "--")):
    for n in names:
        g = G[n]; ax[0].plot([g["start.Y"], g["end.Y"]], [g["start.Z"], g["end.Z"]], ls, color=col, lw=2)
for p_, n_, col, lab in ((pre, npre, "#2a78d6", "rim before"), (post, npost, "#eb6834", "rim after")):
    ax[0].plot(p_[1], p_[2], "o", color=col, ms=7, label=f"{lab} ({p_[1]:.2f}, {p_[2]:.2f})")
    t_ = np.array([-n_[2], n_[1]]) / np.linalg.norm(n_[1:])
    ax[0].plot([p_[1] - 10.8 * t_[0], p_[1] + 10.8 * t_[0]], [p_[2] - 10.8 * t_[1], p_[2] + 10.8 * t_[1]], color=col, lw=3, alpha=0.5)
tg = pre[1:] + TARGET
ax[0].plot(*tg, "x", color="#1f1f1e", ms=10, mew=2, label=f"target ({tg[0]:.2f}, {tg[1]:.2f})")
ax[0].set_aspect("equal"); ax[0].set_xlabel("Y [mm]"); ax[0].set_ylabel("Z [mm]"); ax[0].legend(frameon=False, fontsize=7, loc="lower left")
ax[0].set_title("flat: mount edges (solid before, dashed after)", loc="left", fontsize=9)
lab = ["along face (+Y)", "backwards along normal"]; x = np.arange(2); w = 0.26
for i, (k, col) in enumerate((("target_split", "#6b6a63"), ("rim_move_split", "#eb6834"), ("mount_move_split", "#2a78d6"))):
    vals = res[k]; ax[1].bar(x + (i - 1) * w, vals, w, color=col, label=k.replace("_split", "").replace("_", " "))
    for j in range(2):
        ax[1].text(x[j] + (i - 1) * w, vals[j] + 0.2, f"{vals[j]:.2f}", ha="center", fontsize=8)
ax[1].set_xticks(x, lab); ax[1].set_ylabel("mm"); ax[1].legend(frameon=False, fontsize=8)
ax[1].set_title("move on the mount axes: target vs measured", loc="left", fontsize=9)
for a_ in ax:
    a_.grid(color="#e4e3dc", lw=0.6)
    for s in ("top", "right"): a_.spines[s].set_visible(False)
fig.tight_layout(); fig.savefig(D / "flat_move_check.png", dpi=120)
