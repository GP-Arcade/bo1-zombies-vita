"""Walkability checks for a built area: where the player will fall, get stuck or walk on nothing.

check_area.py finds what will *look* wrong. This finds what will *play* wrong, by comparing what is drawn with what
collides and by sweeping a player-sized capsule through the collision:

  nofloor   drawn floor with no collision under it (the player falls through: the bank and bar floors, stairs drawn
            but not colliding). A spot whose floor heights step up and down is named "stairs".
  invisible walkable collision with nothing drawn on it (an invisible ramp or ledge)
  blocked   a zombie path link that a standing player (radius 15, 72 tall) can't pass: a door or gap closed by
            collision, often a prop box
  floating  a path node with no ground under it
  solid     a path node inside collision
  cut-off   path nodes that can't be reached from the start along the links
  spawn     the start point has no ground under it, or is inside collision

Every spot is a suspect with its middle (x y z, game units) so it can be found in Free Roam (hover shows the
position). Works on plain arrays, so build_area.py can call it with the triangles it is about to write, and the
self-test (check_walk_selftest.py) builds small scenes with one fault each.
"""
import collections

import numpy as np

UP = 0.7            # facing up at least this much: floor
CELL = 32.0         # collision triangles are bucketed in squares this wide
SAMPLE = 12.0       # floors are sampled about this far apart
NEAR = 10.0         # collision this close above or below a drawn floor counts as its collision
RADIUS = 15.0       # the player capsule (BO1: 15 wide, 72 standing, steps up 18)
HEIGHT = 72.0
STEP = 18.0
GROUND = 40.0       # a path node may sit up to this far over its ground
SPOT = 128.0        # samples are gathered into spots this wide
PER_KIND = 10


def normals(pos, tris):
    a, b, c = pos[tris[:, 0]], pos[tris[:, 1]], pos[tris[:, 2]]
    n = np.cross(b - a, c - a)
    area = np.linalg.norm(n, axis=1) * 0.5
    return n / np.maximum(area[:, None] * 2, 1e-9), area


def box_tris(lo, hi):
    """12 triangles of an axis-aligned box (for prop collision boxes)"""
    x0, y0, z0 = lo
    x1, y1, z1 = hi
    p = np.array([[x0, y0, z0], [x1, y0, z0], [x1, y1, z0], [x0, y1, z0],
                  [x0, y0, z1], [x1, y0, z1], [x1, y1, z1], [x0, y1, z1]], float)
    t = np.array([[0, 2, 1], [0, 3, 2], [4, 5, 6], [4, 6, 7], [0, 1, 5], [0, 5, 4],
                  [1, 2, 6], [1, 6, 5], [2, 3, 7], [2, 7, 6], [3, 0, 4], [3, 4, 7]])
    return p, t


class Grid:
    """collision triangles bucketed by their XY box, for vertical rays and capsule tests"""

    def __init__(self, pos, tris, pad=0.0):
        self.a, self.b, self.c = pos[tris[:, 0]], pos[tris[:, 1]], pos[tris[:, 2]]
        lo = np.minimum(np.minimum(self.a, self.b), self.c)[:, :2] - pad
        hi = np.maximum(np.maximum(self.a, self.b), self.c)[:, :2] + pad
        self.lo = lo.min(0) if len(lo) else np.zeros(2)
        i0 = np.floor((lo - self.lo) / CELL).astype(np.int64)
        i1 = np.floor((hi - self.lo) / CELL).astype(np.int64)
        cells = collections.defaultdict(list)
        for t in range(len(tris)):
            for x in range(i0[t, 0], i1[t, 0] + 1):
                for y in range(i0[t, 1], i1[t, 1] + 1):
                    cells[(x, y)].append(t)
        self.cells = {k: np.array(v) for k, v in cells.items()}

    def key(self, x, y):
        return (int(np.floor((x - self.lo[0]) / CELL)), int(np.floor((y - self.lo[1]) / CELL)))

    def heights(self, pts):
        """for each point, the heights where a vertical line through it crosses collision (list of arrays)"""
        out = [np.empty(0)] * len(pts)
        groups = collections.defaultdict(list)
        for i, p in enumerate(pts):
            groups[self.key(p[0], p[1])].append(i)
        for k, idx in groups.items():
            ts = self.cells.get(k)
            if ts is None:
                continue
            a, b, c = self.a[ts], self.b[ts], self.c[ts]
            P = pts[idx][:, None, :2]
            # barycentric in XY
            v0, v1 = (b - a)[None, :, :2], (c - a)[None, :, :2]
            v2 = P - a[None, :, :2]
            den = v0[..., 0] * v1[..., 1] - v1[..., 0] * v0[..., 1]
            ok = np.abs(den) > 1e-9
            den = np.where(ok, den, 1)
            u = (v2[..., 0] * v1[..., 1] - v1[..., 0] * v2[..., 1]) / den
            v = (v0[..., 0] * v2[..., 1] - v2[..., 0] * v0[..., 1]) / den
            inside = ok & (u >= -1e-6) & (v >= -1e-6) & (u + v <= 1 + 1e-6)
            z = a[None, :, 2] + u * (b - a)[None, :, 2] + v * (c - a)[None, :, 2]
            for j, i in enumerate(idx):
                out[i] = z[j][inside[j]]
        return out

    def dist(self, pts):
        """distance from each point to the nearest collision triangle within one cell's reach (inf if none)"""
        d = np.full(len(pts), np.inf)
        groups = collections.defaultdict(list)
        for i, p in enumerate(pts):
            groups[self.key(p[0], p[1])].append(i)
        for k, idx in groups.items():
            ts = self.cells.get(k)
            if ts is None:
                continue
            d[idx] = point_tri_dist(pts[idx], self.a[ts], self.b[ts], self.c[ts]).min(1)
        return d


