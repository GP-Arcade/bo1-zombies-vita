"""make_iwi.py - PNG/JPG -> Vita-style .iwi (version 13, DXT1, no mip levels), for weapon camo images.
   python3 -I make_iwi.py in.png out.iwi [size]     (size: power of two, default 256)"""
import struct, sys
import numpy as np
from PIL import Image

def dxt1(rgb):
    h, w, _ = rgb.shape
    out = bytearray()
    def c565(c): return ((int(c[0]) >> 3) << 11) | ((int(c[1]) >> 2) << 5) | (int(c[2]) >> 3)
    def un(v): return np.array([((v >> 11) & 31) * 255 // 31, ((v >> 5) & 63) * 255 // 63, (v & 31) * 255 // 31], float)
    for by in range(0, h, 4):
        for bx in range(0, w, 4):
            blk = rgb[by:by+4, bx:bx+4].reshape(-1, 3).astype(float)
            lum = blk @ np.array([0.3, 0.59, 0.11])
            a, b = blk[lum.argmax()], blk[lum.argmin()]
            c0, c1 = c565(a), c565(b)
            if c0 < c1: c0, c1 = c1, c0
            if c0 == c1:
                out += struct.pack('<HHI', c0, c1, 0); continue
            p0, p1 = un(c0), un(c1)
            pal = np.array([p0, p1, (2*p0+p1)/3, (p0+2*p1)/3])
            d = ((blk[:, None, :] - pal[None]) ** 2).sum(2).argmin(1)
            bits = 0
            for i, v in enumerate(d): bits |= int(v) << (2 * i)
            out += struct.pack('<HHI', c0, c1, bits)
    return bytes(out)

def make(img, size=256):
    im = img.convert('RGB').resize((size, size), Image.LANCZOS)
    data = dxt1(np.asarray(im))
    total = 48 + len(data)
    hdr = b'IWi' + bytes([13, 11, 0x03]) + struct.pack('<3h', size, size, 1) + struct.pack('<f', 0.0) + struct.pack('<8i', *([total] * 8))
    return hdr + data

if __name__ == '__main__':
    open(sys.argv[2], 'wb').write(make(Image.open(sys.argv[1]), int(sys.argv[3]) if len(sys.argv) > 3 else 256))
