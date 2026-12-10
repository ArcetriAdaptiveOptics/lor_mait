# Dummy LOR REF WFS: drivers, calibrations and alignment (4-10 Dec 2026)

*Report — status 10 Dec 2026 · bench: **Dummy LOR** · sources: session logs of 4, 9 and 10 Dec 2026 (Dummy LOR sections only), stored data · prepared with Claude (Anthropic) from the bench logs*

*10 Dec 2026: first version. The calibrations and the default setup described here were made with the HeNe laser;
at 14:40 on 10 Dec the user replaced the HeNe with the SLS201 lamp (log 20261210 §8 (Dummy LOR)), so the exposure,
the calibrations and the default setup are to be redone with the lamp (§6).*

**How to read this report.** The summary below is readable alone. §1 says what the bench is and what was asked, §2
defines every term and symbol, §3 explains each method step by step, §4 gives the results with their uncertainty,
number of measurements and conditions, §5 lists what is open, §6 gives the state of the bench at the end of 10 Dec.
Appendix A lists the values that were superseded and the corrections made in the logs. "Log YYYYMMDD §n" is section n
of `logs/YYYYMMDD_session.md`; in the log of 10 Dec the section numbers 5-8 occur twice (one per bench), and only the
sections marked "(Dummy LOR)" are used here. C-xx are entries of `reports/claims.md` (section "Dummy LOR: REF WFS").
"Own" marks a computation of our own (paraxial optics, own model), not a measurement and not an OpticStudio value.

## Summary

The Dummy LOR is a mock-up of the LOR wavefront-sensor module: a light source feeds a focus compensator (a pair of
mirrors on a motorised linear stage), a pupil steering mirror (a piezo tip-tilt mirror) and two wavefront sensors.
Between 4 and 10 Dec 2026 the reference wavefront sensor (a lenslet array in front of a camera, i.e. a
Shack-Hartmann sensor) was brought into use: every motor is driven from the lab PC, a start-of-day procedure homes,
warms up and sets every device, and two small control loops put the focus at zero and the pupil on a lenslet corner.

Main results (HeNe laser at 632.8 nm):
- **Lenslet spacing 383.9 ± 1.9 micrometres**, the nominal 384, measured on 9 Dec by reading the spot spacing where a
  shear plate showed a collimated beam (§4.2, C-76).
- **Focus calibration**: the focus compensator changes the defocus seen by the sensor by −168.5 nm RMS per mm of
  stage; zero defocus is at 8.788 mm of its 0-26 mm travel (10 Dec, after the axis alignment). The slope agrees with
  the optical design within 1.5 %. On 4 Dec zero defocus seemed unreachable (about 9 mm outside the travel); that was
  the bench before the source and the stage mount were moved on 9 Dec (§4.3, C-77).
- **Focus-compensator axis aligned to the beam within 0.04 degree** by the user on 10 Dec (it was about 1 degree on
  9 Dec): moving the focus no longer moves the spots sideways (0.08-0.18 micrometres per mm of stage, by the live check; a second estimator gives
  0.15 degree, not explained) (§4.4, C-78).
- **Pupil centred** on the centre of the camera with the steering mirror at mid-range, using the user's "top-hat"
  pupil definition (§4.7, C-83); the pupil loop then puts the pupil on a lenslet corner within its 0.04-lenslet tolerance in one
  step (§4.8, C-79).
- **The laser brightened by a factor 2.3 between 11:49 and 12:25 after its morning switch-on**, then held within
  2.4 % RMS over 5 minutes (§4.9, C-82).

Open:
- the pupil still slides on the lenslets by 0.013 lenslet per mm of focus stage, even with the stage axis aligned; the
  cause is not known (§4.6, C-81);
- the distance of the lenslets from the collimator focal plane derived from the shape of the focus response reads
  about 10 mm less than the user's ruler, on two days; its absolute value is not usable and its changes agree only in sign (§4.5, C-80);
- the light source is now the SLS201 lamp: the setup and calibrations are to be redone with it; the low-order
  sensor camera is not aligned yet.

## 1. The bench and the question

The Dummy LOR (folder `dummy_wfs/`, recap in `dummy_wfs/CLAUDE.md`) reproduces the optical train of the LOR wavefront
sensor module of MORFEO at a simple level. The parts used here (Figure 1):
- **source**: a HeNe laser at 632.8 nm until 10 Dec 14:40, then the SLS201 halogen lamp;
- **FCO** (focus compensator): two folding mirrors on a PI L-505 linear stage driven by a PI C-863 Mercury controller;
  moving the stage by 1 mm changes the optical path by 2 mm and so moves the focus of the F/17.74 input beam;
- **PSM** (pupil steering mirror): a PI S-330 piezo tip-tilt mirror; its two axes A and B get 0-100 V from two PI
  E-504.00F amplifiers (gain 10), which get 0-10 V from the two channels of a Tektronix AFG1062 signal generator;
  there is no position sensor (open loop);
- **REF WFS** (reference wavefront sensor): a collimator lens (Thorlabs AC254-100, focal length 100 mm) followed by a
  lenslet array of nominal pitch 0.384 mm and an Allied Vision Alvium G1-2040m camera (2.74 µm pixels) behind it;
- the **LO WFS** camera (Allied G-034) is not used in this report.

The questions of these days, all asked by the user: drive every device from the lab PC; write a start-of-day
procedure; calibrate the two loops (focus and pupil); find the lenslet pitch; find where zero defocus falls in the
FCO travel; align the FCO axis to the beam; centre the pupil on the camera with the PSM at mid-range.

![Figure 1. The Dummy LOR control chain and the start-of-day procedure as they were on 4 Dec 2026, 15:53 (HeNe, log 20261204 §11). Top: which instrument drives which device: the lab PC drives the AFG1062 signal generator, which drives the two E-504.00F amplifiers and the S-330 pupil steering mirror (PSM); the C-863 controller drives the L-505 stage of the focus compensator (FCO); the Alvium camera behind the lenslet array is the REF WFS camera, on its own network card with jumbo packets. Bottom: the four steps of the morning routine and their result in that run (green = OK). The setup and calibration names shown in the boxes (1554, 1552) are those of 4 Dec and are superseded (§6); the chain itself is unchanged.](fig/bench_overview_20261204.png)

## 2. Terms

Quantities and parameters, with the plain names used in this report.

