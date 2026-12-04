# -*- coding: utf-8 -*-
"""Snapshot of an alignment step for the report: camera 1 (Alvium) spot vs the active crosshair + SHS.

usage: python scripts/step_snapshot.py --step 0 --label "v1 aligned, flat mirror" [--n 10] [--no-cam] [--no-shs]

Camera 1: exposure for a 0.4-0.8 peak, N full frames (Mono12) -> centroid, FWHM, jitter, offset from the active
crosshair of lab/cam1_crosshairs.yaml; figure with the 1/4 view and a zoom.
SHS: N measurements (Zernikes, fields 42/43 statistics, pupil) as bench_snapshot, plus the field 42/43 maps.
Read only: the DM is not touched. Output: logs/YYYYMMDD/YYYYMMDD_HHMMSS_step<N>/ (summary.json + PNG + NPY).
"""

from __future__ import annotations

import argparse
import datetime as dt
import json
import sys
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import yaml

ROOT = Path(__file__).resolve().parents[2]  # repo root (script moved to las/scripts/ on 4 Dec 2026)
sys.path.insert(0, str(ROOT / "scripts"))
from bench_snapshot import shs as shs_snapshot          # noqa: E402
from relay_align.lab.analysis import spot_stats_robust  # noqa: E402
from relay_align.lab.cam_viewer import Camera, Crosshairs  # noqa: E402
from relay_align.lab.devices import ShsWorksSensor      # noqa: E402
from relay_align.lab.vendor.read_write_big_bix import read_bix  # noqa: E402

HALF = 60   # zoom half size [px]


