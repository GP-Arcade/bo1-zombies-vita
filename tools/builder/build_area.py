"""build_area.py - map builder step 4: a cut-out map area (cut_area.py's area.obj, with its textures) written into a
converted map's zone, with no Mod Tools.

    py -3 -I build_area.py C:\\path\\to\\zone\\Common\\zombie_cod5_prototype.ff C:\\path\\to\\town\\area.obj --out town.ff

Like build_testroom.py, the area replaces the map's world, so the map's sky, sun, light grid, scripts and entities stay
valid. What changes:
  - drawing (gfxworld): the map's world surfaces and static models go; the area's triangles come in, one surface for
    each material in each 1024-unit square, every cell drawing every surface (one shared cull group, as the test room);
  - textures: every drawn material gets its own image, made from the PNG its .mtl names (t6_textures.py's output),
    scaled to --tex texels (128 by default) as R5G6B5, on a copy of the map's floor material (its lighting, normal
    and specular maps stay the map's own);
  - lighting: one lightmap texel from the map's floor for everything (flat, as the test room), with a simple shading
    by facing baked into the vertex colors so the shapes read (--no-shade turns it off);
  - collision (clipmap): the area's triangles become the map's triangle collision (vertices, triangles, partitions of
    up to 16 triangles, their vertex lists, edges, borders and a box tree), and every leaf of the map uses it; five
    invisible solid walls (four sides and a floor below) keep players inside the area. How the map's own data sets
    the walkable-edge bits and the borders is learned from the map itself at build time (the report shows how well
    each rule matches the map's own data); the map's own brushes, static models and props collide no more;
  - start points: the map's start structs and info_player_start move onto a street near the area's middle (or
    --spawn x y z).
Zombies: the map's spawners and paths are left as they were, so play it with FREE ROAM (zombies held back).

Materials that only make shadows (caulk, shadowcaster), decals, stains, glass and glow sheets are not drawn; decals,
stains and glow sheets do not collide either (see --skip-draw / --skip-collide). The report lists every material.

Read-only on the source zone and the area files. The new zone goes to --out; to try it, back up the map's .ff and copy
the new one in its place (same name). The report (--report) holds numbers and names only.
"""
import argparse
import collections
import math
import os
import re
import struct
import sys
import time
import zlib

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.path.insert(1, os.path.join(HERE, "..", "mapport"))
import zw  # noqa: E402
import build_testroom as bt  # noqa: E402
import paths  # noqa: E402
import objmesh  # noqa: E402
import tools_version  # noqa: E402
import check_area  # noqa: E402
import check_walk  # noqa: E402
from zw import K_INLINE, K_INSERT, K_OFFSET, K_ALIAS  # noqa: E402

SURF = 80
BRUSH, NODE, LEAF, CMODEL = 96, 20, 44, 72
PART, TREE, BORDER, DMAT = 20, 32, 28, 72
CHUNK = 1024.0        # drawn surfaces: one per material per square of this size
PART_TRIS = 16        # triangles in a collision partition (the map's own use at most 16)
PART_SPAN = 256.0     # a partition stays inside a box this wide
SEGMENT = 65536       # collision triangles index their vertices with 16 bits, inside a 65536-vertex segment
WELD = 1.0 / 16       # collision vertices closer than this are one
WALK_Z = 0.7          # a triangle facing up at least this much can be stood on
WALL_T = 32.0         # the invisible walls round the area
WALL_UP = 512.0       # how far they rise above the area's top

SKIP_DRAW = r"caulk|shadowcaster|^shadow|decal|_dec$|_dec_|stain(?!less)|glass|atmos_|glow|chainlink|treewall|curtain"
SKIP_COLLIDE = r"caulk|shadowcaster|^shadow|decal|_dec$|_dec_|stain(?!less)|atmos_|glow|curtain|wire|cable|" \
               r"light_fluor|_neon_|sign|poster|mural|trash|__nocollide$"
STREET = r"asphalt|road|sidewalk|curb|gutter|concrete_tile"


class Report(bt.Report):
    pass


# ------------------------------------------------------------------------------------------------ small helpers
def pow2_floor(n):
    return 1 << max(int(n), 1).bit_length() - 1


def pack_normals(n):
    """unit normals (N, 3) -> packed (N, 4) uint8: bytes 127 + n / s, the 4th byte w with s = (w + 192) / 32385
    (the map's own +x is fe7f7f3f: (254 - 127) * 255 / 32385 = 1)"""
    n = np.asarray(n, np.float64)
    ln = np.linalg.norm(n, axis=1)
    n = np.where(ln[:, None] > 1e-9, n / np.maximum(ln, 1e-9)[:, None], np.array([0.0, 0.0, 1.0]))
    m = np.abs(n).max(1)
    w = np.clip(np.round(m / 127.0 * 32385 - 192), 0, 255)
    s = (w + 192) / 32385.0
    b = np.clip(np.round(n / s[:, None] + 127), 0, 255)
    return np.concatenate([b, w[:, None]], 1).astype(np.uint8)


def r5g6b5(rgb):
    """(H, W, 3) floats 0..1 -> bytes, blue in the top bits (as the Vita build reads them, like build_testroom)"""
    q = np.clip(rgb, 0, 1)
    r = (q[..., 0] * 31 + 0.5).astype(np.uint16)
    g = (q[..., 1] * 63 + 0.5).astype(np.uint16)
    b = (q[..., 2] * 31 + 0.5).astype(np.uint16)
    return ((b << 11) | (g << 5) | r).astype("<u2").tobytes()


DIGITS = ["111101101101111", "010110010010111", "111001111100111", "111001111001111", "101101111001001",
          "111100111001111", "111100111101111", "111001001001001", "111101111101111", "111101111001111"]


