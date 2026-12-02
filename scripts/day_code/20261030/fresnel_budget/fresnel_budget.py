"""Systematic budget of the Fresnel fit (A-6, 30 Oct 2026): copy of data/20261027/fresnel/fresnel_fit.py whose fit
window and pupil-amplitude model are varied; main spectrum only, no plots. Usage (from relay_align/):
  python data/20261030/fresnel_budget/fresnel_budget.py <scan folder> <led|halogen|hene>
Writes budget_<scan>.json next to this script. Original docstring follows.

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
Usage: python fresnel_fit.py <scan folder> [hene|led|halogen]. Writes fresnel_fit_<scan>.json/.png next to this script.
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
BANDS = SPECTRA[sys.argv[2] if len(sys.argv) > 2 else "hene"]
MAIN = next(iter(BANDS))


def profile(r):
    img = fits.getdata(SCAN / f"x{r['x_mm']:07.3f}.fits").astype(float) - r["background"]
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
grid = np.linspace(0, 0.8, 161)
stack = [np.interp(grid, p[0] / p[2], p[1]) for p in profs if p[2] > 0.8]
stack = [s_ / np.median(s_[(grid > 0.3) & (grid < 0.6)]) for s_ in stack]
pmed = np.median(stack, axis=0)
T = np.linspace(0, 1, 4001)
RHO = np.linspace(0.45, 1.75, 1600)
VARIANTS = [  # name, window (lo, hi) in units of R50, pupil model (fit range, polynomial order or "flat")
    ("reference: window 0.70-1.35, quadratic 0.25-0.75", (0.70, 1.35), ((0.25, 0.75), 2)),
    ("window 0.60-1.25", (0.60, 1.25), ((0.25, 0.75), 2)),
    ("window 0.80-1.45", (0.80, 1.45), ((0.25, 0.75), 2)),
    ("window 0.75-1.20 (narrow)", (0.75, 1.20), ((0.25, 0.75), 2)),
    ("pupil linear 0.25-0.75", (0.70, 1.35), ((0.25, 0.75), 1)),
    ("pupil quadratic 0.35-0.80", (0.70, 1.35), ((0.35, 0.80), 2)),
    ("pupil flat (uniform)", (0.70, 1.35), (None, "flat")),
]


def run(win, pmodel, lams):
    rng, order = pmodel
    if order == "flat":
        sl = np.array([1.0])
    else:
        sel = (grid > rng[0]) & (grid < rng[1]); sl = np.polyfit(grid[sel], pmed[sel], order)

    def fields(N):
        a0 = np.sqrt(np.clip(np.polyval(sl, T), 0, None)) * T * np.exp(-1j * np.pi * N * T ** 2)
        J = special.j0(2 * np.pi * N * np.outer(RHO, T))
        return np.trapezoid(J * a0, T, axis=1), np.trapezoid(J * a0 * 0.5 * (T - 1), T, axis=1)

    def fit_one(p, F0):
        rc, I, R50, _ = p
        w = (rc > win[0] * R50) & (rc < win[1] * R50); rr, II = rc[w], I[w]
        lam_, wt_ = lams; UU = [fields(R50 / (2 * F0 * lam)) for lam in lam_]; dR = RHO[1] - RHO[0]

        def pred(q):
            Rg, S, B, g, sig = q
            tot = sum(w_ * np.abs(u0 + g * u1) ** 2 for w_, (u0, u1) in zip(wt_, UU))
            tot = ndimage.gaussian_filter1d(tot, max(abs(sig) / Rg / dR, 1e-3), mode="nearest")
            return B + S * np.interp(rr / Rg, RHO, tot)
        best = None
        for k in np.linspace(0.96, 1.16, 21):
            for sig0 in (0.005, 0.02, 0.05):
                q0 = [R50 * k, 1.0, 0.0, 0.0, sig0]; q0[1] = np.max(II) / max(np.max(pred(q0)), 1e-12)
                c = np.sum((pred(q0) - II) ** 2)
                if best is None or c < best[0]:
                    best = (c, q0)
        res = optimize.least_squares(lambda q: pred(q) - II, best[1], x_scale=[R50 * 0.01, best[1][1], np.max(II) * 0.01, 0.1, 0.005])
        return res.x
    F0 = 16.3
    for it in range(2):
        Rg = np.array([fit_one(p, F0)[0] for p in profs]); c = np.polyfit(x, Rg, 1); F0 = 1 / (2 * abs(c[0]))
    return F0, float(np.std(Rg - np.polyval(c, x)) * 1e3)


lams = BANDS[MAIN]; out = {"scan": SCAN.name, "spectrum": MAIN, "n": len(ok), "variants": {}}
for name, win, pm in VARIANTS:
    F, rms = run(win, pm, lams); out["variants"][name] = {"F": F, "resid_um": rms}
    print(f"{SCAN.name} | {name:48s} F/{F:.3f}  resid {rms:.1f} um", flush=True)
Fs = np.array([v["F"] for v in out["variants"].values()]); Fref = Fs[0]
out["spread_rel_max"] = float(np.max(np.abs(Fs - Fref)) / Fref); out["spread_rel_std"] = float(np.std(Fs) / Fref)
print(f"{SCAN.name}: reference F/{Fref:.3f}, max deviation {100 * out['spread_rel_max']:.2f} %, std {100 * out['spread_rel_std']:.2f} %", flush=True)
(OUT / f"budget_{SCAN.name}.json").write_text(json.dumps(out, indent=1, default=float))
