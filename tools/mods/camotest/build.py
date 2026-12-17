"""build.py - make the CAMO TEST modifier folder (nothing from the game: the camo picture is drawn here):

    python -I tools/mods/camotest/build.py <out dir> [--preview <file.png>] [--size 128]

Writes <out dir>/mods/camotest: the scripts (mod/ here) and camotest_images.iwd, a stored zip with one file,
images/camo_packapunch_c.iwi. That is the name of the game's Pack-a-Punch camo picture (converter/data/base/images.txt
and every map's list), so with the modifier ticked the engine finds this file first (a ticked modifier's folder is on
the search path above main/) and every Pack-a-Punched gun shows the new pattern.

The pattern: shards (a Voronoi diagram that wraps at the edges, so the picture tiles without seams) in teal, mint,
orange and charcoal, with thin dark lines between them. The seed is fixed, so every build is byte-identical.
The file: .iwi version 13, DXT1, size x size (128 by default, the Vita's texture size for maps: iwi_repack.py --max)
with all mip levels down to 1x1, stored from the smallest to the largest (the layout iwi_repack.cut() expects).
--preview writes the decoded picture, tiled 2 x 2, as a PNG.
"""
import argparse
import hashlib
import os
import shutil
import struct
import sys
import zipfile
import zlib

HERE = os.path.dirname(os.path.abspath(__file__))
IMAGE_NAME = "camo_packapunch_c"
IWD_NAME = "camotest_images.iwd"
HEADER = 48
FORMAT_DXT1 = 11

# teal, mint, orange, charcoal (the cells' colors) and the line between cells
PALETTE = [(18, 104, 110), (64, 214, 176), (255, 122, 26), (52, 58, 72)]
EDGE = (12, 14, 20)
SEED = 0x5EED1E
CELLS = 18


def rng(seed):
    """a small fixed random sequence (xorshift32), so the pattern never depends on Python's own"""
    state = seed & 0xFFFFFFFF or 1
    while True:
        state ^= (state << 13) & 0xFFFFFFFF
        state ^= state >> 17
        state ^= (state << 5) & 0xFFFFFFFF
        yield state / 4294967296.0


