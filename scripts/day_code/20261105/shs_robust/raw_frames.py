"""Step 1 (read-only on SHSWorks settings): raw SHS frames and darks at the current camera settings, 5 Nov 2026.

Grabs N light frames (field 33) and N dark frames (shutter KSC101 closed), saves them as .big in frames/, then
characterises: dark level and noise (temporal, spatial), hot pixels, peak / saturation of the spots, the background
between spots, spot FWHM, and the evaluation results of the current (Auto) setup on each light frame.
Nothing in SHSWorks is changed except the active pass-fail item list (needed to read the quality items).
Usage: python raw_frames.py [N] [tag]
"""
import datetime as dt
import json
import sys
import time
from pathlib import Path

import numpy as np
import yaml

OUT = Path(__file__).resolve().parent; ROOT = OUT.parents[2]; sys.path.insert(0, str(ROOT))
from relay_align.lab.fw102c import FW102C
from relay_align.lab.ksc101 import KSC101
from relay_align.lab.shs_robust import PF, ShsLink, noll_nm, read_frame

N = int(sys.argv[1]) if len(sys.argv) > 1 else 5
TAG = sys.argv[2] if len(sys.argv) > 2 else "start"
cfg = yaml.safe_load((ROOT / "lab" / "lab_config.yaml").read_text())
stamp = dt.datetime.now().strftime("%H%M%S")
FR = OUT / "frames" / f"{stamp}_{TAG}"; FR.mkdir(parents=True, exist_ok=True)
log = []
def p(*a):
    s = " ".join(str(x) for x in a); print(s, flush=True); log.append(s)

wc = cfg["devices"]["filter_wheel"]
wheel = FW102C(wc["ftdi_serial"]); wheel.open(); pos = wheel.position(); wheel.close()
sh = KSC101(cfg["devices"]["shutter"]["serial"]); sh.open(); sh_open0 = sh.is_open()
s = ShsLink(); s.connect()
p("state", s.state(), "| version", s.version(), "| wheel pos", pos, "OD", wc["od"].get(pos), "| shutter open", sh_open0)
cam = s.cam(); p("camera", cam)
s.use_items(list(PF))
res = {"time": dt.datetime.now().astimezone().isoformat(timespec="seconds"), "wheel": pos, "cam": cam,
       "light": [], "dark": []}
try:
    if not sh_open0:
        sh.shutter_open(); time.sleep(0.5)
    for i in range(N):
        f = s.grab_save(FR / f"light_{i:02d}.big")
        ev = s.evaluate()
        res["light"].append({"file": f.name, "eval": ev, "TEM": s.temperature()})
        z = noll_nm(ev["zern_um"]) if ev["zern_um"] else {}
        p(f"light {i}: code {ev['code']} maxgray {ev['items'].get('max_gray')} nspots {ev['items'].get('n_spots')} "
          f"zfit {ev['items'].get('zfit_diam_mm')} corrRMS {ev['items'].get('corr_rms')} "
          + " ".join(f"{k} {v:.1f}" for k, v in z.items()))
    sh.shutter_close(); time.sleep(0.5)
    s.grab(); time.sleep(0.2)                                # drop one
    for i in range(N):
        f = s.grab_save(FR / f"dark_{i:02d}.big")
        res["dark"].append({"file": f.name})
finally:
    if sh_open0:
        sh.shutter_open()
    sh.close()
p("shutter restored to", "OPEN" if sh_open0 else "CLOSED")
TEM = s.temperature(); s.close()

L = np.array([read_frame(FR / r["file"]) for r in res["light"]])
D = np.array([read_frame(FR / r["file"]) for r in res["dark"]])
p("frame shape", L.shape[1:], "dtype range light", np.nanmin(L), np.nanmax(L))
dm = D.mean(0); dt_std = D.std(0, ddof=1).mean() if N > 1 else float("nan")
hot = dm > np.median(dm) + 10 * max(dm.std(), 1)
p(f"dark: mean {dm.mean():.2f} median {np.median(dm):.1f} spatial std {dm.std():.2f} temporal std/px {dt_std:.2f} "
  f"hot(>med+10sd) {hot.sum()} max {dm.max():.0f}")
lm = L.mean(0); sub = lm - dm
sat = (L >= 4095).sum(axis=(1, 2)); sat_nonhot = [int(((Li >= 4095) & ~hot).sum()) for Li in L]
p(f"light: max {L.max():.0f} saturated px per frame {sat.tolist()} (non-hot {sat_nonhot})")
# background between spots: low percentile inside the beam region
beam = sub > 0.2 * np.percentile(sub, 99.9)
yy, xx = np.nonzero(beam)
cy, cx = yy.mean(), xx.mean()
p(f"beam region ~ centre ({cx:.0f},{cy:.0f}) px, extent x {np.percentile(xx,1):.0f}-{np.percentile(xx,99):.0f}")
# spot statistics on a central 300x300 box
b = sub[int(cy) - 150:int(cy) + 150, int(cx) - 150:int(cx) + 150]
bg = np.percentile(b, 20); pk = np.percentile(b, 99.9)
p(f"central box: background (p20) {bg:.1f}  p50 {np.percentile(b,50):.1f}  peak (p99.9) {pk:.0f}  max {b.max():.0f}")
# temporal noise of the background in the light frames
bl = L[:, int(cy) - 150:int(cy) + 150, int(cx) - 150:int(cx) + 150]
bgmask = b < np.percentile(b, 30)
p(f"light temporal std on background px {bl[:, bgmask].std(0, ddof=1).mean():.2f}")
# one spot profile (brightest in the box) -> FWHM
iy, ix = np.unravel_index(np.argmax(b), b.shape)
row = b[iy, max(ix - 10, 0):ix + 11]; col = b[max(iy - 10, 0):iy + 11, ix]
def fwhm(v):
    v = v - v.min(); h = v.max() / 2; return float((v > h).sum())
p(f"brightest spot FWHM ~ {fwhm(row):.0f} x {fwhm(col):.0f} px (pitch {75/3.45:.1f} px)")
np.save(FR / "dark_mean.npy", dm.astype(np.float32))
res.update(summary="\n".join(log), TEM_end=TEM)
(FR / "raw_frames.json").write_text(json.dumps(res, indent=1, default=str))
(OUT / f"raw_frames_{stamp}_{TAG}.out").write_text("\n".join(log) + "\n")
p("->", FR)
