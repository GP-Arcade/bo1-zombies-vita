"""t6_textures_selftest.py - runs t6_textures.py on a made-up .ipak (no game data) and checks the pictures.

    py -3 t6_textures_selftest.py
"""
import os
import struct
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import lzo1x  # noqa: E402
import t6_textures as tt  # noqa: E402

# 1392 bytes of a 32x32 BC3 texture with all its levels: alpha 128, solid green, as LZO1X (made with liblzo2)
GREEN_BC3_LZO = bytes.fromhex("148080008200e00704007c00200000000000443c00110000")

FAILS = []


def check(what, ok):
    print(("ok    " if ok else "FAIL  ") + what)
    if not ok:
        FAILS.append(what)


def bc1_red(w, h):
    blk = struct.pack("<2H", 0xF800, 0x0000) + bytes(4)  # every pixel colour 0: red
    out, lw, lh = b"", w, h
    while True:
        out += blk * (max(1, (lw + 3) // 4) * max(1, (lh + 3) // 4))
        if lw == 1 and lh == 1:
            return out
        lw, lh = max(1, lw // 2), max(1, lh // 2)


def make_ipak(path, items):
    """items: [(key A, key B, [(kind, bytes), ...] blocks of commands)]"""
    data = bytearray()
    index = []
    for ka, kb, blocks in items:
        off = len(data)
        for cmds in blocks:
            head = [len(cmds) << 24] + [len(b) | (k << 24) for k, b in cmds]
            head += [0] * (32 - len(head))
            data += struct.pack("<32I", *head)
            for _k, b in cmds:
                data += b
            data += bytes(-len(data) % 128)
        index.append(struct.pack("<4I", ka, kb, off, len(data) - off))
    idx = b"".join(index)
    head_size = 16 + 2 * 16
    idx_off = head_size
    data_off = (idx_off + len(idx) + 127) & ~127
    total = data_off + len(data)
    with open(path, "wb") as f:
        f.write(b"KAPI" + struct.pack("<3I", 0x50000, total, 2))
        f.write(struct.pack("<4I", 1, idx_off, len(idx), len(items)))
        f.write(struct.pack("<4I", 2, data_off, len(data), len(items)))
        f.write(idx)
        f.write(bytes(data_off - idx_off - len(idx)))
        f.write(data)


def main():
    from PIL import Image
    check("LZO blob decodes to 1392 bytes", len(lzo1x.decompress(GREEN_BC3_LZO)) == 1392)
    tmp = tempfile.mkdtemp(prefix="t6t_")
    pak_dir = os.path.join(tmp, "zone", "all")
    os.makedirs(pak_dir)
    red = bytes(range(64)) + bc1_red(64, 64)  # the game's 64-byte header, then the pixels
    flat = bytes([128, 128, 0, 0, 0, 0, 0, 0]) * 2  # a BC5 block: x and y 128 (a normal pointing straight out)
    nml = bytes(64) + flat * (16 + 4 + 1 + 1 + 1)  # 16x16 and its smaller levels
    red_name, green_name, lost = "~-gt6_wpn_test_c", "t6_wpn_test_glow", "t6_not_in_any_pak"
    nml_name = "mtl_t6_wpn_test_nml"
    # red: matched by the image's own hash from memory plus its data hash; split across two blocks, stored
    mem_hash, part_hash = 0x12345678, 0x0ABCDEF0
    half = len(red) // 2
    make_ipak(os.path.join(pak_dir, "zm.ipak"), [
        (part_hash, mem_hash, [[(0, red[:half])], [(0xCF, bytes(16)), (0, red[half:])]]),
        (0x1111, 0x2222, [[(0, bytes(64))]]),
        (0x4444, tt.r_hash(nml_name), [[(0, nml)]]),
    ])
    # green: only its name hash (computed from the name), LZO compressed
    make_ipak(os.path.join(pak_dir, "base.ipak"), [
        (0x33333333, tt.r_hash(green_name), [[(1, GREEN_BC3_LZO)]]),
    ])
    with open(os.path.join(pak_dir, "broken.ipak"), "wb") as f:
        f.write(b"nope" + bytes(60))
    lst = os.path.join(tmp, "guns_images.txt")
    with open(lst, "w", encoding="utf-8") as f:
        f.write("# name width height levels streaming base_size map_type semantic hash parts part_hash part_size "
                "part_offset part_width part_height part_info\n")
        f.write("%s 64 64 7 1 0 3 2 %08x 1 %08x %d 0 64 64 0\n" % (red_name, mem_hash, part_hash, len(red)))
        f.write("%s 32 32 6 1 0 3 5 deadbeef 1 00000000 1392 0 0 0 0\n" % green_name)
        f.write("%s 16 16 1 1 0 3 2 0badf00d 1 00000001 128 0 16 16 0\n" % lost)
        f.write("%s 16 16 5 1 0 3 0 00000000 1 00000000 368 0 16 16 0\n" % nml_name)
    out = os.path.join(tmp, "out")
    logs = []
    rc = tt.run(lst, pak_dir, out, log=logs.append)
    print("\n".join("    " + x for x in logs))
    check("run finishes", rc == 0)
    check("broken .ipak skipped with a note", any("broken.ipak" in x for x in logs))
    rp = os.path.join(out, "_images", tt.safe_file(red_name) + ".png")
    gp = os.path.join(out, "_images", tt.safe_file(green_name) + ".png")
    check("red picture written", os.path.exists(rp))
    check("green picture written", os.path.exists(gp))
    if os.path.exists(rp):
        im = Image.open(rp).convert("RGBA")
        check("red is 64x64 and red", im.size == (64, 64) and im.getpixel((10, 50)) == (255, 0, 0, 255))
    if os.path.exists(gp):
        im = Image.open(gp).convert("RGBA")
        check("green is 32x32 and green with alpha 128", im.size == (32, 32) and im.getpixel((5, 5)) == (0, 255, 0, 128))
    check("dds beside it", os.path.exists(os.path.join(out, "_images", tt.safe_file(red_name) + ".dds")))
    rep = open(os.path.join(out, "textures_report.txt"), encoding="utf-8").read()
    check("report: 3 found, 1 missing", "found 3, pictures written 3, not found 1" in rep)
    check("report: 64-byte header found and every size adds up",
          "64: 2" in rep and "0: 1" in rep and "size not an exact match 0" in rep)
    npth = os.path.join(out, "_images", nml_name + ".png")
    if os.path.exists(npth):
        px = Image.open(npth).convert("RGBA").getpixel((7, 7))
        check("normal map read as BC5: flat normal is (128, 128, 255)", px[:2] == (128, 128) and px[2] >= 254)
    check("report: how matched", "name+data hash" in rep and "name hash" in rep)
    check("report: formats BC1, BC3 and BC5", "BC1 1" in rep and "BC3 1" in rep and "BC5 1" in rep)
    check("report names the missing one", "missing  " + lost in rep)
    d = tt.Ipak(os.path.join(pak_dir, "zm.ipak")).describe()
    check("diagnose describes the file", "3 items" in d[0] and "section type 2" in d[2])
    print("all checks passed" if not FAILS else "%d checks FAILED" % len(FAILS))
    return 1 if FAILS else 0


if __name__ == "__main__":
    sys.exit(main())
