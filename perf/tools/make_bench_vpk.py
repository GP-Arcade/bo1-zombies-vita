#!/usr/bin/env python3
"""Build the BENCHMARK VPK of BO1 Zombies (title BOZB00001) from the known-good release VPK.

Usage: python3 make_bench_vpk.py <base.vpk> <out.vpk> [--preset p1_standard]
           [--title-id BOZB00001] [--title "BO1 Zombies BENCH"] [--log bo1_perf] [--banner BENCH]
--title-id/--title/--log make a separate app per experiment (installs side by side, own LiveArea bubble, own log
ux0:data/bo1zombies/<log>.log and <log>.prev.log), so a whole test suite is installed once and run bubble by bubble.

The base is the hardware-verified Sprint-on-Circle VPK (eboot.bin MD5 42b85f13...). Nothing in the base is modified;
the output is a separate app that installs next to it. Changes, all in the output only:
  eboot.bin   "ux0:data/bo1zombies/cmdline.txt"  -> "app0:bench/cmdline.txt"   (the bench command line ships in the VPK)
              "ux0:data/bo1zombies/bo1_vita.log" -> ".../bo1_perf.log"         (release log is never overwritten)
              "ux0:data/bo1zombies/bo1_vita.prev.log" -> ".../bo1_perf.prev.log"
  param.sfo   TITLE_ID BOZM00001 -> BOZB00001, TITLE/STITLE "BO1 Zombies BENCH"
  icon0.png   "BENCH" banner
  bench/      cmdline.txt (= the chosen preset) and presets/*.txt to swap in with VitaShell
Pure stdlib except Pillow for the icon banner (skipped with a warning if Pillow is missing).
"""
import argparse, hashlib, io, os, struct, sys, zipfile, zlib

BASE_EBOOT_MD5 = '42b85f135813c96b7a701e44d94fb348'   # Sprint on Circle eboot (verified on hardware 2026-12-08)
HERE = os.path.dirname(os.path.abspath(__file__))
PRESETS = os.path.join(HERE, '..', 'bench', 'presets')
TITLE_ID = b'BOZB00001'
TITLE = b'BO1 Zombies BENCH'

NAMES = ('magic version sdk_type header_type metadata_offset header_len elf_filesize self_filesize unknown '
         'self_offset appinfo_offset elf_offset phdr_offset shdr_offset section_info_offset sceversion_offset '
         'controlinfo_offset controlinfo_size padding').split()
FMT = '<4sIHHIQQQQQQQQQQQQQQ'

# (old, new): whole NUL-terminated strings in the text segment; new is padded with NULs to the old length
STRING_PATCHES = [
    (b'ux0:data/bo1zombies/cmdline.txt', b'app0:bench/cmdline.txt'),
    (b'ux0:data/bo1zombies/bo1_vita.log', b'ux0:data/bo1zombies/bo1_perf.log'),
    (b'ux0:data/bo1zombies/bo1_vita.prev.log', b'ux0:data/bo1zombies/bo1_perf.prev.log'),
]


def unpack(d):
    H = dict(zip(NAMES, struct.unpack_from(FMT, d, 0)))
    phnum, = struct.unpack_from('<H', d, H['elf_offset'] + 0x2c)
    sis = [list(struct.unpack_from('<4Q', d, H['section_info_offset'] + i * 32)) for i in range(phnum)]
    segs = [bytearray(zlib.decompress(d[s[0]:s[0] + s[1]]) if s[2] == 2 else d[s[0]:s[0] + s[1]]) for s in sis]
    return H, sis, segs


def repack(d, H, sis, segs):
    out = bytearray(d[:H['header_len']])
    for i, (si, seg) in enumerate(zip(sis, segs)):
        while len(out) % 16:
            out.append(0)
        data = zlib.compress(bytes(seg), 9) if si[2] == 2 else bytes(seg)
        struct.pack_into('<QQ', out, H['section_info_offset'] + i * 32, len(out), len(data))
        out += data
    struct.pack_into('<Q', out, 0x20, len(out))
    return bytes(out)


# Optional --core3 (2026-12-08, thread "Find heavy Vita performance optimizations"): the two places that give the
# game's threads their CPU mask, sceKernelChangeThreadCpuAffinityMask(thread, 0x70000 = user cores 0-2), get
# 0xF0000 (cores 0-3) instead: main thread at 0x810013c0, every engine thread (server, render back end, job workers,
# mixer, ...) at 0x81049368. One byte each in the Thumb-2 modified immediate of `mov.w r1, #0x70000` (4ff4e021 ->
# 4ff47021). Both call sites ignore the return value, so on a Vita without a core-3 unlock plugin (CapUnlocker) the
# call just fails and the thread keeps its default mask; the engine logs the mask actually in force ("now 0x...").
# The hang watchdog (created with 0x70000 at 0x81001386) is left alone: a create with a refused mask would fail.
CORE3_PATCHES = [(0x810013c0, b'\x4f\xf4\xe0\x21', b'\x4f\xf4\x70\x21'),
                 (0x81049368, b'\x4f\xf4\xe0\x21', b'\x4f\xf4\x70\x21')]


