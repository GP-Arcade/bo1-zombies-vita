# BO1 Zombies BENCH capture summary

Source: bo1_perf.log (5871444 bytes)
Clocks: bo1zombies: clocks: cpu 444 MHz, bus 222 MHz, gpu 111 -> 222 MHz, gpu crossbar 111 -> 166 MHz
Memory: bo1zombies: 227 MB free user memory before the zone pool / PMem_Init: zone pool 201 MB (227 MB free, 26 MB kept free)
Settings: bo1zombies: settings.txt: +set com_maxfps 60 +set bo1_vita_res 640 +set r_zfar 0 +set r_lodScaleRigid 1 +set r_lodScaleSkinned 1 +set r_vita_modelspec 0.15 +set bo1_fpscounter 0 +set aim_vita_assist 1 +set snd_menu_master 1 +set snd_menu_music 1 +set snd_menu_sfx 1 +set snd_menu_voice 1 +set bo1_mod_fov 70 +set r_vita_clouds 1 +set r_vita_pretessslot 2048 +set bo1_vita_membars 0 +set bo1_vita_looksens 1.5 +set bo1_vita_invertlook 0 +set bo1_vita_gyro 0 +set bo1_vita_gyrosens 1 +set bo1_vita_reartouch 0 +set bo1_vita_fronttouch 1 +set bo1_vita_autosprint 0 +set r_vita_worldlight 1 +set r_vita_hdmodels 1 +set r_vita_film 2 +set bo1_vita_buttons 0 +set bo1_vita_aimsens 1 +set r_vita_shadows 1 
Frame budget: 16.67 ms (com_maxfps 60). Benchmark T0 = 30000 ms (default 30000 (no BO1_BENCH marker in the log)), 3 cycle(s).
Events: BO1_ACTORTIME 159, BO1_BUFUSE 171, BO1_CLOCKCOST 1, BO1_D3DCOUNT 159, BO1_EVWAIT 159, BO1_FRAMEFIRST 1, BO1_FRAMEHITCH 4000, BO1_FRAMEPERF 159, BO1_FRAMERUN 157, BO1_FXSTAT 159, BO1_GPUTIME 169, BO1_GPUWAIT 159, BO1_JQSPIN 159, BO1_JQSPIN2 159, BO1_JQTIME 159, BO1_NATIVE 318, BO1_RBTIME 159, BO1_SCRIPTLOAD 2, BO1_SNAPTIME 159, BO1_SOUNDMIX 85, BO1_SVBUILTINS 151, BO1_SVHITCH 15194, BO1_SVPROF 151, BO1_SVSCRIPT 151, BO1_THREADCPU 159, BO1_ZONELOAD 26, BO1_ZONELOAD_TYPES 26

Benchmark mod log lines (SetClientViewAngle): 14950

