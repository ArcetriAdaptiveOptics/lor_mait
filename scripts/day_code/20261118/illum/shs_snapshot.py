# -*- coding: utf-8 -*-
"""SHS snapshot for the illumination test (18 Nov 2026, log 20261118 §2; copy of data/20261117/shs_moved/shs_snapshot.py
with the source as an argument and a starting exposure). DM on the Fizeau flat held by the morning routine
(--keep-hold) or by dm_hold; wheel 1.
Frozen configuration checked (applied if it differs), dark, exposure tune (8 steps), dark at the tuned exposure, then
N evaluations: SHSWorks Zernikes (Noll RMS nm), spot count, max grey; raw frames 0 and N-1 and the dark saved (.big).
usage: python shs_snapshot.py SOURCE START_EXPOSURE_US [N=16] [TAG] [notune]
(notune, 18 Nov: keep START; the tune reads the dark-subtracted max grey, which stays low on saturated spots when the dark is large)  -> data/20261117/<stamp>_shs_snapshot/ (snapshot.json, run.log, *.big)
"""
import datetime as dt
import json
import sys
from pathlib import Path

import numpy as np
import yaml

ROOT = Path(__file__).resolve().parents[3]; sys.path.insert(0, str(ROOT))
from relay_align.lab import shs_golden as G  # noqa: E402
from relay_align.lab.shs_robust import PF, DialogWatch, ShsLink, noll_nm  # noqa: E402

SRC, START = sys.argv[1], float(sys.argv[2])
N = int(sys.argv[3]) if len(sys.argv) > 3 else 16
TAG = sys.argv[4] if len(sys.argv) > 4 else SRC
cfg = yaml.safe_load((ROOT / "lab/lab_config.yaml").read_text())
stamp = dt.datetime.now().strftime("%Y%m%d_%H%M%S"); out = (ROOT / "data" / stamp[:8] / f"{stamp}_shs_snapshot_{TAG}").resolve(); out.mkdir()


def p(*a):
    s = f"{dt.datetime.now():%H:%M:%S}  " + " ".join(str(x) for x in a); print(s, flush=True)
    with open(out / "run.log", "a", encoding="utf-8") as fh:
        fh.write(s + "\n")


g = G.load(source=SRC); s = ShsLink(timeout_s=30); s.connect(); s.use_items(list(PF)); sh = cfg["devices"]["shutter"]["serial"]
rows = []
try:
    with DialogWatch() as dw:
        bad = [b for b in G.check(s, g) if not b.startswith("camera SHU")]
        if bad:
            p("golden differs:", bad)
        p("source", SRC, "start exposure", START, "us; left:", G.apply(s, g, START))
        G.take_dark(s, sh); s.grab()
        e = START if "notune" in sys.argv else float(G.tune(s, g, iters=8)); p("exposure:", round(e), "us", "(fixed)" if "notune" in sys.argv else "(tuned)")
        G.take_dark(s, sh); s.grab(); s.save_field(out / "dark.big", 34)
        for i in range(N):
            if i in (0, N - 1):
                s.grab_save(out / f"frame_{i:03d}.big")
            else:
                s.grab()
            ev = s.evaluate(); z = noll_nm(ev["zern_um"]) if ev["code"] == 1 else {}
            rows.append({"i": i, "code": ev["code"], "items": ev["items"], "noll_nm": z, "why": G.gate(ev, g)})
            p(f"{i:2d} code {ev['code']} spots {ev['items'].get('n_spots')} maxgrey {ev['items'].get('max_gray', 0) / g['full_scale']:.2f}  "
              + " ".join(f"{k} {v:7.1f}" for k, v in z.items() if k in ("Z4", "Z5", "Z6", "Z7", "Z8", "Z11")))
        p("dialogs closed:", dw.closed)
finally:
    s.close()
ok = [r for r in rows if r["code"] == 1]
summ = {k: [float(np.mean([r["noll_nm"][k] for r in ok])), float(np.std([r["noll_nm"][k] for r in ok], ddof=1) / np.sqrt(len(ok)))]
        for k in ("Z4", "Z5", "Z6", "Z7", "Z8", "Z11")} if len(ok) > 1 else {}
p("MEAN of", len(ok), "frames (nm, ± SE):", {k: f"{v[0]:+.1f} ± {v[1]:.1f}" for k, v in summ.items()},
  "spots", sorted({r["items"].get("n_spots") for r in ok}))
json.dump({"exposure_us": e, "rows": rows, "mean_se": summ}, open(out / "snapshot.json", "w"), indent=1, default=str)
p("done ->", out)
