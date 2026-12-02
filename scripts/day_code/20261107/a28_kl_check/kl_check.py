"""A-28 prediction 1, 7 Nov 2026 (writing session, stored files only; the bench is off).

Hypothesis under test (log 20261107 §2, written before this analysis): ZernikeCmd and the KL basis are built on the full
valid Fizeau pupil of the DM (IMCube of 15 Oct); the SHS sees a concentric sub-disk of relative radius k of that pupil,
with a common gain c. On 6 Nov (fixed 2.600 mm SHS Zernike mask) k = 0.8235 (radial orders) / 0.833 (coma -> tilt),
c = 1.987. Prediction 1: the KL -> SHS interaction matrices (IM) measured with kl_flatten_shs.py must be reproduced by
the same model, with k scaled to the SHS pupil actually used by the IM.

Data (all stored):
- KL basis bench/KL_20261015/KLCmd_1um.fits (row j = 97-actuator command for 1 um RMS of KL j, IMCube units, full Fizeau
  pupil), built from the IMCube of 15 Oct (C:/Users/labot/Downloads/BAX699_IM_20261015_134515-.../IMCube.fits, same file
  as data/20261107/a28_subpupil/fizeau_pupil.py; per Hadamard mode, converted to zonal with cmd_matrix.fits).
- IM of 29 Oct 15:56 (log 20261029 §5): data/20261029/20261029_155552_kl_flatten/im_pack/ (im.fits 1003 x 26, mask.fits
  256 x 256 lenslet canvas, meta.json: modes, poke_um); HeNe; SHSWorks without a setup file (automatic pupil); the IM
  is ZONAL: SHSWorks wave-front field 42 sampled on the lenslet grid, mask = points valid in 5 frames eroded by one
  lenslet, piston/tip/tilt removed by least squares on the mask, column = (plus - minus) / (2 poke) in nm per um of KL.
- IM of 6 Nov 17:35 (log 20261106 §15): data/20261106/20261106_173408_kl_flatten/im_pack/ (710 points), laser diode,
  same script and pipeline, same day as the k, c estimate (no field lens yet).
- noise of one single-frame map: summary.json before.noise_rms_nm (24.8 nm on 29 Oct, 11.2 nm on 6 Nov); with 2 frames
  per state the column noise per point is sigma1 / (2 poke).

Model: SHS lenslet point (ix, iy) -> Fizeau pupil coordinates (u, v) in units of the Fizeau radius:
  (s, t) = (ix - xc, iy - yc) / R_out  (R_out = outer radius of the IM mask, lenslets; centre from a circle fit)
  (u, v) = Rot(theta) . D . (k_u s, k_v t) + (du, dv),  D = one of the 8 axis flips / transposes
  predicted column = c x [KL map interpolated at (u, v)] with piston/tip/tilt removed on the mask, as the SHS pipeline.
k scaled for each IM: k_IM = k_6Nov x R_out(IM) / 1.300 mm, i.e. the calibration pupil is 1.300 / 0.8235 = 1.579 mm in
radius on the SHS (assumption: same DM -> SHS magnification on 29 Oct and 6 Nov; nothing between the DM and the SHS was
logged as moved; the 4 Nov re-alignment moved the LO fibre only).

usage: python kl_check.py -> kl_check.out, kl_check.json, fig_*.png
"""
import json
import math
import sys
from pathlib import Path

import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from astropy.io import fits
from scipy.ndimage import map_coordinates
from scipy.optimize import least_squares

OUT = Path(__file__).resolve().parent; ROOT = OUT.parents[2]
sys.path.insert(0, str(OUT))
from zernike_tools import noll   # noqa: E402  (copy of data/20261107/a28_subpupil/zernike_tools.py)

IMF = Path(__file__).resolve().parents[3] / "bench" / "IM_20261015_134515" / "IMCube.fits"   # copied from Downloads on 8 Nov 2026 (log 20261108 §3), same SHA-1
PITCH_MM = 0.075                      # SHS lenslet pitch (lab_config devices.shs.lenslet_pitch_mm)
K6, K6_TILT, C6 = 0.8235, 0.8334, 1.987   # 6 Nov, subpupil_fit.out sections 1-2
R_MASK6 = 1.300                       # mm, radius of the 2.600 mm SHSWorks Zernike mask of 6 Nov
CASES = {"29 Oct": ROOT / "data/20261029/20261029_155552_kl_flatten",
         "6 Nov": ROOT / "data/20261106/20261106_173408_kl_flatten"}
