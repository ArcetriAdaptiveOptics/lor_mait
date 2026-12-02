# -*- coding: utf-8 -*-
"""[25 Nov 2026: unchanged copy of data/20261118/state/alvium_pos.py (log 20261125 §4), final record before the Alvium is removed; new HeNe tube.] Spot position on the Alvium (intermediate focus), 18 Nov 2026 (copy of data/20261117/state/alvium_pos.py, log 20261118 §5; title now dated by the run day): field lens mounted, HeNe.

usage: python alvium_pos.py WHEEL_POS [N]
Filter wheel to WHEEL_POS; Alvium link set up as in cam_viewer (jumbo packets, 100 MB/s limit), complete frames only;
exposure to a peak of 0.45-0.75 FS; shutter dark (5 frames) at that exposure; N complete frames (default 20).
Spot centroid per frame: dark-subtracted counts above 2 % of the peak in a 201 px box around the maximum.
Compared with the 9 Nov position (2172, 2371) px (laser diode, no field lens; log 20261109 §2) and the HeNe crosshair
"before fiber x 2026-11-03" (2168.4, 2358.9) of lab/cam1_crosshairs.yaml. The DM is not touched.
Output: alvium_pos_<HHMMSS>.out / .json / .png, alvium_mean_<HHMMSS>.fits, alvium_dark_<HHMMSS>.fits (EXPUS in header).
"""
import datetime as dt
import json
import sys
import time
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import numpy as np  # noqa: E402
import yaml  # noqa: E402
from astropy.io import fits  # noqa: E402
from scipy import ndimage  # noqa: E402

OUT = Path(__file__).resolve().parent; ROOT = OUT.parents[2]; sys.path.insert(0, str(ROOT))
from relay_align.lab.devices import VimbaCamera  # noqa: E402
from relay_align.lab.fw102c import FW102C  # noqa: E402
from relay_align.lab.ksc101 import KSC101  # noqa: E402
try:
    from vmbpy import FrameStatus  # noqa: E402
except ImportError:
    from vimba import FrameStatus  # noqa: E402

WPOS = int(sys.argv[1]); N = int(sys.argv[2]) if len(sys.argv) > 2 else 20
REF = {"9 Nov (diode, no field lens)": (2172.0, 2371.0), "HeNe crosshair 3 Nov": (2168.4, 2358.9)}
PIX_UM = 2.74
cfg = yaml.safe_load((ROOT / "lab" / "lab_config.yaml").read_text())
ST = dt.datetime.now().strftime("%H%M%S"); L = []


def p(*a):
    s = " ".join(str(x) for x in a); print(s, flush=True); L.append(s)
    with open(OUT / f"alvium_pos_{ST}.out", "a", encoding="utf-8") as fh:
        fh.write(s + "\n")


w = cfg["devices"]["filter_wheel"]; fw = FW102C(w["ftdi_serial"], w["positions"]); fw.open()
p("filter wheel ->", fw.move(WPOS), "OD", w["od"].get(WPOS)); fw.close()
sh = KSC101(cfg["devices"]["shutter"]["serial"]); sh.open()
if not sh.is_open():
    sh.shutter_open(); time.sleep(0.5)
cam_cfg = cfg["devices"]["alvium"] if "alvium" in cfg["devices"] else cfg["devices"]["cam1"]
cam = VimbaCamera(cam_cfg); p("camera", cam.open())
c = cam._cam
if hasattr(c, "GVSPAdjustPacketSize"):
    c.GVSPAdjustPacketSize.run()
    while not c.GVSPAdjustPacketSize.is_done():
        time.sleep(0.05)
if hasattr(c, "DeviceLinkThroughputLimitMode") and "link_limit_MBps" in cam_cfg:
    c.DeviceLinkThroughputLimitMode.set("On"); c.DeviceLinkThroughputLimit.set(int(float(cam_cfg["link_limit_MBps"]) * 1e6))
emin = max(183.0, cam._exposure_feature().get_range()[0] * 1.001)


def grab():
    for _ in range(8):
        fr = c.get_frame(timeout_ms=10000)
        if fr.get_status() == FrameStatus.Complete:
            return np.squeeze(fr.as_numpy_ndarray()).astype(float)
    raise RuntimeError("no complete frame in 8")


