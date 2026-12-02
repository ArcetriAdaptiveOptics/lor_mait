"""[2 Dec 2026, test O4 of plan reports/plans/20261202_fnumber_discrepancy.md, log 20261202 §1.5: copy of data/20261107/fnum_checks/cone_sim_rim.py with the field-lens case: true F 17.70, focus at 12.30 mm, stage positions 22-49.95 mm (the images used on 1 Dec), lamp pupil profile measured on the SHS on 1 Dec (data/20261201/fnum/pupil_quality_lamp_1430.json) and on 6 Nov (no lens) for comparison, rims hard and erf with the widths of the rim fits (1 Dec 0.0043 R, 11 Nov 0.0089 R). Physics and analysis unchanged.]
[Copy of data/20261107/fnum_triage/cone_sim.py, 7 Nov 2026 (fnum_checks, check 2): pupil rendered on t = 0-1.25 with
rim options (hard stop at t = 1; symmetric Gaussian-blurred stop of sigma s, 50 % point at t = 1; one-sided linear
intensity ramp over 1 - w .. 1 as in fnum_triage), the bench Fresnel model still uses a hard edge at t = 1; the Fresnel
fit is run twice: free blur (as fresnel_fit.py) and blur proportional to the distance from focus with the coefficient
used on the bench (fnum_triage/fresnel_fit_blurtest.py: diode 1.6, lamp 0.7 um/mm, XF0 = 6.2 mm); output
cone_sim_rim_<CASE>.json.]
Forward model of the cone scan: synthetic GC1350 images of a converging beam of KNOWN F/# with the pupil profiles
measured on the SHS (6 Nov), analysed with the SAME estimators as the bench (copies of analyse() of
data/20261106/fnum/fn_scan.py, of fn_scan_fit.py and of profile()/fit_one() of data/20261106/fnum/fresnel_fit.py).

Own analysis, 7 Nov 2026 (writing session, stored data only). Question: does a beam of known F/# with the measured
pupil illumination reproduce the spread between the estimators (50 % edge +2-5 %, 2nd moments x median D/sigma +5-8 %,
Fresnel windows +-2.5-5 %) seen on the bench?

Physics of the synthetic images: paraxial Debye integral of a converging spherical wave with pupil amplitude a(t)
(t = pupil radius / marginal radius), U(rho) = int_0^1 a(t) exp(-i pi N t^2) J0(2 pi N t rho) t dt, rho = r / R_g,
R_g = z / (2 F) the geometric (marginal-ray) radius, N = R_g / (2 F lambda); intensity summed over the spectrum,
optionally convolved with a Gaussian of fixed width (finite source); rendered on 4.65 um pixels (2x2 sub-sampling),
background 39 ADU, shot + read noise, mean of n frames, rounded to integers like the FITS files.
Pupil profiles: SHS azimuthal median (pupil_quality_*.json, 6 Nov) between t = 0.17 and 0.90, constant inside 0.17,
linear extrapolation of 0.6-0.9 to a HARD edge at t = 1 (the SHS smooths over one lenslet = 0.053 in t), central
hole of radius 0.052 (SHS: hole diameter 0.104 of D). Options: no hole, soft edge, uniform, Gaussian (HeNe-like, edge 0.30).

Usage: python cone_sim.py CASE        (CASE in CASES below; 'all' runs them in parallel)
Writes cone_sim_<CASE>.json next to this script; cone_sim_plot.py makes the figure.
"""
import json
import sys
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import numpy as np
from scipy import ndimage, optimize, special

OUT = Path(__file__).resolve().parent
ROOT = OUT.parents[2]
PIX = 4.65e-3                                   # mm
F_TRUE = 17.70
X_FOCUS = 12.30                                 # mm, stage position of the focus
XS = np.r_[np.arange(22.0, 50.0, 1.0), 49.95]   # stage positions used on 6 Nov (valid ones: 16-49.95)
HOLE = 0.104 / 2

