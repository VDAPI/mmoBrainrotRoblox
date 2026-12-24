"""The five bridges of the city's plan B (miasto R06, 2026-12-16; art miasto.mosty v02, branch zespol/miasto/mosty-v1,
art/zespol/miasto/mosty/v02.glb; R07: v03 on zespol/miasto/mosty-v3, Most Kupiecki without
its stalls). Writes src/shared/Data/Town/BridgeModels.luau: per bridge of Data/Town/city.luau
`bridges` (by its id) the kit model, its box, the deck's profile and walkable half width, the invisible collision
(pitched deck slabs + boxes of everything else), the lights (the GLB's `<node>_light_NN` empties) and the Mill's
water wheel (its axle point; the wheel turns about Blender Y). Util/TownModels.placeBridges places them.

The GLBs for Import 3D and the colours (Data/KitColors) come from tools/kit/town_models.py (KIT, `name=<glb>`):

    python3 tools/kit/town_models.py --glb <out> city_bridge_merchant_01=<v03.glb> ... (all five)
    python3 tools/kit/bridge_models.py <v03.glb> [--out src/shared/Data/Town/BridgeModels.luau]

Blender units and axes of each bridge (WPISY.md): +X east along the bridge (the plan's local +Z end, its `y2`), +Y
north, z up, the pivot the bridge's middle on the water (z = 0).

Collision: the deck's top follows `deck` (the profile below, checked against the model's centre line) as pitched
slabs over |y| <= `half`; every other solid column of the model (CELL x CELL, ray cast through the meshes that collide)
becomes boxes: over the deck strip only what stands higher than the deck (parapets, statues, stalls, the gate), outside
it everything from 2 under the deck up (parapets, bays, benches); where the masonry reaches the water a box from the
bed to 2.5 over the water (piers: a swimmer goes round them, under the arches).
"""
import math
import os
import sys

import bpy
from mathutils import Vector
from mathutils.bvhtree import BVHTree

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
_argv = sys.argv
sys.argv = [sys.argv[0]]  # town_models reads its own arguments on import: none here
import collide_merge  # noqa: E402
import town_models as tm  # noqa: E402

sys.argv = _argv
args = sys.argv[1:]


def arg(name, default=None):
    return args[args.index(name) + 1] if name in args else default


GLB = [a for a in args if a.endswith('.glb')][0]
OUT = arg('--out', os.path.join(HERE, '..', '..', 'src', 'shared', 'Data', 'Town', 'BridgeModels.luau'))

CELL = 0.5
DEEP = -3.5  # under the models' bottom (-3)
LOW_TOP = 2.5  # the boxes of the masonry in the water reach this over it
COVER = 0.6  # a column top this close to the deck is the deck (the slab carries it)
UNDER = 2.0  # outside the deck strip the boxes start this far under the deck
CAP = 10.0  # nothing collides higher than this over the deck
SLAB = 1.2  # the deck slabs' thickness
SKIP = ('lantern', 'cloth', 'canvas', 'soot', 'moss', 'anim_', 'apple', 'grain', 'sack', 'crystal', 'rune', 'banner')


def poly(pts):
    def f(x):
        if x <= pts[0][0]:
            return pts[0][1]
        for (x0, z0), (x1, z1) in zip(pts, pts[1:]):
            if x <= x1:
                return z0 + (z1 - z0) * (x - x0) / (x1 - x0)
        return pts[-1][1]
    return f


def mage_top(x):
    # build.py mage(): the shore's landing, the arch of five spans to 20, four steps up to the rock (22)
    if x <= -28.0:
        return 14.0
    if x <= 22.0:
        t = (x + 28.0) / 50.0
        return 14.0 + 6.0 * (3 * t * t - 2 * t ** 3) + 1.1 * math.sin(math.pi * t)
    if x <= 26.0:
        return 20.0 + 2.0 * (x - 22.0) / 4.0
    return 22.0