log = []


def p(*a):
    s = " ".join(str(x) for x in a); print(s, flush=True); log.append(s)


def dihedral(i, s, t):
    """8 axis operations: i = 4*transpose + 2*flip_y + flip_x applied to (s, t)."""
    if i & 4:
        s, t = t, s
    if i & 2:
        t = -t
    if i & 1:
        s = -s
    return s, t


DNAME = {i: ("T" if i & 4 else "") + ("-y" if i & 2 else "") + ("-x" if i & 1 else "") or "id" for i in range(8)}


def load_fizeau():
    h = fits.open(IMF)
    IMh = h[0].data.astype(float); MK = h[1].data.astype(bool)
    H = fits.getdata(IMF.parent / "cmd_matrix.fits").astype(float)
    IM = IMh @ np.linalg.inv(H)
    valid = ~MK.any(axis=2)
    yy, xx = np.nonzero(valid)
    return IM, valid, xx.mean(), yy.mean(), math.sqrt(valid.sum() / math.pi)


def circle_fit(x, y):
    A = np.column_stack([x, y, np.ones_like(x)]); b = x ** 2 + y ** 2
    (a0, a1, a2), *_ = np.linalg.lstsq(A, b, rcond=None)
    xc, yc = a0 / 2, a1 / 2
    return xc, yc, math.sqrt(a2 + xc ** 2 + yc ** 2)


def load_case(d):
    pk = d / "im_pack"
    im = fits.getdata(pk / "im.fits").astype(float)
    mask = fits.getdata(pk / "mask.fits").astype(bool)
    meta = json.loads((pk / "meta.json").read_text())
    summ = json.loads((d / "summary.json").read_text())
    sig1 = float(summ["before"]["noise_rms_nm"])
    iy, ix = np.nonzero(mask)               # same order as m[mask] in the pipeline (row-major)
    # outer boundary: mask points with a 4-neighbour outside the mask, farther than 60 % of the max radius (not the hole)
    m = np.pad(mask, 1)
    edge = mask & ~(m[:-2, 1:-1] & m[2:, 1:-1] & m[1:-1, :-2] & m[1:-1, 2:])
    ey, ex = np.nonzero(edge)
    r0 = np.hypot(ex - ix.mean(), ey - iy.mean())
    sel = r0 > 0.6 * r0.max()
    xc, yc, rb = circle_fit(ex[sel].astype(float), ey[sel].astype(float))
    R_out = rb + 0.5                        # lenslet centres of the last ring + half a lenslet = edge of the used area
    rr = np.hypot(ix - xc, iy - yc)
    hole_r = rr.min()
    return dict(im=im, mask=mask, ix=ix.astype(float), iy=iy.astype(float), modes=np.array(meta["modes"]),
                poke=np.array(meta["poke_um"]), sig1=sig1, xc=xc, yc=yc, R_out=R_out, rb=rb, hole_r=hole_r,
                n=int(mask.sum()))


class Model:
    def __init__(self, W, valid, cx, cy, R0, case):
        self.W, self.cx, self.cy, self.R0 = W, cx, cy, R0
        self.c_ = case
        s = (case["ix"] - case["xc"]) / case["R_out"]; t = (case["iy"] - case["yc"]) / case["R_out"]
        self.s, self.t = s, t
        P = np.column_stack([np.ones_like(s), case["ix"] - case["ix"].mean(), case["iy"] - case["iy"].mean()])
        self.Pp = P @ np.linalg.pinv(P)
        self.valid = valid.astype(float)

    def shapes(self, ku, kv, theta_deg, du, dv, D):
        s, t = dihedral(D, ku * self.s, kv * self.t)
        a = math.radians(theta_deg)
        u = math.cos(a) * s - math.sin(a) * t + du
        v = math.sin(a) * s + math.cos(a) * t + dv
        px, py = self.cx + self.R0 * u, self.cy + self.R0 * v
        cols = np.column_stack([map_coordinates(self.W[:, :, j], [py, px], order=1, mode="nearest")
                                for j in range(self.W.shape[2])])
        inside = map_coordinates(self.valid, [py, px], order=1) > 0.99
        cols = cols - self.Pp @ cols         # piston / tip / tilt removed on the mask, as the SHS pipeline
        return cols * 1e3, inside            # um of IMCube surface per um of KL -> nm per um (before c)


