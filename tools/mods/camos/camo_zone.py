"""camo_zone.py - build a tiny mod zone (mod.ff) that registers the weapon camo images the engine asks for.
Donor: stock materials of common_zombie.ff that hold an image inline; the image's name is replaced (any length).
    python -I camo_zone.py <common_zombie.ff> <its .zmap> <out.ff> <report>"""
import os, re, struct, sys, zlib
R = os.environ['BO1_REPO'] + '/converter'
sys.path.insert(0, R + '/tools'); sys.path.insert(0, R + '/zonereader')
import zone_repack as zrp
import zr_runtime, zr_load_gen  # noqa
FF, ZMAP, OUT, REPORT = sys.argv[1:5]
TN = "xmodelpieces physpreset physconstraints destructibledef xanim xmodel material techset image sound sound_patch clipmap clipmap_pvs comworld gameworld_sp gameworld_mp map_ents gfxworld lightdef ui_map font menulist menu localize weapon weapondef weapon_variant snddriver_globals fx impact_fx aitype mptype mpbody mphead character xmodelalias rawfile stringtable packindex xglobals ddl glasses emblemset".split()
SOLID = "dusty ice od desert_nevada desert_sahara jungle_erdl jungle_tiger urban_german urban_warsaw winter_siberia winter_yukon woodland woodland_flora".split()
TARGETS = ['solid_camo_' + n for n in SOLID] + ['camo_' + n for n in SOLID[3:]]
assets, inl = [], []
z = zr_runtime.Zone(open(FF, 'rb').read(), 'mod'); L = zr_runtime.Loader(z)
def cs(a):
    if not a or a >= 0xFFFFFFFE: return None
    m, o = z.region(a); e = m.find(b'\0', o); return m[o:e].decode('latin-1')
def hook(r, t, var):
    h = z.rd(var + 4, 'I'); na = z.rd(h + 4, 'I') if t == 23 else z.rd(h, 'I')
    assets.append((TN[t], cs(na), z.stream_offset_of(na)[0] if na else None))
orig = zr_load_gen.Load_GfxImage
def img(self, s):
    orig(self, s)
    v = self.g['varGfxImage']
    na = z.rd(v + 44, 'I')
    if na and na < 0xFFFFFFFE: inl.append((len(assets), cs(na), z.stream_offset_of(na)[0]))
zr_runtime.Loader.Load_GfxImage = img
L.load_zone(hook)
head, stream, trailer = zrp.read_ff(FF)
zone, events = zrp.read_zmap(ZMAP)
starts = [i for i, e in enumerate(events) if e[0] == zrp.ZM_ASSET]
assert len(starts) == len(assets)
count = len(assets)
cand = [(o, n, no) for (o, n, no) in inl if o < count and assets[o][0] == 'material']
sys.stderr.write('inline images %d in %d materials\n' % (len(cand), len({c[0] for c in cand})))
# one image per material, preferring short material records
seen, donors = set(), []
for o, n, no in cand:
    if o in seen or assets[o][1] == n or assets[o][2] == no: continue
    seen.add(o); donors.append((o, n, no))
only = [t for t in TARGETS if not os.environ.get('CAMO_ONLY') or t in os.environ['CAMO_ONLY'].split(',')]
assert len(donors) >= len(only)
tried = set()
list_read = next(e for e in events[:starts[0]] if e[0] == zrp.ZM_READ and e[5] == 8 * count)
list_inc = next(e for e in events[events.index(list_read) + 1:] if e[0] == zrp.ZM_INC)
def attempt(keep, pick=None, mats=None):
    drop_from = {starts[i] + 1: i for i in range(count) if i not in keep}
    new_list, pieces = bytearray(), []
    for i in range(count):
        if i in keep:
            pieces.append((8 * i, 8 * i + 8, len(new_list)))
            new_list += stream[list_read[4] + 8 * i:list_read[4] + 8 * i + 8]
    rp = zrp.Replay(stream, events, set())
    rp.drop_from = drop_from
    rp.read_replace[list_read[4]] = (bytes(new_list), pieces)
    for no, (old, new) in (pick or {}).items():
        assert stream[no:no + len(old) + 1] == old.encode() + b'\0', (old, stream[no:no + 30])
        rp.read_replace[no] = (new.encode() + b'\0', [(0, len(old) + 1, 0)])
    for k, (no, old) in enumerate((mats or {}).items()):
        assert stream[no:no + len(old) + 1] == old.encode() + b'\0', (old,)
        rp.read_replace[no] = (('~camo%d' % k).encode() + b'\0', [(0, len(old) + 1, 0)])
    return rp
def closure(keep, pick=None, mats=None):
    keep = set(keep)
    while True:
        rp = attempt(keep, pick, mats); rp.run()
        slots = set()
        for e in rp.errors:
            m = re.match(r'offset 0x([0-9a-f]+) \(block (\d) 0x([0-9a-f]+)\) points at no loaded data', e)
            if m and int(m.group(2)) == list_inc[1] and 0 <= int(m.group(3), 16) - list_inc[3] < 8 * count:
                slots.add((int(m.group(3), 16) - list_inc[3]) // 8)
        if slots - keep: keep |= slots; continue
        if rp.asset_unsafe - keep: keep |= rp.asset_unsafe; continue
        return keep, rp
# donors whose closure is only the material plus by-reference techsets (a ',name' techset is a reference to the
# game's own, not a copy of it: nothing of the stock game is replaced)
keep, pick, mats = set(), {}, {}
for t, in [(t,) for t in only]:
    for o, n, no in donors:
        if o in keep or o in tried: continue
        tried.add(o)
        k, _ = closure({o})
        if all(assets[i][0] == 'material' or (assets[i][0] == 'techset' and assets[i][1].startswith(',')) for i in k) and \
           sum(1 for i in k if assets[i][0] == 'material') == 1:
            keep |= k; pick[no] = (n, t); mats[assets[o][2]] = assets[o][1]
            break
    else:
        sys.exit('no clean donor for ' + t)
keep, rp = closure(keep, pick, mats)
for k, (no, old) in []: pass
rp.patches[36 + 8] = struct.pack('<i', len(keep))
if rp.errors: sys.exit('\n'.join(rp.errors[:20]))
new_stream, blocks, new_blocks = rp.build()
open(OUT, 'wb').write(head + zlib.compress(new_stream, 9) + trailer)
with open(REPORT, 'w') as f:
    f.write('assets %d -> %d, %d images renamed\nstream %d -> %d\nblocks %s -> %s\n' % (count, len(keep), len(pick), len(stream), len(new_stream), blocks, new_blocks))
    for no, (o, n) in pick.items(): f.write('  %s -> %s\n' % (o, n))
    for i in sorted(keep): f.write('  %s %s\n' % assets[i][:2])
print(open(REPORT).read()[:2500])
