# DM BAX699 (ALPAO DM97-25): calibration, flattening on the SHS and stability
*Report — status 6 Nov 2026 (evening) · sources: session logs 14 Oct – 6 Nov 2026 · prepared with Claude (Anthropic) from the bench logs*

*6 Nov 2026: new section 7 (log 20261106 §5, §13, §15-16, §19): the SHS sees the DM rotated by 3.0 ± 0.1° and the rotation is now removed in software by rotating the DM command basis (no mechanical shim, user decision); the response of the SHS to a DM Zernike depends on its radial order, reproducibly; a new SHS flat made with the 632 nm laser diode, `bench/flat_shs_20261106.fits`, lowers the SHS wavefront from 59 to 25 nm and raises the Strehl ratio at both foci in an interleaved A/B/A. It replaces the GC flat of 29 Oct as the recommended flat (register C-53, C-54, C-19 superseded). Glossary of the new terms in 2.5. Summary (1) and open points (8) updated; sections 2-6 unchanged.*

*30 Oct 2026: the question left open in the morning (does the first focus need a DM correction?) is answered by an
interleaved A/B/A of the membrane flat and the GC flat (6.5): the GC flat is better at both foci, so the 29 Oct statement
"the first relay needs no DM correction" is refuted (register C-16 REFUTED, C-31). "Traced to mount stress" reworded as
a hypothesis (C-25). Pointer to the first-relay alignment analysis added in 6.6 (log 20261030 §4, §6).*

## 1. Summary

The ALPAO DM97-25 BAX699 was inserted in the pupil of the DSM_LAS relay on 14 Oct 2026, replacing the rigid flat, and flattened on the Optocraft SHS that looks at the relay output. Key results:

- **Unpowered / zero-command shape is far from flat**: about 0.95–0.96 µm RMS wave-front (PTT removed), dominated by defocus (Z4 ≈ +850 nm), with the focal spot broadened from 8.5 µm to 16.8 µm FWHM (log 20261014 §3, §8).
- **Zonal SHS loop from zero** (14 Oct) reached 113 nm RMS at best, but used the full ±0.3 command clip (16 actuators clipped) and was limited by influence-function noise. **Superseded** by the modal approach below (log 20261014 §11).
- **Interferometric flat** `flatPosition.fits` (Arcetri/opticalib calibration, CALDATA 20261015_134515) needs only PtV 0.10 / max |cmd| 0.061 and gives field 43 = 56 nm RMS on the SHS, vs 69 nm with the rigid flat (log 20261015 §1; log 20261019 SHS-WFE summary).
- **KL modal SHS loop** on top of the interferometer flat (26 KL modes, SHS-measured interaction matrix) brings field 43 to 16–28 nm RMS with an extra command of max |Δcmd| 0.0034–0.0075 per loop; best value **16.1 nm** field 43 / **13.8 nm** PTT-removed fixed-mask map (19 Oct) (log 20261019 recheck).
- **Stability with the flat held (open loop, 30 s cadence)**: daytime 7.6 h run **21.7 ± 2.6 nm** field 43, drift +4.9 nm; overnight 8 h run 31.1 ± 7.2 nm with a focus drift correlated with room temperature (Z4 ~29 nm/K) (log 20261020 day; log 20261021 §1).
- **DM re-installed in the modified relay on 28 Oct**: the 20 Oct KL flat was a poor starting point (sharpness S = 0.00026); a focal-plane sharpness optimisation on the GC1350 over 7 KL modes gave S = 0.025 and an Airy core with the first ring, mostly by adding focus (+0.11 µm RMS) and astigmatism (log 20261028 §6, §7).
- **KL basis units** (29 Oct): `KLCmd_1um.fits` = 1 µm RMS of DM **surface** (the SHS sees 1.6–1.8 µm RMS WF per µm of KL; own inference, log 20261029 §5).
- **SHS flatten in the new relay** (29 Oct, new SHS KL IM, 26 modes): **96.6 → 23.4 nm RMS** (PTT removed), saved as `bench/flat_shs_20261029.fits` (log 20261029 §5, §6).
- **Where the DM correction is needed** *(corrected 30 Oct: the 29 Oct wording "the first focus is best with the membrane flat" is refuted)*. In an interleaved A/B/A on 30 Oct the GC flat beat the membrane flat at **both** foci in all three pairs: Alvium (first focus) SR **0.50 ± 0.02 → 0.66 ± 0.02**, GC (output) **0.32 ± 0.02 → 0.72 ± 0.02** (own SR model; log 20261030 §4). Own Maréchal split: of the ~90 nm WF the GC flat removes at the output, ~55 nm (mostly astigmatism) arises in the first relay and ~70 nm after the first focus (register C-31). Most of the after-focus part is attributed to mount stress on the 45° holed flat, a hypothesis not yet separated from a sphere screw change (C-25); removing it would cut the non-focus correction from ~51 to ~17 nm RMS of surface (own computation; log 20261029 §5–8, §14).
- **Best compromise at the end of 29 Oct, confirmed on 30 Oct (A/B/A)** *(superseded on 6 Nov by `bench/flat_shs_20261106.fits`, section 7.4; register C-19 SUPERSEDED)*: GC-sharpness flat `bench/flat_gc_20261029.fits`, Alvium SR 0.69 / GC SR 0.73, only 62 nm RMS surface of KL stroke relative to the membrane flat (49 nm without PTT + focus), max Δcmd 0.032 (log 20261029 §14). The 28 Oct sharpness command (section 6.3) is superseded.

- **6 Nov 2026 (section 7).** *(Added 6 Nov.)* The SHS sees the DM transposed, with sign −1 and rotated by **3.0 ± 0.1°**, the same for coma, astigmatism and trefoil; rotating the DM command basis in software by −3° (`relay_align.lab.dm_modes.rotate_basis(zc, -3)`) leaves 0.03-0.05° (7.2). The SHS reads a DM Zernike with a response ratio that depends on its radial order, the same as on 5 Nov: ~1.34 (defocus, astigmatism), 1.06 / 1.16 (coma), 1.08-1.11 (trefoil) (7.3). **New recommended flat `bench/flat_shs_20261106.fits`**: SHS 59 → 25 nm RMS (piston, tip, tilt removed) with a command change of at most 0.019 from the Fizeau flat; Strehl ratio at 632 nm GC 0.61 → 0.66, Alvium 0.58 → 0.62 (own SR model, interleaved A/B/A) (7.4-7.5).

| DM state | Date | SHS field 43 RMS | PTT-removed fixed-mask RMS | max abs command | Source |
|---|---|---|---|---|---|
| Rigid flat (no DM), reference | 13 Oct | 69 nm | — | — | log 20261019 WFE summary |
| DM at zero command | 14 Oct | 959 nm (corrected WF, snapshot) | 954.5 nm | 0 | log 20261014 §3, §8 |
| Zonal SHS loop, run 5 (superseded) | 14 Oct | not recorded | 113.3 nm | 0.300 (16 clipped) | log 20261014 §11 |
| Interferometer flat `flatPosition.fits` | 16 Oct | 56 nm | 49.6 nm | 0.061 | log 20261016 §11 |
| same, re-measured | 19 Oct | 53.7 nm | — | 0.061 | log 20261019 recheck |
| Interferometer flat + Z4–Z8 (ZernikeCmd) | 16 Oct | 43 nm | — | 0.060 | log 20261016 §9.4 |
| KL loop 16 Oct | 16 Oct | 28 nm (25.0 nm on 19 Oct) | 21.0 nm | 0.055 | log 20261016 §11; log 20261019 recheck |
| KL loop 19 Oct | 19 Oct | **16.1 nm** | **13.8 nm** | 0.0576 | log 20261019 recheck; log 20261020 overnight |
| KL loop 20 Oct | 20 Oct | 24.0 nm (7.6 h mean 21.7) | 18.7 nm | 0.0595 | log 20261020 day §1, §2 |
| GC1350 sharpness optimum, new relay (superseded) | 28 Oct | not measured | — | 0.0641 | log 20261028 §7, §13 |
| Membrane (Fizeau) flat, new relay | 29 Oct | — | 88–90 nm (PTT + focus removed) | 0.061 | log 20261029 §5, §7 |
| KL SHS loop, new relay (`flat_shs_20261029`) | 29 Oct | 27.4 nm (run.log) | **23.4 nm** | 0.069 | log 20261029 §5 |
| GC sharpness flat (`flat_gc_20261029`), 18:48 | 29 Oct | — | 73 nm (PTT + focus removed; bench changed since 15:55) | 0.056 | log 20261029 §14 |

Field 43 is the SHSWorks "corrected wave-front" (piston/tip/tilt removed by SHSWorks); the fixed-mask value is the field-42 map with piston/tip/tilt removed in our software on a fixed lenslet mask. They are close but not identical (section 2.3).

## 2. Hardware and software

### 2.1 Bench
- DSM_LAS relay, lab configuration: HeNe 632.8 nm on the LO fiber port, no field lens (14–21 Oct). The DM replaces the rigid flat in the pupil between OAP1 and OAP2 (log 20261014 header).
- Camera 1 at the intermediate focus: GC1350 (192.168.34.111) until 21 Oct, then an Alvium G1-2040m (log 20261021 §2.7). On 28 Oct the GC1350 sits on the MTS50 stage after the output focus (log 20261028 header).
- Optocraft SHS (Baumer VCXG.2-124M camera, SHR4-075-GE lenslets, 75 µm pitch) behind an f = 50 mm collimator, read through SHSWorks 12.003 over TCP/IP (localhost:29800) (log 20261015 §3; log 20261021 §2.3).
- Room temperature and humidity: Thor sensors, ports 1–3 and 5–8 (port 4 disconnected) (log 20261020 overnight).

