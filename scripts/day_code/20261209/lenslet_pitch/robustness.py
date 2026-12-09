"""Robustness of d / p from the spot diffraction (Dummy LOR REF WFS), day script 9 Dec 2026.

Answers the quick independent check of 9 Dec (log 20261209 §3): does d / p (otf_cutoff.py) move when
(a) only the central, fully illuminated spots are used, (b) the box is 96 px instead of 128 px, and (c) on synthetic
frames that include the coherent light of the neighbouring lenslets (HeNe), a converging beam and a Gaussian
illumination? Also fixes the fit ranges: floor beyond 1.5 fc and fit below 1.3 fc of a first estimate (the first
version used a fixed fc0 = 0.11, i.e. 1.43 and 1.16 fc).

Coherent synthetic frame (own): incident field A(xi) exp(-i pi u xi^2 / lambda) (u = convergence, 1 / m), each
lenslet i of pitch p multiplies by exp(-i pi (xi - c_i)^2 / (lambda f_l)), Fresnel propagation over d to the camera.
For a separable illumination the 2D field is Ex(x) Ey(y), so the intensity is the outer product of the 1D
intensities; pixel integration by 5 x oversampling; photon and read noise. Writes robustness.json, robustness.png.
"""
from __future__ import annotations

import importlib.util
import json
from pathlib import Path

import numpy as np
from astropy.io import fits
from scipy import optimize

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

OUT = Path(__file__).resolve().parent
ROOT = OUT.parents[2]
spec = importlib.util.spec_from_file_location("otf", OUT / "otf_cutoff.py")
otf = importlib.util.module_from_spec(spec)
spec.loader.exec_module(otf)
LAM, PIX = otf.LAM_UM, otf.PIX_UM


def fit2(f, power):
    """Two passes: fc from a first fit, then floor beyond 1.5 fc and fit below 1.3 fc."""
    fc = 0.11
    for _ in range(2):
        floor = power[f > 1.5 * fc].mean()
        m = np.sqrt(np.clip(power - floor, 0, None)); m = m / m[0]
        sel = (f > 0) & (f < 1.3 * fc)
        popt, _ = optimize.curve_fit(otf.mtf_model, f[sel], m[sel], p0=[1, fc, 0.1, 0.3], max_nfev=20000,
                                     x_scale=[1, 0.01, 0.1, 0.3], bounds=([0.5, 0.05, 0, 0], [1.5, 0.2, 3, 5]))
        fc = popt[1]
    return popt


def q_of(img, box, central):
    otf.BOX = box
    boxes, r = otf.spot_boxes(img)
    if central:
        # fully illuminated: flux at least 0.6 of the brightest spot (shs spots: x, y, flux)
        a = img - np.median(img); h = box // 2
        fl = np.array([b.sum() for b in boxes])
        boxes = [b for b, v in zip(boxes, fl) if v > 0.6 * fl.max()]
    f, mt, _ = otf.mtf_along_axes(boxes, r["rotation_deg"])
    q = [PIX / (LAM * fit2(f, mt[k])[1]) for k in ("x", "y")]
    return q, len(boxes)


def field_1d(p_um, d_um, fl_um, u_per_um, n_len, w_um, x_px, rng):
    """Camera-plane field (1D) of n_len coherent lenslets."""
    xi = np.arange(-n_len * p_um / 2, n_len * p_um / 2, 0.5)
    c = (np.floor(xi / p_um) + 0.5) * p_um
    e = np.exp(-(xi / w_um) ** 2) * np.exp(-1j * np.pi * u_per_um * xi ** 2 / LAM) \
        * np.exp(-1j * np.pi * (xi - c) ** 2 / (LAM * fl_um))
    out = np.empty(x_px.size, complex)
    xc = x_px * PIX
    for k in range(0, xc.size, 400):
        X = xc[k:k + 400, None]
        out[k:k + 400] = (e[None, :] * np.exp(1j * np.pi * (X - xi[None, :]) ** 2 / (LAM * d_um))).sum(1) * 0.5
    return out


