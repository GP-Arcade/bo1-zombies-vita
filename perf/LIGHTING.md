# Lighting investigation: what is precomputed, what is not, what is left (2026-12-09)

Question (user brief, 2026-12-09): can static lighting be precomputed further (lightmaps, precombined textures, vertex
colours, simpler shaders) to cut runtime lighting work while keeping the original look?

Short answer: **in the mode every hardware benchmark so far ran in (HD MODE off) the world's lighting is already fully
precomputed** - one lightmap read per pixel, made once per map by `r_vita_lmbake`, which is on by default and ran on the
user's Vita in every log. There is nothing left to bake there, and the hardware data says pixel work is not what limits
the frame anyway. The one place where lighting costs real time is **HD MODE**: its world lights add about 30 % world
draws on Kino (Vita3K census), and it is the only mode that creates a shadow map on Kino. HD MODE already bakes most of
its static light into a cached file; the remaining cost is per draw, not per pixel. A hardware app to time it is ready.

Evidence levels: **[eboot]** read from the binary (strings, disassembly, embedded shader source); **[hw]** the user's
Vita logs (run 1, exp1, the FX run); **[v3k]** Vita3K with the user's game data (counts and pictures, never speed);
**[zone]** computed from the converted Kino zone; **[inferred]** reasoning, not measured.

## 1. The lighting pipeline

### Converter (PC side)

| Step | Tool | What it does |
|---|---|---|
| Lightmaps into the zone | `zone_repack.py --shrink-lightmaps` (`lightmap_pack.py`) | Each map's lightmap pages are inline zone images: `*lightmap<n>_primary` (DXT1), `_secondary` (R5G6B5, two colours: top half and bottom half), `_secondaryb` (G16R16, two brightness values). The **primary is replaced by a 4x4 black block** (no default-mode program reads it). Secondaries are halved only when a map's secondaries exceed 8 MB (Kino: 6 MB, kept full size). |
| HD MODE world lights | `lightmap_primary.py` -> `main/vitalight/<map>.bin` | The primary lightmaps' **green channel** (how much of the surface's primary light - sun, spot or omni - reaches each texel: the PC's baked shadow of that light), 8 bits a texel, "BO1LP" v1. Kino: pages 0 (512x1024) and 1 (1024x1024), 1.5 MB. |
| QUALITY HIGH textures | `build_hd_archive` -> `main/iw_vitahd.iwd` | Perk machines etc. at 512 px, loaded only with `r_vita_quality 1`. (Not in the user's current data set.) |

### Engine (Vita side) **[eboot]**

The renderer is the port's own D3D9-on-GXM layer. Its shaders are **Cg source text inside eboot.bin** (68 snippets,
47 KB, assembled per variant with `#define`s such as `HAS_LMAP`, `BAKED`, `PREFETCH`, `FAST_LMAP`, `ALPHA_TEST`,
`NOFOG`), compiled on the Vita by `libshacccg.suprx` and cached in `ux0:data/bo1zombies/shaders.pak` (564 programs,
957 KB on the user's Vita). PC shaders are not used: each PC technique is mapped to a Vita family (log lines
`gxm: shader family lmap/lmap: lightmapped`, `lprobe: model`, `effectsimple: unlit`, `skycubemaphdr: sky` ...).

World fragment program (family `lmap`), samplers: `s_color` (diffuse), `s_lightmap` (secondary, or the baked map),
`s_lightmapB` (secondary B, unbaked path only), optional `s_detail`, `s_spec`; HD MODE adds `s_primary`, `s_shadow`,
`s_cookie`. The three lightmap paths, in the order the source picks them:

| Path | When | Per pixel |
|---|---|---|
| `BAKED` | `r_vita_lmbake 1` (default) and the map's lightmaps have the expected layout | **1 lightmap read**: `lit = c * baked.rgb * baked.a * k`, clamp |
| `FAST_LMAP` | lmbake off and `r_vita_fastlmap 1` | 3 reads, half precision, cheaper direction weight |
| full | lmbake off | 3 reads (top, bottom, B), `exp()` direction weight, `sqrt` |

