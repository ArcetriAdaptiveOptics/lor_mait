"""Wheel OD for the new laser (6 Nov 2026, log 20261106 §14): Alvium spot peak at each wheel position, complete
frames only, link set up as cam_viewer.py; exposure adjusted to a spot peak of ~0.6 if possible.
usage: python od_scan.py POS [POS ...]   -> od_scan_<HHMMSS>.out (line by line)"""
import datetime as dt, sys, time
from pathlib import Path
import numpy as np
OUT = Path(__file__).resolve().parent; ROOT = OUT.parents[2]; sys.path.insert(0, str(ROOT))
import yaml
from scipy import ndimage
from relay_align.lab.devices import VimbaCamera
from relay_align.lab.fw102c import FW102C
try:
    from vmbpy import FrameStatus
except ImportError:
    from vimba import FrameStatus
cfg = yaml.safe_load((ROOT / "lab" / "lab_config.yaml").read_text()); STAMP = dt.datetime.now().strftime("%H%M%S")
def p(s):
    print(s, flush=True)
    with open(OUT / f"od_scan_{STAMP}.out", "a") as fh: fh.write(s + "\n")
w = cfg["devices"]["filter_wheel"]; fw = FW102C(w["ftdi_serial"], w["positions"]); fw.open()
cam = VimbaCamera(cfg["devices"]["cam1"]); p(cam.open()); c = cam._cam
c.GVSPAdjustPacketSize.run()
while not c.GVSPAdjustPacketSize.is_done(): time.sleep(0.05)
c.DeviceLinkThroughputLimitMode.set("On"); c.DeviceLinkThroughputLimit.set(int(cfg["devices"]["cam1"]["link_limit_MBps"] * 1e6))
lo, hi = cam._exposure_feature().get_range(); lo *= 1.001
def grab():
    for _ in range(8):
        fr = c.get_frame(timeout_ms=10000)
        if fr.get_status() == FrameStatus.Complete: return np.squeeze(fr.as_numpy_ndarray()).astype(float)
    raise RuntimeError("no complete frame")
def peak(img):
    sm = ndimage.uniform_filter(img, 9); y, x = np.unravel_index(np.argmax(sm), sm.shape)
    return img[max(0, y-20):y+21, max(0, x-20):x+21].max() / 4095
try:
    for pos in [int(a) for a in sys.argv[1:]]:
        fw.move(pos); e = lo; cam.set_exposure_us(e)
        for _ in range(12):
            grab(); pk = np.median([peak(grab()) for _ in range(3)])
            if pk >= 0.999 or 0.45 <= pk <= 0.75 or e >= 50000: break
            e = float(np.clip(e * 0.6 / pk, lo, 50000)); cam.set_exposure_us(e); e = cam.get_exposure_us()
        p(f"wheel {pos} (OD {w['od'][pos]}): Alvium exposure {e:.0f} us, spot peak {pk:.3f} FS (median of 3)"
          + ("  SATURATED at the minimum exposure" if pk >= 0.999 and e <= lo * 1.01 else ""))
finally:
    cam.close(); fw.close()
