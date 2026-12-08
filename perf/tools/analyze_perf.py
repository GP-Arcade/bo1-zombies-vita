#!/usr/bin/env python3
"""Decode and summarise a BO1 Zombies BENCH log (ux0:data/bo1zombies/bo1_perf.log).

Usage: python3 analyze_perf.py bo1_perf.log [more logs ...] --out <capture dir> [--t0 30000] [--no-timeline]

Writes into --out:
  metadata.json        clocks, memory, command line, engine build line, log size, parse counts
  events/<TYPE>.jsonl  every JSON event the engine wrote, one per line, by type (BO1_FRAMEPERF, BO1_GPUTIME, ...)
  frameperf.csv        one row per 5 s BO1_FRAMEPERF window (flattened), with the benchmark phase/cycle
  other_lines.txt      BO1_* lines that are not JSON (the renderer's 5 s counters: BO1_RBDRAW, BO1_DRAWCACHE, ...)
  summary.md           per phase and cycle: fps, frame-time p50/p99/max, budget misses, hitches, GPU, server, memory
Only the Python standard library. The engine reports 5 s windows, not single frames: per-window p50/p99 are the
engine's own; the per-phase figures here are statistics OVER windows (median of window p50s, worst window p99/max).
"""
import argparse, collections, csv, json, os, re, statistics, sys

LINE = re.compile(r'^(?:\[\s*([\d.]+)\]\s*)?(BO1_[A-Z0-9_]+)\s?(.*)$')
PHASES = [('idle', 0, 40000), ('sweep', 40000, 100000), ('horde', 100000, 180000), ('hordesw', 180000, 240000)]
CYCLE_MS, CYCLES, WINDOW_MS = 240000, 3, 5000
BUDGET_MS = 1000.0 / 60    # com_maxfps 60 in the release cmdline.txt


def parse(paths):
    events, other, meta = collections.defaultdict(list), [], {'logs': [], 'lines': 0, 'json_errors': 0}
    for run, p in enumerate(paths):
        pending = []
        meta['logs'].append({'path': os.path.basename(p), 'bytes': os.path.getsize(p)})
        for raw in open(p, encoding='latin-1'):
            meta['lines'] += 1
            s = raw.rstrip('\r\n')
            for key, pat in (('clocks', 'bo1zombies: clocks:'), ('command_line', 'bo1zombies: command line:'),
                             ('free_mem', 'MB free user memory'), ('zone_pool', 'PMem_Init:'),
                             ('engine_build', 'CL(')):
                if pat in s and key not in meta:
                    meta[key] = s.split('] ', 1)[-1]
            if 'BO1_BENCH' in s:
                meta.setdefault('bench_markers', []).append(s.split('BO1_BENCH', 1)[1].strip())
            m = LINE.match(s.strip())
            if not m:
                continue
            ts, kind, rest = m.groups()
            rest = rest.strip()
            if rest.startswith('{'):
                try:
                    ev = json.loads(rest)
                except ValueError:
                    meta['json_errors'] += 1
                    other.append(s)
                    continue
                ev['_run'] = run
                if kind == 'BO1_FRAMEPERF':
                    for pe in pending:     # the render thread's 5 s lines (BO1_GPUTIME, BO1_BUFUSE, ...) carry no
                        pe['_lt'] = ev['level_time']   # level time and come just before the window's FRAMEPERF
                    pending = []
                elif 'level_time' not in ev:
                    pending.append(ev)
                if ts:
                    ev['_t'] = float(ts)
                events[kind].append(ev)
            else:
                other.append(s)
    return events, other, meta


def phase_of(level_time, t0):
    """(cycle, phase) of a window ending at level_time, or None when it is outside or straddles a phase."""
    start, end = level_time - WINDOW_MS, level_time
    rel = start - t0
    if rel < 0 or rel >= CYCLE_MS * CYCLES:
        return None
    cycle, r0 = divmod(rel, CYCLE_MS)
    r1 = end - t0 - cycle * CYCLE_MS
    for name, a, b in PHASES:
        if a <= r0 and r1 <= b:
            return int(cycle) + 1, name, r0 - a < WINDOW_MS     # last: first window of the phase = warm-up
    return None


def flat(ev):
    row = {}
    for k, v in ev.items():
        row[k] = json.dumps(v) if isinstance(v, (list, dict)) else v
    return row


def pct(vals, q):
    vals = sorted(vals)
    if not vals:
        return None
    k = (len(vals) - 1) * q
    f = int(k)
    return vals[f] + (vals[min(f + 1, len(vals) - 1)] - vals[f]) * (k - f)


