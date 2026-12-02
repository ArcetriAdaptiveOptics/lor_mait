"""Bench model with today's DM mask 20.0 x 19.3 mm (elliptical aperture on the DM), sphere 660 mm.
The fiber NA fills the major axis (minor footprint 19.13 < 19.3: no clipping). Run from relay_align/."""
import json
from pathlib import Path
import zospy as zp
ROOT = Path(__file__).resolve().parent
TM = json.loads((ROOT / "today_mask.json").read_text())
zos = zp.ZOS(); oss = zos.connect("standalone")
oss.load(str(ROOT / "LAS_bench_now_d660.zmx"))
oss.SystemData.Aperture.ApertureValue = TM["na_tan"]
lde = oss.LDE
by = {lde.GetSurfaceAt(i).Comment.strip(): i for i in range(lde.NumberOfSurfaces)}
s = lde.GetSurfaceAt(by["DM"])
st = s.ApertureData.CreateApertureTypeSettings(zp.constants.Editors.LDE.SurfaceApertureTypes.EllipticalAperture)
st._S_EllipticalAperture.XHalfWidth = 19.3 / 2; st._S_EllipticalAperture.YHalfWidth = 20.0 / 2
s.ApertureData.ChangeApertureTypeSettings(st)
qf = oss.Tools.OpenQuickFocus(); qf.Criterion = zp.constants.Tools.General.QuickFocusCriterion.SpotSizeRadial
qf.UseCentroid = True; qf.RunAndWaitForCompletion(); qf.Close()
oss.SystemData.TitleNotes.Notes = ("Bench 2026-10-21: optics as today, sphere 660 mm from the intermediate focus, DM mask 20.0 x 19.3 mm "
                                   "(elliptical aperture on the DM), no field lens, ray aiming Real.")
oss.save()
print("saved")