### 2.2 DM
- ALPAO DM97-25, serial BAX699, 97 actuators, Gbit interface at 192.168.34.112, ASDK 4.01.12; command latency 0.44 ms median (log 20261014 §2).
- First successful hardware test 14 Oct ~17:00 CEST: all 97 actuators poked ±0.05 and returned to zero (log 20261014 §2).
- Commands are normalised ALPAO units. Up to 28 Oct **stroke was quoted with respect to the zero command**, because no BAX699 factory flat is available on the lab PC: `BAX699_bestFlat.4D` is only on the 4D interferometer PC, and the `AlpaoCfg` folder in Downloads is for BAX181 (log 20261014 §7; log 20261028 §13). From 29 Oct the stroke used by the relay is quoted **with respect to the membrane flat** `flatPosition.fits` (Fizeau), projected on the KL basis (section 6.6).
- Software clip `devices.dm.max_cmd = 0.3` (log 20261014 header).
- Safety: the driver refuses any configuration not pointing at .112; the other bench's ALPAO BAX751 (192.168.34.100) and cameras are never touched.
- SDK lifecycle: `AlpaoDM.close()` always calls `Reset()`, i.e. returns the mirror to zero. A command stays on the mirror only while a process holds the SDK connection; `scripts/dm_hold.py` does this until Ctrl+C or a `STOP` file in its run folder (log 20261016 §3.2).
- Lessons of 29 Oct (log 20261029 §6, §11): two programs can hold the DM at once (`dm_hold` and the `tools/dm_flat.bat` GUI); the mirror keeps the last command sent, and **the first one to close resets it to zero** (the DM was unknowingly at zero 18:10:49–18:18:22). The analysis scripts also reset the DM at the end, so "after a measurement" the DM is at zero, not at the membrane flat. Check the hold run logs before trusting a measurement.
- Warm-up matters: after ~1 h of power-on the SHS noise with the DM at zero dropped from 59 to 19 nm per measurement (log 20261014 §10).

### 2.3 Sensor quantities
- SHSWorks field 42 = reconstructed wave-front; it is dominated by ~10 µm (Z2/Z3) of alignment tip/tilt and is 12–14 µm RMS in all DM states. **It is not used as a flatness metric** (log 20261016 §9.1; log 20261019 WFE summary).
- SHSWorks field 43 = field 42 minus the Zernike terms selected in SHSWorks (piston/tip/tilt) (log 20261016 §9.1).
- Loop observable: field 42 placed on a fixed 256 × 256 lenslet canvas, fixed pupil mask, PTT removed in software. The fixed canvas was needed because SHSWorks re-detects the pupil every frame, so its own Zernike fit follows a changing pupil (log 20261014 §4).
- SHS noise per measurement: 7–11 nm with the DM flat, 15.8 nm per frame at zero after the exposure was lowered (log 20261014 §6; log 20261016 §11; log 20261020 day §1).

### 2.4 Scripts
- `scripts/dm_flatten_shs.py`: zonal push-pull, truncated-SVD reconstructor and integrator, based on Prima `prima/flattening/pipeline.py` (log 20261014 §Software).
- `scripts/kl_flatten_shs.py`: modal (KL) push-pull and loop on the SHS (log 20261016 §11).
- `scripts/zernike_shs_crosscheck.py`, `scripts/dm_flat_check.py`, `scripts/dm_hold.py`, `scripts/flat_stability_shs.py` (log 20261016 §4, §9; log 20261019 recheck).
- `data/20261028/dm_sharpness/dm_sharpness_opt.py`: focal-plane modal sharpness optimisation (log 20261028 §6).
- `data/20261029/aberr/`: `aberr_bench.py` (sharpness on GC1350 / Alvium, cross measurement of DM commands on all sensors), `stroke_kl.py` (stroke vs the membrane flat), `shs_monitor.py` / `shs_read.py` (live / read-only SHS Zernikes), `figures.py`, `fig_bench_state.py` (log 20261029 §5–8, §14).
- `tools/dm_flat.bat` → `relay_align.lab.dm_flat_gui`: apply / hold / release a command, actuator map (log 20261029 §2).

### 2.5 Terms used in section 7 (glossary, 6 Nov)

| term | meaning | unit / value |
|---|---|---|
| **Fizeau flat** | the membrane flat measured with the interferometer, `bench/flatPosition.fits` (also held from `data/20261104/20261104_155713_dm_hold/flatPosition.fits`, the same file) | normalised command |
| **DM mode** | one row of `bench/ZernikeCmd.fits`: the command that produces one Noll Zernike on the interferometer (rows 1-10 = Z1-Z10: 3 defocus, 4-5 astigmatism, 6-7 coma, 8-9 trefoil) | per m of wavefront |
| **azimuthal order m** | the number of times a Zernike repeats around the pupil: coma m = 1, astigmatism m = 2, trefoil m = 3; each comes as a cos / sin pair | – |
| **target term, partner term** | the SHS Zernike that a DM mode should move (e.g. Z5 for astigmatism), and the other member of the same pair (Z6) | – |
| **+ − + − + test** | five SHS states with the flat plus / minus A of one DM mode; the three inner states give three estimates of the response to a step of 2A, free of the static wavefront and of a linear drift (report `shs_repeatability` 3.8) | 12 frames per state |
| **response ratio R** | SHS coefficient change / DM amplitude commanded (called "gain" in the register and the scripts) | dimensionless |
| **full amplitude** | sqrt(target² + partner²) / 2A: the response including the part that leaks into the partner | dimensionless |
| **cross-talk ratio r** | change of the partner term / change of the target term for one DM mode | dimensionless |
| **rotation part, symmetric part** | for a cos / sin pair: (r_cos − r_sin) / 2 and (r_cos + r_sin) / 2 (7.1) | dimensionless or deg |
| **rotate_basis** | `relay_align.lab.dm_modes.rotate_basis(zc, alpha)`: each cos / sin pair of order m mixed by the angle m α, i.e. the command patterns rotated by α about the pupil centre; focus unchanged | deg |
| **KL loop, IM** | the SHS flattening loop on 26 Karhunen-Loève modes (4.4); IM = interaction matrix, the SHS response to each mode measured by push-pull | – |
| **map RMS** | RMS of the SHS wavefront map on a fixed set of lenslets, piston / tip / tilt removed in our software | nm of wavefront |
| **Strehl ratio (SR), own model** | peak fraction of the PSF (peak pixel / total flux in the window) divided by that of a pixel-integrated Airy pattern with the central obscuration, at the same sub-pixel position; assumes the F/# at each focus (F 16.9 at the GC, 6.78 at the Alvium, own scaling) and the wavelength | 0-1 |
| **A/B/A** | interleaved comparison A B A B A of two DM commands: a drift affects A and B alike and cancels in the difference | – |
| **best DM focus** | before each SR reading the DM focus mode (KL 4) is scanned and set to the sharpest image, so that each camera is compared at its own focus | µm of KL |
| **laser diode** | the 632 nm source used since 6 Nov 16:20 (user), through the fibre and the filter wheel; flux noise 5-9 % from frame to frame (report `shs_repeatability` 4.10) | – |
| **wheel position** | FW102C filter wheel: position 2 = OD 1.21 (GC and SHS), position 4 for the Alvium | – |

## 3. Calibration

### 3.1 Zonal influence functions on the SHS (14 Oct)
Push-pull ±0.05 on each of the 97 actuators on the SHS, fixed mask of ~1700 lenslet points (log 20261014 §8):
- duration 929 s; median response 979 nm WF RMS per unit command (min 291, max 2527);
- truncated SVD (threshold 0.03): 75/97 modes kept, condition number 31.5.

A repeat after ~1 h of warm-up (run 4) showed the influence functions are **noise-limited**: peak 311 nm per 0.05 poke against ~21 nm noise per point (SNR ~14), core correlation 0.83 between runs (log 20261014 §10). With a condition number ~31 this IM noise maps into high-order "waffle" commands and clipped actuators. Averaging the two IMs (run 5) helped but did not remove the problem (log 20261014 §11).

### 3.2 Interferometric calibration (15 Oct, Arcetri / opticalib)
Files given by the user and stored in `bench/` (log 20261015 §1; log 20261016 §2, §9.2, §10):
- `flatPosition.fits`: 97 commands, CALDATA 20261015_134515, OPTCAM AccuFizAO. Range −0.0610 … +0.0397, PtV 0.1007, rms 0.0258, mean −0.0130; only 1 actuator above |0.05|.
- `ZernikeCmd.fits`: 10 × 97, each row is the command that produces 1 m of that Zernike on the interferometer (opticalib convention); for 1 µm divide by 10^6 (commands 0.07–0.23). Assumed Noll order Z1…Z10; spherical (Z11) is not included.
- Hadamard interaction matrix `IMCube.fits` (same CALDATA), from which a **KL modal basis** was built with opticalib 2.2.5 (`make_modal_base`, basis "kl"): pupil 46022 pixels, 95 of 97 singular values kept (relative cutoff 10^-3), 96 modes, saved in `bench/KL_20261015/` (`KLCmd.fits`, and `KLCmd_1um.fits` = command per 1 µm RMS).
- **Units**: the IMCube comes from the user's Fizeau push-pull and is in metres of **surface**: 1 µm of KL is 1 µm RMS of DM surface. Evidence: the SHS response is 1.6–1.8 µm RMS of WF per µm of KL (~2×, the reflection factor; own inference, log 20261029 §5). All KL amplitudes in this report are surface.
- Low-order KL modes are smooth; from about mode 43 the DM no longer reproduces the theoretical KL (produced RMS down to 0.34 of the target) and the command for 1 µm exceeds the ±0.3 clip.

