# lor_mait: where files go

MORFEO LOR WFS module MAIT work at INAF-Arcetri, on two benches. **Read the bench file before any bench action:**
- **LAS** (LOR AO Simulator, MAIT plan PN0-SEq-04): folder `las/`, bench recap in `las/CLAUDE.md`.
- **Dummy LOR** (REF WFS and LO WFS dummy): folder `dummy_wfs/`, bench recap in `dummy_wfs/CLAUDE.md`.

Logs, reports, claims, reviews, open questions and day data are **common** to both benches. The plan of the work is
the MAIT plan, `docs/reference/E-MAO-PN0-INA-PLA-001_03 MORFEO LOR WFS Module MAIT Plan.md`.

This repository was `relay_align` until 4 Dec 2026 (`https://github.com/mbonaglia/relay_align`, tag `pre-lor_mait`).
Old import paths (`relay_align.lab.*`), `python -m relay_align.lab.<tool>` and `python scripts/<name>.py` still work
(compatibility package `relay_align/`, forwarders in `scripts/`); new code imports `lor_mait`.

The repository is split by what a file *is*. Decide by this table before writing any file, then follow the rules below.

| folder | contents | written by |
|---|---|---|
| `logs/` | **only** the chronological session notes `logs/YYYYMMDD_session.md` (one per CET day, both benches; every section names its bench), plus older thematic session notes (`YYYYMMDD_<topic>.md`) | the agent, during the day |
| `reports/` | clean **per-topic** reports (`reports/<topic>/<topic>.md`, the HTML/PDF built from them, `reports/<topic>/fig/`), `reports/archive/` = reports sent earlier (frozen); `reports/README.md` gives the bench of each topic | the agent, at the end of each day |
| `reports/claims.md` | the **claims register**: every conclusion with ID C-xx, status, evidence (log § + script + data path), history; "State of knowledge" at the top; actions A-x. **Read it before stating anything about a bench** | writing session |
| `reports/plans/` | plans of a bench session, `YYYYMMDD_<what>.md`, written before it | writing (or bench) session |
| `reports/tasks/` | briefs for separate sessions, `YYYYMMDD_<topic>.md` | writing session |
| `reports/summaries/` | phase summaries, `YYYYMMDD.md` | writing session |
| `review/` | independent reviews `review_YYYYMMDD_<scope>.md` (instructions and prompt in `review/README.md`), reviewer scripts and outputs in `review/checks/` (historical: they read the relay_align paths of the commit they reviewed); `commento_report_output_fnumber.md` = external review of 28 Oct | review session only (answers by the writing session) |
| `references/` | inputs we did not produce: datasheets, manuals, conventions notes, paper templates (**not versioned**) | user / agent copies them in |
| `docs/reference/` | project documents of reference, versioned: the MAIT plan E-MAO-PN0-INA-PLA-001 | user |
| `docs/` | general method: `ZOSPY_KNOWHOW.md` | developers |
| `data/YYYYMMDD/` | everything measured or computed that day on either bench: camera frames, SHS frames / maps, FITS / npy / json results, figures, the analysis scripts of that day **next to their outputs**, run folders of the bench tools (`YYYYMMDD_HHMMSS_<tag>/`) (not versioned) | scripts and the agent |
| `data/cam2/`, `data/photos/` | FARO CAM2 files and phone photos of the benches, original names | user |
| `las/` | LAS bench: `README.md` (what it is), `CLAUDE.md` (bench recap), `zemax/` (all LAS OpticStudio models, versioned: dated copies `YYYYMMDD_<name>.zmx/.ZDA`, external originals in `zemax/originals/`, index in `zemax/README.md`; files are not edited, every new model is copied here with a README row), `docs/` (student guide, alignment report), `config/` (was `lab/`: `lab_config.yaml`, crosshairs, GC pupil reference, environment, frozen SHS configuration `shs_golden/`, `history/`), `calibration/` (was `bench/`: DM KL basis, IM, flats, `ZernikeCmd.fits`, Zemax bench yaml), `sim/` (was `out/`: simulator outputs of 12 Oct, do not add to it), `scripts/` (LAS bench and analysis scripts), `tools/` (double-click launchers, shared `_env.bat`; see `las/tools/README.md`) | developers / code / user |
| `dummy_wfs/` | Dummy LOR bench: `README.md`, `CLAUDE.md`, `zemax/`, `docs/`, `config/` (`lab_config.yaml`, `history/`), `scripts/`, `tools/` | developers / code / user |
| `lor_mait/` | the Python package: `paths.py` (root, configuration and run folders), `common/` (Vimba camera, analysis, darks, shutter, GUI helpers), `model/` (Zemax model, sensitivity, Monte Carlo), `las/` (LAS drivers, viewers, guided procedure, vendor SDKs), `dummy_wfs/` | developers |
| `relay_align/` | compatibility package only (old import paths -> `lor_mait`); never add code here | - |
| `scripts/` | common infrastructure (`backup_las.py`, `sync_day_code.py`, `day_code/` = mirror of the day scripts of `data/`) and forwarders of the moved scripts | developers |
| `tests/`, `notes/` | tests (no hardware); `notes/open_questions.md` (format below) | developers / agent / user |
| **LAS** (shared Drive) `G:\Drive condivisi\MORFEO\WORKING AREA\PN0 - LOR WFS MODULE\MAIT\Lor Ao Simulator\lor_mait\` (on an English Windows `G:\Shared drives\...`) | reviewer-ready copy of the reports and of their evidence: reports (md/html/pdf/fig), claims, logs, Zemax, references, photos, CAM2 and, per claim, the day scripts with the inputs they read and the outputs they write (selection in `reports/las_manifest.yaml`), `README.md`, `MANIFEST.csv`, a zip of the code. Readable from home and phone, **visible to the MORFEO colleagues**. Never edited by hand; the other folders of `Lor Ao Simulator\` (including the frozen `relay_align\` copy) are not touched | `scripts/backup_las.py` only |

## Rules
1. **Dates.** Check the clock first. The CET/CEST day of the measurement decides the folder: `data/YYYYMMDD/` and
   `logs/YYYYMMDD_session.md`. Never append a new day to an older log or folder.
2. **Logs hold text, not data.** Never save images, FITS, npy or json in `logs/`. Embed figures in the log with a relative
   link to `data/`: `![caption](../data/20261028/otf/psf_fit.png)`. Refer to code and run folders as
   `data/YYYYMMDD/...` (root-relative, in backticks). **Logs must be understandable without having followed the
   work** (user, 7 Nov 2026). Every section opens with an "In plain words" paragraph: what was asked, what was done,
   what came out, what it means, what comes next. No symbols, script names or run codes in that paragraph. The
   technical details follow it, with every symbol defined.
3. **One topic subfolder per experiment inside the day**: `data/YYYYMMDD/<topic>/` (e.g. `otf/`, `dm_sharpness/`,
   `shs_mask/`, `zemax/`). Scripts of the day live there and write their outputs next to themselves
   (`OUT = Path(__file__).resolve().parent`; `ROOT = OUT.parents[2]` from `data/YYYYMMDD/<topic>/`).
   A script reused on another day is copied into that day's folder or, if it is general, moved to
   `las/scripts/`, `dummy_wfs/scripts/` or (reusable code) `lor_mait/`.
4. **Bench tools** (`dm_hold`, `kl_flatten_shs`, `bench_snapshot`, the viewers, the guided procedure...) write run
   folders to `data/YYYYMMDD/YYYYMMDD_HHMMSS_<tag>/` (`session.log_dir: data` in `las/config/lab_config.yaml` and `dummy_wfs/config/lab_config.yaml`).
   New code must do the same: `lor_mait.paths.run_dir("<tag>", cfg)`. Topic and tag names say the bench when it is
   not obvious, and the log always does (e.g. `data/20261204/alvium_jumbo/` is Dummy LOR).
   Only markdown notes written by tools go to `logs/`.
5. **Raw frames are kept as FITS** with the stage / encoder position and the exposure in the header when available.
   Do not overwrite earlier data: every acquisition gets its own time-stamped name.
6. **References** are read-only inputs. Zemax: work on a copy in `data/YYYYMMDD/zemax/` if a file has to be changed;
   never modify the external originals in `las/zemax/originals/`. A new external document goes to `references/` with
   its original name (not versioned); documents of the project itself (the MAIT plan) go to `docs/reference/`
   (versioned).
7. **Reports** (`reports/<topic>/`): rewritten from the logs, organised by topic, not by day. Only verified numbers
   (measured, or OpticStudio); own computations labelled as such; figures copied into `reports/<topic>/fig/` (reports
   must not depend on `data/` paths); every number traceable to its log section (`logs/YYYYMMDD_session.md §n`).
   Index and topic list: `reports/README.md`. **Written for a mid-level researcher who has not followed the work**
   (user, 5 Nov 2026): glossary of every parameter and quantity in §2, every method explained step by step before
   its results, every figure with a full numbered caption, no unexplained shorthand or code names; full rules in
   `.claude/skills/lor-mait-workflow/SKILL.md` ("Readability rules").
8. **End of each working day** (standing request of the user, 28 Oct 2026): fold the day's log into the topic reports
   (new results, superseded values marked) and into `reports/claims.md` (new claims, history lines, actions), rebuild
   the HTML and PDF of every report that changed (`python reports/build_reports.py`, run from PowerShell: from Git Bash Edge silently writes no PDF), publish them as artifacts, send
   the user the links, then **the LAS backup** (below) and the git backup commit (below).
9. **Moving or renaming** files: update every reference (logs, reports, scripts). Run folders in use by a running
   process (e.g. a `dm_hold` watching its STOP file) are not moved until the process ends.
10. Other bench's devices (Manta G-419B, Goldeye G-130, ALPAO BAX751 at 192.168.34.100) and the **Meross MSS425E** plug
    (same Meross account as the LAS plug MSS210) are never touched (never switched, never even sent a command); whether
    they form a third bench, distinct from Dummy LOR, is open (Q-005). Select our devices by explicit ID / IP: LAS
    (GC1350 192.168.34.111, DM BAX699 192.168.34.112; K-Cubes by serial behind the EX6002 USB server 192.168.34.115:
    KDC101 stage 27005591, KSC101 shutter 68800503); Dummy LOR (Alvium `DEV_000A471E5F3E` at 192.168.35.114).
11. **Corrections in the open.** A wrong statement is never deleted silently: a dated "**Correction (HH:MM, ...)**" under
    it in the log, a dated line at the top of the report, a history line on the claim (status REFUTED / SUPERSEDED).
12. **Configuration history** (user, 7 Nov 2026). Configuration files still being tuned (`las/config/shs_golden/golden.yaml`
    and `.par`, `las/config/lab_config.yaml`, the crosshair and GC pupil references, `dummy_wfs/config/lab_config.yaml`)
    may be changed, but never overwritten without history: first copy the current version to
    `<bench>/config/history/<name>_YYYYMMDD_HHMM.<ext>`, then change it, then
    write in the day log what changed, why, and the name of the copy. The guard hook prints this reminder.
13. **Every image says what it shows** (user, 17 Nov 2026). Each figure and each panel states in plain words, inside the
    image, which data it shows: date, configuration (field lens in / out, mask, source, DM state) and instrument, e.g.
    "17 Nov 2026, field lens in, HeNe". Never an internal tag (`fl_hene`, `rep6`, run stamps) as the only label. In a
    comparison every panel / curve is labelled with its date and condition, so that the reader can tell which is which
    without reading the caption; the caption repeats it.

## Checks, doubts and protections (from the kit `kit_claude_code_banco_LOR`, merged 7 Nov 2026)

- **Automatic cross-checks (project skills):** a number that does not add up, changes between sessions / sources /
  settings, or two instruments disagree -> `discrepancy-triage` **before** proposing explanations; combining,
  comparing or converting data of different sources, or touching a conversion function -> `conventions-audit`;
  designing a measurement, judging repeatability or significance -> `measurement-protocol`; before writing a
  conclusion as a result -> subagent `independent-reviewer` (quick check; the full review stays in `review/`).
- **Principles:** a number without uncertainty, N and conditions is not a result; prediction and success criterion
  written before looking at the data; absolute accuracy, repeatability and response to a known change are different
  things; the expected value goes through the same pipeline as the measurement; suspect conventions, units, indices,
  signs and settings before physics; every parameter written to an instrument is read back; a hypothesis is discarded
  with a number and considered in both directions.
- **When in doubt, do not stop:** decide whether the doubt blocks everything or one branch (almost always one
  branch); check conventions in code / docs / a synthetic test first; if it stays open, add it to
  `notes/open_questions.md` and continue:
  `## Q-NNN <question>` / `- Opened: YYYY-MM-DD · Context:` / `- Why it matters:` / `- Provisional assumption:` /
  `- If the assumption is wrong:`; the user answers below and adds `[closed]` to the title. Stop only if no useful
  step is possible without the answer, and then end with a summary of what was done and the open questions.
