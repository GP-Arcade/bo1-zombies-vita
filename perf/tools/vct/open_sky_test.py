"""Does the VCT baker's bounce stay right where the sky is open? (2026-12-19)

The x1.75 bounce scale of vct_bake.c was fitted in closed rooms (VCT_FIXES.md). Outdoor maps like Shangri-La are
mostly open to the sky, and on 2026-12-17 VCT's bounce came out far brighter there than the path tracer's. This test
builds rooms that go from closed to open, with a lit floor and unlit walls, bakes them with both bakers (one bounce,
albedo 0.4) and compares the walls' bounce. The path tracer at 1024 samples is the reference (unbiased; its own noise
is printed). No game data.

Usage: open_sky_test.py <vct_bake> <pt_bake> <out dir>
"""
import json
import os
import subprocess
import sys

import numpy as np

here = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, here)
from make_test_scene import Builder  # noqa: E402
from bake_stats import load_out, quad_mean  # noqa: E402
from compare_pt_vct import VCT_CAL, SCALE_B_VCT  # noqa: E402

LIT = (1, 1, 1)


def room(b, ceiling):
    """400 x 400 x 300 room, lit floor, unlit walls; ceiling: 'closed', 'slats' (half covered), 'open'"""
    x0, y0, z0, x1, y1, z1 = -200, -200, 0, 200, 200, 300
    b.quad('floor', (x0, y0, z0), (400, 0, 0), (0, 400, 0), (0, 0, 1), LIT)
    b.quad('xlo', (x0, y0, z0), (0, 400, 0), (0, 0, 300), (1, 0, 0))
    b.quad('xhi', (x1, y0, z0), (0, 400, 0), (0, 0, 300), (-1, 0, 0))
    b.quad('ylo', (x0, y0, z0), (400, 0, 0), (0, 0, 300), (0, 1, 0))
    b.quad('yhi', (x0, y1, z0), (400, 0, 0), (0, 0, 300), (0, -1, 0))
    if ceiling == 'closed':
        b.quad('ceil', (x0, y0, z1), (400, 0, 0), (0, 400, 0), (0, 0, -1))
    elif ceiling == 'slats':
        for i in range(5):  # 40-unit slats with 40-unit gaps
            b.quad('slat%d' % i, (x0 + 80 * i, y0, z1), (40, 0, 0), (0, 400, 0), (0, 0, -1))


def alley(b):
    """two 300-tall walls 160 apart along y, a lit ground strip between them, open ends and sky"""
    b.quad('floor', (-80, -400, 0), (160, 0, 0), (0, 800, 0), (0, 0, 1), LIT)
    b.quad('xlo', (-80, -400, 0), (0, 800, 0), (0, 0, 300), (1, 0, 0))
    b.quad('xhi', (80, -400, 0), (0, 800, 0), (0, 0, 300), (-1, 0, 0))


def wall_alone(b):
    """one wall standing on a big lit plain: half its view is lit ground, half is sky"""
    b.quad('floor', (-800, -800, 0), (1600, 0, 0), (0, 1600, 0), (0, 0, 1), LIT)
    b.quad('xlo', (0, -200, 0), (0, 400, 0), (0, 0, 300), (1, 0, 0))


def under_plain(t):
    """a closed, unlit room whose roof is the underside of a sunlit plain t units thick (t = 0: the plain's own
    triangles are the roof, as one-sided map geometry often is). Nothing lights the room: any bounce in it is leak."""
    def make(b):
        x0, y0, x1, y1, z1 = -200, -200, 200, 200, 300
        b.quad('floor', (x0, y0, 0), (400, 0, 0), (0, 400, 0), (0, 0, 1))
        b.quad('xlo', (x0, y0, 0), (0, 400, 0), (0, 0, 300), (1, 0, 0))
        b.quad('xhi', (x1, y0, 0), (0, 400, 0), (0, 0, 300), (-1, 0, 0))
        b.quad('ylo', (x0, y0, 0), (400, 0, 0), (0, 0, 300), (0, 1, 0))
        b.quad('yhi', (x0, y1, 0), (400, 0, 0), (0, 0, 300), (0, -1, 0))
        b.quad('ceil', (x0, y0, z1), (400, 0, 0), (0, 400, 0), (0, 0, -1))
        b.quad('plain', (-800, -800, z1 + t), (1600, 0, 0), (0, 1600, 0), (0, 0, 1), LIT)
        b.quad('tower', (300, -100, z1 + t), (0, 200, 0), (0, 0, 300), (-1, 0, 0))  # something for the plain to light
    return make


