# Output F-number on the final layout: all methods, one campaign

relay_align bench, MORFEO LOR relay. Campaign of 2-3 Dec 2026, layout frozen (field lens in).
**Status: part 1 written 2 Dec 2026, 22:xx CET, after run A (lamp); section 5 (run B, HeNe laser) added 3 Dec 2026,
23:xx CET.** Run C (lamp again) is not scheduled; the final comparison waits for it (section 6).
Sources: log `logs/20261202_session.md` §4-5, log `logs/20261203_session.md` §2-3, plan `reports/plans/20261202_fnumber_campaign_final_layout.md`,
claims C-73 / C-74 in `reports/claims.md`. Earlier history of every method: report `output_fnumber`.

## 1. Summary

The relay should deliver a converging beam of F-number about 17.8 at its output focus (expected value 17.78 ± 0.10,
from the optical design model in OpticStudio scaled by the value measured before the field lens went in). Several
independent ways of measuring it exist on this bench. On 1-2 Dec they disagreed by 1-2 %: two methods gave 17.79, one
gave 18.0-18.1. The layout will not change any more, so this campaign measures every method again, with the raw data
kept, so that a final report can state one value and the spread between the methods.

Run A (2 Dec, 15:55-21:59, white-light lamp, unattended) is done. Results (Figure 1):

- **Tilt calibration: 17.75 ± 0.10.** Tilting the beam with the deformable mirror and watching the focal spot move.
- **Cone scan: 17.81 ± 0.04 and 17.87 ± 0.04** (two scans, 5 hours apart). The width of the beam is measured
  at many distances from focus.
- **Defocus rate: 17.97 ± 0.04 and 17.95 ± 0.03** (two runs). The mirror adds known amounts of defocus and the focus
  is found with the camera each time.
- The two wavefront-sensor read-outs used by the defocus rate agree within 0.6 %.

The tilt calibration and the cone scan agree with each other and with the expected 17.78. The defocus rate is again
higher, by about 1 %, as predicted in the plan before the run; this morning the excess was about 1.5 %. The cause is
not known and the campaign was not designed to find it (that needs a hardware change). The frames at best focus for
the two image-based methods (OTF and PSF fit) were taken at 22:20, after a failure in the sequence; with the lamp
they are a record only, the laser run gives these methods.

**Run B (3 Dec, 14:32-19:58, HeNe laser, unattended) gives larger values with every method** (Figure 2): defocus rate
18.10 and 18.16, tilt calibration 18.11 ± 0.17, depth of focus 18.19 (exploratory), and 18.4-18.9 from the methods
that use the camera pixel size. Against run A with the same definitions: defocus rate +0.8 %, tilt calibration +2.0 %
(1.9 standard errors). The pupil size on the wavefront sensor did not change (0.03 %). On 1 Dec the defocus rate gave
the same value with both sources, so this difference was not expected. **It is not explained, and the run B values
are not used for a best value until it is.** Run C (lamp, same sequence) would tell whether the bench changed between
2 and 3 Dec or the source matters.

## 2. Glossary

| term | meaning | value / unit |
|---|---|---|
| F-number (F) | focal distance / beam diameter of the converging output beam, marginal rays | dimensionless |
| SHS | Shack-Hartmann wavefront sensor (Optocraft), placed in a pupil image; a lenslet array makes one spot per lenslet | - |
| lenslet pitch p | distance between neighbouring lenslets | 75 µm |
| rim radius R | radius of the illuminated pupil on the SHS, fitted on the raw spot pattern, in units of the lenslet pitch | lenslets |
| SHS curvature c | defocus of the wavefront measured by the SHS, as a curvature in the units of the SHS software | nm per lenslet² |
| GC1350 | camera at the output focus, on a motorised stage along the beam | pixel 4.65 µm |
| stage position x | position of the camera along the beam | mm |
| best focus | stage position where the spot is smallest (second moment r² of the spot, or sharpness) | mm |
| f_eff | effective focal length that converts a beam tilt at the SHS into a spot shift at the focus | mm |
| DM | deformable mirror ALPAO BAX699, used here to add defocus or tilt to the beam | - |
| Fizeau flat | the DM shape, measured with an interferometer on 4 Nov, that makes the mirror flat; every DM state is added to it | - |
| hold | keeping the DM at the Fizeau flat for 20 min before a measurement, so that its slow creep has settled | 20 min |
| SLS201 | Thorlabs white-light (halogen) lamp, through filter wheel position 1 | - |
| β (beta) | bias of the cone-scan fit found by simulation: the fit reads 0.5 % too fast, the result is divided by 0.995 | 0.995 |
| HeNe | helium-neon laser, 632.8 nm, single wavelength; through the same fibre and filter wheel as the lamp | - |
| filter wheel position | wheel with neutral-density filters in the source path; position 1 empty, 4 = optical density 2.27, 6 = 3.65 | - |
| c interpolated / c during | two ways to assign the SHS curvature to a defocus state: interpolated between readings before and after the camera scan, or read during the scan; with the HeNe only the first is possible (the SHS and the camera need different filters) | - |
| F_def, F_scale | depth-of-focus fit: F from the rate at which the spot defocuses along the stage (F_def, independent of the pixel size) and from the size of the spot on the camera (F_scale, depends on the pixel size) | - |
| OTF cut-off | highest spatial frequency transmitted to the camera, 1 / (wavelength × F) | cycles per mm |
| χ²_red | reduced chi-square of a fit: about 1 when the model describes the data within their noise | - |
| ± | one standard error of the fit or of the mean, statistical only, unless stated | - |

