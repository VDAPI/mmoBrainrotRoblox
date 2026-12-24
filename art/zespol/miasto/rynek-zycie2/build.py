"""Rynek: life on the great square, part two (miasto.rynek-zycie2, R28), v2: the bard's stage with its listeners' benches,
the open-air flower shop, the cider wagon.

    python3 build.py [--only bard,flowers,cider] [--render bard_1,bard_1d,...] [--samples 24] [--threads 4] [--no-glb]

1 Blender unit = 1 stud, Z up, front = -Y, pivot = centre of the base on the ground. GLB is Y up. One mesh per
material, `ryz_<model>_<part>__<Roblox material>`, colour in the material, no textures, no lights; root = the game's name,
plus the 1-stud marker cube `<name>__ref`. The geometry kit and the palette are the ones of ../rynek-zycie/build.py."""
import os, sys
HERE = os.path.dirname(os.path.abspath(__file__))
KIT = open(os.path.join(HERE, '../rynek-zycie/build.py')).read()
cut = lambda a, b: KIT[KIT.index(a):KIT.index(b)]
exec(compile(KIT[:KIT.index('# =============================================================================================== (a)')], 'kit', 'exec'))
exec(compile(cut('def pleats(', 'def herold():'), 'kit2', 'exec'))
for k_, v_ in {  # this round's own colours
        'zielen': ('Fabric', '#3A5638', 0.95),
        'ochra': ('Fabric', '#8A6234', 0.95),
        'glina': ('SmoothPlastic', '#8E4438', 0.85),
        'wrzos': ('SmoothPlastic', '#604A74', 0.85)}.items():
    COL[k_] = v_
    MATS[k_] = material(k_, v_[1], v_[2])


def bench(x, y, yaw, L, h=1.5, m='deski', leg='belki'):
    """A low heavy bench of two uneven planks on splayed trestle feet."""
    with at(x, y, 0, yaw):
        for s in (-1, 1):
            e = rng.uniform(-0.1, 0.1)
            box(m, -L / 2 + e, L / 2 + e, *sorted((s * 0.02, s * 0.56)), h - 0.22, h + rng.uniform(-0.02, 0.03), True, jt=0.025)
        for s in (-1, 1):
            xx = s * (L / 2 - 0.55)
            loft(leg, [rect(xx - 0.15, xx + 0.15, -k, k, z) for k, z in ((0.56, 0), (0.28, h * 0.5), (0.46, h - 0.2))], no_ends)
        beam(leg, (-L / 2 + 0.55, 0, h * 0.5), (L / 2 - 0.55, 0, h * 0.5), 0.16, 0.24, ends=False)


def cup(x, y, z, yaw=0.0, m='plotno', top='ochra', s=1.0):
    with at(x, y, z, yaw):
        lathe(m, 5, [(0.27 * s, 0), (0.22 * s, 0.52 * s)], drop=no_ends)
        wood = m == 'deski'         # wooden ones: a broad low golden top, a dark handle
        lathe(top, 5, [((0.25 if wood else 0.225) * s, (0.47 if wood else 0.5) * s), (0, 0.6 * s)])
        beam('belki' if wood else m, (0.32 * s, 0, 0.1 * s), (0.32 * s, 0, 0.42 * s), 0.09 * s, 0.22 * s, drop=lambda q, c: q.z < -0.9 or q.x < -0.9)


def wheel(x, y, z, r, spokes, side, iron='zelazo', n=10):
    """In the xz plane: the iron tyre on the felloes, spokes and the hub (it sticks out on `side`)."""
    w = 0.17
    ring = lambda rr, yy: [(rr * math.cos(2 * PI * i / n), yy, rr * math.sin(2 * PI * i / n)) for i in range(n)]
    with at(x, y, z):
        V = ring(r, -w) + ring(r, w) + ring(r - 0.34, -w) + ring(r - 0.34, w)
        raw(iron, V, [[i, n + i, n + (i + 1) % n, (i + 1) % n] for i in range(n)])
        raw('belki', V, [f for i in range(n) for j in ((i + 1) % n,) for f in
                         ([2 * n + i, 2 * n + j, 3 * n + j, 3 * n + i], [i, j, 2 * n + j, 2 * n + i], [n + j, n + i, 3 * n + i, 3 * n + j])])
        for i in range(spokes):
            a = 2 * PI * i / spokes + 0.2
            beam('deski', (0.2 * math.cos(a), 0, 0.2 * math.sin(a)), ((r - 0.3) * math.cos(a), 0, (r - 0.3) * math.sin(a)), 0.15, 0.17, up=(0, 1, 0), ends=False)
        rs = [[(rr * math.cos(2 * PI * i / 6), side * yy, rr * math.sin(2 * PI * i / 6)) for i in range(6)] for yy, rr in ((-0.24, 0.34), (0.38, 0.27))]
        loft('belki', rs, lambda q, c, s=side: q.y * s < -0.9)


def fan(m, pts, two=False):
    raw(m, pts, [list(range(len(pts)))])
    if two:         # its own vertices: a face on the same ones is lost in the export
        raw(m, pts, [list(range(len(pts)))[::-1]])