def point_tri_dist(P, A, B, C):
    """distances, points x triangles (Ericson, Real-Time Collision Detection 5.1.5, vectorised)"""
    P = P[:, None, :]
    A, B, C = A[None], B[None], C[None]
    ab, ac, ap = B - A, C - A, P - A
    d1, d2 = (ab * ap).sum(-1), (ac * ap).sum(-1)
    bp = P - B
    d3, d4 = (ab * bp).sum(-1), (ac * bp).sum(-1)
    cp = P - C
    d5, d6 = (ab * cp).sum(-1), (ac * cp).sum(-1)
    va = d3 * d6 - d5 * d4
    vb = d5 * d2 - d1 * d6
    vc = d1 * d4 - d3 * d2
    den = np.where(np.abs(va + vb + vc) > 1e-12, va + vb + vc, 1e-12)
    v = vb / den
    w = vc / den
    Q = A + ab * v[..., None] + ac * w[..., None]  # inside the face
    # edges and corners
    def seg(X, Y):
        xy = Y - X
        t = np.clip(((P - X) * xy).sum(-1) / np.maximum((xy * xy).sum(-1), 1e-12), 0, 1)
        return X + xy * t[..., None]
    inside = (va >= 0) & (vb >= 0) & (vc >= 0)
    cands = [seg(A, B), seg(B, C), seg(C, A)]
    dd = [np.linalg.norm(P - q, axis=-1) for q in cands]
    dedge = np.minimum(np.minimum(dd[0], dd[1]), dd[2])
    dface = np.linalg.norm(P - Q, axis=-1)
    return np.where(inside, dface, dedge)


def sample_floor(pos, tris, step=SAMPLE):
    """points spread over the up-facing triangles (each triangle at least its middle)"""
    n, area = normals(pos, tris)
    up = n[:, 2] >= UP
    pts, src = [], []
    rng = np.random.default_rng(1)
    for t in np.nonzero(up)[0]:
        k = max(1, int(area[t] / (step * step)))
        a, b, c = pos[tris[t]]
        if k == 1:
            pts.append((a + b + c) / 3)
            src.append(t)
            continue
        r = rng.random((k, 2))
        flip = r.sum(1) > 1
        r[flip] = 1 - r[flip]
        pts.extend(a + (b - a) * r[:, :1] + (c - a) * r[:, 1:])
        src.extend([t] * k)
    return np.array(pts).reshape(-1, 3), np.array(src, int)


def gather(points, kind, extra=None):
    """points -> spots (box of SPOT units), most points first"""
    if not len(points):
        return []
    key = np.floor(points / SPOT).astype(np.int64)
    groups = collections.defaultdict(list)
    for i, k in enumerate(map(tuple, key)):
        groups[k].append(i)
    spots = []
    for idx in sorted(groups.values(), key=len, reverse=True):
        P = points[idx]
        spots.append(dict(kind=kind, mid=P.mean(0), n=len(idx), zs=P[:, 2], idx=idx,
                          extra=extra(idx) if extra else ''))
    return spots


def capsule_hits(grid, feet):
    """True where a standing capsule with its feet at the point touches collision (the floor under it excepted)"""
    hit = np.zeros(len(feet), bool)
    for h in (RADIUS + STEP, HEIGHT / 2, HEIGHT - RADIUS):
        hit |= grid.dist(feet + np.array([0, 0, h])) < RADIUS - 1.0
    return hit


