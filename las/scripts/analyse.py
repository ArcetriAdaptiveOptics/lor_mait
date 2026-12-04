# -*- coding: utf-8 -*-
"""Stage-by-stage conditioning analysis of a saved sensitivity matrix.

usage: python scripts/analyse.py bench/dsm_las_v1.yaml out/dsm_las_v1
"""

import fnmatch
import sys

import numpy as np
import yaml

from relay_align.sensitivity import analyse, resolution

# Measurement noise of each observable family (one "measurable step").
NOISE = {"Z": 5.0, "trapped.x_um": 1.0, "trapped.y_um": 1.0,
         "final.x_um": 2.0, "final.y_um": 2.0, "mrad": 0.1, "_mm": 0.02}

# Stages: (title, DoF patterns, observable patterns)
STAGES = [
    ("1 input bench, LO at trapped focus",
     ["fiber_LO.*", "OAP1.*", "DM.*", "OAP2.*"],
     ["LO.trapped.*", "LO.DM.*"]),
    ("2 REF vs LO co-alignment at trapped focus",
     ["fiber_REF.*"], ["REF.trapped.Z4", "REF.trapped.x_um", "REF.trapped.y_um"]),
    ("3 relay: sphere, holed flat fixed",
     ["SPHERE.*"], ["LO.final.*", "LO.HOLE.*"]),
    ("all DoF, all observables", ["*"], ["*"]),
]


def noise_of(name: str) -> float:
    if ".Z" in name:
        return NOISE["Z"]
    for key in ("trapped.x_um", "trapped.y_um", "final.x_um", "final.y_um", "mrad", "_mm"):
        if name.endswith(key):
            return NOISE[key]
    raise KeyError(name)


def pick(items, patterns):
    return [i for i, s in enumerate(items) if any(fnmatch.fnmatch(s, p) for p in patterns)]


def main(bench_file: str, prefix: str) -> None:
    bench = yaml.safe_load(open(bench_file, encoding="utf-8"))
    data = np.load(prefix + ".npz")
    J, names, dofs = data["J"], list(data["names"]), list(data["dofs"])
    res = np.array([resolution(d.split(".")[1], bench["elements"][d.split(".")[0]],
                               bench["mounts"]) for d in dofs])
    noise = np.array([noise_of(n) for n in names])

    print("== sensitivity per resolution step (in noise units), top 3 observables")
    for k, d in enumerate(dofs):
        col = J[:, k] * res[k] / noise
        top = np.argsort(-np.abs(col))[:3]
        print(f"{d:16s} step={res[k]:.2e}  " +
              "  ".join(f"{names[i]}={col[i]:+.2f}" for i in top))

    for title, dpat, opat in STAGES:
        ci, ri = pick(dofs, dpat), pick(names, opat)
        rep = analyse(J[np.ix_(ri, ci)], res[ci], noise[ri], rel_threshold=0.05)
        print(f"\n== stage {title}: {len(ri)} obs x {len(ci)} DoF, cond={rep.condition:.3g}")
        print("singular values:", np.array2string(rep.singular, precision=3))
        for w in rep.weak:
            v = rep.modes[:, w]
            comp = sorted(zip(np.abs(v), [dofs[c] for c in ci], v), reverse=True)[:4]
            print(f"  weak mode {w} (s={rep.singular[w]:.3g}): " +
                  ", ".join(f"{n} {x:+.2f}" for _, n, x in comp))


if __name__ == "__main__":
    main(*sys.argv[1:3])
