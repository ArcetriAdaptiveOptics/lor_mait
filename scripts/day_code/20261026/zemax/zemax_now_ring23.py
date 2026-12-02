"""Model F/# and extraction for the bench of 26 Oct (step 5): final-design mechanics, circular 23 mm aperture on the flat (retaining ring) and 19.3 mm for reference.
Built from data/20261022/zemax_roc_fit.py (same set-up), with OAP1 -> flat 238.97 mm and flat -> OAP2 241.07 mm (final
design, 21 Oct log 2.9), sphere vertex at d = 603.87 mm from the intermediate focus (FARO, 23 Oct log 11c).

OpticStudio 26.1.4 via zospy, run from relay_align/ with relay_align_lab. Base: references/zemax/261020_DMS_LAS_v0.zmx,
config 2 (LO), bench geometry (DM/flat at 225.38 mm from both OAPs), no field lens, single wavelength 632.8 nm,
ray aiming Real, MCE emptied, ignored surfaces made air. Stop = circular 19.3 mm on the DM surface (Float by stop
size, semi-diameter 9.65): the mask is circular on the mirror, so the beam is elliptical.
F/# per plane from the marginal rays at the image (tangential = Py, plane of reflection on the flat = vertical on
the SHS; sagittal = Px = horizontal). Image at best focus (Quick Focus). Sphere at d = intermediate focus -> sphere.
Writes zemax_roc_fit.json.
"""
import json
from pathlib import Path

import numpy as np
from scipy.optimize import brentq
import zospy as zp

ROOT = Path(__file__).resolve().parents[3]
OUT = Path(__file__).resolve().parent
MEAS = {"f_tan": 50 / (41.01 * 0.075), "f_sag": 50 / (42.02 * 0.075), "f_area": 50 / (41.51 * 0.075)}   # SHS raw frame, 50 % edge, ring, 26 Oct 16:04
zos = zp.ZOS(); oss = zos.connect("standalone")
oss.load(str(ROOT / "references" / "zemax" / "261020_DMS_LAS_v0.zmx"))
lde, mce, mfe = oss.LDE, oss.MCE, oss.MFE
mce.SetCurrentConfiguration(2); mce.RemoveOperandsAt(1, mce.NumberOfOperands)
for k in range(lde.NumberOfSurfaces):
    s = lde.GetSurfaceAt(k)
    if s.TypeData.IgnoreSurface:
        s.TypeData.IgnoreSurface = False; s.Thickness = 0.0; s.Material = ""
    if s.Comment.strip() == "EW dummy":
        s.Material = ""
W = oss.SystemData.Wavelengths
while W.NumberOfWavelengths > 1:
    W.RemoveWavelength(W.NumberOfWavelengths)
W.GetWavelength(1).Wavelength = 0.6328; W.GetWavelength(1).Weight = 1.0
oss.SystemData.RayAiming.RayAiming = zp.constants.SystemData.RayAimingMethod.Real
by = {}
for i in range(lde.NumberOfSurfaces):
    by.setdefault(lde.GetSurfaceAt(i).Comment.strip(), i)
I_DM, I_SPH, I_FOLD = by["DM"], by["Spherical M"], by["FOLD M"]
IMG = lde.NumberOfSurfaces - 1
lde.GetSurfaceAt(9).Thickness = 238.97
lde.GetSurfaceAt(by["pupil plane"]).Thickness = -241.07
ap = oss.SystemData.Aperture
ap.ApertureType = zp.constants.SystemData.ZemaxApertureType.FloatByStopSize
lde.GetSurfaceAt(I_DM).SemiDiameter = 23.0 / 2
MT = zp.constants.Editors.MFE.MeritOperandType; MC = zp.constants.Editors.MFE.MeritColumn
mfe.RemoveOperandsAt(1, mfe.NumberOfOperands)
wf = mfe.AddOperand(); wf.ChangeType(MT.WFNO)
dirs = {}
for k, (px, py) in {"x+": (1, 0), "x-": (-1, 0), "y+": (0, 1), "y-": (0, -1)}.items():
    dirs[k] = []
    for q in ("REAA", "REAB", "REAC"):
        o = mfe.AddOperand(); o.ChangeType(getattr(MT, q))
        o.GetOperandCell(MC.Param1).IntegerValue = IMG; o.GetOperandCell(MC.Param2).IntegerValue = 1
        o.GetOperandCell(MC.Param5).DoubleValue = float(px); o.GetOperandCell(MC.Param6).DoubleValue = float(py)
        dirs[k].append(o)
foot = {}
for k, (px, py, q) in {"x+": (1, 0, "REAX"), "x-": (-1, 0, "REAX"), "y+": (0, 1, "REAY"), "y-": (0, -1, "REAY")}.items():
    o = mfe.AddOperand(); o.ChangeType(getattr(MT, q))
    o.GetOperandCell(MC.Param1).IntegerValue = I_DM; o.GetOperandCell(MC.Param2).IntegerValue = 1
    o.GetOperandCell(MC.Param5).DoubleValue = float(px); o.GetOperandCell(MC.Param6).DoubleValue = float(py)
    foot[k] = o


def calc(R, d):
    lde.GetSurfaceAt(I_SPH).Radius = -R
    lde.GetSurfaceAt(I_SPH - 2).Thickness = d
    qf = oss.Tools.OpenQuickFocus()
    qf.Criterion = zp.constants.Tools.General.QuickFocusCriterion.SpotSizeRadial
    qf.UseCentroid = True; qf.RunAndWaitForCompletion(); qf.Close()
    mfe.CalculateMeritFunction()
    v = {k: np.array([o.Value for o in os_]) for k, os_ in dirs.items()}
    ang = lambda a, b: np.arccos(np.clip(a @ b, -1, 1)) / 2
    ext = sum(lde.GetSurfaceAt(k).Thickness for k in range(I_FOLD, IMG))
    return {"R": R, "d": d, "f_sag": 1 / (2 * np.sin(ang(v["x+"], v["x-"]))), "f_tan": 1 / (2 * np.sin(ang(v["y+"], v["y-"]))),
            "wfno": wf.Value, "extraction": ext, "sphere_focus": d + ext,
            "dm_foot_x": abs(foot["x+"].Value - foot["x-"].Value), "dm_foot_y": abs(foot["y+"].Value - foot["y-"].Value)}



res = {"measured": MEAS, "rows": []}
for ap in (23.0, 19.3):
    lde.GetSurfaceAt(I_DM).SemiDiameter = ap / 2
    for R in (862.4, 865.1):
        r = calc(R, 603.87); r["aperture_mm"] = ap; res["rows"].append(r)
        print(f"aperture {ap:4.1f} R {R:6.1f} d 603.87: F tan {r['f_tan']:.2f} sag {r['f_sag']:.2f} WFNO {r['wfno']:.2f}  "
              f"pupil on SHS {50 / r['wfno'] / 0.075:.1f} lenslets  extraction {r['extraction']:.1f}  footprint {r['dm_foot_x']:.2f} x {r['dm_foot_y']:.2f}", flush=True)
print("measured (ring, 16:04): F tan %.2f sag %.2f area %.2f" % (MEAS["f_tan"], MEAS["f_sag"], MEAS["f_area"]))
(OUT / "zemax_now_ring23.json").write_text(json.dumps(res, indent=1, default=float))
