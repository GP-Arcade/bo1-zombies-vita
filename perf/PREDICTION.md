# Predicting Vita fps from Vita3K runs (2026-12-19)

## The question

The user's Vita runs 37 to 38 fps at the very start of Shangri-La. Could the cloud machine be slowed (CPU quota,
downclock, power limit) until Vita3K also shows 37 to 38 fps there, so that later gains and losses are measured the
same way each time?

## Answer: no, and the numbers say why

1. **The cloud machine can't get that fast in the first place.** It has no GPU; Vita3K draws through lavapipe on the
   CPU. At the Shangri-La spawn it ran 12 to 14 fps (`captures/vita3k/2026-12-09_effects/sl_orig*`). Throttling only
   lowers that.
2. **Vita3K's slowdown isn't one number, so no single throttle level would track the Vita.** Same Kino benchmark,
   Vita3K (`chk_P1`) against the user's Vita (`2026-12-08_exp1`), both at 960:

   | scene | Vita3K fps | Vita fps | Vita3K is slower by |
   |---|---|---|---|
   | idle (spawn view) | 16.8 | 36.9 | 2.2x |
   | sweep (view turning) | 24.0 | 44.0 | 1.8x |
   | horde (zombies coming) | 14.2 | 34.2 | 2.4x |

   A machine throttled to match the idle scene would be about 20 % off in the sweep and in the horde, in different
   directions. The emulator spends its time on different things (recompiling ARM code, translating GXM to Vulkan,
   software rasterising) than the Vita's Cortex-A9 and SGX543 do. The same holds for Vita3K on the user's PC.
3. **What does carry over is the game's own counting.** The same scenes in Vita3K and on the Vita draw within about
   3 % of each other: idle 480 vs 496 draws per frame, sweep 265 vs 272, horde 512 vs 528, triangles within 1 to 2 %.

## The method used instead

`tools/vita_predict.py` fits the Vita's frame time against the game's counters on the user's BENCH captures
(`captures/2026-12-08_run1`, `2026-12-08_exp1`, 264 windows):

    frame ms = softmax( GPU line: 17.5 + 0.022 x draws/frame + 0.5 at 960 (+ map offset),
                        CPU line:  6.2 + 0.54 x zombies + 0.026 x draws/frame )

(The triangle term came out near zero: triangles move with draws in this data.) Accuracy:

- In-sample 2.3 % mean fps error; holding out each benchmark cycle 2.3 to 2.6 %.
- **End to end** (Vita3K counters of `chk_P1`, scaled x1.03 for Vita3K's slightly low counts, predicting the Vita's
  measured fps in exp1): idle +0.3 %, sweep -0.2 %, horde +0.1 %, horde with sweep +6.6 %; mean 1.8 %.
  exp1 is also in the fit's training data, so this checks the Vita3K-to-Vita counter transfer more than the model.

**Shangri-La anchor.** The Kino-fitted model predicts 43.1 fps for the Shangri-La spawn view (Vita3K counters: 307
draws, 119k triangles, no zombies, 960, film 2, HD models on). The user's Vita does 37.5, so `zombie_temple` gets a
+3.46 ms offset (`model/vita_model.json`). That offset is Shangri-La's extra cost per frame that draws don't
explain (most likely pixel work: water, fog, transparent effects). It assumes the user's settings match those of
that Vita3K run.

## Use

    python3 tools/vita_predict.py predict RUN --map zombie_temple            # predicted Vita fps per scene
    python3 tools/vita_predict.py compare BASE CAND --map zombie_temple      # predicted change
    python3 tools/qa_gate.py BASE.log CAND.log --map zombie_temple --ledger model/experiments.jsonl
    python3 tools/selftest_predict.py                                        # the tools' own checks

RUN is an `analyze_perf.py` output folder; `qa_gate.py` also takes raw perf logs. Use `--window FROM-TO` (level ms)
for free play or scan runs. Every new hardware BENCH capture added under `captures/` goes into the next
`vita_predict.py fit`.

## What it can and can't predict

- **Can:** changes that alter what gets drawn (draw distance, culling, effects culling, LODs, static models) and how
  many zombies run, in scenes like those in the training data. A change is real when the predicted fps moves more than
  the model error (about 2.6 %).
- **Can't:** pixel work that isn't counted (resolution, overdraw from transparent effects, shader cost), loading and
  memory stalls, CPU work other than zombies (scripts, sound), and native engine patches. For those it under-reads or
  misses the change. Slopes come from Kino only; other maps get one offset each.
- Vita3K timings are never evidence, before or after.

## The short Vita check (when a result matters)

1. Install the build or tick the modifier, start Shangri-La, and stand still at the spawn for 60 seconds without
   touching the controls. Then quit to the menu.
2. Send `ux0:data/bo1zombies/perf_mp.log` (or the BENCH app's log).
3. `vita_predict.py calibrate zombie_temple <fps the log shows> <its analysis> --window 6000-60000` re-anchors the
   map, and the measured fps settles the call.
