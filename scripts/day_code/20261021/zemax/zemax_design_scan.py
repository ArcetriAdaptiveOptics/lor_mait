"""LAS design with fixed optics: only the sphere moves, the DM mask size sets the F/#.

Run from relay_align/ with relay_align_lab (zospy 2.2.0, OpticStudio 26.1.4). Base: 261020_DMS_LAS_v0.zmx,
config 2 (LO), 632.8 nm, field lens removed, MCE emptied, ignored surfaces made air t = 0, ray aiming Real,
geometry of the bench today: OAP1 -> DM = DM -> OAP2 = 225.38 mm (Zemax thickness), fibers/OAPs/fold unchanged.
Aperture: object-space NA (circular cone from the fiber -> circular collimated beam); the footprint on the DM
(AOI 15 deg) is then an ellipse, reported from the marginal rays (major axis must be <= 22.5 mm).
Extraction = fold-mirror centre -> focus (sum of thicknesses from the fold to the image, Quick Focus on the last one).
Scan version: writes design_scan.json (data of the log figures) and LAS_bench_now_d660.zmx.
"""
import json
from pathlib import Path

import numpy as np
from scipy.optimize import brentq
import zospy as zp

ROOT = Path(__file__).resolve().parent
FN = str(ROOT.parents[2] / "references" / "zemax" / "261020_DMS_LAS_v0.zmx")
DM0 = 225.38
zos = zp.ZOS(); oss = zos.connect("standalone")
oss.load(FN)
lde, mce, mfe = oss.LDE, oss.MCE, oss.MFE
mce.SetCurrentConfiguration(2); mce.RemoveOperandsAt(1, mce.NumberOfOperands)
for k in range(lde.NumberOfSurfaces):
    s = lde.GetSurfaceAt(k)
    if s.TypeData.IgnoreSurface:
        s.TypeData.IgnoreSurface = False; s.Thickness = 0.0; s.Material = ""
    if s.Comment.strip() == "EW dummy":
        s.Material = ""; s.Comment = "EW dummy (field lens removed)"
by = {lde.GetSurfaceAt(i).Comment.strip(): i for i in range(lde.NumberOfSurfaces)}
I_DM, I_PUP, I_SPH, I_FOLD = by["DM"], by["pupil plane"], by["Spherical M"], by["FOLD M"]
I_CB = I_SPH - 2
IMG = lde.NumberOfSurfaces - 1
lde.GetSurfaceAt(9).Thickness = DM0
lde.GetSurfaceAt(I_PUP).Thickness = -DM0
oss.SystemData.Wavelengths.GetWavelength(1).Wavelength = 0.6328
oss.SystemData.RayAiming.RayAiming = zp.constants.SystemData.RayAimingMethod.Real
ap = oss.SystemData.Aperture
ap.ApertureType = zp.constants.SystemData.ZemaxApertureType.ObjectSpaceNA
MT = zp.constants.Editors.MFE.MeritOperandType
MC = zp.constants.Editors.MFE.MeritColumn
mfe.RemoveOperandsAt(1, mfe.NumberOfOperands)
ops = {}
for n in ("WFNO", "EXPP"):
    o = mfe.AddOperand(); o.ChangeType(getattr(MT, n)); ops[n] = o
rs = mfe.AddOperand(); rs.ChangeType(MT.RSCE)
rs.GetOperandCell(MC.Param1).IntegerValue = 6; rs.GetOperandCell(MC.Param2).IntegerValue = 1


def ray(surf, px, py, q):
    o = mfe.AddOperand(); o.ChangeType(getattr(MT, q))
    o.GetOperandCell(MC.Param1).IntegerValue = surf; o.GetOperandCell(MC.Param2).IntegerValue = 1
    o.GetOperandCell(MC.Param5).DoubleValue = float(px); o.GetOperandCell(MC.Param6).DoubleValue = float(py)
    return o


foot = {}
for name, surf in (("DM", I_DM), ("OAP1", 8), ("OAP2", by["OAP2"]), ("sphere", I_SPH)):
    foot[name] = {k: ray(surf, px, py, q) for k, (px, py, q) in
                  {"x+": (1, 0, "REAX"), "x-": (-1, 0, "REAX"), "y+": (0, 1, "REAY"), "y-": (0, -1, "REAY")}.items()}
img_rays = {k: [ray(IMG, px, py, q) for q in ("REAA", "REAB", "REAC")] for k, (px, py) in
            {"c": (0, 0), "x+": (1, 0), "x-": (-1, 0), "y+": (0, 1), "y-": (0, -1)}.items()}


