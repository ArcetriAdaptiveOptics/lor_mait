# Claims register

Every conclusion about the LAS bench, with its evidence and history. A claim is never deleted: when it turns out
wrong it is marked and the correction is linked. IDs C-xx are never reused. Reports cite claims by ID; review
findings are R-YYYYMMDD-nn; actions A-x. Written by the writing session (`CLAUDE.md`, Roles).

**Status**
- **MEASURED**: directly measured, reproducible by the script cited on the stored data, data valid.
- **PARTIAL**: measured, with a known limitation (single occurrence, unvalidated estimator, own model in the
  chain, two changes not separated).
- **HYPOTHESIS**: consistent with the data, not tested; the deciding test is named. "(model)" = OpticStudio only.
- **OPEN**: contradicting evidence exists.
- **REFUTED**: shown wrong; the correction is linked.
- **SUPERSEDED**: true in its conditions, which no longer apply.
- **UNVERIFIED**: no data or script found to support it.

Conventions: F/# at the output focus, no field lens, 632.8 nm unless a source is named. "Model" = OpticStudio
26.1.4, ray aiming Real. "Own" = own computation, not a model value. Zernikes Noll RMS in nm of wavefront, Zemax
sign. SHS x = bench vertical, SHS y = plane of reflection on the DM = bench horizontal. KL amplitudes in um RMS of
DM surface. Evidence "log YYYYMMDD §n" = `logs/YYYYMMDD_session.md` section n; scripts and outputs under `data/`.
Reports: `output_fnumber`, `dm_calibration`, `bench_alignment` = `reports/<topic>/<topic>.md` (status 29 Oct).

Initial register written on 30 Oct 2026 from the three reports of 29 Oct and the external review
`review/commento_report_output_fnumber.md` (cited below as "ext. review §n").

## State of knowledge, 30 Oct 2026

1. **Goal:** F/16.89 at 632.8 nm without field lens (F/17.7 at 1.5 um with it). A new DM mask is mounted; the SHS
   gives F/17.45 on its own scale (C-10). Whether it is on target is **not known**: the decisive cone scan is
   pending and the two mask calibrations disagree by 2.8 % (C-09, C-11, A-1).
2. **The bench is 5-7 % slower than OpticStudio** for the same stop (C-02); ~4 % of it is unexplained (C-03).
   The reference F/# method has only statistical errors and has never been tested on a known F/# (C-01).
3. **DM flat:** the SHS flat of 29 Oct (23.4 nm) no longer holds after the bench changes of that evening (C-15);
   the best compromise is the GC-sharpness flat (C-19). The DM stroke used is small (C-18).
4. **Where the output aberration arises:** the correction is needed at the output (GC, SHS); whether the first relay
   needs none is now **open**: at 18:48 the GC flat also gave the best Alvium SR (C-16, C-17).
5. **Mount stress:** Z6 vanished when the 45 deg holed flat was loosened together with a sphere screw change
   (C-24), but the cause is a **hypothesis**: the two changes were not separated and a later loosening had no
   effect (C-25, C-26, A-3).
6. **Instrument:** several "physics" surprises of 29 Oct were artefacts or bench-state errors: a hot pixel, the
   SHSWorks software pupil mask, the DM at zero after a second holder closed (C-27..C-30).
7. 30 Oct: remote work only, no part may be moved (log 20261029 §15).

## F/# and DM mask

