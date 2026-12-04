@echo off
rem Dummy LOR: GigE link test of the REF WFS Alvium (1500-byte vs jumbo packets, 60 frames each; about 40 s).
rem Result in data\YYYYMMDD\YYYYMMDD_HHMMSS_alvium_link\ (run.log, result.json). Close the viewer first.
cd /d "%~dp0..\..\"
if not defined LOR_MAIT_PY set "LOR_MAIT_PY=%USERPROFILE%\anaconda3\envs\bronte\python.exe"
if not exist "%LOR_MAIT_PY%" (echo python not found: %LOR_MAIT_PY% & pause & exit /b 1)
"%LOR_MAIT_PY%" dummy_wfs\scripts\alvium_link_test.py %*
pause
