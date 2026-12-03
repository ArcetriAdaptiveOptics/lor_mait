"""2 Dec 2026, F-number campaign: converts an otf_grab.py run (FITS cubes) into the stack.npy / otf.json layout read by
the unchanged 28 Oct analyses otf_analyse.py and psf_fit.py (copied next to this file). Dark: dark.fits -> <run>/dark/stack.npy.
usage: python otf_to_stack.py otf_<HHMMSS>"""
import json
import sys
from pathlib import Path

import numpy as np
from astropy.io import fits

R = Path(sys.argv[1]).resolve(); meta = json.loads((R / "meta.json").read_text())
cubes = [fits.getdata(f) for f in sorted(R.glob("cube_*.fits"))]; st = np.concatenate(cubes).astype(np.uint16)
np.save(R / "stack.npy", st); m = st.mean(0)
(R / "otf.json").write_text(json.dumps({"kind": "spot", "stage_x_mm": meta.get("x_read_mm"), "exposure_us": meta["exposure_us"],
                                        "n": int(len(st)), "crop_origin_xy": meta["win"][::-1], "crop_size": int(st.shape[1]),
                                        "saturated_px_in_stack": int((st >= 4095).sum()), "peak_of_mean": float(m.max() / 4095),
                                        "source": meta["source"]}, indent=1))
(R / "dark").mkdir(exist_ok=True); np.save(R / "dark" / "stack.npy", fits.getdata(R / "dark.fits").astype(np.uint16))
print(f"{R.name}: stack {st.shape}, dark saved")
