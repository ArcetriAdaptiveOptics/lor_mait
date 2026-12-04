"""The relay_align -> lor_mait move (4 Dec 2026) keeps every old import path working.

- each lor_mait module that imports here is the *same object* under its old relay_align name;
- every `relay_align...` import found in the day scripts (scripts/day_code/) and in las/ and dummy_wfs/ scripts
  maps to an existing lor_mait module (static check: the day scripts are not executed);
- the script forwarders of scripts/ point at existing files.
"""
from __future__ import annotations

import ast
import importlib
import importlib.util
import pkgutil
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

import lor_mait  # noqa: E402
import relay_align  # noqa: E402


def _old_name(new: str) -> str:
    p = new.split(".")
    if p[1] == "model":
        return "relay_align." + p[2]
    return "relay_align.lab." + ".".join(p[2:])


def _new_modules():
    for sub in ("model", "common", "las"):
        pkg = importlib.import_module(f"lor_mait.{sub}")
        for m in pkgutil.walk_packages(pkg.__path__, prefix=f"lor_mait.{sub}."):
            yield m.name


NEW = sorted(_new_modules())


def test_mapping_round_trip():
    for new in NEW:
        assert relay_align.new_name(_old_name(new)) == new


@pytest.mark.parametrize("new", NEW)
def test_old_name_is_same_module(new):
    try:
        mod = importlib.import_module(new)
    except ImportError as e:                       # optional third-party package (zospy, tkinter, pylablib...)
        missing = getattr(e, "name", "") or ""
        if missing.startswith(("lor_mait", "relay_align")):
            raise
        pytest.skip(f"{new}: needs {missing or e}")
    old = importlib.import_module(_old_name(new))
    assert old is mod


def test_from_import_and_attribute_access():
    from relay_align.lab import darks as d_old           # noqa: F401
    from lor_mait.common import darks as d_new
    assert d_old is d_new
    import relay_align.lab
    assert relay_align.lab.darks is d_new


def _relay_imports(py: Path):
    try:
        tree = ast.parse(py.read_text(encoding="utf-8", errors="replace"))
    except SyntaxError:
        return []
    out = []
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            out += [a.name for a in node.names if a.name.startswith("relay_align")]
        elif isinstance(node, ast.ImportFrom) and node.module and node.level == 0 \
                and node.module.startswith("relay_align"):
            out.append(node.module)
            out += [f"{node.module}.{a.name}" for a in node.names]   # may be attributes: checked leniently below
    return out


def _exists(name: str) -> bool:
    try:
        return importlib.util.find_spec(name) is not None
    except (ModuleNotFoundError, AttributeError, ValueError):   # parent is a module, not a package
        return False


def test_day_scripts_imports_resolve():
    files = [*(ROOT / "scripts" / "day_code").rglob("*.py"), *(ROOT / "las" / "scripts").glob("*.py"),
             *(ROOT / "dummy_wfs" / "scripts").glob("*.py")]
    assert files
    bad = []
    for f in files:
        for name in _relay_imports(f):
            if name in ("relay_align", "relay_align.lab"):
                continue
            new = relay_align.new_name(name)
            if new is None:                             # `from relay_align.sensitivity import analyse`: attribute
                up = relay_align.new_name(name.rsplit(".", 1)[0])
                if up is None or not _exists(up):
                    bad.append((f.relative_to(ROOT).as_posix(), name))
                continue
            parent = new.rsplit(".", 1)[0]
            ok = _exists(new)
            if not ok and new.count(".") >= 3:          # `from relay_align.lab.devices import X`: X is an attribute
                ok = _exists(parent)
            if not ok:
                bad.append((f.relative_to(ROOT).as_posix(), name))
    assert not bad, bad[:20]


def test_forwarders_point_at_files():
    n = 0
    for f in (ROOT / "scripts").glob("*.py"):
        s = f.read_text(encoding="utf-8")
        if "This forwarder keeps" not in s:
            continue
        n += 1
        target = s.split('_TARGET = Path(__file__).resolve().parents[1] / "', 1)[1].split('"', 1)[0]
        assert (ROOT / target).is_file(), (f.name, target)
    assert n > 0
