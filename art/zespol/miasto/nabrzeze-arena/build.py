"""Small groups between the buildings (miasto.nabrzeze-arena, R31): the fishermen's corner on the quay, the stall before
the arena, the wall of trophy shields.

    python3 build.py [--ver v2] [--only market,stall,shields] [--render market_1,market_1d,...] [--samples 14] [--no-glb]

1 Blender unit = 1 stud, Z up, front = -Y, pivot = centre of the base on the ground. GLB is Y up. One mesh per
material, `nab_<model>_<part>__<Roblox material>`, colour in the material, no textures, no lights; root = the game's name,
plus the 1-stud marker cube `<name>__ref`. Geometry kit and palette: ../rynek-zycie/build.py and ../rynek-zycie2/build.py."""
import os, sys
HERE = os.path.dirname(os.path.abspath(__file__))
KIT = open(os.path.join(HERE, '../rynek-zycie/build.py')).read()
KIT2 = open(os.path.join(HERE, '../rynek-zycie2/build.py')).read()
cut = lambda a, b, k=KIT: k[k.index(a):k.index(b)]
exec(compile(KIT[:KIT.index('# =============================================================================================== (a)')], 'kit', 'exec'))
exec(compile(cut('def flame(', 'def fire_basket('), 'kit1', 'exec'))
exec(compile(cut('def bench(', 'def wheel(', KIT2) + cut('def keg(', 'BREW = ', KIT2).replace("'zelazo'", "'belki'"), 'kit2', 'exec'))
VER = arg('--ver', 'v3')
for k_, v_ in {  # this round's own colours
        'siec': ('Fabric', '#7F7355', 0.97),
        'ryba': ('SmoothPlastic', '#8297A0', 0.45),
        'szkarlat': ('Fabric', '#8A3530', 0.95),
        'kamien': ('Slate', '#8E8C88', 0.93),
        'kamien_ciemny': ('Slate', '#5E5C59', 0.95)}.items():
    COL[k_] = v_
    MATS[k_] = material(k_, v_[1], v_[2])


def both(m, pts):
    P = [Vector(p) for p in pts]
    o = (P[1] - P[0]).cross(P[2] - P[0]).normalized() * 0.008
    raw(m, [p + o for p in P], [list(range(len(P)))])
    raw(m, [p - o for p in P], [list(range(len(P)))[::-1]])


def coil(x, y, z, r, turns, m='siec', n=9, th=0.3):
    """A rope laid in rings, each a little off the last, round a deep hollow."""
    R = lambda q, zz: [(x + q * math.cos(2 * PI * i / n), y + q * math.sin(2 * PI * i / n), zz) for i in range(n)]
    for k in range(turns):
        rr, z0 = r * (1 - 0.06 * k), z + k * th * 0.86
        lathe(m, n, [(rr - 0.1, z0), (rr, z0 + th * 0.3), (rr, z0 + th * 0.7), (rr - 0.1, z0 + th)], x + rng.uniform(-0.05, 0.05), y + rng.uniform(-0.05, 0.05), no_ends, a0=0)
    zt = z + turns * th * 0.86 + 0.03
    q = r * (1 - 0.06 * turns)
    raw(m, R(q, zt) + R(q - 0.3, zt - 0.02), [[i, (i + 1) % n, n + (i + 1) % n, n + i] for i in range(n)])
    raw('belki', R(q - 0.3, zt - 0.02) + R(q - 0.36, z + 0.1), [[i, (i + 1) % n, n + (i + 1) % n, n + i] for i in range(n)] + [list(range(n, 2 * n))])


def basket(x, y, z, r, h, n=8, m='deski', band='deski_stare', fill=None):
    lathe(m, n, [(r * 0.78, z), (r, z + h)], x, y, no_ends)
    lathe(band, n, [(r * 0.9 + 0.03, z + h * 0.42), (r * 0.94 + 0.03, z + h * 0.58)], x, y, no_ends)
    lathe(band, n, [(r + 0.02, z + h - 0.13), (r + 0.09, z + h - 0.02), (r - 0.04, z + h + 0.03)], x, y, no_ends)
    if fill:
        lathe(fill, n, [(r * 0.95, z + h * 0.86), (0, z + h * 1.02)], x, y)


