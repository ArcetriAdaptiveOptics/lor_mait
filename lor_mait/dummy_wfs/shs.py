"""Dummy LOR REF WFS as a Shack-Hartmann sensor: spot grid, defocus (Z4) from the spot pitch, pupil position.

    from lor_mait.dummy_wfs.shs import analyse, LensletArray
    r = analyse(img, full_scale=4095, lenslet=LensletArray())   # img: REF WFS frame (any ROI), counts
    r["pitch_px"], r["z4_nm"], r["pupil_ij"], r["tt_px"]

Lenslet array (OpticStudio model references/E-MAO-PN0-01-00-00-00-DWG_02D13_LOR_dummy_noLift_argosLa_v3.zmx,
surface 49 `us_array`): 49 x 49 lenslets, pitch 0.384 mm, R = 6.15 mm in F_SILICA, so f = R / (n - 1) = 13.46 mm
at 633 nm (n = 1.4570; own computation); the optical axis falls on a lenslet corner (surface 51 "Dummy SHS (on-axis
subap corner)"). Camera Alvium G1-2040m, pixel 2.74 um, assumed at the lenslet focal plane with no relay
(user, 4 Dec 2026). Positions on the bench may differ from the model by a few mm (user).

Method (own, step by step):
1. Spots: the image is smoothed (Gaussian, sigma 2 px); local maxima above `thr` x the brightest one, at least
   0.6 pitch apart, are spot candidates; each spot centroid is the background-subtracted centre of mass in a box of
   0.6 pitch, its flux the sum in that box.
2. Grid: a lattice x = x0 + A @ (i, j) is fitted to the centroids by least squares (A: 2 x 2, pitch, rotation and
   shear), the integer indices (i, j) assigned from a first estimate (median nearest-neighbour distance and
   direction) and refined in four passes; points farther than 0.2 pitch from their lattice site (ghosts, stray
   light) are left out of the fit and of the results (`n_rejected`); single-pixel peaks (hot pixels) are not spots. Spot pitch P = mean length of the two columns of A (px).
3. Defocus: for a wavefront W = Z4 sqrt(3) (2 rho^2 - 1) (Noll Z4, RMS) over a pupil of radius a, the local slope is
   dW/dr = 4 sqrt(3) Z4 r / a^2, the spot of the lenslet at r moves by f dW/dr, so the spot lattice is the lenslet
   lattice scaled by s = P / p = 1 + 4 sqrt(3) f Z4 / a^2, i.e. Z4 = (s - 1) a^2 / (4 sqrt(3) f). a = pupil radius
   (default: from the lenslets with flux above `pupil_thr` of the brightest; it can be given). Sign: s < 1 (spots
   closer than the lenslets, converging beam) gives Z4 < 0.
4. Pupil position: flux-weighted centroid of the lenslet indices (i, j) of the spots, in lenslet units; the index
   origin is the lattice point nearest to the brightest spot. `pupil_frac` = its fractional part (0.5, 0.5 = on a
   lenslet corner, the design position). Note: with a non-uniform (e.g. Gaussian) illumination this is the
   centre of the light on the lenslets, not the edge of a pupil stop.
5. Tip-tilt: x0, the lattice origin in px (a global spot shift moves x0, a pupil shift does not).
"""
from __future__ import annotations

from dataclasses import dataclass

import numpy as np
from scipy import ndimage


@dataclass
class LensletArray:
    pitch_mm: float = 0.384
    f_mm: float = 6.15 / (1.4570 - 1.0)     # 13.46 mm (R / (n - 1), fused silica at 633 nm; own computation)
    pixel_um: float = 2.74

    @property
    def pitch_px(self) -> float:
        return self.pitch_mm * 1e3 / self.pixel_um


