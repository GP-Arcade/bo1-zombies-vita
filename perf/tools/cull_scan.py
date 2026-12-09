#!/usr/bin/env python3
"""Culling scan analyzer (bench_plan cull, 2026-12-09). Stdlib only.

Reads a BENCH perf log (or the game's console text) and keys every 5 s window to the culling-scan step in force
(the BO1_ABTEST commands the bench mod sets), then reports per step the heaviest-frame census (draws, triangles,
draws by family), batches and merged world draws per frame, and visible cells per portal walk, against the base step.
Counts are what culling decides on the CPU, so a Vita3K run gives the same counts as a Vita for the same view;
frame times from Vita3K mean nothing and are not used.

Usage: cull_scan.py <perf log> [--marks games_mp.log] [--csv out.csv] [--views] [--all-windows]
"""
import json, re, sys, statistics as st

FAMS = ('none', 'unlit', 'untextured', 'lmap', 'probe')


def parse(path):
    lines = open(path, encoding='latin1').read().splitlines()
    frames, census, other = [], [], []
    cur_cmd = None
    for n, l in enumerate(lines):
        i = l.find('BO1_')
        if i < 0:
            continue
        s = l[i:]
        if s.startswith('BO1_ABTEST'):
            cur_cmd = json.loads(s[s.index('{'):]).get('commands', '')
        elif s.startswith('BO1_FRAMEPERF'):
            d = json.loads(s[s.index('{'):])
            frames.append({'line': n, 'lt': d['level_time'], 'frames': d['frames'], 'cmd': cur_cmd})
        elif s.startswith('BO1_HEAVYFRAME frame'):
            m = re.search(r'(\d+) draws \((\d+) under 64 triangles\), (\d+) triangles, (\d+) materials', s)
            census.append({'line': n, 'draws': int(m[1]), 'small': int(m[2]), 'tris': int(m[3]), 'mats': int(m[4])})
        elif s.startswith('BO1_HEAVYFRAME by family') and census:
            for f in FAMS:
                m = re.search(f + r' \[(\d+),(\d+),(\d+)\]', s)
                census[-1]['d_' + f] = int(m[1]); census[-1]['t_' + f] = int(m[2])
        elif s.startswith('BO1_WORLDMERGE'):
            m = re.search(r'lists (\d+), surfaces (\d+), draws (\d+)', s)
            other.append({'line': n, 'wm_surf': int(m[2]), 'wm_draws': int(m[3])})
        elif s.startswith('BO1_RBDRAW'):
            m = re.search(r'material batch (\d+)', s)
            other.append({'line': n, 'batches': int(m[1])})
        elif s.startswith('BO1_NATIVE ') and '(5 s, r_vita_native' in s:
            m = re.match(r'BO1_NATIVE (\w+) \(5 s.*?lists drawn \d+ \((\d+) draws', s)
            if m:
                other.append({'line': n, 'nat_' + m[1]: int(m[2])})
        elif s.startswith('BO1_DPVS'):
            m = re.search(r'([\d.]+) visible cells a walk', s)
            other.append({'line': n, 'cells': float(m[1])})
    # render-thread lines can print after their window's FRAMEPERF at low frame rates: nearest FRAMEPERF by line
    fl = [f['line'] for f in frames]
    def nearest(line):
        best = min(range(len(fl)), key=lambda k: abs(fl[k] - line))
        return frames[best]
    for c in census:
        nearest(c['line']).setdefault('census', c)
    for o in other:
        f = nearest(o['line'])
        for k, v in o.items():
            if k != 'line':
                f.setdefault(k, v)
    return frames


def view_windows(frames, marks_path):
    """With the games_mp.log markers: label every window that lies wholly inside one view of one step."""
    ev = []
    for l in open(marks_path, encoding='latin1'):
        m = re.search(r'BO1_BENCH (\d+) (.*)', l)
        if m:
            ev.append((int(m[1]), m[2].strip()))
    starts = [k for k, e in enumerate(ev) if e[1].startswith('start t0')]
    if starts:
        ev = ev[starts[-1]:]
    steps, views = {}, []
    for t, msg in ev:
        p = msg.split()
        if msg.startswith('cull step '):
            steps[int(p[2])] = ' '.join(p[3:])
        elif msg.startswith('cull view '):
            views.append([int(p[2]), int(p[3]), t, None])
        elif msg.startswith('cull viewend '):
            views[-1][3] = t
    out = {}
    prev = None
    for f in frames:
        if prev is not None:
            a, b = prev, f['lt']
            for st_i, v, t0, t1 in views:
                if t1 is not None and a >= t0 + 200 and b <= t1:
                    f['view'] = v
                    out.setdefault((st_i, steps.get(st_i, '?')), []).append(f)
                    break
        prev = f['lt']
    return out


