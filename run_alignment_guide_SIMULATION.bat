@echo off
rem Starts the guided alignment on the SIMULATED bench (training, no hardware).
cd /d "%~dp0"
call "%~dp0_find_conda.bat" || (pause & exit /b 1)
call "%CONDA_ACT%" "%RA_ENV%" || (echo Run setup_lab_env.bat first. & pause & exit /b 1)
set "PYTHONPATH=%~dp0"
if exist "%RA_ENV%\python.exe" set "PATH=%RA_ENV%;%RA_ENV%\Library\mingw-w64\bin;%RA_ENV%\Library\usr\bin;%RA_ENV%\Library\bin;%RA_ENV%\Scripts;%PATH%"
"%RA_PY%" -m relay_align.lab.app --simulate %*
if errorlevel 1 pause
