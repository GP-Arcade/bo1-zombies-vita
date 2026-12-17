"""Per-quad statistics of a vct_bake / pt_bake output on a make_test_scene.py scene.
Usage: bake_stats.py <out.bin> <scene.bin.json> [scale_b=1]     prints mean D, mean B (x scale_b), mean AO per quad.
As a module: load_out(path) -> list of pages (w, h, D, B, cov, AO); quad_mean(page, rect, array) -> mean over the chart
interior (one texel in from the edge, so bilinear edge texels do not blur the comparison)."""
import json, sys
import numpy as np

def load_out(path):
    pages = []; f = open(path, 'rb')
    while True:
        hd = f.read(8)
        if len(hd) < 8: break
        w, h = np.frombuffer(hd, '<i4')
        D = np.frombuffer(f.read(w * h * 12), '<f4').reshape(h, w, 3); B = np.frombuffer(f.read(w * h * 12), '<f4').reshape(h, w, 3)
        cov = np.frombuffer(f.read(w * h), np.uint8).reshape(h, w) > 0; AO = np.frombuffer(f.read(w * h * 4), '<f4').reshape(h, w)
        pages.append(dict(w=int(w), h=int(h), D=D, B=B, cov=cov, AO=AO))
    return pages

def interior(rect):
    x0, y0, cw, ch = rect
    return slice(y0 + 1, y0 + ch - 1), slice(x0 + 1, x0 + cw - 1)

def quad_mean(arr, rect):
    ys, xs = interior(rect); a = arr[ys, xs]
    return a.reshape(-1, a.shape[-1]).mean(0) if a.ndim == 3 else float(a.mean())

if __name__ == '__main__':
    pg = load_out(sys.argv[1])[0]; meta = json.load(open(sys.argv[2])); sb = float(sys.argv[3]) if len(sys.argv) > 3 else 1.0
    print('%-18s %-22s %-22s %s' % ('quad', 'D (rgb)', 'B (rgb)', 'AO'))
    for q in meta['quads']:
        D = quad_mean(pg['D'], q['rect']); B = quad_mean(pg['B'], q['rect']) * sb; AO = quad_mean(pg['AO'], q['rect'])
        print('%-18s %6.3f %6.3f %6.3f   %6.3f %6.3f %6.3f   %.3f' % (q['name'], *D, *B, AO))
