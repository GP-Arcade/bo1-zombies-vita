"""Finds spots in a built area that are likely to look wrong in the game, so a screenshot can be matched to a line.

build_area.py --check FILE writes the list (check_report.txt in the Town tools). It looks at the area's own
triangles, not at the game, so every spot is a suspect, not a verdict:

  hole    a small patch of ground with no drawn floor while the ground all round it has one (shows sky or fog)
  dark    a cluster of triangles whose texture is nearly black, or whose material is named black
  turned  a cluster of triangles whose corner order disagreed with their normals (now drawn both ways round)
  down    a cluster of floor triangles that face down but are seen from above (nothing under them, or room for a
          player on them), so from above they showed the sky (build_area.py now draws them both ways round)

Decals and stains with no drawn surface right behind them (a lane line over a gap the map left in a road) are drawn
by build_area.py (decal_gaps); the totals line counts them.

A hole's line also names the materials that are not drawn but lie over it (a decal or a stain may be the only floor
there), so a fix can be told from the report.

Each spot has a number (S1, S2, ...), its kind, its middle (x y z, in the game's units) and what is there. Material
numbers (#N) are the ones the material numbers test build shows on screen, so both builds point at the same names.
"""
import collections
import os
import re

import numpy as np

HOLE_CELL = 16.0      # the ground is checked in squares this wide
HOLE_STEP = 6.0       # floor triangles are sampled at most this far apart
HOLE_MAX = 64         # a gap of more squares than this is open ground (a yard, a street end), not a hole
UP = 0.7              # a triangle facing up (or down) at least this much is floor
SPOT = 256.0          # spots are gathered in boxes this wide (and this tall)
DARK = 0.08           # a texture this dark on average (0 black, 1 white) counts as black
PER_KIND = 8          # spots listed of each kind
BELOW = 12.0          # geometry this far under a point counts as "something under it"
COVER = 4.0           # a floor facing up this close to a down-facing one already covers it
FINE = 4.0            # ...looked for in squares this wide
LOOK = 8.0            # what is over and under a floor is looked for in squares this wide
SELF = 10.0           # points this little higher may be the triangle itself (a slope across a square)
HEADROOM = 60.0       # this much room over a floor and a player can stand on it, so it is seen from above...
SHALLOW = 48.0        # ...when it lies on something at most this far under it (a ceiling has a room under it)
ZOFF, ZSPAN = 50000.0, 100000.0   # (heights packed with their square into one sortable number)


def material_numbers(mesh, draw_m, counts):
    """the numbers the material numbers test build gives: drawn materials, most triangles first"""
    nums = {}
    for mi, _ in sorted(enumerate(mesh.materials), key=lambda t: -counts[t[0]]):
        if counts[mi] and draw_m[mi]:
            nums[mi] = len(nums) + 1
    return nums


def texture_path(mesh, name):
    import objmesh
    entry = mesh.mtl.get(name, {})
    for key in ("map_kd", "map_ka"):
        if key in entry:
            return objmesh.resolve_path(mesh.mtl_dir, entry[key])
    return None


def brightness(path):
    """average brightness of a texture (0 to 1) where it is not see-through, or None when it can't be read"""
    try:
        from PIL import Image
        im = Image.open(path).convert("RGBA")
        im.thumbnail((32, 32))
        a = np.asarray(im, np.float64) / 255.0
    except Exception:  # (a missing or unreadable picture: no verdict)
        return None
    keep = a[..., 3] >= 0.5
    if not keep.any():
        return None
    rgb = a[..., :3][keep]
    return float((rgb * (0.299, 0.587, 0.114)).sum(1).mean())


