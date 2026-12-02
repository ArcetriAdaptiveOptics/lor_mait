"""2 Dec 2026, analysis of test T1 (tilt_cal.py), written before the run [10:58, before the full run: the SHS angle alpha
is by default the own analysis of the raw SHS frames (mean spot displacement within 1.3 mm of the pattern centre,
against the first frame of state 0, / lenslet focal length 1.7018 mm; spot finder of data/20261107/a28_subpupil/
raw_slopes.py); --shsworks uses the SHSWorks absolute tilt instead (record)] (plan reports/plans/20261202_fnumber_discrepancy.md).
Per amplitude (and all together): GC centroid [um] = M alpha [mrad] + offset + drift x time, least squares on all states (M in um per mrad = mm; 11:20 fix of a /1e3 unit slip, before the end of the run)
(alpha = mean of the SHSWorks absolute tilt before and after the GC frames). f_eff = sqrt(|det M|) [mm]; singular values
of M = f_eff along the two principal directions; rotation angle of M. Standard errors by a jackknife over the states.
F_tilt = f_eff / (2 R p), R = rim radius of 1 Dec (18.670 lenslets) and of today if given (--R).
Also the "difference" estimate as 11 Nov: each +A or -A state minus the mean of its two neighbouring zero states.
usage: python tilt_cal_analysis.py tilt_<HHMMSS> [--R 18.670]     Output: tilt_cal_analysis.out / .json / .png in the run folder.
"""
import argparse
import json
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import numpy as np  # noqa: E402

HERE = Path(__file__).resolve().parent; P = 0.075
ap = argparse.ArgumentParser(); ap.add_argument("run"); ap.add_argument("--R", type=float, default=18.670); ap.add_argument("--shsworks", action="store_true"); a = ap.parse_args()
RUN = (HERE / a.run).resolve(); d = json.loads((RUN / "states.json").read_text()); ST = d["states"]; PIX = d["pix_um"]
lines = []


def p(t):
    print(t); lines.append(t)


FL, RFIT = 1.7018, 1.300
_cache = {}


def _raw_ns():
    if "ns" not in _cache:
        root = HERE.parents[2]; src = (root / "data/20261107/a28_subpupil/raw_slopes.py").read_text(); ns = {}
        exec(compile(src.split("\ndef grad_basis")[0].split('"""', 2)[2].replace("from zernike_tools import noll_to_nm, zernike", "")
                     .replace("OUT = Path(__file__).resolve().parent; ROOT = OUT.parents[2]", f"ROOT = Path(r'{root}'); OUT = ROOT"), "f", "exec"), ns)
        _cache["ns"] = ns
    return _cache["ns"]


def raw_angle(f):
    """mean spot displacement [mrad] of raw frame f against the reference frame (first frame of state 0)."""
    ns = _raw_ns()
    if "ref" not in _cache:
        ref = ns["spots"](ns["read_frame"](RUN / f"shs_{ST[0]['k']:03d}_b0.big"))[:, :2]
        c0 = ref.mean(0); _cache["ref"] = ref; _cache["sel"] = np.hypot(*(ref - c0).T) < RFIT
    ref, sel = _cache["ref"], _cache["sel"]; sp = ns["spots"](ns["read_frame"](f))[:, :2]
    d = np.hypot(ref[:, None, 0] - sp[None, :, 0], ref[:, None, 1] - sp[None, :, 1]); k = d.argmin(1)
    ok = sel & (d.min(1) < 8 * 3.45e-3); q = sp[k] - ref
    return q[ok].mean(0) / FL * 1e3


def tilt(s):
    if a.shsworks:
        return (np.nanmean(s["shs_before"]["tx"] + s["shs_after"]["tx"]), np.nanmean(s["shs_before"]["ty"] + s["shs_after"]["ty"]))
    key = s["k"]
    if key not in _cache:
        fs = [RUN / f"shs_{key:03d}_{w}{i}.big" for w in "ba" for i in range(2)]
        _cache[key] = tuple(np.mean([raw_angle(f) for f in fs if f.exists()], axis=0))
    return _cache[key]


def solve(sts):
    al = np.array([tilt(s) for s in sts]); g = np.array([[s["cx_px"], s["cy_px"]] for s in sts]) * PIX
    t = np.array([s["t_gc"] for s in sts]); t = (t - t.mean()) / 60.0
    A = np.column_stack([al, np.ones(len(sts)), t]); coef, *_ = np.linalg.lstsq(A, g, rcond=None)
    M = coef[:2].T                                     # um per mrad: rows GC x, y; columns SHS x, y
    res = g - A @ coef
    return M, res, al, g


