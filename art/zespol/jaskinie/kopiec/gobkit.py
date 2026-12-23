"""Helpers shared with the goblin camp on the surface (art/zespol/swiat/oboz-goblinow/build.py, owner 100/100):
the same people, so the same planks, wheels, barrels and sacks. Copied, not imported: the camp keeps its own file."""
import math, random
import bpy, bmesh
from mathutils import Euler, Matrix, Vector

R = random.Random(20261223)
LIGHTS = []
BM, G, ALIAS = {}, "misc", {}
XF = Matrix.Identity(4)

def merge(src, m):
    m = ALIAS.get(m, m)
    b = BM.setdefault(m, bmesh.new())
    mp = {v: b.verts.new(XF @ v.co) for v in src.verts}
    for f in src.faces:
        try:
            b.faces.new([mp[v] for v in f.verts])
        except ValueError:
            pass
    src.free()


def mtx(c, rot=(0, 0, 0)):
    return Matrix.Translation(Vector(c)) @ Euler(rot, 'XYZ').to_matrix().to_4x4()


class place:
    """with place(c, rz[, s]): build in local coordinates (s = uniform scale, v02 reuses v01 elements scaled)."""

    def __init__(self, c, rz=0.0, rx=0.0, ry=0.0, s=1.0):
        self.M = mtx(c, (rx, ry, rz)) @ Matrix.Diagonal((s, s, s, 1.0))

    def __enter__(self):
        global XF
        self.old = XF
        XF = XF @ self.M

    def __exit__(self, *a):
        global XF
        XF = self.old


CUBE_F = [(0, 3, 2, 1), (4, 5, 6, 7), (0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7)]


def box(m, c, s, rot=(0, 0, 0)):
    hx, hy, hz = s[0] / 2, s[1] / 2, s[2] / 2
    v = [(-hx, -hy, -hz), (hx, -hy, -hz), (hx, hy, -hz), (-hx, hy, -hz),
         (-hx, -hy, hz), (hx, -hy, hz), (hx, hy, hz), (-hx, hy, hz)]
    M = mtx(c, rot)
    b = bmesh.new()
    vs = [b.verts.new(M @ Vector(p)) for p in v]
    for f in CUBE_F:
        b.faces.new([vs[i] for i in f])
    merge(b, m)


def boxr(m, x0, x1, y0, y1, z0, z1, rot=(0, 0, 0)):
    box(m, ((x0 + x1) / 2, (y0 + y1) / 2, (z0 + z1) / 2), (x1 - x0, y1 - y0, z1 - z0), rot)


def hull(m, pts, M=None):
    b = bmesh.new()
    vs = [b.verts.new(Vector(p) if M is None else M @ Vector(p)) for p in pts]
    r = bmesh.ops.convex_hull(b, input=vs)
    junk = list({g for g in r['geom_interior'] + r['geom_unused'] if isinstance(g, bmesh.types.BMVert)})
    if junk:
        bmesh.ops.delete(b, geom=junk, context='VERTS')
    bmesh.ops.dissolve_limit(b, angle_limit=0.01, verts=b.verts, edges=b.edges)
    bmesh.ops.recalc_face_normals(b, faces=b.faces)
    merge(b, m)


def beam(m, a, b_, t, w=None, roll=0.0):
    a, b_ = Vector(a), Vector(b_)
    d = b_ - a
    L = d.length
    w = w or t
    q = d.to_track_quat('Z', 'Y')
    M = Matrix.Translation((a + b_) / 2) @ q.to_matrix().to_4x4() @ Matrix.Rotation(roll, 4, 'Z')
    pts = [(sx * w / 2, sy * t / 2, sz * L / 2) for sx in (-1, 1) for sy in (-1, 1) for sz in (-1, 1)]
    hull(m, pts, M)


def limb(m, a, b_, r1, r2, n=5):
    """Tapered round timber/branch from a (radius r1) to b (radius r2)."""
    a, b_ = Vector(a), Vector(b_)
    d = b_ - a
    q = d.to_track_quat('Z', 'Y')
    M = Matrix.Translation(a) @ q.to_matrix().to_4x4()
    pts = []
    for i in range(n):
        an = 2 * math.pi * (i + 0.5) / n
        pts.append((r1 * math.cos(an), r1 * math.sin(an), 0))
        if r2 > 0.001:
            pts.append((r2 * math.cos(an), r2 * math.sin(an), d.length))
    if r2 <= 0.001:
        pts.append((0, 0, d.length))
    hull(m, pts, M)


