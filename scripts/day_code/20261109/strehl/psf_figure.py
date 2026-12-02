"""PSF images of strehl_ab.py runs (6 Nov 2026, log 20261106 §16): mean dark-subtracted frame of the first A and the
first B state, GC and Alvium, log scale, axes in units of lambda F (632 nm, user).
usage: python psf_figure.py strehl_<HHMMSS>  -> psf_images.png in that folder"""
import json, sys
from pathlib import Path
import numpy as np
from astropy.io import fits
import matplotlib; matplotlib.use("Agg"); import matplotlib.pyplot as plt
HERE = Path(__file__).resolve().parent; run = HERE / Path(sys.argv[1]).name
res = json.loads((run / "result.json").read_text()); LAM = 0.632
fig, ax = plt.subplots(2, 2, figsize=(9, 8.4))
for i, name in enumerate(("gc", "alv")):
    r = res["cams"][name]; lf = LAM * r["F"] / r["pix"]
    sr = json.loads((run / "strehl_lambda.json").read_text())["cams"][name]["states"]
    for j, (k, lab) in enumerate(((0, "A"), (1, "B"))):
        fr = fits.getdata(run / f"{name}_{k}_{lab}_frames.fits").astype(float).mean(0) - fits.getdata(run / f"{name}_{k}_{lab}_dark.fits")
        y, x = np.unravel_index(np.argmax(fr), fr.shape); h = int(6 * lf) + 1
        c = fr[max(0, y - h):y + h + 1, max(0, x - h):x + h + 1]; c = np.clip(c / c.max(), 1e-3, 1)
        ext = np.array([-h, h, h, -h]) / lf
        im = ax[i, j].imshow(np.log10(c), cmap="magma", vmin=-3, vmax=0, extent=ext)
        ax[i, j].set_title(f"({'abcd'[2 * i + j]}) {'GC1350 output' if name == 'gc' else 'Alvium intermediate'} focus, "
                           f"{'Fizeau flat' if lab == 'A' else 'SHS flat'}\nSR {sr[k]['SR']['0.632']:.2f} (632 nm, mean of 20 frames)", loc="left", fontsize=9)
        ax[i, j].set_xlabel("x [lambda F]"); ax[i, j].set_ylabel("y [lambda F]")
        fig.colorbar(im, ax=ax[i, j], label="log10 (intensity / peak)", fraction=0.046)
fig.tight_layout(); fig.savefig(run / "psf_images.png", dpi=90); print(run / "psf_images.png")
