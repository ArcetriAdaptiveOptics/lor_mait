@echo off
rem SHS frozen configuration (las\config\shs_golden\golden.yaml): apply it to SHSWorks and check it (double-click).
rem SHSWorks must be running with TCP/IP on, not in live mode. Other commands: shs_golden.bat check | measure 20 tag
call "%~dp0_env.bat" || (pause & exit /b 1)
if "%~1"=="" ( "%RA_PY%" -m lor_mait.las.shs_golden apply ) else ( "%RA_PY%" -m lor_mait.las.shs_golden %* )
pause
