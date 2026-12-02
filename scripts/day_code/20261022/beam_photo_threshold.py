"""Beam size on the graph-paper photos vs the edge threshold (fraction of the red-excess maximum).
Uses the local grid pitch of beam_photos.json. Writes beam_photos/threshold_sweep.png and beam_photo_threshold.json."""
import json
from pathlib import Path
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
from PIL import Image, ImageOps
from scipy import ndimage
D = Path(__file__).resolve().parent
SRC = D.parents[1] / "data" / "20261022" / "photos_beam"
B = json.loads((D / "beam_photos.json").read_text())
TH = [0.1, 0.2, 0.3, 0.5, 0.7]
out = {}
for fn in sorted(SRC.glob("*.jpg")):
    im = np.asarray(ImageOps.exif_transpose(Image.open(fn))).astype(float)
    ex = ndimage.gaussian_filter(im[..., 0] - im[..., 1], 3)
    bkg = np.median(ex); top = np.percentile(ex, 99.9) - bkg
    px, py = B[fn.name]["px_per_mm_x"], B[fn.name]["px_per_mm_y"]
    rows = []
    for th in TH:
        m = ex > bkg + th * top
        lab, n = ndimage.label(m); m = ndimage.binary_fill_holes(lab == (1 + np.argmax(ndimage.sum(m, lab, range(1, n + 1)))))
        yy, xx = np.nonzero(m)
        rows.append({"threshold": th, "x_mm": np.ptp(xx) / px, "y_mm": np.ptp(yy) / py,
                     "area_eq_mm": 2 * np.sqrt(m.sum() / np.pi / (px * py))})
        print(f"{fn.name} threshold {th:.1f}: x {rows[-1]['x_mm']:.1f} mm, y {rows[-1]['y_mm']:.1f} mm, area-eq {rows[-1]['area_eq_mm']:.1f} mm")
    out[fn.name] = rows
(D / "beam_photo_threshold.json").write_text(json.dumps(out, indent=1, default=float))
fig, ax = plt.subplots(figsize=(6.5, 3.8))
for (name, rows), c in zip(out.items(), ("#2a78d6", "#eb6834")):
    t = [r["threshold"] for r in rows]
    ax.plot(t, [r["x_mm"] for r in rows], "o-", color=c, label=f"{name[:19]} x")
    ax.plot(t, [r["y_mm"] for r in rows], "s--", color=c, label=f"{name[:19]} y")
ax.axhspan(18.5, 19.0, color="#1baf7a", alpha=0.15, lw=0); ax.text(0.52, 18.6, "user's eye estimate 18.5-19", fontsize=8, color="#1f1f1e")
ax.axhline(19.3, color="#6b6a63", ls=":", lw=1); ax.text(0.1, 19.35, "mask 19.3 mm", fontsize=8, color="#6b6a63")
ax.set_xlabel("edge threshold (fraction of the red-excess maximum)"); ax.set_ylabel("beam extent [mm]")
ax.set_title("Beam size on graph paper vs edge threshold", loc="left", fontsize=10)
ax.legend(frameon=False, fontsize=7, ncol=2, loc="lower left")
for s in ("top", "right"): ax.spines[s].set_visible(False)
ax.grid(color="#e4e3dc", lw=0.8)
fig.tight_layout(); fig.savefig(D / "beam_photos" / "threshold_sweep.png", dpi=120)
