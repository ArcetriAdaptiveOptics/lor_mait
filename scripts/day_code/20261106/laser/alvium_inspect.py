"""Inspect the Alvium FITS of laser_status.py (6 Nov 2026, log 20261106 §14): values above 4095 cannot be Mono12."""
import glob
import sys
from pathlib import Path
import numpy as np
from astropy.io import fits
OUT = Path(__file__).resolve().parent
st = sys.argv[1] if len(sys.argv) > 1 else "170321"
a = fits.getdata(OUT / f"alvium_mean_{st}.fits").astype(float); b = fits.getdata(OUT / f"alvium_dark_{st}.fits").astype(float)
print("exposure", fits.getheader(OUT / f"alvium_mean_{st}.fits")["EXPUS"])
print("mean (dark-subtracted) frame: max %.0f, percentiles 50/99/99.99:" % a.max(), np.percentile(a, [50, 99, 99.99]))
print("dark: max %.0f, percentiles 50/99.99:" % b.max(), np.percentile(b, [50, 99.99]))
y, x = np.unravel_index(np.argmax(a), a.shape); print("argmax at", x, y)
print("rows with mean > 50 DN:", int((a.mean(1) > 50).sum()), "of", a.shape[0])
w = a[2340:2410, 2140:2210]; print("spot window max %.0f, sum %.0f" % (w.max(), w.sum()))
