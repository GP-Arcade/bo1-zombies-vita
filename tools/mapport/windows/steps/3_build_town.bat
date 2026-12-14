@echo off
rem Step 3: puts the props into Town, builds Town into Nacht's zone and copies the new zone where the game reads it.
setlocal
cd /d "%~dp0.."
call settings.bat
if not defined PROP_COLLIDE set "PROP_COLLIDE=box"
echo.
echo === Step 3: build Town ===
if not exist "%NACHT_BACKUP%" (echo Can't find the Nacht backup "%NACHT_BACKUP%": set NACHT_BACKUP in settings.bat& goto fail)
echo --- props into the area
py -3 add_props.py "%PORT%\town\area.obj" "%PORT%\props" --budget %PROP_BUDGET% --collide %PROP_COLLIDE% || goto fail
echo --- building the zone
py -3 build_area.py "%NACHT_BACKUP%" "%PORT%\town\area_props.obj" --out "%PORT%\town\zombie_cod5_prototype.ff" || goto fail
if not exist "%ZONE_DEST%\" (
  echo The game's zone folder "%ZONE_DEST%" isn't there, so the new zone stays in %PORT%\town. Set ZONE_DEST in settings.bat.
  goto done
)
for %%A in ("%NACHT_BACKUP%") do for %%B in ("%ZONE_DEST%\zombie_cod5_prototype.ff") do if /i "%%~fA"=="%%~fB" (
  echo ZONE_DEST is the backup folder: not copied, so the original stays safe. Set ZONE_DEST in settings.bat.
  goto done
)
copy /y "%PORT%\town\zombie_cod5_prototype.ff" "%ZONE_DEST%\zombie_cod5_prototype.ff" >nul || goto fail
echo --- copied the new zone to %ZONE_DEST%
:done
echo.
echo Step 3 done. Start Nacht with FREE ROAM on (froam_zombies 0). Reports: %PORT%\town\props_report.txt and area_report.txt
if /i not "%~1"=="nopause" pause
exit /b 0
:fail
echo.
echo Step 3 STOPPED at the line above. Send me what it printed.
if /i not "%~1"=="nopause" pause
exit /b 1
