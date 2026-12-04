"""lor_mait.paths: repository root, legacy relay_align paths, run folders."""
from __future__ import annotations

import importlib
import os
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from lor_mait import paths  # noqa: E402


def test_root_is_this_repository():
    assert paths.ROOT == ROOT
    assert paths.las_config().is_file()                       # las/config/lab_config.yaml
    assert paths.dummy_config().is_file()                     # dummy_wfs/config/lab_config.yaml


def test_root_found_from_a_subfolder():
    code = "import lor_mait.paths as p; print(p.ROOT)"
    env = {k: v for k, v in os.environ.items() if k != "LOR_MAIT_ROOT"}
    env["PYTHONPATH"] = str(ROOT)
    out = subprocess.run([sys.executable, "-c", code], cwd=ROOT / "las" / "scripts", env=env,
                         capture_output=True, text=True, check=True).stdout.strip()
    assert Path(out) == ROOT


def test_env_override(tmp_path, monkeypatch):
    monkeypatch.setenv("LOR_MAIT_ROOT", str(tmp_path))
    try:
        p = importlib.reload(paths)
        assert p.ROOT == tmp_path.resolve()
    finally:
        monkeypatch.delenv("LOR_MAIT_ROOT")
        importlib.reload(paths)
    assert paths.ROOT == ROOT


def test_resolve_legacy_prefixes():
    assert paths.resolve("lab/lab_config.yaml") == ROOT / "las" / "config" / "lab_config.yaml"
    assert paths.resolve("bench/ZernikeCmd.fits") == ROOT / "las" / "calibration" / "ZernikeCmd.fits"
    assert paths.resolve("out/dsm_las_v1_align.npz") == ROOT / "las" / "sim" / "dsm_las_v1_align.npz"
    assert paths.resolve(ROOT / "lab" / "lab_config.yaml") == ROOT / "las" / "config" / "lab_config.yaml"
    assert paths.resolve("las/config/lab_config.yaml") == ROOT / "las" / "config" / "lab_config.yaml"
    assert paths.resolve("reports/claims.md") == ROOT / "reports" / "claims.md"
    for p in ("lab/lab_config.yaml", "bench/ZernikeCmd.fits"):
        assert paths.resolve(p).exists(), p


def test_run_dir_layout(tmp_path):
    cfg = {"session": {"log_dir": str(tmp_path)}}             # absolute log_dir: ROOT / abs == abs
    d = paths.run_dir("unit", cfg, stamp="20261204_120000")
    assert d == tmp_path / "20261204" / "20261204_120000_unit" and d.is_dir()
    d2 = paths.run_dir("unit", None, stamp="20261204_120001", create=False)
    assert d2 == ROOT / "data" / "20261204" / "20261204_120001_unit" and not d2.exists()
