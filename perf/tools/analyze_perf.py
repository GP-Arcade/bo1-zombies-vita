#!/usr/bin/env python3
"""Decode and summarise a BO1 Zombies BENCH log (ux0:data/bo1zombies/bo1_perf.log or perf_<id>.log).

Usage: python3 analyze_perf.py <log> [more logs ...] --out <capture dir> [--t0 30000] [--cycles N] [--no-timeline]

Writes into --out:
  metadata.json        clocks, memory, command line, settings, engine build line, log size, parse counts
  events/<TYPE>.jsonl  every JSON event the engine wrote, one per line, by type (BO1_FRAMEPERF, BO1_GPUTIME, ...)
  counters.jsonl       the renderer's text counters per 5 s window (draws, triangles, flushes, ...), tied to the window
  frameperf.csv        one row per 5 s window (FRAMEPERF + server + GPU + counters), with the benchmark scene/cycle/A-B
  other_lines.txt      BO1_* lines that are neither JSON nor a parsed counter
  summary.md/.json     per group (all, scene, cycle x scene, A/B x scene): every reported metric, see METRICS
  summary_extra.json   older layout kept for compare_runs.py of earlier captures
  gpuexp.md            BO1_GPUEXP windows (bo1_vita_gpuexp), by mode and scene, when present
Only the Python standard library. Reproducible: the same log gives the same output (no clocks or randomness).

What is exact and what is estimated (see perf/BENCHMARK_PROTOCOL.md, "Metric reliability"):
  exact (engine-measured per 5 s window): fps, frames, p50/p99/max frame time, over-16/33 counts, server frame stats,
    script/trace/... ms per server frame, thread CPU ms, counters (draws, flushes, ...).
  p95 per group: ESTIMATED. The engine gives no per-window p95. Each window's frame-time distribution is rebuilt
    piecewise-linearly from its exact points (fraction over 16.7 ms and 33.3 ms, p50, p99, max), the windows are pooled
    by frame count and p95 is read off the pool. The same method applied to all windows is checked against the
    engine's exact whole-run p95 (BO1_FRAMERUN), and that error is printed with the table.
  GPU vertex/pixel ms: the engine's own GPU timing (bo1_vita_gputime). Phase durations of a tile-based GPU, not
    busy time; their method is not documented, so treat as relative indicators.
"""
import argparse, bisect, bisect, collections, csv, json, os, re, statistics, sys

LINE = re.compile(r'^(?:\[\s*([\d.]+)\]\s*)?(BO1_[A-Z0-9_]+)\s?(.*)$')
GXM = re.compile(r'gxm: frame \d+: .*?drawn (\d+), clears (\d+)')
PHASES = [('idle', 0, 40000), ('sweep', 40000, 100000), ('horde', 100000, 180000), ('hordesw', 180000, 240000)]
CYCLE_MS, WINDOW_MS = 240000, 5000
# the horde scene ramps from 0 to 24 zombies over its first ~60 s (runs 1 and exp1): 'hordefull' is its windows with
# at least HORDE_FULL actors (server count), the steady part; 'horde' keeps the whole scene for older comparisons
HORDE_FULL = 22
SCENES = ['idle', 'sweep', 'horde', 'hordefull', 'hordesw']


def in_scene(r, name):
    return r['phase'] == name or (name == 'hordefull' and r.get('sub') == 'hordefull')
BUDGET_MS = 1000.0 / 60    # com_maxfps 60 in the release cmdline.txt

# text counters (the render thread's 5 s lines). Values are per 5 s window; per-frame values are derived later.
COUNTERS = [
    ('rb_material_batches', r'BO1_RBDRAW .*?material batch (\d+)'),
    ('world_draws', r'BO1_WORLDMERGE .*?draws (\d+);'),
    ('world_surfaces', r'BO1_WORLDMERGE .*?surfaces (\d+)'),
    ('midflush_n', r'BO1_MIDFLUSH .*?: (\d+) flushes'),
    ('midflush_us', r'BO1_MIDFLUSH .*? (\d+) us in them'),
    ('pretess_frames', r'BO1_PRETESS .*?: (\d+) frames written'),
    ('pretess_waits', r'BO1_PRETESS .*?, (\d+) waited for the GPU'),
    ('pretess_wait_us', r'BO1_PRETESS .*?waited for the GPU \((\d+) us\)'),
    ('dpvs_cells', r'BO1_DPVS .*?portal walks, ([\d.]+) visible cells'),
    ('heavy_draws', r'BO1_HEAVYFRAME frame \d+: (\d+) draws'),
    ('heavy_tris', r'BO1_HEAVYFRAME frame \d+: .*?, (\d+) triangles'),
    ('instanced_draws', r'BO1_INSTANCING .*?: (\d+) instanced draws'),
]
NATIVE_TXT = re.compile(r'BO1_NATIVE (\w+) \(5 s, r_vita_native \d\): lists drawn \d+ \((\d+) draws')
_ND = statistics.NormalDist()
COUNTER_RES = [(k, re.compile(p)) for k, p in COUNTERS]

