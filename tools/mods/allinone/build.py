"""build.py - merge the user's modifiers into ONE modifier folder (the Play menu lists at most 12 modifier folders).

    python -I tools/mods/allinone/build.py <dir holding the modifier folders: doubletap2 zombiehits4 harmlessromero
                                            harmlessastro fxmoderate fxaggressive (+ their sources)> <out dir>

Writes <out>/mods/allinone (EFFECTS: MODERATE) and <out>/mods/allinone_aggr (EFFECTS: AGGRESSIVE). The scripts are the
modifiers' own, copied unchanged; only maps/<folder>/_hooks.gsc and vita_mod.txt are new.
"""
import os
import shutil
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
COPY = [  # (modifier folder, path inside it)
    ("zombiehits4", "maps/zombiehits/_zombiehits.gsc"),
    ("doubletap2", "maps/doubletap2/_doubletap2.gsc"),
    ("harmlessromero", "maps/harmless/_harmless.gsc"),
]
FX = ["maps/perflock/_perflock.gsc", "clientscripts/_zombiemode_ffotd.csc", "clientscripts/fxthin/_fxthin.csc",
      "clientscripts/fxthin/_fxthin_tables.csc", "clientscripts/perflock/_smartdist_cl.csc"]


def build(src, out, folder, fx_from, name, fxdesc, fxarg):
    dst = os.path.join(out, "mods", folder)
    if os.path.exists(dst):
        shutil.rmtree(dst)
    files = [(m, p) for m, p in COPY] + [(fx_from, p) for p in FX]
    for mod, rel in files:
        d = os.path.join(dst, rel)
        os.makedirs(os.path.dirname(d), exist_ok=True)
        shutil.copyfile(os.path.join(src, mod, rel), d)
    os.makedirs(os.path.join(dst, "maps", folder), exist_ok=True)
    hooks = open(os.path.join(HERE, "_hooks.gsc.in")).read().replace("@FOLDER@", folder)
    open(os.path.join(dst, "maps", folder, "_hooks.gsc"), "w", newline="\n").write(hooks)
    open(os.path.join(dst, "vita_mod.txt"), "w", newline="\n").write(
        "type modifier\nname %s\ndescription %s\nmaps original\norder 50\nargs +set fxthin %s +set fxthin_status none +set smartdist_fade_status none\n"
        % (name, "ZOMBIE HITS 4 (7 with Juggernog) + DOUBLE TAP 2.0 + HARMLESS ROMERO (Call of the Dead) + HARMLESS ASTRONAUT (Moon) + "
           + fxdesc + ", all in one. Do not tick these separately or another EFFECTS modifier.", fxarg))
    print("wrote", dst)


def main():
    src, out = sys.argv[1:3]
    build(src, out, "allinone", "fxmoderate", "ALL-IN-ONE", "EFFECTS: MODERATE", "1")
    build(src, out, "allinone_aggr", "fxaggressive", "ALL-IN-ONE AGGRESSIVE", "EFFECTS: AGGRESSIVE", "2")


if __name__ == "__main__":
    main()
