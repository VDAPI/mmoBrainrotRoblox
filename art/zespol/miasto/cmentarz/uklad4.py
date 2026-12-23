"""v4: the graveyard on the whole free ground by the cathedral (109 x 44.5 and an arm north). Frame: x east, y = -(z - CZ),
the gate at (0, -22). All sides run along the axes.
    python3 uklad4.py       -> checks (overlap, wall gaps, 5-stud walkways to every grave) and counts, a plan in /tmp/cmentarz
    python3 uklad4.py luau  -> the list in game coordinates
    python3 uklad4.py odstepy <repo with docs/miasto/tools> -> distances to the neighbours of the city plan"""
import math, os, random, sys
from shapely.geometry import Polygon, LineString, Point, box as sbox
from shapely import affinity

CX, CZ = -127.5, -109.5
S, N, W, E = -21.9, 21.9, -54.5, 54.5
AX0, AX1, AY, NE = 24.1, 37.5, 48.2, 20.0       # the arm's sides and top; the north edge east of it stands back from h062
OUT = [(W, S), (E, S), (E, NE), (AX1, NE), (AX1, AY), (AX0, AY), (AX0, N), (W, N)]      # counter-clockwise
GATE = 6.4
WALLT = 0.95                                    # the wall's plinth and coping reach this far off its line

# solid footprints (x0, y0, x1, y1) in the piece's own frame, front = -y
BOX = {'krypta': (-4.75, -5.05, 4.75, 4.85), 'aniol': (-3.0, -3.0, 3.0, 3.3), 'mauzoleum': (-6.0, -7.3, 6.0, 7.2), 'kolumbarium': (-4.1, -1.35, 4.1, 1.05),
       'drzewo': (-3.3, -3.3, 3.3, 3.3), 'latarnia': (-0.7, -0.7, 0.7, 0.7), 'plotek': (-2.8, -0.3, 2.8, 0.3), 'cis': (-1.9, -1.9, 1.9, 1.9),
       'grob': (-1.05, -1.9, 1.05, 1.9)}

PLAZA = [(0.0, 4.5, 7.0), (30.8, 41.8, 3.2), (-27.0, -6.5, 5.2)]
PATHS = [       # name, polyline, width
    ('aleja od bramy do kruka', [(0, S), (0.3, -12), (0, -1)], 6.4),
    ('aleja wschodnia do mauzoleum', [(6, 5), (14, 3.4), (24, 3.2), (32, 4.3), (39.2, 4.2)], 4.4),
    ('sciezka do krypty', [(-6, 4.4), (-15, 5.0), (-26, 3.2), (-36, 4.0), (-45.5, 9.0)], 3.4),
    ('aleja urn', [(30, 5), (30.8, 13), (30.2, 24), (30.8, 40)], 3.6),
    ('sciezka przez stara kwatere', [(-3, -9.5), (-10, -9.9), (-16, -8.6), (-22.0, -7.2)], 3.0),
    ('od drzewa do krypty', [(-31.8, -7.4), (-38, -9.2), (-44.6, -7.0), (-47.2, -0.6), (-45.8, 6)], 3.0),
    ('sciezka porzadnych rzedow', [(3, -14.3), (14, -14.4), (28, -14.2), (33.4, -12.2), (34.4, -7), (38.2, -5.4), (43, -6.2), (44, -9.3)], 2.4),
]


def fp(it):
    if it[0] in ('drzewo', 'cis'):
        return Point(it[1], it[2]).buffer(-BOX[it[0]][0])
    x0, y0, x1, y1 = BOX['grob' if it[0].startswith('grob') else it[0]]
    return affinity.translate(affinity.rotate(sbox(x0, y0, x1, y1), it[3], origin=(0, 0)), it[1], it[2])


def item(k, x, y, yaw=0.0, s=1.0, lean=(0.0, 0.0)):
    return (k, x, y, yaw, s, lean)


