"""Camera 1 (Alvium, first focus) reference before the flat -> DM swap: exposure for a 0.4-0.8 peak, N frames averaged,
robust spot centroid; adds/updates a crosshair in lab/cam1_crosshairs.yaml and makes it active (target for the DM
tip/tilt). Saves the frame (npy), a PNG crop and a JSON in this folder.
Usage (from relay_align/): python data/20261027/dm_swap/alvium_target.py [NAME] [N]"""
import datetime as dt
import json
import sys
import time
from pathlib import Path

import numpy as np
import yaml
from PIL import Image

ROOT = Path(__file__).resolve().parents[3]; OUT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT))
from relay_align.lab.analysis import spot_stats_robust  # noqa: E402
from relay_align.lab.cam_viewer import Crosshairs  # noqa: E402

NAME = sys.argv[1] if len(sys.argv) > 1 else "pre-DM swap 2026-10-27"
N = int(sys.argv[2]) if len(sys.argv) > 2 else 5
cfg = yaml.safe_load((ROOT / "lab" / "lab_config.yaml").read_text(encoding="utf-8"))["devices"]["cam1"]
PIX, FULL = float(cfg["pixel_um"]), 4095.0
from vimba import Vimba, FrameStatus  # noqa: E402
with Vimba.get_instance() as vmb:
    cam = vmb.get_camera_by_id(cfg["camera_id"])
    with cam:
        if hasattr(cam, "GVSPAdjustPacketSize"):
            cam.GVSPAdjustPacketSize.run()
            while not cam.GVSPAdjustPacketSize.is_done():
                time.sleep(0.05)
        cam.OffsetX.set(0); cam.OffsetY.set(0); cam.Width.set(cam.WidthMax.get()); cam.Height.set(cam.HeightMax.get())
        cam.set_pixel_format(next(f for f in cam.get_pixel_formats() if str(f) == "Mono12"))
        for n_ in ("ExposureAuto", "GainAuto"):
            if hasattr(cam, n_):
                getattr(cam, n_).set("Off")
        if hasattr(cam, "DeviceLinkThroughputLimitMode"):
            cam.DeviceLinkThroughputLimitMode.set("On"); cam.DeviceLinkThroughputLimit.set(int(100e6))
        ex = cam.ExposureTime; lo, hi = ex.get_range(); ex.set(float(cfg.get("exposure_us", 2000)))

        def grab():
            for _ in range(8):
                fr = cam.get_frame(timeout_ms=10000)
                if fr.get_status() == FrameStatus.Complete:
                    return np.squeeze(fr.as_numpy_ndarray()).astype(float)
            raise RuntimeError("no complete frame")
        for _ in range(15):
            img = grab(); s, _x = spot_stats_robust(img, PIX, 1.0, FULL); e = ex.get()
            if s.saturated:
                ex.set(float(max(lo, e * 0.3))); continue
            if 0.4 <= s.peak_fraction <= 0.8:
                break
            ex.set(float(np.clip(e * 0.6 / max(s.peak_fraction, 1e-3), lo, hi)))
        img = np.mean([grab() for _ in range(N)], axis=0); e = ex.get()
        model = f"{cam.get_model()} {cam.get_id()}"
s, extra = spot_stats_robust(img, PIX, 1.0, FULL)
if not s.found:
    sys.exit("no spot found")
x, y = s.x_um / PIX, s.y_um / PIX
t = dt.datetime.now().astimezone()
xh = Crosshairs(ROOT / "lab" / "cam1_crosshairs.yaml")
old = xh.get(xh.active)
xh.put({"name": NAME, "x_px": round(float(x), 1), "y_px": round(float(y), 1), "tol_um": 20.0,
        "note": f"first focus with the flat + 23 mm ring before the DM swap, {N} frames, exposure {e:.0f} us, "
                f"data/20261027/dm_swap", "created": t.isoformat(timespec="seconds"), "updated": t.isoformat(timespec="seconds")})
xh.active = NAME; xh.save()
stamp = t.strftime("%H%M%S")
np.save(OUT / f"alvium_target_{stamp}.npy", img.astype(np.uint16))
cx, cy = int(round(x)), int(round(y)); crop = img[cy - 100:cy + 100, cx - 100:cx + 100]
Image.fromarray(np.clip(crop / max(crop.max(), 1) * 255, 0, 255).astype(np.uint8)).resize((400, 400), Image.NEAREST).save(OUT / f"alvium_target_{stamp}.png")
rec = {"time": t.isoformat(timespec="seconds"), "camera": model, "exposure_us": e, "n": N, "x_px": x, "y_px": y,
       "fwhm_um": s.fwhm_um, "peak": s.peak_fraction, "saturated": s.saturated,
       "previous_active": old, "offset_from_previous_px": None if not old else [x - old["x_px"], y - old["y_px"]]}
(OUT / f"alvium_target_{stamp}.json").write_text(json.dumps(rec, indent=1, default=float))
print(json.dumps(rec, indent=1, default=float))
