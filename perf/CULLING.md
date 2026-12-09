# Culling investigation (2026-12-09)

Question: is there more to gain from not drawing what is not needed (culling, draw distance, LOD, effects)?
Method: count what each lever removes, with the engine's own heaviest-frame census (`BO1_HEAVYFRAME`: draws,
triangles, draws by family) and per-window counters, in Vita3K with the user's game data. Culling is decided on the
CPU, so the counts are the same as on a Vita for the same view (Kino spawn view: 502 draws in Vita3K, 505 in the
hardware run 1). Vita3K frame times are not used. Draw counts are turned into milliseconds with a fit to the hardware
runs (below).

Tools: `bench_plan cull` in the BENCHMARK mod (`perf/bench/mod/bench/maps/bench/_bench.gsc`), preset `s11_cull`,
analyzer `perf/tools/cull_scan.py <perf log> --marks <games_mp.log> --views`. Each step applies a setting with
`bo1_abtest`, then turns the frozen player through 6 views (11 s each, logged with level time in `games_mp.log`), so
every step sees the same views; the analyzer uses only the 5 s windows that lie wholly inside one view. Raw logs:
`perf/captures/vita3k/2026-12-09_cull/`.

## What a draw costs on the Vita (hardware, Kino, quiet scenes)

Run 1 and exp1, idle and view-sweep windows (117 windows, no zombies):
`frame ms ~= 17.6 + 0.0185 x draws` (heaviest-frame draws, r = 0.81). Triangles fit worse (r = 0.77).

- **~18.5 µs per draw.** 100 fewer draws ~= 1.85 ms in a GPU-bound view. Kino's spawn view (505 draws) runs at
  37.5 fps; the same model gives ~42 fps at 367 draws.
- **The floor is 17.6 ms**, above 16.7 ms: with no draws at all the quiet scene would still miss 60 fps. That
  remainder is fixed per-frame work (the film pass, the half-resolution effects composite, the HUD), not culling.
  `r_vita_film 1` (LV app, still pending) is the test for it.
- Two thirds of the draws have under 64 triangles, and 640x368 vs 960x544 changed nothing: the cost is per draw,
  not per pixel or per triangle. LOD levers, which only remove triangles, cannot move it.
- Draws also cost the render thread CPU: material batches ~200 a frame at ~35 µs each in the Kino spawn view.

## Results by map (Vita3K counts; change against the map's base steps)

Kino (6 views; 286 draws on average, 502 in the heaviest view):

| Step | Draws (mean of views) | Heaviest view | Triangles | Notes |
|---|---|---|---|---|
| r_zfar 3000 | -2 % | -3 % | -1 % | |
| r_zfar 2000 | -9 % | -17 % | -11 % | |
| r_zfar 1500 | -17 % | -27 % | -20 % | 502 -> 367 draws: ~2.5 ms in that view |
| r_zfar 1000 | -25 % | -39 % | -27 % | |
| r_zfar 700 | -33 % | -48 % | -31 % | |
| r_lodScaleRigid 2 / 4 / 8 | 0 / -2 / 0 % | 0 % | -3 / -6 / -6 % | triangles only |
| r_portalMinClipArea 0.05 / 0.1 | -1 % | -1 % | 0 % | portal culling already tight |
| r_vita_clouds 0, r_dlightLimit 0 | -1..-2 % | | | |
| fx_draw 0 (no effects at all: measurement) | **-29 %** | 489 -> 350 | -5 % | effects ~85 draws a frame |
| fx_vita_cullsize 1 / 0.5 / 0.25, fx_drawClouds 0, fx_mod_offscreenDraw 0 | 0..-2 % | | | the existing effect knobs remove nothing |
| r_drawSModels 0 (measurement) | -11 % | | -29 % | static models: few draws, many triangles |
| r_drawBModels 0 / r_drawXModels 0 / r_drawDynEnts 0 | -5 / -4 / -3 % | | | |

Call of the Dead (6 views; noisy map - snow and lights move - so the mean per-frame draw count is used):

| Step | Draws per frame | Notes |
|---|---|---|
| r_zfar 2000 / 1500 / 1000 | -9 / -29 / -42 % | |
| r_vita_clouds 0 (SNOW AND DUST off) | -20 % | the snow |
| fx_draw 0 (measurement) | **-44 %** | effects incl. snow |
| r_drawSModels 0 (measurement) | -21 % (triangles -49 %) | |
| r_lodScaleRigid 4 | +2 % | nothing |

Shangri-La (6 views; heaviest-frame draws, 386 on average):

| Step | Draws | Triangles |
|---|---|---|
| r_zfar 1500 / 1000 | -8 / -19 % | -10 / -20 % |
| r_vita_clouds 0 | -11 % | |
| fx_draw 0 (measurement) | -27 % | |
| r_drawSModels 0 (measurement) | **-38 %** | **-51 %** |
| r_lodScaleRigid 4 | +1 % | -12 % |

