# Audit of the offline VCT + AO baker (2026-12-11)

Scope, as instructed: audit and validate before changing anything. **`perf/tools/vct/vct_bake.c`, `prep_scene.py`, `patch_zone.py`
are unmodified** (git shows only the new `perf/tools/vct/audit/`). The original bake stays available for A/B. All tests
ran on Kino (`zombie_theater`) or on synthetic scenes built by `#include`-ing the unmodified baker; raw outputs are in
`perf/tools/vct/audit/results/`. Results are PC-side or Vita3K-derived; **nothing was measured on a Vita**.

## Headline
1. **A real bug: the spot-light cone axis is inverted in `vct_bake.c` `direct()`.** The light's stored direction points away
   from the lit side; with it the cone term was 0 for ~99% of spot-lit triangles. Every Vita3K comparison so far was made
   with the spot light largely missing from the direct term, so the "subtle" result says little about VCT itself.
2. **The AO darkens the whole map by about 25-30%** (mean light scale 0.69 / 0.76 on the two Kino pages) because of
   self-occlusion by the texel's own surface: an open flat floor already reads 17% occluded.
3. The anisotropic faces **do** stop colour and light from crossing a wall, but the mips lose energy by the slab effect
   and the opacity is a scalar, so edge-on and diagonal surfaces behave wrongly. This confirms the review's second point.
4. Lightmap-to-chart contamination is **small** (cross-surface mixing far apart: 0.0-0.1% of extension texels).
5. Codec is exact: no-op round trip changes 0 of 2.6 M words.

| # | Area | Verdict | Severity |
|---|---|---|---|
| 3a | Spot cone axis | bug, confirmed | high |
| 4 | AO self-occlusion / global darkening | confirmed, larger than assumed | high |
| 2b-2c | Slab dilution, scalar opacity, diagonal bias, voxel-boundary phase | confirmed | high |
| 2a | Leakage between facing faces | not observed in the scenes tried | ok |
| 1 | Chart contamination | small; padding rule can be tightened | low-medium |
| 3b | Mask already holds falloff and cone | supported | high (with 3a) |
| 3c | Bounce already in the secondary lightmaps | suggestive, not conclusive | medium |
| 4C | Redundant AO march | confirmed, removable with identical output | low (speed) |
| 4A | Smaller start offsets | **hypothesis not supported**: they make AO worse | - |
| 5 | Albedo, static models, lights | inputs located, not yet used | medium |
| 6 | Voxel size, sparse bricks | 30 is a reasonable trade; bricks not needed | low |

## 1. Lightmap to geometry correspondence
Source: `vct_bake.c` `raster()`; test `audit/t3_raster.c` + `surf_ids.py` (surface id = UV chart).
- Coverage reported earlier as 41-46% is the share of the atlas occupied by geometry in the bake's volume box. Without the box
  (all geometry, `results/t3_raster_kino_nobbox.txt`) it is 45.2% and 57.3%. The rest of the atlas is unused space, not missed
  geometry. My first report's sentence "every texel needs a value" was too broad: only texels the engine can sample matter.
- Of covered texels, about half have the centre inside a triangle (page 0: 21.5% of the page; page 1: 35.9%); the other half are
  extension within 0.8 texel of the nearest triangle (21.6% / 12.2% of the page).
- Contamination: texels touched by two or more surfaces: 4.2% / 14.3% of covered, but only 112 / 219 of them have world
  positions more than 200 units apart (0.0% / 0.1% of extension texels), and 118 / 78 have opposed normals. Lightmap charts
  are packed with enough gutter that the 0.8-texel reach rarely crosses into an unrelated chart.
- Not contaminating but imprecise: extension texels take the nearest triangle of any surface, with no chart id.
- Padding vs the format: the secondary lightmaps are R5G6B5 and G16R16 (not block compressed), so compression does not blur
  padding; bilinear needs one texel, and the baker gives 0.8 plus the patcher's 2-texel dilation.
- Proposed change (not made): keep the chart id per texel (surface index), limit extension to the nearest chart, mark
  extension texels, and take world position from the nearest point of that chart only. Expected effect: small (<0.1%
  of extension texels are ambiguous across distant surfaces); cheap to do. Repro: `t3_raster`.

## 2. Voxel hierarchy
Source: `voxelise()` (mips, injection), `sample_level()`, `cone()`. Test `audit/t4_mips.c` drives the unmodified functions with
synthetic geometry (`results/t4_synthetic_scenes.txt`). Albedo 1, D = 10.
- **No face leakage.** A one-sided wall lit toward +x: a probe in front reads red (4.98), a probe behind reads exactly 0 at
  every distance up to 600, wide or narrow cone. Red wall at +200 and green wall at -200: the +x cone returns pure red, the -x
  cone pure green, no mixing in any channel. The squared-component face weighting did not show a bias in these scenes.
