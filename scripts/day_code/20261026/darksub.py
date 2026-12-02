"""Subtract the mean dark frame (shs_dark_152354, source off, 15:24) from the broadband raw frames (shs_raw_152017)
-> shs_raw_152017_darksub/. Prints the background statistics; then re-run shs_fnumber_raw.py on the new folder."""
from pathlib import Path
import numpy as np
D = Path(__file__).resolve().parent
dark = np.mean([np.load(f) for f in sorted((D / "shs_dark_152354").glob("field33_*.npy"))], axis=0)
print("dark mean %.1f, std over the sensor %.1f, p1 %.1f p99 %.1f" % (dark.mean(), dark.std(), *np.percentile(dark, [1, 99])))
out = D / "shs_raw_152017_darksub"; out.mkdir(exist_ok=True)
for f in sorted((D / "shs_raw_152017").glob("field33_*.npy")):
    img = np.load(f).astype(float) - dark
    far = img[:, :600]                                    # left strip, far from the beam
    print(f.name, "after subtraction: median %.1f, left strip median %.1f std %.1f" % (np.median(img), np.median(far), far.std()))
    np.save(out / f.name, img.astype(np.float32))
