# -*- coding: utf-8 -*-
"""Worker job: LO final-focus positions for the camera-stage verification.

Reference plane = LO focus of the lab alignment configuration (632.8 nm, no
field lens) = design image plane - 65.76 mm. Positive = further downstream.
"""
import sys
import tempfile
from pathlib import Path

import yaml

ROOT = Path(__import__("os").environ.get("LOR_MAIT_ROOT", r"C:\Users\labot\git\lor_mait"))  # exec()d by zemax_worker, no __file__; was H:\My Drive\git\relay_align
sys.path.insert(0, str(ROOT))
import relay_align.zmodel as zm  # noqa: E402

T = zp.constants.Editors.MFE.MeritOperandType  # noqa: F821
REF_SHIFT = -65.76          # alignment final plane relative to the design image plane


def focus(m, wave, py):
    o, img = m.oss, m.surface_index("IMAGE")
    g = lambda n: o.MFE.GetOperandValue(getattr(T, n), img, wave, 0, 0, 0, py, 0, 0)
    return -g("REAY") * g("REAC") / g("REAB")


def rms_focus(m, wave):
    """Best focus (min RMS) from Z4: dz = -Z4*16*sqrt(3)*N^2 (N from WFNO)."""
    z, _ = m.zernike(m.surface_index("IMAGE"), wave)
    n = m.oss.MFE.GetOperandValue(getattr(T, "WFNO"), 0, 0, 0, 0, 0, 0, 0, 0)
    return z[4] * 1e-6 * 16 * 3 ** 0.5 * n ** 2, n


work = Path(tempfile.mkdtemp(prefix="ra_focus_"))
cases = [("632.8 nm, no field lens", {"wavelength_um": 0.6328, "air_surfaces": ["EW dummy"]}),
         ("632.8 nm, field lens", {"wavelength_um": 0.6328}),
         ("1490 nm, field lens", {"wavelength_um": 1.49}),
         ("1500 nm, field lens", {"wavelength_um": 1.50}),
         ("1510 nm, field lens", {"wavelength_um": 1.51})]
for label, var in cases:
    b = yaml.safe_load(open(ROOT / "las/calibration/dsm_las_v1.yaml", encoding="utf-8"))
    b["variant"] = var
    m = zm.RelayModel(b, work / label.replace(" ", "_").replace(",", ""), oss, wrap=False)  # noqa: F821
    w = m.set_channel("LO")
    marg = focus(m, w, 1.0) - REF_SHIFT
    par = focus(m, w, 0.05) - REF_SHIFT
    dz, n = rms_focus(m, w)
    print(f"{label:24s} marginal {marg:+8.3f} mm  paraxial {par:+8.3f} mm  "
          f"F/{n:.2f}  (Z4 best-focus estimate {dz:+.3f} mm from design plane)")
    if var["wavelength_um"] < 1.0:
        # what the SHS sees with its relay lens centred on the marginal focus
        var2 = dict(var, thickness_delta_mm={"POM center": REF_SHIFT + marg})
        b["variant"] = var2
        m2 = zm.RelayModel(b, work / (label.replace(" ", "_").replace(",", "") + "_f"), oss,  # noqa: F821
                           wrap=False)
        w2 = m2.set_channel("LO")
        z, rms = m2.zernike(m2.surface_index("IMAGE"), w2)
        print("    SHS at that plane: RMS %.1f nm, " % rms +
              ", ".join(f"Z{j} {z[j]:+.1f}" for j in range(4, 12)))