| group | scene | windows | frames | avg fps | p50 ms | p95 ms (est.) | p99 ms | max ms | >33 ms % | server ms/frame | server p99 | script ms | trace ms | actor ms | actors | GPU vertex ms | GPU pixel ms | GPU done ms | GPU-wait ms/frame | draws/frame | world draws/frame | tris (heaviest frame) | midflush/frame | pretess wait ms/frame | fx elems updated/frame | main CPU % | render CPU % | server CPU % | jobs CPU % (2 thr) |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| all | all windows | 159 | 30893 | 38.8 | 26.3 | 36.7 | 37.0 | 3831.4 | 9.9 | 22.1 | 32.8 | 4.45 | 2.87 | 1.63 | 10.1 | 5.6 | 17.3 | 22.9 | 8.7 | 395 | 137 | 109281 | 3.1 | 1.74 | 102 | 85 | 50 | 45 | 46 |
| all cycles | idle | 18 | 3384 | 37.5 | 26.7 | 31.6 | 35.4 | 54.5 | 1.3 | 11.6 | 19.2 | 1.93 | 0.73 | 0.05 | 0.0 | 7.5 | 22.4 | 29.9 | 12.3 | 499 | 182 | 126025 | 3.9 | 3.35 | 109 | 68 | 54 | 27 | 47 |
| all cycles | sweep | 30 | 6841 | 45.5 | 22.3 | 28.6 | 29.0 | 58.0 | 0.5 | 11.3 | 17.9 | 1.87 | 0.61 | 0.00 | 0.0 | 7.5 | 18.9 | 26.3 | 13.8 | 252 | 96 | 67386 | 2.0 | 3.41 | 80 | 68 | 37 | 26 | 38 |
| all cycles | horde | 42 | 7215 | 34.3 | 30.4 | 40.4 | 41.1 | 72.3 | 25.8 | 24.7 | 36.4 | 4.99 | 3.32 | 2.06 | 13.6 | 5.1 | 18.1 | 23.1 | 6.1 | 531 | 182 | 143640 | 4.1 | 1.00 | 123 | 82 | 55 | 55 | 49 |
| all cycles | hordefull | 13 | 1928 | 29.5 | 34.7 | 45.4 | 46.2 | 72.3 | 61.6 | 36.5 | 49.7 | 8.08 | 5.89 | 3.69 | 23.8 | 2.8 | 14.2 | 16.9 | 0.8 | 568 | 182 | 162744 | 4.4 | 0.00 | 136 | 87 | 53 | 76 | 51 |
| all cycles | hordesw | 30 | 5656 | 37.6 | 25.5 | 36.6 | 42.6 | 74.2 | 8.8 | 37.8 | 49.7 | 8.31 | 6.20 | 3.91 | 23.8 | 4.0 | 12.3 | 16.3 | 2.1 | 296 | 96 | 96537 | 2.3 | 0.00 | 104 | 90 | 42 | 78 | 54 |
| cycle 1 | idle | 6 | 1136 | 37.8 | 26.6 | 31.3 | 34.0 | 48.3 | 0.8 | 11.2 | 18.1 | 1.93 | 0.71 | 0.00 | 0.0 | 7.4 | 22.4 | 29.9 | 12.2 | 496 | 182 | 124669 | 3.9 | 3.29 | 109 | 68 | 54 | 26 | 46 |
| cycle 1 | sweep | 10 | 2284 | 45.6 | 22.4 | 28.0 | 28.6 | 39.7 | 0.2 | 11.1 | 17.8 | 1.88 | 0.61 | 0.00 | 0.0 | 7.2 | 18.7 | 25.9 | 13.8 | 257 | 98 | 66850 | 2.0 | 3.34 | 79 | 67 | 38 | 26 | 37 |
| cycle 1 | horde | 14 | 2444 | 34.8 | 29.0 | 38.3 | 39.2 | 52.6 | 21.2 | 23.3 | 35.5 | 4.71 | 3.02 | 1.83 | 12.7 | 5.2 | 18.6 | 23.7 | 6.8 | 524 | 182 | 139763 | 4.1 | 1.18 | 122 | 80 | 54 | 53 | 48 |
| cycle 1 | hordefull | 4 | 607 | 30.2 | 33.6 | 41.7 | 45.2 | 52.6 | 52.1 | 36.1 | 49.8 | 7.97 | 5.80 | 3.60 | 23.5 | 2.8 | 14.7 | 17.4 | 0.9 | 557 | 182 | 157283 | 4.4 | 0.00 | 135 | 87 | 53 | 76 | 51 |
| cycle 1 | hordesw | 10 | 1907 | 38.1 | 26.0 | 36.4 | 40.4 | 56.2 | 8.8 | 37.1 | 49.6 | 8.06 | 6.05 | 3.85 | 23.6 | 4.1 | 12.4 | 16.5 | 2.4 | 299 | 97 | 96505 | 2.3 | 0.00 | 104 | 90 | 42 | 77 | 55 |
| cycle 2 | idle | 6 | 1127 | 37.5 | 26.7 | 31.5 | 34.2 | 46.6 | 1.2 | 12.0 | 20.4 | 1.95 | 0.75 | 0.12 | 0.0 | 7.7 | 22.3 | 30.0 | 12.3 | 498 | 182 | 126321 | 3.9 | 3.37 | 109 | 68 | 54 | 27 | 47 |
| cycle 2 | sweep | 10 | 2298 | 45.9 | 22.3 | 28.6 | 29.6 | 44.9 | 0.6 | 11.4 | 18.1 | 1.86 | 0.60 | 0.00 | 0.0 | 7.5 | 18.6 | 26.1 | 13.8 | 249 | 97 | 67051 | 1.9 | 3.31 | 79 | 69 | 37 | 26 | 39 |
| cycle 2 | horde | 14 | 2412 | 34.3 | 30.6 | 40.7 | 40.9 | 59.7 | 27.0 | 25.2 | 36.2 | 5.04 | 3.44 | 2.11 | 13.7 | 5.0 | 17.8 | 22.8 | 5.8 | 528 | 182 | 144297 | 4.1 | 0.88 | 123 | 83 | 55 | 56 | 50 |
| cycle 2 | hordefull | 4 | 588 | 29.2 | 34.7 | 45.8 | 48.7 | 59.7 | 65.0 | 37.3 | 49.1 | 8.22 | 6.14 | 3.75 | 24.0 | 2.8 | 13.9 | 16.7 | 0.7 | 560 | 181 | 162512 | 4.4 | 0.00 | 136 | 88 | 53 | 78 | 50 |
| cycle 2 | hordesw | 10 | 1880 | 37.5 | 25.6 | 36.2 | 42.0 | 68.3 | 8.2 | 37.9 | 49.7 | 8.36 | 6.29 | 3.90 | 23.8 | 4.0 | 12.4 | 16.4 | 2.1 | 296 | 96 | 95468 | 2.3 | 0.00 | 104 | 90 | 42 | 78 | 55 |
| cycle 3 | idle | 6 | 1121 | 37.3 | 26.5 | 31.9 | 39.8 | 54.5 | 1.9 | 11.7 | 19.2 | 1.92 | 0.71 | 0.04 | 0.0 | 7.6 | 22.4 | 30.0 | 12.3 | 503 | 182 | 127086 | 3.9 | 3.40 | 109 | 68 | 53 | 27 | 47 |
| cycle 3 | sweep | 10 | 2259 | 45.1 | 22.0 | 29.0 | 28.8 | 58.0 | 0.7 | 11.3 | 17.8 | 1.87 | 0.61 | 0.00 | 0.0 | 7.7 | 19.2 | 27.0 | 13.9 | 252 | 95 | 68257 | 2.0 | 3.57 | 82 | 69 | 37 | 26 | 39 |
| cycle 3 | horde | 14 | 2359 | 33.6 | 31.5 | 42.4 | 45.2 | 72.3 | 29.5 | 25.7 | 37.4 | 5.21 | 3.50 | 2.22 | 14.4 | 5.1 | 17.8 | 22.9 | 5.8 | 540 | 183 | 146861 | 4.2 | 0.94 | 124 | 83 | 55 | 56 | 49 |
| cycle 3 | hordefull | 5 | 733 | 29.2 | 35.5 | 48.4 | 46.1 | 72.3 | 66.8 | 36.0 | 50.1 | 8.06 | 5.76 | 3.71 | 23.8 | 2.8 | 14.0 | 16.8 | 0.8 | 582 | 184 | 167298 | 4.5 | 0.00 | 137 | 87 | 54 | 74 | 50 |
| cycle 3 | hordesw | 10 | 1869 | 37.3 | 25.1 | 37.3 | 44.2 | 74.2 | 9.2 | 38.5 | 49.9 | 8.52 | 6.25 | 3.98 | 23.9 | 4.0 | 12.1 | 16.1 | 2.0 | 295 | 94 | 97637 | 2.3 | 0.00 | 105 | 90 | 42 | 79 | 54 |