Moon and Ascension: only partial data. In Vita3K both maps fast-restart the level a few seconds after the frozen
bench player turns (Ascension even at the spawn view after a while; not damage - the out-of-area kill was ruled out;
Ascension's heap was full, 33.5 of 33.5 MB). Ascension's spawn area draws **740 on average and up to 850 a frame,
211-270k triangles** (1.7x Kino), which by the fit above is ~33 ms: the 25-30 fps lows players see there. Moon's
spawn view is dominated by effects that come and go; static models were 59 % of its triangles.

## What render distance looks like (Vita3K screenshots, spawn view, ALL / 2000 / 1500 / 1000)

The world fades into each map's fog colour toward r_zfar (`r_vita_distfog 1`), so the cost depends on the map:

- **Call of the Dead: free.** The fog is already thick at the spawn; 1500 and 1000 look the same as ALL.
- **Kino: 2000 looks the same; 1500 shows grey fog through the foyer's far walls and arches; 1000 turns half the room
  grey.** The fog colour is light grey indoors, so it reads as holes, not as haze.
- **Shangri-La: visible already at 2000** (sky colour through the temple and trees), and it gains least (-8 % at 1500).

So the best setting is per map: COTD 1000, Kino 2000 (or 1500 if the haze is acceptable), Shangri-La ALL. The menu
setting is global. A small GSC modifier could set r_zfar per map at map start (a "smart render distance"), the same way
the bench mod switches dvars; not built yet.

## CPU side (hardware run 1 and exp1, Kino)

Job-thread CPU per frame: **effects (`fx_update`, `fx_draw`, `fx_update_remaining*`) 7.7-8.0 ms in idle, 9.6-9.8 ms
in the full horde**; visibility/culling jobs (`r_dpvs_*`, `r_bo1_worldcopy`, `r_bo1_smodelcam`, `r_add_sceneent`)
5.6 ms idle, 8.7 ms horde. The full horde is whole-CPU bound (~95 % of 3 cores), so effect work competes with the
main thread. Effects are the one category that costs both GPU draws in quiet scenes and CPU in the horde.

## Ranking

| # | Lever | Draws removed | Visual cost | Work | Helps CPU? |
|---|---|---|---|---|---|
| 1 | **RENDER DISTANCE** (r_zfar, already in the menu), chosen per map: COTD 1000, Kino 2000-1500, Shangri-La ALL | COTD -42 %, Kino -9 % (2000) / -17 % (1500; heaviest view -27 %) | none on COTD; grey haze through Kino's far walls at 1500; Shangri-La shows holes | none (menu), or a tiny per-map modifier | yes, a little: fewer batches (Kino 200 -> 170 a frame) and culling jobs |
| 2 | **Ambient effects thinning** (new) | effects are 27-44 % of draws on every map tested; the engine has no knob that removes them | less smoke, fewer light rays and flares (atmosphere) | medium: a converter-made client-script override per map that thins the map's placed effects (Kino places 313, 190 always running: smoldering smoke 37, light rays 43, low fog 17, dust 25, moths 23), or an eboot patch adding an effects draw distance | **yes**: effects cost ~10 ms of job CPU a frame in the horde |
| 3 | **Static model draw distance** (new) | Shangri-La -38 % draws / -51 % triangles if all were gone; COTD -21 %; Moon 59 % of triangles | props pop out sooner | medium-heavy: the converter would scale the static models' cull distances in each map's world (MODEL DETAIL / r_lodScaleRigid only changes LODs: no draw goes) | a little (smodel culling job) |
| 4 | SNOW AND DUST off (r_vita_clouds, in the menu) | COTD -20 %, Shangri-La -11 %, Kino ~0 | no snow | none | small |
| - | Not worth it | LOD scale (triangles only; the GPU is per-draw bound), portal clip area and bevels, dynamic light limit, fx_vita_cullsize / fx_drawClouds / offscreen effects, more culling-stack work (the port already has cell merging, fog culling, occluder narrowing, instancing) | | | |

## Hardware check (optional, one app)

App CL (`BOZB00024`, preset `s12_cl`, `bench_plan cullhw`, log `perf_cl.log`, ~8 min on Kino): idle spawn view
`r_zfar <yours>/1500` and `/1000`, `fx_draw 1/0`; full horde `fx_draw 1/0`, `fx_enable 1/0`, `r_zfar <yours>/1500`,
with the engine's in-run A/B (`analyze_perf.py` lever table).

Expected: idle r_zfar 1500 +5 to +13 % fps (37.5 -> ~41-42 in the spawn view); idle fx_draw 0 +7 to +12 %; horde fx
levers decide lever 2: a gain of 3 % or more from `fx_enable 0` means thinning effects would also lift the horde.
Justified because lever 2 is real work and its CPU payoff is the one thing Vita3K cannot show.
If you only want lever 1: no app is needed; set RENDER DISTANCE to 1500 in the menu and compare the fps counter
in the same spot.