| ID | Claim | Status | Evidence | History |
|---|---|---|---|---|
| C-01 | **The cone scan with a Fresnel/Debye fit of the beam edge is the reference F/# method; fixed-level edge estimators give a too-slow F/# by 2-5 %.** Straight-line residuals 0.4-1.6 um RMS on round stops; spectrum dependence 0.05-0.2 % (1.2 % on the elliptical design mask). Window and pupil-shape dependence not tested; never validated on a system of known F/#. | PARTIAL | log 20261027 §11; log 20261028 §11.3; `data/20261027/fresnel/fresnel_fit.py`; output_fnumber §3.3-3.4 | 30/10: initial register from the reports of 29 Oct. 30/10: ext. review §5 (no systematic budget; ±0.003 / ±0.013 are statistical only) and §6 (fit never tested on a known F/#) support PARTIAL; A-6, A-7. |
| C-02 | **For the same stop the bench F/# is 5-7 % slower than OpticStudio.** 23 mm ring: 15.82 (Fresnel, LED) vs 14.78, +7.0 %; DM membrane 22.5 mm: 15.86 (Fresnel, halogen) vs 15.11, +5.0 %; 19.3 mm mask, old geometry: 14.42 (SHS) vs 13.43, +7.4 %. Earlier 8-11 % and ~9 % are superseded (biased estimators). | MEASURED | log 20261027 §11.3; log 20261028 §8, §11.3; log 20261024 §1; `fresnel_fit.py`, `data/20261026/shs_fnumber_raw.py`; output_fnumber §5 | 30/10: initial register from the reports of 29 Oct. MEASURED for the gap; quoted errors statistical only (ext. review §5). |
| C-03 | **The cause of the 5-7 % gap is not known.** Sphere RoC fit 865.1 mm (862 ± 4 test report), extraction 905 vs 904.3 mm and sphere vertex 603.87 vs 603.91 mm match the model (C-21); OAP focal length (~+1 %) and beam before OAP2 (-1.2 / -2.2 %) explain ≤ ~2.7 % (own estimate); ~4 % unexplained; 5.0 % (membrane) vs 7.0 % (ring) not investigated. | OPEN | log 20261022 §5f; log 20261027 §10, §12-13; output_fnumber §5 | 30/10: initial register from the reports of 29 Oct. 30/10: ext. review §3: an effective ring diameter of ~22.7 mm (beam before OAP2 1.2-2.2 % small) would bring the ring gap to ~+5.2 %, equal to the membrane, leaving ~4 % in both; the "beam size" term of the 2.7 % must not be counted twice. Decided by the ring caliper (A-2) and A-8. |
| C-04 | **The SHS F/# (F = 50 mm / D, D from the 50 % edge on the raw frame) carries a ~±2 % systematic.** Moving only the collimator changed the pupil by 3.9 % (F/16.68 -> 16.06); the sharpest SHS value is 1.5 % slower than Fresnel (16.06 vs 15.82); AC254-050-B focal length not characterised. SHSWorks evaluation area and fixed-threshold counts are biased and not used. | MEASURED | log 20261023 §14; log 20261026 §8-10; log 20261027 §11.3; `data/20261026/shs_fnumber_raw.py`; output_fnumber §3.1 | 30/10: initial register from the reports of 29 Oct. 30/10: ext. review (minor points): AC254-050-B focal tolerance ~±1 % and -B coating for NIR may cover part of the 1.5 %. |
| C-05 | **OTF cut-off (F ~15.3-16.0, best azimuths) and the 2-D PSF fit (16.54, reduced χ² 433) bracket the cone value but cannot decide.** DM membrane as stop, 28 Oct. | PARTIAL | log 20261028 §7, §9; `data/20261028/otf/otf_analyse.py`, `psf_fit.py`; output_fnumber §3.5-3.6 | 30/10: initial register from the reports of 29 Oct. 30/10: ext. review §4: for an elliptical pupil the upper envelope measures the fast axis; compare with the sagittal model F (14.86), not WFNO (A-12). |
| C-06 | **The design mask (20.6 x 19.7 mm) mounted 2-3 mm in front of the membrane stops down more than designed and makes the beam 6-9 % elliptical.** Fresnel F/18.09 ± 0.04; mask / membrane 18.09 / 15.86 = 1.140 vs 1.118 in the model (mask on the membrane); 50 % edge axes 18.21 / 19.89. | MEASURED | log 20261028 §10-11; `fresnel_fit.py`, `data/20261027/fn_scan_fit.py`; output_fnumber §4.5 | 30/10: initial register from the reports of 29 Oct. |
| C-07 | **The standoff geometry (double pass at 15 deg, transmitted width H - L, L = 2 (t + d) tan 15 deg) explains the extra stop-down and the ellipticity of C-06,** with t + d = 3.6 mm from the vertical-axis calibration (user range 2.3-3.4 mm). | HYPOTHESIS | log 20261028 §11.1-11.2; `data/20261028/mask/mask_size.py` (own geometry); output_fnumber §6.1-6.2 | 30/10: initial register from the reports of 29 Oct. 30/10: ext. review §1: with t + d = 3.4 mm the reviewer gets axis ratio 1.086 and mask/membrane 1.170, not the 1.076 / 1.163 of the report (those need t + d ≈ 3.1 mm); 3.6 mm is above the range, not "at the upper end". Deciding: re-check `mask_size.py` (A-5), caliper t and d (A-2). |
| C-08 | **The 50 % estimator bias cancels in the mask / membrane ratio.** Shown wrong: c = F_Fresnel / F_50% = 0.950 (design mask) vs 0.979 (membrane) vs 0.972 (ring, LED). | REFUTED | log 20261028 §10 (statement), §11.3 (correction); output_fnumber §3.3, §6.3 | 30/10: initial register from the reports of 29 Oct (already marked superseded there). |
| C-09 | **The mask was sized with the design-mask calibration (K = 340.9 mm, c = 0.950) to 20.2 x 22.8 mm (V x H) for F/16.89; the membrane calibration (K = 350.7 mm) would need 20.8 x 23.4 mm.** The two calibrations differ by 2.8 %; with the chosen mask the membrane calibration predicts F ~17.4. | OPEN | log 20261028 §11.3; `data/20261028/mask/mask_size.py`; output_fnumber §6.3 | 30/10: initial register from the reports of 29 Oct. 30/10: ext. review §2: c = 0.950 rests on the weakest Fresnel fit (elliptical lens-shaped pupil, 4.0 um RMS, 1.2 % spectral spread); the membrane calibration (round stop, 1.6 um RMS) is a priori more reliable for the round new mask, and the SHS at its sharpest conjugation also gives ~17.3: two of three indicators say the mask is ~3 % too small. Decided by A-1. |
| C-10 | **With the new mask the SHS sees a round pupil (axis ratio ≤ 1.007) and F/17.34-17.58 on its own scale** (17.45 after the final centring, 17.46 at 18:44, 29 Oct). The pupil size changed by up to 1.2 % between grabs while DM and mask moved together; cause not identified. | PARTIAL | log 20261028 §12; log 20261029 §4, §14; `data/20261029/shs_mask/shs_fnumber_raw.py`, `hole_centring.py`; output_fnumber §4.6 | 30/10: initial register from the reports of 29 Oct. PARTIAL: SHS scale ±2 % (C-04) and unexplained size changes (A-9). |
| C-11 | **The new mask gives the target F/16.89 at the output.** SHS converted to the cone scale gives 16.6-17.3 (own scaling, depends on the SHS conjugation). | HYPOTHESIS | log 20261028 §12; log 20261029 §4, §14; output_fnumber §4.6, §7 | 30/10: initial register from the reports of 29 Oct. 30/10: ext. review §7: the target 16.89 assumes that the model ratio F(FL in) / F(FL out) = 1.048 also holds on the bench, not guaranteed with ~4 % unexplained (C-03); exit pupil (-14 m) not verified on the bench. Deciding: A-1, then A-13. |
| C-12 | **Size of the new mask as cut.** 20-20.5 x 22-22.5 mm (user estimate, 29 Oct evening); 20.2 x 22.8 mm was the size given for the cut (28 Oct); 20.4 x 23.1 mm was recalled on 29 Oct. | UNVERIFIED | log 20261028 §11.3; log 20261029 §5, §15; output_fnumber §4.6, §7 | 30/10: initial register from the reports of 29 Oct. The mechanic is to measure it (A-2). |

