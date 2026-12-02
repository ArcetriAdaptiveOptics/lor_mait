"""Is the DM acting? (10 Nov 2026, log 20261110 §3.) DM zero, SHS flat, SHS flat + 400 nm Noll 4 (basis units), zero
again, each read by 2 SHS evaluations (Z4, Z5, Z6 in nm). The DM is reset to zero at the end. Output dm_alive.out."""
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
log = open(OUT / "dm_alive.out", "a")


def p(*a):
    s = f"{dt.datetime.now():%H:%M:%S}  " + " ".join(map(str, a)); print(s, flush=True); log.write(s + "\n"); log.flush()


zc = dm_modes.rotate_basis(dm_modes.load_zernike_cmd(), -3.0)
base = ab.load_cmd(ROOT / "bench" / "flat_shs_20261106.fits")
from relay_align.lab.shs_golden import PF  # noqa: E402
dm = AlpaoDM(cfg["devices"]["dm"]); s = ShsLink(timeout_s=30); s.connect(); s.use_items(list(PF))
try:
    p("DM:", dm.open())
    with DialogWatch():
        for name, cmd in (("zero", np.zeros_like(base)), ("SHS flat", base),
                          ("flat + 400 Z4", base + dm_modes.command(zc, {4: 400})), ("zero again", np.zeros_like(base))):
            dm.send(cmd); time.sleep(1.5); s.grab()
            for i in range(2):
                s.grab(); ev = s.evaluate(); z = noll_nm(ev["zern_um"]) if ev.get("zern_um") else {}
                p(f"{name:14s} cmd rms {np.std(cmd):.4f} max {np.abs(cmd).max():.3f}: code {ev['code']} "
                  f"Z4 {z.get('Z4', np.nan):+7.1f} Z5 {z.get('Z5', np.nan):+7.1f} Z6 {z.get('Z6', np.nan):+7.1f} nm")
finally:
    s.close(); dm.close(); p("DM reset and released")
