"""GC1350 at the output focus (HeNe): is the flux OK or is an ND needed? Homes the MTS50 if needed, sweeps the stage
through focus at the minimum exposure (START STOP STEP, mm), and at each position records peak, saturated pixels,
total signal and spot size (rms radius of the background-subtracted light within +-40 px of the peak); then moves to
the position with the smallest spot (quadrature sum of the per-axis rms widths of the light above 2 % of the
peak; the two line foci of an astigmatic spot show up as minima of sx and sy). Saves frames (npy) and a JSON in a time-stamped folder here.
With "auto" the exposure is set at each position for a 0.4-0.8 peak (minimum exposure otherwise).
Usage (from relay_align/): python data/20261028/otf/focus_flux_check.py [START STOP STEP [auto]]"""
import datetime as dt
import json
import sys
import time
from pathlib import Path

import numpy as np

OUT = Path(__file__).resolve().parent; ROOT = OUT.parents[2]; sys.path.insert(0, str(ROOT))
from relay_align.lab.mts50 import MTS50, default_serial  # noqa: E402

START, STOP, STEP = (float(a) for a in sys.argv[1:4]) if len(sys.argv) > 3 else (3.8, 5.8, 0.1)
AUTO = len(sys.argv) > 4 and sys.argv[4] == "auto"
IP, FULL = "192.168.34.111", 4095.0
d = OUT / f"focus_flux_{dt.datetime.now().strftime('%H%M%S')}"; d.mkdir()
st = MTS50(default_serial()); print(st.open())
if not st.is_homed():
    print("homing ..."); print("homed at", st.home())
from vimba import Vimba, FrameStatus  # noqa: E402
rows = []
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
        ex = cam.ExposureTimeAbs; lo = ex.get_range()[0]; ex.set(lo); e = ex.get()
        print(f"{cam.get_model()} {cam.get_id()}  minimum exposure {e:.1f} us")

        def grab():
            for _ in range(6):
                fr = cam.get_frame(timeout_ms=5000)
                if fr.get_status() == FrameStatus.Complete:
                    return np.squeeze(fr.as_numpy_ndarray()).astype(float)
            raise RuntimeError("no complete frame")
        dark_corner = None
        for x in np.arange(START, STOP + STEP / 2, STEP):
            st.move_to_mm(float(x)); time.sleep(0.4); xr = st.position_mm()
            if AUTO:                                         # exposure for a 0.4-0.8 peak, no saturation
                for _ in range(15):
                    im0 = grab(); pk = im0.max() / FULL; e = ex.get()
                    if im0.max() >= FULL:
                        if e <= lo * 1.001:
                            break
                        ex.set(float(max(lo, e * 0.3))); continue
                    if 0.4 <= pk <= 0.8:
                        break
                    ex.set(float(np.clip(e * 0.6 / max(pk, 1e-3), lo, 2e6)))
                e = ex.get()
            fr = [grab() for _ in range(3)]; img = np.mean(fr, 0)
            bkg = np.median(np.r_[img[:40, :40].ravel(), img[-40:, -40:].ravel()])
            py, px = np.unravel_index(np.argmax(img), img.shape)
            win = np.clip(img[max(py - 40, 0):py + 41, max(px - 40, 0):px + 41] - bkg, 0, None)
            Y, X = np.indices(win.shape); t = win.sum(); my, mx = (win * Y).sum() / t, (win * X).sum() / t
            rms = np.sqrt((win * ((X - mx) ** 2 + (Y - my) ** 2)).sum() / t)
            wt = np.where(win > 0.02 * win.max(), win, 0); tt = wt.sum()        # per-axis rms, light > 2 % of peak
            mxt, myt = (wt * X).sum() / tt, (wt * Y).sum() / tt
            sx, sy = np.sqrt((wt * (X - mxt) ** 2).sum() / tt), np.sqrt((wt * (Y - myt) ** 2).sum() / tt)
            sat = int((np.max(fr, 0) >= FULL).sum())
            r = {"x_mm": xr, "exposure_us": e, "peak": float(img.max() / FULL), "sat_px": sat, "signal_adu": float(t),
                 "rms_radius_px": float(rms), "sx_px": float(sx), "sy_px": float(sy), "peak_px": [int(px), int(py)], "background": float(bkg)}
            rows.append(r); np.save(d / f"x{xr:06.3f}.npy", img.astype(np.uint16))
            print(f"x {xr:6.3f}  exp {e:8.1f} us  peak/us {r['peak'] / e * 1e3:6.2f} e-3  peak {r['peak']:.2f}  sat px {sat:4d}  signal {t:10.0f}  rms radius {rms:5.2f} px  sx {sx:5.2f}  sy {sy:5.2f}", flush=True)
best = min(rows, key=lambda q: np.hypot(q["sx_px"], q["sy_px"]))  # smallest spot (per-axis rms, > 2 % of peak)
st.move_to_mm(best["x_mm"]); print("moved to the smallest spot (sx, sy):", round(st.position_mm(), 3), "mm"); st.close()
(d / "focus_flux.json").write_text(json.dumps({"time": dt.datetime.now().astimezone().isoformat(timespec="seconds"),
                                               "source": "HeNe 632.8 nm, P1-630A-FC-1 (user)", "rows": rows, "best": best, "auto_exposure": AUTO}, indent=1))
print("saved", d)
