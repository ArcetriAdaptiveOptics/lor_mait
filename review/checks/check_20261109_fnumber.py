"""Reviewer checks for review_20261109_output_fnumber.md (REVIEW session, 9 Nov 2026). Own code, stored data only,
read-only on data/; writes check_20261109_fnumber_stdout.txt / _results.json next to this script.

A. SHS lenslet pitch in pixels: assumed (frame width / 137) vs sensor data (75 um / 3.45 um) vs fitted lattice.
B. SHS marginal radius from the stored rim fit (shs_rim.json) -> SHS F/# with the right pitch.
C. Cone scans of 6 Nov: the model-free 50 % radii fitted with  R50 = (x - x0)/(2F) - c sqrt(x - x0)
   (geometric cone minus an edge-diffraction offset growing as sqrt(z)); same fit on the stored simulated scans of
   known F/17.17 (data/20261107/fnum_triage/cone_sim_*.json) as a same-pipeline test.
D. Own second moments and encircled-energy radii from the FITS frames (light - shutter dark): linearity along the
   cone and dependence on the integration limit / threshold.
E. Own Debye simulation (radial): are encircled-energy radii proportional to the marginal ray, and what is the
   conversion factor for the two SHS pupil profiles?
F. Shape of the aperture left by the double pass through the mask at 15 deg (two shifted ellipses).
G. Arithmetic on the 20 "corrected" values of rim_sensitivity.out.
"""
import json
import sys
from pathlib import Path

import numpy as np
from astropy.io import fits
from scipy import optimize, special

OUT = Path(__file__).resolve().parent
ROOT = OUT.parents[1]
LOG = []
RES = {}


def say(*a):
    s = " ".join(str(x) for x in a)
    LOG.append(s)
    print(s, flush=True)


SCANS = {"lamp": ROOT / "data/20261106/fnum/fn_scan_mask_sls201_130202",
         "diode": ROOT / "data/20261106/fnum/fn_scan_diode_shsflat_174921"}
SIMS = {"lamp": ROOT / "data/20261107/fnum_triage/cone_sim_lamp_hole_halogen_blur10.json",
        "diode": ROOT / "data/20261107/fnum_triage/cone_sim_diode_hole_mono.json"}
PIX = 4.65e-3

# ---------------------------------------------------------------- A, B
say("== A. SHS lenslet pitch on the camera")
p = ROOT / "data/20261106/pupil/raw_130109/light_00.big"
nx, ny, key = np.fromfile(p, dtype="<i2", count=3)
assumed = nx / 137
nominal = 75 / 3.45
rim = json.loads((ROOT / "data/20261107/fnum_checks/shs_rim.json").read_text())
say(f"frame {nx} x {ny} px; pitch assumed by pupil_quality.py / shs_fnumber_raw.py = width/137 = {assumed:.3f} px")
say(f"lenslet 75 um / pixel 3.45 um (lab/shs_golden/golden.yaml) = {nominal:.3f} px; sensor width = {nx * 3.45 / 75:.2f} lenslets")
RES["A"] = {"assumed_px": assumed, "nominal_px": nominal}
for k, v in rim.items():
    pp = np.mean([f["pitch_px"] for f in v["frames"]])
    R = np.array([f["R_lenslets"] for f in v["frames"]])
    say(f"  {k}: fitted spot lattice pitch {pp:.3f} px (assumed / fitted = {assumed / pp:.4f}); rim radius {R.mean():.3f} "
        f"+- {R.std(ddof=1):.3f} lenslets -> F(rim, f = 50 mm) = {50 / (2 * R.mean() * 0.075):.3f}")
    RES["A"][k] = {"pitch_fit_px": pp, "ratio": assumed / pp, "R_rim_lenslets": R.mean(), "F_rim": 50 / (2 * R.mean() * 0.075)}
