@echo off
rem Sets CONDA_ACT to conda's activate.bat and RA_ENV to the relay_align_lab env (full path when found:
rem activating by name fails when another conda base is already active).
set "CONDA_ACT="
for %%D in ("%USERPROFILE%\miniforge3" "%USERPROFILE%\anaconda3" "%USERPROFILE%\miniconda3" "C:\ProgramData\miniforge3" "C:\ProgramData\anaconda3" "C:\ProgramData\miniconda3") do (
  if exist "%%~D\Scripts\activate.bat" if not defined CONDA_ACT set "CONDA_ACT=%%~D\Scripts\activate.bat"
)
if not defined CONDA_ACT (
  echo Conda was not found. Install Miniforge from https://github.com/conda-forge/miniforge and retry.
  exit /b 1
)
for %%A in ("%CONDA_ACT%") do set "RA_ENV=%%~dpA..\envs\relay_align_lab"
if not exist "%RA_ENV%\python.exe" set "RA_ENV=relay_align_lab"
rem RA_PY = the env python called by full path (activation can silently leave another python first on PATH)
set "RA_PY=python"
if exist "%RA_ENV%\python.exe" set "RA_PY=%RA_ENV%\python.exe"
exit /b 0
