"""Where does the F/# come from in the model? Same set-up as data/20261026/zemax/zemax_now_ring23.py (final-design
mechanics, circular 23 mm stop on the DM/flat surface, 632.8 nm, ray aiming Real, R = 862.4 mm, sphere at 603.87 mm),
plus: the surface list (comment, radius, conic, thickness, tilts), the angle of incidence of the chief ray on the
DM/flat, the beam size perpendicular to the beam just before OAP2 (to compare with the photo on mm paper), the F/# of
the cone at the intermediate focus (OAP2 alone) and at the output focus, and their ratio (relay magnification).
Run from relay_align/ with relay_align_lab. Writes zemax_ring23_breakdown.json.
"""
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
W.GetWavelength(1).Wavelength = 0.6328; W.GetWavelength(1).Weight = 1.0
oss.SystemData.RayAiming.RayAiming = zp.constants.SystemData.RayAimingMethod.Real
by = {}
for i in range(lde.NumberOfSurfaces):
    by.setdefault(lde.GetSurfaceAt(i).Comment.strip(), i)
I_DM, I_SPH = by["DM"], by["Spherical M"]; IMG = lde.NumberOfSurfaces - 1
lde.GetSurfaceAt(9).Thickness = 238.97
lde.GetSurfaceAt(by["pupil plane"]).Thickness = -241.07
oss.SystemData.Aperture.ApertureType = zp.constants.SystemData.ZemaxApertureType.FloatByStopSize
import sys as _s; AP = float(_s.argv[1]) if len(_s.argv) > 1 else 23.0; lde.GetSurfaceAt(I_DM).SemiDiameter = AP / 2
lde.GetSurfaceAt(I_SPH).Radius = -862.4; lde.GetSurfaceAt(I_SPH - 2).Thickness = 603.87
qf = oss.Tools.OpenQuickFocus(); qf.Criterion = zp.constants.Tools.General.QuickFocusCriterion.SpotSizeRadial
qf.UseCentroid = True; qf.RunAndWaitForCompletion(); qf.Close()

surfs = []
for i in range(lde.NumberOfSurfaces):
    s = lde.GetSurfaceAt(i); row = {"i": i, "comment": s.Comment.strip(), "type": str(s.Type), "radius": s.Radius,
                                    "conic": s.Conic, "thickness": s.Thickness, "material": s.Material, "semi": s.SemiDiameter}
    if "CoordinateBreak" in str(s.Type):
        row.update({f"par{k}": s.GetSurfaceCell(getattr(zp.constants.Editors.LDE.SurfaceColumn, f"Par{k}")).DoubleValue for k in range(1, 6)})
    surfs.append(row)
    tilts = ("pars " + " ".join("%.3f" % row["par%d" % k] for k in range(1, 6))) if "par1" in row else ""
    print(f"{i:3d} {row['comment'][:22]:22s} {row['type'].split('.')[-1][:16]:16s} R {row['radius']:10.3f} k {row['conic']:7.3f} "
          f"t {row['thickness']:9.3f} {tilts}")

MT = zp.constants.Editors.MFE.MeritOperandType; MC = zp.constants.Editors.MFE.MeritColumn
mfe.RemoveOperandsAt(1, mfe.NumberOfOperands)


def op(kind, surf, px=0.0, py=0.0):
    o = mfe.AddOperand(); o.ChangeType(getattr(MT, kind))
    o.GetOperandCell(MC.Param1).IntegerValue = surf; o.GetOperandCell(MC.Param2).IntegerValue = 1
    o.GetOperandCell(MC.Param5).DoubleValue = float(px); o.GetOperandCell(MC.Param6).DoubleValue = float(py)
    return o


def ray_dirs(surf):
    """direction cosines (global) after surface surf for the 4 marginal rays and the chief ray"""
    d = {}
    for k, (px, py) in {"x+": (1, 0), "x-": (-1, 0), "y+": (0, 1), "y-": (0, -1), "c": (0, 0)}.items():
        d[k] = [op(q, surf, px, py) for q in ("RAGA", "RAGB", "RAGC")]
    return d


def ray_pos(surf):
    d = {}
    for k, (px, py) in {"x+": (1, 0), "x-": (-1, 0), "y+": (0, 1), "y-": (0, -1), "c": (0, 0)}.items():
        d[k] = [op(q, surf, px, py) for q in ("RAGX", "RAGY", "RAGZ")]
    return d


wf = mfe.AddOperand(); wf.ChangeType(MT.WFNO)
# intermediate focus: the surface after OAP2 where the beam converges, take the hole surface if named, else search
names = [s["comment"] for s in surfs]
print("surface names:", names)
I_OAP2 = next(i for i, s in enumerate(surfs) if "OAP2" in s["comment"].upper() or "OAP 2" in s["comment"].upper())
D_before_oap2 = ray_pos(I_OAP2 - 1)                       # positions on the surface before OAP2 (collimated space)
dirs_dm, dirs_oap2, dirs_img = ray_dirs(I_DM - 1), ray_dirs(I_DM), ray_dirs(I_OAP2)
dirs_out = ray_dirs(IMG - 1)
mfe.CalculateMeritFunction()
val = lambda dd: {k: np.array([o.Value for o in v]) for k, v in dd.items()}
vin, vout = val(dirs_dm), val(dirs_oap2)
cos_i = np.clip(-vin["c"] @ vout["c"], -1, 1); inc = np.degrees(np.arccos(cos_i)) / 2
p = val(D_before_oap2); dc = val(dirs_oap2)["c"]


def perp_size(a, b, dirc):
    v = a - b; v = v - (v @ dirc) * dirc
    return np.linalg.norm(v)


beam_x, beam_y = perp_size(p["x+"], p["x-"], dc), perp_size(p["y+"], p["y-"], dc)


def fnum(dd):
    v = val(dd); ang = lambda a, b: np.arccos(np.clip(a @ b, -1, 1)) / 2
    return 1 / (2 * np.sin(ang(v["x+"], v["x-"]))), 1 / (2 * np.sin(ang(v["y+"], v["y-"])))


f_int = fnum(dirs_img); f_out = fnum(dirs_out)
res = {"incidence_on_dm_deg": inc, "beam_before_oap2_mm": {"px": beam_x, "py": beam_y},
       "F_intermediate": {"px": f_int[0], "py": f_int[1]}, "F_output": {"px": f_out[0], "py": f_out[1]},
       "magnification": {"px": f_out[0] / f_int[0], "py": f_out[1] / f_int[1]}, "WFNO": wf.Value, "surfaces": surfs,
       "I_OAP2": I_OAP2}
print(json.dumps({k: v for k, v in res.items() if k != "surfaces"}, indent=1, default=float))
(OUT / f"zemax_stop{AP:.1f}_breakdown.json").write_text(json.dumps(res, indent=1, default=float))
