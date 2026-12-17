# Invisible optimizations audit (2026-12-11)

Thread "Audit and prototype invisible performance optimizations". Request: twelve ideas (A to L) that cut work without
changing what the player sees, in the order static light, spatial partitioning, sector culling. This file is the
feasibility call for each, what was built, and what still needs the Vita. Nothing here is a measured Vita result:
Vita3K checks only that things boot, switch and play.

Ground rules kept: one change at a time (in-run A/B where the engine allows it), the release app untouched (new title
IDs), a reversible baseline (app O0 is the stock settings), identical scenes (the benchmark's fixed timeline), gains and
regressions reported separately, no Vita speed inferred from Vita3K.

## Key finding: the port's engine already contains most of this

The eboot is the author's renderer, not a plain D3D9 layer. The dvar dump (Vita3K, `perf/captures/vita3k/2026-12-08`)
shows these switches already **on** in the release app: `r_vita_native 1` with `nativelists 8191` (precomputed draw
lists), `drawcache`, `heavytable`, `litcache` (cached per-draw state, item G), `instancing`, `worldsort` and
`worldmergekey 2` (material regrouping, fewer draws), `worldhot`, `worldcopy`, `stream2merge` (dense, cache-friendly
data, item J), `cellmerge 3`, `cmgroup`, `cmcamcell`, `occsel`, `occnarrow`, `fogcull 4`, `fccache` (portal and
frustum culling, item B), `dyncombine 3`, `dynentmerge`, `entmerge`, `smodeljob` (culling and model preparation on job
threads), `jqflushwait`, `midflush 128` (item K). The log lines `BO1_DPVS` (portal walks: Kino has 33 cells, about 6
visible at a time), `BO1_INSTANCING`, `BO1_NATIVE ...`, `BO1_FXSTAT` (effects thinned/batched) confirm they run. The
only performance switches at 0 are `r_vita_fastlmap` (rejected, exp1), `r_vita_quality` (HD MODE, off on purpose),
`r_zfar` (render distance) and the server options below. So the ideas that are "not done yet" are few.
Caveat: the dvar names and values are read from the running game; the one-line meanings in
`perf/reference/dvars_sprint_circle_eboot.txt` were matched to names by string order and some are shifted, so do not
trust a meaning without a log line that shows the effect.

## Feasibility, item by item

Route key: **dvar** = a setting the engine reads; **GSC** = game script/modifier; **zone** = changed map data;
**patch** = eboot binary patch; **source** = needs code that does not exist publicly.

| Item | Call | Route | State |
|---|---|---|---|
| A. Static light draw elimination | Possible, built | zone (baked lightmaps) + HD MODE off | Baked Kino zone exists (PR #11, `baked-light/zombie_theater.ff`): Vita3K draws 288 vs stock 287 vs HD 370, so it keeps the stock cost and carries about 70 percent of HD's direct light (29 percent is not bakeable). Zombie shadows stay HD-only: shadows are a separate spot/sun path, only when HD MODE is on, and no shadow map is created at all on Kino with HD off. **Hardware unmeasured**: the LIGHT app (BOZB00051) times HD's world lights on and off in-run; that number is the most the baked zone can save |
| B. Frustum / sector / portal culling | Already in the engine | dvar (on) | Portal walk, merged frustum+occluder culling, fog culling all on. What is left is distance culling = render distance `r_zfar` (-17 percent draws on Kino at 1500, but visible fog). Not invisible, so not stacked here. Static-model cull distance in the zone is ignored by the renderer (rejected 2026-12-09) |
| C. Distance model LOD | Mostly done, little left | dvar / converter | Zombies are already the PC's LOD 1 (converter). `r_lodScaleRigid/Skinned` change triangles, not draws; at Kino horde distances 1/2/4 are identical. Shipping simpler prop meshes is a converter job with a visible risk and no draw saving, because draws, not triangles, cost the time (about 2/3 of draws are under 64 triangles) |
| D. Spatial partitioning for zombie queries | Already written, off by default | dvar (server) | `bo1_mod_sectorlist, moveaway, teammove, sentientcopy, entcontents, sentientscan, entboxcache` (box queries instead of every slot). Verify mode ran 0 mismatches over millions of checks, so they are exact. **Tested in app O1** (below) |
| E. Staggered non-critical AI | Partly present | dvar + GSC | `bo1_mod_ailod` (far zombies update run animation at 5 Hz) and `bo1_mod_scriptperf` (the O(n squared) crowd loops rewritten, -11 percent script). Staggering perception in GSC would change who targets whom and the script profile shows no function above 5 percent, with the server not the frame-rate limiter, so no further change is justified |
| F. Animation LOD | Not reachable | patch / source | `ailod` is the only reachable piece. The skinning jobs cost about 3 ms a frame whatever the model detail, so bone-level LOD would need a patch inside the skeleton jobs for a small saving |
| G. Material/state caching, draw packets | Already in the engine | dvar (on) | See key finding. Nothing to add |
| H. Particles | Built before, hardware untested | GSC (modifier) | Engine already batches and thins (BO1_FXSTAT). Effects thinning modifiers exist (EFFECTS_AND_DISTANCE.md), mildly visible. This package adds the **upper bound**: `fx_draw` and `fx_enable` off in-run, so the log shows how much frame time all effects cost; thinning can only recover part of that |
| I. Shader specialization | Not attempted | patch | Shaders are Cg text inside the eboot, compiled on the Vita. Patchable in principle, but the cache invalidation rule is unknown and `fastlmap` (half precision) was already flat on hardware. High risk, no evidence of gain |
| J. Cache locality, SoA | Not reachable | source | World data is already kept in dense arrays (`worldhot`). Entity and zombie layout is in native server code that cannot be edited without source |
| K. Synchronization | Probed | dvar | Idle is GPU-bound (the GPU wait is not a stall); `midflush` A/B is in the package. Nothing else is switchable |
| L. Recurring allocations | Not reachable, no evidence | source | The profiler reports hitches and p99 per window; no allocation counter exists. `bo1_mod_tempguard` and script pool settings are already on |

## What was built: apps O0 and O1

`bench_plan optall` in the benchmark mod (about 8 minutes, one run per app), `perf/tools/build_suite.py <base> <out> opt`.

| App | Title ID | Log | Settings |
|---|---|---|---|
| O0 | BOZB00060 | `perf_o0.log` | release settings + profiler, server fast paths off: the baseline |
| O1 | BOZB00061 | `perf_o1.log` | O0 + exact server paths (D) + scriptperf (E) for the whole run |

Both run the same in-run A/B schedule, each lever swapping sides every 5 s in the same scene: idle: `r_vita_midflush`
128/0 (K), `fx_draw` 1/0 (H, GPU share). Full horde (22+ zombies): `bo1_mod_ailod` 0/1 (E, F), `fx_draw` 1/0, `fx_enable`
1/0 (H, CPU share). O1 minus O0 answers D+E between runs (counts only above about 3 percent, one-cycle noise). The
in-run A/B pairs answer each lever inside one run, which is why O0 is also useful on its own.

Optional third run for item A, same Vita and settings: with the stock zone run O0, then swap in the baked zone
(`baked-light/INSTALL.txt`, HD MODE off) and run O0 again. Equal times mean the baked light costs nothing extra; the
LIGHT app's "world lights" row says what HD would have cost.

## What the Vita must tell us

1. O1 versus O0 horde fps, main thread, server ms (does the server stack move the frame at all?).
2. `fx_draw` / `fx_enable` rows: if the horde gains under 3 percent with effects fully off, effects thinning is not worth
   more work; if it gains more, thinning is the best remaining CPU lever.
3. `midflush` and `ailod` rows (already in LV, never reported).
4. LIGHT app (existing): HD world lights cost, the ceiling for item A.
