# Review of 9 Nov 2026: scope `reports/output_fnumber/output_fnumber.md` (status 8 Nov), why the F/# result is not conclusive

Reviewer: independent session (REVIEW), repository at commit **e6d78fa** (the report is unchanged in the working copy).
Question put by the user: the results are not conclusive; is that an error of method, or is the measurement limited by
the instruments? Propose improvements.

Checked: the whole report; `data/20261106/fnum/` (`fn_scan.py`, `fn_scan_fit.py`, `fresnel_fit.py`, the two scan
folders with their FITS frames and shutter darks); `data/20261107/fnum_triage/` and `fnum_checks/` (scripts, `.out`,
`.json`); `data/20261106/pupil/` (`pupil_quality.py`, its JSON, the raw SHS frames); claims C-04, C-50, C-51, C-56,
C-61, C-62, C-63 and actions A-7, A-35, A-36, A-37. Own recomputation on stored data:
`review/checks/check_20261109_fnumber.py` -> `check_20261109_fnumber_stdout.txt` / `_results.json`, and
`review/checks/check_20261109_edge_azimuth.py` -> `_stdout.txt` / `.png`.

Not checked: the Fresnel fits were not re-run (stored JSON used); sections 2, 5 and 6 (model, bench vs model, mask
sizing) only where they use the numbers discussed here; the depth-of-focus fit of 30 Oct; OpticStudio; no instrument.
The stage specification in R-06 comes from a web search of the Thorlabs catalogue, not from a document in
`references/`.

Terms used below. *Marginal ray*: the ray through the rim of the pupil stop; the report's F/# is 1 / (2 tan of its
angle). *Fresnel number N*: N = z / (4 F² λ) at a distance z from focus; the edge of the beam on the camera is blurred
by diffraction over a fraction of about 1 / sqrt(N) of the beam radius. *50 % edge*: the radius where the image falls
to half of the level just inside the edge. *Rim fit*: the fit of `shs_rim.py`, which models every lenslet of the SHS as
a sharp-edged disc integrated over the lenslet and returns the radius of the rim. *Encircled-energy radius r_p*: the
radius that contains the fraction p of the light of an image.

## Summary

- Findings: **11** (critical 0, major 7, minor 3, note 1).
- **Answer to the question: both, and they are of the same size (about 1 % each).**
  - *The statistics are not the limit.* Radii that need no model are straight lines along the cone to 0.5-1 µm on
    radii of 0.3-1.3 mm, and their slopes agree between the two halves of a scan to 0.1-0.8 %
    (`exposure_check.out`; own check D). The bench repeats far better than the ±2 % quoted.
  - *Errors of method, fixable on stored data.* (1) Every SHS F/# since 22 Oct uses a wrong pixels-per-lenslet
    conversion and is 1.0 % too slow (R-01). (2) "F/17.2 ± 0.35" is the Fresnel value restated 20 times, it leaves
    out the largest known term, and its centre is pulled up by the weakest inputs (R-02). (3) The laser-diode scan is
    corrected with a pupil profile that does not describe the beam during the scan (R-03).
  - *Limits of the set-up.* (4) The camera can only reach 44 mm from focus, where N is 7-60: the edge is spread over
    13-27 % of the radius, so finding the rim to 0.5 % means knowing a diffraction model and the pupil illumination to
    about a tenth of their effect (R-05). (5) No absolute scale is verified: the stage is specified to about 0.6 %
    only, the SHS collimator to 1 %, and no beam of known F/# was ever measured (R-06, R-07).
- Most important:
  1. **R-01**: with the measured lenslet pitch the SHS reads F/17.27 (lamp), not 17.45; the rim fit already stored
     gives **F/17.13 (lamp) and 17.14 (diode)** as a marginal-ray value on the SHS scale. The "SHS is 1.5-1.6 % slower
     than the Fresnel fit" of C-04 becomes 0.5 %: the two independent scales agree.
  2. **R-02 / R-04**: on the lamp scan alone, which is the clean data set, the estimators that survive scrutiny lie
     between 16.9 and 17.2 (own reading: about 17.1). The data do not support 17.4; they still do not exclude the
     target 16.89 (1.2 % below).
  3. **R-05 / R-07**: more analysis of the same two scans will not get below about ±1 %. Two short bench
     measurements with different physics would: the defocus rate on the SHS and a two-hole (Hartmann) mask (section
     "Proposed improvements", P2 and P3).

## Findings