## 3. Methods (what each measures and on which scales it depends)

**Pupil rim (M1).** Twenty raw SHS frames with the DM flat. The bright pupil is fitted with an elliptical disc on the
grid of lenslets; R is its area-equivalent radius. R is needed by the defocus-rate and tilt methods. It gives an
F-number by itself only through the focal length of the SHS collimator, which is not measured (nominal 50 mm):
F = 50 mm / (2 R p). It is shown as a reference, not as a measurement.

**Cone scan (M2).** The camera moves from 18 to 50 mm behind focus in 1 mm steps, 5 frames per step. At each step the
diameter of the defocused beam is measured. The diameter grows linearly with the distance from focus, with slope
1/F. The edge of the beam is fitted with a diffraction (Fresnel) model of the lamp spectrum, which uses the whole
profile and not one threshold. A simulation of scans of known F with the measured pupil shows that the fit reads
0.5 % too fast (β = 0.995); the results here are divided by β. Depends on the camera pixel size, the stage scale and
the edge model.

**Defocus rate (M3).** The DM adds 16 known defocus states (from -200 to +200 nm, repeated, random order, after a
warm-up state that is not used). For each state: the SHS measures the curvature c and the camera finds best focus by
scanning the stage. The best-focus position moves linearly with c. For a beam of F-number F and a pupil of radius R
lenslets, geometry gives dx/dc = 8 F² R² (in the units above, so F = sqrt(|dx/dc| / 8) / R). It does not use the camera
pixel size or the collimator, but depends on the stage scale and on the gain of the SHS (how much curvature the
SHS reports for a true curvature). From this campaign c is read at every stage position during the scan ("c during",
primary); the older definition interpolates c between readings before and after the scan (cross-check).

**Tilt calibration (M4).** The DM adds known tilts (±300 and ±600 nm, both axes, 36 states). The SHS measures the
tilt from its raw spot shifts and the camera measures the shift of the focal spot. The ratio is the effective focal
length f_eff, and F = f_eff / (2 R p). It uses neither the stage nor an edge model.

**SHS read-outs check (S1).** The SHS software gives a fitted wavefront map; the same frames also give raw spot
shifts. With 9 defocus states (±200 nm), the curvature from the maps is compared with the curvature from the raw spots. A
ratio of 1 means the two read-outs share one scale.

**Depth of focus (M5).** With the laser only (the model is monochromatic). The camera takes 20 frames at each of 121 positions over ± 3 mm around focus. A diffraction model of the spot (elliptical pupil, Gaussian apodisation, low-order aberrations) is fitted to all images together: the rate at which the spot defocuses along the stage gives F_def (stage scale and wavelength only), the size of the spot gives F_scale (camera pixel size). On 30 Oct the apodisation model alone moved the result by 3-6 %, so this method is exploratory.

**OTF / PSF fit (M6).** 500 frames at best focus; the cut-off of the optical transfer function and a fit of the spot
shape give F. The lamp spectrum is not measured, so with the lamp this is a check only; the HeNe laser (run B) is
the primary source.

## 4. Run A: results (2 Dec 2026, SLS201 lamp, filter wheel 1)

