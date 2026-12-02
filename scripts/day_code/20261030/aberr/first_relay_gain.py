"""How much can be gained by aligning the first relay (fiber, OAP1, DM tilt) instead of correcting with the DM.

Own computation (log 20261030 §6). Inputs:
- the DM correction C_gc - membrane flat (bench/flat_gc_20261029.fits - bench/flatPosition.fits), projected on the
  BAX699 KL basis and turned into SHS wavefront with the 29 Oct interaction matrix (data/20261029/aberr/
  kl_im_shs_20261029, nm WF per um KL); Noll Zernikes fitted on the SHS lenslet grid (aberr_bench.fit_zernikes);
- the 30 Oct A/B/A SR (measure_130328): Marechal split of the correction between before / after the first focus;
- the OpticStudio sensitivity matrix of the current bench (data/20261029/zemax/sens_now.npz, nm of Z per mm / rad).
Caveat: the orientation of the SHS axes in the Zemax frame is not calibrated, so Z5 / Z6 of the SHS may map to
Z5 / Z6 of the model with a sign or a 45 deg swap: the moves below are magnitudes per degree of freedom, to be
checked on the bench with small A/B steps.
Usage (from relay_align/): python data/20261030/aberr/first_relay_gain.py
"""
import json
import sys
from pathlib import Path

import numpy as np
from astropy.io import fits

H = Path(__file__).resolve().parent; R = H.parents[2]; sys.path.insert(0, str(H))
from aberr_bench import fit_zernikes  # noqa: E402

K = fits.getdata(R / "bench/KL_20261015/KLCmd_1um.fits").astype(float); P = np.linalg.pinv(K.T)
fz = np.asarray(fits.getdata(R / "bench/flatPosition.fits"), float).ravel()
gc = np.asarray(fits.getdata(R / "bench/flat_gc_20261029.fits"), float).ravel()
IMD = R / "data/20261029/aberr/kl_im_shs_20261029"
im = fits.getdata(IMD / "im.fits").astype(float); mask = fits.getdata(IMD / "mask.fits").astype(bool)
modes = np.array(json.loads((IMD / "meta.json").read_text())["modes"])
alpha = P @ (gc - fz)
keep = ~np.isin(modes, [0, 1])                              # tip/tilt: pointing, not aberration
wf = im[:, keep] @ alpha[modes][keep]                       # nm WF on the SHS mask
m = np.full(mask.shape, np.nan); m[mask] = wf
z, res, _ = fit_zernikes(m, 15)
print("DM correction C_gc - membrane flat, as SHS wavefront (nm RMS, Noll, own fit):")
print("  " + ", ".join(f"{k} {v:+.0f}" for k, v in z.items() if 4 <= int(k[1:]) <= 15), f"| residual {res:.0f} nm")
ast = float(np.hypot(z["Z5"], z["Z6"])); coma = float(np.hypot(z["Z7"], z["Z8"]))
print(f"  astigmatism |Z5,Z6| {ast:.0f} nm, coma |Z7,Z8| {coma:.0f} nm, Z11 {z['Z11']:+.0f} nm")

# Marechal split from the A/B/A (own SR model): WF removed at each focus
res_ = json.loads((H / "measure_130328/result.json").read_text())["results"]
lam = 632.8


def sig(sr):
    return np.sqrt(-np.log(sr)) * lam / (2 * np.pi)


for cam in ("alv", "gc"):
    a = np.mean([res_[l][cam]["SR"] for l in res_ if l.startswith("fz")]); b = np.mean([res_[l][cam]["SR"] for l in res_ if l.startswith("gc")])
    print(f"{cam}: SR {a:.3f} -> {b:.3f}, sigma {sig(a):.0f} -> {sig(b):.0f} nm, removed sqrt(d sigma^2) = {np.sqrt(sig(a) ** 2 - sig(b) ** 2):.0f} nm")

# OpticStudio sensitivities of the trapped (first focus) Z5 / Z6 and spot position
d = np.load(R / "data/20261029/zemax/sens_now.npz", allow_pickle=True)
J, names, dofs = d["J"], [str(n) for n in d["names"]], [str(x) for x in d["dofs"]]
row = {n: i for i, n in enumerate(names)}
print("\nOpticStudio (19.2 mm stop), first focus: astigmatism and spot shift per unit move")
out = {"dm_correction_zernike_nm": z, "astig_nm": ast, "coma_nm": coma, "per_dof": {}}
for dof in ("fiber_LO.x", "fiber_LO.y", "OAP1.x", "OAP1.y", "OAP1.rx", "OAP1.ry", "DM.rx", "DM.ry", "OAP2.rx", "OAP2.ry"):
    j = dofs.index(dof); unit, s = ("mm", 1.0) if dof.endswith((".x", ".y")) else ("mrad", 1e-3)
    a5, a6 = J[row["LO.trapped.Z5"], j] * s, J[row["LO.trapped.Z6"], j] * s
    sx, sy = J[row["LO.trapped.x_um"], j] * s, J[row["LO.trapped.y_um"], j] * s
    ga = float(np.hypot(a5, a6))
    need = 55.0 / ga if ga > 0 else np.inf                 # move giving ~55 nm of astigmatism (A/B/A estimate)
    out["per_dof"][dof] = {"unit": unit, "dZ5_nm": float(a5), "dZ6_nm": float(a6), "spot_um": [float(sx), float(sy)], "move_for_55nm": float(need)}
    print(f"  {dof:11s} per 1 {unit}: Z5 {a5:+7.0f} Z6 {a6:+7.0f} nm | spot ({sx:+7.0f}, {sy:+7.0f}) um | "
          f"55 nm of astigmatism with {need:.3f} {unit} (spot moves {need * np.hypot(sx, sy):.0f} um)")
(H / "first_relay_gain.json").write_text(json.dumps(out, indent=1, default=float))
