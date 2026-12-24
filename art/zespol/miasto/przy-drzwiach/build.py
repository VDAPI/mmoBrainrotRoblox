"""Five very cheap sets standing against a house wall beside the door (miasto.przy-drzwiach, R31).

    python3 build.py [--only bench,wood,...] [--render razem_1,razem_1d,bench_1,...] [--samples 16] [--threads 2] [--no-glb]

1 Blender unit = 1 stud, Z up, front = -Y, pivot = (0, 0, 0) on the ground; THE WALL is the plane y = +1.1 in all five.
GLB is Y up. One mesh per material, `pdz_<set>_<part>__<Roblox material>`, no textures, no lights; plus the 1-stud marker
cube `<name>__ref`. Limits per set: 420 triangles, 5 meshes, 4.5 x 2.2 studs. Kit and palette: ../rynek-zycie/build.py."""
import os, sys
HERE = os.path.dirname(os.path.abspath(__file__))
VER = 'v2'
KIT = open(os.path.join(HERE, '../rynek-zycie/build.py')).read()
cut = lambda a, b: KIT[KIT.index(a):KIT.index(b)]
exec(compile(KIT[:KIT.index('# =============================================================================================== (a)')], 'kit', 'exec'))
for k_, v_ in {
        'glina': ('SmoothPlastic', '#85523F', 0.85),
        'drewno': ('Wood', '#A08058', 0.9),
        'woda': ('SmoothPlastic', '#4C6470', 0.25),
        'wrzos': ('SmoothPlastic', '#6B5688', 0.85),
        'kwiaty': ('SmoothPlastic', '#B5524A', 0.85),
        'mosiadz': ('SmoothPlastic', '#7D6238', 0.5),
        'dynia': ('SmoothPlastic', '#9C5F2E', 0.75),
        'slomka': ('Fabric', '#857A62', 0.97),
        'jablka': ('SmoothPlastic', '#8C3A33', 0.6)}.items():
    COL[k_] = v_
    MATS[k_] = material(k_, v_[1], v_[2])
WALL = 1.1
J = lambda a: rng.uniform(-a, a)


def ring(r, z, n, a0=0.0, sy=1.0):
    return [(r * math.cos(a0 + 2 * PI * i / n), sy * r * math.sin(a0 + 2 * PI * i / n), z) for i in range(n)]


def vessel(m, prof, n, t, fill, mf, sy=1.0):
    """An open round thing with a visible thick lip: outside `prof`, lip `t` wide, inner wall down to the filling."""
    a0 = PI / n
    R = [ring(r, z, n, a0, sy) for r, z in prof]
    r, z = prof[-1]
    R += [ring(r - t, z, n, a0, sy), ring(r - t, fill, n, a0, sy)]
    raw(m, [p for q in R for p in q], [[k * n + i, k * n + (i + 1) % n, (k + 1) * n + (i + 1) % n, (k + 1) * n + i] for k in range(len(R) - 1) for i in range(n)])
    if mf:
        raw(mf, R[-1], [list(range(n))])


def hoop(m, r0, r1, z0, z1, n, sy=1.0):
    A, B = ring(r0, z0, n, PI / n, sy), ring(r1, z1, n, PI / n, sy)
    raw(m, A + B, [[i, (i + 1) % n, n + (i + 1) % n, n + i] for i in range(n) if math.sin(PI / n + 2 * PI * (i + 0.5) / n) < 0.8])


