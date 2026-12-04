# -*- coding: utf-8 -*-
"""Compare BAX699 Reset / zero / flatPosition.fits and verify the DM responds.

usage: python scripts/dm_flat_check.py [--flat bench/flatPosition.fits] [--hold-flat]

Without --hold-flat the session is released at the end (AlpaoDM.close -> Reset).
With --hold-flat the flat is applied and the process keeps the SDK open until Ctrl+C.
"""
from __future__ import annotations

import argparse
import datetime as dt
import sys
import time
from pathlib import Path

import numpy as np
import yaml

ROOT = Path(__file__).resolve().parents[2]  # repo root (script moved to las/scripts/ on 4 Dec 2026)
sys.path.insert(0, str(ROOT / "scripts"))
from dm_hold import load_cmd

from relay_align.lab.devices import AlpaoDM


def cmd_stats(cmd: np.ndarray, label: str) -> str:
    return (f"{label}: min={cmd.min():+.4f} max={cmd.max():+.4f} "
            f"PtV={np.ptp(cmd):.4f} rms={np.sqrt((cmd ** 2).mean()):.4f} "
            f"mean={cmd.mean():+.4f}")


def try_readback(dm: AlpaoDM) -> None:
    """Scalar SDK probes only (vector Get can crash some ASDK builds)."""
    for name in ("NbOfActuator", "ItfState", "SyncMode"):
        try:
            print(f"  Get('{name}') = {dm.get(name):g}")
        except Exception as e:
            print(f"  Get('{name}'): n/a ({e})")


def main():
    ap = argparse.ArgumentParser(description=__doc__,
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--config", default=str(ROOT / "las" / "config" / "lab_config.yaml"))
    ap.add_argument("--flat", default=str(ROOT / "las" / "calibration" / "flatPosition.fits"))
    ap.add_argument("--hold-flat", action="store_true",
                    help="end on flat and keep SDK open (Ctrl+C to release)")
    ap.add_argument("--dwell", type=float, default=3.0, help="seconds between states")
    a = ap.parse_args()

    flat_path = Path(a.flat)
    flat, hdr = load_cmd(flat_path)
    zero = np.zeros_like(flat)
    diff = flat - zero

    cfg = yaml.safe_load(open(a.config, encoding="utf-8"))
    dcfg = cfg["devices"]["dm"]
    t = dt.datetime.now(); out = ROOT / cfg["session"]["log_dir"] / f"{t:%Y%m%d}" / f"{t:%Y%m%d_%H%M%S}_dm_flat_check"
    out.mkdir(parents=True)
    log = open(out / "run.log", "w", encoding="utf-8")

    def say(msg: str) -> None:
        line = f"{dt.datetime.now():%H:%M:%S}  {msg}"
        print(line, flush=True)
        log.write(line + "\n")
        log.flush()

    say(f"flat file: {flat_path.resolve()}")
    if hdr:
        say("FITS header: " + ", ".join(f"{k}={v}" for k, v in hdr.items()
                                        if k not in ("SIMPLE", "BITPIX", "NAXIS", "NAXIS1")))
    say(cmd_stats(flat, "flat command"))
    say(cmd_stats(zero, "zero command"))
    say(cmd_stats(diff, "flat - zero"))
    say(f"actuators |flat| > 0.01: {(np.abs(flat) > 0.01).sum()}/97, "
        f"> 0.05: {(np.abs(flat) > 0.05).sum()}/97")
    say(f"max_cmd clip in lab_config: ±{dcfg['max_cmd']}")

    dm = AlpaoDM(dcfg)
    say("open: " + dm.open())

    steps = [
        ("1_reset", "ALPAO Reset() — SDK 'zero' / factory rest command", lambda: dm.reset()),
        ("2_zero_send", "Send(97 zeros) — explicit zero command", lambda: dm.send(zero)),
        ("3_flat", "Send(flatPosition.fits)", lambda: dm.send(flat)),
        ("4_zero_send", "Send(zeros) again", lambda: dm.send(zero)),
        ("5_flat", "Send(flat) again", lambda: dm.send(flat)),
    ]

    try:
        for key, desc, fn in steps:
            say(f"--- {key}: {desc}")
            fn()
            sent = np.clip(flat if "flat" in key else zero, -dcfg["max_cmd"], dcfg["max_cmd"])
            if "flat" in key:
                say("  " + cmd_stats(sent, "sent (flat, after clip)"))
            elif "zero" in key:
                say("  sent zeros")
            else:
                say("  Reset() done (no user vector)")
            try_readback(dm)
            time.sleep(a.dwell)

        say("--- 6_poke_test: actuator 50 +0.25 on zeros (visible motion check)")
        dm.send(zero)
        poke = zero.copy()
        poke[49] = 0.25
        dm.send(poke)
        time.sleep(a.dwell)
        dm.send(zero)
        say("  poke done, back to zeros")
        time.sleep(1.0)

        say("--- 7_poke_on_flat: actuator 50 +0.25 added to flat command")
        dm.send(flat)
        time.sleep(1.0)
        on_flat = flat.copy()
        on_flat[49] = np.clip(flat[49] + 0.25, -dcfg["max_cmd"], dcfg["max_cmd"])
        dm.send(on_flat)
        time.sleep(a.dwell)
        dm.send(flat)
        say("  back to flat only")

        np.savetxt(out / "flatPosition.txt", flat, fmt="%.8f")
        np.savetxt(out / "zero.txt", zero, fmt="%.8f")
        np.savetxt(out / "flat_minus_zero.txt", diff, fmt="%.8f")

        if a.hold_flat:
            say("HOLD: flat applied, SDK session kept open. Ctrl+C to Reset+release.")
            dm.send(flat)
            while True:
                time.sleep(60)
        else:
            say("Applying flat then closing (close() will Reset to SDK zero — "
                "use --hold-flat or dm_hold.py to keep flat on the mirror).")
            dm.send(flat)
            time.sleep(2.0)
    except KeyboardInterrupt:
        say("Ctrl+C")
    finally:
        dm.close()
        say("DM closed (Reset on close)")
        say(f"log folder: {out}")
        log.close()


if __name__ == "__main__":
    main()