- **Slab dilution (confirms the review).** Wall voxel read at each mip level: alpha 0.904, 0.339, 0.150, 0.113, 0.039, 0.014 for
  cells 20 to 640 (premultiplied red 9.04 to 0.14). A wall that fills the cone returns 0.93 of 10 at 200 units (about 9%).
  Cause: the 2x2x2 average divides a one-voxel-thick surface by 2^level. A direction-aware pre-integration (average
  across the perpendicular plane, integrate along the axis) would keep alpha near 1 for rays that cross the wall.
- **Scalar opacity (confirms the review).** A zero-thickness wall: cone through it (face-on) alpha 0.75; cone running along
  it (edge-on) alpha 0.49 at 100 units rising to 0.96, and 0.99 at 10 units offset. The edge-on cone is blocked by a "wall" that is
  physically a line. Offset 30 units clear of the slab voxel: 0.00 at 100 units, then 0.45-0.91 as the footprint widens.
- **Orientation bias.** A 45-degree wall lit the same way reads 0.72-0.89 against 4.98 for the axis-aligned wall (about 5.6x lower,
  alpha 0.14-0.18 vs 0.50).
- **Voxel-boundary phase.** `voxelise()` bins each surface sample into one voxel; trilinear reads then blend with the empty
  neighbour, so a wall sitting on a cell boundary reads alpha 0.5 where one at a cell centre reads about 0.9. The "coverage
  weighted" claim holds for area per voxel, not for splitting a sample across the voxels it overlaps.
- Proposed (not made): directional opacity (six alphas) and directional pre-integrating mips; split samples across
  neighbouring voxels by overlap; re-run `t4_mips`. Compare the squared-component weighting against normalised linear
  interpolation only after that, as the review asks; no bias was measured yet.

## 3. Direct light and calibration
Source: `direct()`; tests `t1_t2.py`, `t2b.py` (`results/t1_t2_kino.txt`, `t2b_spot_axis_kino.txt`).
- **Codec no-op round trip: exact** (0 mismatching words on both pages, both images; `encode_top` relative error 0.0000).
- **Spot axis:** `ComPrimaryLight.dir` points to the back of the light. Using `dir` only 1.0% of spot-lit triangles fall in
  the cone; using `-dir`, 68.5%. The mask agrees: mean mask 0.344 inside the cone vs 0.039 outside with `-dir`, against
  0.046 vs 0.250 with `dir`. `direct()` uses `dir`, so spot direct light was multiplied by 0 on about 99% of its surfaces.
- **The mask already contains the cone and the falloff.** With the corrected axis: outside the cone 13.0% of triangles have
  mask>0 (mean 0.039); in the soft edge band 49.4% (0.242); in the core 58.1% (0.374). Inside the core the mean mask falls
  with distance/radius quartile 0.593, 0.453, 0.395, 0.329. So a second cone factor would attenuate twice; the right fix is to
  drop the cone term, not only flip its axis.
  (Omni triangles were checked too: mean mask 0.37, 0.55, 0.59, 0.55 by quartile, no clear falloff, so for omni lights the falloff question stays open.)
- `params.y^2 / 256` vs my D scale: **still unresolved.** It needs the uniform values the eboot's C code writes, or a render of
  one known light against its prediction (the controlled-light test in the review). I did not guess it. D, bounce and AO
  stay separate arrays in the output and are combined only in `patch_zone.py` with separate scales, as the review asks.
- **Double counting (3c):** texels directly lit by a primary light already hold 2-3x the secondary lightmap light of unlit
  texels (3.59 vs 1.75 and 6.28 vs 2.02, sum of RGB), and the top-decile predicted-bounce texels hold 1.5x the light of the
  low half. Correlation 0.14 / 0.07. This suggests the PC compile already put some primary-light light into the secondary
  lightmaps; it does not prove it (lit areas may simply be brighter rooms). Test to settle it: bake one controlled room with
  the light on and off.

## 4. Ambient occlusion
Source: `gather()`, `cone()`; test `audit/t5_ao.c` (Monte Carlo cosine-weighted ground truth) and the knobbed copy
`audit/vct_audit_copy.c` (identical to `vct_bake.c` at default knobs: D, bounce and AO differ by exactly 0.0 on Kino).
- **Global darkening.** Kino AO percentiles (5/25/50/75/95): page 0 0.12, 0.32, 0.44, 0.65, 0.85; page 1 0.21, 0.42, 0.63, 0.79, 0.92. With
  1 - 0.6 (1 - AO) the mean light scale is 0.685 and 0.760. The Vita3K AO comparison did not show this clearly; I did not investigate why (only a few comparable frames exist).
- **Cause: self-occlusion.** Synthetic open floor (truth 0): default offsets give 0.17 occlusion. The cone footprint at 60
  degrees grazes the floor's own voxels. Wall at distance x (truth 0.46, 0.38, 0.27, 0.13, 0.01 for x = 10, 30, 60, 100, 150):
  default 0.61, 0.49, 0.31, 0.23, 0.19: a constant offset of about 0.17 plus over-estimation near the wall.