# =============================================================================================== (1) the bench
def bench():
    # one thick slab, its front edge left as the tree grew
    fr = [(-2.15, -0.22), (-1.2, -0.38), (0.1, -0.26), (1.3, -0.4), (2.12, -0.28)]
    pts = fr + [(2.16, WALL - 0.05), (-2.1, WALL - 0.05)]
    k = lambda e, z: [(x * (1 - e * 0.03), y + (e * 0.07 if y < 0 else 0), z) for x, y in pts]
    loft('deski', [k(1, 1.2), k(0, 1.36), k(0.6, 1.56)])
    for x in (-1.55, 1.5):
        loft('belki', [rect(x - 0.2, x + 0.2, 0.36 - d, 0.36 + d, z) for d, z in ((0.62, 0), (0.42, 1.25))], no_ends)
    # the basket under it, linen bulging out
    with at(0.15, 0.1, 0):
        vessel('deski', [(0.62, 0), (0.78, 0.72)], 8, 0.1, 0.6, None, 0.72)
        hoop('belki', 0.68, 0.74, 0.22, 0.4, 8, 0.72)
        loft('plotno', [ring(0.66, 0.62, 6, 0.2, 0.7), ring(0.4, 0.98, 6, 0.4, 0.7)], down)
    # a jug
    with at(-1.35, 0.4, 1.55, -0.7):
        lathe('glina', 8, [(0.3, 0), (0.47, 0.4), (0.24, 0.86), (0.33, 1.12)], drop=down)
        lathe('belki', 8, [(0.27, 1.12), (0.27, 1.13)], drop=lambda q, c: q.z < 0.9)
        rod('glina', [(0.26, 0, 0.98), (0.62, 0, 0.92), (0.44, 0, 0.42)], 0.07, 4)
    # the blanket: folded in two thick soft layers, its free end hanging over the edge of the seat
    x0, x1 = 0.5, 1.75
    under = [(-0.12, 1.55), (0.86, 1.55), (0.9, 1.72), (0.8, 1.84), (-0.12, 1.84), (-0.24, 1.7)]
    loft('lupek', [[(x, y, z) for y, z in under] for x in (x0 + 0.06, x1 - 0.05)], down)
    over = [(0.84, 1.84), (0.88, 1.98), (0.74, 2.12), (0.1, 2.08), (-0.28, 2.02), (-0.47, 1.8), (-0.5, 1.02)]
    ins = [(0.84, 1.84), (0.8, 1.84), (0.74, 1.84), (0.1, 1.84), (-0.2, 1.84), (-0.36, 1.72), (-0.44, 1.04)]
    skew = lambda k: 0.07 * k if k > 4 else 0.0
    for m, a, b, o in (('lupek', x0, x1, 0.0), ('plotno', x0 + 0.2, x0 + 0.42, 0.015), ('plotno', x1 - 0.42, x1 - 0.2, 0.015)):
        V = [(x + skew(k), y - (o if k > 3 else 0), z + (o if k < 6 else 0)) for x in (a, b) for k, (y, z) in enumerate(over)]
        raw(m, V, [[k, k + 1, 8 + k, 7 + k] for k in range(1 if o else 0, 6)])
        if not o:       # the thickness seen at both ends
            for x, w in ((x0, 1), (x1, -1)):
                E = [(x + skew(k), y, z) for k, (y, z) in enumerate(over)] + [(x + skew(k), y, z) for k, (y, z) in enumerate(ins)]
                raw(m, E, [[k, 7 + k, 8 + k, k + 1][::w] for k in range(6)])
    # a cup by the jug
    with at(-0.62, 0.15, 1.55, -0.9):
        lathe('glina', 6, [(0.15, 0), (0.2, 0.34)])
        raw('belki', ring(0.15, 0.345, 6, PI / 6), [list(range(6))])