def rms(v, axis=0):
    return np.sqrt(np.mean(np.asarray(v) ** 2, axis=axis))


def main():
    IM, valid, cx, cy, R0 = load_fizeau()
    KL = fits.getdata(ROOT / "bench/KL_20261015/KLCmd_1um.fits").astype(float)
    res = {}
    figdata = {}
    for name, d in CASES.items():
        C = load_case(d)
        modes = C["modes"]
        W = IM @ (KL[modes].T * 1e6) * 1.0  # (440, 440, nm) map in IMCube units (um) per um of KL; KL rows are per m
        W = W.reshape(IM.shape[0], IM.shape[1], len(modes))
        rms_fiz = np.sqrt(np.mean(W[valid] ** 2, axis=0) - np.mean(W[valid], axis=0) ** 2)
        meas = C["im"]
        sig_col = C["sig1"] / (2 * C["poke"])          # nm per um, per point
        g_meas = rms(meas)
        g_deb = np.sqrt(np.clip(g_meas ** 2 - sig_col ** 2, 0, None))
        R_mm = C["R_out"] * PITCH_MM
        k_pred = K6 * R_mm / R_MASK6; k_pred_t = K6_TILT * R_mm / R_MASK6
        p(f"\n===== {name}: {d.relative_to(ROOT)} =====")
        p(f"IM {meas.shape} (points x KL modes), KL modes {modes.tolist()}")
        p(f"SHS mask: {C['n']} lenslet points, outer edge circle fit centre ({C['xc']:.2f}, {C['yc']:.2f}) lenslets, last-ring radius"
          f" {C['rb']:.2f} -> used-area radius R_out = {C['R_out']:.2f} lenslets = {R_mm:.3f} mm (diameter {2*R_mm:.3f} mm);"
          f" central hole shadow: innermost point at {C['hole_r']:.1f} lenslets")
        p(f"single-frame map noise {C['sig1']:.1f} nm -> column noise per point {sig_col.min():.0f}-{sig_col.max():.0f} nm/um")
        p(f"KL rms on the full Fizeau pupil (piston removed), um per um: {np.round(rms_fiz, 3).tolist()}")
        p(f"predicted k for this IM = k_6Nov x R_out / 1.300 mm = {K6} x {R_mm:.3f} / 1.300 = {k_pred:.4f}"
          f" (with the coma -> tilt k 0.8334: {k_pred_t:.4f}); c = {C6}")
        M = Model(W, valid, cx, cy, R0, C)
        use = modes >= 2                                # KL 0-1 are tip/tilt: removed by the pipeline, noise only
        wcol = 1.0 / sig_col

        # A. no free parameter: concentric, isotropic k_pred, c = C6; RMS gain per mode, all 8 orientations
        gA = []
        for D in range(8):
            sh, ins = M.shapes(k_pred, k_pred, 0.0, 0.0, 0.0, D)
            gA.append(C6 * rms(sh))
        gA = np.array(gA)
        gA_m = gA.mean(0)
        p(f"\nA. Prediction with the 6 Nov parameters, no fit (k = {k_pred:.4f}, c = {C6}, concentric): RMS response per mode,"
          f" nm/um; spread over the 8 axis orientations {np.max(np.ptp(gA, 0) / gA_m)*100:.2f} % max (orientation-free test)")
        p("   mode  poke  meas.rms  noise  meas.debiased  predicted  meas/pred")
        for j, m in enumerate(modes):
            p(f"   KL{m:3d} {C['poke'][j]:.3f} {g_meas[j]:8.0f} {sig_col[j]:6.0f} {g_deb[j]:10.0f} {gA_m[j]:10.0f}   {g_deb[j]/gA_m[j]:.3f}")
        ratA = g_deb[use] / gA_m[use]
        p(f"   KL 2-29 (N = {use.sum()}): meas/pred mean {ratA.mean():.3f}, SD {ratA.std(ddof=1):.3f}, SE {ratA.std(ddof=1)/math.sqrt(use.sum()):.3f},"
          f" range {ratA.min():.3f}-{ratA.max():.3f}")
        # same at k = 1 (calibration pupil = SHS used area) and k from tilt, for discrimination
        for kk, lab in ((1.0, "k = 1 (no sub-pupil)"), (k_pred_t, "k from coma->tilt")):
            sh, _ = M.shapes(kk, kk, 0, 0, 0, 0); g = C6 * rms(sh)
            r_ = g_deb[use] / g[use]
            p(f"   for comparison, {lab}: meas/pred mean {r_.mean():.3f}, SD {r_.std(ddof=1):.3f}")

        # B. orientation: D and theta by weighted LS with k fixed, c linear
        best = None
        grid = []
        for D in range(8):
            for th in np.arange(-12, 12.1, 1.0):
                sh, _ = M.shapes(k_pred, k_pred, th, 0, 0, D)
                a = (sh[:, use] * wcol[use]).ravel(); b = (meas[:, use] * wcol[use]).ravel()
                cc = a @ b / (a @ a); chi = np.sum((b - cc * a) ** 2)
                grid.append((D, th, cc, chi))
                if best is None or chi < best[3]:
                    best = (D, th, cc, chi)
        Db, thb = best[0], best[1]
        per_D = {DNAME[D]: min(g_[3] for g_ in grid if g_[0] == D) for D in range(8)}
        p(f"\nB. Axis orientation (k fixed at {k_pred:.4f}, c fitted, theta -12..12 deg step 1): best D = {DNAME[Db]}, theta = {thb:+.0f} deg,"
          f" c = {best[2]:+.3f}; chi2 of the best theta per D: " + ", ".join(f"{k_}: {v_:.3g}" for k_, v_ in per_D.items()))

        # C. matrix at fixed 6 Nov parameters (sign and orientation from B, theta from B)
        sgn = np.sign(best[2])
        shC, insC = M.shapes(k_pred, k_pred, thb, 0, 0, Db)
        predC = sgn * C6 * shC
        resC = meas - predC
        relC = rms(resC) / g_meas
        noise_rel = sig_col / g_meas
        p(f"\nC. Map-by-map comparison, 6 Nov parameters (k {k_pred:.4f}, c {sgn*C6:+.3f}), orientation {DNAME[Db]} theta {thb:+.0f} deg;"
          f" all mapped points inside the Fizeau pupil: {insC.all()}")
        p("   mode  rms(meas-pred)/rms(meas)  noise floor  LS amplitude meas on pred")
        ampC = np.array([meas[:, j] @ predC[:, j] / (predC[:, j] @ predC[:, j]) for j in range(len(modes))])
        for j, m in enumerate(modes):
            p(f"   KL{m:3d} {relC[j]:8.3f} {noise_rel[j]:10.3f} {ampC[j]:10.3f}")
        sigtot = math.sqrt(np.sum(meas[:, use] ** 2)); restot = math.sqrt(np.sum(resC[:, use] ** 2))
        noisetot = math.sqrt(np.sum((sig_col[use] ** 2) * meas.shape[0]))
        p(f"   KL 2-29 total: residual / signal = {restot/sigtot:.3f}; expected from noise alone {noisetot/sigtot:.3f};"
          f" LS amplitude mean {ampC[use].mean():.3f} SD {ampC[use].std(ddof=1):.3f}")

        # D. free fits
        def fitit(free, x0):
            names = list(free)
            def unpack(x):
                q = dict(c=sgn * C6, ku=k_pred, kv=k_pred, th=thb, du=0.0, dv=0.0)
                q.update(dict(zip(names, x)))
                if "k" in q:
                    q["ku"] = q["kv"] = q["k"]
                return q
            def f(x):
                q = unpack(x)
                sh, _ = M.shapes(q["ku"], q["kv"], q["th"], q["du"], q["dv"], Db)
                return ((meas[:, use] - q["c"] * sh[:, use]) * wcol[use]).ravel()
            r = least_squares(f, x0, x_scale="jac")
            J = r.jac; dof = r.fun.size - len(x0); chi = float(r.fun @ r.fun)
            cov = np.linalg.pinv(J.T @ J) * chi / dof
            q = unpack(r.x)
            return q, dict(zip(names, np.sqrt(np.diag(cov)))), chi, dof
        fits_ = {}
        for lab, free, x0 in (("concentric c, k", ["c", "k"], [sgn * C6, k_pred]),
                              ("c, k, theta, decentre", ["c", "k", "th", "du", "dv"], [sgn * C6, k_pred, thb, 0, 0]),
                              ("c, k_u, k_v, theta, decentre", ["c", "ku", "kv", "th", "du", "dv"], [sgn * C6, k_pred, k_pred, thb, 0, 0])):
            q, e, chi, dof = fitit(free, x0)
            sh, _ = M.shapes(q["ku"], q["kv"], q["th"], q["du"], q["dv"], Db)
            pr = q["c"] * sh
            rel = math.sqrt(np.sum((meas[:, use] - pr[:, use]) ** 2)) / sigtot
            fits_[lab] = dict(q=q, err=e, chi2=chi, dof=dof, rel=rel, pred=pr)
            p(f"\nD. Free fit ({lab}), weights 1/column noise, KL 2-29: chi2/dof = {chi:.0f}/{dof} = {chi/dof:.2f}; residual / signal {rel:.3f}")
            for k_, v_ in q.items():
                if k_ in e or (k_ in ("ku", "kv") and "k" in e):
                    ee = e.get(k_, e.get("k"))
                    p(f"   {k_:3s} = {v_:+.4f} +- {ee:.4f} (SE scaled by sqrt(chi2/dof))")
            if "k" in e:
                p(f"   -> calibration pupil radius on the SHS implied: R_out / k = {R_mm/q['ku']:.3f} mm (6 Nov: 1.300/0.8235 = {R_MASK6/K6:.3f} mm,"
                  f" coma->tilt {R_MASK6/K6_TILT:.3f} mm); c / c_6Nov = {abs(q['c'])/C6:.3f}")
        # k scan with c refitted, concentric, orientation fixed
        ks = np.linspace(0.6, 1.05, 46); kscan = []
        for kk in ks:
            sh, _ = M.shapes(kk, kk, thb, 0, 0, Db)
            a = (sh[:, use] * wcol[use]).ravel(); b = (meas[:, use] * wcol[use]).ravel()
            cc = a @ b / (a @ a); g = C6 * rms(sh)
            kscan.append((kk, cc, np.sum((b - cc * a) ** 2) / (b.size - 1),
                          math.sqrt(np.sum((meas[:, use] - cc * sh[:, use]) ** 2)) / sigtot,
                          np.mean(g_deb[use] / g[use])))
        kscan = np.array(kscan)

        # E. Zernike view: Noll Z2-Z22 fitted on the mask points (unit radius = R_out), measured / predicted (fit 1)
        js = list(range(2, 23))
        rho = np.hypot(M.s, M.t); thz = np.arctan2(M.t, M.s)
        A = np.column_stack([noll(j, rho, thz) for j in js])
        Zm = np.linalg.lstsq(A, meas, rcond=None)[0]; ZpC = np.linalg.lstsq(A, predC, rcond=None)[0]
        Zp1 = np.linalg.lstsq(A, fits_["concentric c, k"]["pred"], rcond=None)[0]
        p(f"\nE. Noll Z2-Z22 on the SHS mask (SHS axes; unit radius R_out): rms over Z4-Z22 and KL 2-29 of (meas - model 6 Nov) / rms(meas)"
          f" = {rms((Zm-ZpC)[2:, use].ravel())/rms(Zm[2:, use].ravel()):.3f}; with the free concentric fit"
          f" {rms((Zm-Zp1)[2:, use].ravel())/rms(Zm[2:, use].ravel()):.3f}")

        res[name] = dict(dir=str(d.relative_to(ROOT)), n_points=C["n"], R_out_lenslets=C["R_out"], R_out_mm=R_mm,
                         centre=[C["xc"], C["yc"]], sig1_nm=C["sig1"], modes=modes.tolist(), poke=C["poke"].tolist(),
                         k_pred=k_pred, k_pred_tilt=k_pred_t, c6=C6, gain_meas=g_meas.tolist(), gain_meas_debiased=g_deb.tolist(),
                         gain_pred_fixed=gA_m.tolist(), ratio_fixed_mean=float(ratA.mean()), ratio_fixed_sd=float(ratA.std(ddof=1)),
                         orientation=DNAME[Db], theta_deg=float(thb), sign=float(sgn), rel_res_fixed=relC.tolist(),
                         rel_res_fixed_total=restot / sigtot, noise_total=noisetot / sigtot, ls_amp_fixed=ampC.tolist(),
                         fits={k_: dict(q={a_: float(b_) for a_, b_ in v_["q"].items()}, err={a_: float(b_) for a_, b_ in v_["err"].items()},
                                        chi2=v_["chi2"], dof=v_["dof"], rel=v_["rel"]) for k_, v_ in fits_.items()},
                         kscan=kscan.tolist())
        figdata[name] = dict(C=C, modes=modes, g_meas=g_meas, g_deb=g_deb, gA=gA_m, sig=sig_col, meas=meas, predC=predC,
                             pred1=fits_["concentric c, k"]["pred"], q1=fits_["concentric c, k"]["q"], kscan=kscan,
                             k_pred=k_pred, k_pred_t=k_pred_t, Zm=Zm, ZpC=ZpC, js=js, M=M, relC=relC, noise_rel=noise_rel,
                             g1=rms(fits_["concentric c, k"]["pred"]), Db=Db, thb=thb)
    (OUT / "kl_check.json").write_text(json.dumps(res, indent=1))
    figures(figdata)
    (OUT / "kl_check.out").write_text("\n".join(log) + "\n", encoding="utf-8")


