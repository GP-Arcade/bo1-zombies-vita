"""Finds spots in a built area that are likely to look wrong in the game, so a screenshot can be matched to a line.

build_area.py --check FILE writes the list (check_report.txt in the Town tools). It looks at the area's own
triangles, not at the game, so every spot is a suspect, not a verdict:

  hole    a small patch of ground with no drawn floor while the ground all round it has one (shows sky or fog)
  dark    a cluster of triangles whose texture is nearly black, or whose material is named black
  turned  a cluster of triangles whose corner order disagreed with their normals (now drawn both ways round)

Each spot has a number (S1, S2, ...), its kind, its middle (x y z, in the game's units) and what is there. Material
numbers (#N) are the ones the material numbers test build shows on screen, so both builds point at the same names.
"""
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


def floor_holes(pos, tv, sel):
    """uncovered ground squares closed in by covered ones -> (centres xyz (n, 3), squares per hole spot)"""
    tri = pos[tv[sel]]  # (n, 3, 3)
    if not len(tri):
        return np.zeros((0, 3)), np.zeros(0)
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
    pts, sizes = [], []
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
    if not pts:
        return np.zeros((0, 3)), np.zeros(0)
    return np.array(pts), np.array(sizes, np.float64)


def check(mesh, flip, good, draw_m, counts, stamp=None):
    """-> the check report's lines"""
    lines = []
    if stamp:
        lines.append(stamp)
    lines += ["check_area: spots that may look wrong in the game (suspects, not verdicts)",
              "a spot's middle is x y z in the game's units; #N is the material's number in the numbers test build",
              ""]
    nums = material_numbers(mesh, draw_m, counts)
    tri_m = mesh.tri_m
    drawn = good & draw_m[tri_m]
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
    hole_pts, hole_w = floor_holes(pos, tv, drawn & (nz >= UP))
    for w, mid, idx in gather(hole_pts, hole_w)[:PER_KIND]:
        spots.append(("hole", mid, "%d ground squares of %d units with no drawn floor (%d hole%s)" % (
            w, HOLE_CELL, len(idx), "" if len(idx) == 1 else "s")))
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

    lines.append("spots: %d (holes %d, dark %d, turned %d; at most %d of each, biggest first)" % (
        len(spots), sum(s[0] == "hole" for s in spots), sum(s[0] == "dark" for s in spots),
        sum(s[0] == "turned" for s in spots), PER_KIND))
    for k, (kind, mid, what) in enumerate(spots, 1):
        lines.append("  S%-3d %-6s %8.0f %8.0f %7.0f   %s" % (k, kind, mid[0], mid[1], mid[2], what))
    lines.append("")
    lines.append("totals: %d drawn triangles, %d turned round, %d holes in the ground (%d squares)" % (
        int(drawn.sum()), int((drawn & flip).sum()), len(hole_pts), int(hole_w.sum())))
    return lines
