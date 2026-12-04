@echo off
rem Dummy LOR: alignment loops on the REF WFS: pupil (PSM, pupil on a lenslet corner) | focus [--z4 NM] (FCO) | both.
rem Without arguments it runs `both`. Arguments are passed on (e.g. pupil --save-setup centred).
rem Output: data\YYYYMMDD\YYYYMMDD_HHMMSS_align_loops\ (run.log, result.json, frame_start.fits, frame_end.fits).
cd /d "%~dp0..\..\"
rem python of the conda env lor_mait (environment.yml): Miniforge first (lab PC since 4 Dec 2026), then anaconda3
if not defined LOR_MAIT_PY if exist "%USERPROFILE%\miniforge3\envs\lor_mait\python.exe" set "LOR_MAIT_PY=%USERPROFILE%\miniforge3\envs\lor_mait\python.exe"
if not defined LOR_MAIT_PY set "LOR_MAIT_PY=%USERPROFILE%\anaconda3\envs\lor_mait\python.exe"
if not exist "%LOR_MAIT_PY%" (echo python not found: %LOR_MAIT_PY% & pause & exit /b 1)
for %%P in ("%LOR_MAIT_PY%") do set "PATH=%%~dpP;%%~dpPLibrary\mingw-w64\bin;%%~dpPLibrary\usr\bin;%%~dpPLibrary\bin;%%~dpPScripts;%PATH%"
set "PYTHONPATH=%~dp0..\..\"
if "%~1"=="" ("%LOR_MAIT_PY%" dummy_wfs\scripts\align_loops.py both) else ("%LOR_MAIT_PY%" dummy_wfs\scripts\align_loops.py %*)
pause
