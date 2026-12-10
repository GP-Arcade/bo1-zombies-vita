# Optimization history

No optimization kept yet. Baseline: run 1 (2026-12-08, PERFORMANCE_BASELINE.md). The user approved starting with one
baseline run (2026-12-08), so the baseline's run-to-run spread comes from its 3 cycles (1 to 3 %).

## Experiment 1 (run 2026-12-08, `perf/captures/2026-12-08_exp1`)

`bo1zombies-BENCH-exp1.vpk` (preset `x1_fastlmap_ab_scriptperf`, VPK MD5 `5a12e50a10391681514273efb88c64db`, same
eboot `5661ddc0...`). One run of the standard BENCHMARK scenario tests two independent changes:

| Lever | Why (evidence) | How it is measured | Risk |
| --- | --- | --- | --- |
| `r_vita_fastlmap 1` (default 0): world lightmap shading in half precision with a cheaper direction weight | idle and sweep are GPU-bound with 19 to 22 ms of pixel work, and the world surfaces fill most of those views | **Within the run**: `bo1_abtest "r_vita_fastlmap 0\|r_vita_fastlmap 1"` switches every 5 s window (`ab A` against `ab B` rows), which cancels drift | Slight lighting change on world surfaces, to be judged by eye (it would show as a lighting change every 5 s) |
| `bo1_mod_scriptperf 1` (release 0): the author's native rewrite of zombie-script crowd loops (`get_enemy_count`, `find_flesh` crowd count) "with the same result" | the horde is CPU-bound (3 cores ~93 %); GSC script is the largest server cost (8.3 of 37.8 ms) | **Between runs**: exp1's `ab A` windows (fastlmap 0, as in run 1) against run 1, mainly horde and horde+sweep server ms, main/server CPU and fps; the log's `bo1_mod_scriptperf: ... rewritten` lines show whether it applied on Kino | The author calls it exact. The A/B is between runs, so only changes clearly above the 1 to 3 % cycle spread count |

Keep a lever only if it is a clear gain in its target scenes with no visible or gameplay regression.

Each entry will record: the hypothesis and the profiling evidence behind it; the change (dvar setting, `cmdline.txt`
option, GSC change, or eboot binary patch with its script); the build identifier; before and after captures (folder
names in `perf/captures/`, same scene, at least three runs each, or one `bo1_abtest` run); the measured difference
with its spread; visual and gameplay checks; and the decision (kept or reverted). Changes are kept only when the
measured benefit is clearly larger than the run-to-run spread, with no visual or gameplay regression. The release VPK
changes only after a kept change has been confirmed on hardware.

Candidate levers already in the engine (switchable, so they can be A/B tested without patching): the `r_vita_*`
renderer options and `bo1_mod_*` / `cg_mod_*` server and client options
(`perf/reference/dvars_sprint_circle_eboot.txt`). For example `r_vita_midflush`, `r_vita_halffx`/`halffoliage`,
`r_vita_fogcull`, `bo1_mod_ailod` (0 in release), `bo1_mod_svfast` (0 in release), `bo1_mod_scriptperf` (0 in
release). Their effects are unmeasured until the baseline exists.

**Result (details: `perf/captures/2026-12-08_exp1/NOTES.md`).** `r_vita_fastlmap`: no effect, **rejected**.
`bo1_mod_scriptperf 1`: server script -11 %, server frame -3.9 %, frame rate unchanged within noise. **Kept in the
experiment presets** (not in the release). Side finding: the 640 -> 960 resolution change cost about 1.6 % fps, so the GPU
limit is per-draw or geometry, not pixels.

## Experiment 2 (built 2026-12-08, waiting for the hardware run)

`bo1zombies-BENCH-exp2.vpk` (preset `x2_midflush_ab_svfast`, VPK MD5 `40627bf666f37116765232667854da5b`). The
reference is experiment 1 (same 960 settings, scriptperf 1).

| Lever | Why | Measured by | Risk |
| --- | --- | --- | --- |
| `r_vita_midflush 0` against the default 128 (a GXM mid-scene flush every 128 draws, about 730 a 5 s window, ~0.5 ms/frame CPU) | the GPU limit is per-draw or geometry, so when vertex work starts may matter. No visual change | within the run: `bo1_abtest "r_vita_midflush 128\|r_vita_midflush 0"` | none visual; possible parameter-buffer pressure without flushes |
| `bo1_mod_svfast 1` (release 0): the author's exact server fast paths (sector list, move-away, team-move, sentient copy, entity contents, sentient scan) | horde server frame 36 ms of 50 (traces 6.2, actors 3.9 ms) | between runs against experiment 1's ab A windows | the author calls them exact, with verify modes |

