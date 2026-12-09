# -*- coding: utf-8 -*-
"""Dummy LOR, live plot of a running fco_axis_check (reads its run.log only; no hardware).

usage: python dummy_wfs/scripts/fco_axis_plot.py [run folder]   (default: follows the newest data/YYYYMMDD/*_fco_axis_check/)

Left: FCO axis tilt along camera x and y (deg), the trail of the readings and the latest one (large dot); the circle is
the target 0.1 deg (0.5 um of spot shift per mm of FCO). Top right: total spot shift per mm of FCO vs time. Bottom
right: movement of the spot centroid at the first FCO position (px; the beam moving while adjusting). Refresh every
2 s; closing the window saves fco_axis_plot.png in the run folder.
"""
from __future__ import annotations

import re
import sys
from pathlib import Path

import matplotlib.pyplot as plt
import numpy as np

ROOT = Path(__file__).resolve().parents[2]
RX = re.compile(r"^(\d\d):(\d\d):(\d\d)\s+\d+\s+shift\s+([+-]?[\d.]+)\s+([+-]?[\d.]+) um/mm.*?tilt\s+([+-]?[\d.]+)\s+"
                r"([+-]?[\d.]+) deg\s+centroid \(\s*([\d.]+),\s*([\d.]+)\)")


def newest_run() -> Path:
    runs = sorted(ROOT.glob("data/*/*_fco_axis_check"))
    if not runs:
        raise SystemExit("no fco_axis_check run folder found")
    return runs[-1]


LAST = {"skipped": ""}


def read(run: Path) -> np.ndarray:
    rows = []
    f = run / "run.log"
    if f.exists():
        for line in f.read_text(encoding="utf-8", errors="replace").splitlines():
            if " skipped: " in line:
                LAST["skipped"] = line[:8] + " " + line.split(" skipped: ")[1][:70]
            elif RX.match(line):
                LAST["skipped"] = ""
            m = RX.match(line)
            if m:
                g = [float(v) for v in m.groups()]
                rows.append([g[0] * 3600 + g[1] * 60 + g[2]] + g[3:])
    return np.array(rows) if rows else np.zeros((0, 7))


def main() -> int:
    follow = len(sys.argv) < 2                      # no argument: always the newest run (restarts included)
    run = Path(sys.argv[1]) if not follow else newest_run()
    day = run.name[:8]
    date = f"{int(day[6:])} {['Jan','Feb','Mar','Apr','May','Jun','Jul','Aug','Sep','Oct','Nov','Dec'][int(day[4:6]) - 1]} {day[:4]}"
    plt.ion()
    fig = plt.figure(figsize=(13, 6.5))
    gs = fig.add_gridspec(2, 2, width_ratios=[1, 1.3])
    a0 = fig.add_subplot(gs[:, 0]); a1 = fig.add_subplot(gs[0, 1]); a2 = fig.add_subplot(gs[1, 1], sharex=a1)
    fig.suptitle(f"Dummy LOR, {date}, HeNe: FCO axis tilt vs the beam, live (REF WFS spots, FCO 1.9 <-> 13.9 mm)\n"
                 f"run {run.name}", fontsize=11)
    try:
        fig.canvas.manager.set_window_title("FCO axis check (Dummy LOR)")
    except Exception:  # noqa: BLE001
        pass
    closed = []
    fig.canvas.mpl_connect("close_event", lambda e: closed.append(1))
    while not closed:
        if follow:
            run = newest_run()
        d = read(run)
        fig.suptitle(f"Dummy LOR, {date}, HeNe: FCO axis tilt vs the beam, live (REF WFS spots, FCO 1.9 <-> 13.9 mm)\n"
                     f"run {run.name}", fontsize=11)
        for ax in (a0, a1, a2):
            ax.cla()
        th = np.linspace(0, 2 * np.pi, 200)
        a0.fill(0.1 * np.cos(th), 0.1 * np.sin(th), color="tab:green", alpha=0.2, label="target < 0.1 deg")
        a0.axhline(0, color="0.6", lw=0.8); a0.axvline(0, color="0.6", lw=0.8)
        if len(d):
            t = (d[:, 0] - d[0, 0]) / 60.0
            ax_, ay_ = d[:, 3], d[:, 4]
            a0.plot(ax_, ay_, "-", color="0.7", lw=1)
            a0.scatter(ax_, ay_, c=t, cmap="viridis", s=18, zorder=3)
            ok = np.hypot(d[-1, 1], d[-1, 2]) < 0.5
            a0.plot(ax_[-1], ay_[-1], "o", ms=16, color="tab:green" if ok else "tab:red", zorder=4,
                    label=f"now: x {ax_[-1]:+.3f}, y {ay_[-1]:+.3f} deg")
            lim = max(1.0, 1.15 * np.abs(np.r_[ax_, ay_]).max())
            a0.set_xlim(-lim, lim); a0.set_ylim(-lim, lim)
            tot = np.hypot(d[:, 1], d[:, 2])
            a1.plot(t, tot, ".-", color="tab:blue")
            a1.axhline(0.5, color="tab:green", ls="--", label="target 0.5 um/mm")
            sk = LAST["skipped"]
            a1.set_title((f"last reading SKIPPED ({sk})" if sk else
                          f"total spot shift per mm of FCO: now {tot[-1]:.2f} um/mm" + ("  OK" if ok else "")),
                         fontsize=10, color="tab:orange" if sk else "tab:green" if ok else "black")
            a1.set_ylim(0, max(1.0, 1.1 * tot.max()))
            a2.plot(t, d[:, 5] - d[0, 5], ".-", label="camera x")
            a2.plot(t, d[:, 6] - d[0, 6], ".-", label="camera y")
            a2.set_title("spot centroid at FCO 1.9 mm, change since the start (px; beam moving while adjusting)",
                         fontsize=10)
        else:
            a0.text(0, 0.5, "waiting for the first reading...", ha="center")
        a0.set_aspect("equal"); a0.set_xlabel("axis tilt along camera x (deg)"); a0.set_ylabel("axis tilt along camera y (deg)")
        a0.set_title("FCO axis tilt (dots: older = dark, newer = yellow)", fontsize=10); a0.legend(loc="upper right", fontsize=8)
        a1.set_ylabel("um of spot shift per mm of FCO"); a1.legend(fontsize=8); a1.grid(alpha=0.3)
        a2.set_xlabel("minutes since the first reading"); a2.set_ylabel("px"); a2.legend(fontsize=8); a2.grid(alpha=0.3)
        fig.tight_layout()
        fig.canvas.draw_idle()
        plt.pause(2.0)
    plt.ioff()
    fig.savefig(run / "fco_axis_plot.png", dpi=110)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
