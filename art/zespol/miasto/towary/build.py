"""Four merchants' displays standing under the windows of the main streets (miasto.towary).

    OUT=<dir> python3 build.py [--only cloth,veg,pottery,spices] [--render razem_1,cloth_1d,...] [--samples 14] [--no-glb]

1 Blender unit = 1 stud, Z up, front = -Y, pivot = (0, 0, 0) on the ground; THE WALL is the plane y = +1.1 in all four
(as in ../przy-drzwiach). GLB is Y up. One mesh per material, `twr_<set>_<part>__<Roblox material>`, no textures, no lights;
plus the 1-stud marker cube `<name>__ref`. Limits per set: 1200 triangles, 6 meshes, 4.6 x 2.0 x 2.3 studs.
Kit and palette: ../rynek-zycie/build.py; `ring`, `vessel` and the checks: ../przy-drzwiach/build.py."""
import os, sys
HERE = os.path.dirname(os.path.abspath(__file__))
VER = 'v2'
KIT = open(os.path.join(HERE, '../rynek-zycie/build.py')).read()
exec(compile(KIT[:KIT.index('# =============================================================================================== (a)')], 'kit', 'exec'))
DOOR = open(os.path.join(HERE, '../przy-drzwiach/build.py')).read()
cut = lambda a, b: compile(DOOR[DOOR.index(a):DOOR.index(b)], 'door', 'exec')
for k_, v_ in {
        'granat': ('Fabric', '#2A3448', 0.95),
        'czerwien': ('Fabric', '#843F37', 0.95),
        'ochra': ('Fabric', '#A08340', 0.95),
        'zielen': ('Fabric', '#4A6644', 0.95),
        'krem': ('Fabric', '#C2B596', 0.97),
        'glina': ('SmoothPlastic', '#96583F', 0.85),
        'szkliwo': ('SmoothPlastic', '#3F6468', 0.4),
        'kremowa': ('SmoothPlastic', '#C2B596', 0.6),
        'dynia': ('SmoothPlastic', '#A5632E', 0.75),
        'rzepa': ('SmoothPlastic', '#C2B08C', 0.75),
        'jablka': ('SmoothPlastic', '#8C3A33', 0.6),
        'worek': ('Fabric', '#8F8267', 0.97),
        'kurkuma': ('SmoothPlastic', '#A17F3A', 0.7),
        'zielenina': ('Grass', '#5F7F48', 0.95),
        'papryka': ('SmoothPlastic', '#7E392C', 0.9),
        'lawenda': ('SmoothPlastic', '#6B5688', 0.9)}.items():
    COL[k_] = v_
    MATS[k_] = material(k_, v_[1], v_[2])
WALL = 1.1
J = lambda a: rng.uniform(-a, a)
exec(cut('def ring(', 'def hoop('))
hidden = lambda q, c: q.z < -0.9 or q.y > 0.9      # never seen: from below and from the wall


def along(p, q):
    """Local frame at p with z towards q."""
    p, t = Vector(p), Vector(q) - Vector(p)
    return Matrix.Translation(p) @ Vector((0, 0, 1)).rotation_difference(t.normalized()).to_matrix().to_4x4(), t.length


def board(m, x0, x1, y0, y1, z0, z1, drop=hidden):
    """A plank that is not quite straight."""
    e = [J(0.025) for _ in range(4)]
    loft(m, [rect(x0 + e[0], x1 + e[1], y0, y1, z0), rect(x0 + e[2], x1 + e[3], y0 + 0.02, y1, z1 + e[0])], drop)


# =============================================================================================== (1) cloth
def roll(m, p, q, r, n=9, line='krem', ends=(0, 1), turns=1.6):
    """A bolt of cloth: a soft cylinder, the winding drawn on its visible ends."""
    M, h = along(p, q)
    with at(M):
        lathe(m, n, [(r * 0.97, 0), (r * 1.03, h * 0.5), (r * 0.97, h)], drop=no_ends, smooth=True, a0=0)
        for e in ends:
            z, w = (h, 1) if e else (0, -1)
            raw(m, ring(r * 0.97, z, n), [list(range(n))[::w]])
            K = 10
            V = []
            for k in range(K + 1):
                a, rr = 2 * PI * turns * k / K, r * (0.12 + 0.72 * k / K)
                V += [(rr * math.cos(a), rr * math.sin(a), z + w * 0.014), ((rr + r * 0.13) * math.cos(a), (rr + r * 0.13) * math.sin(a), z + w * 0.014)]
            raw(line, V, [[2 * k, 2 * k + 1, 2 * k + 3, 2 * k + 2][::w] for k in range(K)])


