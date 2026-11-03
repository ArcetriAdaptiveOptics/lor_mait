# -*- coding: utf-8 -*-
"""GC1350 pupil-centring viewer (tkinter): the camera sits in the converging beam after the output focus (MTS50 stage),
where the beam is a defocused projection of the pupil. Used to centre the stop (DM mask) on the beam when the flat is
swapped for the DM, in place of the SHS pupil image.

usage: python -m relay_align.lab.gc_pupil_viewer [--x 45] [--stop-mm 23] [--ref lab/gc_pupil_ref.yaml] [--spot]
--spot: focal-spot view instead (camera at focus; zoom around the peak, linear and log), e.g. --x -1 --spot.

Per frame: background from the corners; beam edge = 50 % point between the level just inside the edge and the
background on 120 radial profiles, ellipse fit -> edge centre and axes (the stop outline); illumination centroid =
intensity centroid inside 0.85 x the edge ellipse; hole shadow = minimum of the smoothed image within 0.5 x the edge
radius (shadow of the hole in the 45 deg holed mirror). Offsets illumination - edge and hole - edge, in camera pixels
and in mm on the stop (scale = stop diameter / edge diameter).
The reference (button "Save reference") keeps the edge centre on the sensor and both offsets: the target for the
DM is to bring the edge centre (pointing, together with camera 1) and the illumination offset (stop centring) back to
the reference. The stage is moved to --x at start (stage 0 extra-focal; the output focus is at x ~ 4.5-5 mm) and then
released, so Kinesis or the scan scripts can use it. Camera by IP only (lab_config.yaml devices.gc1350 or --ip).
Stage box: read / home / move to / +- step / presets (focus 5 mm with the spot view, pupil 45 mm with the pupil view);
the stage is opened for each move and released after it. View pupil / spot can be switched while running.
Shutter box (SH05R/M on KSC101): open / close, "Dark" = N frames at the current exposure with the shutter closed (auto
exposure paused meanwhile), saved to data/YYYYMMDD/<stamp>_gc_dark/; "subtract dark" acts on the displayed pupil
image only (analysis stays raw), see relay_align.lab.darks.
Launcher: tools/gc_stage.bat (no move at start, --x -1).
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
import yaml
from PIL import Image, ImageDraw, ImageTk
from scipy import ndimage

from relay_align.lab.shutter_panel import ShutterPanel

__author__ = "relay_align contributors"
__version__ = "0.1.0"
__date__ = "2026-10-27"

ROOT = Path(__file__).resolve().parents[2]
PIX_UM, FULL = 4.65, 4095.0
RED, BLUE, GREEN, YELLOW, GREY = (231, 76, 60), (42, 120, 214), (46, 160, 67), (240, 200, 40), (150, 150, 150)


def now_iso() -> str:
    return dt.datetime.now().astimezone().isoformat(timespec="seconds")


def analyse(img: np.ndarray) -> dict | None:
    corners = np.r_[img[:40, :40].ravel(), img[:40, -40:].ravel(), img[-40:, :40].ravel(), img[-40:, -40:].ravel()]
    w = img - np.median(corners)
    sm = ndimage.uniform_filter(w, 5)
    m = ndimage.binary_fill_holes(sm > 0.2 * np.percentile(sm, 99.9))
    lab, n = ndimage.label(m)
    if n == 0:
        return None
    m = lab == (1 + np.argmax(ndimage.sum(m, lab, range(1, n + 1))))
    yy, xx = np.nonzero(m); cy, cx = yy.mean(), xx.mean(); r_out = max(np.sqrt(m.sum() / np.pi), 3.0)
    pts = []
    rr = np.arange(0.4 * r_out, 1.35 * r_out + 4, 0.25)
    for a in np.linspace(0, 2 * np.pi, 120, endpoint=False):
        xs, ys = cx + rr * np.cos(a), cy + rr * np.sin(a)
        if xs.min() < 1 or ys.min() < 1 or xs.max() > img.shape[1] - 2 or ys.max() > img.shape[0] - 2:
            continue
        prof = ndimage.map_coordinates(sm, [ys, xs], order=1)
        inner = (rr > 0.85 * r_out) & (rr < 0.94 * r_out); outer = rr > 1.2 * r_out + 2
        if inner.sum() < 2 or outer.sum() < 2:
            continue
        half = 0.5 * (np.median(prof[inner]) + np.median(prof[outer]))
        k = np.where((prof[:-1] >= half) & (prof[1:] < half) & (rr[:-1] > 0.88 * r_out))[0]
        if k.size:
            i = k[0]; f = (prof[i] - half) / (prof[i] - prof[i + 1]); r = rr[i] + f * (rr[i + 1] - rr[i])
            pts.append((cx + r * np.cos(a), cy + r * np.sin(a)))
    if len(pts) < 30:
        return None
    p = np.array(pts); ex, ey = p[:, 0], p[:, 1]
    A = np.column_stack([ex ** 2, ex * ey, ey ** 2, ex, ey]); c = np.linalg.lstsq(A, np.ones_like(ex), rcond=None)[0]
    M = np.array([[c[0], c[1] / 2], [c[1] / 2, c[2]]]); x0 = np.linalg.solve(2 * M, -c[3:5])
    Mn = M / (1 + x0 @ M @ x0); ev, V = np.linalg.eigh(Mn)
    if np.any(ev <= 0):
        return None
    axes = 2 / np.sqrt(ev)                                      # full axes [px], along V[:, 0], V[:, 1]
    Y, X = np.indices(img.shape); d = np.stack([X - x0[0], Y - x0[1]], -1)
    q = np.einsum("...i,ij,...j->...", d, Mn, d)                # 1 on the edge ellipse
    inside = q < 0.85 ** 2
    wi = np.clip(w, 0, None) * inside
    ic = np.array([(wi * X).sum(), (wi * Y).sum()]) / wi.sum()
    deq = float(np.sqrt(axes[0] * axes[1]))
    sh = ndimage.gaussian_filter(w, max(deq * 0.02, 1.0))
    core = q < 0.5 ** 2
    k = np.argmin(np.where(core, sh, np.inf)); hy, hx = np.unravel_index(k, sh.shape)
    return {"edge_centre": x0, "axes_px": axes, "axis_dirs": V, "d_px": deq, "edge_pts": p, "illum": ic,
            "hole": np.array([hx, hy], float), "peak": float(np.percentile(img, 99.99) / FULL),
            "sat": int((img >= FULL).sum())}


class GC:
    def __init__(self, ip: str):
        self.ip = ip; self.latest = None; self.res = None; self.n = 0; self.stop = False
        self.lock = threading.Lock(); self.exposure_us = None; self.want_auto = True; self.error = None; self.spot_only = False

    def run(self):
        from vimba import Vimba, FrameStatus
        with Vimba.get_instance() as vmb:
            cam = vmb.get_camera_by_id(self.ip)
            with cam:
                self.model = f"{cam.get_model()} {cam.get_id()} at {self.ip}"
                if hasattr(cam, "GVSPAdjustPacketSize"):
                    cam.GVSPAdjustPacketSize.run()
                    while not cam.GVSPAdjustPacketSize.is_done():
                        time.sleep(0.05)
                cam.set_pixel_format(next(f for f in cam.get_pixel_formats() if str(f) == "Mono12"))
                for nme in ("ExposureAuto", "GainAuto"):
                    if hasattr(cam, nme):
                        getattr(cam, nme).set("Off")
                if hasattr(cam, "StreamBytesPerSecond"):
                    cam.StreamBytesPerSecond.set(int(min(cam.StreamBytesPerSecond.get_range()[1], 60e6)))
                ex = cam.ExposureTimeAbs; lo, hi = ex.get_range()
                hi = min(hi, 500e3)                          # cap 0.5 s: no light -> no endless exposure ramp
                if ex.get() > hi:
                    ex.set(hi)
                bad = 0
                while not self.stop:
                    try:
                        fr = cam.get_frame(timeout_ms=int(ex.get() / 1e3) + 3000)
                    except Exception as err:                 # timeout or lost frame: keep the viewer alive
                        with self.lock:
                            self.error = f"{type(err).__name__}: {err}"
                        continue
                    if fr.get_status() != FrameStatus.Complete:
                        # 29 Oct 2026: after a power cycle every frame came incomplete with the negotiated 9000 B
                        # packets and complete with 8228 B: step the packet size down after 3 incomplete frames
                        bad += 1
                        if bad >= 3 and hasattr(cam, "GVSPPacketSize"):
                            ps = cam.GVSPPacketSize.get()
                            nxt = next((p for p in (8228, 4096, 1500) if p < ps), None)
                            if nxt:
                                cam.GVSPPacketSize.set(nxt); bad = 0
                            with self.lock:
                                self.error = f"incomplete frames: packet size {ps} -> {nxt or ps} B"
                        continue
                    bad = 0
                    self.error = None
                    img = np.squeeze(fr.as_numpy_ndarray()).astype(float); e = ex.get()
                    # peak: brightest pixel for a focal spot (a few px: a high percentile misses it), 99.99th
                    # percentile for the large defocused beam (ignores hot pixels)
                    pk = (img.max() if self.spot_only else np.percentile(img, 99.99)) / FULL
                    if self.want_auto:                       # keep the peak in 0.4-0.8, no saturation
                        if img.max() >= FULL and e > lo * 1.001:
                            ex.set(float(max(lo, e * 0.5))); continue
                        if not (0.4 <= pk <= 0.8) and not (pk < 0.4 and e >= hi * 0.999) and not (img.max() >= FULL):
                            ex.set(float(np.clip(e * 0.6 / max(pk, 1e-3), lo, hi))); continue
                    r = None if self.spot_only else analyse(img)
                    with self.lock:
                        self.latest, self.res, self.n, self.exposure_us = img, r, self.n + 1, e


class App:
    def __init__(self, root, gc: GC, ref_path: Path, stop_mm: float, stage_x: float | None, log_dir: Path, spot: bool = False,
                 flux_target: tuple | None = None, target: tuple | None = None, shutter_cfg: dict | None = None):
        self.spot = spot; self.flux_target = flux_target; self.target = target
        self.root, self.gc, self.ref_path, self.stop_mm, self.stage_x, self.log_dir = root, gc, ref_path, stop_mm, stage_x, log_dir
        self.ref = yaml.safe_load(ref_path.read_text(encoding="utf-8")) if ref_path.exists() else None
        self.keep = {}; self.hist = []
        root.title(f"GC1350 pupil centring - {gc.ip}")
        self.canvas = tk.Label(root); self.canvas.pack(side="left", padx=4, pady=4)
        right = tk.Frame(root); right.pack(side="left", anchor="n", padx=6, pady=4)
        self.txt = tk.Label(right, font=("Consolas", 10), justify="left", anchor="w"); self.txt.pack(anchor="w")
        ttk.Button(right, text="Save reference (current = target)", command=self.save_ref).pack(fill="x", pady=4)
        ttk.Button(right, text="Snapshot (data)", command=self.snapshot).pack(fill="x", pady=4)
        self.auto = tk.BooleanVar(value=True)
        ttk.Checkbutton(right, text="auto exposure", variable=self.auto, command=self.set_auto).pack(anchor="w")
        self.mode = tk.StringVar(value="spot" if spot else "pupil")
        mb = tk.Frame(right); mb.pack(anchor="w")
        ttk.Label(mb, text="view:").pack(side="left")
        for m in ("pupil", "spot"):
            ttk.Radiobutton(mb, text=m, value=m, variable=self.mode, command=self.set_mode).pack(side="left")
        self.stage_panel(right)
        self.shutter = ShutterPanel(right, root, shutter_cfg, log_dir, "gc", gc.ip, self._frame_n, lambda: self.gc.exposure_us,
                                    lambda: self.stage_x, before=self._dark_begin, after=self._dark_end)
        tk.Label(right, justify="left", fg="#555", wraplength=330, text=(
            "red ellipse / + : beam edge (stop outline)\nblue o : illumination centroid\ngreen x : hole shadow\n"
            "yellow + / o : reference edge centre / reference illumination\n"
            "Offsets averaged over the last 5 frames.\n"
            f"Stop scale: {stop_mm:.1f} mm = edge diameter.\nreference file: {ref_path}")).pack(anchor="w", pady=6)
        root.after(300, self.tick)

    def set_auto(self):
        self.gc.want_auto = self.auto.get()

    def set_mode(self):
        self.spot = self.gc.spot_only = self.mode.get() == "spot"

    # ------------------------------------------------------------ MTS50 stage
    def stage_panel(self, parent):
        """Stage box: the stage is opened for each move and released after it, so Kinesis or a scan script can take it
        when the viewer is idle. Stage 0 = extra-focal end; output focus at x ~ 4.5-5 mm, pupil view at 45 mm."""
        box = ttk.LabelFrame(parent, text="MTS50 stage (GC1350 along the beam)"); box.pack(fill="x", pady=6)
        self.st_pos = tk.StringVar(value=f"{self.stage_x:.3f}" if self.stage_x is not None else "?")
        self.st_msg = tk.StringVar(value="idle (stage released)")
        self.st_target, self.st_step = tk.StringVar(value="45"), tk.StringVar(value="1")
        ttk.Label(box, text="position [mm]").grid(row=0, column=0, sticky="w")
        ttk.Label(box, textvariable=self.st_pos, font=("Consolas", 11, "bold")).grid(row=0, column=1, sticky="w")
        ttk.Button(box, text="Read", command=lambda: self.stage_do("pos")).grid(row=0, column=2, sticky="ew")
        ttk.Button(box, text="Home", command=self.stage_home).grid(row=0, column=3, sticky="ew")
        ttk.Label(box, text="move to [mm]").grid(row=1, column=0, sticky="w")
        ttk.Entry(box, textvariable=self.st_target, width=8).grid(row=1, column=1, sticky="w")
        ttk.Button(box, text="Go", command=lambda: self.stage_do("move")).grid(row=1, column=2, sticky="ew")
        ttk.Label(box, text="step [mm]").grid(row=2, column=0, sticky="w")
        ttk.Entry(box, textvariable=self.st_step, width=8).grid(row=2, column=1, sticky="w")
        ttk.Button(box, text="- step", command=lambda: self.stage_do("step", -1)).grid(row=2, column=2, sticky="ew")
        ttk.Button(box, text="+ step", command=lambda: self.stage_do("step", +1)).grid(row=2, column=3, sticky="ew")
        pre = tk.Frame(box); pre.grid(row=3, column=0, columnspan=4, sticky="w", pady=2)
        for lab, x, spot in (("focus 5 mm (spot)", 5.0, True), ("pupil 45 mm", 45.0, False)):
            ttk.Button(pre, text=lab, command=lambda x=x, s=spot: self.stage_preset(x, s)).pack(side="left", padx=2)
        ttk.Button(pre, text="Stop", command=lambda: self.stage_do("stop")).pack(side="left", padx=2)
        ttk.Label(box, textvariable=self.st_msg, foreground="#555", wraplength=330).grid(row=4, column=0, columnspan=4,
                                                                                         sticky="w")
        self.st_busy, self.st_stop = False, False
        if self.stage_x is None:
            self.root.after(500, lambda: self.stage_do("pos"))

    def stage_preset(self, x, spot):
        self.st_target.set(f"{x:g}"); self.mode.set("spot" if spot else "pupil"); self.set_mode()
        self.stage_do("move")

    def stage_home(self):
        from tkinter import messagebox
        if messagebox.askyesno("MTS50", "Home the stage? It runs to the limit switch at 0 mm (extra-focal end)."):
            self.stage_do("home")

    def stage_do(self, cmd, sign=0):
        if cmd == "stop":
            self.st_stop = True
            return
        if self.st_busy:
            self.st_msg.set("busy: wait for the current move")
            return
        try:
            val = float(self.st_target.get()) if cmd == "move" else sign * float(self.st_step.get()) if cmd == "step" else None
        except ValueError:
            self.st_msg.set("target / step must be numbers"); return
        self.st_busy, self.st_stop = True, False
        self.st_msg.set(f"{cmd} {'' if val is None else f'{val:+.3f} mm'} ...")
        threading.Thread(target=self._stage_worker, args=(cmd, val), daemon=True).start()

    def _stage_worker(self, cmd, val):
        from relay_align.lab.mts50 import MTS50, default_serial
        st = MTS50(default_serial())
        try:
            st.open()
            before = st.position_mm()
            if cmd == "home":
                st.m.home(sync=False, force=True)
            elif cmd in ("move", "step"):
                target = val if cmd == "move" else before + val
                st._check(target)
                st.m.move_to(target * 1e-3)
            t0 = time.time()
            time.sleep(0.2)
            while cmd != "pos" and (st.m.is_moving() or (cmd == "home" and st.m.is_homing())):
                if self.st_stop:
                    st.stop(); break
                self.root.after(0, self.st_pos.set, f"{st.position_mm():.3f}")
                if time.time() - t0 > 120:
                    raise TimeoutError("move did not finish in 120 s")
                time.sleep(0.1)
            x = st.position_mm()
            self.stage_x = round(x, 3)
            msg = f"{cmd}: {before:.3f} -> {x:.3f} mm" + (" (stopped)" if self.st_stop else "") + "; stage released"
        except Exception as err:
            msg = f"{cmd} failed: {type(err).__name__}: {err} (Kinesis open? stage homed?)"
        finally:
            st.close()
            self.st_busy = False
        self.root.after(0, self.st_msg.set, msg)
        if self.stage_x is not None:
            self.root.after(0, self.st_pos.set, f"{self.stage_x:.3f}")

    def _frame_n(self):
        with self.gc.lock:
            return self.gc.latest, self.gc.n

    def _dark_begin(self):
        self._auto_before_dark = self.gc.want_auto
        self.gc.want_auto = False                    # no exposure ramp in the dark

    def _dark_end(self):
        self.gc.want_auto = self._auto_before_dark

    def current(self):
        with self.gc.lock:
            return self.gc.latest, self.gc.res, self.gc.n, self.gc.exposure_us

    def summary(self, r):
        s = self.stop_mm / r["d_px"]
        return {"edge_centre_px": r["edge_centre"].tolist(), "edge_axes_px": r["axes_px"].tolist(), "edge_d_px": r["d_px"],
                "illum_minus_edge_px": (r["illum"] - r["edge_centre"]).tolist(),
                "hole_minus_edge_px": (r["hole"] - r["edge_centre"]).tolist(), "mm_per_px_on_stop": s}

    def save_ref(self):
        if len(self.hist) < 3:
            return
        h = np.array([[*x["edge_centre_px"], *x["illum_minus_edge_px"], *x["hole_minus_edge_px"]] for x in self.hist[-5:]])
        mean = h.mean(0); last = self.hist[-1]
        self.ref = {"time": now_iso(), "stage_x_mm": self.stage_x, "stop_mm": self.stop_mm,
                    "edge_centre_px": mean[0:2].round(2).tolist(), "illum_minus_edge_px": mean[2:4].round(2).tolist(),
                    "hole_minus_edge_px": mean[4:6].round(2).tolist(), "edge_d_px": round(last["edge_d_px"], 2),
                    "edge_axes_px": [round(v, 2) for v in last["edge_axes_px"]], "camera": getattr(self.gc, "model", self.gc.ip),
                    "note": "reference written by gc_pupil_viewer (mean of the last 5 frames)"}
        self.ref_path.write_text("# GC1350 pupil-centring reference, camera pixels (written by relay_align.lab.gc_pupil_viewer)\n"
                                 + yaml.safe_dump(self.ref, sort_keys=False), encoding="utf-8")

    def snapshot(self):
        img, r, n, e = self.current()
        if img is None:
            return
        t = dt.datetime.now(); out = self.log_dir / t.strftime("%Y%m%d") / f"{t.strftime('%Y%m%d_%H%M%S')}_gc_pupil"
        out.mkdir(parents=True, exist_ok=True)
        np.save(out / "frame_mono12.npy", img.astype(np.uint16))
        rec = {"time": now_iso(), "exposure_us": e, "stage_x_mm": self.stage_x, "reference": self.ref,
               "current": self.summary(r) if r else None, "last5": self.hist[-5:], "dark": self.shutter.record()}
        (out / "snapshot.json").write_text(json.dumps(rec, indent=1, default=float))
        if "img" in self.keep:
            self.keep["img"].save(out / "view.png")

    def tick_target(self, img, n, e):
        """--target X Y (spot view): full frame (1/2, log stretch) with a red crosshair at the target, the spot
        centroid (blue) and its offset, to re-point the beam onto the target."""
        tx, ty = self.target; sc = 2
        bkg = np.median(img); w = np.clip(img - bkg, 0, None)
        small = w[:w.shape[0] // sc * sc, :w.shape[1] // sc * sc].reshape(w.shape[0] // sc, sc, w.shape[1] // sc, sc).max(axis=(1, 3))
        lg = np.log10(1 + small); im = Image.fromarray((lg / max(lg.max(), 1e-6) * 255).astype(np.uint8)).convert("RGB")
        d = ImageDraw.Draw(im)
        d.line((0, ty / sc, im.width, ty / sc), fill=RED); d.line((tx / sc, 0, tx / sc, im.height), fill=RED)
        d.ellipse((tx / sc - 10, ty / sc - 10, tx / sc + 10, ty / sc + 10), outline=RED, width=1)
        sm = ndimage.uniform_filter(w, 5); py, px = np.unravel_index(np.argmax(sm), sm.shape)
        found = sm[py, px] > 20 * max(np.std(img[:40, :40]), 1.0)
        lines = [f"target ({tx:.1f}, {ty:.1f}) px  (red)", ""]
        if found:
            c = w[max(py - 20, 0):py + 21, max(px - 20, 0):px + 21]; Y, X = np.indices(c.shape)
            cx = max(px - 20, 0) + (c * X).sum() / c.sum(); cy = max(py - 20, 0) + (c * Y).sum() / c.sum()
            d.ellipse((cx / sc - 6, cy / sc - 6, cx / sc + 6, cy / sc + 6), outline=BLUE, width=2)
            d.line((tx / sc, ty / sc, cx / sc, cy / sc), fill=YELLOW)
            dx, dy = cx - tx, cy - ty
            lines += [f"spot centroid ({cx:8.1f}, {cy:8.1f}) px  (blue)",
                      f"offset spot - target  ({dx:+7.1f}, {dy:+7.1f}) px", f"                      = ({dx * PIX_UM:+7.0f}, {dy * PIX_UM:+7.0f}) um",
                      f"distance {np.hypot(dx, dy):.1f} px = {np.hypot(dx, dy) * PIX_UM / 1e3:.3f} mm"]
        else:
            lines += ["no spot on the sensor (peak not above the background noise)"]
        lines += ["", f"peak {img.max() / FULL:.2f}   saturated px {int((img >= FULL).sum())}",
                  f"exposure {e:.0f} us   frames {n}   stage x {self.stage_x if self.stage_x is not None else '?'} mm",
                  "x = sensor columns (right), y = sensor rows (down)"]
        if self.gc.error:
            lines += ["camera: " + self.gc.error[:80]]
        # zoom: +-ZH px around the target, ZZ x, linear stretch on the crop; same marks
        ZH, ZZ = 50, 5
        x0, y0 = int(round(tx)) - ZH, int(round(ty)) - ZH
        crop = np.zeros((2 * ZH + 1, 2 * ZH + 1))
        ys, xs = slice(max(y0, 0), max(min(y0 + 2 * ZH + 1, w.shape[0]), 0)), slice(max(x0, 0), max(min(x0 + 2 * ZH + 1, w.shape[1]), 0))
        sub = w[ys, xs]
        if sub.size:
            crop[ys.start - y0:ys.start - y0 + sub.shape[0], xs.start - x0:xs.start - x0 + sub.shape[1]] = sub
        zi = Image.fromarray((np.sqrt(crop / max(crop.max(), 1.0)) * 255).astype(np.uint8)).resize(
            ((2 * ZH + 1) * ZZ, (2 * ZH + 1) * ZZ), Image.NEAREST).convert("RGB")
        dz = ImageDraw.Draw(zi); c0 = (ZH + 0.5) * ZZ
        dz.line((0, c0, zi.width, c0), fill=RED); dz.line((c0, 0, c0, zi.height), fill=RED)
        for r in (5, 10, 20):                                   # rings 5 / 10 / 20 px around the target
            dz.ellipse((c0 - r * ZZ, c0 - r * ZZ, c0 + r * ZZ, c0 + r * ZZ), outline=(120, 40, 30))
        if found:
            sx, sy = (cx - x0 + 0.5) * ZZ, (cy - y0 + 0.5) * ZZ
            dz.ellipse((sx - 8, sy - 8, sx + 8, sy + 8), outline=BLUE, width=2)
        both = Image.new("RGB", (im.width + 8 + zi.width, max(im.height, zi.height)), (40, 40, 40))
        both.paste(im, (0, 0)); both.paste(zi, (im.width + 8, 0))
        lines += ["", f"right: zoom +-{ZH} px around the target, {ZZ}x, sqrt stretch; rings 5 / 10 / 20 px"]
        self.txt.config(text="\n".join(lines))
        self.keep["img"] = both; self.keep["tk"] = ImageTk.PhotoImage(both); self.canvas.config(image=self.keep["tk"])
        self.root.after(300, self.tick)

    def tick_spot(self, img, n, e):
        """--spot: the focal spot, +-40 px around the brightest pixel, 6x, linear and log10 side by side."""
        if self.target is not None:
            return self.tick_target(img, n, e)
        h = 40; z = 6
        sm = ndimage.uniform_filter(img, 3); py, px = np.unravel_index(np.argmax(sm), sm.shape)
        py, px = int(np.clip(py, h, img.shape[0] - h - 1)), int(np.clip(px, h, img.shape[1] - h - 1))
        bkg = np.median(np.r_[img[:40, :40].ravel(), img[-40:, -40:].ravel()])
        c = np.clip(img[py - h:py + h + 1, px - h:px + h + 1] - bkg, 0, None)
        lin = (c / max(c.max(), 1) * 255).astype(np.uint8)
        lg = np.log10(np.clip(c, 1, None)); lg = (lg / max(lg.max(), 1e-6) * 255).astype(np.uint8)
        a = Image.fromarray(lin).resize((lin.shape[1] * z, lin.shape[0] * z), Image.NEAREST).convert("RGB")
        b = Image.fromarray(lg).resize((lg.shape[1] * z, lg.shape[0] * z), Image.NEAREST).convert("RGB")
        im = Image.new("RGB", (a.width * 2 + 8, a.height), (40, 40, 40)); im.paste(a, (0, 0)); im.paste(b, (a.width + 8, 0))
        Y, X = np.indices(c.shape); t = c.sum(); my, mx = (c * Y).sum() / t, (c * X).sum() / t
        rms = np.sqrt((c * ((X - mx) ** 2 + (Y - my) ** 2)).sum() / t)
        lines = [f"focal spot, +-{h} px around ({px}, {py}), left linear, right log10", "",
                 f"centroid ({px - h + mx:8.2f}, {py - h + my:8.2f}) px", f"rms radius {rms:6.2f} px = {rms * PIX_UM:6.1f} um",
                 f"peak {img.max() / FULL:.2f} of full scale   saturated px {int((img >= FULL).sum())}",
                 f"exposure {e:.0f} us   frames {n}   stage x {self.stage_x if self.stage_x is not None else '?'} mm"]
        if self.gc.error:
            lines += ["camera: " + self.gc.error[:80]]
        self.txt.config(text="\n".join(lines))
        self.keep["img"] = im; self.keep["tk"] = ImageTk.PhotoImage(im); self.canvas.config(image=self.keep["tk"])
        self.root.after(300, self.tick)

    def tick(self):
        img, r, n, e = self.current()
        if img is not None and self.spot:
            return self.tick_spot(img, n, e)
        if img is not None:
            sc = 2
            dimg = self.shutter.display(img)              # display only; r was computed on the raw frame
            small = dimg[:img.shape[0] // sc * sc, :img.shape[1] // sc * sc].reshape(img.shape[0] // sc, sc, img.shape[1] // sc, sc).mean(axis=(1, 3))
            im = Image.fromarray(np.clip(np.sqrt(np.clip(small, 0, None) / max(small.max(), 1)) * 255, 0, 255).astype(np.uint8)).convert("RGB")
            d = ImageDraw.Draw(im)

            def cross(x, y, col, s=10):
                d.line((x / sc - s, y / sc, x / sc + s, y / sc), fill=col, width=2); d.line((x / sc, y / sc - s, x / sc, y / sc + s), fill=col, width=2)
            if self.ref:
                rx, ry = self.ref["edge_centre_px"]; cross(rx, ry, YELLOW, 14)
                ix, iy = rx + self.ref["illum_minus_edge_px"][0], ry + self.ref["illum_minus_edge_px"][1]
                d.ellipse((ix / sc - 6, iy / sc - 6, ix / sc + 6, iy / sc + 6), outline=YELLOW, width=2)
            lines = []
            if r:
                for px, py in r["edge_pts"][::2]:
                    d.point((px / sc, py / sc), fill=RED)
                cx, cy = r["edge_centre"]; cross(cx, cy, RED)
                ix, iy = r["illum"]; d.ellipse((ix / sc - 5, iy / sc - 5, ix / sc + 5, iy / sc + 5), outline=BLUE, width=2)
                hx, hy = r["hole"]; d.line((hx / sc - 6, hy / sc - 6, hx / sc + 6, hy / sc + 6), fill=GREEN, width=2)
                d.line((hx / sc - 6, hy / sc + 6, hx / sc + 6, hy / sc - 6), fill=GREEN, width=2)
                s = self.summary(r); self.hist = (self.hist + [s])[-20:]
                h = np.array([[*x["edge_centre_px"], *x["illum_minus_edge_px"], *x["hole_minus_edge_px"]] for x in self.hist[-5:]])
                mean = h.mean(0); mm = s["mm_per_px_on_stop"]
                lines += [f"edge centre      ({mean[0]:8.2f}, {mean[1]:8.2f}) px",
                          f"edge diameter     {s['edge_d_px']:8.1f} px  axes {s['edge_axes_px'][0]:.1f} / {s['edge_axes_px'][1]:.1f}",
                          f"illum - edge     ({mean[2]:+7.2f}, {mean[3]:+7.2f}) px = ({mean[2] * mm:+6.3f}, {mean[3] * mm:+6.3f}) mm on stop",
                          f"hole  - edge     ({mean[4]:+7.2f}, {mean[5]:+7.2f}) px = ({mean[4] * mm:+6.3f}, {mean[5] * mm:+6.3f}) mm on stop"]
                if self.ref:
                    de = mean[0:2] - np.array(self.ref["edge_centre_px"]); di = mean[2:4] - np.array(self.ref["illum_minus_edge_px"])
                    dh = mean[4:6] - np.array(self.ref["hole_minus_edge_px"])
                    lines += ["", "vs reference " + self.ref["time"],
                              f"edge centre   d ({de[0]:+7.2f}, {de[1]:+7.2f}) px  (pointing)",
                              f"illum - edge  d ({di[0]:+7.2f}, {di[1]:+7.2f}) px = ({di[0] * mm:+6.3f}, {di[1] * mm:+6.3f}) mm  (stop centring)",
                              f"hole  - edge  d ({dh[0]:+7.2f}, {dh[1]:+7.2f}) px = ({dh[0] * mm:+6.3f}, {dh[1] * mm:+6.3f}) mm"]
                else:
                    lines += ["", "no reference saved"]
            else:
                lines += ["beam not found"]
            if self.gc.error:
                lines += ["camera: " + self.gc.error[:80]]
            lines += ["", f"exposure {e:.0f} us   frames {n}   stage x {self.stage_x if self.stage_x is not None else '?'} mm"]
            if r:
                lines += [f"peak {r['peak']:.2f}   saturated px {r['sat']}"]
                if self.flux_target:
                    e06 = e * 0.6 / max(r["peak"], 1e-3) / 1e3          # exposure for a 0.6 peak [ms]
                    lo_, hi_ = self.flux_target
                    verdict = "OK" if lo_ <= e06 <= hi_ else ("TOO MUCH LIGHT: add OD" if e06 < lo_ else "TOO LITTLE LIGHT")
                    lines += ["", f"FLUX: exposure for peak 0.6 = {e06:8.2f} ms   target {lo_:g}-{hi_:g} ms   -> {verdict}"]
            self.txt.config(text="\n".join(lines))
            self.keep["img"] = im; self.keep["tk"] = ImageTk.PhotoImage(im); self.canvas.config(image=self.keep["tk"])
        self.root.after(400, self.tick)


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--config", default=str(ROOT / "lab" / "lab_config.yaml"))
    ap.add_argument("--ip", default=None, help="GC1350 IP (default lab_config devices.gc1350.camera_id, else 192.168.34.111)")
    ap.add_argument("--x", type=float, default=45.0, help="stage position [mm] to move to at start; negative: do not move")
    ap.add_argument("--stop-mm", type=float, default=23.0, help="stop diameter, for the mm scale on the stop")
    ap.add_argument("--ref", default=str(ROOT / "lab" / "gc_pupil_ref.yaml"))
    ap.add_argument("--flux-target", type=float, nargs=2, default=None, metavar=("MIN_MS", "MAX_MS"),
                    help="show whether the exposure for a 0.6 peak falls in this range (flux check for a cone scan)")
    ap.add_argument("--spot", action="store_true", help="focal-spot view (zoom around the peak, linear + log), no pupil analysis")
    ap.add_argument("--target", type=float, nargs=2, default=None, metavar=("X_PX", "Y_PX"),
                    help="spot view on the full frame with a crosshair at this target and the spot offset (re-pointing)")
    a = ap.parse_args()
    if a.target:
        a.spot = True
    cfg = yaml.safe_load(Path(a.config).read_text(encoding="utf-8"))
    ip = a.ip or cfg.get("devices", {}).get("gc1350", {}).get("camera_id", "192.168.34.111")
    stage_x = None
    if a.x >= 0:
        from relay_align.lab.mts50 import MTS50, default_serial
        st = MTS50(default_serial()); print(st.open())
        try:
            stage_x = round(st.move_to_mm(a.x), 3); print(f"stage at {stage_x} mm")
        finally:
            st.close()
    gc = GC(ip); gc.spot_only = a.spot
    th = threading.Thread(target=gc.run, daemon=True); th.start()
    from relay_align.lab.guiutil import place_top_left
    root = tk.Tk(); place_top_left(root)
    App(root, gc, Path(a.ref), a.stop_mm, stage_x, ROOT / cfg.get("session", {}).get("log_dir", "data"), spot=a.spot,
        flux_target=tuple(a.flux_target) if a.flux_target else None, target=tuple(a.target) if a.target else None,
        shutter_cfg=cfg.get("devices", {}).get("shutter"))
    try:
        root.mainloop()
    finally:
        gc.stop = True; th.join(timeout=6)


if __name__ == "__main__":
    main()
