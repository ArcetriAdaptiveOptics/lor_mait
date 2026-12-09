"""9 Dec 2026, Dummy LOR REF WFS: does the pupil move on the lenslets when the FCO moves (FCO scan 16:07, 160730_fco)?
If the lenslets are a distance e behind the collimator back focal point, a beam tilt t after the collimator (from a
sideways shift of the focus as the FCO moves) moves the pupil on the lenslets by e t and the spots on the camera by
d t (d = lenslet-camera distance, 13.6 mm): ratio spot shift / pupil shift = d / e. With the lenslets in the focal
plane (e = 0, design 2.1 mm) the pupil would not move. Own method: pupil = flux-weighted centroid of the spots (px);
spot shift = shift of the lattice origin, unwrapped by whole pitches. Writes pupil_walk.json."""
import json
from pathlib import Path
import numpy as np
OUT = Path(__file__).resolve().parent
d = json.load(open(OUT / "160730_fco" / "scan.json"))
x = np.array([p["fco"] for p in d["points"]])
pup = np.array([p["pupil_px"] for p in d["points"]])
tt = np.array([p["tt_px"] for p in d["points"]])
P = np.array([p["pitch_px"] for p in d["points"]])
# unwrap the lattice origin by whole pitches, step by step
tu = [tt[0]]
for k in range(1, len(tt)):
    dlt = tt[k] - tu[-1]
    tu.append(tt[k] - np.round(dlt / P[k]) * P[k])
tu = np.array(tu)
sp = np.polyfit(x, pup, 1)[0]; st = np.polyfit(x, tu, 1)[0]
res = {"pupil_px_per_mm": sp.tolist(), "spots_px_per_mm": st.tolist(),
       "pupil_um_over_scan": (np.hypot(*sp) * 26 * 2.74), "spots_um_over_scan": (np.hypot(*st) * 26 * 2.74),
       "ratio_spots_over_pupil": float(np.hypot(*st) / np.hypot(*sp)),
       "expected_ratio_d_over_e": 13.6 / 15.3}
print(json.dumps(res, indent=1, default=float))
for k in range(len(x)):
    print(f"{x[k]:5.1f}  pupil {pup[k][0]:7.1f} {pup[k][1]:7.1f}   spots {tu[k][0]:7.1f} {tu[k][1]:7.1f}")
json.dump(res, open(OUT / "pupil_walk.json", "w"), indent=1, default=float)
