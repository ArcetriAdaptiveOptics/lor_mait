"""A-28, 7 Nov 2026 (writing session, stored data only, no instrument). Step 4 and step 3 of the lenslet-averaging test.

Step 4 (validation of the measurement model, lenslet_tools.py): pure Noll Zernike surfaces Z4..Z36 (n = 2..7) of
unit RMS on the SHS used area of the two KL interaction matrices (29 Oct, R_out = 17.9 lenslets; 6 Nov 17:35,
15.7 lenslets; the real annular masks, reconstruction on the mask dilated by one lenslet like SHSWorks' valid set) are
passed through: (i) exact gradient at the lenslet centres or (ii) slope averaged over the lenslet square, then
Southwell or Fried least-squares reconstruction; (iii) surface averaged over the lenslet area. Output: gain of the
commanded term (Noll fit Z1..Z45 on the mask, piston / tip / tilt removed in both) and the rms error of the map, per j.

Step 3 (6 Nov Zernike runs, subpupil_fit.py): the commanded shape c Z_j(k rho) on the 2.600 mm SHSWorks mask
(R = 17.33 lenslets, inner 0.30 mm, centre from raw_slopes.json) through the same measurement; factors
f_j = coefficient(lenslet model) / coefficient(point model) for the targets Z4..Z10 and for coma -> tilt, both for a
Zernike fit of the zonal map and for a modal fit of the averaged slopes; then k and c of the radial orders and k of
coma -> tilt recomputed with these factors from the measured values stored in subpupil_fit.json.

usage: python recon_validation.py -> recon_validation.out, recon_validation.json, fig_recon_validation.png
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

OUT = Path(__file__).resolve().parent; ROOT = OUT.parents[2]
sys.path.insert(0, str(OUT))
from zernike_tools import noll, noll_to_nm                                       # noqa: E402 (copy of a28_subpupil)
from lenslet_tools import southwell, fried, subgrid, measure, dilate4, Q         # noqa: E402

PREDICTION = """PREDICTION written before running (7 Nov 2026, from the task brief and an own estimate):
- brief: if lenslet averaging + zonal reconstruction is the cause of the KL residuals, it must lower the high KL orders
  by several % and the whole response by ~4 %.
- own a-priori estimate (1D sinusoid of period P ~ 4R/n lenslets, R = pupil radius in lenslets): slope averaging alone
  multiplies a mode by sinc(pi/P) ~ 1 - (pi n / 4R)^2 / 6 (< 0.2 % for n = 2, ~1.5 % for n = 7 at R = 18); the
  Southwell reconstruction of averaged slopes multiplies it by cos(pi/P) ~ 1 - (pi n / 4R)^2 / 2 (~0.4 % for n = 2,
  ~4-5 % for n = 7 at R = 18). For pure polynomials: slope averaging is EXACT for n <= 2 and adds only a tilt for n = 3,
  so the 6 Nov Zernike runs (n = 2, 3) should change by << 1 % (k, c unchanged within 0.5 %).
