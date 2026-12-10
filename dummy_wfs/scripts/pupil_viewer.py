# -*- coding: utf-8 -*-
"""Dummy LOR, live viewer for the mechanical centring of the pupil on the REF WFS (PSM left where it is, e.g. at
mid-range): where is the pupil on the camera and how far is it from the target.

usage: python dummy_wfs/scripts/pupil_viewer.py [--target-px 2256,2256] [--tol 0.5] [--exposure-us 75]
                                                [--pixel-format Mono8] [--note TEXT] [--simulate] [--once]

Camera: the whole sensor of the REF WFS Alvium (the pupil may be anywhere while the mirrors are turned), Mono8 at the
minimum exposure (74.7 us on 4 Dec 2026; Mono12 on the whole sensor reads back 146.9 us and saturates, log 20261210
section 6.2); every setting is read back and shown. Nothing else is moved: only the camera is opened.
Per frame (lor_mait.dummy_wfs.shs.analyse): spots, lattice, pupil centre = flux-weighted centroid of the spots (px),
number of spots, spot pitch. Shown:
  left   the frame (square-root stretch), the target (cross, circle = --tol in lenslets), the detected spots (cyan),
         the flux-weighted pupil centre (dot) and the outline of the detected spots (orange circle fitted to the
         outermost spot of each row and column, and its centre). Until 10 Dec 12:55 the dashed circle was the equivalent
         radius of the spots above 10 % of the brightest, drawn around the flux-weighted centre (user remark: spots
         outside it). The HeNe illumination is Gaussian (no stop): the outline is where the spots fall below the
         detection threshold, and its centre differs from the flux-weighted one when the beam is asymmetric;
  right  the offset pupil - target in lenslets and um at the lenslet array (camera x, y), the trail of the last
         readings with the tolerance circle, and the cell position (fractional, 0.5 0.5 = on a lenslet corner: the
         PSM loop does this part afterwards).
Pupil centre (--centre, default tophat): the user's convention (10 Dec 2026): low threshold = 3 x the frame-edge
level (a black level is set on the camera for this: --black-level, restored at the end), high threshold clipping the
core so that the Gaussian beam becomes a top hat (function tophat); also shown: the flux-weighted centre (until 10 Dec
13:00 the only one) and the outline of the detected spots.
Target: --target-px, default the centre of the sensor (2256, 2256): where the REF WFS axis falls on the camera is not
measured; the provisional choice is the sensor centre (log 20261210 section 7). Frames with the light blocked are
skipped (orange). Run folder data/YYYYMMDD/YYYYMMDD_HHMMSS_pupil_viewer/ (run.log: one line per reading; frame
at start and at close). --once: one frame, PNG, exit (test).
"""
from __future__ import annotations

import argparse
import datetime as dt
import sys
from pathlib import Path

import numpy as np
import yaml

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
from lor_mait.dummy_wfs import board_setup as BS  # noqa: E402
from lor_mait.dummy_wfs.shs import LensletArray, analyse  # noqa: E402
from lor_mait.paths import dummy_config, run_dir  # noqa: E402

SENSOR = 4512
HOT_PIXEL = (811, 2711)        # x, y on the whole sensor (dummy_wfs/CLAUDE.md)


class SimCamera:
    """--simulate: the pupil drifts slowly around the sensor centre."""

    def __init__(self):
        self.k = 0

    def grab(self):
        from lor_mait.dummy_wfs.shs import synthetic_frame
        self.k += 1
        sh = (300 * np.cos(self.k / 15), 200 * np.sin(self.k / 11))
        return synthetic_frame(pupil=(0.3, -0.2), shift_px=sh, n=15, shape=(SENSOR, SENSOR), peak=180)

    def close(self):
        pass


def outline(r: dict):
    """Circle fitted to the outermost detected spot of each lattice row and column: (centre px, radius px). With the
    Gaussian HeNe beam (no stop) this is where the spots fall below the detection threshold (log 20261210 section 7)."""
    xy, ij = r["spots"][:, :2], r["ij"]
    edge = []
    for k in (0, 1):
        for v in np.unique(ij[:, k]):
            m = ij[:, k] == v
            o = ij[m, 1 - k]
            edge += [xy[m][np.argmin(o)], xy[m][np.argmax(o)]]
    edge = np.unique(np.array(edge), axis=0)
    M = np.column_stack([2 * edge, np.ones(len(edge))])
    sol, *_ = np.linalg.lstsq(M, (edge ** 2).sum(1), rcond=None)
    return sol[:2], float(np.sqrt(sol[2] + (sol[:2] ** 2).sum()))