### R-20261109-01 [major] All SHS F/# values use a wrong lenslet pitch in pixels: 1.0 % too slow

- Target: C-04, C-10, C-51 / report 1 (table and bullets), 3.1, 4.1-4.3, 4.6, 4.7, 4.8.1, 5 /
  `data/20261106/pupil/pupil_quality.py:36`, `data/20261026/shs_fnumber_raw.py:33`,
  `data/20261029/shs_mask/shs_fnumber_raw.py:33`, `data/20261022/shs_raw_frame.py:32`,
  `data/20261023/shs_pupil_edge_check.py:24`, `data/20261109/pupil/pupil_quality.py:36`
- Finding: these scripts turn the pupil diameter from pixels to lenslets with `pitch = img.shape[1] / 137`
  = 3008 / 137 = **21.956 px**. The sensor is 3008 px of 3.45 µm = 10.38 mm = 138.4 lenslets of 75 µm, so the pitch
  is 75 / 3.45 = **21.739 px** (`lab/shs_golden/golden.yaml`: `dCCDPixelXOriginal: 3.45`, `dMLPitchXOriginal: 0.075`,
  and its comment "pitch 21.7 px"). The spot lattice fitted on the same raw frames by `shs_rim.py` gives 21.728 px
  (lamp) and 21.735 px (diode). The diameter in lenslets is therefore 1.03-1.05 % too small and F = 50 mm / D is
  1.03-1.05 % too large. `shs_rim.py` starts from the same guess but fits the lattice, so its radius is right.
- Evidence (own check A, B): assumed / fitted = 1.0105 (lamp), 1.0102 (diode).

  | SHS value in the report | report | with the fitted pitch |
  |---|---:|---:|
  | 6 Nov, lamp, 50 % edge | 17.45 | **17.27** |
  | 6 Nov, laser diode, 50 % edge | 17.53 | **17.35** |
  | 29 Oct 15:30 / 28 Oct | 17.45 / 17.58 | 17.27 / 17.40 |
  | 26 Oct, 23 mm ring, sharpest pupil | 16.06 | 15.90 |
  | 22 Oct, 19.3 mm mask | 14.42 | 14.27 |
  | SHS / Fresnel, 6 Nov lamp | 1.016 | **1.006** |
  | SHS / Fresnel, 26 Oct ring | 1.015 | **1.005** |
  | 6 Nov, rim fit (`shs_rim.json`, R = 19.460 ± 0.004 and 19.442 ± 0.002 lenslets) | not used | **17.13 / 17.14** |

  The remaining 0.8 % (lamp) and 1.2 % (diode) between the 50 % edge and the rim fit on the same frames is what the
  report's own simulation predicts for the 50 % edge on the pupil image (0.4 % and 1.3 %, 4.8.2).
- Status of the check: **not reproduced** (17.27, not 17.45; the script lines are as quoted).
- Suggested action: one function for the lattice pitch (fitted, or 75 / 3.45), used by every SHS pupil script, with a
  test; recompute the SHS rows of the tables; rewrite C-04 ("1.5 % slower than Fresnel" does not hold) and the
  sentence of section 5 "the SHS measures an even slower beam". Quote the rim-fit radius as the SHS marginal-ray
  value. The +7.4 % and +10.3 % bench / model gaps of 22 and 26 Oct become about +6.3 % and +9.2 %. The model target
  "39.5 lenslets" is not affected.
- **Answer** (10 Nov 2026, uncommitted): accepted, fixed in report 1, 3.1, 4.1-4.8, 5 and in C-04, C-10, C-51. Repeated independently before using it (log 20261110 §4): the lenslet pitch measured by Fourier analysis of the 6 Nov raw frames (5th harmonic of the spot lattice, x and y) is 21.728 ± 0.005 px for the lamp and 21.731 ± 0.001 px for the diode, against 21.956 px in the scripts. The recomputed 6 Nov SHS values are: 50 % edge 17.27 (lamp) and 17.35 (diode); rim fit 17.13 and 17.14 (`data/20261110/p1_pitch/shs_fnumber_recompute.py`). The rim-fit radius is now the SHS marginal-ray value (user decision, 10 Nov). The older days are rescaled by the same factor, 0.9896, and labelled as not re-measured. The shared pitch function and its test are not written yet: action for a session with the bench off. Note: frames taken with a curved wavefront (DM at zero, 10 Nov) give a spot spacing of 21.62 px, so the pitch must be fitted on the frame used, or taken from flat-wavefront frames.

