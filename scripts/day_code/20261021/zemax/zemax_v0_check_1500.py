"""v0 as designed (config 2 LO, field lens in, its geometry), single wavelength 1.5 um: ray aiming Off vs Real."""
from pathlib import Path
import zospy as zp
FN = str(Path(__file__).resolve().parents[2].parent / "references" / "zemax" / "261020_DMS_LAS_v0.zmx")
zos = zp.ZOS(); oss = zos.connect("standalone")
for aim in ("Off", "Real"):
    oss.load(FN); mce = oss.MCE; mce.SetCurrentConfiguration(2); mce.RemoveOperandsAt(1, mce.NumberOfOperands)
    lde = oss.LDE
    for k in range(lde.NumberOfSurfaces):
        s = lde.GetSurfaceAt(k)
        if s.TypeData.IgnoreSurface: s.TypeData.IgnoreSurface = False; s.Thickness = 0.0; s.Material = ""
    W = oss.SystemData.Wavelengths
    while W.NumberOfWavelengths > 1: W.RemoveWavelength(W.NumberOfWavelengths)
    W.GetWavelength(1).Wavelength = 1.5; W.GetWavelength(1).Weight = 1.0
    oss.SystemData.RayAiming.RayAiming = getattr(zp.constants.SystemData.RayAimingMethod, aim)
    MT = zp.constants.Editors.MFE.MeritOperandType; mfe = oss.MFE; mfe.RemoveOperandsAt(1, mfe.NumberOfOperands)
    o = {n: mfe.AddOperand() for n in ("WFNO", "EXPP")}
    for n, op in o.items(): op.ChangeType(getattr(MT, n))
    qf = oss.Tools.OpenQuickFocus(); qf.Criterion = zp.constants.Tools.General.QuickFocusCriterion.SpotSizeRadial
    qf.UseCentroid = True; qf.RunAndWaitForCompletion(); qf.Close(); mfe.CalculateMeritFunction()
    print(f"v0 as designed, 1.5 um, field lens in, ray aiming {aim}: F/{o['WFNO'].Value:.2f}, exit pupil {o['EXPP'].Value/1000:+.2f} m")
