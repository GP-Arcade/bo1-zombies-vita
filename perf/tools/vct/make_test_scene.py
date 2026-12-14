"""Original synthetic test scenes for vct_bake.c and pt_bake.c, written in prep_scene.py's scene.bin format ('VCT1').

No game data is involved: every scene is built from axis-aligned quads, each with its own lightmap chart. A quad marked lit
gets a primary-light mask of 255 and a light whose colour makes the direct term D exactly the colour asked for
(vct_bake.c direct(): D = 2 * mask/255 * light colour). Unlit quads get mask 0, so D = 0 and they only receive bounce.

Scenes (the first three have answers known in advance):
  furnace  closed box, every wall D = 1. For albedo a the light everywhere obeys L = D + a L, so the bounce is
           B = a / (1 - a) for unlimited bounces, a for one bounce, a + a^2 + a^3 for three. Exact, no geometry effects.
  open     a single large floor, D = 1, nothing above it. Every ray escapes: AO = 1 and B = 0 exactly.
  tworoom  two closed rooms back to back, separated by a 16-unit-thick wall. Room A has a lit ceiling; room B has no light
           at all, so every texel in room B must read B = 0. Any light there is leakage through the wall.
  blocks   a large floor with a few thousand random blocks under an unshadowed "sun" (tops and floor lit). Only for timing:
           its size is closer to a real map (hundreds of thousands of texels).
  cornell  a room with a red-lit left wall, a green-lit right wall, a white-lit ceiling panel, an unlit floor, back wall and
           two blocks. No closed-form answer: a 4096-sample path trace is the reference. Shows colour bleeding and soft
           contact shadows.

Usage: make_test_scene.py <scene name> <out scene.bin> [texel size in world units = 8]
Also writes <out>.json: per quad its name, page, chart rectangle (texels) and normal, for the comparison tools."""
import json, struct, sys
import numpy as np

class Builder:
    def __init__(self, texel, page=1024):
        self.texel, self.W, self.H = texel, page, page
        self.quads, self.lights = [], [(0, (0, 0, 0))]          # light 0 is "none" (direct() skips index 0)
        self.sx, self.sy, self.row = 2, 2, 0                     # shelf packer cursor

    def light(self, rgb):
        col = tuple(c / 2.0 for c in rgb)                         # D = 2 * mask/255 * col with mask 255
        for i, (t, c) in enumerate(self.lights):
            if i and c == col: return i
        self.lights.append((1, col)); return len(self.lights) - 1

    def quad(self, name, o, u, v, n, D=None):
        """Quad o + s*u + t*v (s, t in [0,1]) facing n. D = direct light colour (None or zero = unlit)."""
        o, u, v, n = (np.array(x, np.float64) for x in (o, u, v, n))
        cw = max(2, int(np.ceil(np.linalg.norm(u) / self.texel))); ch = max(2, int(np.ceil(np.linalg.norm(v) / self.texel)))
        pad = 3
        if self.sx + cw + 2 * pad > self.W: self.sx = 2; self.sy += self.row; self.row = 0
        x0, y0 = self.sx + pad, self.sy + pad
        self.sx += cw + 2 * pad; self.row = max(self.row, ch + 2 * pad)
        if self.sy + self.row > self.H: raise SystemExit('lightmap page full: raise the texel size')
        lit = D is not None and max(D) > 0
        self.quads.append(dict(name=name, o=o, u=u, v=v, n=n / np.linalg.norm(n), rect=(x0, y0, cw, ch),
                               light=self.light(D) if lit else 0, lit=lit, D=list(D) if lit else [0, 0, 0]))

    def box_inward(self, name, lo, hi, D=lambda face: None):
        """Closed room: six walls facing inward. D(face) gives each wall's direct light."""
        x0, y0, z0 = lo; x1, y1, z1 = hi; dx, dy, dz = x1 - x0, y1 - y0, z1 - z0
        self.quad(name + '_floor', (x0, y0, z0), (dx, 0, 0), (0, dy, 0), (0, 0, 1), D('floor'))
        self.quad(name + '_ceil', (x0, y0, z1), (dx, 0, 0), (0, dy, 0), (0, 0, -1), D('ceil'))
        self.quad(name + '_xlo', (x0, y0, z0), (0, dy, 0), (0, 0, dz), (1, 0, 0), D('xlo'))
        self.quad(name + '_xhi', (x1, y0, z0), (0, dy, 0), (0, 0, dz), (-1, 0, 0), D('xhi'))
        self.quad(name + '_ylo', (x0, y0, z0), (dx, 0, 0), (0, 0, dz), (0, 1, 0), D('ylo'))
        self.quad(name + '_yhi', (x0, y1, z0), (dx, 0, 0), (0, 0, dz), (0, -1, 0), D('yhi'))

    def block(self, name, lo, hi):
        """Solid block standing in a room: five outward faces (the bottom sits on the floor)."""
        x0, y0, z0 = lo; x1, y1, z1 = hi; dx, dy, dz = x1 - x0, y1 - y0, z1 - z0
        self.quad(name + '_top', (x0, y0, z1), (dx, 0, 0), (0, dy, 0), (0, 0, 1))
        self.quad(name + '_xlo', (x0, y0, z0), (0, dy, 0), (0, 0, dz), (-1, 0, 0))
        self.quad(name + '_xhi', (x1, y0, z0), (0, dy, 0), (0, 0, dz), (1, 0, 0))
        self.quad(name + '_ylo', (x0, y0, z0), (dx, 0, 0), (0, 0, dz), (0, -1, 0))
        self.quad(name + '_yhi', (x0, y1, z0), (dx, 0, 0), (0, 0, dz), (0, 1, 0))

    def write(self, path, bbox):
        H = self.sy + self.row + 2; H = 1 << int(np.ceil(np.log2(max(H, 16)))); W = self.W
        mask = np.zeros((H, W), np.uint8)
        rec = np.zeros(2 * len(self.quads), dtype=[('p', '<f4', (3, 3)), ('uv', '<f4', (3, 2)), ('n', '<f4', (3, 3)), ('page', '<i2'), ('light', '<i2')])
        for i, q in enumerate(self.quads):
            x0, y0, cw, ch = q['rect']
            if q['lit']: mask[max(0, y0 - 3):y0 + ch + 3, max(0, x0 - 3):x0 + cw + 3] = 255
            P = [q['o'], q['o'] + q['u'], q['o'] + q['u'] + q['v'], q['o'] + q['v']]
            UV = [(x0 / W, y0 / H), ((x0 + cw) / W, y0 / H), ((x0 + cw) / W, (y0 + ch) / H), (x0 / W, (y0 + ch) / H)]
            for k, (a, b, c) in enumerate(((0, 1, 2), (0, 2, 3))):
                r = rec[2 * i + k]
                r['p'] = [P[a], P[b], P[c]]; r['uv'] = [UV[a], UV[b], UV[c]]; r['n'] = [q['n']] * 3
                r['page'] = 0; r['light'] = q['light']
        L = np.zeros(len(self.lights), dtype=[('type', '<i4'), ('col', '<f4', 3), ('dir', '<f4', 3), ('org', '<f4', 3), ('radius', '<f4'), ('cosout', '<f4'), ('cosin', '<f4')])
        for i, (t, c) in enumerate(self.lights): L[i]['type'] = t; L[i]['col'] = c; L[i]['dir'] = (0, 0, -1)
        with open(path, 'wb') as f:
            f.write(b'VCT1'); f.write(struct.pack('<6f', *bbox)); f.write(struct.pack('<iii', len(rec), len(L), 1))
            f.write(struct.pack('<ii', W, H)); f.write(struct.pack('<ii', W, H)); f.write(mask.tobytes())
            f.write(L.tobytes()); f.write(rec.tobytes())
        meta = dict(page=[W, H], texel=self.texel, quads=[dict(name=q['name'], rect=q['rect'], normal=q['n'].tolist(), lit=q['lit'], D=q['D'],
                    origin=q['o'].tolist(), u=q['u'].tolist(), v=q['v'].tolist()) for q in self.quads])
        json.dump(meta, open(path + '.json', 'w'), indent=1)
        print('wrote', path, len(rec), 'triangles,', len(self.quads), 'quads, page', W, 'x', H)

