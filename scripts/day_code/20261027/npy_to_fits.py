"""Convert the images of the 27 Oct scans saved as npy (before fn_scan.py wrote FITS) to FITS with the same header
as fn_scan.py, from the scan.jsonl records; checks the round trip and removes the npy. Usage: python npy_to_fits.py <scan>..."""
import json
import sys
from pathlib import Path

import numpy as np
from astropy.io import fits

args = sys.argv[1:]
import fn_scan                                                           # noqa: E402

for folder in args:
    F = Path(folder); label = F.name.split("_")[2]
    for rec in (json.loads(l) for l in (F / "scan.jsonl").read_text().splitlines() if l.strip()):
        src = F / f"x{rec['x_mm']:07.3f}.npy"
        if not src.exists():
            continue
        img = np.load(src); dst = src.with_suffix(".fits")
        fn_scan.save_fits(dst, img, fn_scan.fits_header(rec, label, "DEV_000F3101C686", "27005591"))
        back = fits.getdata(dst)
        assert np.array_equal(back.astype(np.uint16), img), src
        src.unlink()
    print(F.name, "->", len(list(F.glob("*.fits"))), "fits,", len(list(F.glob("*.npy"))), "npy left")