def walls():
    out = []
    for i, a in enumerate(OUT):
        b = OUT[(i + 1) % len(OUT)]
        L = math.dist(a, b)
        u = ((b[0] - a[0]) / L, (b[1] - a[1]) / L)
        yaw = math.degrees(math.atan2(u[1], u[0]))          # the piece's +Y (its niches) to the left of the edge = inside
        spans = [(0, L / 2 - GATE), (L / 2 + GATE, L)] if i == 0 else [(0, L)]
        for p, q in spans:
            n = max(1, round((q - p) / 10))
            for k in range(n):
                t = p + (q - p) * (k + 0.5) / n
                out.append(item('mur', a[0] + u[0] * t, a[1] + u[1] * t, yaw, (q - p) / n / 10))
        out.append(item('naroznik', *a))
    return out + [item('brama', 0.0, S)]


def fence(x0, y0, x1, y1, sides, gap):
    """Family plot: 5-stud pieces along its sides ('n', 's', 'w', 'e'), one left out at `gap` = (side, index)."""
    out = []
    for s in sides:
        a, b, yaw = {'s': ((x0, y0), (x1, y0), 0), 'n': ((x0, y1), (x1, y1), 180), 'w': ((x0, y0), (x0, y1), 90), 'e': ((x1, y0), (x1, y1), 270)}[s]
        L = math.dist(a, b)
        n = round(L / 5)
        assert abs(L - 5 * n) < 1e-6
        for k in range(n):
            if (s, k) != gap:
                t = (k + 0.5) / n
                out.append(item('plotek', a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t, yaw))
    return out


BIG = [item('aniol', 0, 4.5), item('krypta', -45.5, 14.3), item('mauzoleum', 46.3, 4.2, 270), item('drzewo', -27, -6.5, 12)]
URNS = [item('kolumbarium', AX0 + 2.1, 27.4, 90), item('kolumbarium', AX0 + 2.1, 37.6, 90), item('kolumbarium', AX1 - 2.1, 27.4, 270), item('kolumbarium', AX1 - 2.1, 37.6, 270),
        item('kolumbarium', (AX0 + AX1) / 2, AY - 2.1, 0)]
FENCES = fence(36.5, -20.0, 51.5, -10.0, 'wen', ('n', 1)) + fence(5.5, 10.5, 20.5, 20.5, 'wes', ('s', 1))
LAMPS = [item('latarnia', x, y) for x, y in ((-4.4, -15.5), (4.4, -10.5), (-4.4, -5.6), (22.6, 6.9), (37.2, 0.4), (37.2, 8.0), (26.0, 22.4), (35.6, 22.4), (26.0, 32.5), (35.6, 32.5),
                                          (-18.4, 1.3), (-34, 0.9), (-38.6, 8.4), (-17.4, -11.2), (-49.4, -5.6), (22.6, -0.1), (33.6, -17.2))]
YEWS = [item('cis', x, y, r, s) for x, y, r, s in ((51.0, 16.8, 10, 1.0), (-51.2, -18.6, 120, 1.1), (-37.4, 18.8, 176, 1.05), (-51.6, 3.2, 20, 0.95), (50.6, -5.6, 200, 0.9))]