def summarise(rows):
    fps = [r['fps'] for r in rows]
    p50 = [r['ms_p50'] for r in rows]
    frames = sum(r['frames'] for r in rows)
    out = {
        'windows': len(rows), 'frames': frames,
        'fps_mean': statistics.mean(fps), 'fps_min_window': min(fps),
        'ms_p50_median': statistics.median(p50),
        'ms_p99_median': statistics.median(r['ms_p99'] for r in rows),
        'ms_p99_worst': max(r['ms_p99'] for r in rows),
        'ms_max': max(r['ms_max'] for r in rows),
        'over16_pct': 100.0 * sum(r['over16'] for r in rows) / max(frames, 1),
        'over33_pct': 100.0 * sum(r['over33'] for r in rows) / max(frames, 1),
        'hitches': sum(r['hitches'] for r in rows),
        'window_fps_cv_pct': 100.0 * statistics.pstdev(fps) / statistics.mean(fps) if len(fps) > 1 else 0.0,
    }
    for k in ('gpu_ms_p50', 'gpu_ms_p99', 'gpu_ms_max', 'present_ms_max', 'sv_ms_max', 'sys_busy_pct', 'proc_pct'):
        v = [r[k] for r in rows if isinstance(r.get(k), (int, float))]
        if v:
            out[k + ('_median' if not k.endswith('max') else '_worst')] = statistics.median(v) if not k.endswith('max') else max(v)
    av = [r['avail_mb'] for r in rows if isinstance(r.get('avail_mb'), list) and r['avail_mb']]
    if av:
        out['avail_mb_min'] = min(min(a) for a in av)
    return out


