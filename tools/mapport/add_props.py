"""add_props.py - put the props (static models) of the cut area into it as plain map geometry.

    py -3 add_props.py C:\\port\\town\\area.obj C:\\port\\props
    py -3 add_props.py C:\\port\\town\\area.obj C:\\port\\props --budget 150000

Reads area.obj and area_models.txt (cut_area.py crop wrote both into the same folder) and the prop models that
t6_export.py props wrote (<props>\\models\\<model>_lod<k>.obj, textures in <props>\\_images). Each prop is placed
where the map has it (origin, angles, scale) and written, with the area, to area_props.obj + .mtl beside area.obj.
build_area.py then builds that file like any area.

Collision (--collide): by default each solid prop (cars, tables, shelves, crates, fences: --box-only) collides as one
box round its lowest 96 units (box); open or thin ones (door frames, windows, lamps, signs, rocks, rebar: --no-box)
and small ones (cans, bottles) don't block at all, since a box round them is an invisible wall. The props' own triangles
are drawn only. Every prop triangle colliding (mesh) makes too many collision corners for the game: Town with props
that way started the player under the map. none: props don't collide.

The Vita can't draw every prop at full detail, so the props get a triangle budget: every model starts at its most
detailed level and, while the total is over the budget, the model that costs the most triangles moves to its next
level of detail. props_report.txt says which level each model got.

Grass, bushes, trees and glass are left out by default (--skip): their textures need see-through edges, which this
first build draws solid.

No game data is in this repository; these files come from your own copy of the game and stay on your PC.
"""
import argparse
import collections
import math
import os
import re
import sys

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import objmesh  # noqa: E402
import tools_version  # noqa: E402

SKIP = r"grass|foliage|bush|(^|_)trees?(_|\d|$)|leaves|leaf|ivy|vine|glass|(?<!no_)decal|_fx|fxanim|light_beam|" \
       r"lightbeam|godray|cloud"
BUDGET = 120000
COLLIDE = ("box", "mesh", "none")
NOCOLLIDE = "__nocollide"   # (build_area.py lets triangles of a material ending in this through without collision)
CLIP = "clip_props_box"     # (no texture: build_area.py doesn't draw it, only collides with it)
BOX_BAND = 96.0             # a prop's box covers its lowest 96 units, the height a player can walk into
BOX_MIN = 24.0              # props smaller than this on their longest side get no box
BOX_THICK = 4.0             # boxes are at least this thick
# only solid, box-shaped props get a box: a box round a door frame, window, rock pile, rebar or lamp blocks where the
# model is open or thin and leaves invisible walls the player gets stuck on (Town, 2026-12-15)
BOX_ONLY = r"veh_|vehicle|movingtrk|microbus|_bus|dumpster|table|desk|counter|bench|couch|sofa|chair|stool|booth|" \
           r"shel(f|ves)|cabinet|locker|crate|barrel|tank|trashcan|trash_bin|chest|washer|dry_machine|dryer|sink|" \
           r"fence|ball_return|work_bench|rack|pilaster|column"
NO_BOX = r"lamp|light|bulb|sconce|sign|poster|picture|frame|door|window|awning|vent|pipe|wire|rail|step|stair|" \
         r"debris|rubble|rock|brick_clump|rebar|trash_pile|gutter|clamp|pole"


def clean(name):
    """the file name t6_export.py gives a model"""
    base = os.path.basename(name.replace("*", "").replace("(", "").replace(")", "")).lstrip("~-$")
    return re.sub(r"[^\w\-.]", "_", base) or "x"


def axis(pitch, yaw, roll):
    """forward, left, up of the game's angles (degrees)"""
    p, y, r = (math.radians(a) for a in (pitch, yaw, roll))
    sp, cp, sy, cy, sr, cr = math.sin(p), math.cos(p), math.sin(y), math.cos(y), math.sin(r), math.cos(r)
    fwd = (cp * cy, cp * sy, -sp)
    right = (-sr * sp * cy + cr * sy, -sr * sp * sy - cr * cy, -sr * cp)
    up = (cr * sp * cy + sr * sy, cr * sp * sy - sr * cy, cr * cp)
    return np.array([fwd, [-c for c in right], up])


def read_placements(path):
    out = []
    with open(path, encoding="utf-8") as f:
        for ln in f:
            p = ln.split("#")[0].split()
            if len(p) >= 8:
                out.append((p[0], tuple(map(float, p[1:4])), tuple(map(float, p[4:7])), float(p[7])))
    return out


