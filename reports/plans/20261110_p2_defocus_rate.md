# Plan 10 Nov 2026: output F-number from the defocus rate (review P2, variant b)

Written before the run (bench session, user request 10 Nov). Review: `review/review_20261109_output_fnumber.md`
(P2, R-05, R-06, R-07). Claims tested: C-04, C-62 (F-number of the output beam).

## Question

What is the F-number of the output beam? It is measured from how far the best focus moves on the GC1350 when the DM
adds a known amount of defocus. The SHS measures that defocus at the same time.

## Physics and formula

A focus shift dz along a beam of F-number F is the same as a defocus wavefront:
- peak value at the rim: dz / (8 F²);
- Noll coefficient (RMS, normalised on the rim radius): a4 = dz / (16 √3 F²).

So F = sqrt(dz / (16 √3 da4)).

The SHS sees the collimated beam behind its collimator. If its map is fitted with W = c r² (r on the lenslet grid,
in lenslets; plus piston, tilts and the two astigmatisms), then:
- a4 on the rim radius R (in lenslets) is c R² / (2 √3);
- hence F = sqrt(dz / (8 R² dc)).

Neither the collimator focal length nor the camera pixel enters. R comes from the rim fit (`shs_rim.py`):
19.46 lenslets on 6 Nov with the lamp. It is re-fitted on raw SHS frames taken today, same source and DM flat.

## Prediction and success criterion (fixed now)

| F-number | da4 / dz, a4 on the rim radius |
|---|---|
| 16.89 (model target) | 126.5 nm per mm |
| 17.2 (C-62) | 122.0 nm per mm |

The two differ by 3.7 % in slope. Own reading of the review (R-04): about F/17.1, i.e. 123.4 nm per mm.

- **Success:**
  - the slope of best focus against a4 has a standard error ≤ 0.9 % (so F to ≤ 0.45 %, statistics only);
  - the zero-defocus repeats agree within 3 standard errors of a single focus;
  - no step fails the SHS gates.
- **Decision:** the value is compared with 16.89 and 17.2 at 2 σ, with the systematic terms below listed apart.
- **Failure modes and what they mean:**
  - the best focus is not a smooth function of the step: the focus metric is not usable with the lamp;
  - the zero repeats drift by more than 50 µm: drift dominates, so repeat with more alternations.

## Design (skill measurement-protocol)

- **Source:** SLS201 lamp through the wheel, position 1 (user, 10 Nov). The SHS and the GC1350 see the beam together
  through the pellicle (user, 10 Nov). The defocus rate does not depend on the wavelength (the DM acts on the path
  length); the chromatic focus offset of the broadband source is common to all steps and cancels in the slope.
- **DM:**
  - base = SHS flat `bench/flat_shs_20261106.fits`, the same for every step;
  - defocus = Noll 4 row of `bench/ZernikeCmd.fits`, rotated by -3 deg (`dm_modes.rotate_basis`; Noll 4 has
    m = 0, so the rotation leaves it unchanged, applied anyway for uniformity);
  - steps, in units of the command basis (nm RMS of mirror surface): 0, ±100, ±200. Expected SHS a4 about
    ±135 / ±270 nm, i.e. focus shifts of about ±1.1 / ±2.2 mm.
- **Order** (3 repeats of each non-zero step, zero 4 times, signs alternated, so a linear drift cancels):
  `0 +200 -100 -200 +100 0 -200 +100 +200 -100 0 +100 -200 -100 +200 0` (16 states).
- **Per state, in one DM hold:**
  1. SHS: 4 maps;
  2. GC1350 focus scan;
  3. SHS: 4 maps again, so a drift inside the hold shows.
- **SHS:**
  - frozen configuration applied with `--source SLS201` (380 ms) and read back;
  - shutter dark into field 34 before the run;
  - gates of `golden.yaml` per frame;
  - fixed mask (valid in 5 frames at state 0, eroded by one lenslet);
  - defocus fitted on the map (own fit: piston, two tilts, r², two astigmatisms) and the SHSWorks Z4 logged as a
    cross-check;
  - 3 raw frames before the run for the rim fit (`shs_golden measure`).
- **GC1350 focus:**
  - stage scan ±0.6 mm around the predicted focus in 0.1 mm steps (13 positions, 3 frames each), sharpness
    S of `aberr_bench.spot_metrics`;
  - best focus = vertex of a parabola through the 5 points around the peak;
  - one shutter dark at the start at the fixed exposure, subtracted from every frame;
  - exposure fixed for the run (peak about 0.5 at state 0), lowered by 0.6 only if a frame saturates (logged).
- **Analysis:**
  - straight line of best focus (mm) against a4 (nm, on the rim radius), weighted;
  - the slope gives F = sqrt(1 / (16 √3 slope));
  - residuals and drift against time shown;
  - script next to the data: `data/20261110/p2_defocus/`.

## Systematic terms (not reduced by repeats)

- **Stage scale:** F goes as the square root of the stage scale. First check today (log 20261110 §2): the stage may
  move 0.3-0.8 % less than its encoder says, which would make F 0.15-0.4 % smaller. Not a calibration yet;
  quoted apart.
- **SHS wavefront scale:** set by the lenslet focal length in SHSWorks, never verified here; F goes as its square
  root.
- **Rim radius R:** F goes as 1 / R. The rim fit gives R to 0.02 %; the beam outline is not a perfect ellipse
  (R-08), so R is the area-equivalent radius.
- **The pellicle in the converging beam:** a constant focus offset, which does not change the slope (review note).

## Risks and timing

- About 1 min per state: 16 states plus the set-up, about 25 min in all.
- Timeouts: SHS link 30 s per call; stage 40 s per move.
- Log written line by line; background run with a stall watchdog.
- On any exception the DM is reset to zero by the driver, and the bench is left with the stage at the last focus.
