#!/bin/bash
# 27 Nov 2026 (log 20261127 §2): morning routine with the SLS201 lamp keeping the DM on the Fizeau flat, then two
# dm_diff runs at --rot -3.4 on that flat (A-44: lamp rotation test with the user's SHS mask of 26 Nov).
# The spot-count gate of dm_diff is the median spot count of the routine's reference frames, tolerance 20.
ROOT=/c/Users/labot/git/relay_align; cd $ROOT/data/20261127/registration
E=/c/Users/labot/miniforge3/envs/relay_align_lab; export PATH="$E:$E/Library/mingw-w64/bin:$E/Library/usr/bin:$E/Library/bin:$E/Scripts:$PATH"; export PYTHONPATH=$ROOT
echo "$(date +%T) morning routine SLS201"
timeout 4200 $E/python.exe -u $ROOT/scripts/morning_routine.py --source SLS201 --source-confirmed --wheel 1 \
  --start-exposure-us 230000 --keep-hold --note "27 Nov, SLS201 lamp, user mask (A-44)" > morning_lamp_console.txt 2>&1
echo "$(date +%T) morning routine exit $?"
RUN=$(ls -d $ROOT/data/20261127/*_morning | tail -1)
NS=$($E/python.exe -c "import json,statistics as s;r=json.load(open(r'$RUN/routine.json'));print(int(s.median([x['items']['n_spots'] for x in r['rows'] if x['phase']=='ref'])))")
echo "$(date +%T) reference median spot count $NS"
if [ -z "$NS" ]; then echo "$(date +%T) no reference from the routine: rotation runs skipped"; exit 1; fi
for k in 1 2; do
  HOLD=$(ls -d $ROOT/data/20261127/*_dm_hold | tail -1)
  echo "$(date +%T) run $k on hold $HOLD"
  timeout 1500 $E/python.exe -u dm_diff.py $HOLD 8 --amps 120 --modes 4,5 --source SLS201 --nspots $NS --nspots-tol 20 --rot -3.4 > dm_diff_lamp_run$k.txt 2>&1
  echo "$(date +%T) run $k exit $?"
  sleep 5
done
echo "$(date +%T) chain done"
