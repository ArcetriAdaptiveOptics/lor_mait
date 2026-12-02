# -*- coding: utf-8 -*-
"""Lamp flux probe on the SHS (18 Nov 2026, log 20261118 §2): raw frames at several exposures with the shutter open and
closed; prints the 99.9th percentile and the max of (open - closed) in grey levels (full scale 4095).
usage: python lamp_probe.py EXP_US [EXP_US ...]  -> lamp_probe.out next to this script, raw .big files in a run folder."""
import datetime as dt
import sys
import time
from pathlib import Path

import numpy as np
import yaml

ROOT = Path(__file__).resolve().parents[3]; sys.path.insert(0, str(ROOT))
from relay_align.lab import shs_golden as G  # noqa: E402
from relay_align.lab.ksc101 import KSC101  # noqa: E402
from relay_align.lab.shs_robust import DialogWatch, ShsLink, read_frame  # noqa: E402

OUT = Path(__file__).resolve().parent
cfg = yaml.safe_load((ROOT / "lab/lab_config.yaml").read_text())
stamp = dt.datetime.now().strftime("%Y%m%d_%H%M%S"); run = (ROOT / "data" / stamp[:8] / f"{stamp}_lamp_probe").resolve(); run.mkdir()
g = G.load(source="SLS201"); s = ShsLink(timeout_s=60); s.connect(); L = []
try:
    with DialogWatch():
        for e in map(float, sys.argv[1:]):
            G.apply(s, g, e); res = {}
            for st in ("open", "closed"):
                sh = KSC101(cfg["devices"]["shutter"]["serial"]); sh.open()
                sh.shutter_open() if st == "open" else sh.shutter_close(); sh.close()
                time.sleep(0.5); s.grab(); s.grab(); f = run / f"{st}_{int(e)}us.big"; s.grab_save(f); res[st] = read_frame(f)
            sh = KSC101(cfg["devices"]["shutter"]["serial"]); sh.open(); sh.shutter_open(); sh.close()
            d = res["open"] - res["closed"]
            line = (f"{dt.datetime.now():%H:%M:%S} exposure {e / 1000:.0f} ms: closed median {np.median(res['closed']):.0f}, "
                    f"open p99.9 {np.percentile(res['open'], 99.9):.0f}, open-closed p99.9 {np.percentile(d, 99.9):.0f} max {d.max():.0f} grey")
            print(line, flush=True); L.append(line)
finally:
    s.close(); sh = KSC101(cfg["devices"]["shutter"]["serial"]); sh.open(); sh.shutter_open(); print("shutter open:", sh.is_open()); sh.close()
(OUT / "lamp_probe.out").open("a", encoding="utf-8").write("\n".join(L) + f"\n(run {run.name})\n")