def camera(c: dict, n: int, out: Path) -> dict:
    xh = Crosshairs(ROOT / "las" / "config" / "cam1_crosshairs.yaml")
    act = xh.get(xh.active)
    cam = Camera(c)
    res = {"device": cam.open()}
    try:
        cam.cam.AcquisitionFrameRateEnable.set(False)
        grab = lambda: np.squeeze(cam.cam.get_frame(timeout_ms=10000).as_numpy_ndarray()).astype(np.float32)
        for _ in range(12):                                  # exposure for a 0.4-0.8 peak (hot pixels ignored)
            s, _ = spot_stats_robust(grab(), c["pixel_um"], 1.0, c["full_scale"])
            if s.saturated == 0 and 0.4 <= s.peak_fraction <= 0.8:
                break
            e = cam.exposure()
            cam.set_exposure(e * 0.3 if s.saturated else e * 0.6 / max(s.peak_fraction, 1e-3))
        frames, st, extra = [], [], []
        for _ in range(n):
            img = grab()
            frames.append(img)
            s, e = spot_stats_robust(img, c["pixel_um"], 1.0, c["full_scale"])
            st.append(s); extra.append(e["light_outside_window"])
        res["exposure_us"] = cam.exposure()
        res["temperature_c"] = cam.cam.DeviceTemperature.get()
    finally:
        cam.close()
    pix = c["pixel_um"]
    a = np.array([[s.x_um / pix, s.y_um / pix, s.fwhm_um, s.peak_fraction, s.saturated] for s in st])
    mean = np.mean(frames, axis=0)
    x, y = float(np.nanmean(a[:, 0])), float(np.nanmean(a[:, 1]))
    res.update({"n": n, "n_found": int(sum(s.found for s in st)), "x_px": x, "y_px": y,
                "x_std_px": float(np.nanstd(a[:, 0])), "y_std_px": float(np.nanstd(a[:, 1])),
                "fwhm_um": float(np.nanmean(a[:, 2])), "peak_fraction": float(a[:, 3].mean()),
                "saturated_max": int(a[:, 4].max()), "pixel_um": pix, "crosshair": act,
                "light_outside_window": float(np.nanmean(extra)),
                "method": "spot_stats_robust: 4x4 block mean to locate, 3x3 median, +-60 px window"})
    if act:
        res["offset_px"] = [x - act["x_px"], y - act["y_px"]]
        res["offset_um"] = [(x - act["x_px"]) * pix, (y - act["y_px"]) * pix]
    cx, cy = int(round(x)), int(round(y))
    crop = mean[cy - HALF:cy + HALF, cx - HALF:cx + HALF]
    np.save(out / "cam1_spot_crop.npy", crop.astype(np.float32))
    res["crop_origin_px"] = [cx - HALF, cy - HALF]
    # figure
    h, w = mean.shape
    small = mean[:h // 4 * 4, :w // 4 * 4].reshape(h // 4, 4, w // 4, 4).max(axis=(1, 3))
    fig, ax = plt.subplots(1, 2, figsize=(11, 5))
    lo, hi = np.percentile(small, [1, 99.95])
    ax[0].imshow(small, cmap="gray", vmin=lo, vmax=hi, extent=[0, w, h, 0])
    ax[1].imshow(crop, cmap="inferno", extent=[cx - HALF, cx + HALF, cy + HALF, cy - HALF], interpolation="nearest")
    for axx in ax:
        if act:
            axx.axhline(act["y_px"], color="#e74c3c", lw=0.8); axx.axvline(act["x_px"], color="#e74c3c", lw=0.8)
        axx.plot(x, y, "o", mfc="none", mec="#2a78d6", ms=10, mew=1.5)
    ax[0].set_title("camera 1, full frame (1/4 view); red = crosshair, blue = spot", fontsize=9)
    off = f"offset ({res['offset_px'][0]:+.1f}, {res['offset_px'][1]:+.1f}) px = ({res['offset_um'][0]:+.0f}, " \
          f"{res['offset_um'][1]:+.0f}) um" if act else ""
    ax[1].set_title(f"spot ({x:.1f}, {y:.1f}) px, FWHM {res['fwhm_um']:.1f} um\n{off}", fontsize=9)
    ax[1].set_xlim(cx - HALF, cx + HALF); ax[1].set_ylim(cy + HALF, cy - HALF)
    if act:
        ax[1].text(0.02, 0.02, f"crosshair '{act['name']}'", transform=ax[1].transAxes, color="w", fontsize=8)
    fig.tight_layout(); fig.savefig(out / "cam1_spot.png", dpi=110); plt.close(fig)
    return res


def field_maps(cfg: dict, out: Path) -> dict:
    s = ShsWorksSensor(cfg["devices"]["shs"])
    s.open()
    tmp = Path(cfg["devices"]["shs"].get("temp_dir", "C:/Users/Public/relay_align_tmp"))
    tmp.mkdir(parents=True, exist_ok=True)
    res = {}
    try:
        fig, axs = plt.subplots(1, 2, figsize=(10, 4.2))
        for ax, field, title in ((axs[0], 42, "field 42: wavefront"), (axs[1], 43, "field 43: wavefront, PTT removed")):
            bix = tmp / f"step_field{field}.bix"
            s._c.select_field(field)
            s._c.save_file(str(bix), "ORG")
            data, *_ = read_bix(str(bix))
            wf = np.ma.filled(data.astype(float), np.nan)
            np.save(out / f"shs_field{field}.npy", wf)
            st = {k: float(v) for k, v in s._c.get_field_stats(field, "ORG").items()}
            res[f"field{field}"] = st
            vmax = max(np.nanpercentile(np.abs(wf), 98), 1e-6)
            im = ax.imshow(wf, origin="lower", cmap="RdBu_r", vmin=-vmax, vmax=vmax)
            ax.set_title(f"{title}\nRMS {st['RMS'] * 1000:.0f} nm, PV {st['PV'] * 1000:.0f} nm", fontsize=9)
            plt.colorbar(im, ax=ax, label="um")
        fig.tight_layout(); fig.savefig(out / "shs_wavefront.png", dpi=110); plt.close(fig)
    finally:
        s.close()
    return res


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--step", required=True)
    ap.add_argument("--label", default="")
    ap.add_argument("--n", type=int, default=10)
    ap.add_argument("--no-cam", action="store_true")
    ap.add_argument("--no-shs", action="store_true")
    ap.add_argument("--config", default=str(ROOT / "las" / "config" / "lab_config.yaml"))
    a = ap.parse_args()
    cfg = yaml.safe_load(Path(a.config).read_text(encoding="utf-8"))
    t = dt.datetime.now()
    out = ROOT / "data" / t.strftime("%Y%m%d") / f"{t.strftime('%Y%m%d_%H%M%S')}_step{a.step}"
    out.mkdir(parents=True, exist_ok=True)
    rec = {"time": dt.datetime.now().astimezone().isoformat(timespec="seconds"), "step": a.step, "label": a.label}
    if not a.no_cam:
        rec["cam1"] = camera(cfg["devices"]["cam1"], a.n, out)
    if not a.no_shs:
        rec["shs"] = shs_snapshot(cfg["devices"]["shs"], a.n, out)
        rec["shs"]["maps"] = field_maps(cfg, out)
    (out / "summary.json").write_text(json.dumps(rec, indent=1, default=float))
    print(json.dumps(rec, indent=1, default=float))
    print("saved in", out)


if __name__ == "__main__":
    main()