def cyl(m, c, r, h, n=8, r2=None, rot=(0, 0, 0)):
    r2 = r if r2 is None else r2
    pts = []
    for i in range(n):
        a = 2 * math.pi * (i + 0.5) / n
        pts.append((r * math.cos(a), r * math.sin(a), 0))
        if r2 > 0:
            pts.append((r2 * math.cos(a), r2 * math.sin(a), h))
    if r2 <= 0:
        pts.append((0, 0, h))
    hull(m, pts, mtx(c, rot))


def rock(m, c, s, seed, n=11, flat=0.0):
    rr = random.Random(seed)
    pts = []
    for _ in range(n):
        z = rr.uniform(-1, 1)
        a = rr.uniform(0, 2 * math.pi)
        rad = math.sqrt(1 - z * z)
        k = rr.uniform(0.72, 1.0)
        pz = z * k
        if flat and pz < -flat:
            pz = -flat
        pts.append((rad * math.cos(a) * k * s[0], rad * math.sin(a) * k * s[1], pz * s[2]))
    hull(m, pts, mtx(c, (0, 0, rr.uniform(0, 6.28))))


def blob(m, c, s, seed, n=10, rot=(0, 0, 0)):
    rr = random.Random(seed)
    pts = []
    for i in range(n):
        z = -1 + 2 * (i + 0.5) / n
        a = i * 2.4 + rr.uniform(-0.3, 0.3)
        rad = math.sqrt(max(0.0, 1 - z * z))
        pts.append((rad * math.cos(a) * s[0], rad * math.sin(a) * s[1], z * s[2]))
    hull(m, pts, mtx(c, rot))


def flame(c, s=1.0):
    x, y, z = c
    cyl('plomien', (x, y, z), 0.5 * s, 1.6 * s, 5, 0.0)
    cyl('plomien2', (x, y, z), 0.28 * s, 1.0 * s, 4, 0.0, (0, 0, 0.6))


def lantern(c, size=1.0, light=True, hang=0.0):
    x, y, z = c
    s = size
    if hang:
        beam('metal', (x, y, z + 0.7 * s), (x, y, z + 0.7 * s + hang), 0.08)
    cyl('metal', (x, y, z + 0.5 * s), 0.55 * s, 0.4 * s, 4, 0.1 * s, (0, 0, math.pi / 4))
    box('ogien', (x, y, z), (0.62 * s, 0.62 * s, 0.9 * s))
    for dx in (-1, 1):
        for dy in (-1, 1):
            box('metal', (x + dx * 0.34 * s, y + dy * 0.34 * s, z), (0.1 * s, 0.1 * s, 1.0 * s))
    box('metal', (x, y, z - 0.5 * s), (0.75 * s, 0.75 * s, 0.15 * s))
    if light:
        LIGHTS.append((tuple(XF @ Vector((x, y, z))), 240 * s * s, (1.0, 0.66, 0.34)))


def torch(c, h=5.0):
    x, y, z = c
    limb('kora', (x, y, z - 0.5), (x, y, z + h), 0.22, 0.17, 5)
    cyl('metal', (x, y, z + h - 0.2), 0.32, 0.5, 5, 0.42)
    flame((x, y, z + h + 0.25), 0.8)
    LIGHTS.append((tuple(XF @ Vector((x, y, z + h + 1.0))), 260, (1.0, 0.55, 0.25)))


def barrel(c, h=3.0, r=1.15, rot=(0, 0, 0), lid='deski'):
    M = mtx(c, rot)
    pts = []
    for zz, rr_ in ((0, r * 0.85), (h * 0.5, r), (h, r * 0.85)):
        for i in range(8):
            a = 2 * math.pi * (i + 0.5) / 8
            pts.append((rr_ * math.cos(a), rr_ * math.sin(a), zz))
    hull('beczka', pts, M)
    for zz, rr_ in ((h * 0.18, r * 0.93), (h * 0.82, r * 0.93)):
        hull('obrecz', [(rr_ * 1.04 * math.cos(2 * math.pi * (i + 0.5) / 8),
                         rr_ * 1.04 * math.sin(2 * math.pi * (i + 0.5) / 8), zz + dz)
                        for i in range(8) for dz in (-0.14, 0.14)], M)
    hull(lid, [(r * 0.8 * math.cos(2 * math.pi * (i + 0.5) / 8), r * 0.8 * math.sin(2 * math.pi * (i + 0.5) / 8),
                h + dz) for i in range(8) for dz in (-0.05, 0.04)], M)


