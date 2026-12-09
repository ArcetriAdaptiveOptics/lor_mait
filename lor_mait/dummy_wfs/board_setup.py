"""Dummy LOR board setup and loop calibrations: files, selection, checks.

Board setup = the configurable parameters of the devices of the board (stage positions, camera exposure, gain, ROI,
pixel format), saved as one YAML file per setup in `dummy_wfs/config/board_setups/YYYYMMDD_HHMM_<tag>.yaml`.
Setup files are never edited after they are written: a changed setup is a new file. Which one is the default is
`board_setup_default` in dummy_wfs/config/lab_config.yaml; "last" is the newest file by name.

    devices:
      fco:          {position: mid}                  # mid = middle of the travel the controller reports
      psm:          {position: {A: mid, B: 0.25}}     # per axis: a number (controller units) or mid
      ref_wfs_cam:  {pixel_format: Mono8, exposure_us: 4987, gain_db: 0.0, roi: null}   # roi [x0, y0, w, h] | null
      lo_wfs_cam:   {skip: true}                      # not applied

Loop calibrations, one YAML file per calibration in `dummy_wfs/calibration/<loop>/YYYYMMDD_HHMM_<loop>.yaml`:
- `psm`  (kind psm_pupil): pupil position on the REF WFS vs PSM position. Keys: `psm_axes`, `psm_units`,
  `pupil_units`, `reference_psm` {axis: value}, `reference_pupil` [x, y], `matrix` 2x2 = d(pupil x, y) / d(psm
  axis 1, 2) in pupil_units per psm_units; optional `pupil_target` [x, y], `fit_rms`, `source` (run folder).
- `fco`  (kind fco_z4): focus Z4 on the REF WFS vs FCO position. Keys: `fco_axis`, `fco_units`, `z4_units`,
  `slope` (z4_units per fco_units), `z4_zero_position` (FCO position where Z4 = 0); optional `fit_range`,
  `fit_rms`, `source`.
Selection: `calibration_default: {psm: <file>, fco: <file>}` in lab_config.yaml, null = the newest file.
"""
from __future__ import annotations

import datetime as dt
from pathlib import Path

import numpy as np
import yaml

from lor_mait.paths import DUMMY_WFS

SETUPS_DIR = DUMMY_WFS / "config" / "board_setups"
CALIB_DIR = DUMMY_WFS / "calibration"

CALIB_KINDS = {
    "psm": ("psm_pupil", ["psm_axes", "psm_units", "pupil_units", "reference_psm", "reference_pupil", "matrix"]),
    "fco": ("fco_z4", ["fco_axis", "fco_units", "z4_units", "slope", "z4_zero_position"]),
}


def _pick(folder: Path, which: str | None, default_name: str | None) -> Path | None:
    """`which`: 'default' | 'last' | a file name in folder | a path. None when nothing matches."""
    files = sorted(p for p in folder.glob("*.yaml") if p.is_file()) if folder.is_dir() else []
    if which in (None, "default"):
        if default_name:
            p = folder / default_name
            if not p.is_file():
                raise FileNotFoundError(f"default {p} does not exist")
            return p
        which = "last"
    if which == "last":
        return files[-1] if files else None
    p = Path(which)
    if not p.is_absolute() and not p.exists():
        p = folder / which
    if not p.is_file():
        raise FileNotFoundError(f"{which}: not found (looked in {folder})")
    return p


# ---------------------------------------------------------------- board setup

def pick_setup(which: str | None, cfg: dict, folder: Path = SETUPS_DIR) -> Path:
    p = _pick(folder, which, cfg.get("board_setup_default"))
    if p is None:
        raise FileNotFoundError(f"no board setup in {folder}")
    return p


def load_setup(path: Path) -> dict:
    s = yaml.safe_load(Path(path).read_text(encoding="utf-8")) or {}
    if not isinstance(s.get("devices"), dict):
        raise ValueError(f"{path}: no 'devices' mapping")
    for name, d in s["devices"].items():
        if not isinstance(d, dict):
            raise ValueError(f"{path}: devices.{name} is not a mapping")
        roi = d.get("roi")
        if roi is not None and (len(roi) != 4 or any(int(v) != v or v < 0 for v in roi)):
            raise ValueError(f"{path}: devices.{name}.roi must be [x0, y0, w, h], non-negative integers")
    s["_file"] = str(path)
    return s


