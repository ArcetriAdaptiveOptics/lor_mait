"""Stroke of the DM commands of 29 Oct relative to the Fizeau flat (bench/flatPosition.fits), in the BAX699 KL basis
(bench/KL_20261015/KLCmd_1um.fits, 1 um RMS surface per mode, IMCube in metres) and as SHS wavefront through the
29 Oct IM (data/20261029/aberr/kl_im_shs_20261029: 26 KL modes, nm WF per um KL). Own computation.
usage (from relay_align/): python data/20261029/aberr/stroke_kl.py"""
import json
from pathlib import Path
import numpy as np
from astropy.io import fits
H = Path(__file__).resolve().parent; R = H.parents[2]
K = fits.getdata(R / "bench/KL_20261015/KLCmd_1um.fits").astype(float)
P = np.linalg.pinv(K.T)                                     # command -> KL coefficients [um]
im = fits.getdata(H / "kl_im_shs_20261029/im.fits").astype(float); meta = json.loads((H / "kl_im_shs_20261029/meta.json").read_text())
modes = np.array(meta["modes"])
cmds = {"C_shs": H / "C_shs.fits", "C_gc": H / "C_gc.fits", "C_alv": H / "C_alv.fits", "gc28": R / "data/20261028/dm_sharpness/run_141440/best_cmd.fits",
        "kl20oct": R / "data/20261020/20261020_101158_kl_flatten/20261020_101158_flat_cmd.fits"}
fz = np.asarray(fits.getdata(R / "bench/flatPosition.fits"), float).ravel()
out = {}
for k, p in cmds.items():
    d = np.asarray(fits.getdata(p), float).ravel() - fz
    a = P @ d; res = d - K.T @ a
    wf = im @ a[modes]; wf_nf = im[:, modes != 4] @ a[modes][modes != 4] if 4 in modes else wf
    rec = {"dcmd_rms": float(np.sqrt((d ** 2).mean())), "dcmd_absmax": float(np.abs(d).max()),
           "cmd_absmax": float(np.abs(d + fz).max()), "kl_total_um": float(np.sqrt((a ** 2).sum())),
           "kl_no_ptt_focus_um": float(np.sqrt((np.delete(a, [0, 1, 4]) ** 2).sum())),
           "kl_um": {int(i): round(float(a[i]), 4) for i in np.argsort(-np.abs(a))[:8]},
           "shs_wf_rms_nm_from_IM": float(wf.std()), "shs_wf_rms_nm_no_focus": float((im[:, np.isin(modes, [0, 1, 4], invert=True)] @ a[modes][np.isin(modes, [0, 1, 4], invert=True)]).std()),
           "fraction_outside_basis": float(np.sqrt((res ** 2).mean()) / max(np.sqrt((d ** 2).mean()), 1e-12))}
    out[k] = rec
    print(f"{k:8s} dcmd rms {rec['dcmd_rms']:.4f} max {rec['dcmd_absmax']:.4f} | KL total {rec['kl_total_um']:.3f} um, w/o PTT+focus {rec['kl_no_ptt_focus_um']:.3f} um | "
          f"SHS WF from IM {rec['shs_wf_rms_nm_from_IM']:.0f} nm, w/o PTT+focus {rec['shs_wf_rms_nm_no_focus']:.0f} nm | top KL {rec['kl_um']}")
(H / "stroke_kl.json").write_text(json.dumps(out, indent=1))
