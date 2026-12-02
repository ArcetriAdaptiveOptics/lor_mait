"""Rewrite the headers of saved scan FITS files with the current fn_scan.fits_header (same data, same values)."""
import sys
from pathlib import Path

from astropy.io import fits

import fn_scan

for folder in sys.argv[1:]:
    F = Path(folder); label = F.name.split("_")[2]; n = 0
    for f in sorted(F.glob("x*.fits")):
        d, h = fits.getdata(f), fits.getheader(f)
        r = {"x_mm": h["STAGEPOS"], "x_cmd_mm": h.get("STAGECMD", h["STAGEPOS"]), "exposure_us": h["EXPUS"], "n": h["NFRAMES"],
             "saturated_px": h["SATPX"], "saturated_at_min_exposure": h["SATMIN"], "time": h["DATE-OBS"]}
        fn_scan.save_fits(f, d, fn_scan.fits_header(r, label, h["CAMID"], h["STAGESN"])); n += 1
    print(F.name, n, "headers rewritten")
