"""slim_mod_zone.py - cut a converted mod zone (mod.ff) down to the assets a small mod needs, so that it can ship
next to the game's own zones without changing anything else in the game.

    python -I tools/mods/slim_mod_zone.py <mod.ff> <retail zone dir> <keep.txt> <out.ff> [--report out.txt]

A mod zone's assets win over the game's own of the same name (a converted Nuketown mod.ff turns the zombies' eyes
blue, the perk icons BO2-style and the M1911 into an M9). This tool, from the converter's own zone reader
(converter/zonereader) and re-packer (converter/tools/zone_repack.py):
  1. renames every asset the zone registers (inline ones too) whose name the game's zones also use - its first
     letter becomes "~", so the game's own asset is found by name again (types: models, materials, effects,
     weapons, anims, raw files, string tables, physics presets, DDLs; never images or technique sets, which the
     Vita looks up by name for their pixels and programs),
  2. leaves out the geometry of every model not kept (it stays, with its name, and draws nothing),
  3. empties every anim not kept (its name and length stay),
  4. replaces every loaded sound not kept by one block of silence.
keep.txt: one name a line, "model <name>", "anim <name>" or "sound <name>" (a sound by its file name, as the zone
reader's snddump_usage.txt lists it), "keepname <name>" (an asset that keeps its name although the game has one of
that name), '#' comments. The kept models', anims' and sounds' assets keep their names unless the game has them too.
The zone's layout is replayed by zone_repack (every block offset re-encoded), as for the converter's own zones.
Never writes next to its input; the zones are the user's own data and stay out of git.
"""
import argparse
import os
import struct
import sys
import tempfile
import zlib

HERE = os.path.dirname(os.path.abspath(__file__))
CONV = os.path.join(HERE, "..", "..", "converter")
sys.path.insert(0, os.path.join(CONV, "zonereader"))
sys.path.insert(0, os.path.join(CONV, "tools"))
import zr_runtime  # noqa: E402
import zr_load_gen  # noqa: E402,F401
import zr_extract  # noqa: E402
import zone_repack  # noqa: E402
import model_lowpoly  # noqa: E402

SIZE_TYPE = {v: k[len("Load_"):-len("Asset")] for k, v in zr_runtime.Loader.ASSET_SIZES.items()}
NAME_OFF = {"LocalizeEntry": 4}
RENAME_TYPES = {"XModel", "Material", "FxEffectDef", "WeaponVariantDef", "XAnimParts", "RawFile", "StringTable",
                "PhysPreset", "DDL"}


class Lister(zr_runtime.Loader):
    """the zone reader, noting every asset DB_AddXAsset links: (type, name, stream offset of the name)"""

    def __init__(self, zone):
        super().__init__(zone)
        self.found = []

    def link_asset(self, slot, size):
        super().link_asset(slot, size)
        t = SIZE_TYPE.get(size, str(size))
        if size == 52:  # (images and sound driver globals share the size: images)
            t = "Image"
        z = self.z
        a = z.rd(slot, "I")
        if not a:
            return
        try:
            np = z.rd(a + NAME_OFF.get(t, 0), "I")
            m, o = z.region(np)
            name = bytes(m[o:m.index(b"\0", o)]).decode("latin-1")
            at = z.stream_offset_of(np)[0]
        except Exception:  # (a name outside the blocks: not renamable)
            return
        self.found.append((t, name, None if at == 0xFFFFFFFF else at))


class AliasLister(zr_runtime.Loader):
    """the zone reader, noting each sound bank's alias names (snd_alias_list_t: 20 bytes, its name first)"""

    def __init__(self, zone):
        super().__init__(zone)
        self.aliases = []

    def __getattr__(self, name):
        if name == "Load_SndBankAsset":
            return self._bank
        return super().__getattr__(name)

    def _bank(self, slot):
        self.link_asset(slot, 40)
        z = self.z
        b = z.rd(slot, "I")
        n, arr = z.rd(b + 4, "I"), z.rd(b + 8, "I")
        for i in range(n):
            p = z.rd(arr + 20 * i, "I")
            m, o = z.region(p)
            self.aliases.append(bytes(m[o:m.index(b"\0", o)]).decode("latin-1").lower())