# spectra as in fresnel_fit.py
_lh = np.linspace(0.45e-3, 0.95e-3, 26)
_bb = 1 / (_lh ** 5 * (np.exp(1.4388e-2 / (_lh * 1e-3 * 2800)) - 1))
_qe = np.interp(_lh * 1e3, [0.45, 0.55, 0.65, 0.75, 0.85, 0.95], [0.45, 0.50, 0.40, 0.27, 0.17, 0.08])
HALOGEN = (list(_lh), list(_bb * _qe / (_bb * _qe).sum()))
MONO632 = ([0.632e-3], [1.0])


def shs_profile(name):
    d = json.loads((ROOT / "data" / name).read_text())
    r = np.array(d["frames"][0]["radial_profile"]["r_over_R50"])
    I_ = np.mean([f["radial_profile"]["I_norm"] for f in d["frames"]], axis=0)
    lin = np.polyfit(r[(r > 0.6) & (r < 0.9)], I_[(r > 0.6) & (r < 0.9)], 1)

    def P(t):
        t = np.asarray(t, float)
        v = np.interp(np.clip(t, 0.17, 0.9), r, I_)
        v = np.where(t > 0.9, np.polyval(lin, t), v)
        return np.clip(v, 0, None)
    return P


P_LAMP = shs_profile("20261106/pupil/pupil_quality_flat_130109.json")
P_LAMP_FL = shs_profile("20261201/fnum/pupil_quality_lamp_1430.json")
P_DIODE = shs_profile("20261106/pupil/pupil_quality_laser_165418.json")
_wg = np.sqrt(-2 * (0.9 ** 2 - 0.45 ** 2) / np.log(0.30))     # Gaussian intensity exp(-2 t^2 / w^2), edge/centre 0.30


def P_GAUSS(t):
    return np.exp(-2 * np.asarray(t, float) ** 2 / _wg ** 2)


def P_UNI(t):
    return np.ones_like(np.asarray(t, float))


CASES = {   # profile, hole, rim (kind, width in t), spectrum, blur sigma [mm], frames, prop-blur coefficient [um/mm]
    "fl_lamp_hard": (P_LAMP_FL, True, ("hard", 0), HALOGEN, 0.010, 5, 0.7),
    "fl_lamp_erf0.0043": (P_LAMP_FL, True, ("erf", 0.0043), HALOGEN, 0.010, 5, 0.7),
    "fl_lamp_erf0.0089": (P_LAMP_FL, True, ("erf", 0.0089), HALOGEN, 0.010, 5, 0.7),
    "nolens_profile_erf0.0043": (P_LAMP, True, ("erf", 0.0043), HALOGEN, 0.010, 5, 0.7),
}

T = np.linspace(0, 1, 4001)          # bench Fresnel model (hard edge at t = 1)
TS = np.linspace(0, 1.25, 5001)      # rendered pupil, room for a soft rim
XF0 = 12.3


def pupil_amp(case, t=None):
    P, hole, (kind, w), *_ = CASES[case]
    t = TS if t is None else t
    I = P(t)
    if hole:
        I = I * (t >= HOLE)
    if kind == "hard":
        I = I * (t <= 1)
    elif kind == "erf":
        I = I * 0.5 * special.erfc((t - 1) / (np.sqrt(2) * w))
    elif kind == "ramp":
        I = I * np.clip((1 - t) / w, 0, 1)
    return np.sqrt(np.clip(I, 0, None))


