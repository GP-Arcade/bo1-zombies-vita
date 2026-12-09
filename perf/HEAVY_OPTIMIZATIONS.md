# Heavy optimizations: ranked (2026-12-08)

Question (Gisel): every settings experiment came out flat on the PCH-1000, so are there heavier levers?

## What the hardware data says (run 1, Kino, PCH-1000)

- **Clocks are already at Sony's maximum.** The game sets CPU 444 MHz, bus 222, GPU 222 (from 111), GPU crossbar
  166 (start-up line `clocks:` in every log). A homebrew app cannot go higher on its own.
- **Threads are pinned to 3 cores.** The eboot gives the main thread and every engine thread the mask 0x70000
  (user cores 0-2) through `sceKernelChangeThreadCpuAffinityMask` (0x810013c0 main thread, 0x81049368 all others;
  log line `cpu mask 0x00000000, now 0x00070000`). Core 3 is never used.
- **The horde is whole-CPU bound, and it scales with the number of zombies alive.** Horde windows binned by actors
  alive (from `BO1_ACTORTIME` + `BO1_THREADCPU`, all threads summed, 300 % = 3 cores):

  | zombies alive | windows | fps | CPU busy (of 300 %) |
  |---|---|---|---|
  | 0-11 | 18 | 37.5-37.8 | 210-250 % |
  | 12-15 | 4 | 36.6 | 266 % |
  | 16-19 | 4 | 33.7 | 277 % |
  | 20-23 | 7 | 30.8 | 280 % |
  | 24-27 | 9 | 29.3 | 282 % |

  Up to ~12 zombies the frame rate sits at the idle scene's GPU ceiling (~37.5 fps). Past ~16 the three cores
  saturate (~93 %) and every extra zombie costs fps. In the full horde, per rendered frame: main 29.6 ms, server
  25.7, render back end 17.9, job workers 8.5 + 8.6, mixer 4.8 = ~95 ms of the ~104 ms three cores offer.
  This also explains the flat experiments: each removed well under 1 ms per frame of the ~95.
- **The quiet scenes are GPU bound at ~37.5 fps** (GPU done ~30 ms) with the GPU already at its 222 MHz maximum;
  resolution (640 vs 960) and, per Gisel's runs, the film pass did not move it.

## Ranked list

| # | Lever | Route | Expected gain (horde) | Idle | Visible? | Risk | Effort | Status |
|---|---|---|---|---|---|---|---|---|
| 1 | **Cap zombies alive** (MAX ZOMBIES 16 / 12) | GSC modifier: `level.zombie_ai_limit` 24 -> N | 16: ~29 -> ~33-34 fps (+15 %); 12: ~37 fps (+25 %), read off the hardware table above | 0 | Yes: fewer zombies at once, same total per round, rounds a bit longer | Low (script only, removable) | Done | Built; Vita3K: horde holds at 16, no script errors |
| 2 | **CPU 500 MHz** | PSVshell kernel plugin (per-game profile); no game change | up to +12 % while CPU bound (~29 -> ~32 fps) | 0 (GPU bound) | No | Low-medium: kernel plugin, more heat and battery; docs list FW 3.60/3.65 | None for us | Gisel's choice; untested |
| 3 | **Use the 4th CPU core** | CapUnlocker kernel plugin + eboot patch 0x70000 -> 0xF0000 at the two affinity calls (2 bytes) | unknown, possibly the largest CPU gain: core 3 is shared with the system, so less than a full extra core | 0 | No | Medium: kernel plugin; the patch itself fails safe (return value ignored, thread keeps its default mask) | Done (test app C3) | Built; Vita3K refuses core 3 and the game runs normally (fallback proven); hardware unknown |
| 4 | Binary patches of hot engine paths (snapshot build ~20 % of a core, traces, script VM) | eboot patching, no source | each a few % at most (exp1's -11 % script = <2 % of the CPU total) | 0 | No | High (crash/desync risk, weeks of RE per path) | High | Not recommended now |
| 5 | GPU-side content cuts (draw distance / fog cull, world LOD) | settings | only raises the ~37 fps ceiling if scenes draw less | small | Yes | Low | Low | Not tested; only worth it once 1-3 lift the horde to the ceiling |
| 6 | 30 fps cap (`com_maxfps 30`) | setting | none: smoother pacing, not faster | - | Lower peak fps | Low | None | Option for feel |

1 + 2 + 3 act on the same limit (total CPU), so together they could take the horde to the ~37 fps GPU ceiling. Beyond
that the GPU is the wall: it is already at its maximum clock.

Not pursued: a rewrite or recreation of the game (declined in the project chat).

## Deliverables (project files `heavy-opt/`)

- `bo1z-maxzombies-mods.zip` (MD5 901205a7...): `mods/maxzombies12`, `mods/maxzombies16`. Drop into
  `ux0:data/bo1zombies/mods/`, tick one in Play. Source: `converter/data/vita/mods/maxzombies*` (also in
  `convert_all.py` MODIFIERS).
- `bo1zombies-SUITE-C3.vpk` (BOZB00023, log `perf_c3.log`, MD5 02901721...): BENCH app with the core-3 patch, release
  settings + profiler (preset s1_p1), 1 cycle. Build: `build_suite.py <sprint base> <out> c3`
  (`make_bench_vpk.py --core3`). Only meaningful with CapUnlocker installed; the log's `cpu mask ... now 0x000F0000`
  lines prove core 3 was granted (`now 0x00000000` = refused, normal behaviour).

## Vita3K evidence (functional only)

`perf/captures/vita3k/2026-12-08/c3_maxzombies/`: C3 app + BENCHMARK + MAX ZOMBIES 16, 540 s. Every
`sceKernelChangeThreadCpuAffinityMask(0xF0000)` refused by the emulator (`now 0x00000000`, main thread stays
0x00070000), game ran normally; the round 15 horde rose to 16.0 actors and held at 16-18 (dying zombies keep their
slot briefly), then cleared; no script errors.
