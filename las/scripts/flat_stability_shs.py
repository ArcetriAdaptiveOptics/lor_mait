# -*- coding: utf-8 -*-
"""Stability of the BAX699 KL flat, measured by the SHS.

Default flat: yesterday's KL loop FITS (logs/.../20261019_172715_flat_cmd.fits).
If the check is outside 15-40 nm, re-runs kl_flatten_shs.py.

SHS field 43 = wavefront RMS with piston/tip/tilt subtracted (WFE).
Field 42 = raw wavefront (includes tip/tilt).

One sample every 30 s (override with --interval): field 43 / 42, Zernikes,
plus Thor T/RH. Samples flush to samples.jsonl. DM Resets on STOP, Ctrl+C,
or --auto-release at series end.

usage:
  python scripts/flat_stability_shs.py
  python scripts/flat_stability_shs.py --interval 10
  python scripts/flat_stability_shs.py --resume logs/<run>_flat_stability
"""
from __future__ import annotations

import argparse
import datetime as dt
import gc
import json
import os
import shutil
import subprocess
import sys
import threading
import time
import traceback
from pathlib import Path

import numpy as np
import yaml

ROOT = Path(__file__).resolve().parents[2]  # repo root (script moved to las/scripts/ on 4 Dec 2026)
sys.path.insert(0, str(ROOT / "scripts"))
from dm_hold import load_cmd

from relay_align.lab.devices import AlpaoDM, ShsWorksSensor

os.environ.setdefault("MPLBACKEND", "Agg")
THOR_DIR = ROOT.parent / "Thor"
if THOR_DIR.is_dir() and str(THOR_DIR) not in sys.path:
    sys.path.insert(0, str(THOR_DIR))

DEFAULT_FLAT = ROOT / "data" / "20261019" / "20261019_172715_kl_flatten" / "20261019_172715_flat_cmd.fits"
SHS_SETUP = "20261019_las"
THOR_IP = "192.168.34.134"
THOR_TIMEOUT_S = 5.0
RMS_MIN_NM = 15.0
RMS_MAX_NM = 40.0


def _now() -> dt.datetime:
    return dt.datetime.now()


class Log:
    def __init__(self, path: Path | None = None):
        self.path = path
        self._fh = None
        self._early: list[str] = []
        if path:
            self.attach(path)

    def attach(self, path: Path) -> None:
        self.path = path
        self._fh = open(path, "a", encoding="utf-8")
        for line in self._early:
            self._fh.write(line + "\n")
        self._early.clear()
        self._fh.flush()

    def __call__(self, msg: str) -> None:
        line = f"{_now():%H:%M:%S}  {msg}"
        print(line, flush=True)
        if self._fh:
            self._fh.write(line + "\n")
            self._fh.flush()
            os.fsync(self._fh.fileno())
        else:
            self._early.append(line)

    def close(self) -> None:
        if self._fh:
            self._fh.close()
            self._fh = None


def load_samples(path: Path) -> list[dict]:
    if not path.exists():
        return []
    rows = []
    for line in path.read_text(encoding="utf-8").splitlines():
        line = line.strip()
        if line:
            rows.append(json.loads(line))
    return rows


def append_sample(path: Path, row: dict) -> None:
    with open(path, "a", encoding="utf-8") as fh:
        fh.write(json.dumps(row) + "\n")
        fh.flush()
        os.fsync(fh.fileno())


def measure_shs(shs: ShsWorksSensor, tries: int = 3, pause: float = 1.0) -> dict:
    """One grab. Field RMS/PV from SHSWorks are micrometres; WFE is stored in nm.

    A cold SHSWorks start often refuses the first frames, so the call is retried.
    """
    last = None
    for attempt in range(tries):
        try:
            return _measure_shs_once(shs)
        except Exception as exc:
            last = exc
            if attempt + 1 == tries:
                raise
            time.sleep(pause)
    raise last


