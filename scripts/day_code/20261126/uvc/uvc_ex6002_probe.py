# -*- coding: utf-8 -*-
"""UVC webcam (Sony IMX415) connected through the EX6002 network USB server (port 4), 26 Nov 2026, directly with
OpenCV (no pysilico): which resolutions are delivered uncompressed (YUY2), at what frame rate, and which fall back to
MJPEG. For each size: request YUY2, read the FOURCC and size back, time 10 reads, save the red-channel mean level.
usage: python uvc_ex6002_probe.py  -> uvc_ex6002_probe_<HHMMSS>.txt next to this script"""
import time
from pathlib import Path

import cv2
import numpy as np

OUT = Path(__file__).resolve().parent
SIZES = [(640, 480), (1280, 720), (1920, 1080), (2048, 1536), (3840, 2160)]
log = []


def p(s):
    print(s, flush=True); log.append(s)


def fcc(v):
    v = int(v); return "".join(chr((v >> 8 * i) & 0xFF) for i in range(4))


for w, h in SIZES:
    for want in ("YUY2", "MJPG"):
        cap = cv2.VideoCapture(0, cv2.CAP_DSHOW)
        if not cap.isOpened():
            p(f"{w}x{h} {want}: not opened"); continue
        cap.set(cv2.CAP_PROP_FOURCC, cv2.VideoWriter_fourcc(*want))
        cap.set(cv2.CAP_PROP_FRAME_WIDTH, w); cap.set(cv2.CAP_PROP_FRAME_HEIGHT, h)
        got = fcc(cap.get(cv2.CAP_PROP_FOURCC)); gw, gh = int(cap.get(3)), int(cap.get(4))
        ok, f = cap.read()
        t0 = time.time(); n = 0
        for _ in range(10):
            ok, f = cap.read(); n += ok
            if time.time() - t0 > 15:
                break
        dt = time.time() - t0
        lev = f"R mean {f[:, :, 2].mean():.1f}" if ok and f is not None else "no frame"
        p(f"{w}x{h} asked {want}: got {got} {gw}x{gh}, {n} frames in {dt:.1f} s ({n / dt:.2f} fps), {lev}")
        cap.release()
(OUT / f"uvc_ex6002_probe_{time.strftime('%H%M%S')}.txt").write_text("\n".join(log) + "\n", encoding="utf-8")
