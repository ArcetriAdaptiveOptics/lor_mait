"""Save one raw SHS frame (dark subtracted view) and a PNG of it, to see the pupil illumination (6 Nov 2026)."""
import sys, datetime as dt, yaml
from pathlib import Path
import numpy as np, matplotlib; matplotlib.use("Agg"); import matplotlib.pyplot as plt
OUT = Path(__file__).resolve().parent; ROOT = OUT.parents[2]; sys.path.insert(0, str(ROOT))
from relay_align.lab.shs_robust import ShsLink, PF, DialogWatch, read_frame
tag = dt.datetime.now().strftime("%H%M%S")
s = ShsLink(timeout_s=60); s.connect()
with DialogWatch():
    s.grab(); f = s.grab_save(OUT / f"raw_{tag}.big"); shu = s.cam()["SHU"]
s.close()
a = read_frame(OUT / f"raw_{tag}.big")
print("shape", a.shape, "max", a.max(), "p99.9", np.percentile(a, 99.9), "SHU", shu)
fig, ax = plt.subplots(1, 2, figsize=(12, 5.5))
ax[0].imshow(a, cmap="gray", vmax=np.percentile(a, 99.9)); ax[0].set_title(f"raw SHS frame {tag}, exposure {shu/1000:.0f} ms")
b = a[: a.shape[0] // 8 * 8, : a.shape[1] // 8 * 8].reshape(a.shape[0] // 8, 8, a.shape[1] // 8, 8).max((1, 3))
im = ax[1].imshow(b / 4095, cmap="viridis"); plt.colorbar(im, ax=ax[1], label="max grey in 8x8 px [fraction of 4095]")
ax[1].set_title("peak per 8x8 px block")
fig.tight_layout(); fig.savefig(OUT / f"raw_{tag}.png", dpi=90); print(OUT / f"raw_{tag}.png")
