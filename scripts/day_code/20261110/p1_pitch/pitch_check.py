"""Independent check of the SHS lenslet pitch in camera pixels (review R-20261109-01, P1; log 20261110 §4).

Three ways, none shared with shs_rim.py (which fits an affine lattice to detected spots):
  1. nominal: lenslet pitch 75 um / pixel 3.45 um (golden.yaml dMLPitchXOriginal, dCCDPixelXOriginal);
  2. Fourier: the power spectrum of a raw frame (dark subtracted) has its first lattice peaks at f = 1 / pitch; the
     peak position is refined by a parabola on the log power, along x and along y, and the 5th harmonic is used too
     (5 x the leverage);
  3. what the old scripts used: image width / 137 = 3008 / 137.
Frames: today's lamp frames data/20261110/20261110_190914_shs_p2rim (3 frames + dark) and the 6 Nov lamp frames
data/20261106/pupil/raw_130109 (the ones the 6 Nov F/# came from). Output pitch_check.out / .png.
"""
from pathlib import Path
import sys

import numpy as np

OUT = Path(__file__).resolve().parent; ROOT = OUT.parents[2]; sys.path.insert(0, str(ROOT))
from relay_align.lab.shs_robust import read_frame  # noqa: E402

lines = []


def p(*a):
    s = " ".join(str(x) for x in a); print(s); lines.append(s)


def peak_freq(spec_1d, f_guess, df):
    """Sub-bin frequency of the maximum near f_guess (parabola on log power)."""
    n = spec_1d.size; i0 = int(round(f_guess / df)); w = max(3, int(0.03 * i0))
    i = i0 - w + int(np.argmax(spec_1d[i0 - w:i0 + w + 1]))
    y = np.log(spec_1d[i - 1:i + 2]); d = 0.5 * (y[0] - y[2]) / (y[0] - 2 * y[1] + y[2])
    return (i + d) * df


def pitch_fft(img):
    img = img - np.median(img)
    win = np.outer(np.hanning(img.shape[0]), np.hanning(img.shape[1]))
    P = np.abs(np.fft.rfft2(img * win)) ** 2
    out = {}
    for ax, prof, n in (("x", P[:5, :].sum(0), img.shape[1]), ("y", np.r_[P[:, :5].sum(1)][: img.shape[0] // 2], img.shape[0])):
        df = 1.0 / n
        res = []
        for h in (1, 5):
            f = peak_freq(prof, h / 21.74, df); res.append(h / f)
        out[ax] = res
    return out


sets = {"10 Nov lamp": sorted((ROOT / "data/20261110/20261110_190914_shs_p2rim").glob("frame_*.big")),
        "6 Nov lamp": sorted((ROOT / "data/20261106/pupil/raw_130109").glob("light_*.big"))[:3]}
p(f"nominal 75 / 3.45 = {75 / 3.45:.4f} px; old scripts 3008 / 137 = {3008 / 137:.4f} px "
  f"(ratio old / nominal {3008 / 137 / (75 / 3.45):.5f})")
allp = []
for name, files in sets.items():
    for f in files:
        img = np.asarray(read_frame(str(f)), float)
        r = pitch_fft(img)
        p(f"{name} {f.name} ({img.shape[1]} x {img.shape[0]} px): pitch x {r['x'][0]:.4f} (1st) {r['x'][1]:.4f} (5th), "
          f"y {r['y'][0]:.4f} (1st) {r['y'][1]:.4f} (5th) px")
        allp.append((name, r["x"][1], r["y"][1]))
for name in sets:
    v = np.array([q[1:] for q in allp if q[0] == name]).ravel()
    p(f"{name}: 5th-harmonic pitch mean {v.mean():.4f} px, sd {v.std(ddof=1):.4f} (N {v.size}); "
      f"old / this = {3008 / 137 / v.mean():.5f}")
p("The 10 Nov frames were taken with the DM at zero (SHSWorks Z4 about +660 nm): a curved wavefront scales the spot "
  "spacing, so only the 6 Nov frames (DM on the Fizeau flat, the frames of the 6 Nov F-number) measure the lenslet pitch.")
(OUT / "pitch_check.out").write_text("\n".join(lines) + "\n")
