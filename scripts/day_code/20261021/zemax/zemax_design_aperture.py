"""LAS design with fixed optics: only the sphere moves, the DM mask size sets the F/#.

Run from relay_align/ with relay_align_lab (zospy 2.2.0, OpticStudio 26.1.4). Base: 261020_DMS_LAS_v0.zmx,
config 2 (LO), 632.8 nm, field lens removed, MCE emptied, ignored surfaces made air t = 0, ray aiming Real,
geometry of the bench today: OAP1 -> DM = DM -> OAP2 = 225.38 mm (Zemax thickness), fibers/OAPs/fold unchanged.
Aperture: object-space NA (circular cone from the fiber -> circular collimated beam); the footprint on the DM
(AOI 15 deg) is then an ellipse, reported from the marginal rays (major axis must be <= 22.5 mm).
Extraction = fold-mirror centre -> focus (sum of thicknesses from the fold to the image, Quick Focus on the last one).
Writes design_aperture.json and LAS_design_*.zmx.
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
if "--save-only" in sys.argv:
    out = json.loads((ROOT / "design_aperture.json").read_text())
else:
    out = {"base": FN, "notes": __doc__, "cases": {}}
if "--save-only" not in sys.argv:
    # 0. today's beam (18.44 mm on the DM): NA that reproduces it, to compare with the float-by-stop model
    na0 = brentq(lambda na: calc(660.0, na, focus=False)["dm_foot_x"] - 18.4427, 0.02, 0.12, xtol=1e-7)
    r = calc(660.0, na0); show("today beam 18.44, d 660", r); out["cases"]["today_d660"] = r
    # 1. extraction vs d (aperture independent)
    def d_for_extraction(E):
        return brentq(lambda d: calc(d, na0)["extraction"] - E, 560, 640, xtol=1e-3)
    # 2. designs: extraction E, F/17.7 by the DM mask size
    for E in (968.0, 980.0, 1000.0):          # 968 = requirement 967 + 1 mm margin (case key "E967")
        d = d_for_extraction(E)
        na = brentq(lambda na: calc(d, na)["fnum"] - 17.7, 0.02, 0.15, xtol=1e-7)
        r = calc(d, na); show(f"E >= {E:.0f}", r); out["cases"]["E967_F17.7" if E == 968.0 else f"E{E:.0f}_F17.7"] = r
    # 3. largest extraction at F/17.7 with the DM mask major axis 22.5 mm (beam 22.5 cos 15)
    def major(na, d):
        return calc(d, na, focus=False)["dm_foot_y"]
    def fn_at_max_mask(d):
        na = brentq(lambda na: major(na, d) - 22.5, 0.02, 0.15, xtol=1e-7)
        return calc(d, na)["fnum"] - 17.7
    dmax = brentq(fn_at_max_mask, 560, 640, xtol=1e-3)
    na = brentq(lambda na: major(na, dmax) - 22.5, 0.02, 0.15, xtol=1e-7)
    r = calc(dmax, na); show("limit: mask major 22.5", r); out["cases"]["limit_mask22.5_F17.7"] = r
    # 4. exit pupil -14 m for the E = 967 design: DM shift needed (OAP1 + fibers in Y)
    base = out["cases"]["E967_F17.7"]
    try:
        dm14 = brentq(lambda t: 1 / calc(base["d"], base["na"], t)["expp_m"] + 1 / 14.0, 200, 300, xtol=1e-3)
        r = calc(base["d"], base["na"], dm14); show("E 967 + XP -14 m", r); out["cases"]["E967_F17.7_XPm14"] = r
        out["cases"]["E967_F17.7_XPm14"]["oap1_fiber_dy"] = (dm14 - DM0) / 2
    except Exception as e:
        print("no -14 m root", e)
    calc(base["d"], base["na"], DM0)
    (ROOT / "design_aperture.json").write_text(json.dumps(out, indent=1, default=float))


def save(case, name, note):
    c = out["cases"][case]
    calc(c["d"], c["na"], c["dm_oap2"])
    s = lde.GetSurfaceAt(I_DM)
    # elliptical mask on the DM, as in the lab (major axis in the tilt plane); checks there is no vignetting
    st = s.ApertureData.CreateApertureTypeSettings(zp.constants.Editors.LDE.SurfaceApertureTypes.EllipticalAperture)
    ea = st._S_EllipticalAperture
    ea.XHalfWidth = c["dm_foot_x"] / 2 + 0.01
    ea.YHalfWidth = c["dm_foot_y"] / 2 + 0.01
    s.ApertureData.ChangeApertureTypeSettings(st)
    oss.SystemData.TitleNotes.Notes = note
    oss.save_as(str(ROOT / name))
    print("saved", name)


save("E967_F17.7", "LAS_design_E967_F17.7.zmx",
     "LAS design 2026-10-21: optics as on the bench (DM, OAPs, fibers, fold unchanged), sphere moved, DM mask sized "
     "for F/17.7, extraction fold -> focus >= 967 mm (968 nominal). Ray aiming Real, aperture = object-space NA, elliptical mask on the DM.")
if "E967_F17.7_XPm14" in out["cases"]:
    save("E967_F17.7_XPm14", "LAS_design_E967_F17.7_XPm14.zmx",
         "As LAS_design_E967_F17.7 plus DM moved along the OAP2 leg (OAP1 + fibers in Y) for exit pupil -14 m.")
