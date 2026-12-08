# BO1 Zombies BENCH capture summary

Source: bo1_perf.log (5514204 bytes)
Clocks: bo1zombies: clocks: cpu 444 MHz, bus 222 MHz, gpu 41 -> 222 MHz, gpu crossbar 111 -> 166 MHz
Memory: bo1zombies: 227 MB free user memory before the zone pool / PMem_Init: zone pool 201 MB (227 MB free, 26 MB kept free)
Settings: bo1zombies: settings.txt: +set com_maxfps 60 +set bo1_vita_res 960 +set r_zfar 0 +set r_lodScaleRigid 1 +set r_lodScaleSkinned 1 +set r_vita_modelspec 0.15 +set bo1_fpscounter 0 +set aim_vita_assist 1 +set snd_menu_master 1 +set snd_menu_music 1 +set snd_menu_sfx 1 +set snd_menu_voice 1 +set bo1_mod_fov 70 +set r_vita_clouds 1 +set r_vita_pretessslot 2048 +set bo1_vita_membars 0 +set bo1_vita_looksens 1.5 +set bo1_vita_invertlook 0 +set bo1_vita_gyro 0 +set bo1_vita_gyrosens 1 +set bo1_vita_reartouch 0 +set bo1_vita_fronttouch 1 +set bo1_vita_autosprint 0 +set r_vita_worldlight 1 +set r_vita_hdmodels 1 +set r_vita_film 2 +set bo1_vita_buttons 0 +set bo1_vita_aimsens 1 +set r_vita_shadows 1 
Frame budget: 16.67 ms (com_maxfps 60). Benchmark T0 = 30000 ms (default 30000 (no BO1_BENCH marker in the log)), 3 cycle(s).
Events: BO1_ABTEST 155, BO1_ACTORTIME 155, BO1_BUFUSE 167, BO1_CLOCKCOST 1, BO1_D3DCOUNT 155, BO1_EVWAIT 155, BO1_FRAMEFIRST 1, BO1_FRAMEHITCH 2733, BO1_FRAMEPERF 155, BO1_FRAMERUN 153, BO1_FXSTAT 155, BO1_GPUTIME 165, BO1_GPUWAIT 155, BO1_JQSPIN 155, BO1_JQSPIN2 155, BO1_JQTIME 155, BO1_NATIVE 310, BO1_RBTIME 155, BO1_SCRIPTLOAD 2, BO1_SNAPTIME 155, BO1_SOUNDMIX 82, BO1_SVBUILTINS 151, BO1_SVHITCH 15197, BO1_SVPROF 151, BO1_SVSCRIPT 151, BO1_THREADCPU 155, BO1_ZONELOAD 26, BO1_ZONELOAD_TYPES 26

Benchmark mod log lines (SetClientViewAngle): 14950

A/B test (bo1_abtest): 155 switches; phase 0 = A, 1 = B; commands seen: 0: r_vita_fastlmap 0; 1: r_vita_fastlmap 1

