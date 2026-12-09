# BO1 Zombies BENCH capture summary

Source: perf_lv.log (2481873 bytes)
Clocks: bo1zombies: clocks: cpu 444 MHz, bus 222 MHz, gpu 222 -> 222 MHz, gpu crossbar 166 -> 166 MHz
Memory: bo1zombies: 315 MB free user memory before the zone pool / PMem_Init: zone pool 289 MB (315 MB free, 26 MB kept free)
Settings: bo1zombies: settings.txt: +set com_maxfps 60 +set bo1_vita_res 960 +set r_zfar 0 +set r_lodScaleRigid 1 +set r_lodScaleSkinned 1 +set r_vita_modelspec 0.15 +set bo1_fpscounter 0 +set aim_vita_assist 1 +set snd_menu_master 1 +set snd_menu_music 1 +set snd_menu_sfx 1 +set snd_menu_voice 1 +set bo1_mod_fov 70 +set r_vita_clouds 1 +set r_vita_pretessslot 2048 +set bo1_vita_membars 0 +set bo1_vita_looksens 1.5 +set bo1_vita_invertlook 0 +set bo1_vita_gyro 0 +set bo1_vita_gyrosens 1 +set bo1_vita_reartouch 0 +set bo1_vita_fronttouch 1 +set bo1_vita_autosprint 0 +set r_vita_worldlight 1 +set r_vita_hdmodels 1 +set r_vita_film 2 +set bo1_vita_buttons 0 +set bo1_vita_aimsens 1 +set r_vita_shadows 1 
Frame budget: 16.67 ms (com_maxfps 60). Benchmark T0 = 30000 ms (default 30000 (no BO1_BENCH marker in the log)), 1 cycle(s).
Events: BO1_ABTEST 50, BO1_ACTORTIME 75, BO1_BUFUSE 78, BO1_CLOCKCOST 1, BO1_D3DCOUNT 75, BO1_EVWAIT 75, BO1_FRAMEFIRST 1, BO1_FRAMEHITCH 2000, BO1_FRAMEPERF 75, BO1_FRAMERUN 74, BO1_FXSTAT 75, BO1_GPUTIME 77, BO1_GPUWAIT 75, BO1_JQSPIN 75, BO1_JQSPIN2 75, BO1_JQTIME 75, BO1_NATIVE 150, BO1_RBTIME 75, BO1_SCRIPTLOAD 2, BO1_SNAPTIME 75, BO1_SVBUILTINS 75, BO1_SVHITCH 7415, BO1_SVPROF 75, BO1_SVSCRIPT 75, BO1_THREADCPU 75, BO1_ZONELOAD 16, BO1_ZONELOAD_TYPES 16

Benchmark mod log lines (SetClientViewAngle): 2

A/B test (bo1_abtest): 50 switches; phase 0 = A, 1 = B; commands seen: 0: bo1_mod_ailod 0;bo1_mod_ailod; 0: r_vita_film 2;r_vita_film; 0: r_vita_midflush 128;r_vita_midflush; 1: bo1_mod_ailod 1;bo1_mod_ailod; 1: quit; 1: r_vita_film 1;r_vita_film; 1: r_vita_midflush 0;r_vita_midflush