def figures(F):
    # 1. gain per mode
    fig, ax = plt.subplots(2, 2, figsize=(15, 8.5), sharex="col", gridspec_kw=dict(height_ratios=[2, 1]))
    for col, (name, f) in enumerate(F.items()):
        m = f["modes"]; x = np.arange(len(m))
        a = ax[0, col]
        a.plot(x, f["g_meas"], "o", mfc="none", color="0.5", label="measured RMS response (raw)")
        a.errorbar(x, f["g_deb"], yerr=f["sig"] / np.sqrt(f["C"]["n"]) * 2, fmt="ko", ms=5, label="measured, noise subtracted in quadrature")
        a.plot(x, f["gA"], "rs", mfc="none", ms=8, label=f"model, 6 Nov parameters, no fit (k = {f['k_pred']:.3f}, c = {C6})")
        a.plot(x, f["g1"], "b^", mfc="none", ms=7, label=f"model, free concentric fit (k = {f['q1']['ku']:.3f}, c = {abs(f['q1']['c']):.3f})")
        a.plot(x, f["sig"], "g_", ms=10, label="noise per point of one IM column")
        a.set_ylabel("SHS response, nm RMS of wavefront per um of KL"); a.grid(alpha=0.3); a.legend(fontsize=7.5, loc="lower right")
        a.set_title(f"({'ab'[col]}) KL -> SHS response, {name} (IM {f['C']['n']} SHS points, used-area diameter"
                    f" {2*f['C']['R_out']*PITCH_MM:.2f} mm)", fontsize=9.5)
        a.set_ylim(0, None)
        b = ax[1, col]
        use = m >= 2
        b.axhline(1, color="k", lw=0.8)
        b.plot(x[use], (f["g_deb"] / f["gA"])[use], "rs", mfc="none", label="measured / model (6 Nov parameters)")
        b.plot(x[use], (f["g_deb"] / f["g1"])[use], "b^", mfc="none", label="measured / model (free fit)")
        b.set_xticks(x); b.set_xticklabels([str(v) for v in m], fontsize=7); b.set_xlabel("KL mode index (0-based; 0-1 tip/tilt, removed by the SHS pipeline)")
        b.set_ylabel("ratio"); b.grid(alpha=0.3); b.legend(fontsize=7.5); b.set_ylim(0.6, 1.4)
    fig.tight_layout(); fig.savefig(OUT / "fig_kl_gain_per_mode.png", dpi=110); plt.close(fig)

    # 2. k scan
    fig, ax = plt.subplots(1, 2, figsize=(13, 4.8))
    for name, f in F.items():
        ks = f["kscan"]
        l, = ax[0].plot(ks[:, 0], ks[:, 3], "-", label=f"{name}: residual / signal (c refitted at each k)")
        ax[0].axvline(f["k_pred"], color=l.get_color(), ls="--", lw=1, label=f"{name}: k predicted from 6 Nov ({f['k_pred']:.3f})")
        ax[1].plot(ks[:, 0], np.abs(ks[:, 1]), "-", color=l.get_color(), label=f"{name}: best common gain c at each k")
        ax[1].axvline(f["k_pred"], color=l.get_color(), ls="--", lw=1)
    ax[1].axhline(C6, color="k", ls=":", label=f"c from 6 Nov Zernike runs ({C6})")
    ax[0].set_xlabel("relative radius k of the SHS used area in the Fizeau pupil"); ax[0].set_ylabel("rms(measured - model) / rms(measured), KL 2-29")
    ax[1].set_xlabel("relative radius k of the SHS used area in the Fizeau pupil"); ax[1].set_ylabel("gain c (SHS wavefront / IMCube units)")
    ax[0].set_title("(a) Map residual of the whole IM against k (concentric model)"); ax[1].set_title("(b) Gain c that best matches the IM at each k")
    for a in ax:
        a.grid(alpha=0.3); a.legend(fontsize=7.5)
    fig.tight_layout(); fig.savefig(OUT / "fig_kl_k_scan.png", dpi=110); plt.close(fig)

    # 3. Zernike matrix, per case
    for name, f in F.items():
        m = f["modes"]; use = m >= 2
        fig, ax = plt.subplots(1, 3, figsize=(17, 6.2))
        lim = np.percentile(np.abs(f["Zm"][:, use]), 99)
        for a, Z, t in ((ax[0], f["Zm"], "measured"), (ax[1], f["ZpC"], f"model, 6 Nov parameters (k {f['k_pred']:.3f}, c {C6}), no fit"),
                        (ax[2], f["Zm"] - f["ZpC"], "measured - model")):
            im = a.imshow(Z, cmap="RdBu_r", vmin=-lim, vmax=lim, aspect="auto")
            a.set_xticks(range(len(m))); a.set_xticklabels([str(v) for v in m], fontsize=7)
            a.set_yticks(range(len(f["js"]))); a.set_yticklabels([f"Z{j}" for j in f["js"]], fontsize=7)
            a.set_xlabel("commanded KL mode"); a.set_ylabel("Noll term fitted on the SHS mask (SHS axes)"); a.set_title(t, fontsize=9.5)
            fig.colorbar(im, ax=a, label="nm of wavefront per um of KL")
        fig.suptitle(f"KL -> SHS interaction matrix projected on Noll Z2-Z22, {name} (orientation {DNAME[f['Db']]}, rotation {f['thb']:+.0f} deg)")
        fig.tight_layout(); fig.savefig(OUT / f"fig_kl_matrix_{name.replace(' ', '').lower()}.png", dpi=110); plt.close(fig)

    # 4. maps for a few modes, 29 Oct
    for name, f in F.items():
        sel = [2, 3, 4, 8, 13, 20, 29]
        m = list(f["modes"]); idx = [m.index(s) for s in sel if s in m]
        C = f["C"]
        fig, ax = plt.subplots(3, len(idx), figsize=(2.5 * len(idx), 8.6), layout="constrained")
        for c_, j in enumerate(idx):
            lim = np.max(np.abs(f["meas"][:, j]))
            for r_, (v, t) in enumerate(((f["meas"][:, j], "measured"), (f["predC"][:, j], "model 6 Nov"), (f["meas"][:, j] - f["predC"][:, j], "difference"))):
                img = np.full(C["mask"].shape, np.nan); img[C["mask"]] = v
                yy, xx = np.nonzero(C["mask"])
                a = ax[r_, c_]
                im = a.imshow(img[yy.min():yy.max() + 1, xx.min():xx.max() + 1], origin="lower", cmap="RdBu_r", vmin=-lim, vmax=lim)
                a.set_xticks([]); a.set_yticks([])
                a.set_title(f"KL {m[j]} {t}\nrms {np.sqrt(np.mean(v**2)):.0f} nm/um", fontsize=7.5)
            cb = fig.colorbar(im, ax=ax[2, c_], shrink=0.9, location="bottom"); cb.set_label("nm per um of KL", fontsize=7); cb.ax.tick_params(labelsize=6)
        fig.suptitle(f"SHS wavefront per um of KL on the lenslet grid, {name}: measured IM column, model with 6 Nov parameters, difference"
                     f" (same colour scale per column)", fontsize=9)
        fig.savefig(OUT / f"fig_kl_maps_{name.replace(' ', '').lower()}.png", dpi=100); plt.close(fig)


if __name__ == "__main__":
    main()
