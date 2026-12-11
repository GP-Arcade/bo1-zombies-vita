# VCT baker fixes: isolated, reversible revisions

All results here are **PC-side** (synthetic scenes, bake statistics on the Kino scene). No Vita3K render comparison of the new bake has been made yet, and nothing here is Vita hardware data. Every change is a runtime flag whose default (0) reproduces the original baker byte-for-byte; the original output is kept in `/mnt/project-files/vct-lighting/kino_reference_original_bake.bin`. Tag `vct-baseline-prefix` marks the code before any fix.

| Step | Flag | Commit scope | Default-off identical to original? |
|---|---|---|---|
| 1 Spot term | `VCT_SPOT=1` | cone/direction multiplier dropped (mask already holds cone + falloff); omni untouched | yes (0.0 diff, Kino) |
| 2 Single-pass AO | `VCT_SINGLE=1` | AO alpha accumulated inside the bounce march | yes; also identical with flag on; ~19% faster bake |
| 3 Directional opacity + mips | `VCT_DIROPAC=1` (+ `VCT_INJFRONT=1`) | six opacities per voxel; per-axis front-to-back mip pre-integration averaged over the perpendicular 2x2 | yes |
| 4 Voxel coverage | `VCT_SPLAT=1` / `=2` | each surface sample trilinearly split over 8 voxels (2: optical-depth opacity) | yes |
| 6 AO self-occlusion | `VCT_AOSELF=1`, `VCT_NOFF`, `VCT_T0`, `VCT_AOLAMBDA` | near-plane skip of the originating surface's own axis; offset/first-step/distance weight knobs (defaults = original 0.9 / 1.0 / off) | yes |

Steps 4 and 6 were committed together in one revision (separate flags, both default off).

## Step 3: what changed in the synthetic tests (`audit/results/t4_*`)
- Face-on thin wall: opacity 0.73-0.82 (was 0.75), radiance 7.3-8.2 (was ~5).
- Edge-on thin wall (zero projected area): opacity 0.00 (was 0.49-0.96, false).
- No leak behind a wall, red/green walls do not mix (unchanged, still pass).
- 45 degree wall: front reading 6.5-7.2 vs 8.2 axis-aligned (ratio ~0.83; was 0.72-0.89 vs 4.98 = 0.15-0.18). The remaining gap is the axis-aligned six-face representation (a diagonal plane has projected opacity ~0.71 per axis pair).
- `VCT_INJFRONT=1` is needed with directional opacity: the original n^2 split of injected radiance across faces double-normalises against the cone's direction weights (halved the 45 degree reading).
- Kino bake effect: mean bounce B rises ~7x (0.028 -> 0.195) because the old scalar-opacity march diluted readings. The bounce scale (`scale_b`) therefore needs recalibrating before any zone is patched (step 7).

## Step 4 / 5: phase, energy, parallel walls (`audit/results/t7_phase_energy_parallel.txt`)
Wall translated through one voxel in 2.5-unit steps:
- Original single-voxel binning: scalar-opacity cone reading falls 3.47 -> 2.84 across the voxel (about +-10%); area sum 378.8 of 400 (5% lost).
- DIROPAC alone (no splat): cone reading 8.33-8.63 (+-2%), i.e. most of the phase error disappears with directional opacity.
- SPLAT=1: area sum exactly 400.00 at every phase (energy conserved), but the wall becomes 2 voxels thick at most phases and level-0 ray opacity varies 0.75-0.99, face-on cone readings vary 7.5-8.7 (+-8%). It does improve the 45 degree wall (6.42-6.58, +-1%).
- SPLAT=2 fixes the ray-opacity phase dependence at level 0 (constant 0.949) but cone readings vary more (5.5-8.5) because trilinear reconstruction is applied twice.
- Verdict: do not enable splat for the next Kino bake; keep as an option. Phase error is not solved for thin face-on walls beyond what DIROPAC already gives.
- Parallel walls 200 apart: each side reads its own wall (+x cone 8.4-9.0 red, -x cone 8.3-8.8), a probe behind the far wall looking outward sees only the wall's back-side leakage (rgb 1.1-1.6 on DIROPAC, from the mip levels; original scalar test gave 0.14-0.20 but with 5x lower wall readings, so the ratio is similar ~14-18%). **This is a remaining leak to investigate**, not solved.
- Per-level dumps (occupied cells, summed directional opacity per mip level) are in the same file; they no longer fall to ~0.02 at level 5 as the old scalar mips did, but summed opacity does not stay constant (3.58-3.83 at levels 1-3, 2.9 at level 4): the box average across the perpendicular plane keeps a 200x200-unit wall partial near its edges.

