---
name: conventions-audit
description: Check of units, conventions and reference frames. Use it ALWAYS when combining, comparing or converting data from different instruments, programs, files or people (SHSWorks and OpticStudio, interferometer and DM, FITS and numpy, ISO/Fringe and Noll, DM and SHS axes), when writing or changing a conversion function, when reading a calibration or configuration file, when a hypothesis depends on "how X is defined", and when unsure about indices, signs, normalisations, axes, angles or units. Before asking the user "which convention is used?", check here. Also in Italian: "convenzione", "unità", "segno", "normalizzazione".
---

# Audit of units and conventions

Principle: **no convention is deduced from a name**. It is deduced from the code, the documentation, or better from a
test with a known signal. A synthetic test is worth more than any reading. Adapted from the kit
`kit_claude_code_banco_LOR` (7 Nov 2026).

## 1. Checklist

For every quantity that crosses the boundary between two systems, write (in the log section) how each side defines it:

- **units** and prefixes (nm, um, waves at λ, rad, deg, ADU, electrons, s / ms);
- **physical quantity** (surface / wavefront / phase / OPD; single or double pass);
- **normalisation** (RMS / peak / PV; on which pupil and which radius);
- **indices** (from 0 or 1; ordering: Noll, Fringe, ANSI, vendor);
- **axes and references** (x / y vs rows / columns, origin, pixel centre, flipped image, handedness);
- **angles** (from which axis, direction, degrees or radians);
- **signs** (optical-software convention, slope direction, command sign);
- **what is subtracted** (piston, tilt, defocus, dark, reference, mean);
- **time** (UTC or local CET/CEST, start or end time stamp);
- **versions** (calibration file, software, configuration).

## 2. Source of truth

In order of reliability: test with a known signal > code that actually runs > vendor documentation > comments and
names > memory. Cite the source of each entry.

## 3. Synthetic test (round trip)

Generate a known input, pass it through the function or chain under test, compare with an independent computation.
The bench Fringe -> Noll converters are covered by `tests/test_conventions.py` against
`scripts/zernike_tools.py` (independent numerical projection); it re-runs automatically after every edit of
`relay_align/lab/devices.py` or `relay_align/lab/shs_robust.py` (post-edit hook, `.claude/lab_policy.json`).

```python
import zernike_tools as zt          # .claude/skills/conventions-audit/scripts/
ref = zt.fringe_to_noll_reference({jf: 1.0})   # {j_noll: coef}, Fringe index from 1
problems = zt.roundtrip_test(my_converter, nfringe=25)
```

If a bench converter uses **on purpose** a convention different from `zernike_tools.py` (sign, θ direction), do not
"fix" it: document the difference in the test with an explicit adapter and record it in the log.

## 4. Test with a known physical signal

When the chain includes hardware (DM -> bench -> sensor), the synthetic test is not enough: command a pure mode of
known sign and amplitude and see in which term it appears, with which sign and factor (the differential DM test,
`data/20261106/shs_diff/dm_diff.py`, is the bench's way). It goes into the plan of a bench session.

## 5. Outcome

Write a table "quantity | side A | side B | factor / transformation | source" in the log section. If something stays
ambiguous after steps 2-3, open a question in `notes/open_questions.md` and continue with the stated assumption.

For Zernike, pupils, DM and sensors see `.claude/skills/discrepancy-triage/references/zernike-optics.md`.
