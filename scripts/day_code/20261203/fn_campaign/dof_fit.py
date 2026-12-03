"""[3 Dec 2026: copied unchanged from data/20261030/dof/dof_fit.py for campaign run B (M5); input converted by dof_to_scan.py.] F/# from a through-focus stack (depth of focus / phase diversity), independent of the camera pixel scale.

Idea (review of 30 Oct, own implementation): the defocus seen at stage position z is W = (z - z0) rho^2 / (8 F^2), i.e.
Noll Z4 = (z - z0) / (16 sqrt(3) F^2) (RMS, length units). A stack of focal-plane images at known stage positions
therefore fixes F through the *rate* at which the PSF defocuses (F_def: depends only on the stage scale and lambda),
while the *size* of the PSF on the sensor gives F through lambda F / pixel (F_scale: depends on the 4.65 um pixel).
Both are fitted separately; their agreement checks the pixel scale.

Model (as data/20261028/otf/psf_fit.py): monochromatic PSF of an elliptical pupil (semi-axes 1 and q, angle theta)
with a central obscuration eps and Gaussian amplitude apodisation w, static Noll Z5-Z11 (waves) plus the defocus
of each position, separable matrix Fourier transform on a 3x oversampled detector grid binned to pixels, Gaussian
blur. Per frame: shift (x0, y0), scale and background free. Global: F_def, F_scale, z0, q, theta, eps, w, Z5-Z11,
blur. Weighted least squares on +-HW px around each spot. The sign of the defocus vs the stage direction is tried
both ways (it matters together with the astigmatism / coma). Validation: --synthetic generates a stack from the
model with known F and noise and fits it.

Frames: data/20261028/otf/focus_flux_*/xNN.NNN.npy (mean of the frames at one stage position, full GC1350 frame,
Mono12) and focus_flux.json (stage position, exposure). Cleaning as otf_analyse.py: per-column median of the rows far
from the spot (interline CCD smear at short exposures), then the median of the far area.

Usage (from relay_align/):
  python data/20261030/dof/dof_fit.py <focus_flux folder> [--zmin 2 --zmax 7 --every 1 --hw 28]
  python data/20261030/dof/dof_fit.py --synthetic [--F 15.82]
Writes dof_fit_<folder>.json / .png next to this script.
"""
import argparse
import json
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
from scipy import ndimage, optimize

OUT = Path(__file__).resolve().parent
LAM = 0.6328e-3                     # mm
P_MM, OS, NP, R_BKG = 4.65e-3, 3, 64, 90

ap = argparse.ArgumentParser()
ap.add_argument("folder", nargs="?"); ap.add_argument("--synthetic", action="store_true"); ap.add_argument("--F", type=float, default=15.82)
ap.add_argument("--zmin", type=float, default=-1e9); ap.add_argument("--zmax", type=float, default=1e9)
ap.add_argument("--every", type=int, default=1); ap.add_argument("--hw", type=int, default=28)
ap.add_argument("--wfix", type=float, default=None, help="fix the apodisation w (e.g. 1.7: edge intensity ~0.5 of the centre, SHS)")
ap.add_argument("--tag", default="")
ap.add_argument("--pupil", default=None, help="SHS intensity map (.npy, SHSWorks field 40): measured pupil amplitude instead of the Gaussian w")
a = ap.parse_args(); HW = a.hw

# ---------------------------------------------------------------- model
xi = (np.arange(NP) - (NP - 1) / 2) / ((NP - 1) / 2)
XI, ETA = np.meshgrid(xi, xi); R2 = XI ** 2 + ETA ** 2; RR = np.sqrt(R2); TH = np.arctan2(ETA, XI)
ZB = {4: np.sqrt(3) * (2 * R2 - 1), 5: np.sqrt(6) * R2 * np.sin(2 * TH), 6: np.sqrt(6) * R2 * np.cos(2 * TH),
      7: np.sqrt(8) * (3 * RR ** 3 - 2 * RR) * np.sin(TH), 8: np.sqrt(8) * (3 * RR ** 3 - 2 * RR) * np.cos(TH),
      9: np.sqrt(8) * RR ** 3 * np.sin(3 * TH), 10: np.sqrt(8) * RR ** 3 * np.cos(3 * TH),
      11: np.sqrt(5) * (6 * R2 ** 2 - 6 * R2 + 1)}
