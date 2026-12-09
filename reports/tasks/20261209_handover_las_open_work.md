# Task: open work on the LAS bench after the F-number campaign (handover)

Handover written on 9 Dec 2026, 14:20 CET, at the user's request ("fai handoff di questa chat per un altro agente").
It was written by the LAS bench session that ran the F-number campaign (runs A, B and C, 2-4 Dec 2026). That session
still worked in the old repository `relay_align`.

- **Last bench session:** 4 Dec 2026 (run C).
- **Since then:** nothing was measured on the LAS bench.
- **Now:** nothing is running; the bench has been off since 4 Dec, 16:23.

## 0. First: bring run C into lor_mait (writing, no bench)

The move to `lor_mait` (4 Dec, around noon) happened while run C was still running. The run C results were therefore
committed to `relay_align` only, after its freeze tag `pre-lor_mait`: commit 02e0ab7, merged through PR #1 as
75f8c04. **This repository does not have them yet.**

1. **Commits to port:** `git -C <relay_align> diff pre-lor_mait 75f8c04`. Leave out the CLAUDE.md and README.md
   freeze note.
2. **Files that commit changes:**

   | relay_align path | target in lor_mait |
   |---|---|
   | `reports/fnumber_final_layout/fnumber_final_layout.md` (new §6 "Run C", status line with a correction, run C paragraph, "Still to do" renumbered §7) | same path |
   | `reports/fnumber_final_layout/fig/fig_runC_fnumber.png` | same path |
   | `reports/claims.md` (header line for 4 Dec, history lines on C-73 and C-74, one line in the state of knowledge) | same path |
   | `reports/las_manifest.yaml` (group C-73 extended with `data/20261204/fn_campaign/` and `data/20261204/20261204_*/`) | same path |
   | `scripts/day_code/20261204/fn_campaign/*` (17 scripts) | same path |

   This repository may have changed these files since 4 Dec (Dummy LOR work). Merge by hand and do not overwrite.
3. **Rebuild and republish.** Rebuild the report in PowerShell with `python reports/build_reports.py fnumber_final_layout`
   and republish it to the same artifact: https://claude.ai/artifact/H1eM7pgCSLkWstHGe2ZKHj (version 3 is the run C
   version built from relay_align).
