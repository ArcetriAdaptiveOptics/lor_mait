# -*- coding: utf-8 -*-
"""GC1350 stage against the beam, quick check for the user's x alignment (18 Nov 2026, log 20261118 §9).

The beam centroid on the GC1350 is measured at two stage positions symmetric about focus (default 2.0 and 22.5 mm,
focus 12.28 mm on 17 Nov), each: exposure for a 0.4-0.8 peak, N frames, shutter dark at the same exposure,
centroid of (mean - dark) over the pixels above 5 % of the peak. Slope = centroid change x 4.65 um / stage change:
the walk of the beam on the sensor per mm of travel (17 Nov: x -24.3, y -6.7 um/mm = 25 mrad). Aligned in x when
|slope x| < ~2 um/mm (0.1 mm over the 50 mm travel). Run again after every adjustment.
usage: python gc_align.py [WHEEL=5] [A_MM=2.0] [B_MM=22.5] [N=3] [NOTE]
Output: gc_align.out (one line per run, appended) and gc_align_<HHMMSS>.png next to this script; mean frames as FITS
(STAGEPOS, EXPUS in the header) in gc_align_<HHMMSS>/.
"""
import datetime as dt
import sys
import time
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import numpy as np  # noqa: E402
import yaml  # noqa: E402
from astropy.io import fits  # noqa: E402

OUT = Path(__file__).resolve().parent; ROOT = OUT.parents[2]; sys.path.insert(0, str(ROOT))
from relay_align.lab.fw102c import FW102C  # noqa: E402
from relay_align.lab.ksc101 import KSC101, default_serial as shutter_serial  # noqa: E402
from relay_align.lab.mts50 import MTS50, default_serial  # noqa: E402

IP = "192.168.34.111"; PIX_UM = 4.65
a = sys.argv[1:]
WPOS = int(a[0]) if len(a) > 0 else 5; XA = float(a[1]) if len(a) > 1 else 2.0; XB = float(a[2]) if len(a) > 2 else 22.5
N = int(a[3]) if len(a) > 3 else 3; NOTE = a[4] if len(a) > 4 else ""
cfg = yaml.safe_load((ROOT / "lab/lab_config.yaml").read_text())
ST = dt.datetime.now().strftime("%H%M%S"); run = OUT / f"gc_align_{ST}"; run.mkdir()


def centroid(img):
    pk = np.percentile(img, 99.99); w = np.where(img > 0.05 * pk, img, 0); Y, X = np.indices(img.shape)
    return (w * X).sum() / w.sum(), (w * Y).sum() / w.sum()


def main():
    from vimba import FrameStatus, Vimba
    w = cfg["devices"]["filter_wheel"]; fw = FW102C(w["ftdi_serial"], w["positions"]); fw.open(); fw.move(WPOS); fw.close()
    stage = MTS50(default_serial()); stage.open()
    if not stage.is_homed():
        stage.home()
    sh = KSC101(shutter_serial()); sh.open()
    if not sh.is_open():
        sh.shutter_open(); time.sleep(0.5)
    res = {}
    with Vimba.get_instance() as vmb:
        cam = vmb.get_camera_by_id(IP)
        with cam:
            if hasattr(cam, "GVSPAdjustPacketSize"):
                cam.GVSPAdjustPacketSize.run()
                while not cam.GVSPAdjustPacketSize.is_done():
                    time.sleep(0.05)
            cam.set_pixel_format(next(f for f in cam.get_pixel_formats() if str(f) == "Mono12")); full = 4095.0
            for n in ("ExposureAuto", "GainAuto"):
                if hasattr(cam, n):
                    getattr(cam, n).set("Off")
            ex = cam.ExposureTimeAbs; lo, hi = ex.get_range(); ex.set(float(min(ex.get(), 2e6)))

            def grab():
                for _ in range(6):
                    fr = cam.get_frame(timeout_ms=int(ex.get() / 1000) + 5000)
                    if fr.get_status() == FrameStatus.Complete:
                        return np.squeeze(fr.as_numpy_ndarray()).astype(float)
                raise RuntimeError("no complete frame in 6 tries")

            for x in (XA, XB):
                stage.move_to_mm(x); time.sleep(0.5); xr = stage.position_mm()
                for _ in range(20):
                    img = grab(); pk = np.percentile(img, 99.99) / full; e = ex.get()
                    if img.max() >= full and e > lo * 1.001:
                        ex.set(float(max(lo, e * 0.3))); continue
                    if 0.4 <= pk <= 0.8 or (pk < 0.4 and e >= hi * 0.999) or (img.max() >= full):
                        break
                    ex.set(float(np.clip(e * 0.6 / max(pk, 1e-3), lo, hi)))
                img = np.mean([grab() for _ in range(N)], axis=0); e = ex.get()
                sh.shutter_close(0.5); grab(); dark = np.mean([grab() for _ in range(N)], axis=0); sh.shutter_open(0.5)
                d = img - dark; cx, cy = centroid(d); res[x] = (xr, cx, cy, d, e)
                fits.writeto(run / f"gc_{x:05.2f}mm.fits", img.astype(np.float32),
                             fits.Header({"STAGEPOS": round(xr, 5), "EXPUS": e, "NFRAMES": N, "WHEEL": WPOS}))
    sh.close(); stage.close()
    (xa, ax_, ay_, da, _), (xb, bx_, by_, db, _) = res[XA], res[XB]
    sx = (bx_ - ax_) * PIX_UM / (xb - xa); sy = (by_ - ay_) * PIX_UM / (xb - xa)
    line = (f"{dt.datetime.now():%H:%M:%S} stage {xa:.2f} -> {xb:.2f} mm: centroid ({ax_:.1f}, {ay_:.1f}) -> ({bx_:.1f}, {by_:.1f}) px; "
            f"slope x {sx:+.1f} um/mm, y {sy:+.1f} um/mm ({np.hypot(sx, sy) / 1000 * 1000:.1f} mrad); over 50 mm: x {sx * 50 / 1000:+.2f} mm, "
            f"y {sy * 50 / 1000:+.2f} mm  {NOTE}")
    print(line); (OUT / "gc_align.out").open("a", encoding="utf-8").write(line + "\n")
    fig, axs = plt.subplots(1, 2, figsize=(11, 4.8))
    for axx, (x, (xr, cx, cy, d, e)) in zip(axs, res.items()):
        axx.imshow(d, cmap="gray", vmin=0, vmax=np.percentile(d, 99.9)); axx.plot(cx, cy, "r+", ms=16, mew=2)
        axx.plot(res[XA][1], res[XA][2], "c+", ms=12, mew=1.5)
        axx.set_title(f"stage {xr:.2f} mm, {e:.0f} us: centroid ({cx:.1f}, {cy:.1f}) px\n(cyan + = centroid at {XA:.1f} mm)", fontsize=9)
        axx.set_xlabel("GC1350 x (px, 4.65 um)"); axx.set_ylabel("GC1350 y (px)")
    fig.suptitle(f"GC1350 beam walk along the stage, 18 Nov 2026 {ST[:2]}:{ST[2:4]}, HeNe, field lens in, wheel {WPOS}: "
                 f"x {sx:+.1f}, y {sy:+.1f} um/mm {NOTE}", fontsize=10, weight="bold")
    fig.tight_layout(rect=(0, 0, 1, 0.93)); fig.savefig(OUT / f"gc_align_{ST}.png", dpi=90)


if __name__ == "__main__":
    main()