| group | scene | windows | frames | avg fps | p50 ms | p95 ms (est.) | p99 ms | max ms | >33 ms % | server ms/frame | server p99 | script ms | trace ms | actor ms | actors | GPU vertex ms | GPU pixel ms | GPU done ms | GPU-wait ms/frame | draws/frame | world draws/frame | tris (heaviest frame) | midflush/frame | pretess wait ms/frame | fx elems updated/frame | main CPU % | render CPU % | server CPU % | jobs CPU % (2 thr) |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| all | all windows | 155 | 29352 | 37.7 | 26.7 | 37.3 | 37.1 | 3833.4 | 10.9 | 21.8 | 32.2 | 4.12 | 2.91 | 1.65 | 10.2 | 6.1 | 18.2 | 24.3 | 8.9 | 405 | 141 | 115496 | 3.2 | 2.02 | 105 | 82 | 50 | 46 | 47 |
| all cycles | idle | 18 | 3334 | 36.9 | 27.1 | 31.8 | 35.7 | 60.7 | 1.5 | 11.6 | 19.3 | 1.93 | 0.72 | 0.05 | 0.0 | 7.9 | 22.8 | 30.6 | 12.7 | 495 | 182 | 128424 | 3.9 | 3.67 | 109 | 67 | 53 | 27 | 46 |
| all cycles | sweep | 30 | 6732 | 44.8 | 22.9 | 29.0 | 30.6 | 54.3 | 0.5 | 11.3 | 18.4 | 1.87 | 0.60 | 0.00 | 0.0 | 7.9 | 19.2 | 27.0 | 14.3 | 249 | 96 | 69750 | 1.9 | 3.62 | 80 | 67 | 36 | 26 | 38 |
| all cycles | horde | 42 | 7170 | 34.0 | 30.2 | 40.6 | 41.3 | 70.9 | 26.3 | 24.5 | 35.8 | 4.61 | 3.37 | 2.10 | 13.5 | 5.4 | 18.5 | 23.9 | 6.4 | 530 | 183 | 146681 | 4.1 | 1.17 | 123 | 82 | 55 | 54 | 49 |
| all cycles | hordefull | 13 | 1942 | 29.8 | 34.2 | 43.8 | 47.1 | 70.9 | 59.9 | 36.1 | 46.2 | 7.19 | 6.09 | 3.81 | 23.8 | 3.0 | 14.5 | 17.5 | 0.9 | 566 | 183 | 164187 | 4.4 | 0.00 | 136 | 88 | 53 | 75 | 51 |
| all cycles | hordesw | 30 | 5726 | 38.1 | 24.9 | 37.2 | 41.5 | 80.4 | 10.3 | 36.4 | 46.8 | 7.40 | 6.20 | 3.87 | 23.7 | 4.2 | 12.5 | 16.7 | 2.6 | 298 | 96 | 101004 | 2.3 | 0.00 | 104 | 90 | 42 | 75 | 56 |
| cycle 1 | idle | 6 | 1136 | 37.8 | 26.3 | 31.5 | 35.3 | 60.7 | 1.5 | 11.2 | 18.9 | 1.92 | 0.70 | 0.00 | 0.0 | 7.4 | 22.1 | 29.5 | 12.3 | 492 | 182 | 126234 | 3.8 | 3.25 | 109 | 68 | 53 | 26 | 45 |
| cycle 1 | sweep | 10 | 2246 | 44.8 | 22.9 | 28.5 | 29.6 | 39.5 | 0.2 | 11.2 | 18.3 | 1.88 | 0.61 | 0.00 | 0.0 | 7.5 | 19.0 | 26.6 | 14.2 | 252 | 98 | 69331 | 2.0 | 3.57 | 80 | 67 | 37 | 26 | 36 |
| cycle 1 | horde | 14 | 2434 | 34.7 | 29.0 | 38.5 | 37.3 | 48.5 | 22.0 | 22.8 | 34.9 | 4.29 | 3.00 | 1.86 | 12.7 | 5.6 | 18.9 | 24.5 | 7.1 | 524 | 182 | 142708 | 4.1 | 1.39 | 122 | 80 | 55 | 51 | 48 |
| cycle 1 | hordefull | 4 | 616 | 30.7 | 33.7 | 41.3 | 44.3 | 48.5 | 52.8 | 34.8 | 43.2 | 6.85 | 5.78 | 3.71 | 23.5 | 3.1 | 14.2 | 17.3 | 1.0 | 560 | 182 | 161866 | 4.4 | 0.00 | 135 | 88 | 54 | 73 | 51 |
| cycle 1 | hordesw | 10 | 1936 | 38.6 | 24.4 | 37.1 | 39.2 | 53.7 | 10.4 | 36.3 | 46.4 | 7.39 | 6.17 | 3.92 | 23.9 | 4.2 | 12.5 | 16.7 | 2.8 | 300 | 97 | 100379 | 2.3 | 0.00 | 105 | 90 | 42 | 75 | 56 |
| cycle 2 | idle | 6 | 1095 | 36.4 | 27.5 | 31.9 | 35.0 | 41.5 | 1.6 | 11.9 | 20.2 | 1.94 | 0.74 | 0.11 | 0.0 | 8.1 | 23.3 | 31.4 | 13.0 | 500 | 182 | 130878 | 3.9 | 3.90 | 110 | 67 | 53 | 27 | 46 |
| cycle 2 | sweep | 10 | 2240 | 44.7 | 23.2 | 29.6 | 32.2 | 46.2 | 0.8 | 11.3 | 18.1 | 1.87 | 0.60 | 0.00 | 0.0 | 8.1 | 19.3 | 27.4 | 14.3 | 247 | 96 | 70803 | 1.9 | 3.77 | 80 | 68 | 36 | 26 | 38 |
| cycle 2 | horde | 14 | 2387 | 34.0 | 30.3 | 41.2 | 41.3 | 57.4 | 26.9 | 24.9 | 36.4 | 4.64 | 3.45 | 2.17 | 13.6 | 5.5 | 18.6 | 24.1 | 6.2 | 532 | 183 | 148138 | 4.2 | 1.12 | 123 | 83 | 55 | 55 | 50 |
| cycle 2 | hordefull | 4 | 597 | 29.8 | 34.1 | 44.6 | 49.1 | 57.4 | 59.0 | 36.5 | 47.8 | 7.28 | 6.22 | 3.84 | 24.0 | 3.1 | 14.5 | 17.6 | 1.0 | 565 | 184 | 163106 | 4.4 | 0.00 | 136 | 87 | 53 | 76 | 51 |
| cycle 2 | hordesw | 10 | 1906 | 38.0 | 25.1 | 38.0 | 41.1 | 59.6 | 11.3 | 36.0 | 46.8 | 7.27 | 6.11 | 3.85 | 23.7 | 4.3 | 12.8 | 17.1 | 2.8 | 298 | 95 | 101320 | 2.3 | 0.00 | 104 | 90 | 42 | 75 | 56 |
| cycle 3 | idle | 6 | 1103 | 36.6 | 27.1 | 31.8 | 38.0 | 58.9 | 1.5 | 11.7 | 18.8 | 1.92 | 0.72 | 0.03 | 0.0 | 8.1 | 23.0 | 31.1 | 12.9 | 492 | 182 | 128160 | 3.8 | 3.86 | 109 | 67 | 52 | 27 | 46 |
| cycle 3 | sweep | 10 | 2246 | 44.8 | 22.1 | 28.9 | 30.4 | 54.3 | 0.6 | 11.4 | 18.8 | 1.87 | 0.60 | 0.00 | 0.0 | 7.9 | 19.2 | 27.1 | 14.3 | 246 | 95 | 69116 | 1.9 | 3.53 | 82 | 68 | 36 | 27 | 39 |
| cycle 3 | horde | 14 | 2349 | 33.4 | 31.7 | 41.9 | 44.5 | 70.9 | 30.3 | 25.8 | 36.1 | 4.90 | 3.67 | 2.27 | 14.3 | 5.2 | 18.0 | 23.1 | 5.8 | 535 | 183 | 149196 | 4.2 | 1.00 | 124 | 83 | 55 | 57 | 50 |
| cycle 3 | hordefull | 5 | 729 | 29.1 | 35.5 | 45.1 | 48.0 | 70.9 | 66.7 | 36.7 | 47.4 | 7.39 | 6.24 | 3.86 | 23.8 | 2.9 | 14.6 | 17.6 | 0.9 | 571 | 183 | 166910 | 4.5 | 0.00 | 136 | 88 | 53 | 76 | 51 |
| cycle 3 | hordesw | 10 | 1884 | 37.6 | 25.1 | 36.6 | 44.0 | 80.4 | 9.2 | 37.0 | 47.1 | 7.55 | 6.32 | 3.85 | 23.6 | 4.0 | 12.2 | 16.2 | 2.2 | 297 | 95 | 101314 | 2.3 | 0.00 | 104 | 90 | 41 | 77 | 55 |
| ab A | idle | 9 | 1665 | 36.9 | 27.2 | 31.7 | 35.9 | 52.5 | 1.4 | 11.4 | 19.0 | 1.91 | 0.70 | 0.00 | 0.0 | 7.8 | 22.8 | 30.6 | 12.8 | 495 | 182 | 128396 | 3.9 | 3.68 | 109 | 67 | 53 | 27 | 46 |
| ab A | sweep | 15 | 3385 | 45.1 | 22.8 | 28.9 | 30.8 | 54.3 | 0.5 | 11.3 | 18.3 | 1.87 | 0.59 | 0.00 | 0.0 | 7.8 | 19.1 | 26.9 | 14.5 | 234 | 90 | 61222 | 1.8 | 3.69 | 79 | 67 | 35 | 26 | 37 |
| ab A | horde | 21 | 3563 | 33.8 | 31.8 | 41.2 | 42.5 | 70.9 | 27.8 | 25.5 | 36.0 | 4.81 | 3.58 | 2.23 | 14.3 | 5.3 | 18.2 | 23.5 | 5.9 | 533 | 183 | 148400 | 4.2 | 1.05 | 124 | 83 | 55 | 56 | 49 |
| ab A | hordefull | 7 | 1046 | 29.8 | 34.2 | 44.4 | 47.9 | 70.9 | 59.3 | 36.6 | 46.7 | 7.30 | 6.20 | 3.83 | 23.9 | 3.0 | 14.4 | 17.4 | 0.9 | 567 | 183 | 165984 | 4.4 | 0.00 | 136 | 88 | 53 | 75 | 51 |
| ab A | hordesw | 15 | 2893 | 38.5 | 25.1 | 35.5 | 39.5 | 67.5 | 7.4 | 36.4 | 46.2 | 7.36 | 6.19 | 3.87 | 23.7 | 4.3 | 12.3 | 16.6 | 2.5 | 285 | 91 | 91495 | 2.2 | 0.00 | 103 | 90 | 42 | 75 | 56 |
| ab B | idle | 9 | 1669 | 37.0 | 26.9 | 31.8 | 35.6 | 60.7 | 1.6 | 11.8 | 19.6 | 1.94 | 0.75 | 0.10 | 0.0 | 7.9 | 22.8 | 30.7 | 12.7 | 495 | 182 | 128452 | 3.9 | 3.66 | 109 | 68 | 53 | 27 | 46 |
| ab B | sweep | 15 | 3347 | 44.5 | 23.0 | 29.2 | 30.4 | 53.9 | 0.5 | 11.3 | 18.6 | 1.87 | 0.61 | 0.00 | 0.0 | 7.9 | 19.3 | 27.2 | 14.0 | 263 | 102 | 78277 | 2.1 | 3.55 | 82 | 68 | 38 | 27 | 38 |
| ab B | horde | 21 | 3607 | 34.2 | 28.9 | 40.0 | 40.0 | 68.5 | 24.8 | 23.6 | 35.6 | 4.42 | 3.16 | 1.97 | 12.8 | 5.6 | 18.7 | 24.3 | 6.8 | 527 | 183 | 144961 | 4.1 | 1.29 | 122 | 81 | 55 | 53 | 49 |
| ab B | hordefull | 6 | 896 | 29.8 | 34.4 | 43.2 | 46.0 | 68.5 | 60.6 | 35.5 | 45.6 | 7.07 | 5.96 | 3.78 | 23.7 | 3.0 | 14.5 | 17.6 | 0.9 | 564 | 183 | 162091 | 4.4 | 0.00 | 136 | 88 | 53 | 75 | 51 |
| ab B | hordesw | 15 | 2833 | 37.7 | 24.8 | 38.3 | 43.1 | 80.4 | 13.3 | 36.5 | 47.4 | 7.44 | 6.22 | 3.87 | 23.7 | 4.1 | 12.6 | 16.7 | 2.7 | 311 | 101 | 110513 | 2.4 | 0.00 | 105 | 90 | 42 | 76 | 56 |

