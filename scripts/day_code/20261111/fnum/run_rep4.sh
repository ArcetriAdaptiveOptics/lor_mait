# Checks asked by the second quick review (log 20261111 sections 5-6): (1) the +-480 nm tilt run repeated once
# (run-to-run reproducibility); (2) a second settled cone scan with the Fizeau flat (held 15 min), to see whether
# the F of scan 6 repeats.
cd /c/Users/labot/git/relay_align/data/20261111/a33_tilt
timeout 1500 python -u tilt_test.py run 20 480 9 > run4.txt 2>&1; echo "TILT4 exit $? $(date +%H:%M:%S)"
cp tilt_test.json tilt_test_run4_480nm.json; cp tilt_test.png tilt_test_run4_480nm.png
cd /c/Users/labot/git/relay_align
python scripts/dm_hold.py data/20261104/20261104_155713_dm_hold/flatPosition.fits --note "Fizeau flat held 15 min before cone scan rep7" > data/20261111/fnum/hold_rep7.txt 2>&1 &
sleep 900; echo "HOLD 15 min done $(date +%H:%M:%S)"
timeout 300 python -m relay_align.lab.shs_golden measure 3 conerim_f --source SLS201; echo "RIM_F exit $?"
cd data/20261111/fnum
timeout 1500 python -u fn_scan.py 12 50 1 5 rep7 "SLS201 lamp, wheel 1, Fizeau flat held 16 min (repeat of rep6)"; echo "SCAN 7 exit $? $(date +%H:%M:%S)"
cd /c/Users/labot/git/relay_align
timeout 300 python -m relay_align.lab.shs_golden measure 3 conerim_g --source SLS201; echo "RIM_G exit $?"
touch "$(ls -d data/20261111/*_dm_hold | tail -n 1)/STOP"; wait; echo "HOLD released $(date +%H:%M:%S)"
cd data/20261111/fnum
python fn_scan_fit.py fn_scan_rep7_* > fit_rep7.out 2>&1; echo "FIT exit $?"
timeout 3400 python -u fresnel_fit_dark.py fn_scan_rep7_* halogen free pix > fresnel_rep7.txt 2>&1; echo "FRESNEL exit $?"; tail -n 1 fresnel_rep7.txt
echo ALLDONE
