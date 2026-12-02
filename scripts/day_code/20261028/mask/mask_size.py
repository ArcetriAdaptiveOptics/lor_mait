"""DM mask size for a target output F/# (default F/16.89), from the cone scans with the membrane and with the mask.

Geometry (own computation, collimated on-axis beam on the DM, angle of incidence THETA = 15 deg, mask parallel to the
membrane at standoff t, plate thickness d with straight walls):
- vertical (perpendicular to the plane of incidence): no shift between the two passes, beam height = mask height V;
- horizontal (plane of incidence): a ray crosses the mask plate twice (4 faces), shifted along x by d tan(THETA)
  through the plate and 2 t tan(THETA) to the membrane and back; it passes only if all four crossings are inside the
  aperture, so the width along the mask is H - L with L = 2 (t + d) tan(THETA), and the beam width (perpendicular to
  the beam) is (H - L) cos(THETA).
- bench scale K = F * (beam pupil size) [mm]: the same in both planes (OpticStudio: 14.86 x 22.50 = 334.4 and
  15.38 x 21.73 = 334.2). K is calibrated on the bench along the vertical axis of the mask scan (V known, unaffected by
  the standoff) and checked with the vertical axis of the membrane scan (22.5 mm).
- the horizontal width now gives the measured loss L (hence t + d), compared with the user's t = 2-3 mm, d = 0.3-0.4 mm.
- the F/# per axis comes from the 50 % edge (slope of each ellipse axis vs stage position); its bias with respect to
  the diffraction-aware Fresnel fit is the ratio c = F_Fresnel / F_50 of the geometric means on the same scan.
- required: V_new = c K / F_t;  H_new = c K / (F_t cos THETA) + L.
Axis identification: the axis with the larger F (narrower pupil) is taken as horizontal (expected from the standoff;
checked by the vertical K agreeing between membrane and mask).
Usage (from relay_align/logs): python 20261028/mask/mask_size.py MASK_SCAN MEMBRANE_SCAN [C_FRESNEL] [F_TARGET]
Writes 20261028/mask/mask_size.json.
"""
import json
import sys
from pathlib import Path

import numpy as np

TH = np.radians(15.0); V0, H0, MEMB = 19.7, 20.6, 22.5
mask, memb = Path(sys.argv[1]), Path(sys.argv[2])
C = float(sys.argv[3]) if len(sys.argv) > 3 else 1.0
FT = float(sys.argv[4]) if len(sys.argv) > 4 else 16.89


def axes_F(scan, dmin=0.5):
    rows = [json.loads(l) for l in (scan / "scan.jsonl").read_text().splitlines() if l.strip()]
    ok = [r for r in rows if r["saturated_px"] == 0 and not r.get("touches_border") and (r.get("d_edge_mm") or 0) > dmin]
    x = np.array([r["x_mm"] for r in ok]); A = np.array([r["axes_mm"] for r in ok])
    Fa = [1 / np.polyfit(x, A[:, i], 1)[0] for i in (0, 1)]          # major axis -> smaller F
    Fg = 1 / np.polyfit(x, np.sqrt(A[:, 0] * A[:, 1]), 1)[0]
    return {"F_wide_axis": Fa[0], "F_narrow_axis": Fa[1], "F_geomean": Fg, "n": len(ok)}


m, b = axes_F(mask), axes_F(memb)
K_v = m["F_wide_axis"] * V0                                        # mask: vertical = wide axis (smaller F)
K_v_memb = b["F_wide_axis"] * MEMB                                 # membrane: vertical 22.5, horizontal 22.5 cos15
H_beam_now = K_v / m["F_narrow_axis"]
L = H0 - H_beam_now / np.cos(TH); tpd = L / (2 * np.tan(TH))
K = C * K_v
V_new = K / FT; H_beam_new = K / FT; H_new = H_beam_new / np.cos(TH) + L
out = {"mask_scan": mask.name, "membrane_scan": memb.name, "F_target": FT, "c_Fresnel_over_50pc": C,
       "mask_axes_F50": m, "membrane_axes_F50": b,
       "K_vertical_mask_mm": K_v, "K_vertical_membrane_mm": K_v_memb, "K_model_mm": 334.3,
       "horizontal_beam_now_mm": H_beam_now, "loss_L_mm": L, "t_plus_d_mm": tpd,
       "loss_expected_user_mm": [2 * (2.3) * np.tan(TH), 2 * (3.4) * np.tan(TH)],
       "V_new_mm": V_new, "H_new_mm": H_new, "H_beam_new_mm": H_beam_new,
       "footprint_on_membrane_H_mm": H_beam_new / np.cos(TH), "margin_to_membrane_edge_H_mm": (MEMB - H_beam_new / np.cos(TH)) / 2,
       "dH_dt_mm_per_mm": 2 * np.tan(TH)}
print(json.dumps(out, indent=1, default=float))
(Path(__file__).resolve().parent / "mask_size.json").write_text(json.dumps(out, indent=1, default=float))
