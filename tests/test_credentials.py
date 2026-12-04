"""lor_mait.common.credentials: secrets folder outside the repository (4 Dec 2026). No real credentials used."""
from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from lor_mait.common import credentials as cr  # noqa: E402


def _folder(tmp_path):
    (tmp_path / "svc.env").write_text("# comment\n\nSVC_USER=alice\nSVC_PASSWORD=a=b c\nSVC_EMPTY=\n"
                                      'SVC_QUOTED="q v"\n', encoding="utf-8")
    (tmp_path / "_template.env").write_text("SVC_TEMPLATE=never\n", encoding="utf-8")
    return tmp_path


def test_parse_and_templates_skipped(tmp_path):
    vals = cr.load(_folder(tmp_path))
    assert vals["SVC_USER"] == "alice"
    assert vals["SVC_PASSWORD"] == "a=b c"            # "=" and spaces kept in the value
    assert vals["SVC_QUOTED"] == "q v"
    assert "SVC_TEMPLATE" not in vals                 # files starting with "_" are templates


def test_environment_wins_and_empty_is_unset(tmp_path, monkeypatch):
    f = _folder(tmp_path)
    monkeypatch.delenv("SVC_USER", raising=False)
    assert cr.get("SVC_USER", folder=f) == "alice"
    monkeypatch.setenv("SVC_USER", "bob")
    assert cr.get("SVC_USER", folder=f) == "bob"
    assert cr.get("SVC_EMPTY", "dflt", folder=f) == "dflt"
    assert cr.get("SVC_MISSING", folder=f) is None


def test_secrets_dir_from_env(tmp_path, monkeypatch):
    monkeypatch.setenv(cr.ENV_VAR, str(tmp_path))
    assert cr.secrets_dir() == tmp_path
    monkeypatch.delenv(cr.ENV_VAR)
    assert cr.secrets_dir() == Path.home() / ".lor_mait" / "secrets"


def test_secrets_folder_is_outside_the_repository():
    d = cr.secrets_dir().resolve()
    assert ROOT.resolve() not in (d, *d.parents)


def test_old_name_alias():
    import relay_align.lab.credentials as old
    assert old is cr
