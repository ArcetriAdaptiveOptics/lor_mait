#!/bin/bash
# 3 Dec 2026, F-number campaign run B1 step 1 (HeNe; user, 13:05: "ho fatto swap hene, partiamo con b"). Bench plug on 13:06.
# Snapshot (--no-cam: cam1 is the Alvium of the lor bench), morning routine HeNe, wheel 1, start exposure 25 ms
# (plan §11.2: 21-30 ms expected), hold kept for the next steps (run_B.sh).
ROOT=/c/Users/labot/git/relay_align; C=$ROOT/data/20261203/fn_campaign; cd $C
E=/c/Users/labot/miniforge3/envs/relay_align_lab; export PATH="$E:$E/Library/mingw-w64/bin:$E/Library/usr/bin:$E/Library/bin:$E/Scripts:$PATH"; export PYTHONPATH=$ROOT
PY="$E/python.exe -u"; say() { echo "$(date +%T) $*"; }
for i in $(seq 1 10); do
  out=$($PY -c "from relay_align.lab.ksc101 import list_kinesis; print(list_kinesis())" 2>&1)
  echo "$out" | grep -q 68800503 && echo "$out" | grep -q 27005591 && { say "K-Cubes ok"; break; }; say "K-Cubes not yet ($out)"; sleep 30
done
say "START B1_snapshot"; $PY $ROOT/scripts/bench_snapshot.py --no-cam --label campaign_B_start > log_B1_snapshot.txt 2>&1; say "END B1_snapshot exit $?"
say "START B1_morning"; $PY $ROOT/scripts/morning_routine.py --source HeNe --source-confirmed --wheel 1 --start-exposure-us 25000 --keep-hold \
  --note "3 Dec 13h, F-number campaign run B, HeNe (swap by the user this morning)" > log_B1_morning.txt 2>&1; say "END B1_morning exit $?"
tail -3 log_B1_morning.txt