# =============================================================================================== (a) the bard's stage
def lute(x, y, z, yaw):
    """Leaning back on a low A stand: a pear body with a pale board, the neck, the peg box bent back."""
    with at(Matrix.Translation((x, y, z)) @ Matrix.Rotation(yaw, 4, 'Z') @ Matrix.Rotation(-0.2, 4, 'X')):
        half = [(0.0, 0.0), (0.42, 0.08), (0.74, 0.42), (0.78, 0.86), (0.56, 1.36), (0.24, 1.8)]
        out = half + [(-a, b) for a, b in half[:0:-1]]
        ring = lambda k, yy: [(a * k, yy, 0.8 + (b - 0.8) * k) for a, b in out]
        loft('belki', [ring(1.0, 0.0), ring(0.92, 0.3), ring(0.55, 0.55)], lambda q, c: q.y < -0.9)
        fan('zloto', [(a * 0.98, -0.02, 0.8 + (b - 0.8) * 0.98) for a, b in out])
        rose = [(0.24 * math.cos(2 * PI * i / 8), -0.04, 1.02 + 0.24 * math.sin(2 * PI * i / 8)) for i in range(8)]
        fan('belki', rose)
        box('belki', -0.3, 0.3, -0.1, 0, 0.34, 0.46, True)
        loft('deski_stare', [rect(-0.17, 0.17, -0.07, 0.16, 1.5), rect(-0.12, 0.12, -0.07, 0.1, 3.0)], down)
        for a in (-0.09, 0.0, 0.09):    # strings
            fan('plotno', [(a * 1.5 - 0.014, -0.11, 0.44), (a * 1.5 + 0.014, -0.11, 0.44), (a + 0.012, -0.085, 2.98), (a - 0.012, -0.085, 2.98)])
        beam('belki', (0, 0.02, 2.95), (0, 0.62, 3.4), 0.3, 0.2, w1=0.2)
        for i in range(3):      # pegs: short, on alternate sides
            s = -1 if i % 2 else 1
            c = Vector((0, 0.16 + i * 0.16, 3.06 + i * 0.12))
            beam('zloto', c + Vector((s * 0.1, 0, 0)), c + Vector((s * 0.3, 0, 0.03)), 0.08, 0.08)
    with at(x, y, z, yaw):      # the stand: two feet, a lip, a back prop
        for s in (-1, 1):
            beam('deski_stare', (s * 0.62, -0.42, 0.0), (s * 0.2, 0.78, 2.0), 0.14, 0.14)
            beam('deski_stare', (s * 0.45, 0.05, 0.02), (s * 0.45, -0.5, 0.1), 0.14, 0.2)


def curtain_edge(x0, x1, y, z0, z1, n, amp, w=0.3):
    """A gilt border `w` wide down the open edge of a `pleats(..., pull=-1)` curtain, lying on its last fold, both sides."""
    rows = []
    for z, g, k in ((z1, 0, 1), (z0 + (z1 - z0) * 0.32, 0.55, 0.6), (z0 + 0.4, 0.4, 1), (z0, 0.38, 1)):
        a, b = (Vector((x0 + (x1 - x0) * i / n * (1 - g), y + (amp if i % 2 else -amp) * k, z)) for i in (n, n - 1))
        rows.append((a, a.lerp(b, min(1.0, w / (b - a).length)), a - b))
    for s in (1, -1):
        V = []
        for a, b, d in rows:
            o = Vector((-d.y, d.x, 0)).normalized() * 0.025 * s
            V += [a + o + d.normalized() * 0.02, b + o]
        raw('zloto', V, [[2 * k, 2 * k + 1, 2 * k + 3, 2 * k + 2][::-s] for k in range(3)])


