"""Astigmatism of the dichroic plate in the REF path: 261020_DMS_LAS_v0.zmx configuration 1 (operator's choice).

Configuration 1 frozen into the LDE (MCE emptied), bench conditions: single wavelength 632.8 nm (HeNe), ray aiming
Real, on-axis field only, EW dummy (LOR entrance window, not on the bench) set to air.
The plate is surface 2 (3 mm, tilted 45 deg by CB 1, beam re-centred by the decentre of CB 4).
Cases: plate as in the file (F_SILICA), plate in N-BK7 (operator), no plate (thickness 0, decentre 0).
Pupil: aperture float by stop size, stop semi-diameter 9.2213 (file) and 9.65 (today's 19.3 mm mask on the flat).
Zernike Standard (Noll, RMS-normalised) at the image (REF focal plane) with ZERN, 64 x 64; nm = waves x 632.8.
Control: configuration 2 (LO, reflection on the dichroic) with the same settings.
Writes zemax_ref_plate_astig.json.
"""
import json
from pathlib import Path

import zospy as zp

FN = r"C:\Users\labot\git\relay_align\references\zemax\261020_DMS_LAS_v0.zmx"
OUT = Path(__file__).resolve().parent / "zemax_ref_plate_astig.json"
WL = 0.6328
TERMS = (4, 5, 6, 7, 8, 11)
zos = zp.ZOS(); oss = zos.connect("standalone")
MT = zp.constants.Editors.MFE.MeritOperandType; MC = zp.constants.Editors.MFE.MeritColumn


def setup(config):
    oss.load(FN)
    lde, mce, sd = oss.LDE, oss.MCE, oss.SystemData
    mce.SetCurrentConfiguration(config); mce.RemoveOperandsAt(1, mce.NumberOfOperands)
    for k in range(lde.NumberOfSurfaces):
        s = lde.GetSurfaceAt(k)
        if s.Comment.strip() == "EW dummy":
            s.Material = ""
    sd.RayAiming.RayAiming = zp.constants.SystemData.RayAimingMethod.Real
    while sd.Wavelengths.NumberOfWavelengths > 1:
        sd.Wavelengths.RemoveWavelength(sd.Wavelengths.NumberOfWavelengths)
    sd.Wavelengths.GetWavelength(1).Wavelength = WL; sd.Wavelengths.GetWavelength(1).Weight = 1.0
    while sd.Fields.NumberOfFields > 1:
        sd.Fields.RemoveField(sd.Fields.NumberOfFields)
    return lde, sd


def set_pupil(lde, semi):
    """Float by stop size: the pupil is the semi-diameter of the stop surface."""
    st = lde.GetSurfaceAt(lde.StopSurface); st.SemiDiameter = semi
    return lde.StopSurface, st.Comment, st.SemiDiameter


def zernikes():
    mfe = oss.MFE; mfe.RemoveOperandsAt(1, mfe.NumberOfOperands)
    ops = {}
    for t in TERMS:
        o = mfe.AddOperand(); o.ChangeType(MT.ZERN)
        o.GetOperandCell(MC.Param1).IntegerValue = t        # term (Noll)
        o.GetOperandCell(MC.Param2).IntegerValue = 1        # wavelength
        o.GetOperandCell(MC.Param3).IntegerValue = 2        # sampling 64 x 64
        o.GetOperandCell(MC.Param4).IntegerValue = 1        # field
        o.GetOperandCell(MC.Param5).IntegerValue = 1        # Zernike Standard
        ops[t] = o
    mfe.CalculateMeritFunction()
    return {f"Z{t}": o.Value * WL * 1000 for t, o in ops.items()}


res = {"file": FN, "wavelength_um": WL, "note": "Noll RMS nm, Zemax sign and local image axes", "cases": []}
for semi in (9.2213449082, 9.65):
    for case in ("F_SILICA (file)", "N-BK7", "no plate"):
        lde, sd = setup(1)
        stop = set_pupil(lde, semi)
        plate, cb4 = lde.GetSurfaceAt(2), lde.GetSurfaceAt(4)
        info = {"stop": stop, "plate_material_file": plate.Material, "plate_thickness_file": plate.Thickness,
                "cb4_decenter_y_file": cb4.GetSurfaceCell(zp.constants.Editors.LDE.SurfaceColumn.Par2).DoubleValue}
        if case == "N-BK7":
            plate.Material = "N-BK7"
        elif case == "no plate":
            plate.Material = ""; plate.Thickness = 0.0
            cb4.GetSurfaceCell(zp.constants.Editors.LDE.SurfaceColumn.Par2).DoubleValue = 0.0
        z = zernikes()
        res["cases"].append({"config": 1, "stop_semi_diameter": semi, "case": case, **info, "zernike_nm": z})
        print(f"conf 1 semi {semi:.3f} {case:16s}", {k: round(v, 1) for k, v in z.items()}, info)
    lde, sd = setup(2); set_pupil(lde, semi)
    z = zernikes()
    res["cases"].append({"config": 2, "stop_semi_diameter": semi, "case": "LO control (reflection)", "zernike_nm": z})
    print(f"conf 2 semi {semi:.3f} LO control      ", {k: round(v, 1) for k, v in z.items()})
OUT.write_text(json.dumps(res, indent=1))
