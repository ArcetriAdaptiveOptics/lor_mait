"""Rotated vs unrotated command basis (6 Nov 2026, log 20261106 §13): per cos / sin pair, the cross-talk ratios
r = D_partner / D_target split into a rotation part (r_cos - r_sin) / 2 (opposite signs for a rotation) and a
symmetric part (r_cos + r_sin) / 2 (not a rotation); response ratio of the target and of the full amplitude
sqrt(target^2 + partner^2) / 2A. Inputs: dm_diff_120712.json (unrotated, §5), dm_diff_141946.json (--rot -3).
usage: python rot_compare.py  -> rot_compare.out"""
import json
from pathlib import Path
import numpy as np
OUT = Path(__file__).resolve().parent
ZK = ("Z4", "Z5", "Z6", "Z7", "Z8", "Z9", "Z10", "Z11", "Z12", "Z13")
TARGET = {4: "Z5", 5: "Z6", 6: "Z8", 7: "Z7", 8: "Z10", 9: "Z9"}
PARTNER = {"Z5": "Z6", "Z6": "Z5", "Z7": "Z8", "Z8": "Z7", "Z9": "Z10", "Z10": "Z9"}
PAIRS = (("trefoil", 8, 9, 3), ("astigmatism", 4, 5, 2), ("coma", 6, 7, 1))
lines = []
def p(s): print(s); lines.append(s)
for f, lab in (("dm_diff_120712.json", "unrotated (12:07)"), ("dm_diff_141946.json", "rotated -3 deg (14:19)")):
    res = json.loads((OUT / f).read_text())
    by = {r["mode"]: r for r in res["runs"] if r["A_nm"] == 120.0}
    p(f"\n{lab}, A = 120 nm")
    for name, mc, ms, m in PAIRS:
        rr, amp = {}, {}
        for k in (mc, ms):
            st = by[k]["states"]; D = []
            for j in (1, 2, 3):
                mm = [np.array(st[i]["mean"]) for i in (j - 1, j, j + 1)]
                D.append(res["signs"][j] * (mm[1] - (mm[0] + mm[2]) / 2))
            D = np.mean(D, 0); t, o = D[ZK.index(TARGET[k])], D[ZK.index(PARTNER[TARGET[k]])]
            rr[k] = o / t; amp[k] = (abs(t) / 240, np.hypot(t, o) / 240)
        rot = (rr[mc] - rr[ms]) / 2; sym = (rr[mc] + rr[ms]) / 2
        p(f"  {name:12s} r_cos {rr[mc]:+.4f} r_sin {rr[ms]:+.4f} -> rotation part {rot:+.4f} = "
          f"{np.degrees(np.arctan(rot)) / m:+.2f} deg, symmetric part {sym:+.4f}; "
          f"|ratio| target {amp[mc][0]:.4f} / {amp[ms][0]:.4f}, full amplitude {amp[mc][1]:.4f} / {amp[ms][1]:.4f}")
(OUT / "rot_compare.out").write_text("\n".join(lines) + "\n")