def cloth_set():
    T = 1.12
    for y0, y1 in ((-0.58, 0.2), (0.24, 1.05)):
        board('deski', -2.26, 1.02, y0, y1, T - 0.17, T, lambda q, c: q.y > 0.9)
    for x in (-2.1, 0.72):
        loft('deski', [rect(x, x + 0.2, -0.46, 0.95, 0), rect(x, x + 0.2, -0.38, 0.95, T - 0.15)], no_ends)
    board('deski', -1.92, 0.74, -0.36, 0.9, 0.24, 0.36)
    # below: rolls lying with their ends to the street
    for i, m in enumerate(('zielen', 'krem')):
        x = -1.66 + i * 0.5
        roll(m, (x, -0.42 + J(0.05), 0.59), (x + J(0.03), 0.8, 0.59), 0.225, 7, 'deski' if m == 'krem' else 'krem', (0,), 1.3)
    # a pyramid of bolts, their wound ends to the street
    P6 = [('granat', 0, 0), ('ochra', 1, 0), ('zielen', 2, 0), ('krem', 0.5, 1), ('granat', 1.5, 1), ('ochra', 1, 2)]
    for m, i, j in P6:
        x, z, r = -1.97 + i * 0.385, T + 0.19 + j * 0.325, 0.192
        roll(m, (x, -0.46 + 0.07 * j + J(0.04), z), (x + J(0.02), 0.85, z), r, 8, 'deski' if m == 'krem' else 'krem', (0,), 1.4)
    # the red bolt, its end drawn over the edge of the counter
    X0, X1, R = -0.86, 0.36, 0.33
    roll('czerwien', (X0 - 0.06, 0.42, T + R), (X1 + 0.06, 0.42, T + R), R, 9)
    P = [(0.36, T + 0.03), (-0.2, T + 0.035), (-0.56, T + 0.04), (-0.68, T - 0.08), (-0.71, 0.6), (-0.76, 0.14)]
    N = 9
    V = []
    for k, (y, zz) in enumerate(P):
        for i in range(N + 1):
            u = i / N
            f = max(0, k - 2) / 3
            V.append((X0 + (X1 - X0) * u + (u - 0.5) * 0.1 * f, y + 0.055 * f * (1 if i % 2 else -1), zz + (0.08 * math.sin(u * 5.0) * f if k == 5 else 0)))
    raw('czerwien', V, [[k * (N + 1) + i, (k + 1) * (N + 1) + i, (k + 1) * (N + 1) + i + 1, k * (N + 1) + i + 1] for k in range(len(P) - 1) for i in range(N)])
    for i, w in ((0, 1), (N, -1)):       # the sides of the hanging part, back to the counter
        A = [V[k * (N + 1) + i] for k in range(2, 6)]
        raw('czerwien', A + [(x, -0.5, zz) for x, _, zz in A], [[k, 4 + k, 5 + k, k + 1][::w] for k in range(3)])
    # a woven border near the hem
    q = lambda i, t: Vector(V[4 * (N + 1) + i]).lerp(Vector(V[5 * (N + 1) + i]), t) + Vector((0, -0.016, 0))
    raw('ochra', [q(i, t) for t in (0.6, 0.82) for i in range(N + 1)], [[i, N + 1 + i, N + 2 + i, i + 1] for i in range(N)])
    # behind it, against the wall, and a thick one at the right
    roll('ochra', (-0.94, 0.86, T + 0.65), (0.34, 0.84, T + 0.67), 0.225, 8)
    roll('krem', (0.7, -0.44, T + 0.24), (0.74, 0.9, T + 0.24), 0.24, 9, 'deski', (0,), 1.8)
    # the basket of standing bolts
    with at(1.66, 0.28, 0):
        vessel('deski', [(0.48, 0), (0.58, 0.5), (0.6, 0.86)], 9, 0.08, 0.7, 'deski')
    for m, x, y, dx, h in (('zielen', 1.38, 0.5, -0.12, 2.2), ('ochra', 1.84, 0.56, 0.1, 2.26), ('granat', 1.52, 0.02, -0.1, 1.72), ('krem', 1.92, 0.1, 0.14, 1.9)):
        roll(m, (x, y, 0.6), (x + dx, y + 0.12, h - 0.05), 0.21, 8, 'deski' if m == 'krem' else 'krem', (1,), 1.4)


