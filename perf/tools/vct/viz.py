"""PNG previews of vct_bake output. Usage: viz.py out.bin prefix"""
import sys, numpy as np
from PIL import Image
f = open(sys.argv[1], 'rb'); 
for k in range(2):  # pages
    if not f.peek(1) if hasattr(f,'peek') else False: break
    w, h = np.frombuffer(f.read(8), '<i4')
    D = np.frombuffer(f.read(w*h*12), '<f4').reshape(h, w, 3); B = np.frombuffer(f.read(w*h*12), '<f4').reshape(h, w, 3)
    cov = np.frombuffer(f.read(w*h), np.uint8).reshape(h, w)
    print('page', k, w, h, 'cov', (cov > 0).mean(), 'D max', D.max(), 'mean(lit)', D[D.sum(2) > 0].mean() if (D.sum(2) > 0).any() else 0, 'B max', B.max(), 'B mean(cov)', B[cov > 0].mean())
    def tm(x, s): return (np.clip(x / s, 0, 1) ** (1 / 2.2) * 255).astype(np.uint8)
    Image.fromarray(np.concatenate([tm(D, 8), tm(B, 2), np.repeat((cov[..., None] * 100).astype(np.uint8), 3, 2)], 1)).save('%s_page%d.png' % (sys.argv[2], k))
