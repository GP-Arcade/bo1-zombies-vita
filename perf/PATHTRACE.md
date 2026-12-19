# Monte Carlo path tracing pass for the VCT baker

`perf/tools/vct/pt_bake.c` is a second, offline baker for the same job `vct_bake.c` does: it reads the same
`scene.bin`, computes the same direct term D per lightmap texel, and writes the same output file, so
`patch_zone.py` takes its result unchanged. Where the VCT baker gathers bounce light and AO by marching six cones
through a voxel volume, the path tracer shoots rays against the real triangles.

Nothing changes on the Vita. The pass only changes the numbers written into the secondary lightmaps, which are the
same size and format as before, so frame time and memory are unchanged. `vct_bake.c` is untouched; the path tracer
includes it to reuse its rasteriser, its direct term and its file reader.

## What can take a bake

Only the lightmaps. Shadow maps are drawn by the eboot at run time (HD MODE), so there is no shadow-map file to bake
into. Diffuse textures are shared and tiled across many surfaces, so light baked into one would show up everywhere
that texture repeats. The lightmaps are the one per-surface, per-texel store, which is why both bakers write there.

## How it works

### The quantity

For a texel at point x with normal n, the bounce light is the light that arrives from every other surface in the
hemisphere above x, after one reflection at x:

    B(x) = albedo / pi * integral over the hemisphere of L(x, w) cos(theta) dw

where L(x, w) is the light leaving the first surface hit along direction w. L is that surface's own direct light D
times albedo, plus whatever it in turn received from further surfaces. The VCT baker approximates this integral
with six fat cones that read a blurred voxel copy of the scene. The path tracer estimates it with random rays.

### The estimator

Pick directions w with probability density cos(theta) / pi (cosine-weighted hemisphere sampling). Then the
cos(theta) and the 1/pi in the integral cancel against the density, and each sample is simply

    sample = albedo * D(hit)                       one bounce
    B ~= average of the samples over N rays

For more bounces the ray continues from the hit point in a new cosine-weighted direction, and its weight is
multiplied by albedo at each surface:

    path value = albedo * D(hit1) + albedo^2 * D(hit2) + albedo^3 * D(hit3) + ...

This is an unbiased Monte Carlo estimator: its average over many rays is the exact answer for the scene as
modelled. The only error is noise, and the noise falls as 1/sqrt(N): four times the rays halves the noise. A ray
that hits the back of a triangle (inside a wall) or flies past `maxdist` contributes nothing.

AO is counted on the first ray of each path: AO = 1 - (fraction of rays that hit something within `aorange`).

### Making it cheaper

- **Russian roulette.** After `PT_RRSTART` bounces, a path stops with probability 1 - q (q = albedo, capped at
  0.95) and a surviving path is divided by q. Long paths are rare but each one counts more, so the average stays
  exact while most of the work on faint high-order bounces is skipped.
- **Low-discrepancy samples (`PT_QMC=1`, default).** Instead of independent random numbers, sample k of a texel
  uses the R2 sequence (k*0.7549, k*0.5698, each mod 1), which spreads directions evenly over the hemisphere with
  no clumps or gaps. Each texel gets its own random offset (Cranley-Patterson rotation), so neighbouring texels
  don't share the same pattern. In the test below this gets the same error as plain random sampling with roughly
  a quarter of the rays at 64-256 samples.
- **Adaptive sampling (`PT_MINSPP`, `PT_TOL`).** Every 8 samples after `PT_MINSPP`, the texel's running mean and
  variance (Welford) give its standard error; the texel stops when that falls below `PT_TOL` times the mean.
  Smooth, open areas stop early and the rays go to corners and contact shadows. Off unless `PT_MINSPP` is set.
- **BVH.** Triangles go into a bounding volume hierarchy (binned surface-area heuristic, at most 4 triangles a
  leaf), so a ray tests a few dozen triangles instead of all of them.

### Same input, same output, same seed

D comes from `vct_bake.c`'s own `direct()`, so the two bakers light the scene identically and differ only in how
they gather. The bake is deterministic: the same seed gives byte-identical output on any thread count.

## How it combines with VCT

The output file has the same D, B, coverage and AO arrays as `vct_bake`'s. Use one or the other per bake:

| | VCT | path tracer |
|---|---|---|
| D | same | same |
| B | six-cone gather, needs `scale_b` 1.75 (calibrated against a one-bounce Monte Carlo reference in `VCT_AUDIT.md`) | unbiased, so `scale_b` 1 |
| AO | voxel cones, flags tuned | ray hits within `aorange` |
| bounces | 1 | `PT_BOUNCES` (1 matches what VCT bakes) |
| errors | bias: blockiness, light leaking through walls thinner than a voxel, over-occlusion | noise, falling as 1/sqrt(N) |

