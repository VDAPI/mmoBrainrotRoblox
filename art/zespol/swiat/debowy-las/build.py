"""Dębowy Las: Ostoja Dzików v01 (swiat.debowy-las): the Old Oakwood of Szepczące Łąki (meadows_oldforest, lvl 6-11), the
home of the boars and the carrion crows.

A bright, warm, sun-dappled ancient oakwood. In the middle the Grandfather Oak: ~76 high, a hollow trunk 18 thick with a
walk-through arch in its roots, a broad crown in three layers, giant shelf mushrooms stepping up to an owl hole. Round it
a horseshoe of seven mossy knolls with small cliffs (9 to 31 high), six of them with a lesser ancient oak on top, joined
into one loop by walkable giant roots, earth ridges and fallen logs. Front right the boars' wallow (mud 2 deep, fed by a
brook that falls from the 20-high knoll), front left the den under the root plate of a fallen oak. Churned furrows,
trampled bushes, tusk-scored trunks, heaps of giant acorns, ferns, bluebells, a forester's forgotten woodpile with a
chopping block and a lantern. The open glade r 15 round (0, -24) and the way (0, -44) -> (0, -66) stay flat and empty.

Units: 1 Blender unit = 1 stud. Origin = the middle of the wood at ground level; the approach from -Y. Blender Z up, the
GLB is Y up (game x, z, -y). One object per element group (dab_<group>), own material slots, object origin = bottom
centre; the 1-stud marker `world_old_oakwood_01__ref` at the origin.

    /tmp/bpyenv/bin/python build.py --ver v01 [--no-render] [--samples 24] [--shots 1234] [--res 50] [--out dir] [--dbg cams]

Renders (Cycles, 1 thread): _1 the wallow and the brook, _2 hero 3/4 from above the approach, _3 the den under the root
plate, _4 player eye on the approach. The context ground is the game's own terrain (Logic/MeadowsTerrain, sampled at the
suggested placement); haze, far trees, boars, crows and the man are render-only. Montage: python3 montage.py v01 "<tris>"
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
REF = 'world_old_oakwood_01'
PREFIX = 'dab_'

PAL = {
    # sunny forest floor
    'trawa': '#6E8C3C', 'trawa2': '#82A046', 'trawa3': '#5C7A36', 'mech': '#7C9A3A', 'mech2': '#658434',
    'sciolka': '#95733F', 'sciolka2': '#7F6038', 'sciezka': '#A3834F', 'ziemia': '#5E4630', 'ziemia2': '#6F5438',
    'bloto': '#54402C', 'bloto2': '#453424', 'woda_b': '#6A5138', 'woda': '#4C8C8C', 'piana': '#D6E8E0',
    # warm grey field stone
    'skala': '#938B79', 'skala2': '#7F7868', 'skala3': '#A69E8A',
    # oak
    'kora': '#7A6048', 'kora2': '#69523D', 'kora_z': '#54412F', 'kora_j': '#92775A', 'dziupla': '#7D5734', 'prochno': '#5A3D26',
    'ciemny': '#241A13', 'drewno_j': '#D9B988', 'korzen': '#83694E', 'korzen2': '#6F573F',
    'lisc_j': '#A9B53C', 'lisc': '#7F9E36', 'lisc_d': '#587A2E', 'zloty': '#D2A136', 'zloty2': '#A9812E',
    'paproc': '#6FA046', 'paproc2': '#588A3C', 'dzwonek': '#6673E0', 'dzwonek2': '#8A84EC', 'lodyga': '#5F8A3E',
    # acorns, mushrooms, dry leaves
    'zoladz': '#B9813A', 'zoladz2': '#9A9A3E', 'miseczka': '#6E5236', 'huba': '#B0713C', 'huba2': '#E3BC82', 'liscie': '#B07A34', 'liscie2': '#8C5E30',
    # the forester's things
    'zelazo': '#4A4A4E', 'ogien': '#FFB35C', 'kosc': '#E2DAC6',
}
EMIT = {'ogien': 5.0}
ROUGH = {'woda': 0.12, 'woda_b': 0.16, 'bloto2': 0.45, 'zelazo': 0.45, 'zoladz': 0.45, 'zoladz2': 0.45, 'ogien': 0.4}
METAL = {'zelazo': 0.5}
CTX = {'c_g1': '#6B8640', 'c_g2': '#7A9447', 'c_g3': '#8A7444', 'c_road': '#A08250', 'c_leaf': '#6F8F38', 'c_leaf2': '#5C7D34',
       'c_leaf3': '#93A03C', 'c_far': '#6F86B0', 'c_far2': '#5F769F', 'c_man': '#51618C', 'c_trunk': '#5E4A38',
       'c_boar': '#5B4334', 'c_boar2': '#3A2B24', 'c_nos': '#B08A78', 'c_kiel': '#F0E6CE', 'c_kruk': '#23232C'}
ALLPAL = dict(PAL, **CTX)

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


class scaled:
    def __init__(self, s):
        self.M = Matrix.Scale(s, 4)

    def __enter__(self):
        global XF
        self.old = XF
        XF = XF @ self.M

    def __exit__(self, *a):
        global XF
        XF = self.old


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


def hull(m, pts, M=None, cut=False):
    """Convex hull of pts; cut drops the faces looking straight down (hidden on the ground)."""
    b = bmesh.new()
    vs = [b.verts.new(Vector(p) if M is None else M @ Vector(p)) for p in pts]
    r = bmesh.ops.convex_hull(b, input=vs)
    junk = list({g for g in r['geom_interior'] + r['geom_unused'] if isinstance(g, bmesh.types.BMVert)})
    if junk:
        bmesh.ops.delete(b, geom=junk, context='VERTS')
    bmesh.ops.dissolve_limit(b, angle_limit=0.01, verts=b.verts, edges=b.edges)
    bmesh.ops.recalc_face_normals(b, faces=b.faces)
    if cut:
        bmesh.ops.delete(b, geom=[f for f in b.faces if f.normal.z < -0.96], context='FACES')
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

def poly(m, pts):
    b = bmesh.new()
    vs = [b.verts.new(XF @ Vector(p)) for p in pts]
    b.faces.new(vs)
    BMg = BM.setdefault(G, {}).setdefault(m, bmesh.new())
    mp = {v: BMg.verts.new(v.co) for v in b.verts}
    for f in b.faces:
        BMg.faces.new([mp[v] for v in f.verts])
    b.free()


def strip(m, A, B, closed=True, mats=None):
    """Quads between two point loops of equal length (A outer/upper, B inner/lower)."""
    n = len(A)
    for i in range(n if closed else n - 1):
        j = (i + 1) % n
        mm = mats(i) if mats else m
        b = bmesh.new()
        vs = [b.verts.new(XF @ Vector(p)) for p in (A[i], A[j], B[j], B[i])]
        b.faces.new(vs)
        BMg = BM.setdefault(G, {}).setdefault(mm, bmesh.new())
        mp = {v: BMg.verts.new(v.co) for v in b.verts}
        BMg.faces.new([mp[v] for v in vs])
        b.free()





def face(m, pts, out):
    """One polygon turned so that its normal points along `out` (local)."""
    v = [Vector(p) for p in pts]
    nrm = Vector((0, 0, 0))
    for i in range(len(v)):
        a, b_ = v[i], v[(i + 1) % len(v)]
        nrm += a.cross(b_)
    poly(m, pts if nrm.dot(Vector(out)) >= 0 else list(reversed(pts)))

# ---------------------------------------------------------------- layout
CY = 1.0                                    # the outline's middle (0, CY)
PLAZA = (0.0, -24.0, 15.0)
GATE, DOOR = (0.0, -44.0), (0.0, -66.0)
OAK = (-2.0, 21.0)                          # the Grandfather Oak
WALLOW = (33.0, -9.0, 13.5, 11.5)           # x, y, half axes
DEN = (-34.0, -11.0, -0.35)                 # the root plate's foot and the way it faces (from +X)
# knolls: x, y, r, height; an oak on the first six
KN = [(-47, -37, 9.5, 9.0), (-51, 9, 10.0, 17.0), (-33, 46, 10.0, 25.0), (7, 53, 9.5, 31.0), (43, 39, 10.5, 20.0), (52, -40, 9.5, 11.0),
      (57, 5, 5.5, 11.0)]
# walkable ways up: kind, half width, points (x, y, z of the walking surface); 'earth' shapes the ground, 'root' and
# 'log' are laid over it
WAYS = [('root', 2.6, [(-17, -47, 0.3), (-26, -45, 4.0), (-33, -42, 7.2), (-41, -38, 9.4)]),
        ('earth', 3.4, [(-49, -29, 9.0), (-54, -14, 13.0), (-53, 2, 17.0)]),
        ('root', 2.7, [(-49, 15, 17.4), (-46, 24, 20.8), (-41, 33, 23.6), (-35, 41, 25.4)]),
        ('root', 2.7, [(-26, 47, 25.4), (-17, 51, 28.6), (-8, 53, 30.6), (2, 53, 31.4)]),
        ('root', 2.7, [(13, 52, 31.4), (22, 49, 28.0), (30, 45, 23.6), (38, 41, 20.4)]),
        ('earth', 3.4, [(49, 32, 20.0), (56, 20, 15.0), (57, 7, 11.0)]),
        ('log', 2.4, [(57, 2, 11.5), (54.5, -32, 11.5)]),
        ('log', 2.3, [(46, -41, 11.3), (20, -47, 0.4)])]
BROOK = [(41, 30, 1.0), (39.5, 20, 0.3), (37, 17.5, 0.1), (36.8, 14.5, -0.2), (35, 11, -0.5), (34.6, 7, -0.8), (33.6, 3, -0.93)]
OUT = [(44, -13, -0.9), (54, -14, -1.3), (66, -13, -1.7)]


def smooth(t):
    t = max(0.0, min(1.0, t))
    return t * t * (3 - 2 * t)


def seg_d(px, py, a, b_):
    ax, ay, bx, by = a[0], a[1], b_[0], b_[1]
    L2 = (bx - ax) ** 2 + (by - ay) ** 2
    t = max(0.0, min(1.0, ((px - ax) * (bx - ax) + (py - ay) * (by - ay)) / L2))
    return math.hypot(px - ax - t * (bx - ax), py - ay - t * (by - ay)), t


def path_d(x, y, P):
    """Distance to a path and its height there."""
    best = (1e9, 0.0)
    for a, b_ in zip(P, P[1:]):
        d, t = seg_d(x, y, a, b_)
        if d < best[0]:
            best = (d, a[2] + (b_[2] - a[2]) * t)
    return best


def ways_d(x, y, kinds=('root', 'earth', 'log')):
    return min(path_d(x, y, P)[0] - hw for k, hw, P in WAYS if k in kinds)


def edge_r(a):
    c, s = abs(math.cos(a)), abs(math.sin(a))
    return (c ** 2.7 + s ** 2.7) ** (-1 / 2.7) * (66.0 + 1.8 * math.sin(3 * a + 0.4) + 1.3 * math.sin(7 * a))


def edge_k(x, y):
    return math.hypot(x, y - CY) / edge_r(math.atan2(y - CY, x))


def way_free(x, y, pad=0.0):
    return math.hypot(x - PLAZA[0], y - PLAZA[1]) < PLAZA[2] + pad or (abs(x) < 6 + pad and y < -30)


def wallow_e(x, y):
    a = math.atan2((y - WALLOW[1]) / WALLOW[3], (x - WALLOW[0]) / WALLOW[2])
    k = 1 + 0.09 * math.sin(3 * a + 1) + 0.05 * math.sin(5 * a)
    return math.hypot((x - WALLOW[0]) / WALLOW[2], (y - WALLOW[1]) / WALLOW[3]) / k


def ground_z(x, y):
    n = math.sin(x * 0.21 + 1.3) * math.cos(y * 0.19) + 0.5 * math.sin(x * 0.5 + y * 0.37)
    z = 0.0
    if not way_free(x, y, 2.5):
        z = 0.45 * n + 0.45
        z *= smooth((math.hypot(x - PLAZA[0], y - PLAZA[1]) - PLAZA[2] - 2) / 9) if y > -44 else smooth((abs(x) - 8) / 8)
        # the arch through the Grandfather Oak and the glade behind it
        z *= smooth((seg_d(x, y, (OAK[0], -4), (OAK[0], 38))[0] - 5) / 6)
    for kx, ky, r, h in KN:
        q = math.hypot(x - kx, y - ky)
        if q < r + 7:
            z = max(z, h + 0.35 * n * (q < r) - (h + 0.4) * smooth((q - r) / 5.0))
    for k, hw, P in WAYS:
        if k == 'earth':
            d, h = path_d(x, y, P)
            if d < hw + 6 and h > z:
                z += (h - z) * (1 - smooth((d - hw) / 5.0))
    for P in (BROOK[1:], OUT):               # banks a little over the water
        d, h = path_d(x, y, P)
        if d < 8 and z < h + 0.55:
            z += (h + 0.55 - z) * (1 - smooth((d - 5) / 3))
    e = wallow_e(x, y)
    if e < 1.35:
        z += (-2.1 - z) * (1 - smooth((e - 0.62) / 0.5))
    for P, w in ((BROOK, 2.2), (OUT, 2.4)):
        d, h = path_d(x, y, P)
        if d < w + 2.8 and z < 9:
            z += min(0, h - 1.3 - z) * (1 - smooth((d - w) / 2.8))
    d = math.hypot(x - 40.2, y - 21.6)      # the pool under the fall
    if d < 7 and z < 9:
        z += min(0, -0.9 - z) * (1 - smooth((d - 3.2) / 2.8))
    return z


# ---------------------------------------------------------------- the ground
def ground():
    global G
    st = 3.35
    N = 23
    rr = random.Random(3)
    V = {}
    for i in range(-N, N + 1):
        for j in range(-N, N + 1):
            x, y = i * st, j * st + CY
            k = edge_k(x, y) if (i or j) else 0
            if k < 0.93:
                x, y = x + rr.uniform(-0.55, 0.55), y + rr.uniform(-0.55, 0.55)
            V[i, j] = (x, y, k)

    def snap(p):
        x, y, k = p
        if k > 1:
            x, y = x / k, CY + (y - CY) / k
        return (x, y, ground_z(x, y))

    def mat(q):
        x, y, z = (sum(p[a] for p in q) / 3 for a in range(3))
        sl = max(p[2] for p in q) - min(p[2] for p in q)
        e = wallow_e(x, y)
        if e < 1.0:
            return 'bloto2' if e < 0.72 or rr.random() < 0.3 else 'bloto'
        if e < 1.28:
            return rr.choice(('bloto', 'ziemia', 'ziemia2'))
        if min(path_d(x, y, BROOK)[0], path_d(x, y, OUT)[0]) < 2.4 and z < 8:
            return 'ziemia'
        if math.hypot(x - DEN[0], y - DEN[1]) < 9:
            return rr.choice(('ziemia', 'ziemia2'))
        if ways_d(x, y, ('earth',)) < -0.9 and z > 8.5:
            return 'sciezka'
        way = abs(x) < 4.2 + 1.2 * math.sin(y * 0.4) and y < -36 or abs(x - OAK[0]) < 4.0 and 0 < y < 40
        if way:
            return 'sciezka' if rr.random() < 0.85 else 'sciolka'
        if sl > 4.0:
            return 'ziemia2' if rr.random() < 0.6 else 'ziemia'
        nn = math.sin(x * 0.13 + 2) * math.cos(y * 0.12 + 1) + 0.6 * math.sin(x * 0.29 - y * 0.23) + rr.uniform(-0.3, 0.3)
        if math.hypot(x - PLAZA[0], y - PLAZA[1]) < 13:
            nn -= 0.45                      # the glade worn by hooves
        return 'trawa2' if nn > 0.55 else ('trawa' if nn > -0.1 else ('trawa3' if nn > -0.55 else ('sciolka' if nn > -1.0 else 'sciolka2')))
    for i in range(-N, N):
        for j in range(-N, N):
            c = [V[i, j], V[i + 1, j], V[i + 1, j + 1], V[i, j + 1]]
            if sum(p[2] > 1 for p in c) > 3:
                continue
            q = [snap(p) for p in c]
            G = 'grunt_p' if j < 0 else 'grunt_t'
            tr = ((0, 1, 2), (0, 2, 3)) if abs(q[0][2] - q[2][2]) < abs(q[1][2] - q[3][2]) else ((0, 1, 3), (1, 2, 3))
            for t in tr:
                p3 = [q[a] for a in t]
                ar = abs((p3[1][0] - p3[0][0]) * (p3[2][1] - p3[0][1]) - (p3[2][0] - p3[0][0]) * (p3[1][1] - p3[0][1]))
                if ar > 0.02:
                    face(mat(p3), p3, (0, 0, 1))
    G = 'grunt_t'                           # a skirt going down into the terrain
    n = 72
    for i in range(n):
        a0, a1 = math.tau * i / n, math.tau * (i + 1) / n
        P = [(edge_r(a) * math.cos(a), CY + edge_r(a) * math.sin(a)) for a in (a0, a1)]
        z = [ground_z(*p) + 0.05 for p in P]
        face('ziemia', [(*P[0], z[0]), (*P[1], z[1]), (*P[1], -5), (*P[0], -5)], (math.cos(a0), math.sin(a0), 0))


# ---------------------------------------------------------------- the knolls' cliffs
def block(x, y, zt, zb, L, W, rz, seed, moss=True):
    """A weathered cliff block: an uneven six-sided pillar, its shoulder broken off, a moss cap on the tilted top."""
    rr = random.Random(seed)
    prof = [(-1, -0.5), (-0.35, -1), (0.55, -0.92), (1, -0.1), (0.5, 0.95), (-0.7, 0.85)]
    P = [(px * L / 2 * rr.uniform(0.86, 1.12), py * W / 2 * rr.uniform(0.86, 1.12)) for px, py in prof]
    tx, ty = rr.uniform(-0.09, 0.09), rr.uniform(-0.02, 0.10)
    H = zt - zb
    with place((x, y, zt), rz=rz):
        T = [rr.uniform(0.66, 0.98) for _ in P]
        S = [-min(6.0, H * rr.uniform(0.08, 0.5)) for _ in P]
        hull(('skala', 'skala2', 'skala3', 'skala')[seed % 4], [(px * 1.16, py * 1.16, -H) for px, py in P] + [(px * 1.04, py * 1.04, sz) for (px, py), sz in zip(P, S)] +
             [(px * t, py * t, tx * px + ty * py) for (px, py), t in zip(P, T)], cut=True)
        if moss:
            hull(('mech', 'mech2', 'trawa2')[seed % 3], [(px * t * 1.03, py * t * 1.03, tx * px + ty * py - 0.4) for (px, py), t in zip(P, T)] + [(px * t * 0.8, py * t * 0.8, tx * px + ty * py + 0.34) for (px, py), t in zip(P, T)], cut=True)


def cliffs():
    global G
    rr = random.Random(17)
    n = 0
    for ki, (kx, ky, r, h) in enumerate(KN):
        G = ('klify_l', 'klify_l', 'klify_t', 'klify_t', 'klify_p', 'klify_p', 'klify_p')[ki]
        tiers = [(1.0, 0.6)] if h < 9.5 else [(1.0, 0.4), (0.52, 4.6)] if h < 18 else [(1.0, 0.2), (0.68, 3.9), (0.34, 6.8)]
        for ti, (f, off) in enumerate(tiers):
            R = r + off
            cnt = max(5, int(math.tau * R / 8.4))
            a0 = rr.uniform(0, 1)
            for k in range(cnt):
                a = a0 + math.tau * (k + rr.uniform(-0.2, 0.2)) / cnt
                q = R + rr.uniform(-0.7, 0.8)
                x, y = kx + q * math.cos(a), ky + q * math.sin(a)
                n += 1
                zt = h * f + (rr.uniform(-0.3, 0.7) if ti == 0 else rr.uniform(-1.6, 1.4))
                wd = ways_d(x, y)
                near = min((path_d(x, y, P) for _, _, P in WAYS), key=lambda t: t[0])
                if wd < 2.6 and zt > near[1] - 2.2:            # never higher than the way it carries
                    zt = near[1] - 2.6
                if ti == 0 and h > 18 and rr.random() < 0.3 and wd > 5:
                    zt += rr.uniform(1.5, 3.2)                 # a few crests over the top
                zb = min(ground_z(x + math.cos(a) * 3.5, y + math.sin(a) * 3.5), ground_z(x, y)) - 0.8
                if zt - zb < 1.8 or edge_k(x, y) > 0.985 or rr.random() < 0.1 * ti:
                    continue
                if path_d(x, y, BROOK)[0] < 4.2 or way_free(x, y, 4) or wallow_e(x, y) < 1.25:
                    continue
                block(x, y, zt, max(zb, zt - 17), rr.uniform(8.2, 11), rr.uniform(5.4, 7.2), a + math.pi / 2 + rr.uniform(-0.2, 0.2), 200 + n, ti == 0 or n % 2 == 0)
    for k, (x, y, zt, a) in enumerate(((-58.5, -21, 9.2, 1.9), (-59.5, -9, 13.2, 1.7), (-47.5, -16.5, 10.4, 1.6), (-46.8, -6.5, 13.0, 1.5), (60.5, 17, 11.5, 1.6), (59.5, 26, 15.0, 2.0),
                                       (50.5, 17.5, 11.0, 1.4), (48.5, 25.5, 14.6, 1.7))):
        G = 'klify_l' if x < 0 else 'klify_p'       # rock under the two earth ridges
        block(x, y, zt, -1, 10.5, 5.5, a, 360 + k, k % 2 == 0)
    G = 'klify_p'                           # the fall's niche: two dark cheeks and a lip on the 20-high knoll
    for sx, zt in ((-1, 20.4), (1, 19.6)):
        block(41.2 + sx * 4.4, 28.6, zt, -1, 6.0, 6.5, 1.5 * sx, 340 + sx, True)
    block(41.5, 31.0, 17.8, -1, 5.0, 4.0, 0.0, 345, False)
    G = 'glazy'
    for i, (x, y, r) in enumerate(((-19, 3, 2.3), (-21.5, 6.5, 1.5), (20, 33, 2.8), (23, 36, 1.8), (45, 15, 2.0), (31, 17, 1.7), (40.6, 19.5, 1.3), (-30, 25, 2.6), (-15, 41, 1.9),
                                   (-24, -61, 1.6), (-28, -57, 2.2), (-31.5, -55, 1.4), (-59, -16, 1.8), (62, -20, 1.6), (47, 5.5, 1.9), (10, -61.5, 1.0), (-9, -58, 1.1))):
        z = ground_z(x, y)
        rock(('skala', 'skala3', 'skala2')[i % 3], (x, y, z + r * 0.25), (r, r * 0.9, r * 0.8), 460 + i, 12)
        if r > 1.7:
            rock('mech2' if i % 2 else 'mech', (x, y, z + r * 0.72), (r * 0.72, r * 0.64, r * 0.36), 480 + i, 9)


# ---------------------------------------------------------------- wood
def tube(path, radii, n, seed, mats=('kora', 'kora2', 'kora_z'), ridge=0.09, squash=0.0, caps=None):
    """A ribbed trunk: rings of 2n points, every other one pulled in; squash flattens the top (a walkable root)."""
    rr = random.Random(seed)
    P = [Vector(p) for p in path]
    pr = [(1 + rr.uniform(-ridge, ridge)) * (1.0 if k % 2 else 1 - ridge * 1.7) for k in range(2 * n)]
    ring = []
    side = None
    for i, p in enumerate(P):
        d = (P[min(i + 1, len(P) - 1)] - P[max(i - 1, 0)]).normalized()
        if side is None:
            side = Vector((0, 0, 1)).cross(d).normalized() if abs(d.z) < 0.9 else d.orthogonal().normalized()
        side = (side - d * side.dot(d)).normalized()
        up = d.cross(side)
        out = []
        for k in range(2 * n):
            a = math.tau * k / (2 * n) + (0.0 if squash else 0.05 * i)
            r = radii[i] * pr[k] * (1 + rr.uniform(-0.03, 0.03))
            q = p + side * r * math.cos(a) + up * r * math.sin(a)
            if squash and q.z > p.z + radii[i] * squash:
                q.z = p.z + radii[i] * squash
            out.append(q)
        ring.append(out)
    for i in range(len(P) - 1):
        for k in range(2 * n):
            j = (k + 1) % (2 * n)
            c = (P[i] + P[i + 1]) / 2
            q = [ring[i][k], ring[i][j], ring[i + 1][j], ring[i + 1][k]]
            m = mats[2] if k % 2 == 0 and rr.random() < 0.55 else mats[rr.randrange(2)]
            face(m, q, sum(q, Vector()) / 4 - c)
    if caps:
        for i, s in ((0, -1), (-1, 1)):
            d = (P[1] - P[0]) if i == 0 else (P[-1] - P[-2])
            face(caps, ring[i], d * s)
    return ring


def root(pts, r0, r1, m='korzen', n=5):
    k = len(pts) - 1
    for i in range(k):
        a, b_ = r0 + (r1 - r0) * i / k, r0 + (r1 - r0) * (i + 1) / k
        limb(m, pts[i], pts[i + 1], a, b_, n)


def lobe(c, r, h, seed, n=9, tone=('lisc_j', 'lisc', 'lisc_d')):
    """One leafy cushion of an oak's crown: a scalloped dome, sunlit on top, dark under."""
    rr = random.Random(seed)
    c = Vector(c)
    a0 = rr.uniform(0, 6)
    R = []
    for i, (q, z) in enumerate(((0.62, -0.42), (1.0, -0.12), (0.90, 0.34), (0.52, 0.72))):
        ring = []
        for k in range(n):
            a = a0 + math.tau * (k + 0.5 * (i % 2)) / n
            j = rr.uniform(0.86, 1.10) * (1.0 if (k + i) % 2 or i == 3 else 0.90)
            ring.append(c + Vector((r * q * j * math.cos(a), r * q * j * math.sin(a), h * (z + rr.uniform(-0.09, 0.09)))))
        R.append(ring)
    top, bot = c + Vector((rr.uniform(-0.15, 0.15) * r, rr.uniform(-0.15, 0.15) * r, h * 0.92)), c + Vector((0, 0, -h * 0.40))
    for i in range(3):
        for k in range(n):
            j = (k + 1) % n
            A, B = R[i], R[i + 1]
            tri = ((A[k], A[j], B[k]), (A[j], B[j], B[k])) if i % 2 == 0 else ((A[k], A[j], B[j]), (A[k], B[j], B[k]))
            for t in tri:
                m = tone[2] if i == 0 else (tone[1] if i == 1 else (tone[0] if rr.random() < 0.72 else tone[1]))
                if i == 1 and rr.random() < 0.18:
                    m = tone[2]
                face(m, t, sum(t, Vector()) / 3 - c)
    for k in range(n):
        j = (k + 1) % n
        face(tone[0], (R[3][k], R[3][j], top), (0, 0, 1))
        face(tone[2], (R[0][k], R[0][j], bot), (0, 0, -1))


