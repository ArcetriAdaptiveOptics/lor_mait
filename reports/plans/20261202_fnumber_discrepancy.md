# Plan 2 Dec 2026: why the defocus rate and the cone scan disagree with the field lens

Written before any bench measurement of the day (user, 2 Dec 09:4x: "prepara un piano per testare le ipotesi sulla
discrepanza, ho acceso il sistema, hai la lampada"). Session: BENCH + WRITING, about 4 h. Tests claim C-73 (1 Dec
history), C-67, C-68. Source: SLS201 lamp, wheel 1 for both cameras.

## 1. The question

With the field lens in, two methods give different output F-numbers (log 20261201 §2.4):

| method | what it uses | F, lens in (1 Dec, lamp) | F, no lens (11 Nov, lamp) |
|---|---|---|---|
| defocus rate (DR) | GC1350 best focus on the MTS50 stage against the SHS defocus curvature c; rim radius R on the SHS | 17.99 ± 0.05 | 17.03 ± 0.04 |
| cone scan + Fresnel fit | beam radius on the GC1350 pixels against stage position; diffraction model of the edge | 17.71 (2 scans) | 16.99 (Fizeau flat) |
| SHS pupil size, nominal scale | rim radius R in lenslets, F = 50 mm / (2 R × 75 µm) (collimator focal length nominal) | 17.85 | 17.16 |

Without the lens the two methods agreed within 0.2 %; with it they differ by 1.6 %. The cone scan / SHS-scale ratio is
the same on both days (0.990-0.996 and 0.992); the DR / SHS-scale ratio is not (0.992 → 1.008).

## 2. What the stored data already say (done this morning, before the plan; log 20261202 §1)

**O1. Same analysis definition on both days** (`data/20261202/discrepancy/c_definition_check.py` → `.out`). The
11 Nov runs used c read *during* the GC scan; 25 Nov and 1 Dec use c read before and after the scan, interpolated to
the time of best focus. Re-analysed with the 1 Dec definition, 11 Nov gives 17.030 (run 2) and 17.090 (run 3) instead
of 17.014 / 17.029: +0.1 to +0.4 %. **The change of definition explains at most a quarter of the 1.6 %.**

