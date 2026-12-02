# -*- coding: utf-8 -*-
"""GC1350 exposure linearity at short exposures (18 Nov 2026, log 20261118 §12): wheel_od.py found every OD 0.29
lower than the configuration, i.e. the position-1 flux (read at 1.9 ms) half of what the other positions predict.
Same beam (wheel 2, stage 30 mm), exposures EXPS (us): flux per us = sum of (mean - dark) above 2 % of the peak / exposure.
A camera that integrates linearly gives the same flux per us at every exposure.
usage: python gc_linearity.py [WHEEL=2]  -> gc_linearity.out next to this script"""
import sys
import time
from pathlib import Path

import numpy as np
import yaml

OUT = Path(__file__).resolve().parent; ROOT = OUT.parents[2]; sys.path.insert(0, str(ROOT))
from relay_align.lab.fw102c import FW102C  # noqa: E402
from relay_align.lab.ksc101 import KSC101, default_serial as shutter_serial  # noqa: E402

WH = int(sys.argv[1]) if len(sys.argv) > 1 else 2
EXPS = [10000, 5000, 2000, 1000, 500, 10000]
cfg = yaml.safe_load((ROOT / "lab/lab_config.yaml").read_text()); W = cfg["devices"]["filter_wheel"]


def main():
    from vimba import FrameStatus, Vimba
    fw = FW102C(W["ftdi_serial"], W["positions"]); fw.open(); fw.move(WH)
    sh = KSC101(shutter_serial()); sh.open(); L = []
    try:
        with Vimba.get_instance() as vmb:
            cam = vmb.get_camera_by_id("192.168.34.111")
            with cam:
                cam.set_pixel_format(next(f for f in cam.get_pixel_formats() if str(f) == "Mono12"))
                ex = cam.ExposureTimeAbs

                def grab():
                    for _ in range(6):
                        fr = cam.get_frame(timeout_ms=int(ex.get() / 1000) + 5000)
                        if fr.get_status() == FrameStatus.Complete:
                            return np.squeeze(fr.as_numpy_ndarray()).astype(float)
                    raise RuntimeError("no complete frame")

                for e in EXPS:
                    ex.set(float(e)); grab(); img = np.mean([grab() for _ in range(3)], axis=0)
                    sh.shutter_close(0.5); grab(); dark = np.mean([grab() for _ in range(3)], axis=0); sh.shutter_open(0.5)
                    d = img - dark; fl = d[d > 0.02 * d.max()].sum() / ex.get()
                    s = f"wheel {WH}, exposure set {e} read {ex.get():.0f} us: peak {img.max() / 4095:.2f} FS, flux {fl:.1f} counts/us"
                    print(s, flush=True); L.append(s)
    finally:
        fw.move(1); fw.close(); sh.close()
    (OUT / "gc_linearity.out").write_text("\n".join(L) + "\n", encoding="utf-8")


if __name__ == "__main__":
    main()