def radial_intensity(case, z):
    """intensity vs r [mm] on a fine grid, summed over the spectrum, blurred."""
    _, _, _, (lams, wts), blur, *_ = CASES[case]
    Rg = z / (2 * F_TRUE)
    r = np.linspace(0, 2.0 * Rg, 3000); rho = r / Rg
    a = pupil_amp(case)
    tot = np.zeros_like(r)
    for lam, w in zip(lams, wts):
        N = Rg / (2 * F_TRUE * lam)
        J = special.j0(2 * np.pi * N * np.outer(rho, TS))
        U = np.trapezoid(J * (a * TS * np.exp(-1j * np.pi * N * TS ** 2)), TS, axis=1)
        tot += w * np.abs(U) ** 2
    if blur > 0:
        tot = ndimage.gaussian_filter1d(tot, blur / (r[1] - r[0]), mode="nearest")
    return r, tot, Rg


def render(case, z, rng):
    r, I_, Rg = radial_intensity(case, z)
    ny, nx = 1024, 1360; cy, cx = 455.3, 536.7            # centre as on 6 Nov
    img = np.zeros((ny, nx))
    Y, X = np.indices((ny, nx)).astype(float)
    for dy in (-0.25, 0.25):
        for dx in (-0.25, 0.25):
            rr = np.hypot(X + dx - cx, Y + dy - cy) * PIX
            img += np.interp(rr, r, I_, right=0.0)
    img /= 4
    sm = ndimage.uniform_filter(img, 5)
    img *= 0.6 * 4095 / np.percentile(sm, 99.9)
    nfr = CASES[case][5]; gain = 5.0; read = 2.5
    noise = np.sqrt(np.clip(img, 0, None) / gain + read ** 2) / np.sqrt(nfr)
    out = np.round(img + 39.0 + rng.normal(0, 1, img.shape) * noise)
    return out, Rg


# ---------------- copy of analyse() of data/20261106/fnum/fn_scan.py (unchanged) ----------------
def analyse(img, full):
    corners = np.r_[img[:40, :40].ravel(), img[:40, -40:].ravel(), img[-40:, :40].ravel(), img[-40:, -40:].ravel()]
    bkg = np.median(corners); w = img - bkg
    sm = ndimage.uniform_filter(w, size=5)
    m = ndimage.binary_fill_holes(sm > 0.2 * np.percentile(sm, 99.9))
    lab, n = ndimage.label(m)
    if n == 0:
        return None
    m = lab == (1 + np.argmax(ndimage.sum(m, lab, range(1, n + 1))))
    yy, xx = np.nonzero(m); cy, cx = yy.mean(), xx.mean(); r_out = max(np.sqrt(m.sum() / np.pi), 3.0)
    ww = ndimage.uniform_filter(w, 3); ww[ww < 0.02 * ww.max()] = 0
    Y, X = np.indices(ww.shape); ww[np.hypot(X - cx, Y - cy) > 1.4 * r_out] = 0
    t = ww.sum(); mx, my = (ww * X).sum() / t, (ww * Y).sum() / t
    sigma = float(np.sqrt((ww * ((X - mx) ** 2 + (Y - my) ** 2)).sum() / t))
    ang = np.linspace(0, 2 * np.pi, 180, endpoint=False); rr = np.arange(0.4 * r_out, 1.35 * r_out + 4, 0.25)
    pts = []
    for a in ang:
        xs, ys = cx + rr * np.cos(a), cy + rr * np.sin(a)
        if xs.min() < 1 or ys.min() < 1 or xs.max() > img.shape[1] - 2 or ys.max() > img.shape[0] - 2:
            continue
        prof = ndimage.map_coordinates(sm, [ys, xs], order=1)
        inner = (rr > 0.85 * r_out) & (rr < 0.94 * r_out); outer = rr > 1.2 * r_out + 2
        if inner.sum() < 2 or outer.sum() < 2:
            continue
        half = 0.5 * (np.median(prof[inner]) + np.median(prof[outer]))
        k = np.where((prof[:-1] >= half) & (prof[1:] < half) & (rr[:-1] > 0.88 * r_out))[0]
        if k.size:
            i = k[0]; f = (prof[i] - half) / (prof[i] - prof[i + 1]); r = rr[i] + f * (rr[i + 1] - rr[i])
            pts.append((cx + r * np.cos(a), cy + r * np.sin(a)))
    d_edge = None
    if len(pts) >= 30:
        p = np.array(pts); ex, ey = p[:, 0], p[:, 1]
        A = np.column_stack([ex ** 2, ex * ey, ey ** 2, ex, ey]); c = np.linalg.lstsq(A, np.ones_like(ex), rcond=None)[0]
        M = np.array([[c[0], c[1] / 2], [c[1] / 2, c[2]]]); x0 = np.linalg.solve(2 * M, -c[3:5])
        ev = np.linalg.eigvalsh(M / (1 + x0 @ M @ x0))
        if np.all(ev > 0):
            axes = sorted((2 / np.sqrt(ev) * PIX).tolist(), reverse=True); d_edge = float(np.sqrt(axes[0] * axes[1]))
    # extra (not in fn_scan.py): top-hat threshold diameters, area-equivalent, on the 5 px smoothed image
    pk = np.percentile(sm, 99.9); thr = {}
    for f_ in (0.05, 0.135, 0.5):
        mm = ndimage.binary_fill_holes(sm > f_ * pk); lab2, n2 = ndimage.label(mm)
        mm = lab2 == (1 + np.argmax(ndimage.sum(mm, lab2, range(1, n2 + 1))))
        thr[f"{f_}"] = float(2 * np.sqrt(mm.sum() / np.pi) * PIX)
    return {"sigma_mm": sigma * PIX, "d_edge_mm": d_edge, "background": float(bkg), "thr_d_mm": thr}