def bard():
    CY, ZT = 1.75, 1.1
    R8 = 4.65
    oct_ = lambda r, z, c=(0, CY): [(c[0] + r * math.cos(PI / 8 + i * PI / 4), c[1] + r * math.sin(PI / 8 + i * PI / 4), z) for i in range(8)]
    ap = R8 * math.cos(PI / 8)
    def reach(x):           # half depth of the octagon at x
        x = abs(x)
        t = R8 * math.sin(PI / 8)
        return ap if x <= t else ap - (x - t)
    # the stage: a dark core, old boards round it, uneven planks on top cut to the octagon
    loft('belki', [oct_(R8 - 0.3, 0), oct_(R8 - 0.3, ZT - 0.25)], no_ends)
    for i in range(8):
        a, b = (Vector(oct_(R8 - 0.2, 0)[j % 8]) for j in (i, i + 1))
        o = Vector(((a + b) / 2 - Vector((0, CY, 0)))).normalized() * 0.1
        for k in range(3):
            p, q = a.lerp(b, k / 3 + 0.012), a.lerp(b, (k + 1) / 3 - 0.012)
            zz, oo = ZT - 0.2 + rng.uniform(-0.05, 0), o * rng.uniform(0.6, 1.2)
            loft('deski_stare' if (i + k) % 3 else 'belki', [[tuple(v + Vector((0, 0, z))) for v in (p - o, q - o, q + oo, p + oo)] for z in (0, zz)], down)
    n = 9
    xs = [-ap + 2 * ap * i / n for i in range(n + 1)]
    for i in range(n):
        x0, x1 = xs[i] + 0.025, xs[i + 1] - 0.025
        e0, e1 = rng.uniform(-0.02, 0.1), rng.uniform(-0.02, 0.1)
        z = ZT + rng.uniform(-0.035, 0.03)
        pts = [(x0, CY - reach(x0) - e0), (x1, CY - reach(x1) - e0), (x1, CY + reach(x1) + e1), (x0, CY + reach(x0) + e1)]
        if i == 3:          # the worn one: its front end is split and broken off over the dark carcass
            f = pts[0][1]
            pts[1:1] = [(x0 + 0.2, f), (x0 + 0.27, f + 0.34), (x0 + 0.44, f + 0.2), (x0 + 0.55, f + 0.5), (x0 + 0.72, f + 0.12)]
            raw('belki', [(a, b, ZT - 0.21) for a, b in ((x0, f + 0.06), (x1, f + 0.06), (x1, f + 0.8), (x0, f + 0.8))], [[0, 1, 2, 3]])
        loft('deski_stare' if i in (1, 4, 6, 8) else 'deski', [[(a, b, zz) for a, b in pts] for zz in (ZT - 0.22, z)])
    # one broad step
    box('belki', -1.5, 1.5, CY - ap - 0.75, CY - ap + 0.1, 0, 0.4)
    for k in range(2):
        box('deski', -1.7 + rng.uniform(-0.06, 0.06), 1.7 + rng.uniform(-0.06, 0.06), CY - ap - 0.92 + k * 0.45, CY - ap - 0.5 + k * 0.45, 0.38, 0.56 + 0.02 * k, True)
    # four posts, plates, braces, rafters running out to the eaves
    P, EZ, TZ = 2.72, 8.0, 12.2
    RE = 5.05
    posts = [(-P, CY - P), (P, CY - P), (P, CY + P), (-P, CY + P)]
    for x, y in posts:
        box('belki', x - 0.4, x + 0.4, y - 0.4, y + 0.4, ZT - 0.02, ZT + 0.5, jt=0.03)
        beam('belki', (x, y, ZT), (x, y, EZ + 0.35), 0.44, 0.44, w1=0.38, d1=0.38, ends=False)
        s = RE * math.cos(PI / 8) / math.hypot(P, P) * 0.97
        beam('belki', (x * s, CY + (y - CY) * s, EZ - 0.12), (0, CY, TZ - 0.25), 0.26, 0.3)
    for i in range(4):
        a, b = Vector((*posts[i], EZ + 0.05)), Vector((*posts[(i + 1) % 4], EZ + 0.05))
        beam('belki', a, b, 0.3, 0.36, ends=False)
        for p, q in ((a, b), (b, a)):
            d = (q - p).normalized()
            beam('belki', p + Vector((0, 0, -1.35)), p + d * 1.25 + Vector((0, 0, -0.05)), 0.22, 0.24, ends=False)
    e8 = oct_(RE, EZ)
    for i in range(8):
        beam('belki', e8[i], e8[(i + 1) % 8], 0.18, 0.2, ends=False)
    # the canvas: eight hollow gores of two stripes, scalloped tongues, a gilt ball on the top
    for i in range(8):
        a, b = Vector(e8[i]), Vector(e8[(i + 1) % 8])
        def fn(u, v, a=a, b=b):
            c = a.lerp(b, u)
            k = (1 - v) * 1.03 + 0.045
            z = EZ + 0.12 + (TZ - EZ) * (0.72 * v + 0.28 * v * v) - 0.12 * math.sin(PI * u) * math.sin(PI * v)
            return (c.x * k, CY + (c.y - CY) * k, z)
        cloth(fn, ['granat', 'plotno'], 3)
        mid = (a + b) / 2 - Vector((0, CY, 0))
        o = Vector((mid.x, mid.y, 0)).normalized()
        g = lambda v: Vector((v.x * 1.075, CY + (v.y - CY) * 1.075, EZ + 0.14))
        valance(['granat', 'plotno'] * 2, g(a), g(b), 0.95, out=o)
    lathe('zloto', 6, [(0.3, TZ - 0.05), (0.16, TZ + 0.3), (0.42, TZ + 0.65), (0.4, TZ + 0.85), (0.12, TZ + 1.1), (0, TZ + 1.7)], 0, CY)
    # the curtain at the back, drawn aside to both posts
    yb = CY + P - 0.05
    for s in (-1, 1):
        pleats('granat', 'zloto', s * 2.5, s * 0.12, yb, ZT + 0.12, EZ - 0.05, 6, 0.15, pull=-1)
        curtain_edge(s * 2.5, s * 0.12, yb, ZT + 0.12, EZ - 0.05, 6, 0.15)
        lathe('zloto', 6, [(0.56, 3.3), (0.56, 3.55)], s * 1.98, yb, no_ends, sy=0.55)
    # a rug, the stool, the lute, the drum
    lathe('bordo', 10, [(1.75, ZT), (1.72, ZT + 0.07)], -0.1, CY - 0.3, sy=0.85)
    lathe('zloto', 10, [(1.45, ZT + 0.02), (1.43, ZT + 0.085)], -0.1, CY - 0.3, sy=0.83)
    lathe('bordo', 10, [(1.3, ZT + 0.02), (1.28, ZT + 0.1)], -0.1, CY - 0.3, sy=0.81)
    sx, sy_, z = -0.1, CY - 0.05, ZT + 0.08
    lathe('deski', 8, [(0.68, z + 1.45), (0.72, z + 1.55), (0.68, z + 1.68)], sx, sy_, None)
    for i in range(3):
        a = PI / 6 + i * 2 * PI / 3
        beam('belki', (sx + 0.66 * math.cos(a), sy_ + 0.66 * math.sin(a), z - 0.05), (sx + 0.36 * math.cos(a), sy_ + 0.36 * math.sin(a), z + 1.5), 0.17, 0.17, ends=False)
    lute(-1.9, CY - 0.95, ZT, 0.32)
    dx, dy = 2.0, CY - 1.0
    lathe('bordo', 10, [(0.92, ZT + 0.12), (0.92, ZT + 1.6)], dx, dy, no_ends)
    for zz in (0.05, 1.42):
        lathe('zloto', 10, [(1.0, ZT + zz), (1.0, ZT + zz + 0.24)], dx, dy)
    lathe('plotno', 10, [(0.88, ZT + 1.62), (0.84, ZT + 1.72)], dx, dy)
    for i in range(10):     # the cords in a zigzag, corner to corner
        a, b = (2 * PI * (i + j) / 10 + PI / 10 for j in (0, 1))
        lo, hi = (0.3, 1.42) if i % 2 else (1.42, 0.3)
        p, q = Vector((dx + 0.95 * math.cos(a), dy + 0.95 * math.sin(a), ZT + lo)), Vector((dx + 0.95 * math.cos(b), dy + 0.95 * math.sin(b), ZT + hi))
        w = Vector((0, 0, 0.055))
        fan('plotno', [p - w, q - w, q + w, p + w])
    for k in (-0.14, 0.14):   # two sticks side by side
        beam('deski', (dx - 0.62, dy + k - 0.1, ZT + 1.77), (dx + 0.72, dy + k * 1.6 - 0.06, ZT + 1.77), 0.09, 0.09)
    cup(0.95, CY + 0.75, ZT, 2.4, 'plotno', 'bordo')
    # the coin box: open, its lid leaning back, a heap of gold
    with at(0.55, CY - 3.05, ZT, -0.15):
        open_crate(1.35, 0.85, 0.5, 'deski_stare', 'bordo')
        loft('zloto', [rect(-0.52, 0.52, -0.28, 0.28, 0.3), rect(-0.28, 0.3, -0.12, 0.14, 0.56)], down)
        for a, b, zz in ((-0.4, -0.12, 0.42), (0.35, 0.1, 0.46), (0.02, -0.1, 0.57), (0.1, 0.12, 0.58), (-0.2, 0.08, 0.54)):
            lathe('zloto', 6, [(0.14, zz), (0.14, zz + 0.06)], a, b)
        beam('deski_stare', (0, 0.44, 0.44), (0, 0.72, 1.2), 0.1, 1.35, up=(1, 0, 0))
        for a, b in ((-0.95, -0.2), (0.98, 0.05)):
            lathe('zloto', 6, [(0.14, 0.0), (0.14, 0.07)], a, b)
    # navy swags with a gilt hem on the two slanting front sides of the stage
    o8 = oct_(R8 + 0.1, ZT)
    for i in (4, 6):
        a, b = (Vector(o8[j]) for j in (i, i + 1))
        o = Vector(((a + b) / 2 - Vector((0, CY, ZT)))).normalized() * 0.1
        N = 8
        V = []
        for k in range(N + 1):
            t = 0.04 + 0.92 * k / N
            sw = 0.36 * abs(math.sin(2 * PI * t))
            p = a.lerp(b, t) + o * (1.0 + 0.5 * (k % 2))
            V += [p + Vector((0, 0, 0.07)), p + Vector((0, 0, -0.34 - sw)), p + Vector((0, 0, -0.48 - sw))]
        for q, m in ((0, 'granat'), (1, 'zloto')):
            raw(m, V, [[k * 3 + q + 1, k * 3 + q + 4, k * 3 + q + 3, k * 3 + q] for k in range(N)])
        raw('granat', [p for k in range(N + 1) for p in (V[3 * k], V[3 * k] - o * 3.5)], [[2 * k, 2 * k + 2, 2 * k + 3, 2 * k + 1] for k in range(N)])
    # a basket of song scrolls and a recorder by the back post
    lathe('deski', 7, [(0.5, ZT), (0.62, ZT + 0.85)], 1.75, CY + 1.35)
    lathe('belki', 7, [(0.63, ZT + 0.62), (0.65, ZT + 0.78)], 1.75, CY + 1.35, no_ends)
    for dx_, dy_, tx_, ty_, m in ((-0.2, -0.15, -0.3, -0.1, 'plotno'), (0.2, -0.1, 0.25, -0.2, 'plotno'), (0.02, 0.2, 0.1, 0.1, 'plotno'), (0.05, -0.3, -0.05, -0.35, 'zloto')):
        rod(m, [(1.75 + dx_, CY + 1.35 + dy_, ZT + 0.6), (1.75 + dx_ + tx_, CY + 1.35 + dy_ + ty_, ZT + 1.75)], 0.13 if m == 'plotno' else 0.08, 5)
        lathe('belki' if m == 'zloto' else 'bordo', 5, [(0.07, ZT + 1.6), (0.05, ZT + 1.74)], 1.75 + dx_ + tx_ * 0.97, CY + 1.35 + dy_ + ty_ * 0.97)
    # lights: hugging the front posts and standing on the edge of the stage
    for s in (-1, 1):
        wall_lantern(s * P, CY - P - 0.2, 4.7, 1.05)
        lantern(s * 1.95, CY - 3.85, ZT - 0.02, 0.95)
    # benches of the listeners in a half ring, a broad way in the middle
    for a, L in ((-68, 3.4), (-30, 3.4), (30, 3.5), (68, 3.3)):
        t = math.radians(a)
        rr = 7.65
        bench(rr * math.sin(t), CY - rr * math.cos(t), t + rng.uniform(-0.05, 0.05), L, 1.45 + rng.uniform(-0.05, 0.05), 'deski' if a in (-68, 30) else 'deski_stare')
    t = math.radians(30)        # a blanket over one end, a mug, a bundle left on a seat
    with at(7.65 * math.sin(t), CY - 7.65 * math.cos(t), 0, t):
        V = [(xx, yy, zz) for xx in (0.55, 1.5) for yy, zz in ((-0.66, 0.75), (-0.62, 1.55), (0.62, 1.56), (0.67, 0.95))]
        raw('granat', V, [[i, 4 + i, 5 + i, 1 + i] for i in range(3)])
        raw('granat', V, [[1 + i, 5 + i, 4 + i, i] for i in (0, 2)])
        raw('zloto', [(xx, yy * 1.02, zz + (0.02 if abs(yy) < 0.64 else 0)) for xx in (0.72, 0.86) for yy, zz in ((-0.67, 0.75), (-0.64, 1.56), (0.64, 1.58), (0.68, 0.95))], [[i, 4 + i, 5 + i, 1 + i] for i in range(3)])
        cup(-0.9, 0.1, 1.47, 1.0, 'plotno', 'bordo')
    t = math.radians(-30)
    with at(7.65 * math.sin(t), CY - 7.65 * math.cos(t), 0, t):
        cup(0.7, -0.05, 1.47, 4.0, 'plotno', 'bordo')


