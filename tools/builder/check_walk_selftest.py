"""Self-test for check_walk.py: small scenes with one planted fault each, and a clean scene that must report nothing.

    py -3 -I tools\\builder\\check_walk_selftest.py
"""
import os
import sys

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import check_walk as cw  # noqa: E402


def quad(x0, y0, x1, y1, z):
    p = np.array([[x0, y0, z], [x1, y0, z], [x1, y1, z], [x0, y1, z]], float)
    return p, np.array([[0, 1, 2], [0, 2, 3]])


def wall(x0, y0, x1, y1, z0, z1):
    p = np.array([[x0, y0, z0], [x1, y1, z0], [x1, y1, z1], [x0, y0, z1]], float)
    return p, np.array([[0, 1, 2], [0, 2, 3]])


def join(parts):
    P, T, off = [], [], 0
    for p, t in parts:
        P.append(p)
        T.append(t + off)
        off += len(p)
    return np.vstack(P), np.vstack(T)


def stairs(x0, y0, width, n, rise=12.0, run=16.0):
    return [quad(x0 + i * run, y0, x0 + (i + 1) * run, y0 + width, (i + 1) * rise) for i in range(n)]


fails = 0


def expect(name, lines, spots, kind, count_min=1, absent=False):
    global fails
    have = [s for s in spots if s['kind'] == kind]
    ok = (not have) if absent else len(have) >= count_min
    print('%-44s %s   %s' % (name, 'ok' if ok else 'FAILED', lines[0]))
    fails += 0 if ok else 1


# clean scene: a 512 x 512 room floor, drawn and colliding, a path across it, the start in the middle
floor = quad(0, 0, 512, 512, 0)
nodes = np.array([[64, 256, 8], [192, 256, 8], [320, 256, 8], [448, 256, 8]], float)
links = np.array([[0, 1], [1, 2], [2, 3]])
L, S = cw.check_walk(*floor, *floor, nodes=nodes, links=links, spawn=(256, 256, 1))
expect('clean room: nothing reported', L, S, 'nofloor', absent=True)
global_ok = not S
if not global_ok:
    print('   unexpected:', L[1:4])
    fails += 1

# 1. a drawn floor patch (a bank floor) with no collision under it
dp, dt = join([floor, quad(600, 0, 800, 200, 0)])
L, S = cw.check_walk(dp, dt, *floor)
expect('floor without collision -> nofloor', L, S, 'nofloor')

# 2. drawn stairs with no collision
dp, dt = join([floor] + stairs(100, 600, 64, 8))
L, S = cw.check_walk(dp, dt, *floor)
expect('stairs without collision -> stairs', L, S, 'stairs')

# 3. an invisible ramp: collision that isn't drawn
ramp = (np.array([[100, 100, 0], [200, 100, 40], [200, 160, 40], [100, 160, 0]], float), np.array([[0, 1, 2], [0, 2, 3]]))
cp, ct = join([floor, ramp])
L, S = cw.check_walk(*floor, cp, ct)
expect('undrawn ramp -> invisible', L, S, 'invisible')

# 4. a door closed by a prop box on the path
L, S = cw.check_walk(*floor, *floor, boxes=[((240, 200, 0), (280, 312, 80))], nodes=nodes, links=links)
expect('prop box across a link -> blocked', L, S, 'blocked')

# 5. a node over nothing, a node inside a pillar, an island of nodes
pillar = [wall(x0, y0, x1, y1, 0, 128) for (x0, y0, x1, y1) in
          [(408, 408, 432, 408), (432, 408, 432, 432), (432, 432, 408, 432), (408, 432, 408, 408)]]
cp, ct = join([floor] + pillar)
n2 = np.vstack([nodes, [[900, 900, 8]], [[420, 420, 8]], [[100, 450, 8]], [[150, 450, 8]]])
l2 = np.vstack([links, [[5, 3]], [[6, 7]]])
L, S = cw.check_walk(*floor, cp, ct, nodes=n2, links=l2, spawn=(256, 256, 1))
expect('node over nothing -> floating', L, S, 'floating')
expect('node inside a pillar -> solid', L, S, 'solid')
expect('island of nodes -> cut-off', L, S, 'cut-off')

# 6. start point outside the floor
L, S = cw.check_walk(*floor, *floor, spawn=(900, 900, 1))
expect('start with no ground -> spawn', L, S, 'spawn')

print('ALL OK' if not fails else '%d FAILED' % fails)
sys.exit(1 if fails else 0)