- **Smaller start offsets make it worse** (the review's tests A-C, `t5_ao.c`): open floor 0.80/0.64/0.56 for A/B/C against 0.17,
  and the wall row at x=150 reads 0.80/0.65/0.57 against truth 0.01. The large offset is hiding self-occlusion, not
  losing contact shadow. Suppressing the originating surface (directional opacity, or ignoring the slab voxel along the
  normal) is the right route, not shrinking the bias.
- **Distance weighting f(r) = 1/(1 + lambda r/100 units):** lambda 1 and 3 lower the far reading (0.74, 0.67 at x=150 with the
  small offset) but cannot remove a self-occlusion bias; they matter only after it is removed.
- **Subtracting the flat-floor baseline (0.17) from the default** gives 0.44, 0.32, 0.14, 0.06, 0.02 against truth 0.46, 0.38, 0.27,
  0.13, 0.01: close near the wall; but the baseline depends on surface orientation, so this is a diagnostic, not a fix.
- **Single pass (4C): works.** Accumulating a second alpha inside the existing march for t <= 160 reproduces the two-march AO
  with **max difference 0.0** on Kino and cuts the whole bake from 4.2 s to 3.4 s. Both numbers are the full bake including
  raster and voxelisation. Distance weighting is only available in the single pass.
- Cone weights 0.25 + 5 x 0.15 sum to 1; I did not separately validate them against the cosine integral.

## 5. Materials, static models, lights (feasibility only)
`audit/t6_feasibility.py` (`results/t6_feasibility_kino.txt`).
- **Vertex colours carry no albedo**: 98.3% of Kino's 471,280 world vertices are white.
- **Diffuse textures are not in the zone**: it holds 1,249 inline image blobs (6.5 MB), the lightmaps and small images. The 812
  materials are layer names such as `*24n_136n_103(wc/eb_art_ceiling_plaster01:wc/decal_...)`; the colour map would have to
  be decoded from the iwd/iwi files (the converter has `iwi_repack.py`) and reduced to a mean colour per material (first
  layer, ignoring decals). Feasible; a separate step.
- **Static models:** 3,326 instances in Kino are outside the volume. Large ones (furniture, pillars) would need their bounds
  or a low-detail triangle set added to the voxeliser.
- **Other lights:** the zone lists 90 primary lights (and 90 light regions); no further static light array was found in this
  scan, so "other static lights" beyond what the secondary lightmaps already contain is not available as data here.
  Scope stays diffuse and static, as the review says.

## 6. Resolution and memory
Same Kino scene, same code, `vct_bake` with 20 / 30 / 40 units:
| Voxel | Voxels | Volume (float) | Bake wall time | Bounce corr. vs 20 (p0 / p1) | AO corr. vs 20 | Mean AO (20 = 0.475 / 0.601) |
|---|---|---|---|---|---|---|
| 20 | 6.1 M (100%) | 509 MB | 4.0 s | 1 | 1 | 0.475 / 0.601 |
| 30 | 1.8 M (29.5%) | 153 MB | 2.5 s | 0.87 / 0.86 | 0.91 / 0.91 | 0.475 / 0.587 |
| 40 | 0.8 M (13.1%) | 64 MB | 2.1 s | 0.81 / 0.85 | 0.88 / 0.91 | 0.508 / 0.630 |
Bounce mean grows 1.19x (30) and 1.28-1.35x (40) with coarser voxels. These differences mix real resolution effects with the
self-occlusion bias above, so choose the voxel size after that is fixed. The largest bake (Call of the Dead) needs 1.0 GB at 20
units; sparse bricks are not justified for an offline PC tool at this size.

## Test scenes from the review
| Scene | Status |
|---|---|
| Single illuminated wall | done (T4 A) |
| Two coloured walls | done (T4 B) |
| Thin wall at several angles | axis-aligned and 45 degrees done (T4 C, D) |
| Enclosed corner | done (T5, with ground truth) |
| Parallel walls | not done |
| Multiple UV islands | done on real data (T3) |
| Open outdoor area | done as an open floor (T5) |
| Four fixed-camera comparisons (original, bounce, AO, both) | **not done**: needs a screenshot script that does not drift in Vita3K |

## Status and what I propose, in the review's order (no code changed yet)
1. Lightmap: tighten the extension rule with a chart id (small gain). 2. Directional opacity and pre-integrated mips (the main
fix for slab loss, edge-on opacity and AO self-occlusion). 3. Fix the spot term (drop the cone, keep the mask), then run the
controlled-light test and the on/off room to settle units and double counting. 4. AO in a single pass with distance
weighting, after self-occlusion is removed. 5. Material albedo from the iwi colour maps; large static models. 6. Voxel size
30 once 2 is done. Everything that has been baked and rendered so far used the buggy spot term and the biased AO: those zones
and their Vita3K comparisons should be treated as a prototype, not evidence about VCT.
