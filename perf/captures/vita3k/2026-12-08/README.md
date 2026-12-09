# Vita3K evidence, 2026-12-08 (functional checks only)

Vita3K with the user's own game data (never in git), headless, resolution x0.5. **No timing in these logs is
performance evidence for a real Vita**; they show whether settings applied, what the engine logged, and that the
apps run their plans to the end without errors. Per run: the engine log (`perf_*.log.gz`), `verdict.txt` (error
grep, last lines), `command_line.txt`, and for lever runs `analysis/summary.md` (lever-check rows: flushes/frame,
draws/frame, actors). Full raw material (emulator log, game console, screenshots) is in the project files,
`perf-bench/vita3k-evidence/2026-12-08/<run>.tar.gz`. Interpretation: perf/EXPERIMENT_CATALOG.md section 2.

| Folder | What |
|---|---|
| chk_P0 ... chk_MO | the 8 suite apps (v1), one cycle each |
| v3k_levers | first lever-schedule run (P1 app + `bench_plan levers`, with the shadows block later removed) |
| v3k_verify | exact server paths in verify mode (`2`) + `r_vita_shadowdebug 1` |
| v3k_scrprof2 | script profiler (`bo1_vita_scrprof 1`, `bo1_entclassprof 1`, `bench_quit 1`) |
| gate_LV, gate_LX | release gate of the v2 apps (full plan, `bench_quit 1`) |
| v3k_film | film 2/1 switching with a screenshot every 5 s (picture: project files `film_2_vs_1_spawn_view.png`) |
