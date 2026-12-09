"""Look at REF WFS spot shapes in the stored FCO scans of 4 Dec (Dummy LOR). Day script, 9 Dec 2026."""
import json
from pathlib import Path
import numpy as np
from astropy.io import fits
import sys
import matplotlib; matplotlib.use("Agg"); import matplotlib.pyplot as plt
OUT = Path(__file__).resolve().parent; ROOT = OUT.parents[2]
sys.path.insert(0, str(ROOT))
from lor_mait.dummy_wfs.shs import analyse, LensletArray  # noqa: E402
SC = ROOT / "data/20261204/dummy_calib"
for s in ("154744_fco", "154931_fco"):
    d = json.load(open(SC / s / "scan.json"))
    print(s, d["args"], [round(p["fco"], 2) for p in d["points"]], d["points"][0]["n_spots"])
d = json.load(open(SC / "154744_fco/scan_v2.json"))
print(list(d["points"][0].keys()))
fig, ax = plt.subplots(2, 4, figsize=(16, 8))
for col, k in enumerate((0, 3, 6, 10)):
    p = d["points"][k]
    im = fits.getdata(SC / "154744_fco" / p["file"]).astype(float).mean(0)
    # brightest real spot (the spot finder rejects the hot pixel at full-frame (811, 2711); 9 Dec 14:50 the first
    # version took the brightest pixel and showed the hot pixel in the FCO 23 mm panel, user remark)
    sp = analyse(im, full_scale=4095, lenslet=LensletArray(), thr=0.05)["spots"]
    x, y = (int(round(v)) for v in sp[np.argmax(sp[:, 2]), :2])
    c = im[y-40:y+41, x-40:x+41]
    ax[0, col].imshow(np.log10(np.clip(c - np.median(im), 1, None)), cmap="magma")
    ax[0, col].set_title(f"4 Dec, HeNe, FCO {p['fco']:.1f} mm\nbrightest spot, log scale")
    ax[1, col].semilogy(c.sum(0) - c.sum(0)[:5].mean(), label="x"); ax[1, col].semilogy(c.sum(1) - c.sum(1)[:5].mean(), label="y")
    ax[1, col].set_ylim(1e1, None); ax[1, col].set_title("marginal profiles of the spot"); ax[1, col].legend(); ax[1, col].set_xlabel("pixel (2.74 um)")
    print(k, p["fco"], im.max(), x, y)
fig.suptitle("REF WFS spots, 4 Dec 2026 FCO scan (Dummy LOR, Alvium Mono12): spot core and side lobes")
fig.tight_layout(); fig.savefig(OUT / "spot_shapes.png", dpi=80)