**Tilt calibration and cone scan agree with the expected 17.78; the defocus rate is 1 % higher (Figure 1, Table 1).**

![Figure 1. Output F-number per method, run A of 2 Dec 2026 (blue, SLS201 lamp, filter wheel 1, field lens in, log 20261202 §5.2) and earlier values of 1-2 Dec with the same lamp (orange, log 20261202 §2, claims C-73 and C-74). Each row is one measurement; dots with bars are measurements with a statistical standard error; open squares have no error bar (pupil rim: depends on the nominal 50 mm collimator, not a measurement of F; cone scan of 1 Dec: mean of two scans). Cone scans are the Fresnel-fit value divided by 0.995 (simulated fit bias). The grey band is the value expected from the OpticStudio model, 17.78 ± 0.10. Look at the two groups: tilt calibration and cone scan inside the band, defocus rate to the right of it. Conclusion: the defocus rate reads about 1 % above the other two methods, less than this morning.](fig/fig_runA_fnumber.png)

Table 1 lists each measurement of run A: method, data set, F-number, statistical error. Values from the analysis
programs named in log 20261202 §5.2; the cone-scan correction by β is my own division.

| method | data set (time) | F | ± (statistical) | notes |
|---|---|---|---|---|
| Pupil rim A1 | 20 SHS frames (16:37) | 17.864 | - | R = 18.6599 ± 0.0012 lenslets (sd of 20 frames); nominal collimator |
| Pupil rim A2 | 20 SHS frames (21:57) | 17.859 | - | R = 18.6642 ± 0.0014; +0.02 % in 5 h |
| Cone scan A1 | 18-50 mm, 33 positions (16:39) | 17.81 | 0.04 | fit 17.724 ± 0.036 / 0.995 |
| Cone scan A2 | same (21:49) | 17.87 | 0.04 | fit 17.778 ± 0.040 / 0.995; A1 → A2 +0.3 % (1.0 standard errors) |
| Defocus rate, run 1 | 16 states (16:46-17:58) | 17.965 | 0.041 | c interpolated: 17.955 ± 0.044 |
| Defocus rate, run 2 | 16 states (20:16-21:29) | 17.947 | 0.027 | c interpolated: 18.008 ± 0.042 |
| Tilt calibration | 36 states (18:19-19:26) | 17.747 | 0.099 | f_eff = 49.67 ± 0.28 mm; ±600 nm only: 17.714 |
| SHS read-outs (S1) | 9 states (19:46) | - | - | ratio 0.9944 ± 0.0021 (morning: 0.9994 ± 0.0023) |

Remarks:
- The two defocus-rate runs, 2.5 hours apart, agree within 0.1 %. Their mean is about 0.5 % below this morning's run
  T2 (18.054 ± 0.029). The pupil radius did not change (0.06 %), so the difference is in the measured slope dx/dc.
- The excess of the defocus rate over the other two methods is about 1 % (0.5-0.8 % over the cone scans, 1.2 % over the tilt calibration; own division of the values in Table 1);
  in T2 it was about 1.5 %. The plan predicted 1-2 %, with no hardware change.
- The pupil rim values (17.86) depend on the nominal collimator focal length and are not used for F.

## 5. Run B: results (3 Dec 2026, HeNe laser)

**Every method gives a larger F-number with the laser than with the lamp the day before (Figure 2, Table 2).**

How it was run (log 20261203 §2): the user swapped the lamp for the HeNe laser and cleaned dust from the injection fibre;
morning routine (DM flat, SHS settling, 37 min); then the same sequence as run A, with the camera at the output focus
reading through filter position 6 and the SHS through position 1 (the wheel turns between the two), plus the two
laser-only methods: a through-focus stack of 121 positions over ± 3 mm (M5) and 500 frames at best focus (M6). Two
sequence faults, both handled during the run: the focus stage had lost its reference with the overnight power-off (it
was homed and the run resumed, no data lost), and one pupil-rim measurement ran through the dark filter and failed
(it was repeated 5 min later, at the right filter, with the DM still flat).

