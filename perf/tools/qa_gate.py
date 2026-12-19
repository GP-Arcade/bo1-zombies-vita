#!/usr/bin/env python3
"""Regression gate: compare a candidate run against a baseline and say PASS, GAIN, WARN or FAIL.

  qa_gate.py BASE CAND [--map zombie_temple] [--window FROM-TO] [--out DIR] [--ledger perf/model/experiments.jsonl]

BASE and CAND are engine perf logs (perf_*.log / bo1_perf.log, .gz is fine) or analyze_perf.py output directories.
Optional --base-console / --cand-console: the Vita3K app console (app_console.txt) for the error scan.

Checks, in order:
  1. errors    new Com_ERROR, script errors, failed allocations or out-of-memory lines in the candidate -> FAIL
  2. finished  the BENCHMARK reached BENCH DONE (when the base did) -> FAIL if not
  3. fairness  same scenes, same zombie count (+-1.5), same resolution -> WARN if not (the numbers are not comparable)
  4. speed     predicted Vita fps per scene (vita_predict.py). A drop larger than the model error -> FAIL,
               a gain larger than it -> GAIN, otherwise PASS (no measurable change)
  5. memory    lowest free memory reported (avail_mb) drops by more than 4 MB -> WARN

Exit code: 0 PASS/GAIN, 1 WARN, 2 FAIL. The report (report.md, report.json) says what each check saw.
Predictions are a model of the user's Vita fitted on their BENCH logs; a real Vita run settles any close call.
"""
import argparse
import gzip
import json
import os
import re
import subprocess
import sys
import tempfile
import time

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import vita_predict as vp  # noqa: E402

ERR = re.compile(r'Com_ERROR|Sys_Error|script runtime error|script compile error|bad syntax|out of memory|'
                 r'failed to alloc|allocation failed|Could not find|ERROR: Bad', re.I)
NOISE = re.compile(r'is missing|missing asset|could not find sound|PLATFORM_DISCONNECTED_FROM_SERVER', re.I)  # the last is the quit


def opentext(p):
    return gzip.open(p, 'rt', errors='replace') if p.endswith('.gz') else open(p, errors='replace')


def analyse(src, work, tag):
    """Return (analysis dir, raw log path or None)."""
    if os.path.isdir(src):
        return src, None
    log = src
    if src.endswith('.gz'):
        log = os.path.join(work, tag + '_' + os.path.basename(src)[:-3])
        with gzip.open(src, 'rb') as f, open(log, 'wb') as g:
            g.write(f.read())
    if not src.endswith('.gz'):
        log = os.path.join(work, tag + '_' + os.path.basename(src))
        with open(src, 'rb') as f, open(log, 'wb') as g:
            g.write(f.read())
    out = os.path.join(work, os.path.basename(log) + '.analysis')
    cmd = [sys.executable, os.path.join(HERE, 'analyze_perf.py'), '--out', out, log]
    r = subprocess.run(cmd, capture_output=True, text=True)
    if not os.path.exists(os.path.join(out, 'frameperf.csv')):
        r = subprocess.run(cmd[:2] + ['--no-timeline'] + cmd[2:], capture_output=True, text=True)
    if not os.path.exists(os.path.join(out, 'frameperf.csv')):
        sys.exit('analyze_perf.py failed on %s:\n%s' % (src, r.stderr[-2000:]))
    return out, log


def errors(paths):
    seen = {}
    for p in paths:
        if not p or not os.path.exists(p):
            continue
        with opentext(p) as f:
            for line in f:
                if ERR.search(line) and not NOISE.search(line):
                    key = re.sub(r'^\[[^\]]*\]\s*', '', line.strip())[:160]
                    key = re.sub(r'\d+(\.\d+)?', '#', key)
                    seen[key] = seen.get(key, 0) + 1
    return seen


def finished(paths):
    for p in paths:
        if p and os.path.exists(p):
            with opentext(p) as f:
                if any('BENCH DONE' in line for line in f):
                    return True
    return False


