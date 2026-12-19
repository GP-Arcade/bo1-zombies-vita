# BO1 Zombies BENCH capture summary

Source: perf.log (5322884 bytes)
Clocks: bo1zombies: clocks: cpu 444 MHz, bus 222 MHz, gpu 222 -> 222 MHz, gpu crossbar 166 -> 166 MHz
Memory: bo1zombies: 314 MB free user memory before the zone pool / PMem_Init: zone pool 288 MB (314 MB free, 26 MB kept free)
Settings: bo1zombies: settings.txt: +set com_maxfps 60 +set bo1_vita_res 960 +set r_zfar 0 +set r_lodScaleRigid 1 +set r_lodScaleSkinned 1 +set r_vita_modelspec 0.15 +set bo1_fpscounter 0 +set aim_vita_assist 1 +set snd_menu_master 1 +set snd_menu_music 1 +set snd_menu_sfx 1 +set snd_menu_voice 1 +set bo1_mod_fov 70 +set r_vita_clouds 1 +set r_vita_pretessslot 2048 +set bo1_vita_membars 0 +set bo1_vita_looksens 1.5 +set bo1_vita_invertlook 0 +set bo1_vita_gyro 0 +set bo1_vita_gyrosens 1 +set bo1_vita_reartouch 0 +set bo1_vita_fronttouch 1 +set bo1_vita_autosprint 0 +set r_vita_worldlight 1 +set r_vita_hdmodels 1 +set r_vita_film 2 +set bo1_vita_buttons 0 +set bo1_vita_aimsens 1 +set r_vita_shadows 1 
Frame budget: 16.67 ms (com_maxfps 60). Benchmark T0 = 30000 ms (default 30000 (no BO1_BENCH marker in the log)), 1 cycle(s).
Events: BO1_ABTEST 168, BO1_ACTORTIME 175, BO1_BUFUSE 178, BO1_CLOCKCOST 1, BO1_D3DCOUNT 175, BO1_EVWAIT 175, BO1_EYEPROF 175, BO1_FRAMEFIRST 1, BO1_FRAMEHITCH 2000, BO1_FRAMEPERF 175, BO1_FRAMERUN 174, BO1_FXPROF 1022, BO1_FXPROF_DEF 52, BO1_FXPROF_TOTAL 175, BO1_FXSTAT 175, BO1_GPUTIME 177, BO1_GPUWAIT 175, BO1_JQSPIN 175, BO1_JQSPIN2 175, BO1_JQTIME 175, BO1_NATIVE 350, BO1_RBTIME 175, BO1_SCRIPTLOAD 2, BO1_SKELPROF 175, BO1_SNAPTIME 175, BO1_SVBUILTINS 174, BO1_SVHITCH 17468, BO1_SVPROF 174, BO1_SVSCRIPT 174, BO1_THREADCPU 175, BO1_ZONELOAD 16, BO1_ZONELOAD_TYPES 16

Benchmark mod log lines (SetClientViewAngle): 67

