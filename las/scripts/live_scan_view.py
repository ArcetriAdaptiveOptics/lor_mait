"""Live view of a bench scan in its own process (the acquisition loop keeps its thread busy, so a figure drawn there
does not respond; user request, 3 Nov 2026).

The scan writes one JSON object per point to <run>/live.jsonl and the current spot to <run>/live_spot.npy; this
viewer re-reads them every `--period` s with a matplotlib timer, so its window stays responsive (move, zoom).
Panels: current spot (log), rms widths sx / sy / quadrature vs x, sharpness S vs x. Keys in each JSON row:
x_mm, sx_px, sy_px, S (any missing key is skipped); a row {"phase": "..."} starts a new curve (e.g. coarse / fine).

usage: python scripts/live_scan_view.py RUN_FOLDER [--period 0.5] [--title TEXT]
Started by data/20261103/baseline/baseline.py; can also be opened by hand on a running or finished run.
"""
import argparse
import json
from pathlib import Path

import matplotlib.pyplot as plt
import numpy as np


def read_rows(path):
    phases, cur = {}, "scan"
    try:
        lines = path.read_text(encoding="utf-8").splitlines()
    except FileNotFoundError:
        return phases
    for ln in lines:
        try:
            r = json.loads(ln)
        except ValueError:
            continue                                   # line being written
        if "phase" in r:
            cur = r["phase"]; phases.setdefault(cur, []); continue
        phases.setdefault(cur, []).append(r)
    return phases


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("run"); ap.add_argument("--period", type=float, default=0.5); ap.add_argument("--title", default="")
    a = ap.parse_args()
    run = Path(a.run); jl, sp = run / "live.jsonl", run / "live_spot.npy"
    fig, ax = plt.subplots(1, 3, figsize=(14, 4.3))
    title = a.title or f"live scan: {run.name}"
    fig.suptitle(title); fig.canvas.manager.set_window_title(title)
    state = {"n": -1, "mt": 0.0}

    def tick():
        phases = read_rows(jl); n = sum(len(v) for v in phases.values())
        mt = sp.stat().st_mtime if sp.exists() else 0.0
        if n == state["n"] and mt == state["mt"]:
            return
        state.update(n=n, mt=mt)
        for x in ax:
            x.cla()
        if sp.exists():
            try:
                img = np.load(sp)
                b = np.median(np.r_[img[:8].ravel(), img[-8:].ravel()])
                ax[0].imshow(np.log10(np.clip(img - b, 1, None)), cmap="magma")
            except Exception:
                pass
        last = None
        for k, rows in phases.items():
            rows = [r for r in rows if "x_mm" in r]
            if not rows:
                continue
            last = rows[-1]; x = [r["x_mm"] for r in rows]
            if all("sx_px" in r and "sy_px" in r for r in rows):
                ax[1].plot(x, [r["sx_px"] for r in rows], "o-", label=f"sx {k}")
                ax[1].plot(x, [r["sy_px"] for r in rows], "s-", label=f"sy {k}")
                ax[1].plot(x, [np.hypot(r["sx_px"], r["sy_px"]) for r in rows], "k.-", lw=0.8, label=f"quadrature {k}")
            if all("S" in r for r in rows):
                ax[2].plot(x, [r["S"] for r in rows], "o-", label=k)
        ax[0].set_title(f"spot at x {last['x_mm']:.3f} mm (log)" if last else "waiting for data ...")
        ax[1].set_xlabel("stage x [mm]"); ax[1].set_ylabel("rms width [px]"); ax[1].grid(alpha=.3)
        ax[2].set_xlabel("stage x [mm]"); ax[2].set_ylabel("sharpness S"); ax[2].grid(alpha=.3)
        if phases:
            ax[1].legend(fontsize=7); ax[2].legend(fontsize=7)
        fig.tight_layout(); fig.canvas.draw_idle()

    timer = fig.canvas.new_timer(interval=int(a.period * 1000)); timer.add_callback(tick); timer.start()
    tick(); plt.show()


if __name__ == "__main__":
    main()
