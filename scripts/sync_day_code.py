"""Mirror the day scripts of data/ into scripts/day_code/ so that git backs them up (user, 2 Dec 2026: "committa tutto
il software creato", before a change of workstation).

data/ is never committed (.gitignore, CLAUDE.md "Git backup"), but the analysis and acquisition scripts of each day
live there, next to their outputs (CLAUDE.md rule 3). This script copies every *.py, *.sh, *.bat and *.ps1 under
data/ (no __pycache__, nothing else) to scripts/day_code/<same path below data/>, so that
data/20261202/fn_campaign/p2_run_v8.py -> scripts/day_code/20261202/fn_campaign/p2_run_v8.py.
The copies are a backup, not the place to run from: the scripts compute ROOT from their position in data/YYYYMMDD/<topic>/.
To restore on a new workstation, copy them back to data/ (same relative path). Files deleted from data/ stay in the mirror.
usage: python scripts/sync_day_code.py [--dry-run]
"""
import argparse
import shutil
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SRC, DST = ROOT / "data", ROOT / "scripts" / "day_code"
EXT = {".py", ".sh", ".bat", ".ps1"}


def main():
    ap = argparse.ArgumentParser(); ap.add_argument("--dry-run", action="store_true"); a = ap.parse_args()
    new = upd = same = 0
    for f in sorted(SRC.rglob("*")):
        if not f.is_file() or f.suffix.lower() not in EXT or "__pycache__" in f.parts:
            continue
        d = DST / f.relative_to(SRC)
        if d.exists() and d.read_bytes() == f.read_bytes():
            same += 1; continue
        if d.exists():
            upd += 1
        else:
            new += 1
        if not a.dry_run:
            d.parent.mkdir(parents=True, exist_ok=True); shutil.copy2(f, d)
    print(f"{'dry run: ' if a.dry_run else ''}{new} new, {upd} updated, {same} unchanged -> {DST}")


if __name__ == "__main__":
    main()
