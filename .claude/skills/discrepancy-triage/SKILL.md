---
name: discrepancy-triage
description: Procedure for finding out why a number does not add up. Use it ALWAYS, before proposing explanations, when a measurement disagrees with what was expected (a ratio different from 1, a response that differs between modes, channels or axes), when a result changes between sessions, sources, instruments, settings or light levels, when two instruments or programs give different values for the same quantity, when an unexpected cross-talk, offset or drift appears, or when you notice you are unsure what is going on. Applies to optics (Zernike, DM, SHS, interferometer), electronics, mechanics, thermal and any lab measurement. Also in Italian: "un numero non torna", "non coincide", "discrepanza", "perché questo rapporto".
---

# Triage of a discrepancy

Goal: reach a **verified** explanation, not the first plausible one, without getting stuck. Work on stored data as
long as possible; bench measurements follow the bench-session rules of `CLAUDE.md` (bench recap, one hardware owner,
short timeouts and watchdog). Adapted from the kit `kit_claude_code_banco_LOR` (7 Nov 2026).

## 1. Write the discrepancy in numbers

In a few lines, in the day log `logs/YYYYMMDD_session.md`:

- quantity, expected value and its origin (model, calibration, other instrument), measured value;
- uncertainty, N, conditions (source, settings, date, files);
- significance |Δ| / σ. Below ~3σ it is not yet a discrepancy: collect more data (skill `measurement-protocol`)
  instead of explaining it.

## 2. Rule out a processing artefact

- Re-process the same raw data: does the result reproduce exactly?
- Change one step at a time (setting, fit, conversion) on the **same** data (paired comparison).
- Check the conventions involved: skill `conventions-audit`. Many "physical" discrepancies are units, indices, signs,
  normalisations or reference frames.

## 3. Find the fingerprint

Look at **how** the discrepancy depends on what varies in the available data before measuring anything else:
amplitude, sign, mode / channel (n, m, x / y axis), time, light level, source, settings, position in the pupil or the
field, session. Build the full matrix (diagonal **and** off-diagonal terms), not only the number of interest.

Compare with `references/fingerprints.md`: each shape of dependence points to a family of causes. For Zernike, pupil,
DM and wavefront-sensor problems also read `references/zernike-optics.md`.

## 4. List the hypotheses and discard the incompatible ones

- At least three hypotheses, including the trivial ones.
- For each: which fingerprint it predicts, **with sign and order of magnitude**.
- Discard only with a number in hand. When discarding, check that the hypothesis was considered **in both
  directions** (e.g. measurement pupil larger *and* smaller) and with the right assumptions.
- Keep the refuted hypotheses, and why, in the log and the report.

## 5. Forward model through the same pipeline

The expected value is computed by passing the known signal **through the same chain** as the measurement: same
sampling, mask, obstruction, fit basis, conversions, signs. Compare the measured and the expected matrix: the ratio
must become uniform. What remains is the real effect to explain.

## 6. Discriminating test

Choose a prediction **not yet measured** that separates the surviving hypotheses; write the expected value and the
success criterion **before** looking at the data (in the log or the plan). Look for the test in existing data first;
if the bench is needed, it goes into the plan of the next bench session.

## 7. Report

In the day log section (figures embedded from `data/YYYYMMDD/<topic>/`), in this order:

1. discrepancy (numbers, significance);
2. observed fingerprint (tables, figures);
3. hypotheses: compatible / discarded, with the number that discards each;
4. forward model and comparison;
5. prediction and test proposed or done;
6. conclusion with its confidence level and what would change it;
7. claims register: the writing session adds or updates the claim in `reports/claims.md` (status, evidence,
   history line; corrections in the open, rule 11).

Before writing the conclusion as a result, have it checked by the subagent **independent-reviewer** (a quick check;
the full independent review stays a separate session in `review/`).

## If you get stuck

A doubt rarely blocks everything. Write the question in `notes/open_questions.md` (format in `CLAUDE.md`), state
the provisional assumption and continue on the branches that do not depend on it. Stop only if no useful step is
possible without the answer.