| term | meaning | unit, value |
|---|---|---|
| **FCO position** x | position of the L-505 stage read back from the C-863 controller; travel 0-26 mm; the reference switch used for homing is at 13.0 mm | mm |
| **PSM voltage** A, B | DC voltage at the signal-generator output for axis A (channel 1) and axis B (channel 2), limited to 0-10 V in software, at most 0.5 V per step; the piezo receives 10 times more | V |
| **lenslet pitch** p | spacing of the lenslets of the REF WFS array; nominal 0.384 mm, i.e. **p0 = 140.15 px** on the camera (2.74 µm pixels) | µm or px |
| **spot pitch** P | spacing of the lenslet spots on the camera, from a lattice fitted to all spot positions (§3.1); equals p for a collimated beam, is smaller for a converging beam | px |
| **scale** s | s = P / p0 | – |
| **Z4** | defocus of the beam on the lenslets, Noll Zernike coefficient (RMS of wavefront over a disc of radius a), computed from the spot pitch (§3.2); negative = converging | nm RMS |
| **a** | pupil radius used in the Z4 formula, fixed at 2.4 mm (mean radius of the lenslets with more than 10 % of the brightest flux on 4 Dec); it sets only the scale of Z4, not where Z4 = 0 | mm |
| **f_l** | focal length of a lenslet, 13.46 mm (own, from the radius of curvature 6.15 mm and fused silica n = 1.4570 of the OpticStudio model) | mm |
| **d** | distance from the lenslets to the camera; d / p = q = 35.6 ± 0.4 from the size of the spot diffraction pattern (log 20261209 §3.1), d ≈ 13.7 mm | mm |
| **FCO calibration** | slope of Z4 against FCO position (nm per mm) and the position where Z4 = 0 ("focus zero"), file in `dummy_wfs/calibration/fco/` | nm/mm, mm |
| **lenslet units** | positions on the lenslet array in units of one lenslet pitch: 1 lenslet = 384 µm at the array = 140.15 px on the camera | lenslet |
| **pupil centre (flux-weighted)** | mean of the lenslet indices (i, j) of all spots, weighted by the spot flux (§3.3); used by the loops | lenslet |
| **cell position** | fractional part of the flux-weighted pupil centre: (0, 0) = the pupil centre on a lenslet centre, (0.5, 0.5) = on a lenslet corner. **Pupil error** = cell position − (0.5, 0.5), wrapped to ±0.5 | lenslet |
| **top-hat pupil** | the user's pupil definition (§3.4): lenslet cells brighter than the low threshold belong to the pupil, all cells above the high threshold count the same, so the bell-shaped laser beam becomes a flat disc | – |
| **black level** | camera feature `BlackLevel`: a constant added to every pixel (12-bit counts); set to 64 only while the pupil viewer runs, so that the dark frame edge reads above zero | DN |
| **edge level, low and high thresholds** | edge level = mean of 50-pixel strips along the frame edges; low threshold = 3 × edge level (user); high threshold = edge + 0.25 × (brightest cell − edge) (choice of the bench session, the user gave no value) | DN |
| **PSM calibration** | 2 × 2 matrix M: pupil motion (lenslet) per volt on A and B, file in `dummy_wfs/calibration/psm/` | lenslet/V |
| **FCO axis tilt** α | angle between the direction of motion of the FCO stage and the beam; a tilted stage shifts the beam sideways when it moves (§3.7) | deg |
| **spot shift per mm of FCO** T | common sideways motion of all spots on the camera per mm of FCO motion; T = 2 d sin(α) / f_c | µm/mm |
| **lenslet distance** e | distance of the lenslets behind the back focal plane of the collimator (positive = farther from the lens); design +2.1 mm, i.e. 97.8 mm from the back surface of the AC254-100 to the flat face of the array (own, from the OpticStudio model, log 20261209 §3.3) | mm |
| **f_c** | collimator focal length, 100 mm (catalogue, ± 1 %) | mm |
| **pupil slide** | motion of the pupil on the lenslets per mm of FCO motion | lenslet/mm |
| **full scale, saturated** | 4095 counts in Mono12 (12 bits per pixel); a pixel at full scale is saturated. A hot pixel at full-frame (811, 2711) is always at full scale and is ignored | – |
| **ROI** | region of interest of the camera [x0, y0, width, height] in full-frame pixels; the pupil ROI is [528, 784, 2496, 2500]; with it the shortest exposure in Mono12 is 82.465 µs (146.9 µs on the whole sensor, 74.7 µs on the whole sensor in Mono8) | px, µs |
| **board setup** | a dated file in `dummy_wfs/config/board_setups/` with the FCO and PSM positions and the camera settings; never edited, a change is a new file; the default is named in `dummy_wfs/config/lab_config.yaml` | – |
| **morning routine** | start-of-day procedure: (1) FCO homing; (2) PSM "stretch", 3 end-to-end 0 ↔ 10 V sweeps per axis to warm up the piezo; (3) board setup with read-back of every value and one frame; (4) check of the two calibration files; (5, option `--align`) after 60 s, focus loop and pupil loop | – |
| **focus loop, pupil loop** | one-step corrections: FCO moved by (target − Z4) / slope; PSM moved by −M⁻¹ × (pupil error); repeated until the error is below a tolerance (pupil: 0.04 lenslet) | – |

## 3. Methods

### 3.1 Spots, lattice and spot pitch

The question: how far apart are the spots on the camera? Steps (code `lor_mait/dummy_wfs/shs.py`, log 20261204 §11.2):
1. smooth the frame with a 2-pixel Gaussian and take the local maxima above 3 % of the brightest; a maximum with fewer
   than 3 pixels above half its value is not a spot (this rejects the hot pixel);
2. take the centroid and the flux of each spot in a box of 0.6 pitch;
3. fit a lattice x = x0 + A (i, j) to the spot positions by least squares, with (i, j) the integer lenslet indices and
   A a 2 × 2 matrix (pitch, rotation, shear); spots farther than 0.2 pitch from their lattice site are left out;
4. spot pitch P = mean length of the two columns of A.

The method was tested on synthetic frames (scale 0.97 recovered within 0.002, sign of Z4, rotation, pupil offset).
On a 9 Dec frame the lattice residual is 0.26-0.36 px RMS per spot (log 20261209 §6), and P from 3 averaged frames
repeats to 0.008 px over 3 minutes (log 20261204 §11.7).

### 3.2 Defocus from the spot pitch

A defocus wavefront W = Z4 √3 (2ρ² − 1), with ρ = r / a, has a slope dW/dr = 4√3 Z4 r / a². Behind a lenslet at
radius r the spot moves by f_l dW/dr, proportional to r: the spot lattice is the lenslet lattice scaled by
s = 1 + 4√3 f_l Z4 / a². Hence

**Z4 = (s − 1) a² / (4√3 f_l)**, with s = P / p0.

Where Z4 = 0 (P = p) depends only on the lenslet pitch, not on a or f_l. The scale of Z4 depends on a²: a = 2.4 mm is
a threshold-dependent radius of a Gaussian beam, and with 2.7-2.82 mm Z4 would be 27-38 % larger (log 20261204 §11.8).
The absolute Z4 values of this report carry this uncertainty; their sign and the focus zero do not.

### 3.3 Pupil position on the lenslets

The pupil centre is the flux-weighted mean of the lenslet indices (i, j) of all spots, in lenslet units. Its
fractional part, the cell position, says where the pupil centre sits inside a lenslet cell; the design places the
optical axis on a lenslet corner (OpticStudio model, surface "Dummy SHS (on-axis subap corner)"), so the target is
(0.5, 0.5). The integer part is arbitrary (it depends on which spot is index 0), so scans are unwrapped with the pixel
centroid. To separate the motion of the pupil on the lenslets from a common motion of all spots on the camera, the
pupil motion uses the index centroid and the common spot motion is the pixel centroid minus the pupil position times
the spot pitch (log 20261209 §8).

### 3.4 Top-hat pupil (user's definition, 10 Dec)

