# Town tools

Everything needed for the TranZit (Town) step, in one folder. Nothing else from the repo is needed, and no Mod Tools.
Unzip it anywhere, for example `C:\port\town-tools`, open a Command Prompt there (`cd C:\port\town-tools`) and run the
commands below from that folder.

You need Python 3.8 or newer. `cut_area.py` also needs numpy and Pillow: `py -3 -m pip install numpy pillow`.

Everything you export stays on your PC. Only send me the small text reports named below.

## The quick way: RUN_ALL.bat

1. Open `settings.bat` in Notepad once and check the paths: your Black Ops II folder, the Nacht backup zone, the
   game's zone folder the new zone is copied into, and the Town box. Save it.
2. Load TranZit in a **solo** Black Ops 2 Zombies game.
3. Double-click `RUN_ALL.bat`. It exports the map, cuts Town out, exports Town's props and your guns
   (`my_guns.txt`), then says you can close the game. Then it reads the textures, puts the props into Town, builds the
   zone and copies it into the game's zone folder (the original stays in the backup folder).

Each part also runs on its own from the `steps` folder: `1_export_from_game.bat` (game running),
`2_textures.bat`, `3_build_town.bat`. If one stops, it says where; send me what it printed. The map's textures are
only read the first time (they take a while); `REDO_TEXTURES=1` in `settings.bat` reads them again.

`TOOLS_VERSION.txt` says which copy of the tools this is; every step prints it and every report starts with it.

Step 3 builds two zones: the normal Town and a material numbers test, where every surface shows its material's number
in place of its texture (`C:\port\town\numbers\material_numbers.txt` says which material each number #N is). The
normal one goes into the game. `USE_NUMBERS_TOWN.bat` swaps in the numbers zone and `USE_NORMAL_TOWN.bat` swaps the
normal one back, with no rebuild. `BUILD_NUMBERS=0` in `settings.bat` skips the numbers zone.

Step 3 also writes `C:\port\town\check_report.txt`: spots that may look wrong (holes in the ground, nearly black
materials, triangles turned round), each with a number (S1, S2, ...) and its position, biggest first.

When you've looked around in Vita3K and taken screenshots (Vita3K's own screenshot key), double-click
`COLLECT_FOR_CLAUDE.bat`. It puts every report, the game's `bo1_vita.log` and the screenshots taken since the last
build into one zip in `C:\port\for_claude` and opens that folder; send me that zip. Set `VITA3K_FOLDER` in
`settings.bat` to the folder with `Vita3K.exe` so it finds your screenshots, and `GAME_LOG` if it can't find the log.

Everything goes into `C:\port` (`export`, `town`, `props`, `guns`), as in the steps below, which say the same thing
one command at a time.

## What's in the folder

| File | What it does |
| --- | --- |
| `RUN_ALL.bat`, `settings.bat`, `steps\*.bat` | Everything below in one go, or one step at a time |
| `USE_NORMAL_TOWN.bat`, `USE_NUMBERS_TOWN.bat` | Put the normal Town or the material numbers test into the game |
| `COLLECT_FOR_CLAUDE.bat` | One zip of the reports, the game's log and your new screenshots, to send me |
| `TOOLS_VERSION.txt` | Which copy of the tools this is |
| `t6_export.py` | Reads the running Black Ops 2 (in place of Husky): `check`, `map`, `props`, `guns` |
| `cut_area.py` | `survey` draws the whole map from above; `crop` cuts Town out and writes `report.txt` |
| `my_guns.txt`, `export_my_guns.bat` | Your gun picks that TranZit loads; double-click the .bat (game running) to export them |
| `t6_textures.py` | Reads the textures from the game's own .ipak files, as PNG (and DDS) beside your exports |
| `coll_dump.py` | Reads Nacht's collision from your Black Ops 1 zone |
| `add_props.py` | Puts the props of the cut area into it as map geometry, within a triangle budget |
| `build_area.py` | Builds the cut-out Town into Nacht's zone: drawing, textures, collision, start points |
| `check_area.py` | Lists spots that may look wrong in the built area (`build_area.py --check`) |
| `t6_export_selftest.py`, `t6_textures_selftest.py`, `add_props_selftest.py`, `build_area_selftest.py`, `check_area_selftest.py` | Test the tools on made-up data (no game needed) |
| `lzo1x.py`, `objmesh.py`, `path_dump.py`, `zw.py`, `zr_runtime.py`, `zr_load_gen.py`, `build_testroom.py`, `paths.py`, `testroom_selftest.py`, `tools_version.py` | Helpers the scripts above use. Leave them in the folder. |

## 1. Export TranZit

1. Start Black Ops 2 Zombies from Steam and load TranZit in a **solo** game. Stay in the game.
2. `py -3 t6_export.py check`
   It should say `map world looks right` and `asset table at 0xc87798`. If it doesn't, send me everything it printed.
3. `py -3 t6_export.py map C:\port\export`
   Writes `zm_transit.obj`, `.mtl`, `.map` (props) and `zm_transit_images.txt`.
4. `py -3 t6_export.py guns C:\port\guns`
   Writes `guns_list.txt`. Pick up or buy the guns you want first, so they're loaded. Then
   `py -3 t6_export.py guns C:\port\guns --export <name> ...` (or `--all`) writes each gun as OBJ plus
   `<name>_skin.json`.
   Your picks are already listed in `my_guns.txt`: with TranZit loaded, double-click `export_my_guns.bat`.

