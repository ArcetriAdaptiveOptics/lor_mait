"""Dummy LOR, AFG1062, 4 Dec 2026 15:37: was the -102 of the first PSM write a stale error? Outputs are OFF.
Reads the whole error queue, clears it (*CLS, no setting changed), then writes the offset value already set (5 V)
in two spellings and reads the error after each. Outputs stay OFF (checked at the end)."""
import pyvisa
inst = pyvisa.ResourceManager().open_resource("USB0::0x0699::0x0353::2328557::INSTR"); inst.timeout = 3000
q = lambda c: inst.query(c).strip()
assert q("OUTPut1:STATe?") == "0" and q("OUTPut2:STATe?") == "0", "an output is on: stop"
errs = []
for _ in range(10):
    e = q("SYSTem:ERRor?"); errs.append(e)
    if e.startswith("0"): break
print("queue before:", errs)
inst.write("*CLS"); print("after *CLS:", q("SYSTem:ERRor?"))
for cmd in ("SOURce1:VOLTage:LEVel:IMMediate:OFFSet 5.0000", "SOURce1:VOLTage:OFFSet 5"):
    inst.write(cmd); print(f"{cmd!r} -> {q('SYSTem:ERRor?')} | offset {q('SOURce1:VOLTage:LEVel:IMMediate:OFFSet?')}")
print("outputs:", q("OUTPut1:STATe?"), q("OUTPut2:STATe?")); inst.close()
