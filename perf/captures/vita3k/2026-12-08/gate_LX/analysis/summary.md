# BO1 Zombies BENCH capture summary

Source: perf_lx.log (2481322 bytes)
Clocks: bo1zombies: clocks: cpu 444 MHz, bus 222 MHz, gpu 222 -> 222 MHz, gpu crossbar 166 -> 166 MHz
Memory: bo1zombies: 315 MB free user memory before the zone pool / PMem_Init: zone pool 289 MB (315 MB free, 26 MB kept free)
Settings: bo1zombies: settings.txt: +set com_maxfps 60 +set bo1_vita_res 960 +set r_zfar 0 +set r_lodScaleRigid 1 +set r_lodScaleSkinned 1 +set r_vita_modelspec 0.15 +set bo1_fpscounter 0 +set aim_vita_assist 1 +set snd_menu_master 1 +set snd_menu_music 1 +set snd_menu_sfx 1 +set snd_menu_voice 1 +set bo1_mod_fov 70 +set r_vita_clouds 1 +set r_vita_pretessslot 2048 +set bo1_vita_membars 0 +set bo1_vita_looksens 1.5 +set bo1_vita_invertlook 0 +set bo1_vita_gyro 0 +set bo1_vita_gyrosens 1 +set bo1_vita_reartouch 0 +set bo1_vita_fronttouch 1 +set bo1_vita_autosprint 0 +set r_vita_worldlight 1 +set r_vita_hdmodels 1 +set r_vita_film 2 +set bo1_vita_buttons 0 +set bo1_vita_aimsens 1 +set r_vita_shadows 1 
Frame budget: 16.67 ms (com_maxfps 60). Benchmark T0 = 30000 ms (default 30000 (no BO1_BENCH marker in the log)), 1 cycle(s).
Events: BO1_ABTEST 50, BO1_ACTORTIME 75, BO1_BUFUSE 78, BO1_CLOCKCOST 1, BO1_D3DCOUNT 75, BO1_EVWAIT 75, BO1_FRAMEFIRST 1, BO1_FRAMEHITCH 2000, BO1_FRAMEPERF 75, BO1_FRAMERUN 74, BO1_FXSTAT 75, BO1_GPUTIME 77, BO1_GPUWAIT 75, BO1_JQSPIN 75, BO1_JQSPIN2 75, BO1_JQTIME 75, BO1_NATIVE 150, BO1_RBTIME 75, BO1_SCRIPTLOAD 2, BO1_SNAPTIME 75, BO1_SVBUILTINS 75, BO1_SVHITCH 7382, BO1_SVPROF 75, BO1_SVSCRIPT 75, BO1_THREADCPU 75, BO1_ZONELOAD 16, BO1_ZONELOAD_TYPES 16

Benchmark mod log lines (SetClientViewAngle): 2

A/B test (bo1_abtest): 50 switches; phase 0 = A, 1 = B; commands seen: 0: bo1_mod_ailod 0;bo1_mod_ailod; 0: r_vita_film 2;r_vita_film; 0: r_vita_midflush 128;r_vita_midflush; 1: bo1_mod_ailod 1;bo1_mod_ailod; 1: quit; 1: r_vita_film 1;r_vita_film; 1: r_vita_midflush 0;r_vita_midflush

