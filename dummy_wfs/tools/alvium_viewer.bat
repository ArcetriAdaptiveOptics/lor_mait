@echo off
rem Dummy LOR: live view of the REF WFS Alvium (192.168.35.114, Mono8, jumbo packets) with the crosshair (double-click).
rem Extra options are passed on (e.g. --target 2224 2405 --auto-exposure). Runs in the conda env with VimbaPython:
rem on the lab PC "lor_mait" (environment.yml); set LOR_MAIT_PY to use another python.
cd /d "%~dp0..\..\"
rem python of the conda env lor_mait (environment.yml): Miniforge first (lab PC since 4 Dec 2026), then anaconda3
if not defined LOR_MAIT_PY if exist "%USERPROFILE%\miniforge3\envs\lor_mait\python.exe" set "LOR_MAIT_PY=%USERPROFILE%\miniforge3\envs\lor_mait\python.exe"
if not defined LOR_MAIT_PY set "LOR_MAIT_PY=%USERPROFILE%\anaconda3\envs\lor_mait\python.exe"
if not exist "%LOR_MAIT_PY%" (echo python not found: %LOR_MAIT_PY% & pause & exit /b 1)
for %%P in ("%LOR_MAIT_PY%") do set "PATH=%%~dpP;%%~dpPLibrary\mingw-w64\bin;%%~dpPLibrary\usr\bin;%%~dpPLibrary\bin;%%~dpPScripts;%PATH%"
set "PYTHONPATH=%~dp0..\..\"
"%LOR_MAIT_PY%" dummy_wfs\scripts\alvium_viewer.py --pixel-format Mono8 --exposure-us 4987 %*
if errorlevel 1 pause
