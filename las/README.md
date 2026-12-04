# LAS: LOR AO Simulator

The test source of the MORFEO LOR WFS module MAIT (MAIT plan `docs/reference/`, item **PN0-SEq-04**, §9.4). It is
the VLT/ERIS DSM simulator of the Arcetri laboratories, adapted to the MORFEO output beam: a custom spherical mirror
(812.2 mm radius of curvature) gives an **F/17.7 beam with the MORFEO pupil position** (exit pupil about -14 m at
1.5 um with the field lens). In the MAIT it provides an on-axis source to co-align the three LOR WFS units, to record
the reference positions of their internal degrees of freedom and, optionally, to close a single-mode AO loop
(PN0-IT-14, PN0-IT-15). It is used only for the Arcetri AIT phase and the first verification in Bologna.

## Optical path

fibre source (HeNe 632.8 nm, laser diode 632 nm or SLS201 broadband lamp, swapped by hand) -> filter wheel FW102C
(ND filters) -> shutter SH05R/M -> OAP1 -> **ALPAO DM BAX699** in the pupil, with its pupil mask -> OAP2 -> 45 deg
holed flat -> spherical mirror -> fold -> output focus. Today (4 Dec 2026):
- first (intermediate) focus: USB webcam (Sony IMX415, lensless), in place of the Alvium G1-2040m that moved to the
  Dummy LOR bench on 26 Nov 2026;
- second (output) focus: Optocraft Shack-Hartmann sensor SHR4 on a collimated 50 mm beam, and the GC1350 camera on
  the MTS50 motorised stage (focus scans, F-number cone measurements), with a laser interferometer IDS3010 on the
  stage.

Devices, IP addresses, drivers and the settings known to work: **`las/CLAUDE.md`** (kept current after every bench
day). Device configuration: `config/lab_config.yaml`.

## Optical models

`zemax/README.md` indexes every OpticStudio model of the bench: the current reference is
`20261102_LAS_final_FL105_633nm_align.zmx` (632.8 nm, field lens at 105 mm, F/17.71) with its 1.5 um twin, and
`20261021_LAS_final_noFL_633nm_align.zmx` (no field lens, F/16.89). External originals in `zemax/originals/`. The
`.zmx` / `.ZDA` files are versioned here since 4 Dec 2026; a model is never edited in place (copy it to
`data/<today>/zemax/`, change it with a script, copy the result back with a new README row).

## Folders

| folder | contents |
|---|---|
| `config/` | `lab_config.yaml` (devices, session, backup), crosshairs, GC pupil reference, `environment.yml`, frozen SHS configuration `shs_golden/`, `pysilico_uvc.conf`; `history/` = dated copies before every change |
| `calibration/` | DM inputs: KL basis, interaction matrix, flats (`flatPosition.fits`), `ZernikeCmd.fits`; Zemax bench descriptions `dsm_las_v1*.yaml` |
| `scripts/` | bench and analysis scripts (below) |
| `tools/` | double-click launchers: `shs_golden.bat`, `dm_flat.bat`, `gc_stage.bat`, `shutter.bat`, `uvc_viewer.bat`, `bench_power.bat`, `alvium_crosshair.bat` (historical); see `tools/README.md` |
| `docs/` | `guide/` student guide of the guided alignment, `report/` alignment report of Oct 2026 |
| `sim/` | outputs of the simulator of 12 Oct 2026 (sensitivity matrix `dsm_las_v1_align.npz` used by the guide); do not add to it |

Code: `lor_mait/las/` (drivers and viewers), `lor_mait/common/` (camera, analysis, darks, shutter),
`lor_mait/model/` (Zemax model and sensitivity).

## Procedures

- **Start of every bench day** (since 12 Nov 2026): `python las/scripts/morning_routine.py --source <source>` (about
  30 min: DM flat, SHS settling, re-tune, reference frames), then `python las/scripts/morning_report.py`.
- **Hold a DM command**: `python las/scripts/dm_hold.py <flat.fits>`; a STOP file in the run folder releases it.
- **SHS**: settings only through `python -m lor_mait.las.shs_golden apply | tune | measure --source HeNe|SLS201`;
  dark before evaluating.
