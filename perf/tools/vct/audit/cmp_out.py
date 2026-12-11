"""Compare two vct_bake outputs: python cmp_out.py a.bin b.bin  -> D/B/AO differences over covered texels"""
import sys, numpy as np
def load(p):
    f = open(p, 'rb'); out = []
    while True:
        h = f.read(8)
        if len(h) < 8: break
        w, hh = np.frombuffer(h, '<i4'); n = w * hh
        D = np.frombuffer(f.read(n * 12), '<f4').reshape(hh, w, 3); B = np.frombuffer(f.read(n * 12), '<f4').reshape(hh, w, 3)
        cov = np.frombuffer(f.read(n), np.uint8).reshape(hh, w) > 0; AO = np.frombuffer(f.read(n * 4), '<f4').reshape(hh, w); out.append((D, B, cov, AO))
    return out
a, b = load(sys.argv[1]), load(sys.argv[2])
for k, ((D1, B1, c1, A1), (D2, B2, c2, A2)) in enumerate(zip(a, b)):
    c = c1 & c2
    print('page', k, 'covered', int(c.sum()), '| D max diff %.2e | B max diff %.2e mean B %.4f (%.4f) | AO max diff %.2e mean AO %.4f (%.4f) | mean|dAO| %.4f' % (np.abs(D1 - D2)[c].max(), np.abs(B1 - B2)[c].max(), B1[c].mean(), B2[c].mean(), np.abs(A1 - A2)[c].max(), A1[c].mean(), A2[c].mean(), np.abs(A1 - A2)[c].mean()))