# =============================================================================================== (b) the flower shop
def head(kind, c, s, d):
    """One flower on its stem's top c, tipped along d: tulip cup / lupin spike / open star / daisy."""
    d = Vector((d[0], d[1], 1)).normalized()
    q = Vector((0, 0, 1)).rotation_difference(d).to_matrix().to_4x4()
    a = rng.uniform(0, 2)
    ring = lambda n, r, z, o=0: [(r * math.cos(a + 2 * PI * (i + o) / n), r * math.sin(a + 2 * PI * (i + o) / n), z) for i in range(n)]
    with at(Matrix.Translation(c) @ q):
        if kind == 'glina':         # tulip: a cup of four pointed petals
            lo, hi = ring(4, 0.2 * s, 0.2 * s), ring(4, 0.17 * s, 0.56 * s, 0.5)
            raw(kind, lo + hi + [(0, 0, -0.04)], [[(i + 1) % 4, i, 8][::-1] for i in range(4)] + [[i, (i + 1) % 4, 4 + i] for i in range(4)] +
                [[4 + i, (i + 1) % 4, 4 + (i + 1) % 4] for i in range(4)] + [[4, 5, 6, 7]])
        elif kind == 'wrzos':      # lupin: a tall tapering spike in two tiers
            for z0, z1, r in ((-0.6, 0.1, 0.2), (-0.14, 0.62, 0.15)):       # low on the stem, it runs up into the spike
                raw(kind, ring(4, r * s, z0 * s, z0) + [(0, 0, z1 * s)], [[i, (i + 1) % 4, 4] for i in range(4)])
        else:                       # an open star of five pointed petals round a heart
            r = 0.34 * s
            raw(kind, ring(5, r, 0.1 * s) + ring(5, r * 0.45, 0.0, 0.5), [[(i + 4) % 5 + 5, i, i + 5] for i in range(5)] + [[5, 6, 7, 8, 9]])
            if kind == 'plotno':
                raw('zolte', ring(3, r * 0.4, 0.09 * s) + [(0, 0, 0.24 * s)], [[i, (i + 1) % 3, 3] for i in range(3)])