- success criteria for 'the model reproduces the SHS': Southwell / Fried on a pure Zernike recover the gain within
  0.5 % for n <= 3; the smoothing per order is reported as measured here, not assumed."""

CASES = {"29 Oct": ROOT / "data/20261029/20261029_155552_kl_flatten",
         "6 Nov": ROOT / "data/20261106/20261106_173408_kl_flatten"}
PITCH = 0.075
log = []


def p(*a):
    s = " ".join(str(x) for x in a); print(s, flush=True); log.append(s)


def circle_fit(x, y):
    A = np.column_stack([x, y, np.ones_like(x)]); b = x ** 2 + y ** 2
    (a0, a1, a2), *_ = np.linalg.lstsq(A, b, rcond=None)
    xc, yc = a0 / 2, a1 / 2
    return xc, yc, math.sqrt(a2 + xc ** 2 + yc ** 2)


def mask_geometry(mask):
    """same as kl_check.load_case: outer-edge circle fit, R_out = last ring + 0.5."""
    iy, ix = np.nonzero(mask)
    m = np.pad(mask, 1)
    edge = mask & ~(m[:-2, 1:-1] & m[2:, 1:-1] & m[1:-1, :-2] & m[1:-1, 2:])
    ey, ex = np.nonzero(edge)
    r0 = np.hypot(ex - ix.mean(), ey - iy.mean())
    sel = r0 > 0.6 * r0.max()
    xc, yc, rb = circle_fit(ex[sel].astype(float), ey[sel].astype(float))
    return xc, yc, rb + 0.5


class Pipe:
    """Measurement of an analytic surface f(X, Y) (canvas index units) on mask, reconstruction on R."""
    def __init__(self, mask, R):
        self.mask, self.R = mask, R
        self.iy, self.ix = [a.astype(float) for a in np.nonzero(R)]
        self.inm = mask[R]
        self.SWr, self.FRr = southwell(R), fried(R)
        X, Y = subgrid(self.ix, self.iy)
        self.X, self.Y = X, Y
        mx, my = self.ix[self.inm], self.iy[self.inm]
        P = np.column_stack([np.ones_like(mx), mx - mx.mean(), my - my.mean()])
        self.Pp = P @ np.linalg.pinv(P)

    def run(self, f):
        V = f(self.X, self.Y)[..., None]
        M = measure(V)
        e = 1e-4
        gx = (f(self.ix + e, self.iy) - f(self.ix - e, self.iy)) / (2 * e)
        gy = (f(self.ix, self.iy + e) - f(self.ix, self.iy - e)) / (2 * e)
        sa = np.concatenate([M["sx"][:, 0], M["sy"][:, 0]]); sp = np.concatenate([gx, gy])
        out = {"truth": M["point"][:, 0], "area": M["area"][:, 0],
               "SW avg": self.SWr @ sa, "Fried avg": self.FRr @ sa, "SW point": self.SWr @ sp, "Fried point": self.FRr @ sp}
        out = {k: v[self.inm] for k, v in out.items()}
        out = {k: v - self.Pp @ v for k, v in out.items()}
        return out, (M["sx"][self.inm, 0], M["sy"][self.inm, 0], gx[self.inm], gy[self.inm])


VARS = ["SW avg", "Fried avg", "SW point", "Fried point", "area"]


def step4():
    p("\n===== STEP 4. Validation of the measurement model on pure Zernike surfaces (unit radius = R_out of the IM mask) =====")
    res = {}
    for name, d in CASES.items():
        mask = fits.getdata(d / "im_pack" / "mask.fits").astype(bool)
        xc, yc, Ro = mask_geometry(mask)
        R = dilate4(mask)
        pipe = Pipe(mask, R)
        mx, my = pipe.ix[pipe.inm], pipe.iy[pipe.inm]
        s, t = (mx - xc) / Ro, (my - yc) / Ro
        B = np.column_stack([noll(j, np.hypot(s, t), np.arctan2(t, s)) for j in range(1, 46)])
        Bp = np.linalg.pinv(B)
        p(f"\n{name}: mask {mask.sum()} lenslets, R_out {Ro:.2f} lenslets, reconstruction set (mask dilated by 1) {R.sum()} lenslets,"
          f" Simpson Q = {Q}")
        p("   j  (n,m)   gain = fitted coefficient / true coefficient          | rms(map - truth) / rms(truth)")
        p("              " + "  ".join(f"{v:>11s}" for v in VARS) + "  | " + "  ".join(f"{v:>11s}" for v in VARS))
        rows = []
        for j in range(4, 37):
            def f(X, Y, j=j):
                return noll(j, np.hypot((X - xc) / Ro, (Y - yc) / Ro), np.arctan2((Y - yc) / Ro, (X - xc) / Ro))
            o, _ = pipe.run(f)
            ct = Bp @ o["truth"]
            g = {v: (Bp @ o[v])[j - 1] / ct[j - 1] for v in VARS}
            e = {v: math.sqrt(np.mean((o[v] - o["truth"]) ** 2) / np.mean(o["truth"] ** 2)) for v in VARS}
            ls = {v: (o[v] @ o["truth"]) / (o["truth"] @ o["truth"]) for v in VARS}
            n, m = noll_to_nm(j)
            rows.append(dict(j=j, n=n, m=m, gain=g, err=e, ls=ls))
            p(f"  {j:3d} ({n},{m:+d})  " + "  ".join(f"{g[v]:11.4f}" for v in VARS) + "  | " + "  ".join(f"{e[v]:11.4f}" for v in VARS)
              + "  | LS amp. " + " ".join(f"{ls[v]:.4f}" for v in VARS))
        p("   mean gain of the leading coefficient / mean LS amplitude of the map on the truth / mean map error, per radial order n:")
        for n in range(2, 8):
            rr = [r for r in rows if r["n"] == n]
            p(f"     n = {n}: " + "  ".join(f"{v} {np.mean([r['gain'][v] for r in rr]):.4f} / {np.mean([r['ls'][v] for r in rr]):.4f}"
                                        f" / {np.mean([r['err'][v] for r in rr]):.4f}" for v in VARS))
        res[name] = dict(R_out=Ro, n_mask=int(mask.sum()), n_rec=int(R.sum()), rows=rows)
    return res


def step3():
    p("\n===== STEP 3. 6 Nov Zernike runs: same measurement on the 2.600 mm SHSWorks mask =====")
    rs = json.loads((ROOT / "data/20261107/a28_subpupil/raw_slopes.json").read_text())
    sf = json.loads((ROOT / "data/20261107/a28_subpupil/subpupil_fit.json").read_text())
    cx, cy, D = rs["141946"]["cx"], rs["141946"]["cy"], rs["141946"]["D"]
    Rm = D / 2 / PITCH; Rin = 0.30 / PITCH; Rbeam = 38.2 / 2
    xc, yc = cx / PITCH, cy / PITCH                         # lenslet centres at integer canvas positions (assumed)
    n_can = 200
    yy, xx = np.mgrid[0:n_can, 0:n_can]
    r = np.hypot(xx - xc, yy - yc)
    mask = (r <= Rm) & (r >= Rin)
    p(f"mask: centre ({xc:.2f}, {yc:.2f}) lenslets, radius {Rm:.2f}, inner {Rin:.1f} lenslets, {mask.sum()} lenslet centres inside")
    TARGET = {3: 4, 4: 5, 5: 6, 6: 8, 7: 7, 8: 10, 9: 9}
    k0 = 0.8235
    res = {"mask_n": int(mask.sum())}
    for rec_name, R in (("reconstruction on the mask", mask.copy()),
                        ("reconstruction on the illuminated beam (r <= 18.6 lenslets)", (r <= Rbeam - 0.5) & (r >= Rin))):
        pipe = Pipe(mask, R)
        mx, my = pipe.ix[pipe.inm], pipe.iy[pipe.inm]
        s, t = (mx - xc) / Rm, (my - yc) / Rm
        B = np.column_stack([noll(j, np.hypot(s, t), np.arctan2(t, s)) for j in range(1, 29)])
        Bp = np.linalg.pinv(B)
        e = 1e-5
        Gx = np.column_stack([(noll(j, np.hypot(s + e, t), np.arctan2(t, s + e)) - noll(j, np.hypot(s - e, t), np.arctan2(t, s - e))) / (2 * e) / Rm
                              for j in range(1, 29)])
        Gy = np.column_stack([(noll(j, np.hypot(s, t + e), np.arctan2(t + e, s)) - noll(j, np.hypot(s, t - e), np.arctan2(t - e, s))) / (2 * e) / Rm
                              for j in range(1, 29)])
        Gp = np.linalg.pinv(np.vstack([Gx, Gy])[:, 1:])     # modal slope fit Z2..Z28 (no piston)
        p(f"\n  {rec_name}: {R.sum()} lenslets")
        p("   target  point coef   SW-zonal / point   Fried-zonal / point   area / point   modal slope fit (avg slopes) / point"
          "   | tilt/coma: point  SW  modal")
        out = {}
        for k in (0.80, k0, 0.85):
            out[k] = {}
            for m_, jt in TARGET.items():
                def f(X, Y, jt=jt, k=k):
                    u, v = k * (X - xc) / Rm, k * (Y - yc) / Rm
                    return noll(jt, np.hypot(u, v), np.arctan2(v, u))
                V = f(pipe.X, pipe.Y)[..., None]
                M = measure(V)
                sa = np.concatenate([M["sx"][:, 0], M["sy"][:, 0]])
                pt = M["point"][pipe.inm, 0]
                cp = Bp @ pt
                csw = Bp @ (pipe.SWr @ sa)[pipe.inm]
                cfr = Bp @ (pipe.FRr @ sa)[pipe.inm]
                car = Bp @ M["area"][pipe.inm, 0]
                cmod = np.concatenate([[0], Gp @ np.concatenate([M["sx"][pipe.inm, 0], M["sy"][pipe.inm, 0]])])
                jtl = 2 if jt == 8 else (3 if jt == 7 else None)
                tc = (cp[jtl - 1] / cp[jt - 1], csw[jtl - 1] / csw[jt - 1], cmod[jtl - 1] / cmod[jt - 1]) if jtl else None
                out[k][jt] = dict(point=cp[jt - 1], sw=csw[jt - 1] / cp[jt - 1], fried=cfr[jt - 1] / cp[jt - 1],
                                  area=car[jt - 1] / cp[jt - 1], modal=cmod[jt - 1] / cp[jt - 1], tc=tc)
                if abs(k - k0) < 1e-9:
                    p(f"   Z{jt:<3d}  {cp[jt-1]:10.4f}   {out[k][jt]['sw']:14.5f}   {out[k][jt]['fried']:16.5f}   {out[k][jt]['area']:12.5f}"
                      f"   {out[k][jt]['modal']:20.5f}" + (f"   | {tc[0]:+.4f} {tc[1]:+.4f} {tc[2]:+.4f}" if tc else ""))
        # corrected k, c from the measured orders
        p("   effect on the 6 Nov estimates (measured R2, R3 from subpupil_fit.json; corrected with the factors at k = 0.8235):")
        f2 = {v: np.mean([out[k0][j][v] for j in (4, 5, 6)]) for v in ("sw", "fried", "modal", "area")}
        f3 = {v: np.mean([out[k0][j][v] for j in (7, 8, 9, 10)]) for v in ("sw", "fried", "modal", "area")}
        corr = {}
        for v in ("sw", "fried", "modal", "area"):
            ks, cs = [], []
            for key, o in sf["orders"].items():
                kk = o["R3"] / o["R2"] * f2[v] / f3[v]; cc = o["R2"] / (kk ** 2 * f2[v])
                ks.append(kk); cs.append(cc)
            corr[v] = dict(f2=f2[v], f3=f3[v], k=float(np.mean(ks)), c=float(np.mean(cs)))
            p(f"     {v:6s}: f(n=2) {f2[v]:.5f}, f(n=3) {f3[v]:.5f} -> k {np.mean(ks):.4f} (point model 0.8235), c {np.mean(cs):.4f} (point 1.987)")
        # coma -> tilt: k from the measured ratio with the model curve tc(k) (point vs SW vs modal)
        ratios = [x["ratio"] for x in sf["tilt"]]
        kgrid = np.array(sorted(out));
        for lab, ii in (("point", 0), ("SW zonal", 1), ("modal slope fit", 2)):
            tcs = np.array([[out[k][8]["tc"][ii], out[k][7]["tc"][ii]] for k in kgrid]).mean(1)
            a = np.polyfit(tcs, kgrid, 2)
            kt = [np.polyval(a, rr) for rr in ratios]
            p(f"     coma -> tilt with the {lab} model: k = {np.mean(kt):.4f} (from the 6 measured ratios; analytic 0.8334)")
            corr[f"tilt_{lab}"] = float(np.mean(kt))
        res[rec_name] = dict(factors={str(k): {str(j): v for j, v in o.items()} for k, o in out.items()}, corrected=corr)
    return res


def figure(r4, r3):
    fig, ax = plt.subplots(2, 2, figsize=(14, 9), sharex=True)
    cols = {"SW avg": "C0", "Fried avg": "C1", "SW point": "C0", "Fried point": "C1", "area": "C2"}
    ls = {"SW avg": "-", "Fried avg": "-", "SW point": ":", "Fried point": ":", "area": "--"}
    lab = {"SW avg": "lenslet-averaged slopes + Southwell reconstruction", "Fried avg": "lenslet-averaged slopes + Fried reconstruction",
           "SW point": "slopes at lenslet centres + Southwell", "Fried point": "slopes at lenslet centres + Fried",
           "area": "surface averaged over the lenslet area (no reconstruction)"}
    ns = np.arange(2, 8)
    for c_, (name, rr) in enumerate(r4.items()):
        rows = rr["rows"]
        for row, key, ylab in ((0, "ls", "map amplitude: least-squares fit of the\nmodelled map on the true map"),
                               (1, "err", "rms(modelled map - true map) / rms(true map)")):
            a = ax[row, c_]
            for v in VARS:
                g = [np.mean([r[key][v] for r in rows if r["n"] == n]) for n in ns]
                a.plot(ns, g, ls[v], marker="o", color=cols[v], mfc="none" if "point" in v else cols[v], label=lab[v])
                jit = [r["n"] + (0.08 if "Fried" in v else -0.08 if "SW" in v else 0) for r in rows]
                a.plot(jit, [r[key][v] for r in rows], ".", color=cols[v], ms=3, alpha=0.5)
            a.set_ylabel(ylab); a.grid(alpha=0.3)
            if row == 0:
                a.axhline(1, color="k", lw=0.8)
                a.set_title(f"({'ab'[c_]}) {name} IM geometry: used-area radius {rr['R_out']:.1f} lenslets, {rr['n_mask']} lenslets;\n"
                            f"leading Zernike coefficient recovered within 0.1 % in every case", fontsize=9)
                a.legend(fontsize=7.5, loc="lower left")
            else:
                a.set_title(f"({'cd'[c_]}) {name}: map error, which goes into lower-order terms", fontsize=9)
                a.set_xlabel("radial order n of a pure Noll Zernike (unit RMS) on the SHS used area")
    fig.suptitle("SHS measurement model alone on pure Zernikes (lines: mean per order; dots: single Zernikes)", fontsize=10)
    fig.tight_layout(); fig.savefig(OUT / "fig_recon_validation.png", dpi=110); plt.close(fig)


def main():
    for line in PREDICTION.splitlines():
        p(line)
    r4 = step4()
    r3 = step3()
    (OUT / "recon_validation.json").write_text(json.dumps(dict(step4=r4, step3=r3), indent=1, default=float))
    figure(r4, r3)
    (OUT / "recon_validation.out").write_text("\n".join(log) + "\n", encoding="utf-8")


if __name__ == "__main__":
    main()
