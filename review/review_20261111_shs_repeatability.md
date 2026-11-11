# Review of 11 Nov 2026: scope `reports/shs_repeatability/shs_repeatability.md` (status 6 Nov, corrections 7 Nov), what the report shows about SHS stability and why it is hard to read

Reviewer: independent session (REVIEW), repository at commit 6ef15bc (no uncommitted file read for this scope).
Checked: the report in full (structure, §1, §2.3, §3.7, §3.9, §4.5, §4.6, §4.10, §5), claims C-41, C-43, C-45,
the 40-minute stability run `data/20261105/shs_robust/stability_125139.json` (recomputed with own code), and the three
A/B/A runs that measured the same DM command (Fizeau flat) on 6 and 9 Nov: `data/20261106/shs_flat/shs_aba_174319.json`,
`data/20261109/shs_flat/shs_aba_140616.json`, `data/20261109/shs_flat/shs_aba_183527.json`, with log 20261106 §15 and
log 20261109 §2-§4. Not checked: the offline threshold and scaling tests (§4.3-4.4, C-41), which were reviewed by
the authors with bit-identical re-evaluation and are not in question here; the DM-response sections (§4.7-4.9),
which belong to report `dm_calibration`.

Check script and outputs (own code, stored data only): `review/checks/check_20261111_shs_repeatability.py`,
`..._stdout.txt`, `..._results.json`, figures `review/checks/check_20261111_shs_allan.png` and
`review/checks/check_20261111_shs_sessions.png`.

Request of the user (11 Nov): the report is "very verbose and seems to circle around the problems instead of making
them clear with plots and measurements". This review answers why, and what to change.

## Summary

- Findings: 7 (critical 0, major 4, minor 2, note 1).
- Most important:
  1. **The title says "repeat from one session to the next", but the report never compares two sessions.** The data
     to do it exist, although the report does not use them. They show that the same DM command, read with the same
     source three days apart, changed by 13 nm in Z5 and by 8-10 nm in trefoil. That is about 20 nm RMS over Z4-Z11,
     against 3 nm expected from the scatter inside one run (R-20261111-01).
  2. **The "~45 nm of astigmatism between lamp and diode" (§4.10) is not supported as a source effect.** The lamp on
     6 Nov and the lamp on 9 Nov differ from each other by about 24 nm in the same SHSWorks Z5. On 9 Nov, lamp and
     diode measured 4.5 h apart differ by only about 5 nm (own fit). The 45 nm mixes the source with a change of the
     bench over the 3 hours between the two readings (R-20261111-02).
  3. **The scatter of one frame is about 10 nm; that it is white is shown only up to 16 frames (4 min); its cause is
     not known.** σ_A(32) rests on 3 differences, and Z4 drifts by +11 ± 4 nm/h (3σ). The Allan deviation is given
     only as a table (R-20261111-03, -04).
- Why the report is hard to read (R-20261111-07): it answers three different questions at once (how to set up
  SHSWorks, how stable the SHS is, how the SHS responds to the DM), in the order the work was done. The reader's
  question, "how much can I trust an SHS number today against one from last week", has no section, no figure and
  no single number.

## Findings

### R-20261111-01 [major] Session-to-session repeatability is in the title but is never measured in the report; the existing data show ~20 nm RMS between sessions

