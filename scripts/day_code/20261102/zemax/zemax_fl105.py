"""Field lens moved from 120 mm to 105 mm after the holed fold mirror (user request, 2 Nov 2026).

Base: the 21 Oct final design (data/20261021/zemax/LAS_final_FL_1500nm.zmx and LAS_final_FL_633nm_align.zmx,
written by data/20261021/zemax/zemax_final_design.py). Everything else fixed: fibers, OAPs, DM mask (aperture NA),
sphere at 603.91 mm, fold. The lens is moved toward the fold by 15 mm and the downstream planes of the LOR volume
stay where they are:
  surface after FOLD M (coordinate break)  120 -> 105 mm
  lens rear -> 'LOR volume top'            67.113 -> 82.113 mm
then Quick Focus (spot radial, centroid) on the last thickness, as in the 21 Oct script.
Reported for both positions (120 re-evaluated, 105 new): F/# (WFNO and from the image-space marginal-ray cone,
sag / tan), exit pupil (EXPP), extraction = fold centre -> focus (sum of thicknesses), RMS spot, beam footprint on
the field lens. Ray aiming Real (as saved). Writes fl105.json and LAS_final_FL105_*.zmx next to this script.
Run from the repo root with the relay_align_lab env (zospy 2.2.0, OpticStudio 26.1.4).
"""
import json
from pathlib import Path

import numpy as np
import zospy as zp

OUT = Path(__file__).resolve().parent
ROOT = OUT.parents[2]
SRC = ROOT / "data" / "20261021" / "zemax"
CASES = (("LAS_final_FL_1500nm.zmx", "LAS_final_FL105_1500nm.zmx"),
         ("LAS_final_FL_633nm_align.zmx", "LAS_final_FL105_633nm_align.zmx"))
NEW_POS = 105.0

zos = zp.ZOS(); oss = zos.connect("standalone")
MT = zp.constants.Editors.MFE.MeritOperandType
MC = zp.constants.Editors.MFE.MeritColumn


def evaluate(lde, mfe, idx):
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

    img = {k: [ray(idx["IMG"], px, py, q) for q in ("REAA", "REAB", "REAC")]
           for k, (px, py) in {"x+": (1, 0), "x-": (-1, 0), "y+": (0, 1), "y-": (0, -1)}.items()}
    fl = {k: ray(idx["FL"], px, py, q) for k, (px, py, q) in
          {"x+": (1, 0, "REAX"), "x-": (-1, 0, "REAX"), "y+": (0, 1, "REAY"), "y-": (0, -1, "REAY")}.items()}
    mfe.CalculateMeritFunction()
    d = {k: np.array([o.Value for o in v]) for k, v in img.items()}
    f_sag = 1 / (2 * np.sin(np.arccos(np.clip(d["x+"] @ d["x-"], -1, 1)) / 2))
    f_tan = 1 / (2 * np.sin(np.arccos(np.clip(d["y+"] @ d["y-"], -1, 1)) / 2))
    return {"fold_to_lens_mm": lde.GetSurfaceAt(idx["FOLD"] + 1).Thickness,
            "lens_to_LOR_top_mm": lde.GetSurfaceAt(idx["FL"] + 1).Thickness,
            "last_thickness_mm": lde.GetSurfaceAt(idx["IMG"] - 1).Thickness,
            "fnum": ops["WFNO"].Value, "f_sag": f_sag, "f_tan": f_tan,
            "expp_m": ops["EXPP"].Value / 1000,
            "extraction_mm": sum(lde.GetSurfaceAt(k).Thickness for k in range(idx["FOLD"], idx["IMG"])),
            "rms_spot_um": rs.Value * 1000,
            "fl_footprint_x_mm": abs(fl["x+"].Value - fl["x-"].Value),
            "fl_footprint_y_mm": abs(fl["y+"].Value - fl["y-"].Value),
            "fl_semidiameter_mm": lde.GetSurfaceAt(idx["FL"]).SemiDiameter}


def quick_focus():
    qf = oss.Tools.OpenQuickFocus()
    qf.Criterion = zp.constants.Tools.General.QuickFocusCriterion.SpotSizeRadial
    qf.UseCentroid = True; qf.RunAndWaitForCompletion(); qf.Close()


out = {}
for src, dst in CASES:
    oss.load(str(SRC / src))
    lde, mfe = oss.LDE, oss.MFE
    by = {}
    for i in range(lde.NumberOfSurfaces):
        by.setdefault(lde.GetSurfaceAt(i).Comment.strip(), i)
    idx = {"FOLD": by["FOLD M"], "IMG": lde.NumberOfSurfaces - 1,
           "FL": next(k for k in range(lde.NumberOfSurfaces) if lde.GetSurfaceAt(k).Comment.startswith("EW dummy"))}
    assert idx["FL"] == idx["FOLD"] + 2 and lde.GetSurfaceAt(idx["FOLD"] + 1).TypeName == "Coordinate Break"
    old = lde.GetSurfaceAt(idx["FOLD"] + 1).Thickness
    quick_focus()
    r120 = evaluate(lde, mfe, idx)
    dz = NEW_POS - old
    lde.GetSurfaceAt(idx["FOLD"] + 1).Thickness = NEW_POS
    lde.GetSurfaceAt(idx["FL"] + 1).Thickness -= dz           # LOR planes fixed: lens moves, not the volume
    quick_focus()
    r105 = evaluate(lde, mfe, idx)
    wl = oss.SystemData.Wavelengths.GetWavelength(1).Wavelength
    out[dst] = {"source": f"data/20261021/zemax/{src}", "wl_um": wl, "fl_120": r120, "fl_105": r105}
    for tag, r in (("120", r120), ("105", r105)):
        print(f"{src} [{wl} um] FL at {tag} mm: F/{r['fnum']:.3f} (sag {r['f_sag']:.3f}, tan {r['f_tan']:.3f})  "
              f"XP {r['expp_m']:+.2f} m  extraction {r['extraction_mm']:.1f} mm  RMS spot {r['rms_spot_um']:.2f} um  "
              f"beam on FL {r['fl_footprint_x_mm']:.1f} x {r['fl_footprint_y_mm']:.1f} mm (lens semi-dia "
              f"{r['fl_semidiameter_mm']:.1f})  last t {r['last_thickness_mm']:.3f}")
    mfe.RemoveOperandsAt(1, mfe.NumberOfOperands)
    oss.SystemData.TitleNotes.Notes = (
        f"{dst}: copy of {src} (21 Oct 2026 final design) with the field lens moved from 120 to 105 mm after the "
        f"holed fold mirror (2 Nov 2026); LOR planes fixed, Quick Focus. Script data/20261102/zemax/zemax_fl105.py.")
    oss.save_as(str(OUT / dst)); print("saved", dst)

(OUT / "fl105.json").write_text(json.dumps(out, indent=1, default=float))
