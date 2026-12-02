#!/bin/bash
# 1 Dec 2026, plan reports/plans/20261201_fnumber_lamp_fieldlens.md step 1: SHS rim frames with the SLS201 lamp, DM on the
# Fizeau flat since 14:07:02 (dm_hold 20261201_140702); waits until 14:27:30 (20 min settling).
ROOT=/c/Users/labot/git/relay_align; cd $ROOT/data/20261201/fnum
E=/c/Users/labot/miniforge3/envs/relay_align_lab; export PATH="$E:$E/Library/mingw-w64/bin:$E/Library/usr/bin:$E/Library/bin:$E/Scripts:$PATH"; export PYTHONPATH=$ROOT
until [ "$(date +%H%M%S)" \> "142730" ]; do sleep 10; done
echo "$(date +%T) apply"
timeout 300 $E/python.exe -u -m relay_align.lab.shs_golden apply --source SLS201 --exposure-us 239000
echo "$(date +%T) measure"
timeout 600 $E/python.exe -u -m relay_align.lab.shs_golden measure 8 p2rim --source SLS201
echo "$(date +%T) exit $?"
