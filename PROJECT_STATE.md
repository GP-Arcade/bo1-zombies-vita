# Project state

Updated 2026-12-09 (lighting investigation added; earlier sections as of 2026-12-08).

## Builds

| Build | Title ID | What | Evidence level |
| --- | --- | --- | --- |
| Upstream 1.0 release VPK | BOZM00001 | Voyd282 release (VPK MD5 `97d89853...`, eboot `dfe0bbdf...`) | Upstream |
| **Sprint on Circle** (current baseline) | BOZM00001 | Eboot binary patch (`patch_sprint_circle.py`, eboot MD5 `42b85f135813c96b7a701e44d94fb348`), kept in the project files, `sprint-circle/` | **Physical Vita: works (user, 2026-12-08)** |
| Zombie Hits 2 to 5 modifiers | n/a (GSC) | PR #1, `converter/data/vita/mods/zombiehits*` | Not hardware-tested |
| **BENCH** (profiling build) | BOZB00001 | The Sprint-on-Circle eboot with 3 path strings changed (command line from `app0:bench/cmdline.txt`, log `bo1_perf.log`) plus profiling presets. `perf/tools/make_bench_vpk.py`, eboot MD5 `5661ddc0f68928900945b01366b2dd03`, VPK MD5 `1d4b299a0208e33ed15db0f0da433cfa` (p1_standard) | **Physical Vita: installed and ran (run 1, exp1, 2026-12-08)** |
| **BENCHMARK modifier** | n/a (GSC) | `perf/bench/mod/bench`: fixed scene timeline, `bench_cycles` (1 = quick, 5 min), `bench_noop` overhead switch, log-quiet hold loop (2026-12-08) | 3-cycle version ran on the Vita (run 1, exp1); current version runs in Vita3K with the user's game data |
| Test suite v1 (8 apps) | BOZB00010-17 | `perf/tools/build_suite.py`: one app per isolated test (P0, P1, P2, SF, SP, MF, GX, MO) | Vita3K-checked; **on hold, superseded by v2** |
| **Package v2** (LV, LX, optional GX) | BOZB00020, 21 (16) | `build_suite.py ... v2`: GSC-driven lever schedule (`bench_plan levers`), LX adds the exact server paths + scriptperf | Vita3K release gate passed (EXPERIMENT_CATALOG.md); not yet run on the Vita |

## Performance engineering phase

Directory `perf/`:
- `TOOLCHAIN_MANIFEST.md`: environment, VitaSDK/vitaGL/Vita3K versions, tools evaluated (including VitaDebugger)
- `PROFILING_ARCHITECTURE.md`: the eboot's built-in profiler, the subsystem map, presets, measurement limits
- `BENCHMARK_PROTOCOL.md`: the on-device procedure, quick 1-cycle mode, the test suite run sheet, Vita3K pre-flight
- `METHODOLOGY.md`: validation of the benchmark (cycle consistency, A/B balance, mod overhead, metric reliability,
  differences from play, resolution / GPU question)
- `PERFORMANCE_BASELINE.md`: run 1 (2026-12-08)
- `OPTIMIZATION_HISTORY.md`: experiments 1 and 2, the investigation, and their status
- `LIGHTING.md`: the lighting pipeline, what is baked, renderer lightmap options, precombined-lighting feasibility
- `EXPERIMENT_CATALOG.md`: every experiment, what it changes, Vita3K evidence, ranked hypotheses, the v2 package
- `captures/`: one dated folder per hardware capture
- `tools/`: `setup_toolchain.sh`, `setup_vita3k.sh`, `verify_toolchain.sh`, `vita3k_smoke.sh`, `vita3k_gamedata.sh`,
  `vita3k_run.sh`, `make_bench_vpk.py`, `build_suite.py`, `analyze_perf.py`, `compare_runs.py`, `selftest_analyzer.py`,
  `fetch_capture.py`, `re/` (eboot strings, xrefs, imports, dvars)
- `reference/`: log formats, dvars and imports extracted from the eboot

Verified in the cloud on 2026-12-08: the SDK compiles and links a minimal vitaGL app (stock and speedhack builds) into a VPK;
the BENCH VPK builds byte-identically on repeat; the analyzer parses a synthetic log made from the eboot's own
format strings; Vita3K installs and boots the release and BENCH VPKs up to the game-data load.

## Lighting (2026-12-09, `perf/LIGHTING.md`)

- Default mode already draws the world with one precomputed lightmap read a pixel (`r_vita_lmbake`, default on,
  running on the Vita). No lighting lever is left there, and pixel work is not the frame limiter.
- `r_vita_quality` = HD MODE, set only by relaunch. All hardware benchmarks so far ran with HD MODE off.
- HD MODE: static primary lights baked and cached in `main/vitalight/<map>.baked`; Kino creates a shadow map; world
  lights cost ~31 % more draws (Vita3K). Optional hardware app BO1Z BENCH LIGHT (BOZB00051, `perf_hl.log`).
- Precombined lighting (diffuse or vertex colours): not feasible (measured on the Kino zone).

## Next

1. The user runs LV then LX (BENCHMARK_PROTOCOL.md, "Consolidated package v2", one sitting) and sends
   `perf_lv.log` and `perf_lx.log`.
2. Decisions from them: the film pass (visible, the user's call), midflush, ailod, the exact server paths.
3. Main-thread breakdown in the full horde (the frame-rate limiter there) before any native change
   (EXPERIMENT_CATALOG.md H5).

## Settled facts

- There is no native source; native changes are made by patching eboot.bin (homebrew FSELF, zlib segments,
  SCE relocations). The game does not use vitaGL; it drives SceGxm directly.
- The game already measures itself in detail. Enabling and reading that is the profiling route, not new hooks.
- Vita3K is for start-up, crash and functional checks only, never for performance. Since 2026-12-08 it runs the
  BENCH apps into Kino with the user's own game data (project files `bo1zombies.zip.001-003`, never in git) and
  their `libshacccg.suprx`; without that data it stops at "Could not find zone".