def resolve_position(spec, axes: list[str], limits: dict[str, tuple[float, float]]) -> dict[str, float]:
    """Position spec of a setup -> {axis: value}. spec: 'mid' | number (all axes) | {axis: number | 'mid'}."""
    if isinstance(spec, (str, int, float)):
        spec = {ax: spec for ax in axes}
    out = {}
    for ax, v in spec.items():
        ax = str(ax)
        if ax not in limits:
            raise ValueError(f"axis {ax} not in {list(limits)}")
        lo, hi = limits[ax]
        val = 0.5 * (lo + hi) if v == "mid" else float(v)
        if not lo <= val <= hi:
            raise ValueError(f"axis {ax}: {val} outside the travel [{lo}, {hi}]")
        out[ax] = val
    return out


# ---------------------------------------------------------------- loop calibrations

def load_calibration(loop: str, cfg: dict, which: str | None = None, folder: Path | None = None,
                     today: dt.date | None = None) -> dict:
    """Calibration of a loop ('psm' | 'fco'). Always returns a dict with `status`: OK | MISSING | INVALID;
    with OK also `file`, `age_days`, `data`, and the derived quantities (psm: `inverse`, `cond`)."""
    kind, keys = CALIB_KINDS[loop]
    folder = folder or CALIB_DIR / loop
    default = (cfg.get("calibration_default") or {}).get(loop)
    try:
        p = _pick(folder, which, default)
    except FileNotFoundError as e:
        return {"loop": loop, "status": "MISSING", "why": str(e)}
    if p is None:
        return {"loop": loop, "status": "MISSING", "why": f"no calibration file in {folder}"}
    try:
        d = yaml.safe_load(p.read_text(encoding="utf-8")) or {}
    except yaml.YAMLError as e:
        return {"loop": loop, "status": "INVALID", "file": str(p), "why": f"YAML: {e}"}
    bad = [k for k in keys if k not in d]
    if d.get("kind") != kind:
        bad.append(f"kind {d.get('kind')!r} != {kind!r}")
    out = {"loop": loop, "file": str(p), "data": d}
    if loop == "psm" and not bad:
        m = np.asarray(d["matrix"], float)
        if m.shape != (2, 2) or len(d["psm_axes"]) != 2 or len(d["reference_pupil"]) != 2:
            bad.append("matrix must be 2x2, psm_axes and reference_pupil of length 2")
        else:
            cond = float(np.linalg.cond(m))
            if not np.isfinite(cond) or cond > 1e6:
                bad.append(f"matrix singular (condition number {cond:.3g})")
            else:
                out["cond"] = cond
                out["inverse"] = np.linalg.inv(m).tolist()
    if loop == "fco" and not bad and not float(d["slope"]):
        bad.append("slope is zero")
    if bad:
        return {**out, "status": "INVALID", "why": "; ".join(map(str, bad))}
    created = d.get("created")
    try:
        c = dt.date.fromisoformat(str(created)[:10])
        out["age_days"] = ((today or dt.date.today()) - c).days
    except ValueError:
        out["age_days"] = None
    return {**out, "status": "OK"}


# ---------------------------------------------------------------- camera part of a setup

