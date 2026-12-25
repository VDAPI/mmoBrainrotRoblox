"""Fewer invisible collision boxes for a whole Blender building (2026-12-23, miasto-plynnosc). town_models.py and
bridge_models.py write one box per rectangle of 0.5-stud columns with the same bottom and top, which left some 16 700
parts in the city. This covers the same solid again with as few boxes as it finds:

  * every solid cell stays solid (no holes: a floor, a step, a wall keeps its height and its edges), and
  * nothing is added but cracks no figure fits in: 1 stud wide or less between two solids at the same height
    (`CRACK`), or under 2 studs high between two solids (`SLIT`). Boxes may overlap (they never move).

2026-12-24: `loosen` lets the solid move a little for far fewer boxes (a round wall, a slanted plank, a roof were stairs
of thin boxes). A figure's ground is found by a flood over the tops (up `JUMP` studs a step, down from any height, from
the ground and from every ramp / ladder): the heights of what it stands on stay exact, the sides move half a stud at
most, ways up to `NARROW` cells wide keep their width. What no figure gets to moves `SOFT` at most (nobody falls through
a roof). town_models.py calls `loosen`; on data already written: the same command with `--loosen` (once: a second run
would drift again).

Only the boxes on the 0.5 grid without a yaw take part; ramps, slabs, cylinders, trusses and hand pieces stay as
they are. `merge` checks its own result cell by cell. The generators call `merge`; on data already written:

    python3 tools/kit/collide_merge.py src/shared/Data/Town/Models/*.luau src/shared/Data/Town/BridgeModels.luau
"""
import itertools
import re
import sys

import numpy as np

CELL = 0.5
CRACK = 2  # cells
SLIT = 2.0  # studs
JUMP = 8.5  # studs a figure gets up from one top to the next (a jump is 7.2)
BODY = 4.0  # studs of air a figure needs over a top
AIR = 7.0  # studs of air over a top it can stand on that nothing may grow into from above
SOFT = 1.0  # studs a solid out of reach may move
# their NPC stands half a stud off a bench; the mill is entered only by its door (tests/townmodels.spec)
EXACT = ('city_pathsquare_01', "city_guildbanners_01", "city_watermill_01")
NARROW = 10  # cells: a way this wide or narrower between two solids keeps its width


def on_grid(c):
    return c['kind'] == 'box' and not c.get('yaw') and all(
        abs(v / CELL - round(v / CELL)) < 1e-6 for v in tuple(c['x']) + tuple(c['y']))


def close(solid, n):
    """Binary closing of each level by an n x n square of cells."""
    pad = n
    p = np.pad(solid, ((pad, pad), (pad, pad), (0, 0)))

    def spread(a, sign):
        out = a.copy()
        for i in range(n):
            for j in range(n):
                out |= np.roll(a, (sign * i, sign * j), (0, 1))
        return out

    return solid | ~spread(~spread(p, 1), -1)[pad:-pad, pad:-pad]


def fill_slits(solid, zs):
    out = solid.copy()
    nz = solid.shape[2]
    for a in range(nz):
        for b in range(a + 1, nz):  # the levels a..b-1 empty between a solid level under and one over
            if a == 0 or zs[b] - zs[a] >= SLIT:
                break
            gap = solid[:, :, a - 1] & solid[:, :, b] & ~solid[:, :, a:b].any(axis=2)
            out[:, :, a:b] |= gap[:, :, None]
    return out


def cover(must, may):
    """Boxes [x0, x1, y0, y1, z0, z1] (cells) inside `may` that together hold every cell of `must`."""
    dims = must.shape
    bad = np.zeros([n + 1 for n in dims], np.int64)
    bad[1:, 1:, 1:] = (~may).cumsum(0).cumsum(1).cumsum(2)

    def clear(a, b, c, d, e, f):
        return (bad[b, d, f] - bad[a, d, f] - bad[b, c, f] - bad[b, d, e] + bad[a, c, f] + bad[a, d, e]
                + bad[b, c, e] - bad[a, c, e]) == 0

    def grow(box, axis, sign):
        i = 2 * axis + (1 if sign > 0 else 0)
        lo, hi = 0, dims[axis] - box[i] if sign > 0 else box[i]
        while lo < hi:
            mid = (lo + hi + 1) // 2
            test = list(box)
            test[i] += sign * mid
            if clear(*test):
                lo = mid
            else:
                hi = mid - 1
        box[i] += sign * lo

    left = must.copy()
    boxes = []
    for i, j, k in np.argwhere(must):
        if not left[i, j, k]:
            continue
        best, gain = None, -1
        for order in itertools.permutations(range(3)):
            box = [int(i), int(i) + 1, int(j), int(j) + 1, int(k), int(k) + 1]
            for axis in order:
                grow(box, axis, 1)
                grow(box, axis, -1)
            n = int(left[box[0]:box[1], box[2]:box[3], box[4]:box[5]].sum())
            if n > gain:
                best, gain = box, n
        left[best[0]:best[1], best[2]:best[3], best[4]:best[5]] = False
        boxes.append(best)
    # a box whose every solid cell another box holds too goes
    held = np.zeros(dims, np.int32)
    for b in boxes:
        held[b[0]:b[1], b[2]:b[3], b[4]:b[5]] += 1
    out = []
    for b in sorted(boxes, key=lambda b: (b[1] - b[0]) * (b[3] - b[2]) * (b[5] - b[4])):
        s = np.s_[b[0]:b[1], b[2]:b[3], b[4]:b[5]]
        if (held[s][must[s]] >= 2).all():
            held[s] -= 1
        else:
            out.append(b)
    return out


