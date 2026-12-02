"""Field lens as built (Pecchioli test report TR_12-26-03-801-01_OC432.26, data/field lens/, 26 Nov 2026, log 20261126 §2):
R1 190.161 mm (design 190.000), R2 196.843 (196.859), centre thickness 15.17 (15.00); glass N-BK7 melt nd -0.00033 from
the catalogue (Schott report, not modelled: own estimate below). Loads the field-lens model at 632.8 nm (read-only, not
saved), Quick Focus, WFNO for design and as-built radii / thickness. The melt index (nd 0.00033 below the
catalogue) is emulated by evaluating at a longer wavelength where catalogue N-BK7 is 0.00033 lower (643.1 nm; the mirrors
are achromatic, only the lens depends on the wavelength). Writes zemax_fl_asbuilt.out next to this script."""
from pathlib import Path
import zospy as zp
OUT = Path(__file__).resolve().parent; ROOT = OUT.parents[2]
M = ROOT / "data/20261102/zemax/LAS_final_FL105_633nm_align.zmx"
zos = zp.ZOS(); oss = zos.connect("standalone"); L = []
MT = zp.constants.Editors.MFE.MeritOperandType


def wfno():
    qf = oss.Tools.OpenQuickFocus(); qf.Criterion = zp.constants.Tools.General.QuickFocusCriterion.SpotSizeRadial
    qf.UseCentroid = True; qf.RunAndWaitForCompletion(); qf.Close()
    mfe = oss.MFE; mfe.RemoveOperandsAt(1, mfe.NumberOfOperands); o = mfe.AddOperand(); o.ChangeType(MT.WFNO)
    mfe.CalculateMeritFunction(); v = o.Value; mfe.RemoveOperandsAt(1, mfe.NumberOfOperands); return v


def efl(r1, r2, t, n=1.51509):
    p = (n - 1) * (1 / r1 - 1 / r2 + (n - 1) * t / (n * r1 * r2)); return 1 / p


oss.load(str(M)); lde = oss.LDE; s1, s2 = lde.GetSurfaceAt(30), lde.GetSurfaceAt(31)
for tag, r1, r2, t in (("design", -190.0, -196.859, 15.0), ("as built", -190.161, -196.843, 15.17)):
    s1.Radius, s2.Radius, s1.Thickness = r1, r2, t
    L.append(f"{tag}: R1 {r1}, R2 {r2}, t {t}: WFNO {wfno():.4f} at 632.8 nm")
w = oss.SystemData.Wavelengths.GetWavelength(1)
for wl in (0.6431,):
    w.Wavelength = wl; L.append(f"as built, at {wl*1000:.1f} nm (catalogue n lower by about 0.00033 = melt offset): WFNO {wfno():.4f}")
w.Wavelength = 0.6328
(OUT / "zemax_fl_asbuilt.out").write_text("\n".join(L) + "\n"); print("\n".join(L))
