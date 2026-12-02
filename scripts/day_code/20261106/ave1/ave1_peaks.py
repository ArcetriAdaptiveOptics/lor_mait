"""A-30: can the SHSWorks average of 4 frames (AVE 4) hide saturated single frames? (6 Nov 2026, log 20261106)

The frozen configuration gates on the 'max grey of spots' of the AVERAGED frame (0.62-0.90 of full scale). A single
frame can be brighter than the average (source flicker, noise). At each exposure: K evaluations with AVE 4 and K
with AVE 1 (single frames), same DM state (held flat), same threshold; max grey of spots of each evaluation.
Result: the ratio of the single-frame maxima (median, 99th percentile, maximum) to the AVE 4 median, and the AVE 4
level at which single frames start to reach full scale -> is the 0.90 gate safe?
Exposures: the tuned one (spot level ~0.72-0.78) scaled to put the AVE 4 level at ~0.80, 0.88, 0.95.
The camera AVE and exposure are restored at the end (also on error).
usage: python ave1_peaks.py [K]
Output: ave1_peaks_<HHMMSS>.json / .out
"""
import datetime as dt
import json
import sys
from pathlib import Path

import numpy as np

OUT = Path(__file__).resolve().parent; ROOT = OUT.parents[2]; sys.path.insert(0, str(ROOT))
import yaml   # noqa: E402
from relay_align.lab import shs_golden as sg   # noqa: E402
from relay_align.lab.shs_robust import PF, DialogWatch, ShsLink   # noqa: E402

K = int(sys.argv[1]) if len(sys.argv) > 1 else 20
stamp = dt.datetime.now().strftime("%H%M%S"); log = []
def p(*a):
    s = " ".join(str(x) for x in a); print(s, flush=True); log.append(s)

cfg = yaml.safe_load((ROOT / "lab" / "lab_config.yaml").read_text())
g = sg.load(); FS = g["full_scale"]
s = ShsLink(timeout_s=120); s.connect(); s.use_items(list(PF))
res = {"K": K, "levels": []}
with DialogWatch() as dw:
    E0, A0 = float(s.cam()["SHU"]), int(s.cam()["AVE"])
    try:
        sg.take_dark(s, cfg["devices"]["shutter"]["serial"]); s.grab()
        mg0 = []
        for _ in range(4):
            s.grab(); ev = s.evaluate(); mg0.append(ev["items"].get("max_gray", np.nan) / FS)
        lvl0 = float(np.nanmedian(mg0)); p(f"start: exposure {E0:.0f} us, AVE {A0}, level {lvl0:.3f} FS")
        for target in (0.80, 0.88, 0.95):
            E = E0 * target / lvl0
            row = {"target": target, "exposure_us": E}
            for ave in (4, 1):
                s.set_cam("AVE", ave); s.set_cam("SHU", round(E))
                sg.take_dark(s, cfg["devices"]["shutter"]["serial"]); s.grab()
                v = []
                for _ in range(K):
                    s.grab(); ev = s.evaluate()
                    v.append(ev["items"].get("max_gray", np.nan) / FS if ev["code"] == 1 else np.nan)
                v = np.array(v); row[f"ave{ave}"] = v.tolist()
                p(f"  target {target:.2f} AVE {ave}: max grey median {np.nanmedian(v):.3f} p99 {np.nanpercentile(v, 99):.3f}"
                  f" max {np.nanmax(v):.3f} FS, >= 0.999 FS in {int((v >= 0.999).sum())}/{K}, failed {int(np.isnan(v).sum())}")
            a4, a1 = np.nanmedian(row["ave4"]), np.array(row["ave1"])
            row.update(ratio_median=float(np.nanmedian(a1) / a4), ratio_p99=float(np.nanpercentile(a1, 99) / a4),
                       ratio_max=float(np.nanmax(a1) / a4))
            p(f"  -> single / AVE4: median {row['ratio_median']:.3f}, p99 {row['ratio_p99']:.3f}, max {row['ratio_max']:.3f}")
            res["levels"].append(row)
    finally:
        s.set_cam("AVE", A0); s.set_cam("SHU", round(E0)); s.grab()
        sg.take_dark(s, cfg["devices"]["shutter"]["serial"]); s.grab()
        p(f"restored AVE {A0}, exposure {E0:.0f} us; dark retaken; dialogs closed {len(dw.closed)}")
s.close()
(OUT / f"ave1_peaks_{stamp}.json").write_text(json.dumps(res, indent=1))
(OUT / f"ave1_peaks_{stamp}.out").write_text("\n".join(log) + "\n")
