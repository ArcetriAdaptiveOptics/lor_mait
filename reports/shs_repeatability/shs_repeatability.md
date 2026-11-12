# SHS noise and stability

*Report — status 12 Nov 2026 · sources: session logs 5-12 Nov 2026, stored data re-analysed on 11 Nov · prepared with Claude (Anthropic) from the bench logs*

*12 Nov 2026 (log 20261112 §1): new §3.4, the first runs of the daily "morning routine" (A-41): after a mirror
command the defocus reading starts 37-82 nm high and needs 20-25 minutes to settle; two settled readings of the same
command one hour apart agree within 3 nm in Z5-Z8 and Z11 (5.5 nm in defocus). §1 table, §4 (settling time 20 min instead of 15)
and §5 updated.*

*11 Nov 2026: rewritten after the independent review `review/review_20261111_shs_repeatability.md` (proposal P1):
results first, four new figures, the same DM command compared across sessions for the first time, the setting-up
history moved to Appendix A, the DM-response sections moved to report `dm_calibration` 7.7. Two earlier statements are
corrected (the "~45 nm of astigmatism between lamp and laser diode", and the scope of "white noise"): Appendix B.*

**How to read this report.** §1 answers the question in one table. §2 defines every term. §3 gives the evidence, one
figure per question. §4 says how to take an SHS measurement, §5 what is not known. Appendix A tells how the frozen
configuration was found (5-6 Nov), Appendix B the history and the corrections. Unless stated otherwise "nm" is nm RMS
of wavefront in one Zernike coefficient (Noll normalisation) on the 2.6 mm SHS disk, and "±" is a standard error.
"Log YYYYMMDD §n" is section n of `logs/YYYYMMDD_session.md`; C-xx, A-xx are entries of `reports/claims.md`.

## 1. The answer

**Question.** How much can we trust a number read by our Shack-Hartmann wavefront sensor (SHS): how noisy is one
reading, how much does averaging help, how far does the same wavefront move within a day and from one session to the
next, and what else moves it?

**Answer.** Within a few minutes the SHS is precise: one reading scatters by about 10 nm in defocus and astigmatism,
and the mean of 16 readings (4 minutes) is good to 1.5-2.5 nm. Over hours and days it is not: the same mirror command,
read 14 times on 4 days between 5 and 11 Nov, gave values that differ by up to 61 nm in one astigmatism term (Z5) and
by 10-30 nm in defocus, 3 to 5 times the noise of those readings; the other terms stay within about twice it. Between
the readings the light source, its injection, the pupil illumination and spot count, power cycles and the mirror's
history all changed, and any of them, including the way the sensor software treats a different illumination, can
cause it; the data do not separate them yet. Today an SHS number should be compared only with another one taken in the
same session, interleaved.

| what | Z4 / Z5 / Z6 | Z7 / Z8 / Z11 | N, conditions |
|---|---|---|---|
| one reading (sd) | 9.3 / 11.6 / 10.9 | 5.0 / 5.2 / 2.9 | 152 frames, 40 min, HeNe, 5 Nov (§3.1) |
| mean of 16 readings, 4 min | 1.5 / 2.5 / 2.1 (±25 %) | 0.6 / 1.0 / 0.9 | same run, Allan deviation (Figure 1) |
| drift [nm/h] | **+11 ± 4** / +3 ± 5 / −4 ± 5 | −3.5 ± 2.1 / −3.2 ± 2.2 / −2.6 ± 1.2 | same run; nothing known beyond 8 min |
| same command, same day, +2.3 h | −2 / **+19 ± 4** / −1 | +1 / −2 / +1 | lamp, 11 Nov, 3-frame readings (§3.2) |
| same command, re-applied after 1 h, both settled | +5.5 / −2.8 / +1.5 (± 1.1) | −0.9 / +0.1 / +1.6 (± 0.3-0.6) | lamp, 12 Nov, 64-frame readings (§3.4) |
| first minutes after a mirror command | Z4 **+37 to +82** high, settles in 20-25 min | Z8, Z11 rise by 8-10 | 3 runs, 12 Nov (§3.4, Figure 5) |
| same command, other days (sd; range) | 11 / **22** / 4; 37 / **61** / 13 | 4 / 6 / 3; 14 / 18 / 9 | 14 readings, 4 days, 3 sources (Figure 3) |
| threshold 450 → 300, same spots | −1 / **+34 ± 5** / −11 ± 4 | −2 / −3 / +6 | same 12 frames, offline (Figure 4a) |
| saturated spots | +2 / **+20 ± 4** / −4 | +1 / −3 / 0 | 27 frames against 118, not paired |
| exposure ×0.75 or ×1.25, gain 10, ND filter | ≤ 10 (6 of 24 values at 2-2.7 SE) | ≤ 5 | 10-frame online blocks |
| brightness ×0.7, threshold fixed / scaled | 16-45 (spots lost) / **< 0.5** | | same 6 frames, offline |
| lamp − diode | Z5 −44 (6 Nov), −9 (9 Nov) | | 3.8 / 4.5 h apart: **not separated from time** (§3.3) |

(nm of wavefront; ± = standard error; sd = standard deviation; SE = standard error.)

What it means in practice:
- a difference between two mirror commands, measured interleaved within minutes, is good to ~2 nm per coefficient
  with 16 readings per state (report `dm_calibration` 7.7 uses this);
- an SHS value taken today and one taken last week can differ by 10-20 nm in Z4 and Z5 (up to 60 nm in Z5) for the
  same mirror command; such a comparison needs a reference measured in both sessions;
- the absolute accuracy of the SHS has not been tested (§5).

## 2. Terms