## Step 6: AO (`audit/results/t5b_ao_flags.txt`, truth = Monte Carlo cosine hemisphere)
Open floor (truth occlusion 0): original 0.17 (offset 0.9/first step 1.0) and 0.45-0.80 for smaller offsets; DIROPAC alone 0.18 / 0.33-0.46; **DIROPAC + AOSELF 0.04 / 0.05-0.07** at every offset. So the self-occlusion is removed structurally and offsets no longer matter much.
Wall at distance x (truth 0.46, 0.38, 0.27, 0.13, 0.01): AOSELF with offsets 0.5/0.25 gives 0.35, 0.27, 0.22, 0.18, 0.12 (underestimates close, over at 150). With original offsets 0.24, 0.25, 0.20, 0.16, 0.12. Distance weighting makes the near field worse once self-occlusion is fixed, so it is not recommended. Corner: 0.51 vs truth 0.67 (under). The six-cone quadrature (weights 0.25/0.15x5 at 60 degrees) under-represents occlusion close to walls; retuning cone count/aperture against the Monte Carlo reference is still open.
Kino mean AO value (1 = open): page0 0.475 -> 0.536, page1 0.600 -> 0.649 (less false occlusion).

## Superseded list below by the calibration round (section 'Calibration round, 2026-12-11')

## Not done yet (before the calibration round)
- Step 7: calibration. The unknown `params.y^2/256` scale is, per the earlier baked-light thread, p.y=16, p.w=1 (so the HD direct term enters in light units unscaled), but the controlled direct-light test and the light-on/light-off room experiment have not been run. Bounce and AO scales stay uncalibrated.
- No patched zone / Vita3K comparison for the new bake yet (the candidate bake output is `/mnt/project-files/vct-lighting/fixes/kino_s6_all_candidate.bin`, flags `VCT_SPOT=1 VCT_SINGLE=1 VCT_DIROPAC=1 VCT_INJFRONT=1 VCT_AOSELF=1 VCT_NOFF=0.5 VCT_T0=0.25`).
- 20/30/40 voxel comparison to be redone after the above; voxel 30 is not the default.
- Back-leak in the parallel wall test, quadrature retuning.


# Calibration round (2026-12-11, PC-side and Vita3K only)

Nothing here patches a production zone or changes a default. All candidate settings are flags; the zone variants below are separate copies of Kino used only in Vita3K. Tag `vct-baseline-prefix` and `kino_reference_original_bake.bin` are untouched; with every flag off the output is still byte-identical to the original (checked after each change). Results files: `perf/tools/vct/audit/results/` and `/mnt/project-files/vct-lighting/calib/`.

## 1. Bounce and AO sampling are now independent
`VCT_NOFF` / `VCT_T0` now mean the **bounce** probe only (defaults 0.9 / 1.0, the original). `VCT_AONOFF` / `VCT_AOT0` give AO its own probe (own march); unset, AO shares the bounce values exactly as before, so every earlier configuration reproduces (the s3 and s6 bakes were re-run byte-identical). Measured confound: the 0.5 / 0.25 candidate also changed the bounce mean by ~9 % (0.2765 -> 0.2514). Mip bias (`VCT_LODBIAS`) is still shared by both because it is a property of the march.

