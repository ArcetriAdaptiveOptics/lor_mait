# -*- coding: utf-8 -*-
"""Dummy LOR, live check of the FCO axis alignment: how much the REF WFS spots move sideways when the FCO moves.

usage: python dummy_wfs/scripts/fco_axis_check.py [--x1 1.883] [--x2 13.883] [--cycles 0] [--nframes 2] [--full-frame]
                                                  [--setup default] [--note TEXT] [--simulate]

Why (log 20261209 §8): the FCO (a mirror pair on a linear stage) moved by dx along an axis tilted by alpha from the
beam shifts the beam sideways by 2 dx sin(alpha); after the collimator (f = 100 mm) this is a tilt 2 dx sin(alpha) / f,
seen on the REF WFS as a common shift of all the spots by d x tilt (d = lenslet-camera distance, 13.67 mm). On 9 Dec
alpha was about 1 deg: 4.8 um of spot shift per mm of FCO.

Method: the FCO goes back and forth between x1 and x2 (default: Z4 = 0 -/+ 6 mm); at each end the mean of `nframes`
frames is analysed (lor_mait.dummy_wfs.shs.find_spots); the spots of the two ends are paired by nearest neighbour and
their displacements fitted as d_k = T + s (r_k - c), c = flux-weighted centre of the spots at x1 (the pupil centre):
T = common shift (tip-tilt at the pupil centre), s = change of scale (defocus). Printed every cycle: T per mm of FCO
in camera x and y (um/mm) and the equivalent axis tilt alpha (deg, signed, along camera x and y: which mechanical
adjuster moves which component is found by turning it); the spot centroid at x1 (px, to see the beam move while
adjusting); the pupil slide (lenslet). Target: |T| < 0.5 um/mm (alpha < 0.1 deg). Runs until Ctrl+C, the file STOP in
the run folder, or --cycles N. At the end the FCO goes back to where it started.
Run folder data/YYYYMMDD/YYYYMMDD_HHMMSS_fco_axis_check/ (run.log, cycles.json, frames of the first and last cycle).
"""
from __future__ import annotations

import argparse
import datetime as dt
import json
import sys
from pathlib import Path

import numpy as np
import yaml

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
from lor_mait.dummy_wfs import board_setup as BS  # noqa: E402
from lor_mait.dummy_wfs.shs import LensletArray, find_spots  # noqa: E402
from lor_mait.dummy_wfs.stages import make_stage  # noqa: E402
from lor_mait.paths import dummy_config, run_dir  # noqa: E402

PIX_UM = 2.74
D_MM = 35.6 * 0.384          # lenslet-camera distance (log 20261209 §3.1)
F_MM = 100.0                 # collimator focal length (log 20261209 §9.3)


class SimCamera:
    """--simulate: spots shift by `tilt_um_per_mm` per mm of FCO, scale 1 - 0.0027 (x - 7.883)."""

    def __init__(self, fco, tilt_um_per_mm=(-3.8, 3.0)):
        self.fco, self.t = fco, np.asarray(tilt_um_per_mm) / PIX_UM

    def grab(self):
        from lor_mait.dummy_wfs.shs import synthetic_frame
        x = self.fco.position()["1"] - 7.883
        return synthetic_frame(scale=1 - 0.0027 * x, pupil=(0.0, 0.0), shift_px=tuple(self.t * x), n=13)

    def close(self):
        pass


