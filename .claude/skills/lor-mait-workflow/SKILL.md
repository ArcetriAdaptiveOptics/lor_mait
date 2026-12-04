---
name: lor-mait-workflow
description: The lor_mait version of the lab-experiment-workflow method (INAF-Arcetri, MAIT of the MORFEO LOR WFS module on two benches - LAS, the LOR AO Simulator test source with the ALPAO DM BAX699, SHS, GC1350 on the MTS50 stage, USB camera, OpticStudio models; Dummy LOR, the REF WFS / LO WFS mock-up with the Alvium, S330 PSM, L505 FCO, G-034). Inside this repository it must be preferred to the generic lab-experiment-workflow skill. Use it whenever a session in lor_mait (formerly relay_align) plans or runs bench measurements, analyses data in data/YYYYMMDD/, writes or updates the day log, a topic report, reports/claims.md, a plan, a task brief, a phase summary or the compendium, organises or answers an independent review in review/, compares bench and OpticStudio, closes the working day (report rebuild, LAS backup, git backup), or when the user asks which kind of session (bench, writing, review) may do what.
---

# lor_mait workflow

The method of the generic `lab-experiment-workflow` skill (membrane mirror, INAF-Arcetri 2026), adapted to the
benches of the MORFEO LOR WFS module MAIT and to the layout of this repository (formerly `relay_align`, renamed
4 Dec 2026). Where they differ, this skill and `CLAUDE.md` win. The plan of the work is the MAIT plan in
`docs/reference/`.

The benches (recaps in `las/CLAUDE.md`, `dummy_wfs/CLAUDE.md`; every log section names its bench):
- **LAS**, the test source of the MORFEO LOR WFS module (fibres, filter wheel, shutter, OAP1, DM BAX699 with its
  pupil mask, OAP2, 45 deg holed flat, sphere, fold); USB camera at the intermediate focus (the Alvium until 26 Nov
  2026), Optocraft SHS and GC1350 on the MTS50 stage at the output focus; models in OpticStudio 26.1.4 (zospy),
  `las/zemax/`. Goal: reproduce the MORFEO output beam (F/17.7, exit pupil -14 m at 1.5 um with the field lens;
  F/16.89 at 632.8 nm without it).
- **Dummy LOR**: Alvium at the REF WFS focal plane after the lenslet array, S330 as pupil steering mirror (PSM),
  L505 as focus compensator (FCO), Allied G-034 at the LO WFS focal plane.

The lessons and examples below come mostly from the LAS (Oct-Nov 2026); they apply to both benches.

## Why this method

A day on the bench produces many numbers, plots and half-right ideas. Without discipline: conclusions drift away
from the evidence, nobody can reproduce a number a week later, and a wrong statement survives because it was
written down once. The habits:

1. **Every number comes from a script that re-runs on stored data**: the day's analysis script in
   `data/YYYYMMDD/<topic>/` next to its outputs, or reusable code in `las/scripts/`, `dummy_wfs/scripts/` / `lor_mait/`. A number with no
   script is a rumour. Model numbers come only from OpticStudio; own computations are labelled "own".
2. **Facts, conclusions and narratives are kept apart:**
   - the **day log** `logs/YYYYMMDD_session.md` records facts: what ran, with which script, where the data are, and
     whether they are valid;
   - the **claims register** `reports/claims.md` holds every conclusion with its status, evidence and history;
   - the **topic reports** `reports/<topic>/<topic>.md` are rewritten by topic from the logs;
   - the **compendium** (`reports/compendium/`, later) tells the whole story by subject.
3. **Wrong statements are corrected in the open, never silently:** a dated "**Correction (HH:MM, ...)**" line in
   the log under the wrong statement, a dated line at the top of the report section, a history line on the claim.
