# Profiling architecture

## The finding that decides the design

This repository holds the converter and GSC mods. The native Vita program (`eboot.bin`) has no public source. The
audit of the eboot (Sprint-on-Circle build, MD5 `42b85f13...`) showed that **the engine already contains a
comprehensive measurement system** written by the port's author, switched off in normal play. The eboot has 800+ log
format strings: `perf/reference/bo1_log_formats.txt`. Its control dvars are in
`perf/reference/dvars_sprint_circle_eboot.txt`.

So the profiling build does **not** add a new profiler. Wrapping new hooks around a closed binary would duplicate
measurements the engine already makes from the inside, with better access, and would cost more. Instead:

1. **BENCH app** (`perf/tools/make_bench_vpk.py`). It is the hardware-verified eboot with three strings changed: the
   command line comes from `app0:bench/cmdline.txt` inside the VPK, and the log goes to `bo1_perf.log` /
   `bo1_perf.prev.log`. Title ID `BOZB00001`, so it installs next to the release (`BOZM00001`) without touching it.
   It uses the same `ux0:data/bo1zombies` game data, `settings.txt` and `shaders.pak`. Its command line is the
   release `cmdline.txt` plus the profiling switches below.
2. **BENCHMARK modifier** (`perf/bench/mod/bench`, GSC). It runs a fixed timeline in level time with the player held
   still in god mode: idle, view sweep, a round 15 horde, and horde plus sweep, three cycles.
3. **PC analyzer** (`perf/tools/analyze_perf.py`, stdlib only). It decodes every `BO1_* {json}` line into per-type
   JSONL, writes a per-window CSV, and builds per-phase and per-cycle summaries. `fetch_capture.py` pulls the files
   over VitaShell FTP into a dated capture folder.

## Low overhead by construction

- The engine aggregates in memory and prints **one line per subsystem per 5 s window**. There is no per-frame I/O.
- The log is a plain file written with `sceIoWrite` (seen in the log function `0x8103cfc8`). At start-up, lines
  are held until the file opens (in Vita3K the file opened only after the error, yet held all earlier lines).
- The timeline report (`BO1_TL_BEGIN {"entries","dropped"}`) has its own **dropped-event counter**.
- The profiler's own cost is **measured, not assumed**: presets P0 (frame pacing only), P1 (standard) and P2
  (detailed) run the same scenario. The difference in frame time between P0 and P2 is the instrumentation cost.

## Presets (`perf/bench/presets/`, swap into `ux0:app/BOZB00001/bench/cmdline.txt`)

| Preset | Adds to the release command line | Intent |
| --- | --- | --- |
| p0_minimal | `bo1_frameperf 1` | Frame pacing only, the reference for overhead |
| **p1_standard** (shipped) | + `bo1_vita_gputime 1`, `bo1_mod_svprof 1`, `bo1_native_prof 1` | GPU timing, server-frame breakdown, native renderer subsystem times |
| p2_detailed | + `bo1_vita_finetime 1`, `bo1_vita_enttime 1`, `bo1_vita_fxprof 1`, `bo1_vita_membench 1` | Fine timing, entity and effects profiles, a memory-bandwidth test at start-up |

`bo1_frameperf N` is found by the engine with `strstr` on the command line and read with `atoi`. Every one of the
four places that reads it only tests for "not 0" (checked in the disassembly). The `bo1_vita_* 1` switches are also
`strstr` tokens read at start-up. What each P2 switch prints is not established yet; the first P2 capture will show
it.

## Subsystem map (from the binary) and where each one is measured

Status: **F** = format string present in the eboot; **G** = the gating flag was checked in the disassembly;
**?** = expected from names and descriptions, to be confirmed by the first device log.

