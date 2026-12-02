"""Gain vs amplitude of the astigmatism scan (log 20261105 §14) re-evaluated offline at several thresholds.

Input: offline_<tag>_<HHMMSS>.json from offline_eval.py run on frames_<stamp>/A<A>_m<m>_s<k>/light_*.big (3 raw frames
per state, states s0..s4 = + - + - +). Per case (threshold), per (mode, A): mean of each state over its frames
(frames with an evaluation error dropped; n_spots logged, not gated), three A-B-A differences, gain = D / 2A.
The same frames in every case, so the change of the gain with the threshold is a paired comparison.
usage: python offline_gain.py offline_<tag>_<HHMMSS>.json
Output: <input stem>_gain.out
"""
import json
import re
import sys
from pathlib import Path

import numpy as np

OUT = Path(__file__).resolve().parent
TARGET = {3: "Z4", 4: "Z5", 5: "Z6", 6: "Z8", 7: "Z7"}
SIGNS = (1, -1, 1, -1, 1)
f = OUT / Path(sys.argv[1]).name
res = json.loads(f.read_text()); log = []
def p(*a):
    s = " ".join(str(x) for x in a); print(s, flush=True); log.append(s)
table = {}
for case, c in res["cases"].items():
    st = {}
    for r in c["rows"]:
        if r["rep"] != 0:
            continue
        A, m, k = map(int, re.match(r".*A(\d+)_m(\d+)_s(\d)", r["folder"]).groups())
        st.setdefault((m, A), {}).setdefault(k, []).append(r)
    p(f"=== {case}: {c['pars']}")
    for (m, A), states in sorted(st.items()):
        z = TARGET[m]
        M = {k: np.mean([r["noll"][z] for r in v if r["code"] == 1]) if any(r["code"] == 1 for r in v) else np.nan
             for k, v in states.items()}
        ns = sorted({int(r["items"].get("n_spots", -1)) for v in states.values() for r in v if r["code"] == 1})
        bad = sum(r["code"] != 1 for v in states.values() for r in v)
        D = [SIGNS[j] * (M[j] - (M[j - 1] + M[j + 1]) / 2) for j in (1, 2, 3)]
        g = np.array(D) / (2 * A)
        table.setdefault((m, A), {})[case] = float(np.nanmean(g))
        p(f"  m{m} {z} A {A:3d}: gain {np.nanmean(g):+.4f} (each {np.round(g, 4).tolist()}) "
          f"even {np.nanmean([M[0], M[2], M[4]]) / 2 + np.nanmean([M[1], M[3]]) / 2:+6.1f} nm n_spots {ns} errors {bad}")
cases = list(res["cases"])
p("\ngain vs threshold (same frames): rows (mode, A), columns cases")
p("            " + "  ".join(f"{c:>10s}" for c in cases))
for key in sorted(table):
    p(f"  m{key[0]} A {key[1]:3d} " + "  ".join(f"{table[key].get(c, np.nan):+10.4f}" for c in cases))
(OUT / f"{f.stem}_gain.out").write_text("\n".join(log) + "\n")