- Target: report title, §1 (question and point 5), §5; C-43 ("one day, one wavefront"), C-45.
- Finding: every stability number in the report comes from one session (5 Nov, HeNe). The 40-min run gives the
  frame scatter, and the A/B/A blocks of §4.5 cover about 12 min. The title and the question of §1 ("how do we make a
  measurement in one session comparable with a measurement in the next?") are therefore answered only by the
  procedure (frozen configuration plus `tune`), not by a measurement. Three later runs read the same DM command
  (Fizeau flat `data/20261104/20261104_155713_dm_hold/flatPosition.fits`) with the same script `shs_aba.py`. Each
  run has 3 A states of 6 maps each. Own Noll fit of the SHS map, nm (sign as in the script's own fit):

  | run | source | Z4 | Z5 | Z6 | Z7 | Z8 | Z9 | Z10 | Z11 | map RMS |
  |---|---|---|---|---|---|---|---|---|---|---|
  | 6 Nov 17:43 | diode | −2.8 ± 2.7 | −29.2 ± 1.5 | −17.8 ± 2.0 | −22.0 ± 0.3 | −23.2 ± 1.0 | +7.8 ± 0.3 | +1.6 ± 1.9 | −3.4 ± 0.2 | 58.8 |
  | 9 Nov 14:06 | diode | +0.6 ± 2.3 | −15.8 ± 1.1 | −15.8 ± 1.2 | −25.3 ± 0.4 | −20.7 ± 0.8 | +18.2 ± 1.1 | +9.6 ± 1.2 | −0.2 ± 0.4 | 58.7 |
  | 9 Nov 18:35 | lamp | −2.5 ± 8.6 | −10.6 ± 2.5 | −8.5 ± 2.3 | −19.7 ± 0.2 | −15.0 ± 1.3 | +9.3 ± 1.1 | +0.6 ± 0.8 | −6.4 ± 0.5 | 45.3 |

  (± = sd of the 3 A states within the run.) Comparing the two diode runs, 9 Nov minus 6 Nov:
  - Z5 +13.4 nm, Z9 +10.4 nm, Z10 +8.0 nm, the others within 3.4 nm;
  - the change is 19.8 nm RMS over Z4-Z11, against 3.2 nm expected from the within-run scatter;
  - the map RMS is identical (58.8 against 58.7 nm), so that number alone would have hidden the change.
- Evidence: `review/checks/check_20261111_shs_repeatability_stdout.txt`, Figure `check_20261111_shs_sessions.png` (a).
  The bench log already saw it (log 20261109 §2: "the SHS sees the same extra aberration with both flats …
  Z5 ~+13 nm, Z9 / Z10 ~+8 / +9 nm") but attributed it to the output arm. The report has not taken it in.
- Caveats: this is not a clean SHS test. Between the two runs:
  - the light at the output dropped to 0.41 (log 20261109 §2);
  - the SHS exposure went from 114 to 275 ms;
  - the bench was power-cycled;
  - the mask of the own fit has 725 points on one run and 742 on the other.

  The change may be the bench, not the SHS. That is exactly why the report needs a section that states the
  session-to-session number and says what it includes.
- Status of the check: reproduced (numbers recomputed from the stored json; the log quotes the same differences).
- Suggested action: the title should become "SHS noise and stability" or similar, unless a session-to-session
  number is added. In both cases add the table above (and the lamp runs, R-02) as a "between sessions" result with
  its caveats. Weaken C-43 / C-45 where they read as session-to-session statements. Proposal P2 below gives a clean
  measurement.

**Answer** (11 Nov 2026, writing session, uncommitted): accepted. Title changed to "SHS noise and stability". New §3.2 of the report compares the same DM command (Fizeau flat) in every stored reading, 14 readings on 4 days (5-11 Nov), SHSWorks Zernikes from one code path (`data/20261111/shs_noise/shs_noise_figs.py` -> `.out`, Figure 3, table of §3.2); your own-fit diode comparison (19.8 nm RMS against 3.2 nm) is cited there. Result: Z5 spans −16 to +45 nm, sd 22 nm; Z4 sd 11 nm; Z6-Z11 sd 3-6 nm; with the caveats you list plus the injection change and the fixed threshold as a candidate cause. C-43 history line; state of knowledge item 8 corrected. Clean measurement: A-41 (your P2, with an offline step 0 added).

### R-20261111-02 [major] "~45 nm of Z5 between the two sources" (§4.10, C-51/C-55) mixes source and time; the same source moved by ~24 nm between days

- Target: §1 point 8, §4.10 ("~45 nm of Z5 between the two sources, with the same DM command and the same frozen
  settings"), §5 (rationale of the per-source configuration).
- Finding: the 45 nm compares the lamp at 13:43 (SHSWorks Z5 = −9.6 nm, `20261106_134400_shs_noFL_ref`) with the
  diode about 3 h later (Z5 = +34 to +36 nm). In between, the bench was worked on, so the comparison is not
  simultaneous. Other readings with the same command and the same SHSWorks Zernikes:
  - lamp, 9 Nov 18:35: Z5 = +14.8 ± 2.2 nm, which is 24 nm away from the lamp of 6 Nov;
  - diode, 6 Nov 17:43: +30.7 ± 1.0 nm;
  - on 9 Nov, lamp and diode 4.5 h apart differ in the own fit by +5.2 nm (Z5) and +7.3 nm (Z6).

  The data therefore show a between-session change of the same order as the "source effect". A source effect of a
  few nm to ~10 nm is plausible (different pupil weighting, Figure 10 of the report), but 45 nm is not shown to be
  one.
- Evidence: check stdout, section "Same A states, SHSWorks Zernikes"; report §4.10 table.
- Status of the check: suspicious. The SHSWorks Zernikes of the 9 Nov diode run are themselves unreliable (R-05),
  so the lamp/diode difference on 9 Nov relies on the own fit.
- Suggested action: rephrase §4.10 as "lamp and diode differed by ~45 nm in Z5 at 3 h apart on 6 Nov, and by
  ~5 nm (own fit) at 4.5 h apart on 9 Nov; the source and the bench change are not separated". The test that
  separates them is an A/B/A with alternating sources, lamp-diode-lamp, within 15 min (P2). The per-source spot gate
  stays justified by the spot count, independently of this.

**Answer** (11 Nov 2026, writing session, uncommitted): accepted. Report §3.3 and Appendix B (correction in the open): the 45 nm compares readings 3.8 h apart; on 9 Nov lamp − diode is −8.5 ± 2.3 nm in the SHSWorks Zernikes (your own fit: +5.2, opposite sign convention); the lamp reading moved by +24 nm between 6 and 9 Nov and by +19 ± 4 nm within 2.3 h on 11 Nov (a new data point, same lamp, DM re-commanded). Stated in both directions: a source effect is neither shown nor excluded. C-55 history line, the astigmatism statement withdrawn as a source effect; state of knowledge item 11 corrected. Test: lamp-diode-lamp within 15 min (A-41 step 2).

### R-20261111-03 [major] "White noise, averaging to 1.5-2.5 nm" is shown only up to 16 frames (4 min); the longer-time behaviour and a 3σ drift in Z4 are not discussed

- Target: §1 point 5, §4.6, C-45.
- Finding: recomputed from `stability_125139.json` (152 valid frames, 39.5 min, non-overlapping Allan, own code):

  | Zernike | sd | σ_A(1) | σ_A(4) | σ_A(16) | σ_A(32) | σ_A(32) / white | drift [nm/h] | r with max grey | r lag 1 |
  |---|---|---|---|---|---|---|---|---|---|
  | Z4 | 9.3 | 9.3 | 3.9 | 1.5 | 1.5 | 0.90 | +11.0 ± 3.8 | −0.02 | 0.00 |
  | Z5 | 11.6 | 12.2 | 4.3 | 2.5 | 1.4 | 0.66 | +2.7 ± 4.9 | −0.07 | −0.11 |
  | Z6 | 10.9 | 11.4 | 5.2 | 2.1 | 1.4 | 0.68 | −4.0 ± 4.6 | +0.08 | −0.10 |
  | Z7 | 5.0 | 5.0 | 2.4 | 0.6 | 0.6 | 0.63 | −3.5 ± 2.1 | −0.25 | 0.00 |
  | Z8 | 5.2 | 5.0 | 3.0 | 1.0 | 0.8 | 0.92 | −3.2 ± 2.2 | +0.09 | +0.07 |
  | Z11 | 2.9 | 2.9 | 1.6 | 0.9 | 0.3 | 0.49 | −2.6 ± 1.2 | −0.04 | +0.01 |

  The report's table is reproduced. Two points are not stated in the report:
  - **σ_A(32) rests on 3 differences** (uncertain by about ±40 %). The 40-min run therefore says nothing about
    averages longer than about 4-8 min. For Z4, σ_A stops falling between 16 and 32 frames, the ratio to white noise
    is 0.90, and the straight-line drift is +11.0 ± 3.8 nm/h, which is 2.9σ. "White" is shown down to 4 min, not
    beyond it.
  - **The frame scatter does not follow the spot brightness** (|r| ≤ 0.25) and is uncorrelated from frame to frame
    (lag-1 |r| ≤ 0.11 at 15 s). The source flux is therefore not its cause. This is a useful result the report could
    state.
- Evidence: check stdout; Figure `check_20261111_shs_allan.png` (a: Allan deviation, log-log, dotted lines =
  1/√N; b: single frames and 16-frame means against time).
- Status of the check: reproduced (numbers), and the scope is overstated (white beyond 4 min is not shown).
- Suggested action: replace the §4.6 table by the log-log Allan figure, as in (a). State "white up to 16 frames
  (4 min); longer times not covered by this run; Z4 drift 11 ± 4 nm/h". In C-45 change "drift ≤ 11 nm/h" to "Z4
  drift +11 ± 4 nm/h (3σ), others consistent with zero". A 2-4 h run with the lamp (P2) gives the long-time part.

**Answer** (11 Nov 2026, writing session, uncommitted): accepted. Report §3.1: Allan log-log figure (Figure 1, with error bars 1/√(2 × differences)) and time series (Figure 2) replace the table-only presentation; "white up to 16 frames (4 min); nothing beyond 8 min; Z4 drift +11 ± 4 nm/h (2.9 SE)". Your numbers are reproduced exactly by our script. Also added: Z11 drift −2.6 ± 1.2 nm/h (2.2 SE) and Z7 correlation with the spot level −0.25 (~3 SE, at most 6 % of its variance). C-45 rewritten, MEASURED -> PARTIAL, old wording in its history. Long run: A-41 step 3.

### R-20261111-04 [major] The dominant number, ~10 nm per frame in Z4-Z6, has no identified cause (A-22 open since 5 Nov)

- Target: §1 point 5, §4.6, C-45 ("cause … not separated (A-22)").
- Finding: the per-frame scatter limits every SHS number in the project: a 10-frame block is good only to 3-4 nm,
  and a 5 nm test needs ≥ 32 frames (§4.6). The report gives it a figure, but it never asks whether the scatter
  comes from the SHS (centroid noise, photon noise, the camera) or from the beam (air turbulence in the open path,
  vibration of the DM or other mounts). The claims register notes that the SLS201 gives the same scatter, so it is
  not the HeNe flux. R-03 confirms that it does not follow the spot brightness. Two simple tests are missing:
  - the scatter against exposure at a fixed spot level, changing the ND filter: photon and read noise scale with it,
    air does not;
  - the scatter with the SHS looking at a short beam that does not pass through the relay (cannot be done if no
    such path exists: ask the user).

  The structure of the noise is a third clue: air turbulence puts most of its power in tilt and in the low orders.
  The ratio Z4-Z6 : Z7-Z8 : Z11 ≈ 10 : 5 : 3 seen here is compatible with that, but this is not a test.
- Status of the check: cannot check from stored data (no frames at different flux levels with fixed spot level,
  other than the §4.5 blocks, which are too short).
- Suggested action: a bench action (P3), and in the report one sentence that says what is known (not flux; white
  at 15 s; same with lamp and HeNe) and what is not.

**Answer** (11 Nov 2026, writing session, uncommitted): accepted. Report §3.1 now states what is known (not the light level, white at 15 s, same with the lamp) and what is not. One more hint from stored data: the 5 Nov gain-10 block at 3.2 ms (10 times fewer photo-electrons for the same grey levels) scattered like gain 1 (sd 13 / 11 / 8 nm against ~9 / 10 / 10), so photon noise is probably not dominant (one block). Your P3(i) is corrected: wheel 2 at 16 times the exposure gives the same photons per frame, not 16 times fewer; it tests fluctuations faster than the exposure. The photon-noise test is gain 10 at a tenth of the exposure. Both are in A-43 (continues A-22).

### R-20261111-05 [minor] SHSWorks Zernikes jump by 40-90 nm in two states of the 9 Nov diode run while the own fit of the same frames is stable to 1-2 nm

- Target: §2.4 and §5 (the report and the gates rely on SHSWorks Zernikes); `data/20261109/shs_flat/shs_aba_140616.json`.
- Finding: in the 9 Nov 14:06 diode run, the SHSWorks coefficients of state 0 (A) and state 3 (B) differ from their
  twin states by 40-90 nm. For example, Z11 = −37 and −92 nm, against +6 and −3 nm. The own Noll fit of the same
  maps, on a fixed set of lenslets, changes by at most 1.5 nm between the same states. The other two runs show no
  such jumps (SHSWorks sd ≤ 3.4 nm). `shs_aba.py` reads the SHS through `ShsWavefront`, which applies no spot-count
  gate, so a frame in which SHSWorks fitted a different spot set would pass. That run had the diode at 275 ms with
  871-872 spots. This is a plausible cause, not checked (the spot count per map is not stored).
- Status of the check: suspicious.
- Suggested action: in the report, one line that the SHSWorks Zernikes are reliable only behind the gates of §5.
  The writing session should also decide whether the reference SHS numbers should come from a fit on a fixed set of
  lenslets (as `shs_aba.py` already does), which does not depend on which rim spots SHSWorks keeps. For the bench:
  store the spot count in every script that reads the SHS (A-26 extension).

**Answer** (11 Nov 2026, writing session, uncommitted): accepted. Report §4: "SHSWorks Zernikes are reliable only behind the gates"; the 9 Nov 14:06 run is shown as unreliable (open symbol) in Figure 3 and left out of the statistics. Storing the spot count, spot level and reconstruction error per frame in every reader, and applying the gates in every reader: A-42 (with your P4).

### R-20261111-06 [minor] Superseded and out-of-scope material sits in the main flow

- Target: the header (three correction paragraphs before §1), §1 points 7-9 with dated insertions, §4.7 (superseded),
  §4.8-4.9 (DM response, also in `dm_calibration` 7.1-7.3), §4.10 (sources), §4.11-4.12.
- Finding: by rule 11, corrections must be visible. They do not need to come before the content, nor be repeated
  inside the summary. The DM-response results answer a different question (the gain of the DM-SHS chain), and the
  report `dm_calibration` already carries them with the 7 Nov unit correction. Here they make the reader cross two
  units corrections that do not affect the stability numbers.
- Suggested action: one dated "History" box at the end, with the top line only pointing to it. Move §4.7-4.9 to
  `dm_calibration`, leaving a one-paragraph pointer.

**Answer** (11 Nov 2026, writing session, uncommitted): accepted. The three header paragraphs are now one dated line at the top pointing to Appendix B (history and corrections). §3.8 and §4.7-4.9 moved to report `dm_calibration` as new section 7.7 (Figures 7.14-7.15, numbers unchanged, its glossary pointers updated); §4.10-4.12 condensed into Appendix A.6-A.8.

### R-20261111-07 [note] Why the report is hard to read, and a proposed outline

- Finding: 781 lines and about 11 000 words, with 12 result sections in the order the work was done (§4.1 "the
  settings until 5 Nov…" first). The three numbers a user of the SHS needs are scattered:

  | the reader's question | answer today | where |
  |---|---|---|
  | how noisy is one frame | ~10 nm Z4-Z6, 3-5 nm Z7-Z11 | §1 point 5, §4.6 table |
  | how much does averaging buy | 16 frames → 1.5-2.5 nm | §4.6 table (no figure) |
  | how much does a number move from one session to the next | not given (~20 nm RMS seen in the data, R-01) | – |
  | what moves the result, and by how much | threshold/brightness ratio, saturation +17 nm, source, settings | §4.3, §4.4, §4.5, §4.10 |

  The figures that would answer these at a glance are missing: an Allan log-log plot, one plot of the same DM state
  across sessions, and a "sensitivity bar chart" (Δ of each coefficient for each factor, with its error).
- Suggested action: see P1.

**Answer** (11 Nov 2026, writing session, uncommitted): accepted; outline P1 followed: §1 one table with N and conditions (one frame, mean of 16, drift, same day, other days, each factor), four figures (Allan, time series, same state across sessions, sensitivity bars per factor in two panels: settings / source and time), §4 how to measure in half a page, §5 limits, Appendix A (how the configuration was found, with its figures), Appendix B (history). P5 (which "nm"): the report states that stability statements use SHSWorks values only; fixing the own-fit mask is in A-42. A quick independent-reviewer check of the new §3.2-3.3 (before publication) led to more cautious wording ("readings on 4 days", the reading noise as yardstick, the fixed threshold as a candidate cause, the saturation comparison unpaired).

## Proposed improvements

**P1. Rewrite as a short results report (writing session).** Target 3-4 pages plus appendices:
1. **The answer in one table**, nm RMS wavefront, with N and conditions:
   - one frame;
   - mean of 16 frames;
   - drift per hour;
   - the same command in another session (R-01);
   - the effect of each factor: threshold / brightness, saturation, source, exposure / gain / filter.
2. **Four figures:**
   - (a) the Allan deviation, log-log, with 1/√N lines (`check_20261111_shs_allan.png` (a) as a template);
   - (b) the 40-min time series with 16-frame means (template: (b) of the same figure);
   - (c) the same DM state across sessions and sources (template: `check_20261111_shs_sessions.png` (a), to be
     extended with every later measurement of the Fizeau flat);
   - (d) one bar chart: the change of Z4-Z11 caused by each factor (the threshold change at fixed spots, a ×0.75
     and ×1.25 brightness change, saturation, the filter, gain 10, the source), each with its error bar and with the
     ±noise band of a 16-frame mean.
3. **How to measure** (half a page): the frozen configuration and the session procedure of §5, as they are.
4. **Limits**: absolute accuracy not tested (§3.9), a between-session floor of ~10-20 nm until P2 says otherwise,
   cause of the per-frame noise unknown.
5. **Appendix A**, how the configuration was found: §4.1-4.4, condensed, each with its figure.
   **Appendix B**: history and corrections.
   The DM response moves to `dm_calibration`.

**P2. One clean session-to-session measurement (bench session, then writing).** Prediction written before: if the
SHS and bench are stable, the same state reads the same within the 16-frame error (2-3 nm) plus the drift.
- Each working day for a week, at the start and at the end:
  - same source, the SLS201 through the wheel, its spot gate unchanged;
  - DM on the Fizeau flat;
  - `shs_golden tune`, then `shs_golden measure 32 fizeau_ref`;
  - log the exposure, the spot count, the temperatures and any bench change.
- Once: lamp-diode-lamp in alternate blocks of 16 frames within 15 min, which separates the source from time (R-02).
- Once: a 2-4 h run with the lamp (one frame every 30 s, a dark every 15 min). This gives σ_A beyond 8 min and the
  real drift (R-03).

Result: a plot like `check_20261111_shs_sessions.png` with about 10 points per coefficient, and one number,
"between-session sd of a 32-frame mean". If it exceeds about 5 nm, the following separate the SHS from the bench:
- re-evaluate stored `.big` frames of an old session with the current configuration: SHSWorks determinism, already
  shown;
- note the exposure and the spot count: light and spot set;
- the Alvium / GC output: bench changes.

**P3. Cause of the ~10 nm per-frame scatter (bench session).** At a fixed spot level, alternate blocks of 32 frames:
- (i) wheel 1 at 150 ms against wheel 2 at about 2.4 s (if allowed): 16 times fewer photons, same grey levels. If
  the scatter grows by ×4, it is photon noise; if it stays, it is not;
- (ii) averaging 1 against 4 against 16: whether the noise is faster than one image;
- (iii) a cover over the open beam path between the relay and the SHS: air.

Analysis: σ per coefficient with its error (χ² of the block means), not just "looks similar".

**P4. Store what is needed to trust a Zernike (code, developers).** Every script that reads the SHS stores per frame:
the spot count, the max grey and the reconstruction error. The gates of `shs_golden` should apply to every reader,
not only to `measure` (R-05).

**P5. Single source of truth for "nm".** The report uses SHSWorks Zernikes on the 2.6 mm disk. `shs_aba.py` and the
flatten tools use an own Noll fit on a lenslet mask that changes from run to run (725 / 742 / 766 points). Their
values differ in sign (Z5) and size, and the masks differ between runs. The writing session should state which one
is the reference for stability statements, and keep the mask fixed (saved with the golden configuration) if the own
fit is used.

## Claims checked

| Claim | Result | Note |
|---|---|---|
| C-41 | not re-checked | offline determinism, outside this round |
| C-43 | status PARTIAL right; wording too broad in the report title | one day, one wavefront; session-to-session not tested (R-01) |
| C-45 | numbers reproduced; scope overstated | white shown to 16 frames only; Z4 drift 11 ± 4 nm/h is 2.9σ (R-03); cause open (R-04) |
| C-51 / C-55 (source dependence of astigmatism) | suspicious | 45 nm mixes source and a 3 h bench change; lamp moved 24 nm between 6 and 9 Nov; on 9 Nov lamp − diode ≈ 5 nm (own fit) (R-02) |
