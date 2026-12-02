"""Read-only SHS reading (DM not touched): own Noll fit Z4-Z11 on N averaged SHSWorks maps, pupil size and points.
usage (from relay_align/): python data/20261029/aberr/shs_read.py [N]"""
import sys
from pathlib import Path
import numpy as np, yaml
H = Path(__file__).resolve().parent; R = H.parents[2]
sys.path[:0] = [str(R), str(R / "scripts"), str(H)]
from aberr_bench import fit_zernikes
from dm_flatten_shs import ShsWavefront
cfg = yaml.safe_load((R / "lab/lab_config.yaml").read_text(encoding="utf-8"))
N = int(sys.argv[1]) if len(sys.argv) > 1 else 5
w = ShsWavefront(cfg["devices"]["shs"], N); w.max_missing = 0.1
try:
    w.open(); print("mask points", w.set_mask(n=3, erode=1))
    zs = []
    for _ in range(N):
        m = w._frame_um(); m[~w.mask] = np.nan; z, res, geo = fit_zernikes(m * 1e3); zs.append(z)
    k = [f"Z{j}" for j in range(4, 12)]; a = np.array([[z[x] for x in k] for z in zs])
    print("pupil centre / radius [lenslets]", [round(v, 1) for v in geo])
    print("mean " + "  ".join(f"{x} {v:+.0f}" for x, v in zip(k, a.mean(0))))
    print("std  " + "  ".join(f"{x} {v:.0f}" for x, v in zip(k, a.std(0))))
    print("rms Z5-Z11 (mean)", round(float(np.sqrt((a.mean(0)[1:] ** 2).sum())), 1))
finally:
    w.close()
