"""Live viewer of the UVC webcam for the manual focus of the user (26 Nov 2026, log 20261126 §8). Matplotlib window
(TkAgg; the OpenCV of the plico env has no GUI): left the full red frame 1920x1080, right a 200 px crop around the
brightest spot; title with the beam diameter D (pixels above half maximum, equivalent diameter), the geometric distance
from focus dz = 7.1 x D x 2.9 um (own estimate, as in usbcam_focus_scan.py), the best D so far, peak and saturation.
Keys (window focused): + / - exposure x2 / /2, r reset the best value, q quit.
usage: python uvc_live.py [EXPLOG2=-10]  (plico env)"""
import sys

import cv2
import matplotlib
matplotlib.use("TkAgg")
import matplotlib.pyplot as plt  # noqa: E402
import numpy as np  # noqa: E402
from matplotlib.animation import FuncAnimation  # noqa: E402

st = {"E": float(sys.argv[1]) if len(sys.argv) > 1 else -10.0, "best": None}
cap = cv2.VideoCapture(0, cv2.CAP_DSHOW)
cap.set(cv2.CAP_PROP_FRAME_WIDTH, 1920); cap.set(cv2.CAP_PROP_FRAME_HEIGHT, 1080)
cap.set(cv2.CAP_PROP_AUTO_EXPOSURE, 0.25); cap.set(cv2.CAP_PROP_EXPOSURE, st["E"]); cap.set(cv2.CAP_PROP_GAIN, 0)
fig, ax = plt.subplots(1, 2, figsize=(13, 6), gridspec_kw={"width_ratios": [1.6, 1]})
fig.canvas.manager.set_window_title("USB webcam live, 26 Nov 2026, HeNe, DM Fizeau flat")
im0 = ax[0].imshow(np.zeros((1080, 1920)), cmap="inferno", vmin=0, vmax=255)
im1 = ax[1].imshow(np.zeros((200, 200)), cmap="inferno", vmin=0, vmax=1)
ax[1].axhline(100, color="w", lw=0.5); ax[1].axvline(100, color="w", lw=0.5)
txt = fig.suptitle("", fontsize=12, family="monospace")


def update(_):
    ok, f = cap.read()
    if not ok:
        return im0, im1, txt
    r = f[:, :, 2].astype(np.float32); bg = float(np.median(r))
    sm = cv2.blur(r, (9, 9)); y, x = np.unravel_index(np.argmax(sm), sm.shape)
    y0, x0 = max(y - 100, 0), max(x - 100, 0); b = r[y0:y0 + 200, x0:x0 + 200] - bg
    top = float(np.percentile(b, 99.5)); D = 2 * np.sqrt((b > 0.5 * top).sum() / np.pi) if top > 5 else 0.0
    if D > 0 and (st["best"] is None or D < st["best"]):
        st["best"] = D
    im0.set_data(r); im1.set_data(np.clip(b / max(top, 1), 0, 1.2))
    txt.set_text(f"D {D:5.1f} px (~{7.1 * D * 2.9e-3:.2f} mm from focus)   best D {st['best'] or 0:5.1f} px\n"
                 f"peak {r.max():.0f}/255, saturated px {int((r >= 254).sum())}, exposure 2^{st['E']:g} s, spot at ({x}, {y})"
                 f"   [+/- exposure, r reset best, q quit]")
    return im0, im1, txt


def key(ev):
    if ev.key in ("+", "="):
        st["E"] += 1; cap.set(cv2.CAP_PROP_EXPOSURE, st["E"])
    elif ev.key == "-":
        st["E"] -= 1; cap.set(cv2.CAP_PROP_EXPOSURE, st["E"])
    elif ev.key == "r":
        st["best"] = None
    elif ev.key == "q":
        plt.close(fig)


fig.canvas.mpl_connect("key_press_event", key)
ani = FuncAnimation(fig, update, interval=100, blit=False, cache_frame_data=False)
plt.show(); cap.release()