### 3.3 Cross-check of the interferometer Zernike basis on the SHS (16 Oct)
Push-pull ±200 nm of each `ZernikeCmd` row on top of the interferometer flat, SHS Zernikes converted to Noll (log 20261016 §9.3). Gains nm(SHS)/nm(IF) are ~1.2–2.0 on the matched terms, with orientation differences between the two sensors:
- tilt axes swapped (IF-Z2 → SHS Z3, IF-Z3 → SHS Z2);
- defocus opposite sign (gain −1.54) and leaking into tilt;
- astigmatism matches (Z5 +1.47, Z6 +1.54);
- coma x/y swapped (IF-Z7 → Z8 +1.22; IF-Z8 → Z7 −1.31);
- trefoil (IF-Z9, Z10) not seen (≤ 0.1), since the SHS output used has no trefoil terms.

![Coupling between the interferometer Zernike commands and the SHS Zernikes](fig/zernikecmd_shs_coupling.png)

### 3.4 KL interaction matrix on the SHS
Because the SHS pupil is not the interferometer pupil, the KL commands were push-pulled on the SHS and that measurement is the interaction matrix (log 20261016 §11):
- 26 modes: KL 0–20, 22, 23, 24, 26, 29 (modes reproduced at ≥ 0.97 of the target RMS and for which a ≥ 40 nm poke stays within 0.04 of command);
- SVD keeps 24/26; condition number **3.83** on 16 Oct, **4.79** on 20 Oct (log 20261020 day §1), vs 31 for the zonal IM;
- KL 0 and 1 are tip/tilt: after PTT removal the SHS sees only ~80–100 nm per µm, against ~1500–2000 nm/µm for the other modes; bench tip/tilt is therefore not driven;
- push-pull time ~225 s (20 Oct). The 20 Oct IM is stored for re-use in `bench/kl_im_shs/` (log 20261020 day §1); it belongs to the old geometry and is **superseded** for the new relay by the IM of 29 Oct.
- **29 Oct, new relay** (new DM mount, new mask): same 26 modes, 228 s, SVD 24/26, condition 3.26; responses 1.54–1.96 µm WF per µm KL for KL 2–29, 0.12–0.14 for tip/tilt (run.log). Saved in `data/20261029/aberr/kl_im_shs_20261029/` (log 20261029 §5).

## 4. Flattening methods and results

### 4.1 Zonal SHS loop from the zero command (14 Oct) — superseded
- Run 3 (17:19–17:36 CEST): 954.5 → 150.1 nm RMS (PTT removed), 5212 → 1163 nm PtV, gain 0.5, 12 iterations; 8 actuators at the −0.3 clip; repeatability 8.4 nm (log 20261014 §8).
- Run 4 (after 1 h warm-up): oscillating, final 454 nm; not usable (log 20261014 §10).
- Fewer-mode variants (44 modes): not usable, unstable as the beam footprint on the SHS changes with the DM shape (log 20261014 §9).
- **Run 5** (averaged IM of runs 3 and 4, outlier rejection, 72 modes, condition 30.4): **939 → 113.3 nm RMS, 5162 → 899 nm PtV**, noise 12.8 nm; repeatability 9.4 nm. Stroke w.r.t. zero: range −0.300 … +0.300, rms 0.161, 16 actuators at the clip, 24 above |0.2|. Correlation with the run 3 flat only 0.53 (log 20261014 §11).

The command is checkerboard-like: part of the stroke goes into weakly sensed high-order patterns driven by IM noise.

![Zonal SHS loop run 5, 14 Oct: wave-front at zero and flattened, command, singular values, loop](fig/zonal_loop_run5_14oct.png)

### 4.2 Interferometer flat (15–19 Oct)
Held with `dm_hold.py`. Compared with the zonal flat it is ~6× smaller in stroke (PtV 0.10 vs 0.60, rms 0.026 vs 0.16) (log 20261016 §2):
- 16 Oct, KL-run baseline: field 43 **56 nm** RMS, 588 nm PV; fixed-mask PTT-removed 49.6 nm RMS, 511 nm PtV; Z4 +11, Z5 −39, Z6 −2.5, Z7 +8, Z8 +12, Z11 +4 nm (log 20261016 §11; log 20261019 WFE summary).
- Earlier the same afternoon single-frame values of 64–68 nm were read on the same command (log 20261016 §9.1, §9.4; log 20261019 WFE summary).
- 19 Oct, setup `20261019_las`: field 43 **53.7 nm** (log 20261019 recheck).
- A poke of +0.25 on actuator 50 on top of the flat produced a clear SHS signature (Z4, Z7, Z11), confirming the DM responds (log 20261016 §5).

With the rigid flat on 13 Oct the same quantity was 69 nm: inserting the DM with its interferometer flat does not degrade the relay at this level (log 20261019 WFE summary).

![Stroke of the interferometer flat vs the 14 Oct zonal SHS flat (absolute command per actuator)](fig/stroke_iff_vs_zonal.png)

### 4.3 Interferometer flat + low-order Zernike correction (16 Oct)
Least-squares solve of the `ZernikeCmd` rows 4–8 against SHS Z4–Z8 (condition 1.37): delta command absmax 0.015, rms 0.0048. Field 43 went from 68 to **43 nm**; astigmatism removed (Z5 +1.6, Z6 0 nm), defocus +27 nm left, Z11 untouched (not in the basis). A first solve that also used trefoil rows to fight Z11 raised field 43 to 294 nm and was discarded. Saved as `bench/flat_shs_20261016` (log 20261016 §9.4). This approach was not pursued further: the KL loop below does better.

### 4.4 KL modal SHS loop on top of the interferometer flat (16–20 Oct) — current method
Gain 0.5, starting from the interferometer flat (or a previous KL flat as bias), observable = fixed-mask PTT-removed field-42 map:

| Run | Bias | Fixed-mask RMS, bias → final | Field 43, bias → final | Delta command vs bias | Source |
|---|---|---|---|---|---|
| 16 Oct 18:13 | interferometer flat | 49.6 → **21.0 nm** | 56 → **28 nm** | max 0.0075, rms 0.0030 | log 20261016 §11 |
| 19 Oct 17:27 | 16 Oct KL flat | 26.4 → **13.8 nm** | 27.3 → **16.1 nm** | max 0.0057, rms 0.0019 | log 20261019 recheck |
| 20 Oct 10:12 | 19 Oct KL flat | 35.7 → **18.7 nm** (noise 11.1) | 36.5 → **24.0 nm** | max 0.0034, rms 0.0012 | log 20261020 day §1 |

- 16 Oct: loop converged in ~10 iterations at about twice the single-measurement noise (9 nm); astigmatism Z5 and both comas go to ~0; Z4 +5.9, Z6 −5.8, Z11 −2.7 nm remain; tip/tilt unchanged (−10.6 / −8.8 µm) (log 20261016 §11).
- Total command (interferometer flat + KL) stays near max |cmd| 0.055–0.060; nothing approaches the clip (log 20261019 recheck; log 20261021 §2.2).
- The residual is high order plus a few hot lenslets near the central hole (PtV ~440 nm), not a stroke limit (log 20261016 §11).
- Re-applying the 16 Oct KL flat on 19 Oct gave 24.96 nm field 43 (28.39 nm on 16 Oct): the flat is reproducible over days in this period (log 20261019 recheck).

![KL loop 16 Oct: wave-front at the interferometer flat (49.6 nm) and after the loop (21.0 nm), delta command, singular values, convergence and SHS response per KL mode](fig/kl_loop_16oct.png)

![Field 43 RMS during the 19 Oct session: interferometer flat, 16 Oct KL flat re-applied, new KL loop (bias and result)](fig/field43_summary_19oct.png)

### 4.5 Comparison of the approaches
- Zonal from zero: 113 nm, full clip used, noise-driven high-order commands.
- Interferometer flat: 54–56 nm field 43 with 1/5 of the stroke.
- Interferometer flat + KL loop on the SHS: 16–28 nm field 43 with ~40× less extra stroke than the zonal loop (log 20261016 §11).

## 5. Stability of the held flat

Method: `scripts/flat_stability_shs.py` holds a flat command (no updates), and every 30 s records SHS fields 42/43, Zernikes Z1–Z8 and Z11, and the Thor temperature / humidity (log 20261019 recheck; log 20261021 §1).

