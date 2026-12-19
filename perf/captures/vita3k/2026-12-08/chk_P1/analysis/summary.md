# BO1 Zombies BENCH capture summary

Source: p.log (2709704 bytes)
Clocks: bo1zombies: clocks: cpu 444 MHz, bus 222 MHz, gpu 222 -> 222 MHz, gpu crossbar 166 -> 166 MHz
Memory: bo1zombies: 315 MB free user memory before the zone pool / PMem_Init: zone pool 289 MB (315 MB free, 26 MB kept free)
Settings: bo1zombies: settings.txt: +set com_maxfps 60 +set bo1_vita_res 960 +set r_zfar 0 +set r_lodScaleRigid 1 +set r_lodScaleSkinned 1 +set r_vita_modelspec 0.15 +set bo1_fpscounter 0 +set aim_vita_assist 1 +set snd_menu_master 1 +set snd_menu_music 1 +set snd_menu_sfx 1 +set snd_menu_voice 1 +set bo1_mod_fov 70 +set r_vita_clouds 1 +set r_vita_pretessslot 2048 +set bo1_vita_membars 0 +set bo1_vita_looksens 1.5 +set bo1_vita_invertlook 0 +set bo1_vita_gyro 0 +set bo1_vita_gyrosens 1 +set bo1_vita_reartouch 0 +set bo1_vita_fronttouch 1 +set bo1_vita_autosprint 0 +set r_vita_worldlight 1 +set r_vita_hdmodels 1 +set r_vita_film 2 +set bo1_vita_buttons 0 +set bo1_vita_aimsens 1 +set r_vita_shadows 1 
Frame budget: 16.67 ms (com_maxfps 60). Benchmark T0 = 30000 ms (default 30000 (no BO1_BENCH marker in the log)), 1 cycle(s).
Events: BO1_ACTORTIME 87, BO1_BUFUSE 90, BO1_CLOCKCOST 1, BO1_D3DCOUNT 87, BO1_EVWAIT 87, BO1_FRAMEFIRST 1, BO1_FRAMEHITCH 2000, BO1_FRAMEPERF 87, BO1_FRAMERUN 86, BO1_FXSTAT 87, BO1_GPUTIME 89, BO1_GPUWAIT 87, BO1_JQSPIN 87, BO1_JQSPIN2 87, BO1_JQTIME 87, BO1_NATIVE 174, BO1_RBTIME 87, BO1_SCRIPTLOAD 2, BO1_SNAPTIME 87, BO1_SVBUILTINS 87, BO1_SVHITCH 8769, BO1_SVPROF 87, BO1_SVSCRIPT 87, BO1_THREADCPU 87, BO1_ZONELOAD 16, BO1_ZONELOAD_TYPES 16

Benchmark mod log lines (SetClientViewAngle): 13

