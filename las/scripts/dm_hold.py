# -*- coding: utf-8 -*-
"""Apply a command to the ALPAO DM and hold it until stopped.

usage: python scripts/dm_hold.py CMD_FILE [--config lab/lab_config.yaml] [--note text]

CMD_FILE: 97 normalised commands, .fits (primary HDU, e.g. opticalib flatPosition.fits)
or .txt (e.g. flat_cmd.txt of dm_flatten_shs.py).
The command stays on the DM while this program runs (AlpaoDM.close resets to zero).
Stop with Ctrl+C or by creating the file STOP in the log folder printed at start:
the DM is then reset to zero and released. Everything goes to logs/<date_time>_dm_hold/.
"""

from __future__ import annotations

import argparse
import datetime as dt
import shutil
import time
from pathlib import Path

import numpy as np
import yaml

from relay_align.lab.devices import AlpaoDM

ROOT = Path(__file__).resolve().parents[2]  # repo root (script moved to las/scripts/ on 4 Dec 2026)
BITPIX = {8: ">u1", 16: ">i2", 32: ">i4", 64: ">i8", -32: ">f4", -64: ">f8"}


def read_fits(path: Path) -> tuple[dict, np.ndarray]:
    """Primary HDU of a small FITS file (no astropy in the lab env)."""
    raw = path.read_bytes()
    cards, pos = [], 0
    while not any(c.rstrip() == "END" for c in cards):
        block = raw[pos:pos + 2880].decode("ascii")
        cards += [block[i:i + 80] for i in range(0, 2880, 80)]
        pos += 2880
    hdr = {c[:8].strip(): c[10:].split("/")[0].strip().strip("'").strip()
           for c in cards if c[8:10] == "= "}
    shape = [int(hdr[f"NAXIS{k}"]) for k in range(int(hdr["NAXIS"]), 0, -1)]
    dtype = np.dtype(BITPIX[int(hdr["BITPIX"])])
    data = np.frombuffer(raw[pos:pos + int(np.prod(shape)) * dtype.itemsize], dtype).reshape(shape)
    return hdr, data * float(hdr.get("BSCALE", 1)) + float(hdr.get("BZERO", 0))


def load_cmd(path: Path) -> tuple[np.ndarray, dict]:
    if path.suffix.lower() in (".fits", ".fit"):
        hdr, cmd = read_fits(path)
    else:
        hdr, cmd = {}, np.loadtxt(path)
    return np.asarray(cmd, float).ravel(), hdr


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("cmd_file")
    ap.add_argument("--config", default=str(ROOT / "las" / "config" / "lab_config.yaml"))
    ap.add_argument("--note", default="")
    a = ap.parse_args()
    cfg = yaml.safe_load(open(a.config, encoding="utf-8"))
    src = Path(a.cmd_file)
    cmd, hdr = load_cmd(src)

    t = dt.datetime.now(); out = ROOT / cfg["session"]["log_dir"] / f"{t:%Y%m%d}" / f"{t:%Y%m%d_%H%M%S}_dm_hold"
    out.mkdir(parents=True)
    shutil.copy2(src, out / src.name)
    log = open(out / "run.log", "a", encoding="utf-8")

    def say(msg: str) -> None:
        line = f"{dt.datetime.now():%H:%M:%S}  {msg}"
        print(line, flush=True)
        log.write(line + "\n")
        log.flush()

    say(f"dm_hold {src.resolve()}  {a.note}")
    if hdr:
        say("header: " + ", ".join(f"{k}={v}" for k, v in hdr.items()
                                   if k not in ("SIMPLE", "BITPIX", "NAXIS", "NAXIS1", "EXTEND")))
    max_cmd = cfg["devices"]["dm"]["max_cmd"]
    say(f"command: n {cmd.size}, min {cmd.min():+.4f}, max {cmd.max():+.4f}, PtV {np.ptp(cmd):.4f}, "
        f"rms {np.sqrt((cmd ** 2).mean()):.4f}, mean {cmd.mean():+.4f}, "
        f"|cmd| > max_cmd {max_cmd}: {(np.abs(cmd) > max_cmd).sum()} (would be clipped)")

    dm = AlpaoDM(cfg["devices"]["dm"])
    try:
        say("open: " + dm.open())
        dm.send(cmd)                                  # checks length, clips to +-max_cmd
        say(f"command applied and held. Stop: Ctrl+C or create {out / 'STOP'}")
        t0 = time.time()
        while not (out / "STOP").exists():
            time.sleep(1.0)
            if int(time.time() - t0) % 600 == 0:
                say(f"still holding ({(time.time() - t0) / 60:.0f} min)")
        say("STOP file found")
    except KeyboardInterrupt:
        say("Ctrl+C")
    finally:
        dm.close()
        say("DM reset to zero and released")
        log.close()


if __name__ == "__main__":
    main()
