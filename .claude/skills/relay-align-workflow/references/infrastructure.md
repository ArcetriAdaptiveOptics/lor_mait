# Infrastructure: where things go, records, tests, git backup

The authority is the folder table and the rules of `CLAUDE.md`. This file explains the habits behind them.

## 1. Data on disk (`data/YYYYMMDD/`, not in git)

- One folder per CET day. Inside:
  - **run folders** of the bench tools: `YYYYMMDD_HHMMSS_<tag>/` (`dm_hold`, `kl_flatten`, `bench_snapshot`,
    `flat_stability`...), with a `run.log`; path from `lab/lab_config.yaml` `session.log_dir`;
  - **topic subfolders** `data/YYYYMMDD/<topic>/` (`shs_mask/`, `aberr/`, `otf/`, `zemax/`...) with the day's
    analysis scripts next to their outputs (`.json`, `.png`, `.npy`, `.fits`);
- `data/cam2/` (FARO CAM2 files, original names), `data/photos/` (phone photos, original names).
- **Raw frames as FITS** with the stage / encoder position, exposure, device IP / serial and time in the header
  when available. Every acquisition gets its own time-stamped name; never overwrite.
- **Write atomically** when a script writes a large result: `file.part`, then rename.
- **Never modify raw data.** Corrections and re-analysis go in a new topic folder of the day of the analysis.

## 2. Records that let a day be reconstructed

- The day log (`logs/YYYYMMDD_session.md`): what ran, which DM command was held by which program, links to run
  folders.
- The run folders' `run.log` (DM holds: apply / release with times; loops: IM, SVD, iterations).
- `result.json` of the cross measurements (commands, SR, Zernikes per sensor).
- **DM commands in `bench/`**: `.fits` plus a `.json` with the source run, time, metric reached, bias used and how
  to reload it (`bench/flat_shs_20261029.json` is the model).

## 3. Guards in use

- **Device selection by IP / serial** in every driver; the DM driver refuses any configuration not pointing at
  192.168.34.112.
- **One holder of the DM**: `tools/dm_flat.bat` flags a running `dm_hold`; scripts should check the newest
  `*_dm_hold/run.log` before opening the DM.
- **Command clip** `devices.dm.max_cmd` (0.3) from `lab/lab_config.yaml`.
- **Instrument settings**: SHSWorks setup, SHS integration time and software pupil mask are the user's; read and
  record them, never change them from code.
- **GC1350 packets**: the viewer steps the packet size down after 3 incomplete frames.
- **Stage**: opened per move and released; Kinesis closed; Home after a KDC101 power cycle.
- **Shutter** (SH05R/M on KSC101, `relay_align/lab/ksc101.py`): opened per action and released; a dark restores the
  shutter state found before it, also on error. Stage and shutter are behind the EX6002 USB server (192.168.34.115),
  connected by the vendor utility at start-up; the code checks they are enumerated (`require_kinesis`).
- **Darks**: shutter closed, same exposure, auto exposure paused, `dark_mean.fits` + `dark.json` in a run folder
  (`relay_align/lab/darks.py`); dark subtraction in the viewers is for the display only.

## 4. Tests without the lab

- `python -m pytest -q` in the `relay_align_lab` env (`tests/`).
- The ALPAO simulator (`config_sim`) exercises the DM tools (apply / hold / release) without the mirror.
- New analysis functions (edge finders, fits) get a test on a synthetic case with a known answer.

## 5. Figures

- Conventions fixed once: SHS x = bench vertical, SHS y = plane of reflection on the DM = bench horizontal;
  Zernikes Noll RMS in nm of wavefront, Zemax sign; KL in um RMS of DM surface; image row 0 at the top
  (`origin="upper"` explicit).
- Report figures are produced by the day's scripts, copied into `reports/<topic>/fig/`.

## 6. Git backup (user policy, 30 Oct 2026)

Remote: private GitHub `origin`, branch `main`.

| backed up | never |
|---|---|
| code: `relay_align/`, `scripts/`, `tools/`, `tests/` | `data/` (3.7 GB of frames, run folders, photos) |
| config: `lab/`, `bench/` (DM inputs, saved flats + `.json`) | `logs/` |
| reports: Markdown + `fig/`, `reports/archive/`, `reports/claims.md`, `plans/`, `tasks/`, `summaries/`, `build_reports.py` | `references/` (third-party documents, Zemax models) |
| `review/` (incl. `checks/`) | Zemax files anywhere (`*.zmx`, `*.zos`, `*.zda`) |
| `docs/`, `guide/`, `CLAUDE.md`, `.claude/skills/`, `README.md`, `pyproject.toml` | `out/` scratch (new files) |
| | regenerable `reports/<topic>/*.html` and `*.pdf` (the PDFs in `reports/archive/` are kept) |

- When: a backup commit at the end of each working day, after the report rebuild, or when the user asks.
- Separate commits for code and documents when practical. Commit messages in English.
- Before committing, `git status --short` and check that nothing large or private is staged.
- The user runs the commits unless they ask a session to do it.

## 7. Not used here (possible later)

- **Archive copy to Google Drive / NAS** with a service account: not set up; `data/` lives on the lab PC only.
- **Code-version guard** refusing to measure with mixed code: not implemented; possible later for unattended runs.
- **Unattended night runs** with a session record and mid-run checks: only the stability loggers so far.
