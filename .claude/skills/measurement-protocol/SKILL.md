---
name: measurement-protocol
description: How to design, run and evaluate a reliable lab measurement. Use it when preparing an acquisition script or a bench test, when deciding whether an effect is real or noise, how many samples are needed, whether two conditions differ, whether a result repeats between sessions, when comparing settings or sources, when computing uncertainties, Allan deviation, chi2 or weighted means, and when writing acceptance criteria (gates). Also in Italian: "ripetibilità", "quanti frame", "è significativo", "incertezza".
---

# Measurement protocol

Tools: `scripts/stats_tools.py` (Allan deviation, weighted mean with χ², paired comparison, A/B/A blocks,
differential ± response, number of samples). `python stats_tools.py selftest` checks them. Adapted from the kit
`kit_claude_code_banco_LOR` (7 Nov 2026); the bench rules of `CLAUDE.md` (bench recap, one hardware owner, short
timeouts, watchdog, darks first) apply on top.

## Before measuring (write it in the log or the plan)

1. **Question** in one sentence and measured quantity, with units and conventions (see `conventions-audit`).
2. **Kind of result**: absolute value, repeatability, or response to a known change. Absolute values need an
   independent reference; differences are much more robust.
3. Numerical **prediction** and target uncertainty.
4. **Success criterion** written now, not after seeing the data.
5. **Number of samples**: from the per-sample scatter σ and the target, N = (σ / target)². Valid only if the Allan
   deviation falls as 1/sqrt(N) up to that N: check it on existing data (SHS: C-45).
6. **Instrument state**: frozen configuration loaded and **read back** (every written parameter; `shs_golden apply`
   / `check`); fresh dark / reference; acceptance criteria for every frame (errors, saturation also in single
   frames, expected counts, brightness range: `golden.yaml` gates).

## Design

- **Interleave** instead of measuring in sequence: A/B/A to compare settings, + - + - + for a known response (offset
  and linear drift cancel).
- **Paired comparison**: when possible, re-process the same raw data with the two settings.
- **One variable at a time**; random order when possible.
- **Controls**: repeat the reference condition at the start and at the end.
- **Save all raw data** with metadata (read-back settings, temperatures, flux, time): FITS with header (rule 5).

## After

- Apply the acceptance criteria and report how many frames were rejected and why.
- Weighted mean with χ²: if the reduced χ² > 1, inflate the error (`err_scaled`) and ask why.
- Allan deviation to know whether averaging longer still helps.
- Compare with the prediction and the criterion fixed before. If the result is surprising, go to the skill
  `discrepancy-triage`.
- Always report: value ± error (kind of error), N, conditions, source file, script.

## Hardware

Bench measurements are run by the bench session as authorised by the user (no confirmation per command, user
decision 7 Nov 2026), except when `.claude/OFFLINE` exists (no hardware at all) and for the bench mains plug
(`meross_plug off` only at the end of the work and when the user asks). Prepare the full script with per-step
timeouts, the expected duration, the criteria and what happens if a step fails; run it in the background under a
stall watchdog.
