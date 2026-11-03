"""Tk box "Shutter (SH05R/M, KSC101)" shared by the camera viewers: Open / Close / Dark, N frames, subtract dark.

The viewer passes callables for its latest frame (img, counter), its exposure [us], the stage position (or None) and
optional before/after hooks (the GC1350 viewer pauses its auto-exposure loop during the dark). Device work runs in a
thread; the KSC101 is opened per action and released (relay_align.lab.darks.ShutterSession).
"""
from __future__ import annotations

import threading
import tkinter as tk
from pathlib import Path
from tkinter import ttk
from typing import Callable

import numpy as np

from relay_align.lab import darks


class ShutterPanel:
    def __init__(self, parent, root: tk.Tk, shutter_cfg: dict | None, log_dir: Path, tag: str, camera_id: str,
                 get_frame: Callable[[], tuple], get_exposure: Callable[[], float | None],
                 get_stage: Callable[[], float | None] = lambda: None,
                 before: Callable[[], None] | None = None, after: Callable[[], None] | None = None):
        self.root, self.cfg, self.log_dir, self.tag, self.camera_id = root, shutter_cfg or {}, log_dir, tag, camera_id
        self.get_frame, self.get_exposure, self.get_stage, self.before, self.after = \
            get_frame, get_exposure, get_stage, before, after
        self.dark, self.busy = None, False
        box = ttk.LabelFrame(parent, text="Shutter (SH05R/M, KSC101)"); box.pack(fill="x", pady=4)
        self.state = tk.StringVar(value="?")
        self.msg = tk.StringVar(value="")
        self.n = tk.StringVar(value=str(self.cfg.get("n_dark", 10)))
        self.subtract = tk.BooleanVar(value=False)
        ttk.Label(box, textvariable=self.state, font=("Consolas", 10, "bold"), width=7).grid(row=0, column=0, sticky="w")
        btns = [ttk.Button(box, text="Open", command=lambda: self.do("open")),
                ttk.Button(box, text="Close", command=lambda: self.do("close")),
                ttk.Button(box, text="Dark", command=self.take_dark)]
        for i, b in enumerate(btns):
            b.grid(row=0, column=1 + i, sticky="ew")
        ttk.Label(box, text="N frames").grid(row=1, column=0, sticky="w")
        ttk.Entry(box, textvariable=self.n, width=5).grid(row=1, column=1, sticky="w")
        ttk.Checkbutton(box, text="subtract dark (display)", variable=self.subtract).grid(row=1, column=2, columnspan=2,
                                                                                        sticky="w")
        ttk.Label(box, textvariable=self.msg, foreground="#555", wraplength=320).grid(row=2, column=0, columnspan=4,
                                                                                      sticky="w")
        if not self.cfg.get("serial"):
            for b in btns:
                b.state(["disabled"])
            self.msg.set("no devices.shutter in lab_config.yaml")
        else:
            self.do("read")

    def _thread(self, fn) -> None:
        if self.busy:
            self.msg.set("busy"); return
        self.busy = True

        def run():
            try:
                text = fn()
            except Exception as err:                       # noqa: BLE001 - shown to the operator
                text = f"failed: {type(err).__name__}: {err}"
            finally:
                self.busy = False
            self.root.after(0, self.msg.set, text)
        threading.Thread(target=run, daemon=True).start()

    def do(self, cmd: str) -> None:
        def fn():
            with darks.ShutterSession(self.cfg["serial"]) as sh:
                if cmd == "open":
                    sh.shutter_open()
                elif cmd == "close":
                    sh.shutter_close()
                st = "OPEN" if sh.is_open() else "CLOSED"
            self.root.after(0, self.state.set, st)
            return f"shutter {st} (released)"
        self._thread(fn)

    def take_dark(self) -> None:
        try:
            n = int(self.n.get())
            if n < 1:
                raise ValueError
        except ValueError:
            self.msg.set("N must be a positive integer"); return
        self.msg.set(f"dark: {n} frames at {self.get_exposure() or 0:.0f} us ...")

        def fn():
            if self.before:
                self.before()
            try:
                with darks.ShutterSession(self.cfg["serial"]) as sh:
                    d = darks.acquire_dark(darks.frame_waiter(self.get_frame), sh, n,
                                           float(self.cfg.get("settle_s", 0.5)), exposure=self.get_exposure)
                    st = "OPEN" if sh.is_open() else "CLOSED"
            finally:
                if self.after:
                    self.after()
            out = darks.run_dir(self.log_dir, f"{self.tag}_dark")
            d["path"] = str(darks.save_dark(out, d, self.camera_id, f"KSC101 {self.cfg['serial']}", self.get_stage()))
            self.dark = d
            self.root.after(0, self.state.set, st)
            return f"dark {d['exposure_us']:.0f} us, mean {d['dark_mean_adu']:.2f} ADU -> {out}"
        self._thread(fn)

    def display(self, img: np.ndarray) -> np.ndarray:
        """Image for the display: dark-subtracted if asked and a dark at the current exposure exists."""
        if self.subtract.get() and darks.matches(self.dark, self.get_exposure()) and self.dark["mean"].shape == img.shape:
            return np.clip(img - self.dark["mean"], 0, None)
        return img

    def record(self) -> dict | None:
        """For the snapshot json: the dark in use (analysis and saved frames stay raw)."""
        if not self.dark:
            return None
        return {"path": self.dark.get("path"), "exposure_us": self.dark["exposure_us"],
                "display_subtracted": bool(self.subtract.get())}
