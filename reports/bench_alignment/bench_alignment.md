# LAS bench: layout, metrology (FARO) and alignment

*Report — status 6 Nov 2026 · sources: session logs 21 Oct – 6 Nov 2026 · prepared with Claude (Anthropic) from the bench logs*

*30 Oct 2026: the split of the astigmatism between before and after the first focus, left open in the morning, is
answered by an interleaved A/B/A (8.1): part of the DM correction (~55 nm WF, own estimate) arises in the first relay,
so "the first relay needs no DM correction" is refuted (register C-16 REFUTED, C-31). New 8.5: how much could be gained
by aligning the first relay instead of using the DM (OpticStudio sensitivities, pointing-neutral pairs, sign not known;
hypothesis C-32). "Traced to mount stress" reworded as a hypothesis (C-25) in 1 and 8.3 (log 20261030 §4, §6).*

*3 Nov 2026: new 8.6. With the DM on the Fizeau flat the first relay shows ~160-180 nm of astigmatism (SHS), the same
with the HeNe and the SLS201 (not the source); the LO fiber y removes the Z6 part as in OpticStudio, the fiber x does
not touch the ~165 nm of Z5 (register C-35, C-36; log 20261103 §2-8). The 30 Oct estimate of 8.5 (~55 nm) is exceeded.*

*6 Nov 2026: new 7.4: the DM is rolled by ~3° about its normal as seen by the SHS (corrected in software, no shim,
user decision), the output focus on the GC stage, the hole shadow, the sources through the filter wheel and the
remote bench power (log 20261106 §5b, §7-8, §14-16, §20; register C-49, C-51, C-54). No other section changed.*

## 1. Summary

The LAS (light source / test source of the MORFEO LOR WFS module, PN0) has been moved from its original v1 geometry
(no field lens, sphere at ~660 mm) to the mechanics of the **final design** computed in OpticStudio on 21 Oct 2026
(F/17.7 and exit pupil -14 m at 1.5 um with the field lens). The moves were set and checked with the FARO arm
(23 Oct), the beam was re-aligned on camera 1 and the SHS, and on 28 Oct the flat mirror used during the alignment was
replaced by the DM (ALPAO DM97-25, BAX699). On 29 Oct the DM went on a new, lower mount and was centred on the beam
within 1 %. The astigmatism the DM has to correct at the output has two parts (30 Oct, own estimate from an
interleaved A/B/A): ~70 nm WF arises after the first focus and is attributed to **mount stress** on the 45 deg holed flat
(and possibly the sphere's radial grub screw), a hypothesis (register C-25); ~55 nm arises in the first relay (fiber,
OAP1, DM, OAP2) and could in principle be removed by a fiber decentre plus a DM tilt that keeps the pointing (8.5,
hypothesis C-32). The field lens is not installed yet: all bench measurements below are without it.

| item | target / model | as built (measured) | source |
|---|---|---|---|
| LO fiber, dichroic, OAP1, REF fiber | +7.85 mm in Y | residuals 0.04-0.18 mm; dichroic 0.47 mm | log 20261023 §3-§3d, §9b |
| flat (DM position) | +15.69 mm along OAP2 -> DM | residual (-0.15 Y, +0.08 Z) mm, face +0.40 deg | log 20261023 §3i |
| sphere vertex from the holed-mirror hole | 603.91 mm | **603.87 mm**, axis within 0.05 deg of the original | log 20261023 §11c |
| holed mirror -> output focus (632.8 nm, no field lens) | 904.3 mm (OpticStudio) | **905 mm** (tape, +-1 mm per leg) | log 20261027 §10 |
| camera 1 (Alvium) | own NIC | 192.168.35.114 on "Ethernet 4", full-rate frames | log 20261022 §4b, log 20261023 §5 |
| DM centring on the beam (hole shadow vs pupil on the SHS) | < 1 % of the pupil | **+0.6 % (x) / +0.3 % (y)** at 15:30 CET, 29 Oct; +1.1 % / +0.5 % at 18:44 after re-pointing (28 Oct: +3.1 % / -0.7 %, superseded) | log 20261029 §4, §14 |
| DM mount height | - | new mount, 0.63 mm lower, installed 29 Oct (28 Oct: 0.63 mm too high) | log 20261028 §14, log 20261029 §4 |
| astigmatism at the output, DM on the membrane flat | none from misalignments after the first focus (OpticStudio) | ~70-90 nm WF (Z6), attributed to **mount stress** of the holed flat (hypothesis); ~0 when the flat was only resting | log 20261029 §6, §8, §14 |
| astigmatism from the first relay (DM on the membrane flat) | 0 when aligned (OpticStudio) | ~55 nm WF common to both foci (own Maréchal estimate from the A/B/A) | log 20261030 §4, §6 |

Main open issues: a stress-free mount for the 45 deg holed flat (section 8), the bench output F/# being 5-7 % slower
than OpticStudio for the same stop (see report `output_fnumber`), the field lens still to be installed, and a FARO
record of the flat plane before the swap that is not in the logs.

![Light path in the LAS: fibers, dichroic, OAP1, DM, OAP2, holed mirror, sphere, fold, output focus](fig/optical_path_diagram.png)

## 2. Requirements

### 2.1 What the LAS must provide to the PN0 tests

From the MAIT plan `E-MAO-PN0-INA-PLA-001_03`, §10.4 (tests PN0-T-01..52), §9.4 and §10.3.2.4 (log 20261021 §1).
Conversions for F/17.7 and the 39 m ELT pupil: 1 mas on sky = 3.3 um in the focal plane = 47 nm of Z2/Z3 (Noll RMS).

| test | LAS must provide | indicative LAS target |
|---|---|---|
| T-07 REF WFE | residual WFE known in absolute terms, stable during the AST scan | known to +-10 nm, drift <= 5 nm |
| T-06 LO diffraction limited (J+H) | WFE << lambda/14 in band | <= ~50 nm in J+H |
| T-22 FCO | stable LAS focus, calibrated source Z motion | Z4 stable to <= 3 nm |
| T-05 / T-30 sensitivity, pointing | negligible source tip/tilt jitter and drift | <= 0.3 mas (~1 um at focus) |
| T-20 PSM | pupil stop movable by a known amount, stable pupil | << 0.1 REF sub-aperture |
| IT-14 (prerequisite) | beam on the reference | TT < 0.1 mm, focus < 0.2 mm |

The status of each test (stability, photometry, spectral band) is outside this report; see log 20261021 §1.

### 2.2 Optical requirements of the final design

User's requirements, 21 Oct 2026 16:50 CEST (log 20261021 §2.9):
- **F/17.7** and **exit pupil -14 m**, with the field lens in, at the LO WFS focus at **1.5 um**;
- extraction (fold-mirror centre -> focus) **>= 967 mm** (mechanics under the source);
- radii of curvature of all optics fixed (optics in the lab);
- DM mask major axis **<= 22.5 mm** (membrane);
- move fibers, OAPs, DM and the 45 deg fold mirror as little as possible.

## 3. Layout and design

### 3.1 Optical path

