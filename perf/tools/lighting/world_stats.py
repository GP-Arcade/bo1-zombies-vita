"""Diffuse UV area, material sharing and lightmap use of a world (pickle from world_dump.py). Usage: world_stats.py <pkl> [tile px]"""
import pickle, struct, sys, collections, math
d = pickle.load(open(sys.argv[1], 'rb'))
TEX = int(sys.argv[2]) if len(sys.argv) > 2 else 128
verts, idx = d['verts'], d['idx']
def V(i):
    o = i * 36
    x, y, z = struct.unpack_from('<3f', verts, o)
    u, v, lu, lv = struct.unpack_from('<4f', verts, o + 16)
    return (x, y, z), (u, v), (lu, lv)
def tri_area2(a, b, c):
    return abs((b[0]-a[0])*(c[1]-a[1]) - (c[0]-a[0])*(b[1]-a[1])) / 2
mat_surfs = collections.Counter(); mat_lm = collections.defaultdict(set)
uv_area = 0.0; lm_area = collections.Counter(); world_area = 0.0; tris_total = 0
mat_uv = collections.Counter(); tiled = 0; surf_n = 0; nolm = 0
span_tiles = []
for s, m in d['surfs']:
    fv, = struct.unpack_from('<i', s, 28); vc, tc = struct.unpack_from('<HH', s, 32); bi, = struct.unpack_from('<i', s, 36)
    lmi = s[52]
    if tc == 0: continue
    surf_n += 1
    if lmi == 0x1f or lmi == 0xff: nolm += 1
    mat_surfs[m] += 1; mat_lm[m].add(lmi)
    us = []; vs = []
    for t in range(tc):
        ii = struct.unpack_from('<3H', idx, (bi + 3 * t) * 2)
        P = [V(fv + k) for k in ii]
        a = tri_area2(P[0][1], P[1][1], P[2][1]); uv_area += a; mat_uv[m] += a
        lm_area[lmi] += tri_area2(P[0][2], P[1][2], P[2][2])
        A = [P[k][0] for k in range(3)]
        ab = [A[1][j]-A[0][j] for j in range(3)]; ac = [A[2][j]-A[0][j] for j in range(3)]
        cr = (ab[1]*ac[2]-ab[2]*ac[1], ab[2]*ac[0]-ab[0]*ac[2], ab[0]*ac[1]-ab[1]*ac[0])
        world_area += math.sqrt(sum(c*c for c in cr)) / 2
        for p in P: us.append(p[1][0]); vs.append(p[1][1])
        tris_total += 1
    span = (max(us)-min(us)) * (max(vs)-min(vs))
    span_tiles.append(span)
    if max(us)-min(us) > 1.001 or max(vs)-min(vs) > 1.001: tiled += 1
print('surfaces with tris', surf_n, 'tris', tris_total, 'materials', len(mat_surfs), 'no-lightmap surfaces', nolm)
shared = [m for m, n in mat_surfs.items() if n > 1]
print('materials used by >1 surface:', len(shared), 'covering', sum(mat_surfs[m] for m in shared), 'surfaces')
print('materials spanning both lightmap pages:', sum(1 for m in mat_lm if len(mat_lm[m]) > 1))
print('surfaces whose diffuse UVs repeat (span > 1 tile):', tiled, '(%.0f%%)' % (100.0 * tiled / surf_n))
print('total diffuse UV area (tiles):', round(uv_area), ' -> unique texels at %d px a tile: %.1f M texels' % (TEX, uv_area * TEX * TEX / 1e6))
for k, a in sorted(lm_area.items()):
    print('lightmap page', k, 'UV area used', round(a, 3))
print('world surface area (units^2) %.3g' % world_area)
top = mat_surfs.most_common(8)
print('most shared materials:', top)
# robust: visible materials only, per-surface UV area capped by its own lightmap scale
vis_uv = 0.0; vis_world = 0.0; vis_lm = 0.0; per = []
for s, m in d['surfs']:
    if m is None or 'caulk' in m or 'shadow' in m.split('/')[-1][:7]: continue
    fv, = struct.unpack_from('<i', s, 28); vc, tc = struct.unpack_from('<HH', s, 32); bi, = struct.unpack_from('<i', s, 36)
    if tc == 0 or s[52] > 1: continue
    su = sw = sl = 0.0
    for t in range(tc):
        ii = struct.unpack_from('<3H', idx, (bi + 3 * t) * 2)
        P = [V(fv + k) for k in ii]
        su += tri_area2(P[0][1], P[1][1], P[2][1]); sl += tri_area2(P[0][2], P[1][2], P[2][2])
        A = [P[k][0] for k in range(3)]
        ab = [A[1][j]-A[0][j] for j in range(3)]; ac = [A[2][j]-A[0][j] for j in range(3)]
        cr = (ab[1]*ac[2]-ab[2]*ac[1], ab[2]*ac[0]-ab[0]*ac[2], ab[0]*ac[1]-ab[1]*ac[0])
        sw += math.sqrt(sum(c*c for c in cr)) / 2
    vis_uv += su; vis_world += sw; vis_lm += sl
    if sw > 0: per.append(su / sw)
per.sort()
print('VISIBLE lit surfaces: diffuse UV area %.0f tiles, lightmap UV area %.3f pages, world area %.3g' % (vis_uv, vis_lm, vis_world))
print('median tiles per 1000 units^2: %.3f' % (1000 * per[len(per)//2]))
for tex in (64, 128, 256, 512):
    print('  unique texels if each surface had its own texture at %d px a tile: %.0f M texels = %.0f MB as DXT1 (4 bpp)' % (tex, vis_uv*tex*tex/1e6, vis_uv*tex*tex/2/1048576))
print('  lightmap texels used now: %.2f M (pages 512x1024 + 1024x1024 at their sizes)' % ((0.092*512*1024+0.408*1024*1024)/1e6))
