@echo off
rem Puts the normal Town zone (from step 3) back in the game. No rebuild needed.
setlocal
cd /d "%~dp0"
call settings.bat
call "steps\copy_zone.bat" "%PORT%\town\zombie_cod5_prototype.ff" "normal Town"
echo Restart Nacht in Vita3K to see it.
pause