# =============================================================================================== (2) vegetables
def tray(x0, x1, y0, y1, h, fill):
    """A slatted box: two level boards to the street, plain boards round, a dark bed."""
    t = 0.09
    raw('belki', rect(x0 + t, x1 - t, y0 + t, y1 - t, fill), [[0, 1, 2, 3]])
    raw('belki', [(x0, y0 + 0.05, 0), (x1, y0 + 0.05, 0), (x1, y0 + 0.05, h - 0.06), (x0, y0 + 0.05, h - 0.06)], [[0, 1, 2, 3]])
    for a, b in ((0.0, h * 0.45), (h * 0.56, h)):
        board('deski', x0 - 0.02, x1 + 0.02, y0, y0 + t, a, b, down)
    for a, b in ((x0, x0 + t), (x1 - t, x1)):
        box('deski', a, b, y0 + t, y1 - t, 0, h - 0.03, drop=lambda q, c: q.z < -0.9 or abs(q.y) > 0.9)
    box('deski', x0, x1, y1 - t, y1, 0, h + 0.03, drop=hidden)


def cabbage(x, y, z, s=1.0):
    """A smooth round heart in a loose ragged collar, pale ribs on the leaves."""
    n, a0 = 6, rng.uniform(0, 1)
    P = lambda a, k, h: (x + k * s * math.cos(a), y + k * s * math.sin(a), z + h * s)
    for i in range(n):
        a = a0 + 2 * PI * i / n
        V = [P(a - 0.42, 0.2, 0.08), P(a + 0.42, 0.2, 0.08), P(a + 0.5, 0.41, 0.26 + J(0.04)), P(a, 0.5, 0.34 + J(0.05)), P(a - 0.5, 0.41, 0.26 + J(0.04))]
        raw('zielenina', V, [[1, 2, 3, 4, 0][::-1]])
        raw('rzepa', [P(a - 0.07, 0.27, 0.2), P(a + 0.07, 0.27, 0.2), P(a, 0.45, 0.335)], [[0, 2, 1]])
    lathe('zielenina', 7, [(0.24 * s, z + 0.08), (0.3 * s, z + 0.26 * s), (0.2 * s, z + 0.44 * s), (0, z + 0.51 * s)], x, y, down, smooth=True)


def carrot(x, y, z, yaw):
    with at(Matrix.Translation((x, y, z)) @ Matrix.Rotation(yaw, 4, 'Z') @ Matrix.Rotation(0.12, 4, 'X')):
        V = [(0.12 * math.cos(a), 0, 0.12 * math.sin(a)) for a in (-0.4, PI * 0.28, PI * 0.72, PI + 0.4)]
        raw('dynia', V + [(0, -0.56, -0.02), (0, 0.07, 0)], [[k, k + 1, 4] for k in range(3)] + [[k + 1, k, 5] for k in range(3)], True)
        raw('zielenina', [(-0.05, 0.03, 0.02), (0.05, 0.03, 0.02), (0.17, 0.2, 0.2), (0.02, 0.24, 0.27), (-0.14, 0.2, 0.18)], [[0, 1, 2], [0, 2, 3], [0, 3, 4]])


def pumpkin(x, y, z, r):
    n = 14
    rg = lambda q, zz: [(x + q * r * (1 if i % 2 else 0.78) * math.cos(2 * PI * i / n), y + q * r * (1 if i % 2 else 0.78) * math.sin(2 * PI * i / n), z + zz * r) for i in range(n)]
    loft('dynia', [rg(0.7, 0), rg(1, 0.42), rg(0.92, 0.85), rg(0.45, 1.16)], down, True, (x, y, z + r * 1.02))
    beam('zielenina', (x, y, z + r), (x + r * 0.2, y, z + r * 1.5), r * 0.28, r * 0.28, w1=r * 0.18, d1=r * 0.18, drop=down)


