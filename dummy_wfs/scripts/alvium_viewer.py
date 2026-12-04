# -*- coding: utf-8 -*-
"""Free-run viewer for the Alvium G1-2040m with an alignment crosshair (LAS camera 1 until 26 Nov 2026; since
then the REF WFS camera of the Dummy LOR bench: launcher dummy_wfs/tools/alvium_viewer.bat, Mono8).

usage: python dummy_wfs/scripts/alvium_viewer.py [--ip 192.168.35.114] [--target 2224.2 2405.7]
                                       [--exposure-us 2475] [--fps 4] [--auto-exposure] [--pixel-format Mono12]
       (python scripts/alvium_viewer.py still works: forwarder)

Full frame 4512 x 4512 (Mono12 by default, as before 4 Dec 2026) streamed at a limited frame rate, shown at 1/4 (4 x 4 max pooling, so the spot
is not lost) with a crosshair and a tolerance circle at the target, plus a 3x zoom of 160 x 160 px around it.
Default target: spot with the KL flat held, data/20261021/20261021_142950_alvium_spot_flat (sensor px, origin at
the sensor corner, 2.74 um pixels). Close the window to stop; the camera is left in full frame, not acquiring.
"""

from __future__ import annotations

import argparse
import tkinter as tk

import sys
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageTk

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from lor_mait.common.analysis import spot_stats  # noqa: E402
from lor_mait.common.vimba_camera import VimbaCamera  # noqa: E402

