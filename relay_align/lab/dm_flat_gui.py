# -*- coding: utf-8 -*-
"""Load a flat (or any 97-actuator command) on the ALPAO DM97-25 BAX699 and hold it (tkinter).

usage: python -m relay_align.lab.dm_flat_gui [CMD_FILE] [--config lab/lab_config.yaml]
Launcher: tools/dm_flat.bat.

The command file (.fits primary HDU or .txt, 97 normalised values) defaults to the last command held on the DM: the
newest data/*/*_dm_hold run folder (written by this GUI and by scripts/dm_hold.py); the reference flats of bench/
(Fizeau flat flatPosition.fits first, then the saved flat_*.fits) are at the top of the list. The window shows the actuator map
and the statistics; "Apply and hold" sends it (clipped to devices.dm.max_cmd) and keeps the DM open while the window
is open. "Release" and closing the window reset the DM to zero and release it (the ASDK resets on close).
Only one program may hold the DM: if scripts/dm_hold.py is running, the GUI offers to stop it (STOP file) first.
Each apply writes data/YYYYMMDD/YYYYMMDD_HHMMSS_dm_hold/ with a copy of the command and run.log, like dm_hold.py.
"""

from __future__ import annotations

import argparse
import datetime as dt
import os
import re
import shutil
import tkinter as tk
from pathlib import Path
from tkinter import filedialog, messagebox, ttk

import numpy as np
import yaml

__author__ = "relay_align contributors"
__version__ = "0.1.0"
__date__ = "2026-10-29"

ROOT = Path(__file__).resolve().parents[2]
DM97_ROWS = (5, 7, 9, 11, 11, 11, 11, 11, 9, 7, 5)       # DM97-25 layout, row by row (as scripts/dm_flatten_shs.py)
CELL = 26                                                # map: px per actuator pitch
BITPIX = {8: ">u1", 16: ">i2", 32: ">i4", 64: ">i8", -32: ">f4", -64: ">f8"}


def read_fits(path: Path) -> tuple[dict, np.ndarray]:
    """Primary HDU of a small FITS file (no astropy in the lab env)."""
    raw = path.read_bytes()
    cards, pos = [], 0
    while not any(c.rstrip() == "END" for c in cards):
        block = raw[pos:pos + 2880].decode("ascii")
        cards += [block[i:i + 80] for i in range(0, 2880, 80)]
        pos += 2880
    hdr = {c[:8].strip(): c[10:].split("/")[0].strip().strip("'").strip()
           for c in cards if c[8:10] == "= "}
    shape = [int(hdr[f"NAXIS{k}"]) for k in range(int(hdr["NAXIS"]), 0, -1)]
    dtype = np.dtype(BITPIX[int(hdr["BITPIX"])])
    data = np.frombuffer(raw[pos:pos + int(np.prod(shape)) * dtype.itemsize], dtype).reshape(shape)
    return hdr, data * float(hdr.get("BSCALE", 1)) + float(hdr.get("BZERO", 0))


def load_cmd(path: Path) -> tuple[np.ndarray, dict]:
    if path.suffix.lower() in (".fits", ".fit"):
        hdr, cmd = read_fits(path)
    else:
        hdr, cmd = {}, np.loadtxt(path)
    return np.asarray(cmd, float).ravel(), hdr


def actuator_xy() -> tuple[np.ndarray, np.ndarray]:
    xs, ys = [], []
    for row, n in enumerate(DM97_ROWS):
        for k in range(n):
            xs.append(k - (n - 1) / 2)
            ys.append(row - (len(DM97_ROWS) - 1) / 2)
    return np.array(xs), np.array(ys)


def recent_commands(log_dir: Path, n: int = 12) -> list[tuple[str, Path]]:
    """(label, file) of the commands held most recently, newest first, one entry per source file."""
    out, seen = [], set()
    for run in sorted(log_dir.glob("*/*_dm_hold"), key=lambda p: p.name, reverse=True):
        log = run / "run.log"
        files = [f for f in run.iterdir() if f.suffix.lower() in (".fits", ".fit", ".txt")]
        if not files or not log.exists():
            continue
        first = log.read_text(encoding="utf-8", errors="replace").splitlines()[0]
        m = re.match(r"\S+\s+dm_hold\s+(\S+)\s*(.*)", first)
        src = m.group(1) if m else str(files[0])
        if src in seen:
            continue
        seen.add(src)
        note = (m.group(2).strip() if m else "")[:60]
        out.append((f"{run.name[:15]}  {Path(src).parent.name}/{files[0].name}  {note}", files[0]))
        if len(out) >= n:
            break
    return out


