"""PreToolUse guard of the bench (configuration: .claude/lab_policy.json). Adapted from kit_claude_code_banco_LOR.

1. protected_paths: never edited, written or deleted by the agent -> deny.
2. config_history: configuration files still being tuned (golden.yaml, lab_config.yaml, ...) may be changed, but the
   agent gets a warning to keep a dated copy of the previous version first (user decision, 7 Nov 2026).
3. hardware_markers: only when .claude/OFFLINE exists, commands that look like they drive the bench are denied.
   Without OFFLINE nothing is asked: the bench session works as authorised by the user (decision 7 Nov 2026).
"""
from __future__ import annotations

import re
import shlex
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from _common import ROOT, emit, load_policy, matches, offline, read_input, rel_posix  # noqa: E402

EDIT_TOOLS = {"Edit", "Write", "MultiEdit", "NotebookEdit"}
SHELL_TOOLS = {"Bash", "PowerShell"}
# commands that write / delete their path arguments (copies FROM a protected file stay allowed)
WRITE_VERBS = re.compile(
    r"(^|[\s;&|(])(rm|rmdir|del|erase|mv|move|ren|rename|truncate|tee|"
    r"remove-item|move-item|rename-item|set-content|add-content|out-file|clear-content)(\s|$)"
    r"|sed\s+-i|\.write_|open\([^)]*['\"][wa]", re.IGNORECASE)
# shell redirection: only the target after > / >> is written (not 2>&1)
REDIRECT = re.compile(r"(?<![0-9&])>>?\s*(\"[^\"]+\"|'[^']+'|[^\s;&|>]+)")
PY_CALL = re.compile(r"(?:^|[\s;&|(\"'])(?:python3?|py)(?:\.exe)?\s+(.+)", re.IGNORECASE)
CD = re.compile(r"(?:^|[\s;&|(])(?:cd|pushd|set-location)\s+(\"[^\"]+\"|'[^']+'|[^\s;&|]+)", re.IGNORECASE)


def decide(kind: str, reason: str) -> None:
    emit({"hookSpecificOutput": {"hookEventName": "PreToolUse",
                                 "permissionDecision": kind,
                                 "permissionDecisionReason": reason}})
    sys.exit(0)


def warn(text: str) -> None:
    emit({"systemMessage": text,
          "hookSpecificOutput": {"hookEventName": "PreToolUse", "additionalContext": text}})
    sys.exit(0)


def tokens(cmd: str):
    try:
        return shlex.split(cmd, posix=False)
    except ValueError:
        return cmd.split()


def _locate(name: str, cmd: str, cwd: str | None) -> Path:
    """Find the script also when the command first does 'cd folder'."""
    p = Path(name)
    if p.is_absolute():
        return p
    base = Path(cwd or ROOT)
    cands = [base / p, ROOT / p]
    cur = base
    for m in CD.finditer(cmd):
        d = Path(m.group(1).strip("\"'"))
        cur = d if d.is_absolute() else cur / d
        cands.append(cur / p)
    for c in reversed(cands):
        if c.exists():
            return c
    return cands[0]


def _read(p: Path) -> str:
    try:
        return p.read_text(encoding="utf-8", errors="replace")
    except Exception:
        return ""


def python_targets(cmd: str, cwd: str | None):
    """[(label, text)] of the code the Python command will run (script, -m module, -c code)."""
    out = []
    for m in PY_CALL.finditer(cmd):
        args = tokens(m.group(1))
        i = 0
        while i < len(args):
            a = args[i].strip("\"'")
            if a == "-c" and i + 1 < len(args):
                out.append(("python -c", args[i + 1]))
                break
            if a == "-m" and i + 1 < len(args):
                mod = args[i + 1].strip("\"'")
                cand = _locate(mod.replace(".", "/") + ".py", cmd, cwd)
                if cand.exists():
                    out.append((rel_posix(str(cand), cwd), _read(cand)))
                break
            if a.startswith("-"):
                i += 1
                continue
            if a.lower().endswith(".py"):
                p = _locate(a, cmd, cwd)
                out.append((rel_posix(str(p), cwd), _read(p)))
            break
    return out


def _path_tokens(cmd: str):
    for t in tokens(cmd):
        t = t.strip("\"'").rstrip(";")
        if any(ch in t for ch in "/\\."):
            yield t


def main() -> None:
    data = read_input()
    tool = data.get("tool_name", "")
    tin = data.get("tool_input", {}) or {}
    cwd = data.get("cwd")
    pol = load_policy()
    protected = pol.get("protected_paths", {}).get("patterns", [])
    hist = pol.get("config_history", {})
    hist_pats = hist.get("patterns", [])
    hist_msg = hist.get("message", "Keep a dated copy of the previous version before changing a configuration file.")

    if tool in EDIT_TOOLS:
        path = tin.get("file_path") or tin.get("notebook_path") or ""
        rel = rel_posix(path, cwd) if path else ""
        hit = matches(rel, protected) if path else None
        if hit:
            decide("deny", f"'{path}' is protected (lab_policy.json: {hit}). Do not modify it: write results to a new "
                           "folder data/YYYYMMDD/<topic>/, or propose the change in notes/open_questions.md.")
        if path and matches(rel, hist_pats):
            warn(f"Configuration file '{path}': {hist_msg}")
        sys.exit(0)

    if tool not in SHELL_TOOLS:
        sys.exit(0)
    cmd = tin.get("command", "") or ""

    # 1) protected files touched by writing / deleting commands; configuration files: history warning
    targets = [m.group(1).strip("\"'") for m in REDIRECT.finditer(cmd)]
    if WRITE_VERBS.search(cmd):
        targets += list(_path_tokens(cmd))
    for t in targets:
        if matches(rel_posix(t, cwd), protected):
            decide("deny", f"The command writes or deletes '{t}', which is protected (lab_policy.json). "
                           "Work on a copy in a new folder.")
    for t in targets:
        if matches(rel_posix(t, cwd), hist_pats):
            warn(f"The command may change the configuration file '{t}': {hist_msg}")

    # 2) hardware: only in OFFLINE mode
    if not offline(pol):
        sys.exit(0)
    hw = pol.get("hardware_markers", {})
    markers = [m.lower() for m in hw.get("patterns", [])]
    always = hw.get("scripts_always_hardware", [])
    found = [m for m in markers if m in cmd.lower()]
    for label, text in python_targets(cmd, cwd):
        if matches(label, always):
            found.append(label)
        tl = text.lower()
        found += [f"{m} (in {label})" for m in markers if m in tl]
    if found:
        what = ", ".join(sorted(set(found))[:6])
        decide("deny", f"OFFLINE mode (.claude/OFFLINE exists): the command looks like it drives the bench ({what}). "
                       "Do not run it. Continue with offline analysis and write the measurement you would propose in "
                       "the plan or in notes/open_questions.md.")
    sys.exit(0)


if __name__ == "__main__":
    main()
