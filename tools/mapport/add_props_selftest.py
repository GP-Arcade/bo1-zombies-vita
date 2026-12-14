"""add_props_selftest.py - checks add_props.py on a made-up area and made-up props (no game data)."""
import os
import sys
import tempfile

import re

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import add_props  # noqa: E402
import objmesh  # noqa: E402

FAILS = []


def check(what, ok):
    print("%-5s %s" % ("ok" if ok else "FAIL", what))
    if not ok:
        FAILS.append(what)


def write(path, text):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w") as f:
        f.write(text)


def main():
    d = tempfile.mkdtemp(prefix="addprops_")
    town, props = os.path.join(d, "town"), os.path.join(d, "props")
    write(os.path.join(town, "_images", "ground_c.png"), "x")
    write(os.path.join(town, "area.mtl"), "newmtl ground\nmap_Kd _images/ground_c.png\n")
    write(os.path.join(town, "area.obj"), "mtllib area.mtl\nv 0 0 0\nv 1000 0 0\nv 1000 1000 0\nv 0 1000 0\n"
          "vt 0 0\nvt 1 0\nvt 1 1\nvt 0 1\nvn 0 0 1\nusemtl ground\nf 1/1/1 2/2/1 3/3/1\nf 1/1/1 3/3/1 4/4/1\n")
    write(os.path.join(town, "area_models.txt"), "# model origin angles scale\n"
          "p6_barrel 100 200 0 0 90 0 2\np6_barrel 300 300 0 0 0 0 1\np6_grass_wild 10 10 0 0 0 0 1\n"
          "p6_crate 500 500 0 0 0 0 1\np6_gone 0 0 0 0 0 0 1\n")
    # barrel: LOD 0 a 4-triangle box side strip, LOD 1 a single triangle
    v = "v 0 0 0\nv 10 0 0\nv 10 0 20\nv 0 0 20\nv 0 5 0\nv 0 5 20\nvt 0 0\nvn 0 -1 0\n"
    write(os.path.join(props, "models", "p6_barrel_lod0.obj"), "mtllib p6_barrel.mtl\n" + v +
          "usemtl barrel_mtl\nf 1/1/1 2/1/1 3/1/1\nf 1/1/1 3/1/1 4/1/1\nf 1/1/1 4/1/1 6/1/1\nf 1/1/1 6/1/1 5/1/1\n")
    write(os.path.join(props, "models", "p6_barrel_lod1.obj"), "mtllib p6_barrel.mtl\n" + v +
          "usemtl barrel_mtl\nf 1/1/1 2/1/1 3/1/1\n")
    write(os.path.join(props, "models", "p6_barrel.mtl"), "newmtl barrel_mtl\nmap_Kd _images/barrel_c.png\n")
    write(os.path.join(props, "_images", "barrel_c.png"), "x")
    write(os.path.join(props, "models", "p6_crate_lod0.obj"), "mtllib p6_crate.mtl\n" + v +
          "usemtl ground\nusemtl crate_mtl\nf 1/1/1 2/1/1 3/1/1\n")
    write(os.path.join(props, "models", "p6_crate.mtl"), "newmtl crate_mtl\nmap_Kd _images/crate_c.png\n")
    write(os.path.join(props, "models", "p6_grass_wild_lod0.obj"), v + "f 1 2 3\n")

    r = add_props.add_props(os.path.join(town, "area.obj"), props, budget=100, log=lambda s: None, collide="mesh")
    m = objmesh.read_obj(r["out"])
    check("full detail fits a big budget: 2 barrels x 4 + crate 1 + area 2 = 11 triangles", m.ntris == 11)
    check("grass left out, the missing model noted", r["skipped"] == ["p6_grass_wild"] and r["missing"] == ["p6_gone"])
    check("the crate's texture is missing and reported", r["no_tex"] == {"prop_p6_crate__crate_mtl"})
    rep = open(os.path.join(town, "props_report.txt")).read()
    check("report written beside area.obj", "triangles: area 2 + props 9 = 11" in rep)
    # the first barrel: yaw 90, scale 2, at 100 200 0: model (10, 0, 0) -> forward = +y, so (100, 220, 0)
    check("placement: yaw 90 and scale 2 move model x onto world +y",
          any(np.allclose(p, (100, 220, 0)) for p in m.pos) and any(np.allclose(p, (100, 200, 40)) for p in m.pos))
    check("placement: model y (left) goes to world -x under yaw 90", any(np.allclose(p, (90, 200, 0)) for p in m.pos))
    check("second barrel unrotated at 300 300", any(np.allclose(p, (310, 300, 20)) for p in m.pos))
    check("normals turned with the prop", any(np.allclose(n, (1, 0, 0), atol=1e-4) for n in m.nrm))
    check("materials: area's and model-scoped props' own", sorted(m.materials) ==
          ["ground", "prop_p6_barrel__barrel_mtl", "prop_p6_crate__crate_mtl"])
    mtl = open(os.path.join(town, "area_props.mtl")).read()
    check("mtl: prop texture path found in the props folder", os.path.join(props, "_images", "barrel_c.png") in mtl)
    check("mtl: area texture kept", os.path.join(town, "_images", "ground_c.png") in mtl)
    # triangles keep facing the same way after the rotation (a rotation, not a mirror)
    fn, _ = objmesh.face_normals(m)
    check("a rotated prop still faces the way its normals point (world +x for the first barrel)",
          np.allclose(fn[2], (1, 0, 0), atol=1e-6) and np.allclose(m.nrm[m.tri_n[2, 0]], (1, 0, 0), atol=1e-4))

    # collision boxes (the default): only the first barrel (scale 2, 40 units long) is big enough for one
    r = add_props.add_props(os.path.join(town, "area.obj"), props, budget=100, log=lambda s: None)
    m = objmesh.read_obj(r["out"])
    check("box: one box, 12 more triangles", sum(r["boxes"].values()) == 1 and m.ntris == 23)
    check("box: the props' own materials don't collide, the box material has no texture",
          sorted(m.materials) == ["clip_props_box", "ground", "prop_p6_barrel__barrel_mtl__nocollide",
                                 "prop_p6_crate__crate_mtl__nocollide"]
          and not m.mtl.get("clip_props_box"))
    bi = m.materials.index("clip_props_box")
    bt_ = m.tri_v[m.tri_m == bi]
    bp = m.pos[np.unique(bt_)]
    check("box: corners where the first barrel is (90..100, 200..220, 0..40)",
          np.allclose(bp.min(0), (90, 200, 0)) and np.allclose(bp.max(0), (100, 220, 40)))
    fn, _ = objmesh.face_normals(m)
    cen = m.pos[bt_].mean(1)
    check("box: every face points out, and its normals agree",
          ((fn[m.tri_m == bi] * (cen - bp.mean(0))).sum(1) > 0).all() and
          ((m.nrm[m.tri_n[m.tri_m == bi]].sum(1) * fn[m.tri_m == bi]).sum(1) > 0).all())
    check("box: report says so", "1 boxes" in open(os.path.join(town, "props_report.txt")).read())
    r = add_props.add_props(os.path.join(town, "area.obj"), props, budget=100, log=lambda s: None, collide="none")
    m = objmesh.read_obj(r["out"])
    check("none: no box, props don't collide", m.ntris == 11 and "clip_props_box" not in m.materials and
          "prop_p6_barrel__barrel_mtl__nocollide" in m.materials)
    sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "builder"))
    import build_area
    check("build_area.py lets __nocollide materials through without collision",
          re.search(build_area.SKIP_COLLIDE, "barrel_mtl__nocollide") and
          not re.search(build_area.SKIP_COLLIDE, "clip_props_box") and not re.search(build_area.SKIP_COLLIDE, "ground"))
    # a lamp post: a 4-unit pole 300 high with a 100-unit arm at the top -> the box is the pole's lowest 96 units
    post = np.array([[0, 0, 0], [4, 4, 0], [0, 0, 300], [4, 4, 300], [100, 0, 290], [100, 4, 300]], float)
    ptv = np.array([[0, 1, 3], [0, 3, 2], [2, 3, 5], [2, 5, 4]])
    b = add_props.prop_box(post, ptv, (0, 0, 0), add_props.axis(0, 0, 0), 1.0)
    check("box: a lamp post blocks with its pole, not its arm", b is not None and b[1][0] <= 4 and b[1][2] <= 96 + 1e-6)
    check("box: a small prop gets none", add_props.prop_box(post / 20, ptv, (0, 0, 0), add_props.axis(0, 0, 0), 1.0)
          is None)
    for name, out in (("p_glo_street_light01", False), ("p6_door_metal_no_decal_1", False), ("p6_tree_pine", True),
                      ("foliage_tree_oak", True), ("p6_decal_dirt", True), ("p6_grass_wild", True)):
        check("--skip: %s %s" % (name, "left out" if out else "kept"),
              bool(re.search(add_props.SKIP, name, re.I)) == out)

    r = add_props.add_props(os.path.join(town, "area.obj"), props, budget=4, log=lambda s: None)
    check("a small budget moves the barrels to LOD 1 (2 x 1 + crate 1 = 3)", r["pick"]["p6_barrel"] == 1 and
          r["prop_tris"] == 3)
    r = add_props.add_props(os.path.join(town, "area.obj"), props, budget=1, log=lambda s: None)
    check("over budget at the lowest levels: warned", "WARNING" in open(os.path.join(town, "props_report.txt")).read())
    # Different OBJ/MTL files may reuse the same material name for different textures.
    # The merged OBJ must keep the area's material and both props' materials separate.
    scene, models = os.path.join(d, "material_scene"), os.path.join(d, "material_props")
    write(os.path.join(scene, "_images", "area.png"), "x")
    write(os.path.join(scene, "area.mtl"), "newmtl metal\nmap_Kd _images/area.png\n")
    write(os.path.join(scene, "area.obj"), "mtllib area.mtl\nv 0 0 0\nv 10 0 0\nv 0 10 0\n"
          "vt 0 0\nvt 1 0\nvt 0 1\nvn 0 0 1\nusemtl metal\nf 1/1/1 2/2/1 3/3/1\n")
    write(os.path.join(scene, "area_models.txt"),
          "model_a 100 0 0 0 0 0 1\nmodel_b 200 0 0 0 0 0 1\n")
    for model, tex in (("model_a", "a.png"), ("model_b", "b.png")):
        write(os.path.join(models, "models", model + "_lod0.obj"),
              "mtllib " + model + ".mtl\nv 0 0 0\nv 10 0 0\nv 0 10 0\n"
              "vt 0 0\nvt 1 0\nvt 0 1\nvn 0 0 1\nusemtl metal\nf 1/1/1 2/2/1 3/3/1\n")
        write(os.path.join(models, "models", model + ".mtl"),
              "newmtl metal\nmap_Kd _images/" + tex + "\n")
        write(os.path.join(models, "_images", tex), "x")
    merged = add_props.add_props(os.path.join(scene, "area.obj"), models, budget=100,
                                 log=lambda s: None, collide="mesh")
    mm = objmesh.read_obj(merged["out"])
    mats = {name: mm.mtl[name].get("map_kd") for name in mm.materials}
    check("same-named prop materials are namespaced by model",
          "prop_model_a__metal" in mats and "prop_model_b__metal" in mats)
    check("same-named area material is not overwritten",
          mats.get("metal") == os.path.join(scene, "_images", "area.png"))
    check("each prop keeps its own same-named material texture",
          mats.get("prop_model_a__metal") == os.path.join(models, "_images", "a.png") and
          mats.get("prop_model_b__metal") == os.path.join(models, "_images", "b.png"))
    check("the two prop triangles point at different merged material slots",
          len(set(mm.tri_m[1:].tolist())) == 2 and mm.tri_m[1] != mm.tri_m[2])

    for c in ((0, 0, 0), (0, 90, 0), (30, 45, 10), (-20, 200, 75)):
        ax = add_props.axis(*c)
        check("axis %s is a rotation" % (c,), np.allclose(ax @ ax.T, np.eye(3)) and np.isclose(np.linalg.det(ax), 1))
    # round trip with t6_export's angles_from_axis
    import t6_export
    ax = add_props.axis(30, 45, 10)
    back = t6_export.angles_from_axis(list(ax.reshape(-1)))
    check("angles round trip with t6_export", np.allclose(back, (30, 45, 10), atol=1e-3))
    print()
    print("%d checks failed" % len(FAILS) if FAILS else "all checks passed")
    return 1 if FAILS else 0


if __name__ == "__main__":
    sys.exit(main())
