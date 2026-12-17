"""Surface index per scene.bin triangle (same filter/order as prep_scene.py), int32 array. Usage: surf_ids.py <world.pkl> <zone.pkl> <scene.bin> <out.i32>"""
import sys, pickle, struct, numpy as np
world = pickle.load(open(sys.argv[1], 'rb')); zone = pickle.load(open(sys.argv[2], 'rb'))
sc = open(sys.argv[3], 'rb'); sc.read(4); bbox = struct.unpack('<6f', sc.read(24))
v = np.frombuffer(world['verts'], dtype='<f4').reshape(-1, 9); idx = np.frombuffer(world['idx'], dtype='<u2')
npg = 0; st = {n: 1 for n, w, h in zone['structs']}
while '*lightmap%d_secondaryb' % npg in st: npg += 1
SKIP = ('sky', 'caulk', 'clip', 'nodraw', 'portal', 'trigger'); out = []
for si, (s, m) in enumerate(world['surfs']):
    if m is None or any(k in m.lower() for k in SKIP): continue
    fv, = struct.unpack_from('<i', s, 28); tc, = struct.unpack_from('<H', s, 34); bi, = struct.unpack_from('<i', s, 36)
    if tc == 0: continue
    ii = idx[bi:bi + 3 * tc].astype(np.int64).reshape(-1, 3) + fv; P = v[ii, 0:3]
    ok = (P.max(axis=1) >= np.array(bbox[:3])).all(1) & (P.min(axis=1) <= np.array(bbox[3:])).all(1)
    out.append(np.full(int(ok.sum()), si, np.int32))
out = np.concatenate(out); out.tofile(sys.argv[4]); print(len(out))