def heap(m, x, y, z, w, d, nx, ny, r, top):
    """Round fruit in rows, a second layer in the hollows."""
    dx, dy = w / nx, d / ny
    for j in range(ny):
        for i in range(nx):
            fruit(m, x + (i + 0.5) * dx + J(0.02), y + (j + 0.5) * dy + J(0.02), z + J(0.02), r + J(0.015))
    for i, j in top:
        fruit(m, x + i * dx, y + j * dy, z + r * 1.1, r + J(0.015))


def veg():
    A = 0.42
    # the stand: two sloping side boards, a level rail between them
    for x in (-2.12, 0.62):
        S = [(-0.62, 0), (0.98, 0), (0.98, 1.56), (-0.62, 0.8)]
        loft('belki', [[(x + o, y, z) for y, z in S] for o in (0, 0.18)], hidden)
    board('deski', -1.98, 0.66, -0.68, -0.58, 0.34, 0.62)
    with at(Matrix.Translation((0, -0.68, 0.84)) @ Matrix.Rotation(A, 4, 'X')):
        box('deski', -2.24, 0.92, 0, 1.8, -0.1, 0.02, True, back)
        with at(0, 0.03, 0.02):
            tray(-2.18, -1.18, 0, 0.8, 0.3, 0.14)
            tray(-1.13, -0.17, 0, 0.8, 0.3, 0.14)
            tray(-0.12, 0.86, 0, 0.8, 0.3, 0.14)
            for i in range(7):
                carrot(-1.98 + (i % 4) * 0.2 + (0.1 if i > 3 else 0), 0.6 + J(0.03), 0.24 + (0.15 if i > 3 else 0), J(0.2))
            heap('rzepa', -1.03, 0.1, 0.24, 0.76, 0.6, 3, 2, 0.17, ((1, 1), (2, 1)))
            for x, y, z in ((-0.86, 0.38, 0.55), (-0.42, 0.36, 0.55), (-0.65, 0.58, 0.42)):
                raw('zielenina', [(x - 0.05, y, z), (x + 0.05, y, z), (x + 0.14, y + 0.03, z + 0.2), (x - 0.12, y + 0.05, z + 0.23)], [[0, 1, 2, 3]])
            pumpkin(0.37, 0.4, 0.13, 0.37)
        with at(0, 0.87, 0.02):
            tray(-2.14, -0.72, 0, 0.86, 0.32, 0.16)
            tray(-0.66, 0.82, 0, 0.86, 0.32, 0.16)
            for x, y, s in ((-1.86, 0.44, 0.92), (-1.43, 0.36, 1.0), (-0.99, 0.46, 0.92)):
                cabbage(x, y, 0.16, s)
            heap('jablka', -0.52, 0.12, 0.27, 1.2, 0.64, 4, 2, 0.185, ((1, 1), (2, 1), (3, 1)))
    # the basket of apples on the ground
    with at(1.62, -0.12, 0):
        vessel('deski', [(0.46, 0), (0.6, 0.45), (0.64, 0.82)], 10, 0.09, 0.66, 'belki')
        raw('belki', ring(0.565, 0.34, 10, PI / 10) + ring(0.625, 0.5, 10, PI / 10), [[i, (i + 1) % 10, 10 + (i + 1) % 10, 10 + i] for i in range(10)])
        for i in range(6):
            a = 2 * PI * i / 5 + 0.3
            fruit('jablka', *((0.34 * math.cos(a), 0.34 * math.sin(a), 0.78) if i < 5 else (0.0, 0.0, 1.0)), 0.21)


# =============================================================================================== (3) pottery
def ware(prof, n, m, m2=None, split=9, t=0.06, deep=0.12, inside='belki'):
    """A turned pot: `m` below the ring `split`, `m2` (the glaze) above; a lip, a dark mouth."""
    a0, split = PI / n, split if m2 else len(prof) - 1
    R = [ring(r, z, n, a0) for r, z in prof]
    r, z = prof[-1]
    q = [[i, (i + 1) % n, n + (i + 1) % n, n + i] for i in range(n)]
    for mm, a, b in ((m, 0, min(split, len(R) - 1)), (m2, split, len(R) - 1)):
        if mm and b > a:
            raw(mm, [p for s in R[a:b + 1] for p in s], [[i + k * n for i in f] for k in range(b - a) for f in q], True)
    raw(m2 or m, R[-1] + ring(r - t, z, n, a0), q)
    raw(inside, ring(r - t, z, n, a0) + ring((r - t) * 0.8, z - deep, n, a0), q + [list(range(n, 2 * n))])


