"""Fit research tool (perf/BAKED_LIGHT.md): which terms of the HD MODE world shader explain the light HD MODE adds on screen?
Inputs: the 36 picked Vita3K screenshots in default mode (A) and HD MODE (B), the id buffers of the same cameras
(render_ids), the VCT bake's per-texel direct term D = 2 x mask x colour x spot cone, the default lightmap light.
In the squared domain  B^2 - A^2 = c^2 x (HD's added light)  and  A^2 = c^2 x light, so
  added light (observed) = (B^2 - A^2) x light / A^2        (the albedo c cancels).
Usage: fit_direct.py <scene.bin> <zone.pkl> <vct_out.bin> <A dir> <B dir> <views.txt> [hfov] [eye]"""
import sys, pickle, struct
import numpy as np
from PIL import Image
sys.path.insert(0, __file__.rsplit('/', 1)[0])
from idbuf import *
sys.path.insert(0, '/home/user/bo1-zombies-vita/perf/tools/vct')
from lm_codec import *

def lights_from_zone(zone):
    n, ls = zone['lights']
    out = []
    for b in ls:
        out.append(dict(type=b[0], col=np.array(struct.unpack_from('<3f', b, 8)), dir=np.array(struct.unpack_from('<3f', b, 20)),
                        org=np.array(struct.unpack_from('<3f', b, 32)), radius=struct.unpack_from('<f', b, 44)[0],
                        cosout=struct.unpack_from('<f', b, 48)[0], cosin=struct.unpack_from('<f', b, 52)[0]))
    return out

def lightmap_light(zone):
    img = {i['name']: i for i in zone['img']}; st = {n: (w, h) for n, w, h in zone['structs']}
    L = []
    for k in range(2):
        ns, nb = '*lightmap%d_secondary' % k, '*lightmap%d_secondaryb' % k
        sw, sh = st[ns]; bw, bh = st[nb]
        L.append(light(dec565(img[ns]['body'], sw, sh), decB(img[nb]['body'], bw, bh), bw, bh)[0])
    return L

def load_views(scene, zonepk, vct, Adir, Bdir, views_txt, hfov=90.0, eye=60.0, W=960, H=544, only=None):
    zone = pickle.load(open(zonepk, 'rb')); lights = lights_from_zone(zone); LM = lightmap_light(zone); pages = load_pages(vct)
    cams = cameras(views_txt, eye)
    if only: cams = [c for c in cams if c[0] in only]
    r = render('/tmp/vct/render_ids', scene, cams, W, H, hfov, '/tmp/vct/ids_fit.bin')
    views = []
    for i, c in enumerate(cams):
        n = c[0]; ids = r[i]
        a = np.asarray(Image.open('%s/v%02d.png' % (Adir, n)).convert('RGB')).astype(np.float32) / 255
        b = np.asarray(Image.open('%s/v%02d.png' % (Bdir, n)).convert('RGB')).astype(np.float32) / 255
        ok = (ids['page'] >= 0) & (a.max(-1) < 0.96) & (b.max(-1) < 0.96) & (a.min(-1) > 0.0)
        ok[:26, :90] = False; ok[360:, 330:900] = False; ok[470:, 840:] = False
        L0 = np.zeros((H, W, 3), np.float32); Dp = np.zeros((H, W, 3), np.float32)
        for k in range(2):
            m = ids['page'] == k
            if m.any():
                L0[m] = sample(LM[k], ids['u'][m][None], ids['v'][m][None])[0]
                Dp[m] = sample(pages[k][0], ids['u'][m][None], ids['v'][m][None])[0]
        views.append(dict(n=n, cam=c, ids=ids, a=a, b=b, ok=ok, L0=L0, Dp=Dp))
    return views, lights

def grid_term(ids, lights, kinds=(2, 3), spot_cone=False):
    """sum over lights of colour x (1 - d^2/r^2)^+ x (N.L)^+ (the shader's grid-light term, all lights in range)"""
    H, W = ids.shape
    P = np.stack([ids['x'], ids['y'], ids['z']], -1); N = np.stack([ids['nx'], ids['ny'], ids['nz']], -1)
    N = N / np.maximum(np.linalg.norm(N, axis=-1, keepdims=True), 1e-6)
    out = np.zeros((H, W, 3), np.float32)
    for i, l in enumerate(lights):
        if l['type'] not in kinds or l['radius'] <= 0 or l['col'].sum() <= 0: continue
        d = l['org'] - P; d2 = (d * d).sum(-1); dl = np.sqrt(np.maximum(d2, 1e-6))
        w = np.clip(1 - d2 / (l['radius'] ** 2), 0, 1) * np.clip((d * N).sum(-1) / dl, 0, 1)
        if spot_cone and l['type'] == 2:
            cs = -(d * l['dir']).sum(-1) / dl; lo, hi = min(l['cosout'], l['cosin']), max(l['cosout'], l['cosin'])
            w = w * np.clip((cs - lo) / max(hi - lo, 1e-6), 0, 1)
        out += w[..., None] * l['col'].astype(np.float32)
    return out

if __name__ == '__main__':
    scene, zonepk, vct, Adir, Bdir, vt = sys.argv[1:7]
    hfov = float(sys.argv[7]) if len(sys.argv) > 7 else 90.0; eye = float(sys.argv[8]) if len(sys.argv) > 8 else 60.0
    views, lights = load_views(scene, zonepk, vct, Adir, Bdir, vt, hfov, eye)
    X = []; Y = []
    for v in views:
        a, b, L0, ok = v['a'], v['b'], v['L0'], v['ok']
        sel = ok & (a.mean(-1) > 0.06) & (L0.mean(-1) > 0.02)
        obs = ((b * b - a * a) * L0 / np.maximum(a * a, 1e-4)).mean(-1)
        t1 = v['Dp'].mean(-1)
        t2 = grid_term(v['ids'], lights, (3,)).mean(-1)
        t3 = grid_term(v['ids'], lights, (2,), True).mean(-1)
        X.append(np.stack([t1[sel], t2[sel], t3[sel]], -1)); Y.append(obs[sel])
        print('view %2d: %6d px  obs mean %.3f  primary %.3f  omni %.3f  spot-grid %.3f' % (v['n'], sel.sum(), obs[sel].mean(), t1[sel].mean(), t2[sel].mean(), t3[sel].mean()))
    X = np.concatenate(X); Y = np.concatenate(Y)
    from numpy.linalg import lstsq
    for name, cols in (('primary', [0]), ('omni', [1]), ('primary+omni', [0, 1]), ('all three', [0, 1, 2])):
        coef, *_ = lstsq(X[:, cols], Y, rcond=None); pr = X[:, cols] @ coef
        r2 = 1 - ((Y - pr) ** 2).sum() / ((Y - Y.mean()) ** 2).sum()
        print('%-14s coef %s  R2 %.3f' % (name, np.round(coef, 3), r2))
