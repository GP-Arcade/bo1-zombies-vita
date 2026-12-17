"""Dump a converted zone's world (surfaces with material name and lightmap index, compact vertices, indices) to a pickle
for world_stats.py / vc_stats.py (lighting investigation 2026-12-09, perf/LIGHTING.md). Research tool, stdlib + the
converter's zone reader. Usage: world_dump.py <converted zone .ff> <out.pkl>
GfxSurface (80 B): firstVertex +28, vertexCount u16 +32, triCount u16 +34, baseIndex +36, Material* +48, lightmap +52.
Compact world vertex (36 B): xyz +0, color +12, texCoord +16, lmapCoord +24, normal +32."""
import os, sys, struct, collections, pickle
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..', '..', 'converter', 'zonereader'))
import zr_runtime, zr_load_gen  # noqa
L = zr_runtime.Loader
cap = {}
o1 = L.Load_GfxSurfaceArray
def h1(self, at, count):
    o1(self, at, count); cap.setdefault('surf', []).append((self.g['varGfxSurface'] - 80*(count-1) if count else 0, count))
L.Load_GfxSurfaceArray = h1
o2 = L.Load_GfxWorldDraw
def h2(self, at):
    o2(self, at); d = self.g['varGfxWorldDraw']; z = self.z
    cap['draw'] = (z.rd(d + 156, 'I'), z.rd(d + 184, 'i'), z.rd(d + 188, 'I'), z.rd(d + 12, 'i'))
    m, off = z.region(z.rd(d + 188, 'I')); cap['idx'] = bytes(m[off:off + 2 * z.rd(d + 184, 'i')])
L.Load_GfxWorldDraw = h2
o3 = L.Load_GfxWorldVertexData
def h3(self, at):
    o3(self, at); cap['vtx'] = self.z.rd(self.g['varGfxWorldVertexData'], 'I'); cap['compact'] = self.g['g_bo1WorldVertsCompact']
L.Load_GfxWorldVertexData = h3
ff = sys.argv[1]
z = zr_runtime.Zone(open(ff, 'rb').read(), os.path.basename(ff))
ld = L(z); ld.load_zone()
print({k: v for k, v in cap.items() if k != 'idx'})
nverts, nidx, idxp, nlm = cap['draw']
print('verts', nverts, 'indices', nidx, 'lightmaps', nlm)
def blob(addr, n):
    m, off = z.region(addr); return bytes(m[off:off + n])
saddr, scount = cap['surf'][-1]
surfs = blob(saddr, 80 * scount)
verts = blob(cap['vtx'], 36 * nverts)
idx = cap['idx']
def cstr(a):
    try:
        m, off = z.region(a); e = m.index(0, off); return m[off:e].decode('latin1')
    except Exception: return '?'
mats = {}
out = []
for i in range(scount):
    s = surfs[i*80:(i+1)*80]
    mp = struct.unpack_from('<I', s, 48)[0]
    if mp not in mats:
        mats[mp] = cstr(z.rd(mp, 'I')) if mp else None
    out.append((s, mats[mp]))
pickle.dump({'surfs': out, 'verts': verts, 'idx': idx, 'nverts': nverts}, open(sys.argv[2], 'wb'))
for s, m in out[:6]:
    print(m, s.hex())
