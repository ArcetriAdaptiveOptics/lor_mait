"""PostToolUse (Edit / Write / MultiEdit): if the edited file matches a rule of checks_on_edit in lab_policy.json,
run its check command from the repo root. On failure the agent gets the output and must fix the code before going
on (never change a test because it fails: explain it). Adapted from kit_claude_code_banco_LOR (7 Nov 2026)."""
from __future__ import annotations

import subprocess
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from _common import ROOT, emit, load_policy, matches, read_input, rel_posix  # noqa: E402


def main() -> None:
    data = read_input()
    tin = data.get("tool_input", {}) or {}
    path = tin.get("file_path") or tin.get("notebook_path")
    if not path:
        sys.exit(0)
    rel = rel_posix(path, data.get("cwd"))
    pol = load_policy()
    cfg = pol.get("checks_on_edit", {})
    timeout = int(cfg.get("timeout_s", 300))
    failures, notes = [], []
    for rule in cfg.get("rules", []):
        if not matches(rel, [rule["glob"]]):
            continue
        req = rule.get("requires")
        if req and not (ROOT / req).exists():
            notes.append(f"You edited {rel}: its check ({rule.get('why', '')}) needs '{req}', which does not exist.")
            continue
        try:
            r = subprocess.run(rule["command"], shell=True, cwd=str(ROOT), capture_output=True,
                               text=True, timeout=timeout, encoding="utf-8", errors="replace")
            ok, out = r.returncode == 0, (r.stdout + "\n" + r.stderr).strip()
        except subprocess.TimeoutExpired:
            ok, out = False, f"timeout after {timeout} s"
        if ok:
            notes.append(f"Check passed after editing {rel}: {rule['command']}")
        else:
            failures.append(f"### {rule['command']}\nWhy: {rule.get('why', '')}\n{out[-3000:]}")
    if failures:
        emit({"decision": "block",
              "reason": f"The edit of {rel} made the bench checks fail. Fix it before going on; if you think the test "
                        "is wrong, do not change it: explain it to the user.\n\n" + "\n\n".join(failures)})
    elif notes:
        emit({"hookSpecificOutput": {"hookEventName": "PostToolUse", "additionalContext": "\n".join(notes)}})
    sys.exit(0)


if __name__ == "__main__":
    main()