def scene(name, texel):
    b = Builder(texel)
    if name == 'furnace':
        b.box_inward('room', (-200, -200, -150), (200, 200, 150), lambda f: (1, 1, 1))
        bbox = (-240, -240, -190, 240, 240, 190)
    elif name == 'open':
        b.quad('floor', (-800, -800, 0), (1600, 0, 0), (0, 1600, 0), (0, 0, 1), (1, 1, 1))
        bbox = (-840, -840, -40, 840, 840, 400)
    elif name == 'tworoom':
        # room A x in [-416, -8], room B x in [8, 400]: the wall between them is 16 units thick (x from -8 to 8)
        b.box_inward('A', (-416, -200, 0), (-8, 200, 240), lambda f: (4, 4, 4) if f == 'ceil' else None)
        b.box_inward('B', (8, -200, 0), (400, 200, 240))
        bbox = (-456, -240, -40, 440, 240, 280)
    elif name == 'cornell':
        lo, hi = (-250, -250, 0), (250, 250, 400)
        b.quad('floor', (-250, -250, 0), (500, 0, 0), (0, 500, 0), (0, 0, 1))
        b.quad('ceil', (-250, -250, 400), (500, 0, 0), (0, 500, 0), (0, 0, -1))
        b.quad('ceil_panel', (-80, -80, 399), (160, 0, 0), (0, 160, 0), (0, 0, -1), (6, 6, 5.5))
        b.quad('left_red', (-250, -250, 0), (0, 500, 0), (0, 0, 400), (1, 0, 0), (1.6, 0.15, 0.1))
        b.quad('right_green', (250, -250, 0), (0, 500, 0), (0, 0, 400), (-1, 0, 0), (0.15, 1.4, 0.2))
        b.quad('back', (-250, 250, 0), (500, 0, 0), (0, 0, 400), (0, -1, 0))
        b.quad('front', (-250, -250, 0), (500, 0, 0), (0, 0, 400), (0, 1, 0))
        b.block('tall', (-150, 20, 0), (-30, 140, 240))
        b.block('short', (40, -120, 0), (160, 0, 120))
        bbox = (-290, -290, -40, 290, 290, 440)
    elif name == 'blocks':
        b = Builder(texel, page=2048); rng = np.random.default_rng(5)
        b.quad('floor', (-2400, -2400, 0), (4800, 0, 0), (0, 4800, 0), (0, 0, 1), (1.0, 0.95, 0.85))
        for i in range(1500):
            x, y = rng.uniform(-2300, 2200, 2); sx, sy = rng.uniform(30, 140, 2); h = rng.uniform(40, 360)
            n0 = len(b.quads); b.block('b%d' % i, (x, y, 0), (x + sx, y + sy, h))
            top = b.quads[n0]; top['lit'] = True; top['D'] = [1.0, 0.95, 0.85]; top['light'] = b.light((1.0, 0.95, 0.85))
        bbox = (-2440, -2440, -40, 2440, 2440, 440)
    else:
        raise SystemExit('unknown scene ' + name)
    return b, bbox

if __name__ == '__main__':
    texel = float(sys.argv[3]) if len(sys.argv) > 3 else 8.0
    b, bbox = scene(sys.argv[1], texel)
    b.write(sys.argv[2], bbox)
