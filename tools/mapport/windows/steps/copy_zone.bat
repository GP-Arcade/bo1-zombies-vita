@echo off
rem Copies a built zone (%1) where the game reads it (ZONE_DEST in settings.bat). Never over the Nacht backup.
rem Called by step 3 and by USE_NORMAL_TOWN.bat / USE_NUMBERS_TOWN.bat; settings.bat is already read.
if not exist "%~1" (echo Not built yet: "%~1". Run step 3 first.& exit /b 1)
if not exist "%ZONE_DEST%\" (
  echo The game's zone folder "%ZONE_DEST%" isn't there, so nothing was copied. Set ZONE_DEST in settings.bat.
  exit /b 1
)
for %%A in ("%NACHT_BACKUP%") do for %%B in ("%ZONE_DEST%\zombie_cod5_prototype.ff") do if /i "%%~fA"=="%%~fB" (
  echo ZONE_DEST is the backup folder: not copied, so the original stays safe. Set ZONE_DEST in settings.bat.
  exit /b 1
)
for %%A in ("%~1") do for %%B in ("%ZONE_DEST%\zombie_cod5_prototype.ff") do if /i "%%~fA"=="%%~fB" (
  echo ZONE_DEST is the build folder itself, not the game's zone folder: set ZONE_DEST in settings.bat to the folder where the game's own zombie_cod5_prototype.ff is.
  exit /b 1
)
copy /y "%~1" "%ZONE_DEST%\zombie_cod5_prototype.ff" >nul || (
  echo Couldn't copy the zone into "%ZONE_DEST%": the file is in use. Close Vita3K, then double-click USE_NORMAL_TOWN.bat.
  exit /b 1
)
if exist "%PORT%\town\zombie_cod5_prototype_patch.ff" (
  copy /y "%PORT%\town\zombie_cod5_prototype_patch.ff" "%ZONE_DEST%\zombie_cod5_prototype_patch.ff" >nul || (
    echo Couldn't copy the patch zone into "%ZONE_DEST%": the file is in use. Close Vita3K, then double-click USE_NORMAL_TOWN.bat.
    exit /b 1
  )
  echo --- the game now has Town's patch zone too
)
echo --- the game now has the %~2 zone (%ZONE_DEST%\zombie_cod5_prototype.ff)
exit /b 0
