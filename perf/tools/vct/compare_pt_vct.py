"""Test and compare pt_bake (path tracing) against vct_bake (voxel cone tracing) on the original synthetic scenes.
Everything is PC-side; no game data is used.

Usage: compare_pt_vct.py <vct_bake binary> <pt_bake binary> <output dir> [--quick]
Writes into <output dir>: results.md (all tables), convergence.png, cornell_*.png view montages, and the bake files.

VCT runs with the calibrated candidate flags of VCT_FIXES.md (directional opacity, mip bias -1, AO fixes) and its
bounce is multiplied by scale_b = 1.75, the factor that made it match a Monte Carlo reference in that write-up.
pt_bake's bounce needs no factor (scale_b = 1): it is the reference quantity itself."""
import json, os, subprocess, sys, time
import numpy as np
from PIL import Image, ImageDraw, ImageFont
here = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, here)
from bake_stats import load_out, quad_mean, interior
from render_view import render

VCT_CAL = dict(VCT_SPOT='1', VCT_SINGLE='1', VCT_DIROPAC='1', VCT_INJFRONT='1', VCT_AOSELF='1', VCT_LODBIAS='-1',
               VCT_AONOFF='0.5', VCT_AOT0='0.25', VCT_AOGAMMA='2')
SCALE_B_VCT = 1.75

def run(cmd, env=None):
    e = dict(os.environ); e.update(env or {}); t = time.time()
    r = subprocess.run(cmd, env=e, capture_output=True, text=True)
    if r.returncode: raise SystemExit('failed: %s\n%s' % (' '.join(cmd), r.stderr))
    return time.time() - t, r.stderr

