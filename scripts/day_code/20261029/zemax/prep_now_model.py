"""Prepare the CURRENT bench model as a .zmx copy for the sensitivity matrix (29 Oct 2026).

Same set-up as data/20261028/zemax/zemax_dm_stop_breakdown.py: references/zemax/261020_DMS_LAS_v0.zmx, configuration 2
(LO channel), MCE operands removed, ignored surfaces re-enabled (zero thickness, air), "EW dummy" air (no field lens),
single wavelength 0.6328 um, ray aiming Real, surface 9 thickness 238.97, "pupil plane" thickness -241.07, sphere
R -862.4 at 603.87 mm, Float By Stop Size with a circular stop on the DM, then QuickFocus (spot radial, centroid).

Extra steps for relay_align.zmodel.RelayModel: the other configurations are deleted (one configuration = LO) and an MCE
THIC 0 row is added (the fiber mover drives the object thickness through it). The DM is made the stop surface.

usage (from relay_align/): python data/20261029/zemax/prep_now_model.py STOP_DIAM_MM TAG [--fn F]
  --fn F : iterate the circular stop diameter so that WFNO = F (STOP_DIAM_MM is the start value)
Writes dsm_las_now_<TAG>.zmx and prep_<TAG>.json next to this script.
"""
import json
import sys
from pathlib import Path

import numpy as np
import zospy as zp

OUT = Path(__file__).resolve().parent; ROOT = OUT.parents[2]
D0, TAG = float(sys.argv[1]), sys.argv[2]
FN = float(sys.argv[sys.argv.index("--fn") + 1]) if "--fn" in sys.argv else None

zos = zp.ZOS(); oss = zos.connect("standalone")
oss.load(str(ROOT / "references" / "zemax" / "261020_DMS_LAS_v0.zmx"))
lde, mce, mfe = oss.LDE, oss.MCE, oss.MFE
print("configurations:", mce.NumberOfConfigurations, " MCE operands:", mce.NumberOfOperands)
mce.SetCurrentConfiguration(2); mce.RemoveOperandsAt(1, mce.NumberOfOperands)
reenabled = []
for k in range(lde.NumberOfSurfaces):
    s = lde.GetSurfaceAt(k)
    if s.TypeData.IgnoreSurface:
        reenabled.append((k, s.Comment.strip(), s.Thickness, s.Material))
        s.TypeData.IgnoreSurface = False; s.Thickness = 0.0; s.Material = ""
    if s.Comment.strip() == "EW dummy":
        s.Material = ""
print("re-enabled surfaces (index, comment, old thickness, old material):", reenabled)
W = oss.SystemData.Wavelengths
while W.NumberOfWavelengths > 1:
    W.RemoveWavelength(W.NumberOfWavelengths)
W.GetWavelength(1).Wavelength = 0.6328; W.GetWavelength(1).Weight = 1.0
oss.SystemData.RayAiming.RayAiming = zp.constants.SystemData.RayAimingMethod.Real
F = oss.SystemData.Fields
print("fields:", F.NumberOfFields, [(F.GetField(i).X, F.GetField(i).Y) for i in range(1, F.NumberOfFields + 1)],
      "field type", str(F.GetFieldType()))
by = {}
for i in range(lde.NumberOfSurfaces):
    by.setdefault(lde.GetSurfaceAt(i).Comment.strip(), i)
I_DM, I_SPH = by["DM"], by["Spherical M"]
lde.GetSurfaceAt(9).Thickness = 238.97
lde.GetSurfaceAt(by["pupil plane"]).Thickness = -241.07
lde.GetSurfaceAt(I_SPH).Radius = -862.4; lde.GetSurfaceAt(I_SPH - 2).Thickness = 603.87
lde.GetSurfaceAt(I_DM).IsStop = True
oss.SystemData.Aperture.ApertureType = zp.constants.SystemData.ZemaxApertureType.FloatByStopSize

# one configuration only (all operands are gone, so every configuration is now identical to config 2)
while mce.NumberOfConfigurations > 1:
    mce.DeleteConfiguration(mce.NumberOfConfigurations)
