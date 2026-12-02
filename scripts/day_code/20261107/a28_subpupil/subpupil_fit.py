"""A-28, 7 Nov 2026 (writing session, stored data only): is the order-dependent DM -> SHS response ratio
(~1.35 for n = 2, ~1.1 for n = 3) explained by the SHS fit pupil (2.6 mm mask) being a SUB-pupil of the pupil on which
bench/ZernikeCmd.fits was calibrated (Fizeau)?

Model (own derivation, checked with zernike_tools.subpupil_matrix): a command of 1 unit of Noll Z_j defined on the
calibration pupil (radius 1) is seen on a measurement disk of radius k (calibration units), concentric:
    W(rho) = c * Z_j(k rho)  ->  Noll on the measurement disk: c k^n Z_j  + lower orders of the same m.
    coma: Z8(k rho) = sqrt8 (3 k^3 rho^3 - 2 k rho) cos = k^3 Z8(rho) + 2 sqrt2 (k^3 - k) Z2(rho)   (Z2 = 2 rho cos)
    so  tilt / coma (both measured) = 2 sqrt2 (1 - 1/k^2)        independent of c
    defocus -> piston only; astigmatism, trefoil -> nothing (rho^n cos(n theta) is homogeneous).
    mean slope over the disk (what a centroid average gives, "G-tilt") of the coma: c sqrt8 (3k^3 - 2k)/R per unit:
    zero at k = sqrt(2/3) = 0.816.
General model fitted here: X = k_u u + k du, Y = k_v v + k dv (anamorphic scale, decentre in SHS-mask radii), the
commanded mode taken in the SHS frame as the Noll term it moves (transposition + sign, C-49: m3 -> -Z4, m4 -> -Z5,
m5 -> +Z6, m6 -> -Z8, m7 -> -Z7, m8 -> +Z10, m9 -> +Z9), projected on Noll 1..28 on the mask annulus (inner radius
0.30 / 1.30), plus a common tilt offset per run (drift residual, nuisance).

Data: (a) SHSWorks Noll Z4..Z13 of dm_diff (12 frames per state): 6 Nov 120712 (unrotated basis, 120 / 60 nm) and
141946 (basis rotated -3 deg, 120 nm); (b) own fit of the 2 raw frames per state (raw_slopes.py), which adds tilt
Z2, Z3 and is converted to the SHSWorks frame by  coef_SHS = -coef_own * (-1 if m < 0)  (found from the data: own
fit = -1 x y-flipped SHSWorks; printed below); (c) own refit of the same centroids on disks of other radii.

usage: python subpupil_fit.py   -> subpupil_fit.out, subpupil_fit.json, fig_*.png
"""
import json
import math
import sys
from pathlib import Path

import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from scipy.optimize import least_squares

OUT = Path(__file__).resolve().parent; ROOT = OUT.parents[2]
sys.path.insert(0, str(OUT))
from zernike_tools import noll_to_nm, noll, disk_grid, fit as zfit, subpupil_matrix   # noqa: E402
from raw_slopes import fit_coefs, FL, JS                                               # noqa: E402

SG = (1, -1, 1, -1, 1)
TARGET = {3: 4, 4: 5, 5: 6, 6: 8, 7: 7, 8: 10, 9: 9}
SIGN = {3: -1, 4: -1, 5: 1, 6: -1, 7: -1, 8: 1, 9: 1}
ORDER = {3: 2, 4: 2, 5: 2, 6: 3, 7: 3, 8: 3, 9: 3}
NAME = {3: "defoc.", 4: "ast.sin", 5: "ast.cos", 6: "coma x", 7: "coma y", 8: "tref.", 9: "tref."}
INNER = 0.30 / 1.30
R_MASK = 1.29996                     # zfit_diam / 2 [mm]
D_BEAM_SHS = 38.200 * 0.075          # log 20261106 §8: 50 % edge diameter 38.200 lenslets, pitch 75 um
K_BENCH = 350.7                      # mm, membrane calibration K = F x D (log 20261028 §11.3)
F_MASK = 17.17                       # Fresnel, current mask, SLS201 (log 20261106 §10); diode 17.16 (§18)
D_MEMBRANE = 22.5                    # mm, DM97-25 pupil (ALPAO catalogue, log 20261028 §8); Fizeau pupil ASSUMED = this
log = []
SQ2 = math.sqrt(2)