def fish(p, d, L=1.1, roll=0.0, m='ryba'):
    """A fat spindle with a forked tail, from the nose along d, lying on its side."""
    d = Vector(d).normalized()
    q = Vector((1, 0, 0)).rotation_difference(d).to_matrix().to_4x4()
    with at(Matrix.Translation(p) @ q @ Matrix.Rotation(roll, 4, 'X')):
        ring = lambda x, w, h: [(x * L, w * L * a, h * L * b) for a, b in ((-1, 0), (0, -1), (1, 0), (0, 1))]
        loft(m, [ring(0.0, 0.05, 0.03), ring(0.3, 0.17, 0.09), ring(0.8, 0.035, 0.03)], lambda n, c: abs(n.x) > 0.97)
        both(m, [(0.76 * L, 0, 0), (1.05 * L, -0.2 * L, 0), (0.95 * L, 0, 0), (1.05 * L, 0.2 * L, 0)])


def oar(p, q, m='deski', paint='szkarlat'):
    """From the grip p on the ground to the blade's tip q."""
    p, q = Vector(p), Vector(q)
    a = p.lerp(q, 0.66)
    rod(m, [p, a], 0.095, 5)
    t = (q - p).normalized()
    s = t.cross(Vector((0, 1, 0))).normalized()
    u = s.cross(t)
    ring = lambda c, w, h: [c + s * w * i + u * h * j for i, j in ((-1, -1), (1, -1), (1, 1), (-1, 1))]
    b = p.lerp(q, 0.935)     # v3: only the tip painted
    loft(m, [ring(a, 0.1, 0.09), ring(p.lerp(q, 0.76), 0.3, 0.06), ring(b, 0.32, 0.05)], lambda n, c: n.dot(t) > 0.95)
    loft(paint, [ring(b, 0.32, 0.05), ring(p.lerp(q, 0.975), 0.32, 0.045), ring(q, 0.22, 0.04)], lambda n, c: n.dot(t) < -0.95)


def gull(x, y, z, yaw):
    with at(x, y, z, yaw):
        oct_ = lambda xx, w, z0, z1: [(xx, 0, z0), (xx, w, (z0 + z1) / 2), (xx, 0, z1), (xx, -w, (z0 + z1) / 2)]
        loft('plotno', [oct_(-0.62, 0.05, 0.34, 0.42), oct_(-0.1, 0.24, 0.16, 0.62), oct_(0.3, 0.17, 0.3, 0.74), oct_(0.42, 0.13, 0.62, 0.98), oct_(0.6, 0.05, 0.74, 0.86)])
        for s in (-1, 1):       # folded wings, a dark tip
            both('ryba', [(0.22, s * 0.25, 0.56), (-0.15, s * 0.29, 0.62), (-0.2, s * 0.29, 0.32)])
            both('belki', [(-0.15, s * 0.29, 0.62), (-0.82, s * 0.09, 0.46), (-0.2, s * 0.29, 0.32)])
            beam('belki', (0.0, s * 0.08, 0), (0.02, s * 0.08, 0.22), 0.05, 0.05, ends=False)
        loft('belki', [oct_(0.57, 0.05, 0.75, 0.83)], None, tip=(0.82, 0, 0.74))


# =============================================================================================== (a) the quay's corner
def net_span(P, Q, n, rows, sag, drop, belly, m='siec', w=0.05):
    """Meshes of a net between the pile tops P and Q: a head rope with floats, diamonds, bellying out and torn low edge."""
    P, Q = Vector(P), Vector(Q)
    out = (Q - P).cross(Vector((0, 0, 1))).normalized()
    if out.y > 0:
        out = -out
    def pt(i, j):
        u, v = i / n, j / rows
        c = P.lerp(Q, u) - Vector((0, 0, sag * 4 * u * (1 - u)))
        hem = 1 + 0.12 * math.sin(u * 7.0)
        return c - Vector((0, 0, drop * v * hem)) + out * belly * math.sin(PI * min(1, v * 0.8)) * (0.35 + math.sin(PI * u))
    for j in range(rows):
        for i in range(n + 1):
            if (i + j) % 2:
                continue
            for d in (-1, 1):
                if 0 <= i + d <= n:
                    a, b = pt(i, j), pt(i + d, j + 1)
                    s = Vector((w, 0, 0))
                    both(m, [a - s, b - s, b + s, a + s])
    rod('siec', [pt(i, 0) for i in range(0, n + 1, 2)], 0.075, 4)
    return pt