The HeNe beam is Gaussian: there is no stop and no sharp edge, so "the pupil centre" depends on the definition
(§4.7). The user's convention (log 20261210 §7.1-7.2 (Dummy LOR)), as implemented in the pupil viewer
(`dummy_wfs/scripts/pupil_viewer.py`):
1. black level 64 on the camera while the viewer runs, restored to 0 at the end (at black level 0 the dark frame edge
   reads 0.0003 DN and "3 × edge" means "any lit pixel");
2. divide the whole frame into lenslet cells around the fitted lattice; cell value = maximum of the 3 × 3-smoothed
   image in the cell;
3. edge level = mean of 50-pixel strips along the frame edges; low threshold = 3 × edge; high threshold =
   edge + 0.25 × (brightest cell − edge);
4. weight of a cell = (value − low) / (high − low), clipped to [0, 1]; the pupil centre is the weighted mean of the
   cell centres.

The viewer uses this centre for the coarse mechanical centring; the pupil loop still uses the flux-weighted cell
position of §3.3 (they differ by 0.05 lenslet on the beam of 10 Dec).

### 3.5 FCO scan and FCO calibration

FCO from 0 to 26 mm in 14 steps of 2 mm; at each step move, read back, wait 0.3 s, 3 Mono12 frames (pupil ROI,
82.465 µs), spot pitch of their mean (day script `calib_scan.py`, analysis `analyse_scan.py`). On 9-10 Dec the pitch
follows the FCO position along a slightly curved line, so a parabola is fitted. The FCO calibration takes the point
where the parabola crosses p0 (focus zero) and the tangent there (slope in px/mm), converted to nm/mm with §3.2
(`write_fco_calib.py`). The tangent is only the step size of the focus loop; the loop iterates, so its departure from
the curve at the ends of the travel (up to 74 nm on 10 Dec) only costs an extra step.

Check against the design (own, paraxial; log 20261204 §11.8, log 20261209 §3.2): the FCO moves the focus by 2 mm per
mm of stage; behind a collimator of focal length f_c a focus shift dz gives a beam vergence dz / f_c², and the spots,
d behind the lenslets, are closer by the factor (1 − d × vergence). So dP/dx / p = −2 d / f_c² = −2.7 × 10⁻³ per mm
for d ≈ 13.5 mm.

### 3.6 Lenslet pitch from the shear-plate collimation (9 Dec)

A shear plate (collimation tester) in the beam just in front of the REF WFS shows straight fringes parallel to its
reference line when the beam is collimated. For a collimated beam every spot sits on the axis of its lenslet, so the
spot pitch equals the lenslet pitch, whatever the lenslet-camera distance: **p = P(x_coll)**, with x_coll the FCO
position where the user saw parallel fringes. The FCO scan gives P(x) around x_coll; the uncertainty of x_coll enters
through the slope of P(x) (1.05 µm of pitch per mm of x_coll) (log 20261209 §5.4, §6).

### 3.7 FCO axis check (live)

If the FCO stage moves along an axis tilted by α from the beam, a motion x shifts the beam sideways by 2 x sin α
without changing its direction; the collimator turns this shift into a tilt 2 x sin α / f_c, which moves every spot by
T = 2 d sin α / f_c per mm of FCO. The live check (`dummy_wfs/scripts/fco_axis_check.py`, log 20261209 §10) moves the
FCO between 1.883 and 13.883 mm (Z4 = 0 ± 6 mm of 9 Dec), takes 2 frames at each end, pairs the spots and fits their
displacements as a common shift plus a change of scale about the pupil centre (so the defocus does not bias it); it
prints T and α = asin(T f_c / (2 d)) along camera x and y every 6 s. Target |T| < 0.5 µm/mm, i.e. α < 0.1 deg. A
simulated test with an injected (−3.80, +3.00) µm/mm returned (−3.75, +2.96). The live plot
(`dummy_wfs/scripts/fco_axis_plot.py`) follows the readings while the user turns the stage adjusters.

### 3.8 Lenslet distance from the curvature of the focus response (own model)

Thin lenses, only flat mirrors between the FCO and the collimator (OpticStudio layout). The FCO places the focus a
distance dz = 2 (x − xc) from the front focal point of the collimator, with xc the FCO position of collimation.
Newton's equation puts its image f_c² / dz from the back focal point; the lenslets sit e behind the back focal point,
so the beam reaching them has the vergence u = dz / (f_c² − e dz) ≈ dz / f_c² + e dz² / f_c⁴, and the spots are spaced
P = p (1 − d u), d = q p. The linear term gives the slope (§3.5); **the quadratic term, the curvature of P(x), is
proportional to e**. Fitted: p, xc (or fixed), f_c and e; fixed q = 35.6 (`collimator_check.py`, log 20261209 §3.3,
§6). A second, independent estimate of e comes from the FCO axis tilt: the tilt of the beam after the collimator moves
the pupil on the lenslets by e × tilt and the spots on the camera by d × tilt, so spot shift / pupil shift = d / e
(`fco_tilt.py`, log 20261209 §8).

### 3.9 PSM calibration and pupil loop

PSM scan: each axis ±1.5 V around a centre voltage in 7 points, the other axis at its centre, 3 frames per point,
FCO at the focus zero; the pupil centre (unwrapped, lenslet units) is fitted as u = u0 + M (V − V0)
(`calib_scan.py psm`, `fit_calib.py`). Pupil loop: dV = −M⁻¹ × (pupil error); gain 1 on the first step and 0.5 after
(the small corrections moved the pupil about twice as much as M predicts on 4 Dec, log 20261204 §11.10); stop when
both components are below 0.04 lenslet.

## 4. Results

### 4.1 Devices driven, light level and camera setting (4 Dec)

**All devices of the REF WFS chain are driven from the lab PC and read back, and the morning routine runs through
every step (log 20261204 §7-11).**

- FCO: homing on the reference switch in 3-4 s, found at 13.0 mm (mid-travel); moves within 0.45 µm of the target,
  0.7-1.0 s per move (10 moves).
- PSM: every voltage read back exactly from the signal generator; the stretch (12 end-to-end moves) takes 11-15 s.
  Two faults of the signal generator interface were fixed on the way (a stale error left in its queue, and occasional
  empty answers, now retried).
- Camera: Mono12 with the pupil ROI; shortest exposure 82.465 µs; the brightest spot was 0.73-0.84 of full scale with
  the HeNe as it was after 15:23 on 4 Dec.
- Light: at 14:38 the HeNe saturated the central spots at the camera's shortest exposure (at least 2.1 × full scale
  at 74.7 µs, own estimate from the flux of the unsaturated spots); at 15:23 the light was 0.18 times that, uniformly
  over the pupil (97 spots, median ratio 0.181), and then stable to 2.2 % RMS over 3 min. The cause of the drop is not
  known (no command was sent to anything in the light path) (log 20261204 §7, §10).

### 4.2 Lenslet pitch: 383.9 ± 1.9 µm, the nominal pitch (9 Dec)

**At the FCO position where the shear plate in front of the REF WFS showed a collimated beam, the spot pitch is
140.105 px = 383.9 µm: the lenslet pitch is the nominal 384 µm within ± 1.9 µm (C-76).**

- The user saw parallel fringes at FCO "about 8 mm" (taken as 8 ± 1 mm) and confirmed that the shear plate was "in
  front of the Alvium + lenslet assembly" (log 20261209 §5, §7.1).
