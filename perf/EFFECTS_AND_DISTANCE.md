# Effects thinning, smart draw distance and the settings lock (2026-12-09)

Follow-up to `CULLING.md`. Goal: a visible performance gain from the two levers the culling scan ranked first
(per-map render distance, ambient effects), built as modifiers that pick their values by map, keep them in force, and
can be timed on the Vita in one app. Everything below was measured in Vita3K with the user's game data. Vita3K counts
(draws, triangles, effects seen/updated) match the hardware; Vita3K milliseconds do not, so CPU numbers are given as
shares (%), and draws are turned into hardware milliseconds with the `CULLING.md` fit (~18.5 µs per draw).
Nothing here is hardware-tested yet.

## 1. The benchmark discrepancy: menu settings beat launch arguments (fixed with a lock)

The eboot reads `ux0:data/bo1zombies/settings.txt` (the in-game Options, function near 0x81046d90, path string at
VA 0x8189ae6c) into a buffer that is executed **after** the command line. Every dvar that the Options menu saves
(`r_zfar`, `r_vita_clouds`, `r_lodScaleRigid/Skinned`, `r_vita_film`, `r_vita_hdmodels`, `bo1_vita_res`...) is
therefore silently replaced at every launch, whatever a preset, `cmdline.txt` or a modifier's `args` line set.
Observed: the presets' `r_lodScaleRigid 2` ran as 1; run 1 used resolution 640 and exp1 960 because both apps share
the same `settings.txt`. The Options menu can also change a value during play. (The two write sites, 0x816d8f0e and
0x816dd7ce, fail safely when the file cannot be opened; patching the eboot was not needed.)

Fix (`maps/perflock/_perflock.gsc`, identical copy in each of the three modifiers): the values are set from the map
script, after settings.txt has run, and checked every 0.5 s. Each run writes what was really in force to
`games_mp.log`:

```
BO1_PERFLOCK start map zombie_theater smartdist 1 r_zfar 0 -> 1500 | in force from settings.txt: r_vita_clouds 1 ...
BO1_PERFLOCK restored r_zfar 2500 -> 1500        (something changed it: put back)
BO1_PERFLOCK status t=30050 map zombie_theater r_zfar 1500 fxthin 1 fx: level 1 running 69 of 184 ... | fade kino fog colour 0.08
```

The effects level (`fxthin`) is a dvar of our own that settings.txt never writes, so the modifier's `args` value
stands. Under the BENCHMARK modifier (`bench_plan` set) nothing is enforced, because the benchmark switches the
values itself; it is only logged. Verified in Vita3K (section 7).

## 2. Effects: where the cost is

Census of the ambient effect placements (`createfx`) per map, classified by `perf/tools/fx/fxthin_tables.py` into
10 categories: snow, fauna (insects, bats), light rays, dust, low fog, smoke, water (drips, splashes), sparks,
fire, light glows. Never touched (excluded by name and type): exploders (scripted map events and explosions),
weapons, blood, impacts, perks, Pack-a-Punch, power, teleporters, traps, the box, waterfalls and beams, and anything
spawned by script at run time. Kino 184 managed placements, Shangri-La 302 (+14 looping that cannot be paused late),
Ascension 203.

Kino, 6 views, everything else equal (Vita3K counts; draws = mean heaviest-frame draws):

| Switched off | Draws | Effect CPU (fx jobs) |
|---|---|---|
| rays | -9 % | -17 % |
| low fog | -7 % | -17 % |
| light glows | -7 % | -12 % |
| smoke | -5 % | -19 % |
| dust | -2 % | -11 % |
| fauna | -2 % | -10 % |
| snow, water, sparks, fire | ~0 % | 0 to -10 % |
| all managed ambient effects | -27 % | -77 % |
| every effect hidden (`fx_draw 0`, bound) | -30 % | -25 % (simulation still runs) |

**Is the 8-10 ms effect time processing or submission? Mostly processing.** On the effect job CPU time,
`fx_update*` (particle simulation, spawning) is ~83 % and `fx_draw` (building the draw lists) ~17 %. Hiding every
effect (`fx_draw 0`) removes 30 % of draws but only a quarter of the effect CPU, because the particles are still
simulated. Pausing the placements removes both: the simulation and the draws. There is also a separate GPU and
render-thread cost per draw (~18.5 µs GPU per draw, ~35 µs render-thread per material batch, `CULLING.md`), so the
draws removed count on top of the job time.

