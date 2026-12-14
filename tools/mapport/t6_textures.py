"""t6_textures.py - the textures t6_export.py listed, read from Black Ops 2's own .ipak files.

    py -3 t6_textures.py C:\\port\\export\\zm_transit_images.txt "<Black Ops II folder>\\zone\\all" C:\\port\\export
    py -3 t6_textures.py C:\\port\\guns\\guns_images.txt "<Black Ops II folder>\\zone\\all" C:\\port\\guns
    py -3 t6_textures.py --diagnose "<Black Ops II folder>\\zone\\all"     (only describes the .ipak files)

It writes <out>\\_images\\<name>.png for every texture it finds (the names the .mtl files already point at),
<name>.dds beside it with the game's own compressed data (normal and specular maps keep their exact format there), and
<out>\\textures_report.txt: how many were found, how each was matched, the formats, and what was not found.
Everything stays on your PC. Only textures_report.txt is for me: it holds counts and names, no pictures.

Needs numpy and Pillow (py -3 -m pip install numpy pillow). Reads the .ipak files only; changes nothing.

What the .ipak format is taken to be (public format knowledge; the report says when the files disagree):
  header   u32 magic "KAPI", u32 version, u32 file size, u32 section count, then 16-byte sections:
           u32 type (1 index, 2 data), u32 offset, u32 size, u32 item count
  index    16 bytes an item: u32 key A, u32 key B (a data hash and a name hash), u32 offset in the data section,
           u32 size
  data     an item is a run of blocks. A block starts on a 128-byte boundary with a 128-byte header: u32 (offset in
           the item, low 24 bits; command count, high 8 bits), then 31 u32 commands (size, low 24 bits; kind, high
           8 bits: 0 stored, 1 LZO1X, 0xCF skipped). The commands' data follows the header.
"""
import argparse
import glob
import os
import re
import struct
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import lzo1x  # noqa: E402
import tools_version  # noqa: E402

MAGICS = (b"KAPI", b"IPAK")
BLOCK_ALIGN = 0x80
COLOR_SEMANTIC = 2


class IpakError(Exception):
    pass


def safe_file(name):
    return re.sub(r'[<>:"/\\|?*\s]', "_", name)


# ---------------------------------------------------------------- hashes
def r_hash(name, lower=True, seed=0):
    """the engine's string hash (33 * h ^ c), the usual way image names are hashed"""
    h = seed
    for ch in name.encode("latin-1", "replace"):
        c = ch | 0x20 if lower else ch
        h = ((h * 33) ^ c) & 0xFFFFFFFF
    return h


def name_hashes(name):
    hs = set()
    for n in (name, name.lower()):
        for lower in (True, False):
            hs.add(r_hash(n, lower))
    return hs


