"""2 Dec 2026 (log 20261202 §2): own beam angle from two raw SHS frames of a tilt_cal run: mean displacement of the
spots within RFIT mm of the pattern centre / lenslet focal length 1.7018 mm (as data/20261111/a33_tilt/tilt_test.py,
spot finder of data/20261107/a28_subpupil/raw_slopes.py). Checks the SHSWorks absolute tilt in mrad.
usage: python shs_raw_tilt.py <run> <k_ref> <k>
"""
import sys
from pathlib import Path
import numpy as np
HERE = Path(__file__).resolve().parent; ROOT = HERE.parents[2]; FL = 1.7018; RFIT = 1.300
src = (ROOT / "data/20261107/a28_subpupil/raw_slopes.py").read_text(); ns = {}
exec(compile(src.split("\ndef grad_basis")[0].split('"""', 2)[2].replace("from zernike_tools import noll_to_nm, zernike", "")
             .replace("OUT = Path(__file__).resolve().parent; ROOT = OUT.parents[2]", f"ROOT = Path(r'{ROOT}'); OUT = ROOT"), "f", "exec"), ns)
run = HERE / sys.argv[1]; k0, k1 = int(sys.argv[2]), int(sys.argv[3])
ref = ns["spots"](ns["read_frame"](run / f"shs_{k0:03d}.big"))[:, :2]; sp = ns["spots"](ns["read_frame"](run / f"shs_{k1:03d}.big"))[:, :2]
d = np.hypot(ref[:, None, 0] - sp[None, :, 0], ref[:, None, 1] - sp[None, :, 1]); k = d.argmin(1)
q = sp[k] - ref; ok = d.min(1) < 8 * 3.45e-3; c0 = ref[ok].mean(0); sel = ok & (np.hypot(*(ref - c0).T) < RFIT)
m = q[sel].mean(0)
print(f"{sel.sum()} spots: mean displacement x {1e3 * m[0]:+.3f} um, y {1e3 * m[1]:+.3f} um -> angle x {m[0] / FL * 1e3:+.4f}, "
      f"y {m[1] / FL * 1e3:+.4f} mrad; spot-to-spot sd {1e3 * q[sel].std(0)} um")
