"""T6 feasibility counts for material albedo, vertex colours, static models and extra lights (read only).
Usage: t6_feasibility.py <zone.ff> <world.pkl>"""
import os, sys, struct, pickle, collections
import numpy as np
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..', '..', '..', 'converter', 'zonereader'))
import zr_runtime, zr_load_gen  # noqa
L = zr_runtime.Loader; cnt = {}
def wrap(name, key):
    o = getattr(L, name)
    def h(self, at, count=None, *a):
        r = o(self, at, count, *a) if count is not None else o(self, at)
        if count is not None: cnt[key] = cnt.get(key, 0) + count
        return r
    setattr(L, name, h)
wrap('Load_GfxStaticModelDrawInstArray', 'static model draw instances'); wrap('Load_GfxStaticModelInstArray', 'static model insts')
wrap('Load_ComPrimaryLightArray', 'primary lights (com world)'); wrap('Load_GfxLightRegionArray', 'light regions')
names = collections.Counter(); sizes = collections.Counter()
o = L.Load_GfxImageLoadDef
imgs = []
def h2(self, at):
    o(self, at); d = self.g['varGfxImageLoadDef']; imgs.append(self.z.rd(d + 8, 'i'))
L.Load_GfxImageLoadDef = h2
z = zr_runtime.Zone(open(sys.argv[1], 'rb').read(), 'z'); L(z).load_zone()
print(cnt); print('inline image pixel blobs:', len(imgs), 'total %.1f MB' % (sum(imgs) / 1048576.0))
w = pickle.load(open(sys.argv[2], 'rb')); vb = np.frombuffer(w['verts'], np.uint8).reshape(-1, 36)
col = vb[:, 12:16]; nonwhite = (col[:, :3] < 250).any(1)
print('world vertices', len(vb), 'with non-white vertex colour: %.1f%%' % (100 * nonwhite.mean()), '| mean rgb of those', col[nonwhite, :3].mean(0).round(0) if nonwhite.any() else None)
mats = collections.Counter(m for s, m in w['surfs'] if m); print('materials', len(mats), 'e.g.', list(mats)[:3])
