#!/bin/bash
# 2 Dec 2026: start-of-day morning routine (A-41) with the SLS201 lamp (source confirmed by the user), wheel 1.
ROOT=/c/Users/labot/git/relay_align; cd $ROOT/data/20261202/morning
E=/c/Users/labot/miniforge3/envs/relay_align_lab; export PATH="$E:$E/Library/mingw-w64/bin:$E/Library/usr/bin:$E/Library/bin:$E/Scripts:$PATH"; export PYTHONPATH=$ROOT
echo "$(date +%T) morning routine SLS201"
timeout -s INT -k 120 4200 $E/python.exe -u $ROOT/scripts/morning_routine.py --source SLS201 --source-confirmed --wheel 1 \
  --start-exposure-us 239000 --note "2 Dec, SLS201 lamp, start of day" > morning_console.txt 2>&1
echo "$(date +%T) morning routine exit $?"
