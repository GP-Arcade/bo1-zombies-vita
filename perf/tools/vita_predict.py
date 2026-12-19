#!/usr/bin/env python3
"""Predict PS Vita frame rate from the game's own per-frame counters (draws, triangles, zombies).

Why: Vita3K timings do not track the Vita (the emulator's slowdown changes from scene to scene, 1.8x to 2.5x on
Kino), so emulator fps can't be throttled into a stand-in for the hardware. The game's counters, though, come out
within about 3 % of the hardware's in the same scene. This tool fits frame time against those counters on the
user's real BENCH captures, then turns counters from any run (Vita3K or Vita) into a predicted Vita fps.

  vita_predict.py fit                     fit on every hardware capture in perf/captures/*/analysis/frameperf.csv
  vita_predict.py validate                Vita3K counters -> predicted Vita fps, checked against measured Vita fps
  vita_predict.py calibrate MAP FPS RUN   anchor a map to a frame rate measured on the Vita (RUN = analysis dir)
  vita_predict.py predict RUN [--map M]   predicted Vita fps per scene for one run
  vita_predict.py compare A B [--map M]   predicted fps change from run A to run B, with the counter changes

RUN is an analyze_perf.py output directory (it has frameperf.csv). Scenes: the BENCHMARK phases (idle, sweep,
horde, hordefull, hordesw) or, for free play / scans, --window FROM-TO in level ms.

What it can't see: pixel work that draws and triangles don't count (resolution, overdraw from transparent effects,
heavier shaders), memory or loading stalls, and CPU work other than zombies. Changes of that kind need the short
Vita check in perf/PREDICTION.md.
"""
import argparse
import csv
import glob
import json
import math
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
MODEL = os.path.join(ROOT, 'model', 'vita_model.json')
SCENES = ('idle', 'sweep', 'horde', 'hordefull', 'hordesw')
SOFT = 0.5  # ms, width of the soft maximum between the GPU and CPU lines


def windows(run, frm=None, to=None):
    """Per-window counters from an analyze_perf.py output directory (or a frameperf.csv path)."""
    path = run if run.endswith('.csv') else os.path.join(run, 'frameperf.csv')
    settings = ''
    for f in ('summary.md', 'summary.json'):
        mpath = os.path.join(os.path.dirname(path), f)
        if os.path.exists(mpath):
            settings += open(mpath, errors='replace').read(20000)
    res = 960  # the game's default
    for r in ('640', '720', '960'):
        if 'bo1_vita_res ' + r in settings:
            res = int(r)
    out = []
    for r in csv.DictReader(open(path)):
        try:
            n = float(r['frames']); fps = float(r['fps']); lt = float(r['level_time'] or -1)
            d = float(r['c_gxm_drawn']) / n
            t = float(r.get('c_heavy_tris') or 0) / 1000.0
            a = float(r.get('sv_actors') or 0)
        except (ValueError, KeyError, ZeroDivisionError):
            continue
        if n < 30 or lt < 0:
            continue
        if frm is not None and not (frm <= lt <= to):
            continue
        hw_ms = 1000.0 / fps if fps > 0 else None
        out.append(dict(scene=r.get('phase') or '', cycle=r.get('cycle') or '', lt=lt, frames=n, fps=fps,
                        ms=hw_ms, draws=d, ktris=t, actors=a, res=res))
    return out


def predict_ms(p, w, offset=0.0, scale=1.0):
    d = w['draws'] * scale; t = w['ktris'] * scale
    gpu = p['g0'] + p['g1'] * d + p['g2'] * t + p['g3'] * (1 if w['res'] >= 960 else 0) + offset
    cpu = p['c0'] + p['c1'] * w['actors'] + p['c2'] * d
    hi = max(gpu, cpu)
    return hi + SOFT * math.log(math.exp((gpu - hi) / SOFT) + math.exp((cpu - hi) / SOFT))


