#!/bin/bash
# 26 Nov 2026 (log 20261126 §4-5): wheel 2 vs 1 on the SHS, then one dm_diff run at --rot -3.4 with the HeNe, on the DM
# hold of the Fizeau flat held since 11:22 (settled), same SHS mask as the lamp runs of 11:08 / 11:15.
ROOT=/c/Users/labot/git/relay_align; D=$ROOT/data/20261126
E=/c/Users/labot/miniforge3/envs/relay_align_lab; export PATH="$E:$E/Library/mingw-w64/bin:$E/Library/usr/bin:$E/Library/bin:$E/Scripts:$PATH"; export PYTHONPATH=$ROOT
cd $D/wheel; echo "$(date +%T) wheel test"; timeout 900 $E/python.exe -u wheel_ratio.py 10 > wheel_ratio_console.txt 2>&1; echo "$(date +%T) wheel exit $?"
cd $D/registration; HOLD=$(ls -d $D/*_dm_hold | tail -1); echo "$(date +%T) dm_diff HeNe on $HOLD"
timeout 1500 $E/python.exe -u dm_diff.py $HOLD 8 --amps 120 --modes 4,5 --source HeNe --nspots 876 --nspots-tol 20 --rot -3.4 > dm_diff_hene_run.txt 2>&1
echo "$(date +%T) dm_diff exit $?"; echo "$(date +%T) chain done"
