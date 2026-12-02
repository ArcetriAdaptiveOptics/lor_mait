"""Width of the pupil rim from the raw SHS frames of 6 Nov 2026 (own analysis, 7 Nov, writing session, stored data).

The SHS radial profile of pupil_quality.py is smoothed over one lenslet, so its edge width is mostly the lenslet size.
Here the lenslet sampling is modelled explicitly:
1. per frame (light - shutter dark): spots found as local maxima; the spot lattice (affine: two pitch vectors and an
   origin) is fitted to the spots of the bright lenslets; every pixel is assigned to its nearest lattice node and the
   power of each lenslet = sum of its cell;
2. model of the lenslet power = integral over the lenslet square (6 x 6 sub-points, lattice coordinates) of
   I(x, y) = A(phi) (1 + a1 (r/R - 1)) x 0.5 erfc((r - R) / (sqrt(2) s R)) + b,
   with r the elliptical radius (centre, R, axis ratio, angle free), A(phi) with 1st and 2nd azimuthal harmonics,
   s = rim sigma in units of the radius (s = 0: hard stop); fitted on the lenslets with centre at 0.70-1.30 R;
3. same-pipeline test: lenslet powers generated from the fitted model with s_true = 0, 0.01, 0.02, 0.04 and the
   measured noise, refitted: recovered s vs true s (bias and floor of the method).
Raw frames: data/20261106/pupil/raw_130109 (SLS201 lamp, DM Fizeau flat) and raw_165418 (laser diode), read with a
copy of relay_align.lab.shs_robust.read_frame. Writes shs_rim.json / shs_rim.png and appends to rim_sensitivity.out.
"""
import json
from pathlib import Path

import numpy as np
from scipy import ndimage, optimize, special

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

OUT = Path(__file__).resolve().parent
ROOT = OUT.parents[2]
RAW = {"lamp (SLS201), raw_130109": ROOT / "data/20261106/pupil/raw_130109",
       "laser diode, raw_165418": ROOT / "data/20261106/pupil/raw_165418"}


def read_frame(path):
    """copy of relay_align.lab.shs_robust.read_frame (6 Nov 2026)."""
    dt_ = {1: np.int8, 2: np.int16, 4: np.int32, 20: np.float32, 24: np.float64}
    with open(path, "rb") as f:
        nx, ny, key = np.fromfile(f, dtype="<i2", count=3)
        if int(np.fromfile(f, dtype="<i4", count=1)[0]) != 0:
            raise ValueError(f"{path}: unexpected .big header")
        d = np.fromfile(f, dtype=np.dtype(dt_[int(key)]).newbyteorder("<"), count=int(nx) * int(ny))
    return d.reshape(int(ny), int(nx)).astype(float)