A/B test (bo1_abtest): 168 switches; phase 0 = A, 1 = B; commands seen: 0: fx_draw 0;fx_draw; 0: fxthin 199;fxthin; 0: fxthin 1;fxthin; 0: fxthin 2;fxthin; 0: r_drawSModels 0;r_drawSModels; 0: r_vita_clouds 0;r_vita_clouds; 0: r_zfar 1000;r_zfar; 0: r_zfar 1500;r_zfar; 0: r_zfar 2000;r_zfar; 0: r_zfar;r_lodScaleRigid;fx_vita_cullsize;fx_vita_density;fx_mod_offscreenDraw;fx_mod_offscreenUpdateMs;fx_mod_loopSkip;fx_cull_elem_draw;fxthin;fxthin_status;base0; 0: r_zfar;r_lodScaleRigid;fx_vita_cullsize;fx_vita_density;fx_mod_offscreenDraw;fx_mod_offscreenUpdateMs;fx_mod_loopSkip;fx_cull_elem_draw;fxthin;fxthin_status;base10; 0: restore;fxthin 0;fxthin; 0: restore;r_drawSModels 1;r_drawSModels; 0: restore;r_vita_clouds 1;r_vita_clouds; 0: restore;r_zfar 0;r_zfar; 1: fx_draw 0;fx_draw; 1: fxthin 199;fxthin; 1: fxthin 1;fxthin; 1: fxthin 2;fxthin; 1: quit; 1: r_drawSModels 0;r_drawSModels; 1: r_vita_clouds 0;r_vita_clouds; 1: r_zfar 1000;r_zfar; 1: r_zfar 1500;r_zfar; 1: r_zfar 2000;r_zfar; 1: r_zfar;r_lodScaleRigid;fx_vita_cullsize;fx_vita_density;fx_mod_offscreenDraw;fx_mod_offscreenUpdateMs;fx_mod_loopSkip;fx_cull_elem_draw;fxthin;fxthin_status;base0; 1: r_zfar;r_lodScaleRigid;fx_vita_cullsize;fx_vita_density;fx_mod_offscreenDraw;fx_mod_offscreenUpdateMs;fx_mod_loopSkip;fx_cull_elem_draw;fxthin;fxthin_status;base10; 1: restore;fx_draw 1;fx_draw; 1: restore;fxthin 0;fxthin; 1: restore;r_zfar 0;r_zfar

| group | scene | windows | frames | avg fps | p50 ms | p95 ms (est.) | p99 ms | max ms | >33 ms % | server ms/frame | server p99 | script ms | trace ms | actor ms | actors | GPU vertex ms | GPU pixel ms | GPU done ms | GPU-wait ms/frame | draws/frame | world draws/frame | tris (heaviest frame) | midflush/frame | pretess wait ms/frame | fx elems updated/frame | main CPU % | render CPU % | server CPU % | jobs CPU % (2 thr) |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| all | all windows | 175 | 13149 | 14.9 | 68.1 | 98.6 | 100.7 | 1982.9 | 98.3 | 8.9 | 33.6 | 3.32 | 0.57 | 0.00 | 0.0 | 133.5 | 0.0 | 133.5 | 64.5 | 318 | 91 | 112528 | 2.5 | 0.13 | 187 | 0 | 0 | 0 | 0 |

p95 check: engine whole-run p95 (BO1_FRAMERUN, exact, includes loading) 94.54 ms; the estimate method over all windows 98.62 ms (+4.3 %).

### Lever schedule A/B (adjacent windows of one lever block, B minus A; mean and 95 % interval)

