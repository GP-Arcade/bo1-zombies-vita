"""Does the ORIGINAL secondary lightmap already contain primary-light bounce? Decode the original Kino light, compare with the baker's D (direct) and B (bounce).
Usage: t11_orig_vs_bounce.py <zone.ff> <zone.pkl> <out.bin>   (PC-side, no rendering)"""
import sys, pickle, zlib, numpy as np
sys.path.insert(0, '..')
from lm_codec import *
ff, pk, vb = sys.argv[1:4]
z = pickle.load(open(pk, 'rb')); img = {i['name']: i for i in z['img']}; st = {n: (w, h) for n, w, h in z['structs']}
f = open(vb, 'rb'); k = 0
def dil(a, n):  # box-blur of a scalar by n texels (mean), to compare with a smoothed direct field
    r = n // 2; p = np.pad(a, r, mode='edge').astype(np.float64); c = p.cumsum(0).cumsum(1); c = np.pad(c, ((1, 0), (1, 0)))
    H, W = a.shape; return ((c[n:n+H, n:n+W] - c[:H, n:n+W] - c[n:n+H, :W] + c[:H, :W]) / (n * n)).astype(np.float32)
for k in range(2):
    w, h = np.frombuffer(f.read(8), '<i4'); D = np.frombuffer(f.read(w*h*12), '<f4').reshape(h, w, 3); B = np.frombuffer(f.read(w*h*12), '<f4').reshape(h, w, 3)
    cov = np.frombuffer(f.read(w*h), np.uint8).reshape(h, w) > 0; AO = np.frombuffer(f.read(w*h*4), '<f4').reshape(h, w)
    ns, nb = '*lightmap%d_secondary' % k, '*lightmap%d_secondaryb' % k; sw, sh = st[ns]
    sec = dec565(img[ns]['body'], sw, sh); secb = decB(img[nb]['body'], w, h)
    L, _, _ = light(sec, secb, w, h); Lg = L.mean(-1); Dg = D.mean(-1); Bg = B.mean(-1)
    direct = cov & (Dg > 0.01); nod = cov & (Dg <= 0.01) & (Lg > 0)
    print('page %d: covered %d, directly lit (D>0.01) %d, not directly lit %d' % (k, cov.sum(), direct.sum(), nod.sum()))
    print('  original light mean: directly-lit texels %.3f, not-directly-lit %.3f; baker D mean (lit) %.3f, B mean (all covered) %.3f' % (Lg[direct].mean(), Lg[nod].mean(), Dg[direct].mean(), Bg[cov].mean()))
    for nm, m in (('all covered', cov & (Lg > 0)), ('not directly lit', nod), ('directly lit', direct)):
        if m.sum() < 100: continue
        c = lambda a, b: np.corrcoef(a[m], b[m])[0, 1]
        # linear fit  L_orig = a*B + b*Dsmooth + c  on the mask
        Ds = dil(Dg * cov, 9)
        X = np.stack([Bg[m], Ds[m], np.ones(m.sum())], 1); coef, *_ = np.linalg.lstsq(X, Lg[m], rcond=None)
        print('  %-18s n=%7d corr(L,B)=%.3f corr(L,D smooth 9)=%.3f corr(B,D smooth)=%.3f | fit L = %.2f*B + %.3f*Dsm + %.2f' % (nm, m.sum(), c(Lg, Bg), c(Lg, Ds), c(Bg, Ds), coef[0], coef[1], coef[2]))
