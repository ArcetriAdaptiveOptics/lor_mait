@echo off
rem Dummy LOR: PSM (S-330 via AFG1062 + E-504): status | move VA VB | step dA dB | sweep AX V0 V1 N | off (V, 0-10), --frame.
rem Without arguments it runs `status`. Arguments are passed on (e.g. move 5 5 --frame).
rem Output: data\YYYYMMDD\YYYYMMDD_HHMMSS_psm_move\ (run.log, result.json).
cd /d "%~dp0..\..\"
rem python of the conda env lor_mait (environment.yml): Miniforge first (lab PC since 4 Dec 2026), then anaconda3
if not defined LOR_MAIT_PY if exist "%USERPROFILE%\miniforge3\envs\lor_mait\python.exe" set "LOR_MAIT_PY=%USERPROFILE%\miniforge3\envs\lor_mait\python.exe"
if not defined LOR_MAIT_PY set "LOR_MAIT_PY=%USERPROFILE%\anaconda3\envs\lor_mait\python.exe"
if not exist "%LOR_MAIT_PY%" (echo python not found: %LOR_MAIT_PY% & pause & exit /b 1)
for %%P in ("%LOR_MAIT_PY%") do set "PATH=%%~dpP;%%~dpPLibrary\mingw-w64\bin;%%~dpPLibrary\usr\bin;%%~dpPLibrary\bin;%%~dpPScripts;%PATH%"
set "PYTHONPATH=%~dp0..\..\"
if "%~1"=="" ("%LOR_MAIT_PY%" dummy_wfs\scripts\psm_move.py status) else ("%LOR_MAIT_PY%" dummy_wfs\scripts\psm_move.py %*)
pause