def hardware_captures():
    caps = sorted(glob.glob(os.path.join(ROOT, 'captures', '20*', 'analysis', 'frameperf.csv')))
    return [c for c in caps if '/vita3k/' not in c]


def train_rows(caps):
    rows = []
    for c in caps:
        for w in windows(c):
            # skip loading, the zombie clear at each cycle start and unlabelled transition windows
            if w['lt'] < 20000 or w['scene'] not in SCENES or w['fps'] < 5:
                continue
            w['cap'] = os.path.basename(os.path.dirname(os.path.dirname(c)))
            rows.append(w)
    return rows


def fit_params(rows):
    from scipy.optimize import least_squares
    names = ['g0', 'g1', 'g2', 'g3', 'c0', 'c1', 'c2']

    def resid(v):
        p = dict(zip(names, v))
        return [predict_ms(p, w) - w['ms'] for w in rows]
    v = least_squares(resid, [17, 0.02, 0, 0, 7, 0.5, 0.02]).x
    return dict(zip(names, (float(x) for x in v)))


def err_stats(p, rows, offset=0.0, scale=1.0):
    e = [abs(1000 / predict_ms(p, w, offset, scale) - w['fps']) / w['fps'] * 100 for w in rows]
    e.sort()
    return dict(n=len(e), mean_pct=round(sum(e) / len(e), 2), p90_pct=round(e[int(0.9 * (len(e) - 1))], 2))


def load_model():
    if not os.path.exists(MODEL):
        sys.exit('No model yet: run vita_predict.py fit')
    return json.load(open(MODEL))


def save_model(m):
    os.makedirs(os.path.dirname(MODEL), exist_ok=True)
    with open(MODEL, 'w') as f:
        json.dump(m, f, indent=2, sort_keys=True)
        f.write('\n')


def cmd_fit(a):
    caps = hardware_captures()
    rows = train_rows(caps)
    if len(rows) < 20:
        sys.exit('Not enough hardware windows (%d)' % len(rows))
    p = fit_params(rows)
    m = load_model() if os.path.exists(MODEL) else {}
    m.update(params=p, trained_on=[os.path.relpath(c, ROOT) for c in caps], train_error=err_stats(p, rows))
    # hold one capture out at a time (only meaningful when every capture shares the settings the model varies)
    held = {}
    for cap in sorted(set(r['cap'] for r in rows)):
        tr = [r for r in rows if r['cap'] != cap]; te = [r for r in rows if r['cap'] == cap]
        if len({r['res'] for r in tr}) < len({r['res'] for r in rows}):
            held[cap] = 'skipped: the other captures lack its resolution'
            continue
        held[cap] = err_stats(fit_params(tr), te)
    # and one BENCHMARK cycle out at a time, across all captures (the cycles repeat the same scenes)
    for cyc in sorted(set(r['cycle'] for r in rows)):
        tr = [r for r in rows if r['cycle'] != cyc]; te = [r for r in rows if r['cycle'] == cyc]
        if tr and te:
            held['cycle ' + str(cyc)] = err_stats(fit_params(tr), te)
    m['holdout_error'] = held
    m.setdefault('v3k_scale', 1.0)
    m.setdefault('map_offsets_ms', {})
    save_model(m)
    print(json.dumps({k: m[k] for k in ('params', 'train_error', 'holdout_error')}, indent=2))


def scene_groups(ws, frm=None):
    if frm is not None:
        return {'window': ws}
    g = {}
    for w in ws:
        if w['scene'] in SCENES and w['lt'] >= 20000:
            g.setdefault(w['scene'], []).append(w)
    return g


def mean(ws, k):
    return sum(w[k] for w in ws) / len(ws)


