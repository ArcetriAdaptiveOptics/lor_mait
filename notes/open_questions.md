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

## Q-002 Was the SLS201 lamp injection changed between 9 and 11 Nov? [closed]
- Opened: 2026-11-11 · Context: log 20261111 §1. Same wheel position (1, empty), SHS exposure for the same signal 240 ms on 11 Nov against 380 ms on 9 Nov (884 against 875 spots).
- Why it matters: lamp references of 9 Nov (flux, pupil illumination) may not be comparable with today's.
- Provisional assumption: the fibre / lamp coupling was touched (or the lamp warmed up differently); today's data use today's exposure and today's pupil radius only.
- If the assumption is wrong: look for another cause of a x1.6 flux change (wheel position read-back, lamp setting) before comparing lamp data across days.
- Answer (user, 2026-11-11 17:30): the lamp was not touched between 10 and 11 Nov. So the provisional assumption does not hold for that interval; the x1.6 flux change against 9 Nov is unexplained (not yet checked: 9 to 10 Nov, lamp warm-up, wheel read-back). Kept open; lamp data of different days are compared only through quantities that do not depend on the flux.
- **Answer (user, 26 Nov 2026):** the source was moved several times in that period (and again on 25 Nov), so the
  injection may well have changed. Closed as: the lamp coupling is not stable from day to day and cannot be
  reconstructed afterwards. Standing rule kept: flux and pupil illumination are never compared across days or across
  source moves; each day uses its own exposure, its own dark and its own reference frames (morning routine).

## Q-003 Is wheel position 1 still empty (OD 0)? [closed]
- Opened: 2026-11-18 · Context: log 20261118 §12: on the GC1350 with HeNe every ND position reads 0.29 OD less than
  `lab_config.yaml` relative to position 1, while the ND positions agree with each other within 0.06.
- Why it matters: exposures moved between wheel positions are off by x2 (e.g. the "Alvium x2400 vs SHS x24" of 17 Nov).
- Provisional assumption: the relative ODs of positions 2-6 are right; position 1 transmits about half of what the
  table implies (something in it, or the 4 Nov reference was taken differently).
- If the assumption is wrong: the camera reading at short exposure is biased; re-check with the SHS at positions 1-2.
- **Answer (user, 26 Nov 2026):** yes, position 1 is still empty. So nothing in the wheel explains the 0.29 OD
  offset of 18 Nov. It stays open as a measurement question: the table ODs of positions 2-6 (4 Nov, Alvium) may be
  0.29 too low on the GC path, or the camera reading at the short exposure of position 1 (saturation, auto-exposure)
  is biased. Next check: the same spot at positions 1 and 2 on the SHS, at matched peak levels.
  *Correction (26 Nov 14:05): "0.29 too low" above should read "0.29 too high" (the GC read the ND positions 0.29 OD
  below the table).* Check done 26 Nov 12:33 (log 20261126 §5.2): SHS, HeNe, OD(2) - OD(1) = 1.0 ± 0.05 against the
  table 1.21: the table also reads too high on the SHS, so the camera-artefact explanation is unlikely.
  *Correction (26 Nov 15:45): withdrawn. With the bias of the local-floor method (room light on the SHS) the
  SHS test gives OD(2) - OD(1) between about 1.0 and 1.3: inconclusive (log 20261126 §5.2, correction). Suspects: the
  position-1 readings at very short exposure (Alvium 183 µs on 4 Nov; GC 1.6-1.9 ms on 18 Nov). Next: room dark,
  SHS linearity between the two exposures.*

## Q-004 Does SHSWorks count the mask y (drcSFFrame.top) from the top or from the bottom of the camera frame?
- Opened: 2026-11-26 · Context: log 20261126 §6. The user centred the evaluation ellipse by eye: centre SHSWorks y 1523 px.
  The raw-frame pupil centre is row 1515.6 counted from the top (numpy). "From the top" fits within 7 px; "from the bottom"
  leaves 39 px. The 18 Nov re-centring assumed "from the bottom" (log 20261118 §8). Against: the 5 Nov Auto-mask centre
  (SHSWorks y 1494.5 px) fits the 12 Nov raw pupil (row 1503) better "from the bottom" (2.5 px) than "from the top" (8.5 px),
  but those are different days.
- Why it matters: if "from the top", the SHS ellipse of 18-26 Nov was 32 px (1.5 lenslets) off the pupil centre and
  reached beyond the 50 % edge on one side; the Zernike readings of that period carry that offset.
