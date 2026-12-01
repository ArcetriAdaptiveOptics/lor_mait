# Plan 1 Dec 2026: output F-number with the field lens, SLS201 lamp

Written before the run (bench session, user request 1 Dec: "rifare le misure di caratterizzazione del fascio con la
sorgente SLS201, specialmente F-number"). Claims tested: C-73 (field lens, HeNe, defocus rate F = 18.06 ± 0.03 stat.
± 0.2 syst., 25 Nov), C-71 (SHS pupil ≈ 18.0, HeNe, 18 Nov; cone scan with the HeNe not valid because of the rings).
Model: 17.71 (design lens, 632.8 nm), 17.66 (lens as built); expected bench value 17.78 ± 0.10 from the no-lens
17.0 ± 0.1 times the model ratio 1.0456 (output_fnumber §4.13).

## Why the lamp

The HeNe beam has rings and a strongly non-uniform pupil (edge/centre 0.48), and the new tube flickers (22 % rms,
26 Nov). With the lamp the pupil is smoother and the Fresnel fit of the cone scan worked without the field lens
(residuals ~2 µm, 11 Nov). The defocus rate is a second, independent source check of 18.06 (same method, other source).

## Bench state (1 Dec)

Field lens in, layout of 18 Nov (SHS direct, GC1350 in reflection on the MTS50; the GC1350 is still on the stage, user
1 Dec: the bench recap of CLAUDE.md saying it was removed on 26 Nov is wrong). Lamp re-injected by the user this morning
(SHS 239 ms for 0.78 FS at wheel 1; 889-892 spots against 875 on 9 Nov). Morning routine done (log 20261201 §1).

## Step 1: rim radius R on the SHS (lamp)

DM holding the Fizeau flat ≥ 20 min (from 14:07:02). `shs_golden apply --source SLS201 --exposure-us 239000`, then
`shs_golden measure 8 p2rim --source SLS201` (dark + 8 raw frames); rim fit with the code of 11 / 25 Nov
(`data/20261201/fnum/rim_today.py`, copy) and the 50 % edge (`pupil_quality.py`, copy). Output R, axis ratio, SHS-scale
F = 50 / (2 R × 0.075). For reference, HeNe 25 Nov: R = 18.632 ± 0.010, SHS-scale F 17.890.

## Step 2: defocus rate (primary)

`data/20261201/fnum/p2_run_v6.py --source SLS201` = v5 of 25 Nov unchanged except the source label and both cameras at
wheel 1 (lamp, as on 11 Nov). 16 DM states (0, 200, -100, -200, 100, 0, -200, 100, 200, -100, 0, 100, -200, -100,
200, 0 nm RMS mirror surface, Noll 4), 120 s settling each; about 70-90 min. The `dm_hold` of step 1 is stopped just
before the run (the script takes the DM itself and resets it to zero at the end). Analysis: the 25 Nov
`p2_analysis_v4.py` unchanged (copy, rim from step 1).

Predicted |dx/dc| (mm per nm/lenslet²) with R = 18.63 (to be replaced by step 1):

| F-number | \|dx/dc\| |
|---|---|
| 17.66 (model, lens as built) | 0.866 |
| 17.78 (expected bench, §4.13) | 0.878 |
| 18.06 (HeNe defocus rate, 25 Nov) | 0.906 |

## Step 3 (if time): cone scan with the Fresnel fit (lamp)

GC1350 through focus over the stage range on the far side of focus (as 18 Nov `data/20261118/fnum/fn_scan.py`),
DM on the Fizeau flat ≥ 15 min after the last command, Fresnel fit with the window test. Decided after step 2.

## Criteria (fixed now)

- **Valid:** slope standard error ≤ 0.9 %; every focus bracketed; the three zero-defocus foci agree within 3 standard
  errors of one focus; SHS gates passed.
- **Comparison:** F against 17.78 ± 0.10 and against 18.06 ± 0.2 (HeNe), at 2 combined uncertainties. Systematics
  listed apart: before / after c (DM creep), focus estimator, R definition, stage scale (C-66), SHS gain (± 1 % in F).
  The SHS gain and the stage scale are common to the HeNe and lamp runs: the lamp / HeNe ratio tests only the source.
- **Not fixed afterwards by changing the analysis:** non-parabolic r2 curves (then the sharpness is the cross-check),
  focus outside the scan, lamp flux drift.
