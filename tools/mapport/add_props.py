"""add_props.py - put the props (static models) of the cut area into it as plain map geometry.

    py -3 add_props.py C:\\port\\town\\area.obj C:\\port\\props
    py -3 add_props.py C:\\port\\town\\area.obj C:\\port\\props --budget 150000

Reads area.obj and area_models.txt (cut_area.py crop wrote both into the same folder) and the prop models that
t6_export.py props wrote (<props>\\models\\<model>_lod<k>.obj, textures in <props>\\_images). Each prop is placed
where the map has it (origin, angles, scale) and written, with the area, to area_props.obj + .mtl beside area.obj.
build_area.py then builds that file like any area: the props are drawn and collide like the rest of the map.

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

SKIP = r"grass|foliage|bush|tree|leaves|leaf|ivy|vine|glass|decal|_fx|fxanim|light_beam|lightbeam|godray|cloud"
BUDGET = 120000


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


def add_props(area_obj, props_dir, out=None, models_txt=None, budget=BUDGET, skip=SKIP, log=print):
    folder = os.path.dirname(os.path.abspath(area_obj))
    models_txt = models_txt or os.path.join(folder, "area_models.txt")
    out = out or os.path.join(folder, "area_props.obj")
    rep = ["add_props.py report", "area %s, props from %s" % (area_obj, props_dir)]
    area = objmesh.read_obj(area_obj)
    places = read_placements(models_txt)
    counts = collections.Counter(p[0] for p in places)
    skip_re = re.compile(skip, re.I) if skip else None
    skipped, missing, costs, meshes = [], [], {}, {}
    for name in counts:
        if skip_re and skip_re.search(name):
            skipped.append(name)
            continue
        lods = model_lods(props_dir, name)
        if not lods:
            missing.append(name)
            continue
        meshes[name] = [objmesh.read_obj(p) for _k, p in lods]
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
    placed = collections.Counter()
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
        for i, mn in enumerate(m.materials):
            if mn not in index:
                index[mn] = len(names)
                names.append(mn)
                e = dict(m.mtl.get(mn, {}))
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
    mesh = objmesh.Mesh()
    mesh.pos, mesh.uv, mesh.nrm = np.concatenate(pos), np.concatenate(uv).reshape(-1, 2), \
        np.concatenate(nrm).reshape(-1, 3)
    mesh.tri_v, mesh.tri_t, mesh.tri_n = np.concatenate(tv), np.concatenate(tt), np.concatenate(tn)
    mesh.tri_m = np.concatenate(tm)
    mesh.materials, mesh.mtl, mesh.mtl_dir = names, mtl, folder
    objmesh.write_obj(mesh, out, "area.obj with its props, by add_props.py")
    prop_tris = mesh.ntris - area.ntris
    rep += ["placements %d of %d models; %d placed" % (len(places), len(counts), sum(placed.values())),
            "triangles: area %d + props %d = %d (budget for props %d)" % (area.ntris, prop_tris, mesh.ntris, budget)]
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
                missing=missing, no_tex=no_tex)


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("area", help="area.obj from cut_area.py crop (area_models.txt must be beside it)")
    ap.add_argument("props", help="the folder t6_export.py props wrote")
    ap.add_argument("--out", help="the combined OBJ [area_props.obj beside area.obj]")
    ap.add_argument("--models", help="the placements [area_models.txt beside area.obj]")
    ap.add_argument("--budget", type=int, default=BUDGET, help="triangles for all props together [%(default)s]")
    ap.add_argument("--skip", default=SKIP, help="models left out (regular expression; '' keeps all) [%(default)s]")
    a = ap.parse_args(argv)
    add_props(a.area, a.props, a.out, a.models, a.budget, a.skip)
    return 0


if __name__ == "__main__":
    sys.exit(main())
