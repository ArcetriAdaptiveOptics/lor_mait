"""A-28, 7 Nov 2026 (writing session, stored data only, no instrument): own centroiding of the raw SHS frames saved by
dm_diff.py (2 raw frames per state) and own Noll fit of the slopes, INCLUDING tilt (Z2, Z3), which SHSWorks' Zernikes
are not stored with (noll_nm() keeps Fringe C3..C17 only; the json keeps abs_tilt_x/y_mrad).

Purpose: (1) check the SHSWorks ISO/Fringe -> Noll conversion of every term against an independent fit of the same
frames; (2) measure the tilt response to commanded coma (sub-pupil test: a concentric sub-pupil of radius k turns
1 unit of commanded coma into k^3 coma + 2 sqrt2 (k^3 - k) tilt); (3) check what SHSWorks' abs_tilt is (mean slope
= "G-tilt" or Zernike tilt = "Z-tilt"); (4) refit the same slopes on the full illuminated beam instead of the 2.6 mm
mask.

Method per frame: background = 1 ADU pedestal (frames are dark-free to the eye: median 1 ADU); spots = local maxima
(15 px window) above 450 ADU (golden nSFSpotThreshold); centroid of (img - 10) clipped at 0 (golden nSFOffset) in a
15 x 15 px window (nSFSize). Positions in SHSWorks mm (x = col * 3.45 um, y = (ny - row) * 3.45 um). Spots matched to
the first frame of each run (nearest, < 6 px). Slopes = (position - mean position over the run) / f_lenslet
(1.7018 mm, golden factory). Noll gradients (j = 2..28) fitted by least squares on the spots inside the mask
(circle of diameter zfit_diam about zfit_cx, zfit_cy read from the SHSWorks items of the same run, minus the absolute
inner mask 0.60 mm), wavefront W = -(slope integral) * sign so that Z4..Z8 match SHSWorks' noll_nm sign (decided from
the data, printed). A-B-A differences as dm_diff.py.

usage: python raw_slopes.py   -> raw_slopes.json, raw_slopes.out, centroids/<stamp>_A<A>_m<m>.npz (positions [mm] per frame)
"""
import json
import sys
from pathlib import Path

import numpy as np
from scipy.ndimage import maximum_filter

OUT = Path(__file__).resolve().parent; ROOT = OUT.parents[2]
sys.path.insert(0, str(ROOT)); sys.path.insert(0, str(OUT))
from relay_align.lab.shs_robust import read_frame          # noqa: E402
from zernike_tools import noll_to_nm, zernike               # noqa: E402

PX = 3.45e-3; FL = 1.7018; THR = 450.0; OFF = 10.0; HW = 7
JS = list(range(2, 29))
SIGNS = (1, -1, 1, -1, 1)
RUNS = [("20261106", "141946"), ("20261106", "120712")]
log = []


def p(*a):
    s = " ".join(str(x) for x in a); print(s, flush=True); log.append(s)


def spots(img):
    a = img - 1.0
    pk = (a == maximum_filter(a, 15)) & (a > THR)
    rr, cc = np.nonzero(pk)
    ok = (rr > HW) & (rr < a.shape[0] - HW - 1) & (cc > HW) & (cc < a.shape[1] - HW - 1)
    rr, cc = rr[ok], cc[ok]
    yy, xx = np.mgrid[-HW:HW + 1, -HW:HW + 1]
    out = []
    for r, c in zip(rr, cc):
        w = np.clip(a[r - HW:r + HW + 1, c - HW:c + HW + 1] - OFF, 0, None)
        s = w.sum()
        out.append((c + (w * xx).sum() / s, r + (w * yy).sum() / s, a[r, c]))
    o = np.array(out)
    ny = img.shape[0]
    return np.column_stack([o[:, 0] * PX, (ny - o[:, 1]) * PX, o[:, 2]])      # x mm, y mm, peak


def grad_basis(u, v, js, h=1e-5):
    """d/du and d/dv of Noll Z_j (RMS-normalised) at points (u, v), numerically."""
    def z(j, uu, vv):
        n, m = noll_to_nm(j)
        return zernike(n, m, np.hypot(uu, vv), np.arctan2(vv, uu), "rms")
    gu = np.column_stack([(z(j, u + h, v) - z(j, u - h, v)) / (2 * h) for j in js])
    gv = np.column_stack([(z(j, u, v + h) - z(j, u, v - h)) / (2 * h) for j in js])
    return gu, gv