say("== B. SHS 50 % edge values of the report rescaled to the fitted pitch (F_true = F_report x fitted / assumed)")
for lab, F, key_ in (("6 Nov lamp", 17.452, "lamp (SLS201), raw_130109"), ("6 Nov diode", 17.53, "laser diode, raw_165418"),
                     ("29 Oct 15:30", 17.45, None), ("28 Oct", 17.58, None), ("26 Oct sharpest (ring)", 16.06, None),
                     ("26 Oct morning (ring)", 16.72, None), ("22 Oct", 14.42, None), ("26 Oct 19.3 mm", 19.44, None)):
    pf = RES["A"][key_]["pitch_fit_px"] if key_ else 0.5 * sum(RES["A"][k]["pitch_fit_px"] for k in rim)
    say(f"  {lab:24s} report {F:6.2f} -> {F * pf / assumed:6.2f}")
say(f"  SHS / Fresnel on 6 Nov (lamp): report 17.452/17.174 = {17.452 / 17.174:.4f}; with the fitted pitch "
    f"{17.452 * RES['A']['lamp (SLS201), raw_130109']['pitch_fit_px'] / assumed / 17.174:.4f}")
say(f"  26 Oct sharpest SHS / Fresnel (ring): report 16.06/15.82 = {16.06 / 15.82:.4f}; with the fitted pitch {16.06 * 21.731 / assumed / 15.82:.4f}")


# ---------------------------------------------------------------- C
def sqrt_fit(x, R, lo=None, hi=None):
    sel = np.ones_like(x, bool)
    if lo is not None:
        sel &= x >= lo
    if hi is not None:
        sel &= x <= hi

    def f(q):
        z = np.clip(x[sel] - q[1], 1e-6, None)
        return z / (2 * q[0]) - q[2] * np.sqrt(z) - R[sel]
    r = optimize.least_squares(f, [17.0, 6.2, 0.005])
    J = r.jac
    cov = np.linalg.inv(J.T @ J) * (r.fun @ r.fun) / max(sel.sum() - 3, 1)
    return r.x, np.sqrt(np.diag(cov)), float(np.std(r.fun) * 1e3)


def line_F(x, R, lo=None, hi=None):
    sel = np.ones_like(x, bool)
    if lo is not None:
        sel &= x >= lo
    if hi is not None:
        sel &= x <= hi
    return 1 / (2 * abs(np.polyfit(x[sel], R[sel], 1)[0]))


say("== C. 50 % radius fitted with R50 = (x - x0)/(2F) - c sqrt(x - x0): F, x0 [mm], c [mm^0.5], rms [um]")
RES["C"] = {}
bench = {}
for name, d in SCANS.items():
    rows = [json.loads(l) for l in (d / "scan.jsonl").read_text().splitlines() if l.strip()]
    ok = [r for r in rows if r["saturated_px"] == 0 and not r["saturated_at_min_exposure"] and not r.get("touches_border")
          and r.get("d_edge_mm") and r["d_edge_mm"] > 0.5]
    x = np.array([r["x_mm"] for r in ok]); R50 = np.array([r["d_edge_mm"] for r in ok]) / 2
    sg = np.array([r["sigma_mm"] for r in ok])
    bench[name] = (x, R50, sg, ok)
    sim = json.loads(SIMS[name].read_text())
    xs, Rs = np.array(sim["x_mm"]), np.array(sim["R50_mm"])
    for lab, (xx, RR) in (("bench", (x, R50)), ("simulated F/17.17", (xs, Rs))):
        for lo, hi in ((None, None), (20, None), (None, 40)):
            q, e, rms = sqrt_fit(xx, RR, lo, hi)
            say(f"  {name:5s} {lab:18s} range {lo or xx.min():.0f}-{hi or xx.max():.0f}: F {q[0]:.3f} +- {e[0]:.3f}  x0 {q[1]:.2f} +- {e[1]:.2f}  "
                f"c {q[2] * 1e3:.2f} +- {e[2] * 1e3:.2f} e-3  rms {rms:.2f} um   (straight line: F {line_F(xx, RR, lo, hi):.3f})")
            RES["C"][f"{name}|{lab}|{lo}-{hi}"] = {"F": q[0], "F_err": e[0], "x0": q[1], "c": q[2], "rms_um": rms}

