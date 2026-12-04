# -*- coding: utf-8 -*-
"""Which Zernike terms remain after the loop (linear MC), per channel/plane.

usage: python scripts/mc_residual.py bench.yaml out/prefix profile turn_fraction
"""
import sys
import numpy as np
from relay_align.montecarlo import LinearBench, draw_errors, run_loop
from scripts.run_mc import setup, sigma_fn

bench, J, names, dofs, nominal, spec, J_sub = setup(sys.argv[1], sys.argv[2], sys.argv[4])
spec.max_iter = 20
rng = np.random.default_rng(5)
lb = LinearBench(J, names, dofs, nominal)
keys = [f"LO.{p}.Z{j}" for p in ("trapped", "final") for j in range(4, 12)]
out = []
for _ in range(500):
    e = draw_errors(dofs, sigma_fn(bench, sys.argv[3]), rng); lb.set_errors(e)
    t = run_loop(spec, J_sub, nominal, lb.apply, lb.measure, rng, e)
    out.append([t.history[-1][k] for k in keys])
rms = np.sqrt(np.mean(np.array(out) ** 2, 0))
for k, v in zip(keys, rms):
    print(f"{k:16s} rms over trials {v:7.1f} nm")
