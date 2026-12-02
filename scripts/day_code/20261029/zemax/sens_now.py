"""Sensitivity (Jacobian) matrix of the CURRENT bench model (29 Oct 2026), LO channel.

Same machinery as scripts/align_config_job.py / scripts/run_sensitivity.py (relay_align.zmodel.BenchModel,
relay_align.observables.measure, relay_align.sensitivity.jacobian, central differences 0.01 mm / 1e-4 rad), on the
prepared copy written by prep_now_model.py and described by dsm_las_now_<TAG>.yaml.

usage (from relay_align/): python data/20261029/zemax/sens_now.py TAG
Writes sens_now_<TAG>.npz (J, names, dofs, nominal_names, nominal_values, lin_*) and sens_now_<TAG>.json next to itself.
"""
import json
import sys
import tempfile
from pathlib import Path

import numpy as np
import yaml

OUT = Path(__file__).resolve().parent; ROOT = OUT.parents[2]
sys.path.insert(0, str(ROOT))
import relay_align.observables as ob  # noqa: E402
import relay_align.sensitivity as se  # noqa: E402
import relay_align.zmodel as zm  # noqa: E402

TAG = sys.argv[1]
bench = yaml.safe_load(open(OUT / f"dsm_las_now_{TAG}.yaml", encoding="utf-8"))
channels, planes = list(bench["channels"]), bench["planes"]
work = Path(tempfile.mkdtemp(prefix="ra_now_"))
LIN_DOFS = [("fiber_LO", "z"), ("OAP2", "rx"), ("SPHERE", "x"), ("OAP1", "ry")]


class _Raw:
    """BenchModel look-alike made of unwrapped models (wrap check)."""

    def __init__(self, oss):
        self.bench = bench
        self.models = {"full": zm.RelayModel(bench, work / "raw_full", oss, wrap=False)}
        self.models["trapped"] = zm.RelayModel(bench, work / "raw_trapped", oss.ZOS.create_new_system(), wrap=False,
                                               truncate_at="trapped")

    model_for = zm.BenchModel.model_for


zos, oss = zm.open_session()
try:
    raw = _Raw(oss)
    nominal_raw = ob.measure(raw, channels, planes)
    bm = zm.BenchModel(bench, work / "bm", oss)
    nominal = ob.measure(bm, channels, planes)
    drift = {k: nominal[k] - nominal_raw[k] for k in nominal_raw}
    worst = max(drift, key=lambda k: abs(drift[k]))
    print(f"wrap check: worst difference {worst} = {drift[worst]:.3g}")
    for k in sorted(nominal):
        print(f"  nominal {k:24s} {nominal[k]:12.4f}")
    # sanity: F/# of the wrapped full model
    T = zm._mfe()
    full = bm.models["full"]
    print("WFNO wrapped full model:", full.oss.MFE.GetOperandValue(T.WFNO, 0, 1, 0, 0, 0, 0, 0, 0))

    names = ob.observable_names(channels, planes)
    dofs = se.dof_list(bench)
    steps = [se.step_for(d, bench) for _, d in dofs]
    meas = lambda: ob.measure(bm, channels, planes)
    J = se.jacobian(bm.set_dof, meas, dofs, steps, names)
    # linearity: same central difference with a 2x step on a few DoF
    lin_idx = [dofs.index(d) for d in LIN_DOFS]
    J2 = se.jacobian(bm.set_dof, meas, LIN_DOFS, [2 * steps[i] for i in lin_idx], names)
    # repeatability: nominal again after all the motions
    bm.reset()
    nominal_end = meas()
    rep = max(abs(nominal_end[k] - nominal[k]) for k in names)
    print(f"nominal repeat after the Jacobian: max |difference| = {rep:.3g}")
finally:
    zos.disconnect()

nk = sorted(nominal)
np.savez(OUT / f"sens_now_{TAG}.npz", J=J, names=np.array(names), dofs=np.array([f"{e}.{d}" for e, d in dofs]),
         steps=np.array(steps), nominal_names=np.array(nk), nominal_values=np.array([nominal[k] for k in nk]),
         lin_dofs=np.array([f"{e}.{d}" for e, d in LIN_DOFS]), J_lin_2x=J2)
json.dump({"model": bench["model"], "units": {"rows": "Z nm (Zernike Standard, RMS-normalised, Zemax sign), x/y um, "
                                                      "l/m mrad, fx/fy mm", "cols": "per mm (x,y,z) or per rad (rx,ry)"},
           "names": names, "dofs": [f"{e}.{d}" for e, d in dofs], "steps": steps, "J": J.tolist(),
           "nominal": nominal, "nominal_raw": nominal_raw, "wrap_check_worst": [worst, drift[worst]],
           "repeat_max_abs": rep,
           "linearity": {f"{e}.{d}": {"J_step": J[:, lin_idx[i]].tolist(), "J_2xstep": J2[:, i].tolist()}
                         for i, (e, d) in enumerate(LIN_DOFS)}},
          open(OUT / f"sens_now_{TAG}.json", "w"), indent=1)
print("saved", OUT / f"sens_now_{TAG}.npz", J.shape)
