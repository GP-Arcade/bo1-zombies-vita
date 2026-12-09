# Benchmark protocol (physical PS Vita)

## What you need (one-time)

1. `bo1zombies-BENCH.vpk`. Install it with VitaShell. It appears as **BO1 Zombies BENCH** with a red BENCH bar on
   its icon, next to your normal BO1 Zombies, which it does not change.
2. The `bench` folder from `bench-mod.zip`. Copy it to `ux0:data/bo1zombies/mods/` so that you have
   `ux0:data/bo1zombies/mods/bench/vita_mod.txt`. It adds a **BENCHMARK** modifier to the Play menu (the normal game
   lists it too, but it does nothing unless you tick it).

No plugin, no `config.txt` edit, no kernel module.

## Standard run (about 15 minutes, hands off)

1. Fully charged or on the charger (write down which). Close other apps. Leave Wi-Fi as you normally have it.
2. Start **BO1 Zombies BENCH**. Play: **Kino der Toten**, no mod, modifiers: **BENCHMARK only**. Your usual
   settings (the BENCH app reads the same `settings.txt`; write down if HD MODE is on).
3. Once you spawn, don't touch the controls. The screen shows `BENCH cycle 1/3: idle`, then view sweep, horde,
   horde + view sweep, for three cycles (about 13 minutes). You stay in god mode.
4. When `BENCH DONE` shows, quit the game (PS button, close).
5. Get `ux0:data/bo1zombies/bo1_perf.log` to the PC: either VitaShell, SELECT (FTP), then
   `python perf/tools/fetch_capture.py <vita-ip> --model PCH-xxxx --firmware x.xx`, or copy it over USB and send it.
   The next BENCH start renames it to `bo1_perf.prev.log` and the one after that deletes it, so copy it before running
   again.

Do this **three times** (three logs) for the first baseline. Each run already holds three cycles of each scene, so three
runs give nine samples per scene.

## Quick run (about 5 minutes, hands off)

Presets with `+set bench_cycles 1` (from exp2 on) run one cycle instead of three. The banner says
"(5 min)" and the run ends after "BENCH cycle 1/1: horde+sweep". Needs the bench-mod.zip from
2026-12-08 or later; with an older mod you can quit at "BENCH cycle 2/3". One cycle detects
in-run A/B effects of about 3 % or more (noise measured from exp1). Use the full 3-cycle run for
baselines and for effects smaller than that.

## Consolidated package v2 (2026-12-08, current): two apps, one sitting

Built by `tools/build_suite.py <base.vpk> <out> v2` (EXPERIMENT_CATALOG.md section 3). Install **LV** (BOZB00020)
and **LX** (BOZB00021) and the new `bench-mod.zip` (it adds the lever schedule). Each run: tap the bubble, Kino,
BENCHMARK modifier only, hands off until BENCH DONE (about 7 minutes: idle levers, then the horde builds up to 22+
zombies, then the horde levers), quit. Order: LV, then LX, Vita cool at the start of each. Optional third: GX
(BOZB00016). Copy `ux0:data/bo1zombies/perf_lv.log` and `perf_lx.log` (and `perf_gx.log`).