| term | meaning |
|---|---|
| **SHS, frame** | Optocraft SHR4-075-GE Shack-Hartmann sensor at the bench output, read by the vendor program **SHSWorks** 12.003.3 (lenslets 75 µm, camera 3.45 µm pixels, 12 bit). A **frame** (reading) is one SHSWorks evaluation of the average of 4 camera images |
| **Zernike coefficients** | Noll numbering: Z4 defocus, Z5 / Z6 astigmatism at 45° / 0°, Z7 / Z8 coma, Z11 spherical; RMS of the term on the 2.6 mm disk, nm of wavefront, Zemax sign; the SHSWorks coefficients converted from ISO "Fringe" by `relay_align/lab/devices.py`. The **own fit** of some scripts (`shs_aba.py`) uses another lenslet set and sign convention and is not used here |
| **spot level, saturated** | spot level = brightest spot of a frame / full scale (4095 grey levels); a saturated spot is at full scale |
| **threshold** | SHSWorks uses a lenslet only if its spot has pixels above this grey level, and computes the centroid from those pixels (Appendix A.3); frozen at 450 |
| **frozen configuration, gates** | `lab/shs_golden/golden.yaml` fixes every SHSWorks setting; the gates accept a frame only with no error, the expected spot count of the source, spot level 0.62-0.90 and the 2.6 mm Zernike disk (§4) |
| **camera gain, ND filter** | camera amplification (1 in the frozen configuration); neutral-density filters in the filter wheel of the source path (position 1 empty) |
| **sources, injection** | HeNe laser 632.8 nm; **lamp** = Thorlabs SLS201 halogen lamp; **diode** = 632 nm laser diode (from 6 Nov). Until 6 Nov afternoon the lamp fibre bypassed the filter wheel; since then every source goes through it |
| **Fizeau flat** | the DM command that makes the deformable mirror flat on the interferometer (`data/20261104/20261104_155713_dm_hold/flatPosition.fits`), used here as the fixed test wavefront |
| **standard deviation (sd), standard error** | scatter of single values; uncertainty of a mean of N values, sd / √N for independent values |
| **Allan deviation σ_A(N)** | the frames averaged in consecutive groups of N; RMS of the differences of neighbouring groups / √2. It falls as 1/√N for noise independent from frame to frame (**white**) and stops falling with a drift; with M groups it is uncertain by about 1/√(2(M − 1)) |
| **offline evaluation, online A/B/A** | a stored raw frame evaluated again in SHSWorks with other settings (bit-identical if nothing changes); blocks of 10 live frames A B A B' A ..., each B (one setting changed) compared with the two A blocks around it |

## 3. Results

### 3.1 Noise of one reading, and what averaging buys

**One reading scatters by 9-12 nm in Z4-Z6 and 3-5 nm in Z7-Z11; the scatter is independent from reading to reading
up to averages of 16 readings (4 minutes), where it reaches 1.5-2.5 nm and 0.6-1.0 nm; beyond 8 minutes this run
says nothing, and defocus drifts by +11 ± 4 nm/h.**

*Measurement* (`data/20261105/shs_robust/stability.py`, log 20261105 §11): HeNe, DM on the Fizeau flat, bench
covered, frozen configuration; one accepted frame every 15 s for 40 minutes, a new dark every 10 minutes, air and
camera temperatures logged. 152 of 160 frames passed the gates (7 too bright, 1 with a spot missing). *Analysis*
(own code on the stored results, `data/20261111/shs_noise/shs_noise_figs.py` -> `shs_noise_figs.out`; the same
numbers as the review check `review/checks/check_20261111_shs_repeatability_stdout.txt`).

![Figure 1. Allan deviation of the SHS Zernike coefficients over 40 minutes with nothing touched (5 Nov, HeNe, DM on the Fizeau flat, 152 frames, one every 15 s; log 20261105 §11). Horizontal axis: number of frames averaged, and the corresponding time; vertical axis: Allan deviation, nm RMS of wavefront; both logarithmic. Coloured points and lines: Z4 defocus (blue), Z5 and Z6 astigmatism (red, green), Z7 and Z8 coma (violet, orange), Z11 spherical (grey); error bars = statistical uncertainty of each value, 1/√(2 × number of differences), ±25 % at 16 frames and ±41 % at 32 frames, where only 3 differences exist. Dotted lines of the same colours: what noise independent from frame to frame would give, falling as 1/√N from the single-frame value. What to see: every curve follows its dotted line up to 16 frames; at 32 frames Z4 stops falling (1.5 nm at 16 and at 32), the others are still at or below their line. Conclusion: averaging 16 frames brings the noise to 1.5-2.5 nm in Z4-Z6 and 0.6-1.0 nm in Z7-Z11; longer averages are not tested by this run.](fig/noise_allan.png)

![Figure 2. The same 40 minutes against time. (a) Z4, Z5, Z6 minus their mean, nm: dots = single frames, squares joined by lines = means of 16 consecutive frames; dashed blue line = straight-line fit of Z4, +11 ± 4 nm/h. (b) The same for Z7, Z8, Z11 (note the smaller scale). (c) Spot level of each frame (brightest spot / full scale); green band = the accepted range 0.62-0.90. Vertical dotted lines in (a) and (b): a new dark frame was taken. What to see: single frames scatter by ±20 nm in Z4-Z6, while the 16-frame means stay within ±5 nm; the spot level swings between 0.64 and 0.89 with the HeNe brightness, and the coefficients do not follow it. Conclusion: random scatter from frame to frame, a small slow rise of defocus.](fig/noise_timeseries.png)

| Zernike | sd of one frame | σ_A(4) | σ_A(16) | σ_A(32) | drift [nm/h] | correlation with spot level | correlation with the next frame |
|---|---|---|---|---|---|---|---|
| Z4 | 9.3 | 3.9 | 1.5 | 1.5 | +11.0 ± 3.8 | −0.02 | 0.00 |
| Z5 | 11.6 | 4.3 | 2.5 | 1.4 | +2.7 ± 4.9 | −0.07 | −0.11 |
| Z6 | 10.9 | 5.2 | 2.1 | 1.4 | −4.0 ± 4.6 | +0.08 | −0.10 |
| Z7 | 5.0 | 2.4 | 0.6 | 0.6 | −3.5 ± 2.1 | −0.25 | 0.00 |
| Z8 | 5.2 | 3.0 | 1.0 | 0.8 | −3.2 ± 2.2 | +0.09 | +0.07 |
| Z11 | 2.9 | 1.6 | 0.9 | 0.3 | −2.6 ± 1.2 | −0.04 | +0.01 |

(nm; σ_A(N) = Allan deviation for averages of N frames; drift ± its standard error from the scatter about the line;
correlations = Pearson coefficient over the 152 frames. Only the Z4 drift (2.9 standard errors) and, marginally, the
Z11 drift (2.2) differ from zero.)

What is known about the cause of the ~10 nm scatter, and what is not:
- it is not mainly the light level: Z4-Z6, Z8 and Z11 do not follow the spot level (|correlation| ≤ 0.09); Z7 does
  weakly (−0.25, about 3 standard errors for 152 frames), which explains at most 6 % of its variance; and the stable
  lamp gives the same scatter in a 10-frame check (sd 9 / 9 / 10 nm in Z4 / Z5 / Z6, log 20261105 §15, C-48);
- it is independent from one frame to the next at 15 s spacing (|correlation| ≤ 0.11);
- probably not photon noise: one 10-frame block at camera gain 10 and 3.2 ms (the same grey levels from 10 times fewer
  photo-electrons) scattered like gain 1 (sd 13 / 11 / 8 nm in Z4 / Z5 / Z6 against about 9 / 10 / 10 nm), where
  dominant photon noise would have grown about 3 times (log 20261105 §10, `validate_123330.json`; one block only);
