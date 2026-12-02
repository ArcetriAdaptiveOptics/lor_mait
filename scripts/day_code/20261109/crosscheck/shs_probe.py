"""Step-by-step SHS link probe after the tune timeout of 9 Nov 13:58 (log 20261109 §2).
Each SHSWorks call is timed and logged line by line; link timeout 20 s. No setting is changed.
usage: python shs_probe.py -> shs_probe_<HHMMSS>.out
"""
import datetime as dt
import sys
import time
from pathlib import Path

OUT = Path(__file__).resolve().parent; ROOT = OUT.parents[2]; sys.path.insert(0, str(ROOT))
from relay_align.lab.shs_robust import DialogWatch, ShsLink  # noqa: E402

LOG = OUT / f"shs_probe_{dt.datetime.now():%H%M%S}.out"


def p(*a):
    s = f"{dt.datetime.now():%H:%M:%S}  " + " ".join(str(x) for x in a)
    print(s, flush=True)
    with open(LOG, "a") as fh:
        fh.write(s + "\n")


def step(name, fn):
    t = time.time()
    try:
        r = fn()
        p(f"{name}: ok in {time.time() - t:.1f} s ->", str(r)[:300])
        return r
    except Exception as e:  # noqa: BLE001
        p(f"{name}: FAILED after {time.time() - t:.1f} s: {type(e).__name__} {e}")
        return None


s = ShsLink(timeout_s=20)
step("connect", s.connect)
with DialogWatch():
    step("version", s.version)
    step("state", s.state)
    step("cam", s.cam)
    step("temperature", s.temperature)
    step("grab", s.grab)
    step("evaluate", s.evaluate)
s.close()
p("done")
