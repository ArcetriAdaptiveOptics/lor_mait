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

## Layout images (3D viewer export)
- `t = oss.Tools.Layouts.Open3DViewerExport()`; set `OutputFileName`,
  `SaveImageAsFile = True`, `OutputPixelWidth/Height`, `StartSurface`,
  `EndSurface`, `NumberOfRays`, `CameraViewpointAngleX/Y/Z`, then
  `RunAndWaitForCompletion()` and `Close()`.
- **Start from surface 0** when the object is at finite distance (fibers):
  `StartSurface = 1` silently drops the source and the first beam segment.
- Camera angles depend on the model's global frame: here (0, 90, 0) is the
  top view of the board; the default (0, 0, 0) looked at it edge-on. Export a
  few angles once and pick by eye.
- Overlay configurations with `ConfigurationAll = True` and
  `SetConfigurationEnabled(c, bool)` (e.g. REF and LO fibers together).
- If the configurations differ by an odd number of reflections (one fiber in
  transmission, one in reflection), every mirror substrate is drawn on opposite
  sides and the optics look doubled and "facing". Fix on the working copy:
  `surface.DrawData.MirrorSubstrate = SubstrateType.None` for all surfaces;
  the surfaces then coincide.
- `OpenCrossSectionExport` reported success but wrote no file here: use the 3D
  viewer export.
- Annotate the PNG with matplotlib (crop rows, `annotate` with leader lines);
  pixel coordinates change with every export, so re-read the image first.

## Tooling pitfalls (scripts written from a bash heredoc)
- A `"\n"` inside Python source written through a bash heredoc + python
  replace became a real newline (SyntaxError). Edit such lines with the editor
  tool, or write the file with the file-write tool, not via shell-embedded code.

## Bench metrology rules of thumb (used in the reports)
- Single-mode fiber power inside a cone of half-angle NA:
  `1 - exp(-2 (NA/theta)^2)`, `theta = lambda / (pi * MFD/2)`.
  633 nm SM600 (MFD ~4.3 um) into NA 0.069: ~66 %; SMF-28 at 1.5 um: ~64 %.
- **Zemax `DIAM` (and `CLAP`) values are SEMI-diameters.** The DSM_LAS stop is
  9.22 mm semi-diameter = 18.4 mm beam; reading it as a diameter halved the NA
  (F/14.5 instead of F/7.3 at the trapped focus). Cross-check with a Jacobian
  entry: fiber z 10 um -> Z4 = dz NA^2 / (4 sqrt 3) = 7 nm only with NA 0.069.
- LED (or lamp) into a single-mode fiber: power x etendue ratio,
  `G_sm = 2 lambda^2`, `G_mm = pi (d/2)^2 * pi NA^2`. M1450F1 -> SMF-28 gives
  0.1-0.4 uW; a focused point source on a camera needs only ~nW.
- Peak-pixel fraction of an Airy PSF: `pi/4 * (pixel / (lambda N))^2`.
- Defocus: `Z4_rms = dz / (16 sqrt(3) N^2)`; at F/17.7, 632.8 nm, ~115 nm per mm
  of image shift, so an SHS locates a focus to ~0.05 mm.
- SHS behind a relay lens of focal f at F/N: beam diameter f/N; lenslets across
  = f / (N * pitch) (f = 50 mm, F/17.7, 75 um pitch -> ~37).
- A central obscuration (hole) of ratio eps covers ~eps x lenslets-across on the
  SHS map; its centre from partial intensities to ~0.15 lenslet.
- Two defocus compensators seen by one final sensor (fiber Z and sphere Z) are
  degenerate: measure the upstream one at the intermediate focus.
