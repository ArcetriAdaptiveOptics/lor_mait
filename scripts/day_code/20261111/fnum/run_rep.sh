# Repeated lamp cone scans (log 20261111 section 5): SHS pupil frames, 3 scans 12-50 mm, SHS pupil frames. DM held on the SHS flat.
cd /c/Users/labot/git/relay_align
python -m relay_align.lab.shs_golden measure 3 conerim_a --source SLS201; echo "RIM_A exit $?"
cd data/20261111/fnum
for i in 1 2 3; do timeout 1500 python -u fn_scan.py 12 50 1 5 rep$i "SLS201 lamp, wheel 1"; echo "SCAN $i exit $? $(date +%H:%M:%S)"; done
cd /c/Users/labot/git/relay_align
python -m relay_align.lab.shs_golden measure 3 conerim_b --source SLS201; echo "RIM_B exit $?"
echo ALLDONE
