"""GC1350 beam images along a cone scan (6 Nov 2026, log 20261106 §18): dark-subtracted mean frames at three stage
positions, same for the lamp scan, to see the structure that the Fresnel model does not fit.
usage: python cone_images.py SCAN_DIR [SCAN_DIR2] -> cone_images_<scan>.png"""
import sys, json
from pathlib import Path
import numpy as np
from astropy.io import fits
import matplotlib; matplotlib.use("Agg"); import matplotlib.pyplot as plt
HERE = Path(__file__).resolve().parent; PIX = 4.65e-3
scans = [HERE / Path(s).name for s in sys.argv[1:]]; XS = (18.0, 33.0, 49.0)
fig, ax = plt.subplots(len(scans), 3, figsize=(13, 4.3 * len(scans)), squeeze=False)
for i, sc in enumerate(scans):
    for j, x in enumerate(XS):
        f = min(sc.glob("*.fits"), key=lambda p: abs(fits.getheader(p)["STAGEPOS"] - x))
        img = fits.getdata(f).astype(float); d = sc / "dark" / f.name
        if d.exists():
            img -= fits.getdata(d).astype(float)
        y0, x0 = np.unravel_index(np.argmax(np.where(img > 0.5 * img.max(), 1, 0) * 0 + img), img.shape)
        sm = np.convolve(np.ones(1), [1])  # noqa
        from scipy import ndimage; s_ = ndimage.uniform_filter(img, 9); m = s_ > 0.05 * s_.max(); yy, xx = np.nonzero(m); cy, cx = yy.mean(), xx.mean()
        h = int(1.15 * np.sqrt(m.sum() / np.pi)) + 10
        c = img[max(0, int(cy) - h):int(cy) + h, max(0, int(cx) - h):int(cx) + h]
        ext = np.array([-h, h, h, -h]) * PIX
        im = ax[i, j].imshow(c / c.max(), cmap="gray", extent=ext, vmin=0, vmax=1)
        ax[i, j].set_title(f"({'abcdef'[3 * i + j]}) {sc.name[8:]}: stage {fits.getheader(f)['STAGEPOS']:.1f} mm", loc="left", fontsize=9)
        ax[i, j].set_xlabel("x [mm]"); ax[i, j].set_ylabel("y [mm]")
        fig.colorbar(im, ax=ax[i, j], label="intensity / max", fraction=0.046)
fig.tight_layout(); out = HERE / f"cone_images_{scans[0].name}.png"; fig.savefig(out, dpi=85); print(out)
