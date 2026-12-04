"""Dummy LOR, REF WFS Alvium (HeNe): exposure scan to choose the exposure of the initial board setup (4 Dec 2026).

Criterion written before the data: the chosen exposure gives the brightest pixel between 0.6 and 0.85 of full scale
(Mono8, 255) and no saturated pixel, in 3 frames of 3. Mono8, full frame, gain 0 dB. Writes scan.json and the
frame at the chosen exposure (FITS) next to this script.
"""
import json, sys, datetime as dt
from pathlib import Path
import numpy as np
OUT = Path(__file__).resolve().parent; ROOT = OUT.parents[2]; sys.path.insert(0, str(ROOT))
from lor_mait.dummy_wfs.alvium import ref_wfs_camera
from lor_mait.dummy_wfs.board_setup import apply_camera_setup
from astropy.io import fits

EXPS = [float(x) for x in sys.argv[1:]] or [4987, 3000, 2000, 1500, 1000, 700, 500, 300]   # 14:40 run: default list
STAMP = dt.datetime.now().strftime("%H%M%S")
cam = ref_wfs_camera(pixel_format=None, exposure_us=None)
print(cam.open(), "| exposure range us", cam.exposure_range_us())
rows = []
try:
    for e in EXPS:
        rb = apply_camera_setup(cam, {"pixel_format": "Mono8", "exposure_us": e, "gain_db": 0.0, "roi": None})["read_back"]
        cam.grab()                                      # discard one frame after the change
        fr = [cam.grab() for _ in range(3)]
        st = [{"max": float(f.max()), "p99_99": float(np.percentile(f, 99.99)), "n_sat": int((f >= 255).sum()),
               "median": float(np.median(f))} for f in fr]
        rows.append({"exposure_us": rb["exposure_us"], "frames": st, "temperature_C": float(cam.feature("DeviceTemperature").get())})
        print(f"{rb['exposure_us']:8.1f} us  max {[s['max'] for s in st]}  p99.99 {[s['p99_99'] for s in st]}  "
              f"n_sat {[s['n_sat'] for s in st]}  median {st[0]['median']}")
    ok = [r for r in rows if all(0.6 * 255 <= s["max"] <= 0.85 * 255 and s["n_sat"] == 0 for s in r["frames"])]
    pick = max(ok, key=lambda r: r["exposure_us"]) if ok else None
    print("chosen:", pick and pick["exposure_us"])
    if pick:
        apply_camera_setup(cam, {"pixel_format": "Mono8", "exposure_us": pick["exposure_us"], "gain_db": 0.0, "roi": None})
        cam.grab(); img = cam.grab()
        h = fits.Header(); h["BENCH"] = "Dummy LOR"; h["EXPTIME"] = (pick["exposure_us"] * 1e-6, "s"); h["SOURCE"] = "HeNe"
        h["DATE-OBS"] = dt.datetime.now().isoformat(timespec="seconds")
        fits.PrimaryHDU(img.astype("uint8"), h).writeto(OUT / f"ref_wfs_{dt.datetime.now():%H%M%S}_{pick['exposure_us']:.0f}us.fits")
finally:
    cam.close()
(OUT / f"scan_{STAMP}.json").write_text(json.dumps({"criterion": "max in [0.6, 0.85] FS and 0 saturated in 3/3 frames",
                                           "rows": rows, "chosen_us": pick and pick["exposure_us"]}, indent=1))