| | Night 19–20 Oct | Day 20 Oct |
|---|---|---|
| Run folder | `20261019_173552_flat_stability` | `20261020_101737_flat_stability` |
| Flat held | 19 Oct KL flat (absmax 0.0576) | 20 Oct KL flat |
| Time (CEST) | 19 Oct 17:36 → 20 Oct 01:35, 8.0 h | 20 Oct 10:17 → 17:54, 7.62 h |
| Samples | 960/960 | 915/916 (1 SHS TCP drop) |
| Pre-run check, field 43 | 18.3 nm | 24.9 nm |
| Field 43 mean ± std | 31.1 ± 7.2 nm | **21.7 ± 2.6 nm** |
| Min / max | 15.9 / 64.3 nm | 16.5 / 49.4 nm |
| First / last sample | 17.0 / 33.6 nm | 28.2 / 33.1 nm |
| Mean first 2 h / last 2 h | 22.9 / 35.3 nm | 21.4 / 21.8 nm |
| Temperature range (mean of sensors) | 0.86 K | 0.34 K |
| Z4 std / sample-to-sample noise | 9.3 / 6.0 nm | 4.7 / 4.0 nm |
| Z4 vs temperature | r = +0.64, ~29 nm/K | r ~ 0 |
| Z2 drift | 10 nm/h | 38 nm/h (r = +0.54 with T) |
| Field 43 std after averaging 20 samples (10 min) | 5.4 nm | 0.6 nm |

Sources: log 20261020 overnight; log 20261020 day §2; log 20261021 §1 (per-Zernike re-analysis).

Reading:
- **Day**: white-noise limited; the mean stays at ~22 nm for 7.6 h.
- **Night**: a real focus drift correlated with the room temperature (falling ~0.6 °C over the run), raising field 43 from ~17–20 nm to ~30–40 nm. The DM was not reset during the run, so the drift is relay + SHS + environment at a fixed command (log 20261020 overnight).
- The 20 Oct flat re-applied on 21 Oct 11:57 gave field 43 87 nm with Z4 +88 nm, and 161 nm at 12:58 after bench checks: the bench had moved (tip/tilt ~2 µm, focus, astigmatism, coma), so these are not DM-stability values (log 20261021 §2.4, §2.5).
- Relevance for the MAIT tests (log 20261021 §1): T-07 (REF WFE, drift ≤ 5 nm) is met in the daytime run, not at night; T-22 (focus stable to ≤ 3 nm) is not demonstrated (day Z4 std 4.7 nm, at the noise level).

![Night run: field 43 RMS and mean room temperature, 19–20 Oct](fig/stability_night_f43_temp.png)

![Day run: field 43, Z4/Z5/Z8 and mean room temperature, 20 Oct](fig/stability_day_f43_zernike_temp.png)

![Z4 vs mean room temperature, night (+29 nm/K, r = 0.64) and day (no correlation)](fig/stability_z4_vs_temperature.png)

**New relay, 30 Oct (one hour, GC flat held)** (log 20261030 §7): `scripts/flat_stability_shs.py` with no SHSWorks setup loaded and no automatic re-flatten, 120 samples every 30 s.
- Field 43 = **101 ± 9 nm**, no drift (-1.4 nm/h). The level includes the uncorrected part (holed-flat stress, GC-vs-SHS non-common astigmatism, section 6.5).
- Z4 and Z5 drift by about **-12 / +12 nm/h**, significant over the hour (slope error ~3 nm/h, own fit). Consistent with the settling after the power-on seen in the A/B/A of the same day.
- **The noise per sample is ~10 nm, against 2.6 nm on 20 Oct.** Probable cause: the attenuated HeNe leaves little light on the SHS.
- The Thor (192.168.34.134) answered only in the last 8 minutes (24.53-24.55 °C): no temperature correlation in this run.
- A day / night run with full flux on the SHS is still to be done.

![Stability of the GC flat, 30 Oct](fig/stability_20261030.png)

## 6. DM in the modified relay (28–29 Oct)

Between 21 and 27 Oct the relay was re-aligned towards the F/17.7 design with a flat mirror (and a 23 mm ring) in the DM position (log 20261028 header). On 28 Oct the DM was put back.

### 6.1 Installation and starting flat (13:04 CET)
BAX699 installed in place of the flat and powered on; the 20 Oct KL flat (`20261020_101158_flat_cmd.fits`: min −0.0595, max +0.0444, rms 0.0258) held with `dm_hold.py` (log 20261028 §5). No SHS flatten was run in the new geometry.

### 6.2 Focal-plane sharpness optimisation on the GC1350 (14:09–14:26 CET)
Method: GC1350 at the output best focus (stage x = 3.3 mm), HeNe. For each KL mode of `bench/KL_20261015/KLCmd_1um.fits` the amplitude is scanned (9 values over ±0.15 µm RMS, then ±0.075 µm), sharpness S = sum(I²)/(sum I)² in ±32 px (normalised by total flux, so independent of exposure), parabola fit around the maximum. Modes 4 (focus), 2–3 (astigmatism), 7–8 (coma), 5–6 (trefoil); correlation of these KL modes with Zernikes on the actuator grid 0.66–0.95 (log 20261028 §6).
- **First pass** (`run_140929`): S **0.00026 → 0.025** (×98; up to 0.031 during the scans). Coefficients [µm RMS]: focus +0.113, astigmatism −0.018 / +0.047, coma +0.001 / +0.008, trefoil +0.005 / −0.002. The DM swap had moved the output focus; astigmatism is the main residual. The PSF shows an Airy core with the first ring (log 20261028 §6).
- Diffraction-limited S for F/15.82, 632.8 nm, 4.65 µm pixels is 0.067 (central obscuration 0.15) / 0.060 (0.25) — **own computation** (pixel-integrated Airy) — so measured/ideal ~0.4–0.5. This is not a Strehl ratio (apodisation, elliptical pupil, higher modes not optimised, jitter) (log 20261028 §6). Note: the F/15.82 reference belongs to the 23 mm ring and does not strictly apply to the DM membrane as stop (log 20261028 §7, correction at 14:35).
- **Second pass** (`run_141440`, modes 4, 2, 3, 7, 8, 5, 6, 9–20, ±0.06): S 0.024 → 0.033, but S scatters by ~±15 % between consecutive measurements (vibration, people at the bench), so the gain is of the order of the noise. Corrections mostly < 0.01 µm; largest: astigmatism (mode 2) −0.031 µm, modes 12–13 +0.017 / +0.018 µm (log 20261028 §7).

![GC1350 PSF before (20 Oct KL flat) and after the sharpness optimisation, linear and log scale](fig/sharpness_psf_before_after.png)

![Sharpness vs KL mode amplitude, first optimisation pass (iterations 0 and 1)](fig/sharpness_scans.png)

### 6.3 Command of 28 Oct vs the previous flat (17:00 CET) — superseded by 6.5–6.7
| Command | min | max | rms | PtV | max abs / 0.3 |
|---|---|---|---|---|---|
| zero (stroke reference) | 0 | 0 | 0 | 0 | 0 |
| 20 Oct KL flat | −0.0595 | +0.0444 | 0.0258 | 0.104 | 0.20 |
| 28 Oct sharpness optimum (`run_141440/best_cmd.fits`) | −0.0516 | +0.0641 | 0.0238 | 0.116 | 0.21 |
| difference 28 Oct − 20 Oct | −0.0368 | +0.0666 | 0.0143 | 0.104 | — |

The difference lies entirely in the KL span: focus (KL 4) **+0.107**, astigmatism (KL 2 / 3) **−0.049 / +0.048**, coma, trefoil and higher < 0.01 (µm RMS of surface, section 3.2); tip/tilt not touched. The absolute commands do not project meaningfully on the KL basis (small singular values) and are given in command units only. No comparison with a factory flat is possible (section 2.2) (log 20261028 §13).

