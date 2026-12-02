"""Analysis of the synthetic flux test (offline_cases_S_*.json): per case, Zernike change from k = 1.0 to k on the
SAME frames (fixed threshold), and with the threshold scaled with k (450 k). Output scaled_analysis.out. Own analysis."""
import json, sys
from pathlib import Path
import numpy as np
f = sorted(Path(__file__).resolve().parent.glob("offline_cases_S_*.json"))[-1]
d = json.loads(f.read_text()); ZK = ("Z4", "Z5", "Z6", "Z7", "Z8", "Z11")
def Z(case, k):
    rows = [r for r in d["cases"][case]["rows"] if r["folder"].endswith(f"k{k:.1f}")]
    ok = all(r["code"] == 1 for r in rows)
    return (np.array([[r["noll"][z] for z in ZK] for r in rows]) if ok else None,
            [r["items"].get("n_spots") for r in rows], [r["code"] for r in rows])
out = [f"{f.name}: mean over 6 frames of Z(k) - Z(k=1.0), nm (sd of the 6 differences)", "fixed threshold:"]
for case in d["cases"]:
    ref, ns1, _ = Z(case, 1.0)
    for k in (0.5, 0.7, 1.3):
        a, ns, codes = Z(case, k)
        if a is None or ref is None:
            out.append(f"  {case:16s} k {k}: codes {codes}"); continue
        dd = a - ref
        out.append(f"  {case:16s} k {k}: spots {ns[0]} vs {ns1[0]}  " + " ".join(f"{z} {m:+6.1f}({s:4.1f})" for z, m, s in zip(ZK, dd.mean(0), dd.std(0, ddof=1))))
out.append("threshold scaled with k (thr = 450 k, nearest case; size 15):")
ref, _, _ = Z("S_thr450", 1.0)
for k, c in ((0.5, "S_thr225"), (0.7, "S_thr315"), (1.3, "S_thr585")):
    a, ns, codes = Z(c, k)
    if a is not None:
        dd = a - ref
        out.append(f"  k {k} {c}: spots {ns[0]}  " + " ".join(f"{z} {m:+6.1f}({s:4.1f})" for z, m, s in zip(ZK, dd.mean(0), dd.std(0, ddof=1))))
print("\n".join(out)); (f.parent / "scaled_analysis.out").write_text("\n".join(out) + "\n")
