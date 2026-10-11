# ZOSPy / ZOS-API know-how (learned on relay_align, Oct 2026)

Practical notes collected while building sensitivity matrices on OpticStudio
2025 R2 with ZOSPy 2.1.2 (conda env `zemax_env`, Python 3.9).

## Licence and sessions
- From home the API licence is reached through the work VPN, and bursts of
  `ZOS().connect()` calls got refused ("Licence is not valid for API"). Open
  **one** session and keep it: `scripts/zemax_worker.py` connects once and
  executes job files dropped in a folder (`ctx` dict persists between jobs).
- Several optical systems can live in the same session without new licence
  requests: `oss.ZOS.create_new_system()` returns another `OpticStudioSystem`
  (standalone mode only); `load()` a file into it.
- Never retry connections in a loop.

## Environment
- Run Python **through the activated env** (`conda run -n zemax_env ...`).
  Calling `envs\zemax_env\python.exe` directly leaves MKL/LAPACK DLLs off the
  PATH: any `np.linalg.svd` dies with exit code 0xC06D007F and no traceback.
- `conda run` refuses multi-line `-c` code: write a script file.
- `zp.constants.*` is populated only after `zp.ZOS()`: resolve constants lazily
  (inside functions), not at module import.

## LDE editing
- `ILDERow` objects are bound to an **index**: after `InsertNewSurfaceAt(i)`
  an old reference to surface `i` now points to the new surface. Do every
  insertion first, then re-resolve surfaces (e.g. by `Comment`) and write values.
- Coordinate return (`TiltDecenterData.CoordinateReturn = OrientationXYZ`,
  `CoordinateReturnToSurface = n`) is accepted only on **Coordinate Break**
  surfaces; on a Standard surface the setter is silently ignored.
- With `OrientationXYZ` the CB thickness is **driven by the return** (it
  becomes the value that restores Z). Put any following thickness on a
  separate dummy surface after the CB.
- Wrapping pattern for a rigid-body DoF about a pivot: `A` (zero CB anchor) →
  `P1` (decenter to pivot, thickness pz) → `P2` (perturbation: decenter then
  tilt) → `P3` (decenter back, thickness −pz+dz) → element → `R` (CB, coordinate
  return to A) → `T` (dummy carrying the element thickness). Verified: wrapped
  and raw models agree to all printed digits.
- Pickups, MCE and MFE surface references are renumbered automatically by
  `InsertNewSurfaceAt` / `RemoveSurfacesAt`.
- Fiber/object lateral shift per configuration: insert a CB right after the
  object and drive its decenters with MCE `PRAM` rows (shift sign inverted).
  Axial shift: the existing MCE `THIC 0` row.

## Analyses
- `ZernikeStandardCoefficients(surface=k)` on an **intermediate** surface
  does not report defocus (fiber z of 0.1 mm gave Z4 ≈ 0 while the final focus
  gave +78 nm). For an intermediate focus build a **truncated copy** whose
  image is that plane (`LDE.RemoveSurfacesAt`).
- Coefficients come in waves: multiply by `d.wavelength.value*1e3` for nm.
- An empty analysis text (ZOSPy lark `UnexpectedEOF`) means the trace failed
  (rays lost), not a parser bug: dump the chief ray with `RAGX/RAGY/RAGZ`
  surface by surface to find where.
- Fast scalar metrics without analysis windows:
  `oss.MFE.GetOperandValue(MeritOperandType.REAX, surf, wave, Hx, Hy, Px, Py, 0, 0)`
  (`REAX/REAY` position, `REAA/REAB` direction cosines, `RAG*` global).
- Standard Zernike numbering in OpticStudio: Z4 focus, Z5 astig 45°, Z6 astig
  0°, Z7/Z8 coma, Z11 spherical.

## Monte Carlo with Zemax as the bench
- Keep one `BenchModel` in the worker `ctx` and reuse it across jobs: building
  it (load + wrap + truncated copy) costs ~20 s, each full measurement ~2 s.
- Budget ~11 measurements per trial when the loop runs to its iteration cap:
  30 trials took ~12-15 min, not the 7 min estimated from a 3-trial smoke test.
- Wrap each trial in try/except: a large random misalignment can lose rays and
  the analysis returns empty text.

## Lab variants of a design file
- Build lab configurations on the copy, never in the design file: set every
  wavelength (SystemData + MCE `WAVE` rows), turn a lens into air (`Material=""`,
  `Radius=0` = flat, plus MCE `GLSS`/`CRVT` rows that would override it) and
  shift the final plane with a thickness delta.
- Evaluating a matrix on a plane far from focus fakes huge Z4/coma sensitivities
  (tilt -> lateral shift at a defocused plane): always re-focus the variant first.
- Focus location without analyses: marginal ray at the image,
  `dz = -REAY * REAC / REAB` (Py = 1); Py ~ 0 gives the paraxial focus.
- Worker queue: a STOP file created by a waiter can race the next queued job;
  touch STOP only after the last job's .out exists.