def jug(x, y, z, s, m, m2, yaw, n=8, k=1.0, hm=None):
    """Belly, neck, a pinched spout to one side, a handle to the other."""
    with at(x, y, z, yaw):
        P = [(0.2, 0), (0.33 * k, 0.24), (0.3 * k, 0.46), (0.15, 0.68), (0.21, 0.88)]
        ware([(r * s, h * s) for r, h in P], n, m, m2, 2, 0.045 * s, 0.1 * s)
        rod(hm or m2 or m, [(0.17 * s, 0, 0.82 * s), (0.42 * s, 0, 0.78 * s), (0.44 * s, 0, 0.5 * s), (0.28 * s, 0, 0.36 * s)], 0.05 * s, 4)
        V = [(-0.16 * s, -0.12 * s, 0.88 * s), (-0.16 * s, 0.12 * s, 0.88 * s), (-0.33 * s, 0, 0.92 * s), (-0.15 * s, 0, 0.68 * s)]
        raw(m2 or m, V, [[0, 2, 3], [2, 1, 3], [1, 2, 0]])


def dish(x, y, z, r, m, inner, lean=0.28):
    """A plate standing on its edge against what is behind it."""
    with at(Matrix.Translation((x, y, z + r * 0.97)) @ Matrix.Rotation(PI / 2 - lean, 4, 'X')):
        n = 11
        q = [[i, (i + 1) % n, n + (i + 1) % n, n + i] for i in range(n)]
        raw(m, ring(r * 0.94, -0.06, n) + ring(r, 0.03, n), q)
        raw(m, ring(r, 0.03, n) + ring(r * 0.66, -0.02, n), q)
        raw(inner, ring(r * 0.66, -0.02, n), [list(range(n))])


def pottery():
    X0, X1 = -2.24, 0.94
    # two steps: sides cut like stairs, thick shelves with a worn edge
    for x in (X0 + 0.1, X1 - 0.3):
        for a, b, h in ((-0.7, 0.2, 0.6), (0.2, 1.02, 1.2)):
            box('belki', x, x + 0.2, a, b, 0, h, drop=lambda q, c: q.z < -0.9 or abs(q.z) > 0.9 or q.y > 0.9)
    board('deski', X0, X1, -0.8, 0.26, 0.58, 0.74, lambda q, c: q.y > 0.9)
    board('deski', X0 + 0.04, X1 - 0.02, 0.18, 1.05, 1.18, 1.34, lambda q, c: q.y > 0.9)
    board('deski', X0 + 0.14, X1 - 0.12, 0.2, 0.28, 0.76, 1.1)
    # the upper shelf: jugs and a plate
    jug(-1.84, 0.62, 1.34, 1.02, 'glina', 'szkliwo', 0.5)
    dish(-1.16, 0.82, 1.34, 0.42, 'kremowa', 'szkliwo')
    jug(-0.46, 0.6, 1.34, 0.95, 'kremowa', None, 2.75, 8, 1.1)
    jug(0.3, 0.62, 1.34, 1.0, 'glina', 'kremowa', 0.35)
    # the lower one: bowls, a nested pile, a small jug
    with at(-1.78, -0.28, 0.74):
        for k, m in enumerate(('glina', 'kremowa')):        # only the rims of the lower two are seen
            with at(J(0.02), J(0.02), k * 0.13):
                raw(m, ring(0.2, 0, 9) + ring(0.42, 0.24, 9), [[i, (i + 1) % 9, 9 + (i + 1) % 9, 9 + i] for i in range(9)] + [list(range(9, 18))], True)
        with at(0, 0, 0.26):
            ware([(0.2, 0), (0.42, 0.24)], 9, 'glina', None, 9, 0.05, 0.1, 'glina')
    with at(-0.9, -0.3, 0.74):
        ware([(0.2, 0), (0.4, 0.2), (0.43, 0.34)], 9, 'szkliwo', None, 9, 0.05, 0.16, 'kremowa')
    jug(-0.12, -0.3, 0.74, 0.72, 'glina', None, 0.4)
    with at(0.55, -0.28, 0.74):
        ware([(0.18, 0), (0.31, 0.2), (0.24, 0.42), (0.28, 0.5)], 8, 'kremowa', 'szkliwo', 2)
    # the great jar on the ground, two ears, a glazed shoulder
    with at(1.63, 0.18, 0):
        ware([(0.34, 0), (0.58, 0.55), (0.62, 0.95), (0.46, 1.38), (0.32, 1.52), (0.42, 1.74)], 10, 'glina', 'szkliwo', 3, 0.09, 0.2)
        for s in (-1, 1):
            rod('glina', [(s * 0.34, -0.1, 1.55), (s * 0.6, -0.16, 1.5), (s * 0.58, -0.14, 1.1)], 0.07, 4)
        raw('kremowa', ring(0.606, 0.72, 10, PI / 10) + ring(0.632, 0.86, 10, PI / 10), [[i, (i + 1) % 10, 10 + (i + 1) % 10, 10 + i] for i in range(10)], True)
    with at(1.3, -0.52, 0, 0.3):
        ware([(0.2, 0), (0.33, 0.24), (0.26, 0.46), (0.31, 0.56)], 8, 'glina', 'kremowa', 2)


