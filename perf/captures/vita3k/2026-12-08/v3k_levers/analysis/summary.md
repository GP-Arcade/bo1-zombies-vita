# BO1 Zombies BENCH capture summary

Source: perf_p1.log (4582460 bytes)
Clocks: bo1zombies: clocks: cpu 444 MHz, bus 222 MHz, gpu 222 -> 222 MHz, gpu crossbar 166 -> 166 MHz
Memory: bo1zombies: 315 MB free user memory before the zone pool / PMem_Init: zone pool 289 MB (315 MB free, 26 MB kept free)
Settings: bo1zombies: settings.txt: +set com_maxfps 60 +set bo1_vita_res 960 +set r_zfar 0 +set r_lodScaleRigid 1 +set r_lodScaleSkinned 1 +set r_vita_modelspec 0.15 +set bo1_fpscounter 0 +set aim_vita_assist 1 +set snd_menu_master 1 +set snd_menu_music 1 +set snd_menu_sfx 1 +set snd_menu_voice 1 +set bo1_mod_fov 70 +set r_vita_clouds 1 +set r_vita_pretessslot 2048 +set bo1_vita_membars 0 +set bo1_vita_looksens 1.5 +set bo1_vita_invertlook 0 +set bo1_vita_gyro 0 +set bo1_vita_gyrosens 1 +set bo1_vita_reartouch 0 +set bo1_vita_fronttouch 1 +set bo1_vita_autosprint 0 +set r_vita_worldlight 1 +set r_vita_hdmodels 1 +set r_vita_film 2 +set bo1_vita_buttons 0 +set bo1_vita_aimsens 1 +set r_vita_shadows 1 
Frame budget: 16.67 ms (com_maxfps 60). Benchmark T0 = 30000 ms (default 30000 (no BO1_BENCH marker in the log)), 1 cycle(s).
Events: BO1_ABTEST 61, BO1_ACTORTIME 182, BO1_BUFUSE 185, BO1_CLOCKCOST 1, BO1_D3DCOUNT 182, BO1_EVWAIT 182, BO1_FRAMEFIRST 1, BO1_FRAMEHITCH 2000, BO1_FRAMEPERF 182, BO1_FRAMERUN 181, BO1_FXSTAT 182, BO1_GPUTIME 184, BO1_GPUWAIT 182, BO1_JQSPIN 182, BO1_JQSPIN2 182, BO1_JQTIME 182, BO1_NATIVE 364, BO1_RBTIME 182, BO1_SCRIPTLOAD 2, BO1_SNAPTIME 182, BO1_SVBUILTINS 182, BO1_SVHITCH 18175, BO1_SVPROF 182, BO1_SVSCRIPT 182, BO1_THREADCPU 182, BO1_ZONELOAD 16, BO1_ZONELOAD_TYPES 16

Benchmark mod log lines (SetClientViewAngle): 2

A/B test (bo1_abtest): 61 switches; phase 0 = A, 1 = B; commands seen: 0: bo1_mod_ailod 0;bo1_mod_ailod; 0: r_vita_film 2;r_vita_film; 0: r_vita_midflush 128;r_vita_midflush; 0: r_vita_shadows 1;r_vita_shadows; 1: bo1_mod_ailod 1;bo1_mod_ailod; 1: r_vita_film 1;r_vita_film; 1: r_vita_midflush 0;r_vita_midflush; 1: r_vita_shadows 0;r_vita_shadows

