# Zernike, pupils, DM and wavefront sensors: what to know

Computing tools: `.claude/skills/conventions-audit/scripts/zernike_tools.py` (`selftest`, `table N`,
`subpupil ...`, and the functions `roundtrip_test`, `fringe_to_noll_reference`, `subpupil_matrix`).

## Conventions

- **Noll**: j from 1, RMS normalisation (each term has RMS = 1 on the disk). Even j = cos, odd j = sin.
  Z5 = astigmatism at 45 deg (sin 2θ), Z6 = astigmatism at 0 deg (cos 2θ), Z7 / Z8 = coma y / x, Z11 = spherical.
  The repo uses Noll RMS nm of wavefront, Zemax signs.
- **Fringe** (SHSWorks "ISO 10110-5", University of Arizona): peak normalisation (1 at the rim), ordered by groups.
  Z5 = astigmatism 0 deg, Z6 = astigmatism 45 deg: **order swapped with respect to Noll**.
- Peak -> RMS: a_Noll = a_Fringe / N, N = sqrt(2(n+1)) if m != 0, sqrt(n+1) if m = 0 (defocus sqrt3, astigmatism
  sqrt6, coma sqrt8, spherical sqrt5). Bench converters: `relay_align/lab/shs_robust.noll_nm` (C0-C17) and
  `relay_align/lab/devices.ShsWorksSensor.ISO_TO_NOLL` (C0-C8), tested by `tests/test_conventions.py`.
- Direction of θ, starting axis, sign (Zemax or other) and image orientation change between programs: verify them
  with a pure mode, never from the name.

## Pupils and normalisation

- Coefficients depend on the **radius they are normalised on**. If a mode is defined on the pupil P (radius 1) and
  measured on a concentric disk of radius k < 1, the same term reads **k^n times** the command (exact), and the rest
  goes to lower orders (coma -> tilt, spherical -> defocus, secondary astigmatism -> astigmatism).
  Fingerprint: equal ratio within a radial order, different between orders. For coma the tilt transfer is
  2 sqrt2 (k^3 - k) per unit of commanded coma (own derivation from the Noll polynomials).
- A **decentring** does not change the coefficient of the highest term: it only adds lower-order terms.
- A **rotation** mixes cos and sin of the same (n, |m|) by the angle m α: the angle estimated from m = 1, 2, 3 must
  agree.
- A **transposition** (x <-> y) swaps the comas and flips the sign of one astigmatism. Bench: the SHS sees the DM
  transposed, sign -1 (net: every term sign -1 except Z6), rotated 3.0 deg (C-49; `dm_modes.rotate_basis`).
- **Anamorphism** (different x and y scales, e.g. a DM at oblique incidence calibrated at normal incidence) makes
  twin terms (coma x vs coma y) differ and adds cross-talk within the same order.
- A central **obstruction** or a non-circular pupil makes the basis non-orthogonal: coefficients depend on which
  terms are in the fit.

## Mirrors and interferometers

- In reflection the wavefront is 2 x the surface (normal incidence; 2 cos i if oblique).
- A Fizeau interferometer measures in double pass: check whether its software reports surface or wavefront and at
  which wavelength.
- A DM calibration holds on the pupil where it was made; on the bench the beam may use a fraction of it, with a
  different centre, scale, rotation and anamorphism.

## Shack-Hartmann sensors

- The result depends on spot threshold / brightness, saturation (also in single frames inside a mean), mask, number
  of spots, Zernike normalisation radius (bench: the fixed 2.600 mm mask, `golden.yaml`), number of fitted terms.
- The response to a known **change** (differential ± test) is more reliable than the absolute value.

## Worked example: A-28 (DM-to-SHS response per radial order)

Measured SHS / DM ratios (C-47, C-54): ~1.34-1.37 for defocus and astigmatism (n = 2), 1.07 / 1.16 for the two comas
and 1.12 for trefoil (n = 3). The Fringe -> Noll conversion alone cannot give this fingerprint (defocus and
astigmatism have different factors but the same ratio). Compatible with R_n = c k^n with k ≈ 0.82, c ≈ 2.0 (with
two orders c and k are fixed exactly: a third order or the lower-order transfer is needed). Before 7 Nov the pupil
hypothesis had been discarded considering only a measurement pupil *larger* than the calibration one (C-47 text).
Status and evidence: `reports/claims.md` A-28 and log 20261107 (re-analysis of the stored differential runs).
