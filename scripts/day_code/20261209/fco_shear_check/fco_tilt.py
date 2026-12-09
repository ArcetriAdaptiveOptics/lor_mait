"""9 Dec 2026, Dummy LOR: FCO axis tilt and lenslet distance from the pupil slide (FCO scan 16:07, 160730_fco).
Model (own): the FCO moved by x along an axis tilted by alpha from the beam shifts the beam sideways by
delta = 2 x sin(alpha) without changing its direction; after the collimator (f = 100 mm) this is a tilt t = delta / f.
On the lenslets, e behind the collimator back focal point, the pupil moves by e t (in lenslets: e t / p); on the
camera, d behind the lenslets, the spots move by d t. Measured: pupil on the lenslets = flux-weighted lenslet-index
centroid (pupil_ij, unwrapped with the pixel centroid); spot tilt = pixel centroid (pupil_px) - pupil_ij x P (the
centroid of the spots is the pupil position scaled by P plus the common spot shift), up to a constant.
Ratio spot shift / pupil shift = d / e. Writes fco_tilt.json."""
import json
from pathlib import Path
import numpy as np
OUT = Path(__file__).resolve().parent
import sys
RUN = sys.argv[1] if len(sys.argv) > 1 else "160730_fco"   # 16:30 scan after the REF WFS assembly was moved: 163025_fco
d = json.load(open(OUT / RUN / "scan.json"))
pts = d["points"]
x = np.array([p["fco"] for p in pts]); P = np.array([p["pitch_px"] for p in pts])
px = np.array([p["pupil_px"] for p in pts]); ij = np.array([p["pupil_ij"] for p in pts])
pxy = np.array([p["pitch_xy_px"] for p in pts])
# unwrap the lenslet index (integer jumps of the origin) with the pixel centroid
u = [ij[0]]
for k in range(1, len(x)):
    pred = u[-1] + (px[k] - px[k - 1]) / pxy[k]
    u.append(ij[k] + np.round(pred - ij[k]))
u = np.array(u)
pup_um = u * 384.0                                     # pupil on the lenslets, um
tilt_px = px - u * pxy                                 # common spot shift on the camera, px (+ const)
tilt_um = tilt_px * 2.74
sp = np.polyfit(x, pup_um, 1)[0]; st = np.polyfit(x, tilt_um, 1)[0]
dd = 35.6 * 0.384                                      # lenslet-camera distance, mm (log §3.1)
ratio = float(np.hypot(*st) / np.hypot(*sp))
cosang = float(np.dot(sp, st) / np.hypot(*sp) / np.hypot(*st))
e_from_ratio = dd / ratio
t_per_mm = np.hypot(*st) * 1e-3 / dd                   # beam tilt per mm of FCO (rad/mm), from the spots
alpha = np.degrees(np.arcsin(t_per_mm * 100.0 / 2))
res = {"pupil_um_per_mm": sp.tolist(), "spots_um_per_mm": st.tolist(), "ratio_spots_over_pupil": ratio,
       "cos_angle_between": cosang, "e_mm_from_ratio": e_from_ratio, "tilt_mrad_per_mm_fco": t_per_mm * 1e3,
       "fco_axis_tilt_deg": float(alpha), "pupil_um_over_26mm": float(np.hypot(*sp) * 26),
       "spots_um_over_26mm": float(np.hypot(*st) * 26)}
print(json.dumps(res, indent=1))
json.dump(res, open(OUT / ("fco_tilt.json" if RUN == "160730_fco" else f"fco_tilt_{RUN}.json"), "w"), indent=1)
