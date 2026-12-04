# Zemax models: one place to find them

All OpticStudio models of the LAS bench in one folder (user request, 2 Nov 2026). The files here are **copies**.
Each day's models are still written by that day's script into `data/YYYYMMDD/zemax/`, which stays the provenance
(the script, its outputs, its log section). Copies are named `YYYYMMDD_<original name>` (the `.ZDA` next to each
`.zmx`). The external originals are copied into `originals/`. Their masters stay read-only in `references/zemax/` (not versioned).
Since 4 Dec 2026 (repository lor_mait, user decision) the `.zmx` / `.ZDA` files of this folder are versioned in git;
the copies of 4 Dec 2026 come from the MORFEO shared Drive (`Lor Ao Simulator/relay_align/zemax/`).

**Do not edit a file here.** To change a model, copy it to `data/<today>/zemax/`, change it with a script, then copy
the result here and add a row below.

## Current reference

| file | what | key numbers (OpticStudio) | source |
|---|---|---|---|
| **`20261102_LAS_final_FL105_1500nm.zmx`** | final design, **field lens at 105 mm** after the holed fold mirror, LO focus at 1.5 um | F/17.71 (sag 17.80 / tan 17.62), exit pupil -14.01 m, extraction 969.5 mm | `data/20261102/zemax/zemax_fl105.py`, log 20261102 |
| **`20261102_LAS_final_FL105_633nm_align.zmx`** | same, at 632.8 nm (HeNe alignment), field lens IN at 105 mm | F/17.71, exit pupil -14.12 m, extraction 970.0 mm | same |
| `20261021_LAS_final_noFL_633nm_align.zmx` | same mechanics, 632.8 nm, field lens OUT (the lens position does not enter) | F/16.89, exit pupil -19.11 m, extraction 904.3 mm | `data/20261021/zemax/zemax_final_design.py`, log 20261021 §2.9 |

## All models

| file | date | what | status |
|---|---|---|---|
| `originals/260318_DMS_LAS_v1.zmx` | 18 Mar | DMS_LAS v1 (external) | external original |
| `originals/260318_DMS_LAS_v4.zmx` | 18 Mar | DMS_LAS v4 (external). Configuration 4 has a pitfall: the image plane does not follow surface 33 | external original |
| `originals/261020_DMS_LAS_v0.zmx` | 20 Oct | DMS_LAS v0 (external): **base of every model below**. Ray aiming Off in the file: use Real | external original |
| `20261021_LAS_bench_now_d660.zmx` | 21 Oct | bench before the moves (sphere ~660 mm, mask 20.0 x 19.3 mm): F/13.14, extraction 584 mm, XP +16.2 m | historical |
| `20261021_LAS_design_E967_F17.7.zmx` | 21 Oct | no-field-lens variant, intermediate step (sphere 595.48 mm) | superseded |
| `20261021_LAS_design_E967_F17.7_XPm14.zmx` | 21 Oct | no-field-lens variant, DM +18.05 mm: F/17.70, XP -14.0 m | superseded |
| `20261021_LAS_final_FL_1500nm.zmx` | 21 Oct | final design, field lens at **120 mm**, 1.5 um: F/17.70, XP -14.00 m, extraction 968.0 mm | superseded by `20261102_..._FL105_1500nm` |
| `20261021_LAS_final_FL_633nm_align.zmx` | 21 Oct | same at 632.8 nm, field lens at 120 mm: F/17.70, XP -14.11 m, extraction 968.5 mm | superseded by `20261102_..._FL105_633nm_align` |
| `20261021_LAS_final_noFL_633nm_align.zmx` | 21 Oct | same mechanics, 632.8 nm, no field lens: F/16.89, XP -19.11 m, extraction 904.3 mm | **current** |
| `20261029_dsm_las_now_d192.zmx` | 29 Oct | bench as of 29 Oct (LO, one config), circular 19.2 mm stop on the DM, for the sensitivity matrix | current (sensitivity) |
| `20261029_dsm_las_now_fn1689.zmx` | 29 Oct | same, stop 20.135 mm giving WFNO 16.89 | current (sensitivity) |
| `20261102_LAS_final_FL105_1500nm.zmx` | 2 Nov | final design with the field lens moved to 105 mm, 1.5 um | **current** |
| `20261102_LAS_final_FL105_633nm_align.zmx` | 2 Nov | same at 632.8 nm | **current** |

Sources: 21 Oct models in `data/20261021/zemax/` (log 20261021 §2.8-2.9); 29 Oct in `data/20261029/zemax/`
(`README_sens.md`); 2 Nov in `data/20261102/zemax/` (`zemax_fl105.py`, `fl105.json`).
The 3D step `LAS_final_noFL_633nm_align.STP` stays in `references/zemax/`.
