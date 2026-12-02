# Two more lamp cone scans with the DM settled (30 min after the hold started), then SHS pupil frames (log 20261111 section 5).
cd /c/Users/labot/git/relay_align/data/20261111/fnum
for i in 4 5; do timeout 1500 python -u fn_scan.py 12 50 1 5 rep$i "SLS201 lamp, wheel 1"; echo "SCAN $i exit $? $(date +%H:%M:%S)"; done
cd /c/Users/labot/git/relay_align
python -m relay_align.lab.shs_golden measure 3 conerim_c --source SLS201; echo "RIM_C exit $?"
echo ALLDONE
