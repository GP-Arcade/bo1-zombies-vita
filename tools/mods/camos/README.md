# RANDOM CAMO (prototype) - weapon camos for BO1 Zombies Vita

Vita3K-tested only, never on hardware.

## What was found
* The engine applies a camo through the weapon's *options*: `GiveWeapon( w, 0, CalcWeaponOptions( camo, lens, reticle, color ) )`
  or later `UpdateWeaponOptions( w, options )` (both work from GSC). Retail zombies uses camo 15 for Pack-a-Punch only.
* Camo indexes 1..14 are the multiplayer camo table. The weapon materials already have the camo technique (a normal
  AK74u turns white with index 1..14) but the Vita data lacks the camo *images* (`camo_*`, `solid_camo_*`: "Could not
  load image" at map load), so they render as the white fallback.
* The Vita loader only finds an image if a zone (.ff) holds an image asset of that name: images in an .iwd alone
  (mod or main) are "entry missing". `camo_zone.py` builds a ~5 KB `mod.ff` that holds 23 image assets named like the
  engine's camo images, made by renaming the inline images of 23 stock HUD materials (the materials are renamed too, so
  nothing of the stock game is replaced). The pixels then come from the mod's images iwd, as for any image.
* 13 different camos fit: the 13 names (dusty ice od desert_nevada ... woodland_flora); `solid_camo_*` and `camo_*`
  of a camo get the same picture. Camo 15 on a normal gun shows nothing (PaP's camo is in the upgraded models).

## Files
* `make_iwi.py`   PNG -> Vita `.iwi` (DXT1, 256x256 by default, no mip levels)
* `camo_zone.py`, `make_zmap.py`  the mod.ff builder (reads the *stock* `common_zombie.ff`)
* `make_standins.py`, `standins/`  13 procedural stand-in textures (not the real camos)
* `build_camos.py`  builds `mods/camos` (type mod: mod.ff, images iwd, GSC, ffotd)
* `mod/`  the GSC (`_camos.gsc`: draws the game's camo, applies it with UpdateWeaponOptions)
* `test/`  a Vita3K test hook (gives guns one after the other)

Build: `python3 -I build_camos.py --common-zombie <stock common_zombie.ff> --repo <repo> --out <dir> [--images <dir of PNGs named like standins/>]`

Slots, in order: weaponized115 gold_bo1 gold_bo2 diamond pap_bo2 afterlife carbon_fiber comics cyborg dragon octane ghosts paladin.

Dvars (cmdline or console): `camo_mode 1` random per gun, `camo_pool "1,5,9"`, `camo_force N`, `camo_upgraded 1`.
