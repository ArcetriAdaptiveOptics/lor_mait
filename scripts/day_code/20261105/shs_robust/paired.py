"""Paired comparison of offline evaluation cases (5 Nov 2026): for each case and folder, the per-frame difference to
the reference case on the SAME raw frames (real wavefront changes between frames cancel), plus the frame-to-frame std.
usage: python paired.py offline_<tag>_<HHMMSS>.json REFCASE
Output: paired_<tag>.out next to the json.
"""
import json
import sys
from pathlib import Path

import numpy as np

f = Path(sys.argv[1]); ref = sys.argv[2]
d = json.loads(f.read_text())
ZK = ("Z4", "Z5", "Z6", "Z7", "Z8", "Z11")
out = [f"paired differences vs {ref} ({f.name}); Noll RMS nm, Zemax sign",
       f"{'case':18s} {'folder':22s} ok  nsp   " + " ".join(f"d{k:>4s}" for k in ZK) + "  |  sd(diff) " +
       " ".join(f"{k:>5s}" for k in ZK) + "  |  sd(frames) " + " ".join(f"{k:>5s}" for k in ZK)]
def table(case, fol):
    rows = [r for r in d["cases"][case]["rows"] if r["folder"] == fol and r["rep"] == 0]
    return {r["file"]: r for r in rows}
for case in d["cases"]:
    for fol in sorted({r["folder"] for r in d["cases"][case]["rows"]}):
        a, b = table(case, fol), table(ref, fol)
        common = [k for k in a if k in b and a[k]["code"] == 1 and b[k]["code"] == 1]
        if not common:
            out.append(f"{case:18s} {fol[7:]:22s} no common valid frames"); continue
        A = np.array([[a[k]["noll"][z] for z in ZK] for k in common])
        B = np.array([[b[k]["noll"][z] for z in ZK] for k in common])
        D = A - B
        ns = np.mean([a[k]["items"]["n_spots"] for k in common])
        out.append(f"{case:18s} {fol[7:]:22s} {len(common):2d} {ns:5.0f}  " + " ".join(f"{x:6.1f}" for x in D.mean(0))
                   + "  |  " + " ".join(f"{x:5.1f}" for x in D.std(0, ddof=1)) + "  |  "
                   + " ".join(f"{x:5.1f}" for x in A.std(0, ddof=1)))
txt = "\n".join(out); print(txt)
(f.parent / f"paired_{f.stem.replace('offline_', '')}.out").write_text(txt + "\n")
