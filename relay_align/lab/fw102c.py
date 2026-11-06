"""Thorlabs FW102C 6-position filter wheel (neutral densities for the source flux), USB serial through the EX6002.

Since 4 Nov 2026 on port 2 of the Exsys EX6002 USB server (192.168.34.115), connected by the vendor "USB Server" utility.
Windows sees an FTDI USB-serial port (VID 0403 PID 6001); the wheel is found by the FTDI serial number
(lab_config.yaml devices.filter_wheel.ftdi_serial), not by the COM number, which can change.
Positions: 1 empty, 2-6 neutral densities (OD measured at 632.8 nm in devices.filter_wheel.od, log 20261104).

Protocol (FW102C manual): 115200 8N1, commands end with CR; the wheel echoes the command, answers, and prompts "> ".
    *idn?   pos?   pos=N   pcount?   speed?   (speed 1 = high)

Command line (from relay_align/):
    python -m relay_align.lab.fw102c info | pos | set N
"""
from __future__ import annotations

import argparse
import time
from pathlib import Path

import yaml

CONFIG = Path(__file__).resolve().parents[2] / "lab" / "lab_config.yaml"


def wheel_cfg() -> dict:
    return yaml.safe_load(CONFIG.read_text())["devices"]["filter_wheel"]


def find_port(ftdi_serial: str) -> str:
    import serial.tools.list_ports as lp
    for p in lp.comports():
        if p.serial_number and p.serial_number.startswith(ftdi_serial):
            return p.device
    raise RuntimeError(f"FW102C (FTDI serial {ftdi_serial}) not seen by this PC: connect it in the 'USB Server' utility "
                       f"(EX6002, port 2) and check it is powered")


class FW102C:
    def __init__(self, ftdi_serial: str, npos: int = 6, transport=None):
        self.ftdi_serial, self.npos, self.s = str(ftdi_serial), int(npos), transport

    def open(self) -> str:
        if self.s is None:
            import serial
            self.s = serial.Serial(find_port(self.ftdi_serial), 115200, timeout=1)
        idn = self.query("*idn?")
        if "FW102C" not in idn and "FW212C" not in idn:
            raise RuntimeError(f"unexpected device answer {idn!r}")
        n = int(self.query("pcount?"))
        if n != self.npos:
            raise RuntimeError(f"wheel reports {n} positions, config says {self.npos}")
        return idn

    def query(self, cmd: str, timeout_s: float = 2.0) -> str:
        """Send cmd, return the answer without the echo and the '>' prompt; raise on a command error."""
        self.s.reset_input_buffer()
        self.s.write((cmd + "\r").encode())
        buf, t0 = b"", time.time()
        while not buf.endswith(b"> "):
            buf += self.s.read(self.s.in_waiting or 1)
            if time.time() - t0 > timeout_s:
                raise TimeoutError(f"no prompt after {cmd!r} (got {buf!r})")
        text = buf.decode(errors="replace").replace("\r", "\n")
        lines = [ln for ln in text.split("\n") if ln.strip() and ln.strip() not in (cmd, ">")]
        ans = "\n".join(ln.strip().rstrip(">").strip() for ln in lines).strip()
        if "error" in ans.lower():
            raise RuntimeError(f"FW102C: {cmd!r} -> {ans!r}")
        return ans

    def position(self) -> int:
        return int(self.query("pos?"))

    def move(self, pos: int, timeout_s: float = 10.0) -> int:
        if not 1 <= int(pos) <= self.npos:
            raise ValueError(f"position {pos} outside 1-{self.npos}")
        self.query(f"pos={int(pos)}", timeout_s=timeout_s)
        t0 = time.time()
        while True:                                  # pos? answers the target once the wheel has stopped
            try:
                if self.position() == int(pos):
                    return int(pos)
            except (TimeoutError, ValueError):
                pass
            if time.time() - t0 > timeout_s:
                raise TimeoutError(f"wheel did not reach position {pos}")
            time.sleep(0.1)

    def close(self) -> None:
        if self.s is not None:
            self.s.close(); self.s = None


def main() -> None:
    c = wheel_cfg()
    p = argparse.ArgumentParser(description="FW102C filter wheel")
    p.add_argument("cmd", choices=["info", "pos", "set"])
    p.add_argument("value", nargs="?", type=int)
    a = p.parse_args()
    w = FW102C(c["ftdi_serial"], c.get("positions", 6))
    print(w.open())
    try:
        if a.cmd == "set":
            if a.value is None:
                p.error("set needs a position 1-6")
            w.move(a.value)
        pos = w.position()
        od = (c.get("od") or {}).get(pos)
        print(f"position {pos}" + (f"  OD {od}" if od is not None else ""))
    finally:
        w.close()


if __name__ == "__main__":
    main()
