@echo off
rem Dummy LOR: live view of the REF WFS Alvium (192.168.35.114, Mono8, jumbo packets) with the crosshair (double-click).
rem Extra options are passed on (e.g. --target 2224 2405 --auto-exposure). Runs in the conda env with VimbaPython:
rem on the lab PC "bronte"; set LOR_MAIT_PY to use another python.
cd /d "%~dp0..\..\"
if not defined LOR_MAIT_PY set "LOR_MAIT_PY=%USERPROFILE%\anaconda3\envs\bronte\python.exe"
if not exist "%LOR_MAIT_PY%" (echo python not found: %LOR_MAIT_PY% & pause & exit /b 1)
set "PYTHONPATH=%~dp0..\..\"
"%LOR_MAIT_PY%" dummy_wfs\scripts\alvium_viewer.py --pixel-format Mono8 --exposure-us 4987 %*
if errorlevel 1 pause