# ---------------------------------------------------------------- D
say("== D. own second moments and encircled-energy radii from the FITS frames (light - shutter dark)")
RES["D"] = {}
EE_P = (0.3, 0.5, 0.7, 0.8, 0.9)
store = {}
for name, d in SCANS.items():
    x, R50, sg, ok = bench[name]
    sig = {}; ee = {}
    for r in ok:
        fn = f"x{r['x_mm']:07.3f}.fits"
        img = fits.getdata(d / fn).astype(float) - fits.getdata(d / "dark" / fn).astype(float)
        c = np.r_[img[:40, :40].ravel(), img[:40, -40:].ravel(), img[-40:, :40].ravel(), img[-40:, -40:].ravel()]
        img -= np.median(c)
        Y, X = np.indices(img.shape)
        cx, cy = r["centroid_px"]
        rr = np.hypot(X - cx, Y - cy) * PIX
        Rr = r["d_edge_mm"] / 2
        for lim in (1.2, 1.4, 1.7, 2.2):
            for thr in (0.0, 0.02):
                w = np.where(rr < lim * Rr, img, 0.0)
                if thr:
                    w = np.where(w > thr * np.percentile(img, 99.9), w, 0.0)
                sig.setdefault((lim, thr), []).append(np.sqrt((w * rr ** 2).sum() / w.sum()))
        for lim in (1.3, 1.6, 2.0):
            m = rr < lim * Rr
            o = np.argsort(rr[m]); rs = rr[m][o]; cs = np.cumsum(img[m][o]); cs /= cs[-1]
            ee.setdefault(lim, []).append([np.interp(p_, cs, rs) for p_ in EE_P])
    store[name] = (x, {k: np.array(v) for k, v in sig.items()}, {k: np.array(v) for k, v in ee.items()})
    say(f"  {name}: second moment sigma = sqrt(<r^2>) [radial], F_sigma = 1/(2 d sigma/dx) (no factor k): integration limit (x R50), threshold")
    for (lim, thr), s in sorted(sig.items()):
        s = np.array(s)
        Fa, F1, F2 = line_F(x, s), line_F(x, s, None, 35.5), line_F(x, s, 35.5, None)
        say(f"     limit {lim:.1f} thr {thr:.2f}: F_sigma all {Fa:.3f}  16-35 {F1:.3f}  36-50 {F2:.3f}  (halves differ {100 * (F2 / F1 - 1):+.2f} %)"
            f"  rms {np.std(s - np.polyval(np.polyfit(x, s, 1), x)) * 1e3:.2f} um")
        RES["D"][f"{name}|sigma|{lim}|{thr}"] = {"F_all": Fa, "F_16_35": F1, "F_36_50": F2}
    for lim, e in sorted(ee.items()):
        e = np.array(e)
        say(f"  {name}: encircled-energy radii, total flux inside {lim:.1f} x R50: F_p = 1/(2 d r_p/dx)")
        for i, p_ in enumerate(EE_P):
            Fa, F1, F2 = line_F(x, e[:, i]), line_F(x, e[:, i], None, 35.5), line_F(x, e[:, i], 35.5, None)
            c_ = np.polyfit(x, e[:, i], 1)
            say(f"     p {p_:.1f}: F_p all {Fa:.3f}  16-35 {F1:.3f}  36-50 {F2:.3f} ({100 * (F2 / F1 - 1):+.2f} %)  focus {-c_[1] / c_[0]:.2f} mm"
                f"  rms {np.std(e[:, i] - np.polyval(c_, x)) * 1e3:.2f} um")
            RES["D"][f"{name}|ee|{lim}|{p_}"] = {"F_all": Fa, "F_16_35": F1, "F_36_50": F2, "focus": -c_[1] / c_[0]}

# ---------------------------------------------------------------- E
say("== E. own Debye simulation (radial profiles, F_true 17.17, focus 6.2 mm): encircled-energy radii vs marginal ray")


def shs_profile(fname):
    d = json.loads((ROOT / "data/20261106/pupil" / fname).read_text())
    r = np.array(d["frames"][0]["radial_profile"]["r_over_R50"])
    I_ = np.mean([f["radial_profile"]["I_norm"] for f in d["frames"]], axis=0)
    return r, I_


def make_P(r, I_, stretch=1.0):
    """pupil intensity vs t; stretch > 1: the SHS 50 % radius is placed at t = 1/stretch (rim outside the 50 % edge)."""
    lin = np.polyfit(r[(r > 0.6) & (r < 0.9)], I_[(r > 0.6) & (r < 0.9)], 1)

    def P(t):
        u = np.asarray(t, float) * stretch
        v = np.interp(np.clip(u, 0.17, 0.9), r, I_)
        v = np.where(u > 0.9, np.polyval(lin, u), v)
        return np.clip(v, 0, None) * (np.asarray(t) >= 0.052)
    return P


