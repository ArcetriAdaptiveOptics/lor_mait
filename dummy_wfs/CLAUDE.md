# Dummy LOR bench: bench recap

Read this before any Dummy LOR action (since late Nov 2026; user, 4 Dec 2026; keep it current). The common rules are
in the root `CLAUDE.md`, the description of the bench in `dummy_wfs/README.md`.

Layout (user, 4 Dec 2026): Alvium G1-2040m at the focal plane of the reference wavefront sensor (REF WFS), after the
lenslet array; S330 as pupil steering mirror (PSM); L505 as FCO (focus compensator); Allied G-034 camera at the focal
plane of the low-order wavefront sensor (LO WFS). Configuration: `dummy_wfs/config/lab_config.yaml`.

Tools (`dummy_wfs/tools/`, table in `dummy_wfs/README.md`): `alvium_viewer.bat`, `alvium_link_test.bat`,
`morning_routine.bat`, `fco_move.bat`, `psm_move.bat`, `align_loops.bat`. In code: `lor_mait.dummy_wfs.alvium`
(camera), `.stages` (PSM / FCO backends), `.board_setup` (setups, calibrations), `.shs` (REF WFS spot grid, Z4 from the
pitch, pupil position on the lenslet grid), `.loops` (pupil and focus loops).

**Start of every bench day** (user, 4 Dec 2026): `dummy_wfs/tools/morning_routine.bat` (with `--align` since 4 Dec 16:15), or
`python dummy_wfs/scripts/morning_routine.py [--setup default|last|<file>] [--note ...]`. Steps:
1. FCO homing;
2. PSM stretch (end-to-end sweeps per axis, piezo warm-up);
3. board setup of `dummy_wfs/config/board_setups/` (`board_setup_default` in `lab_config.yaml`; positions `mid` =
   middle of the travel; REF WFS format / ROI / exposure / gain, all read back, one frame with its saturation count);
4. loop calibrations `dummy_wfs/calibration/psm|fco/` (format in `dummy_wfs/calibration/README.md`).
5. (`--align`) after a 60 s wait, focus loop (FCO) and pupil loop (PSM) on the REF WFS.
Run folder `data/YYYYMMDD/..._dummy_morning/`. Devices with `backend: none` are SKIPPED. `--simulate` runs without
hardware. Setup files and calibration files are never edited: a change is a new dated file.

**State on 10 Dec 2026, 13:05** (log 20261210 §5-7): FCO axis aligned by the user (tilt < 0.04 deg, spot shift 0.08-0.18 um per mm of FCO; check `dummy_wfs/scripts/fco_axis_check.py` + `fco_axis_plot.py`); Z4 = 0 moved to FCO 8.788 mm (`calibration/fco/20261210_1223_fco.yaml`, -168.5 nm/mm). Pupil centred mechanically on the sensor centre with the PSM at mid-range (5 V, 5 V; `dummy_wfs/scripts/pupil_viewer.py`, which sets BlackLevel 64 on the Alvium while it runs and restores 0, and defines the pupil by the user's low / high thresholds = top hat). PSM calibration `calibration/psm/20261210_1303_psm.yaml`; default setup `20261210_1303_pupil_centred_psm_midrange` (FCO 8.788 mm, PSM A 3.237 V B 4.446 V = pupil on a lenslet corner, Mono12 ROI [528, 784, 2496, 2500] 82.465 us). Morning routine with `--align` all OK at 13:05. Pupil target = sensor centre (user, Q-008 closed). Lenslets 100 +- 2 mm from the back of the AC254-100 (user's ruler; design 97.8): the distance from the curvature of the FCO response reads about 10 mm low, use only its changes (log 20261210 §8). Open: pupil slide 0.013 lenslet per mm of FCO. 14:40: the user replaces the HeNe with the SLS201 lamp (light on the G-034 too): exposure, calibrations and setup to be redone with it. The HeNe brightens for about 30 min after switch-on (0.31 -> 0.72 of full scale). LO WFS (G-034) not aligned yet.

**9 Dec 2026, 17:15: FCO axis alignment in progress (log 20261209 §10).** The user turned the FCO stage: axis tilt from about 1 deg to 0.3-0.4 deg (spot shift 4.9 -> 1.4-2.2 um per mm of FCO; target < 0.5). The beam moved and is partly clipped (about 65 spots instead of 125). **The default setup and the PSM calibration below are out of date for the beam position**; the FCO controller was off at the end of the day. Next: finish with `dummy_wfs/scripts/fco_axis_check.py --full-frame` (readings with the light blocked are skipped) and the live plot `dummy_wfs/scripts/fco_axis_plot.py`, re-centre the beam, then FCO scan, PSM calibration, loops, new default setup.

**State on 9 Dec 2026, 16:37** (log 20261209 §5-9): the user moved the source and the FCO mount, then the REF WFS
assembly to the collimator focal plane (lenslets 2.1 +- 0.2 mm in front of it by the curvature estimate, which reads about 10 mm low: relative only, log 20261210 §8 (Dummy LOR); design 2.1 mm behind). The shear plate in
front of the REF WFS shows a collimated beam at FCO about 8 mm. **Lenslet pitch 383.9 +- 1.9 um (nominal).** Default
setup `20261209_1635_refwfs_at_focal_plane` (FCO 7.883 mm = Z4 0, PSM A 2.853 V B 7.772 V, Mono12 ROI [528, 784,
2496, 2500], 82.465 us; beam dimmed by the user, brightest spot 0.51 of full scale). Calibrations
`calibration/fco/20261209_1634_fco.yaml` (-168.6 nm/mm, zero 7.883 mm, response nearly straight) and
`calibration/psm/20261209_1635_psm.yaml` (pupil (-0.112, -0.166) lenslet/V with A, (-0.246, +0.059) with B). Morning
routine with `--align`: all OK. The FCO axis is tilted by about 1 deg from the beam: the spots move 4.8 um per mm of
FCO (tip-tilt with focus) and the pupil 0.007 lenslet per mm (rerun the pupil loop after a refocus of more than about
5 mm); aligning the FCO axis is still recommended (log §8). PSM A is at 2.85 V: re-centre the beam mechanically if it
drifts further. Everything below (4 Dec) describes the bench before the moves.

