"""Explore 261020_DMS_LAS_v0.zmx configuration 1 (REF path through the dichroic): surfaces, MCE, system data."""
import zospy as zp
FN = r"C:\Users\labot\git\relay_align\references\zemax\261020_DMS_LAS_v0.zmx"
zos = zp.ZOS(); oss = zos.connect("standalone"); oss.load(FN)
lde, mce = oss.LDE, oss.MCE
print("configs", mce.NumberOfConfigurations, "MCE operands", mce.NumberOfOperands)
for i in range(1, mce.NumberOfOperands + 1):
    op = mce.GetOperandAt(i)
    print(" MCE", i, op.Type, op.Param1, op.Param2, [op.GetOperandCell(c).Value for c in range(1, mce.NumberOfConfigurations + 1)])
sd = oss.SystemData
print("aperture", sd.Aperture.ApertureType, sd.Aperture.ApertureValue, "aiming", sd.RayAiming.RayAiming)
print("wavelengths", [sd.Wavelengths.GetWavelength(i).Wavelength for i in range(1, sd.Wavelengths.NumberOfWavelengths + 1)])
print("fields", [(sd.Fields.GetField(i).X, sd.Fields.GetField(i).Y) for i in range(1, sd.Fields.NumberOfFields + 1)])
mce.SetCurrentConfiguration(1)
for k in range(lde.NumberOfSurfaces):
    s = lde.GetSurfaceAt(k)
    print(f"{k:3d} {s.TypeName:22s} {s.Comment[:24]:24s} R={s.Radius:10.3f} t={s.Thickness:9.3f} mat={s.Material:8s} ign={s.TypeData.IgnoreSurface}")