What the existing engine knobs do: `fx_vita_cullsize`, `fx_drawClouds`, `fx_mod_offscreenDraw` removed nothing in
the scan (`CULLING.md`); `fx_vita_density` (default 0.5) already halves spawn rates. The engine has no per-effect
maximum particle count dvar; the placement itself is the unit that can be controlled from script.

## 3. EFFECTS: MODERATE / AGGRESSIVE (built)

Client script `clientscripts/fxthin/_fxthin.csc`, started from `_zombiemode_ffotd.csc` (a loose client script in a
mod folder replaces the zone's copy; the retail one is two empty functions). Every 0.5 s it compares each managed
placement's distance to the player with its category's distance, and in places where the same effect is placed
many times close together it keeps one per spacing cell. Out of range: `DeleteFx` (the placement stops spawning;
its live particles die out). Back in range: `PlayFx` again, pre-warmed. 15 % hysteresis stops flicker at the edge.
The level is the dvar `fxthin`: 0 original, 1 moderate, 2 aggressive (100+N one category off, 199 all off, for tests).

| Category | Moderate distance / spacing | Aggressive distance / spacing |
|---|---|---|
| snow | 2000 / 200 | 1200 / 400 |
| fauna | 900 | off |
| rays | 1500 / 250 | 1000 / 400 |
| dust | 1200 / 300 | off |
| low fog | 2000 / 300 | 1200 / 500 |
| smoke | 1500 / 250 | 1000 / 400 |
| water | 1000 | 600 / 300 |
| sparks | 1000 | 600 |
| fire | 3000 | 2000 |
| light glows | 2500 | 1500 / 200 |

Results (Vita3K, 6 views each):

| Map | Level | Running | Draws | Effect CPU |
|---|---|---|---|---|
| Kino | moderate | 69 of 184 | -8 % | -38 % |
| Kino | aggressive | ~40 of 184 | -20 % | -60 % |
| Shangri-La | moderate | | -3 % | -25 % |
| Shangri-La | aggressive | | -11 % | -47 % |
| Ascension | moderate | 134 of 203 | not measurable (see 6) | |
| Ascension | aggressive | ~106 of 203 | not measurable | |
| Call of the Dead | moderate | 93 of 217 | noisy (see 4) | -15 % |
| Call of the Dead | aggressive | | noisy | -48 % |

On the hardware, Kino's effect jobs were ~8 ms a frame idle and ~10 ms in a horde. If the Vita3K shares hold,
moderate frees ~3-4 ms and aggressive ~5-6 ms of job CPU, plus 25-60 draws (~0.5-1 ms GPU) in the views above. The
hardware app (section 8) times exactly this. Screenshots (project files `perf-bench/effects/`): the views are
nearly identical; what goes is distant rays and haze and doubled-up glows.

A first tuning (Kino moderate -2 % draws / -15 % CPU) was too weak and was retuned to the table above.

## 4. Smart draw distance (built)

Modifier SMART DRAW DISTANCE (`smartdist 1`) picks `r_zfar` by map name and locks it (section 1):

| Map | Value | Why |
|---|---|---|
| Call of the Dead (`zombie_coast`) | 1000 | thick fog hides it completely; -29 % draws at 1500, -42 % at 1000 (`CULLING.md`) |
| Kino (`zombie_theater`) | 1500 + dark distance fade | -14 % draws (2000: only -4 %); fog-through-walls fixed, below |
| Shangri-La (`zombie_temple`) | ALL (0) | holes in the jungle from 2000 down |
| other maps | the menu value | not changed |

`smartdist_<map>` overrides one map (e.g. `+set smartdist_zombie_theater 2000`).

**Kino's grey holes.** At 1500 and below, the far end of the long rooms showed grey through gaps. Cause: the
distance fade (`r_vita_distfog`) fades toward the map's fog colour, a light grey (0.64) that Kino never shows because
its fog is thin. Turning the fade off shows black void instead. Fix: the client script sets Kino's volumetric fog
again with the same distances but a dark colour (8 % of the original, `smartdist_fade_pct`), so the cut-off fades
into darkness, as the rooms do. It is re-applied after dog rounds (which set their own fog). Screenshots: the grey
patches are gone, near views are unchanged; with the original colour (64 %) the holes are visible.

**Call of the Dead** (6 views): 1000 removes 57 % of draws (2000: -24 %, 1500: -40 %) and the views look the
same, because the fog already hides everything past ~800 units. Effects are half of this map's draws (`fx_draw 0`
-51 %); all managed ambient effects off -35 %, effect CPU moderate -15 %, aggressive -48 %. The map's weather cycle
(fog rolling in and out) and the boss walking through the spawn make the per-step draw counts noisy (moderate and
aggressive come out -20 % and -10 %, the wrong way round), so only the large changes and the effect CPU are reliable.
The screenshots at the start and end of the scan differ by the fog alone.

