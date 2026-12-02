"""Re-open the saved .zmx files and read back F/#, exit pupil, extraction, DM footprint, vignetting."""
from pathlib import Path
import zospy as zp
ROOT = Path(__file__).resolve().parent
zos = zp.ZOS(); oss = zos.connect("standalone")
import sys
for f in (sys.argv[1:] or ["LAS_bench_now_d660.zmx", "LAS_design_E967_F17.7.zmx", "LAS_design_E967_F17.7_XPm14.zmx"]):
    oss.load(str(ROOT / f))
    lde, mfe = oss.LDE, oss.MFE
    MT = zp.constants.Editors.MFE.MeritOperandType; MC = zp.constants.Editors.MFE.MeritColumn
    by = {lde.GetSurfaceAt(i).Comment.strip(): i for i in range(lde.NumberOfSurfaces)}
    img = lde.NumberOfSurfaces - 1
    mfe.RemoveOperandsAt(1, mfe.NumberOfOperands)
    o = {n: mfe.AddOperand() for n in ("WFNO", "EXPP")}
    for n, op in o.items(): op.ChangeType(getattr(MT, n))
    v = {}
    for k, (px, py, q) in {"x+": (1, 0, "REAX"), "x-": (-1, 0, "REAX"), "y+": (0, 1, "REAY"), "y-": (0, -1, "REAY")}.items():
        op = mfe.AddOperand(); op.ChangeType(getattr(MT, q)); op.GetOperandCell(MC.Param1).IntegerValue = by["DM"]
        op.GetOperandCell(MC.Param2).IntegerValue = 1; op.GetOperandCell(MC.Param5).DoubleValue = px; op.GetOperandCell(MC.Param6).DoubleValue = py
        v[k] = op
    mfe.CalculateMeritFunction()
    ext = sum(lde.GetSurfaceAt(k).Thickness for k in range(by["FOLD M"], img))
    sd = oss.SystemData
    print(f"{f}: aperture {sd.Aperture.ApertureType} {sd.Aperture.ApertureValue:.5f}, ray aiming {sd.RayAiming.RayAiming}, "
          f"configs {oss.MCE.NumberOfConfigurations}, WFNO {o['WFNO'].Value:.3f}, EXPP {o['EXPP'].Value/1000:+.2f} m, "
          f"extraction {ext:.1f} mm, sphere d {lde.GetSurfaceAt(by['Spherical M']-2).Thickness:.2f}, "
          f"DM->OAP2 {-lde.GetSurfaceAt(by['pupil plane']).Thickness:.2f}, OAP1->DM {lde.GetSurfaceAt(9).Thickness:.2f}, "
          f"DM footprint {abs(v['x+'].Value-v['x-'].Value):.2f} x {abs(v['y+'].Value-v['y-'].Value):.2f} mm, "
          f"DM aperture {lde.GetSurfaceAt(by['DM']).ApertureData.CurrentType}, error/vignetted rays: "
          f"{[op.Value for op in v.values()].count(0.0)}")
