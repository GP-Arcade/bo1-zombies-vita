"""Would lighting baked into vertex colours keep the lightmap detail? (pickle from world_dump.py). Usage: vc_stats.py <pkl>"""
import pickle, struct, sys, math
d = pickle.load(open(sys.argv[1], 'rb')); verts, idx = d['verts'], d['idx']
def P(i): return struct.unpack_from('<3f', verts, i*36), struct.unpack_from('<2f', verts, i*36+24)
areas = []; lmtex = []
for s, m in d['surfs']:
    if m is None or 'caulk' in m: continue
    fv, = struct.unpack_from('<i', s, 28); vc, tc = struct.unpack_from('<HH', s, 32); bi, = struct.unpack_from('<i', s, 36)
    if tc == 0 or s[52] > 1: continue
    W = 512 if s[52] == 0 else 1024; H = 1024
    for t in range(tc):
        ii = struct.unpack_from('<3H', idx, (bi + 3*t)*2)
        Q = [P(fv+k) for k in ii]
        A = [q[0] for q in Q]; L = [q[1] for q in Q]
        ab = [A[1][j]-A[0][j] for j in range(3)]; ac = [A[2][j]-A[0][j] for j in range(3)]
        cr = (ab[1]*ac[2]-ab[2]*ac[1], ab[2]*ac[0]-ab[0]*ac[2], ab[0]*ac[1]-ab[1]*ac[0])
        a = math.sqrt(sum(c*c for c in cr))/2
        la = abs((L[1][0]-L[0][0])*(L[2][1]-L[0][1])-(L[2][0]-L[0][0])*(L[1][1]-L[0][1]))/2 * W * H * 0.5  # secondary: half height a colour
        areas.append(a); lmtex.append(la)
tot = sum(areas); totl = sum(lmtex)
print('triangles', len(areas), 'area-weighted mean triangle area %.0f units^2' % (sum(a*a for a in areas)/tot))
print('lightmap texels on visible lit triangles: %.0f; mean %.1f units^2 a texel' % (totl, tot/totl))
print('area-weighted lightmap texels per triangle: %.0f' % (sum(l*a for l, a in zip(lmtex, areas))/tot))
big = sum(a for a, l in zip(areas, lmtex) if l > 4)
print('share of world area on triangles covering > 4 lightmap texels (vertex colours would lose detail there): %.0f%%' % (100*big/tot))
