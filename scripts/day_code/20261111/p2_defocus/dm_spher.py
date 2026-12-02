"""Does the DM focus step add spherical aberration? (log 20261111 section 4; reviewer point on P2.) DM = SHS flat of 6 Nov
+ step x Noll 4 (basis rotated by -3 deg), steps +200 / -200 alternated 6 times, 10 s settling, 3 SHSWorks evaluations
each: Z4, Z11 (primary spherical), Z22 in nm RMS (Noll). Result: slope of Z11 against Z4 from the +/- differences.
The DM is reset to zero at the end. Output dm_spher.out / .json."""
import datetime as dt
import sys
import time
from pathlib import Path

import numpy as np
import yaml

OUT = Path(__file__).resolve().parent; ROOT = OUT.parents[2]
sys.path.insert(0, str(ROOT)); sys.path.insert(0, str(ROOT / "data/20261109/strehl"))
import aberr_bench as ab  # noqa: E402
from relay_align.lab import dm_modes  # noqa: E402
from relay_align.lab.devices import AlpaoDM  # noqa: E402
from relay_align.lab.shs_robust import DialogWatch, ShsLink, noll_nm  # noqa: E402

cfg = yaml.safe_load((ROOT / "lab/lab_config.yaml").read_text(encoding="utf-8"))
log = open(OUT / "dm_spher.out", "a")


def p(*a):
    s = f"{dt.datetime.now():%H:%M:%S}  " + " ".join(map(str, a)); print(s, flush=True); log.write(s + "\n"); log.flush()


zc = dm_modes.rotate_basis(dm_modes.load_zernike_cmd(), -3.0)
base = ab.load_cmd(ROOT / "bench" / "flat_shs_20261106.fits")
from relay_align.lab.shs_golden import PF  # noqa: E402
dm = AlpaoDM(cfg["devices"]["dm"]); s = ShsLink(timeout_s=30); s.connect(); s.use_items(list(PF))
try:
    p("DM:", dm.open())
    with DialogWatch():
        rows = []
        for n, amp in enumerate([200, -200] * 6):
            dm.send(base + dm_modes.command(zc, {4: amp})); time.sleep(10); s.grab()
            zz = []
            for i in range(3):
                s.grab(); ev = s.evaluate(); z = noll_nm(ev["zern_um"]); zz.append([z["Z4"], z["Z11"], z.get("Z22", np.nan)])
            zz = np.array(zz); rows.append([amp, *zz.mean(0)])
            p(f"{n:2d} step {amp:+4d}: code {ev['code']} Z4 {zz[:, 0].mean():+7.1f} Z11 {zz[:, 1].mean():+6.1f} +- {zz[:, 1].std(ddof=1):.1f} Z22 {zz[:, 2].mean():+6.1f} nm")
        r = np.array(rows); d = r[0::2] - r[1::2]; q = d[:, 2] / d[:, 1]; q22 = d[:, 3] / d[:, 1]
        p(f"(+200) - (-200), 6 pairs: Z4 {d[:, 1].mean():+.1f} nm, Z11 {d[:, 2].mean():+.2f} +- {d[:, 2].std(ddof=1) / 6 ** .5:.2f} nm (sem)")
        p(f"Z11 / Z4 = {q.mean() * 100:+.3f} +- {q.std(ddof=1) / 6 ** .5 * 100:.3f} % (sem, N 6); Z22 / Z4 = {q22.mean() * 100:+.3f} +- {q22.std(ddof=1) / 6 ** .5 * 100:.3f} %")
        import json
        (OUT / "dm_spher.json").write_text(json.dumps({"rows": r.tolist(), "ratio_Z11_Z4": q.tolist(), "ratio_Z22_Z4": q22.tolist()}))
finally:
    s.close(); dm.close(); p("DM reset and released")
