"""SHS spot count and level with the current SHSWorks mask (26 Nov 2026, log 20261126 §6): N evaluations.
usage: python spot_count.py [N] [tag] -> spot_count_<tag>.out next to this script."""
import sys, time
from pathlib import Path
import numpy as np
OUT = Path(__file__).resolve().parent; ROOT = OUT.parents[2]; sys.path.insert(0, str(ROOT))
from relay_align.lab.shs_robust import PF, ShsLink
N = int(sys.argv[1]) if len(sys.argv) > 1 else 10; tag = sys.argv[2] if len(sys.argv) > 2 else "now"
s = ShsLink(timeout_s=60); s.connect(); s.use_items(list(PF)); L = [f"SHU {s.cam()['SHU']}"]
for k in range(N):
    s.grab(); ev = s.evaluate(); it = ev["items"]
    L.append(f"{time.strftime('%H:%M:%S')} code {ev['code']} " + " ".join(f"{k2} {v}" for k2, v in it.items() if k2 in ("n_spots", "max_gray")))
print("\n".join(L)); (OUT / f"spot_count_{tag}.out").write_text("\n".join(L) + "\n")
