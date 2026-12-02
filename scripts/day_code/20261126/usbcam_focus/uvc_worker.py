"""Camera worker for usbcam_focus_scan.py (26 Nov 2026, log 20261126 §8): runs in the plico env (OpenCV), keeps the UVC
webcam open (1920x1080, exposure 2**E s, auto-exposure off, gain 0) and answers lines on stdin:
  "grab N PATH" -> mean of N red-channel frames saved as PATH (.npy), replies "ok <max>"; "quit" -> exit.
usage: python uvc_worker.py E"""
import sys

import cv2
import numpy as np

E = float(sys.argv[1])
cap = cv2.VideoCapture(0, cv2.CAP_DSHOW)
if not cap.isOpened():
    print("error: camera not opened", flush=True); sys.exit(1)
cap.set(cv2.CAP_PROP_FRAME_WIDTH, 1920); cap.set(cv2.CAP_PROP_FRAME_HEIGHT, 1080)
cap.set(cv2.CAP_PROP_AUTO_EXPOSURE, 0.25); cap.set(cv2.CAP_PROP_EXPOSURE, E); cap.set(cv2.CAP_PROP_GAIN, 0)
for _ in range(5):
    cap.read()
print("ready", flush=True)
for line in sys.stdin:
    w = line.split()
    if not w or w[0] == "quit":
        break
    n, path = int(w[1]), w[2]
    for _ in range(2):
        cap.read()                                     # drop frames exposed before the command
    fr = [f[:, :, 2].astype(np.float32) for ok, f in (cap.read() for _ in range(n)) if ok]
    m = np.mean(fr, 0); np.save(path, m); print(f"ok {m.max():.0f} {len(fr)}", flush=True)
cap.release()