METRICS = [  # (key, label, format)
    ('windows', 'windows', '%d'), ('frames', 'frames', '%d'),
    ('fps_mean', 'avg fps', '%.1f'), ('ms_p50', 'p50 ms', '%.1f'), ('ms_p95_est', 'p95 ms (est.)', '%.1f'),
    ('ms_p99', 'p99 ms', '%.1f'), ('ms_max', 'max ms', '%.1f'), ('over33_pct', '>33 ms %', '%.1f'),
    ('sv_ms_mean', 'server ms/frame', '%.1f'), ('sv_ms_p99', 'server p99', '%.1f'),
    ('sv_script_ms', 'script ms', '%.2f'), ('sv_trace_ms', 'trace ms', '%.2f'), ('sv_actor_ms', 'actor ms', '%.2f'),
    ('actors', 'actors', '%.1f'),
    ('gpu_vert', 'GPU vertex ms', '%.1f'), ('gpu_pix', 'GPU pixel ms', '%.1f'), ('gpu_done', 'GPU done ms', '%.1f'),
    ('rb12', 'GPU-wait ms/frame', '%.1f'),
    ('draws_pf', 'draws/frame', '%.0f'), ('world_draws_pf', 'world draws/frame', '%.0f'),
    ('heavy_tris', 'tris (heaviest frame)', '%.0f'), ('midflush_pf', 'midflush/frame', '%.1f'),
    ('pretess_wait_ms_pf', 'pretess wait ms/frame', '%.2f'), ('fx_updated_pf', 'fx elems updated/frame', '%.0f'),
    ('cpu_main', 'main CPU %', '%.0f'), ('cpu_backend', 'render CPU %', '%.0f'), ('cpu_server', 'server CPU %', '%.0f'),
    ('cpu_jq', 'jobs CPU % (2 thr)', '%.0f'),
]


def parse(paths):
    events, other, meta = collections.defaultdict(list), [], {'logs': [], 'lines': 0, 'json_errors': 0}
    counters = []
    for run, p in enumerate(paths):
        # The render thread's 5 s lines (BO1_GPUTIME, BO1_BUFUSE, the text counters) carry no level time. They are
        # printed close to the main thread's BO1_FRAMEPERF of the same window, but on another thread: at a good frame
        # rate just before it, at a low one (Vita3K, heavy horde) just after it. So each is given to the FRAMEPERF
        # nearest in the log (by line), not simply to the next one (found 2026-12-08 in a Vita3K horde block).
        fp_lines, rl = [], []      # (line, level_time) of FRAMEPERF; (line, kind, payload) of render-thread lines
        lineno = 0
        meta['logs'].append({'path': os.path.basename(p), 'bytes': os.path.getsize(p)})
        for raw in open(p, encoding='latin-1'):
            meta['lines'] += 1
            lineno += 1
            s = raw.rstrip('\r\n')
            for key, pat in (('clocks', 'bo1zombies: clocks:'), ('command_line', 'bo1zombies: command line:'),
                             ('settings', 'bo1zombies: settings.txt:'),
                             ('free_mem', 'MB free user memory'), ('zone_pool', 'PMem_Init:'),
                             ('engine_build', 'CL(')):
                if pat in s and key not in meta:
                    meta[key] = s.split('] ', 1)[-1]
            if 'SetClientViewAngle()' in s:
                meta['setviewangle_lines'] = meta.get('setviewangle_lines', 0) + 1
            if 'BO1_BENCH' in s:
                meta.setdefault('bench_markers', []).append(s.split('BO1_BENCH', 1)[1].strip())
            g = GXM.search(s)
            if g:
                rl.append((lineno, 'c', ('gxm_drawn', int(g.group(1)))))
                continue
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
                    fp_lines.append((lineno, ev['level_time']))
                elif 'level_time' not in ev:
                    rl.append((lineno, 'e', ev))
                if ts:
                    ev['_t'] = float(ts)
                events[kind].append(ev)
                continue
            hit = False
            nm = NATIVE_TXT.match(s.strip())
            if nm:
                rl.append((lineno, 'c', ('native_' + nm.group(1), int(nm.group(2)))))
                hit = True
            for k, rx in COUNTER_RES:
                mm = rx.search(s)
                if mm:
                    rl.append((lineno, 'c', (k, float(mm.group(1)))))
                    hit = True
            if not hit:
                other.append(s)
        if not fp_lines:
            continue
        fl = [x[0] for x in fp_lines]
        per = collections.OrderedDict((lt, {}) for _, lt in fp_lines)
        for ln, what, payload in rl:
            i = bisect.bisect_left(fl, ln)
            if i > 0 and (i == len(fl) or ln - fl[i - 1] < fl[i] - ln):
                i -= 1
            lt = fp_lines[i][1]
            if what == 'e':
                payload['_lt'] = lt
            else:
                k, v = payload
                cur = per[lt]
                if k.startswith('heavy_'):
                    cur[k] = max(cur.get(k, 0), v)     # several HEAVYFRAME lines: keep the heaviest
                else:
                    cur[k] = v
        for lt, cur in per.items():
            if cur:
                cur['_lt'], cur['_run'] = lt, run
                counters.append(cur)
    return events, other, meta, counters


