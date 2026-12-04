# -*- coding: utf-8 -*-
"""Functional check of the ALPAO DM: connect, read parameters, send and reset.

usage: python scripts/dm_check.py [--sim] [--poke 0.05] [--dwell 0.2]
                                  [--config lab/lab_config.yaml]

--sim uses the SDK simulated interface (config_sim next to config_hw), no hardware.
Pokes every actuator in turn (+poke, -poke) and times each Send.
"""

from __future__ import annotations

import argparse
import time
from pathlib import Path

import numpy as np
import yaml

from relay_align.lab.devices import AlpaoDM

ROOT = Path(__file__).resolve().parents[2]  # repo root (script moved to las/scripts/ on 4 Dec 2026)
def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--config", default=str(ROOT / "las" / "config" / "lab_config.yaml"))
    ap.add_argument("--sim", action="store_true", help="SDK simulated interface")
    ap.add_argument("--poke", type=float, default=0.05, help="normalised poke amplitude")
    ap.add_argument("--dwell", type=float, default=0.2, help="seconds on each poke")
    a = ap.parse_args()
    cfg = yaml.safe_load(open(a.config, encoding="utf-8"))["devices"]["dm"]
    if a.sim:
        cfg = {**cfg, "config_dir": str(Path(cfg["config_dir"]).parent / "config_sim")}

    dm = AlpaoDM(cfg)
    print(dm.open())
    try:
        for name in ("NbOfActuator", "NbOfMode", "UseException", "VersionInfo"):
            try:
                print(f"  {name:14s} {dm.get(name):g}")
            except Exception as e:
                print(f"  {name:14s} n/a ({e})")
        zero = np.zeros(dm.n_act)
        t = []
        for _ in range(20):
            t0 = time.perf_counter()
            dm.send(zero)
            t.append(time.perf_counter() - t0)
        print(f"Send zeros: {1e3 * np.median(t):.2f} ms median, {1e3 * max(t):.2f} ms max")
        for i in range(dm.n_act):
            for s in (1, -1):
                v = zero.copy()
                v[i] = s * a.poke
                dm.send(v)
                time.sleep(a.dwell)
            print(f"\r  poked actuator {i + 1}/{dm.n_act}", end="", flush=True)
        dm.send(zero)
        print("\nAll actuators poked; back to zero.")
    finally:
        dm.close()
        print("Reset and released.")


if __name__ == "__main__":
    main()
