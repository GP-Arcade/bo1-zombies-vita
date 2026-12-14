"""check_area_selftest.py - check_area.py on a made-up area, no game data:

    python -I tools/builder/check_area_selftest.py

A 1024-unit ground of small squares with a 48-unit hole cut out of it, a black-textured patch, a grey patch and a
few triangles whose corner order disagrees with their normals. The check must find the hole where it is, list the
black material (not the grey one) and gather the turned triangles in one spot.
"""
import os
import shutil
import sys
import tempfile
import types

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.path.insert(1, os.path.join(HERE, "..", "mapport"))
import check_area  # noqa: E402

FAILS = []


def check(what, ok):
    print("%s %s" % ("ok  " if ok else "FAIL", what))
    if not ok:
        FAILS.append(what)


def main():
    from PIL import Image
    tmp = tempfile.mkdtemp(prefix="check_area_")
    try:
        Image.new("RGB", (8, 8), (5, 5, 5)).save(os.path.join(tmp, "black.png"))
        Image.new("RGB", (8, 8), (128, 128, 128)).save(os.path.join(tmp, "grey.png"))
        pos, tris, mats = [], [], []
        step = 32.0
        for i in range(32):
            for j in range(32):
                x, y = i * step, j * step
                if 480 <= x < 528 and 480 <= y < 528:
                    continue  # the hole: 64 x 64 units from 480 to 544
                m = 1 if (100 <= x < 200 and 700 <= y < 800) else 0
                k = len(pos)
                pos += [(x, y, 10.0), (x + step, y, 10.0), (x + step, y + step, 10.0), (x, y + step, 10.0)]
                tris += [(k, k + 1, k + 2), (k, k + 2, k + 3)]
                mats += [m, m]
        mesh = types.SimpleNamespace()
        mesh.pos = np.array(pos)
        mesh.tri_v = np.array(tris)
        mesh.tri_m = np.array(mats)
        mesh.materials = ["concrete_grey", "window_back"]
        mesh.mtl = {"concrete_grey": {"map_kd": "grey.png"}, "window_back": {"map_kd": "black.png"}}
        mesh.mtl_dir = tmp
        n = len(tris)
        flip = np.zeros(n, bool)
        cen = mesh.pos[mesh.tri_v].mean(1)
        near = np.nonzero((np.abs(cen[:, 0] - 800) < 40) & (np.abs(cen[:, 1] - 200) < 40))[0]
        flip[near] = True
        good = np.ones(n, bool)
        draw_m = np.array([True, True])
        counts = {0: int((mesh.tri_m == 0).sum()), 1: int((mesh.tri_m == 1).sum())}
        lines = check_area.check(mesh, flip, good, draw_m, counts, "tools version: test")
        print("\n".join("    " + l for l in lines))
        check("the first line is the tools version", lines[0] == "tools version: test")
        nums = check_area.material_numbers(mesh, draw_m, counts)
        check("material numbers: most triangles first", nums == {0: 1, 1: 2})
        check("the black material is listed as dark, the grey one is not",
              any("#2" in l and "window_back" in l for l in lines)
              and not any("#1" in l and "concrete_grey" in l and "brightness" in l for l in lines))
        spots = [l.split() for l in lines if l.strip().startswith("S") and l.split()[0][1:].isdigit()]
        holes = [s for s in spots if s[1] == "hole"]
        check("one hole spot", len(holes) == 1)
        if holes:
            x, y, z = float(holes[0][2]), float(holes[0][3]), float(holes[0][4])
            check("the hole is where it was cut (%.0f %.0f %.0f)" % (x, y, z),
                  abs(x - 512) < 16 and abs(y - 512) < 16 and abs(z - 10) < 1)
            check("the hole is 9 squares of 16 units", holes[0][5] == "9")
        dark = [s for s in spots if s[1] == "dark"]
        check("dark spots only in the black patch", len(dark) >= 1 and all(
            128 <= float(d[2]) <= 224 and 704 <= float(d[3]) <= 800 for d in dark))
        turned = [s for s in spots if s[1] == "turned"]
        check("one turned spot round 800 200", len(turned) == 1 and abs(float(turned[0][2]) - 800) < 20
              and abs(float(turned[0][3]) - 200) < 20)
        check("the open edge of the ground is not called a hole",
              all(16 < float(s[2]) < 1000 and 16 < float(s[3]) < 1000 for s in holes))
    finally:
        shutil.rmtree(tmp, ignore_errors=True)
    print("\n%s" % ("ALL CHECKS PASSED" if not FAILS else "%d FAILED: %s" % (len(FAILS), "; ".join(FAILS))))
    sys.exit(1 if FAILS else 0)


if __name__ == "__main__":
    main()
