@echo off
rem Step 2: reads the textures of the map, the props and the guns from the game's .ipak files (the game needn't run).
setlocal
cd /d "%~dp0.."
call settings.bat
echo.
echo === Step 2: textures ===
if exist TOOLS_VERSION.txt (for /f "usebackq delims=" %%V in ("TOOLS_VERSION.txt") do echo Tools version: %%V)
if not exist "%BO2%\zone\all" (echo Can't find "%BO2%\zone\all": set BO2 in settings.bat& goto fail)
if "%REDO_TEXTURES%"=="0" if exist "%PORT%\export\textures_report.txt" (
  echo --- map: already done, skipped ^(set REDO_TEXTURES=1 in settings.bat to read them again^)
) else (
  echo --- map ^(this one takes a while^)
  py -3 t6_textures.py "%PORT%\export\zm_transit_images.txt" "%BO2%\zone\all" "%PORT%\export" || goto fail
)
if not "%REDO_TEXTURES%"=="0" (
  echo --- map ^(this one takes a while^)
  py -3 t6_textures.py "%PORT%\export\zm_transit_images.txt" "%BO2%\zone\all" "%PORT%\export" || goto fail
)
echo --- props
py -3 t6_textures.py "%PORT%\props\props_images.txt" "%BO2%\zone\all" "%PORT%\props" || goto fail
if exist "%PORT%\guns\guns_images.txt" (
  echo --- guns
  py -3 t6_textures.py "%PORT%\guns\guns_images.txt" "%BO2%\zone\all" "%PORT%\guns" || goto fail
)
echo.
echo Step 2 done.
if /i not "%~1"=="nopause" pause
exit /b 0
:fail
echo.
echo Step 2 STOPPED at the line above. Send me what it printed.
if /i not "%~1"=="nopause" pause
exit /b 1