def peak(img):
    sm = ndimage.uniform_filter(img, 9); y, x = np.unravel_index(np.argmax(sm), sm.shape)
    return img[max(0, y - 20):y + 21, max(0, x - 20):x + 21].max(), y, x


try:
    e = cam.get_exposure_us()
    for _ in range(25):
        grab(); pk = peak(grab())[0] / 4095
        if pk >= 0.999:
            if e <= emin * 1.001:
                p("SATURATED at the minimum exposure: more OD needed"); break
            e = max(emin, e * 0.3)
        elif 0.45 <= pk <= 0.75:
            break
        else:
            e = float(np.clip(e * 0.6 / max(pk, 1e-3), emin, 2e6))
        cam.set_exposure_us(e); e = cam.get_exposure_us()
    p(f"exposure {e:.0f} us, peak {pk:.3f} FS")
    sh.shutter_close(0.5); grab(); dark = np.mean([grab() for _ in range(5)], axis=0); sh.shutter_open(0.5); grab()
    frames = [grab() - dark for _ in range(N)]
finally:
    cam.close(); sh.close()
cen = []
for f in frames:
    _, iy, ix = peak(f); sl = (slice(iy - 100, iy + 101), slice(ix - 100, ix + 101)); s = f[sl]
    s = np.where(s > 0.02 * s.max(), s, 0); Y, X = np.indices(s.shape)
    cen.append(((s * X).sum() / s.sum() + ix - 100, (s * Y).sum() / s.sum() + iy - 100, f[sl].max() / 4095))
cen = np.array(cen); m = cen[:, :2].mean(0); sd = cen[:, :2].std(0, ddof=1)
p(f"spot centroid ({m[0]:.1f}, {m[1]:.1f}) px, sd ({sd[0]:.2f}, {sd[1]:.2f}) px over {N} frames, peak {cen[:, 2].mean():.3f} FS")
res = {"wheel": WPOS, "exposure_us": e, "centroid_px": m.tolist(), "sd_px": sd.tolist(), "N": N, "frames": cen.tolist(), "ref": {}}
for k, (x, y) in REF.items():
    d = (m[0] - x, m[1] - y); res["ref"][k] = d
    p(f"  minus {k} ({x}, {y}): ({d[0]:+.1f}, {d[1]:+.1f}) px = {np.hypot(*d):.1f} px = {np.hypot(*d) * PIX_UM:.0f} um")
mean = np.mean(frames, axis=0)
hdr = fits.Header({"CAMERA": "Alvium G1-2040m", "EXPUS": e, "WHEEL": WPOS, "NFRAMES": N, "DATE-OBS": dt.datetime.now().isoformat()})
fits.writeto(OUT / f"alvium_mean_{ST}.fits", mean.astype(np.float32), hdr)
hdr["NFRAMES"] = 5; fits.writeto(OUT / f"alvium_dark_{ST}.fits", dark.astype(np.float32), hdr)
json.dump(res, open(OUT / f"alvium_pos_{ST}.json", "w"), indent=1)
fig, ax = plt.subplots(figsize=(6.5, 6))
cx, cy = int(m[0]), int(m[1]); H = 60
ax.imshow(mean[cy - H:cy + H + 1, cx - H:cx + H + 1], cmap="gray", extent=[cx - H - .5, cx + H + .5, cy + H + .5, cy - H - .5])
ax.plot(*m, "+", color="#e67e22", ms=16, mew=2, label=f"today ({m[0]:.1f}, {m[1]:.1f})")
for (k, (x, y)), col in zip(REF.items(), ("#1f6fb5", "#2ca02c")):
    ax.plot(x, y, "x", color=col, ms=12, mew=2, label=f"{k} ({x}, {y})")
ax.set_xlabel("sensor x (px, 2.74 µm)"); ax.set_ylabel("sensor y (px)"); ax.legend(fontsize=8, loc="lower right")
ax.set_title(f"Alvium, HeNe, field lens in, DM Fizeau flat, {dt.date.today():%d %b %Y} {ST[:2]}:{ST[2:4]}\nmean of {N} frames, wheel {WPOS}, {e:.0f} µs", fontsize=9)
fig.tight_layout(); fig.savefig(OUT / f"alvium_pos_{ST}.png", dpi=110)