def pile(x, y, h, r=0.34, lean=(0, 0)):
    n = 7
    ring = lambda k, z, rr: [(x + lean[0] * k + rr * math.cos(2 * PI * i / n) * j, y + lean[1] * k + rr * math.sin(2 * PI * i / n) * j, z) for i in range(n) for j in (1 + 0.08 * ((i * 5) % 3 - 1),)]
    loft('belki', [ring(0, 0, r * 1.18), ring(0.5, h * 0.5, r), ring(1, h, r * 0.92)], down)
    lathe('siec', n, [(r * 0.98, h - 0.72), (r * 1.22, h - 0.55), (r * 0.98, h - 0.38)], x + lean[0], y + lean[1], no_ends)


def market():
    # three low piles on the left, the net hung to dry with nothing before it
    top = [(-5.2, 1.7, 4.5), (-2.2, 2.3, 4.7), (1.2, 2.45, 4.25)]
    for (x, y, h), l in zip(top, ((-0.12, 0.05), (0.05, 0.1), (0.14, 0))):
        pile(x - l[0], y - l[1], h, lean=l)
    for a, b, bl in ((0, 1, 0.6), (1, 2, 0.5)):
        P, Q = (Vector((x, y - 0.3, h - 0.55)) for x, y, h in (top[a], top[b]))
        pt = net_span(P, Q, 12, 6, 0.4, 3.0 if a == 0 else 2.6, bl, w=0.045)
        for i in (3, 6, 9):     # floats on the head rope
            c = pt(i, 0)
            lathe('szkarlat', 6, [(0.12, c.z - 0.2), (0.24, c.z), (0.12, c.z + 0.2)], c.x, c.y, None)
    gull(top[0][0], top[0][1], 4.5, 2.75)
    lantern(top[1][0], top[1][1], 4.68, 1.05)
    # the counter: heavy boards over two casks, a strip of sailcloth
    for x, m in ((0.9, 'deski_stare'), (3.25, 'deski')):
        barrel(x, -0.95, 0, 1.02, 8, m, 'belki')
    for k in range(3):
        e = rng.uniform(-0.12, 0.12)
        box('deski', -0.12 + e, 4.2 + e, -1.82 + k * 0.6 + 0.02, -1.22 + k * 0.6 - 0.02, 2.55, 2.75 + rng.uniform(0, 0.03), True, jt=0.03)
    ys = ((-1.94, 1.75), (-1.9, 2.8), (-0.05, 2.8), (0.04, 2.2))
    V = [(x + (0.05 if j % 2 else -0.04), y, z + (0.12 if i == 0 and j in (0, 3) else 0)) for i, x in enumerate((1.55, 2.65)) for j, (y, z) in enumerate(ys)]
    for j in range(3):
        both('plotno', [V[k] for k in (j, 4 + j, 5 + j, 1 + j)])
    for p, a, L in (((1.72, -0.35, 2.88), -1.45, 1.2), ((2.08, -0.25, 2.88), -1.6, 1.25), ((2.45, -0.35, 2.88), -1.72, 1.2)):
        fish(p, (math.cos(a), math.sin(a), 0), L)
    # baskets of fish: two on the counter, one on the ground
    for x, y, z, r, h, seed in ((0.75, -0.95, 2.76, 0.76, 0.75, 1), (3.45, -0.95, 2.76, 0.78, 0.8, 2), (-4.35, -0.6, 0, 0.85, 1.05, 3)):
        basket(x, y, z, r, h, fill='ryba')
        R = random.Random(seed)
        for i in range(5):
            a = 2 * PI * i / 5 + R.uniform(-0.3, 0.3)
            s = R.choice((-1, 1))
            c = Vector((x, y, z + h + 0.05)) + Vector((math.cos(a), math.sin(a), 0)) * r * 0.45
            d = Vector((math.cos(a + s * 0.7), math.sin(a + s * 0.7), R.uniform(0.15, 0.5)))
            fish(c - d * 0.45, d, R.uniform(1.05, 1.25), R.uniform(-0.6, 0.6))
    # the crates at the end of the counter, the oars leaning on them, a cask behind
    crate(5.05, 0.5, 0, 1.6, 1.75, 1.55, 0.05)
    crate(5.0, 0.3, 1.7, 1.4, 1.5, 1.2, -0.1, 'deski_stare')
    barrel(3.35, 1.55, 0, 1.0, 8, 'deski', 'belki', yaw=0.3)
    oar((4.7, -1.5, 0.04), (4.62, 0.4, 5.85))
    oar((5.65, -1.35, 0.04), (5.35, 0.35, 5.45), 'deski_stare')

    # the coil before the net, its free end running out
    coil(-1.55, -0.75, 0, 0.95, 3)
    rod('siec', [(-2.1, -1.35, 0.1), (-2.8, -1.75, 0.1), (-3.4, -1.5, 0.1), (-3.8, -1.95, 0.1)], 0.12, 4)


