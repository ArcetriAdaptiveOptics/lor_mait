#!/bin/bash
E=/c/Users/labot/miniforge3/envs/relay_align_lab; export PATH="$E:$E/Library/mingw-w64/bin:$E/Library/usr/bin:$E/Library/bin:$E/Scripts:$PATH"; export PYTHONPATH=/c/Users/labot/git/relay_align
cd /c/Users/labot/git/relay_align/data/20261201/fnum
for s in fn_scan_fl_lamp_rep1_154435 fn_scan_fl_lamp_rep2_155441; do
  $E/python.exe fn_scan_fit.py $s/fn_scan.json > edgefit_$s.out 2>&1 || $E/python.exe fn_scan_fit.py $s > edgefit_$s.out 2>&1
  $E/python.exe fresnel_fit_dark.py $s halogen free pix > fresnel_$s.txt 2>&1
  $E/python.exe fresnel_fit_dark.py $s halogen free pix 18:50 > fresnel_${s}_x18-50.txt 2>&1
done
echo fits done