TONES = [('lisc_j', 'lisc', 'lisc_d'), ('lisc', 'lisc', 'lisc_d'), ('lisc_j', 'lisc_j', 'lisc'), ('zloty', 'lisc_j', 'lisc')]


def scores(x, y, r, z, a0, seed, n=3, L=2.6):
    """Tusk marks: pairs of short curved upward gouges of pale wood low on a trunk."""
    rr = random.Random(seed)
    for k in range(n):
        ak = a0 + (k - (n - 1) / 2) * 0.62 + rr.uniform(-0.1, 0.1)
        zz = z + rr.uniform(-0.5, 0.5)
        for s in (-1, 1):
            pts = []
            for t in (0.0, 0.5, 1.0):
                a = ak + s * (0.24 + 0.22 * t * t) / max(1, r)
                w = (0.05, 0.17, 0.03)[int(t * 2)]
                for da in (-w, w):
                    for dr in (-0.25 * r, 0.05):
                        pts.append((x + (r + dr) * math.cos(a + da / r), y + (r + dr) * math.sin(a + da / r), zz + L * (t - 0.5)))
            hull('drewno_j', pts)


def oak(x, y, z, h, seed, tone, bend=(0, 0), score=None):
    """A lesser ancient oak: a stout bent trunk on a root flare, gnarled boughs, seven leafy cushions."""
    rr = random.Random(seed)
    r = h * 0.066
    P = [Vector((x, y, z - 1.2)), Vector((x + bend[0] * 0.1, y + bend[1] * 0.1, z + h * 0.10)), Vector((x + bend[0] * 0.55, y + bend[1] * 0.55, z + h * 0.28)),
         Vector((x + bend[0], y + bend[1], z + h * 0.47))]
    tube(P, [r * 1.75, r * 1.12, r * 0.92, r * 0.98], 4, seed)
    for k in range(5):
        a = seed + math.tau * k / 5 + rr.uniform(-0.25, 0.25)
        L = r * rr.uniform(2.3, 3.4)
        gx, gy = x + math.cos(a) * L, y + math.sin(a) * L
        limb('korzen2' if k % 2 else 'korzen', (x + math.cos(a) * r * 0.6, y + math.sin(a) * r * 0.6, z + h * 0.075), (gx, gy, max(ground_z(gx, gy), z - 3) - 0.5), r * 0.62, r * 0.2, 5)
    top = P[-1]
    n = 6
    for k in range(n):
        a = seed * 1.3 + math.tau * k / n + rr.uniform(-0.2, 0.2)
        R = h * (0.27 if k % 2 else 0.20)
        e = top + Vector((math.cos(a) * R, math.sin(a) * R, h * ((0.09 if k % 2 else 0.22) + rr.uniform(-0.02, 0.03))))
        if k % 2 or k == 0:
            m = top + (e - top) * 0.55 + Vector((0, 0, -h * 0.02))
            root([top - Vector((0, 0, r * 0.8)), m, e], r * 0.52, r * 0.2, 'kora2', 5)
        lobe(e + Vector((0, 0, h * 0.03)), h * rr.uniform(0.18, 0.21), h * 0.165, seed * 7 + k, 8, TONES[(tone + (k == 3)) % 4])
    lobe(top + Vector((bend[0] * 0.2, bend[1] * 0.2, h * 0.34)), h * 0.20, h * 0.18, seed * 7 + 9, 8, TONES[tone])
    if score is not None:
        scores(x + bend[0] * 0.1, y + bend[1] * 0.1, r * 1.12, z + h * 0.09 + 0.4, score, seed, 3, 2.4)


