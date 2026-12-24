"""Rynek: life on the great square, part three (miasto.rynek-zycie3, R31): the puppet booth, the old linden with its
ring bench, the baker's oven.

    python3 build.py [--only puppet,linden,baker] [--render puppet_1,puppet_1d,...] [--samples 14] [--threads 2] [--no-glb]

1 Blender unit = 1 stud, Z up, front = -Y, pivot = centre of the base on the ground. GLB is Y up. One mesh per
material, `ryz_<model>_<part>__<Roblox material>`, colour in the material, no textures, no lights; root = the game's name,
plus the 1-stud marker cube `<name>__ref`. The geometry kit and the palette are the ones of ../rynek-zycie/build.py."""
import os, sys
HERE = os.path.dirname(os.path.abspath(__file__))
VER = 'v2'
KIT = open(os.path.join(HERE, '../rynek-zycie/build.py')).read()
K2 = open(os.path.join(HERE, '../rynek-zycie2/build.py')).read()
cut = lambda a, b, S=KIT: S[S.index(a):S.index(b)]
exec(compile(KIT[:KIT.index('# =============================================================================================== (a)')], 'kit', 'exec'))
exec(compile(cut('def pleats(', 'def herold():').replace('for s in (1, -1):', 'for s in (1 if x1 > x0 else -1,):'), 'kit2', 'exec'))     # seen from the front only
exec(compile(cut('def bench(', 'def wheel(', K2) + cut('def fan(', '# =============================================================================================== (a) the bard', K2), 'kit3', 'exec'))
for k_, v_ in {  # this round's own colours
        'smok': ('SmoothPlastic', '#587544', 0.85),
        'ochra': ('Fabric', '#8A6234', 0.95),
        'kora': ('Wood', '#5A4A3C', 0.95),
        'lisc': ('Grass', '#55733C', 0.95),
        'lisc_ciemny': ('Grass', '#34502F', 0.95),
        'kamien': ('Slate', '#8E8C88', 0.92),
        'kamien_ciemny': ('Slate', '#5E5C59', 0.95),
        'cegla': ('Brick', '#8A5240', 0.92),
        'cegla_ciemna': ('Brick', '#5B3A31', 0.95),
        'chleb': ('SmoothPlastic', '#B5793A', 0.8),
        'zar': ('Neon', '#FF9A48', 0.4)}.items():
    COL[k_] = v_
    MATS[k_] = material(k_, v_[1], v_[2], 0.42 if v_[0] == 'Neon' else 0)


def fan(m, pts, two=False):
    """A flat leaf; two-sided = two leaves a hair apart."""
    pts = [Vector(p) for p in pts]
    n = sum(((pts[i] - pts[0]).cross(pts[i + 1] - pts[0]) for i in range(1, len(pts) - 1)), Vector()).normalized() * (0.02 if two else 0)
    raw(m, [p + n for p in pts], [list(range(len(pts)))])
    if two:
        raw(m, [p - n for p in pts], [list(range(len(pts)))[::-1]])


def tube(m, pts, r, n=4, y=0.0):
    """A closed bent rod in the xz plane (its frame never twists)."""
    P = [Vector((a, y + r * 0.5 * (i / (len(pts) - 1) - 0.5), b)) for i, (a, b) in enumerate(pts)]       # one strand crosses over the other
    V, F = [], []
    for i, p in enumerate(P):
        t = (P[min(i + 1, len(P) - 1)] - P[max(i - 1, 0)]).normalized()
        u = t.cross(Vector((0, 1, 0)))
        k = r * (0.75 if i in (0, len(P) - 1) else 1)
        V += [p + (Vector((0, 1, 0)) * math.sin(PI / n + 2 * PI * j / n) + u * math.cos(PI / n + 2 * PI * j / n)) * k for j in range(n)]
    for i in range(len(P) - 1):
        F += [[i * n + j, i * n + (j + 1) % n, (i + 1) * n + (j + 1) % n, (i + 1) * n + j] for j in range(n)]
    solid(m, V, F + [list(range(n)), [len(V) - n + j for j in range(n)]])


def side(m, prof, ws, lean=0.0):
    """A head cut out of its side view `prof` [(x, z)]: slices along y, ws = [(y, scale)], scaled round the middle."""
    cx, cz = (sum(p[i] for p in prof) / len(prof) for i in (0, 1))
    loft(m, [[(cx + (x - cx) * k, y, cz + (z - cz) * k) for x, z in prof] for y, k in ws])


# =============================================================================================== (a) the puppet booth
def stripes(p, q, z0, z1, n, first=0, amp=0.07, flare=0.1):
    """A striped cloth wall seen from outside (p -> q runs with the outside on its right): each stripe one soft fold."""
    p, q = Vector((*p, 0)), Vector((*q, 0))
    d = (q - p).normalized()
    o = Vector((d.y, -d.x, 0))
    for i in range(n):
        V = []
        for z, g in ((z1, 0.3), (z0 + 0.4, 0.95), (z0, 1.0)):
            for t, a in ((0, 0), (0.5, 1), (1, 0)):
                V.append(p.lerp(q, (i + t) / n) + o * (flare * (1 - (z - z0) / (z1 - z0)) + amp * a * (0.5 + g)) + Vector((0, 0, z)))
        raw('granat' if (i + first) % 2 else 'plotno', V[:6], [[3, 4, 1, 0], [4, 5, 2, 1]])
        raw('zloto', V[3:], [[3, 4, 1, 0], [4, 5, 2, 1]])


