"""Zombie triangles per r_lodScaleSkinned value from BO1_HEAVYFRAME blocks (constant-value blocks only, e.g. bench_zlod_scan 1).
Usage: python3 zlod_tris.py <perf log> [-v]"""
import re,sys,collections
cur='?'; prev='?'; blocks=collections.defaultdict(list); b=None
zone=re.compile(r'zombie|honorguard',re.I)
for l in open(sys.argv[1],errors='replace'):
    m=re.search(r'"(r_lodScaleSkinned|bo1_minlod)" is: "(\d+)',l)
    if m: prev,cur=cur,m.group(1)[:5]+'='+m.group(2); continue
    m=re.search(r'BO1_HEAVYFRAME frame \d+: (\d+) draws \([^)]*\), (\d+) triangles',l)
    if m: b={'d':int(m.group(1)),'t':int(m.group(2)),'z':collections.Counter(),'zd':collections.Counter(),'zv':collections.Counter()}; blocks[prev].append(b); continue
    m=re.search(r'BO1_HEAVYFRAME\s+(\d+) draws\s+(\d+) tris\s+(\d+) verts (\S+)',l)
    if m and b is not None and zone.search(m.group(4)) and 'tank' not in m.group(4):
        b['z'][m.group(4)]+=int(m.group(2)); b['zd'][m.group(4)]+=int(m.group(1)); b['zv'][m.group(4)]+=int(m.group(3))
for k,bs in blocks.items():
    n=len(bs)
    if not n: continue
    T=sum(x['t'] for x in bs)/n; D=sum(x['d'] for x in bs)/n
    Z=sum(sum(x['z'].values()) for x in bs)/n; ZD=sum(sum(x['zd'].values()) for x in bs)/n; ZV=sum(sum(x['zv'].values()) for x in bs)/n
    print(f"{k:10s} n={n:2d} frame tris {T:7.0f} draws {D:4.0f} | zombie tris {Z:6.0f} verts {ZV:6.0f} draws {ZD:4.0f} ({100*Z/T:4.1f}% of tris)")
    if '-v' in sys.argv:
        c=collections.Counter(); cd=collections.Counter()
        for x in bs: c.update(x['z']); cd.update(x['zd'])
        for name,v in c.most_common(8): print('      %-45s %6.0f tris %4.1f draws  %5.0f tris/draw'%(name,v/n,cd[name]/n,v/max(cd[name],1)))