# =============================================================================================== (4) spices
def open_sack(x, y, s, m, yaw=0.0, h=1.0):
    """A full sack: soft belly, the cuff rolled outwards, a cone of spice above it."""
    n = 10
    with at(x, y, 0, yaw):
        k = [1 + J(0.05) for _ in range(n)]
        sl = [0.05 * math.sin(2 * PI * i / n + 1) for i in range(n)]
        R = []
        for j, (r, z) in enumerate([(0.5, 0), (0.64, 0.3), (0.56, 0.78), (0.67, 0.76), (0.69, 0.94), (0.58, 1.03), (0.48, 0.94)]):
            R += [(px * k[i] * s, py * k[i] * s, (pz * h + (sl[i] if j > 1 else 0)) * s) for i, (px, py, pz) in enumerate(ring(r, z, n))]
        raw('worek', R, [[j * n + i, j * n + (i + 1) % n, (j + 1) * n + (i + 1) % n, (j + 1) * n + i] for j in range(6) for i in range(n)], True)
        T = [(px * s, py * s, (0.93 * h + sl[i]) * s) for i, (px, py, _) in enumerate(ring(0.52, 0, n))] + \
            [(px * s * (1 + J(0.1)), py * s, (0.93 * h + 0.24) * s) for px, py, _ in ring(0.25, 0, n, 0.2)] + [(0.02, 0.03, (0.93 * h + 0.36) * s)]
        raw(m, T, [[i, (i + 1) % n, n + (i + 1) % n, n + i] for i in range(n)] + [[n + i, n + (i + 1) % n, 2 * n] for i in range(n)], True)


def bundle(p, q, w, flower=None, n=7, tie='worek'):
    """A sheaf of herbs tied at a third: stalks at p, leafy tips fanned out at q."""
    M, h = along(p, q)
    with at(M):
        lathe('lisc', 5, [(w * 0.34, 0), (w * 0.24, h * 0.3), (w * 0.62, h * 0.62)], drop=down)
        lathe(tie, 5, [(w * 0.34, h * 0.24), (w * 0.34, h * 0.37)], drop=no_ends)
        for i in range(n):
            a = 2 * PI * i / n + J(0.2)
            k = 0.0 if i == 0 else w * (0.62 + J(0.08))
            b, t = Vector((k * 0.62 * math.cos(a), k * 0.62 * math.sin(a), h * 0.5)), Vector((k * math.cos(a), k * math.sin(a), h * (1 - (0.0 if i == 0 else 0.1 + J(0.06)))))
            r = w * 0.27
            mid = b.lerp(t, 0.5)
            C = [mid + Vector((r * math.cos(c + a), r * math.sin(c + a), 0)) for c in (0, 2 * PI / 3, 4 * PI / 3)]
            raw(flower or 'lisc', C + [t, b], [[0, 1, 3], [1, 2, 3], [2, 0, 3], [1, 0, 4], [2, 1, 4], [0, 2, 4]])


