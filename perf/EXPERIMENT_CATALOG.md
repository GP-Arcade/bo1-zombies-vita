# Experiment catalog

Updated 2026-12-08 (investigation of the 8-app suite, Vita3K validation, consolidation). Every experiment the project
has built, what it changes, how it was checked, and what is left to learn on the Vita. Vita3K evidence below is
functional only (did the setting take effect, did anything break); no Vita3K timing is used as performance evidence.

Release settings (the release app's command line, also the base of every BENCH preset):
`bo1_zombies 1, bo1_headless_client 1, com_maxfps 60, ragdoll_enable 0, cg_mod_asyncServer 1, sm_enable 0,
r_depthPrepass 0, bo1_mod_ailod 0, r_lodScaleRigid 2, r_lodScaleSkinned 2, r_gfxopt_dynamic_foliage 0`.
`settings.txt` (the in-game options) is read after the command line and wins where both set a dvar: the user's
settings make `r_lodScaleRigid/Skinned` 1, `bo1_vita_res` 960, `r_vita_film` 2.

## 1. The 8-app methodology suite (BOZB00010-17, on hold, superseded by section 3)

All 8 share the release base, `bo1_mod_svfast 0`, `bo1_mod_scriptperf 0` and the 1-cycle benchmark (`bench_cycles 1`).
"Start" = read once at start-up or map start (between-run comparison only). "Frame" = read every frame (in-run A/B
possible).

| App | Changed settings (release -> test) | Read | Subsystem | Expected behaviour | Evidence it applied (Vita3K, 2026-12-08) | Verdict |
|---|---|---|---|---|---|---|
| P1 BOZB00011 | profiler tokens `bo1_frameperf`, `bo1_vita_gputime`, `bo1_mod_svprof`, `bo1_native_prof` (off -> 1) | Start | measurement | reference run | FRAMEPERF / GPUTIME / SVPROF / NATIVE lines every 5 s | **Kept** as the profiling base of LV/LX |
| P0 BOZB00010 | only `bo1_frameperf 1` | Start | measurement | profiler overhead (P1 - P0) | only FRAMEPERF added; BO1_SVHITCH still logged every server frame (20/s) and the release counters every 5 s, so P0 is not zero instrumentation | **Optional**: overhead shifts absolute numbers equally in every app; in-run A/B is unaffected |
| P2 BOZB00012 | P1 + `bo1_vita_finetime`, `enttime`, `fxprof`, `membench` | Start | measurement | deep-dive overhead | EYEPROF / SKELPROF / ENTTIME / FXPROF / MEMBENCH lines | **Dropped** from the hardware suite: a diagnostic, not a decision |
| SF BOZB00013 | `bo1_mod_svfast 0 -> 1` (turns on 6 exact server paths whose own dvar is 0) | Start (map) | server: sector lists, actor move-away, team-move, sentient copy/scan, entity contents | lower server ms in horde; same game state | no log line names svfast; the paths themselves verified separately (section 2) | **Merged** into LX with the explicit dvars |
| SP BOZB00014 | `bo1_mod_scriptperf 0 -> 1` (native rewrites of zombie-script loops) | Start (map) | server script | server script -11 % (exp1), same results | log: `getRunAnimUpdateFrequency rewritten`, `find_flesh crowd loop rewritten` | **Merged** into LX |
| MF BOZB00015 | `r_vita_midflush 128 / 0` in-run (`bo1_abtest`) | Frame | GXM submission (mid-scene vertex kick every 128 draws) | GPU scheduling change, no visual change | flushes/frame 3.46 (128) vs 0.31 (0); dvar echo shows each value | **Merged** into the lever schedule (idle and horde) |
| GX BOZB00016 | `bo1_vita_gpuexp 1`, modes `0,2` (normal / whole frame into a 32x32 corner) | Start | GPU probe | mode 2 fps = the frame rate with almost no pixel work | BO1_GPUEXP lines per mode; screenshots: mode 2 black except a 32x32 corner, then back to the normal picture (t135/t180 32x32, t225 normal again) | **Optional** 3rd run: bounds what pixel-side savings can give |
| MO BOZB00017 | `bench_noop 0 / 1` in-run (benchmark hold loop off) | Frame (GSC) | benchmark mod | mod overhead | works, but with the hold loop off the horde pushes the player (draws -7 %), so only idle is comparable | **Dropped**: the quiet hold loop already logs 13 lines a run, and the script profiler puts `bench_hold` at 2.1 % of script samples (~0.2 ms of the 50 ms server frame) |

Interactions: SF and SP both act on the server thread and were planned as separate between-run tests, which needs
two extra runs for effects the frame rate may not show at all (server is not the limiter, section 4). P0/P2 measure
overhead that cancels inside every in-run A/B. MF's in-run A/B is valid in any app, so it costs no run of its own.

## 2. Vita3K validation done in this investigation (2026-12-08)

Raw logs: project files `perf-bench/vita3k-evidence/2026-12-08/` (perf log, the game's console, the emulator log,
screenshots). Summaries and the perf logs (gzip) in `perf/captures/vita3k/2026-12-08/`.

| Check | Run | Result |
|---|---|---|
| Live dvar state | `+dvardump` at ~20 s | 3,359 dvars; performance dvars and their values in section 5 |
| GSC can drive the engine's A/B | lever schedule (`bench_plan levers`), 15 min | `SetDvar("bo1_abtest", ...)` from GSC takes effect at the next 5 s window; every switch logged with its commands; the bare dvar name in the command makes the engine echo the value in force (`"r_vita_film" is: "1"`), so each window's real value is in the log |
| midflush switches in-run | same | idle 3.45 -> 0.33 flushes/frame, horde 3.70 -> 0.50 |
| film switches in-run | same | `BO1_FILM on` (film 2) / `BO1_FILM off` (film 1) at each switch |
| ailod switches in-run | same | dvar echo 0/1 each window (the engine logs nothing else for it) |
| shadows | same + `r_vita_shadowdebug 1` run | **nothing to switch**: no `gxm: shadow map ... ready` line in any Vita3K or Vita log (the film pass logs its own `ready` line), no shadow-map inset in the debug view. Removed from the schedule |
| exact server paths | verify mode (`2`) for sectorlist, moveaway, teammove, sentientcopy, entcontents, sentientscan, entboxcache, svtracebox | 0 mismatches: sector lists 4.19 M checks, entity contents 10.5 M, trace box 655 k entities, move-away 32 k calls, team-move 8 k calls. sentientcopy, sentientscan and entboxcache printed no report at all (their reports print on mismatch or at power-of-two counts, so their paths ran rarely or never on Kino): exact by construction, unlikely to matter here |
| script hot spots | `bo1_vita_scrprof 1` + `bench_quit 1` (the dump is written at quit) | 21,638 script samples over 5,811 functions: the top function is 5 % (`find_flesh` 5.2, `zombie_follow_enemy` 4.9, `mixer_event_monitor` (client) 2.9, `meleecombat` 2.8, HUD/hint polling `can_buy_weapon` 2.8, `decide_hide_show_hint` 2.5, ...). No single hot spot |
| server entity loop | `bo1_entclassprof 1` | `script_brushmodel` (275 entities) is the largest class; everything else is small |
| GX return to normal | GX app screenshots | see section 1 |
| LV / LX release gate | the two delivered apps, full plan, `bench_quit 1` | see section 3 |
| Emulator artefacts | all runs, 141 screenshots | 2 frames with missing/floating world geometry, in runs with and without any experimental setting (P2, verify), same spot after the horde: a Vita3K rendering artefact, not attributed to any lever |

## 3. The consolidated hardware package (v2)

`perf/tools/build_suite.py <base.vpk> <out> v2`. One sitting, about 20 minutes, two apps (a third optional):

| App | Title ID | Log | Preset | What it measures | Expected |
|---|---|---|---|---|---|
| LV | BOZB00020 | `perf_lv.log` | `s8_lv` | release settings + profiler, lever schedule: idle: midflush 128/0, film <yours>/1; full horde: ailod 0/1, midflush 128/0 | film 1 lowers idle GPU time (engine note: ~5 ms GPU while the film pass is drawn); midflush and ailod small or none |
| LX | BOZB00021 | `perf_lx.log` | `s9_lx` | LV + exact server paths + scriptperf for the whole run; same schedule | server ms down in horde (scriptperf alone: -11 % script); fps unchanged unless the main thread waits on the server. The in-run levers repeat LV's, a second estimate of each |
| GX (optional) | BOZB00016 | `perf_gx.log` | `s6_gx` | pixel-free probe | how much of the idle frame is pixel work |

Analysis: `analyze_perf.py` detects the lever schedule and pairs adjacent windows inside each lever block (section
"Lever schedule A/B"); LX against LV uses each block's A windows (release values) and the horde windows
(`compare_runs.py`). A between-run difference counts only above ~3 % (one-cycle noise, METHODOLOGY.md).

## 4. Hypotheses, ranked (2026-12-08)

Hardware facts they rest on (run 1, exp1, PCH-1000): idle and sweep are GPU-bound (pixel phase ~22 ms, GPU wait
12-14 ms/frame); 640 -> 960 cost only 1.6 % fps; the full horde is CPU-bound at 29.5 fps (main thread 88 % =
~30.7 ms/frame, server 80 %, 2.83 of 3 cores busy); server frame 36-40 of 50 ms (script 8-9, trace 6-7, snapshot
~4.5, actor 4, anim 4); scriptperf cut script 11 % with no fps change, so the server is not the frame-rate limiter.

| # | Hypothesis | Evidence | Change (route) | Expected benefit | Compromise | Vita3K | Hardware |
|---|---|---|---|---|---|---|---|
| H1 | The film colour pass costs GPU time in GPU-bound scenes | engine's own note: ~5 ms GPU while drawn; idle GPU-bound | `r_vita_film 1` (config: settings) | idle/sweep fps up, possibly 5-15 %; horde ~0 | Kino loses its light colour grade (saturation 0.61-0.75, contrast 1.02): the picture gets slightly more saturated. User's call | switch proven | **LV** |
| H2 | Exact server fast paths free server time | server 36-40 ms of 50 in horde; trace/ents/actors | `sectorlist/moveaway/teammove/sentientcopy/entcontents/sentientscan/entboxcache 1`, `scriptperf 1` (config) | server ms -5 to -15 %, fewer server hitches; fps 0 to +2 % | none (verified exact) | verify 0 mismatches | **LX** |
| H3 | Mid-scene flushes change GPU overlap | GPU limit is per draw/geometry | `r_vita_midflush 0` (config) | ±, small | none visual | switch proven; same draws/frame on both sides (after the analyzer fix in METHODOLOGY.md section 10) | **LV/LX** |
| H4 | Far zombies' per-frame run-animation updates cost CPU | anim 4 ms/server frame | `bo1_mod_ailod 1` (config) | small; most bench zombies are near | far zombies' gait updates at 5 Hz (retail maximum) | switch proven | **LV/LX** |
| H5 | The main thread is the horde limiter | 30.7 ms/frame main in horde | first a breakdown; candidates from the job/actor timers: client packet entities ~3.6 ms/frame (~420 entities), skin/skel jobs, sound worker | unknown until broken down | - | no (timing) | needs a main-thread breakdown, then binary patch: research, not a test yet |
| H6 | GSC polling loops (HUD hints, powerup HUD, debug loop) | script profile: no function above 5 %, polling loops 1-3 % each | patched retail scripts (GSC; Activision files, would need a converter-applied patch) | < 0.5 ms server each; server not the limiter | none | yes (exactness by play) | low priority |
| H7 | Logging costs CPU | ~20 lines/s even in release | binary patch | negligible: buffered (256 KB, flushed each second) | - | - | **rejected** |
| H8 | Lower render resolution / LOD | 640 -> 960 = 1.6 % | config (user settings) | small | visible | - | user's choice, not tested |
| H9 | Zombie shadows cost GPU | - | `r_vita_shadows 0` | none on Kino in default mode | - | no shadow map is created with HD MODE off; with HD MODE on Kino does create one (512x1024, LIGHTING.md) | **rejected for default mode**; HD MODE: app BOZB00051 |
| H10 | Half-precision lightmap path (`r_vita_fastlmap`) | exp1 | config | none measured | - | dead code while `r_vita_lmbake` (default 1) is on: exp1 compared two identical programs (LIGHTING.md) | **rejected** (exp1) |

## 5. Performance dvars in force (dvar dump, Vita3K, user settings, 2026-12-08)

Off: `bo1_mod_ailod, entboxcache, entcontents, moveaway, sectorlist, sentientcopy, sentientscan, sectorsize, scriptperf,
svfast` (all 0). Already on: `boardstill, fixedlinkcache, leafstop, linkcache, moverinfo, moverupdate, snapprio,
sortleaf, svtracebox, tempguard` (1). Renderer: `r_vita_midflush 128, film 2, shadows 1, fastlmap 0, halffx 1,
halffoliage 1, fogcull 4, worldmergekey 2, pretessslot 2048, trilinear 0, probemips 0, quality 0, modelgrid 0`,
`r_dof_enable 1, r_glow_allowed 1, r_gfxopt_water_simulation 1`. AI: `ai_useCheapSight 0,
ai_runAnimUpdateFrequency 0.05, ai_threatUpdateInterval 500`. Read times: `bo1_mod_*` server options at map start
("read when a map starts" in their descriptions); `r_vita_*` every frame (the lever run proves it for midflush and
film); profiler tokens (`bo1_frameperf`, `bo1_vita_gpuexp`, `bo1_vita_scrprof`, ...) are command-line words, not dvars.

## Zombie poly count (2026-12-08, thread "Reduce zombie poly count for speed")

Question: would fewer zombie triangles make the game faster?

- **Share of the load (hardware run 1, full horde, heaviest frame of each window):** zombie bodies, heads and eyes
  are ~38k of ~163k triangles (23 %) and ~62 of ~581 draws (11 %). In idle and sweep (the GPU-bound scenes) there are
  no zombies. In the full horde the GPU waits under 1 ms a frame and is done after ~19 ms of a ~34 ms frame: the
  frame is CPU-bound (main thread ~88 %).
- **Already reduced:** the converter (model_lowpoly.py) leaves out LOD 0 of every non-first-person model, so Vita
  zombies start at the PC game's LOD 1 (body ~1350, head ~530 triangles). `--character-scale` can simplify
  characters further at conversion, but only below their budget (Kino zombies ~1900 triangles are under 2500).
- **Runtime lever:** `r_lodScaleSkinned` (read every frame; the in-game LOD setting writes it together with the rigid
  scale). Vita3K scan (`bench_plan zlod`, `bench_zlod_scan 1`, perf/tools/zlod_tris.py): scale 1, 2, 4 identical
  (~37-39k zombie triangles; every zombie is close in this scene), 8 = ~18-21k (half), 16 = ~8.5-10k. Visible at 8
  and clearly blocky at 16 on the zombies next to the player. `bo1_minlod` switched mid-run changes no triangle count.
- **Mechanism check (Vita3K, functional only):** the CPU skinning jobs (`dobj_skin` + `r_model_skin`, JQTIME) stay at
  ~3 ms/frame whatever the scale, so they do not scale with vertices; the saving would be GPU vertex work only, where
  the horde has slack.
- **Verdict (prediction):** no measurable fps gain in the horde. Hardware proof, optional: app ZL (BOZB00022,
  preset s10_zl, log perf_zl.log): in-run A/B `r_lodScaleSkinned <yours>/8` 120 s then `/16` 60 s. Gain >= 3 % on the
  8 side would overturn the verdict. Evidence: perf/captures/vita3k/2026-12-08/zlod/.

## Culling investigation (2026-12-09, thread "Improve culling for GPU performance")

Full write-up: `CULLING.md`. Vita3K counting scans (`bench_plan cull`, app BOZB00030, `tools/cull_scan.py`) on Kino,
Call of the Dead, Shangri-La (6 views each), Moon and Ascension (spawn view, partial: both maps fast-restart in Vita3K
with the frozen bench player). Hardware fit: frame ms ~= 17.6 + 0.0185 x draws in Kino's quiet scenes.

- **Render distance** (r_zfar, in the menu): Kino 1500 -17 % draws (heaviest view -27 %), COTD 1500 -29 % / 1000 -42 %,
  Shangri-La 1500 -8 %. Screenshots: invisible on COTD (thick fog), grey fog through Kino's far walls from 1500, sky
  holes on Shangri-La already at 2000.
- **Effects**: 27-44 % of draws on every map; the existing knobs (fx_vita_cullsize, fx_drawClouds, offscreen draw)
  remove none; ~10 ms of job CPU a frame in the hardware horde. New lever needed (thinning placed effects).
- **Static models**: Shangri-La 38 % of draws / 51 % of triangles, COTD 21 % / 49 %; LOD scale removes no draw.
- Rejected: r_lodScaleRigid (triangles only), r_portalMinClipArea, r_dlightLimit, fx_vita_cullsize, fx_drawClouds.
- Optional hardware app CL (BOZB00024, preset s12_cl, `bench_plan cullhw`, perf_cl.log): idle r_zfar <yours>/1500 and
  /1000, fx_draw 1/0; horde fx_draw 1/0, fx_enable 1/0, r_zfar <yours>/1500.

## Effects thinning and smart draw distance (2026-12-09, thread "Thin effects and tune per-map render distance")

Details and results: `EFFECTS_AND_DISTANCE.md`; logs `captures/vita3k/2026-12-09_effects/`.

- Built: modifiers EFFECTS: MODERATE / AGGRESSIVE (client-side pausing of distant and doubled-up ambient effects,
  10 categories, gameplay effects never touched) and SMART DRAW DISTANCE (r_zfar by map: Call of the Dead 1000, Kino
  1500 with a dark fade, Shangri-La ALL), both locked against settings.txt by `maps/perflock/_perflock.gsc`.
- Found: settings.txt (the Options menu) is applied after the command line and beats presets and modifier args;
  earlier hardware runs ran with the user's menu LOD/resolution, not the presets'. Check the echoed values.
- Rejected: static-model cull distance in the zone (the Vita renderer ignores it), LOD bias/scale for draw count.
- Hardware app: FX, BOZB00040, preset `s15_fxhw`, `bench_plan fxhw`, log `perf_fx.log` (needs BENCHMARK + SMART
  DRAW DISTANCE ticked). Vita3K gate: see `EFFECTS_AND_DISTANCE.md` section 7. Not hardware-tested yet.
