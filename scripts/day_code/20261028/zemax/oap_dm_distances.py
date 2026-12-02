"""Distances along the chief ray between the OAP1 / OAP2 reflecting surfaces (where the chief ray hits them, i.e. the
centre of the off-axis segment) and the DM centre, in the final-design model (same set-up as
data/20261027/zemax/zemax_ring23_breakdown.py: OAP1 -> DM thickness 238.97 mm, DM -> OAP2 241.07 mm). Global
coordinates of the chief ray (RAGX/Y/Z) at OAP1, DM, OAP2; also the off-axis distance and sag of the segment centre.
Run from relay_align/ with relay_align_lab. Writes oap_dm_distances.json."""
import json
from pathlib import Path

import numpy as np
import zospy as zp

ROOT = Path(__file__).resolve().parents[3]; OUT = Path(__file__).resolve().parent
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
W.GetWavelength(1).Wavelength = 0.6328
oss.SystemData.RayAiming.RayAiming = zp.constants.SystemData.RayAimingMethod.Real
by = {}
for i in range(lde.NumberOfSurfaces):
    by.setdefault(lde.GetSurfaceAt(i).Comment.strip(), i)
lde.GetSurfaceAt(9).Thickness = 238.97
lde.GetSurfaceAt(by["pupil plane"]).Thickness = -241.07
oss.SystemData.Aperture.ApertureType = zp.constants.SystemData.ZemaxApertureType.FloatByStopSize
lde.GetSurfaceAt(by["DM"]).SemiDiameter = 11.5
MT = zp.constants.Editors.MFE.MeritOperandType; MC = zp.constants.Editors.MFE.MeritColumn
mfe.RemoveOperandsAt(1, mfe.NumberOfOperands)


def g(surf):
    ops = []
    for q in ("RAGX", "RAGY", "RAGZ"):
        o = mfe.AddOperand(); o.ChangeType(getattr(MT, q))
        o.GetOperandCell(MC.Param1).IntegerValue = surf; o.GetOperandCell(MC.Param2).IntegerValue = 1
        ops.append(o)
    return ops


I1, IDM, I2 = by["OAP1"], by["DM"], by["OAP2"]
loc = {"OAP1": (g(I1), I1), "DM": (g(IDM), IDM), "OAP2": (g(I2), I2)}
ly = {}
for k, i in (("OAP1", I1), ("OAP2", I2)):
    o = mfe.AddOperand(); o.ChangeType(MT.REAY); o.GetOperandCell(MC.Param1).IntegerValue = i; o.GetOperandCell(MC.Param2).IntegerValue = 1
    oz = mfe.AddOperand(); oz.ChangeType(MT.REAZ); oz.GetOperandCell(MC.Param1).IntegerValue = i; oz.GetOperandCell(MC.Param2).IntegerValue = 1
    ly[k] = (o, oz)
mfe.CalculateMeritFunction()
P = {k: np.array([o.Value for o in v[0]]) for k, v in loc.items()}
res = {"OAP1_to_DM_mm": float(np.linalg.norm(P["DM"] - P["OAP1"])), "DM_to_OAP2_mm": float(np.linalg.norm(P["OAP2"] - P["DM"])),
       "chief_ray_local_y_z_on_OAP1": [ly["OAP1"][0].Value, ly["OAP1"][1].Value],
       "chief_ray_local_y_z_on_OAP2": [ly["OAP2"][0].Value, ly["OAP2"][1].Value],
       "global_xyz": {k: v.tolist() for k, v in P.items()}, "zemax_thickness_OAP1_DM": 238.97, "zemax_thickness_DM_OAP2": 241.07}
print(json.dumps(res, indent=1, default=float))
(OUT / "oap_dm_distances.json").write_text(json.dumps(res, indent=1, default=float))