- its share between the sensor (centroid and photon noise) and the beam (air in the open path, vibration of mounts)
  is not known. Its pattern, largest in the low orders (Z4-Z6 : Z7-Z8 : Z11 ≈ 10 : 5 : 3), is what air turbulence would
  give, but that is not a test. The tests that would separate them are action A-43 (§5).

A consequence: a 10-frame block is good to only 3-4 nm, so the online tests of 5 Nov with 10-frame blocks (Appendix
A.5) could not meet their 5 nm criterion; a 5 nm test needs ≥ 32 frames per state.

### 3.2 The same mirror command in other sessions

**The same DM command (Fizeau flat) read 14 times on 4 days between 5 and 11 Nov gave means that scatter by 11 nm in
Z4, 22 nm in Z5 and 3-6 nm in the other terms (standard deviation); Z5 alone spans −16 to +45 nm, and on 11 Nov it rose
by 19 nm within 2.3 hours with one source. Against the noise of the readings themselves (most average only 3-20
frames: 3-7 nm in Z5) that is 3-5 times in Z5 and about 2 times in Z4; Z6, Z7, Z8 and Z11 show little excess. The cause
is not separated.**

*Data.* Every stored SHS reading with the DM on the Fizeau flat (inputs listed in the header of `data/20261111/shs_noise/shs_noise_figs.py`), as SHSWorks Zernikes from one code path, same disk and frozen settings. The readings differ in source, injection, number of frames and in what the mirror did before. The 11 Nov readings failed only the spot-count gate (886-887 against the lamp gate 875 ± 2 set on 9 Nov, Q-002).

![Figure 3. The same DM command (Fizeau flat) in every stored SHS reading, 14 readings on 4 days, 5-11 Nov 2026. One panel per Zernike coefficient, nm RMS of wavefront; each point = mean of one reading, with its standard error (from the frames, or from the 3 mirror states of an interleaved run); horizontal axis = date, time and source of the reading, in time order; dashed vertical lines = a new day. Colours: red = HeNe, blue = SLS201 lamp, orange = laser diode; the open orange circle (9 Nov 14:06) is a run whose SHSWorks values jumped by 40-90 nm in two states and are not reliable (review R-20261111-05); lamp readings marked * had the lamp fibre straight to the port. The text in each panel is the noise of a 16-frame mean from Figure 1. What to see: Z5 goes from −16 nm (lamp, 5 Nov) to +45 nm (lamp, 11 Nov), with a rise of 19 nm within 11 Nov; Z4 moves by 10-30 nm between days; Z6, Z7, Z8, Z11 stay within about ±5 nm for one source, with steps of 5-15 nm between sources. Conclusion: across days Z5 (and less clearly Z4) differs by several times the noise of the readings; the other terms stay within about twice it.](fig/noise_sessions.png)

The numbers of Figure 3 are in Appendix A.9.

Reading:
1. **Across days** (the unreliable row left out, 14 readings, which weight the 4 days unequally: 5 Nov 12:33-13:31 is
   one stretch of work, 11 Nov gives 4 readings after 2 mirror commands): standard deviation of the means Z4 11,
   **Z5 22**, Z6 4, Z7 4, Z8 6, Z11 3 nm. With the lamp only (8 readings): Z5 26 nm, the others 2-7 nm. With the diode
   only (4 readings, 6 and 9 Nov): Z4 8, Z5 6, Z8 5 nm. The noise of a 16-frame mean is 1-2.5 nm (§3.1), that of a
   3-frame reading 3-7 nm.
2. **With the lamp, Z5 rises from day to day:** −16 (5 Nov), −10 (6 Nov), +15 (9 Nov), +26 to +45 nm (11 Nov). Between
   6 and 9 Nov the injection changed (pupil edge / centre 0.59 → 0.34, spots 887 → 875), the bench was power-cycled and
   the output arm lost light for an unknown reason (log 20261109 §2-3); on 11 Nov the lamp gave 1.6 times more light
   than on 9 Nov and 886-887 spots (Q-002).
3. **Within one afternoon** (11 Nov, lamp): each pair of readings was taken 15 and 25 minutes after a mirror command;
   Z5 rose within each pair (+9.5 ± 4.6 and +4.1 ± 4.2 nm) and between the pairs (+14.9 ± 4.2 nm at equal delay). Between
   the pairs the mirror ran the ±120 and ±480 nm tilt tests (log 20261111 §6), so the mirror's history and settling are
   not separated from a drift of the bench. The spot level (0.65) and the spot count (886-887) stayed constant, which
   argues against a change of the light within the afternoon.
4. **The same diode, 6 and 9 Nov** (bench power-cycled, 2.4 times less light at the output on 9 Nov, log 20261109 §2):
   Z4 +16, Z5 −11, Z8 −10 nm (SHSWorks). The review's own fit of the same interleaved runs gives 19.8 nm RMS over
   Z4-Z11 against 3.2 nm expected from the scatter inside each run (R-20261111-01).
5. Z6, Z7, Z8 and Z11 change between sources by steps of 5-15 nm (diode Z8 25-27 nm against lamp 9-18 nm), which may be
   the different pupil illumination of each source (Appendix A.6).

What these data cannot tell: whether the wavefront changed or only its reading. One candidate is the processing
itself: the threshold is fixed at 450 grey levels, while the pupil illumination and the spot count changed with each
injection and source, and the threshold alone moves Z5 by 34 nm at a fixed spot set (§3.3). Two tests are planned
(A-41, §5): (1) re-evaluate offline the stored raw frames of several readings (6 Nov 13:44 lamp, 11 Nov lamp) with the
threshold scaled to their spot level: if the differences shrink, the spread comes from the processing, not from the
wavefront; (2) the same source, the same mirror command after 15 min of settling, 32 frames, at the start and the end
of each day for a week, with the exposure, the spot count and the temperatures noted.

### 3.3 What else moves the result

**Of the settings, only the threshold (at a fixed spot set) and saturated spots move the result clearly beyond the
noise: Z5 +34 and +20 nm. Exposure, camera gain and a neutral-density filter move it by ≤ 10 nm, within about 2
standard errors of 10-frame blocks. A darker image at a fixed threshold loses spots and moves it by 16-45 nm. The
difference between sources cannot be separated from the change with time.**

*Data* (Figure 4): (a) on 5 Nov with the HeNe: offline evaluations of the same raw frames (threshold, brightness changed
in software, Appendix A.3-A.4) and the online A/B/A blocks (Appendix A.5); (b) pairs of rows of the table of §3.2.

