#!/usr/bin/env python3
"""Compare two analysed captures (analyze_perf.py output folders), scene by scene.

Usage: python3 compare_runs.py <baseline analysis dir> <candidate analysis dir> [--cand-group "ab A"] [--base-group "all cycles"]
Prints a markdown table: fps, frame ms p50/p99, frames over 33 ms, GPU pixel ms, server ms, thread CPU, and the
change; plus the baseline's cycle-to-cycle fps spread so a change can be judged against run-to-run noise.
"""
import argparse, json, os, statistics

SCENES = ['idle', 'sweep', 'horde', 'hordesw']


def load(d):
    return (json.load(open(os.path.join(d, 'summary.json'))), json.load(open(os.path.join(d, 'summary_extra.json'))))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('base')
    ap.add_argument('cand')
    ap.add_argument('--base-group', default='all cycles')
    ap.add_argument('--cand-group', default='all cycles')
    a = ap.parse_args()
    bs, bx = load(a.base)
    cs, cx = load(a.cand)
    print('| scene | fps base | fps cand | change | p50 ms base / cand | p99 ms base / cand | >33 ms %% base / cand | '
          'GPU pixel ms base / cand | server ms max base / cand | main / server CPU %% base / cand | base cycle spread |')
    print('|---|---|---|---|---|---|---|---|---|---|---|')
    for sc in SCENES:
        kb, kc = '%s/%s' % (a.base_group, sc), '%s/%s' % (a.cand_group, sc)
        if kb not in bs or kc not in cs:
            continue
        b, c, eb, ec = bs[kb], cs[kc], bx.get(kb, {}), cx.get(kc, {})
        cyc = [bs['cycle %d/%s' % (i, sc)]['fps_mean'] for i in (1, 2, 3) if 'cycle %d/%s' % (i, sc) in bs]
        spread = 100.0 * (max(cyc) - min(cyc)) / statistics.mean(cyc) if len(cyc) > 1 else float('nan')
        f = lambda x: '-' if x is None else '%.1f' % x
        thr = lambda e: '%s / %s' % (f(e.get('threads', [None] * 3)[0]), f(e.get('threads', [None] * 3)[2]))
        print('| %s | %.1f | %.1f | %+.1f %% | %.1f / %.1f | %.1f / %.1f | %.1f / %.1f | %s / %s | %s / %s | %s -> %s | %.1f %% |' % (
            sc, b['fps_mean'], c['fps_mean'], 100.0 * (c['fps_mean'] / b['fps_mean'] - 1),
            b['ms_p50_median'], c['ms_p50_median'], b['ms_p99_median'], c['ms_p99_median'],
            b['over33_pct'], c['over33_pct'], f(eb.get('gpu_pix')), f(ec.get('gpu_pix')),
            f(eb.get('sv')), f(ec.get('sv')), thr(eb), thr(ec), spread))


if __name__ == '__main__':
    main()
