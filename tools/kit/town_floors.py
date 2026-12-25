"""The floors a player sees in the city's Blender models against what holds him there (2026-12-25: the owner fell into
the Cathedral's terrace, whose paving had no collision of its own and stood on ground lowered under it).

    python3 tools/kit/town_floors.py <folder with the models' GLBs>

For every model of Data/Town/models and every bridge the tool walks over the SEEN surfaces from the way in (a step of
1.3 up, 3 down, 4.2 of headroom) and looks for the solid (the model's `collide` or the town's ground) under each stud.
Where a floor has nothing within 0.6 under it, and it is not just a thing lying on a floor, it adds a box:
  * src/shared/Data/Town/floors.luau: those boxes by model, added to `collide` by Data/Town;
  * tests/data/townfloors.luau: the walked floors (every second stud), which tests/townfloors.spec holds to.
Run it after a new model GLB, a change of a model's `collide` or of the ground under a model. A model without a GLB in
the folder keeps nothing and is named.
"""
import collections
import json
import math
import os
import subprocess
import sys
import tempfile
from multiprocessing import Pool

import numpy as np

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, os.path.join(ROOT, 'art/zespol/miasto/okna'))
from sprawdz_belki import meshes  # noqa: E402

SUNK = 0.6  # a foot this far under the floor is seen to sink
UNSEEN = ('__ref', 'ogien', 'mgla', 'woda')
# whole floors by hand, where one slab is truer than the patches: { model: [(x0, x1, y0, y1, z0, z1)] }
SLABS = {
    'city_cathedral_01': [(-30.5, 30.5, -24.5, -5.0, 6.0, 9.0)],
}


def surfaces(glb, hide):
    """f(x, y) -> heights of the near-level faces over the point, in Blender axes."""
    out = []
    for name, points, faces in meshes(glb):
        if any(k in name for k in UNSEEN) or any(name.startswith(h) for h in hide):
            continue
        out.append(np.c_[points[:, 0], -points[:, 2], points[:, 1]][faces])
    t = np.concatenate(out)
    a, b, c = t[:, 0], t[:, 1], t[:, 2]
    n = np.cross(b - a, c - a)
    size = np.linalg.norm(n, axis=1)
    d = (b[:, 0] - a[:, 0]) * (c[:, 1] - a[:, 1]) - (c[:, 0] - a[:, 0]) * (b[:, 1] - a[:, 1])
    ok = (size > 1e-9) & (np.abs(n[:, 2]) > 0.6 * size) & (np.abs(d) > 1e-9)
    a, b, c, d = a[ok], b[ok], c[ok], d[ok]

    def at(x, y):
        u = ((x - a[:, 0]) * (c[:, 1] - a[:, 1]) - (c[:, 0] - a[:, 0]) * (y - a[:, 1])) / d
        v = ((b[:, 0] - a[:, 0]) * (y - a[:, 1]) - (x - a[:, 0]) * (b[:, 1] - a[:, 1])) / d
        m = (u >= 0) & (v >= 0) & (u + v <= 1)
        return np.sort(a[m, 2] + u[m] * (b[m, 2] - a[m, 2]) + v[m] * (c[m, 2] - a[m, 2]))

    return at


def solids(collide, x, y):
    """(bottom, top) of every solid of the model over the point."""
    out = []
    for c in collide:
        kind = c['kind']
        if kind == 'cyl':
            if math.hypot(x - c['c'][0], y - c['c'][1]) <= c['r']:
                out.append(tuple(c['z']))
            continue
        if kind == 'slab':
            (x0, z0), (x1, z1) = c['a'], c['b']
            if x0 - 0.3 <= x <= x1 + 0.3 and c['y'][0] <= y <= c['y'][1]:
                top = z0 + (z1 - z0) * (x - x0) / (x1 - x0)
                out.append((top - c['t'], top))
            continue
        lx, ly = x, y
        if c.get('yaw'):
            cx, cy, r = sum(c['x']) / 2, sum(c['y']) / 2, -math.radians(c['yaw'])
            dx, dy = x - cx, y - cy
            lx, ly = cx + dx * math.cos(r) - dy * math.sin(r), cy + dx * math.sin(r) + dy * math.cos(r)
        if not (c['x'][0] - 0.02 <= lx <= c['x'][1] + 0.02 and min(c['y']) - 0.02 <= ly <= max(c['y']) + 0.02):
            continue
        if kind == 'box':
            out.append(tuple(c['z']))
        elif kind == 'ramp':
            t = (ly - c['y'][0]) / (c['y'][1] - c['y'][0])
            out.append((c['base'], c['z'][0] + t * (c['z'][1] - c['z'][0])))
    return out


def walk(m):
    """The seen floors a player reaches: { cell: [heights] }, with the ground of every cell."""
    at = surfaces(m['glb'], m['hide'])
    wide = m['x1'] - m['x0'] + 1
    seen, ground = {}, {}
    for k, h in enumerate(m['ground']):
        x, y = m['x0'] + k % wide, m['y0'] + k // wide
        levels = []
        for v in at(x + 0.013, y + 0.007):
            if levels and v - levels[-1] < 0.35:
                levels[-1] = v
            else:
                levels.append(v)
        levels = [v for v in levels if v > h - 0.15]
        if not levels or levels[0] > h + 0.35:
            levels.insert(0, h)
        ground[x, y] = h
        seen[x, y] = [v for i, v in enumerate(levels) if i == len(levels) - 1 or levels[i + 1] - v > 4.2]
    start = (min(max(round(m['arrive'][0]), m['x0']), m['x1']), min(max(round(m['arrive'][1]), m['y0']), m['y1']))
    todo = [(start, v) for v in seen[start]]
    done = set(todo)
    while todo:
        (x, y), v = todo.pop()
        for n in ((x + 1, y), (x - 1, y), (x, y + 1), (x, y - 1)):
            for w in seen.get(n, ()):
                if -3 < w - v < 1.3 and (n, w) not in done:
                    done.add((n, w))
                    todo.append((n, w))
    floors = collections.defaultdict(list)
    for c, v in done:
        floors[c].append(float(v))
    return floors, ground