def calc(d=None, na=None, dm=None, focus=True):
    if d is not None:
        lde.GetSurfaceAt(I_CB).Thickness = d
    if na is not None:
        ap.ApertureValue = na
    if dm is not None:
        lde.GetSurfaceAt(I_PUP).Thickness = -dm
        lde.GetSurfaceAt(9).Thickness = DM0 + (dm - DM0) * np.sqrt(3) / 2   # OAP1 + fibers moved in Y only
    if focus:
        qf = oss.Tools.OpenQuickFocus()
        qf.Criterion = zp.constants.Tools.General.QuickFocusCriterion.SpotSizeRadial
        qf.UseCentroid = True; qf.RunAndWaitForCompletion(); qf.Close()
    mfe.CalculateMeritFunction()
    fp = {n: (abs(f["x+"].Value - f["x-"].Value), abs(f["y+"].Value - f["y-"].Value)) for n, f in foot.items()}
    dirs = {k: np.array([o.Value for o in v]) for k, v in img_rays.items()}
    fx = 1 / (2 * np.sin(np.arccos(np.clip(dirs["x+"] @ dirs["x-"], -1, 1)) / 2))
    fy = 1 / (2 * np.sin(np.arccos(np.clip(dirs["y+"] @ dirs["y-"], -1, 1)) / 2))
    extraction = sum(lde.GetSurfaceAt(k).Thickness for k in range(I_FOLD, IMG))
    return {"d": lde.GetSurfaceAt(I_CB).Thickness, "na": ap.ApertureValue,
            "dm_oap2": -lde.GetSurfaceAt(I_PUP).Thickness, "oap1_dm": lde.GetSurfaceAt(9).Thickness,
            "fnum": ops["WFNO"].Value, "f_sag": fx, "f_tan": fy, "expp_m": ops["EXPP"].Value / 1000,
            "extraction": extraction, "rms_spot_um": rs.Value * 1000,
            "dm_foot_x": fp["DM"][0], "dm_foot_y": fp["DM"][1], "foot": fp}


def show(tag, r):
    print(f"{tag}: d {r['d']:.2f}  NA {r['na']:.5f}  F/{r['fnum']:.3f} (sag {r['f_sag']:.3f}, tan {r['f_tan']:.3f})  "
          f"extraction {r['extraction']:.1f}  XP {r['expp_m']:+.2f} m  DM footprint {r['dm_foot_x']:.2f} x {r['dm_foot_y']:.2f} mm "
          f"(beam {r['dm_foot_x']:.2f}, major/cos15 check {r['dm_foot_x']/np.cos(np.radians(15)):.2f})  "
          f"sphere footprint {r['foot']['sphere'][0]:.1f} mm  RMS spot {r['rms_spot_um']:.1f} um  DM->OAP2 {r['dm_oap2']:.2f}")



import sys
TODAY_BEAM = 18.4427           # mm on the DM, as in the files (stop semi-diameter 9.2213)
na0 = brentq(lambda na: calc(660.0, na, focus=False)["dm_foot_x"] - TODAY_BEAM, 0.02, 0.12, xtol=1e-7)
rows = []
for d in np.arange(570.0, 665.0, 5.0):
    r = calc(d, na0)
    na = brentq(lambda na: calc(d, na)["fnum"] - 17.7, 0.02, 0.2, xtol=1e-7)
    r17 = calc(d, na)
    xp2 = calc(d, na, 243.36)["expp_m"]; calc(d, na, DM0)
    rows.append({"d": d, "extraction": r["extraction"], "fnum_today_beam": r["fnum"], "xp_dm225": r["expp_m"],
                 "xp_dm243": xp2, "na_F17.7": na, "mask_minor_F17.7": r17["dm_foot_x"], "mask_major_F17.7": r17["dm_foot_y"]})
    print(rows[-1])
(ROOT / "design_scan.json").write_text(json.dumps({"na_today": na0, "rows": rows}, indent=1, default=float))
r = calc(660.0, na0, DM0)
oss.SystemData.TitleNotes.Notes = ("Bench 2026-10-21: optics as today, sphere 660 mm from the intermediate focus, beam 18.44 mm "
                                   "on the DM (object-space NA), no field lens, ray aiming Real.")
oss.save_as(str(ROOT / "LAS_bench_now_d660.zmx"))
print("bench model", r["fnum"], r["expp_m"], r["extraction"])