- Scan of 15:53 (14 points, saturated central spots): parabola P(8 mm) = 140.105 px = **383.9 µm**; a straight line
  gives 383.77 µm; refitting on the unsaturated spots only changes P(8 mm) by 0.004 px (log 20261209 §6).
- Scan of 16:07 with the beam dimmed (no saturated spot; Figure 2): P(8 mm) = 140.10 px = 383.88 µm (log 20261209
  §7.2). After the REF WFS assembly was moved (16:30, 16:33) the spot pitch at 8 mm is 140.13 and 140.11 px, still
  383.9 µm (log 20261209 §9.2-9.3).
- Uncertainty: ± 1.0 µm from x_coll (± 1 mm, an assumed bracket on the single reading "about 8 mm", not measured), ± 1.6 µm from the reproducibility of the lattice fit (the unexplained
  0.6 px offset between the two scans of 4 Dec), together **± 1.9 µm**.
- It supersedes the estimate from the stored 4 Dec frames, 379 (+10 / −6) µm (log 20261209 §3.3; Appendix A), which
  it agrees with at 0.5 standard deviation.
- Independent quick check (log 20261209 §6): "plausible, to be verified"; the condition on the shear-plate position was
  then answered by the user.

![Figure 2. Spot pitch of the REF WFS against the FCO position, 9 Dec 2026 16:07, Dummy LOR, HeNe, beam dimmed by the user (no saturated spot), Alvium Mono12, pupil ROI, 82.5 µs, PSM A 6.174 V, B 6.722 V; after the user moved the source and the FCO mount (log 20261209 §7.2). Left: spot pitch (px of 2.74 µm) from the mean of 3 frames at each of 14 FCO positions; blue dots = all spots, orange squares = unsaturated spots only (identical here); dotted line = nominal lenslet pitch 384 µm (140.15 px); dashed vertical line = FCO position where the shear plate showed a collimated beam, about 8 mm (user). Right: residuals of a straight-line fit (px). What to see: the measured pitch crosses the nominal lenslet pitch at the shear-plate position; the residuals form a clean arch of ± 0.12 px, the curvature discussed in §4.5. Conclusion: at collimation the spot pitch, hence the lenslet pitch, is 140.10 px = 383.9 µm.](fig/fco_scan_20261209_1607.png)

### 4.3 FCO calibration: −168.5 nm/mm, focus zero at 8.788 mm (10 Dec)

**After the FCO axis alignment, Z4 = 0 at FCO 8.788 mm and the slope at that point is −0.382 px/mm = −168.5 nm RMS of
Z4 per mm of FCO (a = 2.4 mm), in calibration `dummy_wfs/calibration/fco/20261210_1223_fco.yaml` (C-77).**

- Scan of 12:20 on 10 Dec (Figure 3; 14 points, 3 frames each, no saturated spot): parabola zero 8.788 mm (straight
  line 8.856 mm), parabola residual 0.012 px RMS = 5.4 nm of Z4; the tangent departs from the measured Z4 by up to
  74 nm at the ends of the travel (log 20261210 §6.2 (Dummy LOR); `fco_calib.json`).
- A second scan on the whole sensor (12:21) gives the zero at 8.81 mm with the same slope; the camera read back 146.9 µs
  of exposure there (its minimum on the whole sensor in Mono12) instead of the 82.465 µs requested, so the central
  spots saturated (log 20261210
  §6.2 (Dummy LOR), correction of 12:30).
- **The slope is stable while the bench changed**: −166.6 nm/mm (4 Dec, corrected), −169.1 (9 Dec 16:09), −168.6
  (9 Dec 16:34), −168.5 (10 Dec); in spot-pitch units −0.378 px/mm (4 Dec) to −0.384 (9 Dec 16:07) and −0.382 (10 Dec).
  Against the design (§3.5) the 4 Dec value −0.378 px/mm, i.e. −2.70 × 10⁻³ per mm, agrees with 2 f_l / f_c² =
  2.69 × 10⁻³ per mm within 0.3 % (log 20261209 §3.2); the 10 Dec value, 2.73 × 10⁻³ per mm, within 1.3 % (own).
- **The focus zero moved when the source and the FCO mount were moved and when the FCO stage was turned**, not when
  the REF WFS assembly was moved (as predicted, log 20261209 §9.1-9.3): about −9.4 mm (4 Dec, outside the travel; nominal pitch;
  log 20261209 §3.2), 7.79-7.89 mm (9 Dec 15:53-16:33, after the source and FCO mount were moved; within 0.2 mm of the
  shear-plate collimation), 8.788 mm (10 Dec, after the FCO stage was turned for the axis alignment). The values of
  4 and 9 Dec are superseded (Appendix A). The zero repeats within 0.02 mm between the ROI and whole-sensor scans
  (0.07 mm between line and parabola); in absolute terms it rests on the lenslet pitch, and ± 1.9 µm of pitch
  (± 0.69 px) corresponds to ± 1.8 mm of FCO (own).
- The conversion to nm uses a = 2.4 mm; with the beam radius of the design (2.82 mm) the nm values would be 38 %
  larger (§3.2). Changes of Z4 (stability, the focus loop) do not depend on it.

![Figure 3. Spot pitch of the REF WFS against the FCO position, 10 Dec 2026 12:20, Dummy LOR, HeNe, after the user aligned the FCO axis to the beam, Alvium Mono12, pupil ROI, 82.5 µs, PSM A 2.852 V, B 7.771 V (log 20261210 §6.2 (Dummy LOR)). Left: spot pitch (px of 2.74 µm), mean of 3 frames at each of 14 FCO positions (blue dots and orange squares coincide: no spot saturated); dotted line = nominal lenslet pitch 384 µm (140.15 px); the dashed vertical line at 8 mm is the shear-plate reading of 9 Dec (before the axis alignment), drawn for reference only. Right: residuals of a straight-line fit (px). What to see: the pitch crosses the nominal lenslet pitch at 8.79 mm, about 0.9 mm later than on 9 Dec; the residuals now bend the other way and less (± 0.06 px) than in Figure 2. Conclusion: focus zero at 8.788 mm, slope −0.382 px/mm = −168.5 nm/mm.](fig/fco_scan_20261210_1220.png)

### 4.4 FCO axis aligned to the beam within 0.04 deg (10 Dec)

**The user turned the FCO stage until moving it no longer moved the spots: at the end the spot shift is 0.08-0.18 µm
per mm of FCO and the axis tilt −0.01 to −0.04 deg on both camera axes, below the 0.1 deg target (C-78).**

- 9 Dec, before any adjustment: T = (−3.96, +2.93) µm/mm, |T| = 4.92 ± 0.01 µm/mm (3 cycles), α = (−0.83, +0.61) deg,
  consistent with the common spot shift of the 16:33 FCO scan, 4.8 µm/mm (log 20261209 §9.3, §10). The user's first
  adjustment on 9 Dec brought it to 0.3-0.4 deg; the beam moved and was partly clipped (log 20261209 §10.1).
- 10 Dec 11:49, after an overnight realignment by the user: (+3.30, +0.04) µm/mm, α = (+0.69, +0.01) deg (6 cycles; the
  same within 0.03 µm/mm with the beam 290 px elsewhere on the camera, so the reading does not depend on where the
  beam sits) (log 20261210 §5 (Dummy LOR)).
