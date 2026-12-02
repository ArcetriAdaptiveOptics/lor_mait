#!/usr/bin/env bash
# 25 Nov 2026 (log 20261125 §4): evening sequence after the F-number run 2, unattended, every step with a timeout,
# one line per step to chain.txt. Order: DM hold of the Fizeau flat -> IDS start + contrast along the stage travel ->
# Alvium spot (wheel 6) -> wait until 15 min after the DM command -> GC1350 cone scan 0-50 mm (wheel 5) -> wheel 1 ->
# DM-SHS rotation check at -3.4 deg with the HeNe (takes over the hold, re-holds the flat at the end).
# The DM is left holding the Fizeau flat (released by hand at the end of the evening).
ROOT=/c/Users/labot/git/relay_align; D=$ROOT/data/20261125; L=$D/final/chain.txt
E=/c/Users/labot/miniforge3/envs/relay_align_lab; export PATH="$E:$E/Library/mingw-w64/bin:$E/Library/usr/bin:$E/Library/bin:$E/Scripts:$PATH"; export PYTHONPATH=$ROOT
PY="$E/python.exe -u"
say() { echo "=== $(date +%T) $*" | tee -a $L; }
cd $ROOT
say "waiting for run 2 to finish"
until grep -q "done, results\|Traceback" $D/p2_defocus/p2_v5_console.txt; do sleep 10; done
sleep 5
say "run 2 finished: $(tail -1 $D/p2_defocus/p2_v5_console.txt | cut -c1-120)"

nohup $PY scripts/dm_hold.py data/20261104/20261104_155713_dm_hold/flatPosition.fits --note "Fizeau flat, evening records 25 Nov" > $D/final/dm_hold_evening.txt 2>&1 &
for i in $(seq 1 30); do grep -q "held" $D/final/dm_hold_evening.txt && break; sleep 1; done
T0=$(date +%s); say "DM hold: $(grep held $D/final/dm_hold_evening.txt | cut -c1-160)"

say "IDS start"
timeout 400 $PY $D/stage_cal/ids_start.py >> $L 2>&1 || say "IDS start failed or timed out"
say "IDS contrast along the travel"
(cd $D/stage_cal && timeout 300 $PY stage_cal.py contrast >> $L 2>&1) || say "contrast mode failed or timed out"

say "Alvium spot, wheel 6"
(cd $D/final && timeout 300 $PY alvium_pos.py 6 20 >> $L 2>&1) || say "alvium_pos failed or timed out"

while [ $(( $(date +%s) - T0 )) -lt 900 ]; do sleep 10; done
say "15 min after the DM command: wheel 5, GC cone scan 0-50 mm"
timeout 60 $PY -m relay_align.lab.fw102c set 5 >> $L 2>&1
(cd $D/final && timeout 1800 $PY fn_scan.py 0 50 1 5 fl_hene_final HeNe >> $L 2>&1) || say "fn_scan failed or timed out"
timeout 60 $PY -m relay_align.lab.fw102c set 1 >> $L 2>&1
say "wheel back to 1"

say "DM-SHS rotation check -3.4 deg, HeNe"
H=$(ls -d $D/*_dm_hold | tail -1)
(cd $D/registration && timeout 900 $PY dm_diff.py ../$(basename $H) 8 --amps 120 --modes 4,5 --source HeNe --nspots 876 --nspots-tol 20 --rot -3.4 > dm_diff_hene_m3p4.txt 2>&1) || say "dm_diff failed or timed out"
tail -3 $D/registration/dm_diff_hene_m3p4.txt >> $L
say "ALL DONE"
