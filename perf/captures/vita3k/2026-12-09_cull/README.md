# Vita3K culling scans, 2026-12-09 (counts only, never frame times)

App BOZB00030 (BENCH, preset s11_cull, log perf_cul.log), user's game data and settings (r_zfar 0, LOD 1, res 960).
`summary.txt` = `cull_scan.py` output for every log (per-view heaviest-frame draws/triangles, then the step table).

| Log | Map | Steps | Views |
|---|---|---|---|
| kino_perf_cul.log | Kino | default (18 steps) | 6; first version of the plan: views locked to the engine's A/B windows (`bench_ph`), the analyzer keeps every second window (no `--marks`) |
| zombie_theater_fx_* | Kino | fx | 6, level-time view markers in games_mp.log (`--marks`) |
| zombie_coast_short_* | Call of the Dead | short | 6 (snow and lights make single frames noisy: read the mean per-frame column `nat/f`) |
| zombie_temple_short_* | Shangri-La | short | 6 |
| zombie_moon_short_* | Moon | short | 1 (spawn view; No Man's Land effects come and go - low confidence) |
| zombie_cosmodrome_short_* | Ascension | short | 1; the level fast-restarted 14 times (Vita3K, heap full): only base windows are usable |