def main():
    vct, pt, od = sys.argv[1:4]; quick = '--quick' in sys.argv; os.makedirs(od, exist_ok=True)
    P = lambda *a: os.path.join(od, *a); md = []
    for s in ('furnace', 'open', 'tworoom', 'cornell', 'blocks'):
        run([sys.executable, os.path.join(here, 'make_test_scene.py'), s, P(s + '.bin'), '16' if s == 'blocks' else '8'])
    def vbake(s, extra=None, name=None):
        env = dict(VCT_CAL); env.update(extra or {}); o = P(name or 'vct_%s.out' % s)
        t, log = run([vct, P(s + '.bin'), o, '20', '0.4', '1500', '160'], env); return o, t
    def pbake(s, spp, bounces, seed=1, qmc=1, name=None, extra=None):
        o = P(name or 'pt_%s_%d_b%d.out' % (s, spp, bounces)); env = dict(PT_SPP=str(spp), PT_BOUNCES=str(bounces), PT_SEED=str(seed), PT_QMC=str(qmc)); env.update(extra or {})
        t, log = run([pt, P(s + '.bin'), o, '0.4', '1500', '160'], env); return o, t
    meta = {s: json.load(open(P(s + '.bin.json'))) for s in ('furnace', 'open', 'tworoom', 'cornell')}
    def qm(out, s, key, name, sb=1.0):
        pg = load_out(out)[0]; q = [x for x in meta[s]['quads'] if x['name'] == name][0]; v = quad_mean(pg[key], q['rect'])
        return (np.mean(v) if np.ndim(v) else v) * (sb if key == 'B' else 1.0)

    # ---- 1. exact answers
    a = 0.4
    md += ['## 1. Test cases with a known answer', '', 'Albedo 0.4 everywhere. B is the bounce light in the same units as the direct term D.', '',
           '| case | exact | path tracer | VCT (calibrated, x1.75) |', '|---|---|---|---|']
    vf, _ = vbake('furnace'); p1, _ = pbake('furnace', 256, 1); p3, _ = pbake('furnace', 256, 3); p8, _ = pbake('furnace', 256, 64, extra=dict(PT_RRSTART='2'))
    walls = [x['name'] for x in meta['furnace']['quads']]
    mean = lambda o, sb=1.0: np.mean([qm(o, 'furnace', 'B', w, sb) for w in walls])
    md.append('| closed room, every wall D = 1: one bounce | %.3f | %.3f (1 bounce) | %.3f |' % (a, mean(p1), mean(vf, SCALE_B_VCT)))
    md.append('| same room, three bounces | %.3f | %.3f (3 bounces) | (VCT bakes one bounce) |' % (a + a * a + a ** 3, mean(p3)))
    md.append('| same room, all bounces a/(1-a) | %.3f | %.3f (64 bounces, Russian roulette) | |' % (a / (1 - a), mean(p8)))
    vo, _ = vbake('open'); po, _ = pbake('open', 256, 3)
    md.append('| open floor, nothing above: AO | 1.000 | %.3f | %.3f |' % (qm(po, 'open', 'AO', 'floor'), qm(vo, 'open', 'AO', 'floor')))
    vt, _ = vbake('tworoom'); ptw, _ = pbake('tworoom', 256, 3)
    bq = [x['name'] for x in meta['tworoom']['quads'] if x['name'].startswith('B_')]
    worst = lambda o, sb: max(qm(o, 'tworoom', 'B', n, sb) for n in bq)
    lit_ref = qm(ptw, 'tworoom', 'B', 'A_floor')
    md.append('| dark room behind a 16-unit wall: brightest wall\'s bounce (leak) | 0.000 | %.3f | %.3f (%.0f%% of the lit room\'s floor) |' % (
        worst(ptw, 1.0), worst(vt, SCALE_B_VCT), 100 * worst(vt, SCALE_B_VCT) / max(qm(vt, 'tworoom', 'B', 'A_floor', SCALE_B_VCT), 1e-6)))
    md.append('')

    # ---- 2. convergence on the cornell scene against a 4096-sample reference with another seed
    ref, tref = pbake('cornell', 1024 if quick else 4096, 1, seed=777, name='pt_cornell_ref_b1.out')
    R = load_out(ref)[0]; cov = R['cov'].copy()
    for q in meta['cornell']['quads']:               # score chart interiors only (edge texels mix two charts in the lookup)
        pass
    mask = np.zeros_like(cov)
    for q in meta['cornell']['quads']: ys, xs = interior(q['rect']); mask[ys, xs] = True
    mask &= cov
    rmse = lambda o, sb=1.0: float(np.sqrt(np.mean(((load_out(o)[0]['B'] * sb - R['B'])[mask]) ** 2)))
    spps = [1, 4, 16, 64, 256] if not quick else [1, 4, 16, 64]
    conv = {}
    for qmc in (1, 0):
        conv[qmc] = []
        for s in spps:
            o, t = pbake('cornell', s, 1, seed=3, qmc=qmc, name='pt_cornell_%d_q%d.out' % (s, qmc)); conv[qmc].append((s, rmse(o), t))
    vc, tvc = vbake('cornell'); e_vct = rmse(vc, SCALE_B_VCT)
    refmean = float(np.mean(R['B'][mask]))
    md += ['## 2. Noise against sample count (cornell-style room, one bounce)', '',
           'Error = root mean square difference of B per texel against a %d-sample path trace with another seed (mean B there %.3f).' % (1024 if quick else 4096, refmean), '',
           '| samples per texel | error, low-discrepancy (R2) | error, plain random | bake time (R2) |', '|---|---|---|---|']
    for i, s in enumerate(spps):
        md.append('| %d | %.4f | %.4f | %.2f s |' % (s, conv[1][i][1], conv[0][i][1], conv[1][i][2]))
    md += ['', 'VCT (calibrated, x1.75) against the same reference: error %.4f. VCT has no noise, so this is all bias (blockiness and leaks).' % e_vct, '']
    plot_convergence(conv, e_vct, P('convergence.png'))

    # ---- 3. views
    cam = dict(cam=(0, -245, 200), at=(0, 100, 150), fov=70, size=(400, 300))
    p16, _ = pbake('cornell', 16, 1, name='pt_cornell_16_b1.out'); p256, _ = pbake('cornell', 256, 1, name='pt_cornell_256_b1.out')
    p3b, _ = pbake('cornell', 256, 3, name='pt_cornell_256_b3.out')
    rows = []
    for part, ex in (('light', 3.0), ('bounce', 12.0), ('ao', 1.0)):
        ims = [render(P('cornell.bin'), vc, SCALE_B_VCT, 0, part, exposure=ex, **cam)]
        ims += [render(P('cornell.bin'), o, 1.0, 0, part, exposure=ex, **cam) for o in (p16, p256, ref)]
        rows.append(ims)
    labels = ['VCT (calibrated)', 'path traced, 16 samples', 'path traced, 256 samples', 'reference, %d samples' % (1024 if quick else 4096)]
    montage(rows, labels, ['texel light D + B', 'bounce B only (brightened)', 'AO (white = open)'], P('cornell_vct_vs_pt.png'))
    montage([[render(P('cornell.bin'), o, 1.0, 0, 'bounce', exposure=12.0, **cam) for o in (p256, p3b)]], ['1 bounce (what VCT bakes)', '3 bounces'], ['bounce B only (brightened)'], P('cornell_bounces.png'))

    # ---- 4. timing on a bigger scene
    vb_, tv = vbake('blocks'); tp = {}
    for s, b in ((16, 1), (64, 1), (64, 3)) if not quick else ((16, 1),):
        _, tp[(s, b)] = pbake('blocks', s, b)
    pgb = load_out(vb_)[0]; ntex = int(pgb['cov'].sum())
    md += ['## 3. Bake time (blocks scene: %d lightmap texels, 15,002 triangles; %d CPU threads here)' % (ntex, os.cpu_count()), '',
           '| baker | time |', '|---|---|', '| VCT (calibrated) | %.1f s |' % tv]
    for (s, b), t in tp.items(): md.append('| path traced, %d samples, %d bounce%s | %.1f s |' % (s, b, '' if b == 1 else 's', t))
    md.append('')
    open(P('results.md'), 'w').write('\n'.join(md)); print('\n'.join(md))

