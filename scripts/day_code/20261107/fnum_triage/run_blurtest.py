"""Runs fresnel_fit_blurtest.py on the two 6 Nov scans with several blur modes, in parallel (7 Nov 2026).
Output: fresnel_fit_<scan>_blur<mode>.json/.png and run_blurtest.out (one summary line per run)."""
import subprocess, sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
OUT = Path(__file__).resolve().parent; D = OUT.parents[1] / "20261106" / "fnum"
jobs = [("fn_scan_diode_shsflat_174921", "diode", b) for b in ("free", "4", "20", "42", "prop1.6")] + \
       [("fn_scan_mask_sls201_130202", "halogen", b) for b in ("free", "0", "19", "prop0.7")]
def run(j):
    r = subprocess.run([sys.executable, str(OUT / "fresnel_fit_blurtest.py"), str(D / j[0]), j[1], j[2]], capture_output=True, text=True)
    return f"{j[0]} blur={j[2]}: " + (r.stdout.strip() or r.stderr.strip()[-500:])
with ThreadPoolExecutor(9) as ex:
    for line in ex.map(run, jobs):
        print(line, flush=True)