| group | scene | windows | frames | avg fps | p50 ms | p95 ms (est.) | p99 ms | max ms | >33 ms % | server ms/frame | server p99 | script ms | trace ms | actor ms | actors | GPU vertex ms | GPU pixel ms | GPU done ms | GPU-wait ms/frame | draws/frame | world draws/frame | tris (heaviest frame) | midflush/frame | pretess wait ms/frame | fx elems updated/frame | main CPU % | render CPU % | server CPU % | jobs CPU % (2 thr) |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| all | all windows | 75 | 4984 | 13.2 | 71.1 | 113.7 | 119.7 | 1779.9 | 98.2 | 18.3 | 58.0 | 6.42 | 1.97 | 1.84 | 10.2 | 148.4 | 0.0 | 148.4 | 70.6 | 516 | 180 | 144232 | 3.4 | 0.10 | 138 | 0 | 0 | 0 | 0 |
| all cycles | idle | 6 | 482 | 15.9 | 62.0 | 92.0 | 95.8 | 133.0 | 100.0 | 8.6 | 37.1 | 3.07 | 0.46 | 0.00 | 0.0 | 119.6 | 0.0 | 119.6 | 56.3 | 490 | 181 | 127221 | 1.9 | 0.14 | 126 | 0 | 0 | 0 | 0 |
| all cycles | sweep | 10 | 758 | 15.1 | 65.9 | 84.9 | 89.8 | 106.5 | 100.0 | 8.7 | 32.9 | 3.21 | 0.48 | 0.00 | 0.0 | 126.2 | 0.0 | 126.2 | 59.7 | 495 | 183 | 126719 | 3.3 | 0.10 | 127 | 0 | 0 | 0 | 0 |
| all cycles | horde | 14 | 1015 | 14.4 | 67.5 | 100.1 | 101.1 | 208.7 | 100.0 | 10.0 | 35.8 | 3.38 | 0.69 | 0.35 | 1.4 | 132.8 | 0.0 | 132.8 | 63.0 | 496 | 182 | 128030 | 3.9 | 0.13 | 131 | 0 | 0 | 0 | 0 |
| all cycles | hordesw | 10 | 529 | 10.5 | 97.5 | 121.8 | 129.1 | 163.6 | 100.0 | 30.3 | 79.3 | 10.71 | 3.74 | 4.20 | 23.7 | 184.2 | 0.0 | 184.2 | 88.1 | 564 | 182 | 166733 | 4.4 | 0.06 | 157 | 0 | 0 | 0 | 0 |
| cycle 1 | idle | 6 | 482 | 15.9 | 62.0 | 92.0 | 95.8 | 133.0 | 100.0 | 8.6 | 37.1 | 3.07 | 0.46 | 0.00 | 0.0 | 119.6 | 0.0 | 119.6 | 56.3 | 490 | 181 | 127221 | 1.9 | 0.14 | 126 | 0 | 0 | 0 | 0 |
| cycle 1 | sweep | 10 | 758 | 15.1 | 65.9 | 84.9 | 89.8 | 106.5 | 100.0 | 8.7 | 32.9 | 3.21 | 0.48 | 0.00 | 0.0 | 126.2 | 0.0 | 126.2 | 59.7 | 495 | 183 | 126719 | 3.3 | 0.10 | 127 | 0 | 0 | 0 | 0 |
| cycle 1 | horde | 14 | 1015 | 14.4 | 67.5 | 100.1 | 101.1 | 208.7 | 100.0 | 10.0 | 35.8 | 3.38 | 0.69 | 0.35 | 1.4 | 132.8 | 0.0 | 132.8 | 63.0 | 496 | 182 | 128030 | 3.9 | 0.13 | 131 | 0 | 0 | 0 | 0 |
| cycle 1 | hordesw | 10 | 529 | 10.5 | 97.5 | 121.8 | 129.1 | 163.6 | 100.0 | 30.3 | 79.3 | 10.71 | 3.74 | 4.20 | 23.7 | 184.2 | 0.0 | 184.2 | 88.1 | 564 | 182 | 166733 | 4.4 | 0.06 | 157 | 0 | 0 | 0 | 0 |
| ab A | idle | 3 | 219 | 14.5 | 67.6 | 98.3 | 99.6 | 133.0 | 100.0 | 8.4 | 34.6 | 3.13 | 0.45 | 0.00 | 0.0 | 129.7 | 0.0 | 129.7 | 61.9 | 496 | 184 | 127009 | 3.6 | 0.14 | 128 | 0 | 0 | 0 | 0 |
| ab A | sweep | 5 | 368 | 14.7 | 68.0 | 87.9 | 94.5 | 106.5 | 100.0 | 8.7 | 33.3 | 3.24 | 0.44 | 0.00 | 0.0 | 129.5 | 0.0 | 129.5 | 61.7 | 496 | 183 | 126763 | 3.7 | 0.09 | 128 | 0 | 0 | 0 | 0 |
| ab A | horde | 2 | 150 | 14.9 | 66.7 | 85.0 | 92.8 | 95.7 | 100.0 | 8.7 | 31.2 | 2.76 | 0.66 | 0.00 | 0.0 | 127.2 | 0.0 | 127.2 | 60.3 | 498 | 183 | 126561 | 3.9 | 0.05 | 127 | 0 | 0 | 0 | 0 |
| ab A | hordesw | 4 | 207 | 10.2 | 96.8 | 120.3 | 130.2 | 134.6 | 100.0 | 31.0 | 78.3 | 11.15 | 3.76 | 4.17 | 23.8 | 187.2 | 0.0 | 187.2 | 90.0 | 572 | 182 | 168751 | 4.5 | 0.05 | 157 | 0 | 0 | 0 | 0 |
| ab B | idle | 3 | 263 | 17.4 | 56.1 | 85.1 | 92.0 | 112.6 | 100.0 | 8.9 | 39.7 | 3.01 | 0.46 | 0.00 | 0.0 | 109.5 | 0.0 | 109.5 | 50.7 | 484 | 179 | 127433 | 0.3 | 0.14 | 124 | 0 | 0 | 0 | 0 |
| ab B | sweep | 5 | 390 | 15.5 | 63.2 | 81.6 | 88.0 | 90.4 | 100.0 | 8.7 | 32.5 | 3.18 | 0.53 | 0.00 | 0.0 | 122.9 | 0.0 | 122.9 | 57.8 | 494 | 182 | 126674 | 2.8 | 0.12 | 126 | 0 | 0 | 0 | 0 |
| ab B | horde | 12 | 865 | 14.3 | 68.6 | 102.7 | 106.5 | 208.7 | 100.0 | 10.2 | 36.7 | 3.50 | 0.70 | 0.42 | 1.7 | 133.7 | 0.0 | 133.7 | 63.4 | 496 | 182 | 128275 | 3.9 | 0.14 | 131 | 0 | 0 | 0 | 0 |
| ab B | hordesw | 6 | 322 | 10.6 | 97.9 | 122.9 | 126.5 | 163.6 | 100.0 | 29.8 | 80.0 | 10.35 | 3.72 | 4.23 | 23.6 | 182.2 | 0.0 | 182.2 | 86.8 | 559 | 182 | 165388 | 4.4 | 0.07 | 157 | 0 | 0 | 0 | 0 |

