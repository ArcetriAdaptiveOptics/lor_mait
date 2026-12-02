"""Hold a DM command and log the SHS Zernikes continuously, for live mechanical tests (loosen / rotate an optic).

usage (from relay_align/): python data/20261029/aberr/shs_monitor.py CMD.fits|none [--nshs 2] [--max-min 60]
(none: read-only, the DM is not opened and keeps whatever another program holds)
Every ~3 s: SHSWorks WF map (nshs frames averaged, fixed mask), own Noll fit Z2-Z22 (aberr_bench.fit_zernikes),
one line in monitor_<HHMMSS>/zernikes.csv: time, Z4..Z11, RMS without PTT+focus. Stop: create STOP in the run folder
(or --max-min). The DM is reset to zero at the end.
"""
import argparse
import datetime as dt
import sys
import time
from pathlib import Path

import numpy as np
import yaml

HERE = Path(__file__).resolve().parent; ROOT = HERE.parents[2]
sys.path.insert(0, str(ROOT)); sys.path.insert(0, str(ROOT / "scripts")); sys.path.insert(0, str(HERE))
from aberr_bench import fit_zernikes, load_cmd  # noqa: E402
from dm_flatten_shs import ShsWavefront  # noqa: E402
from relay_align.lab.devices import AlpaoDM  # noqa: E402

ap = argparse.ArgumentParser(); ap.add_argument("cmd"); ap.add_argument("--nshs", type=int, default=2)
ap.add_argument("--max-min", type=float, default=60); a = ap.parse_args()
cfg = yaml.safe_load((ROOT / "lab" / "lab_config.yaml").read_text(encoding="utf-8"))
out = HERE / f"monitor_{dt.datetime.now():%H%M%S}"; out.mkdir()
csv = open(out / "zernikes.csv", "a", encoding="utf-8")
keys = [f"Z{j}" for j in range(4, 12)]
csv.write("time," + ",".join(keys) + ",rms_pttf_nm,n_pts\n"); csv.flush()
dm = AlpaoDM(cfg["devices"]["dm"]); wfs = ShsWavefront(cfg["devices"]["shs"], a.nshs); wfs.max_missing = 0.08
try:
    if a.cmd.lower() == "none":                     # read-only: the DM is left to whoever holds it
        dm = None
    else:
        print("DM: " + dm.open(), flush=True); dm.send(load_cmd(a.cmd)); time.sleep(0.5)
    print("SHS: " + wfs.open(), flush=True); print(f"mask {wfs.set_mask(n=3, erode=1)} points; STOP file: {out / 'STOP'}", flush=True)
    t0 = time.time()
    while not (out / "STOP").exists() and time.time() - t0 < a.max_min * 60:
        try:
            wm = np.nanmean([wfs._frame_um() for _ in range(a.nshs)], 0); wm[~wfs.mask] = np.nan
            z, res, _ = fit_zernikes(wm * 1e3)
        except Exception as e:                      # e.g. beam blocked while the optic is touched
            print(f"{dt.datetime.now():%H:%M:%S}  no measurement: {type(e).__name__}: {e}", flush=True); time.sleep(2); continue
        r = float(np.sqrt(sum(v ** 2 for k, v in z.items() if int(k[1:]) >= 5) + res ** 2))
        now = f"{dt.datetime.now():%H:%M:%S}"
        csv.write(now + "," + ",".join(f"{z[k]:.1f}" for k in keys) + f",{r:.1f},{int(np.isfinite(wm).sum())}\n"); csv.flush()
        print(now + "  " + "  ".join(f"{k} {z[k]:+6.0f}" for k in keys) + f"  | rms(no PTT/focus) {r:5.1f} nm", flush=True)
        time.sleep(1.0)
finally:
    wfs.close(); csv.close()
    if dm is not None:
        dm.close(); print("DM reset to zero and released", flush=True)
    print("monitor stopped", flush=True)
