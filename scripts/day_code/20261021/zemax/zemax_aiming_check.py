"""Ray aiming Off vs Real on v0 (config 2, no field lens, d = 596.53 mm): F/#, exit pupil and its dependence on
the OAP1 -> DM distance (surface 9). Run from relay_align/ with relay_align_lab. Output: zemax_aiming_check.out"""
import json, zospy as zp
FN = r"C:\Users\labot\git\relay_align\references\zemax\261020_DMS_LAS_v0.zmx"
zos = zp.ZOS(); oss = zos.connect("standalone"); oss.load(FN)
MT = zp.constants.Editors.MFE.MeritOperandType
lde, mce, mfe = oss.LDE, oss.MCE, oss.MFE
mce.SetCurrentConfiguration(2); mce.RemoveOperandsAt(1, mce.NumberOfOperands)
for k in range(lde.NumberOfSurfaces):
    s = lde.GetSurfaceAt(k)
    if s.TypeData.IgnoreSurface: s.TypeData.IgnoreSurface = False; s.Thickness = 0.0; s.Material = ""
    if s.Comment.strip() == "EW dummy": s.Material = ""
oss.SystemData.Wavelengths.GetWavelength(1).Wavelength = 0.6328
mfe.RemoveOperandsAt(1, mfe.NumberOfOperands)
ops = {n: mfe.AddOperand() for n in ("WFNO", "EXPP")}
for n, o in ops.items(): o.ChangeType(getattr(MT, n))
print("v0 surfaces 20-29:", [(k, lde.GetSurfaceAt(k).Comment, round(lde.GetSurfaceAt(k).Thickness, 3)) for k in range(19, 30)])
lde.GetSurfaceAt(23).Thickness = 596.53
def ev(lbl):
    qf = oss.Tools.OpenQuickFocus(); qf.Criterion = zp.constants.Tools.General.QuickFocusCriterion.SpotSizeRadial
    qf.UseCentroid = True; qf.RunAndWaitForCompletion(); qf.Close(); mfe.CalculateMeritFunction()
    print(f"{lbl}: F/{ops['WFNO'].Value:.3f} EXPP {ops['EXPP'].Value/1000:+.2f} m")
print("ray aiming in file:", oss.SystemData.RayAiming.RayAiming)
mt = zp.constants.Editors.MFE.MeritOperandType; MC = zp.constants.Editors.MFE.MeritColumn
# chief ray of the full field at the DM: where does it hit (should be 0,0)?
cx = mfe.AddOperand(); cx.ChangeType(mt.REAY); cx.GetOperandCell(MC.Param1).IntegerValue = 11; cx.GetOperandCell(MC.Param2).IntegerValue = 1; cx.GetOperandCell(MC.Param4).DoubleValue = 1.0
for aim in ("Off", "Real"):
    oss.SystemData.RayAiming.RayAiming = getattr(zp.constants.SystemData.RayAimingMethod, aim)
    for t9 in (273.76477034705493, 225.38):
        lde.GetSurfaceAt(9).Thickness = t9
        ev(f"ray aiming {aim:4s} t9 {t9:7.2f}")
        print(f"     chief ray (Hy=1) height on the DM: {cx.Value*1000:+.1f} um")