### R-20261109-02 [major] "F/17.2 ± 0.35" is not an independent combination; its centre and its band are both fragile

- Target: C-62 / report 1 (last table row, 7-8 Nov bullet, decision), 4.8.5, 6.3 (8 Nov update), 7
- Finding, three points.
  1. *The 20 values are one number.* Each estimator is divided by its simulated bias b = (simulated estimator) /
     17.17, and the simulation is judged by how well it reproduces the bench ratio of that estimator to the Fresnel
     fit. Algebraically, corrected = F_Fresnel(bench) × (bench ratio / simulated ratio) / b_Fresnel: every value is
     the bench Fresnel F/# times a measure of how well the simulation matches (own check G: 16.97, 17.49, 17.14, 17.17
     reproduce the table). The mean of 17.18 says "Fresnel gave 17.17"; the spread says "the simulation matches the
     bench to ±2 %". Neither is a measurement of the F/# by five methods. The report says this in part (4.8.2 limits,
     4.8.5); the summary and C-62 present it as a best value from five estimators.
  2. *The largest known term is left out.* The Fresnel F/# of the diode scan is 17.63 in 16-35 mm and 16.30 in
     36-50 mm (8 %), of the lamp scan 17.37 and 17.04 (2 %) (`exposure_check.out`). A band that excludes this is not
     the uncertainty of a value built on those fits. The report lists it under "not included" (4.8.5), which does not
     make ±0.35 an uncertainty.
  3. *The centre is pulled up.* The values above 17.3 are the Fresnel values after the soft-rim correction
     (b = 0.992) and the lamp "moments × median k" (17.49-17.57). The second is a product of two biased quantities
     (k is the median of the 50 % diameter over σ) and is the estimator the simulation reproduces worst (1.082 bench
     against 1.066). The soft-rim correction rests on reading the SHS rim width as softness, see R-08. Without these
     two the values lie between 16.8 and 17.2.
- Evidence: `rim_sensitivity.out`; own check G; R-04 for the alternative reading.
- Status of the check: arithmetic **reproduced** (mean 17.184, sd 0.184, range 16.80-17.57); interpretation
  **suspicious** (reasons above).
- Suggested action: do not quote a single "best value ± band" from this combination. Give per source the estimators
  that pass a stated criterion (straight along the scan; reproduced by the simulation within 0.5 %; no per-image free
  blur), their range, and the systematic terms separately (R-05, R-06). Status of C-62: PARTIAL at most.
- **Answer** (10 Nov 2026, uncommitted): accepted. C-62 is superseded by a lamp-only table, with the absolute scale each estimate depends on, and the report says in plain words that the 20 values were one number. Decision kept: "no new cut".

### R-20261109-03 [major] The laser-diode scan is corrected with a pupil profile that does not fit the beam during the scan

- Target: C-61, C-62 / report 4.8.2 (step 1), 4.8.5 / `data/20261107/fnum_triage/cone_sim.py:45-60`
- Finding: every estimator that does not locate the rim (second moments, encircled energy, 50 % edge after
  correction) needs the pupil intensity profile to turn its slope into the marginal ray. For the diode the profile
  comes from SHS frames taken at 16:54 with the wheel in position 1 and the DM on the Fizeau flat; the scan ran at
  17:49 with the wheel in position 2 and the DM on the SHS flat, and the diode flux drifts by up to ×1.6 in 30 min
  (bench recap, log 20261106 §14). For the lamp the SHS frames (13:01) and the scan (13:02) are simultaneous and on
  the same flat.
- Evidence (own checks D, E). Own simulation first: with the pupil profile known, the encircled-energy radii at
  p = 0.3, 0.5, 0.7 follow the marginal ray within 0.1-0.3 % for both profiles (they lie well inside the edge, so
  diffraction does not move them). On the bench frames, F = F_p × t_p with t_p from the SHS profile (rim placed at
  1.008 times the SHS 50 % radius, the rim-fit radius of the lamp; total flux inside 1.6 times the 50 % radius):

  | | p = 0.3 | 0.5 | 0.7 | second moment | Fresnel, far half / global |
  |---|---:|---:|---:|---:|---:|
  | lamp | 16.93 | 17.09 | 17.07 | 17.04 | 17.04 / 17.17 |
  | laser diode | 16.48 | 16.52 | 16.71 | 16.64 | 16.30 / 17.16 |

  The same cone, measured with the same camera and stage five hours apart, comes out 2.5 % faster with the diode
  with every profile-based estimator, and the diode values drift with p by 1.4 % (lamp 0.9 %). The cone did not
  change (same mask; the Fresnel global values agree to 0.1 %), so the diode profile used is wrong by an amount worth
  about 2.5 % in F: the beam during the scan was less concentrated towards the centre than the SHS profile of 16:54.
  The report's own numbers show the same thing: moments × simulated k give 17.13 (lamp) and 16.80 (diode).
