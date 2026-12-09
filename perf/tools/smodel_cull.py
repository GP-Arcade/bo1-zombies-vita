#!/usr/bin/env python3
"""Static-model draw distance per map (experimental): shortens the cull distance of a map's small clutter props in a
CONVERTED zone (.ff), nothing else. Python 3, stdlib + the converter's zone reader (converter/zonereader).

Every placed static model of a map has its own cull distance in the zone (GfxStaticModelDrawInst.cullDist, the first
float of each 76-byte entry; set by the map's designers, e.g. 600 for a ground vine patch, 12000 for some grass cards).
The engine skips a static model further than that. This tool finds the array with the zone reader (the engine's own
Load_ functions), and for models whose name marks them as clutter (ground foliage, grass, rubble, debris, small rocks,
bolts, spikes, pipe couplings, hoses) sets cullDist = min(cullDist, max(floor, cullDist * scale, cap-limited)):
  --scale 0.6 --cap 1800 --floor 500 (moderate), --scale 0.45 --cap 1200 --floor 400 (aggressive).
Walls, temple blocks, columns, cliffs, trees, statues, lights, boards, tracks and everything not matched keep theirs.
Writes a new .ff (same 12-byte header, zlib level 9) and a report; --list prints every model with counts and distances.

--detail-cap D: also limit detail props (pipe runs, clamps, ducts, boxes, barrels) to D units (0 = untouched).
Usage: smodel_cull.py <in.ff> <out.ff> [--scale S] [--cap C] [--floor F] [--detail-cap D] [--report out.txt]
       smodel_cull.py <in.ff> --list
"""
import argparse, collections, os, struct, sys, zlib

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, '..', '..', 'converter', 'zonereader'))

CLUTTER = ('grass', 'brush', 'shrub', 'plants_pond', 'fern', 'bush', 'vine_patch', 'rubble', 'small_rocks', 'debris',
           'metal_bolt', 'metal_spike', 'coupling', 'hose', 'pebble', 'leaves', 'ivy', 'weed', 'trash', 'litter',
           'rock_medium', 'rock_small', 'detail_cylinder')
# detail props: pipe runs, clamps, brackets, ducts, cables, boxes, barrels - kept, but --detail-cap limits how far
# (Ascension: pipe pieces 128-256 units long carry 10000-21000 unit cull distances)
DETAIL = ('pipes_modular', 'electrical_pipes', 'airduct', 'clamp', 'bracket', 'cable', 'electric_boxes', 'barrel',
          'cinder_block', 'angle_plate', 'wall_fan')
NEVER = ('temple_block', 'wall', 'column', 'cliff', 'tree', 'statue', 'light', 'board', 'track', 'moss_large', 'pillar',
         'door', 'stair', 'bridge', 'roof', 'gate', 'barrier', 'perk', 'machine', 'zipline', 'box')


def is_clutter(name):
    n = name.lower()
    if any(t in n for t in NEVER):
        return False
    return any(t in n for t in CLUTTER)


def is_detail(name):
    n = name.lower()
    return not is_clutter(name) and any(t in n for t in DETAIL)


def read(ff):
    import zr_runtime, zr_load_gen  # noqa: F401
    found = []
    orig = zr_runtime.Loader.Load_GfxStaticModelDrawInstArray

    def hook(self, at, count):
        found.append((self.g['varGfxStaticModelDrawInst'], count, self.z.pos))
        return orig(self, at, count)
    zr_runtime.Loader.Load_GfxStaticModelDrawInstArray = hook
    data = open(ff, 'rb').read()
    z = zr_runtime.Zone(data, os.path.basename(ff))
    zr_runtime.Loader(z).load_zone()
    assert len(found) == 1, found
    addr, count, pos = found[0]
    names = []
    for i in range(count):
        b = addr + 76 * i
        mp = z.rd(b + 56, 'I')
        np_ = z.rd(mp, 'I')
        m, o = z.region(np_)
        names.append(m[o:m.index(b'\0', o)].decode('latin-1'))
    return data, pos, names


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('inp'); ap.add_argument('out', nargs='?')
    ap.add_argument('--scale', type=float, default=0.6); ap.add_argument('--cap', type=float, default=1800)
    ap.add_argument('--floor', type=float, default=500); ap.add_argument('--report'); ap.add_argument('--detail-cap', type=float, default=0); ap.add_argument('--list', action='store_true')
    a = ap.parse_args()
    data, pos, names = read(a.inp)
    o = zlib.decompressobj(); raw = bytearray(o.decompress(data[12:])); tail = o.unused_data
    count = len(names)
    lines = []
    per = collections.defaultdict(lambda: [0, 0, 0.0, 0.0])
    changed = 0
    for i, n in enumerate(names):
        off = pos + 76 * i
        d = struct.unpack_from('<f', raw, off)[0]
        new = d
        if is_clutter(n):
            new = min(d, max(a.floor, min(d * a.scale, a.cap)))
        elif a.detail_cap and is_detail(n):
            new = min(d, a.detail_cap)
        p = per[n]; p[0] += 1; p[2] += d; p[3] += new
        if new < d:
            p[1] += 1; changed += 1
            struct.pack_into('<f', raw, off, new)
    for n, (k, c, d, nd) in sorted(per.items(), key=lambda kv: -kv[1][0]):
        lines.append('%5d %5d %8.0f -> %8.0f  %s%s' % (k, c, d / k, nd / k, n, '  (clutter)' if is_clutter(n) else ('  (detail)' if is_detail(n) else '')))
    head = '%s: %d static models, %d distinct; %d shortened (clutter: scale %.2f cap %.0f floor %.0f; detail cap %.0f)' % (
        os.path.basename(a.inp), count, len(per), changed, a.scale, a.cap, a.floor, a.detail_cap)
    if a.list or not a.out:
        print(head); print('count changed  mean cull -> new  model'); print('\n'.join(lines)); return
    out = data[:12] + zlib.compress(bytes(raw), 9) + tail
    open(a.out, 'wb').write(out)
    check = zlib.decompressobj().decompress(out[12:])
    assert len(check) == len(raw)
    if a.report:
        open(a.report, 'w').write(head + '\ncount changed  mean cull -> new  model\n' + '\n'.join(lines) + '\n')
    print(head); print('wrote', a.out, len(out), 'bytes')


if __name__ == '__main__':
    main()
