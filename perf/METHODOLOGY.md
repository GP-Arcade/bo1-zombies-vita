# Benchmark methodology validation (2026-12-08)

This answers the user's 2026-12-08 methodology brief: how far the BENCHMARK scenario and the engine's profiler can be
trusted, and what was changed so that comparisons are isolated and reproducible. Data: run 1
(`captures/2026-12-08_run1`, 3 cycles, res 640) and experiment 1 (`captures/2026-12-08_exp1`, 3 cycles, res 960),
re-analysed with the new `tools/analyze_perf.py`. Items marked **(hardware pending)** need the test suite below.

## 1. Which settings can be compared within one run

An in-run A/B (`bo1_abtest "<A>|<B>"`, console commands, `,` between several) only works for settings the engine
reads every frame. From the eboot's own dvar descriptions (`reference/dvars_sprint_circle_eboot.txt`):

| Setting | When it is read | Comparison |
| --- | --- | --- |
| `r_vita_midflush` | every frame | in-run A/B |
| `bo1_mod_svfast` (sets sectorlist, moveaway, teammove, sentientcopy, entcontents, sentientscan) | "read when a map starts" | between runs |
| `bo1_mod_scriptperf` | rewrites scripts at load ("rewritten" log lines) | between runs |
| `bo1_vita_res` (resolution) | "read at startup" | between runs; `bo1_vita_gpuexp` mode 2 is the in-run pixel probe |
| profiler switches (`bo1_frameperf`, `bo1_vita_gputime`, `bo1_mod_svprof`, `bo1_native_prof`, ...) | command-line tokens at start | between runs |
| `bench_noop` (benchmark mod) | every 0.05 s by the mod | in-run A/B |