4. **Independent review** by a separate session with a clean context (`review/`).
5. **The model is a tool, not a belief.** OpticStudio predicts; the bench decides. Record where they disagree
   (e.g. the bench F/# 5-7 % slower than the model).
6. **Hard roles** (user decision, 30 Oct 2026): bench, writing and review sessions do different things
   (section below). One owner of the hardware at a time.

## Roles: three kinds of session

| session | may | must not |
|---|---|---|
| **BENCH** | open the instruments (LAS: DM BAX699, GC1350, SHS / SHSWorks, MTS50, shutter, USB camera; Dummy LOR: Alvium, S330, L505, G-034); write `logs/` and `data/YYYYMMDD/`; save flats in `las/calibration/` (`.fits` + `.json` provenance) | write reports, claims or reviews; run while another program holds the same device |
| **WRITING** | read `logs/` and `data/`; re-run analysis scripts on stored data; write `reports/` (topic reports, `claims.md`, `plans/`, `tasks/`, `summaries/`); answer reviews (answer lines in `review/` files only); rebuild reports; git backup | open any instrument; edit the logs except to add a correction line the user asked for |
| **REVIEW** | read everything; re-run analysis scripts on stored data, read-only, outputs to `review/checks/`; write `review/review_YYYYMMDD_<scope>.md` | open instruments; edit reports, claims, logs, data or code; work in the lab |

- A single session may be BENCH + WRITING when the user says so. The review is **always** a separate session.
- **One hardware owner at a time.** Lesson of 29 Oct: `dm_hold` and the `dm_flat` GUI both held the DM; the first
  to close reset it to zero and the DM was at zero 18:10:49-18:18:22 unknowingly (log 20261029 §11). Before any
  DM, camera or stage access: check the hold run logs and the open viewers; Kinesis closed when a script uses the
  stage.
- The analysis scripts reset the DM to zero when they exit (`AlpaoDM.close()` calls `Reset()`): re-hold a command
  afterwards and say so in the log.

## How to use this skill

Read only the reference that matches the request.

| The user wants to... | Read |
|---|---|
| plan a bench session, run it, analyse, write the day log, fold it into the reports, close the day | `references/daily-cycle.md` |
| maintain `reports/claims.md`, organise or answer a review, write a phase summary, brief a separate session, the compendium | `references/synthesis-review.md` |
| compare bench and OpticStudio, use a sensitivity matrix, own models (SR, Fresnel fit, mask geometry) | `references/model-comparison.md` |
| where data and code go, run folders, FITS headers, flats in `las/calibration/`, tests without hardware, git backup | `references/infrastructure.md` |

Templates in `assets/` (adapt, do not fill mechanically):

| Template | Becomes |
|---|---|
| `log-day.md.template` | `logs/YYYYMMDD_session.md` (one per CET day) |
| `plan.md.template` | `reports/plans/YYYYMMDD_<what>.md` |
| `topic-report.md.template` | `reports/<topic>/<topic>.md` |
| `claims.md.template` | entries and layout of `reports/claims.md` |
| `review-README.md.template` | `review/README.md` |
| `task-brief.md.template` | `reports/tasks/YYYYMMDD_<topic>.md` |
| `summary.md.template` | `reports/summaries/YYYYMMDD.md` |
| `compendium-PROMPT.md.template` | `reports/compendium/PROMPT.md` (later) |

`CLAUDE.md` and `reports/README.md` already exist; the generic `CLAUDE.md` / `docs-README` templates are not used.

## The rules (from CLAUDE.md, in short)

1. **Dates.** Check the clock first; the CET/CEST day decides `data/YYYYMMDD/` and `logs/YYYYMMDD_session.md`;
   times in CET/CEST with the offset. Never append a new day to an older log.
2. **Verified numbers only.** Measured, or OpticStudio. Own computations (paraxial, own SR model, own scaling,
   own geometry) are labelled as such; no home ray-trace numbers as model values.
3. **Device safety.** Never touch the other bench's Manta G-419B, Goldeye G-130, ALPAO BAX751 (192.168.34.100).
   Our devices by explicit IP: LAS GC1350 192.168.34.111, DM BAX699 192.168.34.112; Dummy LOR Alvium 192.168.35.114.
   Never change SHSWorks settings or the SHS integration time from code. Kinesis closed when scripts use the stage.
4. **Never modify raw data** (FITS frames, run folders) or `references/`. Analysis products go next to the day's
   script in `data/YYYYMMDD/<topic>/`.
5. **Logs hold text, not data**; figures embedded by relative link to `data/`.
6. **Reports**: verified numbers, traceable "(log YYYYMMDD §n)", figures copied to `reports/<topic>/fig/`.
7. **End of each working day**: fold the log into the topic reports and `reports/claims.md`, rebuild
   (`python reports/build_reports.py`), publish the artifacts, send the links, LAS backup to the shared Drive
   (`scripts/backup_las.py`, manifest `reports/las_manifest.yaml`), git backup commit.
8. **Code in English**; documents in English; conversation in the user's language.

**Report rules** (the user rejected reports that broke them):
- the question first; written for a physicist who has not followed the work: plain sentences, every term, symbol
  and acronym defined at first use, the logical steps spelled out;
- derivations written out (equations, assumptions, steps); a formula with no derivation and no source is not
  acceptable;
- how each number is computed, and from which log section and script;
- every figure supports a stated conclusion and is **looked at** (open the PNG) before writing about it and again
  before the rebuild: axis labels with units, colour bars, legend, readable fonts, sensible scale, correct
  orientation, and it shows what the text says;
- the method validated on a case with a known answer (or the absence of validation stated as a limit);
- plain conclusions, then the limits;
- no addenda: rewrite the section, with a dated line at the top saying what changed; superseded values marked.

**Readability rules** (user, 5 Nov 2026: "I am a mid-level researcher, not a Nobel laureate"; the SHS report of that
day was rejected as unreadable for someone who had not followed the work):
- **Reader**: a mid-level researcher who knows optics (Shack-Hartmann principle, Zernikes, noise, statistics) but has
  not followed the work and does not know our software, scripts or jargon. Test: could they explain each figure and
  table to a colleague after one reading?
- **Section 2 is a glossary** of every instrument / software parameter and every quantity the report uses: name as
  the software shows it, what it does physically, unit, value used, why it matters (e.g. SHSWorks threshold, offset,
  spot size, mask, averaging, "max grey", full scale, camera gain, error codes, gates; DM mode, amplitude, flat).
  The text uses the plain name, never the internal token (`nSFSpotThreshold`, `SHU`, `AVE`), and never a code name of
  a run or block (`W2g10e36`, `E24s`).
- **One word, one meaning**: when two things share a name (camera gain vs DM-to-SHS response), give them different
  names in the report and say once how the claims register / scripts call them.
- **No unexplained shorthand**: "FS", "A/B/A", "+ − + − +", "x0.75", "sat.", "χ²/dof" are written out or defined at
  first use, with a pointer to the glossary.
- **Every method before its results**, step by step: what question it answers, the sequence of operations (a small
  diagram or worked example with real numbers), why it works (the short derivation: what cancels and why), what the
  numbers it outputs mean. A non-standard procedure gets an explanatory figure on real data.
- **Every number says what it is**: a mean of how many frames, a standard deviation or a standard error (of what), nm
  of what (Noll RMS of wavefront). Tables: a sentence before or after each table saying what a row and a column are,
  the units, what ± means and how the value was computed (script, log §).
- **Every figure has a full caption** (the `![...]` text, rendered under the figure; no `]` inside it): "Figure N.",
  what was measured and how (data set, number of frames, log §); what each axis, panel, colour and symbol is; what the
  error bars are; what to look at; the conclusion in one sentence. Figures are numbered and cited in the text as
  "Figure N". Inside the figure: plain-language axis labels with units, panel letters (a), (b), no code names; colours
  named in the caption as they look.
- **Each results section opens with its conclusion in one bold sentence**, then the evidence.
- **Summary**: ≤ 1 page, readable alone, plain words, no symbols not defined there; details go to the sections.
- Before publishing, re-read the report as that reader: every term defined? every figure explainable from its
  caption alone?

## Rhythm of a working day

1. **Plan** (WRITING, or the BENCH session before it starts): `reports/plans/YYYYMMDD_<what>.md`: the question,
   the claims it tests, the steps, how each is judged (thresholds written before the data), risks, who owns which
   device.
2. **Bench** (BENCH): noise floor first (SHS reading-to-reading std, camera dark), then the measurements; the log
   is written as the day goes, with corrections in the open.
3. **Watch the first critical step**: look at the first frame / map before running a long scan.
4. **Analyse**: a script per topic in `data/YYYYMMDD/<topic>/`, figures next to it, every figure looked at.
5. **Report** (WRITING): fold into `reports/<topic>/<topic>.md` and `reports/claims.md`; rebuild; artifacts.
6. **Reflect with the user**: what was learned, what contradicts the model, the next question. Hypotheses go in
   the register with the deciding test; actions get a priority.
7. **Consolidate** periodically: an independent review (`review/`), a phase summary (`reports/summaries/`), later
   the compendium.
8. **Backup**: LAS copy of reports + evidence on the MORFEO shared Drive, then git commit of the light material, at
   the end of the day (`references/infrastructure.md` §6, §6b).

Large side questions go to a separate session with a brief in `reports/tasks/`.

## Lessons that apply here

- **Most surprises were instrument or analysis artefacts**: the SHSWorks evaluation area clipping the pupil; a
  fixed-threshold pupil count; the Alvium hot pixel at (2648, 2984) read as "no light"; the new SHSWorks software
  pupil mask (~370 nm on any command); the DM at zero after a script exit or a second holder closing. Check with
  an independent channel (raw SHS frame, the other camera, the operator's viewer) before believing a surprise.
- **Noise floor first**: the SHS noise went from 18 to 74-84 nm when the flux was reduced (29 Oct); every number of
  the session depends on it.
- **Interleave A/B/A** when comparing DM commands or mounts over time: the bench drifts (pointing, focus with
  temperature ~29 nm/K at night).
- **Compare like with like**: same SHSWorks software pupil mask, same terms removed, each camera at its best DM
  focus, same source.
- **Validate on a known case**: an estimator that is not tested on a known F/# or a known aberration carries an
  unknown systematic.
- **Separate the changes**: two actions between the same two readings (holed flat loosened and teflon screw on the
  sphere, 29 Oct) cannot be told apart.

## Not used here (possible later)

- Full archive of `data/` (all frames and intermediates): only the evidence of the reports goes to the shared Drive
  (§6b of `references/infrastructure.md`); a full backup to an institute disk can be added later.
- Code-version guard: the bench tools run from the working tree; record the script path in the log instead.
  Possible later if unattended runs start.
- Unattended night runs: the only long runs so far were the flat-stability loggers (19-20 Oct); the plan template
  still has a "risks / what the script does if a block fails" section for them.