LO and REF fibers (REF through a 3 mm plate, the dichroic at 45 deg, in its diverging beam) -> OAP1 (collimates) -> DM
at 15 deg AOI with the pupil mask (a flat mirror in the DM position during the alignment) -> OAP2 -> intermediate focus
in the hole of a holed 45 deg mirror -> spherical mirror, which re-images the focus -> holed mirror -> fold on the table
-> output focus (SHS, or the GC1350 for the F/# scans). Camera 1 sees the intermediate focus through a pellicle
(log 20261021 §2.1, log 20261023 §13 diagram). OAP1/OAP2: parent R = 250 mm (f = 125 mm), conic -1, off-axis 66.987 mm
(OpticStudio, log 20261027 §13).

![Bench on 23 Oct 2026, 15:21 CEST, after the moves (REF fiber measurements)](fig/bench_photo_20261023.jpg)

### 3.2 Models and two pitfalls

Models are run in OpticStudio 26.1.4 on the lab PC (zospy 2.2.0), always with **ray aiming Real** (log 20261021 §2.8):
- the DMS_LAS files have ray aiming Off: Zemax then does not aim the chief ray at the DM centre, and v0 "as designed"
  gives F/17.74 and exit pupil -14.3 m; with aiming Real the same file gives **F/19.31 and +3.9 m**. Values computed
  with aiming Off were removed;
- in `260318_DMS_LAS_v4.zmx` configuration 4 the image plane does not follow the thickness of surface 33: analysis
  copies are made (single configuration, ignored surfaces made air, Quick Focus).

### 3.3 Bench before the moves (v1 geometry, no field lens)

The bench was aligned as v1 without field lens, DM (or flat) at 225.38 mm Zemax thickness from both OAPs, sphere at
~660 mm from the intermediate focus (tape). Distances re-measured with the tape on 22 Oct: focus -> sphere 660 mm,
sphere -> final focus 1255 mm; OpticStudio puts the focus at 1255 mm for a sphere RoC of **865.1 mm**, inside the test
report value 862 +- 4 mm (Zemax file 862.4 mm). The sphere geometry is therefore as specified (log 20261022 §5f).

### 3.4 Final design (OpticStudio, 21 Oct)

Field lens = v0 "EW dummy" (N-BK7 meniscus, R -190 / -196.86 mm, 15 mm) at 120 mm after the fold, as in v0 (position
on the bench to be confirmed). Single wavelength, ray aiming Real (log 20261021 §2.9).

| | before | **final design** |
|---|---|---|
| sphere d (intermediate focus -> sphere) [mm] | 660 (tape) | **603.91** |
| DM -> OAP2, Zemax thickness [mm] | 225.38 | **241.07** (+15.69 along OAP2 -> DM) |
| OAP1 + fibers, shift in Y [mm] | 0 | **+7.85** |
| OAP1 -> DM, Zemax thickness [mm] | 225.38 | 238.97 |
| DM mask, major (plane of incidence) x minor [mm] | 20.0 x 19.3 | 20.61 x 19.71 |
| F/# at 1.5 um, field lens in (tan / sag) | - | **17.70** (17.61 / 17.79) |
| exit pupil at 1.5 um [m] | - | **-14.00** |
| extraction at 1.5 um [mm] | - | **968.0** |

Alignment targets with the HeNe (632.8 nm), same mechanics:

| 632.8 nm | F/# | SHS pupil (f = 50 mm) [mm / lenslets] | extraction [mm] | exit pupil [m] |
|---|---:|---:|---:|---:|
| field lens IN | 17.70 | 2.825 / 37.7 | 968.5 | -14.11 |
| field lens OUT | 16.89 | 2.960 / 39.5 | 904.3 | -19.11 |

- Moving the DM by 1 mm along the OAP2 -> DM leg moves it by (0.5, 0.866) mm in (Y, Z); OAP1 + fibers follow with a
  pure Y shift (log 20261021 §2.8). Hence +7.85 mm in Y for OAP1, dichroic and both fibers.
- Sensitivity around d = 595-604 mm: exit pupil ~-0.9 m and F/# ~0.11 per mm of sphere position (no-field-lens
  study, log 20261021 §2.8).
- Surface-to-surface chief-ray distances in the final design: **OAP1 -> DM 230.00 mm, DM -> OAP2 232.10 mm**
  (Zemax thickness minus the 8.97 mm OAP sag at 66.987 mm off axis; 216.41 mm before the moves; log 20261028 §4).
- A no-field-lens variant (sphere 595.48 mm, DM +18.05 mm) computed earlier the same day is **superseded** by this
  design (log 20261021 §2.8).

### 3.5 As built vs model

| quantity | OpticStudio | bench | source |
|---|---|---|---|
| sphere vertex from the hole | 603.91 mm | 603.87 mm (FARO) | log 20261023 §11c |
| holed mirror -> output focus, 632.8 nm, no FL | 904.3 mm (903.4 / 920.0 for R 862.4 / 865.1 at the FARO position) | 905 mm (tape) | log 20261027 §10 |
| beam just before OAP2, 23 mm ring on the flat [mm] | 23.00 x 22.22 | 22.72 (vertical) x 21.73 (horizontal) | log 20261027 §12-13 |
| OAP reflected focal length | 134.2 mm | 135-136 mm (OAP surface -> focus, user) | log 20261027 §13 |

- The earlier extraction ~913 mm (285 + 628, tape, log 20261026 §1) is **superseded** by 905 mm. The tape "sphere ->
  holed mirror" of 610 mm does not use the FARO end points (vertex, hole centre); the FARO value stands.
- The relay after the intermediate focus (sphere RoC and position) agrees with the model. The bench output F/#
  is nevertheless ~7 % slower than the model for the same stop; combining the small bench/model differences above
  explains ~2.7 % (own estimate, not a model run), **~4 % remains unexplained** (log 20261027 §13). Details: report
  `output_fnumber`.

![Collimated beam just before OAP2 on mm paper, 23 mm ring on the flat, HeNe (27 Oct 2026)](fig/beam_before_oap2.png)

## 4. Metrology with the FARO arm

### 4.1 Method and reader

- CAM2 11.88 files (`.fcdx`, in `data/cam2/`) are read directly: OLE2 compound file, SQLite databases and the CAM2
  document (5-byte header + raw deflate -> .NET BinaryFormatter / MS-NRBF object graph). Reader and feature export in
  `data/20261023/faro_261022/` (`nrbf.py`, `fcdx_features.py`); the construction tree and the creation time of every
  feature are also read (log 20261023 §1, §3a, §3c).
- Check of the reader: corners recomputed from the measured planar lines coincide with the CAM2 intersection points
  within 0.00 um (log 20261023 §3a). Intersection points, offset points and angles are therefore not needed in CAM2.
- Frame "Coordinate System 1": origin table hole 1, Z from hole 1 to hole 2, X = table normal (Plane 1). Hole spacings
  1-2 = 525.08 mm, 1-3 = 778.84 mm (log 20261023 §2).
- Conventions agreed for every session (`references/faro_measurement_conventions.md`): same three holes and table
  plane; one group per element; two long edges of each mount base before and after (corner + in-plane rotation); the
  face plane for mirrors whose angle matters; planar lines projected on the table plane; a new file per step.
- Probing repeatability ~0.2 mm, from re-measuring the flat rim and face (log 20261023 §3g).

![FARO features of 22 Oct in the table plane (Coordinate System 1)](fig/faro_layout_table_frame.png)

### 4.2 Results of the moves (22-23 Oct)

Targets from the final design (section 3.4). All values in Coordinate System 1, each move measured within one session.

