# Check asked by the quick review (log 20261111 section 5): one lamp cone scan with the DM state of 6 Nov (Fizeau flat)
# held for 15 min before the scan, same lamp path as scans 1-5. Then the tilt test of section 6 repeated with 60 s settling.
cd /c/Users/labot/git/relay_align
python scripts/dm_hold.py data/20261104/20261104_155713_dm_hold/flatPosition.fits --note "Fizeau flat held 15 min before cone scan rep6" > data/20261111/fnum/hold_rep6.txt 2>&1 &
sleep 900; echo "HOLD 15 min done $(date +%H:%M:%S)"
timeout 300 python -m relay_align.lab.shs_golden measure 3 conerim_d --source SLS201; echo "RIM_D exit $?"
cd data/20261111/fnum
timeout 1500 python -u fn_scan.py 12 50 1 5 rep6 "SLS201 lamp, wheel 1, Fizeau flat held 16 min"; echo "SCAN 6 exit $? $(date +%H:%M:%S)"
cd /c/Users/labot/git/relay_align
timeout 300 python -m relay_align.lab.shs_golden measure 3 conerim_e --source SLS201; echo "RIM_E exit $?"
touch "$(ls -d data/20261111/*_dm_hold | tail -n 1)/STOP"; wait; echo "HOLD released $(date +%H:%M:%S)"
cd data/20261111/a33_tilt
timeout 1500 python -u tilt_test.py run 60; echo "TILT exit $? $(date +%H:%M:%S)"
cd ../fnum
python fn_scan_fit.py fn_scan_rep6_* > fit_rep6.out 2>&1; echo "FIT exit $?"
timeout 3400 python -u fresnel_fit_dark.py fn_scan_rep6_* halogen free pix > fresnel_rep6.txt 2>&1; echo "FRESNEL exit $?"; tail -n 1 fresnel_rep6.txt
echo ALLDONE