def patch_eboot(d, log=b'bo1_perf', core3=False):
    assert 1 <= len(log) <= 8 and all(48 <= c < 123 for c in log), 'log name: up to 8 plain characters (fits the original strings)'
    patches = [STRING_PATCHES[0],
               (STRING_PATCHES[1][0], b'ux0:data/bo1zombies/' + log + b'.log'),
               (STRING_PATCHES[2][0], b'ux0:data/bo1zombies/' + log + b'.prev.log')]
    assert hashlib.md5(d).hexdigest() == BASE_EBOOT_MD5, 'base eboot.bin is not the verified Sprint-on-Circle build'
    H, sis, segs = unpack(d)
    t = segs[0]
    for old, new in patches:
        key = b'\0' + old + b'\0'
        i = t.find(key)
        assert i >= 0 and t.find(key, i + 1) < 0, ('string not found exactly once', old)
        assert len(new) <= len(old)
        t[i + 1:i + 1 + len(old)] = new + b'\0' * (len(old) - len(new))
    if core3:
        for va, old, new in CORE3_PATCHES:
            o = va - 0x81000000
            assert bytes(t[o:o + 4]) == old, ('core3: unexpected bytes', hex(va))
            t[o:o + 4] = new
    out = repack(d, H, sis, segs)
    # self-check: the only differences after unpacking are the patched strings
    _, _, chk = unpack(out)
    assert [len(s) for s in chk] == [len(s) for s in segs] and chk[1:] == segs[1:] and chk[0] == t
    return out


def patch_sfo(d, title_id=TITLE_ID, title=TITLE):
    magic, ver, kt, dt, n = struct.unpack_from('<4sIIII', d, 0)
    d = bytearray(d)
    for i in range(n):
        ko, fmt, ln, mx, do = struct.unpack_from('<HHIII', d, 20 + 16 * i)
        k = bytes(d[kt + ko:d.index(b'\0', kt + ko)])
        new = {b'TITLE_ID': title_id, b'TITLE': title, b'STITLE': title}.get(k)
        if new is None:
            continue
        assert len(new) + 1 <= mx
        d[dt + do:dt + do + mx] = new + b'\0' * (mx - len(new))
        struct.pack_into('<I', d, 20 + 16 * i + 4, len(new) + 1)
    return bytes(d)


def banner_icon(png, text='BENCH'):
    try:
        from PIL import Image, ImageDraw, ImageFont
    except ImportError:
        print('warning: Pillow missing, icon0.png left as it is', file=sys.stderr)
        return png
    im = Image.open(io.BytesIO(png)).convert('RGB')
    w, h = im.size
    dr = ImageDraw.Draw(im)
    dr.rectangle([0, h - 30, w, h], fill=(200, 30, 30))
    try:
        f = ImageFont.truetype('DejaVuSans-Bold.ttf', 22)
    except OSError:
        f = ImageFont.load_default()
    tw = dr.textlength(text, font=f)
    dr.text(((w - tw) / 2, h - 28), text, fill=(255, 255, 255), font=f)
    # LiveArea PNGs must be 8-bit INDEXED (palette) like the originals: a truecolor RGB icon0.png makes the
    # install fail with 0x8010113D (seen on hardware 2026-12-08)
    im = im.quantize(colors=256, method=Image.Quantize.MEDIANCUT, dither=Image.Dither.NONE)
    b = io.BytesIO()
    im.save(b, 'PNG', optimize=True)
    return b.getvalue()


def put(z, name, data):
    zi = zipfile.ZipInfo(name, date_time=(2026, 12, 8, 0, 0, 0))   # fixed date: the same inputs give the same VPK
    zi.compress_type = zipfile.ZIP_DEFLATED
    z.writestr(zi, data)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('base')
    ap.add_argument('out')
    ap.add_argument('--preset', default='p1_standard')
    ap.add_argument('--title-id', default=TITLE_ID.decode())
    ap.add_argument('--title', default=TITLE.decode())
    ap.add_argument('--log', default='bo1_perf')
    ap.add_argument('--banner', default='BENCH')
    ap.add_argument('--core3', action='store_true', help='let the threads use CPU core 3 (needs a core-3 unlock plugin)')
    a = ap.parse_args()
    import re as _re
    assert _re.fullmatch(r'[A-Z]{4}\d{5}', a.title_id), 'title ID: 4 capital letters + 5 digits'
    assert a.title_id != 'BOZM00001', 'never reuse the release title ID'
    zin = zipfile.ZipFile(a.base)
    presets = {f[:-4]: open(os.path.join(PRESETS, f), 'rb').read() for f in sorted(os.listdir(PRESETS)) if f.endswith('.txt')}
    assert a.preset in presets, sorted(presets)
    with zipfile.ZipFile(a.out, 'w', zipfile.ZIP_DEFLATED) as zout:
        for info in zin.infolist():
            data = zin.read(info)
            if info.filename == 'eboot.bin':
                data = patch_eboot(data, a.log.encode(), a.core3)
            elif info.filename == 'sce_sys/param.sfo':
                data = patch_sfo(data, a.title_id.encode(), a.title.encode())
            elif info.filename == 'sce_sys/icon0.png':
                data = banner_icon(data, a.banner)
            put(zout, info.filename, data)
        put(zout, 'bench/cmdline.txt', presets[a.preset])
        for k, v in presets.items():
            put(zout, 'bench/presets/%s.txt' % k, v)
    zchk = zipfile.ZipFile(a.out)
    for n in zchk.namelist():   # every LiveArea/system PNG must stay 8-bit palette, as in the base VPK
        if n.startswith('sce_sys/') and n.endswith('.png'):
            png = zchk.read(n)
            assert png[24] == 8 and png[25] == 3, (n, 'not 8-bit indexed PNG: depth %d color type %d' % (png[24], png[25]))
    eb = zchk.read('eboot.bin')
    print('wrote', a.out, 'preset', a.preset, 'eboot md5', hashlib.md5(eb).hexdigest(),
          'vpk md5', hashlib.md5(open(a.out, 'rb').read()).hexdigest())


if __name__ == '__main__':
    main()
