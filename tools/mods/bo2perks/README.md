# BO2 PERKS (Electric Cherry, Vulture Aid)

A mod for the original maps: Electric Cherry takes Mule Kick's spot, Vulture Aid takes Deadshot Daiquiri's
(Call of the Dead, Shangri-La, Moon) or stands next to Electric Cherry on the maps without Deadshot.
Behaviour and numbers: the header of `mod/maps/bo2perks/_bo2perks.gsc`.

The machines, bottles, HUD icons, effects and sounds are not in this repository: they come from the user's own
converted Nuketown Zombies custom map (its `mod.ff` and `nuketown_vita_images.iwd`). `build.py` cuts that zone
down to what `keep.txt` lists with `../slim_mod_zone.py` (every other asset that shares a name with one of the
game's own is renamed out of the way, so nothing else in the game changes) and writes the mod folder:

    python -I tools/mods/bo2perks/build.py <Nuketown mod folder> <ux0:data/bo1zombies copy> <out dir>

Tested in Vita3K (2026-12-10) with the user's data: Kino in full (purchase, drink, HUD, both Electric Cherry
blasts, Vulture Aid icons, drops, stink cloud) and a load of every other original map. Shangri-La is near the
engine's effects limit (`G_FindConfigstringIndex: overflow`), so it gets 3 of the mod's effects and no Vulture
icons (`is_fx_tight_map`).