def spices():
    open_sack(-1.66, -0.18, 0.88, 'kurkuma', 0.2, 1.08)
    open_sack(-0.42, -0.2, 0.86, 'papryka', 1.4, 1.08)
    # behind them a level board on two blocks, herbs standing on it
    for x in (-2.0, -0.2):
        box('deski', x, x + 0.3, 0.45, 1.02, 0, 1.12, drop=no_ends)
    board('deski', -2.2, 0.3, 0.42, 1.05, 1.1, 1.24, lambda q, c: q.y > 0.9)
    board('deski', -2.12, 0.22, 0.4, 0.5, 1.24, 1.5)
    bundle((-1.2, 0.78, 1.44), (-2.12, 0.74, 1.52), 0.5, None, 9)
    bundle((-0.2, 0.78, 1.44), (-1.08, 0.72, 1.5), 0.48, 'lawenda', 9)
    bundle((-0.14, 0.71, 1.22), (-0.06, 0.63, 2.22), 0.54, None, 9)
    # the chest with the scale
    with at(1.5, 0.38, 0):
        W, D, H = 0.74, 0.6, 1.0
        for z0, z1 in ((0, 0.46), (0.5, 0.94)):
            board('deski', -W, W, -D, D, z0, z1, no_ends)
        box('deski', -W - 0.04, W + 0.04, -D - 0.06, D + 0.04, 0.94, 1.06, True, back)
        # a counter scale: two pans carried ABOVE a bowed arm on a short foot
        with at(0.0, -0.1, 1.06, 0.12):
            lathe('kurkuma', 8, [(0.3, 0), (0.22, 0.1), (0.09, 0.16), (0.08, 0.36)])
            rod('kurkuma', [(-0.52, 0, 0.62), (-0.46, 0, 0.4), (0, 0, 0.3), (0.46, 0, 0.34), (0.52, 0, 0.54)], 0.055, 4)
            for x, z, m in ((-0.52, 0.6, None), (0.52, 0.52, 'papryka')):
                with at(x, 0, z):
                    R = [ring(r, zz, 9) for r, zz in ((0.12, 0), (0.33, 0.1), (0.36, 0.17), (0.3, 0.14))]
                    raw('kurkuma', [p for r in R for p in r], [[j * 9 + i, j * 9 + (i + 1) % 9, (j + 1) * 9 + (i + 1) % 9, (j + 1) * 9 + i] for j in range(3) for i in range(9)], True)
                    raw('kurkuma', ring(0.12, 0, 9), [list(range(9))[::-1]])
                    if m is None:  # the weights
                        for wx, wy, h in ((-0.1, 0.02, 0.24), (0.12, -0.06, 0.16)):
                            box('worek', wx - 0.08, wx + 0.08, wy - 0.08, wy + 0.08, 0.05, 0.08 + h)
                        continue
                    lathe(m, 9, [(0.31, 0.13), (0.14, 0.26), (0, 0.3)], drop=down, smooth=True)
    open_sack(0.56, -0.55, 0.56, 'lawenda', 2.0, 1.05)
    # a sheaf lying at the foot of the chest
    bundle((2.16, -0.56, 0.18), (1.26, -0.6, 0.36), 0.38)


# ======================================================================================================= objects
SETS = {'cloth': cloth_set, 'veg': veg, 'pottery': pottery, 'spices': spices}
exec(compile(DOOR[DOOR.index('def flush('):DOOR.index('ALL = {')].replace("'pdz_", "'twr_"), 'door', 'exec'))
MODELS = {}
for k_ in (arg('--only') or ','.join(SETS)).split(','):
    rng.seed(33)
    SETS[k_]()
    name_ = 'city_wares_%s_01' % k_
    MODELS[k_] = flush(name_, k_)
    if '--no-glb' not in sys.argv:
        bpy.ops.mesh.primitive_cube_add(size=1, location=(0, 0, 0.5))
        ref = bpy.context.active_object
        ref.name = ref.data.name = name_ + '__ref'
        bpy.ops.object.select_all(action='DESELECT')
        for o in (MODELS[k_], *MODELS[k_].children, ref):
            o.select_set(True)
        bpy.ops.export_scene.gltf(filepath=os.path.join(HERE, '%s_%s.glb' % (VER, k_)), use_selection=True, export_format='GLB', export_yup=True, export_apply=True)
        bpy.data.objects.remove(ref)
exec(cut('def wrong_side(', 'if SHOTS:'))
if SHOTS:
    exec(compile(open(os.path.join(HERE, 'scena.py')).read(), 'scena.py', 'exec'))
