@echo off
rem UVC webcam (Sony IMX415, no lens) live view for diagnostics: spot position, size, peak, snapshot (double-click).
rem Runs in the 'plico' env (it has OpenCV; relay_align_lab has not). Diagnostics only: 8 bit, in-camera processing.
cd /d "%~dp0..\.."
set "PLICO_PY=%USERPROFILE%\miniconda3\envs\plico\python.exe"
if not exist "%PLICO_PY%" (echo plico env not found: %PLICO_PY% & pause & exit /b 1)
set "PYTHONPATH=%~dp0..\.."
"%PLICO_PY%" -m lor_mait.las.uvc_viewer %*
if errorlevel 1 pause