def knoll_oaks():
    global G
    for i, (x, y, z, h, seed, tone, bend, score) in enumerate((
            (-51.5, -40.5, 9, 35, 11, 0, (-1.5, -2.0), -0.3), (-56, 11, 17, 36, 12, 1, (-3.0, 1.0), -0.6), (-36, 51, 25, 35, 13, 3, (-2, 3), None),
            (8, 58.5, 31, 34, 14, 0, (2, 2), None), (48.5, 44, 20, 38, 15, 2, (3, 2.5), -2.2), (55, -43.5, 11, 33, 16, 3, (2.5, -2.5), 2.6))):
        G = 'deby_l' if i < 3 else 'deby_p'
        oak(x, y, z, h, seed, tone, bend, score)


# ---------------------------------------------------------------- the Grandfather Oak
def gf_r(a, z, col):
    """Radius of the great trunk by angle and height; col indexes its bark ribs."""
    base = [(-1.5, 17.0), (0, 15.6), (2.5, 13.4), (5, 11.9), (8, 10.7), (13, 9.7), (20, 9.0), (28, 8.6), (34, 9.2), (39, 10.4)]
    for (z0, r0), (z1, r1) in zip(base, base[1:]):
        if z <= z1:
            b = r0 + (r1 - r0) * max(0.0, (z - z0) / (z1 - z0))
            break
    else:
        b = base[-1][1]
    low = 1 - smooth(z / 15)
    return b * (0.90 if col % 2 else 1.04) * (1 + 0.10 * low * math.cos(5 * a + 0.6) + 0.035 * math.sin(3 * a + z * 0.12))


ARCH_H = 13.5


def arch_w(z):
    return 7.0 * math.sqrt(max(0.0, 1 - max(0.0, z / ARCH_H) ** 2.4))


def grandfather():
    global G
    G = 'dziadek'
    rr = random.Random(41)
    ox, oy = OAK
    NH = 13                                 # ribs a half
    lv = [-1.5, 1.2, 4.0, 7.0, 9.8, 11.8, 13.0, ARCH_H]
    bark = ('kora', 'kora2', 'kora_j', 'kora_z')

    def bk(c, hi=False):
        return 'kora_z' if c % 2 and rr.random() < 0.6 else bark[rr.randrange(3)]
    rings = []
    for z in lv:                            # the two halves either side of the arch
        w = arch_w(z)
        halves = []
        for s in (1, -1):
            pts = []
            r0 = gf_r(math.pi / 2, z, 0)
            dl = math.asin(min(0.9, w / r0))
            for k in range(NH):
                a = -math.pi / 2 + dl + (math.pi - 2 * dl) * k / (NH - 1)
                col = k if s > 0 else 2 * (NH - 1) - k
                aa = a if s > 0 else math.pi - a
                r = gf_r(aa, z, col)
                x, y = r * math.cos(aa), r * math.sin(aa)
                if k in (0, NH - 1):
                    x = s * w
                pts.append(Vector((ox + x, oy + y, z)))
            halves.append(pts)
        rings.append(halves)
    for i in range(len(lv) - 1):
        for h, s in ((0, 1), (1, -1)):
            A, B = rings[i][h], rings[i + 1][h]
            for k in range(NH - 1):
                q = (A[k], A[k + 1], B[k + 1], B[k])
                c = sum(q, Vector()) / 4
                face(bk(k), q, (c.x - ox, c.y - oy, 0.3))
            # the wall of the walk-through hollow
            m = 4
            for k in range(m):
                q = [A[0].lerp(A[-1], k / m), A[0].lerp(A[-1], (k + 1) / m), B[0].lerp(B[-1], (k + 1) / m), B[0].lerp(B[-1], k / m)]
                face('dziupla' if (k + i) % 3 else 'prochno', q, (-s, 0, -0.6))
    N = 2 * (NH - 1)
    zs = [ARCH_H, 17, 22, 27.5, 33, 38]
    full = [[rings[-1][0][k] for k in range(NH)] + [rings[-1][1][k] for k in range(NH - 2, 0, -1)]]
    for z in zs[1:]:
        tw = 0.10 * (z - ARCH_H) / 24
        out = []
        for k in range(N):
            a = -math.pi / 2 + math.tau * k / N
            r = gf_r(a, z, k)
            out.append(Vector((ox + r * math.cos(a + tw), oy + r * math.sin(a + tw), z)))
        full.append(out)
    for i in range(len(zs) - 1):
        for k in range(N):
            j = (k + 1) % N
            q = (full[i][k], full[i][j], full[i + 1][j], full[i + 1][k])
            c = sum(q, Vector()) / 4
            face(bk(k), q, (c.x - ox, c.y - oy, 0))
    face('mech2', full[-1], (0, 0, 1))
    # the arch's lips: two great roots crossing over the way, front and back
    for f in (-1, 1):
        for s in (-1, 1):
            P = []
            for z in (-1.0, 4.5, 9.0, 12.6, 16.5):
                w = arch_w(z) + 1.1 if z < 13 else 1.6
                rf = gf_r(math.pi / 2, max(0, z), 0)
                P.append((ox + s * (w + (2.6 if z < 0 else 0)), oy + f * (rf * math.sqrt(max(0.0, 1 - (w / rf) ** 2)) + (1.6 if z < 0 else 0.3 if z < 14 else -1.6)), z))
            tube(P, [2.3, 1.7, 1.5, 1.3, 0.8], 3, 60 + s + 2 * f, ('korzen', 'kora', 'korzen2'))
    G = 'korzenie'
    # great roots snaking out over the ground: angle, reach
    for i, (a, L, r) in enumerate(((0.05, 27, 2.6), (-0.52, 25, 2.5), (-0.80, 22, 1.7), (0.62, 25, 2.2), (0.95, 21, 1.6), (2.2, 22, 1.8), (2.62, 27, 2.4), (3.2, 26, 2.6), (3.62, 25, 2.5),
                                   (3.96, 22, 1.8))):
        bnd = 0.16 * (1 if i % 2 else -1)
        P = []
        for t, zz in ((0.46, 6.6), (0.56, 3.6), (0.72, 1.9), (0.86, 1.2), (1.0, -0.7)):
            aa = a + bnd * math.sin(t * 5)
            x, y = ox + L * t * math.cos(aa), oy + L * t * math.sin(aa)
            P.append((x, y, zz + min(3, ground_z(x, y)) * (t > 0.6)))
        tube(P, [r * 1.25, r * 1.05, r * 0.8, r * 0.55, r * 0.2], 3, 80 + i, ('korzen', 'kora', 'korzen2'))
        if i % 2 == 0:
            q = Vector(P[2])
            a2 = a + (0.7 if i % 4 else -0.7)
            limb('korzen2', q, q + Vector((math.cos(a2) * 7, math.sin(a2) * 7, -2.4)), r * 0.42, 0.12, 5)
    G = 'dziadek'
    # the owl hole high on the front, a heavy brow of bark over it, a broken bough beside
    a, z = -1.95, 25.6
    r_ = gf_r(a, z, 0)
    c = Vector((ox + (r_ - 0.1) * math.cos(a), oy + (r_ - 0.1) * math.sin(a), z))
    u, o, up = Vector((-math.sin(a), math.cos(a), 0)), Vector((math.cos(a), math.sin(a), 0)), Vector((0, 0, 1))
    hull('ciemny', [c + u * px + up * pz + o * d for px, pz in ((-1.5, 1.7), (0.4, 2.2), (1.9, 1.3), (2.2, -0.5), (1.2, -1.9), (-1.1, -2.0), (-2.2, -0.4)) for d in (-1.5, 0.42)])
    tube([c + u * px + up * pz + o * d for px, pz, d in ((-4.0, -0.8, -0.7), (-2.5, 1.7, 0.4), (0.2, 3.0, 0.9), (2.5, 2.1, 0.5), (4.0, 0.2, -0.7))], [0.5, 1.0, 1.35, 1.1, 0.5], 3, 90, ('kora_j', 'kora', 'kora2'))
    q = c - u * 5.5 + up * 2.0 - o * 1.2
    limb('kora2', q, q + o * 4.6 - u * 1.8 + up * 2.0, 1.25, 0.75, 7)
    limb('drewno_j', q + o * 4.5 - u * 1.75 + up * 1.95, q + o * 5.3 - u * 2.2 + up * 2.5, 0.68, 0.2, 5)
    # boughs
    G = 'konary'
    B = []
    for i, (a, L, z1, r) in enumerate(((-0.25, 27, 46, 3.4), (-1.15, 21, 47, 3.0), (-2.05, 21, 45, 3.0), (-2.95, 27, 47, 3.4), (2.45, 22, 48, 2.8), (1.55, 19, 46, 2.8), (0.75, 23, 48, 3.0), (-1.7, 6, 60, 4.0))):
        ca, sa = math.cos(a), math.sin(a)
        L2 = L * (1.12 if abs(ca) > 0.8 else 1.0)
        P = [(ox + ca * 3.5, oy + sa * 3.5, 33), (ox + ca * L2 * 0.42, oy + sa * L2 * 0.42, 38.5 if i < 7 else 45), (ox + math.cos(a + 0.1) * L2 * 0.72, oy + math.sin(a + 0.1) * L2 * 0.72, z1 - 4), (ox + ca * L2, oy + sa * L2, z1)]
        tube(P, [r * 1.35, r, r * 0.72, r * 0.35], 3, 120 + i, ('kora', 'kora2', 'kora_z'))
        B.append((ca * L2, sa * L2, z1, a))
        if i < 7:
            q = Vector(P[2])
            root([q, q + Vector((math.cos(a - 0.7) * 7, math.sin(a - 0.7) * 7, 7.5))], r * 0.5, r * 0.18, 'kora2', 5)
    # the crown: a skirt of wide cushions, a second storey, the top
    G = 'korona'
    n = 0
    for (cnt, R, z, r, h, a0, sq) in ((10, 26, 47.5, 10.4, 8.8, 0.1, 0.80), (8, 17.5, 57.5, 9.8, 8.4, 0.4, 0.85), (4, 8.0, 66.0, 9.0, 8.0, 0.9, 1.0)):
        for k in range(cnt):
            a = a0 + math.tau * k / cnt + rr.uniform(-0.12, 0.12)
            n += 1
            q = R * rr.uniform(0.92, 1.10)
            t = (0, 1, 0, 2, 0, 3)[n % 6] if z < 65 else 2
            lobe((ox + q * 1.12 * math.cos(a), oy + q * sq * math.sin(a), z + rr.uniform(-2.0, 2.0)), r * rr.uniform(0.9, 1.1), h, 700 + n, 10, TONES[t])
    for k in range(3):                      # the dark inside
        a = 0.5 + k * 2.1
        lobe((ox + 9 * math.cos(a), oy + 9 * math.sin(a), 50), 10, 6, 740 + k, 8, ('lisc_d', 'lisc_d', 'lisc_d'))
    # shelf mushrooms stepping up the right flank from a root to the owl hole
    G = 'huby'
    for k in range(9):
        a, z = -0.12 - 0.205 * k + 0.05 * (-1) ** k, 7.0 + 1.95 * k + rr.uniform(-0.25, 0.25)
        shelf(ox, oy, gf_r(a, z, 0) - 0.6, a, z, (3.1, 2.4, 2.8, 2.2)[k % 4], 300 + k)
    for a, z, s in ((-2.5, 9, 1.4), (-2.62, 11.2, 1.0), (-2.42, 12.8, 0.8), (3.0, 14, 1.3), (2.9, 16.2, 1.0)):
        shelf(ox, oy, gf_r(a, z, 0) - 0.4, a, z, s, 330 + int(z))
    # moss climbing the shady foot
    G = 'dziadek'
    for k, (a, z, w, h) in enumerate(((-2.3, 1.5, 3.2, 4.5), (-0.55, 1.2, 3.0, 3.6), (0.3, 2.0, 3.4, 5.2), (2.9, 2.2, 3.5, 5.5), (1.0, 1.5, 3.0, 4.5), (-2.75, 1.0, 2.6, 3.0))):
        pts = []
        for da, dz in ((-1, 0), (1, 0), (-0.75, 0.6), (0.8, 0.5), (0.1, 1.0)):
            for d in (-0.6, 0.45):
                rrz = gf_r(a, z + dz * h, 0)
                aa = a + da * w / rrz / 1.6
                pts.append((ox + (rrz + d) * math.cos(aa), oy + (rrz + d) * math.sin(aa), z - 1.5 + dz * h))
        hull('mech' if k % 2 else 'mech2', pts)