- 10 Dec 11:52-12:20, live (Figure 4; 168 cycles): end readings (12:18-12:20, 8 readings) |T| = 0.08-0.18 µm/mm,
  α = −0.01 to −0.04 deg; 137-139 spot pairs, fit residual 0.12-0.13 px (log 20261210 §6.1 (Dummy LOR)).
- The FCO scan of 12:20, analysed with the scan estimator of §3.3 (which mixes in the change of scale), gives a common
  spot shift of 0.7 µm/mm, i.e. 0.15 deg (log 20261210 §6.3 (Dummy LOR); `fco_tilt_122015_fco.json`), although on
  9 Dec 16:33 the two estimators agreed (4.8 against 4.92 µm/mm): this difference is not explained. No later reading
  confirms that the alignment held.

![Figure 4. Live FCO axis check during the user's adjustment, 10 Dec 2026 11:52-12:20, Dummy LOR, HeNe, REF WFS whole sensor, FCO moved back and forth between 1.9 and 13.9 mm, one reading every 6 s (log 20261210 §6.1 (Dummy LOR)). Left: axis tilt along camera x (horizontal) and y (vertical), deg; dots coloured from dark (older) to yellow (newer); the green disc = the last reading, the pale green circle = the 0.1 deg target. Top right: total spot shift per mm of FCO (µm/mm) against time; dashed green line = 0.5 µm/mm target. Bottom right: shift of the spot centroid at FCO 1.9 mm since the start (px), camera x blue, y orange: the beam moved while the stage was turned. The spikes are readings taken while an adjuster was being turned. What to see: the shift falls from 3.3 µm/mm to below 0.2 µm/mm in the last minutes. Conclusion: the FCO axis is within 0.04 deg of the beam.](fig/fco_axis_alignment_20261210.png)

### 4.5 Lenslet distance from the collimator focal plane: the curvature estimate reads about 10 mm low

**The distance e estimated from the curvature of the focus response follows the moves of the REF WFS assembly in
sign, but on two days it is 9-11.5 mm below the value from the user's ruler: its absolute value is not usable, and its
changes are validated only in sign (C-80).**

| when (log) | assembly | e from curvature (mm) | e from spot / pupil ratio (mm) | e from the ruler (mm) |
|---|---|---|---|---|
| 4 Dec scans (20261209 §6) | before the 9 Dec moves | −1.3 ± 0.8 | – | – |
| 9 Dec 16:07 (20261209 §7.2, §8) | as found | +15.3 ± 0.2 | +16.7 | about +24 (ruler "about 120 mm"; see the note below the table) |
| 9 Dec 16:30 (20261209 §9.2) | moved closer by the user | −8.1 ± 0.2 | about −10 (\|e\| = 10.2) | – |
| 9 Dec 16:33 (20261209 §9.3) | moved back about 10 mm | −2.09 ± 0.23 | \|e\| = 7.4, not reliable (spot and pupil motions not aligned, §4.6) | – |
| 10 Dec 12:20 / 12:21 (20261210 §6.3, §8 (Dummy LOR)) | not moved (FCO stage turned) | −7.2 ± 0.8 (ROI) / −5.7 ± 0.4 (whole sensor) | – | +4.3 ± 2 (ruler 100 ± 2 mm) |

(± = statistical error of the fit; e > 0 = lenslets behind the collimator back focal plane; ruler values = ruler
reading − 97.8 mm + 2.1 mm, own. For 9 Dec the log wrote "e of about +20 mm" (log 20261209 §7.2) for the same
ruler reading; 120 − 97.8 + 2.1 = 24.3 mm, the value used in log 20261210 §8 (Dummy LOR) and here.)

- The moves of 9 Dec are seen with the right sign: −23 mm when the user moved the assembly closer to the
  collimator, +6 mm when the user moved it back by "about 10 mm" (the size of the moves was not measured).
- Ruler − curvature: about +9 mm on 9 Dec 16:07 and +10 to +11.5 mm on 10 Dec, same sign; the 9 Dec ruler reading
  ("about 120 mm") had no stated reference points and no error, so that comparison carries a few mm more. Provisional conclusion of the bench session: the curvature estimate has an offset of about
  −10 mm, from the model or a convention, not investigated (log 20261210 §8 (Dummy LOR)).
- The change of the curvature estimate from −2.1 (9 Dec 16:33) to −5.7 / −7.2 mm (10 Dec), with no move of the
  assembly reported but the FCO stage turned in between, is unexplained; the two scans of 10 Dec also differ by
  1.5 mm (1.7 standard deviations).
- Consequence: the statement of 9 Dec 16:37 "lenslets 2.1 mm in front of the collimator focal plane" (also in the
  note of calibration `20261210_1223_fco.yaml`) is a relative value; by the ruler the lenslets are 4.3 ± 2 mm behind
  it (design 2.1 mm behind). The recommendation of 9 Dec to move the assembly rested on the ruler as well (120 mm) and
  stands.

### 4.6 Pupil slide with the FCO: 0.013 lenslet per mm, not explained by the axis tilt (open)

**With the FCO axis aligned, the pupil still moves on the lenslets by 0.013 lenslet (4.9 µm) per mm of FCO, 0.33
lenslet = 128 µm over the 26 mm travel, almost only along camera y; the cause is open (C-81).**

- 9 Dec, before the alignment: pupil slide 169 µm = 0.44 lenslet over the travel (16:07), with a common spot shift in
  the same direction; the ratio of the two gave e = 16.7 mm and the axis tilt 1.1 deg, so the slide was explained as
  FCO axis tilt × lenslet distance (log 20261209 §8). After the assembly moves: 91 µm (16:30), 68 µm (16:33), the
  latter about 3 times more than that model predicts (log 20261209 §9.2-9.3).
- 10 Dec 12:20, after the alignment (log 20261210 §6.3 (Dummy LOR); `fco_tilt_122015_fco.json`): pupil (+0.9, +4.8)
  µm per mm of FCO, j from −0.52 to −0.19 lenslet; common spot shift 0.7 µm/mm with the scan estimator, 0.08-0.18
  µm/mm with the live check. The tilt × distance model gives at most 2 sin(0.04°) / 100 mm × 10 mm ≈ 0.14 µm per mm
  of FCO (own, |e| ≤ 10 mm), about 35 times less than measured; the slide even grew after the tilt was removed (68 µm
  on 9 Dec 16:33, 128 µm on 10 Dec).
- Hypothesis tested and refuted: the pupil clipped by the camera ROI biases the flux-weighted centre (prediction:
  on the whole sensor the spot count is constant and the slide vanishes). On the whole sensor the count is 163-168 and
  the slide the same, −0.52 to −0.19 lenslet (those frames had 146.9 µs and saturated central spots, so the two
  tests are not identical).
- Not tested: a bias of the flux-weighted centre on an asymmetric Gaussian beam (its core is about 0.2 lenslet from
  its 8 % contour, §4.7); re-running the slide analysis on the stored scans with the top-hat centre would test it.
- Practical consequence: the pupil loop (tolerance 0.04 lenslet) must be re-run after a refocus of more than about
  3 mm.

### 4.7 Pupil centring on the camera with the PSM at mid-range (10 Dec)

**With the PSM at 5 V, 5 V the user turned the upstream mirror until the pupil was at the centre of the camera; at the
end the top-hat centre is (+0.03, +0.06) lenslet from the sensor centre, inside the 0.5-lenslet tolerance (C-83).**

- Before the centring (12:48): pupil 1.13 lenslet left of and 2.86 lenslet above the sensor centre (−434, −1097 µm at
  the array) with the PSM at mid-range (log 20261210 §7 (Dummy LOR)). At the end (12:50, 71 readings): flux-weighted
  offset (−0.02, +0.06) lenslet. The target, the sensor centre (2256, 2256) px, was confirmed by the user (Q-008,
  closed).
- The illumination is Gaussian (Figure 5): the median spot flux falls to 0.09 of the centre at 6-7 lenslets; there is
  no stop. The outline of the detected spots (radius 5.96 lenslet = 2.29 mm) is the detection threshold of the spot
  finder, not a physical edge (log 20261210 §7.1 (Dummy LOR)).
- **The centre depends on its definition**: on the frame of 12:50, flux-weighted (−0.02, +0.06), outline of the
  detected spots about (+0.12, −0.09) (flux-weighted minus outline = (−0.14, +0.15)), 8 %-of-brightest threshold (+0.07, +0.17), "any lit cell" at black
  level 0 (+0.61, −0.17) lenslet: up to 0.6 lenslet apart.
- With the user's top-hat definition (§3.4; Figure 6; 13:00, black level 64): (+0.03, +0.06) lenslet, 155 lenslets in
  the pupil, 65 of them at the high level (edge level 3.61, low 10.8, high 50.6 DN). With black level 160 (an earlier single frame) the centre is
  (−0.13, +0.17): the result moves by about 0.15-0.19 lenslet with the chosen offset, because the low threshold scales with
  it (log 20261210 §7.2 (Dummy LOR)). Own: 155 lenslets correspond to a disc of radius √(155/π) = 7.0 lenslets =
  2.7 mm at the array.

![Figure 5. REF WFS pupil after the mechanical centring, 10 Dec 2026 12:50, Dummy LOR, HeNe, PSM at 5 V, 5 V, Alvium Mono8 whole sensor, 74.7 µs, one frame (log 20261210 §7.1 (Dummy LOR)). Left: the detected spots on the camera (px), coloured by their flux relative to the brightest (colour bar); red circle = circle fitted to the outermost spot of each lattice row and column (radius 5.96 lenslet); green dashed circle = the circle of the first viewer (area of the spots above 10 % of the brightest, 6.08 lenslet), not an edge; green disc = flux-weighted centre, blue square = mean of the spots, red cross = centre of the outline, black cross = sensor centre (they overlap within 0.2 lenslet). Right: spot flux relative to the brightest against the distance from the outline centre (lenslet). What to see: the flux falls smoothly to about 0.1 at 6 lenslets, with no step. Conclusion: the beam is Gaussian with no stop, and its "centre" depends on the definition.](fig/pupil_illumination_20261210.png)

![Figure 6. The pupil viewer with the user's top-hat pupil, 10 Dec 2026 13:00:16, Dummy LOR, HeNe, PSM at 5 V, 5 V, Alvium Mono8 whole sensor, 74.7 µs, black level 64 (log 20261210 §7.2 (Dummy LOR)). Left: the camera frame (square-root stretch, px); yellow squares = lenslet cells of the top-hat pupil; small circles = detected spots; orange dashed circle = outline of the spots; green cross and circle = target (sensor centre) and its 0.5-lenslet tolerance; green dot = top-hat centre, red x = flux-weighted centre. Right: the offsets the user reads (top-hat +0.03, +0.06; flux-weighted −0.02, +0.06; outline +0.13, −0.10 lenslet), the levels (edge 3.61, low 10.82, high 50.6 DN), the number of cells (155, 65 at the high level) and the trail of the last offsets in lenslets (bottom); the large green numbers ("move the pupil by") are minus the top-hat offset. What to see: the top-hat centre sits on the target. Conclusion: the pupil is centred on the camera within 0.07 lenslet with the PSM at mid-range.](fig/pupil_viewer_tophat_20261210.png)

### 4.8 PSM calibration and pupil loop

**The pupil moves linearly with the PSM voltages, 0.08-0.21 lenslet per volt (calibration
`dummy_wfs/calibration/psm/20261210_1303_psm.yaml`), and the pupil loop puts the pupil on a lenslet corner within
its 0.04-lenslet tolerance in one step (C-79).**

- Calibration of 13:02 (Figure 7; scan ±1.5 V around 5 V, 5 V, 7 points per axis, FCO 8.788 mm, Z4 +3 to +8 nm
  throughout): pupil motion (−0.082, −0.178) lenslet/V with A and (−0.209, +0.060) with B, fit residual 0.010 lenslet.
  The scan of 12:23 (around A 2.852, B 7.771 V, before the mechanical centring) gave (−0.089, −0.182) and (−0.220,
  +0.058), the same within 9 %; 9 Dec 16:35: (−0.112, −0.166) and (−0.246, +0.059) (log 20261210 §6.4, §7.3 (Dummy
  LOR); log 20261209 §9.4).
- Loop results (final pupil error after one step, both components): 9 Dec 16:11 (+0.007, +0.020) from (+0.047,
  −0.168); 9 Dec 16:35 (+0.020, +0.036) from (−0.164, −0.447); 10 Dec 12:24 (−0.010, −0.006) from (+0.408, +0.097);
  10 Dec 13:03 (+0.017, +0.030) from (−0.260, −0.280). Morning routines with the loops: all steps OK, pupil error
  below 0.04 lenslet with no correction needed (9 Dec 16:13, 16:37; 10 Dec 12:24, 13:05).
- The loop of 13:03 chose the lenslet corner nearest in volts: A 3.237 V, B 4.446 V (1.8 V from mid-range; the other
  corners needed 3.7-4.9 V); these are the voltages of the default setup.
- Open-loop behaviour of the PSM (4 Dec, FCO at 0 mm, the bench before the 9 Dec moves; log 20261204 §11.7, §11.9):
  held still for 3-4 minutes, the pupil scatters by 0.002-0.006 lenslet RMS (largest peak-to-peak 0.022 lenslet, one
  run of three); after ±1 V excursions it returns within 0.02 lenslet; after the stretch of the morning routine the
  setup voltages alone land the pupil about 0.06 lenslet off in y, reproducibly (three runs), which step 5 corrects in
  one step.

![Figure 7. Pupil centre on the REF WFS lenslet grid against the PSM voltage, 10 Dec 2026 13:02, Dummy LOR, HeNe, FCO 8.79 mm, after the mechanical pupil centring with the PSM at mid-range (log 20261210 §7.3 (Dummy LOR)). Left: PSM axis A from 3.5 to 6.5 V with B at 5.000 V; right: axis B with A at 5.000 V. Blue circles = pupil centre along the lenslet index i (camera x); orange squares = along j (camera y), lenslets (integer origin arbitrary); lines = the linear fit, slopes in the legend. Each point = mean of 3 frames; the repeated points at 5 V are the returns to the centre. What to see: straight lines with residuals of 0.01 lenslet. Conclusion: the pupil moves by (−0.082, −0.178) lenslet/V with A and (−0.209, +0.060) with B.](fig/psm_calibration_20261210_1302.png)

### 4.9 HeNe warm-up and stability (10 Dec)

**After its morning switch-on the HeNe brightened by a factor 2.3 (brightest spot) between 11:49 and 12:25 and was
then stable: total
flux 2.4 % RMS over 5 minutes, trend +0.11 % per minute (C-82).**

- Brightest spot at the same camera settings (Mono12, pupil ROI, 82.465 µs): 11:49 0.31, 12:20 0.74, 12:25 0.72 of
  full scale (9 Dec 16:37: 0.51). The switch-on time was not recorded (log 20261210 §6.5 (Dummy LOR)). Warm-up is the
  likely cause but not separated: in between the user turned the FCO stage (the beam moved by about 165 px on the
  camera) and the FCO and PSM settings changed, and the brightest pixel, not the total flux, was compared.
- Monitor of 12:27-12:32 (Figure 8; 128 frames, one every 2 s): total flux RMS 2.4 %, range −4.3 / +4.0 %, trend
  +0.11 % per minute; brightest spot 0.735 of full scale on average.
- Headroom to saturation × 1.36; the setup already uses the shortest exposure of this ROI in Mono12, 82.465 µs (log
  20261204 §11.5; the 10 Dec log quotes 74.7 µs, which is the Mono8 whole-sensor minimum), so more light would need a
  neutral density filter.
- Earlier, unexplained changes of the HeNe level: × 0.18 between 14:38 and 15:23 on 4 Dec; brighter again on 9 Dec
  (most spots saturated at 15:53, then dimmed by the user) (§4.1; log 20261209 §6).
- The longer stability monitor (Z4, pupil and light over 1-2 h) was not run: the source was changed to the SLS201 lamp
  at 14:40 (log 20261210 §8 (Dummy LOR)).

![Figure 8. HeNe power on the REF WFS, 10 Dec 2026 12:26:59-12:32, Dummy LOR, HeNe switched on that morning, Alvium Mono12, pupil ROI, 82.5 µs, default setup of 12:24, 128 frames one every 2 s (log 20261210 §6.5 (Dummy LOR)). Left: total flux in the frame divided by its mean, against minutes since 12:26:59; right: brightest spot (hot pixel excluded) as a fraction of full scale. What to see: frame-to-frame scatter of about ± 4 % with no visible trend (fitted +0.11 % per minute). Conclusion: after the warm-up the laser is stable to 2.4 % RMS over 5 minutes.](fig/laser_power_20261210.png)

## 5. Open questions and limits

- **Pupil slide 0.013 lenslet per mm of FCO** with the FCO axis aligned (§4.6): cause unknown; candidates not tested
  (a beam not collimated at the collimator input, the illuminated spot set changing with the scale, a tilt of the
  incoming beam coupled to the FCO). C-81.
- **FCO axis, two estimators**: the live check gives 0.01-0.04 deg; the scan estimator on the 12:20 scan gives 0.7
  µm/mm (0.15 deg); on 9 Dec 16:33 they agreed (4.8 against 4.9 µm/mm); the difference is not explained (§4.4).
- **Lenslet distance from the curvature reads about 10 mm low** against the ruler on two days, and its changes agree with the moves only in sign (§4.5); the change of
  the estimate between 9 Dec 16:33 and 10 Dec with no reported move of the assembly is also unexplained. C-80.
- **Absolute Z4 scale**: a = 2.4 mm is a threshold radius of a Gaussian beam; with 2.7-2.82 mm the nm values would be
  27-38 % larger. The focus zero and changes of Z4 are not affected (§3.2).
- **Top-hat centre**: depends on the black level by about 0.15 lenslet, and the high threshold (25 % of the brightest)
  was chosen by the bench session, not by the user (§4.7).
- **Source change**: since 10 Dec 14:40 the SLS201 lamp feeds the bench; exposure, FCO and PSM calibrations and the
  default setup were all made with the HeNe and are to be redone; the focus zero may move with the source.
- **LO WFS** (G-034): not aligned yet.
- **No full independent review** of this report yet; a quick independent check of its claims (10 Dec, writing
  session) returned "plausible, to be verified" and its wording fixes are applied; the lenslet pitch (log 20261209 §6) and the 4 Dec calibrations (log
  20261204 §11.8) had quick independent checks ("plausible, to be verified").
- **Open questions** in `notes/open_questions.md`: Q-006 (controllers of the PSM and FCO: answered, drivers working);
  Q-007 (the reference focus: the pitch is answered, Z4 = 0 is now inside the travel; the user may close it); Q-008
  closed (pupil target = sensor centre, top-hat pupil).

## 6. State of the bench at the end of 10 Dec 2026

The state of the bench as of 10 Dec 13:05, with the HeNe (log 20261210 §7.3 (Dummy LOR)); the source was changed to the
SLS201 lamp at 14:40, after which none of the light-dependent items below has been re-measured.

| item | value | file / evidence |
|---|---|---|
| default board setup | `20261210_1303_pupil_centred_psm_midrange`: FCO 8.788 mm, PSM A 3.237 V, B 4.446 V (pupil on a lenslet corner), Alvium Mono12, ROI [528, 784, 2496, 2500], 82.465 µs, gain 0 dB, source HeNe | `dummy_wfs/config/board_setups/20261210_1303_pupil_centred_psm_midrange.yaml`, `dummy_wfs/config/lab_config.yaml` |
| FCO calibration | −168.48 nm/mm (a = 2.4 mm), Z4 = 0 at 8.788 mm, fit residual 5.4 nm | `dummy_wfs/calibration/fco/20261210_1223_fco.yaml` |
| PSM calibration | (−0.082, −0.178) lenslet/V with A, (−0.209, +0.060) with B, around 5 V, 5 V; residual 0.010 lenslet | `dummy_wfs/calibration/psm/20261210_1303_psm.yaml` |
| lenslet pitch | 383.9 ± 1.9 µm (nominal 384 µm = 140.15 px) | §4.2, C-76 |
| FCO axis tilt | below 0.04 deg (spot shift 0.08-0.18 µm/mm) | §4.4, C-78 |
| pupil | centred on the sensor centre within 0.07 lenslet (top hat) with the PSM at 5 V, 5 V | §4.7, C-83 |
| lenslet distance e | +4.3 ± 2 mm by the ruler (design +2.1 mm); the curvature estimate is relative only | §4.5, C-80 |
| morning routine | `--align`, all steps OK at 13:05 (brightest spot 0.784 of full scale, Z4 +3 nm, pupil error (+0.016, +0.026) lenslet) | log 20261210 §7.3 (Dummy LOR) |
| source | SLS201 lamp since 14:40 (HeNe before); setup and calibrations to redo | log 20261210 §8 (Dummy LOR) |
| superseded setups | `20261204_1434_initial`, `_1439_hene_min_exposure`, `_1530_hene_mono12_roi`, `_1554_pupil_centred_fco_min_z4` (4 Dec); `20261209_1611_fco_z4_zero_pupil_centred`, `_1635_refwfs_at_focal_plane` (9 Dec); `20261210_1224_fco_axis_aligned` | `dummy_wfs/config/board_setups/` |
| superseded calibrations | FCO `20261204_1552`, `_1557`, `20261209_1505`, `_1609`, `_1634`; PSM `20261204_1552`, `_1557`, `_1615`, `20261209_1611`, `_1635`, `20261210_1224` | `dummy_wfs/calibration/` (files are never edited; each new one names the one it supersedes) |

## 7. Sources

- Logs: `logs/20261204_session.md` §7-11; `logs/20261209_session.md` §1-9 and §10 (Dummy LOR); `logs/20261210_session.md`
  §5-8 (Dummy LOR) only.
- 4 Dec: `data/20261204/dummy_exposure/`, `data/20261204/dummy_light_check/` (light, Mono12 setup);
  `data/20261204/dummy_calib/` (`calib_scan.py`, `fit_calib.py`, `centre_pupil.py`, `psm_stability.py`, scans
  `154744_fco/`, `154931_fco/`, `155025_psm/`, `161445_psm/`, stability runs; Figure 1 `dummy_overview.png`);
  morning routine `data/20261204/20261204_161833_dummy_morning/`.
- 9 Dec, lenslet pitch from stored frames: `data/20261209/lenslet_pitch/` (`otf_cutoff.py`, `robustness.py`,
  `pitch_estimate.py` and their json / png).
- 9 Dec, FCO calibration with the corrected slope and later ones: `data/20261209/fco_calib/` (`write_fco_calib.py`,
  `write_fco_calib_1607.py`, `write_fco_calib_1633.py`, `fco_calib*.json`).
- 9 Dec, scans after the moves: `data/20261209/fco_shear_check/` (`calib_scan.py`, `analyse_scan.py`,
  `collimator_check.py`, `fco_tilt.py`, `fit_calib.py`, `pupil_walk.py`, `dec4_consistency.py`; scans `155320_fco/`,
  `160730_fco/`, `163025_fco/`, `163331_fco/`, `161006_psm/`, `163459_psm/`; Figure 2 `analyse_scan_160730_fco.png`);
  loops `data/20261209/20261209_161113_align_loops/`, `data/20261209/20261209_163549_align_loops/`; morning routine
  `data/20261209/20261209_163603_dummy_morning/`; FCO axis baseline `data/20261209/20261209_164436_fco_axis_check/`.
- 10 Dec: FCO axis `data/20261210/20261210_114926_fco_axis_check/`, `data/20261210/20261210_115214_fco_axis_check/`
  (Figure 4 `fco_axis_plot.png`); recalibration `data/20261210/fco_recal/` (same scripts as 9 Dec; scans `122015_fco/`,
  `122142_fco/`, `122352_psm/`, `130224_psm/`; `fco_calib.json`, `fco_tilt_122015_fco.json`,
  `collimator_check_*.json`; Figures 3 and 7); loops `data/20261210/20261210_122437_align_loops/`,
  `data/20261210/20261210_130316_align_loops/`; morning routine `data/20261210/20261210_130342_dummy_morning/`;
  laser `data/20261210/laser_power/` (Figure 8); pupil `data/20261210/pupil_check/` (`pupil_edge.py`,
  `pupil_threshold.py`, `black_level_probe.py`; Figure 5), viewer runs `data/20261210/20261210_124754_pupil_viewer/`,
  `data/20261210/20261210_130012_pupil_viewer/` (Figure 6).
- Code: `lor_mait/dummy_wfs/` (`shs.py`, `loops.py`, `stages.py`, `board_setup.py`, `alvium.py`), tools
  `dummy_wfs/scripts/` (`morning_routine.py`, `align_loops.py`, `fco_axis_check.py`, `fco_axis_plot.py`,
  `pupil_viewer.py`); tests `tests/test_dummy_morning.py`, `tests/test_dummy_loops.py`.
- Calibrations and setups: `dummy_wfs/calibration/`, `dummy_wfs/config/board_setups/`, `dummy_wfs/config/lab_config.yaml`
  (history copies in `dummy_wfs/config/history/`).

## Appendix A. Superseded values and corrections

Values that no longer hold, and the corrections written in the logs (rule: a wrong statement is corrected in the
open, never deleted).

| date of the statement | statement | what replaced it | where |
|---|---|---|---|
| 4 Dec 15:50 | FCO slope −0.4071 px/mm = −179 nm/mm, Z4 = 0 at −9.0 mm (one line through two scans) | corrected 9 Dec 15:30: −0.378 ± 0.003 px/mm = −167 nm/mm, zero −9.4 / −11.1 mm; the single line was tilted by the 0.6 px offset between the two scans; calibration `20261209_1505_fco.yaml` | log 20261204 §11.3, log 20261209 §3.2, §4 |
| 4 Dec 16:12 | the design check of the FCO slope agrees within 8 % | with the corrected slope it agrees within 0.3 % | log 20261204 §11.8, correction of 9 Dec |
| 4 Dec, 9 Dec 14:02 | Z4 = 0 is outside the FCO travel (about −9 mm); the best focus is FCO 0 mm | 9 Dec 14:20: holds only for a pitch of 374 µm or more; 9 Dec 15:58: the source and the FCO mount had been moved since 4 Dec; afterwards Z4 = 0 at 7.8-7.9 mm, inside the travel | log 20261209 §1, §2, §5.4, §6 |
| 9 Dec 15:30 | lenslet pitch 379 (+10 / −6) µm from the stored 4 Dec frames (spot diffraction plus design lengths) | superseded by the direct measurement 383.9 ± 1.9 µm (shear plate, 9 Dec 16:13) | log 20261209 §3.3, §6, §7.1 |
| 9 Dec 14:20 | sensitivity 0.90 mm of FCO per µm of pitch | 0.97 mm/µm with the corrected slope | log 20261209 §2 |
| 9 Dec 16:12 | pupil slide 0.8 lenslet (300 µm) over the travel, 0.03 lenslet per mm | corrected 16:30: that was the pixel centroid, which includes the common spot shift; on the lenslets 0.44 lenslet (169 µm), 0.017 lenslet per mm | log 20261209 §7.5, §8 |
| 9 Dec 16:25 | the pupil slide comes from the FCO axis tilt times the lenslet distance | explains 16:07; after the axis alignment (10 Dec) a slide of 0.013 lenslet per mm remains: incomplete, open | log 20261209 §8, log 20261210 §6.3 (Dummy LOR) |
| 9 Dec 16:37 | lenslets 2.1 ± 0.2 mm in front of the collimator focal plane | relative only: the curvature estimate reads about 10 mm low; ruler (10 Dec) 4.3 ± 2 mm behind | log 20261209 §9.3, log 20261210 §8 (Dummy LOR) |
| 10 Dec 12:23 | 262 saturated pixels outside the ROI in the whole-sensor scan | corrected 12:30: the whole sensor read back 146.9 µs instead of 82.465 µs, so those were the central spots, saturated | log 20261210 §6.2 (Dummy LOR) |
| 10 Dec 12:5x | the dashed circle of the pupil viewer is the pupil edge | it is the area of the brighter spots; the beam is Gaussian with no edge; the viewer now draws the outline and the top-hat pupil | log 20261210 §7.1 (Dummy LOR) |

Smaller code corrections of 4 Dec (spot finder counting a clipped plateau as many spots, saturation warning threshold,
full scale of Mono12, hot pixel taken as a spot, routine tests pinned to an old setup, "creep" after a PSM excursion
not confirmed) are recorded in log 20261204 §7, §10 and §11; they do not affect any number of this report.
