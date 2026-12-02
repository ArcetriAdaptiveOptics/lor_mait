"""Leave one configuration in the saved models (all were identical after emptying the MCE)."""
from pathlib import Path
import zospy as zp
ROOT = Path(__file__).resolve().parent
zos = zp.ZOS(); oss = zos.connect("standalone")
for f in ("LAS_bench_now_d660.zmx", "LAS_design_E967_F17.7.zmx", "LAS_design_E967_F17.7_XPm14.zmx"):
    oss.load(str(ROOT / f)); mce = oss.MCE
    while mce.NumberOfConfigurations > 1:
        mce.DeleteConfiguration(mce.NumberOfConfigurations)
    mce.RemoveOperandsAt(1, mce.NumberOfOperands)
    oss.save()
    print(f, "configs", mce.NumberOfConfigurations, "operands", mce.NumberOfOperands)