def summary(sts, tag):
    M, res, al, g = solve(sts); f = np.sqrt(abs(np.linalg.det(M))); sv = np.linalg.svd(M, compute_uv=False)
    jk = []
    for i in range(len(sts)):
        Mi, *_ = solve(sts[:i] + sts[i + 1:]); jk.append(np.sqrt(abs(np.linalg.det(Mi))))
    jk = np.array(jk); n = len(jk); se = np.sqrt((n - 1) / n * ((jk - jk.mean()) ** 2).sum())
    ang = np.degrees(np.arctan2(M[1, 0] - M[0, 1], M[0, 0] + M[1, 1])); det_sign = np.sign(np.linalg.det(M))
    F = f / (2 * a.R * P)
    p(f"{tag:22s} n {len(sts):3d}: f_eff {f:.4f} +- {se:.4f} mm ({100 * se / f:.2f} %), singular values {sv[0]:.4f} / {sv[1]:.4f} mm, "
      f"det sign {det_sign:+.0f}, rotation {ang:+.2f} deg, residual rms {res.std(ddof=4):.2f} um -> F_tilt {F:.3f}")
    return {"f_eff_mm": f, "se_mm": se, "sv_mm": sv.tolist(), "det_sign": det_sign, "rot_deg": ang, "res_um": float(res.std(ddof=4)),
            "F_tilt": F, "M_um_per_mrad": M.tolist()}


out = {"R": a.R, "fits": {}}
p(f"run {RUN.name}: {len(ST)} states, R {a.R} lenslets; predictions f_eff 50.00 (nominal), 50.39 (defocus rate), 49.58 (cone)")
for amp in sorted({s["abs_amp"] for s in ST}):
    out["fits"][f"amp {amp:g}"] = summary([s for s in ST if s["abs_amp"] == amp], f"amplitude +-{amp:g} nm")
out["fits"]["all"] = summary(ST, "all states")
# differences as 11 Nov: state minus mean of the neighbouring zeros, per mode
for mode in sorted({s["mode"] for s in ST}):
    for amp in sorted({s["abs_amp"] for s in ST}):
        ss = [s for s in ST if s["mode"] == mode and s["abs_amp"] == amp]; r = []
        for i in range(1, len(ss) - 1):
            if ss[i]["amp"] != 0 and ss[i - 1]["amp"] == 0 and ss[i + 1]["amp"] == 0:
                da = np.subtract(tilt(ss[i]), 0.5 * (np.add(tilt(ss[i - 1]), tilt(ss[i + 1]))))
                dg = PIX * (np.array([ss[i]["cx_px"], ss[i]["cy_px"]]) - 0.5 * (np.array([ss[i - 1]["cx_px"], ss[i - 1]["cy_px"]])
                                                                           + np.array([ss[i + 1]["cx_px"], ss[i + 1]["cy_px"]])))
                r.append(np.hypot(*dg) / np.hypot(*da))
        if r:
            r = np.array(r)
            p(f"  Noll {mode} +-{amp:g}: |GC shift| / |SHS tilt| per difference {np.round(r, 4).tolist()} -> mean {r.mean():.4f} +- "
              f"{r.std(ddof=1) / np.sqrt(len(r)) if len(r) > 1 else np.nan:.4f} mm")
(RUN / f"tilt_cal_analysis{'_shsworks' if a.shsworks else ''}.json").write_text(json.dumps(out, indent=1, default=float))
(RUN / f"tilt_cal_analysis{'_shsworks' if a.shsworks else ''}.out").write_text("\n".join(lines) + "\n")

M, res, al, g = solve(ST)
fig, ax = plt.subplots(1, 3, figsize=(15, 4.4))
pred = (al @ M.T); g0 = g - g.mean(0); pr0 = pred - pred.mean(0)
ax[0].plot(al[:, 0], al[:, 1], "o"); ax[0].set_xlabel("SHS tilt x [mrad]"); ax[0].set_ylabel("SHS tilt y [mrad]")
ax[0].set_title("(a) beam tilt read by the SHS, every state", fontsize=9)
ax[1].plot(pr0[:, 0], g0[:, 0], "o", label="GC x"); ax[1].plot(pr0[:, 1], g0[:, 1], "s", label="GC y")
lim = np.abs(np.r_[g0.ravel(), pr0.ravel()]).max() * 1.1; ax[1].plot([-lim, lim], [-lim, lim], "k-", lw=0.6)
ax[1].set_xlabel("GC shift predicted from the SHS tilt [um]"); ax[1].set_ylabel("GC shift measured [um]")
ax[1].set_title(f"(b) GC spot shift against SHS tilt: f_eff = {out['fits']['all']['f_eff_mm']:.3f} mm", fontsize=9); ax[1].legend(fontsize=8)
ax[2].plot(res[:, 0], "o-", label="x"); ax[2].plot(res[:, 1], "s-", label="y"); ax[2].set_xlabel("state (order of acquisition)")
ax[2].set_ylabel("residual [um]"); ax[2].set_title("(c) residuals of the linear relation", fontsize=9); ax[2].legend(fontsize=8)
for x in ax:
    x.grid(alpha=0.3)
fig.tight_layout(); fig.savefig(RUN / f"tilt_cal_analysis{'_shsworks' if a.shsworks else ''}.png", dpi=110)