def dragon(x, y, z, yaw):
    """A glove puppet: a neck out of the booth, an open jaw, horns, a crest, two small wings."""
    ring = lambda cx, z, r, k=0.85: [(cx + r * math.cos(2 * PI * i / 6), r * k * math.sin(2 * PI * i / 6), z) for i in range(6)]
    with at(x, y, z, yaw):
        loft('smok', [ring(-0.1, -0.1, 0.52), ring(-0.16, 0.6, 0.44), ring(-0.12, 1.3, 0.33), ring(0.1, 1.75, 0.3)], down)
        with at(0.1, 0, 1.5):
            side('smok', [(-0.45, 0.22), (-0.42, 0.62), (-0.05, 0.82), (0.35, 0.68), (0.85, 0.66), (1.1, 0.5), (1.08, 0.26), (0.3, 0.2)],
                 ((-0.42, 0.68), (-0.26, 1), (0.26, 1), (0.42, 0.68)))
            side('smok', [(-0.2, 0.12), (0.3, 0.08), (0.9, -0.12), (0.88, -0.3), (0.1, -0.2)], ((-0.28, 0.9), (0.28, 0.9)))
            side('bordo', [(-0.1, 0.18), (0.4, 0.14), (0.98, 0.02), (0.9, -0.08), (0.2, 0.02)], ((-0.2, 1), (0.2, 1)))
            for s in (-1, 1):
                for a in (0.62, 0.95):          # teeth
                    lathe('plotno', 3, [(0.08, 0.28), (0, 0.06)], a, s * 0.2, None)
                with at(Matrix.Translation((0.2, s * 0.36, 0.64)) @ Matrix.Rotation(-s * PI / 2, 4, 'X')):
                    lathe('zloto', 6, [(0.17, 0), (0.13, 0.12)])
                    lathe('belki', 4, [(0.08, 0.1), (0.05, 0.15)])
                loft('zloto', [[(-0.2 + 0.13 * math.cos(2 * PI * i / 4), s * 0.22 + 0.13 * math.sin(2 * PI * i / 4), 0.66) for i in range(4)]], down, tip=(-0.72, s * 0.34, 1.2))
        for a, b in ((-0.62, 0.5), (-0.52, 1.0), (-0.42, 1.5)):          # the crest down the neck
            fan('zloto', [(a + 0.05, 0, b - 0.2), (a - 0.28, 0, b + 0.22), (a + 0.16, 0, b + 0.26)], two=True)
        for s in (-1, 1):
            fan('bordo', [(-0.25, s * 0.3, 0.8), (-0.45, s * 0.55, 1.75), (-0.72, s * 1.0, 1.95), (-0.68, s * 0.92, 1.5), (-0.85, s * 1.2, 1.2), (-0.7, s * 0.85, 1.0), (-0.72, s * 0.8, 0.6)], two=True)
            beam('zloto', (-0.24, s * 0.28, 0.8), (-0.46, s * 0.56, 1.8), 0.09, 0.09)
            beam('smok', (0.15, s * 0.3, 0.9), (0.62, s * 0.36, 1.02), 0.16, 0.16)


def knight(x, y, z, yaw):
    """A glove puppet: a pale helm with a dark slit, a red plume and tabard, a striped lance, a round shield."""
    with at(x, y, z, yaw):
        lathe('bordo', 6, [(0.52, -0.1), (0.34, 1.15)], drop=down, sy=0.8)
        lathe('zloto', 6, [(0.42, 0.62), (0.4, 0.76)], drop=no_ends, sy=0.82)
        lathe('plotno', 8, [(0.33, 1.12), (0.42, 1.4), (0.4, 1.78), (0.22, 2.08), (0, 2.14)], drop=down)
        loft('belki', [[(0.44 * math.cos(t), 0.44 * math.sin(t), z) for t in (-1.0, -0.5, 0, 0.5, 1.0)] + [(0, 0.3, z), (0, -0.3, z)] for z in (1.5, 1.65)])
        beam('zloto', (0.45, 0, 1.68), (0.32, 0, 2.02), 0.09, 0.08)
        beam('zloto', (0.36, 0, 1.2), (0.44, 0, 1.56), 0.1, 0.12)
        side('zloto', [(0.14, 2.0), (0.26, 2.42), (-0.2, 2.66), (-0.66, 2.45), (-0.8, 1.8), (-0.5, 1.62), (-0.36, 2.0)], ((-0.15, 0.85), (0.15, 0.85)))
        for s in (-1, 1):
            beam('plotno', (0.0, s * 0.3, 1.0), (0.42, s * 0.5, 0.82), 0.22, 0.22)
        a, b = Vector((-0.5, 0.6, 0.42)), Vector((1.4, 0.72, 1.4))       # the lance, tilted up
        for k in range(4):
            beam('zloto' if k % 2 else 'plotno', a.lerp(b, k / 4), a.lerp(b, (k + 1) / 4), 0.19 - 0.02 * k, 0.19 - 0.02 * k)
        with at(Matrix.Translation((0.5, 0.0, 0.72)) @ Matrix.Rotation(0.35, 4, 'Z') @ Matrix.Rotation(PI / 2, 4, 'Y')):
            lathe('granat', 8, [(0.36, 0), (0.32, 0.1)])
            lathe('zloto', 6, [(0.14, 0.08), (0, 0.2)])