SCENES = [('closed room', lambda b: room(b, 'closed'), (-240, -240, -40, 240, 240, 340)),
          ('half-covered roof (slats)', lambda b: room(b, 'slats'), (-240, -240, -40, 240, 240, 340)),
          ('courtyard (no roof)', lambda b: room(b, 'open'), (-240, -240, -40, 240, 240, 340)),
          ('alley', alley, (-120, -440, -40, 120, 440, 340)),
          ('lone wall on a lit plain', wall_alone, (-840, -840, -40, 840, 840, 340))] + [
          ('room under a sunlit plain, roof %d thick' % t, under_plain(t), (-840, -840, -40, 840, 840, 660))
          for t in (0, 4, 8, 16, 32)]


def run(cmd, env):
    e = dict(os.environ)
    e.update(env)
    r = subprocess.run(cmd, env=e, capture_output=True, text=True)
    if r.returncode:
        raise SystemExit('failed: %s\n%s' % (' '.join(cmd), r.stderr[-2000:]))


def main():
    vct, pt, od = sys.argv[1:4]
    os.makedirs(od, exist_ok=True)
    rows = []
    for k, (title, make, bbox) in enumerate(SCENES):
        b = Builder(8.0)
        make(b)
        sp = os.path.join(od, 'sky%d.bin' % k)
        b.write(sp, bbox)
        meta = json.load(open(sp + '.json'))
        walls = [q for q in meta['quads'] if q['name'] in ('xlo', 'xhi', 'ylo', 'yhi', 'floor') and not q['lit']]
        ov, op1, op2 = (os.path.join(od, n % k) for n in ('vct%d.out', 'pt%d_a.out', 'pt%d_b.out'))
        run([vct, sp, ov, '20', '0.4', '1500', '160'], VCT_CAL)
        run([pt, sp, op1, '0.4', '1500', '160'], dict(PT_SPP='1024', PT_BOUNCES='1', PT_SEED='1'))
        run([pt, sp, op2, '0.4', '1500', '160'], dict(PT_SPP='1024', PT_BOUNCES='1', PT_SEED='2'))
        pv, pa, pb = (load_out(o)[0] for o in (ov, op1, op2))
        m = lambda pg, sb=1.0: float(np.mean([np.mean(quad_mean(pg['B'], q['rect'])) for q in walls])) * sb
        v, a, c = m(pv, SCALE_B_VCT), m(pa), m(pb)
        # how much of a wall's view is sky: 1 - AO-style hit fraction is not baked, so estimate from the PT reference
        rows.append(dict(scene=title, pt=round((a + c) / 2, 4), pt_noise=round(abs(a - c) / 2, 4), vct=round(v, 4),
                         ratio=round(v / ((a + c) / 2), 3) if a + c > 2e-3 else None))
        print('%-36s PT %.4f (+-%.4f)  VCT x1.75 %.4f  VCT/PT %s' % (title, rows[-1]['pt'], rows[-1]['pt_noise'], v,
              '%.2f' % rows[-1]['ratio'] if rows[-1]['pt'] > 1e-3 else 'leak (PT dark)'))
    json.dump(rows, open(os.path.join(od, 'open_sky.json'), 'w'), indent=1)


if __name__ == '__main__':
    main()
