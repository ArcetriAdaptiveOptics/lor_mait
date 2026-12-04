@echo off
rem Dummy LOR: morning routine (double-click). FCO homing, PSM stretch, board setup (default), loop calibrations,
rem alignment loops (--align, since 4 Dec 2026 16:15: the setup voltages alone leave the pupil 0.06 lenslet off).
rem Extra options are passed on (e.g. --setup last, --stretch-cycles 5, --no-camera, --simulate, --note "text").
rem Output: data\YYYYMMDD\YYYYMMDD_HHMMSS_dummy_morning\ (run.log, routine.json, ref_wfs_frame.fits).
cd /d "%~dp0..\..\"
rem python of the conda env lor_mait (environment.yml): Miniforge first (lab PC since 4 Dec 2026), then anaconda3
if not defined LOR_MAIT_PY if exist "%USERPROFILE%\miniforge3\envs\lor_mait\python.exe" set "LOR_MAIT_PY=%USERPROFILE%\miniforge3\envs\lor_mait\python.exe"
if not defined LOR_MAIT_PY set "LOR_MAIT_PY=%USERPROFILE%\anaconda3\envs\lor_mait\python.exe"
if not exist "%LOR_MAIT_PY%" (echo python not found: %LOR_MAIT_PY% & pause & exit /b 1)
for %%P in ("%LOR_MAIT_PY%") do set "PATH=%%~dpP;%%~dpPLibrary\mingw-w64\bin;%%~dpPLibrary\usr\bin;%%~dpPLibrary\bin;%%~dpPScripts;%PATH%"
set "PYTHONPATH=%~dp0..\..\"
"%LOR_MAIT_PY%" dummy_wfs\scripts\morning_routine.py --align %*
pause
