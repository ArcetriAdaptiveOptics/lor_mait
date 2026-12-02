"""SHS start after the SHSWorks restart (9 Nov 2026, log 20261109 §2): the frozen configuration subtracts a dark
(field 34) that a freshly started SHSWorks does not have, so evaluation stops on an error dialog.
Order: dark at the current exposure -> exposure tune (shs_golden.tune) -> dark at the tuned exposure -> 4 evaluations
(gates of golden.yaml, source diode). Link timeout 30 s per call; log written line by line.
usage: python shs_dark_tune.py [SOURCE=diode] -> shs_dark_tune_<HHMMSS>.out
"""
import datetime as dt
import sys
from pathlib import Path

import yaml

OUT = Path(__file__).resolve().parent; ROOT = OUT.parents[2]; sys.path.insert(0, str(ROOT))
from relay_align.lab import shs_golden as sg  # noqa: E402
from relay_align.lab.shs_robust import DialogWatch, ShsLink, noll_nm  # noqa: E402

LOG = OUT / f"shs_dark_tune_{dt.datetime.now():%H%M%S}.out"


def p(*a):
    s = f"{dt.datetime.now():%H:%M:%S}  " + " ".join(str(x) for x in a)
    print(s, flush=True)
    with open(LOG, "a") as fh:
        fh.write(s + "\n")


cfg = yaml.safe_load((ROOT / "lab" / "lab_config.yaml").read_text())
ser = cfg["devices"]["shutter"]["serial"]
SRC = sys.argv[1] if len(sys.argv) > 1 else "diode"
g = sg.load(source=SRC); p("source", SRC)
s = ShsLink(timeout_s=30); s.connect()
with DialogWatch() as dw:
    p("state", s.state(), "exposure", s.cam()["SHU"], "us")
    sg.take_dark(s, ser); p("dark 1 taken at", s.cam()["SHU"], "us")
    shu = sg.tune(s, g); p(f"tuned exposure {shu:.0f} us (6 Nov: diode 113900 us, SLS201 144000-156000 us at wheel 1)")
    sg.take_dark(s, ser); p("dark 2 taken at", s.cam()["SHU"], "us")
    for i in range(4):
        s.grab(); ev = s.evaluate()
        it = ev.get("items", {})
        z = noll_nm(ev["zern_um"]) if ev.get("zern_um") else {}
        p(f"eval {i}: code {ev['code']} spots {it.get('n_spots')} max grey {it.get('max_gray', 0) / g['full_scale']:.3f} FS",
          "gates:", sg.gate(ev, g) or "ok", "Z4-Z8 nm:", {k: round(v) for k, v in z.items() if k in ("Z4", "Z5", "Z6", "Z7", "Z8")})
    p("dialogs closed by the watcher:", getattr(dw, "closed", []))
s.close()
p("done")