def phase_of(level_time, t0, cycles):
    """(cycle, phase, warm-up) of a window ending at level_time, or None when outside or straddling a phase."""
    start, end = level_time - WINDOW_MS, level_time
    rel = start - t0
    if rel < 0 or rel >= CYCLE_MS * cycles:
        return None
    cycle, r0 = divmod(rel, CYCLE_MS)
    r1 = end - t0 - cycle * CYCLE_MS
    for name, a, b in PHASES:
        if a <= r0 and r1 <= b:
            return int(cycle) + 1, name, r0 - a < WINDOW_MS
    return None


def flat(ev):
    return {k: (json.dumps(v) if isinstance(v, (list, dict)) else v) for k, v in ev.items()}


def window_quantiles(r, n=200):
    """Approximate frame-time quantiles of one window from its exact points (ms)."""
    f = max(r['frames'], 1)
    pts = [(0.0, 0.0)]
    lo = min(r['ms_p50'] * 0.8, BUDGET_MS) if r['ms_p50'] > 0 else 0.0
    pts.append((0.0, lo))
    pts.append((1 - r.get('over16', 0) / f, BUDGET_MS))
    pts.append((0.5, r['ms_p50']))
    pts.append((1 - r.get('over33', 0) / f, 1000.0 / 30))
    pts.append((0.99, r['ms_p99']))
    pts.append((1.0, max(r['ms_max'], r['ms_p99'])))
    pts = sorted(set(pts))
    # make the CDF monotone in both coordinates (the knots come from different measurements)
    mono, last = [], 0.0
    for q, v in pts:
        last = max(last, v)
        mono.append((q, last))
    qs = [q for q, _ in mono]
    out = []
    for i in range(n):
        q = (i + 0.5) / n
        j = min(max(bisect.bisect_left(qs, q), 1), len(mono) - 1)
        (q0, v0), (q1, v1) = mono[j - 1], mono[j]
        # interpolate in normal-quantile (probit) space: between p50 and p99 a frame-time distribution is closer to
        # normal than to uniform (checked against the engine's exact run p95, see the p95 check line)
        z, z0, z1 = (_ND.inv_cdf(min(max(x, 1e-4), 1 - 1e-4)) for x in (q, q0, q1))
        out.append(v0 if z1 == z0 else v0 + (v1 - v0) * (z - z0) / (z1 - z0))
    return out


def pooled_pct(rows, q):
    pool = []                                         # (value, weight): each window's quantiles weighted by its frames
    for r in rows:
        w = window_quantiles(r)
        pool.extend((v, r['frames'] / len(w)) for v in w)
    if not pool:
        return None
    pool.sort()
    total, acc = sum(wt for _, wt in pool), 0.0
    for v, wt in pool:
        acc += wt
        if acc >= q * total:
            return v
    return pool[-1][0]


def mean(v):
    v = [x for x in v if x is not None]
    return statistics.mean(v) if v else None


def fmt(v, f='%.2f'):
    if v is None:
        return ''
    if isinstance(v, int) and f == '%d':
        return str(v)
    try:
        return f % v
    except TypeError:
        return str(v)


