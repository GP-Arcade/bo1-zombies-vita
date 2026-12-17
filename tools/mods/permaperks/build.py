"""build.py - make the PERMANENT PERKS mod folder from the user's own converted data (nothing of it is in git):

    python -I tools/mods/permaperks/build.py <converted Nuketown mod folder> <ux0:data/bo1zombies copy> <out dir>

<converted Nuketown mod folder>: the Nuketown Zombies custom map as the converter made it (mod.ff,
nuketown_vita_images.iwd); <ux0:data/bo1zombies copy>: the converted game (zone/, main/*.iwd), for the names the
game already has. Writes <out dir>/mods/permaperks: the mod's scripts (mod/ here), mod.ff cut down by
tools/mods/slim_mod_zone.py to keep.txt, and permaperks_vita_images.iwd with the images the kept assets use that the
game's own archives do not have.
"""
import os
import shutil
import subprocess
import sys
import tempfile
import zipfile

HERE = os.path.dirname(os.path.abspath(__file__))


def iwd_images(path):
    with zipfile.ZipFile(path) as z:
        return {n[len("images/"):-len(".iwi")].lower(): n for n in z.namelist()
                if n.lower().startswith("images/") and n.lower().endswith(".iwi")}


def main():
    nuke, game, out = sys.argv[1:4]
    dst = os.path.join(out, "mods", "permaperks")
    if os.path.exists(dst):
        shutil.rmtree(dst)
    shutil.copytree(os.path.join(HERE, "mod"), dst)
    work = tempfile.mkdtemp(prefix="permaperks_")
    images = os.path.join(work, "images.txt")
    subprocess.check_call([sys.executable, "-I", os.path.join(HERE, "..", "slim_mod_zone.py"),
                           os.path.join(nuke, "mod.ff"), os.path.join(game, "zone"), os.path.join(HERE, "keep.txt"),
                           os.path.join(dst, "mod.ff"), "--images", images,
                           "--report", os.path.join(work, "report.txt")])
    want = {l.strip() for l in open(images, encoding="utf-8") if l.strip()}
    game_has = set()
    main_dir = os.path.join(game, "main")
    for f in sorted(os.listdir(main_dir)):
        if f.lower().endswith(".iwd"):
            game_has |= set(iwd_images(os.path.join(main_dir, f)))
    src_path = os.path.join(nuke, "nuketown_vita_images.iwd")
    src = iwd_images(src_path)
    ship = sorted(n for n in want if n in src and n not in game_has)
    with zipfile.ZipFile(src_path) as z, zipfile.ZipFile(os.path.join(dst, "permaperks_vita_images.iwd"), "w",
                                                       zipfile.ZIP_STORED) as o:
        for n in ship:
            o.writestr(z.getinfo(src[n]), z.read(src[n]))
    print("permaperks: %d images (%d the game already has, %d nowhere: built-in or not needed)" % (
        len(ship), len(want & game_has), len(want - game_has - set(src))))
    print("wrote %s" % dst)


if __name__ == "__main__":
    main()
