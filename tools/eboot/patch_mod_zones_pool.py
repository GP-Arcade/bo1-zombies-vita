#!/usr/bin/env python3
"""Let +set bo1_mod_zones work on the PS Vita: two small eboot.bin patches (mods/hellhounds needs them).

Usage: python3 patch_mod_zones_pool.py <in.vpk> <out.vpk>

1. With "bo1_mod_zones" on the command line, the zone pool set-up (PMem_Init caller, 0x812d6680..0x812d6810) adds
256 MB to the pool (128 MB a zone past two): 0x812d67d0 `cmp r5,#2 / ite gt / lslgt r5,r5,#27 / movle.w r5,#0x10000000`
then 0x812d67da `add r7, r5` (r7 = the pool size from the free user memory, 288 MB of 314 MB on the Vita). That is the
PC sizing: on the Vita the 544 MB VirtualAlloc fails and the game stops at its first zone ("Could not allocate 0.00 MB of
type 'temp' for zone 'en_code_pre_gfx_mp' needed an additional -544.00 MB"). The patch turns `add r7, r5` (2f 44) into a
NOP (00 bf): the pool stays as it is without the dvar. Measured in Vita3K with the user's converted data: Ascension +
Kino der Toten (bo1_mod_zones zombie_theater) load into it with 226 MB used, 68 MB of 288 free.

2. Quitting such a game to the menu stopped the app with "free does not match allocation": the zone pool is a stack per
side (Low/High) and PMem_Free (0x812d62ca) only frees the top entry; the map's zone (zombie_cosmodrome) is freed while
the extra zone's own entries are still above it. PMem_Free already marks the entry free (0x812d64e2) and, when the top
entry is freed, pops every marked entry under it (0x812d6540 loop); only the error call blocked the out-of-order case.
The patch removes that call (0x812d64ee `bl Com_Error`, 95 f7 69 fd -> 00 bf 00 bf): the entry stays marked and goes when
what is above it goes. The bl has its own SCE relocation (segment 2, R_ARM_THM_CALL, type 10, offset 0x2d64ee, addend
0x26bfc1) which the loader would apply over the NOPs; its type becomes R_ARM_NONE (0). Before the next game nothing is lost either way: START relaunches the app (Sys_RelaunchWith).
Retail play never frees out of order, so it never reached that call.

Nothing else changes (param.sfo, title ID BOZM00001, icons: the output installs over the same app). The input may be
the upstream release VPK or the Sprint-on-Circle build: the instruction is the same in both; its bytes and their
neighbours are checked before patching.
"""
import hashlib, os, struct, sys, zipfile, zlib

NAMES = ('magic version sdk_type header_type metadata_offset header_len elf_filesize self_filesize unknown '
         'self_offset appinfo_offset elf_offset phdr_offset shdr_offset section_info_offset sceversion_offset '
         'controlinfo_offset controlinfo_size padding').split()
FMT = '<4sIHHIQQQQQQQQQQQQQQ'
SEG0 = 0x81000000
# (address, bytes before, old, new, bytes after)
PATCHES = [
    # cmp r5,#2 ; ite gt ; lslgt r5,r5,#27 ; movle.w r5,#0x10000000 ; [add r7,r5] ; mov.w r1,#0x1000
    (0x812d67da, '022dccbfed064ff08055', '2f44', '00bf', '4ff48051'),
    # movw r1,#0xfa74 ; movt r1,#0x818e ("free does not match allocation") ; [bl Com_Error] ; b 0x812d6488
    (0x812d64ee, '4ff67421c8f28e11', '95f769fd', '00bf00bf', 'c9e7'),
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


def patch_eboot(d):
    H, sis, segs = unpack(d)
    t = segs[0]
    for va, before, old, new, after in PATCHES:
        before, old, new, after = (bytes.fromhex(x) for x in (before, old, new, after))
        o = va - SEG0
        got = bytes(t[o - len(before):o + len(old) + len(after)])
        if got == before + new + after:
            raise SystemExit('eboot.bin is already patched')
        if got != before + old + after:
            raise SystemExit('unexpected code at 0x%x: %s (not a known BO1 Zombies Vita eboot)' % (va, got.hex()))
        t[o:o + len(old)] = new
    # the bl's relocation (see 2.): type 10 -> 0
    r = segs[2]
    hits = [k for k in range(0, len(r), 12) if struct.unpack_from('<3I', r, k) == (0xa00, 0x26bfc1, 0x2d64ee)]
    if len(hits) != 1:
        raise SystemExit('the Com_Error call relocation was not found exactly once (%d)' % len(hits))
    struct.pack_into('<I', r, hits[0], 0)
    out = repack(d, H, sis, segs)
    _, _, chk = unpack(out)
    assert chk == segs
    return out


def main():
    src, dst = sys.argv[1], sys.argv[2]
    zin = zipfile.ZipFile(src)
    with zipfile.ZipFile(dst, 'w', zipfile.ZIP_DEFLATED) as zout:
        for i in zin.infolist():
            data = zin.read(i.filename)
            if i.filename == 'eboot.bin':
                print('eboot.bin in  md5', hashlib.md5(data).hexdigest())
                data = patch_eboot(data)
                print('eboot.bin out md5', hashlib.md5(data).hexdigest())
            zi = zipfile.ZipInfo(i.filename, i.date_time)
            zi.compress_type = zipfile.ZIP_DEFLATED
            zi.external_attr = i.external_attr
            zout.writestr(zi, data)
    print(dst, hashlib.md5(open(dst, 'rb').read()).hexdigest())


if __name__ == '__main__':
    main()
