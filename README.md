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