- **Never change a test because it fails**: fix the code, or explain why the test is wrong.
- **Hooks** (`.claude/settings.json`, `.claude/lab_policy.json`, `.claude/hooks/`; only the user edits them):
  `guard.py` denies edits / deletions of protected paths (calibration inputs and saved flats in `las/calibration/`, raw
  FITS / `.big` in `data/`, `references/`, `las/zemax/originals/`, `private/`, the hook configuration; copies from them are
  allowed) and warns before a configuration file is changed (rule 12); `post_edit_checks.py` runs the tests tied to
  a changed driver (`tests/test_conventions.py` for the Fringe -> Noll converters, `test_dm_modes`, `test_meross_plug`,
  `test_shs_golden`, `test_vimba_camera`, `test_ksc101`); `session_start.py` prints the date, the day folders, the
  open questions and these reminders. **No confirmation is asked for bench commands** (user decision, 7 Nov 2026).
- **OFFLINE mode:** when the file `.claude/OFFLINE` exists the user is not in the lab: every command whose text or
  Python script / module contains a hardware marker (driver modules, `lor_mait.las.devices` / `relay_align.lab.devices`,
  `vimba_camera`, the bench IPs, `meross`) is denied; analysis of stored data only. Create it with `New-Item .claude\OFFLINE`, remove it with
  `Remove-Item .claude\OFFLINE`. Day scripts that import `shs_robust` only to read files are also blocked then.

