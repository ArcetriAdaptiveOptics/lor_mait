# Plan: output F-number of the final layout, every method on the same bench (campaign, date to be decided)

Written 2 Dec 2026, 13:00 CET, before any data of the campaign (user request, 2 Dec 12:5x: "riprovare con questo
layout finale tutte le opzioni che abbiamo messo in campo per la misura dell'fn e confrontare in maniera univoca i
risultati senza toccare niente a livello di hardware o di sistema; l'unica modifica possibile è switch tra hene e
sls201 (richiede intervento operatore) ... salva anche dati raw ... dati - log con descrizione estesa lavoro e primi
risultati - report di summary con confronto metodologie e risultati finali"). Session type: BENCH + WRITING (preparation
offline first, then the bench days, then the writing). Date of the bench days: to be decided by the user.

**Revision (2 Dec 2026, 15:45 CET, writing session, user request "chiarisci quali devono essere fatte con sls201 o con
hene e raggruppale per diversi run").** No change to the methods or to the criteria of §5. Added: the T2 result in §5
(it was analysed after this plan was written), its consequences for M3 (§5, last bullet), and §11, which assigns every
method to a source with the reason and groups the work into runs A1, A2 (SLS201), B1, B2 (HeNe) and optional C (SLS201).

Reads first: `reports/output_fnumber/output_fnumber.md` (§3 methods, §4.8-4.14), `reports/claims.md` (C-64..C-73),
`reports/plans/20261202_fnumber_discrepancy.md` and log `logs/20261202_session.md` (tests O1-O4, T1-T3, T2).

## 1. In plain words

Since October the output F-number of the test source has been measured with about ten methods, on different days, with
different stops, sources and layouts, and the results do not all agree. With the field lens in (the final layout) two
methods give 17.7-17.8 and one gives 18.0. This campaign measures the F-number of the final layout **with every method
we have, on the same bench, in the same state, in a few days, with both sources**, keeps all raw data, and compares the
results in one table in which every number says which scales (camera pixel, stage, wavefront-sensor optics) and which
model (beam edge, pupil profile) it depends on. Nothing on the bench is moved or re-aligned; the only change is the
source, swapped by the operator once.

## 2. What is frozen and what may change

**Frozen (not touched by the campaign, by the agent or by the user, except in an emergency):** field lens, DM BAX699
and its mask, pellicles, fold and relay optics, SHS head and collimator, GC1350 on the MTS50 stage in reflection of
pellicle 2, fibre injection and fibre port, filter wheel FW102C contents, SHSWorks configuration (`lab/shs_golden/
golden.par`, evaluation ellipse of 26 Nov), `lab/lab_config.yaml`. No re-homing of optics, no re-centring, no new
golden mask, no new DM flat (the Fizeau flat `data/20261104/20261104_155713_dm_hold/flatPosition.fits` is the base of
every DM state). The IDS3010 is not re-aligned (that would be hardware work).

**Allowed:** (1) the source swap SLS201 ↔ HeNe, by the user, once per campaign (ideally between the two bench days);
(2) software actions on the instruments that are part of the normal procedure: DM commands and holds, stage moves and
homing, filter-wheel position, shutter, GC exposure, SHS exposure through `shs_golden tune`, darks. Every parameter
written to an instrument is read back and logged.

**Before and after each bench day:** `scripts/bench_snapshot.py` (configuration record), `shs_golden apply` check
(0 differences), stage homing check, photos of the bench by the user if possible (`data/photos/`), so that a change of
state between the days can be seen.

## 3. Quantities and the scales each method depends on

F = marginal-ray F-number at the output focus (the quantity of the report, §3.9). Scales and models that may bias a
method (symbols used below):

| symbol | what | known to | checked by |
|---|---|---|---|
| a_pix | GC1350 pixel 4.65 µm | manufacturer, < 0.1 % | - |
| σ_st | MTS50 stage scale (true mm / encoder mm) | 0.996-0.9985 (C-66, weak interferometer signal); not re-calibrated in this campaign | common systematic, listed |
| f_c | SHS collimator focal length, nominal 50 mm | not measured | S3, M4 (f_eff) |
| f_l | lenslet focal length 1.7018 mm (Optocraft) | manufacturer | enters M4 and the SHS gain g |
| p | lenslet pitch 75 µm = 21.728 px | measured (C-64) | S2 |
| g | SHS wavefront gain (measured / true slope) | not calibrated | S1, S3 |
| R | rim radius of the pupil on the SHS (lenslets) | rim fit, ± 0.1 % | M1 |
| λ | wavelength / spectrum | HeNe exact; lamp spectrum not measured | enters M2, M5, M6 |
| edge model | Fresnel fit, pupil profile, rim width | simulation | O4-type simulation per source |

## 4. The methods (what is run, raw data kept, what each gives)

Methods that need a hardware change are **excluded** and listed in §4.3.

### 4.1 Absolute methods

| id | method (report section) | sources | what is measured | F depends on | raw data kept |
|---|---|---|---|---|---|
| **M1** | SHS pupil: rim fit and 50 % edge (3.1, 4.8.4) | both | R and D50 on raw SHS frames, DM on the Fizeau flat | f_c, p | 20 raw SHS frames + dark per source, at the start and at the end of each day |
| **M2** | Cone scan + Fresnel/Debye fit (3.4), plus the fixed-level estimators (50 % edge, second moment; 3.3) with corrections from a simulation of the day's pupil (4.8.2, test O4) | lamp (primary); HeNe recorded but expected invalid (4.11) | beam radius on the GC against stage position, far side 18-50 mm and near side 0-11 mm, 2 repetitions per source | a_pix, σ_st, edge model, λ | every GC frame as FITS (stage position, encoder, exposure, time, source, DM state in the header), darks per exposure |
| **M3** | Defocus rate (4.9, 4.12, 4.14; v7 of 2 Dec) | both | best focus on the GC against the SHS curvature c for 16 DM defocus states, c read before, during and after the scan | σ_st, g, R (not a_pix, not f_c) | new **v8**: every GC frame of every scan as FITS, 2 raw SHS frames per state before / after, the SHSWorks maps of every reading, the curves (npz) |
| **M4** | Tilt calibration (T1 of 2 Dec): GC spot shift against the beam angle from raw SHS spots | both | f_eff = m f_c / g; F_tilt = f_eff / (2 R p) | a_pix, f_l, R (not σ_st) | GC frames of every state as FITS, raw SHS frames before / after |
| **M5** | Depth of focus / phase diversity (3.8) with the pupil apodisation measured on the SHS the same day | HeNe (primary; the model is monochromatic); lamp exploratory | through-focus stack ± 3 mm around focus in 0.05 mm steps | σ_st, λ, apodisation model | full stack as FITS + darks + the SHS intensity map of the same time |
| **M6** | OTF cut-off and 2-D PSF fit at best focus (3.5, 3.6) | HeNe (primary), lamp | 500-1000 frames at best focus | a_pix, λ; gives an upper limit of F only (cut-off) | all frames as FITS cube + darks |

### 4.2 Scale checks (no F by themselves; they test the scales that the methods above share)

| id | check | gives | raw data kept |
|---|---|---|---|
| **S1** | SHSWorks map curvature against the raw spot displacements (T3 of 2 Dec), ± 200 nm Noll 4 | equal scale of the two SHS chains (2 Dec: 0.9994 ± 0.0023) | maps + raw frames of every grab |
| **S2** | Lenslet pitch from the raw frames on the Fizeau flat (Fourier, C-64) | p in px | from M1 frames |
| **S3** | dx/dc of M3 against 2 (f_c / p)² = 0.889 mm per nm/lenslet², and against 2 (f_eff / p)² from M4 | σ_st × g (2 Dec: 1.022 ± 0.011) | from M3, M4 |
| **S4** | DM-only ratio dx/damp between sources and with the 11 Nov value (no SHS) | consistency of the DM response | from M3 |
| **S5** | SHSWorks absolute tilt against the raw spot displacement (2 Dec: ratio 1.45, 11 Nov: 1.0) | record of the anomaly, not used for F; related to Q-004 | from M4 |

### 4.3 Excluded (need a hardware or system change; listed so that the final report states it)

Five-hole mask on the DM (4.10, mask change); beam on graph paper (3.7, intervention in the beam); manual camera steps
(3.2, superseded); stage calibration with the IDS3010 (needs re-alignment on site); field lens out, pellicle 2 out, GC
in the direct beam (hypothesis H2 of the 2 Dec plan); laser diode (third source: the user allows only HeNe ↔ SLS201).
The OpticStudio values (17.71 design, 17.66 as built; expected bench 17.78 ± 0.10, §4.13) are the reference, not a
measurement.

## 5. Predictions and success criteria (fixed now, before any data)

- Expected, from the model ratio and the no-lens value: **17.78 ± 0.10** (C-73, §4.13). 2 Dec values: tilt
  calibration 17.79 ± 0.08, corrected cone scan 17.79, defocus rate 17.99 ± 0.05 (1 Dec, c interpolated); T2 (c during
  the scan) to be added when analysed.
- Per method and source: F, statistical error (N stated), and a **list** of systematic terms with their size
  (not summed unless independent). Repeatability: two repetitions per method and source wherever the time allows;
  repeat-to-repeat difference within 2 combined statistical errors, otherwise the method is flagged as not repeatable
  at that level.
- **Comparison rule (written now):** methods are compared pairwise through the scales they do *not* share. Two methods
  agree if they differ by less than 2 combined uncertainties (statistical + the systematics not common to both). A
  single "best value" is quoted only from methods that agree under this rule, as a weighted mean of independent
  methods (a method enters once, with its sources as a sub-mean), with the spread shown; disagreeing methods are
  reported with the scale or model that would have to be wrong, and by how much.
- Source dependence: the same method with HeNe and lamp within 2 combined statistical errors (1 Dec / 25 Nov defocus
  rate: 0.35 %). A larger difference is reported as a finding.
- *Added 15:45, after T2 was analysed (log 20261202 §2.5, report 4.15 Step 4; values of 2 Dec, lamp, field lens):*
  defocus rate T2 **18.098 ± 0.049** (c interpolated, primary), **18.054 ± 0.029** (c read during the scan), 18.109 ±
  0.035 (sharpness focus); 1 Dec 17.99 ± 0.05; tilt calibration T1 17.79 ± 0.08; cone scan of 1 Dec corrected for the
  Fresnel-fit bias 17.79. |dx/dc| = 0.913 against 2 (f_eff / p)² = 0.8825 from T1: ratio 1.035; the excess appeared
  between 11 and 25 Nov and is not explained by the timing of the SHS reading. **Prediction for the campaign, written
  now:** with no hardware change the defocus rate will again read 1-2 % above the tilt calibration and the cone scan,
  with both sources (25 Nov HeNe ratio 1.026-1.032, so the excess is not expected to depend on the source). The
  campaign is therefore expected to reproduce the discrepancy, not to resolve it; the deciding test needs hardware
  (§4.3). The summary report states this.
- *Consequences of T2 for M3 v8:* (1) c read at every stage position is kept, and c *during* becomes the primary
  definition (statistical error 0.29 % in F against 0.54 % with c interpolated; T2 is the only run with both), c
  interpolated the cross-check; (2) a warm-up state (0 nm, not analysed) before state 0: in T2 the first state was the
  zero-defocus outlier (+86 µm); (3) the analysis is one parabola through the whole r2 curve (v4), never the online
  5-point vertices of `run.log`; (4) r2 curves with jumps > 5 px² between neighbouring positions are flagged (T2 states
  10, 12).
- The analysis scripts (§7) are written and tested on the stored data of 1-2 Dec **before** the campaign; any change
  after the data is seen is logged with time and reason, and the pre-campaign version is kept.

## 6. Procedure and schedule

Common rules: start of day `scripts/morning_routine.py --source <source in the fibre>` (DM settled on the Fizeau flat),
then MTS50 homing check; one hardware owner at a time (DM: morning routine → `dm_hold` → each script → `dm_hold`); each
script resets the DM to zero on exit, so a 20 min hold of the Fizeau flat precedes every DM-dependent run; 120 s settling
after each DM step (M3), 60 s (M4); A/B/A order of states; darks with the shutter at the exposure used; every frame
kept only if complete; bench scripts in the background with a line-by-line log and a stall watchdog; the K-Cubes on the
EX6002 USB server are checked (`list_kinesis`) before each run and no other program uses the EX6002 meanwhile (2 Dec:
the K-Cubes dropped off the USB server at 12:21 and stopped T2).

**Day A, SLS201 lamp in (about 7 h):**

| step | what | time |
|---|---|---|
| A0 | snapshot, `shs_golden apply`, morning routine, homing check | 60 min |
| A1 | M1 + S2: 20 raw SHS frames + dark, DM Fizeau flat | 10 min |
| A2 | M2 cone scan rep 1 (far 18-50 mm, near 0-11 mm), DM Fizeau flat held | 25 min |
| A3 | M3 defocus rate v8, run 1 (16 states) | 85 min |
| A4 | M4 tilt calibration (Noll 2 / 3, ± 300 / ± 600 nm, 36 states) | 60 min |
| A5 | S1 map against raw spots | 15 min |
| A6 | M3 defocus rate v8, run 2 | 85 min |
| A7 | M2 cone scan rep 2; M6 lamp frames at best focus (OTF / PSF) | 35 min |
| A8 | M1 again (end-of-day pupil), snapshot | 15 min |

**Source swap by the user (end of day A or start of day B).** Then `shs_golden tune` for the HeNe (exposure only),
morning routine with `--source HeNe`.

**Day B, HeNe in (about 7 h):** B0 = A0; B1 = M1; B2 = M3 run 1 (wheel switched between SHS and GC as in v5/v6);
B3 = M4; B4 = M5 depth of focus (stack ± 3 mm, 0.05 mm steps, wheel for the GC near focus; SHS intensity map before and
after); B5 = M6 HeNe frames at best focus; B6 = M3 run 2; B7 = M2 cone scan (record; expected invalid edge fit);
B8 = M1 again, snapshot.

If only one day is available: day A without A6 and A7, then the swap and B1-B4. The order inside a day puts the two
repetitions of the main methods at different times of day, so that a drift shows as a repeat difference.

## 7. Preparation (offline, before the bench days; writing session, no hardware)

1. **Scripts, copied into the campaign folder and given a version line in their header:**
   - `p2_run_v8.py` = v7 + every GC frame saved as FITS (header: stage position, encoder, exposure, time, state k,
     DM amplitude, source, wheel), 2 raw SHS frames before and after each scan, SHSWorks maps of every reading;
   - `fn_scan.py` (1 Dec) with a near-side option and the source label; `tilt_cal.py` (2 Dec) with FITS instead of npy and
     a `--source` option; `dof_acquire.py` (30 Oct) updated to the present devices (GC in reflection, field-lens focus
     near 12 mm, wheel for HeNe) and FITS output; an OTF/PSF grab script with FITS cubes;
   - one analysis script per method (`m1_pupil.py`, `m2_cone.py`, `m3_defocus.py`, `m4_tilt.py`, `m5_dof.py`,
     `m6_otf.py`) and `compare_methods.py`, which reads only their json outputs and writes the comparison table and
     figure. Each analysis script runs on the stored 1-2 Dec data first (regression: same numbers as the log).
2. **Simulations:** Fresnel-fit bias for the lamp and the HeNe pupil profiles of the final layout (as O4 of 2 Dec), and
   the depth-of-focus fit on synthetic stacks with the measured apodisation; both give the corrections and their
   uncertainty before the data.
3. **Data volume:** about 40-80 GB for the two days (2 Dec: tilt run 5.1 GB, map/raw run 1.3 GB in npy); 703 GB free
   on C: (2 Dec). FITS with uint16 where the data are integer.
4. Checklist printed in the plan of each day (sources, wheel positions, exposures known to work: CLAUDE.md bench table).

## 8. Data, log and reports (the three deliverables, in this order)

1. **Data:** `data/YYYYMMDD/fn_campaign/<method>_<source>_<HHMMSS>/` per run: raw FITS, darks, SHSWorks maps, raw SHS
   frames (`.big` as written by SHSWorks, read by `shs_raw_tilt.py` / the rim fit), `run.log` line by line,
   `states.json`, `run_meta.json` (script version and sha256, bench snapshot name, source, devices and serials, read-back
   of every parameter written), and a `SHA256SUMS` file of the raw files. Analysis scripts next to their outputs in
   `data/YYYYMMDD/fn_campaign/analysis/`. Raw data are never overwritten or edited.
2. **Log** `logs/YYYYMMDD_session.md` of each day: an extended description of the work (every section opens with "In
   plain words"), the first results of each run with figures embedded from `data/` and full captions saying date,
   source, configuration and instrument (rule 13), every deviation from this plan with its time.
3. **New report** `reports/fnumber_final_layout/fnumber_final_layout.md` (written after the campaign, readability rules
   of the relay-align-workflow skill): glossary; the final layout and what was frozen; each method explained step by
   step, then its result with both sources; the scale checks; the comparison table (F, statistical, systematics, scales
   used, agreement under the rule of §5) and one summary figure; the final value(s) and what remains open; the excluded
   methods and why. `reports/output_fnumber/output_fnumber.md` gets a top note and a summary row pointing to it.
   `reports/claims.md`: one claim for the final-layout F-number and history lines on C-67, C-68, C-71, C-73;
   `reports/las_manifest.yaml`: scripts, reduced outputs and the raw runs cited by the report (`allow_large: true`
   where needed; the full raw set stays in the lab `data/` unless the user decides to copy it all to the LAS, see §10).
   Then build, artifact, LAS backup, git commit (end-of-day rules), and an independent review in `review/`.

## 9. Risks

- K-Cubes dropping off the EX6002 (2 Dec): checked before each run; a run that stops keeps its finished states.
- DM creep: 120 s settling and c read during the scan (M3); repeats at different times.
- HeNe flux flicker (± 10-22 %, 25-26 Nov): centroid and curvature methods are insensitive; the edge fit is not (M2 HeNe
  is a record only).
- SHS spot-count gate of the lamp out of date (A-42): spot count recorded, gate as in the morning report.
- A state change between day A and day B (temperature, injection): M1 at both ends of each day and the morning
  routine readings show it; the source comparison is then reported with that caveat.

## 10. Open choices for the user (not blocking the preparation)

- The dates of day A and day B.
- Whether the full raw set (40-80 GB) goes to the LAS shared Drive or only the runs the report cites.
- Whether a third, optional half day repeats M3 and M4 with the lamp after day B (a check that the bench did not move
  across the source swap).

## 11. Runs by source (added 2 Dec 2026, 15:45 CET)

**In plain words.** Each method is assigned to the lamp, to the laser or to both, with the reason. The work is then
grouped into four runs (two per source) plus an optional fifth. Each run can be started and checked on its own. The
source is swapped by the operator once, between the lamp runs and the laser runs. The optional fifth run needs a
second swap, back to the lamp.

### 11.1 Which source for which method

| id | method | SLS201 lamp | HeNe 632.8 nm | why |
|---|---|---|---|---|
| M1 | SHS pupil (rim fit, 50 % edge) | **yes** | **yes** | Cheap (raw frames). The pupil profile differs between sources (edge/centre about 0.7 lamp, 0.48 HeNe, 4.11), so the pair measures how much R depends on the profile. M3 and M4 use R. |
| M2 | Cone scan + Fresnel fit (+ 50 % edge, second moment, O4 correction) | **primary** | record only | HeNe edge carries coherent rings: on 18 Nov the fit drifted from 18.0 to 20.9 along the scan (4.11). Lamp edge smooth, fit validated by simulation (β = 0.995, 4.15). |
| M3 | Defocus rate v8 (c during the scan) | **yes, 2 runs** | **yes, 2 runs** | Centroid / curvature method, not sensitive to flicker or edge shape. Both sources test the source dependence of the 1-2 % excess (25 Nov HeNe ratio 1.026-1.032 vs 1 Dec lamp 1.023). |
| M4 | Tilt calibration (f_eff) | **yes** | **yes** | Centroids only. Does not use the stage. It is the reference against which M3 shows its excess. Two sources give two independent f_eff (the collimator is achromatic to < 0.1 % expected, to be checked). |
| M5 | Depth of focus / phase diversity | exploratory | **primary** | The model is monochromatic: a single λ is needed. Lamp spectrum not measured. |
| M6 | OTF cut-off, 2-D PSF fit | yes (secondary) | **primary** | Cut-off frequency = 1 / (λ F). Exact only for one λ. Lamp gives an upper limit with an effective λ. |
| S1 | SHS map vs raw spots | **yes** | **yes** | Scale check, 15 min. Repeating it with the HeNe excludes a source-dependent SHS scale. |
| S2 | Lenslet pitch | from M1 | from M1 | No extra time. |
| S3-S5 | ratios from M3 / M4 | derived | derived | No extra time. |

### 11.2 Runs

Before every run: `list_kinesis()` shows KSC101 68800503, KDC101 27005591 and FW102C. MTS50 is homed. DM on the
Fizeau flat held for ≥ 20 min (or the morning routine just finished). SHS darks at the exposure in use. Every run
writes `data/YYYYMMDD/fn_campaign/<method>_<source>_<HHMMSS>/` (§8).

**Run A1 — SLS201, morning (about 3.5 h).** Wheel 1 for the SHS and the GC1350. SHS about 380 ms (`shs_golden tune
--source SLS201`; read back).
1. Bench snapshot, `shs_golden apply` (0 differences), `morning_routine.py --source SLS201`, homing check (60 min).
2. M1 start of day: 20 raw SHS frames + dark (10 min).
3. M2 cone scan, repetition 1, far 18-50 mm and near 0-11 mm (25 min).
4. M3 defocus rate v8, run 1: warm-up state, then 16 states, c at every stage position (90 min).
5. 20 min Fizeau hold, then M4 tilt calibration, 36 states A/B/A (60 + 20 min).

**Run A2 — SLS201, afternoon (about 3.5 h).** Same settings.
1. S1 map vs raw spots, ± 200 nm Noll 4 (15 min).
2. 20 min Fizeau hold, M3 defocus rate v8, run 2 (110 min).
3. M2 cone scan, repetition 2; M6 lamp frames at best focus, 500-1000 frames + darks (35 min).
4. M1 end of day, bench snapshot (15 min).

**Source swap by the operator (end of day A or start of day B):** SLS201 out, HeNe in. Nothing else is touched. Check
the fibre connector seat (26 Nov: +740 nm defocus jump after a re-injection). Then `shs_golden tune --source HeNe`
(exposure only, expected 21-30 ms at wheel 1 with the present tube). Find the GC1350 wheel position with peak 0.4-0.6
at best focus and record it. The scripts switch the wheel between SHS and GC readings as in v5/v6.

**Run B1 — HeNe, morning (about 3.5 h).**
1. Bench snapshot, `shs_golden apply`, `morning_routine.py --source HeNe`, homing check (60 min).
2. M1 start of day (10 min).
3. M3 defocus rate v8, run 1, wheel switched for each camera (90 min).
4. 20 min Fizeau hold, then M4 tilt calibration, 36 states (80 min). GC wheel position fixed for the whole run.

**Run B2 — HeNe, afternoon (about 3.5 h).**
1. S1 map vs raw spots (15 min).
2. M5 depth of focus: stack ± 3 mm around focus, 0.05 mm steps; SHS intensity map before and after (40 min).
3. M6 HeNe frames at best focus (20 min).
4. 20 min Fizeau hold, M3 defocus rate v8, run 2 (110 min).
5. M2 cone scan (record only), M1 end of day, bench snapshot (40 min).

**Run C — SLS201 again, optional half day (about 3 h, second swap HeNe → SLS201).** Morning routine, M1, M3 (one
run), M4. Purpose: show that the bench did not change across the swap. The lamp values of A1/A2 and C must agree
within 2 combined statistical errors. Without run C, a lamp/HeNe difference cannot be told apart from a change of the
bench between the days.

**If only one day is available:** A1 then the swap then B1. That gives M1, M3 (one run per source), M4 (both sources)
and M2 lamp. M5, M6, S1 and the repetitions are left out, and the report says so.

## 12. Dates (user, 2 Dec 2026, about 15:50 CET)

Run A (A1 + A2, SLS201) starts at once, 2 Dec from 15:53 (the lamp has been in since the morning). In the evening the
first part of the report is written and the bench is switched off. On 3 Dec in the morning the user swaps the source to
the HeNe and runs B1 and B2 follow. Run C (SLS201) is wanted, after B; it needs a second swap by the user. The offline
preparation of §7 is cut down to what run A needs (log 20261202 §5): the scripts of 1-2 Dec unchanged, plus the
defocus-rate v8 and the OTF grab. The per-method analysis scripts are written while run A runs and are tested on the
1-2 Dec data before they are applied to run A.