def prop_box(mpos, tri_v, origin, ax, sc, band=BOX_BAND):
    """the box (in the model's own axes) round a placed prop's lowest band units (its edges cut at that height, so a
    pole with corners only at its ends still counts) -> (lo, hi) or None if too small"""
    mpos = np.asarray(mpos, np.float64)
    world = np.asarray(origin)[None, :] + sc * (mpos @ ax)
    z = world[:, 2]
    zmin = z.min()
    zc = zmin + band
    pts = [mpos[z <= zc]]
    if len(tri_v):
        e = np.concatenate([tri_v[:, [0, 1]], tri_v[:, [1, 2]], tri_v[:, [2, 0]]])
        za, zb = z[e[:, 0]], z[e[:, 1]]
        cross = (za - zc) * (zb - zc) < 0
        t = ((zc - za[cross]) / (zb[cross] - za[cross]))[:, None]
        pts.append(mpos[e[cross, 0]] + t * (mpos[e[cross, 1]] - mpos[e[cross, 0]]))
    sel = np.concatenate(pts)
    lo, hi = sel.min(0), sel.max(0)
    wz = np.asarray(origin)[2] + sc * (sel @ ax)[:, 2]
    if (hi - lo).max() * sc < BOX_MIN or (wz.max() - zmin) < BOX_THICK:
        return None
    mid, half = (lo + hi) / 2, np.maximum((hi - lo) / 2, BOX_THICK / 2 / max(sc, 1e-6))
    return mid - half, mid + half


def box_triangles(lo, hi, origin, ax, sc):
    """8 corners (world), 6 normals (world) and 12 triangles (corner, normal) facing out, corners counter-clockwise
    seen from outside"""
    c = np.array([[(lo, hi)[k & 1][0], (lo, hi)[(k >> 1) & 1][1], (lo, hi)[(k >> 2) & 1][2]] for k in range(8)])
    w = np.asarray(origin)[None, :] + sc * (c @ ax)
    faces = [((0, 4, 6, 2), (-1, 0, 0)), ((1, 3, 7, 5), (1, 0, 0)), ((0, 1, 5, 4), (0, -1, 0)),
             ((2, 6, 7, 3), (0, 1, 0)), ((0, 2, 3, 1), (0, 0, -1)), ((4, 5, 7, 6), (0, 0, 1))]
    nrm, tv, tn = [], [], []
    for fi, (q, n) in enumerate(faces):
        nw = np.asarray(n, float) @ ax
        nrm.append(nw / max(np.linalg.norm(nw), 1e-9))
        for t in ((q[0], q[1], q[2]), (q[0], q[2], q[3])):
            if np.dot(np.cross(w[t[1]] - w[t[0]], w[t[2]] - w[t[0]]), nrm[-1]) < 0:
                t = (t[0], t[2], t[1])
            tv.append(t)
            tn.append((fi, fi, fi))
    return w, np.array(nrm), np.array(tv, np.int64), np.array(tn, np.int64)


def is_stand_in(meshes):
    """True for the game's stand-in for a model it holds no geometry for: one level of detail, one box of at most
    12 triangles, every material global_black (seen in TranZit as black boxes floating at windows and edges)"""
    if len(meshes) != 1:
        return False
    m = meshes[0]
    used = {m.materials[i] for i in set(m.tri_m.tolist())} if m.ntris else set()
    return m.ntris <= 12 and bool(used) and all("global_black" in u.lower() for u in used)


def model_lods(props_dir, name):
    """[(lod number, path)] of a model's exported levels of detail"""
    mdir = os.path.join(props_dir, "models")
    stem = clean(name)
    out = []
    k = 0
    while os.path.isfile(os.path.join(mdir, "%s_lod%d.obj" % (stem, k))):
        out.append((k, os.path.join(mdir, "%s_lod%d.obj" % (stem, k))))
        k += 1
    return out


def choose_lods(costs, counts, budget):
    """costs: model -> [triangles of each level]; counts: model -> placements. Returns (model -> level, total)"""
    pick = {m: 0 for m in costs}

    def total():
        return sum(counts[m] * costs[m][pick[m]] for m in costs)
    t = total()
    while t > budget:
        can = [m for m in costs if pick[m] + 1 < len(costs[m]) and costs[m][pick[m] + 1] < costs[m][pick[m]]]
        if not can:
            break
        m = max(can, key=lambda x: counts[x] * costs[x][pick[x]])
        t -= counts[m] * (costs[m][pick[m]] - costs[m][pick[m] + 1])
        pick[m] += 1
    return pick, t


def boxed(name, box_only=BOX_ONLY, no_box=NO_BOX):
    """True if a prop of this model gets a collision box (--collide box)"""
    if no_box and re.search(no_box, name, re.I):
        return False
    return not box_only or bool(re.search(box_only, name, re.I))


