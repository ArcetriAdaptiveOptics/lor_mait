"""Lenslet-to-camera distance over lenslet aperture (d / p) from the diffraction of the REF WFS spots (Dummy LOR).

Day script, 9 Dec 2026, on the stored frames of the 4 Dec FCO scans (data/20261204/dummy_calib/154744_fco,
154931_fco; Alvium G1-2040m, Mono12, HeNe 632.8 nm). Writes otf_cutoff.json and otf_cutoff.png next to itself.

Method (own, step by step):
1. Each square lenslet of side p is a square aperture; the spot on the camera at distance d is its diffraction
   pattern. In the Fresnel approximation the optical transfer function (OTF = Fourier transform of the spot
   intensity) is the autocorrelation of the lenslet aperture scaled by lambda d: along a lenslet axis it is zero
   beyond the cutoff frequency fc = p / (lambda d). Defocus and aberrations change the OTF shape below fc but not fc.
   So d / p = pixel / (lambda fc), with fc in cycles per pixel.
2. Spots: lor_mait.dummy_wfs.shs.analyse gives the centroids and the lattice rotation; spots between 0.25 and
   0.95 of full scale are cut in boxes of 128 x 128 px (spot pitch 126-137 px), background (frame median)
   subtracted.
3. The 2D power spectra of the boxes are averaged; the noise floor (mean power beyond 1.5 fc) is subtracted and the
   square root taken: the modulation transfer function (MTF). It is sampled along the two lattice axes (the lattice
   is rotated by about -0.75 deg).
4. Model: MTF(f) = A |OTF_defocus(f / fc; W)| sinc(f) exp(-2 (pi s f)^2), with OTF_defocus the 1D autocorrelation
   of a uniform slit with a quadratic phase of W waves at its edge, sinc(f) the pixel transfer function and s a
   Gaussian blur (px). Fitted parameters: A, fc, W, s, on f < 1.3 fc.
5. Validation: the same pipeline on synthetic frames with a known d / p (Fresnel diffraction of a square lenslet,
   pixel integration, photon and read noise) gives the bias of the method.
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

import numpy as np
from astropy.io import fits
from scipy import ndimage, optimize

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

OUT = Path(__file__).resolve().parent
ROOT = OUT.parents[2]
sys.path.insert(0, str(ROOT))
from lor_mait.dummy_wfs.shs import analyse, LensletArray  # noqa: E402

LAM_UM = 0.6328
PIX_UM = 2.74
BOX = 128
SCANS = ["154931_fco", "154744_fco"]


# ---------------------------------------------------------------- model
def otf_defocus(s: np.ndarray, w_waves: float, n: int = 2001) -> np.ndarray:
    """|1D OTF| of a uniform slit of unit width with phase 2 pi W (2x)^2, x in [-1/2, 1/2]; s = f / fc in [0, 1]."""
    out = np.zeros_like(s, dtype=float)
    for k, sk in enumerate(np.abs(s)):
        if sk >= 1:
            continue
        x = np.linspace(-0.5 + sk / 2, 0.5 - sk / 2, n)
        # phase difference of g(x + s/2) g*(x - s/2): 2 pi W 4 ((x+s/2)^2 - (x-s/2)^2) = 2 pi W 8 x s
        ph = 2 * np.pi * w_waves * 8 * x * sk
        out[k] = abs(np.trapezoid(np.exp(1j * ph), x))
    return out


def mtf_model(f, a, fc, w, s):
    return a * otf_defocus(f / fc, w) * np.abs(np.sinc(f)) * np.exp(-2 * (np.pi * s * f) ** 2)


# ---------------------------------------------------------------- measurement
def spot_boxes(img: np.ndarray, fs: float = 4095.0):
    r = analyse(img, full_scale=fs, lenslet=LensletArray(), thr=0.05)
    a = img - np.median(img)
    sp = r["spots"]
    h = BOX // 2
    boxes = []
    for x, y, *_ in sp:
        xi, yi = int(round(x)), int(round(y))
        if xi - h < 0 or yi - h < 0 or xi + h > a.shape[1] or yi + h > a.shape[0]:
            continue
        b = a[yi - h:yi + h, xi - h:xi + h]
        pk = ndimage.gaussian_filter(b, 1)[h - 3:h + 4, h - 3:h + 4].max()
        if not (0.25 * fs < b[h - 3:h + 4, h - 3:h + 4].max() < 0.95 * fs):
            continue
        boxes.append(b)
    return boxes, r


def mtf_along_axes(boxes, rot_deg):
    ps = np.zeros((BOX, BOX))
    for b in boxes:
        ps += np.abs(np.fft.fft2(b)) ** 2
    ps /= len(boxes)
    ps = np.fft.fftshift(ps)
    fax = np.fft.fftshift(np.fft.fftfreq(BOX))
    c = BOX // 2
    f = np.arange(0, 0.45, 1 / BOX / 2)  # cycles / px, oversampled by 2 for the slice
    th = np.deg2rad(rot_deg)
    res = {}
    for name, (ux, uy) in {"x": (np.cos(th), np.sin(th)), "y": (-np.sin(th), np.cos(th))}.items():
        # pixel coordinates in the shifted spectrum: index = c + f * BOX
        cols = c + f * ux * BOX
        rows = c + f * uy * BOX
        p = ndimage.map_coordinates(ps, [rows, cols], order=1)
        res[name] = p
    return f, res, ps


def fit_mtf(f, power, fc0=0.11):
    floor = power[f > 1.6 * fc0].mean()
    m = np.sqrt(np.clip(power - floor, 0, None))
    m = m / m[0]
    sel = (f > 0) & (f < 1.3 * fc0)
    p0 = [1.0, fc0, 0.1, 0.3]
    popt, pcov = optimize.curve_fit(mtf_model, f[sel], m[sel], p0=p0, max_nfev=20000, x_scale=[1, 0.01, 0.1, 0.3],
                                    bounds=([0.5, 0.05, 0, 0], [1.5, 0.2, 3, 5]))
    resid = m[sel] - mtf_model(f[sel], *popt)
    return popt, np.sqrt(np.diag(pcov)), m, float(np.std(resid))


# ---------------------------------------------------------------- synthetic validation
def synth_frame(q: float, w_waves: float, pitch_px: float = 133.0, n: int = 9, peak: float = 3000.0,
                rng=None) -> np.ndarray:
    """Frame of n x n spots of square lenslets with d / p = q, defocus W (waves at the lenslet edge), pixel
    integration (oversampling 5), photon noise (1 count = 1 e-, about) and 2 count read noise."""
    rng = rng or np.random.default_rng(1)
    os_ = 5
    half = 64
    xs = (np.arange(-half * os_, half * os_) + 0.5) / os_  # px, sub-pixel centres
    # 1D Fresnel field of a slit: aperture coordinate xi in units of p, observation x in px
    xi = np.linspace(-0.5, 0.5, 801)
    pix_over_p = PIX_UM / (LAM_UM * q)  # p / (lambda d) * pixel -> fc in cyc/px
    fc = pix_over_p

    def prof(x0):
        field = np.trapezoid(np.exp(1j * 2 * np.pi * (w_waves * (2 * xi[None, :]) ** 2
                                                       - fc * (xs[:, None] - x0) * xi[None, :])), xi, axis=1)
        i = np.abs(field) ** 2
        return i.reshape(-1, os_).mean(1)

    size = int(pitch_px * (n + 1))
    img = np.zeros((size, size))
    for i in range(n):
        for j in range(n):
            cx = pitch_px * (i + 1) + rng.uniform(-0.5, 0.5)
            cy = pitch_px * (j + 1) + rng.uniform(-0.5, 0.5)
            ix, iy = int(cx), int(cy)
            px = prof(cx - ix)
            py = prof(cy - iy)
            spot = np.outer(py, px)
            env = np.exp(-(((i - n / 2) ** 2 + (j - n / 2) ** 2) / (n / 2.5) ** 2))
            img[iy - half:iy + half, ix - half:ix + half] += spot / spot.max() * peak * (0.3 + 0.7 * env)
    img = rng.poisson(np.clip(img, 0, None) + 20).astype(float) + rng.normal(0, 2, img.shape)
    return np.clip(np.round(img), 0, 4095)


def main():
    rows = []
    fig, ax = plt.subplots(1, 2, figsize=(14, 5.5))
    # --- validation
    val = []
    for qt, wt in [(39.0, 0.0), (39.0, 0.3), (36.0, 0.15), (42.0, -0.2)]:
        img = synth_frame(qt, wt)
        boxes, r = spot_boxes(img)
        f, mt, _ = mtf_along_axes(boxes, r["rotation_deg"])
        est = []
        for k in ("x", "y"):
            popt, perr, m, rs = fit_mtf(f, mt[k])
            est.append(PIX_UM / (LAM_UM * popt[1]))
        val.append({"q_true": qt, "w_true": wt, "q_est_x": est[0], "q_est_y": est[1], "n_boxes": len(boxes)})
        print("synthetic", val[-1])
    # --- bench frames
    for scan in SCANS:
        d = json.load(open(ROOT / "data/20261204/dummy_calib" / scan / "scan.json"))
        for p in d["points"]:
            img = fits.getdata(ROOT / "data/20261204/dummy_calib" / scan / p["file"]).astype(float).mean(0)
            boxes, r = spot_boxes(img)
            f, mt, _ = mtf_along_axes(boxes, r["rotation_deg"])
            row = {"scan": scan, "fco_mm": round(p["fco"], 3), "n_boxes": len(boxes), "pitch_px": r["pitch_px"],
                   "rotation_deg": r["rotation_deg"]}
            for k in ("x", "y"):
                popt, perr, m, rs = fit_mtf(f, mt[k])
                row[f"fc_{k}"], row[f"fc_err_{k}"] = float(popt[1]), float(perr[1])
                row[f"w_{k}"], row[f"blur_{k}"], row[f"rms_{k}"] = float(popt[2]), float(popt[3]), rs
                row[f"q_{k}"] = PIX_UM / (LAM_UM * popt[1])
                if scan == "154744_fco" and p["k"] in (0, 10):
                    lab = f"4 Dec, HeNe, FCO {p['fco']:.0f} mm, {k} axis"
                    ax[0].plot(f, m, ".", ms=3, label=lab + " (measured)")
                    ax[0].plot(f, mtf_model(f, *popt), "-", lw=1, label=lab + f" (fit, d/p = {row[f'q_{k}']:.2f})")
            rows.append(row)
            print(f"{scan} FCO {row['fco_mm']:5.1f}  n {len(boxes):3d}  q_x {row['q_x']:.3f}  q_y {row['q_y']:.3f}"
                  f"  W {row['w_x']:+.2f} {row['w_y']:+.2f}  blur {row['blur_x']:.2f} {row['blur_y']:.2f}"
                  f"  rms {row['rms_x']:.3f}")
    qx = np.array([r["q_x"] for r in rows]); qy = np.array([r["q_y"] for r in rows])
    fco = np.array([r["fco_mm"] for r in rows])
    ax[0].set_xlim(0, 0.2); ax[0].set_ylim(-0.05, 1.05); ax[0].set_xlabel("spatial frequency (cycles / pixel)")
    ax[0].set_ylabel("MTF (spot transfer function)"); ax[0].legend(fontsize=7)
    ax[0].set_title("REF WFS spot MTF, mean of the spots of one frame\n(the zero crossing gives the lenslet aperture / (lambda d))")
    ax[1].plot(fco, qx, "o", label="x lattice axis (4 Dec frames)")
    ax[1].plot(fco, qy, "s", label="y lattice axis (4 Dec frames)")
    ax[1].set_xlabel("FCO position (mm)"); ax[1].set_ylabel("d / p (lenslet-camera distance / lenslet aperture)")
    ax[1].set_title("d / p from the spot diffraction, 4 Dec 2026 FCO scans, HeNe")
    ax[1].legend()
    fig.suptitle("Dummy LOR REF WFS, stored frames of 4 Dec 2026 (Alvium, Mono12, HeNe 632.8 nm), analysed 9 Dec")
    fig.tight_layout(); fig.savefig(OUT / "otf_cutoff.png", dpi=90)
    summ = {"q_x_mean": float(qx.mean()), "q_x_std": float(qx.std(ddof=1)), "q_y_mean": float(qy.mean()),
            "q_y_std": float(qy.std(ddof=1)), "n_frames": len(rows), "validation": val, "rows": rows,
            "lambda_um": LAM_UM, "pixel_um": PIX_UM}
    json.dump(summ, open(OUT / "otf_cutoff.json", "w"), indent=1)
    print(json.dumps({k: v for k, v in summ.items() if k not in ("rows", "validation")}, indent=1))


if __name__ == "__main__":
    main()