def number_texture(k, size=64):
    """a size x size picture of the number k (black on a color of its own, white band) for --debug-materials"""
    hue = (k * 0.6180339887) % 1.0
    import colorsys
    bg = np.array(colorsys.hsv_to_rgb(hue, 0.65, 0.95))
    img = np.empty((size, size, 3))
    img[:] = bg
    txt = str(k)
    sc = max(1, min(size // (4 * len(txt) + 2), size // 8))
    x0 = (size - (4 * len(txt) - 1) * sc) // 2
    y0 = (size - 5 * sc) // 2
    img[y0 - sc:y0 + 6 * sc, :] = 1.0
    for i, ch in enumerate(txt):
        bits = DIGITS[int(ch)]
        for r in range(5):
            for c in range(3):
                if bits[3 * r + c] == "1":
                    x, y = x0 + (4 * i + c) * sc, y0 + r * sc
                    img[y:y + sc, x:x + sc] = 0.0
    return img


def safe_name(name, used):
    base = "gp_area_" + re.sub(r"[^a-z0-9_]", "_", name.lower())[:40]
    out, k = base, 2
    while out in used:
        out = "%s_%d" % (base[:44], k)
        k += 1
    used.add(out)
    return out


def tri_normals(p, tris):
    a, b, c = p[tris[:, 0]], p[tris[:, 1]], p[tris[:, 2]]
    n = np.cross(b - a, c - a)
    ln = np.linalg.norm(n, axis=1)
    with np.errstate(invalid="ignore", divide="ignore"):
        u = n / ln[:, None]
    u[~np.isfinite(u)] = 0
    return u, ln * 0.5


def point_in_tris(x, y, a, b, c):
    """for the point (x, y): which triangles hold it in x, y, and the height of each there"""
    det = (b[:, 1] - c[:, 1]) * (a[:, 0] - c[:, 0]) + (c[:, 0] - b[:, 0]) * (a[:, 1] - c[:, 1])
    ok = np.abs(det) > 1e-9
    det = np.where(ok, det, 1.0)
    l1 = ((b[:, 1] - c[:, 1]) * (x - c[:, 0]) + (c[:, 0] - b[:, 0]) * (y - c[:, 1])) / det
    l2 = ((c[:, 1] - a[:, 1]) * (x - c[:, 0]) + (a[:, 0] - c[:, 0]) * (y - c[:, 1])) / det
    l3 = 1 - l1 - l2
    inside = ok & (l1 >= -1e-4) & (l2 >= -1e-4) & (l3 >= -1e-4)
    z = l1 * a[:, 2] + l2 * b[:, 2] + l3 * c[:, 2]
    return inside, z


# ------------------------------------------------------------------------------------------------ the map's own collision
class Collision:
    """triangle collision as the clipmap holds it: positions (V, 3), triangles (T, 3) of vertex numbers, partitions
    [(first tri, count, border count, segment, first uind, uind count, first border)], borders (B, 7) floats,
    walkable bits per triangle edge (T, 3) bool, tree records [(centre, half, material, child count, u)]"""

    def __init__(self):
        self.pos = np.zeros((0, 3))
        self.tris = np.zeros((0, 3), np.int64)
        self.parts = []
        self.uinds = np.zeros(0, np.int64)
        self.borders = np.zeros((0, 7))
        self.walk = np.zeros((0, 3), bool)
        self.trees = []
        self.tri_part = np.zeros(0, np.int64)


def read_collision(src, c):
    """the map's triangle collision (None if it has none)"""
    col = Collision()
    nv, nt = src.rd(c + 80, "I"), src.rd(c + 104, "i")
    if not nv or not nt or not src.ptr(c + 84) or not src.ptr(c + 108):
        return None
    col.pos = np.frombuffer(src.read(src.ptr(c + 84), 12 * nv), "<f4").reshape(-1, 3).astype(np.float64)
    local = np.frombuffer(src.read(src.ptr(c + 108), 6 * nt), "<u2").reshape(-1, 3).astype(np.int64)
    nu = src.rd(c + 96, "i")
    uind = np.frombuffer(src.read(src.ptr(c + 100), 2 * nu), "<u2").astype(np.int64) if nu and src.ptr(c + 100) \
        else np.zeros(0, np.int64)
    nb = src.rd(c + 116, "i")
    barr = src.ptr(c + 120)
    col.borders = np.frombuffer(src.read(barr, BORDER * nb), "<f4").reshape(-1, 7).astype(np.float64) if nb and barr \
        else np.zeros((0, 7))
    npart = src.rd(c + 124, "i")
    pa = src.ptr(c + 128)
    tris = local.copy()
    col.tri_part = -np.ones(nt, np.int64)
    uinds = uind.copy()
    for i in range(npart if pa else 0):
        a = pa + PART * i
        tc, bc, seg = src.rd(a, "B"), src.rd(a + 1, "B"), src.rd(a + 2, "B")
        ft, nu_, fu = src.rd(a + 4, "i"), src.rd(a + 8, "i"), src.rd(a + 12, "i")
        bp = src.ptr(a + 16)
        fb = (bp - barr) // BORDER if bp and barr else 0
        col.parts.append((ft, tc, bc, seg, fu, nu_, fb))
        if 0 <= ft and ft + tc <= nt:
            tris[ft:ft + tc] += seg * SEGMENT
            col.tri_part[ft:ft + tc] = i
        if 0 <= fu and fu + nu_ <= len(uinds):
            uinds[fu:fu + nu_] += seg * SEGMENT
    col.tris = tris
    col.uinds = uinds
    wb = src.ptr(c + 112)
    if wb:
        raw = np.frombuffer(src.read(wb, 4 * ((3 * nt + 31) >> 5)), np.uint8)
        bits = np.unpackbits(raw, bitorder="little")[:3 * nt]
        col.walk = bits.reshape(-1, 3).astype(bool)
    else:
        col.walk = np.zeros((nt, 3), bool)
    na, ta = src.rd(c + 132, "i"), src.ptr(c + 136)
    for i in range(na if ta else 0):
        r = src.read(ta + TREE * i, TREE)
        cx, cy, cz, mat, cnt, hx, hy, hz, u = struct.unpack("<3f2H3fi", r)
        col.trees.append(((cx, cy, cz), (hx, hy, hz), mat, cnt, u))
    return col


def weld_ids(pos, weld=WELD):
    q = np.round(np.asarray(pos) / weld).astype(np.int64)
    _, wid = np.unique(q, axis=0, return_inverse=True)
    return wid.reshape(-1)


def edge_table(tris, pos):
    """for each triangle edge k (corner k to corner k+1, positions welded): another triangle using the same edge,
    or -1 -> (T, 3)"""
    t = weld_ids(pos)[tris]
    T = len(t)
    a = t.reshape(-1)
    b = t[:, [1, 2, 0]].reshape(-1)
    lo, hi = np.minimum(a, b), np.maximum(a, b)
    key = lo * (int(t.max()) + 1 if T else 1) + hi
    key[a == b] = -1 - np.arange((a == b).sum())  # (a collapsed edge has no neighbour)
    srt = np.argsort(key, kind="stable")
    ks = key[srt]
    owner = srt // 3
    nb = -np.ones(3 * T, np.int64)
    same_next = np.zeros(len(ks), bool)
    same_next[:-1] = ks[:-1] == ks[1:]
    same_prev = np.zeros(len(ks), bool)
    same_prev[1:] = ks[1:] == ks[:-1]
    pick = np.where(same_next, np.roll(owner, -1), np.where(same_prev, np.roll(owner, 1), -1))
    nb[srt] = pick
    return nb.reshape(T, 3)


def edge_features(pos, tris, nb, sign):
    """per (tri, edge k from corner k): has a neighbour, this triangle walkable, the neighbour walkable, the crease
    flat (normals within ~10 degrees), the crease convex; triangles facing (sign) their cross product"""
    n, area = tri_normals(pos, tris)
    n = n * sign
    walk = n[:, 2] >= WALK_Z
    has = nb >= 0
    j = np.where(has, nb, 0)
    nb_w = has & walk[j]
    cen = pos[tris].mean(1)
    flat = has & ((n[:, None, :] * n[j]).sum(2) > 0.985)
    convex = has & ((n[:, None, :] * (cen[j] - cen[:, None, :])).sum(2) < -1e-3)
    self_w = np.repeat(walk[:, None], 3, 1)
    return dict(has=has, self_w=self_w, nb_w=nb_w, flat=flat, convex=convex, normals=n, area=area)


WALK_RULES = {
    "none": lambda f: np.zeros_like(f["has"]),
    "all": lambda f: np.ones_like(f["has"]),
    "shared": lambda f: f["has"],
    "this triangle walkable": lambda f: f["self_w"],
    "neighbour walkable": lambda f: f["nb_w"],
    "both walkable": lambda f: f["self_w"] & f["nb_w"],
    "this walkable, shared": lambda f: f["self_w"] & f["has"],
    "this walkable, open or convex crease": lambda f: f["self_w"] & (~f["has"] | (f["convex"] & ~f["flat"])),
    "open edge": lambda f: ~f["has"],
    "shared, not flat": lambda f: f["has"] & ~f["flat"],
    "neighbour walkable or open": lambda f: f["nb_w"] | ~f["has"],
}

BORDER_MIN_F1 = 0.5    # a learned border rule is used only if it matches the map's own borders at least this well

BORDER_RULES = {
    "none": lambda f: np.zeros_like(f["has"]),
    "open edges": lambda f: ~f["has"],
    "open edges of walkable triangles": lambda f: ~f["has"] & f["self_w"],
    "open or convex crease, walkable": lambda f: f["self_w"] & (~f["has"] | (f["convex"] & ~f["flat"])),
    "walkable next to not walkable": lambda f: f["self_w"] & (~f["has"] | ~f["nb_w"]),
    "edges to a not walkable or no neighbour": lambda f: ~f["has"] | ~f["nb_w"],
}


def borders_of(P, Q, R, conv):
    """border records (E, 7) for the edges P-Q of triangles whose third corners are R, by convention conv = (normal
    away from the triangle?, direction sign); rows of a zero-length edge are NaN"""
    away, dsign = conv
    d2 = Q[:, :2] - P[:, :2]
    ln = np.hypot(d2[:, 0], d2[:, 1])
    with np.errstate(invalid="ignore", divide="ignore"):
        dirv = d2 / ln[:, None]
    nrm = np.stack([dirv[:, 1], -dirv[:, 0]], 1)
    side = (nrm * (R[:, :2] - P[:, :2])).sum(1)
    flip = (side > 0) == away
    nrm[flip] *= -1
    t = np.stack([nrm[:, 1], -nrm[:, 0]], 1) * dsign
    d = (nrm * P[:, :2]).sum(1)
    sp, sq = (t * P[:, :2]).sum(1), (t * Q[:, :2]).sum(1)
    first = sp <= sq
    start = np.where(first, sp, sq)
    length = np.abs(sq - sp)
    zb = np.where(first, P[:, 2], Q[:, 2])
    with np.errstate(invalid="ignore", divide="ignore"):
        zs = np.where(first, Q[:, 2] - P[:, 2], P[:, 2] - Q[:, 2]) / np.maximum(length, 1e-9)
    out = np.stack([nrm[:, 0], nrm[:, 1], d, zb, zs, start, length], 1)
    out[ln < 1e-6] = np.nan
    return out


def border_of(p, q, third, conv):
    r = borders_of(np.array([p], float), np.array([q], float), np.array([third], float), conv)[0]
    return None if np.isnan(r).any() else tuple(float(x) for x in r)


def all_edge_borders(pos, tris, conv):
    """(T, 3, 7): the border record each triangle edge would get"""
    out = np.zeros((len(tris), 3, 7))
    for k in range(3):
        out[:, k] = borders_of(pos[tris[:, k]], pos[tris[:, (k + 1) % 3]], pos[tris[:, (k + 2) % 3]], conv)
    return out


BORDER_CONVS = [(True, 1), (True, -1), (False, 1), (False, -1)]


def learn(col, rep):
    """how the map's own collision is set: which way triangles face, which edges are walkable and which carry
    borders, and the border convention -> dict"""
    out = dict(sign=1, walk_rule="this walkable, shared", border_rule="open edges of walkable triangles",
               border_conv=BORDER_CONVS[0], learned=False)
    if col is None or not len(col.tris):
        rep("map's collision: no triangles to learn from; using the defaults (%s; %s)" % (out["walk_rule"],
                                                                                         out["border_rule"]))
        return out
    T = len(col.tris)
    n, area = tri_normals(col.pos, col.tris)
    up, down = area[n[:, 2] > 0.9].sum(), area[n[:, 2] < -0.9].sum()
    sign = 1 if up >= down else -1
    share = max(up, down) / max(up + down, 1e-9)
    rep("map's collision: %d triangles, %d vertices, %d partitions (%d in vertex segment > 0), %d borders, %d tree "
        "records" % (T, len(col.pos), len(col.parts), sum(1 for p in col.parts if p[3]), len(col.borders),
                     len(col.trees)))
    rep("  facing: flat triangles face %s by their corner order on %.0f%% of their area" % (
        "up" if sign > 0 else "down", 100 * share))
    out["sign"] = sign
    nb = edge_table(col.tris, col.pos)
    f = edge_features(col.pos, col.tris, nb, sign)
    # walkable bits: score each rule (the bits may number edges from corner k, or by the corner opposite them)
    truth = col.walk
    scores = []
    for name, rule in WALK_RULES.items():
        guess = rule(f)
        for order, g in (("edge k = corners k, k+1", guess), ("edge k = opposite corner k", guess[:, [1, 2, 0]])):
            scores.append(((g == truth).mean(), name, order))
    scores.sort(reverse=True)
    rep("  walkable-edge bits: %d of %d set; best rules: %s" % (truth.sum(), truth.size, "; ".join(
        "%s (%s) %.1f%%" % (nm, od, 100 * s) for s, nm, od in scores[:3])))
    out["walk_rule"], out["walk_order"], out["walk_score"] = scores[0][1], scores[0][2], scores[0][0]
    # borders: which edge of its partition each border lies on, under each convention
    if len(col.borders) and col.parts:
        pb, bt_ = [], []
        M = max(max(p[1] for p in col.parts), 1)
        ptris = -np.ones((len(col.parts), M), np.int64)
        for i, (ft, tc, bc, seg, fu, nu_, fb) in enumerate(col.parts):
            r = np.arange(ft, min(ft + tc, T))
            ptris[i, :len(r)] = r
            for bi in range(fb, min(fb + bc, len(col.borders))):
                pb.append(i)
                bt_.append(bi)
        pb, bt_ = np.array(pb, np.int64), np.array(bt_, np.int64)
        recs = col.borders[bt_]
        cand = ptris[pb]  # (B, M)
        cols = [0, 1, 2, 5, 6]
        best = None
        for conv in BORDER_CONVS:
            eb = all_edge_borders(col.pos, col.tris, conv)  # (T, 3, 7)
            g = eb[np.maximum(cand, 0)]  # (B, M, 3, 7)
            err = np.abs(g[..., cols] - recs[:, None, None, cols]).max(-1)
            err[np.isnan(err)] = 1e9
            err[cand < 0] = 1e9
            flat = err.reshape(len(recs), -1)
            k = flat.argmin(1)
            e = flat[np.arange(len(recs)), k]
            med = float(np.median(e))
            if best is None or med < best[0]:
                best = (med, conv, e, k, g)
        med, conv, e, k, g = best
        hit = e < 0.5
        tri = cand[np.arange(len(recs)), k // 3]
        has_b = np.zeros((T, 3), bool)
        has_b[tri[hit], (k % 3)[hit]] = True
        rep("  borders: %d of %d match an edge of their partition within half a unit (convention: normal %s the "
            "triangle, direction %+d; median error %.3f)" % (hit.sum(), len(recs), "away from" if conv[0]
                                                            else "towards", conv[1], med))
        out["border_conv"] = conv
        bscores = []
        for name, rule in BORDER_RULES.items():
            gg = rule(f)
            tp, fp, fn = (gg & has_b).sum(), (gg & ~has_b).sum(), (~gg & has_b).sum()
            f1 = 2 * tp / max(2 * tp + fp + fn, 1)
            bscores.append((f1, name, tp, fp, fn))
        bscores.sort(reverse=True)
        rep("  border rules (F1, hits, extra, missed): %s" % "; ".join(
            "%s %.2f %d/%d/%d" % (nm, s_, tp, fp, fn) for s_, nm, tp, fp, fn in bscores[:3]))
        out["border_rule"], out["border_score"] = bscores[0][1], bscores[0][0]
        gm = g.reshape(len(recs), -1, 7)[np.arange(len(recs)), k]
        zerr = np.maximum(np.abs(gm[:, 3] - recs[:, 3]), np.abs(gm[:, 4] - recs[:, 4]))[hit]
        if len(zerr):
            rep("  border heights: base and slope within 0.05 of the map's own on %d of %d matched borders" % (
                (zerr < 0.05).sum(), len(zerr)))
    else:
        rep("  borders: none in the map; none written")
        out["border_rule"] = "none"
    out["learned"] = True
    return out


# ------------------------------------------------------------------------------------------------ the area
def classify(mesh, skip_draw, skip_collide, rep):
    draw, collide = [], []
    for name in mesh.materials:
        low = name.lower()
        draw.append(not re.search(skip_draw, low))
        collide.append(not re.search(skip_collide, low))
    return np.array(draw), np.array(collide)


def load_texture(path, size):
    """the PNG as (h, w, 3) floats scaled to powers of two no bigger than size, and its share of see-through texels"""
    from PIL import Image
    im = Image.open(path).convert("RGBA")
    w, h = im.size
    f = max(w, h) / float(size)
    if f > 1:
        w2, h2 = max(4, pow2_floor(round(w / f))), max(4, pow2_floor(round(h / f)))
    else:
        w2, h2 = max(4, pow2_floor(w)), max(4, pow2_floor(h))
    if (w2, h2) != (w, h):
        im = im.resize((w2, h2), Image.BOX if hasattr(Image, "BOX") else Image.BILINEAR)
    a = np.asarray(im, np.float64) / 255.0
    return a[..., :3], float((a[..., 3] < 0.5).mean()), (w, h), (w2, h2)


def find_spawn(cpos, ctris, cnorm, tri_mat, mesh, bounds, rep, given=None):
    """a start point on a street near the area's middle with room to stand, and four spots round it"""
    a, b, c = cpos[ctris[:, 0]], cpos[ctris[:, 1]], cpos[ctris[:, 2]]
    lo, hi = bounds

    def floor_at(x, y, ztop):
        inside, z = point_in_tris(x, y, a, b, c)
        ok = inside & (cnorm[:, 2] > 0.5) & (z <= ztop)
        return float(z[ok].max()) if ok.any() else None

    tlo, thi = np.minimum(np.minimum(a, b), c), np.maximum(np.maximum(a, b), c)
    steep = cnorm[:, 2] < 0.7

    def headroom(x, y, z):
        inside, zz = point_in_tris(x, y, a, b, c)
        if (inside & (zz > z + 1) & (zz < z + 96)).any():
            return False
        # nothing steep (a wall, a prop's side) inside the player's box either: starting inside one drops you through
        return not (steep & (tlo[:, 0] < x + 20) & (thi[:, 0] > x - 20) & (tlo[:, 1] < y + 20) & (thi[:, 1] > y - 20)
                    & (tlo[:, 2] < z + 70) & (thi[:, 2] > z + 4)).any()
    if given:
        p = given
        rep("start: %.0f %.0f %.0f (given)%s" % (p + ("" if headroom(*p) else
                                                       " - WARNING: a wall or prop is inside the player's box there",)))
    else:
        mid = ((lo[0] + hi[0]) / 2, (lo[1] + hi[1]) / 2)
        cen = (a + b + c) / 3
        _, area = tri_normals(cpos, ctris)
        street = np.array([bool(re.search(STREET, mesh.materials[m].lower())) for m in range(len(mesh.materials))])
        p = None
        for want_street in (True, False):
            ok = (cnorm[:, 2] > 0.9) & (area > 300)
            if want_street:
                ok &= street[tri_mat]
            idx = np.nonzero(ok)[0]
            idx = idx[np.argsort(np.hypot(cen[idx, 0] - mid[0], cen[idx, 1] - mid[1]))]
            for i in idx[:400]:
                x, y, z = cen[i]
                fz = floor_at(x, y, z + 1)
                if fz is not None and abs(fz - z) < 2 and headroom(x, y, fz):
                    p = (float(x), float(y), fz + 1.0)
                    rep("start: %.0f %.0f %.0f, on %s, %.0f units from the area's middle" % (
                        p + (mesh.materials[tri_mat[i]], math.hypot(x - mid[0], y - mid[1]))))
                    break
            if p:
                break
        if p is None:
            p = (mid[0], mid[1], hi[2] + 64)
            rep("start: WARNING no open floor found near the middle; using %.0f %.0f %.0f" % p)
    spots = []
    for dx, dy in ((-40, -40), (40, -40), (-40, 40), (40, 40)):
        x, y = p[0] + dx, p[1] + dy
        fz = floor_at(x, y, p[2] + 24)
        spots.append((x, y, fz + 1.0) if fz is not None and abs(fz - p[2]) < 24 and headroom(x, y, fz)
                     else tuple(p))
    return tuple(p), spots


def move_starts(text, spots):
    """the entity string with the start structs and info_player_start moved onto the spots -> (text, moved)"""
    end = "\0" if text.endswith("\0") else ""
    out, moved, k = [], 0, 0
    for kind, v in paths._blocks(text):
        if kind == "raw":
            out.append(v)
            continue
        kv = v
        if paths._get(kv, "targetname") == "initial_spawn_points" or paths._get(kv, "classname") == "info_player_start":
            p = spots[k % len(spots)]
            k += 1
            kv = paths._set(kv, "origin", "%g %g %g" % (round(p[0], 1), round(p[1], 1), round(p[2], 1)))
            moved += 1
        out.append("{\n" + "".join('"%s" "%s"\n' % (a, b) for a, b in kv) + "}\n")
    return "".join(out) + end, moved


def cover_volumes(text):
    """the entity string with every zone volume (info_volume) moved to the world origin -> (text, brush model numbers).
    The retail out-of-playable-area check downs a player who stands in no enabled zone volume, with no bleed-out (game
    over at once in solo), and zombies spawn only for zones a player stands in; the volumes' brush models are then made
    as big as the whole area, so every spot of it is in every zone"""
    end = "\0" if text.endswith("\0") else ""
    out, models = [], []
    for kind, v in paths._blocks(text):
        if kind == "raw":
            out.append(v)
            continue
        kv = v
        model = paths._get(kv, "model") or ""
        if paths._get(kv, "classname") == "info_volume" and model.startswith("*") and model[1:].isdigit():
            kv = paths._set(paths._set(kv, "origin", "0 0 0"), "angles", None)
            models.append(int(model[1:]))
        out.append("{\n" + "".join('"%s" "%s"\n' % (a, b) for a, b in kv) + "}\n")
    return "".join(out) + end, models


# ------------------------------------------------------------------------------------------------ collision building
def build_collision(pos, tris, rules, rep):
    """partitions, vertex lists, walkable bits, borders and the box tree for triangles (corner order already as the
    map wants) -> dict of arrays ready to write. With more than 65536 vertices the partitions go in vertex segments:
    a partition's triangles and vertex list number their vertices from 65536 times its segment (byte 2)"""
    T = len(tris)
    cen = pos[tris].mean(1)
    lo = cen.min(0)
    span = max(float((cen.max(0) - lo).max()), 1.0)
    q = ((cen - lo) / span * 1023).astype(np.int64)

    def spread(v):
        v = v & 0x3FF
        v = (v | (v << 16)) & 0x030000FF
        v = (v | (v << 8)) & 0x0300F00F
        v = (v | (v << 4)) & 0x030C30C3
        v = (v | (v << 2)) & 0x09249249
        return v
    morton = spread(q[:, 0]) | (spread(q[:, 1]) << 1) | (spread(q[:, 2]) << 2)
    order = np.argsort(morton, kind="stable")
    tris = tris[order]
    tmin, tmax = pos[tris].min(1), pos[tris].max(1)
    # partitions: runs of up to 16 triangles in that order, inside a small box
    groups, start = [], 0
    gmin = gmax = None
    for i in range(T):
        if gmin is None:
            gmin, gmax, start = tmin[i].copy(), tmax[i].copy(), i
            continue
        nmin, nmax = np.minimum(gmin, tmin[i]), np.maximum(gmax, tmax[i])
        if i - start >= PART_TRIS or (nmax - nmin).max() > PART_SPAN:
            groups.append((start, i))
            gmin, gmax, start = tmin[i].copy(), tmax[i].copy(), i
        else:
            gmin, gmax = nmin, nmax
    if T:
        groups.append((start, T))
    uinds, parts = [], []
    if len(pos) <= SEGMENT:
        for (s, e) in groups:
            corners = list(dict.fromkeys(tris[s:e].ravel().tolist()))
            parts.append([s, e - s, 0, 0, len(uinds), len(corners), 0])
            uinds += corners
    else:  # (vertices in partition order; each segment filled up to 65536 before the next starts)
        out, seg, seg_map = [], 0, {}
        new_tris = np.zeros_like(tris)
        for (s, e) in groups:
            corners = list(dict.fromkeys(tris[s:e].ravel().tolist()))
            fresh = [v for v in corners if v not in seg_map]
            if len(out) - seg * SEGMENT + len(fresh) > SEGMENT:
                out += [out[-1]] * ((seg + 1) * SEGMENT - len(out))
                seg += 1
                seg_map, fresh = {}, corners
            for v in fresh:
                seg_map[v] = len(out) - seg * SEGMENT
                out.append(v)
            local = [seg_map[v] for v in corners]
            parts.append([s, e - s, 0, seg, len(uinds), len(corners), 0])
            uinds += local
            new_tris[s:e] = np.array([seg_map[v] for v in tris[s:e].ravel().tolist()]).reshape(-1, 3) + seg * SEGMENT
        pos = pos[np.array(out, np.int64)]
        tris = new_tris
    # edges: walkable bits and borders by the rules learned from the map
    nb = edge_table(tris, pos)
    f = edge_features(pos, tris, nb, rules["sign"])  # (corner order is already the map's)
    walk = WALK_RULES.get(rules["walk_rule"], WALK_RULES["this walkable, shared"])(f)
    if rules.get("walk_order") == "edge k = opposite corner k":
        walk = walk[:, [1, 2, 0]]
    want_b = BORDER_RULES.get(rules["border_rule"], BORDER_RULES["none"])(f)
    eb = all_edge_borders(pos, tris, rules["border_conv"])
    want_b &= ~np.isnan(eb).any(2) & (np.nan_to_num(eb[..., 6]) > 0.01)
    borders = []
    for p in parts:
        s, n_ = p[0], p[1]
        sel = eb[s:s + n_][want_b[s:s + n_]][:255]
        p[2], p[6] = len(sel), len(borders)
        borders += list(sel)
    # the box tree: a leaf record for each partition, inner records two children each, children next to each other
    pmin = np.array([pos[tris[p[0]:p[0] + p[1]]].reshape(-1, 3).min(0) for p in parts])
    pmax = np.array([pos[tris[p[0]:p[0] + p[1]]].reshape(-1, 3).max(0) for p in parts])
    pc = (pmin + pmax) / 2
    recs = [None]
    queue = collections.deque([(0, np.arange(len(parts)))])
    while queue:
        slot, ids = queue.popleft()
        mn, mx = pmin[ids].min(0) - 0.125, pmax[ids].max(0) + 0.125
        if len(ids) == 1:
            recs[slot] = ((mn + mx) / 2, (mx - mn) / 2, 0, int(ids[0]))
            continue
        ax = int(np.argmax(mx - mn))
        srt = ids[np.argsort(pc[ids, ax], kind="stable")]
        half = len(srt) // 2
        first = len(recs)
        recs += [None, None]
        recs[slot] = ((mn + mx) / 2, (mx - mn) / 2, 2, first)
        queue.append((first, srt[:half]))
        queue.append((first + 1, srt[half:]))
    segs = 1 + max(p[3] for p in parts) if parts else 1
    rep("collision: %d triangles in %d partitions, %d vertices%s, %d vertex list entries, %d walkable edges, "
        "%d borders, %d tree records" % (T, len(parts), len(pos), "" if segs == 1 else " in %d vertex segments of "
                                         "65536%s" % (segs, " (2 tried in the game and fine)" if segs == 2 else
                                                       " - WARNING: more than 2 untried; with 3, Town started the "
                                                       "player under the map. Fewer colliding props: add_props.py "
                                                       "--collide box"),
                                         len(uinds), int(walk.sum()), len(borders), len(recs)))
    if segs > 255:
        raise zw.BuildError("%d vertex segments, more than a partition can name" % segs)
    return dict(pos=pos, local=tris % SEGMENT, gtris=tris, parts=parts, uinds=np.array(uinds, np.int64), walk=walk,
                borders=np.array(borders, np.float64).reshape(-1, 7), trees=recs, order=order)


def write_collision(src, c, cd, material, contents):
    """the collision arrays into the clipmap at c (the map's own are let go)"""
    src.wr(c + 80, "I", len(cd["pos"]))
    src.set_ptr(c + 84, src.put(cd["pos"].astype("<f4").tobytes(), 16), K_INLINE)
    src.wr(c + 96, "i", len(cd["uinds"]))
    src.set_ptr(c + 100, src.put(cd["uinds"].astype("<u2").tobytes(), 16) if len(cd["uinds"]) else 0, K_INLINE)
    T = len(cd["local"])
    src.wr(c + 104, "i", T)
    src.set_ptr(c + 108, src.put(cd["local"].astype("<u2").tobytes(), 16), K_INLINE)
    bits = np.zeros(32 * ((3 * T + 31) >> 5), np.uint8)
    bits[:3 * T] = cd["walk"].reshape(-1)
    src.set_ptr(c + 112, src.put(np.packbits(bits, bitorder="little").tobytes(), 16), K_INLINE)
    nb = len(cd["borders"])
    barr = src.put(cd["borders"].astype("<f4").tobytes(), 16) if nb else 0
    src.wr(c + 116, "i", nb)
    src.set_ptr(c + 120, barr, K_INLINE)
    pa = src.alloc(PART * len(cd["parts"]), 16)
    for i, (s, n_, bc, seg, fu, nu_, fb) in enumerate(cd["parts"]):
        a = pa + PART * i
        src.wr(a, "B", n_), src.wr(a + 1, "B", bc), src.wr(a + 2, "B", seg)  # (byte 2: the vertex segment)
        src.wr(a + 4, "i", s), src.wr(a + 8, "i", nu_), src.wr(a + 12, "i", fu)
        src.set_ptr(a + 16, barr + BORDER * fb if bc else 0, K_OFFSET)
    src.wr(c + 124, "i", len(cd["parts"]))
    src.set_ptr(c + 128, pa, K_INLINE)
    tr = bytearray()
    for cen, half, cnt, u in cd["trees"]:
        tr += struct.pack("<3f2H3fi", cen[0], cen[1], cen[2], material, cnt, half[0], half[1], half[2], u)
    src.wr(c + 132, "i", len(cd["trees"]))
    src.set_ptr(c + 136, src.put(bytes(tr), 16), K_INLINE)


# ------------------------------------------------------------------------------------------------ materials
def clone_material(src, template, name, image, slot=None):
    """build_testroom's clone_material; slot: the insert slot of an image another material already wrote (its
    color maps then refer to it) -> (material, the image's slot)"""
    mat, replaced = bt.clone_material(src, template, name, image)
    if slot is None:
        return mat, "img/" + name
    table = src.ptr(mat + 180)
    for i in range(src.rd(template + 170, "B")):
        f = table + 16 * i + 12
        if src.rd(table + 16 * i + 7, "B") == 2 and src.ptrs.get(f) == image:
            src.set_ptr(f, image, K_ALIAS, slot)
    return mat, slot


# ------------------------------------------------------------------------------------------------ the level script
KILL_LINE = re.compile(r'([ \t]*)([\w\[\]\.]+)\s+DoDamage\(\s*\2\.health\s*\+\s*\d+\s*,[^;\n]*"riflebullet"\s*\)\s*;',
                       re.I)

# the kill becomes a plain assignment: no comment or new call goes into the game's script (a /* */ comment there may be
# what gave Gisel's 0418 build its "bad syntax" error)
KEEP_ALIVE = "%s.town_kept_alive = 1;"


def rawfile_text(src, hdr):
    """a raw file's text and how it was stored: (text bytes, header kind) - kind None: plain, else the 8-byte
    header's byte order ('<' or '>') before zlib data"""
    n, at = src.rd(hdr + 4, "i"), src.ptr(hdr + 8)
    if not at or n <= 0:
        return None, None
    m, o = src.region(at)
    data = bytes(m[o:o + n])
    if len(data) > 8 and data[8:9] == b"\x78":
        try:
            text = zlib.decompress(data[8:])
        except zlib.error:
            return data, None
        for bo in ("<", ">"):
            a, b = struct.unpack(bo + "2I", data[:8])
            if (a, b) in ((len(text), n - 8), (n - 8, len(text))):
                return text, (bo, a == len(text))
        return text, ("<", True)
    return data, None


def set_rawfile_text(src, hdr, text, kind):
    if kind is None:
        data = text
    else:
        bo, usize_first = kind
        comp = zlib.compress(text, 9)
        data = struct.pack(bo + "2I", *((len(text), len(comp)) if usize_first else (len(comp), len(text)))) + comp
    src.set_ptr(hdr + 8, src.put(data + b"\0", 4), K_INLINE)
    src.wr(hdr + 4, "i", len(data))


def _shape(t):
    """the brackets of a script, outside strings and comments, and whether it ends in a 0 byte"""
    out, i, n = [], 0, len(t)
    while i < n:
        c = t[i]
        if t.startswith("//", i):
            j = t.find("\n", i)
            i = n if j < 0 else j
        elif t.startswith("/*", i):
            j = t.find("*/", i + 2)
            i = n if j < 0 else j + 2
        elif c == '"':
            i += 1
            while i < n and t[i] != '"':
                i += 2 if t[i] == "\\" else 1
            i += 1
        else:
            if c in "{}()[]":
                out.append(c)
            i += 1
    return out, t.endswith("\0")


def script_edit_problem(old, new):
    """None if an edited script still has the old one's shape: brackets that pair up wherever the old ones did, the
    same ending 0 byte, no comment or return added; else what is wrong (the edit is then left out)"""
    (bo, zo), (bn, zn) = _shape(old), _shape(new)
    if zo != zn:
        return "its ending 0 byte would change"
    depth, pairs = [], {"}": "{", ")": "(", "]": "["}
    for c in bn:
        if c in "{([":
            depth.append(c)
        elif not depth or depth.pop() != pairs[c]:
            return "brackets would not pair up"
    if depth:
        return "brackets would not pair up"
    for tok in ("/*", "return"):
        if new.count(tok) != old.count(tok):
            return "it would add %r" % tok
    if "\0" in new.rstrip("\0"):
        return "a 0 byte would sit inside it"
    return None


EDITED = []     # (name, old text, new text) of every script changed, for edited_scripts.txt


def write_edited(path):
    """only the lines this run changed in the game's scripts, 3 lines round each, so a script error in the game can
    be traced to them (the scripts themselves stay on the PC)"""
    import difflib
    with open(path, "w", encoding="utf-8", newline="\n") as f:
        for name, old, new in EDITED:
            f.writelines(difflib.unified_diff(old.splitlines(True), new.splitlines(True), name, name + " (Town)", n=3))
            f.write("\n")


def disarm_level_script(src, assets, rep):
    """the map's own level script kills a player above or below the map's heights ("riflebullet" damage of the
    player's health and more): Town's streets lie lower than Nacht's floor, so those lines are taken out"""
    total = 0
    for t, hdr in assets:
        if t != zw.ASSET_RAWFILE or not hdr or not src.ptr(hdr):
            continue
        name = src.string(src.ptr(hdr)).decode("latin-1").rstrip("\0")
        if not re.match(r"maps/[^/]+\.gsc$", name) or name.startswith("maps/_"):
            continue
        text, kind = rawfile_text(src, hdr)
        if text is None:
            continue
        s = text.decode("latin-1")
        s2, n = KILL_LINE.subn(lambda m: m.group(1) + KEEP_ALIVE % m.group(2), s)
        why = script_edit_problem(s, s2) if n else None
        if why:
            rep("level script: %s - left as it is (%s)" % (name, why))
            continue
        if n:
            set_rawfile_text(src, hdr, s2.encode("latin-1"), kind)
            EDITED.append((name, s, s2))
            rep("level script: %s - %d out-of-map kill%s taken out (Town's streets lie outside Nacht's heights)"
                % (name, n, "" if n == 1 else "s"))
            total += n
    if not total:
        rep("level script: no out-of-map kill found")
    return total


CREATEFX = re.compile(r"(^|/)createfx/[^/]+\.(gsc|csc)$")
FX_ENT = re.compile(r"create(OneshotEffect|LoopEffect|Exploder|LoopSound)\s*\(", re.I)
MAIN_OPEN = re.compile(r"\bmain\s*\(\s*\)\s*\{")


def clear_createfx(src, assets, rep):
    """the map's placed effects (createfx: fires, smoke, glows, the moon) stand at the map's own spots, which are
    inside Town's walls and in front of its buildings: both createfx scripts (server and client) get an empty main()"""
    total = 0
    for t, hdr in assets:
        if t != zw.ASSET_RAWFILE or not hdr or not src.ptr(hdr):
            continue
        name = src.string(src.ptr(hdr)).decode("latin-1").rstrip("\0")
        if not CREATEFX.search(name):
            continue
        text, kind = rawfile_text(src, hdr)
        if text is None:
            continue
        n = len(FX_ENT.findall(text.decode("latin-1")))
        # the map's main() is renamed (never called) and an empty main() added after it: the game's compiler refuses
        # code after a return ("unreachable code", Gisel's 0433 build), so nothing else is touched
        t = text.decode("latin-1")
        m = MAIN_OPEN.search(t)
        if not m:
            rep("placed effects: %s - no main() found, left as it is" % name)
            continue
        body = t[m.start():]
        end = len(body.rstrip("\0"))     # the game's text ends in a 0 byte, which must stay last (Gisel's 0443 build)
        t2 = t[:m.start()] + "town_unused_" + body[:end] + "\nmain()\n{\n}\n" + body[end:]
        why = script_edit_problem(t, t2)
        if why:
            rep("placed effects: %s - left as it is (%s)" % (name, why))
            continue
        set_rawfile_text(src, hdr, t2.encode("latin-1"), kind)
        EDITED.append((name, t, t2))
        rep("placed effects: %s - %d effect%s taken out" % (name, n, "" if n == 1 else "s"))
        total += 1
    if not total:
        rep("placed effects: no createfx script found")
    return total


# ------------------------------------------------------------------------------------------------ the build
def build(data, name, obj, rep=print, tex=128, spawn=None, shade=True, skip_draw=SKIP_DRAW,
          skip_collide=SKIP_COLLIDE, mesh=None, weld=WELD, debug_materials=False, double_turned=True, check=None,
          open_floors=True, top_view=None, fill_gaps=True, disarm_script=True, clear_fx=True):
    t0 = time.time()
    zone, assets, strings = zw.read_zone(data, name)
    src = zw.SrcSpace(zone, strings)
    gw, cm, me = bt.find_assets(assets)
    if not gw or not cm:
        raise zw.BuildError("this zone has no gfxworld or clipmap: build the area into a map's zone")
    me = me or src.ptr(cm + 172)
    rep("read %s in %.0f s: %d assets" % (name, time.time() - t0, len(assets)))
    ents = bt.parse_entities(src.string(src.ptr(me + 4)).decode("latin-1")) if me and src.ptr(me + 4) else []
    what, spawns = bt.start_points(ents)
    if not spawns:
        raise zw.BuildError("no start point among the map's %d entities (the floor material is found under it)"
                            % len(ents))

    # ---- the area
    t1 = time.time()
    if mesh is None:
        mesh = objmesh.read_obj(obj, "z")
    if not mesh.ntris:
        raise zw.BuildError("no triangles in %s" % obj)
    if not len(mesh.uv) or not len(mesh.nrm) or (mesh.tri_t < 0).any() or (mesh.tri_n < 0).any():
        raise zw.BuildError("the area's triangles need texture coordinates and normals (cut_area.py's area.obj "
                            "from t6_export.py has both)")
    rep("area: %s, %d triangles, %d materials, read in %.0f s" % (os.path.basename(obj), mesh.ntris,
                                                                  len(mesh.materials), time.time() - t1))
    draw_m, coll_m = classify(mesh, skip_draw, skip_collide, rep)
    fn, farea = objmesh.face_normals(mesh)
    vn = mesh.nrm[mesh.tri_n].sum(1)
    flip = (fn * vn).sum(1) < 0  # (a triangle whose corner order disagrees with its normals: turned round)
    tv = mesh.tri_v.copy()
    tt, tn = mesh.tri_t.copy(), mesh.tri_n.copy()
    for arr in (tv, tt, tn):
        arr[flip] = arr[flip][:, [0, 2, 1]]
    good = farea > 1e-4
    rep("  %d triangles turned round to match their normals, %d too small left out" % (flip.sum(), (~good).sum()))
    # floors facing down but seen from above (nothing under them, or room for a player on them) showed the sky from
    # above: they are drawn both ways round, as the turned-round triangles are
    tex_ok = np.array([check_area.texture_path(mesh, n) is not None for n in mesh.materials], bool) \
        if len(mesh.materials) else np.zeros(0, bool)
    fz_eff = np.where(flip, -fn[:, 2], fn[:, 2])
    opened = check_area.open_down(mesh.pos, tv, fz_eff, good & draw_m[mesh.tri_m] & tex_ok[mesh.tri_m]) \
        if open_floors else np.zeros(len(tv), bool)
    # decals and stains with no drawn surface behind them are the only floor or wall there (a lane line on a road
    # left as a gap in the asphalt): those triangles are drawn, the rest of the decals are not
    fill_m = np.array([bool(re.search(check_area.FILL, n.lower())) for n in mesh.materials], bool) & ~draw_m & tex_ok \
        if len(mesh.materials) else np.zeros(0, bool)
    fn_eff = np.where(flip[:, None], -fn, fn)
    fill = check_area.decal_gaps(mesh.pos, tv, fn_eff, good, draw_m[mesh.tri_m] & tex_ok[mesh.tri_m],
                                 fill_m[mesh.tri_m]) if fill_gaps and fill_m.any() else np.zeros(len(tv), bool)
    if fill.any():
        rep("  %d decal or stain triangles are the only surface where they lie: drawn" % fill.sum())
    part_m = np.zeros(len(mesh.materials), bool)
    part_m[np.unique(mesh.tri_m[fill])] = True
    nN = len(mesh.nrm)
    if opened.any():
        rep("  %d floor triangles face down but are seen from above: drawn both ways round" % opened.sum())
    lo, hi = mesh.pos[tv[good]].reshape(-1, 3).min(0), mesh.pos[tv[good]].reshape(-1, 3).max(0)
    rep("  bounds %.0f %.0f %.0f to %.0f %.0f %.0f" % (tuple(lo) + tuple(hi)))

    # ---- what the map's world gives the area: winding, normal layout, the floor material, a lightmap texel
    world = bt.World(src, gw, rep)
    sign, normals, ts, lmap, color = bt.survey(world, min(spawns, key=lambda p: p[2]), rep)
    tsurf = world.surf(ts)
    tmat = src.ptr(tsurf["addr"] + 48)
    tmat_name = src.string(src.ptr(tmat)).decode("latin-1")[:-1] if src.ptr(tmat) else "?"
    surf_tail = src.read(tsurf["addr"] + 52, 4)
    extra = normals[(0, 0, 1)][1]

    # ---- textures and materials
    lm = src.ptr(gw + 360)
    lm_image = None
    for i in range(src.rd(gw + 356, "i") if lm else 0):
        for k in range(3):
            img = src.ptr(lm + 12 * i + 4 * k)
            if img and src.ptr(img) and src.rd(src.ptr(img) + 4, "i") == bt.D3DFMT_R5G6B5:
                lm_image = lm_image or img
    if lm_image is None:
        raise zw.BuildError("no R5G6B5 lightmap image in the map to model the new images on")
    ttable = src.ptr(tmat + 180)
    color_image = None
    for i in range(src.rd(tmat + 170, "B")):
        if src.rd(ttable + 16 * i + 7, "B") == 2 and src.ptr(ttable + 16 * i + 12):
            color_image = src.ptr(ttable + 16 * i + 12)
            break
    if color_image is None:
        raise zw.BuildError("the map's floor material %s has no color map to replace" % tmat_name)
    semantic = src.rd(color_image + 5, "B")
    counts = collections.Counter(mesh.tri_m[good].tolist())
    if check is not None:
        t3 = time.time()
        check += check_area.check(mesh, flip, good, draw_m.copy(), counts, tools_version.stamp(), opened, tex_ok,
                                  fill)
        rep("check: %s (%.0f s)" % (check[-1], time.time() - t3))
        if top_view:
            tw, th = check_area.top_view(top_view, mesh.pos, tv, fz_eff, good, (draw_m & tex_ok)[mesh.tri_m] | fill,
                                         opened, getattr(check_area.check, "last_spots", ()))
            rep("check: top view %s (%dx%d pixels of %g units)" % (top_view, tw, th, check_area.TOP_PIXEL))
    images = {}  # png path -> (image, bytes, size)
    mats = {}    # material index -> (material, slot)
    new_mats, used = [], set()
    debug_no = {}
    if debug_materials:
        rep("DEBUG BUILD (--debug-materials): every drawn material shows its number (#N below) on a color of its own")
    rep("materials (triangles, drawn, collides, texture):")
    for mi, mname in sorted(enumerate(mesh.materials), key=lambda t: -counts[t[0]]):
        if not counts[mi]:
            continue
        note = ""
        if draw_m[mi] or part_m[mi]:
            entry = mesh.mtl.get(mname, {})
            path = None
            for key in ("map_kd", "map_ka"):
                if key in entry:
                    path = objmesh.resolve_path(mesh.mtl_dir, entry[key])
                    break
            if debug_materials and path is not None:
                # (only what the normal build draws gets a number, so both builds and the check agree on them)
                debug_no[mi] = len(debug_no) + 1
                path = "debug:%d" % debug_no[mi]
            if path is None:
                draw_m[mi] = False
                note = "no texture file, not drawn"
            else:
                if path not in images:
                    if path.startswith("debug:"):
                        rgb, clear_share, (w, h), (w2, h2) = number_texture(debug_no[mi]), 0.0, (64, 64), (64, 64)
                    else:
                        rgb, clear_share, (w, h), (w2, h2) = load_texture(path, tex)
                    pixels = r5g6b5(rgb)
                    nm = safe_name(os.path.splitext(os.path.basename(path))[0], used)
                    img = bt.make_image(src, lm_image, semantic, nm, pixels, w2, h2)
                    images[path] = [img, len(pixels), (w, h, w2, h2, clear_share), None]
                img, size, (w, h, w2, h2, clear_share), slot = images[path]
                first = slot is None
                mn = safe_name(mname, used)
                mat, images[path][3] = clone_material(src, tmat, mn, img, slot)
                new_mats.append((mn, mat, size))
                mats[mi] = (mat, "mat/" + mn)
                note = "%dx%d -> %dx%d%s%s" % (w, h, w2, h2, ", %.0f%% see-through" % (100 * clear_share)
                                                if clear_share > 0.01 else "", "" if first else " (shared)")
                if part_m[mi] and not draw_m[mi]:
                    note += ", drawn only where it is the only surface (%d triangles)" % (
                        fill & (mesh.tri_m == mi)).sum()
        else:
            note = "not drawn"
        rep("  %s%-44s %7d  %-3s %-3s %s" % ("#%-4d" % debug_no[mi] if mi in debug_no else "     " if debug_materials
                                              else "", mname[:44], counts[mi],
                                              "yes" if draw_m[mi] else "part" if part_m[mi] else "no",
                                              "yes" if coll_m[mi] else "no", note))
    if not new_mats:
        raise zw.BuildError("no material of the area could be drawn")
    mm_count = src.rd(gw + 628, "i")
    mm = bt.extend_array(src, gw + 632, mm_count, 8, bytes(8 * len(new_mats)))
    for i, (mn, mat, size) in enumerate(new_mats):
        e = mm + 8 * (mm_count + i)
        src.set_ptr(e, mat, K_INSERT, "mat/" + mn)
        src.wr(e + 4, "i", size)
    src.wr(gw + 628, "i", mm_count + len(new_mats))
    rep("textures: %d images (%d texels at most a side, R5G6B5), %d materials on copies of %s" % (
        len(images), tex, len(new_mats), tmat_name))

    # ---- drawn surfaces: one per material per square, corners (position, uv, normal) shared inside a surface
    # a triangle turned round to match its normals is also drawn the other way round (its normals turned too): if
    # its normals were the wrong ones, it would otherwise leave a hole seen from one side and a dark patch from the
    # other
    nrm_all = mesh.nrm / np.maximum(np.linalg.norm(mesh.nrm, axis=1), 1e-9)[:, None]
    nrm_all = np.concatenate([nrm_all, -nrm_all])  # (index + nN: the same normal turned round)
    tri_m, dgood = mesh.tri_m, good
    tri_draw = draw_m[mesh.tri_m] | fill
    if double_turned or opened.any():
        dup = np.nonzero(((flip if double_turned else False) | opened) & good & tri_draw)[0]
        tv = np.concatenate([tv, tv[dup][:, [0, 2, 1]]])
        tt = np.concatenate([tt, tt[dup][:, [0, 2, 1]]])
        tn = np.concatenate([tn, (tn[dup][:, [0, 2, 1]] + nN) % (2 * nN)])
        tri_m = np.concatenate([tri_m, tri_m[dup]])
        dgood = np.concatenate([good, np.ones(len(dup), bool)])
        tri_draw = np.concatenate([tri_draw, np.ones(len(dup), bool)])
        rep("drawing: the %d triangles turned round, or facing down but seen from above, are drawn both ways round"
            % len(dup))
    drawn = np.nonzero(dgood & tri_draw)[0]
    cen = mesh.pos[tv[drawn]].mean(1)
    cell = np.floor((cen[:, :2] - lo[:2]) / CHUNK).astype(np.int64)
    key = tri_m[drawn] * 1000000 + cell[:, 0] * 1000 + cell[:, 1]
    srt = np.argsort(key, kind="stable")
    drawn, key = drawn[srt], key[srt]
    bounds_idx = np.nonzero(np.diff(key))[0] + 1
    groups = np.split(drawn, bounds_idx)
    order = (0, 1, 2) if sign > 0 else (0, 2, 1)  # (OBJ corners run counter-clockwise seen from the front)
    packed_all = pack_normals(nrm_all)
    base_rgb = np.frombuffer(color[:3], np.uint8).astype(np.float64)
    vchunks, ichunks, surf_specs = [], [], []
    vtotal = itotal = 0
    for g in groups:
        while len(g):
            # a surface holds at most 65535 vertices
            take = g[:20000]
            g = g[20000:]
            corners = np.stack([tv[take], tt[take], tn[take]], 2)[:, list(order)].reshape(-1, 3)
            uniq, inv = np.unique(corners, axis=0, return_inverse=True)
            inv = inv.reshape(-1)
            p = mesh.pos[uniq[:, 0]].astype("<f4")
            uv = mesh.uv[uniq[:, 1]]
            n = nrm_all[uniq[:, 2]]
            if shade:
                f = np.clip(0.70 + 0.30 * n[:, 2] + 0.08 * n[:, 0], 0.35, 1.0)
            else:
                f = np.ones(len(n))
            rgb = np.clip(np.round(base_rgb[None, :] * f[:, None]), 0, 255).astype(np.uint8)
            col4 = np.concatenate([rgb, np.full((len(n), 1), 255, np.uint8)], 1)
            tex4 = np.stack([uv[:, 0], 1.0 - uv[:, 1], np.full(len(n), lmap[0]), np.full(len(n), lmap[1])],
                            1).astype("<f4")
            pk = packed_all[uniq[:, 2]]
            if world.compact:
                rec = np.zeros(len(n), dtype=[("p", "<f4", 3), ("c", "u1", 4), ("t", "<f4", 4), ("n", "u1", 4)])
            else:
                rec = np.zeros(len(n), dtype=[("p", "<f4", 3), ("x0", "u1", 4), ("c", "u1", 4), ("t", "<f4", 4),
                                              ("n", "u1", 4), ("x1", "u1", 4)])
                rec["x0"] = np.frombuffer(extra[:4], np.uint8)
                rec["x1"] = np.frombuffer(extra[4:8], np.uint8)
            rec["p"], rec["c"], rec["t"], rec["n"] = p, col4, tex4, pk
            vchunks.append(rec.tobytes())
            ichunks.append(inv.astype("<u2").tobytes())
            pmin, pmax = p.min(0).astype(np.float64), p.max(0).astype(np.float64)
            surf_specs.append((vtotal, len(n), itotal, len(take), tri_m[take[0]], pmin, pmax))
            vtotal += len(n)
            itotal += 3 * len(take)
    S = len(surf_specs)
    if S > 0xFFFF:
        raise zw.BuildError("%d surfaces, more than the world's 65535" % S)
    surfs = src.alloc(SURF * S, 16)
    for i, (fv, vc, fi, tc, mi, pmin, pmax) in enumerate(surf_specs):
        a = surfs + SURF * i
        for k in range(3):
            src.wr(a + 4 * k, "f", pmin[k] - 1), src.wr(a + 16 + 4 * k, "f", pmax[k] + 1)
            src.wr(a + 56 + 4 * k, "f", pmin[k]), src.wr(a + 68 + 4 * k, "f", pmax[k])
        src.wr(a + 12, "i", tsurf["layer"])
        src.wr(a + 28, "i", fv), src.wr(a + 32, "H", vc), src.wr(a + 34, "H", tc), src.wr(a + 36, "i", fi)
        half = float(np.linalg.norm(pmax - pmin)) / 2
        src.wr(a + 40, "f", max(tsurf["himip"], half * half))
        src.wr(a + 44, "i", -1)
        mat, slot = mats[mi]
        src.set_ptr(a + 48, mat, K_ALIAS, slot)
        m, o = src.region(a + 52)
        m[o:o + 4] = surf_tail
    rep("drawing: %d surfaces, %d vertices, %d triangles (%.1f MB of vertices, %.1f MB of indices)" % (
        S, vtotal, itotal // 3, vtotal * world.stride / 1048576.0, itotal * 2 / 1048576.0))

    # ---- gfxworld (as build_testroom, with the area's bounds)
    rmin, rmax = lo, hi
    w = gw
    src.wr(w + 16, "i", S)
    src.wr(w + 20, "i", 0), src.set_ptr(w + 24, 0), src.wr(w + 28, "i", 0), src.set_ptr(w + 32, 0)
    src.wr(w + 36, "i", 0), src.set_ptr(w + 40, 0)
    src.wr(w + 500, "I", vtotal)
    src.set_ptr(w + 504, src.put(b"".join(vchunks), 16), K_INLINE)
    src.wr(w + 528, "i", itotal)
    src.set_ptr(w + 532, src.put(b"".join(ichunks), 16), K_INLINE)
    for k in range(3):
        src.wr(w + 600 + 4 * k, "f", min(src.rd(w + 600 + 4 * k, "f"), float(rmin[k]) - WALL_T))
        src.wr(w + 612 + 4 * k, "f", max(src.rd(w + 612 + 4 * k, "f"), float(rmax[k]) + WALL_T))
    lights = src.rd(w + 256, "I")
    sg = src.ptr(w + 828)
    for i in range(lights if sg else 0):
        src.wr(sg + 12 * i, "H", 0), src.wr(sg + 12 * i + 2, "H", 0)
        src.set_ptr(sg + 12 * i + 4, 0), src.set_ptr(sg + 12 * i + 8, 0)
    bm, bm_count = src.ptr(w + 596), src.rd(w + 592, "i")
    for i in range(bm_count if bm else 0):
        b = bm + 60 * i
        if i == 0:
            src.wr(b + 52, "I", S), src.wr(b + 56, "I", 0)
            for k in range(3):
                src.wr(b + 28 + 4 * k, "f", float(rmin[k]) - WALL_T), src.wr(b + 40 + 4 * k, "f", float(rmax[k]) + WALL_T)
        else:
            src.wr(b + 52, "I", 0), src.wr(b + 56, "I", 0xFFFFFFFF)
    d = w + 836
    src.wr(d + 0, "I", 0), src.wr(d + 4, "I", 0), src.wr(d + 36, "I", 0)
    for off in (44, 48, 52, 68, 76, 84, 96):
        src.set_ptr(d + off, 0)
    src.wr(d + 8, "I", S)
    src.wr(d + 12, "I", 0), src.wr(d + 16, "I", S)
    for off in (20, 24, 28, 32):
        src.wr(d + off, "I", S)
    src.wr(d + 40, "I", (S + 127) // 128 * 4)
    src.set_ptr(d + 80, src.put(struct.pack("<%dH" % S, *range(S)), 16), K_INLINE)
    src.set_ptr(d + 88, surfs, K_INLINE)
    dd = w + 948
    for off in range(0, 16, 4):
        src.wr(dd + off, "I", 0)
    for off in range(16, 48, 4):
        src.set_ptr(dd + off, 0)
    for off in (804, 808, 816, 820, 824):
        src.set_ptr(w + off, 0)
    cells, ncells = src.ptr(w + 340), src.rd(w + 320, "i")
    for i in range(ncells if cells else 0):
        tree = src.alloc(40, 16)
        for k in range(3):
            src.wr(tree + 4 * k, "f", float(rmin[k]) - WALL_T)
            src.wr(tree + 12 + 4 * k, "f", float(rmax[k]) + WALL_T)
        src.wr(tree + 24, "H", 0), src.wr(tree + 26, "H", S), src.wr(tree + 28, "H", 0)
        src.wr(cells + 56 * i + 24, "i", 1)
        src.set_ptr(cells + 56 * i + 28, tree, K_INLINE)
        src.wr(cells + 56 * i + 40, "i", 1)
        src.set_ptr(cells + 56 * i + 44, src.put(struct.pack("<i", 0), 4), K_INLINE)
    group = src.alloc(32, 16)
    for k in range(3):
        src.wr(group + 4 * k, "f", float(rmin[k]) - WALL_T), src.wr(group + 12 + 4 * k, "f", float(rmax[k]) + WALL_T)
    src.wr(group + 24, "i", S), src.wr(group + 28, "i", 0)
    src.wr(w + 260, "i", 1)
    src.set_ptr(d + 92, group, K_INLINE)
    rep("visibility: %d cells, each drawing every surface; the map's static models and props left out" % ncells)

    # ---- collision
    c = cm
    old = read_collision(src, c)
    rules = learn(old, rep)
    if rules.get("border_rule", "none") != "none" and rules.get("border_score", 1.0) < BORDER_MIN_F1:
        # a rule that puts borders where the map has none (Nacht: F1 0.11, 16 times too many) left invisible slopes
        # the player climbs (Gisel, 2026-12-15): borders only from a rule that matches the map well
        rep("collision borders: none written (the best rule matches the map's own borders only %.2f, under %.2f)"
            % (rules["border_score"], BORDER_MIN_F1))
        rules["border_rule"] = "none"
    ctake = np.nonzero(good & coll_m[mesh.tri_m])[0]
    # weld the corners, drop what welding flattens
    q = np.round(mesh.pos / weld).astype(np.int64)
    uq, wid = np.unique(q, axis=0, return_inverse=True)
    wid = wid.reshape(-1)
    ct = wid[tv[ctake]]
    ok = (ct[:, 0] != ct[:, 1]) & (ct[:, 1] != ct[:, 2]) & (ct[:, 0] != ct[:, 2])
    cpos_ = uq.astype(np.float64) * weld
    cn_, carea = tri_normals(cpos_, ct)
    ok &= carea > 1e-3
    ctris, ctake, cn = ct[ok], ctake[ok], cn_[ok]
    used_v = np.unique(ctris)
    remap = -np.ones(len(cpos_), np.int64)
    remap[used_v] = np.arange(len(used_v))
    cpos, ctris = cpos_[used_v], remap[ctris]
    rep("collision: %d of the area's triangles collide; corners welded to %g units (%d vertices)" % (
        len(ctris), weld, len(cpos)))
    # floors that face down but are seen from above are walked on from above: they collide facing up (as they're drawn
    # both ways round); facing down, the player fell through them (Town's bank and bar, Gisel 2026-12-15)
    up_c = opened[ctake]
    ctris[up_c] = ctris[up_c][:, [0, 2, 1]]
    if up_c.any():
        rep("collision: %d floor triangles facing down but seen from above collide facing up" % up_c.sum())
    if rules["sign"] < 0:  # (the map's flat floors face up with their corners clockwise: turn ours round)
        ctris = ctris[:, [0, 2, 1]]
    cd = build_collision(cpos, ctris, rules, rep)
    # the material the tree records carry: the map's most used one that is solid
    dm, ndm = src.ptr(c + 28), src.rd(c + 24, "I")
    names = []
    for i in range(ndm if dm else 0):
        raw = src.read(dm + DMAT * i, 64)
        names.append((raw.split(b"\0")[0].decode("latin-1", "replace"), src.rd(dm + DMAT * i + 64, "i"),
                      src.rd(dm + DMAT * i + 68, "i")))
    use = collections.Counter(t[2] for t in (old.trees if old else []))
    solid = [m for m, _ in use.most_common() if m < len(names) and names[m][2] & 1]
    if solid:
        cmat = solid[0]
    else:
        cmat = next((i for i, t in enumerate(names) if t[2] & 1), 0)
    ccontents = names[cmat][2] if cmat < len(names) else 1
    rep("collision material: %d (%s, surface flags 0x%08x, contents 0x%08x)%s" % (
        cmat, names[cmat][0] if cmat < len(names) else "?", (names[cmat][1] if cmat < len(names) else 0) & 0xFFFFFFFF,
        ccontents & 0xFFFFFFFF, "" if solid else " - WARNING: not one the map's own triangles use"))
    write_collision(src, c, cd, cmat, ccontents)
    # the invisible walls: brushes, as the test room's
    walls = [("wall -x", (lo[0] - WALL_T, lo[1] - WALL_T, lo[2] - 64 - WALL_T), (lo[0], hi[1] + WALL_T, hi[2] + WALL_UP)),
             ("wall +x", (hi[0], lo[1] - WALL_T, lo[2] - 64 - WALL_T), (hi[0] + WALL_T, hi[1] + WALL_T, hi[2] + WALL_UP)),
             ("wall -y", (lo[0], lo[1] - WALL_T, lo[2] - 64 - WALL_T), (hi[0], lo[1], hi[2] + WALL_UP)),
             ("wall +y", (lo[0], hi[1], lo[2] - 64 - WALL_T), (hi[0], hi[1] + WALL_T, hi[2] + WALL_UP)),
             ("floor", (lo[0], lo[1], lo[2] - 64 - WALL_T), (hi[0], hi[1], lo[2] - 64))]
    walls = [(n_, tuple(float(x) for x in a), tuple(float(x) for x in b)) for n_, a, b in walls]
    nb_old = src.rd(c + 148, "H")
    brushes_old = src.ptr(c + 152)
    tally = collections.Counter()
    for i in range(nb_old):
        b = brushes_old + BRUSH * i
        if src.rd(b + 28, "I") == 0 and src.rd(b + 12, "i") & 1:
            tally[src.read(b + 12, 4) + src.read(b + 36, 48) + src.read(b + 84, 4)] += 1
    if tally:
        tb = tally.most_common(1)[0][0]
        bcontents, bflags, tverts = struct.unpack_from("<i", tb)[0], tb[4:52], struct.unpack_from("<I", tb, 52)[0]
    else:
        bcontents, bflags, tverts = 1, struct.pack("<6i", *[1] * 6) + bytes(24), 0
    N = len(walls)
    if nb_old + N > 0xFFFF:
        raise zw.BuildError("too many brushes")
    vstart = 0
    if tverts:
        nv_old = src.rd(c + 88, "I")
        corners = b"".join(struct.pack("<3f", (mn, mx)[k & 1][0], (mn, mx)[(k >> 1) & 1][1], (mn, mx)[(k >> 2) & 1][2])
                           for _, mn, mx in walls for k in range(8))
        verts = bt.extend_array(src, c + 92, nv_old, 12, corners)
        src.wr(c + 88, "I", nv_old + 8 * N)
        vstart = verts + 12 * nv_old
    brushes = bt.extend_array(src, c + 152, nb_old, BRUSH, bytes(BRUSH * N))
    for i, (_, mn, mx) in enumerate(walls):
        b = brushes + BRUSH * (nb_old + i)
        for k in range(3):
            src.wr(b + 4 * k, "f", mn[k]), src.wr(b + 16 + 4 * k, "f", mx[k])
        src.wr(b + 12, "i", bcontents)
        src.wr(b + 28, "I", 0)
        m, o = src.region(b + 36)
        m[o:o + 48] = bflags
        if tverts:
            src.wr(b + 84, "I", 8)
            src.set_ptr(b + 88, vstart + 12 * 8 * i, K_OFFSET)
    src.wr(c + 148, "H", nb_old + N)
    nn_old = src.rd(c + 56, "I")
    nodes = bt.extend_array(src, c + 60, nn_old, NODE, bytes(NODE))
    node = nodes + NODE * nn_old
    src.wr(node + 0, "B", 0)
    src.wr(node + 2, "h", N)
    src.wr(node + 4, "i", bcontents)
    src.set_ptr(node + 8, src.put(struct.pack("<%dH" % N, *range(nb_old, nb_old + N)), 4), K_INLINE)
    src.wr(c + 56, "I", nn_old + 1)
    bmin = tuple(float(x) - 2 * WALL_T for x in (lo[0], lo[1], lo[2] - 64))
    bmax = tuple(float(x) + 2 * WALL_T for x in (hi[0], hi[1], hi[2] + WALL_UP))

    def area_leaf(l, on):
        src.wr(l + 0, "H", 0), src.wr(l + 2, "H", 1 if on else 0)
        src.wr(l + 4, "i", bcontents if on else 0)
        src.wr(l + 8, "i", ccontents if on else 0)
        for k in range(3):
            src.wr(l + 12 + 4 * k, "f", bmin[k] if on else 0.0)
            src.wr(l + 24 + 4 * k, "f", bmax[k] if on else 0.0)
        src.wr(l + 36, "i", nn_old if on else 0)
    leafs, nleafs = src.ptr(c + 52), src.rd(c + 48, "I")
    for i in range(nleafs):
        area_leaf(leafs + LEAF * i, True)
    cmodels, ncm = src.ptr(c + 144), src.rd(c + 140, "I")
    for i in range(ncm if cmodels else 0):
        area_leaf(cmodels + CMODEL * i + 28, i == 0)
    if cmodels and ncm:
        mn = [min(src.rd(cmodels + 4 * k, "f"), bmin[k]) for k in range(3)]
        mx = [max(src.rd(cmodels + 12 + 4 * k, "f"), bmax[k]) for k in range(3)]
        for k in range(3):
            src.wr(cmodels + 4 * k, "f", mn[k]), src.wr(cmodels + 12 + 4 * k, "f", mx[k])
        src.wr(cmodels + 24, "f", math.sqrt(sum(max(abs(mn[k]), abs(mx[k])) ** 2 for k in range(3))))
    src.wr(c + 16, "I", 0), src.set_ptr(c + 20, 0)
    for off in range(252, 262, 2):
        src.wr(c + off, "H", 0)
    for off in range(264, 312, 4):
        src.set_ptr(c + off, 0)
    rep("collision: %d leafs use the area's triangles (tree record 0) and the 5 walls round it (brush node %d); "
        "the map's %d brush models, static models and props collide no more" % (nleafs, nn_old, max(ncm - 1, 0)))

    # ---- start points
    p, spots = find_spawn(cpos, ctris, cn, mesh.tri_m[ctake], mesh, (lo, hi), rep, spawn)
    if check is not None:
        # what will play wrong: drawn floor with no collision, undrawn ramps, a start in a wall (check_walk.py)
        t4 = time.time()
        dsel = np.nonzero(good & draw_m[mesh.tri_m])[0]
        wl, _ = check_walk.check_walk(mesh.pos, tv[dsel], cpos, ctris, spawn=np.asarray(p, float),
                                      draw_mat=mesh.tri_m[dsel], names=mesh.materials)
        check += [""] + wl
        rep("check: %s (%.0f s)" % (wl[0], time.time() - t4))
    if me and src.ptr(me + 4):
        text = src.string(src.ptr(me + 4)).decode("latin-1")
        text, moved = move_starts(text, spots)
        text, vols = cover_volumes(text)
        for m in sorted(set(vols)):
            if cmodels and 0 < m < ncm:
                cm = cmodels + CMODEL * m
                for k in range(3):
                    src.wr(cm + 4 * k, "f", bmin[k]), src.wr(cm + 12 + 4 * k, "f", bmax[k])
                src.wr(cm + 24, "f", math.sqrt(sum(max(abs(bmin[k]), abs(bmax[k])) ** 2 for k in range(3))))
        raw = text.encode("latin-1")
        src.set_ptr(me + 4, src.put(raw, 1), K_INLINE)
        src.wr(me + 8, "i", len(raw))
        rep("start points: %d moved (%s)" % (moved, "; ".join("%.0f %.0f %.0f" % s for s in spots)))
        rep("zone volumes: %d made as big as the area (brush models %s), so the whole area is playable and no "
            "out-of-area check downs the player" % (len(vols), " ".join("*%d" % m for m in sorted(set(vols))) or "-"))
    if disarm_script:
        disarm_level_script(src, assets, rep)
    if clear_fx:
        clear_createfx(src, assets, rep)
    rep("zombies: the map's spawners and paths are unchanged; play with FREE ROAM (zombies held back)")

    # ---- write and read back
    t2 = time.time()
    report = {}
    new = zw.write_zone(src, zw.LIST, strings, report=report)
    rep("wrote %d bytes (%.1f MB) in %.0f s; pointers inline %d, inserted %d, offsets %d, aliases %d, unshared %d" % (
        len(new), len(new) / 1048576.0, time.time() - t2, report[K_INLINE], report[K_INSERT], report[K_OFFSET],
        report[K_ALIAS], report["unshared"]))
    if report["unshared"]:
        rep("  WARNING: %d references could not be shared and were written out again" % report["unshared"])
    z2, a2, _ = zw.read_zone(new, "built")
    g2, c2, _ = bt.find_assets(a2)
    sp = zw.SrcSpace(z2)
    back = read_collision(sp, c2)
    checks = [("surfaces", sp.rd(g2 + 16, "i"), S), ("vertices", sp.rd(g2 + 500, "I"), vtotal),
              ("collision triangles", len(back.tris) if back else 0, len(cd["local"])),
              ("partitions", len(back.parts) if back else 0, len(cd["parts"])),
              ("borders", len(back.borders) if back else 0, len(cd["borders"])),
              ("tree records", len(back.trees) if back else 0, len(cd["trees"])),
              ("brushes", sp.rd(c2 + 148, "H"), nb_old + N)]
    for what_, got, want in checks:
        if got != want:
            raise zw.BuildError("read back: %s %d, expected %d" % (what_, got, want))
    if back is not None and not np.array_equal(back.tris, cd["gtris"]):
        raise zw.BuildError("read back: the collision triangles differ from what was written")
    rep("read back with the repo's zone reader: every stream byte read; %s" % ", ".join(
        "%s %d" % (a, b) for a, _, b in checks))
    return new


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("zone", help="the map's converted zone (.ff), e.g. zombie_cod5_prototype.ff")
    ap.add_argument("obj", help="cut_area.py's area.obj (its area.mtl and the textures it names beside it)")
    ap.add_argument("--out", required=True, help="the new zone to write")
    ap.add_argument("--report", help="the report to write [area_report.txt beside --out]")
    ap.add_argument("--tex", type=int, default=128, help="largest texture side in texels (a power of two, 16 to 512)")
    ap.add_argument("--spawn", nargs=3, type=float, metavar=("X", "Y", "Z"), help="put the start points here")
    ap.add_argument("--weld", type=float, default=WELD,
                    help="collision corners closer than this (units) become one; a larger value gives fewer "
                         "collision vertices [%(default)s]")
    ap.add_argument("--no-shade", action="store_true", help="no shading by facing in the vertex colors")
    ap.add_argument("--debug-materials", action="store_true",
                    help="a test build: every drawn material shows its number (listed in the report) in place of "
                         "its texture, so a screenshot tells which material a wrong patch is")
    ap.add_argument("--check", help="also write the list of spots that may look wrong (holes in the ground, dark "
                    "materials, turned triangles) with their positions to this file")
    ap.add_argument("--keep-fx", action="store_true",
                    help="keep the map's own placed effects (fires, smoke, moon), which stand at its own spots")
    ap.add_argument("--no-decal-fill", action="store_true",
                    help="never draw decals and stains, even where they are the only surface (lane lines)")
    ap.add_argument("--keep-down-floors", action="store_true",
                    help="leave floor triangles that face down with nothing under them as they are (they show the sky "
                         "from above); by default they are turned round to face up")
    ap.add_argument("--one-sided-turned", action="store_true",
                    help="draw triangles turned round to match their normals one way only (as before)")
    ap.add_argument("--skip-draw", default=SKIP_DRAW, help="materials (regular expression) not drawn [%(default)s]")
    ap.add_argument("--skip-collide", default=SKIP_COLLIDE,
                    help="materials (regular expression) that do not collide [%(default)s]")
    args = ap.parse_args()
    if args.tex not in (16, 32, 64, 128, 256, 512):
        sys.exit("--tex takes a power of two from 16 to 512")
    if os.path.abspath(args.out) == os.path.abspath(args.zone):
        sys.exit("--out must be another file: the source zone is only read")
    if not args.report:
        args.report = os.path.join(os.path.dirname(os.path.abspath(args.out)), "area_report.txt")
    args.report = os.path.abspath(args.report)
    rep = Report()
    rep(tools_version.stamp())
    check = [] if args.check else None
    with open(args.zone, "rb") as f:
        data = f.read()
    try:
        new = build(data, os.path.basename(args.zone), args.obj, rep, args.tex,
                    tuple(args.spawn) if args.spawn else None, not args.no_shade, args.skip_draw, args.skip_collide,
                    weld=args.weld, debug_materials=args.debug_materials, double_turned=not args.one_sided_turned, check=check,
                    open_floors=not args.keep_down_floors, fill_gaps=not args.no_decal_fill, clear_fx=not args.keep_fx,
                    top_view=os.path.join(os.path.dirname(os.path.abspath(args.check)), "top_view.png")
                    if args.check else None)
    except zw.BuildError as e:
        rep("FAILED: %s" % e)
        new = None
    with open(args.report, "w", encoding="utf-8") as f:
        f.write("\n".join(rep.lines) + "\n")
    if check:
        with open(args.check, "w", encoding="utf-8") as f:
            f.write("\n".join(check) + "\n")
        print("the check report is %s" % os.path.abspath(args.check))
    if new is None:
        sys.exit("FAILED; the report is %s" % args.report)
    with open(args.out, "wb") as f:
        f.write(new)
    if not args.debug_materials:
        write_edited(os.path.join(os.path.dirname(os.path.abspath(args.out)), "edited_scripts.txt"))
    print("wrote %s\nthe report is %s" % (os.path.abspath(args.out), args.report))


if __name__ == "__main__":
    main()