# ---------------- copy of profile() / fit_one() of data/20261106/fnum/fresnel_fit.py (in-memory images) ----------
def profile(img, r):
    img = img.astype(float) - r["background"]
    sm = ndimage.uniform_filter(img, 5); m = ndimage.binary_fill_holes(sm > 0.3 * np.percentile(sm, 99.9))
    lab, n = ndimage.label(m); m = lab == (1 + np.argmax(ndimage.sum(m, lab, range(1, n + 1))))
    yy, xx = np.nonzero(m); cy, cx = yy.mean(), xx.mean()
    C = np.cov(np.vstack([xx - cx, yy - cy])); ev, V = np.linalg.eigh(C); a, b = np.sqrt(ev[::-1]); V = V[:, ::-1]
    Y, X = np.indices(img.shape); d = np.stack([X - cx, Y - cy], -1) @ V
    re = np.sqrt((d[..., 0] / a) ** 2 + (d[..., 1] / b) ** 2) * np.sqrt(a * b) * PIX
    R50 = r["d_edge_mm"] / 2; edges = np.arange(0, 1.4 * R50, 0.5 * PIX)
    k = np.digitize(re.ravel(), edges); s = np.bincount(k, img.ravel(), len(edges) + 1)[1:len(edges)]
    nn = np.bincount(k, None, len(edges) + 1)[1:len(edges)]
    rc = 0.5 * (edges[1:] + edges[:-1]); good = nn > 5
    return rc[good], s[good] / nn[good], R50, float(a / b)


RHO = np.linspace(0.55, 1.6, 1400)


