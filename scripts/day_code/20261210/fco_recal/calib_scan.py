# -*- coding: utf-8 -*-
"""Dummy LOR, 4 Dec 2026: FCO and PSM scans with REF WFS frames, for the fco_z4 and psm_pupil calibrations.
Copied unchanged on 9 Dec 2026 for the check of the shear-plate collimation (log 20261209 section 5); outputs go to
data/20261209/fco_shear_check/<HHMMSS>_fco/. Planned: fco 0 26 14 --roi 528,784,2496,2500 --exposure-us 82.465.

usage: python data/20261204/dummy_calib/calib_scan.py fco  3 23 11      # FCO from, to (mm), n points
       python data/20261204/dummy_calib/calib_scan.py psm  1.0 3 [--center A,B]   # half span (V), n per axis
       options: --exposure-us 147 --roi full|x,y,w,h --nframes 3 --settle 0.3

Every point: move (read back), settle, `nframes` Mono12 frames saved as one FITS cube (header: FCO, PSM, exposure,
ROI), analysis with lor_mait.dummy_wfs.shs.analyse on the mean frame. At the end the stages go back to the start
positions. Output: data/20261204/dummy_calib/<HHMMSS>_<fco|psm>/ (frames, scan.json, run.log).
"""
from __future__ import annotations

import argparse
import datetime as dt
import json
import sys
import time
from pathlib import Path

import numpy as np
import yaml
from astropy.io import fits

OUT = Path(__file__).resolve().parent
ROOT = OUT.parents[2]
sys.path.insert(0, str(ROOT))
from lor_mait.dummy_wfs import board_setup as BS  # noqa: E402
from lor_mait.dummy_wfs.alvium import ref_wfs_camera  # noqa: E402
from lor_mait.dummy_wfs.shs import analyse  # noqa: E402
from lor_mait.dummy_wfs.stages import make_stage  # noqa: E402
from lor_mait.paths import dummy_config  # noqa: E402

KEEP = ("n_spots", "pitch_px", "pitch_xy_px", "scale_vs_lenslet", "rotation_deg", "grid_rms_px", "pupil_radius_mm",
        "n_lit", "z4_nm", "pupil_ij", "pupil_frac", "pupil_px", "tt_px", "max_over_fs", "n_full_scale")


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("what", choices=["fco", "psm"])
    ap.add_argument("vals", nargs="+", type=float)
    ap.add_argument("--center", default=None)
    ap.add_argument("--exposure-us", type=float, default=147.0)
    ap.add_argument("--roi", default="full")
    ap.add_argument("--nframes", type=int, default=3)
    ap.add_argument("--settle", type=float, default=0.3)
    a = ap.parse_args()
    cfg = yaml.safe_load(dummy_config().read_text(encoding="utf-8"))
    out = OUT / f"{dt.datetime.now():%H%M%S}_{a.what}"
    out.mkdir()

    def p(*x):
        t = f"{dt.datetime.now():%H:%M:%S}  " + " ".join(str(v) for v in x)
        print(t, flush=True)
        with open(out / "run.log", "a", encoding="utf-8") as fh:
            fh.write(t + "\n")

    fco = make_stage(cfg["devices"]["fco"], "FCO", False)
    psm = make_stage(cfg["devices"]["psm"], "PSM", False)
    roi = None if a.roi == "full" else [int(v) for v in a.roi.split(",")]
    spec = {"pixel_format": "Mono12", "exposure_us": a.exposure_us, "gain_db": 0.0, "roi": roi}
    cam = ref_wfs_camera(cfg, pixel_format=None, exposure_us=None)
    res: dict = {"what": a.what, "args": a.vals, "spec": spec, "points": []}
    try:
        fco.open(); psm.open(); cam.open()
        fax = fco.axes[0]
        if not fco.is_referenced()[fax]:
            raise SystemExit("FCO not referenced")
        app = BS.apply_camera_setup(cam, spec)
        rb = app["read_back"]
        if app.get("warnings"):
            p("camera setup warnings:", app["warnings"])
        res["camera_warnings"] = app.get("warnings")
        fs = BS.full_scale(rb["pixel_format"])
        f0 = fco.position()[fax]; p0 = psm.position()
        res.update(camera=rb, fco_start=f0, psm_start=p0)
        p("start FCO", f0, "PSM", p0, "| camera", rb)
        if a.what == "fco":
            targets = [({fax: float(v)}, None) for v in np.linspace(a.vals[0], a.vals[1], int(a.vals[2]))]
        else:
            half, n = a.vals[0], int(a.vals[1])
            c = {"A": p0["A"], "B": p0["B"]} if a.center is None else dict(zip("AB", map(float, a.center.split(","))))
            offs = np.linspace(-half, half, n)
            targets = [(None, {"A": c["A"] + o, "B": c["B"]}) for o in offs] + \
                      [(None, {"A": c["A"], "B": c["B"] + o}) for o in offs] + [(None, dict(c))]
        for k, (ft, pt) in enumerate(targets):
            if ft:
                fco.move(ft)
            if pt:
                psm.move(pt)
            time.sleep(a.settle)
            fpos = fco.position()[fax]; ppos = psm.position()
            cam.grab()
            cube = np.array([cam.grab() for _ in range(a.nframes)], dtype=np.uint16)
            hdr = fits.Header()
            hdr["BENCH"] = "Dummy LOR"; hdr["CAMERA"] = "Alvium G1-2040m"; hdr["PIXFMT"] = rb["pixel_format"]
            hdr["EXPTIME"] = (rb["exposure_us"] * 1e-6, "s"); hdr["ROI"] = str(rb["roi"]); hdr["SOURCE"] = "HeNe"
            hdr["FCO_1"] = fpos; hdr["PSM_A"] = ppos["A"]; hdr["PSM_B"] = ppos["B"]
            hdr["DATE-OBS"] = dt.datetime.now().isoformat(timespec="seconds")
            name = f"{a.what}_{k:02d}.fits"
            fits.writeto(out / name, cube, hdr)
            try:
                r = analyse(cube.mean(axis=0), fs, thr=0.03)
                r = {kk: r[kk] for kk in KEEP}
            except Exception as ex:  # noqa: BLE001
                r = {"error": str(ex)}
            res["points"].append({"k": k, "fco": fpos, "psm": ppos, "file": name, **r})
            if "error" in r:
                p(f"{k:2d} FCO {fpos:.4f} PSM {ppos} -> {r['error']}")
            else:
                p(f"{k:2d} FCO {fpos:.4f} PSM A {ppos['A']:.3f} B {ppos['B']:.3f} -> pitch {r['pitch_px']:.2f} px "
                  f"Z4 {r['z4_nm']:+.0f} nm, pupil ij ({r['pupil_ij'][0]:+.3f}, {r['pupil_ij'][1]:+.3f}) px "
                  f"({r['pupil_px'][0]:.0f}, {r['pupil_px'][1]:.0f}), n {r['n_spots']}, max/FS {r['max_over_fs']:.2f}, "
                  f"sat {r['n_full_scale']}")
        fco.move({fax: f0}); psm.move(p0)
        res["fco_end"] = fco.position()[fax]; res["psm_end"] = psm.position()
        p("back to start: FCO", res["fco_end"], "PSM", res["psm_end"])
    finally:
        cam.close(); psm.close(); fco.close()
        (out / "scan.json").write_text(json.dumps(res, indent=1, default=str), encoding="utf-8")
        p("done ->", out)
    return 0


if __name__ == "__main__":
    sys.exit(main())
