"""[1 Dec 2026: unchanged copy of data/20261118/fnum/fresnel_fit_dark.py, lamp cone scan with the field lens, log 20261201 §2.3.] [Copy of data/20261107/fnum_triage/fresnel_fit_blurtest.py, 7 Nov 2026 (fnum_checks): 4th argument DARK = mean (as the bench: raw - scalar background) | pix (raw - same-exposure shutter dark pixel by pixel - corner median); 5th argument XRANGE = lo:hi (fit only the images in that stage range) ; output name gets dark mode and range. Earlier note: Copy of data/20261106/fnum/fresnel_fit.py (fnum_triage): extra 3rd argument BLUR = free | <um> (fixed Gaussian blur) | prop<um/mm> (blur = k x distance from focus); output name gets the blur mode; only the main band is fitted.]
Fresnel (Debye) model of the beam edge in the converging cone, fitted to every image of a stage scan.

At a distance z from focus, a beam of F/# F has geometric radius R_g = z/(2F) and the field (paraxial, Debye) is
    U(rho) = int_0^1 a(t) exp(-i pi N t^2) J0(2 pi N t rho) t dt,   rho = r/R_g,  N = R_g^2/(lambda z) = R_g/(2 F lambda)
(N = Fresnel number of the pupil seen from the camera plane). Intensity |U|^2, summed over the source band.
a(t)^2 = pupil intensity profile, taken from the measured profiles themselves (median of the normalised profiles of the
larger beams, rho < 0.8, extended linearly to the edge), times a free linear tilt near the edge.
Per image: elliptical-radius profile (ellipse from the moments of the 30 %-thresholded beam, equivalent radius
sqrt(ab)), fit of R_g, scale, background, edge tilt and a Gaussian blur (finite source, averaging) in 0.7-1.35 R,
started from a grid on R_g. Then R_g vs stage position -> F/# = 1/(2|slope|),
iterated once (N depends on F). Run for several assumed source spectra.
Usage: python fresnel_fit.py <scan folder> [hene|led|halogen|diode]. Writes fresnel_fit_<scan>.json/.png next to this script.
"""
import json
import sys
from pathlib import Path

import numpy as np
from astropy.io import fits
from scipy import ndimage, optimize, special

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

SCAN = Path(sys.argv[1]).resolve(); OUT = Path(__file__).resolve().parent; PIX = 4.65e-3
rows = [json.loads(l) for l in (SCAN / "scan.jsonl").read_text().splitlines() if l.strip()]
ok = [r for r in rows if r["saturated_px"] == 0 and not r["saturated_at_min_exposure"] and not r.get("touches_border")
      and r.get("d_edge_mm") and r["d_edge_mm"] > 0.5]
# spectra: (wavelengths [mm], weights). HeNe: 632.8 nm. LED: Thorlabs MWWHF2 warm white, approximated as a blue chip
# line (450 nm, sigma 10 nm, 15 %) plus the phosphor band (600 nm, sigma 55 nm, 85 %): shape not measured.
_l = np.linspace(0.42e-3, 0.75e-3, 23)
_w = 0.15 * np.exp(-0.5 * ((_l - 0.45e-3) / 0.010e-3) ** 2) / 0.010 + 0.85 * np.exp(-0.5 * ((_l - 0.60e-3) / 0.055e-3) ** 2) / 0.055
SPECTRA = {"hene": {"HeNe 0.6328 um": ([0.6328e-3], [1.0]), "mono 0.55 um (test)": ([0.55e-3], [1.0]),
                    "mono 0.75 um (test)": ([0.75e-3], [1.0])},
           "led": {"LED warm white (approx.)": (list(_l), list(_w / _w.sum())), "mono 0.60 um (test)": ([0.60e-3], [1.0]),
                   "flat 0.45-0.70 um (test)": (list(np.linspace(0.45e-3, 0.70e-3, 11)), [1 / 11] * 11)}}
