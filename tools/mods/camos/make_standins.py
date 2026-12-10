"""make_standins.py - procedural stand-in camo textures (256x256 PNG), one per camo slot, in the order of SLOTS.
They are NOT the BO1/BO2 originals (those are Activision's): replace any of them with a PNG of the same name."""
import os, sys
import numpy as np
from PIL import Image
N = 256
rng = np.random.default_rng(7)
y, x = np.mgrid[0:N, 0:N].astype(float)
def noise(scale, seed):
    r = np.random.default_rng(seed); g = r.random((N // scale + 2, N // scale + 2))
    im = Image.fromarray((g * 255).astype('uint8')).resize((N, N), Image.BICUBIC)
    return np.asarray(im, float) / 255
def tile(a): return a
def col(r, g, b): return np.array([r, g, b], float)
def mix(a, b, m): return a + (b - a) * m[..., None]
def hexgrid(sz):
    q = (x / sz); r = (y / sz)
    return np.abs(np.sin(q * np.pi * 2)) * np.abs(np.sin((r + 0.5 * (np.floor(q) % 2)) * np.pi * 2))
def weaponized115():
    base = mix(col(20, 45, 25), col(40, 90, 45), noise(16, 1))
    line = (hexgrid(32) < 0.12)[..., None]
    return np.where(line, col(255, 130, 20), base)
def gold_bo1():
    n = noise(8, 2); return mix(col(150, 110, 20), col(235, 190, 60), n)
def gold_bo2():
    s = (np.sin((x + y) / 18.0) * 0.5 + 0.5) ** 3; return mix(col(190, 140, 30), col(255, 235, 150), s * 0.8 + noise(8, 3) * 0.2)
def diamond():
    t = np.floor(x / 32) + np.floor(y / 32); f = ((x // 32 + y // 32) % 2); d = np.abs(((x % 32) - 16)) + np.abs(((y % 32) - 16))
    return mix(col(90, 160, 230), col(220, 245, 255), 0.5 * (f + (d < 12)).clip(0, 1) * 0.8 + noise(8, 4) * 0.2)
def pap():
    s = np.sin(x / 20 + np.sin(y / 14) * 2) * 0.5 + 0.5; return mix(col(70, 20, 130), col(240, 80, 200), s)
def afterlife():
    s = np.abs(np.sin(x / 9 + noise(16, 5) * 6)) ** 8; return mix(col(5, 25, 45), col(40, 230, 255), s)
def carbon():
    w = ((x // 8 + y // 8) % 2).astype(float); s = np.sin(x * 0.8) * np.sin(y * 0.8) * 0.5 + 0.5
    return mix(col(15, 15, 18), col(70, 70, 80), (w * 0.5 + s * 0.5) * 0.9)
def comics():
    d = (((x % 16) - 8) ** 2 + ((y % 16) - 8) ** 2) < 14; base = np.where(((x // 128 + y // 128) % 2)[..., None] > 0, col(250, 220, 40), col(240, 60, 70))
    return np.where(d[..., None], col(30, 40, 160), base)
def cyborg():
    l = ((x % 48 < 3) | (y % 48 < 3) | (np.abs((x % 96) - (y % 96)) < 2)).astype(float)
    return mix(mix(col(90, 95, 105), col(150, 155, 165), noise(8, 6)), col(30, 220, 255), l)
def dragon():
    r = ((x % 24) - 12) ** 2 + ((y % 24 + 12 * ((x // 24) % 2)) % 24 - 12) ** 2
    return mix(col(110, 20, 15), col(230, 150, 30), np.clip(r / 150, 0, 1)) * (0.7 + 0.3 * noise(8, 7))[..., None]
def octane():
    s = ((x + y) // 22 % 2).astype(float); return mix(col(15, 15, 15), col(255, 110, 0), s)
def ghosts():
    b = noise(16, 8) > 0.5; c = noise(8, 9) > 0.5
    return np.where(b[..., None], np.where(c[..., None], col(200, 205, 210), col(120, 125, 130)), np.where(c[..., None], col(70, 75, 80), col(30, 33, 36)))
def paladin():
    b = (noise(32, 10) * 3).astype(int); pal = np.array([[95, 80, 50], [150, 130, 85], [60, 50, 30], [190, 170, 120]], float)
    return pal[b % 4]
SLOTS = [('weaponized115', weaponized115), ('gold_bo1', gold_bo1), ('gold_bo2', gold_bo2), ('diamond', diamond), ('pap_bo2', pap),
         ('afterlife', afterlife), ('carbon_fiber', carbon), ('comics', comics), ('cyborg', cyborg), ('dragon', dragon),
         ('octane', octane), ('ghosts', ghosts), ('paladin', paladin)]
if __name__ == '__main__':
    out = sys.argv[1]; os.makedirs(out, exist_ok=True)
    for name, fn in SLOTS:
        a = np.clip(fn(), 0, 255).astype('uint8')
        Image.fromarray(a).save(os.path.join(out, name + '.png'))
    print(len(SLOTS), 'stand-ins in', out)