def holes(floors, ground, collide):
    """The cells whose floor nothing holds: { cell: (floor, what is under it) }."""
    out, held = {}, []
    for c, heights in floors.items():
        tops = solids(collide, *c) + [(-99, ground[c])]
        for v in heights:
            t = max([top for low, top in tops if low < v + 0.1 and top < v + 3.5] or [ground[c]])
            if t >= v - SUNK:
                held.append((c, v))
                continue
            near = (w for dx in range(-2, 3) for dy in range(-2, 3) for w in floors.get((c[0] + dx, c[1] + dy), ()))
            if not any(abs(w - t) < 0.7 for w in near):
                out[c] = (v, t)
    return out, held


def boxes(bad):
    """Greedy rectangles of the cells with floors within 0.25 of each other."""
    left, out = dict(bad), []
    while left:
        c = min(left, key=lambda k: (k[1], k[0]))
        level = left[c][0]

        def fits(cell):
            return cell in left and abs(left[cell][0] - level) < 0.25

        x1 = c[0]
        while fits((x1 + 1, c[1])):
            x1 += 1
        y1 = c[1]
        while all(fits((x, y1 + 1)) for x in range(c[0], x1 + 1)):
            y1 += 1
        cells = [(x, y) for x in range(c[0], x1 + 1) for y in range(c[1], y1 + 1)]
        top = min(left[k][0] for k in cells)
        low = min(left[k][1] for k in cells) - 0.5
        for k in cells:
            del left[k]
        out.append((c[0] - 0.5, x1 + 0.5, c[1] - 0.5, y1 + 0.5, math.floor(low * 4) / 4, math.floor(top * 20) / 20))
    return out


def box(b):
    return {'kind': 'box', 'x': [b[0], b[1]], 'y': [b[2], b[3]], 'z': [b[4], b[5]]}


def check(m):
    if not os.path.exists(m['glb']):
        return m, None, None
    floors, ground = walk(m)
    slabs = SLABS.get(m['model'], [])
    bad, _ = holes(floors, ground, m['collide'] + [box(b) for b in slabs])
    added = slabs + boxes(bad)
    bad, held = holes(floors, ground, m['collide'] + [box(b) for b in added])
    assert not bad, (m['id'], bad)
    return m, added, held


def num(v):
    text = ("%.2f" % v).rstrip("0").rstrip(".")
    return "0" if text == "-0" else text


def rows(held):
    """"y:x0-x1@height;..." of every second stud, runs of one height."""
    lines = collections.defaultdict(list)
    for (x, y), v in held:
        if x % 2 == 0 and y % 2 == 0:
            lines[y].append((round(v, 1), x))
    out = []
    for y in sorted(lines):
        runs = []
        for v, x in sorted(lines[y]):
            if runs and runs[-1][2] == v and runs[-1][1] == x - 2:
                runs[-1][1] = x
            else:
                runs.append([x, x, v])
        out.append('%d:%s' % (y, ';'.join('%d,%d,%s' % (a, b, num(v)) for a, b, v in runs)))
    return out


def main(folder):
    with tempfile.TemporaryDirectory() as tmp:
        dump = os.path.join(tmp, 'floors.json')
        subprocess.run(['lune', 'run', 'tools/town_floors.luau', dump], cwd=ROOT, check=True)
        models = json.load(open(dump))
    for m in models:
        m['glb'] = os.path.join(folder, m['model'] + '.glb')
        m['hide'] = list(m['hide'])
    data, spec = {}, []
    with Pool() as pool:
        for m, added, held in pool.imap(check, models):
            if added is None:
                print('no GLB:', m['model'])
                continue
            print('%-16s %6d studs of floor, %3d boxes added' % (m['id'], len(held), len(added)), flush=True)
            for b in added:
                if b not in data.setdefault(m['model'], []):
                    data[m['model']].append(b)
            spec.append((m['id'], rows(held)))
    head = '--!strict\n-- GENERATED by tools/kit/town_floors.py. Do not edit by hand: rerun the script.\n'
    with open(os.path.join(ROOT, 'src/shared/Data/Town/floors.luau'), 'w') as f:
        f.write(head)
        f.write('-- 2026-12-25: floors of the city\'s Blender models that had no solid of their own (by model, Blender units);\n')
        f.write('-- Data/Town adds them to the models\' `collide`, marked `floor`.\n\nreturn {\n')
        for model in sorted(k for k in data if data[k]):
            f.write('\t%s = {\n' % model)
            for b in data[model]:
                f.write('\t\t{ kind = "box", x = { %s, %s }, y = { %s, %s }, z = { %s, %s }, floor = true },\n'
                        % tuple(num(v) for v in b))
            f.write('\t},\n')
        f.write('}\n')
    with open(os.path.join(ROOT, 'tests/data/townfloors.luau'), 'w') as f:
        f.write(head)
        f.write('-- The floors a player walks on in the city\'s models and bridges, by place id: "y:x0,x1,height;..." every second\n')
        f.write('-- stud, Blender units (tests/townfloors.spec).\n\nreturn {\n')
        for place, lines in spec:
            f.write('\t%s = {\n%s\t},\n' % (place, ''.join('\t\t"%s",\n' % line for line in lines)))
        f.write('}\n')


if __name__ == '__main__':
    main(sys.argv[1])
