@echo off
rem Sets CONDA_ACT to conda's activate.bat (used by the other .bat files).
set "CONDA_ACT="
for %%D in ("%USERPROFILE%\miniforge3" "%USERPROFILE%\anaconda3" "%USERPROFILE%\miniconda3" "C:\ProgramData\miniforge3" "C:\ProgramData\anaconda3" "C:\ProgramData\miniconda3") do (
  if exist "%%~D\Scripts\activate.bat" if not defined CONDA_ACT set "CONDA_ACT=%%~D\Scripts\activate.bat"
)
if not defined CONDA_ACT (
  echo Conda was not found. Install Miniforge from https://github.com/conda-forge/miniforge and retry.
  exit /b 1
)
exit /b 0
