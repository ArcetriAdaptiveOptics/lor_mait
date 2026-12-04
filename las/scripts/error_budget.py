# -*- coding: utf-8 -*-
"""Linear error budget: contribution of each DoF placement error to chosen terms.

usage: python scripts/error_budget.py bench.yaml out/prefix profile "obs1,obs2"
"""
import sys
import numpy as np
from scripts.run_mc import setup, sigma_fn

bench, J, names, dofs, nominal, spec, J_sub = setup(sys.argv[1], sys.argv[2])
sig = sigma_fn(bench, sys.argv[3])
obs = sys.argv[4].split(",")
rows = [names.index(o) for o in obs]
contrib = [(np.sqrt(sum((J[r, k] * sig(d)) ** 2 for r in rows)), d) for k, d in enumerate(dofs)]
for v, d in sorted(contrib, reverse=True)[:10]:
    print(f"{d:16s} sigma={sig(d):8.4f}  -> {v:7.1f} (rss over {', '.join(obs)})")