def fmt(v):
    return '' if v is None else ('%.2f' % v if isinstance(v, float) else str(v))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('logs', nargs='+')
    ap.add_argument('--out', required=True)
    ap.add_argument('--t0', type=int, default=None, help='benchmark T0 in level ms (default: from the log, else 30000)')
    ap.add_argument('--no-timeline', action='store_true', help='free play: no BENCHMARK mod phases')
    a = ap.parse_args()
    os.makedirs(os.path.join(a.out, 'events'), exist_ok=True)
    events, other, meta = parse(a.logs)

    t0 = a.t0
    for mk in meta.get('bench_markers', []):
        m = re.search(r'start t0 (\d+)', mk)
        if m and t0 is None:
            t0 = int(m.group(1))
            meta['t0_source'] = 'log marker'
    if t0 is None:
        t0 = 30000
        meta['t0_source'] = 'default 30000 (no BO1_BENCH marker in the log)'
    meta['t0'] = t0
    meta['event_counts'] = {k: len(v) for k, v in sorted(events.items())}
    meta['non_json_bo1_lines'] = len(other)

    for kind, evs in events.items():
        with open(os.path.join(a.out, 'events', kind + '.jsonl'), 'w') as f:
            for ev in evs:
                f.write(json.dumps(ev) + '\n')
    with open(os.path.join(a.out, 'other_lines.txt'), 'w') as f:
        f.write('\n'.join(other) + ('\n' if other else ''))

    fp = events.get('BO1_FRAMEPERF', [])
    ab = sorted((e['level_time'], e['next_phase'], e.get('commands', '')) for e in events.get('BO1_ABTEST', []))
    meta['abtest_switches'] = len(ab)
    rows = []
    for ev in fp:
        r = dict(ev)
        # bo1_abtest: a BO1_ABTEST line ends a window and names the phase of the NEXT window(s)
        prev = [x for x in ab if x[0] < ev['level_time']]
        r['ab'] = ('A' if prev[-1][1] == 0 else 'B') if prev else None
        ph = None if a.no_timeline else phase_of(ev.get('level_time', -1), t0)
        r['cycle'], r['phase'], r['warmup'] = (ph if ph else (None, None, None))
        rows.append(r)
    if rows:
        keys = ['_run', '_t', 'cycle', 'phase', 'warmup', 'ab'] + [k for k in rows[0] if k not in ('_run', '_t', 'cycle', 'phase', 'warmup', 'ab')]
        with open(os.path.join(a.out, 'frameperf.csv'), 'w', newline='') as f:
            w = csv.DictWriter(f, keys, extrasaction='ignore')
            w.writeheader()
            for r in rows:
                w.writerow(flat(r))

    md = ['# BO1 Zombies BENCH capture summary', '',
          'Source: ' + ', '.join(l['path'] for l in meta['logs']),
          'Clocks: %s' % meta.get('clocks', '(not in log)'),
          'Memory: %s / %s' % (meta.get('free_mem', '?'), meta.get('zone_pool', '?')),
          'Engine: %s' % meta.get('engine_build', '?'),
          'Frame budget: %.2f ms (com_maxfps 60). Benchmark T0 = %d ms (%s).' % (BUDGET_MS, t0, meta['t0_source']),
          'Events: ' + ', '.join('%s %d' % kv for kv in meta['event_counts'].items()), '']
    if ab:
        md += ['A/B test (bo1_abtest): %d switches; phase 0 = A, 1 = B; commands seen: %s' % (
            len(ab), '; '.join(sorted({'%d: %s' % (x[1], x[2]) for x in ab}))), '']
    if not rows:
        md.append('**No BO1_FRAMEPERF lines**: the profiler did not run or the log is not from the BENCH app.')
    else:
        groups = collections.OrderedDict()
        groups[('all', 'all windows')] = rows
        if not a.no_timeline:
            for name, _, _ in PHASES:
                sel = [r for r in rows if r['phase'] == name and not r['warmup']]
                if sel:
                    groups[('all cycles', name)] = sel
                for c in range(1, CYCLES + 1):
                    sel = [r for r in rows if r['phase'] == name and r['cycle'] == c and not r['warmup']]
                    if sel:
                        groups[('cycle %d' % c, name)] = sel
            if ab:
                for name, _, _ in PHASES:
                    for side in 'AB':
                        sel = [r for r in rows if r['phase'] == name and not r['warmup'] and r['ab'] == side]
                        if sel:
                            groups[('ab ' + side, name)] = sel
        cols = ['windows', 'frames', 'fps_mean', 'fps_min_window', 'ms_p50_median', 'ms_p99_median', 'ms_p99_worst',
                'ms_max', 'over16_pct', 'over33_pct', 'hitches', 'window_fps_cv_pct', 'gpu_ms_p50_median',
                'gpu_ms_p99_median', 'gpu_ms_max_worst', 'present_ms_max_worst', 'sv_ms_max_worst',
                'sys_busy_pct_median', 'proc_pct_median', 'avail_mb_min']
        md += ['| group | phase | ' + ' | '.join(cols) + ' |', '|' + '---|' * (len(cols) + 2)]
        summary = {}
        for (g, ph), sel in groups.items():
            s = summarise(sel)
            summary['%s/%s' % (g, ph)] = s
            md.append('| %s | %s | ' % (g, ph) + ' | '.join(fmt(s.get(c)) for c in cols) + ' |')
        md += ['', '### Where the time goes (per phase, means over windows)', '',
               '| group | phase | GPU done ms | GPU vertex ms | GPU pixel ms | backend GPU-wait ms/frame (RB stage 12) | '
               'thread CPU % (main / backend / server / jq0 / jq1 / mixer) | server ms max (median) | job wait ms/frame |',
               '|---|---|---|---|---|---|---|---|---|']
        def ctx(kind):
            out = {}
            for ev in events.get(kind, []):
                lt = ev.get('level_time', ev.get('_lt'))
                if lt is not None:
                    out.setdefault(lt, ev)
            return out
        gpu, rbt, thr, jq = ctx('BO1_GPUTIME'), ctx('BO1_RBTIME'), ctx('BO1_THREADCPU'), ctx('BO1_JQSPIN2')
        def mean(v):
            v = [x for x in v if x is not None]
            return statistics.mean(v) if v else None
        extra = {}
        for (g, ph), sel in groups.items():
            lts = [r['level_time'] for r in sel]
            G = [gpu.get(lt) for lt in lts]
            row = {
                'gpu_done': mean([e['done_ms'] for e in G if e]),
                'gpu_vert': mean([e['vertices_done_ms'] for e in G if e]),
                'gpu_pix': mean([e['pixel_phase_ms'] for e in G if e]),
                'rb12': mean([rbt[lt]['stage_ms'][12] / max(rbt[lt]['frames'], 1) for lt in lts
                              if lt in rbt and len(rbt[lt].get('stage_ms', [])) > 12]),
                'sv': statistics.median(r['sv_ms_max'] for r in sel),
                'jq': mean([jq[lt]['wait_ms'] / max(jq[lt]['frames'], 1) for lt in lts if lt in jq]),
            }
            pcts = []
            for t in ('main', 'backend', 'server', 'jq0', 'jq1', 'mixer'):
                pcts.append(mean([100.0 * thr[lt]['cpu_ms'].get(t, 0) / max(thr[lt]['window_ms'], 1) for lt in lts if lt in thr]))
            row['threads'] = pcts
            extra['%s/%s' % (g, ph)] = row
            md.append('| %s | %s | %s | %s | %s | %s | %s | %s | %s |' % (
                g, ph, fmt(row['gpu_done']), fmt(row['gpu_vert']), fmt(row['gpu_pix']), fmt(row['rb12']),
                ' / '.join('%.0f' % x if x is not None else '-' for x in pcts), fmt(row['sv']), fmt(row['jq'])))
        with open(os.path.join(a.out, 'summary_extra.json'), 'w') as f:
            json.dump(extra, f, indent=1)
        with open(os.path.join(a.out, 'summary.json'), 'w') as f:
            json.dump(summary, f, indent=1)
        md += ['', 'Notes: per-phase rows leave out each phase\'s first 5 s window (warm-up) and windows that straddle '
               'two phases. ms_p50/ms_p99 come from the engine\'s per-window frame-time histograms; "median"/"worst" '
               'are over windows. GPU figures are the engine\'s own GPU timing (bo1_vita_gputime); how it '
               'is taken is described in PROFILING_ARCHITECTURE.md - do not read them as CPU submission time, and do '
               'not treat them as exact until checked against a second method.']
    with open(os.path.join(a.out, 'summary.md'), 'w') as f:
        f.write('\n'.join(md) + '\n')
    with open(os.path.join(a.out, 'metadata.json'), 'w') as f:
        json.dump(meta, f, indent=1)
    print('\n'.join(md))


if __name__ == '__main__':
    main()
