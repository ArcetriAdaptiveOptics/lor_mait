# Day scripts (git mirror)

Copies of every `*.py`, `*.sh`, `*.bat` and `*.ps1` written in `data/YYYYMMDD/<topic>/`. Same relative path:
`data/20261202/fn_campaign/p2_run_v8.py` → `scripts/day_code/20261202/fn_campaign/p2_run_v8.py`.
`data/` is not committed, so this folder is how git keeps the day code (user, 2 Dec 2026, before a change of workstation).
These copies are a **backup, not working copies**. The scripts find the repository root from their place in `data/`,
so to run one, copy it back to the same path under `data/`. Refresh with `python scripts/sync_day_code.py` before each
backup commit.