# =============================================================================================== (2) firewood
def wood():
    # low stack between two stakes; every log its own cut
    X0, X1 = -2.05, 0.05
    loft('belki', [rect(X0 + 0.1, X1 - 0.1, -0.45, WALL - 0.05, 0), rect(X0 + 0.2, X1 - 0.2, -0.45, WALL - 0.05, 1.45)], down)
    for x in (X0 - 0.1, X1 + 0.1):
        beam('belki', (x, 0.0, 0), (x + J(0.05), 0.0, 1.95 + J(0.12)), 0.17, 0.17, drop=down)
    for row, n in enumerate((4, 3, 4, 2)):
        z = 0.27 + row * 0.46
        for i in range(n):
            x = (X0 + X1) / 2 + (i - (n - 1) / 2) * 0.53 + J(0.03)
            r, a0, y0 = rng.uniform(0.29, 0.34), rng.uniform(0, 2), -0.72 + J(0.17)
            m = 5
            if (i + row) % 3 == 1:      # a split quarter: the pale heart looks up as well
                m, a0, r = 3, rng.choice((PI / 2, -PI / 2, PI / 2 + 0.25)), 0.38
            sec = [(r * math.cos(a0 + 2 * PI * k / m) * rng.uniform(0.88, 1.08), max(-0.26, r * math.sin(a0 + 2 * PI * k / m) * rng.uniform(0.88, 1.03))) for k in range(m)]
            A = [(x + a, y0, z + b) for a, b in sec]
            B = [(x + a, WALL - 0.03 if row > 1 else 0.0, z + b) for a, b in sec]
            raw('belki', A + B, [[k, m + k, m + (k + 1) % m, (k + 1) % m] for k in range(m) if m == 5 or k])
            if m == 3:
                raw('drewno', A + B, [[0, 3, 4, 1]])
            raw('drewno', A, [list(range(m))])
    # the chopping block and the axe
    with at(0.95, 0.3, 0):
        loft('belki', [ring(0.74, 0, 8), ring(0.62, 0.3, 8), ring(0.6, 1.2, 8)], no_ends)
        raw('drewno', ring(0.6, 1.2, 8), [list(range(8))])
        with at(Matrix.Translation((-0.1, 0.0, 1.13)) @ Matrix.Rotation(-0.35, 4, 'Z') @ Matrix.Rotation(-0.8, 4, 'Y')):
            loft('zelazo', [rect(-a, b, -t, t, z) for a, b, t, z in ((0.32, 0.42, 0.015, 0), (0.2, 0.24, 0.1, 0.42), (0.2, 0.22, 0.13, 0.78))], down)
            beam('deski', (0.1, 0, 0.6), (1.75, 0, 0.52), 0.12, 0.18, drop=lambda q, c: q.x < -0.9)
    with at(0.62, -0.68, 0, 0.5):       # a split piece left by the block
        loft('belki', [[(x, a, b) for a, b in ((-0.24, 0), (0.24, 0), (0.02, 0.3))] for x in (-0.42, 0.42)], lambda q, c: q.z < -0.9 or q.y < -0.3)
        loft('drewno', [[(x, a, b) for a, b in ((-0.24, 0), (0.24, 0), (0.02, 0.3))] for x in (-0.42, 0.42)], lambda q, c: q.z < -0.9 or q.y > 0.3)
    # a pail of water
    with at(1.78, -0.6, 0):
        vessel('deski', [(0.36, 0), (0.46, 0.85)], 8, 0.07, 0.68, 'woda')
        hoop('zelazo', 0.395, 0.415, 0.16, 0.28, 8)
        hoop('zelazo', 0.45, 0.465, 0.6, 0.72, 8)


# =============================================================================================== (3) pots
def pot(x, y, r, h, n=7):
    with at(x, y, 0, rng.uniform(0, 1)):
        R = [ring(q * r, z, n) for q, z in ((0.62, 0), (0.98, h * 0.6), (0.82, h - 0.24), (1.04, h - 0.2), (1.04, h))]
        loft('glina', R, down)


def tuft(x, y, z, r, h, n=6, blades=0, br=1.3):
    loft('lisc', [[(x + r * k * math.cos(2 * PI * (i + t) / n) * q, y + r * k * math.sin(2 * PI * (i + t) / n) * q, z + zz * h) for i in range(n) for q in (rng.uniform(0.85, 1.12),)]
                  for k, zz, t in ((0.75, 0, 0), (1.05, 0.45, 0.3))], None if r > 0.7 else down, tip=(x, y, z + h))
    a0 = rng.uniform(0, 1)
    for i in range(blades):
        a = a0 + 2 * PI * i / blades
        d, t = Vector((math.cos(a), math.sin(a), 0)), Vector((-math.sin(a), math.cos(a), 0)) * 0.12
        b, tip = Vector((x, y, z + h * 0.2)) + d * r * 0.6, Vector((x, y, z + h * rng.uniform(0.6, 1.2))) + d * r * br
        for f in ([b - t, b + t, tip], [b + t, b - t, tip]):
            raw('lisc', f, [[0, 1, 2]])