p95 check: engine whole-run p95 (BO1_FRAMERUN, exact, includes loading) 36.62 ms; the estimate method over all windows 37.34 ms (+2.0 %).

### Workload consistency between cycles (same scene, cycle 1 / 2 / 3 ... and spread)

| scene | metric | per cycle | spread % (max-min)/mean |
|---|---|---|---|
| idle | fps | 37.8 / 36.4 / 36.6 | 3.7 |
| idle | actors | 0.0 / 0.0 / 0.0 | 0.0 |
| idle | script ms | 1.9 / 1.9 / 1.9 | 1.0 |
| idle | server ms | 11.2 / 11.9 / 11.7 | 6.6 |
| idle | draws/frame | 492.4 / 500.4 / 491.5 | 1.8 |
| idle | tris heaviest | 126233.7 / 130878.3 / 128160.0 | 3.6 |
| idle | fx updated/frame | 109.5 / 109.5 / 109.4 | 0.2 |
| idle | GPU pixel ms | 22.1 / 23.3 / 23.0 | 5.2 |
| idle | GPU vertex ms | 7.4 / 8.1 / 8.1 | 9.1 |
| sweep | fps | 44.8 / 44.7 / 44.8 | 0.2 |
| sweep | actors | 0.0 / 0.0 / 0.0 | 0.0 |
| sweep | script ms | 1.9 / 1.9 / 1.9 | 0.4 |
| sweep | server ms | 11.2 / 11.3 / 11.4 | 2.3 |
| sweep | draws/frame | 252.3 / 247.3 / 245.9 | 2.6 |
| sweep | tris heaviest | 69330.8 / 70802.6 / 69115.6 | 2.4 |
| sweep | fx updated/frame | 79.5 / 79.6 / 81.9 | 3.0 |
| sweep | GPU pixel ms | 19.0 / 19.3 / 19.2 | 1.6 |
| sweep | GPU vertex ms | 7.5 / 8.1 / 7.9 | 7.1 |
| horde | fps | 34.7 / 34.0 / 33.4 | 3.7 |
| horde | actors | 12.7 / 13.6 / 14.3 | 11.6 |
| horde | script ms | 4.3 / 4.6 / 4.9 | 13.3 |
| horde | server ms | 22.8 / 24.9 / 25.8 | 12.4 |
| horde | draws/frame | 524.2 / 532.2 / 534.8 | 2.0 |
| horde | tris heaviest | 142707.9 / 148137.9 / 149196.1 | 4.4 |
| horde | fx updated/frame | 121.9 / 123.1 / 124.2 | 1.9 |
| horde | GPU pixel ms | 18.9 / 18.6 / 18.0 | 4.8 |
| horde | GPU vertex ms | 5.6 / 5.5 / 5.2 | 8.4 |
| hordefull | fps | 30.7 / 29.8 / 29.1 | 5.4 |
| hordefull | actors | 23.5 / 24.0 / 23.8 | 2.1 |
| hordefull | script ms | 6.9 / 7.3 / 7.4 | 7.5 |
| hordefull | server ms | 34.8 / 36.5 / 36.7 | 5.3 |
| hordefull | draws/frame | 560.1 / 565.0 / 570.8 | 1.9 |
| hordefull | tris heaviest | 161866.0 / 163105.8 / 166910.0 | 3.1 |
| hordefull | fx updated/frame | 135.0 / 136.0 / 136.4 | 1.1 |
| hordefull | GPU pixel ms | 14.2 / 14.5 / 14.6 | 3.0 |
| hordefull | GPU vertex ms | 3.1 / 3.1 / 2.9 | 5.3 |
| hordesw | fps | 38.6 / 38.0 / 37.6 | 2.8 |
| hordesw | actors | 23.9 / 23.7 / 23.6 | 1.3 |
| hordesw | script ms | 7.4 / 7.3 / 7.6 | 3.8 |
| hordesw | server ms | 36.3 / 36.0 / 37.0 | 2.8 |
| hordesw | draws/frame | 300.1 / 297.8 / 297.1 | 1.0 |
| hordesw | tris heaviest | 100378.8 / 101320.4 / 101313.6 | 0.9 |
| hordesw | fx updated/frame | 104.8 / 104.1 / 103.9 | 0.9 |
| hordesw | GPU pixel ms | 12.5 / 12.8 / 12.2 | 4.3 |
| hordesw | GPU vertex ms | 4.2 / 4.3 / 4.0 | 6.7 |

