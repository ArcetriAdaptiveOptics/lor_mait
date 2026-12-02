"""Exposure-time linearity of the Alvium, as used by od_measure.py: same filter, exposure E and E/4.
rate = (light - dark) summed in R = 150 px around the centroid, minus the annulus background, divided by the exposure.
Positions / exposures from od.json (pos 2: 1806 us -> 452 us; pos 6: 514 ms -> 129 ms; pos 1 at the minimum, 183 us,
compared with pos 1 at 732 us would saturate, so pos 2 is the short-exposure check). Output linearity.out."""
import json, sys, time
from pathlib import Path
import numpy as np, yaml
from scipy import ndimage
OUT = Path(__file__).resolve().parent; ROOT = OUT.parents[2]; sys.path.insert(0, str(ROOT))
from relay_align.lab.devices import VimbaCamera
from relay_align.lab.fw102c import FW102C
from relay_align.lab.ksc101 import KSC101
cfg = yaml.safe_load((ROOT / "lab" / "lab_config.yaml").read_text())
od = json.loads((OUT / "od.json").read_text())
log = []
def p(*a):
    s = " ".join(str(x) for x in a); print(s, flush=True); log.append(s)
wc = cfg["devices"]["filter_wheel"]
wheel, sh, cam = FW102C(wc["ftdi_serial"]), KSC101(cfg["devices"]["shutter"]["serial"]), VimbaCamera(cfg["devices"]["cam1"])
wheel.open(); sh.open(); cam.open()
pos0 = wheel.position()
def rate(e, c):
    cam.set_exposure_us(e); cam.grab()
    light = np.mean([cam.grab() for _ in range(5)], 0)
    sh.shutter_close(0.5); cam.grab(); dark = np.mean([cam.grab() for _ in range(5)], 0); sh.shutter_open(0.5)
    d = light - dark; yy, xx = np.ogrid[:d.shape[0], :d.shape[1]]; r = np.hypot(yy - c[1], xx - c[0])
    disk, ann = r < 150, (r >= 150) & (r < 210)
    return (d[disk].sum() - np.median(d[ann]) * disk.sum()) / cam.get_exposure_us(), cam.get_exposure_us(), ndimage.median_filter(d, 3).max() / 4095
try:
    for k in (2, 6, 4):
        rec = od["positions"][str(k)]; e = rec["exposure_us"]; wheel.move(k); time.sleep(0.5)
        out = [rate(x, rec["centroid_px"]) for x in (e, e / 4)]
        p(f"pos {k}: " + "   ".join(f"{ee:9.0f} us peak {pk:.3f} rate {rt:.4g}" for rt, ee, pk in out)
          + f"   ratio short/long {out[1][0] / out[0][0]:.4f}")
finally:
    wheel.move(pos0); p(f"restored wheel {wheel.position()}, shutter {'open' if sh.is_open() else 'closed'}")
    cam.close(); wheel.close(); sh.close()
    (OUT / "linearity.out").write_text("\n".join(log) + "\n")