- Two further weaknesses of the profile, for both sources: it is the azimuthal **median**, while moments and
  energies integrate the mean (the pupil has a dark cross, an 8-11 % first harmonic and, with the diode, dark
  lenslets); and the outer 10 % of the radius, which carries about a quarter of the second moment, is a straight-line
  extrapolation.
- Status of the check: **reproduced** that the offsets have the simulated pattern; **not reproduced** that the
  diode corrections are good to 0.5 % (4.8.2 "within 0.5 % for the diode" compares ratios to the Fresnel fit, which
  is itself unstable on that scan).
- Suggested action: treat the diode scan as a test of the method, not as a second measurement of the F/#. For any
  profile-based estimator take SHS pupil frames immediately before and after the scan, same source state, same DM
  flat; use the azimuthal mean; or take the profile from the far-from-focus camera images themselves.
- **Answer** (10 Nov 2026, uncommitted): accepted. The report states that the diode pupil profile (16:54, wheel 1, Fizeau flat) does not describe the beam of the 17:49 scan (wheel 2, SHS flat, flux drift up to ×1.6 in 30 min). The diode scan is now a test of the method, not a second F/# value. C-61 "within 0.5 % for the diode" is marked as not supported. Pupil frames right before and after any future scan: protocol P6.

### R-20261109-04 [major] On the clean data the evidence sits at 16.9-17.2, not at 17.2 ± 0.35; 17.4 is not supported

