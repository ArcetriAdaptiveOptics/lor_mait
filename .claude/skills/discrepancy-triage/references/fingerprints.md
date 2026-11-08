# Discrepancy fingerprints -> likely causes -> check

Use the "fingerprint" column to describe what you observe; causes are listed in order of typical frequency (trivial
first). A real discrepancy can be the sum of two rows: model one row at a time and look at what remains. Add a row
whenever a discrepancy on this bench is solved.

## Scale and units

| Fingerprint | Likely causes | Check |
|---|---|---|
| Constant factor on everything | units (nm / um / waves, rad / deg, ADU / e-), surface vs wavefront (x2 in reflection), double pass (interferometer), RMS vs PV, magnification, focal length, pixel size, wavelength used to convert | write the unit chain in full with explicit factors; file headers; vendor documentation |
| Factor ~2, ~sqrt2, ~2pi, ~1000 | reflection / double pass; RMS vs peak amplitude of a sine; phase vs OPD; units | try to explain the exact number with these factors before looking elsewhere |
| Factor that follows the term normalisation (e.g. sqrt(2(n+1)) for Zernike) | peak normalisation mixed with RMS | `conventions-audit`: synthetic test of the converter (`tests/test_conventions.py`) |

## Dependence on the mode / channel index

| Fingerprint | Likely causes | Check |
|---|---|---|
| Depends only on the radial order n (Zernike), like k^n | normalisation radius differs between command and measurement: mask smaller or larger than the calibrated pupil | `zernike_tools.py subpupil --k`; measure the calibrated pupil diameter in the measurement plane; look for the lower-order transfer (coma -> tilt, spherical -> defocus) |
| Pairs swapped (cos <-> sin, x <-> y, Z5 <-> Z6) | index ordering (Noll vs Fringe), row / column transposition, swapped axes | print the index table; command a pure mode and see where it appears |
| Sign flipped on some terms | mirroring (number of reflections), sign convention (Zemax or other), angle direction, flipped image (FITS / display) | pure mode of known sign; parity of the transformation |
| Cross-talk between terms of equal n and \|m\| (cos <-> sin) | rotation between the reference frames | the angle estimated from different azimuthal orders must agree; if not, it is not (only) a rotation (bench: 3.0 deg, C-49, C-54) |
| Cross-talk towards lower orders (coma -> tilt, spherical -> defocus) | decentring or sub-pupil | subpupil with dx, dy, k |
| Same kind of term different in x and in y | anamorphism: oblique incidence, cylindrical optics, non-square pixels, different scale per axis | subpupil with sx != sy; measure the x and y scales separately |
| Varied cross-talk, mask with a hole or an irregular edge | non-orthogonal fit on an annulus or a non-circular pupil | repeat the fit with and without the obstruction in the model |

## Dependence on amplitude, light, time, conditions

| Fingerprint | Likely causes | Check |
|---|---|---|
| Ratio changes with amplitude | saturation, out of dynamic range, overlapping spots, actuator non-linearity, thresholds | amplitude scan with a saturation gate; single frames, not only means |
| Depends on the light level | fixed threshold vs brightness, saturation, background / offset, gain not applied | re-process with simulated brightness (raw - dark) x k; read the real gain back from the hardware (bench: SHSWorks gain token not applied, log 20261105 §6) |
| Slow drift in time | temperature, source, mechanics, changing reference | Allan deviation; A/B/A blocks; log temperatures and flux |
| Changes between sessions | configuration not frozen, automatic settings, different reference / dark, software or calibration version | compare the read-back configurations; reload the frozen one (`shs_golden`) |
| Changes with the source | pupil illumination (apodisation), wavelength, coherence (speckle), flux stability | pupil profile per source; same differential measurement with different sources |
| Appears only after one processing step | that step | switch the step on / off on the same data |
| Correlated with temperature or environment | expansion, air, electronics | regression against the environment logs |
| Noise higher than expected | gain, hot pixels, vibration, turbulence, quantisation | dark at the same exposure; temporal spectrum |

## Reasoning traps

- Hypothesis discarded in one direction only (e.g. "larger pupil" when it was smaller).
- A mean hiding extreme values (saturation in single frames inside a mean).
- Numbers obtained with different pipelines compared directly.
- Standard error computed on correlated samples (drift): check with the Allan deviation.
- Two-parameter fit on two points: it always fits and proves nothing. A third point is needed.