| group | scene | windows | frames | avg fps | p50 ms | p95 ms (est.) | p99 ms | max ms | >33 ms % | server ms/frame | server p99 | script ms | trace ms | actor ms | actors | GPU vertex ms | GPU pixel ms | GPU done ms | GPU-wait ms/frame | draws/frame | world draws/frame | tris (heaviest frame) | midflush/frame | pretess wait ms/frame | fx elems updated/frame | main CPU % | render CPU % | server CPU % | jobs CPU % (2 thr) |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| all | all windows | 182 | 13000 | 14.2 | 67.0 | 103.5 | 101.5 | 1617.9 | 99.3 | 14.0 | 45.5 | 5.05 | 1.24 | 0.98 | 5.8 | 137.7 | 0.0 | 137.7 | 65.4 | 496 | 182 | 133189 | 3.6 | 0.10 | 133 | 0 | 0 | 0 | 0 |
| all cycles | idle | 6 | 496 | 16.4 | 60.4 | 88.0 | 92.7 | 117.0 | 100.0 | 8.2 | 30.2 | 2.95 | 0.46 | 0.00 | 0.0 | 116.2 | 0.0 | 116.2 | 54.7 | 480 | 182 | 123502 | 1.9 | 0.10 | 124 | 0 | 0 | 0 | 0 |
| all cycles | sweep | 10 | 812 | 16.2 | 61.8 | 87.6 | 90.9 | 138.4 | 100.0 | 8.4 | 28.6 | 3.01 | 0.46 | 0.00 | 0.0 | 118.4 | 0.0 | 118.4 | 55.9 | 484 | 182 | 124810 | 3.2 | 0.13 | 125 | 0 | 0 | 0 | 0 |
| all cycles | horde | 14 | 1156 | 16.4 | 59.1 | 83.2 | 90.5 | 105.4 | 100.0 | 9.9 | 37.4 | 3.29 | 0.73 | 0.55 | 2.7 | 116.5 | 0.0 | 116.5 | 55.1 | 488 | 182 | 125697 | 3.8 | 0.11 | 127 | 0 | 0 | 0 | 0 |
| all cycles | hordesw | 10 | 574 | 11.4 | 89.8 | 114.8 | 124.2 | 141.5 | 100.0 | 30.3 | 76.0 | 11.77 | 3.47 | 3.65 | 23.0 | 169.2 | 0.0 | 169.2 | 81.2 | 541 | 184 | 153626 | 4.2 | 0.11 | 155 | 0 | 0 | 0 | 0 |
| cycle 1 | idle | 6 | 496 | 16.4 | 60.4 | 88.0 | 92.7 | 117.0 | 100.0 | 8.2 | 30.2 | 2.95 | 0.46 | 0.00 | 0.0 | 116.2 | 0.0 | 116.2 | 54.7 | 480 | 182 | 123502 | 1.9 | 0.10 | 124 | 0 | 0 | 0 | 0 |
| cycle 1 | sweep | 10 | 812 | 16.2 | 61.8 | 87.6 | 90.9 | 138.4 | 100.0 | 8.4 | 28.6 | 3.01 | 0.46 | 0.00 | 0.0 | 118.4 | 0.0 | 118.4 | 55.9 | 484 | 182 | 124810 | 3.2 | 0.13 | 125 | 0 | 0 | 0 | 0 |
| cycle 1 | horde | 14 | 1156 | 16.4 | 59.1 | 83.2 | 90.5 | 105.4 | 100.0 | 9.9 | 37.4 | 3.29 | 0.73 | 0.55 | 2.7 | 116.5 | 0.0 | 116.5 | 55.1 | 488 | 182 | 125697 | 3.8 | 0.11 | 127 | 0 | 0 | 0 | 0 |
| cycle 1 | hordesw | 10 | 574 | 11.4 | 89.8 | 114.8 | 124.2 | 141.5 | 100.0 | 30.3 | 76.0 | 11.77 | 3.47 | 3.65 | 23.0 | 169.2 | 0.0 | 169.2 | 81.2 | 541 | 184 | 153626 | 4.2 | 0.11 | 155 | 0 | 0 | 0 | 0 |
| ab A | idle | 3 | 235 | 15.6 | 64.0 | 83.0 | 89.2 | 96.0 | 100.0 | 8.5 | 29.0 | 3.19 | 0.41 | 0.00 | 0.0 | 121.9 | 0.0 | 121.9 | 58.4 | 483 | 183 | 123537 | 3.5 | 0.11 | 125 | 0 | 0 | 0 | 0 |
| ab A | sweep | 5 | 401 | 16.0 | 61.7 | 87.1 | 91.1 | 107.7 | 100.0 | 8.4 | 30.1 | 3.07 | 0.47 | 0.00 | 0.0 | 119.7 | 0.0 | 119.7 | 56.7 | 485 | 183 | 124537 | 3.6 | 0.14 | 125 | 0 | 0 | 0 | 0 |
| ab A | horde | 2 | 171 | 16.9 | 57.6 | 82.1 | 90.6 | 101.1 | 100.0 | 7.6 | 28.8 | 2.68 | 0.40 | 0.00 | 0.0 | 110.2 | 0.0 | 110.2 | 52.9 | 490 | 184 | 123755 | 3.8 | 0.09 | 123 | 0 | 0 | 0 | 0 |
| ab A | hordesw | 4 | 230 | 11.4 | 86.6 | 113.6 | 124.2 | 132.6 | 100.0 | 31.6 | 84.0 | 12.55 | 3.59 | 3.69 | 23.2 | 169.2 | 0.0 | 169.2 | 80.7 | 541 | 184 | 155586 | 4.2 | 0.13 | 155 | 0 | 0 | 0 | 0 |
| ab B | idle | 3 | 261 | 17.3 | 56.2 | 93.6 | 115.9 | 117.0 | 100.0 | 7.8 | 31.4 | 2.71 | 0.51 | 0.00 | 0.0 | 110.4 | 0.0 | 110.4 | 51.0 | 478 | 181 | 123467 | 0.3 | 0.10 | 123 | 0 | 0 | 0 | 0 |
| ab B | sweep | 5 | 411 | 16.3 | 62.0 | 88.5 | 89.2 | 138.4 | 100.0 | 8.4 | 27.0 | 2.95 | 0.45 | 0.00 | 0.0 | 117.0 | 0.0 | 117.0 | 55.1 | 484 | 182 | 125082 | 2.7 | 0.11 | 125 | 0 | 0 | 0 | 0 |
| ab B | horde | 12 | 985 | 16.3 | 60.0 | 83.5 | 90.5 | 105.4 | 100.0 | 10.3 | 38.8 | 3.39 | 0.78 | 0.65 | 3.2 | 117.6 | 0.0 | 117.6 | 55.5 | 487 | 182 | 126021 | 3.8 | 0.12 | 127 | 0 | 0 | 0 | 0 |
| ab B | hordesw | 6 | 344 | 11.3 | 90.7 | 115.8 | 123.6 | 141.5 | 100.0 | 29.5 | 70.6 | 11.25 | 3.39 | 3.61 | 22.8 | 169.3 | 0.0 | 169.3 | 81.5 | 540 | 185 | 152320 | 4.2 | 0.09 | 154 | 0 | 0 | 0 | 0 |

