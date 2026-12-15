"""Looks through a map zone's scripts for lines that can hurt or down the player, and writes the matches with a few
lines round each to a small report (script_report.txt in the Town tools), so the cause of a hit can be told from it.

  py -3 script_find.py zombie_cod5_prototype.ff script_report.txt [--pattern REGEX ...]

Only the matching lines and their neighbours go in the report, not whole scripts.
"""
import argparse
import os
import re
import sys
import zlib

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import zw  # noqa: E402

PATTERNS = [r"dodamage", r"radiusdamage", r"MOD_RIFLE_BULLET", r"playable_?area", r"out_of_playable",
            r"player_volume", r"isinsideplayable", r"istouching\(", r"\bsuicide\(", r"\bkill\(", r"healthoverlay",
            r"maxhealth"]
AROUND = 3      # lines kept before and after a match
MAX_HITS = 400  # matches in all, at most


def rawfiles(path):
    """[(name, text)] of the zone's raw files (scripts among them)"""
    zone, assets, _strings = zw.read_zone_file(path)
    out = []
    for t, hdr in assets:
        if t != zw.ASSET_RAWFILE or not hdr:
            continue
        name_at, buf_at = zone.ptrs.get(hdr), zone.ptrs.get(hdr + 8)
        name = zw.c_string(zone, name_at) if name_at else "?"
        n = zone.rd(hdr + 4, "i")
        if not buf_at or n <= 0:
            continue
        m, o = zone.region(buf_at)
        data = bytes(m[o:o + n])
        how = "plain"
        for skip in (0, 4, 8):  # (zlib straight away, or after a length or two)
            if data[skip:skip + 1] == b"\x78":
                try:
                    data, how = zlib.decompress(data[skip:]), "zlib after %d bytes" % skip
                    break
                except zlib.error:
                    pass
        text = data.decode("latin-1", "replace")
        printable = sum(1 for ch in text[:4000] if ch.isprintable() or ch in "\r\n\t") / max(1, min(len(text), 4000))
        out.append((name, text))
        INFO.append((name, n, len(data), how, printable, data[:12].hex()))
    return out


INFO = []  # (name, stored bytes, read bytes, how, share of text characters, first bytes) per raw file


def find(files, patterns):
    rx = re.compile("|".join("(?:%s)" % p for p in patterns), re.I)
    lines, hits = [], 0
    for name, text in files:
        if not re.search(r"\.(gsc|csc|gsh)$", name, re.I):
            continue
        rows = text.splitlines()
        marks = [i for i, r in enumerate(rows) if rx.search(r) and not r.strip().startswith("//")]
        if not marks:
            continue
        lines.append("=== %s (%d matching lines)" % (name, len(marks)))
        shown = set()
        for i in marks:
            if hits >= MAX_HITS:
                break
            hits += 1
            for k in range(max(0, i - AROUND), min(len(rows), i + AROUND + 1)):
                if k not in shown:
                    if shown and k - 1 not in shown:
                        lines.append("   ...")
                    shown.add(k)
                    lines.append("%6d%s %s" % (k + 1, ">" if k == i else " ", rows[k].rstrip()[:200]))
        lines.append("")
    return lines, hits


def main():
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("zone")
    ap.add_argument("report")
    ap.add_argument("--pattern", action="append", help="regular expression to look for (repeat; replaces the list)")
    a = ap.parse_args()
    files = rawfiles(a.zone)
    pats = a.pattern or PATTERNS
    lines, hits = find(files, pats)
    try:
        import tools_version
        head = [tools_version.stamp()]
    except Exception:
        head = []
    scripts = [n for n, _ in files if re.search(r"\.(gsc|csc|gsh)$", n, re.I)]
    head += ["script_find: %s, %d raw files, %d scripts; looked for: %s" % (
        os.path.basename(a.zone), len(files), len(scripts), ", ".join(pats)),
        "%d matching lines%s" % (hits, " (stopped at %d)" % MAX_HITS if hits >= MAX_HITS else ""), ""]
    tail = ["raw files (name, bytes stored, bytes read, how, share that reads as text, first bytes):"]
    tail += ["  %-48s %8d %8d  %-18s %4.0f%%  %s" % (nm[:48], n, r, how, 100 * pr, hx) for nm, n, r, how, pr, hx in INFO]
    with open(a.report, "w", encoding="utf-8") as f:
        f.write("\n".join(head + lines + [""] + tail) + "\n")
    print("script_find: %d scripts, %d matching lines -> %s" % (len(scripts), hits, a.report))


if __name__ == "__main__":
    main()
