# The model: OpticStudio, own computations, and the bench

The models here are OpticStudio files of the DSM_LAS relay (`las/zemax/`, versioned since 4 Dec 2026, never edited in place; external originals in `las/zemax/originals/`),
the sensitivity matrices built with `lor_mait/model/` (zospy), and a few own models (pixel-integrated Airy for SR,
Fresnel/Debye edge fit, mask standoff geometry, KL stroke projection). Treat each as an instrument with known limits.

## 1. Model values: only from OpticStudio

- Run OpticStudio 26.1.4 on the lab PC (zospy, `relay_align_lab` env (LAS PC; `bronte` on the Dummy LOR PC)). One licence session per script; never loop
  or retry connections.
- **Ray aiming Real** always (the DMS_LAS files have it Off, which gives wrong F/# and exit pupil with the OAPs and
  the tilted folds).
- `260318_DMS_LAS_v4.zmx` configuration 4: the image plane does not follow surface 33; work on a clean single-
  configuration copy in `data/YYYYMMDD/zemax/`.
- Report the file, configuration, wavelength, stop and focus used with every model number ("v0 LO, 632.8 nm, no
  field lens, circular 22.5 mm stop on the DM, best focus").
- Paraxial or home ray-trace numbers are **not** model values. If an own tracer or formula is used, label it
  ("own computation") and keep it out of the model column.

## 2. State the assumptions

Each own model carries its caveats into every number derived from it:
- **SR** = peak-pixel fraction / that of a pixel-integrated Airy at the same sub-pixel position, for an assumed
  F/# (16.9 GC, 6.78 Alvium) and an unobstructed uniform pupil; the Alvium is undersampled (lambda F = 1.57 px).
- **Fresnel/Debye edge fit**: equivalent-radius model of the pupil, quadratic apodization, assumed source spectra
  (LED, halogen not measured); not validated on a known F/#.
- **Mask geometry**: double pass at 15 deg with standoff t + d (not measured with a caliper).
- **KL stroke**: KL basis in um RMS of surface (own inference from the ~2x SHS response).
- **SHS F/#** = 50 mm / D: nominal collimator focal length, pupil conjugation dependent (+-2 %).

## 3. Test the model on the bench

- **Predict, then measure**: e.g. OpticStudio says misalignments after the first focus give almost no astigmatism
  (sensitivity matrix 29 Oct); the bench test is the Alvium (first focus) vs GC / SHS (output). They agreed, which
  pointed to something not in the model (mount stress).
- **Report agreement as numbers**: bench / model ratios with the stop and method; where they disagree, it is an
  open problem in the register (the 5-7 % F/# gap).
- **Validate every extension** on the case it already reproduced (e.g. a new stop in the model must give back the
  membrane F/15.11 for 22.5 mm).

## 4. Use the model for decisions

- **Sensitivity matrices** (`las/scripts/run_sensitivity.py`, `lor_mait/model/sensitivity.py`): which DoF produce which
  Zernike at which focus; null modes (rank-deficient pairs such as LO fiber x vs OAP1 x); best compensators.
- **Sizing** (mask, stops): size from the bench calibration, not from the model, when the two disagree; state
  which calibration was chosen and why, and what measurement decides.
- **Targets**: what the model says the bench should reach (F/16.89 at 632.8 nm without field lens, F/17.7 at
  1.5 um with it) is the number to judge the bench against.

## 5. One picture

Each topic report has a "bench vs model" section: a table of predicted and measured values, the gap, the checks
done, what is unexplained. The claims cite OpticStudio-only statements as "HYPOTHESIS (model)" until the bench
tests them.