**State on 4 Dec 2026, 16:10** (log 20261204 §11): all devices driven. Default setup `20261204_1554_pupil_centred_fco_min_z4`
(FCO 0.0 mm, PSM A 6.42 V B 6.553 V, Mono12 ROI [528, 784, 2496, 2500], 82.5 us). Calibrations
`calibration/psm/20261204_1615_psm.yaml` (at FCO 0 mm) and `calibration/fco/20261209_1505_fco.yaml` (9 Dec, corrected
slope -166.6 nm/mm, zero -9.45 mm; supersedes 20261204_1557): pupil moves
(-0.122, -0.190) lenslet/V with A and (-0.245, +0.066) with B; the pupil loop converges to 0.02 lenslet in 1-2 steps;
spot pitch -0.378 px/mm of FCO (corrected 9 Dec, log 20261209 §3.2; the 4 Dec -0.407 and the calibration file's
-179 nm/mm are biased by a scan offset), Z4 about -167 nm/mm (pupil radius 2.4 mm). **Z4 = 0 is not reachable with
the FCO** with the nominal lenslet pitch 0.384 mm (it extrapolates to -9 to -11 mm, travel 0-26 mm; at 0 mm Z4 is
-1.6 to -1.8 um RMS). The real pitch is not known (user, 9 Dec); from the stored frames 379 um (+10 / -6, log
20261209 §3.3); Z4 = 0 is inside the travel only for a pitch of 374 um or less (Q-007). The absolute Z4 of the focus
loop carries this uncertainty, relative changes do not. Pupil on the lenslet corner
within +-0.04 lenslet; the open-loop S-330 holds it to 0.006 lenslet RMS over 3 min and returns within 0.02 lenslet
after +-1 V excursions. Hot pixel of the Alvium at full-frame (811, 2711): ignored by the saturation check.


Only what is recorded so far; IPs, drivers and settings of the other devices go here when they are first used.

| device | what / where | how we drive it | settings known to work |
|---|---|---|---|
| **Source** | HeNe on 4 Dec (user) | - | 14:38: too bright for the REF WFS (central spots >= 2.1 x full scale at 74.7 us, log 20261204 §7). **15:23: the light dropped to 0.18 x, uniformly, cause unknown** (§10); since then Mono12 with a pupil ROI works without ND: 82.5 us, brightest spot 0.73-0.78 of full scale (§11). If the light comes back x 5, the REF WFS saturates again |
| **Alvium G1-2040m** | focal plane of the REF WFS, after the lenslet array; 192.168.35.114, ID `DEV_000A471E5F3E`, serial 04T38, firmware 11.0.9CF0C21E; lab PC card "Ethernet 3" (Realtek PCIe GbE, 192.168.35.111) with **Jumbo Frame 9014 bytes, MTU 9000** since 4 Dec | Vimba 6.0 / VimbaPython 1.2.1 (conda env `lor_mait` in `%USERPROFILE%\miniforge3\envs`, `environment.yml`; was `bronte` until 4 Dec; the admin blocks anaconda conda); select by ID and check the IP; run `GVSPAdjustPacketSize` at every open (the packet size is volatile, 1500 after power-off); keep only `FrameStatus.Complete` frames | 4 Dec, Mono8 4512 x 4512, exposure 4987 us, free run: **9000-byte packets, no throughput limit: 61/61 frames complete, 0 packets lost, 5.96 frames/s; with the 100 MB/s limit: 61/61, 4.78 frames/s; with 1500-byte packets 46/69 complete** (log 20261204 §2, `data/20261204/alvium_jumbo/`). Whether to keep the 100 MB/s limit of the LAS row on this bench is open |
| **S330** | pupil steering mirror (PSM); voltages from a **Tektronix AFG1062** (USB, VISA `USB0::0x0699::0x0353::2328557::INSTR`, NI-VISA 17.0, `pyvisa`) -> two **PI E-504.00F** amplifiers (gain 10, DC-offset knob at 0; user) -> S-330 axes; CH1 = A, CH2 = B | `AFGStage` (`lor_mait/dummy_wfs/stages.py`): DC function, offset = command, **0-10 V only** (amplifier input; 0-100 V at the piezo), ramps of at most 0.5 V, high-Z load required, stale error queue drained at open, empty answers retried; open loop (the position is the voltage) | 4 Dec: moves read back exactly; 0 <-> 10 V stretch in about 12 s; pupil response in the calibration; returns within 0.02 lenslet after +-1 V |
| **L505** | FCO (two-mirror trombone of the design: 1 mm of stage = 2 mm of path); L-505.023212F on a **PI C-863.11 Mercury**, USB SN 0175500004, firmware 1.3.0.7, PI software installed 4 Dec | `PIStage` (`pipython`, GCS): servo on at open, `FRF` homing (reference switch at 13.0 mm, mid travel), `MOV` + on-target wait, `qPOS` read back; travel 0-26 mm | 4 Dec: homing 3-4 s; moves within 0.45 um of the target, 0.7-1 s per mm-scale move |
| **Allied G-034** | focal plane of the LO WFS; **disconnected on 4 Dec** (HeNe in use) | not yet driven from this repo | - |