| element | measured move | residual vs target | in-plane rotation | source |
|---|---|---|---:|---|
| LO fiber mount (corner A) | (+7.891 Y, +0.017 Z) mm | (+0.041, +0.017) mm | -0.38 deg | log 20261022 §5h, log 20261023 §3 |
| dichroic (mirror centre) | (+7.752 Y, +0.457 Z) mm, height +0.32 mm | (-0.098, +0.457) mm; **-0.46 mm along its normal** | -0.45 deg (face) | log 20261023 §3c |
| OAP1 mount base (centre) | (+7.892 Y, -0.029 Z) mm | (+0.042, -0.029) mm | +0.001 deg | log 20261023 §3d |
| flat (DM position), rim centre | 3 steps, total A 4.11 / B 15.13 mm on the base guides (targets 4.28 / 15.10) | **(-0.15 Y, +0.08 Z) mm** | **+0.40 deg** (face) | log 20261023 §3g-§3i |
| REF fiber base (centre) | (+7.76 Y, -0.16 Z) mm, after one correction | (-0.09, -0.16) mm | -0.06 deg | log 20261023 §9-§9b |
| sphere vertex | -53.87 mm along its axis + tip/tilt | hole -> vertex 603.87 mm (target 603.91) | axis within 0.05 deg of the original | log 20261023 §11-§11c |

- **Flat:** the mount is turned by 13 deg 58' to the table Y axis, so the 15.69 mm move was split on the base guides
  (~4.3 mm along the face, ~15.1 mm along the normal). The first correction was made in the wrong sense on guide A
  (+4.62 instead of -3.39 mm); the third step put it on target. The face turned by +0.40 deg during the moves
  (face angle 14.11 -> 14.51 deg), recovered later with tip/tilt on camera 1 (log 20261023 §3e-§3i).
- **Dichroic:** the reflecting face ended 0.46 mm off along its normal, i.e. ~0.65 mm change of the fiber -> OAP1 path
  (own geometry, 2 x 0.46 x cos 45 deg). This defocused the beam between the OAPs and was compensated by refocusing the
  LO fiber (section 6.2), not by moving the dichroic again.
- **REF fiber:** the first check had one bad side (Line 31, +0.99 deg against -0.09 deg for the others); after a -0.80 mm
  correction the four sides agree within 0.014 deg (log 20261023 §9a-§9b).
- **Sphere:** original vertex at **657.88 mm** from the hole (tape 660). First move left +1.53 mm and turned the axis by
  0.32 deg; a second step and a tip/tilt adjustment gave 603.87 mm and the original orientation within 0.05 deg. The hole
  is 1.4 mm off the sphere axis (0.14 deg), mostly from a -0.67 mm Y shift of the vertex during the move. The vertex is
  computed from the rim circle; if the rim is the outer edge of a chamfer the vertex may shift by up to the sag
  (1.86 mm) (log 20261023 §11-§11c).
- **Holed mirror:** hole diameter 5.33 mm, mirror normal 45.03 deg from the table normal (log 20261023 §11).

![Flat mirror move: mount edges, rim and face before/after; target vs measured on the mount axes](fig/faro_flat_move.png)

![Sphere vs the hole of the 45 deg mirror: original position and after the move and tip/tilt adjustment](fig/faro_sphere_move.png)

![FARO checks: final residual and in-plane rotation of each moved element](fig/faro_residuals_summary.png)

### 4.3 Caveat: the frame of 22 Oct vs 23 Oct

The arm was moved between 22 and 23 Oct and the frame was rebuilt by re-measuring the holes and the plane. CAM2 then
re-expressed the 22 Oct features with the arm's displacement: rigid transform of **-0.070 deg** and ~(-0.47, +0.15) mm
(log 20261023 §3c). Moves measured within one session are valid; positions of 22 Oct features (LO fiber "after", OAP1
corners) are not comparable with 23 Oct positions. Rule added to the conventions: relocate the arm on the three holes
("move device") instead of re-measuring the frame features.

## 5. Cameras and acquisition

### 5.1 Camera 1 (intermediate focus)

- Until 21 Oct: Allied Vision GC1350 (192.168.34.111, 4.65 um pixels) behind the pellicle. Replaced on 21 Oct by an
  **Allied Vision Alvium G1-2040m** (4512 x 4512, Sony IMX541, 2.74 um, global shutter) (log 20261021 §2.7).
- 21 Oct: frames lost or corrupted on full 20 MP frames; worked around with a fixed 1024 x 1024 ROI at (1744, 1744).
- 22 Oct, cause found (log 20261022 §2-§3): the SHS camera (Baumer VCXG.2-124M, 192.168.34.113) was streaming
  **~127 MB/s continuously** on the same 1 Gbit link (left acquiring by SHSWorks or GenICam Browser). With the SHS camera
  unplugged the Alvium delivered 120/120 full frames at ~122 MB/s and 2044/2044 ROI frames at 102 fps.
- Fix: **Alvium on its own NIC**, Realtek "Ethernet 4" 192.168.35.55, camera **192.168.35.114**, jumbo frames; the SHS
  and the rest stay on "Ethernet" (192.168.34.x) (log 20261022 §4b).
- 23 Oct: the camera came back with 576-byte GigE packets; the viewer now runs `GVSPAdjustPacketSize` at every open
  (9000 bytes) and a 100 MB/s throughput limit; 16/16 full frames complete (log 20261023 §5).
- Camera-1 viewer `python -m relay_align.lab.cam_viewer` with crosshairs saved in `lab/cam1_crosshairs.yaml`;
  robust spot finder (`analysis.spot_stats_robust`) after a hot pixel was once taken as the spot (log 20261022 §5).
- A faint ghost (double reflection, mirror-type ND) widens the spot slightly; centroid effect ~3 um (log 20261022 §5).

![Alvium: intact frames vs data rate, with and without the SHS camera streaming on the same link](fig/alvium_frames_vs_rate.png)

### 5.2 SHS and output cameras

- SHS: Optocraft SHR4-075-GE (75 um lenslets) behind a Thorlabs AC254-050-B (f = 50 mm), read with SHSWorks over
  TCP/IP; `scripts/step_snapshot.py` records SHS and camera 1 read-only (log 20261021 §2.3, log 20261026 §4).
- The SHSWorks evaluation area clips the pupil by ~1.5 lenslets per axis: pupil sizes are taken from the raw frame with
  the 50 % edge of the local step (log 20261022 §5c, log 20261023 §14).
- The position of the SHS collimating lens (conjugation of the pupil on the lenslets) changes the measured pupil by up
  to ~4 %; it is kept fixed at the sharpest position of 26 Oct 16:04 CET (log 20261026 §8-§10).
- SHSWorks absolute tip/tilt (Z2/Z3) is not trustworthy (sign flip, x8 between runs) and is not used (log 20261026 §10).
- GC1350 (192.168.34.111) reused from 26 Oct in the output beam on a Thorlabs MTS50/M-Z8 stage (KDC101, serial
  27005591) for the F/# scans; see report `output_fnumber`.
- 27 Oct incidents (not investigated): the GC1350 disappeared from Vimba and the Alvium viewer lost its camera while the
  viewers were restarted; the KDC101 lost its homing when two viewers opened the stage (log 20261027 §14).