def lenslet_powers(img):
    pitch0 = img.shape[1] / 137
    sm = ndimage.gaussian_filter(img, 2.0)
    mx = ndimage.maximum_filter(sm, size=int(pitch0 * 0.7))
    pk = (sm == mx) & (sm > 0.15 * np.percentile(sm, 99.9))
    yy, xx = np.nonzero(pk)
    # centroids
    cen = []
    h = int(pitch0 // 3)
    for y, x in zip(yy, xx):
        if h <= y < img.shape[0] - h and h <= x < img.shape[1] - h:
            w = img[y - h:y + h + 1, x - h:x + h + 1]; w = np.clip(w - np.median(w), 0, None)
            Y, X = np.mgrid[-h:h + 1, -h:h + 1]
            cen.append((x + (w * X).sum() / w.sum(), y + (w * Y).sum() / w.sum(), sm[y, x]))
    cen = np.array(cen)
    bright = cen[cen[:, 2] > 0.4 * np.percentile(cen[:, 2], 90)]
    # lattice: start with axis-aligned pitch, origin at the brightest spot near the middle, then affine LSQ (iterate)
    o = bright[np.argmin(np.hypot(bright[:, 0] - np.median(bright[:, 0]), bright[:, 1] - np.median(bright[:, 1])))][:2]
    Mi = np.array([[pitch0, 0], [0, pitch0]]); org = o.copy()
    for _ in range(4):
        ij = np.round(np.linalg.solve(Mi, (bright[:, :2] - org).T).T)
        A = np.column_stack([ij, np.ones(len(ij))])
        cx_, *_ = np.linalg.lstsq(A, bright[:, 0], rcond=None); cy_, *_ = np.linalg.lstsq(A, bright[:, 1], rcond=None)
        Mi = np.array([[cx_[0], cx_[1]], [cy_[0], cy_[1]]]); org = np.array([cx_[2], cy_[2]])
    resid = bright[:, :2] - (A @ np.column_stack([cx_, cy_]))
    # cells: nearest node
    Y, X = np.indices(img.shape)
    f = np.linalg.solve(Mi, np.vstack([X.ravel() - org[0], Y.ravel() - org[1]]))
    I_, J_ = np.round(f[0]).astype(int), np.round(f[1]).astype(int)
    i0, j0 = I_.min(), J_.min(); ni, nj = I_.max() - i0 + 1, J_.max() - j0 + 1
    lab = (I_ - i0) * nj + (J_ - j0)
    P = np.bincount(lab, img.ravel(), ni * nj); N = np.bincount(lab, None, ni * nj)
    ii, jj = np.divmod(np.arange(ni * nj), nj); ii += i0; jj += j0
    full = N > 0.95 * np.abs(np.linalg.det(Mi))
    return {"i": ii[full].astype(float), "j": jj[full].astype(float), "P": P[full], "M": Mi, "org": org,
            "lattice_resid_px": float(np.sqrt(np.mean(resid ** 2))), "pitch_px": float(np.sqrt(abs(np.linalg.det(Mi))))}


SUB = (np.arange(6) + 0.5) / 6 - 0.5
DI, DJ = [a.ravel() for a in np.meshgrid(SUB, SUB)]


def model(q, i, j):
    """q: ci, cj, R, ratio, ang, A, a1, h1c, h1s, h2c, h2s, s, b   (lattice units, R in lattice units)."""
    ci, cj, R, ratio, ang, A0, a1, h1c, h1s, h2c, h2s, s, b = q
    x = i[:, None] + DI[None] - ci; y = j[:, None] + DJ[None] - cj
    ca, sa = np.cos(ang), np.sin(ang)
    u, v = ca * x + sa * y, -sa * x + ca * y
    r = np.sqrt(u ** 2 * ratio + v ** 2 / ratio)
    ph = np.arctan2(y, x)
    amp = A0 * (1 + h1c * np.cos(ph) + h1s * np.sin(ph) + h2c * np.cos(2 * ph) + h2s * np.sin(2 * ph)) * (1 + a1 * (r / R - 1))
    edge = 0.5 * special.erfc((r - R) / (np.sqrt(2) * max(abs(s), 1e-4) * R))
    return (amp * edge).mean(axis=1) + b


def fit(i, j, P, q0, sel_r=(0.7, 1.3)):
    ci, cj, R = q0[0], q0[1], q0[2]
    r = np.hypot(i - ci, j - cj) / R
    w = (r > sel_r[0]) & (r < sel_r[1])
    best = None
    for s0 in (0.003, 0.01, 0.02, 0.04):
        qq = list(q0); qq[11] = s0
        res = optimize.least_squares(lambda q: model(q, i[w], j[w]) - P[w], qq,
                                     x_scale=[0.05, 0.05, 0.05, 0.005, 0.3, abs(q0[5]) * 0.05, 0.1, 0.02, 0.02, 0.02, 0.02, 0.005, abs(q0[5]) * 0.01])
        if best is None or res.cost < best.cost:
            best = res
    J = best.jac; cov = np.linalg.pinv(J.T @ J) * 2 * best.cost / max(w.sum() - len(q0), 1)
    return best.x, np.sqrt(np.diag(cov)), float(np.std(best.fun)), w


def start(L):
    i, j, P = L["i"], L["j"], L["P"]
    lit = P > 0.3 * np.percentile(P, 95)
    ci, cj = np.average(i[lit], weights=P[lit]), np.average(j[lit], weights=P[lit])
    R = np.sqrt(lit.sum() / np.pi)
    A0 = np.median(P[lit & (np.hypot(i - ci, j - cj) > 0.8 * R)])
    return [ci, cj, R, 1.0, 0.3, A0, 0.0, 0, 0, 0, 0, 0.01, np.median(P[~lit])]


lines = []
res_all = {}
fig, ax = plt.subplots(1, 3, figsize=(17, 5))
for k_src, (name, d) in enumerate(RAW.items()):
    dark = read_frame(d / "dark.big")
    out = []
    for f in sorted(d.glob("light_*.big")):
        L = lenslet_powers(read_frame(f) - dark)
        q, e, rms, w = fit(L["i"], L["j"], L["P"], start(L))
        out.append({"file": f.name, "s": abs(q[11]), "s_err": e[11], "R_lenslets": q[2], "ratio": q[3], "a1": q[6], "rms_rel": rms / q[5],
                    "n_lenslets_fit": int(w.sum()), "lattice_resid_px": L["lattice_resid_px"], "pitch_px": L["pitch_px"], "q": q.tolist()})
        print(name, f.name, f"s = {abs(q[11]):.4f} +- {e[11]:.4f}  R = {q[2]:.3f} lenslets  ratio {q[3]:.4f}  rms/A {rms / q[5]:.3f}  n {w.sum()}", flush=True)
    s_ = np.array([o["s"] for o in out])
    # same-pipeline test on the last frame's geometry and noise
    rng = np.random.default_rng(3)
    inj = []
    qf = np.array(out[-1]["q"]); noise = out[-1]["rms_rel"] * qf[5]
    for s_true in (0.0, 0.01, 0.02, 0.04):
        rec = []
        for rep in range(4):
            qt = qf.copy(); qt[11] = max(s_true, 1e-4)
            Pm = model(qt, L["i"], L["j"]) + rng.normal(0, noise, len(L["i"]))
            qq, ee, _, _ = fit(L["i"], L["j"], Pm, start({"i": L["i"], "j": L["j"], "P": Pm}))
            rec.append(abs(qq[11]))
        inj.append({"s_true": s_true, "s_rec_mean": float(np.mean(rec)), "s_rec_sd": float(np.std(rec))})
    res_all[name] = {"frames": out, "s_mean": float(s_.mean()), "s_sd": float(s_.std(ddof=1)), "injection": inj}
    lines.append(f"SHS rim, {name}: s = {s_.mean():.4f} +- {s_.std(ddof=1):.4f} (sd over {len(s_)} frames) of the radius; "
                 f"R = {np.mean([o['R_lenslets'] for o in out]):.3f} lenslets; fit rms / level {np.mean([o['rms_rel'] for o in out]):.3f}; "
                 f"lattice residual {np.mean([o['lattice_resid_px'] for o in out]):.2f} px")
    lines.append("   injection (same geometry and noise): " + "; ".join(f"s_true {v['s_true']:.2f} -> {v['s_rec_mean']:.4f} +- {v['s_rec_sd']:.4f}" for v in inj))
    # figure: lenslet power vs radius, fitted model, and hard-edge model
    q = np.array(out[-1]["q"])
    ci, cj, R = q[0], q[1], q[2]
    ca, sa = np.cos(q[4]), np.sin(q[4]); x = L["i"] - ci; y = L["j"] - cj
    u, v = ca * x + sa * y, -sa * x + ca * y; r = np.sqrt(u ** 2 * q[3] + v ** 2 / q[3]) / R
    ph = np.arctan2(y, x)
    norm = q[5] * (1 + q[7] * np.cos(ph) + q[8] * np.sin(ph) + q[9] * np.cos(2 * ph) + q[10] * np.sin(2 * ph))
    sel = (r > 0.6) & (r < 1.4)
    c = ["#eb6834", "#c0392b"][k_src]
    ax[k_src].plot(r[sel], (L["P"][sel] - q[12]) / norm[sel], ".", ms=3, color="#6b6a63", label="lenslet power / azimuthal level (data)")
    ax[k_src].plot(r[sel], (model(q, L["i"][sel], L["j"][sel]) - q[12]) / norm[sel], ".", ms=2, color=c, label=f"model, rim sigma s = {abs(q[11]):.3f} R")
    q0 = q.copy(); q0[11] = 1e-4
    ax[k_src].plot(r[sel], (model(q0, L["i"][sel], L["j"][sel]) - q0[12]) / norm[sel], ".", ms=2, color="#2a78d6", alpha=0.5, label="same, hard rim (s = 0)")
    ax[k_src].set_xlabel("elliptical radius of the lenslet centre / R"); ax[k_src].set_ylabel("lenslet power / level at the rim (relative)")
    ax[k_src].set_title(f"({'ab'[k_src]}) {name}, {out[-1]['file']}", loc="left", fontsize=9); ax[k_src].legend(frameon=False, fontsize=7)
    ax[2].errorbar([v["s_true"] + 0.002 * k_src for v in inj], [v["s_rec_mean"] for v in inj], yerr=[v["s_rec_sd"] for v in inj], fmt="o-", color=c, label=f"injected, {name.split(',')[0]}")
    ax[2].axhline(s_.mean(), color=c, ls="--", lw=1, label=f"measured, {name.split(',')[0]}: {s_.mean():.4f}")
ax[2].plot([0, 0.04], [0, 0.04], ":", color="#6b6a63", label="recovered = true")
ax[2].set_xlabel("rim sigma injected [radius]"); ax[2].set_ylabel("rim sigma recovered [radius]")
ax[2].set_title("(c) same-pipeline test: synthetic lenslet powers with known rim", loc="left", fontsize=9); ax[2].legend(frameon=False, fontsize=7)
for a_ in ax:
    a_.grid(color="#e4e3dc", lw=0.6)
    for s_ in ("top", "right"):
        a_.spines[s_].set_visible(False)
fig.tight_layout(); fig.savefig(OUT / "shs_rim.png", dpi=105)
(OUT / "shs_rim.json").write_text(json.dumps(res_all, indent=1, default=float))
with (OUT / "rim_sensitivity.out").open("a") as fh:
    fh.write("\n".join(lines) + "\n")
print("\n".join(lines))