- Target: C-62 / report 1 (decision), 4.8.5 ("the 17.4 of the membrane calibration lies inside it too"), 6.3
- Finding: with R-01 to R-03 applied, the values for the current mask that do not share one fit are (own
  computations on stored data, labelled as such; marginal-ray F/#):

  | estimate | F/# | absolute scale it depends on |
  |---|---:|---|
  | lamp scan, encircled-energy radii p = 0.3-0.7 with the simultaneous SHS profile | 16.93-17.09 | stage, pixel, profile |
  | lamp scan, second moment with the same profile (own; report: 17.13-17.22) | 17.04 | stage, pixel, profile |
  | lamp scan, Fresnel fit, far half 36-50 mm (N = 35-60) / whole scan | 17.04 / 17.17 | stage, pixel, edge model |
  | SHS rim fit, lamp / diode | 17.13 / 17.14 | collimator focal length (nominal 50 mm, ±1 %), lenslet pitch |
  | depth of focus, HeNe, 30 Oct (report 4.6) | 16.7-17.2 | stage, λ, apodisation model |
  | PSF scale, HeNe, 30 Oct | 16.85 | pixel, λ |

  Two instruments that share no scale (camera on the stage; SHS behind the collimator) agree within 0.5 %. Own
  reading: **about F/17.1, with the estimators spread over ±0.7 %** and the scale terms of R-06 on top (stage up to
  0.6 %, collimator 1 %). This is 1.2 % above the target 16.89 and 1.7 % below 17.4.
- Why it matters for the decision: the report keeps "no new cut" because 16.89 and 17.4 both lie in the band. On
  this reading the larger mask (20.8 × 23.4 mm, sized for the case F ≈ 17.4) is the less likely need; whether the
  present mask is at 16.9 or at 17.1 remains open at about one standard deviation.
- Status of the check: own computation; **not a result** until the writing session repeats it and the scales are
  verified.
- Suggested action: replace the last row of the table of section 1 by the lamp-only values with their dependencies;
  keep "no new cut".
- **Answer** (10 Nov 2026, uncommitted): partly accepted. The last row of the table of section 1 is replaced by lamp-only values, but only with numbers that our own outputs reproduce (Fresnel global / far half, SHS rim fit, the HeNe values of 30 Oct). The reviewer's encircled-energy radii (16.93-17.09) are listed as "reviewer's computation, not yet repeated" until the writing session adds them (P1, second part). "About F/17.1" is not adopted as a result. P2 was attempted on 10 Nov but not measured (the DM did not act, log 20261110 §3).

### R-20261109-05 [major] The cone scan works at Fresnel numbers 7-60: this, not noise, limits every edge-based estimator

- Target: report 3.3, 3.4, 3.9, 4.8 / C-01, C-61
- Finding: the stage reaches 44 mm from focus, where the beam radius is 1.3 mm and N = 60; at 10 mm N = 13. The
  edge is spread by diffraction over about 13 % of the radius at the far end and 27 % at the near end. Every
  estimator that looks at the edge is therefore biased by 2-8 % (the report measures this), and to reach 0.5 % the
  bias must be predicted to a tenth of itself, with a pupil illumination that is itself known to a few percent only
  (R-03). The window dependence of the Fresnel fit, the per-image blur that trades against the radius, and the
  disagreement between the two halves of a scan are all consequences: near focus the data hardly constrain the model.
  This is a limit of the geometry of the measurement, and it is stated nowhere as the reason.
- Evidence: N from the report's own formula; own check C: the simplest physical law for the 50 % radius, a straight
  cone minus an offset growing as sqrt(z), fits the bench radii to 0.8 µm but returns F/15.0-16.7 on the *simulated*
  scans of known F/17.17, depending on the range fitted. A three-parameter law is already not identifiable over
  10-44 mm. (Negative result: this law is not proposed as an estimator.)
- Status of the check: **reproduced** (the biases); the identifiability test is own.
- Suggested action: say it in 3.4 and 4.8; weight the far half of the scans; move the measurement to larger N (P5)
  or to quantities that do not use the edge (P2, P3).
- **Answer** (10 Nov 2026, uncommitted): accepted. Sections 3.4 and 4.8 name the limit (Fresnel number 7-60 at the reachable distances). Tests that do not use the edge: P2 was attempted on 10 Nov (DM not acting, to be repeated), P3 is still to do.

### R-20261109-06 [major] No absolute scale is verified: the stage is "< 0.1 %" in the budget, the catalogue allows about 0.6 %

- Target: report 3.4 (uncertainty budget: "stage scale (encoder, < 0.1 %)"), 4.8.3 (stage read-back) / C-01, C-62
- Finding: the MTS50-Z8 has a rotary encoder on the motor, not a linear scale on the carriage. The read-back equals
  the command to 0.2 µm because both are motor counts; it says nothing about where the carriage is. The Thorlabs
  catalogue gives an absolute on-axis accuracy of 290 µm over the 50 mm travel and a maximum percentage accuracy of
  about 0.6-0.7 % (lead-screw pitch error; web search of the Thorlabs catalogue, to be confirmed on the data sheet of
  this unit). A scale error of the stage is a scale error of every cone-scan and depth-of-focus F/# (for the depth of
  focus, half of it). It is common to all estimators and to both sources, so no comparison between them reveals it.
  The SHS collimator is ±1 % (nominal 50 mm, never measured). The agreement of the two branches within 0.5 % after
  R-01 argues that neither is far off, but the comparison goes through two different edge definitions.
- Status of the check: **cannot check** on stored data.
- Suggested action: put 0.6 % for the stage in the budget until measured; measure the stage travel once against a
  calliper or gauge blocks over 40 mm (0.02 mm is 0.05 %); P2 removes the collimator term.
- **Answer** (10 Nov 2026, uncommitted): accepted. The stage enters the budget at 0.6 % (catalogue). First interferometer check, 10 Nov (log 20261110 §2, P8): 34 steps of 1 mm between 30 and 49 mm read on average 0.79 % short of the encoder, with 0.5 % single-step scatter. That scatter is set by a weak interferometer signal, so it is not a calibration: the user will make the interferometer set-up robust and the measurement will be repeated. Nothing is written into `lab_config.yaml` yet.

### R-20261109-07 [major, carried over] The method has still not seen a beam of known F/# (A-7, open since 30 Oct)

- Target: A-7 / report 3.4 ("not validated on a system of known F/#"), 3.8 (known case)
- Finding: the simulation of 4.8.2 validates the analysis code against its own diffraction model. It cannot test
  what the model leaves out (the report lists aberrations, near field, source size). The "known case" of the depth
  of focus (23 mm ring, 15.82) is known only through the Fresnel fit. Three weeks of analysis rest on no absolute
  reference; one would end the argument in an afternoon.
- Suggested action: P3 or P4 below, before more analysis of the 6 Nov scans.
- **Answer** (10 Nov 2026, uncommitted): accepted. A-7 stays open; P2, attempted on 10 Nov (DM not acting), will be the first measurement with no edge or illumination model. P3 is the validation on a known geometry.