- 29 Oct, after the power cycle: the GC1350 returned only incomplete frames with 9000 B packets (complete with 8228 B
  and 1500 B; NIC jumbo 9014 B); the viewer now steps the packet size down after 3 incomplete frames. The MTS50 reads
  0.000 mm and is **not homed** after a power cycle: Home before moving (log 20261029 §2).
- The Alvium has a single saturated **hot pixel at (2648, 2984)**, brighter than a dim spot: on 29 Oct it was taken for a
  "ghost" and then for an empty sensor; spot finders now median-filter (3 x 3) before locating (log 20261029 §11).
- SHSWorks software pupil mask: changing it (r 18.6 -> 19.1 lenslets, ~1000 -> 1083 points) made the absolute SHS
  Zernikes unreliable (~370 nm with any DM command, larger scatter); the old mask is kept as the SHS reference
  (log 20261029 §12-14).

### 5.3 Operator tools (29 Oct)

Double-click launchers in `tools/` (shared `_env.bat`, code in `relay_align/lab/`, see `tools/README.md`) (log 20261029 §2, §9):
- `alvium_crosshair.bat` -> camera-1 viewer with crosshairs; windows now open inside the Windows work area (taskbar on
  the left on this PC), image decimated to fit. Use **Auto** exposure before reading the offset.
- `gc_stage.bat` -> GC1350 pupil/spot viewer with an MTS50 box (Home, move, steps, presets focus 5 mm / pupil 45 mm) and
  `--target x y` (crosshair at a saved spot position, offset readout, zoom with 5/10/20 px rings).
- `dm_flat.bat` -> `dm_flat_gui`: choose a command (default: the last one held), actuator map and statistics,
  Apply and hold / Release; writes the same run log as `dm_hold.py`. It flags another holder of the DM: two holders
  hold the last command sent, and the first one to close resets the DM to zero (log 20261029 §11).

## 6. Alignment history and current state

### 6.1 Step 0: v1 alignment with the flat (22 Oct)

On 21 Oct a pupil check found that something had moved during the morning measurements (Z2 -2.1 um, Z4 +76 nm,
astigmatism and coma up within an hour), so the bench was re-aligned (log 20261021 §2.5). Step 0 (22 Oct 13:13-13:16
CEST): v1 alignment, flat mirror in the DM position with a circular 19.3 mm mask, SHS centred on the beam, a thread
crosshair on the sphere to centre the pupil on the hole shadow (log 20261022 §5).

| step 0, 22 Oct | value |
|---|---|
| camera 1 spot | (2239.1, 2395.6) px = (+41, -28) um from the 21 Oct reference (2224.2, 2405.7) px |
| SHS hole offset | (+0.04, -1.03) % of the pupil |
| SHS, PTT removed | 69 nm RMS; Z4 +33, Z5 -15, Z6 -55, Z7 +19, Z8 +9, Z11 +10 nm |

![Thread crosshair used to centre the pupil at the sphere (22 Oct 2026, 13:04 CEST)](fig/sphere_thread_crosshair_20261022.jpg)

### 6.2 Step 1: after the moves (23 Oct)

| run (23 Oct, CEST) | camera 1 spot FWHM major x minor [um] | SHS Z4 / Z5 / Z6 [nm] | note | source |
|---|---|---|---|---|
| step 1, 13:25 / 13:58 | 51 x 14 (focal line) | 465 / 13 / 275 | defocus + 0/90 astigmatism after the moves | log 20261023 §6-§7 |
| **step 1b, 14:33 / 14:35** | **21 x 18** | **-7 / -2 / 3** (45 nm RMS PTT removed) | LO fiber refocused on the shear plate | log 20261023 §8-§8a |
| step 1c, REF fiber, 15:20 / 15:33 | 53 x 11 (focal line) | -11 / 39 / 407 | astigmatism of the 3 mm dichroic plate | log 20261023 §10-§10a |

- The shear plate showed the beam after OAP1 not collimated; refocusing the LO fiber removed both defocus and
  astigmatism: the cause was the fiber -> OAP1 distance changed by the dichroic offset (section 4.2).
- REF fiber: OpticStudio (v0, configuration 1, plate in the diverging beam) gives **292 nm (N-BK7) / 334 nm (F_SILICA)**
  of Z6 from the plate with the 19.3 mm pupil, against 404 nm measured (REF - LO): the plate explains ~70-80 %. The file
  says F_SILICA, the operator N-BK7 (log 20261023 §12).
- REF - LO spot on camera 1: (-10, +19) um, not yet co-aligned (relative tolerance 5 um) (log 20261023 §10a).

![Camera 1 spot shapes: step 0, step 1, step 1b (LO refocused) and the REF fiber](fig/cam1_spot_shapes.png)

![SHS wavefront maps on the same scale: LO before / after refocusing and REF fiber](fig/shs_maps_step1.png)

### 6.3 Sphere and SHS at the new focus (23-26 Oct)

- Sphere moved and adjusted with the FARO (section 4.2): vertex 603.87 mm (log 20261023 §11c).
- 26 Oct, SHS at the new focus, HeNe, 19.3 mm mask: Z4 -20, Z5 0, Z6 +45, Z7 -9, Z8 -9, Z11 +18 nm, 58 nm RMS PTT
  removed, hole offset (+0.39, -0.78) % (log 20261026 §2).
- 26 Oct, 19.3 mm mask removed, beam limited by a Thorlabs retaining ring (23 mm inner diameter): SHS 81 nm RMS PTT
  removed, hole offset (+0.17, +0.66) % (log 20261026 §5). The F/# measurements with this ring are in report
  `output_fnumber`.

### 6.4 Camera 1 reference positions

| reference | spot [sensor px] | conditions | source |
|---|---|---|---|
| "KL flat 2026-10-21" | (2224.2, 2405.7) | DM + KL flat, v1 geometry, tolerance 100 um | log 20261021 §2.7 |
| step 1b (LO) | (2226.2, 2399.6) | flat, final-design mechanics | log 20261023 §8 |
| **"pre-DM swap 2026-10-27"** (active) | **(2214.8, 2410.3)** | flat + 23 mm ring, HeNe, saturated (centroid only), tolerance 20 um | log 20261027 §14 |

On 28 Oct morning the spot was found (-80, +136) um from the pre-swap target with an astigmatic output focus; the user
re-focused camera 1 and adjusted fiber x/y and the flat tip/tilt, which brought the line-focus separation at the output
from ~1.5 mm to ~0.5 mm (log 20261028 §2-§3).

## 7. DM swap and centring on the beam

### 7.1 Preparation (27 Oct)

Plan agreed with the user (log 20261027 §14):
- FARO on the flat surface plane and mount edges before removing it; DM on the same plane and incidence (15 deg),
  so that the SHS conjugation and the mask scaling stay valid;
- camera 1 for the DM tip/tilt: target crosshair "pre-DM swap 2026-10-27" saved (section 6.4);
- GC1350 in the defocused output beam for the centring of the stop on the beam: new viewer
  `relay_align/lab/gc_pupil_viewer.py` (beam edge = stop outline, illumination centroid, hole shadow; "Save reference"
  -> `lab/gc_pupil_ref.yaml`). The reference was **not saved** on 27 Oct (camera unavailable);
- SHS afterwards for the DM flat and the pupil check.

The 28 Oct log does not record the FARO measurement of the flat plane nor a saved GC1350 reference before the swap.

### 7.2 Swap and centring (28 Oct)

