#!/bin/bash
# 2 Dec 2026, F-number campaign on the final layout, runs A1 + A2 (SLS201 lamp, wheel 1), plan
# reports/plans/20261202_fnumber_campaign_final_layout.md §11.2 (user, 15:5x: "iniziare col lavoro ora su A").
# Every step logs its start, end and exit code; a failed step does not stop the sequence (each DM-dependent step starts
# from a fresh 20 min hold of the Fizeau flat). The DM is released at the end; the bench stays on.
# 15:55 restart: bench_snapshot with --no-cam (cam1 = the Alvium, now on the lor_wfs_dummy bench; the first start opened it at 15:53).
ROOT=/c/Users/labot/git/relay_align; C=$ROOT/data/20261202/fn_campaign; cd $C
E=/c/Users/labot/miniforge3/envs/relay_align_lab; export PATH="$E:$E/Library/mingw-w64/bin:$E/Library/usr/bin:$E/Library/bin:$E/Scripts:$PATH"; export PYTHONPATH=$ROOT
PY="$E/python.exe -u"; FLAT=$ROOT/data/20261104/20261104_155713_dm_hold/flatPosition.fits
say() { echo "$(date +%T) $*"; }
step() {  # step NAME TIMEOUT_S CMD...
  local n=$1 t=$2; shift 2; say "START $n: $*"
  timeout -s INT -k 120 $t "$@" > "$C/log_$n.txt" 2>&1; local r=$?
  say "END $n exit $r"; tail -2 "$C/log_$n.txt" | sed "s/^/    $n | /"
}
kcheck() {  # K-Cubes on the EX6002 (2 Dec 12:21 they dropped off); waits up to 10 min
  for i in 1 2 3 4 5; do
    out=$($PY -c "from relay_align.lab.ksc101 import list_kinesis; print(list_kinesis())" 2>&1)
    echo "$out" | grep -q 68800503 && echo "$out" | grep -q 27005591 && { say "K-Cubes ok"; return 0; }
    say "K-CUBES MISSING ($out), retry in 2 min"; sleep 120
  done
  say "K-CUBES MISSING, continuing (the step will fail)"; return 1
}
HOLD=""
hold_start() {  # hold_start TAG MINUTES
  $PY $ROOT/scripts/dm_hold.py $FLAT --note "2 Dec campaign A, $1" > $C/dm_hold_$1.out 2>&1 &
  HPID=$!; sleep 20; HOLD=$(ls -d $ROOT/data/20261202/*_dm_hold | tail -1); say "hold $1 started, $HOLD"
  sleep $(( $2 * 60 - 20 )); say "hold $1: $2 min elapsed"
}
hold_stop() { touch $HOLD/STOP; for i in $(seq 1 60); do grep -q "STOP file found" $HOLD/run.log 2>/dev/null && break; sleep 1; done; sleep 5; say "hold released ($HOLD)"; }
x_focus() {  # best focus of the zero-defocus states of the last defocus-rate run (warm-up excluded)
  $PY -c "
import json,glob,numpy as np
r=sorted(glob.glob('$C/run_*'))[-1]; s=json.load(open(r+'/states.json'))['states']
x=[q['x_r2'] for q in s if q['amp']==0 and not q.get('warmup')]
print(f'{np.mean(x):.3f}' if x else '11.90')"
}

say "=== RUN A1 (SLS201) ==="
kcheck
step A1_snapshot 900 $PY $ROOT/scripts/bench_snapshot.py --no-cam --label campaign_A_start
step A1_morning 4500 $PY $ROOT/scripts/morning_routine.py --source SLS201 --source-confirmed --wheel 1 \
  --start-exposure-us 213000 --keep-hold --note "2 Dec 16h, F-number campaign run A, SLS201"
HOLD=$(ls -d $ROOT/data/20261202/*_dm_hold | tail -1); say "morning hold kept: $HOLD"
step A1_M1_pupil 900 $PY -m relay_align.lab.shs_golden measure 20 fnc_A1_rim --source SLS201
kcheck
step A1_M2_cone_far 1800 $PY fn_scan.py 18 50 1 5 fnc_A1_far SLS201
step A1_M2_cone_near 1500 $PY fn_scan.py 0 11 1 5 fnc_A1_near SLS201
hold_stop
kcheck
step A1_M3_defocus_run1 9000 $PY p2_run_v8.py --source SLS201
hold_start A1_pre_tilt 20; hold_stop
kcheck
step A1_M4_tilt 5400 $PY tilt_cal.py

say "=== RUN A2 (SLS201) ==="
hold_start A2_pre_S1 20; hold_stop
step A2_S1_map_vs_raw 2400 $PY map_vs_raw_defocus.py run
hold_start A2_pre_M3 20; hold_stop
kcheck
step A2_M3_defocus_run2 9000 $PY p2_run_v8.py --source SLS201
XF=$(x_focus); say "best focus for M6 from the last defocus run: $XF mm"
hold_start A2_pre_cone 20
kcheck
step A2_M2_cone_far 1800 $PY fn_scan.py 18 50 1 5 fnc_A2_far SLS201
step A2_M2_cone_near 1500 $PY fn_scan.py 0 11 1 5 fnc_A2_near SLS201
step A2_M6_otf 1200 $PY otf_grab.py --x $XF --source SLS201 --n 500
step A2_M1_pupil 900 $PY -m relay_align.lab.shs_golden measure 20 fnc_A2_rim --source SLS201
hold_stop
step A2_snapshot 900 $PY $ROOT/scripts/bench_snapshot.py --no-cam --label campaign_A_end
say "=== RUN A DONE ==="