# plan id -> model, deck profile (Blender x -> deck top; None: sampled from the model's centre line), stairs ranges
# (x0, x1) where the slab runs over the steps' noses (the centre line check skips them)
BRIDGES = [
    ('mostKupiecki', 'city_bridge_merchant_01', None, []),
    ('mostKrolewski', 'city_bridge_royal_01', [(-28, 14), (-14, 14), (18, 7.5), (28, 4)], [(18, 28)]),
    ('mostZamkowy', 'city_bridge_castle_01', [(-33, 14), (-22, 14), (33, 4)], []),
    ('mostMlynski', 'city_bridge_mill_01', [(-36, 5), (-25, 6.5), (25, 6.5), (36, 3)], []),
]
# 2026-12-24: the Mage's Bridge v4 (12 wide, city_bridge_mage_02) is its own GLB; its entry, with collision laid by hand
# (build.py --collide: the arches stay open for swimmers), is copied from here
READY = [os.path.join(HERE, '..', '..', 'art', 'zespol', 'miasto', 'most-maga', 'v5_kolizje.txt')]
# 2026-12-17 (owner: the Cloth Hall's back door led to nothing): the Cloth Bridge from the Isle's tip to Zamkowa is
# the Merchants' Bridge again (same span 44, width 18, ends 4 / 3), sharing its model
ALIASES = [('mostSukienniczy', 'mostKupiecki')]


def simplify(pts, tol):
    """Douglas-Peucker on [(x, z)]."""
    if len(pts) < 3:
        return pts
    (x0, z0), (x1, z1) = pts[0], pts[-1]
    best, at = -1, 0
    for i in range(1, len(pts) - 1):
        x, z = pts[i]
        d = abs(z - (z0 + (z1 - z0) * (x - x0) / (x1 - x0)))
        if d > best:
            best, at = d, i
    if best <= tol:
        return [pts[0], pts[-1]]
    return simplify(pts[:at + 1], tol)[:-1] + simplify(pts[at:], tol)


def load():
    objs = tm.import_glb(GLB)
    roots = {o.name: o for o in bpy.data.objects if o.parent is None and o.type == 'EMPTY'}
    return roots


def node(root):
    """The bridge's meshes and empties in its own frame (the root's translation taken off)."""
    off = root.matrix_world.translation.copy()
    meshes = [c for c in root.children_recursive if c.type == 'MESH']
    empties = [c for c in root.children_recursive if c.type == 'EMPTY']
    return off, meshes, empties


def bvh_of(meshes, off):
    verts, polys = [], []
    for ob in meshes:
        mw = ob.matrix_world
        b = len(verts)
        verts.extend(mw @ v.co - off for v in ob.data.vertices)
        polys.extend([b + i for i in p.vertices] for p in ob.data.polygons)
    return BVHTree.FromPolygons(verts, polys, all_triangles=False, epsilon=0.0)


def box_of(meshes, off):
    lo, hi = [1e9] * 3, [-1e9] * 3
    for ob in meshes:
        mw = ob.matrix_world
        for v in ob.data.vertices:
            p = mw @ v.co - off
            for i in range(3):
                lo[i] = min(lo[i], p[i])
                hi[i] = max(hi[i], p[i])
    return lo, hi


