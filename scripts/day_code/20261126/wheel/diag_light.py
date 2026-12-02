"""Is there HeNe light on the SHS? (26 Nov 2026 12:15, log 20261126 §4): shutter state, wheel position, raw SHS frame
statistics at the current exposure and at 10 ms; exposure restored. Writes diag_light.out next to this script."""
import sys, time
from pathlib import Path
import numpy as np, yaml
OUT = Path(__file__).resolve().parent; ROOT = OUT.parents[2]; sys.path.insert(0, str(ROOT))
from relay_align.lab.fw102c import FW102C
from relay_align.lab.ksc101 import KSC101
from relay_align.lab.shs_robust import PF, ShsLink, read_frame
cfg = yaml.safe_load((ROOT / "lab" / "lab_config.yaml").read_text()); L = []
def p(*a):
    t = time.strftime("%H:%M:%S ") + " ".join(str(x) for x in a); print(t, flush=True); L.append(t)
sh = KSC101(cfg["devices"]["shutter"]["serial"]); sh.open(); p("shutter open:", sh.is_open()); sh.close()
wc = cfg["devices"]["filter_wheel"]; fw = FW102C(wc["ftdi_serial"], wc["positions"]); fw.open(); p("wheel:", fw.move(1)); fw.close()
s = ShsLink(timeout_s=60); s.connect(); s.use_items(list(PF)); shu0 = float(s.cam()["SHU"]); p("SHU", shu0)
for t in (shu0, 10000.0):
    s.set_cam("SHU", round(t)); s.grab()
    f = read_frame(s.grab_save(OUT / f"diag_{round(t)}.big"))
    p(f"t {t:.0f} us: min {f.min():.0f} median {np.median(f):.0f} p99.9 {np.percentile(f, 99.9):.0f} max {f.max():.0f}")
s.set_cam("SHU", round(shu0)); p("restored SHU", shu0)
(OUT / "diag_light.out").write_text("\n".join(L) + "\n")