def _snap(v: int, lo: int, hi: int, inc: int) -> int:
    v = max(lo, min(hi, int(v)))
    return lo + ((v - lo) // max(inc, 1)) * max(inc, 1)


def apply_camera_setup(cam, spec: dict) -> dict:
    """Apply pixel_format, roi, exposure_us, gain_db of a setup to an open lor_mait.common.vimba_camera.VimbaCamera
    and read every value back. ROI values are snapped to the camera increments (the read-back says what was set).
    Returns {'set': spec, 'read_back': {...}, 'warnings': [...]}."""
    warn: list[str] = []
    c = cam.cam
    if spec.get("pixel_format"):
        cam.set_pixel_format(spec["pixel_format"])
    roi = spec.get("roi")
    if roi is None:
        cam.set_full_frame()
    else:
        x0, y0, w, h = (int(v) for v in roi)
        c.OffsetX.set(0); c.OffsetY.set(0)
        for feat, val in (("Width", w), ("Height", h)):
            f = getattr(c, feat); lo, hi = f.get_range(); inc = f.get_increment()
            f.set(_snap(val, lo, hi, inc))
        for feat, val in (("OffsetX", x0), ("OffsetY", y0)):
            f = getattr(c, feat); lo, hi = f.get_range(); inc = f.get_increment()
            f.set(_snap(val, lo, hi, inc))
    cam.auto_off()
    if spec.get("exposure_us") is not None:
        cam.set_exposure_us(float(spec["exposure_us"]))
    if spec.get("gain_db") is not None:
        if cam.has("Gain"):
            lo, hi = c.Gain.get_range()
            g = float(spec["gain_db"])
            if not lo <= g <= hi:
                warn.append(f"gain {g} dB outside [{lo}, {hi}]: clipped")
            c.Gain.set(min(max(g, lo), hi))
        else:
            warn.append("camera has no Gain feature: gain not set")
    rb = {"pixel_format": cam.pixel_format(), "exposure_us": cam.get_exposure_us(),
          "gain_db": float(c.Gain.get()) if cam.has("Gain") else None,
          "roi": [int(c.OffsetX.get()), int(c.OffsetY.get()), int(c.Width.get()), int(c.Height.get())],
          "sensor": [int(c.WidthMax.get()), int(c.HeightMax.get())], "packet_size": cam.packet_size()}
    if spec.get("exposure_us") is not None and abs(rb["exposure_us"] - float(spec["exposure_us"])) > 0.01 * float(spec["exposure_us"]) + 1:
        warn.append(f"exposure read back {rb['exposure_us']:.1f} us, asked {spec['exposure_us']}")
    if roi is not None and rb["roi"] != [int(v) for v in roi]:
        warn.append(f"ROI read back {rb['roi']}, asked {list(roi)} (camera increments)")
    if spec.get("pixel_format") and rb["pixel_format"] != spec["pixel_format"]:
        warn.append(f"pixel format read back {rb['pixel_format']}, asked {spec['pixel_format']}")
    return {"set": spec, "read_back": rb, "warnings": warn}


FULL_SCALE = {"Mono8": 255, "Mono10": 1023, "Mono10p": 1023, "Mono12": 4095, "Mono12p": 4095}


def full_scale(pixel_format: str) -> float:
    """Full scale of a mono pixel format (counts)."""
    if pixel_format not in FULL_SCALE:
        raise ValueError(f"no full scale known for {pixel_format}")
    return float(FULL_SCALE[pixel_format])


def frame_stats(img, full_scale: float) -> dict:
    """Level check of one frame: max, percentiles, pixels at full scale. A pixel at full scale whose 8 neighbours are
    all below half of full scale is counted as a hot pixel (`n_hot`), not as light: `n_saturated_light` =
    n_saturated - n_hot, `max_light_over_fs` = the largest value outside the hot pixels (4 Dec 2026: one hot pixel of
    the Alvium at full-frame (811, 2711), neighbours about 8 counts)."""
    a = np.asarray(img, float)
    sat = a >= full_scale
    hot = np.zeros_like(sat)
    for y, x in zip(*np.nonzero(sat)):
        nb = a[max(y - 1, 0):y + 2, max(x - 1, 0):x + 2].copy()
        nb[min(y, 1), min(x, 1)] = -np.inf
        hot[y, x] = nb.max() < 0.5 * full_scale
    light = a[~hot] if hot.any() else a.ravel()
    return {"shape": list(a.shape), "min": float(a.min()), "median": float(np.median(a)),
            "p99_9": float(np.percentile(a, 99.9)), "max": float(a.max()),
            "max_over_fs": float(a.max() / full_scale), "n_saturated": int(sat.sum()),
            "saturated_fraction": float(sat.mean()), "n_hot": int(hot.sum()),
            "n_saturated_light": int(sat.sum() - hot.sum()), "max_light_over_fs": float(light.max() / full_scale)}