def list_aliases(path):
    z = zr_runtime.Zone(open(path, "rb").read(), os.path.basename(path)[:-3])
    ld = AliasLister(z)
    ld.load_zone()
    return ld.aliases


def list_assets(path, tops=None):
    """-> [(type, name, stream offset of the name)] in load order (an asset's inline ones before it); tops: a list
    that gets the index in that list of each top-level asset (the zone's asset list) once it is loaded"""
    z = zr_runtime.Zone(open(path, "rb").read(), os.path.basename(path)[:-3])
    ld = Lister(z)
    ld.load_zone(None if tops is None else (lambda loader, type_, var: tops.append(len(loader.found) - 1)))
    return ld.found


def needed_images(assets, tops, keep_names, matstats):
    """images of the materials loaded with the kept top-level assets (their own and their inline ones'): the
    zone reader's record.log 'matstats' lines give each material's images"""
    mats, start = set(), 0
    for end in tops:
        if end >= start and assets[end][1].lower() in keep_names:
            mats |= {n.lower() for t, n, _ in assets[start:end + 1] if t == "Material"}
        start = end + 1
    images = set()
    for line in open(matstats, encoding="latin-1"):
        f = line.split()
        if len(f) >= 3 and f[0] == "matstats" and f[2].lower() in mats:
            images |= {i.lower() for i in f[3:]}
    return images


