@echo off
rem Exports the guns in my_guns.txt from Black Ops 2 (TranZit loaded, solo game) into C:\port\guns
cd /d "%~dp0"
py -3 t6_export.py guns C:\port\guns --from my_guns.txt
pause