Fog is a lerp with per-vertex factors; alpha test and blend flags are uniform branches.

### What is baked, what runs live

| | Default mode (HD MODE off) | HD MODE (`r_vita_quality 1`) |
|---|---|---|
| Environment light (the PC's bounce/ambient, secondary lightmaps) | **Baked** offline by the map compiler, combined once per map into one RGBA texture (`r_vita_lmbake`) | same |
| Static primary lights (sun, spot, omni) and their static shadows | not drawn (primary lightmap dropped) | **Baked** at the map's first HD start into `vitalight/<map>.baked` (Kino: 88 lights, 465,619 texels): 1431 of the 3423 surfaces a primary light reaches need no per-pixel light any more |
| Surfaces still lit per pixel | none | 1992 (Kino): primary-light term from `s_primary` x light colour, x 4-tap PCF shadow map when the light casts, x cookie for spots, + up to 4 grid lights |
| Models (static and dynamic) | light grid ("flat" or grid light, `r_vita_modelgrid`) | per-vertex primary light + 4 nearby lights + probe (`r_vita_hdmodels`), in the vertex program |
| Dynamic shadows | none | shadow map 512x1024 from the nearest shadow-casting spot light and the sun (`r_vita_shadows`) |
| Dynamic lights (muzzle flash, explosions) | `r_dlightLimit` path (~0 draws on Kino, CULLING.md) | same |

### The two "bakes" are different things

1. **`r_vita_lmbake`** - default 1 (registered as a bool defaulting to true **[eboot]**), read at map start. Combines
   the secondary + secondary B pages into one texture per page in video memory and frees the originals. **It runs on
   the user's Vita in both modes**: `gxm: 2 of 2 lightmaps baked in 791 ms, 3072 KB of video memory given back`
   (run 1, Kino; 790 ms exp1, 780 ms FX run) **[hw]**. Not cached: done at every map start (~0.8 s of load time).
2. **`vitalight/<map>.baked`** - HD MODE only. At the first HD start of a map the engine reads `<map>.bin`, bakes the
   static primary lights into texels on a thread ("bo1 light bake"), and writes `<map>.baked` ("BO1LB" + a key of the
   map). Later starts read it. Kino in Vita3K: `baked 88 lights into 465619 texels in 671 ms ... lit surfaces 3423 ->
   1992` on the first start, `read the bake of ... in 261 ms` on the second (file 1,582,171 bytes) **[v3k]**. The
   user's data already holds `zombie_coast.baked` and `zombie_temple.baked` (HD MODE was used on those maps); none for
   Kino.

### `r_vita_quality` reconciled

`r_vita_quality` **is HD MODE** (registered int 0..1, default 0, description "HD MODE (0 off, 1 on: the PC's
lighting; startup ...)"). The converter's "QUALITY HIGH" is the same switch. It is **not** stored in settings.txt: the
settings reader blanks any `+set r_vita_quality` it finds there, and the HD MODE menu item relaunches the app with
`+set r_vita_quality 0/1` (`Sys_RelaunchWith`), which later relaunches carry on **[eboot]**. The `r_vita_worldlight 1
r_vita_hdmodels 1 r_vita_shadows 1` in the user's settings.txt are the HD page's sub-options; they do nothing while
HD MODE is off.

So **every hardware benchmark so far ran with HD MODE off**: the BENCH apps start straight into the map with their
own command line (no `r_vita_quality`), and no hardware log has a single `BO1_WORLDLIGHT` or `shadow map` line. The
note in PERFORMANCE_BASELINE.md ("HD MODE features on") is corrected there. The primary-lightmap baking path
(`.baked`) is activated by `r_vita_quality 1` with `r_vita_worldlight > 0`; `r_vita_lmbake` is unrelated to it.

### Shadow maps

Kino with HD MODE: `gxm: shadow map 512x1024: ready` at start-up, the shadowed light is spot 13 at (-736 -737 379)
radius 800 plus the sun **[v3k]**. With HD MODE off no shadow map is created (all hardware logs) - which is why the
earlier `r_vita_shadows` test (H9) found nothing on Kino. H9's rejection holds for default mode only.

## 2. The renderer options

Defaults from the registrations **[eboot]**; draw counts from the Vita3K scan of 6 fixed Kino views (heaviest-frame
census, `bench_plan cull`, steps `lightscan`), which match hardware counts **[v3k]**.

| Option | Default | Read | What it does | Kino result |
|---|---|---|---|---|
| `r_vita_lmbake` | **1** | map start | one lightmap read instead of three, frees 3 MB VRAM | already on everywhere; picture with 0 the same within ~1 grey level (Vita3K, same views) |
| `r_vita_lmmips` | 1 (dvar) | load | samples lightmaps from mips made at load - **but the mips are only made with the command-line word `bo1_vita_lmmips 1`** | with the word: `0 of 2 lightmaps baked` - **mips and lmbake exclude each other**, so mips cost the 1-read path and 3 MB. Not recommended |
| `r_vita_lmprefetch` | 1 | frame | lightmap coordinates from the vertex program (non-dependent reads) | 0: draws unchanged (GPU-side effect only) |
| `r_vita_fastlmap` | 0 | frame | half-precision 3-read path | **dead code while lmbake is on**: the `BAKED` branch comes first. That is why exp1 measured nothing (H10): it tested nothing. No new test needed |
| `r_vita_worldsort` | 1 | frame | regroups visible opaque world surfaces by material | **0: +35 % draws (287 -> 388), world draws 113 -> 206, batches +38 %**. Essential; CPU ~0.45 ms/frame on the Vita (BO1_WORLDSORT, exp1) **[hw]** |
| `r_vita_worldsortbig` | 1 | frame | same for big lists | 0: -1 % (noise) |
| `r_vita_worldmergekey` | 2 | frame | merges across key fields the Vita ignores | 1: +1 %, 0: +4 % draws. 2 is best |
| `r_lightMap 2` | 1 | frame | (engine debug) | drops the world's lightmapped draws: a measurement, not a lever |

All of these are already at their best values. None needs changing.

## 3. Precombined static lighting: feasibility

Measured on the converted Kino zone **[zone]** (`perf/tools/lighting/world_dump.py`, `world_stats.py`, `vc_stats.py`):
9,141 world surfaces, 338k triangles, 812 materials, 2 lightmap pages.

- **Lighting baked into the diffuse textures (unique texels per surface): not possible.** 469 materials are shared by
  8,798 surfaces (the trim `eb_art_trim_concrete_beveld` alone by 878), 245 materials span both lightmap pages, and 65 %
  of surfaces repeat their texture (UVs span more than one tile). Unique lit texels at the Vita's 128 px tile size
  would need on the order of 150 M texels (~75 MB DXT1 at the median texel density) against 0.24 M lightmap texels
  today. And each surface would need its own texture, which ends material batching - the one thing that drives the
  frame time (section 5).
- **Lighting in vertex colours: loses the shadows.** The area-weighted visible triangle covers 66 lightmap texels;
  55 % of the visible world area lies on triangles covering more than 4 texels. Shadow edges and gradients there
  would disappear.
- **Using the secondary lightmaps as a precomputed cache**: that is exactly what `r_vita_lmbake` already does.
- **Fewer shader reads in default mode**: the world already does 2 reads (diffuse + baked lightmap) and a handful of
  ALU ops per pixel. There is nothing left to remove without changing the look.

## 4. Shaders

Shader modification is possible in principle **[eboot]**: the source is plain Cg text in the eboot's data segment,
patchable like the other string patches, and recompiled on the Vita. Not established: how `shaders.pak` decides that a
cached program is stale (by name only would mean a patched source needs `shaders.pak` deleted). No shader change is
proposed, because the measurements say per-pixel work is not the limit (next section).

## 5. Does any of it matter for speed?

What limits the frame on the user's Vita **[hw]**:
- Quiet scenes are GPU-bound **per draw**: frame ms ~= 17.6 + 0.0185 x draws (CULLING.md); 640x368 vs 960x544
  (2.25x the pixels) cost only ~1.6 %. Pixel and lighting work is not the limiter.
- The horde is CPU-bound on all three cores.

So, per mode:
- **Default mode**: lighting is already a single precomputed read per pixel. No lighting change can move the frame
  rate measurably **[inferred from hw]**.
- **HD MODE**: costs draws, not pixels. Kino, same views **[v3k]**: HD on 370 draws (world 196) vs world lights off
  283 (world 116): **+31 % draws, +36 % batches** from `r_vita_worldlight` (surfaces lit by different primary lights
  cannot share a draw). Shadows: -3 % draws when off (no casters in the empty scan; the horde will differ). HD models:
  no draw cost. By the hardware fit, +87 draws ~ +1.6 ms in the average view, more in the heaviest. The `.baked` file
  already removes 42 % of the per-pixel-lit surfaces (3423 -> 1992).

## 6. Experiments (Kino)

| | Configuration | Status |
|---|---|---|
| A | existing pipeline (default mode: lmbake on) | Vita3K scan done; this is what all hardware runs measured |
| B | "lmbake enabled" | = A (already on). Its opposite, lmbake 0, scanned: same draws, same picture |
| C | other lightmap options | lmmips: disables the bake (rejected); fastlmap: dead under lmbake; lmprefetch, worldsort(big), mergekey: at best values |
| D | precombined static lighting | not feasible (section 3) - not built |
| E | hybrid | HD MODE is the hybrid that exists (baked static lights + live shadows); its cost is draws. Hardware timing app below |

Raw logs: `perf/captures/vita3k/2026-12-09_lighting/` (A = lightscan, B0 = lmbake 0, C = lmmips, HD1 = HD first start
+ hdscan, HD2 = HD cache reuse). Screenshots (game imagery) stay in the project files.

Vita3K note: a corrupted view (world partly missing, sky showing through) appeared in A, B0 and earlier threads alike
- an emulator artefact, not caused by any of these settings.

## 7. Optional hardware app: BO1Z BENCH LIGHT

`BOZB00051`, preset `s17_lighthw` (`+set r_vita_quality 1`, `bench_plan lighthw`), log `ux0:data/bo1zombies/perf_hl.log`.
Starts Kino in HD MODE with the BENCHMARK modifier and times each HD feature against off with the engine's in-run A/B:
idle - world lights 60 s, shadows 40 s, HD models 40 s; full horde - shadows 60 s, world lights 60 s. About 8 minutes.
The first start bakes `zombie_theater.baked` (~1-2 s more loading once). Answers: what HD MODE's world lights and
shadows cost in ms on the Vita, quiet and in a horde. Only worth running if the user plays with HD MODE on.
VPK MD5 `b4d51e5f606b3e4c24d39a33e8e4236c`, bench-mod.zip `4c1ddbcc6e3b58020e497984bbd8c5d5`, project files
`perf-bench/lighting/` (RUN_SHEET.txt).

Vita3K gate (2026-12-10): the whole schedule ran on Kino in HD MODE (shadow map created, world-light bake made fresh in
695 ms, ~35 zombie shadow casters a frame from the sun in the horde), and `analyze_perf.py` reads its 51 A/B switches
into the lever table. One open point for the hardware run: the per-window draw counter at the spawn view moved little
with world lights off (-1 %), while the 6-view scan showed -24 % world-light draws on average - the spawn view has few
primary-lit surfaces. The hardware timing, not the counter, is what the run is for.

## 8. What still needs hardware

- HD MODE cost in ms (the app above). Everything about default mode is settled without it.
- Nothing else: lmbake's 1-read path is already what the Vita runs; fastlmap/lmmips/worldsort conclusions are
  structural.