4. **Logs and data on the LAS PC.** They are in the old checkout, not versioned:
   - `C:\Users\labot\git\relay_align\logs\` (`20261202_session.md`, `20261203_session.md`, `20261204_session.md`);
   - `C:\Users\labot\git\relay_align\data\` (`20261202/`, `20261203/`, `20261204/`).

   The fresh clone of lor_mait at `C:\Users\labot\git\lor_mait` (cloned 9 Dec) has no `logs/` and no `data/`. Ask
   the user how the two should be joined (copy, move or junction) before any bench session from this clone.
5. **LAS shared Drive.**
   - The run C files were copied on 4 Dec to the old frozen folder `Lor Ao Simulator\relay_align\` (742 files,
     11.3 GB).
   - The new destination is `Lor Ao Simulator\lor_mait\`.
   - Once 1-4 are done, run `python scripts/backup_las.py --dry-run`, then run it for real.

## Read first

1. The `CLAUDE.md` of this repository, then `las/CLAUDE.md` (bench recap).
2. `reports/claims.md`:
   - C-73 (defocus rate) and C-74 (tilt calibration);
   - C-75 (SHSWorks absolute tilt);
   - the Actions list.
3. `reports/fnumber_final_layout/fnumber_final_layout.md`, §5 here; run C §6 after step 0.
4. The day log of 4 Dec (location in step 0.4). Also 2 and 3 Dec if you need the details of runs A and B.
5. The plans `reports/plans/20261202_fnumber_campaign_final_layout.md` (§5 for part 2, §11 for the runs by source)
   and `reports/plans/20261202_fnumber_discrepancy.md`.
6. The earlier handover `reports/tasks/20261202_handover_fnumber_discrepancy.md`, for the O1-O4 and T1-T3 tests of
   2 Dec.

## Lessons of the campaign (in addition to the rules of CLAUDE.md)

- **Environment:** `relay_align_lab` in Miniforge, with PYTHONPATH set to the repository root.
- **Step wrapper:** `timeout -s INT -k 120` in Git Bash does not reach Windows python with SIGINT; SIGKILL follows
  120 s later. To stop a step, kill the python process by its PID. On 4 Dec a stopped launcher killed the morning
  routine this way, and run C had to restart from the beginning.
- **After an SHSWorks restart** (it hung on 4 Dec at 12:47):
  1. freerun off;
  2. `open_cameras()`;
  3. freerun on;
  4. set SHU to the morning value (240 ms for the lamp);
  5. run `shs_golden.take_dark`.

  Without a dark, evaluations fail with "subtract dark measurement". Do not run `tune` afterwards: it changes SHU
  and the dark no longer matches.
- **DM holds:** the analysis scripts reset the DM to zero on exit, so every DM-dependent step starts from a fresh
  20 min hold of the Fizeau flat (C-69). A test of keeping the flat held between steps, to shorten the day, was
  proposed and not done.
- **Snapshots:** the Alvium 192.168.35.114 is on the Dummy LOR bench, so run `bench_snapshot --no-cam` on the LAS.

## Where the F-number stands (4 Dec)

Field lens in, final layout. All values are verified, from the run C report §6 and log 20261204 §7.

| method | run A, lamp (2 Dec) | run B, HeNe (3 Dec) | run C, lamp (4 Dec) |
|---|---|---|---|
| defocus rate, c interpolated (run 1 / run 2) | 17.955 / 18.008 | 18.096 / 18.160 | 17.944 ± 0.064 / 17.977 ± 0.053 |
| cone scan + Fresnel fit, uncorrected | 17.724 / 17.778 | record only | 17.793 ± 0.037 / 17.763 ± 0.038 |
| tilt calibration | 17.747 ± 0.099 | 18.111 ± 0.17 | 17.943 ± 0.114 |

- **Defocus rate:** the four lamp runs give 17.976 ± 0.024 (χ² 1.06/3). The two HeNe runs give 18.135 ± 0.052, which
  is +0.9 %, 2.8 combined statistical errors. There is only one laser day, so source and day are not fully separated.
- **Cone scan:** run C repeats run A.
- **Pupil rim:** at the start of run C it was 0.09 % larger (18.6769 lenslets); at the end it was back at the run A
  value (18.6594 lenslets).
- **Tilt calibration:** run C (17.94) lies between runs A and B, so on its own it does not decide.
- **Review:** an independent review checked the numbers. Its caveats are in report §6 and log §7.

## Open work, in priority order

### A. F-number (main thread)

1. **Laser excess: systematic triage** (C-73, C-74; project skill `discrepancy-triage`). List every possible cause,
   check each one on the stored data of runs A, B and C, and only then explain. Candidates to check:
   - the source spectrum or pupil profile (apodisation: 0.59 lamp, 0.30 HeNe, C-51);
   - HeNe flux flicker against the curvature c;
   - the day-to-day state: temperature, injection, the morning routine readings;
   - the SHS spot-count gate;
   - the settling of c after DM commands.

   A second HeNe day may be needed to separate source from day. That is a source swap by the operator, so ask the
   user first.
2. **Part 2 of `fnumber_final_layout`** (campaign plan §5). Compare the methods through the scales they do not share
   and arrive at one best value, keeping the defocus-rate discrepancy open.
3. **Run A data taken but not analysed:**
   - 500 frames at best focus (log 20261202 §5.1); the lamp spectrum is not measured;
   - near-side cone scans 0-11 mm; their analysis is not validated.
4. **dx/dc up 2.3 % since the 18 Nov SHS/GC swap** (C-73, discrepancy plan §2 O2). The deciding test is hardware
   (A-49): the GC back in the direct beam, or pellicle 2 out of the GC arm. It is proposed and not agreed: ask, do
   not do.
5. **SHSWorks absolute tilt reads 1.45 × the raw spot shift** (C-75). Check the y convention of the SHSWorks mask
   (A-45, Q-004).
6. **Absolute scales:**
   - stage scale (A-39): the interferometer needs realignment by hand, by the user;
   - focal length of the SHS collimator (AC254-050-B): still nominal;
   - five-pin mask on the DM (A-40).
7. **Exit pupil:** the requirement is -14 m with the field lens. It has never been verified on the bench.
8. **Cone-scan method:**
   - Fresnel window systematic (A-6);
   - forward-model fit of the whole stack (A-35, A-36);
   - dust cleaning (user) and repeated diode scans (A-37).

### B. Alignment and optical quality (`bench_alignment` §9)

- Fixed SHS Z5 of about 165 nm with the DM on the Fizeau flat (A-20; plan
  `reports/plans/20261104_astigmatism_and_power_cycle.md`).
- Stress-free mount of the 45° holed flat (A-3). Then a new SHS flat and a re-check of the hole centring.
- First-relay astigmatism of about 55 nm: SHS axis orientation in the OpticStudio frame (A-16), then the A/B test of
  fiber plus DM tilt (A-17).
- REF/LO co-alignment on the intermediate focus: (-10, +19) µm against a 5 µm tolerance.
- Mirror-type ND in front of camera 1: replace it with an absorbing filter (ghost).
- Stability across power cycles (A-21) and of a held flat over a day or a night (A-14).

### C. DM calibration (`dm_calibration` §8)

- Spherical or focus command on the sub-pupil (rest of A-33), and the sign of the two tilt axes.
- Zernike commands rebuilt on the SHS sub-pupil (A-34); the about 3 % gain gap and 4 % anisotropy (A-28).
- DM→SHS rotation with the 26 Nov SHS mask (A-44).
- Smaller items:
  - the factory flat `BAX699_bestFlat.4D` is on the 4D PC only;
  - the `max_cmd 0.3` software clip;
  - the night drift of Z4 (about 29 nm/K).

### D. SHS repeatability (`shs_repeatability` §5)

- Repeatability between sessions (A-41).
- Cause of the about 10 nm frame-to-frame scatter (A-43).
- Store and gate the per-frame spot count, spot level and reconstruction error in every script that reads the SHS
  (A-42).
- Absolute accuracy (A-25).
- Threshold proportional to the spot level (A-27).

### E. Tools and infrastructure

- Filter-wheel ODs, measured cleanly (A-46).
- USB webcam at the intermediate focus (A-47).
- Laser-diode power stability (A-32).
- Realtek power-saving options still on.

### F. Writing and housekeeping (no bench)

- **Actions register in `claims.md`:** partly out of date. A-1, A-13 and A-19 date from before the field lens, which
  is now mounted. The "State of knowledge" is dated 8 Nov.

  A writing-only pass would update both, with dated corrections in the open and nothing deleted.

## Waiting on the user

- **Logs and data on the LAS PC:** how this clone and the old `relay_align` checkout share them (step 0.4).
- **Decisions:** A-49 (hardware) and a second HeNe day.
- **Manual work:**
  - interferometer realignment (A-39);
  - caliper measurements of the mask and the standoff (A-2);
  - dust cleaning (A-37);
  - SHSWorks "Messages" off (A-23).

## Suggested order for the next session

1. Step 0: port run C, rebuild the report, then the LAS backup.
2. Item A.1 on stored data only:
   - write the list of candidate causes, each with its prediction, before looking at the data;
   - check each candidate on the 2, 3 and 4 Dec data;
   - write the result in the day log and update the claims C-73 and C-74.
