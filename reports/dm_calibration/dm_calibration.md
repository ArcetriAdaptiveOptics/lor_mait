# DM BAX699 (ALPAO DM97-25): calibration, flattening on the SHS and stability
*Report — status 26 Nov 2026 · sources: session logs 14 Oct – 26 Nov 2026 · prepared with Claude (Anthropic) from the bench logs*

*26 Nov 2026 (log 20261126 §3, §5.3, §6b): section 7.8 extended. Two more lamp runs at -3.4° give a residual rotation of +0.37° and +0.07° (four lamp runs: +0.24 on average): **the re-alignment of 25 Nov did not change the DM-SHS rotation; -3.4° is kept, optimum between -3.3° and -3.7°.** The HeNe value of 25 Nov (+0.87°) stays **unexplained** (outvoted by the lamp runs, not explained); two HeNe repeats on 26 Nov gave no result and an undecided +0.51 ± 0.19°. The SHS evaluation mask was re-centred by the user (26 Nov, 13:55).*

*25 Nov 2026 (logs 20261118 §8, 20261125 §2): new section 7.8. After the SHS / GC swap the software rotation is **-3.4°** (was +3.0°): it reduces the astigmatism leak from 24 % to about 1 %; the best angle is about -3.5° (between -3.3° and -3.7°); a HeNe run after the fibre re-alignment read a larger residual, not yet understood.*

*11 Nov 2026 (evening, writing session): new section 7.7, the DM used as a known test signal for the SHS on 5 Nov ("+ − + − +" test, HeNe and lamp; Figures 7.14-7.15), moved here unchanged in substance from report `shs_repeatability` (former §3.8, §4.7-4.9) after the review `review/review_20261111_shs_repeatability.md` (R-20261111-06). No number changed. Glossary pointers to the old sections updated.*

*11 Nov 2026 (log 20261111 §6): new section 7.3.9, the bench test of the sub-pupil with a commanded tilt. The SHS reads 1.67 (Noll 2) and 1.62 (Noll 3) per nm commanded, inside the range predicted on 7 Nov (1.56-1.70); the value without sub-pupil (1.9-2.0) is excluded. The test as designed in advance (120 nm) was inconclusive and the amplitude was raised to 480 nm after seeing it, so the claim stays partial (C-58); the test with a focus or spherical command is still to do.*

*7 Nov 2026 (log 20261107 §1-5, analysis of stored data; the bench was off): **correction of the DM units** — the commands sent to the BAX699 (`bench/ZernikeCmd.fits`, the KL basis, the IMCube) are in metres of mirror **surface**, not of wavefront (user, 7 Nov); the glossary (2.5) said "per m of wavefront" while 3.2 said "surface": both now say surface, and every "nm commanded" in this report is nm of mirror surface on the full Fizeau pupil (register C-59). **Section 7.3 rewritten**: the response ratio per radial order (~1.34 for defocus and astigmatism, ~1.1 for coma and trefoil) is explained by the SHS fitting its Zernikes on a disk about 0.82-0.85 times the size of the pupil the DM commands are defined on, and the common factor ~2 by the reflection (surface -> wavefront) (C-58, C-59; residuals C-60); the 6 Nov statement "why it is not 1, and not the same for all orders, is open" is superseded. New glossary 2.6; figures renumbered (new Figures 7.1-7.7 in 7.3; the former 7.1-7.4 are now 7.8-7.11). Summary (1), 3.2, 3.3 and open points (8) updated. The IMCube is not in `bench/` as 3.2 implied: it is in the user's Downloads folder (3.2).* *8 Nov 2026: IMCube copied into `bench/IM_20261015_134515/` (log 20261108 §3).*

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
- **KL basis units** (29 Oct): `KLCmd_1um.fits` = 1 µm RMS of DM **surface** (the SHS sees 1.6–1.8 µm RMS WF per µm of KL; own inference, log 20261029 §5). *7 Nov: confirmed by the user for every command to the BAX699, `ZernikeCmd.fits` included (log 20261107 §3; register C-59).*
- **SHS flatten in the new relay** (29 Oct, new SHS KL IM, 26 modes): **96.6 → 23.4 nm RMS** (PTT removed), saved as `bench/flat_shs_20261029.fits` (log 20261029 §5, §6).
- **Where the DM correction is needed** *(corrected 30 Oct: the 29 Oct wording "the first focus is best with the membrane flat" is refuted)*. In an interleaved A/B/A on 30 Oct the GC flat beat the membrane flat at **both** foci in all three pairs: Alvium (first focus) SR **0.50 ± 0.02 → 0.66 ± 0.02**, GC (output) **0.32 ± 0.02 → 0.72 ± 0.02** (own SR model; log 20261030 §4). Own Maréchal split: of the ~90 nm WF the GC flat removes at the output, ~55 nm (mostly astigmatism) arises in the first relay and ~70 nm after the first focus (register C-31). Most of the after-focus part is attributed to mount stress on the 45° holed flat, a hypothesis not yet separated from a sphere screw change (C-25); removing it would cut the non-focus correction from ~51 to ~17 nm RMS of surface (own computation; log 20261029 §5–8, §14).
- **Best compromise at the end of 29 Oct, confirmed on 30 Oct (A/B/A)** *(superseded on 6 Nov by `bench/flat_shs_20261106.fits`, section 7.4; register C-19 SUPERSEDED)*: GC-sharpness flat `bench/flat_gc_20261029.fits`, Alvium SR 0.69 / GC SR 0.73, only 62 nm RMS surface of KL stroke relative to the membrane flat (49 nm without PTT + focus), max Δcmd 0.032 (log 20261029 §14). The 28 Oct sharpness command (section 6.3) is superseded.

- **6 Nov 2026 (section 7).** *(Added 6 Nov.)* The SHS sees the DM transposed, with sign −1 and rotated by **3.0 ± 0.1°**, the same for coma, astigmatism and trefoil; rotating the DM command basis in software by −3° (`relay_align.lab.dm_modes.rotate_basis(zc, -3)`) leaves 0.03-0.05° (7.2). The SHS reads a DM Zernike with a response ratio that depends on its radial order, the same as on 5 Nov: ~1.34 (defocus, astigmatism), 1.06 / 1.16 (coma), 1.08-1.11 (trefoil) (7.3). **New recommended flat `bench/flat_shs_20261106.fits`**: SHS 59 → 25 nm RMS (piston, tip, tilt removed) with a command change of at most 0.019 from the Fizeau flat; Strehl ratio at 632 nm GC 0.61 → 0.66, Alvium 0.58 → 0.62 (own SR model, interleaved A/B/A) (7.4-7.5).

- **7 Nov 2026 (section 7.3, stored data only).** *(Added 7 Nov.)* **Why the response ratio depends on the radial order.** The `ZernikeCmd` rows are exact Zernikes of the full pupil seen by the interferometer, while the SHS fits its Zernikes on its 2.6 mm mask, which corresponds to a concentric disk of relative radius **k ≈ 0.82-0.85** of that pupil. A Zernike of radial order n seen on such a disk reads k^n of its amplitude, and a coma also produces tilt. Three estimates on the 6 Nov data agree (k = 0.82-0.84 from the ratio of the orders, from the tilt produced by coma, and consistent with the beam geometry), and the 29 Oct KL interaction matrix, predicted with nothing adjusted, gives the same pupil size on the SHS (radius 1.575 mm against 1.56-1.58 mm). The common factor left, c ≈ 1.96-2.03, is the reflection: commands are in mirror surface, the SHS reads wavefront (user, 7 Nov). A ~3 % gain gap, a ~4 % difference between the two axes and a small decentre remain open; the independent reviewer judged the explanation "plausible, to be verified" and a commanded tilt on the bench (expected −1.59 / −1.65) is the deciding test (register C-58, C-59, C-60; A-28, A-33, A-34).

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
| **DM mode** | one row of `bench/ZernikeCmd.fits`: the command that produces one Noll Zernike on the interferometer (rows 1-10 = Z1-Z10: 3 defocus, 4-5 astigmatism, 6-7 coma, 8-9 trefoil), defined on the full Fizeau pupil (7.3) | per m RMS of mirror **surface**. **Correction (7 Nov 2026):** was "per m of wavefront", which contradicted 3.2; the user confirmed that all BAX699 commands are in surface units (log 20261107 §3, C-59); the reflected wavefront is 2 × the surface |
| **azimuthal order m** | the number of times a Zernike repeats around the pupil: coma m = 1, astigmatism m = 2, trefoil m = 3; each comes as a cos / sin pair | – |
| **target term, partner term** | the SHS Zernike that a DM mode should move (e.g. Z5 for astigmatism), and the other member of the same pair (Z6) | – |
| **+ − + − + test** | five SHS states with the flat plus / minus A of one DM mode; the three inner states give three estimates of the response to a step of 2A, free of the static wavefront and of a linear drift (7.7.1) | 12 frames per state |
| **response ratio R** | SHS coefficient change (nm of wavefront) / DM amplitude commanded (nm of mirror surface, see DM mode) (called "gain" in the register and the scripts) | nm / nm |
| **full amplitude** | sqrt(target² + partner²) / 2A: the response including the part that leaks into the partner | dimensionless |
| **cross-talk ratio r** | change of the partner term / change of the target term for one DM mode | dimensionless |
| **rotation part, symmetric part** | for a cos / sin pair: (r_cos − r_sin) / 2 and (r_cos + r_sin) / 2 (7.1) | dimensionless or deg |
| **rotate_basis** | `relay_align.lab.dm_modes.rotate_basis(zc, alpha)`: each cos / sin pair of order m mixed by the angle m α, i.e. the command patterns rotated by α about the pupil centre; focus unchanged | deg |
| **KL loop, IM** | the SHS flattening loop on 26 Karhunen-Loève modes (4.4); IM = interaction matrix, the SHS response to each mode measured by push-pull | – |
| **map RMS** | RMS of the SHS wavefront map on a fixed set of lenslets, piston / tip / tilt removed in our software | nm of wavefront |
| **Strehl ratio (SR), own model** | peak fraction of the PSF (peak pixel / total flux in the window) divided by that of a pixel-integrated Airy pattern with the central obscuration, at the same sub-pixel position; assumes the F/# at each focus (F 16.9 at the GC, 6.78 at the Alvium, own scaling) and the wavelength | 0-1 |
| **A/B/A** | interleaved comparison A B A B A of two DM commands: a drift affects A and B alike and cancels in the difference | – |
| **best DM focus** | before each SR reading the DM focus mode (KL 4) is scanned and set to the sharpest image, so that each camera is compared at its own focus | µm of KL |
| **laser diode** | the 632 nm source used since 6 Nov 16:20 (user), through the fibre and the filter wheel; flux noise 5-9 % from frame to frame (register C-55; report `shs_repeatability` Appendix A.6) | – |
| **wheel position** | FW102C filter wheel: position 2 = OD 1.21 (GC and SHS), position 4 for the Alvium | – |

