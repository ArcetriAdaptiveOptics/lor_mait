"""SessionStart (start and after a compaction): date and day folders, OFFLINE mode, open questions for the user and
the rules that must not be lost. Adapted from kit_claude_code_banco_LOR (7 Nov 2026)."""
from __future__ import annotations

import datetime as dt
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from _common import ROOT, emit, load_policy, offline, read_input  # noqa: E402


def open_questions(path: Path, limit: int = 8):
    if not path.exists():
        return []
    qs = []
    text = re.sub(r"<!--.*?-->", "", path.read_text(encoding="utf-8", errors="replace"), flags=re.S)
    for line in text.splitlines():
        m = re.match(r"^\s*#{2,3}\s*(Q-\d+.*)$", line)
        if m and "[closed]" not in line.lower():
            qs.append(m.group(1).strip())
    return qs[:limit] + ([f"... and {len(qs) - limit} more"] if len(qs) > limit else [])


def main() -> None:
    data = read_input()
    pol = load_policy()
    today = dt.datetime.now().strftime("%Y%m%d")          # local clock = CET/CEST on the lab PC (rule 1)
    log_dir = pol.get("session_log_dir", "logs")
    lines = [f"Today (local CET/CEST): {today}. New outputs: data/{today}/<topic>/ ; day log: {log_dir}/{today}_session.md."]
    if offline(pol):
        lines.append("OFFLINE MODE (.claude/OFFLINE): no command to the bench hardware, analysis of stored data only.")
    qs = open_questions(ROOT / pol.get("questions_file", "notes/open_questions.md"))
    if qs:
        lines.append("Open questions for the user (do not repeat them, continue on the rest):")
        lines += [f"- {q}" for q in qs]
    if data.get("source") == "compact":
        lines.append("Context compacted: re-read CLAUDE.md (bench recap, rules 1-11), today's day log and "
                     "notes/open_questions.md before going on.")
    lines.append("Reminder: a number that does not add up -> skill discrepancy-triage; combining or converting data of "
                 "different sources -> conventions-audit; designing or judging a measurement -> measurement-protocol; "
                 "before writing a conclusion -> subagent independent-reviewer. Configuration files: keep a dated copy "
                 "before changing them.")
    emit({"hookSpecificOutput": {"hookEventName": "SessionStart", "additionalContext": "\n".join(lines)}})


if __name__ == "__main__":
    main()
