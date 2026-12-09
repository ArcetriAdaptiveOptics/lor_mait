"""Lenslet pitch of the Dummy LOR REF WFS from the stored 4 Dec frames (day script, 9 Dec 2026).

Inputs: otf_cutoff.json (d / p from the spot diffraction, this folder) and the spot pitches of the two 4 Dec FCO
scans (data/20261204/dummy_calib/154931_fco/scan_v2.json, 154744_fco/scan_v2.json). Writes pitch_estimate.json and
pitch_estimate.png.

Model (own, thin lenses, design layout of references/E-MAO-PN0-01-00-00-00-DWG_02D13_LOR_dummy_noLift_argosLa_v3.zmx):
the FCO trombone (only flat mirrors between it and the REF WFS field stop) moves the F/17.74 focus along the axis by
dz = 2 (x - xc) (x = FCO position, xc = position where the focus is on the front focal plane of the collimator
RCO, AC254-100, f = 100 mm). Newton: the beam leaving the collimator has its focus at -f^2 / dz from the back focal
point, so at the lenslets, e behind the back focal point, its convergence is u = dz / (f^2 - e dz) (1 / distance to
focus). The spots of lenslets of pitch p at distance d = q p are spaced P = p (1 - d u) = p (1 - q p u).
Unknowns fitted: p, xc and an offset between the two scans (0.6 px, seen on 4 Dec); fixed: q (diffraction), f and
e (design: e = +2.1 mm, own computation from the model distances and the AC254-100-B back focal length 97.1 mm).
The result is given for a grid of e and f to show what it depends on.
"""
import json
from pathlib import Path
import numpy as np
from scipy import optimize
import matplotlib; matplotlib.use("Agg"); import matplotlib.pyplot as plt

OUT = Path(__file__).resolve().parent; ROOT = OUT.parents[2]
PIX_MM = 2.74e-3
o = json.load(open(OUT / "otf_cutoff.json"))
rb = json.load(open(OUT / "robustness.json"))
# d / p (9 Dec, after the independent check): central spots, 128 px box, x and y averaged, corrected with the bias of
# the coherent synthetic frames at the convergence of the bench (u = 2 /m at FCO 0 mm: estimate / true = 0.990).
# Spread: the x axis drifts by +1.7 % from FCO 0 to 23 mm (unexplained, opposite to the synthetic bias trend), the
# two scans differ by 0.5 % at the same FCO, the 96 px box gives 0.2 % less after its own correction: q_err covers
# the full range of the corrected values.
syn = [r for r in rb["synthetic_coherent"] if r["q_true"] == 35.0 and r["u_per_m"] == 2.0][0]
bias = float(np.mean(syn["q_128_c"]) / 35.0)
qc = np.array([np.mean(r["q_128_c"]) for r in rb["bench"]] + [r["q_128_c"][0] for r in rb["bench"]]
              + [r["q_128_c"][1] for r in rb["bench"]]) / bias
q_raw = float(np.mean([np.mean(r["q_128_c"]) for r in rb["bench"]]))
q = q_raw / bias
q_err = float(max(qc.max() - q, q - qc.min()))
g, x, P = [], [], []
for gi, s in enumerate(("154931_fco", "154744_fco")):
    d = json.load(open(ROOT / f"data/20261204/dummy_calib/{s}/scan_v2.json"))
    for p in d["points"]:
        g.append(gi); x.append(p["fco"]); P.append(p["pitch_px"] * PIX_MM)
g, x, P = map(np.array, (g, x, P))
per_scan = []
for gi in (0, 1):
    c = np.polyfit(x[g == gi], P[g == gi] / PIX_MM, 1)
    per_scan.append({"slope_px_per_mm": c[0], "p_at_0_px": c[1], "n": int((g == gi).sum())})
c_all = np.polyfit(x, P / PIX_MM, 1)
A = np.c_[x, g == 0, g == 1].astype(float)
sl, b0, b1 = np.linalg.lstsq(A, P / PIX_MM, rcond=None)[0]


def fit(qv, f, e, use="joint"):
    sel = np.ones_like(x, bool) if use == "joint" else (g == (0 if use == "0-6 mm scan" else 1))
    def m(par):
        p, xc, off = par
        dz = 2 * (x[sel] - xc)
        # the offset between scans only exists in the joint fit (with one scan it would be degenerate with p)
        return p * (1 - qv * p * dz / (f * f - e * dz)) + (off * (g[sel] == 1) if use == "joint" else 0) - P[sel]
    r = optimize.least_squares(m, [0.384, -9, 0])
    return r.x, float(np.std(r.fun) / PIX_MM)


# slope uncertainty (common slope, per-scan offsets)
res_l = P / PIX_MM - A @ np.array([sl, b0, b1])
cov = np.linalg.inv(A.T @ A) * (res_l @ res_l) / (len(P) - 3)
sl_err = float(np.sqrt(cov[0, 0]))


grid = []
for use in ("joint", "0-6 mm scan", "3-23 mm scan"):
    for e in (-5, -2.9, 0, 2.1, 5, 7.1):
        for f in (99.0, 100.0, 101.0):
            for qv in (q - q_err, q, q + q_err):
                (p, xc, off), rms = fit(qv, f, e, use)
                grid.append({"data": use, "e_mm": e, "f_mm": f, "q": qv, "p_um": p * 1e3, "xc_mm": xc,
                             "rms_px": rms})
