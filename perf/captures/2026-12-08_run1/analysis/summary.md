# BO1 Zombies BENCH capture summary

Source: bo1_perf.log
Clocks: bo1zombies: clocks: cpu 444 MHz, bus 222 MHz, gpu 111 -> 222 MHz, gpu crossbar 111 -> 166 MHz
Memory: bo1zombies: 227 MB free user memory before the zone pool / PMem_Init: zone pool 201 MB (227 MB free, 26 MB kept free)
Engine: 7.0.61 CL(794515) CODPCAB-V64 Fri Nov 05 11:33:52 2010 COD_T5_R MP build win-x86 Nov    5 2010
Frame budget: 16.67 ms (com_maxfps 60). Benchmark T0 = 30000 ms (default 30000 (no BO1_BENCH marker in the log)).
Events: BO1_ACTORTIME 159, BO1_BUFUSE 171, BO1_CLOCKCOST 1, BO1_D3DCOUNT 159, BO1_EVWAIT 159, BO1_FRAMEFIRST 1, BO1_FRAMEHITCH 4000, BO1_FRAMEPERF 159, BO1_FRAMERUN 157, BO1_FXSTAT 159, BO1_GPUTIME 169, BO1_GPUWAIT 159, BO1_JQSPIN 159, BO1_JQSPIN2 159, BO1_JQTIME 159, BO1_NATIVE 318, BO1_RBTIME 159, BO1_SCRIPTLOAD 2, BO1_SNAPTIME 159, BO1_SOUNDMIX 85, BO1_SVBUILTINS 151, BO1_SVHITCH 15194, BO1_SVPROF 151, BO1_SVSCRIPT 151, BO1_THREADCPU 159, BO1_ZONELOAD 26, BO1_ZONELOAD_TYPES 26

| group | phase | windows | frames | fps_mean | fps_min_window | ms_p50_median | ms_p99_median | ms_p99_worst | ms_max | over16_pct | over33_pct | hitches | window_fps_cv_pct | gpu_ms_p50_median | gpu_ms_p99_median | gpu_ms_max_worst | present_ms_max_worst | sv_ms_max_worst | sys_busy_pct_median | proc_pct_median | avail_mb_min |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| all | all windows | 159 | 30893 | 38.77 | 16.50 | 26.30 | 36.99 | 3831.40 | 3831.40 | 95.05 | 9.91 | 30893 | 18.70 | 0.00 | 0.00 | 0.00 | 0.00 | 151.10 | 100 | 33 | 0 |
| all cycles | idle | 18 | 3384 | 37.52 | 36.60 | 26.70 | 35.37 | 44.68 | 54.50 | 100.00 | 1.30 | 3384 | 1.30 | 0.00 | 0.00 | 0.00 | 0.00 | 24.60 | 100.00 | 33.00 | 0 |
| cycle 1 | idle | 6 | 1136 | 37.78 | 37.30 | 26.62 | 33.95 | 36.81 | 48.30 | 100.00 | 0.79 | 1136 | 1.56 | 0.00 | 0.00 | 0.00 | 0.00 | 24.60 | 100.00 | 33.00 | 0 |
| cycle 2 | idle | 6 | 1127 | 37.48 | 37.20 | 26.74 | 34.25 | 39.68 | 46.60 | 100.00 | 1.24 | 1127 | 0.82 | 0.00 | 0.00 | 0.00 | 0.00 | 24.50 | 100.00 | 33.00 | 0 |
| cycle 3 | idle | 6 | 1121 | 37.30 | 36.60 | 26.54 | 39.75 | 44.68 | 54.50 | 100.00 | 1.87 | 1121 | 1.05 | 0.00 | 0.00 | 0.00 | 0.00 | 23.80 | 100.00 | 33.00 | 0 |
| all cycles | sweep | 30 | 6841 | 45.52 | 37.70 | 22.34 | 29.04 | 38.77 | 58.00 | 98.07 | 0.50 | 6841 | 10.95 | 0.00 | 0.00 | 0.00 | 0.00 | 22.60 | 100.00 | 33.00 | 0 |
| cycle 1 | sweep | 10 | 2284 | 45.59 | 38.20 | 22.42 | 28.62 | 32.66 | 39.70 | 98.25 | 0.22 | 2284 | 11.43 | 0.00 | 0.00 | 0.00 | 0.00 | 19.10 | 100.00 | 33.00 | 0 |
| cycle 2 | sweep | 10 | 2298 | 45.90 | 38.40 | 22.34 | 29.62 | 35.81 | 44.90 | 97.91 | 0.57 | 2298 | 11.34 | 0.00 | 0.00 | 0.00 | 0.00 | 20.60 | 100.00 | 33.00 | 0 |
| cycle 3 | sweep | 10 | 2259 | 45.08 | 37.70 | 22.05 | 28.75 | 38.77 | 58.00 | 98.05 | 0.71 | 2259 | 9.91 | 0.00 | 0.00 | 0.00 | 0.00 | 22.60 | 100.00 | 33.00 | 0 |
| all cycles | horde | 42 | 7215 | 34.26 | 28.50 | 30.44 | 41.15 | 66.85 | 72.30 | 100.00 | 25.85 | 7215 | 10.68 | 0.00 | 0.00 | 0.00 | 0.00 | 79.70 | 100.00 | 33.00 | 0 |
| cycle 1 | horde | 14 | 2444 | 34.84 | 29.90 | 28.95 | 39.16 | 47.61 | 52.60 | 100.00 | 21.15 | 2444 | 9.70 | 0.00 | 0.00 | 0.00 | 0.00 | 79.70 | 100.00 | 33.00 | 0 |
| cycle 2 | horde | 14 | 2412 | 34.32 | 28.70 | 30.60 | 40.89 | 56.73 | 59.70 | 100.00 | 26.99 | 2412 | 11.23 | 0.00 | 0.00 | 0.00 | 0.00 | 50.60 | 100.00 | 33.00 | 0 |
| cycle 3 | horde | 14 | 2359 | 33.63 | 28.50 | 31.46 | 45.15 | 66.85 | 72.30 | 100.00 | 29.55 | 2359 | 10.78 | 0.00 | 0.00 | 0.00 | 0.00 | 55.90 | 100.00 | 33.00 | 0 |
| all cycles | hordesw | 30 | 5656 | 37.62 | 30.60 | 25.52 | 42.61 | 53.54 | 74.20 | 99.72 | 8.75 | 5656 | 9.71 | 0.00 | 0.00 | 0.00 | 0.00 | 55.90 | 100.00 | 33.00 | 0 |
| cycle 1 | hordesw | 10 | 1907 | 38.07 | 30.70 | 25.97 | 40.37 | 50.21 | 56.20 | 99.16 | 8.81 | 1907 | 11.41 | 0.00 | 0.00 | 0.00 | 0.00 | 52.30 | 100.00 | 33.00 | 0 |
| cycle 2 | hordesw | 10 | 1880 | 37.52 | 31.80 | 25.59 | 41.96 | 53.54 | 68.30 | 100.00 | 8.24 | 1880 | 7.98 | 0.00 | 0.00 | 0.00 | 0.00 | 55.90 | 100.00 | 33.00 | 0 |
| cycle 3 | hordesw | 10 | 1869 | 37.26 | 30.60 | 25.07 | 44.17 | 51.64 | 74.20 | 100.00 | 9.20 | 1869 | 9.25 | 0.00 | 0.00 | 0.00 | 0.00 | 54.90 | 100.00 | 33.00 | 0 |

