# -*- coding: utf-8 -*-
"""Effect of decentring the SHS + f=50 mm lens assembly on the measured Zernikes.

usage: python scripts/shs_decenter_scan.py RUN_DIR --pos "x,y" [--n 20] [--note text]
       python scripts/shs_decenter_scan.py RUN_DIR --fit

--pos  measures N times at the current position (mount reading in mm, "?" if unknown)
       and appends one row to RUN_DIR/scan.jsonl.
--fit  fits each Zernike against the decentre seen by the SHS itself (centre of the
       Zernike fit on the sensor, mm) and against the measured tilt, and prints the
       change of Z4..Z11 per mm and the value extrapolated to the first position.
"""

from __future__ import annotations

import argparse
import datetime as dt
import json
import time
from pathlib import Path

import numpy as np
import yaml

from relay_align.lab.devices import ShsWorksSensor

ROOT = Path(__file__).resolve().parents[2]  # repo root (script moved to las/scripts/ on 4 Dec 2026)
TERMS = ["Z4", "Z5", "Z6", "Z7", "Z8", "Z11"]


def measure(cfg: dict, n: int) -> dict:
    s = ShsWorksSensor(cfg)
    s.open()
    try:
        zs = []
        for _ in range(n):
            zs.append(s.zernikes_nm())
        fit = {k: s._c.get_pf_item_value(i) for k, i in
               (("diameter_mm", 266), ("x_center_mm", 267), ("y_center_mm", 268))}
    finally:
        s.close()
    keys = sorted(zs[0], key=lambda k: int(k[1:]))
    z = np.array([[d[k] for k in keys] for d in zs])
    return {"zernike_nm": dict(zip(keys, z.mean(0))),
            "zernike_sem_nm": dict(zip(keys, z.std(0) / np.sqrt(n))), "n": n, **fit}


def fit(rows: list[dict]) -> None:
    x = np.array([r["x_center_mm"] for r in rows])
    y = np.array([r["y_center_mm"] for r in rows])
    dx, dy = x - x[0], y - y[0]
    print(f"{len(rows)} positions; beam centre on the SHS moved by "
          f"x {dx.min():+.3f}..{dx.max():+.3f} mm, y {dy.min():+.3f}..{dy.max():+.3f} mm")
    print("\npos  note                 dx[mm]  dy[mm]   " + "  ".join(f"{t:>7s}" for t in TERMS))
    for r, a, b in zip(rows, dx, dy):
        print(f"{r['pos']:>4s} {r['note'][:20]:20s} {a:+7.3f} {b:+7.3f}   "
              + "  ".join(f"{r['zernike_nm'][t]:7.1f}" for t in TERMS))
    # linear model z = c0 + cx dx + cy dy (+ quadratic if enough points)
    quad = len(rows) >= 7
    cols = [np.ones_like(dx), dx, dy] + ([dx ** 2, dy ** 2, dx * dy] if quad else [])
    A = np.column_stack(cols)
    print(f"\nfit {'with' if quad else 'without'} quadratic terms; slopes in nm per mm of decentre")
    print(f"{'term':5s} {'at pos 0':>9s} {'d/dx':>8s} {'d/dy':>8s}"
          + ("   d2/dx2  d2/dy2  d2/dxdy" if quad else "") + "   resid rms   noise(sem)")
    for t in TERMS:
        zt = np.array([r["zernike_nm"][t] for r in rows])
        sem = np.mean([r["zernike_sem_nm"][t] for r in rows])
        c, *_ = np.linalg.lstsq(A, zt, rcond=None)
        res = zt - A @ c
        q = "  ".join(f"{v:7.1f}" for v in c[3:]) if quad else ""
        print(f"{t:5s} {c[0]:9.1f} {c[1]:8.1f} {c[2]:8.1f}   {q}   {np.sqrt(np.mean(res ** 2)):9.1f}"
              f"   {sem:9.1f}")
    first, last = rows[0], rows[-1]
    if first.get("pos") == last.get("pos") and len(rows) > 1:
        print("\nrepeatability (first vs last row, same position): "
              + ", ".join(f"{t} {last['zernike_nm'][t] - first['zernike_nm'][t]:+.1f}" for t in TERMS)
              + " nm")


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("run_dir")
    ap.add_argument("--pos", help='mount reading "x,y" in mm, or a label')
    ap.add_argument("--note", default="")
    ap.add_argument("--n", type=int, default=20)
    ap.add_argument("--fit", action="store_true")
    ap.add_argument("--config", default=str(ROOT / "las" / "config" / "lab_config.yaml"))
    a = ap.parse_args()
    run = Path(a.run_dir)
    run.mkdir(parents=True, exist_ok=True)
    log = run / "scan.jsonl"
    if a.pos:
        cfg = yaml.safe_load(open(a.config, encoding="utf-8"))["devices"]["shs"]
        t0 = time.perf_counter()
        r = {"time": dt.datetime.now().isoformat(timespec="seconds"), "pos": a.pos,
             "note": a.note, **measure(cfg, a.n)}
        with open(log, "a", encoding="utf-8") as f:
            f.write(json.dumps(r, default=float) + "\n")
        print(f"pos {a.pos}: centre ({r['x_center_mm']:.3f}, {r['y_center_mm']:.3f}) mm, "
              + ", ".join(f"{t} {r['zernike_nm'][t]:.1f}±{r['zernike_sem_nm'][t]:.1f}" for t in TERMS)
              + f" nm  [{time.perf_counter() - t0:.0f} s]")
    if a.fit or not a.pos:
        rows = [json.loads(line) for line in open(log, encoding="utf-8")]
        fit(rows)


if __name__ == "__main__":
    main()