def summarise(rows, ctx):
    fps = [r['fps'] for r in rows]
    frames = sum(r['frames'] for r in rows)
    lts = [r['level_time'] for r in rows]
    gpu, rbt, thr, sv, fx, cnt = (ctx[k] for k in ('gpu', 'rbt', 'thr', 'sv', 'fx', 'cnt'))
    G = [gpu.get(lt) for lt in lts]
    S = [sv.get(lt) for lt in lts]
    C = [cnt.get(lt) for lt in lts]
    F = [fx.get(lt) for lt in lts]

    def per_frame(key, scale=1.0, src=C):
        v = [(c[key] * scale / max(r['frames'], 1)) for c, r in zip(src, rows) if c and key in c]
        return mean(v)

    def thr_pct(names):
        v = []
        for lt in lts:
            t = thr.get(lt)
            if t:
                v.append(sum(100.0 * t['cpu_ms'].get(n, 0) / max(t['window_ms'], 1) for n in names))
        return mean(v)
    out = {
        'windows': len(rows), 'frames': frames,
        'fps_mean': statistics.mean(fps), 'fps_min_window': min(fps),
        'ms_p50': statistics.median(r['ms_p50'] for r in rows),
        'ms_p95_est': pooled_pct(rows, 0.95),
        'ms_p99': statistics.median(r['ms_p99'] for r in rows),
        'ms_p99_worst': max(r['ms_p99'] for r in rows),
        'ms_max': max(r['ms_max'] for r in rows),
        'over16_pct': 100.0 * sum(r['over16'] for r in rows) / max(frames, 1),
        'over33_pct': 100.0 * sum(r['over33'] for r in rows) / max(frames, 1),
        'window_fps_cv_pct': 100.0 * statistics.pstdev(fps) / statistics.mean(fps) if len(fps) > 1 else 0.0,
        'sv_ms_mean': mean([s['ms_mean'] for s in S if s]),
        'sv_ms_p99': mean([s['ms_p99'] for s in S if s]),
        'sv_ms_max': max(r.get('sv_ms_max', 0) for r in rows),
        'sv_script_ms': mean([s.get('script') for s in S if s]),
        'sv_trace_ms': mean([s.get('trace') for s in S if s]),
        'sv_actor_ms': mean([s.get('actor') for s in S if s]),
        'sv_builtin_ms': mean([s.get('builtin') for s in S if s]),
        'actors': mean([s.get('actors') for s in S if s]),
        'gpu_done': mean([e['done_ms'] for e in G if e]),
        'gpu_vert': mean([e['vertices_done_ms'] for e in G if e]),
        'gpu_pix': mean([e['pixel_phase_ms'] for e in G if e]),
        'rb12': mean([rbt[lt]['stage_ms'][12] / max(rbt[lt]['frames'], 1) for lt in lts
                      if lt in rbt and len(rbt[lt].get('stage_ms', [])) > 12]),
        'draws_pf': per_frame('gxm_drawn'),
        'world_draws_pf': per_frame('world_draws'),
        'heavy_tris': mean([c.get('heavy_tris') for c in C if c]),
        'midflush_pf': per_frame('midflush_n'),
        'pretess_wait_ms_pf': per_frame('pretess_wait_us', 0.001),
        'fx_updated_pf': mean([f['updated'] / max(f['frames'], 1) for f in F if f]),
        'fx_seen_pf': mean([f['seen'] / max(f['frames'], 1) for f in F if f]),
        'cpu_main': thr_pct(['main']), 'cpu_backend': thr_pct(['backend']), 'cpu_server': thr_pct(['server']),
        'cpu_jq': thr_pct(['jq0', 'jq1']),
        # CPU skinning jobs (BO1_JQTIME dobj_skin + r_model_skin), ms per rendered frame: scales with the skinned
        # models' vertices, so it is the lever check for r_lodScaleSkinned (bench_plan zlod)
        'skin_ms_pf': mean([sum(j['jobs'].get(n, [0])[0] for n in ('dobj_skin', 'r_model_skin')) / max(j['frames'], 1)
                            for j in (ctx.get('jqt', {}).get(lt) for lt in lts) if j and j.get('jobs')]),
    }
    return out


PAIR_METRICS = [('fps_mean', 'fps'), ('ms_p50', 'p50 ms'), ('ms_p99', 'p99 ms'), ('sv_ms_mean', 'server ms'),
                ('sv_script_ms', 'script ms'), ('gpu_vert', 'GPU vertex ms'), ('gpu_pix', 'GPU pixel ms'),
                ('rb12', 'GPU-wait ms/frame'), ('draws_pf', 'draws/frame (workload check)'),
                ('actors', 'actors (workload check)')]


