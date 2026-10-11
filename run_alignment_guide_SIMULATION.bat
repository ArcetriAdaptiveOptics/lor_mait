@echo off
rem Starts the guided alignment on the SIMULATED bench (training, no hardware).
cd /d "%~dp0"
call "%~dp0_find_conda.bat" || (pause & exit /b 1)
call "%CONDA_ACT%" relay_align_lab || (echo Run setup_lab_env.bat first. & pause & exit /b 1)
set "PYTHONPATH=%~dp0"
python -m relay_align.lab.app --simulate %*
if errorlevel 1 pause
