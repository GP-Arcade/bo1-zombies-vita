"""Render a make_test_scene.py scene from a camera, lit only by a baker's lightmap output (what the lightmap would show in
game, before textures). Ray casts every pixel against the scene triangles (numpy, small scenes only).
Usage: render_view.py <scene.bin> <out.bin> <png> [--scale-b S] [--ao A] [--part light|bounce|ao] [--cam x,y,z] [--at x,y,z]
         [--fov 60] [--size 480x360] [--exposure 1]
  light  : texel light D + S*B (times 1 - A(1-AO) when --ao A), as patch_zone.py would put into the lightmap
  bounce : S*B alone      ao : the AO term alone (white = open)"""
import argparse, struct
import numpy as np
from PIL import Image
import os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from bake_stats import load_out

def load_scene(path):
    b = open(path, 'rb').read(); assert b[:4] == b'VCT1'
    at = 4 + 24; ntri, nl, npg = struct.unpack_from('<iii', b, at); at += 12
    at += 8 * npg
    for _ in range(npg):
        mw, mh = struct.unpack_from('<ii', b, at); at += 8 + mw * mh
    at += 52 * nl
    T = np.frombuffer(b, dtype=[('p', '<f4', (3, 3)), ('uv', '<f4', (3, 2)), ('n', '<f4', (3, 3)), ('page', '<i2'), ('light', '<i2')], count=ntri, offset=at)
    return T

def bilinear(img, u, v):
    h, w = img.shape[:2]; x = u * w - 0.5; y = v * h - 0.5
    x0 = np.clip(np.floor(x).astype(int), 0, w - 1); y0 = np.clip(np.floor(y).astype(int), 0, h - 1)
    x1 = np.clip(x0 + 1, 0, w - 1); y1 = np.clip(y0 + 1, 0, h - 1); fx = np.clip(x - x0, 0, 1)[..., None]; fy = np.clip(y - y0, 0, 1)[..., None]
    a = img if img.ndim == 3 else img[..., None]
    r = (a[y0, x0] * (1 - fx) + a[y0, x1] * fx) * (1 - fy) + (a[y1, x0] * (1 - fx) + a[y1, x1] * fx) * fy
    return r if img.ndim == 3 else r[..., 0]

def render(scene, out, scale_b=1.0, ao=0.0, part='light', cam=(0, -240, 200), at=(0, 100, 150), fov=60, size=(480, 360), exposure=1.0):
    T = load_scene(scene); pg = load_out(out)[0]
    W, H = size; cam = np.array(cam, np.float64); fw = np.array(at, np.float64) - cam; fw /= np.linalg.norm(fw)
    rt = np.cross(fw, [0, 0, 1]); rt /= np.linalg.norm(rt); up = np.cross(rt, fw)
    th = np.tan(np.radians(fov) / 2); xs = (np.arange(W) + 0.5) / W * 2 - 1; ys = 1 - (np.arange(H) + 0.5) / H * 2
    X, Y = np.meshgrid(xs * th * W / H, ys * th)
    D = fw[None, None] + X[..., None] * rt + Y[..., None] * up; D /= np.linalg.norm(D, axis=-1, keepdims=True); D = D.reshape(-1, 3)
    best = np.full(len(D), np.inf); hit = np.full(len(D), -1); bu = np.zeros(len(D)); bv = np.zeros(len(D))
    P = T['p'].astype(np.float64)
    for i in range(len(T)):          # Moller-Trumbore, all pixels at once per triangle
        v0, e1, e2 = P[i, 0], P[i, 1] - P[i, 0], P[i, 2] - P[i, 0]
        p = np.cross(D, e2); det = p @ e1; ok = np.abs(det) > 1e-9; inv = np.where(ok, 1 / np.where(ok, det, 1), 0)
        s = cam - v0; u = (p @ s) * inv; q = np.cross(s, e1); v = (D @ q) * inv; t = (q @ e2) * inv
        m = ok & (u >= 0) & (v >= 0) & (u + v <= 1) & (t > 1e-3) & (t < best)
        best[m] = t[m]; hit[m] = i; bu[m] = u[m]; bv[m] = v[m]
    img = np.zeros((len(D), 3)); m = hit >= 0; h = hit[m]
    uv = T['uv'][h].astype(np.float64); b0 = 1 - bu[m] - bv[m]
    U = b0 * uv[:, 0, 0] + bu[m] * uv[:, 1, 0] + bv[m] * uv[:, 2, 0]; V = b0 * uv[:, 0, 1] + bu[m] * uv[:, 1, 1] + bv[m] * uv[:, 2, 1]
    Dl = bilinear(pg['D'], U, V); Bl = bilinear(pg['B'], U, V) * scale_b; AOl = bilinear(pg['AO'], U, V)
    if part == 'light': c = (Dl + Bl) * (1 - ao * (1 - np.clip(AOl, 0, 1)))[:, None]
    elif part == 'bounce': c = Bl
    else: c = np.repeat(np.clip(AOl, 0, 1)[:, None], 3, 1)
    img[m] = c
    if part != 'ao': img = 1 - np.exp(-img * exposure)          # simple exposure tone map
    img = (np.clip(img, 0, 1) ** (1 / 2.2) * 255).astype(np.uint8).reshape(H, W, 3)
    return img

if __name__ == '__main__':
    ap = argparse.ArgumentParser(); ap.add_argument('scene'); ap.add_argument('out'); ap.add_argument('png')
    ap.add_argument('--scale-b', type=float, default=1.0); ap.add_argument('--ao', type=float, default=0.0); ap.add_argument('--part', default='light')
    ap.add_argument('--cam', default='0,-240,200'); ap.add_argument('--at', default='0,100,150'); ap.add_argument('--fov', type=float, default=60)
    ap.add_argument('--size', default='480x360'); ap.add_argument('--exposure', type=float, default=1.0)
    a = ap.parse_args(); f3 = lambda s: tuple(float(x) for x in s.split(','))
    img = render(a.scene, a.out, a.scale_b, a.ao, a.part, f3(a.cam), f3(a.at), a.fov, tuple(int(x) for x in a.size.split('x')), a.exposure)
    Image.fromarray(img).save(a.png); print('wrote', a.png)
