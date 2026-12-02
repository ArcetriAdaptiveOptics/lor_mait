"""Quick GC1350 look (6 Nov 2026): stage position (read only, or a move with --to X), one exposure-adjusted frame,
spot peak / centroid / second-moment radius / FWHM, PNG. No shutter (the SHS may be measuring).
usage: python gc_check.py [--to X_MM] [--tag NAME]
"""
import datetime as dt
import sys
import time
from pathlib import Path

import numpy as np

OUT = Path(__file__).resolve().parent; ROOT = OUT.parents[2]; sys.path.insert(0, str(ROOT))
from relay_align.lab.mts50 import MTS50, default_serial   # noqa: E402

IP, PIX_UM = "192.168.34.111", 4.65
to = float(sys.argv[sys.argv.index("--to") + 1]) if "--to" in sys.argv else None
tag = sys.argv[sys.argv.index("--tag") + 1] if "--tag" in sys.argv else dt.datetime.now().strftime("%H%M%S")
st = MTS50(default_serial()); print(st.open()); print("homed:", st.is_homed(), "position mm:", round(st.position_mm(), 4))
if to is not None:
    if not st.is_homed():
        st.home()
    st.move_to_mm(to); time.sleep(0.5); print("moved to", round(st.position_mm(), 4))
x = st.position_mm(); st.close()

from vimba import Vimba, FrameStatus   # noqa: E402
with Vimba.get_instance() as vmb:
    cam = vmb.get_camera_by_id(IP)
    with cam:
        if hasattr(cam, "GVSPAdjustPacketSize"):
            cam.GVSPAdjustPacketSize.run()
            while not cam.GVSPAdjustPacketSize.is_done():
                time.sleep(0.05)
        cam.set_pixel_format(next(f for f in cam.get_pixel_formats() if str(f) == "Mono12"))
        for n in ("ExposureAuto", "GainAuto"):
            if hasattr(cam, n):
                getattr(cam, n).set("Off")
        ex = cam.ExposureTimeAbs; lo, hi = ex.get_range()

        def grab():
            for _ in range(6):
                fr = cam.get_frame(timeout_ms=8000)
                if fr.get_status() == FrameStatus.Complete:
                    return np.squeeze(fr.as_numpy_ndarray()).astype(float)
            raise RuntimeError("no complete frame")
        for _ in range(20):
            img = grab(); pk = img.max() / 4095; e = ex.get()
            if pk >= 0.999 and e > lo * 1.001:
                ex.set(max(lo, e * 0.3)); continue
            if 0.4 <= pk <= 0.85 or (pk < 0.4 and e >= hi * 0.999):
                break
            ex.set(float(np.clip(e * 0.6 / max(pk, 1e-3), lo, hi)))
        img = np.mean([grab() for _ in range(3)], axis=0); e = ex.get()
bkg = np.median(np.r_[img[:40, :40].ravel(), img[-40:, -40:].ravel(), img[:40, -40:].ravel(), img[-40:, :40].ravel()])
w = img - bkg; iy, ix = np.unravel_index(np.argmax(w), w.shape)
win = w[max(0, iy - 60):iy + 61, max(0, ix - 60):ix + 61]; win = np.where(win > 0.02 * win.max(), win, 0)
Y, X = np.indices(win.shape); t = win.sum(); my, mx = (win * Y).sum() / t, (win * X).sum() / t
sig = np.sqrt((win * ((X - mx) ** 2 + (Y - my) ** 2)).sum() / t)
fwhm_px = 2 * np.sqrt((w > 0.5 * w.max()).sum() / np.pi)
print(f"x {x:.3f} mm  exposure {e:.0f} us  peak {img.max()/4095:.3f} FS  bkg {bkg:.1f}  spot at ({ix}, {iy}) px  "
      f"sigma {sig*PIX_UM:.1f} um  FWHM(area) {fwhm_px*PIX_UM:.1f} um  (diffraction FWHM at F/16.9, 0.65 um ~ 11 um)")
import matplotlib; matplotlib.use("Agg"); import matplotlib.pyplot as plt   # noqa: E402
fig, ax = plt.subplots(1, 2, figsize=(10, 4.6))
ax[0].imshow(np.sqrt(np.clip(w, 0, None)), cmap="gray"); ax[0].set_title(f"GC1350 full frame (sqrt), stage x {x:.3f} mm", fontsize=10)
z = w[max(0, iy - 40):iy + 41, max(0, ix - 40):ix + 41]
ax[1].imshow(z, cmap="viridis", extent=(-40 * PIX_UM, 40 * PIX_UM, 40 * PIX_UM, -40 * PIX_UM))
ax[1].set_title(f"zoom on the peak, exposure {e/1000:.2f} ms, FWHM {fwhm_px*PIX_UM:.0f} um", fontsize=10); ax[1].set_xlabel("um")
fig.tight_layout(); fig.savefig(OUT / f"gc_check_{tag}.png", dpi=90); print(OUT / f"gc_check_{tag}.png")
