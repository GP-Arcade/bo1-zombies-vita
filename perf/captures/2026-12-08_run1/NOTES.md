# 2026-12-08 run 1: notes

Hardware capture (the user's Vita). The BENCHMARK modifier ran as designed. T0 = 30 s is confirmed by the data:
server spikes at level 271 s, 512 s and 752 s (the zombie clear at each cycle start, 270/510/750 s), and the frame-rate
pattern repeats every 240 s. Zombies reach the player about 40 s into each horde phase, so the first half of "horde"
is lighter than its second half.

Findings: PERFORMANCE_BASELINE.md (idle and sweep are GPU/pixel-bound; horde with the sweep is CPU-bound on 3 cores, with
the main thread at 90 % and the server at 78 %).

Analyzer fixes made with this log: the render thread's 5 s lines (BO1_GPUTIME, BO1_BUFUSE, ...) have no level time
and are now tied to the FRAMEPERF that follows them. Per-phase GPU, thread and server tables were added.
