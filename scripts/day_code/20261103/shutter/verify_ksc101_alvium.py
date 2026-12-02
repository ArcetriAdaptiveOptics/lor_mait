"""Check with the Alvium (cam1) that KSC101 state ON = shutter open: frame statistics with the shutter OFF and ON.

Alvium via relay_align.lab.devices.VimbaCamera (lab_config devices.cam1, exposure from the config).
Saves nothing but this script's printout (verify.out). Leaves the shutter ON (open), as found before the probe.
"""
import time
from pathlib import Path
import numpy as np, yaml
from pylablib.devices import Thorlabs
from relay_align.lab.devices import VimbaCamera

OUT = Path(__file__).resolve().parent
ROOT = OUT.parents[2]
cfg = yaml.safe_load((ROOT / "lab" / "lab_config.yaml").read_text())
log = []
def p(*a):
    s = " ".join(str(x) for x in a); print(s); log.append(s)

sh = Thorlabs.BasicKinesisDevice("68800503")
cam = VimbaCamera(cfg["devices"]["cam1"])
try:
    p(time.strftime("%Y-%m-%d %H:%M:%S"), cam.open(), "exposure", cam.get_exposure_us(), "us")
    for st, name in ((0x02, "OFF"), (0x01, "ON"), (0x02, "OFF"), (0x01, "ON")):
        sh.send_comm(0x04CB, 0x01, st); time.sleep(0.5)
        cam.grab()                                   # drop one frame
        f = np.asarray(cam.grab(), dtype=float)
        p(f"state {name} (read {sh.query(0x04CC, 0x01).param2}): mean {f.mean():.2f}  p99.99 {np.percentile(f, 99.99):.0f}  max {f.max():.0f}")
finally:
    sh.send_comm(0x04CB, 0x01, 0x01); time.sleep(0.2)
    p("final state read:", sh.query(0x04CC, 0x01).param2)
    sh.close(); cam.close()
(OUT / "verify.out").write_text("\n".join(log) + "\n")