| group | scene | windows | frames | avg fps | p50 ms | p95 ms (est.) | p99 ms | max ms | >33 ms % | server ms/frame | server p99 | script ms | trace ms | actor ms | actors | GPU vertex ms | GPU pixel ms | GPU done ms | GPU-wait ms/frame | draws/frame | world draws/frame | tris (heaviest frame) | midflush/frame | pretess wait ms/frame | fx elems updated/frame | main CPU % | render CPU % | server CPU % | jobs CPU % (2 thr) |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| all | all windows | 75 | 5233 | 13.9 | 66.9 | 107.9 | 109.5 | 1676.9 | 98.2 | 18.0 | 57.3 | 6.52 | 1.80 | 1.73 | 10.4 | 142.2 | 0.0 | 142.2 | 67.8 | 503 | 177 | 144306 | 3.3 | 0.11 | 137 | 0 | 0 | 0 | 0 |
| all cycles | idle | 6 | 504 | 16.7 | 61.2 | 80.9 | 89.3 | 100.0 | 100.0 | 8.3 | 30.7 | 3.02 | 0.50 | 0.00 | 0.0 | 114.1 | 0.0 | 114.1 | 53.6 | 477 | 179 | 126763 | 1.9 | 0.10 | 124 | 0 | 0 | 0 | 0 |
| all cycles | sweep | 10 | 801 | 15.9 | 62.1 | 85.5 | 85.7 | 126.1 | 100.0 | 8.4 | 36.1 | 3.00 | 0.54 | 0.00 | 0.0 | 119.7 | 0.0 | 119.7 | 56.5 | 479 | 179 | 128144 | 3.2 | 0.13 | 125 | 0 | 0 | 0 | 0 |
| all cycles | horde | 14 | 1059 | 15.0 | 65.7 | 88.3 | 94.7 | 121.2 | 100.0 | 10.1 | 48.6 | 3.48 | 0.73 | 0.44 | 2.4 | 127.0 | 0.0 | 127.0 | 60.2 | 481 | 179 | 128214 | 3.8 | 0.14 | 129 | 0 | 0 | 0 | 0 |
| all cycles | hordesw | 10 | 566 | 11.2 | 88.7 | 112.7 | 119.8 | 142.7 | 100.0 | 28.8 | 85.7 | 10.86 | 3.25 | 3.53 | 23.3 | 171.7 | 0.0 | 171.7 | 82.1 | 543 | 179 | 164346 | 4.2 | 0.13 | 155 | 0 | 0 | 0 | 0 |
| cycle 1 | idle | 6 | 504 | 16.7 | 61.2 | 80.9 | 89.3 | 100.0 | 100.0 | 8.3 | 30.7 | 3.02 | 0.50 | 0.00 | 0.0 | 114.1 | 0.0 | 114.1 | 53.6 | 477 | 179 | 126763 | 1.9 | 0.10 | 124 | 0 | 0 | 0 | 0 |
| cycle 1 | sweep | 10 | 801 | 15.9 | 62.1 | 85.5 | 85.7 | 126.1 | 100.0 | 8.4 | 36.1 | 3.00 | 0.54 | 0.00 | 0.0 | 119.7 | 0.0 | 119.7 | 56.5 | 479 | 179 | 128144 | 3.2 | 0.13 | 125 | 0 | 0 | 0 | 0 |
| cycle 1 | horde | 14 | 1059 | 15.0 | 65.7 | 88.3 | 94.7 | 121.2 | 100.0 | 10.1 | 48.6 | 3.48 | 0.73 | 0.44 | 2.4 | 127.0 | 0.0 | 127.0 | 60.2 | 481 | 179 | 128214 | 3.8 | 0.14 | 129 | 0 | 0 | 0 | 0 |
| cycle 1 | hordesw | 10 | 566 | 11.2 | 88.7 | 112.7 | 119.8 | 142.7 | 100.0 | 28.8 | 85.7 | 10.86 | 3.25 | 3.53 | 23.3 | 171.7 | 0.0 | 171.7 | 82.1 | 543 | 179 | 164346 | 4.2 | 0.13 | 155 | 0 | 0 | 0 | 0 |
| ab A | idle | 3 | 239 | 15.8 | 63.0 | 79.6 | 86.8 | 91.8 | 100.0 | 8.2 | 32.3 | 2.99 | 0.52 | 0.00 | 0.0 | 120.9 | 0.0 | 120.9 | 57.3 | 476 | 178 | 126440 | 3.7 | 0.07 | 124 | 0 | 0 | 0 | 0 |
| ab A | sweep | 5 | 396 | 15.7 | 62.5 | 88.5 | 85.9 | 126.1 | 100.0 | 8.7 | 44.8 | 3.10 | 0.65 | 0.00 | 0.0 | 120.8 | 0.0 | 120.8 | 57.2 | 478 | 179 | 127961 | 3.7 | 0.13 | 125 | 0 | 0 | 0 | 0 |
| ab A | horde | 2 | 155 | 15.4 | 63.8 | 83.8 | 92.2 | 94.5 | 100.0 | 8.0 | 33.7 | 2.91 | 0.46 | 0.00 | 0.0 | 123.6 | 0.0 | 123.6 | 58.7 | 475 | 179 | 126593 | 3.7 | 0.16 | 125 | 0 | 0 | 0 | 0 |
| ab A | hordesw | 4 | 229 | 11.3 | 88.3 | 108.1 | 114.3 | 123.3 | 100.0 | 29.3 | 73.0 | 11.06 | 3.23 | 3.65 | 24.0 | 170.0 | 0.0 | 170.0 | 81.0 | 539 | 178 | 164902 | 4.2 | 0.15 | 155 | 0 | 0 | 0 | 0 |
| ab B | idle | 3 | 265 | 17.6 | 53.8 | 82.7 | 95.5 | 100.0 | 100.0 | 8.3 | 29.2 | 3.04 | 0.48 | 0.00 | 0.0 | 107.2 | 0.0 | 107.2 | 50.0 | 478 | 179 | 127086 | 0.1 | 0.12 | 123 | 0 | 0 | 0 | 0 |
| ab B | sweep | 5 | 405 | 16.1 | 61.3 | 81.2 | 83.9 | 120.4 | 100.0 | 8.2 | 27.4 | 2.89 | 0.42 | 0.00 | 0.0 | 118.5 | 0.0 | 118.5 | 55.8 | 479 | 179 | 128327 | 2.8 | 0.12 | 126 | 0 | 0 | 0 | 0 |
| ab B | horde | 12 | 904 | 15.0 | 66.0 | 89.1 | 95.8 | 121.2 | 100.0 | 10.6 | 51.6 | 3.59 | 0.79 | 0.53 | 2.9 | 127.6 | 0.0 | 127.6 | 60.5 | 482 | 179 | 128484 | 3.8 | 0.13 | 130 | 0 | 0 | 0 | 0 |
| ab B | hordesw | 6 | 337 | 11.1 | 90.0 | 115.5 | 127.5 | 142.7 | 100.0 | 28.5 | 94.1 | 10.72 | 3.26 | 3.44 | 22.8 | 172.8 | 0.0 | 172.8 | 82.8 | 546 | 180 | 163976 | 4.3 | 0.12 | 156 | 0 | 0 | 0 | 0 |