def shelf(cx, cy, r, a, z, s, seed):
    """A bracket fungus on a trunk's side (big ones carry a player)."""
    rr = random.Random(seed)
    u, o = Vector((-math.sin(a), math.cos(a), 0)), Vector((math.cos(a), math.sin(a), 0))
    c = Vector((cx, cy, z)) + o * r
    P = [(math.cos(t) * s * rr.uniform(0.92, 1.08), max(-0.35, math.sin(t)) * s * 1.05) for t in [math.pi * k / 6 for k in range(7)]]
    hull('huba', [c + u * p + o * q + Vector((0, 0, 0)) for p, q in P] + [c + u * p * 0.82 + o * q * 0.8 + Vector((0, 0, 0.42 * s ** 0.5)) for p, q in P] + [c + o * 0.2 * s + Vector((0, 0, -0.75 * s))])
    hull('huba2', [c + u * p * 1.03 + o * q * 1.03 + Vector((0, 0, dz)) for p, q in P for dz in (-0.07, 0.1)])


# ---------------------------------------------------------------- the ways: roots and logs
def ways():
    global G
    rr = random.Random(5)
    for i, (kind, hw, P) in enumerate(WAYS):
        if kind == 'root':
            G = 'mosty'
            r = hw * 1.12
            # denser path with a gentle sideways swing, the walking top at the given height
            Q = []
            for a, b_ in zip(P, P[1:]):
                for t in (0.0, 0.5):
                    Q.append([a[c] + (b_[c] - a[c]) * t for c in range(3)])
            Q.append(list(P[-1]))
            sq = 0.42
            rad = [r * (1.0 + 0.12 * math.sin(k * 1.7 + i)) for k in range(len(Q))]
            tube([(x, y, z - rad[k] * sq) for k, (x, y, z) in enumerate(Q)], rad, 5, 500 + i, ('korzen', 'kora2', 'korzen2'), 0.12, sq, 'kora2')
            for k in range(1, len(Q) - 1):          # moss pads and side roots reaching for the ground
                a = Vector(Q[k])
                d = (Vector(Q[k + 1]) - a).normalized()
                s = Vector((-d.y, d.x, 0)).normalized()
                if k % 2:
                    L = rr.uniform(2.0, 3.0)
                    hull(('mech', 'mech2')[k // 2 % 2], [a + d * px + s * py + Vector((0, 0, pz)) for px, py in ((-L, -1.2), (-L * 0.4, -2.1), (L, -1.4), (L * 0.8, 1.6), (-L * 0.7, 1.8)) for pz in (-0.3, 0.14)])
                sd = 1 if k % 2 else -1
                e = a + s * sd * rr.uniform(4.0, 6.0) + d * rr.uniform(-2, 2)
                gz = ground_z(e.x, e.y)
                if a.z - gz < 24:
                    m = a + s * sd * hw * 1.15 + Vector((0, 0, -hw * 0.9))
                    root([a + s * sd * hw * 0.6 + Vector((0, 0, -hw * 0.6)), m, Vector((e.x, e.y, max(gz - 0.6, a.z - 13)))], 0.8, 0.22, 'korzen2', 5)
        elif kind == 'log':
            G = 'klody'
            a, b_ = Vector(P[0]), Vector(P[1])
            d = (b_ - a).normalized()
            log(a - d * 2.2, b_ + d * 2.6, hw * 1.15, hw * 0.92, 520 + i, 0.62)


def log(a, b_, r0, r1, seed, squash=0.0, stubs=4):
    """A fallen trunk from a to b (heights of its walking top), broken ends, stubs of boughs, moss on top."""
    rr = random.Random(seed)
    a, b_ = Vector(a), Vector(b_)
    d = (b_ - a).normalized()
    s = Vector((-d.y, d.x, 0)).normalized()
    n = max(3, int((b_ - a).length / 7))
    sq = squash or 1.0
    P, R = [], []
    for k in range(n + 1):
        t = k / n
        r = r0 + (r1 - r0) * t
        p = a.lerp(b_, t) + s * 0.5 * math.sin(t * 3.1)
        P.append((p.x, p.y, p.z - r * sq))
        R.append(r)
    ring = tube(P, R, 5, seed, ('kora', 'kora2', 'kora_z'), 0.06, squash, 'drewno_j')
    for e, r, sd in ((Vector(P[0]), r0, -1), (Vector(P[-1]), r1, 1)):       # splinters at the breaks
        up = d.cross(s)
        for k in range(4):
            t = math.tau * k / 4 + rr.uniform(-0.3, 0.3)
            v = s * math.cos(t) + up * math.sin(t) * 0.55
            hull('kora_j' if k % 2 else 'drewno_j', [e + v * r * 0.92 + s * 0.4, e + v * r * 0.92 - s * 0.4, e + v * r * 0.45, e + v * r * 0.7 + d * sd * rr.uniform(1.2, 2.8)])
    for k in range(stubs):
        t = (k + 0.7) / (stubs + 0.6)
        r = r0 + (r1 - r0) * t
        sd = 1 if k % 2 else -1
        p = a.lerp(b_, t) - Vector((0, 0, r * sq))
        limb('kora2', p + s * sd * r * 0.5, p + s * sd * (r + rr.uniform(1.4, 3.0)) + d * rr.uniform(0.5, 1.8) + Vector((0, 0, rr.uniform(0.2, 1.4))), r * 0.3, r * 0.13, 5)
    for k in range(n):
        p = a.lerp(b_, (k + rr.uniform(0.3, 0.7)) / n)
        L = rr.uniform(1.6, 2.6)
        hull(('mech', 'mech2')[k % 2], [p + d * px + s * py + Vector((0, 0, pz)) for px, py in ((-L, -0.8), (-L * 0.3, -1.6), (L, -1.0), (L * 0.7, 1.2), (-L * 0.8, 1.4)) for pz in (-0.35, 0.14)])
    return ring


# ---------------------------------------------------------------- the boars' den under the root plate
def den():
    global G
    rr = random.Random(77)
    with place((DEN[0], DEN[1], 0), rz=DEN[2]):         # local +X = the open side, towards the glade
        G = 'nora'
        # the plate of earth torn up with the roots, leaning out over the hollow
        A = [math.radians(t) for t in (0, 24, 50, 78, 104, 130, 156, 180)]
        prof = [(9.6 * math.cos(a) * rr.uniform(0.92, 1.06), 13.5 * math.sin(a) * rr.uniform(0.92, 1.05) + 1.0) for a in A]
        arch = [(4.6 * math.cos(a), 6.0 * math.sin(a)) for a in A]
        for i in range(7):                              # wedges round the mouth of the den
            (y0, z0), (y1, z1) = prof[i], prof[i + 1]
            (u0, w0), (u1, w1) = arch[i], arch[i + 1]
            lean = 0.16
            pts = []
            for (yy, zz, xf) in ((y0, z0, 0.8), (y1, z1, 0.8), (u0, w0, 1.6), (u1, w1, 1.6), ((y0 + u0) / 2, (z0 + w0) / 2, 2.5), ((y1 + u1) / 2, (z1 + w1) / 2, 2.5)):
                pts += [(xf + lean * zz, yy, zz - 0.8 * (zz < 1.5)), (-2.4 + lean * zz * 0.5, yy * 0.95, zz * 0.95 - 0.8 * (zz < 1.5))]
            hull('ziemia2' if i % 2 else 'ziemia', pts)
        # the hollow going back under the trunk
        for sy in (-1, 1):
            hull('ziemia', [(xx, sy * yy, zz) for xx, yy, zz in ((-2, 4.6, -0.6), (-2, 7.0, -0.6), (-9, 1.0, -0.6), (-9.5, 5.4, -0.6), (-2, 4.2, 4.0), (-2, 7.0, 5.6), (-9, 1.0, 3.6), (-9.5, 5.0, 4.0))])
        hull('ziemia2', [(xx, yy, zz) for xx, zz in ((-1.6, 5.6), (-9.5, 3.4), (-1.6, 7.6), (-9.5, 5.8)) for yy in (-6.4, 6.4)])
        hull('ciemny', [(-8.2, yy, zz) for yy in (-3.4, 3.4) for zz in (-0.2, 3.8)] + [(-8.8, 0, 1)])
        for k in range(26):                             # a bed of dry leaves
            a, q = rr.uniform(0, math.tau), rr.uniform(0.2, 1) ** 0.6
            x, y = -3.0 + q * 4.4 * math.cos(a), q * 3.2 * math.sin(a)
            s = rr.uniform(0.7, 1.3)
            face(('liscie', 'liscie2', 'zloty2')[k % 3], [(x + s * math.cos(a + t), y + s * 0.8 * math.sin(a + t), 0.35 + rr.uniform(0, 0.4)) for t in (0, 1.6, 3.1, 4.7)], (0, 0, 1))
        # roots: a crown of them on the plate's face, some hanging like a curtain at the mouth's sides
        for k in range(12):
            a = math.radians(2 + 176 * k / 11 + rr.uniform(-6, 6))
            rs = (5.4, 2.2, 3.8, 6.0, 1.6, 4.6)[k % 6]        # each root leaves the plate at its own place
            L = (7.0, 9.5, 11.0, 6.0, 10.5, 8.0)[(k * 5) % 6]
            r = (1.25, 0.7, 1.4, 0.9, 1.05)[k % 5]
            cv = (1 if a > math.pi / 2 else -1) * rr.uniform(0.15, 0.5)      # outward, so that they never cross
            P = []
            for t, xf in ((0.0, 1.9), (0.3, 3.3), (0.66, 2.9 + rr.uniform(0, 1.2)), (1.0, 1.4 + rr.uniform(-1, 3.0))):
                aa = a + cv * t * t
                y, z = (rs + L * t) * math.cos(aa), 6.4 + (rs * 0.9 + (L - 1.5) * t) * math.sin(aa) - 5.6 * t * abs(math.cos(aa))
                P.append((xf + 0.16 * z, y, max(0.1, z)))
            root(P, r, 0.26, ('korzen', 'korzen2', 'kora_j')[k % 3], 5)
            if k % 2 == 0:
                m = Vector(P[2])
                d = (Vector(P[3]) - m).normalized()          # a fork, never a crossbar
                limb('korzen2', m, m + d * 2.8 + Vector((1.5, 0, -0.9 if m.y * d.y > 0 else 0.9)), r * 0.42, 0.1, 4)
        for k, (y, z0, z1) in enumerate(((-3.4, 6.6, 1.6), (-1.6, 6.8, 3.9), (2.2, 6.8, 3.2), (3.7, 6.2, 0.9))):  # rootlets hanging over the mouth's edge
            root([(3.4, y, z0), (3.9, y * 1.08, (z0 + z1) / 2 + 0.4), (3.5, y * 1.02 + 0.3, z1)], 0.3, 0.07, 'korzen', 4)
        for k, (y, z) in enumerate(((-6.4, 5.0), (6.8, 6.2), (3.4, 10.4), (-2.6, 9.0), (-7.6, 1.6), (7.8, 1.8), (0.6, 7.6))):  # stones held in the earth
            rock('skala' if k % 2 else 'skala3', (2.4 + 0.16 * z, y, z), (0.9, 1.3, 1.1), 90 + k, 9)
        for k in range(6):
            a = math.radians(18 + 29 * k)
            y, z = 9.2 * math.cos(a), 12.9 * math.sin(a) + 1.6
            hull('mech' if k % 2 else 'trawa2', [(xx + 0.13 * z, y + dy, z + dz) for xx in (-2.6, 1.2) for dy, dz in ((-2.4, -0.7), (2.4, -0.7), (-1.4, 0.7), (1.4, 0.6))])
    # its trunk behind, running up onto the knoll of the second oak
    c, s = math.cos(DEN[2]), math.sin(DEN[2])
    G = 'klody'
    log((DEN[0] - 2 * c, DEN[1] - 2 * s, 11.4), (DEN[0] - 23 * c + 1, DEN[1] - 23 * s + 1, 13.2), 3.3, 2.5, 640, 0.75, 3)


# ---------------------------------------------------------------- the wallow, the brook, the churned earth
def water():
    global G
    G = 'woda'
    n = 22
    P = []
    for i in range(n):
        a = math.tau * i / n
        k = (1 + 0.09 * math.sin(3 * a + 1) + 0.05 * math.sin(5 * a)) * 0.83
        P.append(Vector((WALLOW[0] + WALLOW[2] * k * math.cos(a), WALLOW[1] + WALLOW[3] * k * math.sin(a), -0.95)))
    face('woda_b', P, (0, 0, 1))
    for i, (px, py, r) in enumerate(((29, -12, 2.6), (38, -5, 2.2), (32, -3, 1.6))):       # slicks where the boars roll
        face('bloto', [(px + r * 1.3 * math.cos(t), py + r * math.sin(t), -0.9 + 0.01 * i) for t in [math.tau * k / 7 for k in range(7)]], (0, 0, 1))
        rock('bloto', (px + 0.4, py, -1.15), (r * 0.75, r * 0.55, 0.75), 80 + i, 11)

    def ribbon(Q, w, m):
        L, R = [], []
        for i, p in enumerate(Q):
            a, b_ = Vector(Q[max(0, i - 1)]), Vector(Q[min(len(Q) - 1, i + 1)])
            d = b_ - a
            s = Vector((-d.y, d.x, 0)).normalized() * w[i]
            L.append(Vector(p) + s)
            R.append(Vector(p) - s)
        for i in range(len(Q) - 1):
            face(m, (L[i], R[i], R[i + 1], L[i + 1]), (0, -0.3, 1))
    fall = [(41.6, 32.4, 18.6), (41.3, 28.6, 18.3), (41.1, 27.6, 16.5), (41, 26.8, 8.8), (41, 26.2, 8.3), (40.8, 25.2, 7.6), (40.6, 24.4, 0.35)]
    ribbon(fall, [1.5, 1.4, 1.8, 1.5, 2.2, 2.3, 3.0], 'woda')
    for k in range(4):
        x = 39.8 + k * 0.75
        ribbon([(x, 27.45, 17.4 - 2.2 * (k % 2)), (x + 0.25, 26.9, 12.5), (x - 0.1, 26.5, 8.9 + (k % 3))], [0.10, 0.36, 0.16], 'piana')
        ribbon([(x + 0.2 * (k - 1.5), 24.95, 7.0 - 1.5 * (k % 2)), (x + 0.3 * (k - 1.5), 24.6, 3.4), (x + 0.45 * (k - 1.5), 24.1, 0.5)], [0.12, 0.3, 0.55], 'piana')
    rock('skala2', (41, 27.4, 7.0), (3.0, 1.5, 1.6), 71, 12)
    pool = [(40.2 + 5.6 * math.cos(t), 21.4 + 5.0 * math.sin(t), 0.33) for t in [math.tau * k / 10 for k in range(10)]]
    face('woda', pool, (0, 0, 1))
    for k in range(4):
        rock('piana', (39.2 + k * 0.9, 24.2 - 0.3 * (k % 2), 0.4), (0.7, 0.55, 0.4), 75 + k, 8)
    for k, (x, y, q) in enumerate(((45, 23.5, 1.5), (44.6, 19.6, 1.1), (36.2, 24.6, 1.4), (34.8, 20.4, 1.0), (40.6, 16.2, 1.1), (33.4, 14.6, 1.2), (38.8, 11.6, 0.9), (32.4, 9.4, 1.0), (38.2, 7.2, 1.1))):
        rock(('skala', 'skala3', 'skala2')[k % 3], (x, y, ground_z(x, y) + 0.3), (q * 1.15, q * 0.95, q * 0.85), 90 + k, 10)
    ribbon([(39.6, 20.0, 0.32), (37, 17.5, 0.1), (36.8, 14.5, -0.2), (35, 11, -0.5), (34.6, 7.6, -0.78)], [4.2] * 5, 'woda')
    ribbon([(34.6, 7.6, -0.78), (33.8, 4.5, -0.9), (33.4, 1, -0.95)], [4.2, 4.2, 4.2], 'woda_b')
    ribbon([(42, -12.6, -0.94), (48, -14, -1.05), (56, -14, -1.35), (65.5, -13, -1.7)], [4.4] * 4, 'woda_b')


def furrow(x, y, a, L, seed, w=1.5, n=3, bend=0.25):
    """Earth ripped open by snouts: a dark bent trench with a broken bank of clods on either side."""
    rr = random.Random(seed)
    segs = max(3, int(L / 2.4))
    Q = []
    for i in range(segs + 1):
        t = i / segs - 0.5
        aa = a + bend * t
        Q.append(Vector((x + math.cos(aa) * L * t, y + math.sin(aa) * L * t, 0)))
    for i in range(segs):
        p, q = Q[i], Q[i + 1]
        d = (q - p).normalized()
        s = Vector((-d.y, d.x, 0))
        z0, z1 = ground_z(p.x, p.y), ground_z(q.x, q.y)
        wa, wb = w * (0.35 if i == 0 else 1), w * (0.35 if i == segs - 1 else 1)
        face('bloto2' if i % 2 else 'bloto', [p + s * wa * 0.5 + Vector((0, 0, z0 + 0.09)), p - s * wa * 0.5 + Vector((0, 0, z0 + 0.09)), q - s * wb * 0.5 + Vector((0, 0, z1 + 0.09)), q + s * wb * 0.5 + Vector((0, 0, z1 + 0.09))], (0, 0, 1))
        for sd in (-1, 1):
            if rr.random() < 0.15:
                continue
            c = (p + q) / 2 + s * sd * w * 0.72
            ll, ww, hh = (q - p).length * rr.uniform(0.42, 0.62), rr.uniform(0.35, 0.6), rr.uniform(0.35, 0.85)
            z = ground_z(c.x, c.y)
            hull(('ziemia', 'ziemia2', 'bloto')[rr.randrange(3)], [c + d * px * ll + s * py * ww + Vector((0, 0, z - 0.25)) for px, py in ((-1, 0), (-0.4, -1), (0.7, -0.8), (1, 0.2), (0, 1))] +
                 [c + d * px * ll * 0.55 + s * (py * 0.4 * ww + sd * 0.12) + Vector((0, 0, z + hh * rr.uniform(0.7, 1.0))) for px, py in ((-1, 0.2), (0.1, -0.8), (0.9, 0.3))], cut=True)


def churned():
    global G
    G = 'ryjowisko'
    rr = random.Random(23)
    for i, (x, y, a, L, w) in enumerate(((19.5, -18, 1.1, 9, 1.6), (17.8, -9, 1.9, 8, 1.5), (22, 4, 0.5, 8, 1.4), (31, -25, 0.15, 11, 1.7), (24, -30.5, 0.5, 8, 1.4), (-21, -21, 1.35, 10, 1.7), (-24, -27, 1.0, 8, 1.4),
                                        (-19.5, -8, 1.0, 7, 1.4), (-12, -4.0, 0.2, 7, 1.3), (12.5, -2.5, -0.35, 7, 1.3), (-15, -57, 0.9, 7, 1.3), (14, -40.5, 0.4, 7, 1.4), (-28, 14, 1.5, 9, 1.5))):
        furrow(x, y, a, L, 900 + i, w)
    n = 26                                  # the churned rim of the wallow
    for i in range(n):
        a = math.tau * i / n + rr.uniform(-0.08, 0.08)
        q = rr.uniform(1.08, 1.24)
        x, y = WALLOW[0] + WALLOW[2] * q * math.cos(a), WALLOW[1] + WALLOW[3] * q * math.sin(a)
        if path_d(x, y, BROOK)[0] < 3 or path_d(x, y, OUT)[0] < 3:
            continue
        rock(('bloto', 'ziemia', 'bloto2')[i % 3], (x, y, ground_z(x, y) + 0.15), (rr.uniform(1.1, 2.0), rr.uniform(0.8, 1.3), rr.uniform(0.55, 0.95)), 600 + i, 9)


# ---------------------------------------------------------------- acorns, scored trunks, bushes, plants
def acorn(x, y, z, s, seed, up=False):
    rr = random.Random(seed)
    tilt = rr.uniform(-0.3, 0.3) if up else rr.uniform(1.15, 1.6)
    with place((x, y, z), rz=rr.uniform(0, math.tau), rx=tilt):
        R = [(math.cos(t), math.sin(t)) for t in [math.tau * k / 6 for k in range(6)]]
        hull('zoladz2' if seed % 4 == 0 else 'zoladz', [(0.62 * s * a, 0.62 * s * b, h * s) for a, b in R for h in (-0.1,)] + [(0.60 * s * a, 0.60 * s * b, -0.75 * s) for a, b in R] + [(0.28 * s * a, 0.28 * s * b, -1.25 * s) for a, b in R[::2]] + [(0, 0, -1.55 * s)])
        hull('miseczka', [(0.80 * s * a, 0.80 * s * b, -0.12 * s) for a, b in R] + [(0.66 * s * a, 0.66 * s * b, 0.30 * s) for a, b in R[::2]] + [(0, 0, 0.62 * s)])


def acorn_heap(x, y, n, s, seed):
    rr = random.Random(seed)
    z = ground_z(x, y)
    for k in range(n):
        low = k < n * 0.68
        a = k * 2.4 + rr.uniform(-0.2, 0.2)
        q = s * (0.5 + 0.62 * math.sqrt(k)) if low else s * 0.8 * rr.uniform(0.3, 1)
        acorn(x + q * math.cos(a), y + q * math.sin(a), z + s * (0.58 if low else 1.5), s * rr.uniform(0.85, 1.15), seed * 31 + k)


def snag(x, y, h, r, a0, seed):
    """A dead trunk the boars rub and score."""
    rr = random.Random(seed)
    z = ground_z(x, y)
    limb('kora_j', (x, y, z - 0.8), (x, y, z + h * 0.62), r * 1.1, r * 0.92, 8)
    for k in range(6):
        a = k * math.tau / 6 + 0.2
        hull('drewno_j' if k % 3 == 0 else 'kora_j', [(x + q * r * math.cos(a + da), y + q * r * math.sin(a + da), z + h * 0.60) for q in (0.25, 0.92) for da in (-0.62, 0.62)] + [(x + 0.72 * r * math.cos(a), y + 0.72 * r * math.sin(a), z + h * rr.uniform(0.7, 1.0))])
    for k in range(5):
        a = k * math.tau / 5 + 0.4
        limb('korzen2', (x + 0.5 * r * math.cos(a), y + 0.5 * r * math.sin(a), z + 1.3), (x + 2.2 * r * math.cos(a), y + 2.2 * r * math.sin(a), z - 0.5), r * 0.45, r * 0.16, 5)
    scores(x, y, r * 1.06, z + 2.6, a0, seed, 3, 3.0)
    for k in range(3):                      # bark rubbed off lying about
        a, d = a0 + rr.uniform(-0.9, 0.9), r + rr.uniform(1.2, 2.6)
        box('kora2', (x + d * math.cos(a), y + d * math.sin(a), z + 0.15), (1.3, 0.45, 0.16), (0.1, 0.1, rr.uniform(0, 3)))


def nest(x, y, z, s, seed):
    """A crows' nest of sticks."""
    rr = random.Random(seed)
    cyl('kora_z', (x, y, z - 0.5 * s), 0.9 * s, 0.8 * s, 7, 1.35 * s)
    for k in range(13):
        a = math.tau * k / 13 * 2 + rr.uniform(-0.2, 0.2)
        p = Vector((x + 1.25 * s * math.cos(a), y + 1.25 * s * math.sin(a), z + 0.3 * s * (k / 13)))
        t = Vector((-math.sin(a), math.cos(a), rr.uniform(-0.25, 0.35))) * s * rr.uniform(0.9, 1.5)
        limb(('kora_j', 'kora', 'kora_z')[k % 3], p - t, p + t, 0.13 * s, 0.07 * s, 4)


def trampled(x, y, a, s, seed):
    """A bush pressed flat by a charge: low lopsided leaf cushions, broken twigs all lying one way."""
    rr = random.Random(seed)
    z = ground_z(x, y)
    for k in range(3):
        q = (k - 1) * s * 0.95
        px, py = x + math.cos(a) * q + rr.uniform(-0.4, 0.4), y + math.sin(a) * q + rr.uniform(-0.4, 0.4)
        rock(('lisc_d', 'lisc', 'trawa3')[k], (px, py, z + 0.3), (s * rr.uniform(0.85, 1.1), s * 0.75, s * (0.5 if k else 0.8)), seed * 3 + k, 13)
    for k in range(5):
        aa = a + rr.uniform(-0.5, 0.5)
        q = rr.uniform(-0.8, 0.8) * s
        b = Vector((x - math.sin(a) * q, y + math.cos(a) * q, z + 0.3))
        limb('kora_j' if k % 2 else 'drewno_j', b, b + Vector((math.cos(aa) * s * 1.7, math.sin(aa) * s * 1.7, rr.uniform(0.3, 1.0))), 0.12, 0.04, 4)


def fern(x, y, s, seed):
    rr = random.Random(seed)
    z = ground_z(x, y)
    for k in range(7):
        a = k * math.tau / 7 + rr.uniform(-0.3, 0.3)
        c, sn = math.cos(a), math.sin(a)
        L, w = s * rr.uniform(0.85, 1.2), 0.25 * s
        p1 = (x + c * L * 0.5, y + sn * L * 0.5, z + 0.75 * s)
        m = 'paproc' if k % 2 else 'paproc2'
        face(m, [(x, y, z), (p1[0] - sn * w, p1[1] + c * w, p1[2]), (p1[0] + sn * w, p1[1] - c * w, p1[2])], (0, 0, 1))
        face(m, [(p1[0] - sn * w, p1[1] + c * w, p1[2]), (x + c * L, y + sn * L, z + 0.42 * s), (p1[0] + sn * w, p1[1] - c * w, p1[2])], (0, 0, 1))


def bluebells(x, y, seed, n=6):
    rr = random.Random(seed)
    for k in range(n):
        a, q = rr.uniform(0, math.tau), rr.uniform(0.2, 1.7)
        px, py = x + q * math.cos(a), y + q * math.sin(a)
        z = ground_z(px, py)
        h = rr.uniform(1.0, 1.7)
        dx, dy = 0.4 * math.cos(a), 0.4 * math.sin(a)
        u = (-0.13 * math.sin(a), 0.13 * math.cos(a))
        face('lodyga', [(px - u[0], py - u[1], z - 0.1), (px + u[0], py + u[1], z - 0.1), (px + dx, py + dy, z + h)], (math.cos(a), math.sin(a), 0.3))
        top = (px + dx * 1.2, py + dy * 1.2, z + h + 0.05)
        ring = [(top[0] + 0.36 * math.cos(t), top[1] + 0.36 * math.sin(t), z + h - 0.52) for t in (0.3, 1.87, 3.44, 5.01)]
        m = 'dzwonek' if k % 3 else 'dzwonek2'
        for i in range(4):
            f = (ring[i], ring[(i + 1) % 4], top)
            face(m, f, (sum(p[0] for p in f) / 3 - top[0], sum(p[1] for p in f) / 3 - top[1], 0.2))


def forester():
    """The forester's forgotten place: a tumbling woodpile between stakes, a chopping block, an axe, a lantern."""
    global G
    G = 'drwal'
    rr = random.Random(61)
    with place((22.5, -56.5, ground_z(22.5, -56.5)), rz=math.pi + 0.25):
        for i, (n, z) in enumerate(((7, 0.55), (6, 1.5), (5, 2.45), (2, 3.4))):
            for k in range(n):
                x = (k - (n - 1) / 2) * 1.12 + (0.4 if i == 3 else 0)
                r = rr.uniform(0.48, 0.58)
                dy = rr.uniform(-0.25, 0.25)
                limb(('kora', 'kora2', 'kora_j')[(i + k) % 3], (x, -2.0 + dy, z), (x, 2.0 + dy, z), r, r * 0.96, 6)
                cyl('drewno_j', (x, 2.07 + dy, z), r * 0.82, 0.1, 6, None, (math.pi / 2, 0, 0))
        for sx in (-1, 1):
            for sy in (-1.3, 1.3):
                limb('kora_z', (sx * 4.3, sy, -0.6), (sx * 4.7, sy, 3.6), 0.2, 0.14, 5)
        hull('mech', [(x, y, z) for x in (-2.2, 1.0) for y in (-1.6, 1.4) for z in (2.95, 3.25)] + [(-0.6, 0, 3.5)])
        # the block with a split log on it, the axe leaning, logs and chips round it
        cyl('kora', (8.6, -2.6, -0.3), 1.5, 2.1, 9, 1.35)
        cyl('drewno_j', (8.6, -2.6, 1.78), 1.2, 0.1, 9)
        hull('drewno_j', [(8.4 + dx, -2.6 + dy, z) for dx, dy in ((-0.55, 0), (0.1, 0.5), (0.1, -0.5)) for z in (1.85, 3.2)])
        limb('kora_j', (10.4, -4.1, 0.05), (9.3, -3.2, 3.1), 0.13, 0.11, 5)
        hull('zelazo', [(9.1, -3.35, 2.6), (9.5, -3.05, 2.6), (9.15, -3.4, 3.2), (9.55, -3.1, 3.2), (8.5, -2.65, 2.4), (8.5, -2.65, 3.35)])
        for k, (x, y, a) in enumerate(((6.0, -5.0, 0.4), (7.2, -6.2, 1.3), (11.4, -1.4, 2.0))):
            q = Vector((math.cos(a) * 1.6, math.sin(a) * 1.6, 0))
            limb('kora2', Vector((x, y, 0.5)) - q, Vector((x, y, 0.5)) + q, 0.52, 0.5, 6)
            limb('drewno_j', Vector((x, y, 0.5)) - q * 1.02, Vector((x, y, 0.5)) + q * 1.02, 0.4, 0.4, 6)
        for k in range(9):
            a, d = rr.uniform(0, math.tau), rr.uniform(1.8, 3.6)
            box('drewno_j', (8.6 + d * math.cos(a), -2.6 + d * math.sin(a), 0.1), (0.7, 0.3, 0.12), (0.1, 0.1, a * 2))
        # the lantern on the ground by the woodpile
        x, y = 5.9, 0.8
        box('zelazo', (x, y, 0.15), (0.95, 0.95, 0.3))
        box('ogien', (x, y, 0.8), (0.62, 0.62, 1.0))
        for dx in (-1, 1):
            for dy in (-1, 1):
                box('zelazo', (x + dx * 0.37, y + dy * 0.37, 0.8), (0.11, 0.11, 1.1))
        cyl('zelazo', (x, y, 1.3), 0.72, 0.55, 4, 0.12, (0, 0, math.pi / 4))
        LIGHTS.append((tuple(XF @ Vector((x, y + 0.9, 1.2))), 140, (1.0, 0.62, 0.30)))


def small():
    global G
    rr = random.Random(9)
    G = 'zoledzie'
    for i, (x, y, n, s) in enumerate(((-22.5, -18, 9, 1.05), (15.5, 1.5, 8, 1.15), (20, -26, 6, 0.95), (-18, 7, 5, 0.9), (-10, -39.5, 4, 0.8))):
        acorn_heap(x, y, n, s, 20 + i)
    for k, (x, y) in enumerate(((17, -31), (-17.5, -31), (9, -7), (-9, -1), (12, -45), (27, 9), (-5, 47), (5.5, -5.8))):
        s = rr.uniform(0.7, 1.05)
        acorn(x, y, ground_z(x, y) + 0.58 * s, s, 40 + k)
    G = 'pnie'
    for i, (x, y, h, r, a) in enumerate(((19, -36, 9.5, 1.5, 2.4), (-18.5, -37.5, 7.5, 1.4, 0.7), (24, 12, 8.5, 1.5, -1.8), (-22, -1.5, 6.5, 1.3, -0.9))):
        snag(x, y, h, r, a, 70 + i)
    nest(19, -36, 8.7, 1.25, 3)
    nest(24, 12, 7.8, 1.1, 4)
    G = 'krzaki'
    for i, (x, y, a, s) in enumerate(((20.5, -13.5, 2.6, 1.9), (-25.5, -33, 0.6, 2.0), (28, -34.5, 2.9, 1.8), (-15.5, -5.5, 1.1, 1.7), (44, -24, 0.4, 1.9), (-24, -53, 1.6, 1.7), (-12, -52, 1.4, 1.8), (18, 22, 1.2, 1.9))):
        trampled(x, y, a, s, 50 + i)
    G = 'runo'
    n, k = 0, 0
    while n < 30 and k < 2500:
        k += 1
        x, y = rr.uniform(-62, 62), rr.uniform(-61, 62)
        if edge_k(x, y) > 0.95 or way_free(x, y, 3.5) or ways_d(x, y) < 1.2 or wallow_e(x, y) < 1.4 or math.hypot(x - DEN[0], y - DEN[1]) < 11 or math.hypot(x - 18, y + 56) < 11:
            continue
        if math.hypot(x - OAK[0], y - OAK[1]) < 17 or abs(x - OAK[0]) < 7.5 and y > -12 or path_d(x, y, BROOK)[0] < 2.6 or path_d(x, y, OUT)[0] < 2.6 or y > 30 and rr.random() < 0.6:
            continue
        if max(ground_z(x + 1, y), ground_z(x - 1, y), ground_z(x, y + 1), ground_z(x, y - 1)) - ground_z(x, y) > 0.7 or any(abs(math.hypot(x - q[0], y - q[1]) - q[2] - 3.5) < 5 for q in KN):
            continue
        fern(x, y, rr.uniform(1.8, 2.9), 1600 + n)
        n += 1
    G = 'dzwonki'
    for i, (x, y) in enumerate(((-9.5, -50), (-11.5, -46.5), (10, -48.5), (-8.8, -62), (9, -57), (-20, -56), (-17, -59.5), (-15, -63), (-21, -40), (-24, -38), (23, -41), (-40, -20), (27.5, 15), (28.5, 20), (31, 23),
                                (20, 8.5), (-14.5, -9), (-25, 8), (-27, 19), (-22, 30), (-45, -44), (-42, -33), (50, -35), (47, 33), (36, 36), (-46, 6), (-52, 14), (-35, -60), (32, -60), (8.5, -2.6))):
        if not way_free(x, y, 1.0):
            bluebells(x, y, 1900 + i, 7 if i % 3 else 5)


# ---------------------------------------------------------------- render-only context
# the game's terrain round the suggested placement, studs over the model's floor: rows y -300..300, columns x -300..300, step 12
TERRAIN = """
-7 -7 -6 -6 -7 -7 -6 -6 -6 -6 -6 -6 -7 -7 -7 -7 -7 -7 -7 -6 -7 -6 -6 -6 -5 -5 -4 -4 -7 -4 -3 -3 -1 -0 -0 -0 0 0 -0 -1 -2 -2 -2 -4 -4 -2 -2 -3 -3 -2 -2
-7 -7 -6 -6 -6 -6 -7 -7 -5 -5 -6 -6 -7 -7 -7 -7 -7 -7 -6 -7 -6 -5 -5 -5 -5 -4 -4 -5 -7 -4 -3 -4 -2 -0 -0 0 0 -0 0 -1 -1 -2 -3 -5 -5 -3 -2 -4 -4 -3 -3
-6 -7 -7 -6 -7 -7 -7 -7 -6 -6 -6 -7 -8 -8 -7 -7 -7 -7 -6 -6 -6 -5 -4 -3 -3 -4 -4 -5 -8 -4 -4 -4 -3 -2 -1 -0 -1 -1 -1 -1 -1 -3 -5 -6 -5 -3 -3 -4 -4 -3 -3
-4 -5 -6 -6 -7 -7 -7 -7 -7 -7 -7 -7 -8 -8 -8 -7 -7 -7 -7 -6 -6 -5 -3 -2 -2 -3 -3 -4 -7 -4 -4 -4 -3 -2 -2 -2 -2 -1 -1 -1 -3 -5 -6 -6 -5 -3 -2 -2 -3 -3 -3
-5 -5 -5 -6 -7 -7 -7 -7 -7 -6 -6 -6 -7 -8 -8 -8 -8 -7 -7 -7 -6 -5 -3 -2 -2 -3 -4 -5 -6 -5 -4 -3 -2 -1 -0 -1 -2 -2 -2 -3 -4 -5 -6 -5 -4 -2 -1 -1 -1 -2 -3
-7 -7 -6 -6 -7 -6 -7 -7 -6 -7 -6 -7 -7 -7 -8 -8 -8 -7 -8 -7 -6 -5 -3 -1 -1 -3 -4 -6 -5 -5 -4 -3 -2 -1 -1 -2 -2 -3 -4 -3 -3 -5 -5 -4 -4 -3 -1 0 0 -1 -3
-10 -9 -8 -8 -7 -7 -7 -7 -7 -7 -6 -7 -7 -8 -8 -8 -8 -7 -8 -7 -6 -5 -4 -4 -3 -4 -6 -5 -4 -2 -3 -2 -1 -1 -1 -2 -2 -2 -4 -3 -3 -3 -5 -5 -3 -2 -1 0 0 -0 -2
-7 -8 -8 -10 -10 -10 -10 -9 -9 -8 -8 -8 -8 -8 -8 -8 -8 -7 -6 -5 -5 -5 -6 -6 -5 -6 -5 -4 -2 -3 -3 -3 -1 -1 -1 -2 -3 -5 -5 -4 -4 -4 -5 -4 -3 -2 -0 1 1 -1 -2
-5 -6 -6 -7 -7 -7 -8 -8 -8 -8 -8 -8 -8 -8 -8 -9 -9 -9 -8 -8 -8 -7 -6 -6 -5 -5 -4 -2 -2 -3 -4 -3 -3 -1 -1 -2 -4 -5 -5 -5 -5 -5 -4 -3 -3 -1 -1 0 -1 -1 -2
-3 -4 -4 -5 -5 -5 -6 -6 -7 -7 -7 -7 -7 -7 -7 -7 -7 -6 -5 -5 -4 -4 -4 -5 -5 -3 -2 -2 -4 -4 -3 -4 -4 -2 -2 -2 -3 -4 -4 -5 -5 -4 -3 -2 -2 -1 -1 -1 -1 -0 0
-1 -2 -2 -3 -3 -3 -3 -4 -6 -6 -7 -6 -6 -7 -7 -5 -4 -4 -4 -4 -4 -4 -4 -4 -4 -3 -2 -3 -5 -4 -3 -5 -5 -3 -2 -2 -3 -4 -4 -4 -4 -2 -1 -1 -1 -1 -0 -1 -1 1 2
1 0 -0 -1 -1 -1 -1 -2 -3 -5 -6 -7 -6 -7 -6 -3 -3 -3 -3 -3 -4 -3 -3 -4 -3 -3 -3 -4 -5 -4 -4 -5 -4 -3 -1 -1 -2 -3 -2 -3 -2 -1 -1 -1 -1 -0 0 -0 1 2 4
3 2 2 1 1 1 1 0 0 -2 -4 -6 -6 -5 -4 -3 -3 -3 -3 -2 -3 -3 -3 -3 -3 -3 -3 -4 -5 -4 -3 -3 -3 -2 -0 0 -1 -2 -2 -1 -1 -1 -1 -1 -1 0 -0 0 2 4 5
5 2 3 3 3 3 3 3 2 2 -1 -3 -4 -4 -3 -3 -3 -3 -2 -2 -2 -2 -2 -2 -3 -2 -3 -3 -3 -2 -2 -1 -1 -1 -0 0 -0 -2 -1 -1 -1 -0 -0 -1 -2 -1 -1 1 2 4 5
7 4 4 5 5 4 5 5 4 4 3 -0 -2 -2 -0 -0 -2 -2 -2 -1 -1 -1 -1 -1 -2 -3 -3 -3 -3 -1 -0 -0 -0 -0 -0 -0 -0 -1 -1 -1 -1 -0 0 -0 -1 -1 -1 1 3 4 5
8 6 8 7 7 6 7 5 6 5 4 2 1 0 1 1 0 -0 -0 -0 0 0 -0 -1 -2 -3 -3 -2 -2 -1 1 2 1 0 -1 -1 -0 -1 -2 -2 -1 -0 0 -0 -0 -1 0 1 3 4 3
8 7 10 9 8 5 4 4 4 3 3 2 2 2 1 0 -1 -1 -0 -0 1 1 0 -1 -1 -2 -2 -2 -2 -0 1 3 1 1 -1 -1 -1 -1 -2 -2 -1 -0 0 0 0 -0 1 1 2 2 1
6 5 8 7 3 1 1 2 2 2 2 2 2 1 0 0 -0 -1 -0 0 1 0 0 -0 -0 -1 -1 -1 -1 0 3 4 3 2 0 -0 -0 0 -0 0 1 -0 -0 0 0 -0 -0 1 1 1 0
5 4 5 3 -0 -0 1 1 0 -0 0 1 2 1 0 1 -0 -1 -0 0 0 0 -0 -1 -0 -1 -1 -0 0 1 2 3 3 2 2 1 2 3 3 3 3 1 -1 -1 -0 -1 -1 -0 0 0 -1
4 4 6 3 -0 -0 1 0 -1 -1 -0 1 0 1 1 1 0 -1 -0 0 1 1 0 0 1 1 -0 -0 0 0 1 3 2 2 2 2 3 4 6 5 3 1 -0 -0 -1 -1 -2 -2 -1 -1 -2
7 6 6 3 0 -1 -1 -1 -2 -2 -1 -1 -1 0 1 0 -1 -2 -2 -1 0 0 1 0 1 1 0 0 -1 -1 1 3 2 2 2 1 3 5 5 4 3 1 -1 -1 -2 -2 -2 -1 -2 -3 -2
6 7 6 4 2 0 -1 -1 -2 -2 -2 -2 -1 -1 -1 -1 -2 -3 -3 -2 -0 -0 0 1 1 0 0 0 -0 0 1 2 2 2 1 1 2 4 4 3 2 1 -0 -1 -2 -1 -0 -0 -1 -2 -2
7 7 7 6 4 2 0 -1 -2 -2 -1 -1 0 -1 -2 -2 -3 -3 -3 -4 -2 -2 -1 0 0 -1 -0 1 1 1 1 1 2 2 2 2 1 1 1 2 2 1 1 0 -1 -1 -0 -0 -1 -1 -1
7 7 7 6 5 2 0 -1 -1 -1 -0 -0 -0 -1 -1 -2 -1 -2 -3 -4 -3 -1 -0 0 -1 -1 -1 0 1 2 1 1 1 2 2 2 1 0 0 2 2 1 1 1 -0 -0 -0 0 -0 -1 -0
7 8 7 6 4 2 0 -1 -2 -1 -1 0 0 -1 -1 -0 1 -1 -1 -3 -2 -0 0 -1 -2 -2 -1 -0 1 1 1 0 0 1 2 2 1 0 1 2 2 1 2 1 -0 0 0 0 0 -0 0
4 6 5 5 3 1 -1 -1 -2 -1 -1 -0 0 -0 -0 1 1 0 -0 -1 -1 -0 -1 -1 -2 -2 -1 -0 1 1 0 -1 -1 0 2 2 1 1 1 2 2 2 3 1 0 1 1 0 1 -0 -1
5 4 4 4 1 -0 -2 -2 -3 -2 -2 -1 0 -0 -1 -0 1 0 0 -1 -1 -1 -1 -1 -1 -2 -2 -1 -1 -0 -0 -1 -1 -1 1 1 0 0 0 2 2 2 3 2 2 2 0 -0 0 -0 -1
5 4 4 2 -0 -1 -3 -3 -3 -2 -2 -1 -0 -1 -1 -0 0 0 -0 -0 -0 -1 -2 -3 -1 -1 -1 -1 -1 -1 -1 -0 -1 -1 -1 -0 -1 -1 -1 0 1 2 3 3 3 2 1 1 1 -0 -1
6 4 3 0 -1 -2 -3 -3 -3 -2 -3 -2 -2 -1 -0 -1 0 0 -1 -1 -1 -0 -1 -2 -1 -2 -2 -3 -2 -2 -2 -1 -0 1 -0 -0 -1 -1 -1 -1 1 3 3 3 3 3 2 2 1 0 -1
4 2 1 -1 -2 -2 -3 -3 -3 -2 -3 -1 -1 -0 0 -0 -0 -0 -1 -1 -1 -0 -0 -1 -1 -2 -3 -3 -3 -2 -1 0 1 1 -1 -2 -2 -2 -1 -0 1 2 2 2 3 3 3 2 1 -0 -2
2 0 -1 -2 -2 -2 -3 -3 -3 -3 -3 -2 -2 -1 -0 1 0 0 -0 -1 -0 -0 -1 -1 -2 -2 -3 -3 -3 -2 1 1 2 1 -0 -2 -3 -2 -3 -1 -0 0 1 2 2 3 2 1 1 -1 -2
0 -1 -2 -2 -3 -3 -3 -3 -3 -3 -3 -3 -2 -2 -1 -0 0 0 0 0 -0 0 0 -0 -1 -2 -3 -3 -2 -0 2 3 4 2 1 -1 -2 -3 -3 -2 -2 -1 -0 0 1 2 2 1 1 -1 -2
-2 -2 -3 -2 -2 -3 -3 -3 -3 -3 -3 -3 -3 -3 -2 -0 -0 -1 -1 -0 -0 1 1 0 0 -1 -2 -2 -1 2 4 6 6 4 3 0 -1 -2 -2 -3 -2 -1 -1 -1 0 1 1 1 0 -1 -1
-3 -3 -3 -3 -3 -2 -2 -2 -2 -2 -2 -4 -4 -3 -2 -1 -1 -1 -2 -0 0 1 1 1 1 -0 -1 -2 0 3 6 7 7 5 3 1 -2 -2 -2 -3 -1 -1 -1 -1 0 1 0 1 -0 -1 -1
-4 -3 -3 -3 -2 -1 -0 -1 -0 -1 -2 -3 -4 -3 -2 -1 -1 -2 -1 1 1 1 1 2 2 1 -1 -1 2 4 6 7 5 4 2 -0 -2 -2 -2 -2 -2 -1 -0 -0 1 0 -1 -0 -0 -1 -1
-5 -4 -3 -2 -1 -1 -1 -1 -0 -1 -2 -3 -3 -2 -2 -2 -2 -1 -1 0 1 1 1 1 1 0 -1 0 3 5 7 6 4 2 0 -2 -2 -3 -2 -2 -2 -2 -1 -0 0 0 -0 -1 -1 -2 -2
-5 -4 -3 -2 -1 -1 -1 -1 -1 -1 -2 -2 -2 -1 -1 -2 -2 -2 -2 -1 -1 0 -1 -0 0 -1 -2 -1 2 5 6 5 2 -0 -2 -3 -2 -2 -2 -2 -1 -1 -1 0 -0 -0 0 -1 -1 -2 -2
-6 -4 -3 -2 -1 -2 -1 -1 -1 -1 -0 -1 -1 -1 -1 -1 -2 -2 -2 -2 -2 -1 -1 -1 -1 -1 -2 -2 -0 2 2 2 -0 -2 -3 -3 -2 -3 -2 -2 -1 -1 0 -1 -1 -1 -1 -1 -2 -3 -3
-5 -4 -4 -3 -2 -2 -2 -1 -1 -1 -0 -2 -2 -1 -1 -1 -2 -2 -2 -2 -1 -1 -2 -2 -3 -3 -3 -3 -1 -1 -0 -1 -3 -3 -4 -3 -2 -3 -3 -2 -1 -0 -0 -1 -1 -1 -1 -2 -3 -3 -4
-4 -3 -3 -3 -3 -3 -2 -1 -1 -1 -2 -2 -3 -2 -1 -2 -3 -3 -3 -2 -2 -2 -2 -3 -3 -2 -1 -2 -3 -2 -2 -2 -4 -4 -4 -4 -3 -2 -2 -3 -1 -0 -0 -0 -1 -1 -2 -3 -4 -4 -4
-3 -2 -3 -4 -4 -3 -2 -2 -2 -2 -2 -3 -3 -3 -3 -4 -5 -4 -3 -2 -2 -2 -3 -2 -3 -2 -1 -0 -2 -2 -2 -2 -4 -5 -4 -4 -4 -3 -2 -1 0 1 2 2 1 -0 -2 -3 -4 -4 -3
-2 -2 -3 -3 -4 -4 -3 -3 -2 -2 -2 -3 -3 -4 -3 -4 -5 -5 -4 -3 -3 -3 -3 -2 -3 -2 -2 -1 -2 -3 -3 -4 -6 -6 -5 -5 -5 -3 -2 -0 2 2 3 3 3 2 1 -1 -2 -2 -0
-2 -3 -2 -3 -4 -4 -4 -4 -3 -3 -3 -3 -4 -4 -4 -5 -6 -5 -4 -5 -5 -4 -3 -3 -4 -4 -3 -2 -3 -5 -5 -6 -7 -7 -7 -5 -5 -3 -0 2 3 3 3 3 3 3 2 1 0 1 2
-2 -2 -2 -3 -3 -3 -4 -4 -4 -4 -4 -3 -3 -4 -5 -5 -6 -6 -5 -5 -5 -5 -4 -4 -5 -5 -5 -4 -5 -5 -6 -6 -6 -6 -7 -6 -5 -2 1 2 3 3 4 5 5 3 3 2 4 6 10
-2 -2 -2 -2 -3 -3 -3 -3 -4 -4 -4 -4 -3 -4 -5 -6 -6 -6 -5 -5 -5 -5 -4 -4 -5 -6 -5 -5 -5 -6 -6 -5 -5 -5 -6 -6 -4 -1 1 1 4 8 14 18 18 19 21 22 26 28 30
-1 -2 -2 -2 -3 -3 -3 -4 -4 -3 -3 -3 -3 -3 -4 -5 -5 -5 -5 -5 -5 -5 -5 -4 -5 -6 -5 -6 -7 -7 -5 -4 -4 -5 -6 -4 -1 1 1 3 10 19 26 30 30 31 33 35 37 40 41
-1 -1 -2 -2 -2 -2 -3 -4 -3 -2 -3 -3 -2 -2 -3 -4 -5 -5 -4 -4 -5 -6 -5 -5 -6 -6 -6 -6 -7 -8 -7 -5 -4 -4 -3 -1 1 2 4 13 22 29 33 34 37 38 39 40 42 45 46
-2 -1 -2 -2 -1 -2 -2 -2 -2 -3 -3 -2 -1 -1 -3 -3 -4 -5 -5 -6 -6 -7 -6 -6 -6 -7 -7 -6 -7 -8 -7 -6 -4 -2 -0 2 2 4 16 27 32 37 38 40 43 45 47 47 48 51 51
-2 -1 -1 -2 -1 -2 -2 -2 -3 -3 -2 -1 -1 -1 -2 -2 -4 -5 -5 -6 -6 -7 -6 -6 -7 -7 -7 -6 -7 -7 -7 -5 -2 1 3 3 5 18 28 34 37 43 44 46 48 51 52 54 55 57 57
-2 -2 -1 -1 -1 -2 -2 -3 -4 -3 -3 -1 -0 -1 -2 -4 -5 -6 -6 -6 -7 -7 -8 -7 -7 -7 -7 -7 -7 -6 -5 -2 1 4 5 10 24 32 33 37 42 48 51 52 54 55 57 60 63 64 63
-2 -2 -1 -2 -2 -2 -3 -3 -4 -3 -3 -2 -2 -3 -3 -4 -6 -7 -7 -7 -6 -6 -6 -5 -4 -4 -4 -5 -4 -3 -2 1 3 6 15 26 34 35 36 40 46 54 58 58 59 61 62 65 68 68 67
"""
TG = [[float(v) for v in row.split()] for row in TERRAIN.strip().split('\n')]


def ctx_z(x, y):
    i, j = max(0.0, min(49.999, (x + 300) / 12)), max(0.0, min(49.999, (y + 300) / 12))
    a, b_ = int(i), int(j)
    u, v = i - a, j - b_
    return ((TG[b_][a] * (1 - u) + TG[b_][a + 1] * u) * (1 - v) + (TG[b_ + 1][a] * (1 - u) + TG[b_ + 1][a + 1] * u) * v)


def boar(x, y, rz, s=1.0, z=None):
    with place((x, y, ground_z(x, y) if z is None else z), rz=rz):
        with scaled(s):
            hull('c_boar', [(sx * w, yy, zz) for sx in (-1, 1) for w, yy, zz in ((0.95, -1.7, 1.5), (0.85, 2.0, 1.5), (1.0, -1.5, 3.2), (0.75, 1.9, 2.8), (0.5, 2.5, 2.2))] + [(0, -1.2, 4.1), (0, 0.6, 3.6)])
            hull('c_boar', [(sx * w, yy, zz) for sx in (-1, 1) for w, yy, zz in ((0.75, -1.6, 1.7), (0.7, -1.6, 3.4), (0.55, -3.0, 1.6), (0.45, -2.9, 2.9))])
            hull('c_boar2', [(sx * w, yy, zz) for sx in (-1, 1) for w, yy, zz in ((0.45, -2.8, 1.5), (0.36, -2.8, 2.5), (0.3, -4.1, 1.35), (0.26, -4.1, 1.95))])
            hull('c_nos', [(sx * 0.3, -4.2, zz) for sx in (-1, 1) for zz in (1.35, 1.95)] + [(0, -4.1, 1.65), (0, -4.05, 1.4)])
            hull('c_boar2', [(sx * 0.16, yy, zz) for sx in (-1, 1) for yy, zz in ((-2.4, 3.2), (-1.2, 4.0), (1.4, 3.0))] + [(0, -2.0, 4.1), (0, -1.0, 4.75), (0, 0.4, 4.1)])
            for sx in (-1, 1):
                root([(sx * 0.32, -3.6, 1.5), (sx * 0.62, -3.95, 1.9), (sx * 0.6, -4.0, 2.55)], 0.13, 0.04, 'c_kiel', 4)
                hull('c_boar2', [(sx * 0.4, -2.3, 3.1), (sx * 0.75, -2.2, 3.1), (sx * 0.5, -2.0, 3.0), (sx * 0.72, -2.15, 3.9)])
                for yy in (-1.3, 1.7):
                    limb('c_boar2', (sx * 0.62, yy, 1.9), (sx * 0.62, yy - 0.1, 0), 0.38, 0.22, 5)


def crow(x, y, z, rz, s=1.0):
    with place((x, y, z), rz=rz):
        with scaled(s):
            hull('c_kruk', [(-0.35, 0, 0.7), (0.35, 0, 0.7), (0, -0.7, 1.2), (0, 0.9, 0.5), (0, -0.2, 0.3), (-0.3, -0.4, 1.1), (0.3, -0.4, 1.1), (0, 1.7, 0.35)])
            blob('c_kruk', (0, -0.75, 1.45), (0.3, 0.36, 0.3), 1, 8)
            hull('c_kruk', [(-0.1, -1.0, 1.45), (0.1, -1.0, 1.45), (0, -1.0, 1.6), (0, -1.55, 1.36)])


def context_scene():
    global G
    G = 'ctx'
    rr = random.Random(9)
    f = 6.0
    for i in range(-50, 50):
        for j in range(-50, 50):
            x, y = i * f, j * f
            c = [(x, y), (x + f, y), (x + f, y + f), (x, y + f)]
            if all(edge_k(px, py) < 0.985 for px, py in c):
                continue
            q = []
            for px, py in c:
                z = ctx_z(px, py)
                k = edge_k(px, py)
                if k < 1.3:
                    g = ground_z(px, py) if k < 1 else ground_z(px / k, CY + (py - CY) / k)
                    z += (min(g, 2) - 0.04 - z) * (1 - smooth((k - 1.0) / 0.3))
                    if k < 0.985:
                        z -= 1.5
                q.append((px, py, z))
            road = abs(x + f / 2) < 5 and y < 0
            face('c_road' if road else rr.choice(('c_g1', 'c_g2', 'c_g1', 'c_g3') if y < 90 else ('c_g1', 'c_g2')), q, (0, 0, 1))
    k = 0
    while k < 120:                          # the wood going on: plain oaks
        a, d = rr.uniform(0, math.tau), rr.uniform(82, 285)
        x, y = math.cos(a) * d, math.sin(a) * d
        if edge_k(x, y) < 1.22 or (y < -60 and abs(x) < 34 - y * 0.12):
            k += rr.random() < 0.1
            continue
        z, h = ctx_z(x, y), rr.uniform(20, 32)
        limb('c_trunk', (x, y, z - 1), (x, y, z + h * 0.55), 1.3, 0.8, 5)
        for q in range(4):
            aa, R = q * 2.1 + k, (0 if q == 3 else h * 0.2)
            lobe((x + R * math.cos(aa), y + R * math.sin(aa), z + h * (0.85 if q == 3 else 0.62 + 0.03 * q)), h * 0.25, h * 0.19, k * 5 + q, 7, (('c_leaf3', 'c_leaf', 'c_leaf2'), ('c_leaf', 'c_leaf', 'c_leaf2'))[k % 2])
        k += 1
    for k in range(14):
        x = -1700 + k * 260 + rr.uniform(-60, 60)
        cyl('c_far' if k % 2 else 'c_far2', (x, 1500 + rr.uniform(-150, 150), -40), rr.uniform(240, 380), rr.uniform(150, 270), 7, 0.0, (0, 0, k * 0.4))
    for k in range(26):                     # wooded hills between
        a = math.radians(-8 + 196 * k / 25)
        d = 520 + 160 * (k % 3)
        blob('c_leaf2' if k % 2 else 'c_leaf', (d * math.cos(a), d * math.sin(a), -12), (170, 120, rr.uniform(38, 75)), 30 + k, 26, (0, 0, a + 1.57))
    face('c_g1', [(2600 * math.cos(t), 2600 * math.sin(t), -14) for t in [math.tau * k / 24 for k in range(24)]], (0, 0, 1))
    with place((2.5, -45.0, 0), rz=0.1):
        for m in (-1, 1):
            boxr('c_man', min(m * 0.55, m * 0.05), max(m * 0.55, m * 0.05), -0.3, 0.3, 0, 2.2)
            boxr('c_man', min(m * 1.0, m * 0.68), max(m * 1.0, m * 0.68), -0.3, 0.3, 2.0, 3.9)
        boxr('c_man', -0.65, 0.65, -0.38, 0.38, 2.2, 4.0)
        box('c_man', (0, 0, 4.5), (0.8, 0.8, 1.0))
    boar(-6.5, -22.0, 0.5, 1.25)
    boar(8.0, -15.5, -0.8, 1.15)
    boar(29.5, -10.0, -1.2, 1.2, -1.5)
    boar(-20.5, -10.0, 0.9, 1.2)
    crow(-22, -1.5, 5.4, 0.6, 1.5)
    crow(19.2, -36, 8.9, -0.5, 1.5)
    crow(40, -42.3, 9.0, 0.9, 1.5)


HAZE = '#B9A690'


def material(name, haze=False):
    m = bpy.data.materials.get(name)
    if m is None:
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
    return m


def add_mist():
    """Render only (after the export): a thin golden haze by distance."""
    for m in bpy.data.materials:
        if not m.use_nodes or m.node_tree.nodes.get('haze'):
            continue
        nt = m.node_tree
        N, L = nt.nodes, nt.links
        out = next(n for n in N if n.type == 'OUTPUT_MATERIAL')
        bs = N['Principled BSDF']
        cam, geo, sep = N.new('ShaderNodeCameraData'), N.new('ShaderNodeNewGeometry'), N.new('ShaderNodeSeparateXYZ')
        L.new(geo.outputs['Position'], sep.inputs[0])

        def mth(op, a, b_=None):
            n = N.new('ShaderNodeMath')
            n.operation = op
            for i, v in enumerate((a, b_)):
                if v is None:
                    continue
                if isinstance(v, (int, float)):
                    n.inputs[i].default_value = v
                else:
                    L.new(v, n.inputs[i])
            return n.outputs[0]
        low = mth('EXPONENT', mth('MULTIPLY', mth('MAXIMUM', sep.outputs['Z'], 0.0), -0.16))
        dens = mth('ADD', mth('MULTIPLY', low, 0.0007), 0.0010)
        fac = mth('MINIMUM', mth('SUBTRACT', 1.0, mth('EXPONENT', mth('MULTIPLY', mth('MULTIPLY', cam.outputs['View Distance'], dens), -1.0))), 0.72)
        em = N.new('ShaderNodeEmission')
        em.name = 'haze'
        em.inputs['Color'].default_value = (*lin(HAZE), 1)
        em.inputs['Strength'].default_value = 0.5
        lp = N.new('ShaderNodeLightPath')
        mix = N.new('ShaderNodeMixShader')
        L.new(mth('MULTIPLY', fac, lp.outputs['Is Camera Ray']), mix.inputs[0])
        L.new(bs.outputs[0], mix.inputs[1])
        L.new(em.outputs[0], mix.inputs[2])
        L.new(mix.outputs[0], out.inputs['Surface'])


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
    name = (PREFIX if g != 'ctx' else 'ctx_') + g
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
    stops = [(0.0, '#E2B27C'), (0.05, '#CFA98A'), (0.17, '#8296B4'), (0.42, '#4A6A9C'), (1.0, '#2C4678')]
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
    sc.render.threads_mode = 'FIXED'
    sc.render.threads = 1
    sc.render.resolution_x, sc.render.resolution_y = 1280, 800
    sc.render.resolution_percentage = int(arg('--res', '100'))
    sc.view_settings.view_transform = 'AgX'
    sc.view_settings.look = 'AgX - Medium High Contrast'
    sc.view_settings.exposure = float(arg('--exposure', '0.45'))
    setup_world()
    for name, e, col, rot in (('sun', 4.6, (1.0, 0.76, 0.46), (49, 0, 25)), ('fill', 0.7, (0.55, 0.72, 1.0), (52, 0, -60))):
        L = bpy.data.lights.new(name, 'SUN')
        L.energy, L.color, L.angle = e, col, 0.05
        o = bpy.data.objects.new(name, L)
        o.rotation_euler = Euler([math.radians(v) for v in rot], 'XYZ')
        sc.collection.objects.link(o)
    for i, (p, wgt, col) in enumerate(LIGHTS):
        L = bpy.data.lights.new('pt%d' % i, 'POINT')
        L.energy, L.color, L.shadow_soft_size = wgt, col, 0.8
        o = bpy.data.objects.new('pt%d' % i, L)
        o.location = p
        sc.collection.objects.link(o)
    cam = bpy.data.objects.new('cam', bpy.data.cameras.new('cam'))
    sc.collection.objects.link(cam)
    sc.camera = cam
    shots = [
        ((6.0, -33.0, 18.0), (36.0, 5.0, 6.0), 21, 'PERSP'),         # (1) the wallow, the brook and the ring of roots
        ((-18.0, -122.0, 54.0), (1.0, 2.0, 21.5), 23.5, 'PERSP'),       # (2) hero: from above the approach
        ((-7.0, -30.0, 7.0), (-33.0, -9.0, 7.6), 20, 'PERSP'),        # (3) the glade: the den under the root plate
        ((1.0, -74.0, 5.6), (-1.5, 0.0, 21.0), 18, 'PERSP'),          # (4) player eye on the approach
        ((0.0, 0.0, 300.0), (0.0, 0.0001, 0.0), 0, 'ORTHO'),          # (5) top-down check: --shots 5 --out <dir>, not committed
    ]
    if arg('--dbg'):     # scratch close-up: --dbg x,y,z,tx,ty,tz,lens several with ';' (<ver>_dbgN.png)
        v = [[float(c) for c in q.split(',')] for q in arg('--dbg').split(';')]
        shots = [(tuple(q[0:3]), tuple(q[3:6]), q[6], 'PERSP') for q in v]
    only = [int(c) for c in arg('--shots', '1234')]
    for i, (loc, tgt, lens, kind) in enumerate(shots, 1):
        if i not in only:
            continue
        cam.location = loc
        look_at(cam, tgt)
        cam.data.type = kind
        if kind == 'ORTHO':
            cam.data.ortho_scale = 230.0
            cam.rotation_euler = (0, 0, 0)
        else:
            cam.data.lens = lens
        cam.data.clip_end = 4000
        out = arg('--out', HERE)
        sc.render.filepath = os.path.join(out, '%s_%s.png' % (VER, 'dbg%d' % i if arg('--dbg') else i))
        bpy.ops.render.render(write_still=True)
        print('RENDER', sc.render.filepath)


def main():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    ground()
    cliffs()
    knoll_oaks()
    grandfather()
    ways()
    den()
    water()
    churned()
    forester()
    small()
    sc = bpy.context.scene
    model = bpy.data.collections.new('debowy_las')
    sc.collection.children.link(model)
    objs = []
    for g in sorted(BM):
        o = build_group(g, BM[g], model)
        objs.append(o)
        print('  %-18s %6d tris  %2d mats' % (o.name, tris([o]), len(o.data.materials)))
    BM.clear()
    n = tris(objs)
    ref = marker(model)
    bpy.context.view_layer.update()
    vs = [(o.matrix_world @ v.co) for o in objs for v in o.data.vertices]
    print('TRIS', n, 'OBJECTS', len(objs), 'BBOX', [round(min(v[i] for v in vs), 1) for i in range(3)],
          [round(max(v[i] for v in vs), 1) for i in range(3)])
    print('LIGHTS', [tuple(round(c, 1) for c in p) for p, _, _ in LIGHTS])
    # the plaza and the way in are flat and empty; the arch and the ways up can be walked (nothing above them)
    dg = bpy.context.evaluated_depsgraph_get()

    def probe(name, pts, top, tol):
        bad = set()
        for x, y, z in pts:
            hit, loc, _, _, ob, _ = sc.ray_cast(dg, Vector((x, y, z + top)), Vector((0, 0, -1)))
            if not hit or abs(loc.z - z) > tol:
                bad.add((round(x), round(y), ob.name if ob else None, round(loc.z - z, 1)))
        print('OPEN', name, 'ok' if not bad else sorted(bad, key=str)[:14])
    probe('plaza', [(PLAZA[0] + r * math.cos(a), PLAZA[1] + r * math.sin(a), 0) for r in (0, 4, 8, 12, 15) for a in [i * math.tau / 24 for i in range(24)]], 14, 0.2)
    probe('way in', [(x, y, 0) for y in range(-64, -24, 2) for x in (-4, -2, 0, 2, 4)], 14, 0.2)
    probe('arch', [(OAK[0] + x, y, 0.1) for y in range(-8, 40, 2) for x in (-3, 0, 3)], 8.5, 0.6)
    for i, (kind, hw, P) in enumerate(WAYS):
        pts = []
        for a, b_ in zip(P, P[1:]):
            L = math.hypot(b_[0] - a[0], b_[1] - a[1])
            for t in [k / 8 for k in range(9)]:
                for o in (-1.2, 0, 1.2):
                    pts.append((a[0] + (b_[0] - a[0]) * t - (b_[1] - a[1]) / L * o, a[1] + (b_[1] - a[1]) * t + (b_[0] - a[0]) / L * o, a[2] + (b_[2] - a[2]) * t))
        probe('way %d %s' % (i, kind), pts, 8, 1.2)
    for o in objs + [ref]:
        o.select_set(True)
    bpy.context.view_layer.objects.active = objs[0]
    glb = os.path.join(arg('--out', HERE), VER + '.glb')
    bpy.ops.export_scene.gltf(filepath=glb, use_selection=True, export_yup=True, export_apply=True,
                              export_format='GLB', export_materials='EXPORT')
    print('GLB', glb, os.path.getsize(glb))
    if RENDER:
        context_scene()
        ctxc = bpy.data.collections.new('scena')
        sc.collection.children.link(ctxc)
        build_group('ctx', BM['ctx'], ctxc)
        add_mist()
        render_all()


main()
