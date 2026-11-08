# SHS measurements that repeat from one session to the next

*Report — status 6 Nov 2026 (evening), correction lines 7 Nov 2026 · sources: session logs 5-6 Nov 2026 (and 7 Nov §2-5 for the corrections) · prepared with Claude (Anthropic) from the bench logs*

*7 Nov 2026, corrections in the open (log 20261107 §2-5; register C-47, C-58, C-59, C-60): (1) the DM commands
(`bench/ZernikeCmd.fits`) are in metres of mirror **surface**, not of wavefront as §2 said (user, 7 Nov): every
"nm commanded" here is nm of surface, and the response ratio R is nm of SHS wavefront per nm of surface; (2) the
statement of §4.9 that "a mismatch of pupil size would give a larger R for coma" considered only a measurement pupil
larger than the calibration pupil: the SHS fit disk is *smaller* (about 0.82-0.85 of the pupil the commands are defined
on), which explains why coma and trefoil read ~1.1 and defocus and astigmatism ~1.34; with the reflection factor 2 this
answers most of A-28 (report `dm_calibration` 7.3). No measured number of this report changes.*

*6 Nov 2026, evening: results of 6 Nov folded in (log 20261106 §1-4, §5b, §9, §11, §14, §21). New: the Zernike fit
now goes to Fringe order 8, so trefoil and secondary terms are read, with ≤ 2 nm change in the low orders (§2.4,
§4.12); a configuration per source (HeNe, SLS201 lamp, 632 nm laser diode) in the frozen file (§5); the three sources
compared on the SHS (§4.10, Figures 8-10); single frames against the average of 4 (§4.11, A-30); the differential test
repeated with trefoil and the 3.0° rotation (§4.9). Summary and open points updated. No 5 Nov number has changed.*

*5 Nov 2026, 19:30: report rewritten for readability, at the user's request: a glossary (§2), each method explained
step by step before its results (§3), a new explanatory figure of the differential DM test (Figure 1), full figure
captions, plain labels inside the figures. No number has changed.*

**Correction (5 Nov 2026, 18:00).** The Z5 response ratio 1.22 of §4.7 (first version of this report) was biased
low by spots that were nearly saturated; the differential test of §4.8 gives 1.31-1.35. §4.8-4.9 were added that day:
the DM used as a calibrated differential source (user suggestion) and a stable broadband source.

**How to read this report.** §1 is the summary. §2 defines every term used later (sensor parameters, quantities,
statistics): look there when a word is unclear. §3 explains each test step by step, §4 gives the results, §5 the
configuration to use from now on, §6 what is still open. Unless stated otherwise, "nm" means nm RMS of wavefront
in a Zernike coefficient (Noll normalisation), and "±" is a standard error. "log §n" refers to the session log
`logs/20261105_session.md`, "log 20261106 §n" to `logs/20261106_session.md`; C-xx and A-xx are entries of the claims
register `reports/claims.md`.

## 1. Summary

**Question.** The wavefront measured by our Shack-Hartmann sensor (SHS) changed with the light level and with the
software settings. Why, and how do we make a measurement in one session comparable with a measurement in the next?

**Answer, in seven points** (two more from 6 Nov).
1. **The settings used until 5 Nov worked only because the camera was saturated.** The software chose its
   spot-finding settings by itself on every frame (§2.3). As soon as the spots were below saturation, half of the
   ~1150 spots were lost, many frames failed, and the Zernike coefficients jumped by microns (§4.1, C-38).
2. **The camera amplification was 100 times too high, and the software's own "gain" setting does nothing.** Only
   the camera's native (GenICam) gain setting reaches the camera. At gain 1 the dark-frame noise drops from ~18 to
   below 0.4 grey levels and the ~6000 hot pixels disappear (§4.2, C-39).
3. **With fixed settings, what matters is the ratio "threshold / spot brightness".** Making the same frames
   artificially brighter or darker changes the result by 5-50 nm if the threshold is fixed, but by less than 1 nm
   if the threshold is scaled with the brightness (§4.4, C-41). So both the threshold and the spot brightness must be
   kept fixed.
4. **Saturated spots bias the result**: by about +20 nm in Z5 (§4.5, C-42).
5. **A frozen configuration file** (`lab/shs_golden/golden.yaml`) now sets every parameter, is reloaded and checked
   at the start of each session, and every frame is accepted or rejected by fixed criteria (§5). With it, on a quiet
   bench, each frame scatters by ~10 nm in defocus and astigmatism and 3-5 nm in coma and spherical. The scatter is
   random from frame to frame, so an average of 16 frames is good to 1.5-2.5 nm (§4.6, C-45). Changing the exposure
   (×0.5 to ×1.25), the camera gain (1 or 10) or a neutral-density filter changes the result by no more than this
   scatter, unless spots saturate (§4.5, C-43).
6. **Limit: the spot brightness must stay within about ×0.75 to ×1.15 of the reference level.** The HeNe laser drifts
   by 10-15 % over hours, so the exposure is re-tuned at the start of each session and frames that are too dark or
   too bright are rejected (§5).
