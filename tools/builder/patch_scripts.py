"""patch_scripts.py - takes the same script lines out of a map's patch zone that build_area.py takes out of its zone.

    py -3 patch_scripts.py zombie_cod5_prototype_patch.ff C:\\port\\town\\zombie_cod5_prototype_patch.ff

The game loads <map>_patch.ff after <map>.ff, and a level script in the patch zone takes the place of the one in the
map's zone. So the out-of-map kills (the player downed at once on Town's streets, which lie outside Nacht's heights)
and the map's placed effects (fires, smoke, the moon, standing inside Town's walls) have to go from both.
The source zone is only read. The report is printed and, with --report, written to a file.
"""
import argparse
import os
import sys
import time

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import zw  # noqa: E402
import build_area as ba  # noqa: E402
import tools_version  # noqa: E402


def patch(data, name, rep=print, clear_fx=True):
    zone, assets, strings = zw.read_zone(data, name)
    src = zw.SrcSpace(zone, strings)
    rep("read %s: %d assets" % (name, len(assets)))
    kills = ba.disarm_level_script(src, assets, rep)
    fx = ba.clear_createfx(src, assets, rep) if clear_fx else 0
    t = time.time()
    new = zw.write_zone(src, zw.LIST, strings)
    rep("wrote %d bytes in %.0f s" % (len(new), time.time() - t))
    zw.read_zone(new, "patched")    # reads back, or raises
    return new, kills, fx


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("zone", help="the map's untouched patch zone (only read)")
    ap.add_argument("out", help="the patched zone")
    ap.add_argument("--report", help="also write the report to this file")
    ap.add_argument("--keep-fx", action="store_true", help="keep the map's own placed effects")
    a = ap.parse_args()
    if os.path.abspath(a.out) == os.path.abspath(a.zone):
        sys.exit("the out file must be another file: the source zone is only read")
    lines = [tools_version.stamp(), "patch_scripts: %s" % a.zone]

    def rep(s):
        lines.append(s)
        print(s)
    print(lines[0])
    print(lines[1])
    try:
        with open(a.zone, "rb") as f:
            new, _k, _f = patch(f.read(), os.path.basename(a.zone), rep, not a.keep_fx)
        with open(a.out, "wb") as f:
            f.write(new)
        rep("wrote %s" % os.path.abspath(a.out))
        ba.write_edited(os.path.join(os.path.dirname(os.path.abspath(a.out)), "edited_scripts_patch.txt"))
        code = 0
    except zw.BuildError as e:
        rep("FAILED: %s" % e)
        code = 1
    if a.report:
        with open(a.report, "w", encoding="utf-8") as f:
            f.write("\n".join(lines) + "\n")
    return code


if __name__ == "__main__":
    sys.exit(main())