def summarize(m, ws, mp, source):
    p = m['params']; off = m['map_offsets_ms'].get(mp, {}).get('ms', 0.0) if mp else 0.0
    sc = m.get('v3k_scale', 1.0) if source == 'vita3k' else 1.0
    pred = [1000 / predict_ms(p, w, off, sc) for w in ws]
    return dict(windows=len(ws), pred_fps=sum(pred) / len(pred), draws=mean(ws, 'draws'), ktris=mean(ws, 'ktris'),
                actors=mean(ws, 'actors'), run_fps=mean(ws, 'fps'))


def guess_source(run):
    text = ''
    for f in ('summary.md', 'metadata.json'):
        pth = os.path.join(run, f)
        if os.path.exists(pth):
            text += open(pth, errors='replace').read(4000)
    # the Vita starts the GPU at a low clock and the game raises it (41 or 111 -> 222 MHz); Vita3K reports 222 -> 222
    return 'vita3k' if 'gpu 222 -> 222' in text else 'hardware'


def band(m):
    e = [v['mean_pct'] for v in m.get('holdout_error', {}).values() if isinstance(v, dict)]
    e.append(m.get('pipeline_error', {}).get('mean_pct', 0))
    return max(e + [m['train_error']['mean_pct']])


def parse_window(s):
    if not s:
        return None, None
    a, b = s.split('-')
    return float(a), float(b)


def cmd_predict(a):
    m = load_model(); frm, to = parse_window(a.window)
    src = a.source or guess_source(a.run)
    g = scene_groups(windows(a.run, frm, to), frm)
    b = band(m)
    print('source %s, map offset %s, typical error +-%.1f %%' % (src, a.map or 'none', b))
    print('%-10s %4s %8s %8s %7s %9s %10s' % ('scene', 'win', 'draws', 'ktris', 'zombies', 'run fps', 'Vita fps'))
    for k in list(SCENES) + ['window']:
        if k in g:
            s = summarize(m, g[k], a.map, src)
            print('%-10s %4d %8.0f %8.1f %7.1f %9.1f %10.1f' % (k, s['windows'], s['draws'], s['ktris'], s['actors'],
                                                                s['run_fps'], s['pred_fps']))


def cmd_compare(a):
    m = load_model(); frm, to = parse_window(a.window)
    ga = scene_groups(windows(a.a, frm, to), frm); gb = scene_groups(windows(a.b, frm, to), frm)
    sa = a.source or guess_source(a.a); sb = a.source or guess_source(a.b)
    print('A = %s (%s)\nB = %s (%s)' % (a.a, sa, a.b, sb))
    print('%-10s %9s %9s %8s %8s %8s %8s' % ('scene', 'A fps', 'B fps', 'change', 'draws', 'tris', 'zombies'))
    for k in list(SCENES) + ['window']:
        if k in ga and k in gb:
            x = summarize(m, ga[k], a.map, sa); y = summarize(m, gb[k], a.map, sb)
            pc = lambda u, v: (v - u) / u * 100 if u else 0.0
            flag = '  zombie count differs: unfair' if abs(y['actors'] - x['actors']) > 1.5 else ''
            print('%-10s %9.1f %9.1f %+7.1f%% %+7.1f%% %+7.1f%% %+8.1f%s' % (
                k, x['pred_fps'], y['pred_fps'], pc(x['pred_fps'], y['pred_fps']), pc(x['draws'], y['draws']),
                pc(x['ktris'], y['ktris']), y['actors'] - x['actors'], flag))
    print('A change smaller than about +-%.1f %% is within the model error.' % band(m))


