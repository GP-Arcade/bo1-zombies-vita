#!/usr/bin/env python3
"""Self-test for vita_predict.py and qa_gate.py on the stored captures (no game data needed).

Checks: the model reproduces the Vita's measured fps from Vita3K counters within 5 % on average; a run compared with
itself gives PASS; the same run with 20 % more draws in every window gives FAIL; a Vita3K run with the zombie
counter missing is flagged as unfair. Exit 0 when every check holds.
"""
import csv
import os
import shutil
import subprocess
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
PY = sys.executable
fails = 0


def run(args):
    return subprocess.run([PY] + args, capture_output=True, text=True, cwd=ROOT)


def check(name, ok, detail=''):
    global fails
    print('%-48s %s %s' % (name, 'ok' if ok else 'FAILED', detail))
    fails += 0 if ok else 1


r = run([os.path.join(HERE, 'vita_predict.py'), 'validate'])
line = [x for x in r.stdout.splitlines() if x.startswith('end-to-end')]
mean = float(line[0].split('mean ')[1].split(' %')[0]) if line else 99
check('Vita3K counters -> Vita fps, mean error < 5 %', r.returncode == 0 and mean < 5, line[0] if line else r.stderr[-300:])

hw = os.path.join(ROOT, 'captures', '2026-12-08_exp1', 'analysis')
r = run([os.path.join(HERE, 'qa_gate.py'), hw, hw])
check('run against itself -> PASS', r.returncode == 0 and 'QA gate: PASS' in r.stdout, r.stdout.splitlines()[0] if r.stdout else r.stderr[-300:])

tmp = tempfile.mkdtemp(prefix='selftest_predict_')
heavy = os.path.join(tmp, 'heavy')
shutil.copytree(hw, heavy)
rows = list(csv.DictReader(open(os.path.join(hw, 'frameperf.csv'))))
with open(os.path.join(heavy, 'frameperf.csv'), 'w', newline='') as f:
    w = csv.DictWriter(f, fieldnames=rows[0].keys())
    w.writeheader()
    for x in rows:
        try:
            x['c_gxm_drawn'] = str(int(float(x['c_gxm_drawn']) * 1.2))
        except ValueError:
            pass
        w.writerow(x)
r = run([os.path.join(HERE, 'qa_gate.py'), hw, heavy])
check('20 % more draws -> FAIL', r.returncode == 2 and 'QA gate: FAIL' in r.stdout, r.stdout.splitlines()[0] if r.stdout else '')

p0 = os.path.join(ROOT, 'captures', 'vita3k', '2026-12-08', 'chk_P0', 'perf_p0.log.gz')
p1 = os.path.join(ROOT, 'captures', 'vita3k', '2026-12-08', 'chk_P1', 'perf_p1.log.gz')
if os.path.exists(p0) and os.path.exists(p1):
    r = run([os.path.join(HERE, 'qa_gate.py'), p0, p1])
    check('missing zombie counter -> WARN (unfair)', r.returncode == 1 and 'zombies 0.0' in r.stdout, '')
shutil.rmtree(tmp, ignore_errors=True)
print('ALL OK' if not fails else '%d FAILED' % fails)
sys.exit(1 if fails else 0)
