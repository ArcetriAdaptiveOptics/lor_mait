"""A-28, 7 Nov 2026 (writing session, stored data only, no instrument): kl_check.py repeated with the prediction passed
through the SHS measurement (lenslet-averaged slopes + zonal least-squares reconstruction).

Same data, weights, modes (KL 2-29, N = 24), orientation (transposed, theta refitted) and fits as
data/20261107/a28_kl_check/kl_check.py (code copied, that folder not edited). Model variants for each IM column:
  point : KL surface (15 Oct IMCube x KLCmd_1um) sampled at the lenslet centres (bilinear) = kl_check;
  area  : surface averaged over each lenslet square (75 um side, 2D Simpson on 7 x 7 points);
  SW    : x and y slopes averaged over each lenslet square (surface difference across the lenslet edges, Simpson on
          7 points per edge), Southwell least-squares zonal reconstruction on the IM mask dilated by one lenslet
          (the SHSWorks valid set before the 1-lenslet erosion of dm_flatten_shs.set_mask), phase at the lenslet centres;
  Fried : same averaged slopes, Fried geometry (phase on the corners, centre = mean of 4 corners).
All variants: restricted to the IM mask, piston / tip / tilt removed by least squares on the mask (as the pipeline),
times the gain c. Which zonal algorithm SHSWorks uses (nRECType 2) is not documented: Southwell and Fried bracket it.

usage: python lenslet_kl_check.py -> lenslet_kl_check.out, lenslet_kl_check.json, fig_lenslet_*.png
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
from scipy.optimize import least_squares, minimize_scalar

OUT = Path(__file__).resolve().parent; ROOT = OUT.parents[2]
sys.path.insert(0, str(OUT))
from lenslet_tools import southwell, fried, subgrid, measure, dilate4, Q   # noqa: E402

PREDICTION = """PREDICTION written before running (7 Nov 2026; task brief + own estimate after recon_validation.out):
- brief (hypothesis 'lenslet averaging + zonal smoothing explains the residuals'): the concentric best c moves from
  1.91 / 1.89 (point model) to 1.97-2.01; the per-mode measured / predicted no longer falls with KL order; the map
  residual / signal drops from 0.151 / 0.219 towards the noise floor 0.098 / 0.045 (29 Oct / 6 Nov).
