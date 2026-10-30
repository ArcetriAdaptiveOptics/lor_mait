# Synthesis and verification: claims, review, summaries, briefs, compendium

## 1. The claims register (`reports/claims.md`)

The register is the authority on what is known. Topic reports are rewritten often; the register says which of
their statements hold today. **Read it before stating anything about the bench.** It is written by the WRITING
session only.

**A claim** is one statement with:
- an ID C-01, C-02, ... never reused (a withdrawn claim keeps its ID with status REFUTED or SUPERSEDED);
- a status;
- the evidence: log section, script and data path, report section ("log 20261029 §8;
  `data/20261029/aberr/shs_monitor.py` -> `monitor_170029/zernikes.csv`; bench_alignment §8.3");
- a history column: dated lines "dd/mm: ...", oldest first.

**Statuses**

| Status | Meaning |
|---|---|
| MEASURED | directly measured, reproducible by the script cited on the stored data, data valid |
| PARTIAL | measured, on data with a known limitation (single occurrence, unvalidated estimator, own model in the chain, changes not separated) |
| HYPOTHESIS | an interpretation consistent with the data, not tested; the deciding test is named. Model-only results are "HYPOTHESIS (model)" until the bench tests them |
| OPEN | contradicting evidence exists, or two measurements disagree |
| REFUTED | shown wrong; the correction (log §) is linked |
| SUPERSEDED | true in its conditions, which no longer apply (old relay geometry, old mask, old IM) |
| UNVERIFIED | no data or script found to support it (e.g. a size recalled from memory) |

**Habits**
- Never delete a claim. When it changes: rewrite the statement, move the old wording into the history
  ("dd/mm: was '...'"), set the new status.
- MEASURED only when the script and the data exist. A number from the own SR model, own scaling or own geometry is
  at best PARTIAL until checked independently.
- Each HYPOTHESIS names the test that would decide it; that test becomes an action A-x.
- **State of knowledge** at the top: 5-10 short items, rewritten when the picture changes. A newcomer reads it
  first.
- **Actions**: A-1, A-2, ... prioritised, each with its claims; DONE with the date and the claim that closed it.
- Claims grouped by subject (F/# and mask; DM flat and stroke; alignment and mount stress; instrument artefacts).
- External or independent review findings that challenge a claim get a history line citing the review file and
  point ("30/10: challenged by review/commento_report_output_fnumber.md §2").
- Consolidate periodically: check every claim against the reports and scripts, rewrite to today's knowledge, note
  the consolidation at the top.

## 2. Independent review (`review/`)

**Why**: the writing session shares its own assumptions. A separate session with a clean context, told to find
what is wrong, finds bugs and overclaims. The first external review here
(`review/commento_report_output_fnumber.md`, kept as is) found a geometry prediction that does not reproduce
(1.076 / 1.163), a calibration choice resting on the weakest fit (c = 0.950), and a missing systematic budget.

**How**
1. `review/README.md` holds the prompt to paste, the reviewer rules, the checklist of this bench, the file format
   and the severities.
2. The user starts a new session and pastes the prompt. Output: `review/review_YYYYMMDD_<scope>.md`, findings
   R-YYYYMMDD-nn, the reviewer's scripts and outputs in `review/checks/`.
3. The WRITING session answers every finding under it in the review file: "Answer (date, commit): accepted, fixed in
   ... / rejected because ...". Fixes to reports in their own commit; `reports/claims.md` gets the status change
   and a history line citing R-YYYYMMDD-nn.
4. The next round checks the answers.

**When**: after a decisive result (e.g. the cone scan with the new mask), before a phase summary or a compendium
edition, before anything leaves the team (the Monday report, a SPIE paper, the MAIT documents).

## 3. Phase summaries (`reports/summaries/YYYYMMDD.md`)

At the end of a phase (e.g. "DM back in the relay and mask sized, 28 Oct - 2 Nov"): what was done, what is now
known (claims), what changed in the picture, what is open. Shorter than the compendium, keeps the chronology.
`CLAUDE.md` points to the latest one. Template `assets/summary.md.template`.

## 4. Briefs for separate sessions (`reports/tasks/YYYYMMDD_<topic>.md`)

Big side questions go to a separate session so that the main session keeps its context. Examples here: the
OpticStudio sensitivity matrix of the current bench; a depth-of-focus F/# method; the Fresnel-fit systematic
budget. The brief (template `assets/task-brief.md.template`) must stand alone:
- its role (WRITING or analysis-only; never BENCH unless the user says so);
- what to read first (`CLAUDE.md`, the claims, the log sections);
- the question and the goal, with a number;
- where code and data are; what is already measured;
- deliverables (script in `data/YYYYMMDD/<topic>/`, report section, claims proposals) and files not to touch;
- what to report back.

Give the user a one-line prompt: "Read reports/tasks/<file> and carry it out." When it ends, read what it wrote:
its numbers enter the register through the WRITING session.

## 5. The compendium (`reports/compendium/`, later)

One document for an expert who has not followed the project, by subject: the LAS and its model; the bench and the
DM control; F/# and pupil; wavefront and DM stroke; agreement with OpticStudio; open problems. Every statement
carries its register status; every number re-verified against the script output; refuted claims only as such.
`reports/compendium/PROMPT.md` from `assets/compendium-PROMPT.md.template`, re-run in a separate session; a
`CHANGES.md` per edition.