def fit_coefs(x, y, sx, sy, cx, cy, R, inner_r, js=JS):
    """Noll coefficients [nm] of W from slopes sx, sy [rad] at (x, y) [mm], unit disk of radius R [mm] about (cx, cy)."""
    u, v = (x - cx) / R, (y - cy) / R
    sel = (np.hypot(u, v) <= 1.0) & (np.hypot(x - cx, y - cy) >= inner_r)
    gu, gv = grad_basis(u[sel], v[sel], js)
    A = np.vstack([gu, gv]); b = np.concatenate([sx[sel], sy[sel]]) * R * 1e6      # dW/du in nm
    c, *_ = np.linalg.lstsq(A, b, rcond=None)
    return c, int(sel.sum()), float(np.mean(sx[sel]) * 1e3), float(np.mean(sy[sel]) * 1e3)


def main():
    res = {}
    (OUT / "centroids").mkdir(exist_ok=True)
    for day, stamp in RUNS:
        d = ROOT / "data" / day / "shs_diff"
        js_ = json.loads((d / f"dm_diff_{stamp}.json").read_text())
        it0 = js_["runs"][0]["states"][0]["rows"][0]["items"]
        cx, cy, D = it0["zfit_cx_mm"], it0["zfit_cy_mm"], it0["zfit_diam_mm"]
        p(f"\n=== run {day} {stamp}: source {js_['source']}, rot {js_.get('rot_deg', 0)}, zfit centre ({cx:.4f}, {cy:.4f}) mm,"
          f" diameter {D:.4f} mm")
        res[stamp] = {"cx": cx, "cy": cy, "D": D, "runs": []}
        for run in js_["runs"]:
            m, A = run["mode"], run["A_nm"]
            fol = d / f"frames_{stamp}"
            frames = []
            for k in range(5):
                for f in sorted((fol / f"A{A:.0f}_m{m}_s{k}").glob("light_*.big")):
                    frames.append((k, spots(read_frame(f))))
            ref = frames[0][1]
            P = np.full((len(frames), len(ref), 2), np.nan)
            for i, (k, s) in enumerate(frames):
                dd = np.hypot(ref[:, None, 0] - s[None, :, 0], ref[:, None, 1] - s[None, :, 1])
                jn = dd.argmin(1); okm = dd[np.arange(len(ref)), jn] < 6 * PX
                P[i, okm] = s[jn[okm], :2]
            good = ~np.isnan(P[..., 0]).any(0)
            P = P[:, good]; x0, y0 = P[..., 0].mean(0), P[..., 1].mean(0)
            # full beam extent from the first frame (all spots): for the full-beam refit
            rows = []
            for i, (k, s) in enumerate(frames):
                sx = (P[i, :, 0] - x0) * 1.0 / FL; sy = (P[i, :, 1] - y0) * 1.0 / FL      # mm / mm = rad
                c, nsel, gx, gy = fit_coefs(x0, y0, sx, sy, cx, cy, D / 2, 0.30)
                rows.append({"state": k, "coef": c.tolist(), "nsel": nsel, "gx_mrad": gx, "gy_mrad": gy})
            rb = np.hypot(x0 - cx, y0 - cy).max()
            p(f"  m{m} A{A:.0f}: {len(frames)} frames, {len(ref)} spots in frame 0, {good.sum()} matched in all,"
              f" {rows[0]['nsel']} in the mask; farthest matched spot {rb:.3f} mm from the fit centre")
            res[stamp]["runs"].append({"mode": m, "A_nm": A, "rows": rows})
            np.savez_compressed(OUT / "centroids" / f"{stamp}_A{A:.0f}_m{m}.npz", P=P,
                                state=np.array([k for k, _ in frames]), peak0=ref[good, 2])
    (OUT / "raw_slopes.json").write_text(json.dumps(res))
    (OUT / "raw_slopes.out").write_text("\n".join(log) + "\n", encoding="utf-8")


if __name__ == "__main__":
    main()
