#!/usr/bin/env python3
"""Effects share per culling-scan step (bench_plan cull with bench_cull_steps fxcat / fxlvl). Stdlib only.

For every step (the BO1_ABTEST commands in force) the mean per 5 s window of: effect job CPU per frame (BO1_JQTIME
fx_update + fx_update_remaining(_ppu) + fx_update_spot + fx_draw, ms/frame), FXSTAT effects seen / updated per frame,
and the heaviest-frame census (draws, unlit-family draws = effects, coronas, decals). Uses only windows wholly inside a
view when --marks games_mp.log is given (cull_scan.py's view markers). In Vita3K the job times are emulated ARM time:
read them as shares, not as Vita milliseconds.

Usage: fx_scan.py <perf log> [--marks games_mp.log]
"""
import json, re, sys, collections, os
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..'))
FXJOBS = ('fx_update', 'fx_update_remaining', 'fx_update_remaining_ppu', 'fx_update_spot', 'fx_draw')


def main():
    path = sys.argv[1]
    marks = sys.argv[sys.argv.index('--marks') + 1] if '--marks' in sys.argv else None
    views = []
    if marks:
        cur = None
        for l in open(marks, encoding='latin1'):
            m = re.search(r'BO1_BENCH (\d+) cull (view|viewend) (\d+) (\d+)', l)
            if m:
                t = int(m[1])
                if m[2] == 'view':
                    cur = t
                elif cur is not None:
                    views.append((cur, t)); cur = None
    cmd = None
    rows = collections.OrderedDict()
    win = {}
    census = None
    for l in open(path, encoding='latin1'):
        i = l.find('BO1_')
        if i < 0:
            continue
        s = l[i:].strip()
        if s.startswith('BO1_ABTEST'):
            cmd = json.loads(s[s.index('{'):]).get('commands', '')
        elif s.startswith('BO1_HEAVYFRAME frame'):
            m = re.search(r'(\d+) draws .*?, (\d+) triangles', s)
            census = {'draws': int(m[1]), 'tris': int(m[2])}
        elif s.startswith('BO1_HEAVYFRAME by family') and census is not None:
            m = re.search(r'unlit \[(\d+),', s); census['unlit'] = int(m[1])
        elif s.startswith('BO1_JQTIME') or s.startswith('BO1_FXSTAT') or s.startswith('BO1_FRAMEPERF'):
            d = json.loads(s[s.index('{'):])
            lt = d['level_time']
            w = win.setdefault(lt, {'cmd': cmd})
            if s.startswith('BO1_JQTIME'):
                j = d['jobs']; f = max(d['frames'], 1)
                w['fx_ms'] = sum(j.get(k, [0])[0] for k in FXJOBS) / f
                w['draw_ms'] = j.get('fx_draw', [0])[0] / f
                w['all_ms'] = sum(v[0] for v in j.values()) / f
            elif s.startswith('BO1_FXSTAT'):
                f = max(d['frames'], 1)
                w['seen'] = d['seen'] / f; w['updated'] = d['updated'] / f
            else:
                if census:
                    w.update(census)
                census = None
    for lt, w in sorted(win.items()):
        if w['cmd'] is None:
            continue
        if views and not any(a <= lt - 5000 and lt <= b for a, b in views):
            continue
        key = re.sub(r';base\d+$', '', w['cmd'].split('|')[0])
        key = key.split(';')[0] if not key.startswith('r_zfar;') else 'base'
        rows.setdefault(key, []).append(w)
    base = None
    print('%-22s %4s %7s %7s %7s %7s %8s %8s %8s' % ('step', 'win', 'draws', 'unlit', 'fx_ms', 'fxdraw', 'seen/f', 'upd/f', 'jobs_ms'))
    for k, ws in rows.items():
        def mean(f):
            v = [w[f] for w in ws if f in w]
            return sum(v) / len(v) if v else float('nan')
        r = [mean(f) for f in ('draws', 'unlit', 'fx_ms', 'draw_ms', 'seen', 'updated', 'all_ms')]
        if k == 'base' and base is None:
            base = r
        rel = ('  draws %+.0f%%  fx_ms %+.0f%%' % (100 * (r[0] / base[0] - 1), 100 * (r[2] / base[2] - 1))) if base else ''
        print('%-22s %4d %7.0f %7.0f %7.2f %7.2f %8.0f %8.0f %8.2f' % ((k, len(ws)) + tuple(r)) + rel)


if __name__ == '__main__':
    main()
