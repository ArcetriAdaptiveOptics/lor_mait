@echo off
rem Bench mains (Meross MSS210 smart plug, via the Meross cloud): bench_power.bat status | on | off
rem OFF only at the end of the work: the DM cannot be switched on again until the user is on site. The MSS425E is never touched.
rem "off" asks for the confirmation text and refuses while a program holds the DM (release dm_hold first).
call "%~dp0_env.bat" || (pause & exit /b 1)
if /i not "%1"=="off" goto other
set /p ANS=Type SPEGNI BANCO to switch the bench off: 
"%RA_PY%" -m relay_align.lab.meross_plug off --confirm "%ANS%"
goto end
:other
"%RA_PY%" -m relay_align.lab.meross_plug %*
:end
pause