def p(*a):
    s = " ".join(str(x) for x in a); print(s, flush=True); log.append(s)


def own_to_shs(c, js=JS):
    """own-fit coefficient vector (Noll js) -> SHSWorks noll_nm frame."""
    f = np.array([-1.0 * (-1.0 if noll_to_nm(j)[1] < 0 else 1.0) for j in js])
    return np.asarray(c) * f


def aba(M):
    D = np.array([SG[j] * (M[j] - (M[j - 1] + M[j + 1]) / 2) for j in (1, 2, 3)])
    return D.mean(0), D.std(0, ddof=1) / np.sqrt(3), D


def shs_runs():
    """SHSWorks A-B-A responses per run: {stamp: {(mode, A): (mean[Z4..Z13], se)}} (weighted as dm_diff)."""
    out = {}
    for stamp in ("120712", "141946"):
        r = json.loads((ROOT / "data" / "20261106" / "shs_diff" / f"dm_diff_{stamp}.json").read_text())
        out[stamp] = {}
        for run in r["runs"]:
            st = run["states"]
            D, SE = [], []
            for j in (1, 2, 3):
                m = [np.array(st[k]["mean"]) for k in (j - 1, j, j + 1)]
                e = [np.array(st[k]["sem"]) for k in (j - 1, j, j + 1)]
                D.append(SG[j] * (m[1] - (m[0] + m[2]) / 2)); SE.append(np.sqrt(e[1] ** 2 + (e[0] ** 2 + e[2] ** 2) / 4))
            D, SE = np.array(D), np.array(SE); w = 1 / SE ** 2
            out[stamp][(run["mode"], run["A_nm"])] = ((D * w).sum(0) / w.sum(0) / (2 * run["A_nm"]),
                                                      1 / np.sqrt(w.sum(0)) / (2 * run["A_nm"]))
    return out


def own_runs(radius=R_MASK, centre=None):
    """Own A-B-A responses (SHS frame, per nm of 2A) for Noll JS from the stored centroids, fit disk `radius` mm."""
    rs = json.loads((OUT / "raw_slopes.json").read_text())
    out = {}
    for stamp, rr in rs.items():
        cx, cy = centre if centre else (rr["cx"], rr["cy"])
        out[stamp] = {}
        for run in rr["runs"]:
            z = np.load(OUT / "centroids" / f"{stamp}_A{run['A_nm']:.0f}_m{run['mode']}.npz")
            P, st = z["P"], z["state"]
            x0, y0 = P[..., 0].mean(0), P[..., 1].mean(0)
            C, G = [], []
            for i in range(len(P)):
                sx, sy = (P[i, :, 0] - x0) / FL, (P[i, :, 1] - y0) / FL
                c, n, gx, gy = fit_coefs(x0, y0, sx, sy, cx, cy, radius, 0.30)
                C.append(own_to_shs(c)); G.append((-gx, gy))           # mean slope in the SHS frame (as Z2, Z3)
            C, G = np.array(C), np.array(G)
            mC, seC, _ = aba(np.array([C[st == k].mean(0) for k in range(5)]))
            mG, seG, _ = aba(np.array([G[st == k].mean(0) for k in range(5)]))
            twoA = 2 * run["A_nm"]
            out[stamp][(run["mode"], run["A_nm"])] = (mC / twoA, seC / twoA, mG / twoA, seG / twoA, n)
    return out


# ------------------------------------------------------------------ model
XG, YG = disk_grid(121, INNER)
JM = list(range(1, 29))
BASIS = np.column_stack([noll(j, np.hypot(XG, YG), np.arctan2(YG, XG)) for j in JM])
PINV = np.linalg.pinv(BASIS)