def _measure_shs_once(shs: ShsWorksSensor) -> dict:
    zern = shs.zernikes_nm()
    f43 = shs._c.get_field_stats(43, "ORG")
    f42 = shs._c.get_field_stats(42, "ORG")

    def _um(stats: dict, key: str):
        value = stats.get(key)
        return None if value is None else float(value)

    rms43 = _um(f43, "RMS")
    pv43 = _um(f43, "PV")
    return {
        "field43_rms_nm": None if rms43 is None else rms43 * 1e3,
        "field43_pv_nm": None if pv43 is None else pv43 * 1e3,
        "field42_rms_um": _um(f42, "RMS"),
        "field42_pv_um": _um(f42, "PV"),
        "zernike_nm": {k: float(v) for k, v in zern.items()},
    }


def measure_thor() -> tuple[list[dict], str | None]:
    """Thor HTTP read. A failure leaves the SHS sample intact."""
    try:
        import pythor
    except Exception as exc:
        return [], f"import pythor: {exc}"
    real_get = pythor.requests.get

    def _get(url, **kwargs):
        kwargs.setdefault("timeout", THOR_TIMEOUT_S)
        return real_get(url, **kwargs)

    pythor.requests.get = _get
    try:
        raw = pythor.get_thor_sensor_data(THOR_IP)
    except Exception as exc:
        return [], str(exc)
    finally:
        pythor.requests.get = real_get
    if not raw:
        return [], "no Thor data"
    ports = []
    for sensor in raw:
        temp, hum = sensor.get("temp"), sensor.get("hum")
        ports.append({
            "port": int(sensor["port"]),
            "connected": int(sensor.get("connected") or 0),
            "type": sensor.get("type"),
            "temp_c": None if temp in (None, "N/A") else float(temp),
            "hum_pct": None if hum in (None, "N/A") else float(hum),
        })
    return ports, None


def _hours(samples: list[dict]) -> list[float]:
    t0 = samples[0]["t_unix"]
    return [(s["t_unix"] - t0) / 3600.0 for s in samples]


def write_plot(samples: list[dict], path: Path) -> None:
    usable = [s for s in samples if s.get("field43_rms_nm") is not None]
    if not usable:
        return
    import matplotlib
    matplotlib.use("Agg", force=False)
    import matplotlib.pyplot as plt

    hours = _hours(usable)
    fig, ax = plt.subplots(3, 1, figsize=(10, 8), sharex=True)
    ax[0].plot(hours, [s["field43_rms_nm"] for s in usable], ".-", ms=3)
    ax[0].axhline(28.0, color="0.5", ls="--", lw=0.8, label="16 Oct, 28 nm")
    ax[0].set_ylabel("field 43 WFE RMS [nm]\n(PTT subtracted)")
    ax[0].legend(loc="upper right")
    ax[0].grid(True, alpha=0.3)
    for name in ("Z4", "Z5", "Z8"):
        ax[1].plot(hours, [s.get("zernike_nm", {}).get(name, np.nan) for s in usable],
                   ".-", ms=3, label=name)
    ax[1].set_ylabel("Zernike [nm]")
    ax[1].legend(loc="upper right", ncol=3)
    ax[1].grid(True, alpha=0.3)
    ports = sorted({p["port"] for s in usable for p in (s.get("thor") or [])})
    hum_ax = ax[2].twinx()
    for port in ports:
        temp, hum = [], []
        for s in usable:
            rec = next((p for p in (s.get("thor") or []) if p["port"] == port), None)
            temp.append(np.nan if rec is None or rec["temp_c"] is None else rec["temp_c"])
            hum.append(np.nan if rec is None or rec["hum_pct"] is None else rec["hum_pct"])
        ax[2].plot(hours, temp, ".-", ms=3, label=f"T port {port}")
        hum_ax.plot(hours, hum, ".--", ms=3, alpha=0.7, label=f"RH port {port}")
    ax[2].set_ylabel("temperature [°C]")
    hum_ax.set_ylabel("humidity [%]")
    ax[2].set_xlabel("hours from first sample")
    ax[2].grid(True, alpha=0.3)
    handles = ax[2].get_legend_handles_labels()[0] + hum_ax.get_legend_handles_labels()[0]
    labels = ax[2].get_legend_handles_labels()[1] + hum_ax.get_legend_handles_labels()[1]
    if handles:
        ax[2].legend(handles, labels, loc="upper right", ncol=2)
    fig.tight_layout()
    tmp = path.with_name(path.stem + "_writing.png")
    fig.savefig(tmp, dpi=110)
    plt.close(fig)
    tmp.replace(path)