def layout():
    rng = random.Random(int(os.environ.get('SEED', 29)))
    fixed = BIG + URNS + FENCES + LAMPS + YEWS
    solid = [fp(i) for i in fixed]
    roads = [LineString(p).buffer(w / 2, cap_style=2) for _, p, w in PATHS] + [Point(x, y).buffer(r) for x, y, r in PLAZA] + [Point(-27.0, -6.5).buffer(6.5)]
    inner = Polygon(OUT).buffer(-WALLT - 0.1, join_style=2)
    graves = []

    def ok(it, gap, road=1.1, keep=1.2):
        f = fp(it)
        return (inner.contains(f) and all(f.distance(s) > keep for s in solid) and all(f.distance(r) > road for r in roads)
                and all(f.distance(fp(g)) > gap for g in graves))
    kind = {'last': None}

    def pick(pool):
        k = rng.choice([v for v in pool if v != kind['last']])
        kind['last'] = k
        return 'grob_' + k
    # A: tidy rows of the south-east: one against the wall, two back to back
    for y, yaw in ((-18.5, 180), (-10.1, 0), (-5.5, 180)):
        for k in range(9):
            x = 7.3 + 3.2 * k
            it = item(pick('aaabbd'), x, y, yaw + rng.uniform(-1.5, 1.5))
            if ok(it, 0.6, 1.0) and (y, k) not in ((-18.5, 3),):
                graves.append(it)
    graves = [item('grob_a' if g[0] == 'grob_b' and k % 3 else g[0].replace('_b', '_c'), *g[1:]) for k, g in enumerate(graves)]      # orderly: no broken pillars here
    # B: families
    solid2, solid = solid, [s for i, s in zip(fixed, solid) if i[0] != 'plotek']
    for cx, y, yaw, ks in ((44.0, -17.4, 180, 'dcadb'), (13.0, 17.9, 0, 'baeba')):
        for k, x in enumerate((-5.7, -2.85, 0.0, 2.85, 5.7)):
            graves.append(item('grob_' + ks[k], cx + x, y, yaw + rng.uniform(-2, 2)))
    solid = solid2
    # C: the northern rows, foot to foot over a grass aisle
    for row, (y, yaw) in enumerate(((18.85, 0), (9.95, 180))):
        for k in range(-2, 8):
            it = item(pick('ccdea'), -8.6 - 3.7 * k + rng.uniform(-0.2, 0.2), y, yaw + rng.uniform(-2, 2))
            if ok(it, 0.7, 1.0) and (row, k) not in ((0, 3),):
                graves.append(it)
    for x in (39.6, 43.3, 47.0):
        graves.append(item(pick('cdbe'), x, 16.6, rng.uniform(-3, 3)))
    for x in (23.6, 26.8):
        graves.append(item(pick('ace'), x, 15.4 + (x - 23) * 0.2, rng.uniform(-3, 3)))
    # D: the old quarter round the tree: crooked, leaning, in loose knots; each must leave 5-stud walkways
    walk = Walk(fixed, graves)
    if 'SEED' not in os.environ:
        print('blocked before the old quarter:', walk.lost(walk.free, graves), file=sys.stderr)
    old = 0
    queue = [(x / 10, -18.7, 180) for x in range(-480, -50, 27)] + [(x / 10, -14.2, 180) for x in range(-478, -50, 29)] + [(x, -1.2, 0) for x in range(-24, -6, 3)] + [(x, -2.0, 180) for x in range(-43, -30, 3)]
    for t in range(14000):
        if queue:
            x, y, yaw = queue.pop(0)
            x, y, yaw = x + rng.uniform(-0.2, 0.2), y + rng.uniform(-0.3, 0.3), yaw + rng.uniform(-7, 7)
        near = [g for g in graves if g[1] < -5 and g[2] < 5]
        if t < 45:
            pass
        elif near and rng.random() < 0.75:            # grow a knot: next to a stone that stands there
            g = rng.choice(near)
            a = math.radians(g[3])
            s = rng.choice((-1, 1)) * rng.uniform(2.45, 2.9)
            d = rng.uniform(-0.6, 0.6)
            x, y, yaw = g[1] + s * math.cos(a) - d * math.sin(a), g[2] + s * math.sin(a) + d * math.cos(a), g[3] + rng.uniform(-11, 11)
        else:
            x, y = rng.uniform(-53, -5), rng.uniform(-21, 3)
            yaw = rng.choice((0, 0, 180)) + rng.uniform(-16, 16)
        it = item('grob_' + rng.choice('aabbcccee'), x, y, yaw, 1.0, (rng.uniform(-3, 3), rng.choice((-1, 1)) * rng.uniform(1.5, 5)))
        if y > 5 or not ok(it, 0.4, 0.9, 0.7):
            continue
        if walk.add(it):
            graves.append(it)
            old += 1
        if old >= 48:
            break
    return walls() + fixed + graves