| group | scene | windows | frames | avg fps | p50 ms | p95 ms (est.) | p99 ms | max ms | >33 ms % | server ms/frame | server p99 | script ms | trace ms | actor ms | actors | GPU vertex ms | GPU pixel ms | GPU done ms | GPU-wait ms/frame | draws/frame | world draws/frame | tris (heaviest frame) | midflush/frame | pretess wait ms/frame | fx elems updated/frame | main CPU % | render CPU % | server CPU % | jobs CPU % (2 thr) |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| all | all windows | 87 | 8476 | 19.4 | 49.0 | 85.0 | 77.2 | 1560.4 | 93.5 | 12.0 | 40.8 | 4.37 | 0.96 | 0.79 | 4.8 | 103.1 | 0.0 | 103.1 | 49.1 | 364 | 125 | 98035 | 2.8 | 0.17 | 114 | 0 | 0 | 0 | 0 |
| all cycles | idle | 6 | 512 | 16.9 | 58.5 | 78.3 | 85.3 | 91.3 | 100.0 | 8.0 | 33.1 | 2.92 | 0.52 | 0.00 | 0.0 | 112.6 | 0.0 | 112.6 | 53.1 | 480 | 182 | 126865 | 3.7 | 0.11 | 124 | 0 | 0 | 0 | 0 |
| all cycles | sweep | 10 | 1238 | 24.6 | 39.5 | 58.5 | 61.5 | 75.6 | 76.3 | 7.6 | 29.3 | 2.86 | 0.42 | 0.00 | 0.0 | 79.7 | 0.0 | 79.7 | 37.9 | 244 | 92 | 69324 | 1.9 | 0.18 | 90 | 0 | 0 | 0 | 0 |
| all cycles | horde | 14 | 993 | 14.1 | 72.3 | 104.8 | 120.7 | 133.6 | 100.0 | 19.4 | 58.6 | 6.91 | 1.95 | 2.21 | 13.4 | 137.9 | 0.0 | 137.9 | 65.7 | 514 | 182 | 144415 | 4.0 | 0.13 | 142 | 0 | 0 | 0 | 0 |
| all cycles | hordefull | 4 | 239 | 11.8 | 84.1 | 111.0 | 125.5 | 128.6 | 100.0 | 28.5 | 81.9 | 10.87 | 3.23 | 3.78 | 23.8 | 161.3 | 0.0 | 161.3 | 77.2 | 546 | 181 | 162476 | 4.3 | 0.12 | 155 | 0 | 0 | 0 | 0 |
| all cycles | hordesw | 10 | 845 | 16.8 | 57.7 | 90.3 | 99.2 | 114.2 | 99.3 | 30.6 | 70.9 | 11.70 | 3.11 | 3.88 | 23.6 | 118.2 | 0.0 | 118.2 | 56.2 | 290 | 92 | 99940 | 2.3 | 0.18 | 123 | 0 | 0 | 0 | 0 |
| cycle 1 | idle | 6 | 512 | 16.9 | 58.5 | 78.3 | 85.3 | 91.3 | 100.0 | 8.0 | 33.1 | 2.92 | 0.52 | 0.00 | 0.0 | 112.6 | 0.0 | 112.6 | 53.1 | 480 | 182 | 126865 | 3.7 | 0.11 | 124 | 0 | 0 | 0 | 0 |
| cycle 1 | sweep | 10 | 1238 | 24.6 | 39.5 | 58.5 | 61.5 | 75.6 | 76.3 | 7.6 | 29.3 | 2.86 | 0.42 | 0.00 | 0.0 | 79.7 | 0.0 | 79.7 | 37.9 | 244 | 92 | 69324 | 1.9 | 0.18 | 90 | 0 | 0 | 0 | 0 |
| cycle 1 | horde | 14 | 993 | 14.1 | 72.3 | 104.8 | 120.7 | 133.6 | 100.0 | 19.4 | 58.6 | 6.91 | 1.95 | 2.21 | 13.4 | 137.9 | 0.0 | 137.9 | 65.7 | 514 | 182 | 144415 | 4.0 | 0.13 | 142 | 0 | 0 | 0 | 0 |
| cycle 1 | hordefull | 4 | 239 | 11.8 | 84.1 | 111.0 | 125.5 | 128.6 | 100.0 | 28.5 | 81.9 | 10.87 | 3.23 | 3.78 | 23.8 | 161.3 | 0.0 | 161.3 | 77.2 | 546 | 181 | 162476 | 4.3 | 0.12 | 155 | 0 | 0 | 0 | 0 |
| cycle 1 | hordesw | 10 | 845 | 16.8 | 57.7 | 90.3 | 99.2 | 114.2 | 99.3 | 30.6 | 70.9 | 11.70 | 3.11 | 3.88 | 23.6 | 118.2 | 0.0 | 118.2 | 56.2 | 290 | 92 | 99940 | 2.3 | 0.18 | 123 | 0 | 0 | 0 | 0 |

p95 check: engine whole-run p95 (BO1_FRAMERUN, exact, includes loading) 80.93 ms; the estimate method over all windows 84.96 ms (+5.0 %).

Notes: scene rows leave out each scene's first 5 s window (warm-up) and windows that straddle two scenes. p50/p99 are medians of the engine's per-window values; max is the worst window. p95 is estimated (see the check above). Server figures are ms per server frame (20 Hz, 50 ms budget). GPU figures are the engine's own GPU phase timing (relative indicators). Counters are per rendered frame.
