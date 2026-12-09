# BO1 Zombies BENCH capture summary

Source: perf_cl.log (2736801 bytes)
Clocks: bo1zombies: clocks: cpu 444 MHz, bus 222 MHz, gpu 222 -> 222 MHz, gpu crossbar 166 -> 166 MHz
Memory: bo1zombies: 314 MB free user memory before the zone pool / PMem_Init: zone pool 288 MB (314 MB free, 26 MB kept free)
Settings: bo1zombies: settings.txt: +set com_maxfps 60 +set bo1_vita_res 960 +set r_zfar 0 +set r_lodScaleRigid 1 +set r_lodScaleSkinned 1 +set r_vita_modelspec 0.15 +set bo1_fpscounter 0 +set aim_vita_assist 1 +set snd_menu_master 1 +set snd_menu_music 1 +set snd_menu_sfx 1 +set snd_menu_voice 1 +set bo1_mod_fov 70 +set r_vita_clouds 1 +set r_vita_pretessslot 2048 +set bo1_vita_membars 0 +set bo1_vita_looksens 1.5 +set bo1_vita_invertlook 0 +set bo1_vita_gyro 0 +set bo1_vita_gyrosens 1 +set bo1_vita_reartouch 0 +set bo1_vita_fronttouch 1 +set bo1_vita_autosprint 0 +set r_vita_worldlight 1 +set r_vita_hdmodels 1 +set r_vita_film 2 +set bo1_vita_buttons 0 +set bo1_vita_aimsens 1 +set r_vita_shadows 1 
Frame budget: 16.67 ms (com_maxfps 60). Benchmark T0 = 30000 ms (default 30000 (no BO1_BENCH marker in the log)), 1 cycle(s).
Events: BO1_ABTEST 61, BO1_ACTORTIME 88, BO1_BUFUSE 90, BO1_CLOCKCOST 1, BO1_D3DCOUNT 88, BO1_EVWAIT 88, BO1_FRAMEFIRST 1, BO1_FRAMEHITCH 2000, BO1_FRAMEPERF 88, BO1_FRAMERUN 87, BO1_FXSTAT 88, BO1_GPUTIME 89, BO1_GPUWAIT 88, BO1_JQSPIN 88, BO1_JQSPIN2 88, BO1_JQTIME 88, BO1_NATIVE 176, BO1_RBTIME 88, BO1_SCRIPTLOAD 2, BO1_SNAPTIME 88, BO1_SVBUILTINS 88, BO1_SVHITCH 8788, BO1_SVPROF 88, BO1_SVSCRIPT 88, BO1_THREADCPU 88, BO1_ZONELOAD 16, BO1_ZONELOAD_TYPES 16

Benchmark mod log lines (SetClientViewAngle): 2

A/B test (bo1_abtest): 61 switches; phase 0 = A, 1 = B; commands seen: 0: fx_draw 1;fx_draw; 0: fx_enable 1;fx_enable; 0: quit; 0: r_zfar 0;r_zfar; 1: fx_draw 0;fx_draw; 1: fx_enable 0;fx_enable; 1: r_zfar 1000;r_zfar; 1: r_zfar 1500;r_zfar

