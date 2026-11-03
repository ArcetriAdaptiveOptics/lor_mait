# Plan 4 Nov 2026: remove the fixed astigmatism; bench stability across power cycles

Session: BENCH (+ writing at the end), user + Claude, about 4-5 h. Tests claims: C-35, C-36, C-23, C-32.
Actions: A-20, A-21, A-16, A-17.

## Why

On 3 Nov, with the DM on the Fizeau flat (`bench/flatPosition.fits`), the relay showed ~160-180 nm of astigmatism on
the SHS, a line-shaped spot at the first focus (Alvium SR 0.10-0.23) and line foci 2 mm apart at the output (GC SR
0.09-0.13) (log 20261103 §2-4). The same with the HeNe and the SLS201, so it is not the source, but both reach OAP1 by
reflection on the 45 deg dichroic, so the dichroic is not excluded. Moving the LO fiber in y (spot -165 um on the
Alvium) removed ~75 nm of SHS Z6, as the OpticStudio sensitivity predicts; moving it in x by 100 um (spot 105 um) left
SHS Z5 at ~+165 nm (model: ~54 nm change) (log 20261103 §6-7, C-35). The remaining Z5 is not field-dependent: a fixed
45 deg astigmatism in the first relay. The user wants the DM commands as low as possible: the DM stays on the Fizeau
flat and the astigmatism is removed by alignment / mounts.

Hypotheses for Z5 ~+165 nm and what each predicts:
- **H1 dichroic mount stress or bending** (45 deg plate in reflection in the diverging beam): Z5 changes while its
  mount screws are loosened, reversibly; Z5 is the same with the REF fiber only if the stress also acts in transmission.
- **H2 OAP1 mount stress**: Z5 changes while OAP1's screws are loosened.
- **H3 DM mount stress** (DM + mask on the new mount since 28 Oct): Z5 changes while the DM mount is loosened.
- **H4 OAP1 tilt** (model: up to ~110 nm per mrad, with pointing change): Z5 changes linearly with an OAP1 tip/tilt
  step; the spot moves and must be re-pointed (fiber, not DM commands).

Second question (user): is the bench stable across power cycles and days? The "everything moved in the morning"
of the past days has candidates: DM at zero until a flat is loaded, MTS50 not homed, shutter closed, settling after
power-on (C-14, log 20261030 §4: SHS -8 nm per repeat), real mechanical drift. Only a fixed morning protocol with
nothing touched separates them.

## Device ownership

| device | held by | note |
|---|---|---|
| DM BAX699 (192.168.34.112) | `baseline.py` during a measurement; `dm_hold` between them | Fizeau flat only; scripts reset to zero on exit |
| SHS / SHSWorks | read-only over TCP | integration / config set by the user; TCP server must stay on |
| GC1350 + MTS50 | `baseline.py` | Kinesis closed; Home after a power cycle |
| Alvium | `baseline.py` or `cam_viewer` (never both) | |
| Shutter KSC101 | `baseline.py` (state checked first, darks) | CLOSED after a power cycle; via EX6002 (drops devices) |

## Steps

| step | what | DM | duration |
|---|---|---|---|
| 0 | **Morning snapshot, nothing touched** (A-21 day 1): power on, Home, `baseline.py` full (shutter, darks, SHS, Alvium, GC scan 0.2-4.0 mm). Then again at +30 min and +60 min (settling) | Fizeau flat | 1 h (can overlap with step 1 set-up) |
| 1 | SHS flux: user reduces the SHS light until 0 saturated not-hot pixels; noise floor: 10 x `baseline.py --shs-only` without touching anything | Fizeau flat | 20 min |
| 2 | **H1 dichroic**: SHS live monitor (`shs_monitor.py`, Zernikes every few s) while the user loosens the dichroic mount screws one at a time, then re-tightens gently; A/B/A | Fizeau flat | 30 min |
| 3 | H2 OAP1, H3 DM mount: same as step 2 | Fizeau flat | 30 min each |
| 4 | If no mount explains it, H4: OAP1 tip/tilt step (small, known), re-point the Alvium with the fiber, measure; repeat in both signs | Fizeau flat | 45 min |
| 5 | Final: `baseline.py` full; save the Alvium crosshair of the final state; end-of-day snapshot (A-21 reference for 5 Nov) | Fizeau flat | 15 min |

## How to judge (written before the data)

- Noise floor (step 1): std of Z5 / Z6 over 10 readings; with no saturation expected < 5 nm (3 Nov with saturation:
  Z5 +-10, Z6 ~30 nm). A mount effect is real if it exceeds 3 x this std and comes back on re-tightening.
- H1-H3 decided by step 2-3; H4 by a linear Z5 change with the tilt step (model ~110 nm/mrad at most).
- Success: SHS Z5 and Z6 both < ~30 nm on the Fizeau flat; Alvium SR > 0.5 (30 Oct with the GC flat: 0.66);
  GC line foci < 0.5 mm apart.
- Power-cycle stability (A-21): between the evening snapshot and the next morning (after Home and the flat), Alvium
  centroid change < 20 um, SHS Z4..Z8 change < 20 nm, GC best focus change < 0.1 mm. Larger changes with nothing
  touched = real drift; compare with the settling curve of step 0.

## Questions for the user at the start

- Was anything touched overnight? Source (HeNe on the LO port?), SHS integration / config, NDs.
- Which screws hold the dichroic, OAP1 and the DM mount; can they be loosened without moving the optic?
- Fiber micrometers: reading now, backlash direction (3 Nov: the first y step was lost in backlash).

## Risks

- EX6002 drops the KSC101 / KDC101: reconnect in the USB Server utility, re-run the step (the script stops before
  measuring).
- SHSWorks TCP server off after GUI changes: re-enable it; never change SHSWorks settings from code.
- Saturated SHS: absolute Zernikes unreliable, pupil detection changes; fix the flux first (step 1).
- Kinesis open: hides the stage and the shutter; keep it closed.
- Live figure of a scan: `scripts/live_scan_view.py` in its own process (3 Nov: in-loop figures hang).

## Commands

```
python data\20261103\baseline\baseline.py --coarse 0.2 4.0 0.2 --fine 0.3 0.05     (full; copy to data\20261104\ first)
python data\20261103\baseline\baseline.py --shs-only | --no-gc | --gc-only
python data\20261029\aberr\shs_monitor.py none                                      (SHS live Zernikes; copy to today)
python scripts\dm_hold.py bench\flatPosition.fits                                    (between measurements; STOP file)
python -m relay_align.lab.cam_viewer                                                 (Alvium, crosshairs, never with a script)
```
Interpreter: `C:\Users\labot\miniforge3\envs\relay_align_lab\python.exe`, PYTHONPATH = repo root.