def puppet():
    BY, W, D = 2.55, 2.3, 1.55
    F, B = BY - D, BY + D
    ZS, ZO, ZE = 3.35, 6.75, 7.25          # playboard, top of the opening, eaves
    for x in (-W, W):
        for y in (F, B):
            beam('belki', (x, y, 0), (x, y, ZE + 0.1), 0.34, 0.34, ends=False)
    stripes((-W, F - 0.12), (W, F - 0.12), 0.08, ZS - 0.1, 7)
    stripes((W + 0.12, F), (W + 0.12, B), 0.08, ZE, 5)
    stripes((-W - 0.12, B), (-W - 0.12, F), 0.08, ZE, 5)
    stripes((W, B + 0.12), (-W, B + 0.12), 0.08, ZE, 7)
    # the playboard on two brackets
    box('deski', -W - 0.42, W + 0.42, F - 0.85, F + 0.3, ZS - 0.12, ZS + 0.1, True)
    for x in (-W + 0.1, W - 0.1):
        prism('belki', [(x - 0.14, ZS - 0.12), (x - 0.14, ZS - 0.9), (x + 0.14, ZS - 0.9), (x + 0.14, ZS - 0.12)], F - 0.55, F - 0.1)
    # inside: a night sky with a moon and stars, red cheeks, a dark floor and lid
    yb = BY - 0.1
    raw('granat', [(-W, yb, ZS), (W, yb, ZS), (W, yb, ZE), (-W, yb, ZE)], [[0, 1, 2, 3]])
    for s in (-1, 1):
        raw('bordo', [(s * (W - 0.1), F, ZS), (s * (W - 0.1), yb, ZS), (s * (W - 0.1), yb, ZE), (s * (W - 0.1), F, ZE)], [[0, 1, 2, 3][::s]])
    raw('belki', [(-W, F, ZS), (W, F, ZS), (W, yb, ZS), (-W, yb, ZS)], [[0, 1, 2, 3]])
    raw('belki', [(-W, F, ZE), (W, F, ZE), (W, yb, ZE), (-W, yb, ZE)], [[3, 2, 1, 0]])
    fan('zloto', [(0.05 + 0.5 * math.cos(2 * PI * i / 9), yb - 0.04, 5.75 + 0.5 * math.sin(2 * PI * i / 9)) for i in range(9)])
    raw('granat', [(0.27 + 0.43 * math.cos(2 * PI * i / 9), yb - 0.07, 5.9 + 0.43 * math.sin(2 * PI * i / 9)) for i in range(9)], [list(range(9))])
    for a, b, r in ((-1.25, 5.9, 0.2), (-0.62, 5.35, 0.13), (0.95, 5.65, 0.17), (1.4, 5.25, 0.13), (0.3, 5.0, 0.12)):
        fan('zloto', [(a + (r if i % 2 == 0 else r * 0.42) * math.sin(PI * i / 5), yb - 0.04, b + (r if i % 2 == 0 else r * 0.42) * math.cos(PI * i / 5)) for i in range(10)][::-1])
    raw('smok', [(-W, yb - 0.05, ZS), (W, yb - 0.05, ZS), (W, yb - 0.05, 4.3), (1.2, yb - 0.05, 4.75), (0.5, yb - 0.05, 4.2), (-0.5, yb - 0.05, 4.5), (-1.3, yb - 0.05, 4.1), (-W, yb - 0.05, 4.5)], [list(range(8))])
    # red curtains drawn aside, a red and gold valance
    for s in (-1, 1):
        pleats('bordo', 'zloto', s * (W - 0.12), s * 0.75, F + 0.02, ZS + 0.1, ZO, 5, 0.12, pull=-1)
        lathe('zloto', 6, [(0.42, 4.35), (0.42, 4.55)], s * (W - 0.5), F, no_ends, sy=0.6)
    valance(['bordo', 'zloto'] * 4 + ['bordo'], (-W, F - 0.2, ZO + 0.1), (W, F - 0.2, ZO + 0.1), 0.75, 'point')
    # the crested front board with a gilt rim and a laughing mask
    crest = [(-W - 0.35, 6.65), (W + 0.35, 6.65), (W + 0.4, 7.35), (1.75, 7.45), (1.1, 8.05), (0.6, 8.75), (0, 8.95), (-0.6, 8.75), (-1.1, 8.05), (-1.75, 7.45), (-W - 0.4, 7.35)]
    prism('zloto', crest, F - 0.42, F - 0.22)
    prism('granat', [(x * 0.94, 6.8 + (z - 6.65) * 0.9) for x, z in crest], F - 0.5, F - 0.4, back)
    with at(0, F - 0.5, 7.72):
        prism('plotno', [(0, -0.72), (0.4, -0.5), (0.62, 0.0), (0.6, 0.48), (0.3, 0.68), (-0.3, 0.68), (-0.6, 0.48), (-0.62, 0.0), (-0.4, -0.5)], -0.16, 0, back)
        for s in (-1, 1):
            fan('belki', [(s * 0.14, -0.18, 0.2), (s * 0.28, -0.18, 0.36), (s * 0.46, -0.18, 0.2), (s * 0.28, -0.18, 0.26)][::-s])
        fan('belki', [(-0.42, -0.18, -0.02), (-0.22, -0.18, -0.42), (0, -0.18, -0.52), (0.22, -0.18, -0.42), (0.42, -0.18, -0.02), (0, -0.18, -0.2)])
    # the roof: four hollow gores up to a gilt ball and a pennant
    TZ, RX, RY = 9.6, W + 0.55, D + 0.5
    c = [(-RX, -RY), (RX, -RY), (RX, RY), (-RX, RY)]
    for i in range(4):
        a, b = c[i], c[(i + 1) % 4]
        def fn(u, v, a=a, b=b):
            k = 1 - v
            return ((a[0] + (b[0] - a[0]) * u) * k * 0.96 + 0, BY + (a[1] + (b[1] - a[1]) * u) * k * 0.96, ZE + 0.05 + (TZ - ZE) * (0.55 * v + 0.45 * v * v))
        cols = ['plotno', 'granat', 'plotno', 'granat', 'plotno'] if i % 2 == 0 else ['granat', 'plotno', 'granat']
        cloth(fn, cols, 3)
        if i:
            g = lambda v: (v[0], BY + v[1], ZE + 0.08)
            o = Vector(((a[0] + b[0]), (a[1] + b[1]), 0)).normalized()
            valance(['granat', 'plotno'] * 2 + ['granat'] if i % 2 else ['plotno', 'granat'] * 3 + ['plotno'], g(a), g(b), 0.6, out=o)
    lathe('zloto', 6, [(0.24, TZ - 0.15), (0.12, TZ + 0.05), (0.3, TZ + 0.3), (0.12, TZ + 0.55), (0.05, TZ + 1.35)], 0, BY)
    fan('bordo', [(0, BY, TZ + 1.3), (0, BY, TZ + 0.7), (0.6, BY + 0.05, TZ + 0.83), (1.35, BY - 0.05, TZ + 1.05)], two=True)
    # the play: the dragon against the knight
    dragon(-0.95, F + 0.05, ZS, -0.35)
    knight(0.95, F + 0.0, ZS, PI + 0.45)
    # two lanterns on the ends of the playboard
    for s in (-1, 1):
        lantern(s * (W + 0.02), F - 0.52, ZS + 0.1, 0.95)
    # children's benches: low, two in front turned to the stage, one behind
    bench(-2.0, -1.15, 0.16, 3.0, 1.0), bench(2.1, -1.35, -0.18, 3.0, 1.0, 'deski'), bench(-0.1, -3.45, 0.03, 3.6, 1.05, 'deski')
    # the basket with puppets waiting for their turn: a king, a jester, a green one's snout
    with at(-3.45, 0.55, 0, 0.3):
        lathe('deski', 8, [(0.62, 0), (0.82, 0.95)], drop=no_ends)
        lathe('belki', 8, [(0.88, 0.85), (0.88, 1.03)], drop=no_ends)
        lathe('belki', 8, [(0.88, 1.0), (0, 1.02)])
        for x, y, robe, lx in ((-0.36, -0.2, 'granat', -0.3), (0.38, -0.1, 'bordo', 0.3)):
            with at(Matrix.Translation((x, y, 0.75)) @ Matrix.Rotation(lx, 4, 'Y')):
                lathe(robe, 5, [(0.34, 0), (0.18, 0.62)])
                lathe('plotno', 6, [(0.2, 0.55), (0.27, 0.8), (0.18, 1.04)])
                if robe == 'granat':
                    lathe('zloto', 6, [(0.25, 0.95), (0.33, 1.25)], drop=lambda q, c: q.z < -0.9)
                else:
                    for s in (-1, 1):
                        loft('bordo', [[(s * 0.12 + 0.17 * math.cos(2 * PI * i / 4), 0.2 * math.sin(2 * PI * i / 4), 0.98) for i in range(4)]], down, tip=(s * 0.55, 0, 1.3))
                        lathe('zloto', 4, [(0.09, 1.2), (0, 1.38)], s * 0.55, 0, None)
        with at(0, 0.35, 0.75, 0.4):
            side('smok', [(-0.2, 0), (-0.25, 0.75), (0.1, 0.95), (0.62, 0.8), (0.6, 0.58), (0.18, 0.5), (0.2, 0)], ((-0.2, 0.85), (0.2, 0.85)))
    # a hobby horse leaning on the booth's corner
    with at(3.2, 0.28, 0, 0.0):
        beam('belki', (0.55, -0.3, 0), (-0.05, 0.55, 2.75), 0.15, 0.15)
        with at(-0.02, 0.5, 2.55, -0.3):
            side('deski', [(-0.25, 0), (0.2, -0.05), (0.28, 0.4), (0.78, 0.35), (0.85, 0.62), (0.35, 0.98), (0.12, 1.18), (0.0, 0.98), (-0.3, 0.6)], ((-0.18, 0.9), (0.18, 0.9)))
            fan('plotno', [(-0.2, 0, -0.1), (-0.52, 0, 0.35), (-0.35, 0, 0.8), (0.0, 0, 1.2), (0.12, 0, 0.9), (-0.1, 0, 0.5)][::-1], two=True)
            side('bordo', [(0.5, 0.3), (0.64, 0.3), (0.7, 0.78), (0.56, 0.86)], ((-0.2, 1), (0.2, 1)))
            for s in (-1, 1):
                box('belki', 0.22, 0.34, *sorted((s * 0.17, s * 0.21)), 0.66, 0.78, True)
                loft('deski', [[(0.02, s * 0.06, 0.95), (0.18, s * 0.06, 1.0), (0.18, s * 0.17, 0.95), (0.02, s * 0.17, 0.92)]], down, tip=(0.05, s * 0.16, 1.36))


