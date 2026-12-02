"""A-28, 7 Nov 2026 (writing session, stored files only): on which pupil, and in which units, is bench/ZernikeCmd.fits
defined?  Uses the Fizeau interaction matrix of the same calibration (CALDATA 20261015_134515, opticalib):
IMCube.fits (440 x 440 x 97, one map per Hadamard mode on the interferometer grid, per unit command, plus a uint8
mask HDU; converted to one influence function per actuator with cmd_matrix.fits), copied by the user to C:/Users/labot/Downloads/BAX699_IM_20261015_134515-.../ (log 20261016 §10,
bench/KL_20261015/kl_meta.json).

1. Surface (in IMCube units) produced by 1 um of each ZernikeCmd row: S_j = IMCube . (1e-6 * row_j).
2. Noll fit of S_j on the full valid Fizeau pupil (centre and radius from the mask): amplitude and normalisation
   (1 = Noll RMS; 1/sqrt((2-d)(n+1)) would mean peak/Fringe normalisation).
3. Coma row refitted on concentric disks of relative radius rho < 1: tilt / coma should follow 2 sqrt2 (1 - 1/rho^2)
   and be 0 at rho = 1 if the rows are Zernikes of the full Fizeau pupil.
4. Actuator pitch in Fizeau pixels from the influence-function centroids; Fizeau pupil diameter in pitches, to compare
   with the beam on the DM (20.4 mm) assuming the DM97-25 pitch of 2.5 mm (ALPAO catalogue value, not measured here).

usage: python fizeau_pupil.py -> fizeau_pupil.out, fizeau_pupil.json, fig_fizeau_pupil.png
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
from zernike_tools import noll, noll_to_nm   # noqa: E402

IMF = Path(__file__).resolve().parents[3] / "bench" / "IM_20261015_134515" / "IMCube.fits"   # copied from Downloads on 8 Nov 2026 (log 20261108 §3), same SHA-1
PITCH_MM = 2.5            # DM97-25 actuator pitch, ALPAO catalogue (assumption)
D_BEAM_DM = 350.7 / 17.17  # mm, beam on the DM (subpupil_fit.py section 6)
log = []


def p(*a):
    s = " ".join(str(x) for x in a); print(s, flush=True); log.append(s)


def nfit(img, valid, cx, cy, R, js):
    yy, xx = np.nonzero(valid)
    u, v = (xx - cx) / R, (yy - cy) / R
    sel = np.hypot(u, v) <= 1.0
    rho, th = np.hypot(u[sel], v[sel]), np.arctan2(v[sel], u[sel])
    A = np.column_stack([noll(j, rho, th) for j in js])
    c, *_ = np.linalg.lstsq(A, img[yy[sel], xx[sel]], rcond=None)
    return c, int(sel.sum())


def main():
    h = fits.open(IMF)
    IMh = h[0].data.astype(float); MK = h[1].data.astype(bool)         # (440, 440, 97) per HADAMARD mode; mask True = invalid
    H = fits.getdata(IMF.parent / "cmd_matrix.fits").astype(float)     # (97 acts, 97 modes), +-1, column = mode command
    IM = IMh @ np.linalg.inv(H)                                        # zonal: map per unit command of each actuator
    p(f"IMCube is per Hadamard mode (iffConfig modal_base hadamard); converted to zonal with cmd_matrix (cond {np.linalg.cond(H):.1f},"
      f" symmetric: {np.allclose(H, H.T)})")
    valid = ~MK.any(axis=2)
    yy, xx = np.nonzero(valid)
    cx, cy = xx.mean(), yy.mean(); Req = math.sqrt(valid.sum() / math.pi)
    Rmax = np.hypot(xx - cx, yy - cy).max()
    p(f"Fizeau valid pupil: {valid.sum()} px (kl_mask: 46022), centre ({cx:.2f}, {cy:.2f}) px, equivalent radius {Req:.2f} px,"
      f" farthest valid pixel {Rmax:.2f} px; x / y extent {np.ptp(xx)+1} / {np.ptp(yy)+1} px")
    R0 = Req
    Zc = fits.getdata(ROOT / "bench" / "ZernikeCmd.fits").astype(float)
    js = list(range(1, 23))
    res = {"cx": cx, "cy": cy, "Req": Req, "rows": {}}
    p("\n1-2. Noll fit (RMS-normalised, disk of radius R_eq) of the surface made by 1 um of each ZernikeCmd row [um]:")
    S = {}
    for r in range(10):
        img = IM @ (1e-6 * Zc[r]) * 1e6                                  # IMCube units -> um
        S[r] = img
        c, n = nfit(img, valid, cx, cy, R0, js)
        n_, m_ = noll_to_nm(r + 1)
        big = sorted([(abs(x), j) for j, x in zip(js, c) if j != r + 1], reverse=True)[:3]
        p(f"   row {r} (Noll Z{r+1}, n={n_}, m={m_:+d}): Z{r+1} = {c[r]:+.4f} um; largest others "
          + ", ".join(f"Z{j} {c[j-1]:+.4f}" for _, j in big)
          + f"; peak/Fringe normalisation would give {1/math.sqrt((2 - (m_ == 0)) * (n_ + 1)):.3f}")
        res["rows"][r] = c.tolist()
    p("   -> each row makes ~1 um RMS of its own Noll term in IMCube units on the full Fizeau pupil (Noll RMS normalisation)"
      " if the values above are ~1.")

    p("\n3. Coma / astigmatism rows refitted on concentric sub-disks of relative radius rho (Fizeau pupil):")
    rhos = np.array([0.6, 0.7, 0.8, 0.85, 0.9, 0.95, 1.0])
    curves = {}
    for r in (6, 7, 3, 4, 5, 8, 9):
        out = []
        for rho in rhos:
            c, n = nfit(S[r], valid, cx, cy, R0 * rho, js)
            out.append(c)
        out = np.array(out)
        curves[r] = out
        jt = r + 1
        if r in (6, 7):
            ti = 1 if r == 7 else 2          # Noll Z8 (row 7, cos) -> Z2 (index 1); Z7 (row 6, sin) -> Z3 (index 2)
            p(f"   row {r} (Z{jt}): " + "  ".join(f"rho {rh:.2f}: Z{jt} {o[jt-1]:+.4f} tilt Z{ti+1} {o[ti]:+.4f} ratio {o[ti]/o[jt-1]:+.3f}"
                                              f" (pred {2*math.sqrt(2)*(1-1/rh**2):+.3f})" for rh, o in zip(rhos, out)))
        else:
            p(f"   row {r} (Z{jt}): " + "  ".join(f"rho {rh:.2f}: Z{jt} {o[jt-1]:+.4f} (rho^n {rh**noll_to_nm(jt)[0]:.3f})" for rh, o in zip(rhos, out)))
    res["rhos"] = rhos.tolist(); res["curves"] = {str(k): v.tolist() for k, v in curves.items()}

    p("\n4. Actuator positions: centroid of each influence function (pixels above 50 % of its peak):")
    pos = []
    for a in range(97):
        f = np.abs(IM[:, :, a]) * valid
        pk = f.max(); w = np.where(f > 0.5 * pk, f, 0)
        Y, X = np.nonzero(w)
        pos.append(((X * w[Y, X]).sum() / w[Y, X].sum(), (Y * w[Y, X]).sum() / w[Y, X].sum(), pk))
    pos = np.array(pos)
    rows = (5, 7, 9, 11, 11, 11, 11, 11, 9, 7, 5)                     # DM97 layout (scripts/build_kl_basis.py)
    grid = np.array([(c - (n - 1) / 2, r - 5) for r, n in enumerate(rows) for c in range(n)], float)
    ok = np.ones(97, bool)
    for it in range(3):                                                # affine fit grid -> centroid, outliers out
        G = np.column_stack([grid, np.ones(97)])
        Ax, *_ = np.linalg.lstsq(G[ok], pos[ok, 0], rcond=None); Ay, *_ = np.linalg.lstsq(G[ok], pos[ok, 1], rcond=None)
        res_ = np.hypot(G @ Ax - pos[:, 0], G @ Ay - pos[:, 1])
        ok = res_ < max(3 * np.median(res_[ok]), 1.0)
    Amat = np.array([[Ax[0], Ax[1]], [Ay[0], Ay[1]]])
    sv = np.linalg.svd(Amat, compute_uv=False)
    pitch_aff = float(np.sqrt(abs(np.linalg.det(Amat))))
    # robust pitch: nearest-neighbour distances between actuators well inside the pupil, excluding the few centroids
    # pulled by weak / outside-pupil influence functions (pairs closer than 20 px)
    rpos = np.hypot(pos[:, 0] - cx, pos[:, 1] - cy); inn = rpos < 0.75 * R0
    d = np.hypot(pos[inn, None, 0] - pos[None, inn, 0], pos[inn, None, 1] - pos[None, inn, 1]) + np.eye(inn.sum()) * 1e9
    d = np.where(d < 20, 1e9, d); nn = d.min(1); nn = nn[nn < 35]
    pitch0 = float(np.median(nn))
    # refine: x and y of the inner centroids against integer column / row indices (square grid), outliers > 4 px out
    sl = []
    for q, c0 in ((0, cx), (1, cy)):
        v = pos[inn, q]; pp = pitch0
        for it in range(4):
            i = np.round((v - c0) / pp); A_ = np.column_stack([i, np.ones_like(i)])
            good = np.ones(len(v), bool)
            for it2 in range(3):
                co, *_ = np.linalg.lstsq(A_[good], v[good], rcond=None); good = np.abs(A_ @ co - v) < 4
            pp = co[0]
        sl.append((pp, int(good.sum()), float(np.std((A_ @ co - v)[good]))))
    pitch = float(np.mean([s_[0] for s_ in sl]))
    p(f"   refined pitch from the column / row positions: x {sl[0][0]:.2f} px ({sl[0][1]} actuators, rms {sl[0][2]:.2f} px),"
      f" y {sl[1][0]:.2f} px ({sl[1][1]}, rms {sl[1][2]:.2f}) -> pitch {pitch:.2f} px (used)")
    p(f"   first guess: median nearest-neighbour distance {pitch0:.2f} px (16-84 % {np.percentile(nn, 16):.2f}-{np.percentile(nn, 84):.2f},"
      f" N = {len(nn)} actuators inside 0.75 R_eq); the affine grid fit gives {pitch_aff:.2f} px but with a large residual (ordering / edge"
      f" centroids), not used")
    p(f"   affine fit of the DM97 grid to the {ok.sum()} / 97 centroids kept: pitch {np.sqrt(abs(np.linalg.det(Amat))):.2f} px (axes {sv[0]:.2f} / {sv[1]:.2f} px),"
      f" grid rotation {math.degrees(math.atan2(Ay[0], Ax[0])):+.2f} deg, residual rms {np.sqrt(np.mean(res_[ok]**2)):.2f} px,"
      f" grid centre ({Ax[2]:.2f}, {Ay[2]:.2f}) px vs pupil centre ({cx:.2f}, {cy:.2f})")
    Dfiz_pitch = 2 * Req / pitch
    p(f"   Fizeau pupil diameter = {2*Req:.1f} px = {Dfiz_pitch:.3f} pitches = {Dfiz_pitch*PITCH_MM:.2f} mm if the pitch is {PITCH_MM} mm")
    p(f"   beam on the DM {D_BEAM_DM:.2f} mm (perpendicular) / {D_BEAM_DM/math.cos(math.radians(15)):.2f} mm (plane of incidence)"
      f" = {D_BEAM_DM/PITCH_MM:.3f} / {D_BEAM_DM/math.cos(math.radians(15))/PITCH_MM:.3f} pitches")
    kdm_v = D_BEAM_DM / (Dfiz_pitch * PITCH_MM); kdm_h = kdm_v / math.cos(math.radians(15))
    kshs = 2.600 / (38.2 * 0.075)
    p(f"   -> k_DM = {kdm_v:.4f} / {kdm_h:.4f};  k_geom = k_DM x 2.600 / 2.865 = {kdm_v*kshs:.4f} / {kdm_h*kshs:.4f}")
    res |= {"pitch_px": pitch, "Dfiz_pitch": Dfiz_pitch, "kdm_v": kdm_v, "kdm_h": kdm_h, "kg_v": kdm_v * kshs, "kg_h": kdm_h * kshs,
            "act_xy": pos[:, :2].tolist()}
    (OUT / "fizeau_pupil.json").write_text(json.dumps(res, indent=1))

    fig, ax = plt.subplots(1, 3, figsize=(16, 5.2))
    a = ax[0]
    img = np.where(valid, S[7], np.nan)
    im = a.imshow(img, origin="lower", cmap="RdBu_r"); fig.colorbar(im, ax=a, label="surface in IMCube units [um] for 1 um of the row")
    a.plot(pos[:, 0], pos[:, 1], "k.", ms=3, label="actuator centroids")
    t = np.linspace(0, 2 * np.pi, 300)
    a.plot(cx + Req * np.cos(t), cy + Req * np.sin(t), "k-", lw=0.8, label=f"Fizeau pupil, R_eq {Req:.1f} px")
    rb = D_BEAM_DM / PITCH_MM * pitch / 2
    a.plot(cx + rb * np.cos(t), cy + rb * np.sin(t), "g--", lw=1, label=f"beam on the DM, round {D_BEAM_DM:.1f} mm (2.5 mm pitch)")
    a.plot(cx + rb / math.cos(math.radians(15)) * np.cos(t), cy + rb * np.sin(t), "g:", lw=1, label="same, x stretched 1/cos 15 (incidence plane, axis unknown)")
    a.set_xlim(cx - 1.25 * Req, cx + 1.25 * Req); a.set_ylim(cy - 1.25 * Req, cy + 1.25 * Req)
    a.set_title("(a) 1 um of ZernikeCmd row 7 (Noll Z8, coma)"); a.set_xlabel("Fizeau x [px]"); a.set_ylabel("Fizeau y [px]")
    a.legend(fontsize=6.5, loc="lower left")
    b = ax[1]
    rr = np.linspace(0.55, 1.0, 100)
    b.plot(rr, 2 * math.sqrt(2) * (1 - 1 / rr ** 2), "k-", label="prediction for a Zernike of the full pupil: 2 sqrt2 (1 - 1/rho^2)")
    b.plot(rhos, curves[7][:, 1] / curves[7][:, 7], "o", label="row 7 (Z8): Z2 / Z8")
    b.plot(rhos, curves[6][:, 2] / curves[6][:, 6], "s", mfc="none", label="row 6 (Z7): Z3 / Z7")
    b.set_xlabel("relative radius rho of the fit disk (1 = Fizeau pupil)"); b.set_ylabel("tilt / coma (Noll)")
    b.set_title("(b) Coma rows refitted on smaller disks of the Fizeau pupil"); b.grid(alpha=0.3); b.legend(fontsize=7)
    c = ax[2]
    for r, mk in ((3, "o"), (4, "s"), (5, "D"), (6, "^"), (7, "v"), (8, "<"), (9, ">")):
        jt = r + 1; n_ = noll_to_nm(jt)[0]
        c.plot(rhos, -curves[r][:, jt - 1], mk, mfc="none", label=f"row {r} (Z{jt}, n = {n_})")
    c.plot(rr, rr ** 2, "k-", lw=0.8, label="rho^2"); c.plot(rr, rr ** 3, "k--", lw=0.8, label="rho^3")
    c.set_xlabel("relative radius rho of the fit disk"); c.set_ylabel("-(Noll coefficient) [um] per um of the row (rows come out with sign -1)")
    c.set_title("(c) Amplitude of each row on smaller disks"); c.grid(alpha=0.3); c.legend(fontsize=7)
    fig.tight_layout(); fig.savefig(OUT / "fig_fizeau_pupil.png", dpi=110); plt.close(fig)
    (OUT / "fizeau_pupil.out").write_text("\n".join(log) + "\n", encoding="utf-8")


if __name__ == "__main__":
    main()
