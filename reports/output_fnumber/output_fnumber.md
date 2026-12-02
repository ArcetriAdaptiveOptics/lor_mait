# Output F-number of the LAS: measurement methods, results, model comparison and DM-mask sizing

*Report — status 2 Dec 2026 · sources: session logs 21 Oct – 2 Dec 2026 · prepared with Claude (Anthropic) from the bench logs*

*2 Dec 2026 (log 20261202 §1-2.5): new section 4.15, tests of the 1.6 % between the defocus rate and the cone scan with the field lens. **A tilt calibration that uses neither the stage nor a beam-edge model gives F/17.79 ± 0.08; the cone scan of 1 Dec corrected for the simulated bias of its edge fit (0.5 %) also gives 17.79.** The defocus rate, repeated with the wavefront sensor read during the camera scan, gives 18.05-18.10: the mirror creep is not the main cause; its excess appeared between 11 and 25 Nov (field lens in, SHS and output camera swapped) and is not explained. **Best value with the field lens: F/17.79**, 0.5 % above OpticStudio 17.71 and inside the expected 17.78 ± 0.10. The hypotheses at the end of 4.14 are replaced by the reading of 4.15.*

*1 Dec 2026 (log 20261201 §2): new section 4.14, field lens in, **SLS201 lamp**. The defocus rate gives **F/17.99 ± 0.05**, confirming the HeNe 18.06 with a second source (ratio 0.9965 ± 0.003). The cone scan with the Fresnel fit, now valid with the lamp, gives **F/17.69 and 17.72** (two scans), on OpticStudio (17.71) and inside the expected 17.78 ± 0.10. **The two methods disagree by 1.6 %** with the field lens, while they agreed without it (11 Nov); not decided, hypotheses in 4.14.*

*26 Nov 2026 (log 20261126 §2): new section 4.13. **OpticStudio cross-check of the expected value with the field lens: the design model gives F/17.71 by three methods; with the lens as built (acceptance test of the supplier) F/17.66. Scaled to the bench through the value measured without the lens (17.0, same DM mask), the bench is expected at 17.78 ± 0.10; the measured 18.06 is 1.6 % slower, 1.2-1.4 uncertainties: consistent.** Correction to 4.12: the "F along the two axes 17.9 / 18.2" is withdrawn as a per-axis F-number (see 4.13).*

*25 Nov 2026 (log 20261125 §3): new section 4.12. **With the field lens the output F-number from the defocus rate is F/18.06 ± 0.03 (statistical) ± about 0.2 (systematic, mostly the SHS gain)**, HeNe, two runs that agree. It is 2.0 % slower than OpticStudio 17.71, but the model value is 1.6 uncertainties away and is not excluded. The provisional SHS-pupil estimate of 18 Nov (≈ 18.0) is confirmed.*

*18 Nov 2026 (log 20261118 §5, §11): new section 4.11, **field lens in**. The beam at the output is clean, with one focus and no astigmatism. With the HeNe laser the cone scan does **not** give a reliable F-number (diffraction rings, non-uniform pupil): the edge methods give 18.3-18.9 depending on the method and the range. Provisional own estimate from the SHS pupil: **F ≈ 18.0**, about 1.6 % slower than the OpticStudio value 17.71 (≈ 1.6 sigma of the SHS scale): **not decided**. A measurement that does not use the beam edge (defocus rate) is planned.*

*12 Nov 2026 (log 20261112 §2): new section 4.10. A mask with five holes on the DM gives four small beams; their
separation on the output camera grows along straight lines with the stage position, and compared with their
separation on the SHS it gives the full-pupil F/16.98 and F/17.14 on the two axes (provisional; the two axes differ
by 0.9 %, a systematic effect not yet explained). Consistent with the 17.0-17.1 of 11 Nov.*

*11 Nov 2026 (log 20261111 §2-5): new section 4.9. (1) The model-free measurement asked by the review (focus shift per nm of defocus commanded with the DM) gives **F = 17.0 ± 0.1**; it excludes neither 16.89 nor 17.2. (2) The lamp cone scan, repeated seven times, repeats to 0.04 % in one mirror state, but its F/# changes by 0.6 % between the two DM flats (17.09 and 16.99) for a reason not understood. (3) **The 17.17 of the 6 Nov lamp scan is not reproduced**: that scan started 1.5 min after a DM command (a scan started 1 min after a command is biased by 0.7 % today) and should no longer be quoted as the cone-scan value (C-65 history, C-67, C-68).*

*10 Nov 2026 (corrections in the open after the independent review `review/review_20261109_output_fnumber.md`,
findings R-20261109-01 to -04, -06, -11, proposal P1; numbers recomputed by our own sessions, log 20261110 §4, scripts
`data/20261110/p1_pitch/shs_fnumber_recompute.py` -> `shs_fnumber_recompute.out` / `.json` and
`data/20261110/p1_pitch/pitch_check.py` -> `pitch_check.out`). What changed, in plain words:*
*(1) **Every F/# measured with the SHS was 1.05 % too slow.** To convert the pupil diameter from camera pixels to
lenslets, the old scripts assumed that one lenslet spans 3008 / 137 = 21.956 pixels; it spans 75 µm / 3.45 µm =
21.739 pixels nominally, and 21.728 ± 0.005 pixels measured today on the 6 Nov frames. All SHS F/# values are
multiplied by 0.98961: 6 Nov lamp 17.45 -> **17.27**, laser diode 17.53 -> **17.35**; older values rescaled the same
way (frames not re-measured). The SHS and the cone scan now agree within 0.6 %, instead of the SHS being 1.6 % slower.
(2) **The SHS marginal-ray F/# is now taken from the rim fit** (user decision, 10 Nov): F/17.13 (lamp) and F/17.14
(diode).*
*(3) **"F/17.2 ± 0.35" is withdrawn as a best value**: the 20 corrected values were not 20 independent measurements, and
the laser-diode correction used a pupil profile that does not describe the beam during that scan. It is replaced by a
table of the lamp estimates, each with the absolute scale it depends on (4.8.5): the methods that locate the rim of
the beam directly give F/17.04-17.17 (17.37 on the half of the scan nearest to focus, where the method is weakest); the
methods that need a simulated correction spread over 16.98-17.57.
**The decision is unchanged: no new mask cut.** A measurement that needs no beam model (defocus rate on the SHS,
review proposal P2) was attempted on 10 Nov but could not be measured: the DM did not act (its driver was off), so it is still to do (log 20261110 §3).*
*(4) The uncertainty budget (3.4) now carries the stage scale (catalogue 0.6 %; first interferometer check 10 Nov).
Changed sections, each with a dated note: 1, 2.3, 3.1, 3.4, 4.1, 4.2, 4.3, 4.6, 4.7, 4.8 (introduction, 4.8.1,
4.8.2, 4.8.5, 4.8.7), 5, 6.3, 6.4, 7, 8.
Old values are kept, struck or marked "superseded (10 Nov 2026)".*

*8 Nov 2026 (from log 20261107 §6 and log 20261108 §2, stored data only, no new bench measurement): new section 3.9
(what each F/# method calls the "edge" of the beam; the F/# of this report is the geometric marginal-ray F/#, as the
OpticStudio working F/#) and new section 4.8 (why the estimates disagree: inventory, simulation of a beam of known F/#
with the measured pupil profiles, the window dependence, the pupil rim, the literature, next steps). **New best value
for the current mask: F/17.2 ± 0.35 (±2 %)** *(withdrawn 10 Nov, see above)*, against the target 16.89; it replaces the "F/17.17 / 17.16 with a ±3-5 %
systematic" of 6 Nov and the F/17.1 ± 0.3 written in log 20261107 §6. The 6 Nov reading of the window dependence
(hypothesis "the profile changes shape along the cone", 4.7) is superseded: the exposure changes are ruled out, the
most likely cause is the Fresnel fit trading blur against radius on images with rings. Summary (1), glossary (2.3: a
correction; 2.4 new), 3.3, 3.4, 4.7, 6.3, 7, 8 carry dated notes; older values are kept and marked.*

*6 Nov 2026: the cone scan with the current mask, awaited since 30 Oct, was done twice, with the SLS201 lamp and with a
new 632 nm laser diode (new 4.7; log 20261106 §10, §18): the global Fresnel fit gives **F/17.17 and F/17.16**, 1.6-1.7 %
slower than the target 16.89, but the F/# fitted in 10 mm windows of the same scans spans 16.8-17.7 (lamp) and 15.9-17.8
(diode), so the method carries a systematic of at least ±3-5 % on these beams, larger than the offset being judged.
The summary (1), the recommendation (6.3) and the open points (7) are rewritten accordingly: **still no new mask cut**;
the next decision point is the field lens. New: a glossary of the quantities used in 4.7 (2.3), the window test as part
of the Fresnel method (3.4), the pupil-quality measurement on the SHS and its dependence on the source (3.1, 4.7). Older
sections unchanged.*

*30 Oct 2026, afternoon: added the depth-of-focus (phase-diversity) F/# method (3.8), validated on synthetic data and
on the 28 Oct scan of the 23 mm ring, and its result for the current mask (4.6): **F/16.7-17.2** from the defocus rate
(~16.9 after the bias found on the known case), 16.85 from the PSF scale, own analysis (log 20261030 §2, §5). This does
not support the morning's "mask likely ~3 % too small": the recommendation of 1 and 6.3 is **revised** to "do not cut
the 20.8 x 23.4 mm mask yet; the broadband cone scan with the current mask decides". Open points (7) updated.*

*30 Oct 2026, morning: revised after the independent review `review/commento_report_output_fnumber.md`. Corrected: the standoff
prediction of 6.2 (1.086 / 1.170, not 1.076 / 1.163); the choice of calibration in 6.3 (the membrane calibration is now
preferred, F ≈ 17.4 expected); the OTF comparison (3.5, fast axis); the ring vs membrane gap (5); added an uncertainty
budget (3.4), the depth-of-focus method (7) and the dimension convention (V x H throughout).*

**Conventions.** Mask and beam sizes are given as **V x H**: V vertical (perpendicular to the plane of incidence on the
DM), H horizontal (in the plane of incidence on the DM, which is also called the plane of reflection in the logs; the
two names mean the same plane). "tan" = H, "sag" = V. The sphere distance is 603.91 mm in the design and 603.87 mm as
built (FARO, log 20261023 §11c); models after 26 Oct use the as-built value. F/# = 1/(2 tan θ) of the marginal ray;
at F/16 it differs from 1/(2 sin θ) by ~0.05 %.

**Which F/# (8 Nov).** Throughout this report "F/#" means the **geometric marginal-ray F/#**: the cone traced by the
rays through the rim of the pupil stop, which is what OpticStudio reports as the working F/# (WFNO) and what the target
16.89 refers to. Several bench methods define the edge of the beam differently and read a different number on the
same beam (section 3.9); in 4.8 they are converted to the marginal-ray F/# by simulation. The MORFEO calibration unit
is reported to need the F/# within ±1 % (secondary source, 4.8.6), so the definition must be stated with every value.

## 1. Summary

The LAS test source must reproduce the MORFEO output beam at the LO WFS: **F/17.7 with the field lens, at 1.5 µm**. On
the bench, aligned with the HeNe and without the field lens, the same mechanics give **F/16.89** (OpticStudio), which
is the bench target throughout this report. Between 21 and 28 Oct the output F/# was measured with five methods
and four different pupil stops; a new DM mask sized from these measurements was mounted on 28 Oct.

Current best value for each configuration (all at the output focus, no field lens):

| pupil stop | date | best method | bench F/# | OpticStudio F/# | bench / model |
|---|---|---|---:|---:|---:|
| circular mask 19.3 mm on the flat, sphere at 660 mm (old geometry) | 22 Oct | SHS, 50 % edge | ~~14.42~~ **14.27** (10 Nov: lenslet pitch corrected, × 0.98961) | 13.43 | ~~+7.4 %~~ **+6.3 %** |
| circular mask 19.3 mm on the flat, final-design geometry | 26 Oct | SHS, 50 % edge (pupil not sharply imaged) | ~~19.44~~ **19.24** (10 Nov: × 0.98961) | 17.62 | ~~+10.3 %~~ **+9.2 %** (biased, see 4.2) |
| retaining ring 23 mm on the flat | 27 Oct | cone scan + Fresnel fit, LED | **15.82** | 14.78 | **+7.0 %** |
| DM membrane 22.5 mm (no mask) | 28 Oct | cone scan + Fresnel fit, halogen | **15.86** | 15.11 | **+5.0 %** |
| design mask 19.7 x 20.6 mm (V x H), 2-3 mm off the membrane | 28 Oct | cone scan + Fresnel fit, halogen | **18.09** | 16.89 (mask *on* the membrane) | not comparable (standoff not in the model) |
| **new mask, 20-20.5 x 22-22.5 mm (user estimate; to be confirmed), same standoff** | 28-29 Oct | SHS, 50 % edge | ~~17.34-17.58 (SHS scale), 17.45 after the final centring~~ **17.16-17.40 (SHS scale), 17.27 after the final centring** (10 Nov: × 0.98961, frames not re-measured); 16.6-17.3 on the cone scale (own scaling of 17.58; unchanged by the correction, which cancels in the ratio of two SHS values) | 17.71 for a 19.2 mm / 16.89 for a 20.135 mm circular stop on the DM | not comparable (mask shape and standoff not in the model) |
| same, DM on the GC flat | 30 Oct | depth of focus, HeNe (own analysis, 3.8) | **16.72-17.17** from the defocus rate (~16.9 after the known-case bias); 16.85 from the PSF scale | as above | as above |
| same, DM on the Fizeau flat | 6 Nov | cone scan + Fresnel fit, SLS201 lamp (4.7) | **17.17** (10 mm windows: 16.8-17.7) | as above | as above |
| same, DM on the SHS flat of 6 Nov | 6 Nov | cone scan + Fresnel fit, 632 nm laser diode (4.7) | **17.16** (10 mm windows: 15.9-17.8) | as above | as above |
| same, DM on the Fizeau flat (10 Nov: row added, R-20261109-11) | 6 Nov (recomputed 10 Nov) | SHS pupil: **rim fit** (marginal ray) / 50 % edge, lenslet pitch measured (3.1, 4.7) | **17.13** / 17.27 (lamp); **17.14** / 17.35 (laser diode); SHS scale: collimator 50 mm nominal, ±1 % | as above | as above |
| ~~**same, both 6 Nov scans, all estimators**~~ *(superseded 10 Nov 2026, see next row)* | ~~7-8 Nov (stored data)~~ | ~~5 estimators x 2 sources, each corrected to the marginal-ray F/# by simulation (4.8)~~ | ~~**17.2 ± 0.35** (band 16.8-17.6)~~ | ~~16.89 (target)~~ | ~~+1.8 %, inside the band~~ |
| **same, lamp only, every estimate with its own scale (10 Nov)** | 6 Nov lamp data (+ HeNe 30 Oct) | table of 4.8.5: Fresnel fit (whole scan, far half), SHS rim fit, simulation-corrected estimators, depth of focus | **17.04-17.17** from the methods that locate the rim directly (17.37 on the near half of the scan); 16.98-17.57 after simulated corrections; 16.7-17.2 depth of focus (HeNe) | 16.89 (target) | +0.9 % to +1.7 % for the direct methods; not a single best value |
| **same, DM on the SHS flat / Fizeau flat (11 Nov)** | 11 Nov | defocus rate with the DM and the SHS (model-free, 4.9.1-4.9.2); seven lamp cone scans + Fresnel fit (4.9.3) | **17.0 ± 0.1** (defocus rate); **17.09 / 16.99** (cone scan, SHS flat / Fizeau flat; repeatability 0.007); the 17.17 of 6 Nov not reproduced | as above | +0.6 to +1.2 %, uncertainty of the same size |
| **same mask geometry, 5-hole mask, DM on the Fizeau flat (12 Nov)** | 12 Nov | four-beam separation on the GC1350 against the SHS (4.10; provisional) | **16.98 / 17.14** on the two axes (0.9 % apart, unexplained) | as above | as above |

| **field lens in, same DM mask, DM moved x-y (18 Nov)** | 18 Nov | SHS pupil 50 % edge (provisional); HeNe cone scan not valid (4.11) | **≈ 18.0** (17.91 / 18.01; SHS scale ±1 %) | 17.71 (field lens, 632.8 nm) | ≈ +1.6 %, not decided |
| **field lens in, SLS201 lamp, DM Fizeau flat (1 Dec)** | 25 Nov / 1 Dec | defocus rate (4.12 HeNe, 4.14 lamp); lamp cone scan + Fresnel fit (4.14) | **17.99 ± 0.05** (defocus rate, lamp; HeNe 18.06 ± 0.03); **17.69 / 17.72** (cone scan, two scans) | 17.71 (design lens), 17.66 (as built) | defocus rate +1.6-1.9 %; cone scan 0.0 to +0.3 %; the methods differ by 1.6 %, not decided |
| **field lens in, SLS201 lamp, DM Fizeau flat (2 Dec)** | 1-2 Dec | tilt calibration (4.15, new: no stage, no edge model); cone scan of 1 Dec corrected for the Fresnel-fit bias; defocus rate with c read during the scan | **17.79 ± 0.08** (tilt); **17.79** (cone, corrected); 18.05-18.10 (defocus rate, excess unexplained) | 17.71 (design lens), 17.66 (as built) | **+0.5 % (+0.7 % as built)**, inside the expected 17.78 ± 0.10; best value 17.79 |
Target: **F/16.89** (HeNe, no field lens). Errors of single fits are statistical; systematics are discussed per method.

*Note (8 Nov): the rows of this table are not all the same quantity.* Only the Fresnel-fit rows estimate the
marginal-ray F/# directly. The "SHS, 50 % edge" rows (14.42, 19.44, 17.34-17.58) measure the half-height diameter of
the pupil image: on our apodised pupil this reads 0.4 % (lamp) to 1.3 % (laser diode, HeNe) slower than the marginal ray
from the profile alone (own simulation, log 20261107 §6), on top of the ±2 % scale of the SHS collimator (3.1). The
cone-scan 50 % edge and second-moment values elsewhere in the report read 2-8 % slower (3.9, 4.8). The values are kept
as measured; 4.8 gives the conversion.

*Note (10 Nov 2026):* every SHS value of this report computed before 10 Nov used a lenslet size of 21.956 camera
pixels instead of the measured 21.728 (3.1): the SHS diameters were 1.05 % too small and the SHS F/# 1.05 % too slow.
In the table and in the tables of 4.1-4.7 the old values are struck and the corrected ones (× 0.98961) written next to
them; where a value is quoted in running text without a correction, multiply it by 0.98961. The 22 Oct and 26 Oct
bench / model gaps were recomputed from the corrected SHS values and the model values of the same rows (14.27 / 13.43
= 1.063; 19.24 / 17.62 = 1.092; own arithmetic). From 10 Nov the SHS marginal-ray F/# is the **rim fit** (4.8.4), not
the 50 % edge.

- The reference method is the **cone scan with a Fresnel/Debye diffraction fit of the beam edge** (camera on a
  motorised stage in the converging beam): straight-line residuals 0.4-1.6 µm RMS on the round stops, independent of the
  assumed source spectrum to 0.2 % on round stops (1.2 % on the elliptical design mask). All fixed-level edge
  estimators give a too-slow F/# by 2-5 % (log 20261027 §11, log 20261028 §11.3). Estimated total uncertainty of a
  single Fresnel value ±0.5-1 % (section 3.4); the ± quoted in the tables are statistical only.
- The SHS pupil diameter (F = 50 mm / D) depends by ±2 % on how sharply the stop is imaged on the lenslets, and the
  focal length of its collimator is not characterised (log 20261026 §10). *(10 Nov: all SHS F/# before 10 Nov were
  also 1.05 % too slow because of a wrong lenslet size in pixels; corrected, 3.1.)*
- OTF cut-off and a 2-D PSF fit, tried on 28 Oct, bracket the cone value but are not precise enough to decide
  (log 20261028 §7, §9).
- **The bench is 5-7 % slower than OpticStudio for the same stop.** The relay after the intermediate focus (sphere
  radius and position, extraction 905 mm vs 904.3 mm) matches the model; the OAP focal length and the beam size
  before OAP2 explain ~2.7 % at most (own estimate); **~4 % is unexplained** (log 20261027 §13).
- The design mask (19.7 x 20.6 mm, V x H) stops down 5-7 % more than designed and gives a 6-9 % elliptical beam, because it
  sits 2-3 mm in front of the membrane and is crossed twice at 15° incidence (log 20261028 §10-11).
- A new mask, **20.2 x 22.8 mm (V x H)**, was sized from the bench measurements and
  mounted on 28 Oct. The SHS shows a round pupil (axis ratio 1.007) and F/~~17.58~~ 17.40 (10 Nov, pitch corrected)
  on its own scale (log 20261028 §12).
  Size of the mask as cut: **20-20.5 x 22-22.5 mm (user estimate, 29 Oct evening; to be confirmed by the mechanic)**; the 28 Oct log has 20.2 x 22.8 mm (size given for the cut) and 20.4 x 23.1 mm
  was recalled earlier on 29 Oct (log 20261029 §5, §15).
- 29 Oct, new DM mount and centring: SHS F/17.55 -> 17.34 -> 17.45 between grabs, 17.46 at the end of the day
  (10 Nov, pitch corrected: 17.37 -> 17.16 -> 17.27, 17.28); the
  pupil size changed by up to 1.2 % with DM + mask moved together, cause not identified (log 20261029 §4, §14).
- 30 Oct, a new and independent method: the **depth of focus** of the HeNe spot along the stage (a phase-diversity
  fit of 121 through-focus images, section 3.8) gives, for the current mask, **F/16.72** with a free Gaussian pupil
  apodisation and **F/17.17** with the apodisation measured on the SHS; the PSF size gives 16.85. On the 28 Oct
  scan of the 23 mm ring, a case where the cone scan gives 15.82, the same fit came out 1.1 % fast; correcting for it
  gives **~16.9** (own analysis, log 20261030 §2, §5). Its main systematic, the apodisation model, is ~3-6 %.
- **6 Nov, cone scan with the current mask, two sources (4.7).** The global Fresnel fit gives **F/17.17 with the
  SLS201 lamp and F/17.16 with the 632 nm laser diode**: the beam is 1.6-1.7 % slower than the target 16.89, the same
  with a broadband and a narrowband source. But fitting the same scans in 10 mm windows of stage travel gives
  16.8-17.7 (lamp) and 15.9-17.8 (diode): the result depends on the part of the cone used, by ±2.5 % to ±5 %, which
  is larger than the 1.7 % offset from the target and much larger than the ±0.2 % budget of the round stops. The
  window dependence is therefore not caused by the lamp spectrum; own reading: the beam profile changes shape along
  the cone (apodised pupil, coherent fringes), which the Fresnel model does not follow (hypothesis C-56). The SHS
  gives F/~~17.45~~ (lamp) and ~~17.53~~ (diode) on its own scale, ~~1.6 % slower than the Fresnel value as on 26 Oct~~.
  *(8 Nov: the "own reading" is superseded by 4.8.3; the "±3-5 % systematic" is replaced by the ±2 % below.)*
  *(10 Nov: with the measured lenslet size the SHS gives 17.27 (lamp) and 17.35 (diode) at the 50 % edge, and
  17.13 / 17.14 from the rim fit; against the Fresnel 17.17 this is 1.006 and 0.998 for the lamp: **the SHS and the cone
  scan agree within 0.6 %**, not "1.6 % slower" (3.1, 4.7).)*
- **7-8 Nov, why the estimates disagree (4.8, stored data only).** The 45 F/# estimates made since October differ
  mostly because each method puts the "edge" of the beam in a different place (3.9). Our pupil is brighter in the
  centre than at the rim and has a central shadow; on such a beam the half-height edge reads 3-5 % slower and the
  second-moment width 5-8 % slower than the marginal ray, while the Fresnel fit finds the marginal ray. A simulation of
  a beam of known F/# with the measured pupil profiles, analysed with the bench programs, reproduces these offsets
  (within 0.5 % for the laser diode, about 1.5 % for the lamp). The window dependence of 6 Nov is **not** caused by the
  exposure changes during the scans (nor by darks, flux drift, saturation or smear); most likely the Fresnel fit trades
  the fitted blur against the radius on images with rings. Each estimator corrected by its simulated offset, with a pupil
  rim as sharp as the SHS shows (≤ 0.01 of the radius), gives ~~**F/17.2 ± 0.35 (±2 %)**: 1.8 % slower than the target
  16.89, which lies inside the band; so does the 17.4 of the membrane calibration~~. With today's methods the bench cannot
  tell 16.9 from 17.2; a forward-model fit of the whole image stack and cleaner images (dust) are the next steps.
  *(Superseded 10 Nov 2026, review R-20261109-02 to -04.)* **10 Nov: the "F/17.2 ± 0.35" is withdrawn.** In plain
  words: each corrected value was the bench Fresnel value multiplied by how well the simulation matched the bench for
  that estimator, so the 20 values restated one measurement 20 times instead of being 20 measurements; and the laser-diode
  scan was corrected with a pupil profile recorded an hour earlier in another source and mirror state, so it is a test
  of the method, not a second measurement. "Within 0.5 % for the laser diode" above is therefore **not supported**. What
  remains is the lamp table of 4.8.5: F/17.04-17.17 from the methods that locate the rim directly (cone scan with the
  Fresnel fit, far half and whole scan; SHS rim fit), 0.9-1.7 % slower than the target, with the scales of the stage
  (up to 0.6 %, 3.4) and of the SHS collimator (±1 %) not yet verified.