def model_response(mode, c, ku, kv, du=0.0, dv=0.0, k_for_shift=None):
    """Noll 1..28 coefficients (SHS frame, mask disk) for a command of 1 nm of `mode` (per nm of commanded mode)."""
    kk = k_for_shift if k_for_shift else 0.5 * (ku + kv)
    X, Y = ku * XG + kk * du, kv * YG + kk * dv
    w = c * SIGN[mode] * noll(TARGET[mode], np.hypot(X, Y), np.arctan2(Y, X))
    return PINV @ w


def main():
    S = shs_runs(); O = own_runs()

    # --- 0. sign / frame check of the own fit against SHSWorks
    p("0. Own centroid fit (2 raw frames / state) vs SHSWorks (12 frames / state): target response per nm of 2A")
    p("   own coefficients converted to the SHSWorks frame by coef * (-1) * (-1 if m < 0) (own = -1 x y-flipped SHSWorks)")
    for stamp in S:
        for key in S[stamp]:
            m, A = key; t = TARGET[m]
            so, se = S[stamp][key][0][t - 4], S[stamp][key][1][t - 4]
            oo, oe = O[stamp][key][0][t - 2], O[stamp][key][1][t - 2]
            p(f"   {stamp} m{m} A{A:3.0f} Z{t:<2d}: SHSWorks {so:+.4f}({se:.4f})  own {oo:+.4f}({oe:.4f})  own/SHSWorks {oo/so:.3f}")

    # --- 1. concentric sub-pupil from the two radial orders (SHSWorks)
    p("\n1. Concentric sub-pupil from the radial orders: R_n = c k^n; k = R3 / R2, c = R2^3 / R3^2 (SHSWorks ratios, |R|)")
    res = {"orders": {}}
    for stamp, A in (("120712", 120.0), ("120712", 60.0), ("141946", 120.0)):
        r2 = [abs(S[stamp][(m, A)][0][TARGET[m] - 4]) for m in (3, 4, 5) if (m, A) in S[stamp]]
        r3 = [abs(S[stamp][(m, A)][0][TARGET[m] - 4]) for m in (6, 7, 8, 9) if (m, A) in S[stamp]]
        R2, R3 = np.mean(r2), np.mean(r3)
        e2, e3 = np.std(r2, ddof=1) / np.sqrt(len(r2)), np.std(r3, ddof=1) / np.sqrt(len(r3))   # mode spread
        k = R3 / R2; ek = k * np.hypot(e2 / R2, e3 / R3)
        c = R2 ** 3 / R3 ** 2; ec = c * np.hypot(3 * e2 / R2, 2 * e3 / R3)
        p(f"   {stamp} A {A:3.0f}: R2 {R2:.4f} ({len(r2)} modes, SE of mode spread {e2:.4f}) R3 {R3:.4f} ({len(r3)} modes, {e3:.4f})"
          f" -> k = {k:.4f} +- {ek:.4f}, c = {c:.3f} +- {ec:.3f}")
        res["orders"][f"{stamp}_{A:.0f}"] = {"R2": R2, "R3": R3, "k": k, "ek": ek, "c": c, "ec": ec, "r2": r2, "r3": r3}
    ks = np.array([v["k"] for v in res["orders"].values()]); cs = np.array([v["c"] for v in res["orders"].values()])
    k_ord, c_ord = float(ks.mean()), float(cs.mean())
    p(f"   mean over the 3 runs: k = {k_ord:.4f} (spread {np.ptp(ks):.4f}), c = {c_ord:.3f} (spread {np.ptp(cs):.3f})")
    p("   (the spread of the modes inside one order, coma 1.07 vs 1.16, dominates the SE: it is not a k^n effect)")

    # --- 2. coma -> tilt (own fit), c-independent
    p("\n2. Coma -> tilt (own fit, mask disk 2.6 mm): concentric prediction tilt/coma = 2 sqrt2 (1 - 1/k^2)")
    res["tilt"] = []
    for stamp in O:
        for key in sorted(O[stamp]):
            m, A = key
            if m not in (6, 7):
                continue
            mc, se = O[stamp][key][0], O[stamp][key][1]
            jt = 2 if m == 6 else 3; jc = TARGET[m]
            t, et, cm, ec = mc[jt - 2], se[jt - 2], mc[jc - 2], se[jc - 2]
            r = t / cm; er = abs(r) * math.hypot(et / t, ec / cm)
            k = 1 / math.sqrt(1 - r / (2 * SQ2)); ekk = er * 0.5 * k ** 3 / (2 * SQ2)
            gx, gy = O[stamp][key][2]; g = (gx if m == 6 else gy) * 1e-3 * R_MASK * 1e6 / 2      # mean slope as a2-equiv. [nm/nm]
            p(f"   {stamp} m{m} A{A:3.0f}: Z{jt} {t*2*A:+7.1f} nm ({et*2*A:.1f}), Z{jc} {cm*2*A:+7.1f} ({ec*2*A:.1f}) per 2A;"
              f" tilt/coma {r:+.3f} +- {er:.3f} -> k = {k:.4f} +- {ekk:.4f};"
              f" mean slope over the mask as Z{jt}-equivalent / coma = {g/cm:+.3f}")
            res["tilt"].append({"run": stamp, "mode": m, "A": A, "ratio": r, "e": er, "k": k, "ek": ekk, "gslope": g / cm})
    kt = np.array([x["k"] for x in res["tilt"]])
    p(f"   k from coma -> tilt: mean {kt.mean():.4f}, range {kt.min():.4f}-{kt.max():.4f} (N = {len(kt)})")
    p("   other modes, tilt per nm of 2A (decentre / drift):")
    for stamp in O:
        for key in sorted(O[stamp]):
            m, A = key
            if m in (6, 7):
                continue
            mc, se = O[stamp][key][0], O[stamp][key][1]
            p(f"     {stamp} m{m} A{A:3.0f}: Z2 {mc[0]:+.3f}({se[0]:.3f}) Z3 {mc[1]:+.3f}({se[1]:.3f})  [target {mc[TARGET[m]-2]:+.3f}]")

    # --- 3. n = 4 and higher terms in the response to n <= 3 commands (SHSWorks)
    p("\n3. Terms of higher radial order than commanded (SHSWorks, per nm of 2A, 120 nm): a sub-pupil cannot create them")
    for stamp in S:
        for key in sorted(S[stamp]):
            m, A = key
            if A != 120.0:
                continue
            mm, se = S[stamp][key]
            hi = {f"Z{j}": (mm[j - 4], se[j - 4]) for j in range(4, 14) if noll_to_nm(j)[0] > ORDER[m]}
            big = {z: v for z, v in hi.items() if abs(v[0]) > 3 * v[1] and abs(v[0]) > 0.005}
            p(f"     {stamp} m{m} (target {mm[TARGET[m]-4]:+.3f}): " + " ".join(f"{z} {v[0]:+.4f}({v[1]:.4f})" for z, v in hi.items())
              + (f"   > 3 SE and > 0.5 %: {list(big)}" if big else ""))

    # --- 4. full model fit on the own response matrix (Z2..Z13), 141946 + defocus of 120712
    p("\n4. Model fit: c, k_u (SHS x), k_v (SHS y), decentre du, dv (SHS mask radii), tilt offsets per run")
    data = []
    for stamp, keys in (("141946", [(m, 120.0) for m in (4, 5, 6, 7, 8, 9)]), ("120712", [(3, 120.0), (3, 60.0)])):
        for key in keys:
            mc, se = O[stamp][key][0], O[stamp][key][1]
            for j in range(2, 14):
                data.append((stamp, key[0], j, mc[j - 2], max(se[j - 2], 0.004)))   # floor 0.4 % of 2A
    def resid(q):
        c, ku, kv, du, dv, b1x, b1y, b2x, b2y = q
        out = []
        cache = {}
        for stamp, m, j, y, e in data:
            if m not in cache:
                cache[m] = model_response(m, c, ku, kv, du, dv)
            mod = cache[m][j - 1]
            if j == 2:
                mod += b1x if stamp == "141946" else b2x
            if j == 3:
                mod += b1y if stamp == "141946" else b2y
            out.append((y - mod) / e)
        return np.array(out)
    q0 = [2.0, 0.82, 0.82, 0, 0, 0, 0, 0, 0]
    fitr = least_squares(resid, q0)
    J = fitr.jac; cov = np.linalg.inv(J.T @ J); chi2 = float((fitr.fun ** 2).sum()); dof = len(data) - len(q0)
    cov *= chi2 / dof
    names = ["c", "k_u", "k_v", "du", "dv", "tilt_x off 141946", "tilt_y off 141946", "tilt_x off 120712", "tilt_y off 120712"]
    for n_, v, e in zip(names, fitr.x, np.sqrt(np.diag(cov))):
        p(f"   {n_:20s} {v:+.4f} +- {e:.4f}   (SE scaled by sqrt(chi2/dof))")
    c_f, ku, kv, du, dv = fitr.x[:5]
    p(f"   chi2 / dof = {chi2:.0f} / {dof} (residuals are dominated by cross-talk the model does not contain, e.g. trefoil -> astigmatism)")
    p(f"   k_v / k_u = {kv/ku:.4f}; mean k = {0.5*(ku+kv):.4f}; decentre {du*R_MASK*1e3:+.0f} / {dv*R_MASK*1e3:+.0f} um on the SHS")
    res["fit"] = {n_: float(v) for n_, v in zip(names, fitr.x)} | {"chi2": chi2, "dof": dof,
                                                                     "se": dict(zip(names, np.sqrt(np.diag(cov)).tolist()))}
    p("   measured vs model, per nm of 2A (Z2..Z13):")
    MOD = {}
    for stamp, keys in (("141946", [(m, 120.0) for m in (4, 5, 6, 7, 8, 9)]), ("120712", [(3, 120.0)])):
        for key in keys:
            mc = O[stamp][key][0]; mo = model_response(key[0], c_f, ku, kv, du, dv)
            MOD[(stamp, key)] = (mc, mo)
            p(f"     m{key[0]} meas: " + " ".join(f"{x:+.3f}" for x in mc[:12]))
            p(f"     m{key[0]} model:" + " ".join(f"{x:+.3f}" for x in mo[1:13]))

    # --- 5. refit on other radii (own centroids): does one (c, k) describe every fit radius?
    p("\n5. Same centroids refitted on disks of radius R_f about the SHSWorks fit centre (prediction: k(R_f) = k R_f / 1.3)")
    radii = [0.9, 1.0, 1.1, 1.2, 1.3, 1.35, 1.40]
    scan = []
    for Rf in radii:
        Orf = own_runs(Rf)
        row = {"Rf": Rf}
        for tag, ms in (("R2", (4, 5)), ("R3", (6, 7, 8, 9))):
            row[tag] = float(np.mean([abs(Orf["141946"][(m, 120.0)][0][TARGET[m] - 2]) for m in ms]))
        row["Rdef"] = float(abs(Orf["120712"][(3, 120.0)][0][2]))
        tc = [Orf[s][(6, 120.0)][0][0] / Orf[s][(6, 120.0)][0][6] for s in ("141946", "120712")] + \
             [Orf[s][(7, 120.0)][0][1] / Orf[s][(7, 120.0)][0][5] for s in ("141946", "120712")]
        row["tc"] = float(np.mean(tc)); row["tc_all"] = tc
        row["k_orders"] = row["R3"] / row["R2"]
        row["k_tilt"] = 1 / math.sqrt(1 - row["tc"] / (2 * SQ2))
        p(f"   R_f {Rf:.2f} mm: R2(astig) {row['R2']:.4f} R(defocus) {row['Rdef']:.4f} R3 {row['R3']:.4f} -> k = R3/R2 {row['k_orders']:.4f}"
          f" (pred. {k_ord*Rf/R_MASK:.4f}); tilt/coma {row['tc']:+.3f} -> k {row['k_tilt']:.4f}; c = R2/k^2 {row['R2']/row['k_orders']**2:.3f}")
        scan.append(row)
    res["scan"] = scan
    kk = np.array([r["k_tilt"] for r in scan]); rr = np.array(radii)
    a = np.polyfit(rr, kk, 1)
    p(f"   k_tilt vs R_f: straight line k = {a[0]:.4f} R_f + {a[1]:+.4f}; k = 1 (calibration pupil edge) at R_f = {(1-a[1])/a[0]:.3f} mm"
      f" (proportional fit: R_cal = {1/np.sum(kk*rr)*np.sum(rr*rr):.3f} mm on the SHS)")

    # --- 6. geometry
    p("\n6. Geometry (independent of the response data)")
    k_shs = 2 * R_MASK / D_BEAM_SHS
    p(f"   SHS: mask 2.600 mm / beam 50 % edge diameter {D_BEAM_SHS:.3f} mm (38.200 lenslets, log 20261106 §8) = {k_shs:.4f}")
    fz = json.loads((OUT / "fizeau_pupil.json").read_text())
    D_fiz_pitch = fz["Dfiz_pitch"]
    p(f"   Fizeau pupil of ZernikeCmd (fizeau_pupil.py): the rows are Noll-RMS Zernikes of the full valid Fizeau pupil,"
      f" {2*fz['Req']:.1f} px = {D_fiz_pitch:.3f} actuator pitches; = {D_fiz_pitch*2.5:.2f} mm with the catalogue pitch 2.5 mm"
      f" (DM97-25 catalogue pupil {D_MEMBRANE} mm)")
    variants = []
    for kname, Kb in (("membrane calibration K = 350.7 mm", 350.7), ("design-mask calibration K = 340.9 mm", 340.9)):
        D_dm = Kb / F_MASK
        for pname, Dp in ((f"Fizeau pupil {D_fiz_pitch:.3f} pitches x 2.5 mm", D_fiz_pitch * 2.5), (f"catalogue pupil {D_MEMBRANE} mm", D_MEMBRANE)):
            kv_, kh_ = k_shs * D_dm / Dp, k_shs * D_dm / math.cos(math.radians(15)) / Dp
            variants.append((kname, pname, D_dm, kv_, kh_))
            p(f"   {kname}, {pname}: beam on the DM {D_dm:.2f} x {D_dm/math.cos(math.radians(15)):.2f} mm -> k_geom = {kv_:.4f}"
              f" (perpendicular to the plane of incidence) / {kh_:.4f} (in the plane)")
    p("   (beam on the DM = K / F with F = 17.17, Fresnel, current mask, log 20261106 §10, +-2.5 % window dependence;"
      " K: log 20261028 §11.3, the two calibrations differ by 2.8 %, C-09; footprint x 1/cos 15 in the plane of incidence)")
    kg_v = float(np.mean([v[3] for v in variants])); kg_h = float(np.mean([v[4] for v in variants]))
    kg_lo = float(min(v[3] for v in variants)); kg_hi = float(max(v[4] for v in variants))
    p(f"   all variants: k_geom {kg_lo:.3f}-{kg_hi:.3f}; mean {kg_v:.4f} (perpendicular) / {kg_h:.4f} (in the plane);"
      f" data: concentric {k_ord:.4f} (orders), anamorphic fit k_u {ku:.4f} / k_v {kv:.4f}")
    res["geom"] = {"k_shs": k_shs, "variants": variants, "kg_v": kg_v, "kg_h": kg_h, "kg_lo": kg_lo, "kg_hi": kg_hi}
    kg = 0.5 * (kg_v + kg_h)
    p(f"   if the calibration pupil were the illuminated beam itself (k_DM = 1): k = {k_shs:.4f}, R2/R3 = {1/k_shs:.3f}"
      f" against the measured {1/k_ord:.3f}, and tilt/coma = {2*SQ2*(1-1/k_shs**2):+.3f} against the measured"
      f" {np.mean([x['ratio'] for x in res['tilt']]):+.3f}")
    p(f"   the calibration pupil implied by the data is {2*R_MASK/k_ord:.3f} mm on the SHS (orders) = {2*R_MASK/k_ord/D_BEAM_SHS:.3f} x the beam")
    kg_v, kg_h = kg_lo, kg_hi
    (OUT / "subpupil_fit.json").write_text(json.dumps(res, indent=1, default=str))

    figures(res, S, O, MOD, k_ord, c_ord, kg, kg_v, kg_h, (c_f, ku, kv, du, dv))
    (OUT / "subpupil_fit.out").write_text("\n".join(log) + "\n", encoding="utf-8")