def find_spots(img: np.ndarray, pitch_px: float, thr: float = 0.08) -> np.ndarray:
    """Rows (x, y, flux) of the spots (step 1)."""
    a = np.asarray(img, float)
    bg = float(np.median(a))
    sm = ndimage.gaussian_filter(a - bg, 2.0)
    d = max(3, int(0.6 * pitch_px))
    peaks = (sm == ndimage.maximum_filter(sm, size=d)) & (sm > thr * sm.max())
    ys, xs = np.nonzero(peaks)
    h = int(0.3 * pitch_px)
    out = []
    for y, x in zip(ys, xs):
        y0, y1, x0, x1 = max(y - h, 0), min(y + h + 1, a.shape[0]), max(x - h, 0), min(x + h + 1, a.shape[1])
        b = a[y0:y1, x0:x1] - bg
        b = np.where(b > 0, b, 0.0)
        s = b.sum()
        if s <= 0 or np.count_nonzero(b > 0.5 * b.max()) < 3:     # hot pixel / single-pixel peak: not a spot
            continue
        yy, xx = np.mgrid[y0:y1, x0:x1]
        out.append(((b * xx).sum() / s, (b * yy).sum() / s, s))
    return np.array(out) if out else np.zeros((0, 3))


def fit_grid(sp: np.ndarray) -> dict:
    """Lattice fit (step 2): returns x0 (2,), A (2 x 2), ij (n x 2 int), residual rms (px)."""
    xy = sp[:, :2]
    ref = int(np.argmax(sp[:, 2]))
    d = np.linalg.norm(xy[:, None, :] - xy[None, :, :], axis=2)
    np.fill_diagonal(d, np.inf)
    nn = d.min(axis=1)
    p0 = float(np.median(nn))
    # first lattice vector: nearest neighbour of the brightest spot; second: the neighbour closest to 90 deg from it
    v = xy - xy[ref]
    cand = np.nonzero((np.linalg.norm(v, axis=1) > 0.7 * p0) & (np.linalg.norm(v, axis=1) < 1.3 * p0))[0]
    if len(cand) < 2:
        raise RuntimeError("spot grid: fewer than 2 neighbours around the brightest spot")
    ang = np.arctan2(v[cand, 1], v[cand, 0])
    k = cand[np.argmin(np.abs(ang))]                     # the one closest to +x
    a1 = v[k]
    a2 = np.array([-a1[1], a1[0]])                       # +90 deg
    A = np.column_stack([a1, a2])
    x0 = xy[ref].copy()
    keep = np.ones(len(xy), bool)
    for _ in range(4):
        ij = np.rint(np.linalg.solve(A, (xy - x0).T).T).astype(int)
        M = np.column_stack([np.ones(len(ij)), ij])
        coef, *_ = np.linalg.lstsq(M[keep], xy[keep], rcond=None)
        x0, A = coef[0], coef[1:].T
        res = np.linalg.norm(xy - (x0 + ij @ A.T), axis=1)
        keep = res < 0.2 * p0                                   # off-lattice points (ghosts, stray light) out of the fit
    return {"x0": x0, "A": A, "ij": ij, "keep": keep, "rms_px": float(np.sqrt((res[keep] ** 2).mean())),
            "n_rejected": int((~keep).sum()), "ref": ref}


