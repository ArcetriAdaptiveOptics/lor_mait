"""3 Dec 2026, F-number campaign run B (M5): converts a dof_grab.py run (one FITS cube per stage position) into the
scan.json + x<mm>.npy layout read by the unchanged 30 Oct dof_fit.py (copied next to this file).
Per position: mean of the frames; cleaning exactly as data/20261030/dof/dof_acquire.py (per-column median of the rows
more than 90 px from the spot = interline CCD smear, then the median of the area more than 90 px from the spot;
noise_adu = rms of that area). The shutter dark is not subtracted (the cleaning removes the offset, as on 30 Oct).
Stage position = STAGEPOS read back in the header. Saturated pixels counted over the single frames (>= 4095).
usage: python dof_to_scan.py dof_<HHMMSS>"""
import json
import sys
from pathlib import Path

import numpy as np
from astropy.io import fits
from scipy import ndimage

R = Path(sys.argv[1]).resolve(); meta = json.loads((R / "meta.json").read_text()); rows = []
for f in sorted(R.glob("pos_*.fits")):
    h = fits.open(f); cube = h[0].data.astype(float); xs = float(h[0].header["STAGEPOS"]); m = cube.mean(0)
    py, px = np.unravel_index(np.argmax(ndimage.uniform_filter(m, 5)), m.shape)
    rows_far = np.abs(np.arange(m.shape[0]) - py) > 90
    c = m - np.median(m[rows_far], axis=0)[None, :]
    Y, X = np.indices(c.shape); far = np.hypot(X - px, Y - py) > 90
    bkg = float(np.median(c[far])); c -= bkg; ron = float(np.std(c[far]))
    np.save(R / f"x{xs:07.3f}.npy", c.astype(np.float32))
    w = np.clip(c, 0, None)
    rows.append({"x_mm": xs, "exposure_us": float(h[0].header["EXPUS"]), "peak": float(m.max() / 4095),
                 "sat_px": int(max((fr >= 4095).sum() for fr in cube)), "spot_px": [int(px), int(py)],
                 "centroid_px": [float((w * X).sum() / w.sum()), float((w * Y).sum() / w.sum())],
                 "signal_adu": float(w.sum()), "noise_adu": ron, "nfr": int(cube.shape[0]), "file": f.name})
(R / "scan.json").write_text(json.dumps({"source": meta["source"], "wheel": meta.get("wheel"), "from": "dof_grab.py FITS cubes",
                                         "rows": rows}, indent=1))
print(f"{R.name}: {len(rows)} positions {rows[0]['x_mm']:.3f}-{rows[-1]['x_mm']:.3f} mm, saturated positions "
      f"{sum(r['sat_px'] > 0 for r in rows)}, peak {min(r['peak'] for r in rows):.2f}-{max(r['peak'] for r in rows):.2f}")