def draw(size):
    """the pattern at size x size, (r, g, b) rows; drawn at twice the size and averaged 2 x 2"""
    big = size * 2
    r = rng(SEED)
    seeds = []
    for i in range(CELLS):
        # (x, y) in 0..1, a color (set just below), a stretch so the cells are shards
        seeds.append((next(r), next(r), int(next(r) * len(PALETTE)), 0.6 + next(r) * 0.8))
    # spread the colors: each color about as often as the others
    for i in range(CELLS):
        x, y, _, stretch = seeds[i]
        seeds[i] = (x, y, i % len(PALETTE), stretch)
    pixels = []
    for py in range(big):
        v = (py + 0.5) / big
        row = []
        for px in range(big):
            u = (px + 0.5) / big
            d1 = d2 = 9.0
            c1 = 0
            for sx, sy, color, stretch in seeds:
                dx = abs(u - sx)
                dy = abs(v - sy)
                dx = min(dx, 1.0 - dx)  # wraps at the edges: the picture tiles
                dy = min(dy, 1.0 - dy)
                # a slanted distance makes long, angular shards
                d = ((dx + 0.35 * dy) * stretch) ** 2 + (dy / stretch) ** 2
                if d < d1:
                    d2, d1, c1 = d1, d, color
                elif d < d2:
                    d2 = d
            edge = d2 ** 0.5 - d1 ** 0.5
            row.append(EDGE if edge < 0.012 else PALETTE[c1])
        pixels.append(row)
    small = []
    for y in range(size):
        row = []
        for x in range(size):
            quad = (pixels[2 * y][2 * x], pixels[2 * y][2 * x + 1], pixels[2 * y + 1][2 * x], pixels[2 * y + 1][2 * x + 1])
            row.append(tuple((sum(q[ch] for q in quad) + 2) // 4 for ch in range(3)))
        small.append(row)
    return small


def halve(pixels):
    """a mip level: 2 x 2 texels averaged"""
    h, w = len(pixels), len(pixels[0])
    if w == 1 and h == 1:
        return pixels
    out = []
    for y in range(max(h // 2, 1)):
        row = []
        for x in range(max(w // 2, 1)):
            quad = [pixels[min(2 * y + j, h - 1)][min(2 * x + i, w - 1)] for j in (0, 1) for i in (0, 1)]
            row.append(tuple((sum(q[ch] for q in quad) + 2) // 4 for ch in range(3)))
        out.append(row)
    return out


def pack565(c):
    return ((c[0] * 31 + 127) // 255) << 11 | ((c[1] * 63 + 127) // 255) << 5 | ((c[2] * 31 + 127) // 255)


def unpack565(c):
    return ((c >> 11 & 31) * 255 // 31, (c >> 5 & 63) * 255 // 63, (c & 31) * 255 // 31)


def palette4(c0, c1):
    """the four colors of a DXT1 block with c0 > c1 (opaque mode), decoded as iwi_repack.py decodes them"""
    p0, p1 = unpack565(c0), unpack565(c1)
    return (p0, p1, tuple((2 * a + b) // 3 for a, b in zip(p0, p1)), tuple((a + 2 * b) // 3 for a, b in zip(p0, p1)))


def dxt1_block(colors):
    """16 (r, g, b) as a DXT1 block (always the opaque four-color mode): the end points that give the least error
    among the block's own colors and its bounding box's corners"""
    distinct = sorted(set(colors))
    lo = tuple(min(c[ch] for c in colors) for ch in range(3))
    hi = tuple(max(c[ch] for c in colors) for ch in range(3))
    ends = sorted({pack565(c) for c in distinct + [lo, hi]})
    if len(ends) == 1:
        e = ends[0]
        # c0 > c1 is needed for the opaque mode: one of them one step off, every texel index 0 (= c0)
        return struct.pack("<HHI", e, e - 1, 0) if e > 0 else struct.pack("<HHI", 1, 0, 0x55555555)
    best = None
    for i in range(len(ends)):
        for j in range(i):
            c0, c1 = ends[i], ends[j]  # ends is sorted: c0 > c1
            pal = palette4(c0, c1)
            bits = 0
            err = 0
            for k, c in enumerate(colors):
                errs = [sum((c[ch] - p[ch]) ** 2 for ch in range(3)) for p in pal]
                m = min(range(4), key=errs.__getitem__)
                bits |= m << (2 * k)
                err += errs[m]
            if best is None or err < best[0]:
                best = (err, c0, c1, bits)
    return struct.pack("<HHI", best[1], best[2], best[3])


def dxt1(pixels):
    h, w = len(pixels), len(pixels[0])
    out = bytearray()
    for by in range(max((h + 3) // 4, 1)):
        for bx in range(max((w + 3) // 4, 1)):
            colors = [pixels[min(4 * by + j, h - 1)][min(4 * bx + i, w - 1)] for j in range(4) for i in range(4)]
            out += dxt1_block(colors)
    return bytes(out)


def make_iwi(pixels):
    """the .iwi: header, then the mip levels from the smallest (1x1) to the largest; fileSizeForPicmip[k] is the size
    of the file without its k largest levels"""
    levels = [pixels]
    while len(levels[-1]) > 1 or len(levels[-1][0]) > 1:
        levels.append(halve(levels[-1]))
    data = [dxt1(level) for level in levels]  # largest first
    total = HEADER + sum(len(d) for d in data)
    sizes = []
    for k in range(8):
        sizes.append(total - sum(len(d) for d in data[:k]) if k < len(data) else sizes[-1])
    size = len(pixels)
    header = (b"IWi" + bytes([13, FORMAT_DXT1, 0x00]) + struct.pack("<3h", size, size, 1) + struct.pack("<f", 0.0) +
              struct.pack("<8i", *sizes))
    return header + b"".join(reversed(data))


def decode_iwi_top(data):
    """the largest level of a DXT1 .iwi as (r, g, b) rows (for the preview and the check)"""
    width, height = struct.unpack_from("<2h", data, 6)
    top = data[struct.unpack_from("<8i", data, 16)[1]:]
    bw = max(width // 4, 1)
    rows = [[None] * width for _ in range(height)]
    for b in range(len(top) // 8):
        c0, c1, bits = struct.unpack_from("<HHI", top, b * 8)
        pal = palette4(c0, c1) if c0 > c1 else (unpack565(c0), unpack565(c1),
                                               tuple((a + d) // 2 for a, d in zip(unpack565(c0), unpack565(c1))),
                                               (0, 0, 0))
        bx, by = b % bw, b // bw
        for k in range(16):
            x, y = 4 * bx + k % 4, 4 * by + k // 4
            if x < width and y < height:
                rows[y][x] = pal[bits >> (2 * k) & 3]
    return rows


def write_png(path, rows):
    raw = b"".join(b"\x00" + bytes(v for px in row for v in px) for row in rows)
    def chunk(kind, body):
        return struct.pack(">I", len(body)) + kind + body + struct.pack(">I", zlib.crc32(kind + body) & 0xFFFFFFFF)
    png = (b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", struct.pack(">2I5B", len(rows[0]), len(rows), 8, 2, 0, 0, 0)) +
           chunk(b"IDAT", zlib.compress(raw, 9)) + chunk(b"IEND", b""))
    with open(path, "wb") as f:
        f.write(png)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("out_dir")
    ap.add_argument("--preview")
    ap.add_argument("--size", type=int, default=128)
    args = ap.parse_args()
    if args.size < 4 or args.size & (args.size - 1):
        sys.exit("--size must be a power of two, 4 or more")

    dst = os.path.join(args.out_dir, "mods", "camotest")
    if os.path.exists(dst):
        shutil.rmtree(dst)
    shutil.copytree(os.path.join(HERE, "mod"), dst)

    iwi = make_iwi(draw(args.size))
    iwd = os.path.join(dst, IWD_NAME)
    with zipfile.ZipFile(iwd, "w", zipfile.ZIP_STORED) as z:
        info = zipfile.ZipInfo("images/%s.iwi" % IMAGE_NAME, date_time=(2026, 1, 1, 0, 0, 0))
        info.compress_type = zipfile.ZIP_STORED
        z.writestr(info, iwi)
    print("camotest: %s.iwi %dx%d DXT1, %d bytes (md5 %s)" % (IMAGE_NAME, args.size, args.size, len(iwi),
                                                             hashlib.md5(iwi).hexdigest()))
    print("wrote %s" % dst)

    if args.preview:
        top = decode_iwi_top(iwi)
        tiled = [row + row for row in top] * 2
        write_png(args.preview, tiled)
        print("preview %s" % args.preview)


if __name__ == "__main__":
    main()