# halogen (Thorlabs SLS201L/M, ~2800 K) seen by the GC1350 (Sony ICX205 CCD): Planck 2800 K x a rough QE curve
# (0.45 at 450 nm, 0.5 at 500-550 nm, falling to ~0.08 at 950 nm), 450-950 nm; shape not measured.
_lh = np.linspace(0.45e-3, 0.95e-3, 26)
_bb = 1 / (_lh ** 5 * (np.exp(1.4388e-2 / (_lh * 1e-3 * 2800)) - 1))
_qe = np.interp(_lh * 1e3, [0.45, 0.55, 0.65, 0.75, 0.85, 0.95], [0.45, 0.50, 0.40, 0.27, 0.17, 0.08])
_wh = _bb * _qe
SPECTRA["halogen"] = {"halogen 2800 K x CCD QE (approx.)": (list(_lh), list(_wh / _wh.sum())),
                      "mono 0.65 um (test)": ([0.65e-3], [1.0]),
                      "flat 0.50-0.90 um (test)": (list(np.linspace(0.50e-3, 0.90e-3, 11)), [1 / 11] * 11)}
# 6 Nov 17:40 (log §17): laser diode of unknown wavelength: 632 nm (user, 17:46) as the main band, 0.63-0.68 um as a test
SPECTRA["diode"] = {"diode 0.632 um (user, 17:46)": ([0.632e-3], [1.0]),
                    **{f"mono {l:.2f} um (test)": ([l * 1e-3], [1.0]) for l in (0.63, 0.65, 0.68)}}
BANDS = SPECTRA[sys.argv[2] if len(sys.argv) > 2 else "hene"]
MAIN = next(iter(BANDS)); BANDS = {MAIN: BANDS[MAIN]}
BLUR = sys.argv[3] if len(sys.argv) > 3 else "free"
DARK = sys.argv[4] if len(sys.argv) > 4 else "mean"
XR = [float(v) for v in sys.argv[5].split(":")] if len(sys.argv) > 5 else [-1e9, 1e9]
ok = [r for r in ok if XR[0] - 1e-3 <= r["x_mm"] <= XR[1] + 1e-3]
TAG = f"blur{BLUR}_dark{DARK}" + (f"_x{sys.argv[5].replace(':', '-')}" if len(sys.argv) > 5 else "")
XF0 = 6.2


def profile(r):
    img = fits.getdata(SCAN / f"x{r['x_mm']:07.3f}.fits").astype(float)
    if DARK == "pix":
        img = img - fits.getdata(SCAN / "dark" / f"x{r['x_mm']:07.3f}.fits").astype(float)
        img = img - np.median(np.r_[img[:40, :40].ravel(), img[:40, -40:].ravel(), img[-40:, :40].ravel(), img[-40:, -40:].ravel()])
    else:
        img = img - r["background"]
    sm = ndimage.uniform_filter(img, 5); m = ndimage.binary_fill_holes(sm > 0.3 * np.percentile(sm, 99.9))
    lab, n = ndimage.label(m); m = lab == (1 + np.argmax(ndimage.sum(m, lab, range(1, n + 1))))
    yy, xx = np.nonzero(m); cy, cx = yy.mean(), xx.mean()
    C = np.cov(np.vstack([xx - cx, yy - cy])); ev, V = np.linalg.eigh(C); a, b = np.sqrt(ev[::-1]); V = V[:, ::-1]
    Y, X = np.indices(img.shape); d = np.stack([X - cx, Y - cy], -1) @ V
    re = np.sqrt((d[..., 0] / a) ** 2 + (d[..., 1] / b) ** 2) * np.sqrt(a * b) * PIX       # equivalent radius, mm
    R50 = r["d_edge_mm"] / 2; edges = np.arange(0, 1.4 * R50, 0.5 * PIX)
    k = np.digitize(re.ravel(), edges); s = np.bincount(k, img.ravel(), len(edges) + 1)[1:len(edges)]
    nn = np.bincount(k, None, len(edges) + 1)[1:len(edges)]
    rc = 0.5 * (edges[1:] + edges[:-1]); good = nn > 5
    return rc[good], s[good] / nn[good], R50, float(a / b)


T = np.linspace(0, 1, 4001)


