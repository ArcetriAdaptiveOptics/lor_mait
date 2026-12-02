"""Beam (pupil) image on the GC1350 placed just in front of the SHS, for an F/# check independent of the lenslets.

Camera: Allied Vision Prosilica GC1350 selected by IP 192.168.34.111 only (never the other bench's cameras), 4.65 um
pixels, Mono12 if available. Exposure set for a 0.4-0.8 peak without saturation, N frames averaged.
Edge: as in shs_fnumber_raw.py (background-robust): 180 radial profiles from the beam centre, edge half-way between
the level just inside the edge and the background far outside; area-equivalent diameter and ellipse axes.
Usage: python gc1350_pupil.py LABEL [N]   (e.g. pos0, pos1mm). Writes gc1350_<label>_<time>.npy/.json/.png.
"""
import datetime as dt
import json
import sys
import time
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
from scipy import ndimage

D = Path(__file__).resolve().parent
IP, PIX_UM = "192.168.34.111", 4.65
LABEL = sys.argv[1] if len(sys.argv) > 1 else "pos0"
N = int(sys.argv[2]) if len(sys.argv) > 2 else 10


def feat(c, *names):
    for n in names:
        if hasattr(c, n):
            return getattr(c, n)
    return None


def grab_frames():
    from vimba import Vimba, FrameStatus
    with Vimba.get_instance() as vmb:
        cam = vmb.get_camera_by_id(IP)
        with cam:
            info = f"{cam.get_model()} {cam.get_id()} at {IP}"
            if hasattr(cam, "GVSPAdjustPacketSize"):
                cam.GVSPAdjustPacketSize.run()
                while not cam.GVSPAdjustPacketSize.is_done():
                    time.sleep(0.05)
            fmts = [str(f) for f in cam.get_pixel_formats()]
            fmt = next((f for f in ("Mono12", "Mono8") if f in fmts), fmts[0])
            cam.set_pixel_format(next(f for f in cam.get_pixel_formats() if str(f) == fmt))
            full = 4095.0 if fmt == "Mono12" else 255.0
            for n in ("ExposureAuto", "GainAuto"):
                f = feat(cam, n)
                if f is not None:
                    f.set("Off")
            ex = feat(cam, "ExposureTimeAbs", "ExposureTime")
            sbps = feat(cam, "StreamBytesPerSecond")
            if sbps is not None:
                sbps.set(int(min(sbps.get_range()[1], 60e6)))      # leave room for the SHS camera on the same link
            lo, hi = ex.get_range()

            def grab():
                for _ in range(5):
                    fr = cam.get_frame(timeout_ms=5000)
                    if fr.get_status() == FrameStatus.Complete:
                        return np.squeeze(fr.as_numpy_ndarray()).astype(float)
                raise RuntimeError("no complete frame in 5 tries")
            for _ in range(15):                                  # exposure for a 0.4-0.8 peak
                img = grab(); pk = np.percentile(img, 99.99) / full
                if 0.4 <= pk <= 0.8 and img.max() < full:
                    break
                e = ex.get(); ex.set(float(np.clip(e * (0.3 if img.max() >= full else 0.6 / max(pk, 1e-3)), lo, hi)))
            frames = [grab() for _ in range(N)]
            return info, fmt, full, ex.get(), frames


