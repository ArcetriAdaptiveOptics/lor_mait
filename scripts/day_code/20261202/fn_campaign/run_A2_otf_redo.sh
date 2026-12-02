#!/bin/bash
# 2 Dec 2026 ~22:00: redo of run A step A2_M6_otf, which failed at 21:56 (run_A.sh x_focus globbed run_* and hit
# run_A_launcher.out, so --x came empty; the otf_grab fallback then hit run_201651_v8.log). Best focus given explicitly:
# 11.769 mm = mean x_r2 of the non-warm-up amp-0 states of run_201651. Waits for RUN A DONE, 20 min Fizeau-flat hold, grab, release.
ROOT=/c/Users/labot/git/relay_align; C=$ROOT/data/20261202/fn_campaign; cd $C
E=/c/Users/labot/miniforge3/envs/relay_align_lab; export PATH="$E:$E/Library/mingw-w64/bin:$E/Library/usr/bin:$E/Library/bin:$E/Scripts:$PATH"; export PYTHONPATH=$ROOT
PY="$E/python.exe -u"; FLAT=$ROOT/data/20261104/20261104_155713_dm_hold/flatPosition.fits
say() { echo "$(date +%T) $*"; }
until grep -q "RUN A DONE" run_A_launcher.out; do sleep 20; done; say "run A done, starting OTF redo"
$PY $ROOT/scripts/dm_hold.py $FLAT --note "2 Dec campaign A, OTF redo" > $C/dm_hold_A2_otf_redo.out 2>&1 &
sleep 20; HOLD=$(ls -d $ROOT/data/20261202/*_dm_hold | tail -1); say "hold started, $HOLD"; sleep 1180
say "START A2_M6_otf_redo"; timeout -s INT -k 120 1200 $PY otf_grab.py --x 11.769 --source SLS201 --n 500 > log_A2_M6_otf_redo.txt 2>&1; say "END A2_M6_otf_redo exit $?"
touch $HOLD/STOP; for i in $(seq 1 60); do grep -q "STOP file found" $HOLD/run.log 2>/dev/null && break; sleep 1; done; sleep 5; say "hold released ($HOLD)"
say "=== OTF REDO DONE ==="