## DM flat and stroke

| ID | Claim | Status | Evidence | History |
|---|---|---|---|---|
| C-13 | **`bench/KL_20261015/KLCmd_1um.fits` is 1 um RMS of DM surface.** The SHS sees 1.54-1.96 um RMS WF per um of KL (KL 2-29), i.e. ~2x, the reflection factor. | PARTIAL | log 20261029 §5; `data/20261029/20261029_155552_kl_flatten/run.log`; dm_calibration §3.2 | 30/10: initial register from the reports of 29 Oct. PARTIAL: own inference from the factor ~2; the Fizeau push-pull units not documented. |
| C-14 | **In the old relay (14-21 Oct) the interferometer flat plus the KL SHS loop flattened the output to 16-28 nm (field 43), best 16.1 nm; held 7.6 h by day at 21.7 ± 2.6 nm, at night 31.1 ± 7.2 nm with a focus drift of ~29 nm/K.** | SUPERSEDED | log 20261016 §11; log 20261019 recheck; log 20261020 day §1-2 and overnight; log 20261021 §1; `scripts/kl_flatten_shs.py`, `scripts/flat_stability_shs.py`; dm_calibration §4-5 | 30/10: initial register from the reports of 29 Oct. Superseded by the relay changes of 21-28 Oct and the new mask; stability not re-measured in the new relay (A-14). |
| C-15 | **In the new relay the SHS KL loop (new IM, 26 modes, condition 3.26) flattened the output from 96.6 to 23.4 nm RMS (PTT removed, noise 18 nm) at 15:55 on 29 Oct;** saved as `bench/flat_shs_20261029.fits`. At 18:48, after the bench changes, the same command gave 68 nm (Z5 +51): the flat no longer holds. | MEASURED | log 20261029 §5, §14; `data/20261029/20261029_155552_kl_flatten/run.log`; `data/20261029/aberr/measure_184814/result.json`; dm_calibration §6.5 | 30/10: initial register from the reports of 29 Oct. A new SHS flat is needed after A-3. |
| C-16 | **The first relay (fiber, OAP1, DM, OAP2) needs no DM correction: the Alvium at the first focus is best with the membrane (Fizeau) flat.** Alvium SR (own model, each at its best DM focus) membrane flat 0.50-0.55 vs C_shs 0.32-0.50, C_alv 0.42-0.45 (16:04-18:35). But at 18:48 C_gc gave 0.69 against 0.54 for the membrane flat. | OPEN | log 20261029 §5-6, §13-14; `data/20261029/aberr/measure_160448`, `measure_161146`, `measure_183537`, `measure_184814` (`result.json`), `aberr_bench.py`; dm_calibration §1, §6.5; bench_alignment §8.1 | 30/10: initial register from the reports of 29 Oct. The reports state it as a result; the 18:48 C_gc value contradicts it (C_gc was not measured on the Alvium earlier). Single SR readings, own SR model, Alvium undersampled. Deciding: A-4. |
| C-17 | **The non-focus correction the output needs (~90 nm WF with the membrane flat, mostly Z6 -61 to -78 nm and Z5) is common to the GC and SHS arms and arises after the first focus.** GC SR 0.32-0.50 with the membrane flat vs 0.73-0.84 with C_gc. | PARTIAL | log 20261029 §5-7, §14; `measure_163000`, `measure_163606`, `measure_184814`; dm_calibration §6.5; bench_alignment §8.1 | 30/10: initial register from the reports of 29 Oct. "Common to GC and SHS" is measured; "after the first focus" rests on C-16, now OPEN. |
| C-18 | **The DM stroke the relay uses is small:** relative to the membrane flat, C_gc 62 nm RMS of surface in KL (49 nm without PTT + focus, max Δcmd 0.032), C_shs 133 / 66 nm (max 0.068); < 7 % of the normalised range, ≤ 23 % of the 0.3 clip; about half of C_shs is focus, i.e. target placement (SHS ~1.1 mm from the GC conjugate). | PARTIAL | log 20261029 §5, §7, §14; `data/20261029/aberr/stroke_kl.py` -> `stroke_kl.json`; dm_calibration §6.6 | 30/10: initial register from the reports of 29 Oct. Command numbers are exact; nm rely on the KL units (C-13). |
| C-19 | **C_gc (`bench/flat_gc_20261029.fits`) is the best compromise at the end of 29 Oct:** Alvium SR 0.69, GC SR 0.73, SHS 73 nm (PTT + focus removed), smallest stroke. | PARTIAL | log 20261029 §7, §14; `data/20261029/aberr/measure_184814/result.json`; dm_calibration §6.7 | 30/10: initial register from the reports of 29 Oct. One bench state, own SR model; the bench will change with A-3. |
| C-20 | **A ~45 nm non-common astigmatism (Z6) between GC and SHS lies in the SHS arm** (C_gc vs C_shs on the SHS); the OD3 on the GC flange is unlikely (< 2 mm beam). | HYPOTHESIS | log 20261029 §7; `measure_163606/result.json`; dm_calibration §7 | 30/10: initial register from the reports of 29 Oct. Deciding: A-10. |

