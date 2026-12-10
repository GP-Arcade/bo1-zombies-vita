"""Helpers: render id buffers (render_ids) for the 36 Kino lighting views and load the VCT bake's D pages."""
import numpy as np, subprocess, struct
PX = np.dtype([('page', '<i2'), ('light', '<i2'), ('u', '<f4'), ('v', '<f4'), ('x', '<f4'), ('y', '<f4'), ('z', '<f4'), ('nx', '<f4'), ('ny', '<f4'), ('nz', '<f4')])
def cameras(views_txt, eye=60.0):
    cams = []
    for l in open(views_txt):
        t = l.replace(',', ' ').split()
        n, p, d = int(t[0]), int(t[1]), int(t[2]); x, y, z = float(t[3]), float(t[4]), float(t[5])
        cams.append((n, x, y, z + eye, d * 90.0))
    return cams
def render(exe, scene, cams, W, H, hfov, out):
    inp = '\n'.join('%g %g %g %g' % (x, y, z, yaw) for _, x, y, z, yaw in cams) + '\n'
    subprocess.run([exe, scene, out, str(W), str(H), str(hfov)], input=inp.encode(), check=True, capture_output=True)
    a = np.fromfile(out, dtype=PX)
    return a.reshape(len(cams), H, W)
def load_pages(path):
    f = open(path, 'rb'); pg = []
    for k in range(2):
        w, h = np.frombuffer(f.read(8), '<i4')
        D = np.frombuffer(f.read(w * h * 12), '<f4').reshape(h, w, 3); B = np.frombuffer(f.read(w * h * 12), '<f4').reshape(h, w, 3)
        cov = np.frombuffer(f.read(w * h), np.uint8).reshape(h, w) > 0
        pg.append((D, B, cov))
    return pg
def sample(img, px, py):
    """bilinear sample of an (h, w, c) array at normalised uv (px = u, py = v), clamped."""
    h, w = img.shape[:2]
    x = px * w - 0.5; y = py * h - 0.5
    x0 = np.floor(x).astype(int); y0 = np.floor(y).astype(int); fx = (x - x0)[..., None]; fy = (y - y0)[..., None]
    g = lambda yy, xx: img[np.clip(yy, 0, h - 1), np.clip(xx, 0, w - 1)]
    return (g(y0, x0) * (1 - fx) + g(y0, x0 + 1) * fx) * (1 - fy) + (g(y0 + 1, x0) * (1 - fx) + g(y0 + 1, x0 + 1) * fx) * fy