def raster(boxes, x0, y0, nx, ny, zs):
    level = {z: i for i, z in enumerate(zs)}
    cells = np.zeros((nx, ny, len(zs) - 1), bool)
    for c in boxes:
        i0, i1 = (round(v / CELL) - x0 for v in c['x'])
        j0, j1 = (round(v / CELL) - y0 for v in c['y'])
        cells[i0:i1, j0:j1, level[c['z'][0]]:level[c['z'][1]]] = True
    return cells


def merge(collide):
    """The collide list with its grid boxes covered anew (the other pieces after them, in their order)."""
    grid = [c for c in collide if on_grid(c)]
    rest = [c for c in collide if not on_grid(c)]
    if len(grid) < 2:
        return list(collide)
    x0, x1 = min(round(c['x'][0] / CELL) for c in grid), max(round(c['x'][1] / CELL) for c in grid)
    y0, y1 = min(round(c['y'][0] / CELL) for c in grid), max(round(c['y'][1] / CELL) for c in grid)
    zs = sorted({z for c in grid for z in c['z']})
    must = raster(grid, x0, y0, x1 - x0, y1 - y0, zs)
    may = close(must, CRACK + 1)
    may = close(fill_slits(may, zs), CRACK + 1)
    out = [{'kind': 'box', 'x': ((b[0] + x0) * CELL, (b[1] + x0) * CELL), 'y': ((b[2] + y0) * CELL, (b[3] + y0) * CELL),
            'z': (zs[b[4]], zs[b[5]])} for b in cover(must, may)]
    after = raster(out, x0, y0, x1 - x0, y1 - y0, zs)
    assert (after | ~must).all(), 'a hole'
    assert (may | ~after).all(), 'a step'
    if len(out) >= len(grid):
        return list(collide)
    out.sort(key=lambda c: (c['z'][0], c['x'][0], c['y'][0], c['z'][1]))
    return out + rest


def spread_cells(a, n):
    """`a` grown by n cells on x and y."""
    for axis in (0, 1):
        for _ in range(n):
            b = a.copy()
            lo = [slice(None)] * 3
            hi = [slice(None)] * 3
            lo[axis], hi[axis] = slice(None, -1), slice(1, None)
            b[tuple(hi)] |= a[tuple(lo)]
            b[tuple(lo)] |= a[tuple(hi)]
            a = b
    return a


def reached(solid, zs, seeds):
    """The air a figure can be in: over every top it gets to, `AIR` studs or up to the next solid. `seeds`:
    (i0, i1, j0, j1, z) = the columns next to a ramp or a ladder that ends at z."""
    nx, ny, nz = solid.shape
    tops = [[[] for _ in range(ny)] for _ in range(nx)]  # (height, first air level)
    for i in range(nx):
        for j in range(ny):
            col = solid[i, j]
            for k in range(nz + 1):
                if k < nz and col[k] or k > 0 and not col[k - 1]:
                    continue
                e = k
                while e < nz and not col[e]:
                    e += 1
                if e == nz or zs[e] - zs[k] >= BODY:
                    tops[i][j].append((zs[k], k))
    seen, todo = set(), []

    def push(i, j, t):
        if (i, j, t[1]) not in seen:
            seen.add((i, j, t[1]))
            todo.append((i, j, t[0]))

    for i in range(nx):
        for j in range(ny):
            for t in tops[i][j]:
                if t[0] <= JUMP or any(a <= i < b and c <= j < d and t[0] <= z + JUMP for a, b, c, d, z in seeds):
                    push(i, j, t)
    while todo:
        i, j, z = todo.pop()
        for a in range(max(0, i - 2), min(nx, i + 3)):
            for b in range(max(0, j - 2), min(ny, j + 3)):
                for t in tops[a][b]:
                    if t[0] <= z + JUMP:
                        push(a, b, t)
    air = np.zeros(solid.shape, bool)
    for i, j, k in seen:
        z = zs[k]
        while k < nz and not solid[i, j, k] and zs[k] < z + AIR:
            air[i, j, k] = True
            k += 1
    return air


