# -*- coding: utf-8 -*-
"""Worker job: lab alignment configuration (HeNe, no field lens, 50/50 plate).

Builds the variant model, checks nominal values, finds the final-focus shift
with respect to the design configuration and computes the sensitivity matrix.
Executed by scripts/zemax_worker.py (globals: oss, zp, ctx).
"""

import importlib
import json
import sys
import tempfile
from pathlib import Path

import numpy as np
import yaml

ROOT = Path(__import__("os").environ.get("LOR_MAIT_ROOT", r"C:\Users\labot\git\lor_mait"))  # exec()d by zemax_worker, no __file__; was H:\My Drive\git\relay_align
sys.path.insert(0, str(ROOT))
import relay_align.observables as ob  # noqa: E402
import relay_align.sensitivity as se  # noqa: E402
import relay_align.zmodel as zm  # noqa: E402

for mod in (zm, ob, se):
    importlib.reload(mod)

T = zp.constants.Editors.MFE.MeritOperandType  # noqa: F821


def focus_shift(model, wave):
    """Longitudinal distance [mm] from the image surface to the marginal focus."""
    o = model.oss
    img = model.surface_index("IMAGE")
    g = lambda name: o.MFE.GetOperandValue(getattr(T, name), img, wave, 0, 0, 0, 1, 0, 0)
    return -g("REAY") * g("REAC") / g("REAB")


work = Path(tempfile.mkdtemp(prefix="ra_align_"))
design = yaml.safe_load(open(ROOT / "las/calibration/dsm_las_v1.yaml", encoding="utf-8"))
align = yaml.safe_load(open(ROOT / "las/calibration/dsm_las_v1_align.yaml", encoding="utf-8"))

# focus of the design and of the alignment configuration (unwrapped models)
for tag, b in (("design", design), ("align", align)):
    m = zm.RelayModel(b, work / f"raw_{tag}", oss, wrap=False)  # noqa: F821
    for ch in b["channels"]:
        w = m.set_channel(ch)
        z, rms = m.zernike(m.surface_index("IMAGE"), w)
        print(f"{tag:6s} {ch:3s} focus shift {focus_shift(m, w):+8.3f} mm  "
              f"RMS {rms:6.1f} nm  Z4 {z[4]:8.1f}  Z6 {z[6]:8.1f}  Z11 {z[11]:6.1f}")

bm = zm.BenchModel(align, work / "bm", oss)  # noqa: F821
ctx["bm_align"] = bm  # noqa: F821
channels, planes = list(align["channels"]), align["planes"]
nominal = ob.measure(bm, channels, planes)
for k in ("LO.trapped.Z4", "LO.trapped.Z6", "LO.final.Z4", "LO.final.Z5", "LO.final.Z6",
          "LO.final.Z7", "LO.final.Z8", "LO.final.rms_nm", "REF.final.Z6", "REF.final.rms_nm",
          "REF.trapped.Z4"):
    print(f"nominal {k:18s} {nominal[k]:9.2f}")

# beam on the holed flat: radius and obscuration, for the SHS pupil-map tolerance
full = bm.models["full"]
w = full.set_channel("LO")
fold = full.surface_index("FOLD M")
gy = lambda py: full.oss.MFE.GetOperandValue(getattr(T, "REAY"), fold, w, 0, 0, 0, py, 0, 0)
r_beam = abs(gy(1.0) - gy(-1.0)) / 2
print(f"beam on holed flat: radius {r_beam:.2f} mm (local y), hole radius 2.5 mm, "
      f"obscuration {2.5 / r_beam:.3f}")
ctx["r_fold"] = r_beam  # noqa: F821
names = ob.observable_names(channels, planes)
dofs = se.dof_list(align)
steps = [se.step_for(d, align) for _, d in dofs]
J = se.jacobian(bm.set_dof, lambda: ob.measure(bm, channels, planes), dofs, steps, names)
np.savez(ROOT / "las/sim/dsm_las_v1_align.npz", J=J, names=np.array(names),
         dofs=np.array([f"{e}.{d}" for e, d in dofs]))
json.dump(nominal, open(ROOT / "las/sim/dsm_las_v1_align.nominal.json", "w"), indent=1)
Jd = np.load(ROOT / "las/sim/dsm_las_v1.npz")["J"]
diff = np.abs(J - Jd) / (np.abs(Jd) + 1e-3)
worst = np.unravel_index(np.argmax(np.where(np.abs(Jd) > 0.05 * np.abs(Jd).max(axis=1, keepdims=True), diff, 0)), J.shape)
print("J align saved", J.shape, "; largest relative change vs design:",
      names[worst[0]], dofs[worst[1]], f"{diff[worst]:.2f}")
