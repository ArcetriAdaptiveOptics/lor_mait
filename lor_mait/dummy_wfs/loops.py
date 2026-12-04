"""Dummy LOR alignment loops on the REF WFS: pupil centring with the PSM, focus with the FCO.

    from lor_mait.dummy_wfs import loops
    r = loops.centre_pupil(psm, grab, full_scale, cal_psm)        # cal: data of a psm_pupil calibration
    r = loops.focus(fco, grab, full_scale, cal_fco, target_z4_nm=0.0)

`grab()` returns one REF WFS frame (counts); `measure` averages `nframes` frames and runs
lor_mait.dummy_wfs.shs.analyse.

Pupil loop. Error = fractional position of the pupil centre in its lenslet cell minus the target (0.5, 0.5 = lenslet
corner, the design position), wrapped to [-0.5, 0.5) lenslet: it does not depend on the arbitrary integer origin of
the lenslet indices. Correction dV = -gain M^-1 error (M = `matrix` of the calibration, lenslets per V), clipped to the
PSM travel. Converged when |error| < tol on both axes. Gain 1 on the first step, `gain_after_first` (0.5) after
it: on 4 Dec 2026 small corrections (about 0.1 V) moved the pupil about twice as much as the matrix predicts
(open-loop piezo), and with gain 1 one trial out of four oscillated at +-0.025 lenslet (log 20261204 section 11.10).
Holding, the pupil is stable to about 0.005 lenslet RMS; tol 0.04 by default, 0.02 reachable.

Focus loop. Z4 from the spot pitch with the fixed pupil radius of the calibration (`z4_from_pitch`); correction
dx = gain (target - Z4) / slope, clipped to the FCO travel. Status OK (|error| < tol_nm), LIMIT (the stage is at the
end of its travel and the error still points beyond it: the target is not reachable, e.g. Z4 = 0 on 4 Dec 2026), or
NOT_CONVERGED.
"""
from __future__ import annotations

from typing import Callable

import numpy as np

from .shs import analyse, z4_from_pitch

KEEP = ("n_spots", "n_rejected", "pitch_px", "scale_vs_lenslet", "rotation_deg", "grid_rms_px", "pupil_ij",
        "pupil_frac", "pupil_px", "tt_px", "max_over_fs", "n_full_scale")


def wrap(x):
    return (np.asarray(x, float) + 0.5) % 1.0 - 0.5


def measure(grab: Callable[[], np.ndarray], full_scale: float, nframes: int = 3, thr: float = 0.03,
            radius_mm: float = 2.4) -> dict:
    img = np.mean([np.asarray(grab(), float) for _ in range(nframes)], axis=0)
    r = analyse(img, full_scale, thr=thr)
    out = {k: (r[k].tolist() if hasattr(r[k], "tolist") else r[k]) for k in KEEP}
    out["z4_nm"] = z4_from_pitch(r["pitch_px"], radius_mm)
    out["z4_radius_mm"] = radius_mm
    return out


def centre_pupil(psm, grab, full_scale: float, cal: dict, target_frac=(0.5, 0.5), tol: float = 0.04,
                 max_iter: int = 6, gain: float = 1.0, gain_after_first: float = 0.5, nframes: int = 3,
                 log: Callable = print) -> dict:
    axes = [str(a) for a in cal["psm_axes"]]
    M = np.asarray(cal["matrix"], float)
    lim = psm.limits()
    pos = psm.position(); V = np.array([pos[a] for a in axes])
    its = []
    status = "NOT_CONVERGED"
    for k in range(max_iter + 1):
        m = measure(grab, full_scale, nframes)
        err = wrap(np.array(m["pupil_frac"]) - np.asarray(target_frac))
        its.append({"k": k, "psm": dict(zip(axes, V.round(5).tolist())), "error_lenslet": err.round(4).tolist(), **m})
        log(f"pupil loop {k}: PSM {dict(zip(axes, V.round(4).tolist()))} -> cell position "
            f"({m['pupil_frac'][0]:.3f}, {m['pupil_frac'][1]:.3f}), error ({err[0]:+.3f}, {err[1]:+.3f}) lenslet")
        if np.all(np.abs(err) < tol):
            status = "OK"
            break
        if k == max_iter:
            break
        g = gain if k == 0 else gain_after_first
        Vn = V + g * np.linalg.solve(M, -err)
        Vc = np.array([np.clip(v, *lim[a]) for v, a in zip(Vn, axes)])
        if np.allclose(Vc, V) and not np.allclose(Vn, V):
            status = "LIMIT"
            break
        V = Vc
        psm.move(dict(zip(axes, V.tolist())))
    return {"status": status, "target_frac": list(target_frac), "tol": tol, "iterations": its,
            "final_psm": its[-1]["psm"], "final_error": its[-1]["error_lenslet"]}


def focus(fco, grab, full_scale: float, cal: dict, target_z4_nm: float = 0.0, tol_nm: float = 100.0,
          max_iter: int = 3, gain: float = 1.0, nframes: int = 3, radius_mm: float = 2.4,
          log: Callable = print) -> dict:
    ax = str(cal["fco_axis"]); slope = float(cal["slope"])
    lo, hi = fco.limits()[ax]
    x = fco.position()[ax]
    its = []
    status = "NOT_CONVERGED"
    for k in range(max_iter + 1):
        m = measure(grab, full_scale, nframes, radius_mm=radius_mm)
        err = m["z4_nm"] - target_z4_nm
        its.append({"k": k, "fco": round(x, 5), "error_nm": round(err, 1), **m})
        log(f"focus loop {k}: FCO {x:.4f} -> pitch {m['pitch_px']:.2f} px, Z4 {m['z4_nm']:+.0f} nm, error {err:+.0f} nm")
        if abs(err) < tol_nm:
            status = "OK"
            break
        if k == max_iter:
            break
        xn = x - gain * err / slope
        xc = float(np.clip(xn, lo, hi))
        if abs(xc - x) < 1e-4 and abs(xn - x) > 1e-4:
            status = "LIMIT"
            log(f"focus loop: target needs FCO {xn:.3f}, outside the travel [{lo}, {hi}]: stays at {x:.4f}")
            break
        x = xc
        x = fco.move({ax: x})[ax]
    return {"status": status, "target_z4_nm": target_z4_nm, "tol_nm": tol_nm, "iterations": its,
            "final_fco": its[-1]["fco"], "final_z4_nm": its[-1]["z4_nm"]}
