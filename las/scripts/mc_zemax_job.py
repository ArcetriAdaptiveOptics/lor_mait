# -*- coding: utf-8 -*-
"""Worker job: Monte Carlo of the alignment loop with Zemax as the bench.

Executed by scripts/zemax_worker.py (globals: oss, zp, ctx). The loop only
knows the saved linear matrix; Zemax plays the real, nonlinear bench.
Settings come from ctx["mc"] = {"n": .., "seed": .., "turn_fraction": ..}.
"""

import importlib
import json
import sys
import tempfile
from pathlib import Path

import numpy as np

ROOT = Path(__import__("os").environ.get("LOR_MAIT_ROOT", r"C:\Users\labot\git\lor_mait"))  # exec()d by zemax_worker, no __file__; was H:\My Drive\git\relay_align
sys.path.insert(0, str(ROOT))
import relay_align.montecarlo as mc  # noqa: E402
import relay_align.observables as ob  # noqa: E402
import relay_align.zmodel as zm  # noqa: E402
import scripts.run_mc as rm  # noqa: E402

for mod in (mc, ob, zm, rm):
    importlib.reload(mod)

cfg = ctx.get("mc", {"n": 30, "seed": 7, "turn_fraction": 16})  # noqa: F821
PREFIX = cfg.get("prefix", "dsm_las_v1")
bench, J, names, dofs, nominal, spec, J_sub = rm.setup(
    str(ROOT / f"las/calibration/{cfg.get('bench', 'dsm_las_v1')}.yaml"), str(ROOT / f"las/sim/{PREFIX}"),
    cfg["turn_fraction"], cfg.get("alignment", "alignment"))
profile = cfg.get("profile", "placement_sigma")
spec.max_iter = cfg.get("max_iter", spec.max_iter)

BM_KEY = cfg.get("bm_key", "bm")
if BM_KEY not in ctx:  # noqa: F821
    ctx[BM_KEY] = zm.BenchModel(bench, Path(tempfile.mkdtemp(prefix="ra_mc_")), oss)  # noqa: F821
bm = ctx[BM_KEY]  # noqa: F821
channels, planes = list(bench["channels"]), bench["planes"]


class ZemaxBench:
    def __init__(self):
        self.err = {}

    def set_errors(self, err):
        bm.reset()
        self.err = err
        for d, v in err.items():
            el, dof = d.split(".")
            bm.set_dof(el, dof, v)

    def apply(self, comp):
        for d, v in comp.items():
            el, dof = d.split(".")
            bm.set_dof(el, dof, self.err.get(d, 0.0) + v)

    def measure(self):
        return ob.measure(bm, channels, planes)


rng = np.random.default_rng(cfg["seed"])
zb, trials, failed = ZemaxBench(), [], 0
for i in range(cfg["n"]):
    err = mc.draw_errors(dofs, rm.sigma_fn(bench, profile), rng)
    try:
        zb.set_errors(err)
        trials.append(mc.run_loop(spec, J_sub, nominal, zb.apply, zb.measure, rng, err))
    except Exception as e:  # rays lost for a large misalignment
        failed += 1
        print(f"trial {i}: failed ({type(e).__name__})")
bm.reset()
a = rm.summarize(trials, f"ZEMAX bench, tilt step 1/{cfg['turn_fraction']} turn, {profile}")
print(f"failed trials: {failed}")
tag = f"t{cfg['turn_fraction']}" + ("" if profile == "placement_sigma" else "_" + profile.split("_")[-1])
tag += "" if cfg.get("alignment", "alignment") == "alignment" else "_" + cfg["alignment"].split("_")[-1]
np.save(ROOT / f"las/sim/{PREFIX}.mc_zemax_{tag}.npy", a)
json.dump([{"errors": t.errors, "iterations": t.iterations, "converged": t.converged,
            "history": t.history} for t in trials],
          open(ROOT / f"las/sim/{PREFIX}.mc_zemax_{tag}.json", "w"))