`bo1_mod_svab` (the author's in-run A/B of server options) exists, but its bit meanings are only in the
unpublished source; not used.

## 2. Is the workload the same from cycle to cycle?

Spread = (max - min) / mean over the 3 cycles of run 1 (exp1 is similar):

| scene | fps | zombies | script ms | draws/frame | triangles (heaviest frame) | effects updated/frame | GPU pixel ms |
| --- | --- | --- | --- | --- | --- | --- | --- |
| idle | 1.3 % | 0 | 1.5 % | 1.3 % | 1.9 % | 0.2 % | 0.4 % |
| sweep | 1.8 % | 0 | 1.0 % | 3.1 % | 2.1 % | 3.8 % | 3.2 % |
| horde (whole scene) | 3.5 % | **12.1 %** | 10.1 % | 3.1 % | 4.9 % | 1.8 % | 4.4 % |
| hordefull (new, see below) | 3.3 % | 2.1 % | 3.1 % | 4.4 % | 6.2 % | 0.8 % | 5.6 % |
| horde + sweep | 2.2 % | 1.3 % | 5.6 % | 1.4 % | 2.2 % | 0.8 % | 2.7 % |

Findings:

- **The horde scene is a ramp, not a steady state.** Zombies go from 0 to 24 over its first ~60 s and only the last
  ~15 to 20 s are at the 24-zombie cap, so its average depends on spawn timing (12 % zombie-count spread). The analyzer
  now also reports **`hordefull`**: the horde windows with at least 22 zombies (server count). That is the steady,
  CPU-bound worst case: 29.5 fps, 62 % of frames over 33 ms, main thread 87 % busy, GPU-wait under 1 ms per frame.
  The `horde` row is kept for comparison with older captures. The benchmark timeline itself is unchanged so that
  runs 1 and exp1 stay comparable.
- Horde + sweep is steady (23 to 24 zombies throughout).
- Particle work (effects elements updated per frame) is the most repeatable quantity (under 1 % in idle and hordes).
- Within-run fps spread across cycles: 1.3 % (idle) to 3.5 % (horde).

## 3. In-run A/B: the sweep scene is not balanced

`bo1_abtest` alternates every frameperf window (5 s of wall time). The sweep turns the view every 10 s of level
time. The two clocks drift apart (level time slows under load), so a window can straddle a view change and the A and
B sides do not see the same mix of views. In exp1 (where the lever, `r_vita_fastlmap`, did nothing measurable),
B windows drew 5.7 % more draws per frame than A windows in the sweep, with a wide interval (-12 to +24 %).

So: **judge in-run A/B results on idle and horde / hordefull** (the two sweep scenes have wide intervals because
of the view mix), and check the workload rows (draws, zombies) first. The analyzer now prints a **paired A/B table**: every two adjacent windows of the same scene with opposite
sides form a pair, B - A is averaged over the pairs (cancels slow drift) and a 95 % interval is given (widened by
sqrt 2 because adjacent pairs share windows). For exp1 (3 cycles, no real effect), the fps intervals were:
idle +-0.8 %, horde +-1.6 %, horde + sweep +-4.2 %, sweep +-4.6 %. With 1 cycle they are about 1.7 times wider
(idle +-1.4 %, horde +-2.8 %).

## 4. Benchmark modifier overhead

- Found: the mod's 0.05 s hold loop called `SetPlayerAngles` every time, and the engine logs a `SetClientViewAngle()`
  line for each call: **14,950 log lines per 13-minute run (18 a second)**, all written to the memory card by the
  log thread. Fixed 2026-12-08: the loop now sets the view and position only when they are off by more than
  0.5 degree / 1 unit, and refills health only when it is below the maximum. The analyzer counts these lines
  (`Benchmark mod log lines` in summary.md) so the fix can be confirmed on hardware.
- Upper bound from the data: in the idle scene (no zombies) all server script work, the mod's loop included, is
  1.9 ms per 50 ms server frame (server thread 27 % busy). Most of it is the zombie-mode scripts that run anyway.
- Direct measurement **(hardware pending)**: suite app MO switches `bench_noop 0|1` every 5 s; with 1 the loop only
  waits. Controls stay frozen and god mode stays on. Read **idle only**: in Vita3K the horde windows with the loop off
  drew 7 % fewer draws per frame (zombies push the player once nothing holds him in place, so the view changes),
  which makes the horde comparison unfair; in the sweeps the view stops turning. Check the draws row before
  trusting the idle result too.

## 5. Differences from natural gameplay

The benchmark is a controlled load test, not a play session. Not exercised or different:

- the player never moves, shoots, reloads, aims or switches weapons (no muzzle flash, tracers, impact effects,
  weapon animations, recoil, hit markers, view bob);
- zombies are never killed during a scene (no death animations, gibs, blood, ragdoll is off in this port anyway,
  power-ups, points, round transitions, barrier rebuilding);
- all zombies converge on one fixed spot and press against the player (god mode), which concentrates collision,
  path and trace work around the player; in play they are spread over the map and the player keeps moving;
- one map (Kino der Toten), one position, six fixed view directions; no streaming of new areas, no doors or power;
- the round is forced to 15 with at most 24 active zombies (the engine's active cap); later rounds only change
  zombie health and speed, not the count on screen;
- no user input (touch, gyro), no audio from shooting (the mixer thread is lighter).

So the scenes measure rendering of fixed views and the AI/server cost of a full crowd. They do not measure the
cost of combat effects or traversal; a separate free-play capture (`analyze_perf.py --no-timeline`) is needed for that.

## 6. Which metrics are reliable

| Metric | Source | Status |
| --- | --- | --- |
| fps, frames, p50, p99, max frame time, frames over 16.7 / 33.3 ms | `BO1_FRAMEPERF`, per 5 s window | exact (engine-measured) |
| **p95** per scene | rebuilt from each window's exact points, pooled | **estimate**; checked against the engine's exact whole-run p95 (`BO1_FRAMERUN`): +1.2 % (run 1), +2.0 % (exp1) |
| server frame ms, script / trace / actor / builtin ms, zombie count | `BO1_SVPROF`, per 5 s | exact (server-thread timers) |
| thread CPU % (main, render, server, jobs) | `BO1_THREADCPU` | exact (OS thread times) |
| draws per frame, world draws, mid-scene flushes, pretess GPU waits | text counters (`gxm: frame`, `BO1_WORLDMERGE`, `BO1_MIDFLUSH`, `BO1_PRETESS`) | exact counts |
| triangles | `BO1_HEAVYFRAME` | heaviest frame of the window only, not an average |
| GPU vertex / pixel / done ms | `BO1_GPUTIME` (`bo1_vita_gputime`) | engine-measured phase durations of a tile-based GPU, method undocumented: **relative indicator**, not GPU busy time |
| GPU-wait ms per frame | `BO1_RBTIME` stage 12 | render-thread wait for the GPU: good indicator of GPU-bound frames |
| `gpu_ms_*`, `present_ms_max`, `avail_mb`, `first` in FRAMEPERF; `BO1_D3DCOUNT`; `ACTORTIME.script_ms` | | always 0 in this build: **not usable** |
| `hitches` in FRAMEPERF | | equals frames (threshold below every frame): not usable |
| Profiler overhead | P0 / P1 / P2 apps | **(hardware pending)**; do not assume it is negligible. Note: P0 is not zero instrumentation (below) |

### What P0 still logs

Checked in Vita3K 2026-12-08 (P0 app, 1 cycle): `bo1_frameperf 1` alone also writes a `BO1_SVHITCH` line for
**every server frame** (8,659 lines in 7 minutes, 20 a second; run 1 had 15,197) and per-frame `BO1_FRAMEHITCH`
lines for the first 2,000 to 4,000 frames. The 5 s renderer counters (`BO1_HEAVYFRAME`, `BO1_NATIVE` text,
`BO1_WORLDMERGE`, ...) are written even by the release game without any profiler (the user's release `bo1_vita.log`
has them). No switch for the per-server-frame line was found among the eboot's strings. So the suite measures the
cost of the GPU timing, server profiler and native profiler (P1 - P0) and of the detailed profilers (P2 - P1) on top
of P0; P0's own cost (frame timing plus 20 log lines a second) cannot be separated without an fps measurement from
outside the game. Rough bound, not measured: 20 log writes a second on the server thread.

## 7. Resolution and the GPU limit

Run 1 (640x368) against exp1 (960x544, 2.25 times the pixels), both 3 cycles, all else equal except
`bo1_mod_scriptperf` (server-side only):

| scene | fps 640 -> 960 | GPU pixel ms | GPU vertex ms | GPU-wait ms/frame | draws/frame |
| --- | --- | --- | --- | --- | --- |
| idle | 37.5 -> 36.9 (-1.7 %) | 22.4 -> 22.8 (+1.8 %) | 7.5 -> 7.9 | 12.3 -> 12.7 | 499 -> 495 |
| sweep | 45.5 -> 45.1 (-1.0 %) | 18.9 -> 19.1 | 7.5 -> 7.8 | 13.8 -> 14.5 | 252 -> 234 |

The engine's GPU pixel phase barely moved with 2.25 times the pixels. That is consistent with a frame limited by
per-draw / per-primitive work rather than fill, but it is **not proof**: it is a between-run comparison (noise about
2 %), and the "pixel phase" is the engine's phase timing on a tile-based GPU, which also contains per-tile and
per-primitive work, not only shading. Two ways to test it on hardware:

1. **In-run pixel probe (suite app GX)**: `bo1_vita_gpuexp 1` with modes `0,2` switches about every 6 s between the
   normal picture (mode 0) and mode 2, which draws the same draws into a 32x32 corner (identified in Vita3K
   2026-12-08: same draw count, picture 32x32). The fps gap between the modes is the cost of everything that
   scales with the picture. A small gap = not pixel-bound; a large gap with no resolution sensitivity = the
   cost is per-tile/per-primitive work in the pixel phase.
2. Between-run resolution test: the same suite at 640 and 960 (settings menu; `bo1_vita_res` is read at startup).

## 8. Vita3K pre-flight of the suite (2026-12-08)

All eight apps ran a full 1-cycle benchmark in Vita3K with the user's game data, one at a time, without script or
engine errors, each writing its own `perf_<id>.log`. Functional checks only (Vita3K runs at 11-25 fps):
P1 the mod wrote 13 view-change log lines instead of ~18 a second; SP logged both scriptperf rewrites; P0 has no
GPU/server/native JSON; P2 has the FXPROF / ENTTIME / MEMBENCH lines; MF switched midflush in the run (3.5 against
0.3 flushes per frame); GX produced BO1_GPUEXP lines for modes 0 and 2 in every scene; MO switched `bench_noop`.

## 9. Changes made to the measurement system (2026-12-08)

- `tools/analyze_perf.py`: p95 estimate (validated), server/script/actor/trace ms, zombie count, draws, triangles,
  flushes, pretess waits, effects, thread CPU per group; `hordefull` scene; cycle consistency table; paired A/B table
  with intervals; `BO1_GPUEXP` table; bench-mod log-line count; reads `bench_cycles` from the command line; output is
  deterministic (sorted keys).
- `tools/compare_runs.py`: several runs per side, every run's value, run-to-run and cycle-to-cycle noise, a verdict
  per metric, workload check (draws, zombies).
- `bench/mod/bench/maps/bench/_bench.gsc`: hold loop no longer floods the log; `bench_noop` dvar for the overhead
  test; quick mode (`bench_cycles`).
- `tools/make_bench_vpk.py`: `--title-id --title --log --banner`: one installable app per experiment with its own
  log, so a suite is installed once and run bubble by bubble without copying files on the Vita.
- `tools/build_suite.py` + presets `bench/presets/s*.txt`: the isolated test suite (BENCHMARK_PROTOCOL.md).

## 10. Investigation and consolidation (2026-12-08, later)

Details and tables: EXPERIMENT_CATALOG.md. Points that change how measurements are made:
- **GSC-driven in-run A/B works.** The benchmark script can set `bo1_abtest` mid-run; the engine switches at its next
  5 s window boundary and logs every switch. Several frame-read settings can be tested in one run, each in its own
  scene (lever schedule). Between-run comparisons are needed only for map-start settings (the `bo1_mod_*` server
  options) and command-line tokens.
- **Prove that a setting applied** before measuring it: the A/B commands include the bare dvar name so the engine
  echoes the value in force; per-lever counters (flushes/frame, `BO1_FILM on/off`) confirm the effect. A setting
  with nothing to switch (r_vita_shadows on Kino) is dropped instead of measured.
- **Workload check per lever**: draws/frame and actors are reported for each lever block, so a lever that changes
  the work itself shows up.
- **Analyzer fix: render-thread lines.** The render thread's 5 s lines (GPU time, draw and flush counters) have no
  level time. The analyzer gave them to the next BO1_FRAMEPERF; at a low frame rate (a Vita3K horde) they are printed
  just after their own window's FRAMEPERF, so they landed one window late, which inverted a midflush A/B (flushes
  per frame 0.60 on the 128 side) and made up a -17 % draws difference. They now go to the nearest FRAMEPERF in the
  log. Re-analysing run 1 and exp1 changes no scene figure (only the whole-run draws/frame, 395 -> 394): on the Vita
  the lines came in the expected order.
- **settings.txt wins over the command line** for dvars both set (LOD scale 2 in the release command line, 1 from the
  user's settings): the log's `settings.txt:` line, not the preset, says what was in force.
- **Profiler overhead and the benchmark mod** cancel inside an in-run A/B. The script profiler puts the mod's hold
  loop at 2.1 % of script samples (~0.2 ms of a 50 ms server frame), so the mod's overhead is small; MO and P2 are
  dropped, P0 is optional.
- **Vita3K artefacts**: 2 of 141 screenshots showed missing/floating world geometry, in runs with and without
  experimental settings; Vita3K pictures are not proof of a rendering bug, and visual judgements of a lever are made
  on the Vita.