def add_props(area_obj, props_dir, out=None, models_txt=None, budget=BUDGET, skip=SKIP, log=print, collide="box",
              box_only=BOX_ONLY, no_box=NO_BOX):
    folder = os.path.dirname(os.path.abspath(area_obj))
    models_txt = models_txt or os.path.join(folder, "area_models.txt")
    out = out or os.path.join(folder, "area_props.obj")
    rep = ["add_props.py report", tools_version.stamp(), "area %s, props from %s" % (area_obj, props_dir)]
    area = objmesh.read_obj(area_obj)
    places = read_placements(models_txt)
    counts = collections.Counter(p[0] for p in places)
    skip_re = re.compile(skip, re.I) if skip else None
    skipped, missing, stand_ins, costs, meshes = [], [], [], {}, {}
    for name in counts:
        if skip_re and skip_re.search(name):
            skipped.append(name)
            continue
        lods = model_lods(props_dir, name)
        if not lods:
            missing.append(name)
            continue
        ms = [objmesh.read_obj(p) for _k, p in lods]
        if is_stand_in(ms):
            stand_ins.append(name)
            continue
        meshes[name] = ms
        costs[name] = [m.ntris for m in meshes[name]]
    pick, total = choose_lods(costs, counts, budget)
    # the combined mesh: the area first, then each placement
    names = list(area.materials)
    index = {n: i for i, n in enumerate(names)}
    mtl = dict(area.mtl)
    for n, e in mtl.items():
        e = dict(e)
        for k, v in list(e.items()):
            if k.startswith("map_") or k == "bump":
                e[k] = objmesh.resolve_path(area.mtl_dir, v) or v
        mtl[n] = e
    pos, uv, nrm = [area.pos], [area.uv], [area.nrm]
    tv, tt, tn, tm = [area.tri_v], [area.tri_t], [area.tri_n], [area.tri_m]
    npos, nuv, nnrm = len(area.pos), len(area.uv), len(area.nrm)
    no_tex = set()
    placed, boxes, unboxed = collections.Counter(), collections.Counter(), collections.Counter()
    for name, o, ang, sc in places:
        if name not in meshes:
            continue
        m = meshes[name][pick[name]]
        if not m.ntris:
            continue
        ax = axis(*ang)
        pos.append(np.asarray(o)[None, :] + sc * (m.pos @ ax))
        uv.append(m.uv)
        nrm.append(m.nrm @ ax if len(m.nrm) else m.nrm)
        tv.append(m.tri_v + npos)
        tt.append(np.where(m.tri_t >= 0, m.tri_t + nuv, -1))
        tn.append(np.where(m.tri_n >= 0, m.tri_n + nnrm, -1))
        remap = np.zeros(len(m.materials), np.int32)
        for i, mn0 in enumerate(m.materials):
            mn = mn0 if collide == "mesh" else mn0 + NOCOLLIDE
            if mn not in index:
                index[mn] = len(names)
                names.append(mn)
                e = dict(m.mtl.get(mn0, {}))
                for k, v in list(e.items()):
                    if k.startswith("map_") or k == "bump":
                        e[k] = objmesh.resolve_path(props_dir, v) or v
                        if k == "map_kd" and not os.path.isfile(e[k]):
                            no_tex.add(mn)
                if "map_kd" not in e:
                    no_tex.add(mn)
                mtl[mn] = e
            remap[i] = index[mn]
        tm.append(remap[m.tri_m])
        npos += len(m.pos)
        nuv += len(m.uv)
        nnrm += len(m.nrm)
        placed[name] += 1
        if collide == "box" and len(m.pos) and not boxed(name, box_only, no_box):
            unboxed[name] += 1
        elif collide == "box" and len(m.pos):
            b = prop_box(m.pos, m.tri_v, o, ax, sc)
            if b is None:
                continue
            if CLIP not in index:
                index[CLIP] = len(names)
                names.append(CLIP)
                mtl[CLIP] = {}
            w, bn, btv, btn = box_triangles(b[0], b[1], o, ax, sc)
            pos.append(w), uv.append(np.zeros((1, 2))), nrm.append(bn)
            tv.append(btv + npos), tt.append(np.full_like(btv, nuv)), tn.append(btn + nnrm)
            tm.append(np.full(len(btv), index[CLIP], np.int32))
            npos, nuv, nnrm = npos + 8, nuv + 1, nnrm + 6
            boxes[name] += 1
    mesh = objmesh.Mesh()
    mesh.pos, mesh.uv, mesh.nrm = np.concatenate(pos), np.concatenate(uv).reshape(-1, 2), \
        np.concatenate(nrm).reshape(-1, 3)
    mesh.tri_v, mesh.tri_t, mesh.tri_n = np.concatenate(tv), np.concatenate(tt), np.concatenate(tn)
    mesh.tri_m = np.concatenate(tm)
    mesh.materials, mesh.mtl, mesh.mtl_dir = names, mtl, folder
    objmesh.write_obj(mesh, out, "area.obj with its props, by add_props.py")
    prop_tris = mesh.ntris - area.ntris - 12 * sum(boxes.values())
    rep += ["placements %d of %d models; %d placed" % (len(places), len(counts), sum(placed.values())),
            "triangles: area %d + props %d = %d (budget for props %d)" % (area.ntris, prop_tris,
                                                                          area.ntris + prop_tris, budget),
            {"box": "collision: %d models collide as a box round their lowest %d units (%d boxes, %d corners); "
                    "%d placements too small for one, %d with an open or thin shape; the props' own triangles are only drawn" % (
                        len(boxes), BOX_BAND, sum(boxes.values()), 8 * sum(boxes.values()),
                        sum(placed.values()) - sum(boxes.values()) - sum(unboxed.values()), sum(unboxed.values())),
             "mesh": "collision: WARNING every prop triangle collides (--collide mesh); with many props the game "
                     "can start you under the map",
             "none": "collision: props don't collide (--collide none)"}[collide]]
    if collide == "box":
        rep.append("collide as a box: %s" % ", ".join(sorted(boxes)))
        rep.append("no box, walk-through (open or thin shapes; --box-only / --no-box): %s" % ", ".join(sorted(unboxed)))
    if total > budget:
        rep.append("WARNING: even the least detailed levels are over the budget")
    rep.append("models (placements, level used of those exported, triangles each, triangles in all):")
    for name in sorted(costs, key=lambda x: -counts[x] * costs[x][pick[x]]):
        rep.append("  %-48s x%-4d LOD %d of %d  %6d  %8d" % (name[:48], counts[name], pick[name], len(costs[name]),
                                                              costs[name][pick[name]],
                                                              counts[name] * costs[name][pick[name]]))
    if skipped:
        rep.append("left out by --skip (%d models, %d placements): %s" % (
            len(skipped), sum(counts[s] for s in skipped), ", ".join(sorted(skipped))))
    if stand_ins:
        rep.append("left out as the game's stand-in box (%d models, %d placements; one black box of 12 triangles, "
                   "not the real model): %s" % (len(stand_ins), sum(counts[s] for s in stand_ins),
                                                ", ".join(sorted(stand_ins))))
    if missing:
        rep.append("not exported (%d models, %d placements): %s" % (
            len(missing), sum(counts[s] for s in missing), ", ".join(sorted(missing))))
    if no_tex:
        rep.append("materials without a texture file yet (run t6_textures.py on props_images.txt): %s" % (
            ", ".join(sorted(no_tex))))
    rep.append("wrote %s" % out)
    with open(os.path.join(folder, "props_report.txt"), "w", encoding="utf-8") as f:
        f.write("\n".join(rep) + "\n")
    for ln in rep:
        log(ln)
    log("the report is %s" % os.path.join(folder, "props_report.txt"))
    return dict(out=out, tris=mesh.ntris, prop_tris=prop_tris, pick=pick, placed=placed, skipped=skipped,
                stand_ins=stand_ins,
                missing=missing, no_tex=no_tex, boxes=boxes)


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("area", help="area.obj from cut_area.py crop (area_models.txt must be beside it)")
    ap.add_argument("props", help="the folder t6_export.py props wrote")
    ap.add_argument("--out", help="the combined OBJ [area_props.obj beside area.obj]")
    ap.add_argument("--models", help="the placements [area_models.txt beside area.obj]")
    ap.add_argument("--budget", type=int, default=BUDGET, help="triangles for all props together [%(default)s]")
    ap.add_argument("--skip", default=SKIP, help="models left out (regular expression; '' keeps all) [%(default)s]")
    ap.add_argument("--box-only", default=BOX_ONLY, help="models that get a box (regular expression; '' gives every "
                    "model one) [%(default)s]")
    ap.add_argument("--no-box", default=NO_BOX, help="models that never get a box, even if --box-only matches "
                    "[%(default)s]")
    ap.add_argument("--collide", choices=COLLIDE, default="box",
                    help="how props collide: a box round each one's lowest %d units, every triangle, or not at all "
                         "[%%(default)s]" % BOX_BAND)
    a = ap.parse_args(argv)
    add_props(a.area, a.props, a.out, a.models, a.budget, a.skip, collide=a.collide, box_only=a.box_only, no_box=a.no_box)
    return 0


if __name__ == "__main__":
    sys.exit(main())
