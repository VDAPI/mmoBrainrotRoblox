"""Rowniny Salamander v01 (swiat.rowniny-salamander): the Salamander Springs of Spalone Pustkowia (lvl 45-50), the
first hunting ground after the pass into the ash desert.

A travertine mountain of hot-spring pools climbs in curved tiers (3, 9, 16, 24, 32, 39 studs) with turquoise hearts and
amber edges, the mineral water falling from pool to pool. West of it the landmark: a banded geyser cone 58 studs high
with small shelf pools hanging on its flanks. Behind both a cliff of hexagonal basalt columns, whose lower columns form
a natural stairway winding up the back to the top pool. On the west side warm basalt slabs over glowing cracks (the
salamanders bask here), burrows with warm light in the cliff's foot, clutches of smooth eggs, shed skins. East the
half-ruined bathhouse of the ash kingdom (colonnade, apse with a broken half dome, warm bath, a round mosaic). South-west
the hyenas' corner with old clean bones. In front an open plaza of cracked ash clay and the way out between two
stone salamanders on basalt plinths.

Units: 1 Blender unit = 1 stud. Origin = middle of the model at ground level; the way in comes from -Y (game +Z).
Blender Z up, the GLB is Y up. One object per element group (salamandry_<group>), object origin = bottom centre; the
1-stud marker cube `world_salamander_springs_01__ref` sits at the scene origin. Steam is an in-game effect: the soft
puffs in the renders belong to the render-only context and are not in the GLB.

    /tmp/bpyenv/bin/python build.py --ver v01 [--no-render] [--samples 24] [--shots 1234] [--scale 100]
"""
import math
import os
import random
import sys

import bpy  # noqa: E402
import bmesh
from mathutils import Euler, Matrix, Vector

argv = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else sys.argv[1:]


def arg(name, default=None):
    return argv[argv.index(name) + 1] if name in argv else default


HERE = os.path.dirname(os.path.abspath(__file__))
VER = arg('--ver', 'v01')
SAMPLES = int(arg('--samples', '24'))
RENDER = '--no-render' not in argv
REF = 'world_salamander_springs_01'

PAL = {
    # travertine and mineral stains
    'trawertyn': '#E6DDCA', 'trawertyn2': '#D2C2A6', 'trawertyn3': '#BDA584', 'ochra': '#B88A5C', 'rdza': '#A06E4C', 'siarka': '#CDB65E',
    'siarka2': '#B89A3E',
    # water: hot turquoise heart, green ring, amber edge, falling water, foam
    'woda_t': '#27A7A8', 'woda_g': '#7FC49A', 'woda_z': '#E8B040', 'woda_o': '#F07A1E', 'woda_s': '#79C4BC', 'piana': '#CFEDE6',
    # basalt, obsidian, ash clay
    'bazalt': '#484750', 'bazalt2': '#56555F', 'bazalt3': '#7D7878', 'obsydian': '#15131B', 'obsydian2': '#2A2536',
    'glina': '#9A8D80', 'glina2': '#8A7D71', 'glina3': '#A89B8C', 'szczelina': '#352B27', 'popiol': '#8E8780',
    # embers and warm light
    'zar': '#FF5A14', 'zar2': '#FF9A3A', 'czern': '#14110F',
    # bathhouse of the ash kingdom
    'kamien': '#A39A92', 'kamien2': '#847B76', 'kamien3': '#BDB4A8', 'kafel': '#3F9A98', 'kafel2': '#235A66',
    'kafel3': '#C8863C', 'kafel4': '#D8CCB4', 'braz': '#8A6236',
    # life
    'jajo': '#E6CBA6', 'jajo2': '#D3A57E', 'wylinka': '#D6C4A0', 'wylinka2': '#B98A5C', 'trzcina': '#4A3A2C',
    'trzcina2': '#6E5638', 'kosc': '#E2D9C4', 'kosc2': '#C8BCA2',
}
EMIT = {'zar': 2.6, 'zar2': 2.4, 'woda_t': 0.45, 'woda_g': 0.3, 'woda_z': 0.45, 'woda_o': 0.7, 'piana': 0.15, 'woda_s': 0.3}
ROUGH = {'woda_t': 0.08, 'woda_g': 0.08, 'woda_z': 0.1, 'woda_o': 0.12, 'obsydian': 0.12, 'obsydian2': 0.18,
         'kafel': 0.35, 'kafel2': 0.35, 'kafel3': 0.4, 'jajo': 0.4, 'jajo2': 0.4, 'braz': 0.4}
METAL = {'braz': 0.6}
CTX = {'c_ash': '#7E7770', 'c_ash2': '#746D67', 'c_ash3': '#8E867D', 'c_trail': '#6A625B', 'c_rock': '#3E3C42',
       'c_rock2': '#4A474E', 'c_far': '#4A4258', 'c_far2': '#3A3448', 'c_volc': '#2E2729', 'c_lava': '#FF6A1F',
       'c_dead': '#2A2320', 'c_man': '#3C4560', 'c_para': '#E6DCD6'}
EMIT.update({'c_lava': 3.0})
ALLPAL = dict(PAL, **CTX)

R = random.Random(20261222)
LIGHTS = []


def lin(h):
    h = h.lstrip('#')
    out = []
    for i in (0, 2, 4):
        c = int(h[i:i + 2], 16) / 255
        out.append(c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4)
    return out


# ---------------------------------------------------------------- geometry store: group -> material -> bmesh
BM = {}
G = 'misc'
XF = Matrix.Identity(4)


def merge(src, m):
    b = BM.setdefault(G, {}).setdefault(m, bmesh.new())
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
    """with place(c, rz): build in local coordinates."""

    def __init__(self, c, rz=0.0, rx=0.0, ry=0.0):
        self.M = mtx(c, (rx, ry, rz))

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


# ---------------------------------------------------------------- extra primitives
CULL = None        # the pool being built: its faces buried inside higher pools or the cone are left out


def buried(p, pts):
    zt = max(q[2] for q in pts)
    for q in POOLS:
        if q is not p and q.group != 'gejzer' and q.h > zt + 0.2 and all(q.holds(v[0], v[1], -1.5) for v in pts):
            return True
    return all(math.hypot(v[0] - KX, v[1] - KY) < cone_r(max(0, v[2])) * 0.86 for v in pts)


def face(m, pts, out=(0, 0, 1)):
    """One polygon, wound so that its normal looks along `out` (Roblox culls back faces)."""
    if CULL is not None and buried(CULL, pts):
        return
    P = [XF @ Vector(p) for p in pts]
    n = Vector()
    for i, a in enumerate(P):
        n += a.cross(P[(i + 1) % len(P)])
    o = XF.to_3x3() @ Vector(out)
    if n.dot(o) < 0:
        P.reverse()
    b = BM.setdefault(G, {}).setdefault(m, bmesh.new())
    b.faces.new([b.verts.new(p) for p in P])


def quads(A, B, mat, out):
    """Closed band of quads between two equal loops; mat(i) and out(i) give the material and the facing."""
    n = len(A)
    for i in range(n):
        j = (i + 1) % n
        face(mat(i) if callable(mat) else mat, (A[i], A[j], B[j], B[i]), out(i) if callable(out) else out)


def cells(pts, reach):
    """Voronoi cells of 2D points, each clipped from a square of half size `reach`."""
    res = []
    for i, (x, y) in enumerate(pts):
        c = [(x - reach, y - reach), (x + reach, y - reach), (x + reach, y + reach), (x - reach, y + reach)]
        for k, (u, v) in enumerate(pts):
            if k == i or abs(u - x) > 2 * reach or abs(v - y) > 2 * reach:
                continue
            mx, my, nx, ny = (x + u) / 2, (y + v) / 2, u - x, v - y
            new = []
            for q in range(len(c)):
                p0, p1 = c[q], c[(q + 1) % len(c)]
                d0 = (p0[0] - mx) * nx + (p0[1] - my) * ny
                d1 = (p1[0] - mx) * nx + (p1[1] - my) * ny
                if d0 <= 0:
                    new.append(p0)
                if d0 * d1 < 0:
                    t = d0 / (d0 - d1)
                    new.append((p0[0] + (p1[0] - p0[0]) * t, p0[1] + (p1[1] - p0[1]) * t))
            c = new
            if len(c) < 3:
                break
        res.append(c)
    return res


def scatter(x0, x1, y0, y1, step, inside, seed, jit=0.36):
    rr = random.Random(seed)
    out = []
    y = y0
    row = 0
    while y <= y1:
        x = x0 + (step / 2 if row % 2 else 0)
        while x <= x1:
            p = (x + rr.uniform(-jit, jit) * step, y + rr.uniform(-jit, jit) * step)
            if inside(*p):
                out.append(p)
            x += step
        y += step * 0.88
        row += 1
    return out


def shrink(c, d):
    cx, cy = sum(p[0] for p in c) / len(c), sum(p[1] for p in c) / len(c)
    out = []
    for x, y in c:
        L = math.hypot(x - cx, y - cy) or 1
        k = max(0.3, 1 - d / L)
        out.append((cx + (x - cx) * k, cy + (y - cy) * k))
    return out


def hexcol(x, y, h, r, m, rz=0.0, z0=-0.6, cap=None):
    """Basalt column; `cap` = a paler worn top (the stairway)."""
    P = [(x + r * math.cos(rz + math.pi * (i + 0.5) / 3), y + r * math.sin(rz + math.pi * (i + 0.5) / 3)) for i in range(6)]
    for i in range(6):      # no bottom face: it stands in the ground
        p, q = P[i], P[(i + 1) % 6]
        face(m, [(*p, z0), (*q, z0), (*q, h), (*p, h)], (p[0] + q[0] - 2 * x, p[1] + q[1] - 2 * y, 0))
    face(m, [(*p, h) for p in P])
    if cap:
        face(cap, [(x + 0.93 * r * math.cos(rz + math.pi * (i + 0.5) / 3), y + 0.93 * r * math.sin(rz + math.pi * (i + 0.5) / 3), h + 0.04) for i in range(6)])


def ash_drift(c, L, W, h, rz, seed, m='popiol'):
    rr = random.Random(seed)
    pts = []
    for i in range(10):
        a = 2 * math.pi * i / 10
        k = rr.uniform(0.85, 1.08)
        pts.append((L * math.cos(a) * k, W * math.sin(a) * k, -0.25))
        if i % 2:
            pts.append((0.6 * L * math.cos(a), 0.55 * W * math.sin(a) + 0.1 * W, h * 0.55))
    for t in (-0.45, 0.0, 0.45):
        pts.append((t * L, W * 0.3, h * (1 - 1.2 * t * t) * rr.uniform(0.85, 1.0)))
    hull(m, pts, mtx(c, (0, 0, rz)))


