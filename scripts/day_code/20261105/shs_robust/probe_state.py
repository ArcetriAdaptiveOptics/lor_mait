"""Read-only probe of the live SHSWorks state (5 Nov 2026): version, status, camera, critical .par parameters, PF items.

Nothing is written to SHSWorks. If SHSWorks is in live mode, the commands are blocked: the script stops and says so
(it does not close the live mode). Output: probe_state_<HHMMSS>.json next to this script.
"""
import datetime as dt
import json
import os
import sys
from pathlib import Path

OUT = Path(__file__).resolve().parent; ROOT = OUT.parents[2]; sys.path.insert(0, str(ROOT))
from relay_align.lab.vendor.shsworks_tcpip import ShsClient

CRIT = ["nCCDBits", "nCCDDimX", "nCCDDimY", "dCCDPixelXOriginal", "dMLPitchXOriginal", "dMLFocallengthOriginal",
        "nSFOffset", "nSFSpotThreshold", "nSFSize", "bSFAutoOffset", "bSFAutoThreshold", "bSFAutoSpotSize",
        "bSFDynamicAdaption", "bSFDynamicAdaptionOffset", "dSFIntClipping", "dSFClipSpotsBrightMultiple", "bSFUnwrap",
        "nSFScanArea", "nSFBereich", "bSFMasksUseSpotpositions", "nSFInsideMask", "dSFInsideRelativeFactor",
        "drcSFFrame.top", "drcSFFrame.bottom", "drcSFFrame.left", "drcSFFrame.right",
        "nSFSpotAzimutalCorr", "dSFSpotAzimutalCorrValue", "bSFTiltCorr", "dSFRasterOffsetX", "dSFRasterOffsetY",
        "nATType", "dATKalPosX", "dATKalPosY", "dATSearchRadius", "dSysCorr_X2", "dSysCorr_Y2", "dSysCorr_XY",
        "bHotPixelCorr", "nTestEquipmentType", "dTestEquipmentApplyFactor", "dRECScaleX", "dRECScaleY", "dRECScaleZ",
        "nRECType", "nRECRefType", "nRECDegree", "nRECDimWf", "dRECPixelSpacingWf", "bRECLSQExtrapolation",
        "nRECWavefrontType", "bRECBadSpotCorrection", "nRECZernikeType", "nRECZernikeOrder", "nRECZernikeAreaType",
        "bRECCorrTerms0", "bRECCorrTerms1", "bRECCorrTerms2", "bRECCorrTerms3", "bSanityCheck", "bSaveLastDataBIG",
        "bPassFail", "bTCPIPOn", "bTCPIPAddCRC32"]

c = ShsClient(quiet=True); c.connect(); c._sockobj.settimeout(20)
res = {"time": dt.datetime.now().astimezone().isoformat(timespec="seconds")}
res["test"] = c.test().strip()
res["version"] = c.get_shsworks_version()
try:
    res["state"] = c._send(c._command_str(55)).strip(); c.jid += 1
except Exception as e:                                   # noqa: BLE001
    res["state"] = f"MID55 failed: {e}"
print("state:", res["state"])
if "Live" in res["state"] or "Workspace" in res["state"]:
    print("SHSWorks is in live/workspace mode: stop it in the GUI first"); sys.exit(1)
res["cam"] = c.get_cam_settings()
res["freerun"] = c.get_shs_freerun_state()
res["par"] = {}
for p in CRIT:
    try:
        res["par"][p] = c.get_par(p)
    except Exception as e:                               # noqa: BLE001
        res["par"][p] = f"ERR {e}"
res["pf_indices"] = c.get_pf_indices()
names = c.get_pf_names()
res["pf_names_active"] = {i: names[i] for i in res["pf_indices"] if i < len(names)}
res["n_pf_items"] = len(names)
res["pf_names_all"] = names
res["zernike_first"], res["zernike_n"] = c.get_first_zernike_index(), c.get_number_of_zernikes()
c.close()
f = OUT / f"probe_state_{dt.datetime.now():%H%M%S}.json"
f.write_text(json.dumps(res, indent=1, default=str))
for k in ("test", "version", "state", "cam", "freerun", "zernike_first", "zernike_n"):
    print(k, "=", res[k])
for k, v in res["par"].items():
    print(f"  {k} = {v}")
print("active PF:", res["pf_names_active"])
print("->", f)