def cover_loose(solid, may, firm, zs):
    """Boxes inside `may` near every cell of `solid`: a `firm` cell has one within a cell on its own level, any other
    within `SOFT` studs on x, y and z."""
    dims = solid.shape
    bad = np.zeros([n + 1 for n in dims], np.int64)
    bad[1:, 1:, 1:] = (~may).cumsum(0).cumsum(1).cumsum(2)
    wide = round(SOFT / CELL)

    def clear(a, b, c, d, e, f):
        return (bad[b, d, f] - bad[a, d, f] - bad[b, c, f] - bad[b, d, e] + bad[a, c, f] + bad[a, d, e]
                + bad[b, c, e] - bad[a, c, e]) == 0

    def grow(box, axis, sign):
        i = 2 * axis + (1 if sign > 0 else 0)
        lo, hi = 0, dims[axis] - box[i] if sign > 0 else box[i]
        while lo < hi:
            mid = (lo + hi + 1) // 2
            test = list(box)
            test[i] += sign * mid
            if clear(*test):
                lo = mid
            else:
                hi = mid - 1
        box[i] += sign * lo

    def zones(b):
        e, f = b[4], b[5]
        while e > 0 and zs[b[4]] - zs[e - 1] <= SOFT:
            e -= 1
        while f < dims[2] and zs[f + 1] - zs[b[5]] <= SOFT:
            f += 1
        near = np.s_[max(0, b[0] - 1):b[1] + 1, max(0, b[2] - 1):b[3] + 1, b[4]:b[5]]
        far = np.s_[max(0, b[0] - wide):b[1] + wide, max(0, b[2] - wide):b[3] + wide, e:f]
        return near, far

    hard, soft = solid & firm, solid & ~firm
    boxes = []
    left_hard, left_soft = hard.copy(), soft.copy()
    for want, left in ((hard, left_hard), (soft, left_soft)):
        for i, j, k in np.argwhere(want):
            if not left[i, j, k]:
                continue
            best, gain = None, -1
            # from the cell itself and from the solid cells a step further in (its box may start there)
            for di, dj in ((0, 0), (1, 0), (0, 1), (1, 1)):
                a, b = int(i) + di, int(j) + dj
                if a >= dims[0] or b >= dims[1] or not may[a, b, k]:
                    continue
                for order in itertools.permutations(range(3)):
                    box = [a, a + 1, b, b + 1, int(k), int(k) + 1]
                    for axis in order:
                        grow(box, axis, 1)
                        grow(box, axis, -1)
                    near, far = zones(box)
                    n = int(left_hard[near].sum()) + int(left_soft[far].sum())
                    if n > gain:
                        best, gain = box, n
            near, far = zones(best)
            left_hard[near] = False
            left_soft[far] = False
            boxes.append(best)
    # a box all of whose cells another box serves too goes
    held_hard, held_soft = np.zeros(dims, np.int32), np.zeros(dims, np.int32)
    for b in boxes:
        near, far = zones(b)
        held_hard[near] += 1
        held_soft[far] += 1
    out = []
    for b in sorted(boxes, key=lambda b: (b[1] - b[0]) * (b[3] - b[2]) * (b[5] - b[4])):
        near, far = zones(b)
        if (held_hard[near][hard[near]] >= 2).all() and (held_soft[far][soft[far]] >= 2).all():
            held_hard[near] -= 1
            held_soft[far] -= 1
        else:
            out.append(b)
    assert (held_hard[hard] > 0).all() and (held_soft[soft] > 0).all(), 'a hole'
    return out