# =============================================================================================== shields and arms
def outline(kind, s=1.0):
    if kind == 'round':
        P = [(math.cos(PI / 12 + 2 * PI * i / 12), math.sin(PI / 12 + 2 * PI * i / 12)) for i in range(12)]
    elif kind == 'oval':
        P = [(0.74 * math.cos(PI / 10 + 2 * PI * i / 10), 1.12 * math.sin(PI / 10 + 2 * PI * i / 10)) for i in range(10)]
    elif kind == 'heater':
        P = [(-0.88, 0.95), (-0.92, 0.1), (-0.62, -0.62), (0, -1.15), (0.62, -0.62), (0.92, 0.1), (0.88, 0.95), (0, 0.85)]
    elif kind == 'kite':
        P = [(-0.62, 0.95), (-0.8, 0.55), (-0.6, -0.4), (0, -1.55), (0.6, -0.4), (0.8, 0.55), (0.62, 0.95), (0, 1.15)]
    else:       # the tall one with cut corners
        P = [(-0.5, 1.2), (-0.78, 0.9), (-0.78, -0.9), (-0.5, -1.2), (0.5, -1.2), (0.78, -0.9), (0.78, 0.9), (0.5, 1.2)]
    return [(a * s, b * s) for a, b in P]


def shield(kind, field, rim, s=1.0, charge=None, dmg=False):
    """At the local frame, its back on y = 0, front to -Y: a rim, a bevelled field, the charge raised on it."""
    P = outline(kind, s)
    prism(rim, P, -0.13 * s, 0, back)
    k = lambda f, y: [(a * f, y, b * f) for a, b in P]
    loft(field, [k(0.86, -0.1 * s), k(0.72, -0.24 * s)], back)
    y0, y1 = -0.31 * s, -0.22 * s
    if charge:
        charge(s, y0, y1)
    if dmg:         # two old cuts
        for a, b, L in ((-0.25, 0.5, 0.4), (0.2, 0.45, 0.3)):
            prism('zelazo', [(a * s, b * s), ((a + L) * s, (b - L * 1.2) * s), ((a + L - 0.06) * s, (b - L * 1.2 - 0.02) * s), ((a - 0.05) * s, (b - 0.03) * s)], y0 + 0.02, y1, back)


poly = lambda m, pts, s, y0, y1: prism(m, [(a * s, b * s) for a, b in pts], y0, y1, back)


def ch_crown(m):
    return lambda s, y0, y1: poly(m, [(-0.42, -0.32), (0.42, -0.32), (0.54, 0.34), (0.24, 0.04), (0, 0.46), (-0.24, 0.04), (-0.54, 0.34)], s, y0, y1)


def ch_moon(m):
    a = [(0.5 * math.cos(math.radians(t)), 0.5 * math.sin(math.radians(t))) for t in range(50, 311, 37)]
    b = [(0.2 + 0.38 * math.cos(math.radians(t)), 0.38 * math.sin(math.radians(t))) for t in range(285, 74, -42)]
    return lambda s, y0, y1: poly(m, a + b, s, y0, y1)


def ch_claw(m):
    def f(s, y0, y1):
        for i in (-1, 0, 1):
            d, e = i * 0.3, 0.08 if i else 0.18
            poly(m, [(d + 0.22, 0.45 + e), (d + 0.09, 0.0), (d - 0.2, -0.5 - e), (d - 0.08, 0.05)], s, y0, y1)
    return f


