"""Copied on 10 Dec 2026 from data/20261209/ for the recalibration after the FCO axis alignment (log 20261210 section 6).
New FCO loop calibration after the REF WFS assembly was moved to the collimator focal plane (Dummy LOR, 9 Dec 2026). Day script.

Input: data/20261209/fco_shear_check/analyse_scan_163331_fco.json (FCO scan 16:33, 0-26 mm, 14 points, dimmed beam,
no saturated spot, REF WFS assembly moved; log 20261209 §9). P(x) is nearly straight (lenslets 2.1 mm in front of
the collimator back focal point), so the calibration (a straight line: slope + zero, the format of dummy_wfs/calibration/README.md) is the
tangent of the parabola at the zero: z4_zero_position = where the parabola equals the lenslet pitch, slope = local
slope there. The focus loop iterates, so the curvature only changes its step size away from the zero (copied from
write_fco_calib_1607.py). Z4 = (P / p0 - 1) a^2 / (4 sqrt(3) f), p0 = 140.15 px (pitch
384 um: measured 383.9 +- 1.9 um at the shear-plate collimation, log §6), a = 2.4 mm, f = 13.46 mm.
Writes dummy_wfs/calibration/fco/<YYYYMMDD_HHMM>_fco.yaml (never edited afterwards) and fco_calib_1633.json here.
"""
import datetime as dt
import json
from pathlib import Path

import numpy as np
import yaml

OUT = Path(__file__).resolve().parent
ROOT = OUT.parents[2]
P0 = 0.384e3 / 2.74
K = 2.4 ** 2 / (4 * np.sqrt(3) * (6.15 / 0.4570)) * 1e6   # nm per unit of (P / p0 - 1)

a = json.load(open(ROOT / "data/20261210/fco_recal/analyse_scan_122015_fco.json"))
rows = a["rows"]
x = np.array([r["fco"] for r in rows]); P = np.array([r["pitch_all"] for r in rows])
c2, c1, c0 = np.polyfit(x, P, 2)
roots = [r.real for r in np.roots([c2, c1, c0 - P0]) if abs(r.imag) < 1e-9 and 0 <= r.real <= 26]
assert len(roots) == 1, roots
x0 = float(roots[0])
s_px = float(c1 + 2 * c2 * x0)
slope_nm = float(s_px / P0 * K)
z4 = (P / P0 - 1) * K
lin = s_px * (x - x0) / P0 * K
rms_quad = float(np.std((P - np.polyval([c2, c1, c0], x)) / P0 * K, ddof=3))
dev_tangent = float(np.abs(z4 - lin).max())

now = dt.datetime.now()
name = now.strftime("%Y%m%d_%H%M") + "_fco.yaml"
cal = {
    "kind": "fco_z4",
    "created": now.strftime("%Y-%m-%dT%H:%M"),
    "source": "data/20261210/fco_recal/122015_fco/ (analyse_scan_122015_fco.json); "
              "data/20261210/fco_recal/write_fco_calib.py",
    "supersedes": "20261209_1634_fco.yaml",
    "fco_axis": "1",
    "fco_units": "mm",
    "z4_units": "nm",
    "slope": round(slope_nm, 2),
    "z4_zero_position": round(x0, 3),
    "fit_range": [0.0, 26.0],
    "fit_rms": round(rms_quad, 1),
    "note": (f"After the FCO axis alignment (user, 10 Dec; axis within 0.04 deg of the beam). Tangent at Z4 = 0 of a parabola fitted to "
             f"the spot pitch of the 10 Dec 12:20 scan (no saturated spot); local pitch slope {s_px:.4f} px/mm. The tangent "
             f"departs from the measured Z4 by up to {dev_tangent:.0f} nm at the ends of the travel (lenslets "
             f"2.1 mm in front of the collimator back focal point). Z4 = 0 confirmed by the shear plate in front of the "
             f"REF WFS (about 8 mm, user); lenslet pitch 383.9 +- 1.9 um. Pupil radius 2.4 mm, f 13.46 mm. "
             f"Log 20261210 section 6."),
}
dest = ROOT / "dummy_wfs/calibration/fco" / name
assert not dest.exists(), dest
dest.write_text("# Dummy LOR loop calibration (dummy_wfs/calibration/README.md). Never edited.\n"
                + yaml.safe_dump(cal, sort_keys=False, width=118), encoding="utf-8")
json.dump({"file": str(dest.relative_to(ROOT)), "quad": [c2, c1, c0], "z4_zero_mm": x0, "slope_px_per_mm": s_px,
           "slope_nm_per_mm": slope_nm, "fit_rms_nm": rms_quad, "max_dev_tangent_nm": dev_tangent},
          open(OUT / "fco_calib.json", "w"), indent=1, default=float)
print(dest.relative_to(ROOT)); print(json.dumps(cal, indent=1))
