# -*- coding: utf-8 -*-
"""Dummy LOR, alignment loops on the REF WFS: centre the pupil on a lenslet corner with the PSM, set the focus (Z4)
with the FCO.

usage: python dummy_wfs/scripts/align_loops.py pupil              # PSM loop only
       python dummy_wfs/scripts/align_loops.py focus [--z4 0]     # FCO loop only (target Z4 in nm RMS)
       python dummy_wfs/scripts/align_loops.py both               # focus first, then pupil (the pupil moves a little
                                                                  # with the FCO, 4 Dec 2026)
       options: --setup default|last|<file> (camera settings only; the stages start where they are)
                --tol 0.04 (lenslet) --tol-nm 100 --nframes 3 --save-setup TAG (writes a new dated board setup with
                the final positions, not made default) --note TEXT --simulate (synthetic frames, no hardware)

Loops: lor_mait.dummy_wfs.loops (method in its docstring). Calibrations: the default ones of
dummy_wfs/config/lab_config.yaml (newest file of dummy_wfs/calibration/psm|fco/ when null). Run folder
data/YYYYMMDD/YYYYMMDD_HHMMSS_align_loops/ (run.log, result.json, frame_start.fits, frame_end.fits).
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
from lor_mait.dummy_wfs import loops  # noqa: E402
from lor_mait.dummy_wfs.stages import make_stage  # noqa: E402
from lor_mait.paths import dummy_config, run_dir  # noqa: E402


class SimCamera:
    """Synthetic REF WFS for --simulate: pupil = u5 + M (V - 5), pitch = 136.5 - 0.41 x (4 Dec 2026 values)."""

    def __init__(self, psm, fco):
        from lor_mait.dummy_wfs.shs import LensletArray
        self.psm, self.fco, self.p0 = psm, fco, LensletArray().pitch_px

    def grab(self):
        from lor_mait.dummy_wfs.shs import synthetic_frame
        p = self.psm.position(); x = self.fco.position()["1"]
        u = np.array([-0.07, -0.37]) + np.array([[-0.09, -0.24], [-0.17, 0.07]]) @ (np.array([p["A"], p["B"]]) - 5.0)
        return synthetic_frame(scale=(136.5 - 0.41 * x) / self.p0, pupil=tuple(u), n=17)

    def close(self):
        pass


def save_fits(path, img, hdr_items):
    from astropy.io import fits
    h = fits.Header()
    for k, v in hdr_items.items():
        h[k[:8]] = v
    fits.PrimaryHDU(np.asarray(img).astype("uint16"), h).writeto(path)


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("what", choices=["pupil", "focus", "both"])
    ap.add_argument("--z4", type=float, default=0.0, help="focus target, nm RMS (Noll Z4)")
    ap.add_argument("--tol", type=float, default=0.04)
    ap.add_argument("--tol-nm", type=float, default=100.0)
    ap.add_argument("--nframes", type=int, default=3)
    ap.add_argument("--setup", default="default")
    ap.add_argument("--save-setup", default=None, metavar="TAG")
    ap.add_argument("--note", default="")
    ap.add_argument("--simulate", action="store_true")
    ap.add_argument("--config", default=str(dummy_config()))
    a = ap.parse_args(argv)
    if (ROOT / ".claude" / "OFFLINE").exists() and not a.simulate:
        raise SystemExit("OFFLINE mode: no bench (use --simulate)")
    cfg = yaml.safe_load(Path(a.config).read_text(encoding="utf-8"))
    out = run_dir("align_loops_sim" if a.simulate else "align_loops", cfg)
    res: dict = {"what": a.what, "note": a.note, "simulate": a.simulate, "args": vars(a)}

    def p(*x):
        t = f"{dt.datetime.now():%H:%M:%S}  " + " ".join(str(v) for v in x)
        print(t, flush=True)
        with open(out / "run.log", "a", encoding="utf-8") as fh:
            fh.write(t + "\n")

    cal = {lp: BS.load_calibration(lp, cfg) for lp in ("psm", "fco")}
    for lp in (("psm",) if a.what == "pupil" else ("fco",) if a.what == "focus" else ("fco", "psm")):
        if cal[lp]["status"] != "OK":
            raise SystemExit(f"{lp} calibration {cal[lp]['status']}: {cal[lp].get('why', '')}")
    res["calibrations"] = {lp: c.get("file") for lp, c in cal.items()}
    p("align loops", a.what, "| calibrations", res["calibrations"], "|", a.note)
    sf = BS.pick_setup(a.setup, cfg); setup = BS.load_setup(sf)
    fco = make_stage(cfg["devices"]["fco"] | ({"sim_travel": {"1": [0.0, 26.0]}} if a.simulate else {}), "FCO", a.simulate)
    psm = make_stage(cfg["devices"]["psm"], "PSM", a.simulate)
    cam = None
    try:
        fco.open(); psm.open()
        if a.simulate:
            fco.reference(); fco.move({"1": 13.0}); psm.move({"A": 5.0, "B": 5.0})
            cam = SimCamera(psm, fco); fs = 4095.0; rb = {"simulated": True}
        else:
            if not all(fco.is_referenced().values()):
                raise SystemExit("FCO not referenced: run the morning routine (or fco_move home) first")
            if hasattr(psm, "output_on") and not all(psm.output_on().values()):
                raise SystemExit("PSM outputs off: run the morning routine (or psm_move move A B) first")
            from lor_mait.dummy_wfs.alvium import ref_wfs_camera
            cam = ref_wfs_camera(cfg, pixel_format=None, exposure_us=None); cam.open()
            app = BS.apply_camera_setup(cam, setup["devices"]["ref_wfs_cam"]); rb = app["read_back"]
            fs = BS.full_scale(rb["pixel_format"])
            for w in app["warnings"]:
                p("camera warning:", w)
        res["camera"] = rb; res["setup_camera"] = sf.name
        res["start"] = {"fco": fco.position(), "psm": psm.position()}
        p("start FCO", res["start"]["fco"], "PSM", res["start"]["psm"], "| camera", rb)
        state = lambda: {"FCO_1": fco.position()["1"], **{f"PSM_{k}": v for k, v in psm.position().items()},  # noqa: E731
                         "BENCH": "Dummy LOR", "SOURCE": setup.get("source", ""),
                         "DATE-OBS": dt.datetime.now().isoformat(timespec="seconds")}
        save_fits(out / "frame_start.fits", cam.grab(), state())
        if a.what in ("focus", "both"):
            res["focus"] = loops.focus(fco, cam.grab, fs, cal["fco"]["data"], target_z4_nm=a.z4, tol_nm=a.tol_nm,
                                       nframes=a.nframes, log=p)
            p("focus loop:", res["focus"]["status"], "| FCO", res["focus"]["final_fco"], "| Z4",
              round(res["focus"]["final_z4_nm"]), "nm")
        if a.what in ("pupil", "both"):
            res["pupil"] = loops.centre_pupil(psm, cam.grab, fs, cal["psm"]["data"], tol=a.tol, nframes=a.nframes, log=p)
            p("pupil loop:", res["pupil"]["status"], "| PSM", res["pupil"]["final_psm"], "| error",
              res["pupil"]["final_error"], "lenslet")
        save_fits(out / "frame_end.fits", cam.grab(), state())
        res["end"] = {"fco": fco.position(), "psm": psm.position()}
        if a.save_setup and not a.simulate:
            now = dt.datetime.now()
            name = f"{now:%Y%m%d_%H%M}_{a.save_setup}"
            new = {"name": name, "created": f"{now:%Y-%m-%dT%H:%M}", "replaces": None,
                   "note": (f"Written by align_loops ({out.name}): {a.what}; focus "
                            f"{res.get('focus', {}).get('status', '-')}, pupil {res.get('pupil', {}).get('status', '-')}. "
                            f"Camera as {sf.name}. {a.note}"),
                   "source": setup.get("source", ""),
                   "devices": {"fco": {"position": {k: round(v, 4) for k, v in res["end"]["fco"].items()}},
                               "psm": {"position": {k: round(v, 4) for k, v in res["end"]["psm"].items()}},
                               "ref_wfs_cam": setup["devices"]["ref_wfs_cam"],
                               "lo_wfs_cam": setup["devices"].get("lo_wfs_cam", {"skip": True})}}
            f = BS.SETUPS_DIR / f"{name}.yaml"
            f.write_text("# Dummy LOR board setup written by dummy_wfs/scripts/align_loops.py. Never edited; not the "
                         "default until lab_config.yaml says so.\n" + yaml.safe_dump(new, sort_keys=False), encoding="utf-8")
            res["saved_setup"] = str(f.relative_to(ROOT)); p("setup written:", res["saved_setup"])
    finally:
        if cam is not None:
            cam.close()
        psm.close(); fco.close()
        (out / "result.json").write_text(json.dumps(res, indent=1, default=str), encoding="utf-8")
        p("done ->", out)
    ok = all(res.get(k, {}).get("status", "OK") in ("OK", "LIMIT") for k in ("focus", "pupil"))
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