### Where the time goes (per phase, means over windows)

| group | phase | GPU done ms | GPU vertex ms | GPU pixel ms | backend GPU-wait ms/frame (RB stage 12) | thread CPU % (main / backend / server / jq0 / jq1 / mixer) | server ms max (median) | job wait ms/frame |
|---|---|---|---|---|---|---|---|---|
| all | all windows | 22.92 | 5.62 | 17.30 | 8.66 | 85 / 50 / 45 / 23 / 23 / 12 | 25.20 | 46.47 |
| all cycles | idle | 29.93 | 7.55 | 22.38 | 12.27 | 68 / 54 / 27 / 23 / 23 / 9 | 18.90 | 36.56 |
| cycle 1 | idle | 29.85 | 7.42 | 22.42 | 12.20 | 68 / 54 / 26 / 23 / 23 / 9 | 18.15 | 37.11 |
| cycle 2 | idle | 29.97 | 7.65 | 22.33 | 12.30 | 68 / 54 / 27 / 24 / 24 / 9 | 19.45 | 36.16 |
| cycle 3 | idle | 29.97 | 7.58 | 22.38 | 12.30 | 68 / 53 / 27 / 24 / 23 / 9 | 19.10 | 36.39 |
| all cycles | sweep | 26.32 | 7.46 | 18.86 | 13.84 | 68 / 37 / 26 / 19 / 19 / 9 | 18.20 | 34.22 |
| cycle 1 | sweep | 25.88 | 7.16 | 18.71 | 13.84 | 67 / 38 / 26 / 18 / 19 / 9 | 18.05 | 34.79 |
| cycle 2 | sweep | 26.12 | 7.48 | 18.64 | 13.78 | 69 / 37 / 26 / 19 / 20 / 9 | 18.50 | 33.76 |
| cycle 3 | sweep | 26.96 | 7.73 | 19.24 | 13.88 | 69 / 37 / 26 / 20 / 19 / 10 | 18.30 | 34.11 |
| all cycles | horde | 23.13 | 5.07 | 18.06 | 6.11 | 82 / 55 / 55 / 25 / 25 / 14 | 41.35 | 38.32 |
| cycle 1 | horde | 23.74 | 5.16 | 18.56 | 6.75 | 80 / 54 / 53 / 24 / 24 / 14 | 43.15 | 37.85 |
| cycle 2 | horde | 22.76 | 5.00 | 17.77 | 5.80 | 83 / 55 / 56 / 25 / 25 / 14 | 39.60 | 38.12 |
| cycle 3 | horde | 22.88 | 5.06 | 17.84 | 5.77 | 83 / 55 / 56 / 25 / 25 / 14 | 40.90 | 39.00 |
| all cycles | hordesw | 16.34 | 4.03 | 12.30 | 2.14 | 90 / 42 / 78 / 27 / 27 / 15 | 50.85 | 33.78 |
| cycle 1 | hordesw | 16.51 | 4.07 | 12.43 | 2.36 | 90 / 42 / 77 / 27 / 28 / 15 | 50.75 | 33.30 |
| cycle 2 | hordesw | 16.42 | 4.03 | 12.36 | 2.07 | 90 / 42 / 78 / 27 / 28 / 15 | 51.05 | 33.79 |
| cycle 3 | hordesw | 16.08 | 3.99 | 12.10 | 2.00 | 90 / 42 / 79 / 27 / 27 / 15 | 50.65 | 34.25 |

Notes: per-phase rows leave out each phase's first 5 s window (warm-up) and windows that straddle two phases. ms_p50/ms_p99 come from the engine's per-window frame-time histograms; "median"/"worst" are over windows. GPU figures are the engine's own GPU timing (bo1_vita_gputime); how it is taken is described in PROFILING_ARCHITECTURE.md - do not read them as CPU submission time, and do not treat them as exact until checked against a second method.