class Walk:
    """Where a disc of 5 studs across can go (0.5-stud raster): the graves' feet must touch it and it must stay one."""
    R = 2.5

    def __init__(self, fixed, graves):
        import numpy as np
        self.np, self.h = np, 0.5
        self.xs, self.ys = np.arange(W, E + 0.1, self.h), np.arange(S - 4, AY + 0.1, self.h)
        self.X, self.Y = np.meshgrid(self.xs, self.ys)
        from shapely import contains_xy
        self.cxy = contains_xy
        in_ = contains_xy(Polygon(OUT).buffer(-WALLT, join_style=2), self.X, self.Y) | contains_xy(sbox(-3.1, S - 4, 3.1, S + 4), self.X, self.Y)
        self.free = in_
        for i in fixed + graves:
            self.free = self.free & ~contains_xy(fp(i), self.X, self.Y)
        self.graves = list(graves)

    def discs(self, free):
        from scipy.ndimage import distance_transform_edt, label
        ok = distance_transform_edt(self.np.pad(free, 1))[1:-1, 1:-1] * self.h >= self.R
        lab, _ = label(ok, self.np.ones((3, 3)))
        g = lab[int((-15 - self.ys[0]) / self.h), int((0 - self.xs[0]) / self.h)]
        assert g, 'the avenue itself is blocked'
        return distance_transform_edt(lab != g) * self.h

    def foot(self, it):
        a = math.radians(it[3])
        return it[1] + 1.9 * math.sin(a), it[2] - 1.9 * math.cos(a)

    def lost(self, free, graves):
        d = self.discs(free)
        out = []
        for it in graves:
            x, y = self.foot(it)
            if d[int(round((y - self.ys[0]) / self.h)), int(round((x - self.xs[0]) / self.h))] > self.R + (9.0 if it[5] != (0.0, 0.0) else 0.8):       # the old quarter stands closer
                out.append(it)
        return out

    def add(self, it):
        f = self.free & ~self.cxy(fp(it), self.X, self.Y)
        if self.lost(f, self.graves + [it]):
            return False
        self.free = f
        self.graves.append(it)
        return True


def check(L):
    solid = [i for i in L if i[0] not in ('mur', 'naroznik', 'brama')]
    F = [(i, fp(i)) for i in solid]
    inner = Polygon(OUT).buffer(-WALLT, join_style=2)
    for a, (i, f) in enumerate(F):
        assert inner.buffer(0.01).contains(f), ('in the wall', i)
        for j, g in F[a + 1:]:
            if i[0] == j[0] == 'plotek':
                continue
            assert not f.intersects(g), ('overlap', i, j)
        for (n, p, w) in PATHS:
            if i[0] not in ('mauzoleum', 'krypta', 'aniol') and LineString(p).buffer(w / 2, cap_style=2).intersects(f):
                raise SystemExit(f'{i} stands on "{n}"')
    ends = []
    for i in L:
        if i[0] == 'mur':
            a = math.radians(i[3])
            ends += [(i[1] + e * 5 * i[4] * math.cos(a), i[2] + e * 5 * i[4] * math.sin(a)) for e in (-1, 1)]
    stops = OUT + [(-GATE, S), (GATE, S)]
    assert not [e for k, e in enumerate(ends) if not any(math.dist(e, f) < 0.01 for m, f in enumerate(ends + stops) if m != k)], 'gap in the wall'
    w = Walk([i for i in solid if not i[0].startswith('grob')], [i for i in solid if i[0].startswith('grob')])
    lost = w.lost(w.free, w.graves)
    d = w.discs(w.free)
    for k in ('krypta', 'mauzoleum', 'kolumbarium', 'aniol', 'drzewo'):
        for i in solid:
            if i[0] == k:
                a, q = math.radians(i[3]), -BOX[k][1]
                x, y = i[1] + q * math.sin(a), i[2] - q * math.cos(a)
                r = d[int(round((y - w.ys[0]) / w.h)), int(round((x - w.xs[0]) / w.h))]
                assert r <= w.R + 0.8, ('no 5-stud way to', i, r)
    from collections import Counter
    c = Counter(i[0] for i in L)
    print('graves', sum(v for k, v in c.items() if k.startswith('grob')), dict(sorted(c.items())))
    print('area', round(Polygon(OUT).area), 'was', 72 * 40, '; graves without a 5-stud way:', len(lost), *lost)
    for n, p, wd in PATHS:          # 5 studs clear along every path
        ln = LineString(p)
        for k in range(1, int(ln.length)):
            q = ln.interpolate(k)
            r = d[int(round((q.y - w.ys[0]) / w.h)), int(round((q.x - w.xs[0]) / w.h))]
            assert r <= 0.75 or k > ln.length - 3 or k < 3, ('narrow path', n, q, r)
    return w