Exp2 runs in quick mode (`+set bench_cycles 1`): one 240 s cycle, about 5 minutes including the load.
Single-cycle noise, measured from the exp1 fastlmap A/B (a lever with no real effect), as A/B fps difference per cycle:
idle -0.4/+0.6/+0.5 %, sweep -0.8/-1.2/-1.9 %, horde +0.3/+1.4/+2.0 %, horde+sweep -2.8/-2.5/-0.8 %.
So one in-run A/B cycle resolves effects of about 3 % or more. Smaller effects need 3 cycles.

**Status 2026-12-08 (methodology review).** Experiment 2 mixes two levers (midflush in-run, svfast and scriptperf
for the whole run), so it cannot attribute a between-run change to svfast or scriptperf. It is superseded by the
isolated test suite (BENCHMARK_PROTOCOL.md, "Methodology test suite"): SF (svfast only), SP (scriptperf only), MF
(midflush A/B at release settings), each against the P1 reference. The exp2 VPK is unchanged (MD5 above) and still
valid as a first hardware check of the 1-cycle mode and of midflush with svfast and scriptperf on; if it is run, its
log is analysed too. Experiment 1's scriptperf result was a single between-run comparison (run 1 against exp1's A
windows, different resolutions); SP repeats it in isolation. No lever is kept until the suite confirms it.

## Investigation and consolidated package v2 (2026-12-08)

The user paused the 8-app suite and asked for an investigation first. Results (EXPERIMENT_CATALOG.md):
- Every suite setting was decoded and checked in Vita3K for whether it really applies. midflush, film and ailod
  switch at run time; svfast/scriptperf and the other `bo1_mod_*` server options apply at map start;
  `r_vita_shadows` has nothing to switch on Kino (no shadow map is ever created) and is rejected for Kino.
- The exact server paths pass their own verify modes in Vita3K with 0 mismatches over millions of checks.
- The script profiler shows no GSC hot spot (top function 5 % of script samples), so GSC rewrites are low priority.
- The 8 apps are replaced by 2 (LV, LX) plus an optional GX: one GSC-driven lever schedule per run, LX adding the
  exact server paths and scriptperf for the whole run. Built 2026-12-08, Vita3K release gate in
  EXPERIMENT_CATALOG.md section 2. **No lever is kept yet**; the first decision expected from LV is the film pass
  (a visible trade-off the user decides on).

## Lighting investigation (2026-12-09, perf/LIGHTING.md)

Question: can more static lighting be precomputed to cut runtime work without changing the look? Result: **no new
lever, nothing changed in the release path.**
- Default mode (HD MODE off - the mode of every hardware run so far) already draws the world with one precomputed
  lightmap read per pixel: `r_vita_lmbake` defaults to 1 and ran on the Vita in every log (`2 of 2 lightmaps baked in
  791 ms, 3072 KB of video memory given back`). Per-pixel work is not the limiter (640 -> 960 cost 1.6 %).
- `r_vita_quality` is HD MODE itself (relaunch-only, never from settings.txt). The earlier "HD MODE features on" in the
  baseline was wrong; corrected.
- Exp1's `r_vita_fastlmap` result is explained: that path is compiled out while lmbake is on, so exp1 compared two
  identical programs. `bo1_vita_lmmips 1` turns the bake off (`0 of 2 lightmaps baked`): rejected.
- Batching switches confirmed at their best values (Vita3K Kino scan): worldsort 0 = +35 % draws, mergekey 0 = +4 %.
- Precombined lighting in diffuse textures or vertex colours: not feasible on Kino's data (shared, tiled materials;
  55 % of the visible area would lose lightmap detail in vertex colours).
- HD MODE: Kino creates a shadow map there (512x1024) and its world lights add ~31 % draws (Vita3K). Its static
  lights are already baked and cached (`vitalight/<map>.baked`: first start 671 ms, later 261 ms in Vita3K).
  Optional hardware app BO1Z BENCH LIGHT (BOZB00051, `perf_hl.log`) times each HD feature in-run.