def centre_floor(bvh, x, top, deck_guess):
    """The deck at the centre line: the run top nearest the guess (median of three lines)."""
    vals = []
    for y in (-1.0, 0.0, 1.0):
        runs = tm.column(bvh, x, y, top, DEEP)
        tops = [t for b, t in runs]
        if tops:
            vals.append(min(tops, key=lambda t: abs(t - deck_guess)))
    vals.sort()
    return vals[len(vals) // 2] if vals else None


def q(v, step=0.25, up=False, down=False):
    if up:
        return math.ceil(v / step - 1e-6) * step
    if down:
        return math.floor(v / step + 1e-6) * step
    return round(v / step) * step


def merge(cells):
    """cells {(i, j): [(b, t)]} -> boxes (greedy rectangles of equal (b, t))."""
    by = {}
    for k, runs in cells.items():
        for r in runs:
            by.setdefault(r, set()).add(k)
    out = []
    for (b, t), s in by.items():
        while s:
            i0, j0 = min(s)
            i1 = i0
            while (i1 + 1, j0) in s:
                i1 += 1
            j1 = j0
            while all((i, j1 + 1) in s for i in range(i0, i1 + 1)):
                j1 += 1
            for i in range(i0, i1 + 1):
                for j in range(j0, j1 + 1):
                    s.discard((i, j))
            out.append({'x': (i0 * CELL, (i1 + 1) * CELL), 'y': (j0 * CELL, (j1 + 1) * CELL), 'z': (b, t)})
    out.sort(key=lambda c: (c['z'][0], c['x'][0], c['y'][0]))
    return out


def bridge(pid, name, spec, stairs, root):
    off, meshes, empties = node(root)
    tm.flip_lone_tiles(meshes)  # the Mage's slabs (as the exported GLB)
    lo, hi = box_of(meshes, off)
    solid = [m for m in meshes if tm.material_of(m.name) not in tm.NOCOLLIDE_MATERIALS
             and not any(w in m.name for w in SKIP)]
    bvh = bvh_of(solid, off)
    top = hi[2] + 1
    x0, x1 = lo[0], hi[0]
    # the deck profile
    if spec is None:
        pts, guess = [], None
        x = x0
        while x <= x1 + 1e-6:
            g = centre_floor(bvh, min(max(x, x0 + 0.05), x1 - 0.05), top, guess if guess is not None else 5.0)
            if g is not None:
                pts.append((round(x, 2), g))
                guess = g
            x += 0.5
        deck_pts = simplify(pts, 0.1)
    elif spec == 'mage':
        deck_pts = simplify([(x0 + i * 0.5, mage_top(x0 + i * 0.5)) for i in range(int((x1 - x0) / 0.5) + 1)], 0.06)
    else:
        deck_pts = [(float(a), float(b)) for a, b in spec]
    deck_pts = [(round(x, 2), round(z, 2)) for x, z in deck_pts]
    deck = poly(deck_pts)
    # check against the centre line
    worst, worst_x = 0.0, None
    x = x0 + 0.25
    while x < x1:
        if not any(a <= x <= b for a, b in stairs):
            g = centre_floor(bvh, x, top, deck(x))
            if g is not None and abs(g - deck(x)) > worst:
                worst, worst_x = abs(g - deck(x)), x
        x += 0.5
    # the walkable half width: from the centre out while the column's top is the deck and nothing stands on it
    def clear(x, y):
        d = deck(x)
        runs = tm.column(bvh, x, y, top, DEEP)
        on = any(abs(t - d) <= COVER for b, t in runs)
        block = any(b < d + 2.5 and t > d + COVER for b, t in runs)
        return on and not block

    widths = []
    x = x0 + 1.0
    while x < x1 - 1.0:
        w = []
        for sgn in (-1, 1):
            y = 0.0
            while y < 15 and clear(x, sgn * (y + 0.25)):
                y += 0.25
            w.append(y)
        widths.append(min(w))
        x += 1.0
    med = sorted(widths)[len(widths) // 2]
    half = max(1.0, min(w for w in widths if w >= 0.75 * med) - 0.25)
    # collision columns
    i0, i1 = int(math.floor(lo[0] / CELL)), int(math.ceil(hi[0] / CELL))
    j0, j1 = int(math.floor(lo[1] / CELL)), int(math.ceil(hi[1] / CELL))
    cells = {}
    walls = {}  # outside the strip: (i, j) -> (deck, the top of what stands on or under the deck)
    for i in range(i0, i1):
        for j in range(j0, j1):
            cx, cy = (i + 0.5) * CELL, (j + 0.5) * CELL
            d = deck(min(max(cx, x0), x1))
            inside = abs(cy) <= half and x0 <= cx <= x1
            out = set()
            wall = None
            for b, t in tm.column(bvh, cx, cy, top, DEEP):
                t = min(t, d + CAP)
                if b <= 0.5 and t > 0:
                    out.add((q(DEEP), q(min(t, LOW_TOP), up=True)))
                if inside:
                    if t <= d + COVER:
                        continue
                    lo_z = max(b, d - 0.5)
                elif b < d + 2.5:
                    if t >= d - UNDER:
                        wall = max(wall or t, t)
                    continue
                else:
                    lo_z = b  # hanging over the deck's side (a stall's roof, the wheel's shelter)
                if t - lo_z >= 0.2:
                    out.add((q(lo_z, 1.0, down=True), q(t, 0.5, up=True)))
            if wall is not None:
                walls[(i, j)] = (d, wall)
            if out:
                cells[(i, j)] = out
    # the walls: a balustrade's gaps (balusters 0.85 apart) close to one wall (each top spreads one cell along x)
    for (i, j), (d, t) in walls.items():
        for di in (-1, 0, 1):
            n = walls.get((i + di, j))
            if n and n[1] > d + COVER:
                t = max(t, n[1])
        # a top near the deck is walked on (0.25); a higher one is a wall or a ledge (0.5 up)
        top_q = q(t) if t <= d + COVER else q(t, 0.5, up=True)
        bottom = q(d - UNDER, 1.0, down=True)
        if top_q - bottom >= 0.25:
            cells.setdefault((i, j), set()).add((bottom, top_q))
    cells = {k: sorted(v) for k, v in cells.items()}
    boxes = merge(cells)
    # a small piece in the air (a lantern's bracket, a chain) stays out
    kept = []
    for c in boxes:
        area = (c['x'][1] - c['x'][0]) * (c['y'][1] - c['y'][0])
        mid = (c['x'][0] + c['x'][1]) / 2
        if area < 1.0 and c['z'][0] > deck(min(max(mid, x0), x1)) + 1.0:
            continue
        kept.append(c)
    # 2026-12-23 (miasto-plynnosc): the same solid in fewer boxes
    kept = collide_merge.merge([dict(c, kind='box') for c in kept])
    # no hole: wherever the model's deck is (its top within COVER of the profile), the collision carries a foot there
    holes = 0
    x = x0 + 0.25
    while x < x1:
        d = deck(x)
        y = -med - 1.0
        while y <= med + 1.0:
            visual = any(abs(t - d) <= COVER for b, t in tm.column(bvh, x, y, top, DEEP))
            if visual and abs(y) > half + 0.3:
                ok = any(c['x'][0] <= x <= c['x'][1] and c['y'][0] <= y <= c['y'][1] and c['z'][1] >= d - COVER
                         for c in kept)
                holes += 0 if ok else 1
            y += 0.5
        x += 0.5
    slabs = []
    for (ax, az), (bx, bz) in zip(deck_pts, deck_pts[1:]):
        slabs.append({'a': (ax, az), 'b': (bx, bz), 'y': (-half - 0.3, half + 0.3)})
    lights = []
    for e in sorted(empties, key=lambda e: e.name):
        if '_light_' not in e.name:
            continue
        p = e.matrix_world.translation - off
        col = e.get('color', '#FFBA6E')
        lights.append({'p': (p.x, p.y, p.z), 'range': float(e.get('range', 20)),
                       'brightness': float(e.get('brightness', 2.2)), 'color': col.upper()})
    wheel = None
    for e in empties:
        if e.name.endswith('_anim_wheel'):
            p = e.matrix_world.translation - off
            wm = [m for m in meshes if '_anim_wheel' in m.name]
            wlo, whi = box_of(wm, off)
            ext = [whi[k] - wlo[k] for k in range(3)]
            axis = 'xyz'[ext.index(min(ext))]
            assert axis == 'y', 'the wheel turns about Blender Y (WPISY)'
            wheel = {'p': (p.x, p.y, p.z), 'r': max(ext) / 2}
    print('BRIDGE %s %s box %s..%s deck %d pts (check %.2f at %s) half %.2f boxes %d (of %d) slabs %d lights %d holes %d%s' % (
        pid, name, [round(v, 2) for v in lo], [round(v, 2) for v in hi], len(deck_pts), worst, worst_x, half,
        len(kept), len(boxes), len(slabs), len(lights), holes, ' wheel %s' % (wheel,) if wheel else ''))
    assert holes == 0, 'the deck of %s has %d cells without collision' % (name, holes)
    assert worst <= 0.35, 'the deck profile of %s leaves the model at x = %s (%.2f)' % (name, worst_x, worst)
    # 2026-12-24: exact where a figure stands, the rest within the tolerances of collide_merge.loosen
    ways = [{'kind': 'slab', 'x': tuple(sorted((s['a'][0], s['b'][0]))), 'y': s['y'],
             'z': tuple(sorted((s['a'][1], s['b'][1])))} for s in slabs]
    kept = [c for c in collide_merge.loosen(kept + ways) if c['kind'] == 'box']
    return {'id': pid, 'model': name, 'box': (lo, hi), 'deck': deck_pts, 'half': half, 'boxes': kept, 'slabs': slabs,
            'lights': lights, 'wheel': wheel}


def write(items):
    n, v = tm.num, tm.vec
    lines = ['--!strict',
             '-- GENERATED by tools/kit/bridge_models.py from art miasto.mosty v03 (v03.glb). Do not edit by hand: rerun',
             '-- the script. The bridges of Data/Town/city.luau `bridges` by id, in Blender units and axes (x east along',
             '-- the bridge = the plan\'s local +Z end, y north, z up; the origin the bridge\'s middle on the water). The',
             '-- meaning of every field: Data/Town/Types (TownBridgeModel); placed by Util/TownModels.placeBridges.',
             '',
             'local Types = require("./Types")',
             '',
             'local models: { [string]: Types.TownBridgeModel } = {']
    for it in items:
        lo, hi = it['box']
        lines.append('\t%s = {' % it['id'])
        lines.append('\t\tmodel = "%s",' % it['model'])
        lines.append('\t\tbox = { min = %s, max = %s },' % (v(lo), v(hi)))
        lines.append('\t\thalf = %s,' % n(it['half']))
        lines.append('\t\tdeck = {')
        lines.extend('\t\t\t%s,' % v(p) for p in it['deck'])
        lines.append('\t\t},')
        w = it['wheel']
        lines.append('\t\twheel = %s,' % ('{ p = %s, r = %s }' % (v(w['p']), n(w['r'])) if w else 'nil'))
        lines.append('\t\tlights = {')
        for l in it['lights']:
            lines.append('\t\t\t{ p = %s, range = %s, brightness = %s, color = "%s" },' % (
                v(l['p']), n(l['range']), n(l['brightness']), l['color']))
        lines.append('\t\t},')
        lines.append('\t\tcollide = {')
        for s in it['slabs']:
            lines.append('\t\t\t{ kind = "slab", a = %s, b = %s, y = %s, t = %s },' % (v(s['a']), v(s['b']), v(s['y']),
                                                                                    n(SLAB)))
        for c in it['boxes']:
            lines.append('\t\t\t{ kind = "box", x = %s, y = %s, z = %s },' % (v(c['x']), v(c['y']), v(c['z'])))
        lines.append('\t\t} :: { any },')
        lines.append('\t},')
    for path in READY:
        lines.extend(l for l in open(path).read().rstrip('\n').split('\n') if not l.startswith('--'))
    lines.append('}')
    for alias, of in ALIASES:
        lines.append('models.%s = models.%s' % (alias, of))
    lines.append('')
    lines.append('return models')
    with open(OUT, 'w') as f:
        f.write('\n'.join(lines) + '\n')
    print('DATA', OUT)


roots = load()
write([bridge(pid, name, spec, stairs, roots[name]) for pid, name, spec, stairs in BRIDGES])
