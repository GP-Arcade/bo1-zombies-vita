"""Audit tests 1 and 2 (no changes to the baker). Usage: t1_t2.py <zone.ff> <zone_dump.pkl> <scene.bin> <vct_out.bin>
T1: decode every lightmap page and re-encode without change; compare bytes.
T2: is the spot cone already inside the primary mask? For texels of spot-lit surfaces compare mask against the cone factor."""
import sys, os, pickle, struct
import numpy as np
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..'))
from lm_codec import *
z = pickle.load(open(sys.argv[2], 'rb')); img = {i['name']: i for i in z['img']}; st = {n: (w, h) for n, w, h in z['structs']}
npg = 0
while '*lightmap%d_secondaryb' % npg in st: npg += 1
print('== T1 no-op round trip')
for k in range(npg):
    ns, nb = '*lightmap%d_secondary' % k, '*lightmap%d_secondaryb' % k
    sw, sh = st[ns]; bw, bh = st[nb]
    raw_s, raw_b = img[ns]['body'], img[nb]['body']
    sec = dec565(raw_s, sw, sh); b = decB(raw_b, bw, bh)
    s2 = enc565(sec); b2 = encB(b)
    ds = np.frombuffer(raw_s, '<u2') != np.frombuffer(s2, '<u2'); db = np.frombuffer(raw_b, '<u2') != np.frombuffer(b2, '<u2')
    print('page', k, 'secondary mismatching words', int(ds.sum()), 'of', ds.size, '| secondaryb mismatching words', int(db.sum()), 'of', db.size,
          '| max brightness error', float(np.abs(np.frombuffer(raw_b, '<u2').astype(float) - np.frombuffer(b2, '<u2').astype(float)).max()))
    # colour reconstruction round trip (R,B -> encode_top -> colour)
    top = sec[:bh]; L = b[..., 0:1] * colour(top)
    nt, b1 = encode_top(L, top); L2 = b1[..., None] * colour(nt)
    m = L.sum(-1) > 0.05
    rel = np.abs(L2 - L).sum(-1)[m] / L.sum(-1)[m]
    print('   encode_top round trip on', int(m.sum()), 'texels: mean rel colour error %.4f, p99 %.4f, p99.9 %.4f' % (rel.mean(), np.percentile(rel, 99), np.percentile(rel, 99.9)))
print('== T2 spot cone vs primary mask')
f = open(sys.argv[3], 'rb'); assert f.read(4) == b'VCT1'
bb = struct.unpack('<6f', f.read(24)); ntri, nl, npg2 = struct.unpack('<3i', f.read(12))
dims = [struct.unpack('<2i', f.read(8)) for _ in range(npg2)]
masks = []
for k in range(npg2):
    w, h = struct.unpack('<2i', f.read(8)); masks.append((w, h, np.frombuffer(f.read(w * h), np.uint8).reshape(h, w) if w else None))
lights = np.frombuffer(f.read(nl * 52), dtype=[('type', '<i4'), ('col', '<f4', 3), ('dir', '<f4', 3), ('org', '<f4', 3), ('radius', '<f4'), ('cosout', '<f4'), ('cosin', '<f4')])
tris = np.frombuffer(f.read(), dtype=[('p', '<f4', (3, 3)), ('uv', '<f4', (3, 2)), ('n', '<f4', (3, 3)), ('page', '<i2'), ('light', '<i2')])
sel = (tris['page'] >= 0) & (tris['light'] > 0)
t = tris[sel]; L = lights[t['light']]
spot = L['type'] == 2
res = []
for name, m in (('spot', spot), ('omni', L['type'] == 3), ('sun', L['type'] == 1)):
    tt = t[m]; LL = L[m]
    if len(tt) == 0: continue
    c = tt['p'].mean(1); uv = tt['uv'].mean(1); pg = tt['page']
    g = np.zeros(len(tt))
    for k in range(npg2):
        w, h, mk = masks[k]; s = pg == k
        if mk is None or not s.any(): continue
        x = np.clip((uv[s, 0] * w).astype(int), 0, w - 1); y = np.clip((uv[s, 1] * h).astype(int), 0, h - 1); g[s] = mk[y, x] / 255.0
    d = c - LL['org']; dist = np.linalg.norm(d, axis=1); cs = (d * LL['dir']).sum(1) / np.maximum(dist, 1e-3)
    lo = np.minimum(LL['cosout'], LL['cosin']); hi = np.maximum(LL['cosout'], LL['cosin'])
    cone = np.clip((cs - lo) / np.maximum(hi - lo, 1e-6), 0, 1) if name == 'spot' else np.ones(len(tt))
    inr = dist < LL['radius']
    print(name, 'triangles', len(tt))
    if name == 'spot':
        out = cone <= 0
        print('  outside the cone (cone factor 0): %d triangles, mask > 0 on %.1f%% of them, mean mask %.3f' % (out.sum(), 100 * (g[out] > 0.02).mean() if out.any() else 0, g[out].mean() if out.any() else 0))
        full = cone >= 1
        print('  fully inside the cone: %d triangles, mask > 0 on %.1f%%, mean mask %.3f' % (full.sum(), 100 * (g[full] > 0.02).mean(), g[full].mean()))
        edge = (cone > 0) & (cone < 1)
        print('  in the soft edge band: %d triangles, mean mask %.3f, mean cone %.3f' % (edge.sum(), g[edge].mean() if edge.any() else 0, cone[edge].mean() if edge.any() else 0))
        if edge.sum() > 20 and g[edge].std() > 0: print('  corr(mask, cone) inside edge band %.3f' % np.corrcoef(g[edge], cone[edge])[0, 1])
    # distance falloff: does the mask fall with distance / radius?
    ok = inr & (g > 0)
    if ok.sum() > 50:
        r = dist[ok] / LL['radius'][ok]
        bins = np.digitize(r, [0.25, 0.5, 0.75, 1.0])
        print('  mean mask by distance/radius quartile:', [round(float(g[ok][bins == i].mean()), 3) if (bins == i).any() else None for i in range(4)], '| beyond radius with mask>0: %.1f%%' % (100 * ((~inr) & (g > 0)).sum() / max(1, ((~inr)).sum())))