def cmd_calibrate(a):
    m = load_model(); frm, to = parse_window(a.window)
    src = a.source or guess_source(a.run)
    ws = windows(a.run, frm, to)
    if frm is None:
        ws = [w for w in ws if w['scene'] == (a.scene or 'idle') and w['lt'] >= 20000]
    if not ws:
        sys.exit('No windows matched')
    p = m['params']; sc = m.get('v3k_scale', 1.0) if src == 'vita3k' else 1.0
    base = sum(predict_ms(p, w, 0.0, sc) for w in ws) / len(ws)
    target = 1000.0 / a.fps
    off = target - base
    m['map_offsets_ms'][a.map] = dict(ms=round(off, 3), fps=a.fps, run=os.path.relpath(a.run, ROOT) if a.run.startswith(ROOT) else a.run,
                                      window=a.window or a.scene or 'idle', model_fps_before=round(1000 / base, 2),
                                      note=a.note or '')
    save_model(m)
    print('%s: model said %.1f fps, the Vita measured %.1f fps; offset %+.2f ms per frame saved' % (
        a.map, 1000 / base, a.fps, off))


def cmd_validate(a):
    """The whole pipeline, end to end: Vita3K counters -> predicted Vita fps, against the Vita's measured fps."""
    m = load_model()
    pairs = [(os.path.join(ROOT, p[0]), os.path.join(ROOT, p[1])) for p in m.get('validation_pairs', [])]
    if a.pair:
        pairs = [tuple(a.pair)]
    if not pairs:
        sys.exit('No validation pairs (model "validation_pairs": [[vita3k_run, hardware_run], ...])')
    # Vita3K's counts run a few % low: fit one scale factor on the pairs, per scene means of draws and triangles
    num = den = 0.0
    tab = []
    for v, h in pairs:
        gv = scene_groups(windows(v)); gh = scene_groups(windows(h))
        for k in SCENES:
            if k in gv and k in gh:
                for key in ('draws', 'ktris'):
                    num += mean(gh[k], key) * mean(gv[k], key); den += mean(gv[k], key) ** 2
                tab.append((v, h, k, gv[k], gh[k]))
    scale = num / den if den else 1.0
    m['v3k_scale'] = round(scale, 4)
    p = m['params']; errs = []
    print('Vita3K counts x%.3f to match the hardware' % scale)
    print('%-10s %8s %8s %10s %10s %7s' % ('scene', 'v3k fps', 'Vita fps', 'predicted', 'draws v/h', 'error'))
    for v, h, k, wv, wh in tab:
        pred = sum(1000 / predict_ms(p, w, 0.0, scale) for w in wv) / len(wv)
        real = mean(wh, 'fps'); e = (pred - real) / real * 100; errs.append(abs(e))
        print('%-10s %8.1f %8.1f %10.1f %5.0f/%-4.0f %+6.1f%%' % (k, mean(wv, 'fps'), real, pred, mean(wv, 'draws'),
                                                                mean(wh, 'draws'), e))
    m['pipeline_error'] = dict(n=len(errs), mean_pct=round(sum(errs) / len(errs), 2), max_pct=round(max(errs), 2))
    save_model(m)
    print('end-to-end error: mean %.1f %%, worst %.1f %%' % (m['pipeline_error']['mean_pct'], m['pipeline_error']['max_pct']))


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sp = ap.add_subparsers(dest='cmd', required=True)
    sp.add_parser('fit')
    v = sp.add_parser('validate'); v.add_argument('--pair', nargs=2, metavar=('VITA3K_RUN', 'HW_RUN'))
    for name in ('predict', 'calibrate', 'compare'):
        s = sp.add_parser(name)
        if name == 'calibrate':
            s.add_argument('map'); s.add_argument('fps', type=float); s.add_argument('run')
            s.add_argument('--scene'); s.add_argument('--note')
        elif name == 'compare':
            s.add_argument('a'); s.add_argument('b'); s.add_argument('--map')
        else:
            s.add_argument('run'); s.add_argument('--map')
        s.add_argument('--window', help='level ms FROM-TO instead of the BENCHMARK scenes')
        s.add_argument('--source', choices=('vita3k', 'hardware'))
    a = ap.parse_args()
    dict(fit=cmd_fit, validate=cmd_validate, calibrate=cmd_calibrate, predict=cmd_predict, compare=cmd_compare)[a.cmd](a)


if __name__ == '__main__':
    main()
