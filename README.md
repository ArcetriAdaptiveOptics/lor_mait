# lor_mait

Code, configuration, optical models and documentation of the **MAIT (manufacturing, assembly, integration and test)
work on the MORFEO LOR WFS module** at INAF-Arcetri. The plan of the work is the MAIT plan,
[`docs/reference/E-MAO-PN0-INA-PLA-001_03 MORFEO LOR WFS Module MAIT Plan.md`](docs/reference/).

Two benches are in use (December 2026):

| bench | folder | what it is |
|---|---|---|
| **LAS**, LOR AO Simulator (MAIT plan PN0-SEq-04, §9.4) | [`las/`](las/README.md) | the test source that will feed the LOR WFS units: fibre source (HeNe, laser diode, broadband lamp) through a filter wheel and a shutter, OAP1, ALPAO DM BAX699 in the pupil, OAP2, holed fold, spherical mirror, F/17.7 output beam with the MORFEO pupil position. Today: USB camera at the first focus, Shack-Hartmann sensor (collimated, 50 mm) and GC1350 camera on a motorised stage at the second focus |
| **Dummy LOR** | [`dummy_wfs/`](dummy_wfs/README.md) | a mock-up of the LOR WFS board optics: Alvium G1-2040m at the focal plane of the reference WFS (REF WFS) after the lenslet array, S330 tip-tilt as pupil steering mirror (PSM), L505 as focus compensator (FCO), Allied G-034 at the focal plane of the low-order WFS (LO WFS) |

Logs, reports, the claims register, reviews, open questions and the day data are common to both benches.

## Layout

| folder | contents |
|---|---|
| `las/`, `dummy_wfs/` | one folder per bench: `README.md`, `CLAUDE.md` (bench recap for agent sessions), `zemax/` (OpticStudio models), `docs/`, `config/`, `scripts/`, `tools/` (double-click launchers); LAS also `calibration/` (DM basis, flats, Zemax bench description) and `sim/` (simulator outputs of 12 Oct 2026) |
| `lor_mait/` | the Python package: `paths` (repository root, configuration and run folders), `common/` (Vimba GigE camera, image analysis, darks, KSC101 shutter, GUI helpers), `model/` (Zemax model wrapper, observables, sensitivity, Monte Carlo), `las/` (LAS drivers, viewers, guided alignment program), `dummy_wfs/` |
| `relay_align/` | compatibility package: the old import paths `relay_align.*` and `python -m relay_align.lab.<tool>` resolve to `lor_mait` |
| `scripts/` | common infrastructure (`backup_las.py`, `sync_day_code.py`), `day_code/` (git mirror of the day scripts in `data/`) and forwarders that keep `python scripts/<name>.py` working for scripts moved into the bench folders |
| `logs/`, `data/` | day logs and day data of both benches (not in git; reviewer copy on the MORFEO shared Drive) |
| `reports/` | topic reports, `claims.md`, plans, task briefs, summaries |
| `review/`, `notes/` | independent reviews; open questions |
| `docs/` | `reference/` (the MAIT plan), `ZOSPY_KNOWHOW.md` |
| `tests/` | offline tests (no hardware) |

The rules on where every file goes, the logs, reports and backups are in [`CLAUDE.md`](CLAUDE.md).

## History and compatibility

Until 4 Dec 2026 this repository was `relay_align` (`https://github.com/mbonaglia/relay_align`, frozen at tag
`pre-lor_mait`). The git history is kept (`git log --follow <file>`). Folder moves:

| old (relay_align) | new (lor_mait) |
|---|---|
| `lab/` | `las/config/` |
| `bench/` | `las/calibration/` |
| `out/` | `las/sim/` |
| `tools/` | `las/tools/` |
| `zemax/README.md` | `las/zemax/README.md` |
| `docs/guide/`, `docs/report/` | `las/docs/guide/`, `las/docs/report/` |
| `scripts/<LAS script>.py` | `las/scripts/` (forwarder left in `scripts/`) |
| `scripts/alvium_viewer.py` | `dummy_wfs/scripts/` (forwarder left in `scripts/`) |
| `relay_align/{zmodel,observables,sensitivity,montecarlo}.py` | `lor_mait/model/` |
| `relay_align/lab/{analysis,darks,shutter_panel,guiutil,ksc101}.py` | `lor_mait/common/` |
| `relay_align/lab/*` (the rest) | `lor_mait/las/` |

What still works unchanged: `import relay_align.lab.devices` (same module object as `lor_mait.las.devices`),
`python -m relay_align.lab.shs_golden ...`, `python scripts/dm_hold.py ...`, and paths in old configuration files
starting with `lab/`, `bench/` or `out/` (`lor_mait.paths.resolve`). Day scripts of `data/` that build paths such as
`ROOT / "lab" / ...` by hand do not; re-run those from relay_align at tag `pre-lor_mait`.

## Setup

```
git clone https://github.com/ArcetriAdaptiveOptics/lor_mait.git
cd lor_mait
pip install -e .            # or set PYTHONPATH to the repository root
python -m pytest -q         # offline tests
```

- **LAS bench PC**: `setup_lab_env.bat` creates the conda environment `relay_align_lab` from
  `las/config/environment.yml`; launchers in `las/tools/` (see `las/tools/README.md`). Vimba X, Thorlabs Kinesis /
  FTDI drivers, SHSWorks with TCP/IP (port 29800). Details and the guided alignment program: `las/README.md`.
- **Dummy LOR PC**: Vimba 6 / VimbaPython (conda environment `lor_mait` (`environment.yml` at the root; `bronte` until 4 Dec 2026)) and a network card with jumbo frames for the
  Alvium; launchers in `dummy_wfs/tools/` (set `LOR_MAIT_PY` to another python if needed). Details:
  `dummy_wfs/README.md`.
- **OpticStudio** (model scripts): conda environment with `zospy`; each script opens exactly one session (the licence
  may be behind a VPN that blocks bursts of connections). Know-how: `docs/ZOSPY_KNOWHOW.md`.
- **Credentials** (Meross cloud and any other service with a login): never in this repository, which is public. On
  the lab PC they live in `%USERPROFILE%/.lor_mait/secrets/`, one `<service>.env` file per service with lines
  `NAME=value` (`meross.env`: `MEROSS_EMAIL`, `MEROSS_PASSWORD`; `_template.env` to copy for a new service); the user
  environment variable `LOR_MAIT_SECRETS` points at the folder. In code: `from lor_mait.common.credentials import
  get; get("MEROSS_EMAIL")` (an environment variable of the same name wins). `python -m lor_mait.common.credentials`
  lists which names are set, never the values.
- `LOR_MAIT_ROOT` overrides the repository root that `lor_mait.paths` finds (needed only for scripts executed outside
  the repository, e.g. Zemax jobs run by `zemax_worker`).