### 6.4 SHS view of the DM in the new relay (16:35–17:03 CET)
With the new DM mask (20.2 × 22.8 mm as given for the cut; 20–20.5 × 22–22.5 mm by the user's estimate of 29 Oct, to be confirmed by the mechanic, log 20261029 §15) and the sharpness-optimised command held (log 20261028 §11.3, §12):
- SHS pupil round (axis ratio 1.007), 37.93 lenslets.
- SHS Zernikes (Noll RMS, Zemax sign): Z4 +31, Z5 +20, Z6 −1, Z7 −25, Z8 −18, Z11 +13 nm. Field 43 was not reported.
- The central-hole shadow was decentred w.r.t. the pupil by ~+3 % of the pupil (~0.6 mm in the beam, own scaling) perpendicular to the plane of reflection (log 20261028 §12, §13, §14). On 29 Oct the DM went on a new mount, 0.63 mm lower, and was centred within 1 % (+0.6 % / +0.3 % at 15:30; log 20261029 §4; details in report `bench_alignment`).

### 6.5 SHS flat and cross measurements on three sensors (29 Oct)

Method (own design, `data/20261029/aberr/`; log 20261029 §5): the DM shape is common to the Alvium at the first focus (after OAP1 + DM + OAP2), the GC1350 at the output focus and the SHS (pellicle beam splitters). One command is optimised per sensor — **C_shs** (SHS KL loop), **C_gc** / **C_alv** (modal sharpness on that camera) — and each command is measured on all sensors, with the membrane (Fizeau) flat as "no correction". SR = peak-pixel fraction / that of a pixel-integrated Airy (own model; Alvium undersampled, λF = 1.57 px, less accurate); each camera at its best DM focus (KL 4 scan); SHS Zernikes = own Noll fit on the SHSWorks map.

- **C_shs** (15:55, bias = 28 Oct sharpness command, new IM, gain 0.5): **96.6 → 23.4 nm RMS** PTT removed, noise 18 nm; differs little from the bias (Δ rms 0.005, max 0.015). Saved as `bench/flat_shs_20261029.fits` (+ `.json`).
- Sharpness from C_shs: on the Alvium (SR 0.04 → 0.43) and in a first GC run almost only focus moved; this was a local optimum. With more flux and OD3 on the GC flange: **GC SR 0.18 → 0.80** in 2 iterations over 13 modes (KL4 −0.077, KL2 +0.019, KL3 +0.012, KL12 −0.011 µm; others < 0.005) → **C_gc**, saved as `bench/flat_gc_20261029.fits` (+ `.json`) (log 20261029 §7, §14).

| DM command | SHS w/o PTT + focus [nm] | SHS Z5 / Z6 / Z7 / Z8 [nm] | Alvium SR | GC SR | time, source |
|---|---|---|---|---|---|
| membrane flat (Fizeau) | 88–90 | +19…+29 / −61…−71 / −6…+6 / +20…+39 | **0.50–0.55** | 0.50 ± 0.04 | 16:05–16:30, §5–§7 |
| C_shs | 22–32 | ≤ 10 | 0.32–0.35 | 0.64 ± 0.03 | 16:05–16:30, §5–§7 |
| C_alv | 68–81 | −16…+4 / −22 / +10…+30 / +30…+42 | 0.42–0.45 | 0.72 ± 0.04 | 16:05–16:30, §5–§7 |
| C_gc | 62 | −8 / −40 / +18 / +18 | — | 0.84 ± 0.04 | 16:36, §7 |
| *end of day, after the mount tests and re-pointing:* | | | | | |
| membrane flat | 111 | +63 / −72 / −7 / +33 | 0.54 | 0.32 | 18:48, §14 |
| C_shs | 68 | +51 / −12 / +9 / +17 | 0.50 | 0.61 | 18:48, §14 |
| **C_gc** | 73 | +34 / −32 / +8 / +28 | **0.69** | **0.73** | 18:48, §14 |

Readings (log 20261029 §5–7, §13–14):
- *(Corrected 30 Oct.)* At 16:05-16:30 the Alvium was best with the membrane flat, which suggested that the first relay (fiber, OAP1, DM, OAP2) needs no DM correction. The final set at 18:48 contradicted it (C_gc: Alvium SR 0.69 against 0.54), and the interleaved A/B/A of 30 Oct below **refutes** it (register C-16 REFUTED). The non-focus correction (~90 nm WF at the output, mostly astigmatism) is common to GC and SHS; a further ~45 nm (mostly Z6) differs between GC and SHS (C_gc vs C_shs on the SHS), probably in the SHS arm (C-20).
- The OpticStudio sensitivity matrix gives no astigmatism from misalignments after the first focus; the mechanical tests point to **mount stress on the 45° holed flat** for the after-focus part, a hypothesis (C-25; report `bench_alignment`, section 8).
- At 18:48 C_shs no longer flattens the SHS (Z5 +51): the bench changed after 15:55 (teflon screw on the sphere, holed flat re-fixed, re-pointing). **C_gc is the best compromise** now. A new SHS flat is needed after the holed flat is re-mounted.
- Values taken with the flux reduced (16:11, SHS noise 74–84 nm) and with the modified SHSWorks software pupil mask (17:44–18:37, ~370 nm on any command) are not used for absolute SHS numbers (log 20261029 §6, §12–13).

![PSF for each DM command at its best DM focus: GC1350 (output focus, top) and Alvium (first focus, bottom), 29 Oct 16:12–16:36](fig/fig_psf_gallery.png)

![SHS wavefront, PTT + focus removed, for each DM command (own fit on the SHSWorks map)](fig/fig_shs_maps.png)

![GC1350 sharpness scans from the SHS flat, S vs KL amplitude, 2 iterations](fig/fig_gc_sharpness.png)

![Bench state at 18:50: the three commands on all sensors](fig/fig_bench_state_1850.png)

**Interleaved A/B/A, membrane flat vs GC flat (30 Oct, 13:03-13:06)** (log 20261030 §4; action A-4). Question: does the
GC flat also improve the first focus, i.e. does part of the correction arise before it? Script
`data/20261030/aberr/aberr_bench.py` (the 29 Oct script plus a GVSP packet-size renegotiation of the Alvium at open) ->
`data/20261030/aberr/measure_130328/result.json`; figure by `aba_summary.py`. Bench as left on 29 Oct, switched on again
by a colleague, attenuated HeNe, nothing moved by hand (log 20261030 §3). Commands `bench/flatPosition.fits` (fz) and
`bench/flat_gc_20261029.fits` (gc) in the order fz1 gc1 fz2 gc2 fz3 gc3; each camera at its best DM focus (KL4 scan);
20 frames per point; SR = own pixel-integrated Airy model, as above.

| | fz1 | gc1 | fz2 | gc2 | fz3 | gc3 | **fz mean** | **gc mean** |
|---|---|---|---|---|---|---|---|---|
| Alvium SR (first focus) | 0.494 | 0.689 | 0.492 | 0.648 | 0.524 | 0.652 | **0.50 ± 0.02** | **0.66 ± 0.02** |
| GC SR (output focus) | 0.301 | 0.699 | 0.318 | 0.717 | 0.342 | 0.734 | **0.32 ± 0.02** | **0.72 ± 0.02** |
| SHS, PTT + focus removed [nm] | 154 | 107 | 144 | 101 | 137 | 104 | 145 | 104 |

(± = standard deviation of the 3 repeats.)

- **The GC flat improves the first focus too, in all three pairs** (Alvium 0.50 → 0.66). The 29 Oct conclusion came from
  single, non-interleaved readings; it is refuted (C-16). This agrees with OpticStudio, where astigmatism arises only in
  the first relay (fiber, OAP1, DM, OAP2) (log 20261029 §6).
- Own estimate (Maréchal, σ = sqrt(-ln SR) λ / 2π with the absolute SR of the own model; order of magnitude only): the
  GC flat removes ~90 nm WF at the output (σ 107 → 58 nm, difference in quadrature); ~55 nm of it also at the first
  focus (σ 83 → 65 nm, ~53 nm in quadrature), so that part arises before the first focus; the remaining ~70 nm arises
  after it (C-31; log 20261030 §4, §6).
- With the membrane flat the SHS value fell by ~8 nm per repeat (154 → 144 → 137 nm): the DM or the bench was still
  settling after the power-on; the interleaving cancels this drift in the comparison.
- SHS with the membrane flat at 13:04: Z5 +99, Z6 -54, Z8 +51 nm, against +63 / -72 / +33 nm at 18:48 on 29 Oct: the
  bench changed overnight.

![Interleaved A/B/A, 30 Oct 13:04-13:06: SR on the Alvium (first focus) and on the GC1350 (output focus), and SHS WFE (PTT + focus removed), membrane flat (grey) vs GC flat (orange)](fig/aba_summary_20261030.png)

The figure shows the three pairs side by side: on both cameras every GC-flat point lies above its neighbouring
membrane-flat points, and on the SHS every GC-flat point lies below.

### 6.6 Stroke used relative to the membrane flat (29 Oct)

Own computation (`data/20261029/aberr/stroke_kl.py` → `stroke_kl.json`): Δcmd = command − `flatPosition.fits`, projected on the KL basis (µm RMS of surface on the full DM pupil); SHS WF via the 29 Oct IM (log 20261029 §5, §7, §14).

| command | max / rms Δcmd (normalised) | KL total | KL w/o PTT + focus | SHS WF via IM, w/o PTT + focus | main modes [µm] |
|---|---|---|---|---|---|
| C_shs | 0.068 / 0.017 | 0.133 µm | 0.066 µm | ~104 nm | KL4 +0.115, KL2 −0.052, KL12 +0.029 |
| C_alv | 0.018 / 0.007 | 0.088 µm | 0.053 µm | ~89 nm | KL4 −0.070, KL2 −0.034, KL12 +0.029 |
| **C_gc** | 0.032 / 0.009 | **0.062 µm** | **0.049 µm** | ~80 nm | KL4 +0.039, KL2 −0.033, KL3 +0.020, KL12 +0.018 |
| GC flat 28 Oct | 0.064 / 0.014 | 0.112 µm | 0.069 µm | ~104 nm | KL4 +0.089, KL2 −0.054, KL12 +0.025 |
| KL flat 20 Oct (old relay, flat mirror bench) | 0.009 / 0.003 | 0.036 µm | 0.031 µm | ~50 nm | — |

- The stroke used is small: < 7 % of the normalised range, ≤ 23 % of the 0.3 software clip.
- About half of it is **focus**, i.e. target placement, not optics: the SHS and the Alvium want opposite KL4 relative to the membrane flat (SHS ~1.1 mm from the GC conjugate; Alvium KL4 −0.05 to −0.13 µm), so the targets must be moved, not the fiber.
- The rest is mainly KL2 (astigmatism) and KL12.
- *(Added 30 Oct.)* The astigmatism part of the GC-flat correction (Z5 -39, Z6 +41 nm, 57 nm WF on the SHS via the IM;
  KL2 / KL3 0.033 / 0.020 µm of surface) could partly be taken over by aligning the first relay instead of the DM
  (~55 nm WF, own estimate, hypothesis C-32; log 20261030 §6): sensitivities, pointing-neutral pairs (fiber decentre +
  DM tilt) and the caveat on their sign are in report `bench_alignment`, section 8.5.

![DM stroke in KL modes relative to the membrane flat](fig/fig_stroke_kl.png)

**Stroke gain if the holed-flat stress were removed** (own computation, `fig_bench_state.py` → `stroke_gain_45deg.json`; log 20261029 §14). SHS Z5–Z11 with the DM on the membrane flat, DM surface = WF / 2:

| holed flat (45°) | RMS Z5–Z11 (WF) | DM surface needed |
|---|---|---|
| fixed (18:48) | 102 nm | **~51 nm** |
| resting (17:03–17:05, mean) | 33 nm | **~17 nm** |
| difference = mount stress (Z5 +47, Z6 −69, Z8 +13, Z10 −18 nm) | 88 nm | ~44 nm |

- Removing the stress would cut the low-order (non-focus) correction from **~51 to ~17 nm RMS of surface (about −2/3)**, consistent with the 49 nm in C_gc; the remaining ~17 nm (Z8, Z10, Z11 ~10–20 nm WF) is close to the SHS fit noise.
- Caveats: pointing differed at 17:03 (950 SHS points); the sphere was on the teflon screw in both states; the split sphere grub vs holed flat relies on the 16:59 step.

![Stroke gain: SHS Z5–Z11 with the holed flat fixed vs resting](fig/fig_stroke_gain_45deg.png)

### 6.7 Saved flats and state at the end of 29 Oct

| file | what | result |
|---|---|---|
| `bench/flatPosition.fits` | membrane flat (Fizeau, 15 Oct) | Alvium SR 0.54–0.55 on 29 Oct; 0.50 against 0.66 for the GC flat in the 30 Oct A/B/A (not the best at the first focus) |
| `bench/flat_shs_20261029.fits` (+ `.json`) | SHS KL loop, 15:55 | 23.4 nm on the SHS at 15:55; 68 nm at 18:48 (bench changed) |
| **`bench/flat_gc_20261029.fits`** (+ `.json`) | GC sharpness from the SHS flat, 16:35 (copy of `C_gc.fits`) | best compromise at 18:48: Alvium 0.69, GC 0.73, SHS 73 nm; 30 Oct A/B/A: Alvium 0.66, GC 0.72, SHS 104 nm |

Load with `tools/dm_flat.bat` (Browse) or `python scripts/dm_hold.py <file>`. At 18:57 the DM was reset to zero and released; bench switched off (log 20261029 §14–15).

*6 Nov: the recommended flat is now `bench/flat_shs_20261106.fits` (7.4, 7.6).*

## 7. DM -> SHS mapping, software rotation, SHS flat and Strehl with the laser diode (6 Nov)

*New on 6 Nov 2026 (log 20261106 §2, §5, §13, §15-16, §19; register C-47, C-49, C-53, C-54). Terms: glossary 2.5. No
field lens. The SHS used the frozen SHSWorks configuration of report `shs_repeatability` (Zernike fit up to Fringe
order 8 from 6 Nov, so trefoil and secondary terms are read).*

### 7.1 Method: reading a rotation from the cross-talk of a DM mode

**Question.** The SHS sees each DM astigmatism leak a little into the other one (5 Nov, C-49). Is that a rotation of the
DM pupil relative to the SHS lenslet grid, and by how much?

**Principle.** A Zernike pair of azimuthal order m varies around the pupil as cos(mφ) and sin(mφ). If the pattern the
DM writes is rotated by θ relative to the SHS axes, the SHS sees cos(m(φ − θ)) = cos(mθ) cos(mφ) + sin(mθ) sin(mφ):
the target term gets cos(mθ) of the signal and the partner term sin(mθ). So for one DM mode the cross-talk ratio
r = partner / target = tan(mθ), and θ = atan(r) / m. For the other member of the pair the sign of r is opposite.
Two consequences make the test specific:
- a rotation gives **the same θ for m = 1, 2 and 3**, with **opposite signs on the two members of a pair**;
- anything else that couples the two terms (e.g. a calibration error of a mode, a pupil shift) has no reason to do
  either. So for each pair the **rotation part** (r_cos − r_sin) / 2 and the **symmetric part** (r_cos + r_sin) / 2 are
  separated: the first is tan(mθ), the second is not a rotation.

Worked example (trefoil, 12:07, A = 120 nm): for DM mode 8 the A-B-A differences give partner / target = Z9 / Z10 =
r = −0.162; for mode 9, Z10 / Z9 = +0.149. Rotation part (−0.162 − 0.149) / 2 = −0.156, i.e. θ = atan(0.156) / 3 =
2.95°; symmetric part (−0.162 + 0.149) / 2 = −0.006 (`rot_compare.out`).

**Measurement** (`data/20261106/shs_diff/dm_diff.py`, the + − + − + test of report `shs_repeatability` 3.8): DM modes
3 (defocus), 4-5 (astigmatism), 6-7 (coma) and 8-9 (trefoil), A = 60 and 120 nm, 12 accepted SHS frames per state,
2 raw frames saved per state; SLS201 lamp, exposure 144 ms, spot gate 887 ± 1; 70 states, all valid (12:07-13:00).
The differences D1-D3 of each run give the response of every SHS term, with its standard error.

### 7.2 The rotation is 3.0°, the same for every azimuthal order, and the software removes it

**Conclusion first. The SHS sees the DM rotated by 3.0 ± 0.1°, the same for coma, astigmatism and trefoil; with the
DM command basis rotated in software by −3° the rotation part drops to 0.03-0.05° in all three orders. A symmetric
coupling of 0.6-0.9 % remains, which is not a rotation.**

Unrotated basis (12:07-13:00; log 20261106 §5b; `dm_diff_120712.out`). Angle θ = atan(r) / m for each mode, ± from the
standard errors; A = 120 nm (60 nm in brackets):

| pair (order m) | one mode | other mode | mean of the pair = rotation | half-difference = not a rotation |
|---|---|---|---|---|
| trefoil (3) | mode 8: −3.10 ± 0.06° (−3.54) | mode 9: +2.83 ± 0.06° (+2.86) | 2.97° | 0.14° |
| astigmatism (2) | mode 4: +2.72 ± 0.15° (+2.83) | mode 5: −3.15 ± 0.12° (−3.18) | 2.94° | 0.22° |
| coma (1) | mode 6: −4.05 ± 0.15° (−3.77) | mode 7: +2.28 ± 0.17° (+1.97) | 3.17° | 0.89° |

- **The three orders give 2.94-3.17°, with opposite signs within each pair as a rotation requires: θ = 3.0 ± 0.1°**
  (own reading; ± = spread of the three pair means).
- The DM sits on a tip/tilt stage whose tilt is a roll of the DM about its normal (user). A caliper reading of the
  stage edges (31.46 and 35.24 mm high, 110 mm apart) gives 1.97° (own arithmetic, asin(3.78 / 110)); the remaining
  ~1° comes from elsewhere (SHS clocking, fold geometry) or from the caliper reading (log 20261106 header, §5b).
- The trefoil modes are swapped (mode 8 = Noll Z9 moves SHS Z10, mode 9 moves Z9), as the transposition x ↔ y of the
  SHS image predicts (C-49).

**Correction in software** (log 20261106 §13). `relay_align.lab.dm_modes.rotate_basis(zc, alpha)` mixes the two rows of
each cos / sin pair of `bench/ZernikeCmd.fits` by the angle m α, which rotates every command pattern by α about the
pupil centre (focus and piston unchanged; tested on ideal Zernikes in `tests/test_dm_modes.py`). `dm_diff.py --rot −3`
uses the rotated basis. The criterion was written before the data: rotation |θ| < 0.3° for m = 1, 2, 3, response
ratios unchanged within 2 %.

1. Sign check (14:15, mode 8, 120 nm, 8 frames per state, `dm_diff_141541.out`): Z9 / Z10 = −0.006 ± 0.003, i.e.
   −0.11 ± 0.05°, against −3.10° unrotated: the sign α = −θ is right.
2. Full run (14:19-14:43, modes 4-9 at 120 nm, 12 frames per state, exposure 139 ms, all states valid;
   `dm_diff_141946.out`), compared with the unrotated run by `rot_compare.py` (`rot_compare.out`):

| pair (m) | rotation part, unrotated | rotation part, rotated by −3° | symmetric part, unrotated → rotated | full-amplitude ratio cos / sin, unrotated | ratio cos / sin, rotated |
|---|---|---|---|---|---|
| trefoil (3) | −0.156 = −2.95° | −0.002 = **−0.04°** | −0.006 → −0.006 | 1.111 / 1.108 | 1.125 / 1.120 |
| astigmatism (2) | +0.103 = +2.94° | +0.001 = **+0.03°** | −0.008 → −0.006 | 1.333 / 1.350 | 1.356 / 1.370 |
| coma (1) | −0.055 = −3.17° | −0.001 = **−0.05°** | −0.016 → −0.009 | 1.061 / 1.160 | 1.071 / 1.161 |

The table has one row per pair. The rotation part goes from ~3° to ≤ 0.05° in every order: criterion passed. The
symmetric part (0.6-0.9 % of the target) was there before and stays; read per mode as an angle it makes the coma show
−0.57 / −0.44°, which is why a per-mode criterion fails for coma while the rotation part passes. The ratios come out
0.1-1.8 % (mean +1.1 %) above the unrotated full amplitude, inside the 2 % criterion but all of the same sign; not
explained (the run was 2.5 h later, exposure 139 vs 144 ms). "Full amplitude" is used for the unrotated run because
there part of the response goes into the partner and the target alone reads low by cos(mθ), 1.2 % for trefoil.

**User decision (6 Nov, 17:46): no mechanical shim of the DM.** The −3° rotation is applied in software; the angle
holds for the current mechanics and is re-measured after the field lens with the same method (log 20261106 §17;
register A-13, A-31 superseded).

### 7.3 The response ratio depends on the radial order, reproducibly

**Conclusion first. The SHS reads a DM Zernike with a response ratio of ~1.34 for defocus and astigmatism, 1.06 / 1.16
for the two comas and ~1.10 for trefoil, the same as on 5 Nov, and linear between 60 and 120 nm within 1-2.5 %. Why it
is not 1, and not the same for all orders, is open (A-28).**

R = (weighted mean of the three A-B-A differences of the target term) / 2A, ± standard error (log 20261106 §5b):

| DM mode | SHS term it moves | R at 120 nm | R at 60 nm |
|---|---|---|---|
| 3 (defocus) | Z4 | −1.347 ± 0.007 | −1.380 ± 0.013 |
| 4 (astigmatism) | Z5 | −1.327 ± 0.007 | −1.306 ± 0.012 |
| 5 (astigmatism) | Z6 | +1.341 ± 0.006 | +1.330 ± 0.011 |
| 6 (coma) | Z8 | −1.058 ± 0.004 | −1.060 ± 0.006 |
| 7 (coma) | Z7 | −1.159 ± 0.003 | −1.173 ± 0.005 |
| 8 (trefoil, Noll Z9) | Z10 | +1.097 ± 0.004 | +1.084 ± 0.007 |
| 9 (trefoil, Noll Z10) | Z9 | +1.095 ± 0.003 | +1.107 ± 0.006 |

- Radial order 2 (defocus, astigmatism): 1.33-1.35, as on 5 Nov with the lamp (1.34 ± 0.02, C-47): reproducible across
  days. Radial order 3: coma 1.06 / 1.16 and trefoil 1.08-1.11.
- 60 nm vs 120 nm agree within 1-2.5 % (≤ 2.4 standard errors).
- Signs: −1 for Z4, Z5, Z7, Z8; +1 for Z6 and the two trefoils (C-49).
- The rotation is the same for all orders (7.2), so it does not explain the order dependence; with the rotated basis
  the coma cos / sin difference (1.07 / 1.16) is unchanged. Still to compare: `ZernikeCmd` against the interferometer on
  the same modes, and the SHS pupil mapping (A-28).

### 7.4 SHS flat with the laser diode

**Conclusion first. A KL loop on the SHS, started from the Fizeau flat with a new interaction matrix, lowers the SHS
wavefront from 57 to 25 nm RMS in a few iterations with a command change of at most 0.019; an interleaved A/B/A
confirms 59 → 24 nm. Saved as `bench/flat_shs_20261106.fits`.**

Bench (log 20261106 §15): laser diode 632 nm through the wheel at position 2 (OD 1.21); SHS frozen configuration,
exposure tuned at the bias to 0.72 of full scale (113.9 ms), shutter dark taken at that exposure before any evaluation.
Tool `data/20261106/shs_flat/kl_flatten_shs.py`, a day copy of `scripts/kl_flatten_shs.py` (4.4) that does not touch
the SHSWorks setup, sets the wheel, tunes the exposure and takes the dark, and saves the IM only in its run folder.
Run `data/20261106/20261106_173408_kl_flatten/` (17:34-17:43):
- bias = Fizeau flat; mask 710 SHS points (valid in 5 frames, eroded by one lenslet);
- new IM, 26 KL modes in 6 min, SVD 24 / 26 kept, condition number 9.7; responses 1.2-2.2 µm of wavefront per µm of KL,
  as on 29 Oct (KL 0-1 are tip / tilt, ~0.1 µm per µm after their removal);
- loop gain 0.5, wavefront before each step 66.6 → 34.5 → 26.6 → ... → 24.2 nm, stopped at iteration 7;
- **57.0 → 25.0 nm RMS** (piston / tip / tilt removed; noise of one map 10 nm); SHSWorks field 43 69.4 → 29.3 nm;
- command change from the Fizeau flat: max 0.019, RMS 0.0054 (normalised units).

![Figure 7.1. KL loop on the SHS with the laser diode, 6 Nov 17:34-17:43 (log 20261106 §15; run 20261106_173408_kl_flatten). Top left and centre: SHS wavefront in nm (piston, tip and tilt removed; same colour scale, red positive, blue negative) on the lenslet grid (axes in lenslets), at the Fizeau flat (57.0 nm RMS) and after the loop (25.0 nm RMS); the white disc in the centre is the shadow of the central hole. Top right: command change from the Fizeau flat on the 97 actuators (normalised units, colour bar; at most 0.019). Bottom left: singular values of the measured interaction matrix, the red line marks the 24 modes kept. Bottom centre: wavefront RMS measured before each loop step. Bottom right: SHS response of each KL mode in nm RMS per µm of KL (modes 0-1 are tip and tilt, removed). Conclusion: the loop converges in about 3 steps to the noise floor with a small command change; a local bump at lenslet (22, 25) remains.](fig/kl_loop_diode_20261106.png)

**A/B/A check** (`data/20261106/shs_flat/shs_aba.py` -> `shs_aba_174319.out/.png`): A = Fizeau flat, B = the new flat,
order A B A B A, 6 maps per state on one mask of 725 points, same exposure and dark.

| state | A | B | A | B | A |
|---|---|---|---|---|---|
| map RMS [nm], mean of 6 maps | 58.4 | 24.9 | 59.1 | 24.1 | 59.0 |

Noise of one map 8-11 nm. Own Noll fit on the mean maps (Z4-Z11): A has Z5 −29, Z6 −18, Z7 −22, Z8 −23, Z9 +8 nm; B has
every term within ±6 nm. The own fit has the opposite sign of the SHSWorks Zernikes (`zernike_sign −1` of
`ShsWorksSensor`), the magnitudes agree.

![Figure 7.2. A/B/A on the SHS with the laser diode, 6 Nov 17:43 (log 20261106 §15). (a) Mean SHS wavefront with the Fizeau flat (3 states × 6 maps), (b) with the new SHS flat (2 × 6 maps); nm, piston / tip / tilt removed, same colour scale, axes in lenslets. (c) Map RMS of the five states in time order A B A B A; error bars = noise of one map / √6. Conclusion: the new flat lowers the SHS wavefront from 59 to 24 nm RMS, reproducibly; what remains is small-scale, with the bump at lenslet (22, 25).](fig/shs_aba_fizeau_vs_shsflat_20261106.png)

### 7.5 Strehl ratio at both foci: Fizeau flat vs SHS flat

**Conclusion first. The SHS flat raises the Strehl ratio at both foci in an interleaved A/B/A with the laser diode:
GC1350 (output focus) 0.61 → 0.66, Alvium (intermediate focus) 0.58 → 0.62 at 632 nm, own SR model; the difference
is the same at any assumed wavelength between 632 and 680 nm.**

Method (log 20261106 §16; `data/20261106/strehl/strehl_ab.py`, on a day copy of the 3 Nov `aberr_bench.py` that keeps
complete camera frames only and sets the Alvium link): A = Fizeau flat, B = `bench/flat_shs_20261106.fits`, order
A B A B A on each camera. For each state: (1) DM focus scan (KL 4) to the sharpest image, so each command is compared at
its own best focus; (2) exposure set for a peak of 0.45-0.75 of full scale; (3) 20 frames and a 10-frame shutter dark at
the same exposure and window, subtracted; (4) SR of each frame with the own model (glossary 2.5). Wheel at position 2
for the GC, 4 for the Alvium; GC stage focus first scanned with B: best at x = 5.785 mm. No saturated pixel in any
state. The live run assumed 650 nm; `strehl_lambda.py` recomputed every frame at 632 nm (the diode wavelength, given by
the user at 17:46) and at 0.65 / 0.68 µm.

| camera | Fizeau flat A (3 states) | SHS flat B (2 states) | B − A |
|---|---|---|---|
| GC1350, output focus | 0.600, 0.617, 0.623 → **0.613** | 0.674, 0.653 → **0.663** | +0.05 |
| Alvium, intermediate focus | 0.568, 0.579, 0.580 → **0.576** | 0.613, 0.619 → **0.616** | +0.04 |

Each entry is the mean SR of the 20 frames of one state at 632 nm. The frame-to-frame standard deviation is 0.03-0.07 on
the GC (laser noise on 0.5 ms frames) and 0.01 on the Alvium. At 650 / 680 nm the values are 0.64 → 0.70 / 0.69 → 0.75
(GC) and 0.60 → 0.64 / 0.65 → 0.69 (Alvium): the absolute SR moves by ~+0.04 per +20 nm, the difference B − A does not.

![Figure 7.3. Strehl ratio of every state in time order (A = Fizeau flat, B = SHS flat of 6 Nov), each the mean of 20 dark-subtracted frames at its own best DM focus; error bars = standard deviation of the 20 frames (not of the mean). Colours: SR computed assuming 632 nm (red, the diode), 650 nm (orange), 680 nm (green). (a) GC1350 at the output focus, stage at 5.785 mm, wheel position 2; (b) Alvium at the intermediate focus, wheel position 4. Laser diode, 6 Nov 17:46-17:48 (log 20261106 §16). Conclusion: every B state is above both neighbouring A states on both cameras, at every assumed wavelength: by 0.05 (GC) and 0.04 (Alvium).](fig/strehl_aba_20261106.png)

![Figure 7.4. Mean PSF of 20 dark-subtracted frames, log10 of intensity / peak (colour bar), axes in units of λF at 632 nm, first A and first B state of the run. (a, b) GC1350 output focus with the Fizeau flat (SR 0.60) and the SHS flat (SR 0.67); (c, d) Alvium intermediate focus with the Fizeau flat (SR 0.57) and the SHS flat (SR 0.61). What to see: at the GC the Fizeau flat has a halo extending to the lower right that the SHS flat removes; at the Alvium a triangular, trefoil-like halo is there with both flats. Conclusion: the SHS flat cleans the output PSF; a trefoil-like aberration remains at the intermediate focus.](fig/psf_fizeau_vs_shsflat_20261106.png)

- **Compared with 29-30 Oct (HeNe)**: then the SHS flat of 29 Oct degraded the Alvium (0.32-0.50 against 0.50-0.55 with
  the membrane flat, 6.5); today it improves it. Today's correction is small (max 0.019 from the Fizeau flat against
  0.068 on 29 Oct), and the Fizeau flat itself is much better at the GC than on 30 Oct (0.61 against 0.32). The bench
  changed in between (relay, sources, mounts), so this is an observation, not a comparison of like with like.