## Alignment and mount stress

| ID | Claim | Status | Evidence | History |
|---|---|---|---|---|
| C-21 | **The relay after the intermediate focus matches the model geometry:** sphere vertex 603.87 mm from the hole (FARO) vs 603.91; holed mirror -> output focus 905 mm (tape) vs 904.3; sphere RoC fitted to the old distances 865.1 mm, inside 862 ± 4 mm. | MEASURED | log 20261022 §5f; log 20261023 §11-11c; log 20261027 §10; `data/20261023/faro_261022/`; bench_alignment §3.5, §4.2 | 30/10: initial register from the reports of 29 Oct. Tape ±1 mm per leg; vertex from the rim (up to 1.86 mm if a chamfer edge). |
| C-22 | **The DM + mask are centred on the beam within the 1 % tolerance:** hole - pupil +0.6 % / +0.3 % (SHS x / y) at 15:30 on 29 Oct; +1.1 % / +0.5 % at 18:44 after the mount tests and re-pointing. | PARTIAL | log 20261029 §4, §14; `data/20261029/shs_mask/hole_centring.py`, `shs_fnumber_raw_153008.*`, `shs_fnumber_raw_184358.json`; bench_alignment §7.3 | 30/10: initial register from the reports of 29 Oct. PARTIAL: assumes the hole shadow marks the beam axis (not verified); 18:44 x axis marginally out. |
| C-23 | **Misalignments after the first focus produce almost no astigmatism; astigmatism comes only from the first relay and is the same at both foci within 0.2 %.** After the first focus ≤ ~4 nm per 0.1 mm (sphere z); first relay up to ~110 nm per 0.1 mm / 1 mrad (OAP1 rx/ry). | HYPOTHESIS (model) | log 20261029 §6; `data/20261029/zemax/README_sens.md`, `sens_now.npz`; bench_alignment §8.2 | 30/10: initial register from the reports of 29 Oct. OpticStudio, v0 LO, 28 Oct set-up, circular stop on the DM; LO fiber x and OAP1 x columns rank-deficient; mounts and figure not in the model. |
| C-24 | **With the DM on the membrane flat, SHS Z6 went from -56 to ~0 nm when the holed-flat screws were loosened and the sphere's metal grub screw was replaced by a teflon screw;** rotating the sphere by 90 deg did not flip the astigmatism (≤ 12 nm rotates with it, own split); loosening the fold had no effect beyond ±8-10 nm. | PARTIAL | log 20261029 §8; `data/20261029/aberr/shs_monitor.py` -> `monitor_164841/zernikes.csv`, `monitor_170029/zernikes.csv`; bench_alignment §8.3 | 30/10: initial register from the reports of 29 Oct. PARTIAL: the two changes fell between the same two monitor sessions, SHSWorks was restarted in between and the pointing moved (950 vs 993 points). |
| C-25 | **Mount stress of the 45 deg holed flat causes the output astigmatism the DM corrects** (~70-90 nm WF, Z6). | HYPOTHESIS | log 20261029 §8, §10, §14; `monitor_170029`, `monitor_174524/zernikes.csv`; bench_alignment §1, §8.3-8.4; dm_calibration §6.5 | 30/10: initial register from the reports of 29 Oct (the reports say "traced to"). Not separated from the sphere grub screw (C-24); at 17:47 loosening the holed flat again left Z6 unchanged (-107 -> -95 / -123), though on the new SHSWorks software mask (C-27). Deciding: A-3. |
| C-26 | **Removing the holed-flat stress would cut the non-focus DM correction from ~51 to ~17 nm RMS of surface (about -2/3).** From SHS Z5-Z11 with the membrane flat: 102 nm WF (flat fixed, 18:48) vs 33 nm (flat resting, 17:03-17:05). | HYPOTHESIS | log 20261029 §14; `data/20261029/aberr/fig_bench_state.py` -> `stroke_gain_45deg.json`; dm_calibration §6.6 | 30/10: initial register from the reports of 29 Oct. Own computation from two bench states with different pointing; depends on C-25. Deciding: A-3. |

