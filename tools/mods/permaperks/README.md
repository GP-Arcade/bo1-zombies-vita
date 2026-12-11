# PERMANENT PERKS (Widow's Wine, Vulture Aid, Electric Cherry)

A mod for the original maps: the three perks are on for every player from the first spawn and are never lost (down,
bleed-out, respawn). No machines, nothing to buy, no perk place used (`player.num_perks` is not touched, the game's own
four perks keep their places; Mule Kick, Deadshot and the other machines are untouched). Behaviour and numbers: the header
of `mod/maps/permaperks/_perma.gsc`. Derived from `tools/mods/bo2perks` (buyable Cherry and Vulture): same scripts for the
perks themselves, the machine placement, bottles and buying are gone, Widow's Wine is new.

Widow's Wine follows the user's Nuketown Zombies custom map's own script (`_zombiemode_perks_custom.gsc`): web burst of
175 units that webs zombies for 16 s (half speed, walk cycle, 10 points over the time) and does 5% of max health + round
+ 100-500 damage. Here the burst goes off on a zombie's melee hit (detected with the player's `damage` notify, MOD_MELEE, at
most every 5 s) and where the player's thrown grenades end (`grenade_fire`); the Nuketown map's grenade weapon and extra
grenade are not used.

The icons, effects and sounds are not in this repository: they come from the user's own converted Nuketown Zombies custom
map (`mod.ff`, `nuketown_vita_images.iwd`). `build.py` cuts that zone down to what `keep.txt` lists with
`../slim_mod_zone.py` (every other asset that shares a name with one of the game's own is renamed out of the way) and
writes the mod folder:

    python -I tools/mods/permaperks/build.py <Nuketown mod folder> <ux0:data/bo1zombies copy> <out dir>

Size: mod.ff 0.9 MB (BO2 PERKS 2.2 MB). Tested in Vita3K (2026-12-10) with the user's data, not on hardware.
Shangri-La is near the engine's effects limit (`G_FindConfigstringIndex: overflow`), so it gets 5 of the mod's effects
and no Vulture icons (`is_fx_tight_map`).
