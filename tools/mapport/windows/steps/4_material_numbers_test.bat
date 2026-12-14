@echo off
rem Test build: every material shows its number in place of its texture, so a screenshot tells which material a
rem wrong patch is. Uses the area_props.obj that step 3 made. Run step 3 again afterwards for the normal Town.
setlocal
cd /d "%~dp0.."
call settings.bat
echo.
echo === Material numbers test build ===
if not exist "%PORT%\town\area_props.obj" (echo Run step 3 first: "%PORT%\town\area_props.obj" isn't there yet.& goto fail)
if not exist "%NACHT_BACKUP%" (echo Can't find the Nacht backup "%NACHT_BACKUP%": set NACHT_BACKUP in settings.bat& goto fail)
if not exist "%PORT%\town\numbers\" mkdir "%PORT%\town\numbers"
py -3 build_area.py "%NACHT_BACKUP%" "%PORT%\town\area_props.obj" --debug-materials --out "%PORT%\town\numbers\zombie_cod5_prototype.ff" --report "%PORT%\town\numbers\material_numbers.txt" || goto fail
if not exist "%ZONE_DEST%\" (
  echo The game's zone folder "%ZONE_DEST%" isn't there, so the test zone stays in %PORT%\town\numbers.
  goto done
)
for %%A in ("%NACHT_BACKUP%") do for %%B in ("%ZONE_DEST%\zombie_cod5_prototype.ff") do if /i "%%~fA"=="%%~fB" (
  echo ZONE_DEST is the backup folder: not copied, so the original stays safe. Set ZONE_DEST in settings.bat.
  goto done
)
copy /y "%PORT%\town\numbers\zombie_cod5_prototype.ff" "%ZONE_DEST%\zombie_cod5_prototype.ff" >nul || goto fail
echo --- copied the test zone to %ZONE_DEST%
:done
echo.
echo Done. In the game every surface shows a number; %PORT%\town\numbers\material_numbers.txt says which material
echo each number is (#N). Take screenshots of the wrong patches, then run step 3 again for the normal Town.
if /i not "%~1"=="nopause" pause
exit /b 0
:fail
echo.
echo STOPPED at the line above. Send me what it printed.
if /i not "%~1"=="nopause" pause
exit /b 1