### 2.6 Terms used in section 7.3 (glossary, 7 Nov)

| term | meaning | unit / value |
|---|---|---|
| **mirror surface, wavefront** | the DM changes the height of its surface; on reflection the optical path changes by twice that height, so 1 nm of surface = 2 nm of wavefront (at normal incidence; at the 15° incidence on the DM it would be 2 cos 15° = 1.93, own arithmetic, not separated in these data, 7.3.8) | nm |
| **Fizeau pupil** (calibration pupil) | the disk of valid pixels on which the interferometer measured the DM on 15 Oct (46022 pixels, equivalent radius 121.0 px, about 8.8 actuator pitches across); `ZernikeCmd.fits` and the KL basis are defined on it | – |
| **IMCube** | the interferometer interaction matrix of 15 Oct: one surface map per Hadamard pattern of the 97 actuators (440 × 440 px each), from which `ZernikeCmd` and the KL basis were computed; file copied on 8 Nov into `bench/IM_20261015_134515/` (3.2) | m of surface per unit command |
| **SHS mask** (fit disk) | the fixed 2.600 mm circle on the SHS on which SHSWorks fits its Zernikes (frozen configuration, report `shs_repeatability`) | mm |
| **radial order n** | the power of the radius in the highest term of a Zernike: n = 2 for defocus and astigmatism, n = 3 for coma and trefoil, n = 4 for spherical | – |
| **sub-pupil ratio k** | radius of the SHS fit disk divided by the radius of the pupil on which the commands are defined, both measured in the same plane; k = 1 means the same pupil, k < 1 that the SHS looks at a central part only | dimensionless |
| **common gain c** | what is left of the response ratio after the factor k^n is removed: R_n = c k^n; c = 2 would mean "commands in surface, SHS in wavefront" with no other scale error | dimensionless |
| **R_2, R_3** | mean absolute response ratio of the radial order 2 modes (defocus, astigmatism) and of the radial order 3 modes (coma, trefoil) | nm / nm |
| **pupil radius on the SHS** | the radius the Fizeau pupil would have if imaged on the SHS: 1.300 mm / k | mm |
| **own slope fit** | our own spot centroiding of the raw SHS frames and least-squares fit of Zernike gradients (Noll Z2-Z28) on the same 2.6 mm mask; needed because the SHSWorks coefficients stored in the runs have no tilt | – |
| **anamorphic model** | the sub-pupil model with a different k along the two SHS axes (k_u along SHS x, k_v along SHS y), a decentre of the disk and a tilt offset per run, fitted to all modes at once | – |
| **χ²/dof** | sum of the squared residuals, each divided by its variance, divided by the number of degrees of freedom; about 1 if the model explains the data within the noise | – |
| **KL interaction matrix (IM)** | the SHS wavefront map measured for 1 µm of each KL mode by push-pull, one column per mode, in nm of wavefront per µm of KL surface (3.4) | nm / µm |
| **map residual / signal** | RMS of (measured − predicted) over all points of all IM columns, divided by the RMS of the measured columns; the value expected from the measurement noise alone is given next to it | – |
| **lenslet averaging** | each SHS lenslet (75 µm square) measures the mean slope over its area, and SHSWorks rebuilds the map from these slopes ("zonal" reconstruction; Southwell and Fried are two standard ways of placing the slopes relative to the rebuilt points); fine structure is therefore smoothed | – |

## 3. Calibration

### 3.1 Zonal influence functions on the SHS (14 Oct)
Push-pull ±0.05 on each of the 97 actuators on the SHS, fixed mask of ~1700 lenslet points (log 20261014 §8):
- duration 929 s; median response 979 nm WF RMS per unit command (min 291, max 2527);
- truncated SVD (threshold 0.03): 75/97 modes kept, condition number 31.5.

A repeat after ~1 h of warm-up (run 4) showed the influence functions are **noise-limited**: peak 311 nm per 0.05 poke against ~21 nm noise per point (SNR ~14), core correlation 0.83 between runs (log 20261014 §10). With a condition number ~31 this IM noise maps into high-order "waffle" commands and clipped actuators. Averaging the two IMs (run 5) helped but did not remove the problem (log 20261014 §11).

### 3.2 Interferometric calibration (15 Oct, Arcetri / opticalib)
Files given by the user and stored in `bench/` (log 20261015 §1; log 20261016 §2, §9.2, §10):
- `flatPosition.fits`: 97 commands, CALDATA 20261015_134515, OPTCAM AccuFizAO. Range −0.0610 … +0.0397, PtV 0.1007, rms 0.0258, mean −0.0130; only 1 actuator above |0.05|.
- `ZernikeCmd.fits`: 10 × 97, each row is the command that produces 1 m of that Zernike on the interferometer (opticalib convention); for 1 µm divide by 10^6 (commands 0.07–0.23). Assumed Noll order Z1…Z10; spherical (Z11) is not included. *7 Nov: rebuilt from the IMCube, every row gives 1.000 µm RMS of its own Noll term (Noll RMS normalisation; overall sign −1 in the IMCube convention) on the full Fizeau pupil, with cross-terms below 0.5 % (`data/20261107/a28_subpupil/fizeau_pupil.py` -> `fizeau_pupil.out`; log 20261107 §2): the Noll order is confirmed, and the unit is mirror surface (C-59).*
- Hadamard interaction matrix `IMCube.fits` (same CALDATA), from which a **KL modal basis** was built with opticalib 2.2.5 (`make_modal_base`, basis "kl"): pupil 46022 pixels, 95 of 97 singular values kept (relative cutoff 10^-3), 96 modes, saved in `bench/KL_20261015/` (`KLCmd.fits`, and `KLCmd_1um.fits` = command per 1 µm RMS).
- **Units**: the IMCube comes from the user's Fizeau push-pull and is in metres of **surface**: 1 µm of KL is 1 µm RMS of DM surface. Evidence: the SHS response is 1.6–1.8 µm RMS of WF per µm of KL (~2×, the reflection factor; own inference, log 20261029 §5). All KL amplitudes in this report are surface.
  **Correction (7 Nov 2026).** The glossary (2.5) said that `ZernikeCmd.fits` is "per m of wavefront", which contradicted this paragraph. The user confirmed on 7 Nov that **every command to the BAX699 is in mirror surface units** (`ZernikeCmd`, KL basis, IMCube); the SHS, which reads wavefront, reads about 2 × the command once its smaller fit disk is accounted for (c = 1.96-2.03; log 20261107 §3; section 7.3; register C-59). Every "nm commanded" in this report is therefore nm of mirror surface on the full Fizeau pupil. That the KL responses are 1.6-1.8 rather than 2 is mostly the effect of that smaller disk (7.3.6).
- *Where the files are (7 Nov):* `flatPosition.fits`, `ZernikeCmd.fits` and the KL basis are in `bench/`; the **IMCube itself is not**: the 7 Nov scripts read it, with `cmd_matrix.fits`, from `C:/Users/labot/Downloads/BAX699_IM_20261015_134515-20261016T153621Z-1-001/20261015_134515/`, outside the repository. *8 Nov: copied, identical (same SHA-1), into `bench/IM_20261015_134515/`; the scripts now read it there and it goes to the LAS copy (log 20261108 §3).*
- Low-order KL modes are smooth; from about mode 43 the DM no longer reproduces the theoretical KL (produced RMS down to 0.34 of the target) and the command for 1 µm exceeds the ±0.3 clip.

### 3.3 Cross-check of the interferometer Zernike basis on the SHS (16 Oct)
Push-pull ±200 nm of each `ZernikeCmd` row on top of the interferometer flat, SHS Zernikes converted to Noll (log 20261016 §9.3). Gains nm(SHS)/nm(IF) are ~1.2–2.0 on the matched terms, with orientation differences between the two sensors *(7 Nov: nm(IF) is nm of mirror surface and nm(SHS) nm of wavefront, C-59; old relay and automatic SHS pupil, so the sub-pupil factor of 7.3 differs here and was not computed)*:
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