- Provisional assumption: "from the top" (the user's visual centring is right); golden.yaml has the user's values.
- If the assumption is wrong: the new ellipse is 39 px off; re-centre on SHSWorks y 1484. Test (by the user or with
  explicit permission, it changes SHSWorks parameters): move drcSFFrame.top by -80 / -40 / 0 / +40 / +80 px and read the
  spot count, or look at where SHSWorks draws the ellipse on a frame whose pupil position is known.

## Q-005 Is the "other bench" of CLAUDE.md rule 10 (Manta G-419B, Goldeye G-130, ALPAO BAX751) a third bench, distinct from Dummy LOR?
- Opened: 2026-12-04 · Context: log 20261204 §0. The user described two benches, LAS and Dummy LOR (Alvium, S330 PSM,
  L505 FCO, Allied G-034). Vimba also lists a Manta and a Goldeye, on the PC card "Ethernet" (192.168.34.x), next to the
  GC1350.
- Why it matters: if the Manta, Goldeye or BAX751 are part of Dummy LOR, rule 10 ("never touched") would block work the
  user may want on that bench; if they are a third bench, Dummy LOR scripts must still keep away from them.
- Provisional assumption: a third bench, distinct from Dummy LOR; rule 10 unchanged: never opened, never sent a command.
- If the assumption is wrong: the user updates rule 10 and the Dummy LOR table in CLAUDE.md.

## Q-006 Which controllers drive the S330 (PSM) and the L505 (FCO) of Dummy LOR, and how are they connected to the lab PC?
- Opened: 2026-12-04 · Context: log 20261204 §7. The morning routine has a PI GCS backend (PIPython) for both stages,
  but `dummy_wfs/config/lab_config.yaml` has `controller`, `interface` and `axes` null. No PI device on the lab PC
  USB, none in the ARP table of either network card; PIPython not installed in `bronte`. Manuals in `references/`:
  S-330 (PZ270E), E-500 (PZ62E).
- Why it matters: without them steps 1 and 2 of the morning routine and the PSM / FCO positions of the board setup
  are skipped; the S330 units and range and the L505 homing mode (FRF reference switch, or FNL / FPL limit switch)
  depend on the controller.
- Provisional assumption: PI controllers speaking GCS (e.g. E-727, or E-500 with a GCS interface module, for the S330;
  C-663 / C-863 / C-884 for the L505), homing with FRF; backends stay `none` until confirmed.
- If the assumption is wrong (a controller without GCS, e.g. an E-500 driven by analog voltage only): a different
  backend in `lor_mait/dummy_wfs/stages.py`; the routine does not change.
- Answer (user, chat, 4 Dec 2026 ~14:50): FCO (L505) = PI **C-863 Mercury** over USB; PSM (S330) = **Tektronix
  AFG1062** over USB (voltages to the S330 chain). relay_align drove both from another PC. Still open: the C-863 driver
  on this PC (Windows install failed), the AFG -> S330 chain (amplifier, gain, safe voltage range), axis / channel
  mapping; log 20261204 §8.

## Q-007 Dummy LOR: Z4 = 0 on the REF WFS is outside the FCO travel: which focus is the reference?
- Opened: 2026-12-04 · Context: log 20261204 §11. The REF WFS spot pitch changes linearly with the FCO, -0.407 px/mm;
  it equals the design lenslet pitch (0.384 mm = 140.15 px of 2.74 um, beam collimated at the lenslets, Z4 = 0) at an
  extrapolated FCO position of about -9 mm; the travel is 0-26 mm (reference at 13 mm). At 0 mm Z4 is about -1.6 um
  RMS (pupil radius 2.4 mm, own conversion), i.e. a focus 1.4-1.8 cm off in the F/17.74 input beam (paraxial,
  own estimate: 9 mm of stage = 18 mm of path; Z4 / (16 sqrt(3) N^2) = 1.4 cm).
- Why it matters: "FCO at minimum Z4" is now the end of the travel, with no margin for a focus loop on that side.
- Provisional assumption: board setup at FCO 0.0 mm (minimum |Z4| reachable); the lenslet pitch and the pixel size are
  the design values. Possible causes, not checked: source (pinhole / fibre) focus position, FCO or REF WFS lens
  positions (tape-meter placement, a few mm: user), a lenslet array of another pitch (a pitch of 0.374 mm would make
  FCO 0 mm collimated).
- Independent check (16:12, log 20261204 §11.8): the model's REF WFS camera is a Basler ACA1920-48gm, not the Alvium,
  so the sensor end of the model is not the bench as built; **which lenslet array is mounted (part number, pitch)?**
  A pitch of 0.374 mm would make FCO 0 mm collimated.
- If the assumption is wrong: if the lenslet pitch differs, Z4 = 0 moves inside the travel and the focus loop target
  changes; if the source focus is off, moving the source by 1.4-1.8 cm (or the FCO mount) would centre Z4 = 0 in the
  travel.
- User (9 Dec 2026): the lenslet array mounted on the REF WFS **is the design one** (pitch 0.384 mm). So p0 = 140.15 px
  stands, and Z4 = 0 is outside the FCO travel (about -9 mm): the beam at the lenslets converges at every FCO
  position. Still open: why the focus is 1.4-1.8 cm off (source / pinhole position, FCO or REF WFS lens positions),
  and whether to move something so that Z4 = 0 falls inside the travel. Log 20261209 section 1.
- User (9 Dec 2026, 14:19): the exact pitch is not known; it "should be slightly smaller/bigger than the nominal
  384um". Correction of the line above: Z4 = 0 is outside the FCO travel **only for a pitch of 374 um or more** (0.90
  mm of FCO per um of pitch; table in log 20261209 §2). New sub-question: **what is the real lenslet pitch?**
  Provisional assumption: nominal 384 um; FCO 0 mm stays the setup for any pitch of 374 um or more.
