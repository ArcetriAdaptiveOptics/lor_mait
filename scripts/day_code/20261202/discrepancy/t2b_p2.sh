#!/bin/bash
# 2 Dec 2026, test T2 second start: the first (t2_p2.sh) stopped at 12:21 because the K-Cubes dropped off the EX6002
# USB server. Fizeau flat held since 12:21:58 (20261202_122158_dm_hold, 20 min as on 1 Dec); release it, then v7.
ROOT=/c/Users/labot/git/relay_align; cd $ROOT/data/20261202/discrepancy
E=/c/Users/labot/miniforge3/envs/relay_align_lab; export PATH="$E:$E/Library/mingw-w64/bin:$E/Library/usr/bin:$E/Library/bin:$E/Scripts:$PATH"; export PYTHONPATH=$ROOT
D=$ROOT/data/20261202/20261202_122158_dm_hold
touch $D/STOP; echo "$(date +%T) STOP in $D"
for i in $(seq 1 30); do tasklist | grep -q " 14716 " || break; sleep 1; done
tasklist | grep -q " 14716 " && { echo "$(date +%T) dm_hold still running, abort"; exit 2; }
echo "$(date +%T) hold released"; tail -2 dm_hold_t2b.out
echo "$(date +%T) p2 v7 SLS201"
timeout -s INT -k 120 9000 $E/python.exe -u p2_run_v7.py --source SLS201 > p2_v7b_console.txt 2>&1
echo "$(date +%T) exit $?"
