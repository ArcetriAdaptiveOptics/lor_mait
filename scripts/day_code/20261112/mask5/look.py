"""First look at the 5-pin mask beamlets: GC1350 frames at 12 / 31 / 50 mm and one SHS raw frame (12 Nov)."""
import sys
from pathlib import Path
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
from astropy.io import fits
OUT = Path(__file__).resolve().parent; ROOT = OUT.parents[2]
sys.path.insert(0, str(ROOT))
from relay_align.lab.shs_robust import read_frame as read_big
gc = sorted((OUT / "fn_scan_look_150615").glob("x*.fits"))
shs = ROOT / "data/20261112/20261112_150511_shs_mask5_look"
fig, axs = plt.subplots(1, 4, figsize=(18, 4.6))
for a, f in zip(axs, gc):
    img = fits.getdata(f).astype(float) - fits.getdata(f.parent / "dark" / f.name).astype(float)
    h = fits.getheader(f)
    a.imshow(img, cmap="gray", vmin=0, vmax=np.percentile(img, 99.95), extent=[0, img.shape[1] * 4.65e-3, img.shape[0] * 4.65e-3, 0])
    a.set_title(f"GC1350, stage {h['STAGEPOS']:.1f} mm, exp {h['EXPUS'] / 1e6:.1f} s", fontsize=10)
    a.set_xlabel("mm"); a.set_ylabel("mm")
fr = np.asarray(read_big(str(shs / "frame_000.big")), float) - np.asarray(read_big(str(shs / "dark.big")), float)
a = axs[3]; a.imshow(fr, cmap="gray", vmin=0, vmax=np.percentile(fr, 99.99)); a.set_title("SHS raw frame (dark subtracted)", fontsize=10)
fig.suptitle("5-pin mask, first look (SLS201 lamp, DM on the Fizeau flat)", fontsize=11)
fig.tight_layout(); fig.savefig(OUT / "look.png", dpi=100)
print(fr.shape, np.percentile(fr, [50, 99.9, 99.99]), fr.max())
