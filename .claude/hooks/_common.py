"""Helpers shared by the bench hooks. Standard library only: runs with any Python 3.8+.
Adapted from kit_claude_code_banco_LOR (7 Nov 2026)."""
from __future__ import annotations

import fnmatch
import json
import os
import sys
from pathlib import Path

HOOK_DIR = Path(__file__).resolve().parent
ROOT = Path(os.environ.get("CLAUDE_PROJECT_DIR") or HOOK_DIR.parent.parent).resolve()


def read_input() -> dict:
    try:
        raw = sys.stdin.buffer.read().decode("utf-8", errors="replace")
        return json.loads(raw) if raw.strip() else {}
    except Exception:
        return {}


def load_policy() -> dict:
    p = ROOT / ".claude" / "lab_policy.json"
    try:
        return json.loads(p.read_text(encoding="utf-8"))
    except Exception as e:  # a broken policy must be reported, not silently ignored
        emit({"systemMessage": f"lab_policy.json unreadable ({e}): the bench checks are not active."})
        sys.exit(0)


def rel_posix(path: str, cwd: str | None = None) -> str:
    """Path relative to the repo root, with '/' (also on Windows), lower case for matching."""
    p = Path(path)
    if not p.is_absolute():
        p = Path(cwd or ROOT) / p
    try:
        p = p.resolve()
    except Exception:
        pass
    try:
        s = p.relative_to(ROOT).as_posix()
    except ValueError:
        s = p.as_posix()
    return s.lower()


def matches(relpath: str, patterns) -> str | None:
    for pat in patterns:
        pl = pat.lower()
        if fnmatch.fnmatch(relpath, pl):
            return pat
        if pl.startswith("**/") and fnmatch.fnmatch(relpath, pl[3:]):
            return pat
    return None


def emit(obj: dict) -> None:
    sys.stdout.write(json.dumps(obj, ensure_ascii=False))
    sys.stdout.flush()


def offline(policy: dict) -> bool:
    return (ROOT / policy.get("offline_flag_file", ".claude/OFFLINE")).exists()