- 9 Dec 2026, 15:30 (log 20261209 §3): from the stored 4 Dec frames the pitch is **379 um (+10 / -6)** (spot
  diffraction gives d / p = 35.6 +- 0.4; the rest comes from the design collimator f and lenslet position). Correction:
  the 4 Dec FCO slope was biased by the offset between the two scans; corrected -0.378 px/mm, so Z4 = 0 is inside the
  travel only for a pitch of 372.5-374.2 um or less (0.97 mm of FCO per um), the lower edge of the estimate. To
  settle it: the array certificate, or a shear plate in front of the REF WFS at FCO 0 and 26 mm (§3.4).
- 9 Dec 2026, 15:50 (user): with a shear plate the HeNe beam is collimated at FCO about 8 mm. With the 4 Dec spot
  pitches this needs p = 365 um (4.7 % below nominal), unless the shear plate was in another beam or the bench
  changed since 4 Dec (log 20261209 §5: hypotheses, predictions, and the FCO scan that separates them).
- 9 Dec 2026, 15:58 (user): the source and the FCO mount were moved since 4 Dec, so the bench changed. The shear
  plate (collimation at about 8 mm, inside the travel) and the 4 Dec spot data no longer contradict each other. The
  pitch can now be measured directly: spot pitch at the shear-plate collimation position = lenslet pitch (log 20261209
  §5.4). The 4 Dec FCO / PSM calibrations and the default setup are out of date.
- 9 Dec 2026, 16:20 (log 20261209 §6): FCO scan after the move: Z4 = 0 (nominal pitch) at FCO 7.8-7.9 mm, within
  0.2 mm of the shear-plate collimation. **Lenslet pitch 383.9 +- 1.9 um = nominal**, if the shear plate was in front
  of the REF WFS lenslets (to be confirmed by the user). Z4 = 0 is now inside the FCO travel.
- 9 Dec 2026, 16:13 (log 20261209 §7): the user confirmed the shear plate was in front of the REF WFS: **lenslet pitch
  383.9 +- 1.9 um = nominal (answered)**. New FCO and PSM calibrations and default setup with the FCO at Z4 = 0
  (7.883 mm). Still open: the lenslets are 15-20 mm behind the collimator back focal plane (curvature of the FCO
  response, user's ruler 120 mm vs 97.8 mm design); moving the assembly closer is recommended, not urgent (§7.5). The
  user may close this question.
- 9 Dec 2026, 16:37 (log 20261209 §9): the user moved the REF WFS assembly; lenslets now 2.1 mm from the collimator
  focal plane (response nearly straight). Nothing open on the lenslet array; the user may close this question.
- 10 Dec 2026, 14:38 (log 20261210 §8): user's ruler 100 +- 2 mm (design 97.8) -> e = +4.3 +- 2 mm. The curvature
  estimate (-6 to -7 mm today, +15.3 on 9 Dec with the ruler at 120 mm) reads about 10 mm low: only its changes
  are usable. The "2.1 mm from the focal plane" of 9 Dec 16:37 came from it and is therefore not absolute.


## Q-008 Dummy LOR: where on the REF WFS camera should the pupil be centred? [closed]
- Opened: 2026-12-10 · Context: the user centres the pupil mechanically with the PSM at mid-range (5 V, 5 V), using
  `dummy_wfs/scripts/pupil_viewer.py` (log 20261210 §7). The viewer needs a target position on the camera.
- Why it matters: the pupil should sit on the REF WFS axis (OpticStudio: optical axis on a lenslet corner); if the
  lenslet array is not centred on the sensor, the sensor centre is the wrong target and the edge lenslets may clip.
- Provisional assumption: the centre of the sensor, (2256, 2256) px of the full frame (`--target-px` changes it).
- Also (12:55, log 20261210 §7.1): which centre is "the pupil"? The HeNe illumination is Gaussian with no stop
  (spot flux 9 % of the centre at 6 lenslets); the flux-weighted centre and the centre of the outline of the
  detected spots differ by 0.2 lenslet. Provisional: the flux-weighted centre. Is there (or should there be) a
  pupil stop on the Dummy LOR, overfilled by the beam?
- If the assumption is wrong: rerun the viewer with the right `--target-px` and repeat the mechanical centring; the
  PSM calibration and the default setup follow in any case.
- **Answer (user, 10 Dec 14:38, in chat): "sensor center is fine".** The pupil is defined by the user's low / high
  thresholds (top hat; `pupil_viewer.py`, log 20261210 §7.2). Closed on the user's answer.
