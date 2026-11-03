"""Thorlabs MTS50/M-Z8 linear stage (50 mm travel) on a KDC101 K-Cube, USB, through pylablib.

Used to move the GC1350 along the beam for the F/# measurement (beam size vs position). Needs the FTDI D2XX driver
(installed with Thorlabs Kinesis) and pyft232 in relay_align_lab. Positions are handled in mm, pylablib works in metres
with the "MTS50-Z8" scale (34304 encoder counts per mm). Every move is checked against the travel limits and waited for.

Command line (from relay_align/):
    python -m relay_align.lab.mts50 info              device, status, position
    python -m relay_align.lab.mts50 home              home (moves to the limit switch and sets 0)
    python -m relay_align.lab.mts50 pos               position
    python -m relay_align.lab.mts50 move 25.0         absolute move [mm]
    python -m relay_align.lab.mts50 step -5           relative move [mm]
    python -m relay_align.lab.mts50 stop
Option --serial (default: lab_config.yaml devices.fn_stage.serial).
"""
from __future__ import annotations

import argparse
from pathlib import Path

import yaml

TRAVEL_MM = 50.0
MARGIN_MM = 0.05                     # stay off the limit switches


class MTS50:
    def __init__(self, serial: str, scale: str = "MTS50-Z8", travel_mm: float = TRAVEL_MM):
        self.serial, self.scale, self.travel = str(serial), scale, float(travel_mm)
        self.m = None

    def open(self) -> str:
        from pylablib.devices import Thorlabs
        from relay_align.lab.ksc101 import require_kinesis
        require_kinesis(self.serial, "KDC101 stage controller")   # behind the EX6002 USB server since 3 Nov 2026
        self.m = Thorlabs.KinesisMotor(self.serial, scale=self.scale)
        units = self.m.get_scale_units()
        if units != "m":
            raise RuntimeError(f"unexpected scale units {units!r} for {self.scale}")
        info = self.m.get_device_info()
        return f"{getattr(info, 'model_no', '?')} serial {getattr(info, 'serial_no', self.serial)}, stage {self.scale}"

    # ------------------------------------------------------------------ state
    def status(self) -> list[str]:
        return list(self.m.get_status())

    def is_homed(self) -> bool:
        return "homed" in self.status()

    def position_mm(self) -> float:
        return float(self.m.get_position()) * 1e3

    # ----------------------------------------------------------------- motion
    def home(self, timeout_s: float = 120.0) -> float:
        self.m.home(sync=True, force=True, timeout=timeout_s)
        return self.position_mm()

    def _check(self, target_mm: float) -> None:
        if not self.is_homed():
            raise RuntimeError("stage not homed: run 'home' first")
        if not MARGIN_MM <= target_mm <= self.travel - MARGIN_MM:
            raise ValueError(f"target {target_mm:.3f} mm outside {MARGIN_MM:.2f}-{self.travel - MARGIN_MM:.2f} mm")

    def move_to_mm(self, target_mm: float, timeout_s: float = 60.0) -> float:
        self._check(target_mm)
        self.m.move_to(target_mm * 1e-3)
        self.m.wait_move(timeout=timeout_s)
        return self.position_mm()

    def move_by_mm(self, delta_mm: float, timeout_s: float = 60.0) -> float:
        return self.move_to_mm(self.position_mm() + delta_mm, timeout_s)

    def stop(self) -> None:
        self.m.stop(immediate=False)

    def close(self) -> None:
        if self.m is not None:
            self.m.close(); self.m = None


def default_serial() -> str:
    cfg = yaml.safe_load((Path(__file__).resolve().parents[2] / "lab" / "lab_config.yaml").read_text())
    return str(cfg["devices"]["fn_stage"]["serial"])


def main() -> None:
    p = argparse.ArgumentParser(description="MTS50/M-Z8 on KDC101: home and move")
    p.add_argument("cmd", choices=["info", "home", "pos", "move", "step", "stop"])
    p.add_argument("value", nargs="?", type=float, help="mm for move (absolute) / step (relative)")
    p.add_argument("--serial", default=None)
    a = p.parse_args()
    st = MTS50(a.serial or default_serial())
    print(st.open())
    try:
        if a.cmd == "info":
            print("status:", ", ".join(st.status())); print(f"position {st.position_mm():.4f} mm, homed: {st.is_homed()}")
        elif a.cmd == "home":
            print("homing ..."); print(f"homed, position {st.home():.4f} mm")
        elif a.cmd == "pos":
            print(f"position {st.position_mm():.4f} mm")
        elif a.cmd in ("move", "step"):
            if a.value is None:
                p.error(f"{a.cmd} needs a value in mm")
            before = st.position_mm()
            after = st.move_to_mm(a.value) if a.cmd == "move" else st.move_by_mm(a.value)
            print(f"{before:.4f} -> {after:.4f} mm")
        elif a.cmd == "stop":
            st.stop(); print(f"stopped at {st.position_mm():.4f} mm")
    finally:
        st.close()


if __name__ == "__main__":
    main()
