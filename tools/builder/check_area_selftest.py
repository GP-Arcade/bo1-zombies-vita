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
        # a decal lying over the hole is named on the hole's line
        k = len(pos)
        pos2 = pos + [(484, 484, 10.5), (524, 484, 10.5), (524, 524, 10.5)]
        mesh.pos = np.array(pos2)
        mesh.tri_v = np.array(tris + [(k, k + 1, k + 2)])
        mesh.tri_m = np.array(mats + [2])
        mesh.materials = ["concrete_grey", "window_back", "decal_crack"]
        m2 = len(tris) + 1
        lines = check_area.check(mesh, np.zeros(m2, bool), np.ones(m2, bool), np.array([True, True, False]),
                                 {0: counts[0], 1: counts[1], 2: 1}, None, np.zeros(m2, bool))
        check("a hole names the not-drawn material over it", any("hole" in l and "decal_crack" in l for l in lines))
        lines = check_area.check(mesh, np.zeros(m2, bool), np.ones(m2, bool), np.array([True, True, True]),
                                 {0: counts[0], 1: counts[1], 2: 1}, None, None, np.array([True, True, False]))
        check("a material with no texture file is not counted as floor", any(" hole " in l for l in lines))

        # floors facing down with nothing under them
        P, T = [], []

        def quad(x, y, z, s, down=False):
            k = len(P)
            P.extend([(x, y, z), (x + s, y, z), (x + s, y + s, z), (x, y + s, z)])
            T.extend([(k, k + 2, k + 1), (k, k + 3, k + 2)] if down else [(k, k + 1, k + 2), (k, k + 2, k + 3)])
        for i in range(8):
            for j in range(8):
                quad(i * 32.0, j * 32.0, 0.0, 32.0, down=(i, j) == (3, 3))
        quad(64.0, 160.0, 200.0, 64.0, down=True)    # a ceiling over the ground
        quad(160.0, 64.0, 0.5, 32.0, down=True)      # facing down on a floor facing up
        quad(400.0, 400.0, 0.0, 32.0, down=True)     # alone with nothing round or under it
        quad(32.0, 32.0, 20.0, 32.0, down=True)      # a walkable slab facing down, 20 units over the ground
        quad(160.0, 160.0, 120.0, 32.0, down=True)   # a ceiling with room over it but a room under it
        P, T = np.array(P), np.array(T)
        e1, e2 = P[T[:, 1]] - P[T[:, 0]], P[T[:, 2]] - P[T[:, 0]]
        fz = np.cross(e1, e2)[:, 2] / np.linalg.norm(np.cross(e1, e2), axis=1)
        od = check_area.open_down(P, T, fz, np.ones(len(T), bool))
        check("open_down: the ground square wound downward is found", od[2 * (3 * 8 + 3)] and od[2 * (3 * 8 + 3) + 1])
        check("open_down: the ceiling over the ground is not", not od[128] and not od[129])
        check("open_down: a down-facing square on a floor facing up is not", not od[130] and not od[131])
        check("open_down: the lone square with nothing under it is", od[132] and od[133])
        check("open_down: a walkable slab facing down just over the ground is", od[134] and od[135])
        check("open_down: a ceiling with a room under it is not, even with room over it", not od[136] and not od[137])
        check("open_down: nothing else", int(od.sum()) == 6)
        tvp = os.path.join(tmp, "top_view.png")
        check_area.top_view(tvp, P, T, fz, np.ones(len(T), bool), np.ones(len(T), bool), od,
                            [("hole", np.array([100.0, 100.0, 0.0]), "x")])
        im = Image.open(tvp).convert("RGB")
        px = np.asarray(im)
        check("top view: written, green for floors now drawn both ways, red for the ceiling left facing down",
              (px == (40, 170, 60)).all(2).any() and (px == (220, 30, 30)).all(2).any())
        # decals: a road of 16-unit squares with a strip left out, a lane line over the strip and a stain on the road;
        # a wall with a gap under one decal and none under another
        P, T, M = [], [], []

        def tri_quad(a, b, c, d, m):
            k = len(P)
            P.extend([a, b, c, d])
            T.extend([(k, k + 1, k + 2), (k, k + 2, k + 3)])
            M.extend([m, m])
        for i in range(10):
            for j in range(4):
                if j == 2 and i >= 2:
                    continue  # the strip under the lane line
                x, y = i * 16.0, j * 16.0
                tri_quad((x, y, 0), (x + 16, y, 0), (x + 16, y + 16, 0), (x, y + 16, 0), 0)
        tri_quad((32, 34, 0.3), (160, 34, 0.3), (160, 46, 0.3), (32, 46, 0.3), 1)  # the lane line over the strip
        tri_quad((20, 4, 0.3), (60, 4, 0.3), (60, 12, 0.3), (20, 12, 0.3), 1)      # a stain on the road
        for i in range(4):
            if i == 2:
                continue  # a gap in the wall
            tri_quad((300.0, i * 32.0, 0), (300.0, i * 32.0 + 32, 0), (300.0, i * 32.0 + 32, 64), (300.0, i * 32.0, 64), 0)
        tri_quad((299.5, 66, 8), (299.5, 94, 8), (299.5, 94, 56), (299.5, 66, 56), 1)  # over the wall's gap
        tri_quad((299.5, 4, 8), (299.5, 28, 8), (299.5, 28, 56), (299.5, 4, 56), 1)    # on the wall
        P, T, M = np.array(P, float), np.array(T), np.array(M)
        cr = np.cross(P[T[:, 1]] - P[T[:, 0]], P[T[:, 2]] - P[T[:, 0]])
        fn = cr / np.linalg.norm(cr, axis=1)[:, None]
        g = check_area.decal_gaps(P, T, fn, np.ones(len(T), bool), M == 0, M == 1)
        nroad = int(np.argmax(M == 1))
        check("decal gaps: the lane line over the gap in the road is drawn", g[nroad] and g[nroad + 1])
        check("decal gaps: the stain on the road is not", not g[nroad + 2] and not g[nroad + 3])
        check("decal gaps: the decal over the wall's gap is drawn, the one on the wall is not",
              g[-4] and g[-3] and not g[-2] and not g[-1])
        check("decal gaps: nothing else", int(g.sum()) == 4)
    finally:
        shutil.rmtree(tmp, ignore_errors=True)
    print("\n%s" % ("ALL CHECKS PASSED" if not FAILS else "%d FAILED: %s" % (len(FAILS), "; ".join(FAILS))))
    sys.exit(1 if FAILS else 0)


if __name__ == "__main__":
    main()