![Figure 4. Change of each Zernike coefficient caused by one factor, nm RMS of wavefront; bars = mean change, error bars = its standard error; colours as in Figure 1 (Z4 blue, Z5 red, Z6 green, Z7 violet, Z8 orange, Z11 grey); grey band = ±2.5 nm, the noise of a 16-frame mean in Z4-Z6. (a) Settings and light level, 5 Nov, HeNe, DM on the Fizeau flat. From the left: the threshold changed from 450 to 300 and to 600 grey levels on the same 12 stored frames (with 300 the same 889 spots are used); the brightness of the same 6 stored frames multiplied by 0.7 or 1.3 in software with the threshold fixed, and by 0.7 with the threshold scaled to 315 (bars at zero); online blocks of 10 frames with the exposure at 24 or 40 ms instead of 32 ms, the camera gain at 10, and an ND filter (wheel position 3, with gain 10), each against the reference blocks around it; frames with a saturated spot (27) against all reference frames (118). The bars at brightness ×0.7 with a fixed threshold have large errors because 22 spots were lost in some frames. (b) Source and time, from the table of §3.2: lamp minus HeNe (5 Nov), lamp minus diode (6 and 9 Nov), the diode on 9 Nov minus 6 Nov, the lamp on 9 Nov minus 6 Nov, on 11 Nov minus 9 Nov, and 2.3 h later on 11 Nov; Z11 is missing where a reading did not store it. What to see: in (a) only the threshold change and saturation stand out (Z5 +34 and +20 nm); in (b) every bar is a mix of a source change and hours or days, and Z5 changes by 10-44 nm whether or not the source changed. Conclusion: settings are under control with the frozen configuration; the source effect is not measured.](fig/noise_sensitivity.png)

- **Threshold.** With the same 889 spots, threshold 300 instead of 450 moves Z5 by +33.6 ± 4.6 nm and Z6 by −11 ± 4 nm:
  the threshold changes the centroids of the spots it keeps (Appendix A.3). It is therefore frozen at 450.
- **Brightness.** The result depends on the ratio threshold / spot brightness: with the threshold scaled with the
  brightness the change is < 0.5 nm; with it fixed, ×1.3 changes ≤ 3 nm, ×0.7 loses rim spots and moves the
  coefficients by 16-45 nm (Appendix A.4). Hence the exposure tune and the spot-level gate of §4.
- **Saturation.** Frames with a saturated spot read Z5 +19.9 ± 4.3 nm above the reference frames (C-42). This is not a
  paired comparison: the saturated frames come from blocks with a longer exposure or a filter, taken at other times.
- **Exposure ×0.75 / ×1.25, camera gain 10, ND filter at wheel position 3**: changes ≤ 10 nm; 6 of the 24 values are
  at 2.0-2.7 standard errors (largest Z4 −6.3 ± 2.3 and Z6 −9.9 ± 4.5 nm at 24 ms) (C-43). Effects of 4-10 nm in Z4-Z6
  are therefore not excluded with 10-frame blocks.
- **Source.** The "~45 nm of Z5 between lamp and diode" stated on 6 Nov compares readings 3.8 h apart (Z5 −43.7 ± 1.8 nm).
  On 9 Nov, lamp minus diode 4.5 h apart is −8.5 ± 2.3 nm (the diode reading there is weak: 4 rounded values, 872
  spots against its gate of 864 ± 5); the lamp reading moved by +24 nm between 6 and 9 Nov (injection, power cycle and
  output arm all changed) and by +19 nm within 2.3 h on 11 Nov. So a source effect of 45 nm is not shown, and it is not
  excluded either: each source lights the pupil differently (Appendix A.6), and a different illumination read with a
  fixed threshold could move Z5 by tens of nm (correction in Appendix B; C-55). The test that separates source and
  time is lamp-diode-lamp in alternate blocks within 15 minutes (A-41).
- **Zernike order** 8 instead of 4: ≤ 2 nm (Appendix A.8).

### 3.4 Settling after a mirror command, and the daily reference reading (12 Nov)

**After the mirror receives a command, its SHS reading needs 20-25 minutes to settle: the defocus starts 37-82 nm high
and Z8, Z11 start 8-10 nm low. Once settled, the same command applied again one hour later reads the same within
3 nm in Z5-Z8 and Z11 and 5.5 nm in defocus. The first command after the mirror is switched on read Z6 about 10 nm
higher than the two later ones (one case).**

*Method* (log 20261112 §1; `scripts/morning_routine.py`, plots `scripts/morning_report.py`). The "morning routine" is
the first mirror command of every bench day: frozen SHS configuration checked, exposure tuned to a spot level of 0.78,
shutter dark, mirror set to the Fizeau flat, then SHS readings back to back (one every 4.4 s) until the linear drift
over the last 8 minutes is below 3 nm in Z4-Z11 (at least 20 minutes), exposure re-tuned, then 64 readings: the
reference of the day. Air temperature (IDS3010 sensor) and SHS camera temperature are stored with every reading.
Frames are accepted behind the gates of §4, except the spot count, which is accepted within ±2 of the most common
count of the run (886-887 here; the lamp gate of `golden.yaml` is out of date, A-42). On 12 Nov it ran three times
with the SLS201 lamp (12:35, 12:59, 13:52; 1060 readings, all accepted); before each command the mirror had been
at zero for about 5 min (since power-on), 1 min and 28 min.

![Figure 5. Settling of the SHS reading after the mirror command (Fizeau flat), three runs of 12 Nov 2026 with the SLS201 lamp (log 20261112 §1.1-1.2). One panel per Zernike coefficient, nm RMS of wavefront (SHSWorks); each line = running mean of 8 consecutive readings (35 s) against the minutes since the command; dark purple = run 1 (first command after power-on), teal = run 2 (mirror at zero for 1 min before), light green = run 3 (mirror at zero for 28 min before). What to see: Z4 starts 37-82 nm high (37 nm after 1 min at zero, 75-82 nm after 5-28 min) and reaches its final value after 20-25 min; Z8 and Z11 rise by 8-10 nm in the first 10 min; Z6 of run 1 stays about 10 nm above the other two runs from the first minute. Conclusion: no SHS reading should be taken within 20 min of a mirror command.](fig/morning_settling.png)

| | Z4 | Z5 | Z6 | Z7 | Z8 | Z11 |
|---|---|---|---|---|---|---|
| run 1 (12:35, 32 readings) | −5.0 ± 1.1 | +25.2 ± 1.2 | **+17.2 ± 1.2** | +25.1 ± 0.4 | +10.5 ± 0.6 | +11.5 ± 0.3 |
| run 2 (12:59, 64 readings) | −6.3 ± 0.8 | +30.8 ± 0.8 | +6.4 ± 0.7 | +27.6 ± 0.3 | +11.7 ± 0.4 | +10.9 ± 0.2 |
| run 3 (13:52, 64 readings) | −0.8 ± 0.7 | +28.0 ± 0.7 | +7.9 ± 0.8 | +26.7 ± 0.3 | +11.8 ± 0.4 | +12.5 ± 0.2 |
| run 3 − run 2 | +5.5 ± 1.1 | −2.8 ± 1.1 | +1.5 ± 1.1 | −0.9 ± 0.4 | +0.1 ± 0.6 | +1.6 ± 0.3 |

