#!/bin/bash
# 3 Dec 2026, F-number campaign on the final layout, runs B1 + B2 (HeNe, swapped in by the user this morning), plan
# reports/plans/20261202_fnumber_campaign_final_layout.md §11.2 (user, 13:05: "partiamo con b"). Starts after
# run_B_morning.sh (snapshot + morning routine, hold kept). Same structure as data/20261202/fn_campaign/run_A.sh, with:
# - x_focus globs run_[0-9]* directories only (run_A.sh matched run_A_launcher.out, log 20261202 §5.1);
# - HeNe: SHS at wheel 1, GC1350 at wheel 6 (as 25 Nov) for M3 / M4 / M5 / M6; cone scan (record only) at wheel 4;
# - M4 with tilt_cal_v2.py (wheel switched per camera), M5 with dof_grab.py (new), M6 otf_grab.py --wheel 6.
# 14:4x resume (run_B_resume.sh): run_B.sh stopped at 14:36 after M3 run 1 failed with "stage not homed" (bench
# power-cycled overnight; homing missing from the sequence); stage homed 14:36:59; resumes from M3 run 1.
# A failed step does not stop the sequence; each DM-dependent step starts from a fresh 20 min hold of the Fizeau flat.
ROOT=/c/Users/labot/git/relay_align; C=$ROOT/data/20261203/fn_campaign; cd $C
E=/c/Users/labot/miniforge3/envs/relay_align_lab; export PATH="$E:$E/Library/mingw-w64/bin:$E/Library/usr/bin:$E/Library/bin:$E/Scripts:$PATH"; export PYTHONPATH=$ROOT
PY="$E/python.exe -u"; FLAT=$ROOT/data/20261104/20261104_155713_dm_hold/flatPosition.fits; SRC=HeNe; GW=6
say() { echo "$(date +%T) $*"; }
step() {  # step NAME TIMEOUT_S CMD...
  local n=$1 t=$2; shift 2; say "START $n: $*"
  timeout -s INT -k 120 $t "$@" > "$C/log_$n.txt" 2>&1; local r=$?
  say "END $n exit $r"; tail -2 "$C/log_$n.txt" | sed "s/^/    $n | /"
}
kcheck() {
  for i in 1 2 3 4 5; do
    out=$($PY -c "from relay_align.lab.ksc101 import list_kinesis; print(list_kinesis())" 2>&1)
    echo "$out" | grep -q 68800503 && echo "$out" | grep -q 27005591 && { say "K-Cubes ok"; return 0; }
    say "K-CUBES MISSING ($out), retry in 2 min"; sleep 120
  done
  say "K-CUBES MISSING, continuing (the step will fail)"; return 1
}
HOLD=""
hold_start() {  # hold_start TAG MINUTES
  $PY $ROOT/scripts/dm_hold.py $FLAT --note "3 Dec campaign B, $1" > $C/dm_hold_$1.out 2>&1 &
  sleep 20; HOLD=$(ls -d $ROOT/data/20261203/*_dm_hold | tail -1); say "hold $1 started, $HOLD"
  sleep $(( $2 * 60 - 20 )); say "hold $1: $2 min elapsed"
}
hold_stop() { touch $HOLD/STOP; for i in $(seq 1 60); do grep -q "STOP file found" $HOLD/run.log 2>/dev/null && break; sleep 1; done; sleep 5; say "hold released ($HOLD)"; }
x_focus() {  # best focus: mean x_r2 of the non-warm-up amp-0 states of the last defocus-rate run folder
  $PY -c "
import json,glob,os,numpy as np
r=[p for p in sorted(glob.glob('run_[0-9]*')) if os.path.isdir(p) and os.path.exists(p+'/states.json')]
s=json.load(open(r[-1]+'/states.json'))['states'] if r else []
x=[q['x_r2'] for q in s if q['amp']==0 and not q.get('warmup')]
print(f'{np.mean(x):.3f}' if x else '11.80')"
}

say "=== RUN B1 (HeNe), resumed after the stage homing (14:36) ==="
HOLD=$(ls -d $ROOT/data/20261203/*_dm_hold | tail -1); say "hold of 14:35:56 kept: $HOLD"
until [ $(( $(date +%s) - $(date -d "2026-12-03 14:35:56" +%s) )) -ge 1200 ]; do sleep 10; done; say "hold: 20 min elapsed"
hold_stop
kcheck
step B1_M3_defocus_run1 9000 $PY p2_run_v8.py --source $SRC --shs-wheel 1 --gc-wheel $GW
hold_start B1_pre_tilt 20; hold_stop
kcheck
step B1_M4_tilt 5400 $PY tilt_cal_v2.py --shs-wheel 1 --gc-wheel $GW

say "=== RUN B2 (HeNe) ==="
hold_start B2_pre_S1 20; hold_stop
step B2_S1_map_vs_raw 2400 $PY map_vs_raw_defocus.py run
XF=$(x_focus); say "best focus for M5 / M6 from the last defocus run: $XF mm"
hold_start B2_pre_dof 20
kcheck
step B2_M1_pupil_pre_dof 900 $PY -m relay_align.lab.shs_golden measure 20 fnc_B2_rim_pre_dof --source $SRC
step B2_M5_dof 2400 $PY dof_grab.py --x $XF --source $SRC --wheel $GW
step B2_M1_pupil_post_dof 900 $PY -m relay_align.lab.shs_golden measure 20 fnc_B2_rim_post_dof --source $SRC
step B2_M6_otf 1200 $PY otf_grab.py --x $XF --source $SRC --n 500 --wheel $GW
step B2_wheel1 120 $PY set_wheel.py 1
hold_stop
hold_start B2_pre_M3 20; hold_stop
kcheck
step B2_M3_defocus_run2 9000 $PY p2_run_v8.py --source $SRC --shs-wheel 1 --gc-wheel $GW
hold_start B2_pre_cone 20
kcheck
step B2_wheel4 120 $PY set_wheel.py 4
step B2_M2_cone_far 1800 $PY fn_scan.py 18 50 1 5 fnc_B2_far "HeNe 632.8 nm in fiber, wheel 4"
step B2_wheel1b 120 $PY set_wheel.py 1
step B2_M1_pupil_end 900 $PY -m relay_align.lab.shs_golden measure 20 fnc_B2_rim_end --source $SRC
hold_stop
step B2_snapshot 900 $PY $ROOT/scripts/bench_snapshot.py --no-cam --label campaign_B_end
say "=== RUN B DONE ==="