### R-20261109-08 [minor] The outline of the beam is not an ellipse at the 1 % level; this is read as "blur" and as "rim width"

- Target: C-63 / report 4.8.4, 3.4 (equivalent elliptical radius), 6.1 item 4
- Finding: the aperture left by two passes through an elliptical mask shifted by L = 1.93 mm is the overlap of two
  ellipses, a lens shape with two corners. For 20.2 × 22.8 mm (V × H) its radius differs from the ellipse through
  its H and V extremes by up to −2.0 % (rms 0.7 %), and its area-equivalent radius is 1.1 % smaller (own geometry,
  check F; 6.1 calls this "second-order, < 0.3 %"). On the lamp images at 40, 45 and 50 mm the 50 % edge radius
  against azimuth, after removing centring and ellipticity, varies by 1.1-1.3 % rms with the same pattern at the
  three distances (check `edge_azimuth`); the pattern is not clearly the predicted lens shape, so its origin is open
  (mask outline as cut, illumination near the rim). Consequences: (a) an azimuthal average smears the edge by about
  1 % of the radius, growing with the distance from focus like the "blur" the Fresnel fit asks for (lamp: 1.9 % of
  R_g beyond 30 mm); (b) the SHS rim width s = 0.006-0.007 R, fitted with an elliptical radius, may be outline rather
  than softness, in which case the soft-rim correction b = 0.992 of 4.8.4 should not be applied; (c) "the
  marginal-ray F/#" of a non-elliptical aperture needs a definition (area-equivalent, or per axis) when the
  requirement is ±1 %.
- Status of the check: outline variation **reproduced on three images**; cause **suspicious**, not identified.
- Suggested action: plot the 180 edge points of `pupil_quality.py` and of the far cone images against azimuth; fit
  sectors of 30° separately in any forward model; state the definition (area-equivalent) in the conventions.
- **Answer** (10 Nov 2026, uncommitted): accepted as an open point. The soft-rim correction b = 0.992 is no longer applied in the lamp table (R-02). The 30° sector fit and the area-equivalent definition are actions for the forward-model session (A-35).

### R-20261109-09 [minor] Fresnel fit: the Fresnel number is computed from the wrong radius, and the blur is free per image

- Target: `data/20261106/fnum/fresnel_fit.py:100-106` / report 3.4 step 3
- Finding: the docstring of `fit_one` says N is fixed at the 50 % radius because "R_g differs by ~1 %". On these
  scans R_g / R50 is 1.04-1.13 (report 4.7), so N is 4-13 % too small, most near focus. The model edge is then too
  wide in units of the radius, and the fit compensates with radius, tilt and blur, differently along the scan. The
  simulation runs the same code, so the average effect is inside b = 0.997; the position dependence is not shown to
  be. The five parameters per image (radius, scale, background, edge tilt, blur) on a smooth monotonic edge are
  close to degenerate; the report reaches the same conclusion (4.8.3) but still quotes the free-blur value.
- Status of the check: code as quoted; size of the effect **cannot check** without a refit.
- Suggested action: iterate N with R_g; one source size and one pupil profile for the whole scan (A-35 does this);
  until then prefer the fixed or proportional-blur variants and the far half.
- **Answer** (10 Nov 2026, uncommitted): accepted. To be done in A-35 (N from R_g, one source size and one profile per scan); until then the report prefers the far half and the fixed-blur variants.

### R-20261109-10 [minor] "The second moment grows exactly linearly" holds only with a stated truncation

- Target: report 3.9 (table), 4.8.6 item 1
- Finding: for a pupil with a sharp rim the intensity tails fall as 1/r³ and the second moment does not converge;
  what is measured depends on where the integration stops. On the bench frames (own check D) the slope of σ changes
  by 1.1 % (lamp) and 1.0 % (diode) between an integration limit of 1.2 and 2.2 times the 50 % radius without
  threshold, and by 0.4-1.1 % between no threshold and the 2 % threshold of `fn_scan.py` at limits up to 1.7 (1.7 %
  and 2.0 % over all the combinations tried). The linearity is excellent for each choice (0.5-0.8 µm rms). The factor k must therefore be computed with exactly the truncation of the bench
  and with the stray-light halo of the bench (0.4-1.3 % of the level, `exposure_check.out`), which the simulation
  does not contain. Encircled-energy radii at p ≤ 0.7 do not have this problem (their dependence on the limit is
  0.2 % between 1.3 and 2.0 times the 50 % radius, check D).