def tophat(img: np.ndarray, r: dict, low_factor: float = 3.0, high_frac: float = 0.25, edge_px: int = 50) -> dict:
    """Pupil by two thresholds on the subapertures (user convention, 10 Dec 2026): every lattice cell (one pitch around
    the spot position, the lattice extended over the frame) gets its smoothed peak (3 x 3 mean, maximum in the cell);
    edge level = mean of the strips of edge_px along the four frame edges (needs a black level > 0 on the camera);
    low = low_factor x edge level; high = edge + high_frac x (brightest cell - edge). Weight = (cell - low) / (high -
    low) clipped to [0, 1]: 0 outside the pupil, 1 in its core (the Gaussian beam becomes a top hat, the apodization is
    removed). Centre = weighted mean of the cell centres."""
    from scipy import ndimage
    img = np.array(img, float)
    if img.shape == (SENSOR, SENSOR):
        img[HOT_PIXEL[1], HOT_PIXEL[0]] = np.median(img[HOT_PIXEL[1] - 2:HOT_PIXEL[1] + 3, HOT_PIXEL[0] - 2:HOT_PIXEL[0] + 3])
    sm = ndimage.uniform_filter(img, 3)
    w_ = edge_px
    e = np.concatenate([img[:w_].ravel(), img[-w_:].ravel(), img[:, :w_].ravel(), img[:, -w_:].ravel()])
    edge = float(e.mean())
    A = r["A"]; ij = r["ij"]; x0 = (r["spots"][:, :2] - ij @ A.T).mean(0); P = r["pitch_px"]; h = int(P // 2)
    cells = []
    for i in range(-20, 21):
        for j in range(-20, 21):
            c = x0 + A @ np.array([i, j]); x, y = int(round(c[0])), int(round(c[1]))
            if h <= x < img.shape[1] - h and h <= y < img.shape[0] - h:
                cells.append((c[0], c[1], float(sm[y - h:y + h, x - h:x + h].max())))
    cells = np.array(cells)
    low = low_factor * edge
    high = edge + high_frac * (cells[:, 2].max() - edge)
    w = np.clip((cells[:, 2] - low) / max(high - low, 1e-9), 0, 1)
    c = (w[:, None] * cells[:, :2]).sum(0) / w.sum()
    return {"centre_px": c, "cells": cells, "w": w, "edge": edge, "low": low, "high": high,
            "n_pupil": int((w > 0).sum()), "n_full": int((w >= 1).sum())}


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--target-px", default=f"{SENSOR // 2},{SENSOR // 2}")
    ap.add_argument("--tol", type=float, default=0.5, help="lenslets")
    ap.add_argument("--exposure-us", type=float, default=75.0)
    ap.add_argument("--pixel-format", default="Mono8")
    ap.add_argument("--black-level", type=float, default=64.0, help="camera BlackLevel (12-bit DN; Mono8 edge about 4 DN)")
    ap.add_argument("--low-factor", type=float, default=3.0, help="low threshold = this x the frame-edge level")
    ap.add_argument("--high-frac", type=float, default=0.25, help="high threshold, fraction of the brightest cell above the edge")
    ap.add_argument("--centre", choices=["tophat", "flux"], default="tophat", help="centre used for the offset")
    ap.add_argument("--note", default="")
    ap.add_argument("--simulate", action="store_true")
    ap.add_argument("--once", action="store_true")
    ap.add_argument("--config", default=str(dummy_config()))
    a = ap.parse_args(argv)
    if (ROOT / ".claude" / "OFFLINE").exists() and not a.simulate:
        raise SystemExit("OFFLINE mode: no bench (use --simulate)")
    import matplotlib
    if a.once:
        matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    cfg = yaml.safe_load(Path(a.config).read_text(encoding="utf-8"))
    out = run_dir("pupil_viewer_sim" if a.simulate else "pupil_viewer", cfg)
    tgt = np.array([float(v) for v in a.target_px.split(",")])
    L = LensletArray()

    def log(*x):
        t = f"{dt.datetime.now():%H:%M:%S}  " + " ".join(str(v) for v in x)
        print(t, flush=True)
        with open(out / "run.log", "a", encoding="utf-8") as fh:
            fh.write(t + "\n")

    if a.simulate:
        cam = SimCamera(); rb = {"simulated": True, "pixel_format": "Mono8", "exposure_us": 75.0}; fs = 255.0
    else:
        from lor_mait.dummy_wfs.alvium import ref_wfs_camera
        cam = ref_wfs_camera(cfg, pixel_format=None, exposure_us=None); cam.open()
        rb = BS.apply_camera_setup(cam, {"pixel_format": a.pixel_format, "exposure_us": a.exposure_us, "gain_db": 0.0,
                                         "roi": None})["read_back"]
        fs = BS.full_scale(rb["pixel_format"])
        bl_feature = cam.feature("BlackLevel"); bl_orig = bl_feature.get()
        bl_feature.set(a.black_level); rb["black_level"] = bl_feature.get(); rb["black_level_before"] = bl_orig
    log("pupil viewer | camera read back", rb, "| target px", tgt.tolist(), "| tol", a.tol, "lenslet |", a.note)
    log("columns: offset pupil - target (lenslet, camera x y) | pupil centre (px) | cell position | spots | peak/FS")

    def save_fits(name, img):
        from astropy.io import fits
        h = fits.Header(); h["BENCH"] = "Dummy LOR"; h["EXPTIME"] = rb.get("exposure_us", 0) * 1e-6
        h["DATE-OBS"] = dt.datetime.now().isoformat(timespec="seconds")
        fits.PrimaryHDU(np.asarray(img).astype("uint16"), h).writeto(out / name, overwrite=True)

    fig = plt.figure(figsize=(14, 7))
    try:
        fig.canvas.manager.set_window_title("Pupil viewer (Dummy LOR REF WFS)")
    except Exception:  # noqa: BLE001
        pass
    gs = fig.add_gridspec(2, 2, width_ratios=[1.25, 1])
    a0 = fig.add_subplot(gs[:, 0]); a1 = fig.add_subplot(gs[0, 1]); a2 = fig.add_subplot(gs[1, 1])
    closed = []
    fig.canvas.mpl_connect("close_event", lambda e: closed.append(1))
    trail = []; k = 0; img = None
    pitch_um = L.pitch_mm * 1e3
    try:
        while not closed:
            img = np.asarray(cam.grab(), float)
            if k == 0:
                save_fits("frame_start.fits", img)
            r = None; why = ""
            peak = float(np.partition(img.ravel(), -2)[-2] / fs)       # second largest: the hot pixel excluded
            if np.percentile(img, 99.99) - np.median(img) < 0.05 * fs:
                why = "no light (blocked?)"
            else:
                try:
                    r = analyse(img, fs)
                    if not 9 <= r["n_spots"] <= 400:
                        why = f"{r['n_spots']} spots"; r = None
                except Exception as e:  # noqa: BLE001
                    why = f"{type(e).__name__}: {e}"[:80]
            for ax in (a0, a1, a2):
                ax.cla()
            b = 8
            small = img[::b, ::b]
            a0.imshow(np.sqrt(np.clip(small - np.median(small), 0, None)), cmap="gray", origin="upper",
                      extent=(0, img.shape[1], img.shape[0], 0))
            th = np.linspace(0, 2 * np.pi, 200)
            p_px = L.pitch_px
            a0.plot(tgt[0], tgt[1], "+", color="tab:green", ms=30, mew=2)
            a0.plot(tgt[0] + a.tol * p_px * np.cos(th), tgt[1] + a.tol * p_px * np.sin(th), color="tab:green", lw=1.5)
            if r is not None:
                P = r["pitch_px"]
                pf = np.array(r["pupil_px"]); tp = tophat(img, r, a.low_factor, a.high_frac)
                pt = tp["centre_px"]; ft = (pf - tgt) / P; tt = (pt - tgt) / P
                pc = pt if a.centre == "tophat" else pf
                off = (pc - tgt) / P                                     # lenslets
                ok = float(np.hypot(*off)) < a.tol
                cg, rad_px = outline(r)
                og = (cg - tgt) / P
                col = "tab:green" if ok else "tab:red"
                cl = tp["cells"]; m = tp["w"] > 0
                a0.scatter(cl[m, 0], cl[m, 1], c=tp["w"][m], cmap="summer_r", vmin=0, vmax=1, marker="s", s=28,
                           alpha=0.45)
                a0.plot(r["spots"][:, 0], r["spots"][:, 1], "o", mfc="none", mec="tab:cyan", ms=3, mew=0.6)
                a0.plot(pf[0], pf[1], "x", color="tab:red", ms=10, mew=2)
                a0.plot(pc[0], pc[1], "o", color=col, ms=12)
                a0.plot(cg[0], cg[1], "+", color="tab:orange", ms=14, mew=2)
                a0.plot(cg[0] + rad_px * np.cos(th), cg[1] + rad_px * np.sin(th), color="tab:orange", lw=1, ls="--")
                a0.annotate("", xy=tgt, xytext=pc, arrowprops=dict(arrowstyle="->", color=col, lw=2))
                trail.append(off)
                fr = r["pupil_frac"]
                log(f"{k:4d}  offset {off[0]:+7.3f} {off[1]:+7.3f} lenslet ({a.centre})  tophat {tt[0]:+7.3f} {tt[1]:+7.3f}  "
                    f"flux {ft[0]:+7.3f} {ft[1]:+7.3f}  outline {og[0]:+7.3f} {og[1]:+7.3f}  cells {tp['n_pupil']} ({tp['n_full']} full) "
                    f"edge {tp['edge']:.2f} low {tp['low']:.2f} high {tp['high']:.1f} DN  pupil ({pc[0]:7.1f}, {pc[1]:7.1f}) px  cell "
                    f"({fr[0]:.2f}, {fr[1]:.2f})  spots {r['n_spots']}  peak {peak:.2f}" + ("  OK" if ok else ""))
                a1.axis("off")
                a1.text(0.0, 0.95, "move the pupil by (camera x, y):", fontsize=13, va="top")
                a1.text(0.0, 0.78, f"{-off[0]:+.2f}  {-off[1]:+.2f}  lenslet", fontsize=26, va="top", color=col,
                        weight="bold")
                a1.text(0.0, 0.55, f"= {-off[0] * pitch_um:+.0f}  {-off[1] * pitch_um:+.0f} um at the lenslet array"
                        f"   |offset| {np.hypot(*off):.2f} lenslet" + ("   OK" if ok else ""), fontsize=12, va="top")
                a1.text(0.0, 0.44, f"centre used: {a.centre}. Offsets (lenslet):\n top hat {tt[0]:+.2f} {tt[1]:+.2f} (dot, "
                        f"squares)  flux-weighted {ft[0]:+.2f} {ft[1]:+.2f} (red x)  outline {og[0]:+.2f} {og[1]:+.2f}"
                        f"\n top hat: {tp['n_pupil']} subap. ({tp['n_full']} at high); edge {tp['edge']:.2f}, low "
                        f"{tp['low']:.2f}, high {tp['high']:.1f} DN", fontsize=10, va="top")
                a1.text(0.0, 0.24, f"cell position ({fr[0]:.2f}, {fr[1]:.2f})  (0.5, 0.5 = lenslet corner: PSM loop "
                        "afterwards)", fontsize=11, va="top")
                a1.text(0.0, 0.14, f"spots {r['n_spots']}, lit {r['n_lit']}, pitch {P:.2f} px, brightest {peak:.2f} of "
                        f"full scale", fontsize=11, va="top")
                a1.text(0.0, 0.02, f"camera {rb.get('pixel_format')} {rb.get('exposure_us', 0):.1f} us, black level "
                        f"{rb.get('black_level', '-')}, whole sensor",
                        fontsize=10, va="top", color="0.4")
            else:
                log(f"{k:4d}  skipped: {why}")
                a1.axis("off")
                a1.text(0.0, 0.8, f"reading skipped: {why}", fontsize=16, color="tab:orange", va="top")
            tr = np.array(trail[-200:]) if trail else np.zeros((0, 2))
            a2.fill(a.tol * np.cos(th), a.tol * np.sin(th), color="tab:green", alpha=0.15)
            a2.axhline(0, color="0.6", lw=0.8); a2.axvline(0, color="0.6", lw=0.8)
            if len(tr):
                a2.plot(tr[:, 0], tr[:, 1], "-", color="0.7", lw=1)
                a2.scatter(tr[:, 0], tr[:, 1], c=np.arange(len(tr)), cmap="viridis", s=12)
                a2.plot(tr[-1, 0], tr[-1, 1], "o", ms=12, color="tab:green" if np.hypot(*tr[-1]) < a.tol else "tab:red")
                lim = max(2.0, 1.15 * np.abs(tr).max())
            else:
                lim = 2.0
            a2.set_xlim(-lim, lim); a2.set_ylim(lim, -lim); a2.set_aspect("equal")
            a2.set_xlabel("offset along camera x (lenslet)"); a2.set_ylabel("offset along camera y (lenslet)")
            a2.set_title("pupil - target, last readings (older dark, newer yellow)", fontsize=10); a2.grid(alpha=0.3)
            a0.set_title("REF WFS whole sensor (sqrt). Green: target, tolerance; dot: pupil centre;\nsquares: top-hat "
                         "pupil; red x: flux-weighted; orange: outline of the spots", fontsize=9)
            a0.set_xlabel("camera x (px)"); a0.set_ylabel("camera y (px)")
            fig.suptitle(f"Dummy LOR, {dt.date.today():%d %b %Y}, HeNe, PSM untouched: pupil centring on the REF WFS"
                         f" (live, {dt.datetime.now():%H:%M:%S})", fontsize=12)
            fig.tight_layout()
            k += 1
            if a.once:
                fig.savefig(out / "pupil_viewer_once.png", dpi=90); break
            plt.pause(0.3)
    finally:
        if img is not None:
            save_fits("frame_end.fits", img)
        fig.savefig(out / "pupil_viewer_last.png", dpi=90)
        if not a.simulate:
            try:
                bl_feature.set(bl_orig); log("black level restored to", bl_feature.get())
            except Exception as e:  # noqa: BLE001
                log("black level NOT restored:", e)
        cam.close()
        log("closed ->", out)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
