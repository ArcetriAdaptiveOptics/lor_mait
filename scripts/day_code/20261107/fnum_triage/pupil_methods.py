"""How the pupil illumination biases the three F/# methods that do not use the cone scan (own analysis, 7 Nov 2026).

Same pupil profiles as cone_sim.py (SHS 6 Nov, lamp / laser diode, Gaussian HeNe-like edge 0.30, uniform; hard edge at
t = 1, central hole radius 0.052). Known F = 17.17, lambda = 0.632 um.

1. SHS 50 % edge (pupil_quality.py / shs_fnumber_raw.py edge50): profile box-smoothed over one lenslet (1/19 of the
   radius), half-way between the level at 0.84-0.92 R and the background -> D50 / D_true -> F bias.
2. Depth of focus (dof_fit.py idea, radially symmetric, no aberrations, no noise): through-focus radial PSFs of the true
   pupil at -2..+2 mm (0.1 mm steps), 4.65 um pixels out to 28 px, fitted with the dof_fit pupil model (uniform x
   Gaussian amplitude exp(-t^2 / w^2), hole 0.052) with F_def (defocus law), F_scale (PSF size), z0, a scale per
   image; w free, or fixed at the value that matches the SHS edge/centre number of the profile, or fixed at w = inf
   (uniform). -> F_def / F_true, F_scale / F_true.
3. OTF cut-off: MTF (pupil autocorrelation) of each profile; apparent cut-off = first frequency where the MTF falls
   below a noise floor (1e-3, 3e-3, 1e-2); F_apparent / F_true = f_c / f_apparent.
Writes pupil_methods.json / .png / prints a table (pupil_methods.out when redirected).
"""
import json
from pathlib import Path

import numpy as np
from scipy import ndimage, optimize, special

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

import importlib.util
OUT = Path(__file__).resolve().parent
spec = importlib.util.spec_from_file_location("cs", OUT / "cone_sim.py"); cs = importlib.util.module_from_spec(spec)
spec.loader.exec_module(cs)

F = 17.17; LAM = 0.632e-3; PIX = 4.65e-3; HOLE = 0.052
PROF = {"uniform": cs.P_UNI, "SLS201 lamp (SHS)": cs.P_LAMP, "laser diode (SHS)": cs.P_DIODE, "HeNe-like Gaussian (edge 0.30)": cs.P_GAUSS}
res = {}


def edge_to_centre(P):
    t = np.linspace(0, 1, 2001)
    v = P(t)
    return float(np.median(v[(t >= 0.85) & (t < 0.95)]) / np.median(v[(t >= 0.3) & (t <= 0.6)]))


# ---- 1. SHS 50 % edge --------------------------------------------------------------------------------------
def shs_edge(P):
    r = np.linspace(0, 1.6, 16001); dr = r[1] - r[0]
    I_ = np.where(r <= 1, P(np.clip(r, 0, 1)), 0.0) * (r >= HOLE)
    w = 1 / 19.0                                          # one lenslet in units of the pupil radius (38 lenslets)
    sm = ndimage.uniform_filter1d(I_, int(round(w / dr)))
    inner = (r > 1 - 3 * w) & (r < 1 - 1.5 * w)
    half = 0.5 * np.median(sm[inner])
    k = np.where((sm[:-1] >= half) & (sm[1:] < half) & (r[:-1] > 1 - 1.5 * w))[0][0]
    return float(r[k])


# ---- 2. depth of focus -----------------------------------------------------------------------------------------
T = np.linspace(0, 1, 1201)
RPX = np.arange(0, 29) * PIX
ZS = np.arange(-2.0, 2.0001, 0.1)


def psf_stack(a, Fdef, Fsc, z0):
    out = []
    J = special.j0(np.pi * np.outer(RPX, T) / (Fsc * LAM))
    for z in ZS:
        ph = np.exp(1j * np.pi * (z - z0) * T ** 2 / (4 * Fdef ** 2 * LAM))
        out.append(np.abs(np.trapezoid(J * (a * ph * T), T, axis=1)) ** 2)
    return np.array(out)


def amp_gauss(w):
    return np.exp(-T ** 2 / w ** 2) * (T >= HOLE) if np.isfinite(w) else (T >= HOLE).astype(float)


def w_matching(P):
    """Gaussian w whose edge/centre (0.85-0.95 vs 0.3-0.6) equals that of P."""
    target = edge_to_centre(P)
    return float(optimize.brentq(lambda w: edge_to_centre(lambda t: np.exp(-2 * np.asarray(t) ** 2 / w ** 2)) - target, 0.3, 50)) if target < 0.999 else np.inf


def dof_fit(P, wmode):
    a_true = np.sqrt(P(T)) * (T >= HOLE)
    data = psf_stack(a_true, F, F, 0.0)
    data /= data.sum(axis=1, keepdims=True)
    wt = np.sqrt(2 * np.pi * np.maximum(RPX, PIX / 2) / PIX)
    sig = np.sqrt(data + 0.01 * data.max())

    def resid(q):
        Fd, Fs, z0 = q[:3]
        w = np.exp(q[3]) if wmode == "free" else wmode
        m = psf_stack(amp_gauss(w), Fd, Fs, z0); m /= m.sum(axis=1, keepdims=True)
        return ((m - data) * wt / sig).ravel()
    q0 = [F, F, 0.0] + ([np.log(1.2)] if wmode == "free" else [])
    best = None
    for f0 in (F * 0.95, F, F * 1.05):
        q0[0] = f0
        r_ = optimize.least_squares(resid, q0, x_scale=[0.1, 0.1, 0.01] + ([0.1] if wmode == "free" else []))
        if best is None or r_.cost < best.cost:
            best = r_
    q = best.x
    return {"F_def": float(q[0]), "F_scale": float(q[1]), "z0": float(q[2]), "w": float(np.exp(q[3])) if wmode == "free" else float(wmode),
            "chi2_rel": float(best.cost)}


