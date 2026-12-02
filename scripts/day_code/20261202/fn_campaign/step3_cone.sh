#!/bin/bash
# 1 Dec 2026, plan reports/plans/20261201_fnumber_lamp_fieldlens.md step 3: two cone scans 12-50 mm (far branch, as 11 Nov),
# SLS201 lamp, wheel 1, DM Fizeau flat held since 15:29:24 (dm_hold 20261201_152924); first scan from 15:44:30 (15 min rule).
ROOT=/c/Users/labot/git/relay_align; cd $ROOT/data/20261201/fnum
E=/c/Users/labot/miniforge3/envs/relay_align_lab; export PATH="$E:$E/Library/mingw-w64/bin:$E/Library/usr/bin:$E/Library/bin:$E/Scripts:$PATH"; export PYTHONPATH=$ROOT
until [ "$(date +%H%M%S)" \> "154430" ]; do sleep 10; done
for r in 1 2; do
  echo "$(date +%T) cone scan $r"
  timeout -s INT -k 60 1800 $E/python.exe -u fn_scan.py 12 50 1 5 fl_lamp_rep$r SLS201 > cone_rep${r}_console.txt 2>&1
  echo "$(date +%T) cone scan $r exit $?"
done
