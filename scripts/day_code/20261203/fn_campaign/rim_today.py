"""[3 Dec 2026: day folder switched to 20261203, campaign run B rims (HeNe).] [2 Dec 2026: day folder switched to 20261202, campaign run A rims.] [1 Dec 2026: copy of data/20261125/p2_defocus/rim_today.py, day folder 20261201, lamp; log 20261201 §2.] Rim radius R (lenslets) of the pupil on the SHS today (25 Nov 2026, copy of data/20261111/p2_defocus/rim_today.py; log 20261125 §3), for the P2 analysis.

Same fit as data/20261107/fnum_checks/shs_rim.py (its functions are executed from that file, unchanged): affine spot
lattice, lenslet powers, elliptical rim model; R = area-equivalent radius in lattice units.
Frames: data/20261111/<run>_shs_p2rim (SLS201 lamp, wheel 1, DM held on the SHS flat of 6 Nov), argument = run folder
name(s). Output rim_today.json / .out.
"""
import json
import sys
from pathlib import Path

import numpy as np

OUT = Path(__file__).resolve().parent; ROOT = OUT.parents[2]
src = (ROOT / "data/20261107/fnum_checks/shs_rim.py").read_text().split("\nlines = []")[0]
ns = {"__file__": str(ROOT / "data/20261107/fnum_checks/shs_rim.py")}; exec(compile(src, "shs_rim_funcs", "exec"), ns)
res, lines = {}, []
for run in sys.argv[1:]:
    d = ROOT / "data/20261203" / run; dark = ns["read_frame"](d / "dark.big"); out = []
    for f in sorted(d.glob("frame_*.big")):
        L = ns["lenslet_powers"](ns["read_frame"](f) - dark)
        q, e, rms, w = ns["fit"](L["i"], L["j"], L["P"], ns["start"](L))
        out.append({"file": f.name, "R_lenslets": q[2], "ratio": q[3], "s": abs(q[11]), "pitch_px": L["pitch_px"],
                    "n_lenslets_fit": int(w.sum()), "rms_rel": rms / q[5]})
        lines.append(f"{run} {f.name}: R = {q[2]:.4f} lenslets, axis ratio {q[3]:.4f}, rim sigma {abs(q[11]):.4f} R, "
                     f"pitch {L['pitch_px']}, fit rms / level {rms / q[5]:.3f}, n {w.sum()}"); print(lines[-1], flush=True)
    R = np.array([o["R_lenslets"] for o in out])
    res[run] = {"frames": out, "R_mean": R.mean(), "R_sd": R.std(ddof=1), "F_rim": 50 / (2 * R.mean() * 0.075)}
    lines.append(f"{run}: R = {R.mean():.4f} +- {R.std(ddof=1):.4f} lenslets (sd, N {R.size}); SHS-scale F = 50 / (2 R 0.075) = "
                 f"{50 / (2 * R.mean() * 0.075):.3f}"); print(lines[-1])
(OUT / "rim_today.json").write_text(json.dumps(res, indent=1, default=float))
(OUT / "rim_today.out").write_text("\n".join(lines) + "\n")
