# 2026-12-08 experiment 1: notes

Hardware capture. Kino, BENCHMARK modifier, preset x1 (`bo1_mod_scriptperf 1` for the whole run, `bo1_abtest
"r_vita_fastlmap 0|r_vita_fastlmap 1"` switching every 5 s window, 155 switches logged).
**Settings changed since run 1: resolution 960 (run 1: 640).** Everything else is the same.

- `r_vita_fastlmap`: no measurable effect. ab A/B: idle 36.89/36.98 fps, sweep 45.05/44.47 fps, GPU pixel 22.78/22.78 ms
  (idle). **Rejected.** Either it does not change the drawn path live, or world lightmap shading is not the GPU cost.
- `bo1_mod_scriptperf 1`: applied (log: `getRunAnimUpdateFrequency`, `find_flesh crowd loop`, `get_enemy_count`
  rewritten). Server against run 1, same actor count (23.8) in horde+sweep: script 8.29 -> 7.37 ms (-11 %),
  builtins 3.94 -> 3.58, server frame mean 37.84 -> 36.38 ms (-3.9 %), p99 49.6 -> 46.7 ms, server thread CPU 78 -> 75 %.
  Frame rate: horde 34.3 -> 34.0, horde+sweep 37.6 -> 38.1 fps (within the 1 to 3 % noise). **Kept for the next
  experiments** (a real server saving; the frame rate stays limited by the main thread). It is not proposed for the
  release until a normal game has been checked with it.
- Resolution 640 -> 960 cost almost nothing: idle 37.5 -> 36.9 fps, GPU pixel phase 22.4 -> 22.8 ms. The GPU-bound
  time does not scale with pixel count. The limit is per-draw or geometry work (about 420 draws and 125k triangles a
  frame at the spawn view), not fill rate. Not yet confirmed that the 3D scene's render-target size follows
  `bo1_vita_res` (the logged off-screen targets are the same in both runs).
