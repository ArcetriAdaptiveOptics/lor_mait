@echo off
rem Shared setup of the las\tools\*.bat launchers: relay_align_lab env, PYTHONPATH = repo root, cwd = repo root
rem (repo root = two levels up since the move to lor_mait, 4 Dec 2026).
cd /d "%~dp0..\.."
call "%~dp0..\..\_find_conda.bat" || exit /b 1
call "%CONDA_ACT%" "%RA_ENV%" || (echo Run setup_lab_env.bat first. & exit /b 1)
set "PYTHONPATH=%~dp0..\.."
if exist "%RA_ENV%\python.exe" set "PATH=%RA_ENV%;%RA_ENV%\Library\mingw-w64\bin;%RA_ENV%\Library\usr\bin;%RA_ENV%\Library\bin;%RA_ENV%\Scripts;%PATH%"
exit /b 0