def loosen(collide):
    """`merge` with the tolerances of the module's head."""
    exact = merge(collide)
    grid = [c for c in collide if on_grid(c)]
    rest = [c for c in collide if not on_grid(c)]
    if len(grid) < 8:
        return exact
    x0, x1 = min(round(c['x'][0] / CELL) for c in grid) - 3, max(round(c['x'][1] / CELL) for c in grid) + 3
    y0, y1 = min(round(c['y'][0] / CELL) for c in grid) - 3, max(round(c['y'][1] / CELL) for c in grid) + 3
    zs = sorted({z for c in grid for z in c['z']})
    solid = raster(grid, x0, y0, x1 - x0, y1 - y0, zs)
    seeds = []
    for c in rest:
        if 'x' not in c or 'z' not in c:
            return exact  # a piece without a box: nothing known about where it leads
        pad = 6 if not c.get('yaw') else 6 + int((c['x'][1] - c['x'][0] + c['y'][1] - c['y'][0]) / CELL / 2)
        seeds.append((int(c['x'][0] / CELL) - x0 - pad, int(c['x'][1] / CELL) - x0 + pad,
                      int(c['y'][0] / CELL) - y0 - pad, int(c['y'][1] / CELL) - y0 + pad, c['z'][1]))
    air = reached(solid, zs, seeds)
    nz = len(zs) - 1
    side = spread_cells(solid, 1) & ~(close(solid, NARROW) & ~solid)
    # over a top somebody stands on the solid grows sideways only; elsewhere it may also move `SOFT` up and down
    grown = spread_cells(solid, round(SOFT / CELL))
    may = solid | side
    for k in range(nz):
        for m in range(nz):
            if (zs[k + 1] <= zs[m + 1] + SOFT) and (zs[k] >= zs[m] - SOFT):
                may[:, :, k] |= grown[:, :, m] & ~air[:, :, k]
    closed = close(solid, CRACK + 1)
    may |= close(fill_slits(closed, zs), CRACK + 1)
    # the solid beside that air, and under and over it, keeps its level
    firm = spread_cells(air, 1)
    firm[:, :, :-1] |= air[:, :, 1:]
    firm[:, :, 1:] |= air[:, :, :-1]
    out = [{'kind': 'box', 'x': ((b[0] + x0) * CELL, (b[1] + x0) * CELL), 'y': ((b[2] + y0) * CELL, (b[3] + y0) * CELL),
            'z': (zs[b[4]], zs[b[5]])} for b in cover_loose(solid, may, firm, zs)]
    if len(out) + len(rest) >= len(exact):
        return exact
    out.sort(key=lambda c: (c['z'][0], c['x'][0], c['y'][0], c['z'][1]))
    return out + rest


BOX = re.compile(r'^(\t+)\{ kind = "box", x = \{ (\S+), (\S+) \}, y = \{ (\S+), (\S+) \}, z = \{ (\S+), (\S+) \} \},$')


def piece(line):
    """A written line that is no plain box (ramp, turned box, cylinder), as `loosen` reads it."""
    def pair(key):
        m = re.search(r'\b%s = \{ (\S+), (\S+) \}' % key, line)
        return m and (float(m[1]), float(m[2]))

    c = {'kind': re.search(r'kind = "(\w+)"', line)[1], 'yaw': 1 if 'yaw = ' in line else 0, 'z': pair('z')}
    if c['kind'] == 'cyl':
        (x, y), r = pair('c'), float(re.search(r'\br = ([\d.]+)', line)[1])
        c['x'], c['y'] = (x - r, x + r), (y - r, y + r)
    elif c['kind'] == 'slab':  # a bridge's deck from a to b (x, z)
        a, b = pair('a'), pair('b')
        c['x'], c['z'] = tuple(sorted((a[0], b[0]))), tuple(sorted((a[1], b[1])))
        c['y'] = pair('y')
    elif pair('x'):
        c['x'], c['y'] = pair('x'), pair('y')
    return c


def num(v):
    return '%g' % round(v, 3)


def rewrite(path, how=None):
    """Merges every run of box lines of a written data file (a run ends at the next list)."""
    lines = open(path, encoding='utf-8', newline='').read().split('\n')
    out, i, before, after = [], 0, 0, 0
    while i < len(lines):
        if not lines[i].endswith('collide = {'):
            out.append(lines[i])
            i += 1
            continue
        out.append(lines[i])
        i += 1
        boxes, rest, others, tabs = [], [], [], ''
        while not lines[i].strip().startswith('}'):
            m = BOX.match(lines[i])
            c = m and {'kind': 'box', 'x': (float(m[2]), float(m[3])), 'y': (float(m[4]), float(m[5])),
                       'z': (float(m[6]), float(m[7]))}
            if c and on_grid(c):
                boxes.append(c)
                tabs = m[1]
            else:
                rest.append(lines[i])
                if lines[i].strip():
                    others.append(piece(lines[i]))
            i += 1
        merged = [c for c in (how or merge)(boxes + others) if on_grid(c)]
        before += len(boxes)
        after += len(merged)
        out += ['%s{ kind = "box", x = { %s, %s }, y = { %s, %s }, z = { %s, %s } },' % (
            (tabs,) + tuple(num(v) for v in c['x'] + c['y'] + c['z'])) for c in merged] + rest
    open(path, 'w', encoding='utf-8', newline='').write('\n'.join(out))
    print('%s: %d -> %d' % (path.rsplit('/', 1)[-1], before, after))
    return before, after


if __name__ == '__main__':
    names = [a for a in sys.argv[1:] if a != '--loosen']
    sums = [rewrite(p, loosen if '--loosen' in sys.argv else merge) for p in names]
    print('all: %d -> %d' % (sum(s[0] for s in sums), sum(s[1] for s in sums)))
