"""Write a vct_bake result into a converted zone's secondary lightmaps (research tool, perf/VCT_LIGHTING.md).
Adds  scale_d * D + scale_b * B  (texel light, same units as the lightmap's light) to the top component of every covered
texel, re-encoded as colour (R, B 5 bit; G, the direction, untouched) + brightness 1; the zone's size does not change.
Usage: patch_zone.py <zone.ff> <zone_dump.pkl> <vct_out.bin> <out.ff> <scale_d> <scale_b> [--png prefix]"""
import os, pickle, struct, sys, zlib
import numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from lm_codec import *
ff, pk, vb, out = sys.argv[1:5]; sd, sb = float(sys.argv[5]), float(sys.argv[6]); ao_s = float(sys.argv[sys.argv.index('--ao') + 1]) if '--ao' in sys.argv else 0.0
data = open(ff, 'rb').read(); stream = bytearray(zlib.decompress(data[12:]))
z = pickle.load(open(pk, 'rb')); img = {i['name']: i for i in z['img']}; st = {n: (w, h) for n, w, h in z['structs']}
f = open(vb, 'rb')
def dilate(a, cov, n=2):
    a = a.copy(); c = cov.copy()
    for _ in range(n):
        s = np.zeros_like(a); k = np.zeros(c.shape, np.float32)
        for dy, dx in ((1, 0), (-1, 0), (0, 1), (0, -1), (1, 1), (-1, -1), (1, -1), (-1, 1)):
            r = np.roll(np.roll(a, dy, 0), dx, 1); rc = np.roll(np.roll(c, dy, 0), dx, 1)
            s += r * rc[..., None]; k += rc
        new = (~c) & (k > 0); a[new] = s[new] / k[new][:, None]; c = c | new
    return a
stats = []
npg = 0
while '*lightmap%d_secondaryb' % npg in st: npg += 1
for k in range(npg):
    w, h = np.frombuffer(f.read(8), '<i4')
    D = np.frombuffer(f.read(w * h * 12), '<f4').reshape(h, w, 3); B = np.frombuffer(f.read(w * h * 12), '<f4').reshape(h, w, 3)
    cov = np.frombuffer(f.read(w * h), np.uint8).reshape(h, w) > 0; AO = np.frombuffer(f.read(w * h * 4), '<f4').reshape(h, w)
    add = sd * D + sb * B
    add = dilate(add, cov)
    ns, nb = '*lightmap%d_secondary' % k, '*lightmap%d_secondaryb' % k
    sw, sh = st[ns]; bw, bh = st[nb]; assert (bw, bh) == (w, h) and (sw, sh) == (w, 2 * h), (bw, bh, w, h, sw, sh)
    sec = dec565(img[ns]['body'], sw, sh); secb = decB(img[nb]['body'], bw, bh)
    top = sec[:h]
    Ltop = secb[..., 0:1] * colour(top)
    aof = np.where(cov, 1.0 - ao_s * (1.0 - np.clip(AO, 0, 1)), 1.0)      # contact shadow: scale the texel's light
    touch = (add.sum(-1) > 1e-4) | (aof < 0.999)
    new_top, b1 = encode_top((Ltop + add) * aof[..., None], top)
    top2 = np.where(touch[..., None], new_top, top); b1n = np.where(touch, b1, secb[..., 0])
    sec2 = sec.copy(); sec2[:h] = top2
    secb2 = secb.copy(); secb2[..., 0] = b1n; secb2[..., 1] = np.where(touch, secb[..., 1] * aof, secb[..., 1])
    # raw bytes: only touched texels change; others keep their original bytes
    rs = np.frombuffer(img[ns]['body'], '<u2').reshape(sh, sw).copy(); new565 = np.frombuffer(enc565(sec2), '<u2').reshape(sh, sw)
    m = np.zeros((sh, sw), bool); m[:h] = touch; rs[m] = new565[m]
    rb = np.frombuffer(img[nb]['body'], '<u2').reshape(bh, bw, 2).copy(); newB = np.frombuffer(encB(secb2), '<u2').reshape(bh, bw, 2)
    rb[touch] = newB[touch]
    for name, old, new in ((ns, img[ns]['body'], rs.tobytes()), (nb, img[nb]['body'], rb.tobytes())):
        at = stream.find(old); assert at >= 0 and stream.find(old, at + 1) < 0, name
        stream[at:at + len(old)] = new
    stats.append((k, int(touch.sum()), float(Ltop[touch].mean()), float(add[touch].mean())))
    if '--png' in sys.argv:
        from PIL import Image
        pf = sys.argv[sys.argv.index('--png') + 1]
        Lnew, _, _ = light(dec565(rs.tobytes(), sw, sh), decB(rb.tobytes(), bw, bh), w, h); Lold, _, _ = light(sec, secb, w, h)
        tm = lambda x: (np.clip(x / 4.0, 0, 1) ** (1 / 2.2) * 255).astype(np.uint8)
        Image.fromarray(np.concatenate([tm(Lold), tm(Lnew)], 1)).save('%s_L%d.png' % (pf, k))
print('touched texels / mean old top light / mean add per page:', stats)
open(out, 'wb').write(data[:12] + zlib.compress(bytes(stream), 6))
print('wrote', out, os.path.getsize(out), 'bytes (orig', len(data), ')')
