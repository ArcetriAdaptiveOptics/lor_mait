# Task: finish the F-number discrepancy tests of 2 Dec 2026 (handover)

Handover from the bench session of 2 Dec 2026, 12:05 CET (user: "fai l'handover ad un altro agente"). Role of the
next session: **BENCH + WRITING** (user decision for this day), one hardware owner at a time.
- Read `CLAUDE.md` first, then `reports/claims.md` (C-67, C-68, C-73), the plan
  `reports/plans/20261202_fnumber_discrepancy.md`, the day log `logs/20261202_session.md` (§1-2.5), then this file.
- Conversation in Italian; code, logs and reports in English. Check the clock first (CET).
- **The user wants no hardware changes unless strictly necessary** (they take long and are not trivial): software and
  stored-data tests only; propose a change only if nothing else can decide, saying why.

## The question

With the field lens in, the output F-number from the **defocus rate** (best focus on the GC1350 stage against the SHS
defocus curvature c) is 17.99 ± 0.05 (1 Dec, lamp; HeNe 25 Nov 18.06), while the **lamp cone scan + Fresnel fit**
gives 17.71 (log 20261201 §2.4). Without the lens (11 Nov) the two agreed (17.0 / 16.99). Which one is right, and why?

## What 2 Dec has shown so far (log 20261202; scripts and outputs in `data/20261202/discrepancy/`)

| test | result |
|---|---|
| O1 `c_definition_check.py` | 11 Nov re-analysed with the 1 Dec definition of c (before / after the scan, interpolated): +0.1 to +0.4 % in F; "during" against "mean of before / after" moved dx/dc by up to 1.9 % on 11 Nov run 2 |
| O2 `dm_response_compare.py` | dx/dc (stage mm per nm/lenslet² of SHS curvature) should be an instrument constant, 2 (f_c/p)² = 0.889, independent of the lens. 11 Nov: 0.882-0.891; 25 Nov / 1 Dec: 0.902-0.911 (+2.3 %). Changed with the 18 Nov SHS / GC swap or the procedure, not with the lens |
| O3 `cone_walk.py` | stage tilted 0.9° to the reflected beam: 0.01 % effect, excluded |
| O4 `cone_sim_fl.py` | Fresnel fit on simulated scans of known F 17.70 with the 1 Dec pupil: β = 0.995 (reads 0.5 % fast) → corrected cone **17.79** |
| T1 `tilt_cal.py` / `tilt_cal_analysis.py`, run `tilt_104908/` | DM tilts; GC spot shift against the beam angle from the **raw** SHS frames (spot shift / 1.7018 mm): f_eff = 49.82 ± 0.23 mm → **F_tilt = 17.79 ± 0.08** (no stage, no edge model). Predictions were 49.58 (cone right), 50.39 (defocus rate right) |
| T1 side finding | SHSWorks' absolute tilt (mrad) is 1.45 × the raw spot displacement today and erratic; on 11 Nov they agreed. Not used. Open point (maybe the 26 Nov software pupil mask, Q-004) |
| T3 `map_vs_raw_defocus.py`, run `defraw_114926/` | c from the SHSWorks map against c from the raw spots of the same grabs: slope **0.9994 ± 0.0023**: the SHS scales agree; the 2 % is in the defocus-rate procedure |

Reading so far: two independent methods give **17.79** (tilt, corrected cone); the defocus rate is the outlier by
1.1 %; T1 + 1 Dec dx/dc give stage scale × SHS gain = 1.022 ± 0.011.

## What is running now (started by the previous session)

`data/20261202/discrepancy/t2_p2.sh`, launched 12:00:45 in the background of the previous session:
1. `scripts/dm_hold.py` holds the Fizeau flat (`data/20261202/20261202_120045_dm_hold/`) for 20 min;
2. at about 12:21 it creates `STOP` in that folder (DM released), then runs
   `p2_run_v7.py --source SLS201` (= 1 Dec v6 + one SHS map at every GC stage position, filling `c_scan`; 16 DM states,
   120 s settling; about 80-90 min) → `data/20261202/discrepancy/run_<HHMMSS>/`, console `p2_v7_console.txt`,
   launcher log `t2_launcher.out` (prints "exit 0" at the end). The script resets the DM to zero on exit.