nom = [r for r in grid if r["data"] == "joint" and r["e_mm"] == 2.1 and r["f_mm"] == 100.0 and r["q"] == q][0]
inband = [r for r in grid if -2.9 <= r["e_mm"] <= 7.1]
pn = nom["p_um"]
# one term at a time, around the design point (joint fit, e = 2.1, f = 100, q)
def span(sel):
    v = [r["p_um"] for r in grid if sel(r)]
    return [min(v) - pn, max(v) - pn]
terms = {
    "e (2.1 +- 5 mm)": span(lambda r: r["data"] == "joint" and r["f_mm"] == 100.0 and r["q"] == q and r["e_mm"] in (-2.9, 7.1)),
    "f (100 +- 1 mm)": span(lambda r: r["data"] == "joint" and r["e_mm"] == 2.1 and r["q"] == q),
    "d/p": span(lambda r: r["data"] == "joint" and r["e_mm"] == 2.1 and r["f_mm"] == 100.0),
    "which scan": span(lambda r: r["e_mm"] == 2.1 and r["f_mm"] == 100.0 and r["q"] == q),
    "slope statistics": [-pn * sl_err / abs(sl) / 2, pn * sl_err / abs(sl) / 2],
}
lo = -np.sqrt(sum(t[0] ** 2 for t in terms.values())); hi = np.sqrt(sum(t[1] ** 2 for t in terms.values()))
xcs = [r["xc_mm"] for r in grid if r["data"] != "joint" and r["e_mm"] == 2.1 and r["f_mm"] == 100.0 and r["q"] == q]
rms_e = {e: [r["rms_px"] for r in grid if r["data"] == "joint" and r["e_mm"] == e and r["f_mm"] == 100.0 and r["q"] == q][0]
         for e in (-5, -2.9, 0, 2.1, 5, 7.1)}
res = {"q_raw": q_raw, "bias_coherent_synthetic": bias, "q": q, "q_err": q_err,
       "slope_single_line_px_per_mm": c_all[0], "slope_per_scan": per_scan,
       "slope_common_with_scan_offsets_px_per_mm": sl, "slope_err_px_per_mm": sl_err,
       "p_at_0_px_scans": [b0, b1], "p_um_design": pn, "xc_mm_design": nom["xc_mm"],
       "xc_mm_per_scan": xcs, "terms_um": terms, "p_minus_um": float(lo), "p_plus_um": float(hi),
       "fit_rms_px_vs_e": rms_e, "grid": grid}
json.dump(res, open(OUT / "pitch_estimate.json", "w"), indent=1, default=float)
print(json.dumps({k: v for k, v in res.items() if k != "grid"}, indent=1, default=float))

fig, ax = plt.subplots(1, 2, figsize=(13, 5))
for gi, (lab, mk) in enumerate([("4 Dec 15:49, FCO 0-6 mm", "o"), ("4 Dec 15:47, FCO 3-23 mm", "s")]):
    s = g == gi
    ax[0].plot(x[s], P[s] / PIX_MM, mk, label=f"spot pitch, {lab}")
xx = np.linspace(-12, 26, 100)
ax[0].plot(xx, sl * xx + b0, "-", lw=1, label=f"common slope {sl:.3f} px/mm, offset of the 15:49 scan")
ax[0].plot(xx, sl * xx + b1, "-", lw=1, label=f"common slope {sl:.3f} px/mm, offset of the 15:47 scan")
ax[0].plot(xx, c_all[0] * xx + c_all[1], "--", lw=1, label=f"one line through both scans (4 Dec): {c_all[0]:.3f} px/mm")
ax[0].axhline(384e-3 / PIX_MM, color="k", lw=0.8, ls=":", label="nominal lenslet pitch 384 um (140.15 px)")
ax[0].set_xlabel("FCO position (mm)"); ax[0].set_ylabel("spot pitch (px of 2.74 um)"); ax[0].legend(fontsize=7)
ax[0].set_title("REF WFS spot pitch vs FCO, Dummy LOR, HeNe, 4 Dec 2026")
for f in (99.0, 100.0, 101.0):
    es = sorted({r["e_mm"] for r in grid})
    ax[1].plot(es, [[r["p_um"] for r in grid if r["data"] == "joint" and r["e_mm"] == e and r["f_mm"] == f
                     and r["q"] == q][0] for e in es],
               "o-", label=f"collimator focal length {f:.0f} mm")
ax[1].axvline(2.1, color="gray", ls=":", label="design lenslet position (e = +2.1 mm)")
ax[1].axhline(384, color="k", ls=":", lw=0.8, label="nominal pitch 384 um")
ax[1].set_xlabel("lenslets behind the collimator back focal point, e (mm)")
ax[1].set_ylabel("lenslet pitch p (um)"); ax[1].legend(fontsize=7)
ax[1].set_title(f"Pitch from 4 Dec frames (d/p = {q:.1f} from diffraction)\nvs the two design lengths it needs")
fig.suptitle("Dummy LOR REF WFS lenslet pitch from the stored 4 Dec 2026 frames (analysis 9 Dec)")
fig.tight_layout(); fig.savefig(OUT / "pitch_estimate.png", dpi=90)
