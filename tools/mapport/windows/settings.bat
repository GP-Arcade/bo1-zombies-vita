@echo off
rem Town tools settings. Change a line to match your PC, save, then run RUN_ALL.bat or a step in the steps folder.
rem Keep the quotes. Every step reads this file.

rem Where all the exports and builds go
set "PORT=C:\port"
rem Your Black Ops II folder (the one with t6zm.exe)
set "BO2=C:\Program Files (x86)\Steam\steamapps\common\Call of Duty Black Ops II"
rem The untouched Nacht zone (only read, never changed)
set "NACHT_BACKUP=C:\Codex\bo1zombies\zone\BACKUP  Common\zombie_cod5_prototype.ff"
rem Where the built zone is copied for the game (the original stays in the backup folder above)
set "ZONE_DEST=C:\Codex\bo1zombies\zone\Common"
rem The box around Town: X0 Y0 X1 Y1
set "BOX=-4500 -3500 5800 3000"
rem Triangles for all props together (more detail costs Vita speed)
set "PROP_BUDGET=120000"
rem How props collide: box (a box round each one's lowest 96 units), mesh (every triangle: too many for the game) or none
set "PROP_COLLIDE=box"
rem 1 reads the map's textures again even when they're already there (slow); 0 skips them then
set "REDO_TEXTURES=0"
rem 1 also builds the material numbers test zone in step 3 (about a minute more); 0 skips it
set "BUILD_NUMBERS=1"
rem The folder with Vita3K.exe: COLLECT_FOR_CLAUDE.bat takes your new screenshots from its screenshots folder
set "VITA3K_FOLDER="
rem The game's log; left empty, it is looked for two folders above ZONE_DEST (ux0:data\bo1zombies)
set "GAME_LOG="
rem 1 also fixes Nacht's patch zone (zombie_cod5_prototype_patch.ff: the spawn hit and the map's effects); 0 puts the original back
set "PATCH_ZONE=1"
rem 0 takes Nacht's own placed effects (fires, smoke, moon) out of Town; 1 keeps them
set "KEEP_FX=0"