def common_shift(sp1: np.ndarray, sp2: np.ndarray, pitch_px: float) -> dict:
    """Pair the spots of two frames and fit d = T + s (r - c). Returns T (px), s, n, rms (px), centre c (px)."""
    xy1, xy2, w = sp1[:, :2], sp2[:, :2], sp1[:, 2]
    dd = np.linalg.norm(xy1[:, None, :] - xy2[None, :, :], axis=2)
    j = dd.argmin(axis=1)
    ok = (dd[np.arange(len(xy1)), j] < 0.35 * pitch_px) & (np.bincount(j, minlength=len(xy2))[j] == 1)
    c = (w[ok, None] * xy1[ok]).sum(axis=0) / w[ok].sum()
    r = xy1[ok] - c; d = xy2[j[ok]] - xy1[ok]
    M = np.zeros((2 * ok.sum(), 3)); M[0::2, 0] = 1; M[1::2, 1] = 1; M[0::2, 2] = r[:, 0]; M[1::2, 2] = r[:, 1]
    coef, *_ = np.linalg.lstsq(M, d.reshape(-1), rcond=None)
    res = d.reshape(-1) - M @ coef
    return {"T_px": coef[:2], "s": float(coef[2]), "n": int(ok.sum()), "rms_px": float(np.sqrt((res ** 2).mean())),
            "c_px": c}


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--x1", type=float, default=1.883)
    ap.add_argument("--x2", type=float, default=13.883)
    ap.add_argument("--cycles", type=int, default=0, help="0 = until Ctrl+C or STOP")
    ap.add_argument("--nframes", type=int, default=2)
    ap.add_argument("--setup", default="default")
    ap.add_argument("--full-frame", action="store_true", help="whole sensor instead of the ROI of the setup "
                    "(the beam may move while adjusting)")
    ap.add_argument("--min-pairs", type=int, default=30)
    ap.add_argument("--max-spots", type=int, default=400, help="more spots than this = noise (light blocked)")
    ap.add_argument("--max-rms", type=float, default=1.0, help="px; normal 0.16-0.5 (fewer spots: higher); light cut at one end: about 3.5")
    ap.add_argument("--max-fails", type=int, default=100, help="stop after this many skipped readings in a row")
    ap.add_argument("--note", default="")
    ap.add_argument("--simulate", action="store_true")
    ap.add_argument("--config", default=str(dummy_config()))
    a = ap.parse_args(argv)
    if (ROOT / ".claude" / "OFFLINE").exists() and not a.simulate:
        raise SystemExit("OFFLINE mode: no bench (use --simulate)")
    cfg = yaml.safe_load(Path(a.config).read_text(encoding="utf-8"))
    out = run_dir("fco_axis_check_sim" if a.simulate else "fco_axis_check", cfg)
    L = LensletArray()

    def p(*x):
        t = f"{dt.datetime.now():%H:%M:%S}  " + " ".join(str(v) for v in x)
        print(t, flush=True)
        with open(out / "run.log", "a", encoding="utf-8") as fh:
            fh.write(t + "\n")

    setup = BS.load_setup(BS.pick_setup(a.setup, cfg))
    fco = make_stage(cfg["devices"]["fco"] | ({"sim_travel": {"1": [0.0, 26.0]}} if a.simulate else {}), "FCO", a.simulate)
    cam = None; cycles = []; x_start = None
    try:
        fco.open()
        if a.simulate:
            fco.reference(); fco.move({"1": 7.883}); cam = SimCamera(fco)
        else:
            if not all(fco.is_referenced().values()):
                raise SystemExit("FCO not referenced: run the morning routine (or fco_move home) first")
            from lor_mait.dummy_wfs.alvium import ref_wfs_camera
            import time
            for attempt in range(7):          # a GigE camera stays locked for a few s after a previous run is killed
                try:
                    cam = ref_wfs_camera(cfg, pixel_format=None, exposure_us=None); cam.open(); break
                except Exception as e:  # noqa: BLE001
                    cam = None
                    if attempt == 6:
                        raise
                    p(f"camera busy ({type(e).__name__}), retrying in 5 s"); time.sleep(5)
            BS.apply_camera_setup(cam, setup["devices"]["ref_wfs_cam"] | ({"roi": None} if a.full_frame else {}))
        x_start = fco.position()["1"]
        dx = a.x2 - a.x1
        p(f"FCO axis check | FCO {x_start:.3f} mm, cycles between {a.x1} and {a.x2} mm | STOP file: {out / 'STOP'} |",
          a.note)
        p("columns: spot shift per mm of FCO (um/mm, camera x y) | axis tilt (deg, x y) | spot centroid at x1 (px) |"
          " scale change | pairs, fit rms")

        fs = 4095.0 if a.simulate else BS.full_scale(setup["devices"]["ref_wfs_cam"]["pixel_format"])

        def grab_at(x):
            fco.move({"1": x})
            img = np.mean([cam.grab() for _ in range(a.nframes)], axis=0)
            # light blocked: an empty frame has no spots, and the spot finder would take its noise for thousands of
            # spots (17:07, 63849: 34 GB to pair them); such a frame is not analysed
            if np.percentile(img, 99.99) - np.median(img) < 0.05 * fs:
                return img, np.zeros((0, 3))
            sp = find_spots(img, L.pitch_px)
            return img, (sp if len(sp) <= a.max_spots else sp[:0])        # noise taken for spots: skip

        # Readings are skipped, never fatal (user, 9 Dec: the light is blocked now and then to check the PSM): a frame
        # error, too few spots or paired spots, or a poor fit (rms > --max-rms: light cut during one of the two ends).
        k = 0; saved = False; fails = 0
        while (a.cycles == 0 or k < a.cycles) and not (out / "STOP").exists():
            why = None
            try:
                img1, s1 = grab_at(a.x1); img2, s2 = grab_at(a.x2)
                if min(len(s1), len(s2)) < a.min_pairs:
                    why = f"too few spots ({len(s1)}, {len(s2)})"
                else:
                    r = common_shift(s1, s2, L.pitch_px)
                    if r["n"] < a.min_pairs:
                        why = f"too few paired spots ({r['n']})"
                    elif r["rms_px"] > a.max_rms:
                        why = f"poor fit (rms {r['rms_px']:.2f} px, {r['n']} pairs)"
            except KeyboardInterrupt:
                raise
            except Exception as e:  # noqa: BLE001  camera / analysis error: skip this reading
                why = f"error {type(e).__name__}: {e}"[:150]
            if why:
                fails += 1
                p(f"{k:3d}  skipped: {why} (light blocked or beam off the camera?)")
                k += 1
                if fails >= a.max_fails:
                    p(f"{fails} readings skipped in a row: stopping"); break
                continue
            fails = 0
            T = r["T_px"] * PIX_UM / dx                                  # um of spot shift per mm of FCO
            alpha = np.degrees(np.arcsin(np.clip(T * 1e-3 / D_MM * F_MM / 2, -1, 1)))
            c = {"t": dt.datetime.now().isoformat(timespec="seconds"), "T_um_per_mm": T.tolist(),
                 "alpha_deg": alpha.tolist(), "T_abs_um_per_mm": float(np.hypot(*T)), "centroid_x1_px": r["c_px"].tolist(),
                 "scale_change": r["s"], "n_pairs": r["n"], "fit_rms_px": r["rms_px"]}
            cycles.append(c)
            p(f"{k:3d}  shift {T[0]:+6.2f} {T[1]:+6.2f} um/mm (|{c['T_abs_um_per_mm']:5.2f}|)  tilt {alpha[0]:+6.3f}"
              f" {alpha[1]:+6.3f} deg  centroid ({r['c_px'][0]:7.1f}, {r['c_px'][1]:7.1f})  scale {r['s']:+.4f}"
              f"  n {r['n']} rms {r['rms_px']:.2f} px" + ("   OK (< 0.5 um/mm)" if c["T_abs_um_per_mm"] < 0.5 else ""))
            if not saved:
                saved = True
                from astropy.io import fits
                fits.PrimaryHDU(img1.astype("float32")).writeto(out / "first_x1.fits")
                fits.PrimaryHDU(img2.astype("float32")).writeto(out / "first_x2.fits")
            k += 1
    except KeyboardInterrupt:
        p("stopped (Ctrl+C)")
    finally:
        try:
            if x_start is not None:
                fco.move({"1": x_start}); p(f"FCO back to {fco.position()['1']:.4f} mm")
        finally:
            if cam is not None:
                cam.close()
            fco.close()
            json.dump({"args": vars(a), "cycles": cycles}, open(out / "cycles.json", "w"), indent=1)
            p("done ->", out)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
