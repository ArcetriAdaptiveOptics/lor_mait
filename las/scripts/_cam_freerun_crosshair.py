# -*- coding: utf-8 -*-
"""Free-run GC1350 with a crosshair at a snapshot spot position (tkinter)."""
from __future__ import annotations

import argparse
import json
import tkinter as tk
from pathlib import Path

import numpy as np
import yaml
from PIL import Image, ImageDraw, ImageTk

from relay_align.lab.analysis import spot_stats
from relay_align.lab.devices import VimbaCamera

ROOT = Path(__file__).resolve().parents[2]  # repo root (script moved to las/scripts/ on 4 Dec 2026)
def freerun(cfg: dict, snap: dict) -> None:
    c = cfg["devices"]["cam1"]
    pix = c["pixel_um"] / c["magnification"]
    mx, my = float(snap["cam1"]["x_um"]), float(snap["cam1"]["y_um"])
    mx_px, my_px = mx / pix, my / pix
    exp0 = float(snap["cam1"].get("exposure_us", c["exposure_us"]))
    tol_px = float(cfg["observables"]["cam1.spot_x_um"]["tol"]) / pix

    cam = VimbaCamera(c)
    print(cam.open())
    cam.set_exposure_us(exp0)
    print(f"exposure {cam.get_exposure_us():.0f} us; "
          f"snapshot crosshair at ({mx:.1f}, {my:.1f}) um "
          f"= ({mx_px:.1f}, {my_px:.1f}) px")

    root = tk.Tk()
    root.title(f"GC1350 free-run · snapshot {snap.get('time', '')} crosshair")
    label = tk.Label(root)
    label.pack()
    status = tk.Label(root, font=("Segoe UI", 10), justify="left")
    status.pack(fill="x", padx=6, pady=4)
    photo_holder = {"img": None}

    def tick():
        try:
            img = cam.grab()
        except Exception as e:
            status.config(text=f"grab failed: {e}")
            root.after(200, tick)
            return
        s = spot_stats(img, c["pixel_um"], c["magnification"], c["full_scale"])
        lo, hi = np.percentile(img, [1, 99.9])
        disp = np.clip((img - lo) / max(hi - lo, 1e-6) * 255, 0, 255).astype(np.uint8)
        rgb = np.stack([disp, disp, disp], axis=-1)
        im = Image.fromarray(rgb)
        draw = ImageDraw.Draw(im)
        draw.line((0, my_px, im.width, my_px), fill=(231, 76, 60), width=1)
        draw.line((mx_px, 0, mx_px, im.height), fill=(231, 76, 60), width=1)
        r = max(tol_px, 12)
        draw.ellipse((mx_px - r, my_px - r, mx_px + r, my_px + r),
                     outline=(231, 76, 60), width=2)
        draw.line((mx_px - 18, my_px, mx_px + 18, my_px), fill=(231, 76, 60), width=2)
        draw.line((mx_px, my_px - 18, mx_px, my_px + 18), fill=(231, 76, 60), width=2)
        txt = (f"target ({mx:.1f}, {my:.1f}) um  |  "
               f"exp {cam.get_exposure_us():.0f} us")
        if s.found:
            sx, sy = s.x_um / pix, s.y_um / pix
            draw.line((sx - 14, sy - 14, sx + 14, sy + 14), fill=(46, 204, 113), width=2)
            draw.line((sx - 14, sy + 14, sx + 14, sy - 14), fill=(46, 204, 113), width=2)
            dx, dy = s.x_um - mx, s.y_um - my
            txt += (f"  |  live ({s.x_um:.1f}, {s.y_um:.1f}) um"
                    f"  Δ=({dx:+.1f}, {dy:+.1f}) um"
                    f"  peak={s.peak_fraction:.2f}")
        else:
            txt += "  |  live spot not found"
        max_w = 1280
        if im.width > max_w:
            scale = max_w / im.width
            im = im.resize((max_w, int(im.height * scale)), Image.NEAREST)
        photo_holder["img"] = ImageTk.PhotoImage(im)
        label.config(image=photo_holder["img"])
        status.config(text=txt)
        root.after(50, tick)

    def on_close():
        try:
            cam.close()
        finally:
            print("camera closed")
            root.destroy()

    root.protocol("WM_DELETE_WINDOW", on_close)
    root.after(0, tick)
    root.mainloop()


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--config", default=str(ROOT / "las" / "config" / "lab_config.yaml"))
    ap.add_argument("--snapshot",
                    default=str(ROOT / "data" / "20261013" / "20261013_170045_snapshot"))
    a = ap.parse_args()
    cfg = yaml.safe_load(open(a.config, encoding="utf-8"))
    snap = json.loads((Path(a.snapshot) / "snapshot.json").read_text(encoding="utf-8"))
    freerun(cfg, snap)


if __name__ == "__main__":
    main()
