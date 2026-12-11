"""T2b: which cone convention matches the primary mask? Tries dir and -dir, and cos thresholds. Usage: t2b.py <scene.bin>"""
import sys, struct, numpy as np
f = open(sys.argv[1], 'rb'); f.read(4); f.read(24); ntri, nl, npg = struct.unpack('<3i', f.read(12))
for _ in range(npg): f.read(8)
masks = []
for k in range(npg):
    w, h = struct.unpack('<2i', f.read(8)); masks.append((w, h, np.frombuffer(f.read(w * h), np.uint8).reshape(h, w) if w else None))
lights = np.frombuffer(f.read(nl * 52), dtype=[('type', '<i4'), ('col', '<f4', 3), ('dir', '<f4', 3), ('org', '<f4', 3), ('radius', '<f4'), ('cosout', '<f4'), ('cosin', '<f4')])
tris = np.frombuffer(f.read(), dtype=[('p', '<f4', (3, 3)), ('uv', '<f4', (3, 2)), ('n', '<f4', (3, 3)), ('page', '<i2'), ('light', '<i2')])
t = tris[(tris['page'] >= 0) & (tris['light'] > 0)]; L = lights[t['light']]
m = L['type'] == 2; t = t[m]; L = L[m]
c = t['p'].mean(1); uv = t['uv'].mean(1); g = np.zeros(len(t))
for k in range(npg):
    w, h, mk = masks[k]; s = t['page'] == k
    if mk is None or not s.any(): continue
    g[s] = mk[np.clip((uv[s, 1] * h).astype(int), 0, h - 1), np.clip((uv[s, 0] * w).astype(int), 0, w - 1)] / 255.0
d = c - L['org']; dist = np.linalg.norm(d, axis=1); u = d / dist[:, None]
for name, dirv in (('dir', L['dir']), ('-dir', -L['dir'])):
    cs = (u * dirv).sum(1)
    print(name, 'cos percentiles 5/25/50/75/95:', np.round(np.percentile(cs, [5, 25, 50, 75, 95]), 2), '| fraction with cos > cosout: %.3f' % (cs > L['cosout']).mean(),
          '| mean mask cos>cosout %.3f vs cos<=cosout %.3f' % (g[cs > L['cosout']].mean() if (cs > L['cosout']).any() else -1, g[cs <= L['cosout']].mean()))
print('unique cosout values', np.unique(np.round(L['cosout'], 2))[:8], 'cosin', np.unique(np.round(L['cosin'], 2))[:8])
print('mask>0 fraction %.3f, mean %.3f' % ((g > 0.02).mean(), g.mean()))
# alternative: facing the light (n . -u)
nrm = t['n'].mean(1); nrm /= np.maximum(np.linalg.norm(nrm, axis=1), 1e-6)[:, None]
fac = -(nrm * u).sum(1)
print('mask by facing: facing light (n.L>0.2) mean %.3f | back-facing mean %.3f' % (g[fac > 0.2].mean(), g[fac < -0.2].mean()))
print('--- with the corrected axis (-dir)')
cs = (u * -L['dir']).sum(1); lo = np.minimum(L['cosout'], L['cosin']); hi = np.maximum(L['cosout'], L['cosin'])
cone = np.clip((cs - lo) / np.maximum(hi - lo, 1e-6), 0, 1)
for nm, s in (('outside cone (0)', cone <= 0), ('edge band', (cone > 0) & (cone < 1)), ('core (1)', cone >= 1)):
    gg = g[s]; print('%-18s n=%6d  mask>0.02 on %.1f%%  mean mask %.3f' % (nm, s.sum(), 100 * (gg > 0.02).mean() if len(gg) else 0, gg.mean() if len(gg) else 0))
e = (cone > 0) & (cone < 1)
print('corr(mask, cone) in edge band: %.3f (n=%d)' % (np.corrcoef(g[e], cone[e])[0, 1], e.sum()))
core = cone >= 1; r = dist[core] / L['radius'][core]
print('core: mean mask by dist/radius quartile', [round(float(g[core][np.digitize(r, [.25, .5, .75, 1.0]) == i].mean()), 3) for i in range(4)])