7. **The DM as a known test signal.** The DM alternately adds and subtracts a known astigmatism, five times. Taking
   the difference of consecutive states removes the bench's own wavefront and slow drifts (§3.8, Figure 1). With a
   stable lamp (Thorlabs SLS201) in place of the laser, the SHS reads **1.34 ± 0.02 nm per nm commanded to the DM**.
   This holds within ±3-5 % from 30 to 120 nm of commanded astigmatism, and within ±1.5 % when the spot brightness
   changes from 0.65 to 0.83 of full scale (§4.9, C-47, C-48). With the laser, the same test wandered by up to 30 %
   because the laser's brightness changed, not because of the sensor. The ratio is ~1.34 for defocus and astigmatism
   but ~1.1 for coma; the cause is open (A-28) *(7 Nov: largely explained, the SHS fits on a smaller disk than the
  commands' pupil and the commands are in mirror surface; see the correction at the top)*. The SHS sees the DM transposed (x and y swapped) and rotated by ~3°
   (C-49). *6 Nov:* repeated with the lamp, the ratios are the same (1.33-1.35 for radial order 2, 1.06-1.16 for coma,
   1.08-1.11 for trefoil) and linear within 1-2.5 % from 60 to 120 nm; the rotation is 3.0 ± 0.1°, the same for coma,
   astigmatism and trefoil, and is now removed in software (§4.9; report `dm_calibration` 7).
8. **6 Nov: three sources, three different pupils.** The SLS201 lamp, the HeNe and a new 632 nm laser diode illuminate
   the SHS pupil differently (edge irradiance 0.59, 0.30 and 0.37 of the centre). The diode is the noisiest source:
   its flux jumps by 5-9 % from frame to frame and drifted by ×1.6 in half an hour; with it only 861-872 spots pass
   the fixed threshold (889 with the HeNe), and the astigmatism it shows differs from the lamp's by ~45 nm. So the
   frozen file now holds one exposure and spot gate per source (§4.10, §5; C-51, C-55).
9. **6 Nov: the 4-image average hides no saturation with the lamp**: single images exceed the averaged maximum by
   at most 2.8 % (§4.11, C-52). Fitting 25 instead of 9 SHSWorks Zernike terms changes the low orders by ≤ 2 nm
   (§4.12).

| | settings until 5 Nov ("Auto") | frozen configuration |
|---|---|---|
| spots used | 1116-1156 if saturated; 554-729 if not | 889 in every frame (fixed pupil mask) |
| failed frames (error 47, §2.3) | 0 of 5 saturated; 3-7 of 12 unsaturated | 0 in 230 frames |
| frame-to-frame standard deviation, Z4 / Z5 / Z6 | 16 / 6 / 7 nm (saturated frames, §4.1) | 9 / 12 / 11 nm (40 min, §4.6) |
| frame-to-frame standard deviation, Z7 / Z8 / Z11 | 4 / 3 / 2 nm (saturated) | 5 / 5 / 3 nm |
| uncertainty of an average of 16 frames | – | Z4-Z6 1.5-2.5 nm, Z7-Z11 0.6-1.0 nm |
| depends on the light level | yes | not above the scatter for ×0.75-1.25 |
| a stored frame evaluated again | same result | same result, bit-identical |

The saturated frames of the old settings scattered less in Z5 / Z6 than the frozen configuration. But they were only
5 frames over ~1 minute, against 12-minute runs, and their values are biased by the saturation (§4.5). They collapse
as soon as the frame is not saturated, so their low scatter is not an argument for the old settings.

## 2. The sensor, its settings and the quantities used (glossary)

### 2.1 How the SHS measures

The SHS (Optocraft SHR4-075-GE, read by the vendor program SHSWorks 12.003.3) is a grid of small lenses, the
**lenslets** (75 µm apart, focal length 1.7018 mm), in front of a camera (Baumer VCXG.2-124M: 3008 × 3000 pixels of
3.45 µm, 12 bit). Each lenslet focuses its small piece of the beam to a **spot** on the camera. If the wavefront is
tilted locally, the spot moves. SHSWorks then does five things:
1. it finds the spots;
2. it computes the **centroid** (centre of mass of the grey levels) of each spot;
3. it turns each displacement into a local wavefront slope;
4. it reconstructs the wavefront from the slopes;
5. it fits Zernike polynomials to it.

On our bench one lenslet covers 21.7 pixels and a spot is ~5-6 pixels wide at half its peak (log §3).

### 2.2 Camera quantities

| term | meaning | value used |
|---|---|---|
| **grey level** (ADU) | the number a pixel reports, from 0 to 4095 (12 bit) | – |
| **full scale** | 4095 grey levels: the largest value a pixel can report. A pixel at full scale is **saturated**: more light gives no larger number. "0.72 of full scale" = 0.72 × 4095 ≈ 2950 grey levels | – |
| **max grey** | the highest grey level found in the spots of one frame, reported by SHSWorks. We use it as the measure of how bright the spots are | target 0.78 of full scale; accepted 0.62-0.90 |
| **exposure** | integration time of the camera | 32 ms (HeNe), 150-185 ms (lamp, 5 Nov), 139-156 ms (lamp, 6 Nov), 13 ms (laser diode, no filter) or 106-114 ms (diode, wheel position 2) |
| **camera gain** | electronic amplification in the camera. Gain 100 makes a pixel reach full scale with ~100 times fewer photons, so the image is much noisier. Set through the camera's native interface (GenICam); the "gain" field of SHSWorks has no effect (§4.2) | 1 |
| **averaging** | SHSWorks averages 4 consecutive camera images into one before evaluating it. In this report one **frame** = one such average; a **single image** is one camera image (averaging set to 1, only in §4.11) | 4 |
| **dark** | a frame taken with the shutter closed, at the same exposure; subtracted from every frame | new dark at each measurement |

### 2.3 SHSWorks spot-finding and fit settings

| term (SHSWorks name) | what it does | frozen value | why it matters |
|---|---|---|---|
| **offset** | grey level subtracted from every pixel before the centroid is computed | 10 | removes the background floor; little effect between 3 and 40 (§4.3) |
| **threshold** | a lenslet is used only if its spot has pixels above this grey level; it also cuts the spot's faint wings out of the centroid (found here, §4.3) | 450 | the result depends on threshold / spot brightness (§4.4) |
| **spot size** (window) | side of the square, in pixels, in which each centroid is computed | 15 | – |
| **Auto** (spot finding) | SHSWorks chooses offset, threshold and spot size itself on every frame | off | with Auto on, the settings change with the light, and so does the result (§4.1) |
| **relative spot elimination** | drops spots fainter than a set fraction (here 10 %) of the brightest one | off | same problem as Auto |
| **mask** | the circle of the camera image that is evaluated: lenslets outside it are ignored | 2.6 mm diameter | fixes which lenslets are used |
| **inner mask** | a disc in the centre that is also ignored: it covers the shadow of the central hole of the 45° holed mirror | 0.6 mm diameter | the spots there are weak and distorted (Figure 3) |
| **number of spots** | how many lenslets were used in a frame. With the frozen mask: 889 with the HeNe, 887-888 with the lamp (one rim lenslet too faint) | must be exactly 889 (HeNe); 887 ± 1 lamp, 864 ± 5 laser diode (6 Nov, §5) | a lost spot changes the fit |
| **Zernike area** | diameter of the circle on which the Zernikes are normalised | 2.600 mm, fixed (= the mask) | with Auto, it followed the spots found, so the scale of the Zernikes changed |
| **absolute-tilt lenslet**, **error 47** | one lenslet is blacked out on purpose; SHSWorks finds it to know which spot belongs to which lenslet. Error 47 = it was not found: the frame is meaningless | – | happens when the threshold is above the spots around it (§4.1) |
| **reconstruction error** | RMS difference between the measured slopes and those of the reconstructed wavefront | must be < 1 µm | flags a broken frame |

**Gates.** A frame is accepted only if:
- SHSWorks returns no error;
- exactly 889 spots are used (HeNe; from 6 Nov the spot count of each source, §5);
- the Zernike area is 2.600 mm;
- the max grey is 0.62-0.90 of full scale;
- the reconstruction error is below 1 µm.

Otherwise it is rejected and the reason is logged. **Frozen** (or "golden") **configuration**: the file that fixes all
these settings (§5).

### 2.4 Zernike coefficients

The wavefront is described by Zernike polynomials numbered after Noll:
- Z4 defocus;
- Z5 / Z6 astigmatism at 45° / 0°;
- Z7 / Z8 coma;
- Z11 spherical aberration.

Each coefficient is the RMS of that term over the 2.6 mm pupil, in nm of wavefront, with the sign convention of
Zemax. SHSWorks gives coefficients in another standard (ISO 10110-5, "Fringe"); they are converted as in
`relay_align/lab/devices.py`. Piston and tilt are removed. Until 5 Nov SHSWorks returned only the first 9 terms of its
standard (Fringe order 4), so trefoil could not be read. *From 6 Nov the frozen configuration asks for Fringe order 8
(25 terms), converted to Noll Z4-Z17 and Z22: trefoil Z9 / Z10, secondary astigmatism Z12 / Z13, quadrafoil Z14 / Z15,
secondary coma Z16 / Z17, secondary spherical Z22 (log 20261106 §2; effect on the low orders in §4.12).*

### 2.5 Statistics

- **standard deviation (sd)**: the scatter of single frames around their mean;
- **standard error**: the uncertainty of a mean of N frames, sd / √N when the frames are independent;
- **Allan deviation σ_A(N)**: average the frames in consecutive groups of N, take the differences between
  neighbouring groups, then their standard deviation divided by √2. If the scatter is random from frame to frame
  ("white"), σ_A falls as 1/√N; a slow drift makes it stop falling or rise. It tells how much averaging helps;
- **χ²**: the sum of the squared differences between estimates and their mean, each divided by its own variance;
  for 3 estimates that agree within their errors it is ~2.

### 2.6 DM and sources

- **DM**: ALPAO BAX699 deformable mirror. Its **Fizeau flat** is the command that makes it flat, as measured with the
  interferometer; it was held throughout the day.
- **DM mode**: one column of `bench/ZernikeCmd.fits`, the DM command that produces one Zernike shape, calibrated with
  the interferometer, per metre of wavefront **(correction, 7 Nov 2026: per metre of mirror surface, i.e. 2 m of
  wavefront; user, log 20261107 §3, C-59)**. Mode 3 = defocus, 4 and 5 = the two astigmatisms, 6 and 7 = the two
  comas, 8 and 9 = the two trefoils (read from 6 Nov).
- **Amplitude A**: the commanded size of that shape, in nm RMS. Every command used here stays below 0.14 of the
  DM's range, where the DM is linear (it is linear up to ±0.3).
- **Response ratio R** = coefficient change measured by the SHS / amplitude commanded to the DM. R = 1 means the SHS
  reads exactly what the DM was told to do. It is called "gain" in the claims register (C-46..C-48) and in the
  scripts; here it is "response ratio" so as not to confuse it with the camera gain.
- **Sources**:
  - **HeNe**: a 632.8 nm laser through the fibre;
  - **SLS201**: a Thorlabs tungsten-halogen lamp (~2800 K, broadband; the camera sees ~400-1000 nm), fainter
    (150-185 ms of exposure instead of 32 ms, without filters) but much more stable than the laser.
  - **laser diode** (from 6 Nov 16:20): a 632 nm laser diode (wavelength given by the user at 17:46), in place of
    the HeNe, narrowband and coherent; much brighter (13 ms of exposure without filters) but noisy (§4.10).
  - **filter wheel** FW102C: position 1 empty, 2-6 neutral-density (ND) filters; position 2 = OD 1.21 (measured with
    the HeNe on 4 Nov). From 6 Nov all three sources go through the wheel, swapped by hand by the user.
- **Spot level**: the median max grey of the spots (§2.2) as a fraction of full scale; "flux" in §4.10 is the
  dark-subtracted sum of a camera image in a 201 × 201 pixel window around the spot of the GC1350 camera at the
  output focus, divided by its mean over the series.
- **Pupil irradiance terms** (§4.10): **edge / centre** = irradiance at 0.85-0.95 of the pupil radius divided by the
  median at 0.3-0.6 of it (1 = uniform); **uniformity** = standard deviation / mean between 0.30 and 0.85 of the
  radius; method in report `output_fnumber` 3.1.

## 3. Methods

### 3.1 Bench

- HeNe on the low-order fibre, bench covered.
- The DM held the Fizeau flat all day (re-held at 11:29 after a PC crash, log §2).
- A shutter (SH05R/M, KSC101) for darks, the filter wheel, and the Thor temperature probes (192.168.34.134).
- From 15:35 the HeNe was replaced by the SLS201 lamp, with its fibre going straight to the fibre holder and bypassing
  the filter wheel (log §15).

### 3.2 Control of SHSWorks

SHSWorks is driven from Python through its TCP/IP interface (`relay_align/lab/shs_robust.py`, log §5). Every command
is checked, every parameter written is read back, every evaluation keeps its error code. SHSWorks error pop-ups,
which otherwise block the link (log §4), are closed automatically and logged. The settings found in the morning were
saved as "20261105_start_backup" before anything was changed (log §2).

### 3.3 Evaluating stored frames again ("offline")

**Question:** does a change in the result come from the light (a different camera image) or from the software (a
different evaluation of the same image)?

**How:** every frame is saved as the raw camera image (`.big` file), with a dark. It can be loaded back into SHSWorks
and evaluated again with other settings, without the camera (`data/20261105/shs_robust/offline_eval.py`). The same
image evaluated twice gives a bit-identical result, so any difference comes from the settings alone.

### 3.4 Paired comparison

**Question:** how much does one setting move the result?

**How:** evaluate the **same** frames with setting a and setting b, take the difference frame by frame, and average
the differences (`paired.py`). The real wavefront changes from frame to frame, but it is the same in a and b, so it
cancels in the difference. The scatter of the differences is much smaller than the scatter of the frames, so small
effects can be seen.

### 3.5 Simulated change of brightness

**Question:** does the result depend on the light level by itself, apart from the photon noise?

**How:** from the same raw frames, a new frame is computed as (raw − dark) × k + dark, for k = 0.5, 0.7, 1.0, 1.3
(rounded, clipped to 0-4095; `make_scaled.py`). Example: a spot pixel at 2000 grey levels above the dark becomes 1400
for k = 0.7. The noise pattern is the same in all versions, only the brightness changes. If the result changes with
k, the evaluation itself depends on the brightness.

### 3.6 Online blocks: reference, changed, reference (A/B/A)

**Question:** does one setting change the result on the real bench, with live frames?

**How** (`validate_golden.py`):
1. Blocks of 10 frames are taken in the order A B A B' A B'' A …, where **A** is the reference (frozen configuration)
   and each **B** changes one thing (exposure, camera gain, filter).
2. Each B block is compared with the mean of the two A blocks around it.

A slow drift of the bench affects the two A blocks and the B block between them about equally, so it cancels. The
A blocks also show how much the bench drifts over the run. The criterion was written before the data were taken:
|difference| < 3 standard errors and < 5 nm.

### 3.7 Stability

Nothing touched for 40 minutes: one accepted frame every 15 s, a new dark every 10 min, temperatures logged
(`stability.py`, log §11). The Allan deviation (§2.5) tells whether the scatter is random (averaging helps) or a
drift (it does not).

### 3.8 The DM as a calibrated differential source: "+ − + − +"

**Question:** does the SHS read a known change of the wavefront correctly, and is the reading repeatable, linear and
independent of the light level? This was the user's suggestion (log §14). The DM is very linear within ±0.3 of its
command range, so a known DM shape is a known wavefront **change**, even though we do not know the bench's static
wavefront well enough.

**How** (`data/20261105/shs_diff/dm_diff.py`):
1. The DM command is the flat plus s × A × (DM mode); s takes the values **+1, −1, +1, −1, +1**: five **states**,
   one after the other.
2. In each state, 12 accepted SHS frames are averaged: means M1, M2, M3, M4, M5.
3. The three inner states give three estimates of the response to a step of 2A:
   - D1 = M2 − (M1 + M3)/2;
   - D2 = M3 − (M2 + M4)/2;
   - D3 = M4 − (M3 + M5)/2.

   Each is taken with the sign of its state.
4. R = (weighted mean of D1, D2, D3) / 2A. The three estimates should agree within their standard errors: their
   spread is a direct check of the repeatability within one run.

**Why it works.** Write the mean of state j, measured at time t_j, as M_j = W0 + s_j R A + c t_j + noise. W0 is the
static wavefront of the bench, which we do not know; c t_j is a slow drift. For the middle state,
M2 − (M1 + M3)/2 = W0 − R A + c t2 − [W0 + R A + c (t1 + t3)/2] = −2 R A, because t2 = (t1 + t3)/2. W0 and a linear
drift both cancel, and what is left is the response to 2A.

![Figure 1. How the differential test works, on one real run: SLS201 lamp, DM mode 4 (astigmatism), A = 60 nm, log §15. (a, left) Each dot is the Z5 coefficient read by the SHS in one frame, while the DM alternates between the flat + 60 nm (blue) and the flat − 60 nm (orange) of astigmatism; 12 frames per state, about 40 s each; the bars and labels are the state means M1 to M5. The +A states read a negative Z5: the SHS sees the DM with the opposite sign, see §4.8. The two levels sit about −19 nm off zero, around −97 and +60 nm: that offset is the bench's own astigmatism, and it cancels in the differences. (b, right) The three differences D1, D2, D3, each divided by 2A = 120 nm, with their standard errors from the 12 frames of each state. They agree within the errors, and their weighted mean, R = 1.312 ± 0.013 (green line and band), is the result of this run. The dotted line R = 1 is what a perfect match between DM command and SHS reading would give.](fig/fig_method_pmpmp.png)

### 3.9 What is not validated

This report does not test the **absolute** accuracy of the SHS. That would need a reference wavefront known
independently (the "spot reference" of the manual, §2.5.4.1). What is measured here is the repeatability, the
dependence on the settings and the light, and the response to a known **change**. The choice of threshold and spot
size moves the absolute coefficients by ~10-30 nm (§4.3), and there is no way yet to tell which choice is right.

## 4. Results

### 4.1 The settings used until 5 Nov work only on saturated frames

**Once the spots are below saturation, the old settings lose half the spots and the result falls apart.**

The settings "20261104_las", as found in the morning (log §1):
- offset, threshold and spot size on Auto (198 / 1497 / 21 at 11:08);
- spots fainter than 10 % of the brightest dropped;
- Zernike area on Auto;
- no dark subtraction;
- camera gain 100, exposure 1 ms (saturated).

The day before, "20261103_las" had fixed values 150 / 1500 / 21 (log §1). The table shows the same wavefront read
with these settings at four light levels. Each row is 5-12 frames; "valid" = frames without an error.

| frames (same wavefront) | valid / taken | spots used | Zernike area diameter | sd of Z4 |
|---|---|---|---|---|
| saturated, camera gain 100, 1 ms | 5 / 5 | 1116-1156 | 2.775-2.85 mm | 16 nm |
| camera gain 100, 0.34 ms, brightest spots at ~0.7 of full scale | 9 / 12 | 554-705 | 2.33-2.55 mm | 8300 nm |
| camera gain 10, 3.5 ms | 7 / 12 | 623-729 | 2.33-2.70 mm | 10750 nm |
| camera gain 1, 32 ms | 5 / 12 | 568-673 | 2.25-2.55 mm | 5940 nm |

Source: log §3, §7. The automatic threshold stays at ~1400-1500 grey levels. Once the frame is not saturated, that
is above the peak of many spots: the spot peaks range from ~800 to ~3000 grey levels across the pupil (Figure 3).
Those spots are lost; the absolute-tilt lenslet is then not recognised
(error 47) and the result is meaningless. Lower noise (gain 1) does not help. **The stable readings of the previous
days relied on saturation**, which itself biases the centroids (§4.5). Their absolute values cannot be compared with
the frozen configuration (C-38).

### 4.2 Camera gain: only the camera's own setting works, and gain 1 is far better

**The camera was at gain 100; at gain 1 the dark noise is 50-250 times lower and the hot pixels disappear.**

Each row sets the gain one way, then reads back the gain the camera actually uses and measures a dark and a lit frame
(`gain_check.py`, log §6). "Dark temporal sd" = how much one pixel of the dark fluctuates from frame to frame. "Hot
pixels" = dark pixels far above the rest. The last column is the brightest 0.03 % of a lit frame at 0.3 ms: how
bright the spots become.

| gain written through | camera gain read back | dark mean | dark temporal sd | hot pixels | lit frame, 99.97th percentile at 0.3 ms |
|---|---|---|---|---|---|
| — (as found) | 100 | 28.9 grey levels | 18.6 | 6134 | 2184 |
| SHSWorks gain field = 1 | 100 | 27.8 | 18.3 | 6030 | 2508 |
| camera (GenICam) gain = 10 | 10 | 3.1 | 1.9 | 69 | 202 |
| camera (GenICam) gain = 1 | 1 | 1.0 | 0.07 | 0 | 23 |

The SHSWorks gain field is accepted and read back, but never applied to the camera; the camera's native setting is.
Own estimate (sensor data not measured here): with a full well of ~10 000 electrons over 4095 grey levels, gain 1
is ~2.5 electrons per grey level and gain 100 ~0.025. A spot peak of 2800 grey levels is then ~7000 photo-electrons
at gain 1, but only ~70 at gain 100. Gain 1 needs a 32 ms exposure for spots at 0.6-0.7 of full scale with the HeNe
(C-39).

### 4.3 The threshold changes the result, even with the same spots

**Between thresholds 400 and 600 the same spots are used and the result is stable to ≤ 13 nm; outside that range it
moves by 50-150 nm.**

![Figure 2. What the threshold alone does. The same 12 raw frames (camera gain 1, exposure 32 ms) are evaluated again in SHSWorks with only the threshold changed: horizontal axis, logarithmic, in grey levels; offset 10, spot size 13 px, mask 2.6 mm fixed; log §8. Top: mean of each Zernike coefficient over the 12 frames (colours), error bars = standard error. Bottom: number of spots used. Below ~200 the coefficients jump by 50-150 nm, because noise and the light between spots are taken as spots. Above 600 spots are lost, and at 800 the result breaks down. In the green band, 400-600, the number of spots is constant (921) and the coefficients change by at most 13 nm. The frozen configuration uses 450.](fig/fig_threshold.png)

The offset matters little: from 3 to 40 grey levels the coefficients change by ≤ 4 nm (paired comparison, §3.4,
log §8-§9). The SHSWorks azimuth correction (a small rotation of the lenslet grid), Auto against a fixed value, makes
< 1 nm (C-40).

What the raw frame shows (Figure 3): at the pupil centre, the shadow of the hole of the 45° holed mirror leaves
weak, smeared spots (100-400 grey levels). The brightest pixels of the lenslet cells form two groups: the good spots
at 800-3000 grey levels, and a tail of weak spots (hole edge, pupil rim) below ~400.

![Figure 3. One raw SHS frame: camera gain 1, 32 ms, dark subtracted; colour = grey level on a logarithmic scale; axes in camera pixels, one lenslet = 21.7 pixels. (Top left) The pupil centre: the shadow of the hole of the 45° holed mirror leaves weak, smeared spots. (Top right) The edge of the beam: the spots fade towards the right. (Bottom left) Around the absolute-tilt lenslet: the missing spot near the centre of the panel is that lenslet, blacked out on purpose. (Bottom right) Histogram of the brightest pixel in each lenslet cell, over a 3 × 3 mm box: good spots at 800-3000 grey levels, a tail of weak spots below ~400, empty cells at 1-3. The dashed lines mark thresholds of 200, 400 and 800.](fig/look_frame.png)

Own analysis of the smoothed frame: the hole shadow is centred at (6.514, 5.261) mm on the sensor and is ~0.30 mm
wide; the pupil centre is at (6.54, 5.156) mm. **The hole shadow is 0.105 mm (1.4 lenslets) above the pupil centre**
(log §8). The absolute-tilt lenslet lies well inside the beam.

**Refuted: "the threshold matters because hole-edge spots enter or leave the fit"** (log §9). With a fixed inner mask
of 0.45, 0.60 or 0.75 mm (911 / 889 / 861 spots) the coefficients stay within 1.7 nm. Yet with the same spots used,
going from threshold 300 to 450 still shifts Z5 by +33 nm. So the threshold changes the centroids of the spots that
are kept: SHSWorks evidently cuts each spot at the threshold level, not only at the offset. That is an inference from
the data; the manual does not say it. For a spot that is not symmetric (diffraction rings, light from neighbouring
spots, diffraction at the hole edge), the centroid moves with the cut level. The inner mask is kept at 0.60 mm anyway,
to exclude the hole-edge spots.

### 4.4 The result depends only on the ratio threshold / spot brightness

**Scaling the threshold with the brightness makes the result independent of the brightness, within 0.7 nm.**

![Figure 4. A change of brightness simulated on the same 6 raw frames, method in §3.5: every frame is made k times brighter, raw − dark multiplied by k, so the noise pattern does not change; log §9. Vertical axis: change of each Zernike coefficient from its value at k = 1, mean of the 6 frames. (Left) Threshold fixed at 450 grey levels: at k = 0.7 the coefficients move by 16-45 nm; at k = 0.5, 145 spots are lost and the coefficients move by hundreds of nm, off the scale. (Right) Threshold scaled with the brightness, 450 × k: every coefficient stays within 0.7 nm at every k. The evaluation therefore depends only on threshold / brightness.](fig/fig_scaled.png)

With the threshold fixed at 450, the frozen configuration gives a result independent of the light only if the spot
brightness is also kept fixed. Hence the exposure tune and the brightness gate of §5 (C-41). The offset of 10 grey
levels is too small to matter here.

On real HeNe frames, the brightness changed by 8-10 % (sd) between consecutive frames. The median spot peak was
1269-1765 grey levels. Fitting each coefficient against the frame's brightness gives slopes within ~2 standard errors
of zero, with signs that differ between the gain-1 and gain-10 sets (log §9, `flux_corr.out`). At that level the
effect of brightness is below the frame-to-frame scatter.

### 4.5 On the live bench, nothing changes the result beyond the scatter, except saturation

**Exposure, camera gain and filter change the result by ≤ 10 nm, within the scatter of 10-frame blocks; frames with
saturated spots shift Z5 by +16 to +40 nm.**

![Figure 5. Online check of the frozen configuration, method in §3.6; two runs, log §10. Blocks of 10 frames alternate: a reference block, a block with one setting changed (labelled under the axis), a reference block, and so on. Reference blocks: exposure 32 ms, camera gain 1, filter wheel empty, threshold 450. Each point is the mean of a changed block minus the mean of the two reference blocks around it, for one Zernike coefficient (colours); error bars = standard error. The green band, ±5 nm, is the criterion fixed before the run. All points stay within about ±10 nm, except the two blocks with saturated spots, 52 ms and 36 ms with ND filter position 2, where Z5 (red) moves by +40 and +16 nm. The 40 ms block with threshold 562 also had a saturated spot in every frame, but moved by less than 10 nm. Where a threshold is given in the label, it was scaled with the exposure.](fig/fig_abA.png)

- Exposure 24 or 40 ms with the threshold fixed, and 16, 24 or 40 ms with the threshold scaled: all coefficients
  within ±10 nm; Z7, Z8, Z11 within ±5 nm.
- Camera gain 10 at 3.2 ms (10 times fewer photo-electrons for the same grey levels): within ±8 nm.
- ND filter positions 2 and 3, unsaturated: Z5 −6 and −8 nm, the rest within ±7 nm.
- **Frames with saturated spots** (ND 2 at 52 ms: 10 of 10 frames with a saturated spot; ND 2 at 36 ms: 7 of 10):
  Z5 +40 and +16 nm, Z6 −19 nm. (The 40 ms block with threshold 562 also had a saturated spot in all 10 frames
  and moved by less than 10 nm: the bias is not the same in every saturated frame.) Frame by frame (`sat_check.out`), Z5 was:
  - +17.0 ± 4.1 nm in saturated frames (27 frames);
  - −3.9 ± 2.4 nm in unsaturated frames of the same blocks (33);
  - −2.8 ± 1.0 nm in the reference blocks (120) (C-42).
- The reference blocks themselves moved by up to 7.6 / 11.5 / 16.2 nm in Z4 / Z5 / Z6 and 6.1 / 5.1 / 2.9 nm in Z7 /
  Z8 / Z11 over ~12 minutes. That is just the random scatter of 10-frame means (§4.6). So the 5 nm criterion could
  not be met with 10-frame blocks, whatever the sensor does. Within that scatter **no dependence on light level,
  exposure, camera gain or filter is seen** (C-43).

The gates rejected 2 frames of 230 (888 spots instead of 889, in one reference block).

### 4.6 Stability over 40 minutes, and what averaging buys

**The frame-to-frame scatter is random: averaging 16 frames brings it down to 1.5-2.5 nm (Z4-Z6) and < 1 nm
(Z7-Z11).**

![Figure 6. Forty minutes with nothing touched, method in §3.7, log §11: one accepted frame every 15 s, 152 of 160 frames accepted. (Top) Defocus Z4 and astigmatism Z5, Z6, nm RMS. (Middle) Coma Z7, Z8 and spherical Z11. Vertical dotted lines: a new dark frame was taken. (Bottom) Air temperatures of the eight Thor probes, left axis, and camera temperature, dashed, right axis. The coefficients jump from frame to frame by about 10 nm (Z4-Z6) and 5 nm (Z7-Z11), with no visible trend, while the air temperature stays constant within 0.15 °C.](fig/stability_125139.png)

8 frames were rejected: the max grey went above 0.9 of full scale when the HeNe brightened, and once one spot was
lost. The camera was at 40-41 °C. In the table, "drift" is the slope of a straight-line fit over the 40 min, and
σ_A(N) is the Allan deviation for averages of N frames (§2.5). For random scatter σ_A(4) would be σ_A(1)/2, σ_A(16)
σ_A(1)/4.

| Zernike [nm] | mean | sd | drift [nm/h] | σ_A(1) | σ_A(4) | σ_A(16) | σ_A(32) |
|---|---|---|---|---|---|---|---|
| Z4 | +31.3 | 9.3 | +11.0 | 9.3 | 3.9 | 1.5 | 1.5 |
| Z5 | -2.4 | 11.6 | +2.7 | 12.2 | 4.3 | 2.5 | 1.4 |
| Z6 | +10.8 | 10.9 | -4.0 | 11.4 | 5.2 | 2.1 | 1.4 |
| Z7 | +13.5 | 5.0 | -3.5 | 5.0 | 2.4 | 0.6 | 0.6 |
| Z8 | +12.3 | 5.2 | -3.2 | 5.0 | 3.0 | 1.0 | 0.8 |
| Z11 | +15.2 | 2.9 | -2.6 | 2.9 | 1.6 | 0.9 | 0.3 |

σ_A falls roughly as 1/√N down to averages of 16-32 frames (4-8 min). So an average of 16 frames is good to
~1.5-2.5 nm in Z4-Z6 and < 1 nm in Z7-Z11 (C-45). This also explains the wander of the reference blocks in §4.5. A
10-frame block has a standard error of ~3-4 nm, and the expected range over 8 blocks is ~9-11 nm (own computation),
which is what was seen. A 5 nm test therefore needs blocks of ≥ 32 frames.

### 4.7 A known DM shape is read linearly (first test, superseded for Z5)

**Defocus commanded on the DM is read with a response ratio of 1.33, the same at two amplitudes. The 1.22 found for
astigmatism was biased (see the correction below).**

`dm_known.py` (log §12): the DM holds the flat, then the flat ± A of one DM mode, alternating with the flat; 8
accepted frames per state. In the table, "response" is the coefficient minus its value at the flat, for the +A / −A
states. "Cross-talk" is the response of a coefficient that should not move. The last column is the response ratio R
(§2.6).

| A | DM mode | Z4 response [nm] | Z5 response [nm] | Z6 cross-talk [nm] | R |
|---|---|---|---|---|---|
| ±150 nm | 3 (defocus) | -197.5 / +201.2 | +0.5 / -11.1 | +16.2 / -10.6 | 1.329 |
| ±120 nm | 3 (defocus) | -158.1 / +162.6 | -0.5 / -21.8 | +9.3 / -12.6 | 1.336 |
| −150 nm | 4 (astigmatism) | -13.4 | +183.2 | +23.5 | 1.221 |
| ±120 nm | 4 (astigmatism) | +1.3 / -5.1 | -148.8 / +145.9 | -6.0 / +21.3 | 1.228 |

**Correction (5 Nov, 14:50; log §14).** The Z5 ratio 1.22 is biased low. In that run, the +A state had a median max
grey of 0.90 of full scale: only 4 of 8 frames passed the gate. Because SHSWorks averages 4 camera images per frame,
single images can saturate even when their average stays at 0.9. That state read −150.8 nm, while the same state read
−179 nm unsaturated at 27 ms, and −186 nm in the differential test. The Z5 ratio is 1.31-1.35 (§4.8). The Z4 ratio
stands.

The response to defocus is linear (the two amplitudes give the same R within 0.5 %, + and − agree within 2.3 nm) and
reproducible between runs 15 min apart (C-46). +150 nm of astigmatism could not be read: it concentrates the light,
and every frame was above 0.9 of full scale. **The same test at a lower brightness failed**:
- at 22 ms (×0.69) every frame lost 1-17 spots under the threshold;
- at 27 ms (×0.84) only 19 of 72 frames passed, because the HeNe had dimmed by ~10 % meanwhile.

Whether the response depends on the brightness was therefore answered only later, with the lamp (§4.9).

### 4.8 Differential test with the HeNe

**One run of five states gives R to ~1 %. R is ~1.34 for defocus and astigmatism but ~1.1 for coma. With the laser,
R also wandered between runs because the laser brightness changed.**

Method in §3.8 and Figure 1. The table gives R (± standard error of the run) for every mode the SHS can read, at two
amplitudes (log §14, 14:12-14:48).

| DM mode → coefficient that moves | A = 60 nm | A = 120 nm |
|---|---|---|
| 3 (defocus) → Z4 | 1.294 ± 0.019 | 1.338 (the +A states were at 0.90-0.94 of full scale; mean of all frames) |
| 4 (astigmatism) → Z5 | 1.158 ± 0.018 | 1.354 ± 0.012 |
| 5 (astigmatism) → Z6 | 1.280 ± 0.017 | 1.367 ± 0.012 |
| 6 (coma) → Z8 | 1.057 ± 0.016 | 1.068 ± 0.003 |
| 7 (coma) → Z7 | 1.121 ± 0.009 | 1.157 ± 0.006 |

- **Repeatable within a run.** The three differences D1-D3 of a run agree within their standard errors in 9 of 10
  runs (χ² 0-2.3, where ~2 is expected; §2.5). Their spread is 0.5-6 % of 2A, so one run gives R to 0.3-1.6 % (C-47).
- **How the SHS sees the DM.**
  - DM mode 6 moves Z8 and mode 7 moves Z7: the two comas are swapped, as when x and y are exchanged.
  - The signs are inverted (−1) except for Z6.
  - Each astigmatism leaks a little into the other, with opposite signs (Z6/Z5 = +0.11, Z5/Z6 = −0.10), which is what
    a small rotation does.

  Together: **the SHS sees the DM transposed, with sign −1, rotated by ~3°** (own reading, C-49).
- **R is not 1, and not the same for all modes**: ~1.3-1.37 for defocus and astigmatism (radial order 2), 1.06-1.16
  for coma (radial order 3). Two candidate causes were tested and neither fits:
  - a common scale error (relay magnification, lenslet focal length) would give the same R for all modes;
  - a mismatch of pupil size would give a larger R for coma (1.36^1.5 ≈ 1.59), not a smaller one.

  The cause is open (A-28).

  **Correction (7 Nov 2026).** The second argument holds only for a measurement pupil *larger* than the pupil on which
  the commands are defined. The SHS fits its Zernikes on a disk *smaller* than that pupil, k ≈ 0.82-0.85 of it: a
  Zernike of radial order n then reads c k^n (c ≈ 2, the reflection: commands are mirror surface, the SHS reads
  wavefront), so coma and trefoil (n = 3) read less than defocus and astigmatism (n = 2), and coma also produces tilt
  of the measured size (log 20261107 §2-5; register C-58, C-59; report `dm_calibration` 7.3). Small residuals remain
  (C-60).
- **The apparent non-linearity was the laser.** The astigmatism seemed non-linear (Z5: R = 1.16 at 60 nm vs 1.35 at
  120 nm). A scan of amplitudes from 30 to 120 nm (14:50-15:19) gave R = 1.03 / 1.35 / 1.27 / 1.32 for Z5. Meanwhile
  the HeNe dimmed and fluctuated: max grey 0.60-0.83 of full scale, many frames rejected. On the same raw frames, the
  threshold alone (300 / 450 / 600) changes R by 5-10 % at 90-120 nm, with no consistent direction. Threshold 300
  keeps all 889 spots with the same scatter as 450 (log §14). This motivated the switch to a stable source.

### 4.9 Differential test with a stable lamp: linear and independent of brightness

**With the SLS201 lamp, astigmatism is read with R = 1.34 ± 0.02: the same within ±3-5 % from 30 to 120 nm, and
within ±1.5 % from 0.65 to 0.83 of full scale.**

**The lamp on the SHS** (log §15):
- exposure 150-185 ms for spots at 0.65-0.83 of full scale;
- spots 5 % wider than with the HeNe (3.6 vs 3.5 pixels at half maximum);
- more uniform illumination across the pupil;
- one rim lenslet always too faint, so 888 spots, or 887 after an intervention on the bench; the gate was set to
  887-888;
- the lamp brightness was stable within ±2 % over a run.

**The frame-to-frame scatter is the same as with the HeNe** (sd 9 / 9 / 10 nm in Z4 / Z5 / Z6), so **the random
scatter of §4.6 does not come from the laser.**

![Figure 7. All differential runs, as response ratio R, method in Figure 1 and §3.8; log §14-§15. (a) R against the amplitude commanded to the DM, for the two astigmatisms: Z5, filled circles, DM mode 4; Z6, open squares, DM mode 5. Orange = HeNe laser runs; blue = SLS201 lamp runs, at spots of 0.72 of full scale. Error bars = standard error of each run; the points of the two modes are shifted slightly sideways for visibility. The HeNe points scatter by up to 30 %, because the laser brightness changed during and between runs; with the lamp, R is flat within ±3-5 %. (b) Lamp only: R against the spot brightness, changed through the exposure from 150 to 185 ms; blue = A of 120 nm, green = A of 60 nm. R stays within ±1.5 % from 0.65 to 0.83 of full scale, with no trend.](fig/fig_diff_gain.png)

The two tables below are the numbers of Figure 7: R ± standard error of each run (12 frames × 5 states).

| A [nm] | 30 | 60 | 90 | 120 |
|---|---|---|---|---|
| Z5, spots at 0.72 of full scale | 1.282 ± 0.038 | 1.312 ± 0.013 | 1.331 ± 0.008 | 1.353 ± 0.007 |
| Z6, spots at 0.72 of full scale | 1.366 ± 0.023 | 1.365 ± 0.013 | 1.355 ± 0.011 | 1.320 ± 0.008 |

| R at a spot brightness of | 0.65 of full scale | 0.72 | 0.83 |
|---|---|---|---|
| Z5, A = 120 nm | 1.336 ± 0.008 | 1.353 ± 0.007 | 1.349 ± 0.008 |
| Z6, A = 120 nm | 1.330 ± 0.009 | 1.320 ± 0.008 | 1.354 ± 0.007 |
| Z5, A = 60 nm | 1.319 ± 0.016 | 1.312 ± 0.013 | 1.320 ± 0.013 |
| Z6, A = 60 nm | 1.374 ± 0.017 | 1.365 ± 0.013 | 1.339 ± 0.015 |

- Every state passed the gates (11-12 of 12 frames); the three differences of a run agree within 0.5-3 %.
- **Linear within ±3-5 % from 30 to 120 nm.** Z5 rises by 5.5 % and Z6 falls by 3.4 % over the range (~3 standard
  errors each); their mean is constant within 1.5 % (C-47). The HeNe "non-linearity" of §4.8 was the laser
  brightness changing within and between runs.
- **Independent of the spot brightness within ±1.5 % from 0.65 to 0.83 of full scale**, with no trend, at the fixed
  threshold of 450 (C-48). This is the test §4.7 could not do with the laser (A-24, done for astigmatism).
- The rotation derived from the astigmatism cross-talk is 2.6-4.0° in every run, with both sources (C-49).

**6 Nov: the same test, one day later, with trefoil** (log 20261106 §5b; `data/20261106/shs_diff/dm_diff.py` ->
`dm_diff_120712.out`). SLS201 lamp, spots at 0.70-0.74 of full scale, exposure 144 ms, spot gate 887 ± 1; DM modes
3-9 at 60 and 120 nm; all 70 states valid. **The response ratios repeat 5 Nov: 1.33-1.35 for astigmatism (Z4 1.35-1.38),
1.06 / 1.16 for the two comas, 1.08-1.11 for trefoil; 60 and 120 nm agree within 1-2.5 %.** With trefoil readable
(§2.4) the rotation could be measured on three azimuthal orders: 2.97° (trefoil), 2.94° (astigmatism), 3.17° (coma),
i.e. **3.0 ± 0.1°**, the same for all orders as a rotation requires (C-49). It is now removed in software by rotating
the DM command basis (residual ≤ 0.05°). Method, tables and the software correction: report `dm_calibration` 7.1-7.3.

### 4.10 Three sources on the SHS: lamp, HeNe and laser diode (6 Nov)

**The three sources illuminate the SHS pupil differently, and the 632 nm laser diode, the source since 6 Nov 16:20, is
the noisiest: its flux jumps by 5-9 % from frame to frame and drifts by up to ×1.6 in half an hour; its pupil is strongly
apodised and mottled, so only 861-872 spots pass the threshold; its astigmatism differs from the lamp's by ~45 nm.**

**Question.** The user replaced the HeNe with a laser diode (log 20261106 §14). Are the SHS and camera settings still
right, and how stable is the new source?

**Method** (`data/20261106/laser/laser_status.py`, log 20261106 §14). DM held on the Fizeau flat throughout. Steps:
(1) read the filter-wheel position; (2) on the GC1350 at its focus, set the exposure for a spot peak of ~0.6 of full
scale, take a shutter dark, then a time series of frames and the flux of each (glossary §2.6); (3) on the SHS, check the
frozen configuration, scale the exposure to a spot level of ~0.72, take a dark, and run 20 evaluations (each the
average of 4 images). Two runs are valid: without filter (16:51) and with wheel position 2, OD 1.21 (17:30). A first run
at 16:20 hung for ~25 min in the SHS dark while the shutter was also open in a second program (likely cause, not
proven); its numbers are used only for the source power.

| | no filter (16:51) | wheel position 2, OD 1.21 (17:30) |
|---|---|---|
| GC1350: exposure for a peak of ~0.6 | 90 µs | 1000 µs |
| GC1350: flux std / peak-to-peak | **9.0 % / 52 %** (300 frames in 50 s) | **5.4 % / 27 %** (40 frames in 5 s) |
| SHS: exposure for a spot level of ~0.73 | 13.0 ms | 106 ms |
| SHS: spot level std over 20 evaluations | 2.9 % | 1.8 % |
| SHS: spots used | 862-872 | 861-867 |
| SHS Zernikes Z4 / Z5 / Z6 / Z7 / Z8 [nm] (sd of one evaluation 2-7 nm) | +0.1 / +35.9 / +13.1 / +26.7 / +27.2 | −0.1 / +34.1 / +10.1 / +26.1 / +26.2 |

The table has one column per run; "std" is the standard deviation of the flux over the series divided by its mean.

![Figure 8. Laser diode without filter, 6 Nov 16:51 (log 20261106 §14). (a) GC1350 at the output focus: flux of the spot (dark-subtracted sum in a 201 × 201 pixel window) in 300 frames of 90 µs over 50 s, divided by its mean (orange); standard deviation 9 %, peak-to-peak 52 %, no slow trend. (b) SHS spot level (max grey of the spots, fraction of full scale) of 20 evaluations, each the average of 4 images of 13 ms (green); standard deviation 2.9 %. Conclusion: the diode intensity noise is fast, from frame to frame; longer exposures or averaging reduce it.](fig/diode_flux_noOD_20261106.png)

![Figure 9. Laser diode at wheel position 2 (OD 1.21), 6 Nov 17:30 (log 20261106 §14). (a) Spot flux divided by its mean: GC1350 at the output focus, 40 frames of 1 ms in 5 s (orange, standard deviation 5.4 %); Alvium at the intermediate focus, 40 frames of 183 µs in 41 s (blue): the Alvium spot is saturated in every frame, so its curve is clipped and does not measure the source. (b) SHS spot level of 20 evaluations at 106 ms, each the average of 4 images (green): standard deviation 1.8 %. Conclusion: GC1350 and SHS are well exposed with OD 1.21; the Alvium needs more attenuation (wheel position 4).](fig/diode_flux_wheel2_20261106.png)

- **Fast noise**: 9 % from frame to frame at 90 µs, 5.4 % at 1 ms; the SHS, averaging 4 images of 13-106 ms, sees 1.8-2.9 %
  (log 20261106 §14).
- **Slow drift**: the GC exposure needed for the same peak (normalised to 0.6) was ~550 µs at 16:20 and ~100 µs at 16:51
  without filter (×5.5), ~1490 µs at 17:03 and ~910 µs at 17:30 with OD 1.21 (×1.6 in 27 min). The apparent OD of
  position 2 is therefore 1.17 or 0.96 depending on which pair is used: **the OD cannot be checked with this source**;
  the values measured on 4 Nov with the HeNe stay. A wheel scan for the Alvium (17:45, `od_scan.py`) gave position 4:
  724 µs for a peak of 0.46; position 5 read ~40 times brighter than position 4 one minute earlier, so the source changed
  during the scan and that point is not used.
- **Alvium**: saturated at its minimum exposure (183 µs) at position 2; usable at position 4. *Correction in the open
  (log 20261106 §14, 17:15 and 17:35): a first reading said "not saturated" (peak 0.60 of full scale); it was a mean that
  included incomplete camera frames. With complete frames only the spot is at full scale in all 40 frames (C-57). The
  camera driver now keeps complete frames only (log 20261106 §21).*
- **Spots**: 861-872 with the diode, against 889 with the HeNe and 887-888 with the lamp. The rim spots of the diode
  pupil sit near the fixed threshold and flicker with the laser noise (Figure 10), so the exact-count gate of the HeNe
  cannot be used: the diode has its own gate, 864 ± 5 (§5).
- **Astigmatism depends on the source**: with the lamp at 13:43 (16 frames, `shs_golden measure 16 noFL_ref`, DM on the
  Fizeau flat, log 20261106 §11) Z5 = −9.6 nm and Z6 = +3.3 nm; with the diode three hours later Z5 = +34 to +36 nm and
  Z6 = +10 to +13 nm: **~45 nm of Z5 between the two sources**, with the same DM command and the same frozen settings.
  Own reading: a different source point in the fibre / injection; not tested. An SHS absolute value therefore holds
  only for the source it was taken with.

**The pupil seen by the SHS** (`data/20261106/pupil/pupil_quality.py`, method in report `output_fnumber` 3.1; log
20261106 §8, §14; C-51):

| | SLS201 lamp (10 frames, 13:01) | laser diode (6 frames, 16:54) | HeNe (30 Oct) |
|---|---|---|---|
| edge / centre (§2.6) | **0.59** | **0.37** | 0.30 |
| uniformity (§2.6) | 0.20 | 0.35 | – |
| one side brighter (first azimuthal harmonic) | 8 % | 11 % | – |
| axis ratio | 1.004 | 1.007 | – |
| 50 % edge diameter, F/# on the SHS scale | 38.20 lenslets, F/17.45 | 38.02 lenslets, F/17.53 | – |

![Figure 10. SHS pupil with the laser diode, 6 raw frames of 13 ms, dark subtracted (6 Nov 16:54, log 20261106 §14). (a) Irradiance map smoothed over one lenslet, normalised to the median inside the pupil (colour bar), axes in camera pixels (one lenslet ≈ 22 px); orange line = 50 % edge, 38.02 lenslets; the dark square in the centre is the shadow of the hole of the 45° holed mirror. (b) Azimuthal median of the irradiance against radius in units of the 50 % edge radius. What to see: the irradiance peaks at 0.2 of the radius and falls almost linearly to ~0.35 at the edge; the map is mottled on the lenslet scale, with single dark lenslets near the rim. Conclusion: strongly apodised, mottled illumination; the rim spots are weak and flicker across the fixed threshold. The same plot for the lamp (edge 0.59) is Figure 4.7d of report output_fnumber.](fig/shs_pupil_diode_20261106.png)

**What this means for the frozen configuration**: the result depends on threshold / spot brightness (§4.4), and the
spot brightness of the rim lenslets depends on the source's pupil profile. Each source therefore needs its own exposure
and spot gate (§5), and a comparison of absolute SHS values must use the same source. Differences between DM commands
remain valid with any source. The diode's frame-to-frame noise is averaged by the 4 images of each frame; its slow
drift is followed by `tune` and the max-grey gate, but frames may be rejected during long runs (A-32 in the register).

### 4.11 A single image exceeds the 4-image average by at most 2.8 % (lamp)

**With the SLS201 lamp, a single camera image is at most 2.8 % brighter than the 4-image average the SHS evaluates; the
0.90 max-grey gate cannot hide a saturated image.**

**Question** (A-30, from the correction of §4.7): SHSWorks averages 4 images per frame; an average at 0.90 of full
scale could contain saturated single images. How much brighter than the average is the brightest single image?

**Method** (`data/20261106/ave1/ave1_peaks.py 20`, log 20261106 §9): DM on the Fizeau flat, lamp, frozen configuration.
At three exposures, 20 evaluations with averaging 4 and then 20 with averaging 1 (single images), a new dark for each;
averaging and exposure restored at the end. The median, 99th percentile and maximum of the max grey of the single images
are divided by the median of the averaged frames.

| averaged level (median max grey, fraction of full scale) | single images: median / average | 99th percentile / average | maximum / average | single images at full scale |
|---|---|---|---|---|
| 0.801 | 1.002 | 1.025 | 1.028 | 0 of 20 |
| 0.879 | 1.004 | 1.016 | 1.016 | 0 of 20 |
| 0.949 | 0.999 | 1.020 | 1.021 | 0 of 20 |

At the 0.90 gate a single image reaches at most ~0.93 of full scale. **A-30 is done for the lamp** (C-52). It was not
tested with the HeNe (flux fluctuating by 10-15 %) nor with the laser diode (5-9 % from frame to frame, §4.10), where the
margin is smaller: with them the gate may have to be lowered.

### 4.12 Fitting more Zernike terms changes the low orders by at most 2 nm

**Asking SHSWorks for 25 instead of 9 Zernike terms (Fringe order 8 instead of 4) changes defocus, astigmatism and coma
by ≤ 2 nm on the same frames; differences between DM states are unchanged.**

Why: trefoil (azimuthal order 3) gives the most sensitive measure of a rotation between DM and SHS (report
`dm_calibration` 7.1), and SHSWorks returned only order 4. Method (offline, §3.3; `data/20261106/zorder/offline_eval.py`,
log 20261106 §2): 16 stored raw frames of 5 Nov (lamp, DM astigmatism ±120 nm, 3 frames per state) evaluated with orders
4, 6 and 8, dark subtraction off for all cases. Order 8 − order 4: Z4 +1.2 nm on average (at most 1.8), Z11 −1.7 nm (at
most 2.1), Z5-Z8 < 0.5 nm; each evaluation deterministic. `golden.yaml` was changed to order 8 on 6 Nov (with a history
line in the file). Absolute values of Z4 and Z11 before and after 6 Nov differ by up to ~2 nm for this reason alone.

## 5. The frozen configuration

`lab/shs_golden/golden.yaml` is the master file. A SHSWorks settings file (`golden.par`) is generated from it and
loaded into SHSWorks. Every value is then read back and compared, and the camera is checked through its native
interface. The file's checksum (SHA-256) is stored with every result, so each result records exactly which settings
produced it.

| group | values | why |
|---|---|---|
| camera | camera gain 1; exposure 32 ms with the HeNe (spots at 0.6-0.7 of full scale); averaging 4; automatic exposure off | §4.2 |
| spot finding | offset 10, threshold 450, spot size 15 px; Auto and dynamic modes off; no relative spot elimination | §4.3-4.4 |
| mask | circle of 2.6 mm centred at (6.530, 5.156) mm on the sensor, inner mask 0.60 mm | fixed set of lenslets; ~1 lenslet inside the beam edge; hole shadow excluded (§4.3) |
| Zernike | ISO 10110-5, up to order 8 (25 terms; order 4 = 9 terms until 5 Nov), normalised on the mask (2.600 mm); piston and tilts removed | fixed normalisation pupil; trefoil readable (§4.12) |
| calibration | dark subtracted, taken with the shutter at the start of each measurement; no spot reference | §3.9 |
| wavelength | 632.8 nm (was 635 nm: a 0.35 % scale error) | HeNe |
| azimuth | fixed at the factory value 7.44e-6 rad | §4.3 |
| absolute tilt, factory corrections, lenslet data | checked, never written | factory calibration |
| gates, each frame | no error; spot count of the source (table below); Zernike area 2.600 mm; max grey 0.62-0.90 of full scale; reconstruction error < 1 µm | §4.1, §4.5, §4.7, §4.11 |

**Per-source settings** (`sources:` block of `golden.yaml`, chosen with `--source`; log 20261106 §4, §21; A-29 done):

| source | exposure (starting value for `tune`) | spot gate | notes |
|---|---|---|---|
| HeNe | 32 ms | 889 ± 0 | wheel position 1 |
| SLS201 | 150 ms | 887 ± 1 | 144-185 ms seen on 5-6 Nov |
| diode (632 nm) | 110 ms | 864 ± 5 | wheel position 2 (OD 1.21); 13 ms without filter; power drifts (§4.10) |

From 6 Nov `measure` accepts a tuned exposure (it refused any exposure other than the golden one) and gates the spot
level frame by frame; the source and the gates are written into `result.json`. The bench tools that read the SHS
(`ShsWorksSensor` with `require_golden: true` in `lab/lab_config.yaml`) refuse an SHSWorks that is not on the frozen
configuration (A-26, partly done; log 20261106 §6). Why the check matters: on 6 Nov at 11:57 SHSWorks was found on the
old Auto settings again (reloaded after a colleague's session) and was put back with `apply` (log 20261106 §1).

**Procedure at the start of a session:**
1. Prepare the bench and SHSWorks:
   - SHSWorks running, TCP/IP on, state Ready (not live), Messages off (Settings/Plots/Misc./Print), "keep in
     freerun" on;
   - filter wheel at position 1, shutter open;
   - DM on the wanted command.
2. `python -m relay_align.lab.shs_golden apply` loads the configuration; it must answer "OK: SHSWorks matches
   golden.yaml". The first evaluation after `apply` needs a dark (the configuration subtracts it): `measure` and
   `tune` take one; a manual evaluation before that fails with "Error in subtracting dark measurement" (log 20261106 §1).
3. `python -m relay_align.lab.shs_golden tune` scales the exposure until the median max grey is 0.78 of full scale,
   because the source changes by 10-15 % over hours. Note the exposure in the day log. Never change the threshold
   instead.
4. `python -m relay_align.lab.shs_golden measure 20 <tag>`: a dark with the shutter, then 20 accepted frames. The
   raw frames and `result.json` (means, sd, standard errors, checksum) go to `data/YYYYMMDD/<stamp>_shs_<tag>/`.
   Use 16-32 frames for a 1.5-2.5 nm result in Z4-Z6 (§4.6).
5. If many frames are rejected for their max grey during a long session, run `tune` again.

The result depends on threshold / brightness (§4.4), so a session at a different spot brightness is not equivalent,
even with every setting frozen. The max-grey gate keeps the brightness within the range tested here: ×0.75-1.25 of
the reference with the threshold fixed (below ×0.75 rim spots are lost), ×0.5-1.25 with the threshold scaled.
With the SLS201 lamp and the laser diode the exposure and the spot gate differ: they are in the per-source table
above (A-29 done on 6 Nov).

## 6. Open points

- A-22 Stability over hours, overnight and across power cycles, with the frozen configuration and the temperature
  probes. 40 min done (§4.6). The cause of the ~10 nm random scatter of Z4-Z6 is open: it is not the laser (§4.9);
  air or vibration remain.
- A-23 Messages off in SHSWorks (user, in the program), so that errors come back through TCP/IP without pop-ups.
- A-24 Known-shape test at two brightness levels: done for astigmatism with the lamp (§4.9); coma and defocus to do.
- A-28 Why R is ~1.34 for defocus and astigmatism and ~1.1 for coma *(7 Nov: largely explained by the smaller SHS fit
  disk and the surface units, report `dm_calibration` 7.3; open: a ~3 % gain gap, a ~4 % axis anisotropy, a decentre,
  C-60; bench tests A-33, A-34)*. Three things to check:
  - the DM modes against the interferometer;
  - the mapping of the SHS pupil (transposition, 3° rotation);
  - the small opposite trends of Z5 and Z6 (§4.8-4.9).
- ~~A-29 A variant of the frozen configuration for the lamp~~: done on 6 Nov, with an entry for the laser diode too (§5).
- A-30 Max-grey gate with 4 averaged images: done for the lamp on 6 Nov (§4.11); not tested with the HeNe or the
  laser diode, whose frame-to-frame noise is larger.
- A-32 Laser-diode power stability (§4.10): flux-sensitive steps need a stable source or a flux monitor.
- Source dependence of the absolute SHS values (~45 nm of Z5 between lamp and diode, §4.10): cause not tested.
- A-27 Threshold scaled with the measured spot brightness frame by frame, tested online against the fixed threshold:
  it would remove the ×0.75-1.15 limit (§4.4). Two passes per frame: read the max grey, then set the threshold to a
  fixed fraction of it.
- A-25 Absolute accuracy: a reference wavefront (e.g. the fibre at a known distance, with the curvature removed), to
  decide the threshold / spot-size systematic of §4.3.
- A-26 The other bench tools (`baseline.py`, `bench_snapshot.py`, `ShsWorksSensor`) read the SHS with whatever settings
  SHSWorks has. *6 Nov: partly done: `ShsWorksSensor.open()` refuses a non-frozen SHSWorks (§5); frame-by-frame gating
  inside the tools still to do.*

## 7. Sources

- `logs/20261105_session.md` §1-§15
- `logs/20261106_session.md` §1-§4 (starting state, Zernike order 8, per-source settings), §5b (differential test with
  trefoil), §8-§9 (pupil with the lamp, single images), §11 (lamp reference), §14 (laser diode), §21 (driver and
  configuration changes)
- Scripts and outputs:
  - `data/20261105/shs_robust/`: `probe_state.py`, `raw_frames.py`, `gain_scan.py`, `gain_check.py`,
    `offline_eval.py` + `cases_*.json`, `paired.py`, `look_frame.py`, `make_scaled.py`, `scaled_analysis.py`,
    `flux_corr.py`, `validate_golden.py`, `sat_check.out`, `stability.py`, `dm_known.py`, `report_figs.py`;
  - `data/20261105/shs_diff/`: `dm_diff.py` -> `dm_diff_<stamp>.json/.out/_analysis.out`, `offline_eval.py` +
    `cases_thr.json`, `offline_gain.py`, `diff_figs.py`, `method_fig.py` (Figure 1);
  - `data/20261105/shs_bb/bb_check.py`;
  - 6 Nov: `data/20261106/zorder/offline_eval.py` + `cases_order.json` -> `offline_order_120137.json/.out`;
    `data/20261106/shs_diff/dm_diff.py` -> `dm_diff_120712.json/.out`; `data/20261106/ave1/ave1_peaks.py` ->
    `ave1_peaks_130647.json/.out`; `data/20261106/laser/laser_status.py` -> `laser_status_165120.*`,
    `laser_status_170955.*`, `od_scan.py` -> `od_scan_171627.out`, `alvium_inspect.py`; `data/20261106/pupil/`
    (`pupil_grab.py`, `pupil_quality.py` -> `pupil_quality_flat_130109.*`, `pupil_quality_laser_165418.*`);
    `data/20261106/20261106_134400_shs_noFL_ref/` (lamp reference, 16 frames); `data/20261106/status/status.py`.
- Code: `relay_align/lab/shs_robust.py`, `relay_align/lab/shs_golden.py`, `lab/shs_golden/golden.yaml`; tests in
  `tests/test_shs_golden.py`.
- Manual: `references/SHSWorks 12.003.3 Software Manual v01.pdf` (§2.5.1-2.5.4, §3.4-3.5, §6.1). Instructions:
  `.claude/CLAUDE_SHSWorks_ripetibilita.md`.
- Figures in `fig/`, copied from `data/20261105/shs_robust/`, `data/20261105/shs_diff/`, `data/20261106/laser/` and
  `data/20261106/pupil/`.