def font(sz):
    for f in ('/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf', 'C:/Windows/Fonts/arial.ttf'):
        if os.path.exists(f): return ImageFont.truetype(f, sz)
    return ImageFont.load_default()

def montage(rows, labels, rowlabels, path):
    h, w = rows[0][0].shape[:2]; pad, top, left = 6, 26, 0
    img = Image.new('RGB', (len(rows[0]) * (w + pad) + pad, len(rows) * (h + top) + pad), (24, 24, 24)); d = ImageDraw.Draw(img); f = font(14)
    for r, row in enumerate(rows):
        for c, im in enumerate(row):
            x, y = pad + c * (w + pad), r * (h + top) + top
            img.paste(Image.fromarray(im), (x, y)); d.text((x + 4, y - 20), labels[c] + ('' if not rowlabels else ' - ' + rowlabels[r]), fill=(230, 230, 230), font=f)
    img.save(path)

def plot_convergence(conv, e_vct, path):
    W, H, L, B, T, R = 640, 400, 70, 50, 30, 20; img = Image.new('RGB', (W, H), (255, 255, 255)); d = ImageDraw.Draw(img); f = font(13)
    xs = [s for s, _, _ in conv[1]]; ys = [e for k in conv for _, e, _ in conv[k]] + [e_vct]
    lx0, lx1 = np.log2(min(xs)), np.log2(max(xs)); ly0, ly1 = np.log10(min(ys)) - 0.1, np.log10(max(ys)) + 0.1
    X = lambda s: L + (np.log2(s) - lx0) / (lx1 - lx0) * (W - L - R); Y = lambda e: T + (ly1 - np.log10(e)) / (ly1 - ly0) * (H - T - B)
    d.line([(L, T), (L, H - B), (W - R, H - B)], fill=(0, 0, 0))
    for s in xs: d.text((X(s) - 6, H - B + 6), str(s), fill=(0, 0, 0), font=f)
    for e in (0.001, 0.003, 0.01, 0.03, 0.1, 0.3):
        if ly0 <= np.log10(e) <= ly1: d.line([(L - 4, Y(e)), (W - R, Y(e))], fill=(225, 225, 225)); d.text((8, Y(e) - 7), '%g' % e, fill=(0, 0, 0), font=f)
    cols = {1: (37, 99, 235), 0: (217, 119, 6)}
    for k, nm in ((1, 'path traced, R2 low-discrepancy'), (0, 'path traced, plain random')):
        pts = [(X(s), Y(e)) for s, e, _ in conv[k]]; d.line(pts, fill=cols[k], width=3)
        for p in pts: d.ellipse([p[0] - 4, p[1] - 4, p[0] + 4, p[1] + 4], fill=cols[k])
    s0, e0, _ = conv[0][0]; d.line([(X(s0), Y(e0)), (X(xs[-1]), Y(e0 / np.sqrt(xs[-1] / s0)))], fill=(150, 150, 150), width=1)
    d.line([(L, Y(e_vct)), (W - R, Y(e_vct))], fill=(220, 38, 38), width=2)
    d.text((L + 10, Y(e_vct) - 18), 'VCT (calibrated): bias, does not fall with samples', fill=(220, 38, 38), font=f)
    d.text((L + 10, T - 22), 'error of bounce B vs reference (log) against samples per texel (log); grey = 1/sqrt(N)', fill=(0, 0, 0), font=f)
    yy = H - B - 46
    for k, nm in ((1, 'path traced, R2 low-discrepancy'), (0, 'path traced, plain random')):
        d.line([(W - 260, yy + 7), (W - 236, yy + 7)], fill=cols[k], width=3); d.text((W - 230, yy), nm, fill=(0, 0, 0), font=f); yy += 18
    img.save(path)

if __name__ == '__main__':
    main()