def edge50(img):
    sm = ndimage.uniform_filter(img, size=5)
    sm = sm - np.median(sm[: sm.shape[0] // 8, : sm.shape[1] // 8])  # corner background
    p999 = np.percentile(sm, 99.9)
    m = ndimage.binary_fill_holes(sm > 0.2 * p999)
    lab, n = ndimage.label(m); m = lab == (1 + np.argmax(ndimage.sum(m, lab, range(1, n + 1))))
    yy, xx = np.nonzero(m); cy, cx = yy.mean(), xx.mean(); r_out = np.sqrt(m.sum() / np.pi)
    ang = np.linspace(0, 2 * np.pi, 180, endpoint=False); rr = np.arange(0.5 * r_out, 1.3 * r_out, 0.25)
    edge = []
    for a in ang:
        xs, ys = cx + rr * np.cos(a), cy + rr * np.sin(a)
        ok = (xs > 1) & (xs < img.shape[1] - 2) & (ys > 1) & (ys < img.shape[0] - 2)
        prof = np.full(rr.shape, np.nan); prof[ok] = ndimage.map_coordinates(sm, [ys[ok], xs[ok]], order=1)
        inner = (rr > 0.88 * r_out) & (rr < 0.94 * r_out); outer = (rr > 1.15 * r_out) & (rr < 1.3 * r_out)
        if np.isnan(prof[inner]).any() or np.all(np.isnan(prof[outer])):
            edge.append(np.nan); continue                       # edge outside the sensor in this direction
        half = 0.5 * (np.median(prof[inner]) + np.nanmedian(prof[outer]))
        k = np.where((prof[:-1] >= half) & (prof[1:] < half) & (rr[:-1] > 0.9 * r_out))[0]
        if k.size == 0:
            edge.append(np.nan); continue
        i = k[0]; f = (prof[i] - half) / (prof[i] - prof[i + 1]); edge.append(rr[i] + f * (rr[i + 1] - rr[i]))
    edge = np.array(edge); ok = np.isfinite(edge)
    ex_, ey_ = cx + edge[ok] * np.cos(ang[ok]), cy + edge[ok] * np.sin(ang[ok])
    A = np.column_stack([ex_ ** 2, ex_ * ey_, ey_ ** 2, ex_, ey_]); c = np.linalg.lstsq(A, np.ones_like(ex_), rcond=None)[0]
    M = np.array([[c[0], c[1] / 2], [c[1] / 2, c[2]]]); x0 = np.linalg.solve(2 * M, -c[3:5])
    ev, evec = np.linalg.eigh(M / (1 + x0 @ M @ x0)); axes = 2 / np.sqrt(ev)
    d_eq = float(np.sqrt(axes[0] * axes[1]))                    # area-equivalent from the ellipse (edge may leave the sensor)
    return {"centre_px": [float(cx), float(cy)], "edge_points": int(ok.sum()), "axes_px": [float(axes[0]), float(axes[1])],
            "major_axis_deg_from_x": float(np.degrees(np.arctan2(evec[1, 0], evec[0, 0])) % 180),
            "d_eq_px": d_eq, "d_eq_mm": d_eq * PIX_UM / 1000, "axes_mm": [float(a * PIX_UM / 1000) for a in axes]}, (ex_, ey_)


info, fmt, full, exp_us, frames = grab_frames()
img = np.mean(frames, axis=0)
r, (ex_, ey_) = edge50(img)
stamp = dt.datetime.now().strftime("%H%M%S")
res = {"time": dt.datetime.now().astimezone().isoformat(timespec="seconds"), "label": LABEL, "camera": info,
       "pixel_format": fmt, "exposure_us": exp_us, "n": N, "peak_fraction": float(np.percentile(img, 99.99) / full),
       "saturated_px": int((np.max(frames, axis=0) >= full).sum()), **r,
       "F_if_collimated_f50": 50.0 / r["d_eq_mm"]}
np.save(D / f"gc1350_{LABEL}_{stamp}.npy", img.astype(np.float32))
(D / f"gc1350_{LABEL}_{stamp}.json").write_text(json.dumps(res, indent=1))
for k in ("camera", "pixel_format", "exposure_us", "peak_fraction", "saturated_px", "edge_points", "axes_mm", "d_eq_mm",
          "major_axis_deg_from_x", "F_if_collimated_f50"):
    print(k, np.round(res[k], 4) if isinstance(res[k], (float, list)) else res[k])
fig, ax = plt.subplots(figsize=(6.4, 5))
ax.imshow(img, cmap="gray"); ax.plot(ex_, ey_, "-", color="#eb6834", lw=1)
ax.set_title(f"GC1350 {LABEL}: beam {res['d_eq_mm']:.3f} mm (axes {res['axes_mm'][0]:.3f} x {res['axes_mm'][1]:.3f})",
             loc="left", fontsize=9)
ax.set_xticks([]); ax.set_yticks([]); fig.tight_layout(); fig.savefig(D / f"gc1350_{LABEL}_{stamp}.png", dpi=110)
