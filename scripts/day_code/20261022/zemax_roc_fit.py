"""Sphere RoC that makes the model F/# match the SHS (2026-10-22 step 0, flat mirror, circular 19.3 mm mask).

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

ROOT = Path(__file__).resolve().parents[2]
OUT = Path(__file__).resolve().parent
MEAS = {"f_tan": 50 / (45.5 * 0.075), "f_sag": 50 / (48.7 * 0.075), "f_area": 50 / (47.1 * 0.075)}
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
lde.GetSurfaceAt(9).Thickness = 225.38
lde.GetSurfaceAt(by["pupil plane"]).Thickness = -225.38
ap = oss.SystemData.Aperture
ap.ApertureType = zp.constants.SystemData.ZemaxApertureType.FloatByStopSize
lde.GetSurfaceAt(I_DM).SemiDiameter = 19.3 / 2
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


out = {"measured": MEAS, "notes": __doc__, "rows": [], "fits": {}}
for R in (840.0, 862.4, 880.0, 900.0, 920.0):
    r = calc(R, 660.0); out["rows"].append(r)
    print(f"R {R:6.1f}  d 660: F tan {r['f_tan']:.2f}  sag {r['f_sag']:.2f}  WFNO {r['wfno']:.2f}  "
          f"sphere->focus {r['sphere_focus']:.0f} mm (extraction {r['extraction']:.0f})  DM footprint {r['dm_foot_x']:.2f} x {r['dm_foot_y']:.2f}")
print(f"measured: F tan {MEAS['f_tan']:.2f}, sag {MEAS['f_sag']:.2f}, area-equivalent {MEAS['f_area']:.2f}; tape sphere->focus ~1260 mm")
for key, target, label in (("f_tan", MEAS["f_tan"], "tangential"), ("f_sag", MEAS["f_sag"], "sagittal"),
                           ("wfno", MEAS["f_area"], "mean (WFNO vs area-equivalent)")):
    try:
        R = brentq(lambda R: calc(R, 660.0)[key] - target, 700, 1200, xtol=0.05)
        r = calc(R, 660.0); out["fits"][key] = r
        print(f"RoC for the {label} F/# at d = 660: R = {R:.1f} mm -> sphere->focus {r['sphere_focus']:.0f} mm")
    except Exception as e:
        print("no root", key, e)
# alternative: RoC and d that match both the SHS F/# (mean) and the tape focus 1260 mm
try:
    def resid(R):
        d = brentq(lambda d: calc(R, d)["sphere_focus"] - 1260.0, 550, 800, xtol=0.05)
        return calc(R, d)["wfno"] - MEAS["f_area"]
    R = brentq(resid, 700, 1200, xtol=0.1)
    d = brentq(lambda d: calc(R, d)["sphere_focus"] - 1260.0, 550, 800, xtol=0.05)
    r = calc(R, d); out["fits"]["mean_and_focus_1260"] = r
    print(f"RoC matching the mean F/# AND sphere->focus 1260 mm: R = {R:.1f} mm with d = {d:.1f} mm")
except Exception as e:
    print("no joint root", e)
(OUT / "zemax_roc_fit.json").write_text(json.dumps(out, indent=1, default=float))