def label(cmd):
    if cmd is None:
        return None
    if cmd.startswith('restore;'):
        return 'restore'
    parts = [p for p in cmd.split(';') if ' ' in p and not p.startswith('set bench_ph')]
    if not parts:
        m = re.search(r'base(\d+)', cmd)
        return 'base' + (m.group(1) if m else '')
    return ', '.join(parts)


def main():
    frames = parse(sys.argv[1])
    steps, order = {}, []
    if '--marks' in sys.argv:
        vw = view_windows(frames, sys.argv[sys.argv.index('--marks') + 1])
        for key in sorted(vw):
            lab = '%s%s' % (key[1], key[0] if key[1] == 'base' else '')
            # one window per view: the heaviest-frame census of the first whole window of each view
            seen, ws = set(), []
            for f in vw[key]:
                if f['view'] not in seen and 'census' in f:
                    seen.add(f['view']); ws.append(f)
            steps[lab] = ws; order.append(lab)
        frames = []
    for f in frames:
        lab = label(f['cmd'])
        if lab is None or lab == 'restore' or 'census' not in f:
            continue
        if lab not in steps:
            steps[lab] = []; order.append(lab)
        steps[lab].append(f)
    # every view is held for two windows: keep the second (index 1, 3, 5, ... within the step)
    if '--all-windows' not in sys.argv and '--marks' not in sys.argv:
        for lab in order:
            steps[lab] = [w for k, w in enumerate(steps[lab]) if k % 2 == 1]
        order = [lab for lab in order if steps[lab]]
    if '--views' in sys.argv:
        for lab in order:
            print('%-34s' % lab[:34], ' '.join('%4d/%-6d' % (w['census']['draws'], w['census']['tris']) for w in steps[lab]))
        print()
    rows = []
    for lab in order:
        ws = steps[lab]
        c = [w['census'] for w in ws]
        fr = sum(w['frames'] for w in ws) or 1
        row = {'step': lab, 'windows': len(ws),
               'draws_mean': st.mean(x['draws'] for x in c), 'draws_max': max(x['draws'] for x in c),
               'tris_mean': st.mean(x['tris'] for x in c), 'tris_max': max(x['tris'] for x in c),
               'small_mean': st.mean(x['small'] for x in c)}
        for f in FAMS:
            row['d_' + f] = st.mean(x.get('d_' + f, 0) for x in c)
            row['t_' + f] = st.mean(x.get('t_' + f, 0) for x in c)
        row['batches_pf'] = sum(w.get('batches', 0) for w in ws) / fr
        row['native_pf'] = sum(sum(v for k, v in w.items() if k.startswith('nat_')) for w in ws) / fr
        row['wm_draws_pf'] = sum(w.get('wm_draws', 0) for w in ws) / fr
        cells = [w['cells'] for w in ws if 'cells' in w]
        row['cells'] = st.mean(cells) if cells else 0
        rows.append(row)
    # reference: the mean of every base step that has a full turn (the scan starts and ends with one: drift check)
    bases = [r for r in rows if r['step'].startswith('base') and r['windows'] >= max(x['windows'] for x in rows)] or rows[:1]
    base = {k: (st.mean(b[k] for b in bases) if not isinstance(bases[0][k], str) else 'base') for k in bases[0]}
    hdr = '%-34s %3s %7s %6s %8s %7s | %5s %5s %5s %5s | %7s %6s %5s' % (
        'step', 'win', 'draws', 'd%', 'tris', 't%', 'unlit', 'lmap', 'probe', 'none', 'batch/f', 'wm/f', 'cells') + '  nat/f'
    print(hdr); print('-' * len(hdr))
    for r in rows:
        print('%-34s %3d %7.0f %+5.0f%% %8.0f %+6.0f%% | %5.0f %5.0f %5.0f %5.0f | %7.0f %6.0f %5.1f' % (
            r['step'][:34], r['windows'], r['draws_mean'], 100 * (r['draws_mean'] / base['draws_mean'] - 1),
            r['tris_mean'], 100 * (r['tris_mean'] / base['tris_mean'] - 1), r['d_unlit'], r['d_lmap'], r['d_probe'],
            r['d_none'], r['batches_pf'], r['wm_draws_pf'], r['cells']) + '  %5.0f %+4.0f%%' % (
            r['native_pf'], 100 * (r['native_pf'] / max(base['native_pf'], 1) - 1)))
    if '--csv' in sys.argv:
        import csv
        out = sys.argv[sys.argv.index('--csv') + 1]
        with open(out, 'w', newline='') as fh:
            w = csv.DictWriter(fh, fieldnames=list(rows[0].keys())); w.writeheader(); w.writerows(rows)


if __name__ == '__main__':
    main()