p95 check: engine whole-run p95 (BO1_FRAMERUN, exact, includes loading) 105.46 ms; the estimate method over all windows 107.92 ms (+2.3 %).

### Lever schedule A/B (adjacent windows of one lever block, B minus A; mean and 95 % interval)

| block | lever | A | B | metric | A mean | B mean | B-A % | 95 % interval % | pairs |
|---|---|---|---|---|---|---|---|---|---|
| 1 | r_vita_midflush | r_vita_midflush 128 | r_vita_midflush 0 | fps | 15.85 | 17.40 | +9.8 | +4.2 .. +15.4 | 10 |
| 1 | r_vita_midflush | r_vita_midflush 128 | r_vita_midflush 0 | p50 ms | 62.72 | 56.14 | -10.5 | -15.7 .. -5.3 | 10 |
| 1 | r_vita_midflush | r_vita_midflush 128 | r_vita_midflush 0 | p99 ms | 88.38 | 96.81 | +9.5 | -5.0 .. +24.1 | 10 |
| 1 | r_vita_midflush | r_vita_midflush 128 | r_vita_midflush 0 | server ms | 8.34 | 8.12 | -2.6 | -13.9 .. +8.7 | 10 |
| 1 | r_vita_midflush | r_vita_midflush 128 | r_vita_midflush 0 | script ms | 2.88 | 2.88 | -0.2 | -13.5 .. +13.1 | 10 |
| 1 | r_vita_midflush | r_vita_midflush 128 | r_vita_midflush 0 | GPU vertex ms | 120.15 | 108.72 | -9.5 | -14.6 .. -4.5 | 10 |
| 1 | r_vita_midflush | r_vita_midflush 128 | r_vita_midflush 0 | GPU pixel ms | 0.00 | 0.00 | +0.0 | +0.0 .. +0.0 | 10 |
| 1 | r_vita_midflush | r_vita_midflush 128 | r_vita_midflush 0 | GPU-wait ms/frame | 57.06 | 50.67 | -11.2 | -16.3 .. -6.0 | 10 |
| 1 | r_vita_midflush | r_vita_midflush 128 | r_vita_midflush 0 | draws/frame (workload check) | 476.09 | 478.30 | +0.5 | -0.8 .. +1.7 | 10 |
| 1 | r_vita_midflush | r_vita_midflush 128 | r_vita_midflush 0 | actors (workload check) | 0.00 | 0.00 | +0.0 | +0.0 .. +0.0 | 10 |
| 1 | r_vita_midflush | r_vita_midflush 128 | r_vita_midflush 0 | mid-scene flushes/frame (lever check) | 3.64 | 0.08 | -97.7 | -100.2 .. -95.3 | 10 |
| 2 | r_vita_film | r_vita_film 2 | r_vita_film 1 | fps | 15.45 | 16.00 | +3.6 | -2.1 .. +9.3 | 10 |
| 2 | r_vita_film | r_vita_film 2 | r_vita_film 1 | p50 ms | 63.69 | 62.34 | -2.1 | -7.2 .. +2.9 | 10 |
| 2 | r_vita_film | r_vita_film 2 | r_vita_film 1 | p99 ms | 96.96 | 84.97 | -12.4 | -26.2 .. +1.5 | 10 |
| 2 | r_vita_film | r_vita_film 2 | r_vita_film 1 | server ms | 7.86 | 8.58 | +9.1 | +0.2 .. +18.0 | 10 |
| 2 | r_vita_film | r_vita_film 2 | r_vita_film 1 | script ms | 2.98 | 2.95 | -1.1 | -12.8 .. +10.6 | 10 |
| 2 | r_vita_film | r_vita_film 2 | r_vita_film 1 | GPU vertex ms | 122.75 | 119.72 | -2.5 | -7.4 .. +2.5 | 10 |
| 2 | r_vita_film | r_vita_film 2 | r_vita_film 1 | GPU pixel ms | 0.00 | 0.00 | +0.0 | +0.0 .. +0.0 | 10 |
| 2 | r_vita_film | r_vita_film 2 | r_vita_film 1 | GPU-wait ms/frame | 58.20 | 56.57 | -2.8 | -7.6 .. +2.0 | 10 |
| 2 | r_vita_film | r_vita_film 2 | r_vita_film 1 | draws/frame (workload check) | 480.04 | 477.08 | -0.6 | -1.4 .. +0.1 | 10 |
| 2 | r_vita_film | r_vita_film 2 | r_vita_film 1 | actors (workload check) | 0.00 | 0.00 | +0.0 | +0.0 .. +0.0 | 10 |
| 2 | r_vita_film | r_vita_film 2 | r_vita_film 1 | mid-scene flushes/frame (lever check) | 3.75 | 3.73 | -0.5 | -1.2 .. +0.3 | 10 |
| 3 | bo1_mod_ailod | bo1_mod_ailod 0 | bo1_mod_ailod 1 | fps | 11.02 | 11.22 | +1.8 | -3.1 .. +6.7 | 10 |
| 3 | bo1_mod_ailod | bo1_mod_ailod 0 | bo1_mod_ailod 1 | p50 ms | 90.74 | 88.89 | -2.0 | -7.7 .. +3.6 | 10 |
| 3 | bo1_mod_ailod | bo1_mod_ailod 0 | bo1_mod_ailod 1 | p99 ms | 121.51 | 122.50 | +0.8 | -10.1 .. +11.8 | 10 |
| 3 | bo1_mod_ailod | bo1_mod_ailod 0 | bo1_mod_ailod 1 | server ms | 29.83 | 29.14 | -2.3 | -7.2 .. +2.6 | 10 |
| 3 | bo1_mod_ailod | bo1_mod_ailod 0 | bo1_mod_ailod 1 | script ms | 11.41 | 11.10 | -2.7 | -12.6 .. +7.2 | 10 |
| 3 | bo1_mod_ailod | bo1_mod_ailod 0 | bo1_mod_ailod 1 | GPU vertex ms | 175.56 | 170.78 | -2.7 | -8.1 .. +2.7 | 10 |
| 3 | bo1_mod_ailod | bo1_mod_ailod 0 | bo1_mod_ailod 1 | GPU pixel ms | 0.00 | 0.00 | +0.0 | +0.0 .. +0.0 | 10 |
| 3 | bo1_mod_ailod | bo1_mod_ailod 0 | bo1_mod_ailod 1 | GPU-wait ms/frame | 83.74 | 82.04 | -2.0 | -7.5 .. +3.4 | 10 |
| 3 | bo1_mod_ailod | bo1_mod_ailod 0 | bo1_mod_ailod 1 | draws/frame (workload check) | 542.72 | 551.90 | +1.7 | -0.0 .. +3.4 | 10 |
| 3 | bo1_mod_ailod | bo1_mod_ailod 0 | bo1_mod_ailod 1 | actors (workload check) | 23.90 | 23.60 | -1.3 | -4.7 .. +2.2 | 10 |
| 3 | bo1_mod_ailod | bo1_mod_ailod 0 | bo1_mod_ailod 1 | mid-scene flushes/frame (lever check) | 4.24 | 4.31 | +1.6 | -0.1 .. +3.2 | 10 |
| 4 | r_vita_midflush | r_vita_midflush 128 | r_vita_midflush 0 | fps | 10.42 | 11.51 | +10.5 | +6.8 .. +14.2 | 11 |
| 4 | r_vita_midflush | r_vita_midflush 128 | r_vita_midflush 0 | p50 ms | 95.06 | 86.51 | -9.0 | -11.8 .. -6.2 | 11 |
| 4 | r_vita_midflush | r_vita_midflush 128 | r_vita_midflush 0 | p99 ms | 128.65 | 127.99 | -0.5 | -6.4 .. +5.4 | 11 |
| 4 | r_vita_midflush | r_vita_midflush 128 | r_vita_midflush 0 | server ms | 31.15 | 32.61 | +4.7 | -0.8 .. +10.2 | 11 |
| 4 | r_vita_midflush | r_vita_midflush 128 | r_vita_midflush 0 | script ms | 11.26 | 11.81 | +4.9 | -4.3 .. +14.0 | 11 |
| 4 | r_vita_midflush | r_vita_midflush 128 | r_vita_midflush 0 | GPU vertex ms | 184.97 | 166.35 | -10.1 | -12.5 .. -7.6 | 11 |
| 4 | r_vita_midflush | r_vita_midflush 128 | r_vita_midflush 0 | GPU pixel ms | 0.00 | 0.00 | +0.0 | +0.0 .. +0.0 | 11 |
| 4 | r_vita_midflush | r_vita_midflush 128 | r_vita_midflush 0 | GPU-wait ms/frame | 88.31 | 79.17 | -10.3 | -13.3 .. -7.4 | 11 |
| 4 | r_vita_midflush | r_vita_midflush 128 | r_vita_midflush 0 | draws/frame (workload check) | 553.06 | 548.74 | -0.8 | -3.0 .. +1.4 | 11 |
| 4 | r_vita_midflush | r_vita_midflush 128 | r_vita_midflush 0 | actors (workload check) | 23.27 | 23.09 | -0.8 | -4.7 .. +3.1 | 11 |
| 4 | r_vita_midflush | r_vita_midflush 128 | r_vita_midflush 0 | mid-scene flushes/frame (lever check) | 4.05 | 0.24 | -94.1 | -96.7 .. -91.6 | 11 |

Notes: scene rows leave out each scene's first 5 s window (warm-up) and windows that straddle two scenes. p50/p99 are medians of the engine's per-window values; max is the worst window. p95 is estimated (see the check above). Server figures are ms per server frame (20 Hz, 50 ms budget). GPU figures are the engine's own GPU phase timing (relative indicators). Counters are per rendered frame.