def gather(points, weights, extra=None):
    """points (n, 3) -> spots [(weight, middle xyz, indexes)], heaviest first, gathered in SPOT boxes"""
    if not len(points):
        return []
    cell = np.floor(points / SPOT).astype(np.int64)
    key = (cell[:, 0] * 100003 + cell[:, 1]) * 1009 + cell[:, 2]
    order = np.argsort(key, kind="stable")
    key = key[order]
    cuts = np.nonzero(np.diff(key))[0] + 1
    spots = []
    for idx in np.split(order, cuts):
        w = weights[idx]
        mid = (points[idx] * w[:, None]).sum(0) / max(w.sum(), 1e-9)
        spots.append((float(w.sum()), mid, idx))
    spots.sort(key=lambda s: -s[0])
    return spots


def sample(tri, step=HOLE_STEP, interior=False):
    """points over triangles (n, 3, 3) at most step apart -> yields (points (m, 3), triangle row of each point);
    interior: only points strictly inside (none on an edge), for a triangle with no point inside its middle one"""
    if not len(tri):
        return
    a, b, c = tri[:, 0], tri[:, 1], tri[:, 2]
    longest = np.maximum(np.maximum(np.linalg.norm(b - a, axis=1), np.linalg.norm(c - b, axis=1)),
                         np.linalg.norm(a - c, axis=1))
    n = np.clip(np.ceil(longest / step).astype(np.int64), 1, 400)
    for k in np.unique(n):
        rows = np.nonzero(n == k)[0]
        i, j = np.meshgrid(np.arange(k + 1), np.arange(k + 1), indexing="ij")
        m = ((i + j) < k) & (i > 0) & (j > 0) if interior else (i + j) <= k
        u, v = (i[m] / k), (j[m] / k)
        if not len(u):
            u, v = np.array([1 / 3.0]), np.array([1 / 3.0])
        for part in np.array_split(rows, max(1, len(rows) * len(u) // 2000000 + 1)):
            pts = (a[part][:, None, :] * (1 - u - v)[None, :, None] + b[part][:, None, :] * u[None, :, None]
                   + c[part][:, None, :] * v[None, :, None]).reshape(-1, 3)
            yield pts, np.repeat(part, len(u))


def open_down(pos, tv, fz, drawn, both=False):
    """drawn floor triangles that face down (by corner order fz, the unit face normal's z) but are seen from above:
    nothing drawn under them, or lying on something (SHALLOW) with room for a player standing on them (HEADROOM), and
    no floor facing up right on them
    (then they showed the sky from above) -> bool per triangle; both=True -> (that, only those with nothing under)"""
    out = np.zeros(len(tv), bool)
    nothing = np.zeros(len(tv), bool)
    cand = np.nonzero(drawn & (fz <= -UP))[0]
    if not len(cand):
        return (out, nothing) if both else out
    dsel = np.nonzero(drawn)[0]
    tri = pos[tv[dsel]]
    lo = tri[:, :, :2].reshape(-1, 2).min(0) - HOLE_CELL
    hi = tri[:, :, :2].reshape(-1, 2).max(0) + HOLE_CELL
    fw, fh = (np.ceil((hi - lo) / LOOK).astype(np.int64) + 1)
    # every drawn point, sorted by (square, height), so the next point above or below a spot is one search away
    comp = []
    for pts, _rows in sample(tri):
        g = np.floor((pts[:, :2] - lo) / LOOK).astype(np.int64)
        comp.append((g[:, 0] * fh + g[:, 1]) * ZSPAN + (pts[:, 2] + ZOFF))
    comp = np.sort(np.concatenate(comp))
    # floors facing up, on a finer grid and from inside them only (their edges touch their neighbours' squares)
    cw, ch = (np.ceil((hi - lo) / FINE).astype(np.int64) + 1)
    zup = np.full((cw, ch), np.inf)      # lowest point of a floor facing up in each fine square
    up = dsel[fz[dsel] >= UP]
    for pts, _rows in sample(pos[tv[up]], interior=True):
        g = np.floor((pts[:, :2] - lo) / FINE).astype(np.int64)
        np.minimum.at(zup, (g[:, 0], g[:, 1]), pts[:, 2])
    opened = np.zeros(len(cand))
    room = np.zeros(len(cand))
    total = np.zeros(len(cand))
    covered = np.zeros(len(cand))
    for pts, rows in sample(pos[tv[cand]], interior=True):
        g = np.floor((pts[:, :2] - lo) / LOOK).astype(np.int64)
        f = np.floor((pts[:, :2] - lo) / FINE).astype(np.int64)
        z = pts[:, 2]
        base = (g[:, 0] * fh + g[:, 1]) * ZSPAN
        # the nearest drawn point under (more than BELOW lower) and over (more than SELF higher) in the square
        i = np.searchsorted(comp, base + z + ZOFF - BELOW, "right") - 1
        ii = np.maximum(i, 0)
        below = (i >= 0) & (comp[ii] >= base)
        drop = np.where(below, z - (comp[ii] - base - ZOFF), np.inf)
        j = np.searchsorted(comp, base + z + ZOFF + SELF, "right")
        jj = np.minimum(j, len(comp) - 1)
        over = np.where((j < len(comp)) & (comp[jj] < base + ZSPAN), comp[jj] - base - ZOFF - z, np.inf)
        np.add.at(total, rows, 1)
        np.add.at(opened, rows, ~below)
        np.add.at(room, rows, (over >= HEADROOM) & (drop <= SHALLOW))
        np.add.at(covered, rows, np.abs(zup[f[:, 0], f[:, 1]] - z) <= COVER)
    free = covered < 0.5 * total
    nothing[cand] = (opened >= 0.6 * total) & free
    out[cand] = nothing[cand] | ((room >= 0.5 * total) & free)
    return (out, nothing) if both else out


GAP_CELL = 4.0        # a decal is looked under in squares this wide...
GAP_DEPTH = 4.0       # ...for a drawn surface at most this far behind or in front of it
GAP_SHARE = 0.5       # a decal with no drawn surface under this share of it is the only surface there
FILL = r"decal|_dec$|_dec_|stain(?!less)"   # materials not drawn that may be the only surface somewhere


def decal_gaps(pos, tv, fn, good, drawn, cand):
    """decal and stain triangles (cand) with no drawn surface right behind them: the map left a gap in the floor or
    wall under them (a lane line, a stain), so without them the gap shows the sky -> bool per triangle.
    fn: unit face normals (as drawn); a surface counts if it faces the same way (its main axis) within GAP_DEPTH"""
    out = np.zeros(len(tv), bool)
    cand = np.nonzero(cand & good)[0]
    if not len(cand):
        return out
    axis_all = np.argmax(np.abs(fn), 1)
    dsel = np.nonzero(drawn & good)[0]
    for ax in range(3):
        cs = cand[axis_all[cand] == ax]
        if not len(cs):
            continue
        uv = [k for k in range(3) if k != ax]
        ctri = pos[tv[cs]]
        lo = ctri[:, :, uv].reshape(-1, 2).min(0) - 2 * GAP_CELL
        hi = ctri[:, :, uv].reshape(-1, 2).max(0) + 2 * GAP_CELL
        fh = int(np.ceil((hi[1] - lo[1]) / GAP_CELL)) + 1
        # the drawn surfaces facing along this axis near the decals, sampled finer than a square
        ds = dsel[axis_all[dsel] == ax]
        dtri = pos[tv[ds]]
        near = ((dtri[:, :, uv[0]].max(1) >= lo[0]) & (dtri[:, :, uv[0]].min(1) <= hi[0])
                & (dtri[:, :, uv[1]].max(1) >= lo[1]) & (dtri[:, :, uv[1]].min(1) <= hi[1]))
        dtri = dtri[near]
        # only drawn triangles whose box meets a decal's square matter
        cells = set()
        for pts, _r in sample(ctri, GAP_CELL):
            g = np.floor((pts[:, uv] - lo) / GAP_CELL).astype(np.int64)
            for dx in (-1, 0, 1):
                for dy in (-1, 0, 1):
                    cells.update(((g[:, 0] + dx) * fh + g[:, 1] + dy).tolist())
        cells = np.array(sorted(cells), np.int64)
        comp = [np.zeros(0)]
        for pts, _r in sample(dtri, GAP_CELL / 2):
            g = np.floor((pts[:, uv] - lo) / GAP_CELL).astype(np.int64)
            inb = (g[:, 0] >= 0) & (g[:, 1] >= 0) & (g[:, 1] < fh)
            k = g[:, 0] * fh + g[:, 1]
            keep = inb & np.isin(k, cells)
            comp.append(k[keep] * ZSPAN + pts[keep, ax] + ZOFF)
        comp = np.sort(np.concatenate(comp))
        total = np.zeros(len(cs))
        bare = np.zeros(len(cs))
        for pts, rows in sample(ctri, GAP_CELL, interior=True):
            g = np.floor((pts[:, uv] - lo) / GAP_CELL).astype(np.int64)
            key = (g[:, 0] * fh + g[:, 1]) * ZSPAN + pts[:, ax] + ZOFF
            i = np.searchsorted(comp, key - GAP_DEPTH, "left")
            ii = np.minimum(i, max(len(comp) - 1, 0))
            hit = (i < len(comp)) & (comp[ii] <= key + GAP_DEPTH) if len(comp) else np.zeros(len(key), bool)
            np.add.at(total, rows, 1)
            np.add.at(bare, rows, ~hit)
        out[cs] = bare >= GAP_SHARE * np.maximum(total, 1)
    return out


def floor_holes(pos, tv, sel):
    """uncovered ground squares closed in by covered ones -> (centres xyz (n, 3), squares per hole spot)"""
    tri = pos[tv[sel]]  # (n, 3, 3)
    if not len(tri):
        return np.zeros((0, 3)), np.zeros(0), [], np.zeros(2)
    a, b, c = tri[:, 0], tri[:, 1], tri[:, 2]
    longest = np.maximum(np.maximum(np.linalg.norm(b - a, axis=1), np.linalg.norm(c - b, axis=1)),
                         np.linalg.norm(a - c, axis=1))
    n = np.clip(np.ceil(longest / HOLE_STEP).astype(np.int64), 1, 400)
    lo = tri[:, :, :2].reshape(-1, 2).min(0) - 2 * HOLE_CELL
    hi = tri[:, :, :2].reshape(-1, 2).max(0) + 2 * HOLE_CELL
    w, h = (np.ceil((hi - lo) / HOLE_CELL).astype(np.int64) + 1)
    covered = np.zeros((w, h), bool)
    zsum = np.zeros((w, h))
    znum = np.zeros((w, h))
    for k in np.unique(n):
        rows = np.nonzero(n == k)[0]
        i, j = np.meshgrid(np.arange(k + 1), np.arange(k + 1), indexing="ij")
        m = (i + j) <= k
        u, v = (i[m] / k), (j[m] / k)
        for part in np.array_split(rows, max(1, len(rows) * len(u) // 2000000 + 1)):
            pa, pb, pc = a[part], b[part], c[part]
            pts = (pa[:, None, :] * (1 - u - v)[None, :, None] + pb[:, None, :] * u[None, :, None]
                   + pc[:, None, :] * v[None, :, None]).reshape(-1, 3)
            g = np.floor((pts[:, :2] - lo) / HOLE_CELL).astype(np.int64)
            covered[g[:, 0], g[:, 1]] = True
            np.add.at(zsum, (g[:, 0], g[:, 1]), pts[:, 2])
            np.add.at(znum, (g[:, 0], g[:, 1]), 1)
    # a hole: uncovered squares joined side to side, not reaching the open ground round the area, at most HOLE_MAX
    label = np.zeros((w, h), np.int32)
    holes = []
    for sx, sy in zip(*np.nonzero(~covered)):
        if label[sx, sy]:
            continue
        label[sx, sy] = len(holes) + 1
        stack, cells, open_edge = [(sx, sy)], [], False
        while stack:
            x, y = stack.pop()
            cells.append((x, y))
            for nx, ny in ((x + 1, y), (x - 1, y), (x, y + 1), (x, y - 1)):
                if nx < 0 or ny < 0 or nx >= w or ny >= h:
                    open_edge = True
                elif not covered[nx, ny] and not label[nx, ny]:
                    label[nx, ny] = len(holes) + 1
                    stack.append((nx, ny))
        holes.append(None if open_edge or len(cells) > HOLE_MAX else cells)
    pts, sizes, cell_lists = [], [], []
    zs, zn = np.pad(zsum, 1), np.pad(znum, 1)
    for cells in holes:
        if not cells:
            continue
        c = np.array(cells)
        zsn = sum(zs[1 + dx + c[:, 0], 1 + dy + c[:, 1]].sum() for dx in (-1, 0, 1) for dy in (-1, 0, 1))
        znn = sum(zn[1 + dx + c[:, 0], 1 + dy + c[:, 1]].sum() for dx in (-1, 0, 1) for dy in (-1, 0, 1))
        xy = lo + (c.mean(0) + 0.5) * HOLE_CELL
        pts.append((xy[0], xy[1], zsn / max(znn, 1)))
        sizes.append(len(cells))
        cell_lists.append(c)
    if not pts:
        return np.zeros((0, 3)), np.zeros(0), [], lo
    return np.array(pts), np.array(sizes, np.float64), cell_lists, lo


def check(mesh, flip, good, draw_m, counts, stamp=None, opened=None, tex_ok=None, fill=None):
    """-> the check report's lines (opened: the triangles build_area.py turned round to face up, see open_down;
    tex_ok: per material, False where it has no texture file and so is not drawn)"""
    lines = []
    if stamp:
        lines.append(stamp)
    lines += ["check_area: spots that may look wrong in the game (suspects, not verdicts)",
              "a spot's middle is x y z in the game's units; #N is the material's number in the numbers test build",
              ""]
    if tex_ok is not None:
        draw_m = draw_m & tex_ok
    tri_m = mesh.tri_m
    num_m = draw_m.copy()
    if fill is not None and (good & fill).any():
        num_m[np.unique(tri_m[good & fill])] = True
    nums = material_numbers(mesh, num_m, counts)
    drawn = good & draw_m[tri_m]
    if fill is not None:
        drawn |= good & fill
    tv = mesh.tri_v
    pos = mesh.pos
    cen = pos[tv].mean(1)
    e1, e2 = pos[tv[:, 1]] - pos[tv[:, 0]], pos[tv[:, 2]] - pos[tv[:, 0]]
    cr = np.cross(e1, e2)
    area = np.linalg.norm(cr, axis=1) / 2
    nz = np.abs(cr[:, 2]) / np.maximum(2 * area, 1e-9)

    # dark materials
    dark = {}
    for mi, k in nums.items():
        name = mesh.materials[mi]
        path = texture_path(mesh, name)
        lum = brightness(path) if path and os.path.exists(path) else None
        if re.search(r"black", name.lower()) or (lum is not None and lum < DARK):
            dark[mi] = lum
    lines.append("dark materials (nearly black texture, or black in the name): %d" % len(dark))
    for mi, lum in sorted(dark.items(), key=lambda t: nums[t[0]]):
        lines.append("  #%-4d %-48s %7d triangles  brightness %s" % (
            nums[mi], mesh.materials[mi][:48], counts[mi], "?" if lum is None else "%.2f" % lum))
    lines.append("")

    spots = []
    # holes in the ground
    hole_pts, hole_w, hole_cells, hlo = floor_holes(pos, tv, drawn & (nz >= UP))
    hole_spots = gather(hole_pts, hole_w)[:PER_KIND]
    # the materials that are not drawn but lie over each listed hole
    over = [collections.Counter() for _ in hole_spots]
    usel = np.nonzero(good & ~drawn & (nz >= UP))[0]
    if hole_spots and len(usel):
        keys = []
        for _w, _mid, idx in hole_spots:
            c = np.concatenate([hole_cells[i] for i in idx])
            keys.append(set((c[:, 0] * 1000003 + c[:, 1]).tolist()))
        allk = np.array(sorted(set().union(*keys)), np.int64)
        for pts, rows in sample(pos[tv[usel]]):
            g = np.floor((pts[:, :2] - hlo) / HOLE_CELL).astype(np.int64)
            k = g[:, 0] * 1000003 + g[:, 1]
            hit = np.isin(k, allk)
            for kk, mi in zip(k[hit].tolist(), tri_m[usel[rows[hit]]].tolist()):
                for si, ks in enumerate(keys):
                    if kk in ks:
                        over[si][mi] += 1
    for si, (w, mid, idx) in enumerate(hole_spots):
        what = "%d ground squares of %d units with no drawn floor (%d hole%s)" % (
            w, HOLE_CELL, len(idx), "" if len(idx) == 1 else "s")
        if over[si]:
            what += "; not drawn there: " + ", ".join(mesh.materials[mi][:32] for mi, _n in over[si].most_common(2))
        spots.append(("hole", mid, what))
    # dark clusters
    dsel = np.nonzero(drawn & np.isin(tri_m, list(dark)))[0] if dark else np.zeros(0, np.int64)
    for w, mid, idx in gather(cen[dsel], area[dsel])[:PER_KIND]:
        mats = np.bincount(tri_m[dsel[idx]], weights=area[dsel[idx]], minlength=len(mesh.materials))
        top = [mi for mi in np.argsort(-mats)[:3] if mats[mi] > 0]
        spots.append(("dark", mid, "%.0f square units of %s" % (w, ", ".join(
            "#%d %s" % (nums[mi], mesh.materials[mi][:32]) for mi in top))))
    # turned triangles
    tsel = np.nonzero(drawn & flip)[0]
    for w, mid, idx in gather(cen[tsel], area[tsel])[:PER_KIND]:
        mats = np.bincount(tri_m[tsel[idx]], weights=area[tsel[idx]], minlength=len(mesh.materials))
        top = [mi for mi in np.argsort(-mats)[:2] if mats[mi] > 0]
        spots.append(("turned", mid, "%d triangles, %.0f square units, mostly %s" % (len(idx), w, ", ".join(
            "#%d %s" % (nums[mi], mesh.materials[mi][:32]) for mi in top))))

    # floors that faced down with nothing under them (turned round to face up)
    if opened is not None:
        osel = np.nonzero(drawn & opened)[0]
        for w, mid, idx in gather(cen[osel], area[osel])[:PER_KIND]:
            mats = np.bincount(tri_m[osel[idx]], weights=area[osel[idx]], minlength=len(mesh.materials))
            top = [mi for mi in np.argsort(-mats)[:2] if mats[mi] > 0]
            spots.append(("down", mid, "%d triangles, %.0f square units, mostly %s" % (len(idx), w, ", ".join(
                "#%d %s" % (nums[mi], mesh.materials[mi][:32]) for mi in top))))

    lines.append("spots: %d (holes %d, dark %d, turned %d, down %d; at most %d of each, biggest first)" % (
        len(spots), sum(s[0] == "hole" for s in spots), sum(s[0] == "dark" for s in spots),
        sum(s[0] == "turned" for s in spots), sum(s[0] == "down" for s in spots), PER_KIND))
    check.last_spots = spots
    for k, (kind, mid, what) in enumerate(spots, 1):
        lines.append("  S%-3d %-6s %8.0f %8.0f %7.0f   %s" % (k, kind, mid[0], mid[1], mid[2], what))
    lines.append("")
    lines.append("totals: %d drawn triangles, %d turned round, %d floor triangles facing down but seen from above "
                 "(now drawn both ways), %d decal or stain triangles drawn as the only surface there, %d holes in the "
                 "ground (%d squares)" % (
                     int(drawn.sum()), int((drawn & flip).sum()),
                     int((drawn & opened).sum()) if opened is not None else 0,
                     int((good & fill).sum()) if fill is not None else 0, len(hole_pts), int(hole_w.sum())))
    return lines


TOP_PIXEL = 8.0       # game units per pixel of the top view


def top_view(path, pos, tv, fz, good, drawn, opened, spots=()):
    """a picture of the area seen from straight above: for each pixel the highest triangle there, white where there
    is none (the sky shows), grey for floors and roofs (lighter is higher), red for a drawn triangle facing down
    (it shows the sky from above), green for one facing down that is now drawn both ways, blue where only a material
    that is not drawn is there (decal, caulk, glass, prop box); grid lines every 1000 units with their x or y, spots as S numbers"""
    from PIL import Image, ImageDraw
    sel = np.nonzero(good)[0]
    tri = pos[tv[sel]]
    lo = tri[:, :, :2].reshape(-1, 2).min(0) - 2 * TOP_PIXEL
    hi = tri[:, :, :2].reshape(-1, 2).max(0) + 2 * TOP_PIXEL
    w, h = (np.ceil((hi - lo) / TOP_PIXEL).astype(np.int64) + 1)
    zl, zh = float(tri[:, :, 2].min()), float(tri[:, :, 2].max())
    cls = np.where(~drawn[sel], 3, np.where(fz[sel] <= -UP, np.where(opened[sel], 2, 1), 0)).astype(np.uint8)
    pix_all, z_all, c_all = [], [], []
    for pts, rows in sample(tri, step=TOP_PIXEL * 0.75):
        g = np.floor((pts[:, :2] - lo) / TOP_PIXEL).astype(np.int64)
        pix_all.append(g[:, 0] * h + (h - 1 - g[:, 1]))
        z_all.append(pts[:, 2].astype(np.float32))
        c_all.append(cls[rows])
    pix, z, c = np.concatenate(pix_all), np.concatenate(z_all), np.concatenate(c_all)
    # what is not drawn (prop boxes, glass, decals) shows only where nothing drawn is under it, so it hides nothing
    order = np.lexsort((z, c != 3))
    top_c = np.full(w * h, 255, np.uint8)
    top_z = np.zeros(w * h, np.float32)
    top_c[pix[order]] = c[order]
    top_z[pix[order]] = z[order]
    shade = (70 + 150 * (top_z - zl) / max(zh - zl, 1)).clip(40, 230).astype(np.uint8)
    rgb = np.full((w * h, 3), 255, np.uint8)
    rgb[top_c == 0] = np.stack([shade] * 3, 1)[top_c == 0]
    rgb[top_c == 1] = (220, 30, 30)
    rgb[top_c == 2] = (40, 170, 60)
    rgb[top_c == 3] = (40, 90, 230)
    im = Image.fromarray(rgb.reshape(w, h, 3).transpose(1, 0, 2).copy(), "RGB")
    d = ImageDraw.Draw(im)
    for gx in range(int(np.ceil(lo[0] / 1000)) * 1000, int(hi[0]) + 1, 1000):
        x = (gx - lo[0]) / TOP_PIXEL
        d.line([(x, 0), (x, h)], fill=(255, 200, 0))
        d.text((x + 2, 2), "x %d" % gx, fill=(0, 0, 0))
    for gy in range(int(np.ceil(lo[1] / 1000)) * 1000, int(hi[1]) + 1, 1000):
        y = h - 1 - (gy - lo[1]) / TOP_PIXEL
        d.line([(0, y), (w, y)], fill=(255, 200, 0))
        d.text((2, y + 2), "y %d" % gy, fill=(0, 0, 0))
    for k, (kind, mid, _what) in enumerate(spots, 1):
        x, y = (mid[0] - lo[0]) / TOP_PIXEL, h - 1 - (mid[1] - lo[1]) / TOP_PIXEL
        d.rectangle([x - 4, y - 4, x + 4, y + 4], outline=(255, 0, 255))
        d.text((x + 6, y - 6), "S%d" % k, fill=(255, 0, 255))
    im.save(path)
    return w, h
