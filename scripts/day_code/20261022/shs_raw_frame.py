"""Raw SHS camera frame (SHSWorks field 33): true beam extent on the lenslet array, independent of the
SHSWorks evaluation area. Read only. Saves shs_raw/ (npy + png) next to this script."""
import sys
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import yaml
from scipy import ndimage

L = Path(__file__).resolve().parents[1]
ROOT = L.parent
sys.path.insert(0, str(ROOT))
from relay_align.lab.devices import ShsWorksSensor               # noqa: E402
from relay_align.lab.vendor.read_write_big_bix import read_bix   # noqa: E402

cfg = yaml.safe_load((ROOT / "lab" / "lab_config.yaml").read_text())["devices"]["shs"]
out = Path(__file__).resolve().parent / "shs_raw"; out.mkdir(exist_ok=True)
s = ShsWorksSensor(cfg); s.open()
try:
    s.zernikes_nm()                                  # one grab into the measurement field
    tmp = Path(cfg.get("temp_dir", "C:/Users/Public/relay_align_tmp")); tmp.mkdir(parents=True, exist_ok=True)
    s._c.select_field(33); s._c.save_file(str(tmp / "raw33.bix"), "ORG")
    raw, *_ = read_bix(str(tmp / "raw33.bix"))
finally:
    s.close()
img = np.ma.filled(raw.astype(float), 0)
np.save(out / "shs_raw_field33.npy", img.astype(np.float32))
pitch_px = 75.0 / 5.5                                 # 75 um lenslets on ~5.5 um pixels (SHR4-075: 137 lenslets / 10.3 mm)
pitch_px = img.shape[1] / 137 if img.shape[1] > 1000 else pitch_px
# beam mask: local maxima (spots) smoothed over one lenslet
sm = ndimage.uniform_filter(img, size=int(round(pitch_px)))
thr = 0.2 * np.percentile(sm, 99.5)
mask = ndimage.binary_fill_holes(sm > thr)
lab, n = ndimage.label(mask); mask = lab == (1 + np.argmax(ndimage.sum(mask, lab, range(1, n + 1))))
yy, xx = np.nonzero(mask)
cy, cx = yy.mean(), xx.mean()
cov = np.cov(np.vstack([xx - cx, yy - cy])); ev, evec = np.linalg.eigh(cov)
axes_px = 4 * np.sqrt(ev)
print(f"raw frame {img.shape}, pitch {pitch_px:.2f} px/lenslet")
print(f"beam extent x {np.ptp(xx) / pitch_px:.1f}, y {np.ptp(yy) / pitch_px:.1f} lenslets; "
      f"ellipse {axes_px[1] / pitch_px:.1f} x {axes_px[0] / pitch_px:.1f} lenslets (ratio {axes_px[0] / axes_px[1]:.3f}), "
      f"major axis at {np.degrees(np.arctan2(evec[1, 1], evec[0, 1])):.0f} deg from x")
print(f"area-equivalent diameter {2 * np.sqrt(mask.sum() / np.pi) / pitch_px:.1f} lenslets "
      f"= {2 * np.sqrt(mask.sum() / np.pi) / pitch_px * 0.075:.3f} mm -> F/{50 / (2 * np.sqrt(mask.sum() / np.pi) / pitch_px * 0.075):.2f}")
fig, ax = plt.subplots(figsize=(6, 6))
ax.imshow(np.sqrt(np.clip(img, 0, None)), cmap="gray")
ax.contour(mask, levels=[0.5], colors="#eb6834", linewidths=1)
ax.set_title("SHS raw camera frame (field 33), beam outline in orange", fontsize=9)
fig.tight_layout(); fig.savefig(out / "shs_raw_field33.png", dpi=110)
