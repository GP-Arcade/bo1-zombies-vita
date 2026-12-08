# Performance baseline

**Status: no hardware measurements yet.** The BENCH VPK and the BENCHMARK modifier are built and pass the Vita3K
start-up check, but nothing has run on a physical Vita. This file is filled from the first three `bo1_perf.log`
captures (BENCHMARK_PROTOCOL.md).

Known before measuring:
- Frame target: `com_maxfps 60` (16.67 ms budget), from the release `cmdline.txt`.
- The README reports roughly 25 to 50 fps on hardware depending on map and fight. This is the author's statement, not a
  measurement from this project.
- Clocks the game sets (Vita3K log; the hardware log will confirm): CPU 444 MHz, bus 222, GPU 222, crossbar 166.

| Scene | fps (mean) | frame ms p50 | p99 | max | >16.7 ms % | >33 ms % | GPU ms p50 | server ms max | avail MB min |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| idle | pending | | | | | | | | |
| sweep | pending | | | | | | | | |
| horde | pending | | | | | | | | |
| hordesw | pending | | | | | | | | |

Bottleneck classification (CPU, GPU, memory, sync): pending, from GPU ms against frame ms, server ms, thread CPU and
job-queue waits.