def clump(x, y, z, kind, n=7, r=0.6, h=0.75, s=1.0, sy=1.0, leaves_=6):
    """A sheaf: a low ragged tuft, pointed blades leaning out, each flower on its own stem, taller in the middle."""
    J = lambda: rng.uniform(0.85, 1.15)
    R = [[(x + r * k * math.cos(2 * PI * i / 6) * j, y + sy * r * k * math.sin(2 * PI * i / 6) * j, z + zz) for i in range(6) for j in (J(),)] for k, zz in ((0.62, -0.05), (0.92, h * 0.42))]
    loft('zielen', R, down, tip=(x, y, z + h * 0.72))
    a0 = rng.uniform(0, 1)
    for i in range(leaves_):
        a = a0 + 2 * PI * i / leaves_
        d, t = Vector((math.cos(a), sy * math.sin(a), 0)), Vector((-math.sin(a), sy * math.cos(a), 0)) * 0.13
        b, tip = Vector((x, y, z + h * 0.2)) + d * r * 0.6, Vector((x, y, z + h * rng.uniform(0.55, 0.85))) + d * r * rng.uniform(1.2, 1.4)
        fan('zielen', [b - t, tip, b + t], two=True)
    for i in range(n):
        k = 0.12 if i == 0 else (0.5 if i % 2 else 0.88)
        a = a0 + 2 * PI * i * 0.618
        d = Vector((math.cos(a), sy * math.sin(a), 0))
        c = Vector((x, y, 0)) + d * r * k
        c.z = z + h * (1.12 - 0.42 * k * k) * J()
        b = Vector((x, y, z + h * 0.2)) + d * r * k * 0.7
        side = Vector((0.04, 0.0, 0))
        fan('zielen', [b - side * 1.4, b + side * 1.4, c + Vector((0, 0, 0.08))], two=True)
        head(kind, c, s * rng.uniform(0.92, 1.12), d * 0.55 * k)


def bucket(x, y, z, s=1.0, m='deski'):
    """A coopered pail with one band, or a clay pot with a lip. Returns the height of its mouth."""
    if m == 'deski':
        lathe('deski', 7, [(0.44 * s, z), (0.58 * s, z + 0.98 * s)], x, y, no_ends)
        lathe('belki', 7, [(0.545 * s, z + 0.56 * s), (0.57 * s, z + 0.72 * s)], x, y, no_ends)
        return z + 0.92 * s
    lathe(m, 7, [(0.36 * s, z), (0.52 * s, z + 0.66 * s)], x, y, no_ends)
    lathe(m, 7, [(0.6 * s, z + 0.64 * s), (0.6 * s, z + 0.84 * s)], x, y, no_ends)
    return z + 0.8 * s


def can(x, y, z, yaw, s=1.0):
    """An old brass watering can, tarnished dark, bright only where hands rub it: collar, handle, rose."""
    with at(x, y, z, yaw):
        lathe('belki', 7, [(0.52 * s, 0), (0.46 * s, 0.85 * s), (0.3 * s, 1.0 * s)])
        lathe('zolte', 7, [(0.49 * s, 0.78 * s), (0.47 * s, 0.88 * s)], drop=no_ends)
        beam('belki', (0.4 * s, 0, 0.25 * s), (1.12 * s, 0, 1.05 * s), 0.18 * s, 0.18 * s, w1=0.12 * s, d1=0.12 * s, ends=False)
        with at(Matrix.Translation((1.08 * s, 0, 1.0 * s)) @ Matrix.Rotation(0.75, 4, 'Y')):
            lathe('zolte', 6, [(0.08 * s, 0), (0.22 * s, 0.2 * s)], drop=None)
        rod('belki', [(-0.42 * s, 0, 0.3 * s), (-0.85 * s, 0, 0.62 * s), (-0.7 * s, 0, 1.15 * s), (-0.1 * s, 0, 1.3 * s), (0.2 * s, 0, 0.95 * s)], 0.07 * s, 3)