- Limits: own SR model (F/# assumed at each focus, F 16.9 and 6.78, own scaling); one A/B/A; laser noise; the Alvium is
  undersampled (λF = 1.56 px at 632 nm), so its absolute SR is less accurate, as noted on 29 Oct.

### 7.6 Saved flats and state at the end of 6 Nov

| file | what | result |
|---|---|---|
| `bench/flatPosition.fits` | Fizeau (membrane) flat | SHS 59 nm, GC SR 0.61, Alvium 0.58 (6 Nov, diode) |
| **`bench/flat_shs_20261106.fits`** (+ `.json`) | SHS KL loop, laser diode, bias = Fizeau flat | **recommended**: SHS 24-25 nm, GC 0.66, Alvium 0.62 (6 Nov, diode) |
| `bench/flat_gc_20261029.fits`, `bench/flat_shs_20261029.fits` | flats of 29 Oct | superseded (not re-measured on 6 Nov) |

At the end of the bench work the SHS flat was held by `data/20261106/20261106_174853_dm_hold/` (DM at zero
17:48:25-17:48:53 between the Strehl script and the new hold); at 18:09:46 the hold was stopped (DM reset to zero and
released) and at 18:10:21 the bench was switched off through the remote mains plug (log 20261106 §19-20). **Once the
bench is off, the DM cannot be switched on again until the user is on site.**

## 8. Open points

*6 Nov: first four items added (section 7); the rest as of 30 Oct.*
- **After the field lens** (register A-13; plan in log 20261106 §17): re-measure the DM -> SHS rotation with the
  unrotated basis and confirm the software correction (< 0.3°, method 7.1-7.2); new SHS flat with a new IM, A/B/A against
  `flat_shs_20261106`; GC focus and Strehl with F in the SR model set to the measured F/#.
- **Response ratio per radial order** (~1.34 for n = 2, 1.06-1.16 for n = 3; 7.3): compare `ZernikeCmd` with the
  interferometer on the same modes, and the SHS pupil mapping (register A-28). The +1.1 % of the rotated run and the
  symmetric coupling of 0.6-0.9 % (7.2) are not explained.
- **Source stability**: the laser diode drifts by up to ×1.6 in 30 min and jumps 5-9 % from frame to frame (register
  C-55, A-32); the SR of the GC on short exposures carries that noise.
- The local bump at SHS lenslet (22, 25) survives the KL loop (7.4): not investigated.
- SHS flatten in the new configuration: done on 29 Oct (`flat_shs_20261029`, new IM); **a new SHS flat is needed again** once the 45° holed flat has a stress-free mount and the bench is re-pointed (C_shs gave 68 nm at 18:48) (log 20261029 §14). *(6 Nov: a new SHS flat was made without the re-mount, 7.4.)*
- Expected after the holed-flat re-mount: non-focus DM correction ~17 nm RMS of surface instead of ~51 nm (6.6); verify with the SHS and both cameras.
- First-relay astigmatism (~55 nm WF): A/B test of a fiber decentre + DM tilt pair, after calibrating the orientation of the SHS axes in the OpticStudio frame (report `bench_alignment` 8.5; register A-16, A-17).
- Separate the GC vs SHS non-common astigmatism (~45 nm, Z6): rotate the OD3 on the GC flange by 90° and redo the GC sharpness; check the SHS f = 50 mm lens (log 20261029 §7). *(6 Nov: the OD3 is no longer on the GC flange, log 20261106 §6; not re-tested.)*
- Move the targets instead of using DM focus: SHS ~1.1 mm along the axis, camera 1 a few tenths of mm; directions not mapped (log 20261029 §7, §14).
- SHS absolute values on the new SHSWorks software pupil mask are not reliable (~370 nm on any command); the old mask is the reference (log 20261029 §13–14).
- Avoid double DM holders (dm_hold + GUI); the first to close resets the DM to zero (log 20261029 §11).
- The SHS KL IM of 20 Oct (`bench/kl_im_shs/`) is superseded by `data/20261029/aberr/kl_im_shs_20261029/`; re-measure after any pupil change.
- Factory flat `BAX699_bestFlat.4D` is on the 4D PC only; obtain it to quote stroke against it (log 20261014 §Open points; log 20261028 §13).
- Remove or relax the `max_cmd: 0.3` software clip (pending since 14 Oct; log 20261021 §3). Not limiting with the current KL flats (max abs 0.064).
- Night drift (Z4 ~29 nm/K): thermal control or periodic re-flattening before long MAIT measurements; add Z9/Z10, Z12–Z15, hole offset and robust statistics to the stability logger; map the Thor ports (log 20261021 §1, §3).
- Absolute SHS reference (F/3 sphere, MAIT §9.4.5) not confirmed: all WFE values above are relative to the SHS calibration (log 20261021 §1).
- `ZernikeCmd.fits` sign/axis mapping to the SHS (swapped tilt and coma, opposite defocus) must be taken into account by any code that mixes the two (log 20261016 §9.3).
- End of 29 Oct: no program holds the DM (reset to zero and released at 18:57); good flats `bench/flat_gc_20261029.fits` (best compromise) and `bench/flat_shs_20261029.fits` (log 20261029 §14–15).

## 9. Sources
Session logs in `logs/` of the repository:
- `20261014_dm_session.md` — first hardware test, zonal SHS loops (runs 1–5).
- `20261015_session.md` §1 — interferometric flat and ZernikeCmd received; `dm_hold.py`.
- `20261016_iff_flat_session.md` — interferometer flat checks, SDK lifecycle, ZernikeCmd cross-check (§9), KL basis (§10), first KL loop (§11).
- `20261019_iff_flat_shs_recheck.md` — re-check of the flats and KL loop of 19 Oct; KL loop of 20 Oct.
- `20261019_shs_wfe_summary.md` — rigid flat vs interferometer flat vs KL loop.
- `20261020_flat_stability_session.md` — overnight stability run.
- `20261020_100652_flat_stability_session.md`, `20261020_101737_flat_stability_session.md` — short run (stopped) and auto-stub of the day run.
- `20261020_day_flat_stability_session.md` — KL loop and daytime stability, 20 Oct.
- `20261021_session.md` §1, §2.2–§2.5, §3 — per-Zernike stability analysis; flat re-applied, bench moved.
- `20261028_session.md` §5, §6, §7, §12, §13, §14 — DM back in the relay, sharpness optimisation, command comparison.
- `20261029_session.md` §1–3, §5–8, §11, §13–15 — KL units, new SHS IM and flat, cross measurements on SHS / GC1350 / Alvium, stroke vs the membrane flat, mount stress and stroke gain, double DM holder, saved flats.
- `20261030_session.md` §3 (bench state at 13:00), §4 (interleaved A/B/A membrane flat vs GC flat), §6 (first-relay share of the correction).
- `20261106_session.md` §2 (Zernike order 8), §5 (differential test with trefoil, rotation), §13 (software rotation), §15 (SHS flat with the laser diode, user decisions), §16 (Strehl A/B/A), §17 (plan after the field lens), §19-20 (end state, shutdown).

Data (6 Nov): `data/20261106/shs_diff/` (`dm_diff.py` -> `dm_diff_120712`, `dm_diff_141541`, `dm_diff_141946` `.json/.out`, console `dm_diff_run1.txt`, `dm_diff_rot_*.txt`; `rot_compare.py` -> `rot_compare.out`), `data/20261106/shs_flat/` (`kl_flatten_shs.py`, `shs_aba.py` -> `shs_aba_174319.*`), `data/20261106/20261106_173408_kl_flatten/`, `data/20261106/strehl/` (`strehl_ab.py`, `aberr_bench.py`, `strehl_lambda.py`, `psf_figure.py`, run `strehl_174601/`), DM holds `data/20261106/*_dm_hold/`; code `relay_align/lab/dm_modes.py`, `tests/test_dm_modes.py`; flat `bench/flat_shs_20261106.fits` (+ `.json`).

Data: run folders under `data/20261014/` … `data/20261029/` as named above (29 Oct: `data/20261029/aberr/`, `20261029_155552_kl_flatten`; 30 Oct: `data/20261030/aberr/`); DM calibration inputs in `bench/` (`flatPosition.fits`, `ZernikeCmd.fits`, `KL_20261015/`, `kl_im_shs/`, `flat_shs_20261029.*`, `flat_gc_20261029.*`).