def ch_sun(m, core=None):
    def f(s, y0, y1):
        P = [((0.58 if i % 2 == 0 else 0.3) * math.sin(PI * i / 7), (0.58 if i % 2 == 0 else 0.3) * math.cos(PI * i / 7)) for i in range(14)]
        poly(m, P, s, y0, y1)
        with at(Matrix.Rotation(PI / 2, 4, 'X')):       # the boss
            lathe(core or m, 7, [(0.24 * s, -y0 - 0.02), (0.17 * s, -y0 + 0.13 * s), (0, -y0 + 0.2 * s)])
    return f


def ch_chevrons(m, n=2):
    def f(s, y0, y1):
        for i in range(n):
            z = 0.42 - i * 0.5
            w = 0.52 - i * 0.1
            poly(m, [(-w, z - 0.42), (0, z), (w, z - 0.42), (w, z - 0.2), (0, z + 0.22), (-w, z - 0.2)], s, y0, y1)
    return f


def ch_boss(m):
    def f(s, y0, y1):
        with at(Matrix.Rotation(PI / 2, 4, 'X')):
            lathe(m, 8, [(0.36 * s, -y1), (0.3 * s, -y0 + 0.06 * s), (0.14 * s, -y0 + 0.2 * s), (0, -y0 + 0.32 * s)])
    return f


def ch_bend(m, x=0.66):
    return lambda s, y0, y1: poly(m, [(-x, 0.62), (-x + 0.3, 0.78), (x - 0.02, -0.38), (x - 0.24, -0.62)], s, y0, y1)


def sword(p, d, L, yaw=0.0):
    """A wooden practice sword standing hilt down in the cask: the guard, bent up towards the blade, rests at the rim."""
    d = Vector(d).normalized()
    q = Vector((0, 0, 1)).rotation_difference(d).to_matrix().to_4x4()
    with at(Matrix.Translation(p) @ q @ Matrix.Rotation(yaw, 4, 'Z')):
        ring = lambda w, z: [(-w, 0, z), (0, -0.075, z), (w, 0, z), (0, 0.075, z)]
        loft('deski', [ring(0.17, 0), ring(0.09, L * 0.86)], no_ends, tip=(0, 0, L))
        prism('belki', [(-0.36, 0.2), (-0.3, -0.02), (0.3, -0.02), (0.36, 0.2), (0.16, 0.13), (-0.16, 0.13)], -0.1, 0.1)


