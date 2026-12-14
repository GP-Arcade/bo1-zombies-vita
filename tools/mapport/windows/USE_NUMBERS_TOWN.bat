@echo off
rem Puts the material numbers test zone in the game: every surface shows its material's number (#N in
rem %PORT%\town\numbers\material_numbers.txt and check_report.txt). Step 3 builds it. No rebuild needed.
setlocal
cd /d "%~dp0"
call settings.bat
call "steps\copy_zone.bat" "%PORT%\town\numbers\zombie_cod5_prototype.ff" "material numbers test"
echo Restart Nacht in Vita3K to see it. USE_NORMAL_TOWN.bat puts the normal Town back.
pause
