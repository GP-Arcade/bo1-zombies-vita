"""pick.py <run dir> <out dir>: choose one settled harness screenshot per view (marker squares) -> out/vNN.png (960x544)."""
import sys, glob, os
from PIL import Image
import numpy as np
run, out = sys.argv[1], sys.argv[2]; os.makedirs(out, exist_ok=True)
files = sorted(glob.glob(run + '/shots/t*.png'))
seq = []
for f in files:
    im = Image.open(f).convert('RGB').crop((160, 88, 1120, 632))
    a = np.asarray(im)
    d = []
    for k in range(4):
        px = a[4:16, 20 * k + 4:20 * k + 16].reshape(-1, 3).mean(0)
        c = px > 128
        if c.sum() == 0 and px.max() < 60: d.append(0)
        elif c[0] and not c[1] and not c[2]: d.append(1)
        elif c[1] and not c[0] and not c[2]: d.append(2)
        elif c[2] and not c[0] and not c[1]: d.append(3)
        else: d.append(-1)
    n = -1 if -1 in d else sum(v * 4 ** i for i, v in enumerate(d))
    seq.append((f, n, im))
best = {}
for i in range(1, len(seq)):
    f, n, im = seq[i]
    if n >= 1 and seq[i - 1][1] == n:
        best[n - 1] = (f, im)          # latest settled shot of that view
for v, (f, im) in sorted(best.items()):
    im.save('%s/v%02d.png' % (out, v))
print(run, 'views', sorted(best))
