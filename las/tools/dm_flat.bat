@echo off
rem Load a flat on the ALPAO DM97-25 BAX699 (192.168.34.112) and hold it while the window is open (double-click).
rem Default: the last command held. Optional argument: a .fits / .txt command file.
call "%~dp0_env.bat" || (pause & exit /b 1)
"%RA_PY%" -m relay_align.lab.dm_flat_gui %*
if errorlevel 1 pause
