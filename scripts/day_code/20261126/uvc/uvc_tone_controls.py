# -*- coding: utf-8 -*-
"""UVC webcam (Sony IMX415, lensless, white sheet in room light) via pysilico, 26 Nov 2026: which in-camera control makes
the response non-linear? The linearity test of 14:20 (uvc_linearity_<stamp>.png) shows a floor at exactly 2 counts up
to 1.95 ms and an S-shaped response (x6 from 3.9 to 7.8 ms, x1.58 from 15.6 to 31 ms). For each setting of the ISP
controls (brightness, contrast, gamma; one changed at a time from the default 20 / 30 / 100) the red-channel mean of
the central 300x300 px box is read at exposures 2**-12 ... 2**-5 s (3 frames each). Prediction: a linear setting gives
signal(2t) / signal(t) = 2 at every level and no clamp.
usage: python uvc_tone_controls.py  -> uvc_tone_controls_<HHMMSS>.png / .txt next to this script"""
import time
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import numpy as np  # noqa: E402
import pysilico  # noqa: E402

OUT = Path(__file__).resolve().parent
EXP_MS = [1000 * 2.0 ** n for n in range(-12, -4)]
LIT = (slice(390, 690), slice(810, 1110))
DEFAULT = {"brightness": 20, "contrast": 30, "gamma": 100}
SETTINGS = [{}, {"gamma": 72}, {"gamma": 200}, {"contrast": 10}, {"contrast": 60}, {"brightness": 64}, {"brightness": -64}, {}]
cam = pysilico.camera("localhost", 7140)
cam.setParameter("output", "R")
stamp = time.strftime("%H%M%S"); log, res = [], []


def p(s):
    print(s, flush=True); log.append(s)


for k, ch in enumerate(SETTINGS):
    cfg = {**DEFAULT, **ch}
    for name, v in cfg.items():
        cam.setParameter(name, v)
    time.sleep(1.2)
    try:
        par = cam.getStatus().parameters; rb = {n: par.get(n) for n in cfg}
    except Exception as exc:  # status socket timeout seen at 14:22: do not stop the sweep for the read-back
        rb = f'status not read ({type(exc).__name__})'
    sig = []
    for e in EXP_MS:
        cam.setExposureTime(e); time.sleep(0.3); cam.getFutureFrames(1, 1)
        fr = np.stack([cam.getFutureFrames(1, 1).toNumpyArray().astype(float) for _ in range(3)])
        sig.append(fr[:, LIT[0], LIT[1]].mean())
    label = "default (brightness 20, contrast 30, gamma 100)" if not ch else ", ".join(f"{n} {v}" for n, v in ch.items())
    if k == len(SETTINGS) - 1:
        label += ", repeated at the end"
    res.append((label, np.array(sig)))
    p(f"{label:55s} read back {rb}  signal " + " ".join(f"{s:6.2f}" for s in sig))
for name, v in DEFAULT.items():
    cam.setParameter(name, v)
cam.setExposureTime(15.625)

e = np.array(EXP_MS)
fig, ax = plt.subplots(1, 2, figsize=(14, 5.4))
for i, (label, s) in enumerate(res):
    st = "--" if "repeated" in label else "-"
    ax[0].loglog(e, s, "o" + st, ms=4, label=label, color=plt.cm.tab10(i % 10))
    ok = (s[:-1] > 3) & (s[1:] < 250)
    ax[1].semilogx(e[1:][ok], s[1:][ok] / s[:-1][ok], "o" + st, ms=4, color=plt.cm.tab10(i % 10), label=label)
ax[0].loglog(e, 84.5 * e / 15.625, "k:", lw=1, label="slope 1 (linear) through 84.5 at 15.6 ms")
ax[0].set_xlabel("exposure time (ms)"); ax[0].set_ylabel("red-channel mean, central 300x300 px (counts)")
ax[0].set_title("(a) signal vs exposure for each control setting"); ax[0].grid(alpha=.3, which="both"); ax[0].legend(fontsize=7)
ax[1].axhline(2, color="k", lw=.8); ax[1].set_ylim(0, 8)
ax[1].set_xlabel("exposure time (ms)"); ax[1].set_ylabel("signal(t) / signal(t/2)  (2 = linear)")
ax[1].set_title("(b) ratio between consecutive exposures (doubling)"); ax[1].grid(alpha=.3, which="both")
fig.suptitle(f"26 Nov 2026 {stamp[:2]}:{stamp[2:4]}, UVC IMX415 webcam (lensless, white sheet in room light) via pysilico, "
             "1920x1080 YUYV, red channel, gain 0, sharpness 0: effect of the in-camera brightness / contrast / gamma", fontsize=10)
fig.tight_layout(rect=(0, 0, 1, 0.94)); fig.savefig(OUT / f"uvc_tone_controls_{stamp}.png", dpi=80)
(OUT / f"uvc_tone_controls_{stamp}.txt").write_text("\n".join(log) + "\n", encoding="utf-8")