def make_fitter(profs):
    grid = np.linspace(0, 0.8, 161)
    stack = [np.interp(grid, p[0] / p[2], p[1]) for p in profs if p[2] > 0.8]
    stack = [s_ / np.median(s_[(grid > 0.3) & (grid < 0.6)]) for s_ in stack]
    pmed = np.median(stack, axis=0)
    sl = np.polyfit(grid[(grid > 0.25) & (grid < 0.75)], pmed[(grid > 0.25) & (grid < 0.75)], 2)

    def fields(N):
        a0 = np.sqrt(np.clip(np.polyval(sl, T), 0, None)) * T * np.exp(-1j * np.pi * N * T ** 2)
        J = special.j0(2 * np.pi * N * np.outer(RHO, T))
        return np.trapezoid(J * a0, T, axis=1), np.trapezoid(J * a0 * 0.5 * (T - 1), T, axis=1)

    def fit_one(p, lams, F0, xpos=None, prop=None):
        rc, I, R50, _ = p
        w = (rc > 0.7 * R50) & (rc < 1.35 * R50); rr, II = rc[w], I[w]
        lam_, wt_ = lams
        UU = [fields(R50 / (2 * F0 * lam)) for lam in lam_]
        dR = RHO[1] - RHO[0]

        def pred(q):
            if prop is None:
                Rg, S, B, g, sig = q
            else:
                Rg, S, B, g = q[:4]; sig = prop * 1e-3 * abs(xpos - XF0)
            tot = sum(w_ * np.abs(u0 + g * u1) ** 2 for w_, (u0, u1) in zip(wt_, UU))
            tot = ndimage.gaussian_filter1d(tot, max(abs(sig) / Rg / dR, 1e-3), mode="nearest")
            return B + S * np.interp(rr / Rg, RHO, tot)
        best = None
        for k in np.linspace(0.96, 1.16, 21):
            for sig0 in ((0.005, 0.02, 0.05) if prop is None else (0.0,)):
                q0 = [R50 * k, 1.0, 0.0, 0.0, sig0][:5 if prop is None else 4]
                q0[1] = np.max(II) / max(np.max(pred(q0)), 1e-12)
                c = np.sum((pred(q0) - II) ** 2)
                if best is None or c < best[0]:
                    best = (c, q0)
        q0 = best[1]
        res = optimize.least_squares(lambda q: pred(q) - II, q0, x_scale=[R50 * 0.01, q0[1], np.max(II) * 0.01, 0.1, 0.005][:len(q0)])
        return res.x
    return fit_one, sl


def line(xv, yv):
    c = np.polyfit(xv, yv, 1); return c


def windows(x, y, scale):
    out = []
    for c0 in np.arange(x.min() + 5, x.max() - 5 + 1e-6, 1.0):
        sel = np.abs(x - c0) <= 5
        if sel.sum() >= 4:
            out.append((float(c0), float(1 / (scale * abs(np.polyfit(x[sel], y[sel], 1)[0])))))
    return out