Reorganisations: 28 Oct 2026 `scripts/reorganise_20261028.py` (backup of the old layout
`C:\Users\labot\git\relay_align_backup_20261028`); 4 Dec 2026 move to `lor_mait` (git history kept, use
`git log --follow`; the old -> new folder of everything is in the table above and in `README.md`).

## Roles (user decision, 30 Oct 2026)

Three kinds of session, with hard boundaries:
- **Bench session**: the only one that opens instruments (LAS: DM BAX699, GC1350, SHS / SHSWorks, MTS50, shutter KSC101,
  USB webcam; Dummy LOR: Alvium, later S330, L505, G-034). Writes `logs/` and `data/` (and saved flats in
  `las/calibration/`, `.fits` + `.json` provenance). **One hardware owner at a time**:
  on 29 Oct two programs held the DM and the first to close reset it to zero. Never change SHSWorks settings or the
  SHS integration time from code; Kinesis closed when scripts use the stage; analysis scripts reset the DM to zero
  when they exit, so re-hold a command afterwards.
- **Writing session**: reads `logs/` and `data/` (may re-run analysis scripts on stored data), writes `reports/`
  (topic reports, `claims.md`, plans, tasks, summaries), answers reviews. Never opens instruments.
- **Review session**: clean context; reads `reports/` and their sources, may re-run analysis scripts on stored data
  read-only; writes only in `review/`. Never in the lab, never edits reports.

