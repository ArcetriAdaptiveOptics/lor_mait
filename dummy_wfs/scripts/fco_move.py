# -*- coding: utf-8 -*-
"""Dummy LOR, FCO (focus compensator, L-505 on the PI C-863): status, homing, absolute and relative moves, test sweep.

usage: python dummy_wfs/scripts/fco_move.py status
       python dummy_wfs/scripts/fco_move.py home
       python dummy_wfs/scripts/fco_move.py move 13.0          # absolute, mm
       python dummy_wfs/scripts/fco_move.py step -0.5          # relative, mm
       python dummy_wfs/scripts/fco_move.py sweep 12 14 5      # from, to, n points (and back to the start position)
       options: --note TEXT, --simulate (SimStage, no hardware)

Every move is checked against the travel the controller reports, waits for on-target and reads the position back.
The stage is never moved before it is referenced (`home` first). Run folder data/YYYYMMDD/YYYYMMDD_HHMMSS_fco_move/
(run.log line by line, result.json). Device: devices.fco of dummy_wfs/config/lab_config.yaml (backend pi_gcs).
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
from lor_mait.dummy_wfs.stages import make_stage  # noqa: E402
from lor_mait.paths import dummy_config, run_dir  # noqa: E402


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("cmd", choices=["status", "home", "move", "step", "sweep"])
    ap.add_argument("values", nargs="*", type=float)
    ap.add_argument("--note", default="")
    ap.add_argument("--simulate", action="store_true")
    ap.add_argument("--config", default=str(dummy_config()))
    a = ap.parse_args(argv)
    need = {"status": 0, "home": 0, "move": 1, "step": 1, "sweep": 3}[a.cmd]
    if len(a.values) != need:
        ap.error(f"{a.cmd} takes {need} number(s)")
    if (ROOT / ".claude" / "OFFLINE").exists() and not a.simulate:
        raise SystemExit("OFFLINE mode: no bench (use --simulate)")
    cfg = yaml.safe_load(Path(a.config).read_text(encoding="utf-8"))
    st = make_stage(cfg["devices"]["fco"], "FCO", a.simulate)
    if st is None:
        raise SystemExit("devices.fco has backend none")
    out = run_dir("fco_move_sim" if a.simulate else "fco_move", cfg)
    res: dict = {"cmd": a.cmd, "values": a.values, "note": a.note, "simulate": a.simulate, "moves": []}

    def p(*x):
        t = f"{dt.datetime.now():%H:%M:%S}  " + " ".join(str(v) for v in x)
        print(t, flush=True)
        with open(out / "run.log", "a", encoding="utf-8") as fh:
            fh.write(t + "\n")

    ax = None
    try:
        res["idn"] = st.open(); ax = st.axes[0]
        lim = st.limits()[ax]; res["limits"] = lim; res["units"] = st.units
        res["referenced"] = st.is_referenced()[ax]; res["position_start"] = st.position()[ax]
        p("FCO", res["idn"], "| axis", ax, "| travel", lim, st.units, "| referenced", res["referenced"],
          "| position", round(res["position_start"], 5), "|", a.note)
        if a.cmd == "home":
            t0 = time.time(); st.reference(); res["homing_s"] = round(time.time() - t0, 2)
            res["referenced"] = st.is_referenced()[ax]
            p("homed in", res["homing_s"], "s | referenced", res["referenced"], "| position", round(st.position()[ax], 5))
        elif a.cmd != "status":
            if not res["referenced"]:
                raise SystemExit("FCO not referenced: run `home` first")
            pos0 = st.position()[ax]
            if a.cmd == "move":
                targets = [a.values[0]]
            elif a.cmd == "step":
                targets = [pos0 + a.values[0]]
            else:
                targets = list(np.linspace(a.values[0], a.values[1], int(a.values[2]))) + [pos0]
            for tgt in targets:
                if not lim[0] <= tgt <= lim[1]:
                    raise SystemExit(f"target {tgt} outside the travel {lim}")
            for tgt in targets:
                t0 = time.time(); got = st.move({ax: float(tgt)})[ax]; dt_s = time.time() - t0
                res["moves"].append({"target": float(tgt), "read_back": got, "error": got - float(tgt), "time_s": round(dt_s, 3)})
                p(f"move to {tgt:.5f} -> read back {got:.5f} {st.units} (error {got - tgt:+.5f}, {dt_s:.2f} s)")
        res["position_end"] = st.position()[ax]
    finally:
        st.close()
        (out / "result.json").write_text(json.dumps(res, indent=1, default=str), encoding="utf-8")
        p("done ->", out)
    return 0


if __name__ == "__main__":
    sys.exit(main())
