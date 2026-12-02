# -*- coding: utf-8 -*-
"""UVC webcam (Sony IMX415, 1.45 um pixels, no lens) live viewer for diagnostics (tkinter + OpenCV, no pysilico).
usage: python -m relay_align.lab.uvc_viewer [--device 0] [--mode "640x480 YUY2"]   (launcher: tools/uvc_viewer.bat)

For alignment and diagnostics only, not for measurements: the webcam output is 8 bit, processed inside the camera
(tone curve, shading correction; log 20261126 §7) and, at sizes above 640x480 through the EX6002 network USB server,
JPEG-compressed (log 20261126 §8). The viewer says which format the camera actually delivers.

Left: the frame (red channel or luminance) fitted to the screen (max pooling, the spot stays visible), linear or
logarithmic stretch, with the spot centroid (blue circle) and an optional reference cross (red; "Set ref = spot" or
click on the image). Right: 4x zoom around the spot, format, exposure (the Windows driver allows only powers of 2 of a
second), spot position, size, peak and saturated pixels, offset from the reference, frame rate; "Snapshot" saves the
frame as FITS (with format and settings in the header) and the view as PNG in data/YYYYMMDD/<stamp>_uvc_viewer/.
The camera controls are set at start-up: manual exposure, gain 0, gamma 100, sharpness 0, white balance 4600 K manual.
Needs OpenCV: runs in the 'plico' env (opencv-python-headless); the relay_align_lab env has no OpenCV.
"""
from __future__ import annotations

import argparse
import datetime as dt
import json
import threading
import time
import tkinter as tk
from pathlib import Path
from tkinter import ttk

import numpy as np
from PIL import Image, ImageDraw, ImageTk

ROOT = Path(__file__).resolve().parents[2]
PIXEL_UM = 1.45
MODES = {                                    # label -> (width, height, fourcc)
    "640x480 YUY2": (640, 480, "YUY2"),
    "1280x720 YUY2": (1280, 720, "YUY2"),
    "1920x1080 YUY2": (1920, 1080, "YUY2"),
    "1920x1080 MJPG": (1920, 1080, "MJPG"),
    "3840x2160 MJPG": (3840, 2160, "MJPG"),
}
EXPOSURES = {f"{1000 * 2.0 ** n:g} ms": n for n in range(-13, 0)}   # DirectShow raw value = log2(seconds)
ZOOM_HALF, ZOOM = 40, 4
RED, BLUE, GREEN, ORANGE = (231, 76, 60), (42, 120, 214), (46, 204, 64), (240, 150, 30)
CAP_DSHOW = 700


def fourcc_text(v: float) -> str:
    v = int(v)
    return "".join(chr((v >> 8 * i) & 0xFF) for i in range(4)) if v > 0 else "?"


def spot_stats(img: np.ndarray) -> dict:
    """Centroid and size of the bright spot: background = median, pixels above half of (peak - background); a spot needs a peak > max(20, 8 x robust background rms) above the median."""
    bg = float(np.median(img))
    peak = float(img.max())
    out = {"bg": bg, "peak": peak, "saturated": int((img >= 255).sum()), "found": False}
    noise = 1.4826 * float(np.median(np.abs(img - bg)))   # robust rms of the background
    out["noise"] = noise
    if peak - bg < max(20.0, 8 * noise):                  # a dark textured frame is not a spot
        return out
    m = img > bg + 0.5 * (peak - bg)
    w = np.where(m, img - bg, 0.0)
    ys, xs = np.indices(img.shape)
    s = w.sum()
    out.update(found=True, x=float((w * xs).sum() / s), y=float((w * ys).sum() / s),
               d_px=float(2 * np.sqrt(m.sum() / np.pi)))     # diameter of the disc with the area above half maximum
    return out


