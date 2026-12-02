# -*- coding: utf-8 -*-
"""DM-SHS rotation from dm_diff_164200.json with a relaxed spot gate (18 Nov 2026, log 20261118 §8).
The run gated frames at 882 +- 8 spots; the commanded trefoil / astigmatism pushes the rim spots out (869-873 spots), so
most states had too few valid frames for the A-B-A analysis. Here every frame with SHSWorks code 1 and n_spots >= 860
is used. Per state: mean of target and partner Zernike; per run (+ - + - +): three A-B-A differences
D_j = s_j (M_j - (M_j-1 + M_j+1) / 2) (offset and linear drift cancel), mean and SE; gain = D_target / 2A;
angle = atan(D_partner / D_target) / m (m = 2 astigmatism, 3 trefoil), as in dm_diff.py.
Output: rot_reanalyse.out next to this script."""
import json
from pathlib import Path

import numpy as np

OUT = Path(__file__).resolve().parent
d = json.load(open(OUT / "dm_diff_164200.json"))
TP = {8: ("Z10", "Z9", 3), 9: ("Z9", "Z10", 3), 4: ("Z5", "Z6", 2), 5: ("Z6", "Z5", 2)}
L = []
for run in d["runs"]:
    m = run["mode"]; tg, pa, mm = TP[m]; A = run["A_nm"]; M = []; n = []
    for st in run["states"]:
        ok = [r for r in st["rows"] if r.get("noll") and r["items"].get("n_spots", 0) >= 860]
        n.append(len(ok)); M.append((np.mean([r["noll"][tg] for r in ok]) if ok else np.nan,
                                     np.mean([r["noll"][pa] for r in ok]) if ok else np.nan))
    M = np.array(M); s = np.array(d["signs"], float)
    D = np.array([s[j] * (M[j] - 0.5 * (M[j - 1] + M[j + 1])) for j in range(1, len(M) - 1)])
    Dm, Ds = np.nanmean(D, 0), np.nanstd(D, 0, ddof=1) / np.sqrt(np.sum(~np.isnan(D[:, 0])))
    ang = np.degrees(np.arctan(Dm[1] / Dm[0])) / mm
    ang_se = np.degrees(np.hypot(Ds[1], Dm[1] / Dm[0] * Ds[0]) / abs(Dm[0])) / mm
    L.append(f"mode {m} ({tg} target, {pa} partner, m={mm}) A {A}: frames per state {n}; D {tg} {Dm[0]:+.1f} ± {Ds[0]:.1f}, "
             f"D {pa} {Dm[1]:+.1f} ± {Ds[1]:.1f} nm; gain {Dm[0] / (2 * A):+.3f}; angle {ang:+.2f} ± {ang_se:.2f} deg")
(OUT / "rot_reanalyse.out").write_text("\n".join(L) + "\n", encoding="utf-8"); print("\n".join(L))