- Status of the check: **reproduced** (linearity), **not reproduced** ("exact").
- Suggested action: reword; prefer encircled-energy radii at p = 0.3-0.7 as the profile-based cross-check.
- **Answer** (10 Nov 2026, uncommitted): accepted. The wording "exactly linear" is changed to "linear for a given truncation"; encircled-energy radii are preferred as the profile-based check.

### R-20261109-11 [note] Smaller points

- The scale registration of far-from-focus images (4.8.6 item 3, A-35) gives the focus position and the
  straightness of the cone, not the F/#: a scale factor between two images carries no absolute angle. It needs a
  feature of known size in the pupil, which is P3.
- The diode wavelength is "632 nm (user)". The Fresnel fit hardly depends on it (17.16-17.20 for 0.63-0.68 µm), but
  a depth-of-focus or cut-off measurement with the diode would scale with λ: use the HeNe for those.
- The table of section 1 lists SHS-scale and marginal-ray values in one column; after R-01 the SHS rows should give
  the rim-fit value next to the 50 % edge.
- **Answer** (10 Nov 2026, uncommitted): accepted. Item 1: wording changed in 4.8.6. Item 2: noted (the depth-of-focus measurements stay with the HeNe). Item 3: the table of section 1 now shows the rim-fit value next to the 50 % edge.

## Proposed improvements

Ordered by what they buy per hour. The aim is ±0.5 % on the marginal-ray F/#: the question is whether the mask is at
16.89 or 1-2 % slower, so ±2 % cannot answer it and ±1 % barely can.

**P1. Offline, stored data (half a day, WRITING).** Fix the lenslet pitch (R-01) and recompute the SHS tables; quote
the rim-fit radius as the SHS marginal-ray value. Replace C-62 by the lamp-only table of R-04. Add encircled-energy
radii at p = 0.3, 0.5, 0.7 to the estimators and use the azimuthal mean profile. This already brings the
lamp-based estimates within ±0.7 % of each other.

**P2. Defocus rate on the SHS (bench, about one hour; no new part).** Physics: moving the focus by Δz along the
beam adds a defocus a4 = Δz / (16 √3 F²) (Noll, RMS wavefront, normalised on the rim radius): the law of report
3.8, but read as a wavefront by the SHS instead of being inferred from the shape of the spot. The apodisation, which
is the 3-6 % systematic of the depth-of-focus fit, does not enter, and neither do the collimator focal length nor the
camera pixel. Numbers: 126.5 nm per mm at F/16.89 and 122.0 nm per mm at F/17.20; the rate goes as 1/F², so the
1.8 % in question is a 3.7 % difference in the rate.
- Variant a: the SHS with its collimator on an axial micrometer or on the MTS50, ±2 mm in 0.5 mm steps, a4 at each
  step. Depends on the stage or micrometer scale and on the SHS wavefront scale.
- Variant b: nothing moves. The DM applies defocus steps (for example ±150 and ±300 nm RMS of wavefront); at each
  step the SHS gives the a4 actually applied and the GC1350 on the stage finds the best focus. Then
  F = sqrt(Δz / (16 √3 Δa4)), from the slope of best focus against a4. 300 nm moves the focus by 2.4 mm; a focus
  position good to 20 µm and an a4 good to 1 % give about 0.5 % on F.
- To write in the plan before the run: the expected slope for 16.89 and for 17.2; a4 rescaled from the SHSWorks
  pupil radius to the rim-fit radius, (R_rim / R_software)²; the same DM flat as reference; N ≥ 3 repeats per step;
  the SHS frames and the focus scans interleaved, so that drift shows.
