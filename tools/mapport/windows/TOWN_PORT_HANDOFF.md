# Town port handoff (2026-12-14, 22:55 UTC)

## Goal
Port TranZit's Town into Black Ops 1 Zombies on the PS Vita port (repo GP-Arcade/bo1-zombies-vita), with our own
tools: no BO1 Mod Tools, no Husky. Town is built into Nacht's zone (zombie_cod5_prototype.ff) and tested in Vita3K
with the FREE ROAM mod.

## Where things are
- Branch `claude/town-builder` (no PR), latest commit ef27555. Never work on main.
- Tools: `tools/mapport` (t6_export.py, t6_textures.py, cut_area.py, add_props.py, objmesh.py, tools_version.py),
  `tools/builder` (build_area.py, check_area.py, zw.py, build_testroom.py, paths.py), Windows scripts in
  `tools/mapport/windows` (settings.bat, RUN_ALL.bat, steps/1-3, USE_NORMAL_TOWN.bat, USE_NUMBERS_TOWN.bat,
  COLLECT_FOR_CLAUDE.bat, steps/collect.ps1, steps/copy_zone.bat, TOWN_TOOLS_README.md).
- Packing: `python tools/mapport/windows/make_town_tools.py OUT` writes the flat town-tools folder and a dated zip
  (TOOLS_VERSION.txt inside). Latest in project files: vita-town-tools-2026-12-14_2246.zip and vita-town-tools/.
- Self-tests (made-up data only): check_area_selftest, add_props_selftest, build_area_selftest, t6_export_selftest,
  t6_textures_selftest, testroom_selftest. All pass at ef27555.
- FREE ROAM: branch claude/freeroam-mod, PR #21. Another session added fly (D-pad up) and hover lock with position
  display (D-pad down) in c092447, untested.
- Detailed history: `.task-notes/cmsg_01LPYxfMYGKAM4fbvLCLaYjxUtA5LC4ZuMKX3jvVZPJKCL/working-notes.md` and project
  memory projects.md.
- Workflow doc: "Town port: our test loop and how to speed it up", https://claude.ai/artifact/B92yhpM1DrQXcv3mZBGJn4

## How the pipeline works
1. Step 1 (BO2 running, TranZit solo): t6_export.py map / props / guns, cut_area.py crop with box
   -4500 -3500 5800 3000.
2. Step 2: t6_textures.py reads the .ipak textures (IWi v27 header: BC1/BC2/BC3, normals as BC5).
3. Step 3: add_props.py (120k tri budget, props collide as boxes round their lowest 96 units), then build_area.py
   twice (normal zone with --check check_report.txt, and --debug-materials numbers zone), copies the normal zone to
   ZONE_DEST. The original Nacht zone stays in NACHT_BACKUP.

## Known facts
- Collision must stay at 2 vertex segments (65536 verts each); 3 put the player under the map.
- Last good run (22:22Z): 278,370 tris, 141 images, 31.8 MB zone, collision 90,448 verts in 2 segments,
  start 604 -292 -60, walkable.
- Turned-round triangles (1641) are now drawn both ways (c9f7c82); stainless steel no longer skipped.

## Open issues
- Pale or white flat patches on floors (holes? fix untested).
- Black floating slabs at windows and building edges (guess: global_black window backing).
- Dark lighting (Nacht's), see-through materials (grass, glass), a blocked hit at spawn (MOD_RIFLE_BULLET from
  worldspawn, source unknown), zombie paths, visibility cells, custom map slot instead of Nacht's.

## Waiting on Gisel
Unzip the new zip, set VITA3K_FOLDER in settings.bat, run step 3, screenshot bad spots (Vita3K's own screenshot key),
USE_NUMBERS_TOWN.bat and screenshot the same spots, then COLLECT_FOR_CLAUDE.bat and send that zip.
Then: read check_report.txt beside the screenshots and fix the patches and slabs.

## Rules that hold
- Gisel's game files stay on their PC; ask only for small reports, logs and screenshots. Original assets only; no
  game data downloaded; Husky/OpenAssetTools were used only to learn format facts, no code copied.
- Gisel downloads zips (no git pull); send whole zips or single files.
- Don't open PRs unless asked. pip install python-lzo was blocked; don't retry.
- Next workflow ideas (doc, not built): FREE ROAM tour through check_report spots, side-by-side builds via the custom
  map slot, small test crops, a PC preview renderer.
