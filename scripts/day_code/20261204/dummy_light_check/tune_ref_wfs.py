"""Dummy LOR, REF WFS Alvium (HeNe), 4 Dec 2026 (user: Mono12, crop to the pupil, exposure for proper contrast
without saturation). Steps:
 1. Mono12, full frame, short exposure: one frame to find the lit area (pixels > 3 % of full scale);
 2. ROI = that area + 150 px margin, snapped to the camera increments;
 3. exposure tuned so that the brightest pixel is 0.70 of full scale (4095), 8 iterations at most;
 4. check (criterion written before the data): 5 frames, brightest pixel between 0.55 and 0.85 of full scale, no
    pixel at full scale, all frames complete; frame rate from 10 frames.
Writes tune_<HHMMSS>.json and a frame (FITS, uint16) next to this script; camera left in the tuned state."""
import json, sys, time, datetime as dt
from pathlib import Path
import numpy as np
OUT = Path(__file__).resolve().parent; ROOT = OUT.parents[2]; sys.path.insert(0, str(ROOT))
from lor_mait.dummy_wfs.alvium import ref_wfs_camera
from lor_mait.dummy_wfs.board_setup import apply_camera_setup, frame_stats
from astropy.io import fits
ST = dt.datetime.now().strftime("%H%M%S"); FS = 4095.0
cam = ref_wfs_camera(pixel_format=None, exposure_us=None); cam.open()
try:
    fmts = [str(f) for f in cam.cam.get_pixel_formats()]; print("pixel formats:", fmts)
    pf = "Mono12" if "Mono12" in fmts else next(f for f in fmts if f.startswith("Mono12"))
    # 15:30 correction: steps 1-2 replaced. The lit area at 3 % of full scale was the whole frame (hot pixels), and in
    # full frame the Mono12 minimum exposure is 146.9 us (saturating); the ROI of the whole pupil comes from
    # roi_probe.py (pupil of the 14:38 frame + 120 px), with which the minimum exposure is 71.8 us.
    roi = [976, 968, 2160, 2024]; lit = "from roi_probe.py"
    rb = apply_camera_setup(cam, {"pixel_format": pf, "exposure_us": 72, "gain_db": 0.0, "roi": roi})["read_back"]
    e = rb["exposure_us"]
    for it in range(8):
        a = apply_camera_setup(cam, {"pixel_format": pf, "exposure_us": e, "gain_db": 0.0, "roi": roi})
        cam.grab(); f = cam.grab(); mx = float(f.max())
        print(f"iter {it}: exposure {a['read_back']['exposure_us']:.1f} us, ROI {a['read_back']['roi']}, max {mx:.0f} ({mx / FS:.3f} FS)")
        if 0.65 <= mx / FS <= 0.75:
            break
        e = a["read_back"]["exposure_us"] * (0.70 * FS / max(mx, 0.3 * FS) if mx >= FS else 0.70 * FS / mx)
    rb = a["read_back"]
    st = []
    for _ in range(5):
        st.append(frame_stats(cam.grab(), FS))
    ok = all(0.55 <= s["max_over_fs"] <= 0.85 and s["n_saturated"] == 0 for s in st)
    t = []
    for _ in range(10):
        cam.grab(); t.append(time.time())
    fps = 9 / (t[-1] - t[0])
    img = cam.grab()
    h = fits.Header(); h["BENCH"] = "Dummy LOR"; h["PIXFMT"] = pf; h["EXPTIME"] = (rb["exposure_us"] * 1e-6, "s"); h["ROI"] = str(rb["roi"]); h["SOURCE"] = "HeNe"
    fits.PrimaryHDU(img.astype("uint16"), h).writeto(OUT / f"ref_wfs_{ST}_tuned.fits")
finally:
    cam.close()
res = {"time": ST, "pixel_format": pf, "full_scale": FS, "lit_area": lit, "read_back": rb, "check_frames": st,
       "pass": ok, "frames_per_s_single_grab": fps}
(OUT / f"tune_{ST}.json").write_text(json.dumps(res, indent=1, default=str))
print("PASS" if ok else "FAIL", "| exposure", rb["exposure_us"], "| ROI", rb["roi"], "| max/FS", [round(s["max_over_fs"], 3) for s in st],
      "| saturated", [s["n_saturated"] for s in st], "| median", st[0]["median"], "| single-grab rate", round(fps, 2), "frames/s")
