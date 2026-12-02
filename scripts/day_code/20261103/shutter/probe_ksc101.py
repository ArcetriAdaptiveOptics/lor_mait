"""Probe the KSC101 (SH05R/M shutter) through the EX6002 USB server with raw APT messages (pylablib).

read : device info, operating mode (MOT_REQ_SOL_OPERATINGMODE 0x04C1 -> 0x04C2), state (MOT_REQ_SOL_STATE 0x04CC -> 0x04CD),
       channel enable (MOD_REQ_CHANENABLESTATE 0x0211 -> 0x0212)
cycle: manual mode, close -> open -> close with state read back after each (only with the argument 'cycle')
Output printed and appended to probe.out next to this script.
"""
import sys, time
from pathlib import Path
from pylablib.devices import Thorlabs

OUT = Path(__file__).resolve().parent
SN = "68800503"
log = []
def p(*a):
    s = " ".join(str(x) for x in a); print(s); log.append(s)

d = Thorlabs.BasicKinesisDevice(SN)
try:
    p(time.strftime("%Y-%m-%d %H:%M:%S"), "info:", d.get_device_info())
    def rd():
        m = d.query(0x04C1, 0x01); s = d.query(0x04CC, 0x01); e = d.query(0x0211, 0x01)
        return f"opmode p2={m.param2}  state p2={s.param2}  chanenable p2={e.param2}"
    p("read:", rd())
    if "cycle" in sys.argv:
        d.send_comm(0x04C0, 0x01, 0x01); time.sleep(0.2); p("set manual ->", rd())
        for st, name in ((0x02, "OFF/closed"), (0x01, "ON/open"), (0x02, "OFF/closed")):
            t0 = time.perf_counter(); d.send_comm(0x04CB, 0x01, st); time.sleep(0.3)
            p(f"set state {name} ->", rd())
            time.sleep(1.0)
finally:
    d.close()
with open(OUT / "probe.out", "a") as f:
    f.write("\n".join(log) + "\n")