def crate(c, s=2.4, rz=0.0, rot=None, m='deski'):
    rot = rot or (0, 0, rz)
    M = mtx(c, rot)
    h = s / 2
    pts = [(sx * h, sy * h, sz * h) for sx in (-1, 1) for sy in (-1, 1) for sz in (-1, 1)]
    hull(m, pts, M)
    # dark frame boards on the edges of two faces
    for sy in (-1, 1):
        for sx in (-1, 1):
            hull('belki', [(sx * (h + 0.05) + dx, sy * (h + 0.05) + dy, sz * h) for dx in (0, -sx * 0.32)
                           for dy in (0, -sy * 0.32) for sz in (-1, 1)], M)
    for sz in (-1, 1):
        hull('belki', [(sx * (h + 0.05), sy * (h + 0.05), sz * (h + 0.04) + dz)
                       for sx in (-1, 1) for sy in (-1, 1) for dz in (0, -sz * 0.3)], M)


def sack(c, s=1.0, rot=(0, 0, 0), seed=0, m='worek'):
    x, y, z = c
    blob(m, (x, y, z + 0.9 * s), (0.95 * s, 0.85 * s, 0.95 * s), seed, 12, rot)
    cyl(m, (x, y, z + 1.6 * s), 0.35 * s, 0.6 * s, 5, 0.5 * s, rot)
    cyl('lina', (x, y, z + 1.65 * s), 0.38 * s, 0.14 * s, 5, None, rot)


def apple(c, s=0.42):
    x, y, z = c
    cyl('jablko', (x, y, z), s, s * 0.9, 5, s * 0.75)


def coin_heap(c, r, h, m='zloto'):
    cyl(m, c, r, h, 7, r * 0.25)



def wheel(c, r, rot):
    M = mtx(c, rot)
    n = 10
    for i in range(n):
        a0 = 2 * math.pi * i / n
        a1 = 2 * math.pi * (i + 1) / n
        pts = []
        for a in (a0, a1):
            for rr_ in (r, r - 0.32):
                for z in (-0.22, 0.22):
                    pts.append((rr_ * math.cos(a), rr_ * math.sin(a), z))
        hull('kolo', pts, M)
    for i in range(5):
        a = 2 * math.pi * i / 5 + 0.3
        hull('deski', [(0.3 * math.cos(a) + dx, 0.3 * math.sin(a) + dy, dz) for dx, dy in ((0, 0),) for dz in (-0.1, 0.1)] +
             [((r - 0.3) * math.cos(a) + q * math.sin(a) * 0.12, (r - 0.3) * math.sin(a) - q * math.cos(a) * 0.12, dz)
              for q in (-1, 1) for dz in (-0.12, 0.12)] +
             [(0.4 * math.cos(a) + q * math.sin(a) * 0.12, 0.4 * math.sin(a) - q * math.cos(a) * 0.12, dz)
              for q in (-1, 1) for dz in (-0.12, 0.12)], M)
    hull('metal', [(0.5 * math.cos(2 * math.pi * i / 6), 0.5 * math.sin(2 * math.pi * i / 6), z)
                   for i in range(6) for z in (-0.35, 0.35)], M)




def coin(c, rot=None, s=1.0):
    rot = rot or (R.uniform(-0.3, 0.3), R.uniform(-0.3, 0.3), 0)
    cyl('zloto', c, 0.24 * s, 0.07 * s, 5, None, rot)


def goblet(c, h=1.1, m='zloto', tip=(0, 0, 0)):
    with place(c, rx=tip[0], ry=tip[1], rz=tip[2]):
        cyl(m, (0, 0, 0), 0.3 * h, 0.08 * h, 6, 0.18 * h)
        cyl(m, (0, 0, 0.08 * h), 0.07 * h, 0.42 * h, 4)
        cyl(m, (0, 0, 0.48 * h), 0.12 * h, 0.52 * h, 6, 0.34 * h)


def candlestick(c, h=2.0, m='zloto', lit=False, tip=(0, 0, 0)):
    with place(c, rx=tip[0], ry=tip[1], rz=tip[2]):
        cyl(m, (0, 0, 0), 0.42, 0.14, 6, 0.24)
        cyl(m, (0, 0, 0.14), 0.1, h - 0.4, 5)
        cyl(m, (0, 0, h * 0.45), 0.2, 0.2, 5)
        cyl(m, (0, 0, h - 0.26), 0.3, 0.16, 6, 0.36)
        cyl('swieca', (0, 0, h - 0.12), 0.12, 0.6, 5)
        if lit:
            flame((0, 0, h + 0.48), 0.22)