def skull(c, s=1.0, rz=0.0, seed=0, tilt=0.0):
    """Bleached long-jawed animal skull, clean and old."""
    with place(c, rz=rz, rx=tilt):
        hull('kosc', [(x * s, y * s, z * s) for x, y, z in
                      ((-0.7, -0.6, 0.15), (0.7, -0.6, 0.15), (-0.75, 0.6, 0), (0.75, 0.6, 0), (-0.6, -0.4, 1.0),
                       (0.6, -0.4, 1.0), (-0.55, 0.6, 1.05), (0.55, 0.6, 1.05), (-0.32, -2.0, 0.25), (0.32, -2.0, 0.25),
                       (-0.25, -1.9, 0.6), (0.25, -1.9, 0.6))])
        for sx in (-1, 1):
            box('czern', (sx * 0.44 * s, -0.6 * s, 0.68 * s), (0.34 * s, 0.14 * s, 0.32 * s), (0.4, 0, sx * 0.5))
            beam('kosc2', (sx * 0.6 * s, 0.3 * s, 0.06 * s), (sx * 0.28 * s, -1.9 * s, 0.06 * s), 0.18 * s, 0.24 * s)
            cyl('kosc2', (sx * 0.24 * s, -1.85 * s, 0.32 * s), 0.09 * s, 0.34 * s, 4, 0.0, (math.pi, 0, 0))


def crust(x, y, r, seed, m='siarka', z=0.0):
    rr = random.Random(seed)
    P = []
    for i in range(8):
        a = 2 * math.pi * i / 8
        k = r * rr.uniform(0.7, 1.1)
        P += [(x + k * math.cos(a), y + k * math.sin(a), z - 0.1),
              (x + 0.72 * k * math.cos(a), y + 0.72 * k * math.sin(a), z + rr.uniform(0.18, 0.4))]
    hull(m, P)


def shards(x, y, s, seed, n=6):
    """Glassy obsidian blades leaning out of one foot."""
    rr = random.Random(seed)
    for k in range(n):
        a = 2 * math.pi * k / n + rr.uniform(-0.4, 0.4)
        L = s * (2.6 if k == 0 else rr.uniform(0.9, 1.9))
        t = 0.12 if k == 0 else rr.uniform(0.35, 0.75)
        d = s * (0.0 if k == 0 else 0.55)
        M = mtx((x + d * math.cos(a), y + d * math.sin(a), -0.3), (0, t, a))
        w = s * rr.uniform(0.28, 0.42)
        hull('obsydian2' if k % 3 == 1 else 'obsydian',
             [(w, 0, 0), (-0.3 * w, w * 0.8, 0), (-0.8 * w, -w * 0.7, 0), (w * 0.8, 0, L * 0.62),
              (-0.3 * w, w * 0.6, L * 0.75), (-0.6 * w, -w * 0.5, L * 0.6), (0.1 * w, 0, L)], M)


# ---------------------------------------------------------------- travertine pools
TX, TY = 17.0, 34.0         # axis of the terraces
KX, KY = -35.0, 34.0        # axis of the geyser cone
POOLS = []


class Pool:
    def __init__(self, x, y, r, h, seed, group):
        rr = random.Random(seed)
        self.x, self.y, self.r, self.h, self.seed, self.group = x, y, r, h, seed, group
        self.f = [(3, rr.uniform(0, 6.28), 0.07), (5, rr.uniform(0, 6.28), 0.045), (2, rr.uniform(0, 6.28), 0.06)]

    def rad(self, a):
        return self.r * (1 + sum(k * math.sin(n * a + p) for n, p, k in self.f))

    def pt(self, a, d, z):
        q = self.rad(a) + d
        return (self.x + q * math.cos(a), self.y + q * math.sin(a), z)

    def holds(self, x, y, pad=0.0):
        a = math.atan2(y - self.y, x - self.x)
        return math.hypot(x - self.x, y - self.y) < self.rad(a) + pad


FALLS = {}          # pool -> angles of its falls: the wall under them is stained


def stain_at(p, a, level, rr):
    """Wall colour: cream at the lip, tan lower down, ochre and rust fanning out under the falls."""
    near = min((abs((a - f + math.pi) % (2 * math.pi) - math.pi) for f in FALLS.get(p, ())), default=9)
    if near < (0.28, 0.42, 0.55)[level]:
        return ('trawertyn3', 'ochra', 'ochra')[level] if rr.random() < 0.8 else 'rdza'
    if near < (0.45, 0.65, 0.85)[level]:
        return 'trawertyn3' if level else 'trawertyn2'
    return rr.choice((('trawertyn', 'trawertyn', 'trawertyn2'), ('trawertyn', 'trawertyn2', 'trawertyn2'),
                      ('trawertyn2', 'trawertyn2', 'trawertyn3'))[level])


def pool_mesh(p, n=20, base=-0.5, shelf=None):
    """Basin with a broad walkable rim, fluted stained wall and water in rings (amber edge, turquoise heart)."""
    rr = random.Random(p.seed + 7)
    A = [2 * math.pi * i / n for i in range(n)]
    h = p.h
    fl = [(0.5 if i % 2 else -0.45) for i in range(n)]
    lip = [p.pt(a, 0, h) for a in A]
    lip2 = [p.pt(a, 0.3, h - 0.6) for a in A]
    if shelf is None:
        # the lip drips: its lower edge hangs in points of uneven length; the wall leans out to a broad foot
        zb = base
        H = h - zb
        w1 = [p.pt(a, -0.35 + 0.4 * f, h - (rr.uniform(1.0, 1.4) if i % 2 else rr.uniform(0.22, 0.4) * min(H, 9))) for i, (a, f) in enumerate(zip(A, fl))]
        w2 = [p.pt(a, 0.5 + 1.2 * f, h - H * 0.55 - (0.0 if i % 2 else 0.8)) for i, (a, f) in enumerate(zip(A, fl))]
        w3 = [p.pt(a, 1.5 + 1.2 * f, zb) for a, f in zip(A, fl)]
        rings = [(lip2, w1), (w1, w3)] if h < 5 else [(lip2, w1), (w1, w2), (w2, w3)]
    else:                       # hanging shelf on the cone's flank: the wall tapers back to the cone
        sx, sy, drop = shelf
        w1 = [p.pt(a, -0.7 + 0.3 * f, h - 1.6) for a, f in zip(A, fl)]
        w3 = [(sx + (q[0] - sx) * 0.25, sy + (q[1] - sy) * 0.25, h - drop) for q in lip]
        rings = [(lip2, w1), (w1, w3)]
    def out(i):
        a = A[i] + math.pi / n
        return (math.cos(a), math.sin(a), 0)

    def inn(i):
        a = A[i] + math.pi / n
        return (-math.cos(a), -math.sin(a), 0)
    quads(lip, lip2, 'trawertyn', out)
    for lv, (a_, b_) in enumerate(rings):
        quads(a_, b_, lambda i: stain_at(p, A[i] + math.pi / n, lv if len(rings) == 3 else lv * 2, rr), out)
    wide = min(2.0, p.r * 0.27)
    rim = [p.pt(a, -wide, h - 0.05) for a in A]
    bed = [p.pt(a, -wide - 0.3, h - 0.6) for a in A]
    quads(lip, rim, lambda i: 'trawertyn' if (i * 5 + p.seed) % 9 else 'siarka', (0, 0, 1))
    quads(rim, bed, 'trawertyn3', inn)
    z = h - 0.6
    q = p.r - wide - 0.3
    r1 = [p.pt(a, -wide - 0.3 - q * 0.14 * (1 + 0.5 * f), z) for a, f in zip(A, fl)]
    r2 = [p.pt(a, -wide - 0.3 - q * 0.3, z) for a in A]
    r3 = [p.pt(a, -wide - 0.3 - q * 0.42, z) for a in A]
    quads(bed, r1, 'woda_o', (0, 0, 1))
    quads(r1, r2, 'woda_z', (0, 0, 1))
    if p.r > 4:
        quads(r2, r3, 'woda_g', (0, 0, 1))
        face('woda_t', r3)
    else:
        face('woda_t', r2)


def spill(p, a, w, ground=0.12, warm=False, dry=False):
    """Curtain of water over the rim at angle a, down to the highest pool under it (or the ground)."""
    foot = p.pt(a, 1.9, 0)
    z = ground
    for q in POOLS:
        if q is not p and q.holds(foot[0], foot[1], 0.2):
            if q.h > p.h - 1.0:
                return False
            z = max(z, q.h - 0.55 if q.holds(foot[0], foot[1], -2.2) else q.h + 0.05)
    FALLS.setdefault(p, []).append(a)
    if dry:
        return True
    s = w / p.r
    an = [a - s, a - s * 0.4, a + s * 0.4, a + s]
    prof = [(-2.4, p.h - 0.52), (-1.6, p.h + 0.08), (0.1, p.h + 0.08), (0.75, p.h - 0.8), (1.5, p.h * 0.45 + z * 0.55), (2.0, z)]
    o = (math.cos(a), math.sin(a), 0.35)
    for k in range(3):
        for (d0, z0), (d1, z1) in zip(prof, prof[1:]):
            m = ('woda_z' if warm else 'woda_s') if k != 1 else 'piana'
            face(m, (p.pt(an[k], d0, z0), p.pt(an[k + 1], d0, z0), p.pt(an[k + 1], d1, z1), p.pt(an[k], d1, z1)), o)
    c = p.pt(a, 2.3, z + 0.07)
    face('piana', [(c[0] + w * 1.15 * math.cos(t) * (1.0 if j % 2 else 0.75), c[1] + w * 1.15 * math.sin(t) * (1.0 if j % 2 else 0.75), c[2])
                   for j, t in enumerate(2 * math.pi * i / 10 for i in range(10))])
    return True


TIERS = [  # radius of the arc, height, number of pools, pool radius, first and last angle (degrees)
    (35.5, 3.0, 9, 8.4, 158, 338), (28.5, 9.0, 7, 8.4, 150, 333), (22.0, 16.0, 6, 7.9, 145, 328),
    (15.0, 24.0, 5, 7.6, 140, 325), (8.0, 32.0, 3, 7.4, 165, 300), (0.0, 39.5, 1, 8.2, 0, 0)]