profs = [profile(r) for r in ok]
x = np.array([r["x_mm"] for r in ok])
# pupil intensity shape from the larger beams (geometric image dominates there)
grid = np.linspace(0, 0.8, 161)
stack = [np.interp(grid, p[0] / p[2], p[1]) for p in profs if p[2] > 0.8] or [np.interp(grid, p[0] / p[2], p[1]) for p in profs[-3:]]
stack = [s_ / np.median(s_[(grid > 0.3) & (grid < 0.6)]) for s_ in stack]
pmed = np.median(stack, axis=0)
# smooth pupil: quadratic in t over 0.25-0.75 (outside the hole and its diffraction, inside the edge fringes), used
# for all t (the measured shape itself carries the fringes and would double-count them)
sl = np.polyfit(grid[(grid > 0.25) & (grid < 0.75)], pmed[(grid > 0.25) & (grid < 0.75)], 2)


def pupil_base(t):
    return np.polyval(sl, t)


RHO = np.linspace(0.55, 1.6, 1400)


def fields(N):
    """U0, U1 on RHO: field of the pupil amplitude and its derivative with respect to the edge tilt g
    (amplitude a0 (1 + g (t - 1) / 2), first order in g)."""
    a0 = np.sqrt(np.clip(pupil_base(T), 0, None)) * T * np.exp(-1j * np.pi * N * T ** 2)
    J = special.j0(2 * np.pi * N * np.outer(RHO, T))
    return np.trapezoid(J * a0, T, axis=1), np.trapezoid(J * a0 * 0.5 * (T - 1), T, axis=1)


def fit_one(p, lams, F0, xpos=None):
    """N depends on R_g only through R_g/(2 F lambda): it is fixed at the 50 %-edge radius (R_g differs by ~1 %),
    so the model is computed once per image and only rescaled in rho during the fit."""
    rc, I, R50, _ = p
    w = (rc > 0.7 * R50) & (rc < 1.35 * R50); rr, II = rc[w], I[w]
    lam_, wt_ = lams
    UU = [fields(R50 / (2 * F0 * lam)) for lam in lam_]

    dR = RHO[1] - RHO[0]

    def pred(q):
        """blur: Gaussian sigma [mm] in the camera plane (finite / partially coherent source, azimuthal averaging)."""
        if BLUR == "free":
            Rg, S, B, g, sig = q
        else:
            Rg, S, B, g = q[:4]
            sig = (float(BLUR[4:]) * 1e-3 * abs(xpos - XF0)) if BLUR.startswith("prop") else float(BLUR) * 1e-3
        tot = sum(w_ * np.abs(u0 + g * u1) ** 2 for w_, (u0, u1) in zip(wt_, UU))
        tot = ndimage.gaussian_filter1d(tot, max(abs(sig) / Rg / dR, 1e-3), mode="nearest")
        return B + S * np.interp(rr / Rg, RHO, tot)
    best = None
    for k in np.linspace(0.96, 1.16, 21):                     # start grid on R_g: avoid locking on a fringe
        for sig0 in ((0.005, 0.02, 0.05) if BLUR == "free" else (0.0,)):
            q0 = [R50 * k, 1.0, 0.0, 0.0, sig0][:5 if BLUR == "free" else 4]
            q0[1] = np.max(II) / max(np.max(pred(q0)), 1e-12)
            c = np.sum((pred(q0) - II) ** 2)
            if best is None or c < best[0]:
                best = (c, q0)
    q0 = best[1]
    res = optimize.least_squares(lambda q: pred(q) - II, q0, x_scale=[R50 * 0.01, q0[1], np.max(II) * 0.01, 0.1, 0.005][:len(q0)])
    return res.x, float(np.std(res.fun) / np.max(II)), (rr, II, pred(res.x))


out = {"scan": SCAN.name, "n": len(ok), "x_mm": x.tolist(), "R50_mm": [p[2] for p in profs],
       "axis_ratio_moments": [p[3] for p in profs], "bands": {}}