| group | scene | windows | frames | avg fps | p50 ms | p95 ms (est.) | p99 ms | max ms | >33 ms % | server ms/frame | server p99 | script ms | trace ms | actor ms | actors | GPU vertex ms | GPU pixel ms | GPU done ms | GPU-wait ms/frame | draws/frame | world draws/frame | tris (heaviest frame) | midflush/frame | pretess wait ms/frame | fx elems updated/frame | main CPU % | render CPU % | server CPU % | jobs CPU % (2 thr) |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| all | all windows | 88 | 7039 | 15.9 | 59.1 | 95.6 | 96.6 | 1553.7 | 98.6 | 16.3 | 49.4 | 6.06 | 1.59 | 1.47 | 10.0 | 123.5 | 0.0 | 123.5 | 59.3 | 463 | 170 | 143225 | 3.6 | 0.18 | 125 | 0 | 0 | 0 | 0 |
| all cycles | idle | 6 | 567 | 18.8 | 51.5 | 88.0 | 75.0 | 221.0 | 100.0 | 7.0 | 30.8 | 2.47 | 0.40 | 0.00 | 0.0 | 102.3 | 0.0 | 102.3 | 48.4 | 435 | 159 | 126637 | 3.4 | 0.16 | 114 | 0 | 0 | 0 | 0 |
| all cycles | sweep | 10 | 917 | 18.2 | 55.5 | 73.2 | 79.0 | 95.8 | 99.9 | 7.4 | 28.3 | 2.61 | 0.42 | 0.00 | 0.0 | 104.5 | 0.0 | 104.5 | 49.9 | 428 | 160 | 127686 | 3.3 | 0.18 | 116 | 0 | 0 | 0 | 0 |
| all cycles | horde | 14 | 1286 | 18.3 | 55.1 | 74.9 | 79.6 | 98.2 | 99.9 | 7.8 | 32.1 | 2.72 | 0.42 | 0.00 | 0.0 | 104.7 | 0.0 | 104.7 | 49.9 | 427 | 172 | 127532 | 3.3 | 0.29 | 119 | 0 | 0 | 0 | 0 |
| all cycles | hordesw | 10 | 745 | 14.8 | 65.1 | 97.2 | 97.3 | 152.8 | 100.0 | 16.1 | 49.7 | 5.59 | 1.49 | 1.51 | 9.9 | 128.7 | 0.0 | 128.7 | 62.3 | 510 | 182 | 139762 | 4.0 | 0.10 | 136 | 0 | 0 | 0 | 0 |
| cycle 1 | idle | 6 | 567 | 18.8 | 51.5 | 88.0 | 75.0 | 221.0 | 100.0 | 7.0 | 30.8 | 2.47 | 0.40 | 0.00 | 0.0 | 102.3 | 0.0 | 102.3 | 48.4 | 435 | 159 | 126637 | 3.4 | 0.16 | 114 | 0 | 0 | 0 | 0 |
| cycle 1 | sweep | 10 | 917 | 18.2 | 55.5 | 73.2 | 79.0 | 95.8 | 99.9 | 7.4 | 28.3 | 2.61 | 0.42 | 0.00 | 0.0 | 104.5 | 0.0 | 104.5 | 49.9 | 428 | 160 | 127686 | 3.3 | 0.18 | 116 | 0 | 0 | 0 | 0 |
| cycle 1 | horde | 14 | 1286 | 18.3 | 55.1 | 74.9 | 79.6 | 98.2 | 99.9 | 7.8 | 32.1 | 2.72 | 0.42 | 0.00 | 0.0 | 104.7 | 0.0 | 104.7 | 49.9 | 427 | 172 | 127532 | 3.3 | 0.29 | 119 | 0 | 0 | 0 | 0 |
| cycle 1 | hordesw | 10 | 745 | 14.8 | 65.1 | 97.2 | 97.3 | 152.8 | 100.0 | 16.1 | 49.7 | 5.59 | 1.49 | 1.51 | 9.9 | 128.7 | 0.0 | 128.7 | 62.3 | 510 | 182 | 139762 | 4.0 | 0.10 | 136 | 0 | 0 | 0 | 0 |
| ab A | idle | 3 | 272 | 18.0 | 55.4 | 68.9 | 75.4 | 75.6 | 100.0 | 6.7 | 31.3 | 2.36 | 0.40 | 0.00 | 0.0 | 100.3 | 0.0 | 100.3 | 50.3 | 453 | 165 | 126784 | 3.5 | 0.14 | 123 | 0 | 0 | 0 | 0 |
| ab A | sweep | 5 | 437 | 17.4 | 55.6 | 73.9 | 79.7 | 87.3 | 100.0 | 7.3 | 24.2 | 2.57 | 0.43 | 0.00 | 0.0 | 102.0 | 0.0 | 102.0 | 52.1 | 434 | 169 | 127491 | 3.4 | 0.19 | 123 | 0 | 0 | 0 | 0 |
| ab A | horde | 6 | 518 | 17.2 | 56.6 | 78.3 | 86.3 | 96.3 | 100.0 | 7.6 | 32.3 | 2.65 | 0.42 | 0.00 | 0.0 | 101.0 | 0.0 | 101.0 | 52.5 | 439 | 185 | 127478 | 3.4 | 0.34 | 124 | 0 | 0 | 0 | 0 |
| ab B | idle | 3 | 295 | 19.6 | 49.1 | 123.8 | 74.7 | 221.0 | 100.0 | 7.4 | 30.2 | 2.57 | 0.40 | 0.00 | 0.0 | 104.2 | 0.0 | 104.2 | 46.5 | 417 | 139 | 126490 | 3.3 | 0.19 | 104 | 0 | 0 | 0 | 0 |
| ab B | sweep | 5 | 480 | 19.1 | 52.4 | 72.2 | 77.2 | 95.8 | 99.8 | 7.5 | 32.5 | 2.64 | 0.40 | 0.00 | 0.0 | 107.1 | 0.0 | 107.1 | 47.8 | 423 | 152 | 127881 | 3.3 | 0.16 | 109 | 0 | 0 | 0 | 0 |
| ab B | horde | 8 | 768 | 19.1 | 52.4 | 71.1 | 73.6 | 98.2 | 99.9 | 8.0 | 31.9 | 2.77 | 0.42 | 0.00 | 0.0 | 107.4 | 0.0 | 107.4 | 47.9 | 418 | 162 | 127572 | 3.3 | 0.25 | 116 | 0 | 0 | 0 | 0 |
| ab B | hordesw | 10 | 745 | 14.8 | 65.1 | 97.2 | 97.3 | 152.8 | 100.0 | 16.1 | 49.7 | 5.59 | 1.49 | 1.51 | 9.9 | 128.7 | 0.0 | 128.7 | 62.3 | 510 | 182 | 139762 | 4.0 | 0.10 | 136 | 0 | 0 | 0 | 0 |

