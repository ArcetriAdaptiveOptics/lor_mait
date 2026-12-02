"""One look at the beam on the UVC webcam (IMX415, lensless) that replaced the Alvium at the intermediate focus
(26 Nov 2026, log 20261126 §8). OpenCV DirectShow, no pysilico (the server is not running). Size as asked (MJPG at
>= 1280x720 through the EX6002, data/20261126/uvc/uvc_ex6002_probe_143824.txt), exposure 2**E s, auto-exposure off,
N frames averaged, red channel.
usage: python grab_uvc.py W H E N TAG -> uvc_<TAG>.fits / .png next to this script"""
import sys
from pathlib import Path

import cv2
import matplotlib
import numpy as np
from astropy.io import fits

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402

OUT = Path(__file__).resolve().parent
W, H, E, N, TAG = int(sys.argv[1]), int(sys.argv[2]), float(sys.argv[3]), int(sys.argv[4]), sys.argv[5]


def grab(cap, n):
    fr = []
    for _ in range(n):
        ok, f = cap.read()
        if ok:
            fr.append(f[:, :, 2].astype(float))
    return fr


if __name__ == "__main__":
    cap = cv2.VideoCapture(0, cv2.CAP_DSHOW); assert cap.isOpened()
    cap.set(cv2.CAP_PROP_FRAME_WIDTH, W); cap.set(cv2.CAP_PROP_FRAME_HEIGHT, H)
    cap.set(cv2.CAP_PROP_AUTO_EXPOSURE, 0.25); cap.set(cv2.CAP_PROP_EXPOSURE, E); cap.set(cv2.CAP_PROP_GAIN, 0)
    grab(cap, 5); fr = grab(cap, N); cap.release(); m = np.mean(fr, 0)
    fits.writeto(OUT / f"uvc_{TAG}.fits", m.astype("f4"), fits.Header({"EXPLOG2": E, "NFRAMES": len(fr), "W": W, "H": H}))
    cy, cx = np.unravel_index(np.argmax(m), m.shape)
    print(f"{len(fr)} frames {m.shape}, max {m.max():.0f} at (x {cx}, y {cy}), median {np.median(m):.1f}, "
          f"pixels > half max {(m > (np.median(m) + m.max()) / 2).sum()}")
    fig, ax = plt.subplots(1, 2, figsize=(12, 5))
    ax[0].imshow(m, cmap="magma")
    ax[0].set_title(f"26 Nov 2026, HeNe, UVC camera at the intermediate focus, red, {W}x{H}, 2^{E:g} s, {len(fr)} frames", fontsize=8)
    h = 60; ax[1].imshow(m[max(cy - h, 0):cy + h, max(cx - h, 0):cx + h], cmap="magma")
    ax[1].set_title("crop 120 px around the maximum", fontsize=8)
    fig.tight_layout(); fig.savefig(OUT / f"uvc_{TAG}.png", dpi=80)
