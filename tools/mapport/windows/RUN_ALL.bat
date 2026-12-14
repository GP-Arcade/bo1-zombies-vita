@echo off
rem All of it at once: load TranZit in a SOLO Black Ops 2 Zombies game first, then double-click this.
rem Step 1 needs the game; you can close it when step 1 says so. Check settings.bat once before the first run.
setlocal
cd /d "%~dp0"
call "steps\1_export_from_game.bat" nopause || goto fail
call "steps\2_textures.bat" nopause || goto fail
call "steps\3_build_town.bat" nopause || goto fail
echo.
echo All done.
pause
exit /b 0
:fail
echo.
echo Stopped. Send me what it printed.
pause
exit /b 1