class Webcam:
    """OpenCV DirectShow capture in a thread, keeping the latest frame (BGR or YUYV converted by OpenCV to BGR)."""

    def __init__(self, device: int):
        import cv2
        self.cv2, self.device = cv2, device
        self.cap = None
        self.lock = threading.Lock()
        self.latest, self.n, self.fails, self.rate = None, 0, 0, 0.0
        self.running = False
        self.info = {}

    def open(self, mode: str, exposure_raw: int) -> dict:
        cv2 = self.cv2
        self.stop()
        w, h, fcc = MODES[mode]
        cap = cv2.VideoCapture(self.device, CAP_DSHOW)
        if not cap.isOpened():
            raise RuntimeError(f"webcam {self.device} not opened (unplugged? USB Server not connected? other program?)")
        cap.set(cv2.CAP_PROP_FOURCC, cv2.VideoWriter_fourcc(*fcc))
        cap.set(cv2.CAP_PROP_FRAME_WIDTH, w)
        cap.set(cv2.CAP_PROP_FRAME_HEIGHT, h)
        cap.set(cv2.CAP_PROP_AUTO_EXPOSURE, 0.25)        # DirectShow: 0.25 = manual
        cap.set(cv2.CAP_PROP_AUTO_WB, 0)
        cap.set(cv2.CAP_PROP_AUTOFOCUS, 0)
        for prop, val in ((cv2.CAP_PROP_GAIN, 0), (cv2.CAP_PROP_GAMMA, 100), (cv2.CAP_PROP_SHARPNESS, 0),
                          (cv2.CAP_PROP_WB_TEMPERATURE, 4600), (cv2.CAP_PROP_EXPOSURE, exposure_raw)):
            cap.set(prop, val)
        self.cap = cap
        self.info = self.read_back()
        self.running = True
        threading.Thread(target=self._loop, daemon=True).start()
        return self.info

    def read_back(self) -> dict:
        cv2, c = self.cv2, self.cap
        return {"fourcc": fourcc_text(c.get(cv2.CAP_PROP_FOURCC)), "width": int(c.get(cv2.CAP_PROP_FRAME_WIDTH)),
                "height": int(c.get(cv2.CAP_PROP_FRAME_HEIGHT)), "exposure_raw": c.get(cv2.CAP_PROP_EXPOSURE),
                "gain": c.get(cv2.CAP_PROP_GAIN), "gamma": c.get(cv2.CAP_PROP_GAMMA),
                "sharpness": c.get(cv2.CAP_PROP_SHARPNESS), "wb_temperature": c.get(cv2.CAP_PROP_WB_TEMPERATURE),
                "brightness": c.get(cv2.CAP_PROP_BRIGHTNESS), "contrast": c.get(cv2.CAP_PROP_CONTRAST)}

    def set_exposure(self, raw: int) -> float:
        with self.lock:
            self.cap.set(self.cv2.CAP_PROP_EXPOSURE, raw)
            back = self.cap.get(self.cv2.CAP_PROP_EXPOSURE)
            self.skip = 2                                 # frames already integrated with the old exposure
        self.info["exposure_raw"] = back
        return back

    def _loop(self) -> None:
        self.skip, last = 2, None
        while self.running:
            with self.lock:
                cap = self.cap
            ok, f = cap.read()
            if not ok or f is None:
                self.fails += 1
                time.sleep(0.1)
                continue
            if self.skip > 0:
                self.skip -= 1
                continue
            now = time.time()
            if last is not None:
                self.rate = 0.7 * self.rate + 0.3 / max(now - last, 1e-3) if self.rate else 1 / max(now - last, 1e-3)
            last = now
            with self.lock:
                self.latest, self.n, self.fails = f, self.n + 1, 0

    def frame(self):
        with self.lock:
            return self.latest, self.n

    def stop(self) -> None:
        self.running = False
        time.sleep(0.3)
        if self.cap is not None:
            self.cap.release()
            self.cap = None
        self.latest = None