def pots():
    pot(-1.35, 0.35, 0.66, 1.75)
    pot(0.2, 0.35, 0.66, 1.15)
    pot(-0.55, -0.5, 0.44, 0.62)
    # lavender: a sheaf of spikes
    tuft(-1.35, 0.35, 1.7, 0.55, 0.75)
    for i in range(11):
        a, k = 2 * PI * i * 0.618, 0.0 if i == 0 else (0.28 if i % 2 else 0.5)
        lean = Vector((math.cos(a) * k * 0.55, math.sin(a) * k * 0.55, 1.0))
        c = Vector((-1.35 + k * math.cos(a), 0.35 + k * math.sin(a), 2.42 - 0.4 * k + J(0.08)))
        hh = 0.72 - 0.2 * k + J(0.06)
        R3 = [c + lean * hh * 0.25 + Vector((0.115 * math.cos(q + a), 0.115 * math.sin(q + a), 0)) for q in (0, 2 * PI / 3, 4 * PI / 3)]
        raw('wrzos', R3 + [c + lean * hh, c], [[0, 1, 3], [1, 2, 3], [2, 0, 3]] + [[1, 0, 4], [2, 1, 4], [0, 2, 4]][:3 if i % 2 == 0 else 0])
        b = c - lean * 0.35
        raw('lisc', [b + Vector((-0.035, 0, 0)), b + Vector((0.035, 0, 0)), c + lean * 0.08], [[0, 1, 2]])
    # geranium: a round bush of red heads
    tuft(0.2, 0.35, 1.1, 0.72, 0.8, 7)
    for i in range(9):
        a, k = 2 * PI * i * 0.618 + 1, 0.0 if i == 0 else (0.36 if i % 2 else 0.6)
        bloom('kwiaty', 0.2 + k * math.cos(a), 0.35 + k * math.sin(a), 2.0 - 0.85 * k * k, 0.25, 5, (0.6 * k * math.cos(a), 0.6 * k * math.sin(a)))
    # kitchen herbs: pointed leaves
    tuft(-0.55, -0.5, 0.58, 0.36, 0.5, 5, 7, 1.6)
    # the watering can
    with at(1.35, -0.1, 0, -0.45):
        lathe('mosiadz', 7, [(0.46, 0), (0.42, 0.75), (0.22, 0.92)])
        beam('mosiadz', (0.35, 0, 0.2), (0.86, 0, 0.98), 0.15, 0.15, w1=0.1, d1=0.1, ends=False)
        with at(Matrix.Translation((0.83, 0, 0.93)) @ Matrix.Rotation(0.75, 4, 'Y')):
            lathe('mosiadz', 5, [(0.07, 0), (0.2, 0.16)])
        rod('mosiadz', [(-0.38, 0, 0.25), (-0.72, 0, 0.7), (-0.4, 0, 1.2), (0.12, 0, 0.88)], 0.06, 3)


# =============================================================================================== (4) barrel
def barrel_set():
    with at(-0.55, 0.13, 0):
        r, h, n = 0.94, 2.45, 10
        lathe('deski', n, [(r * 0.82, 0), (r, h * 0.36), (r, h * 0.64), (r * 0.82, h)], drop=no_ends)
        for q, a, b in ((0.1, 0.875, 0.9), (0.62, 1.0, 0.985), (0.86, 0.9, 0.865)):
            hoop('zelazo', r * a + 0.03, r * b + 0.03, h * q, h * q + 0.17, n)
        lathe('belki', n, [(r * 0.9, h - 0.02), (r * 0.9, h + 0.12)])
        # the little lantern on the lid
        s, z = 1.0, h + 0.12
        lathe('zelazo', 4, [(0.36, z), (0.32, z + 0.12)], a0=PI / 4)
        lathe('okna', 4, [(0.27, z + 0.12), (0.27, z + 0.74)], drop=no_ends, a0=PI / 4)
        for a in range(4):
            p = ring(0.29, 0, 4, PI / 4)[a]
            beam('zelazo', (p[0], p[1], z + 0.1), (p[0], p[1], z + 0.76), 0.08, 0.08, ends=False)
        lathe('zelazo', 4, [(0.42, z + 0.72), (0.12, z + 1.0), (0.12, z + 1.14)], drop=None, a0=PI / 4)
    # besom leaning on the wall, twigs down
    p, q = Vector((-1.75, 0.3, 0)), Vector((-1.95, WALL - 0.08, 4.3))
    t = (q - p).normalized()
    beam('deski', p + t * 1.0, q, 0.12, 0.12)
    R = []
    for d, w, dd in ((0.0, 0.5, 0.2), (0.75, 0.34, 0.2), (1.3, 0.12, 0.11)):
        c = p + t * d
        R.append([(c.x + w * math.cos(2 * PI * i / 7), c.y + dd * math.sin(2 * PI * i / 7), 0.0 if d == 0 else c.z) for i in range(7)])
    loft('slomka', R, down)
    with at(Matrix.Translation(p + t * 1.02) @ Vector((0, 0, 1)).rotation_difference(t).to_matrix().to_4x4()):
        hoop('belki', 0.27, 0.2, 0, 0.18, 7, 0.75)
    # the sack
    with at(1.2, 0.2, 0, 0.25):
        lathe('slomka', 7, [(0.66, 0), (0.86, 0.45), (0.68, 1.15), (0.2, 1.5), (0.38, 1.78)], jt=0.06, sy=0.88)
        hoop('belki', 0.26, 0.26, 1.42, 1.56, 7, 0.9)


