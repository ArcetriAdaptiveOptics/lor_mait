# -*- coding: utf-8 -*-
"""Zernike sensitivities (nm per resolution step) of every DoF, one channel.

usage: python scripts/zernike_table.py bench/dsm_las_v1.yaml out/dsm_las_v1 [LO]
"""

import sys

import numpy as np
import yaml

from relay_align.sensitivity import resolution

ZS = (4, 5, 6, 7, 8)


def main(bench_file: str, prefix: str, channel: str = "LO") -> None:
    bench = yaml.safe_load(open(bench_file, encoding="utf-8"))
    d = np.load(prefix + ".npz")
    J, names, dofs = d["J"], list(d["names"]), list(d["dofs"])
    res = [resolution(x.split(".")[1], bench["elements"][x.split(".")[0]], bench["mounts"])
           for x in dofs]
    hdr = " ".join(f"Z{j:<6d}" for j in ZS)
    print(f"{channel}: nm per step (10 um or 1/16 turn); spot shift in um")
    print(f"{'dof':14s} {'step':>9s} | trapped {hdr} spot | final   {hdr} spot")
    for k, x in enumerate(dofs):
        cells = []
        for pl in ("trapped", "final"):
            z = [J[names.index(f"{channel}.{pl}.Z{j}"), k] * res[k] for j in ZS]
            sx = J[names.index(f"{channel}.{pl}.x_um"), k] * res[k]
            sy = J[names.index(f"{channel}.{pl}.y_um"), k] * res[k]
            cells.append(" ".join(f"{v:7.2f}" for v in z) + f" {np.hypot(sx, sy):7.1f}")
        print(f"{x:14s} {res[k]:9.2e} |         {cells[0]} |         {cells[1]}")


if __name__ == "__main__":
    main(*sys.argv[1:4])
