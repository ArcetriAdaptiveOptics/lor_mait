"""List the surfaces of the current field-lens model at 632.8 nm and the no-field-lens model (26 Nov 2026, read-only).
usage: python list_surfaces.py -> list_surfaces.out next to this script"""
from pathlib import Path
import zospy as zp
OUT = Path(__file__).resolve().parent; ROOT = OUT.parents[2]
MODELS = [ROOT / "data/20261102/zemax/LAS_final_FL105_633nm_align.zmx",
          ROOT / "data/20261021/zemax/LAS_final_noFL_633nm_align.zmx"]
zos = zp.ZOS(); oss = zos.connect("standalone"); L = []
for m in MODELS:
    oss.load(str(m)); lde = oss.LDE; sd = oss.SystemData
    L.append(f"== {m.name}: aperture type {sd.Aperture.ApertureType}, value {sd.Aperture.ApertureValue}, "
             f"ray aiming {sd.RayAiming.RayAiming}, wl {sd.Wavelengths.GetWavelength(1).Wavelength}")
    for i in range(lde.NumberOfSurfaces):
        s = lde.GetSurfaceAt(i)
        L.append(f"{i:3d} {s.TypeName:22s} {s.Comment[:30]:30s} R {s.Radius:12.3f} t {s.Thickness:10.3f} "
                 f"mat {s.Material:10s} sd {s.SemiDiameter:8.3f} stop {s.IsStop}")
(OUT / "list_surfaces.out").write_text("\n".join(L) + "\n", encoding="utf-8"); print("\n".join(L))
