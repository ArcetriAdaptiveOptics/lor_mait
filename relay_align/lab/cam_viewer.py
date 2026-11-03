# -*- coding: utf-8 -*-
"""Camera 1 (Alvium) live viewer with saved alignment crosshairs (tkinter).

usage: python -m relay_align.lab.cam_viewer [--config lab/lab_config.yaml] [--crosshairs lab/cam1_crosshairs.yaml]

Left: full frame decimated by --scale (default: fit the screen, 6 on 1920 x 1080; max pooling, the spot stays visible)
with the crosshairs; click on it to place the crosshair being edited. Right: 2x zoom around the active crosshair,
exposure / frame rate, the list of saved crosshairs (sensor pixels, origin at the sensor corner), a snapshot button and
the shutter box (SH05R/M on KSC101: open / close, "Dark" = N frames at the current exposure with the shutter closed,
saved to data/YYYYMMDD/<stamp>_cam1_dark/; "subtract dark" acts on the displayed image only, see relay_align.lab.darks).
Launcher: tools/alvium_crosshair.bat.
Crosshairs are kept in a YAML file, so a reference measured once is there the next time.
"""

from __future__ import annotations

import argparse
import datetime as dt
import json
import threading
import tkinter as tk
from pathlib import Path
from tkinter import messagebox, ttk

import numpy as np
import yaml
from PIL import Image, ImageDraw, ImageTk

from relay_align.lab.shutter_panel import ShutterPanel
from relay_align.lab.analysis import spot_stats_robust
from relay_align.lab.guiutil import place_top_left, work_area

__author__ = "relay_align contributors"
__version__ = "0.1.0"
__date__ = "2026-10-22"

ROOT = Path(__file__).resolve().parents[2]
SCALE = 6                       # display decimation of the full frame (--scale)
ZOOM_HALF, ZOOM = 80, 2         # zoom: +-80 px around the active crosshair, shown ZOOM x (--zoom)
RED, GREY, BLUE, GREEN = (231, 76, 60), (150, 150, 150), (42, 120, 214), (46, 204, 64)
COLORS = {"red": RED, "green": GREEN, "blue": BLUE, "grey": GREY}   # optional "color" key of a crosshair (default red)
FULL_SCALE = 4095               # Mono12


def now_iso() -> str:
    return dt.datetime.now().astimezone().isoformat(timespec="seconds")


class Crosshairs:
    """Named crosshairs in sensor pixels, stored in a YAML file."""

    def __init__(self, path: Path):
        self.path = path
        data = yaml.safe_load(path.read_text(encoding="utf-8")) if path.exists() else None
        data = data or {}
        self.items: list[dict] = data.get("crosshairs", [])
        self.active: str | None = data.get("active")

    def names(self) -> list[str]:
        return [c["name"] for c in self.items]

    def get(self, name: str | None) -> dict | None:
        return next((c for c in self.items if c["name"] == name), None)

    def put(self, item: dict) -> None:
        old = self.get(item["name"])
        if old:
            old.update(item)
        else:
            self.items.append(item)

    def delete(self, name: str) -> None:
        self.items = [c for c in self.items if c["name"] != name]
        if self.active == name:
            self.active = None

    def save(self) -> None:
        text = ("# Camera 1 crosshairs, sensor pixels (origin at the sensor corner, full frame, no binning).\n"
                "# Written by relay_align.lab.cam_viewer; editable by hand.\n")
        text += yaml.safe_dump({"active": self.active, "crosshairs": self.items}, sort_keys=False, allow_unicode=True)
        self.path.write_text(text, encoding="utf-8")