REFERENCE_FLATS = [("flatPosition.fits", "FIZEAU flat (interferometer, membrane flat)")]


def reference_commands(bench_dir: Path) -> list[tuple[str, Path]]:
    """(label, file) of the reference flats kept in bench/: the Fizeau flat first, then the saved flat_*.fits, newest first."""
    out = [(f"bench/{name}  {label}", bench_dir / name) for name, label in REFERENCE_FLATS if (bench_dir / name).exists()]
    for f in sorted(bench_dir.glob("flat_*.fits"), key=lambda p: p.name, reverse=True):
        out.append((f"bench/{f.name}  saved flat", f))
    return out


def other_holders() -> list[tuple[int, str]]:
    """Other python processes that hold (or may hold) the DM."""
    import psutil
    me, found = os.getpid(), []
    for p in psutil.process_iter(["pid", "name", "cmdline"]):
        try:
            cl = " ".join(p.info["cmdline"] or [])
        except Exception:
            continue
        if p.info["pid"] != me and "python" in (p.info["name"] or "").lower() and \
                any(k in cl for k in ("dm_hold", "dm_flat_gui", "dm_flatten", "kl_flatten", "dm_sharpness")):
            found.append((p.info["pid"], cl))
    return found


class App:
    def __init__(self, root: tk.Tk, cfg: dict, start_file: Path | None):
        self.root, self.cfg = root, cfg
        self.dcfg = cfg["devices"]["dm"]
        self.log_dir = ROOT / cfg.get("session", {}).get("log_dir", "data")
        self.dm = None; self.run = None; self.logf = None; self.t_apply = None
        self.cmd = None; self.hdr = {}; self.file = None
        root.title(f"DM97-25 {self.dcfg['serial']} - flat loader")

        left = tk.Frame(root); left.pack(side="left", anchor="n", padx=6, pady=6)
        self.canvas = tk.Canvas(left, width=12 * CELL, height=12 * CELL + 24, bg="white", highlightthickness=0)
        self.canvas.pack()
        right = tk.Frame(root); right.pack(side="left", anchor="n", padx=6, pady=6, fill="both", expand=True)

        fbox = ttk.LabelFrame(right, text="Command file (97 normalised values)"); fbox.pack(fill="x")
        refs = reference_commands(ROOT / "bench")              # bench/ reference flats on top (Fizeau first)
        self.recent = refs + recent_commands(self.log_dir)
        self.combo = ttk.Combobox(fbox, width=78, state="readonly", values=[r[0] for r in self.recent])
        self.combo.pack(fill="x", padx=4, pady=2)
        self.combo.bind("<<ComboboxSelected>>", lambda e: self.load(self.recent[self.combo.current()][1]))
        ttk.Button(fbox, text="Browse...", command=self.browse).pack(anchor="w", padx=4, pady=2)
        self.info = tk.Label(right, font=("Consolas", 9), justify="left", anchor="w")
        self.info.pack(fill="x", pady=4)

        bbox = tk.Frame(right); bbox.pack(fill="x", pady=4)
        ttk.Button(bbox, text="Apply and hold", command=self.apply).pack(side="left", padx=2)
        ttk.Button(bbox, text="Release (reset to zero)", command=self.release).pack(side="left", padx=2)
        self.state = tk.Label(right, font=("Segoe UI", 11, "bold"), justify="left", anchor="w", wraplength=560)
        self.state.pack(fill="x", pady=4)
        self.others = tk.Frame(right); self.others.pack(fill="x")
        tk.Label(right, fg="#555", justify="left", wraplength=560, text=(
            "The DM holds the command only while this window is open; closing it resets the DM to zero.\n"
            f"Device: {self.dcfg['serial']} at {self.dcfg['ip']} (refuses any other IP), max_cmd {self.dcfg['max_cmd']}.\n"
            f"Runs logged in {self.log_dir}\\YYYYMMDD\\*_dm_hold.")).pack(anchor="w", pady=6)

        if start_file:
            self.load(start_file)
        elif self.recent:                                       # default: the last command held, else the Fizeau flat
            k = len(refs) if len(self.recent) > len(refs) else 0
            self.combo.current(k); self.load(self.recent[k][1])
        self.set_state()
        self.check_others()
        root.protocol("WM_DELETE_WINDOW", self.on_close)
        root.after(60_000, self.heartbeat)

    # ------------------------------------------------------------ file
    def browse(self):
        f = filedialog.askopenfilename(initialdir=str(self.log_dir), title="DM command file",
                                       filetypes=[("DM command", "*.fits *.fit *.txt"), ("all", "*.*")])
        if f:
            self.combo.set(f); self.load(Path(f))

    def load(self, path: Path):
        try:
            cmd, hdr = load_cmd(Path(path))
        except Exception as err:
            messagebox.showerror("Command file", f"{path}\n{type(err).__name__}: {err}"); return
        self.cmd, self.hdr, self.file = cmd, hdr, Path(path)
        mx = float(self.dcfg["max_cmd"])
        h = ", ".join(f"{k}={v}" for k, v in hdr.items()
                      if k not in ("SIMPLE", "BITPIX", "NAXIS", "NAXIS1", "NAXIS2", "EXTEND"))
        ok = "OK" if cmd.size == 97 else f"WRONG SIZE (DM has 97)"
        self.info.config(text=(f"{self.file}\n{h}\n"
                               f"n {cmd.size} {ok}   min {cmd.min():+.4f}   max {cmd.max():+.4f}   PtV {np.ptp(cmd):.4f}\n"
                               f"rms {np.sqrt((cmd ** 2).mean()):.4f}   mean {cmd.mean():+.4f}   "
                               f"|cmd| > max_cmd {mx}: {(np.abs(cmd) > mx).sum()} (clipped)"))
        self.draw_map()

    def draw_map(self):
        c = self.canvas; c.delete("all")
        if self.cmd is None or self.cmd.size != 97:
            return
        xs, ys = actuator_xy(); v = self.cmd; lim = max(np.abs(v).max(), 1e-6)
        for x, y, val in zip(xs, ys, v):
            t = val / lim                                       # -1 blue, 0 white, +1 red
            r, g, b = (255, int(255 * (1 - t)), int(255 * (1 - t))) if t > 0 else (int(255 * (1 + t)), int(255 * (1 + t)), 255)
            cx, cy = (x + 6) * CELL, (y + 6) * CELL
            c.create_oval(cx - CELL * .45, cy - CELL * .45, cx + CELL * .45, cy + CELL * .45,
                          fill=f"#{r:02x}{g:02x}{b:02x}", outline="#888")
        c.create_text(6 * CELL, 12 * CELL + 4, text=f"blue -{lim:.3f}   white 0   red +{lim:.3f}", font=("Segoe UI", 8))
        c.create_text(6 * CELL, 12 * CELL + 17, text="row by row, actuator 0 top left", font=("Segoe UI", 8))

    # ------------------------------------------------------------ DM
    def say(self, msg: str):
        line = f"{dt.datetime.now():%H:%M:%S}  {msg}"
        print(line, flush=True)
        if self.logf:
            self.logf.write(line + "\n"); self.logf.flush()

    def check_others(self):
        for w in self.others.winfo_children():
            w.destroy()
        oth = other_holders()
        if oth and self.dm is None:
            tk.Label(self.others, fg="#b03020", justify="left", wraplength=560, text=(
                "Another program may hold the DM:\n" + "\n".join(f"pid {p}: {c[:110]}" for p, c in oth))).pack(anchor="w")
            if any("dm_hold" in c for _, c in oth):
                ttk.Button(self.others, text="Stop dm_hold (STOP file: DM to zero, released)",
                           command=self.stop_dm_hold).pack(anchor="w", pady=2)
        return oth

    def stop_dm_hold(self):
        runs = [r for r in sorted(self.log_dir.glob("*/*_dm_hold"), key=lambda p: p.name, reverse=True)
                if (r / "run.log").exists() and "released" not in (r / "run.log").read_text(encoding="utf-8")]
        if not runs:
            messagebox.showwarning("dm_hold", "no open dm_hold run folder found: stop it with Ctrl+C in its window"); return
        (runs[0] / "STOP").write_text("stop requested by dm_flat_gui\n")
        self.state.config(text=f"STOP written in {runs[0].name}, waiting for dm_hold to release the DM ...")
        self.root.after(1500, self.wait_others, 0)

    def wait_others(self, k):
        if self.check_others() and k < 20:
            self.root.after(1000, self.wait_others, k + 1)
        else:
            self.set_state()

    def apply(self):
        if self.cmd is None or self.cmd.size != 97:
            messagebox.showerror("DM", "load a 97-value command first"); return
        if self.dm is None and self.check_others():
            if not messagebox.askyesno("DM", "Another program may hold the DM (see the red list). Open it anyway?"):
                return
        t = dt.datetime.now()
        self.run = self.log_dir / f"{t:%Y%m%d}" / f"{t:%Y%m%d_%H%M%S}_dm_hold"
        self.run.mkdir(parents=True, exist_ok=True)
        shutil.copy2(self.file, self.run / self.file.name)
        if self.logf:
            self.logf.close()
        self.logf = open(self.run / "run.log", "a", encoding="utf-8")
        self.say(f"dm_hold {self.file.resolve()}  dm_flat_gui")
        if self.hdr:
            self.say("header: " + ", ".join(f"{k}={v}" for k, v in self.hdr.items()
                                            if k not in ("SIMPLE", "BITPIX", "NAXIS", "NAXIS1", "EXTEND")))
        c, mx = self.cmd, self.dcfg["max_cmd"]
        self.say(f"command: n {c.size}, min {c.min():+.4f}, max {c.max():+.4f}, PtV {np.ptp(c):.4f}, "
                 f"rms {np.sqrt((c ** 2).mean()):.4f}, mean {c.mean():+.4f}, |cmd| > max_cmd {mx}: "
                 f"{(np.abs(c) > mx).sum()} (would be clipped)")
        try:
            if self.dm is None:
                from relay_align.lab.devices import AlpaoDM
                dm = AlpaoDM(self.dcfg)
                self.say("open: " + dm.open())
                self.dm = dm
            self.dm.send(c)
        except Exception as err:
            self.say(f"ERROR {type(err).__name__}: {err}")
            messagebox.showerror("DM", f"{type(err).__name__}: {err}")
            self.set_state(); return
        self.t_apply = t
        self.say("command applied and held (dm_flat_gui window open)")
        self.check_others(); self.set_state()

    def release(self):
        if self.dm is None:
            return
        self.dm.close(); self.dm = None
        self.say("DM reset to zero and released")
        self.t_apply = None; self.set_state()

    def set_state(self):
        if self.dm is not None and self.t_apply:
            self.state.config(fg="#1d7a35", text=f"HOLDING {self.file.name} ({self.file.parent.name}) since "
                                                 f"{self.t_apply:%H:%M:%S}\nlog: {self.run}")
        else:
            self.state.config(fg="#555", text="DM not held by this window")

    def heartbeat(self):
        if self.dm is not None and self.t_apply:
            m = (dt.datetime.now() - self.t_apply).total_seconds() / 60
            if m > 5 and int(round(m)) % 10 == 0:
                self.say(f"still holding ({m:.0f} min)")
        self.root.after(60_000, self.heartbeat)

    def on_close(self):
        if self.dm is not None and not messagebox.askyesno("DM", "Closing resets the DM to zero and releases it. Close?"):
            return
        self.release()
        if self.logf:
            self.logf.close()
        self.root.destroy()


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("cmd_file", nargs="?")
    ap.add_argument("--config", default=str(ROOT / "lab" / "lab_config.yaml"))
    a = ap.parse_args()
    cfg = yaml.safe_load(Path(a.config).read_text(encoding="utf-8"))
    from relay_align.lab.guiutil import place_top_left
    root = tk.Tk(); place_top_left(root, 40, 40)
    app = App(root, cfg, Path(a.cmd_file) if a.cmd_file else None)
    try:
        root.mainloop()
    finally:
        if app.dm is not None:
            app.release()


if __name__ == "__main__":
    main()