def _finite(values: list[float]) -> list[float]:
    return [v for v in values if v is not None and np.isfinite(v)]


def write_summary(samples: list[dict], path: Path, cmd_note: str) -> None:
    usable = [s for s in samples if s.get("field43_rms_nm") is not None]
    lines = [
        "# BAX699 flat stability",
        "",
        f"Command: {cmd_note}",
        f"Samples: {len(samples)} logged, {len(usable)} with a field-43 RMS.",
        "",
    ]
    if usable:
        rms = _finite([s["field43_rms_nm"] for s in usable])
        lines += [
            f"Field 43 RMS: first {rms[0]:.1f} nm, last {rms[-1]:.1f} nm, "
            f"min {min(rms):.1f}, max {max(rms):.1f}, mean {float(np.mean(rms)):.1f}.",
            f"Drift (last − first): {rms[-1] - rms[0]:+.1f} nm.",
            "",
        ]
        ports = sorted({p["port"] for s in usable for p in (s.get("thor") or [])})
        for port in ports:
            temps = _finite([
                next((p["temp_c"] for p in (s.get("thor") or []) if p["port"] == port), None)
                for s in usable
            ])
            hums = _finite([
                next((p["hum_pct"] for p in (s.get("thor") or []) if p["port"] == port), None)
                for s in usable
            ])
            if temps:
                lines.append(
                    f"Thor port {port} temperature: {min(temps):.2f}–{max(temps):.2f} °C "
                    f"(mean {float(np.mean(temps)):.2f})."
                )
            if hums:
                lines.append(
                    f"Thor port {port} humidity: {min(hums):.1f}–{max(hums):.1f} % "
                    f"(mean {float(np.mean(hums)):.1f})."
                )
        lines.append("")
    fails = [s for s in samples if s.get("error")]
    if fails:
        lines.append(f"Failed samples: {len(fails)}. Last error: {fails[-1]['error']}")
        lines.append("")
    lines.append("Plot: `wfe_vs_time.png`. Series: `samples.jsonl`.")
    path.write_text("\n".join(lines) + "\n", encoding="utf-8")


def _mean_thor_temp(row: dict) -> float:
    ps = [p for p in (row.get("thor") or [])
          if p.get("connected") and p.get("temp_c") is not None]
    return float(np.mean([p["temp_c"] for p in ps])) if ps else float("nan")