PIX_UM = 2.74
FULL_SCALE_OF = {"Mono8": 255, "Mono10": 1023, "Mono12": 4095, "Mono14": 16383}
SCALE = 4                    # display decimation
ZOOM_HALF, ZOOM = 80, 3      # zoom window: +-80 px around the target, shown 3x


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--ip", default="192.168.35.114")
    ap.add_argument("--target", nargs=2, type=float, default=(2224.2, 2405.7), metavar=("X_PX", "Y_PX"))
    ap.add_argument("--exposure-us", type=float, default=2475.0)
    ap.add_argument("--fps", type=float, default=4.0, help="acquisition frame rate (full frame Mono12: <= 2.8 fps"
                                                            " fit in 1 Gbit/s; higher values are capped by the link)")
    ap.add_argument("--tol-um", type=float, default=100.0, help="radius of the tolerance circle")
    ap.add_argument("--auto-exposure", action="store_true", help="adjust the exposure once for a 0.4-0.8 peak")
    ap.add_argument("--pixel-format", default="Mono12", choices=sorted(FULL_SCALE_OF))
    ap.add_argument("--link-limit-mbps", type=float, default=None,
                    help="throughput limit (default: left as found; jumbo packets are always negotiated)")
    a = ap.parse_args()
    tx, ty = a.target
    FULL_SCALE = FULL_SCALE_OF[a.pixel_format]

    vc = VimbaCamera({"camera_id": a.ip, "full_frame": True, "pixel_format": a.pixel_format,
                      "exposure_us": a.exposure_us, "fps": a.fps, "link_limit_MBps": a.link_limit_mbps})
    vc.open()
    try:
        cam = vc.cam
        if a.auto_exposure:
            for _ in range(10):
                s = spot_stats(np.squeeze(cam.get_frame(timeout_ms=5000).as_numpy_ndarray()).astype(float),
                               PIX_UM, 1.0, FULL_SCALE)
                if s.saturated == 0 and 0.4 <= s.peak_fraction <= 0.8:
                    break
                e = cam.ExposureTime.get()
                new = e * 0.3 if s.saturated else e * 0.6 / max(s.peak_fraction, 1e-3)
                cam.ExposureTime.set(float(np.clip(new, *cam.ExposureTime.get_range())))
        print(f"{cam.get_id()} {cam.get_model()} at {a.ip}: exposure {cam.ExposureTime.get():.0f} us, "
              f"{cam.AcquisitionFrameRate.get():.2f} fps; target ({tx:.1f}, {ty:.1f}) px")

        root = tk.Tk()
        root.title(f"Alvium {a.ip} - target ({tx:.1f}, {ty:.1f}) px")
        row = tk.Frame(root); row.pack()
        lab_full, lab_zoom = tk.Label(row), tk.Label(row)
        lab_full.pack(side="left"); lab_zoom.pack(side="left", anchor="n", padx=6)
        status = tk.Label(root, font=("Consolas", 10), justify="left", anchor="w")
        status.pack(fill="x", padx=6, pady=4)
        keep = {}
        tol_px = a.tol_um / PIX_UM
        red = (231, 76, 60)

        def tick():
            img, n, bad = vc.frame()
            if img is not None:
                s = spot_stats(img, PIX_UM, 1.0, FULL_SCALE)
                h, w = img.shape
                small = img[:h // SCALE * SCALE, :w // SCALE * SCALE].reshape(h // SCALE, SCALE, w // SCALE, SCALE).max(axis=(1, 3))
                lo, hi = np.percentile(small, [1, 99.95])
                disp = np.clip((small - lo) / max(hi - lo, 1e-6) * 255, 0, 255).astype(np.uint8)
                im = Image.fromarray(disp).convert("RGB")
                d = ImageDraw.Draw(im)
                cx, cy = tx / SCALE, ty / SCALE
                d.line((0, cy, im.width, cy), fill=red); d.line((cx, 0, cx, im.height), fill=red)
                r = tol_px / SCALE
                d.ellipse((cx - r, cy - r, cx + r, cy + r), outline=red, width=2)
                keep["full"] = ImageTk.PhotoImage(im); lab_full.config(image=keep["full"])
                x0, y0 = int(round(tx)) - ZOOM_HALF, int(round(ty)) - ZOOM_HALF
                crop = img[max(y0, 0):y0 + 2 * ZOOM_HALF, max(x0, 0):x0 + 2 * ZOOM_HALF]
                clo, chi = crop.min(), max(crop.max(), crop.min() + 1)
                z = Image.fromarray(((crop - clo) / (chi - clo) * 255).astype(np.uint8)).convert("RGB")
                z = z.resize((z.width * ZOOM, z.height * ZOOM), Image.NEAREST)
                dz = ImageDraw.Draw(z)
                zx, zy = (tx - max(x0, 0)) * ZOOM, (ty - max(y0, 0)) * ZOOM
                dz.line((0, zy, z.width, zy), fill=red); dz.line((zx, 0, zx, z.height), fill=red)
                if s.found:
                    sx, sy = (s.x_um / PIX_UM - max(x0, 0)) * ZOOM, (s.y_um / PIX_UM - max(y0, 0)) * ZOOM
                    dz.ellipse((sx - 6, sy - 6, sx + 6, sy + 6), outline=(42, 120, 214), width=2)
                keep["zoom"] = ImageTk.PhotoImage(z); lab_zoom.config(image=keep["zoom"])
                if s.found:
                    dx, dy = s.x_um / PIX_UM - tx, s.y_um / PIX_UM - ty
                    txt = (f"spot ({s.x_um / PIX_UM:7.1f}, {s.y_um / PIX_UM:7.1f}) px   "
                           f"offset ({dx:+7.1f}, {dy:+7.1f}) px = ({dx * PIX_UM:+7.1f}, {dy * PIX_UM:+7.1f}) um   "
                           f"FWHM {s.fwhm_um:5.1f} um   peak {s.peak_fraction:4.2f}   sat {s.saturated}")
                else:
                    txt = f"no spot found (peak {s.peak_fraction:.2f})"
                status.config(text=f"{txt}\nframes {n}  incomplete {bad}  exposure {cam.ExposureTime.get():.0f} us   "
                                   f"zoom: +-{ZOOM_HALF} px around the target, blue = spot centroid")
            root.after(150, tick)

        vc.start_streaming(buffer_count=6)
        try:
            root.after(300, tick)
            root.mainloop()
        finally:
            vc.stop_streaming()
            cam.AcquisitionFrameRateEnable.set(False)
    finally:
        vc.close()


if __name__ == "__main__":
    main()