One session may be bench + writing when the user says so; the review is always a separate session.
Working method (plans, logs, claims, review, briefs): project skill `.claude/skills/lor-mait-workflow/`
(preferred here over the generic `lab-experiment-workflow`).

## LAS backup on the shared Drive (user policy, 3 Nov 2026)

Code goes to git; the output of the code and the data reduction go to the MORFEO shared Drive (`backup.las_dir` in
`las/config/lab_config.yaml`; since 4 Dec 2026 the folder `Lor Ao Simulator\lor_mait\`, the old `relay_align\`
copy stays frozen), so that the user can read them from home and phone and an external reviewer can verify every
result of the reports. Only what serves that: files a report or a claim relies on (unused or out-of-date data stay in
the lab `data/`), every file either cited in a report or with a self-explaining name.
- The selection is `reports/las_manifest.yaml` (writing session, like `claims.md`): when a report or claim cites new
  data, add the script, the inputs it reads and the outputs it writes. SUPERSEDED/REFUTED evidence stays only while
  a report still shows the old value.
- `python scripts/backup_las.py --dry-run`, then `python scripts/backup_las.py` (end of day, after the report rebuild,
  before the git commit; or when the user asks). The lint fails if a `data/...` / `logs/...` path cited in the reports
  is missing or not in the manifest; `.npy` > 20 MB needs `allow_large: true`.
- Files dropping out of the manifest go to `_superseded/YYYYMMDD/` in the destination, never deleted; nothing outside
  `lor_mait\` on the shared Drive is touched.

## Git backup (user policy, 30 Oct 2026; repository moved 4 Dec 2026)

GitHub remote `origin` = `https://github.com/ArcetriAdaptiveOptics/lor_mait`, branch `main`. Back up the light, important
material: code (`lor_mait/`, `relay_align/`, the day scripts of `data/` mirrored to `scripts/day_code/` by
`python scripts/sync_day_code.py` before each backup commit (user, 2 Dec 2026), `scripts/`, `las/scripts/`,
`las/tools/`, `dummy_wfs/scripts/`, `dummy_wfs/tools/`, `tests/`), configuration (`las/config/`, `las/calibration/`,
`dummy_wfs/config/`), **Zemax models** (`las/zemax/`, `dummy_wfs/zemax/`: versioned since 4 Dec 2026, user decision),
reports (Markdown + `fig/`, `claims.md`, `plans/`, `tasks/`, `summaries/`, `archive/`; **not** the regenerable
`reports/<topic>/*.html` / `*.pdf`), `review/`, `docs/`, `las/docs/`, the `CLAUDE.md` files, `.claude/skills/`, the
`README.md` files, `pyproject.toml`. **Never** `data/`, `logs/`, `references/`, `private/` (`.gitignore` enforces
these), nor new files in `las/sim/`. **The repository is public: logins and passwords only in
`%USERPROFILE%/.lor_mait/secrets/<service>.env`** (read with `lor_mait.common.credentials.get`; user, 4 Dec 2026). A backup commit at the end of each working day (after the report rebuild) or when
the user asks; separate commits for code and documents when practical; check `git status --short` for large files
before committing.
