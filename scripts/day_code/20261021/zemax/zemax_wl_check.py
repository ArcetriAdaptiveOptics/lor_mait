"""Wavelength table of the saved final model: number, primary, weights."""
from pathlib import Path
import zospy as zp
ROOT = Path(__file__).resolve().parent
zos = zp.ZOS(); oss = zos.connect("standalone")
for f in ("LAS_final_FL_1500nm.zmx",):
    oss.load(str(ROOT / f)); W = oss.SystemData.Wavelengths
    print(f, [(k, W.GetWavelength(k).Wavelength, W.GetWavelength(k).Weight, W.GetWavelength(k).IsPrimary) for k in range(1, W.NumberOfWavelengths + 1)])
