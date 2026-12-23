"""Fewer invisible collision boxes for a whole Blender building (2026-12-23, miasto-plynnosc). town_models.py and
bridge_models.py write one box per rectangle of 0.5-stud columns with the same bottom and top, which left some 16 700
parts in the city. This covers the same solid again with as few boxes as it finds:

  * every solid cell stays solid (no holes: a floor, a step, a wall keeps its height and its edges), and
  * nothing is added but cracks no figure fits in: 1 stud wide or less between two solids at the same height
    (`CRACK`), or under 2 studs high between two solids (`SLIT`). Boxes may overlap (they never move).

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


BOX = re.compile(r'^(\t+)\{ kind = "box", x = \{ (\S+), (\S+) \}, y = \{ (\S+), (\S+) \}, z = \{ (\S+), (\S+) \} \},$')


def num(v):
    return '%g' % round(v, 3)


def rewrite(path):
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
        boxes, rest, tabs = [], [], ''
        while not lines[i].strip().startswith('}'):
            m = BOX.match(lines[i])
            c = m and {'kind': 'box', 'x': (float(m[2]), float(m[3])), 'y': (float(m[4]), float(m[5])),
                       'z': (float(m[6]), float(m[7]))}
            if c and on_grid(c):
                boxes.append(c)
                tabs = m[1]
            else:
                rest.append(lines[i])
            i += 1
        merged = merge(boxes)
        before += len(boxes)
        after += len(merged)
        out += ['%s{ kind = "box", x = { %s, %s }, y = { %s, %s }, z = { %s, %s } },' % (
            (tabs,) + tuple(num(v) for v in c['x'] + c['y'] + c['z'])) for c in merged] + rest
    open(path, 'w', encoding='utf-8', newline='').write('\n'.join(out))
    print('%s: %d -> %d' % (path.rsplit('/', 1)[-1], before, after))
    return before, after


if __name__ == '__main__':
    sums = [rewrite(p) for p in sys.argv[1:]]
    print('all: %d -> %d' % (sum(s[0] for s in sums), sum(s[1] for s in sums)))