p95 check: engine whole-run p95 (BO1_FRAMERUN, exact, includes loading) 36.32 ms; the estimate method over all windows 36.75 ms (+1.2 %).

### Workload consistency between cycles (same scene, cycle 1 / 2 / 3 ... and spread)

| scene | metric | per cycle | spread % (max-min)/mean |
|---|---|---|---|
| idle | fps | 37.8 / 37.5 / 37.3 | 1.3 |
| idle | actors | 0.0 / 0.0 / 0.0 | 0.0 |
| idle | script ms | 1.9 / 1.9 / 1.9 | 1.5 |
| idle | server ms | 11.2 / 12.0 / 11.7 | 6.4 |
| idle | draws/frame | 496.4 / 498.0 / 502.9 | 1.3 |
| idle | tris heaviest | 124669.3 / 126320.7 / 127086.3 | 1.9 |
| idle | fx updated/frame | 109.4 / 109.2 / 109.2 | 0.2 |
| idle | GPU pixel ms | 22.4 / 22.3 / 22.4 | 0.4 |
| idle | GPU vertex ms | 7.4 / 7.7 / 7.6 | 3.1 |
| sweep | fps | 45.6 / 45.9 / 45.1 | 1.8 |
| sweep | actors | 0.0 / 0.0 / 0.0 | 0.0 |
| sweep | script ms | 1.9 / 1.9 / 1.9 | 1.0 |
| sweep | server ms | 11.1 / 11.4 / 11.3 | 1.9 |
| sweep | draws/frame | 256.5 / 248.6 / 252.2 | 3.1 |
| sweep | tris heaviest | 66850.2 / 67050.8 / 68257.2 | 2.1 |
| sweep | fx updated/frame | 79.2 / 79.2 / 82.3 | 3.8 |
| sweep | GPU pixel ms | 18.7 / 18.6 / 19.2 | 3.2 |
| sweep | GPU vertex ms | 7.2 / 7.5 / 7.7 | 7.6 |
| horde | fps | 34.8 / 34.3 / 33.6 | 3.5 |
| horde | actors | 12.7 / 13.7 / 14.4 | 12.1 |
| horde | script ms | 4.7 / 5.0 / 5.2 | 10.1 |
| horde | server ms | 23.3 / 25.2 / 25.7 | 9.5 |
| horde | draws/frame | 523.8 / 527.8 / 540.3 | 3.1 |
| horde | tris heaviest | 139762.6 / 144296.7 / 146861.1 | 4.9 |
| horde | fx updated/frame | 121.9 / 123.0 / 124.1 | 1.8 |
| horde | GPU pixel ms | 18.6 / 17.8 / 17.8 | 4.4 |
| horde | GPU vertex ms | 5.2 / 5.0 / 5.1 | 3.1 |
| hordefull | fps | 30.2 / 29.2 / 29.2 | 3.3 |
| hordefull | actors | 23.5 / 24.0 / 23.8 | 2.1 |
| hordefull | script ms | 8.0 / 8.2 / 8.1 | 3.1 |
| hordefull | server ms | 36.1 / 37.3 / 36.0 | 3.6 |
| hordefull | draws/frame | 556.9 / 560.5 / 582.0 | 4.4 |
| hordefull | tris heaviest | 157283.0 / 162511.5 / 167298.0 | 6.2 |
| hordefull | fx updated/frame | 135.4 / 136.4 / 136.5 | 0.8 |
| hordefull | GPU pixel ms | 14.7 / 13.9 / 14.0 | 5.6 |
| hordefull | GPU vertex ms | 2.8 / 2.8 / 2.8 | 2.7 |
| hordesw | fps | 38.1 / 37.5 / 37.3 | 2.2 |
| hordesw | actors | 23.6 / 23.8 / 23.9 | 1.3 |
| hordesw | script ms | 8.1 / 8.4 / 8.5 | 5.6 |
| hordesw | server ms | 37.1 / 37.9 / 38.5 | 3.5 |
| hordesw | draws/frame | 298.7 / 295.9 / 294.6 | 1.4 |
| hordesw | tris heaviest | 96504.8 / 95467.8 / 97637.4 | 2.2 |
| hordesw | fx updated/frame | 103.7 / 104.2 / 104.6 | 0.8 |
| hordesw | GPU pixel ms | 12.4 / 12.4 / 12.1 | 2.7 |
| hordesw | GPU vertex ms | 4.1 / 4.0 / 4.0 | 2.0 |

Notes: scene rows leave out each scene's first 5 s window (warm-up) and windows that straddle two scenes. p50/p99 are medians of the engine's per-window values; max is the worst window. p95 is estimated (see the check above). Server figures are ms per server frame (20 Hz, 50 ms budget). GPU figures are the engine's own GPU phase timing (relative indicators). Counters are per rendered frame.
