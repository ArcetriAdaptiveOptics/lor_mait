# -*- coding: utf-8 -*-
"""Dummy LOR, 4 Dec 2026: stability and hysteresis of the open-loop PSM (S-330 through AFG1062 + E-504.00F), seen as
the pupil position on the REF WFS lenslet grid; also the stability of the spot pitch (focus) with the FCO still.

Prediction and criterion (written before the data, 16:00): (1) hold, 3 min, one point every 5 s: pupil drift
(max - min) < 0.02 lenslet per axis, pitch spread < 0.05 px; (2) hysteresis: after excursions of +-1 V on one axis and
the return to the set point, the pupil returns within +-0.03 lenslet of the first measurement (the repeat at 5 V in
the 15:50 scan agreed to 0.01-0.02 lenslet).

usage: python data/20261204/dummy_calib/psm_stability.py [--hold-s 180] [--every-s 5] [--cycles 3] [--step 1.0]
Stages start where they are (setup 1554 / align loops). Output: data/20261204/dummy_calib/<HHMMSS>_stability/
(stability.json, run.log, a FITS frame per point of the hysteresis part).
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

OUT = Path(__file__).resolve().parent
ROOT = OUT.parents[2]
sys.path.insert(0, str(ROOT))
from lor_mait.dummy_wfs import board_setup as BS  # noqa: E402
from lor_mait.dummy_wfs import loops  # noqa: E402
from lor_mait.dummy_wfs.alvium import ref_wfs_camera  # noqa: E402
from lor_mait.dummy_wfs.stages import make_stage  # noqa: E402
from lor_mait.paths import dummy_config  # noqa: E402


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--hold-s", type=float, default=180)
    ap.add_argument("--every-s", type=float, default=5)
    ap.add_argument("--cycles", type=int, default=3)
    ap.add_argument("--step", type=float, default=1.0)
    ap.add_argument("--nframes", type=int, default=3)
    ap.add_argument("--pre-move", default=None, metavar="A,B",
                    help="creep test (16:04): go to these voltages for 2 s, back to the set point, then the hold")
    a = ap.parse_args()
    cfg = yaml.safe_load(dummy_config().read_text(encoding="utf-8"))
    out = OUT / f"{dt.datetime.now():%H%M%S}_stability"; out.mkdir()

    def p(*x):
        t = f"{dt.datetime.now():%H:%M:%S}  " + " ".join(str(v) for v in x)
        print(t, flush=True)
        with open(out / "run.log", "a", encoding="utf-8") as fh:
            fh.write(t + "\n")

    setup = BS.load_setup(BS.pick_setup("default", cfg))
    fco = make_stage(cfg["devices"]["fco"], "FCO", False)
    psm = make_stage(cfg["devices"]["psm"], "PSM", False)
    cam = ref_wfs_camera(cfg, pixel_format=None, exposure_us=None)
    res: dict = {"args": vars(a), "hold": [], "hysteresis": []}
    try:
        fco.open(); psm.open(); cam.open()
        rb = BS.apply_camera_setup(cam, setup["devices"]["ref_wfs_cam"])["read_back"]; fs = BS.full_scale(rb["pixel_format"])
        V0 = psm.position(); res["psm_set"] = V0; res["fco"] = fco.position(); res["camera"] = rb
        p("set point PSM", V0, "FCO", res["fco"])
        if a.pre_move:
            pv = dict(zip("AB", map(float, a.pre_move.split(","))))
            psm.move(pv); time.sleep(2.0); psm.move(V0)
            res["pre_move"] = pv; p("pre-move to", pv, "for 2 s and back to", V0)
        # ---- part 1: hold
        t0 = time.time()
        while time.time() - t0 < a.hold_s:
            m = loops.measure(cam.grab, fs, a.nframes)
            m["t_s"] = round(time.time() - t0, 2); res["hold"].append(m)
            p(f"hold t {m['t_s']:6.1f} s: cell ({m['pupil_frac'][0]:.3f}, {m['pupil_frac'][1]:.3f}) pupil px "
              f"({m['pupil_px'][0]:.1f}, {m['pupil_px'][1]:.1f}) grid x0 ({m['tt_px'][0]:.1f}, {m['tt_px'][1]:.1f}) pitch {m['pitch_px']:.3f}")
            time.sleep(max(0.0, a.every_s - (time.time() - t0 - m["t_s"])))
        # ---- part 2: hysteresis
        for c in range(a.cycles):  # --cycles 0: hold only
            for ax in ("A", "B"):
                for sgn in (+1, -1):
                    exc = dict(V0); exc[ax] = V0[ax] + sgn * a.step
                    psm.move(exc); time.sleep(0.3)
                    me = loops.measure(cam.grab, fs, a.nframes)
                    psm.move(V0); time.sleep(0.3)
                    m = loops.measure(cam.grab, fs, a.nframes)
                    res["hysteresis"].append({"cycle": c, "axis": ax, "excursion_V": sgn * a.step, "at_excursion": me,
                                              "back": m, "t": dt.datetime.now().isoformat(timespec="seconds")})
                    p(f"cycle {c} {ax} {sgn * a.step:+.1f} V and back: cell ({m['pupil_frac'][0]:.3f}, {m['pupil_frac'][1]:.3f})"
                      f" (at the excursion ({me['pupil_frac'][0]:.3f}, {me['pupil_frac'][1]:.3f}))")
        # ---- summary against the criterion
        H = np.array([m["pupil_frac"] for m in res["hold"]]); ref = H[0]
        drift = H.max(axis=0) - H.min(axis=0)
        pitch = np.array([m["pitch_px"] for m in res["hold"]])
        B = np.array([h["back"]["pupil_frac"] for h in res["hysteresis"]]).reshape(-1, 2)
        dev = loops.wrap(B - ref) if len(B) else np.zeros((1, 2))
        res["summary"] = {"hold_n": len(H), "hold_drift_lenslet": drift.tolist(), "hold_std_lenslet": H.std(axis=0, ddof=1).tolist(),
                          "hold_pitch_spread_px": float(np.ptp(pitch)), "hold_pitch_std_px": float(pitch.std(ddof=1)),
                          "hyst_n": len(B), "hyst_max_abs_dev_lenslet": np.abs(dev).max(axis=0).tolist(),
                          "hyst_dev_by_axis_sign": [[h["axis"], h["excursion_V"], *loops.wrap(np.array(h["back"]["pupil_frac"]) - ref).round(4).tolist()] for h in res["hysteresis"]],
                          "pass_hold": bool(np.all(drift < 0.02) and np.ptp(pitch) < 0.05),
                          "pass_hysteresis": bool(np.all(np.abs(dev) < 0.03))}
        p("summary", json.dumps(res["summary"]))
        psm.move(V0)
    finally:
        cam.close(); psm.close(); fco.close()
        (out / "stability.json").write_text(json.dumps(res, indent=1, default=str), encoding="utf-8")
        p("done ->", out)
    return 0


if __name__ == "__main__":
    sys.exit(main())
