"""Raw SHS frames with the HeNe for the pupil centre (26 Nov 2026 12:30, log 20261126 §4): exposure from 9 ms tuned to a
spot level of 0.78 (shs_golden.tune), shutter dark at that exposure (4 frames), then N raw frames (.big). The SHS
exposure stays at the tuned value (HeNe). usage: python grab_hene.py [N] -> frames in raw_<stamp>/ next to this script."""
import sys, time
from pathlib import Path
import numpy as np, yaml
OUT = Path(__file__).resolve().parent; ROOT = OUT.parents[2]; sys.path.insert(0, str(ROOT))
from relay_align.lab import shs_golden as G
from relay_align.lab.ksc101 import KSC101
from relay_align.lab.shs_robust import PF, DialogWatch, ShsLink, read_frame
N = int(sys.argv[1]) if len(sys.argv) > 1 else 8
cfg = yaml.safe_load((ROOT / "lab" / "lab_config.yaml").read_text()); g = G.load(source="HeNe")
d = OUT / f"raw_{time.strftime('%H%M%S')}"; d.mkdir()
s = ShsLink(timeout_s=60); s.connect(); s.use_items(list(PF))
with DialogWatch():
    s.set_cam("SHU", 9000); G.take_dark(s, cfg["devices"]["shutter"]["serial"])
    t = float(G.tune(s, g, iters=8)); print("tuned exposure", t, flush=True)
    sh = KSC101(cfg["devices"]["shutter"]["serial"]); sh.open()
    try:
        with sh.closed(0.5):
            s.grab(); ds = [read_frame(s.grab_save(d / f"dark_{k}.big")) for k in range(4)]
    finally:
        if not sh.is_open():
            sh.shutter_open()
        sh.close()
    s.grab()
    for k in range(N):
        f = read_frame(s.grab_save(d / f"frame_{k:02d}.big")); print(f"frame {k}: max {f.max():.0f}", flush=True)
print("saved in", d)
