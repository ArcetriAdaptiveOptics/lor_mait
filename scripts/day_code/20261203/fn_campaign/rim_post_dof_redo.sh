#!/bin/bash
# 3 Dec 2026: the post-DOF rim (B2_M1_pupil_post_dof, 18:13) ran with the filter wheel still at 6 (sequence bug in
# run_B.sh: no wheel 1 between dof_grab and the rim) and SHSWorks timed out. Redo it at wheel 1 during the
# 20 min DM hold before M3 run 2 (DM on the Fizeau flat throughout), and check that SHSWorks answers again.
ROOT=/c/Users/labot/git/relay_align; E=/c/Users/labot/miniforge3/envs/relay_align_lab
export PATH="$E:$E/Library/mingw-w64/bin:$E/Library/usr/bin:$E/Library/bin:$E/Scripts:$PATH" PYTHONPATH=$ROOT
cd $ROOT/data/20261203/fn_campaign
until grep -q "END B2_wheel1 " run_B_launcher.out; do sleep 5; done
grep "END B2_wheel1 " run_B_launcher.out
sleep 40   # let the sequence start its hold
echo "$(date +%T) rim redo at wheel 1"
timeout 600 $E/python.exe -u -m relay_align.lab.shs_golden measure 20 fnc_B2_rim_post_dof_redo --source HeNe
echo "$(date +%T) exit $?"