# =============================================================================================== (b) the old linden
def geo3():
    """The icosahedron with every edge in three: 92 points, 180 faces on the unit sphere."""
    b = bmesh.new()
    bmesh.ops.create_icosphere(b, subdivisions=1, radius=1)
    T = [[v.co.copy() for v in f.verts] for f in b.faces]
    b.free()
    V, F, ix = [], [], {}
    def vid(p):
        p = p.normalized()
        k = tuple(round(c, 4) for c in p)
        if k not in ix:
            ix[k] = len(V)
            V.append(p)
        return ix[k]
    for A, B, C in T:
        g = {(i, j): vid(A + (B - A) * i / 3 + (C - A) * j / 3) for i in range(4) for j in range(4 - i)}
        for i in range(3):
            for j in range(3 - i):
                F.append([g[i, j], g[i + 1, j], g[i, j + 1]])
                if i + j < 2:
                    F.append([g[i + 1, j], g[i + 1, j + 1], g[i, j + 1]])
    return V, F


def crown(blobs, tufts):
    V0, F0 = geo3()
    inside = lambda p, k: any(j != k and sum(((p[i] - q[i]) / (q[3 + i] * 0.9)) ** 2 for i in range(3)) < 1 for j, q in enumerate(blobs))
    sun = Vector((0.25, -0.35, 0.9)).normalized()
    pool = []
    for k, q in enumerate(blobs):
        c, r = Vector(q[:3]), q[3:]
        P = []
        for v in V0:
            s = 1 + 0.2 * noise.noise(v * 1.7 + Vector((k * 7.3, 0, 0))) + 0.13 * noise.noise(v * 4.1 + Vector((0, k * 5.1, 0)))
            f = 0.72 if v.z < -0.35 else 1           # flat underneath
            P.append(c + Vector((v.x * r[0], v.y * r[1], v.z * r[2] * f)) * s)
        for f in F0:
            t = [P[i] for i in f]
            if all(inside(p, k) for p in t):
                continue
            n = (t[1] - t[0]).cross(t[2] - t[0]).normalized()
            m = 'lisc' if n.dot(sun) + 0.35 * noise.noise(sum(t, Vector()) / 3 * 0.8) > 0.25 else 'lisc_ciemny'
            raw(m, t, [[0, 1, 2]])
            pool.append((sum(t, Vector()) / 3, n, m))
    # leaf sprays: flat tipped scales lying down the mass like shingles, they soften the facets and fray the outline
    R = random.Random(7)
    for p, n, m in R.sample([q for q in pool if q[1].z < 0.8], tufts):
        dn = Vector((0, 0, -1)) - n * -n.z
        dn = (dn.normalized() if dn.length > 0.05 else Vector((n.x, n.y, 0)).normalized())
        dn = (dn + n.cross(dn) * R.uniform(-0.5, 0.5)).normalized()
        s, z = n.cross(dn).normalized(), R.uniform(0.6, 0.95)
        V = [p - dn * z * 0.7 - n * 0.05, p + s * z * 0.75 - n * 0.1, p - s * z * 0.75 - n * 0.1, p + dn * z * 0.85 + n * 0.32, p + n * 0.3]
        solid(('lisc' if m == 'lisc_ciemny' and R.random() < 0.4 else m), V, [[0, 1, 4], [1, 3, 4], [3, 2, 4], [2, 0, 4], [0, 1, 3, 2]], lambda q, c, n=n: q.dot(n) < -0.5)


