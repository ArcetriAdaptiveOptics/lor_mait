"""Dummy LOR, FCO: PI C-863 Mercury (USB) with the L-505 stage, read-only check, 4 Dec 2026.
Only GCS queries (q...): identity, connected stage, travel limits, position, referenced, servo, on-target, reference
switch / limit switches present, reference mode. No motion, no servo change, no parameter written.
Writes c863_state_<HHMMSS>.json next to this script."""
import json, datetime as dt
from pathlib import Path
from pipython import GCSDevice
OUT = Path(__file__).resolve().parent
ST = dt.datetime.now().strftime("%H%M%S")
res = {"time": ST}
with GCSDevice() as dev:                       # no controller name: the DLL finds the type
    usb = dev.EnumerateUSB(); res["usb_devices"] = usb; print("USB:", usb)
    c863 = [u for u in usb if "C-863" in u]
    if len(c863) != 1:
        raise SystemExit(f"expected one C-863 on USB, found {usb}")
    sn = c863[0].split("SN")[-1].strip(" :")
    res["serial_number"] = sn
    dev.ConnectUSB(serialnum=sn)
    res["idn"] = dev.qIDN().strip(); print("IDN:", res["idn"])
    ax = list(dev.axes); res["axes"] = ax
    for name, q in (("stage", dev.qCST), ("min", dev.qTMN), ("max", dev.qTMX), ("position", dev.qPOS),
                    ("referenced", dev.qFRF), ("servo", dev.qSVO), ("on_target", dev.qONT),
                    ("has_reference_switch", dev.qTRS), ("has_limit_switches", dev.qLIM), ("reference_mode", dev.qRON)):
        try:
            res[name] = q(ax)
        except Exception as e:
            res[name] = f"ERROR {e!r}"
        print(f"{name:22s} {res[name]}")
    try:
        res["units"] = dev.qPUN(ax); print("units                 ", res["units"])
    except Exception as e:
        res["units"] = f"ERROR {e!r}"
    res["error_code"] = dev.qERR(); print("qERR                  ", res["error_code"])
(OUT / f"c863_state_{ST}.json").write_text(json.dumps(res, indent=1, default=str))
