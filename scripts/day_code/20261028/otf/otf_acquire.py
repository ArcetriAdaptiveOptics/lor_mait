"""OTF data: N frames of the GC1350 at the output focus (or dark frames with the source blocked), 256 x 256 crop around
the spot, saved as a uint16 stack (npy) plus the mean as FITS, with stage position, exposure and crop origin.
Spot: exposure fixed (EXP_us) or "auto" (peak 0.6-0.75, no saturation). Dark: same exposure and crop origin as the
latest spot set in this folder (source blocked by the user).
Usage (from relay_align/): python data/20261028/otf/otf_acquire.py spot X_mm N [EXP_us|auto]
                           python data/20261028/otf/otf_acquire.py dark N"""
import datetime as dt
import json
import sys
import time
from pathlib import Path

import numpy as np
from astropy.io import fits

OUT = Path(__file__).resolve().parent; ROOT = OUT.parents[2]; sys.path.insert(0, str(ROOT))
from relay_align.lab.mts50 import MTS50, default_serial  # noqa: E402

KIND = sys.argv[1]; IP, FULL, H = "192.168.34.111", 4095.0, 128
if KIND == "spot":
    X, N = float(sys.argv[2]), int(sys.argv[3]); EXP = sys.argv[4] if len(sys.argv) > 4 else "auto"
else:
    N = int(sys.argv[2]); last = sorted(OUT.glob("otf_spot_*/otf.json"))[-1]; prev = json.loads(last.read_text())
    X, EXP, ORIGIN = None, prev["exposure_us"], prev["crop_origin_xy"]
stamp = dt.datetime.now().strftime("%H%M%S"); d = OUT / f"otf_{KIND}_{stamp}"; d.mkdir()
st = MTS50(default_serial()); st.open()
if X is not None:
    st.move_to_mm(X)
xr = st.position_mm(); st.close()
from vimba import Vimba, FrameStatus  # noqa: E402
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
        if hasattr(cam, "Gain"):
            cam.Gain.set(cam.Gain.get_range()[0])
        ex = cam.ExposureTimeAbs; lo = ex.get_range()[0]

        def grab():
            for _ in range(6):
                fr = cam.get_frame(timeout_ms=5000)
                if fr.get_status() == FrameStatus.Complete:
                    return np.squeeze(fr.as_numpy_ndarray())
            raise RuntimeError("no complete frame")
        if KIND == "spot" and EXP == "auto":
            ex.set(lo)
            for _ in range(15):
                pk = max(grab().max() for _ in range(5)) / FULL; e = ex.get()
                if pk >= 1.0:
                    if e <= lo * 1.001:
                        break
                    ex.set(max(lo, e * 0.5)); continue
                if 0.6 <= pk <= 0.75:
                    break
                ex.set(e * 0.68 / pk)
        else:
            ex.set(float(EXP))
        e = ex.get()
        if KIND == "spot":
            ref = np.mean([grab().astype(float) for _ in range(5)], 0)
            py, px = np.unravel_index(np.argmax(ref), ref.shape)
            ORIGIN = [int(np.clip(px - H, 0, ref.shape[1] - 2 * H)), int(np.clip(py - H, 0, ref.shape[0] - 2 * H))]
        x0, y0 = ORIGIN
        stack = np.empty((N, 2 * H, 2 * H), np.uint16); t0 = time.time()
        for i in range(N):
            stack[i] = grab()[y0:y0 + 2 * H, x0:x0 + 2 * H]
        dtacq = time.time() - t0; model = f"{cam.get_model()} {cam.get_id()}"
np.save(d / "stack.npy", stack)
mean = stack.astype(float).mean(0); sat = int((stack >= FULL).sum())
h = fits.Header()
for k, v in {"OBJECT": f"OTF {KIND}", "STAGEPOS": round(xr, 4), "EXPUS": e, "NFRAMES": N, "CROPX0": x0, "CROPY0": y0,
             "PIXSIZE": 4.65, "INSTRUME": "GC1350M", "SOURCE": "HeNe 632.8 nm, P1-630A-FC-1, attenuated before the fiber"}.items():
    h[k] = v
fits.PrimaryHDU(mean.astype(np.float32), header=h).writeto(d / "mean.fits")
rec = {"kind": KIND, "time": dt.datetime.now().astimezone().isoformat(timespec="seconds"), "camera": model, "stage_x_mm": xr,
       "exposure_us": e, "n": N, "crop_origin_xy": [x0, y0], "crop_size": 2 * H, "saturated_px_in_stack": sat,
       "peak_of_mean": float(mean.max() / FULL), "acq_s": dtacq}
(d / "otf.json").write_text(json.dumps(rec, indent=1, default=float)); print(json.dumps(rec, indent=1, default=float)); print("saved", d)