(nm RMS of wavefront; each row = mean of the reference readings ± its standard error; `data/20261112/morning/morning_history.out`.)
Run 1 ended its settling at a fixed 20 min, before the defocus had settled; from run 2 on the drift criterion was
used. Run 2 had a lower spot level (0.745) than runs 1 and 3 (0.784, 0.790) because the exposure was tuned with the
mirror at zero; run 3 re-tuned before its reference and still agrees with run 2 in Z6, so the spot level does not
explain the Z6 of run 1. The 5.5 nm of defocus between runs 2 and 3 is either the slow end of the settling (run 3
settled later) or a real change; not separated. The ± are standard errors of readings 4.4 s apart taken while the
reading may still drift slowly: they underestimate the true error. The Z6 of run 1 may also come from a warm-up of
the mirror or its electronics after power-on (run 1 was also the coldest, 23.0 °C against 23.2-23.4 °C); not tested. Air temperature rose by 0.4 °C over the three runs (23.0 → 23.4 °C);
the SHS camera stayed at 40 °C.

![Figure 6. The reference readings of 12 Nov (black-edged squares, right of the black line) next to every earlier SHS reading of the same mirror command, 5-11 Nov (circles, the data of Figure 3; colour = source: red HeNe, blue lamp, orange diode; open circle = SHSWorks values unreliable). Bars = standard error. What to see: today's readings fall inside the range of the earlier lamp readings in every term; Z6 of run 1 stands 10 nm above runs 2 and 3. Conclusion: one day does not yet tell the day-to-day spread; the routine is repeated as the first command of each bench day.](fig/morning_history.png)

What this means: the 10-20 nm spread between days of §3.2 cannot be explained by settled readings of the same command
within one hour (≤ 3 nm, 5.5 nm in defocus), but readings taken soon after a mirror command can be off by tens of nm in defocus, and
several of the readings of Figure 3 were taken 15 min or less after a command. The routine is now the first mirror
command of each bench day (`CLAUDE.md`); with the 5-hole mask fitted from 12 Nov afternoon the SHS pupil has changed,
so the series starts again with the next mask.

## 4. How to measure

The frozen configuration `lab/shs_golden/golden.yaml` sets every SHSWorks parameter: camera gain 1 (through GenICam),
4 images averaged, offset 10, threshold 450, spot window 15 px, automatic modes off, mask 2.6 mm with a 0.6 mm central
disc out, Zernikes ISO order 8 normalised on the 2.6 mm mask, piston and tilts removed, dark subtracted, wavelength
632.8 nm. A SHSWorks settings file is generated from it, loaded, every value read back, and the file checksum stored
with every result (Appendix A.1-A.4 says why each value). Each source has its own starting exposure and spot gate:

| source | exposure | spot gate | notes |
|---|---|---|---|
| HeNe | 32 ms, wheel 1 | 889 ± 0 | |
| SLS201 lamp | 380 ms, wheel 1 | 875 ± 2 | values of 9 Nov; on 10-11 Nov 240-266 ms and 884-887 spots (Q-002): the gate needs updating |
| laser diode | 110 ms, wheel 2 | 864 ± 5 | power drifts by up to ×1.6 in 30 min (C-55) |

Procedure at the start of a session:
1. SHSWorks running, TCP/IP on, state Ready, Messages off; shutter open, wheel at the source's position; DM on the
   wanted command **for at least 20 minutes** (the mirror settles, §3.4; log 20261111 §5, log 20261112 §1). At the start
   of a bench day: `python scripts/morning_routine.py --source <source>` (about 30 min, §3.4).
2. `python -m relay_align.lab.shs_golden apply --source <HeNe|SLS201|diode>`: must answer "OK: SHSWorks matches
   golden.yaml"; a dark is needed before the first evaluation.
3. `... tune --source <...>`: scales the exposure to a spot level of 0.78 (never change the threshold instead); note
   the exposure and the spot count in the day log.
4. `... measure 32 <tag> --source <...>`: a dark with the shutter, then 32 accepted frames; raw frames and
   `result.json` go to `data/YYYYMMDD/<stamp>_shs_<tag>/`. 16 frames give 1.5-2.5 nm in Z4-Z6 (§3.1).
5. Compare with another state only inside the same session, interleaved (A B A B A).

SHSWorks Zernikes are reliable only behind the gates: a script that reads the SHS without them can take a frame in
which SHSWorks fitted a different spot set (R-20261111-05, A-42).

## 5. Limits and open actions

- **Between sessions** the floor is 10-20 nm in Z4-Z5 (up to 60 nm range in Z5) until a clean measurement says
  otherwise (§3.2). **A-41** (bench): first re-evaluate stored raw frames of several readings offline with the
  threshold scaled to their spot level (SHSWorks, no light needed); then the same lamp reference every day for a week
  at the start and the end of the day (started 12 Nov: `scripts/morning_routine.py`, §3.4; the 5-hole mask fitted the
  same afternoon restarts the series); once lamp-diode-lamp within 15 minutes; once a 2-4 h run with a frame every
  30 s (σ_A beyond 8 minutes, real drift).
- **Cause of the ~10 nm per-frame scatter** unknown (§3.1). **A-43** (bench, continues A-22): at a fixed spot level,
  alternate blocks of 32 frames (i) camera gain 1 against gain 10 at a tenth of the exposure (photon noise would grow
  about 3 times), (ii) wheel 1 against wheel 2 with a 16 times longer exposure (same photons, longer time window),
  (iii) 1, 4 and 16 images averaged, (iv) a cover over the open path between the relay and the SHS (air).
- **What is stored with each SHS reading**: the spot count, the spot level and the reconstruction error per frame, and
  the gates applied in every script that reads the SHS, not only in `measure` (**A-42**, code).
- **Absolute accuracy not tested**: the threshold and the spot window move the absolute coefficients by 10-30 nm
  (Appendix A.3) and no reference wavefront has been measured (A-25).
- **Two ways to compute "nm"**: SHSWorks Zernikes (this report) and the own fit used by `shs_aba.py` and the
  flattening tools, on a lenslet set that changes from run to run (725 / 742 / 766 points); they differ in sign (Z5) and
  size. Stability statements here use SHSWorks values only (review P5).
- The noise numbers come from one 40-minute run with the HeNe on 5 Nov; with the lamp only a 10-frame check exists.

## 6. Sources

- Logs: `logs/20261105_session.md` §1-§15; `logs/20261106_session.md` §1-§4, §8-§9, §11, §14-§15, §21;
  `logs/20261109_session.md` §2-§4; `logs/20261111_session.md` §1-§2, §5; `logs/20261112_session.md` §1.
- Morning routine (12 Nov): `scripts/morning_routine.py`, `scripts/morning_report.py`; runs
  `data/20261112/20261112_123504_morning/`, `20261112_125941_morning/`, `20261112_135250_morning/` (`routine.json`,
  `morning.out`, `morning.png`); summary `data/20261112/morning/morning_history.out`, `morning_history.png`,
  `morning_settling.png` (Figures 5-6).
- Analysis of 11 Nov (stored data only): `data/20261111/shs_noise/shs_noise_figs.py` -> `shs_noise_figs.out`,
  `shs_noise_figs.json`, `fig_allan.png`, `fig_timeseries.png`, `fig_sessions.png`, `fig_sensitivity.png` (Figures
  1-4); its inputs are listed in its header.
- Review: `review/review_20261111_shs_repeatability.md`, checks `review/checks/check_20261111_shs_repeatability.py`
  (+ `_stdout.txt`, `_results.json`, `check_20261111_shs_allan.png`, `check_20261111_shs_sessions.png`).
- Scripts and outputs of 5-6 Nov: `data/20261105/shs_robust/` (`probe_state.py`, `raw_frames.py`, `gain_scan.py`,
  `gain_check.py`, `offline_eval.py` + `cases_*.json`, `paired.py`, `look_frame.py`, `make_scaled.py`,
  `scaled_analysis.py`, `flux_corr.py`, `validate_golden.py`, `sat_check.out`, `stability.py`, `report_figs.py`);
  `data/20261105/shs_bb/bb_check.py`; `data/20261105/20261105_123222_shs_first/`;
  `data/20261106/zorder/offline_eval.py` + `cases_order.json` -> `offline_order_120137.json/.out`;
  `data/20261106/ave1/ave1_peaks.py` -> `ave1_peaks_130647.json/.out`; `data/20261106/laser/laser_status.py` ->
  `laser_status_165120.*`, `laser_status_170955.*`; `data/20261106/pupil/pupil_quality.py` ->
  `pupil_quality_flat_130109.*`, `pupil_quality_laser_165418.*`; `data/20261106/20261106_134400_shs_noFL_ref/`;
  `data/20261106/shs_flat/shs_aba.py` -> `shs_aba_174319.*`.
- 9 and 11 Nov: `data/20261109/crosscheck/shs_dark_tune_140306.out`, `data/20261109/shs_flat/shs_aba_140616.*`,
  `shs_aba_183527.*`; `data/20261111/20261111_180559_shs_conerim_d/`, `20261111_181525_shs_conerim_e/`,
  `20261111_201427_shs_conerim_f/`, `20261111_202354_shs_conerim_g/` (`result.json`); DM holds
  `data/20261111/20261111_175059_dm_hold/`, `20261111_195927_dm_hold/`.
- Code: `relay_align/lab/shs_robust.py`, `relay_align/lab/shs_golden.py`, `lab/shs_golden/golden.yaml`, tests
  `tests/test_shs_golden.py`. Manual: `references/SHSWorks 12.003.3 Software Manual v01.pdf` (§2.5.1-2.5.4, §3.4-3.5).

## Appendix A. How the frozen configuration was found (5-6 Nov 2026)

*Condensed from the former §4.1-4.6 and §4.10-4.12 (status 6-7 Nov); numbers unchanged. The DM-response tests of the
former §3.8 and §4.7-4.9 are now in report `dm_calibration` 7.7.*

### A.1 The settings used until 5 Nov worked only on saturated frames

The settings found on 5 Nov ("20261104_las": offset, threshold and spot window on Auto, spots fainter than 10 % of the
brightest dropped, Zernike disk on Auto, no dark, camera gain 100, 1 ms) were tested on the same wavefront at four
light levels (log 20261105 §3, §7; 5-12 frames per row):

| frames | valid / taken | spots used | Zernike disk diameter | sd of Z4 |
|---|---|---|---|---|
| saturated, gain 100, 1 ms | 5 / 5 | 1116-1156 | 2.775-2.85 mm | 16 nm |
| gain 100, 0.34 ms, brightest spots ~0.7 of full scale | 9 / 12 | 554-705 | 2.33-2.55 mm | 8300 nm |
| gain 10, 3.5 ms | 7 / 12 | 623-729 | 2.33-2.70 mm | 10750 nm |
| gain 1, 32 ms | 5 / 12 | 568-673 | 2.25-2.55 mm | 5940 nm |

The automatic threshold stays at ~1400-1500 grey levels, above the peak of many unsaturated spots (800-3000): they
are lost, the reference lenslet that SHSWorks needs to number the spots is not found (error 47) and the result is
meaningless. The stable readings of earlier days relied on saturation, which itself biases the result; their absolute
values cannot be compared with the frozen configuration (C-38).

### A.2 Camera gain: only the camera's own setting works

| gain written through | gain read back | dark mean | dark temporal sd | hot pixels | lit frame, 99.97th percentile at 0.3 ms |
|---|---|---|---|---|---|
| — (as found) | 100 | 28.9 | 18.6 | 6134 | 2184 |
| SHSWorks gain field = 1 | 100 | 27.8 | 18.3 | 6030 | 2508 |
| camera (GenICam) gain = 10 | 10 | 3.1 | 1.9 | 69 | 202 |
| camera (GenICam) gain = 1 | 1 | 1.0 | 0.07 | 0 | 23 |

(Grey levels; `gain_check.py`, log 20261105 §6.) The SHSWorks gain field is read back but never applied; gain 1 needs
32 ms with the HeNe for spots at 0.6-0.7 of full scale (C-39).

### A.3 The threshold changes the result, even with the same spots

![Figure A1. The same 12 raw frames (camera gain 1, 32 ms) evaluated again with only the threshold changed (horizontal axis, logarithmic, grey levels; offset 10, spot window 13 px, mask 2.6 mm; log 20261105 §8). Top: mean of each Zernike coefficient over the 12 frames (colours), error bars = standard error. Bottom: spots used. Below ~200 noise and stray light are taken as spots and the coefficients jump by 50-150 nm; above 600 spots are lost and at 800 the result breaks down; in the green band, 400-600, the spot count is constant and the coefficients change by at most 13 nm. The frozen configuration uses 450.](fig/fig_threshold.png)

![Figure A2. One raw SHS frame (gain 1, 32 ms, dark subtracted; colour = grey level, logarithmic; axes in camera pixels, one lenslet = 21.7 px). Top left: the pupil centre, with weak smeared spots in the shadow of the hole of the 45° holed mirror. Top right: the beam edge. Bottom left: the reference lenslet, blacked out on purpose. Bottom right: histogram of the brightest pixel of each lenslet cell: good spots at 800-3000 grey levels, a tail of weak spots below ~400; dashed lines at thresholds 200, 400, 800.](fig/look_frame.png)

The offset (3-40 grey levels) changes the coefficients by ≤ 4 nm and the azimuth correction by < 1 nm (C-40). **Refuted
on 5 Nov**: "the threshold matters because hole-edge spots enter or leave the fit": with inner masks of 0.45, 0.60 and
0.75 mm (911 / 889 / 861 spots) the coefficients stay within 1.7 nm, while threshold 300 against 450 with the same
spots still moves Z5 by +33 nm. SHSWorks evidently computes each centroid from the pixels above the threshold, so for
asymmetric spots the centroid moves with it (inference from the data; the manual is silent) (C-41). The hole shadow is
0.105 mm (1.4 lenslets) from the pupil centre (C-44).

### A.4 The result depends only on the ratio threshold / spot brightness

![Figure A3. A change of brightness simulated on the same 6 raw frames: raw − dark multiplied by k, so the noise pattern does not change (log 20261105 §9). Vertical axis: change of each Zernike coefficient from its value at k = 1, mean of the 6 frames. Left: threshold fixed at 450: at k = 0.7 the coefficients move by 16-45 nm, at k = 0.5 145 spots are lost and they move by hundreds of nm (off scale). Right: threshold scaled with the brightness, 450 × k: every coefficient stays within 0.7 nm at every k. The evaluation depends only on threshold / brightness.](fig/fig_scaled.png)

Hence the exposure tune and the spot-level gate (C-41). On real HeNe frames, whose brightness changed by 8-10 % between
frames, the fitted slopes of the coefficients against brightness are within ~2 standard errors of zero (log 20261105
§9).

### A.5 Online check: exposure, gain and filter within the noise, saturation not

![Figure A4. Online A/B/A test of the frozen configuration, two runs on 5 Nov (log 20261105 §10). Blocks of 10 frames alternate between the reference (32 ms, gain 1, wheel empty, threshold 450) and one changed setting (labels under the axis). Each point = mean of a changed block minus the mean of the two reference blocks around it, per Zernike coefficient (colours); error bars = standard error; green band = ±5 nm, the criterion fixed before the run. All points are within about ±10 nm, except the blocks with saturated spots (52 ms and 36 ms with ND position 2), where Z5 (red) moves by +40 and +16 nm. Where a threshold is given in the label it was scaled with the exposure.](fig/fig_abA.png)

The reference blocks themselves moved by up to 7.6 / 11.5 / 16.2 nm in Z4 / Z5 / Z6 over ~12 minutes: the scatter of
10-frame means (§3.1). Frame by frame, Z5 was +17.0 ± 4.1 nm in saturated frames (27), −3.9 ± 2.4 nm in unsaturated
frames of the same blocks (33) and −2.8 ± 1.0 nm in the reference blocks (120) (C-42). The gates rejected 2 of 230
frames. The usable spot level is ×0.75-1.15 of the tuned one with the fixed threshold (below it rim spots are lost)
(C-43).

### A.6 Three sources on the SHS (6 Nov)

The three sources light the SHS pupil differently (`data/20261106/pupil/pupil_quality.py`, log 20261106 §8, §14;
C-51): irradiance at the edge / centre 0.59 (lamp, direct injection), 0.37 (diode), 0.30 (HeNe, 30 Oct); since the
injection through the wheel the lamp pupil looks like the diode's (0.34, log 20261109 §3). The diode is the noisiest
source: flux 9 % (90 µs) and 5.4 % (1 ms) rms from frame to frame on the output camera, 1.8-2.9 % on the SHS (averages
of 4 images), drifts of ×1.6 in 27 minutes; its rim spots sit near the threshold, so only 861-872 spots pass and it has
its own spot gate (C-55).

![Figure A5. SHS pupil with the laser diode, 6 raw frames of 13 ms, dark subtracted (6 Nov 16:54, log 20261106 §14). (a) Irradiance smoothed over one lenslet, normalised to the median inside the pupil (colour bar), axes in camera pixels; orange line = 50 % edge; dark square = shadow of the hole of the 45° holed mirror. (b) Azimuthal median of the irradiance against radius in units of the 50 % edge radius: peak at 0.2 of the radius, falling almost linearly to ~0.35 at the edge; the map is mottled on the lenslet scale. Conclusion: strongly apodised illumination, rim spots weak and flickering across the fixed threshold.](fig/shs_pupil_diode_20261106.png)

### A.7 A single image exceeds the 4-image average by at most 2.8 % (lamp)

At averaged spot levels of 0.80 / 0.88 / 0.95, the brightest of 20 single images was 1.028 / 1.016 / 1.021 times the
averaged level and none reached full scale (`data/20261106/ave1/ave1_peaks.py`, log 20261106 §9; C-52): the 0.90 gate
cannot hide a saturated image with the lamp. Not tested with the HeNe or the diode, whose flux varies more.

### A.8 Zernike order 8 instead of 4

Asking SHSWorks for 25 terms (ISO order 8) instead of 9 changes Z4 by +1.2 nm on average (at most 1.8), Z11 by −1.7 nm
(at most 2.1) and Z5-Z8 by < 0.5 nm on the same 16 stored frames (`data/20261106/zorder/offline_eval.py`, log
20261106 §2); trefoil Z9 / Z10 is readable from 6 Nov.

### A.9 Every stored reading of the Fizeau flat, 5-11 Nov (data of Figure 3)

| reading (DM on the Fizeau flat) | source | N | Z4 | Z5 | Z6 | Z7 | Z8 | Z11 |
|---|---|---|---|---|---|---|---|---|
| 5 Nov 12:33-12:50, reference blocks of the online test | HeNe | 118 | +27.4 ± 0.8 | −2.8 ± 1.0 | +10.5 ± 1.0 | +15.0 ± 0.5 | +12.4 ± 0.5 | +14.9 ± 0.3 |
| 5 Nov 12:51-13:31, 40-min run | HeNe | 152 | +31.3 ± 0.8 | −2.4 ± 0.9 | +10.8 ± 0.9 | +13.5 ± 0.4 | +12.3 ± 0.4 | +15.2 ± 0.2 |
| 5 Nov 15:48 | lamp* | 10 | +12.9 ± 2.8 | −16.4 ± 2.7 | +8.7 ± 3.0 | +22.1 ± 1.1 | +9.4 ± 1.6 | +19.1 ± 0.8 |
| 5 Nov 16:31 | lamp* | 6 | −6.0 ± 2.9 | −15.2 ± 4.0 | +3.8 ± 1.7 | +27.4 ± 1.2 | +14.1 ± 1.8 | +16.9 ± 0.9 |
| 6 Nov 13:44 | lamp* | 16 | +10.4 ± 1.8 | −9.6 ± 1.2 | +3.3 ± 2.0 | +25.0 ± 1.0 | +15.8 ± 1.0 | +12.5 ± 0.6 |
| 6 Nov 16:51 (no filter) | diode | 20 | +0.1 ± 1.5 | +35.9 ± 1.4 | +13.1 ± 1.4 | +26.7 ± 0.5 | +27.2 ± 0.6 | – |
| 6 Nov 17:30 (wheel 2) | diode | 20 | −0.1 ± 1.7 | +34.1 ± 1.4 | +10.1 ± 1.4 | +26.1 ± 0.5 | +26.2 ± 0.7 | – |
| 6 Nov 17:43 (3 mirror states × 6 frames) | diode | 3 | +7.1 ± 2.0 | +30.7 ± 0.6 | +13.8 ± 1.3 | +25.2 ± 0.2 | +25.0 ± 0.4 | +10.5 ± 0.2 |
| 9 Nov 14:04 (4 frames, rounded to 1 nm) | diode | 4 | +16.2 ± 3.2 | +23.2 ± 1.9 | +16.8 ± 1.2 | +27.2 ± 0.2 | +16.2 ± 1.2 | – |
| 9 Nov 14:06 (unreliable, R-20261111-05) | diode | 3 | −0.7 ± 7.0 | +15.7 ± 7.1 | +2.1 ± 12.1 | +31.1 ± 4.3 | +35.0 ± 15.1 | −8.4 ± 14.4 |
| 9 Nov 18:35 (3 mirror states × 6 frames) | lamp | 3 | +12.3 ± 5.6 | +14.8 ± 1.3 | +7.0 ± 1.3 | +23.0 ± 0.1 | +15.3 ± 0.7 | +10.3 ± 0.3 |
| 11 Nov 18:06 (mirror commanded 16 min before) | lamp | 3 | +0.7 ± 5.1 | +26.0 ± 2.9 | +12.6 ± 2.2 | +20.8 ± 1.1 | +13.2 ± 1.0 | +12.1 ± 0.4 |
| 11 Nov 18:15 (25 min after) | lamp | 3 | −0.9 ± 3.5 | +35.5 ± 3.6 | +4.7 ± 2.1 | +21.7 ± 1.9 | +17.8 ± 0.7 | +13.1 ± 0.9 |
| 11 Nov 20:14 (re-commanded 15 min before) | lamp | 3 | −0.2 ± 2.2 | +40.9 ± 3.1 | +9.2 ± 3.3 | +23.6 ± 0.6 | +13.1 ± 0.9 | +13.4 ± 0.2 |
| 11 Nov 20:24 (25 min after) | lamp | 3 | −1.1 ± 4.3 | +45.0 ± 2.8 | +11.7 ± 1.5 | +21.9 ± 1.6 | +11.3 ± 0.9 | +13.2 ± 0.8 |

(nm, mean ± standard error; N = frames, or mirror states for the interleaved runs, whose standard errors rest on 2
degrees of freedom and are themselves uncertain by a factor ~2; "–" = not stored. Sources of each
row: log 20261105 §10-11, §15; log 20261106 §11, §14-15; log 20261109 §2, §4; log 20261111 §5. Script output
`data/20261111/shs_noise/shs_noise_figs.out`.)

## Appendix B. History and corrections

- **12 Nov 2026**: §3.4 and Figures 5-6 added (morning routine, log 20261112 §1); settling time in §4 raised from 15
  to 20 minutes. Quick independent check (writing session): "plausible, to be verified"; its wording corrections
  ("within 3 nm in Z5-Z8, Z11", the start value not clearly growing with the time at zero, warm-up as an alternative
  for Z6, standard errors too small for drifting readings) are applied.

- **11 Nov 2026 (writing session), rewrite** after `review/review_20261111_shs_repeatability.md`: title "SHS
  measurements that repeat from one session to the next" changed to "SHS noise and stability", because the earlier
  report never compared two sessions (R-20261111-01); §3.2 (the same DM command across 14 sessions) and Figures 1-4 are
  new (own analysis of stored data, `data/20261111/shs_noise/`); the DM-response sections moved to `dm_calibration` 7.7
  (R-20261111-06); the setting-up history condensed into Appendix A (R-20261111-07).
- **Correction (11 Nov 2026).** The 6 Nov text said: "the astigmatism it [the diode] shows differs from the lamp's by
  ~45 nm ... with the same DM command and the same frozen settings ... An SHS absolute value therefore holds only for
  the source it was taken with." The two readings were 3.8 h apart, the lamp reading moved by 24 nm between 6 and 9 Nov
  and by 19 nm within 2.3 h on 11 Nov, and on 9 Nov lamp and diode differed by 8.5 nm. The 45 nm mixes source and time;
  a source effect is neither shown nor excluded (R-20261111-02, C-55 history). The per-source spot gates remain
  justified by the spot counts. A quick independent check of the 11 Nov rewrite (writing session, before publication)
  asked for the wording of §3.2-3.3: "readings on 4 days" instead of "sessions", the noise of each reading as the
  yardstick, the fixed threshold as a candidate cause, the saturation comparison unpaired; applied.
- **Correction (11 Nov 2026).** The 5 Nov text said the scatter is random "down to averages of 16-32 frames (4-8 min)"
  and the register "drift ≤ 11 nm/h". The Allan deviation at 32 frames rests on 3 differences (±41 %) and Z4 stops
  falling there; white noise is shown up to 16 frames (4 min) only, and the Z4 drift is +11 ± 4 nm/h, 2.9 standard
  errors (R-20261111-03, C-45 history).
- **7 Nov 2026**: DM commands are in nm of mirror surface, not wavefront; the 5 Nov remark on a pupil-size mismatch
  considered only one direction (C-47, C-58, C-59). Both concern the DM-response sections, now `dm_calibration` 7.7.
- **6 Nov 2026 (evening)**: results of 6 Nov added: Zernike order 8, per-source configuration, three sources compared,
  single images against the 4-image average.
- **5 Nov 2026, 19:30**: rewritten for readability (glossary, methods before results).
- **Correction (5 Nov 2026, 18:00)**: the astigmatism response ratio 1.22 of the first DM test was biased low by
  near-saturated spots; 1.31-1.35 from the differential test (now `dm_calibration` 7.7.2).
- The full previous version (status 7 Nov) is in git at commit `041cba3`, `reports/shs_repeatability/shs_repeatability.md`.
