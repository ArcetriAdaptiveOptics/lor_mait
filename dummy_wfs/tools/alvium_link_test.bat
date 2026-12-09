@echo off
rem Dummy LOR: GigE link test of the REF WFS Alvium (1500-byte vs jumbo packets, 60 frames each; about 40 s).
rem Result in data\YYYYMMDD\YYYYMMDD_HHMMSS_alvium_link\ (run.log, result.json). Close the viewer first.
cd /d "%~dp0..\..\"
rem python of the conda env lor_mait (environment.yml): Miniforge first (lab PC since 4 Dec 2026), then anaconda3
if not defined LOR_MAIT_PY if exist "%USERPROFILE%\miniforge3\envs\lor_mait\python.exe" set "LOR_MAIT_PY=%USERPROFILE%\miniforge3\envs\lor_mait\python.exe"
if not defined LOR_MAIT_PY set "LOR_MAIT_PY=%USERPROFILE%\anaconda3\envs\lor_mait\python.exe"
if not exist "%LOR_MAIT_PY%" (echo python not found: %LOR_MAIT_PY% & pause & exit /b 1)
for %%P in ("%LOR_MAIT_PY%") do set "PATH=%%~dpP;%%~dpPLibrary\mingw-w64\bin;%%~dpPLibrary\usr\bin;%%~dpPLibrary\bin;%%~dpPScripts;%PATH%"
"%LOR_MAIT_PY%" dummy_wfs\scripts\alvium_link_test.py %*
pause
