#!/usr/bin/env python3
"""Compare analysed captures (analyze_perf.py output folders) scene by scene, between runs.

Usage: python3 compare_runs.py --base <dir> [<dir> ...] --cand <dir> [<dir> ...]
                               [--base-group "all cycles"] [--cand-group "all cycles"] [--metrics fps_mean,ms_p50,...]
Old form still works: python3 compare_runs.py <base dir> <cand dir> [--base-group ...] [--cand-group ...]

For each scene and metric: the mean over the base runs and over the candidate runs, every run's value, the change in
%, and the noise: the largest relative spread seen among the base runs (run to run) and among the base runs' cycles
(cycle to cycle). A change is marked "?" when it is inside that noise and "*" when it is more than twice it. With a
single base run there is no run-to-run figure yet: then only the cycle spread is shown, which UNDERSTATES between-run
noise; treat single-run comparisons as provisional.
For in-run A/B use the "Paired A/B" table that analyze_perf.py writes into each capture's summary.md instead.
"""
import argparse, json, os, statistics

SCENES = ['idle', 'sweep', 'horde', 'hordefull', 'hordesw']
DEFAULT_METRICS = ['fps_mean', 'ms_p50', 'ms_p95_est', 'ms_p99', 'ms_max', 'over33_pct', 'sv_ms_mean', 'sv_script_ms',
                   'gpu_vert', 'gpu_pix', 'rb12', 'draws_pf', 'actors', 'cpu_main', 'cpu_server']
LOWER_IS_BETTER = {'ms_p50', 'ms_p95_est', 'ms_p99', 'ms_max', 'over33_pct', 'sv_ms_mean', 'sv_script_ms', 'gpu_vert',
                   'gpu_pix', 'rb12', 'cpu_main', 'cpu_server'}


def load(d):
    return json.load(open(os.path.join(d, 'summary.json')))


def val(s, g, sc, k):
    return s.get('%s/%s' % (g, sc), {}).get(k)


def spread(v):
    v = [x for x in v if x is not None]
    if len(v) < 2 or not statistics.mean(v):
        return None
    return 100.0 * (max(v) - min(v)) / abs(statistics.mean(v))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('pos', nargs='*')
    ap.add_argument('--base', nargs='+', default=[])
    ap.add_argument('--cand', nargs='+', default=[])
    ap.add_argument('--base-group', default='all cycles')
    ap.add_argument('--cand-group', default='all cycles')
    ap.add_argument('--metrics', default=','.join(DEFAULT_METRICS))
    a = ap.parse_args()
    base = a.base or a.pos[:1]
    cand = a.cand or a.pos[1:2]
    B = [load(d) for d in base]
    C = [load(d) for d in cand]
    metrics = a.metrics.split(',')
    print('Base: %s (%s) | Candidate: %s (%s)' % (', '.join(base), a.base_group, ', '.join(cand), a.cand_group))
    print()
    print('| scene | metric | base mean | cand mean | change % | base runs | cand runs | base run-to-run % | '
          'base cycle-to-cycle % | verdict |')
    print('|---|---|---|---|---|---|---|---|---|---|')
    for sc in SCENES:
        for k in metrics:
            bv = [val(s, a.base_group, sc, k) for s in B]
            cv = [val(s, a.cand_group, sc, k) for s in C]
            bv2, cv2 = [x for x in bv if x is not None], [x for x in cv if x is not None]
            if not bv2 or not cv2:
                continue
            bm, cm = statistics.mean(bv2), statistics.mean(cv2)
            ch = 100.0 * (cm / bm - 1) if bm else 0.0
            rr = spread(bv2)
            cyc = []
            for s in B:
                cs = spread([val(s, 'cycle %d' % i, sc, k) for i in range(1, 10)])
                if cs is not None:
                    cyc.append(cs)
            cc = max(cyc) if cyc else None
            noise = max([x for x in (rr, cc) if x is not None], default=None)
            verdict = ''
            if noise is not None and k not in ('draws_pf', 'actors'):
                verdict = '*' if abs(ch) > 2 * noise else ('?' if abs(ch) <= noise else '')
                if verdict == '*':
                    better = (ch < 0) if k in LOWER_IS_BETTER else (ch > 0)
                    verdict += ' better' if better else ' worse'
            elif k in ('draws_pf', 'actors') and abs(ch) > 3:
                verdict = 'WORKLOAD DIFFERS'
            f = lambda x: '-' if x is None else '%.1f' % x
            print('| %s | %s | %.2f | %.2f | %+.1f | %s | %s | %s | %s | %s |' % (
                sc, k, bm, cm, ch, ' / '.join(f(x) for x in bv), ' / '.join(f(x) for x in cv), f(rr), f(cc), verdict))
    print()
    print('verdict: * = change larger than twice the base noise; ? = inside the noise; blank = between. '
          'Workload rows (draws, actors) must agree within ~3 % for the comparison to be fair.')


if __name__ == '__main__':
    main()