## Instrument artefacts and bench state

| ID | Claim | Status | Evidence | History |
|---|---|---|---|---|
| C-27 | **The new SHSWorks software pupil mask (r 18.6 -> 19.1 lenslets, ~1083 points) makes the absolute SHS Zernikes unreliable** (~370 nm on any DM command, larger scatter); differences between commands remain valid; the old software mask is the SHS reference. | MEASURED | log 20261029 §12-14; `data/20261029/aberr/measure_183537/result.json`; bench_alignment §5.2; dm_calibration §7 | 30/10: initial register from the reports of 29 Oct. |
| C-28 | **The aberration seen at 17:44-18:31 came from mask contact or stress on the DM.** Withdrawn: the physical DM mask was never touched; the "mask work" was the SHSWorks software pupil mask, and at the best DM focus the optics were as in the afternoon. | REFUTED | log 20261029 §10, §12 (correction 18:3x), §13; bench_alignment §8.4 | 30/10: initial register from the reports of 29 Oct (withdrawn on 29 Oct). Correction: C-27. |
| C-29 | **The Alvium arm was dark at 18:11 (beam off the sensor or blocked).** Withdrawn: the spot finder took the saturated hot pixel at (2648, 2984) for the spot; the operator's viewer showed the spot at (2221.4, 2409.6) px. The DM was also at zero then (C-30). | REFUTED | log 20261029 §11 (correction 18:13); `data/20261029/aberr/alv_full_1812.png`, `aberr_bench.py` (3x3 median filter added); bench_alignment §5.2 | 30/10: initial register from the reports of 29 Oct (withdrawn on 29 Oct). |
| C-30 | **The DM is at zero after any analysis script exits and when the first of two holders closes;** on 29 Oct it was at zero 18:10:49-18:18:22 without anyone knowing, so the 18:11 Alvium read and the 18:13 screenshot are invalid for the DM shape. | MEASURED | log 20261029 §6, §11; `data/20261029/*_dm_hold/run.log`, `data/20261029/20261029_181822_dm_hold/run.log`; dm_calibration §2.2; `tools/README.md` | 30/10: initial register from the reports of 29 Oct. Led to the one-hardware-owner rule (CLAUDE.md, Roles). |