def min_avail(run):
    import csv
    v = []
    for r in csv.DictReader(open(os.path.join(run, 'frameperf.csv'))):
        try:
            a = json.loads(r.get('avail_mb') or '[]')
            v += [x for x in (a if isinstance(a, list) else [a]) if x]
        except ValueError:
            pass
    return min(v) if v else None


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument('base'); ap.add_argument('cand')
    ap.add_argument('--map'); ap.add_argument('--window')
    ap.add_argument('--base-console'); ap.add_argument('--cand-console')
    ap.add_argument('--out', default=None); ap.add_argument('--ledger'); ap.add_argument('--label', default='')
    a = ap.parse_args()
    work = tempfile.mkdtemp(prefix='qa_gate_')
    out = a.out or work
    os.makedirs(out, exist_ok=True)
    m = vp.load_model()
    band = vp.band(m)
    bdir, blog = analyse(a.base, work, 'base')
    cdir, clog = analyse(a.cand, work, 'cand')
    frm, to = vp.parse_window(a.window)
    checks = []

    def add(name, status, detail):
        checks.append(dict(check=name, status=status, detail=detail))

    eb = errors([blog, a.base_console]); ec = errors([clog, a.cand_console])
    new = {k: v for k, v in ec.items() if k not in eb}
    add('errors', 'FAIL' if new else 'PASS',
        ('new in candidate: ' + '; '.join('%s (x%d)' % kv for kv in list(new.items())[:6])) if new
        else 'no new error lines (%d known in both)' % len(ec))

    fb = finished([blog, a.base_console]); fc = finished([clog, a.cand_console])
    if fb or fc:
        add('finished', 'PASS' if fc else 'FAIL', 'candidate reached BENCH DONE' if fc else 'candidate stopped early')

    wb = vp.windows(bdir, frm, to); wc = vp.windows(cdir, frm, to)
    gb = vp.scene_groups(wb, frm); gc = vp.scene_groups(wc, frm)
    sb = vp.guess_source(bdir); sc = vp.guess_source(cdir)
    fair = []
    if set(gb) != set(gc):
        fair.append('scenes differ: %s vs %s' % (sorted(gb), sorted(gc)))
    if wb and wc and wb[0]['res'] != wc[0]['res']:
        fair.append('resolution %d vs %d' % (wb[0]['res'], wc[0]['res']))
    if sb != sc:
        fair.append('one run is Vita3K, the other a Vita')
    speed = []
    for k in list(vp.SCENES) + ['window']:
        if k in gb and k in gc:
            x = vp.summarize(m, gb[k], a.map, sb); y = vp.summarize(m, gc[k], a.map, sc)
            unfair = abs(x['actors'] - y['actors']) > 1.5
            if unfair:
                fair.append('%s: zombies %.1f vs %.1f (left out of the speed verdict)' % (k, x['actors'], y['actors']))
            ch = (y['pred_fps'] - x['pred_fps']) / x['pred_fps'] * 100
            speed.append(dict(scene=k, base_fps=round(x['pred_fps'], 1), cand_fps=round(y['pred_fps'], 1),
                              change_pct=round(ch, 1),
                              draws_pct=round((y['draws'] - x['draws']) / x['draws'] * 100, 1) if x['draws'] else 0,
                              tris_pct=round((y['ktris'] - x['ktris']) / x['ktris'] * 100, 1) if x['ktris'] else 0,
                              fair=not unfair))
    add('fairness', 'WARN' if fair else 'PASS', '; '.join(fair) or 'same scenes, zombies and resolution')
    judged = [s for s in speed if s['fair']]
    if judged:
        worst = min(s['change_pct'] for s in judged); best = max(s['change_pct'] for s in judged)
        st = 'FAIL' if worst < -band else ('GAIN' if best > band else 'PASS')
        add('speed', st, 'predicted Vita fps change %+.1f %% to %+.1f %% (model error +-%.1f %%)' % (worst, best, band))
    else:
        add('speed', 'WARN', 'no common scenes to compare')
    mb = min_avail(bdir); mc = min_avail(cdir)
    if mb is not None and mc is not None:
        add('memory', 'WARN' if mc < mb - 4 else 'PASS', 'lowest free memory %s MB -> %s MB' % (mb, mc))

    order = {'FAIL': 3, 'WARN': 2, 'GAIN': 1, 'PASS': 0}
    verdict = max((c['status'] for c in checks), key=lambda s: order[s])
    if verdict == 'GAIN' and any(c['status'] == 'WARN' for c in checks):
        verdict = 'WARN'
    rep = dict(verdict=verdict, base=a.base, cand=a.cand, map=a.map, checks=checks, speed=speed,
               model_error_pct=band, time=time.strftime('%Y-%m-%d %H:%M:%S'), label=a.label)
    json.dump(rep, open(os.path.join(out, 'report.json'), 'w'), indent=2)
    lines = ['# QA gate: %s' % verdict, '', 'Base: `%s`  ' % a.base, 'Candidate: `%s`  ' % a.cand,
             'Map offset: %s. Predicted Vita fps from the game counters; model error about +-%.1f %%.' % (a.map or 'none', band),
             '', '| check | status | detail |', '|---|---|---|']
    lines += ['| %s | %s | %s |' % (c['check'], c['status'], c['detail']) for c in checks]
    if speed:
        lines += ['', '| scene | base fps | cand fps | change | draws | tris |', '|---|---|---|---|---|---|']
        lines += ['| %s | %.1f | %.1f | %+.1f %% | %+.1f %% | %+.1f %% |' % (s['scene'], s['base_fps'], s['cand_fps'],
                  s['change_pct'], s['draws_pct'], s['tris_pct']) for s in speed]
    open(os.path.join(out, 'report.md'), 'w').write('\n'.join(lines) + '\n')
    print('\n'.join(lines))
    if a.ledger:
        with open(a.ledger, 'a') as f:
            f.write(json.dumps(dict(time=rep['time'], label=a.label, verdict=verdict, map=a.map,
                                    base=os.path.basename(a.base), cand=os.path.basename(a.cand), speed=speed)) + '\n')
    sys.exit({'PASS': 0, 'GAIN': 0, 'WARN': 1, 'FAIL': 2}[verdict])


if __name__ == '__main__':
    main()