So in `patch_zone.py`, keep the `scale_d` you use with VCT and set `scale_b` to 1 for a path-traced bake. Pass
`VCT_SPOT` and `VCT_TYPE_SCALE` to `pt_bake` with the same values you give `vct_bake`, so D matches.

A good use is the one `VCT_AUDIT.md` already needed a reference for: path trace a map once at high sample counts and
use it to tune or check VCT's flags and scales, then ship whichever looks better on the Vita.

## Results on original test scenes

All scenes are made by `make_test_scene.py` (closed box, open floor, two rooms with a thin wall, a cornell-style
room, a floor with 1500 blocks); no game data is used. `compare_pt_vct.py` rebuilds everything:

    gcc -O3 -march=native -fopenmp -o vct_bake vct_bake.c -lm
    gcc -O3 -march=native -fopenmp -o pt_bake  pt_bake.c  -lm
    python3 compare_pt_vct.py ./vct_bake ./pt_bake out/      # about 45 s on 4 threads; --quick for less

### Cases with a known answer (albedo 0.4)

| case | exact | path tracer | VCT (calibrated, x1.75) |
|---|---|---|---|
| closed room, every wall D = 1: one bounce | 0.400 | 0.400 | 0.338 |
| same room, three bounces | 0.624 | 0.624 | (one bounce only) |
| same room, all bounces a/(1-a) | 0.667 | 0.667 | |
| open floor, nothing above: AO | 1.000 | 1.000 | 0.967 |
| dark room behind a 16-unit wall: bounce (leak) | 0.000 | 0.000 | 0.049 (11% of the lit room's floor) |

### Noise against sample count (cornell-style room, one bounce)

RMS error of B per texel against a 4096-sample bake with another seed (mean B 0.102):

| samples per texel | R2 | plain random |
|---|---|---|
| 1 | 0.335 | 0.329 |
| 4 | 0.152 | 0.166 |
| 16 | 0.064 | 0.081 |
| 64 | 0.023 | 0.041 |
| 256 | 0.009 | 0.021 |

Plain random halves its error for every 4x samples, as 1/sqrt(N) predicts. VCT's error against the same reference
is 0.051, all of it bias, so the path tracer passes it at about 32-64 samples. At 16 samples the noise is plainly
visible in the lightmap; 256 or more is the setting to ship (see `cornell_vct_vs_pt.png`).

### Bake time (blocks scene: 825,651 lightmap texels, 15,002 triangles, 4 CPU threads)

| baker | time |
|---|---|
| VCT (calibrated) | 4.3 s |
| path tracer, 16 samples, 1 bounce | 2.4 s |
| path tracer, 64 samples, 1 bounce | 7.4 s |
| path tracer, 64 samples, 3 bounces | 15.9 s |

Time grows with samples x bounces and only slowly with triangle count (the BVH). A real map has fewer texels and
many more triangles than this scene, so expect tens of seconds to a few minutes at 256 samples on a desktop CPU.

## Batch baking (drag and drop)

`tools/vct/bake_drop.bat` runs the whole chain for every zone you drop on it: dump, scene, bake, patch.

1. Once: install Python 3 with `pip install numpy pillow` (Pillow only for the before/after pictures), and put
   `pt_bake.exe` (and `vct_bake.exe` if you want VCT too) in `perf/tools/vct/` next to `bake_drop.bat`. Without
   them the tool builds them itself if a gcc with OpenMP (MSYS2/MinGW) is on PATH.
2. Drop converted zones (`<map>.ff`), or a folder of them, on `bake_drop.bat`. Drop each map's vitalight mask
   (`<map>.bin`) with them, or keep the Vita's own layout (`data/zone/Common/<map>.ff` beside
   `data/main/vitalight/<map>.bin`) and the masks are found by themselves.
3. Patched copies go to a `baked` folder next to the zones, with before/after lightmap pictures and a log. The
   original zones are never changed. A map that fails (no mask, damaged file) is reported and the rest carry on.

The first run writes `bake_settings.ini` next to the tool: path tracer or VCT, rays per texel, bounces, albedo, the
direct-light flags, `scale_d`, `scale_b` (auto: 1 for the path tracer, 1.75 for VCT), AO strength and folders. The
dumps and scene are kept in `baked/work/<map>/` and reused while the zone is unchanged, so a second bake with other
settings only reruns the bake and the patch. Dropped `scene.bin` files are baked directly, with no zone to patch.
On Linux or WSL run `python3 batch_bake.py <files or folders>` instead.

## Running it on a real map by hand

The baker is plain C with OpenMP and runs on the CPU; it does not use the graphics card. On Windows the simplest
route is WSL (Ubuntu), which has `gcc`, `python3` and `numpy`. The zone tools need `converter/zonereader` from this
repository, so run them from a checkout.

