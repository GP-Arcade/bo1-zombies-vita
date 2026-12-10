#!/usr/bin/env python3
"""build_camos.py - builds mods/camos (RANDOM CAMO) for BO1 Zombies Vita.

    python3 -I build_camos.py --common-zombie <stock common_zombie.ff> --repo <repo root> --out <out dir> [--images <dir of PNGs>]

--images: a folder with one PNG per slot named like standins/ (weaponized115.png ... paladin.png; extra slots are not
possible: the engine has 13 camo slots). Missing names fall back to the stand-ins. Not in git: the stock zone is the
game's, the camo images are whatever you put in.
Needs: Pillow, numpy; the repo's converter/ (zonereader, tools).
"""
import argparse, os, shutil, subprocess, sys, zipfile
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import make_iwi, make_standins
from PIL import Image

SOLID = "dusty ice od desert_nevada desert_sahara jungle_erdl jungle_tiger urban_german urban_warsaw winter_siberia winter_yukon woodland woodland_flora".split()

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--common-zombie', required=True); ap.add_argument('--repo', required=True)
    ap.add_argument('--out', required=True); ap.add_argument('--images'); ap.add_argument('--size', type=int, default=256)
    a = ap.parse_args()
    mod = os.path.join(a.out, 'mods', 'camos'); os.makedirs(mod, exist_ok=True)
    tmp = os.path.join(a.out, '_work'); os.makedirs(tmp, exist_ok=True)
    env = dict(os.environ, BO1_REPO=a.repo)
    zmap = os.path.join(tmp, 'common.zmap')
    subprocess.check_call([sys.executable, '-I', os.path.join(HERE, 'make_zmap.py'), a.common_zombie, zmap], env=env)
    subprocess.check_call([sys.executable, '-I', os.path.join(HERE, 'camo_zone.py'), a.common_zombie, zmap,
                           os.path.join(mod, 'mod.ff'), os.path.join(tmp, 'zone_report.txt')], env=env)
    # images: slot j (stand-in order) -> the name pair solid_camo_<n> / camo_<n>
    with zipfile.ZipFile(os.path.join(mod, 'camos_vita_images.iwd'), 'w', zipfile.ZIP_STORED) as z:
        for j, (slot, _) in enumerate(make_standins.SLOTS):
            p = os.path.join(a.images or '', slot + '.png')
            img = Image.open(p) if a.images and os.path.exists(p) else Image.open(os.path.join(HERE, 'standins', slot + '.png'))
            data = make_iwi.make(img, a.size)
            z.writestr('images/solid_camo_%s.iwi' % SOLID[j], data)
            if j >= 3: z.writestr('images/camo_%s.iwi' % SOLID[j], data)
    shutil.copytree(os.path.join(HERE, 'mod', 'maps'), os.path.join(mod, 'maps'), dirs_exist_ok=True)
    shutil.copy(os.path.join(HERE, 'vita_mod.txt'), mod)
    # _zombiemode_ffotd.gsc: the stack's copy without the two _modstack lines, calling this mod
    src = open(os.path.join(a.repo, 'converter/data/vita/mods/_stack/maps/_zombiemode_ffotd.gsc'), 'rb').read().decode('latin-1').split('\n')
    out = []
    for l in src:
        if 'maps\\_modstack::run( "_zombiemode_ffotd::main_end" )' in l:
            out.append('\tmaps\\camos\\_camos::main_end(); // mod: RANDOM CAMO\r')
        elif 'maps\\_modstack::run' in l:
            continue
        else:
            out.append(l)
    open(os.path.join(mod, 'maps', '_zombiemode_ffotd.gsc'), 'wb').write('\n'.join(out).encode('latin-1'))
    print('built', mod)

if __name__ == '__main__':
    main()
