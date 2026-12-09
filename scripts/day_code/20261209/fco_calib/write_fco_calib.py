"""New FCO loop calibration (Dummy LOR, REF WFS Z4 vs FCO) with the corrected slope. Day script, 9 Dec 2026.

The 4 Dec calibration dummy_wfs/calibration/fco/20261204_1557_fco.yaml (-179.46 nm/mm) fitted one straight line through
two scans offset by 0.6 px, which tilts it (log 20261209 §3.2). Here: the same stored spot pitches
(data/20261204/dummy_calib/154931_fco/scan_v2.json, 154744_fco/scan_v2.json), one common slope with one offset per
scan. The zero position is taken from the 0-6 mm scan (15:49), the one taken in the operating conditions of the
default setup (ROI [528, 784, 2496, 2500], 82.5 us, no saturated spot); the 3-23 mm scan (full frame, saturated
central spots) would give -11.1 mm. Same conversion as before: Z4 = (P / p0 - 1) a^2 / (4 sqrt(3) f), p0 = 140.15 px
(nominal lenslet pitch 0.384 mm, not verified: Q-007), a = 2.4 mm, f = 13.46 mm.
Writes dummy_wfs/calibration/fco/<YYYYMMDD_HHMM>_fco.yaml (never edited afterwards) and fco_calib.json here.
"""
import datetime as dt
import json
from pathlib import Path

import numpy as np
import yaml

OUT = Path(__file__).resolve().parent
ROOT = OUT.parents[2]
P0 = 0.384e3 / 2.74
A_MM, F_MM = 2.4, 6.15 / 0.4570
K = A_MM ** 2 / (4 * np.sqrt(3) * F_MM) * 1e6  # nm per unit of (P / p0 - 1)

g, x, P = [], [], []
for gi, s in enumerate(("154931_fco", "154744_fco")):
    d = json.load(open(ROOT / f"data/20261204/dummy_calib/{s}/scan_v2.json"))
    for p in d["points"]:
        g.append(gi); x.append(p["fco"]); P.append(p["pitch_px"])
g, x, P = map(np.array, (g, x, P))
A = np.c_[x, g == 0, g == 1].astype(float)
coef, *_ = np.linalg.lstsq(A, P, rcond=None)
sl, b0, b1 = coef
res = P - A @ coef
cov = np.linalg.inv(A.T @ A) * (res @ res) / (len(P) - 3)
sl_err = float(np.sqrt(cov[0, 0]))

slope_nm = sl / P0 * K
zero = (P0 - b0) / sl
zero_other = (P0 - b1) / sl
z4 = (P / P0 - 1) * K
z4_fit = ((A @ coef) / P0 - 1) * K
rms_nm = float(np.std(z4 - z4_fit, ddof=3))

now = dt.datetime.now()
name = now.strftime("%Y%m%d_%H%M") + "_fco.yaml"
cal = {
    "kind": "fco_z4",
    "created": now.strftime("%Y-%m-%dT%H:%M"),
    "source": "data/20261204/dummy_calib/ (154931_fco, 154744_fco, scan_v2.json); "
              "data/20261209/fco_calib/write_fco_calib.py",
    "supersedes": "20261204_1557_fco.yaml",
    "fco_axis": "1",
    "fco_units": "mm",
    "z4_units": "nm",
    "slope": round(float(slope_nm), 2),
    "z4_zero_position": round(float(zero), 3),
    "fit_range": [0.0, 23.0],
    "fit_rms": round(rms_nm, 1),
    "note": (f"Common slope of the two 4 Dec FCO scans with one offset per scan (the 1557 file fitted one line "
             f"through both and was tilted by their 0.6 px offset). Pitch slope {sl:.4f} +- {sl_err:.4f} px/mm. "
             f"Zero from the 0-6 mm scan (operating ROI and exposure); the 3-23 mm scan gives {zero_other:.2f} mm. "
             f"Z4 from the spot pitch vs the nominal lenslet pitch 140.15 px (real pitch not known, 379 +10/-6 um "
             f"from the stored frames: Q-007), pupil radius 2.4 mm, f 13.46 mm. Z4 = 0 outside the FCO travel "
             f"0-26 mm (extrapolated). Log 20261209 section 4."),
}
dest = ROOT / "dummy_wfs/calibration/fco" / name
assert not dest.exists(), dest
dest.write_text("# Dummy LOR loop calibration (dummy_wfs/calibration/README.md). Never edited.\n"
                + yaml.safe_dump(cal, sort_keys=False, width=118), encoding="utf-8")
json.dump({"file": str(dest.relative_to(ROOT)), "slope_px_per_mm": sl, "slope_err_px_per_mm": sl_err,
           "offsets_px": [b0, b1], "slope_nm_per_mm": slope_nm, "z4_zero_mm": zero, "z4_zero_other_scan_mm": zero_other,
           "z4_at_0_nm": float((b0 / P0 - 1) * K), "fit_rms_nm": rms_nm, "n": int(len(P))},
          open(OUT / "fco_calib.json", "w"), indent=1, default=float)
print(dest.relative_to(ROOT)); print(json.dumps(cal, indent=1))