- **DM flattening on the SHS**: `las/scripts/kl_flatten_shs.py`; snapshots of the whole bench:
  `las/scripts/bench_snapshot.py`.
- **GC1350 focus stage**: `python -m lor_mait.las.mts50` (home first: the KDC101 forgets its position at every power
  cycle) or `tools/gc_stage.bat`.
- **Filter wheel / shutter / mains plug**: `python -m lor_mait.las.fw102c`, `tools/shutter.bat`,
  `python -m lor_mait.las.meross_plug` (off only at the end of the work and only when asked).
- **F-number of the output beam**: campaign plans and results in `reports/output_fnumber/`,
  `reports/fnumber_final_layout/`.

## Model-based alignment toolkit (Oct 2026)

Zemax sensitivity matrices of the mechanical degrees of freedom, conditioning analysis (null modes, best
compensators) and Monte Carlo of the alignment loop. Run inside a conda environment with zospy (MKL / LAPACK DLLs
are found only in an activated environment):

```
python -m pytest -q
python las/scripts/run_sensitivity.py las/calibration/dsm_las_v1.yaml las/sim/dsm_las_v1 --smoke
python las/scripts/run_sensitivity.py las/calibration/dsm_las_v1.yaml las/sim/dsm_las_v1
python las/scripts/analyse.py las/calibration/dsm_las_v1.yaml las/sim/dsm_las_v1
python las/scripts/run_mc.py las/calibration/dsm_las_v1.yaml las/sim/dsm_las_v1 2000 1 32   # linear MC, 1/32-turn tilts
```

Zemax-in-the-loop Monte Carlo: start `las/scripts/zemax_worker.py <jobs_dir>` (one licence connection), drop a job
setting `ctx["mc"] = {"n": 30, "seed": 11, "turn_fraction": 16}` then a copy of `las/scripts/mc_zemax_job.py`.
The old spellings (`scripts/run_mc.py`, `bench/...`, `out/...`) still work.

- `lor_mait/model/zmodel.py`: private copy of the model, each element wrapped in coordinate breaks so that every
  degree of freedom is a rigid motion about its mechanical pivot; fibres move via per-configuration breaks.
- `lor_mait/model/observables.py`: simulated measurements (Zernike, spot centroid, chief-ray angle, beam footprints).
- `lor_mait/model/sensitivity.py`: Jacobian, scaled SVD, truncated solve (no Zemax).
- `lor_mait/model/montecarlo.py`: closed alignment loop (noise, mount quantisation, deadband, tolerance stop).

## Guided alignment program (students)

A desktop program walks a student through the alignment of the relay in the lab configuration (HeNe 632.8 nm, no
field lens): each step explains why, how to set up the hardware and what to do; it measures with camera 1 and the
SHS, says which knob to turn and by how much, and unlocks **Next** only when the goal is reached. Printable guide:
`docs/guide/dsm_las_student_guide.html` (`las/scripts/render_guide.py`).

- One time on the lab PC: Miniforge, Vimba X, Thorlabs Kinesis / FTDI drivers (KDC101 and KSC101 behind the EX6002
  USB server), SHSWorks with TCP/IP (port 29800); `git clone`, double-click `setup_lab_env.bat`, then
  `run_alignment_guide_SIMULATION.bat` for a full session without hardware.
- Before the first real session: edit `config/lab_config.yaml` (stage serials, camera 1 ID, camera slide reading at
  the hole plane, SHS Zernike names and units, knob labels), then `run_alignment_guide.bat`. Every session writes a
  run folder in `data/` with `session.jsonl` and `summary.html`.
- How it decides: knob directions, camera orientation and the hole position are not assumed (short poke
  calibration at each step; the Zemax matrix only sizes the pokes and flags implausible responses); corrections by
  truncated SVD weighted by each goal, Broyden update and adaptive gain. `tests/test_lab_guide.py` runs the guide on
  the simulated bench.
