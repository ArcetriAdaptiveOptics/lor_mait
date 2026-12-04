# -*- coding: utf-8 -*-
"""Snapshot of the bench state for the alignment report (read-only measurements).

usage: python scripts/bench_snapshot.py [--n 10] [--no-cam] [--no-shs]
                                        [--config lab/lab_config.yaml] [--label text]

Camera 1: exposure set for a 0.4-0.8 peak, N frames -> spot centroid, FWHM, jitter.
SHS: N grab+evaluation -> Noll RMS Zernikes (mean, std), wave-front and pupil statistics.
Everything is written to logs/<date_time>_snapshot/ (snapshot.json, .npy, .png).
"""

from __future__ import annotations

import argparse
import datetime as dt
import json
import time
from pathlib import Path

import numpy as np
import yaml

from relay_align.lab import analysis as an
from relay_align.lab.devices import ShsWorksSensor, VimbaCamera

ROOT = Path(__file__).resolve().parents[2]  # repo root (script moved to las/scripts/ on 4 Dec 2026)
def camera(c: dict, n: int, out: Path) -> dict:
    cam = VimbaCamera(c)
    res = {"device": cam.open()}
    try:
        for _ in range(12):                               # exposure for a 0.4-0.8 peak
            s = an.spot_stats(cam.grab(), c["pixel_um"], c["magnification"], c["full_scale"])
            exp = cam.get_exposure_us()
            if s.saturated == 0 and 0.4 <= s.peak_fraction <= 0.8:
                break
            new = exp * 0.3 if s.saturated else exp * 0.6 / max(s.peak_fraction, 1e-3)
            cam.set_exposure_us(float(np.clip(new, c["exposure_min_us"], c["exposure_max_us"])))
        for _ in range(2):                                # frames still at the old exposure
            cam.grab()
        frames, stats = [], []
        for _ in range(n):
            img = cam.grab()
            frames.append(img)
            stats.append(an.spot_stats(img, c["pixel_um"], c["magnification"], c["full_scale"]))
        res["exposure_us"] = cam.get_exposure_us()
    finally:
        cam.close()
    arr = np.array([[s.x_um, s.y_um, s.fwhm_um, s.peak_fraction, s.saturated] for s in stats])
    mean_img = np.mean(frames, axis=0)
    np.save(out / "cam1_mean.npy", mean_img)
    res.update({"n": n, "n_found": sum(s.found for s in stats), "frame_shape": list(mean_img.shape),
                "x_um": np.nanmean(arr[:, 0]), "y_um": np.nanmean(arr[:, 1]),
                "x_std_um": np.nanstd(arr[:, 0]), "y_std_um": np.nanstd(arr[:, 1]),
                "fwhm_um": np.nanmean(arr[:, 2]), "fwhm_std_um": np.nanstd(arr[:, 2]),
                "peak_fraction": arr[:, 3].mean(), "saturated_max": int(arr[:, 4].max()),
                "background_median": float(np.median(mean_img))})
    _png_spot(mean_img, c, res, out / "cam1_spot.png")
    return res


def shs(c: dict, n: int, out: Path) -> dict:
    s = ShsWorksSensor(c)
    res = {"device": s.open()}
    res["freerun"] = s.freerun()
    try:
        zs, dts = [], []
        for _ in range(n):
            t0 = time.perf_counter()
            zs.append(s.zernikes_nm())
            dts.append(time.perf_counter() - t0)
        cl = s._c
        res["zernike_fit"] = {k: cl.get_pf_item_value(i) for k, i in
                              (("diameter", 266), ("x_center", 267), ("y_center", 268))}
        res["wavefront"] = cl.get_field_stats(42, "ORG")
        res["wavefront_corrected"] = cl.get_field_stats(43, "ORG")
        m = s.intensity_map()
        np.save(out / "shs_intensity.npy", m)
        p = an.pupil_stats(m)
        res["pupil"] = {"found": p.found, "diameter_lenslets": p.diameter_lenslets,
                        "hole_dx_pct": p.hole_dx_pct, "hole_dy_pct": p.hole_dy_pct}
    finally:
        s.close()
    keys = sorted(zs[0], key=lambda k: int(k[1:]))
    z = np.array([[d[k] for k in keys] for d in zs])
    res.update({"n": n, "seconds_per_measure": float(np.median(dts)),
                "zernike_nm": dict(zip(keys, z.mean(0))), "zernike_std_nm": dict(zip(keys, z.std(0)))})
    _png_shs(m, res, out / "shs_pupil.png")
    return res


def _png_spot(img, c, res, path):
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    pix = c["pixel_um"] / c["magnification"]
    cy, cx = np.unravel_index(np.argmax(img), img.shape)
    h = 40
    crop = img[max(cy - h, 0):cy + h, max(cx - h, 0):cx + h]
    fig, ax = plt.subplots(1, 2, figsize=(10, 4.5))
    ax[0].imshow(img, cmap="gray", origin="lower")
    ax[0].set_title("camera 1, full frame")
    ax[1].imshow(crop, cmap="inferno", origin="lower", interpolation="nearest",
                 extent=[(cx - h) * pix, (cx + h) * pix, (cy - h) * pix, (cy + h) * pix])
    ax[1].set_title(f"spot: FWHM {res['fwhm_um']:.1f} um, peak {res['peak_fraction']:.2f}")
    ax[1].set_xlabel("um")
    fig.tight_layout()
    fig.savefig(path, dpi=110)
    plt.close(fig)


def _png_shs(m, res, path):
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    fig, ax = plt.subplots(figsize=(5, 4.5))
    ax.imshow(m, origin="lower")
    p = res["pupil"]
    ax.set_title(f"SHS power density, D={p['diameter_lenslets']:.1f} lenslets\n"
                 f"hole offset ({p['hole_dx_pct']:.2f}, {p['hole_dy_pct']:.2f}) % pupil")
    fig.tight_layout()
    fig.savefig(path, dpi=110)
    plt.close(fig)


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--config", default=str(ROOT / "las" / "config" / "lab_config.yaml"))
    ap.add_argument("--n", type=int, default=10)
    ap.add_argument("--no-cam", action="store_true")
    ap.add_argument("--no-shs", action="store_true")
    ap.add_argument("--label", default="")
    a = ap.parse_args()
    cfg = yaml.safe_load(open(a.config, encoding="utf-8"))
    stamp = dt.datetime.now().strftime("%Y%m%d_%H%M%S")
    out = ROOT / cfg["session"]["log_dir"] / stamp[:8] / f"{stamp}_snapshot"
    out.mkdir(parents=True)
    snap = {"time": stamp, "label": a.label}
    if not a.no_cam:
        snap["cam1"] = camera(cfg["devices"]["cam1"], a.n, out)
        print("cam1:", json.dumps(snap["cam1"], default=float, indent=1))
    if not a.no_shs:
        snap["shs"] = shs(cfg["devices"]["shs"], a.n, out)
        print("shs:", json.dumps(snap["shs"], default=float, indent=1))
    (out / "snapshot.json").write_text(json.dumps(snap, default=float, indent=1), encoding="utf-8")
    print("saved in", out)


if __name__ == "__main__":
    main()
