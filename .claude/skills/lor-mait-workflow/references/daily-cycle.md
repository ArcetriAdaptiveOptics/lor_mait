# The daily cycle: plan, bench, analyse, log, report, close the day

## 1. Plan a bench session (WRITING session, or BENCH before starting)

`reports/plans/YYYYMMDD_<what>.md` (template `assets/plan.md.template`), short, written before the measurements:
- **The question**, one or two, stated so that the data can answer them; the claims it tests (C-xx).
- **Why now**: what the last session showed (log § and claims).
- **The steps**: a table with what, device, settings, DM command held, start state, duration.
- **Controls**:
  - a noise block: SHS reading-to-reading std over ~10 readings with the DM on a known command; camera dark /
    background at the exposure used;
  - a reference in the same session: the same DM command (membrane flat `las/calibration/flatPosition.fits`) or the same
    stop measured the same day, so the test is compared to today's bench, not to last week's;
  - interleaved A/B/A when comparing commands, mounts or masks over more than a few minutes.
- **How each step will be judged**: the number, how it is computed, the threshold that decides, written before the
  data. Example: "hole - pupil < 1 % of the pupil on both SHS axes"; "Z6 changes by more than 3x the
  reading-to-reading std when the holed flat is loosened".
- **Device ownership**: which program holds the DM (dm_hold / dm_flat GUI / script), which viewer has which
  camera, Kinesis closed if the stage is driven from code. One holder of the DM at a time.
- **Risks** and what to do if a step fails (SHSWorks TCP refused, GC incomplete frames, stage not homed after a
  power cycle).
- **The exact commands** (tools launchers or `python data/YYYYMMDD/<topic>/<script>.py ...`).

Settings the user must check or set by hand (SHSWorks pupil mask, SHS integration time, NDs on the flanges, source
and attenuation) are listed as questions to ask at the start, not changed from code.

## 2. On the bench (BENCH session)

- **Clock first**; open `logs/YYYYMMDD_session.md` for today (CET/CEST), header with the UTC offset.
- **Check who holds what** before touching a device: newest `data/*/*_dm_hold/run.log`, the open viewers, Kinesis.
- **Noise floor** at the start, and again when the flux, the NDs or the SHSWorks setup change.
- **Look at the first frame / map** of a scan or loop before letting it run. Stop and replan if it is wrong.
- **When the user reports a bench event** (moved a mount, changed an ND, restarted SHSWorks), log it with the time
  and check the recorded data before assuming a link.
- **Change one thing between two readings** when looking for a cause; if two things changed, say so.
- **After a script exits the DM is at zero**: re-hold the command (`las/tools/dm_flat.bat` or `las/scripts/dm_hold.py`)
  and log it.
- **Save good DM commands** in `las/calibration/` with a `.json` provenance (source run, time, metric, how to reload).

## 3. Analyse

- One topic subfolder per experiment: `data/YYYYMMDD/<topic>/`, scripts write next to themselves
  (`OUT = Path(__file__).resolve().parent`). A script reused on another day is copied there, or moved to `las/scripts/` / `dummy_wfs/scripts/`
  if general.
- **Reuse the earlier analysis functions** (`shs_fnumber_raw.py`, `fresnel_fit.py`, `aberr_bench.py`,
  `stroke_kl.py`...): a number computed two ways will disagree.
- Pure functions (fits, edge finders, Zernike fits) tested on a synthetic case with a known answer when they are
  new or changed (`tests/`).
- The script prints, or writes to a `.json`, every number used later in the log and the report.
- **Look at every figure** before writing about it.

Habits that paid off on this bench:
- **Compare like with like**: same SHSWorks software pupil mask, same terms removed (PTT, PTT + focus), each camera
  at its best DM focus (KL4 scan), same source and spectrum, same edge estimator.
- **Separate static and fluctuating parts**: the mean over N readings, and the reading-to-reading std.
- **Independent channel before believing a surprise**: raw SHS frame against SHSWorks maps; the operator's viewer
  against the script's spot finder (hot pixel); the other camera (Alvium vs GC) to locate an aberration before or
  after the first focus.
- **State the coincidences checked** (e.g. the 2x between KL and SHS WF is the reflection factor, own inference).
- **Validate an estimator on a known case** before using it for a decision; if not possible, say it in the limits.

## 4. The day log (`logs/YYYYMMDD_session.md`)

Facts, written as the day goes (template `assets/log-day.md.template`):
- numbered sections `## n. Title (HH:MM-HH:MM)`;
- what was run (script path, run folder `data/YYYYMMDD/...` as a link), the settings that matter, the DM command
  held and by which program, the key numbers with the script that produced them;
- figures embedded by relative link to `data/` (never saved in `logs/`);
- **own computations and own reading labelled** ("own computation", "own reading");
- **validity** when it is not obvious: a line "Validity: VALID | PARTIAL (reason, what it is still good for) |
  INVALID (reason)". Example: "DM at zero 18:10:49-18:18:22: the 18:11 Alvium read is INVALID for the DM shape";
  "SHS absolute values on the new SHSWorks software mask: PARTIAL, differences between commands still valid";
- **corrections in the open**: a "**Correction (HH:MM, source):** ... The statement above is wrong." under the wrong
  statement; the wrong text stays.
- At the end of the day: a "Final state" section (what the DM holds, saved flats, stage position, what is open).

## 5. Fold into the topic reports (WRITING session, end of day)

`reports/<topic>/<topic>.md` (template `assets/topic-report.md.template`), organised by topic, not by day:
1. status line (date, sources);
2. summary: the question, the current best values, the pending decision;
3. target and model (OpticStudio values, with their log §);
4. methods: how each number is computed, the validation, the known biases;
5. results by configuration, each with a figure (caption says what to see), a table, a conclusion;
6. comparison with the model;
7. open points (= actions in the register);
8. sources: logs and §, scripts, data folders.

Rules:
- every number traceable "(log YYYYMMDD §n)"; superseded values marked **superseded** with the reason;
- figures copied into `reports/<topic>/fig/` (no `data/` paths in reports);
- own computations labelled;
- no addenda: rewrite the section, with a dated italic line at the top of the report saying what changed;
- re-read the text against the figures and the numbers before the rebuild;
- update `reports/claims.md` in the same pass (new claims, history lines, actions).

Build: `python reports/build_reports.py` (HTML, PDF via Edge, `*_artifact.html`); publish the artifacts and send the
links (index in `reports/README.md`).

## 6. Close the day

1. Log: "Final state" section written (BENCH).
2. Reports and `reports/claims.md` updated, rebuilt, published (WRITING).
3. **LAS backup** (WRITING): add the new evidence to `reports/las_manifest.yaml`, `python scripts/backup_las.py
   --dry-run` (lint must pass), then `python scripts/backup_las.py` (`references/infrastructure.md` §6b).
4. **Git backup** (WRITING, or the user): code and documents in separate commits when practical; never `data/`,
   `logs/`, `references/`, Zemax files, `las/sim/` scratch, or the regenerated report HTML/PDF
   (`references/infrastructure.md` §6).
5. Tell the user in a few lines: what was learned; what is ready next, with the exact command; what decision is
   theirs.
