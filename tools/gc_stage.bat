@echo off
rem GC1350 (192.168.34.111) live view, pupil or focal-spot analysis, with the MTS50 stage controls (double-click).
rem The stage is not moved at start; close Kinesis first. Extra options are passed on (e.g. --x 45 --spot).
call "%~dp0_env.bat" || (pause & exit /b 1)
"%RA_PY%" -m relay_align.lab.gc_pupil_viewer --x -1 %*
if errorlevel 1 pause
