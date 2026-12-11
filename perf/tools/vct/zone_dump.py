"""Dump a converted zone's lightmaps, primary lights and sun for the VCT experiment (research tool).
Usage: zone_dump.py <converted zone .ff> <out.pkl>
Lightmap images (GfxImage 52 B: width +20, height +22, name +44) and their pixel bytes, ComPrimaryLight (220 B each)."""
import os, sys, struct, pickle
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..', '..', 'converter', 'zonereader'))
import zr_runtime, zr_load_gen  # noqa
L = zr_runtime.Loader
cap = {'img': [], 'lights': None}
cur = {}
o = L.Load_GfxImage
def h(self, at):
    o(self, at); z = self.z; a = self.g['varGfxImage']
    cur['a'] = a
    cur['w'], cur['h'] = z.rd(a + 20, 'H'), z.rd(a + 22, 'H')
    try:
        p = z.rd(a + 44, 'I'); mm, oo = z.region(p); nm = bytes(mm[oo:mm.index(0, oo)]).decode('latin1')
    except Exception: nm = '?'
    cap.setdefault('structs', []).append((nm, cur['w'], cur['h']))
L.Load_GfxImage = h
o2 = L.Load_GfxImageLoadDef
def h2(self, at):
    z = self.z; start = z.pos
    o2(self, at)
    d = self.g['varGfxImageLoadDef']
    n = z.rd(d + 8, 'i'); fmt = z.rd(d + 4, 'I') if False else None
    m, off = z.region(d)
    hdr = bytes(m[off:off + 12]); body = bytes(m[off + 12:off + 12 + n])
    a = cur.get('a'); name = '?'
    if a:
        try:
            p = z.rd(a + 44, 'I'); mm, oo = z.region(p); name = bytes(mm[oo:mm.index(0, oo)]).decode('latin1')
        except Exception: pass
    cap['img'].append(dict(name=name, w=cur.get('w'), h=cur.get('h'), hdr=hdr, n=n, body=body))
L.Load_GfxImageLoadDef = h2
o3 = L.Load_ComPrimaryLightArray
def h3(self, at, count):
    o3(self, at, count); z = self.z
    base = self.g['varComPrimaryLight'] - 220 * (count - 1) if count else 0
    m, off = z.region(self.g['varComPrimaryLight']) if count else (None, 0)
    cap['lights'] = (count, [bytes(m[off - 220 * (count - 1) + 220 * i: off - 220 * (count - 1) + 220 * (i + 1)]) for i in range(count)] if count else [])
L.Load_ComPrimaryLightArray = h3
ff = sys.argv[1]
z = zr_runtime.Zone(open(ff, 'rb').read(), os.path.basename(ff))
L(z).load_zone()
pickle.dump({'img': cap['img'], 'lights': cap['lights'], 'structs': cap['structs']}, open(sys.argv[2], 'wb'))
for i in cap['img']:
    if 'lightmap' in i['name']: print(i['name'], i['w'], i['h'], i['n'], i['hdr'].hex())
print([x for x in cap['structs'] if 'lightmap' in x[0]]); print('lights', cap['lights'][0])
