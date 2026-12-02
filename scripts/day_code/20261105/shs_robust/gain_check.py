"""Step 2b: does the SHSWorks camera token GAI reach the Baumer camera? (5 Nov 2026)
For each case: set the gain (via SHSWorks token GAI = MID 10, or via GenICam 'Gain' = MID 47), read back GAI (MID 09)
and GenICam Gain (MID 46), then grab a dark (shutter closed) and a light frame at fixed SHU and report dark noise,
hot pixels and the light peak. Camera restored at the end. Output gain_check_<HHMMSS>.out/.json
"""
import datetime as dt
import json
import sys
import time
from pathlib import Path

import numpy as np
import yaml

OUT = Path(__file__).resolve().parent; ROOT = OUT.parents[2]; sys.path.insert(0, str(ROOT))
from relay_align.lab.ksc101 import KSC101
from relay_align.lab.shs_robust import DialogWatch, ShsLink, read_frame

cfg = yaml.safe_load((ROOT / "lab" / "lab_config.yaml").read_text())
stamp = dt.datetime.now().strftime("%H%M%S"); log = []; res = []
def p(*a):
    s = " ".join(str(x) for x in a); print(s, flush=True); log.append(s)
s = ShsLink(timeout_s=120); s.connect(); dw = DialogWatch().__enter__()
sh = KSC101(cfg["devices"]["shutter"]["serial"]); sh.open()
cam0 = s.cam(); g0 = s.raw(46, "SHS:Gain").split("|")[4]
p("start", cam0, "| GenICam", g0)
tmp = OUT / "frames" / "_gc.big"
def genicam_gain():
    return s.raw(46, "SHS:Gain").split("|")[4].strip()
def measure(label):
    sh.shutter_close(); time.sleep(0.5); s.grab()
    d1 = read_frame(s.grab_save(tmp)); d2 = read_frame(s.grab_save(tmp))
    sh.shutter_open(); time.sleep(0.5); s.grab()
    l = read_frame(s.grab_save(tmp))
    box = (slice(1061, 1961), slice(1409, 2309))
    r = {"label": label, "GAI": s.cam()["GAI"], "SHU": s.cam()["SHU"], "genicam": genicam_gain(),
         "dark_mean": float(d1.mean()), "dark_tstd": float((d1 - d2).std() / 2 ** 0.5),
         "hot": int((d1 > np.median(d1) + 200).sum()), "light_p9997": float(np.percentile(l[box], 99.97)),
         "light_max": float(l[box].max())}
    p(r); res.append(r)
try:
    s.set_cam("SHU", 300)
    measure("start (GAI 100 token), SHU 300")
    for g in (10, 1):
        s.set_cam("GAI", g); time.sleep(0.5)
        measure(f"token GAI={g}")
    for g in (10, 1):
        s.raw(47, f"SHS:Gain={g}"); time.sleep(0.5)
        measure(f"GenICam Gain={g}")
finally:
    s.raw(47, f"SHS:Gain={g0.split('=')[1]}")
    s.set_cam("GAI", cam0["GAI"]); s.set_cam("SHU", cam0["SHU"])
    if not sh.is_open():
        sh.shutter_open()
    sh.close(); p("restored", s.cam(), "| GenICam", genicam_gain(), "| dialogs", dw.closed)
    dw.__exit__(); s.close(); tmp.unlink(missing_ok=True)
    (OUT / f"gain_check_{stamp}.out").write_text("\n".join(log) + "\n")
    (OUT / f"gain_check_{stamp}.json").write_text(json.dumps(res, indent=1))
