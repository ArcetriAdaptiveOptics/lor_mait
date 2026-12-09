# -*- coding: utf-8 -*-
"""Dummy LOR, 4 Dec 2026: put the FCO at the minimum |Z4| inside its travel and centre the pupil on a lenslet corner
with the PSM (a few closed-loop iterations with the psm_pupil matrix), then save the frames.

usage: python data/20261204/dummy_calib/centre_pupil.py --fco 0.0 --start 6.29,6.31 [--iter 4] [--tol 0.02]

Error = fractional part of the pupil centre on the lenslet grid minus (0.5, 0.5), wrapped to [-0.5, 0.5) (it does not
depend on the integer origin); correction dV = -M^-1 error, M = matrix of the newest psm calibration
(dummy_wfs/calibration/psm/). Output: data/20261204/dummy_calib/<HHMMSS>_centre/ (frames, centre.json, run.log).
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


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--fco", type=float, default=0.0)
    ap.add_argument("--start", default=None)
    ap.add_argument("--iter", type=int, default=4)
    ap.add_argument("--tol", type=float, default=0.02)
    ap.add_argument("--roi", default="540,790,2500,2500")
    ap.add_argument("--exposure-us", type=float, default=82.5)
    ap.add_argument("--nframes", type=int, default=5)
    a = ap.parse_args()
    cfg = yaml.safe_load(dummy_config().read_text(encoding="utf-8"))
    cal = BS.load_calibration("psm", cfg)
    if cal["status"] != "OK":
        raise SystemExit(f"psm calibration {cal['status']}")
    M = np.array(cal["data"]["matrix"], float)
    out = OUT / f"{dt.datetime.now():%H%M%S}_centre"; out.mkdir()

    def p(*x):
        t = f"{dt.datetime.now():%H:%M:%S}  " + " ".join(str(v) for v in x)
        print(t, flush=True)
        with open(out / "run.log", "a", encoding="utf-8") as fh:
            fh.write(t + "\n")

    p("psm calibration", cal["file"], "matrix", M.tolist())
    fco = make_stage(cfg["devices"]["fco"], "FCO", False)
    psm = make_stage(cfg["devices"]["psm"], "PSM", False)
    cam = ref_wfs_camera(cfg, pixel_format=None, exposure_us=None)
    spec = {"pixel_format": "Mono12", "exposure_us": a.exposure_us, "gain_db": 0.0,
            "roi": [int(v) for v in a.roi.split(",")]}
    res: dict = {"args": vars(a), "calibration": str(cal["file"]), "iterations": []}
    try:
        fco.open(); psm.open(); cam.open()
        fax = fco.axes[0]
        app = BS.apply_camera_setup(cam, spec); rb = app["read_back"]; fs = BS.full_scale(rb["pixel_format"])
        e = cam.cam.ExposureTime
        res["camera"] = rb; res["camera_warnings"] = app["warnings"]; res["exposure_range_us"] = list(e.get_range())
        p("camera", rb, "| warnings", app["warnings"], "| exposure range", e.get_range())
        fco.move({fax: a.fco})
        V = np.array([float(v) for v in a.start.split(",")]) if a.start else np.array([psm.position()["A"], psm.position()["B"]])
        for k in range(a.iter + 1):
            V = np.clip(V, 0.0, 10.0)
            psm.move({"A": float(V[0]), "B": float(V[1])}); time.sleep(0.3)
            ppos = psm.position(); fpos = fco.position()[fax]
            cam.grab()
            cube = np.array([cam.grab() for _ in range(a.nframes)], dtype=np.uint16)
            img = cube.mean(axis=0)
            r = analyse(img, fs, thr=0.03)
            frac = np.array(r["pupil_frac"]); err = (frac - 0.5 + 0.5) % 1.0 - 0.5
            srt = np.sort(img.ravel())
            it = {"k": k, "psm": ppos, "fco": fpos, "pupil_frac": frac.tolist(), "error_lenslet": err.tolist(),
                  "pupil_px_roi": r["pupil_px"], "pitch_px": r["pitch_px"], "z4_nm_auto_radius": r["z4_nm"],
                  "n_spots": r["n_spots"], "grid_rms_px": r["grid_rms_px"], "max_over_fs": r["max_over_fs"],
                  "second_max_over_fs": float(srt[-2] / fs), "p99_99_over_fs": float(srt[int(0.9999 * len(srt))] / fs),
                  "n_full_scale_mean_frame": r["n_full_scale"],
                  "n_full_scale_any_frame": int((cube >= fs).any(axis=0).sum())}
            res["iterations"].append(it)
            hdr = fits.Header()
            for kk, vv in (("BENCH", "Dummy LOR"), ("CAMERA", "Alvium G1-2040m"), ("PIXFMT", rb["pixel_format"]),
                           ("EXPTIME", rb["exposure_us"] * 1e-6), ("ROI", str(rb["roi"])), ("SOURCE", "HeNe"),
                           ("FCO_1", fpos), ("PSM_A", ppos["A"]), ("PSM_B", ppos["B"]),
                           ("DATE-OBS", dt.datetime.now().isoformat(timespec="seconds"))):
                hdr[kk] = vv
            fits.writeto(out / f"centre_{k:02d}.fits", cube, hdr)
            p(f"it {k}: FCO {fpos:.4f} PSM A {ppos['A']:.4f} B {ppos['B']:.4f} -> pupil frac ({frac[0]:.3f}, {frac[1]:.3f}),"
              f" error ({err[0]:+.3f}, {err[1]:+.3f}) lenslet, pitch {r['pitch_px']:.2f} px, max/FS {r['max_over_fs']:.3f}"
              f" 2nd {it['second_max_over_fs']:.3f} p99.99 {it['p99_99_over_fs']:.3f}, sat any frame {it['n_full_scale_any_frame']}")
            if np.all(np.abs(err) < a.tol) or k == a.iter:
                break
            V = V + np.linalg.solve(M, -err)
        res["final"] = res["iterations"][-1]
        res["converged"] = bool(np.all(np.abs(np.array(res["final"]["error_lenslet"])) < a.tol))
        p("converged" if res["converged"] else "NOT converged", "| final PSM", res["final"]["psm"], "FCO", res["final"]["fco"])
    finally:
        cam.close(); psm.close(); fco.close()
        (out / "centre.json").write_text(json.dumps(res, indent=1, default=str), encoding="utf-8")
        p("done ->", out)
    return 0


if __name__ == "__main__":
    sys.exit(main())
