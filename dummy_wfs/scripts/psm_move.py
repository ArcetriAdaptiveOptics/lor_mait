# -*- coding: utf-8 -*-
"""Dummy LOR, PSM (pupil steering mirror, S-330 through the AFG1062 and two E-504.00F amplifiers, open loop):
status, absolute and relative moves, test sweep of one axis, switch-off.

usage: python dummy_wfs/scripts/psm_move.py status
       python dummy_wfs/scripts/psm_move.py move 5 5             # A, B in V at the AFG (amplifier input, 0-10 V)
       python dummy_wfs/scripts/psm_move.py step 0.5 0           # relative, V
       python dummy_wfs/scripts/psm_move.py sweep A 4.5 5.5 5    # axis, from, to, n points (then back to the start)
       python dummy_wfs/scripts/psm_move.py off                  # ramp to 0 V, outputs off
       options: --frame (one REF WFS frame after each position: centroid of the light in the pupil, px),
                --note TEXT, --simulate (SimStage, no hardware, no camera)

Limits, ramping (at most max_step_V per step) and the high-Z check are in lor_mait.dummy_wfs.stages.AFGStage;
every value is read back. There is no position sensor: the position is the AFG voltage, not the mirror angle.
Run folder data/YYYYMMDD/YYYYMMDD_HHMMSS_psm_move/ (run.log, result.json). Device: devices.psm of
dummy_wfs/config/lab_config.yaml (backend afg).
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

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
from lor_mait.dummy_wfs import board_setup as BS  # noqa: E402
from lor_mait.dummy_wfs.stages import make_stage  # noqa: E402
from lor_mait.paths import dummy_config, run_dir  # noqa: E402


def light_centroid(img: np.ndarray, full_scale: float) -> dict:
    """Intensity-weighted centroid of the pixels above 2 % of full scale (the lenslet spots), in ROI pixels."""
    a = np.asarray(img, float)
    w = np.where(a > 0.02 * full_scale, a, 0.0)
    s = w.sum()
    if s <= 0:
        return {"x": None, "y": None, "flux": 0.0}
    yy, xx = np.indices(a.shape)
    return {"x": float((w * xx).sum() / s), "y": float((w * yy).sum() / s), "flux": float(s),
            "max_over_fs": float(a.max() / full_scale)}


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("cmd", choices=["status", "move", "step", "sweep", "off"])
    ap.add_argument("args", nargs="*")
    ap.add_argument("--frame", action="store_true")
    ap.add_argument("--note", default="")
    ap.add_argument("--simulate", action="store_true")
    ap.add_argument("--config", default=str(dummy_config()))
    a = ap.parse_args(argv)
    need = {"status": 0, "move": 2, "step": 2, "sweep": 4, "off": 0}[a.cmd]
    if len(a.args) != need:
        ap.error(f"{a.cmd} takes {need} argument(s)")
    if (ROOT / ".claude" / "OFFLINE").exists() and not a.simulate:
        raise SystemExit("OFFLINE mode: no bench (use --simulate)")
    cfg = yaml.safe_load(Path(a.config).read_text(encoding="utf-8"))
    st = make_stage(cfg["devices"]["psm"], "PSM", a.simulate)
    if st is None:
        raise SystemExit("devices.psm has backend none")
    out = run_dir("psm_move_sim" if a.simulate else "psm_move", cfg)
    res: dict = {"cmd": a.cmd, "args": a.args, "note": a.note, "simulate": a.simulate, "moves": []}

    def p(*x):
        t = f"{dt.datetime.now():%H:%M:%S}  " + " ".join(str(v) for v in x)
        print(t, flush=True)
        with open(out / "run.log", "a", encoding="utf-8") as fh:
            fh.write(t + "\n")

    cam = None
    fs = None
    try:
        res["idn"] = st.open()
        res["limits"] = st.limits(); res["units"] = st.units; res["position_start"] = st.position()
        on = st.output_on() if hasattr(st, "output_on") else None
        res["outputs_on_start"] = on
        p("PSM", res["idn"], "| limits", res["limits"], st.units, "| position", res["position_start"], "| outputs on", on,
          "|", a.note)
        if a.frame and not a.simulate:
            from lor_mait.dummy_wfs.alvium import ref_wfs_camera
            sf = BS.pick_setup("default", cfg); spec = BS.load_setup(sf)["devices"]["ref_wfs_cam"]
            cam = ref_wfs_camera(cfg, pixel_format=None, exposure_us=None); cam.open()
            rb = BS.apply_camera_setup(cam, spec)["read_back"]; fs = BS.full_scale(rb["pixel_format"])
            res["camera"] = {"setup": sf.name, "read_back": rb}
            p("REF WFS camera with setup", sf.name, "| read back", rb)

        def frame(tag):
            if cam is None:
                return None
            cam.grab(); c = light_centroid(cam.grab(), fs)
            p(f"   frame {tag}: light centroid x {c['x']:.2f} y {c['y']:.2f} px, flux {c['flux']:.4g}, max/FS {c.get('max_over_fs', 0):.3f}")
            return c

        if a.cmd == "off":
            res["position_end"] = st.switch_off() if hasattr(st, "switch_off") else st.position()
            p("outputs off, offsets", res["position_end"])
        elif a.cmd != "status":
            pos0 = st.position()
            if a.cmd == "move":
                targets = [{"A": float(a.args[0]), "B": float(a.args[1])}]
            elif a.cmd == "step":
                targets = [{"A": pos0["A"] + float(a.args[0]), "B": pos0["B"] + float(a.args[1])}]
            else:
                ax = a.args[0]
                if ax not in st.axes:
                    raise SystemExit(f"axis {ax} not in {st.axes}")
                targets = [{ax: float(v)} for v in np.linspace(float(a.args[1]), float(a.args[2]), int(a.args[3]))]
                targets.append({ax: pos0[ax]})
            lim = st.limits()
            for tg in targets:
                for ax, v in tg.items():
                    if not lim[ax][0] <= v <= lim[ax][1]:
                        raise SystemExit(f"axis {ax} target {v} outside {lim[ax]}")
            res["frame_start"] = frame("start")
            for tg in targets:
                t0 = time.time(); got = st.move(tg); dts = time.time() - t0
                m = {"target": tg, "read_back": got, "time_s": round(dts, 3)}
                p(f"move to {tg} -> read back {got} {st.units} ({dts:.2f} s)")
                m["frame"] = frame(str(tg))
                res["moves"].append(m)
            res["position_end"] = st.position()
    finally:
        if cam is not None:
            cam.close()
        st.close()
        (out / "result.json").write_text(json.dumps(res, indent=1, default=str), encoding="utf-8")
        p("done ->", out)
    return 0


if __name__ == "__main__":
    sys.exit(main())