*New on 6 Nov 2026 (log 20261106 §2, §5, §13, §15-16, §19; register C-47, C-49, C-53, C-54); section 7.3 rewritten on
7 Nov 2026 (log 20261107 §1-5; C-58, C-59, C-60). Terms: glossary 2.5 and 2.6. No field lens. The SHS used the frozen SHSWorks configuration of report `shs_repeatability` (Zernike fit up to Fringe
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

**Measurement** (`data/20261106/shs_diff/dm_diff.py`, the + − + − + test of 7.7.1): DM modes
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

### 7.3 Response ratio per radial order: the SHS reads the DM on a smaller disk, and reads wavefront

*Rewritten on 7 Nov 2026 from log 20261107 §2-5 (analysis of stored data, bench off; register C-58, C-59, C-60, A-28,
A-33, A-34). The 6 Nov version ended with "why it is not 1, and not the same for all orders, is open (A-28)": that
sentence is superseded by 7.3.3-7.3.8. The measured ratios of 6 Nov (7.3.1) are unchanged. Terms: glossary 2.5 and
2.6.*

**Conclusion first. The SHS reads a DM Zernike ~1.34 times its commanded amplitude for defocus and astigmatism and
~1.1 times for coma and trefoil because of two plain effects: (1) the commands are defined on the full pupil seen by
the interferometer, while the SHS fits its Zernikes on its 2.6 mm mask, which is a concentric disk of about
k ≈ 0.82-0.85 of that pupil; a Zernike of radial order n seen on such a disk reads k^n of its amplitude, so order 3
loses more than order 2; (2) the commands are in mirror surface and the SHS reads wavefront, twice the surface. Three
estimates on the 6 Nov data agree, and the 29 Oct KL interaction matrix, a different data set, gives the same pupil
size on the SHS within about 1 %. A ~3 % gain gap, a ~4 % difference between the two axes and a small decentre are
not explained yet; the independent reviewer judged the whole "plausible, to be verified", and a commanded tilt on the
bench is the deciding test.**

#### 7.3.1 The measured ratios (6 Nov)

The SHS reads a DM Zernike with a response ratio of ~1.34 for defocus and astigmatism, 1.06 / 1.16 for the two comas
and ~1.10 for trefoil, the same as on 5 Nov, and linear between 60 and 120 nm within 1-2.5 %. R = (weighted mean of the
three A-B-A differences of the target term) / 2A, in nm of SHS wavefront per nm of commanded mirror surface (C-59),
± standard error (log 20261106 §5b):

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
  the coma cos / sin difference (1.07 / 1.16) is unchanged.
- *7 Nov:* the conversion of the SHSWorks Fringe coefficients to Noll is not the cause: a new test checks both bench
  converters against an independent numerical projection, to 1e-6 for every term they convert (`tests/test_conventions.py`,
  30 passed; log 20261107 §1).

#### 7.3.2 The question

Two things in 7.3.1 need a cause: the ratio is not 1, and it is not the same for all radial orders (A-28). On 5 Nov a
pupil-size mismatch had been discarded because "it would give n = 3 above n = 2" (C-47). That argument considered only
one direction, a measurement pupil *larger* than the calibration pupil. The question asked on 7 Nov (by the external
reviewer of the checks kit, at the user's request) is the other direction: is the disk on which the SHS fits its
Zernikes (the fixed 2.600 mm mask of the frozen configuration) *smaller* than the pupil on which the DM commands are
defined (log 20261107 §2)?

#### 7.3.3 Method: what a smaller disk does to a Zernike

**Step 1, the formula.** Take a Zernike defined on a pupil of radius 1 and look at it only on a concentric disk of
radius k < 1. Writing the shape in the coordinate ρ' = ρ / k of the smaller disk (ρ' = 1 at its edge) means replacing
ρ by k ρ' in the polynomial. The highest power of the radius, ρ^n, becomes k^n ρ'^n; the lower powers become lower-order
Zernikes of the same azimuthal order m. Concretely (Noll normalisation, own derivation checked numerically with
`zernike_tools.subpupil_matrix`; log 20261107 §2):

- defocus, Z4 = √3 (2ρ² − 1) → √3 (2k²ρ'² − 1) = **k² Z4** + √3 (k² − 1) (a piston, which the SHS removes);
- astigmatism, Z6 = √6 ρ² cos 2θ → **k² Z6**, nothing else; trefoil, √8 ρ³ cos 3θ → **k³**, nothing else;
- coma, Z8 = √8 (3ρ³ − 2ρ) cos θ → √8 (3k³ρ'³ − 2kρ') cos θ = k³ √8 (3ρ'³ − 2ρ') cos θ + √8 (2k³ − 2k) ρ' cos θ, and
  since tilt is Z2 = 2ρ cos θ:

  **Z8(kρ') = k³ Z8 + 2√2 (k³ − k) Z2.**

In words: on a smaller disk every Zernike looks weaker by k^n, so the higher the radial order the more it loses; and a
coma, whose shape is steeper at the edge than in the centre, looks partly like a tilt when only its centre is seen.

**Step 2, three ways to estimate k.**
- *From the two orders.* If the SHS reads R_n = c k^n (c = a common gain), then k = R_3 / R_2 and c = R_2³ / R_3².
  Worked example, run of 6 Nov 12:07 at 120 nm: R_2 = 1.338 (mean of three n = 2 modes), R_3 = 1.102 (mean of the four
  n = 3 modes) → k = 1.102 / 1.338 = 0.824, c = 1.338 / 0.824² = 1.97.
- *From the tilt made by a coma.* Dividing the two terms of the coma formula: **tilt / coma = 2√2 (1 − 1/k²)**. Both
  terms are measured on the same frames, so the common gain c cancels, and so do the global sign, the y flip and the
  transposition between DM and SHS. It is −1.38 at k = 0.82 and −0.61 at k = 0.9075. Worked example, 6 Nov 14:19,
  mode 6 at 120 nm: tilt +347.4 nm and coma −257.1 nm per 2A, ratio −1.351, so 1/k² = 1 + 1.351 / 2.828 = 1.478 and
  k = 0.823 (`subpupil_fit.out` §2).
- *From the geometry*, with no response data: k = (beam on the DM / Fizeau pupil) × (SHS mask / beam on the SHS). The
  beam on the DM is the mask calibration constant K divided by the F/# (K / F, report `output_fnumber`), the Fizeau
  pupil is 8.78 actuator pitches across (21.94 mm with the catalogue 2.5 mm pitch), and the mask / beam on the SHS is
  2.600 / 2.865 mm = 0.9075 (`subpupil_fit.out` §6).

**Step 3, the data** (no bench; scripts and outputs in `data/20261107/a28_subpupil/`). The two 6 Nov SLS201 differential
runs of 7.1-7.2: `data/20261106/shs_diff/dm_diff_120712.json` (unrotated basis, 120 and 60 nm) and `dm_diff_141946.json`
(basis rotated −3°, 120 nm): the SHSWorks coefficients Z4-Z13 (12 frames per state) and the two raw SHS frames saved per
state (`frames_120712/`, `frames_141946/`). The SHSWorks coefficients stored in the runs have no tilt, so the raw frames
were re-centroided (threshold 450, offset 10, 15 px window, as in the frozen configuration) and fitted with Noll
Z2-Z28 gradients on the same mask (`raw_slopes.py`; "own slope fit"). Our fit equals −1 × SHSWorks with y flipped, and
the two agree on the target terms within 0-5 % (`subpupil_fit.out` §0). `subpupil_fit.py` computes the three estimates
and fits the anamorphic model.

**Step 4, the method validated on a known case: what `ZernikeCmd` is.** `fizeau_pupil.py` rebuilds the surface that
each `ZernikeCmd` row makes from the 15 Oct interferometer IMCube. Every row gives 1.000 µm RMS of its own Noll term
on the full valid Fizeau pupil, with cross-terms below 0.5 % (`fizeau_pupil.out`). Refitted on smaller disks of the
Fizeau pupil, the coma rows follow the tilt / coma formula and the amplitudes follow ρ² and ρ³ exactly (Figure 7.1):
the formula and the fit code are right, and the rows are pure Zernikes of the full Fizeau pupil, which is therefore
the pupil k is measured against.

![Figure 7.1. What the DM Zernike commands are (log 20261107 §2; data/20261107/a28_subpupil/fizeau_pupil.py, 15 Oct interferometer IMCube). (a) Mirror surface made by 1 um of ZernikeCmd row 7 (Noll Z8, coma), in IMCube units (colour bar, um per um of the row; red positive, blue negative), on the Fizeau pupil (axes in interferometer pixels); black dots are the actuator centres, the black circle the Fizeau pupil (equivalent radius 121 px), the green dashed circle the beam on the DM assuming a 2.5 mm actuator pitch, the green dotted line the same beam stretched by 1/cos 15 deg in the plane of incidence (axis not known). (b) Tilt / coma of the two coma rows refitted on concentric disks of relative radius rho of the Fizeau pupil (blue dots row 7, orange squares row 6), against the prediction 2 sqrt2 (1 - 1/rho^2) (black line). (c) Amplitude of each row on the smaller disks, sign reversed (the rows come out with sign -1 in IMCube units), against rho^2 (solid line, n = 2 rows) and rho^3 (dashed line, n = 3 rows). Conclusion: the rows are exact Zernikes of the full Fizeau pupil, and a smaller disk changes them exactly as the formula of 7.3.3 says.](fig/a28_fizeau_pupil.png)

#### 7.3.4 Result: the 6 Nov ratios fit a disk of k ≈ 0.82-0.84

**The drop from order 2 to order 3 and the tilt produced by the comas give the same k, 0.82-0.84, and the beam
geometry is consistent with it; the common gain left is c ≈ 2** (`subpupil_fit.out`, `subpupil_fit.json`; log
20261107 §2):

| estimate | k | c | data and uncertainty |
|---|---|---|---|
| radial orders, R_n = c k^n (SHSWorks coefficients) | 0.824 / 0.826 / 0.821 (mean 0.8235) | 1.97 / 1.96 / 2.03 | 3 runs (12:07 120 nm, 12:07 60 nm, 14:19 120 nm); standard error 0.014-0.023 per run, from the spread of the modes inside one order |
| coma -> tilt (own slope fit), independent of c | 0.823-0.842, **mean 0.833 ± ~0.008** | – | 2 runs × 2 comas plus the 60 nm repeat (N = 6); measured tilt / coma −1.16 to −1.35 |
| geometry (beam on the DM = K / F against the Fizeau pupil, × mask / beam on the SHS 0.9075) | 0.77-0.88 (realistic range; the four computed variants give 0.80-0.875) | – | inputs: two mask calibrations K (differing by 2.8 %, C-09), catalogue 22.5 mm pupil or an uncertain actuator pitch in interferometer pixels (25.1-27.6 px) |
| anamorphic model (c, k_u, k_v, decentre, tilt offsets) | k_u 0.811, k_v 0.842 | 1.96 | all modes of both runs at once; χ²/dof = 746 / 87 |

A row is one way of estimating k; c is the common gain left after the k^n factor; ± is a standard error, its origin in
the last column.

![Figure 7.2. DM-to-SHS response ratio (absolute SHS Noll coefficient per nm of commanded surface) against the radial order n of the commanded ZernikeCmd row, SHSWorks coefficients, SLS201 lamp, 6 Nov (log 20261107 §2; data/20261107/a28_subpupil/subpupil_fit.py). Blue circles: 12:07 run at 120 nm; orange squares: 12:07 at 60 nm; green triangles: 14:19 run with the basis rotated by -3 deg, 120 nm (points shifted slightly sideways for visibility; the two coma values 1.07 and 1.16 are labelled). Black line: c k^n through the two orders (k = 0.823, c = 1.99); red dashed and dotted lines: k from the geometry (0.837) with c set at n = 2 or c = 2; green dash-dot line: what a calibration pupil equal to the illuminated beam would give (k = 0.907); black crosses: per-mode values of the anamorphic model. Conclusion: the ratio falls with n as a smaller fit disk predicts, and the green line, for a calibration pupil equal to the illuminated beam, is too flat.](fig/a28_ratio_vs_order.png)

![Figure 7.3. (a) Tilt produced by a commanded coma divided by the coma, both measured on the SHS by the own slope fit on the 2.6 mm mask, against the sub-pupil ratio k (log 20261107 §2; subpupil_fit.py, 6 Nov runs). Black curve: prediction 2 sqrt2 (1 - 1/k^2); blue lines and band: coma along SHS x (Z2 / Z8), the three runs, band = plus or minus one standard error of the A-B-A differences; orange: coma along SHS y (Z3 / Z7); black dotted line: k from the radial orders (0.823); pink band: geometric range 0.801-0.875; green dash-dot line: k if the calibration pupil were the illuminated beam (0.907). The measured ratios cross the prediction at k = 0.82-0.84, the same k as the orders. (b) Consistency check on the same frames: the slopes refitted on disks of radius R_f (horizontal axis, mm on the SHS); orange dots: k from tilt / coma; blue squares: k from the ratio of the orders; black line: the prediction k = 0.823 R_f / 1.30 mm; grey dotted line: the SHSWorks mask radius; green dash-dot line: the illuminated beam radius 1.433 mm (50 % edge). Both estimators grow in proportion to the fit radius and reach k = 1 at R_f ≈ 1.56-1.57 mm. Conclusion: the tilt from coma and the order ratio give the same disk size.](fig/a28_coma_tilt_vs_k.png)

What the data say (log 20261107 §2, with the reviewer's corrections):
- **k < 1 is established.** The sign and size of the tilt produced by coma are fixed inside one fit (global sign, y
  flip and transposition cancel in the ratio). A coma row has no tilt on the full Fizeau pupil (0.0009,
  `fizeau_pupil.out`), so the tilt can only come from the pupil scale. Drift cannot fake it: the non-coma modes show
  0.06-0.29 nm of tilt per nm, about 10 times less (δk ≈ ±0.01), and the ratio is similar at 60 and 120 nm. The
  direction considered on 5 Nov in C-47 (k > 1) would give R_3 > R_2 and a tilt of the opposite sign: **refuted**.
- The two response estimates (orders, coma -> tilt) are independent *estimators* on the *same frames*, not independent
  data; they agree (0.8235 against 0.833), and the tilt one does not need the same c for n = 2 and 3.
- **The commands are not defined on the illuminated beam.** If they were (k = mask / beam on the SHS = 0.9075), the
  order ratio R_2 / R_3 would be 1.102 against the measured 1.214, and tilt / coma −0.61 against the measured
  −1.16 to −1.35 (`subpupil_fit.out` §6). The Fizeau pupil, imaged on the SHS, has a radius of 1.300 mm / k = 1.56-1.58
  mm, about 1.10 times the illuminated beam (1.433 mm): the interferometer saw more of the membrane than the beam that
  passes the DM mask.
- The geometry is only *consistent* (0.77-0.88): its inputs include the catalogue membrane aperture and an uncertain
  actuator pitch in interferometer pixels.
- The coma split 1.07 / 1.16 is reproduced by an anamorphic scale k_v / k_u = 1.038, close to 1/cos 15° = 1.035 for the
  15° incidence on the DM; but that the plane of incidence maps to SHS y after the transposition and rotation is **not
  verified**, and the fit is incomplete (χ²/dof = 746 / 87; higher-order terms Z10-Z13 of 1-2.4 % unexplained). The
  remaining structure is visible in Figure 7.4.
- Terms of radial order n ≥ 4 in the response to n ≤ 3 commands are ≤ 2 % of the target: a sub-pupil cannot create
  them.

![Figure 7.4. DM-to-SHS response matrix: SHS Noll terms Z2-Z13 (rows) per nm of commanded difference 2A, for each DM mode (columns: m4, m5 astigmatism; m6, m7 coma along SHS x and y; m8, m9 trefoil; m3 defocus); 6 Nov 14:19 run with the basis rotated by -3 deg, plus the defocus of the 12:07 run, 120 nm (log 20261107 §2; subpupil_fit.py). Left: measured (own slope fit, SHS frame); middle: anamorphic sub-pupil model (c 1.96, k_u 0.811, k_v 0.842, plus decentre); right: measured minus model. Colour: red positive, blue negative, clipped at plus or minus 0.4; numbers printed on the larger cells. The model reproduces the large tilt from coma (Z2 from m6, Z3 from m7, about 1.4), the defocus leaking into Z6 and the small terms due to the decentre; what is left is mainly trefoil into astigmatism and terms of 1-2 % in Z10-Z13.](fig/a28_response_matrix.png)

#### 7.3.5 The common factor 2: commands are in mirror surface, the SHS reads wavefront

**The factor c ≈ 2 is the reflection on the mirror.** On 7 Nov the user confirmed that the commands sent to the BAX699
are in units of mirror surface (log 20261107 §3). A mirror whose surface moves by 1 nm changes the reflected wavefront
by 2 nm, so the SHS, which measures wavefront (SHSWorks set to wavefront, test-equipment factor 1), must read twice the
command: after the k^n factor it reads 1.96-2.03 by every method (7.3.4). The user's own criterion agrees: a 1 : 1
reading would mean the SHS reads surface; it reads about 2, so it reads wavefront. This closed the question Q-001 in
`notes/open_questions.md` and corrected the glossary of this report (2.5) and the bench recap of `CLAUDE.md`, which said
"per m of wavefront" (3.2; C-59). Every "nm commanded" in this report, in report `shs_repeatability` and in the register
is nm of mirror surface on the full Fizeau pupil, i.e. twice that in wavefront. c also contains the SHS slope gain: the
lenslet focal length (1.7018 mm) is used by SHSWorks and by our own fit alike, so their agreement does not test it.

#### 7.3.6 Check on other data: the 29 Oct KL interaction matrix gives the same pupil size

**Predicted from the 6 Nov results with nothing adjusted, the 29 Oct KL interaction matrix gives the same pupil
radius on the SHS: 1.575 mm, against 1.56-1.58 mm from the 6 Nov Zernike tests, within about 1 %** (log 20261107 §4).

*Why this is a real test.* The 29 Oct matrix differs from the 6 Nov tests in four ways: other commands (26 KL modes,
not Zernikes), another day and source (HeNe), a different SHS pupil (the automatic SHSWorks pupil, 2.69 mm used area,
not the fixed 2.6 mm mask), and full SHS wavefront maps instead of Zernike coefficients.

*Method* (`data/20261107/a28_kl_check/kl_check.py` -> `kl_check.out`, `kl_check.json`):
1. data: `data/20261029/20261029_155552_kl_flatten/im_pack/` (1003 SHS points, 26 KL modes, push-pull, 2 frames per
   state, HeNe; log 20261029 §5) and, as a second case, the 6 Nov 17:35 matrix
   `data/20261106/20261106_173408_kl_flatten/im_pack/` (710 points, laser diode, 2.35 mm used area; log 20261106 §15).
   Each column is an SHSWorks zonal wavefront map (piston, tip and tilt removed) in nm per µm of KL; the KL modes are
   1 µm RMS of mirror surface on the full Fizeau pupil (`bench/KL_20261015/KLCmd_1um.fits`);
2. prediction: the surface of each KL mode rebuilt from the 15 Oct IMCube, restricted to a disk of relative radius k,
   times c = 1.987, piston / tip / tilt removed as in the measured pipeline. For each matrix k = 0.8235 × (radius of its
   SHS used area / 1.300 mm), so only the pupil radius on the SHS from 6 Nov (1.579 mm) enters: the used-area radius
   cancels and the test is not circular;
3. orientation: the eight possible axis flips / swaps and rotations of −12° to +12° were tried with k fixed; the maps
   alone choose "transposed, rotated by −3°", as known from 7.2 (`kl_check.out` B);
4. comparison per mode (RMS response), map by map, and a free fit of k and c (weights 1 / column noise).

Results for KL 2-29 (N = 24 modes; KL 0-1 are tip and tilt, removed by the SHS processing):

| matrix | measured / predicted RMS per mode (mean, SD) | same with no smaller disk (k = 1) | map residual / signal at the predicted k (at k = 1) | free fit: pupil radius on the SHS | free fit: c |
|---|---|---|---|---|---|
| 29 Oct, HeNe, 2.69 mm | 0.967, 0.025 | 0.922, 0.075 | 0.156 (0.605) | 1.575 mm | 1.91 |
| 6 Nov 17:35, diode, 2.35 mm | 0.977, 0.029 | 0.910, 0.197 | 0.227 (0.855) | 1.566 mm | 1.89 |

A row is one interaction matrix; "measured / predicted" is the ratio of the RMS responses per mode, its mean and
standard deviation over the 24 modes; the map residual is defined in 2.6. The mean ratio hardly separates the two
models; the spread between modes, the map residual and the gain the fit needs (1.52 / 1.08 at k = 1, far from 2) do.
The residual expected from noise alone is 0.098 / 0.045, so the model leaves 1.6 / 5 times the noise. χ²/dof is 2.5 /
27 for the concentric model; a 4 % anisotropy (k ratio 1.048 / 1.037) brings 29 Oct to 1.45, a decentre brings 6 Nov
to 6.6. The errors quoted by the fit (±0.0002 on k) are formal only. Both matrices use the same KL basis and IMCube of
15 Oct, so a scale error of the IMCube itself would not show.

![Figure 7.5. SHS response per KL mode, in nm RMS of wavefront per um of KL surface (log 20261107 §4; data/20261107/a28_kl_check/kl_check.py). (a) Interaction matrix of 29 Oct (HeNe, 1003 SHS points, used area 2.69 mm); (b) matrix of 6 Nov 17:35 (laser diode, 710 points, 2.35 mm). Upper panels: grey open circles measured, black dots measured with the noise subtracted in quadrature, red squares predicted from the 6 Nov Zernike results with nothing adjusted (k = 0.852 and 0.745 for the two used areas, c = 1.987), blue triangles best free fit of k and c, green dashes noise per point of one matrix column. Lower panels: measured / predicted (red squares) and measured / free fit (blue triangles), mostly 0.94-1.04. Horizontal axis: KL mode index (0-based; modes 0-1 are tip and tilt, removed by the SHS processing). Conclusion: with nothing adjusted the prediction follows the mode-to-mode pattern of both matrices within a few percent, with the measured values about 3 % low on average.](fig/a28_kl_gain_per_mode.png)

![Figure 7.6. (a) Difference between the measured and the predicted maps of the whole interaction matrix, as a fraction of the signal, against the assumed disk size k (common gain refitted at each k), blue 29 Oct, orange 6 Nov; dashed vertical lines: k predicted from the 6 Nov Zernike results (0.852, 0.745). The minimum falls at the predicted k on both days. (b) Common gain that best matches the matrix at each k; black dotted line: 1.987 from the Zernike runs. Only near the predicted k does the gain approach the expected 2. Log 20261107 §4; kl_check.py. Conclusion: the KL data choose the same disk size as the Zernike tests, and a gain close to 2 only at that size.](fig/a28_kl_k_scan.png)

#### 7.3.7 SHS lenslet averaging: it explains only about 1 % of the gain gap

**Adding the averaging of the slopes over each lenslet and the zonal map rebuild to the prediction moves the gain only
from 1.91 to 1.93 (29 Oct) and from 1.89 to 1.92 (6 Nov); the Zernike results of 7.3.4 are not affected** (log
20261107 §5).

*Question.* After 7.3.6 the SHS reads the KL modes about 4 % below the prediction, and a little less again for the
finer modes. The SHS does not see the wavefront point by point: each 75 µm lenslet averages the slope over its square
and SHSWorks rebuilds the map from those averages ("zonal" reconstruction), which the prediction did not include.

*Method* (`data/20261107/a28_lenslet/`): the forward model `lenslet_tools.py` averages the slopes over each lenslet
(surface difference across the lenslet edges), rebuilds the map by zonal least squares in the Southwell and in the Fried
geometry (SHSWorks only states "zonal"), and removes piston / tip / tilt on the mask as the measured pipeline does; a
simpler variant averages the surface over the lenslet area. The rebuild was first checked on pure Zernikes
(`recon_validation.out`): orders 2-3 exact; higher orders keep their own coefficient within 0.1 % and leak 1-7 % into
lower terms (n = 4-7). The prediction written before running: if the averaging were the whole explanation, the gain
would move to 1.97-2.01, the trend with mode order would vanish and the map residual would fall to the noise.

Results (`lenslet_kl_check.out`; ± from leaving one of the 24 modes out at a time):

| model | 29 Oct gain c | 29 Oct residual / signal | 6 Nov gain c | 6 Nov residual / signal | pupil radius on the SHS |
|---|---|---|---|---|---|
| point by point (7.3.6) | 1.911 ± 0.013 | 0.151 | 1.892 ± 0.010 | 0.219 | 1.575 / 1.566 mm |
| lenslet-averaged slopes + rebuild | 1.932 ± 0.012 | 0.149 | 1.916 ± 0.009 | 0.216 | 1.576 / 1.567 mm |

A row is one forward model, refitted (gain and disk size) on each matrix. Southwell and Fried give the same numbers.
The trend of measured / predicted with KL order (per 10 modes) goes from −0.013 ± 0.007 to −0.003 ± 0.007 on 29 Oct
and from −0.026 ± 0.006 to −0.015 ± 0.006 on 6 Nov. With anisotropy and decentre free the gain is 1.94 / 1.95 and the
anisotropy 1.048 / 1.037, unchanged. The factors for the Zernike modes of 7.3.4 (defocus to trefoil) are 1.0000.

![Figure 7.7. Effect of the SHS lenslet averaging on the predicted KL responses (log 20261107 §5; data/20261107/a28_lenslet/lenslet_kl_check.py). (a, b) Amplitude of the lenslet model relative to the point-by-point model, per KL mode, for the 29 Oct and 6 Nov matrices: green diamonds surface averaged over the lenslet area, blue squares and orange triangles lenslet-averaged slopes rebuilt in the Southwell and Fried geometries (on top of each other); the finer modes lose up to 3 %. (c, d) Measured / predicted per mode with the 6 Nov parameters and nothing fitted: black dots point by point, coloured symbols with the lenslet averaging (trend per 10 modes in the legend). (e, f) Same after refitting the gain c and the disk size k for each model (fitted values in the legend). Horizontal axis: KL mode index (0-based; tip and tilt excluded). Conclusion: the averaging flattens the trend with mode order on 29 Oct, halves it on 6 Nov, but leaves most of the gap to 1.](fig/a28_lenslet_gain_per_mode.png)

#### 7.3.8 What it means, what remains open, and how it will be decided

**Practical consequence.** The DM is not "miscalibrated by order": the commands are exact Zernikes, but of a pupil
larger than the one the SHS fits on, and in surface units. A `ZernikeCmd` row of A nm (surface) reads on the SHS,
in its 2.6 mm mask, about 2 k^n A nm of wavefront: ≈ 1.35 A for n = 2 and ≈ 1.1 A for n = 3, plus a tilt of about
1.4 A for a coma (own arithmetic from 7.3.4). The 3 % gain gap below matters for absolute values, not for using the DM.

**Still open** (register C-60):
- **a ~3 % gain gap**: c = 1.93 / 1.92 from the KL matrices after the lenslet averaging, against 1.96-2.03 from the
  Zernike runs and the 2 expected. Candidates, none tested (log 20261107 §5): the scale of the 15 Oct calibration itself
  (both KL checks use the same IMCube, so an error there cannot show); the lenslet focal length SHSWorks uses to turn
  spot shifts into slopes (it enters the gain directly); a real stretch in the imaging from the DM to the SHS.
  *Own remark, not tested and not in the log:* at the 15° incidence on the DM the reflected path changes by
  2 cos 15° = 1.93 times the surface, not 2; this equals the KL gain but not the Zernike values, so it is only a
  candidate;
- **a ~4 % difference between the two SHS axes**: k_v / k_u = 1.038 from the Zernike runs, 1.048 / 1.037 from the KL
  matrices; it fits the 15° incidence (1/cos 15° = 1.035) but the mapping of the plane of incidence on the SHS axes is
  not verified;
- **a decentre of the disk** on the 6 Nov diode matrix (fit with decentre: χ²/dof 27 -> 6.6), and −20 / +46 µm on the
  SHS in the Zernike fit; the finer KL modes are still read about 1.5 % less per 10 modes on 6 Nov;
- the higher-order terms of 1-2.4 % (Z10-Z13) and the trefoil-to-astigmatism coupling of Figure 7.4; the symmetric
  coupling of 0.6-0.9 % and the +1.1 % of the rotated run (7.2).

**Independent review.** An independent-reviewer subagent checked §2 of log 20261107 (14:30) and §4 (15:10): verdict
both times **"plausible, to be verified"**. Its cautions, kept in the text above: the two response estimates are
independent estimators on the same frames, not independent data; the errors on k are the realistic ones quoted, not the
formal fit errors; the geometry is only consistent; the anamorphic attribution to the 15° incidence is not proven;
"confirmed" is too strong while the residuals are open; c -> surface was not proven by the data alone (it is now a
user statement, 7.3.5). The pupil scale itself is well supported.

**Deciding tests** (predictions written on 7 Nov before any data; log 20261107 §2):
1. stored data: the 29 Oct KL interaction matrix through the same model must reproduce the per-mode KL responses
   (1.6-1.8 per µm): **done** (7.3.6), passed for the pupil scale, with the 3 % gain gap;
2. bench (A-33): `ZernikeCmd` tilt rows 1-2, + − + − + at 120 nm, SHS tilt read by the own slope fit: ratio
   −c k ≈ **−1.59 / −1.65** (SHS x / y); **done 11 Nov (7.3.9): magnitudes 1.62 / 1.67, inside the predicted range at 480 nm; inconclusive at 120 nm; relative sign of the two axes not matched**;
3. bench (A-33): a spherical command built from the IMCube on the Fizeau pupil: SHS Z11 ≈ −0.91 and Z4 ≈ +1.68 per unit;
4. software + one run (A-34): Zernike commands rebuilt on the SHS sub-pupil: R_n ≈ c for n = 2 and 3, coma x = coma y
   within the anisotropy, coma -> tilt |ratio| < 0.1.

#### 7.3.9 Bench test with a commanded tilt (11 Nov)

**A commanded tilt is read by the SHS as 1.67 (Noll 2) and 1.62 (Noll 3) times the command: inside the range
predicted on 7 Nov (1.56-1.70) and well below the 1.9-2.0 expected without a sub-pupil. The test as first designed
was inconclusive; the claim stays "partial".** (log 20261111 §6; deciding test 2 of 7.3.8; register C-58, A-33.)

*Method.* The DM holds the SHS flat plus a tilt of amplitude +A, −A, +A, ... (first the `ZernikeCmd` row of Noll 2,
then Noll 3; command basis rotated by −3°, 7.2). Each inner state minus the mean of its two neighbours gives one
"(+) minus (−)" difference, in which offsets and linear drifts cancel. The same states are read in two ways: our own
analysis of the raw SHS frames (mean displacement of the about 935 spots inside the 1.300 mm fit radius, converted
with the lenslet focal length 1.7018 mm) and the tilt reported by SHSWorks. The response is the tilt read (Noll RMS
on the 1.300 mm disk) per nm commanded. Criterion written before the first run: response inside 1.56-1.70 and the
differences of a run agreeing within 3 %.

| run | amplitude A, wait after each command, differences | Noll 2 (read on SHS y): own / SHSWorks | Noll 3 (read on SHS x): own / SHSWorks |
|---|---|---|---|
| 1 | 120 nm, 10 s, 3 | 1.668 / 1.576 | 1.610 / 1.659 |
| 2 | 120 nm, 60 s, 3 | 1.744 / 1.680 | 1.558 / 1.649 |
| 3 | 480 nm, 20 s, 7 | 1.658 / 1.680 | 1.613 / 1.631 |
| 4 | 480 nm, 20 s, 7 | 1.666 / 1.678 | 1.616 / 1.629 |
| predicted | | 1.65 | 1.59 |

(Each value is the mean of the differences of the run; they share states, so no standard error is quoted.)

- **Runs 1-2 (the design fixed in advance) are inconclusive.** With 120 nm the spots move 1.0 µm (0.3 pixel); the
  values change by up to 6.6 % from run to run, the 3 % criterion fails and one mean (1.744) is outside the range.
- **Runs 3-4**, with the amplitude raised to 480 nm *after seeing runs 1-2*: all means inside the range, the two
  runs agree to 0.5 % or better, the differences inside a run span 1-2 % (one exception: own analysis, Noll 3, run 4:
  4.8 %). The two analyses differ by about 1 % (not explained).
- Ratio of the two axes: 1.030 in both analyses (predicted 1.038).
- **Result: 1.67 ± 0.01 and 1.62 ± 0.01** (± = half the gap between the two analyses; common SHS scale constants not
  included). The value without sub-pupil (1.9-2.0) is 13 % above them, and 9 % above the highest 120 nm mean.

Limits: (i) a tilt tests only the product "gain c × pupil ratio k": a calibration 15-18 % weaker with no sub-pupil
would read the same; the k^n law needs a focus or spherical command (deciding test 3, not done); (ii) the
prediction has the same sign on both axes, the own analysis gives opposite signs (−1.66 on y, +1.61 on x; SHSWorks
both positive): an axis flip in one of the conventions, not resolved, so only magnitudes are compared; (iii) about
15 % of the spots, in the upper left of the pupil, move irregularly (Figure 7.13a, b; cause not investigated).

![Figure 7.12. Response of the SHS to a commanded tilt, four runs of 11 Nov. (a) Tilt Noll 2 read on the SHS y axis, (b) tilt Noll 3 read on the x axis. Each point is one "(+) minus (−)" difference, in time order; blue dots = own analysis of the raw frames, orange squares = SHSWorks; short horizontal lines = mean of the run. Grey band = range predicted on 7 Nov, dashed line = predicted value, red band = value expected if the SHS saw the whole commanded area. With ±120 nm (runs 1, 2) the points scatter by several per cent; with ±480 nm (runs 3, 4) they are tight, inside the predicted range, and repeat.](fig/tilt_summary_20261111.png)

![Figure 7.13. Run 4 (±480 nm, 9 alternated states). (a), (b) Displacement of every SHS spot between the +480 and −480 nm states for the two tilt commands (arrows magnified 62 times, colour = displacement in µm): uniform over the pupil, as a tilt must be, except in the upper left where the arrows are irregular. (c) The 7 differences of each response (absolute value): main axis at 1.6-1.7 inside the grey predicted band, other axis near zero.](fig/tilt_run4_20261111.png)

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

![Figure 7.8. KL loop on the SHS with the laser diode, 6 Nov 17:34-17:43 (log 20261106 §15; run 20261106_173408_kl_flatten). Top left and centre: SHS wavefront in nm (piston, tip and tilt removed; same colour scale, red positive, blue negative) on the lenslet grid (axes in lenslets), at the Fizeau flat (57.0 nm RMS) and after the loop (25.0 nm RMS); the white disc in the centre is the shadow of the central hole. Top right: command change from the Fizeau flat on the 97 actuators (normalised units, colour bar; at most 0.019). Bottom left: singular values of the measured interaction matrix, the red line marks the 24 modes kept. Bottom centre: wavefront RMS measured before each loop step. Bottom right: SHS response of each KL mode in nm RMS per µm of KL (modes 0-1 are tip and tilt, removed). Conclusion: the loop converges in about 3 steps to the noise floor with a small command change; a local bump at lenslet (22, 25) remains.](fig/kl_loop_diode_20261106.png)

**A/B/A check** (`data/20261106/shs_flat/shs_aba.py` -> `shs_aba_174319.out/.png`): A = Fizeau flat, B = the new flat,
order A B A B A, 6 maps per state on one mask of 725 points, same exposure and dark.

| state | A | B | A | B | A |
|---|---|---|---|---|---|
| map RMS [nm], mean of 6 maps | 58.4 | 24.9 | 59.1 | 24.1 | 59.0 |

Noise of one map 8-11 nm. Own Noll fit on the mean maps (Z4-Z11): A has Z5 −29, Z6 −18, Z7 −22, Z8 −23, Z9 +8 nm; B has
every term within ±6 nm. The own fit has the opposite sign of the SHSWorks Zernikes (`zernike_sign −1` of
`ShsWorksSensor`), the magnitudes agree.

![Figure 7.9. A/B/A on the SHS with the laser diode, 6 Nov 17:43 (log 20261106 §15). (a) Mean SHS wavefront with the Fizeau flat (3 states × 6 maps), (b) with the new SHS flat (2 × 6 maps); nm, piston / tip / tilt removed, same colour scale, axes in lenslets. (c) Map RMS of the five states in time order A B A B A; error bars = noise of one map / √6. Conclusion: the new flat lowers the SHS wavefront from 59 to 24 nm RMS, reproducibly; what remains is small-scale, with the bump at lenslet (22, 25).](fig/shs_aba_fizeau_vs_shsflat_20261106.png)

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

![Figure 7.10. Strehl ratio of every state in time order (A = Fizeau flat, B = SHS flat of 6 Nov), each the mean of 20 dark-subtracted frames at its own best DM focus; error bars = standard deviation of the 20 frames (not of the mean). Colours: SR computed assuming 632 nm (red, the diode), 650 nm (orange), 680 nm (green). (a) GC1350 at the output focus, stage at 5.785 mm, wheel position 2; (b) Alvium at the intermediate focus, wheel position 4. Laser diode, 6 Nov 17:46-17:48 (log 20261106 §16). Conclusion: every B state is above both neighbouring A states on both cameras, at every assumed wavelength: by 0.05 (GC) and 0.04 (Alvium).](fig/strehl_aba_20261106.png)

![Figure 7.11. Mean PSF of 20 dark-subtracted frames, log10 of intensity / peak (colour bar), axes in units of λF at 632 nm, first A and first B state of the run. (a, b) GC1350 output focus with the Fizeau flat (SR 0.60) and the SHS flat (SR 0.67); (c, d) Alvium intermediate focus with the Fizeau flat (SR 0.57) and the SHS flat (SR 0.61). What to see: at the GC the Fizeau flat has a halo extending to the lower right that the SHS flat removes; at the Alvium a triangular, trefoil-like halo is there with both flats. Conclusion: the SHS flat cleans the output PSF; a trefoil-like aberration remains at the intermediate focus.](fig/psf_fizeau_vs_shsflat_20261106.png)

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

### 7.7 The DM as a known test signal for the SHS (5 Nov 2026)

*Moved here on 11 Nov 2026 from report `shs_repeatability` (its former §3.8 and §4.7-4.9), as asked by the independent
review `review/review_20261111_shs_repeatability.md` (R-20261111-06): these results are about the response of the
DM-SHS chain, not about the stability of the SHS. Text condensed, numbers and figures unchanged. Units as in the rest
of this report: "nm commanded" is nm of mirror surface on the full Fizeau pupil (C-59), the SHS reads nm of wavefront;
the ratio is therefore about 2 × k^n (7.3), not 1. Sources: log 20261105 §12, §14-15; register C-46, C-47, C-48, C-49.*

**Conclusion first. A DM Zernike of known amplitude, switched back and forth, is read by the SHS with a response ratio
that one run of five states measures to about 1 %. With the stable SLS201 lamp it is 1.34 ± 0.02 for astigmatism,
linear within ±3-5 % from 30 to 120 nm commanded and independent of the spot brightness within ±1.5 % from 0.65 to
0.83 of full scale. With the HeNe laser the same test wandered by up to 30 % because the laser brightness changed. The
ratio depends on the radial order (~1.34 for defocus and astigmatism, 1.06-1.16 for coma), which 7.3 explains.**

Terms (besides 2.5): **amplitude A** = the commanded size of the DM mode, nm RMS of surface; **spot level** = the
brightest spot of an SHS frame as a fraction of the camera full scale (4095 grey levels); **frozen configuration,
threshold, gates** = the fixed SHSWorks settings and acceptance criteria of report `shs_repeatability` (§2 and §4
there). Every command stays below 0.14 of the DM range, where the DM is linear.

#### 7.7.1 Method: the "+ − + − +" test

1. The DM command is the Fizeau flat plus s × A × (DM mode); s takes the values +1, −1, +1, −1, +1: five states in a
   row (`data/20261105/shs_diff/dm_diff.py`).
2. In each state 12 accepted SHS frames are averaged: means M1 ... M5.
3. The three inner states give three estimates of the response to a step of 2A: D1 = M2 − (M1 + M3)/2,
   D2 = M3 − (M2 + M4)/2, D3 = M4 − (M3 + M5)/2, each taken with the sign of its state.
4. R = (weighted mean of D1, D2, D3) / 2A. The spread of the three estimates checks the repeatability within the run.

Why it works: write the mean of state j, taken at time t_j, as M_j = W0 + s_j R A + c t_j + noise, where W0 is the
unknown static wavefront of the bench and c t_j a slow drift. For the second state
M2 − (M1 + M3)/2 = W0 − R A + c t2 − [W0 + R A + c (t1 + t3)/2] = −2 R A, because t2 = (t1 + t3)/2: the static
wavefront and a linear drift cancel.

![Figure 7.14. How the "+ − + − +" test works, on one real run: SLS201 lamp, DM mode 4 (astigmatism), A = 60 nm, log 20261105 §15. (a) Each dot is the Z5 coefficient read by the SHS in one frame while the DM alternates between the flat + 60 nm (blue) and the flat − 60 nm (orange) of astigmatism; 12 frames per state, about 40 s each; bars and labels = state means M1 to M5. The +A states read a negative Z5 (the SHS sees the DM with sign −1, C-49). The two levels sit about −19 nm off zero: that offset is the bench's own astigmatism and it cancels in the differences. (b) The three differences D1, D2, D3 divided by 2A, with the standard errors from the 12 frames of each state; they agree within the errors, and their weighted mean, R = 1.312 ± 0.013 (green line and band), is the result of the run. Dotted line: R = 1.](fig/fig_method_pmpmp.png)

#### 7.7.2 First test, defocus and astigmatism against the flat (HeNe)

`data/20261105/shs_robust/dm_known.py` (log 20261105 §12): flat ± A of one DM mode alternating with the flat, 8
accepted frames per state. "Response" = coefficient minus its value at the flat for the +A / −A states.

| A | DM mode | Z4 response [nm] | Z5 response [nm] | Z6 cross-talk [nm] | R |
|---|---|---|---|---|---|
| ±150 nm | 3 (defocus) | −197.5 / +201.2 | +0.5 / −11.1 | +16.2 / −10.6 | 1.329 |
| ±120 nm | 3 (defocus) | −158.1 / +162.6 | −0.5 / −21.8 | +9.3 / −12.6 | 1.336 |
| −150 nm | 4 (astigmatism) | −13.4 | +183.2 | +23.5 | ~~1.221~~ |
| ±120 nm | 4 (astigmatism) | +1.3 / −5.1 | −148.8 / +145.9 | −6.0 / +21.3 | ~~1.228~~ |

**Correction (5 Nov 2026, 14:50; log 20261105 §14).** The astigmatism ratio 1.22 is biased low: the +A state had a
median spot level of 0.90 of full scale, so single camera images inside the 4-image average saturated (only 4 of 8
frames passed the gates); the same state read −150.8 nm there, −179 nm unsaturated and −186 nm in the "+ − + − +"
test. The astigmatism ratio is 1.31-1.35 (7.7.3-7.7.4, C-46 superseded by C-47). The defocus ratio stands: the two
amplitudes give the same R within 0.5 %, + and − agree within 2.3 nm, and two runs 15 min apart repeat (C-46). The
test at a lower brightness failed with the HeNe (spots lost below the threshold, frames rejected), which led to the
lamp (7.7.4).

#### 7.7.3 The "+ − + − +" test with the HeNe: R to ~1 % per run, but it wanders with the laser

R ± standard error of each run (log 20261105 §14, 14:12-14:48):

| DM mode → SHS term | A = 60 nm | A = 120 nm |
|---|---|---|
| 3 (defocus) → Z4 | 1.294 ± 0.019 | 1.338 (+A states at 0.90-0.94 of full scale; mean of all frames) |
| 4 (astigmatism) → Z5 | 1.158 ± 0.018 | 1.354 ± 0.012 |
| 5 (astigmatism) → Z6 | 1.280 ± 0.017 | 1.367 ± 0.012 |
| 6 (coma) → Z8 | 1.057 ± 0.016 | 1.068 ± 0.003 |
| 7 (coma) → Z7 | 1.121 ± 0.009 | 1.157 ± 0.006 |

- The three differences of a run agree within their standard errors in 9 of 10 runs (χ² 0-2.3, about 2 expected); one
  run gives R to 0.3-1.6 % (C-47).
- The SHS sees the DM transposed (mode 6 moves Z8, mode 7 moves Z7), with sign −1 except Z6, rotated by ~3° (the two
  astigmatisms leak into each other with opposite signs, ±0.10-0.11) (C-49; measured precisely on 6 Nov, 7.1-7.2).
- R ≈ 1.3-1.37 for radial order 2 and 1.06-1.16 for coma: explained in 7.3. *(The 5 Nov remark "a pupil-size
  mismatch would give a larger R for coma" considered only a measurement pupil larger than the command pupil; it was
  refuted on 7 Nov, C-47 history.)*
- The apparent non-linearity was the laser: an amplitude scan 30-120 nm gave R = 1.03 / 1.35 / 1.27 / 1.32 for Z5
  while the HeNe dimmed and fluctuated (spot level 0.60-0.83, many frames rejected). On the same raw frames the
  threshold alone (300 / 450 / 600) changes R by 5-10 % at 90-120 nm (log 20261105 §14).

#### 7.7.4 The same test with the SLS201 lamp: linear and independent of the brightness

The lamp (log 20261105 §15; fibre straight to the port that day): exposure 150-185 ms, spots 5 % wider than with the
HeNe, 887-888 spots, brightness stable within ±2 % over a run; the frame-to-frame scatter of the SHS is the same as
with the HeNe (sd 9 / 9 / 10 nm in Z4 / Z5 / Z6), so that scatter is not the laser (report `shs_repeatability` §3).

![Figure 7.15. All "+ − + − +" runs of 5 Nov as response ratio R; log 20261105 §14-15. (a) R against the amplitude commanded, for the two astigmatisms: Z5 filled circles (DM mode 4), Z6 open squares (DM mode 5). Orange = HeNe runs; blue = SLS201 lamp runs at a spot level of 0.72 of full scale. Error bars = standard error of each run; points shifted sideways for visibility. The HeNe points scatter by up to 30 % because the laser brightness changed; with the lamp R is flat within ±3-5 %. (b) Lamp only: R against the spot level, changed through the exposure from 150 to 185 ms; blue = A of 120 nm, green = A of 60 nm. R stays within ±1.5 % from 0.65 to 0.83 of full scale, with no trend.](fig/fig_diff_gain.png)

R ± standard error of each run, lamp (12 frames × 5 states):

| A [nm] | 30 | 60 | 90 | 120 |
|---|---|---|---|---|
| Z5, spot level 0.72 | 1.282 ± 0.038 | 1.312 ± 0.013 | 1.331 ± 0.008 | 1.353 ± 0.007 |
| Z6, spot level 0.72 | 1.366 ± 0.023 | 1.365 ± 0.013 | 1.355 ± 0.011 | 1.320 ± 0.008 |

| R at a spot level of | 0.65 | 0.72 | 0.83 |
|---|---|---|---|
| Z5, A = 120 nm | 1.336 ± 0.008 | 1.353 ± 0.007 | 1.349 ± 0.008 |
| Z6, A = 120 nm | 1.330 ± 0.009 | 1.320 ± 0.008 | 1.354 ± 0.007 |
| Z5, A = 60 nm | 1.319 ± 0.016 | 1.312 ± 0.013 | 1.320 ± 0.013 |
| Z6, A = 60 nm | 1.374 ± 0.017 | 1.365 ± 0.013 | 1.339 ± 0.015 |

- Every state passed the gates (11-12 of 12 frames); the three differences of a run agree within 0.5-3 %.
- **Linear within ±3-5 % from 30 to 120 nm**: Z5 rises by 5.5 % and Z6 falls by 3.4 % over the range (about 3 standard
  errors each, not explained); their mean is constant within 1.5 % (C-47).
- **Independent of the spot level within ±1.5 % from 0.65 to 0.83 of full scale**, at the fixed threshold of 450
  (C-48; A-24 done for astigmatism, not for coma and defocus).
- The rotation from the astigmatism cross-talk is 2.6-4.0° in every run, with both sources (C-49).
- Repeated on 6 Nov with the lamp and with trefoil (Zernike order 8): the same ratios, 1.33-1.35 for radial order 2,
  1.06 / 1.16 for the comas, 1.08-1.11 for trefoil, linear 60 / 120 nm within 1-2.5 %; rotation 3.0 ± 0.1° (7.1-7.3).

Data: `data/20261105/shs_robust/dm_known.py` -> `dm_known_133205.json/.out`, `dm_known_run2.txt`;
`data/20261105/shs_diff/dm_diff.py` -> `dm_diff_141232`, `dm_diff_163739`, `dm_diff_171023`, `dm_diff_172721`
(`.json/.out/_analysis.out`), `offline_eval.py` + `cases_thr.json`, `diff_figs.py` (Figure 7.15), `method_fig.py`
(Figure 7.14); `data/20261105/shs_bb/bb_check.py` -> `bb_check_154829.out`.

### 7.8 After the SHS / GC swap: new mapping and the -3.4° correction (18-25 Nov)

*25 Nov 2026 (logs 20261118 §8, §12 and 20261125 §2). New section. Claim C-72.*

**In short: since the SHS and the output camera were swapped (12-17 Nov) the SHS sees the mirror with one reflection
fewer, so the software rotation of 7.2 had to change sign. With the basis rotated by -3.4° the leak between the two
astigmatisms falls from 24 % to about 1 %: the correction works. The best angle is between -3.3° and -3.7°, about
-3.5°; -3.4° is kept.**

*What changed (18 Nov).* With the SHS taking the beam directly after the focus, the SHS sees the DM rotated by 90°
with sign -1 instead of transposed (7.2), turned by a further 3.4 ± 0.1°. The rotation +3.4° (the sign used before the
swap) doubled the cross-talk: the angles went from -3.36 / +3.31° to -6.76 / +6.71°, so the cancelling rotation is
-3.4°.

*Method (as 7.1).* Each astigmatism mode is pushed to +120 / -120 nm five times (+ - + - +, 8 SHS frames per state);
the change of the other astigmatism term divided by the change of the target term gives a ratio r, and the residual
rotation is 0.5 atan(r). The "rotation part" R is half the difference of the two modes' angles (a rotation turns
them in opposite directions); half their sum is a common part that a rotation does not produce.

| run (25 Nov 2026, DM on the Fizeau flat) | mode 4 angle | mode 5 angle | R | gains |
|---|---|---|---|---|
| -3.4°, lamp, 1 min after the command | -0.35 ± 0.12° | +0.22 ± 0.16° | +0.29 ± 0.10° | 1.443 / 1.442 |
| -3.4°, lamp, settled | +0.12 ± 0.18° | +0.59 ± 0.12° | +0.24 ± 0.11° | 1.456 / 1.436 |
| -3.7°, lamp, settled | +0.29 ± 0.15° | -0.44 ± 0.13° | -0.37 ± 0.10° | 1.459 / 1.442 |
| -3.4°, HeNe (new tube), after the user re-aligned the fibre | -1.09 ± 0.13° | +0.65 ± 0.19° | +0.87 ± 0.12° | 1.418 / 1.431 |

(Angles in degrees; R own arithmetic; errors from three A-B-A differences per mode, which underestimate the scatter
between runs: the common part moved by up to 0.4° between runs.)

*Reading.* R changes sign between -3.4° and -3.7°: the zero lies at about -3.5 ± 0.15° (interpolation, own
arithmetic). -3.7° does not give a smaller |R| than -3.4°, so -3.4° is kept. The HeNe run after the re-alignment
gives a larger R (+0.87°), but source, alignment and noise changed together (two states of the mode-5 block show
flux jumps of 15-35 nm in other terms): it is not used to change the correction and is to be repeated with a steady
source before any closed loop on the SHS.

*26 Nov 2026 (log 20261126 §3, §5.3, §6b; reviewed by an independent reviewer subagent).* Prediction written before
the runs: if the re-alignment of 25 Nov did not rotate anything, R ≈ +0.24 with the lamp; if it did, R ≈ +0.87.
Two lamp runs after 20 min of settling, then the HeNe:

| run (26 Nov 2026, -3.4°, DM on the Fizeau flat) | mode 4 angle | mode 5 angle | R | gains |
|---|---|---|---|---|
| lamp, run 1 (11:08) | -0.59 ± 0.14° | +0.15 ± 0.10° | +0.37 ± 0.09° | 1.428 / 1.415 |
| lamp, run 2 (11:15) | -0.27 ± 0.14° | -0.14 ± 0.10° | +0.07 ± 0.09° | 1.436 / 1.436 |
| HeNe (12:39), flux varying x2 | no valid frame | no valid frame | - | - |
| HeNe (14:01), **new SHS mask**, flux 22 % rms | -0.43 ± 0.36° (one triple) | +0.58 ± 0.11° | +0.51 ± 0.19° | 1.486 / 1.481 |

![Figure 7.8.1. DM-SHS rotation test with the -3.4° correction: residual astigmatism angles (left, red = mode 4, blue = mode 5, green band = success criterion |angle| < 0.5°) and rotation part R (right), 25 Nov 2026 (lamp at 15:06; HeNe new tube at 19:05 after the user's re-alignment) and 26 Nov 2026 (lamp, two runs).](fig/rot_summary_26nov.png)

*Reading.* With the lamp the four runs at -3.4° give R = +0.29, +0.24, +0.37, +0.07°: mean +0.24°, scatter between
runs 0.13° (larger than the in-run errors: one run is good to about ± 0.15°). **The re-alignment did not change the
rotation; -3.4° is kept; the optimum stays between -3.3° and -3.7°** (the response of R to the correction angle
measured on 25 Nov is not one-for-one, so a single run does not fix the optimum better). The HeNe +0.87° of 25 Nov is
about 4 scatters away and was not affected only in mode 5: it is outvoted, **not explained**; a source-dependent bias
(e.g. the one-sided HeNe pupil illumination of that day) is not excluded. The HeNe run of 14:01 is undecided (1.4
and 1.5 uncertainties from the two values) and mixes two changes: the source and the new SHS mask. With the new mask
the gains are 3-4 % higher and mode 5 moves Z4 by -22 nm (lamp, old mask: -10 nm). The common part (m4 + m5)/2
(-0.21° on 26 Nov) lies inside the range seen on 25 Nov (-0.08 to +0.36°). Next: a lamp run with the new mask, then a
HeNe run with a steady flux.

*SHS evaluation mask (26 Nov).* The user re-centred the SHS ellipse by eye: `drcSFFrame.left` 1517.2 -> 1520.2 px,
`top` 1107.2 -> 1146.2 px (configuration copied to `lab/history/golden_20261126_1359.*` first). The beam edge on the raw
SHS frames did not move (centre (1897.6, 1515.6) px). The user's setting agrees with it only if SHSWorks counts the
mask y from the top of the frame; the 18 Nov re-centring assumed the opposite, in which case the ellipse was about
32 px (1.5 lenslets) off-centre in y from 18 to 26 Nov. Not proven (open question Q-004); SHS readings after 26 Nov
13:55 use the new mask and are not directly comparable with the earlier ones.

## 8. Open points

- *11 Nov (7.3.9):* sub-pupil test with a **focus or spherical command** (rest of A-33); the **sign of the two tilt axes** between prediction, own analysis and SHSWorks; the **irregular spots in the upper left** of the pupil; the 1 % gap between the own analysis and SHSWorks.
*6 Nov: first four items added (section 7); the rest as of 30 Oct.*
- **After the field lens** (register A-13; plan in log 20261106 §17): re-measure the DM -> SHS rotation with the
  unrotated basis and confirm the software correction (< 0.3°, method 7.1-7.2); new SHS flat with a new IM, A/B/A against
  `flat_shs_20261106`; GC focus and Strehl with F in the SR model set to the measured F/#.
- **Response ratio per radial order** (~1.34 for n = 2, 1.06-1.16 for n = 3; 7.3). *Rewritten 7 Nov: largely
  explained by the smaller SHS fit disk (k ≈ 0.82-0.85) and the reflection (commands in surface), C-58, C-59.* Open
  (C-60, A-28): the ~3 % gain gap (IMCube scale, lenslet focal length, imaging stretch, 15° incidence), the ~4 %
  anisotropy between the SHS axes, the decentre on the 6 Nov diode matrix, the +1.1 % of the rotated run and the
  symmetric coupling of 0.6-0.9 % (7.2). Deciding tests on the bench: tilt rows and a spherical command (A-33; tilt
  expected −1.59 / −1.65), then Zernike commands rebuilt on the SHS sub-pupil (A-34).
- **Units** (7 Nov): every DM command and every "nm commanded" is mirror surface on the full Fizeau pupil (C-59). The
  IMCube of 15 Oct used by the 7 Nov scripts was outside the repository (user's Downloads folder, 3.2); done 8 Nov:
  copied with `cmd_matrix.fits` into `bench/IM_20261015_134515/` (log 20261108 §3).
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
- `20261107_session.md` §1 (Fringe -> Noll converter test), §2 (sub-pupil re-analysis of the 6 Nov differential runs), §3 (units: commands in mirror surface), §4 (check on the 29 Oct and 6 Nov KL interaction matrices), §5 (lenslet averaging).

Data (6 Nov): `data/20261106/shs_diff/` (`dm_diff.py` -> `dm_diff_120712`, `dm_diff_141541`, `dm_diff_141946` `.json/.out`, console `dm_diff_run1.txt`, `dm_diff_rot_*.txt`; `rot_compare.py` -> `rot_compare.out`), `data/20261106/shs_flat/` (`kl_flatten_shs.py`, `shs_aba.py` -> `shs_aba_174319.*`), `data/20261106/20261106_173408_kl_flatten/`, `data/20261106/strehl/` (`strehl_ab.py`, `aberr_bench.py`, `strehl_lambda.py`, `psf_figure.py`, run `strehl_174601/`), DM holds `data/20261106/*_dm_hold/`; code `relay_align/lab/dm_modes.py`, `tests/test_dm_modes.py`; flat `bench/flat_shs_20261106.fits` (+ `.json`).

Data (7 Nov, stored data only): `data/20261107/a28_subpupil/` (`raw_slopes.py` -> `raw_slopes.json/.out`, `centroids/`; `subpupil_fit.py` -> `subpupil_fit.json/.out`, `fig_ratio_vs_order.png`, `fig_coma_tilt_vs_k.png`, `fig_response_matrix.png`; `fizeau_pupil.py` -> `fizeau_pupil.json/.out`, `fig_fizeau_pupil.png`), `data/20261107/a28_kl_check/` (`kl_check.py` -> `kl_check.json/.out`, figures), `data/20261107/a28_lenslet/` (`lenslet_tools.py`, `recon_validation.py`, `lenslet_kl_check.py` and outputs); inputs `data/20261106/shs_diff/` (runs 120712, 141946 and their raw frames), `data/20261029/20261029_155552_kl_flatten/im_pack/`, `data/20261106/20261106_173408_kl_flatten/im_pack/`, `bench/KL_20261015/`, `bench/ZernikeCmd.fits`, and the 15 Oct IMCube (outside the repository, 3.2).

Data: run folders under `data/20261014/` … `data/20261029/` as named above (29 Oct: `data/20261029/aberr/`, `20261029_155552_kl_flatten`; 30 Oct: `data/20261030/aberr/`); DM calibration inputs in `bench/` (`flatPosition.fits`, `ZernikeCmd.fits`, `KL_20261015/`, `kl_im_shs/`, `flat_shs_20261029.*`, `flat_gc_20261029.*`).

Data (11 Nov): `logs/20261111_session.md` §6; `data/20261111/a33_tilt/tilt_test.py` -> `run_172602/`, `run_181558/` (120 nm), `run_184448/`, `run_194654/` (480 nm), `tilt_test_run1_10s.json` ... `tilt_test_run4_480nm.json` / `.png`; `tilt_summary.py` -> `tilt_summary.out` / `.png`.
