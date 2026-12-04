@echo off
rem ONE-TIME setup of the lab PC: creates (or updates) the conda environment.
cd /d "%~dp0"
call "%~dp0_find_conda.bat" || (pause & exit /b 1)
call "%CONDA_ACT%"
call conda env list | findstr /b "relay_align_lab " >nul
if errorlevel 1 (
  call conda env create -f las\config\environment.yml
) else (
  call conda env update -f las\config\environment.yml --prune
)
call conda activate relay_align_lab
python -m pip install -e .
echo.
echo Done. Now double-click run_alignment_guide_SIMULATION.bat to try it without hardware.
pause