**O2. The instrument constant dx/dc changed** (`data/20261202/discrepancy/dm_response_compare.py` → `.out` / `.png`).
Derivation (own, textbook optics). The SHS has a collimator of focal length f_c (nominal 50 mm) whose front focal
point is at the output focus, and lenslets of pitch p (75 µm). If the output focus moves along the axis by δ, the beam
after the collimator gets a vergence V = δ / f_c² (Newton's equation). The wavefront is W(r) = V r² / 2, and with r in
lenslets W = c r² with c = V p² / 2. Hence

  δ = 2 (f_c / p)² c,

**independent of the F-number of the beam and of anything upstream (DM, field lens)**. If the GC1350 and the SHS see
the same focus one to one, the stage shift of best focus per unit c is dx/dc = 2 (f_c/p)² = 0.889 mm per
nm/lenslet² (nominal). The defocus-rate formula F = sqrt(|dx/dc| / 8) / R is this constant divided by the SHS pupil
radius, so F_DR / F_SHS-scale = sqrt(|dx/dc| / 0.889).

| run | |dx/dc| [mm per nm/lenslet²] (c = mean before/after) |
|---|---|
| 11 Nov run 2 / run 3 (no lens; SHS in reflection, GC direct) | 0.891 ± 0.006 / 0.882 ± 0.006 |
| 25 Nov run 1 / run 2 (lens; SHS direct, GC in reflection on pellicle 2) | 0.911 ± 0.005 / 0.906 ± 0.003 |
| 1 Dec (lens; same layout as 25 Nov) | 0.902 ± 0.005 |

It moved by +2.3 % (about 3.5 standard errors) between 11 and 25 Nov, while it should not depend on the lens. Between
those dates two things changed: the field lens went in, **and the SHS and the GC1350 were swapped** (18 Nov: the SHS
moved to the direct beam, the GC and its stage to the reflection of pellicle 2; log 20261118 §5). The SHSWorks
configuration did not change (golden.par: only the frame position, 18 Nov). So the lead is the swap, not the lens.

## 3. Hypotheses and what each predicts

Write the unknown scale factors as: σ = stage scale (stage mm per true mm), g = SHS wavefront gain (measured / true
slope), m = lateral magnification between the focus seen by the SHS and the focus seen by the GC (1 for flat optics;
≠ 1 if pellicle 2 has optical power in reflection; the longitudinal magnification is then m²), ρ = rim radius
measured / true, β = Fresnel-fit F / true F. Then (own algebra):

  F_DR = F · m · sqrt(σ / g) / ρ,   F_cone = F · m · σ · β,   F_SHS-scale = F · (f_c / 50 mm) / ρ.

| hypothesis | mechanism | predicts |
|---|---|---|
| H1 SHS gain changed with the move | g ≠ 1 after 18 Nov (e.g. SHS head or collimator spacing, camera re-mount) | dx/dc ∝ 1/g: g ≈ 0.98 explains +2.3 %; F_DR reads 1.1 % slow |
| H2 power of pellicle 2 in reflection | m ≠ 1 for the GC only | dx/dc ∝ m²; F_DR and F_cone both ∝ m, so H2 alone does **not** split the two methods; the cone / SHS-scale ratio would change by m, observed unchanged within 0.4 %: H2 at most a small part |
| H3 stage axis tilted to the reflected beam | after the swap the stage is in the reflected arm; tilt θ | dx/dc ∝ 1/cos θ, F_DR ∝ 1/sqrt(cos θ), F_cone ∝ 1/cos θ: the cone would read *slower* than the DR; observed the opposite: excluded as the main cause; the spot must walk sideways by tan θ per mm of stage |
| H4 Fresnel-fit bias with the lens pupil | β < 1 for the 1 Dec pupil profile | only the cone moves; dx/dc unchanged; does not explain O2 |
| H5 rim radius definition | ρ | common to DR and SHS-scale; cannot explain O2 (dx/dc does not use R) |
| H6 DM creep / c timing | c at focus time misestimated | bracketed by "c before only / after only" (18.08 / 17.89) and by O1: at most ± 0.5 % |

O2 points to H1 (or H2 with H1). The tests below measure g and m separately on the bench, with methods that do not use
the stage or an edge model.

## 4. Tests

### Offline (stored data, no hardware; about 1 h, done while the DM settles)

- **O3. Sideways walk of the spot in the cone scans (H3).** Centroid of every image of the 1 Dec cone scans against
  stage position (and of the 11 Nov scans, GC direct): slope = tan θ. Script `discrepancy/cone_walk.py`.
  Judge: |tan θ| < 0.1 (θ < 6°) → H3 ≤ 0.5 % in F_DR, excluded.
- **O4. Fresnel-fit bias on simulated scans with the 1 Dec pupil profile (H4).** Re-use the 8 Nov simulation
  (`data/20261108/...cone_sim_rim*`, the code of output_fnumber 4.8.2) with the lamp pupil profile and rim width
  measured on the SHS on 1 Dec, known F = 17.7, the same stage positions (22-50 mm) and analysis. Output β.
  Judge: |β − 1| ≥ 0.8 % would explain half of the gap.

### Bench

**Step 0, start (≈ 50 min).** Morning routine with the lamp as usual (the DM is held on the Fizeau flat during it, so
it also settles the DM). Home the MTS50. `shs_golden apply --source SLS201` at the morning exposure. Kinesis closed.

**Step T1, tilt calibration of the SHS against the GC1350 pixels (H1, H2; ≈ 40 min). New, primary test of the day.**
Physics: a wavefront tilt t (nm per lenslet) seen by the SHS means a beam angle α = t / p after the collimator, i.e.
the focus moves sideways by y = f_c α = (f_c / p) t at the collimator's front focal plane, which is the GC focal plane.
So the sideways shift of the spot on the GC1350 per unit SHS tilt is

  K = y / t = m · (f_c / p) / g   (nominal 666.7 nm per nm/lenslet = 0.6667 µm per nm/lenslet),

measured with the GC pixel size (4.65 µm, a manufacturer value, not the stage) and the SHS gain, and **no edge model,
no stage motion** (the GC sits still 3 mm past focus, where the spot is about 40 px wide; a tilt made at the DM
rotates the beam about the exit pupil at −14 m, so the shift at 3 mm from focus differs from y by 2 × 10⁻⁴).
Combined with the DR of the same day: |dx/dc| / (2 K²) = σ · g, and with the stage scale known (C-66: σ = 0.996-0.9985)
this gives g. Also a third F-number: F_tilt = K / (2 R) = F · m / (g ρ).

*Update 09:55, before any T1 data: the SHS tilt is read as the absolute beam angle α in mrad that SHSWorks reports (as the 11 Nov tilt test, `data/20261111/a33_tilt/`), because the wavefront map used for c has tip and tilt removed by the reading code. The quantity is then the effective collimator focal length f_eff = |dy / dα| = m f_c / g (nominal 50 mm), F_tilt = f_eff / (2 R p) with 2 R p = 2.8005 mm: **f_eff = 50.00 mm nominal (F 17.85), 50.39 mm if the defocus rate is right (17.99), 49.58 mm if the cone scan is right (17.71)**. Same test, same thresholds (relative), units changed.*

*Update 10:55, after the first check (two states, `tilt_104359/`, log 20261202 §2.2) and before the full run: SHSWorks' absolute tilt changed by 2.418 mrad between the two states, the own spot displacement on the raw frames of the same states by 1.663 mrad (spot shift / lenslet focal length 1.7018 mm, method of 11 Nov); on 11 Nov the two agreed within 1 %. The primary SHS angle is therefore the own analysis of raw frames (2 before, 2 after each GC block); predictions and thresholds unchanged.*

Procedure (script `data/20261202/discrepancy/tilt_cal.py`, written today, header with the prediction): the script takes
the DM (base = Fizeau flat command, rotation −3.4°), wheel 1 for both cameras, GC at stage x_focus + 3 mm. States:
Noll 2 and Noll 3 tilt in the ZernikeCmd basis, alternated 0, +A, 0, −A, … (A/B/A), A = 300 and 600 nm RMS of mirror
surface (first check on the first + state that the spot moves 40-150 µm and stays on the sensor; else scale A), 60 s
settling, then per state: SHS K = 4 maps before, 10 GC frames (dark-subtracted with the shutter dark of the same
exposure), SHS 4 maps after. Tilt t_x, t_y from the same least-squares fit as c (columns 1-2), centroid with an
iterative window of 3 × the second-moment radius. 9 + 9 states per axis and amplitude, about 40 min. DM reset to zero
at the end (script exit), then `dm_hold` re-holds the Fizeau flat.

Predictions (fixed now, R = 18.670 lenslets of 1 Dec):

| if | K [µm per nm/lenslet] | F_tilt = K / (2R) |
|---|---|---|
| nominal SHS scale, m = g = 1 | 0.6667 | 17.85 |
| the defocus rate is right | 0.6718 | 17.99 |
| the cone scan is right | 0.6611 | 17.71 |

Judge: K per axis and amplitude with standard error ≤ 0.3 %; the two axes within 1 % (otherwise a rotation of the SHS
axes against the GC axes, measured from the cross terms, is applied and noted); the two amplitudes within 0.5 %
(linearity). Then g = |dx/dc| / (2 K² σ) with dx/dc of step T2 (or of 1 Dec if T2 is not run).

Reading:
- g within ± 0.5 % of 1 and K at 0.6718: the SHS and GC agree with the DR scale; the gap is in the cone scan (H4, O4);
- g ≈ 0.98 (K near 0.66-0.67 and dx/dc / 2K² ≈ 0.98 σ): the SHS gain is off (H1); F_DR to be corrected by
  sqrt(g), which brings it to about 17.8, and the SHS gain enters the uncertainty of every SHS wavefront number in nm;
- anything else: written as found, no re-interpretation after the fact.

**Step T3 (written into the plan at 12:05, after it ran; decided and stated in the session at 11:47, before the run, after T1): SHSWorks map curvature against the raw spots.** T1 + the 1 Dec defocus rate gave σ g = 1.022 ± 0.011. If the SHSWorks wave-front map (source of c) and the raw spot displacements (source of the T1 angle) had different scales, that would explain it. Script `discrepancy/map_vs_raw_defocus.py`: Noll 4 ± 200 nm A/B/A, 45 s settling, 4 grabs per state, each giving the map and the raw image of the same grab; slope of c_map against c_raw. Judge: 1 within 2 standard errors → the SHS scales agree and the gap is in the defocus-rate procedure itself (then T2 decides H6).

**Step T2, defocus rate with c read during the scan (H6, and dx/dc of the day; ≈ 75 min, if time).** `p2_run_v7.py` =
v6 with SHS readings during the GC scan (both cameras at wheel 1 with the lamp, so the wheel does not move), 16 states
as on 1 Dec, 120 s settling. Analysis: p2_analysis_v4 (primary unchanged) plus the "during" definition of O1.
Judge: dx/dc of T2 within 0.7 % of 1 Dec (0.902): the constant is stable; "during" vs "interp" within 0.4 %.

**Not today (needs the user):** taking pellicle 2 out of the GC arm or putting the GC back in the direct beam would test
H2 directly; removing the field lens would repeat 11 Nov with today's layout. Proposed only if T1 / T2 leave H2 open.

## 5. Device ownership

| device | held by | note |
|---|---|---|
| DM BAX699 (192.168.34.112) | morning routine → `dm_hold` → `tilt_cal.py` → `dm_hold` → `p2_run_v7.py` | one holder at a time; STOP file before each hand-over; scripts reset to zero on exit |
| SHS / SHSWorks | read-only over TCP | golden configuration, exposure of the morning |
| GC1350 + MTS50 | the scripts | home after power-on; Kinesis closed |
| FW102C, KSC101 | the scripts | wheel 1 |

## 6. Risks

- Large tilt pushes SHS spots out of their windows (15 px): first + state checked before the run continues; the spot
  count gate of `shs_golden` (875 ± 2... the morning count) flags it.
- The GC spot leaves the region of interest: A scaled down.
- DM creep after each step: 60 s settling, SHS before and after each GC block; the drift is part of the error.
- Lamp flux drift: centroids are insensitive; the SHS gate checks flux.
