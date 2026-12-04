"""Zernike command basis of the DM BAX699 (bench/ZernikeCmd.fits), rotated about the pupil centre in software.

Until 17 Nov 2026 the SHS saw the DM transposed, with sign -1 and rotated by 3.0 deg (claim C-49, log 20261105
§14-15, 20261106). Since the SHS / GC swap (SHS direct after the focus, GC in reflection; log 20261118 §8) there is
one reflection fewer: the SHS sees the DM rotated by 90 deg with sign -1, plus 3.4 +- 0.1 deg; the measured
cross-talk angles changed sign. Correction (18 Nov 18:30): the cancelling angle is NOT +3.4 (that doubled the
cross-talk to -6.76 / +6.71 deg, dm_diff --rot 3.4): predicted alpha = -3.4, same sign as before, not yet run
(log 20261118 §8).
A commanded astigmatism leaks into its partner as tan(m alpha). The rotation can be removed in software by
mixing each cos / sin pair of the command basis (exact for ideal Zernike commands of a linear DM):

    f(rho, phi - alpha):  cos(m(phi - alpha)) = cos(m alpha) cos(m phi) + sin(m alpha) sin(m phi)
                          sin(m(phi - alpha)) = cos(m alpha) sin(m phi) - sin(m alpha) cos(m phi)

so the command of the cos mode rotated by alpha is cos(m alpha) C_cos + sin(m alpha) C_sin, and that of the sin mode
cos(m alpha) C_sin - sin(m alpha) C_cos. Positive alpha rotates the pattern counter-clockwise in the DM frame (the
frame of the ZernikeCmd calibration). The angle to use is the one that cancels the measured cross-talk:
alpha = -theta_measured, with theta from data/YYYYMMDD/shs_diff/dm_diff.py in the same sign convention.

ZernikeCmd.fits: shape (10, 97), row k = Noll Z(k+1), command per metre of wavefront RMS (log 20261105 §14).
Noll: even j = cos(m phi), odd j = sin(m phi).
"""
from __future__ import annotations

from pathlib import Path

import numpy as np

from lor_mait.paths import ROOT, las_calibration
ZCMD = las_calibration("ZernikeCmd.fits")

# (cos row, sin row, m) of ZernikeCmd: rows are Noll - 1
PAIRS = ((1, 2, 1),          # Z2 (x tilt, cos) / Z3 (y tilt, sin)
         (5, 4, 2),          # Z6 (cos 2phi) / Z5 (sin 2phi)
         (7, 6, 1),          # Z8 (coma cos) / Z7 (coma sin)
         (9, 8, 3))          # Z10 (trefoil cos) / Z9 (trefoil sin)


def load_zernike_cmd(path: Path = ZCMD) -> np.ndarray:
    from astropy.io import fits
    return np.asarray(fits.getdata(path), dtype=float)


def rotate_basis(zc: np.ndarray, alpha_deg: float) -> np.ndarray:
    """ZernikeCmd rows rotated by alpha (deg) about the pupil centre; m = 0 rows (piston, focus) unchanged."""
    out = np.array(zc, dtype=float, copy=True)
    a = np.radians(alpha_deg)
    for c, s, m in PAIRS:
        if max(c, s) >= len(zc):
            continue
        cm, sm = np.cos(m * a), np.sin(m * a)
        out[c] = cm * zc[c] + sm * zc[s]
        out[s] = cm * zc[s] - sm * zc[c]
    return out


def command(zc: np.ndarray, coeffs_nm: dict[int, float]) -> np.ndarray:
    """DM command (normalised units) for {Noll j: nm RMS of wavefront}, added to a flat by the caller."""
    cmd = np.zeros(zc.shape[1])
    for j, nm in coeffs_nm.items():
        cmd += nm * 1e-9 * zc[j - 1]
    return cmd
