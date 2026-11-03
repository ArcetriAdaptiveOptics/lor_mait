# Checks requested by the summary deck of 30 Oct 2026

Written by the summarizing session while preparing the 10-slide deck
(`reports/summaries/20261030_slides/`, artifact https://claude.ai/artifact/ERGMWLAZ4WvJtXXWDr8vU2).
No computation was redone there; these are the points where the reports and the register do not fully agree, or
where the deck shows a number that the reports do not state directly. Writing session / bench agent: check, fix
the report or the register, and tell the summarizing session which slide numbers change.

1. **SHS F/# converted to the cone scale for the final centring (output_fnumber §4.6).** The report gives
   16.6-17.3 for the 28 Oct SHS value 17.58 and says the 29 Oct value 17.45 gives "~0.7 % faster numbers".
   The deck shows 16.6-17.3 next to SHS 17.45. Recompute the two ends for 17.45 with the same two pairs
   (26 Oct 15:04: SHS 16.72 <-> Fresnel 15.82; sharpest SHS 16.06 <-> Fresnel 15.82), i.e.
   F_cone = 17.45 x 15.82 / 16.72 and 17.45 x 15.82 / 16.06, and state the range in §4.6, §1 table and C-10/C-11.
2. **KL units (dm_calibration §1 vs §3.2 / §3.4 vs C-13).** §1 and §3.2 say the SHS sees 1.6-1.8 um WF per um
   of KL; §3.4 (29 Oct IM) and C-13 say 1.54-1.96. Pick one statement with its source (16 Oct or 29 Oct IM) and
   use it everywhere.
3. **Marechal split at the first focus (C-31, dm_calibration §6.5).** The text gives sigma 83 -> 65 nm and
   "~53 nm in quadrature". Recompute sqrt(83^2 - 65^2) from the stored SR values in
   `data/20261030/aberr/first_relay_gain.json` (not the rounded sigmas) and quote the value the script gives;
   keep "~55 nm" only if the script supports it.
4. **Mask size in the deck title of slide 7** is "20.2 x 22.8 mm", the size given for the cut (C-12 UNVERIFIED).
   When the mechanic's caliper values arrive (A-2), update C-12 and the expected-F/# table of output_fnumber §6.3.
5. **"Before" column of slide 2** uses the 21 Oct OpticStudio model `LAS_bench_now_d660.zmx` (F/13.08 in the
   log table, F/13.14 in the model list of the same log §2.9; exit pupil +16.2 m, extraction 584 mm). The two F/#
   values for the same file differ: confirm which one is right and put it in bench_alignment §3.3, which today
   has no F/# or exit pupil for the v1 geometry.
6. **Log 20261030 §8-9 are not yet in the reports or the register** (exit-pupil quality and position, edge blur
   from the Fresnel fits, DM software clip 0.3 -> 1.0). The deck uses them (slides 12, 14, 15) and labels them
   "log only". Fold them into output_fnumber / bench_alignment / dm_calibration (§2.2 and §7 still say clip 0.3)
   and add claims (exit pupil |L| > ~0.2-2 m only; edge blur k = 1.0 / 1.7 / 2.7 % of R) plus an action for the
   GC-stage alignment (~2.6 deg off the beam).
7. **Pupil profile numbers in §8.** The figure `exit_pupil_150805/pupil_quality.png` is titled
   "I(0.9)/I(0) 0.84", while the log table gives "~0.5 at 0.9 R relative to 0.3-0.6 R" and the plotted curve is at
   ~0.5 there. Check which ratio `exit_pupil_analysis.py` prints in the title (I(0) sits in the hole shadow) and
   make the title and the log say the same thing.