**First thing to do:** check that it is still running (`t2_launcher.out`, `p2_v7_console.txt` growing,
`tasklist | grep python`). The background job may have stopped when the previous session closed. If it stopped:
- if `20261202_120045_dm_hold/` has no `STOP` and `dm_hold.py` is still running → leave it or create `STOP`;
- if `p2_run_v7.py` died mid-run, the states already written stay valid in `run_<HHMMSS>/states.json`; relaunch only
  the run part (`bash t2_p2.sh` repeats the 20 min hold, which is fine) after making sure nothing else holds the DM.
- Devices: DM BAX699 192.168.34.112, GC1350 192.168.34.111 + MTS50 (homed 10:43 today), SHSWorks open (exposure
  213 ms from the morning, golden applied), wheel 1, shutter open, lamp SLS201. Kinesis closed. IDS3010 not answering
  (not needed).

## Questions to answer after T2

1. **dx/dc of today and the c definition.** Analyse the T2 run with
   `python p2_analysis_v4.py run_<HHMMSS>` (copy in `discrepancy/`, uses `rim_today.json` = R 18.670 of 1 Dec; primary
   unchanged: c interpolated) and with the "during" definition:
   `c_definition_check.py` (add the T2 run to its `RUNS` list; it reads `c_scan` from the states when the npz `c` is
   empty: check that it picks the T2 values up) and `dm_response_compare.py` (add the run).
   Judge, as in the plan: dx/dc of T2 (interp) within 0.7 % of 1 Dec (0.902) → the constant is stable;
   "during" vs "interp" within 0.4 % → the timing of c is not the cause.
   - If "during" brings dx/dc to about 0.889 and F to about 17.8 → H6 (DM creep / c timing) explains the defocus-rate
     excess: the v4-v6 before/after method is biased; write it so.
   - If "during" still gives about 0.90 → the cause is elsewhere in the defocus-rate chain (best-focus estimator on the
     GC1350, the focus coupling GC ↔ SHS through pellicle 2); state it as open; propose (not do) the hardware test only
     if the user agrees it is needed.
2. Compare F from T2 with F_tilt 17.79 ± 0.08 and the corrected cone 17.79.

## After T2: close the day

1. Log `logs/20261202_session.md` §2.5: T2 result with its figure (`run_<HHMMSS>/p2_analysis_v4.png`, and the
   dx/dc figure re-made with the T2 run) and full captions (rules of the relay-align-workflow skill: every figure
   looked at, caption says what to see and the conclusion). Add the morning-routine result (run
   `data/20261202/20261202_095112_morning/`; `scripts/morning_report.py` as on 1 Dec, `data/20261201/morning/`) with
   its figures. End-of-day section: DM released, bench state; **ask the user before switching the bench off** (they
   did not ask for it today).
2. Reports: `reports/output_fnumber/output_fnumber.md` new §4.15 (2 Dec: tilt calibration, simulation, map/raw check,
   T2), summary-table row, top note; copy figures to `reports/output_fnumber/fig/`. `reports/claims.md`: C-73 history
   (2 Dec), possibly a new claim for the tilt-calibration F and one for the SHSWorks absolute-tilt anomaly; state of
   knowledge line. `reports/las_manifest.yaml`: entry for `data/20261202/discrepancy/` (scripts, outputs, run folders
   `tilt_104908/`, `defraw_114926/`, the T2 run; `allow_large: true` if needed) and the plan.
3. `python reports/build_reports.py` (from PowerShell), republish the output_fnumber artifact
   (https://claude.ai/artifact/SCpz3ap7SJKEH9TdmEsi4z, page + `output_fnumber.pdf`; read it first), update the date in
   `reports/README.md`, send the link.
4. `python scripts/backup_las.py --dry-run`, then for real; git commit (code, config, reports md+fig, claims, plans,
   tasks; never data/, logs/, references, html/pdf; do not commit other sessions' untracked files: `tools/uvc_viewer.bat`,
   `relay_align/lab/uvc_viewer.py`, the kit zip, etc.) and push; commit message ends with
   `Co-Authored-By: Claude Opus 5.5 <noreply@anthropic.com>`.

## Rules

- Every number from a script on stored data; scripts next to their outputs in `data/20261202/discrepancy/`.
- Verified numbers only; own computations labelled; corrections in the open, dated.
- Never touch the other bench (Manta, Goldeye, BAX751 192.168.34.100) or the Meross MSS425E.
- One program per device; scripts reset the DM to zero on exit.

## Report back

In Italian, short: T2 numbers (dx/dc, F primary and "during"), which hypothesis it supports, the best F with the field
lens today, what stays open, links.
