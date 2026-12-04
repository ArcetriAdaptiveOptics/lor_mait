"""Where things are in the lor_mait repository: one place instead of a `Path(__file__).parents[n]` per module.

Layout (4 Dec 2026, move from relay_align):
    <root>/las/config        LAS configuration       (was <root>/lab)
    <root>/las/calibration   LAS DM calibration       (was <root>/bench)
    <root>/las/sim           LAS simulator outputs    (was <root>/out)
    <root>/dummy_wfs/config  Dummy LOR configuration
    <root>/data, <root>/logs common, git-ignored

The root is, in this order: the environment variable LOR_MAIT_ROOT; the first parent folder of this file holding a
pyproject.toml with name "lor_mait"; the parent of the package folder.

`resolve()` also accepts the relay_align paths written in older configurations and scripts ("lab/...",
"bench/...", "out/..."), so they keep working.
"""
from __future__ import annotations

import os
from datetime import datetime
from pathlib import Path

LEGACY_PREFIXES = {"lab": ("las", "config"), "bench": ("las", "calibration"), "out": ("las", "sim")}


def _find_root() -> Path:
    env = os.environ.get("LOR_MAIT_ROOT")
    if env:
        return Path(env).resolve()
    here = Path(__file__).resolve()
    for d in here.parents:
        pp = d / "pyproject.toml"
        if pp.is_file() and 'name = "lor_mait"' in pp.read_text(encoding="utf-8", errors="ignore"):
            return d
    return here.parents[1]


ROOT = _find_root()
LAS = ROOT / "las"
DUMMY_WFS = ROOT / "dummy_wfs"
LAS_CONFIG_DIR = LAS / "config"
LAS_CALIBRATION_DIR = LAS / "calibration"
LAS_SIM_DIR = LAS / "sim"
DUMMY_CONFIG_DIR = DUMMY_WFS / "config"
PRIVATE_DIR = ROOT / "private"


def repo_root() -> Path:
    return ROOT


def las_config(name: str = "lab_config.yaml") -> Path:
    """A file of the LAS configuration (las/config/<name>)."""
    return LAS_CONFIG_DIR / name


def las_calibration(*parts: str) -> Path:
    """A file of the LAS DM calibration (las/calibration/...)."""
    return LAS_CALIBRATION_DIR.joinpath(*parts)


def dummy_config(name: str = "lab_config.yaml") -> Path:
    """A file of the Dummy LOR configuration (dummy_wfs/config/<name>)."""
    return DUMMY_CONFIG_DIR / name


def resolve(path: str | os.PathLike) -> Path:
    """Absolute path of a root-relative path; relay_align prefixes (lab/, bench/, out/) are mapped to their new
    folders when the literal path does not exist."""
    p = Path(path)
    if p.is_absolute():
        if p.exists():
            return p
        try:                                   # an old absolute path under the root, e.g. ROOT/"lab"/...
            p = p.relative_to(ROOT)
        except ValueError:
            return Path(path)
    direct = ROOT / p
    if direct.exists() or not p.parts or p.parts[0] not in LEGACY_PREFIXES:
        return direct
    return ROOT.joinpath(*LEGACY_PREFIXES[p.parts[0]], *p.parts[1:])


def data_dir(cfg: dict | None = None) -> Path:
    """Common day-data folder (session.log_dir of the config, default 'data')."""
    return ROOT / ((cfg or {}).get("session", {}) or {}).get("log_dir", "data")


def run_dir(tag: str, cfg: dict | None = None, stamp: str | None = None, create: bool = True) -> Path:
    """Run folder data/YYYYMMDD/YYYYMMDD_HHMMSS_<tag>/ (CLAUDE.md rule 4)."""
    stamp = stamp or datetime.now().strftime("%Y%m%d_%H%M%S")
    d = data_dir(cfg) / stamp[:8] / f"{stamp}_{tag}"
    if create:
        d.mkdir(parents=True, exist_ok=True)
    return d