def check_walk(draw_pos, draw_tris, coll_pos, coll_tris, boxes=(), nodes=None, links=None, spawn=None,
               draw_mat=None, names=None):
    """-> (report lines, spots). nodes: (N,3) path node origins; links: (M,2) node index pairs; boxes: [(lo, hi)]"""
    cp, ct = [coll_pos], [coll_tris]
    off = len(coll_pos)
    for lo, hi in boxes:
        p, t = box_tris(lo, hi)
        cp.append(p)
        ct.append(t + off)
        off += len(p)
    cpos = np.vstack(cp) if len(cp) > 1 else coll_pos
    ctris = np.vstack(ct) if len(ct) > 1 else coll_tris
    grid = Grid(cpos, ctris)
    dgrid = Grid(draw_pos, draw_tris)
    spots = []

    # 1. drawn floor with no collision near it
    pts, src = sample_floor(draw_pos, draw_tris)
    hs = grid.heights(pts)
    miss = np.array([not np.any(np.abs(h - p[2]) <= NEAR) for h, p in zip(hs, pts)], bool) if len(pts) else np.zeros(0, bool)

    def mats(idx):
        if draw_mat is None or names is None:
            return ''
        c = collections.Counter(names[draw_mat[src[i]]] for i in idx)
        return ', '.join('%s x%d' % kv for kv in c.most_common(3))
    for s in gather(pts[miss], 'nofloor', lambda idx: mats(np.nonzero(miss)[0][idx])):
        zs = np.unique(np.round(s['zs'] / 4) * 4)
        if len(zs) >= 3 and 6 <= np.median(np.diff(zs)) <= STEP + 2:
            s['kind'] = 'stairs'
        spots.append(s)

    # 2. walkable collision with nothing drawn on it
    cpts, _ = sample_floor(cpos, ctris)
    if len(cpts):
        dh = dgrid.heights(cpts)
        inv = np.array([not np.any(np.abs(h - p[2]) <= NEAR) for h, p in zip(dh, cpts)], bool)
        spots += gather(cpts[inv], 'invisible')

    # 3-6. path nodes and links
    if nodes is not None and len(nodes):
        nodes = np.asarray(nodes, float)
        gh = grid.heights(nodes)
        ground = np.array([(lambda g: g.max() if len(g) else np.nan)(h[(h <= p[2] + 2) & (h >= p[2] - GROUND)])
                           for h, p in zip(gh, nodes)])
        floating = np.isnan(ground)
        feet = np.where(floating[:, None], nodes, np.c_[nodes[:, :2], ground])
        solid = capsule_hits(grid, feet) & ~floating
        spots += [dict(kind='floating', mid=nodes[i], n=1, idx=[i], extra='node %d' % i) for i in np.nonzero(floating)[0]]
        spots += [dict(kind='solid', mid=nodes[i], n=1, idx=[i], extra='node %d' % i) for i in np.nonzero(solid)[0]]
        if links is not None and len(links):
            links = np.asarray(links, int)
            for a, b in links:
                if floating[a] or floating[b] or solid[a] or solid[b]:
                    continue
                d = feet[b] - feet[a]
                k = max(2, int(np.linalg.norm(d[:2]) / 8))
                tt = np.linspace(0, 1, k + 1)[1:-1]
                if not len(tt):
                    continue
                along = feet[a] + d * tt[:, None]
                hit = capsule_hits(grid, along)
                if hit.any():
                    j = np.nonzero(hit)[0][len(np.nonzero(hit)[0]) // 2]
                    spots.append(dict(kind='blocked', mid=along[j], n=int(hit.sum()), idx=[a, b],
                                      extra='link %d-%d' % (a, b)))
            # reachable from the node nearest the start
            adj = collections.defaultdict(set)
            for a, b in links:
                adj[a].add(b)
                adj[b].add(a)
            start = int(np.argmin(np.linalg.norm(nodes - (spawn if spawn is not None else nodes[0]), axis=1)))
            seen, todo = {start}, [start]
            while todo:
                x = todo.pop()
                for y in adj[x] - seen:
                    seen.add(y)
                    todo.append(y)
            cut = np.array(sorted(set(range(len(nodes))) - seen), int)
            if len(cut):
                spots += gather(nodes[cut], 'cut-off', lambda idx: 'nodes ' + ' '.join(str(cut[i]) for i in idx[:6]))

    if spawn is not None:
        sp = np.asarray(spawn, float)[None]
        h = grid.heights(sp)[0]
        g = h[(h <= sp[0, 2] + 2) & (h >= sp[0, 2] - GROUND)]
        if not len(g):
            spots.append(dict(kind='spawn', mid=sp[0], n=1, idx=[], extra='no ground under the start'))
        elif capsule_hits(grid, np.c_[sp[:, :2], g.max()])[0]:
            spots.append(dict(kind='spawn', mid=sp[0], n=1, idx=[], extra='the start is inside collision'))

    lines, kinds = [], collections.Counter(s['kind'] for s in spots)
    lines.append('walk check: ' + (', '.join('%s %d' % kv for kv in sorted(kinds.items())) or 'nothing found'))
    num = 0
    for kind in ('spawn', 'nofloor', 'stairs', 'blocked', 'solid', 'floating', 'cut-off', 'invisible'):
        for s in [x for x in spots if x['kind'] == kind][:PER_KIND]:
            num += 1
            s['id'] = 'W%d' % num
            x, y, z = s['mid']
            what = '%d samples' % s['n'] if kind in ('nofloor', 'stairs', 'invisible') else s['extra']
            if kind in ('nofloor', 'stairs') and s['extra']:
                what += ' (%s)' % s['extra']
            lines.append('W%-3d %-9s %8.0f %8.0f %7.0f  %s' % (num, kind, x, y, z, what))
    return lines, spots