## Actions

**Open, in order of priority** (BENCH = needs the bench; WRITING = on stored data or documents)
- **A-1 Cone scan + Fresnel fit with the new mask in the final configuration** (C-09, C-11; also C-01 cross-check
  with the SHS): after A-3 and with A-2 in hand. Decides whether the mask needs another cut (~20.8 x 23.4 mm).
  BENCH.
- **A-2 Caliper measurements**: mask V x H as cut, standoff t and plate thickness d, inner diameter of the 23 mm
  retaining ring (C-12, C-07, C-03). User / mechanic.
- **A-3 Stress-free mount for the 45 deg holed flat**, tightened and loosened A/B/A while watching Z6 on the SHS
  with the old SHSWorks software mask and the DM on the membrane flat; the sphere grub-screw change tested
  separately (C-25, C-24, C-26). Then a new SHS flat (C-15) and the centring re-check (C-22). BENCH.
- **A-4 Alvium: membrane flat vs C_gc**, interleaved A/B/A, each at its best DM focus, several readings each
  (C-16, C-17). BENCH.
- **A-5 Re-check `data/20261028/mask/mask_size.py`** against the ext. review §1 (1.076 / 1.163 vs 1.086 / 1.170
  for t + d = 3.4 mm; "upper end" wording) and fix output_fnumber §6.2 (C-07). WRITING.
- **A-6 Systematic budget of the Fresnel fit**: fit window, pupil-shape model, spectrum, pixel pitch, stage-axis
  alignment; a total uncertainty per F/# value (C-01, C-02; ext. review §5). WRITING, on stored scans.
- **A-7 Validate the F/# method on a known case**: a lens with a calibrated iris; plan a HeNe through-focus
  (depth-of-focus) scan as an independent method (ext. review proposal) (C-01, C-03). Plan in `reports/plans/`,
  then BENCH.
- **A-8 Causes of the 5-7 % gap**: OAP focal length with a defined reference point, F/# at the intermediate focus
  on camera 1, scale of the beam photo; why 5.0 % vs 7.0 % (C-03). BENCH + WRITING.
- **A-9 SHS scale**: cause of the 1.2 % pupil-size changes between grabs; AC254-050-B focal length and
  conjugation; calibrate SHS vs cone scan for the new mask (C-10, C-04). BENCH.
- **A-10 GC vs SHS non-common astigmatism**: rotate the OD3 on the GC flange by 90 deg and redo the GC sharpness;
  check the SHS f = 50 mm lens (C-20). BENCH.
- **A-11 Target placement** instead of DM focus: SHS ~1.1 mm along the axis, camera 1 a few tenths of mm; map
  the directions (C-18). BENCH.
- **A-12 OTF cut-off vs the sagittal model F/#** (14.86) instead of WFNO (C-05; ext. review §4). WRITING.
- **A-13 Field lens**: install, confirm its position (model 120 mm after the fold), F/# and exit pupil with it
  (C-11; ext. review §7). BENCH.
- **A-14 Stability of a held flat in the new relay** (day run, then night) (C-14). BENCH.
- **A-15 Align the report wording with the register**: "traced to mount stress" (C-25), "first relay needs no DM
  correction" (C-16), the 1.076 / 1.163 prediction (C-07); answer the ext. review point by point (C-01..C-11).
  WRITING.

**Done**
- (none yet)