Lever schedule (`+set bench_plan levers`): the GSC writes `bo1_abtest` for one lever after another, each for 60 s
(12 windows) in the scene it is meant to help: idle `r_vita_midflush 128|0`, `r_vita_film <yours>|1`; full horde
(after at least 22 zombies are up, or 120 s) `bo1_mod_ailod 0|1`, `r_vita_midflush 128|0`. The log shows every
switch and the value in force. `analyze_perf.py` pairs adjacent windows within each block ("Lever schedule A/B").
LX also runs the exact server paths and scriptperf for the whole run; compare its A windows and horde with LV's.
For Vita3K checks only, `+set bench_quit 1` quits the game 5 s after BENCH DONE (the engine writes its quit-time
reports, such as the script profiler's).

## Methodology test suite (2026-12-08): one app per test (on hold, superseded by v2 above)

Built by `tools/build_suite.py` into `/mnt/project-files/perf-bench/suite/` (manifest with MD5s:
`SUITE_MANIFEST.txt`). Eight separate apps, each with its own LiveArea bubble (**BO1Z BENCH P1**, ... with a red
"BENCH P1" bar) and its own log `ux0:data/bo1zombies/perf_<id>.log` (the previous one is kept as
`perf_<id>.prev.log`). Every app runs the BENCHMARK modifier for **1 cycle (about 5 minutes)**, with the release
command line except for the one thing it tests. Install all eight once; then each run is: tap the bubble, Kino,
BENCHMARK modifier only, hands off until BENCH DONE, quit.

| app | title ID | log | what differs from P1 | compared how |
| --- | --- | --- | --- | --- |
| P1 | BOZB00011 | perf_p1.log | reference: release settings + standard profiler | run first and last (run-to-run noise) |
| SF | BOZB00013 | perf_sf.log | `bo1_mod_svfast 1` | against P1, between runs |
| SP | BOZB00014 | perf_sp.log | `bo1_mod_scriptperf 1` | against P1, between runs |
| P0 | BOZB00010 | perf_p0.log | frame timing only (no GPU timing, server or native profiler) | profiler overhead, against P1 |
| P2 | BOZB00012 | perf_p2.log | P1 + finetime, enttime, fxprof, membench | profiler overhead, against P1 |
| MF | BOZB00015 | perf_mf.log | `r_vita_midflush 128` / `0` every 5 s | in-run paired A/B |
| GX | BOZB00016 | perf_gx.log | `bo1_vita_gpuexp` mode 0 / 2 (normal / 32x32 picture) | in-run, BO1_GPUEXP table |
| MO | BOZB00017 | perf_mo.log | `bench_noop 0` / `1` every 5 s (benchmark mod off) | in-run paired A/B, idle and horde only |

Order: sitting 1 (between-run tests, keep conditions identical: same charger state, Vita cool at the start):
P1, SF, SP, P0, P2, P1 again. Sitting 2 (in-run tests, drift-proof): MF, GX, MO. Then copy all
`ux0:data/bo1zombies/perf_*.log` (including `perf_p1.prev.log`, the first P1 run).

Analysis: `analyze_perf.py <log> --out <capture>` per log, then for example
`compare_runs.py --base cap_p1a cap_p1b --cand cap_sf` (between runs; the two P1 runs give the run-to-run noise) and
the "Paired A/B" table in `summary.md` for MF and MO. GX: `gpuexp.md`.

## Settings and conditions recorded per capture

From the log: clocks (CPU/bus/GPU/crossbar MHz as the game set them), free memory, zone pool, engine build line, the
exact command line (preset). From `fetch_capture.py` or you: Vita model (PCH-1000/2000/PS TV), firmware, HD MODE
on/off, resolution setting, battery or charger, map, anything unusual. Build identity: BENCH eboot MD5
`5661ddc0f68928900945b01366b2dd03` (preset p1_standard; the eboot is the same for every preset, only
`bench/cmdline.txt` differs).

## Scenes (fixed timeline in level time, T0 = 30 s normally)

| Scene | Time in cycle | Workload | Fixed by |
| --- | --- | --- | --- |
| idle | 0 to 40 s | Static view at spawn, no zombies | position, view, spawning off |
| sweep | 40 to 100 s | 6 views at 60° steps, 10 s each, no zombies | the same 6 angles every cycle |
| horde | 100 to 180 s | Round 15 horde attacking a god-mode player at spawn, spawn view | round 15 health, spawn point |
| hordesw | 180 to 240 s | Horde plus the 6-view sweep | as above |

Each scene's first 5 s window is discarded as warm-up. The horde is not bit-for-bit deterministic (AI decisions vary),
so it is compared statistically over cycles and runs. The horde scene ramps from 0 to 24 zombies over ~60 s; the
analyzer's **hordefull** rows (windows with at least 22 zombies) are its steady part (METHODOLOGY.md). Idle and sweep should repeat within a few percent; the spread
between cycles is in `summary.md` (`window_fps_cv_pct`).

Not covered: procedural generation, because the game has none. Asset loading is measured once per map load
(start-up and `BO1_LOADMARK` lines), not as a scene.

## Overhead check

Done by the suite apps P0, P1 and P2 (above), no file copying needed. Earlier method (still works): copy a preset
from `ux0:app/BOZB00001/bench/presets/` over `bench/cmdline.txt` with VitaShell.

## Later: A/B runs for optimizations

One change at a time, measured either as separate BENCH runs (three each, same conditions), or in one run with
`+set bo1_abtest "<A commands>|<B commands>"` in `bench/cmdline.txt`. The engine switches between A and B every
5 s window and marks each switch (`BO1_ABTEST`). This cancels drift and gameplay variance, which suits `r_vita_*` and
`bo1_mod_*` switches that take effect immediately.

## Rules

- Vita3K results are never performance data. The cloud cannot reach the Vita, so every hardware number in this
  project comes from a log you ran.
- Never use `2 = verify` modes or `bo1_vita_gpuexp` in performance runs, because they change the work being done.
  The only exception is the GX probe app, whose purpose is to change the pixel work (its other numbers are not used).

## Vita3K pre-flight check (cloud, before asking for a hardware run)

Since 2026-12-08 the user's converted game data (project files `bo1zombies.zip.001-003`, never in git) and
their `libshacccg.suprx` let the BENCH app run in Vita3K. This is a **functional and crash check only**:
the GPU is emulated in software (lavapipe) and the game runs at 7-16 fps there, so no Vita3K number is a
performance result.

1. `sh perf/tools/setup_vita3k.sh` (once per container), then `sh perf/tools/vita3k_gamedata.sh /mnt/project-files <libshacccg.suprx>`.
2. `sh perf/tools/vita3k_smoke.sh <BENCH vpk> BOZB00001 150` installs the app (ends in the main menu).
3. `sh perf/tools/vita3k_run.sh BOZB00001 480 "+set fs_mods bench +set bo1_vita_pb 8 +set ui_vita_session 1 +set ui_vita_sel_map zombie_theater +devmap zombie_theater" 30`
   boots straight into Kino with the BENCHMARK modifier (the same string the front end relaunches with), takes a
   screenshot every 30 s and writes a verdict (early exit, script/engine errors, last FRAMEPERF line).

Level time runs at real speed in Vita3K at ~10-17 fps (Vita3K at half resolution, no v-sync: setup_vita3k.sh), so a
1-cycle bench takes about 7 minutes of wall time. Run one emulator at a time: two at once dropped to 4 fps and the
level clock fell behind. Suite apps are checked with `vita3k_run.sh <title ID> 450 "<Kino launch string>" 45`.
First result (exp2 VPK, 2026-12-08): Kino loaded in ~13 s, bench mod scripts loaded, all four scenes ran
(idle, sweep, round 15 horde, horde+sweep), no errors; A/B switching of r_vita_midflush logged.
