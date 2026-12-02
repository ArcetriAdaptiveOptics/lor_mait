"""Raw SHS frames with the SLS201 lamp (27 Nov 2026, log 20261127 §3): why shs_golden.tune found no valid evaluation at
230 and 460 ms and a saturated frame at 920 ms. For each exposure (set through shs_golden.apply): shutter-closed dark
(2 frames) and open frames (2), saved as .big; prints max, 99.9 / 50 percentile of (open - dark), the light centroid
and the saturated-pixel count. usage: python grab_lamp.py 230000 460000 ... -> raw_<stamp>/ next to this script."""
import sys, time
from pathlib import Path
import numpy as np, yaml
OUT = Path(__file__).resolve().parent; ROOT = OUT.parents[2]; sys.path.insert(0, str(ROOT))
from relay_align.lab import shs_golden as G
from relay_align.lab.ksc101 import KSC101
from relay_align.lab.shs_robust import PF, DialogWatch, ShsLink, read_frame
EXPS = [float(x) for x in sys.argv[1:]] or [230000.0]
cfg = yaml.safe_load((ROOT / "lab" / "lab_config.yaml").read_text()); g = G.load(source="SLS201")
d = OUT / f"raw_lamp_{time.strftime('%H%M%S')}"; d.mkdir()
s = ShsLink(timeout_s=120); s.connect(); s.use_items(list(PF))
sh = KSC101(cfg["devices"]["shutter"]["serial"]); sh.open()
try:
    with DialogWatch():
        for e in EXPS:
            print("apply", e, "differences:", G.apply(s, g, e), flush=True)
            with sh.closed(0.5):
                s.grab(); dk = np.mean([read_frame(s.grab_save(d / f"dark_{int(e)}_{k}.big")) for k in range(2)], axis=0)
            if not sh.is_open():
                sh.shutter_open()
            time.sleep(0.5); s.grab()
            for k in range(2):
                f = read_frame(s.grab_save(d / f"open_{int(e)}_{k}.big")); x = f - dk
                yy, xx = np.indices(x.shape); w = np.clip(x - np.percentile(x, 50), 0, None)
                c = (float((w * xx).sum() / w.sum()), float((w * yy).sum() / w.sum())) if w.sum() > 0 else (np.nan, np.nan)
                print(f"{e/1000:.0f} ms frame {k}: raw max {f.max():.0f}, dark mean {dk.mean():.1f}, (open-dark) p99.9 "
                      f"{np.percentile(x, 99.9):.0f} p50 {np.percentile(x, 50):.1f}, saturated px {(f >= 4095).sum()}, "
                      f"light centroid ({c[0]:.0f}, {c[1]:.0f})", flush=True)
finally:
    if not sh.is_open():
        sh.shutter_open()
    sh.close(); s.close()
print("saved in", d)
