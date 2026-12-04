# relay_align: where files go

The repository is split by what a file *is*. Decide by this table before writing any file, then follow the rules below.

| folder | contents | written by |
|---|---|---|
| `logs/` | **only** the chronological session notes `logs/YYYYMMDD_session.md` (one per CET day), plus older thematic session notes (`YYYYMMDD_<topic>.md`) | the agent, during the day |
| `reports/` | clean **per-topic** reports (`reports/<topic>/<topic>.md`, the HTML/PDF built from them, `reports/<topic>/fig/`), `reports/archive/` = reports sent earlier (frozen) | the agent, at the end of each day |
| `reports/claims.md` | the **claims register**: every conclusion with ID C-xx, status, evidence (log § + script + data path), history; "State of knowledge" at the top; actions A-x. **Read it before stating anything about the bench** | writing session |
| `reports/plans/` | plans of a bench session, `YYYYMMDD_<what>.md`, written before it | writing (or bench) session |
| `reports/tasks/` | briefs for separate sessions, `YYYYMMDD_<topic>.md` | writing session |
| `reports/summaries/` | phase summaries, `YYYYMMDD.md` | writing session |
| `review/` | independent reviews `review_YYYYMMDD_<scope>.md` (instructions and prompt in `review/README.md`), reviewer scripts and outputs in `review/checks/`; `commento_report_output_fnumber.md` = external review of 28 Oct | review session only (answers by the writing session) |
| `references/` | inputs we did not produce: Zemax models (`references/zemax/`, never committed), datasheets, manuals, the MAIT plan, conventions notes, paper templates | user / agent copies them in |
| `data/YYYYMMDD/` | everything measured or computed that day: camera frames (GC1350, Alvium), SHS frames / maps, FITS / npy / json results, figures, the analysis scripts of that day **next to their outputs**, run folders of the bench tools (`YYYYMMDD_HHMMSS_<tag>/`) | scripts and the agent |
| `zemax/` | **all OpticStudio models in one place**: copies `YYYYMMDD_<name>.zmx/.ZDA` of the models written in `data/YYYYMMDD/zemax/`, the external originals in `zemax/originals/`, index and current reference in `zemax/README.md` (only the README is committed). Every new model is copied here and gets a row in the README; files here are not edited | agent |
| `data/cam2/` | FARO CAM2 files (`.fcdx`, `.igs`) as exported, original names | user |
| `data/photos/` | phone photos of the bench (`PXL_<UTC time>.jpg`, original names) | user |
| `bench/` | DM calibration inputs used by the code (KL basis, IM, flats `flatPosition.fits`, `ZernikeCmd.fits`) | stays: code reads it |
| `lab/` | configuration only (`lab_config.yaml`, crosshairs, GC pupil reference, environment, frozen SHS configuration `shs_golden/`); `lab/history/` = dated copies `<name>_YYYYMMDD_HHMM.<ext>` of every configuration file before it is changed | code / user |
| `notes/` | `open_questions.md`: questions for the user that the agent could not resolve, with the provisional assumption (format below) | agent / user |
| `scripts/`, `relay_align/`, `tests/`, `guide/`, `docs/` | reusable code, the student guide and its generated docs (`docs/guide`, `docs/report`, `docs/ZOSPY_KNOWHOW.md`, tracked in git) | developers |
| `tools/` | double-click launchers of the interactive bench tools (`alvium_crosshair.bat`, `gc_stage.bat`, `dm_flat.bat`, shared `_env.bat`); the code lives in `relay_align/lab/`; see `tools/README.md`. New operator tools go here, not in the repo root | developers |
| `out/` | old scratch of the simulator (12 Oct); do not add to it | - |
| **LAS** (shared Drive) `G:\Drive condivisi\MORFEO\WORKING AREA\PN0 - LOR WFS MODULE\MAIT\Lor Ao Simulator
elay_align\` | reviewer-ready copy of the reports and of their evidence: reports (md/html/pdf/fig), claims, logs, Zemax, references, photos, CAM2 and, per claim, the day scripts with the inputs they read and the outputs they write (selection in `reports/las_manifest.yaml`), `README.md`, `MANIFEST.csv`, a zip of the code. Readable from home and phone, **visible to the MORFEO colleagues**. Never edited by hand; the other folders of `Lor Ao Simulator\` are not touched | `scripts/backup_las.py` only |

## Rules
1. **Dates.** Check the clock first. The CET/CEST day of the measurement decides the folder: `data/YYYYMMDD/` and
   `logs/YYYYMMDD_session.md`. Never append a new day to an older log or folder.
2. **Logs hold text, not data.** Never save images, FITS, npy or json in `logs/`. Embed figures in the log with a relative
   link to `data/`: `![caption](../data/20261028/otf/psf_fit.png)`. Refer to code and run folders as
   `data/YYYYMMDD/...` (root-relative, in backticks). **Logs must be understandable without having followed the
   work** (user, 7 Nov 2026). Every section opens with an "In plain words" paragraph: what was asked, what was done,
   what came out, what it means, what comes next. No symbols, script names or run codes in that paragraph. The
   technical details follow it, with every symbol defined.
3. **One topic subfolder per experiment inside the day**: `data/YYYYMMDD/<topic>/` (e.g. `otf/`, `dm_sharpness/`,
   `shs_mask/`, `zemax/`). Scripts of the day live there and write their outputs next to themselves
   (`OUT = Path(__file__).resolve().parent`; `ROOT = OUT.parents[2]` from `data/YYYYMMDD/<topic>/`).
   A script reused on another day is copied into that day's folder or, if it is general, moved to `scripts/`.
4. **Bench tools** (`dm_hold`, `kl_flatten_shs`, `bench_snapshot`, the viewers, the guided procedure...) write run
   folders to `data/YYYYMMDD/YYYYMMDD_HHMMSS_<tag>/` (`session.log_dir: data` in `lab/lab_config.yaml`).
   New code must do the same: `ROOT / cfg["session"]["log_dir"] / stamp[:8] / f"{stamp}_<tag>"`.
   Only markdown notes written by tools go to `logs/`.
5. **Raw frames are kept as FITS** with the stage / encoder position and the exposure in the header when available.
   Do not overwrite earlier data: every acquisition gets its own time-stamped name.
6. **References** are read-only inputs. Zemax: work on a copy in `data/YYYYMMDD/zemax/` if a file has to be changed;
   never modify `references/zemax/*.zmx`. A new external document goes to `references/` with its original name.
7. **Reports** (`reports/<topic>/`): rewritten from the logs, organised by topic, not by day. Only verified numbers
   (measured, or OpticStudio); own computations labelled as such; figures copied into `reports/<topic>/fig/` (reports
   must not depend on `data/` paths); every number traceable to its log section (`logs/YYYYMMDD_session.md §n`).
   Index and topic list: `reports/README.md`. **Written for a mid-level researcher who has not followed the work**
   (user, 5 Nov 2026): glossary of every parameter and quantity in §2, every method explained step by step before
   its results, every figure with a full numbered caption, no unexplained shorthand or code names; full rules in
   `.claude/skills/relay-align-workflow/SKILL.md` ("Readability rules").
8. **End of each working day** (standing request of the user, 28 Oct 2026): fold the day's log into the topic reports
   (new results, superseded values marked) and into `reports/claims.md` (new claims, history lines, actions), rebuild
   the HTML and PDF of every report that changed (`python reports/build_reports.py`, run from PowerShell: from Git Bash Edge silently writes no PDF), publish them as artifacts, send
   the user the links, then **the LAS backup** (below) and the git backup commit (below).
9. **Moving or renaming** files: update every reference (logs, reports, scripts). Run folders in use by a running
   process (e.g. a `dm_hold` watching its STOP file) are not moved until the process ends.
10. Other bench's devices (Manta G-419B, Goldeye G-130, ALPAO BAX751 at 192.168.34.100) and the **Meross MSS425E** plug
    (same Meross account as the bench plug MSS210) are never touched (never switched, never even sent a command); select our
    devices by explicit ID / IP (GC1350 192.168.34.111, Alvium 192.168.35.114, DM BAX699 192.168.34.112; K-Cubes by
    serial behind the EX6002 USB server 192.168.34.115: KDC101 stage 27005591, KSC101 shutter 68800503).
11. **Corrections in the open.** A wrong statement is never deleted silently: a dated "**Correction (HH:MM, ...)**" under
    it in the log, a dated line at the top of the report, a history line on the claim (status REFUTED / SUPERSEDED).
12. **Configuration history** (user, 7 Nov 2026). Configuration files still being tuned (`lab/shs_golden/golden.yaml`
    and `.par`, `lab/lab_config.yaml`, the crosshair and GC pupil references) may be changed, but never overwritten
    without history: first copy the current version to `lab/history/<name>_YYYYMMDD_HHMM.<ext>`, then change it, then
    write in the day log what changed, why, and the name of the copy. The guard hook prints this reminder.
13. **Every image says what it shows** (user, 17 Nov 2026). Each figure and each panel states in plain words, inside the
    image, which data it shows: date, configuration (field lens in / out, mask, source, DM state) and instrument, e.g.
    "17 Nov 2026, field lens in, HeNe". Never an internal tag (`fl_hene`, `rep6`, run stamps) as the only label. In a
    comparison every panel / curve is labelled with its date and condition, so that the reader can tell which is which
    without reading the caption; the caption repeats it.

## Checks, doubts and protections (from the kit `kit_claude_code_banco_LOR`, merged 7 Nov 2026)

- **Automatic cross-checks (project skills):** a number that does not add up, changes between sessions / sources /
  settings, or two instruments disagree -> `discrepancy-triage` **before** proposing explanations; combining,
  comparing or converting data of different sources, or touching a conversion function -> `conventions-audit`;
  designing a measurement, judging repeatability or significance -> `measurement-protocol`; before writing a
  conclusion as a result -> subagent `independent-reviewer` (quick check; the full review stays in `review/`).
- **Principles:** a number without uncertainty, N and conditions is not a result; prediction and success criterion
  written before looking at the data; absolute accuracy, repeatability and response to a known change are different
  things; the expected value goes through the same pipeline as the measurement; suspect conventions, units, indices,
  signs and settings before physics; every parameter written to an instrument is read back; a hypothesis is discarded
  with a number and considered in both directions.
- **When in doubt, do not stop:** decide whether the doubt blocks everything or one branch (almost always one
  branch); check conventions in code / docs / a synthetic test first; if it stays open, add it to
  `notes/open_questions.md` and continue:
  `## Q-NNN <question>` / `- Opened: YYYY-MM-DD · Context:` / `- Why it matters:` / `- Provisional assumption:` /
  `- If the assumption is wrong:`; the user answers below and adds `[closed]` to the title. Stop only if no useful
  step is possible without the answer, and then end with a summary of what was done and the open questions.
- **Never change a test because it fails**: fix the code, or explain why the test is wrong.
- **Hooks** (`.claude/settings.json`, `.claude/lab_policy.json`, `.claude/hooks/`; only the user edits them):
  `guard.py` denies edits / deletions of protected paths (calibration inputs and saved flats in `bench/`, raw FITS /
  `.big` in `data/`, `references/`, `zemax/originals/`, `private/`, the hook configuration; copies from them are
  allowed) and warns before a configuration file is changed (rule 12); `post_edit_checks.py` runs the tests tied to
  a changed driver (`tests/test_conventions.py` for the Fringe -> Noll converters, `test_dm_modes`, `test_meross_plug`,
  `test_shs_golden`, `test_vimba_camera`, `test_ksc101`); `session_start.py` prints the date, the day folders, the
  open questions and these reminders. **No confirmation is asked for bench commands** (user decision, 7 Nov 2026).
- **OFFLINE mode:** when the file `.claude/OFFLINE` exists the user is not in the lab: every command whose text or
  Python script / module contains a hardware marker (driver modules, `relay_align.lab.devices`, the bench IPs,
  `meross`) is denied; analysis of stored data only. Create it with `New-Item .claude\OFFLINE`, remove it with
  `Remove-Item .claude\OFFLINE`. Day scripts that import `shs_robust` only to read files are also blocked then.

Reorganisation of 28 Oct 2026: `scripts/reorganise_20261028.py` (logs/<day> -> data/<day>, docs -> references,
lab/cam2 and photos -> data, docs/reports -> reports/archive; references rewritten). Backup of the old layout:
`C:\Users\labot\git\relay_align_backup_20261028`.

## Bench recap: what the bench has and how it is used (user request, 6 Nov 2026; keep it current)

Read this before any bench action; it is here so that it survives a loss of context. Details: the day logs cited.

**Two benches since late Nov 2026** (user, 4 Dec 2026; log 20261204 §0). Every log section names the bench it is about.
- **LAS**: the LAS test source described in the table below. Today: USB camera at the first focus, SHS (collimated
  beam, 50 mm) at the second focus, GC1350 on the motorised stage at the second focus.
- **Dummy LOR**: Alvium G1-2040m at the focal plane of the reference wavefront sensor (REF WFS), after the lenslet
  array; S330 as pupil steering mirror (PSM); L505 as FCO; Allied G-034 camera at the focal plane of the low-order
  wavefront sensor (LO WFS). Table "Dummy LOR bench" below.
- Whether the "other bench" of rule 10 (Manta, Goldeye, ALPAO BAX751) is a third bench, distinct from Dummy LOR, is
  open (Q-005). Until it is answered, rule 10 stands unchanged.

### LAS bench

| device | what / where | how we drive it | settings known to work |
|---|---|---|---|
| **Sources** | **SLS201 broadband lamp** (Thorlabs, halogen), **HeNe 632.8 nm**, **laser diode 632 nm** (since 6 Nov); **swapped by hand by the user only**; **all go through the wheel** since 6 Nov evening (the SLS201 bypassed it, lamp -> fibre port directly, on 5 Nov and on 6 Nov until the afternoon: its references of those days are not comparable with the wheel path; user, 9 Nov). Ask which one is in before measuring; never assume | - | SHS: HeNe 32 ms (wheel 1), SLS201 380 ms (wheel 1, 9 Nov; 140-185 ms with the old direct injection), laser diode 13 ms (wheel 1) / 106 ms (wheel 2); **new HeNe tube since 25 Nov: SHS 8-10 ms at wheel 1 (about 0.28 of the old tube), flux ±10 % frame to frame, one-sided pupil harm1 0.33** (log 20261125 §3.1-3.2); **26 Nov after the user's re-injection: SHS 21-30 ms, flicker 22 % rms, pupil even (harm1 0.15); check the fibre connector seat in the fibre port if the SHS defocus jumps (+740 nm on 26 Nov)** (log 20261126 §5-10) (`lab/shs_golden/golden.yaml` `sources:`) |
| **Filter wheel FW102C** | in the common source path; pos 1 **empty**, pos 2-6 **ND OD 1.21 / 1.52 / 2.27 / 2.95 / 3.65** (+-0.1, 632.8 nm, log 20261104 §3; `lab_config.yaml` `devices.filter_wheel.od`) | `relay_align/lab/fw102c.py` (`info / pos / set N`), FTDI serial TP03288515 (COM number changes; port busy if another program holds it) | Alvium with HeNe: pos 1 saturates at 183 us; **pos 2 -> 1.8 ms, pos 3 -> 4.3 ms, pos 4 -> 18 ms for peak ~0.5** (4 Nov). Flux noise HeNe 4.6 % rms frame to frame plus slow drifts. Laser diode (6 Nov): Alvium needs **pos 4** (724 us, peak 0.46), GC and SHS **pos 2** (1 ms, 106 ms); flux noise 5-9 % rms frame to frame and slow changes up to x1.6 in 30 min (log 20261106 §14) |
| **Shutter** SH05R/M on KSC101 | in the source path: darks for **all** cameras (Alvium, GC, SHS) | `relay_align/lab/ksc101.py` (serial 68800503, via EX6002), `tools/shutter.bat`; open per action; **one program at a time** (a script and the shutter GUI together hung a script for 25 min, 6 Nov) | darks at the same exposure: `shs_golden.take_dark`, `laser_status.py` |
| **DM ALPAO BAX699** | 97 actuators, 192.168.34.112, pupil mask on it | `scripts/dm_hold.py <flat.fits>` holds a command (STOP file releases); analysis scripts take it over and re-hold; `AlpaoDM.close()` resets to zero | Fizeau flat `data/20261104/20261104_155713_dm_hold/flatPosition.fits`; Zernike commands `bench/ZernikeCmd.fits` (rows Noll 1-10, **per m of mirror surface**, so 2 m of wavefront; user,
7 Nov 2026, correcting the earlier "per m of wavefront"), defined on the full Fizeau pupil of the DM, larger than the
SHS fit disk (SHS reads about 2 k^n per unit, k ≈ 0.82; log 20261107 §2-3); until 17 Nov the SHS saw the DM transposed, sign -1, rotated 3.0 deg (`rotate_basis(zc, -3)`, log 20261106 §13); **since 18 Nov (SHS and GC swapped: SHS direct, GC in reflection) one reflection fewer: rotated 90 deg, sign -1, plus 3.4 deg, cross-talk signs reversed; cancelling angle `rotate_basis(zc, -3.4)` (+3.4 doubled the cross-talk; **-3.4 confirmed 25 Nov**: residual astigmatism angles -0.35 ± 0.12 / +0.22 ± 0.16 deg, leak 24 % -> 1 %; optimum between -3.3 and -3.7, open; log 20261125 §2)**; **no mechanical shim** (user, 6 Nov: superseded by the software rotation); re-measure the angle after any DM / SHS move |
| **Alvium G1-2040m** (camera 1 until 26 Nov; **now on the Dummy LOR bench**, see below) | intermediate focus behind the pellicle, 192.168.35.114 (own NIC), 4512 x 4512, 2.74 um, Mono12 (Mono8 on 4 Dec, Dummy LOR) | `relay_align/lab/cam_viewer.py`, `tools/alvium_crosshair.bat`; in scripts: jumbo packets (`GVSPAdjustPacketSize`) + `DeviceLinkThroughputLimit` 100 MB/s, then **min exposure 183 us**; keep only frames with `get_status() == FrameStatus.Complete` (never `str(status)`: Python 3.11 prints the number); hot pixels at (2648, 2984) and (811, 2711) (25 Nov); **removed from the bench on 26 Nov 2026 (user: moved to another system; correction 4 Dec 2026 (user): that system is the Dummy LOR bench); last LAS record `data/20261125/final/alvium_pos_183542.*`, spot (2178.1, 2362.8) px with the HeNe**; **replaced on 26 Nov by a USB webcam (Sony IMX415 UVC, lensless; pysilico config `lab/pysilico_uvc.conf`, OpenCV in the `plico` env), focused by hand, spot (756.7, 795.3) px at 1920 x 1080; through the EX6002 only MJPG above 640 x 480, 10-25 % of the frames corrupted (reject frames off the median spot position), output not linear (log 20261126 §7-11, A-47)** | see the wheel row |
| **GC1350** | output focus, on the **MTS50 50 mm stage** (KDC101 27005591 via EX6002), 192.168.34.111, 4.65 um, Mono12 | `relay_align/lab/mts50.py` (home first: **the KDC101 loses its position at every power cycle**, reads 0 and not homed, 25 Nov), `tools/gc_stage.bat`, `gc_pupil_viewer.py`; Kinesis app closed | best focus without field lens x = 6.0-6.4 mm (6 Nov, after homing); with the field lens x ≈ 12.06 mm (25 Nov, HeNe); cone scans 12-50 mm (`data/20261106/fnum/fn_scan.py`); ~~GC1350 removed from the bench on 26 Nov 2026 (user); last record `data/20261125/final/fn_scan_fl_hene_final_184403/`~~ **correction 1 Dec 2026 (user): the GC1350 is still on the focus stage** (answers ping, stage homed 1 Dec; the 25 Nov plan to remove it was not carried out) |
| **Laser interferometer attocube IDS3010** (since 10 Nov) | 192.168.34.116, channel 1 (= axis 0 in the API) looks at the GC stage; environmental sensor connected (air index in use) | JSON-RPC on port 9090 `/api/json`, replies without an HTTP status line (plain socket, `data/20261110/stage_cal/stage_cal.py`); `com.attocube.ids.displacement.getAxisDisplacement` (pm), `adjustment.getContrastInPermille` -> [error, contrast, signal level, contrast] (permille), `system.resetError` / `system.resetAxis` (zero), `system.errorNumberToString` | 10 Nov: signal held only over 30-50 mm of the stage travel and was marginal there (count lost on moves); the user will make the set-up robust (log 20261110 §1-2); **25 Nov: after the power-up the IDS was in 'system idle' (measurement off: the environment unit then returns a frozen value); startMeasurement fails, contrast 2.6-3.5 % along the whole travel: needs re-alignment on site** (log 20261125 §4) |
| **SHS** Optocraft SHR4-075-GE + SHSWorks 12.003.3 | output beam, 889 lenslet spots (HeNe) | `relay_align/lab/shs_robust.py` (`ShsLink`, timeout 30 s), settings **only** via `python -m relay_align.lab.shs_golden apply / tune / measure --source HeNe|SLS201`; `take_dark` before evaluating (dark subtraction on) | frozen configuration `lab/shs_golden/golden.yaml` (Zernike order 8, gates: spots, max grey 0.62-0.90); **evaluation ellipse re-centred by the user on 26 Nov (left 1520.2, top 1146.2 px; whether SHSWorks counts y from the top is open, Q-004)** |

**Start of every bench day** (from 12 Nov 2026, A-41): `python scripts/morning_routine.py --source <source in the fibre>`
before any other DM command (about 30 min: DM Fizeau flat, SHS settling curve until the drift over 8 min is < 3 nm,
re-tune, 64 reference frames, air temperature; releases the DM at the end), then `python scripts/morning_report.py`
(plots per run, history, settling overlay). A DM command needs about 20 min to settle (Z4 starts 40-80 nm high, log
20261112 §1.1): no SHS or cone reading earlier.

**Bench mains power**: Meross smart plug **MSS210** (the account also has an **MSS425E: never touch it**, rule 10), via the Meross
cloud: `python -m relay_align.lab.meross_plug list | status | on | off --confirm "SPEGNI BANCO"` (credentials in
`private/meross_login.md`, git-ignored; `truststore` for the institute certificates). **Off only at the end of the
work and only when the user asks: once off, the DM cannot be switched on again until the user is on site** (user,
6 Nov). `off` refuses while a program holds the DM: release `dm_hold` first (STOP file).

Other bench's devices (Manta, Goldeye, ALPAO BAX751 192.168.34.100) are never touched. Bench scripts: short timeouts,
log written line by line, run in the background under a stall watchdog; never piped through `tail`.

### Dummy LOR bench (since late Nov 2026; user, 4 Dec 2026)

Only what is recorded so far; IPs, drivers and settings of the other devices go here when they are first used.

| device | what / where | how we drive it | settings known to work |
|---|---|---|---|
| **Source** | HeNe on 4 Dec (user) | - | - |
| **Alvium G1-2040m** | focal plane of the REF WFS, after the lenslet array; 192.168.35.114, ID `DEV_000A471E5F3E`, serial 04T38, firmware 11.0.9CF0C21E; lab PC card "Ethernet 3" (Realtek PCIe GbE, 192.168.35.111) with **Jumbo Frame 9014 bytes, MTU 9000** since 4 Dec | Vimba 6.0 / VimbaPython 1.2.1 (conda env `bronte`); select by ID and check the IP; run `GVSPAdjustPacketSize` at every open (the packet size is volatile, 1500 after power-off); keep only `FrameStatus.Complete` frames | 4 Dec, Mono8 4512 x 4512, exposure 4987 us, free run: **9000-byte packets, no throughput limit: 61/61 frames complete, 0 packets lost, 5.96 frames/s; with the 100 MB/s limit: 61/61, 4.78 frames/s; with 1500-byte packets 46/69 complete** (log 20261204 §2, `data/20261204/alvium_jumbo/`). Whether to keep the 100 MB/s limit of the LAS row on this bench is open |
| **S330** | pupil steering mirror (PSM) | not yet driven from this repo | - |
| **L505** | FCO | not yet driven from this repo | - |
| **Allied G-034** | focal plane of the LO WFS; **disconnected on 4 Dec** (HeNe in use) | not yet driven from this repo | - |

## Roles (user decision, 30 Oct 2026)

Three kinds of session, with hard boundaries:
- **Bench session**: the only one that opens instruments (DM BAX699, Alvium, GC1350, SHS / SHSWorks, MTS50, shutter KSC101). Writes
  `logs/` and `data/` (and saved flats in `bench/`, `.fits` + `.json` provenance). **One hardware owner at a time**:
  on 29 Oct two programs held the DM and the first to close reset it to zero. Never change SHSWorks settings or the
  SHS integration time from code; Kinesis closed when scripts use the stage; analysis scripts reset the DM to zero
  when they exit, so re-hold a command afterwards.
- **Writing session**: reads `logs/` and `data/` (may re-run analysis scripts on stored data), writes `reports/`
  (topic reports, `claims.md`, plans, tasks, summaries), answers reviews. Never opens instruments.
- **Review session**: clean context; reads `reports/` and their sources, may re-run analysis scripts on stored data
  read-only; writes only in `review/`. Never in the lab, never edits reports.

One session may be bench + writing when the user says so; the review is always a separate session.
Working method (plans, logs, claims, review, briefs): project skill `.claude/skills/relay-align-workflow/`
(preferred here over the generic `lab-experiment-workflow`).

## LAS backup on the shared Drive (user policy, 3 Nov 2026)

Code goes to git; the output of the code and the data reduction go to the MORFEO shared Drive (`backup.las_dir` in
`lab/lab_config.yaml`), so that the user can read them from home and phone and an external reviewer can verify every
result of the reports. Only what serves that: files a report or a claim relies on (unused or out-of-date data stay in
the lab `data/`), every file either cited in a report or with a self-explaining name.
- The selection is `reports/las_manifest.yaml` (writing session, like `claims.md`): when a report or claim cites new
  data, add the script, the inputs it reads and the outputs it writes. SUPERSEDED/REFUTED evidence stays only while
  a report still shows the old value.
- `python scripts/backup_las.py --dry-run`, then `python scripts/backup_las.py` (end of day, after the report rebuild,
  before the git commit; or when the user asks). The lint fails if a `data/...` / `logs/...` path cited in the reports
  is missing or not in the manifest; `.npy` > 20 MB needs `allow_large: true`.
- Files dropping out of the manifest go to `_superseded/YYYYMMDD/` in the destination, never deleted; nothing outside
  `relay_align\` on the shared Drive is touched.

## Git backup (user policy, 30 Oct 2026)

Private GitHub remote `origin`, branch `main`. Back up the light, important material: code (`relay_align/`, the day scripts of `data/` mirrored to `scripts/day_code/` by `python scripts/sync_day_code.py` before each backup commit (user, 2 Dec 2026),
`scripts/`, `tools/`, `tests/`), config (`lab/`, `bench/`), reports (Markdown + `fig/`, `claims.md`, `plans/`,
`tasks/`, `summaries/`, `archive/`; **not** the regenerable `reports/<topic>/*.html` / `*.pdf`), `review/`, `docs/`,
`guide/`, `CLAUDE.md`, `.claude/skills/`, `README.md`, `pyproject.toml`. **Never** `data/`, `logs/`, `references/`,
Zemax files (`.gitignore` enforces these), nor new files in `out/` (not ignored, because its 23 simulator files of
12 Oct are tracked: just do not add to it). A backup commit at the end of each working day (after the report rebuild) or when the user asks; separate
commits for code and documents when practical; check `git status --short` for large files before committing.
