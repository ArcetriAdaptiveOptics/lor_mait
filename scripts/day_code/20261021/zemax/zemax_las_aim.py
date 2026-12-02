"""LAS bench in OpticStudio with ray aiming = Real (chief ray through the DM centre, marginal rays on the DM edge).

Run from relay_align/ with the relay_align_lab env (zospy 2.2.0, OpticStudio 26.1.4). Base: 261020_DMS_LAS_v0.zmx,
config 2 (LO), 632.8 nm, field lens (EW dummy) made air unless stated, MCE emptied, ignored surfaces made air
with t = 0, Quick Focus (RMS spot radial, centroid) on the last thickness. Writes las_aim.json and .zmx files.
"""
import json
import sys
from pathlib import Path

import numpy as np
from scipy.optimize import brentq
import zospy as zp

ROOT = Path(__file__).resolve().parent
FN = str(ROOT.parents[2] / "references" / "zemax" / "261020_DMS_LAS_v0.zmx")
zos = zp.ZOS(); oss = zos.connect("standalone")


def setup(field_lens=False, aim="Real"):
    oss.load(FN)
    lde, mce = oss.LDE, oss.MCE
    mce.SetCurrentConfiguration(2)
    mce.RemoveOperandsAt(1, mce.NumberOfOperands)
    for k in range(lde.NumberOfSurfaces):
        s = lde.GetSurfaceAt(k)
        if s.TypeData.IgnoreSurface:
            s.TypeData.IgnoreSurface = False; s.Thickness = 0.0; s.Material = ""
        if s.Comment.strip() == "EW dummy" and not field_lens:
            s.Material = ""
    oss.SystemData.Wavelengths.GetWavelength(1).Wavelength = 0.6328
    oss.SystemData.RayAiming.RayAiming = getattr(zp.constants.SystemData.RayAimingMethod, aim)
    MT = zp.constants.Editors.MFE.MeritOperandType
    mfe = oss.MFE; mfe.RemoveOperandsAt(1, mfe.NumberOfOperands)
    ops = {}
    for n in ("WFNO", "EXPP"):
        o = mfe.AddOperand(); o.ChangeType(getattr(MT, n)); ops[n] = o
    by = {}
    for i in range(lde.NumberOfSurfaces):
        by.setdefault(lde.GetSurfaceAt(i).Comment.strip(), i)
    return ops, by


def evaluate(ops, by, dm=None, d=None, quick_focus=True):
    lde = oss.LDE
    if dm is not None:
        lde.GetSurfaceAt(by["pupil plane"]).Thickness = -dm
    if d is not None:
        lde.GetSurfaceAt(by["Spherical M"] - 2).Thickness = d
    if quick_focus:
        qf = oss.Tools.OpenQuickFocus()
        qf.Criterion = zp.constants.Tools.General.QuickFocusCriterion.SpotSizeRadial
        qf.UseCentroid = True; qf.RunAndWaitForCompletion(); qf.Close()
    oss.MFE.CalculateMeritFunction()
    img = lde.NumberOfSurfaces - 1
    fold_focus = sum(lde.GetSurfaceAt(k).Thickness for k in range(by["FOLD M"], img))
    return {"dm_oap2": -lde.GetSurfaceAt(by["pupil plane"]).Thickness,
            "d": lde.GetSurfaceAt(by["Spherical M"] - 2).Thickness,
            "fnum": ops["WFNO"].Value, "expp_mm": ops["EXPP"].Value, "fold_focus_mm": fold_focus}


out = {"source": FN, "config": 2, "ray_aiming": "Real", "runs": [], "checks": {}}
# v0 as designed (field lens in), aiming off vs real
for aim in ("Off", "Real"):
    ops, by = setup(field_lens=True, aim=aim)
    out["checks"][f"v0_with_field_lens_aim_{aim}"] = evaluate(ops, by)
ops, by = setup(field_lens=False, aim="Real")
out["checks"]["v0_no_field_lens_aim_Real"] = evaluate(ops, by)
for k, v in out["checks"].items():
    print(f"{k:34s} F/{v['fnum']:.3f}  EXPP {v['expp_mm']/1000:+.2f} m  d {v['d']:.2f}  DM {v['dm_oap2']:.2f}  fold->focus {v['fold_focus_mm']:.1f}")

for dm in (225.38, 281.2499131691639):
    for d in [float(x) for x in range(560, 685, 5)]:
        out["runs"].append(evaluate(ops, by, dm, d))
    print("scan done", dm)

d177 = brentq(lambda d: evaluate(ops, by, 225.38, d)["fnum"] - 17.7, 600, 680, xtol=1e-3)
out["d_F17.7"] = d177
r = evaluate(ops, by, 225.38, d177)
print(f"\nF/17.7 at d = {d177:.2f} mm; fold->focus {r['fold_focus_mm']:.1f}; EXPP with DM 225.38: {r['expp_mm']/1000:+.2f} m")
for target in (-14000.0, 14000.0):
    try:
        t = brentq(lambda t: 1 / evaluate(ops, by, t, d177)["expp_mm"] - 1 / target, 150, 400, xtol=1e-3)
        out[f"dm_for_xp_{target/1000:+.0f}m"] = t
        print(f"  exit pupil {target/1000:+.0f} m at F/17.7: DM -> OAP2 {t:.2f} mm")
    except Exception as e:
        print("  no root", target, e)
dx = brentq(lambda d: evaluate(ops, by, 225.38, d)["fold_focus_mm"] - 996.6, 540, 700, xtol=1e-3)
r = evaluate(ops, by, 225.38, dx)
out["d_extraction_996.6"] = dx
print(f"fold->focus 996.6 mm: d = {dx:.2f} mm, F/{r['fnum']:.3f}")
(ROOT / "las_aim.json").write_text(json.dumps(out, indent=1))
