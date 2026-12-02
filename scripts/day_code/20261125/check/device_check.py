# -*- coding: utf-8 -*-
"""25 Nov 2026: read-only check of the devices the morning routine does not use, after the power cycle.

Alvium (192.168.35.114) and GC1350 (192.168.34.111): open, exposure tuned for a peak 0.3-0.85 of full scale
(starting exposure from the bench recap), 5 frames, peak, centroid and second-moment radius of the spot;
one frame saved as FITS with the exposure in the header. MTS50 stage: status and position read only, no move.
Source in the fibre: SLS201 lamp, wheel 1, shutter open, DM released (zero). Output next to this script.
"""
from __future__ import annotations

import datetime as dt
import json
import sys
from pathlib import Path

import numpy as np
import yaml
from astropy.io import fits

OUT = Path(__file__).resolve().parent
ROOT = OUT.parents[2]
sys.path.insert(0, str(ROOT))
from relay_align.lab.devices import VimbaCamera  # noqa: E402
from relay_align.lab.mts50 import MTS50  # noqa: E402

cfg = yaml.safe_load((ROOT / "lab" / "lab_config.yaml").read_text())
stamp = dt.datetime.now().strftime("%Y%m%d_%H%M%S")
LOG = OUT / f"device_check_{stamp}.txt"


def p(*x):
    t = f"{dt.datetime.now():%H:%M:%S}  " + " ".join(str(v) for v in x)
    print(t, flush=True)
    with open(LOG, "a") as fh:
        fh.write(t + "\n")


def spot(img):
    b = np.median(img)
    peak = float(img.max())
    iy, ix = np.unravel_index(np.argmax(img), img.shape)
    y0, y1, x0, x1 = max(iy - 40, 0), iy + 41, max(ix - 40, 0), ix + 41
    s = np.clip(img[y0:y1, x0:x1] - b, 0, None)
    yy, xx = np.mgrid[y0:y1, x0:x1]
    w = s.sum()
    cx, cy = (s * xx).sum() / w, (s * yy).sum() / w
    r2 = np.sqrt((s * ((xx - cx) ** 2 + (yy - cy) ** 2)).sum() / w)
    return peak, b, cx, cy, r2


res = {}
GC = dict(cfg["devices"]["cam1"], camera_id="192.168.34.111", pixel_um=4.65, exposure_us=1000,
          exposure_min_us=10, exposure_max_us=1_000_000)
GC.pop("link_limit_MBps", None)
for name, c in (("alvium", dict(cfg["devices"]["cam1"], exposure_us=500)), ("gc1350", GC)):
    cam = VimbaCamera(c)
    try:
        p(name, "open:", cam.open())
        fs = float(c["full_scale"])
        lo, hi = cam.exposure_range_us()
        for _ in range(10):
            img = cam.grab(); exp = cam.get_exposure_us(); pk = img.max() / fs
            if 0.3 <= pk <= 0.85:
                break
            new = exp * (0.3 if pk >= 0.99 else 0.6 / max(pk, 1e-3))
            new = float(np.clip(new, max(lo, c["exposure_min_us"]) * 1.001, min(hi, c["exposure_max_us"])))
            if abs(new - exp) / exp < 0.01:
                break
            cam.set_exposure_us(new); cam.grab()
        rows = [spot(cam.grab()) for _ in range(5)]
        img = cam.grab(); exp = cam.get_exposure_us()
        a = np.array(rows)
        r = {"exposure_us": exp, "peak_fs": float(a[:, 0].mean() / fs), "bg_grey": float(a[:, 1].mean()),
             "cx_px": float(a[:, 2].mean()), "cy_px": float(a[:, 3].mean()),
             "c_sd_px": float(np.hypot(a[:, 2].std(), a[:, 3].std())), "r2_px": float(a[:, 4].mean()),
             "shape": list(img.shape)}
        res[name] = r
        p(name, json.dumps(r))
        h = fits.Header(); h["EXPOSURE"] = (exp, "us"); h["CAMERA"] = c["camera_id"]; h["SOURCE"] = "SLS201 wheel 1"
        fits.writeto(OUT / f"{name}_{stamp}.fits", img.astype(np.uint16), h)
    except Exception as e:  # noqa: BLE001
        res[name] = {"error": repr(e)}; p(name, "ERROR", repr(e))
    finally:
        cam.close()

st = MTS50(cfg["devices"]["fn_stage"]["serial"])
try:
    p("stage open:", st.open())
    res["mts50"] = {"position_mm": st.position_mm(), "status": st.status()}
    p("stage", res["mts50"])
except Exception as e:  # noqa: BLE001
    res["mts50"] = {"error": repr(e)}; p("stage ERROR", repr(e))
finally:
    st.close()
(OUT / f"device_check_{stamp}.json").write_text(json.dumps(res, indent=1))
p("done")