# =============================================================================================== (b) the arena's stall
def stall():
    X0, X1, YF, YB, ZF, ZB = -5.45, 1.2, -0.9, 2.55, 6.95, 8.5
    for x in (X0, X1):
        for y, h in ((YF, ZF), (YB, ZB)):
            box('belki', x - 0.34, x + 0.34, y - 0.34, y + 0.34, 0, 0.42, jt=0.03)
            beam('belki', (x, y, 0.4), (x, y, h), 0.4, 0.4, w1=0.34, d1=0.34, ends=False)
        beam('belki', (x, YF - 0.1, ZF - 0.12), (x, YB + 0.1, ZB - 0.12), 0.26, 0.3)
    for y, h in ((YF, ZF), (YB, ZB)):
        beam('belki', (X0 - 0.35, y, h), (X1 + 0.35, y, h), 0.32, 0.34)
    n = 9
    cols = ['szkarlat' if i % 2 == 0 else 'plotno' for i in range(n)]
    prof = [(YB + 0.45, ZB - 0.4), (YB, ZB + 0.28), (0.8, 7.85), (YF - 0.1, ZF + 0.26), (YF - 1.15, ZF - 0.35)]
    def fn(u, v):
        k = v * (len(prof) - 1)
        i = min(int(k), len(prof) - 2)
        a, b, t = prof[i], prof[i + 1], k - i
        return (X0 - 0.45 + (X1 - X0 + 0.9) * u, a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t)
    cloth(fn, cols, len(prof) - 1)
    y, z = prof[-1]
    valance(cols, (X0 - 0.45, y, z + 0.02), (X1 + 0.45, y, z + 0.02), 0.85, 'point')
    # the back boarding, the shields for sale on it
    for i in range(7):
        a = X0 + 0.18 + i * (X1 - X0 - 0.36) / 7
        box('deski_stare' if i % 3 else 'belki', a - 0.02, a + (X1 - X0 - 0.36) / 7 + 0.02, YB - 0.1 - 0.05 * (i % 2), YB + 0.06, 0.05, 6.3 + rng.uniform(-0.15, 0.1), True)
    for x, z, kind, f, r, s, ch in ((-4.3, 4.65, 'heater', 'granat', 'zloto', 0.92, ch_moon('plotno')), (-2.12, 4.8, 'round', 'szkarlat', 'zloto', 0.98, ch_sun('zloto')),
                                    (0.05, 4.75, 'kite', 'plotno', 'zloto', 0.86, ch_claw('belki'))):
        with at(x, YB - 0.14, z):
            shield(kind, f, r, s, ch)
    # the counter
    C0, C1, CZ = X0 + 0.45, X1 - 0.45, 3.0
    for k in range(2):
        e = rng.uniform(-0.06, 0.06)
        box('deski', C0 - 0.15 + e, C1 + 0.15 + e, -1.55 + k * 0.72, -0.85 + k * 0.72, CZ - 0.2, CZ + rng.uniform(-0.01, 0.03), True)
    w = (C1 - C0) / 7
    for i in range(7):
        box('deski_stare' if i % 3 else 'deski', C0 + i * w + 0.01, C0 + (i + 1) * w - 0.01, -1.3 + 0.03 * (i % 2), -1.14, 0.04, CZ - 0.2, drop=down)
    for x in (C0 + 0.1, C1 - 0.1):
        box('belki', x - 0.16, x + 0.16, -1.36, -0.2, 0, CZ - 0.18, drop=down)
    # a runner of red cloth with a gilt hem and a crown on the counter's front
    for m, z0, z1 in (('szkarlat', 1.1, CZ + 0.07), ('zloto', 0.92, 1.1)):
        box(m, -3.12, -1.12, -1.64, -1.56 if z0 < 1.1 else -1.5, z0, z1, True)
    with at(-2.12, -1.56, 1.95):
        ch_crown('zloto')(0.85, -0.16, 0)
    # souvenirs: three little shields leaning on a stand, the mugs, a small cask with a tap
    beam('belki', (-0.85, -0.6, CZ + 0.4), (0.8, -0.6, CZ + 0.4), 0.14, 0.7, up=(0, 0.3, 1))
    for i, (kind, f, ch) in enumerate((('round', 'granat', ch_boss('zloto')), ('heater', 'szkarlat', None), ('round', 'plotno', ch_boss('szkarlat')))):
        with at(Matrix.Translation((-0.62 + i * 0.66, -0.98, CZ + 0.42)) @ Matrix.Rotation(-0.35, 4, 'X')):
            shield(kind, f, 'zloto', 0.37, ch)
    for a, b, s in ((-4.7, -1.2, 1.05), (-4.1, -0.75, 1.05), (-3.6, -1.25, 1.05)):
        cup(a, b, CZ, rng.uniform(0, 6), 'deski', 'plotno', s)
    # stores behind the boarding, two pennants over the back posts
    for x, z, m in ((-4.2, 0.0, 'deski'), (-2.75, 0.0, 'deski_stare'), (-3.45, 1.15, 'deski')):
        keg(x, YB + 0.72, z, 0.68, 0, m, L=0.72)
    crate(-0.6, YB + 0.75, 0, 1.7, 1.15, 1.35, 0.05, 'deski_stare')
    for x, m in ((X0, 'szkarlat'), (X1, 'granat')):
        beam('belki', (x, YB, ZB), (x, YB, ZB + 2.0), 0.16, 0.16, w1=0.1, d1=0.1)
        lathe('zloto', 5, [(0.1, ZB + 1.95), (0.17, ZB + 2.12), (0, ZB + 2.4)], x, YB)
        V = [(x + 0.05, YB, ZB + 1.85), (x + 0.05, YB, ZB + 0.95), (x + 0.8, YB - 0.16, ZB + 1.05), (x + 0.8, YB - 0.16, ZB + 1.72), (x + 1.55, YB + 0.05, ZB + 1.35)]
        both(m, [V[0], V[1], V[2], V[3]]), both(m, [V[3], V[2], V[4]])
    wall_lantern(X0, YF - 0.19, 4.3, 1.0), wall_lantern(X1, YF - 0.19, 4.3, 1.0)
    # a cask of wooden swords, hilts down
    bx, by = 2.2, -1.75
    barrel(bx, by, 0, 0.92, 8, 'deski', 'belki', open_='belki')
    for i in range(6):
        a = 2 * PI * i / 5 + 0.3
        r = 0.42 if i else 0.0
        d = (0.27 * math.cos(a) * (i > 0), 0.27 * math.sin(a) * (i > 0), 1)
        sword((bx + r * math.cos(a), by + r * math.sin(a), 2.52 + (0.2 if not i else 0)), d, 2.15 + 0.4 * ((i * 3) % 4) / 3, 0.5 * math.cos(a))
    # the betting board
    with at(4.22, 0.5, 0, -0.16):
        for s in (-1, 1):
            box('belki', s * 1.33 - 0.27, s * 1.33 + 0.27, -0.45, 0.45, 0, 0.3)
            beam('belki', (s * 1.33, 0, 0.2), (s * 1.33, 0, 5.8), 0.3, 0.3, w1=0.26, d1=0.26)
        for k in range(4):
            box('belki' if k < 2 else 'deski', -1.24, 1.24, -0.09, 0.09, 1.8 + k * 0.92, 2.7 + k * 0.92, True)
        for s in (-1, 1):
            beam('deski_stare', (-1.62, s * 0.55, 5.6), (1.62, s * 0.55, 5.6), 0.13, 1.0, up=(0, -s, 0.75))
        for i, (f, ch) in enumerate((('szkarlat', ch_crown('zloto')), ('granat', ch_moon('plotno')), ('plotno', ch_claw('belki')))):
            with at(-0.8 + i * 0.8, -0.1, 4.58):
                shield('heater', f, 'zloto', 0.42, ch)
        for i, c in enumerate((5, 2, 4)):         # chalk tallies in two rows
            for j in range(c):
                x = -1.1 + i * 0.8 + (j % 3) * 0.2
                z = 2.95 - (j // 3) * 0.75
                raw('plotno', [(x, -0.11, z), (x + 0.1, -0.11, z), (x + 0.13, -0.11, z + 0.55), (x + 0.03, -0.11, z + 0.55)], [[0, 1, 2, 3]])
    # benches: a free way between them to the counter
    bench(-4.2, -3.1, 0.14, 3.0), bench(4.2, -2.95, -0.1, 3.0, m='deski_stare')
    cup(-5.0, -3.2, 1.5, 1.0, 'deski', 'zloto', 0.9)


# =============================================================================================== (c) the trophy wall
def fire_bowl(x, y, z):
    """An iron bowl on a short foot, embers, flames."""
    lathe('zelazo', 7, [(0.42, z), (0.2, z + 0.2), (0.24, z + 0.34), (0.68, z + 0.66), (0.72, z + 0.84), (0.6, z + 0.84)], x, y)
    lathe('zar', 7, [(0.6, z + 0.8), (0.4, z + 1.0)], x, y)
    flame(x, y, z + 0.9, 0.85)


def shields():
    # plinth, the piers, a dark core, courses of blocks through the whole thickness, the coping stepped up in the middle
    box('kamien_ciemny', -3.4, 3.4, -0.95, 0.95, 0, 0.55, jt=0.05)
    box('kamien_ciemny', -3.2, 3.2, -0.42, 0.42, 0.5, 4.2)
    TOP = lambda x: 4.55 if abs(x) < 1.5 else 3.85
    zs = [0.55, 1.42, 2.22, 3.05, 3.85]
    for c in range(4):
        x = -3.2
        first = True
        while x < 3.19:
            L = rng.uniform(1.0, 1.7) if not first else (0.8 if c % 2 else 1.5)
            first = False
            if 3.2 - x - L < 0.7:
                L = 3.2 - x
            d = 0.55 + rng.uniform(-0.05, 0.05)
            m = 'kamien_ciemny' if rng.random() < 0.28 else 'kamien'
            loft(m, [rect(x + 0.03, x + L - 0.03, -d, d, zs[c] + 0.03), rect(x + 0.05, x + L - 0.05, -d + 0.04, d - 0.04, zs[c + 1] - 0.03)], down)
            x += L
    box('kamien', -1.45, 1.45, -0.55, 0.55, 3.85, 4.5, jt=0.03)
    for a, b, z in ((-3.25, -1.5, 3.85), (1.5, 3.25, 3.85), (-1.7, 1.7, 4.5)):
        loft('kamien_ciemny', [rect(a, b, -0.75, 0.75, z), rect(a, b, -0.75, 0.75, z + 0.2), rect(a + 0.12, b - 0.12, -0.4, 0.4, z + 0.45)], None)
    for s in (-1, 1):
        x = s * 3.8
        loft('kamien_ciemny', [rect(x - 0.7, x + 0.7, -0.85, 0.85, 0), rect(x - 0.68, x + 0.68, -0.82, 0.82, 0.6)], down)
        for k in range(3):
            e = 0.04 * (k % 2)
            box('kamien', x - 0.6 + e, x + 0.6 - e, -0.7 + e, 0.7 - e, 0.6 + k * 0.72, 1.3 + k * 0.72, jt=0.025)
        loft('kamien_ciemny', [rect(x - 0.7, x + 0.7, -0.8, 0.8, 2.75), rect(x - 0.7, x + 0.7, -0.8, 0.8, 3.0)], None)
        fire_bowl(x, 0, 3.0)
    # five shields, no two alike
    for x, z, kind, f, r, s, ch, tilt, dmg in (
            (0, 3.05, 'round', 'szkarlat', 'zloto', 1.16, ch_sun('zloto'), 0, False),
            (-1.72, 2.5, 'kite', 'granat', 'plotno', 0.86, ch_chevrons('zloto'), 0.08, False),
            (1.76, 2.55, 'tall', 'plotno', 'zelazo', 0.84, ch_claw('granat'), -0.06, False),
            (-2.72, 1.55, 'oval', 'szkarlat', 'zelazo', 0.6, ch_boss('zloto'), -0.1, False),
            (2.68, 1.5, 'heater', 'granat', 'zloto', 0.54, ch_bend('plotno'), 0.08, False)):
        with at(Matrix.Translation((x, -0.6, z)) @ Matrix.Rotation(tilt, 4, 'Y')):
            shield(kind, f, r, s, ch, dmg)
    # an iron plate in a gilt frame, a gilt lozenge on it for each of the five
    box('zloto', -1.0, 1.0, -0.68, -0.5, 0.8, 1.56, True, back)
    box('zelazo', -0.9, 0.9, -0.71, -0.6, 0.9, 1.46, True, back)
    for k in range(5):
        x, q = (k - 2) * 0.34, 0.2 if k == 2 else 0.14
        prism('zloto', [(x - q * 0.75, 1.18), (x, 1.18 - q), (x + q * 0.75, 1.18), (x, 1.18 + q)], -0.75, -0.7, back)
    # the back: a hanging of red cloth with the crown
    with at(0, 0, 0, PI):
        for m, z0, z1 in (('zloto', 3.5, 3.72), ('szkarlat', 1.5, 3.5), ('zloto', 1.28, 1.5)):
            box(m, -1.05, 1.05, -0.68, -0.5, z0, z1, True, back)
        with at(0, -0.6, 2.5):
            ch_crown('zloto')(1.05, -0.17, 0)


# ======================================================================================================= objects
exec(compile(cut('def flush(', "ALL = {'ogrodek'").replace("'ryz_", "'nab_").replace('tris > 3500 or len(per) > 8', 'tris > LIMIT[short]'), 'kit3', 'exec'))
LIMIT = {'market': 2600, 'stall': 2800, 'shields': 1600}
ALL = {'market': (market, 'city_quay_market_01'), 'stall': (stall, 'city_arena_stall_01'), 'shields': (shields, 'city_arena_shields_01')}
MODELS = {}
for k_ in (arg('--only') or ','.join(ALL)).split(','):
    rng.seed(31)
    ALL[k_][0]()
    MODELS[k_] = flush(ALL[k_][1], k_)
    if '--no-glb' not in sys.argv:
        bpy.ops.mesh.primitive_cube_add(size=1, location=(0, 0, 0.5))
        ref = bpy.context.active_object
        ref.name = ref.data.name = ALL[k_][1] + '__ref'
        bpy.ops.object.select_all(action='DESELECT')
        for o in (MODELS[k_], *MODELS[k_].children, ref):
            o.select_set(True)
        bpy.ops.export_scene.gltf(filepath=os.path.join(HERE, '%s_%s.glb' % (VER, k_)), use_selection=True, export_format='GLB',
                                  export_yup=True, export_apply=True)
        bpy.data.objects.remove(ref)
if SHOTS:
    exec(compile(open(os.path.join(HERE, 'scena.py')).read(), 'scena.py', 'exec'))