## 5. Shangri-La static props

5199 static model instances (226 models). Structural pieces (temple blocks, stone walls, columns, statues, big
rocks: ~1300) are essential. 2426 are clutter: ground vine patches (363), dry brush (196), shrubs (157), pond plants
(148), small rocks (147), brick debris (145+79), hanging vines (100), grass (71+73+71), bolts, spikes. Hiding all
static models (`r_drawSModels 0`, a bound, not a setting) removes 34-37 % of draws and half the triangles.

**Per-object distance: rejected.** The zone stores a cull distance per instance (`GfxStaticModelDrawInst`, 76 bytes,
float at +0), and `perf/tools/smodel_cull.py` can rewrite it per model, per map (clutter x0.6, cap 1800). The test
with **every** distance set to 300 removed no draws in Vita3K: the Vita renderer ignores this field. A per-map
converter setting would therefore do nothing; no experimental build was made. What would work is an eboot patch of
the static-model cull loop, or removing clutter instances from the zone; both were judged not worth the risk now
(the first needs disassembly of the render-thread culling; the second changes what the player sees). `r_lodBiasRigid`
and `r_lodScaleRigid 32` removed no draws either (LOD only changes triangles).

## 6. Ascension: why 1.7x Kino's draws

From the heaviest frames (838 draws vs Kino 509): world surfaces 388 vs 201, models 295 vs 137, effects 153 vs 168,
and 471 distinct materials vs 232. The extra load is **world geometry and static models, drawn with twice as many
materials** (draws cannot be merged across materials), not effects, lights or culling. The static models are 5902
instances, many of them modular pipes and gantries with cull distances of 10,000-21,000 units (always drawn), plus
rubble and brush. It is an open outdoor map, so render distance helps little at the spawn (r_zfar 3000/2000/1500:
no change in the one view the scan could hold). Effects thinning still applies: moderate pauses 69 of 203 placements at the spawn, aggressive ~97; the CPU
share could not be measured cleanly (below).

Vita3K restarts Ascension every 30-60 s (`loadgame_continue`, heap full), which moves the camera between steps, so
the scan's step-to-step draw changes on Ascension are not usable; the scan now resumes after a restart and undoes a
step cut short (`bench_cull_resume`, `bench_cull_undo`). No smart distance entry for Ascension.

## 7. Vita3K validation

- Every scan (Kino x3, Shangri-La, Call of the Dead, Ascension) loaded the map with the modifiers, ran to
  BENCH DONE, and showed no script errors or missing-asset errors from our files. The effects levels log what runs
  (`level 1 running 69 of 184`); switching back to 0 restores the original counts (Kino: 285 vs 286 draws).
- Per-map selection: `BO1_PERFLOCK start map zombie_coast ... r_zfar 0 -> 1000`, `zombie_theater ... -> 1500`;
  Kino's fade status `kino fog colour 0.08`.
- Lock test (release-style run, no benchmark: SMART DRAW DISTANCE + EFFECTS: MODERATE + a test mod that sets
  `r_zfar 2500` 25 s in, as the Options menu would): `BO1_PERFLOCK restored r_zfar 2500 -> 1000` in the same
  half-second, value 1000 two seconds later, and again after the map restarted. `fxthin 1` stayed in force.
- Hardware app BOZB00040 (installed from the VPK, Kino, BENCHMARK + SMART DRAW DISTANCE): smart value 1500 picked
  up, all 7 A/B blocks ran with the right values, the horde reached 23 zombies, BENCH DONE and quit, no errors;
  `analyze_perf.py` reads every block (pair blocks now labelled `fxthin+r_zfar`). Vita3K's fps from that run
  (+4 / +7 / +11 / +17 % idle, +2 / +4 / +10 % horde) is software-GPU timing and says nothing about the Vita; it
  only shows the blocks switch.

## 8. Hardware app: BO1Z BENCH FX (BOZB00040)