# =============================================================================================== (5) crates
def slatbox(w, d, h, fill):
    """Two boards in front with a dark gap, one a side, open top; nothing is drawn towards the wall."""
    X, Y, t = w / 2, d / 2, 0.1
    raw('belki', [(-X + t, -Y + t, fill), (X - t, -Y + t, fill), (X - t, Y - t, fill), (-X + t, Y - t, fill)], [[0, 1, 2, 3]])
    raw('belki', [(-X, -Y + 0.05, 0), (X, -Y + 0.05, 0), (X, -Y + 0.05, h - 0.1), (-X, -Y + 0.05, h - 0.1)], [[0, 1, 2, 3]])
    H = h / 2
    for k in range(2):
        e, f = J(0.03), J(0.02)
        box('deski', -X - 0.03 + e, X + 0.03 + e, -Y, -Y + t, k * H + 0.03, (k + 1) * H - 0.04 + f, drop=down if k else lambda q, c: q.z < -0.9 or q.y > 0.9)
    for s in (-1, 1):
        a, b = s * X, s * (X - t)
        q = [(a, -Y + t, 0), (a, Y, 0), (a, Y, h - 0.03), (a, -Y + t, h - 0.03), (b, -Y + t, h - 0.03), (b, Y, h - 0.03), (b, Y, fill), (b, -Y + t, fill)]
        raw('deski', q, [f[::s] for f in ([0, 1, 2, 3], [3, 2, 5, 4], [4, 5, 6, 7])])
    raw('deski', [(-X, Y - t, fill), (X, Y - t, fill), (X, Y - t, h), (-X, Y - t, h), (X, Y, h), (-X, Y, h)], [[0, 1, 2, 3], [3, 2, 4, 5]])


def crates():
    with at(-1.15, 0.03, 0):
        slatbox(2.05, 2.1, 0.92, 0.6)
        for i in range(6):          # carrots, their green ends to the back
            with at(Matrix.Translation((-0.76 + i * 0.3, -0.2 + J(0.08), 0.86 + (0.07 if i % 2 else 0))) @ Matrix.Rotation(J(0.35), 4, 'Z') @ Matrix.Rotation(0.18, 4, 'X')):
                q = 0.16 + J(0.015)
                V = [(q * math.cos(a), 0, q * math.sin(a)) for a in (-0.4, PI / 2, PI + 0.4)]
                raw('dynia', V + [(0, -0.66, -0.03), (0, 0.1, 0)], [[0, 1, 3], [1, 2, 3], [1, 0, 4], [2, 1, 4]])
                raw('lisc', [(-0.05, 0.05, 0.02), (0.05, 0.05, 0.02), (0.2, 0.26, 0.3), (-0.12, 0.3, 0.36)], [[0, 1, 2, 3]])
    with at(-1.13, 0.52, 0.9):
        slatbox(1.95, 1.05, 0.78, 0.45)
        for x, y in ((-0.45, -0.04), (0.45, 0.0)):      # cabbages: a pale heart in a ragged collar
            a0, n = rng.uniform(0, 1), 6
            A = [(x + 0.24 * math.cos(a0 + 2 * PI * i / n), y + 0.24 * math.sin(a0 + 2 * PI * i / n), 0.55) for i in range(n)]
            B = [(x + k * math.cos(a0 + 2 * PI * (i + 0.5) / n), y + 0.86 * k * math.sin(a0 + 2 * PI * (i + 0.5) / n), 0.75 + J(0.04)) for i in range(n) for k in (0.5 + J(0.04),)]
            raw('lisc', A + B, [f for i in range(n) for f in ([(i + 1) % n, n + i, i], [n + (i + 1) % n, n + i, (i + 1) % n])])
            lathe('lisc', 6, [(0.27, 0.5), (0.35, 0.82), (0.17, 1.08)], x, y, down, jt=0.05)
    with at(0.76, 0.4, 0):          # apples
        vessel('deski', [(0.5, 0), (0.69, 0.8)], 8, 0.08, 0.7, 'belki')
        hoop('belki', 0.565, 0.62, 0.25, 0.45, 8)
        for i in range(5):
            a = 2 * PI * i / 4 + 0.3
            with at(*((0.33 * math.cos(a), 0.33 * math.sin(a), 0.84) if i < 4 else (0.03, -0.02, 1.08)), rng.uniform(0, 1)):
                raw('jablka', ring(0.25, -0.14, 5) + ring(0.28, 0.07, 5) + [(0, 0, 0.24)],
                    [[k, (k + 1) % 5, 5 + (k + 1) % 5, 5 + k] for k in range(5)] + [[5 + k, 5 + (k + 1) % 5, 10] for k in range(5)], True)
    with at(1.56, -0.38, 0, 0.3):   # the pumpkin: deep ribs, a sunk crown
        n = 10
        rg = lambda r, z, e: [((r if i % 2 else r * e) * math.cos(2 * PI * i / n), (r if i % 2 else r * e) * math.sin(2 * PI * i / n), z) for i in range(n)]
        loft('dynia', [rg(0.46, 0, 0.9), rg(0.7, 0.24, 0.86), rg(0.66, 0.54, 0.86), rg(0.36, 0.78, 0.8)], down, False, (0, 0, 0.68))
        beam('lisc', (0, 0, 0.62), (0.12, 0.05, 1.02), 0.18, 0.18, w1=0.13, d1=0.13)