def terraces():
    global G
    rr = random.Random(4)
    for t, (D, h, n, r, a0, a1) in enumerate(TIERS):
        for k in range(n):
            a = math.radians(a0 + (a1 - a0) * (k + 0.5) / n + rr.uniform(-4, 4))
            d = D + rr.uniform(-1.4, 1.4) if D else 0
            hh = h + (rr.uniform(-0.9, 0.9) * (0.5 if t == 0 else 1.5) if D else 0)
            POOLS.append(Pool(TX + d * math.cos(a), TY + d * math.sin(a), r * rr.uniform(0.9, 1.1), hh,
                              100 * t + k, 'tarasy_dol' if t < 1 else 'tarasy_srodek' if t < 3 else 'tarasy_gora'))
    for k, (deg, D, h, r) in enumerate(((205, 32.5, 6.2, 3.9), (243, 33.5, 5.8, 3.6), (282, 32.0, 6.4, 4.0), (318, 32.5, 6.0, 3.7), (228, 25.5, 12.8, 3.8),
                                        (268, 26.0, 13.2, 3.6), (305, 25.5, 12.6, 3.9), (246, 19.0, 20.4, 3.7), (290, 19.0, 20.0, 3.8), (262, 12.5, 28.4, 3.6))):
        a = math.radians(deg)
        POOLS.append(Pool(TX + D * math.cos(a), TY + D * math.sin(a), r, h, 700 + k, 'tarasy_male'))
    global CULL
    todo = []
    for k, p in enumerate(POOLS):
        if p.r < 5:
            tries, want = [math.atan2(p.y - TY, p.x - TX) + rr.uniform(-0.5, 0.5)], 1
        elif p.h > 38:
            tries, want = [math.radians(v) for v in (222, 268, 312)], 3
        else:
            a = math.atan2(p.y - TY, p.x - TX)
            tries, want = [a + da + rr.uniform(-0.2, 0.2) for da in ((0.0, 0.8, -0.8) if k % 2 else (0.45, -0.6))], 1 + (k % 4 == 0)
        for a in tries:
            if want and spill(p, a, 1, dry=True):
                todo.append((p, a, rr.uniform(0.8, 1.35) * (1.25 if p.h > 38 else 0.75 if p.r < 5 else 1), len(todo) % 3 == 1))
                want -= 1
    for p in POOLS:
        G, CULL = p.group, p
        pool_mesh(p, 12 if p.r < 5 else 20)
    CULL = None
    G = 'woda'
    for p, a, w, warm in todo:
        spill(p, a, w, warm=warm)