## 2. Textures

The game doesn't need to run for this. Use your Black Ops II folder (the one with t6zm.exe), with `\zone\all` added:

    py -3 t6_textures.py C:\port\guns\guns_images.txt "C:\Program Files (x86)\Steam\steamapps\common\Call of Duty Black Ops II\zone\all" C:\port\guns
    py -3 t6_textures.py C:\port\export\zm_transit_images.txt "C:\Program Files (x86)\Steam\steamapps\common\Call of Duty Black Ops II\zone\all" C:\port\export

Each writes the textures into `_images` beside the OBJ files (the names the .mtl files point at) and a
`textures_report.txt`. `guns_images.txt` is new: run `export_my_guns.bat` once more (game running) to get it.
The map takes a while: it has a lot of textures.

## 3. Find Town and cut it out

1. `py -3 cut_area.py survey C:\port\export\zm_transit.obj C:\port\survey`
   Open `C:\port\survey\survey.png`: the whole map from above with a grid in game units.
2. Read a box around Town off the grid: X0 Y0 (bottom left) and X1 Y1 (top right). Start a little generous.
3. `py -3 cut_area.py crop C:\port\export\zm_transit.obj C:\port\town --box X0 Y0 X1 Y1 --models C:\port\export\zm_transit.map`
   Check `area.png`. If it shows bits of the road or the next area, make the box smaller.

## 4. Nacht's collision

`py -3 coll_dump.py "C:\Codex\bo1zombies\zone\BACKUP  Common\zombie_cod5_prototype.ff"`
(keep the quotes: the folder name has two spaces). It writes `coll_dump.txt` in this folder.

## 5. Build Town into Nacht

Use the untouched Nacht zone from your backup folder as the source, and write the new zone somewhere else:

    py -3 build_area.py "C:\Codex\bo1zombies\zone\BACKUP  Common\zombie_cod5_prototype.ff" C:\port\town\area.obj --out C:\port\town\zombie_cod5_prototype.ff

It takes a minute or two and writes `area_report.txt` beside the new zone (`C:\port\town\area_report.txt`); the
last line it prints gives the full path. Then copy `C:\port\town\zombie_cod5_prototype.ff` over
`zone\Common\zombie_cod5_prototype.ff` (the original stays in your backup folder) and start Nacht with FREE ROAM on and
`froam_zombies 0` on the args line of its `vita_mod.txt`, so no zombies come: the zombie paths are still Nacht's.

What to expect in this first build:
- Town's streets and buildings with their own textures, flat lighting with simple shading by facing
- solid ground and walls, and invisible walls round the edge of the cut
- no props yet (step 6 adds them), no decals or glass panes, no Town zombies
- `--tex 64` makes the textures smaller if the game runs out of memory; `--spawn X Y Z` puts you somewhere else

## 6. Add the props

The props (rubble, rocks, pipes, cages, window frames, barrels and the rest) are separate models in Black Ops 2, so
step 5 leaves them out. The pale holes you saw are most likely spots the props cover in the game. This step puts
them into Town as ordinary map geometry.

1. Start Black Ops 2 Zombies and load TranZit in a **solo** game, as in step 1. Then:

       py -3 t6_export.py props C:\port\props --models C:\port\town\area_models.txt

   It exports each prop model in your cut at every level of detail into `C:\port\props\models` and lists their
   textures in `props_images.txt`. You can close the game after this.
2. Their textures (same Black Ops II folder as step 2):

       py -3 t6_textures.py C:\port\props\props_images.txt "C:\Program Files (x86)\Steam\steamapps\common\Call of Duty Black Ops II\zone\all" C:\port\props

3. Put the props into the area:

       py -3 add_props.py C:\port\town\area.obj C:\port\props

   It writes `C:\port\town\area_props.obj` and `props_report.txt`. The Vita can't draw every prop at full detail,
   so the props share 120,000 triangles: the ones that cost the most use a less detailed version. `--budget 200000`
   gives them more (Vita3K copes; a real Vita will want less). Grass, bushes, trees and glass are left out for now.
   Solid props (cars, fences, desks, shelves, crates) collide as a simple box round their lowest 96 units
   (PROP_COLLIDE in settings.bat), so the game's collision stays small enough to load right. Open or thin props
   (door frames, windows, lamps, signs, rocks, rebar) don't collide, since a box round them is an invisible wall.
4. Build as in step 5, with `area_props.obj` in place of `area.obj`:

       py -3 build_area.py "C:\Codex\bo1zombies\zone\BACKUP  Common\zombie_cod5_prototype.ff" C:\port\town\area_props.obj --out C:\port\town\zombie_cod5_prototype.ff

   and copy the new zone in as before. Step 3 also runs `patch_scripts.py` on Nacht's patch zone
   (`zombie_cod5_prototype_patch.ff`, which the game loads after the zone): it takes the same out-of-map kills and
   placed effects out of it and copies it in beside the zone.

## What to send me

After a build and a look round in Vita3K: the zip `COLLECT_FOR_CLAUDE.bat` makes. It holds only the text reports,
`bo1_vita.log` and your screenshots.

If a step stops: what it printed. For steps run by hand: what `check` printed, both `textures_report.txt` files,
`C:\port\town\report.txt`, `C:\port\guns\guns_list.txt` and `coll_dump.txt`.

Don't send the exported OBJ files or anything else from the game.