- Open point for the user: are the SHS and the GC1350 fed at the same time, or swapped on one mount? Variant b
  needs both for each DM step; if they are swapped, the DM step has to be repeatable, which the SHS can verify.
  **Answer (user, 10 Nov 2026):** the SHS and the GC1350 are coupled through a pellicle and work at the same time.
  Variant b can run as written: for each DM step the SHS reading and the GC1350 focus scan are taken together.
  The defocus of a pellicle in the converging beam does not change the slope Δz / Δa4 (reviewer's note, not checked).

**P3. Two-hole (Hartmann) mask at the pupil stop (bench, about two hours; one drilled plate).** Physics: the
centroid of the light from a small hole travels exactly along the ray through the centre of the hole, whatever the
diffraction and the illumination. Two holes a known distance s apart give two spots on the GC1350 whose separation
grows as z / F_s; then F of the mask = F_s × s / (mask size along that axis). No edge, no pupil profile, no
diffraction model; it depends on the stage and pixel scales and on two lengths measured with a calliper. Numbers:
holes of 3 mm, 16 mm apart along V (the axis the standoff does not shear; make them slots 5 mm long in H so that the
double pass does not clip them): F_s = 21.3, separation 2.06 mm = 444 px at 44 mm from focus, centroids good to
0.1 px, so the statistical error is below 0.1 %; s and V to 0.02 mm give 0.15 %. A second pair along H gives the
other axis and tests the standoff geometry of 6.1 directly. This is also the missing validation on a known geometry
(R-07): the same images analysed with the edge estimators show their bias against a value that needs no model.

**P4. A beam of known F/# for the estimators (bench, half a day).** A lens images the same fibre; a precision
aperture of diameter D sits in the converging beam at a measured distance s before the focus. The cone is then
F = s / D by construction (no focal length involved): D = 10.00 mm at s = 170 mm gives F/17.0, known to 0.3 % if
s is known to 0.5 mm. The pupil is then at a finite distance, which the diffraction model must include (N is
multiplied by s / (s − z)). Only needed if the edge-based cone scan is to be kept as a reference method; P3 gives the
same validation with less work.

**P5. Larger Fresnel number (bench).** The edge bias falls as 1 / sqrt(z). The Alvium has a 12.4 mm sensor and
2.74 µm pixels: on the same stage, placed 150-200 mm from focus (beam 9-12 mm), N is 200-270 and the bias of the
50 % edge on the slope drops from 3-5 % to about 1.5-2 %; the correction then needs to be known to a third, not to a
tenth. As a quick check with independent scales: the beam on millimetre paper 1-2 m beyond the focus (diameter
60-120 mm, edge bias about 0.6 %, distance by tape), good to about 1 %.

**P6. If the cone scans are repeated (A-37), change the protocol.** Three scans per source with nothing touched,
to have a repeatability; SHS pupil frames immediately before and after each scan (R-03); lamp first, diode only
after the dust is cleaned; the stage base shifted so that the focus is near mid-travel and both sides of the focus
are scanned (the two slopes must agree; a difference shows aberrations or a stage effect); prediction and criterion
written first: "16.89 or 17.2, to be told apart at 2 σ, needs ±0.4 % per scan".

**P7. The forward-model fit (A-35), with these constraints.** One source size and one pupil profile for the whole
stack, the profile fitted from the far images or taken simultaneously; N from the fitted radius (R-09); sectors in
azimuth or a 2-D outline (R-08); the encircled-energy radii as a built-in check; tested blind on simulated stacks of
two F/# generated by someone who does not run the fit (A-36), including a halo and a profile error of 5 %, to learn
what it does when the model is wrong. Expect it to confirm the lamp value at about ±0.7 %; it cannot remove the
terms of R-05 and R-06, which is why P2 and P3 come first.

**P8. Stage scale (bench, 15 minutes).** Carriage travel over 40 mm against a calliper or gauge blocks, once; write
the factor in `lab/lab_config.yaml` (with history) and in the report budget.

Suggested order: P1 and P8 now; P2 variant b at the next bench session (no hardware); P3 when a plate can be
drilled; then decide on the mask with two model-free numbers in hand, and only then A-35 / A-37.

## Claims checked

| Claim | Result | Note |
|---|---|---|
| C-04 SHS scale ±2 %, 1.5 % slower than Fresnel | **not reproduced** | pitch error: 0.5 % slower with the 50 % edge, 0.2 % faster with the rim fit (R-01) |
| C-10, C-51 SHS F/17.45 / 17.53, round pupil | value **not reproduced** (17.27 / 17.35), roundness not affected | R-01 |
| C-50 Fresnel 17.17 / 17.16, windows 16.8-17.7 / 15.9-17.8 | stored outputs consistent; not re-fitted | R-09 |
| C-56 window dependence not from exposure, darks, drift | stored outputs consistent with the claim; mechanism still inferred | R-05, R-08 give two further candidates |
| C-61 offsets come from the edge definitions, reproduced by simulation | pattern **reproduced**; "within 0.5 % for the diode" **suspicious** | R-03 |
| C-62 best value 17.2 ± 0.35 | arithmetic reproduced; **overstated as a combined value**; own reading about 17.1 on the lamp data | R-02, R-04 |
| C-63 rim s ≤ 0.01 R | value as stored; may be outline, not softness | R-08 |
