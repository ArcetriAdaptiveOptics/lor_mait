"""Dummy LOR, PSM signal generator Tektronix AFG1062 (USB): read-only check, 4 Dec 2026.
Only SCPI queries (ending in '?'): identity and the present state of both channels. Nothing is written to the
instrument. Writes afg_state_<HHMMSS>.json next to this script."""
import json, datetime as dt
from pathlib import Path
import pyvisa
OUT = Path(__file__).resolve().parent
rm = pyvisa.ResourceManager()
res = list(rm.list_resources())
print("VISA:", rm, "| resources:", res)
tek = [r for r in res if "0x0699" in r.upper().replace("0X", "0x") or "::1689::" in r or "2328557" in r]
out = {"time": dt.datetime.now().isoformat(timespec="seconds"), "resources": res, "afg": None}
if tek:
    inst = rm.open_resource(tek[0]); inst.timeout = 3000
    q = {"*IDN?": None}
    for ch in (1, 2):
        for c in (f"OUTPut{ch}:STATe?", f"OUTPut{ch}:IMPedance?", f"SOURce{ch}:FUNCtion:SHAPe?",
                  f"SOURce{ch}:VOLTage:LEVel:IMMediate:OFFSet?", f"SOURce{ch}:VOLTage:LEVel:IMMediate:AMPLitude?",
                  f"SOURce{ch}:VOLTage:UNIT?", f"SOURce{ch}:FREQuency:FIXed?"):
            q[c] = None
    for c in q:
        assert c.endswith("?")
        try:
            q[c] = inst.query(c).strip()
        except Exception as e:
            q[c] = f"ERROR {e!r}"
        print(f"{c:48s} {q[c]}")
    try:
        print("SYSTem:ERRor?", inst.query("SYSTem:ERRor?").strip())
    except Exception as e:
        print("SYSTem:ERRor?", repr(e))
    inst.close()
    out["afg"] = {"resource": tek[0], "queries": q}
(OUT / f"afg_state_{dt.datetime.now():%H%M%S}.json").write_text(json.dumps(out, indent=1))
