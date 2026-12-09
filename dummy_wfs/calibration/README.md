# Dummy LOR loop calibrations

One YAML file per calibration, `<loop>/YYYYMMDD_HHMM_<loop>.yaml`, never edited after it is written (a new
calibration is a new file). The morning routine (`dummy_wfs/scripts/morning_routine.py`, step 4) loads the file named in
`calibration_default` of `dummy_wfs/config/lab_config.yaml`, or the newest one when that is null, and checks it
(`lor_mait.dummy_wfs.board_setup.load_calibration`: status OK / MISSING / INVALID, age in days). None exists yet
(4 Dec 2026): the procedures that measure them are still to be written.

## `psm/`: pupil position on the REF WFS vs PSM position (kind `psm_pupil`)

```yaml
kind: psm_pupil
created: 2026-12-05T10:30
source: data/20261205/20261205_103000_psm_calib/    # run folder of the measurement
psm_axes: [A, B]
psm_units: mrad                  # must be the units of the PSM stage in lab_config.yaml
pupil_units: px                  # pupil centre on the REF WFS camera (or subap)
reference_psm: {A: 0.0, B: 0.0}  # PSM position of the reference pupil
reference_pupil: [2256.0, 2256.0]
matrix: [[dx/dA, dx/dB], [dy/dA, dy/dB]]   # pupil_units per psm_units; must be invertible
pupil_target: [2256.0, 2256.0]   # optional: where the pupil loop puts the pupil
fit_rms: 0.05                    # optional, pupil_units
```

## `fco/`: focus Z4 on the REF WFS vs FCO position (kind `fco_z4`)

```yaml
kind: fco_z4
created: 2026-12-05T11:00
source: data/20261205/20261205_110000_fco_calib/
fco_axis: "1"
fco_units: mm                    # must be the units of the FCO stage in lab_config.yaml
z4_units: nm                     # Noll Z4 RMS
slope: -850.0                    # z4_units per fco_units; not zero
z4_zero_position: 6.42           # FCO position where Z4 = 0
fit_range: [5.0, 8.0]            # optional
fit_rms: 3.0                     # optional, z4_units
```
