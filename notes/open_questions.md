# Open questions for the user

Written by the agent when a doubt cannot be resolved from code, documentation or a test. The agent continues with
the provisional assumption; the user answers under the question and closes it by adding `[closed]` to the title.
Listed at session start by `.claude/hooks/session_start.py`.

<!-- Format:
## Q-001 <question in one line>
- Opened: YYYY-MM-DD · Context: <file / analysis / log §>
- Why it matters: <what changes in the result>
- Provisional assumption: <what was assumed to go on>
- If the assumption is wrong: <what has to be redone>
- Answer: <user>
-->

## Q-001 [closed] Are the DM calibration IMCube and bench/ZernikeCmd.fits per m of DM surface or per m of wavefront?
- Answer (user, 7 Nov 2026): the commands to the BAX699 are in mirror (surface) units; the SHS shows what it sees:
  1:1 with the commands would mean the SHS reads surface, otherwise wavefront. Measured c ≈ 1.96-2.03 after the
  sub-pupil factor -> the SHS reads wavefront = 2 x surface, as expected in reflection (log 20261107 §3).
- Opened: 2026-11-07 · Context: A-28 re-analysis, log 20261107 §2, `data/20261107/a28_subpupil/`
- Why it matters: after the sub-pupil factor k^n the DM-to-SHS ratios leave c ≈ 1.96-2.03; c = 2 fits "surface"
  (wavefront = 2 x surface). Every "nm commanded" in the reports (flats, differential tests, Zernike amplitudes) would
  then be nm of surface on the full Fizeau pupil. Our documents disagree: `reports/dm_calibration/dm_calibration.md`
  line ~83 and `CLAUDE.md` say "per m of wavefront", the same report line ~114 says the IMCube is in m of surface
  (KL gain 1.6-1.8 per um, log 20261029 §5). No unit keyword in the FITS headers or `iffConfig.yaml`.
- Provisional assumption: surface (two SHS-response inferences point that way); c also contains the SHS slope gain.
- If the assumption is wrong: c ≈ 2 needs another cause (SHS slope scale, DM gain change since 15 Oct).
- Also needed: the Fizeau pixel scale (mm / px) or the verified DM actuator pitch (catalogue 2.5 mm assumed) for the
  geometric k.

## Q-002 Was the SLS201 lamp injection changed between 9 and 11 Nov?
- Opened: 2026-11-11 · Context: log 20261111 §1. Same wheel position (1, empty), SHS exposure for the same signal 240 ms on 11 Nov against 380 ms on 9 Nov (884 against 875 spots).
- Why it matters: lamp references of 9 Nov (flux, pupil illumination) may not be comparable with today's.
- Provisional assumption: the fibre / lamp coupling was touched (or the lamp warmed up differently); today's data use today's exposure and today's pupil radius only.
- If the assumption is wrong: look for another cause of a x1.6 flux change (wheel position read-back, lamp setting) before comparing lamp data across days.
- Answer (user, 2026-11-11 17:30): the lamp was not touched between 10 and 11 Nov. So the provisional assumption does not hold for that interval; the x1.6 flux change against 9 Nov is unexplained (not yet checked: 9 to 10 Nov, lamp warm-up, wheel read-back). Kept open; lamp data of different days are compared only through quantities that do not depend on the flux.

## Q-003 Is wheel position 1 still empty (OD 0)?
- Opened: 2026-11-18 · Context: log 20261118 §12: on the GC1350 with HeNe every ND position reads 0.29 OD less than
  `lab_config.yaml` relative to position 1, while the ND positions agree with each other within 0.06.
- Why it matters: exposures moved between wheel positions are off by x2 (e.g. the "Alvium x2400 vs SHS x24" of 17 Nov).
- Provisional assumption: the relative ODs of positions 2-6 are right; position 1 transmits about half of what the
  table implies (something in it, or the 4 Nov reference was taken differently).
- If the assumption is wrong: the camera reading at short exposure is biased; re-check with the SHS at positions 1-2.
