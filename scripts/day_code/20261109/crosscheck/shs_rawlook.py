"""Grab one raw SHS frame (field 33) at the current settings and the stored dark (field 34): stats and figure
(log 20261109 §3). No setting changed. usage: python shs_rawlook.py TAG -> shs_raw_<TAG>_<HHMMSS>.big/.png"""
import datetime as dt, sys
from pathlib import Path
import numpy as np, matplotlib; matplotlib.use("Agg"); import matplotlib.pyplot as plt
OUT = Path(__file__).resolve().parent; ROOT = OUT.parents[2]; sys.path.insert(0, str(ROOT))
from relay_align.lab import shs_robust as sr  # noqa: E402
tag = sys.argv[1] if len(sys.argv) > 1 else "x"; st = f"{tag}_{dt.datetime.now():%H%M%S}"
s = sr.ShsLink(timeout_s=30); s.connect(); shu = s.cam()["SHU"]
s.grab(); f = s.grab_save(OUT / f"shs_raw_{st}.big"); d = s.save_field(OUT / f"shs_dark_{st}.big", 34); s.close()
im = sr.read_frame(f).astype(float); dk = sr.read_frame(d).astype(float); x = im - dk
print(f"exposure {shu/1000:.1f} ms; raw: median {np.median(im):.0f}, p99.9 {np.percentile(im,99.9):.0f}, max {im.max():.0f}, "
      f"px >= 4095: {(im >= 4095).sum()}; dark median {np.median(dk):.0f}; light-dark p99.9 {np.percentile(x,99.9):.0f}")
fig, ax = plt.subplots(1, 2, figsize=(13, 6))
a = ax[0].imshow(x, cmap="gray", vmin=0, vmax=max(np.percentile(x, 99.95), 1)); fig.colorbar(a, ax=ax[0], label="grey level, dark subtracted")
ax[0].set_title(f"(a) SHS raw frame minus dark, {shu/1000:.0f} ms, full sensor", loc="left")
cy, cx = [int(v) for v in np.argwhere(x > np.percentile(x, 99.9)).mean(0)]
z = x[max(cy-150,0):cy+150, max(cx-150,0):cx+150]
b = ax[1].imshow(z, cmap="gray", vmin=0, vmax=max(z.max(), 1)); fig.colorbar(b, ax=ax[1], label="grey level, dark subtracted")
ax[1].set_title(f"(b) 300 x 300 px around the brightest area ({cx}, {cy})", loc="left")
fig.tight_layout(); fig.savefig(OUT / f"shs_raw_{st}.png", dpi=70); print(OUT / f"shs_raw_{st}.png")