T = np.linspace(0, 1, 3001)
F_TRUE, X0 = 17.17, 6.2
_lh = np.linspace(0.45e-3, 0.95e-3, 11)
_bb = 1 / (_lh ** 5 * (np.exp(1.4388e-2 / (_lh * 1e-3 * 2800)) - 1))
_qe = np.interp(_lh * 1e3, [0.45, 0.55, 0.65, 0.75, 0.85, 0.95], [0.45, 0.50, 0.40, 0.27, 0.17, 0.08])
SPEC = {"lamp": (_lh, _bb * _qe / (_bb * _qe).sum()), "diode": (np.array([0.632e-3]), np.array([1.0]))}
XS = np.arange(16.0, 50.5, 2.0)


def radial(P, z, spec):
    Rg = z / (2 * F_TRUE)
    r = np.linspace(0, 2.2 * Rg, 1500); rho = r / Rg
    a = np.sqrt(P(T)); tot = np.zeros_like(r)
    for lam, w in zip(*spec):
        N = Rg / (2 * F_TRUE * lam)
        U = np.trapezoid(special.j0(2 * np.pi * N * np.outer(rho, T)) * (a * T * np.exp(-1j * np.pi * N * T ** 2)), T, axis=1)
        tot += w * np.abs(U) ** 2
    return r, tot, Rg


def geo_tp(P, p_):
    c = np.cumsum(P(T) * T); c /= c[-1]
    return np.interp(p_, c, T)


RES["E"] = {}
PROF = {"lamp": shs_profile("pupil_quality_flat_130109.json"), "diode": shs_profile("pupil_quality_laser_165418.json")}
for name in ("lamp", "diode"):
    for stretch in (1.0, 1.008, 1.019):
        P = make_P(*PROF[name], stretch=stretch)
        rp = []
        for xs_ in XS:
            r, I_, Rg = radial(P, xs_ - X0, SPEC[name])
            m = r < 1.6 * 0.94 * Rg
            cs = np.cumsum(I_[m] * r[m]); cs /= cs[-1]
            rp.append([np.interp(p_, cs, r[m]) for p_ in EE_P])
        rp = np.array(rp)
        tp = [geo_tp(P, p_) for p_ in EE_P]
        sig_t = np.sqrt(np.trapezoid(P(T) * T ** 3, T) / np.trapezoid(P(T) * T, T))
        line = f"  {name:5s} rim at {stretch:.3f} x SHS R50: sqrt(<t^2>) {sig_t:.4f}; t_p (geometric) " + " ".join(f"{t:.4f}" for t in tp) + " | F_p x t_p / F_true: "
        for i, p_ in enumerate(EE_P):
            Fp = line_F(XS, rp[:, i])
            line += f"{Fp * tp[i] / F_TRUE:.4f} "
            RES["E"][f"{name}|{stretch}|{p_}"] = {"t_p": tp[i], "ratio": Fp * tp[i] / F_TRUE}
        RES["E"][f"{name}|{stretch}|sigma_t"] = sig_t
        say(line)
say("   bench marginal-ray F/# from the encircled-energy radii: F = F_p x t_p (total flux inside 1.6 R50), per rim position")
RES["E_bench"] = {}
for name in ("lamp", "diode"):
    x, sig, ee = store[name]
    for stretch in (1.0, 1.008, 1.019):
        P = make_P(*PROF[name], stretch=stretch)
        vals = []
        for i, p_ in enumerate(EE_P):
            vals.append(line_F(x, ee[1.6][:, i]) * geo_tp(P, p_))
        sig_t = RES["E"][f"{name}|{stretch}|sigma_t"]
        Fs = line_F(x, sig[(1.4, 0.0)]) * sig_t
        say(f"  {name:5s} rim at {stretch:.3f} x SHS R50: F from p = {EE_P}: " + " ".join(f"{v:.2f}" for v in vals) + f" | from sigma (limit 1.4, no threshold): {Fs:.2f}")
        RES["E_bench"][f"{name}|{stretch}"] = {"F_ee": vals, "F_sigma": Fs}