def plan(L, w, path='/tmp/cmentarz/plan4.png'):
    import matplotlib
    matplotlib.use('Agg')
    import matplotlib.pyplot as plt
    fig, ax = plt.subplots(figsize=(15, 10))
    ax.contourf(w.X, w.Y, (w.discs(w.free) <= w.R).astype(float), levels=[0.5, 2], colors=['#dfe8d8'])
    for _, p, wd in PATHS:
        ax.fill(*LineString(p).buffer(wd / 2, cap_style=2).exterior.xy, color='#c9b48a', alpha=.7)
    for x, y, r in PLAZA:
        ax.fill(*Point(x, y).buffer(r).exterior.xy, color='#c9b48a', alpha=.7)
    ax.plot(*Polygon(OUT).exterior.xy, 'k', lw=3)
    for i in L:
        if i[0] not in ('mur', 'naroznik', 'brama'):
            ax.fill(*fp(i).exterior.xy, color={'g': '#777', 'l': 'orange', 'c': 'green', 'd': 'darkgreen'}.get(i[0][0], '#a55'))
            if i[0].startswith('grob'):
                ax.plot(*w.foot(i), 'r.', ms=3)
    ax.set_aspect('equal')
    plt.savefig(path, dpi=75, bbox_inches='tight')


def game(x, y):
    return CX + x, CZ - y


def odstepy(repo):
    import os
    sys.path.insert(0, os.path.join(repo, 'docs/miasto/tools'))
    import plan as P
    me = Polygon([game(*p) for p in OUT]).buffer(1.06, join_style=2)        # with the corner posts' plinths
    near = [('ulica ' + s['id'], P.street_poly(s)) for s in P.STREETS] + [('plac ' + str(i), Polygon(s['poly'])) for i, s in enumerate(P.SQUARES)] + [('woda', P.WATER_POLY)]
    near += [('dom ' + l['id'], P.rect_poly(l['x'], l['z'], l['w'], l['d'], l['rot'])) for l in P.LOTS]
    near += [('teren ' + m['id'], m['grid_poly']) for m in P.MODELS] + [('model ' + m['id'], m['box_poly']) for m in P.MODELS]
    near += [('npc ' + k, Point(v[0], v[1])) for k, v in P.NPCS.items()]
    for d, n in sorted((me.distance(g), n) for n, g in near)[:14]:
        print(f'{d:6.2f}  {n}')
    h = [P.height_at(*game(x, y)) for x in range(-54, 55, 3) for y in range(-22, 50, 3) if Polygon(OUT).contains(Point(x, y))]
    print('ground', min(h), max(h))


if __name__ == '__main__':
    if len(sys.argv) > 2:
        odstepy(sys.argv[2])
    elif len(sys.argv) > 1:
        for n, x, y, r, s, l in layout():
            gx, gz = game(x, y)
            t = f'\t{{ "{n}", {gx:.1f}, {gz:.1f}, {r % 360:.0f} }},'
            print(t + (f' -- span {s * 10:.2f}' if n == 'mur' else f' -- lean {l[0]:.1f}, {l[1]:.1f}' if l != (0.0, 0.0) else ''))
    else:
        import os
        os.makedirs('/tmp/cmentarz', exist_ok=True)
        L = layout()
        plan(L, Walk([i for i in L if i[0] not in ('mur', 'naroznik', 'brama')], []))
        check(L)