### Paired A/B (adjacent 5 s windows, B minus A; mean and 95 % interval)

| scene | metric | A mean | B mean | B-A | B-A % | 95 % interval % | pairs |
|---|---|---|---|---|---|---|---|
| idle | fps | 36.93 | 36.99 | +0.06 | +0.2 | -0.6 .. +1.0 | 15 |
| idle | p50 ms | 26.94 | 26.86 | -0.09 | -0.3 | -1.1 .. +0.5 | 15 |
| idle | p99 ms | 35.29 | 37.24 | +1.95 | +5.5 | -2.0 .. +13.1 | 15 |
| idle | server ms | 11.40 | 11.67 | +0.28 | +2.4 | -1.1 .. +6.0 | 15 |
| idle | script ms | 1.91 | 1.93 | +0.02 | +1.0 | -1.0 .. +3.1 | 15 |
| idle | GPU vertex ms | 7.82 | 7.93 | +0.11 | +1.4 | -2.5 .. +5.4 | 15 |
| idle | GPU pixel ms | 22.71 | 22.79 | +0.07 | +0.3 | -1.6 .. +2.3 | 15 |
| idle | GPU-wait ms/frame | 12.72 | 12.66 | -0.06 | -0.5 | -2.1 .. +1.2 | 15 |
| idle | draws/frame (workload check) | 494.79 | 494.73 | -0.06 | -0.0 | -0.5 .. +0.5 | 15 |
| idle | actors (workload check) | 0.00 | 0.00 | +0.00 | +0.0 | +0.0 .. +0.0 | 15 |
| sweep | fps | 45.60 | 45.19 | -0.41 | -0.9 | -5.5 .. +3.7 | 27 |
| sweep | p50 ms | 21.98 | 22.10 | +0.12 | +0.5 | -4.2 .. +5.2 | 27 |
| sweep | p99 ms | 29.40 | 29.58 | +0.17 | +0.6 | -4.6 .. +5.7 | 27 |
| sweep | server ms | 11.33 | 11.29 | -0.04 | -0.3 | -2.4 .. +1.7 | 27 |
| sweep | script ms | 1.87 | 1.87 | -0.00 | -0.3 | -1.7 .. +1.2 | 27 |
| sweep | GPU vertex ms | 7.90 | 7.93 | +0.03 | +0.3 | -4.9 .. +5.5 | 27 |
| sweep | GPU pixel ms | 18.87 | 18.99 | +0.12 | +0.6 | -4.3 .. +5.6 | 27 |
| sweep | GPU-wait ms/frame | 14.35 | 14.19 | -0.17 | -1.2 | -3.6 .. +1.3 | 27 |
| sweep | draws/frame (workload check) | 227.32 | 240.28 | +12.96 | +5.7 | -12.3 .. +23.7 | 27 |
| sweep | actors (workload check) | 0.00 | 0.00 | +0.00 | +0.0 | +0.0 .. +0.0 | 27 |
| horde | fps | 34.12 | 34.08 | -0.03 | -0.1 | -1.7 .. +1.5 | 39 |
| horde | p50 ms | 30.71 | 30.70 | -0.01 | -0.0 | -1.7 .. +1.6 | 39 |
| horde | p99 ms | 42.20 | 41.28 | -0.91 | -2.2 | -6.5 .. +2.2 | 39 |
| horde | server ms | 24.62 | 24.47 | -0.15 | -0.6 | -5.0 .. +3.8 | 39 |
| horde | script ms | 4.63 | 4.61 | -0.02 | -0.4 | -5.9 .. +5.1 | 39 |
| horde | GPU vertex ms | 5.45 | 5.38 | -0.06 | -1.2 | -6.9 .. +4.6 | 39 |
| horde | GPU pixel ms | 18.50 | 18.37 | -0.14 | -0.7 | -3.7 .. +2.3 | 39 |
| horde | GPU-wait ms/frame | 6.33 | 6.29 | -0.04 | -0.6 | -11.2 .. +10.0 | 39 |
| horde | draws/frame (workload check) | 530.40 | 529.98 | -0.41 | -0.1 | -0.9 .. +0.7 | 39 |
| horde | actors (workload check) | 13.59 | 13.74 | +0.15 | +1.1 | -6.2 .. +8.5 | 39 |
| hordefull | fps | 29.72 | 29.76 | +0.04 | +0.1 | -1.2 .. +1.4 | 10 |
| hordefull | p50 ms | 34.50 | 34.63 | +0.13 | +0.4 | -0.7 .. +1.4 | 10 |
| hordefull | p99 ms | 47.77 | 46.86 | -0.90 | -1.9 | -8.5 .. +4.7 | 10 |
| hordefull | server ms | 36.76 | 35.87 | -0.89 | -2.4 | -6.0 .. +1.1 | 10 |
| hordefull | script ms | 7.35 | 7.15 | -0.21 | -2.8 | -7.0 .. +1.4 | 10 |
| hordefull | GPU vertex ms | 3.01 | 3.05 | +0.04 | +1.3 | -2.6 .. +5.3 | 10 |
| hordefull | GPU pixel ms | 14.41 | 14.57 | +0.16 | +1.1 | -1.0 .. +3.3 | 10 |
| hordefull | GPU-wait ms/frame | 0.92 | 0.95 | +0.03 | +2.9 | -20.3 .. +26.2 | 10 |
| hordefull | draws/frame (workload check) | 565.64 | 566.25 | +0.61 | +0.1 | -1.4 .. +1.6 | 10 |
| hordefull | actors (workload check) | 23.90 | 23.80 | -0.10 | -0.4 | -3.1 .. +2.3 | 10 |
| hordesw | fps | 38.60 | 38.54 | -0.06 | -0.2 | -4.3 .. +4.0 | 27 |
| hordesw | p50 ms | 25.98 | 25.77 | -0.21 | -0.8 | -5.4 .. +3.8 | 27 |
| hordesw | p99 ms | 40.22 | 42.09 | +1.87 | +4.7 | -5.1 .. +14.4 | 27 |
| hordesw | server ms | 36.41 | 36.44 | +0.03 | +0.1 | -1.7 .. +1.9 | 27 |
| hordesw | script ms | 7.38 | 7.43 | +0.05 | +0.7 | -1.8 .. +3.2 | 27 |
| hordesw | GPU vertex ms | 4.27 | 4.25 | -0.02 | -0.4 | -5.3 .. +4.4 | 27 |
| hordesw | GPU pixel ms | 12.33 | 12.43 | +0.09 | +0.8 | -2.3 .. +3.8 | 27 |
| hordesw | GPU-wait ms/frame | 2.58 | 2.86 | +0.28 | +10.6 | -6.6 .. +27.9 | 27 |
| hordesw | draws/frame (workload check) | 279.10 | 286.82 | +7.72 | +2.8 | -12.1 .. +17.7 | 27 |
| hordesw | actors (workload check) | 23.74 | 23.74 | +0.00 | +0.0 | -1.6 .. +1.6 | 27 |

Notes: scene rows leave out each scene's first 5 s window (warm-up) and windows that straddle two scenes. p50/p99 are medians of the engine's per-window values; max is the worst window. p95 is estimated (see the check above). Server figures are ms per server frame (20 Hz, 50 ms budget). GPU figures are the engine's own GPU phase timing (relative indicators). Counters are per rendered frame.
