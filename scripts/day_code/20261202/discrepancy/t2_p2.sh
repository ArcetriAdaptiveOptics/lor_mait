#!/bin/bash
# 2 Dec 2026, test T2: 20 min hold of the Fizeau flat (as 1 Dec before the run), then the defocus rate v7 (SHS during the scan).
ROOT=/c/Users/labot/git/relay_align; cd $ROOT/data/20261202/discrepancy
E=/c/Users/labot/miniforge3/envs/relay_align_lab; export PATH="$E:$E/Library/mingw-w64/bin:$E/Library/usr/bin:$E/Library/bin:$E/Scripts:$PATH"; export PYTHONPATH=$ROOT
echo "$(date +%T) dm_hold Fizeau flat"
$E/python.exe -u $ROOT/scripts/dm_hold.py $ROOT/data/20261104/20261104_155713_dm_hold/flatPosition.fits --note "2 Dec T2 pre-hold" > dm_hold_t2.out 2>&1 &
sleep 20; D=$(ls -d $ROOT/data/20261202/*_dm_hold | tail -1); echo "hold folder $D"
sleep 1200; touch $D/STOP; wait; echo "$(date +%T) hold released"; tail -2 dm_hold_t2.out
echo "$(date +%T) p2 v7 SLS201"
timeout -s INT -k 120 9000 $E/python.exe -u p2_run_v7.py --source SLS201 > p2_v7_console.txt 2>&1
echo "$(date +%T) exit $?"
