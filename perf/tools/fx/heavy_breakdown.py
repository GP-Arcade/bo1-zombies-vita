#!/usr/bin/env python3
"""Draw breakdown of the heaviest frame(s) of a BENCH perf log (BO1_HEAVYFRAME census lines). Stdlib only.

Groups the per-material census lines of the N heaviest frames by kind: world (wc/ materials: map geometry),
model (mc/: static and dynamic models), decal (wc/ or mc/ names with _decal/_blend/dec_), effect (no prefix: particle
and sprite materials such as $additive, light_corona, gfx_*), and prints the mean draws per frame per kind and the
top materials. Usage: heavy_breakdown.py <perf log> [N heaviest frames, default 5]
"""
import re, sys, collections

path = sys.argv[1]; N = int(sys.argv[2]) if len(sys.argv) > 2 else 5
frames = []
cur = None
for l in open(path, encoding='latin1'):
    i = l.find('BO1_HEAVYFRAME')
    if i < 0:
        continue
    s = l[i:].rstrip()
    m = re.match(r'BO1_HEAVYFRAME frame \d+: (\d+) draws .*?, (\d+) triangles', s)
    if m:
        cur = {'draws': int(m[1]), 'tris': int(m[2]), 'mats': []}; frames.append(cur); continue
    m = re.match(r'BO1_HEAVYFRAME\s+(\d+) draws\s+(\d+) tris\s+\d+ verts (\S+) \((\S+)\)', s)
    if m and cur is not None:
        cur['mats'].append((int(m[1]), int(m[2]), m[3], m[4]))


def kind(name):
    n = name.lower()
    if any(t in n for t in ('decal', '_blend', '/dec_', 'dec_', 'blood')):
        return 'decal'
    if n.startswith('wc/'):
        return 'world'
    if n.startswith('mc/'):
        return 'model'
    return 'effect/sprite'


top = sorted(frames, key=lambda f: -f['draws'])[:N]
print('heaviest %d frames: draws %s' % (len(top), [f['draws'] for f in top]))
listed = sum(sum(d for d, _, _, _ in f['mats']) for f in top) / max(len(top), 1)
print('mean draws %.0f, listed in the census %.0f' % (sum(f['draws'] for f in top) / len(top), listed))
agg = collections.Counter(); tri = collections.Counter(); mat = collections.Counter()
for f in top:
    for d, t, n, tech in f['mats']:
        agg[kind(n)] += d; tri[kind(n)] += t; mat[n] += d
for k, v in agg.most_common():
    print('  %-14s %6.1f draws/frame %8.0f tris' % (k, v / len(top), tri[k] / len(top)))
print('top materials (draws/frame):')
for n, v in mat.most_common(25):
    print('  %6.1f %s' % (v / len(top), n))