def run(case):
    rng = np.random.default_rng(7)
    recs, imgs = [], []
    for xs in XS:
        img, Rg = render(case, xs - X_FOCUS, rng)
        a = analyse(img, 4095); a["x_mm"] = float(xs); a["Rg_true_mm"] = Rg
        recs.append(a); imgs.append(img)
    ok = [i for i, r in enumerate(recs) if r["d_edge_mm"] and r["d_edge_mm"] > 0.5]
    x = np.array([recs[i]["x_mm"] for i in ok]); d = np.array([recs[i]["d_edge_mm"] for i in ok])
    s = np.array([recs[i]["sigma_mm"] for i in ok]); Rt = np.array([recs[i]["Rg_true_mm"] for i in ok])
    res = {"case": case, "F_true": F_TRUE, "x_focus_true": X_FOCUS, "x_mm": x.tolist(), "Rg_true_mm": Rt.tolist(),
           "R50_mm": (d / 2).tolist(), "sigma_mm": s.tolist()}
    ce = line(x, d); res["edge50"] = {"F": 1 / abs(ce[0]), "x_focus": -ce[1] / ce[0], "win": windows(x, d, 1)}
    k = np.median(d / s); cm = line(x, s * k)
    res["moments_median_k"] = {"k": float(k), "F": 1 / abs(cm[0]), "x_focus": -cm[1] / cm[0], "win": windows(x, s * k, 1)}
    # moments with k from the pupil profile itself: sigma -> sqrt(<t^2>) R_g at large N
    a = pupil_amp(case); w_ = a ** 2 * TS
    kp = 2 / np.sqrt(np.trapezoid(w_ * TS ** 2, TS) / np.trapezoid(w_, TS))
    cmp_ = line(x, s * kp); res["moments_pupil_k"] = {"k": float(kp), "F": 1 / abs(cmp_[0]), "x_focus": -cmp_[1] / cmp_[0]}
    for f_ in ("0.05", "0.135", "0.5"):
        dt = np.array([recs[i]["thr_d_mm"][f_] for i in ok]); ct = line(x, dt)
        res[f"threshold_{f_}"] = {"F": 1 / abs(ct[0]), "x_focus": -ct[1] / ct[0]}
    # Fresnel fit exactly as fresnel_fit.py, with the band the bench used for that source
    profs = [profile(imgs[i], recs[i]) for i in ok]
    fit_one, sl = make_fitter(profs)
    lams = HALOGEN if CASES[case][3] is HALOGEN else MONO632
    for mode in ("free", "prop"):
        F0 = 16.3
        for it in range(2):
            q = [fit_one(p, lams, F0, xx_, None if mode == "free" else CASES[case][6]) for p, xx_ in zip(profs, x)]
            Rg = np.array([qq[0] for qq in q]); c = np.polyfit(x, Rg, 1); F0 = 1 / (2 * abs(c[0]))
        rs = Rg - np.polyval(c, x)
        res["fresnel" if mode == "free" else "fresnel_prop"] = {
            "F": F0, "x_focus": -c[1] / c[0], "rms_resid_um": float(np.std(rs) * 1e3), "resid_um": (rs * 1e3).tolist(),
            "Rg_mm": Rg.tolist(), "Rg_over_R50": (Rg / (d / 2)).tolist(), "Rg_over_true": (Rg / Rt).tolist(),
            "blur_um": [abs(float(qq[4])) * 1e3 if len(qq) > 4 else -1 for qq in q], "tilt_g": [float(qq[3]) for qq in q],
            "win": windows(x, Rg, 2), "pupil_quadratic": sl.tolist()}
    res["R50_over_true"] = ((d / 2) / Rt).tolist()
    # one example radial profile (largest beam) for the figure
    i = ok[-1]; p = profs[-1]
    res["example"] = {"x_mm": float(x[-1]), "r_mm": p[0].tolist(), "I": p[1].tolist()}
    res["k_right"] = float(kp * res["moments_pupil_k"]["F"] / F_TRUE)
    res["rim"] = list(CASES[case][2])
    (OUT / f"cone_sim_rim_{case}.json").write_text(json.dumps(res, indent=1, default=float))
    msg = (f"{case:28s} true F/{F_TRUE}  Fresnel-prop {res['fresnel_prop']['F']:.3f}  Fresnel {res['fresnel']['F']:.3f} (win {min(w[1] for w in res['fresnel']['win']):.2f}-"
           f"{max(w[1] for w in res['fresnel']['win']):.2f}, resid {res['fresnel']['rms_resid_um']:.1f} um)  "
           f"50% {res['edge50']['F']:.3f}  mom(k={k:.2f}) {res['moments_median_k']['F']:.3f}  mom(pupil k={kp:.2f}) {res['moments_pupil_k']['F']:.3f}  "
           f"thr .05/.135/.5 {res['threshold_0.05']['F']:.2f}/{res['threshold_0.135']['F']:.2f}/{res['threshold_0.5']['F']:.2f}  "
           f"Rg/R50 {res['fresnel']['Rg_over_R50'][0]:.3f}->{res['fresnel']['Rg_over_R50'][-1]:.3f}")
    print(msg, flush=True)
    return msg


if __name__ == "__main__":
    arg = sys.argv[1] if len(sys.argv) > 1 else "all"
    todo = list(CASES) if arg == "all" else arg.split(",")
    if len(todo) == 1:
        run(todo[0])
    else:
        with ProcessPoolExecutor(max_workers=min(10, len(todo))) as ex:
            for m in ex.map(run, todo):
                pass