# ---------------------------------------------------------------- geyser cone
def cone_mesh(cx, cy, prof, n, seed, lean=(0.0, 0.0), throat=True):
    """Lathed mineral cone: ledges in the profile, long stains running down."""
    rr = random.Random(seed)
    top = prof[-1][0]
    ph = [rr.uniform(0, 6.28) for _ in range(4)]

    jr = [rr.uniform(-1, 1) for _ in range(n)]

    def ring(z, r, amp=1.0, tilt=0.0):
        out = []
        for i in range(n):
            a = 2 * math.pi * i / n
            k = 1 + amp * (0.05 * math.sin(3 * a + ph[0] + z * 0.05) + 0.035 * math.sin(5 * a + ph[1]) + (0.05 if i % 2 else -0.045) + 0.035 * jr[(i + int(z / 9)) % n])
            t = z / top
            out.append((cx + lean[0] * t * t + r * k * math.cos(a), cy + lean[1] * t * t + r * k * math.sin(a), z + tilt * math.sin(a + ph[2] + z * 0.4)))
        return out
    streak = {}
    for _ in range(max(2, n // 5)):            # a few long mineral stains, the rest pale
        streak[rr.randrange(n)] = (rr.choice(('ochra', 'ochra', 'rdza', 'trawertyn3')), rr.uniform(0.35, 1.0))
    L = [ring(z, r, tilt=0.0 if k == 0 else (0.02 * top if top > 30 else 0.03 * top)) for k, (z, r) in enumerate(prof)]
    for k in range(len(L) - 1):
        lip = prof[k + 1][1] > prof[k][1]            # the outward ledges stay pale
        for i in range(n):
            a = 2 * math.pi * (i + 0.5) / n
            t = prof[k][0] / top
            m = rr.choice(('trawertyn', 'trawertyn2', 'trawertyn2')) if t > 0.45 else rr.choice(('trawertyn2', 'trawertyn2', 'trawertyn3'))
            if lip:
                m = 'trawertyn'
            elif i in streak and t < streak[i][1]:
                m = streak[i][0]
            elif t > 0.9:
                m = 'siarka' if i % 3 else 'ochra'
            j = (i + 1) % n
            flat = prof[k + 1][0] - prof[k][0] < 0.8 and prof[k + 1][1] < prof[k][1]
            face('siarka' if flat and i % 3 else m, (L[k][i], L[k][j], L[k + 1][j], L[k + 1][i]),
                 (math.cos(a), math.sin(a), 1.2 if flat else 0.1))
    if throat:
        z, r = prof[-1]
        a_ = ring(z - 0.4, r * 0.68, tilt=0.02 * top)
        b_ = ring(z - 3.0, r * 0.5)

        def inn(i):
            a = 2 * math.pi * (i + 0.5) / n
            return (-math.cos(a), -math.sin(a), 0.2)
        quads(L[-1], a_, 'siarka', (0, 0, 1))
        quads(a_, b_, 'rdza', inn)
        face('zar2', b_)


CONE = [(-0.5, 18.5), (1.8, 16.6), (2.6, 17.2), (3.2, 14.6), (7.0, 12.0), (8.2, 12.6), (8.9, 10.6), (14.5, 8.6), (21.0, 7.2), (22.3, 8.0), (23.0, 6.4),
        (30.5, 5.3), (34.0, 5.6), (34.8, 4.6), (42.0, 3.9), (47.5, 3.5), (48.6, 4.1), (49.2, 3.2), (55.0, 2.9), (57.2, 3.7), (58.2, 3.1)]


def cone_r(z):
    for (z0, r0), (z1, r1) in zip(CONE, CONE[1:]):
        if z0 <= z <= z1:
            return r0 + (r1 - r0) * (z - z0) / (z1 - z0)
    return 4.0


def geyser():
    global G
    G = 'gejzer'
    cone_mesh(KX, KY, CONE, 20, 21, lean=(4.0, -1.5))
    # shelf pools hanging on the flanks, spilling one into another
    shelves = [(250, 31.0, 3.4), (305, 24.0, 3.9), (215, 20.5, 4.2), (268, 14.5, 5.0), (330, 13.0, 4.4), (185, 10.0, 4.6),
               (232, 7.5, 5.4), (298, 6.2, 5.8), (262, 2.6, 6.2), (150, 4.0, 5.0), (345, 4.4, 5.0)]
    mine = []
    for k, (deg, z, r) in enumerate(shelves):
        a = math.radians(deg)
        t = (z / 58.4) ** 2
        cx, cy = KX + 4.0 * t, KY - 1.5 * t
        d = cone_r(z) + r * 0.45
        p = Pool(cx + d * math.cos(a), cy + d * math.sin(a), r, z, 500 + k, 'gejzer')
        POOLS.append(p)
        mine.append((p, a, cx, cy, d))
    for p, a, cx, cy, d in mine:
        if p.h < 8:
            pool_mesh(p, 12)
        else:
            pool_mesh(p, 12, shelf=(cx + (d - p.r) * math.cos(a), cy + (d - p.r) * math.sin(a), p.r * 1.9))
    G = 'woda'
    for k, (p, a, *_r) in enumerate(mine):
        spill(p, a + (0.5 if k % 2 else -0.4), 0.9, warm=k % 3 == 0)
    G = 'gejzer'
    # lesser fumaroles
    for k, (x, y, h, r) in enumerate(((-57, 15, 13, 5.0), (-52, 7.5, 7, 3.4), (-12.5, 8.5, 8.5, 3.6), (57, 36, 11, 4.4), (-60, 41, 17, 5.6))):
        cone_mesh(x, y, [(-0.4, r), (h * 0.28, r * 0.72), (h * 0.34, r * 0.78), (h * 0.38, r * 0.6), (h * 0.9, r * 0.34), (h, r * 0.42)],
                  8, 40 + k)
        LIGHTS.append(((x, y, h + 0.8), 60, (1.0, 0.55, 0.25)))
    # a twin spire grown to the cone's back flank
    cone_mesh(KX - 9.5, KY + 5.0, [(0, 8.0), (9, 6.2), (15, 4.8), (16, 5.3), (16.8, 4.2), (25, 3.0), (31, 2.4), (32.6, 3.0), (33.6, 2.4)], 12, 77, lean=(-3.0, 1.5))
    LIGHTS.append(((KX + 2, KY - 1, 59.5), 500, (1.0, 0.6, 0.3)))


# ---------------------------------------------------------------- basalt: back cliff with the stairway, side cliffs
STAIR = []


def stair_path():
    """Columns winding up the back of the terraces: (x, y, top)."""
    n = 29
    a, D = math.radians(-27), 43.0
    out = []
    for i in range(n):
        t = i / (n - 1)
        D = 43.0 - 34.0 * t
        out.append((TX + D * math.cos(a), TY + min(1.0, 0.92 + 0.08 * (1 - t)) * D * math.sin(a), 1.2 + 38.0 * t))
        a += 2.65 / max(D, 9)
        # studs along the arc per column: about 2.65, the rise about 1.36
    return out


def cliffs():
    global G
    rr = random.Random(8)
    G = 'schody'
    global STAIR
    STAIR = stair_path()
    for k, (x, y, h) in enumerate(STAIR):
        a = math.atan2(y - TY, x - TX)
        for d, dh in ((0.0, 0.0), (3.3, rr.uniform(-0.25, 0.1))):          # two columns abreast, about 7 studs wide
            hexcol(x + d * math.cos(a), y + d * math.sin(a), h + dh, 2.3, 'bazalt2' if (k + (d > 0)) % 2 else 'bazalt', a, cap='bazalt3')

    def near_stair(x, y):
        return min((math.hypot(x - (sx + 1.6 * math.cos(math.atan2(sy - TY, sx - TX))), y - (sy + 1.6 * math.sin(math.atan2(sy - TY, sx - TX)))), sh)
                   for sx, sy, sh in STAIR)

    def put(x, y, h, r=2.95):
        m = ('bazalt', 'bazalt2', 'bazalt')[rr.randrange(3)]
        hexcol(x, y, h, r, m, math.pi / 6)
        if rr.random() < 0.12:
            cyl('popiol', (x, y, h - 0.05), r * 0.85, 0.35, 6, r * 0.5)
    G = 'klif_tyl'
    s = 5.0
    row = 0
    y = 47.0
    while y < 67:
        x = -64.0 + (s / 2 if row % 2 else 0)
        while x < 62:
            d, sh = near_stair(x, y)
            back = (y - 47) / 20
            # skyline: a saddle by the cone, the highest organ pipes between the cone and the terraces, falling east
            top = 9 + 27 * math.exp(-((x + 9) / 13) ** 2) + 13 * math.exp(-((x + 58) / 9) ** 2) + 9 * math.exp(-((x - 24) / 16) ** 2)
            top *= 0.62 + 0.5 * back
            edge = math.hypot(x / 66, y / 66)
            ok = edge < 1.12 and math.hypot(x - KX, y - KY) > 16.5 and (y > 53 or -20 < x < 6)
            if d < 5.4:
                ok = False
            if any(p.holds(x, y, -1) and p.h > top - 1 for p in POOLS):
                ok = False
            if ok and (x < 44 or y < 58):
                put(x, y, max(2.0, top * rr.uniform(0.78, 1.12)))
            x += s
        y += s * 0.87
        row += 1
    # solid ground between the stair and the pools, stepping down from the upper pools
    for row in range(13):
        for k in range(14):
            x, y = TX - 32 + k * 5.0 + (2.5 if row % 2 else 0), 16 + row * 4.35
            d, sh = near_stair(x, y)
            a, dist = math.atan2(y - TY, x - TX), math.hypot(x - TX, y - TY)
            if d < 5.2 or d > 24 or any(p.holds(x, y, -1.2) for p in POOLS):
                continue
            sx, sy, _h = min(STAIR, key=lambda q: abs(math.atan2(q[1] - TY, q[0] - TX) - a))
            if dist < math.hypot(sx - TX, sy - TY) - 3 and -0.5 < a < 2.2:
                put(x, y, max(2.0, sh + rr.uniform(-1.5, 3.0)), 3.0)
    G = 'klif_boki'
    # west cliff over the burrows, east cliff behind the bathhouse
    for row in range(3):
        for k in range(13):
            y = -30 + k * 4.4 + (2.2 if row % 2 else 0)
            x = -55.5 - row * 4.6
            top = (11 + 15 * math.exp(-((y + 8) / 15) ** 2)) * (0.55 + 0.3 * row) * rr.uniform(0.85, 1.12)
            if y > 1 and row == 0:
                continue
            if y > 4 and row == 1:
                continue
            put(x, y, top)
    for row in range(2):
        for k in range(11):
            y = -50 + k * 4.4 + (2.2 if row % 2 else 0)
            x = 61.0 + row * 4.4
            top = (7 + 15 * math.exp(-((y + 44) / 9) ** 2) + 7 * math.exp(-((y + 14) / 9) ** 2)) * (0.7 + 0.35 * row) * rr.uniform(0.85, 1.1)
            put(x, y, top, 2.8)
    for k, (x, y, h) in enumerate(((56, -49, 9), (52, -51, 5.5), (56.5, -53, 13), (-51, -31, 7), (-54.5, -34, 12), (-60, -36, 16), (-64, -33, 21),
                                   (-58, -40, 9), (-63, -41, 13), (-63, -46.5, 8))):
        put(x, y, h)
    # fallen columns
    for x, y, rz, L in ((-22, 2, 0.5, 8), (50, -3.5, 2.7, 7), (-49, -21, 1.2, 6)):
        cyl('bazalt2', (x, y, 1.6), 1.9, L, 6, 1.9, (0, math.pi / 2, rz))


# ---------------------------------------------------------------- plaza of cracked ash clay, creek
def on_clay(x, y):
    return math.hypot(x, y + 30) < 16.5 or (abs(x) < 6.2 and -66 < y < -40)


def plaza():
    global G
    G = 'plac'
    rr = random.Random(3)
    P = scatter(-18, 18, -66, -12, 4.3, on_clay, 6)
    ring = [(x, y) for x, y in scatter(-26, 26, -74, -4, 4.3, lambda x, y: not on_clay(x, y), 7)]
    C = cells(P + ring, 7)
    for (x, y), c in zip(P, C):
        # dark ground of the cracks, then the plate on it
        face('szczelina', [(u, v, 0.06) for u, v in shrink(c, -0.12)])
        face(('glina', 'glina2', 'glina3')[rr.randrange(3)], [(u, v, 0.16) for u, v in shrink(c, 0.34)])
    # the warm creek from the terraces to the bathhouse
    G = 'woda'
    W = [(20.0, -8.5), (22.5, -10.5), (27.0, -10.8), (32.0, -8.6), (37.0, -8.8), (39.6, -10.6), (40.0, -13.4)]
    for k in range(len(W) - 1):
        a, b = Vector((*W[k], 0)), Vector((*W[k + 1], 0))

        def nrm(i):
            p, q = W[max(0, i - 1)], W[min(len(W) - 1, i + 1)]
            v = Vector((-(q[1] - p[1]), q[0] - p[0], 0))
            return v.normalized()
        na, nb = nrm(k), nrm(k + 1)
        for w0, w1, m, z in ((-2.4, -1.3, 'ochra', 0.1), (-1.3, -0.6, 'woda_o', 0.14), (-0.6, 0.6, 'woda_t', 0.14), (0.6, 1.3, 'woda_o', 0.14),
                             (1.3, 2.4, 'ochra', 0.1)):
            face(m, [(*(a + na * w0).to_2d(), z), (*(a + na * w1).to_2d(), z), (*(b + nb * w1).to_2d(), z), (*(b + nb * w0).to_2d(), z)])


# ---------------------------------------------------------------- basking slabs, burrows, eggs, skins
def basking():
    global G
    G = 'plyty'
    rr = random.Random(12)
    for (cx, cy, rad, seed) in ((-34.0, -9.0, 11.0, 1), (-31.0, 9.0, 6.0, 2)):
        def ins(x, y):
            return math.hypot((x - cx) / 1.15, y - cy) < rad
        P = scatter(cx - rad * 1.3, cx + rad * 1.3, cy - rad, cy + rad, 5.6, ins, seed)
        ring = scatter(cx - rad * 2, cx + rad * 2, cy - rad * 1.7, cy + rad * 1.7, 5.6, lambda x, y: not ins(x, y), seed + 50)
        for (x, y), c in zip(P, cells(P + ring, 9)):
            edge = min(math.hypot(x - u, y - v) for u, v in ring) < 6.6
            face('szczelina' if edge else 'zar', [(u, v, 0.07 if edge else 0.1) for u, v in shrink(c, 0.5 if edge else -0.45)])
            q = shrink(c, 0.6)
            q2 = shrink(c, 1.0)
            h = rr.uniform(0.5, 1.5)
            tx, ty = rr.uniform(-0.05, 0.05), rr.uniform(-0.05, 0.05)

            def top(u, v):
                return h + (u - x) * tx + (v - y) * ty
            m = ('bazalt', 'bazalt2', 'bazalt3')[rr.randrange(3)]
            hull(m, [(u, v, 0.0) for u, v in q] + [(u, v, top(u, v) - 0.18) for u, v in q] + [(u, v, top(u, v)) for u, v in q2])
            if rr.random() < 0.6 and len(q2) > 3:      # an ember crack wandering across the slab
                a, b = q2[0], q2[len(q2) // 2]
                pts = [(a[0] + (b[0] - a[0]) * t + (rr.uniform(-0.6, 0.6) if 0 < t < 1 else 0),
                        a[1] + (b[1] - a[1]) * t + (rr.uniform(-0.6, 0.6) if 0 < t < 1 else 0)) for t in (0.02, 0.3, 0.55, 0.8)]
                dx, dy = b[0] - a[0], b[1] - a[1]
                L = math.hypot(dx, dy) or 1
                nx, ny = -dy / L, dx / L
                for i, (w0, w1) in enumerate(((0.06, 0.2), (0.2, 0.16), (0.16, 0.0))):
                    p0, p1 = pts[i], pts[i + 1]
                    f = [(p0[0] + nx * w0, p0[1] + ny * w0), (p0[0] - nx * w0, p0[1] - ny * w0), (p1[0] - nx * w1, p1[1] - ny * w1)]
                    if w1:
                        f.append((p1[0] + nx * w1, p1[1] + ny * w1))
                    face('zar2', [(u, v, top(u, v) + 0.05) for u, v in f])
        LIGHTS.append(((cx, cy, 3.0), 160, (1.0, 0.45, 0.18)))


def burrow(x, y, s, rz, seed):
    """Arched den mouth with warm light inside; the mouth looks along local -Y."""
    rr = random.Random(seed)
    with place((x, y, 0), rz=rz):
        hull('bazalt', [(sx * s * w, s * d, s * z) for w, d, z in ((2.7, -0.3, -0.1), (3.2, 2.2, -0.1), (2.2, 4.6, -0.1), (2.3, 0.3, 1.9),
                                                                   (1.3, 0.5, 3.0), (1.6, 2.6, 3.2), (0.6, 3.8, 2.3))
                        for sx in (-1, 1)])
        A = [math.pi * i / 6 for i in range(7)]
        arch = [(1.65 * s * math.cos(a), -0.42 * s, 2.05 * s * math.sin(a) + 0.02) for a in A]
        face('zar', arch, (0, -1, 0))
        face('zar2', [(p[0] * 0.66, -0.47 * s, p[2] * 0.66) for p in arch], (0, -1, 0))
        face('czern', [(p[0] * 0.3, -0.52 * s, p[2] * 0.4) for p in arch], (0, -1, 0))
        for i in range(7):
            a = A[i]
            rock('bazalt3' if i % 2 else 'bazalt2', (1.95 * s * math.cos(a), -0.55 * s, 2.35 * s * math.sin(a) + 0.15), (0.62 * s, 0.75 * s, 0.6 * s), seed * 9 + i, 8)
        face('zar', [(1.2 * s, -0.5 * s, 0.1), (-1.2 * s, -0.5 * s, 0.1), (-0.5 * s, -2.6 * s, 0.1), (0.7 * s, -2.2 * s, 0.1)])
        LIGHTS.append((tuple(XF @ Vector((0, -2.0 * s, 1.4 * s))), 110 * s, (1.0, 0.5, 0.2)))


def egg(x, y, z, s, m, rot):
    n = 8
    M = mtx((x, y, z), rot)
    pts = []
    for t, r in ((0.0, 0.4), (0.3, 0.85), (0.72, 0.92), (1.15, 0.6), (1.4, 0.22)):
        for i in range(n):
            a = 2 * math.pi * i / n
            pts.append((r * s * math.cos(a), r * s * math.sin(a), t * s * 1.7))
    hull(m, pts, M)


def clutch(x, y, s, seed, n=5):
    rr = random.Random(seed)
    m = 9
    for i in range(m):      # nest ring of warm stones and cinders
        a = 2 * math.pi * i / m
        rock('bazalt3' if i % 3 else 'siarka2', (x + 3.3 * s * math.cos(a), y + 3.3 * s * math.sin(a), 0.25), (1.25 * s, 0.85 * s, 0.75 * s), seed * 7 + i, 7)
    face('szczelina', [(x + 3.1 * s * math.cos(2 * math.pi * i / m), y + 3.1 * s * math.sin(2 * math.pi * i / m), 0.14) for i in range(m)])
    for i in range(n):
        a = 2 * math.pi * i / (n - 1) + 0.4
        d = 0 if i == n - 1 else 1.6 * s
        egg(x + d * math.cos(a), y + d * math.sin(a), 0.1, s * rr.uniform(0.85, 1.05) * (1.25 if i == n - 1 else 1),
            'jajo' if i % 2 else 'jajo2', (rr.uniform(-0.25, 0.25), rr.uniform(-0.25, 0.25), rr.uniform(0, 3)))
    LIGHTS.append(((x, y, 4.0 * s), 50, (1.0, 0.55, 0.25)))


def shed_skin(x, y, z, s, rz, bend):
    """Dry papery skin of a big salamander: flattened body arc, split along the back, empty legs."""
    with place((x, y, z), rz=rz):
        W = [0.35, 0.75, 0.6, 1.0, 1.15, 1.0, 0.65, 0.42, 0.22, 0.04]
        pts = []
        px, py, a = 0.0, 0.0, 0.0
        for w in W:
            pts.append((px, py, a, w))
            px += 1.15 * s * math.cos(a)
            py += 1.15 * s * math.sin(a)
            a += bend
        for i in range(len(pts) - 1):
            (x0, y0, a0, w0), (x1, y1, a1, w1) = pts[i], pts[i + 1]
            P = []
            for xx, yy, aa, w in ((x0, y0, a0, w0), (x1, y1, a1, w1)):
                for d, zz in ((-1, 0.0), (-0.6, 0.42), (0.6, 0.42), (1, 0.0)):
                    P.append((xx - math.sin(aa) * d * w * s, yy + math.cos(aa) * d * w * s, zz * (0.4 + w) * s))
            hull('wylinka2' if i % 3 == 1 else 'wylinka', P)
        for i, sgn in ((3, 1), (3, -1), (5, 1), (5, -1)):
            x0, y0, a0, w0 = pts[i]
            b = a0 + sgn * 1.2
            p = Vector((x0 - math.sin(a0) * sgn * w0 * 0.8 * s, y0 + math.cos(a0) * sgn * w0 * 0.8 * s, 0.2 * s))
            q = p + Vector((math.cos(b), math.sin(b), -0.08)) * 1.2 * s
            limb('wylinka', p, q, 0.28 * s, 0.2 * s, 5)
            limb('wylinka2', q, q + Vector((math.cos(b - sgn * 0.9), math.sin(b - sgn * 0.9), 0)) * 0.8 * s, 0.2 * s, 0.28 * s, 5)


def life():
    global G
    G = 'gniazda'
    for k, (x, y, s, rz) in enumerate(((-51.5, -22.5, 1.25, 1.35), (-50.5, -9.5, 1.7, 1.5), (-51.0, 1.5, 1.1, 1.9), (-13.5, 41.5, 1.5, 0.2))):
        burrow(x, y, s, rz, 60 + k)
    for k, (x, y, s, n) in enumerate(((-42.0, 6.0, 1.15, 5), (-19.5, -8.0, 1.0, 5), (54.0, 7.5, 1.0, 4))):
        clutch(x, y, s, 80 + k, n)
    shed_skin(-38.0, -11.0, 1.35, 1.0, 0.4, 0.22)
    shed_skin(-24.0, -20.5, 0.1, 0.9, 2.6, -0.28)
    shed_skin(47.0, -6.0, 0.1, 1.05, 0.2, 0.2)
    shed_skin(18.5, -43.0, 0.1, 0.8, 1.2, 0.25)
    G = 'detale'
    rr = random.Random(15)
    # scorched reeds by the water and the creek
    for k, (x, y) in enumerate(((-19, 3), (-9, -5), (4, -10), (17, -11), (25, -7.5), (29.5, -12.3), (35.5, -6.2), (57, 14), (-20, 21), (45, 1))):
        for i in range(6):
            a, d = rr.uniform(0, 6.28), rr.uniform(0.2, 1.7)
            p = Vector((x + d * math.cos(a), y + d * math.sin(a), -0.2))
            q = p + Vector((rr.uniform(-0.8, 0.8), rr.uniform(-0.8, 0.8), rr.uniform(2.6, 5.4)))
            limb('trzcina' if i % 2 else 'trzcina2', p, q, 0.16, 0.05, 3)
            if i % 3 == 0:
                limb('trzcina', q - Vector((0, 0, 0.2)), q + (q - p).normalized() * 1.1, 0.26, 0.18, 5)
    for k, (x, y, r) in enumerate(((-17, -1, 2.6), (-6, -7.5, 2.2), (11, -11, 2.8), (31, -4.6, 2.4), (47, 4, 2.8), (-57, 21.5, 3.6), (-43, 12.5, 3.0), (-27, 16, 2.6), (-18.5, 12, 3.0),
                                   (56, 26, 2.6), (59, 30, 2.8), (-51, 12, 2.2), (-13, 12.5, 2.4), (-46.5, -1.5, 1.8), (-60, 30, 3.0))):
        crust(x, y, r, 300 + k, 'siarka' if k % 3 else 'siarka2')
    for k, (x, y, s) in enumerate(((-58, 4, 2.6), (-19, -47, 2.2), (22, -52, 2.6), (54.5, -44.5, 1.9), (-22, 48.5, 2.0), (61, 20, 2.4), (-47, -27.5, 1.7), (45, -50, 1.6), (-61, 24, 2.2), (-31, -27, 1.5),
                                   (19, -18, 1.1))):
        shards(x, y, s, 400 + k)
    for k, (x, y, L, W, h, rz) in enumerate(((36, -56, 10, 4, 2.4, 0.2), (-34, -58, 11, 4, 2.6, -0.15), (63, 6, 6, 3, 2.0, 1.4), (-63, -56, 6, 4, 2.4, 0.8), (61, 46, 6, 4, 3, 0.8))):
        ash_drift((x, y, 0), L, W, h, rz, 700 + k)


# ---------------------------------------------------------------- bathhouse of the ash kingdom
def column(x, y, z0, h, broken=False, seed=0):
    rr = random.Random(seed)
    box('kamien2', (x, y, z0 + 0.3), (3.0, 3.0, 0.6))
    cyl('kamien', (x, y, z0 + 0.6), 1.3, 0.6, 10, 1.05)
    cyl('kamien3', (x, y, z0 + 1.2), 1.0, 1.7, 10, 0.98)
    cyl('kafel2', (x, y, z0 + 2.9), 1.03, 0.5, 10)
    if broken:
        hull('kamien3', [(x + r * math.cos(a), y + r * math.sin(a), z) for i in range(10) for a in [2 * math.pi * (i + 0.5) / 10]
                         for r, z in ((0.96, z0 + 3.4), (0.92, z0 + max(3.6, h * (0.88 + 0.12 * math.sin(a + seed))) + rr.uniform(-0.2, 0.2)))])
        return
    cyl('kamien3', (x, y, z0 + 3.4), 0.96, h - 5.6, 10, 0.86)
    cyl('kafel2', (x, y, z0 + h - 2.2), 0.92, 0.4, 10)
    cyl('kamien', (x, y, z0 + h - 1.8), 0.88, 1.1, 8, 1.6)      # flaring capital like a flame bowl
    box('kamien2', (x, y, z0 + h - 0.35), (3.3, 3.3, 0.7))


def brazier(x, y, z0, h=3.0, power=170):
    cyl('kamien2', (x, y, z0), 0.85, h, 6, 0.55)
    cyl('braz', (x, y, z0 + h), 0.6, 0.9, 8, 1.4)
    cyl('zar', (x, y, z0 + h + 0.75), 1.15, 0.35, 7, 0.7)
    cyl('zar2', (x, y, z0 + h + 1.0), 0.6, 1.5, 5, 0.0)
    LIGHTS.append((tuple(XF @ Vector((x, y, z0 + h + 2.4))), power, (1.0, 0.6, 0.28)))


BATH = (42.0, -28.0)
MOS = (24.0, -28.0)


def bathhouse():
    global G
    G = 'laznia'
    rr = random.Random(31)
    with place((*BATH, 0), rz=-math.pi / 2):
        # podium round the bath (front = local -Y, towards the plaza)
        X, Y0, Y1 = 15.0, -12.5, 12.0
        bx, b0, b1 = 6.5, -3.0, 7.5
        boxr('kamien2', -X, X, Y0, b0, -0.6, 1.0)
        boxr('kamien2', -X, X, b1, Y1, -0.6, 1.0)
        boxr('kamien2', -X, -bx, b0, b1, -0.6, 1.0)
        boxr('kamien2', bx, X, b0, b1, -0.6, 1.0)
        boxr('kamien', -X + 3, X - 5, Y0 - 1.6, Y0, -0.6, 0.5)
        # kerb (one stone gone) and the water
        for sy, yy in ((-1, b0), (1, b1)):
            for i in range(4):
                if sy < 0 and i == 1:
                    continue
                boxr('kamien3', -bx + i * bx / 2 + 0.06, -bx + (i + 1) * bx / 2 - 0.06, yy - 0.6, yy + 0.6, 0.9, 1.6)
        for sx in (-1, 1):
            for i in range(3):
                L = (b1 - b0 - 1.2) / 3
                boxr('kamien3', sx * bx - 0.6, sx * bx + 0.6, b0 + 0.6 + i * L + 0.05, b0 + 0.6 + (i + 1) * L - 0.05, 0.9, 1.6)
        R0 = [(bx, b0), (bx, b1), (-bx, b1), (-bx, b0)]
        my = (b0 + b1) / 2
        prev = R0
        for k, m in ((0.86, 'woda_o'), (0.7, 'woda_z'), (0.56, 'woda_g')):
            cur = [(x * k, my + (y - my) * k) for x, y in R0]
            quads([(*p, 0.75) for p in prev], [(*p, 0.75) for p in cur], m, (0, 0, 1))
            prev = cur
        face('woda_t', [(*p, 0.75) for p in prev])
        LIGHTS.append((tuple(XF @ Vector((0, my, 3))), 120, (0.45, 0.95, 0.9)))
        # tiled border of triangles round the bath, many gone
        def tri_row(x0, x1, y, up):
            n = int(abs(x1 - x0) / 1.1)
            for i in range(n):
                if rr.random() < 0.3:
                    continue
                a = x0 + (x1 - x0) * i / n
                b = x0 + (x1 - x0) * (i + 1) / n
                face(('kafel', 'kafel3', 'kafel2', 'kafel4')[i % 4], [(a, y, 1.06), (b, y, 1.06), ((a + b) / 2, y + up, 1.06)])
        tri_row(-9, 9, b0 - 2.6, 1.2)
        tri_row(-9, 9, b0 - 2.8, -1.2)
        # front colonnade: three stand with their beam, three are broken
        H = 11.5
        for i, x in enumerate((-13.0, -8.2, -3.4, 3.4, 8.2, 13.0)):
            column(x, Y0 + 2.0, 1.0, H if i < 3 else (7.4, 3.8, 5.6)[i - 3], i >= 3, i)
        boxr('kamien', -14.6, -1.9, Y0 + 0.7, Y0 + 3.3, 1.0 + H, 2.5 + H)
        hull('kamien3', [(x, y, z) for x, z in ((-15.0, 2.5 + H), (-1.4, 2.5 + H), (-15.0, 3.3 + H), (-2.6, 3.3 + H)) for y in (Y0 + 0.3, Y0 + 3.7)])
        for i in range(7):     # frieze of invented flame-drops
            x = -13.8 + i * 1.85
            face('kafel' if i % 2 else 'kafel3', [(x - 0.5, Y0 + 0.66, 1.35 + H), (x + 0.5, Y0 + 0.66, 1.35 + H), (x + 0.12, Y0 + 0.66, 2.3 + H)], (0, -1, 0))
        for k, (x, y, L, a) in enumerate(((5.6, -17.5, 2.6, 0.25), (9.2, -16.6, 2.4, 0.05), (12.4, -17.6, 2.0, 0.6))):     # fallen drums
            cyl('kamien3', (x, y, 0.95), 0.98, L, 10, 0.95, (0, math.pi / 2, a))
        hull('kamien', [(x + 15.0, y - 13.6, z) for x, y, z in ((-1.7, -1.2, 0), (1.5, -1.4, 0), (1.6, 1.2, 0), (-1.5, 1.4, 0), (-1.3, -0.9, 1.1), (1.2, -1.0, 1.7), (1.3, 0.9, 1.5), (-1.1, 1.0, 1.0))])
        # side walls: broken courses with one arched niche each
        for sx, prof in ((-1, (9.5, 9.0, 7.4, 6.2)), (1, (3.0, 4.6, 5.2, 7.8))):
            for i, h in enumerate(prof):
                y0 = -4.0 + i * 4.0
                boxr('kamien' if i % 2 else 'kamien2', sx * 14.2 - 0.8, sx * 14.2 + 0.8, y0, y0 + 4.0, 1.0, 1.0 + h)
                boxr('kamien3', sx * 14.2 - 0.95, sx * 14.2 + 0.95, y0 + rr.uniform(0, 1), y0 + 3.6, 1.0 + h, 1.7 + h)
                if h > 6:
                    f = [(sx * 13.35, y0 + 2 + 1.0 * math.cos(a), 3.2 + (2.0 if s_ else 0) + (1.0 * math.sin(a) if s_ else 0)) for a, s_ in
                         ((0, 0), (0, 1), (0.8, 1), (math.pi / 2, 1), (2.34, 1), (math.pi, 1), (math.pi, 0))]
                    face('kafel2', f, (-sx, 0, 0))
        # apse with a broken half dome behind the bath
        cy, ro, ri, n = 11.0, 9.0, 7.7, 9
        hs = [9.6, 9.6, 9.6, 9.6, 9.6, 8.2, 6.0, 4.2, 2.8]
        seg = lambda i: (math.pi * (1 - i / n))
        for i in range(n):
            a0, a1 = seg(i), seg(i + 1)
            pts = [(r * math.cos(a), cy + r * math.sin(a), z) for r in (ri, ro) for a in (a0, a1) for z in (0.2, 1.0 + hs[i])]
            hull('kamien' if i % 2 else 'kamien2', pts)
            am = (a0 + a1) / 2
            if hs[i] > 7:
                hull('kamien3', [(r * math.cos(a), cy + r * math.sin(a), 1.0 + hs[i] + z) for r in (ri - 0.3, ro + 0.4) for a in (a0, a1) for z in (-0.7, 0.0)])
                c = Vector(((ri - 0.06) * math.cos(am), cy + (ri - 0.06) * math.sin(am), 0))
                t = Vector((-math.sin(am), math.cos(am), 0))
                face('kafel' if i % 2 else 'kafel3', [tuple(c + t * u + Vector((0, 0, z))) for u, z in ((-0.7, 3.0), (0.7, 3.0), (0.7, 5.6), (0, 6.8), (-0.7, 5.6))],
                     (-math.cos(am), -math.sin(am), 0))
        for i in range(5):       # dome shell in two rings
            a0, a1 = seg(i), seg(i + 1)
            for j in range(3 if i < 3 else 2 if i == 3 else 1):
                e0, e1 = j * 0.42, (j + 1) * 0.42 - (0.12 if (i == 4 or (i == 2 and j == 2)) else 0)
                pts = [(r * math.cos(e) * math.cos(a), cy + r * math.cos(e) * math.sin(a), 1.0 + 9.6 + r * 0.92 * math.sin(e))
                       for r in (ri + 0.1, ro) for a in (a0, a1) for e in (e0, e1)]
                hull(('kamien3', 'kamien', 'kafel2')[(i + j) % 2 if j < 2 else 2], pts)
        # rubble of the dome
        for k, (x, y, s) in enumerate(((6.0, 9.4, 1.5), (9.0, 12.6, 1.8), (11.2, 9.0, 1.2), (9.4, 5.2, 0.9), (16.8, 14.0, 1.6), (17.4, 3.0, 1.1), (12.5, 16.2, 1.4))):
            rock('kamien' if k % 2 else 'kamien3', (x, y, (1.0 if abs(x) < 14 and y < 12 else 0) + s * 0.4), (s * 1.2, s, s * 0.8), 90 + k, 9)
        brazier(-10.6, -14.6, 0.0, 3.2)
        brazier(10.2, -5.6, 1.0, 2.6)
        # spout: a stone salamander head pouring into the bath
        hull('kamien3', [(x, y, z) for x, y, z in ((-1.1, 11, 1.0), (1.1, 11, 1.0), (-1.1, 11, 3.6), (1.1, 11, 3.6), (-0.8, 8.4, 2.4), (0.8, 8.4, 2.4), (-0.6, 8.2, 3.0), (0.6, 8.2, 3.0), (-1.2, 9.8, 1.0), (1.2, 9.8, 1.0))])
        for z0, z1, y0, y1 in ((2.5, 2.2, 8.3, 7.4), (2.2, 0.8, 7.4, 6.9)):
            face('woda_t', [(-0.5, y0, z0), (0.5, y0, z0), (0.5, y1, z1), (-0.5, y1, z1)], (0, -0.6, 1))
    # round mosaic before the steps: spiralling bands of tiles (invented), a bite broken out of it
    G = 'mozaika'
    mx, my = MOS
    face('kamien2', [(mx + 7.6 * math.cos(2 * math.pi * i / 24), my + 7.6 * math.sin(2 * math.pi * i / 24), 0.08) for i in range(24)])
    rings = [0.0, 1.3, 2.6, 3.9, 5.2, 6.5, 7.2]
    N = 24
    cols = ['kafel', 'kafel4', 'kafel3', 'kafel4', 'kafel2', 'kafel4']
    for i in range(1, 6):
        for j in range(N):
            a0 = 2 * math.pi * (j + i * 0.5) / N
            a1 = a0 + 2 * math.pi / N
            am = (a0 + a1) / 2
            bite = math.hypot(rings[i] * math.cos(am) - 4.8, rings[i] * math.sin(am) + 4.6)
            if bite < 3.6 or rr.random() < (0.5 if bite < 5 else 0.07):
                continue
            g = 0.012
            r0, r1 = rings[i] + 0.08, rings[i + 1] - 0.06
            m = cols[((j + i * 2) // 2) % 6]
            # kite-like tile: slanted sides make the bands turn like a whirl
            sl = math.pi / N
            face(m, [(mx + r * math.cos(a), my + r * math.sin(a), 0.2) for r, a in ((r0, a0 + g), (r1, a0 + g + sl), (r1, a1 - g + sl), (r0, a1 - g))])
    face('kafel3', [(mx + 1.2 * math.cos(2 * math.pi * i / 12), my + 1.2 * math.sin(2 * math.pi * i / 12), 0.2) for i in range(12)])


# ---------------------------------------------------------------- the way in: two stone salamanders on basalt plinths
def stone_salamander(c, s, rz, flip=1):
    """Old carved guardian: a salamander resting on its elbows, head raised, tail round the plinth."""
    with place(c, rz=rz):
        def seg(a, b, w0, h0, w1, h1, m='kamien'):
            a, b = Vector(a), Vector(b)
            d = (b - a)
            n = Vector((-d.y, d.x, 0)).normalized()
            P = []
            for p, w, h in ((a, w0, h0), (b, w1, h1)):
                for u, z in ((-1, -0.7), (-1, 0.2), (-0.55, 1), (0.55, 1), (1, 0.2), (1, -0.7)):
                    P.append((p + n * u * w + Vector((0, 0, z * h))) * s)
            hull(m, P)
        f = flip
        seg((0, 2.6, 1.0), (0, 0.6, 1.5), 1.0, 0.9, 1.25, 1.1)
        seg((0, 0.6, 1.5), (0, -1.6, 1.7), 1.25, 1.1, 1.05, 0.95)
        seg((0, -1.6, 1.7), (0, -3.0, 2.2), 1.05, 0.95, 0.8, 0.7)
        # head: long flat wedge, small eyes at the sides
        hull('kamien3', [(x * s, y * s, z * s) for x, y, z in ((-0.8, -2.8, 1.7), (0.8, -2.8, 1.7), (-0.75, -2.9, 2.9), (0.75, -2.9, 2.9), (-1.15, -3.9, 1.8), (1.15, -3.9, 1.8),
                                                              (-0.85, -4.1, 2.8), (0.85, -4.1, 2.8), (-0.5, -6.3, 1.75), (0.5, -6.3, 1.75), (-0.42, -6.1, 2.1), (0.42, -6.1, 2.1))])
        for sx in (-1, 1):
            blob('kafel3', (sx * 0.92 * s, -4.2 * s, 2.5 * s), (0.2 * s, 0.3 * s, 0.2 * s), 3, 8)
            limb('kamien2', (sx * 0.9 * s, -1.2 * s, 1.9 * s), (sx * 2.0 * s, -1.9 * s, 1.0 * s), 0.5 * s, 0.4 * s, 6)
            limb('kamien2', (sx * 2.0 * s, -1.9 * s, 1.0 * s), (sx * 1.7 * s, -3.2 * s, 0.2 * s), 0.42 * s, 0.32 * s, 6)
            limb('kamien2', (sx * 0.9 * s, 1.6 * s, 1.2 * s), (sx * 2.1 * s, 0.7 * s, 1.0 * s), 0.55 * s, 0.4 * s, 6)
            limb('kamien2', (sx * 2.1 * s, 0.7 * s, 1.0 * s), (sx * 1.9 * s, 2.0 * s, 0.2 * s), 0.42 * s, 0.32 * s, 6)
        seg((0, 2.4, 1.0), (f * 0.9, 4.2, 0.7), 0.95, 0.85, 0.7, 0.6)
        seg((f * 0.9, 4.2, 0.7), (f * 2.6, 4.4, 0.5), 0.7, 0.6, 0.45, 0.45)
        seg((f * 2.6, 4.4, 0.5), (f * 3.7, 3.2, 0.35), 0.45, 0.45, 0.12, 0.3)
        for i in range(5):       # crest of tiles down the back
            y = 2.0 - i * 0.95
            z = 2.0 + max(0, (1.2 - y)) * 0.42
            hull('kafel', [(x * s, (y + dy) * s, (z + dz) * s) for x, dy, dz in ((-0.14, -0.35, -0.2), (0.14, -0.35, -0.2), (-0.14, 0.35, -0.2), (0.14, 0.35, -0.2), (0, 0.2, 0.65))])


def gate():
    global G
    G = 'brama'
    rr = random.Random(41)
    for sx in (-1, 1):
        x, y = sx * 13.0, -55.0
        for k, (dx, dy, h, r) in enumerate(((0, 0, 7.0, 3.0), (sx * 5.0, 1.2, 7.0, 2.9), (sx * 3.0, 5.2, 13.5, 2.9), (sx * 8.0, 5.0, 17.5, 3.0), (sx * 9.6, 0.6, 6.0, 2.8),
                                            (0.2 * sx, -4.9, 5.8, 2.8), (sx * 4.8, -3.9, 4.6, 2.8), (sx * -1.9, 4.8, 5.0, 2.6), (sx * 12.6, 4.4, 9.5, 2.8), (sx * 5.6, 9.6, 8.0, 2.8))):
            hexcol(x + dx, y + dy, h * (1 if sx < 0 else 1.12 if h > 12 else 1), r, 'bazalt' if k % 2 else 'bazalt2', math.pi / 6, cap='bazalt3' if k in (0, 1, 5) else None)
        stone_salamander((x + sx * 2.0, y + 0.2, 7.0), 1.3, sx * -0.95, sx)
        brazier(sx * 8.8, -61.5, 0.0, 3.4, 200)


# ---------------------------------------------------------------- the hyenas' corner
def hyenas():
    global G
    G = 'hieny'
    rr = random.Random(51)
    cx, cy = -40.0, -43.0
    with place((cx, cy, 0)):
        face('glina2', [((9.5 + 1.2 * math.sin(3 * a)) * math.cos(a), (8.5 + math.sin(2 * a + 1)) * math.sin(a), 0.07) for a in [2 * math.pi * i / 18 for i in range(18)]])
        # rock shelter: two flanks and a leaning roof slab over a dark hollow
        with place((-13.0, -3.0, 0), rz=1.25):
            rock('bazalt2', (-5.6, 1.5, 1.8), (3.4, 4.2, 4.4), 1, 12, 0.5)
            rock('bazalt', (5.8, 1.8, 1.6), (3.6, 4.2, 4.0), 2, 12, 0.5)
            rock('bazalt', (0, 5.6, 2.2), (5.5, 3.0, 5.4), 3, 12, 0.5)
            hull('bazalt3', [(-7.4, -1.0, 4.6), (-2.5, -3.6, 4.4), (5.0, -2.8, 5.0), (7.8, 1.6, 6.4), (4.6, 6.4, 7.6), (-6.6, 5.0, 7.0), (-6.4, -1.4, 6.0), (-1.8, -3.9, 5.8), (4.4, -3.2, 6.6), (6.6, 1.8, 8.4), (3.0, 5.4, 9.8), (-4.8, 4.4, 9.0)])
            face('czern', [(-4.6, 1.2, 0.1), (4.8, 1.2, 0.1), (4.6, 1.2, 5.4), (-4.4, 1.2, 5.0)], (0, -1, 0))
        # rib cage of an old giant beast, clean and white
        with place((1.5, 4.6, 0), rz=0.25):
            P = [Vector((-6.5 + i * 1.45, 0.3 * math.sin(i * 0.7), 3.0 - 0.05 * (i - 4) ** 2)) for i in range(10)]
            for i, p in enumerate(P):
                box('kosc2' if i % 2 else 'kosc', p, (1.05, 0.9, 0.85), (0, 0.06 * (i - 4), 0))
                if 1 <= i <= 7:
                    w = 3.1 - 0.18 * abs(i - 4)
                    for sy in (-1, 1):
                        if (i, sy) in ((3, -1), (6, 1)):
                            continue
                        q1 = p + Vector((0.1, sy * w * 0.7, 0.35))
                        q2 = p + Vector((0.3, sy * w, -1.2))
                        q3 = Vector((p.x + 0.5, p.y + sy * w * 0.78, 0.0))
                        limb('kosc', p, q1, 0.3, 0.28, 4)
                        limb('kosc', q1, q2, 0.28, 0.24, 4)
                        limb('kosc2', q2, q3, 0.24, 0.1, 4)
        skull((-7.4, 4.2, 0.0), 2.3, -1.2, 1, 0.05)
        for k, (x, y, s, rz) in enumerate(((3.0, -5.0, 1.0, 0.6), (-2.6, -4.0, 0.8, 2.4), (6.0, -1.5, 0.9, 4.2))):
            skull((x, y, 0), s, rz, k)
        for k in range(9):
            a, d = rr.uniform(0, 6.28), rr.uniform(2.0, 7.5)
            x, y, t = d * math.cos(a), d * math.sin(a) - 1.5, rr.uniform(0, 3.1)
            L = rr.uniform(1.6, 2.8)
            u = Vector((math.cos(t), math.sin(t), 0))
            p = Vector((x, y, 0.3))
            limb('kosc' if k % 2 else 'kosc2', p, p + u * L, 0.2, 0.2, 5)
            for e in (p, p + u * L):
                blob('kosc', e, (0.36, 0.36, 0.3), k, 7)


# ---------------------------------------------------------------- render-only context
FIGS = [(3.0, -36.0, 0.5), (-4.4, -72.0, 0.2), (8.0, -4.4, 0.4)]


def puff(x, y, z, r, seed, squash=0.8):
    b = bmesh.new()
    bmesh.ops.create_icosphere(b, subdivisions=2, radius=1.0)
    M = Matrix.Translation((x, y, z)) @ Matrix.Diagonal((r, r, r * squash, 1))
    bmesh.ops.transform(b, matrix=M, verts=b.verts)
    merge(b, 'c_para')


def context_scene():
    global G
    G = 'ctx'
    rr = random.Random(9)
    face('c_ash', [(-1800, -1800, 0), (1800, -1800, 0), (1800, 1800, 0), (-1800, 1800, 0)])
    # the way to the road, the road of the pass across the view
    face('c_trail', [(-5.5, -66, 0.03), (5.5, -66, 0.03), (6, -112, 0.03), (-6, -112, 0.03)])
    face('c_trail', [(-900, -112, 0.03), (900, -112, 0.03), (900, -126, 0.03), (-900, -126, 0.03)])
    k = 0
    while k < 46:
        a, d = rr.uniform(0, 6.28), rr.uniform(95, 260)
        x, y = math.cos(a) * d * 1.1, math.sin(a) * d
        if y < -40 and (abs(x) < 70 or y < -80) and d < 190:
            k += 1
            continue
        ash_drift((x, y, 0), rr.uniform(20, 45), rr.uniform(8, 15), rr.uniform(2, 6), rr.uniform(0, 3), 3000 + k, 'c_ash2' if k % 2 else 'c_ash3')
        k += 1
    for k in range(20):
        a, d = rr.uniform(-0.2, math.pi + 0.2), rr.uniform(130, 300)
        rock('c_rock' if k % 2 else 'c_rock2', (math.cos(a) * d * 1.3, math.sin(a) * d, 2), (rr.uniform(8, 16), rr.uniform(6, 12), rr.uniform(6, 18)), 3100 + k, 11, flat=0.3)
    for k in range(14):
        a, d = rr.uniform(-0.5, math.pi + 0.5), rr.uniform(85, 170)
        x, y = math.cos(a) * d, math.sin(a) * d
        limb('c_dead', (x, y, -0.5), (x + rr.uniform(-1, 1), y + rr.uniform(-1, 1), 9), 0.8, 0.3, 5)
        for j in range(3):
            aa = rr.uniform(0, 6.28)
            limb('c_dead', (x, y, 5 + j * 1.5), (x + 3 * math.cos(aa), y + 3 * math.sin(aa), 8 + j * 1.5), 0.3, 0.05, 4)
    for ang in range(0, 360, 18):
        a = math.radians(ang + rr.uniform(-5, 5))
        cyl('c_far' if ang % 36 else 'c_far2', (1500 * math.cos(a), 1500 * math.sin(a), -5), rr.uniform(180, 260), rr.uniform(90, 200), 6, 0.0, (0, 0, rr.uniform(0, 3)))
    VX, VY = 620.0, 1650.0
    cyl('c_volc', (VX, VY, -10), 520, 420, 12, 85)
    cyl('c_lava', (VX, VY, 407), 80, 4, 12, 72)
    # steam (a game effect, drawn here as soft puffs)
    for i in range(9):
        puff(KX + 4 + i * 1.7 + rr.uniform(-1, 1), KY - 1 + rr.uniform(-1, 1), 61 + i * 4.2, 3.2 + i * 1.25, i)
    for p in POOLS[::4]:
        puff(p.x, p.y, p.h + 1.8, p.r * 0.55, 1, 0.6)
    for (fx, fy, frz) in FIGS:
        z = 3.1 if fy > -10 else 0
        if fy > -10:
            q = max(POOLS[:9], key=lambda p: -math.hypot(p.x - 10, p.y))
            a = math.radians(255)
            fx, fy, z = q.pt(a, -0.9, q.h)
        with place((fx, fy, z), rz=frz):
            boxr('c_man', -0.55, -0.05, -0.3, 0.3, 0, 2.2)
            boxr('c_man', 0.05, 0.55, -0.3, 0.3, 0, 2.2)
            boxr('c_man', -0.65, 0.65, -0.38, 0.38, 2.2, 4.0)
            boxr('c_man', -1.0, -0.68, -0.3, 0.3, 2.0, 3.9)
            boxr('c_man', 0.68, 1.0, -0.3, 0.3, 2.0, 3.9)
            box('c_man', (0, 0, 4.5), (0.8, 0.8, 1.0))



# ---------------------------------------------------------------- materials, objects, export, render
def material(name):
    m = bpy.data.materials.get(name)
    if m:
        return m
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    p = m.node_tree.nodes.get('Principled BSDF')
    c = lin(ALLPAL[name])
    p.inputs['Base Color'].default_value = (*c, 1)
    p.inputs['Roughness'].default_value = ROUGH.get(name, 0.9)
    p.inputs['Metallic'].default_value = METAL.get(name, 0.0)
    if name in EMIT:
        p.inputs['Emission Color'].default_value = (*c, 1)
        p.inputs['Emission Strength'].default_value = EMIT[name]
    if name == 'c_para':
        p.inputs['Alpha'].default_value = 0.09
    return m


def build_group(g, items, coll):
    out = bmesh.new()
    mats = sorted(items)
    for mi, mname in enumerate(mats):
        b = items[mname]
        bmesh.ops.remove_doubles(b, verts=b.verts, dist=1e-4)
        mp = {v: out.verts.new(v.co) for v in b.verts}
        for f in b.faces:
            try:
                nf = out.faces.new([mp[v] for v in f.verts])
                nf.material_index = mi
            except ValueError:
                pass
        b.free()
    xs = [v.co.x for v in out.verts]
    ys = [v.co.y for v in out.verts]
    zs = [v.co.z for v in out.verts]
    org = Vector(((min(xs) + max(xs)) / 2, (min(ys) + max(ys)) / 2, min(zs))) if g != 'ctx' else Vector()
    bmesh.ops.translate(out, verts=out.verts, vec=-org)
    name = ('salamandry_' if g != 'ctx' else 'ctx_') + g
    me = bpy.data.meshes.new(name)
    out.to_mesh(me)
    out.free()
    for mname in mats:
        me.materials.append(material(mname))
    ob = bpy.data.objects.new(name, me)
    ob.location = org
    coll.objects.link(ob)
    return ob


def marker(coll):
    me = bpy.data.meshes.new(REF + '__ref')
    b = bmesh.new()
    bmesh.ops.create_cube(b, size=1.0)
    b.to_mesh(me)
    b.free()
    ob = bpy.data.objects.new(REF + '__ref', me)
    ob.location = (0, 0, 0.5)
    ob.hide_render = True
    coll.objects.link(ob)
    return ob


def tris(objs):
    return sum(len(p.vertices) - 2 for o in objs for p in o.data.polygons)


def look_at(cam, target):
    d = Vector(target) - cam.location
    cam.rotation_euler = d.to_track_quat('-Z', 'Y').to_euler()


def setup_world():
    sc = bpy.context.scene
    w = bpy.data.worlds.new('dusk')
    sc.world = w
    w.use_nodes = True
    nt = w.node_tree
    nt.nodes.clear()
    tc = nt.nodes.new('ShaderNodeTexCoord')
    sep = nt.nodes.new('ShaderNodeSeparateXYZ')
    ramp = nt.nodes.new('ShaderNodeValToRGB')
    bg = nt.nodes.new('ShaderNodeBackground')
    out = nt.nodes.new('ShaderNodeOutputWorld')
    nt.links.new(tc.outputs['Generated'], sep.inputs[0])
    nt.links.new(sep.outputs['Z'], ramp.inputs[0])
    nt.links.new(ramp.outputs[0], bg.inputs['Color'])
    nt.links.new(bg.outputs[0], out.inputs[0])
    cr = ramp.color_ramp
    stops = [(0.0, '#C08A64'), (0.05, '#94706A'), (0.16, '#5A5068'), (0.4, '#2E2C48'), (1.0, '#16172A')]
    cr.elements[0].position, cr.elements[0].color = stops[0][0], (*lin(stops[0][1]), 1)
    cr.elements[1].position, cr.elements[1].color = stops[-1][0], (*lin(stops[-1][1]), 1)
    for pos, hx in stops[1:-1]:
        e = cr.elements.new(pos)
        e.color = (*lin(hx), 1)
    bg.inputs['Strength'].default_value = 1.1


def render_all():
    sc = bpy.context.scene
    sc.render.engine = 'CYCLES'
    sc.cycles.device = 'CPU'
    sc.cycles.samples = SAMPLES
    sc.cycles.use_denoising = True
    sc.cycles.max_bounces = 4
    sc.cycles.transparent_max_bounces = 24
    sc.render.threads_mode = 'FIXED'
    sc.render.threads = 1
    sc.render.resolution_x, sc.render.resolution_y = 1280, 800
    sc.render.resolution_percentage = int(arg('--scale', '100'))
    sc.view_settings.view_transform = 'AgX'
    sc.view_settings.look = 'AgX - Medium High Contrast'
    sc.view_settings.exposure = float(arg('--exposure', '0.65'))
    setup_world()
    for name, e, col, ang, rot in (('sun', 2.8, (1.0, 0.64, 0.44), 0.05, (60, 0, -38)), ('fill', 0.9, (0.55, 0.65, 1.0), 0.3, (45, 0, 130))):
        o = bpy.data.objects.new(name, bpy.data.lights.new(name, 'SUN'))
        o.data.energy, o.data.color, o.data.angle = e, col, ang
        o.rotation_euler = Euler([math.radians(r) for r in rot], 'XYZ')
        sc.collection.objects.link(o)
    for i, (p, wgt, col) in enumerate(LIGHTS):
        L = bpy.data.lights.new('pt%d' % i, 'POINT')
        L.energy, L.color, L.shadow_soft_size = wgt, col, 0.6
        o = bpy.data.objects.new('pt%d' % i, L)
        o.location = p
        sc.collection.objects.link(o)
    cam = bpy.data.objects.new('cam', bpy.data.cameras.new('cam'))
    sc.collection.objects.link(cam)
    sc.camera = cam
    shots = [
        ((0.0, -92.0, 5.4), (-1.5, 10.0, 21.0), 20),        # (1) player eye on the way from the road
        ((-74.0, -108.0, 72.0), (-1.0, 0.0, 9.0), 26),      # (2) 3/4 game camera from the south-west
        ((84.0, -96.0, 56.0), (2.0, 0.0, 11.0), 26),        # (3) from the south-east, over the bathhouse
        ((88.0, 104.0, 74.0), (4.0, 14.0, 12.0), 27),       # (4) from the north-east: the basalt stairway
        ((0.0, 0.0, 300.0), (0.0, 0.0, 0.0), 0),            # (5) top-down check
        ((-14.0, -26.0, 5.4), (-50.0, -5.0, 5.0), 20),      # (6) check: basking slabs and burrows
        ((10.0, -20.0, 7.0), (44.0, -28.0, 6.0), 20),       # (7) check: bathhouse
    ]
    for c in arg('--shots', '1234'):
        loc, tgt, lens = shots[int(c) - 1]
        cam.location = loc
        look_at(cam, tgt)
        cam.data.type = 'PERSP' if lens else 'ORTHO'
        if lens:
            cam.data.lens = lens
        else:
            cam.data.ortho_scale = 220.0
            cam.rotation_euler = (0, 0, 0)
        cam.data.clip_end = 4000
        sc.render.filepath = os.path.join(arg('--out', HERE), '%s_%s.png' % (VER, c))
        bpy.ops.render.render(write_still=True)
        print('RENDER', sc.render.filepath)


def main():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    terraces()
    geyser()
    cliffs()
    plaza()
    basking()
    life()
    bathhouse()
    gate()
    hyenas()
    sc = bpy.context.scene
    model = bpy.data.collections.new('rowniny_salamander')
    sc.collection.children.link(model)
    objs = []
    for g in sorted(BM):
        o = build_group(g, BM[g], model)
        objs.append(o)
        print('  %-26s %6d tris  %d mats' % (o.name, tris([o]), len(o.data.materials)))
    BM.clear()
    ref = marker(model)
    bpy.context.view_layer.update()
    vs = [(o.matrix_world @ v.co) for o in objs for v in o.data.vertices]
    print('TRIS', tris(objs), 'OBJECTS', len(objs), 'BBOX', [round(min(v[i] for v in vs), 1) for i in range(3)],
          [round(max(v[i] for v in vs), 1) for i in range(3)])
    # the plaza and the way out must stay flat and empty
    bad = {}
    for o in objs:
        for poly in o.data.polygons:
            c = o.matrix_world @ poly.center
            if c.z > 0.3 and (math.hypot(c.x, c.y + 30) < 15 or (abs(c.x) < 5.5 and -70 < c.y < -30)):
                bad[o.name] = bad.get(o.name, 0) + 1
    print('PLAZA', bad or 'clear')
    print('LIGHTS', [tuple(round(c, 1) for c in p) for p, _, _ in LIGHTS])
    for o in objs + [ref]:
        o.select_set(True)
    bpy.context.view_layer.objects.active = objs[0]
    glb = os.path.join(HERE, VER + '.glb')
    bpy.ops.export_scene.gltf(filepath=glb, use_selection=True, export_yup=True, export_apply=True,
                              export_format='GLB', export_materials='EXPORT')
    print('GLB', glb, os.path.getsize(glb))
    if RENDER:
        context_scene()
        ctxc = bpy.data.collections.new('scena')
        sc.collection.children.link(ctxc)
        build_group('ctx', BM['ctx'], ctxc)
        render_all()


main()
