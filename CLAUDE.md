# relay_align: where files go

The repository is split by what a file *is*. Decide by this table before writing any file, then follow the rules below.

| folder | contents | written by |
|---|---|---|
| `logs/` | **only** the chronological session notes `logs/YYYYMMDD_session.md` (one per CET day), plus older thematic session notes (`YYYYMMDD_<topic>.md`) | the agent, during the day |
| `reports/` | clean **per-topic** reports (`reports/<topic>/<topic>.md`, the HTML/PDF built from them, `reports/<topic>/fig/`), `reports/archive/` = reports sent earlier (frozen) | the agent, at the end of each day |
| `reports/claims.md` | the **claims register**: every conclusion with ID C-xx, status, evidence (log § + script + data path), history; "State of knowledge" at the top; actions A-x. **Read it before stating anything about the bench** | writing session |
| `reports/plans/` | plans of a bench session, `YYYYMMDD_<what>.md`, written before it | writing (or bench) session |
| `reports/tasks/` | briefs for separate sessions, `YYYYMMDD_<topic>.md` | writing session |
| `reports/summaries/` | phase summaries, `YYYYMMDD.md` | writing session |
| `review/` | independent reviews `review_YYYYMMDD_<scope>.md` (instructions and prompt in `review/README.md`), reviewer scripts and outputs in `review/checks/`; `commento_report_output_fnumber.md` = external review of 28 Oct | review session only (answers by the writing session) |
| `references/` | inputs we did not produce: Zemax models (`references/zemax/`, never committed), datasheets, manuals, the MAIT plan, conventions notes, paper templates | user / agent copies them in |
| `data/YYYYMMDD/` | everything measured or computed that day: camera frames (GC1350, Alvium), SHS frames / maps, FITS / npy / json results, figures, the analysis scripts of that day **next to their outputs**, run folders of the bench tools (`YYYYMMDD_HHMMSS_<tag>/`) | scripts and the agent |
| `zemax/` | **all OpticStudio models in one place**: copies `YYYYMMDD_<name>.zmx/.ZDA` of the models written in `data/YYYYMMDD/zemax/`, the external originals in `zemax/originals/`, index and current reference in `zemax/README.md` (only the README is committed). Every new model is copied here and gets a row in the README; files here are not edited | agent |
| `data/cam2/` | FARO CAM2 files (`.fcdx`, `.igs`) as exported, original names | user |
| `data/photos/` | phone photos of the bench (`PXL_<UTC time>.jpg`, original names) | user |
| `bench/` | DM calibration inputs used by the code (KL basis, IM, flats `flatPosition.fits`, `ZernikeCmd.fits`) | stays: code reads it |
| `lab/` | configuration only (`lab_config.yaml`, crosshairs, GC pupil reference, environment) | code / user |
| `scripts/`, `relay_align/`, `tests/`, `guide/`, `docs/` | reusable code, the student guide and its generated docs (`docs/guide`, `docs/report`, `docs/ZOSPY_KNOWHOW.md`, tracked in git) | developers |
| `tools/` | double-click launchers of the interactive bench tools (`alvium_crosshair.bat`, `gc_stage.bat`, `dm_flat.bat`, shared `_env.bat`); the code lives in `relay_align/lab/`; see `tools/README.md`. New operator tools go here, not in the repo root | developers |
| `out/` | old scratch of the simulator (12 Oct); do not add to it | - |
| **LAS** (shared Drive) `G:\Drive condivisi\MORFEO\WORKING AREA\PN0 - LOR WFS MODULE\MAIT\Lor Ao Simulator
elay_align\` | reviewer-ready copy of the reports and of their evidence: reports (md/html/pdf/fig), claims, logs, Zemax, references, photos, CAM2 and, per claim, the day scripts with the inputs they read and the outputs they write (selection in `reports/las_manifest.yaml`), `README.md`, `MANIFEST.csv`, a zip of the code. Readable from home and phone, **visible to the MORFEO colleagues**. Never edited by hand; the other folders of `Lor Ao Simulator\` are not touched | `scripts/backup_las.py` only |

## Rules
1. **Dates.** Check the clock first. The CET/CEST day of the measurement decides the folder: `data/YYYYMMDD/` and
   `logs/YYYYMMDD_session.md`. Never append a new day to an older log or folder.
2. **Logs hold text, not data.** Never save images, FITS, npy or json in `logs/`. Embed figures in the log with a relative
   link to `data/`: `![caption](../data/20261028/otf/psf_fit.png)`. Refer to code and run folders as
   `data/YYYYMMDD/...` (root-relative, in backticks).
3. **One topic subfolder per experiment inside the day**: `data/YYYYMMDD/<topic>/` (e.g. `otf/`, `dm_sharpness/`,
   `shs_mask/`, `zemax/`). Scripts of the day live there and write their outputs next to themselves
   (`OUT = Path(__file__).resolve().parent`; `ROOT = OUT.parents[2]` from `data/YYYYMMDD/<topic>/`).
   A script reused on another day is copied into that day's folder or, if it is general, moved to `scripts/`.
4. **Bench tools** (`dm_hold`, `kl_flatten_shs`, `bench_snapshot`, the viewers, the guided procedure...) write run
   folders to `data/YYYYMMDD/YYYYMMDD_HHMMSS_<tag>/` (`session.log_dir: data` in `lab/lab_config.yaml`).
   New code must do the same: `ROOT / cfg["session"]["log_dir"] / stamp[:8] / f"{stamp}_<tag>"`.
   Only markdown notes written by tools go to `logs/`.
5. **Raw frames are kept as FITS** with the stage / encoder position and the exposure in the header when available.
   Do not overwrite earlier data: every acquisition gets its own time-stamped name.
6. **References** are read-only inputs. Zemax: work on a copy in `data/YYYYMMDD/zemax/` if a file has to be changed;
   never modify `references/zemax/*.zmx`. A new external document goes to `references/` with its original name.
7. **Reports** (`reports/<topic>/`): rewritten from the logs, organised by topic, not by day. Only verified numbers
   (measured, or OpticStudio); own computations labelled as such; figures copied into `reports/<topic>/fig/` (reports
   must not depend on `data/` paths); every number traceable to its log section (`logs/YYYYMMDD_session.md §n`).
   Index and topic list: `reports/README.md`.
8. **End of each working day** (standing request of the user, 28 Oct 2026): fold the day's log into the topic reports
   (new results, superseded values marked) and into `reports/claims.md` (new claims, history lines, actions), rebuild
   the HTML and PDF of every report that changed (`python reports/build_reports.py`, run from PowerShell: from Git Bash Edge silently writes no PDF), publish them as artifacts, send
   the user the links, then **the LAS backup** (below) and the git backup commit (below).
9. **Moving or renaming** files: update every reference (logs, reports, scripts). Run folders in use by a running
   process (e.g. a `dm_hold` watching its STOP file) are not moved until the process ends.
10. Other bench's devices (Manta G-419B, Goldeye G-130, ALPAO BAX751 at 192.168.34.100) are never touched; select our
    devices by explicit ID / IP (GC1350 192.168.34.111, Alvium 192.168.35.114, DM BAX699 192.168.34.112; K-Cubes by
    serial behind the EX6002 USB server 192.168.34.115: KDC101 stage 27005591, KSC101 shutter 68800503).
11. **Corrections in the open.** A wrong statement is never deleted silently: a dated "**Correction (HH:MM, ...)**" under
    it in the log, a dated line at the top of the report, a history line on the claim (status REFUTED / SUPERSEDED).

Reorganisation of 28 Oct 2026: `scripts/reorganise_20261028.py` (logs/<day> -> data/<day>, docs -> references,
lab/cam2 and photos -> data, docs/reports -> reports/archive; references rewritten). Backup of the old layout:
`C:\Users\labot\git\relay_align_backup_20261028`.

## Roles (user decision, 30 Oct 2026)

Three kinds of session, with hard boundaries:
- **Bench session**: the only one that opens instruments (DM BAX699, Alvium, GC1350, SHS / SHSWorks, MTS50, shutter KSC101). Writes
  `logs/` and `data/` (and saved flats in `bench/`, `.fits` + `.json` provenance). **One hardware owner at a time**:
  on 29 Oct two programs held the DM and the first to close reset it to zero. Never change SHSWorks settings or the
  SHS integration time from code; Kinesis closed when scripts use the stage; analysis scripts reset the DM to zero
  when they exit, so re-hold a command afterwards.
- **Writing session**: reads `logs/` and `data/` (may re-run analysis scripts on stored data), writes `reports/`
  (topic reports, `claims.md`, plans, tasks, summaries), answers reviews. Never opens instruments.
- **Review session**: clean context; reads `reports/` and their sources, may re-run analysis scripts on stored data
  read-only; writes only in `review/`. Never in the lab, never edits reports.

One session may be bench + writing when the user says so; the review is always a separate session.
Working method (plans, logs, claims, review, briefs): project skill `.claude/skills/relay-align-workflow/`
(preferred here over the generic `lab-experiment-workflow`).

## LAS backup on the shared Drive (user policy, 3 Nov 2026)

Code goes to git; the output of the code and the data reduction go to the MORFEO shared Drive (`backup.las_dir` in
`lab/lab_config.yaml`), so that the user can read them from home and phone and an external reviewer can verify every
result of the reports. Only what serves that: files a report or a claim relies on (unused or out-of-date data stay in
the lab `data/`), every file either cited in a report or with a self-explaining name.
- The selection is `reports/las_manifest.yaml` (writing session, like `claims.md`): when a report or claim cites new
  data, add the script, the inputs it reads and the outputs it writes. SUPERSEDED/REFUTED evidence stays only while
  a report still shows the old value.
- `python scripts/backup_las.py --dry-run`, then `python scripts/backup_las.py` (end of day, after the report rebuild,
  before the git commit; or when the user asks). The lint fails if a `data/...` / `logs/...` path cited in the reports
  is missing or not in the manifest; `.npy` > 20 MB needs `allow_large: true`.
- Files dropping out of the manifest go to `_superseded/YYYYMMDD/` in the destination, never deleted; nothing outside
  `relay_align\` on the shared Drive is touched.

## Git backup (user policy, 30 Oct 2026)

Private GitHub remote `origin`, branch `main`. Back up the light, important material: code (`relay_align/`,
`scripts/`, `tools/`, `tests/`), config (`lab/`, `bench/`), reports (Markdown + `fig/`, `claims.md`, `plans/`,
`tasks/`, `summaries/`, `archive/`; **not** the regenerable `reports/<topic>/*.html` / `*.pdf`), `review/`, `docs/`,
`guide/`, `CLAUDE.md`, `.claude/skills/`, `README.md`, `pyproject.toml`. **Never** `data/`, `logs/`, `references/`,
Zemax files (`.gitignore` enforces these), nor new files in `out/` (not ignored, because its 23 simulator files of
12 Oct are tracked: just do not add to it). A backup commit at the end of each working day (after the report rebuild) or when the user asks; separate
commits for code and documents when practical; check `git status --short` for large files before committing.
