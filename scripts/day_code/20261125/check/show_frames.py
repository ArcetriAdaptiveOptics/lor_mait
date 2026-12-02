"""25 Nov 2026: picture of the device_check frames (Alvium, GC1350), whole frame and zoom on the brightest pixel."""
from pathlib import Path
import numpy as np, matplotlib; matplotlib.use("Agg"); import matplotlib.pyplot as plt
from astropy.io import fits
OUT = Path(__file__).resolve().parent
fs = sorted(OUT.glob("*_2026*.fits"))
fig, ax = plt.subplots(2, len(fs), figsize=(4.5*len(fs), 9))
for k, f in enumerate(fs):
    d = fits.getdata(f).astype(float); h = fits.getheader(f)
    wheel = "wheel 1 (empty)" if f.stem.endswith(("130910","130920","130923","130908","130909")) or "1309" in f.stem else "wheel 4 (OD 2.27)"
    cam = "Alvium" if "alvium" in f.stem else "GC1350"
    lo, hi = np.percentile(d, [1, 99.9])
    ax[0, k].imshow(d, cmap="gray", vmin=lo, vmax=hi); ax[0, k].set_title(f"{cam}, 25 Nov 2026, SLS201 lamp\n{wheel}, {h['EXPOSURE']/1000:.1f} ms, DM at zero\nwhole frame (1-99.9 %)", fontsize=8)
    iy, ix = np.unravel_index(np.argmax(d), d.shape); r = 60
    z = d[max(iy-r,0):iy+r, max(ix-r,0):ix+r]
    ax[1, k].imshow(z, cmap="magma"); ax[1, k].set_title(f"zoom on the max ({ix},{iy}), max {d.max():.0f}\nmedian {np.median(d):.0f}, 99.9 % {hi:.0f}", fontsize=8)
    print(f.name, h['EXPOSURE'], "max", d.max(), "at", (ix, iy), "median", np.median(d), "p99.9", hi, "n>0.9FS", int((d > 0.9*4095).sum()))
fig.tight_layout(); fig.savefig(OUT / "device_check_frames.png", dpi=90)