def analyse(img: np.ndarray, full_scale: float, lenslet: LensletArray | None = None, thr: float = 0.08,
            pupil_thr: float = 0.1, pupil_radius_mm: float | None = None) -> dict:
    L = lenslet or LensletArray()
    a = np.asarray(img, float)
    sp = find_spots(a, L.pitch_px, thr)
    if len(sp) < 9:
        raise RuntimeError(f"only {len(sp)} spots found")
    g = fit_grid(sp)
    sp = sp[g["keep"]]; g["ij"] = g["ij"][g["keep"]]
    A = g["A"]
    pitch_px = float(np.mean(np.linalg.norm(A, axis=0)))
    s = pitch_px / L.pitch_px
    fl = sp[:, 2]
    w = fl / fl.max()
    ij = g["ij"].astype(float)
    pupil_ij = (w[:, None] * ij).sum(axis=0) / w.sum()
    lit = w > pupil_thr
    if pupil_radius_mm is None:
        # area of the lit lenslets -> equivalent radius (lenslet units -> mm)
        pupil_radius_mm = float(np.sqrt(lit.sum() / np.pi) * L.pitch_mm)
    a_mm = pupil_radius_mm
    z4_mm = (s - 1.0) * a_mm ** 2 / (4 * np.sqrt(3) * L.f_mm)
    rot_deg = float(np.degrees(np.arctan2(A[1, 0], A[0, 0])))
    return {"n_spots": int(len(sp)), "pitch_px": pitch_px, "pitch_xy_px": [float(np.linalg.norm(A[:, 0])), float(np.linalg.norm(A[:, 1]))],
            "scale_vs_lenslet": s, "rotation_deg": rot_deg, "grid_rms_px": g["rms_px"], "n_rejected": g["n_rejected"],
            "pupil_radius_mm": a_mm, "n_lit": int(lit.sum()), "z4_nm": float(z4_mm * 1e6),
            "pupil_ij": [float(pupil_ij[0]), float(pupil_ij[1])],
            "pupil_frac": [float(pupil_ij[0] - np.floor(pupil_ij[0])), float(pupil_ij[1] - np.floor(pupil_ij[1]))],
            "pupil_px": [float(v) for v in g["x0"] + A @ pupil_ij],
            "tt_px": [float(g["x0"][0]), float(g["x0"][1])],
            "max_over_fs": float(a.max() / full_scale), "n_full_scale": int((a >= full_scale).sum()),
            "spots": sp, "ij": g["ij"], "A": A}


def z4_from_pitch(pitch_px: float, radius_mm: float = 2.4, lenslet: LensletArray | None = None) -> float:
    """Z4 (nm RMS) from the spot pitch with a fixed pupil radius (step 3); 2.4 mm = mean radius of the lit lenslets on
    4 Dec 2026, the radius of the fco calibrations of that day."""
    L = lenslet or LensletArray()
    return float((pitch_px / L.pitch_px - 1.0) * radius_mm ** 2 / (4 * np.sqrt(3) * L.f_mm) * 1e6)


def synthetic_frame(scale: float = 1.0, pupil=(0.0, 0.0), shift_px=(0.0, 0.0), n: int = 15, rot_deg: float = 0.5,
                    shape=(2200, 2200), envelope_lenslets: float = 3.0, peak: float = 3000.0,
                    lenslet: LensletArray | None = None) -> np.ndarray:
    """Synthetic REF WFS frame for tests and simulations: Gaussian spots on a lattice of pitch scale * lenslet pitch,
    the lenslet (0, 0) at the image centre + shift_px, flux = Gaussian envelope centred at `pupil` (lenslet units)."""
    L = lenslet or LensletArray()
    p = L.pitch_px * scale
    th = np.radians(rot_deg)
    A = p * np.array([[np.cos(th), -np.sin(th)], [np.sin(th), np.cos(th)]])
    c = np.array(shape[::-1], float) / 2.0 + np.asarray(shift_px, float)
    img = np.zeros(shape)
    yy, xx = np.mgrid[0:25, 0:25]
    for i in range(-(n // 2), n // 2 + 1):
        for j in range(-(n // 2), n // 2 + 1):
            fl = np.exp(-((i - pupil[0]) ** 2 + (j - pupil[1]) ** 2) / (2 * envelope_lenslets ** 2))
            if fl < 0.05:
                continue
            x, y = c + A @ np.array([i, j])
            x0, y0 = int(x) - 12, int(y) - 12
            if x0 < 0 or y0 < 0 or x0 + 25 > shape[1] or y0 + 25 > shape[0]:
                continue
            img[y0:y0 + 25, x0:x0 + 25] += peak * fl * np.exp(-((xx + x0 - x) ** 2 + (yy + y0 - y) ** 2) / (2 * 2.5 ** 2))
    return img