1. Build: `cd perf/tools/vct && gcc -O3 -march=native -fopenmp -o pt_bake pt_bake.c -lm`
2. Dump the map from the converted zone you play (example: Kino):

       python3 ../lighting/world_dump.py zombie_theater.ff world.pkl
       python3 zone_dump.py zombie_theater.ff zone.pkl
       python3 prep_scene.py world.pkl zone.pkl zombie_theater.bin scene.bin

   `zombie_theater.bin` is the map's `vitalight` mask (`main/vitalight/<map>.bin`, written by
   `converter/tools/lightmap_primary.py`).
3. Bake, with the same D flags you use for VCT:

       PT_SPP=256 PT_BOUNCES=1 VCT_SPOT=1 VCT_TYPE_SCALE=0.078,0.25,0.15 ./pt_bake scene.bin pt.bin 0.4 1500 160

   Add `PT_MINSPP=32 PT_TOL=0.03` to let easy texels stop early, `PT_BOUNCES=3` for more bounces, and
   `PT_ERRMAP=err.bin` to write each texel's standard error. The log prints the mean standard error of B.
4. Patch a copy of the zone: `python3 patch_zone.py zombie_theater.ff zone.pkl pt.bin zombie_theater_pt.ff <scale_d> 1 --png pt`
   (the `--png` pictures let you look at the new lightmaps before trying them on the Vita).
5. Try it on the Vita as in `VCT_HARDWARE_TEST_GUIDE.txt`: back up the original zone first, copy the patched one
   over it, and copy the backup back afterwards. If HD MODE has been used on that map, delete
   `ux0:data/bo1zombies/main/vitalight/<map>.baked` too, so the game rebakes its HD light from the new zone.

## Limits

- Flat albedo (one number for the whole map), like the VCT baker; surface colours aren't read yet.
- D is the bakers' own direct term. The zone's existing secondary lightmaps already hold the PC's baked light, so
  the same `scale_d`/`scale_b` care as with VCT applies to avoid counting light twice.
- `patch_zone.py` with path-traced output hasn't been run on a real zone here (no game data in this environment);
  the file format is identical to `vct_bake`'s, checked on the test scenes.
- No denoiser yet: use 256+ samples. A lightmap-aware denoiser, or a GPU port (CUDA/OptiX), are natural next steps.

## Files

| file | what it does |
|---|---|
| `pt_bake.c` | the path tracer (includes `vct_bake.c`) |
| `make_test_scene.py` | writes the original test scenes as `scene.bin` plus a `.json` naming each quad |
| `bake_stats.py` | per-quad D, B and AO of a bake |
| `render_view.py` | camera view of a scene lit by a bake (for comparison pictures) |
| `compare_pt_vct.py` | runs every test above and writes `results.md` and the pictures |
| `batch_bake.py`, `bake_drop.bat` | drag-and-drop batch baking of many zones, with `bake_settings.ini` |

## Open sky and thin roof tests (2026-12-19)

On 2026-12-17 VCT's bounce came out much brighter than the path tracer's on Shangri-La. Two causes were testable
without game data: the x1.75 scale was fitted in closed rooms and might over-read where the sky is open, and the
voxels might leak sunlight through the one-sided ground that sits over the map's interiors.
`tools/vct/open_sky_test.py` builds those cases (lit floor or lit plain, unlit receivers, albedo 0.4, one bounce;
path tracer at 1024 samples, two seeds) and compares the receivers' mean bounce:

| scene | path tracer | VCT x1.75 | VCT / PT |
|---|---|---|---|
| closed room, lit floor | 0.0956 | 0.0693 | 0.72 |
| same with a half-covered roof (slats) | 0.0956 | 0.0693 | 0.72 |
| same with no roof (courtyard) | 0.0956 | 0.0693 | 0.72 |
| alley (two tall walls, lit ground) | 0.0706 | 0.0641 | 0.91 |
| one wall on a big lit plain | 0.1585 | 0.0960 | 0.61 |
| closed unlit room under a sunlit plain, roof 0 / 4 / 8 / 16 / 32 units thick | 0.0000 | 0.0002 to 0.0003 | (no leak to speak of) |

With `VCT_TYPE_SCALE=0.078,0.25,0.15` (as `batch_bake.py` uses) both bakers scale D the same way and the ratios
stay the same (closed room 0.77, lone wall 0.60). A roof only changes the result with more than one bounce, since an
unlit roof neither lights nor shades the walls on the first bounce.

**Findings.** In these scenes VCT x1.75 is never brighter than the path tracer: it reads 9 to 39 % low, lowest where a
surface sees a large lit area at grazing angles, and it does not leak through one-sided roofs. So neither the open sky
nor thin ground explains the Shangri-La gap, which has to come from something in the real map's input (lights,
masks or geometry), not from the gather itself. The path tracer matches every known answer, so it stays the
recommended baker. Pinning down the Shangri-La gap needs that map's `scene.bin` (in the batch tool's
`baked/work/zombie_temple/` folder on the PC).
