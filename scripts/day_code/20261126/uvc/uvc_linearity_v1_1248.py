# -*- coding: utf-8 -*-
"""UVC webcam (Sony IMX415, lensless) through pysilico, 26 Nov 2026: is the output linear in the exposure time?
Exposures 2**-9 ... 2**-3 s (1.95-125 ms, the Windows driver allows only powers of 2), swept up then down (a drift of
the room light shows up as a difference between the two sweeps), 6 single frames each, for the red channel and for the
luminance. Signal = mean of a lit box minus the mean of the same box in the DARK frame (DARK.fits: sensor covered, same
exposure list) when given, otherwise minus the shortest-exposure frame (proxy, stated in the plot).
Gain 0, gamma 100 (= 1.0), sharpness 0, white balance 4600 K manual, as set by the server (lab/pysilico_uvc.conf).
Prediction written before the data: if the output is linear, log(signal) vs log(exposure) has slope 1.00; a residual
gamma encoding (sRGB-like) would give slope about 0.45. Criterion: slope within 1.00 +- 0.05 and residuals from a
straight line through the origin < 5 % of the signal below 200 counts.
usage: python uvc_linearity.py [DARK_PREFIX]  -> uvc_linearity_<HHMMSS>.fits / .png / .txt next to this script"""
import sys
import time
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import numpy as np  # noqa: E402
from astropy.io import fits  # noqa: E402
import pysilico  # noqa: E402

OUT = Path(__file__).resolve().parent
EXP_MS = [1000 * 2.0 ** n for n in range(-9, -2)]
SWEEP = EXP_MS + EXP_MS[::-1]
NF = 6
LIT = (slice(300, 700), slice(1050, 1350))       # y, x: inside the lit band of uvc_check_124715.png
SHADE = (slice(500, 1000), slice(0, 150))         # region that reads 0 at 15.6 ms
cam = pysilico.camera("localhost", 7140)
stamp = time.strftime("%H%M%S")
rows, cubes, log = [], {}, []


def p(s):
    print(s, flush=True); log.append(s)


for output in ("R", "luminance"):
    cam.setParameter("output", output)
    for i, e in enumerate(SWEEP):
        cam.setExposureTime(e)
        time.sleep(0.3)
        st = cam.getStatus()
        c0 = cam.getFutureFrames(1, 1).counter()              # one more frame skipped on top of the server discard
        fr = np.stack([cam.getFutureFrames(1, 1).toNumpyArray().astype(float) for _ in range(NF)])
        cubes.setdefault((output, st.exposureTimeInMilliSec), []).append(fr)
        lit, shade = fr[:, LIT[0], LIT[1]].mean((1, 2)), fr[:, SHADE[0], SHADE[1]].mean((1, 2))
        rows.append((output, i < len(EXP_MS), e, st.exposureTimeInMilliSec, lit.mean(), lit.std() / np.sqrt(NF),
                     shade.mean(), fr.max(), (fr >= 255).mean()))
        p(f"{output:9s} {'up  ' if i < len(EXP_MS) else 'down'} req {e:8.3f} ms read back {st.exposureTimeInMilliSec:8.3f} ms "
          f"lit {lit.mean():7.2f} +- {lit.std() / np.sqrt(NF):.2f}  shade {shade.mean():5.2f}  max {fr.max():.0f}  "
          f"sat {(fr >= 255).mean() * 100:.3f} %  counter {c0}")
cam.setParameter("output", "R"); cam.setExposureTime(15.625)

hdus = [fits.PrimaryHDU()]
for (output, e), lst in cubes.items():
    h = fits.ImageHDU(np.concatenate(lst).astype(np.uint16)); h.header["OUTPUT"] = output; h.header["EXPMS"] = e
    hdus.append(h)
fits.HDUList(hdus).writeto(OUT / f"uvc_linearity_{stamp}.fits")

dark = None
if len(sys.argv) > 1:
    dark = {}
    for (o, e, v) in np.genfromtxt(OUT / f"{sys.argv[1]}_lit.txt", dtype=None, encoding=None):
        dark[(o, float(e))] = float(v)

fig, axs = plt.subplots(2, 2, figsize=(13, 9))
for k, output in enumerate(("R", "luminance")):
    r = [x for x in rows if x[0] == output]
    e = np.array([x[3] for x in r]); s = np.array([x[4] for x in r]); up = np.array([x[1] for x in r])
    if dark is not None:
        z = np.array([dark[(output, x)] for x in e]); zlab = "dark frame (sensor covered)"
    else:
        z = np.full_like(s, s[e == e.min()].mean()); zlab = f"shortest exposure {e.min():.2f} ms (proxy, no dark frame)"
    sig = s - z
    good = (np.array([x[8] for x in r]) == 0) & (sig > 2) & (s < 200)
    sl, ic = np.polyfit(np.log10(e[good]), np.log10(sig[good]), 1)
    gain = np.sum(sig[good] * e[good]) / np.sum(e[good] ** 2)   # straight line through the origin
    res = (sig - gain * e) / (gain * e)
    p(f"{output}: log-log slope {sl:.3f} on {good.sum()} points; through-origin {gain:.3f} counts/ms; "
      f"max |residual| {np.abs(res[good]).max() * 100:.1f} % (zero: {zlab})")
    a = axs[0, k]
    a.loglog(e[up], sig[up], "o", color="#c0392b", label="sweep up"); a.loglog(e[~up], sig[~up], "s", mfc="none", color="#1f6fb5", label="sweep down")
    xx = np.array([e.min(), e.max()]); a.loglog(xx, 10 ** ic * xx ** sl, "k-", lw=1, label=f"fit: slope {sl:.3f}")
    a.loglog(xx, gain * xx, "g--", lw=1, label="slope 1 (linear) through the origin")
    a.axhline(255 - z.mean(), color="grey", ls=":", label="8-bit full scale")
    a.set_xlabel("exposure time (ms)"); a.set_ylabel("signal in the lit box (counts)"); a.grid(alpha=.3, which="both")
    a.set_title(f"({'ab'[k]}) {output}: signal vs exposure"); a.legend(fontsize=8)
    b = axs[1, k]
    b.semilogx(e[up], 100 * res[up], "o", color="#c0392b", label="sweep up"); b.semilogx(e[~up], 100 * res[~up], "s", mfc="none", color="#1f6fb5", label="sweep down")
    b.axhline(0, color="k", lw=.8); b.axhspan(-5, 5, color="#2ca02c", alpha=.12, label="criterion +-5 %")
    b.set_xlabel("exposure time (ms)"); b.set_ylabel("deviation from linear (%)"); b.grid(alpha=.3, which="both")
    b.set_title(f"({'cd'[k]}) {output}: residual from a straight line through the origin"); b.legend(fontsize=8)
fig.suptitle(f"26 Nov 2026 {stamp[:2]}:{stamp[2:4]}, UVC IMX415 webcam (lensless, room light) via pysilico, 1920x1080 YUYV, "
             f"gain 0, gamma 100, sharpness 0\nlinearity test: mean of a 400x300 px lit box, 6 frames per exposure, zero = {zlab}",
             fontsize=10)
fig.tight_layout(rect=(0, 0, 1, 0.94)); fig.savefig(OUT / f"uvc_linearity_{stamp}.png", dpi=80)
with open(OUT / f"uvc_linearity_{stamp}_lit.txt", "w") as f:
    for x in rows:
        f.write(f"{x[0]} {x[3]} {x[4]}\n")
(OUT / f"uvc_linearity_{stamp}.txt").write_text("\n".join(log) + "\n", encoding="utf-8")
