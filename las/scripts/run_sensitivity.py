# -*- coding: utf-8 -*-
"""Computes the sensitivity matrix of a bench and saves it to an .npz file.

usage: python scripts/run_sensitivity.py bench/dsm_las_v1.yaml out/dsm_las_v1 [--smoke]

--smoke: nominal measurement only (raw + wrapped model), no Jacobian.
"""

import json
import sys
import tempfile
from pathlib import Path

import numpy as np
import yaml

from relay_align.observables import measure, observable_names
from relay_align.sensitivity import dof_list, jacobian, step_for
from relay_align.zmodel import RelayModel, open_session


def main(bench_file: str, out_prefix: str, smoke: bool = False) -> None:
    bench = yaml.safe_load(open(bench_file, encoding="utf-8"))
    channels, planes = list(bench["channels"]), bench["planes"]
    work = Path(tempfile.mkdtemp(prefix="relay_align_"))

    zos, oss = open_session()          # the only licence request of the run
    try:
        J, nominal, names, dofs = _compute(bench, work, oss, channels, planes, smoke)
    finally:
        zos.disconnect()
    if J is not None:
        _save(out_prefix, J, nominal, names, dofs)


def _compute(bench, work, oss, channels, planes, smoke):
    raw = RelayModel(bench, work / "raw", oss, wrap=False)
    nominal_raw = measure(raw, channels, planes)

    model = RelayModel(bench, work / "wrapped", oss)
    nominal = measure(model, channels, planes)
    drift = {k: nominal[k] - nominal_raw[k] for k in nominal_raw}
    worst = max(drift, key=lambda k: abs(drift[k]))
    print(f"wrap check: worst difference {worst} = {drift[worst]:.3g}")

    if smoke:
        for k, v in sorted(nominal.items()):
            print(f"  {k:24s} {v:12.4f}")
        return None, nominal, [], []
    names = observable_names(channels, planes)
    dofs = dof_list(bench)
    steps = [step_for(d, bench) for _, d in dofs]
    J = jacobian(model.set_dof, lambda: measure(model, channels, planes),
                 dofs, steps, names)
    return J, nominal, names, dofs


def _save(out_prefix, J, nominal, names, dofs):
    out = Path(out_prefix)
    out.parent.mkdir(parents=True, exist_ok=True)
    np.savez(out.with_suffix(".npz"), J=J, names=np.array(names),
             dofs=np.array([f"{e}.{d}" for e, d in dofs]))
    json.dump(nominal, open(out.with_suffix(".nominal.json"), "w"), indent=1)
    print(f"saved {out.with_suffix('.npz')}  J shape {J.shape}")


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2], smoke="--smoke" in sys.argv)
