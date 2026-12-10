# -*- coding: utf-8 -*-
"""Copied on 10 Dec 2026 from data/20261209/ for the recalibration after the FCO axis alignment (log 20261210 section 6).
Dummy LOR, 4 Dec 2026: fit of the FCO -> Z4 and PSM -> pupil calibrations from the scans of calib_scan.py.
Copied on 9 Dec 2026 for the PSM calibration after the source and the FCO mount were moved (log 20261209 §7): used
with --psm-only --psm-scan <HHMMSS>_psm, the FCO part is skipped (the FCO calibration of 9 Dec is written by
data/20261209/fco_calib/write_fco_calib_1607.py); labels, source and supersedes say 9 Dec.

Inputs (this folder): 154744_fco/ (FCO 3-23 mm, full frame, 147 us), 154931_fco/ (FCO 0-6 mm, ROI, 82.5 us),
155025_psm/ (PSM A, B 3-7 V around 5 V, FCO 13 mm).
Outputs (this folder): fit_calib.json, fco_z4_fit.png, psm_pupil_fit.png, and the two calibration files written to
dummy_wfs/calibration/fco/ and psm/ when run with --write.

FCO: spot pitch P (px) vs FCO position x is fitted by a straight line on all points of the two scans; s = P / p0
(p0 = 140.15 px = 0.384 mm / 2.74 um, design lenslet pitch); Z4 = (s - 1) a^2 / (4 sqrt(3) f) with a fixed pupil
radius a = 2.4 mm (mean radius of the lit lenslets) and f = 13.46 mm (lor_mait.dummy_wfs.shs, own computation). The
zero of Z4 (P = p0) does not depend on a or f.
PSM: the pupil centre relative to the lenslet grid u = (i, j) (lenslet units, flux-weighted index centroid) has an
arbitrary integer origin per frame; it is unwrapped against the camera-pixel centroid (u + k, k integer, closest
to the pixel motion / pitch), then u = u0 + M (V - V0) is fitted by least squares (M: 2 x 2, lenslets per V).
"""
from __future__ import annotations

# 9 Dec 2026: provenance text by PSM scan (161006_psm: after the source and FCO mount were moved, log §7;
# 163459_psm: after the REF WFS assembly was moved to the collimator focal plane, log §9)
import sys as _sys
_SCAN = next((v for v in _sys.argv if v.endswith("_psm")), "161006_psm")
STATE, SUPERSEDES, NOTE = {
    "130224_psm": ("after the mechanical pupil centring with the PSM at mid-range", "20261210_1224_psm.yaml",
                   "Pupil centred mechanically on the sensor centre with the PSM at 5 V, 5 V (user, 10 Dec 12:50); scan around 5 V, 5 V. Log 20261210 section 7.3."),
}.get(_SCAN, ("after the FCO axis alignment", "20261209_1635_psm.yaml",
               "After the FCO axis alignment (user, 10 Dec). Log 20261210 section 6."))

import argparse
import datetime as dt
import json
import sys
from pathlib import Path

import numpy as np
import yaml

OUT = Path(__file__).resolve().parent
ROOT = OUT.parents[2]
sys.path.insert(0, str(ROOT))
import matplotlib  # noqa: E402
matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
from lor_mait.dummy_wfs.shs import LensletArray  # noqa: E402

L = LensletArray()
P0 = L.pitch_px
A_MM = 2.4


def z4_nm(pitch):
    return (np.asarray(pitch) / P0 - 1) * A_MM ** 2 / (4 * np.sqrt(3) * L.f_mm) * 1e6


def load(name):
    """scan_v2.json (frames re-analysed at 15:5x with the outlier rejection of lor_mait.dummy_wfs.shs) when present."""
    f = OUT / name / "scan_v2.json"
    return json.loads((f if f.exists() else OUT / name / "scan.json").read_text(encoding="utf-8"))


def unwrap(pts):
    """u continuous: integer jumps of the index origin removed using the pixel centroid motion."""
    u = []
    ref_px = np.array(pts[0]["pupil_px"]); ref_u = np.array(pts[0]["pupil_ij"])
    for q in pts:
        du_px = (np.array(q["pupil_px"]) - ref_px) / np.array(q["pitch_xy_px"])
        raw = np.array(q["pupil_ij"])
        k = np.rint(ref_u + du_px - raw)
        u.append(raw + k)
    return np.array(u)


