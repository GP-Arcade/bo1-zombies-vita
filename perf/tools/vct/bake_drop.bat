@echo off
rem Drop converted zones (.ff), folders, vitalight masks or scene.bin files on this file to bake them.
rem Settings: bake_settings.ini next to this file (written on the first run). See perf/PATHTRACE.md.
setlocal
where py >nul 2>nul
if %errorlevel%==0 (
  py -3 "%~dp0batch_bake.py" %*
) else (
  python "%~dp0batch_bake.py" %*
)
echo.
pause
