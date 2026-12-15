@echo off
rem Step 1: with TranZit loaded in a SOLO Black Ops 2 Zombies game, exports the map, cuts Town out, exports Town's
rem props and your guns (my_guns.txt). Writes into %PORT%\export, %PORT%\town, %PORT%\props and %PORT%\guns.
setlocal
cd /d "%~dp0.."
call settings.bat
echo.
echo === Step 1: export from Black Ops 2 (TranZit must be loaded in a solo game) ===
echo Stand in Town in the game first (start Town survival, or ride the bus there): the game only keeps the
echo models near you in memory, so props far away come out as black stand-in boxes.
if exist TOOLS_VERSION.txt (for /f "usebackq delims=" %%V in ("TOOLS_VERSION.txt") do echo Tools version: %%V)
py -3 -c "import numpy, PIL" 2>nul || (echo Python needs numpy and Pillow: py -3 -m pip install numpy pillow& goto fail)
py -3 t6_export.py check || goto fail
echo --- map
py -3 t6_export.py map "%PORT%\export" || goto fail
echo --- cutting Town out
py -3 cut_area.py crop "%PORT%\export\zm_transit.obj" "%PORT%\town" --box %BOX% --models "%PORT%\export\zm_transit.map" || goto fail
echo --- props in the cut
py -3 t6_export.py props "%PORT%\props" --models "%PORT%\town\area_models.txt" || goto fail
echo --- guns from my_guns.txt
py -3 t6_export.py guns "%PORT%\guns" --from my_guns.txt || goto fail
echo.
echo Step 1 done. You can close Black Ops 2 now.
if /i not "%~1"=="nopause" pause
exit /b 0
:fail
echo.
echo Step 1 STOPPED at the line above. Send me what it printed.
if /i not "%~1"=="nopause" pause
exit /b 1
