"""ratio_by_light.py <scene> <zone.pkl> <vct_out> <A> <B> <C> <views.txt> <s0> [hfov eye]: per primary light, the median of
(HD's added light) / (the baked variant's added light), over screenshot pixels where the baked variant changed the picture.
Squared domain: u = B^2 - A^2 (HD), v = C^2 - A^2 (variant built with D x s0), pixel ratio r = u / v, so HD's factor for the
light is s0 x r. Prints per light: pixel count, median r, and the 25/75 % range; plus the share of HD's added light on pixels
the variant did not change at all."""
import sys, collections
import numpy as np
sys.path.insert(0, __file__.rsplit('/', 1)[0])
from fit_direct import *
scene, zonepk, vct, Adir, Bdir, Cdir, vt = sys.argv[1:8]
s0 = float(sys.argv[8]); hfov = float(sys.argv[9]) if len(sys.argv) > 9 else 90.0; eye = float(sys.argv[10]) if len(sys.argv) > 10 else 55.0
bad = set(int(x) for x in (sys.argv[11].split(',') if len(sys.argv) > 11 else []))
views, lights = load_views(scene, zonepk, vct, Adir, Bdir, vt, hfov, eye)
per = collections.defaultdict(list); miss = 0.0; tot = 0.0
for v in views:
    if v['n'] in bad: continue
    n = v['n']
    c = np.asarray(Image.open('%s/v%02d.png' % (Cdir, n)).convert('RGB')).astype(np.float32) / 255
    a, b, ok, ids = v['a'], v['b'], v['ok'], v['ids']
    ok = ok & (c.max(-1) < 0.96)
    u = (b * b - a * a).mean(-1); w = (c * c - a * a).mean(-1)
    sel = ok & (w > 0.004) & (u > 0.0005)
    r = u[sel] / w[sel]; lid = ids['light'][sel]
    for l, x in zip(lid, r): per[int(l)].append(x)
    both = ok & (u > 0.004)
    tot += u[both].sum(); miss += u[both & (w <= 0.004)].sum()
print('share of HD added light on pixels the bake did not change: %.2f' % (miss / max(tot, 1e-9)))
print('light  type  npx   median r   q25   q75   -> factor (s0 x r)   colour')
rows = []
for l, x in per.items():
    x = np.array(x)
    if len(x) < 400: continue
    rows.append((l, lights[l]['type'], len(x), np.median(x), np.percentile(x, 25), np.percentile(x, 75)))
for l, t, n, m, q1, q3 in sorted(rows):
    print('%4d  %d  %7d  %7.2f  %6.2f %6.2f   %6.3f   %s' % (l, t, n, m, q1, q3, s0 * m, np.round(lights[l]['col'], 1)))
allr = np.concatenate([np.array(x) for x in per.values()])
print('all pixels median r %.2f -> factor %.3f' % (np.median(allr), s0 * np.median(allr)))