p95 check: engine whole-run p95 (BO1_FRAMERUN, exact, includes loading) 100.64 ms; the estimate method over all windows 103.47 ms (+2.8 %).

### Lever schedule A/B (adjacent windows of one lever block, B minus A; mean and 95 % interval)

| block | lever | A | B | metric | A mean | B mean | B-A % | 95 % interval % | pairs |
|---|---|---|---|---|---|---|---|---|---|
| 1 | r_vita_midflush | r_vita_midflush 128 | r_vita_midflush 0 | fps | 16.02 | 17.66 | +10.2 | +4.6 .. +15.8 | 10 |
| 1 | r_vita_midflush | r_vita_midflush 128 | r_vita_midflush 0 | p50 ms | 61.79 | 55.54 | -10.1 | -15.2 .. -5.0 | 10 |
| 1 | r_vita_midflush | r_vita_midflush 128 | r_vita_midflush 0 | p99 ms | 90.50 | 96.94 | +7.1 | -9.8 .. +24.1 | 10 |
| 1 | r_vita_midflush | r_vita_midflush 128 | r_vita_midflush 0 | server ms | 8.53 | 7.83 | -8.1 | -16.0 .. -0.3 | 10 |
| 1 | r_vita_midflush | r_vita_midflush 128 | r_vita_midflush 0 | script ms | 3.23 | 2.69 | -16.6 | -34.5 .. +1.3 | 10 |
| 1 | r_vita_midflush | r_vita_midflush 128 | r_vita_midflush 0 | GPU vertex ms | 117.95 | 108.26 | -8.2 | -13.4 .. -3.0 | 10 |
| 1 | r_vita_midflush | r_vita_midflush 128 | r_vita_midflush 0 | GPU pixel ms | 0.00 | 0.00 | +0.0 | +0.0 .. +0.0 | 10 |
| 1 | r_vita_midflush | r_vita_midflush 128 | r_vita_midflush 0 | GPU-wait ms/frame | 56.50 | 50.01 | -11.5 | -16.7 .. -6.3 | 10 |
| 1 | r_vita_midflush | r_vita_midflush 128 | r_vita_midflush 0 | draws/frame (workload check) | 487.38 | 477.97 | -1.9 | -3.2 .. -0.7 | 10 |
| 1 | r_vita_midflush | r_vita_midflush 128 | r_vita_midflush 0 | actors (workload check) | 0.00 | 0.00 | +0.0 | +0.0 .. +0.0 | 10 |
| 1 | r_vita_midflush | r_vita_midflush 128 | r_vita_midflush 0 | mid-scene flushes/frame (lever check) | 3.45 | 0.33 | -90.4 | -93.4 .. -87.5 | 10 |
| 2 | r_vita_film | r_vita_film 2 | r_vita_film 1 | fps | 16.50 | 16.66 | +1.0 | -5.2 .. +7.1 | 10 |
| 2 | r_vita_film | r_vita_film 2 | r_vita_film 1 | p50 ms | 59.50 | 60.06 | +0.9 | -5.3 .. +7.2 | 10 |
| 2 | r_vita_film | r_vita_film 2 | r_vita_film 1 | p99 ms | 91.80 | 95.20 | +3.7 | -17.5 .. +24.9 | 10 |
| 2 | r_vita_film | r_vita_film 2 | r_vita_film 1 | server ms | 8.41 | 8.04 | -4.3 | -13.2 .. +4.5 | 10 |
| 2 | r_vita_film | r_vita_film 2 | r_vita_film 1 | script ms | 3.13 | 2.93 | -6.2 | -20.6 .. +8.2 | 10 |
| 2 | r_vita_film | r_vita_film 2 | r_vita_film 1 | GPU vertex ms | 116.22 | 114.90 | -1.1 | -6.2 .. +4.0 | 10 |
| 2 | r_vita_film | r_vita_film 2 | r_vita_film 1 | GPU pixel ms | 0.00 | 0.00 | +0.0 | +0.0 .. +0.0 | 10 |
| 2 | r_vita_film | r_vita_film 2 | r_vita_film 1 | GPU-wait ms/frame | 54.92 | 54.43 | -0.9 | -6.8 .. +5.0 | 10 |
| 2 | r_vita_film | r_vita_film 2 | r_vita_film 1 | draws/frame (workload check) | 482.54 | 484.70 | +0.4 | -1.9 .. +2.8 | 10 |
| 2 | r_vita_film | r_vita_film 2 | r_vita_film 1 | actors (workload check) | 0.00 | 0.00 | +0.0 | +0.0 .. +0.0 | 10 |
| 2 | r_vita_film | r_vita_film 2 | r_vita_film 1 | mid-scene flushes/frame (lever check) | 3.77 | 3.79 | +0.4 | -1.9 .. +2.8 | 10 |
| 3 | bo1_mod_ailod | bo1_mod_ailod 0 | bo1_mod_ailod 1 | fps | 11.28 | 10.77 | -4.5 | -7.3 .. -1.7 | 11 |
| 3 | bo1_mod_ailod | bo1_mod_ailod 0 | bo1_mod_ailod 1 | p50 ms | 87.96 | 91.57 | +4.1 | +0.3 .. +7.9 | 11 |
| 3 | bo1_mod_ailod | bo1_mod_ailod 0 | bo1_mod_ailod 1 | p99 ms | 122.74 | 129.28 | +5.3 | -1.6 .. +12.3 | 11 |
| 3 | bo1_mod_ailod | bo1_mod_ailod 0 | bo1_mod_ailod 1 | server ms | 30.90 | 30.04 | -2.8 | -10.5 .. +5.0 | 11 |
| 3 | bo1_mod_ailod | bo1_mod_ailod 0 | bo1_mod_ailod 1 | script ms | 11.85 | 11.51 | -2.9 | -13.7 .. +7.9 | 11 |
| 3 | bo1_mod_ailod | bo1_mod_ailod 0 | bo1_mod_ailod 1 | GPU vertex ms | 170.85 | 178.43 | +4.4 | +2.0 .. +6.8 | 11 |
| 3 | bo1_mod_ailod | bo1_mod_ailod 0 | bo1_mod_ailod 1 | GPU pixel ms | 0.00 | 0.00 | +0.0 | +0.0 .. +0.0 | 11 |
| 3 | bo1_mod_ailod | bo1_mod_ailod 0 | bo1_mod_ailod 1 | GPU-wait ms/frame | 81.61 | 85.36 | +4.6 | +1.6 .. +7.5 | 11 |
| 3 | bo1_mod_ailod | bo1_mod_ailod 0 | bo1_mod_ailod 1 | draws/frame (workload check) | 552.12 | 551.52 | -0.1 | -1.5 .. +1.3 | 11 |
| 3 | bo1_mod_ailod | bo1_mod_ailod 0 | bo1_mod_ailod 1 | actors (workload check) | 23.09 | 23.45 | +1.6 | -1.4 .. +4.5 | 11 |
| 3 | bo1_mod_ailod | bo1_mod_ailod 0 | bo1_mod_ailod 1 | mid-scene flushes/frame (lever check) | 4.31 | 4.31 | -0.2 | -1.6 .. +1.3 | 11 |
| 4 | r_vita_shadows | r_vita_shadows 1 | r_vita_shadows 0 | fps | 10.56 | 11.20 | +6.1 | -1.8 .. +13.9 | 10 |
| 4 | r_vita_shadows | r_vita_shadows 1 | r_vita_shadows 0 | p50 ms | 92.96 | 87.60 | -5.8 | -13.3 .. +1.8 | 10 |
| 4 | r_vita_shadows | r_vita_shadows 1 | r_vita_shadows 0 | p99 ms | 146.06 | 123.48 | -15.5 | -26.1 .. -4.9 | 10 |
| 4 | r_vita_shadows | r_vita_shadows 1 | r_vita_shadows 0 | server ms | 31.90 | 32.84 | +3.0 | -8.2 .. +14.1 | 8 |
| 4 | r_vita_shadows | r_vita_shadows 1 | r_vita_shadows 0 | script ms | 12.47 | 11.70 | -6.2 | -19.2 .. +6.8 | 8 |
| 4 | r_vita_shadows | r_vita_shadows 1 | r_vita_shadows 0 | GPU vertex ms | 183.58 | 172.32 | -6.1 | -12.9 .. +0.6 | 10 |
| 4 | r_vita_shadows | r_vita_shadows 1 | r_vita_shadows 0 | GPU pixel ms | 0.00 | 0.00 | +0.0 | +0.0 .. +0.0 | 10 |
| 4 | r_vita_shadows | r_vita_shadows 1 | r_vita_shadows 0 | GPU-wait ms/frame | 87.48 | 82.45 | -5.8 | -13.3 .. +1.8 | 10 |
| 4 | r_vita_shadows | r_vita_shadows 1 | r_vita_shadows 0 | draws/frame (workload check) | 545.06 | 547.25 | +0.4 | -3.0 .. +3.8 | 10 |
| 4 | r_vita_shadows | r_vita_shadows 1 | r_vita_shadows 0 | actors (workload check) | 23.25 | 23.25 | +0.0 | -5.0 .. +5.0 | 8 |
| 4 | r_vita_shadows | r_vita_shadows 1 | r_vita_shadows 0 | mid-scene flushes/frame (lever check) | 4.26 | 4.28 | +0.4 | -2.9 .. +3.8 | 10 |
| 5 | r_vita_midflush | r_vita_midflush 128 | r_vita_midflush 0 | fps | 11.16 | 12.57 | +12.6 | +6.3 .. +18.9 | 10 |
| 5 | r_vita_midflush | r_vita_midflush 128 | r_vita_midflush 0 | p50 ms | 88.76 | 78.39 | -11.7 | -17.7 .. -5.6 | 10 |
| 5 | r_vita_midflush | r_vita_midflush 128 | r_vita_midflush 0 | p99 ms | 125.88 | 122.56 | -2.6 | -19.0 .. +13.7 | 10 |
| 5 | r_vita_midflush | r_vita_midflush 128 | r_vita_midflush 0 | server ms | 31.86 | 30.44 | -4.5 | -11.4 .. +2.4 | 10 |
| 5 | r_vita_midflush | r_vita_midflush 128 | r_vita_midflush 0 | script ms | 12.09 | 11.73 | -3.0 | -14.4 .. +8.3 | 10 |
| 5 | r_vita_midflush | r_vita_midflush 128 | r_vita_midflush 0 | GPU vertex ms | 168.96 | 154.81 | -8.4 | -13.2 .. -3.6 | 10 |
| 5 | r_vita_midflush | r_vita_midflush 128 | r_vita_midflush 0 | GPU pixel ms | 0.00 | 0.00 | +0.0 | +0.0 .. +0.0 | 10 |
| 5 | r_vita_midflush | r_vita_midflush 128 | r_vita_midflush 0 | GPU-wait ms/frame | 82.58 | 72.04 | -12.8 | -17.7 .. -7.8 | 10 |
| 5 | r_vita_midflush | r_vita_midflush 128 | r_vita_midflush 0 | draws/frame (workload check) | 556.32 | 534.52 | -3.9 | -6.0 .. -1.8 | 10 |
| 5 | r_vita_midflush | r_vita_midflush 128 | r_vita_midflush 0 | actors (workload check) | 23.60 | 23.80 | +0.8 | -2.1 .. +3.8 | 10 |
| 5 | r_vita_midflush | r_vita_midflush 128 | r_vita_midflush 0 | mid-scene flushes/frame (lever check) | 3.70 | 0.50 | -86.6 | -89.4 .. -83.8 | 10 |

Notes: scene rows leave out each scene's first 5 s window (warm-up) and windows that straddle two scenes. p50/p99 are medians of the engine's per-window values; max is the worst window. p95 is estimated (see the check above). Server figures are ms per server frame (20 Hz, 50 ms budget). GPU figures are the engine's own GPU phase timing (relative indicators). Counters are per rendered frame.
