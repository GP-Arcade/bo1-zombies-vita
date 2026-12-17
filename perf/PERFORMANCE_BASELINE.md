# Performance baseline

**Status: hardware capture 1 of 3 (2026-12-08).** Source: `perf/captures/2026-12-08_run1/` (raw `bo1_perf.log`,
MD5 `4f86076e66b35edc0b05c2d7c7857473`). BENCH VPK `1d4b299a...`, preset p1_standard, Kino der Toten,
BENCHMARK modifier, the user's own settings. Vita model and firmware: not reported yet. Runs 2 and 3 are needed
before the figures count as a baseline; cycles 1 to 3 inside run 1 already agree closely (see below).

Conditions read from the log: clocks set by the game at start-up are CPU 444 MHz, bus 222 MHz, GPU 111 -> 222 MHz,
crossbar 111 -> 166 MHz. 227 MB free user memory, 201 MB zone pool. Settings (from `settings.txt`, echoed in the log):
`bo1_vita_res 640` (640x368), **HD MODE off** (the HD page's sub-options `r_vita_hdmodels 1`, `r_vita_worldlight 1`,
`r_vita_shadows 1` are in settings.txt, but HD MODE itself is `r_vita_quality`, which only a relaunch sets and the BENCH
command line does not; corrected 2026-12-09, perf/LIGHTING.md),
`r_vita_film 2` (the vision's film colour pass always drawn), `r_vita_clouds 1`, `com_maxfps 60`.

## Frame pacing per scene (3 cycles, warm-up windows dropped)

Budget 16.67 ms (60 fps). The menu runs at the 60 fps cap (16.67 ms p50), so the cap and present path work.

| Scene | windows | fps mean | frame ms p50 (median window) | p99 (median window) | p99 worst | max | frames > 16.7 ms | frames > 33 ms | fps spread between windows (CV) |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| idle (spawn view, no zombies) | 18 | 37.5 | 26.7 | 35.4 | 44.7 | 54.5 | 100 % | 1.3 % | 1.3 % |
| sweep (6 views) | 30 | 45.5 | 22.3 | 29.0 | 38.8 | 58.0 | 98 % | 0.5 % | 11 % (by view) |
| horde (round 15, spawn view) | 42 | 34.3 | 30.4 | 41.2 | 66.9 | 72.3 | 100 % | 25.9 % | 10.7 % |
| horde + sweep | 30 | 37.6 | 25.5 | 42.6 | 53.5 | 74.2 | 99.7 % | 8.8 % | 9.7 % |

Repeatability: idle fps per cycle 37.8 / 37.5 / 37.3; sweep 45.6 / 45.9 / 45.1; horde 34.8 / 34.3 / 33.6; horde + sweep
38.1 / 37.5 / 37.3. That is within about 1 to 3 % across cycles. The horde shows a small downward drift (cycle 3 is
the slowest) and the worst p99 and max grow from cycle 1 to 3 (horde max 52.6 -> 59.7 -> 72.3 ms). Watch for this
in runs 2 and 3: it may be memory or entity growth over a long session, or chance.

## Where the time goes

| Scene | GPU done ms (vertex + pixel) | backend waiting for the GPU, ms/frame | thread CPU % (main / backend / server / jq0 / jq1 / mixer) | sum of CPU % (3 cores = 300) | server frame ms mean (budget 50 at 20 Hz) |
| --- | --- | --- | --- | --- | --- |
| idle | 29.9 (7.6 + 22.4) | 12.3 | 68 / 54 / 27 / 23 / 23 / 9 | 204 | 11.5 |
| sweep | 26.3 (7.5 + 18.9) | 13.8 | 68 / 37 / 26 / 19 / 19 / 9 | 178 | 11.2 |
| horde | 23.1 (5.1 + 18.1) | 6.1 | 82 / 55 / 55 / 25 / 25 / 14 | 256 | 26.6 (15 actors) |
| horde + sweep | 16.3 (4.0 + 12.3) | 2.1 | 90 / 42 / 78 / 27 / 27 / 15 | 279 | 37.8 (24 actors) |

Full horde (windows with 22+ zombies, run 1): 29.5 fps, main thread ~30.7 ms/frame. Server frame 40.7 ms mean
(level time 262 s): script 9.2, trace 7.0, builtins 4.3, actor 4.1, anim 3.9, physics 2.8, snapshot build+write 4.5,
entities 2.4. Job timers per rendered frame (5 s window, 185 frames): r_dpvs_entity 2.7 ms, dobj_skin 2.2, dobj_skel
2.2, fx_update 2.2, fx_draw 2.0, updatesound_worker 2.0, r_add_sceneent 1.0; client packet entities ~420 a frame,
~3.6 ms (BO1_ACTORTIME packet_ms). These locate the main-thread work only partly (jobs also run on jq0/jq1); a
main-thread breakdown is the next measurement before any native change (EXPERIMENT_CATALOG.md H5).

"Backend waiting for the GPU" is render-backend stage 12 of `BO1_RBTIME`. Stage names are not printed; treating
stage 12 as a GPU wait is an inference from it shrinking as the GPU time falls. "GPU done" is measured from the
scene's start, so it can exceed the frame interval when frames overlap. Read it as how much GPU work there is, not as
exact GPU busy time.

### Classification

- **Idle and view sweep: GPU-bound, mostly pixel (fragment) work.** The pixel phase is 19 to 22 ms against a 16.7 ms
  budget. The backend spends 12 to 14 ms of each frame waiting for the GPU. The CPU has headroom (about 200 of 300 %
  used; main thread 68 %). At 640x368 the cost comes from per-pixel work rather than resolution: HD MODE lighting
  and shadows, the film pass (`r_vita_film 2`; the engine's own description puts it at ~5 ms GPU while drawn), and
  effects.
- **Horde with the view sweep: CPU-bound.** The three cores are nearly saturated (279 of 300 %). The main thread is at
  90 % and the server thread at 78 %. The GPU has slack (pixel 12 ms, backend waits only 2 ms per frame). The server
  frame takes 37.8 ms of its 50 ms (20 Hz) slot, split into: script (GSC) 8.3, traces 6.2, builtins 3.9, actors 3.9,
  animation 3.7, physics 2.6, snapshots 4.5 ms. On the client side, job time per frame goes to skinning 2.5,
  entity visibility 2.3 and effects 2.4 + 2.3 ms. The spawn-view horde sits in between: the GPU still dominates
  (18 ms pixel) and the CPU is close behind.
- **Not memory-bound** in this data. Buffers do not stall (`BO1_GPUWAIT` buffer waits 0, present wait < 1 ms). The
  `avail_mb` field is not filled in by this build (always 0), so free memory during play is **not measured** yet.
- **Synchronisation:** the job queue sleeps most of the time when idle (no lock contention: 8 to 21 ms of lock wait per 5 s).
  The main thread is not starved by locks.

### Profiler cost

The native-subsystem profiler reports its own overhead at about 2.1 ms per 5 s window (0.04 %). The other counters are
cheap 5 s aggregates. The overall cost of preset P1 against P0 has not been measured (optional run in the protocol).

### Fields that are not usable in this build

`FRAMEPERF.gpu_ms_*`, `present_ms_max`, `avail_mb` and `first` are always 0. `sys_busy_pct`/`proc_pct` are constant
(100/33). `hitches` equals frames. Use `BO1_GPUTIME`, `BO1_GPUWAIT` and `BO1_THREADCPU` instead.