APOD = None
if a.pupil:
    # measured pupil amplitude: radial profile of the SHS power-density map (lenslet grid), centre = intensity centroid,
    # radius = sqrt(area / pi) of the lenslets above 30 % of the 95th percentile; amplitude = sqrt(intensity), even
    # polynomial in r fitted over 0.2-0.95 (outside the hole shadow and the half-lit edge lenslets), normalised to 1 at r=0
    Ip = np.load(a.pupil).astype(float); Ip = np.where(np.isfinite(Ip), Ip, 0)
    mk = Ip > 0.3 * np.percentile(Ip[Ip > 0], 95); yy_, xx_ = np.nonzero(mk)
    cyp, cxp = np.average(yy_, weights=Ip[mk]), np.average(xx_, weights=Ip[mk]); rp = np.sqrt(mk.sum() / np.pi)
    YY_, XX_ = np.indices(Ip.shape); rr_ = np.hypot(XX_ - cxp, YY_ - cyp).ravel() / rp; ii_ = Ip.ravel()
    sel_ = (rr_ > 0.2) & (rr_ < 0.95) & (ii_ > 0)
    cpoly = np.polyfit(rr_[sel_] ** 2, np.sqrt(ii_[sel_]), 2)
    APOD = np.clip(np.polyval(cpoly, R2) / np.polyval(cpoly, 0.0), 0, None)
    print(f"pupil from {a.pupil}: r {rp:.1f} lenslets, amplitude at the edge / centre {np.polyval(cpoly, 1.0) / np.polyval(cpoly, 0.0):.3f}"
          f" (intensity {(np.polyval(cpoly, 1.0) / np.polyval(cpoly, 0.0)) ** 2:.3f})", flush=True)
nd = (2 * HW + 1) * OS
ud = (np.arange(nd) - (nd - 1) / 2) / OS * P_MM
GLOB = ["F_def", "F_scale", "z0", "q", "theta", "eps", "w", "Z5", "Z6", "Z7", "Z8", "Z9", "Z10", "Z11", "blur"]
NG = len(GLOB)


def psf(g, z, x0, y0, sgn):
    F_def, F_sc, z0, q, th, eps, wap = g[:7]; zs = g[7:14]; blur = g[14]
    c, s = np.cos(th), np.sin(th); A, B = c * XI + s * ETA, -s * XI + c * ETA
    # soft (anti-aliased) edges, ~1 pupil sample wide: q, theta and eps get non-zero derivatives
    edge = 1.0 / ((NP - 1) / 2)
    pup = np.clip((1 - np.sqrt(A ** 2 + (B / q) ** 2)) / edge + 0.5, 0, 1) * np.clip((RR - eps) / edge + 0.5, 0, 1)
    a4 = sgn * (z - z0) / (16 * np.sqrt(3) * F_def ** 2) / LAM          # waves
    W = a4 * ZB[4] + sum(zk * ZB[k] for zk, k in zip(zs, range(5, 12)))
    amp = APOD if APOD is not None else np.exp(-R2 / wap ** 2)
    E0 = pup * amp * np.exp(2j * np.pi * W)
    ax_ = np.exp(-1j * np.pi * np.outer(ud - x0 * P_MM, xi) / (LAM * F_sc))
    ay_ = np.exp(-1j * np.pi * np.outer(ud - y0 * P_MM, xi) / (LAM * F_sc))
    I = np.abs(ay_ @ E0 @ ax_.T) ** 2
    I = I.reshape(2 * HW + 1, OS, 2 * HW + 1, OS).sum((1, 3))
    if blur > 0.05:
        I = ndimage.gaussian_filter(I, blur)
    return I / I.sum()


def residuals(p, Z, D, S, sgn):
    g = p[:NG]; out = []
    for k, (z, d, s) in enumerate(zip(Z, D, S)):
        x0, y0 = p[NG + 2 * k:NG + 2 * k + 2]
        m = psf(g, z, x0, y0, sgn)
        A = np.column_stack([m.ravel(), np.ones(m.size)]) / s.ravel()[:, None]   # scale, background: linear
        coef, *_ = np.linalg.lstsq(A, d.ravel() / s.ravel(), rcond=None)
        out.append(d.ravel() / s.ravel() - A @ coef)
    return np.concatenate(out)


