"""build_area_selftest.py - build_area.py on a made-up map and a made-up area, no game data:

    python -I tools/builder/build_area_selftest.py

1. takes testroom_selftest.py's made-up map and gives it triangle collision the way a real map has it (written by
   build_area.py's own writer under known rules: clockwise floors, walkable bits on shared edges of walkable
   triangles, borders on the open edges of walkable triangles) and two collision materials;
2. checks that build_area.py learns those rules back from the map;
3. writes a made-up area (area.obj, area.mtl and PNG textures, as cut_area.py writes them): a street grid, a
   building, a decal, a caulk sheet and a glass pane, two materials sharing one texture;
4. builds the area into the map (both vertex layouts) and checks the new zone: it reads back (every stream byte),
   the drawn surfaces and their facing, the materials and images (a shared texture written once), the collision
   (triangles, partitions, borders, walkable bits, tree, leafs, walls), the start points on the street, and that
   rewriting the zone gives it back byte for byte.
"""
import os
import shutil
import struct
import sys
import tempfile

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.path.insert(1, os.path.join(HERE, "..", "mapport"))
import zw  # noqa: E402
import build_testroom as bt  # noqa: E402
import build_area as ba  # noqa: E402
import testroom_selftest as ts  # noqa: E402
import paths  # noqa: E402

FAILS = []
RULES = dict(sign=-1, walk_rule="this walkable, shared", walk_order="edge k = corners k, k+1",
             border_rule="open edges of walkable triangles", border_conv=(True, 1))


def check(what, ok):
    print("%s %s" % ("ok  " if ok else "FAIL", what))
    if not ok:
        FAILS.append(what)


def box_tris(mn, mx, top=True, bottom=False):
    """outward-facing (counter-clockwise from outside) triangles of a box's sides (and top)"""
    x0, y0, z0 = mn
    x1, y1, z1 = mx
    quads = [((x0, y0, z0), (x1, y0, z0), (x1, y0, z1), (x0, y0, z1)),  # -y
             ((x1, y0, z0), (x1, y1, z0), (x1, y1, z1), (x1, y0, z1)),  # +x
             ((x1, y1, z0), (x0, y1, z0), (x0, y1, z1), (x1, y1, z1)),  # +y
             ((x0, y1, z0), (x0, y0, z0), (x0, y0, z1), (x0, y1, z1))]  # -x
    if top:
        quads.append(((x0, y0, z1), (x1, y0, z1), (x1, y1, z1), (x0, y1, z1)))
    if bottom:
        quads.append(((x0, y1, z0), (x1, y1, z0), (x1, y0, z0), (x0, y0, z0)))
    return quads


def grid_quads(x0, y0, x1, y1, n, z=0.0):
    out = []
    xs, ys = np.linspace(x0, x1, n + 1), np.linspace(y0, y1, n + 1)
    for i in range(n):
        for j in range(n):
            out.append(((xs[i], ys[j], z), (xs[i + 1], ys[j], z), (xs[i + 1], ys[j + 1], z), (xs[i], ys[j + 1], z)))
    return out


def map_collision():
    """the made-up map's own collision: a floor grid and a block with a ramp, as (positions, triangles) facing up
    with their corners clockwise (the way the map stores them)"""
    quads = grid_quads(-1000, -1000, 1000, 1000, 6) + box_tris((200, 200, 0), (400, 400, 64))
    quads.append(((-600, 300, 0), (-400, 300, 0), (-400, 500, 80), (-600, 500, 80)))  # a ramp
    pos, tris = [], []
    for q in quads:
        k = len(pos)
        pos += q
        tris += [(k, k + 2, k + 1), (k, k + 3, k + 2)]  # (clockwise seen from the front)
    pos = np.array(pos, np.float64)
    tris = np.array(tris, np.int64)
    wid = ba.weld_ids(pos)
    _, first = np.unique(wid, return_index=True)
    remap = np.searchsorted(np.unique(wid), wid)
    return pos[first], remap[tris]


