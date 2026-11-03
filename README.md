# relay_align

Model-based alignment toolkit for custom optical relays: Zemax sensitivity
matrices of the mechanical degrees of freedom, conditioning analysis (null
modes, best compensators) and, next, alignment sequences and reports.

First bench: MORFEO LOR – DSM simulator (`bench/dsm_las_v1.yaml`).

## Usage

Always run inside the activated conda env, otherwise MKL/LAPACK DLLs are not
found (crash 0xC06D007F on any SVD):

```
conda run -n zemax_env python -m pytest -q                       # offline tests
conda run -n zemax_env python scripts/run_sensitivity.py bench/dsm_las_v1.yaml out/dsm_las_v1 --smoke
conda run -n zemax_env python scripts/run_sensitivity.py bench/dsm_las_v1.yaml out/dsm_las_v1
conda run -n zemax_env python scripts/analyse.py bench/dsm_las_v1.yaml out/dsm_las_v1
conda run -n zemax_env python scripts/run_mc.py bench/dsm_las_v1.yaml out/dsm_las_v1 2000 1 32   # linear MC, 1/32-turn tilts
```

Zemax-in-the-loop Monte Carlo: start `scripts/zemax_worker.py <jobs_dir>` (one licence
connection), drop a job setting `ctx["mc"] = {"n": 30, "seed": 11, "turn_fraction": 16}`
then a copy of `scripts/mc_zemax_job.py`.

(set `PYTHONPATH=.` or `pip install -e .` first)

**OpticStudio licence:** it may be reached through a VPN that blocks bursts of
connections. Each script opens exactly one session; never loop or retry.

## Layout

- `relay_align/zmodel.py` – loads a private copy of the model, wraps each element
  with coordinate breaks so every DoF is a rigid motion about its mechanical
  pivot; fibers move via per-configuration CB and object thickness.
- `relay_align/observables.py` – simulated lab measurements: Zernike, spot
  centroid, chief-ray angle, beam footprint on DM and on the holed flat.
- `relay_align/sensitivity.py` – Jacobian, scaled SVD, truncated solve (no Zemax).
- `relay_align/montecarlo.py` – closed alignment loop (noise, mount quantization,
  deadband, tolerance stop, relative "a - b" targets) on a linear or Zemax bench.
- `bench/*.yaml` – bench description: elements, DoF, mounts, measurement planes.

## Guided alignment at the bench (students)

A desktop program walks a student through the alignment of the DSM_LAS relay in
the lab configuration (HeNe 632.8 nm, no field lens, 50/50 plate): each step
explains why, how to set up the hardware and what to do; it measures with
camera 1 and the SHS, says which knob to turn and by how much, and unlocks
**Next** only when the goal is reached. Printable guide (separate from the
report): `docs/guide/dsm_las_student_guide.html` (`scripts/render_guide.py`).

### Lab PC, one time
1. Install Miniforge, **Vimba X** (Allied Vision, GigE transport layer) and the
   Thorlabs Kinesis/FTDI drivers (KDC101 stage and KSC101 shutter behind the Exsys EX6002 USB server, vendor
   "USB Server" utility set to connect them automatically); SHSWorks with TCP/IP enabled (port 29800).
2. `git clone` this repository, double-click `setup_lab_env.bat`.
3. Double-click `run_alignment_guide_SIMULATION.bat` and run a full session to
   check the installation (no hardware needed).

### Before the first real session (teacher)
Edit `lab/lab_config.yaml`:
- `devices.stages.serials`: serial numbers of the two KMTS50E/M (cascade, 100 mm).
- `devices.cam1.camera_id` (or leave `null` for the first camera found);
  camera 1 is used **without magnifier** (it must see the whole 5 mm hole).
- `devices.cam1_slide.hole_plane_reading_mm`: slide reading that puts camera 1
  at the hole plane (measure once, ±0.1 mm is enough).
- `devices.shs.zernike_names` / `zernike_units_to_nm`: order and units of the
  SHSWorks Zernike items (the Connect step logs the names SHSWorks reports).
- `knobs.*.label`: the labels written on the mounts; stick a 32-mark dial
  (printable guide) on every tilt knob.

Then double-click `run_alignment_guide.bat`. Every session writes
`logs/<date_time>/session.jsonl` and `summary.html`.

### How the program decides
- Knob directions, camera orientation and the hole position on camera 1 are
  **not assumed**: each loop step starts with a short *poke* calibration
  (turn a knob a few steps and back) and the hole centre is found by feeling
  its edges with the SHS light. The Zemax matrix (`out/dsm_las_v1_align.npz`)
  only sizes the pokes and flags implausible responses.
- Corrections: truncated SVD weighted by each goal, whole-move scaling,
  Broyden update after every move and adaptive gain.
- `tests/test_lab_guide.py` runs the whole guide on the simulated bench.