class Camera:
    """Allied Vision camera streaming full frames (Mono12) into a 'latest frame' slot."""

    def __init__(self, cfg: dict):
        self.cfg = cfg
        self.latest, self.n, self.bad = None, 0, 0
        self.lock = threading.Lock()
        self._vimba = self.cam = None

    def open(self) -> str:
        from vimba import Vimba
        self._vimba = Vimba.get_instance()
        self._vimba.__enter__()
        cid = self.cfg["camera_id"]
        try:
            self.cam = self._vimba.get_camera_by_id(cid)
        except Exception as e:
            raise RuntimeError(f"camera {cid} not found (cable? power? Vimba Viewer open?)") from e
        self.cam.__enter__()
        c = self.cam
        # the camera may come back with 576-byte packets (after a power cycle / NIC change): renegotiate jumbo packets,
        # otherwise ~200 k packets/s at full rate and the NIC drops them (2026-10-23)
        if hasattr(c, "GVSPAdjustPacketSize"):
            import time
            c.GVSPAdjustPacketSize.run()
            while not c.GVSPAdjustPacketSize.is_done():
                time.sleep(0.05)
        c.OffsetX.set(0); c.OffsetY.set(0)
        c.Width.set(c.WidthMax.get()); c.Height.set(c.HeightMax.get())
        c.set_pixel_format(next(f for f in c.get_pixel_formats() if str(f) == "Mono12"))
        for name, val in (("ExposureAuto", "Off"), ("GainAuto", "Off")):
            if hasattr(c, name):
                getattr(c, name).set(val)
        c.ExposureTime.set(float(self.cfg.get("exposure_us", 2000)))
        # a full Mono12 frame is ~40 MB: cap the camera output below the 1 Gbit/s link (~118 MB/s), otherwise every
        # frame arrives incomplete; the camera then lowers its maximum frame rate by itself
        if hasattr(c, "DeviceLinkThroughputLimitMode"):
            c.DeviceLinkThroughputLimitMode.set("On")
            c.DeviceLinkThroughputLimit.set(int(float(self.cfg.get("link_limit_MBps", 100)) * 1e6))
        self.set_fps(float(self.cfg.get("viewer_fps", 2.0)))
        return f"{c.get_model()} {c.get_id()} at {cid}"

    def set_fps(self, fps: float) -> float:
        self.cam.AcquisitionFrameRateEnable.set(True)
        lo, hi = self.cam.AcquisitionFrameRate.get_range()
        self.cam.AcquisitionFrameRate.set(float(np.clip(fps, lo, hi)))
        return self.cam.AcquisitionFrameRate.get()

    def set_exposure(self, us: float) -> float:
        lo, hi = self.cam.ExposureTime.get_range()
        self.cam.ExposureTime.set(float(np.clip(us, lo, hi)))
        return self.cam.ExposureTime.get()

    def exposure(self) -> float:
        return self.cam.ExposureTime.get()

    def start(self) -> None:
        from vimba import FrameStatus

        def handler(cam, frame):
            if frame.get_status() == FrameStatus.Complete:
                img = np.squeeze(frame.as_numpy_ndarray()).astype(np.float32)
                with self.lock:
                    self.latest, self.n = img, self.n + 1
            else:
                with self.lock:
                    self.bad += 1
            cam.queue_frame(frame)

        self.cam.start_streaming(handler, buffer_count=6)

    def frame(self):
        with self.lock:
            return self.latest, self.n, self.bad

    def close(self) -> None:
        try:
            if self.cam is not None:
                if self.cam.is_streaming():
                    self.cam.stop_streaming()
                self.cam.AcquisitionFrameRateEnable.set(False)
                self.cam.__exit__(None, None, None)
        finally:
            if self._vimba is not None:
                self._vimba.__exit__(None, None, None)


