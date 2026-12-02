"""Spot position on the Alvium G1-2040m (192.168.34.114), robust against incomplete GigE frames.

1. fixed ROI 1024x1024 at (1744, 1744), centred on the 4512 x 4512 sensor (no full frame: the camera hangs)
2. Mono12, exposure for a 0.4-0.8 peak -> N complete, non-corrupt frames -> centroid
Positions are reported in full-sensor pixels and um (2.74 um pixels), origin = sensor corner (0, 0).
usage: python alvium_spot.py OUT_DIR [N] [LABEL]
"""
import json
import sys
import time
from pathlib import Path

import numpy as np
from vimba import Vimba, FrameStatus

sys.path.insert(0, r"C:\Users\labot\git\relay_align")
from relay_align.lab import analysis as an  # noqa: E402

CAM_ID, PIX_UM = "192.168.34.114", 2.74
ROI_X0, ROI_Y0, ROI_W = 1744, 1744, 1024   # centred on the 4512 x 4512 sensor
out = Path(sys.argv[1]); out.mkdir(parents=True, exist_ok=True)
n = int(sys.argv[2]) if len(sys.argv) > 2 else 10
label = sys.argv[3] if len(sys.argv) > 3 else ""


def feat(cam, name):
    return getattr(cam, name) if hasattr(cam, name) else None


def grab(cam, tries=6):
    """One complete frame, retrying on incomplete or timed-out frames."""
    last = None
    for _ in range(tries):
        try:
            f = cam.get_frame(timeout_ms=4000)
            if f.get_status() == FrameStatus.Complete:
                img = np.squeeze(f.as_numpy_ndarray()).astype(float)
                # "Complete" frames can still be garbage (stripes of full-scale pixels)
                if np.mean(img >= img.max()) < 0.01 or img.max() == 0:
                    return img
                res["corrupt_frames"] = res.get("corrupt_frames", 0) + 1
                last = "corrupt frame"
            else:
                last = f"status {f.get_status()}"
        except Exception as e:  # timeout
            last = repr(e)
        time.sleep(0.2)
    raise RuntimeError(f"no complete frame after {tries} tries ({last})")


def set_fmt(cam, name):
    cam.set_pixel_format(next(f for f in cam.get_pixel_formats() if str(f) == name))


def set_roi(cam, w, h, x0, y0):
    cam.OffsetX.set(0); cam.OffsetY.set(0)
    cam.Width.set(w); cam.Height.set(h)
    cam.OffsetX.set(x0); cam.OffsetY.set(y0)


res = {"label": label, "camera": None, "pixel_um": PIX_UM, "incomplete_retries": 0}
with Vimba.get_instance() as v:
    cam = v.get_camera_by_id(CAM_ID)
    with cam:
        res["camera"] = f"{cam.get_id()} ({cam.get_model()})"
        if feat(cam, "GVSPAdjustPacketSize"):
            try:
                cam.GVSPAdjustPacketSize.run()
                while not cam.GVSPAdjustPacketSize.is_done():
                    time.sleep(0.05)
            except Exception as e:
                print("packet size adjust failed:", e)
        for name in ("GVSPPacketSize", "DeviceLinkThroughputLimit", "StreamBytesPerSecond"):
            if feat(cam, name):
                try: res[name] = feat(cam, name).get()
                except Exception: pass
        if feat(cam, "ExposureAuto"):
            cam.ExposureAuto.set("Off")
        if feat(cam, "GainAuto"):
            cam.GainAuto.set("Off")
        if feat(cam, "Gain"):
            cam.Gain.set(cam.Gain.get_range()[0])
        # fixed ROI (no full-frame grab: the camera hangs on 20 MP GigE frames)
        W, H = cam.WidthMax.get(), cam.HeightMax.get()
        set_fmt(cam, "Mono12")
        set_roi(cam, ROI_W, ROI_W, ROI_X0, ROI_Y0)
        res["roi"] = {"x0": cam.OffsetX.get(), "y0": cam.OffsetY.get(), "w": cam.Width.get(), "h": cam.Height.get(),
                      "sensor": [W, H], "binning": [cam.BinningHorizontal.get(), cam.BinningVertical.get()],
                      "reverse_xy": [cam.ReverseX.get() if feat(cam, "ReverseX") else None,
                                     cam.ReverseY.get() if feat(cam, "ReverseY") else None],
                      "note": "pixel (i, j) of the ROI = sensor pixel (x0 + i, y0 + j); um = px * 2.74"}
        emin, emax = cam.ExposureTime.get_range()
        exp = max(emin, 150.0)
        for _ in range(14):
            cam.ExposureTime.set(exp)
            grab(cam)  # flush a frame at the old exposure
            img = grab(cam)
            s = an.spot_stats(img, PIX_UM, 1.0, 4095)
            if s.saturated == 0 and 0.4 <= s.peak_fraction <= 0.8:
                break
            new = exp * 0.3 if s.saturated else exp * 0.6 / max(s.peak_fraction, 1e-3)
            exp = float(np.clip(new, emin, min(emax, 2e6)))
        res["exposure_us"] = cam.ExposureTime.get()
        frames, st = [], []
        for _ in range(n):
            img = grab(cam)
            frames.append(img)
            st.append(an.spot_stats(img, PIX_UM, 1.0, 4095))
        res["temperature_c"] = cam.DeviceTemperature.get() if feat(cam, "DeviceTemperature") else None

