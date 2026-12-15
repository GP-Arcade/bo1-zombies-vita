@echo off
rem Step 3: puts the props into Town, builds Town into Nacht's zone, builds the material numbers test zone beside it,
rem writes check_report.txt (spots that may look wrong, with positions) and copies the normal zone where the game reads it.
setlocal
cd /d "%~dp0.."
call settings.bat
if not defined PROP_COLLIDE set "PROP_COLLIDE=box"
if not defined BUILD_NUMBERS set "BUILD_NUMBERS=1"
if not defined PATCH_ZONE set "PATCH_ZONE=1"
set "FXARG="
if "%KEEP_FX%"=="1" set "FXARG=--keep-fx"
echo.
echo === Step 3: build Town ===
if exist TOOLS_VERSION.txt (for /f "usebackq delims=" %%V in ("TOOLS_VERSION.txt") do echo Tools version: %%V)
if not exist "%NACHT_BACKUP%" (echo Can't find the Nacht backup "%NACHT_BACKUP%": set NACHT_BACKUP in settings.bat& goto fail)
echo --- props into the area
py -3 add_props.py "%PORT%\town\area.obj" "%PORT%\props" --budget %PROP_BUDGET% --collide %PROP_COLLIDE% || goto fail
echo --- building the zone
py -3 build_area.py "%NACHT_BACKUP%" "%PORT%\town\area_props.obj" --out "%PORT%\town\zombie_cod5_prototype.ff" --check "%PORT%\town\check_report.txt" %FXARG% || goto fail
if "%BUILD_NUMBERS%"=="1" (
  echo --- building the material numbers test zone
  if not exist "%PORT%\town\numbers\" mkdir "%PORT%\town\numbers"
  py -3 build_area.py "%NACHT_BACKUP%" "%PORT%\town\area_props.obj" --debug-materials --out "%PORT%\town\numbers\zombie_cod5_prototype.ff" --report "%PORT%\town\numbers\material_numbers.txt" %FXARG% || goto fail
)
echo --- looking through Nacht's scripts for what can hurt the player at the start
py -3 script_find.py "%NACHT_BACKUP%" "%PORT%\town\script_report.txt"
echo --- the same script lines out of Nacht's patch zone (the game loads it with the zone)
for %%A in ("%NACHT_BACKUP%") do set "PATCH_SRC=%%~dpAzombie_cod5_prototype_patch.ff"
if not exist "%PATCH_SRC%" if exist "%ZONE_DEST%\zombie_cod5_prototype_patch.ff" if not exist "%PORT%\town\original_patch\zombie_cod5_prototype_patch.ff" (
  if not exist "%PORT%\town\original_patch\" mkdir "%PORT%\town\original_patch"
  copy /y "%ZONE_DEST%\zombie_cod5_prototype_patch.ff" "%PORT%\town\original_patch\" >nul
)
if not exist "%PATCH_SRC%" set "PATCH_SRC=%PORT%\town\original_patch\zombie_cod5_prototype_patch.ff"
if exist "%PATCH_SRC%" if not "%PATCH_ZONE%"=="1" (
  echo PATCH_ZONE is 0 in settings.bat: Nacht's own patch zone goes back unchanged.
  copy /y "%PATCH_SRC%" "%PORT%\town\zombie_cod5_prototype_patch.ff" >nul
  set "PATCH_SRC=-"
)
if exist "%PATCH_SRC%" (
  py -3 patch_scripts.py "%PATCH_SRC%" "%PORT%\town\zombie_cod5_prototype_patch.ff" --report "%PORT%\town\patch_report.txt" %FXARG% || goto fail
  py -3 script_find.py "%PATCH_SRC%" "%PORT%\town\script_report_patch.txt"
) else if not "%PATCH_SRC%"=="-" (
  echo No zombie_cod5_prototype_patch.ff found beside the Nacht backup or in ZONE_DEST: skipped.
)
call "steps\copy_zone.bat" "%PORT%\town\zombie_cod5_prototype.ff" "normal Town" || goto fail
echo.
echo Step 3 done. Start Nacht with FREE ROAM on (froam_zombies 0).
if "%BUILD_NUMBERS%"=="1" echo For the numbers test, double-click USE_NUMBERS_TOWN.bat; USE_NORMAL_TOWN.bat puts the normal Town back.
echo check_report.txt lists spots that may look wrong. When you're done, double-click COLLECT_FOR_CLAUDE.bat.
if /i not "%~1"=="nopause" pause
exit /b 0
:fail
echo.
echo Step 3 STOPPED at the line above. Send me what it printed.
if /i not "%~1"=="nopause" pause
exit /b 1