class ViewerApp:
    def __init__(self, root: tk.Tk, cam: Camera, xh: Crosshairs, cfg: dict, log_dir: Path, shutter_cfg: dict | None = None):
        self.root, self.cam, self.xh, self.cfg, self.log_dir = root, cam, xh, cfg, log_dir
        self.pix = float(cfg["pixel_um"])
        self.click_mode = False
        self.last_stats = None
        self.keep = {}
        root.title(f"Camera 1 viewer - {cfg['camera_id']}")

        # one column of image + status, one column of zoom + controls: fits a 1920 x 1080 screen at --scale 6
        left = tk.Frame(root); left.pack(side="left", anchor="n", padx=4, pady=4)
        self.canvas = tk.Label(left, cursor="crosshair"); self.canvas.pack()
        self.canvas.bind("<Button-1>", self.on_click)
        self.status = tk.Label(left, font=("Consolas", 9), justify="left", anchor="w", height=3,
                               wraplength=max(4512 // SCALE, 400))
        self.status.pack(fill="x")

        right = tk.Frame(root); right.pack(side="left", anchor="n", padx=6, pady=4, fill="y")
        self.zoom = tk.Label(right); self.zoom.pack(anchor="w")
        tk.Label(right, text=f"zoom: +-{ZOOM_HALF} px around the active crosshair; red = crosshair, blue = spot centroid",
                 justify="left", fg="#555", wraplength=2 * ZOOM_HALF * ZOOM).pack(anchor="w")
        cambox = ttk.LabelFrame(right, text="Camera"); cambox.pack(fill="x", pady=4)
        self.exp_var = tk.StringVar(value=f"{cam.exposure():.0f}")
        self.fps_var = tk.StringVar(value=f"{cam.cam.AcquisitionFrameRate.get():.1f}")
        ttk.Label(cambox, text="exposure [us]").grid(row=0, column=0, sticky="w")
        ttk.Entry(cambox, textvariable=self.exp_var, width=9).grid(row=0, column=1)
        ttk.Button(cambox, text="Set", command=self.set_exposure).grid(row=0, column=2)
        ttk.Button(cambox, text="Auto", command=self.auto_exposure).grid(row=0, column=3)
        ttk.Label(cambox, text="frame rate [Hz]").grid(row=1, column=0, sticky="w")
        ttk.Entry(cambox, textvariable=self.fps_var, width=9).grid(row=1, column=1)
        ttk.Button(cambox, text="Set", command=self.set_fps).grid(row=1, column=2)

        xbox = ttk.LabelFrame(right, text="Crosshairs (sensor px)"); xbox.pack(fill="both", pady=4)
        self.listbox = tk.Listbox(xbox, height=5, width=40, exportselection=False)
        self.listbox.pack(fill="x")
        self.listbox.bind("<<ListboxSelect>>", self.on_select)
        form = tk.Frame(xbox); form.pack(fill="x", pady=4)
        self.vars = {k: tk.StringVar() for k in ("name", "x_px", "y_px", "tol_um", "note")}
        for i, (k, lab) in enumerate((("name", "name"), ("x_px", "x [px]"), ("y_px", "y [px]"),
                                      ("tol_um", "tolerance [um]"), ("note", "note"))):
            ttk.Label(form, text=lab).grid(row=i, column=0, sticky="w")
            ttk.Entry(form, textvariable=self.vars[k], width=26).grid(row=i, column=1, sticky="w")
        btns = tk.Frame(xbox); btns.pack(fill="x")
        ttk.Button(btns, text="At spot centroid", command=self.at_spot).grid(row=0, column=0, sticky="ew")
        self.click_btn = ttk.Button(btns, text="Place by click", command=self.toggle_click)
        self.click_btn.grid(row=0, column=1, sticky="ew")
        ttk.Button(btns, text="Save / update", command=self.save_item).grid(row=1, column=0, sticky="ew")
        ttk.Button(btns, text="Delete", command=self.delete_item).grid(row=1, column=1, sticky="ew")
        ttk.Button(btns, text="Make active", command=self.make_active).grid(row=2, column=0, columnspan=2, sticky="ew")
        self.shutter = ShutterPanel(right, root, shutter_cfg, log_dir, "cam1", str(cfg["camera_id"]),
                                    lambda: cam.frame()[:2], cam.exposure)
        ttk.Button(right, text="Snapshot (data)", command=self.snapshot).pack(fill="x", pady=6)
        self.saved = tk.Label(right, fg="#555", wraplength=320, justify="left"); self.saved.pack(anchor="w")
        tk.Label(right, text=f"file: {xh.path}", fg="#555", wraplength=320, justify="left").pack(anchor="w")

        self.refresh_list()
        self.load_form(self.xh.get(self.xh.active))
        root.after(300, self.tick)

    # ------------------------------------------------------------ crosshairs
    def refresh_list(self) -> None:
        self.listbox.delete(0, "end")
        for c in self.xh.items:
            mark = "*" if c["name"] == self.xh.active else " "
            self.listbox.insert("end", f"{mark} {c['name']}  ({c['x_px']:.1f}, {c['y_px']:.1f})")

    def load_form(self, c: dict | None) -> None:
        if not c:
            return
        for k in self.vars:
            v = c.get(k, "")
            self.vars[k].set(f"{v:.1f}" if isinstance(v, float) else str(v))

    def form_item(self) -> dict | None:
        try:
            item = {"name": self.vars["name"].get().strip(), "x_px": float(self.vars["x_px"].get()),
                    "y_px": float(self.vars["y_px"].get()), "tol_um": float(self.vars["tol_um"].get() or 100),
                    "note": self.vars["note"].get().strip()}
        except ValueError:
            messagebox.showerror("Crosshair", "x, y and tolerance must be numbers")
            return None
        if not item["name"]:
            messagebox.showerror("Crosshair", "give the crosshair a name")
            return None
        return item

    def on_select(self, _evt=None) -> None:
        sel = self.listbox.curselection()
        if sel:
            self.load_form(self.xh.items[sel[0]])

    def at_spot(self) -> None:
        s = self.last_stats
        if not s or not s.found:
            messagebox.showwarning("Crosshair", "no spot found in the last frame")
            return
        self.vars["x_px"].set(f"{s.x_um / self.pix:.1f}"); self.vars["y_px"].set(f"{s.y_um / self.pix:.1f}")
        if not self.vars["note"].get():
            self.vars["note"].set(f"spot centroid {now_iso()}, exposure {self.cam.exposure():.0f} us")

    def toggle_click(self) -> None:
        self.click_mode = not self.click_mode
        self.click_btn.config(text="Click on the image..." if self.click_mode else "Place by click")

    def on_click(self, evt) -> None:
        if not self.click_mode:
            return
        self.vars["x_px"].set(f"{evt.x * SCALE:.1f}"); self.vars["y_px"].set(f"{evt.y * SCALE:.1f}")
        self.toggle_click()

    def save_item(self) -> None:
        item = self.form_item()
        if item:
            item.setdefault("created", now_iso())
            if not self.xh.get(item["name"]):
                item["created"] = now_iso()
            item["updated"] = now_iso()
            self.xh.put(item)
            if self.xh.active is None:
                self.xh.active = item["name"]
            self.xh.save(); self.refresh_list()

    def delete_item(self) -> None:
        name = self.vars["name"].get().strip()
        if self.xh.get(name) and messagebox.askyesno("Crosshair", f"delete '{name}'?"):
            self.xh.delete(name); self.xh.save(); self.refresh_list()

    def make_active(self) -> None:
        name = self.vars["name"].get().strip()
        if self.xh.get(name):
            self.xh.active = name; self.xh.save(); self.refresh_list()

    # ------------------------------------------------------------ camera
    def set_exposure(self) -> None:
        try:
            self.exp_var.set(f"{self.cam.set_exposure(float(self.exp_var.get())):.0f}")
        except ValueError:
            pass

    def set_fps(self) -> None:
        try:
            self.fps_var.set(f"{self.cam.set_fps(float(self.fps_var.get())):.1f}")
        except ValueError:
            pass

    def auto_exposure(self) -> None:
        s = self.last_stats
        if s is None:
            return
        e = self.cam.exposure()
        new = e * 0.3 if s.saturated else e * 0.6 / max(s.peak_fraction, 1e-3)
        self.exp_var.set(f"{self.cam.set_exposure(new):.0f}")      # one step per click; repeat if needed

    def snapshot(self) -> None:
        img, n, _ = self.cam.frame()
        if img is None:
            return
        t = dt.datetime.now()
        out = self.log_dir / t.strftime("%Y%m%d") / f"{t.strftime('%Y%m%d_%H%M%S')}_cam1_viewer"
        out.mkdir(parents=True, exist_ok=True)
        s = self.last_stats
        act = self.xh.get(self.xh.active)
        rec = {"time": now_iso(), "camera": self.cfg["camera_id"], "pixel_um": self.pix,
               "exposure_us": self.cam.exposure(), "active_crosshair": act,
               "spot": None if not (s and s.found) else
               {"x_px": s.x_um / self.pix, "y_px": s.y_um / self.pix, "fwhm_um": s.fwhm_um,
                "peak_fraction": s.peak_fraction, "saturated": s.saturated}}
        rec["dark"] = self.shutter.record()
        if act and rec["spot"]:
            rec["offset_px"] = [rec["spot"]["x_px"] - act["x_px"], rec["spot"]["y_px"] - act["y_px"]]
        (out / "snapshot.json").write_text(json.dumps(rec, indent=1))
        np.save(out / "frame_mono12.npy", img.astype(np.uint16))
        self.keep["full_img"].save(out / "view.png")
        self.keep["zoom_img"].save(out / "zoom.png")
        self.saved.config(text=f"saved {out}")

    # ------------------------------------------------------------ display
    def tick(self) -> None:
        img, n, bad = self.cam.frame()
        if img is not None:
            s, _ = spot_stats_robust(img, self.pix, 1.0, FULL_SCALE)
            self.last_stats = s
            h, w = img.shape
            raw, img = img, self.shutter.display(img)            # spot stats above stay on the raw frame
            small = img[:h // SCALE * SCALE, :w // SCALE * SCALE].reshape(h // SCALE, SCALE, w // SCALE, SCALE).max(axis=(1, 3))
            lo, hi = np.percentile(small, [1, 99.95])
            im = Image.fromarray(np.clip((small - lo) / max(hi - lo, 1e-6) * 255, 0, 255).astype(np.uint8)).convert("RGB")
            d = ImageDraw.Draw(im)
            for c in self.xh.items:
                cx, cy = c["x_px"] / SCALE, c["y_px"] / SCALE
                col, wid = (COLORS.get(c.get("color", "red"), RED), 1) if c["name"] == self.xh.active else (GREY, 1)
                if c["name"] == self.xh.active:
                    d.line((0, cy, im.width, cy), fill=col); d.line((cx, 0, cx, im.height), fill=col)
                    r = c.get("tol_um", 100) / self.pix / SCALE
                    d.ellipse((cx - r, cy - r, cx + r, cy + r), outline=col, width=2)
                else:
                    d.line((cx - 8, cy, cx + 8, cy), fill=col); d.line((cx, cy - 8, cx, cy + 8), fill=col)
            if s.found:
                sx, sy = s.x_um / self.pix / SCALE, s.y_um / self.pix / SCALE
                d.ellipse((sx - 4, sy - 4, sx + 4, sy + 4), outline=BLUE, width=2)
            self.keep["full_img"] = im
            self.keep["full"] = ImageTk.PhotoImage(im); self.canvas.config(image=self.keep["full"])

            act = self.xh.get(self.xh.active)
            tx, ty = (act["x_px"], act["y_px"]) if act else (w / 2, h / 2)
            x0, y0 = max(int(round(tx)) - ZOOM_HALF, 0), max(int(round(ty)) - ZOOM_HALF, 0)
            crop = img[y0:y0 + 2 * ZOOM_HALF, x0:x0 + 2 * ZOOM_HALF]
            img = raw
            clo, chi = float(crop.min()), float(max(crop.max(), crop.min() + 1))
            z = Image.fromarray(((crop - clo) / (chi - clo) * 255).astype(np.uint8)).convert("RGB")
            z = z.resize((z.width * ZOOM, z.height * ZOOM), Image.NEAREST)
            dz = ImageDraw.Draw(z)
            zx, zy = (tx - x0) * ZOOM, (ty - y0) * ZOOM
            zc = COLORS.get(act.get("color", "red"), RED) if act else RED
            dz.line((0, zy, z.width, zy), fill=zc); dz.line((zx, 0, zx, z.height), fill=zc)
            if s.found:
                sx, sy = (s.x_um / self.pix - x0) * ZOOM, (s.y_um / self.pix - y0) * ZOOM
                dz.ellipse((sx - 6, sy - 6, sx + 6, sy + 6), outline=BLUE, width=2)
            self.keep["zoom_img"] = z
            self.keep["zoom"] = ImageTk.PhotoImage(z); self.zoom.config(image=self.keep["zoom"])

            if s.found and act:
                dx, dy = s.x_um / self.pix - tx, s.y_um / self.pix - ty
                txt = (f"spot ({s.x_um / self.pix:7.1f}, {s.y_um / self.pix:7.1f}) px   offset from '{act['name']}' "
                       f"({dx:+7.1f}, {dy:+7.1f}) px = ({dx * self.pix:+7.1f}, {dy * self.pix:+7.1f}) um")
            elif s.found:
                txt = f"spot ({s.x_um / self.pix:7.1f}, {s.y_um / self.pix:7.1f}) px   (no active crosshair)"
            else:
                txt = f"no spot found (peak {s.peak_fraction:.2f})"
            self.status.config(text=f"{txt}\nFWHM {s.fwhm_um:5.1f} um   peak {s.peak_fraction:4.2f}   saturated px "
                                    f"{s.saturated}   exposure {self.cam.exposure():.0f} us   frames {n}  incomplete {bad}")
        self.root.after(150, self.tick)


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--config", default=str(ROOT / "lab" / "lab_config.yaml"))
    ap.add_argument("--crosshairs", default=str(ROOT / "lab" / "cam1_crosshairs.yaml"))
    ap.add_argument("--scale", type=int, default=0,
                    help="display decimation of the full frame (6: 752 px for 4512 px); 0 = fit the screen")
    ap.add_argument("--zoom", type=int, default=2, help="magnification of the +-80 px zoom window")
    a = ap.parse_args()
    global SCALE, ZOOM
    cfg = yaml.safe_load(Path(a.config).read_text(encoding="utf-8"))
    ccfg = cfg["devices"]["cam1"]
    log_dir = ROOT / cfg.get("session", {}).get("log_dir", "data")
    cam = Camera(ccfg)
    print(cam.open(), flush=True)
    root = tk.Tk()
    _, _, sw, sh = work_area(root)
    # image height <= work area - title bar and status; width <= work area - right column (~360 px)
    SCALE = a.scale or max(2, -(-4512 // min(sh - 130, sw - 2 * ZOOM_HALF * a.zoom - 60)))
    ZOOM = a.zoom
    place_top_left(root)
    try:
        ViewerApp(root, cam, Crosshairs(Path(a.crosshairs)), ccfg, log_dir, cfg["devices"].get("shutter"))
        cam.start()
        root.mainloop()
    finally:
        cam.close()


if __name__ == "__main__":
    main()
