# Plan 25 Nov 2026: output F-number with the field lens, from the defocus rate (HeNe)

Written before the run (bench session, user request 25 Nov: "now that the field lens is in we should get a correct
value; I want to put in the HeNe for this"). Claims tested: C-71 (field lens in, provisional F ≈ 18.0 from the SHS
pupil; cone scan with HeNe not valid), C-67 (method, without field lens F = 17.0 ± 0.1).

## Question

What is the F-number of the output beam with the field lens in? OpticStudio gives 17.71 (C-71); the SHS pupil gave
about 18.0 on 18 Nov (SHS scale ±1 %, not re-checked after the SHS / GC swap).

## Method (as plan 20261110_p2_defocus_rate.md, C-67)

The DM adds known steps of defocus; for each step the SHS measures the curvature c of the wavefront (own fit
W = piston + tilts + c r² + two astigmatisms on the lenslet grid, c in nm per lenslet²) and the GC1350 on the MTS50
finds the best focus x (second-moment radius r2 against stage position, one parabola through the whole curve). Then

F = sqrt( |dx/dc| / (8 R²) ),   R = rim radius of the pupil on the SHS in lenslets.

Neither the SHS collimator focal length nor the camera pixel enters; the stage scale does (C-66, up to -0.8 %, F
changes by half of it). The rim fit with the HeNe may be affected by the rings at the edge (C-71): R is fitted on
raw frames of today with the same code as on 11 Nov (`data/20261125/p2_defocus/rim_today.py`) and checked against the
50 % edge diameter (37.02 lenslets on 18 Nov).

Script `data/20261125/p2_defocus/p2_run_v4.py` (v3 of 11 Nov adapted: base = Fizeau flat, held and settled; HeNe:
SHS read at wheel 1, GC scan at wheel 6, wheel switched between them; start position by a coarse scan ±5 mm around
12 mm until two amplitudes have a focus, then by the measured line; sign not assumed). Order of DM steps
(amplitude, nm RMS of mirror surface in the ZernikeCmd basis): 0, 200, -100, -200, 100, 0, -200, 100, 200, -100, 0,
100, -200, -100, 200, 0 (16 states, three repeats of 0 to see drift). 20 s settling after each step.

Prerequisites: HeNe in the fibre (user), DM holding the Fizeau flat ≥ 20 min, `shs_golden apply --source HeNe`,
SHS exposure tune and dark at wheel 1, 3 raw SHS frames for the rim fit (`shs_golden measure 3 p2rim --source HeNe`).

## Prediction and success criterion (fixed now)

With R ≈ 18.5 lenslets (37.02 / 2, 50 % edge, 18 Nov; the rim fit will replace it):

| F-number | expected \|dx/dc\| (mm per nm/lenslet²) |
|---|---|
| 16.89 (no field lens target) | 0.782 |
| 17.71 (OpticStudio, field lens) | 0.860 |
| 18.0 (SHS pupil, 18 Nov) | 0.888 |

17.71 and 18.0 differ by 3.3 % in slope.

- **Success (measurement valid):** slope standard error ≤ 0.9 %; every best focus bracketed by its scan; the three
  zero-defocus foci agree within 3 standard errors of a single focus; no state fails the SHS gates.
- **Decision:** F compared with 17.71 and 18.0 at 2 combined errors, with the stage scale (C-66) and the R
  definition (rim fit vs 50 % edge) listed apart. If neither is excluded, the result is a value with its band, not a
  choice.
- **Failure modes to report, not to fix by changing the analysis afterwards:** rings making r2 non-parabolic (then
  the sharpness estimator is the cross-check, as on 11 Nov); focus out of the stage range; wheel switching changing
  the GC beam position.
