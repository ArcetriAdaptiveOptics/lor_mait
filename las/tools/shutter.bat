@echo off
rem SH05R/M shutter on the KSC101 (via the EX6002 USB server 192.168.34.115): Open / Close / Read window (double-click).
rem The USB Server utility must have connected the KSC101; close Kinesis first. Darks: use the Dark button in the viewers.
call "%~dp0_env.bat" || (pause & exit /b 1)
"%RA_PY%" -m lor_mait.common.ksc101 gui %*
if errorlevel 1 pause