def ring_blocks(r0, r1, z0, z1, n, off=0.0, ms=('kamien', 'kamien_ciemny'), jr=0.05, gap=0.02, skip=(), top=True):
    """A course of blocks round the local axis."""
    for i in range(n):
        if i in skip:
            continue
        a, b = 2 * PI * (i + off + gap) / n, 2 * PI * (i + off + 1 - gap) / n
        r, h = r1 + rng.uniform(-jr, jr), z1 + rng.uniform(-jr, jr) * 0.5
        m = ms[1] if rng.random() < 0.38 else ms[0]
        P = [(r0 * math.cos(a), r0 * math.sin(a)), (r * math.cos(a), r * math.sin(a)), (r * math.cos(b), r * math.sin(b)), (r0 * math.cos(b), r0 * math.sin(b))]
        cc = Vector((math.cos((a + b) / 2), math.sin((a + b) / 2), 0))
        loft(m, [[(x, y, z) for x, y in P] for z in (z0, h)], lambda q, c: q.z < -0.9 or (q.dot(cc) < -0.9) or (not top and q.z > 0.9))


def hang_lantern(x, y, z, top, s=1.0):
    """A lantern on a short cord: from the branch at `top` down to its roof at z + 1.2 s."""
    rod('belki', [(x, y, top), (x, y, z + 1.1 * s)], 0.05, 3)
    lantern(x, y, z, s)


