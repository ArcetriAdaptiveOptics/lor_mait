"""LAS design with fixed optics: only the sphere moves, the DM mask size sets the F/#.

Run from relay_align/ with relay_align_lab (zospy 2.2.0, OpticStudio 26.1.4). Base: 261020_DMS_LAS_v0.zmx,
config 2 (LO), 632.8 nm, field lens removed, MCE emptied, ignored surfaces made air t = 0, ray aiming Real,
geometry of the bench today: OAP1 -> DM = DM -> OAP2 = 225.38 mm (Zemax thickness), fibers/OAPs/fold unchanged.
Aperture: object-space NA (circular cone from the fiber -> circular collimated beam); the footprint on the DM
(AOI 15 deg) is then an ellipse, reported from the marginal rays (major axis must be <= 22.5 mm).
Extraction = fold-mirror centre -> focus (sum of thicknesses from the fold to the image, Quick Focus on the last one).
FINAL DESIGN: field lens IN (v0 EW dummy, N-BK7, 120 mm after the fold), evaluated at the LO focus at 1.5 um;
then the same mechanics at 632.8 nm with and without the field lens (alignment targets). Writes final_design.json, LAS_final_*.zmx.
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
        s.Comment = "EW dummy (field lens IN)"
by = {}
for i in range(lde.NumberOfSurfaces):
    by.setdefault(lde.GetSurfaceAt(i).Comment.strip(), i)
I_DM, I_PUP, I_SPH, I_FOLD = by["DM"], by["pupil plane"], by["Spherical M"], by["FOLD M"]
I_CB = I_SPH - 2
IMG = lde.NumberOfSurfaces - 1
lde.GetSurfaceAt(9).Thickness = DM0
lde.GetSurfaceAt(I_PUP).Thickness = -DM0
oss.SystemData.Wavelengths.GetWavelength(1).Wavelength = 0.6328
W_ = oss.SystemData.Wavelengths
while W_.NumberOfWavelengths > 1:                   # single wavelength: the field lens is chromatic
    W_.RemoveWavelength(W_.NumberOfWavelengths)
W_.GetWavelength(1).Weight = 1.0
W_.GetWavelength(1).MakePrimary()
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
I_FL = next(k for k in range(I_FOLD, IMG) if lde.GetSurfaceAt(k).Comment.startswith("EW dummy"))
WL = oss.SystemData.Wavelengths.GetWavelength(1)


def setup(wl_um, field_lens):
    WL.Wavelength = wl_um
    lde.GetSurfaceAt(I_FL).Material = "N-BK7" if field_lens else ""
    lde.GetSurfaceAt(I_FL).Comment = "EW dummy (field lens IN)" if field_lens else "EW dummy (field lens removed)"


out = {"field_lens_surface": I_FL, "cases": {}}
setup(1.5, True)
d = brentq(lambda d: calc(d, 0.07, 225.38)["extraction"] - 968.0, 450, 700, xtol=1e-3)
na = brentq(lambda na: calc(d, na)["fnum"] - 17.7, 0.02, 0.2, xtol=1e-7)
dm = brentq(lambda t: 1 / calc(d, na, t)["expp_m"] + 1 / 14.0, 150, 350, xtol=1e-3)
r = calc(d, na, dm); r["oap1_fiber_dy"] = (dm - DM0) / 2; r["wl_um"] = 1.5; r["field_lens"] = True
show("FINAL 1.5 um, field lens IN", r); out["cases"]["final_1500_FL"] = r
for wl, fl, key in ((0.6328, True, "align_633_FL"), (0.6328, False, "align_633_noFL"), (1.5, False, "check_1500_noFL")):
    setup(wl, fl)
    q = calc(d, na, dm); q["wl_um"] = wl; q["field_lens"] = fl; q["shs_pupil_mm"] = 50.0 / q["fnum"]
    q["shs_pupil_lenslets"] = q["shs_pupil_mm"] / 0.075
    show(f"same mechanics, {wl} um, field lens {'IN' if fl else 'OUT'}", q)
    print(f"      SHS pupil (f 50 mm): {q['shs_pupil_mm']:.3f} mm = {q['shs_pupil_lenslets']:.1f} lenslets")
    out["cases"][key] = q
(ROOT / "final_design.json").write_text(json.dumps(out, indent=1, default=float))


def save(wl, fl, name, note):
    setup(wl, fl); calc(d, na, dm)
    s = lde.GetSurfaceAt(I_DM)
    st = s.ApertureData.CreateApertureTypeSettings(zp.constants.Editors.LDE.SurfaceApertureTypes.EllipticalAperture)
    st._S_EllipticalAperture.XHalfWidth = r["dm_foot_x"] / 2 + 0.01; st._S_EllipticalAperture.YHalfWidth = r["dm_foot_y"] / 2 + 0.01
    s.ApertureData.ChangeApertureTypeSettings(st)
    while oss.MCE.NumberOfConfigurations > 1:
        oss.MCE.DeleteConfiguration(oss.MCE.NumberOfConfigurations)
    oss.MCE.RemoveOperandsAt(1, oss.MCE.NumberOfOperands)
    oss.SystemData.TitleNotes.Notes = note
    oss.save_as(str(ROOT / name)); print("saved", name)


save(1.5, True, "LAS_final_FL_1500nm.zmx",
     "FINAL LAS design 2026-10-21: field lens IN, LO focus at 1.5 um: F/17.7, exit pupil -14 m, extraction >= 967 mm. Ray aiming Real.")
save(0.6328, True, "LAS_final_FL_633nm_align.zmx", "Same mechanics as LAS_final_FL_1500nm, at 632.8 nm (HeNe alignment), field lens IN.")
save(0.6328, False, "LAS_final_noFL_633nm_align.zmx", "Same mechanics as LAS_final_FL_1500nm, at 632.8 nm, field lens OUT (alignment before inserting it).")