def figures(res, S, O, MOD, k_ord, c_ord, kg, kg_v, kg_h, fitp):
    # Figure 1: ratio vs radial order
    fig, ax = plt.subplots(figsize=(8.5, 5.5))
    nn = np.linspace(0.8, 4.2, 100)
    marks = {"120712_120": ("o", "6 Nov 12:07, 120 nm"), "120712_60": ("s", "6 Nov 12:07, 60 nm"),
             "141946_120": ("^", "6 Nov 14:19, basis rotated -3 deg, 120 nm")}
    for i, (key, v) in enumerate(res["orders"].items()):
        mk, lab = marks[key]
        ax.plot(np.full(len(v["r2"]), 2) + (i - 1) * 0.06, v["r2"], mk, mfc="none", ms=7, color=f"C{i}", label=lab)
        ax.plot(np.full(len(v["r3"]), 3) + (i - 1) * 0.06, v["r3"], mk, mfc="none", ms=7, color=f"C{i}")
    ax.plot(nn, c_ord * k_ord ** nn, "k-", lw=1.5, label=f"c k^n fitted to the two orders: k = {k_ord:.3f}, c = {c_ord:.2f}")
    cg = np.mean([v["R2"] for v in res["orders"].values()]) / kg ** 2
    ax.plot(nn, cg * kg ** nn, "C3--", lw=1.5, label=f"k_geom = {kg:.3f} (mean of the geometric variants), c = {cg:.2f} set at n = 2")
    ax.plot(nn, 2 * kg ** nn, "C3:", lw=1.5, label=f"k_geom = {kg:.3f}, c = 2 (surface -> wavefront)")
    ks = 2 * R_MASK / D_BEAM_SHS
    cs = np.mean([v["R2"] for v in res["orders"].values()]) / ks ** 2
    ax.plot(nn, cs * ks ** nn, "C2-.", lw=1.2, label=f"calibration pupil = illuminated beam: k = {ks:.3f}, c = {cs:.2f} set at n = 2")
    ax.plot(nn, np.ones_like(nn), color="0.6", lw=0.8)
    for i, m in enumerate((3, 4, 5, 6, 7, 8, 9)):
        mo = abs(model_response(m, *fitp)[TARGET[m] - 1])
        ax.plot(ORDER[m] + 0.14, mo, "kx", ms=8, label="per-mode model: c, k_u, k_v, decentre fitted (section 4)" if i == 0 else None)
    ax.set_xlabel("radial order n of the commanded Zernike (2: defocus, astigmatism; 3: coma, trefoil)")
    ax.set_ylabel("response ratio |SHS Noll coefficient / commanded| [nm / nm]")
    ax.set_title("DM -> SHS response ratio vs radial order (SHSWorks, SLS201 lamp, 6 Nov 2026)")
    ax.set_xlim(0.8, 4.2); ax.set_ylim(0.6, 2.2); ax.grid(alpha=0.3); ax.legend(fontsize=7.5, loc="upper right")
    ax.annotate("coma (x on SHS)\n1.06-1.07", (3.08, 1.06), fontsize=7); ax.annotate("coma (y on SHS) 1.16", (3.08, 1.165), fontsize=7)
    fig.tight_layout(); fig.savefig(OUT / "fig_ratio_vs_order.png", dpi=110); plt.close(fig)

    # Figure 2: coma -> tilt vs k
    fig, ax = plt.subplots(1, 2, figsize=(13, 5.2))
    k = np.linspace(0.6, 1.0, 200)
    a = ax[0]
    a.plot(k, 2 * SQ2 * (1 - 1 / k ** 2), "k-", label="prediction, concentric sub-pupil: Zernike tilt / coma = 2 sqrt2 (1 - 1/k^2)")
    for i, t in enumerate(res["tilt"]):
        col = "C0" if t["mode"] == 6 else "C1"
        a.axhspan(t["ratio"] - t["e"], t["ratio"] + t["e"], color=col, alpha=0.25)
        a.axhline(t["ratio"], color=col, lw=0.8, ls="-" if t["run"] == "141946" else "--")
    a.plot([], [], color="C0", label="measured, coma x on SHS (Z2 / Z8): 14:19 120 nm, 12:07 120 and 60 nm (band = +-SE)")
    a.plot([], [], color="C1", label="measured, coma y on SHS (Z3 / Z7)")
    a.axvline(k_ord, color="k", ls=":", label=f"k from the radial orders = {k_ord:.3f}")
    a.axvspan(kg_v, kg_h, color="C3", alpha=0.15, label=f"k_geom range {kg_v:.3f}-{kg_h:.3f} (beam on DM / Fizeau pupil x mask / SHS beam)")
    a.axvline(2 * R_MASK / D_BEAM_SHS, color="C2", ls="-.", label="k if calibration pupil = illuminated beam")
    a.set_xlabel("sub-pupil radius k (SHS fit disk / calibration pupil)"); a.set_ylabel("tilt / coma, both measured on the SHS (Noll)")
    a.set_title("(a) Tilt produced by a commanded coma (own fit, 2.6 mm mask)")
    a.set_ylim(-2.5, 0.3); a.grid(alpha=0.3); a.legend(fontsize=7, loc="lower right")
    b = ax[1]
    sc = res["scan"]; rf = np.array([r["Rf"] for r in sc])
    b.plot(rf, [r["k_tilt"] for r in sc], "o", color="C1", label="k from tilt / coma (own fit at radius R_f)")
    b.plot(rf, [r["k_orders"] for r in sc], "s", mfc="none", color="C0", label="k from coma+trefoil / astigmatism ratio")
    b.plot(rf, k_ord * rf / R_MASK, "k-", label=f"prediction k = {k_ord:.3f} x R_f / 1.30 mm")
    b.axvline(D_BEAM_SHS / 2, color="C2", ls="-.", label=f"illuminated beam radius {D_BEAM_SHS/2:.3f} mm (50 % edge)")
    b.axvline(R_MASK, color="0.5", ls=":", label="SHSWorks mask radius 1.300 mm")
    b.set_xlabel("radius R_f of the disk the slopes are fitted on [mm on the SHS]"); b.set_ylabel("inferred k")
    b.set_title("(b) Same frames refitted on smaller / larger disks"); b.grid(alpha=0.3); b.legend(fontsize=7, loc="upper left")
    fig.tight_layout(); fig.savefig(OUT / "fig_coma_tilt_vs_k.png", dpi=110); plt.close(fig)

    # Figure 3: response matrix measured vs model
    keys = [k for k in MOD]
    meas = np.array([MOD[k][0][:12] for k in keys]); mod = np.array([MOD[k][1][1:13] for k in keys])
    fig, ax = plt.subplots(1, 3, figsize=(15, 4.6))
    v = 0.4
    for a, M, t in zip(ax, (meas, mod, meas - mod), ("measured (own fit, SHS frame)", f"model: c {fitp[0]:.2f}, k_u {fitp[1]:.3f}, k_v {fitp[2]:.3f} + decentre", "measured - model")):
        im = a.imshow(M.T, cmap="RdBu_r", vmin=-v, vmax=v, aspect="auto")
        a.set_xticks(range(len(keys))); a.set_xticklabels([f"m{k[1][0]}\n{NAME[k[1][0]]}" for k in keys], fontsize=6.5)
        a.set_yticks(range(12)); a.set_yticklabels([f"Z{j}" for j in range(2, 14)], fontsize=7)
        a.set_title(t, fontsize=9)
        for i in range(M.shape[0]):
            for j in range(12):
                if abs(M[i, j]) > 0.03:
                    a.text(i, j, f"{M[i, j]:+.2f}", ha="center", va="center", fontsize=5.5)
    fig.colorbar(im, ax=ax, label="SHS coefficient per nm of commanded difference 2A (colour clipped at +-0.4)")
    fig.suptitle("DM -> SHS response matrix, 6 Nov 14:19 (basis rotated -3 deg) + defocus of 12:07, 120 nm", fontsize=10)
    fig.savefig(OUT / "fig_response_matrix.png", dpi=110, bbox_inches="tight"); plt.close(fig)


if __name__ == "__main__":
    main()