def with_triangle_collision(data):
    z, assets, strings = zw.read_zone(data, "fake.ff")
    src = zw.SrcSpace(z, strings)
    cm = ts.find(z, assets, zw.ASSET_CLIPMAP)
    dm = src.alloc(2 * ba.DMAT, 4)
    for i, (name, sflags, contents) in enumerate([("gp_fake_caulk", 0x80, 0), ("gp_fake_concrete", 0x00500000, 1)]):
        m, o = src.region(dm + ba.DMAT * i)
        m[o:o + len(name)] = name.encode()
        src.wr(dm + ba.DMAT * i + 64, "i", sflags), src.wr(dm + ba.DMAT * i + 68, "i", contents)
    src.wr(cm + 24, "I", 2), src.set_ptr(cm + 28, dm)
    pos, tris = map_collision()
    lines = []
    cd = ba.build_collision(pos, tris, RULES, lines.append)
    ba.write_collision(src, cm, cd, 1, 1)
    leafs = src.ptr(cm + 52)
    for i in range(src.rd(cm + 48, "I")):
        src.wr(leafs + ba.LEAF * i + 2, "H", 1), src.wr(leafs + ba.LEAF * i + 8, "i", 1)
    return zw.write_zone(src, zw.LIST, strings), cd


def write_area(folder):
    """a made-up area.obj: z up, counter-clockwise fronts, vt = (u, 1 - v), vn per face, as cut_area.py writes"""
    from PIL import Image
    os.makedirs(os.path.join(folder, "textures"))
    rng = np.random.default_rng(3)
    for name, base, size in (("asphalt", (60, 60, 64), (256, 256)), ("brick", (150, 60, 40), (64, 128)),
                             ("glass", (120, 160, 200), (32, 32)), ("oil", (10, 10, 10), (32, 32))):
        px = np.clip(np.array(base)[None, None, :] + rng.integers(-20, 20, size[::-1] + (3,)), 0, 255)
        a = np.full(size[::-1] + (1,), 255)
        if name == "oil":
            a[: size[1] // 2] = 0
        Image.fromarray(np.concatenate([px, a], 2).astype(np.uint8), "RGBA").save(
            os.path.join(folder, "textures", name + ".png"))
    parts = [("gp_asphalt_road", grid_quads(-2000, -2000, 2000, 2000, 8)),
             ("brick_wall", box_tris((600, 600, 0), (1000, 1000, 300), top=False)),
             ("brick_wall_dark", [((600, 600, 300), (1000, 600, 300), (1000, 1000, 300), (600, 1000, 300))]),
             ("decal_oil_stain", [((-100, -100, 0.5), (100, -100, 0.5), (100, 100, 0.5), (-100, 100, 0.5))]),
             ("caulk", [((-1500, -1500, -10), (-1400, -1500, -10), (-1400, -1400, -10), (-1500, -1400, -10))]),
             ("glass_window", [((-800, 400, 0), (-700, 400, 0), (-700, 400, 100), (-800, 400, 100))])]
    tex = {"gp_asphalt_road": "asphalt", "brick_wall": "brick", "brick_wall_dark": "brick",
           "decal_oil_stain": "oil", "glass_window": "glass"}
    with open(os.path.join(folder, "area.mtl"), "w") as f:
        for m, _ in parts:
            f.write("newmtl %s\nKd 1 1 1\n" % m + ("map_Kd textures/%s.png\n" % tex[m] if m in tex else "") + "\n")
    lines = ["mtllib area.mtl"]
    v = t = n = 0
    count = {}
    for m, quads in parts:
        lines.append("usemtl %s" % m)
        count[m] = 2 * len(quads)
        for q in quads:
            q = np.array(q, float)
            nrm = np.cross(q[1] - q[0], q[2] - q[0])
            nrm /= np.linalg.norm(nrm)
            for p in q:
                lines.append("v %g %g %g" % tuple(p))
            for uv in ((0, 1), (1, 1), (1, 0), (0, 0)):
                lines.append("vt %g %g" % uv)
            lines.append("vn %g %g %g" % tuple(nrm))
            n += 1
            c = [(v + k + 1, t + k + 1, n) for k in range(4)]
            for tri in ((0, 1, 2), (0, 2, 3)):
                lines.append("f " + " ".join("%d/%d/%d" % c[k] for k in tri))
            v += 4
            t += 4
    with open(os.path.join(folder, "area.obj"), "w") as f:
        f.write("\n".join(lines) + "\n")
    return count


def test(compact, folder, count):
    print("\n== %d-byte vertices" % (36 if compact else 44))
    data, _ = ts.made_up_map(compact)
    data, cd0 = with_triangle_collision(data)
    z, assets, strings = zw.read_zone(data, "fake.ff")
    check("the made-up map with triangle collision reads back", True)
    src = zw.SrcSpace(z, strings)
    cm = ts.find(z, assets, zw.ASSET_CLIPMAP)
    col = ba.read_collision(src, cm)
    check("its collision reads back: %d triangles, %d partitions, %d borders" % (
        len(col.tris), len(col.parts), len(col.borders)), len(col.tris) == len(cd0["local"]) and
        len(col.borders) == len(cd0["borders"]) and len(col.borders) > 0)
    lines = []
    rules = ba.learn(col, lines.append)
    print("  " + "\n  ".join(lines))
    check("learned: floors clockwise", rules["sign"] == -1)
    check("learned: a walkable-bit rule that gives the map's own bits exactly (%s)" % rules["walk_rule"],
          rules["walk_score"] == 1.0)
    check("learned: the border convention %s" % (rules["border_conv"],), rules["border_conv"] == (True, 1))
    check("learned: a border rule that gives the map's own borders exactly (%s)" % rules["border_rule"],
          rules["border_score"] == 1.0)

    lines = []
    new = ba.build(data, "fake.ff", os.path.join(folder, "area.obj"), rep=lambda s="": lines.append(s), tex=64)
    print("  " + "\n  ".join(lines))
    build_lines = list(lines)
    z, assets, strings = zw.read_zone(new, "built.ff")
    check("the new zone reads back, every stream byte", True)
    gw, cm = ts.find(z, assets, zw.ASSET_GFXWORLD), ts.find(z, assets, zw.ASSET_CLIPMAP)
    src = zw.SrcSpace(z, strings)
    S = src.rd(gw + 16, "i")
    surfs = src.ptr(gw + 924)
    names = [src.string(src.ptr(src.ptr(surfs + 80 * i + 48))).decode()[:-1] for i in range(S)]
    # the road covers 4 x 4 squares of 1024 units, the walls 1, the roof 1
    check("drawn surfaces: road 16, walls 1, roof 1 (%d: %s)" % (S, sorted(set(names))),
          S == 18 and set(names) == {"gp_area_gp_asphalt_road", "gp_area_brick_wall", "gp_area_brick_wall_dark"})
    stride = 36 if compact else 44
    nv = src.rd(gw + 500, "I")
    verts = src.read(src.ptr(gw + 504), nv * stride)
    ni = src.rd(gw + 528, "i")
    ind = struct.unpack("<%dH" % ni, src.read(src.ptr(gw + 532), 2 * ni))
    check("triangles drawn: %d (road %d, walls %d, roof %d)" % (ni // 3, count["gp_asphalt_road"],
                                                                 count["brick_wall"], count["brick_wall_dark"]),
          ni // 3 == count["gp_asphalt_road"] + count["brick_wall"] + count["brick_wall_dark"])
    faced = True
    for i in range(S):
        a = surfs + 80 * i
        fv, tc, fi = src.rd(a + 28, "i"), src.rd(a + 34, "H"), src.rd(a + 36, "i")
        for t in range(tc):
            p = [struct.unpack_from("<3f", verts, (fv + ind[fi + 3 * t + k]) * stride) for k in range(3)]
            nb = verts[(fv + ind[fi + 3 * t]) * stride + (32 if compact else 36):][:4]
            vn = bt.unpack_normal(nb)
            fn = bt.cross(bt.vsub(p[1], p[0]), bt.vsub(p[2], p[0]))
            faced &= bt.dot(fn, vn) > 0  # (the made-up map's own triangles are counter-clockwise)
    check("every triangle's corners run the map's way round its normal", faced)
    up = [bt.unpack_normal(verts[k * stride + (32 if compact else 36):][:4]) for k in range(nv)]
    check("packed normals decode to unit length", all(abs(bt.dot(u, u) - 1) < 0.02 for u in up))
    cols = {verts[k * stride + (15 if compact else 19)] for k in range(nv)}
    check("vertex alpha 255", cols == {255})
    road = next(i for i in range(S) if names[i].endswith("road"))
    tex0 = src.ptr(src.ptr(surfs + 80 * road + 48) + 180)
    img = src.ptr(tex0 + 12)
    check("road texture: 64x64 R5G6B5 (its 256x256 PNG scaled to --tex 64)", src.rd(img + 20, "H") == 64 and
          src.rd(img + 22, "H") == 64 and src.rd(src.ptr(img) + 4, "i") == bt.D3DFMT_R5G6B5)
    wall = next(i for i in range(S) if names[i] == "gp_area_brick_wall")
    roof = next(i for i in range(S) if names[i] == "gp_area_brick_wall_dark")
    iw = src.ptr(src.ptr(src.ptr(surfs + 80 * wall + 48) + 180) + 12)
    ir = src.ptr(src.ptr(src.ptr(surfs + 80 * roof + 48) + 180) + 12)
    check("two materials with one texture share one image (64x128 brick kept at 32x64)",
          iw == ir and src.rd(iw + 20, "H") == 32 and src.rd(iw + 22, "H") == 64)
    check("the material list holds the 3 new materials", src.rd(gw + 628, "i") == 4)

    col = ba.read_collision(src, cm)
    T = len(col.tris)
    want = count["gp_asphalt_road"] + count["brick_wall"] + count["brick_wall_dark"] + count["glass_window"]
    check("collision triangles %d: road, building and glass (not the decal or caulk)" % T, T == want)
    check("partitions hold up to 16 triangles, every triangle once",
          all(p[1] <= 16 for p in col.parts) and sorted(t for p in col.parts for t in range(p[0], p[0] + p[1]))
          == list(range(T)))
    n, _ = ba.tri_normals(col.pos, col.tris)
    flat_up = n[np.abs(n[:, 2]) > 0.9]
    check("collision floors stored clockwise, as the map's own", (flat_up[:, 2] < 0).all())
    lines = []
    back = ba.learn(col, lines.append)
    check("the new collision follows the learned rules exactly (walkable bits %.3f, borders %.3f)" % (
        back["walk_score"], back["border_score"]), back["walk_score"] == 1.0 and back["border_score"] == 1.0)
    # every partition's vertex list holds its triangles' corners
    uind = np.frombuffer(src.read(src.ptr(cm + 100), 2 * src.rd(cm + 96, "i")), "<u2")
    okv = all(set(col.tris[p[0]:p[0] + p[1]].ravel().tolist()) == set(uind[p[4]:p[4] + p[5]].tolist())
              for p in col.parts)
    check("each partition's vertex list is its corners", okv)
    # the tree: every partition reached once, each record's box holds its partition
    reached, boxed = [], True
    stack = [0]
    while stack:
        i = stack.pop()
        c, h, mat, cnt, u = col.trees[i]
        if cnt == 0:
            reached.append(u)
            p = col.parts[u]
            pts = col.pos[col.tris[p[0]:p[0] + p[1]]].reshape(-1, 3)
            boxed &= bool((pts >= np.array(c) - np.array(h) - 1e-3).all() and
                          (pts <= np.array(c) + np.array(h) + 1e-3).all())
        else:
            stack += list(range(u, u + cnt))
    check("the box tree reaches every partition once and holds it", sorted(reached) == list(range(len(col.parts)))
          and boxed)
    check("tree records carry the map's solid collision material (1)", {t[2] for t in col.trees} == {1})
    leafs = src.ptr(cm + 52)
    check("every leaf uses tree record 0 and the walls' brush node",
          all(src.rd(leafs + 44 * i, "H") == 0 and src.rd(leafs + 44 * i + 2, "H") == 1 and
              src.rd(leafs + 44 * i + 8, "i") == 1 and src.rd(leafs + 44 * i + 36, "i") == 2
              for i in range(src.rd(cm + 48, "I"))))
    check("brushes: the map's 1 and 5 walls", src.rd(cm + 148, "H") == 6)
    cms = src.ptr(cm + 144)
    check("brush model 0 covers the area", src.rd(cms, "f") <= -2000 and src.rd(cms + 12, "f") >= 2000)

    text = src.string(src.ptr(ts.find(z, assets, zw.ASSET_MAPENTS) + 4)).decode("latin-1")
    starts = []
    for kind, kv in paths._blocks(text):
        if kind != "raw" and (paths._get(kv, "targetname") == "initial_spawn_points" or
                              paths._get(kv, "classname") == "info_player_start"):
            starts.append(tuple(float(x) for x in paths._get(kv, "origin").split()))
    check("start points moved onto the street near the middle: %s" % starts, len(starts) == 2 and all(
        abs(p[2] - 1) < 0.01 and abs(p[0]) < 600 and abs(p[1]) < 600 and not (600 < p[0] < 1000 and 600 < p[1] < 1000)
        for p in starts))
    vols = [kv for kind, kv in paths._blocks(text) if kind != "raw" and paths._get(kv, "classname") == "info_volume"]
    check("zone volumes moved to the world origin (%d)" % len(vols),
          len(vols) == 2 and all(paths._get(kv, "origin") == "0 0 0" for kv in vols))
    check("the zone volumes' brush model covers the whole area, so no out-of-area check downs the player",
          src.rd(cms + 72, "f") <= -2000 and src.rd(cms + 72 + 12, "f") >= 2000 and
          src.rd(cms + 72 + 4, "f") <= -2000 and src.rd(cms + 72 + 16, "f") >= 2000)
    again = zw.write_zone(src, zw.LIST, strings)
    check("rewriting the new zone gives it back byte for byte", zw.zone_stream(again) == zw.zone_stream(new))
    turned = [ln for ln in build_lines if "turned round to match" in ln]
    both = [ln for ln in build_lines if "drawn both ways round" in ln]
    check("turned-round triangles are drawn both ways (%s)" % (both[0].strip() if both else "no line"),
          bool(both) and turned and both[0].split()[2] == turned[0].split()[0])
    dl, ck = [], []
    dnew = ba.build(data, "fake.ff", os.path.join(folder, "area.obj"), rep=lambda s="": dl.append(s), tex=64,
                    debug_materials=True, check=ck)
    # the check report's material numbers are the debug build's
    shown = {}
    for ln in dl:
        parts = ln.split()
        if parts and parts[0].startswith("#") and parts[0][1:].isdigit():
            shown[parts[1]] = parts[0]
    named = {}
    import check_area
    mesh = ba.objmesh.read_obj(os.path.join(folder, "area.obj"), "z")
    good = ba.objmesh.face_normals(mesh)[1] > 1e-4
    counts = ba.collections.Counter(mesh.tri_m[good].tolist())
    draw_m, _ = ba.classify(mesh, ba.SKIP_DRAW, ba.SKIP_COLLIDE, lambda s="": None)
    for mi, k in check_area.material_numbers(mesh, draw_m, counts).items():
        named[mesh.materials[mi][:44]] = "#%d" % k
    check("--check writes its spot list and numbers materials as the debug build does (%d numbered)" % len(shown),
          bool(ck) and ck[0].startswith("tools version:") and any(ln.startswith("spots:") for ln in ck)
          and shown and all(named.get(n) == k for n, k in shown.items()))
    zw.read_zone(dnew, "debug.ff")
    check("--debug-materials builds, reads back and numbers the drawn materials in the report",
          any("DEBUG BUILD" in ln for ln in dl) and any(ln.strip().startswith("#1 ") for ln in dl))


def test_pack():
    rng = np.random.default_rng(1)
    n = rng.normal(size=(2000, 3))
    n /= np.linalg.norm(n, axis=1)[:, None]
    n[:6] = [(1, 0, 0), (-1, 0, 0), (0, 1, 0), (0, -1, 0), (0, 0, 1), (0, 0, -1)]
    p = ba.pack_normals(n)
    back = np.array([bt.unpack_normal(bytes(r)) for r in p])
    check("packed normals: +x is fe7f7f3f as the maps have it", bytes(p[0]).hex() == "fe7f7f3f")
    check("packed normals come back within 1 degree", (np.einsum("ij,ij->i", back, n) /
                                                       np.linalg.norm(back, axis=1) > 0.99985).all())


def test_numbers():
    import re
    img = ba.number_texture(107)
    check("number picture: 64 x 64, black digits on a white band", img.shape == (64, 64, 3) and (img == 0).any()
          and (img == 1).all(2).any())
    check("number pictures differ in color", not np.allclose(ba.number_texture(1)[0, 0], ba.number_texture(2)[0, 0]))
    check("stainless steel is drawn and collides; stains are not drawn",
          not re.search(ba.SKIP_DRAW, "ch_kitchenstainlessteelpanels") and
          not re.search(ba.SKIP_COLLIDE, "ch_trim_stainlessteel_1") and bool(re.search(ba.SKIP_DRAW, "com_stain_01")))


def test_level_script():
    import zlib
    gsc = (b'main()\n{\n\tif (players[i].origin[2] < -11)\n\t{\n\t\tplayers[i] DoDamage( players[i].health + 1000, '
           b'players[i].origin, undefined, undefined, "riflebullet" );\n\t}\n\tself DoDamage( self.health + 1000, '
           b'self.origin, undefined, undefined, "riflebullet" );\n\tbarrel dodamage( 80, P );\n}\n')
    out = {}
    for bo in ("<", ">"):
        src = zw.SrcSpace()
        comp = zlib.compress(gsc)
        data = struct.pack(bo + "2I", len(gsc), len(comp)) + comp
        hdr = src.alloc(12, 4)
        src.set_ptr(hdr, src.cstr("maps/zombie_fake.gsc"))
        src.wr(hdr + 4, "i", len(data))
        src.set_ptr(hdr + 8, src.put(data + b"\0", 4))
        lines = []
        n = ba.disarm_level_script(src, [(zw.ASSET_RAWFILE, hdr)], lines.append)
        text, kind = ba.rawfile_text(src, hdr)
        m, o = src.region(src.ptr(hdr + 8))
        size = src.rd(hdr + 4, "i")
        out[bo] = (n == 2 and b"riflebullet" not in text and b"barrel dodamage" in text and kind == (bo, True)
                   and m[o + size] == 0 and struct.unpack(bo + "2I", bytes(m[o:o + 8])) == (len(text), size - 8))
    check("level script: both out-of-map kills taken out, other damage kept, stored back compressed (both byte "
          "orders)", out["<"] and out[">"])


def test_createfx():
    import zlib
    fx = (b'//_createfx generated\nmain()\n{\n\tent = maps\\_utility::createOneshotEffect( "fire" );\n'
          b'\tent = maps\\_utility::createLoopEffect( "moon" );\n}\n \0')
    src = zw.SrcSpace()
    hdrs = []
    for name in ("maps/createfx/zombie_fake_fx.gsc", "clientscripts/createfx/zombie_fake_fx.csc", "maps/zombie_fake.gsc"):
        comp = zlib.compress(fx)
        data = struct.pack("<2I", len(fx), len(comp)) + comp
        hdr = src.alloc(12, 4)
        src.set_ptr(hdr, src.cstr(name))
        src.wr(hdr + 4, "i", len(data))
        src.set_ptr(hdr + 8, src.put(data + b"\0", 4))
        hdrs.append(hdr)
    lines = []
    n = ba.clear_createfx(src, [(zw.ASSET_RAWFILE, h) for h in hdrs], lines.append)
    texts = [ba.rawfile_text(src, h)[0] for h in hdrs]
    check("placed effects: both createfx scripts get an empty main(), the old one renamed (2 effects each reported), other scripts kept",
          n == 2 and all(b"town_unused_main()\n{\n\tent = " in t and t.endswith(b"\nmain()\n{\n}\n\0") and t.count(b"\0") == 1 and b"return" not in t for t in texts[:2])
          and texts[2] == fx and all("2 effects" in ln for ln in lines))


def test_patch_zone():
    import patch_scripts
    data, _ = ts.made_up_map(True)
    lines = []
    new, kills, fx = patch_scripts.patch(data, "fake_patch.ff", lines.append)
    zw.read_zone(new, "again")
    check("patch_scripts: a zone goes through and reads back (no level script or createfx in it: %d, %d)" % (kills, fx),
          kills == 0 and fx == 0 and len(new) > 0)


def test_script_check():
    p = ba.script_edit_problem
    old = 'main()\n{\n\tif (a) { x DoDamage( 1, "riflebullet" ); }\n}\n\0'
    check("script check: a good edit passes; a lost 0 byte, a broken bracket, a return or a /* */ is refused",
          p(old, old.replace('x DoDamage( 1, "riflebullet" );', "x.k = 1;")) is None
          and p(old, old.rstrip("\0") + "main()\n{\n}\n") and p(old, old.replace("{ x", "x"))
          and p(old, old.replace("{\n\tif", "{\n\treturn;\n\tif")) and p(old, old.replace("x Do", "/* c */ x Do"))
          and p('a("{")\0', 'a("{")\0') is None)


def main():
    test_pack()
    test_script_check()
    test_createfx()
    test_patch_zone()
    test_numbers()
    test_level_script()
    folder = tempfile.mkdtemp(prefix="gp_area_")
    try:
        count = write_area(folder)
        for compact in (True, False):
            test(compact, folder, count)
    finally:
        shutil.rmtree(folder)
    print("\nFAILED: %d" % len(FAILS) if FAILS else "\nall checks passed")
    return 1 if FAILS else 0


if __name__ == "__main__":
    sys.exit(main())
