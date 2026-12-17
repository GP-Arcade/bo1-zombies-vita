# Bake HD MODE's direct light into Kino's lightmaps (Vita3K only, no hardware data)

**Result.** A patched `zombie_theater.ff` that bakes the light HD MODE adds on Kino into the secondary lightmaps. In *default*
mode (HD off) it looks much closer to HD MODE than the stock zone, and the world draw count stays at the default level.
Cost: no dynamic (zombie / player) shadows and no sun shadow-map term; HD MODE must stay **off** with this zone (it would
light twice).

## How the HD term works (read from the Cg source in the eboot)
- Default mode: `colour = c * baked.rgb * baked.a * 16`, where the baked texture holds `sqrt(light)/16` (measured: correlation 0.99999 against my decode of the zone lightmaps; p.w = 1).
- HD world shader: `lit = c * sqrt(bs^2 + direct * 16^2/256) * sunk`, so the added light equals `direct` exactly. Spot: `direct = mask.g * 2 * cookie^2 * lightColour * u_lightMode.z * shadow`; sun: `saturate(2*mask.g) * colour * sunk`; plus up to 4 grid lights.
- The mask is the per-surface primary-light page (`vitalight/zombie_theater.bin`); the light index is byte 54 of each GfxSurface.

## Calibration
36 fixed views (9 respawn points x 4 yaws) captured in Vita3K in default, HD and baked variants (`bench_plan lshots`, HUD marker squares encode the view number; window screenshots because the in-engine `screenshot` is black in Vita3K). An id-buffer renderer (`tools/bakelight/render_ids.c`) maps each screen pixel to its lightmap texel and light, and I regressed HD's added light (squared domain) against my `D = 2*mask*colour*cone` per light.
- Spots: HD adds about **0.25 x D** (median ratio about 1.0, many lights exactly 1.00). So `u_lightMode.z` is about 0.25 on Kino.
- Sun: about **0.078 x D** (the `saturate` and the shadow map term).
- Omni (type 3): inconsistent per light (0.04 to 0.37); I use 0.15.
- About 29 % of HD's added light lies where no baked term exists (grid lights, sun shadow term, cookie shape). Not bakeable by this method.

Build: `VCT_TYPE_SCALE=0.31,1,0.6 vct_bake scene.bin out.bin` then `patch_zone.py zone.ff zone.pkl out.bin new.ff 0.25 0` (the VCT bounce is left out, scale 0, to avoid double counting).

## Vita3K results (not hardware)
- Picture, 25 usable views (11 views dropped for Vita3K's random geometry corruption): mean abs difference to HD MODE **8.8** for the baked zone vs **12.9** for stock default (0 to 255 scale). Many views are near-identical (v10, v16, v08, v30, v32). Lit doors, alleys and lamp rooms get HD's brightness. Baked is somewhat too bright at some spot-cone edges and in a few sun views; some dark HD wall areas (bluish grey) stay lighter than HD.
- World draws, 6-view census: stock default **287**, HD MODE **370** (+29 %), baked zone default mode **288**. Triangles 67.5k / 78.5k / 70.7k.
- Montages (A stock | B HD | D baked) in the project files `baked-light/cmp_v*.png`.

## Limits, honestly
Zombies cast no dynamic shadows (they never do in default mode either); light stays where the map's static primary lights are, not where HD's dynamic grid lights would add it. Calibrated by regression on Vita3K screenshots, so the match is approximate. Hardware speed/quality untested. The zone file is derived from the player's own game data and is not in git.

Tools: `perf/tools/bakelight/` (+ `perf/tools/vct/`). Install: see `baked-light/INSTALL.txt` in the project files.