def load_new(folder):
    rows = json.loads((folder / "scan.json").read_text())["rows"]; Z, D, S = [], [], []
    for r in rows[::a.every]:
        z = r["x_mm"]
        if not a.zmin <= z <= a.zmax or r["sat_px"] > 0:
            continue
        c = np.load(folder / f"x{z:07.3f}.npy").astype(float)
        w = np.clip(c, 0, None); Y, X = np.indices(c.shape)
        cy, cx = int(round((w * Y).sum() / w.sum())), int(round((w * X).sum() / w.sum()))
        d = c[cy - HW:cy + HW + 1, cx - HW:cx + HW + 1]
        if d.shape != (2 * HW + 1, 2 * HW + 1):
            continue
        Z.append(z); D.append(d); S.append(np.sqrt(r["noise_adu"] ** 2 + np.clip(d, 0, None)))
    return np.array(Z), D, S


def load(folder):
    if (folder / "scan.json").exists():
        return load_new(folder)
    rows = json.loads((folder / "focus_flux.json").read_text())["rows"]
    Z, D, S = [], [], []
    for r in rows[::a.every]:
        z = r["x_mm"]
        if not a.zmin <= z <= a.zmax:
            continue
        f = folder / f"x{z:06.3f}.npy"
        if not f.exists():
            f = folder / f"x{round(z, 1):06.3f}.npy"
        fr = np.load(f).astype(float)
        py, px = np.unravel_index(np.argmax(ndimage.uniform_filter(fr, 5)), fr.shape)
        rows_far = np.abs(np.arange(fr.shape[0]) - py) > R_BKG
        c = fr - np.median(fr[rows_far], axis=0)[None, :]
        Y, X = np.indices(c.shape); far = np.hypot(X - px, Y - py) > R_BKG
        c = c - np.median(c[far]); ron = np.std(c[far])
        w = np.clip(c, 0, None) * (np.hypot(X - px, Y - py) < HW)
        cy, cx = int(round((w * Y).sum() / w.sum())), int(round((w * X).sum() / w.sum()))
        d = c[cy - HW:cy + HW + 1, cx - HW:cx + HW + 1]
        if d.shape != (2 * HW + 1, 2 * HW + 1):
            continue
        Z.append(z); D.append(d); S.append(np.sqrt(ron ** 2 + np.clip(d, 0, None)))
    return np.array(Z), D, S


def sparsity(D):
    """Global parameters touch every residual; the shift of frame k only its own pixels."""
    from scipy.sparse import lil_matrix
    n = [d.size for d in D]; M = lil_matrix((sum(n), NG + 2 * len(D)), dtype=int)
    M[:, :NG] = 1; i0 = 0
    for k, nk in enumerate(n):
        M[i0:i0 + nk, NG + 2 * k:NG + 2 * k + 2] = 1; i0 += nk
    return M


def fit(Z, D, S, F0, z00):
    best = None; JS = sparsity(D)
    for sgn in (+1, -1):
        g0 = [F0, F0, z00, 0.97, 0.0, 0.1, a.wfix or 1.5, *[0.0] * 7, 0.4]
        lb = [10, 10, Z.min() - 2, 0.85, -np.pi, 0.0, a.wfix or 0.3, *[-0.6] * 7, 0.0]
        ub = [25, 25, Z.max() + 2, 1.0, np.pi, 0.4, (a.wfix + 1e-6) if a.wfix else 6.0, *[0.6] * 7, 2.5]
        p0 = np.r_[g0, np.zeros(2 * len(Z))]
        lbf = np.r_[lb, -4 * np.ones(2 * len(Z))]; ubf = np.r_[ub, 4 * np.ones(2 * len(Z))]
        r = optimize.least_squares(residuals, p0, bounds=(lbf, ubf), args=(Z, D, S, sgn), x_scale="jac",
                                   jac_sparsity=JS, max_nfev=40)
        print(f"  defocus sign {sgn:+d}: chi2_red {2 * r.cost / (r.fun.size - r.x.size):.2f}, F_def {r.x[0]:.3f}, "
              f"F_scale {r.x[1]:.3f}, nfev {r.nfev}", flush=True)
        if best is None or r.cost < best[0].cost:
            best = (r, sgn)
    r, sgn = best
    J = r.jac[:, :NG]
    J = J.toarray() if hasattr(J, "toarray") else J
    dof = r.fun.size - r.x.size
    cov = np.linalg.pinv(J.T @ J) * (2 * r.cost / dof); err = np.sqrt(np.diag(cov))
    return r, sgn, err, 2 * r.cost / dof