One app answers all of it in one run (~12 min, Kino): `make_bench_vpk.py <Sprint-on-Circle VPK> <out> --preset
bench/presets/s15_fxhw.txt --title-id BOZB00040 --title "BO1Z BENCH FX" --log perf_fx.log`, VPK MD5
1ca862ff5f4c80d5fef3a3b9ef57ee38. Tick BENCHMARK + SMART DRAW DISTANCE. `bench_plan fxhw` runs the engine's in-run
A/B (sides swap every 5 s in the same scene, so heat, battery and the menu settings are the same for both):

- idle spawn view, 60 s each: effects original / moderate, original / aggressive, render distance yours / smart,
  combined (original + yours / aggressive + smart);
- round-15 horde (waits for 22 zombies): original / moderate, original / aggressive, combined.

Idle is GPU-bound (draws), the horde CPU-bound (effect jobs), so the two halves separate the GPU and CPU parts of
the gain. Isolation: separate title ID and log; the release app and its data are untouched; the modifiers only act
when ticked. Run sheet: project files `perf-bench/effects/RUN_SHEET.txt`.

## 9. Rejected or parked

- Static-model cull distance in the zone: ignored by the Vita renderer (section 5).
- LOD bias/scale for draw count: no draws removed.
- `fx_vita_cullsize`, `fx_drawClouds`, offscreen effect knobs: no draws removed (`CULLING.md`).
- Hiding effects with `fx_draw 0`: removes draws but keeps the simulation and hides gameplay effects; bound only.
- Locking through `cmdline.txt` or a modifier's `args`: overwritten by settings.txt (section 1).
- Grey distance fade on Kino and fade off: grey holes / black void (section 4).
- Late-start loop effects (Shangri-La's 14 `loopfx`): cannot be paused after the map starts them; left alone.

## Files

- Modifiers: `converter/data/vita/mods/smartdist` (master), `fxmoderate`, `fxaggressive` (sync with
  `perf/tools/fx/sync_mods.sh`). Shared: `maps/perflock/_perflock.gsc`, `clientscripts/fxthin/*`,
  `clientscripts/perflock/_smartdist_cl.csc`, `clientscripts/_zombiemode_ffotd.csc`.
- Tools: `perf/tools/fx/fxthin_tables.py` (classification), `fx_scan.py` (effect CPU per step),
  `heavy_breakdown.py`, `perf/tools/smodel_cull.py` (rejected route, kept for the record).
- Bench: `bench_plan cull` step sets `fxcat`, `fxlvl`, `kinovis`, `mapvis`, `ascscan`; `bench_plan fxhw`;
  presets `s13_fxscan`, `s14_kinovis`, `s15_fxhw`.
- Logs: `perf/captures/vita3k/2026-12-09_effects/`.

## 10. Testing the modifiers on the Town build (2026-12-14)

Town currently replaces the world in Nacht der Untoten, so the engine's `mapname` remains `zombie_cod5_prototype`.
The original smart-distance profile had no entry for that map and therefore intentionally left `r_zfar` unchanged.
The SMART DRAW DISTANCE modifier now supplies `smartdist_zombie_cod5_prototype 1500` as a diagnostic override.
This should make the far-distance cutoff obvious while exploring Town; 1500 is a test value, not a tuned final setting.
The log should report `smartdist 1`, `r_zfar <previous> -> 1500`, and then `applied r_zfar 1500`.

To test the Town build, select **FREE ROAM + SMART DRAW DISTANCE + exactly one EFFECTS modifier**. Select
EFFECTS: AGGRESSIVE for the strongest ambient-effect test. FREE ROAM alone does not enable either performance
modifier. The FX script reports `fxthin_status` as `level N running X of Y`; `Y=0` or `no placed effects` means
there were no recognised placed ambience emitters to manage on that map. This affects only matching placed ambient
FX, not Town's imported world surfaces or props.

Neither SMART DRAW DISTANCE nor EFFECTS thinning is an EBOOT patch. They are GSC/CSC mods loaded from the
`mods/` search path; the existing EBOOT already supplies the script VM and dvar interface. A new VPK is not needed
to ship or test these script changes: the converted `ux0:data/bo1zombies/mods/` files must contain the updated
modifier definitions and scripts. The separate feature the user originally requested—culling geometry outside the
camera view or improving Town's spatial visibility—is not implemented by these two modifiers. The current Town
builder still assigns every generated surface to each of its seven visibility cells. Static-model per-instance cull
distance was tested and found to be ignored by the Vita renderer (section 5); a native EBOOT culling-loop patch has
not been implemented.