row = mce.GetOperandAt(1) if mce.NumberOfOperands >= 1 else mce.AddOperand()
row.ChangeType(zp.constants.Editors.MCE.MultiConfigOperandType.THIC); row.Param1 = 0
row.GetOperandCell(1).DoubleValue = lde.GetSurfaceAt(0).Thickness
print("after cleanup: configurations", mce.NumberOfConfigurations, "operands", mce.NumberOfOperands,
      "object thickness", lde.GetSurfaceAt(0).Thickness, "stop surface", lde.StopSurface)

MT = zp.constants.Editors.MFE.MeritOperandType


def quickfocus():
    qf = oss.Tools.OpenQuickFocus(); qf.Criterion = zp.constants.Tools.General.QuickFocusCriterion.SpotSizeRadial
    qf.UseCentroid = True; qf.RunAndWaitForCompletion(); qf.Close()


def wfno():
    return mfe.GetOperandValue(MT.WFNO, 0, 1, 0, 0, 0, 0, 0, 0)


def set_stop(d):
    lde.GetSurfaceAt(I_DM).SemiDiameter = d / 2


D = D0; set_stop(D); quickfocus(); f = wfno()
print(f"stop {D:.4f} mm -> WFNO {f:.4f}")
if FN:
    for _ in range(6):
        D = D * f / FN; set_stop(D); quickfocus(); f = wfno()
        print(f"stop {D:.4f} mm -> WFNO {f:.4f}")
        if abs(f - FN) < 1e-3:
            break

IMG = lde.NumberOfSurfaces - 1


def g(name, surf, px=0.0, py=0.0):
    return mfe.GetOperandValue(getattr(MT, name), surf, 1, 0, 0, px, py, 0, 0)


# working F/# per pupil axis from the global direction cosines of the marginal rays at the image (as 28 Oct script)
def fnum(surf):
    d = {k: np.array([g(q, surf, *p) for q in ("RAGA", "RAGB", "RAGC")])
         for k, p in {"x+": (1, 0), "x-": (-1, 0), "y+": (0, 1), "y-": (0, -1)}.items()}
    ang = lambda a, b: np.arccos(np.clip(a @ b, -1, 1)) / 2
    return 1 / (2 * np.sin(ang(d["x+"], d["x-"]))), 1 / (2 * np.sin(ang(d["y+"], d["y-"])))


I_OAP1, I_OAP2 = by["OAP1"], by["OAP2"]
hits = {n: {"x": g("REAX", i), "y": g("REAY", i), "z": g("REAZ", i)} for n, i in
        (("OAP1", I_OAP1), ("OAP2", I_OAP2), ("DM", I_DM), ("FOLD M", by["FOLD M"]), ("Spherical M", I_SPH))}
res = {"stop_diam_mm": D, "WFNO": f, "F_output_px_py": fnum(IMG - 1), "F_intermediate_px_py": fnum(I_OAP2),
       "last_thickness_after_quickfocus": lde.GetSurfaceAt(IMG - 1).Thickness,
       "chief_ray_local_hits_mm": hits, "reenabled": reenabled,
       "beam_on_DM_semi_px_py": [abs(g("REAX", I_DM, 1, 0) - g("REAX", I_DM, -1, 0)) / 2,
                                 abs(g("REAY", I_DM, 0, 1) - g("REAY", I_DM, 0, -1)) / 2],
       "beam_on_FOLD_semi_px_py": [abs(g("REAX", by["FOLD M"], 1, 0) - g("REAX", by["FOLD M"], -1, 0)) / 2,
                                   abs(g("REAY", by["FOLD M"], 0, 1) - g("REAY", by["FOLD M"], 0, -1)) / 2]}
print(json.dumps(res, indent=1, default=float))
zmx = OUT / f"dsm_las_now_{TAG}.zmx"
oss.save_as(str(zmx))
(OUT / f"prep_{TAG}.json").write_text(json.dumps(res, indent=1, default=float))
print("saved", zmx)
zos.disconnect()
