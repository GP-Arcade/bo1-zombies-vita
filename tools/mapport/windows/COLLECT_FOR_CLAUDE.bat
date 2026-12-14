@echo off
rem Puts every report, the game's log and your new Vita3K screenshots into one zip for Claude.
rem Only small text reports and your screenshots go in: no game files.
setlocal
cd /d "%~dp0"
call settings.bat
powershell -NoProfile -ExecutionPolicy Bypass -File "steps\collect.ps1"
if errorlevel 1 (echo.& echo Collecting STOPPED. Send me what it printed.)
pause
