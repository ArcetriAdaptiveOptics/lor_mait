# -*- coding: utf-8 -*-
"""UVC webcam (Sony IMX415, lensless) through pysilico, 26 Nov 2026: connect the pysilico client to the server started
with lab/pysilico_uvc.conf (port 7140), read the status, grab N single frames (red channel, 1920x1080, YUYV),
save them as a FITS cube with exposure and controls in the header, and plot the mean frame.
usage: python uvc_client_check.py [N] [EXPOSURE_MS]  -> uvc_check_<HHMMSS>.fits / .png next to this script"""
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
N = int(sys.argv[1]) if len(sys.argv) > 1 else 5
cam = pysilico.camera("localhost", 7140)
if len(sys.argv) > 2:
    cam.setExposureTime(float(sys.argv[2]))
    time.sleep(1.5)
st = cam.getStatus()
print(f"status: {st.name} {st.frameWidth}x{st.frameHeight} dtype {st.dtype} binning {st.binning} "
      f"exposure {st.exposureTimeInMilliSec} ms rate {st.frameRate:.2f} Hz\nparameters {st.parameters}")
frames, counters = [], []
t0 = time.time()
for _ in range(N):
    f = cam.getFutureFrames(1, 1)
    frames.append(f.toNumpyArray().astype(np.uint16)); counters.append(f.counter())
dt = time.time() - t0
cube = np.stack(frames)
stamp = time.strftime("%H%M%S")
hdr = fits.Header()
hdr["CAMERA"] = ("UVC IMX415 webcam", "lensless, pysilico uvc device"); hdr["OUTPUT"] = st.parameters.get("output")
hdr["EXPMS"] = (st.exposureTimeInMilliSec, "exposure read back, ms"); hdr["EXPRAW"] = st.parameters.get("exposure_raw")
for k in ("gain", "gamma", "sharpness", "wb_temperature", "brightness", "contrast", "fourcc"):
    hdr[k[:8].upper()] = st.parameters.get(k)
hdr["COUNTER0"] = counters[0]; hdr["NFRAMES"] = N; hdr["DATE-OBS"] = time.strftime("%Y-%m-%dT%H:%M:%S")
fits.writeto(OUT / f"uvc_check_{stamp}.fits", cube, hdr)
m = cube.mean(0)
print(f"{N} frames in {dt:.1f} s, counters {counters}; mean {m.mean():.2f}, max {cube.max()}, "
      f"pixels >= 250: {(cube >= 250).sum()}; frame-to-frame rms of the mean {cube.mean((1, 2)).std():.3f}")
fig, ax = plt.subplots(1, 2, figsize=(13, 4.6))
im = ax[0].imshow(m, cmap="magma", vmin=0, vmax=max(m.max(), 1)); plt.colorbar(im, ax=ax[0], label="counts (8 bit)")
ax[0].set_title(f"(a) mean of {N} frames, red channel"); ax[0].set_xlabel("x (px)"); ax[0].set_ylabel("y (px)")
ax[1].hist(cube.ravel(), bins=np.arange(-0.5, 256.5, 1), log=True, color="#c0392b")
ax[1].set_xlabel("counts (8 bit)"); ax[1].set_ylabel("pixels"); ax[1].set_title("(b) histogram of all frames")
fig.suptitle(f"26 Nov 2026 {stamp[:2]}:{stamp[2:4]}, UVC IMX415 webcam (lensless) via pysilico, 1920x1080 YUYV, red channel, "
             f"exposure {st.exposureTimeInMilliSec:g} ms, gain 0, gamma 100, sharpness 0", fontsize=10)
fig.tight_layout(); fig.savefig(OUT / f"uvc_check_{stamp}.png", dpi=80)
print("saved", OUT / f"uvc_check_{stamp}.fits")
