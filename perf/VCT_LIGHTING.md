# Voxel cone tracing (LUMEN CYCLE write-up) on Kino: viability test (2026-12-10)

Question: can the CPU voxel cone tracer / VCT+ of the LUMEN CYCLE PDF be used on a map of this port? Everything below is
Vita3K or PC-side. **Nothing was measured on a Vita.**

## Verdict
- **Runtime VCT (the PDF's method): not feasible here.** It needs source for the renderer: a worker thread, a per-frame
  vertex-colour or shader feed. This port's renderer is the eboot's own native one with no source; the world is drawn
  with lightmaps, not vertex colours (vertex colours carry ~nothing, see LIGHTING.md section 3), and map memory is tight.
  A binary patch hooking a new CPU job into the frame is not a realistic project for a static map.
- **Offline VCT bake into the existing lightmaps: feasible, costs the Vita nothing** (same files, same size, same
  shaders, same draws). Built and run on Kino. It adds light bounced from the map's primary lights (sun, spots, omnis),
  which default mode does not draw at all. Effect at the strengths tried is **subtle**, and some unknowns remain (below).
  It cannot light dynamic things (zombies, muzzle flashes); it is static GI only, which is what the lightmaps are.

## What was built (perf/tools/vct/)
| Tool | Does |
|---|---|
| `zone_dump.py` | lightmap pages, primary lights (ComPrimaryLight 220 B) from a converted zone |
| `prep_scene.py` | triangles (316k, playable bbox), lightmap UVs, normals (packed byte n=(b-127)/127), surface primary-light index (GfxSurface byte 54), primary mask |
| `vct_bake.c` | the PDF's algorithm on the PC, OpenMP: conservative lightmap-texel raster; direct term D = 2 x mask x light colour x spot cone (the HD MODE shader's own term); 20-unit voxel grid, coverage opacity, six anisotropic radiance faces, plain 2x2x2 mips; 6 cones per texel (1 + 5 at 60 deg, aperture 60) with the VCT+ opacity-per-step correction; albedo 0.4 |
| `lm_codec.py`, `patch_zone.py` | decode/encode the secondary lightmaps and write D and bounce back into the zone (same byte size) |
Kino numbers: 7.7 M voxels, 641 MB float volume (PC only), bake about 2 s on 4 cores. Lightmap pages 512x1024 and 512x512,
about 42 % and 46 % of texels hold geometry. Lightmap texels are coarse (a texel spans ~40-60 world units; many triangles
are smaller than one), so the voxel size (20) is finer than the lightmap: voxels are not the limit, the texels are.

## Lightmap format decoded (from the eboot shader source)
secondary R5G6B5 (W x 2H): top half = colour of component 1, bottom half = component 2; secondaryB G16R16 (W x H) = two
brightnesses x31.875. light = b1 x (4R, 2(1-R-B), 4B)top + w x b2 x (...)bottom, G holds a direction. HD MODE adds
`direct = primary.g x 2 x lightColour` inside `sqrt(bs^2 + direct x params.y^2/256)`. Bounce was added to component 1 (R, B
re-encoded, G kept).

## Result in Vita3K (default mode, spawn views, same script, original vs baked)
Scale = factor applied to D and bounce before adding to the lightmap light (the engine's unit factor is unknown, see below).
| Run | mean grey of the spawn views | change |
|---|---|---|
| original | 28.0 / 32.1 | |
| scale 0.05 | 29.1 / 33.2 | +4 %, not visible by eye |
| scale 0.2 | 29.5 / 33.2 | +5 %, barely visible |
Pictures: `/mnt/project-files/vct-lighting/cmp_s05.png`, `cmp_s20.png` (left original, right baked; frames in rows 2-3 are
not the same view because the scripted turn drifts in the emulator; rows 1 and 4 are comparable; the hand differs by
animation only). The bake output per texel is in `viz_page1.png` (direct, bounce, coverage).

## Honest limits and unknowns
1. **Units not calibrated.** The factor between my D and the engine's `params.y^2/256 / params.w` is unknown, so the
   strengths tried are guesses. A proper calibration needs the HD MODE render of the same views (or the `.baked` file
   format). I did not do it, so I cannot say what "right" looks like; my two scales may be both too weak.
2. **Possible double counting.** The PC compiler may already have baked bounce from the primary lights into the secondary
   lightmaps. If so the bounce adds on top. Unverified.
3. Light and spot cookies are approximated by the cone angles; only the surface's one primary light is used; static
   models (furniture, props) are not in the volume, so they neither occlude nor reflect.
4. The spawn views contain few primary-lit surfaces; the lamp-lit areas were not captured in comparable frames. A better
   test needs a fixed-camera screenshot script (the bench cull scan used here drifts under emulation).
5. Albedo is a flat 0.4 instead of the real surface colours.

## Cost on the Vita (reasoning, not measured)
Zero runtime cost: no new draws, shaders or textures; the zone grows 0.2 MB because of recompression only. Bake is a
PC step (converter side). Adding it to the converter would mean porting the C tool (or shipping it) and running it per map
after `zone_repack.py`; it needs the vitalight `.bin` for the mask. HD MODE would double-light the same areas, so it would
be a default-mode option or replace HD's static lights, not stack with it.

## Recommendation
Not worth pursuing as "Lumen" on this port. If the goal is nicer static light in default mode, the useful next step is
the calibration in point 1 plus a fixed-view capture; then decide whether baking primary-light bounce (and possibly the
direct term, which would let default mode look like HD without its +30 % world draws) is wanted. That second idea is the
one with real value: **bake the direct term of the primary lights into the lightmap and HD MODE's draw cost goes away
for static light**, at the price of dynamic shadows from zombies.

## Update 2026-12-10 (later): all maps, baked AO
- `prep_scene.py`/`vct_bake.c`/`patch_zone.py` now handle any number of lightmap pages and pick the volume box themselves
  (0.5-99.5 percentile of lightmapped vertices + 300). All 10 maps baked (scale 0.2, albedo 0.4, ~1 min each incl. dumps).
- **AO:** the same 6 cones also give occlusion (cone opacity over 160 units); the texel's light is scaled by
  1 - 0.6 x (1 - AO). This is voxel AO baked into the lightmap (contact darkening in corners/edges at lightmap-texel
  resolution, ~40-60 units, so it is soft), not ray-traced AO.
- Vita3K: Kino (with AO) and Call of the Dead (baked) boot and render without errors; difference is subtle by eye.
  Other maps baked but not launched. No Vita measurements.
- AO cannot go into shadow maps (runtime, made by the eboot each frame), diffuse textures (shared, tiled; LIGHTING.md
  section 3) or shaders (would need an eboot shader patch plus per-pixel data we do not have). Lightmaps are the only place.

## Path-traced alternative

`tools/vct/pt_bake.c` bakes the same D, B and AO with Monte Carlo path tracing instead of voxel cones, into the same
output format (use `scale_b` 1 with it). See `PATHTRACE.md`.