a = np.array([[s.x_um, s.y_um, s.fwhm_um, s.peak_fraction, s.saturated] for s in st])
mean = np.mean(frames, axis=0)
np.save(out / "roi_mean_mono12.npy", mean)
x_um = np.nanmean(a[:, 0]) + res["roi"]["x0"] * PIX_UM
y_um = np.nanmean(a[:, 1]) + res["roi"]["y0"] * PIX_UM
res.update({"n": n, "n_found": int(sum(s.found for s in st)),
            "x_px": x_um / PIX_UM, "y_px": y_um / PIX_UM, "x_um": x_um, "y_um": y_um,
            "x_std_um": float(np.nanstd(a[:, 0])), "y_std_um": float(np.nanstd(a[:, 1])),
            "fwhm_um": float(np.nanmean(a[:, 2])), "peak_fraction": float(a[:, 3].mean()),
            "saturated_max": int(a[:, 4].max()),
            "time": time.strftime("%Y-%m-%dT%H:%M:%S%z")})
(out / "spot.json").write_text(json.dumps(res, indent=1, default=float))

import matplotlib; matplotlib.use("Agg")  # noqa: E402
import matplotlib.pyplot as plt  # noqa: E402
fig, ax = plt.subplots(1, 2, figsize=(11, 5))
r = res["roi"]; ext = [r["x0"], r["x0"] + r["w"], r["y0"] + r["h"], r["y0"]]
ax[0].imshow(np.sqrt(np.clip(mean - np.median(mean), 0, None)), cmap="gray", extent=ext)
ax[0].plot(res["x_px"], res["y_px"], "r+", ms=20)
ax[0].set_title(f"ROI {r['w']}x{r['h']} at ({r['x0']}, {r['y0']}) of {r['sensor']}, sqrt stretch")
ax[1].imshow(mean, cmap="inferno", extent=ext); ax[1].plot(res["x_px"], res["y_px"], "c+", ms=20)
ax[1].set_xlim(res["x_px"] - 40, res["x_px"] + 40); ax[1].set_ylim(res["y_px"] + 40, res["y_px"] - 40)
ax[1].set_title(f"spot ({res['x_px']:.1f}, {res['y_px']:.1f}) px = ({x_um:.1f}, {y_um:.1f}) um\n"
                f"FWHM {res['fwhm_um']:.1f} um, jitter {res['x_std_um']:.2f}/{res['y_std_um']:.2f} um")
fig.suptitle(label); fig.tight_layout(); fig.savefig(out / "spot.png", dpi=110)
print(json.dumps({k: res[k] for k in ("camera", "x_px", "y_px", "x_um", "y_um", "x_std_um", "y_std_um",
                                      "fwhm_um", "peak_fraction", "saturated_max", "exposure_us", "n_found",
                                      "roi", "temperature_c")}, indent=1, default=float))