def write_session_report(run_dir: Path, samples: list[dict], cmd_path: Path,
                         say: Log | None = None) -> Path:
    """Markdown session log + report_figures next to the run (and under logs/)."""
    import matplotlib
    matplotlib.use("Agg", force=False)
    import matplotlib.pyplot as plt

    ok = [r for r in samples if r.get("field43_rms_nm") is not None]
    errs = [r for r in samples if r.get("error")]
    stamp = run_dir.name.split("_flat_stability")[0]
    fig_dir = run_dir / "report_figures"
    fig_dir.mkdir(exist_ok=True)

    if ok:
        f43 = np.array([r["field43_rms_nm"] for r in ok], float)
        t0 = ok[0]["t_unix"]
        hrs = np.array([(r["t_unix"] - t0) / 3600.0 for r in ok])
        temps = np.array([_mean_thor_temp(r) for r in ok])
        peak_i = int(np.argmax(f43))
        first2 = float(np.mean(f43[hrs <= 2])) if np.any(hrs <= 2) else float("nan")
        last2 = float(np.mean(f43[hrs >= max(hrs[-1] - 2, 0)])) if hrs.size else float("nan")

        fig, ax = plt.subplots(2, 1, figsize=(11, 6), sharex=True)
        ax[0].plot(hrs, f43, ".", ms=2, alpha=0.7)
        ax[0].set_ylabel("field 43 WFE [nm]\n(PTT subtracted)")
        ax[0].grid(alpha=0.3)
        ax[1].plot(hrs, temps, ".", ms=2, c="tab:red")
        ax[1].set_ylabel("mean Thor T [°C]")
        ax[1].set_xlabel("hours from start")
        ax[1].grid(alpha=0.3)
        fig.suptitle(f"Flat stability {stamp}")
        fig.tight_layout()
        fig.savefig(fig_dir / "wfe_and_temp.png", dpi=130)
        plt.close(fig)

        fig, ax = plt.subplots(figsize=(11, 3.5))
        ax.hist(f43, bins=min(40, max(10, len(f43) // 10)), color="steelblue", edgecolor="white")
        ax.axvline(f43.mean(), c="red", ls="--", label=f"mean {f43.mean():.1f} nm")
        ax.set_xlabel("field 43 WFE RMS [nm] (PTT subtracted)")
        ax.set_ylabel("count")
        ax.legend()
        fig.savefig(fig_dir / "f43_histogram.png", dpi=130)
        plt.close(fig)

        win = min(60, max(5, len(f43) // 10))
        if len(f43) >= win:
            roll = np.convolve(f43, np.ones(win) / win, mode="valid")
            fig, ax = plt.subplots(figsize=(11, 4))
            ax.plot(hrs[win - 1:], roll, lw=1.2)
            ax.set_xlabel("hours")
            ax.set_ylabel(f"field 43 WFE [nm] ({win * 0.5:.0f} min mean)")
            ax.grid(alpha=0.3)
            fig.savefig(fig_dir / "f43_rolling.png", dpi=130)
            plt.close(fig)

        stats = {
            "n": len(samples), "ok": len(ok), "errors": len(errs),
            "first": float(f43[0]), "last": float(f43[-1]),
            "min": float(f43.min()), "max": float(f43.max()),
            "mean": float(f43.mean()), "std": float(f43.std()),
            "drift": float(f43[-1] - f43[0]), "duration_h": float(hrs[-1]),
            "first2h": first2, "last2h": last2,
            "peak": float(f43[peak_i]), "peak_tn": ok[peak_i]["tn"],
            "t_start": ok[0].get("iso", ""), "t_end": ok[-1].get("iso", ""),
        }
    else:
        stats = {"n": len(samples), "ok": 0, "errors": len(errs)}

    rel_run = run_dir.name
    report = ROOT / "logs" / f"{stamp}_flat_stability_session.md"
    lines = [
        f"# BAX699 flat stability — {stamp}",
        "",
        "| Item | Value |",
        "|---|---|",
        f"| **Run folder** | `logs/{rel_run}/` |",
        f"| **Flat command** | `{cmd_path}` |",
        f"| **Samples** | {stats.get('ok', 0)}/{stats.get('n', 0)} OK"
        f" ({stats.get('errors', 0)} errors) |",
        f"| **Start** | {stats.get('t_start', '—')} |",
        f"| **End** | {stats.get('t_end', '—')} |",
        f"| **Duration** | {stats.get('duration_h', float('nan')):.2f} h |",
        f"| **SHS setup** | `{SHS_SETUP}` |",
        "",
        "## Field 43 — wavefront RMS (PTT subtracted)",
        "",
        "SHSWorks field 43 is the WFE after piston/tip/tilt removal. "
        "Field 42 is the raw wavefront (tip/tilt dominated).",
        "",
    ]
    if ok:
        lines += [
            "| Statistic | [nm] |",
            "|---|---:|",
            f"| First | **{stats['first']:.1f}** |",
            f"| Last | **{stats['last']:.1f}** |",
            f"| Min / max | {stats['min']:.1f} / **{stats['max']:.1f}** |",
            f"| Mean ± std | {stats['mean']:.1f} ± {stats['std']:.1f} |",
            f"| Drift (last − first) | **{stats['drift']:+.1f}** |",
            f"| Mean first ~2 h / last ~2 h | {stats['first2h']:.1f} / {stats['last2h']:.1f} |",
            f"| Peak | {stats['peak']:.1f} at tn `{stats['peak_tn']}` |",
            "",
            "## Plots",
            "",
            "### Live series",
            "",
            f"![WFE vs time]({rel_run}/wfe_vs_time.png)",
            "",
            "### Field 43 (PTT-subtracted WFE) and room temperature",
            "",
            f"![WFE and T]({rel_run}/report_figures/wfe_and_temp.png)",
            "",
            "### Rolling mean",
            "",
            f"![Rolling]({rel_run}/report_figures/f43_rolling.png)",
            "",
            "### Histogram",
            "",
            f"![Histogram]({rel_run}/report_figures/f43_histogram.png)",
            "",
        ]
    lines += [
        "## Raw products",
        "",
        f"- `{rel_run}/samples.jsonl`",
        f"- `{rel_run}/summary.md`",
        f"- `{rel_run}/run.log`",
        f"- `{rel_run}/check.json`",
        "",
    ]
    report.write_text("\n".join(lines), encoding="utf-8")
    if say:
        say(f"wrote {report}")
    return report


class LiveView(threading.Thread):
    """Tk window. If it dies, the acquisition thread keeps going."""

    def __init__(self, png: Path, status: dict, lock: threading.Lock):
        super().__init__(name="flat-stability-view", daemon=True)
        self.png, self.status, self.lock = png, status, lock

    def run(self) -> None:
        try:
            import tkinter as tk
            from PIL import Image, ImageTk
        except Exception as exc:
            print(f"live view unavailable: {exc}", flush=True)
            return
        try:
            root = tk.Tk()
            root.title("BAX699 flat stability")
            text = tk.StringVar()
            tk.Label(root, textvariable=text, font=("Consolas", 14), justify="left").pack(
                anchor="w", padx=8, pady=6)
            panel = tk.Label(root)
            panel.pack()
            photo = {"img": None, "mtime": 0.0}

            def tick():
                with self.lock:
                    snap = dict(self.status)
                text.set(
                    f"sample {snap.get('n', 0)}/{snap.get('n_target', 0)}\n"
                    f"WFE {snap.get('rms', '—')} nm    "
                    f"T {snap.get('temp', '—')} °C    RH {snap.get('hum', '—')} %\n"
                    f"{snap.get('note', '')}"
                )
                try:
                    mtime = self.png.stat().st_mtime
                except OSError:
                    mtime = 0.0
                if mtime and mtime != photo["mtime"]:
                    img = Image.open(self.png).copy()
                    img.thumbnail((960, 780))
                    photo["img"] = ImageTk.PhotoImage(img)
                    photo["mtime"] = mtime
                    panel.configure(image=photo["img"])
                root.after(500, tick)

            root.after(200, tick)
            root.mainloop()
        except Exception:
            print("live view stopped:\n" + traceback.format_exc(), flush=True)


def _thor_brief(ports: list[dict]) -> tuple[str, str]:
    if not ports:
        return "—", "—"
    connected = [p for p in ports if p.get("connected")] or ports
    temps = [p["temp_c"] for p in connected if p["temp_c"] is not None]
    hums = [p["hum_pct"] for p in connected if p["hum_pct"] is not None]
    temp = "—" if not temps else f"{float(np.mean(temps)):.2f}"
    hum = "—" if not hums else f"{float(np.mean(hums)):.1f}"
    return temp, hum


def reflatten(say: Log, cfg: dict) -> Path:
    """kl_flatten_shs.py Resets the DM on exit. Caller must have released it."""
    say("field 43 outside 15-40 nm: running kl_flatten_shs.py")
    env = os.environ.copy()
    env["PYTHONPATH"] = str(ROOT) + os.pathsep + env.get("PYTHONPATH", "")
    env["MPLBACKEND"] = "Agg"
    sdk = str(cfg["devices"]["dm"]["sdk_dir"])
    env["PATH"] = sdk + os.pathsep + env.get("PATH", "")
    proc = subprocess.run(
        [sys.executable, str(ROOT / "scripts" / "kl_flatten_shs.py"),
         "--setup", SHS_SETUP],
        cwd=str(ROOT), env=env, check=False,
    )
    if proc.returncode != 0:
        raise RuntimeError(f"kl_flatten_shs.py exited {proc.returncode}")
    found = sorted(
        list(ROOT.joinpath("data").glob("*/*_kl_flatten/*_flat_cmd.fits"))
        + list(ROOT.joinpath("data").glob("*/*_kl_flatten/flat_cmd.txt")),
        key=lambda p: p.stat().st_mtime,
    )
    if not found:
        raise RuntimeError("kl_flatten_shs.py wrote no flat command file")
    say(f"new flat: {found[-1]}")
    return found[-1]


def _prepare_shs(shs: ShsWorksSensor, setup: str, say: Log) -> None:
    if setup:
        say("SHS load_setup: " + shs._c.load_setup(setup))
        time.sleep(1.0)
    shs._c.set_shs_freerun_state(0)
    time.sleep(0.5)
    say("SHS open_cameras: " + shs._c.open_cameras())
    time.sleep(2.0)
    say("SHS freerun on: " + shs._c.set_shs_freerun_state(1))
    time.sleep(2.0)


def open_bench(cfg: dict, cmd: np.ndarray, say: Log, setup: str = SHS_SETUP):
    alpao = AlpaoDM(dict(cfg["devices"]["dm"]))
    try:
        say("open DM: " + alpao.open())
        alpao.send(cmd)
        shs = ShsWorksSensor(cfg["devices"]["shs"])
        say("open SHS: " + shs.open())
        _prepare_shs(shs, setup, say)
    except Exception:
        try:
            alpao.close()
            say("DM reset after a failed open")
        except Exception as exc:
            say(f"DM close after failed open: {exc}")
        raise
    return alpao, shs


def release(alpao, shs, say: Log) -> None:
    try:
        if shs is not None:
            shs.close()
    except Exception as exc:
        say(f"SHS close: {exc}")
    try:
        if alpao is not None:
            alpao.close()
            say("DM reset and released")
    except Exception as exc:
        say(f"DM close: {exc}")


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--config", default=str(ROOT / "las" / "config" / "lab_config.yaml"))
    ap.add_argument("--flat", default=str(DEFAULT_FLAT), help="97-command file to hold")
    ap.add_argument("--interval", type=float, default=30.0, help="seconds between samples")
    ap.add_argument("--hours", type=float, default=None,
                    help="run length in hours (default 8, or until --until if set)")
    ap.add_argument("--until", default=None,
                    help="local clock end HH:MM or YYYY-MM-DDTHH:MM (e.g. 18:00)")
    ap.add_argument("--auto-release", action="store_true",
                    help="Reset the DM when the series ends (do not wait for STOP)")
    ap.add_argument("--resume", help="existing logs/<run>_flat_stability directory")
    ap.add_argument("--no-window", action="store_true")
    ap.add_argument("--setup", default=SHS_SETUP, help="SHSWorks setup name")
    ap.add_argument("--write-report", action="store_true",
                    help="write session markdown + report figures when the series ends")
    ap.add_argument("--no-reflatten", action="store_true",
                    help="do not run kl_flatten_shs.py if the check is outside 15-40 nm; hold anyway")
    a = ap.parse_args()
    if a.interval <= 0:
        raise SystemExit("--interval must be positive")

    hours = a.hours
    end_wall: dt.datetime | None = None
    if a.until:
        raw = a.until.strip()
        now = _now()
        if "T" in raw or len(raw) > 5:
            end_wall = dt.datetime.fromisoformat(raw)
        else:
            hh, mm = map(int, raw.split(":"))
            end_wall = now.replace(hour=hh, minute=mm, second=0, microsecond=0)
            if end_wall <= now:
                end_wall += dt.timedelta(days=1)
        hours = (end_wall - now).total_seconds() / 3600.0
        if hours <= 0:
            raise SystemExit(f"--until {a.until} is not in the future")
    elif hours is None:
        hours = 8.0

    cfg = yaml.safe_load(open(a.config, encoding="utf-8"))
    n_target = max(1, int(round(hours * 3600.0 / a.interval)))
    resuming = a.resume is not None
    if resuming:
        out = Path(a.resume)
        if not out.is_dir():
            raise SystemExit(f"no such run directory: {out}")
        for name in ("flat_cmd.fits", "flat_cmd.txt"):
            if (out / name).is_file():
                cmd_path = out / name
                break
        else:
            raise SystemExit(f"no flat_cmd.fits or flat_cmd.txt in {out}")
    else:
        t0 = _now(); out = ROOT / cfg["session"]["log_dir"] / f"{t0:%Y%m%d}" / f"{t0:%Y%m%d_%H%M%S}_flat_stability"
        cmd_path = Path(a.flat)
    cmd, _hdr = load_cmd(cmd_path)
    if cmd.size != 97:
        raise SystemExit(f"{cmd_path} has {cmd.size} values, expected 97")

    say = Log()
    say(f"flat_stability command {cmd_path}  interval {a.interval:.0f}s  "
        f"samples {n_target} (~{hours:.2f} h)  resume {resuming}  "
        f"auto_release {a.auto_release}")
    if end_wall is not None:
        say(f"wall-clock end {end_wall:%Y-%m-%d %H:%M} local")
    alpao = shs = None
    release_dm = False
    status = {"n": 0, "n_target": n_target, "rms": "—", "temp": "—", "hum": "—", "note": "starting"}
    lock = threading.Lock()
    try:
        alpao, shs = open_bench(cfg, cmd, say, setup=a.setup)
        check = measure_shs(shs, tries=10, pause=3.0)
        rms = check["field43_rms_nm"]
        say(f"check field 43 WFE (PTT subtracted) {rms:.1f} nm  "
            f"(accept {RMS_MIN_NM:.0f}-{RMS_MAX_NM:.0f})")
        if not resuming and (rms is None or not (RMS_MIN_NM <= rms <= RMS_MAX_NM)):
            if a.no_reflatten:
                say(f"check outside band — holding command anyway (--no-reflatten)")
            else:
                release(alpao, shs, say)
                alpao = shs = None
                gc.collect()
                time.sleep(1.0)
                cmd_path = reflatten(say, cfg)
                cmd, _hdr = load_cmd(cmd_path)
                alpao, shs = open_bench(cfg, cmd, say, setup=a.setup)
                check = measure_shs(shs, tries=10, pause=3.0)
                rms = check["field43_rms_nm"]
                say(f"recheck field 43 WFE {rms:.1f} nm")
                if rms is None or not (RMS_MIN_NM <= rms <= RMS_MAX_NM):
                    raise RuntimeError(f"field 43 still {rms} nm after reflatten; not starting the run")

        flat_name = ("flat_cmd.fits" if cmd_path.suffix.lower() in (".fits", ".fit")
                     else "flat_cmd.txt")
        if not resuming:
            out.mkdir(parents=True)
            shutil.copy2(cmd_path, out / flat_name)
            (out / "check.json").write_text(json.dumps(check, indent=1), encoding="utf-8")
        cmd_note = str(out / flat_name)
        say.attach(out / "run.log")
        say(f"run directory {out}")
        say(f"holding {cmd_path.name}  absmax {np.max(np.abs(cmd)):.4f}")
        if a.auto_release:
            say("auto-release: DM will Reset when the series ends (STOP still works early)")
        else:
            say(f"STOP file releases the DM: {out / 'STOP'}")
        say(f"check field 43 was {rms:.1f} nm")

        samples_path = out / "samples.jsonl"
        plot_path = out / "wfe_vs_time.png"
        samples = load_samples(samples_path)
        if not a.no_window:
            LiveView(plot_path, status, lock).start()

        k0 = len(samples)
        series_t0 = time.monotonic()
        last_summary = 0.0
        k = k0
        finished_ok = False
        while k < n_target:
            if end_wall is not None and _now() >= end_wall:
                say(f"wall-clock end reached ({end_wall:%H:%M})")
                finished_ok = True
                break
            if (out / "STOP").exists():
                say("STOP file found")
                release_dm = True
                break
            wait = series_t0 + (k - k0) * a.interval - time.monotonic()
            while wait > 0:
                if (out / "STOP").exists():
                    say("STOP file found")
                    release_dm = True
                    break
                if end_wall is not None and _now() >= end_wall:
                    break
                time.sleep(min(0.5, wait))
                wait = series_t0 + (k - k0) * a.interval - time.monotonic()
            if release_dm:
                break
            if end_wall is not None and _now() >= end_wall:
                say(f"wall-clock end reached ({end_wall:%H:%M})")
                finished_ok = True
                break
            stamp = _now()
            row = {"tn": stamp.strftime("%Y%m%d_%H%M%S"), "t_unix": stamp.timestamp(),
                   "iso": stamp.isoformat(timespec="seconds")}
            try:
                row.update(measure_shs(shs))
                ports, thor_err = measure_thor()
                row["thor"] = ports
                row["thor_error"] = thor_err
                row["error"] = None
            except Exception as exc:
                row["error"] = f"{type(exc).__name__}: {exc}"
                row.setdefault("thor", [])
                say(f"sample {k + 1} failed: {row['error']}")
            append_sample(samples_path, row)
            samples.append(row)
            k += 1
            rms_s = "—" if row.get("field43_rms_nm") is None else f"{row['field43_rms_nm']:.1f}"
            temp_s, hum_s = _thor_brief(row.get("thor") or [])
            say(f"sample {k}/{n_target} tn {row['tn']}  field43 {rms_s} nm  "
                f"T {temp_s} °C  RH {hum_s} %  {row.get('error') or row.get('thor_error') or ''}")
            try:
                write_plot(samples, plot_path)
            except Exception as exc:
                say(f"plot failed: {exc}")
            if time.monotonic() - last_summary > 3600 or k == k0 + 1 or k == n_target:
                write_summary(samples, out / "summary.md", cmd_note)
                last_summary = time.monotonic()
            note = "running"
            if k >= n_target:
                note = ("run complete — releasing DM" if a.auto_release
                        else "run complete — create STOP to release the DM")
            with lock:
                status.update(n=k, rms=rms_s, temp=temp_s, hum=hum_s, note=note)
        else:
            finished_ok = True

        write_summary(samples, out / "summary.md", cmd_note)
        if finished_ok and not release_dm:
            if a.auto_release:
                say(f"series complete: {k} samples — auto-releasing DM")
                release_dm = True
            else:
                say(f"series complete: {k} samples. Create {out / 'STOP'} to reset the DM.")
                while not (out / "STOP").exists():
                    time.sleep(0.5)
                say("STOP file found")
                release_dm = True
        elif release_dm and a.auto_release is False:
            pass
        if a.write_report and samples:
            try:
                report_path = write_session_report(out, samples, cmd_path, say)
                say(f"session report: {report_path}")
            except Exception as exc:
                say(f"session report failed: {exc}")
    except KeyboardInterrupt:
        say("Ctrl+C")
        release_dm = True
    except Exception as exc:
        say(f"ABORTED: {type(exc).__name__}: {exc}")
        release_dm = True
        raise
    finally:
        if release_dm:
            release(alpao, shs, say)
        say.close()


if __name__ == "__main__":
    main()