# ---- 3. OTF cut-off ----------------------------------------------------------------------------------------------
def otf_cut(P, floors=(1e-3, 3e-3, 1e-2)):
    n, R = 1024, 200
    Y, X = np.indices((n, n)) - n / 2; t = np.hypot(X, Y) / R
    a = np.where(t <= 1, np.sqrt(P(np.clip(t, 0, 1))), 0) * (t >= HOLE)
    A = np.fft.fft2(a); mtf = np.abs(np.fft.ifft2(np.abs(A) ** 2)); mtf = np.fft.fftshift(mtf) / mtf.max()
    cut = mtf[n // 2, n // 2:]; f = np.arange(cut.size) / (2 * R)          # in units of the cut-off
    out = {}
    for fl in floors:
        k = np.where(cut < fl)[0]; k = k[k > 5][0]
        out[f"{fl:g}"] = float(f[k - 1] + (f[k] - f[k - 1]) * (cut[k - 1] - fl) / (cut[k - 1] - cut[k]))
    return out, f, cut


fig, ax = plt.subplots(1, 3, figsize=(16, 4.6))
tt = np.linspace(0, 1.05, 500)
for name, P in PROF.items():
    e50 = shs_edge(P)
    wm = w_matching(P)
    d_free = dof_fit(P, "free"); d_match = dof_fit(P, wm); d_uni = dof_fit(P, np.inf)
    oc, f_, cut = otf_cut(P)
    oc_uni = otf_cut(cs.P_UNI)[0]
    res[name] = {"edge_to_centre": edge_to_centre(P), "SHS_D50_over_true": e50, "SHS_F_bias": 1 / e50,
                 "dof_w_free": d_free, "dof_w_matched": d_match, "dof_uniform": d_uni, "w_matched": wm,
                 "otf_apparent_cutoff": oc, "otf_F_bias": {k: 1 / v for k, v in oc.items()}}
    print(f"{name:32s} edge/centre {res[name]['edge_to_centre']:.2f} | SHS D50/true {e50:.4f} -> F x{1 / e50:.4f} | "
          f"DoF F_def/F: w free {d_free['F_def'] / F:.4f} (w {d_free['w']:.2f}), w matched {d_match['F_def'] / F:.4f} (w {wm:.2f}), "
          f"uniform model {d_uni['F_def'] / F:.4f}; F_scale/F {d_free['F_scale'] / F:.4f}/{d_match['F_scale'] / F:.4f}/{d_uni['F_scale'] / F:.4f} | "
          f"OTF F x " + "/".join(f"{1 / v:.3f}" for v in oc.values()), flush=True)
    ax[0].plot(tt, np.where(tt <= 1, P(np.clip(tt, 0, 1)), 0) * (tt >= HOLE), label=name)
    ax[2].semilogy(f_, np.clip(cut, 1e-6, None), label=name)
ax[0].set_title("(a) pupil intensity profiles used (hard edge at t = 1, hole 0.052)", loc="left", fontsize=9)
ax[0].set_xlabel("pupil radius / marginal radius"); ax[0].legend(frameon=False, fontsize=7)
names = list(res)
xx = np.arange(len(names))
ax[1].bar(xx - 0.3, [100 * (res[n]["SHS_F_bias"] - 1) for n in names], 0.15, label="SHS 50 % edge")
ax[1].bar(xx - 0.15, [100 * (res[n]["dof_w_free"]["F_def"] / F - 1) for n in names], 0.15, label="DoF F_def, w free")
ax[1].bar(xx, [100 * (res[n]["dof_w_matched"]["F_def"] / F - 1) for n in names], 0.15, label="DoF F_def, w matched to edge/centre")
ax[1].bar(xx + 0.15, [100 * (res[n]["dof_uniform"]["F_def"] / F - 1) for n in names], 0.15, label="DoF F_def, uniform model")
ax[1].bar(xx + 0.3, [100 * (res[n]["otf_F_bias"]["0.003"] - 1) for n in names], 0.15, label="OTF cut-off, floor 3e-3")
ax[1].set_xticks(xx); ax[1].set_xticklabels([n.replace(" (", "\n(") for n in names], fontsize=7)
ax[1].axhline(0, color="k", lw=0.8); ax[1].set_ylabel("F/# error [%] (method - true) / true")
ax[1].set_title("(b) bias of each method, known F/17.17, pupil as in (a)", loc="left", fontsize=9); ax[1].legend(frameon=False, fontsize=7)
ax[2].axhline(3e-3, color="k", ls=":", lw=0.8); ax[2].set_xlim(0.8, 1.01); ax[2].set_ylim(1e-5, 0.1)
ax[2].set_xlabel("spatial frequency / true cut-off 1/(lambda F)"); ax[2].set_title("(c) MTF near the cut-off (dotted: floor 3e-3)", loc="left", fontsize=9)
for a_ in ax:
    a_.grid(color="#e4e3dc", lw=0.6)
    for s_ in ("top", "right"):
        a_.spines[s_].set_visible(False)
fig.tight_layout(); fig.savefig(OUT / "pupil_methods.png", dpi=110)
(OUT / "pupil_methods.json").write_text(json.dumps(res, indent=1, default=float))
