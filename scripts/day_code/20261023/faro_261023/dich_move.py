"""Dichroic / 45 deg mirror move from the FARO file of 2026-10-23 (CAM2 'DMS board 261023.fcdx').

Before the shift (11:48 CEST): Plane 2 (mirror face) + Circle 1 (mirror rim, centre); after (11:50): Plane 3 + Circle 2.
Coordinate System 1 = table (origin hole 1, Z to hole 2, X = table normal), rebuilt on 23 Oct from the re-measured
holes and table plane. Also: how much the frame changed from 22 Oct, from the 22 Oct features (not re-measured) that
CAM2 now expresses in the rebuilt frame. Writes dich_summary.json, dich_move.png.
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
G0 = {k.replace(" - Actual", ""): v["geometry"] for k, v in
      json.loads((D.parent / "faro_261022" / "features.json").read_text()).items()}
TARGET = np.array([0.0, 7.85, 0.0])                    # X (table normal), Y, Z [mm]


def c(g):
    return np.array([g["center.X"], g["center.Y"], g["center.Z"]])


def n(g):
    return np.array([g["normal.I"], g["normal.J"], g["normal.K"]])


pre, post = c(G["Circle 1"]), c(G["Circle 2"])
npre, npost = n(G["Plane 2"]), n(G["Plane 3"])
move = post - pre
az = lambda v: math.degrees(math.atan2(v[1], v[2]))         # direction of the normal in the table plane (from +Z)
el = lambda v: math.degrees(math.asin(np.clip(v[0], -1, 1)))  # out of the table plane
ang = math.degrees(math.acos(np.clip(npre @ npost, -1, 1)))
res = {"centre_pre": pre.tolist(), "centre_post": post.tolist(), "move_XYZ": move.tolist(),
       "residual_vs_target_XYZ": (move - TARGET).tolist(), "diameters": [G["Circle 1"]["diameter"], G["Circle 2"]["diameter"]],
       "normal_pre": npre.tolist(), "normal_post": npost.tolist(), "face_angle_change_deg": ang,
       "in_plane_rotation_deg": az(npost) - az(npre), "out_of_plane_tilt_change_deg": el(npost) - el(npre),
       "normal_azimuth_pre_deg": az(npre), "normal_elevation_pre_deg": el(npre), "angle_2_cam2_deg": math.degrees(G["Angle 2"]["angleValue"])}

# frame change 22 -> 23 Oct from features measured on 22 Oct and re-expressed in today's frame
old = ["Point 1", "Point 2", "Point 5", "Point 7"]
A = np.array([[G0[p]["center.Y"], G0[p]["center.Z"]] for p in old])
B = np.array([[G[p]["center.Y"], G[p]["center.Z"]] for p in old])
ca, cb = A.mean(0), B.mean(0)
U, _, Vt = np.linalg.svd((A - ca).T @ (B - cb))
Rm = (U @ Vt).T
if np.linalg.det(Rm) < 0:
    Vt[-1] *= -1; Rm = (U @ Vt).T
t = cb - Rm @ ca
resid = B - (A @ Rm.T + t)
res["frame_change_22_to_23"] = {"rotation_deg": math.degrees(math.atan2(Rm[1, 0], Rm[0, 0])), "translation_YZ_at_centroid": (cb - ca).tolist(),
                                "fit_residual_rms_mm": float(np.sqrt((resid ** 2).sum(1).mean())),
                                "points_shift_YZ": {p: (B[i] - A[i]).tolist() for i, p in enumerate(old)},
                                "hole_2": [G["Single Point Circle 2"]["center.Z"], G0["Single Point Circle 2"]["center.Z"]],
                                "hole_3": [[G["Single Point Circle 3"]["center.Y"], G["Single Point Circle 3"]["center.Z"]],
                                           [G0["Single Point Circle 3"]["center.Y"], G0["Single Point Circle 3"]["center.Z"]]]}
(D / "dich_summary.json").write_text(json.dumps(res, indent=1))
print(json.dumps(res, indent=1))

fig, ax = plt.subplots(1, 2, figsize=(10, 4.4))
for p_, nn, col, lab in ((pre, npre, "#2a78d6", "before (11:48)"), (post, npost, "#eb6834", "after (11:50)")):
    ax[0].plot(p_[1], p_[2], "o", color=col, ms=8, label=f"{lab}: centre ({p_[1]:.2f}, {p_[2]:.2f})")
    ax[0].plot([p_[1] - 12.6 * nn[2], p_[1] + 12.6 * nn[2]], [p_[2] + 12.6 * nn[1], p_[2] - 12.6 * nn[1]], color=col, lw=2)
    ax[0].annotate("", xy=(p_[1] + 8 * nn[1], p_[2] + 8 * nn[2]), xytext=(p_[1], p_[2]), arrowprops=dict(arrowstyle="->", color=col))
tp = pre + TARGET
ax[0].plot(tp[1], tp[2], "x", color="#1f1f1e", ms=9, label="target: before + 7.85 Y")
ax[0].set_aspect("equal"); ax[0].set_xlabel("Y [mm]"); ax[0].set_ylabel("Z [mm]"); ax[0].legend(frameon=False, fontsize=7, loc="lower left")
ax[0].set_title("dichroic in the table plane (lines: mirror face, arrows: normal)", loc="left", fontsize=9)
lab = ["X (height)", "Y", "Z"]
ax[1].bar(np.arange(3) - 0.2, move, 0.38, color="#2a78d6", label="measured move")
ax[1].bar(np.arange(3) + 0.2, TARGET, 0.38, color="#6b6a63", label="target")
for i in range(3):
    ax[1].text(i - 0.2, move[i] + (0.15 if move[i] >= 0 else -0.5), f"{move[i]:+.3f}", ha="center", fontsize=8)
ax[1].set_xticks(range(3), lab); ax[1].set_ylabel("mm"); ax[1].legend(frameon=False, fontsize=8)
ax[1].set_title(f"centre move; face normal turned {ang:.2f} deg\n(in plane {res['in_plane_rotation_deg']:+.2f}, out of plane {res['out_of_plane_tilt_change_deg']:+.2f} deg)",
                loc="left", fontsize=9)
for a_ in ax:
    a_.grid(color="#e4e3dc", lw=0.6)
    for s in ("top", "right"): a_.spines[s].set_visible(False)
fig.tight_layout(); fig.savefig(D / "dich_move.png", dpi=120)