def retail_names(zone_dir, cache):
    if cache and os.path.isfile(cache):
        return {tuple(l.rstrip("\n").split("\t", 1)) for l in open(cache, encoding="latin-1") if "\t" in l}
    names = set()
    for sub in ("Common", "English"):
        d = os.path.join(zone_dir, sub)
        for f in sorted(os.listdir(d)) if os.path.isdir(d) else []:
            if f.endswith(".ff"):
                names |= {(t, n.lower()) for t, n, _ in list_assets(os.path.join(d, f))}
                names |= {("alias", n) for n in list_aliases(os.path.join(d, f))}
    if cache:
        with open(cache, "w", encoding="latin-1") as f:
            f.write("".join("%s\t%s\n" % tn for tn in sorted(names)))
    return names


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("ff")
    ap.add_argument("retail")
    ap.add_argument("keep")
    ap.add_argument("out")
    ap.add_argument("--report")
    ap.add_argument("--retail-cache")
    ap.add_argument("--images", help="write the images the kept assets' materials use (one a line)")
    args = ap.parse_args()
    keep = {"model": set(), "anim": set(), "sound": set(), "keepname": set(), "asset": set()}
    for line in open(args.keep, encoding="utf-8"):
        line = line.split("#")[0].strip()
        if line:
            kind, name = line.split(None, 1)
            keep[kind].add(name.strip().lower())
    retail = retail_names(args.retail, args.retail_cache)
    tops = []
    assets = list_assets(args.ff, tops)
    for n in sorted(set(list_aliases(args.ff))):
        if ("alias", n) in retail:
            print("NOTE: sound alias %s is also the game's: keep its sounds (keep.txt), or the game's goes quiet" % n)
    head, stream, trailer = zone_repack.read_ff(args.ff)
    stream = bytearray(stream)
    rep = []
    renamed = 0
    new_name = {}  # (type, lower-case name) -> its name in the re-packed zone (lower case)
    for t, n, at in assets:
        if t in RENAME_TYPES and (t, n.lower()) in retail and n.lower() not in keep["keepname"] and at is not None:
            if stream[at:at + len(n)] != n.encode("latin-1"):
                sys.exit("name of %s %s not at stream %#x" % (t, n, at))
            if n[0] != "~":
                stream[at] = ord("~")
                renamed += 1
                new_name[(t, n.lower())] = "~" + n[1:].lower()
                rep.append("renamed %s %s" % (t, n))
    models = {n.lower() for t, n, _ in assets if t == "XModel"}
    anims = {n.lower() for t, n, _ in assets if t == "XAnimParts"}
    for kind, have in (("model", models), ("anim", anims)):
        for n in sorted(keep[kind] - have):
            print("WARNING: kept %s %s is not in the zone" % (kind, n))
    empty = {new_name.get(("XModel", n), n) for n in models - keep["model"]}
    dead = {new_name.get(("XAnimParts", n), n) for n in anims - keep["anim"]}
    work = tempfile.mkdtemp(prefix="slimzone_")
    if args.images:  # (the material stats of the original zone, from the zone reader)
        zr_extract.record(os.path.join(work, "zr"), [("mod", args.ff)])
        stats = os.path.join(work, "zr", "record.log")
        imgs = needed_images(assets, tops, keep["model"] | keep["asset"], stats)
        with open(args.images, "w", encoding="utf-8") as f:
            f.write("".join(i + "\n" for i in sorted(imgs)))
        print("%d images used by the kept assets' materials" % len(imgs))
    renamed_ff = os.path.join(work, "mod.ff")
    with open(renamed_ff, "wb") as f:
        f.write(head + zlib.compress(bytes(stream), 1) + trailer)
    # the zone map (the layout: renaming changed no size)
    z = zr_runtime.Zone(open(renamed_ff, "rb").read(), "mod")
    zr_runtime.Loader(z).load_zone()
    zmap = os.path.join(work, "mod.zmap")
    z.write_zmap(zmap)
    # sounds: the replay's conversion path, every loaded sound "converted": kept ones to themselves, others to silence
    _, events = zone_repack.read_zmap(zmap)
    sounds = {}

    def snd_name(a):
        end = stream.find(b"\0", a + 56)
        return bytes(stream[a + 56:end]).decode("latin-1").lower() if struct.unpack_from(
            "<I", stream, a - 4)[0] == 0xFFFFFFFF and end > 0 else None

    zone_repack.Replay.convertible = lambda self, a: snd_name(a) is not None and snd_name(a) not in keep["sound"]
    jobs = zone_repack.Replay(bytes(stream), events, set(), convert=frozenset([6, 7])).run().sound_jobs
    for a, job in jobs.items():
        channels = job[7]
        sounds[a] = (bytes(zone_repack.ADPCM_BLOCK * channels), zone_repack.ADPCM_FRAMES, 16000, None)
        rep.append("silenced sound %s" % snd_name(a))
    zone_repack.convert_sounds = lambda *a, **k: sounds
    # models: only the emptying (no LOD drop, no simplification)
    model_lowpoly.EMPTY_MODELS = frozenset(empty)
    orig_plan = model_lowpoly.plan
    model_lowpoly.plan = lambda stream_, events_, drop_lod0=True, simplify_models=True, keep_=frozenset(), cache=None: \
        orig_plan(stream_, events_, False, False, keep_, cache)
    zone_repack.model_lowpoly = model_lowpoly
    zone_repack.process("repack", renamed_ff, zmap, args.out, False, shrink_adpcm=True, drop_lod0=True,
                        dead_anims=frozenset(dead), budget=os.path.join(work, "budget.json"))
    rep += ["emptied model %s" % n for n in sorted(empty)] + ["emptied anim %s" % n for n in sorted(dead)]
    print("renamed %d assets, emptied %d models and %d anims, silenced %d sounds" % (
        renamed, len(empty), len(dead), len(sounds)))
    if args.report:
        with open(args.report, "w", encoding="utf-8") as f:
            f.write("\n".join(rep) + "\n")


if __name__ == "__main__":
    main()
