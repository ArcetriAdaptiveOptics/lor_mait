"""Thorlabs SH05R/M shutter on a KSC101 K-Cube solenoid controller, through pylablib (raw APT messages).

Used to take dark frames with the GC1350 and the Alvium: close, grab at the same exposure, reopen. The KSC101 sits
behind the Exsys EX6002 network USB server (192.168.34.115) together with the KDC101 of the MTS50 stage; the vendor
"USB Server" utility connects both automatically at Windows start-up, after which they are ordinary FTDI devices
(FTDI D2XX driver + pyft232, as for the stage). The Kinesis application must be closed while code drives them.

APT messages (checked on the bench 3 Nov 2026, log 20261103 §1, data/20261103/shutter/):
    MOT_SET_SOL_OPERATINGMODE 0x04C0 (chan 1, 1 = manual)   -> setting it switches the solenoid OFF
    MOT_SET_SOL_STATE         0x04CB (chan 1, 0x01 = ON = open, 0x02 = OFF = closed)
    MOT_REQ_SOL_STATE         0x04CC -> MOT_GET_SOL_STATE 0x04CD (param2: 1 = open, 0 = closed)
The SH05R is closed when not powered (KSC101 off or USB server disconnected).

Command line (from relay_align/):
    python -m relay_align.lab.ksc101 list       Kinesis devices seen by this PC (through the USB server)
    python -m relay_align.lab.ksc101 info       device, mode, state
    python -m relay_align.lab.ksc101 open | close | state
    python -m relay_align.lab.ksc101 gui        small Open / Close window (tools/shutter.bat)
Option --serial (default: lab_config.yaml devices.shutter.serial).
"""
from __future__ import annotations

import argparse
import contextlib
import time
from pathlib import Path

import yaml

CHAN = 0x01
SET_MODE, REQ_MODE = 0x04C0, 0x04C1
SET_STATE, REQ_STATE = 0x04CB, 0x04CC
MODE_MANUAL = 0x01
STATE_OPEN, STATE_CLOSED = 0x01, 0x02          # values sent; read back as 1 (open) / 0 (closed)

CONFIG = Path(__file__).resolve().parents[2] / "lab" / "lab_config.yaml"


def _cfg() -> dict:
    return yaml.safe_load(CONFIG.read_text())


def usb_server_ip() -> str:
    return str(_cfg()["devices"].get("usb_server", {}).get("ip", "?"))


def list_kinesis() -> list[tuple[str, str]]:
    from pylablib.devices import Thorlabs
    return [(str(s), str(d)) for s, d in Thorlabs.list_kinesis_devices()]


def require_kinesis(serial: str, what: str) -> None:
    """Raise a clear error if a Kinesis device is not enumerated (USB server not connected, cable, power)."""
    seen = list_kinesis()
    if str(serial) not in [s for s, _ in seen]:
        raise RuntimeError(
            f"{what} {serial} not seen by this PC (seen: {seen or 'none'}). Check that it is powered and connected in "
            f"the 'USB Server' utility (EX6002 {usb_server_ip()}, 'Connetti dispositivo automaticamente'), and that "
            f"the Kinesis application is closed.")


class KSC101:
    """SH05R/M shutter. Open per action and close the handle afterwards, so several programs can share it."""

    def __init__(self, serial: str, transport=None):
        self.serial = str(serial)
        self.d = transport                              # pylablib BasicKinesisDevice, or a fake in the tests

    def open(self, check: bool = True) -> str:
        if self.d is None:
            if check:
                require_kinesis(self.serial, "KSC101 shutter controller")
            from pylablib.devices import Thorlabs
            self.d = Thorlabs.BasicKinesisDevice(self.serial)
        info = self.d.get_device_info()
        if self.d.query(REQ_MODE, CHAN).param2 != MODE_MANUAL:
            self.d.send_comm(SET_MODE, CHAN, MODE_MANUAL)   # note: switches the solenoid OFF (closed)
        return f"{getattr(info, 'model_no', '?')} serial {self.serial}, fw {getattr(info, 'fw_ver', '?')}"

    def is_open(self) -> bool:
        return self.d.query(REQ_STATE, CHAN).param2 == 1

    def _set(self, state: int, settle_s: float) -> bool:
        self.d.send_comm(SET_STATE, CHAN, state)
        if settle_s > 0:
            time.sleep(settle_s)
        now = self.is_open()
        if now != (state == STATE_OPEN):
            raise RuntimeError(f"shutter did not follow: asked {'open' if state == STATE_OPEN else 'closed'}, "
                               f"reads {'open' if now else 'closed'}")
        return now

    def shutter_open(self, settle_s: float = 0.05) -> bool:
        return self._set(STATE_OPEN, settle_s)

    def shutter_close(self, settle_s: float = 0.05) -> bool:
        return self._set(STATE_CLOSED, settle_s)

    @contextlib.contextmanager
    def closed(self, settle_s: float = 0.5):
        """Close for a dark; restore the state found on entry, also on error."""
        was_open = self.is_open()
        self.shutter_close(settle_s)
        try:
            yield
        finally:
            if was_open:
                self.shutter_open(settle_s)

    def close(self) -> None:
        if self.d is not None:
            self.d.close(); self.d = None


def default_serial() -> str:
    return str(_cfg()["devices"]["shutter"]["serial"])


def gui(serial: str) -> None:
    import tkinter as tk
    from relay_align.lab.guiutil import place_top_left

    root = tk.Tk(); root.title(f"Shutter KSC101 {serial}")
    var = tk.StringVar(value="?")

    def act(fn):
        sh = KSC101(serial)
        try:
            sh.open(check=False)
            if fn is not None:
                fn(sh)
            var.set("OPEN" if sh.is_open() else "CLOSED")
        except Exception as e:                              # noqa: BLE001 - show any device error to the operator
            var.set(f"error: {e}")
        finally:
            sh.close()

    tk.Label(root, textvariable=var, font=("Segoe UI", 16, "bold"), width=24).pack(padx=10, pady=8)
    row = tk.Frame(root); row.pack(pady=6)
    tk.Button(row, text="Open", width=10, command=lambda: act(lambda s: s.shutter_open())).pack(side="left", padx=4)
    tk.Button(row, text="Close", width=10, command=lambda: act(lambda s: s.shutter_close())).pack(side="left", padx=4)
    tk.Button(row, text="Read", width=10, command=lambda: act(None)).pack(side="left", padx=4)
    try:
        require_kinesis(serial, "KSC101 shutter controller")
        act(None)
    except Exception as e:                                  # noqa: BLE001
        var.set("not connected"); print(e)
    place_top_left(root)
    root.mainloop()


def main() -> None:
    p = argparse.ArgumentParser(description="SH05R/M shutter on KSC101: open / close / state")
    p.add_argument("cmd", choices=["list", "info", "open", "close", "state", "gui"])
    p.add_argument("--serial", default=None)
    a = p.parse_args()
    if a.cmd == "list":
        for s, d in list_kinesis():
            print(s, d)
        return
    serial = a.serial or default_serial()
    if a.cmd == "gui":
        gui(serial); return
    sh = KSC101(serial)
    print(sh.open())
    try:
        if a.cmd == "open":
            sh.shutter_open()
        elif a.cmd == "close":
            sh.shutter_close()
        print("shutter", "OPEN" if sh.is_open() else "CLOSED")
    finally:
        sh.close()


if __name__ == "__main__":
    main()