# ---------------------------------------------------------------- F
say("== F. aperture left by the double pass through the mask (two ellipses shifted by L along H, seen at 15 deg)")
for V, H, L in ((20.2, 22.8, 1.93), (20.25, 22.25, 1.93)):
    a, b, c15 = H / 2, V / 2, np.cos(np.radians(15))
    ph = np.radians(np.arange(0, 360, 1.0)); rad = []
    for p_ in ph:
        ux, uy = np.cos(p_) / c15, np.sin(p_)                      # beam direction -> mask plane
        best = np.inf
        for s in (-L / 2, L / 2):                                  # ray from the centre of the overlap: |((t ux - s)/a, t uy/b)| = 1
            A = (ux / a) ** 2 + (uy / b) ** 2; B = -2 * ux * s / a ** 2; C = (s / a) ** 2 - 1
            best = min(best, (-B + np.sqrt(B * B - 4 * A * C)) / (2 * A))
        rad.append(best)
    rad = np.array(rad)
    # best-fit ellipse is what the pipelines use: residual of r(phi) from the ellipse with the same H and V extents
    rx, ry = rad[0], rad[90]
    ell = 1 / np.sqrt((np.cos(ph) / rx) ** 2 + (np.sin(ph) / ry) ** 2)
    say(f"  mask {V} x {H} (V x H), L {L}: beam radius H {rx:.3f}, V {ry:.3f} mm (ratio {rx / ry:.4f}); r(phi)/ellipse - 1: min {100 * (rad / ell - 1).min():+.2f} %"
        f" at {np.degrees(ph[np.argmin(rad / ell)]):.0f} deg, rms {100 * np.std(rad / ell - 1):.2f} %; area-equivalent radius {np.sqrt(np.mean(rad ** 2)):.3f} mm")
    RES.setdefault("F", {})[f"{V}x{H}"] = {"rx": rx, "ry": ry, "min_dev": float((rad / ell - 1).min()), "rms_dev": float(np.std(rad / ell - 1)),
                                           "r_area": float(np.sqrt(np.mean(rad ** 2)))}

# ---------------------------------------------------------------- G
say("== G. the 20 'corrected' values of rim_sensitivity.out (hard rim and s = 0.0075; 5 estimators x 2 sources)")
vals = {"lamp": {"hard": [17.232, 17.224, 16.978, 17.493, 17.130], "soft": [17.315, 17.301, 17.095, 17.572, 17.189]},
        "diode": {"hard": [17.215, 17.062, 17.136, 17.161, 16.799], "soft": [17.303, 17.173, 17.211, 17.256, 16.839]}}
allv = np.array([v for s in vals.values() for r in s.values() for v in r])
say(f"  mean {allv.mean():.3f}, sd {allv.std(ddof=1):.3f}, range {allv.min():.2f}-{allv.max():.2f}")
say("  the corrections are estimator / (simulated estimator / 17.17): with the bench ratio to Fresnel r_b and the simulated r_s,")
say("  corrected = F_Fresnel,bench x (r_b / r_s) / b_Fresnel; every value is the bench Fresnel F times a bench/simulation mismatch:")
for name, Ffr, rb, rs in (("lamp 50 % edge", 17.174, 1.038, 1.0541), ("lamp moments median k", 17.174, 1.082, 1.0656),
                          ("diode 50 % edge", 17.162, 1.027, 1.0316), ("diode moments median k", 17.162, 1.071, 1.0740)):
    say(f"     {name:24s}: r_b / r_s = {rb / rs:.4f} -> {Ffr * rb / rs / 0.9968:.2f}")
say("  Fresnel F/# of the bench scans in the two halves of the scan (exposure_check.out): lamp 17.37 / 17.04, diode 17.63 / 16.30;")
say(f"  far half only (largest Fresnel numbers), corrected by b = 0.997: lamp {17.036 / 0.997:.2f}, diode {16.304 / 0.997:.2f}")

(OUT / "check_20261109_fnumber_stdout.txt").write_text("\n".join(LOG) + "\n", encoding="utf-8")
(OUT / "check_20261109_fnumber_results.json").write_text(json.dumps(RES, indent=1, default=float))
