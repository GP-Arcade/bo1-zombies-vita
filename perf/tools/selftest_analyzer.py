#!/usr/bin/env python3
"""Self-test of analyze_perf.py on a SYNTHETIC log built from the eboot's own printf formats (no device data).
Usage: python3 selftest_analyzer.py <eboot.bin> <outdir>   - checks that every format the analyzer reads parses."""
import os, random, re, struct, subprocess, sys, zlib
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from make_bench_vpk import unpack
eb, out = sys.argv[1], sys.argv[2]
t = bytes(unpack(open(eb, 'rb').read())[2][0])
def fmt(prefix):
    i = t.index(prefix.encode()); return t[i:t.index(b'\0', i)].decode()
def fill(f, rnd):
    def rep(m):
        c = m.group(0)
        if c.endswith('s'): return 'x'
        if c.endswith('f') or c.endswith('g'): return c.replace('l', '') % rnd()
        return '%d' % int(rnd())
    return re.sub(r'%[-0-9.]*(?:ll|l)?[dufgsx]', rep, f.replace('%%', '%%'))
F = {k: fmt(k) for k in ('BO1_FRAMEPERF {', 'BO1_GPUTIME {', 'BO1_CLIENTPERF {', 'BO1_THREADCPU {', 'BO1_SOUNDMIX {')}
random.seed(1)
lines = ['[   0.211] bo1zombies: clocks: cpu 444 MHz, bus 222 MHz, gpu 222 -> 222 MHz, gpu crossbar 166 -> 166 MHz',
         '[   0.254] bo1zombies: 315 MB free user memory before the zone pool']
for lt in range(5000, 30000 + 3 * 240000 + 20000, 5000):
    ts = '[%8.3f] ' % (lt / 1000 + 20)
    for k, f in F.items():
        if 'THREADCPU' in k:
            f = f.replace('{%s}', '{"main":%u}')
        s = fill(f, lambda: random.uniform(1, 40))
        s = re.sub(r'"level_time":\d+', '"level_time":%d' % lt, s)
        s = s.replace('"first":[', '"first":[').replace('[%s]', '[]')
        lines.append(ts + s)
    ph = (lt // 5000) % 2
    lines.append('BO1_ABTEST {"level_time":%d,"next_phase":%d,"commands":"%s"}' % (lt, ph, 'r_vita_fastlmap %d' % ph))
os.makedirs(out, exist_ok=True)
open(os.path.join(out, 'synthetic_bo1_perf.log'), 'w').write('\n'.join(lines) + '\n')
r = subprocess.run([sys.executable, os.path.join(os.path.dirname(__file__), 'analyze_perf.py'),
                    os.path.join(out, 'synthetic_bo1_perf.log'), '--out', os.path.join(out, 'analysis')],
                   capture_output=True, text=True)
print(r.stdout[-2500:], r.stderr[-2000:])
import json
m = json.load(open(os.path.join(out, 'analysis', 'metadata.json')))
assert m['json_errors'] == 0, m
for k in ('BO1_FRAMEPERF', 'BO1_GPUTIME', 'BO1_CLIENTPERF', 'BO1_THREADCPU', 'BO1_SOUNDMIX'):
    assert m['event_counts'].get(k, 0) > 100, (k, m['event_counts'])
assert m['abtest_switches'] > 100
md = open(os.path.join(out, 'analysis', 'summary.md')).read()
assert '| ab A | idle |' in md and '| ab B | horde |' in md, 'A/B groups missing'
print('SELFTEST PASS', m['event_counts'])