- 13:04 CET: ALPAO DM97-25 BAX699 installed in place of the flat and powered; last KL flat of 20 Oct held (log
  20261028 §5). The focal-plane sharpness optimisation that followed found +0.113 um RMS of focus: the swap had moved the
  output focus (log 20261028 §6; details in report `dm_calibration`).
- 16:30 CET: new mask (cut for F/16.89, 20.2 x 22.8 mm V x H as given for the cut; as cut 20-20.5 x 22-22.5 mm, user estimate of 29 Oct, to be confirmed by the mechanic, log 20261029 §15; same standoff; sizing in report `output_fnumber`)
  mounted, SHS back. The pupil edge looked centred on the SHS, the hole shadow of the 45 deg holed mirror did not
  (log 20261028 §12).
- Orientation: SHS vertical = plane of reflection on the DM = bench horizontal (log 20261022 §5d, log 20261028 §12).
  Values in mm are own scaling of the lenslet offsets to the ~20.2 mm beam.

| SHS, 50 % edge on the raw frame | 26 Oct 15:04, flat + 23 mm ring | 28 Oct 16:35, DM + new mask | 16:50 | **17:03, after a DM move** |
|---|---|---|---|---|
| pupil [lenslets] / axis ratio | 39.88 / 1.030 | 37.93 / 1.007 | 37.98 / - | 37.93 / - |
| hole - pupil, SHS x (bench vertical) | -0.9 % | +3.3 % (~0.67 mm) | +3.0 % (~0.61 mm) | **+3.1 % (~0.63 mm)** |
| hole - pupil, SHS y (plane of reflection) | +2.1 % | +3.1 % (~0.63 mm) | +3.2 % (~0.65 mm) | **-0.7 % (~-0.14 mm)** |

- Tip/tilt moves hole and edge together; the fix for a decentring is a translation of DM + mask (log 20261028 §12).
- After the 17:03 move the plane-of-reflection axis is within the 1 % tolerance; the pupil moved 1.67 lenslets on the
  SHS, which has to be re-centred along y (log 20261028 §13).
- The bench-vertical offset (~0.63 mm) could not be corrected with that mount: **the DM mount was too high by
  0.63 mm**; a new mount was 3D-printed and installed on 29 Oct (log 20261028 §14; section 7.3).
- Assumption: the hole shadow marks the beam axis (hole centred on the beam at the holed mirror); not verified.
- The hole shadow is 2.4 times larger than on 26 Oct (3.45 vs 1.46 lenslets), with a different source (halogen in
  fiber vs HeNe); not investigated.

![Raw SHS frame with the DM and the new mask: 50 % edge outline and hole shadow (28 Oct 2026, 16:35 CET)](fig/shs_dm_mask_pupil.png)

### 7.3 New DM mount and final centring (29 Oct)

The user lowered the DM on a new mount; DM held on the 28 Oct sharpness command. Same method (50 % edge on the raw SHS
frame, `data/20261029/shs_mask/`); mm are own scaling to the ~20.2 mm beam (log 20261029 §4, §14):

| SHS, 50 % edge | 28 Oct 17:03 | 29 Oct 14:39, new mount | 15:13, DM moved in y | **15:30, corrected** | 18:44, end of day |
|---|---|---|---|---|---|
| pupil [lenslets] / SHS F/# | 37.93 / 17.58 | 37.99 / 17.55 | 38.44 / 17.34 | **38.20 / 17.45** | 38.19 / 17.46 |
| hole - pupil, SHS x (bench vertical) | +3.1 % (0.63 mm) | +0.4 % (0.08 mm) | +0.4 % | **+0.6 % (0.12 mm)** | +1.1 % (0.23 mm) |
| hole - pupil, SHS y (plane of reflection) | -0.7 % (-0.14 mm) | -3.6 % (-0.73 mm) | +1.5 % (+0.29 mm) | **+0.3 % (0.06 mm)** | +0.5 % (0.10 mm) |

- The new mount removed the vertical 0.63 mm, but shifted the DM sideways (-1.10 lenslets in SHS y). The first
  horizontal move of DM + mask overshot (+1.93 lenslets for +1.37 requested); the correction brought **both axes within
  the 1 % tolerance at 15:30**.
- The pupil size changed between grabs (37.99 -> 38.44 -> 38.20 lenslets) although DM and mask moved together; cause not
  identified (log 20261029 §4).
- 18:44, after the mount-stress tests, re-pointing and SHS re-centring (old SHSWorks software mask): +1.1 % / +0.5 %,
  i.e. the bench-vertical axis is again marginally outside the 1 % tolerance (log 20261029 §14).

![Raw SHS frame after the final DM centring: 50 % edge and hole shadow (29 Oct 2026, 15:30 CET)](fig/shs_fnumber_raw_153008.png)

### 7.4 State of 6 Nov: DM roll, output focus, hole shadow, sources

*New on 6 Nov 2026.*

**The DM is rolled by ~3° about its normal relative to the SHS; it is handled in software, not by a shim.** The DM sits
on a tip/tilt stage whose tilt acts as a rotation of the DM about its normal ("roll", user). The SHS reads a rotation
of 3.0 ± 0.1° between the DM command patterns and its lenslet grid, the same for coma, astigmatism and trefoil (method
and data: report `dm_calibration` 7.1-7.2; C-49). A caliper reading of the stage edges, 31.46 and 35.24 mm above the
board and 110 mm apart, gives 1.97° (own arithmetic, asin(3.78 / 110)); the remaining ~1° comes from elsewhere (SHS
clocking, fold geometry) or from the caliper reading (log 20261106 header, §5b). A shim of ~3.4 mm at the actuator was
planned in the morning; **user decision at 17:46: no shim**, the DM command basis is rotated in software by −3°
(residual ≤ 0.05°, C-54), and the angle is re-measured after the field lens (A-13; A-31 superseded).

**Output focus on the MTS50 stage.** After the power cycle the stage was not homed (as on 3 Nov, C-37) and was homed at
12:5x. Spot size on the GC1350 (FWHM from the area above half maximum; second-moment σ) against stage position, lamp,
one exposure-adjusted frame each (`data/20261106/fnum/gc_check.py`, log 20261106 §7):

| stage x [mm] | 2 | 4 | 5.5 | 6.0 | 6.5 | 8 | 10 |
|---|---|---|---|---|---|---|---|
| FWHM [µm] | 42 | 45 | 24 | 22 | 22 | 33 | 50 |
| second-moment σ [µm] | 76 | 38 | 22 | 19 | 23 | 39 | 74 |

Best focus at x ≈ 6.0 mm (27-28 Oct: 3-5 mm). The DM was cycling the modes of another test during these frames, so the
spot size is not a quality number. The spot moves by ~30 px in y over 8 mm of stage (stage axis ~2.6° off the beam,
log 20261030 §8). Later estimates of the focus on the same day: 6.37 mm (Fresnel fit, lamp), 6.06 mm (Fresnel, diode),
5.785 mm (best sharpness, diode, DM on the SHS flat) (report `output_fnumber` 4.7, `dm_calibration` 7.5).

**Pupil and hole shadow on the SHS** (report `output_fnumber` 4.7; C-51): round (axis ratio 1.004-1.007); the shadow of the
hole of the 45° holed mirror is 10 % of the pupil diameter and 1.24 lenslets (3 % of D) off the pupil centre along the
camera y axis, 0.05 lenslet along x. On 5 Nov it was 1.4 lenslets off along the same axis (C-44, other coordinates; the
direction was not re-compared). With the DM centring of 29 Oct (7.3) the hole - pupil offsets were within 1 %; the 6 Nov
value, 3 %, is measured with another estimator on the same quantity and is not yet reconciled with 7.3.

