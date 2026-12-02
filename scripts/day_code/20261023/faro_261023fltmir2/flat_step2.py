"""Flat mirror after the correction (CAM2 'DMS board 261023fltmir2.fcdx', 13:00 CEST): Circle 4 / Plane 5 and Lines 20-23
were re-measured in place. Compared with the 12:43 save (after the first move) and with the start (Circle 3 / Lines 16-19).
Axes of the base = mount edges: A along the mirror face (towards +Y), B perpendicular (backwards, towards +Z)."""
import json
from pathlib import Path
import numpy as np
D = Path(__file__).resolve().parent
G2 = {k.replace(" - Actual", ""): v["geometry"] for k, v in json.loads((D / "features.json").read_text()).items()}
G1 = {k.replace(" - Actual", ""): v["geometry"] for k, v in json.loads((D.parent / "faro_261023fltmir" / "v1243" / "features.json").read_text()).items()}
c = lambda g: np.array([g["center.Y"], g["center.Z"]])
ax = lambda g, n: np.array([g[n]["axis.J"], g[n]["axis.K"]])
A = ax(G2, "Line 22"); A = A / np.linalg.norm(A); A = A if A[0] > 0 else -A
B = np.array([A[1] * -1, A[0]]); B = B if B[1] > 0 else -B
TARGET = np.array([7.845, 13.588])
mid = lambda G, ns: np.mean([[(G[n]["start.Y"] + G[n]["end.Y"]) / 2, (G[n]["start.Z"] + G[n]["end.Z"]) / 2] for n in ns], axis=0)
s = lambda v: (round(float(v @ A), 3), round(float(v @ B), 3))
start, after1, after2 = c(G2["Circle 3"]), c(G1["Circle 4"]), c(G2["Circle 4"])
res = {"axis_A": A.tolist(), "axis_B": B.tolist(),
       "lines_20_23_changed": any(abs(G2[n]["start.Y"] - G1[n]["start.Y"]) > 1e-3 for n in ("Line 20", "Line 21", "Line 22", "Line 23")),
       "step2_move_rim_AB": s(after2 - after1), "step2_wanted_AB": s(TARGET - (after1 - start)),
       "total_move_rim_AB": s(after2 - start), "target_AB": s(TARGET), "remaining_AB": s(TARGET - (after2 - start)),
       "remaining_YZ": (TARGET - (after2 - start)).round(3).tolist(),
       "step2_move_edges_AB": s(mid(G2, ["Line 20", "Line 21", "Line 22", "Line 23"]) - mid(G1, ["Line 20", "Line 21", "Line 22", "Line 23"])),
       "total_move_edges_AB": s(mid(G2, ["Line 20", "Line 21", "Line 22", "Line 23"]) - mid(G2, ["Line 16", "Line 17", "Line 18", "Line 19"]))}
(D / "flat_step2.json").write_text(json.dumps(res, indent=1)); print(json.dumps(res, indent=1))