def main():
    ap = argparse.ArgumentParser(); ap.add_argument("--write", action="store_true")
    ap.add_argument("--psm-scan", default="155025_psm", help="16:16: also 161445_psm (FCO 0 mm, around the set point)")
    ap.add_argument("--psm-only", action="store_true", help="write only the psm calibration")
    a = ap.parse_args()
    res = {}
    if not a.psm_only:
        # ---------------- FCO
        sc = [("154744_fco", "full frame, 147 us"), ("154931_fco", "ROI 2496 x 2500, 82.5 us")]
        xs, ps = [], []
        fig, ax = plt.subplots(1, 2, figsize=(12, 4.6))
        for (n, lab), mk in zip(sc, ("o", "s")):
            pts = [q for q in load(n)["points"] if "pitch_px" in q]
            x = np.array([q["fco"] for q in pts]); p = np.array([q["pitch_px"] for q in pts])
            xs += list(x); ps += list(p)
            ax[0].plot(x, p, mk, mfc="none", label=f"4 Dec 2026 15:4x, {lab}")
        xs, ps = np.array(xs), np.array(ps)
        c = np.polyfit(xs, ps, 1); rms = float(np.std(ps - np.polyval(c, xs), ddof=2))
        x0 = (P0 - c[1]) / c[0]
        xx = np.linspace(-12, 26, 100)
        ax[0].plot(xx, np.polyval(c, xx), "k-", lw=0.8, label=f"line: {c[0]:+.4f} px/mm, rms {rms:.2f} px")
        ax[0].axhline(P0, color="C2", ls="--", label=f"collimated: design lenslet pitch {P0:.2f} px")
        ax[0].axvspan(0, 26, color="0.92", zorder=-1, label="FCO travel 0-26 mm")
        ax[0].plot([x0], [P0], "C3x", ms=10, label=f"Z4 = 0 at FCO {x0:.1f} mm (outside travel)")
        ax[0].set_xlabel("FCO position (mm)"); ax[0].set_ylabel("REF WFS spot pitch (px)")
        ax[0].set_title("Dummy LOR, 4 Dec 2026, HeNe, PSM A = B = 5 V\nspot pitch vs FCO position")
        ax[0].legend(fontsize=7.5); ax[0].grid(alpha=0.3)
        zs = z4_nm(ps); cz = np.polyfit(xs, zs, 1)
        ax[1].plot(xs, zs, "o", mfc="none", label="measured (from the spot pitch)")
        ax[1].plot(xx, np.polyval(cz, xx), "k-", lw=0.8, label=f"line: {cz[0]:+.0f} nm/mm")
        ax[1].axhline(0, color="C2", ls="--"); ax[1].axvspan(0, 26, color="0.92", zorder=-1)
        ax[1].set_xlabel("FCO position (mm)"); ax[1].set_ylabel("Z4 RMS (nm), pupil radius 2.4 mm")
        ax[1].set_title("Dummy LOR, 4 Dec 2026, HeNe\nfocus Z4 on the REF WFS vs FCO position (own conversion)")
        ax[1].legend(fontsize=7.5); ax[1].grid(alpha=0.3)
        fig.tight_layout(); fig.savefig(OUT / "fco_z4_fit.png", dpi=110); plt.close(fig)
        res["fco"] = {"pitch_slope_px_per_mm": c[0], "pitch_at_0_px": c[1], "fit_rms_px": rms, "n": len(xs),
                      "z4_slope_nm_per_mm": cz[0], "z4_at_0_nm": cz[1], "z4_zero_position_mm": x0,
                      "z4_fit_rms_nm": float(np.std(zs - np.polyval(cz, xs), ddof=2)),
                      "pupil_radius_mm": A_MM, "f_mm": L.f_mm, "p0_px": P0}
        print("FCO", res["fco"])
    # ---------------- PSM
    scan = load(a.psm_scan); pts = scan["points"]
    V0 = np.array([scan["psm_start"]["A"], scan["psm_start"]["B"]])
    V = np.array([[q["psm"]["A"], q["psm"]["B"]] for q in pts])
    U = unwrap(pts)
    X = np.array([q["pupil_px"] for q in pts])
    M_ = np.column_stack([np.ones(len(V)), V - V0])
    cu, *_ = np.linalg.lstsq(M_, U, rcond=None); u0, Mu = cu[0], cu[1:].T     # Mu[:, k] = du/dV_k
    ru = U - (u0 + (V - V0) @ Mu.T); urms = float(np.sqrt((ru ** 2).sum(axis=1).mean()))
    cx, *_ = np.linalg.lstsq(M_, X, rcond=None); Mx = cx[1:].T
    # target: nearest lenslet corner (frac 0.5, 0.5), the design position (OpticStudio surface 51)
    corner = np.floor(u0) + 0.5
    dV = np.linalg.solve(Mu, corner - u0); Vt = V0 + dV
    res["psm"] = {"scan": a.psm_scan, "V0": V0.tolist(), "u0_at_V0": u0.tolist(), "matrix_lenslet_per_V": Mu.tolist(), "fit_rms_lenslet": urms,
                  "matrix_px_per_V": Mx.tolist(), "cond": float(np.linalg.cond(Mu)), "n": len(V),
                  "corner_target": corner.tolist(), "V_target": Vt.tolist()}
    print("PSM", res["psm"])
    fig, ax = plt.subplots(1, 2, figsize=(12, 5))
    for k, (axn, col) in enumerate((("A", "C0"), ("B", "C1"))):
        sel = np.abs(V[:, 1 - k] - V0[1 - k]) < 2e-3
        for j, nm in enumerate(("i (x)", "j (y)")):
            ax[k].plot(V[sel, k], U[sel, j], "os"[j], mfc="none", color=f"C{j}", label=f"pupil {nm}")
            vv = np.linspace(V[:, k].min() - 0.3, V[:, k].max() + 0.3, 10)
            ax[k].plot(vv, u0[j] + Mu[j, k] * (vv - V0[k]), "-", color=f"C{j}", lw=0.8,
                       label=f"fit d{nm[0]}/d{axn} = {Mu[j, k]:+.3f} lenslet/V")
        ax[k].set_xlabel(f"PSM {axn} (V at the AFG; the other axis at {V0[1 - k]:.3f} V)")
        ax[k].set_ylabel("pupil centre on the lenslet grid (lenslets)")
        ax[k].set_title(f"Dummy LOR, 10 Dec 2026, HeNe, FCO {pts[0]['fco']:.2f} mm\n({STATE}): pupil centre vs PSM {axn}", fontsize=10)
        ax[k].legend(fontsize=8); ax[k].grid(alpha=0.3)
    fig.tight_layout(); fig.savefig(OUT / ("psm_pupil_fit.png" if a.psm_scan == "155025_psm" else f"psm_pupil_fit_{a.psm_scan}.png"), dpi=110); plt.close(fig)
    (OUT / ("fit_calib.json" if a.psm_scan == "155025_psm" else f"fit_calib_{a.psm_scan}.json")).write_text(json.dumps(res, indent=1), encoding="utf-8")
    if a.write:
        now = dt.datetime.now()
        stamp = f"{now:%Y%m%d_%H%M}"
        fco = None if a.psm_only else {"kind": "fco_z4", "created": f"{now:%Y-%m-%dT%H:%M}",
               "source": "data/20261204/dummy_calib/ (154744_fco, 154931_fco, scan_v2.json; fit_calib.py)", "supersedes": "20261204_1552_fco.yaml",
               "fco_axis": "1", "fco_units": "mm", "z4_units": "nm",
               "slope": round(float(cz[0]), 2), "z4_zero_position": round(float(x0), 3),
               "fit_range": [0.0, 23.0], "fit_rms": round(res["fco"]["z4_fit_rms_nm"], 1),
               "note": (f"Z4 from the REF WFS spot pitch vs the design lenslet pitch {P0:.2f} px (0.384 mm / 2.74 um), "
                        f"pupil radius {A_MM} mm, f {L.f_mm:.2f} mm (own conversion). Z4 = 0 is outside the FCO "
                        f"travel 0-26 mm (extrapolated); minimum |Z4| inside the travel at 0 mm "
                        f"({cz[1]:.0f} nm). Pitch slope {c[0]:+.4f} px/mm. Log 20261204 section 11.")}
        psm = {"kind": "psm_pupil", "created": f"{now:%Y-%m-%dT%H:%M}",
               "source": f"data/20261210/fco_recal/{a.psm_scan}/ (fit_calib.py --psm-only --psm-scan {a.psm_scan})", "supersedes": SUPERSEDES,
               "psm_axes": ["A", "B"], "psm_units": "V", "pupil_units": "lenslet",
               "reference_psm": {"A": round(float(V0[0]), 4), "B": round(float(V0[1]), 4)}, "reference_pupil": [round(float(v), 4) for v in u0],
               "matrix": [[round(float(v), 5) for v in row] for row in Mu],
               "pupil_target": [round(float(v), 4) for v in corner],
               "fit_rms": round(urms, 4),
               "note": ("Pupil centre = flux-weighted centroid of the lenslet indices of the REF WFS spots, lenslet "
                        f"units, integer origin of the frames of {a.psm_scan} at the reference PSM (only the fractional part is "
                        "meaningful on another day). Target = nearest lenslet corner (OpticStudio: optical axis on a "
                        f"subaperture corner). FCO {pts[0]['fco']:.1f} mm. Matrix in camera px per V: "
                        f"{[[round(float(v), 2) for v in r] for r in Mx]}. {NOTE}")}
        for loop, d in ((("psm", psm),) if a.psm_only else (("fco", fco), ("psm", psm))):
            f = ROOT / "dummy_wfs" / "calibration" / loop / f"{stamp}_{loop}.yaml"
            f.write_text("# Dummy LOR loop calibration (dummy_wfs/calibration/README.md). Never edited.\n"
                         + yaml.safe_dump(d, sort_keys=False, allow_unicode=True), encoding="utf-8")
            print("written", f)


if __name__ == "__main__":
    main()
