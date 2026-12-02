#!/bin/bash
# 26 Nov 2026 (log 20261126 §3): two dm_diff runs at --rot -3.4 with the lamp, after 20 min of DM settling on the Fizeau flat.
ROOT=/c/Users/labot/git/relay_align; cd $ROOT/data/20261126/registration
E=/c/Users/labot/miniforge3/envs/relay_align_lab; export PATH="$E:$E/Library/mingw-w64/bin:$E/Library/usr/bin:$E/Library/bin:$E/Scripts:$PATH"; export PYTHONPATH=$ROOT
sleep $1
for k in 1 2; do
  HOLD=$(ls -d $ROOT/data/20261126/*_dm_hold | tail -1)
  echo "$(date +%T) run $k on hold $HOLD"
  timeout 1500 $E/python.exe -u dm_diff.py $HOLD 8 --amps 120 --modes 4,5 --source SLS201 --nspots 880 --nspots-tol 20 --rot -3.4 > dm_diff_lamp_run$k.txt 2>&1
  echo "$(date +%T) run $k exit $?"
  sleep 5
done
echo "$(date +%T) chain done"