![Figure 2. Output F-number per method, run A (blue: 2 Dec 2026, SLS201 lamp, filter wheel 1) and run B (red: 3 Dec 2026, HeNe laser 632.8 nm, SHS at filter wheel 1, focus camera at wheel 6), field lens in, final layout (logs 20261202 §5.2 and 20261203 §3). Dots with bars: statistical standard error; open squares: no error bar shown (pupil rim: depends on the nominal 50 mm collimator; depth of focus: exploratory, model systematic 3-6 %; OTF and PSF: pixel-scale methods, PSF fit poor). Defocus rate: same definition (c interpolated) for both runs. Lamp cone scans corrected for the simulated fit bias (divided by 0.995); the HeNe cone scan is uncorrected and a record only. Grey band: expected from OpticStudio, 17.78 ± 0.10. Look at the red points: all to the right of the blue ones of the same method. Conclusion: with the laser every method reads 0.8-2 % higher; the cause is open.](fig/fig_runB_fnumber.png)

Table 2 lists each measurement of run B: method, data set, F-number, statistical error. Values from the analysis
programs named in log 20261203 §3; the tilt-calibration error is my own scaling of the f_eff error.

| method | data set (time) | F | ± (statistical) | notes |
|---|---|---|---|---|
| Pupil rim, 4 times | 20 SHS frames each (14:32, 18:05, 18:18, 19:56) | 17.862-17.867 | - | R = 18.6619 / 18.6577 / 18.6583 / 18.6562 lenslets (sd 0.003-0.004); run A 18.660-18.664; nominal collimator |
| Defocus rate, run 1 | 16 states (14:56-15:51) | 18.096 | 0.083 | c interpolated; residual 83 µm; run A same definition 17.955 |
| Defocus rate, run 2 | 16 states (18:37-19:31) | 18.160 | 0.066 | c interpolated; residual 65 µm; run A 18.008 |
| Tilt calibration | 36 states (16:13-17:15) | 18.111 | 0.168 | f_eff = 50.70 ± 0.47 mm (run A 49.67 ± 0.28); ±300 nm only 17.57, ±600 nm only 18.26 |
| SHS read-outs (S1) | 9 states (17:15-17:45) | - | - | ratio 0.9916 ± 0.0029 (run A 0.9944 ± 0.0021) |
| Cone scan (record only) | 18-50 mm, filter 4 (19:51) | 18.56 | 0.08 | edge fit not valid with the laser; focus 11.25 mm, residual 5.2 µm (lamp 2.5-2.7) |
| Depth of focus (exploratory) | 121 positions, ± 3 mm (18:06) | 18.19 | - | mean of the two axes of F_def; long axis 17.78; fitted pupil 4.4 % elliptical, not seen by the SHS; F_scale 17.87; χ²_red 2.2 |
| OTF cut-off | 500 frames at best focus (18:16) | 18.42 | - | fit of the cut-off, median over directions; threshold estimate 19.17; depends on the pixel size |
| PSF fit | same frames | 18.89 | - | mean of the axes; χ²_red 432: the model does not describe the spot |

Remarks (own divisions of the values in Tables 1 and 2):
- Same definition, lamp to laser: defocus rate +0.8 % (means 17.98 and 18.13), tilt calibration +2.0 % (1.9 standard
  errors). The pupil radius changed by less than 0.04 % and the two SHS read-outs agree as on 2 Dec, so neither the
  pupil nor the SHS map scale explains it.
- On 1 Dec the defocus rate gave lamp / laser 0.9965 ± 0.003 (claim C-73), i.e. no source dependence; on 3 Dec the ratio
  is about 0.99. The tilt calibration, which uses neither the stage nor an edge model, moved more than the defocus rate.
- The laser data scatter more: focus residuals 65-83 µm against 42-44 µm with the lamp (same definition).
- The three image-based methods (depth of focus, OTF, PSF) are new on this layout. They depend on models (apodisation,
  pixel size) whose systematics are several per cent and are not yet validated with this pupil; they are shown, not
  used.
- The cause of the lamp / laser difference is not investigated yet. Run C (lamp again) would separate a change of the
  bench between 2 and 3 Dec from a dependence on the source.

## 6. Still to do

- Run A: the 500 frames at best focus (22:20, log 20261202 §5.1) are kept, not analysed (lamp spectrum not
  measured). The near-side cone scans (0-11 mm) were taken but their analysis is not
  validated and is not reported.
- Run B: done (section 5). Its difference from run A (0.8-2 %, all methods) is open: a systematic check of the
  possible causes comes before any explanation.
- Run C (lamp again): repeatability of run A after the laser run.
- Part 2: comparison of the methods through the scales they do not share (plan §5), one best value, the open
  discrepancy of the defocus rate.
