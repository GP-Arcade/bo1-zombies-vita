import subprocess, re, itertools, os, sys, math
def run(env):
    e = dict(os.environ, VCT_DIROPAC='1', VCT_INJFRONT='1', VCT_AOSELF='1', **env)
    out = subprocess.run(['./t5b'], env=e, capture_output=True, text=True).stdout.splitlines()
    res = {'open': [], 'wall': [], 'corner': []}
    for ln in out:
        if ln.startswith('open floor') and 'noff 0.50 t0 0.25' in ln: key = 'open'
        elif ln.startswith('wall ') and 'noff 0.50 t0 0.25' in ln and 'weighting' not in ln: key = 'wall'
        elif ln.startswith('corner') and 'noff 0.50 t0 0.25' in ln: key = 'corner'
        else: continue
        for m in re.finditer(r'AO-occl ([\d.]+) \(truth ([\d.]+)\)', ln): res[key].append((float(m.group(1)), float(m.group(2))))
    r = {k: math.sqrt(sum((a - b) ** 2 for a, b in v) / len(v)) for k, v in res.items()}
    b = {k: sum(a - b for a, b in v) / len(v) for k, v in res.items()}
    return r, b
if __name__ == '__main__':
    base = {}
    r, b = run({}); print('original set (5,60,.577,.577,.25): rmse', {k: round(v, 3) for k, v in r.items()}, 'bias', {k: round(v, 3) for k, v in b.items()})
    rows = []
    for m, tilt, tr, tc, wc in itertools.product((5, 6, 8), (45, 55, 60, 65), (0.3, 0.45, 0.577), (0.3, 0.577), (0.2, 0.25, 0.3, 0.35)):
        r, b = run({'VCT_AOQ': '%d,%g,%g,%g,%g' % (m, tilt, tr, tc, wc)})
        rows.append((r['open'] + r['wall'] + r['corner'], m, tilt, tr, tc, wc, r, b))
    rows.sort(key=lambda x: x[0])
    for row in rows[:8]: print('score %.3f  m=%d tilt=%g tanRing=%g tanCentre=%g wc=%g | rmse %s | bias %s' % (row[0], row[1], row[2], row[3], row[4], row[5], {k: round(v, 3) for k, v in row[6].items()}, {k: round(v, 3) for k, v in row[7].items()}))
