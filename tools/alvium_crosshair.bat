@echo off
rem Alvium (camera 1, 192.168.35.114) live view with the saved crosshairs (lab\cam1_crosshairs.yaml) (double-click).
call "%~dp0_env.bat" || (pause & exit /b 1)
"%RA_PY%" -m relay_align.lab.cam_viewer %*
if errorlevel 1 pause