def linden():
    cx, cy = -0.7, 0.95
    with at(cx, cy, 0, 0.2):
        n = 12
        lathe('kamien_ciemny', n, [(2.6, 0), (2.6, 2.0)], drop=no_ends)
        ring_blocks(2.3, 2.85, 0, 1.0, n)
        ring_blocks(2.3, 2.8, 1.0, 2.0, n, 0.5)
        ring_blocks(2.25, 3.02, 2.0, 2.35, n, 0.0, ('kamien', 'kamien'), 0.03)
        lathe('lisc_ciemny', 9, [(2.42, 2.33), (1.5, 2.55), (0, 2.8)], jt=0.06)
        # the ring bench: two planks a segment, stout legs under the joints
        for i in range(n):
            a, b = 2 * PI * (i + 0.012) / n, 2 * PI * (i + 0.988) / n
            for r0, r1 in ((2.93, 3.42), (3.46, 3.98)):
                e, z = rng.uniform(-0.05, 0.05), 1.55 + rng.uniform(-0.03, 0.03)
                P = [((r + (e if r == r1 else 0)) * math.cos(t), (r + (e if r == r1 else 0)) * math.sin(t)) for r, t in ((r0, a), (r1, a), (r1, b), (r0, b))]
                loft('deski', [[(x, y, zz) for x, y in P] for zz in (z - 0.2, z)], down)
            with at(0, 0, 0, a):
                box('belki', 3.05, 3.8, -0.15, 0.15, 0, 1.36, drop=lambda q, c: abs(q.z) > 0.9)
    # the trunk: root lobes, a lean, a burr
    def ring(z, r, dx, dy, lobes, tw=0.0, n=9):
        return [(cx + dx + r * k * math.cos(a), cy + dy + r * k * math.sin(a), z) for i in range(n)
                for a in (2 * PI * i / n + tw,) for k in (1 + (lobes if i % 3 == 0 else -lobes * 0.5) + rng.uniform(-0.05, 0.05),)]
    loft('kora', [ring(2.2, 1.65, 0, 0, 0.28), ring(2.9, 1.12, 0, 0, 0.16, 0.1), ring(4.3, 0.92, 0.12, 0, 0.1, 0.2), ring(5.8, 0.9, 0.2, 0.05, 0.12, 0.3), ring(9.0, 0.6, 0.15, 0.1, 0.1, 0.35)], lambda q, c: abs(q.z) > 0.9)
    for pts, r in ((((-0.3, 0, 5.6), (-1.7, -0.6, 7.2), (-2.7, -0.9, 9.0)), 0.5), (((0.6, 0, 5.9), (1.9, -0.6, 7.3), (3.1, -0.5, 9.2)), 0.5),
                   (((0.2, -0.4, 5.9), (0.4, -1.6, 7.5), (0.6, -2.4, 9.2)), 0.42), (((0.1, 0.4, 6.0), (-0.3, 1.7, 7.7), (-0.2, 2.6, 9.4)), 0.42)):
        rod('kora', [(cx + a, cy + b, c) for a, b, c in pts], r, 5, r1=r * 0.55)
    B = [(0.1, 0.2, 12.5, 2.7, 2.6, 2.35), (-2.45, -0.3, 10.1, 2.2, 2.5, 2.0), (2.9, 0.3, 10.3, 2.5, 2.5, 2.1),
         (0.5, -2.2, 10.0, 2.5, 2.0, 1.9), (-0.2, 2.2, 10.0, 2.7, 1.95, 2.1), (0.1, 0.1, 9.2, 3.3, 2.7, 1.7)]
    crown([(cx + a, cy + b, *q) for a, b, *q in B], 80)
    hang_lantern(cx - 2.5, cy - 1.6, 6.55, 9.6, 1.4)
    hang_lantern(cx + 2.8, cy - 1.3, 6.75, 9.8, 1.4)
    # the game: a round table, a board, pieces, two stools
    tx, ty, h = 2.85, -3.75, 2.45
    lathe('kora', 9, [(1.15, h), (1.18, h + 0.18)], tx, ty, None, jt=0.03)
    lathe('belki', 6, [(0.3, 0.2), (0.2, h)], tx, ty, no_ends)
    for i in range(3):
        a = 0.4 + 2 * PI * i / 3
        beam('belki', (tx + 0.1 * math.cos(a), ty + 0.1 * math.sin(a), 0.3), (tx + 0.85 * math.cos(a), ty + 0.85 * math.sin(a), 0.1), 0.24, 0.24)
    with at(tx, ty, h + 0.18, 0.25):
        box('belki', -0.72, 0.72, -0.72, 0.72, 0, 0.1)
        N, q = 6, 1.26 / 6
        raw('kamien', [(-0.63 + q * (i + a), -0.63 + q * (j + b), 0.115) for i in range(N) for j in range(N) if (i + j) % 2 for a, b in ((0, 0), (1, 0), (1, 1), (0, 1))],
            [[4 * k + i for i in range(4)] for k in range(N * N // 2)])
        for i, j, m, k in ((0, 0, 'kamien', 1), (2, 1, 'kamien', 1.45), (4, 0, 'kamien', 1), (1, 2, 'kamien', 1), (5, 5, 'kora', 1), (3, 4, 'kora', 1.45), (1, 5, 'kora', 1), (4, 3, 'kora', 1)):
            lathe(m, 5, [(0.1, 0.1), (0.055, 0.1 + 0.2 * k), (0.095, 0.1 + 0.28 * k), (0, 0.1 + 0.4 * k)], -0.63 + q * (i + 0.5), -0.63 + q * (j + 0.5))
    for x, y, m in ((4.5, -3.3, 'kora'), (2.45, -4.85, 'kora')):
        lathe(m, 7, [(0.55, 1.35), (0.58, 1.55)], x, y, None, jt=0.04)
        for i in range(3):
            a = 0.3 + 2 * PI * i / 3
            beam('belki', (x + 0.5 * math.cos(a), y + 0.4 * math.sin(a), 0), (x + 0.3 * math.cos(a), y + 0.3 * math.sin(a), 1.4), 0.15, 0.15, ends=False)


# =============================================================================================== (c) the baker
PRETZ = [(-0.46, -0.62), (-0.12, -0.12), (0.12, 0.14), (0.5, 0.5), (0.88, 0.4), (0.96, -0.05), (0.62, -0.58), (0, -0.8)]
PRETZ += [(-a, b) for a, b in PRETZ[-2::-1]]


def pretzel(k, r, n=3):
    tube('chleb', [(a * k, b * k) for a, b in PRETZ], r * k, n)


def loaf(x, y, z, r=0.42, h=0.42, L=1.0, yaw=0.0, cuts=2, n=6):
    """A round loaf, or a long one with L > 1, floury slashes across its back."""
    with at(Matrix.Translation((x, y, z)) @ Matrix.Rotation(yaw, 4, 'Z') @ Matrix.Diagonal((L, 1, 1, 1))):
        lathe('chleb', n, [(r * 0.86, 0), (r, h * 0.42), (r * 0.58, h)], a0=0.0)
        for i in range(cuts):
            c = (i - (cuts - 1) / 2) * r * 0.5
            w = 0.05 / L
            raw('plotno', [(c - w - 0.06 / L, -r * 0.44, h + 0.012), (c + w - 0.06 / L, -r * 0.44, h + 0.012), (c + w + 0.06 / L, r * 0.44, h + 0.012), (c - w + 0.06 / L, r * 0.44, h + 0.012)], [[0, 1, 2, 3]])


def baker():
    OX, OY, R, ZB = -3.0, 1.2, 2.15, 2.3
    pick = lambda: 'cegla_ciemna' if rng.random() < 0.3 else 'cegla'
    with at(OX, OY, 0):
        # the plinth of heavy blocks, a wood hole in its front
        n = 10
        o = -0.5 - n / 4
        skip = (0,)
        raw('belki', [(-0.95, -R + 0.1, 0), (0.95, -R + 0.1, 0), (0.95, -R + 0.1, ZB - 0.2), (-0.95, -R + 0.1, ZB - 0.2)], [[0, 1, 2, 3]])
        far = (4, 5, 6)         # one tall block each at the back
        ring_blocks(R - 0.3, R + 0.25, 0, 1.15, n, o, ('cegla_ciemna', 'cegla_ciemna'), 0.05, skip=skip + far)
        ring_blocks(R - 0.3, R + 0.22, 1.15, 2.0, n, o, ('cegla_ciemna', 'cegla_ciemna'), 0.05, skip=skip + far)
        ring_blocks(R - 0.3, R + 0.24, 0, 2.0, n, o, ('cegla_ciemna', 'cegla_ciemna'), 0.05, skip=[i for i in range(n) if i not in far])
        ring_blocks(0.2, R + 0.38, 2.0, ZB, n, o, ('cegla_ciemna', 'cegla_ciemna'), 0.03, gap=0.004)
        for a, b in ((-0.42, 0.24), (0.02, 0.26), (0.44, 0.22), (-0.2, 0.62), (0.24, 0.64)):       # logs
            with at(Matrix.Translation((a, -R - 0.32 + rng.uniform(-0.1, 0.1), b)) @ Matrix.Rotation(-PI / 2, 4, 'X')):
                lathe('deski', 6, [(0.21, 0), (0.21, 0.6)], drop=lambda q, c: q.z > 0.9)
        # the dome: a dark core, five courses of bricks with staggered joints; the front is left for the mouth
        prof = [(R - 0.06, ZB), (R - 0.02, ZB + 0.55), (R * 0.88, ZB + 1.1), (R * 0.68, ZB + 1.6), (R * 0.4, ZB + 1.98), (0, ZB + 2.12)]
        lathe('cegla_ciemna', 12, prof, smooth=False)
        for k in range(5):
            (r0, z0), (r1, z1) = prof[k], prof[k + 1]
            m = (14, 14, 12, 9, 5)[k]
            for i in range(m):
                a, b = (2 * PI * (i + t + 0.5 * (k % 2)) / m for t in (0.035, 0.965))
                if math.cos((a + b) / 2 + PI / 2) > (0.86 if k < 3 else 2):
                    continue
                e = 0.1 + rng.uniform(-0.03, 0.05)
                P = lambda r, z, t, x: Vector(((r + x) * math.cos(t), (r + x) * math.sin(t), z + x * 0.5))
                za, zb_ = z0 + 0.03, z1 - 0.03
                r1_ = max(r1, 0.12)
                V = [P(r0, za, a, 0), P(r0, za, b, 0), P(r1_, zb_, b, 0), P(r1_, zb_, a, 0), P(r0, za, a, e), P(r0, za, b, e), P(r1_, zb_, b, e), P(r1_, zb_, a, e)]
                raw(pick(), V, [[4, 5, 6, 7], [2, 3, 7, 6], [1, 2, 6, 5], [3, 0, 4, 7]])
        # the mouth: a soot-dark throat, embers, flames, two logs, an arch of nine bricks
        y0 = -R - 0.6
        arch = [(0.85 * math.cos(PI * i / 6), ZB + 0.55 + 0.75 * math.sin(PI * i / 6)) for i in range(7)]
        arch = [(0.85, ZB)] + arch + [(-0.85, ZB)]
        V = [(x, y, z) for y in (y0, y0 + 0.64) for x, z in arch]
        k = len(arch)
        raw('belki', V, [[i, i + 1, k + i + 1, k + i] for i in range(k - 1)])
        raw('zar', [(x, y0 + 0.62, z) for x, z in arch], [list(range(k))])
        loft('zar', [rect(-0.8, 0.8, y0 + 0.12, y0 + 0.63, ZB), rect(-0.5, 0.55, y0 + 0.3, y0 + 0.62, ZB + 0.26)], down)
        beam('belki', (-0.62, y0 + 0.2, ZB + 0.2), (0.5, y0 + 0.42, ZB + 0.34), 0.2, 0.2)
        beam('belki', (0.62, y0 + 0.18, ZB + 0.18), (-0.35, y0 + 0.46, ZB + 0.46), 0.18, 0.18)
        for i in range(9):
            a, b = PI * (i + 0.04) / 9, PI * (i + 0.96) / 9
            P = [(r * math.cos(t), ZB + 0.55 + (r - (0.1 if r < 1 else 0.05)) * math.sin(t)) for r, t in ((0.85, a), (1.32 + (0.12 if i == 4 else 0), a), (1.32 + (0.12 if i == 4 else 0), b), (0.85, b))]
            prism('cegla' if i % 2 else 'cegla_ciemna', P, y0 - 0.06, y0 + 0.9, back)
        for s in (-1, 1):
            box('cegla', *sorted((s * 0.85, s * 1.34)), y0 - 0.06, y0 + 0.9, ZB, ZB + 0.55)
        box('cegla_ciemna', -1.5, 1.5, y0 - 0.45, y0 + 0.5, ZB - 0.28, ZB + 0.02, True)        # the shelf
        loaf(0.95, y0 - 0.25, ZB + 0.02, 0.34, 0.36)
        # the chimney at the back of the dome
        for i in range(6):
            w = 0.62 - 0.02 * i + rng.uniform(-0.03, 0.03)
            z = ZB + 1.3 + i * 0.52
            box('cegla_ciemna' if i in (0, 3) else 'cegla', -w, w, 0.75 - w, 0.75 + w, z, z + 0.5)
        z = ZB + 1.3 + 6 * 0.52
        box('cegla_ciemna', -0.46, 0.46, 0.29, 1.21, ZB + 1.3, z, drop=no_ends)
        box('cegla_ciemna', -0.78, 0.78, -0.03, 1.53, z, z + 0.28, True)
        box('belki', -0.4, 0.4, 0.35, 1.15, z + 0.28, z + 0.3)
    # the peel leaning on the dome
    beam('deski', (-1.0, -1.9, 0), (-1.15, 0.0, 4.4), 0.14, 0.14)
    loft('deski', [[(-1.15 + a, 0.0 + b, 4.3 + c) for a, b, c in q] for q in (((-0.12, -0.05, 0), (0.12, -0.05, 0), (0.12, 0.05, 0), (-0.12, 0.05, 0)),
         ((-0.45, 0.1, 0.35), (0.45, 0.1, 0.35), (0.45, 0.2, 0.35), (-0.45, 0.2, 0.35)), ((-0.42, 0.45, 1.25), (0.42, 0.45, 1.25), (0.42, 0.55, 1.25), (-0.42, 0.55, 1.25)))])
    # the bread rack: the back wall of the stall, its uprights carry the canvas
    X0, X1, YR, YF, ZR, ZF = -0.45, 5.15, 3.35, -1.95, 8.5, 6.75
    for x in (X0, X1):
        beam('belki', (x, YR, 0), (x, YR, ZR), 0.4, 0.4, ends=False)
        box('belki', x - 0.34, x + 0.34, YF - 0.34, YF + 0.34, 0, 0.4, jt=0.03)
        beam('belki', (x, YF, 0.3), (x, YF, ZF), 0.38, 0.38, w1=0.33, d1=0.33, ends=False)
        beam('belki', (x, YF - 0.1, ZF - 0.1), (x, YR + 0.1, ZR - 0.1), 0.24, 0.28)
    for y, h in ((YF, ZF), (YR, ZR)):
        beam('belki', (X0 - 0.3, y, h), (X1 + 0.3, y, h), 0.3, 0.32)
    for x, s in ((X0, 1), (X1, -1)):
        beam('belki', (x, YF, ZF - 1.3), (x + s * 1.2, YF, ZF - 0.1), 0.2, 0.22, ends=False)
    for i in range(5):
        a, w = X0 + 0.15 + i * (X1 - X0 - 0.3) / 5, (X1 - X0 - 0.3) / 5
        q = 0.05 if i % 2 else 0
        box('belki' if i in (0, 3) else 'deski', a - 0.03, a + w + 0.03, YR - 0.02 + q, YR + 0.12 + q, 0.1, 6.35 + rng.uniform(-0.15, 0.15))
    for z, items in ((1.9, ((0.9, 1.5), (3.6, 1.5))), (3.55, ((0.55, 1.0), (1.55, 1.0), (2.95, 1.7), (4.4, 1.0))), (5.15, ((0.9, 1.6), (2.6, 1.0), (4.1, 1.5)))):
        beam('deski', (X0, YR - 0.55, z - 0.08), (X1, YR - 0.55, z - 0.08), 1.05, 0.16)
        for x, L in items:
            loaf(x, YR - 0.6 + rng.uniform(-0.08, 0.08), z, 0.48 if L == 1 else 0.4, rng.uniform(0.46, 0.56), L, rng.uniform(-0.12, 0.12), 0)
    # the canvas
    n = 7
    cols = ['ochra' if i % 2 == 0 else 'plotno' for i in range(n)]
    pr = [(YR + 0.4, ZR - 0.2), (YR, ZR + 0.28), (0.8, 7.75), (YF - 0.05, ZF + 0.24), (YF - 1.0, ZF - 0.22)]
    def fn(u, v):
        k = v * (len(pr) - 1)
        i = min(int(k), len(pr) - 2)
        a, b = pr[i], pr[i + 1]
        t = k - i
        return (X0 - 0.35 + (X1 - X0 + 0.7) * u, a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t)
    cloth(fn, cols, len(pr) - 1)
    y, z = pr[-1]
    valance(cols, (X0 - 0.35, y, z + 0.02), (X1 + 0.35, y, z + 0.02), 0.9)
    # the house sign: a great pretzel standing on the front beam above the canvas
    mx = (X0 + X1) / 2
    for s in (-0.35, 0.35):
        beam('belki', (mx + s, YF - 0.05, ZF), (mx + s, YF - 0.05, ZF + 1.0), 0.14, 0.14)
    with at(mx, YF - 0.12, ZF + 1.75):
        pretzel(1.25, 0.18, 4)
    # the counter
    C0, C1, CZ = X0 + 0.45, X1 - 0.45, 3.0
    for k in range(2):
        e = rng.uniform(-0.08, 0.08)
        box('deski', C0 + e, C1 + e, -2.75 + k * 0.76 + 0.015, -2.75 + k * 0.76 + 0.74, CZ - 0.2, CZ + rng.uniform(-0.01, 0.03), True)
    for i in range(6):
        w = (C1 - C0 - 0.3) / 6
        a = C0 + 0.15 + i * w
        box('deski' if i % 3 else 'belki', a - 0.02, a + w + 0.02, -2.5 + 0.04 * (i % 2), -2.36, 0.05, CZ - 0.2, drop=down)
    for x in (C0 + 0.15, C1 - 0.15):
        box('belki', x - 0.15, x + 0.15, -2.52, -1.4, 0, CZ - 0.18, drop=down)
    for x, y, r, L in ((0.55, -1.75, 0.46, 1.0), (1.5, -1.6, 0.46, 1.0), (0.95, -2.35, 0.46, 1.0)):
        loaf(x, y, CZ + 0.02, r, 0.5, L, rng.uniform(-0.3, 0.3))
    loaf(1.02, -2.0, CZ + 0.45, 0.44, 0.46, 1.0, 0.5)
    with at(Matrix.Translation((2.95, -2.05, CZ + 0.47)) @ Matrix.Rotation(0.95, 4, 'X')):       # a tilted board with pretzels
        box('belki', -0.95, 0.95, -0.55, 0.62, 0.0, 0.1, True)
        for a, b in ((-0.47, 0.1), (0.47, 0.06)):
            with at(Matrix.Translation((a, b, 0.17)) @ Matrix.Rotation(-PI / 2, 4, 'X')):
                pretzel(0.46, 0.2, 3)
    beam('belki', (2.95, -1.45, CZ), (2.95, -1.75, CZ + 0.8), 0.14, 0.14)
    lantern(4.3, -2.05, CZ, 1.1)
    vv, ff, sm = GEO.pop('okna')         # one Neon for the embers and the lamp
    raw('zar', vv, ff)
    # flour: two full sacks and an open one, a scoop in it; a basket of long loaves
    sack(4.6, -3.45, 0, 0.95, yaw=0.4)
    with at(3.35, -3.5, 0, 0.2):
        lathe('plotno', 6, [(0.62, 0), (0.82, 0.5), (0.72, 1.1), (0.8, 1.3), (0.62, 1.32), (0.55, 1.15), (0, 1.35)], jt=0.05)
        beam('deski', (0.1, 0.0, 1.15), (0.55, -0.15, 1.95), 0.13, 0.13)
    with at(0.15, -3.45, 0):
        lathe('deski', 8, [(0.5, 0), (0.68, 1.0)], drop=no_ends)
        lathe('belki', 8, [(0.74, 0.88), (0.74, 1.08)], drop=no_ends)
        lathe('belki', 8, [(0.74, 1.05), (0, 1.07)])
        for a, b, c, d in ((-0.3, 0.1, -0.5, 0.15), (0.05, 0.2, 0.0, 0.35), (0.3, 0.0, 0.5, 0.1), (0.0, -0.25, -0.1, -0.4)):
            rod('chleb', [(a, b, 0.75), (a + (c - a) * 0.7, b + (d - b) * 0.7, 1.7), (c, d, 2.0)], 0.17, 4, r1=0.04)


# ======================================================================================================= objects
exec(compile(cut('def flush(', "ALL = {'ogrodek'").replace('tris > 3500', 'tris > 2600'), 'kit4', 'exec'))
ALL = {'puppet': (puppet, 'city_rynek_puppet_01'), 'linden': (linden, 'city_rynek_linden_01'), 'baker': (baker, 'city_rynek_baker_01')}
MODELS = {}
for k_ in (arg('--only') or ','.join(ALL)).split(','):
    rng.seed(31)
    ALL[k_][0]()
    for vv, _, _ in GEO.values():       # leaning timbers end flat on the ground
        for v in vv:
            v.z = max(v.z, 0.0)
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
