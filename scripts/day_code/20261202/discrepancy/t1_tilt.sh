#!/bin/bash
# 2 Dec 2026, test T1 (plan reports/plans/20261202_fnumber_discrepancy.md). Usage: bash t1_tilt.sh [extra args for tilt_cal.py]
ROOT=/c/Users/labot/git/relay_align; cd $ROOT/data/20261202/discrepancy
E=/c/Users/labot/miniforge3/envs/relay_align_lab; export PATH="$E:$E/Library/mingw-w64/bin:$E/Library/usr/bin:$E/Library/bin:$E/Scripts:$PATH"; export PYTHONPATH=$ROOT
echo "$(date +%T) tilt_cal $*"
timeout -s INT -k 120 4800 $E/python.exe -u tilt_cal.py "$@"
echo "$(date +%T) tilt_cal exit $?"
