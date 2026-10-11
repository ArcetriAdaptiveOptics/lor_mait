# -*- coding: utf-8 -*-
"""Diagnostics of the alignment loop: per-target residuals and step sizes."""
import sys
import numpy as np
from relay_align.montecarlo import LinearBench, draw_errors, run_loop, target_value
from scripts.run_mc import setup, sigma_fn

bench, J, names, dofs, nominal, spec, J_sub = setup(sys.argv[1], sys.argv[2])
print("effect of ONE step of each compensator on each target (target units):")
print(" " * 14 + "".join(f"{t.split('.',1)[1][:12]:>13s}" for t in spec.targets))
for k, c in enumerate(spec.compensators):
    print(f"{c:14s}" + "".join(f"{v:13.3f}" for v in J_sub[:, k] * spec.resolution[k]))
print("tolerance     " + "".join(f"{v:13.3f}" for v in spec.tolerance))
rng = np.random.default_rng(2)
lb = LinearBench(J, names, dofs, nominal)
fin = []
for _ in range(300):
    e = draw_errors(dofs, sigma_fn(bench), rng); lb.set_errors(e)
    t = run_loop(spec, J_sub, nominal, lb.apply, lb.measure, rng, e)
    fin.append([target_value(t.history[-1], x) - target_value(nominal, x) for x in spec.targets])
fin = np.abs(np.array(fin))
print("median |residual|" + "".join(f"{v:13.3f}" for v in np.median(fin, 0)))
print("frac out of tol " + "".join(f"{v:13.2f}" for v in np.mean(fin > spec.tolerance, 0)))