# ======================================================================================================= objects
def flush(name, k):
    root = SC.collection.objects.link(bpy.data.objects.new(name, None)) or bpy.data.objects[name]
    for m, (vv, ff, sm) in GEO.items():
        nm = 'pdz_%s_%s__%s' % (k, m, COL[m][0])
        me = bpy.data.meshes.new(nm)
        me.from_pydata(vv, [], ff)
        me.materials.append(MATS[m])
        me.polygons.foreach_set('use_smooth', sm)
        b = bmesh.new()
        b.from_mesh(me)
        bmesh.ops.delete(b, geom=[v for v in b.verts if not v.link_faces], context='VERTS')
        bmesh.ops.triangulate(b, faces=[f for f in b.faces if len(f.verts) > 4])
        b.to_mesh(me)
        b.free()
        o = bpy.data.objects.new(nm, me)
        SC.collection.objects.link(o)
        o.parent = root
    GEO.clear()
    return root


ALL = {'bench': bench, 'wood': wood, 'pots': pots, 'barrel': barrel_set, 'crates': crates}
MODELS = {}
for k_ in (arg('--only') or ','.join(ALL)).split(','):
    rng.seed(31)
    ALL[k_]()
    MODELS[k_] = flush('city_door_%s_01' % k_, k_)
    if '--no-glb' not in sys.argv:
        bpy.ops.mesh.primitive_cube_add(size=1, location=(0, 0, 0.5))
        ref = bpy.context.active_object
        ref.name = ref.data.name = 'city_door_%s_01__ref' % k_
        bpy.ops.object.select_all(action='DESELECT')
        for o in (MODELS[k_], *MODELS[k_].children, ref):
            o.select_set(True)
        bpy.ops.export_scene.gltf(filepath=os.path.join(HERE, '%s_%s.glb' % (VER, k_)), use_selection=True, export_format='GLB', export_yup=True, export_apply=True)
        bpy.data.objects.remove(ref)


def wrong_side(root):
    """Share of the player's rays (front half, from eye height) whose first hit is the back of a face = a hole in Roblox."""
    from mathutils.bvhtree import BVHTree
    vv, ff, nm = [], [], []
    for c in root.children:
        o = len(vv)
        vv += [v.co.copy() for v in c.data.vertices]
        ff += [[i + o for i in p.vertices] for p in c.data.polygons]
        nm += [c.name] * len(c.data.polygons)
    T, R, bad, n = BVHTree.FromPolygons(vv, ff), random.Random(1), {}, 0
    for _ in range(20000):
        a, z = R.uniform(-PI, 0), R.uniform(3, 14)
        e = Vector((11 * math.cos(a), 11 * math.sin(a) + 0.9, z))
        d = (Vector((R.uniform(-2.2, 2.2), R.uniform(-1, 1), R.uniform(0, 3))) - e).normalized()
        p, q, i, _d = T.ray_cast(e, d)
        if p is not None:
            n += 1
            if q.dot(d) > 0.02:
                bad[nm[i]] = bad.get(nm[i], 0) + 1
    return n, bad


for k_, o_ in MODELS.items():       # the card's numbers: box, triangles, meshes
    vs = [v.co for c in o_.children for v in c.data.vertices]
    print('CARD', k_, *('%.2f..%.2f' % (min(v[i] for v in vs), max(v[i] for v in vs)) for i in range(3)),
          sum(len(p.vertices) - 2 for c in o_.children for p in c.data.polygons), len(o_.children), wrong_side(o_))
if SHOTS:
    exec(compile(open(os.path.join(HERE, 'scena.py')).read(), 'scena.py', 'exec'))
