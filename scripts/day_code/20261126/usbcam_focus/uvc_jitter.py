"""Does the spot on the USB webcam move from frame to frame? (user, 26 Nov 2026 15:10: "the spot seems to move by many
pixels with the camera still"; log 20261126 §11.) N single frames at 1920x1080, exposure 2**E s, red channel; per frame the
centroid of the pixels above half maximum in a 100 px box around the brightest pixel, the peak and the number of
saturated pixels; frame-to-frame time from the read loop. Output: uvc_jitter_<HHMMSS>.out / .png next to this script.
Box: 120 px around (X0, Y0) when given (the brightest pixel of the whole frame is sometimes elsewhere: run 15:10).
usage: python uvc_jitter.py [N=60] [EXPLOG2=-13] [X0 Y0]  (plico env)"""
import sys
import time
from pathlib import Path

import cv2
import matplotlib
import numpy as np

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402

OUT = Path(__file__).resolve().parent; ST = time.strftime("%H%M%S")
N = int(sys.argv[1]) if len(sys.argv) > 1 else 60; E = float(sys.argv[2]) if len(sys.argv) > 2 else -13.0
FIX = (int(sys.argv[3]), int(sys.argv[4])) if len(sys.argv) > 4 else None
cap = cv2.VideoCapture(0, cv2.CAP_DSHOW)
cap.set(cv2.CAP_PROP_FRAME_WIDTH, 1920); cap.set(cv2.CAP_PROP_FRAME_HEIGHT, 1080)
cap.set(cv2.CAP_PROP_AUTO_EXPOSURE, 0.25); cap.set(cv2.CAP_PROP_EXPOSURE, E); cap.set(cv2.CAP_PROP_GAIN, 0)
for _ in range(5):
    cap.read()
rows = []
for i in range(N):
    ok, f = cap.read(); t = time.time()
    if not ok:
        continue
    r = f[:, :, 2].astype(float); bg = np.median(r)
    if FIX:
        x0f, y0f = FIX[0] - 60, FIX[1] - 60; sub = cv2.blur(r[y0f:y0f + 120, x0f:x0f + 120], (5, 5)); yy, xx = np.unravel_index(np.argmax(sub), sub.shape); y, x = yy + y0f, xx + x0f
    else:
        y, x = np.unravel_index(np.argmax(cv2.blur(r, (5, 5))), r.shape)
    b = r[max(y - 50, 0):y + 50, max(x - 50, 0):x + 50] - bg; w = np.where(b > 0.5 * b.max(), b, 0)
    Y, X = np.indices(b.shape); s = w.sum()
    rows.append((t, (w * X).sum() / s + max(x - 50, 0), (w * Y).sum() / s + max(y - 50, 0), b.max() + bg, int((r >= 254).sum())))
cap.release()
a = np.array(rows); t = a[:, 0] - a[0, 0]; cx, cy = a[:, 1], a[:, 2]
dx, dy = np.diff(cx), np.diff(cy)
L = [f"{len(a)} frames in {t[-1]:.1f} s, exposure 2^{E:g} s",
     f"centroid x {cx.mean():.1f} sd {cx.std(ddof=1):.2f} px (range {cx.min():.1f}-{cx.max():.1f}); y {cy.mean():.1f} sd {cy.std(ddof=1):.2f} px (range {cy.min():.1f}-{cy.max():.1f})",
     f"frame-to-frame jumps: rms dx {np.sqrt(np.mean(dx ** 2)):.2f}, dy {np.sqrt(np.mean(dy ** 2)):.2f} px; largest |jump| {np.max(np.hypot(dx, dy)):.1f} px",
     f"peak {a[:, 3].min():.0f}-{a[:, 3].max():.0f}, saturated px {a[:, 4].min():.0f}-{a[:, 4].max():.0f}"]
print("\n".join(L)); (OUT / f"uvc_jitter_{ST}.out").write_text("\n".join(L) + "\n" + "\n".join(
    f"{ti:7.3f} {x:8.2f} {y:8.2f} {pk:4.0f} {ns:4.0f}" for ti, x, y, pk, ns in zip(t, cx, cy, a[:, 3], a[:, 4])) + "\n")
fig, ax = plt.subplots(1, 2, figsize=(12, 4.5))
ax[0].plot(t, cx - cx.mean(), ".-", label="x"); ax[0].plot(t, cy - cy.mean(), ".-", label="y")
ax[0].set_xlabel("s"); ax[0].set_ylabel("centroid - mean (px, ~2.9 um)"); ax[0].legend()
ax[0].set_title(f"26 Nov 2026 {ST[:2]}:{ST[2:4]}, HeNe, DM Fizeau flat, USB webcam at best focus, 2^{E:g} s: spot centroid per frame", fontsize=8)
ax[1].plot(cx, cy, ".-", lw=0.5); ax[1].set_aspect("equal"); ax[1].set_xlabel("x (px)"); ax[1].set_ylabel("y (px)")
ax[1].set_title("centroid path", fontsize=9)
fig.tight_layout(); fig.savefig(OUT / f"uvc_jitter_{ST}.png", dpi=100)
