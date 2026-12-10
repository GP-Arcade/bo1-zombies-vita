"""cmp.py <A dir> <B dir> <C dir>: per-view and overall comparison of three picked-screenshot sets
(A default mode, B HD MODE, C baked lightmaps in default mode), in the squared (light) domain:
  P^2 = c^2 * light, so  B^2 - A^2 = c^2 * (HD direct term)  and  C^2 - A^2 = c^2 * (what the bake added).
Prints the regression slope of u = B^2-A^2 on v = C^2-A^2 (slope 1: the bake adds what HD MODE adds), the share of HD's
extra light that the bake missed, and mean absolute differences."""
import sys, glob, os
from PIL import Image
import numpy as np
A, B, C = sys.argv[1:4]
H, W = 544, 960
valid0 = np.ones((H, W), bool)
valid0[:26, :90] = False                 # view marker
valid0[360:, 330:900] = False            # weapon, hands
valid0[470:, 840:] = False               # health
rows = []
allu, allv = [], []
for f in sorted(glob.glob(A + '/v*.png')):
    n = os.path.basename(f)
    if not (os.path.exists(B + '/' + n) and os.path.exists(C + '/' + n)): continue
    a = np.asarray(Image.open(f).convert('RGB')).astype(np.float32) / 255
    b = np.asarray(Image.open(B + '/' + n).convert('RGB')).astype(np.float32) / 255
    c = np.asarray(Image.open(C + '/' + n).convert('RGB')).astype(np.float32) / 255
    ok = valid0 & (np.stack([a, b, c]).min((0, 3)) > 0.03) & (np.stack([a, b, c]).max((0, 3)) < 0.96)
    # emulator corruption (sky showing through): drop pixels where A and C differ wildly with no light change expected
    u = b * b - a * a; v = c * c - a * a
    u = u.mean(-1); v = v.mean(-1)
    sel = ok & (v > 0.002)
    slope = float((u[sel] * v[sel]).sum() / max((v[sel] ** 2).sum(), 1e-9)) if sel.sum() > 200 else float('nan')
    med = float(np.median(u[sel] / v[sel])) if sel.sum() > 200 else float('nan')
    miss = float(u[ok & (v <= 0.002) & (u > 0.01)].sum() / max(u[ok & (u > 0.01)].sum(), 1e-9))
    mae = lambda x, y: float(np.abs(x - y)[ok].mean() * 255)
    rows.append((n, int(sel.sum()), slope, med, miss, mae(a, b), mae(c, b), mae(c, a)))
    allu.append(u[sel]); allv.append(v[sel])
print('view   npix  slope  median  missed  |A-B|  |C-B|  |C-A|')
for r in rows:
    print('%s %6d %6.2f %6.2f  %5.2f   %5.1f  %5.1f  %5.1f' % r)
U = np.concatenate(allu); V = np.concatenate(allv)
print('overall slope %.3f (n=%d), median ratio %.3f' % ((U * V).sum() / (V * V).sum(), len(U), np.median(U / V)))
ok = [r for r in rows if r[1] > 2000 and r[2] == r[2]]
print('views with >2000 baked pixels: %d, mean MAE A-B %.2f C-B %.2f' % (len(ok), np.mean([r[5] for r in ok]), np.mean([r[6] for r in ok])))
