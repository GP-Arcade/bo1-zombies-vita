# FREE ROAM modifier

A Play-menu modifier for walking a map with no zombies and no rounds: god mode, 500,000 points to open doors, buy
perks and use the box, and optionally every door opened and the power turned on at the start. You can also fly over the map and hold yourself still in the air. Made for comparing a
map's original lighting with a re-baked one (for example a `pt_bake` lightmap from `perf/tools/vct`), side by side in
two Vita3K windows or on the Vita. Script only: no conversion, no zone files.

## Install

1. Copy the folder `mod` to `ux0:data/bo1zombies/mods/` and name it `freeroam`, so that you have
   `ux0:data/bo1zombies/mods/freeroam/vita_mod.txt` and `ux0:data/bo1zombies/mods/freeroam/maps/freeroam/_freeroam.gsc`.
   In Vita3K that is `<Vita3K pref path>/ux0/data/bo1zombies/mods/freeroam/`. Do it in each install you compare.
2. Start BO1 Zombies, pick a map under Play, tick FREE ROAM and start.

The Play menu lists a limited number of modifier folders (see `tools/mods/allinone`). FREE ROAM has `order 14`, so it
sorts near the top; if it doesn't show, move a modifier you don't use out of `ux0:data/bo1zombies/mods/`.

## Settings

All on the `args` line of `vita_mod.txt`; change a number, save, and start the map again:

| Dvar | Default | Meaning |
| --- | --- | --- |
| `froam_points` | `500000` | Points each player gets at the start. `0` gives none. |
| `froam_open_doors` | `0` | `1` opens every door, airlock and debris pile for free at the start. |
| `froam_power` | `0` | `1` uses the power switch at the start, if the map's switch has one of the names the script knows (`use_elec_switch`, `use_power_switch`). Otherwise turn it on by hand. |
| `froam_god` | `1` | `1` god mode: no damage from the first frame, health kept full, no kill outside the playable area (Ascension and later). Each hit it stops is shown on screen ("FREE ROAM: god mode stopped N damage (MOD_..., from ...) at (x, y, z)"), and 1 s after the start the screen shows where you are: handy on a built map. |
| `froam_zombies` | `0` | `1` zombies on: spawning stays on and zombies come for you (god mode still keeps you alive), for testing a built map's zombie spawners and paths. Logs "freeroam: zombies alive N, nearest D units" every 5 s when it changes. |

| `froam_fly` | `1` | `1` turns on the fly and hover buttons below; `0` leaves the D-pad alone. |
| `froam_fly_speed` | `400` | Flying speed in game units per second (walking is about 190). Holding L flies 3 times as fast. |
| `froam_fly_button` | `1` | D-pad button that turns flying on and off, as an action slot 1 to 4 (1 should be up, 2 down, 3 left, 4 right). |
| `froam_hover_button` | `2` | D-pad button that holds you in place, as an action slot 1 to 4. |

Leave `froam_power 0` when you want to compare the lighting before the power comes on; turn it on by hand later.

## Fly and hover

| Button | What it does |
| --- | --- |
| D-pad up | Flying on or off. Turning it off drops you to the floor (god mode takes the fall). |
| Left stick (flying) | Moves where you look: look up or down to climb or sink, sideways to slide. |
| Cross (flying) | Rises straight up. |
| Hold L (flying) | 3 times as fast. |
| D-pad down | Hold still where you are, in the air or on the ground: you can look around but you don't move or fall. Press it again to carry on (flying again if you were flying, otherwise you drop). |

Flying goes through walls, floors and ceilings, so you can get above the map or outside it. Each time you hold still,
the screen and the log show your position and view angles ("FREE ROAM: hover at (x, y, z), view pitch yaw"), so you can
fly to the same spot in a second Vita3K window and compare the same view.

## How it works

`maps/freeroam/_freeroam.gsc` runs from the shared `_zombiemode_ffotd::main_end` hook (`mods/_stack`), so every map that
uses the retail zombie mode runs it. It uses only what the port's sandbox and BENCHMARK mods already use:

- clears the retail flag `spawn_zombies` (round spawning waits on it before every spawn) and clears it again if anything
  sets it. Round 1 never ends, so no dog, monkey or thief round starts.
- every half second, kills any enemy that appears anyway (a map's own special enemy, Moon's No Man's Land), except
  enemies marked `ignore_devgui_death`. Players also get `ignoreme`, so a remaining enemy ignores you.
- gives the points with `maps\_zombiemode_score::add_to_player_score`, also to a co-op player who joins later.
- god mode: `EnableInvulnerability`, health refill, and `level.player_out_of_playable_area_monitor_callback` returning false.
- fly and hover: the player is linked (`PlayerLinkTo`) to a `script_origin` that the script moves every frame from
  the left stick (`GetNormalizedMovement`) and view (`GetPlayerAngles`), or keeps still for hover. The D-pad is read with
  `ActionSlotOneButtonPressed` and the other action slot functions.
- free doors: notifies each `zombie_door`, `zombie_airlock_buy` and `zombie_debris` trigger while `zombie_unlock_all` is 1.

The log (`freeroam:` lines) says which settings were in force, how many doors were opened and whether an enemy was removed.

## Maps

Every original map, as far as the script can tell, since the hook is shared. Things that may still differ per map:

- **Moon**: the game starts in No Man's Land; zombies there are removed by the sweep. Areas without air may still hurt
  or kill you even in god mode; wear the P.E.S. if they do.
- **Call of the Dead**: the boss may still walk around if the game marks him as not to be killed; he should ignore you.
- **Power switch**: `froam_power 1` only works where the switch uses one of the two names above (Five does). On other
  maps the log says no switch was found.

- **D-pad**: if a map puts equipment on D-pad up or down, pressing it also selects that; move fly or hover to another
  action slot with the settings.

Not run in Vita3K or on the Vita yet.
