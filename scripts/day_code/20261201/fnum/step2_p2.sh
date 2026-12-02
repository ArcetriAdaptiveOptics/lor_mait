#!/bin/bash
# 1 Dec 2026, plan reports/plans/20261201_fnumber_lamp_fieldlens.md step 2: defocus rate with the SLS201 lamp (v6).
ROOT=/c/Users/labot/git/relay_align; cd $ROOT/data/20261201/fnum
E=/c/Users/labot/miniforge3/envs/relay_align_lab; export PATH="$E:$E/Library/mingw-w64/bin:$E/Library/usr/bin:$E/Library/bin:$E/Scripts:$PATH"; export PYTHONPATH=$ROOT
echo "$(date +%T) p2 v6 SLS201"
timeout -s INT -k 120 9000 $E/python.exe -u p2_run_v6.py --source SLS201 > p2_v6_console.txt 2>&1
echo "$(date +%T) exit $?"