def coherent_frame(q_true, u_per_m=2.0, p_um=384.0, fl_um=13460.0, n_len=13, w_um=2400.0, peak=3000.0, seed=3):
    rng = np.random.default_rng(seed)
    d = q_true * p_um
    os_ = 5
    half_px = int(n_len * p_um / PIX / 2 * 0.98)
    x = (np.arange(-half_px * os_, half_px * os_) + 0.5) / os_
    i1 = np.abs(field_1d(p_um, d, fl_um, u_per_m * 1e-6, n_len, w_um, x, rng)) ** 2
    i1 = i1.reshape(-1, os_).mean(1)
    img = np.outer(i1, i1)
    img = img / img.max() * peak
    img = rng.poisson(img + 20).astype(float) + rng.normal(0, 2, img.shape)
    return np.clip(np.round(img), 0, 4095)


def main():
    res = {"bench": [], "synthetic_coherent": []}
    # bench frames: one per 2 mm of the long scan and all of the short one
    for scan in ("154931_fco", "154744_fco"):
        d = json.load(open(ROOT / "data/20261204/dummy_calib" / scan / "scan.json"))
        for p in d["points"]:
            img = fits.getdata(ROOT / "data/20261204/dummy_calib" / scan / p["file"]).astype(float).mean(0)
            row = {"scan": scan, "fco_mm": round(p["fco"], 2)}
            for box in (128, 96):
                for central in (False, True):
                    q, n = q_of(img, box, central)
                    row[f"q_{box}_{'c' if central else 'all'}"] = q
                    row[f"n_{box}_{'c' if central else 'all'}"] = n
            res["bench"].append(row)
            print(scan, row["fco_mm"], {k: (np.round(v, 2).tolist() if isinstance(v, list) else v)
                                         for k, v in row.items() if k.startswith(("q_", "n_"))})
    for qt, u in ((35.0, 2.0), (35.0, 0.0), (35.0, 4.0), (36.0, 2.0)):
        img = coherent_frame(qt, u_per_m=u)
        row = {"q_true": qt, "u_per_m": u}
        for box in (128, 96):
            for central in (False, True):
                q, n = q_of(img, box, central)
                row[f"q_{box}_{'c' if central else 'all'}"] = q
                row[f"n_{box}_{'c' if central else 'all'}"] = n
        res["synthetic_coherent"].append(row)
        print("coherent", row)
    fits.writeto(OUT / "synthetic_coherent_q35_u2.fits", coherent_frame(35.0).astype(np.float32), overwrite=True)
    json.dump(res, open(OUT / "robustness.json", "w"), indent=1, default=float)

    fig, ax = plt.subplots(1, 2, figsize=(14, 5))
    b = res["bench"]
    fco = [r["fco_mm"] for r in b]
    for key, lab, mk in (("q_128_all", "box 128 px, all spots", "o"), ("q_128_c", "box 128 px, central spots", "s"),
                         ("q_96_c", "box 96 px, central spots", "^")):
        for ax_i, k in ((0, 0), (1, 1)):
            ax[ax_i].plot(fco, [r[key][k] for r in b], mk, label=lab)
    for ax_i, k in ((0, "x"), (1, "y")):
        ax[ax_i].set_title(f"d / p from the spot diffraction, {k} lattice axis\n4 Dec 2026 FCO scans, HeNe (raw, no bias correction)")
        ax[ax_i].set_xlabel("FCO position (mm)"); ax[ax_i].set_ylabel("d / p"); ax[ax_i].legend()
    fig.suptitle("Dummy LOR REF WFS, stored frames of 4 Dec 2026: robustness of d / p to the spot selection and box size (9 Dec)")
    fig.tight_layout(); fig.savefig(OUT / "robustness.png", dpi=90)


if __name__ == "__main__":
    main()