def crown(c, r=0.7, h=0.55, m='blacha', tip=(0, 0, 0), gem=True):
    """Tin (or gilded) crown: a band with 5 sharp points and a glass bead."""
    with place(c, rx=tip[0], ry=tip[1], rz=tip[2]):
        cyl(m, (0, 0, 0), r, h, 8, r * 1.05)
        for i in range(5):
            a = 2 * math.pi * i / 5
            x, y = math.cos(a) * r * 0.96, math.sin(a) * r * 0.96
            hull(m, [(math.cos(a + d) * r * 1.02, math.sin(a + d) * r * 1.02, h - 0.02) for d in (-0.36, 0.36)] +
                 [(math.cos(a) * r * 0.86, math.sin(a) * r * 0.86, h - 0.02), (x * 1.04, y * 1.04, h + 0.9 * r)])
        if gem:
            box('klejnot_r', (r * 1.0, 0, h * 0.5), (0.12, 0.26, 0.26), (0, 0, 0))


def plate(c, r=0.7, m='srebro', tip=(0, 0, 0)):
    cyl(m, c, r, 0.08, 8, r * 1.12, tip)


def chest(c, rz, s=1.0, tilt=0.0):
    """Chest with a forced lock: lid flung back, hasp torn off and hanging, gold inside."""
    with place(c, rz=rz, ry=tilt):
        W, D, H = 2.4 * s, 1.5 * s, 1.25 * s
        boxr('beczka', -W / 2, W / 2, -D / 2, D / 2, 0, H)
        for sx in (-1, 1):
            boxr('obrecz', sx * (W / 2 - 0.25 * s) - 0.12 * s, sx * (W / 2 - 0.25 * s) + 0.12 * s,
                 -D / 2 - 0.05, D / 2 + 0.05, 0, H + 0.02)
        boxr('obrecz', -W / 2 - 0.04, W / 2 + 0.04, -D / 2 - 0.04, D / 2 + 0.04, 0, 0.18 * s)
        with place((0, D / 2, H), rx=-2.05):
            boxr('beczka', -W / 2, W / 2, 0, D, -0.05, 0.42 * s)
            boxr('obrecz', -0.15 * s, 0.15 * s, -0.25 * s, D + 0.05, -0.08, 0.47 * s)
        hull('zloto', [(-W / 2 + 0.2, -D / 2 + 0.2, H - 0.2), (W / 2 - 0.2, -D / 2 + 0.2, H - 0.2),
                       (-W / 2 + 0.2, D / 2 - 0.2, H - 0.2), (W / 2 - 0.2, D / 2 - 0.2, H - 0.2),
                       (-0.3 * s, 0, H + 0.55 * s), (0.4 * s, 0.1 * s, H + 0.45 * s)])
        # broken hasp hanging askew + the lock on the ground
        box('metal', (0.1 * s, -D / 2 - 0.06, H - 0.45 * s), (0.22 * s, 0.08, 0.7 * s), (0, 0.6, 0))
        box('rdza', (0.75 * s, -D / 2 - 0.7, 0.18 * s), (0.42 * s, 0.24 * s, 0.36 * s), (0, 0, 0.4))
        cyl('rdza', (0.75 * s, -D / 2 - 0.7, 0.36 * s), 0.16 * s, 0.2 * s, 5, 0.16 * s, (0.5, 0, 0))
        cyl('zloto', (-0.6 * s, -D / 2 - 0.5, 0.0), 0.55 * s, 0.22 * s, 6, 0.1 * s)


def junk_string(top, n, seed, L=2.2):
    """String of stolen tinware (pots, cups, spoons) hanging from top: a rattle alarm."""
    rr = random.Random(seed)
    x, y, z = top
    beam('lina', (x, y, z), (x, y, z - L), 0.07)
    for k in range(n):
        zz = z - 0.55 - k * (L / n)
        kind = rr.choice(('cup', 'spoon', 'pot', 'cup'))
        m = rr.choice(('blacha', 'miedz', 'blacha'))
        if kind == 'cup':
            cyl(m, (x, y, zz - 0.3), 0.22, 0.42, 6, 0.28, (rr.uniform(-0.3, 0.3), 0, 0))
        elif kind == 'spoon':
            beam(m, (x, y, zz), (x + 0.1, y, zz - 0.7), 0.06, 0.1)
            cyl(m, (x + 0.12, y, zz - 0.85), 0.16, 0.08, 5, None, (math.pi / 2, 0, 0))
        else:
            cyl(m, (x, y, zz - 0.45), 0.36, 0.5, 7, 0.42)