class ViewerApp:
    def __init__(self, root: tk.Tk, cam: Webcam, mode: str, disp_w: int, log_dir: Path):
        self.root, self.cam, self.log_dir, self.disp_w = root, cam, log_dir, disp_w
        self.ref = None                                   # reference cross, frame pixels
        self.keep, self.stats, self.img = {}, None, None
        root.title("UVC webcam viewer (diagnostics only)")
        left = ttk.Frame(root); left.grid(row=0, column=0, sticky="nw")
        self.canvas = ttk.Label(left); self.canvas.grid(row=0, column=0)
        self.canvas.bind("<Button-1>", self.on_click)
        right = ttk.Frame(root, padding=6); right.grid(row=0, column=1, sticky="nw")
        self.zoom = ttk.Label(right); self.zoom.grid(row=0, column=0, columnspan=3)
        r = 1
        ttk.Label(right, text="format").grid(row=r, column=0, sticky="w")
        self.mode = tk.StringVar(value=mode)
        cb = ttk.Combobox(right, textvariable=self.mode, values=list(MODES), state="readonly", width=16)
        cb.grid(row=r, column=1, sticky="w"); cb.bind("<<ComboboxSelected>>", lambda e: self.reopen())
        r += 1
        self.fmt = tk.Label(right, text="", anchor="w", justify="left"); self.fmt.grid(row=r, column=0, columnspan=3, sticky="w")
        r += 1
        ttk.Label(right, text="exposure").grid(row=r, column=0, sticky="w")
        self.exp = tk.StringVar(value="15.625 ms")
        ce = ttk.Combobox(right, textvariable=self.exp, values=list(EXPOSURES), state="readonly", width=12)
        ce.grid(row=r, column=1, sticky="w"); ce.bind("<<ComboboxSelected>>", lambda e: self.set_exposure())
        ttk.Button(right, text="Auto", command=self.auto_exposure).grid(row=r, column=2, sticky="w")
        r += 1
        ttk.Label(right, text="channel").grid(row=r, column=0, sticky="w")
        self.chan = tk.StringVar(value="R")
        f = ttk.Frame(right); f.grid(row=r, column=1, columnspan=2, sticky="w")
        for c in ("R", "luminance"):
            ttk.Radiobutton(f, text=c, value=c, variable=self.chan).pack(side="left")
        r += 1
        self.logv = tk.BooleanVar(value=False)
        ttk.Checkbutton(right, text="log stretch", variable=self.logv).grid(row=r, column=0, columnspan=2, sticky="w")
        r += 1
        b = ttk.Frame(right); b.grid(row=r, column=0, columnspan=3, sticky="w", pady=4)
        ttk.Button(b, text="Set ref = spot", command=self.ref_at_spot).pack(side="left")
        ttk.Button(b, text="Clear ref", command=lambda: setattr(self, "ref", None)).pack(side="left")
        ttk.Button(b, text="Snapshot", command=self.snapshot).pack(side="left")
        r += 1
        self.status = ttk.Label(right, text="", justify="left", font=("Consolas", 9))
        self.status.grid(row=r, column=0, columnspan=3, sticky="w")
        r += 1
        self.saved = ttk.Label(right, text="", wraplength=380); self.saved.grid(row=r, column=0, columnspan=3, sticky="w")
        self.reopen()
        root.after(200, self.tick)

    # ------------------------------------------------------------ controls
    def reopen(self) -> None:
        try:
            info = self.cam.open(self.mode.get(), EXPOSURES[self.exp.get()])
        except Exception as e:                            # keep the window: the user can plug the camera and retry
            self.fmt.config(text=f"ERROR: {e}", fg="red")
            return
        want = MODES[self.mode.get()][2]
        txt = f"delivered: {info['fourcc']} {info['width']}x{info['height']}"
        if info["fourcc"] != "YUY2":
            self.fmt.config(text=txt + "\nCOMPRESSED (JPEG): diagnostics only", fg="#c0392b")
        elif want != info["fourcc"]:
            self.fmt.config(text=txt, fg="#d35400")
        else:
            self.fmt.config(text=txt + "  (uncompressed)", fg="#1e7d32")

    def set_exposure(self) -> None:
        back = self.cam.set_exposure(EXPOSURES[self.exp.get()])
        if int(round(back)) != EXPOSURES[self.exp.get()]:
            self.saved.config(text=f"exposure read back raw {back} (asked {EXPOSURES[self.exp.get()]})")

    def auto_exposure(self) -> None:
        """Longest power-of-2 exposure with the peak below 240 counts: step and wait for fresh frames."""
        names = list(EXPOSURES)
        i = names.index(self.exp.get())
        s = self.stats
        if s is None:
            return
        if s["peak"] >= 240 and i > 0:
            i -= 1
        elif s["peak"] < 110 and i < len(names) - 1:
            i += 1
        else:
            return
        self.exp.set(names[i]); self.set_exposure()
        self.root.after(1500, self.auto_exposure)

    def ref_at_spot(self) -> None:
        if self.stats and self.stats["found"]:
            self.ref = (self.stats["x"], self.stats["y"])

    def on_click(self, evt) -> None:
        if self.img is not None:
            k = self.img.shape[1] / self.keep["full_img"].width      # frame pixels per screen pixel
            self.ref = (evt.x * k - 0.5, evt.y * k - 0.5)

    def snapshot(self) -> None:
        from astropy.io import fits
        img, n = self.cam.frame()
        if img is None:
            return
        t = dt.datetime.now()
        out = self.log_dir / t.strftime("%Y%m%d") / f"{t.strftime('%Y%m%d_%H%M%S')}_uvc_viewer"
        out.mkdir(parents=True, exist_ok=True)
        info = self.cam.read_back()
        h = fits.Header()
        h["CAMERA"] = ("UVC IMX415 webcam", "no lens, relay_align uvc_viewer")
        h["FOURCC"] = (info["fourcc"], "MJPG = JPEG-compressed")
        h["EXPRAW"] = (info["exposure_raw"], "DirectShow, log2 of seconds")
        h["EXPMS"] = (1000 * 2.0 ** info["exposure_raw"], "exposure, ms")
        for k in ("gain", "gamma", "sharpness", "wb_temperature", "brightness", "contrast"):
            h[k[:8].upper()] = info[k]
        h["DATE-OBS"] = t.isoformat(timespec="seconds")
        fits.writeto(out / "frame_bgr.fits", np.moveaxis(img, 2, 0), h)     # planes B, G, R
        rec = {"time": t.isoformat(timespec="seconds"), **info, "frame_number": n, "spot": self.stats,
               "reference_px": self.ref}
        (out / "snapshot.json").write_text(json.dumps(rec, indent=1))
        self.keep["full_img"].save(out / "view.png")
        self.keep["zoom_img"].save(out / "zoom.png")
        self.saved.config(text=f"saved {out}")

    # ------------------------------------------------------------ display
    def mono(self, f: np.ndarray) -> np.ndarray:
        if self.chan.get() == "R":
            return f[:, :, 2].astype(np.float32)
        return (0.299 * f[:, :, 2] + 0.587 * f[:, :, 1] + 0.114 * f[:, :, 0]).astype(np.float32)

    def stretch(self, a: np.ndarray) -> np.ndarray:
        if self.logv.get():
            return np.log1p(np.clip(a, 0, 255)) / np.log(256) * 255
        return a

    def tick(self) -> None:
        f, n = self.cam.frame()
        if f is not None:
            img = self.mono(f)
            self.img = img
            s = spot_stats(img)
            self.stats = s
            h, w = img.shape
            k = max(1, -(-w // self.disp_w))
            small = img[:h // k * k, :w // k * k].reshape(h // k, k, w // k, k).max(axis=(1, 3))
            im = Image.fromarray(np.clip(self.stretch(small), 0, 255).astype(np.uint8)).convert("RGB")
            sat = small >= 255
            if sat.any():                                  # saturated pixels in orange
                a = np.array(im); a[sat] = ORANGE; im = Image.fromarray(a)
            u = max(1, self.disp_w // w) if k == 1 else 1  # small frames (640x480) enlarged by an integer factor
            if u > 1:
                im = im.resize((im.width * u, im.height * u), Image.NEAREST)
            sc = u / k                                     # screen pixels per frame pixel
            d = ImageDraw.Draw(im)
            if self.ref:
                rx, ry = (self.ref[0] + 0.5) * sc, (self.ref[1] + 0.5) * sc
                d.line((0, ry, im.width, ry), fill=RED); d.line((rx, 0, rx, im.height), fill=RED)
            if s["found"]:
                sx, sy = (s["x"] + 0.5) * sc, (s["y"] + 0.5) * sc
                d.ellipse((sx - 6, sy - 6, sx + 6, sy + 6), outline=BLUE, width=2)
            self.keep["full_img"] = im
            self.keep["full"] = ImageTk.PhotoImage(im); self.canvas.config(image=self.keep["full"])

            cx, cy = (s["x"], s["y"]) if s["found"] else (w / 2, h / 2)
            x0 = int(np.clip(round(cx) - ZOOM_HALF, 0, w - 2 * ZOOM_HALF))
            y0 = int(np.clip(round(cy) - ZOOM_HALF, 0, h - 2 * ZOOM_HALF))
            crop = img[y0:y0 + 2 * ZOOM_HALF, x0:x0 + 2 * ZOOM_HALF]
            z = Image.fromarray(np.clip(self.stretch(crop), 0, 255).astype(np.uint8)).convert("RGB")
            z = z.resize((z.width * ZOOM, z.height * ZOOM), Image.NEAREST)
            dz = ImageDraw.Draw(z)
            if s["found"]:
                zx, zy = (s["x"] - x0 + 0.5) * ZOOM, (s["y"] - y0 + 0.5) * ZOOM
                rr = s["d_px"] / 2 * ZOOM
                dz.ellipse((zx - rr, zy - rr, zx + rr, zy + rr), outline=BLUE, width=1)
            if self.ref:
                zx, zy = (self.ref[0] - x0 + 0.5) * ZOOM, (self.ref[1] - y0 + 0.5) * ZOOM
                dz.line((0, zy, z.width, zy), fill=RED); dz.line((zx, 0, zx, z.height), fill=RED)
            self.keep["zoom_img"] = z
            self.keep["zoom"] = ImageTk.PhotoImage(z); self.zoom.config(image=self.keep["zoom"])

            if s["found"]:
                txt = (f"spot   x {s['x']:7.1f}  y {s['y']:7.1f} px\n"
                       f"size   {s['d_px']:5.1f} px across (area above half peak)")
                if self.ref:
                    dx, dy = s["x"] - self.ref[0], s["y"] - self.ref[1]
                    txt += f"\noffset from ref  {dx:+7.1f} {dy:+7.1f} px"
            else:
                txt = "no spot (peak less than max(20, 8 x background rms) above the median)"
            exp_ms = 1000 * 2.0 ** EXPOSURES[self.exp.get()]
            txt += (f"\npeak {s['peak']:.0f}  median {s['bg']:.0f}  saturated px {s['saturated']}"
                    f"\nexposure {exp_ms:g} ms   {self.cam.rate:4.1f} frames/s   frame {n}  {w}x{h}")
            if self.cam.fails:
                txt += f"\nREAD FAILURES {self.cam.fails} (unplugged?)"
            self.status.config(text=txt)
        self.root.after(150, self.tick)


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--device", type=int, default=0, help="DirectShow camera index (0 = the only webcam)")
    ap.add_argument("--mode", default="640x480 YUY2", choices=list(MODES),
                    help="start format; through the EX6002 only 640x480 is uncompressed")
    ap.add_argument("--width", type=int, default=0, help="display width in screen pixels (0: fit the screen)")
    a = ap.parse_args()
    root = tk.Tk()
    disp_w = a.width or max(400, root.winfo_screenwidth() - 2 * ZOOM_HALF * ZOOM - 120)
    disp_w = min(disp_w, int((root.winfo_screenheight() - 120) * 16 / 9))
    root.geometry("+0+0")
    cam = Webcam(a.device)
    try:
        ViewerApp(root, cam, a.mode, disp_w, ROOT / "data")
        root.mainloop()
    finally:
        cam.stop()


if __name__ == "__main__":
    main()
