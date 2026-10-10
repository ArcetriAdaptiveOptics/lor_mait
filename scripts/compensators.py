# -*- coding: utf-8 -*-
"""Conditioning of a chosen compensator set vs a chosen observable set.

usage: python scripts/compensators.py bench.yaml out/prefix "dof1,dof2" "obs1,obs2"
"""

import sys

import numpy as np
import yaml

from relay_align.sensitivity import analyse, resolution
from scripts.analyse import noise_of


def main(bench_file, prefix, dofs_csv, obs_csv):
    bench = yaml.safe_load(open(bench_file, encoding="utf-8"))
    d = np.load(prefix + ".npz")
    J, names, dofs = d["J"], list(d["names"]), list(d["dofs"])
    ci = [dofs.index(x) for x in dofs_csv.split(",")]
    ri = [names.index(x) for x in obs_csv.split(",")]
    res = np.array([resolution(dofs[c].split(".")[1], bench["elements"][dofs[c].split(".")[0]],
                               bench["mounts"]) for c in ci])
    noise = np.array([noise_of(names[r]) for r in ri])
    rep = analyse(J[np.ix_(ri, ci)], res, noise, rel_threshold=0.05)
    print(f"cond={rep.condition:.3g}  singular=", np.array2string(rep.singular, precision=3))
    for w in range(len(rep.singular)):
        v = rep.modes[:, w]
        print(f"  mode {w} s={rep.singular[w]:.3g}: " +
              ", ".join(f"{dofs[c]} {x:+.2f}" for c, x in zip(ci, v) if abs(x) > 0.15))


if __name__ == "__main__":
    main(*sys.argv[1:5])
