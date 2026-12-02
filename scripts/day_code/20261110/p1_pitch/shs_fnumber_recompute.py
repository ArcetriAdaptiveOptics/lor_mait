"""SHS F-numbers of 6 Nov recomputed with the measured lenslet pitch (review R-20261109-01, P1; log 20261110 §4).

Old: the 50 % edge diameter of pupil_quality.py in lenslets used pitch = 3008 / 137 = 21.956 px.
New: pitch measured on the same raw frames by Fourier analysis (pitch_check.py method, 5th harmonic, x and y) ->
     d_new = d_old x 21.956 / pitch; F = 50 mm / (d_new x 0.075 mm).
Rim fit (data/20261107/fnum_checks/shs_rim.json): the model radius R is the area-equivalent radius of the fitted ellipse
(r = sqrt(u^2 q + v^2 / q), semi-axes R / sqrt(q) and R sqrt(q)), in lattice units (the lattice is fitted):
F_rim = 50 / (2 R x 0.075). Both are SHS-scale values: they assume the nominal collimator focal length 50 mm (+-1 %).
Output shs_fnumber_recompute.out / .json.
"""
import json
from pathlib import Path
import sys

import numpy as np

OUT = Path(__file__).resolve().parent; ROOT = OUT.parents[2]; sys.path.insert(0, str(ROOT)); sys.path.insert(0, str(OUT))
from relay_align.lab.shs_robust import read_frame  # noqa: E402

F_COLL, P_MM, OLD = 50.0, 0.075, 3008 / 137
lines, res = [], {}


def p(*a):
    s = " ".join(str(x) for x in a); print(s); lines.append(s)


import importlib.util  # noqa: E402
spec = importlib.util.spec_from_file_location("pc", OUT / "pitch_check.py")
src = (OUT / "pitch_check.py").read_text().split("sets = {")[0]          # functions only, not the run
ns = {"__file__": str(OUT / "pitch_check.py")}; exec(compile(src, "pitch_check_funcs", "exec"), ns)
rim = json.loads((ROOT / "data/20261107/fnum_checks/shs_rim.json").read_text())
for key, raw, pq, rk in (("lamp", "raw_130109", "pupil_quality_flat_130109.json", "lamp (SLS201), raw_130109"),
                         ("diode", "raw_165418", "pupil_quality_laser_165418.json", "laser diode, raw_165418")):
    files = sorted((ROOT / "data/20261106/pupil" / raw).glob("light_*.big"))
    pit = []
    for f in files:
        r = ns["pitch_fft"](np.asarray(read_frame(str(f)), float)); pit += [r["x"][1], r["y"][1]]
    pit = np.array(pit)
    d_old = json.loads((ROOT / "data/20261106/pupil" / pq).read_text())["summary"]["d_edge50"][0]
    d_new = d_old * OLD / pit.mean(); F_old = F_COLL / (d_old * P_MM); F_new = F_COLL / (d_new * P_MM)
    R = np.array([fr["R_lenslets"] for fr in rim[rk]["frames"]]); F_rim = F_COLL / (2 * R * P_MM)
    res[key] = {"pitch_px": pit.mean(), "pitch_sd": pit.std(ddof=1), "n": int(pit.size), "d_edge50_old": d_old,
                "d_edge50_new": d_new, "F_edge50_old": F_old, "F_edge50_new": F_new, "R_rim": R.mean(), "R_rim_sd": R.std(ddof=1),
                "F_rim": F_rim.mean(), "F_rim_sd": F_rim.std(ddof=1), "n_rim": int(R.size)}
    p(f"{key}: pitch {pit.mean():.4f} +- {pit.std(ddof=1):.4f} px (N {pit.size}, {len(files)} frames x 2 axes); "
      f"50 % edge diameter {d_old:.3f} -> {d_new:.3f} lenslets; F {F_old:.3f} -> {F_new:.3f}; "
      f"rim fit R {R.mean():.3f} +- {R.std(ddof=1):.3f} lenslets (N {R.size}) -> F {F_rim.mean():.3f}")
p(f"factor applied to SHS F-numbers of other days (frames not re-measured), lamp pitch: x {res['lamp']['pitch_px'] / OLD:.5f}")
for lab, F in (("29 Oct 15:30", 17.45), ("28 Oct", 17.58), ("26 Oct, 23 mm ring", 16.06), ("22 Oct, 19.3 mm mask", 14.42)):
    p(f"  {lab}: {F:.2f} -> {F * res['lamp']['pitch_px'] / OLD:.2f}")
(OUT / "shs_fnumber_recompute.out").write_text("\n".join(lines) + "\n")
(OUT / "shs_fnumber_recompute.json").write_text(json.dumps(res, indent=1, default=float))