- **Decision: still no new mask cut.** *(Pending until 6 Nov: "the broadband cone scan with the current mask
  decides".)* The scan was made, but its systematic (±3-5 %) does not allow to tell 16.9 from 17.4. The indicators
  now read: Fresnel 17.16-17.17, depth of focus ~16.9 (HeNe, 30 Oct), membrane calibration 17.4 (6.3), SHS ~~17.45~~
  (10 Nov: 17.27 at the 50 % edge, 17.13 rim fit). The
  next decision point is the field lens (requirement F/17.7; model F/17.71 at 632.8 nm, ~F/18.0 if the bench stays
  1.7 % slow, own scaling), and a Fresnel fit with the measured pupil profile of the source (7). *8 Nov: the decision
  stands with the corrected value F/17.2 ± 0.35 (±2 %), which still does not separate 16.89 from 17.4; the offline
  forward-model fit (4.8.7) comes before any new cut.* *10 Nov: the decision stands (no new cut) on the lamp table of
  4.8.5 (F/17.04-17.17 from the direct methods; the SHS now reads 17.13-17.27, not 17.45). These values lie closer
  to 16.89 than to 17.4, but the absolute scales are not verified to better than about 1 %. A measurement that needs no
  model of the beam edge, the defocus rate on the SHS (review proposal P2), was run on 10 Nov; result: see log 20261110
  §3.*

## 2. Target and model

### 2.1 Final design (OpticStudio)

The final design was computed in OpticStudio 26.1.4 with ray aiming Real (the DMS_LAS Zemax files have ray aiming
Off, which gives wrong F/# and exit pupil with the OAPs and tilted folds; all model values in this report use Real)
(log 20261021 §2.8-2.9):

| quantity | final design |
|---|---|
| requirement | F/17.7, exit pupil -14 m, at the LO focus at 1.5 µm with the field lens in; extraction ≥ 967 mm |
| sphere (intermediate focus -> sphere) | 603.91 mm |
| DM -> OAP2 | 241.07 mm (+15.69 mm along the OAP2 -> DM leg) |
| OAP1 + fibers | +7.85 mm in Y |
| DM mask, V x H (H in the plane of incidence) | **19.71 x 20.61 mm** |
| F/# at 1.5 µm, field lens in (tan / sag) | 17.70 (17.61 / 17.79) |
| exit pupil / extraction at 1.5 µm | -14.00 m / 968.0 mm |

Alignment targets at 632.8 nm with the same mechanics (log 20261021 §2.9):

| 632.8 nm | F/# | SHS pupil [mm / lenslets] | extraction [mm] | exit pupil [m] |
|---|---:|---:|---:|---:|
| field lens in | 17.70 | 2.825 / 37.7 | 968.5 | -14.11 |
| **field lens out (bench target)** | **16.89** | **2.960 / 39.5** | 904.3 | -19.11 |

The HeNe with the field lens in is a good proxy for the 1.5 µm focus (F/# equal to 0.01). The bench work of 22-28 Oct was
done without the field lens, so **F/16.89** is the number to reach.

### 2.2 Model F/# for the stops actually used

All OpticStudio, v0 LO path, 632.8 nm, no field lens, ray aiming Real, circular stop on the flat/DM surface (15°
incidence), image at best focus. WFNO = working F/#; "tan" = plane of reflection on the flat/DM.

| stop | geometry | F tan / F sag | WFNO | source |
|---|---|---|---:|---|
| 19.3 mm | sphere at 660 mm, R = 865.1 mm (fitted to the measured distances) | 13.67 / 13.20 | 13.43 | log 20261022 §5f |
| 19.3 mm | final-design mechanics, sphere 603.87 mm, R = 862.4 mm | 17.93 / 17.33 | 17.62 | log 20261026 §3 |
| 23.0 mm | same | 15.05 / 14.54 | 14.78 | log 20261026 §11 |
| 22.5 mm (DM membrane) | same | 15.38 / 14.86 | 15.11 | log 20261028 §8 |
| design ellipse 19.71 x 20.61 (V x H) on the DM | final design | 17.70 at 1.5 µm with FL; 16.89 at 633 nm without | - | log 20261021 §2.9 |
| 19.2 mm on the DM | current bench model (v0 LO, 28 Oct set-up, sphere R -862.4 mm at 603.87 mm) | 18.03 / 17.42 | **17.71** | log 20261029 §6 |
| 20.135 mm on the DM (iterated for WFNO 16.89) | same | 17.19 / 16.61 | **16.89** | log 20261029 §6 |

The two last rows come from the sensitivity-matrix models of 29 Oct (`data/20261029/zemax/README_sens.md`); the
intermediate focus is at F/6.99 / 7.23 (19.2 mm) and F/6.66 / 6.90 (20.135 mm). A circular stop of 20.135 mm on
the DM gives the bench target F/16.89; the circular stop is chosen because Zernike Standard and Float By Stop Size
sample a circle, so the model does not include the elliptical mask nor its standoff.

In the model the product F x (beam size in that plane) is the same in both planes: 14.86 x 22.50 = 334.4 mm and
15.38 x 21.73 = 334.2 mm (log 20261028 §11.1). For the 23 mm stop the model gives F/5.84 / 6.04 at the intermediate focus
and a relay magnification F_out / F_int = 2.491 (log 20261027 §13).

### 2.3 Terms used in the 6 Nov sections (glossary)

*Added 6 Nov 2026 for 3.1, 3.4 and 4.7.*

| term | meaning | unit / value |
|---|---|---|
| **cone scan** | the GC1350 camera (4.65 µm pixels) moved along the converging output beam by the MTS50 stage, one image (mean of N frames) per position, on one side of the focus (3.3) | stage x in mm; 12-50 mm in 1 mm steps on 6 Nov |
| **shutter dark** | a frame taken with the KSC101 shutter closed at the same exposure, at every stage position, subtracted from the light frames | – |
| **R_g** (geometric radius) | radius of the beam that the Fresnel model needs to reproduce the measured edge profile of one image: the radius of the geometric shadow of the pupil edge | µm |
| **R50** | radius where the edge profile falls to 50 % of the local step (the "50 % edge" estimator, 3.3) | µm |
| **R_g / R50** | ratio of the two radii in one image; constant along the scan if the profile keeps its shape | 1.04-1.13 on 6 Nov |
| **F/# from a straight line** | R_g (or R50) against stage position is a straight line through the focus; F = 1 / (2 × slope) | – |
| **sliding 10 mm window** | the straight line fitted only to the images within 10 mm of stage travel, the window moved along the scan; if the model describes every image equally well, every window gives the same F/# | window centres 21-44 mm |
| **residuals of R_g** | R_g minus the straight line, per image; their RMS says how well a single line fits | µm RMS |
| **blur** | width of a Gaussian convolved with the model profile (source size, vibration, defocus within the exposure) | µm |
| **second moments × 3.04** | beam diameter from the intensity-weighted second moment of the image, scaled by a fixed factor; its scale depends on the shape of the profile | – |
| | **Correction (8 Nov):** the factor is not the same for both scans: it is the median over the scan of (50 % edge diameter / σ), with σ = sqrt(⟨r²⟩), and it is **2.80 for the lamp scan and 3.04 for the diode scan** (`fit.json` of each scan; log 20261107 §6, `inventory.csv`). The values in 4.7 were computed with the right factor of each scan; only the label "× 3.04" was wrong for the lamp. | |
| **SHS scale** | F/# from the SHS: F = 50 mm / D, D the 50 % edge diameter of the pupil on the lenslets (3.1) | lenslets of 75 µm |
| | **Correction (10 Nov):** one lenslet is 21.728 camera pixels (measured), not the 3008 / 137 = 21.956 used by the scripts before 10 Nov; every SHS F/# before 10 Nov is 1.05 % too slow (× 0.98961, 3.1). Since 10 Nov the SHS marginal-ray F/# uses D = 2 R, R the rim-fit radius (4.8.4). | |
| **lenslet pitch in pixels** (10 Nov) | size of one SHS lenslet (75 µm) on the SHS camera (3.45 µm pixels): 21.739 px nominal; measured as the period of the spot lattice in the image | 21.728 px |
| **rim fit** (10 Nov in this role) | fit of the lenslet powers with a pupil profile cut by a slightly blurred hard rim, integrated over each lenslet (4.8.4); its radius R (area-equivalent radius of the fitted ellipse, in units of the fitted lenslet lattice) is the radius of the rim itself, i.e. of the marginal ray; F = 50 mm / (2 R × 75 µm) | R in lenslets |
| **apodisation**, **edge / centre** | the beam is brighter in the centre than at the edge; measured on the SHS as the irradiance at 0.85-0.95 of the edge radius divided by the median at 0.3-0.6 R (1 = uniform) | 0.30-0.59 |
| **uniformity** | standard deviation / mean of the SHS irradiance between 0.30 and 0.85 R (includes the lenslet-scale pattern) | 0.20-0.35 |
| **first azimuthal harmonic** | amplitude of the cos φ term of the irradiance around the pupil, as a fraction of the mean: "one side brighter" | % |
| **sources** | SLS201: Thorlabs tungsten-halogen lamp, broadband (fit spectrum: 2800 K blackbody × camera quantum efficiency, QE); HeNe: 632.8 nm laser; **laser diode**: 632 nm (user, 6 Nov 17:46), narrowband and coherent; all through the fibre and the filter wheel | – |
| **filter wheel, OD** | FW102C with neutral-density filters; position 2 = OD 1.21 (measured on 4 Nov with the HeNe) | – |

### 2.4 Terms used in the 8 Nov sections (glossary)

*Added 8 Nov 2026 for 3.9 and 4.8.*

| term | meaning | unit / value |
|---|---|---|
| **marginal ray, marginal-ray F/#** | the ray through the rim of the pupil stop; the cone it traces gives F = 1 / (2 tan θ). This is the F/# of the report and of OpticStudio (working F/#, WFNO) | – |
| **edge definition** | the rule a method uses to say where the beam ends in an image (marginal ray, half height, second moments, threshold...); 3.9 | – |
| **t** (pupil coordinate) | radius in the pupil divided by the radius of the stop: t = 1 is the rim | 0-1 |
| **pupil profile** | irradiance across the pupil against t, measured on the SHS (azimuthal median, 3.1); "edge / centre" in 2.3 | – |
| **hole shadow** | dark disc in the centre of the pupil: shadow of the hole of the 45° holed mirror, 0.104 of the pupil diameter (C-51) | – |
| **pupil rim, rim width s** | how sharply the irradiance drops at t = 1; modelled as a hard edge blurred by a Gaussian of standard deviation s, in units of the pupil radius R | s in R |
| **Fresnel number N** | N = R_g / (2 F λ): how many Fresnel zones the beam radius spans at the camera; large N = geometric shadow, small N = strong edge diffraction | 7-60 on our scans |
| **estimator** | one way of computing the F/# from the same images (Fresnel fit, 50 % edge, second moments, threshold, SHS, depth of focus, OTF) | – |
| **bias b** | an estimator's F/# divided by the true F/# on simulated images of known F/# (b > 1: the estimator reads a slower beam) | – |
| **ratio to Fresnel** | an estimator's F/# divided by the Fresnel-fit F/# of the same scan: the bench counterpart of b | – |
| **corrected F/#** | the bench value of an estimator divided by its simulated bias b | – |
| **k (moment factor)** | factor that turns the second-moment width σ = sqrt(⟨r²⟩) into a diameter, D = k σ. "median k": median of (50 % diameter / σ) over the scan (bench); "pupil k": 2 R_g / σ computed from the pupil profile; "simulated k": the value found on the simulated images | 2.8-3.4 |
| **blur law** | how the Fresnel fit treats the blur: "free" (one value per image), "fixed" (one value for the scan), "proportional" (blur = constant × distance from focus) | – |
| **exposure block** | consecutive stage positions taken with the same camera exposure; the scan script changes the exposure 6-7 times per scan to keep the peak at 0.4-0.8 of full scale | – |
| **BIC** | Bayesian information criterion: goodness of fit penalised by the number of parameters; the lower value is the better model | – |
| **forward-model fit** | computing the expected image of every stage position from a model (pupil profile, F/#, focus, spectrum) and fitting the model to all images at once, so that no edge has to be defined | – |

## 3. Methods

### 3.1 SHS pupil diameter

*10 Nov 2026: correction of the lenslet size in pixels (below, "Lenslet pitch"); every SHS F/# of this section and of
4.1-4.7 is 1.05 % too slow and is corrected where it appears in a table; the rim fit becomes the SHS marginal-ray value.*

The Optocraft SHR4-075-GE (75 µm lenslets) sits behind a collimator at the output focus (Thorlabs AC254-050-B, f = 50 mm,
nominal; not characterised). F = 50 mm / D, with D the pupil diameter on the lenslets (log 20261021 §2.3, log 20261026 §4).

- **SHSWorks count (superseded).** The power-density map exported by SHSWorks is cropped to its evaluation area,
  which clipped the pupil on 21-22 Oct; its apparent independence of the threshold was an artefact of the crop
  (log 20261023 §14).
- **Threshold count on the raw frame (superseded).** Counting lenslets above a fixed fraction of the peak counts
  half-lit edge lenslets as full: at 0.2 x p99.5 the diameter was 0.85 lenslet (1.8 %) too large, and the result
  runs from 51.3 to 39.4 lenslets for thresholds 0.1-0.6 (log 20261023 §14).
- **50 % of the local edge step (in use).** 179-360 radial profiles on the raw frame smoothed over one lenslet; the
  edge is the point half-way between the level just inside the edge and the background, ellipse fit, area-equivalent
  diameter. Scatter ~0.2-0.3 lenslet on the mean diameter (log 20261023 §14). A background-robust version (level
  outside taken 6-10 lenslets beyond the edge) handles the broadband sources; it agrees with dark subtraction and
  differs from the first version by 0.05-0.8 % (log 20261026 §7).
- **Rim fit (in use from 10 Nov, user decision).** The lenslet powers are fitted with a smooth pupil profile cut by a
  hard rim blurred by a Gaussian, integrated over each lenslet, on a fitted lenslet lattice (`shs_rim.py`, 4.8.4). Its
  radius R is the rim itself, so F = 50 mm / (2 R × 75 µm) is the marginal-ray F/# on the SHS scale; the 50 % edge reads
  0.4 % (lamp) to 1.3 % (laser diode) slower than the rim from the pupil profile alone (own simulation, 4.8.2).

**Lenslet pitch in pixels (correction of 10 Nov 2026; review R-20261109-01; log 20261110 §4).** The diameter is
measured in camera pixels and divided by the size of one lenslet in pixels. The scripts used up to 10 Nov
(`data/20261022/shs_raw_frame.py`, `data/20261023/shs_pupil_edge_check.py`, `data/20261026/shs_fnumber_raw.py`,
`data/20261029/shs_mask/shs_fnumber_raw.py`, `data/20261106/pupil/pupil_quality.py`) took it as the image width / 137
= 3008 / 137 = **21.956 px**, i.e. they assumed 137 lenslets across the sensor. Nominally it is 75 µm / 3.45 µm =
**21.739 px** (138.4 lenslets across the 10.38 mm sensor). Measured today, independently of the review, as the period
of the spot lattice in the Fourier transform of the 6 Nov raw frames (5th harmonic, x and y; `pitch_check.py` ->
`pitch_check.out`, `shs_fnumber_recompute.py` -> `.out` / `.json`): **21.7280 ± 0.0051 px** (lamp, N = 20: 10 frames ×
2 axes) and **21.7306 ± 0.0013 px** (laser diode, N = 12), the same as the lattice fitted by the rim fit (21.728 /
21.735 px). (Frames taken on 10 Nov with the DM at zero give 21.62 px: a curved wavefront changes the spot spacing,
so only frames on a flat DM measure the pitch.) Every SHS diameter in lenslets of the old scripts was therefore
**1.05 % too small** and every SHS F/# **1.05 % too slow**: corrected values = old × 0.98961. The rim fit fitted its
own lattice and is not affected. The model target "39.5 lenslets" (2.1) is not affected either.

| SHS value | before 10 Nov | corrected (10 Nov) | note |
|---|---:|---:|---|
| 6 Nov, lamp, 50 % edge (38.200 -> 38.601 lenslets) | 17.452 | **17.271** | recomputed on the frames |
| 6 Nov, laser diode, 50 % edge (38.022 -> 38.416 lenslets) | 17.534 | **17.354** | recomputed on the frames |
| 6 Nov, lamp, rim fit (R = 19.460 ± 0.004 lenslets, N = 10 frames) | not used | **17.13** | marginal ray |
| 6 Nov, laser diode, rim fit (R = 19.442 ± 0.002 lenslets, N = 6 frames) | not used | **17.145** | marginal ray |
| 29 Oct 15:30 (new mask, centred) / 28 Oct | 17.45 / 17.58 | 17.27 / 17.40 | × 0.98961, frames not re-measured |
| 26 Oct, 23 mm ring, sharpest pupil | 16.06 | 15.89 | × 0.98961, frames not re-measured |
| 22 Oct, 19.3 mm mask | 14.42 | 14.27 | × 0.98961, frames not re-measured |

The factor for the old frames is the lamp pitch of 6 Nov; the frames of 22-29 Oct were taken with other sources and DM
shapes and their pitch was not re-measured.

**Bias: imaging of the stop on the lenslets.** The beam after the collimator is collimated, but the stop edge is
imaged on the lenslets only if the lens is conjugated. With an out-of-focus pupil the edge shows Fresnel ringing and
the 50 % point falls inside the geometric edge. Moving only the collimator (23 mm ring, broadband, nothing else
touched) the pupil grew monotonically with edge sharpness: 39.97 -> 40.49 -> 41.51 lenslets, F/16.68 -> 16.47 -> 16.06,
a 3.9 % spread; Z4 changed by 43 nm only. **The SHS F/# carries a systematic of about ±2 %**; the sharpest pupil gives
the least biased value (log 20261026 §8-10). Against the cone scan + Fresnel fit (15.82), the sharpest SHS value
(16.06) is ~~1.5 % slower~~, within the unknown collimator focal length (log 20261027 §11.3). *(10 Nov: with the
corrected lenslet pitch the sharpest value is 15.89, 0.5 % slower than the Fresnel 15.82 (15.89 / 15.816 = 1.005);
the F/16.68 -> 16.47 -> 16.06 series becomes 16.51 -> 16.30 -> 15.89, the same 3.9 % spread.)*

The beam on the SHS is strongly apodized (flux per lenslet at the edge 0.45-0.55 of the centre), but cut by a sharp
edge (80 % -> 20 % within 1.25 lenslets); including the faint tail up to 95 % of the flux moves the F/# by 0.4 % only
(log 20261026 §6).

**Pupil quality from the same raw frames (6 Nov, `data/20261106/pupil/pupil_quality.py`).** *Added 6 Nov.* Question:
how round, how uniform and how well centred is the pupil the SHS sees, and does that depend on the source? Steps:
(1) `pupil_grab.py` takes a shutter dark and N raw SHS frames with the frozen SHSWorks configuration (report
`shs_repeatability`); (2) each frame, dark subtracted, is smoothed over one lenslet; (3) the 50 % edge is found on 180
radial profiles and fitted with an ellipse: its area-equivalent diameter D in lenslets gives the SHS-scale F/#
(F = 50 mm / (D × 75 µm), e.g. 38.20 lenslets -> F/17.45; *10 Nov: with the measured lenslet size 38.60 lenslets ->
F/17.27*) and its axis ratio the roundness; (4) the azimuthal median of
the irradiance against r / R50 gives the radial profile, from which the edge / centre ratio and the uniformity are read
(glossary 2.3); (5) the dark disc in the centre (shadow of the hole of the 45° holed mirror) gives the hole diameter as
a fraction of D and its offset from the pupil centre. Each number is the mean over the frames, with their standard
deviation. Results in 4.7.

![SHS pupil diameter vs counting threshold, and the 50 % edge outline on the raw frame (22 Oct)](fig/shs_pupil_threshold_bias.png)

![Radial profiles on the SHS: ring with HeNe, broadband, and after re-conjugating the collimator (edge ringing gone)](fig/shs_radial_profiles_conjugation.png)

### 3.2 Camera in the converging beam, manual steps (26 Oct, superseded)

A GC1350 (4.65 µm pixels) moved by hand in the converging beam before the output focus; F = shift / change of
diameter, or F = L / D with the distance L to focus from a fit of second-moment size ratios. The edge and moment
estimators disagreed by ~9 % (F/16.7-18.3) and the first move was mostly sideways (log 20261026 §12-13). Replaced by the
motorised scan.

### 3.3 Cone scan on the MTS50 stage, fixed-level estimators

GC1350 on a Thorlabs MTS50/M-Z8 stage (KDC101, encoder 34304 counts/mm), 10-50 mm in 1 mm steps on one side of the
focus, exposure set per position for a 0.4-0.8 peak, mean of 3-5 frames saved as FITS with the encoder position
(`data/20261027/fn_scan.py`, `fn_scan_fit.py`). For each image: beam edge on 180 radial profiles, ellipse fit;
straight-line fit D = s (x - x_f) over the valid positions (no saturation, not on the border, D > 0.5 mm); F = 1 / |s|
(log 20261027 §1-3).

Estimators tried on the same images (log 20261027 §3, §5, §8):

| estimator | HeNe, 23 mm ring | LED, 23 mm ring | comment |
|---|---:|---:|---|
| edge at 50 % of the local step (5 px smoothing) | 16.51 (fit 16.45) | 16.33 (fit 16.27) | depends on smoothing (16.42-16.69 HeNe) |
| edge at 30 % of the local step | 16.15-16.23 | 16.07-16.12 | |
| top-hat threshold 0.05-0.50 x peak | 16.20 -> 41.2 | 15.28 -> 16.75 | **ruled out** for apodized beams |
| second moments | indicative only | 16.77 | D/σ changes along the scan |

**Bias.** The camera is not at a pupil image: the stop edge arrives as a Fresnel diffraction pattern. The distance
between the geometric edge and any fixed-level point grows as ~sqrt(λ z), slower than the radius (~z), so the fitted
slope is too small and the F/# too slow: with the LED +3.2 % at the 50 % level and +1.7 % at 30 % relative to the
Fresnel fit (log 20261027 §11.2). The bias depends on the stop and source: c = F_Fresnel / F_50 % = 0.972 (LED, ring),
0.979 (halogen, membrane), 0.950 (halogen, design mask) (log 20261028 §11.3). It does **not** cancel between scans
(see 6.3). *8 Nov: the apodisation of the pupil adds to this diffraction bias; both are reproduced by the simulation
of 4.8.2, and the definitions are compared in 3.9.*

### 3.4 Cone scan with a Fresnel/Debye fit of the edge (reference method)

Introduced on 27 Oct after a remark from colleagues; `data/20261027/fresnel/fresnel_fit.py` (log 20261027 §11.1):

1. Radial profile of each image: background from the four corners, beam ellipse from the image moments, elliptical
   equivalent radius, azimuthal mean in 0.5 px bins.
2. Model: paraxial Debye integral of a converging beam with a hard-edged pupil,
   U(ρ) = integral from 0 to 1 of a(t) exp(-i π N t²) J0(2 π N t ρ) t dt, with ρ = r / R_g, Fresnel number N = R_g / (2 F λ) (7-60 here),
   intensity summed over the source spectrum, convolved with a Gaussian blur s. The pupil amplitude a(t) is a
   quadratic fitted once per scan, times a free linear tilt near the edge.
3. Free parameters per image: geometric radius R_g, scale, background, edge tilt, blur; window 0.7-1.35 x the 50 %
   radius; started from a grid to avoid locking on a wrong fringe.
4. Straight line R_g = k (x - x_focus); F = 1 / (2 |k|); two iterations to update N.

Spectra: HeNe 632.8 nm; MWWHF2 LED approximated by a 450 nm line plus a 600 nm phosphor band; SLS201L halogen as a
2800 K Planck curve times a rough CCD QE; laser diode (6 Nov) a line at 632 nm (user), with 0.63 / 0.65 / 0.68 µm as
tests. None of the broadband spectra was measured; each fit was repeated with a monochromatic and a flat test spectrum.

Performance:
- LED (23 mm ring): profiles reproduced fringe by fringe; R_g straight to 0.4 µm RMS; sliding 10 mm F/# flat within
  ±0.07; spectrum dependence 0.05 %; blur 13-19 µm (near-point source) (log 20261027 §11.2).
- HeNe: coherent fringes from dust and surfaces are not reproduced; blur 65 µm, a 35 µm step in the residuals,
  sliding F/# 14.1-17.6. The HeNe value carries a systematic of several tenths and is not used.
- Halogen, membrane: 1.6 µm RMS, spectrum spread 0.15 %. Halogen, elliptical design mask: 4.0 µm RMS, spectrum
  spread 1.2 %; the model averages over an equivalent radius and is less exact for a 6-9 % elliptical, lens-shaped
  pupil (log 20261028 §11.3).
- ~~Not yet tested: dependence on the fit window and on the pupil-shape model.~~ *(6 Nov: tested on the two scans of
  the current mask, 4.7.)* **Window test** (log 20261106 §10, §18): the same straight-line fit of R_g is repeated in
  sliding 10 mm windows of stage travel (glossary 2.3). If the model reproduced every profile equally well, every
  window would give the same F/#; the spread of the window values measures how much the result depends on the part of
  the cone used. With the LED and the 23 mm ring the windows agreed within ±0.07 (27 Oct); with the current mask they
  spread by ±2.5 % (lamp) and ±5 % (laser diode).
- **Uncertainty budget** *(6 Nov: the ±0.5-1 % below is superseded for the current mask: the window term alone is
  ±2.5-5 %, 4.7)* (estimate, not yet measured term by term): fit window and pupil-shape model (~0.5 %, from the
  spread between round and elliptical stops), source spectrum (0.2 % round, 1.2 % elliptical), pixel pitch (4.65 µm,
  manufacturer value, < 0.1 %), stage scale (encoder, < 0.1 %), angle between the stage axis and the beam (a 43 px
  drift of the centroid over 40 mm on 28 Oct is ~0.3 deg, i.e. cos error < 0.01 %). Total **±0.5-1 %** for a single
  Fresnel value; the statistical errors in the tables (±0.003-0.04) are much smaller and do not describe it.
  *10 Nov 2026 (review R-20261109-06; log 20261110 §2): the "stage scale (encoder, < 0.1 %)" above is **superseded**.*
  The encoder sits on the motor, not on the carriage: its read-back equals the command because both are motor counts,
  and says nothing about how far the carriage really moved. The stage maker's catalogue allows an error of the travel
  of about **0.6 %** (lead-screw pitch; web search of the catalogue by the reviewer, to be confirmed on the data sheet
  of this unit); this term is now in the budget until the stage is calibrated. It scales every cone-scan F/# (and the
  depth of focus, by half) and is common to all estimators and sources, so no comparison between them can reveal it.
  **First check (10 Nov, log 20261110 §2):** the carriage was followed by a laser interferometer over 34 steps of 1 mm
  between 30 and 49 mm, going out and coming back: the carriage moved on average **0.79 % less** than the encoder said
  (ratio 0.99208, standard deviation of a single step 0.6 %, error of the mean 0.1 %; `data/20261110/stage_cal/
  steps_analysis.py` -> `steps_analysis.out`); the 7 steps with the cleanest interferometer signal give 0.30 % short
  (mean ratio 0.99705). The interferometer signal was weak, so the single steps scatter by about 0.5 %; this is **not
  yet a calibration** and no correction is applied. If confirmed, a carriage moving 0.3-0.8 % less than the encoder
  means that the true distances are shorter, the true growth of the beam per mm larger, and every cone-scan F/# of this
  report 0.3-0.8 % too slow (own arithmetic: F scales with the true distance divided by the encoder distance).
  Pixel pitch and stage scale together: up to about ±0.6-0.8 % on every cone-scan value, on top of the method terms.
- The method has not been validated on a system of known F/#. The SHS is an independent check (collimator focal
  length and lenslet pitch instead of camera pixels and stage), and it gives ~~an even slower beam~~ (section 5).
  *(10 Nov: with the corrected lenslet pitch the SHS agrees with the Fresnel fit within 0.6 % (50 % edge) and 0.3 %
  (rim fit) on the lamp, 3.1, 5.)*
  *8 Nov: tested on simulated scans of known F/# with the measured pupil profiles (4.8.2): with a hard pupil rim the
  Fresnel fit recovers the true F/# within 0.1-0.6 %; a soft rim of 0.0075-0.04 of the radius biases it by 0.8-2 %
  (4.8.4). The window dependence of the bench scans is not reproduced by the simulation and is traced to the fit
  itself (4.8.3). ~~The budget for the current mask is now the ±2 % of 4.8.5.~~* *(10 Nov: the ±2 % band is withdrawn,
  4.8.5; the lamp estimates are listed there with the scale each depends on.)*

![Fresnel fit of the LED cone scan with the 23 mm ring: profiles, R_g residuals, sliding F/#, R_g / R50](fig/fresnel_fit_led_ring23.png)

![All estimators on the same 23 mm ring images (LED blue, HeNe orange); dashed: model 14.78, dotted: target 16.89](fig/cone_estimators_compared.png)

### 3.5 OTF cut-off

The OTF of any system with a pupil of F/# F vanishes at f_c = 1/(λ F) in every direction, aberrated or not. 500-1000
frames of the HeNe spot at best focus on the GC1350, offset and CCD column smear removed, frames registered by a phase
ramp, |OTF| divided by the pixel MTF (`data/20261028/otf/otf_analyse.py`) (log 20261028 §3, §7).

- Noise and aberrations can only make the cut-off look lower, so the measurement gives a lower limit of f_c, i.e. an
  upper limit of F; the upper envelope over azimuths is the estimate.
- The GC1350 samples only up to 107.5 cyc/mm on the axes (Nyquist) and 152 on the diagonals; f_c is ~100 cyc/mm.
- First attempt (ring, astigmatic spot): only F ≲ 17-18. After optimising the DM shape on the spot sharpness (DM
  membrane as stop): f_c 99-104 cyc/mm on the best azimuths (fits 100.7-103.1) -> **F ~ 15.3-16.0**. Medians over all
  azimuths (F/17.6, F/16.9) are biased by the weak directions.
- The cut-off is 1/(λF) in every direction only for a circular pupil. With the stop at 15° incidence the pupil is
  elliptical and f_c depends on the azimuth (model, membrane: 14.86 V / 15.38 H, ~3.5 %). The upper envelope therefore
  measures the **fast axis** and must be compared with F_V: 14.86 x 1.05 (bench/model gap) ≈ 15.6, inside 15.3-16.0
  (own scaling).

![OTF on the corrected spot, DM membrane as stop (28 Oct)](fig/otf_dm_membrane.png)

### 3.6 2-D PSF fit

The PSF (inverse FFT of the mean registered OTF) fitted with a monochromatic PSF of an elliptical, apodized pupil with
central obscuration, Z4-Z11 free, pixel-binned, blurred (`data/20261028/otf/psf_fit.py`): **F 16.19 (long pupil axis) /
16.89 (short axis), geometric mean 16.54**, axis ratio 0.958. **Reduced χ² 433**: a structured halo is not reproduced, and
F correlates with blur and aberrations; the formal ±0.11 is not the uncertainty (log 20261028 §9).

![2-D PSF fit, DM membrane as stop (poor fit, reduced χ² 433)](fig/psf_fit_dm_membrane.png)

### 3.7 Beam diameter on graph paper

Phone photos of the collimated beam on 1 mm paper, grid period from the FFT of the paper per image axis (corrects
foreshortening), edge at 50 % of the step. Used as a check of the beam size, not as an F/# method; uncertainty not
quantified (log 20261022 §5g, log 20261027 §12).

### 3.8 Depth of focus / phase diversity (30 Oct, own analysis)

*New on 30 Oct (proposal of the external review, action A-7; register C-34).* Script
`data/20261030/dof/dof_fit.py` (log 20261030 §2, §5).

**Question.** Can the F/# be measured in a way that does not use the camera pixel size nor the beam edge? The
cone scan (3.3-3.4) measures the growth of the beam *size* along the stage, so it relies on the pixel pitch and on an
edge model. The depth of focus measures how fast the PSF *defocuses* along the stage, which depends only on the stage
scale and on the wavelength λ.

**Principle.** Consider a converging beam of F-number F (marginal-ray half-angle θ, tan θ = 1/(2F)) and a detector a
distance Δz = z - z0 from the best focus z0 along the axis. To lowest (paraxial) order the detector sees the wave
converging to a point Δz away, i.e. a wavefront error that grows with the square of the normalised pupil radius ρ
(0 ≤ ρ ≤ 1): W(ρ) = Δz (1 - cos θ_ρ) ≈ Δz θ_ρ² / 2, with θ_ρ = ρ θ ≈ ρ / (2F). Hence

W(ρ) = Δz ρ² / (8 F²).

The Noll defocus term is Z4 = sqrt(3) (2ρ² - 1), so ρ² = 1/2 + Z4 / (2 sqrt(3)); the constant 1/2 is piston, and the
RMS defocus coefficient (Noll, units of length) is

a4 = (z - z0) / (16 sqrt(3) F²).

A stack of images at known stage positions z therefore fixes F through the *rate* da4/dz = 1 / (16 sqrt(3) F²). The
PSF model also needs the image scale on the sensor, λF / (pixel pitch); the fit keeps the two F apart:
- **F_def**: the F/# in the defocus law above; depends on the stage scale and λ only, not on the 4.65 µm pixel;
- **F_scale**: the F/# that sets the size of the PSF on the pixels; depends on the pixel pitch, like the cone scan.

Their agreement checks the pixel scale; a disagreement points to the model (apodisation, aberrations).

**Model** (own, as the PSF fit of 3.6): monochromatic PSF (632.8 nm) of an elliptical pupil (axis ratio q, angle θ) with
central obscuration ε and an amplitude apodisation, static Noll Z5-Z11 plus the defocus a4(z) of each position,
computed by a matrix Fourier transform on a 3x oversampled grid, binned to the pixels and blurred by a Gaussian. Per
image: centre, scale and background free; global: F_def, F_scale, z0, q, θ, ε, the apodisation, Z5-Z11, blur. Weighted
least squares on a ±HW px window around the spot; the sign of the defocus relative to the stage direction is tried both
ways. Apodisation: either a Gaussian amplitude exp(-ρ²/w²) (edge intensity exp(-2/w²)) with w free or fixed, or
(option `--pupil`, 30 Oct) the amplitude measured on the SHS power-density map (field 40), an even polynomial in ρ
fitted over 0.2-0.95 of the pupil radius.

**Validation** (log 20261030 §2):
1. Synthetic stack from the model, F = 15.82, with noise: F_def 15.806 ± 0.009, F_scale 15.812 ± 0.011, all pupil and
   aberration parameters recovered. The fit is unbiased when the model is right.
2. Known case: the HeNe through-focus scan of 28 Oct (`data/20261028/otf/focus_flux_115218`, flat mirror + 23 mm
   ring, the configuration in which the LED cone scan + Fresnel fit gave 15.82, 4.3). F = geometric mean of the two
   pupil axes:

| variant | F_def | F_scale | reduced χ² |
|---|---:|---:|---:|
| reference: Gaussian apodisation free (w → 0.87), window ±28 px, positions 2.2-5.4 mm | 15.65 | 16.20 | 3.4 |
| window ±24 px / ±34 px | 15.65 / 15.59 | 16.20 / 16.12 | 4.4 / 3.0 |
| positions 2.6-5.0 mm | 15.78 | 16.07 | 2.3 |
| apodisation fixed at the SHS value (w = 1.7, edge intensity 0.5) | **16.66** | 16.36 | 3.9 |

- With the apodisation free, window and range move F_def by < 1 % (15.59-15.78, i.e. -1.4 to -0.3 % from 15.82);
  the reference variant is **-1.1 %** from the cone value.
- **The apodisation model moves F_def by ~6 %** (15.65 -> 16.66). An apodised pupil behaves partly like a Gaussian
  beam, whose depth of focus is longer than that of a uniform pupil, so a stronger apodisation in the model is
  compensated by a faster F_def.
- The free fit wants a much stronger apodisation (w 0.87: edge intensity ~0.07 of the centre, own arithmetic) than
  the SHS shows (edge 0.45-0.55, 3.1). Which one is right is not known until the measured pupil profile of that
  configuration is used (A-18).
- F_scale is 1.6-3.4 % slower than the cone value on this case.

![Depth-of-focus fit of the 28 Oct HeNe scan (23 mm ring, known case): peak / flux vs stage position, data and model, and data | model images at six positions](fig/dof_fit_focus_flux_115218.png)

The figure shows the peak fraction (peak / flux in the window) against the stage position, with the model, and the
images at six positions next to the model: the model follows the through-focus change of the astigmatic spot; the
reduced χ² of 3.4 says that it does not reproduce every detail (fringes from dust, halo).

**Limits.**
- Main systematic: the **pupil apodisation model, ~3-6 %** (6 % between free and SHS-like apodisation on the known case;
  ~3 % between the free and the measured SHS apodisation on 30 Oct, 4.6). Statistical errors ~0.1 %.
- The known-case bias (-1.1 %) was found with a different stop (23 mm ring on the flat) and only for the
  free-apodisation variant; with the apodisation fixed at the SHS value the known case came out +5.3 % slow (16.66 vs
  15.82, own arithmetic).
- HeNe only (coherent fringes from dust are not in the model); a validation on a lens with a calibrated iris is still
  missing (A-7).

### 3.9 What each method calls the "edge" of the beam (8 Nov)

*New on 8 Nov 2026 (log 20261107 §6; terms in 2.4).*

**Question.** Every F/# method of 3.1-3.8 turns images into a beam size that grows with the distance from focus, or
into a cut-off frequency. Do they measure the same thing? Only if they agree on where the beam ends. They do not.

**The quantity we want.** The F/# of the design is set by the **marginal ray**, the ray through the rim of the pupil
stop (the DM mask). Far from focus, without diffraction, the image of the beam is a scaled copy of the pupil whose
radius is the marginal-ray radius R_g = z / (2F), z the distance from focus; F = 1 / (2 × slope of R_g against z). If
an estimator places its edge at a fixed fraction c of R_g, it reads a slope c times smaller, i.e. an F/# 1/c times too
slow; if c changes along the scan, the slope (and the F/#) depends on which part of the scan is used.

**Why the definitions differ on our beam.** Two facts of our bench move every edge except the marginal ray:
1. *Diffraction at the rim.* Near the edge the image is not a sharp shadow but a Fresnel edge pattern of width
   ~sqrt(λ z). For a straight hard edge with coherent light the marginal ray falls where the intensity is 1/4 of the
   level just inside, and the half-height point lies 0.35 Fresnel units inside it (textbook straight-edge result, quoted
   in `web_research.md`). The edge width grows as sqrt(z), slower than the radius (∝ z): the offset is a larger
   fraction of the radius near focus than far from it, so it bends the slope, not just the intercept.
2. *A non-uniform pupil* (2.3, 4.7): the irradiance falls from the centre to the rim (edge / centre 0.59 lamp,
   0.37 laser diode, 0.30 HeNe) and there is a central shadow. Any edge that refers to a level of the whole image (a
   fraction of the maximum, a fraction of the energy, the second moment) moves inward when less light sits near the rim.

**The definitions in use** (each one is shown on a simulated profile in Figure 3.9a):

| method (section) | where it puts the edge | what it measures on our beam |
|---|---|---|
| Fresnel/Debye fit of the edge profile (3.4) | fits a diffraction model of a hard-edged pupil to the profile; its radius parameter R_g **is** the marginal-ray radius | the marginal-ray F/#, if the model of the pupil and of the blur is right (4.8) |
| 50 % of the local edge step (3.3; also the SHS pupil, 3.1) | half-way between the level just inside the edge (0.85-0.94 of the beam radius) and the background | a radius ~6-7 % inside R_g at 30 mm, changing along the scan: F 3-5 % slow (cone); 0.4-1.3 % slow on the SHS pupil image, where the stop is re-imaged and diffraction is small |
| second moments × factor k (3.3) | σ = sqrt(⟨r²⟩) of the whole image, times k (bench: median of 50 % diameter / σ) | σ grows exactly linearly with z, so the cone is straight, but its scale depends on the pupil profile and on k: F 5-8 % slow with the median k; within 0.6 % with k computed from the pupil profile (4.8.2) |
| threshold at a fraction of the image maximum (3.3, "top hat") | where the intensity falls to 5 %, 13.5 % or 50 % of the brightest pixel | depends on the apodisation, on fringes inside the disc and on the threshold; ruled out since 27 Oct |
| depth of focus (3.8) | no edge: the rate at which the PSF defocuses along the stage, F_def | the marginal-ray F/# if the pupil apodisation in the model is right (4 % bias with a uniform-pupil model on the diode profile; own simulation, 4.8.2) |
| OTF cut-off (3.5) | no edge: the highest spatial frequency 1/(λF) transmitted | the marginal ray (outer rim only), but noise near the cut-off makes it read 1-8 % slow, more with apodisation (own simulation, 4.8.2) |

![Figure 3.9a. Where each method puts the edge of the beam, on simulated image profiles of a beam of known F/17.17 at 30 mm from focus (own computation for this report, `data/20261108/fnum_report/edge_definitions.py`, using the forward model of log 20261107 §6; illustration only, no result of the report is taken from it). (a) Pupil intensity profiles used, against the pupil radius divided by the marginal-ray radius: orange the SLS201 lamp and red the 632 nm laser diode, both measured on the SHS on 6 Nov with a hard rim at 1 and the hole shadow in the centre; grey a uniform pupil for comparison. (b) Radial profile of the simulated image (black) for the lamp profile and halogen spectrum, intensity divided by the level just inside the edge, against the radius on the camera divided by the geometric radius R_g = 874 µm; vertical lines: blue the geometric (marginal-ray) edge, which the Fresnel fit recovers; green dashed the 50 % edge of the local step; violet dash-dot the second-moment radius sqrt(2⟨r²⟩), equal to R_g only for a uniform pupil; brown dotted the radius where the intensity falls to 13.5 % of the image maximum. The legend gives each radius divided by R_g. (c) The same for the laser-diode profile at 632 nm (coherent: fringes inside the disc). What to see: on the same image the edges lie between 0.85 and 1.0 of the marginal-ray radius, and their positions differ between the two sources. Conclusion: methods that do not model the edge read a smaller beam, i.e. a slower F/#, by an amount set by the pupil profile and by diffraction.](fig/fnum_edge_definitions.png)

**Consequence.** The F/# of this report is the marginal-ray F/#. The Fresnel fit estimates it directly; the other
estimators need a correction that depends on the pupil profile of the source in use and on the distance from focus.
Section 4.8 computes these corrections by simulation and applies them.

## 4. Results by configuration

### 4.1 Before the final-design moves (21-22 Oct): sphere at 660 mm

- 21 Oct, DM with a 20.0 x 19.3 mm mask, KL flat held: SHS pupil 46.0-47.1 lenslets -> F/14.15-14.5 (SHSWorks count,
  later found clipped); OpticStudio with that mask at d = 660 mm: F/13.08, i.e. "8-11 % slower" (log 20261021 §2.6;
  **superseded** by the values below).
- 22 Oct, flat mirror with a **circular 19.3 mm mask**: raw SHS frame, 50 % edge: **F/14.42** (tan 14.97 / sag 13.89),
  model with the sphere radius fitted to the re-measured distances (R = 865.1 mm, inside the 862 ± 4 mm test report):
  13.43 (13.67 / 13.20) -> **+7.4 %** (tan +9.6 %, sag +5.2 %) (log 20261024 §1). The pupil axis ratio was 1.079 vs 1.035
  in the model. *(Superseded 10 Nov 2026, lenslet pitch, 3.1: F/14.27 (tan 14.81 / sag 13.75) -> **+6.3 %** (tan
  +8.4 %, sag +4.2 %); own rescaling × 0.98961 against the same model values; the axis ratio is not affected.)*
- The sphere was cleared as the cause: no radius reproduces both the SHS F/# and the measured focus distance
  (log 20261022 §5d-5f).

![SHS F/# (50 % edge) vs OpticStudio per plane, circular 19.3 mm mask, 22 Oct](fig/shs_vs_model_mask19p3_22oct.png)

### 4.2 Final-design geometry, circular 19.3 mm mask on the flat (26 Oct)

After the moves of 22-23 Oct (sphere at 603.87 mm, FARO): SHS 34.30 lenslets -> **F/19.44** (tan 20.06 / sag 18.83;
background-robust re-analysis 19.60) vs model 17.62 -> +10.3 %; axis ratio 1.065 vs 1.035 (log 20261026 §2-3, §7)
*(superseded 10 Nov 2026, lenslet pitch, 3.1: F/19.24 (tan 19.85 / sag 18.63; re-analysis 19.40) -> **+9.2 %**, own
rescaling × 0.98961)*. These
were taken with the morning conjugation of the SHS collimator and are probably biased slow by a few % (3.1). A mask
scaled from this measurement (22.9 x 21.5 mm, log 20261026 §4) is **superseded**.

### 4.3 23 mm retaining ring on the flat (26-27 Oct)

The 19.3 mm mask was removed; the beam was then limited by a Thorlabs retaining ring, 23 mm inner diameter. The SHS
pupil grew by 16.3 % for a 19.2 % larger aperture, and the extra ellipticity disappeared (1.030): **the 19.3 mm mask had
been the stop** (log 20261026 §5).

| method | F/# | source |
|---|---:|---|
| SHS, morning conjugation (HeNe / broadband) | ~~16.72 / 16.68~~ 16.55 / 16.51 (10 Nov: pitch, × 0.98961) | log 20261026 §5, §7 |
| SHS, sharpest pupil image | ~~16.06~~ 15.89 (10 Nov: pitch, × 0.98961) | log 20261026 §10 |
| manual camera steps | 16.7-18.3 | log 20261026 §13 (superseded) |
| cone scan, 30 % edge (HeNe) | 16.2 ± 0.1 | log 20261027 §3 (**superseded**) |
| cone scan, 50 % edge (LED) | 16.27 ± 0.03 | log 20261027 §8 |
| **cone scan + Fresnel fit (LED)** | **15.816 ± 0.003** | log 20261027 §11 |
| OpticStudio, 23.0 mm stop | 14.78 | log 20261026 §11 |

- Broadband and HeNe agree within 0.3 % on the SHS (all-reflective relay) (log 20261026 §7).
- Cone-scan edge axis ratio: 1.034 (LED), 1.043 (HeNe) (log 20261027 §5, §8).
- Beam just before OAP2 (HeNe, photo): **22.72 (vertical) x 21.73 mm (horizontal = plane of incidence)**, against
  23.00 x 22.22 mm in OpticStudio: -1.2 % / -2.2 % (log 20261027 §12-13). The beam fills the ring; a beam smaller than the
  stop does not explain the gap.
- Masks scaled from intermediate values (22.4 x 21.7 or 22.0 mm from F/16.2; 21.9 x 21.2 or 21.5 mm from F/15.82,
  log 20261027 §5, §11.3) are **superseded** by section 6: they assumed a mask on the mirror surface.

![Raw SHS frame with the 23 mm ring and the 50 % edge outline (26 Oct, 15:04)](fig/shs_raw_ring23_50pct_edge.png)

![Beam just before OAP2 on mm paper, 23 mm ring, HeNe (27 Oct)](fig/beam_photo_before_oap2.png)

### 4.4 DM installed, membrane as stop (28 Oct)

The DM (ALPAO DM97-25, BAX699) replaced the flat on 28 Oct; the 23 mm ring stayed on the flat, so the beam was limited
by the DM reflecting area, **22.5 mm** (log 20261028 §7-8). DM shape: last KL flat refined on the GC1350 spot sharpness
(sharpness x 98, mostly focus +0.11 µm and astigmatism) (log 20261028 §6-7).

| method | F/# | source |
|---|---:|---|
| OTF cut-off, upper envelope | 15.3-16.0 | log 20261028 §7 |
| 2-D PSF fit (poor fit) | 16.54 (16.19 / 16.89) | log 20261028 §9 |
| cone scan, 50 % edge (halogen) | 16.19 ± 0.03 (axes 16.15 / 16.24, ratio 1.024) | log 20261028 §10 |
| **cone scan + Fresnel fit (halogen)** | **15.859 ± 0.013** | log 20261028 §11.3 |
| OpticStudio, 22.5 mm stop | 15.11 (14.86 / 15.38) | log 20261028 §8 |

Bench vs model: **+5.0 %** (with the ring: +7.0 %). The OTF envelope is consistent with the Fresnel value; the PSF fit is
4 % slower.

![Fresnel fit of the halogen cone scan, DM membrane as stop (28 Oct)](fig/fresnel_fit_halogen_membrane.png)

### 4.5 Design mask 19.7 x 20.6 mm (V x H) in front of the membrane (28 Oct)

Mask as designed (minor axis 19.7 mm vertical, major 20.6 mm in the plane of reflection), but mounted 2-3 mm in front
of the membrane on a 0.3-0.4 mm plate with straight edges (user) (log 20261028 §10).

| method | F/# | axes |
|---|---:|---|
| cone scan, 50 % edge (fine) | 19.03 ± 0.03 | 18.21 / 19.89 (slope ratio 1.092; median image ratio 1.061) |
| **cone scan + Fresnel fit (halogen)** | **18.086 ± 0.040** (spectrum tests 18.07-18.30) | - |
| OpticStudio, design mask on the membrane surface | 16.89 | - |

Mask / membrane ratio (Fresnel): 18.09 / 15.86 = **1.140**, against 1.118 for the mask on the membrane in the model:
the mask stops down more than designed, and the beam is 6-9 % elliptical instead of ~1 %. Explained in section 6.

![Fresnel fit of the halogen cone scan, design mask 19.7 x 20.6 mm (V x H) with standoff (28 Oct)](fig/fresnel_fit_halogen_design_mask.png)

### 4.6 New mask (28-29 Oct)

Size: 20-20.5 x 22-22.5 mm (user estimate, 29 Oct evening; to be confirmed by the mechanic); 20.2 x 22.8 mm in log 20261028 §11.3, 20.4 x 23.1 mm recalled earlier on 29 Oct (log 20261029 §5, §15). SHS only so
far (log 20261028 §12-13, log 20261029 §4, §14):

*10 Nov 2026: the lenslet counts and F/# of this table used the wrong lenslet size in pixels (3.1); corrected values
(× 1.0105 for the diameters, × 0.98961 for the F/#; frames not re-measured) in the added rows.*

| | 26 Oct, flat + 23 mm ring | 28 Oct, DM + new mask | 29 Oct 14:39, new DM mount | 15:13 | **15:30, centred** | 18:44 |
|---|---|---|---|---|---|---|
| pupil, 50 % edge [lenslets] | 39.88 | 37.93 | 37.99 | 38.44 | **38.20** | 38.19 |
| axes, axis ratio | 40.49 x 39.29, 1.030 | 38.06 x 37.80, **1.007** | 38.07 x 37.93 | 38.57 x 38.32 | 38.33 x 38.09 | - |
| SHS F/# (superseded 10 Nov) | ~~16.72~~ | ~~17.58 (17.52 / 17.64)~~ | ~~17.55~~ | ~~17.34~~ | ~~**17.45**~~ | ~~17.46~~ |
| pupil, 50 % edge, corrected [lenslets] (10 Nov) | 40.30 | 38.33 | 38.39 | 38.84 | **38.60** | 38.59 |
| SHS F/#, corrected (10 Nov) | 16.55 | 17.40 (17.34 / 17.46) | 17.37 | 17.16 | **17.27** | 17.28 |

- The pupil is round, as intended (axis ratio ≤ 1.007).
- On 29 Oct the pupil changed by up to 1.2 % between grabs although DM and mask moved together (DM centring moves,
  section 6.4); a different clipping edge or a move of the SHS / mask is suspected, not identified (log 20261029 §4).
  The 18:44 value was taken after the SHS was re-centred by the user (log 20261029 §14).
- Converting the SHS value to the cone scale depends on the SHS conjugation, which was not re-checked (own scaling):
  with the 26 Oct 15:04 pair (SHS 16.72 <-> Fresnel 15.82) **F ~16.6**; if the SHS is at its sharpest-pupil position
  (SHS 16.06) **F ~17.3**. Target 16.89 lies inside this range. The same scaling applied to the 29 Oct values
  (17.45) gives ~0.7 % faster numbers (own scaling). **The cone scan + Fresnel fit is needed.** *(10 Nov: this
  scaling is not changed by the lenslet-pitch correction, which multiplies both SHS values of each ratio by the same
  factor. With the corrected pitch the SHS needs no conversion at this level: on 6 Nov it agrees with the cone scan
  within 0.6 %, 4.7.)*

![Raw SHS frame with the new mask and the 50 % edge outline (28 Oct, 16:35)](fig/shs_raw_new_mask.png)

![Raw SHS frame after the new DM mount and the final centring, 50 % edge and hole shadow (29 Oct, 15:30)](fig/shs_fnumber_raw_153008.png)

**Depth of focus with the current mask (30 Oct, own analysis; method 3.8).** Acquisition (log 20261030 §5;
`data/20261030/dof/dof_acquire.py` -> `dof_130706/`): DM held on the GC flat `bench/flat_gc_20261029.fits`; attenuated
HeNe (OD3 on the GC flange), no part moved; GC1350 on the MTS50 from x = 0.30 to 6.30 mm in 50 µm steps (121 positions),
exposure set for a 0.4-0.8 peak, mean of 5 frames, background- and smear-free ±64 px crops, no saturation. The SHS
power-density map was saved at the start for the pupil apodisation; SHS Zernikes then Z4 +42, Z5 -47, Z6 +33, Z8 -32 nm.
Peak / flux maximum 0.109 at x = 3.3 mm (28 Oct, uncorrected DM: 0.078). Fit on x = 1.4-5.3 mm, every second position
(40 images), window ±28 px:

| pupil apodisation | F_def (geometric mean; long / short axis) | F_scale (geometric mean) | q | reduced χ² |
|---|---|---:|---:|---:|
| Gaussian, free (w 1.04: edge intensity 0.16) | **16.72** (16.72 / 16.72) | 16.85 | 1.00 | 3.7 |
| measured on the SHS (edge intensity 0.30) | **17.17** (16.78 / 17.55) | 16.85 | 0.956 | 3.9 |

- **F/# of the current mask from the depth of focus: 16.7-17.2; from the PSF scale: 16.85** (log 20261030 §5).
  Correcting the free-apodisation value by the -1.1 % of the known case gives **~16.9** (own arithmetic).
- Residual aberration fitted at the output with the GC flat: Z5 -0.058 waves (~37 nm), Z10 +0.018, others ≤ 0.02 waves.
- Comparison: target 16.89; SHS 17.45 (17.27 after the 10 Nov pitch correction), i.e. 16.6-17.3 on the cone scale (own scaling, above); membrane calibration of
  6.3: 17.4-17.8 for the mask as estimated by the user. **The depth of focus does not support "the mask is ~3 % too
  small"**; it is consistent with the target and with the lower half of the SHS range.
- Limits: the apodisation systematic (3.8) is as large as the difference being judged; with the measured SHS
  apodisation the fit makes the pupil 4.4 % elliptical (q 0.956) while the SHS sees it round (≤ 1.007), a sign that the
  pupil model is not yet right; with the apodisation fixed at the SHS value the known case was +5.3 % slow, which,
  applied here, would give ~16.3 (own arithmetic). Every variant gives ≤ 17.2, below the 17.4 of the membrane
  calibration.

![Depth-of-focus fit with the current mask, DM on the GC flat, measured SHS apodisation (30 Oct): peak / flux vs stage position and data | model images](fig/dof_fit_dof_130706_pupilSHS.png)

The model follows the peak-fraction curve across the 3.9 mm fitted range and reproduces the shape of the spot from
x = 1.4 to 5.3 mm (residual astigmatism Z5 visible as the tilted elongation on both sides of focus).

### 4.7 Current mask: cone scans with the lamp and the laser diode, SHS pupil (6 Nov)

*New on 6 Nov 2026 (log 20261106 §7-8, §10, §14, §18; register C-50, C-51, C-56). Terms: glossary 2.3.*

**Conclusion first. With the current mask and no field lens the global Fresnel fit gives F/17.17 (SLS201 lamp) and
F/17.16 (632 nm laser diode), 1.6-1.7 % slower than the target 16.89; but in 10 mm windows the same scans give
16.8-17.7 and 15.9-17.8, so the method carries a systematic of at least ±3-5 % on these beams, larger than the offset
from the target. The data do not justify a new mask cut.**

*8 Nov: the global values and the window ranges below stand as measured. Their reading changed (4.8): the window
dependence comes from the Fresnel fit, not from the beam (4.8.3), and all estimators of these two scans, corrected by
simulation, give F/17.2 ± 0.35 (±2 %) (4.8.5), which replaces "±3-5 %" as the uncertainty of the current mask.*

*10 Nov 2026: the SHS F/# of this section are corrected for the lenslet size in pixels (3.1): 17.452 -> 17.271 (lamp),
17.53 -> 17.35 (diode); rim fit 17.13 / 17.14 added; the "SHS 1.6 % slower than Fresnel" becomes 0.6 % (50 % edge) and
−0.2 % (rim fit). The "F/17.2 ± 0.35" of the 8 Nov note is withdrawn (4.8.5).*

**Question.** Is the current mask at the target F/16.89 (A-19 / A-1 in the register)? This is the measurement that
6.3 (30 Oct) left as the decision.

**Bench.** No field lens. GC1350 on the MTS50 stage, homed at 12:5x after the power cycle; no neutral density on the GC
any more (the OD3 of 29 Oct was removed). Best focus from the spot size at stage x ≈ 6.0 mm (lamp, the DM cycling
modes of another test, so the spot size is not a quality number; log 20261106 §7); 5.785 mm from the best sharpness
with the laser diode and the SHS flat (log 20261106 §16). Two scans, each with `data/20261106/fnum/fn_scan.py` (copy of
the 27 Oct script that also takes a shutter dark at every position and subtracts it; the light frames stay raw):

| | scan 1 (13:02) | scan 2 (17:49) |
|---|---|---|
| source | SLS201 lamp through the fibre, wheel empty | laser diode 632 nm through the fibre, wheel position 2 (OD 1.21) |
| DM | Fizeau flat | SHS flat of 6 Nov (report `dm_calibration` 7.4) |
| positions | 39, 12-49.95 mm | 39, 12-49.95 mm |
| frames per position | 3 | 8 |
| exposure | 18-670 ms | 78 ms at 12 mm to 1.88 s at 45-50 mm |
| saturation, border | none | 6 isolated saturated pixels at 14 mm (laser peaks); beam never on the border |

**Method.** Each scan is analysed with the Fresnel/Debye fit of 3.4 (`data/20261106/fnum/fresnel_fit.py`, band
"halogen" for the lamp and "diode" for the laser) and with the 50 % edge ellipse of 3.3 (`fn_scan_fit.py ... 0.5 10`).
Then the window test (3.4): the F/# is fitted in sliding 10 mm windows. Read the windows like this: the R_g of each
image comes from a model of the edge profile; if the profile keeps its shape along the cone, the model is equally
good everywhere and all windows agree (27 Oct, LED and round ring: ±0.07); if the profile changes shape, R_g is biased
differently at different distances and the windows disagree.

**Results** (± = statistical error of the global fit only; log 20261106 §10, §18):

| estimator | SLS201 lamp | laser diode 632 nm |
|---|---|---|
| **Fresnel fit, global** | **17.174 ± 0.025**, focus x 6.37 mm | **17.16 ± 0.08**, focus x 6.06 mm |
| Fresnel residuals of R_g, RMS / blur | 2.5 µm / 19 µm | 7.4 µm / 42 µm |
| Fresnel with other spectra (tests) | flat 0.50-0.90 µm 17.167; mono 0.65 µm 17.297 | 0.63 / 0.65 / 0.68 µm: 17.16 / 17.18 / 17.20 |
| **Fresnel, sliding 10 mm windows** | **16.8-17.7** (17.7 at x 21-26 mm, 16.8 at 36-39 mm) | **17.5-17.8 for windows centred 21-34 mm; 15.9-16.5 at 36-44 mm** |
| R_g / R50 along the scan | 1.11 -> 1.06 | 1.13 -> 1.04 |
| 50 % edge ellipse, global | 17.83 ± 0.04, focus 7.24 mm | 17.62 ± 0.03, focus 7.11 mm |
| 50 % edge, sliding windows | 17.37-18.63 | 17.27-18.46 |
| second moments × 3.04, sliding windows | 18.4-18.75 | 18.30-18.43 |

The table has one row per estimator and one column per scan. The 50 % edge is biased slow by 2-5 % (3.3, C-01) and
the second moments depend on the profile shape for their scale, so only the Fresnel rows estimate the F/#.

![Figure 4.7a. Cone scan with the SLS201 lamp, current mask, DM on the Fizeau flat, 39 stage positions of 3 frames each, shutter dark subtracted (6 Nov 13:02, log 20261106 §10). Top row: measured edge profile (grey dots, azimuthal mean of the intensity in camera units against the equivalent radius in mm) and the Fresnel fit (orange) at stage 18, 33 and 49 mm. Bottom left: residuals of the fitted geometric radius R_g from the straight line, in µm, against stage position, for the assumed spectrum (blue, 2800 K halogen × camera QE, F/17.17) and two test spectra (orange monochromatic 0.65 µm, green flat 0.50-0.90 µm). Bottom centre: F/# from a straight line fitted in a sliding 10 mm window, plotted at the window centre; dotted line = target 16.89. Bottom right: R_g divided by the 50 % edge radius. What to see: the fit follows the profiles, but the residuals are structured (±5 µm) and the window F/# falls from 17.7 to 16.8 between x 24 and 36 mm. Conclusion: the global F/17.17 hides a ±2.5 % dependence on the part of the cone used.](fig/fresnel_fit_sls201_mask_20261106.png)

![Figure 4.7b. The same analysis for the 632 nm laser diode, current mask, DM on the SHS flat of 6 Nov, wheel position 2, 39 positions of 8 frames each (6 Nov 17:49, log 20261106 §18). Panels as in Figure 4.7a; the four curves are the assumed wavelengths 0.632 µm (blue, the diode), 0.63, 0.65 and 0.68 µm (tests), almost on top of each other. What to see: at 33 mm the model follows the profile; at 49 mm the measured profile carries rings near 0.9-1.1 mm that the smooth model does not reproduce; the residuals reach ±15 µm, and the window F/# is 17.5-17.8 up to x ≈ 34 mm, then drops to 15.9-16.5. Conclusion: the global F/17.16 agrees with the lamp, but the window dependence is larger with the narrowband source.](fig/fresnel_fit_diode_mask_20261106.png)

**Why the windows disagree (own reading, hypothesis C-56).** *(Superseded on 8 Nov by 4.8.3: the exposure changes,
darks, flux drift, saturation and smear are ruled out; the methods that fit no model give a straight cone over the
whole diode scan, so the beam profile is not what bends the Fresnel windows; the most likely cause is the fit trading
the fitted blur against the radius on images with rings. The paragraph is kept as written on 6 Nov.)* Figure 4.7c compares the beam images of the two scans
at the same stage positions. The diode beam is apodised, with a soft edge, concentric fringes, dust rings and a bright
ring around the shadow of the central hole (Fresnel diffraction of the hole, strong with coherent light). The lamp beam
has a sharper edge and a smoother interior, although it also shows dust shadows and a ring around the hole. The
Fresnel model assumes one smooth pupil profile for the whole scan; with the diode the edge profile changes along the
cone (R_g / R50 from 1.13 to 1.04, Figure 4.7b) and the window F/# drops exactly where rings appear near the edge.
**The window dependence is therefore not caused by the lamp spectrum** (it is as large or larger with a 632 nm line);
the cause proposed here, a profile shape that changes along the cone, is not yet tested. The deciding test is the
Fresnel fit with the measured pupil profile of the same source (below) and the window test on its result (7).

![Figure 4.7c. GC1350 images of the output beam at stage 18, 33 and 49 mm (left to right), dark subtracted, each normalised to its maximum (grey scale bar on the right of each panel), axes in mm on the sensor. Top row (a-c): laser diode 632 nm, DM on the SHS flat, wheel position 2 (panel titles carry the run name diode_shsflat_174921). Bottom row (d-f): SLS201 lamp, DM on the Fizeau flat (run mask_sls201_130202). The dark disc in the centre is the shadow of the hole of the 45° holed mirror. What to see: the diode beam fades towards a soft edge and is covered with fine coherent fringes and dust rings, with a bright ring around the hole shadow; the lamp beam has a sharper rim. Conclusion: the two sources illuminate the pupil very differently, and the profile shape the Fresnel model assumes is not the same along the scan.](fig/cone_images_diode_vs_lamp_20261106.png)

**The pupil on the SHS with the two sources** (method 3.1, `pupil_quality.py`; log 20261106 §8, §14; C-51). Lamp:
10 raw frames at 13:01, DM on the Fizeau flat; diode: 6 raw frames at 16:54, wheel position 1, DM on the Fizeau flat.
Values are means over the frames (the standard deviation between frames is ≤ 0.002 lenslet for D, so it is not
shown).

| quantity | SLS201 lamp | laser diode 632 nm | HeNe (30 Oct, log 20261030 §8) |
|---|---|---|---|
| 50 % edge diameter D | ~~38.200~~ 38.601 lenslets (10 Nov) | ~~38.02~~ 38.416 lenslets (10 Nov) | – |
| SHS-scale F/# (F = 50 mm / D) | ~~17.452~~ **17.271** (10 Nov) | ~~17.53~~ **17.354** (10 Nov) | ~~17.45-17.46~~ 17.27-17.28 (29 Oct, C-10; × 0.98961) |
| SHS-scale F/#, rim fit (marginal ray; 4.8.4; added 10 Nov) | **17.13** (R = 19.460 ± 0.004 lenslets, N = 10) | **17.145** (R = 19.442 ± 0.002, N = 6) | – |
| axis ratio | 1.004 | 1.007 | – |
| edge / centre (0.85-0.95 R vs 0.3-0.6 R) | **0.59** | **0.37** | 0.30 |
| radial profile | falls linearly from ~1.08 at 0.3 R to ~0.55 at 0.97 R | peaks at 0.2 R, falls almost linearly to ~0.35 at the edge | – |
| uniformity (std / mean, 0.30-0.85 R) | 0.20 | 0.35 | – |
| first azimuthal harmonic | 8 % | 11 % | – |
| hole shadow diameter / D | 0.104 | 0.103 | – |
| hole shadow offset from the pupil centre | 1.24 lenslets (3 % of D) along camera y, 0.05 along x | – | – |

![Figure 4.7d. SHS pupil with the SLS201 lamp, mean of 10 raw frames, dark subtracted, DM on the Fizeau flat (6 Nov 13:01, log 20261106 §8). (a) Irradiance map smoothed over one lenslet, normalised to the median inside the pupil (colour bar), axes in camera pixels (one lenslet ≈ 22 px); orange line = 50 % edge, 38.20 lenslets = F/17.45 on the SHS scale (10 Nov: 38.60 lenslets = F/17.27 with the measured lenslet size, 3.1); the dark square in the centre is the shadow of the hole of the 45° holed mirror. (b) Azimuthal median of the irradiance against radius in units of the 50 % edge radius (dashed vertical line = edge, dotted horizontal = 50 %). What to see: round edge, a darker cross along the two axes through the centre, a profile falling linearly from 0.3 R to the edge. Conclusion: round pupil, moderately apodised (edge 0.59 of the centre).](fig/shs_pupil_quality_lamp_20261106.png)

![Figure 4.7e. The same for the laser diode, mean of 6 raw frames of 13 ms (6 Nov 16:54, log 20261106 §14); same panels and colour scale as Figure 4.7d. What to see: the irradiance peaks at 0.2 R (1.35 times the median) and falls almost linearly to ~0.35 at the edge; the map is mottled on the lenslet scale, with single dark lenslets near the rim. Conclusion: strongly apodised, mottled illumination; the 50 % edge diameter is 0.5 % smaller than with the lamp because of the profile, not because the pupil changed.](fig/shs_pupil_quality_diode_20261106.png)

- **The pupil is round with both sources** (axis ratio 1.004-1.007), as on 28-29 Oct (C-10).
- **The apodisation depends on the source**: edge / centre 0.59 (lamp), 0.37 (diode), 0.30 (HeNe). It must be measured
  with the source in use for any method that models the pupil (depth of focus 3.8, Fresnel fit 3.4) (A-18).
- **SHS scale vs Fresnel**: ~~17.452 / 17.174 = **1.016** with the lamp on the same day; on 26 Oct the sharpest SHS value
  was 1.5 % slower than Fresnel (C-04). The offset is constant within the ±2 % SHS systematic.~~ With the diode the 50 %
  edge gives 17.53, +0.5 % from the lamp: an estimator effect of the illumination profile (C-04).
  *(Superseded 10 Nov 2026, lenslet pitch, 3.1.)* **10 Nov:** with the lamp on the same day, SHS / Fresnel =
  17.27 / 17.17 = **1.006** at the 50 % edge and 17.13 / 17.17 = **0.998** with the rim fit; on 26 Oct, 15.89 / 15.82 =
  1.005. **The SHS and the cone scan agree within 0.6 % (0.2 % with the rim fit)**, two instruments that share no
  scale (collimator and lenslets against camera pixels and stage). The diode 50 % edge (17.35) is still +0.5 % from the
  lamp; the rim fits of the two sources agree within 0.1 % (17.13 / 17.145).
- The hole shadow is 10 % of the pupil diameter. Its offset of 1.24 lenslets (3 % of D) from the pupil centre is of the
  same size as on 5 Nov (1.4 lenslets, report `shs_repeatability` 4.3); the direction cannot be compared, because the
  two analyses use different coordinates.

**All indicators of the current mask** (no field lens):

| indicator | F/# | date, source | systematic | reference |
|---|---|---|---|---|
| ~~**all estimators of the two 6 Nov scans, corrected to the marginal ray (added 8 Nov)**~~ *(withdrawn 10 Nov, 4.8.5)* | ~~**17.2 ± 0.35**~~ | ~~7-8 Nov, stored data~~ | ~~±2 % (spread of estimators and sources)~~ | 4.8.5 |
| **lamp estimates that locate the rim directly (10 Nov)**: Fresnel whole scan / far half; SHS rim fit | **17.17 / 17.04; 17.13** | 6 Nov, lamp | stage scale (≤ 0.6 %, 3.4) and pixel for the cone; collimator (±1 %) for the SHS | 4.8.5 |
| cone scan + Fresnel fit, global | 17.17 / 17.16 | 6 Nov, lamp / diode | ±3-5 % (windows) *(8 Nov: superseded by the row above)* | this section |
| depth of focus (own analysis) | 16.7-17.2, ~16.9 after the known-case bias | 30 Oct, HeNe | 3-6 % (apodisation) | 3.8, 4.6 |
| membrane calibration of the sizing (own computation) | 17.4 for the mask as specified | 28 Oct | 2.8 % between calibrations | 6.3 |
| SHS scale | ~~17.45 (lamp), 17.53 (diode)~~ 17.27 / 17.35 at the 50 % edge, 17.13 / 17.145 rim fit (10 Nov) | 6 Nov | ±2 % (conjugation), collimator ±1 %; ~~1.5-1.6 % slow of Fresnel~~ 0.6 % slow (50 % edge) / 0.2 % fast (rim) of Fresnel (10 Nov) | 3.1 |
| target | 16.89 | OpticStudio | – | 2.1 |

**Limits.** One scan per source; the two scans differ in DM command too (Fizeau flat vs SHS flat), which changes the
wavefront by a few tens of nm of low order and not the cone geometry, but it may change the pupil illumination; the
Fresnel fit uses a smooth model pupil, not the measured profile; the stage focus differs between estimators (6.06-7.24
mm), as expected from their biases.

### 4.8 Current mask: why the F/# estimates disagree, and the best value (7-8 Nov)

*New on 8 Nov 2026 (log 20261107 §6 with its correction of 8 Nov; log 20261108 §2; register C-56, C-61, C-62, C-63).
Stored data only: no instrument was opened. Terms: glossary 2.3, 2.4; definitions: 3.9.*

**Conclusion first. The F/# estimates of the current mask disagree mainly because each method defines the beam edge
differently on a non-uniform pupil; a simulation of a beam of known F/# with the measured pupil profiles reproduces
the offsets. Correcting every estimator by its simulated offset gives F/17.2 ± 0.35 (±2 %), 1.8 % slower than the
target 16.89, which lies inside that band. The method cannot yet tell 16.9 from 17.2.**

*10 Nov 2026 (review R-20261109-02, -03, -04): the explanation of the offsets stands as a pattern; **the best value
"F/17.2 ± 0.35" is withdrawn** and replaced by the lamp table of 4.8.5; the laser-diode corrections are a test of the
method, not a measurement (4.8.2); the SHS values of 4.8.1 are corrected for the lenslet size (3.1).*

**Question** (user, 7 Nov). Why do our many F/# values disagree with each other, even leaving the target aside, and
what is the best value we can give today?

#### 4.8.1 Inventory of the estimates

**Method.** Every F/# estimate made since October was listed with its source, instrument, definition of the edge,
range of distances and log section (`data/20261107/fnum_triage/inventory.py` -> `inventory.csv` / `.json` / `.out`,
45 estimates; values re-read from the stored JSON files, nothing re-fitted). For every cone scan the 50 % edge and
second-moment values were divided by the Fresnel value of the same images, so that the stop and the source drop out.

**The current mask** (no field lens; values as measured, log 20261107 §6):

| method | edge definition (3.9) | date, source | F/# | range | ratio to Fresnel of the same scan / day |
|---|---|---|---:|---|---:|
| cone scan + Fresnel fit, global | marginal ray (model) | 6 Nov, SLS201 lamp | 17.17 | windows 16.83-17.74 | 1 |
| same | same | 6 Nov, laser diode | 17.16 | windows 15.88-17.78 | 1 |
| cone scan, 50 % edge | half of the local step | 6 Nov, lamp / diode | 17.83 / 17.62 | windows 17.37-18.63 / 17.27-18.46 | 1.038 / 1.027 |
| cone scan, second moments × median k | σ × 2.80 (lamp) / × 3.04 (diode) | 6 Nov, lamp / diode | 18.58 / 18.37 | windows 18.38-18.75 / 18.30-18.43 | 1.082 / 1.071 |
| SHS pupil, 50 % edge | half of the local step on the pupil image | 6 Nov, lamp / diode | ~~17.45 / 17.53~~ 17.27 / 17.35 (10 Nov) | ±2 % scale (3.1) | ~~1.016 / 1.021~~ 1.006 / 1.011 (10 Nov) |
| SHS pupil, rim fit (added 10 Nov) | rim of the pupil (marginal ray), 4.8.4 | 6 Nov, lamp / diode | 17.13 / 17.145 | collimator ±1 % | 0.997 / 0.999 |
| SHS pupil, 50 % edge | same | 28 Oct / 29 Oct | ~~17.58 / 17.45~~ 17.40 / 17.27 (10 Nov) | ~~17.34-17.55~~ 17.16-17.37 on 29 Oct (10 Nov) | – |
| depth of focus F_def (own fit, 3.8) | defocus rate, Gaussian apodisation free / SHS-measured | 30 Oct, HeNe | 16.72 / 17.17 | – | 0.974 / 1.000 (to the lamp Fresnel value) |
| depth of focus F_scale | PSF size on the pixels | 30 Oct, HeNe | 16.85 | – | 0.981 |
| sizing predictions (own, 6.3) | Fresnel-scaled | 28 Oct | 16.89 / 17.38 | design-mask / membrane calibration | – |
| target (OpticStudio WFNO) | marginal ray | – | 16.89 | – | – |

A row is one method; "ratio to Fresnel" is that method's F/# divided by the Fresnel F/# of the same scan (for the SHS
and the depth of focus: of the lamp scan), so values above 1 mean the method reads a slower beam.

**Result.** On every stop used since October, and with every source, the 50 % edge reads 1.02-1.05 times the Fresnel
value and the second moments 1.05-1.08 times (inventory: 23 mm ring 1.029 / 1.061 with the LED, membrane 1.021 /
1.052, design mask 1.052 / 1.058, current mask above). A systematic offset that repeats on every stop is the signature
of a definition, not of a random error (Figure 4.8a).

![Figure 4.8a. Every output F/# estimate (log 20261107 §6, `data/20261107/fnum_triage/inventory.png`). (a) Current DM mask, no field lens: one row per estimate (method, date, source in the label); circles are measurements, squares the predictions of the mask sizing (6.3), the diamond the OpticStudio target 16.89 (also the dotted vertical line); colour by source: orange SLS201 lamp, red 632 nm laser diode, blue HeNe, grey not stated; the bar is the range of the 10 mm windows for the cone scans, the stated range for the depth of focus and the 29 Oct SHS, ±2 % for the other SHS values. (b) Each estimator divided by the Fresnel F/# of the same stop, for every stop used since October (rows): circles the 50 % edge (left of each pair, 1.02-1.05) and the second moments × median k (right, 1.05-1.08); triangles the SHS, the depth of focus (DoF, free and SHS-measured apodisation), the OTF cut-off and the PSF fit; the thick horizontal bar under each row is the range of the Fresnel F/# in 10 mm windows divided by its global value. What to see: (a) the values of the current mask spread from 16.7 to 18.6; (b) the 50 % edge and the second moments are slower than the Fresnel fit by the same amount on every stop and source. Conclusion: most of the spread is a systematic offset per method.](fig/fnum_inventory_20261107.png)

#### 4.8.2 Simulation of a beam of known F/# analysed with the bench programs

**Question.** Are the offsets of 4.8.1 what a perfect beam with our pupil would give, or a defect of the bench?

**Method** (`data/20261107/fnum_triage/cone_sim.py`, own computation; log 20261107 §6), step by step:
1. *Pupil.* The pupil profile is taken from the SHS frames of 6 Nov (azimuthal median, 4.7): lamp and diode, between
   0.17 and 0.90 of the radius; constant inside 0.17; linear extrapolation of 0.6-0.9 to a **hard** rim at t = 1
   (assumed: the SHS averages over one lenslet, 0.053 in t, so it does not resolve the rim; 4.8.4 measures it); hole
   shadow of radius 0.052. Variants: uniform pupil, HeNe-like Gaussian (edge / centre 0.30), no hole, soft rim.
2. *Images.* For each of the stage positions of the 6 Nov scans, the image of a converging beam of **known F/17.17** is
   computed with the paraxial Debye integral (the same physics as the Fresnel model of 3.4), summed over the spectrum
   (halogen band for the lamp, 632 nm for the diode, plus a 10 µm source blur for the lamp), rendered on the 4.65 µm
   GC1350 pixels with background, shot and read noise, and averaged over 3 or 8 frames as on the bench.
3. *Analysis.* The simulated images go through **copies of the bench programs**: `analyse()` of
   `data/20261106/fnum/fn_scan.py` (50 % edge, second moments), `fn_scan_fit.py` (straight lines, windows) and
   `fresnel_fit.py` (Fresnel fit). The estimator divided by 17.17 is its bias b.
4. *Comparison.* b of each estimator is compared with the bench ratio to Fresnel of 4.8.1.

**Why it works.** The true F/# is known in the simulation, so b isolates what the definition and the pupil do; the
analysis code is the same as on the bench, so b includes every step of the pipeline.

**Result** (log 20261107 §6; `cone_sim.out`, `cone_sim_compare.out`):

| method | lamp, bench | lamp, simulation | diode, bench | diode, simulation |
|---|---|---|---|---|
| edge at 50 % of the local step | 1.038 | 1.054 | 1.027 | 1.032 |
| second moments × median k | 1.082 | 1.066 | 1.071 | 1.074 |
| Fresnel fit (simulation: / true F) | 1 | 0.997 | 1 | 0.997 |

A row is one method; bench columns: F/# divided by the Fresnel F/# of the same scan; simulation columns: F/# divided
by the Fresnel F/# of the simulated scan (last row: Fresnel divided by the true 17.17).

- The offsets are reproduced: ~~within 0.5 % for the diode~~, within about 1.5 % for the lamp. *(10 Nov 2026: "within
  0.5 % for the diode" is **not supported**, review R-20261109-03, see the note below.)*
- On the simulated scans the Fresnel fit recovers the true F/# within 0.1-0.6 % (hard rim), its 10 mm windows stay
  within about ±1.5 %, and its fitted blur stays near zero; on the bench the windows move by 5-11 % and the fitted blur
  of the diode scan grows to 70 µm (Figure 4.8b, panels b and d). The window dependence is therefore **not** a property
  of a perfect beam with our pupil (4.8.3).
- Second moments with k computed from the pupil profile ("pupil k") read within 0.6 % of the truth; thresholds at a
  fraction of the image maximum are off by −4 % to +100 % depending on threshold and source (`cone_sim.out`).
- Methods without the cone (`pupil_methods.py` -> `pupil_methods.out` / `.png`, own computation): the SHS 50 % edge
  reads 0.4 % (lamp) to 1.3 % (diode) slow from the profile alone; the depth-of-focus F_def is unbiased within 0.2 %
  when the apodisation is free or matched, but 1.7 % (lamp) to 4-5 % (diode, HeNe) slow if a uniform pupil is assumed;
  the OTF cut-off with a noise floor of 10⁻³-10⁻² reads 1-8 % slow.
- **Corrected values (7 Nov).** Each bench estimator divided by its simulated b: lamp 50 % edge 16.98, Fresnel 17.23,
  moments with pupil k 17.22; diode 17.14, 17.21, 16.89 (`cone_sim_compare.out`). Log 20261107 §6 summarised this as
  "about F/17.1 ± 0.3 (±1.5-2 %)". *(Superseded on 8 Nov by 4.8.5, after the rim was measured.)*

**Limits** (independent reviewer, log 20261107 §6).
- The true F/# of the simulation was set to the bench Fresnel value (17.17). So "simulation 17.66 vs bench 17.62"
  restates the ratio test; it is **not** an independent agreement on the absolute value. Whether b changes with the
  true F/# (the diffraction offsets scale with the Fresnel number, ∝ F⁻²) was not tested (A-36).
- Aberrations, the near field of the pupil (the real pupil is re-imaged, not at infinity) and a source of finite
  angular size other than the 10 µm lamp blur are not simulated, so the simulation cannot rule them out.
- The rim was assumed hard; 4.8.4 measures it and shows that the biases depend on it.
- **Added 10 Nov 2026 (review R-20261109-03): the laser-diode pupil profile does not describe the beam of the diode
  scan.** Every correction that does not locate the rim itself (50 % edge, second moments) depends on the pupil
  profile. For the lamp, the SHS frames (13:01) and the cone scan (13:02) were taken together, with the DM on the same
  flat. For the laser diode, the SHS frames were taken at **16:54 with the filter wheel at position 1 and the DM on the
  Fizeau flat**, while the scan ran at **17:49 with the wheel at position 2 and the DM on the SHS flat**, and the diode
  flux drifts by up to ×1.6 in 30 min (log 20261106 §14; bench recap). The profile used is therefore not known to
  describe the beam during the scan. In plain words: **the diode scan is a test of the method, not a second measurement
  of the F/#**, and the agreement "within 0.5 %" of the diode ratios cannot be read as a validation. The reviewer's own
  computation with encircled-energy radii (not repeated by us) finds the diode values 2.5 % faster than the lamp with
  every profile-based estimator, consistent with a wrong profile. The profile is also an azimuthal median and is
  extrapolated over the outer 10 % of the radius, for both sources. For any profile-based estimator the SHS profile must
  be taken immediately before and after the scan, with the same source state and DM flat (A-37).

![Figure 4.8b. Simulated cone scans of known F/17.17 with the measured pupil profiles, analysed with copies of the bench programs, compared with the bench scans of 6 Nov (log 20261107 §6, `data/20261107/fnum_triage/cone_sim_compare.png`). (a) Each estimator (columns: Fresnel fit, 50 % edge, second moments × median k, second moments × pupil k, thresholds at 5 %, 13.5 % and 50 % of the image maximum) divided by the true F/#, for seven pupil models (dots: grey uniform, black uniform with hole, orange lamp profile with hole and halogen band, light orange without hole, red diode profile with hole at 632 nm, pink without hole, blue Gaussian edge 0.30 with hole, violet diode with hole and soft rim 0.04); thin bars on the Fresnel column: range of the 10 mm windows; stars and thick bars at the right of a column: the bench, estimator divided by the bench Fresnel value (orange lamp, red diode). (b) Fresnel F/# in sliding 10 mm windows against the window centre (distance from focus): simulations solid, divided by the true F/#; bench dashed, divided by its global Fresnel value. (c) Ratio of the marginal-ray radius to the 50 % edge radius along the scan (simulations solid, true radius; bench dashed, fitted R_g). (d) Blur fitted by the Fresnel fit along the scan, in µm. What to see: (a) the bench stars sit among the simulated dots of the 50 % edge and second-moment columns; (b) the simulated windows stay within about 1.5 %, the bench diode windows drop by 6-7 % beyond 30 mm; (d) the fitted blur stays below 10 µm in the simulations and grows to 70 µm on the bench diode scan. Conclusion: the offsets between methods are reproduced; the window dependence is not.](fig/fnum_cone_sim_compare_20261107.png)

#### 4.8.3 The window dependence of the Fresnel fit: not the exposure; the fit itself

**Question.** The diode Fresnel F/# is 17.5-17.8 in windows centred at 21-34 mm and 15.9-16.5 at 36-44 mm (4.7). The
reviewer of 7 Nov suspected the camera exposure changes made during the scan, together with the diode flux drift.

**Method** (`data/20261107/fnum_checks/exposure_check.py` -> `.out` / `.json`, `exposure_check_resid.png`,
`exposure_check_frames.png`; log 20261108 §2). The prediction and the criterion were written before running it: an
exposure effect would show steps in the radius residuals **at** the exposure changes, at least twice the scatter
elsewhere, and a model "straight line + one offset per exposure block" would beat a smooth curve. Steps:
1. the exposure blocks were read from `scan.jsonl`: each scan has 7 blocks, the exposure changing every 3-9 mm (diode
   0.13-1.88 s, lamp 0.05-0.67 s), also between 16 and 35 mm where the windows agree (the 7 Nov log said "at 36 and
   44 mm"; corrected on 8 Nov);
2. the jump of the radius residual across each exposure change was compared with the same jump at the 25 positions
   where the exposure does not change;
3. the residuals were fitted with a line, a quadratic, a cubic and "line + offset per block", compared by BIC (2.4);
4. the Fresnel fit was repeated with pixel-by-pixel shutter darks instead of one mean dark value
   (`fresnel_fit_dark.py`); flux per unit exposure, peak level, halo and camera smear were read from the frames;
5. the same for the model-free estimators (50 % edge, second moments).

**Result.**
- Diode, Fresnel radius: jumps at the 5 exposure changes inside the fitted range +1.9, +5.3, −0.2, −3.0, −17 ± 10 µm;
  the same test at the 25 other positions: rms 9.3 µm, max 24 µm. No step at the exposure changes. A smooth curve fits
  better than line + offsets per block (BIC −354 against −335).
- Lamp, Fresnel radius: jumps ≤ 2.3 µm (control rms 1.4 µm); its offsets per block follow a smooth curve.
- Darks per pixel: F 17.162 -> 17.177 (diode), 17.174 -> 17.173 (lamp); windows unchanged. Flux per unit exposure drifts
  smoothly (diode 0.91 -> 1.10 over 13 min) and does not correlate with the radius residuals (r = +0.03 diode, −0.10
  lamp). Peak 0.41-0.79 of full scale (no saturation); smear 0.07-0.12 % of the level.
- **Model-free estimators give a straight cone on the diode scan:** second moments F/18.39 in 16-35 mm and 18.39 in
  36-50 mm, while the Fresnel fit gives 17.63 and 16.30 on the same two segments (lamp Fresnel: 17.37 and 17.04).
- The blur fitted per image grows from 4 to 70 µm on the diode scan and changes together with R_g (Figure 4.8c, a2);
  the diode images far from focus carry rings, most likely dust seen in coherent light (4.7, Figure 4.7c).
- **Stage still during the frames** (user question, 8 Nov): `fn_scan.py` waits until the KDC101 reports the move
  finished, then 0.5 s, then reads the encoder, then tunes the exposure, then takes the 8 analysed frames. Encoder
  read-back minus commanded position: max 0.17 µm, rms 0.08 µm (diode) and 0.15 / 0.07 µm (lamp), 39 points each,
  much smaller than the 10-15 µm wandering of the Fresnel radius. Not checked: a read-back after the frames, and
  vibration after the stop (which would blur the edge, not move it).

**Reading.** The exposure changes, the darks, the flux drift, saturation and smear are **ruled out** as the cause.
Since the images themselves give a straight cone when no model is fitted, the Fresnel windows bend because of the
fit: besides the radius it fits a blur, and on images with rings the two trade against each other. This mechanism is
**the most likely cause, inferred, not proven**: blur and radius move together, but a direct test is missing. A first
hint from the stored blur test of 7 Nov (`fresnel_fit_blurtest.py`, `run_blurtest.out`; window ranges read by this
writing session from its JSON outputs): forcing the blur to grow in proportion to the distance from focus lowers the
diode window range from 15.88-17.78 to 16.11-17.45 and the lamp range from 16.83-17.74 to 16.90-17.50, i.e. it reduces
but does not remove the dependence; the global F moves to 16.96 (diode) and 17.15 (lamp). The lamp windows also drift
by about 2 % without strong rings. The forward-model fit (4.8.7) would remove the separate blur parameter.

![Figure 4.8c. Exposure check on the two cone scans of 6 Nov, diode (top row) and lamp (bottom row) (log 20261108 §2, `data/20261107/fnum_checks/exposure_check_resid.png`). (a1, b1) Measured beam radius minus a straight line, in µm, against the stage position; grey vertical lines are the exposure changes; orange the Fresnel fit of 6 Nov (one mean dark value) and violet the refit with pixel-by-pixel darks, on top of each other; blue the 50 % edge; green the second moments × median k. (a2, b2) Blur fitted by the Fresnel fit (Gaussian sigma, µm), both dark treatments; dotted line 0.03 × R_g for scale. (a3, b3) F/# fitted inside each exposure block (dots with horizontal bars spanning the block; colours as in a1) and over 16-35 and 36-50 mm (thick horizontal bars); dotted line the target 16.89. (a4, b4) Against the time from the first image: net flux per unit exposure normalised to its median (orange) and peak level divided by half of full scale (grey); grey vertical lines the exposure changes. (The titles of panels 3 and 4 overlap in the original figure.) What to see: no step at the grey lines in any curve; the diode Fresnel radius wanders by 10-15 µm between them while the 50 % edge and the moments stay within a few µm; the diode blur grows to 70 µm; the flux drifts smoothly. Conclusion: the window dependence is not an exposure effect; it belongs to the Fresnel fit.](fig/fnum_exposure_check_20261108.png)

#### 4.8.4 The pupil rim measured on the SHS, and how much the corrections depend on it

**Question.** The corrections of 4.8.2 assumed a hard pupil rim. How sharp is the rim really, and how much do the
corrected values move with it?

**Method** (log 20261108 §2; prediction written before the run):
1. `shs_rim.py` -> `shs_rim.json` / `.png`: on the raw SHS frames of 6 Nov (lamp 10 frames, diode 6 frames, dark
   subtracted) the power of every lenslet is modelled as the pupil profile (a smooth function of radius) times a hard
   rim blurred by a Gaussian of width s, **integrated over the lenslet aperture**, so that the one-lenslet sampling is
   not mistaken for a soft rim; s is fitted. Validation on synthetic lenslet powers with the same geometry and noise and
   a known rim (same pipeline).
2. `cone_sim_rim.py`: the simulation of 4.8.2 repeated with five rims (hard; soft s = 0.0075, 0.02, 0.04; a one-sided
   ramp over the last 4 % of the radius) and with a second Fresnel fit whose blur is proportional to the distance from
   focus; 10 cases (`cone_sim_rim_*.json`, `cone_sim_rim_run.txt`).
3. `rim_sensitivity.py` -> `.out` / `.png`: each bench estimator (5: Fresnel free blur, Fresnel proportional blur, 50 %
   edge, moments × median k, moments × simulated k) divided by its bias for each rim.

**Result.**
- Rim width: **s = 0.0074 R (lamp, sd 0.0001 over 10 frames) and 0.0058 R (diode, sd 0.0005 over 6 frames)**. The
  method's floor is ~0.003 R (a hard rim injected comes back as 0.003 ± 0.003) and injected rims of 0.01-0.04 R are
  recovered within ±0.002 R (Figure 4.8d). **The rim is sharp: s ≤ 0.01 R.** The SHS sees a re-imaged pupil; the rim
  seen by the GC1350 is **assumed** to be the same.
- A soft rim biases even the Fresnel fit, which models a hard edge: b goes from 0.997 (hard) to 0.992 (s = 0.0075),
  0.985 (0.02) and 0.980 (0.04). The 50 % edge and moments × median k move by 1-3 % between rims; only moments ×
  simulated k are stable (lamp 17.13-17.23, diode 16.80-16.86 for s = 0-0.04).
- The rims compatible with the SHS do not explain the bench blur: the simulation fits blur / R_g = 0.003 for
  s = 0.0075, while the bench gives 0.019 (lamp, beyond 30 mm, nearly constant ~20 µm, more like a source size) and
  0.058 (diode), which would need s ~ 0.06, excluded by the SHS.
- The prediction (all corrected values within 17.0-17.3, ±1 %) was **not** met (next section).

![Figure 4.8d. Width of the pupil rim measured on the raw SHS frames of 6 Nov (log 20261108 §2, `data/20261107/fnum_checks/shs_rim.png`). (a) SLS201 lamp, frame light_09 of raw_130109: grey dots the power of each lenslet divided by the azimuthal level at the rim, against the elliptical radius of the lenslet centre in units of the pupil radius R; orange the model with a rim of Gaussian width s = 0.008 R (fit of this frame); light blue the same model with a hard rim (s = 0), almost on top. (b) The same for the 632 nm laser diode, frame light_05 of raw_165418 (s = 0.005 R). (c) Validation with the same pipeline on synthetic lenslet powers of known rim width: recovered against injected s (dots with error bars = standard deviation over the synthetic frames; orange lamp geometry and noise, dark red diode); dotted line recovered = injected; dashed horizontal lines the values measured on the bench (0.0074 lamp, 0.0058 diode). What to see: the drop from the plateau to zero is complete within ~0.05 R, as one lenslet of averaging alone gives; the fitted rims sit just above the method floor (~0.003 R). Conclusion: the pupil rim is sharp, s ≤ 0.01 R.](fig/fnum_shs_rim_20261108.png)

#### 4.8.5 Result: the best value of the output F/# of the current mask

*10 Nov 2026 (review R-20261109-02, -03, -04; user decision): the "Result: F/17.2 ± 0.35" below is **withdrawn**, for
the reasons given in "Correction of 10 Nov" at the end of this section, and replaced by a table of the lamp estimates,
each with the absolute scale it depends on. The 8 Nov text is kept, struck where it no longer holds.*

**Corrected values** (`rim_sensitivity.out`; log 20261108 §2): 5 estimators × 2 sources, each divided by its simulated
bias, for the rims compatible with the SHS (hard and s = 0.0075 R), 20 values:

| | lamp | diode | both sources |
|---|---|---|---|
| range, hard + measured rim, 5 estimators | 16.98-17.57 | 16.80-17.30 | **16.80-17.57, mean 17.18** |
| measured rim (s = 0.0075) only | 17.10-17.57 | 16.84-17.30 | 16.84-17.57, mean 17.23 |
| Fresnel estimators only (free and proportional blur) | 17.22-17.32 | 17.06-17.30 | 17.06-17.32 |

Each cell gives the smallest and largest corrected F/# among the estimators named in the row; the outliers are the lamp
moments × median k (17.49-17.57) and the diode moments × simulated k (16.80-16.84) (Figure 4.8e).

~~**Result: F/17.2 ± 0.35 (±2 %)** for the current mask without field lens, as a marginal-ray F/# (log 20261108 §2).~~
*(Withdrawn 10 Nov 2026, see below.)* It
replaced the F/17.1 ± 0.3 of log 20261107 §6 and the "F/17.17 / 17.16, systematic ±3-5 %" of 4.7. What the numbers are:
- 17.2 is the mean of the 20 corrected values (17.18), rounded;
- **± 0.35 is a systematic band, not a statistical standard deviation**: ±2 % of 17.2, rounded, chosen to describe the
  spread between estimators and sources. The exact half-range of the 20 values is 0.39 (±2.2 %, band 16.8-17.6); their
  sample standard deviation is 0.18 (own arithmetic on the 20 values of `rim_sensitivity.out`; 0.21 when the s = 0.02
rim is included), but the 20 values come from the same two scans and the same
  simulation, so it is not an independent error either (independent reviewer, 8 Nov);
- the target 16.89 lies 0.3 below 17.2 (−1.8 %), inside the band; the 17.4 of the membrane calibration (6.3) lies
  inside it too (+1.2 %). *(Log 20261107 §6 called 17.4 "unlikely" with the narrower ±0.3 around 17.1; with the 8 Nov
  band this no longer holds.)*
- not included in the band: the window instability of the Fresnel fit (the corrections were applied to whole-scan
  values, while the diode Fresnel F/# is 17.64 in 16-35 mm and 16.30 in 36-50 mm, 4.8.3); a possible dependence of the
  biases on the true F/# (4.8.2); scan-to-scan repeatability (one scan per source).

**With present methods the bench cannot tell F/16.9 from F/17.2.**

**Correction of 10 Nov 2026: why "F/17.2 ± 0.35" is withdrawn, and what replaces it** (review
`review/review_20261109_output_fnumber.md`, R-20261109-02, -03, -04; user decision of 10 Nov; log 20261110 §4).

*In plain words.* The 20 "corrected values" looked like five methods agreeing on two beams. They are not. Each
corrected value is the bench value of a method divided by the offset that the simulation predicts for that method;
and the simulation was itself judged by how well it reproduced the bench ratio of that method to the Fresnel fit.
Worked through, every corrected value equals the bench Fresnel F/# times a number that says how well the simulation
matched the bench for that method. So the mean (17.18) restates "the Fresnel fit gave 17.17", and the spread (±2 %)
says "the simulation matches the bench within about 2 %": **the 20 values were not an independent combination**, and
their mean is not a measurement of the F/# by five methods. Moreover the band left out the largest known term, the
change of the Fresnel F/# along the scan (lamp 17.37 in the near half and 17.04 in the far half; diode 17.63 and 16.30;
`data/20261107/fnum_checks/exposure_check.out`), and the laser-diode corrections used a pupil profile that does not
describe the beam during that scan (4.8.2, note of 10 Nov), so the diode scan is a test of the method, not a second
measurement. What is left is the lamp scan, where the SHS pupil frames and the cone scan were taken at the same time,
and the HeNe depth of focus of 30 Oct. The table lists them with the absolute scale each one depends on; **no single
best value is formed from them.**

| estimate (current mask, no field lens) | F/# | absolute scale it depends on | source (stored output) |
|---|---:|---|---|
| cone scan + Fresnel fit, whole scan 12-50 mm, lamp | 17.174 ± 0.025 (statistical) | stage travel, camera pixel (4.65 µm), hard-edge diffraction model with a blur free per image | log 20261106 §10; `data/20261106/fnum/fresnel_fit_fn_scan_mask_sls201_130202.json` |
| same, far half 36-50 mm / near half 16-35 mm | **17.036 ± 0.030** / 17.372 ± 0.057 | as above; the far half has the larger Fresnel number, where the edge model matters least (3.4, glossary 2.4) | log 20261108 §2; `data/20261107/fnum_checks/exposure_check.out` |
| same, blur forced to grow in proportion to the distance from focus | 17.149 | as above | log 20261108 §2; `data/20261107/fnum_checks/rim_sensitivity.out` (bench raw values) |
| SHS pupil, rim fit (marginal ray), lamp, 10 frames at 13:01 | **17.13** (R = 19.460 ± 0.004 lenslets) | SHS collimator focal length (nominal 50 mm, ±1 %, never measured), lenslet pitch 75 µm; no camera pixel, no stage | log 20261108 §2, log 20261110 §4; `data/20261107/fnum_checks/shs_rim.json`, `data/20261110/p1_pitch/shs_fnumber_recompute.out` |
| SHS pupil, 50 % edge, lamp (pitch corrected) | 17.27 | as the rim fit; reads 0.4 % slower than the rim from the pupil profile alone (own simulation, 4.8.2) | log 20261110 §4; `shs_fnumber_recompute.out` |
| cone-scan estimators corrected by the simulated offset, lamp, hard rim / measured rim (s = 0.0075 R): Fresnel free blur, Fresnel proportional blur, 50 % edge, moments × median k, moments × simulated k | 17.23 / 17.32; 17.22 / 17.30; 16.98 / 17.10; 17.49 / 17.57; 17.13 / 17.19 | stage, pixel, **and the simulation** (pupil profile, rim, diffraction model); not independent of the first row (above) | log 20261108 §2; `data/20261107/fnum_checks/rim_sensitivity.out` |
| depth of focus F_def, HeNe, 30 Oct (free / SHS-measured apodisation; ~16.9 after the known-case bias) | 16.72 / 17.17 | stage travel (enters as its square root, i.e. half), wavelength, pupil apodisation model (3-6 %) | log 20261030 §5; 4.6 |
| PSF scale F_scale, HeNe, 30 Oct | 16.85 | camera pixel, wavelength | log 20261030 §5; 4.6 |
| encircled-energy radii at 30-70 % of the light, lamp, with the simultaneous SHS profile | (16.93-17.09) | stage, pixel, pupil profile | **reviewer's own computation, not yet repeated by us** (`review/checks/check_20261109_fnumber_stdout.txt`); not used |

A row is one estimate; "absolute scale" is what would have to be wrong for the value to be wrong by the same factor.

**Reading (10 Nov).**
- The estimates that find the rim of the beam directly, without a simulated correction, give **F/17.04-17.17** with the
  lamp: the Fresnel fit on the whole scan (17.17) and on its far half (17.04), and the SHS rim fit (17.13). The cone
  scan and the SHS share no scale (camera pixels and stage against collimator and lenslets) and agree within 0.3 %.
  The near half of the scan (17.37) lies outside this range; it is where the beam is smallest and the diffraction model
  matters most, so it is the weakest part of the method (review R-20261109-05).
- The target 16.89 is 0.9-1.7 % below these values; the 17.4 of the membrane calibration (6.3) is 1.3-2.1 % above them.
  The scales are not verified to better than about 1 %: the stage up to 0.6 % (first interferometer check: the
  carriage moves 0.3-0.8 % less than the encoder says, which would make the cone values 0.3-0.8 % too slow; not yet a
  calibration, 3.4) and the SHS collimator ±1 %. **So the bench still cannot say whether the mask is at 16.89 or 1 %
  slower; it argues against 17.4 but does not exclude it at the level of the unverified scales.**
- The simulation-corrected values spread over 16.98-17.57; they depend on the simulation and add no independent
  information on the absolute value.
- **Decision unchanged: no new mask cut.**
- **Model-free measurement of 10 Nov.** The defocus rate read by the SHS while the DM changes the focus (review
  proposal P2: the focus shift per unit of defocus depends on the F/#, on the stage travel and on the SHS wavefront
  scale, but not on a model of the beam edge, the pupil illumination, the collimator focal length or the camera pixel)
  was attempted on 10 Nov but not measured: the DM did not act (driver off); plan and scripts are ready (log 20261110 §3).

![Figure 4.8e. Corrected bench F/# of the current mask for each estimator and each assumed pupil rim (log 20261108 §2, `data/20261107/fnum_checks/rim_sensitivity.png`). (a) SLS201 lamp scan, (b) 632 nm laser-diode scan: columns are the estimators (Fresnel fit with free blur, Fresnel fit with blur proportional to the distance from focus, 50 % edge, second moments × median k, second moments × simulated k); dots the bench value divided by the simulated bias for each rim model (black hard rim, blue soft rim s = 0.0075 as measured on the SHS, green s = 0.02, yellow s = 0.04, red one-sided ramp over the last 4 % of the radius); grey crosses the uncorrected bench values; grey band 17.1 ± 1 % (the expectation written before the run); dotted line the target 16.89. (c) Simulated bias (estimator / true 17.17) of each estimator per rim model, filled circles lamp, open squares diode, same colours. What to see: with the rims allowed by the SHS (black, blue) the corrected values spread from 16.8 to 17.6, wider than the ±1 % band that was predicted; the spread comes from the estimators more than from the rim. Conclusion (8 Nov): F/17.2 with a ±2 % band; withdrawn on 10 Nov, the corrected values are not independent of the Fresnel value and the diode corrections rest on a profile that does not describe the diode scan (4.8.5).](fig/fnum_rim_sensitivity_20261108.png)

#### 4.8.6 What the literature suggests

A web search of how others measure the F/# of a converging beam (`data/20261107/fnum_triage/web_research.md`, log
20261107 §6; several full texts were paywalled, so some sources were checked only through the abstract or a secondary
summary, as marked in the file) agrees on the principle: the definition of the edge must be stated, and fixed-level
edges on non-uniform beams are biased. Better methods, ranked for this bench:
1. **Second moments with a pupil-profile factor**: the second-moment (ISO 11146 "D4σ") width grows exactly linearly
   with z, so its cone is straight; its scale differs from the marginal ray by a factor computed from the measured
   pupil profile (for a parabolic profile sqrt(2⟨t²⟩): 0.955 for edge / centre 0.6, 0.906 for 0.3). Our own
   simulation agrees ("pupil k", 4.8.2). Needs careful background subtraction and an integration window that scales
   with the beam.
2. **Forward-model fit of the whole through-focus stack**: propagate a pupil with the measured profile and hole, fit
   only F and the focus position to all images at once; no edge is defined. The VLT deformable-secondary-mirror test
   bench (INAF) checked its F/# this way against a PROPER model, F/13.41 vs 13.36, 0.4 % (arXiv 2207.14099; checked via
   abstract / secondary summary).
3. **Scale registration of far-from-focus images**: far from focus the image is a scaled copy of the pupil, and the
   scale factor between two images gives the cone without any edge (the logic of the fibre "far-field" methods).
4. **MTF cut-off 1/(λF)** from in-focus HeNe PSFs, fitted with the modelled MTF shape (the cut-off depends only on the
   outer rim, but the GC1350 samples it with little margin).
Other options listed there: known defocus -> focus shift, SHS curvature and pupil size, a Hartmann mask in a pupil plane.
Not recommended as primary numbers: thresholds relative to the image maximum and fixed encircled-energy fractions.

**Requirement.** The MORFEO calibration unit paper is reported to give an F-number tolerance of **±1 %** at the NGS
focal plane (SPIE 12185, INAF open access; **secondary summary, the full text was not checked**). Our ±2 % band is twice
that, and a definition-dependent spread of several percent is much larger, so the definition must be fixed: the
marginal-ray F/# (above, Conventions).

#### 4.8.7 Next steps

*11 Nov 2026: the defocus rate (P2) and the repeated lamp cone scans (A-37, lamp only) are done: section 4.9. Still to do: stage scale (A-39), a mask with five calibrated pins on the DM (A-40, replaces the two-hole mask P3), the diode scans after cleaning.*

*10 Nov 2026: following the review of 9 Nov, the model-free measurements come before more analysis of the 6 Nov
scans: the defocus rate on the SHS (P2, attempted on 10 Nov, not measured because the DM did not act, log 20261110 §3), the stage scale against the
interferometer (P8, first check 10 Nov, 3.4), a two-hole (Hartmann) mask at the pupil stop (P3, needs a drilled
plate). The SHS pupil scripts need one shared function for the lenslet pitch (3.1). Any repeated cone scan takes SHS
pupil frames immediately before and after it, with the same source state and DM flat (4.8.2). The items below stay,
after these.*

- **Offline first (WRITING, stored scans; A-35):** implement the forward-model fit of the whole image stack with the
  measured pupil profile, hole and rim of each source; test it on the simulated scans of known F/# (at least two true
  F/#, e.g. 16.89 and 17.6, which also tests whether the biases depend on F: A-36), then apply it to the two 6 Nov scans
  and repeat the window test. Second-moment and scale-registration estimates as cross-checks.
- **Bench (A-37):** a scan at fixed exposure is **no longer needed** (4.8.3). Clean the dust that gives the rings on the
  diode images (user), then repeat the cone scan at least twice per source with the same DM flat, to measure the
  scan-to-scan repeatability that the band does not contain. A read-back of the stage after the frames can be added.
- Then the field-lens configuration (A-13) with the same method.

#### 4.8.8 Independent review and its cautions

- **7 Nov (log 20261107 §6): "plausible, to be verified".** The definition argument holds and the simulation really
  runs the bench code. Cautions, all included above: the uncertainty is ±1.5-2 %, not ±1 %; the match is good for the
  diode, only ~1.5 % for the lamp; the window explanation was a hypothesis with the exposure steps as an untested
  alternative (tested on 8 Nov, 4.8.3); aberrations and near-field effects are not in the simulation; the true F/# of
  the simulation was set to the bench Fresnel value, so the absolute agreement is not independent.
- **8 Nov:** log 20261108 §2 had no reviewer pass (it widens the uncertainty and runs the reviewer's own checks). A
  quick independent-reviewer check was run by this writing session on 8 Nov before folding the result (not in the
  logs): **"plausible, to be verified"** for both the definition explanation and F/17.2. Its cautions, included above:
  ±0.35 is a rounded ±2 % band, not a standard deviation (half-range 0.39); the band leaves out the Fresnel window
  instability; the dependence of the biases on the true F/# is untested; the diode moments × simulated k (16.80-16.84)
  and the lamp ratios (1.5 %) show that the offsets are reproduced in their pattern, not to 0.5 % everywhere; the
  exposure exclusion is convincing but the blur / radius mechanism is inferred; the rim on the GC1350 is assumed equal to
  the SHS one. Its cheapest proposed checks are A-36 and the windows of the fixed / proportional-blur fits (partly
  available, 4.8.3).

### 4.9 Current mask: F/# from the defocus rate (model-free) and repeatability of the cone scan (11 Nov)

**The output F/# is 17.0 ± 0.1 from the defocus rate and 17.0-17.1 from repeated cone scans: two independent
methods agree, and neither can yet tell the model value 16.89 from 17.2.** (log 20261111 §2-5; claims C-67, C-68.)

#### 4.9.1 Defocus rate: method

*Question.* The cone scan needs a definition of the beam edge (3.9). Is there a measurement of the F/# that does
not? *Idea* (review proposal P2, plan `reports/plans/20261110_p2_defocus_rate.md`): when the DM adds a known amount
of defocus to the wavefront, the focus moves along the beam by an amount that depends only on the F/#.

*Derivation.* A defocus with Noll coefficient a4 (RMS over the full pupil, in nm of wavefront) is the wavefront
W(ρ) = a4 √3 (2ρ² − 1), ρ the radius in the pupil in units of the pupil radius. Its ρ² term is 2√3 a4 ρ². A shift
dz of the focus along the axis of a beam of F-number F is the wavefront dz ρ² / (8 F²). Equating the two:
dz = 16 √3 F² a4, hence **F = sqrt(dz / (16 √3 a4))**. For F/16.89 the focus moves 7.91 µm per nm of a4 (126.5 nm of
a4 per mm), for F/17.2 8.20 µm per nm (122.0 nm per mm).

*Steps* (lamp SLS201, DM on the SHS flat of 6 Nov):
1. the DM adds a focus command in 16 states (steps between −600 and +600 nm, in mixed order, with four returns to
   zero to see drifts);
2. in each state the SHS reads the defocus actually produced (17 readings spread over the camera scan; a4 is taken
   from the curvature the SHS measures and the pupil radius measured on its raw frame, so it refers to the full pupil);
3. in each state the GC1350 camera is scanned through the focus on the stage (the scan is centred on the focus
   predicted from the SHS reading) and the position of best focus is extracted from the curve of the spot size
   against position (one parabola through the whole curve: the estimator fixed before the run);
4. a straight line through "best focus against a4" (16 points) gives the slope dz / a4, and F from the formula.

Success criteria written before the run: slope known to 0.9 % or better; every best focus within 0.45 mm of the
middle of its scan; a candidate F/# is excluded if it is more than 2 combined standard errors away.

#### 4.9.2 Defocus rate: result

Three runs were needed (log 20261111 §2-4). Run 1: too noisy (17.25 ± 0.12; scans too coarse). Run 2: not valid (the
focus fell near the end of several scans). Run 3 (15:21-16:03), with centred scans, meets the criteria:

| quantity | value |
|---|---|
| best focus minus the middle of the scan, 16 states | −0.30 to +0.26 mm |
| slope (spot size, whole curve) | −8.037 ± 0.035 µm per nm (0.44 %, standard error of the fit) |
| scatter of the 16 points about the line | 34 µm RMS |
| **F, pre-fixed estimator** | **17.03 ± 0.04** (statistical) |
| F, pre-fixed cross-check (image sharpness near its peak) | 17.09 ± 0.04 |
| F, ten different estimators of the best focus on the same data | 16.96 to 17.13 (Figure 4.9b) |

The spread between estimators (±0.085) is larger than the statistical error of each, so it is taken as the method
uncertainty: sqrt(0.037² + 0.085²) = 0.09, rounded to **F = 17.0 ± 0.1**. One reason for the spread was found and
measured: the DM focus command also produces a secondary spherical aberration (Noll 22) of 0.53 ± 0.05 % of the
defocus (primary spherical: 0.02 ± 0.15 %, none), which moves the focus of smallest spot and the focus of sharpest
image by different amounts (own estimate: 0.4 % in F; correction not applied because it was found after seeing the
data). By the rule of the plan, F/16.89 is 1.5 combined errors below and F/17.2 is 1.8 above: **neither is excluded**.

Not included in the ±0.1 (they are common to the cone scan too, or untested): the scale of the stage travel (the
10 Nov check suggests 0.3-0.8 % short, which would lower F by 0.15-0.4 %; C-66); the wavefront scale of the SHS
(lenslet pitch and focal length; F goes as its inverse square root); the pupil radius on the SHS (F goes as 1/R).

![Figure 4.9a. Defocus-rate measurement, run 3 (11 Nov, 16 DM focus states, lamp). (a) Three of the 16 camera scans of the spot size with their parabolas; the minimum is the best focus. (b) Best focus against the defocus measured by the SHS, with the fitted line: its slope gives the F/#. (c) Distance of each point from the line (34 µm RMS); dashed lines = where the points would lie for F/16.89 (green) and F/17.2 (purple): the points follow neither. (d) Drift of the defocus during each scan (up to 40 nm in 100 s), one line per state.](fig/p2_defocus_run3_20261111.png)

![Figure 4.9b. (a) F/# from the same defocus-rate data with ten ways of extracting the best focus from each camera scan (rows), for run 2 (grey squares, not valid) and run 3 (blue dots); bars = statistical error from the scatter of the 16 DM states; dashed lines = model value 16.89 (green) and 17.2 (purple). In run 3 the estimators span 16.96-17.13. (b) Signal contrast of the laser interferometer along the stage travel on 11 Nov: usable only at the far end, so the stage scale could not be measured.](fig/p2_estimators_20261111.png)

#### 4.9.3 Repeated cone scans: repeatability, and dependence on the mirror shape

*Question* (action A-37): how well does the cone scan with the Fresnel fit (3.4) repeat, and is the difference
between days real? Seven scans with the lamp, same settings as on 6 Nov (stage 12-50 mm in 1 mm steps), in two
mirror states: the "SHS flat" (the DM shape that makes the SHS read flat, saved 6 Nov) and the "Fizeau flat" (the
shape that is flat on the Fizeau interferometer, held on 6 Nov). "Geometric F" is the F/# of the Fresnel fit; "edge
F" is the straight line through the diameter at 50 % of the plateau (about 5 % high, 3.9).

| scan | mirror state, time since the DM command | geometric F ± fit error | edge F |
|---|---|---|---|
| 6 Nov | Fizeau flat, 1.5 min; lamp not through the wheel | 17.173 ± 0.025 | 17.835 |
| 1 | SHS flat, 1 min | 16.974 ± 0.016 | 17.842 |
| 2-5 | SHS flat, 9 to 38 min | 17.082, 17.095, 17.099, 17.091 (each ± 0.017) | 17.949-17.981 |
| 6, 7 | Fizeau flat, 15 min each | 16.978 ± 0.029, 17.011 ± 0.024 | 17.904, 17.937 |

What the data show (Figure 4.9c):
- **Repeatability in one state: 0.04 %.** Scans 2-5: mean 17.092, standard deviation 0.007 (N 4, 40 min, one lamp,
  one stage homing). This is repeatability, not accuracy.
- **A scan started right after a DM command is biased.** Scan 1 is 0.7 % low: the SHS read +42 nm of defocus at its
  start and −4 nm 25 min later; the focus moved during the scan. Rule adopted: no cone scan earlier than 15 min
  after a DM command.
- **The fitted F depends on the mirror shape by 0.6 %.** Settled Fizeau flat: 16.98 and 17.01 (they agree within
  the fit errors), against 17.09 with the SHS flat. The SHS sees the same defocus (within 10 nm) and the same pupil
  radius (within 0.05 %) in both states, so this is not a real 0.6 % change of the beam; it is not understood
  (candidate, not tested: the 40-50 nm of astigmatism of the Fizeau flat moves the 50 % edge).
- **The 17.17 of 6 Nov is not reproduced** by either settled Fizeau-flat scan. That scan started 1.5 min after a DM
  command and its lamp path was different; its curve shows the same signature as scan 1. It should not be used as
  the value of the cone scan (history on C-65).

Result: **geometric F = 17.09 (SHS flat) and 16.99 (Fizeau flat); as an absolute value 17.05 ± 0.1**, where ±0.1
covers the two mirror states and not the common scale errors (stage, pixel, Fresnel model).

![Figure 4.9c. Seven lamp cone scans of 11 Nov and the scan of 6 Nov. (a) Cone diameter (50 % edge) at each camera position minus the mean of scans 2-5. Scans 2-5 (blue, green, orange, purple; SHS flat) stay within ±5 µm. Scan 1 (red, started 1 min after the DM command) starts 15 µm low and converges: the focus moved during the scan. Scans 6 and 7 (brown, olive; Fizeau flat held 15 min) lie together 17-22 µm low. The 6 Nov scan (black) lies a further 5-10 µm lower up to 35 mm and joins them from 40 mm. (b) Edge F; bars = fit error; (F) = Fizeau flat. (c) Geometric F from the Fresnel fit; bars = fit error; grey band = mean ± standard deviation of scans 2-5.](fig/cone_rep_20261111.png)

#### 4.9.4 What it means

Two methods with different weaknesses (the defocus rate needs no edge definition; the cone scan needs no SHS
scale) give 17.0 ± 0.1 and 17.05 ± 0.1. Both depend on the stage scale, which could not be checked (interferometer
signal too weak, A-39). The bench is 0.6-1 % slower than the model value 16.89, with an uncertainty of the same
size. Next: a mask with five calibrated pins on the DM (A-40) to give known lengths in the pupil, the interferometer
realigned (A-39), then the field lens (A-13). Independent quick reviews of the log sections: "plausible, to be
verified"; their corrections are in the text above.

### 4.10 Five-hole mask on the DM: beam separation on the GC1350 against the SHS (12 Nov)

*New on 12 Nov 2026 (log 20261112 §2-2.2; register C-69, A-40). Provisional: one scan, quick independent check only.*

**With a mask of five small holes on the DM, the four outer beams separate on the output camera along straight lines
(residuals 0.8-1.4 µm); compared with their separation on the SHS, this gives a full-pupil F/16.98 on one axis and
F/17.14 on the other, consistent with 17.0-17.1 (4.9). The two axes differ by 0.9 % on the camera and by 0.01 % on the
SHS: a systematic effect not yet explained.**

*Why.* Every F/# so far depended on where the "edge" of the beam is put (3.9) or on a model of the beam (3.4, 3.8). A
mask with small holes at known places gives beams whose centres can be located without an edge definition: two beams
from opposite holes cross at the focus, and their separation on a camera at distance z from the focus is s = z · d / f,
with d the hole separation and f the focal length (in the pupil-to-focus geometry). On the SHS, placed after a
collimator of focal length 50 mm, the same two beams are s_SHS apart. If the SHS scale is right (F = 50 mm / pupil
diameter on the lenslets, C-04), the camera slope a = ds/dz must equal s_SHS / 50 mm; the ratio a / (s_SHS / 50 mm)
corrects the SHS F/# of the full pupil, F = F_SHS / ratio. Neither the hole distances nor any edge definition enter.

*Mask* (user, 12 Nov; microscope photo `data/photos/las_mask.jpg`): a centre hole (its beam goes back through the hole
of the 45° mirror and is lost) and four holes at the corners, each about 2.3 × 1.4 mm. Hole centres fitted with
ellipses on the photo (Figure 4.10.2): sides 10.83-10.90 mm, diagonals 15.07 and 15.67 mm.

*Steps* (log 20261112 §2.1). SLS201 lamp, DM on the Fizeau flat from 15:04. (1) SHS, 10 raw frames at 15:24 and 16:07;
(2) GC1350 on the stage at 14-50 mm in 3 mm steps, 2 frames and 2 shutter darks per position, exposure 11.1 s. Each
beam = one of the four brightest regions, located by the centroid of its dark-subtracted counts; beams named by their
place on the camera (T, B, L, R = top, bottom, left, right); SHS positions in mm with the lenslet pitch (75 µm =
21.728 px, C-64). SHSWorks cannot evaluate these frames (a few lenslets per beam); only raw frames are used.

![Figure 4.10.1. The four beams of the 5-hole mask (12 Nov 2026, SLS201 lamp, DM on the Fizeau flat; log 20261112 §2.1). (a) GC1350: centroid of each beam (T, B, L, R = top, bottom, left, right on the sensor) at the 11 stage positions 20-50 mm (14 and 17 mm left out: the beams overlap); the beams move apart along straight lines. (b) Separation of the two opposite pairs against the stage position (dots) with straight-line fits (lines) extended to where they meet; slopes in the legend. (c) Distance of each point from its line, µm: within ±3 µm, no curvature. (d) SHS lenslet plane, one raw frame (dark subtracted) with the four beam centroids (orange crosses): both pairs 2.318 mm apart. Conclusion: the beam geometry is linear to 1-2 µm, and the two pairs separate at rates 0.9 % apart on the camera but equal on the SHS.](fig/mask5_scan.png)

| | pair T-B | pair L-R |
|---|---|---|
| camera: separation per mm of stage, a (± standard error, 11 positions) | 0.04684 ± 0.00005 | 0.04641 ± 0.00003 |
| camera: stage position where the pair meets (mm) | 6.18 ± 0.03 | 6.59 ± 0.02 |
| camera: residual about the line (µm RMS) | 1.42 | 0.82 |
| SHS: separation on the lenslets, 15:24 / 16:07 (mm) | 2.3176 / 2.3182 | 2.3175 / 2.3185 |
| ratio a / (s_SHS / 50 mm) | 1.0104 | 1.0011 |
| full-pupil F = 17.16 (SHS rim fit of 11 Nov) / ratio | **16.98** | **17.14** |

(Script `data/20261112/mask5/mask5_scan.py` → `mask5_scan.out`; the 17.16 is the SHS rim fit of 11 Nov,
`data/20261111/fnum/rim_cone.json`, own arithmetic for the last row.)

Reading:
- The two pairs meet 0.41 ± 0.04 mm apart along the beam: astigmatism between the two directions (own estimate about
  18 nm RMS at F/17, the size of the Z5/Z6 the SHS reads on this mirror state).
- The two camera slopes differ by 0.00043 ± 0.00006 (7 standard errors), the SHS separations by 0.01 %. A sensor tilt of
  about 8° about one axis, or an anamorphic output arm, would do it; not tested. Until then the two values are quoted
  as a range, 16.98-17.14, not averaged: if one axis is the right one the mean is biased.
- Not independent of earlier results: the camera slope is per mm of *reported* stage travel (scale not verified,
  A-39), which the cone scans also use; the full-pupil F uses the pupil radius of 11 Nov, measured with the old mask
  (the mask change may have moved the pupil); each SHS beam covers only about 5 × 3 lenslets (a centroid sampling bias
  of about 1 % is not tested).

![Figure 4.10.2. Microscope photo of the 5-hole mask (user, 12 Nov 2026) with the edge points used (green, grey level 30; points on the photo border left out), the fitted ellipses and their centres (orange crosses), and the two diagonals (white dashed). Scale 8.403 µm per pixel from the 2000 µm bar. The four corner holes form a rhombus: equal sides (10.83-10.90 mm) but diagonals of 15.07 and 15.67 mm (centres averaged over the edge levels 15-30 grey; script `data/20261112/mask5/mask5_centres.py`). Conclusion: on the SHS the two pairs are equal within 0.01 %, so the beam sees the rhombus as a square; an incidence on the DM of about 16° about the shorter diagonal would do it (own reading, to be confirmed).](fig/mask5_centres.png)

*Hole distances and focal length (provisional).* If the beam sees both diagonals as 15.07 mm (tilt about that
diagonal), the pupil magnification DM → SHS is 2.318 / 15.068 = 0.1538 and the focal length referred to the DM is
15.068 mm / a = 321.7 mm (pair T-B) and 324.7 mm (pair L-R) (own arithmetic). Open: the DM incidence angle and tilt axis,
and whether the mask was drawn stretched (asked to the user).

*Next.* Rotate the GC1350 by 90° and repeat the scan: the 0.9 % follows either the camera or the beam. Measure the full
pupil on the SHS again after the mask change. (12 Nov evening: the 5-hole mask was removed, the previous mask put back and the field lens mounted;
the rotated scan needs the 5-hole mask back.)

### 4.11 Field lens in: first F-number reading, HeNe (17-18 Nov)

*18 Nov 2026 (log 20261118 §1-§11). New section.*

**In short: the beam with the field lens is clean, but today's laser data do not give a reliable F-number. The
best present number is F ≈ 18.0 from the wavefront-sensor pupil, against 17.71 in OpticStudio: not decided.**

What changed on the bench (user, 12-18 Nov): field lens mounted, previous DM mask back, assembly raised for the new
focal distance; SHS and GC swapped (the SHS now takes the beam directly after the focus, the GC in reflection on
pellicle 2); source HeNe 632.8 nm, re-coupled into the fibre; on 18 Nov the DM was moved sideways to centre the hole
shadow in the pupil and the sphere re-tilted to put the crosshair back on the hole.

**Step 1: the beam is clean.** The output camera was moved through focus from 0 to 50 mm (51 positions). The beam has a
single focus at 12.0 mm, with the same width along x and y on both sides: no astigmatism, no line foci (Figure 4.11.1).

![Figure 4.11.1. GC1350 beam through focus, 18 Nov 2026 18:08, HeNe, field lens in, DM on the SHS flat of 18 Nov. Top: frames at stage 6-22 mm (dark subtracted, 0.5 x 0.5 mm, each normalised to its own peak); rings come from the coherent laser. Bottom: beam radius (second moment) along the camera x (red) and y (blue) against stage position: one focus at 12.0 mm, x and y equal.](fig/focus_montage_fl_hene_18nov.png)

**Step 2: the edge fit does not work with this laser beam.** The reference method of this report (Fresnel fit of the
beam edge, 3.4) assumes a smooth edge. With the HeNe the edge carries rings and the pupil is strongly non-uniform
(edge/centre 0.48 against ~0.7 with the lamp). The fit misses the profiles, its F drifts from 18.0 to 20.9 along the
scan, and the ratio R_g / R50 drifts from 1.12 to 1.01 when it should stay constant (Figure 4.11.2). The result of that
fit (18.91 ± 0.13, 23-50 mm) is not used. The simpler 50 % edge line gives 18.31-18.80 depending on the range; with the
lamp on 11 Nov this line read 5 % slower than the true F.

![Figure 4.11.2. Fresnel fit of the beam edge on the far side of focus (23-50 mm), 18 Nov 2026, HeNe, field lens in. Top: measured radial profiles at 25, 37 and 49 mm (grey dots) and the fit (orange): the rings are not reproduced. Bottom left: fit residuals up to 20 µm (lamp, 11 Nov: 2 µm). Bottom centre: F-number fitted in a sliding 10 mm window, 18.0-20.9, not constant. Bottom right: R_g / R50, drifting from 1.12 to 1.01 instead of constant. The fit is not valid here.](fig/fresnel_fit_fl_hene_18nov.png)

**Step 3: the SHS pupil.** The wavefront sensor sees the pupil sharply (Figure 4.11.3). Its 50 % edge diameter,
37.21 lenslets in the morning and 37.02 after the DM move, gives F/17.91 and F/18.01 on the SHS scale
(F = 50 mm / (D x 0.075 mm), ±1 %; own reading). This assumes the 50 mm SHS collimator; the 0.2-0.6 % agreement
between SHS and cone scan (C-65) was measured before the SHS / GC swap and is not yet re-checked.

![Figure 4.11.3. SHS irradiance, 18 Nov 2026 16:13, HeNe, field lens in, after the re-alignment. Red lines = crosshair shadow, orange x = hole shadow centre, white circle = pupil centre (50 % edge). The hole and the crosshair are within ~1 % of the pupil diameter of the pupil centre.](fig/shs_pupil_fl_hene_18nov.png)

**All the numbers on one plot** (Figure 4.11.4): the SHS values sit 1-2 % above the model 17.71; the cone-scan edge
values are higher and method-dependent; all are well above the 17.0-17.1 measured without the field lens.

![Figure 4.11.4. Output F-number with the field lens, 18 Nov 2026, HeNe: blue = SHS pupil 50 % edge before and after the DM move (±1 % SHS scale); orange = 50 % edge line of the cone scan on two ranges; grey x = Fresnel fit, not valid; green line = OpticStudio 17.71 (field lens, 632.8 nm); grey band = measured without the field lens, 11 Nov (17.0-17.1).](fig/fnum_fl_summary_18nov.png)

**Limits and next step.** One day, one source; the SHS scale is not re-checked after the swap. The deciding measurement
is the defocus rate (4.9: a known DM defocus moves the focus by an amount set by F only, no beam edge involved), with
the HeNe; the SHS and the GC need different filter-wheel positions, so the script must switch the wheel between the
readings. Claim C-71.

### 4.12 Field lens in: F-number from the defocus rate, HeNe (25 Nov)

*25 Nov 2026 (log 20261125 §3). New section.*

**In short: with the field lens the output beam is F/18.06 ± 0.03 (statistical), with a systematic uncertainty of about
± 0.2 (± 1 %, mostly the wavefront-sensor gain). That is 2.0 % slower than OpticStudio (17.71), but the model value is
only 1.6 uncertainties away, so it is not excluded. Without the field lens the same method gave 17.0 ± 0.1 (4.9).**

**Method.** The method of 4.9, which does not need any definition of the beam edge (and so is not disturbed by the
rings of the HeNe beam, 4.11). The deformable mirror adds known steps of defocus (16 steps, -200 to +200 nm of
mirror surface, three returns to zero to see drifts). For each step:
1. the wavefront sensor (SHS) measures the curvature c of the wavefront: a paraboloid W = c r² fitted on the lenslet
   grid, c in nm per lenslet² (r in lenslets of 75 µm);
2. the output camera (GC1350), moved along the beam in 17 steps of 0.15 mm, finds the position x of best focus: the
   vertex of one parabola through the squared beam radius (second moment) against stage position;
3. the SHS reads c again, so that a drift of the mirror during the scan is seen.

A focus shift dx in a beam of F-number F is equivalent to a curvature dc = dx / (8 F² R²), with R the radius of the
pupil on the SHS in lenslets. So F = sqrt(|dx/dc| / (8 R²)). Neither the camera pixel nor the SHS collimator focal
length enters; the stage scale, the SHS wavefront gain (the lenslet focal length used by SHSWorks) and R do.
R = 18.632 lenslets was fitted the same day on raw SHS frames (rim fit of 4.8.4; the 50 % edge radius is 0.5 %
smaller). With the HeNe laser the SHS reads at filter-wheel position 1 and the camera near focus needs position 6:
the script switches the wheel between the two readings. Plan written before the run:
`reports/plans/20261125_p2_defocus_fieldlens.md`.

**Run 1 and run 2.** In run 1 the camera scan started 20 s after each mirror command. The SHS curvature still moved
between the reading before and after the scan (0.13 nm/lenslet² on average): using the "before" or the "after" reading
changes F by ± 1.5 %. Run 2 waited 120 s: the creep halved, the scatter of the points fell from 52 to 30 µm, and the
slight curvature of the line seen in run 1 disappeared (it was the mirror creep, not optics). The two runs agree
(18.105 ± 0.054 and 18.056 ± 0.030).

![Figure 4.12.1. Left: GC1350 stage position of best focus against the SHS defocus curvature c, 25 Nov 2026, field lens in, HeNe (new tube), DM on the Fizeau flat plus defocus steps; orange = run 1 (20 s settling after each command), blue = run 2 (120 s); lines = straight-line fits. Right: output F-number with the field lens: green = OpticStudio 17.71 (632.8 nm); grey = SHS pupil 50 % edge on 18 Nov before and after the DM move (± 1 % SHS scale); orange and blue = defocus rate, runs 1 and 2 (statistical errors), blue band = ± 0.7 % (largest single systematic item of run 2); black = defocus rate without field lens, 11 Nov (17.0 ± 0.1), for scale.](fig/fnum_fl_result_25nov.png)

| estimate (25 Nov) | run 1 (20 s) | run 2 (120 s) |
|---|---|---|
| **primary: radius focus, c at the time of focus** | 18.105 ± 0.054 | **18.056 ± 0.030** |
| sharpness focus (cross-check) | 18.159 ± 0.048 | 18.141 ± 0.028 |
| c read before / after the scan only | 18.385 / 17.835 | 18.187 / 17.936 |
| residual scatter of the 16 foci | 52 µm | 30 µm |

**Uncertainty (listed, not added).** In run 2, choosing the curvature reading before or after the scan moves F by
± 0.7 %. The mirror creep follows the sign of the command, so the true value is probably nearer the "after" reading,
which makes F slightly lower. Other terms: focus estimator +0.5 % (sharpness), R definition +0.5 % (50 % edge
radius), stage scale -0.15 to -0.4 % (C-66), and the SHS wavefront gain ± 1 % in F (± 2 % in c, not calibrated; the
largest term). The pupil on the SHS is slightly elliptical (axis ratio 1.02), so F along the two axes is about 17.9
and 18.2. *Correction (26 Nov 2026, log 20261126 §2): these two numbers are not per-axis F-numbers; in the
model the defocus rate taken per pupil axis differs from the per-axis cone by ± 1.8 % (4.13), so only the mean is
meaningful.* The SHS-scale value of the same day from the rim fit (F = 50 mm / (2 R × 0.075 mm)) is 17.89, 0.9 % lower,
inside its ± 1 % collimator scale.

**Compared with the model.** 18.06 is 2.0 % above the OpticStudio 17.71. With ± 0.2 combined uncertainty this is
1.6 uncertainties: by the 2-uncertainty rule of the plan, the model value is **not excluded**. A ratio that cancels
the SHS gain and the stage scale (same SHS, stage, method and rim fit): with / without field lens = 18.056 / 17.029 =
1.060 ± 0.010, against 17.71 / 16.89 = 1.049 in the model: 1.1 % apart, 1.2 uncertainties, also not decisive (own
arithmetic, log 20261125 §3.5 and review note there). Without the field lens the bench was 0.6-1 % slower than the
model; with it, about 2 %.

**Limits.** One day, one source (HeNe with a new tube; its flux fluctuated by about ± 10 % frame to frame, 40 % of the
SHS frames were above the brightness gate during the morning routine and the exposure was lowered for this run). The
SHS gain is not calibrated, and the stage scale could not be checked (the laser interferometer signal was too weak,
3 % contrast, log 20261125 §4). The GC1350 is removed from the bench on 26 Nov. Claim C-73.

### 4.13 Expected value with the field lens: OpticStudio cross-check (26 Nov)

*26 Nov 2026 (log 20261126 §2). New section; own computation in OpticStudio 26.1.4, reviewed by an independent
reviewer subagent.*

**In short: the optical model with the field lens gives F/17.71 at 632.8 nm by three independent methods, and the
method used on the bench in 4.12 recovers it when it is simulated inside the model. With the field lens as built
the model gives F/17.66. The model fixes the beam size with the fibre cone, the bench with the DM mask; through the
ratio with / without the lens (1.046, independent of the beam size) and the value measured without the lens (17.0,
same mask, untouched since 11 Nov: user), the bench is expected at 17.78 ± 0.10. The measured 18.06 is 1.6 % slower,
1.2-1.4 uncertainties: consistent; the uncalibrated SHS gain is what would decide.**

**Method (step by step).** Models: the field-lens design at 632.8 nm (`LAS_final_FL105_633nm_align`, lens 105 mm after
the fold mirror) and the same system without the lens (`LAS_final_noFL_633nm_align`); aperture = fibre cone (object
NA 0.07345), beam on the DM 19.7 x 20.6 mm (elliptical: the DM is tilted). In each model, after re-focusing:
1. the program's working F-number (WFNO);
2. the F-number from the angle between opposite extreme rays at the focus, in x and in y;
3. a simulation of the bench method: the DM is given a weak curvature (radius ±100 and ±200 m), the defocus a added to
   the wavefront is read at the old focus (edge minus centre), the focus is found again (shift dz), and
   F = sqrt(|dz / a| / 8) from a straight-line fit (geometry of a defocused cone: dz = 8 F² a).
Then the field lens is moved between 95 and 115 mm, and its as-built radii and thickness are put in.

| quantity, 632.8 nm | field lens in | field lens out | ratio |
|---|---|---|---|
| WFNO | 17.707 | 16.892 | 1.0483 |
| extreme-ray cone, x / y / mean | 17.80 / 17.62 / 17.71 | 16.98 / 16.81 / 16.89 | 1.0483 |
| simulated defocus rate (mean of the two axes) | 17.706 | 16.887 | 1.0485 |
| **lens as built** (R1 190.161, R2 196.843, thickness 15.17 mm; design 190 / 196.86 / 15) | **17.663** | - | **1.0456** |

The lens position changes F by 0.0005 per mm (95-115 mm); the index of the glass melt (n_d 0.00033 below the
catalogue, emulated by a 10 nm longer wavelength) by less than 0.0001. The lens is the supplier's part
12-26-03-801-01 (Pecchioli Research, acceptance test TR_12-26-03-801-01_OC432.26, Schott N-BK7 melt certificate; documents given by the
user, 26 Nov).

![Figure 4.13.1. OpticStudio, 632.8 nm, 26 Nov 2026 (design field lens, fibre-cone aperture). (a) Simulated defocus-rate measurement: focus shift against the defocus added by a curved DM, field lens in (blue) and out (grey); the F-number from the slope equals the working F-number. (b) Working F-number against the field-lens distance after the fold mirror. (c) Output F-number with the field lens: model (green, design lens 17.71), the model ratio applied to the bench value without lens of 11 Nov (purple, design lens; 17.78 with the as-built lens), and the 25 Nov measurement with HeNe (blue).](fig/zemax_fn_check_26nov.png)

**Expected bench value.** 17.0 ± 0.1 (C-67, no lens, same mask) x 1.0456 = **17.78 ± 0.10**. Measured (4.12): 18.06 ±
0.03 (stat.) ± 0.2 (syst.): 1.6 % slower, about 1.2 uncertainties (stage scale and focus estimator are common to the
two bench values and partly cancel). The cleaner test is the bench ratio, 18.056 / 17.029 = 1.060 ± 0.010, against
1.046: 1.4 uncertainties. Not decisive either way.

**Limits.** The simulated defocus rate equals the cone F-number only for the mean of the two pupil axes: per axis it
gives 18.12 / 17.32 against the cones 17.80 / 17.62, because the x and y foci move by different amounts. So the
simulation shows that the geometry of the method is right, not that every bench step (Zernike fit, rim radius, SHS
gain) is validated. The no-lens value C-67 was measured with the lamp; the system without the lens is all mirrors,
so this does not matter.

### 4.14 Field lens in: defocus rate and cone scan with the SLS201 lamp (1 Dec)

*1 Dec 2026 (log 20261201 §2). Plan `reports/plans/20261201_fnumber_lamp_fieldlens.md`, written before the run.
Same bench as 4.12 (field lens in, DM mask untouched), lamp re-injected by the user in the morning.*

**In short: with the lamp the defocus rate gives F/17.99 ± 0.05, the same as the HeNe 18.06 within 0.4 %. The cone scan
with the Fresnel fit, which did not work with the HeNe (4.11), works with the lamp and gives F/17.69 and F/17.72 in two
scans: equal to OpticStudio (17.71) and inside the expected 17.78 ± 0.10. Without the field lens the two methods agreed
(17.0 and 16.99, 4.9); with the lens they differ by 1.6 %, about 1.3 combined systematic errors. Not decided.**

**Pupil on the SHS (lamp).** Rim fit R = 18.671 ± 0.016 lenslets (8 frames), SHS-scale F 17.85; 50 % edge diameter
37.06 lenslets, SHS-scale F 17.99; axis ratio 1.021, edge / centre 0.62 (HeNe 0.48).

![Figure 4.14.1. SHS pupil with the SLS201 lamp and the field lens, 1 Dec 2026: (a) irradiance smoothed over one lenslet with the 50 % edge; (b) radial profile of 8 frames. Smoother than with the HeNe (edge/centre 0.62 against 0.48).](fig/shs_pupil_fl_lamp_1dec.png)

**Defocus rate** (method 4.12, scripts unchanged except the source label; 16 DM states, 14:34-15:28). All plan checks
passed: slope error 0.51 % (≤ 0.9 %), all foci bracketed, the four zero-defocus foci within 2 single-focus errors.

| fit | F |
|---|---|
| primary (r2 focus, c interpolated to the focus time) | **17.992 ± 0.046** (residual 46 µm) |
| c = mean of before / after | 17.987 |
| sharpness focus | 17.958 |
| c before only / after only (DM creep bracket) | 18.076 / 17.893 |
| HeNe, 25 Nov (4.12) | 18.056 ± 0.030 |

Lamp / HeNe 0.9965 ± 0.0030: the source does not matter. With / without lens (17.029, 11 Nov): 1.057, model 1.046.

![Figure 4.14.2. Defocus rate with the lamp, 1 Dec 2026: best focus on the GC1350 against the SHS defocus curvature (16 states, line F = 17.99) and residuals labelled in order of acquisition, no trend.](fig/fnum_fl_lamp_defocus_1dec.png)

**Cone scan + Fresnel fit** (method 3.4, scripts unchanged; GC1350 22-50 mm behind focus, 29 of 39 images used:
no saturated pixel and diameter ≥ 0.5 mm; DM Fizeau flat held 15 min).

| scan | geometric F (Fresnel) | focus | R_g residual | edge F (50 % line) |
|---|---|---|---|---|
| rep1 15:44 | **17.694 ± 0.041** | 12.36 mm | 2.9 µm | 18.82 |
| rep2 15:54 | **17.717 ± 0.039** | 12.28 mm | 2.7 µm | 18.83 |

Mean 17.71, the two scans 0.13 % apart. A 10 mm sliding window gives 17.1 (near end) to 17.9; the far end 17.73. With /
without lens: 17.71 / 16.99 (11 Nov, Fizeau flat) = 1.042, model 1.046. Edge F / geometric F = 1.063 (11 Nov: 1.055).

![Figure 4.14.3. Fresnel fit of lamp cone scan rep1 with the field lens, 1 Dec 2026: edge profiles and model at 24, 36, 49 mm (top); R_g residuals (±4 µm except the two nearest images), F in a sliding 10 mm window, R_g over the 50 % radius (bottom). F = 17.69 ± 0.04.](fig/fresnel_fit_fl_lamp_1dec.png)

![Figure 4.14.4. Every output F-number with the field lens: defocus rate (lamp, blue; HeNe 25 Nov, red), lamp cone scans (orange), SHS-scale values (green); grey band = expected 17.78 ± 0.10; dashed / dotted = OpticStudio design / as built. Statistical bars only. The two defocus-rate values sit at 18.0, the two cone scans at 17.7.](fig/fnum_fl_methods_1dec.png)

**Reading.** Without the lens the methods agreed; with the lens the cone scan follows the model ratio (1.042 against
1.046) and the defocus rate does not (1.057), with both sources. Common to both defocus-rate runs and absent from the
cone scan: the SHS gain and the SHS rim R used as the pupil size. Hypotheses, none tested: (a) with the field lens the
pupil seen by the SHS (rim R) and the wavefront curvature c no longer refer to the same pupil; (b) the Fresnel fit is
biased low by the less uniform lens pupil (window spread 17.1-17.9); (c) SHS gain or stage scale, which however would
also have shown without the lens. **Best statement today: F with the field lens is between 17.7 and 18.0, the model
(17.71) at the lower end; the requirement F/17.7 is met if the cone scan is right, missed by 1.6 % if the defocus rate is.**
*(2 Dec: tested in 4.15; the hypotheses (a)-(c) are replaced by the reading given there.)*

### 4.15 Field lens in: why the defocus rate and the cone scan disagree (2 Dec)

*2 Dec 2026 (log 20261202 §1-2.5). Plan `reports/plans/20261202_fnumber_discrepancy.md`, written before the bench
tests, with the predictions of each test. Same bench as 4.14, SLS201 lamp, no hardware change.*

**In short: a third method that uses neither the stage nor a model of the beam edge, the tilt calibration, gives
F/17.79 ± 0.08; the cone scan of 1 Dec, corrected for the small bias of its edge fit, also gives 17.79. The defocus
rate stays 1.1-1.7 % higher (18.05-18.10 today), also when the wavefront sensor is read during the camera scan, so the
creep of the mirror is not the main cause. The extra 2-3.5 % in the defocus-rate constant appeared between 11 Nov and
25 Nov, when the field lens went in and the wavefront sensor and the output camera were swapped. Its cause is open.
Best value with the field lens: F/17.79, 0.5 % above OpticStudio (17.71, as built 17.66) and inside the expected
17.78 ± 0.10 (4.13).**

**Terms used here.** *c*: defocus curvature of the wavefront measured by the SHS, W = c r² with r in lenslets of 75 µm,
in nm per lenslet². *dx/dc*: shift of the best focus on the GC1350 stage per unit c, in mm per nm/lenslet²; the
defocus-rate F is sqrt(|dx/dc| / 8) / R, R the rim radius of the pupil on the SHS (18.670 lenslets, 1 Dec). Own
derivation (Newton's equation for the SHS collimator of focal length f_c, nominal 50 mm): **dx/dc = 2 (f_c / p)²,
p = 75 µm, i.e. 0.889 for the nominal collimator, a constant of the instrument that does not depend on the beam
F-number nor on the field lens**. *f_eff*: effective focal length of the SHS collimator seen by the GC1350, measured
below. *Fresnel-fit bias β*: the ratio between the F-number returned by the cone-scan fit on simulated scans of known F
and the true F.

**Step 1: stored data (no hardware).**
- *Definition of c.* On 11 Nov c was read during the GC scan, on 25 Nov and 1 Dec before and after it and
  interpolated to the time of focus. Re-analysing 11 Nov with the later definition changes its F by +0.1 to +0.4 %
  only (log 20261202 §1.1).
- *Stage axis.* The spot walks sideways by 15.7 µm per mm of stage on 1 Dec (axis 0.9° from the beam): a 0.01 % effect
  (log §1.3).
- *Fresnel-fit bias.* Synthetic cone scans of a beam of known F = 17.70, with the lamp pupil profile and the rim width
  measured on the SHS on 1 Dec, rendered on the GC1350 pixels at the 1 Dec stage positions and analysed with the bench
  programs, give 17.61: **β = 0.995**. The bench value 17.705 corrected is **17.79**. On 11 Nov the same bias was
  0.6-0.9 %, so this explains about 0.3 of the 1.6 percentage points (log §1.5).
- *The constant dx/dc changed.* 11 Nov: 0.882-0.891; 25 Nov to 2 Dec: 0.902-0.913 (Figure 4.15.3). Since it should not
  depend on the lens, the change points to the swap of the SHS and the GC1350 on 18 Nov (log §1.2).

**Step 2: tilt calibration (new method; log §2.2-2.3).** The deformable mirror tilts the beam (Noll 2 and Noll 3,
± 300 and ± 600 nm of mirror surface, 36 states in A/B/A order, 60 s settling). For each state: (1) the SHS raw frames
give the beam angle after the collimator as the mean displacement of 941 spots divided by the lenslet focal length
(1.7018 mm, manufacturer); (2) the GC1350, parked 3 mm past focus and not moved, gives the centroid of the spot
(dark subtracted, iterative window). The spot shift on the camera per unit angle is the effective collimator focal
length f_eff, fitted as a 2 × 2 matrix with offset and drift (f_eff = sqrt of its determinant, jackknife errors). Then
**F_tilt = f_eff / (2 R p)**. The scale comes from the camera pixel (4.65 µm) and the lenslet focal length; neither
the stage nor any model of the beam edge enters. Predictions written before the run: f_eff 49.58 mm if the cone scan
is right, 50.00 nominal, 50.39 if the defocus rate is right.

![Figure 4.15.1. Tilt calibration, 2 Dec 2026 10:49-11:46, field lens in, SLS201 lamp, DM on the Fizeau flat plus tilts, GC1350 fixed at 15.000 mm (3 mm past focus). (a) Beam angle after the SHS collimator from the raw SHS frames, every state: the arms are the two tilt directions, the cluster near the centre the zero states. (b) Spot shift on the GC1350 measured against the shift predicted from the SHS angle by the fitted matrix (offset and drift removed); black line = equality. (c) Residuals in order of acquisition, within ± 2.7 µm, no trend. What to see: one straight relation over ± 90 µm. Conclusion: f_eff = 49.82 ± 0.23 mm, F_tilt = 17.79 ± 0.08.](fig/tilt_cal_fl_lamp_2dec.png)

| fit | f_eff [mm] | F_tilt (R 18.670) |
|---|---|---|
| ± 300 nm only (18 states) | 50.39 ± 0.63 | 17.99 |
| ± 600 nm only (18 states) | 49.68 ± 0.26 | 17.74 |
| **all 36 states** | **49.82 ± 0.23** | **17.79 ± 0.08** |

f_eff is 1.0 standard error above the cone-scan prediction and 2.5 below the defocus-rate one. Limits: the two
amplitudes differ by 1.4 % and the two axes by 2 % (singular values 50.36 / 49.28 mm), against 0.5 % and 1 % wanted
in the plan; the lenslet focal length is a manufacturer value. *Side finding (C-75):* the absolute tilt reported by
SHSWorks changed by 1.45 times the angle from the raw spots and erratically from state to state, while on 11 Nov the
two agreed; it is not used for any F-number here.

**Step 3: the two SHS chains have the same scale (log §2.4).** The SHSWorks wavefront map (source of c) and the raw
spot displacements (source of the tilt angle) were compared on ± 200 nm of DM defocus, 36 grabs: slope
**0.9994 ± 0.0023**. The 2 % in dx/dc is therefore not a scale difference between the two SHS outputs.

**Step 4: defocus rate with c read during the scan (log §2.5).** The 1 Dec run repeated (16 states, 120 s settling) with
one SHS reading at every stage position, as on 11 Nov. The analysis of 4.14 is unchanged; c at the focus is taken in
three ways: interpolated between before and after (primary), mean of before and after, or from a straight line through
the readings during the scan (assumes c changes linearly during the scan).

| 2 Dec, defocus rate | \|dx/dc\| | F |
|---|---|---|
| primary (spot-size focus, c interpolated) | 0.9134 ± 0.0049 | **18.098 ± 0.049** |
| c read during the scan | 0.9090 ± 0.0029 | **18.054 ± 0.029** |
| sharpness focus, c interpolated | 0.9145 ± 0.0036 | 18.109 ± 0.035 |
| c before only / after only | 0.928 / 0.897 | 18.24 / 17.93 |

![Figure 4.15.2. Defocus rate with the SHS read during the scan, 2 Dec 2026 12:42-13:49, SLS201 lamp, field lens in, DM Fizeau flat plus Noll 4 steps of ± 100 / ± 200 nm. Left: best focus on the GC1350 stage against the SHS curvature c interpolated to the time of focus, line F = 18.10. Right: residuals labelled with the state number (order of acquisition), 49 µm RMS, no trend. What to see: the same straight line and scatter as on 1 Dec (4.14.2). Conclusion: a valid run, F = 18.10 ± 0.05.](fig/fnum_fl_lamp_defocus_t2_2dec.png)

Against the criteria written before the run: dx/dc within 0.7 % of 1 Dec (0.903): not met (+1.2 %, 1.6 standard
errors); "during" against "interpolated" within 0.4 % in dx/dc: formally not met (0.48 %, 0.8 standard errors, same
foci). **Changing the definition of c moves dx/dc by at most 0.5 %, against an excess of about 3 %: the creep of the
mirror and the time at which c is read are not the main cause.**

![Figure 4.15.3. (a) Focus shift per unit SHS curvature, |dx/dc|, of every defocus-rate run: 11 Nov 2026 (no field lens, SLS201 lamp, SHS in reflection, GC1350 direct), 25 Nov (field lens, HeNe, SHS direct, GC1350 in reflection), 1 Dec and 2 Dec (field lens, lamp, same layout as 25 Nov); green c read during the scan, blue mean of before / after, orange interpolated; dashed the nominal 2 (f_c / p)²; red band 2 (f_eff / p)² from the tilt calibration of 2 Dec. (b) F-number with the field lens by method, 1-2 Dec 2026, SLS201 lamp, statistical bars; green dashed OpticStudio 17.71, grey band the expected 17.78 ± 0.10. What to see: the 11 Nov runs sit on the tilt-calibration band whatever the definition of c; every run after 18 Nov sits 2-3.5 % above it; tilt calibration and corrected cone scan coincide at 17.79, the defocus rate is 1.1-1.7 % higher. Conclusion: the excess appeared between 11 and 25 Nov and does not depend on how c is timed.](fig/fnum_fl_methods_2dec.png)

**Reading (own algebra of the plan, §3).** Write σ for the stage scale, g for the SHS wavefront gain, m for the lateral
magnification between the focus seen by the GC1350 and by the SHS, ρ for measured / true rim radius, β for the
Fresnel-fit bias. Then F_DR = F m sqrt(σ / g) / ρ, F_tilt = F m / (g ρ), F_cone = F m σ β, and dx/dc divided by
2 (f_eff / p)² equals σ g.
- σ g = **1.023-1.035** after the swap, 0.99-1.00 on 11 Nov (the latter assumes f_eff unchanged by the swap).
- A stage error alone is disfavoured: F_tilt does not use the stage (the camera is only parked), F_cone is proportional
  to σ, and the two agree within 0.5 %; the stage check of C-66 gives σ = 0.996-0.9985.
- An SHS gain error alone does not fit either: together with the agreement of cone and tilt it would require the rim
  radius to be 3 % too small, which the rim fit does not suggest.
- Settling alone is disfavoured: 25 Nov run 1 (20 s, as on 11 Nov) gives the same dx/dc as the 120 s runs.
- So no single factor of the algebra explains all three methods. Either two factors changed together in the swap of
  18 Nov, or the algebra misses a term of the defocus-rate chain: the best-focus estimator on a beam seen in reflection
  on pellicle 2, the longitudinal coupling between the GC1350 and SHS foci, or an SHS defocus gain different from its
  tilt gain. **Open.** A deciding test needs a hardware change (GC1350 back in the direct beam, or pellicle 2 out of the
  GC arm; register A-49): proposed, not done, the user wants no hardware change now.

| method, field lens in, lamp | F | depends on |
|---|---|---|
| tilt calibration (2 Dec) | **17.79 ± 0.08** | camera pixel, lenslet focal length, R |
| cone scan + Fresnel fit (1 Dec), corrected for β = 0.995 | **17.79** (17.69 / 17.72 uncorrected) | camera pixel, stage, edge model |
| defocus rate (1 Dec / 2 Dec) | 17.99 / 18.05-18.10 | stage, SHS gain, R |
| SHS pupil, nominal collimator (1 Dec) | 17.85 | f_c, R |
| OpticStudio design / as built | 17.71 / 17.66 | model |

**Best value with the field lens (2 Dec): F/17.79**, from two methods with different scales that agree; the defocus
rate is not used until its excess is understood. Limits: one day, one source for the tilt calibration; scales of the
camera pixel and the lenslet focal length are manufacturer values. A campaign that repeats every method on this layout
with both sources and keeps all raw data is planned (`reports/plans/20261202_fnumber_campaign_final_layout.md`,
register A-48). Claims C-73 (history 2 Dec), C-74, C-75.

## 5. Bench vs model

*10 Nov 2026: the SHS row (19.3 mm) is corrected for the lenslet size in pixels (3.1), +7.4 % -> +6.3 %; the last
bullet ("the SHS measures an even slower beam") is superseded: with the corrected pitch the SHS agrees with the cone
scan within 0.6 %. The 5-7 % range of the gap is unchanged.*

For the same stop the bench is consistently slower than OpticStudio:

| stop | bench (best) | model | gap | source |
|---|---:|---:|---:|---|
| 19.3 mm, sphere 660 mm | ~~14.42~~ 14.27 (SHS; 10 Nov, pitch corrected) | 13.43 | ~~+7.4 %~~ +6.3 % | log 20261024 §1; 3.1 |
| 23 mm ring | 15.82 (Fresnel) | 14.78 | **+7.0 %** | log 20261027 §11.3 |
| 22.5 mm membrane | 15.86 (Fresnel) | 15.11 | **+5.0 %** | log 20261028 §11.3 |

Earlier figures of 8-11 % (21 Oct) and ~9 % (26-27 Oct) came from biased estimators or from the SHS at a poor
conjugation and are **superseded**.

What was checked:
- **Sphere radius and position.** With the re-measured distances (22 Oct) the radius that fits is 865.1 mm, inside the
  test report (862 ± 4 mm) (log 20261022 §5f). After the move, holed mirror -> output focus is **905 mm** by tape vs
  **904.3 mm** in the model (log 20261027 §10; an earlier 913 mm is superseded). The relay after the intermediate focus
  matches the model.
- **OAP focal length.** Model: parent R = 250 mm, off-axis 66.99 mm, reflected focal length ~134.2 mm; user: OAP surface
  to focus 135-136 mm, i.e. ~+1 % (log 20261027 §13).
- **Beam size before OAP2.** Photo 1.2-2.2 % smaller than the model beam (4.3, log 20261027 §12-13).
- **Relay magnification** F_out / F_int = 2.491 in the model; the bench geometry after the intermediate focus agrees
  with the model, but F_int was not measured on the bench.
- Combining the differences found (own estimate, not a model run): ~2.7 % slower, F ~15.2 with the ring; measured
  15.82 -> **~4 % unexplained** (log 20261027 §13). The least certain inputs are the OAP reference point and the photo scale.
- The OTF envelope with the membrane (15.3-16.0) lies between the model (15.11) and the cone value (15.86): it neither
  confirms nor excludes the gap (log 20261028 §8).
- The gap is 7.0 % with the ring on the flat and 5.0 % with the DM membrane. A likely explanation (review, own
  check): the beam just before OAP2 was 1.2-2.2 % smaller than the model, compatible with an **effective ring diameter
  ~22.7 mm** instead of 23.0. Rescaling the model, 14.78 x 1.017 ≈ 15.03, the ring gap becomes **+5.2 %**, the same as
  with the membrane. If so, ~4 % is unexplained in both configurations, and the "beam size" term already counted in the
  2.7 % above must not be counted twice. To be closed by measuring the ring with the caliper.
- The SHS is independent of the camera scale and of the stage (collimator focal length and lenslet pitch), and it
  ~~measures an even slower beam~~: the gap is unlikely to come from the cone-scan method alone. ~~The AC254-050-B focal
  length tolerance (~±1 %, and the -B coating is optimised for the NIR, not 633 nm) covers most of the 1.5 % between
  the sharpest SHS value and the cone.~~ *(Superseded 10 Nov 2026.)* **10 Nov:** with the corrected lenslet pitch
  (3.1) the SHS **agrees with the cone scan**: 15.89 against 15.82 with the 23 mm ring (+0.5 %), 17.27 (50 % edge) and
  17.13 (rim fit) against 17.17 with the current mask and the lamp (+0.6 % / −0.2 %). Two instruments that share no
  scale give the same F/# within the ±1 % tolerance of the collimator focal length; so the 5-7 % gap to OpticStudio is
  not an artefact of the cone-scan scale.

For the DM mask the gap does not matter: the mask is sized from the bench measurement, not from the model (section 6).

## 6. DM mask: standoff geometry and sizing

### 6.1 Geometry (own geometric computation)

The mask sits at a standoff t in front of the membrane on a plate of thickness d; the DM is at 15° incidence
(log 20261028 §11.1):

1. **Foreshortening.** A width H along the plane of incidence on the DM gives a beam H cos 15°. The design 19.7 x 20.6 mm (V x H)
   on the membrane gives a 19.90 x 19.70 mm beam (ratio 1.01). Orientation as designed and as mounted.
2. **Double pass with standoff.** The beam crosses the mask twice; in the plane of incidence the return footprint is
   shifted by 2 t tan 15° = 0.536 t, and only the overlap passes. Perpendicular to it there is no shift.
3. **Plate thickness.** Straight walls add to the standoff: transmitted width **H - L, with L = 2 (t + d) tan 15°**.
4. Second-order (non-elliptical overlap, ≤ 2° clocking): < 0.3 % and ~0.001 mm. A tilt of the mask relative to the
   membrane is not known.
5. The footprint on the membrane, (H - L) x V, must stay inside the 22.5 mm circle with margin for centring.

### 6.2 Calibration on the design-mask scan

The bench scale K = F x (beam size) is taken on the vertical axis, which the standoff does not affect (log 20261028 §11.2,
50 % edge):
- mask: 18.21 x 19.7 = 358.7 mm; membrane: 16.15 x 22.5 = 363.3 mm; agreement 1.3 %.
- Horizontal beam with the mask: 358.7 / 19.89 = 18.04 mm, i.e. 18.67 mm on the mask plane: **L = 1.93 mm, t + d = 3.6 mm**,
  0.2 mm **above** the user's 2.3-3.4 mm (within the 1-2 % per-axis uncertainty).
- With t + d = 3.4 mm: L = 1.82 mm, horizontal beam (20.6 - 1.82) cos 15° = 18.14 mm, predicted mask/membrane ratio
  **1.170** and axis ratio **1.086**; measured 1.175 (50 % edge) and 1.061-1.073. *(Corrected 30 Oct: the 28 Oct log gave
  1.163 / 1.076 from a horizontal beam of 18.3 mm, an arithmetic slip in an inline computation, not in `mask_size.py`;
  found by the review.)* The standoff explains both the extra stop-down and the ellipticity; the design dimensions are
  right for a mask on the membrane.
- Per-axis uncertainty 1-2 %: the membrane scan gives 22.09 mm for the horizontal axis against 21.73 mm expected, and an
  axis ratio of 1.006-1.024 against 1.035.

### 6.3 Two calibrations and the chosen size

Required round beam D = c K / F_t, with c the Fresnel / 50 % ratio; mask V = D, H = D / cos 15° + L, with L = 1.93 mm for
this standoff and plate (H changes by 0.536 mm per mm of standoff). Own computation, `data/20261028/mask/mask_size.py`
(log 20261028 §11.3):

| calibration of K | K [mm] | V [mm] | H [mm] | footprint on the membrane, margin per side |
|---|---:|---:|---:|---|
| **design-mask scan, c = 0.950 (vertical axis)** | 340.9 | **20.2** | **22.8** | 20.9 mm, 0.8 mm |
| membrane scan, Fresnel 15.86 x 22.11 mm mean beam | 350.7 | 20.8 | 23.4 | 21.5 mm, 0.5 mm |
| 50 % edge, c = 1 (first size given to the mechanic) | 358.7 | 21.2 | 23.9 | 22.0 mm, 0.25 mm |

- The statement of log 20261028 §10 that the 50 % estimator bias cancels in the mask/membrane ratio is **superseded**:
  c = 0.950 on the mask scan vs 0.979 on the membrane scan (§11.3).
- The two Fresnel calibrations differ by **2.8 %** (unresolved). With 21.2 x 23.9 mm the expected F/# would be 16.1-16.5:
  too fast.
- Chosen for the cut on 28 Oct: **20.2 x 22.8 mm (V x H)**, from the design-mask calibration, same standoff and plate
  (size as cut: 20-20.5 x 22-22.5 mm, user estimate of 29 Oct, to be confirmed by the mechanic, log 20261029 §15).
- **Revised 30 Oct (review):** that choice rests on the weakest Fresnel fit: c = 0.950 comes from the elliptical,
  lens-shaped design mask (4.0 µm RMS, 1.2 % spectrum spread), while round stops give c = 0.972-0.979. The new mask gives
  a round pupil, so the **membrane calibration (round stop, 1.6 µm RMS) is the more reliable a priori**. It predicts
  F ≈ 17.4 for 20.2 x 22.8 mm; the SHS converted at the sharpest conjugation also gives ~17.3. Two indicators out of
  three point to a mask **~3 % too small**.
- **Revised 30 Oct afternoon (depth of focus):** a fourth, independent indicator, the depth of focus measured with the
  current mask (4.6, method 3.8), gives 16.7-17.2 (~16.9 after the known-case bias) and the PSF scale 16.85, own
  analysis (log 20261030 §5). It **disagrees** with the membrane calibration (17.4) and agrees with the design-mask
  calibration and with the target. The "~3 % too small" of the morning is therefore not established; the indicators
  disagree by ~3 %, which is the size of the systematics of each (calibration 2.8 %, depth-of-focus apodisation 3-6 %,
  SHS scale ±2 %).

Expected F/# of the mask as cut (still useful to read the cone-scan result once the mask size is measured; the
membrane-calibration column is the one the depth of focus of 30 Oct disagrees with; own computation, L = 1.93 mm; F_V = K / V, F_H = K / ((H - L) cos 15°), mean = K /
sqrt(V (H - L) cos 15°)):

| mask V x H [mm] | design-mask calibration (K 340.9): F_V / F_H / mean | membrane calibration (K 350.7): F_V / F_H / mean |
|---|---|---|
| 20.2 x 22.8 (as specified) | 16.88 / 16.91 / **16.89** | 17.36 / 17.40 / **17.38** |
| 20.0 x 22.0 | 17.04 / 17.58 / 17.31 | 17.54 / 18.09 / 17.81 |
| 20.25 x 22.25 | 16.83 / 17.37 / 17.10 | 17.32 / 17.87 / 17.59 |
| 20.5 x 22.5 | 16.63 / 17.16 / 16.89 | 17.11 / 17.65 / 17.38 |

- With H = 22-22.5 the pupil would be ~3 % elliptical (F_H > F_V); the SHS sees it round (axis ratio 1.006 at 15:30 on
  29 Oct, log 20261029 §4). This suggests that the cut keeps close to the specified proportions; the mechanic's
  measurement decides.
- **Recommendation (revised 30 Oct afternoon):** **do not cut the 20.8 x 23.4 mm (V x H) mask yet.** The broadband cone
  scan + Fresnel fit with the current mask decides (it needs the ODs removed and the cameras refocused; A-19 in the
  register). If it gives F ≈ 17.4, the 20.8 x 23.4 mm size (membrane calibration: V = 350.7 / 16.89 = 20.76, H = 21.50 +
  1.93 = 23.43; footprint on the membrane 21.5 mm, margin 0.5 mm per side) is the one to cut; if it gives ~16.9, the
  current mask stays. *(The morning version said "prepare 20.8 x 23.4 mm"; withdrawn after the depth-of-focus result.)*
- **Update 6 Nov (4.7):** the cone scan gave F/17.16-17.17 with two sources, between the two cases above, and with a
  window systematic of ±3-5 % that does not allow to tell 16.9 from 17.4. **The recommendation stands: no new cut
  now.** The next decision point is the field-lens configuration (requirement F/17.7) with a Fresnel fit that uses
  the measured pupil profile of the source (7).
- **Update 8 Nov (4.8):** all estimators of the two scans, corrected to the marginal-ray F/# by simulation, give
  **F/17.2 ± 0.35 (±2 %)**; both cases above (16.89 and 17.38) lie inside this band. **The recommendation stands: no new
  cut** before the offline forward-model fit (A-35) and repeated scans after cleaning (A-37). *(10 Nov: the F/17.2 ±
  0.35 is withdrawn, 4.8.5.)*
- **Update 10 Nov (4.8.5, review of 9 Nov):** the lamp estimates that locate the rim directly give F/17.04-17.17
  (cone scan and SHS rim fit, which share no scale); 16.89 lies 0.9-1.7 % below, 17.38 (membrane calibration)
  1.3-2.1 % above, with the stage and collimator scales not yet verified to 1 %. The data lean towards the design-mask
  calibration but do not exclude the membrane one. **The recommendation stands: no new cut**; the model-free defocus-rate
  measurement (attempted 10 Nov, not measured because the DM did not act, log 20261110 §3) and a two-hole mask come first.

### 6.4 Mounting and SHS check

The new mask was mounted on 28 Oct (16:30) at the same standoff (log 20261028 §12-14):
- SHS pupil round (1.007), SHS F/~~17.58~~ 17.40 (4.6; 10 Nov, lenslet pitch corrected).
- Centring with the shadow of the hole of the 45° holed mirror (assumed to mark the beam axis; not verified): after a
  DM move by the user, hole - pupil = +3.1 % / -0.7 % of the pupil (SHS x / y), ~0.63 / -0.14 mm in the beam (own
  scaling). The plane-of-reflection axis is within the 1 % tolerance; the vertical axis is ~0.6 mm off.
- 29 Oct: the DM went on a new mount, 0.63 mm lower; after two horizontal moves of DM + mask the hole - pupil offset
  was **+0.6 % / +0.3 %** (15:30), within the 1 % tolerance, and +1.1 % / +0.5 % at 18:44 after the mount-stress tests
  and re-pointing (log 20261029 §4, §14; details in report `bench_alignment`). The 28 Oct values above are superseded.
- Hole shadow 2.4x larger than on 26 Oct (3.45 vs 1.46 lenslets), probably the different source: not investigated.

## 7. Open points

- *2 Dec (4.15):* **why the defocus-rate constant dx/dc is 2-3.5 % above the tilt calibration since the 18 Nov swap**
  (no single scale explains it; candidates: focus estimator on the reflected beam, GC ↔ SHS focus coupling through
  pellicle 2, SHS defocus gain against tilt gain); deciding test needs hardware (A-49, not agreed). **Why SHSWorks'
  absolute tilt reads 1.45 × the raw spot displacement** (C-75; maybe the 26 Nov software mask, Q-004). The
  final-layout campaign with every method and both sources (A-48, plan written).
- *12 Nov (4.10):* **why the two axes of the 5-hole mask differ by 0.9 % on the GC1350 and not on the SHS** (rotate the camera by 90° and repeat); the DM incidence angle and the mask drawing (user); the full pupil on the SHS after the mask change.
- *11 Nov (4.9):* **why the cone-scan F/# differs by 0.6 % between the two DM flats** while the SHS reads the same defocus and pupil radius; **stage scale** (A-39: the interferometer needs realignment by hand); **absolute pupil scale** with a mask of five calibrated pins on the DM (A-40); rule: no cone scan earlier than 15 min after a DM command.
- **Cone scan + Fresnel fit with the new mask in the final configuration** (new DM mount done; after the holed flat is
  re-mounted stress-free and the DM flat is final): is it F/16.89? SHS says 16.6-17.3 (cone scale, own scaling), the
  depth of focus 16.7-17.2 (30 Oct). This decides whether the mask needs another cut. *(6 Nov: done without the field
  lens with the lamp and the laser diode, F/17.16-17.17 with a ±3-5 % window systematic, 4.7; not decisive.)*
- **Window systematic of the Fresnel fit** (new, 6 Nov, 4.7; C-56): fit the two scans of 6 Nov with the measured SHS
  pupil profile of each source instead of the smooth quadratic, and repeat the window test; the deciding test of the
  hypothesis "the profile changes shape along the cone" (register A-6, A-18). *8 Nov: exposure, darks, flux drift,
  saturation and smear ruled out; most likely the fit trading blur against radius on images with rings (4.8.3). Next:
  the forward-model fit of the whole stack offline (A-35), its test at two true F/# (A-36), dust cleaning and repeated
  scans (A-37).*
- **Best value of the current mask** (new, 8 Nov, 4.8.5): ~~F/17.2 ± 0.35 (±2 %, a systematic band)~~ *(withdrawn
  10 Nov: not an independent combination; replaced by the lamp table of 4.8.5, direct methods 17.04-17.17)*; the MORFEO
  tolerance is reported as ±1 % (secondary source). Open: scan-to-scan repeatability, the window instability, the
  dependence of the simulated biases on the true F/#, the rim on the GC1350 assumed equal to the SHS one. *10 Nov: also
  open: the stage scale (catalogue 0.6 %, first check 0.3-0.8 % short, 3.4), the SHS collimator focal length (±1 %),
  a measurement on a beam of known F/# (A-7); the defocus-rate measurement (attempted 10 Nov, DM not acting, log 20261110 §3; still to do).*
- **Field lens** (105 mm after the holed fold; register A-13): output focus ~66 mm farther (904.3 -> 970.0 mm at
  632.8 nm, beyond the 50 mm stage travel, the SHS / GC mount moves); model F/17.71, ~F/18.0 if the bench stays 1.7 %
  slow (own scaling). Plan of what to re-measure: log 20261106 §17 (SHS state, DM -> SHS rotation, pupil quality, SHS
  reference and flat, GC focus and Strehl, cone scan with the window test, exit pupil).
- **Mask dimensions**: 20-20.5 x 22-22.5 mm (user estimate, 29 Oct evening; to be confirmed by the mechanic); earlier values 20.2 x 22.8 mm (log 20261028 §11.3, size given for the cut) and
  20.4 x 23.1 mm (recalled on 29 Oct); the mechanic gives the exact size on 30 Oct (log 20261029 §15). Needed before the
  sizing (6.3) and the cone-scan result can be compared.
- SHS pupil size changing between grabs on 29 Oct (37.99-38.44 lenslets, 1.2 %): cause not identified.
- **2.8 % between the two mask calibrations** (6.3); the membrane calibration was preferred in the morning of 30 Oct
  (review), but the depth of focus of the afternoon disagrees with it (4.6); the cone scan above decides whether to
  enlarge to ~20.8 x 23.4 mm (V x H). Do not cut before it.
- **Depth of focus (proposed by the review; done 30 Oct, 3.8, 4.6):** method built and tested, stack taken with the
  current mask. Open: the pupil apodisation (~3-6 % on F): measure the pupil intensity profile properly and redo the
  28 Oct known case with the measured apodisation of the 26-27 Oct ring configuration; a test on a lens with a
  calibrated iris. As the review noted, F_def does not depend on the camera pixel, so once the apodisation is settled it
  is an independent check of the unexplained ~4 % (on the known case it agrees with the cone within ~1 % with free
  apodisation).
- **Exit pupil** (requirement -14 m with the field lens) not verified on the bench.
- The target 16.89 assumes that the model ratio FL-in / FL-out (17.70 / 16.89 = 1.048) holds on the bench; with ~4 %
  bench/model gap unexplained this is not guaranteed: verify with the field lens in.
- **Unexplained 5-7 % bench vs model** (~4 % after the known differences): OAP focal length with a defined
  reference point, F/# at the intermediate focus on camera 1, scale of the beam photo; why the gap is 5.0 % with
  the membrane and 7.0 % with the ring.
- Fresnel fit: dependence on the fit window and on the pupil-shape model; elliptical pupils (design mask: 1.2 %
  spread between spectra); LED and halogen spectra not measured. *(8 Nov: window and rim dependence tested on the
  current mask, 4.8.3-4.8.4.)*
- SHS collimator (AC254-050-B) focal length and conjugation: the SHS scale (±2 %) and its calibration against the
  cone scan for the new mask. *(10 Nov: after the lenslet-pitch correction the SHS and the cone scan agree within
  0.6 %, 3.1, 4.7; the focal length itself is still nominal. One shared function for the lenslet pitch in the SHS pupil
  scripts, with a test, is needed.)*
- Ring diameter and mask standoff/plate measured with the caliper (the per-axis calibration depends on t + d).
- Apodization of the pupil (edge at 45-55 % of the centre with the HeNe fiber) vs the uniform ELT pupil. *(6 Nov:
  measured per source on the SHS: 0.59 lamp, 0.37 laser diode, 0.30 HeNe, 4.7; it depends on the source and fibre.)*
- Field lens: the final requirement (F/17.7 at 1.5 µm) has to be verified with the field lens in (HeNe: 37.7 lenslets).
  *(1 Dec: with the lens, the defocus rate gives 17.99-18.06 and the lamp cone scan 17.71; the 1.6 % between the
  two methods is open, 4.14.)*

## 8. Sources
- `logs/20261201_session.md` §1 (morning routine), §2 (field lens, lamp: rim, defocus rate, cone scans, comparison); plan `reports/plans/20261201_fnumber_lamp_fieldlens.md`; data and scripts in `data/20261201/fnum/` (`run_143417/p2_analysis_v4.*`, `fresnel_fit_fn_scan_fl_lamp_rep{1,2}_*`, `edgefit_*.out`, `fnum_summary_1dec.py`)

- `logs/20261021_session.md` §2 (F/# history, OpticStudio set-up, final design §2.8-2.9)
- `logs/20261022_session.md` §5 (SHS F/#, raw frame, sphere RoC fits, beam photos)
- `logs/20261023_session.md` §14 (SHS threshold bias, 50 % edge)
- `logs/20261024_session.md` §1 (SHS 50 % edge vs model)
- `logs/20261026_session.md` §1-15 (new focus, 19.3 mm mask, 23 mm ring, SHS conjugation, manual camera steps, stage)
- `logs/20261027_session.md` §1-15 (cone scans, estimators, Fresnel fit, focus distance, beam photo, model breakdown)
- `logs/20261028_session.md` §1-14 (OTF, DM installed, PSF fit, halogen cone scans, standoff analysis, new mask, SHS check)
- `logs/20261112_session.md` §2-2.2 (5-hole mask: `data/20261112/mask5/mask5_scan.py` -> `mask5_scan.out/.json/.png`, `mask5_centres.py` -> `mask5_centres.out/.json/.png`, GC run `fn_scan_scan2_155126/`, SHS runs `data/20261112/20261112_152419_shs_mask5_pre/`, `20261112_160734_shs_mask5_post/`)
- `logs/20261029_session.md` §4-6, §14 (SHS F/# after the new DM mount, mask size to confirm, OpticStudio WFNO of the
  current bench); `data/20261029/zemax/README_sens.md`
- `logs/20261030_session.md` §1 (review answers), §2 (depth-of-focus method, synthetic test, 28 Oct known case), §5
  (through-focus stack with the current mask and its fit)
- `logs/20261106_session.md` §7 (GC focus), §8 (SHS pupil quality, lamp), §10 (cone scan with the lamp), §14 (laser
  diode, SHS pupil with the diode), §17 (plan for the field lens), §18 (cone scan with the diode)
- 6 Nov scripts and outputs: `data/20261106/fnum/fn_scan.py` -> `fn_scan_mask_sls201_130202/`,
  `fn_scan_diode_shsflat_174921/` (light frames, `dark/`, `scan.jsonl`, `fit.json/.png`); `fn_scan_fit.py`;
  `fresnel_fit.py` -> `fresnel_fit_fn_scan_*.json/.png`; `cone_images.py` -> `cone_images_fn_scan_diode_shsflat_174921.png`;
  `gc_check.py` -> `gc_check_*.png`; `data/20261106/pupil/pupil_grab.py` -> `raw_130109/`, `raw_165418/`;
  `pupil_quality.py` -> `pupil_quality_flat_130109.json/.png`, `pupil_quality_laser_165418.json/.png`
- `logs/20261107_session.md` §6 (why the F/# methods disagree: inventory, simulation, literature, reviewer; correction
  of 8 Nov) and `logs/20261108_session.md` §2 (exposure check, SHS rim, rim sensitivity, best value, stage read-back)
- 7-8 Nov scripts and outputs (stored data only): `data/20261107/fnum_triage/` (`inventory.py` -> `inventory.csv` /
  `.json` / `.out` / `.png`, `windows.png`; `cone_sim.py` -> `cone_sim_*.json`, `cone_sim.out`; `cone_sim_plot.py` ->
  `cone_sim_compare.out` / `.png`; `pupil_methods.py` -> `.out` / `.png`; `fresnel_fit_blurtest.py`, `run_blurtest.py`
  -> `run_blurtest.out`, `fresnel_fit_fn_scan_*_blur*.json/.png`; `edge_bias_sim.py`; `web_research.md`) and
  `data/20261107/fnum_checks/` (`exposure_check.py` -> `.out` / `.json` / `_resid.png` / `_frames.png`;
  `fresnel_fit_dark.py` -> `fresnel_fit_*_dark*.json/.png`; `shs_rim.py` -> `.json` / `.png`; `cone_sim_rim.py` ->
  `cone_sim_rim_*.json`, `cone_sim_rim_run.txt`; `rim_sensitivity.py` -> `.out` / `.json` / `.png`); illustration of
  3.9: `data/20261108/fnum_report/edge_definitions.py` -> `edge_definitions.png` / `.json` (8 Nov, writing session)
- `logs/20261110_session.md` §2 (first stage-scale check against the interferometer), §3 (defocus rate on the SHS,
  review P2), §4 (lenslet pitch and SHS F/# recomputed); scripts and outputs: `data/20261110/p1_pitch/pitch_check.py`
  -> `pitch_check.out`, `shs_fnumber_recompute.py` -> `shs_fnumber_recompute.out` / `.json`;
  `data/20261110/stage_cal/steps_analysis.py` -> `steps_analysis.out` / `.png`
- `review/review_20261109_output_fnumber.md` (independent review of 9 Nov; findings R-20261109-01 to -11, proposals
  P1-P8), with the reviewer's checks in `review/checks/check_20261109_*`
- `reports/archive/20261027_LAS_Fnumber_summary_IT.pdf` (Italian summary of 26-27 Oct; its F/16.2, ~9 % gap and
  22.0 / 22.4 x 21.7 mm stop are superseded by this report)
- Scripts: `data/20261026/shs_fnumber_raw.py`, `data/20261027/fn_scan.py`, `fn_scan_fit.py`, `data/20261027/fresnel/fresnel_fit.py`,
  `data/20261028/otf/otf_analyse.py`, `psf_fit.py`, `data/20261028/mask/mask_size.py`, `data/20261029/shs_mask/`,
  `data/20261030/dof/dof_acquire.py`, `dof_fit.py` (outputs `dof_fit_*.json` / `.png` next to it);
  OpticStudio scripts in `data/20261021/zemax/`, `data/20261022/`, `data/20261026/zemax/`, `data/20261027/zemax/`,
  `data/20261028/zemax/`, `data/20261029/zemax/`
- Figures in `fig/`, copied from `data/20261022`-`data/20261108` (the 28 Oct cone-scan products are stored under
  `data/20261027/` next to the scan scripts)
- `logs/20261111_session.md` §2-4 (defocus rate, three runs; spherical aberration of the DM focus command; interferometer contrast), §5 (seven lamp cone scans, SHS defocus and pupil radius before / after)
- 11 Nov scripts and outputs: `data/20261111/p2_defocus/p2_run_v3.py` -> `run_152134/`; `p2_analysis_v2.py` -> `run_152134/p2_analysis_v2.out` / `.png`; `p2_v2_estimators.py` -> `run_152134/p2_v2_estimators.out`; `dm_spher.py` -> `dm_spher.out`; `p2_summary_plot.py` -> `p2_summary.png`; `data/20261111/fnum/fn_scan.py` -> `fn_scan_rep1_161517/` ... `fn_scan_rep7_201500/`; `fn_scan_fit.py`, `fresnel_fit_dark.py` -> `fresnel_fit_fn_scan_rep*_blurfree_darkpix.json`; `cone_rep_summary.py` -> `cone_rep_summary.out` / `.png`; `rim_cone.py` -> `rim_cone.out`; plan `reports/plans/20261110_p2_defocus_rate.md`