def paired_ab(rows, ctx, summary):
    """In-run A/B by adjacent window pairs. Every two consecutive windows of the same scene and cycle with opposite
    sides give one difference B - A; averaging the A-then-B and B-then-A pairs cancels slow drift (heat, round
    progress), and the spread of the pair differences gives a standard error. Workload metrics (draws, actors) are
    shown too: when they differ between the sides, the A/B is not comparing the same work (e.g. sweep views)."""
    out = ['', '### Paired A/B (adjacent 5 s windows, B minus A; mean and 95 % interval)', '',
           '| scene | metric | A mean | B mean | B-A | B-A % | 95 % interval % | pairs |', '|---|---|---|---|---|---|---|---|']
    per = {}
    for r in rows:
        if r['phase'] and not r['warmup'] and r['ab']:
            per[r['level_time']] = summarise([r], ctx)
    seq = [r for r in rows if r['level_time'] in per]
    res = {}
    for name in SCENES:
        pairs = []
        for x, y in zip(seq, seq[1:]):
            if in_scene(x, name) and in_scene(y, name) and x['cycle'] == y['cycle'] and x['ab'] != y['ab']:
                A, B = (x, y) if x['ab'] == 'A' else (y, x)
                pairs.append((per[A['level_time']], per[B['level_time']]))
        if len(pairs) < 2:
            continue
        for k, label in PAIR_METRICS:
            d = [(b[k], a[k]) for a, b in pairs if a.get(k) is not None and b.get(k) is not None]
            if len(d) < 2:
                continue
            am = statistics.mean(v for _, v in d)
            bm = statistics.mean(v for v, _ in d)
            diffs = [b - a for b, a in d]
            dm = statistics.mean(diffs)
            # adjacent pairs share windows, so n_eff ~ n/2: widen the standard error by sqrt(2)
            se = statistics.stdev(diffs) / (len(diffs) ** 0.5) * (2 ** 0.5)
            pc = 100.0 * dm / am if am else 0.0
            lo, hi = (100.0 * (dm - 1.96 * se) / am, 100.0 * (dm + 1.96 * se) / am) if am else (0, 0)
            res['%s/%s' % (name, k)] = {'a': am, 'b': bm, 'diff': dm, 'pct': pc, 'ci_pct': [lo, hi], 'pairs': len(d)}
            out.append('| %s | %s | %.2f | %.2f | %+.2f | %+.1f | %+.1f .. %+.1f | %d |' % (
                name, label, am, bm, dm, pc, lo, hi, len(d)))
    summary['_paired_ab'] = res
    return out


LEVER_METRICS = PAIR_METRICS + [('midflush_pf', 'mid-scene flushes/frame (lever check)'),
                                ('skin_ms_pf', 'skinning jobs ms/frame (lever check)')]