## 2. Direct light (`audit/results/t8_direct_stats_kino.txt`, `VCT_DSTATS=1`)
The direct term is D = 2 x mask x light colour (the HD world shader's own term). Spot and omni separately, Kino:

| type | texels assigned | lit | lit % | D luminance p10 / p50 / p90 / max |
|---|---|---|---|---|
| sun (1 light) | 37188 | 17591 | 47 | 5.7 / 23.3 / 23.3 / 23.3 |
| spot, old cone term (wrong axis) | 56830 | 71 | 0.1 | 0.03 / 0.34 / 9.6 / 14.5 |
| spot, cone term removed | 56830 | 17427 | 31 | 0.69 / 4.7 / 13.6 / 20.0 |
| omni (12 lights) | 22575 | 9349 | 41 | 0.82 / 4.1 / 11.3 / 27.3 |

- Light colour of 14 of the 90 lights is zero, which is why the earlier "20,364 lit" (any positive mask term) is larger than the 17,427 texels with non-zero light.
- Inside the geometric cone (axis -dir, cos against the light's cosin/cosout): core 78.7 % of spot energy, edge 16.9 %, **outside the outer cone 4.3 %** (1630 texels). That is mask energy the HD shader would additionally shape with its cookie texture. `VCT_SPOTCUT=1` removes it (core 82.3 %, edge 17.7 %, 0 outside). Not enabled; the mask is authoritative.
- D is non-zero only where the bilinear mask is non-zero by construction. 7.5 % of lit spot texels (1302) have a zero nearest mask texel but a non-zero bilinear neighbour (a one-mask-texel border), so illumination does not leak beyond the mask by more than that border. 427 texels carry mask > 0 but have no light assigned (not lit by the baker).
- Per-type scale: the HD-vs-D regression from the baked-light thread (PR #11) gave spots 0.25, sun 0.078, omni 0.15 (omni inconsistent, 0.04 to 0.37 per light). I did not re-measure it here; `VCT_TYPE_SCALE=0.078,0.25,0.15` applies it before voxelising so the bounce injects calibrated light. The sun term in the HD shader is `saturate(2 x mask)`, the baker's unsaturated 2 x mask is up to 2x higher; the 0.078 factor absorbs that.

## 3. Bounce strength (`t9_bounce_room.c`, `t9_bounce_room_fit.txt`, `t11_orig_vs_bounce_kino.txt`)
Reference: closed box rooms (half-size 80 to 300), one wall carries D = 10, albedo 0.4, probes on every wall, exact one-bounce incident light by 60,000-sample cosine-weighted Monte Carlo (same units as D). Light-off room: both baker and reference give 0 (baker noise <= 0.03).

| baker | best scale_b (MC = scale x B), room half-size 80 / 150 / 225 / 300 | probe correlation |
|---|---|---|
| original scalar baker | 6.2 / 16.9 / 21.6 / 38.7 | 0.87 to 0.96 |
| DIROPAC + INJFRONT | 1.9 / 3.1 / 3.4 / 3.2 | 0.76 to 0.96 |
| DIROPAC + INJFRONT + LODBIAS -1 | **1.65 / 1.74 / 1.97 / 1.87** | 0.82 to 0.94 |
| LODBIAS -1.5 | 1.74 / 1.57 / 1.86 / 1.85 | 0.72 to 0.96 |

So the old baker under-read bounce 6x to 39x depending on room size; directional opacity alone brings that to 2x to 3.4x, and a finer mip choice makes it nearly size-independent at about 1.75x. The remaining factor is not mip dilution (it persists at finer bias): per-probe readings are 55 to 75 % of the reference even where one wall fills the cone, i.e. cone coverage/opacity. **Candidate scale_b = 1.75** (physical-units fit against a one-bounce reference), used only for the test zone. It is not a statement of how much bounce the game's own lightmaps already contain:
- Original Kino secondary light vs the baker: the original light is 1.6 to 3x higher on directly lit texels (0.93 / 1.67) than elsewhere (0.58 / 0.68) and correlates 0.35 / 0.71 with a smoothed D, so the original **does** contain primary-light energy (about 0.13 to 0.15 per unit D). Its correlation with my bounce B is only 0.02 to 0.20 on unlit texels and negative on lit ones, so there is no evidence it contains bounce of my geometry; a linear fit gives the original the equivalent of 0.17 to 0.27 x B on unlit texels. Double counting therefore cannot be excluded; the Vita3K comparison below is the only check.

## 4. Back-side leakage (`t10_leak.c`, `t10_leak_by_mechanism.txt`)
Wall translated through 8 grid phases, probe b = 60 / 100 / 160 units behind it looking away, leak = reading / front reading:

| setting | b=60 mean (max) | b=100 | b=160 |
|---|---|---|---|
| scalar mips (original) | 2.4 % (6.1) | 1.1 | 0.1 |
| directional mips (default march) | 7.3 % (17.0) | 2.7 | 0.3 |
| forced mip level 0 / 1 | 0 | 0 | 0 |
| forced level 2 / 3 / 4 / 5 | 6.8 (24.5) / 21.8 (63.4) / 52.9 / 55.2 | 0 / 7.7 / 34 / 37 | 0 / 0.8 / 17 / 19 |
| nearest mip (no lerp between levels) | 5.5 (13.5) | 2.1 | 0.1 |
| max over the four perpendicular columns (diagnostic, thickens walls) | 10.3 (18.9) | 4.0 | 0.4 |
| step 0.25 x footprint instead of 0.55 | 8.0 (15.7) | 3.3 | 0.7 |
| mip bias -0.5 / **-1** | 2.6 (5.8) / **0.1 (0.6)** | 1.0 / 0.0 | 0.0 |
| sample shifted ahead by 0.5 / 1 cell | 1.4 (5.5) / 0.0 | 0.2 / 0 | 0 |

Conclusion: the leak is the trilinear footprint of coarse cells (levels 2 and up) that contain the wall but also the space behind it, picked up whenever the cone's footprint selects such a level. It is not caused by the front-to-back pre-integration (directional levels are exact at levels 0 and 1) nor by perpendicular-plane averaging (a max would make it worse and thicken walls), step size has no effect, and lerping between levels contributes only about a quarter. The remedy is the mip choice (bias -1 removes it down to <= 0.6 %), not the averaging. Isolated-wall back probes looking toward the wall's back read exactly 0 at every distance. Front readings for isolated walls stay 6.8 to 9.1 (ideal 10, 0.8 opacity) for wall sizes 200 and 600 and cone tangents 0.58 and 0.2; wall-pair separations 40 to 600 give 6.0 to 8.6 (ripple from grid phase, not a trend).

## 5. AO accuracy (`t5b_ao_flags.c`, `t12_ao_quadrature_search.txt`, `t5b_ao_candidates.txt`)
New knobs: `VCT_AOQ=m,tilt,tanRing,tanCentre,centreWeight`, `VCT_AOGAMMA` (occlusion' = 1-(1-occlusion)^g). AOSELF kept unchanged and reversible. Open floor / wall-distance / corner kept as separate cases (probe offset 0.5 / first step 0.25 for AO; RMSE of occlusion against the Monte Carlo reference):

| configuration | open floor | wall | corner | sum |
|---|---|---|---|---|
| original 6-cone set, AOSELF | 0.070 | 0.091 | 0.137 | 0.298 |
| best retuned set (8 ring cones, 70 deg, weight 0.15) | 0.040 | 0.080 | 0.099 | 0.219 |
| original set, mip bias -1 | 0.000 | 0.141 | 0.217 | 0.357 |
| original set, mip bias -1, gamma 2 | 0.010 | 0.074 | 0.027 | **0.111** |
| 5 ring cones, 65 deg, weight 0.2, mip bias -1, gamma 1.5 | 0.000 | 0.083 | 0.066 | 0.150 |

Cone count / angles matter little (0.298 -> 0.219 at best); the dominant error was a systematic under-estimate of partial occlusion (bias -0.11 at corners), which a mip bias of -1 removes for the open floor and gamma 2 corrects for wall and corner. These three synthetic cases are all the tuning data, so gamma 2 is a fit, not a validated constant. Wall detail with the candidate (truth 0.46 / 0.38 / 0.27 / 0.13 / 0.01 at 10 / 30 / 60 / 100 / 150 units): 0.42 / 0.36 / 0.28 / 0.22 / 0.14; the far end still over-occludes (cones see wall beyond the AO range through the footprint).

## 6. Controlled Kino comparison (Vita3K only, **not hardware**)
One candidate bake (flags in `calib/FLAGS.txt`): `VCT_SPOT=1 VCT_SINGLE=1 VCT_DIROPAC=1 VCT_INJFRONT=1 VCT_AOSELF=1 VCT_LODBIAS=-1 VCT_AONOFF=0.5 VCT_AOT0=0.25 VCT_AOGAMMA=2 VCT_TYPE_SCALE=0.078,0.25,0.15`, bounce probe 0.9 / 1.0, voxel 20. Four test-zone copies from the same bake via `patch_zone.py` (the original zone and bake are untouched; HD MODE off in all runs; the 36 fixed respawn-point views of PR #11's `bench_plan lshots`, same cameras, settings and exposure):
B direct only (`scale_d 1, scale_b 0`), C bounce only (`0, 1.75`, AO off), D AO only (`0, 0, --ao 0.6`; the 0.6 strength is my choice), E combined (`1, 1.75, --ao 0.6`).

Lightmap level (exact, decoded from the zone files; covered texels): mean light original 0.58 / 0.82 (pages 0 / 1) -> B +19 % / +18 %, C +10 % / +6 %, D -16 % / -11 %, E +8 % / +10 %.

Screenshots: Vita3K shows random geometry corruption and drifting hands/animation, so I report the run-to-run noise floor from a second original run, and use only the 18 views (of 36) where all six runs agree to within 8 % mean abs (view 35 is the end-of-bench screen):

| vs original run | mean signed (0-255) | mean abs | light-domain change |
|---|---|---|---|
| second original run (noise floor) | +0.15 | 4.6 | +2.0 % |
| B direct only | +2.45 | 8.2 | +26 % |
| C bounce only | +2.07 | 5.2 | +14 % |
| D AO only | -3.69 | 7.6 | -14 % |
| E combined | -0.34 | 7.5 | +5 % |

The signs and sizes match the lightmap changes; bounce alone is only slightly above noise in mean abs (5.2 vs 4.6) so it is hard to see in these pictures. Montage (A original | B | C | D | E): `calib/montage_clean.png`. Per-view images: `calib/views/<variant>/`. Remaining differences: AO at strength 0.6 darkens the combined result as much as direct brightens it (net +5 %); gamma 2 and strength 0.6 were not tuned on Kino imagery; no variant has been judged for looks, only measured; 18 usable views is a small sample; differences between variants and the original are modest relative to the Vita3K noise.

## 7. Voxel size (`t13_voxel_size.txt`), PC-side bake only
Same candidate flags, Kino. Bake time and memory are PC numbers and say nothing about the Vita.
| voxel | grid | volume memory | bake time* | bounce corr vs 20 | AO corr vs 20 | mean abs AO diff |
|---|---|---|---|---|---|---|
| 20 | 250x307x80 = 6.1 M | 643 MB | 11.5 s | (reference) | (reference) | |
| 30 | 167x205x54 = 1.8 M | 194 MB | 6.8 s | 0.965 / 0.968 | 0.948 / 0.962 | 0.056 / 0.054 |
| 40 | 125x154x40 = 0.8 M | 81 MB | 5.5 s | 0.961 / 0.977 | 0.901 / 0.941 | 0.078 / 0.088 |
*measured while a Vita3K run used the CPU. Synthetic-room fits: bounce scale 1.77 / 2.05 (voxel 30) and 1.62 / 1.88 (40) vs 1.74 / 1.87 (20); AO RMSE wall 0.074 / 0.040 / 0.131 and corner 0.027 / 0.032 / 0.073 for voxel 20 / 30 / 40. Voxel 30 stays close to 20 numerically, 40 loses AO accuracy; no image comparison was made, so voxel 20 stays the reference and 30 is not selected.
