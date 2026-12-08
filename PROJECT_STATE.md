# Project state

Updated 2026-12-08.

## Builds

| Build | Title ID | What | Evidence level |
| --- | --- | --- | --- |
| Upstream 1.0 release VPK | BOZM00001 | Voyd282 release (VPK MD5 `97d89853...`, eboot `dfe0bbdf...`) | Upstream |
| **Sprint on Circle** (current baseline) | BOZM00001 | Eboot binary patch (`patch_sprint_circle.py`, eboot MD5 `42b85f135813c96b7a701e44d94fb348`), kept in the project files, `sprint-circle/` | **Physical Vita: works (user, 2026-12-08)** |
| Zombie Hits 2 to 5 modifiers | n/a (GSC) | PR #1, `converter/data/vita/mods/zombiehits*` | Not hardware-tested |
| **BENCH** (profiling build) | BOZB00001 | The Sprint-on-Circle eboot with 3 path strings changed (command line from `app0:bench/cmdline.txt`, log `bo1_perf.log`) plus profiling presets. `perf/tools/make_bench_vpk.py`, eboot MD5 `5661ddc0f68928900945b01366b2dd03`, VPK MD5 `6eeabd78c7ec19993707d9938cc76c55` (p1_standard) | Builds reproducibly; Vita3K boots it and engine init reaches the game-data load; **not yet run on hardware** |
| **BENCHMARK modifier** | n/a (GSC) | `perf/bench/mod/bench`: fixed 3-cycle scene timeline | Not compiled or run anywhere yet (no GSC compiler in the cloud; the engine compiles it at map load) |

## Performance engineering phase

Directory `perf/`:
- `TOOLCHAIN_MANIFEST.md`: environment, VitaSDK/vitaGL/Vita3K versions, tools evaluated (including VitaDebugger)
- `PROFILING_ARCHITECTURE.md`: the eboot's built-in profiler, the subsystem map, presets, measurement limits
- `BENCHMARK_PROTOCOL.md`: the on-device procedure (install, one modifier, about 15 min hands off, copy one file)
- `PERFORMANCE_BASELINE.md`: empty until the first hardware captures
- `OPTIMIZATION_HISTORY.md`: empty; rules for adding entries
- `captures/`: one dated folder per hardware capture
- `tools/`: `setup_toolchain.sh`, `setup_vita3k.sh`, `verify_toolchain.sh`, `vita3k_smoke.sh`,
  `make_bench_vpk.py`, `analyze_perf.py`, `selftest_analyzer.py`, `fetch_capture.py`, `re/` (eboot strings, xrefs,
  imports, dvars)
- `reference/`: log formats, dvars and imports extracted from the eboot

Verified in the cloud on 2026-12-08: the SDK compiles and links a minimal vitaGL app (stock and speedhack builds) into a VPK;
the BENCH VPK builds byte-identically on repeat; the analyzer parses a synthetic log made from the eboot's own
format strings; Vita3K installs and boots the release and BENCH VPKs up to the game-data load.

## Next

1. The user runs BENCHMARK_PROTOCOL.md three times on the Vita and sends `bo1_perf.log`.
2. Decode, fill PERFORMANCE_BASELINE.md, classify the bottleneck (CPU, GPU, memory, sync), rank candidates.
3. A/B the engine's own switches first (`bo1_abtest`), then binary or GSC changes, one at a time.

## Settled facts

- There is no native source; native changes are made by patching eboot.bin (homebrew FSELF, zlib segments,
  SCE relocations). The game does not use vitaGL; it drives SceGxm directly.
- The game already measures itself in detail. Enabling and reading that is the profiling route, not new hooks.
- Vita3K is for start-up and regression smoke tests only, never for performance. The cloud has no firmware and no game
  data, so Vita3K runs stop at "Could not find zone".