def flowers():
    X0, X1, YF, YB, ZF, ZB = -5.95, 2.75, -1.55, 3.55, 7.2, 9.3
    CX = (X0 + X1) / 2
    # frame
    for x in (X0, X1):
        for y, h in ((YF, ZF), (YB, ZB)):
            box('belki', x - 0.38, x + 0.38, y - 0.38, y + 0.38, 0, 0.45, jt=0.03)
            beam('belki', (x, y, 0.4), (x, y, h), 0.42, 0.42, w1=0.36, d1=0.36, ends=False)
        beam('belki', (x, YF - 0.1, ZF - 0.12), (x, YB + 0.1, ZB - 0.12), 0.26, 0.3)
    for y, h in ((YF, ZF), (YB, ZB)):
        beam('belki', (X0 - 0.4, y, h), (X1 + 0.4, y, h), 0.32, 0.34)
        for x, s in ((X0, 1), (X1, -1)) if y < 0 else ():
            beam('belki', (x, y, h - 1.5), (x + s * 1.4, y, h - 0.1), 0.22, 0.24, ends=False)
    # awning
    n = 9
    cols = ['plotno' if i % 2 else 'zielen' for i in range(n)]
    prof = [(YB + 0.6, ZB - 0.45), (YB, ZB + 0.3), (1.1, 8.55), (YF - 0.1, ZF + 0.26), (YF - 1.2, ZF - 0.3)]
    def fn(u, v):
        k = v * (len(prof) - 1)
        i = min(int(k), len(prof) - 2)
        a, b = prof[i], prof[i + 1]
        t = k - i
        return (X0 - 0.55 + (X1 - X0 + 1.1) * u, a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t)
    cloth(fn, cols, len(prof) - 1)
    y, z = prof[-1]
    valance(cols, (X0 - 0.55, y, z + 0.02), (X1 + 0.55, y, z + 0.02), 1.0)
    # back wall of old boards
    for i in range(6):
        a = X0 + 0.2 + i * (X1 - X0 - 0.4) / 6
        q = 0.05 if i % 2 else -0.02       # lapped boards: no light through the joints
        box('deski', a - 0.03, a + (X1 - X0 - 0.4) / 6 + 0.03, YB - 0.09 + q, YB + 0.09 + q, 0.06, 4.1 + rng.uniform(-0.18, 0.16))
    beam('belki', (X0, YB - 0.02, 3.55), (X1, YB - 0.02, 3.55), 0.34, 0.24, ends=False)
    # the stepped bench: three deep treads of two boards on dark carcasses
    S0, S1 = X0 + 0.55, X1 - 0.55
    T = ((-0.95, 0.45, 0.85), (0.45, 1.85, 1.8), (1.85, 3.25, 2.75))
    for y0, y1, z in T:
        box('deski', S0 + 0.12, S1 - 0.12, y0 + 0.14, y1 + 0.02, 0, z - 0.16, drop=lambda q, c: abs(q.z) > 0.9 or q.y > 0.9)
        for k in range(2):
            e = rng.uniform(-0.08, 0.08)
            box('deski', S0 + e, S1 + e, y0 + k * 0.7 + 0.015, y0 + k * 0.7 + 0.685, z - 0.17, z + rng.uniform(-0.02, 0.02), True, back)
    row = [[('glina', 'deski'), ('plotno', 'glina'), ('wrzos', 'deski'), ('zolte', 'glina')],
           [('wrzos', 'deski'), ('zolte', 'glina'), ('glina', 'deski'), ('plotno', 'glina')],
           [('zolte', 'deski'), ('glina', 'deski'), ('wrzos', 'deski')]]
    for k, (y0, y1, z) in enumerate(T):
        m = len(row[k])
        for i, (fl, pot) in enumerate(row[k]):
            x = S0 + (S1 - S0) * (i + 0.5) / m + rng.uniform(-0.1, 0.1)
            s = rng.uniform(0.9, 1.0) * (1.0 if m == 4 else 1.12)
            yy = (y0 + y1) / 2 + rng.uniform(-0.06, 0.06)
            t = bucket(x, yy, z, s, pot)
            clump(x, yy, t, fl, 5, 0.66 * s, 0.95 if fl == 'wrzos' else 0.78, 1.15, leaves_=4)
    # by the front post on the ground: a big pail, a can, a basket of cut flowers
    t = bucket(-5.7, -2.95, 0, 1.25)
    clump(-5.7, -2.95, t, 'zolte', 8, 0.85, 1.05, 1.3)
    can(1.2, -2.0, 0, -0.5, 0.95)
    with at(-2.0, -3.0, 0, 0.2):        # a flat oval basket, sheaves laid along it
        lathe('deski', 9, [(0.72, 0), (0.95, 0.55)], drop=down, sy=0.68)
        lathe('belki', 9, [(1.0, 0.5), (1.0, 0.64)], drop=None, sy=0.68)
        rod('deski', [(0.0, -0.64, 0.55), (0, -0.52, 1.25), (0, 0, 1.6), (0, 0.52, 1.25), (0, 0.64, 0.55)], 0.07, 4)
        for x, kind in ((-0.5, 'plotno'), (0.5, 'glina')):
            clump(x, 0, 0.5, kind, 5, 0.42, 0.5, 0.95, leaves_=4)
    # the hand cart heaped with flowers, its handles on a prop
    # turned to the right: the shafts run out to the front, clear of the awning's post
    with at(4.936, -1.15, 0, 1.95):
        zb = 1.75
        beam('belki', (0, -1.42, 1.2), (0, 1.42, 1.2), 0.26, 0.28)
        for s in (-1, 1):
            wheel(0, s * 1.4, 1.2, 1.2, 7, s, 'belki')
            beam('belki', (1.55, s * 0.86, zb - 0.2), (-2.75, s * 0.86, zb - 0.02), 0.2, 0.22)
            beam('belki', (-1.35, s * 0.86, zb - 0.15), (-1.55, s * 0.95, 0), 0.2, 0.2)
        box('deski', -1.6, 1.6, -0.98, 0.98, zb - 0.1, zb + 0.06, True)
        for k in range(2):
            z0, w = zb + 0.04 + k * 0.42, 0.98 + 0.07 * k
            e = rng.uniform(-0.05, 0.05)
            for s in (-1, 1):
                box('deski', -1.62 + e, 1.62 + e, *sorted((s * (w - 0.12), s * w)), z0, z0 + 0.39, True)
                box('deski', *sorted((s * (1.5 + 0.05 * k), s * (1.62 + 0.05 * k))), -w, w, z0, z0 + 0.39, True)
        loft('zielen', [rect(-1.5, 1.5, -0.88, 0.88, zb + 0.5), rect(-1.1, 1.1, -0.5, 0.5, zb + 1.1)], down)
        for x, y, kind, n_, h in ((-1.0, -0.25, 'plotno', 6, 0.75), (0.0, -0.42, 'glina', 7, 0.8), (1.02, -0.2, 'zolte', 6, 0.75), (-0.5, 0.42, 'zolte', 4, 1.1), (0.6, 0.42, 'wrzos', 7, 1.2)):
            clump(x, y, zb + 0.72, kind, n_, 0.62, h, 1.15, leaves_=5)
    # lamps hugging the front posts
    for x in (X0, X1):
        wall_lantern(x, YF - 0.19, 4.5, 1.05)


# =============================================================================================== (c) the cider wagon
def keg(x, y, z, s, yaw=0.0, wood='deski', n=7, L=1.0):
    """A small cask lying along local -y..+y, its lowest line at z."""
    r, h = 0.95 * s, 2.3 * s * L
    with at(Matrix.Translation((x, y, z + r)) @ Matrix.Rotation(yaw, 4, 'Z') @ Matrix.Rotation(PI / 2, 4, 'X') @ Matrix.Translation((0, 0, -h / 2))):
        lathe(wood, n, [(r * 0.8, 0), (r, h * 0.36), (r, h * 0.64), (r * 0.8, h)], drop=lambda q, c: abs(q.z) > 0.99)
        for q in (0.17, 0.83):
            lathe('zelazo', n, [(r * 0.915 + 0.03, h * q - 0.09 * s), (r * 0.915 + 0.03, h * q + 0.09 * s)], drop=no_ends)
        P = [(r * 0.8 * math.cos(PI / n + 2 * PI * i / n), r * 0.8 * math.sin(PI / n + 2 * PI * i / n)) for i in range(n)]
        raw('belki', [(a, b, h - 0.05) for a, b in P], [list(range(n))])
        raw('belki', [(a, b, 0.05) for a, b in P], [list(range(n))[::-1]])


BREW = {'m': 'deski', 'top': 'zloto'}     # small wooden mugs, the cider golden at the brim


def tabletop(x, y, s, seed, wood, mugs=2):
    R = random.Random(seed)
    barrel(x, y, 0, s, 8, wood, 'zelazo', yaw=R.uniform(0, 0.7))
    h = 2.5 * s
    lathe('deski', 9, [(1.32, h), (1.35, h + 0.17)], x, y, None, jt=0.03)
    a0 = R.uniform(0, 6)
    for i in range(3):
        a = a0 + 2 * PI * i / 3 + R.uniform(-0.3, 0.3)
        q = R.uniform(0.6, 0.85)
        w = a + R.uniform(-0.8, 0.8)
        if i < mugs:
            cup(x + q * math.cos(a), y + q * math.sin(a), h + 0.17, w, s=0.75, **BREW)
    return h + 0.17