for name, lams in BANDS.items():
    F0 = 16.3
    for it in range(2):
        fits_ = [fit_one(p, lams, F0, xx_) for p, xx_ in zip(profs, x)]
        Rg = np.array([f[0][0] for f in fits_])
        c = np.polyfit(x, Rg, 1); F0 = 1 / (2 * abs(c[0]))
    rs = Rg - np.polyval(c, x)
    A = np.column_stack([x, np.ones_like(x)]); cov = np.linalg.inv(A.T @ A) * (rs @ rs) / (len(x) - 2)
    Ferr = np.sqrt(cov[0, 0]) / (2 * c[0] ** 2)
    win = []
    for c0 in np.arange(x.min() + 5, x.max() - 5 + 1e-6, 1.0) if x.max() - x.min() >= 10 else []:
        sel = np.abs(x - c0) <= 5
        if sel.sum() >= 4:
            win.append((c0, 1 / (2 * abs(np.polyfit(x[sel], Rg[sel], 1)[0]))))
    out["bands"][name] = {"F": F0, "F_err": Ferr, "x_focus_mm": -c[1] / c[0], "rms_resid_um": float(np.std(rs) * 1e3),
                          "Rg_mm": Rg.tolist(), "resid_um": (rs * 1e3).tolist(), "fit_rel_rms": [f[1] for f in fits_],
                          "edge_tilt_g": [float(f[0][3]) for f in fits_], "blur_sigma_um": [abs(float(f[0][4])) * 1e3 if len(f[0]) > 4 else -1 for f in fits_], "sliding": win,
                          "Rg_over_R50": (Rg / np.array([p[2] for p in profs])).tolist()}
    print(f"{SCAN.name} {TAG} {name:18s} F/{F0:.3f} +- {Ferr:.3f}  focus {-c[1] / c[0]:.2f} mm  resid {np.std(rs) * 1e3:.1f} um RMS  "
          f"Rg/R50 {np.median(Rg / np.array([p[2] for p in profs])):.4f}  blur mode {BLUR}  fit rms {np.median([f[1] for f in fits_]):.4f}",
          flush=True)
    if name == MAIN:
        examples = [fits_[i][2] for i in (2, len(fits_) // 2, len(fits_) - 2)]; ex_x = [x[i] for i in (2, len(fits_) // 2, len(fits_) - 2)]
(OUT / f"fresnel_fit_{SCAN.name}_{TAG}.json").write_text(json.dumps(out, indent=1, default=float))

BLUE, ORANGE, MUTED = "#2a78d6", "#eb6834", "#6b6a63"
fig, ax = plt.subplots(2, 3, figsize=(15, 8))
for a_, (rr, II, pp), xe in zip(ax[0], examples, ex_x):
    a_.plot(rr, II, ".", color=MUTED, ms=2, label="measured"); a_.plot(rr, pp, color=ORANGE, lw=1.2, label=f"Fresnel fit ({MAIN})")
    a_.set_title(f"x = {xe:.1f} mm", loc="left", fontsize=9); a_.set_xlabel("equivalent radius [mm]"); a_.legend(frameon=False, fontsize=7)
for name, b in out["bands"].items():
    ax[1, 0].plot(x, b["resid_um"], "o-", ms=3, lw=0.8, label=f"{name}: F/{b['F']:.2f}")
    cw = [w[0] for w in b["sliding"]]; fw = [w[1] for w in b["sliding"]]; ax[1, 1].plot(cw, fw, "o-", ms=3, lw=0.8, label=name)
ax[1, 0].set_title("residuals of R_g vs stage position", loc="left", fontsize=9); ax[1, 0].set_ylabel("um"); ax[1, 0].legend(frameon=False, fontsize=7)
ax[1, 1].axhline(16.89, color=MUTED, ls=":"); ax[1, 1].set_title("F/# in a sliding 10 mm window (Fresnel R_g)", loc="left", fontsize=9)
ax[1, 1].legend(frameon=False, fontsize=7)
b = out["bands"][MAIN]
ax[1, 2].plot(x, b["Rg_over_R50"], "o", color=BLUE, ms=3); ax[1, 2].set_title(f"R_g / R(50 % edge), {MAIN}", loc="left", fontsize=9)
for a_ in ax.ravel():
    a_.grid(color="#e4e3dc", lw=0.6)
    for s_ in ("top", "right"): a_.spines[s_].set_visible(False)
for a_ in ax[1]: a_.set_xlabel("stage position [mm]")
fig.tight_layout(); fig.savefig(OUT / f"fresnel_fit_{SCAN.name}_{TAG}.png", dpi=110)