| block | lever | A | B | metric | A mean | B mean | B-A % | 95 % interval % | pairs |
|---|---|---|---|---|---|---|---|---|---|
| 1 | r_zfar | r_zfar | r_zfar | fps | 13.82 | 13.61 | -1.6 | -12.2 .. +9.1 | 13 |
| 1 | r_zfar | r_zfar | r_zfar | p50 ms | 73.50 | 73.80 | +0.4 | -9.6 .. +10.4 | 13 |
| 1 | r_zfar | r_zfar | r_zfar | p99 ms | 99.53 | 150.77 | +51.5 | -0.8 .. +103.8 | 13 |
| 1 | r_zfar | r_zfar | r_zfar | server ms | 9.18 | 9.19 | +0.1 | -9.4 .. +9.5 | 13 |
| 1 | r_zfar | r_zfar | r_zfar | script ms | 3.32 | 3.46 | +4.2 | -12.7 .. +21.1 | 13 |
| 1 | r_zfar | r_zfar | r_zfar | GPU vertex ms | 143.86 | 145.26 | +1.0 | -9.9 .. +11.9 | 13 |
| 1 | r_zfar | r_zfar | r_zfar | GPU pixel ms | 0.00 | 0.00 | +0.0 | +0.0 .. +0.0 | 13 |
| 1 | r_zfar | r_zfar | r_zfar | GPU-wait ms/frame | 69.01 | 69.70 | +1.0 | -9.2 .. +11.2 | 13 |
| 1 | r_zfar | r_zfar | r_zfar | draws/frame (workload check) | 371.65 | 382.28 | +2.9 | -10.7 .. +16.4 | 13 |
| 1 | r_zfar | r_zfar | r_zfar | actors (workload check) | 0.00 | 0.00 | +0.0 | +0.0 .. +0.0 | 13 |
| 1 | r_zfar | r_zfar | r_zfar | mid-scene flushes/frame (lever check) | 2.90 | 2.99 | +3.0 | -10.6 .. +16.5 | 13 |
| 1 | r_zfar | r_zfar | r_zfar | skinning jobs ms/frame (lever check) | 0.92 | 0.70 | -23.8 | -58.6 .. +10.9 | 13 |
| 2 | fxthin | fxthin 1 | fxthin 1 | fps | 14.51 | 14.72 | +1.5 | -3.7 .. +6.6 | 44 |
| 2 | fxthin | fxthin 1 | fxthin 1 | p50 ms | 69.31 | 68.41 | -1.3 | -5.9 .. +3.3 | 44 |
| 2 | fxthin | fxthin 1 | fxthin 1 | p99 ms | 102.26 | 101.49 | -0.7 | -14.7 .. +13.2 | 44 |
| 2 | fxthin | fxthin 1 | fxthin 1 | server ms | 8.03 | 8.19 | +2.0 | -1.0 .. +5.0 | 44 |
| 2 | fxthin | fxthin 1 | fxthin 1 | script ms | 3.08 | 3.17 | +3.1 | -2.4 .. +8.6 | 44 |
| 2 | fxthin | fxthin 1 | fxthin 1 | GPU vertex ms | 136.18 | 133.89 | -1.7 | -6.2 .. +2.8 | 44 |
| 2 | fxthin | fxthin 1 | fxthin 1 | GPU pixel ms | 0.00 | 0.00 | +0.0 | +0.0 .. +0.0 | 44 |
| 2 | fxthin | fxthin 1 | fxthin 1 | GPU-wait ms/frame | 65.48 | 64.60 | -1.3 | -5.8 .. +3.1 | 44 |
| 2 | fxthin | fxthin 1 | fxthin 1 | draws/frame (workload check) | 323.62 | 323.97 | +0.1 | -7.0 .. +7.2 | 44 |
| 2 | fxthin | fxthin 1 | fxthin 1 | actors (workload check) | 0.00 | 0.00 | +0.0 | +0.0 .. +0.0 | 44 |
| 2 | fxthin | fxthin 1 | fxthin 1 | mid-scene flushes/frame (lever check) | 2.53 | 2.53 | +0.2 | -6.9 .. +7.2 | 44 |
| 2 | fxthin | fxthin 1 | fxthin 1 | skinning jobs ms/frame (lever check) | 0.78 | 0.75 | -3.8 | -22.9 .. +15.4 | 44 |
| 3 | fx_draw | fx_draw 0 | fx_draw 0 | fps | 15.32 | 15.08 | -1.6 | -10.3 .. +7.2 | 13 |
| 3 | fx_draw | fx_draw 0 | fx_draw 0 | p50 ms | 65.86 | 66.09 | +0.3 | -8.6 .. +9.3 | 13 |
| 3 | fx_draw | fx_draw 0 | fx_draw 0 | p99 ms | 97.60 | 97.74 | +0.1 | -13.4 .. +13.7 | 13 |
| 3 | fx_draw | fx_draw 0 | fx_draw 0 | server ms | 8.63 | 8.59 | -0.5 | -5.3 .. +4.4 | 13 |
| 3 | fx_draw | fx_draw 0 | fx_draw 0 | script ms | 3.24 | 3.40 | +4.8 | -4.8 .. +14.4 | 13 |
| 3 | fx_draw | fx_draw 0 | fx_draw 0 | GPU vertex ms | 130.86 | 130.92 | +0.0 | -8.9 .. +8.9 | 13 |
| 3 | fx_draw | fx_draw 0 | fx_draw 0 | GPU pixel ms | 0.00 | 0.00 | +0.0 | +0.0 .. +0.0 | 13 |
| 3 | fx_draw | fx_draw 0 | fx_draw 0 | GPU-wait ms/frame | 63.02 | 63.38 | +0.6 | -8.1 .. +9.2 | 13 |
| 3 | fx_draw | fx_draw 0 | fx_draw 0 | draws/frame (workload check) | 278.90 | 279.25 | +0.1 | -13.1 .. +13.4 | 13 |
| 3 | fx_draw | fx_draw 0 | fx_draw 0 | actors (workload check) | 0.00 | 0.00 | +0.0 | +0.0 .. +0.0 | 13 |
| 3 | fx_draw | fx_draw 0 | fx_draw 0 | mid-scene flushes/frame (lever check) | 2.18 | 2.18 | +0.2 | -13.0 .. +13.4 | 13 |
| 3 | fx_draw | fx_draw 0 | fx_draw 0 | skinning jobs ms/frame (lever check) | 0.89 | 0.84 | -5.5 | -52.5 .. +41.5 | 13 |
| 4 | r_drawSModels | r_drawSModels 0 | r_drawSModels 0 | fps | 22.04 | 22.42 | +1.7 | -4.3 .. +7.8 | 13 |
| 4 | r_drawSModels | r_drawSModels 0 | r_drawSModels 0 | p50 ms | 44.72 | 44.37 | -0.8 | -6.5 .. +5.0 | 13 |
| 4 | r_drawSModels | r_drawSModels 0 | r_drawSModels 0 | p99 ms | 66.16 | 64.95 | -1.8 | -11.7 .. +8.0 | 13 |
| 4 | r_drawSModels | r_drawSModels 0 | r_drawSModels 0 | server ms | 9.40 | 9.43 | +0.3 | -9.1 .. +9.7 | 13 |
| 4 | r_drawSModels | r_drawSModels 0 | r_drawSModels 0 | script ms | 3.49 | 3.46 | -0.9 | -10.9 .. +9.2 | 13 |
| 4 | r_drawSModels | r_drawSModels 0 | r_drawSModels 0 | GPU vertex ms | 89.16 | 85.59 | -4.0 | -9.1 .. +1.1 | 13 |
| 4 | r_drawSModels | r_drawSModels 0 | r_drawSModels 0 | GPU pixel ms | 0.00 | 0.00 | +0.0 | +0.0 .. +0.0 | 13 |
| 4 | r_drawSModels | r_drawSModels 0 | r_drawSModels 0 | GPU-wait ms/frame | 42.13 | 41.26 | -2.1 | -7.8 .. +3.7 | 13 |
| 4 | r_drawSModels | r_drawSModels 0 | r_drawSModels 0 | draws/frame (workload check) | 228.31 | 237.82 | +4.2 | -10.5 .. +18.8 | 13 |
| 4 | r_drawSModels | r_drawSModels 0 | r_drawSModels 0 | actors (workload check) | 0.00 | 0.00 | +0.0 | +0.0 .. +0.0 | 13 |
| 4 | r_drawSModels | r_drawSModels 0 | r_drawSModels 0 | mid-scene flushes/frame (lever check) | 1.78 | 1.86 | +4.5 | -10.1 .. +19.2 | 13 |
| 4 | r_drawSModels | r_drawSModels 0 | r_drawSModels 0 | skinning jobs ms/frame (lever check) | 0.82 | 0.66 | -19.4 | -42.6 .. +3.9 | 13 |
| 5 | r_vita_clouds | r_vita_clouds 0 | r_vita_clouds 0 | fps | 13.77 | 13.69 | -0.6 | -8.6 .. +7.5 | 14 |
| 5 | r_vita_clouds | r_vita_clouds 0 | r_vita_clouds 0 | p50 ms | 73.30 | 73.02 | -0.4 | -7.7 .. +7.0 | 14 |
| 5 | r_vita_clouds | r_vita_clouds 0 | r_vita_clouds 0 | p99 ms | 106.48 | 109.66 | +3.0 | -13.8 .. +19.8 | 14 |
| 5 | r_vita_clouds | r_vita_clouds 0 | r_vita_clouds 0 | server ms | 9.07 | 9.15 | +0.8 | -4.2 .. +5.9 | 14 |
| 5 | r_vita_clouds | r_vita_clouds 0 | r_vita_clouds 0 | script ms | 3.35 | 3.36 | +0.2 | -9.6 .. +10.1 | 14 |
| 5 | r_vita_clouds | r_vita_clouds 0 | r_vita_clouds 0 | GPU vertex ms | 141.83 | 145.29 | +2.4 | -5.1 .. +10.0 | 14 |
| 5 | r_vita_clouds | r_vita_clouds 0 | r_vita_clouds 0 | GPU pixel ms | 0.00 | 0.00 | +0.0 | +0.0 .. +0.0 | 14 |
| 5 | r_vita_clouds | r_vita_clouds 0 | r_vita_clouds 0 | GPU-wait ms/frame | 68.95 | 69.29 | +0.5 | -7.1 .. +8.1 | 14 |
| 5 | r_vita_clouds | r_vita_clouds 0 | r_vita_clouds 0 | draws/frame (workload check) | 340.87 | 325.64 | -4.5 | -17.0 .. +8.1 | 14 |
| 5 | r_vita_clouds | r_vita_clouds 0 | r_vita_clouds 0 | actors (workload check) | 0.00 | 0.00 | +0.0 | +0.0 .. +0.0 | 14 |
| 5 | r_vita_clouds | r_vita_clouds 0 | r_vita_clouds 0 | mid-scene flushes/frame (lever check) | 2.67 | 2.54 | -4.7 | -17.2 .. +7.9 | 14 |
| 5 | r_vita_clouds | r_vita_clouds 0 | r_vita_clouds 0 | skinning jobs ms/frame (lever check) | 0.90 | 0.69 | -23.7 | -42.7 .. -4.7 | 14 |
| 6 | r_zfar | r_zfar 2000 | r_zfar 2000 | fps | 13.98 | 13.99 | +0.0 | -3.8 .. +3.9 | 58 |
| 6 | r_zfar | r_zfar 2000 | r_zfar 2000 | p50 ms | 71.69 | 71.74 | +0.1 | -3.5 .. +3.6 | 58 |
| 6 | r_zfar | r_zfar 2000 | r_zfar 2000 | p99 ms | 104.90 | 117.10 | +11.6 | -14.3 .. +37.6 | 58 |
| 6 | r_zfar | r_zfar 2000 | r_zfar 2000 | server ms | 9.07 | 8.97 | -1.2 | -5.6 .. +3.3 | 46 |
| 6 | r_zfar | r_zfar 2000 | r_zfar 2000 | script ms | 3.37 | 3.27 | -3.1 | -10.7 .. +4.5 | 46 |
| 6 | r_zfar | r_zfar 2000 | r_zfar 2000 | GPU vertex ms | 140.29 | 140.92 | +0.5 | -3.1 .. +4.0 | 58 |
| 6 | r_zfar | r_zfar 2000 | r_zfar 2000 | GPU pixel ms | 0.00 | 0.00 | +0.0 | +0.0 .. +0.0 | 58 |
| 6 | r_zfar | r_zfar 2000 | r_zfar 2000 | GPU-wait ms/frame | 67.58 | 67.92 | +0.5 | -3.1 .. +4.2 | 58 |
| 6 | r_zfar | r_zfar 2000 | r_zfar 2000 | draws/frame (workload check) | 342.00 | 337.25 | -1.4 | -7.2 .. +4.4 | 58 |
| 6 | r_zfar | r_zfar 2000 | r_zfar 2000 | actors (workload check) | 0.00 | 0.00 | +0.0 | +0.0 .. +0.0 | 46 |
| 6 | r_zfar | r_zfar 2000 | r_zfar 2000 | mid-scene flushes/frame (lever check) | 2.67 | 2.63 | -1.4 | -7.2 .. +4.4 | 58 |
| 6 | r_zfar | r_zfar 2000 | r_zfar 2000 | skinning jobs ms/frame (lever check) | 0.80 | 0.77 | -2.9 | -20.0 .. +14.1 | 58 |

Notes: scene rows leave out each scene's first 5 s window (warm-up) and windows that straddle two scenes. p50/p99 are medians of the engine's per-window values; max is the worst window. p95 is estimated (see the check above). Server figures are ms per server frame (20 Hz, 50 ms budget). GPU figures are the engine's own GPU phase timing (relative indicators). Counters are per rendered frame.
