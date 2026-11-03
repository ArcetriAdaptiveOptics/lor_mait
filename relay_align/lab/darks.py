"""Dark frames with the SH05R/M shutter (KSC101): close, grab N frames at the current exposure, reopen, save.

Shared by the Alvium viewer (cam_viewer) and the GC1350 viewer (gc_pupil_viewer). The shutter is opened for the
dark only (handle released afterwards) and left in the state it had before (normally open), also on error.
Output: run folder data/YYYYMMDD/YYYYMMDD_HHMMSS_<cam>_dark/ with
    dark_mean.fits   float32 mean of the N frames (header: camera, exposure, N, dropped, shutter, stage, stats)
    dark.json        same metadata + per-frame mean / std
The viewers subtract the last dark only from the displayed image (and only when the exposure matches within
EXP_TOL); analysis and saved snapshots stay raw, and the snapshot json records the dark in use.
"""
from __future__ import annotations

import datetime as dt
import json
import time
from pathlib import Path
from typing import Callable

import numpy as np

EXP_TOL = 0.01                     # relative exposure tolerance for using a dark


def now_iso() -> str:
    return dt.datetime.now().astimezone().isoformat(timespec="seconds")


def frame_waiter(get: Callable[[], tuple], timeout_s: float = 10.0) -> Callable[[], np.ndarray]:
    """From a 'latest frame' getter get() -> (img, counter), make next_frame() that blocks for a NEW frame."""
    state = {"n": get()[1]}

    def next_frame() -> np.ndarray:
        t0 = time.time()
        while True:
            img, n = get()
            if img is not None and n != state["n"]:
                state["n"] = n
                return np.array(img, dtype=np.float32, copy=True)
            if time.time() - t0 > timeout_s:
                raise TimeoutError(f"no new frame in {timeout_s:.0f} s")
            time.sleep(0.01)
    return next_frame


def acquire_dark(next_frame: Callable[[], np.ndarray], shutter, n: int, settle_s: float = 0.5, drop: int = 1,
                 exposure: Callable[[], float] | None = None) -> dict:
    """Close the shutter, drop `drop` frames, average `n` frames, restore the shutter. Checks the exposure did not
    change during the dark (e.g. an auto-exposure loop left running)."""
    e0 = exposure() if exposure else None
    t0 = now_iso()
    with shutter.closed(settle_s):
        for _ in range(drop):
            next_frame()
        acc, stats = None, []
        for _ in range(n):
            f = next_frame()
            acc = f.astype(np.float64) if acc is None else acc + f
            stats.append({"mean": float(f.mean()), "std": float(f.std())})
    e1 = exposure() if exposure else None
    if e0 is not None and abs(e1 - e0) > EXP_TOL * e0:
        raise RuntimeError(f"exposure changed during the dark ({e0:.0f} -> {e1:.0f} us): dark discarded")
    mean = (acc / n).astype(np.float32)
    return {"mean": mean, "exposure_us": e0, "n": n, "drop": drop, "settle_s": settle_s, "time": t0,
            "frames": stats, "dark_mean_adu": float(mean.mean()), "dark_median_adu": float(np.median(mean))}


def run_dir(log_dir: Path, tag: str) -> Path:
    t = dt.datetime.now()
    out = Path(log_dir) / t.strftime("%Y%m%d") / f"{t.strftime('%Y%m%d_%H%M%S')}_{tag}"
    out.mkdir(parents=True, exist_ok=True)
    return out


def save_dark(out: Path, dark: dict, camera: str, shutter: str, stage_x_mm: float | None = None) -> Path:
    from astropy.io import fits
    h = fits.Header()
    h["OBJECT"] = "dark"
    h["DATE-OBS"] = dark["time"]
    h["CAMID"] = camera
    if dark["exposure_us"] is not None:
        h["EXPUS"] = (round(dark["exposure_us"], 3), "exposure [us]")
        h["EXPTIME"] = (dark["exposure_us"] * 1e-6, "exposure [s]")
    h["NFRAMES"] = (dark["n"], "frames averaged")
    h["NDROP"] = (dark["drop"], "frames dropped after closing")
    h["SETTLE"] = (dark["settle_s"], "wait after closing [s]")
    h["SHUTTER"] = (shutter, "closed during the dark")
    if stage_x_mm is not None:
        h["STAGEPOS"] = (stage_x_mm, "MTS50 position [mm]")
    h["DKMEAN"] = (round(dark["dark_mean_adu"], 3), "mean of the dark [ADU]")
    h["BUNIT"] = "ADU"
    fits.PrimaryHDU(dark["mean"], header=h).writeto(out / "dark_mean.fits")
    meta = {k: v for k, v in dark.items() if k != "mean"}
    meta.update(camera=camera, shutter=shutter, stage_x_mm=stage_x_mm, file="dark_mean.fits")
    (out / "dark.json").write_text(json.dumps(meta, indent=1))
    return out / "dark_mean.fits"


def matches(dark: dict | None, exposure_us: float | None) -> bool:
    return bool(dark) and exposure_us is not None and dark.get("exposure_us") is not None \
        and abs(dark["exposure_us"] - exposure_us) <= EXP_TOL * exposure_us


class ShutterSession:
    """Open the KSC101 for one dark and release it afterwards (other programs can use it in between)."""

    def __init__(self, serial: str):
        self.serial = serial

    def __enter__(self):
        from relay_align.lab.ksc101 import KSC101
        self.sh = KSC101(self.serial)
        self.sh.open()
        return self.sh

    def __exit__(self, *exc):
        self.sh.close()
        return False