| Subsystem (as it exists in this engine) | Measured by (log line) | Switch | Status |
| --- | --- | --- | --- |
| Main loop, frame pacing: frames, fps, p50/p99/max frame ms, frames over 16.7/33 ms, hitches | `BO1_FRAMEPERF` every 5 s | bo1_frameperf | F, G |
| Frame target | `com_maxfps 60` in the release `cmdline.txt`, so the budget is **16.67 ms**. The README reports 25 to 50 fps on hardware | none | from source data |
| First frames after load (p50/p95/p99, over 20/33 ms) | `BO1_FRAMEFIRST` | bo1_frameperf | F, ? |
| A single slow frame broken down: server, pre, client, script, spin, rest ms | `BO1_FRAMEHITCH`, `BO1_SVHITCH`, `BO1_CLIENTHITCH` | bo1_frameperf | F, G (SVHITCH) |
| Presentation / sync wait | `present_ms_max`, `gpu_wait_ms` (FRAMEPERF / GPUEXP) | bo1_frameperf | F |
| GPU execution time (vertex done, pixel phase, done; max) | `BO1_GPUTIME`, `gpu_ms_*` in FRAMEPERF | bo1_vita_gputime | F, ? |
| Listen server (game logic, AI, physics, collision): frames, max ms, frames over 25/50 ms, sum | `sv_*` in FRAMEPERF; breakdown every 5 s | bo1_mod_svprof | F, ? |
| Client game (cgame): median/p99/max ms, CPU ms | `BO1_CLIENTPERF` | bo1_frameperf | F, ? |
| Threads: CPU ms per thread per window | `BO1_THREADCPU` | bo1_frameperf | F, ? |
| System load: `sys_busy_pct`, `proc_pct` | FRAMEPERF | bo1_frameperf | F |
| Render back end stages | `BO1_RBTIME {"stage_ms":[...]}` | ? | F, ? |
| Draw submission: material batch, technique, setup pass, object args, prim args, draw indexed (calls and µs per call) | `BO1_RBDRAW` | ? | F |
| Draw counts by kind (D3D9 layer calls) | `BO1_D3DCOUNT` | ? | F |
| Native renderer lists: draws, instances, µs per list | `BO1_NATIVE` (text and JSON) | bo1_native_prof | F, ? |
| Heavy-frame census: draws, triangles, vertices, materials | `BO1_HEAVYFRAME`, `BO1_HEAVYTRIS` | ? | F |
| Draw-cache, instancing, static-model lists, world merge and sort, pretess, mid-scene flushes | `BO1_DRAWCACHE`, `BO1_INSTANCING`, `BO1_SMLISTS`, `BO1_WORLDMERGE`, `BO1_WORLDSORT`, `BO1_PRETESS`, `BO1_MIDFLUSH` | r_vita_* | F |
| Visibility (portal walks, cells) | `BO1_DPVS` | ? | F |
| Job queue: wait calls, wait ms, sleeps, worker job ms | `BO1_JQSPIN2` | ? | F |
| Skeletal animation and eye/pose | `BO1_SKELPROF`, `BO1_EYEPROF` | ? | F |
| Effects | `BO1_FXPROF*` | bo1_vita_fxprof | F, ? |
| Entities (lerp, effects) | `BO1_ENTTIME` | bo1_vita_enttime | F, ? |
| Sound mixer: busy, lock, decode %, voices | `BO1_SOUNDMIX` | ? | F |
| Script VM (GSC) | `BO1_SCRPROF`, `BO1_SCROP`, `BO1_SCRVARS` | bo1_script_profiler | F |
| Memory: available MB (min/max per window) | `avail_mb` in FRAMEPERF | bo1_frameperf | F |
| Memory: zone pool, user memory, big allocations | start-up lines (`PMem_Init`, `VirtualAlloc ... KB`) | always | seen in Vita3K |
| Memory bandwidth (memcpy write/read MB/s) | `BO1_MEMBENCH` (once at start-up) | bo1_vita_membench | F, ? |
| Asset loading | `BO1_LOADMARK`, `Waited %i msec for asset`, `BO1_OPENFILES` | ? | F |
| Clocks (CPU/bus/GPU/crossbar MHz) | start-up line | always | seen in Vita3K (the game sets 444 MHz CPU) |
| Controlled A/B inside one run | `bo1_abtest "<A>|<B>"` switches every 5 s window; `BO1_ABTEST` marks the phases | bo1_abtest | F |

Architecture facts that matter for interpreting the numbers:
- **Listen server plus client.** Game logic, AI, physics and collision run in the server frame. With
  `cg_mod_asyncServer 1` (release default) the client draws while the server frame is still running. A slow server
  frame may not slow the drawn frame, so read `sv_ms_*` and `ms_p99` together.
- **Job threads** do culling (portal walks, cell merges, static model lists) and index copies. The main and render
  sides wait on them (`BO1_JQSPIN2`).
- **Two renderers:** the D3D9-to-GXM layer and `r_vita_native` (default 1). Many `r_vita_*` switches offer
  `2 = verify` modes. Those are for correctness checks and must not be used in performance runs.
- Metric reliability (exact / estimate / unusable) and the methodology checks: `METHODOLOGY.md`.
- **The CPU/GPU split** has to come from the engine's GPU timing, not from CPU submission time. `BO1_GPUTIME` reports
  vertex-done and pixel-phase times. How they are taken (GXM notifications or something else) is not verified yet.
  Until a second method agrees, treat GPU numbers as indicative.
- **Physics:** `ragdoll_enable 0` in the release. Phys sub-steps exist (`phys_msecstep`). The relevant costs are traces
  and collision inside AI think (`cg_mod_clipbox`, `bo1_mod_svtracebox`, `bo1_mod_entboxcache`).
- **No procedural generation** (BSP maps converted offline). **Asset loading** happens at map start (fastfiles,
  shader compile once into `shaders.pak`); there is no streaming during play apart from sound.

## Hardware measurement limits (stated, not assumed)

- There are no GPU hardware counters (shader cycles, cache misses) for homebrew. GPU time comes only from the
  engine's timing.
- CPU clock: the start-up log prints the clocks the game set. There are no temperature or thermal sensors in this
  data; a thermal slowdown would show only as drift between cycles 1 and 3.
- The engine reports 5 s windows, not single frames. P95 per window is only in `BO1_FRAMEFIRST`; window p50 and p99 are
  the engine's. Single-frame traces need the timeline (`BO1_TL`) or a future taiHEN plugin.

## Remote capture

The engine does not stream logs over the network; its SceNet imports are for the local listen server. Captures are
local files pulled with VitaShell's FTP server (SELECT in VitaShell, then `perf/tools/fetch_capture.py <vita-ip>` on
the PC), or copied over USB. A network logger would mean a taiHEN plugin. Not worth it while 5 s summaries are the
granularity.