**Sources and attenuation.** From 6 Nov the SLS201 lamp, the HeNe and a 632 nm laser diode all reach the LO fibre through
the FW102C filter wheel and are swapped by hand by the user; the OD3 of 29 Oct is no longer on the GC flange (log
20261106 §6, §14). With the diode: wheel position 2 (OD 1.21) for the GC and the SHS, position 4 for the Alvium. The
diode power drifts (×1.6 in 30 min) and jumps 5-9 % from frame to frame (C-55).

**Bench power.** The bench is fed through a remote mains plug (Meross MSS210, `tools/bench_power.bat`,
`relay_align/lab/meross_plug.py`, which refuses to switch off without a typed confirmation or while a program may hold
the DM). **Once the bench is switched off, the DM cannot be switched on again until the user is on site.** On 6 Nov:
DM hold stopped at 18:09:46 (DM reset to zero), bench off at 18:10:21 (log 20261106 §20).

## 8. Astigmatism at the output: mount stress and first-relay share (29-30 Oct)

### 8.1 Observation

With the DM on its membrane flat (Fizeau, `bench/flatPosition.fits`) the camera at the intermediate focus (Alvium) has
its best PSF (SR 0.50-0.55, own pixel-integrated Airy model), while the output focus (GC1350, SR 0.32-0.50) and the SHS
(~88-111 nm WF RMS without PTT and focus, mostly Z6 -61 to -78 nm, Z5 +19 to +63 nm) need a DM correction. **The
aberration seemed to arise after the first focus**, common to the GC and the SHS arms (log 20261029 §5-7). *(Corrected
30 Oct: refuted.)* At 18:48 the GC-optimised DM command already improved the Alvium (SR 0.69 against 0.54, log 20261029
§14), and an interleaved A/B/A on 30 Oct (three pairs, each camera at its best DM focus) confirmed it: with the GC flat
instead of the membrane flat the Alvium SR goes from **0.50 ± 0.02 to 0.66 ± 0.02** and the GC SR from 0.32 ± 0.02 to
0.72 ± 0.02 (own SR model; log 20261030 §4). Own Maréchal estimate: ~55 nm WF of the correction arises in the first
relay, ~70 nm after the first focus (register C-16 REFUTED, C-31). Table, figure and method in report `dm_calibration`,
section 6.5; consequences for the alignment in 8.5.

### 8.2 OpticStudio sensitivity of the current bench

Matrix rebuilt on the current bench model (`261020_DMS_LAS_v0.zmx`, LO channel, 28 Oct set-up, no field lens, sphere
R -862.4 mm at 603.87 mm, ray aiming Real, circular stop on the DM; `data/20261029/zemax/README_sens.md`, `sens_now.npz`)
(log 20261029 §6):
- **Astigmatism comes only from the first relay**: fiber, OAP1, DM, OAP2 give the same Z5/Z6 at the intermediate and the
  final focus within 0.2 %. Largest per 0.1 mm / 1 mrad: OAP1 rx/ry -109 / -99 nm, DM rx/ry +73 / +70 nm, LO fiber x/y
  ±54 nm.
- After the first focus at most ~4 nm per 0.1 mm (SPHERE.z) of astigmatism; coma ≤ 5-6 nm per mrad of sphere tilt;
  the holed flat x/y/rx/ry act on pointing and the hole footprint only.
- Nominal final plane: Z4 -22.5, Z11 +17.4 nm (sphere spherical aberration); intermediate focus aberration-free.
- Caveats: LO fiber x and OAP1 x have exactly opposite columns (rank-deficient); the DM-footprint rows are zero (stop on
  the DM).

Hence a misalignment that produced the output astigmatism would show it on camera 1 too. In the 16:xx data it did not,
which pointed to something not in the model (own reasoning). *(Corrected 30 Oct: the A/B/A of 8.1 shows that part of it,
~55 nm, does show on camera 1, as the model predicts for a first-relay misalignment; the rest, ~70 nm, does not, and for
that part the argument and the mount-stress tests below remain the evidence.)* A tilted plate was excluded: the beam splitters are pellicles and the
attenuators sit on the detector flanges in < 2 mm beams (log 20261029 §6-7).

### 8.3 Mechanical tests with the SHS live monitor

SHS read every ~4 s (own Noll fit), DM on the membrane flat, user acting on the mounts (log 20261029 §8):

| state | Z5 | Z6 | Z8 | Z11 | RMS w/o PTT + focus [nm] |
|---|---|---|---|---|---|
| start (16:49) | +26 | **-78** | +27 | -24 | ~97 |
| sphere rotated 90 deg in its mount (16:53) | +30 | -56 | +36 | -25 | ~100 |
| holed flat screws loosened, flat **resting** (17:00-17:01) | +27 | **-6** | +21 | -8 | ~65 |
| sphere radial metal grub screw replaced by a **teflon** screw (17:03-17:04) | +17 | -3 | +20 | -15 | 64 |
| fold mirror on the table loosened (17:06) | +12 | -6 | +11 | -8 | 65 |

- Rotating the sphere does not flip the astigmatism: **not the sphere figure** (≤ 12 nm rotates with the sphere, own
  split). The grub screw does not rotate with the glass, so its stress is not excluded by this test.
- **Z6 went from -56 to ~0 when the holed flat was loosened** (the teflon screw was fitted between the same two monitor
  sessions, so the two changes are not separated). The fold mirror had no effect beyond the ±8-10 nm scatter.
- Conclusion of 29 Oct: the astigmatism the DM corrected at the output was **mount stress** (holed flat at 45 deg, and/or
  the sphere grub screw), not alignment and not figure. *(Reworded 30 Oct: this is a hypothesis, register C-25: the two
  changes were not separated and a later loosening at 17:47 left Z6 unchanged; and ~55 nm of the correction comes from
  the first relay, 8.1, 8.5.)*
- Loosening the holed flat moved the pointing (GC spot lost, SHS pupil shifted, Z4 -110 -> -220 nm); the user re-fixed
  the flat "with minimal stress" and re-pointed the beam on the GC target (log 20261029 §9).

### 8.4 State at the end of the day

After re-fixing, the stress came back: at 18:48 with the DM on the membrane flat the SHS shows Z5 +63, Z6 -72, Z8 +33 nm
(102 nm RMS Z5-Z11), against 33 nm with the flat resting at 17:03-17:05; the difference (88 nm WF, ~44 nm of DM surface)
is the holed-flat stress (own computation, `data/20261029/aberr/stroke_gain_45deg.json`) (log 20261029 §14). Caveats:
pointing differed at 17:03; the sphere was on the teflon screw in both states. Effect on the DM stroke: report
`dm_calibration`.

| DM command, 18:48 | SHS w/o PTT + focus | Alvium SR (first focus) | GC SR (output focus) |
|---|---|---|---|
| membrane flat (Fizeau) | 111 nm | 0.54 | 0.32 |
| SHS flat of 15:55 | 68 nm | 0.50 | 0.61 |
| **GC sharpness flat** (`bench/flat_gc_20261029.fits`) | 73 nm | **0.69** | **0.73** |

