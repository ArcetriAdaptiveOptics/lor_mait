"""GC1350 full frame, wheel position 1 (no ND), 200 ms, shutter open vs closed: is any HeNe light on the sensor?
Prints the light - dark statistics (sum, max, location of the brightest 5x5 region) and saves gc_light_dark.png.
Wheel and shutter left as found."""
import sys, time
from pathlib import Path
import numpy as np, yaml
from scipy import ndimage
OUT = Path(__file__).resolve().parent; ROOT = OUT.parents[2]; sys.path.insert(0, str(ROOT))
from relay_align.lab.fw102c import FW102C
from relay_align.lab.ksc101 import KSC101
from vimba import Vimba
cfg = yaml.safe_load((ROOT / "lab" / "lab_config.yaml").read_text())
wc = cfg["devices"]["filter_wheel"]; w = FW102C(wc["ftdi_serial"]); w.open(); p0 = w.position()
sh = KSC101(cfg["devices"]["shutter"]["serial"]); sh.open(); s0 = sh.is_open()
try:
    w.move(1); time.sleep(0.5)
    with Vimba.get_instance() as vmb:
        cam = vmb.get_camera_by_id("192.168.34.111")
        with cam:
            if hasattr(cam, "GVSPAdjustPacketSize"):
                cam.GVSPAdjustPacketSize.run()
                while not cam.GVSPAdjustPacketSize.is_done(): time.sleep(0.05)
            cam.set_pixel_format(next(f for f in cam.get_pixel_formats() if str(f) == "Mono12"))
            cam.ExposureTimeAbs.set(200000.0)
            def grab(n):
                return np.mean([np.squeeze(cam.get_frame(timeout_ms=5000).as_numpy_ndarray()).astype(float) for _ in range(n)], 0)
            sh.shutter_open(0.5); grab(1); L = grab(3)
            sh.shutter_close(0.5); grab(1); D = grab(3)
    d = L - D; sm = ndimage.uniform_filter(d, 25)
    y, x = np.unravel_index(np.argmax(sm), sm.shape)
    print(f"light: mean {L.mean():.2f} max {L.max():.0f}; dark: mean {D.mean():.2f} max {D.max():.0f}")
    print(f"light-dark: mean {d.mean():.3f} ADU/px, sum {d.sum():.4g}, 25x25 box max {sm.max():.2f} ADU at (x {x}, y {y}); "
          f"box min {sm.min():.2f}; per-row/col profile peak at col {np.argmax(d.mean(0))}, row {np.argmax(d.mean(1))}")
    import matplotlib; matplotlib.use("Agg"); import matplotlib.pyplot as plt
    fig, ax = plt.subplots(1, 2, figsize=(11, 4.5))
    im = ax[0].imshow(ndimage.uniform_filter(d, 9), cmap="magma"); fig.colorbar(im, ax=ax[0], label="light - dark, 9x9 mean [ADU]")
    ax[0].set_title("GC1350, wheel pos 1, 200 ms, shutter open - closed"); ax[0].set_xlabel("x [px]"); ax[0].set_ylabel("y [px]")
    ax[1].plot(d.mean(0), label="column mean"); ax[1].plot(d.mean(1), label="row mean"); ax[1].legend()
    ax[1].set_xlabel("pixel"); ax[1].set_ylabel("light - dark [ADU]"); ax[1].grid(alpha=.3)
    fig.tight_layout(); fig.savefig(OUT / "gc_light_dark.png", dpi=90)
finally:
    w.move(p0); sh.shutter_open(0.3) if s0 else sh.shutter_close(0.3); w.close(); sh.close()