def lever_ab(rows, ctx, ab, summary):
    """Lever schedule (_bench.gsc bench_plan levers): the GSC sets bo1_abtest to one lever after another, each
    block alternating that lever's two values every 5 s window. A window counts for a lever only when it ends at
    one of that lever's switches and the switch before it was the same lever (so it ran wholly on one value);
    blocks are told apart by their order. Pairs are adjacent windows of one block with opposite sides."""
    if not ab:
        return []
    def sets(cmd):
        # "dvar value;dvar[;dvar2 value;dvar2]": the settings are the parts with a value (the others are echoes);
        # a pair block (bench_pair_block) sets two dvars at once and is labelled with both
        parts = [x.strip() for x in cmd.split(';')] if cmd else []
        return [x for x in parts if ' ' in x] or parts[:1]
    def lever(cmd):
        return '+'.join(x.split(',')[0].split(' ')[0] for x in sets(cmd))
    sw = [(lt, ph, lever(c), ', '.join(sets(c))) for lt, ph, c in ab]
    if len({x[2] for x in sw}) < 2:
        return []   # one lever for the whole run: paired_ab covers it
    block, blocks, prev = 0, {}, None
    for x in sw:
        if prev is None or x[2] != prev[2] or x[0] - prev[0] > 7000:
            block += 1
        blocks[x[0]] = block
        prev = x
    bylt = {x[0]: x for x in sw}
    per, seq = {}, []
    for r in rows:
        lt = r['level_time']
        end = [x for x in sw if abs(x[0] - lt) <= 100]
        before = [x for x in sw if x[0] < lt - 100]
        if not end or not before or end[0][2] != before[-1][2] or blocks[end[0][0]] != blocks[before[-1][0]]:
            continue
        b = before[-1]
        r['lever'], r['lever_block'], r['lever_side'], r['lever_cmd'] = b[2], blocks[b[0]], 'AB'[b[1]], b[3]
        per[lt] = summarise([r], ctx)
        seq.append(r)
    out = ['', '### Lever schedule A/B (adjacent windows of one lever block, B minus A; mean and 95 % interval)', '',
           '| block | lever | A | B | metric | A mean | B mean | B-A % | 95 % interval % | pairs |',
           '|---|---|---|---|---|---|---|---|---|---|']
    res = {}
    for blk in sorted({r['lever_block'] for r in seq}):
        rs = [r for r in seq if r['lever_block'] == blk]
        pairs = []
        for x, y in zip(rs, rs[1:]):
            if x['lever_side'] != y['lever_side']:
                A, B = (x, y) if x['lever_side'] == 'A' else (y, x)
                pairs.append((per[A['level_time']], per[B['level_time']]))
        if len(pairs) < 2:
            continue
        ca = next(r['lever_cmd'] for r in rs if r['lever_side'] == 'A')
        cb = next((r['lever_cmd'] for r in rs if r['lever_side'] == 'B'), '?')
        acts = [per[r['level_time']].get('actors') for r in rs]
        acts = [v for v in acts if v is not None]
        key = '%d %s' % (blk, rs[0]['lever'])
        res[key] = {'a': ca, 'b': cb, 'windows': len(rs), 'actors_mean': statistics.mean(acts) if acts else None}
        for k, label in LEVER_METRICS:
            d = [(b[k], a[k]) for a, b in pairs if a.get(k) is not None and b.get(k) is not None]
            if len(d) < 2:
                continue
            am = statistics.mean(v for _, v in d)
            bm = statistics.mean(v for v, _ in d)
            diffs = [bb - aa for bb, aa in d]
            dm = statistics.mean(diffs)
            se = statistics.stdev(diffs) / (len(diffs) ** 0.5) * (2 ** 0.5)
            pc = 100.0 * dm / am if am else 0.0
            lo, hi = (100.0 * (dm - 1.96 * se) / am, 100.0 * (dm + 1.96 * se) / am) if am else (0, 0)
            res[key][k] = {'a': am, 'b': bm, 'pct': pc, 'ci_pct': [lo, hi], 'pairs': len(d)}
            out.append('| %d | %s | %s | %s | %s | %.2f | %.2f | %+.1f | %+.1f .. %+.1f | %d |' % (
                blk, rs[0]['lever'], ca, cb, label, am, bm, pc, lo, hi, len(d)))
    summary['_lever_ab'] = res
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('logs', nargs='+')
    ap.add_argument('--out', required=True)
    ap.add_argument('--t0', type=int, default=None, help='benchmark T0 in level ms (default: from the log, else 30000)')
    ap.add_argument('--cycles', type=int, default=None, help='benchmark cycles (default: bench_cycles from the command line, else 3)')
    ap.add_argument('--no-timeline', action='store_true', help='free play: no BENCHMARK mod phases')
    a = ap.parse_args()
    os.makedirs(os.path.join(a.out, 'events'), exist_ok=True)
    events, other, meta, counters = parse(a.logs)

    t0 = a.t0
    for mk in meta.get('bench_markers', []):
        m = re.search(r'start t0 (\d+)', mk)
        if m and t0 is None:
            t0 = int(m.group(1))
            meta['t0_source'] = 'log marker'
    if t0 is None:
        t0 = 30000
        meta['t0_source'] = 'default 30000 (no BO1_BENCH marker in the log)'
    cycles = a.cycles
    if cycles is None:
        m = re.search(r'bench_cycles (\d+)', meta.get('command_line', ''))
        cycles = int(m.group(1)) if m and int(m.group(1)) > 0 else 3
    meta['t0'], meta['cycles'] = t0, cycles
    meta['event_counts'] = {k: len(v) for k, v in sorted(events.items())}
    meta['counter_windows'] = len(counters)
    meta['non_json_bo1_lines'] = len(other)

    for kind, evs in events.items():
        with open(os.path.join(a.out, 'events', kind + '.jsonl'), 'w') as f:
            for ev in evs:
                f.write(json.dumps(ev, sort_keys=True) + '\n')
    with open(os.path.join(a.out, 'counters.jsonl'), 'w') as f:
        for c in counters:
            f.write(json.dumps(c, sort_keys=True) + '\n')
    with open(os.path.join(a.out, 'other_lines.txt'), 'w') as f:
        f.write('\n'.join(other) + ('\n' if other else ''))

    def by_lt(kind):
        out = {}
        for ev in events.get(kind, []):
            lt = ev.get('level_time', ev.get('_lt'))
            if lt is not None:
                out.setdefault(lt, ev)
        return out
    # the server's 5 s lines run on server time: tie each to the frameperf window it ends in
    fp = events.get('BO1_FRAMEPERF', [])
    fp_lts = sorted(e['level_time'] for e in fp)

    def to_window(kind):
        out = {}
        for ev in events.get(kind, []):
            lt = ev.get('level_time')
            if lt is None:
                continue
            j = bisect.bisect_left(fp_lts, lt)
            if j < len(fp_lts) and fp_lts[j] - lt < WINDOW_MS:
                out.setdefault(fp_lts[j], ev)
        return out
    ctx = {'gpu': by_lt('BO1_GPUTIME'), 'rbt': by_lt('BO1_RBTIME'), 'thr': by_lt('BO1_THREADCPU'),
           'jq': by_lt('BO1_JQSPIN2'), 'jqt': by_lt('BO1_JQTIME'), 'fx': by_lt('BO1_FXSTAT'), 'sv': to_window('BO1_SVPROF'),
           'cnt': {c['_lt']: c for c in counters}}

    ab = sorted((e['level_time'], e['next_phase'], e.get('commands', '')) for e in events.get('BO1_ABTEST', []))
    meta['abtest_switches'] = len(ab)
    rows = []
    for ev in fp:
        r = dict(ev)
        prev = [x for x in ab if x[0] < ev['level_time']]
        r['ab'] = ('A' if prev[-1][1] == 0 else 'B') if prev else None
        ph = None if a.no_timeline else phase_of(ev.get('level_time', -1), t0, cycles)
        r['cycle'], r['phase'], r['warmup'] = (ph if ph else (None, None, None))
        lt = ev['level_time']
        for k, src in (('sv', 'sv'), ('gpu', 'gpu')):
            e = ctx[src].get(lt)
            if e:
                for kk, vv in e.items():
                    if not kk.startswith('_') and kk != 'level_time' and not isinstance(vv, (list, dict)):
                        r['%s_%s' % (k, kk)] = vv
        c = ctx['cnt'].get(lt)
        if c:
            for kk, vv in c.items():
                if not kk.startswith('_'):
                    r['c_' + kk] = vv
        sve = ctx['sv'].get(lt)
        if r['phase'] == 'horde' and sve and sve.get('actors', 0) >= HORDE_FULL:
            r['sub'] = 'hordefull'
        rows.append(r)
    if rows:
        keys = ['_run', '_t', 'cycle', 'phase', 'sub', 'warmup', 'ab']
        for r in rows:
            for k in r:
                if k not in keys:
                    keys.append(k)
        with open(os.path.join(a.out, 'frameperf.csv'), 'w', newline='') as f:
            w = csv.DictWriter(f, keys, extrasaction='ignore')
            w.writeheader()
            for r in rows:
                w.writerow(flat(r))

    md = ['# BO1 Zombies BENCH capture summary', '',
          'Source: ' + ', '.join('%s (%d bytes)' % (l['path'], l['bytes']) for l in meta['logs']),
          'Clocks: %s' % meta.get('clocks', '(not in log)'),
          'Memory: %s / %s' % (meta.get('free_mem', '?'), meta.get('zone_pool', '?')),
          'Settings: %s' % meta.get('settings', '?'),
          'Frame budget: %.2f ms (com_maxfps 60). Benchmark T0 = %d ms (%s), %d cycle(s).' % (
              BUDGET_MS, t0, meta['t0_source'], cycles),
          'Events: ' + ', '.join('%s %d' % kv for kv in meta['event_counts'].items()), '']
    if meta.get('setviewangle_lines'):
        md += ['Benchmark mod log lines (SetClientViewAngle): %d' % meta['setviewangle_lines'], '']
    if ab:
        md += ['A/B test (bo1_abtest): %d switches; phase 0 = A, 1 = B; commands seen: %s' % (
            len(ab), '; '.join(sorted({'%d: %s' % (x[1], x[2]) for x in ab}))), '']
    summary, extra = {}, {}
    if not rows:
        md.append('**No BO1_FRAMEPERF lines**: the profiler did not run or the log is not from the BENCH app.')
    else:
        groups = collections.OrderedDict()
        groups[('all', 'all windows')] = rows
        if not a.no_timeline:
            for name in SCENES:
                sel = [r for r in rows if in_scene(r, name) and not r['warmup']]
                if sel:
                    groups[('all cycles', name)] = sel
            for c in range(1, cycles + 1):
                for name in SCENES:
                    sel = [r for r in rows if in_scene(r, name) and r['cycle'] == c and not r['warmup']]
                    if sel:
                        groups[('cycle %d' % c, name)] = sel
            if ab:
                for side in 'AB':
                    for name in SCENES:
                        sel = [r for r in rows if in_scene(r, name) and not r['warmup'] and r['ab'] == side]
                        if sel:
                            groups[('ab ' + side, name)] = sel
        cols = [m for m in METRICS]
        md += ['| group | scene | ' + ' | '.join(l for _, l, _ in cols) + ' |', '|' + '---|' * (len(cols) + 2)]
        for (g, ph), sel in groups.items():
            s = summarise(sel, ctx)
            key = '%s/%s' % (g, ph)
            summary[key] = s
            extra[key] = {'gpu_done': s['gpu_done'], 'gpu_vert': s['gpu_vert'], 'gpu_pix': s['gpu_pix'],
                          'rb12': s['rb12'], 'sv': s['sv_ms_max'],
                          'threads': [s['cpu_main'], s['cpu_backend'], s['cpu_server'], None, None, None]}
            md.append('| %s | %s | ' % (g, ph) + ' | '.join(fmt(s.get(k), f) for k, _, f in cols) + ' |')
        # p95 estimate check against the engine's exact whole-run p95
        fr = events.get('BO1_FRAMERUN', [])
        if fr:
            last = fr[-1]
            est = pooled_pct(rows, 0.95)
            md += ['', 'p95 check: engine whole-run p95 (BO1_FRAMERUN, exact, includes loading) %.2f ms; the estimate '
                   'method over all windows %.2f ms (%+.1f %%).' % (last['ms_p95'], est, 100.0 * (est / last['ms_p95'] - 1))]
            summary['_p95_check'] = {'framerun_p95': last['ms_p95'], 'estimate_all_windows': est}
        # workload consistency between cycles
        if cycles > 1 and not a.no_timeline:
            md += ['', '### Workload consistency between cycles (same scene, cycle 1 / 2 / 3 ... and spread)', '',
                   '| scene | metric | per cycle | spread % (max-min)/mean |', '|---|---|---|---|']
            for name in SCENES:
                for k, label in (('fps_mean', 'fps'), ('actors', 'actors'), ('sv_script_ms', 'script ms'),
                                 ('sv_ms_mean', 'server ms'), ('draws_pf', 'draws/frame'),
                                 ('heavy_tris', 'tris heaviest'), ('fx_updated_pf', 'fx updated/frame'),
                                 ('gpu_pix', 'GPU pixel ms'), ('gpu_vert', 'GPU vertex ms')):
                    vals = [summary.get('cycle %d/%s' % (c, name), {}).get(k) for c in range(1, cycles + 1)]
                    vv = [v for v in vals if v is not None]
                    if len(vv) < 2:
                        continue
                    m = statistics.mean(vv)
                    sp = 100.0 * (max(vv) - min(vv)) / m if m else 0.0
                    md.append('| %s | %s | %s | %.1f |' % (name, label, ' / '.join('%.1f' % v for v in vv), sp))
        lev = lever_ab(rows, ctx, ab, summary)
        if lev:
            md += lev
        elif ab and not a.no_timeline:
            md += paired_ab(rows, ctx, summary)
        md += ['', 'Notes: scene rows leave out each scene\'s first 5 s window (warm-up) and windows that straddle '
               'two scenes. p50/p99 are medians of the engine\'s per-window values; max is the worst window. p95 is '
               'estimated (see the check above). Server figures are ms per server frame (20 Hz, 50 ms budget). GPU '
               'figures are the engine\'s own GPU phase timing (relative indicators). Counters are per rendered frame.']
    # GPU experiment windows
    gx = events.get('BO1_GPUEXP', [])
    if gx:
        gl = ['# BO1_GPUEXP (bo1_vita_gpuexp) windows', '',
              'Mode 2 renders the whole frame into a 32x32 corner (same draws and vertex work, almost no pixels; '
              'verified in Vita3K 2026-12-08). Other modes are not identified.', '',
              '| scene | mode | windows | fps mean | gpu_wait ms | draws | vertices ms |', '|---|---|---|---|---|---|---|']
        byk = collections.defaultdict(list)
        for e in gx:
            ph = phase_of(e.get('_lt', -1), t0, cycles) if not a.no_timeline else None
            byk[(ph[1] if ph else 'other', e['mode'])].append(e)
        for (sc, mode), es in sorted(byk.items()):
            es2 = [e for e in es if e['frames'] > 0]
            if not es2:
                continue
            gl.append('| %s | %d | %d | %.1f | %.1f | %.0f | %.1f |' % (
                sc, mode, len(es2), mean([e['fps'] for e in es2]), mean([e['gpu_wait_ms'] for e in es2]),
                mean([e['draws'] for e in es2]), mean([e['vertices_ms'] for e in es2])))
        with open(os.path.join(a.out, 'gpuexp.md'), 'w') as f:
            f.write('\n'.join(gl) + '\n')
        md += [''] + gl[2:]
    with open(os.path.join(a.out, 'summary_extra.json'), 'w') as f:
        json.dump(extra, f, indent=1, sort_keys=True)
    with open(os.path.join(a.out, 'summary.json'), 'w') as f:
        json.dump(summary, f, indent=1, sort_keys=True)
    with open(os.path.join(a.out, 'summary.md'), 'w') as f:
        f.write('\n'.join(md) + '\n')
    with open(os.path.join(a.out, 'metadata.json'), 'w') as f:
        json.dump(meta, f, indent=1, sort_keys=True)
    print('\n'.join(md))


if __name__ == '__main__':
    main()
