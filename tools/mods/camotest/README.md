# CAMO TEST

A test of a texture mod: an original camo pattern on the guns, as a Play-menu modifier. Nothing in it comes from the
game: `build.py` draws the pattern (teal, mint, orange and charcoal shards that tile without seams).

    python -I tools/mods/camotest/build.py <out dir> [--preview camo.png]

writes `<out dir>/mods/camotest`: copy that folder to `ux0:data/bo1zombies/mods/` on the Vita, so you have
`ux0:data/bo1zombies/mods/camotest/vita_mod.txt` and `.../camotest/camotest_images.iwd`. Then tick **CAMO TEST**
under Play > modifiers. The build is byte-identical every time (fixed seed); no game files are read.

## What it does

- **The picture.** `camotest_images.iwd` holds one file, `images/camo_packapunch_c.iwi`, the name of the game's
  Pack-a-Punch camo picture (it is in `converter/data/base/images.txt` and every map's list). The zombies zones already
  hold an image asset of that name, so only the pixels have to come from somewhere else (a new name would also need a
  zone asset: `tools/mods/camos`, PR #15). A ticked modifier's folder is on the search path above `main/` (the log's
  "Current search path" lists `mods/<name>` first), so the engine should find this file before the game's, and every
  Pack-a-Punched gun shows the new pattern, on every map. The file is a DXT1 `.iwi` (version 13), 128 x 128 with all
  mip levels, the size the converter cuts map textures to.
- **The script** (`maps/camotest/_camotest.gsc`) only makes the check quick: a few seconds into the game each player
  gets one Pack-a-Punched gun, given the way the machine gives it (the first of M14, MP5K, AK74u, M16, MP40, Thompson,
  Kar98k, M1 Carbine the map has). Nacht der Untoten has no Pack-a-Punch, so nothing is given there.
  Camo on ordinary guns is not part of this test: camo 15 shows nothing on them, and the other camo slots have no
  pictures in the Vita data (PR #15's findings).

Settings are at the top of `_camotest.gsc` (`camotest_give_gun false`: nothing given, Pack-a-Punch a gun yourself).

## How to check it on the Vita

1. Start Kino der Toten with only CAMO TEST ticked.
2. A few seconds in, the screen says **CAMO TEST: Pack-a-Punched m14_zm - look for teal and orange shards**, and you
   hold the Pack-a-Punched M14.
3. Look at the gun.

| You see | Meaning |
| --- | --- |
| Teal, mint and orange shards with dark lines on the gun | It works: a modifier can replace a texture |
| The usual Pack-a-Punch camo | The script ran but the picture did not load: try the fallback below |
| No message and no gun | The script did not run: check the folder is `mods/camotest` with `vita_mod.txt` in it |

`games_mp.log` gets two lines starting `camotest:` (the map and test gun, then what was given).

**Fallback** if the usual camo shows: the engine may not read `.iwd` files from a modifier folder. Copy
`camotest_images.iwd` to `ux0:data/bo1zombies/main/iw_zz_camotest.iwd` (an `iw_` name sorting after every `iw_vita*`
archive, so it is searched first) and start the map again. Delete that file to go back to the normal camo.

## Not tested yet

Built and checked in the cloud only: the `.iwi` passes the converter's own reader (`iwi_repack.cut()` at 128 and 64,
its DXT decoder, and `archive_index()` picks the mod's file over the game's). Not run in Vita3K or on the Vita. The
least certain point is whether the eboot reads `.iwd` files from a modifier folder (`fs_mods`); a `type mod` folder's
archives are read (BO2 PERKS, RANDOM CAMO), hence the fallback.