p95 check: engine whole-run p95 (BO1_FRAMERUN, exact, includes loading) 108.83 ms; the estimate method over all windows 113.75 ms (+4.5 %).

### Lever schedule A/B (adjacent windows of one lever block, B minus A; mean and 95 % interval)

| block | lever | A | B | metric | A mean | B mean | B-A % | 95 % interval % | pairs |
|---|---|---|---|---|---|---|---|---|---|
| 1 | r_vita_midflush | r_vita_midflush 128 | r_vita_midflush 0 | fps | 14.89 | 16.84 | +13.1 | +6.1 .. +20.1 | 10 |
| 1 | r_vita_midflush | r_vita_midflush 128 | r_vita_midflush 0 | p50 ms | 66.36 | 58.52 | -11.8 | -18.4 .. -5.2 | 10 |
| 1 | r_vita_midflush | r_vita_midflush 128 | r_vita_midflush 0 | p99 ms | 99.71 | 90.27 | -9.5 | -29.8 .. +10.9 | 10 |
| 1 | r_vita_midflush | r_vita_midflush 128 | r_vita_midflush 0 | server ms | 8.55 | 8.48 | -0.9 | -15.0 .. +13.2 | 10 |
| 1 | r_vita_midflush | r_vita_midflush 128 | r_vita_midflush 0 | script ms | 3.16 | 2.91 | -7.9 | -22.9 .. +7.1 | 10 |
| 1 | r_vita_midflush | r_vita_midflush 128 | r_vita_midflush 0 | GPU vertex ms | 127.07 | 112.90 | -11.2 | -17.1 .. -5.2 | 10 |
| 1 | r_vita_midflush | r_vita_midflush 128 | r_vita_midflush 0 | GPU pixel ms | 0.00 | 0.00 | +0.0 | +0.0 .. +0.0 | 10 |
| 1 | r_vita_midflush | r_vita_midflush 128 | r_vita_midflush 0 | GPU-wait ms/frame | 60.67 | 52.37 | -13.7 | -19.5 .. -7.8 | 10 |
| 1 | r_vita_midflush | r_vita_midflush 128 | r_vita_midflush 0 | draws/frame (workload check) | 494.54 | 486.42 | -1.6 | -2.5 .. -0.8 | 10 |
| 1 | r_vita_midflush | r_vita_midflush 128 | r_vita_midflush 0 | actors (workload check) | 0.00 | 0.00 | +0.0 | +0.0 .. +0.0 | 10 |
| 1 | r_vita_midflush | r_vita_midflush 128 | r_vita_midflush 0 | mid-scene flushes/frame (lever check) | 3.52 | 0.30 | -91.5 | -96.0 .. -87.1 | 10 |
| 2 | r_vita_film | r_vita_film 2 | r_vita_film 1 | fps | 14.42 | 14.88 | +3.2 | -1.8 .. +8.1 | 10 |
| 2 | r_vita_film | r_vita_film 2 | r_vita_film 1 | p50 ms | 68.91 | 66.30 | -3.8 | -8.4 .. +0.9 | 10 |
| 2 | r_vita_film | r_vita_film 2 | r_vita_film 1 | p99 ms | 103.23 | 95.41 | -7.6 | -17.1 .. +2.0 | 10 |
| 2 | r_vita_film | r_vita_film 2 | r_vita_film 1 | server ms | 8.73 | 8.53 | -2.2 | -9.9 .. +5.4 | 10 |
| 2 | r_vita_film | r_vita_film 2 | r_vita_film 1 | script ms | 3.01 | 3.05 | +1.2 | -7.1 .. +9.5 | 10 |
| 2 | r_vita_film | r_vita_film 2 | r_vita_film 1 | GPU vertex ms | 131.63 | 128.92 | -2.1 | -7.0 .. +2.9 | 10 |
| 2 | r_vita_film | r_vita_film 2 | r_vita_film 1 | GPU pixel ms | 0.00 | 0.00 | +0.0 | +0.0 .. +0.0 | 10 |
| 2 | r_vita_film | r_vita_film 2 | r_vita_film 1 | GPU-wait ms/frame | 62.67 | 60.78 | -3.0 | -7.7 .. +1.7 | 10 |
| 2 | r_vita_film | r_vita_film 2 | r_vita_film 1 | draws/frame (workload check) | 494.48 | 490.69 | -0.8 | -1.7 .. +0.1 | 10 |
| 2 | r_vita_film | r_vita_film 2 | r_vita_film 1 | actors (workload check) | 0.00 | 0.00 | +0.0 | +0.0 .. +0.0 | 10 |
| 2 | r_vita_film | r_vita_film 2 | r_vita_film 1 | mid-scene flushes/frame (lever check) | 3.87 | 3.83 | -1.1 | -2.0 .. -0.2 | 10 |
| 3 | bo1_mod_ailod | bo1_mod_ailod 0 | bo1_mod_ailod 1 | fps | 10.54 | 10.30 | -2.2 | -4.6 .. +0.1 | 11 |
| 3 | bo1_mod_ailod | bo1_mod_ailod 0 | bo1_mod_ailod 1 | p50 ms | 94.02 | 95.95 | +2.1 | -0.5 .. +4.6 | 11 |
| 3 | bo1_mod_ailod | bo1_mod_ailod 0 | bo1_mod_ailod 1 | p99 ms | 130.29 | 138.89 | +6.6 | -4.1 .. +17.3 | 11 |
| 3 | bo1_mod_ailod | bo1_mod_ailod 0 | bo1_mod_ailod 1 | server ms | 29.99 | 30.47 | +1.6 | -4.5 .. +7.7 | 9 |
| 3 | bo1_mod_ailod | bo1_mod_ailod 0 | bo1_mod_ailod 1 | script ms | 10.69 | 10.81 | +1.1 | -8.6 .. +10.8 | 9 |
| 3 | bo1_mod_ailod | bo1_mod_ailod 0 | bo1_mod_ailod 1 | GPU vertex ms | 182.62 | 186.79 | +2.3 | -0.5 .. +5.1 | 11 |
| 3 | bo1_mod_ailod | bo1_mod_ailod 0 | bo1_mod_ailod 1 | GPU pixel ms | 0.00 | 0.00 | +0.0 | +0.0 .. +0.0 | 11 |
| 3 | bo1_mod_ailod | bo1_mod_ailod 0 | bo1_mod_ailod 1 | GPU-wait ms/frame | 87.74 | 88.84 | +1.3 | -1.2 .. +3.7 | 11 |
| 3 | bo1_mod_ailod | bo1_mod_ailod 0 | bo1_mod_ailod 1 | draws/frame (workload check) | 572.96 | 570.05 | -0.5 | -2.7 .. +1.7 | 11 |
| 3 | bo1_mod_ailod | bo1_mod_ailod 0 | bo1_mod_ailod 1 | actors (workload check) | 23.78 | 23.56 | -0.9 | -5.2 .. +3.3 | 9 |
| 3 | bo1_mod_ailod | bo1_mod_ailod 0 | bo1_mod_ailod 1 | mid-scene flushes/frame (lever check) | 4.47 | 4.46 | -0.4 | -2.7 .. +1.9 | 11 |
| 4 | r_vita_midflush | r_vita_midflush 128 | r_vita_midflush 0 | fps | 10.38 | 11.68 | +12.5 | +8.6 .. +16.4 | 10 |
| 4 | r_vita_midflush | r_vita_midflush 128 | r_vita_midflush 0 | p50 ms | 95.73 | 85.16 | -11.0 | -15.1 .. -7.0 | 10 |
| 4 | r_vita_midflush | r_vita_midflush 128 | r_vita_midflush 0 | p99 ms | 146.66 | 131.60 | -10.3 | -29.1 .. +8.6 | 10 |
| 4 | r_vita_midflush | r_vita_midflush 128 | r_vita_midflush 0 | server ms | 31.14 | 32.70 | +5.0 | +1.8 .. +8.3 | 10 |
| 4 | r_vita_midflush | r_vita_midflush 128 | r_vita_midflush 0 | script ms | 11.07 | 11.56 | +4.4 | -2.5 .. +11.3 | 10 |
| 4 | r_vita_midflush | r_vita_midflush 128 | r_vita_midflush 0 | GPU vertex ms | 181.18 | 166.65 | -8.0 | -11.6 .. -4.4 | 10 |
| 4 | r_vita_midflush | r_vita_midflush 128 | r_vita_midflush 0 | GPU pixel ms | 0.00 | 0.00 | +0.0 | +0.0 .. +0.0 | 10 |
| 4 | r_vita_midflush | r_vita_midflush 128 | r_vita_midflush 0 | GPU-wait ms/frame | 87.94 | 77.83 | -11.5 | -14.5 .. -8.5 | 10 |
| 4 | r_vita_midflush | r_vita_midflush 128 | r_vita_midflush 0 | draws/frame (workload check) | 564.01 | 551.37 | -2.2 | -4.0 .. -0.5 | 10 |
| 4 | r_vita_midflush | r_vita_midflush 128 | r_vita_midflush 0 | actors (workload check) | 23.80 | 23.70 | -0.4 | -3.1 .. +2.3 | 10 |
| 4 | r_vita_midflush | r_vita_midflush 128 | r_vita_midflush 0 | mid-scene flushes/frame (lever check) | 3.87 | 0.42 | -89.2 | -92.2 .. -86.3 | 10 |

Notes: scene rows leave out each scene's first 5 s window (warm-up) and windows that straddle two scenes. p50/p99 are medians of the engine's per-window values; max is the worst window. p95 is estimated (see the check above). Server figures are ms per server frame (20 Hz, 50 ms budget). GPU figures are the engine's own GPU phase timing (relative indicators). Counters are per rendered frame.