# ---------------------------------------------------------------- the .ipak files
class Ipak:
    def __init__(self, path):
        self.path = path
        self.f = open(path, "rb")
        head = self.f.read(16)
        if len(head) < 16 or head[:4] not in MAGICS:
            raise IpakError("%s: not an .ipak file (starts %r)" % (os.path.basename(path), head[:4]))
        self.magic = head[:4]
        self.version, self.file_size, nsec = struct.unpack_from("<3I", head, 4)
        if not 0 < nsec < 64:
            raise IpakError("%s: %d sections" % (os.path.basename(path), nsec))
        self.sections = [struct.unpack("<4I", self.f.read(16)) for _ in range(nsec)]
        idx = [s for s in self.sections if s[0] == 1]
        dat = [s for s in self.sections if s[0] == 2]
        if not idx or not dat:
            raise IpakError("%s: sections %s" % (os.path.basename(path), [s[0] for s in self.sections]))
        _t, ioff, _isize, icount = idx[0]
        self.data_off, self.data_size = dat[0][1], dat[0][2]
        self.f.seek(ioff)
        raw = self.f.read(16 * icount)
        self.entries = [struct.unpack_from("<4I", raw, 16 * i) for i in range(len(raw) // 16)]

    def describe(self):
        lines = ["%s: magic %s, version 0x%x, %d bytes, %d items" % (
            os.path.basename(self.path), self.magic.decode(), self.version, self.file_size, len(self.entries))]
        for s in self.sections:
            lines.append("  section type %d at 0x%x, %d bytes, %d items" % s)
        for e in self.entries[:4]:
            lines.append("  item keys %08x %08x, offset 0x%x, size %d" % e)
        if self.entries:
            e = self.entries[0]
            self.f.seek(self.data_off + e[2])
            h = self.f.read(BLOCK_ALIGN)
            w = struct.unpack("<32I", h)
            lines.append("  first item's first block: %08x | %s" % (w[0], " ".join("%08x" % x for x in w[1:6])))
        return lines

    def read_item(self, entry, want=None):
        """the item's bytes, uncompressed. want: stop once this many bytes are out"""
        _a, _b, off, size = entry
        start = pos = self.data_off + off
        end = start + size
        out = bytearray()
        f = self.f
        while pos < end:
            f.seek(pos)
            head = f.read(BLOCK_ALIGN)
            if len(head) < BLOCK_ALIGN:
                raise IpakError("block header cut off")
            w = struct.unpack("<32I", head)
            count = w[0] >> 24
            if count > 31:
                raise IpakError("block at 0x%x has %d commands" % (pos, count))
            pos += BLOCK_ALIGN
            for c in w[1:1 + count]:
                n, kind = c & 0xFFFFFF, c >> 24
                if kind == 0:
                    f.seek(pos)
                    out += f.read(n)
                elif kind == 1:
                    f.seek(pos)
                    out += lzo1x.decompress(f.read(n))
                elif kind == 0xCF:
                    pass
                else:
                    raise IpakError("block at 0x%x: command kind 0x%x" % (pos - BLOCK_ALIGN, kind))
                pos += n
            if want and len(out) >= want:
                break
            if count == 0:
                break
            pos = (pos + BLOCK_ALIGN - 1) & ~(BLOCK_ALIGN - 1)
        return bytes(out)


def open_ipaks(folder, log):
    paks = []
    for p in sorted(set(glob.glob(os.path.join(folder, "*.ipak")) + glob.glob(os.path.join(folder, "*", "*.ipak")))):
        try:
            paks.append(Ipak(p))
        except (IpakError, OSError, struct.error) as e:
            log("skipped %s" % e)
    return paks


# ---------------------------------------------------------------- formats
FORMATS = (("BC1", 4, 8), ("BC3", 4, 16), ("RGBA8", 1, 4))  # name, block size, bytes a block
HEADER_SIZES = (64, 0, 32, 16, 128)  # the game puts a 64-byte header before the pixels (seen on Gisel's files)
NORMAL_RE = re.compile(r"(_nml\d*|_n|_nor|normal)(_|$)", re.I)
# the 64-byte header is an IWi one ("IWi", version 27): byte 4 is the format, then flags, width, height, depth
# (confirmed on Gisel's 96 gun textures: 0x0B BC1, 0x0C BC2, 0x0D BC3, 0x0E BC5)
IWI_FORMATS = {0x0B: "BC1", 0x0C: "BC2", 0x0D: "BC3", 0x0E: "BC5", 0x01: "RGBA8"}


def looks_normal(name, semantic):
    return bool(NORMAL_RE.search(name.lstrip("~-$")))


def split_header(data, w, h, semantic):
    """(header bytes, pixel bytes, format, levels, exact)"""
    for hs in HEADER_SIZES:
        if len(data) <= hs:
            continue
        fmt, levels, exact = guess_format(len(data) - hs, w, h, semantic)
        if exact:
            return data[:hs], data[hs:], fmt, levels, True
    fmt, levels, exact = guess_format(len(data) - 64, w, h, semantic)
    return data[:64], data[64:], fmt, levels, False


def level_bytes(w, h, block, nbytes):
    return max(1, (w + block - 1) // block) * max(1, (h + block - 1) // block) * nbytes


def guess_format(size, w, h, semantic):
    """(format, mip levels) whose sizes add up to exactly size, else the best partial guess"""
    for name, block, nbytes in FORMATS:
        total, lw, lh = 0, w, h
        for lv in range(1, 16):
            total += level_bytes(lw, lh, block, nbytes)
            if total == size:
                return name, lv, True
            if total > size or (lw == 1 and lh == 1):
                break
            lw, lh = max(1, lw // 2), max(1, lh // 2)
    # not exact: take the format whose top level fits, densest first that leaves a sensible remainder
    for name, block, nbytes in FORMATS[::-1]:
        if level_bytes(w, h, block, nbytes) <= size and size < 2 * level_bytes(w, h, block, nbytes):
            return name, 1, False
    return ("BC1" if semantic == COLOR_SEMANTIC else "BC3"), 1, False


def bc4_channel(blocks8, nb):
    """one BC4 channel: blocks8 is (nb, 8) uint8; returns (nb, 16) int"""
    import numpy as np
    a0 = blocks8[:, 0].astype(np.int32)
    a1 = blocks8[:, 1].astype(np.int32)
    ab = np.zeros(nb, np.uint64)
    for i in range(6):
        ab |= blocks8[:, 2 + i].astype(np.uint64) << np.uint64(8 * i)
    asel = np.stack([((ab >> np.uint64(3 * i)) & np.uint64(7)).astype(np.int64) for i in range(16)], 1)
    apal = np.zeros((nb, 8), np.int32)
    apal[:, 0], apal[:, 1] = a0, a1
    big = a0 > a1
    for i in range(1, 7):
        apal[:, 1 + i] = np.where(big, ((7 - i) * a0 + i * a1) // 7, apal[:, 1 + i])
    for i in range(1, 5):
        apal[:, 1 + i] = np.where(~big, ((5 - i) * a0 + i * a1) // 5, apal[:, 1 + i])
    apal[:, 6] = np.where(~big, 0, apal[:, 6])
    apal[:, 7] = np.where(~big, 255, apal[:, 7])
    return np.take_along_axis(apal, asel, 1)


def decode(fmt, data, w, h):
    import numpy as np
    if fmt == "BC5":
        bw, bh = max(1, (w + 3) // 4), max(1, (h + 3) // 4)
        nb = bw * bh
        blocks = np.frombuffer(data, np.uint8, nb * 16).reshape(nb, 16)
        r = bc4_channel(blocks[:, :8], nb)
        g = bc4_channel(blocks[:, 8:], nb)
        x, y = r / 127.5 - 1, g / 127.5 - 1
        b = (np.sqrt(np.clip(1 - x * x - y * y, 0, 1)) * 127.5 + 127.5).astype(np.int32)
        px = np.stack([r, g, b, np.full_like(r, 255)], 2).astype(np.uint8)
        img = px.reshape(bh, bw, 4, 4, 4).transpose(0, 2, 1, 3, 4).reshape(bh * 4, bw * 4, 4)
        return img[:h, :w]
    if fmt == "RGBA8":
        a = np.frombuffer(data, np.uint8, w * h * 4).reshape(h, w, 4)
        return a[:, :, [2, 1, 0, 3]]  # stored B G R A
    bw, bh = max(1, (w + 3) // 4), max(1, (h + 3) // 4)
    nb = bw * bh
    bsize = 8 if fmt == "BC1" else 16
    blocks = np.frombuffer(data, np.uint8, nb * bsize).reshape(nb, bsize)
    col = blocks[:, -8:]
    c0 = col[:, 0].astype(np.uint32) | (col[:, 1].astype(np.uint32) << 8)
    c1 = col[:, 2].astype(np.uint32) | (col[:, 3].astype(np.uint32) << 8)

    def rgb(c):
        r = ((c >> 11) & 31) * 255 // 31
        g = ((c >> 5) & 63) * 255 // 63
        b = (c & 31) * 255 // 31
        return np.stack([r, g, b], 1).astype(np.int32)

    p0, p1 = rgb(c0), rgb(c1)
    four = (c0 > c1) | (fmt != "BC1")
    p2 = np.where(four[:, None], (2 * p0 + p1) // 3, (p0 + p1) // 2)
    p3 = np.where(four[:, None], (p0 + 2 * p1) // 3, 0)
    pal = np.stack([p0, p1, p2, p3], 1)  # nb, 4, 3
    alpha_pal = np.full((nb, 4), 255, np.int32)
    if fmt == "BC1":
        alpha_pal[:, 3] = np.where(four, 255, 0)
    idx = col[:, 4:8].astype(np.uint32)
    bits = idx[:, 0] | (idx[:, 1] << 8) | (idx[:, 2] << 16) | (idx[:, 3] << 24)
    sel = np.stack([(bits >> (2 * i)) & 3 for i in range(16)], 1)  # nb, 16
    rgbpx = np.take_along_axis(pal, sel[:, :, None].repeat(3, 2).astype(np.int64), 1)  # nb, 16, 3
    apx = np.take_along_axis(alpha_pal, sel.astype(np.int64), 1)
    if fmt == "BC3":
        apx = bc4_channel(blocks[:, :8], nb)
    if fmt == "BC2":  # 4 bits of alpha a pixel, stored as is
        ab = blocks[:, :8].astype(np.int32)
        apx = np.stack([((ab[:, i // 2] >> (4 * (i & 1))) & 15) * 17 for i in range(16)], 1)
    px = np.concatenate([rgbpx, apx[:, :, None]], 2).astype(np.uint8)  # nb, 16, 4
    img = px.reshape(bh, bw, 4, 4, 4).transpose(0, 2, 1, 3, 4).reshape(bh * 4, bw * 4, 4)
    return img[:h, :w]


def dds_bytes(fmt, data, w, h, levels):
    flags = 0x1 | 0x2 | 0x4 | 0x1000 | (0x20000 if levels > 1 else 0)
    if fmt == "RGBA8":
        pf = struct.pack("<8I", 32, 0x41, 0, 32, 0xFF0000, 0xFF00, 0xFF, 0xFF000000)
        pitch = w * 4
        flags |= 0x8
    else:
        pf = struct.pack("<2I4s5I", 32, 0x4, {"BC1": b"DXT1", "BC2": b"DXT3", "BC3": b"DXT5", "BC5": b"ATI2"}[fmt], 0, 0, 0, 0, 0)
        pitch = level_bytes(w, h, 4, 8 if fmt == "BC1" else 16)
        flags |= 0x80000
    caps = 0x1000 | (0x400008 if levels > 1 else 0)
    head = struct.pack("<4s7I44x", b"DDS ", 124, flags, h, w, pitch, 0, levels) + pf + struct.pack("<4I4x", caps, 0, 0, 0)
    return head + data


# ---------------------------------------------------------------- the list from t6_export.py
def read_list(path):
    rows = []
    cols = None
    with open(path, encoding="utf-8") as f:
        for ln in f:
            if ln.startswith("#"):
                cols = ln[1:].split()
                continue
            v = ln.split()
            if not v or not cols:
                continue
            rows.append(dict(zip(cols, v)))
    return rows


def as_int(row, key, base=10, default=0):
    try:
        return int(row.get(key, default), base)
    except (TypeError, ValueError):
        return default


def build_index(paks):
    idx = {}
    for pi, p in enumerate(paks):
        for e in p.entries:
            for slot, key in ((0, e[0]), (1, e[1])):
                for k in (key, key & 0x1FFFFFFF):
                    idx.setdefault(k, []).append((pi, slot, e))
    return idx


def find_item(row, idx):
    """[(pak number, entry)] for the image, best first, and how it was matched"""
    mem_hash = as_int(row, "hash", 16, None)
    part_hash = as_int(row, "part_hash", 16, None)
    nh = name_hashes(row["name"])
    if mem_hash:
        nh |= {mem_hash, mem_hash & 0x1FFFFFFF}
    found = {}
    how = {}
    for h in nh:
        for pi, slot, e in idx.get(h, ()):
            found[(pi, e)] = True
            other = e[1 - slot]
            if part_hash and other in (part_hash, part_hash & 0x1FFFFFFF):
                how[(pi, e)] = "name+data hash (key %s)" % "AB"[slot]
            else:
                how.setdefault((pi, e), ("memory name hash" if h in (mem_hash, (mem_hash or 0) & 0x1FFFFFFF)
                                          else "name hash") + " (key %s)" % "AB"[slot])
    if part_hash and not found:
        for h in (part_hash, part_hash & 0x1FFFFFFF):
            for pi, slot, e in idx.get(h, ()):
                found[(pi, e)] = True
                how[(pi, e)] = "data hash only (key %s)" % "AB"[slot]
    items = sorted(found, key=lambda k: ("name+data" not in how[k], -k[1][3]))
    return items, how


def run(list_path, ipak_dir, out, log=print):
    import numpy as np  # noqa: F401  (checked early: the decoder needs it)
    from PIL import Image
    paks = open_ipaks(ipak_dir, log)
    if not paks:
        log("no .ipak files found in %s" % ipak_dir)
        return 1
    rows = read_list(list_path)
    idx = build_index(paks)
    img_dir = os.path.join(out, "_images")
    os.makedirs(img_dir, exist_ok=True)
    report = ["t6_textures.py report", "list: %s (%d images)" % (os.path.basename(list_path), len(rows)), ""]
    for p in paks:
        report.append("%s: %d items" % (os.path.basename(p.path), len(p.entries)))
    report.append("")
    stats = {"found": 0, "png": 0, "missing": 0, "failed": 0, "inexact": 0}
    hows, fmts, heads = {}, {}, {}
    detail, table = [], []
    for row in rows:
        name = row["name"]
        w = as_int(row, "part_width") or as_int(row, "width")
        h = as_int(row, "part_height") or as_int(row, "height")
        sem = as_int(row, "semantic")
        items, how = find_item(row, idx)
        if not items:
            stats["missing"] += 1
            detail.append("missing  %s  %dx%d hash %s part %s" % (name, w, h, row.get("hash"), row.get("part_hash")))
            continue
        pi, e = items[0]
        try:
            data = paks[pi].read_item(e)
        except (IpakError, lzo1x.LzoError, OSError, struct.error) as ex:
            stats["failed"] += 1
            detail.append("failed   %s  %s: %s" % (name, os.path.basename(paks[pi].path), ex))
            continue
        stats["found"] += 1
        hows[how[(pi, e)]] = hows.get(how[(pi, e)], 0) + 1
        head, data, fmt, levels, exact = split_header(data, w, h, sem)
        why = "size"
        bpp = {"BC1": 4, "BC2": 8, "BC3": 8, "BC5": 8, "RGBA8": 32}
        if head[:3] == b"IWi" and head[4] in IWI_FORMATS and bpp[IWI_FORMATS[head[4]]] == bpp[fmt]:
            fmt, why = IWI_FORMATS[head[4]], "header"
        elif fmt == "BC3" and looks_normal(name, sem):
            fmt, why = "BC5", "name"
        fmts[fmt] = fmts.get(fmt, 0) + 1
        heads[len(head)] = heads.get(len(head), 0) + 1
        if not exact:
            stats["inexact"] += 1
        table.append("%-44s %4dx%-4d %8d  hdr %2d  sem %2d  %-5s %-6s %s  %s" % (
            name[:44], w, h, len(data), len(head), sem, fmt, why, "exact" if exact else "SIZE?",
            head[:24].hex()))
        base = os.path.join(img_dir, safe_file(name))
        with open(base + ".dds", "wb") as f:
            f.write(dds_bytes(fmt, data, w, h, levels))
        try:
            Image.fromarray(decode(fmt, data, w, h), "RGBA").save(base + ".png")
            stats["png"] += 1
        except (ValueError, TypeError) as ex:
            detail.append("no png   %s  %s" % (name, ex))
    summary = ("found %(found)d, pictures written %(png)d, not found %(missing)d, unreadable %(failed)d, "
               "size not an exact match %(inexact)d" % stats)
    report.append(summary)
    report.append("matched by: " + ", ".join("%s %d" % kv for kv in sorted(hows.items())))
    report.append("formats: " + ", ".join("%s %d" % kv for kv in sorted(fmts.items())))
    report.append("header bytes before the pixels: " + ", ".join("%d: %d" % kv for kv in sorted(heads.items())))
    report.append("")
    report += detail[:400]
    if len(detail) > 400:
        report.append("... and %d more lines" % (len(detail) - 400))
    report.append("")
    report.append("every texture: name, size, pixel bytes, header bytes, semantic, format, chosen by, sizes add up, "
                  "first 24 header bytes")
    report += table[:600]
    if len(table) > 600:
        report.append("... and %d more" % (len(table) - 600))
    with open(os.path.join(out, "textures_report.txt"), "w", encoding="utf-8") as f:
        f.write("\n".join([tools_version.stamp()] + report) + "\n")
    log(summary)
    log("pictures in %s, report in %s" % (img_dir, os.path.join(out, "textures_report.txt")))
    return 0


def main(argv=None):
    ap = argparse.ArgumentParser(description="read the textures t6_export.py listed from Black Ops 2's .ipak files")
    ap.add_argument("--diagnose", metavar="IPAK_FOLDER", help="only describe the .ipak files in this folder")
    ap.add_argument("images_txt", nargs="?")
    ap.add_argument("ipak_folder", nargs="?")
    ap.add_argument("out", nargs="?")
    a = ap.parse_args(argv)
    if a.diagnose:
        for p in open_ipaks(a.diagnose, print):
            print("\n".join(p.describe()))
        return 0
    if not (a.images_txt and a.ipak_folder and a.out):
        ap.error("give the images list, the folder with the .ipak files, and the output folder")
    return run(a.images_txt, a.ipak_folder, a.out)


if __name__ == "__main__":
    sys.exit(main())
