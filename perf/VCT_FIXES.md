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

## Not done yet
- Step 7: calibration. The unknown `params.y^2/256` scale is, per the earlier baked-light thread, p.y=16, p.w=1 (so the HD direct term enters in light units unscaled), but the controlled direct-light test and the light-on/light-off room experiment have not been run. Bounce and AO scales stay uncalibrated.
- No patched zone / Vita3K comparison for the new bake yet (the candidate bake output is `/mnt/project-files/vct-lighting/fixes/kino_s6_all_candidate.bin`, flags `VCT_SPOT=1 VCT_SINGLE=1 VCT_DIROPAC=1 VCT_INJFRONT=1 VCT_AOSELF=1 VCT_NOFF=0.5 VCT_T0=0.25`).
- 20/30/40 voxel comparison to be redone after the above; voxel 30 is not the default.
- Back-leak in the parallel wall test, quadrature retuning.