p95 check: engine whole-run p95 (BO1_FRAMERUN, exact, includes loading) 91.48 ms; the estimate method over all windows 95.56 ms (+4.5 %).

### Lever schedule A/B (adjacent windows of one lever block, B minus A; mean and 95 % interval)

| block | lever | A | B | metric | A mean | B mean | B-A % | 95 % interval % | pairs |
|---|---|---|---|---|---|---|---|---|---|
| 1 | r_zfar | r_zfar 0 | r_zfar 1500 | fps | 17.75 | 19.30 | +8.7 | +5.0 .. +12.4 | 10 |
| 1 | r_zfar | r_zfar 0 | r_zfar 1500 | p50 ms | 55.66 | 50.55 | -9.2 | -12.3 .. -6.0 | 10 |
| 1 | r_zfar | r_zfar 0 | r_zfar 1500 | p99 ms | 78.11 | 102.79 | +31.6 | -40.7 .. +103.9 | 10 |
| 1 | r_zfar | r_zfar 0 | r_zfar 1500 | server ms | 7.12 | 7.43 | +4.5 | -2.1 .. +11.0 | 10 |
| 1 | r_zfar | r_zfar 0 | r_zfar 1500 | script ms | 2.58 | 2.66 | +3.1 | -8.6 .. +14.8 | 10 |
| 1 | r_zfar | r_zfar 0 | r_zfar 1500 | GPU vertex ms | 101.11 | 105.64 | +4.5 | +1.3 .. +7.7 | 10 |
| 1 | r_zfar | r_zfar 0 | r_zfar 1500 | GPU pixel ms | 0.00 | 0.00 | +0.0 | +0.0 .. +0.0 | 10 |
| 1 | r_zfar | r_zfar 0 | r_zfar 1500 | GPU-wait ms/frame | 51.19 | 47.00 | -8.2 | -11.4 .. -4.9 | 10 |
| 1 | r_zfar | r_zfar 0 | r_zfar 1500 | draws/frame (workload check) | 436.85 | 416.42 | -4.7 | -8.9 .. -0.5 | 10 |
| 1 | r_zfar | r_zfar 0 | r_zfar 1500 | actors (workload check) | 0.00 | 0.00 | +0.0 | +0.0 .. +0.0 | 10 |
| 1 | r_zfar | r_zfar 0 | r_zfar 1500 | mid-scene flushes/frame (lever check) | 3.41 | 3.25 | -4.7 | -8.8 .. -0.6 | 10 |
| 1 | r_zfar | r_zfar 0 | r_zfar 1500 | skinning jobs ms/frame (lever check) | 0.28 | 0.31 | +8.3 | -35.6 .. +52.2 | 10 |
| 2 | r_zfar | r_zfar 0 | r_zfar 1000 | fps | 17.42 | 20.80 | +19.4 | +16.7 .. +22.1 | 10 |
| 2 | r_zfar | r_zfar 0 | r_zfar 1000 | p50 ms | 56.34 | 46.90 | -16.8 | -19.2 .. -14.3 | 10 |
| 2 | r_zfar | r_zfar 0 | r_zfar 1000 | p99 ms | 78.93 | 69.48 | -12.0 | -18.1 .. -5.9 | 10 |
| 2 | r_zfar | r_zfar 0 | r_zfar 1000 | server ms | 6.94 | 7.83 | +12.8 | +2.3 .. +23.2 | 10 |
| 2 | r_zfar | r_zfar 0 | r_zfar 1000 | script ms | 2.35 | 2.72 | +15.5 | -5.6 .. +36.6 | 10 |
| 2 | r_zfar | r_zfar 0 | r_zfar 1000 | GPU vertex ms | 96.79 | 104.72 | +8.2 | +2.6 .. +13.8 | 10 |
| 2 | r_zfar | r_zfar 0 | r_zfar 1000 | GPU pixel ms | 0.00 | 0.00 | +0.0 | +0.0 .. +0.0 | 10 |
| 2 | r_zfar | r_zfar 0 | r_zfar 1000 | GPU-wait ms/frame | 51.80 | 43.37 | -16.3 | -18.5 .. -14.1 | 10 |
| 2 | r_zfar | r_zfar 0 | r_zfar 1000 | draws/frame (workload check) | 422.65 | 377.01 | -10.8 | -17.1 .. -4.5 | 10 |
| 2 | r_zfar | r_zfar 0 | r_zfar 1000 | actors (workload check) | 0.00 | 0.00 | +0.0 | +0.0 .. +0.0 | 10 |
| 2 | r_zfar | r_zfar 0 | r_zfar 1000 | mid-scene flushes/frame (lever check) | 3.30 | 2.95 | -10.7 | -17.1 .. -4.3 | 10 |
| 2 | r_zfar | r_zfar 0 | r_zfar 1000 | skinning jobs ms/frame (lever check) | 0.24 | 0.25 | +5.6 | -22.5 .. +33.6 | 10 |
| 3 | fx_draw | fx_draw 1 | fx_draw 0 | fps | 17.33 | 19.37 | +11.7 | +5.5 .. +18.0 | 6 |
| 3 | fx_draw | fx_draw 1 | fx_draw 0 | p50 ms | 56.42 | 51.03 | -9.6 | -16.4 .. -2.7 | 6 |
| 3 | fx_draw | fx_draw 1 | fx_draw 0 | p99 ms | 85.45 | 76.88 | -10.0 | -24.6 .. +4.6 | 6 |
| 3 | fx_draw | fx_draw 1 | fx_draw 0 | server ms | 8.09 | 8.11 | +0.4 | -5.4 .. +6.1 | 6 |
| 3 | fx_draw | fx_draw 1 | fx_draw 0 | script ms | 2.87 | 2.55 | -11.3 | -24.8 .. +2.3 | 6 |
| 3 | fx_draw | fx_draw 1 | fx_draw 0 | GPU vertex ms | 102.32 | 107.03 | +4.6 | -0.3 .. +9.5 | 6 |
| 3 | fx_draw | fx_draw 1 | fx_draw 0 | GPU pixel ms | 0.00 | 0.00 | +0.0 | +0.0 .. +0.0 | 6 |
| 3 | fx_draw | fx_draw 1 | fx_draw 0 | GPU-wait ms/frame | 52.06 | 47.39 | -9.0 | -14.4 .. -3.6 | 6 |
| 3 | fx_draw | fx_draw 1 | fx_draw 0 | draws/frame (workload check) | 441.01 | 403.24 | -8.6 | -20.1 .. +3.0 | 6 |
| 3 | fx_draw | fx_draw 1 | fx_draw 0 | actors (workload check) | 0.00 | 0.00 | +0.0 | +0.0 .. +0.0 | 6 |
| 3 | fx_draw | fx_draw 1 | fx_draw 0 | mid-scene flushes/frame (lever check) | 3.45 | 3.15 | -8.6 | -20.2 .. +3.0 | 6 |
| 3 | fx_draw | fx_draw 1 | fx_draw 0 | skinning jobs ms/frame (lever check) | 0.48 | 0.31 | -35.5 | -75.3 .. +4.3 | 6 |
| 4 | fx_draw | fx_draw 1 | fx_draw 0 | fps | 12.18 | 13.17 | +8.1 | +5.8 .. +10.3 | 6 |
| 4 | fx_draw | fx_draw 1 | fx_draw 0 | p50 ms | 80.81 | 74.39 | -7.9 | -11.4 .. -4.5 | 6 |
| 4 | fx_draw | fx_draw 1 | fx_draw 0 | p99 ms | 129.01 | 107.06 | -17.0 | -36.8 .. +2.8 | 6 |
| 4 | fx_draw | fx_draw 1 | fx_draw 0 | server ms | 29.70 | 29.89 | +0.7 | -3.9 .. +5.3 | 6 |
| 4 | fx_draw | fx_draw 1 | fx_draw 0 | script ms | 11.56 | 12.15 | +5.1 | -5.6 .. +15.8 | 6 |
| 4 | fx_draw | fx_draw 1 | fx_draw 0 | GPU vertex ms | 148.45 | 156.30 | +5.3 | -1.0 .. +11.6 | 6 |
| 4 | fx_draw | fx_draw 1 | fx_draw 0 | GPU pixel ms | 0.00 | 0.00 | +0.0 | +0.0 .. +0.0 | 6 |
| 4 | fx_draw | fx_draw 1 | fx_draw 0 | GPU-wait ms/frame | 75.24 | 70.77 | -5.9 | -8.1 .. -3.8 | 6 |
| 4 | fx_draw | fx_draw 1 | fx_draw 0 | draws/frame (workload check) | 487.12 | 463.64 | -4.8 | -10.2 .. +0.5 | 6 |
| 4 | fx_draw | fx_draw 1 | fx_draw 0 | actors (workload check) | 23.83 | 23.67 | -0.7 | -4.3 .. +2.9 | 6 |
| 4 | fx_draw | fx_draw 1 | fx_draw 0 | mid-scene flushes/frame (lever check) | 3.81 | 3.62 | -4.8 | -10.2 .. +0.5 | 6 |
| 4 | fx_draw | fx_draw 1 | fx_draw 0 | skinning jobs ms/frame (lever check) | 3.38 | 3.50 | +3.6 | -12.9 .. +20.1 | 6 |
| 5 | fx_enable | fx_enable 1 | fx_enable 0 | fps | 12.38 | 14.37 | +16.0 | +12.3 .. +19.7 | 6 |
| 5 | fx_enable | fx_enable 1 | fx_enable 0 | p50 ms | 79.56 | 67.34 | -15.4 | -19.0 .. -11.8 | 6 |
| 5 | fx_enable | fx_enable 1 | fx_enable 0 | p99 ms | 112.33 | 107.72 | -4.1 | -13.8 .. +5.6 | 6 |
| 5 | fx_enable | fx_enable 1 | fx_enable 0 | server ms | 28.03 | 26.09 | -6.9 | -14.3 .. +0.5 | 6 |
| 5 | fx_enable | fx_enable 1 | fx_enable 0 | script ms | 10.51 | 9.36 | -10.9 | -16.7 .. -5.2 | 6 |
| 5 | fx_enable | fx_enable 1 | fx_enable 0 | GPU vertex ms | 143.73 | 148.87 | +3.6 | -0.4 .. +7.5 | 6 |
| 5 | fx_enable | fx_enable 1 | fx_enable 0 | GPU pixel ms | 0.00 | 0.00 | +0.0 | +0.0 .. +0.0 | 6 |
| 5 | fx_enable | fx_enable 1 | fx_enable 0 | GPU-wait ms/frame | 74.57 | 64.77 | -13.1 | -16.0 .. -10.2 | 6 |
| 5 | fx_enable | fx_enable 1 | fx_enable 0 | draws/frame (workload check) | 503.80 | 462.86 | -8.1 | -16.3 .. +0.0 | 6 |
| 5 | fx_enable | fx_enable 1 | fx_enable 0 | actors (workload check) | 23.83 | 24.00 | +0.7 | -1.2 .. +2.6 | 6 |
| 5 | fx_enable | fx_enable 1 | fx_enable 0 | mid-scene flushes/frame (lever check) | 3.93 | 3.62 | -8.0 | -16.1 .. +0.1 | 6 |
| 5 | fx_enable | fx_enable 1 | fx_enable 0 | skinning jobs ms/frame (lever check) | 4.75 | 4.57 | -3.9 | -24.2 .. +16.5 | 6 |
| 6 | r_zfar | r_zfar 0 | r_zfar 1500 | fps | 11.88 | 13.52 | +13.8 | +10.3 .. +17.3 | 10 |
| 6 | r_zfar | r_zfar 0 | r_zfar 1500 | p50 ms | 83.84 | 73.04 | -12.9 | -16.1 .. -9.7 | 10 |
| 6 | r_zfar | r_zfar 0 | r_zfar 1500 | p99 ms | 114.69 | 109.64 | -4.4 | -11.9 .. +3.1 | 10 |
| 6 | r_zfar | r_zfar 0 | r_zfar 1500 | server ms | 29.16 | 27.55 | -5.5 | -8.9 .. -2.1 | 10 |
| 6 | r_zfar | r_zfar 0 | r_zfar 1500 | script ms | 11.31 | 10.46 | -7.6 | -16.5 .. +1.4 | 10 |
| 6 | r_zfar | r_zfar 0 | r_zfar 1500 | GPU vertex ms | 147.37 | 156.64 | +6.3 | +2.4 .. +10.2 | 10 |
| 6 | r_zfar | r_zfar 0 | r_zfar 1500 | GPU pixel ms | 0.00 | 0.00 | +0.0 | +0.0 .. +0.0 | 10 |
| 6 | r_zfar | r_zfar 0 | r_zfar 1500 | GPU-wait ms/frame | 77.71 | 68.18 | -12.3 | -15.4 .. -9.1 | 10 |
| 6 | r_zfar | r_zfar 0 | r_zfar 1500 | draws/frame (workload check) | 524.01 | 475.44 | -9.3 | -13.7 .. -4.9 | 10 |
| 6 | r_zfar | r_zfar 0 | r_zfar 1500 | actors (workload check) | 23.60 | 23.80 | +0.8 | -2.1 .. +3.8 | 10 |
| 6 | r_zfar | r_zfar 0 | r_zfar 1500 | mid-scene flushes/frame (lever check) | 4.09 | 3.71 | -9.2 | -13.7 .. -4.7 | 10 |
| 6 | r_zfar | r_zfar 0 | r_zfar 1500 | skinning jobs ms/frame (lever check) | 4.36 | 3.79 | -13.0 | -28.8 .. +2.7 | 10 |

Notes: scene rows leave out each scene's first 5 s window (warm-up) and windows that straddle two scenes. p50/p99 are medians of the engine's per-window values; max is the worst window. p95 is estimated (see the check above). Server figures are ms per server frame (20 Hz, 50 ms budget). GPU figures are the engine's own GPU phase timing (relative indicators). Counters are per rendered frame.