![Bench state 29 Oct 18:50: PSFs and SHS for the three DM commands](fig/fig_bench_state_1850.png)

![SHS Z5-Z11 with the holed flat fixed vs resting: the mount-stress contribution](fig/fig_stroke_gain_45deg.png)

- GC at stage x = 3.3 mm; SHS ~1.1 mm from the GC conjugate along the axis (Z4 -131 nm at 115 nm/mm); the Alvium
  wants KL4 -0.05 to -0.13 µm relative to the membrane flat, i.e. a few tenths of mm on the camera-1 slide (own
  conversion); directions not mapped (log 20261029 §7, §14).
- Withdrawn hypotheses of the afternoon (log 20261029 §10-12): "mask contact / stress on the DM" (the "mask work" was
  the SHSWorks software pupil mask; the physical DM mask was never touched) and "Alvium dark" (hot pixel, section 5.2).
  The 18:31 "big mess" was the by-eye camera-1 focus plus the new software mask; at the best DM focus the optics were
  as in the afternoon (log 20261029 §13).
- 18:57 DM reset to zero and released; bench switched off. 30 Oct: remote work only, no part may be moved (log 20261029 §15).

Bench photos at the end of the day (18:49-18:53 CET, `data/photos/PXL_20261029_17*`): sphere mount with the teflon
screw; camera 1 with its ND over the holed flat and the BP107 pellicle; DM; upper bench overview; lower bench (folds,
SHS, GC1350 on the MTS50) (log 20261029 §15).

![Bench photos, 29 Oct 2026 18:49-18:53 CET](fig/photos_sheet_1849-1853.jpg)

### 8.5 First-relay astigmatism: alignment instead of the DM? (30 Oct, own computation)

**Question.** About 55 nm WF of the DM correction arises in the first relay (8.1). Can it be removed by aligning the
first relay, so that the membrane flat suffices at the first focus and the DM keeps its stroke for the rest? Scripts
`data/20261030/aberr/first_relay_gain.py` (-> `first_relay_gain.json`) and `first_relay_pairs.py`; inputs: the SHS
interaction matrix of 29 Oct, the A/B/A of 8.1 and the OpticStudio sensitivity matrix of the current bench (8.2,
`data/20261029/zemax/sens_now.npz`) (log 20261030 §6).

**What the DM corrects today** (GC flat - membrane flat, as SHS wavefront through the interaction matrix, tip/tilt
excluded, own Noll fit): Z4 +33, **Z5 -39, Z6 +41**, Z7 +15, Z8 -8, Z11 +20, Z15 +9 nm, residual 18 nm; astigmatism
sqrt(Z5² + Z6²) = **57 nm WF**, coma 17 nm, spherical 20 nm. On the DM: 62 nm RMS of surface in KL modes, 49 nm without
PTT + focus (log 20261029 §14). Since the correction is mostly astigmatism, the first-relay part (~55 nm, 8.1) is mainly
astigmatism.

**What produces first-relay astigmatism** (OpticStudio, 19.2 mm stop on the DM; per unit move; at the first focus, the
same at the output within 0.2 %):

| degree of freedom | astigmatism | camera-1 spot shift | move alone for 55 nm |
|---|---|---|---|
| LO fiber x / y | 542 nm per mm (Z5 / Z6) | 1000 µm per mm | 0.10 mm |
| OAP1 x / y | 542 / 452 nm per mm | 1000 / 866 µm per mm | 0.10 / 0.12 mm |
| OAP1 tilt ry / rx | 99 / 109 nm per mrad | ~250-268 µm per mrad | 0.55 / 0.50 mrad |
| DM tilt ry / rx | 70 / 73 nm per mrad | ~259-268 µm per mrad | 0.78 / 0.76 mrad |
| OAP2 tilt ry / rx | 36 nm per mrad | ~250-268 µm per mrad | 1.5 mrad |

Every single move that makes astigmatism also moves the spot by 0.1-0.4 mm on camera 1, so it cannot be done alone.
Solving for two moves per axis that give 55 nm with the camera-1 spot fixed (2 x 2 linear system on the matrix columns),
OpticStudio also keeps the output spot and the hole shadow in place (0 µm / 0.000 mm):

| astigmatism term | pair (model signs) | bench units (`lab/lab_config.yaml` knobs) |
|---|---|---|
| **Z5** | **LO fiber x +0.203 mm, DM tilt ry -0.785 mrad** | 20 divisions of the fiber micrometer; ~4 steps of 1/32 turn of the DM tilt screw (1.984e-4 rad per step, lever to be confirmed) |
| **Z6** | **LO fiber y -0.203 mm, DM tilt rx -0.758 mrad** | as above |
| Z5 / Z6, alternatives | LO fiber 0.38-0.41 mm + OAP1 tilt 1.5 mrad; OAP1 tilt 1.5-1.75 mrad + DM tilt 1.5-1.7 mrad | larger moves |

In words: a decentring of the fiber against OAP1 (a field angle, which produces astigmatism in the off-axis
parabolas), with the pointing restored by the DM tilt. In the model the fiber x and OAP1 x columns are exactly
opposite: only their relative decentre matters.

**Expected gain** (own estimates): with the first relay aligned, the membrane flat should give at the first focus what
the GC flat gives today (Alvium SR ~0.50 -> ~0.66), and the DM would save the astigmatism part of its correction, ~57 nm
WF on the SHS (KL2 / KL3 0.033 / 0.020 µm of surface). Together with the holed-flat stress (~44 nm of surface, 8.4,
hypothesis C-25), the low-order correction left to the DM would be of the order of the SHS noise.

**Caveats.**
- **The sign of each move is not known.** The orientation of the SHS axes in the OpticStudio frame is not calibrated:
  the measured Z5 / Z6 may map to the model's Z5 / Z6 with a sign change or a 45 deg swap. The pairs give the size of
  the move, not its direction (register A-16).
- The pairs are computed for 55 nm on **one** term. The measured correction is split between Z5 (-39 nm) and Z6
  (+41 nm); if the first-relay part has the same proportions, each axis needs ~39-41 nm, i.e. ~0.14-0.15 mm of fiber and
  ~0.56-0.57 mrad of DM tilt per axis (own linear scaling of the pairs). The bench test decides.