if a.synthetic:
    rng = np.random.default_rng(1)
    gt = np.array([a.F, a.F, 4.0, 0.966, 0.3, 0.08, 1.4, 0.05, -0.08, 0.02, 0.03, 0.0, 0.0, 0.04, 0.5])
    Z = np.arange(2.0, 6.01, 0.2); D, S = [], []
    for k, z in enumerate(Z):
        m = psf(gt, z, rng.normal(0, 0.3), rng.normal(0, 0.3), +1) * 2e5
        d = rng.poisson(np.clip(m, 0, None) + 40).astype(float) - 40 + rng.normal(0, 3, m.shape)
        D.append(d); S.append(np.sqrt(9 + np.clip(d, 0, None)))
    tag = f"synthetic_F{a.F:g}"
else:
    folder = Path(a.folder); Z, D, S = load(folder); tag = folder.name + a.tag
print(f"{tag}: {len(Z)} positions, z {Z.min():.2f}..{Z.max():.2f} mm, window {2 * HW + 1} px", flush=True)
peak_frac = np.array([d.max() / d.sum() for d in D]); z00 = float(Z[np.argmax(peak_frac)])
r, sgn, err, chi2 = fit(Z, D, S, a.F if a.synthetic else 15.8, z00)
g = r.x[:NG]
res = {"stack": tag, "n_positions": int(len(Z)), "z_range_mm": [float(Z.min()), float(Z.max())], "window_px": 2 * HW + 1,
       "defocus_sign": sgn, "chi2_red": float(chi2), "params": {k: float(v) for k, v in zip(GLOB, g)},
       "errors_1sigma_statistical": {k: float(v) for k, v in zip(GLOB, err)},
       "F_def_long_axis": float(g[0]), "F_def_geomean": float(g[0] / np.sqrt(g[3])),
       "F_scale_long_axis": float(g[1]), "F_scale_geomean": float(g[1] / np.sqrt(g[3]))}
if a.synthetic:
    res["truth"] = {k: float(v) for k, v in zip(GLOB, gt)}
print(json.dumps({k: v for k, v in res.items() if k not in ("params", "errors_1sigma_statistical", "truth")}, indent=1))
print("params:", {k: round(v, 4) for k, v in res["params"].items()})
print("1-sigma:", {k: round(v, 4) for k, v in res["errors_1sigma_statistical"].items()})
(OUT / f"dof_fit_{tag}.json").write_text(json.dumps(res, indent=1))

# figure: peak fraction vs z (data, model) and a few frames data / model
pm = []
for k, z in enumerate(Z):
    m = psf(g, z, *r.x[NG + 2 * k:NG + 2 * k + 2], sgn); pm.append(m.max())
fig, ax = plt.subplots(2, 5, figsize=(15, 6.5))
ax0 = plt.subplot2grid((2, 5), (0, 0), colspan=2, fig=fig)
ax0.plot(Z, peak_frac, "o", ms=4, label="data: peak / sum in window"); ax0.plot(Z, pm, "-", label="model")
ax0.set_xlabel("stage x [mm]"); ax0.set_ylabel("peak fraction"); ax0.legend(fontsize=8)
ax0.set_title(f"{tag}: F_def {res['F_def_geomean']:.2f}, F_scale {res['F_scale_geomean']:.2f} (geometric mean), "
              f"chi2_red {chi2:.1f}", fontsize=9)
ax[0, 0].axis("off"); ax[0, 1].axis("off")
sel = np.linspace(0, len(Z) - 1, 6).astype(int)
for i, k in enumerate(sel):
    m = psf(g, Z[k], *r.x[NG + 2 * k:NG + 2 * k + 2], sgn)
    A = np.column_stack([m.ravel(), np.ones(m.size)]); coef, *_ = np.linalg.lstsq(A, D[k].ravel(), rcond=None)
    pair = np.hstack([D[k] / D[k].max(), (A @ coef).reshape(m.shape) / D[k].max()])
    axk = ax[0, 2 + i] if i < 3 else ax[1, i - 3]
    axk.imshow(np.sqrt(np.clip(pair, 0, None)), cmap="magma"); axk.set_title(f"x = {Z[k]:.2f} mm: data | model", fontsize=8); axk.axis("off")
for j in range(3, 5):
    ax[1, j].axis("off")
ax[1, 3].text(0, 0.5, "\n".join(f"{k} {v:+.3f}" for k, v in res["params"].items() if k.startswith("Z")) +
              f"\nq {g[3]:.3f}, theta {np.degrees(g[4]) % 180:.0f} deg\neps {g[5]:.3f}, w {g[6]:.2f}, blur {g[14]:.2f} px",
              fontsize=8, va="center")
fig.tight_layout(); fig.savefig(OUT / f"dof_fit_{tag}.png", dpi=100)