def apple(k=1.0):
    """A gilt apple with a stalk and a leaf, flat on a face looking to -Y."""
    out = [(0.12, -0.72), (0.5, -0.66), (0.78, -0.2), (0.74, 0.3), (0.42, 0.56), (0, 0.42)]
    out = [(a * k, b * k) for a, b in out + [(-a, b) for a, b in out[-2::-1]]]
    prism('zloto', out, -0.12, 0, back)
    beam('belki', (0, -0.08, 0.4 * k), (0.14 * k, -0.08, 0.86 * k), 0.12 * k, 0.12)
    prism('ochra', [(0.12 * k, 0.66 * k), (0.42 * k, 0.62 * k), (0.72 * k, 0.86 * k), (0.4 * k, 0.98 * k)], -0.12, -0.03, back)


def cider():
    WX, YC, Z0 = -0.7, 2.35, 2.2
    with at(WX, YC, 0):
        # running gear
        beam('belki', (-3.6, 0, 1.7), (3.6, 0, 1.7), 0.4, 0.4)
        for x in (-2.35, 2.35):
            beam('belki', (x, -1.75, 1.35), (x, 1.75, 1.35), 0.32, 0.34)
            box('belki', x - 0.24, x + 0.24, -1.4, 1.4, 1.5, Z0 - 0.1)
            for s in (-1, 1):
                wheel(x, s * 1.95, 1.35, 1.35, 7, s)
        for s in (-1, 1):
            beam('belki', (-3.4, s * 0.7, 1.75), (-6.0, s * 0.85, 0.12), 0.22, 0.24, w1=0.17, d1=0.17)
        for k in range(4):
            e = rng.uniform(-0.1, 0.1)
            box('deski', -3.75 + e, 3.75 + e, -1.6 + k * 0.8 + 0.02, -0.8 + k * 0.8 - 0.02, Z0 - 0.14, Z0 + 0.05 + rng.uniform(0, 0.03), True)
        # cradles: three curved bearers
        r, H = 2.1, 6.4
        zc = Z0 + 0.35 + r
        for x in (-2.1, 2.1):
            pts = [(-1.75, Z0), (1.75, Z0), (1.75, Z0 + 1.15), (0.9, Z0 + 0.62), (0, Z0 + 0.42), (-0.9, Z0 + 0.62), (-1.75, Z0 + 1.15)]
            loft('belki', [[(xx, a, b) for a, b in pts] for xx in (x - 0.25, x + 0.25)], down)
        # the great cask, along x: staves in two tones, six hoops, sunk heads
        n = 14
        with at(Matrix.Translation((-H / 2, 0, zc)) @ Matrix.Rotation(PI / 2, 4, 'Y')):
            prof = [(r * 0.8, 0), (r * 0.94, H * 0.2), (r, H * 0.42), (r, H * 0.58), (r * 0.94, H * 0.8), (r * 0.8, H)]
            pt = lambda rr, i, z: (rr * math.cos(PI / n + 2 * PI * i / n), rr * math.sin(PI / n + 2 * PI * i / n), z)
            for i in range(n):
                m = ('deski', 'deski_stare', 'deski', 'deski', 'deski_stare', 'deski', 'deski_stare')[i % 7]
                V = [pt(rr, j, z) for rr, z in prof for j in (i, i + 1)]
                raw(m, V, [[2 * k, 2 * k + 1, 2 * k + 3, 2 * k + 2] for k in range(5)])
            for q, rr in ((0.05, 0.835), (0.2, 0.94), (0.4, 0.997), (0.6, 0.997), (0.8, 0.94), (0.95, 0.835)):
                lathe('zelazo', n, [(r * rr + 0.05, H * q - 0.13), (r * rr + 0.05, H * q + 0.13)], drop=no_ends)
            for z, s in ((0.0, -1), (H, 1)):
                rim = [pt(r * 0.8, i, z) for i in range(n)]
                inn = [pt(r * 0.72, i, z) for i in range(n)]
                dee = [pt(r * 0.72, i, z - s * 0.2) for i in range(n)]
                F = [[i, (i + 1) % n, n + (i + 1) % n, n + i] for i in range(n)] + [[n + i, n + (i + 1) % n, 2 * n + (i + 1) % n, 2 * n + i] for i in range(n)]
                raw('belki', rim + inn + dee, F if s > 0 else [f[::-1] for f in F])
                f = list(range(n))
                raw('deski', dee, [f if s > 0 else f[::-1]])
        # a gilt apple on each head
        for s in (-1, 1):
            with at(Matrix.Translation((s * (H / 2 - 0.2), 0, zc)) @ Matrix.Rotation(s * PI / 2, 4, 'Z')):
                apple()
    # the tap low on the cask's belly over the counter
    tx, tz = WX - 0.35, Z0 + 1.65
    fy = YC - 1.98
    beam('zloto', (tx, fy + 0.25, tz), (tx, fy - 0.75, tz - 0.06), 0.24, 0.24)
    beam('zloto', (tx, fy - 0.62, tz), (tx, fy - 0.68, tz - 0.36), 0.17, 0.17)
    beam('zloto', (tx, fy - 0.42, tz + 0.05), (tx, fy - 0.42, tz + 0.36), 0.12, 0.12)
    beam('zloto', (tx - 0.05, fy - 0.42, tz + 0.4), (tx + 0.34, fy - 0.42, tz + 0.46), 0.15, 0.13)
    # the counter: two planks on a boarded front of its own legs
    C0, C1, CZ = WX - 3.0, WX + 3.0, 3.05
    for k in range(2):
        e = rng.uniform(-0.1, 0.1)
        box('deski', C0 + e, C1 + e, -1.35 + k * 0.72 + 0.015, -1.35 + k * 0.72 + 0.7, CZ - 0.2, CZ + rng.uniform(-0.01, 0.03), True)
    for i in range(6):
        a = C0 + 0.2 + i * (C1 - C0 - 0.4) / 6
        box('deski_stare' if i % 3 else 'belki', a - 0.02, a + (C1 - C0 - 0.4) / 6 + 0.02, -1.12 + 0.04 * (i % 2), -0.98, 0.05 + rng.uniform(0, 0.08), CZ - 0.2, drop=down)
    for x in (C0 + 0.2, C1 - 0.2):
        box('belki', x - 0.17, x + 0.17, -1.17, -0.2, 0, CZ - 0.18, drop=down)
    cup(tx, fy - 0.68, CZ, 0.6, s=0.82, **BREW)
    for i, (a, b) in enumerate(((-2.5, -0.55), (-1.95, -0.9), (-1.6, -0.4), (0.95, -0.85))):
        w = rng.uniform(0, 6)
        if i not in (1, 2):
            cup(WX + a, b, CZ, w, s=0.75, **BREW)
    with at(WX - 1.0, -1.1, 1.55):       # the sign of the house on the counter's front
        apple(0.8)
    lantern(WX + 2.15, -0.7, CZ, 1.25)
    wall_lantern(WX + 4.25, -1.75 - 0.19, 4.75, 1.05)      # its pair, standing on a shelf of the right post
    # the canvas: four posts, a slope to the front with a tongue edge
    X0, X1, YF, YB, ZF, ZB = WX - 4.25, WX + 4.25, -1.75, 4.85, 7.45, 9.3
    for x in (X0, X1):
        for y, h in ((YF, ZF), (YB, ZB)):
            box('belki', x - 0.36, x + 0.36, y - 0.36, y + 0.36, 0, 0.45, jt=0.03)
            beam('belki', (x, y, 0.4), (x, y, h), 0.4, 0.4, w1=0.35, d1=0.35, ends=False)
        beam('belki', (x, YF - 0.1, ZF - 0.12), (x, YB + 0.1, ZB - 0.12), 0.26, 0.3)
    for y, h in ((YF, ZF), (YB, ZB)):
        beam('belki', (X0 - 0.4, y, h), (X1 + 0.4, y, h), 0.32, 0.34)
        for x, s in ((X0, 1), (X1, -1)):
            beam('belki', (x, y, h - 1.4), (x + s * 1.3, y, h - 0.1), 0.22, 0.24, ends=False)
    n = 9
    cols = ['ochra' if i % 2 == 0 else 'plotno' for i in range(n)]
    prof = [(YB + 0.5, ZB - 0.45), (YB, ZB + 0.28), (1.6, 8.68), (YF - 0.1, ZF + 0.26), (YF - 1.0, ZF - 0.2)]
    def fn(u, v):
        k = v * (len(prof) - 1)
        i = min(int(k), len(prof) - 2)
        a, b = prof[i], prof[i + 1]
        t = k - i
        return (X0 - 0.5 + (X1 - X0 + 1.0) * u, a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t)
    cloth(fn, cols, len(prof) - 1)
    y, z = prof[-1]
    valance(cols, (X0 - 0.5, y, z + 0.02), (X1 + 0.5, y, z + 0.02), 0.9)
    # standing casks for tables, the benches
    tabletop(-6.05, -3.2, 1.2, 1, 'deski'), tabletop(3.0, -3.5, 1.2, 2, 'deski_stare', 3), tabletop(6.0, -1.6, 1.2, 5, 'deski')
    bench(-2.55, -4.84, 0.1, 3.0), bench(5.7, -4.8, -0.1, 3.5, m='deski_stare')
    cup(6.4, -4.87, 1.5, 1.0, s=0.75, **BREW)
    # the pile of small casks
    kx, ky = 5.75, 2.2
    for y in (ky - 0.75, ky + 0.75):
        beam('belki', (kx - 1.75, y, 0.12), (kx + 1.75, y, 0.12), 0.3, 0.24)
    for s in (-1, 1):
        prism('belki', [(kx + s * 1.792, 0.2), (kx + s * 1.45, 0.24), (kx + s * 1.78, 0.75)][::s], ky - 0.95, ky - 0.55)
    p = 1.09
    for k, m_ in enumerate((3, 2, 1)):
        for i in range(m_):
            keg(kx + (i - (m_ - 1) / 2) * p, ky + rng.uniform(-0.1, 0.1), 0.24 + k * p * 0.83, 0.56, 0, 'deski_stare' if (i + k) % 2 else 'deski', L=1.15)
    # a crate of apples by the shafts
    with at(-6.5, 0.45, 0, 0.12):
        open_crate(1.7, 1.5, 1.25)
        loft('zloto', [rect(-0.7, 0.7, -0.6, 0.6, 0.76), rect(-0.5, 0.5, -0.4, 0.4, 1.18)], down)
        for a, b in ((-0.45, -0.38), (0.05, -0.42), (0.5, -0.32), (-0.5, 0.12), (0.0, 0.05), (0.48, 0.18)):
            fruit('zloto', a, b, 1.2 + (0.18 if a == 0 else 0), 0.27)