- own estimate written after the validation on pure Zernikes (recon_validation.out) and before this run: the
  measurement keeps the leading term of every polynomial EXACTLY (gain 1.0000 +- 0.001 for n = 2-7) and only adds
  lower-order terms (map error 2-10 % rms for n = 4-7); so the gain c and the per-mode amplitudes should move by
  < 1 %, i.e. the hypothesis is expected to FAIL for (a) and (b); some reduction of the map residual is possible."""

IMF = Path(__file__).resolve().parents[3] / "bench" / "IM_20261015_134515" / "IMCube.fits"   # copied from Downloads on 8 Nov 2026 (log 20261108 §3), same SHA-1
PITCH_MM = 0.075
K6, C6 = 0.8235, 1.987
R_MASK6 = 1.300
CASES = {"29 Oct": ROOT / "data/20261029/20261029_155552_kl_flatten",
         "6 Nov": ROOT / "data/20261106/20261106_173408_kl_flatten"}
KLC = json.loads((ROOT / "data/20261107/a28_kl_check/kl_check.json").read_text())
VAR = ["point", "area", "SW", "Fried"]
VLAB = {"point": "point-sampled at lenslet centres (kl_check)", "area": "surface averaged over the lenslet area",
        "SW": "lenslet-averaged slopes + Southwell reconstruction", "Fried": "lenslet-averaged slopes + Fried reconstruction"}
log = []


def p(*a):
    s = " ".join(str(x) for x in a); print(s, flush=True); log.append(s)


def dihedral(i, s, t):
    if i & 4:
        s, t = t, s
    if i & 2:
        t = -t
    if i & 1:
        s = -s
    return s, t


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
    iy, ix = np.nonzero(mask)
    m = np.pad(mask, 1)
    edge = mask & ~(m[:-2, 1:-1] & m[2:, 1:-1] & m[1:-1, :-2] & m[1:-1, 2:])
    ey, ex = np.nonzero(edge)
    r0 = np.hypot(ex - ix.mean(), ey - iy.mean())
    sel = r0 > 0.6 * r0.max()
    xc, yc, rb = circle_fit(ex[sel].astype(float), ey[sel].astype(float))
    return dict(im=im, mask=mask, modes=np.array(meta["modes"]), poke=np.array(meta["poke_um"]),
                sig1=float(summ["before"]["noise_rms_nm"]), xc=xc, yc=yc, R_out=rb + 0.5, n=int(mask.sum()))


class Model:
    def __init__(self, W, valid, cx, cy, R0, C):
        self.W, self.cx, self.cy, self.R0, self.C = W, cx, cy, R0, C
        self.Rset = dilate4(C["mask"])
        iy, ix = [a.astype(float) for a in np.nonzero(self.Rset)]
        self.inm = C["mask"][self.Rset]
        self.X, self.Y = subgrid(ix, iy)
        self.SWr, self.FRr = southwell(self.Rset), fried(self.Rset)
        mx, my = ix[self.inm], iy[self.inm]
        P = np.column_stack([np.ones_like(mx), mx - mx.mean(), my - my.mean()])
        self.Pp = P @ np.linalg.pinv(P)
        self.valid = valid.astype(float)

    def shapes(self, ku, kv, th, du, dv, D=4):
        """dict variant -> (n_mask, n_modes) nm per um before c; plus fraction of sub-samples inside the Fizeau pupil."""
        s = (self.X - self.C["xc"]) / self.C["R_out"]; t = (self.Y - self.C["yc"]) / self.C["R_out"]
        s, t = dihedral(D, ku * s, kv * t)
        a = math.radians(th)
        u = math.cos(a) * s - math.sin(a) * t + du
        v = math.sin(a) * s + math.cos(a) * t + dv
        px, py = (self.cx + self.R0 * u).ravel(), (self.cy + self.R0 * v).ravel()
        V = np.stack([map_coordinates(self.W[:, :, j], [py, px], order=1, mode="nearest") for j in range(self.W.shape[2])], -1)
        V = V.reshape(self.X.shape + (self.W.shape[2],))
        inside = float(np.mean(map_coordinates(self.valid, [py, px], order=1) > 0.99))
        M = measure(V)
        sl = np.vstack([M["sx"], M["sy"]])
        out = {"point": M["point"], "area": M["area"], "SW": self.SWr @ sl, "Fried": self.FRr @ sl}
        out = {k: v[self.inm] for k, v in out.items()}
        return {k: (v - self.Pp @ v) * 1e3 for k, v in out.items()}, inside


def rms(v, axis=0):
    return np.sqrt(np.mean(np.asarray(v) ** 2, axis=axis))


def slope_vs_order(x, y):
    """straight line y = a + b x; b with SE from the scatter (real, not formal)."""
    A = np.column_stack([np.ones_like(x), x]); coef, res, *_ = np.linalg.lstsq(A, y, rcond=None)
    r = y - A @ coef; s2 = r @ r / (len(x) - 2)
    cov = s2 * np.linalg.inv(A.T @ A)
    return coef[1], math.sqrt(cov[1, 1])


def main():
    for line in PREDICTION.splitlines():
        p(line)
    IM, valid, cx, cy, R0 = load_fizeau()
    KL = fits.getdata(ROOT / "bench/KL_20261015/KLCmd_1um.fits").astype(float)
    res, figd = {}, {}
    for name, d in CASES.items():
        C = load_case(d)
        modes = C["modes"]
        W = (IM @ (KL[modes].T * 1e6)).reshape(IM.shape[0], IM.shape[1], len(modes))
        meas = C["im"]; sig_col = C["sig1"] / (2 * C["poke"]); wcol = 1 / sig_col
        use = modes >= 2; NU = int(use.sum())
        g_deb = np.sqrt(np.clip(rms(meas) ** 2 - sig_col ** 2, 0, None))
        R_mm = C["R_out"] * PITCH_MM
        k_pred = K6 * R_mm / R_MASK6
        kc = KLC[name]; sgn = kc["sign"]; th0 = kc["theta_deg"]
        M = Model(W, valid, cx, cy, R0, C)
        sigtot = math.sqrt(np.sum(meas[:, use] ** 2))
        noisetot = math.sqrt(np.sum(sig_col[use] ** 2) * meas.shape[0])
        p(f"\n===== {name}: {d.relative_to(ROOT)} =====")
        p(f"IM {meas.shape}, mask {C['n']} lenslets, reconstruction set {int(M.Rset.sum())} lenslets (mask dilated by 1),"
          f" R_out {C['R_out']:.2f} lenslets = {R_mm:.3f} mm; k_pred {k_pred:.4f}; orientation T, theta {th0:+.0f} deg, sign {sgn:+.0f}"
          f" (from kl_check); noise-only residual / signal {noisetot/sigtot:.3f}")

        # 0. effect of the measurement alone at fixed parameters (k_pred, c = 1.987)
        sh, ins = M.shapes(k_pred, k_pred, th0, 0, 0)
        p(f"\n0. Model maps at the 6 Nov parameters (k {k_pred:.4f}, theta {th0:+.0f}); fraction of sub-samples inside the Fizeau"
          f" valid pupil {ins:.4f}")
        p("   mode   rms point   area/point   SW/point   Fried/point (rms ratio)  | LS amplitude of variant on point:  area  SW  Fried"
          "  | rms(variant - point)/rms(point): area SW Fried")
        eff = {}
        for v in VAR:
            eff[v] = dict(rms_ratio=rms(sh[v]) / rms(sh["point"]),
                          ls=np.array([sh[v][:, j] @ sh["point"][:, j] / (sh["point"][:, j] @ sh["point"][:, j]) for j in range(len(modes))]),
                          diff=rms(sh[v] - sh["point"]) / rms(sh["point"]))
        for j, m in enumerate(modes):
            p(f"   KL{m:3d} {rms(sh['point'][:, j]):9.0f}   " + "  ".join(f"{eff[v]['rms_ratio'][j]:9.4f}" for v in VAR[1:]) + "      | "
              + "  ".join(f"{eff[v]['ls'][j]:.4f}" for v in VAR[1:]) + "  | " + "  ".join(f"{eff[v]['diff'][j]:.4f}" for v in VAR[1:]))
        for v in VAR[1:]:
            p(f"   {v:5s}: KL 2-29 rms ratio mean {eff[v]['rms_ratio'][use].mean():.4f} (range {eff[v]['rms_ratio'][use].min():.4f}-"
              f"{eff[v]['rms_ratio'][use].max():.4f}); LS amplitude mean {eff[v]['ls'][use].mean():.4f}; map change {eff[v]['diff'][use].mean():.4f}")

        # A. fixed parameters: measured / predicted per mode, for each variant
        p(f"\nA. Measured / predicted per mode at the 6 Nov parameters (k {k_pred:.4f}, c {C6}, theta {th0:+.0f}, concentric)")
        A_res = {}
        for v in VAR:
            pr = sgn * C6 * sh[v]
            ratio = g_deb / rms(pr)
            amp = np.array([meas[:, j] @ pr[:, j] / (pr[:, j] @ pr[:, j]) for j in range(len(modes))])
            relres = math.sqrt(np.sum((meas[:, use] - pr[:, use]) ** 2)) / sigtot
            b, eb = slope_vs_order(modes[use].astype(float), amp[use])
            A_res[v] = dict(ratio=ratio, amp=amp, relres=relres, slope=b, eslope=eb)
            p(f"   {v:5s}: RMS ratio mean {ratio[use].mean():.4f} SD {ratio[use].std(ddof=1):.4f}; LS amplitude mean {amp[use].mean():.4f}"
              f" SD {amp[use].std(ddof=1):.4f}; trend of LS amplitude vs KL index {b*10:+.4f} +- {eb*10:.4f} per 10 modes;"
              f" residual / signal {relres:.4f}")

        # B. concentric fit (c, k), theta fixed: c linear, k by 1D minimisation; jackknife over modes
        def conc(v, sel=use, th=th0):
            def chi_k(k):
                s_, _ = M.shapes(k, k, th, 0, 0)
                a_ = (s_[v][:, sel] * wcol[sel]).ravel(); b_ = (meas[:, sel] * wcol[sel]).ravel()
                cc = a_ @ b_ / (a_ @ a_)
                return float(np.sum((b_ - cc * a_) ** 2)), cc, s_[v]
            r = minimize_scalar(lambda k: chi_k(k)[0], bounds=(k_pred - 0.06, k_pred + 0.06), method="bounded",
                                options=dict(xatol=1e-5))
            chi, cc, s_ = chi_k(r.x)
            return r.x, cc, chi, s_
        p("\nB. Concentric free fit (c, k), theta fixed, weights 1/column noise, KL 2-29; error = jackknife over the 24 modes (real)")
        B_res = {}
        for v in VAR:
            k_, c_, chi, s_ = conc(v)
            pr = c_ * s_
            dof = NU * meas.shape[0] - 2
            relres = math.sqrt(np.sum((meas[:, use] - pr[:, use]) ** 2)) / sigtot
            amp = np.array([meas[:, j] @ pr[:, j] / (pr[:, j] @ pr[:, j]) for j in range(len(modes))])
            ratio = g_deb / rms(pr)
            b, eb = slope_vs_order(modes[use].astype(float), amp[use])
            jk = []
            for drop in np.nonzero(use)[0]:
                sel = use.copy(); sel[drop] = False
                kk, cc_, _, _ = conc(v, sel)
                jk.append((kk, cc_))
            jk = np.array(jk); nj = len(jk)
            ek = math.sqrt((nj - 1) / nj * np.sum((jk[:, 0] - jk[:, 0].mean()) ** 2))
            ec = math.sqrt((nj - 1) / nj * np.sum((jk[:, 1] - jk[:, 1].mean()) ** 2))
            B_res[v] = dict(k=k_, c=c_, ek=ek, ec=ec, chi2=chi, dof=dof, relres=relres, amp=amp, ratio=ratio, slope=b, eslope=eb,
                            Rcal=R_mm / k_)
            p(f"   {v:5s}: c = {c_:+.4f} +- {ec:.4f}, k = {k_:.4f} +- {ek:.4f} (pupil radius on the SHS R_out/k = {R_mm/k_:.4f} mm);"
              f" chi2/dof {chi/dof:.2f}; residual / signal {relres:.4f}; LS amplitude per mode mean {amp[use].mean():.4f} SD"
              f" {amp[use].std(ddof=1):.4f}, trend {b*10:+.4f} +- {eb*10:.4f} per 10 KL modes")
        p(f"   kl_check (point) for reference: c {kc['fits']['concentric c, k']['q']['c']:+.4f}, k {kc['fits']['concentric c, k']['q']['ku']:.4f},"
          f" residual {kc['fits']['concentric c, k']['rel']:.4f}")

        # C. full fits (c, k, theta, decentre) and (c, k_u, k_v, theta, decentre)
        def fitit(v, free, x0):
            def unpack(x):
                q = dict(c=sgn * C6, ku=k_pred, kv=k_pred, th=th0, du=0.0, dv=0.0); q.update(dict(zip(free, x)))
                if "k" in q:
                    q["ku"] = q["kv"] = q["k"]
                return q
            def f(x):
                q = unpack(x); s_, _ = M.shapes(q["ku"], q["kv"], q["th"], q["du"], q["dv"])
                return ((meas[:, use] - q["c"] * s_[v][:, use]) * wcol[use]).ravel()
            r = least_squares(f, x0, x_scale="jac")
            chi = float(r.fun @ r.fun); dof = r.fun.size - len(x0)
            q = unpack(r.x); s_, _ = M.shapes(q["ku"], q["kv"], q["th"], q["du"], q["dv"])
            pr = q["c"] * s_[v]
            amp = np.array([meas[:, j] @ pr[:, j] / (pr[:, j] @ pr[:, j]) for j in range(len(modes))])
            return q, chi, dof, math.sqrt(np.sum((meas[:, use] - pr[:, use]) ** 2)) / sigtot, amp
        C_res = {}
        for lab, free in (("c, k, theta, decentre", ["c", "k", "th", "du", "dv"]),
                          ("c, k_u, k_v, theta, decentre", ["c", "ku", "kv", "th", "du", "dv"])):
            p(f"\nC. Free fit ({lab}), KL 2-29, weights 1/column noise")
            C_res[lab] = {}
            for v in ("point", "SW", "Fried", "area"):
                x0 = [sgn * C6, k_pred, th0, 0, 0] if "k" in free else [sgn * C6, k_pred, k_pred, th0, 0, 0]
                q, chi, dof, rel, amp = fitit(v, free, x0)
                C_res[lab][v] = dict(q=q, chi2=chi, dof=dof, rel=rel, amp_mean=float(amp[use].mean()))
                p(f"   {v:5s}: c {q['c']:+.4f}, k_u {q['ku']:.4f}, k_v {q['kv']:.4f} (k_v/k_u {q['kv']/q['ku']:.4f}), theta {q['th']:+.3f},"
                  f" du {q['du']:+.4f}, dv {q['dv']:+.4f}; chi2/dof {chi/dof:.2f}; residual / signal {rel:.4f}")
            ref = kc["fits"][lab]
            p(f"   kl_check (point): c {ref['q']['c']:+.4f}, k_u {ref['q']['ku']:.4f}, k_v {ref['q']['kv']:.4f}, chi2/dof {ref['chi2']/ref['dof']:.2f},"
              f" residual {ref['rel']:.4f}")

        # D. k scan, concentric, c refitted
        ks = np.linspace(k_pred - 0.12, k_pred + 0.12, 25); scan = {v: [] for v in VAR}
        for kk in ks:
            s_, _ = M.shapes(kk, kk, th0, 0, 0)
            for v in VAR:
                a_ = (s_[v][:, use] * wcol[use]).ravel(); b_ = (meas[:, use] * wcol[use]).ravel()
                cc = a_ @ b_ / (a_ @ a_)
                scan[v].append((kk, cc, math.sqrt(np.sum((meas[:, use] - cc * s_[v][:, use]) ** 2)) / sigtot))
        scan = {v: np.array(x) for v, x in scan.items()}
        res[name] = dict(n_mask=C["n"], n_rec=int(M.Rset.sum()), R_out_mm=R_mm, k_pred=k_pred, noise_rel=noisetot / sigtot,
                         effect={v: {kk: np.asarray(x).tolist() for kk, x in e.items()} for v, e in eff.items()},
                         fixed={v: dict(ratio=x["ratio"].tolist(), amp=x["amp"].tolist(), relres=x["relres"], slope=x["slope"],
                                        eslope=x["eslope"]) for v, x in A_res.items()},
                         concentric={v: {kk: (x.tolist() if isinstance(x, np.ndarray) else float(x)) for kk, x in b.items()}
                                     for v, b in B_res.items()},
                         full={lab: {v: dict(q={a: float(b) for a, b in x["q"].items()}, chi2=x["chi2"], dof=x["dof"], rel=x["rel"],
                                             amp_mean=x["amp_mean"]) for v, x in d_.items()} for lab, d_ in C_res.items()},
                         kscan={v: x.tolist() for v, x in scan.items()}, modes=modes.tolist())
        figd[name] = dict(modes=modes, use=use, eff=eff, A=A_res, B=B_res, scan=scan, k_pred=k_pred, noise=noisetot / sigtot,
                          kc=kc, C=C)
    (OUT / "lenslet_kl_check.json").write_text(json.dumps(res, indent=1, default=float))
    figures(figd)
    (OUT / "lenslet_kl_check.out").write_text("\n".join(log) + "\n", encoding="utf-8")


def figures(F):
    col = {"point": "k", "area": "C2", "SW": "C0", "Fried": "C1"}
    mk = {"point": "o", "area": "D", "SW": "s", "Fried": "^"}
    # 1. per mode
    fig, ax = plt.subplots(3, 2, figsize=(15, 11), sharex="col")
    for c_, (name, f) in enumerate(F.items()):
        m = f["modes"]; use = f["use"]; x = m[use]
        a = ax[0, c_]
        for v in ("area", "SW", "Fried"):
            a.plot(x, f["eff"][v]["ls"][use], mk[v], color=col[v], mfc="none", label=f"{VLAB[v]} / point-sampled")
        a.axhline(1, color="k", lw=0.8)
        a.set_ylabel("amplitude of the lenslet model\nrelative to the point model")
        a.set_title(f"({'ab'[c_]}) {name}: effect of the SHS measurement on the predicted maps (same k = {f['k_pred']:.3f}, no fit)", fontsize=9.5)
        a.grid(alpha=0.3); a.legend(fontsize=7.5); a.set_ylim(0.96, 1.02)
        b = ax[1, c_]
        for v in VAR:
            b.plot(x, f["A"][v]["amp"][use], mk[v], color=col[v], mfc="none" if v != "point" else col[v], ms=5,
                   label=f"{VLAB[v]}: trend {f['A'][v]['slope']*10:+.3f} +- {f['A'][v]['eslope']*10:.3f} per 10 modes")
        b.axhline(1, color="k", lw=0.8)
        b.set_ylabel("measured / predicted\n(least-squares amplitude per mode)")
        b.set_title(f"({'cd'[c_]}) {name}: measured / predicted with the 6 Nov parameters (k {f['k_pred']:.3f}, c {C6}), no fit", fontsize=9.5)
        b.grid(alpha=0.3); b.legend(fontsize=7); b.set_ylim(0.85, 1.1)
        e = ax[2, c_]
        for v in VAR:
            B = f["B"][v]
            e.plot(x, B["amp"][use], mk[v], color=col[v], mfc="none" if v != "point" else col[v], ms=5,
                   label=f"{VLAB[v]}: c {abs(B['c']):.3f} +- {B['ec']:.3f}, k {B['k']:.4f}, trend {B['slope']*10:+.3f} +- {B['eslope']*10:.3f}/10 modes")
        e.axhline(1, color="k", lw=0.8)
        e.set_ylabel("measured / predicted\n(least-squares amplitude per mode)")
        e.set_title(f"({'ef'[c_]}) {name}: same after the free concentric fit of c and k of each model", fontsize=9.5)
        e.grid(alpha=0.3); e.legend(fontsize=7); e.set_ylim(0.85, 1.1)
        e.set_xlabel("KL mode index (0-based; KL 0-1 tip/tilt excluded)")
    fig.tight_layout(); fig.savefig(OUT / "fig_lenslet_gain_per_mode.png", dpi=105); plt.close(fig)

    # 2. k scan
    fig, ax = plt.subplots(1, 2, figsize=(14, 5))
    for name, f in F.items():
        ls_ = "-" if name == "29 Oct" else "--"
        for v in ("point", "SW", "area"):
            s = f["scan"][v]
            ax[0].plot(s[:, 0], s[:, 2], ls_, color=col[v], label=f"{name}, {VLAB[v]}")
            ax[1].plot(s[:, 0], np.abs(s[:, 1]), ls_, color=col[v], label=f"{name}, {VLAB[v]}")
        ax[0].axhline(f["noise"], color="0.5", ls=ls_, lw=0.8, label=f"{name}: residual expected from noise alone ({f['noise']:.3f})")
        ax[0].axvline(f["k_pred"], color="r", ls=ls_, lw=0.8, label=f"{name}: k predicted from the 6 Nov Zernike runs")
    ax[1].axhline(2.0, color="r", ls=":", label="c = 2 expected (surface -> wavefront)")
    ax[0].set_xlabel("relative radius k of the SHS used area in the Fizeau pupil"); ax[0].set_ylabel("rms(measured - model) / rms(measured), KL 2-29")
    ax[1].set_xlabel("relative radius k of the SHS used area in the Fizeau pupil"); ax[1].set_ylabel("best gain c at each k (SHS wavefront / DM surface)")
    ax[0].set_title("(a) Map residual of the whole interaction matrix vs k (concentric, c refitted)", fontsize=9.5)
    ax[1].set_title("(b) Gain c that best matches the interaction matrix at each k", fontsize=9.5)
    for a in ax:
        a.grid(alpha=0.3); a.legend(fontsize=6.5)
    ax[0].set_ylim(0, 0.6)
    fig.tight_layout(); fig.savefig(OUT / "fig_lenslet_k_scan.png", dpi=110); plt.close(fig)


if __name__ == "__main__":
    main()
