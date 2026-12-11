"""Scene export for vct_bake.c (VCT lighting experiment, perf/VCT_LIGHTING.md).
Inputs: world pickle (world_dump.py), zone pickle (zone_dump.py), the map's main/vitalight/<map>.bin.
Output scene.bin: header 'VCT1', then counts and arrays - see vct_bake.c (struct Tri, Light, Mask pages).
Normals: the compact vertex's packed normal, n = (byte - 127) / 127 for the first three of four bytes (checked: faces the
surface's primary light on 89 % of triangles; the winding normal is the opposite way).
Usage: prep_scene.py <world.pkl> <zone.pkl> <vitalight.bin> <out scene.bin> [bbox xmin ymin zmin xmax ymax zmax]"""
import pickle, struct, sys
import numpy as np
world = pickle.load(open(sys.argv[1], 'rb')); zone = pickle.load(open(sys.argv[2], 'rb'))
mask = open(sys.argv[3], 'rb').read()
bbox = [float(x) for x in sys.argv[5:11]] if len(sys.argv) >= 11 else None
v = np.frombuffer(world['verts'], dtype='<f4').reshape(-1, 9)
vb = np.frombuffer(world['verts'], dtype=np.uint8).reshape(-1, 36)
idx = np.frombuffer(world['idx'], dtype='<u2')
st = {nm: (w, h) for nm, w, h in zone['structs']}
npg = 0
while '*lightmap%d_secondaryb' % npg in st: npg += 1
if bbox is None:     # 0.5th..99.5th percentile of lightmapped vertices, plus 300
    pts = []
    for s, m in world['surfs']:
        if s[52] >= npg: continue
        fv, = struct.unpack_from('<i', s, 28); vc, = struct.unpack_from('<H', s, 32)
        pts.append(v[fv:fv + vc, 0:3])
    pts = np.concatenate(pts); lo = np.percentile(pts, 0.5, axis=0) - 300; hi = np.percentile(pts, 99.5, axis=0) + 300
    bbox = [float(x) for x in list(lo) + list(hi)]
print('bbox', [round(x) for x in bbox], 'pages', npg)
SKIP = ('sky', 'caulk', 'clip', 'nodraw', 'portal', 'trigger')
tris = []
for s, m in world['surfs']:
    if m is None or any(k in m.lower() for k in SKIP): continue
    fv, = struct.unpack_from('<i', s, 28); tc, = struct.unpack_from('<H', s, 34); bi, = struct.unpack_from('<i', s, 36)
    if tc == 0: continue
    page = s[52] if s[52] < npg else -1
    light = s[54] if page >= 0 else 0
    ii = idx[bi:bi + 3 * tc].astype(np.int64).reshape(-1, 3) + fv
    P = v[ii, 0:3]                       # (t,3,3)
    ok = (P.max(axis=(1)) >= np.array(bbox[:3])).all(1) & (P.min(axis=(1)) <= np.array(bbox[3:])).all(1)
    if not ok.any(): continue
    ii = ii[ok]
    N = (vb[ii, 32:35].astype(np.float32) - 127.0) / 127.0
    UV = v[ii, 6:8]                      # lmapCoord at +24
    rec = np.zeros(len(ii), dtype=[('p', '<f4', (3, 3)), ('uv', '<f4', (3, 2)), ('n', '<f4', (3, 3)), ('page', '<i2'), ('light', '<i2')])
    rec['p'] = v[ii, 0:3]; rec['uv'] = UV; rec['n'] = N; rec['page'] = page; rec['light'] = light
    tris.append(rec)
tris = np.concatenate(tris)
print('triangles', len(tris), 'with lightmap', int((tris['page'] >= 0).sum()))
n, ls = zone['lights']
lights = np.zeros(n, dtype=[('type', '<i4'), ('col', '<f4', 3), ('dir', '<f4', 3), ('org', '<f4', 3), ('radius', '<f4'), ('cosout', '<f4'), ('cosin', '<f4')])
for i, b in enumerate(ls):
    lights[i] = (b[0], struct.unpack_from('<3f', b, 8), struct.unpack_from('<3f', b, 20), struct.unpack_from('<3f', b, 32),
                 struct.unpack_from('<f', b, 44)[0], struct.unpack_from('<f', b, 48)[0], struct.unpack_from('<f', b, 52)[0])
# lightmap page sizes (texels): secondary is W x 2H, secondary B is W x H
pages = {}
for a, b in zip(zone['img'], zone['structs']):
    pass
st = {nm: (w, h) for nm, w, h in zone['structs']}
dims = []
for k in range(npg):
    w, h = st['*lightmap%d_secondaryb' % k]
    dims.append((w, h))
print('lightmap dims', dims)
# vitalight: BO1LP v1, count u16, per page: index u16, w u16, h u16, w*h bytes
mp = {}; cnt = 0; at = 8
if mask[:6] == b'BO1LP\x01': cnt, = struct.unpack_from('<H', mask, 6)
for _ in range(cnt):
    k, w, h = struct.unpack_from('<HHH', mask, at); at += 6
    mp[k] = (w, h, mask[at:at + w * h]); at += w * h
print('mask pages', {k: (w, h) for k, (w, h, _) in mp.items()})
with open(sys.argv[4], 'wb') as f:
    f.write(b'VCT1'); f.write(struct.pack('<6f', *bbox)); f.write(struct.pack('<iii', len(tris), n, npg))
    for k in range(npg): f.write(struct.pack('<ii', *dims[k]))
    for k in range(npg):
        if k in mp: w, h, g = mp[k]; f.write(struct.pack('<ii', w, h)); f.write(g)
        else: f.write(struct.pack('<ii', 0, 0))
    f.write(lights.tobytes()); f.write(tris.tobytes())
print('wrote', sys.argv[4])