# ======================================================================================================= objects
exec(compile(cut('def flush(', "ALL = {'ogrodek'"), 'kit3', 'exec'))
ALL = {'bard': (bard, 'city_rynek_bard_01'), 'flowers': (flowers, 'city_rynek_flowers_01'), 'cider': (cider, 'city_rynek_cider_01')}
MODELS = {}
for k_ in (arg('--only') or ','.join(ALL)).split(','):
    rng.seed(28)
    ALL[k_][0]()
    MODELS[k_] = flush(ALL[k_][1], k_)
    if '--no-glb' not in sys.argv:
        bpy.ops.mesh.primitive_cube_add(size=1, location=(0, 0, 0.5))
        ref = bpy.context.active_object
        ref.name = ref.data.name = ALL[k_][1] + '__ref'
        bpy.ops.object.select_all(action='DESELECT')
        for o in (MODELS[k_], *MODELS[k_].children, ref):
            o.select_set(True)
        bpy.ops.export_scene.gltf(filepath=os.path.join(HERE, 'v2_%s.glb' % k_), use_selection=True, export_format='GLB',
                                  export_yup=True, export_apply=True)
        bpy.data.objects.remove(ref)
for k_, o_ in MODELS.items():       # the card's numbers: box, triangles, meshes
    vs = [c.matrix_world @ v.co for c in o_.children for v in c.data.vertices]
    print('CARD', k_, *('%.3f..%.3f' % (min(v[i] for v in vs), max(v[i] for v in vs)) for i in range(3)),
          sum(len(p.vertices) - 2 for c in o_.children for p in c.data.polygons), len(o_.children))
if SHOTS:
    exec(compile(open(os.path.join(HERE, 'scena.py')).read(), 'scena.py', 'exec'))
