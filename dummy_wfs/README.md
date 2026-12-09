# Dummy LOR

A laboratory mock-up of the optics of one LOR WFS board, set up at INAF-Arcetri at the end of November 2026, on which
the two wavefront sensor channels and their motorised components are tried before the real boards. Related MAIT
plan items (`docs/reference/`; the exact use of the dummy in the plan is still to be written down): board internal
alignment PN0-IT-03 §10.3.1.4, PSM test PN0-T-20 §10.4.2.1.

## Layout (user, 4 Dec 2026)

| device | role | status in this repository |
|---|---|---|
| **Alvium G1-2040m** (Allied Vision, 4512 x 4512, 2.74 um) | camera at the focal plane of the **reference wavefront sensor (REF WFS)**, after the lenslet array | driven: ID `DEV_000A471E5F3E`, 192.168.35.114, own network card with jumbo frames |
| **S330** (piezo tip-tilt) | **pupil steering mirror (PSM)** | not yet driven from this repository |
| **L505** (linear stage) | **focus compensator (FCO)** | not yet driven from this repository |
| **Allied G-034** | camera at the focal plane of the **low-order wavefront sensor (LO WFS)** | disconnected on 4 Dec 2026 (HeNe source in use); not yet driven |
| source | HeNe (4 Dec 2026) | - |

Settings known to work and the lessons learned: **`dummy_wfs/CLAUDE.md`**. Configuration:
`config/lab_config.yaml` (`devices.ref_wfs_cam`; placeholders for `lo_wfs_cam`, `psm`, `fco`).

## Alvium link: jumbo frames (4 Dec 2026)

Full 4512 x 4512 frames need jumbo packets on the PC network card: "Ethernet 3" (Realtek PCIe GbE, 192.168.35.111)
set to Jumbo Frame 9014 bytes (MTU 9000). With 9000-byte packets and no throughput limit 61/61 frames arrived complete
at 5.96 frames/s (Mono8, 4987 us), with the 100 MB/s limit 61/61 at 4.78 frames/s, with 1500-byte packets only 46/69
(log 20261204 §2, `data/20261204/alvium_jumbo/`). The packet size is volatile: the code runs `GVSPAdjustPacketSize` at
every open.

## Tools and code

| what | how |
|---|---|
| live view with crosshair | `tools/alvium_viewer.bat` or `python dummy_wfs/scripts/alvium_viewer.py --pixel-format Mono8` |
| link test (1500 B vs jumbo, with and without limit) | `tools/alvium_link_test.bat` or `python dummy_wfs/scripts/alvium_link_test.py`; writes a run folder `data/YYYYMMDD/YYYYMMDD_HHMMSS_alvium_link/` |
| morning routine (FCO homing, PSM stretch, board setup, loop calibrations; `--align` adds the alignment loops) | `tools/morning_routine.bat` or `python dummy_wfs/scripts/morning_routine.py`; run folder `data/YYYYMMDD/YYYYMMDD_HHMMSS_dummy_morning/` |
| FCO (L-505 on the C-863): status, homing, moves, test sweep | `tools/fco_move.bat [home \| move 13 \| step -0.5 \| sweep 12 14 5]` or `python dummy_wfs/scripts/fco_move.py ...`; run folder `..._fco_move/` |
| PSM (S-330 through AFG1062 + E-504.00F): status, moves in V, test sweep, switch-off; `--frame` adds the light centroid on the REF WFS | `tools/psm_move.bat [move 5 5 \| step 0.5 0 \| sweep A 4.5 5.5 5 \| off]` or `python dummy_wfs/scripts/psm_move.py ...`; run folder `..._psm_move/` |
| alignment loops: pupil on a lenslet corner (PSM), focus Z4 (FCO) | `tools/align_loops.bat [pupil \| focus --z4 0 \| both] [--save-setup TAG]` or `python dummy_wfs/scripts/align_loops.py ...`; run folder `..._align_loops/`; code `lor_mait/dummy_wfs/loops.py`, REF WFS analysis `lor_mait/dummy_wfs/shs.py` |
| in code | `from lor_mait.dummy_wfs.alvium import ref_wfs_camera` -> `cam = ref_wfs_camera(); cam.open(); img = cam.grab(); cam.close()` |
| stages (S330, L505) | `lor_mait.dummy_wfs.stages.make_stage(cfg['devices']['psm'])`: backends `pi_gcs`, `sim`, `none` |
| board setups, calibrations | `config/board_setups/*.yaml`, `calibration/psm|fco/*.yaml` (`calibration/README.md`), `lor_mait.dummy_wfs.board_setup` |

The launchers use the python of the conda environment `lor_mait` (`environment.yml` at the root; `bronte` until 4 Dec 2026) (Vimba 6 / VimbaPython 1.2.1); set `LOR_MAIT_PY` to
use another one.

## To be added

- OpticStudio model of the dummy (`zemax/`) and its documentation (`docs/`): not yet in the repository.
- Drivers of the S330, L505 and G-034 when they are first used (IP / serial, driver, settings in `CLAUDE.md`).
  Manuals already in `references/` (not versioned): S-330 user manual (PZ270E), E-500 piezo controller manual
  (PZ62E); which controller drives the S330 on this bench is still to be confirmed.