- The 55 / 70 nm split rests on the absolute SR of the own model (F/# assumed at each focus, Alvium undersampled).
- Deciding test (register A-17): a small A/B on the bench, fiber 0.05 mm with the DM tilt re-pointing camera 1 on its
  crosshair, DM on the membrane flat, reading the SHS Z5 / Z6 and the Alvium SR, interleaved; then step towards the
  sign that reduces the astigmatism.

### 8.6 3 Nov: astigmatism on the Fizeau flat, source A/B and LO fiber moves

Bench from scratch with the DM on the Fizeau flat (`bench/flatPosition.fits`), shutter state checked and darks of the
Alvium, the GC1350 and the SHS raw frame subtracted; GC focused with the stage at the circle of least confusion; SR from
the own pixel-integrated Airy model at 632.8 nm (script `data/20261103/baseline/baseline.py`; log 20261103 §2-8).

| state (DM Fizeau flat) | SHS Z5 / Z6 [nm] | Alvium SR | GC SR, line foci |
|---|---|---|---|
| SLS201 on the LO port (17:18-17:23) | +122 / +103 | 0.10 | 0.09; line foci ~1.2 / ~3.1 mm (2 mm apart) |
| HeNe, same port, nothing else touched (17:33) | +146 / +105 | 0.23 | 0.13; line foci ~1.2-1.8 / ~3.0 mm |
| HeNe, LO fiber y moved (spot -165 um on the Alvium) (17:55) | +163 / +33 | 0.23 | - |
| HeNe, then fiber x -100 um (spot 105 um) (18:01) | +160 / +24 | 0.19 | - |
| HeNe, nothing moved, repeat (18:05) | +170 / -5 | - | - |

![GC focus scan with the SLS201: per-axis rms widths and sharpness vs stage position](fig/gc_focus_scan_20261103.png)

- The output spot is astigmatic, not out of focus: two line foci 2 mm apart, consistent with ~160 nm of astigmatism at
  F/17 (own estimate 16 F² √6 a = 1.8 mm). The first-focus spot is a line too (Alvium axis ratio 3.6-4.5), and a DM focus
  change does not improve it: the astigmatism arises in the first relay (fiber, dichroic, OAP1, DM, OAP2), as in 8.2.
- **Not the source** (C-36): the same astigmatism with the HeNe and the SLS201, which reach OAP1 by the same reflection
  on the 45 deg dichroic; the dichroic is therefore not excluded.
- **LO fiber** (C-35): the y move changed SHS Z6 by about -75 nm for 165 um of spot motion (0.45 nm/um, OpticStudio
  0.54 nm/um, 8.2), so the fiber y acts on SHS Z6 as in the model (first evidence for the SHS axis orientation, A-16).
  The x move of 100 um (spot 105 um, as in the model) left Z5 at ~+165 nm, where the model expects ~54 nm of change:
  the remaining Z5 is a fixed 45 deg astigmatism that the source position does not reach.
- Repeatability with nothing moved: Z5 ±10 nm, Z6 ~30 nm; the SHS was saturated (8-14 thousand saturated pixels) and its
  pupil detection changed between readings, so differences below ~30 nm are not significant here.
- Not explained by today's data: why the astigmatism is ~2x larger than on 29-30 Oct (Z5 +63..+99, Z6 -54..-72 nm with
  the HeNe and the same flat; Z6 changed sign). Candidates for the fixed Z5: mount stress or bending of the 45 deg
  dichroic, of OAP1 or of the DM mount, or an OAP1 tilt. The user wants the DM commands minimal (Fizeau flat), so it
  is to be removed by mounts / alignment (A-20, plan `reports/plans/20261104_astigmatism_and_power_cycle.md`).

## 9. Open points

- **Fixed ~165 nm SHS Z5 with the DM on the Fizeau flat (3 Nov, 8.6)**: SHS flux without saturation and a noise floor,
  then the SHS live monitor while loosening the dichroic, OAP1 and DM mounts; then OAP1 / DM tilt with re-pointing by
  the fiber (register A-20). Bench stability across power cycles and days (A-21).
- **Stress-free mount for the 45 deg holed flat** (three-point / flexure or soft pads, screws just in contact), tightened
  while watching Z6 on the SHS; separate the sphere grub-screw contribution (log 20261029 §14).
- **First-relay astigmatism (~55 nm WF)**: calibrate the orientation of the SHS axes in the OpticStudio frame, then the
  A/B test of a fiber decentre + DM tilt pair (8.5; register A-16, A-17).
- Re-check the hole centring (+1.1 % on the bench-vertical axis at 18:44) after the holed flat is re-mounted; explain the
  pupil-size changes between grabs (37.99-38.44 lenslets).
- Target placement: SHS ~1.1 mm and camera 1 a few tenths of mm from the DM-flat focus; map the directions.
- SHSWorks software pupil mask: keep the old one, or shrink the new one by 1-2 lenslets at the edge and around the hole.
- Field lens: install it and confirm its position (model: 120 mm after the fold); check the extraction >= 967 mm
  and the F/# with it.
- FARO record of the flat face plane before the swap and of the DM plane after it (planned 27 Oct, not in the logs);
  compare the DM AOI with the 15 deg of the flat.
- Bench F/# ~7 % slower than the model for the same stop, ~4 % unexplained (OAP-to-focus reference, photo scale):
  see report `output_fnumber`.
- REF vs LO co-alignment on camera 1 ((-10, +19) um, tolerance 5 um); REF astigmatism from the dichroic plate
  (substrate material F_SILICA vs N-BK7 to confirm).
- LO fiber mount rotation (-0.38 deg) and dichroic face rotation (-0.45 deg): effect on the beam not assessed
  separately; LO fiber, dichroic and OAP1 not yet measured in one FARO session.
- Sphere: hole 1.4 mm off the sphere axis after the move; vertex derived from the rim (up to 1.86 mm if the rim is a
  chamfer edge).
- Replace the mirror-type ND in front of camera 1 by an absorbing filter (ghost).
- Hole shadow 2.4x larger with the halogen source than with the HeNe.
- GC1350 vanishing from Vimba and Alvium link loss (27 Oct); Realtek power-saving options still on.

## 10. Sources

- `logs/20261021_session.md` §1 (requirements), §2.1-§2.9 (models, final design, camera 1 replacement)
- `logs/20261022_session.md` §1-§4b (network), §5-§5h (step 0, distances, start of step 1)
- `logs/20261023_session.md` §1-§3i (FARO reader and moves), §5-§12 (camera viewer, steps 1-1c, REF fiber, sphere,
  dichroic model), §14 (SHS pupil estimator)
- `logs/20261024_session.md` §1 (50 % edge)
- `logs/20261026_session.md` §1-§2, §5, §8-§10 (output focus, SHS at the new focus, SHS conjugation)
- `logs/20261027_session.md` §10, §12-§14 (extraction, beam before OAP2, OpticStudio breakdown, swap preparation)
- `logs/20261028_session.md` §2-§6, §12-§14 (re-alignment, OAP-DM distances, DM installed, hole centring, DM mount)
- `logs/20261029_session.md` §2 (operator tools), §4 (new DM mount, hole centring), §5-§8 (output astigmatism,
  OpticStudio sensitivity, mount-stress tests), §9-§13 (re-pointing, withdrawn hypotheses), §14-§15 (final state, photos)
- `logs/20261030_session.md` §3 (bench state), §4 (interleaved A/B/A membrane flat vs GC flat), §6 (first-relay gain,
  sensitivities, pointing-neutral pairs)
- `logs/20261103_session.md` §2-§8 (DM on the Fizeau flat, source A/B HeNe vs SLS201, LO fiber y / x moves, SHS
  repeatability); `data/20261103/baseline/baseline.py`
- `logs/20261106_session.md` header (DM stage roll, caliper), §5b (rotation), §7 (GC focus), §8 (pupil, hole shadow),
  §14 (sources, wheel), §20 (bench power); `data/20261106/fnum/gc_check.py`
- `data/20261029/zemax/README_sens.md` (OpticStudio sensitivity matrix of the current bench);
  `data/20261030/aberr/first_relay_gain.py`, `first_relay_pairs.py`
- `references/faro_measurement_conventions.md`
- Earlier summary: `reports/archive/20261023_LAS_summary_20-23Oct_EN.pdf` (20-23 Oct, superseded where this report
  differs)
- Related reports: `output_fnumber` (F/# methods and mask sizing), `dm_calibration` (DM flat and shape)
