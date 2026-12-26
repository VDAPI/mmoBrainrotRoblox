"""Dębowy Las: Ostoja Dzików v02 (swiat.debowy-las): the Old Oakwood of Szepczące Łąki (meadows_oldforest, 6-11), the
home of the boars.

v01's frame (the Grandfather Oak with its arch, brackets and owl's hole, the horseshoe of seven knolls walked all round,
the brook, the forester's pile) with the boars put first: the moss-grown Stone Boar standing over the wallow, the sett
under the root plate, bark rubbed smooth and scored, earth ripped up, hoof prints; a calm floor in close tones with one
soft-edged trodden way, crags in courses with mossy ledges, a fall that comes down into its pool, bluebells in drifts.

Units: 1 Blender unit = 1 stud. Origin = the middle of the wood at ground level; the approach from -Y. Blender Z up, the
GLB is Y up (game x, z, -y). One object per element group (dab_<group>), own material slots, object origin = bottom
centre; the 1-stud marker `world_old_oakwood_01__ref` at the origin.

    /tmp/bpyenv/bin/python build_v02.py [--ver v02] [--out dir]        (pictures: widoki_v02.py)
"""
import math
import os
import random
import sys

import bpy  # noqa: E402
import bmesh
import numpy as np
from mathutils import Euler, Matrix, Vector
from mathutils.geometry import delaunay_2d_cdt

argv = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else sys.argv[1:]


def arg(name, default=None):
    return argv[argv.index(name) + 1] if name in argv else default


HERE = os.path.dirname(os.path.abspath(__file__))
VER = arg('--ver', 'v02')
REF = 'world_old_oakwood_01'
PREFIX = 'dab_'

PAL = {
    # the floor: three close greens, the soft edge of the way, the way; earth and mud
    'trawa': '#6A853C', 'trawa2': '#728D41', 'trawa3': '#627C39', 'mech': '#73903A', 'mech2': '#617F36',
    'skraj': '#7B7F42', 'sciezka': '#8A7349', 'sciezka2': '#7E6843', 'sciolka': '#74763E',
    'ziemia': '#5E4832', 'ziemia2': '#6B5338', 'bloto': '#54412E', 'bloto2': '#483727', 'woda_b': '#5F4B34',
    'woda': '#4F7F7C', 'piana': '#D3E2DB',
    # warm grey field stone
    'skala': '#857E6E', 'skala2': '#6D6758', 'skala3': '#979080', 'szpara': '#4A463D', 'slad': '#68502F', 'slad_m': '#5A4530', 'slad_b': '#47372A', 'dzik1': '#6E6A5F', 'dzik2': '#565349', 'dzik3': '#827C6C',
    # oak
    'kora': '#7A6048', 'kora2': '#69523D', 'kora_z': '#54412F', 'kora_j': '#8C7256', 'dziupla': '#6E4E32', 'prochno': '#4F3724',
    'ciemny': '#1E1611', 'drewno_j': '#CDAE7E', 'otarte': '#A88862', 'korzen': '#7F664B', 'korzen2': '#6B553D',
    'lisc_j': '#A3B03B', 'lisc': '#7C9A36', 'lisc_d': '#58792F', 'zloty': '#C79C38',
    'paproc': '#668F42', 'paproc2': '#54803B', 'dzwonek': '#5F6CC9', 'dzwonek2': '#7F7BD6', 'lodyga': '#5B8340',
    # what the boars leave
    'zoladz': '#A9773A', 'miseczka': '#6E5236', 'huba': '#A66C3C', 'huba2': '#D9B67C', 'liscie': '#9C6D33', 'sloma': '#BFA05A', 'sloma2': '#A08346',
    'szczecina': '#33271F', 'kiel': '#D8CCAE', 'zywica': '#D98A2B',
    # the forester's things
    'zelazo': '#4A4A4E', 'ogien': '#FFB35C',
}
EMIT = {'ogien': 5.0}
ROUGH = {'woda': 0.12, 'woda_b': 0.16, 'bloto2': 0.45, 'zelazo': 0.45, 'zoladz': 0.45, 'zywica': 0.25, 'ogien': 0.4}
METAL = {'zelazo': 0.5}
ALLPAL = PAL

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
WALLOW = (35.0, -10.0, 15.0, 13.5)           # x, y, half axes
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
BROOK = [(43, 30, 1.0), (42.8, 21, 0.3), (45.0, 16, 0.05), (45.4, 11, -0.3), (43.2, 5.5, -0.65), (40, 0, -0.93)]
OUT = [(47, -13.5, -0.9), (55, -14, -1.3), (66, -13, -1.7)]
BOAR = (30.0, 9.0, -0.62, 1.04)             # the Stone Boar: its feet's middle, turn (it looks along -Y turned so), scale
POOL = (42.7, 21.6)
FX = 42.9                                   # the fall's middle
ELITE = (-1.0, -11.0, 19.0)
TRAILS = [(3.7, [(0, -72), (-0.9, -60), (0.7, -48), (-1.0, -37), (0.3, -26), (-1, -12), (-2, 0), (-2, 10), (-2, 38)]),
          (2.6, [(-4, -13), (-13, -15.5), (-22, -14.5), (-30, -12)]), (3.4, [(3, -10), (12, -9), (20, -8)]),
          (1.8, [(1, -50), (8, -53), (14, -54.5)]), (1.6, [(-1, -47), (-9, -48), (-16, -47)]), (1.4, [(2, -46), (11, -47.5), (19, -47)])]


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
        z *= smooth((math.hypot(x - 21, y + 55.5) - 9.5) / 4)       # the woodcutter's yard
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
    d = math.hypot(x - POOL[0], (y - POOL[1]) * 0.92)      # the pool under the fall
    if d < 8 and z < 9:
        z += min(0, -0.9 - z) * (1 - smooth((d - 4.0) / 2.8))
    if abs(x - FX) < 6.2 and 24 < y < 33:      # the niche cut back into the knoll
        z += min(0, -0.9 - z) * (1 - smooth((y - 30.8) / 1.8)) * (1 - smooth((abs(x - FX + 0.8) - 3.0) / 1.5))
    return z


def trod(x, y):
    """How trodden the floor is, 0..1, ragged at the edges: the way in and through the arch, the Elite's ground, the
    trails to the sett, the wallow, the woodpile and the walked root and log."""
    w = 1.0 * math.sin(x * 0.55 + y * 0.23) + 0.8 * math.sin(y * 0.61 - x * 0.34 + 2) + 0.5 * math.sin(x * 1.1 + 1) * math.cos(y * 0.9)
    k = 0.0
    for hw, P in TRAILS:
        k = max(k, 1 - smooth((path_d(x, y, [(*p, 0) for p in P])[0] - hw + 1.6 + 0.8 * w) / 4.0))
    k = max(k, 1 - smooth((math.hypot((x + 1) / 1.2, y + 11.5) - 7.0 + 1.5 * w) / 5.0))
    k = max(k, 1 - smooth((math.hypot(x - DEN[0] - 5, y - DEN[1] + 1) - 8.5 + w) / 4.0))
    return max(k, 1 - smooth((math.hypot(x - 15.5, y + 55) - 5.0 + w) / 3.5))


def level(fn, th, x0, x1, y0, y1, gap, ok=lambda x, y: True, st=1.0):
    """Points along fn == th: the floor's facets follow it, so that an edge reads as one soft line."""
    V, out = {}, []
    for i in range(int((x1 - x0) / st) + 1):
        for j in range(int((y1 - y0) / st) + 1):
            V[i, j] = fn(x0 + i * st, y0 + j * st)
    for (i, j), v in V.items():
        for di, dj in ((1, 0), (0, 1)):
            w = V.get((i + di, j + dj))
            if w is None or (v < th) == (w < th):
                continue
            t = (th - v) / (w - v)
            p = (x0 + (i + di * t) * st, y0 + (j + dj * t) * st)
            if ok(*p) and all((p[0] - q[0]) ** 2 + (p[1] - q[1]) ** 2 > gap * gap for q in out):
                out.append(p)
    return out


def flat(m, x, y, r, seed, dz=0.1, n=9, sq=0.75, a0=0.0):
    """A flat ragged patch (a puddle, a splash) just over the floor, where the floor is level."""
    rr = random.Random(seed)
    P = []
    for k in range(n):
        a = math.tau * k / n
        q = r * rr.uniform(0.72, 1.1)
        u, v = q * math.cos(a), q * sq * math.sin(a)
        P.append((x + u * math.cos(a0) - v * math.sin(a0), y + u * math.sin(a0) + v * math.cos(a0)))
    if m == 'woda_b':                       # water stands level, mud follows the floor
        z = max(gz(*p) for p in P + [(x, y)]) + dz
        face(m, [(*p, z) for p in P], (0, 0, 1))
        return
    c = Vector((x, y, gz(x, y) + dz))
    for k in range(n):
        a, b_ = P[k], P[(k + 1) % n]
        face(m, (c, (*a, gz(*a) + dz), (*b_, gz(*b_) + dz)), (0, 0, 1))


LAND = None


def gz(x, y):
    """The drawn floor (its facets), not the function under them."""
    h = LAND.ray_cast(Vector((x, y, 80)), Vector((0, 0, -1))) if LAND else (None,)
    return h[0].z if h[0] else ground_z(x, y)


def turf(m, ring, h=0.36, sink=0.35, drop=()):
    """A moss cap on a top `ring` (local points, counter-clockwise): a sloped edge and a lid, no underside; at `drop` the
    moss hangs down over the edge."""
    c = sum((Vector(p) for p in ring), Vector()) / len(ring)
    A = [c + (Vector(p) - c) * 1.05 + Vector((0, 0, -sink - (1.5 if k in drop else 0))) for k, p in enumerate(ring)]
    B = [c + (Vector(p) - c) * 0.86 + Vector((0, 0, h)) for p in ring]
    for k in range(len(ring)):
        j = (k + 1) % len(ring)
        q = (A[k] + A[j]) / 2 - c
        face(m, (A[k], A[j], B[j], B[k]), (q.x, q.y, 0.6))
    face(m, B, (0, 0, 1))


# ---------------------------------------------------------------- the sculptor (a distance field cut into facets)
def surface(f, lo, hi, res):
    """Naive surface nets of f(X, Y, Z) < 0 on a grid of `res`: (points, quads), the quads looking outwards."""
    ax = [np.arange(lo[i], hi[i] + res, res) for i in range(3)]
    V = f(*np.meshgrid(*ax, indexing='ij'))
    ins = V < 0
    nx, ny, nz = V.shape
    cs = [(a, b, c) for a in (0, 1) for b in (0, 1) for c in (0, 1)]
    corner = np.stack([ins[a:nx - 1 + a, b:ny - 1 + b, c:nz - 1 + c] for a, b, c in cs])
    act = corner.any(0) & ~corner.all(0)
    idx = -np.ones(act.shape, int)
    cells = np.argwhere(act)
    idx[act] = np.arange(len(cells))
    vals = np.stack([V[cells[:, 0] + a, cells[:, 1] + b, cells[:, 2] + c] for a, b, c in cs], 1)
    P, W = np.zeros((len(cells), 3)), np.zeros(len(cells))
    for i in range(8):
        for j in range(i + 1, 8):
            d = np.subtract(cs[j], cs[i])
            if abs(d).sum() != 1:
                continue
            va, vb = vals[:, i], vals[:, j]
            m = (va < 0) != (vb < 0)
            t = np.where(m, va / np.where(m, va - vb, 1), 0)
            P += np.where(m, 1.0, 0.0)[:, None] * (np.array(cs[i])[None] + t[:, None] * d[None])
            W += m
    P = np.array(lo) + (cells + P / W[:, None]) * res
    Q = []
    for axis in range(3):
        u, v = (axis + 1) % 3, (axis + 2) % 3
        s0, s1 = [slice(None)] * 3, [slice(None)] * 3
        s0[axis], s1[axis] = slice(0, -1), slice(1, None)
        e = ins[tuple(s0)] != ins[tuple(s1)]
        for p in np.argwhere(e):
            if p[u] < 1 or p[v] < 1 or p[u] >= V.shape[u] - 1 or p[v] >= V.shape[v] - 1:
                continue
            q = []
            for du, dv in ((-1, -1), (0, -1), (0, 0), (-1, 0)):
                c = p.copy()
                c[u] += du
                c[v] += dv
                q.append(idx[tuple(c)])
            Q.append(q if ins[tuple(p)] else q[::-1])
    return P, Q


def sculpt(f, lo, hi, res, want, paint):
    """Cut the field into about `want` facets; paint(middle, normal) -> material. Returns its BVH (local)."""
    from mathutils.bvhtree import BVHTree
    P, Q = surface(f, lo, hi, res)
    me = bpy.data.meshes.new('sculpt')
    me.from_pydata([tuple(p) for p in P], [], Q)
    ob = bpy.data.objects.new('sculpt', me)
    bpy.context.scene.collection.objects.link(ob)
    d = ob.modifiers.new('d', 'DECIMATE')
    d.ratio = min(1.0, want / (2 * len(Q)))
    ev = ob.evaluated_get(bpy.context.evaluated_depsgraph_get())
    m2 = ev.to_mesh()
    m2.calc_loop_triangles()
    vs = [v.co.copy() for v in m2.vertices]
    T = []
    for t in m2.loop_triangles:
        a, b, c = (vs[i] for i in t.vertices)
        n = (b - a).cross(c - a)
        if n.length < 1e-6:
            continue
        T.append(tuple(t.vertices))
        poly(paint((a + b + c) / 3, n.normalized()), [a, b, c])
    ev.to_mesh_clear()
    bpy.data.objects.remove(ob)
    return BVHTree.FromPolygons(vs, T)


def ell(X, Y, Z, c, r):
    k = np.sqrt(((X - c[0]) / r[0]) ** 2 + ((Y - c[1]) / r[1]) ** 2 + ((Z - c[2]) / r[2]) ** 2)
    return (k - 1) * min(r)


def cap(X, Y, Z, a, b, r1, r2):
    a, b = np.array(a, float), np.array(b, float)
    d = b - a
    t = np.clip(((X - a[0]) * d[0] + (Y - a[1]) * d[1] + (Z - a[2]) * d[2]) / (d @ d), 0, 1)
    return np.sqrt((X - a[0] - d[0] * t) ** 2 + (Y - a[1] - d[1] * t) ** 2 + (Z - a[2] - d[2] * t) ** 2) - (r1 + (r2 - r1) * t)


def su(a, b, k):
    h = np.clip(0.5 + 0.5 * (b - a) / k, 0, 1)
    return b * (1 - h) + a * h - k * h * (1 - h)


def curve(P, st=4):
    """A Catmull-Rom line through P, `st` steps a stretch."""
    P = [Vector(p) for p in P]
    Q = [P[0] * 2 - P[1]] + P + [P[-1] * 2 - P[-2]]
    out = []
    for i in range(1, len(Q) - 2):
        a, b, c, d = Q[i - 1:i + 3]
        for k in range(st):
            t = k / st
            out.append(0.5 * (2 * b + (c - a) * t + (2 * a - 5 * b + 4 * c - d) * t * t + (3 * b - a - 3 * c + d) * t ** 3))
    return out + [P[-1]]


def stem(m, P, r0, r1, n=4, st=2, end=None):
    """A round bent root, tusk or bough along P, tapering evenly: one closed skin, no joints."""
    Q = curve(P, st)
    K = len(Q) - 1
    side, R = None, []
    for i, p in enumerate(Q):
        d = (Q[min(i + 1, K)] - Q[max(i - 1, 0)]).normalized()
        side = d.orthogonal().normalized() if side is None else (side - d * side.dot(d)).normalized()
        up = d.cross(side)
        r = r0 + (r1 - r0) * (i / K) ** 0.9
        R.append([p + (side * math.cos(math.tau * k / n) + up * math.sin(math.tau * k / n)) * r for k in range(n)])
    for i in range(K):
        mm = m if isinstance(m, str) else m[i % len(m)]
        for k in range(n):
            j = (k + 1) % n
            q = (R[i][k], R[i][j], R[i + 1][j], R[i + 1][k])
            face(mm, q, sum(q, Vector()) / 4 - (Q[i] + Q[i + 1]) / 2)
    face(end or (m if isinstance(m, str) else m[0]), R[-1], Q[-1] - Q[-2])
    face(end or (m if isinstance(m, str) else m[0]), R[0], Q[0] - Q[1])


# ---------------------------------------------------------------- the Stone Boar over the wallow
def boar_stone():
    """A great boar cut from the field stone long ago, head low over the wallow: moss on its back, a mane of slabs, worn
    pale tusks, resin in its eyes, bristles cut into its flanks; the boars have rubbed its legs smooth."""
    global G
    G = 'dzik'
    bx, by, rz, sc = BOAR
    rr = random.Random(5)

    def f(X, Y, Z):
        x = np.abs(X)
        d = ell(x, Y, Z, (0, 2.6, 7.6), (4.3, 8.2, 4.3))
        d = su(d, ell(x, Y, Z, (0, -2.2, 9.0), (4.3, 5.0, 4.9)), 1.6)               # the high shoulders
        d = su(d, ell(x, Y, Z, (0, 7.4, 6.9), (3.9, 4.2, 4.2)), 1.2)
        d = su(d, cap(x, Y, Z, (0, -5.4, 8.2), (0, -9.4, 5.9), 3.5, 2.5), 1.4)      # skull, muzzle, snout
        d = su(d, cap(x, Y, Z, (0, -9.0, 5.7), (0, -14.0, 3.9), 2.0, 1.25), 0.7)
        d = np.minimum(d, np.maximum(cap(x, Y, Z, (0, -14.0, 3.9), (0, -14.9, 3.7), 1.6, 1.5), -(Y + 15.0)))
        d = su(d, cap(x, Y, Z, (0.6, -7.0, 4.9), (0.5, -11.8, 2.9), 1.7, 0.8), 0.5)     # the jaw
        d = su(d, ell(x, Y, Z, (2.1, -7.2, 5.4), (1.3, 1.9, 1.8)), 0.7)                 # jowls
        d = su(d, cap(x, Y, Z, (1.4, -6.9, 9.4), (2.0, -9.7, 7.9), 1.0, 0.75), 0.35)      # brows
        d = su(d, cap(x, Y, Z, (2.7, -2.6, 6.2), (3.0, -3.6, 2.6), 2.1, 1.25), 0.9)     # fore legs
        d = su(d, cap(x, Y, Z, (3.0, -3.6, 2.6), (3.0, -3.2, -0.5), 1.2, 1.35), 0.4)
        d = su(d, ell(x, Y, Z, (2.8, 7.2, 5.4), (2.0, 3.2, 3.4)), 0.9)                  # haunches
        d = su(d, cap(x, Y, Z, (3.0, 7.8, 3.6), (3.1, 9.3, 2.3), 1.6, 1.05), 0.6)
        d = su(d, cap(x, Y, Z, (3.1, 9.3, 2.3), (3.1, 8.4, -0.5), 1.05, 1.3), 0.4)
        return d

    def paint(c, n):
        k = math.sin(c.x * 0.8 + 1) + math.sin(c.y * 0.7 + c.z * 0.5) + rr.uniform(-0.5, 0.5)
        if c.y < -13.6 and n.y < -0.75:
            return 'dzik2'
        if n.z > 0.62 and c.y > -8 and k > -0.7:
            return 'mech2' if k > 0.5 else 'mech'
        if c.z < 1.2 or n.z < -0.5:
            return 'dzik2'
        if c.z < 3.6 and c.y < 0:
            return 'dzik3'
        if n.z > 0.35 and c.y > -5 and k > 0.55:
            return 'mech2'
        return 'dzik3' if k > 1.3 and c.z > 5 else 'dzik2' if k < -0.25 or c.z < 5.4 and c.y > -4 else 'dzik1'
    z0 = 0.55
    with place((bx, by, z0), rz=rz):
        with scaled(sc):
            T = sculpt(f, (-6, -16.6, -1.2), (6, 13, 15.4), 0.36, 1040, paint)

            def on(x, y, z, dx, dy=0.0, dz=0.0):
                h = T.ray_cast(Vector((x, y, z)), Vector((dx, dy, dz)).normalized())
                return (h[0], h[1]) if h[0] else (None, None)
            # the mane: slabs of slate set along the spine, highest over the shoulders
            for k in range(15):
                y = -7.6 + k * 1.15
                p, _ = on(0.0, y, 30, 0, 0, -1)
                h = (0.9, 1.5, 2.1, 2.5, 2.8, 2.7, 2.5, 2.2, 1.9, 1.7, 1.5, 1.3, 1.1, 1.0, 0.8)[k] * rr.uniform(0.88, 1.1)
                x = 0.32 * (-1) ** k
                hull('dzik2' if k % 3 else 'dzik1', [(x + sx * 0.34, y + yy, p.z - 0.5) for sx in (-1, 1) for yy in (-0.65, 0.95)] +
                     [(x * 0.6 + sx * 0.1, y + 0.9 + h * 0.45, p.z + h) for sx in (-1, 1)] + [(x, y + 1.5, p.z + h * 0.35)])
            for s in (-1, 1):
                # ears, tusks, eyes, nostrils
                hull('dzik2', [(s * 1.5, -5.6, 10.6), (s * 2.9, -5.2, 9.9), (s * 2.0, -4.6, 10.0), (s * 2.6, -6.0, 10.6), (s * 3.3, -4.2, 13.3)])
                stem('kiel', [(s * 1.05, -11.0, 3.2), (s * 2.3, -11.7, 3.7), (s * 3.05, -11.9, 5.4), (s * 2.75, -11.3, 7.5)], 0.62, 0.10, 5, 2)
                stem('kiel', [(s * 1.0, -12.4, 4.3), (s * 1.75, -12.8, 4.9), (s * 1.9, -12.6, 6.0)], 0.38, 0.09, 4, 2)
                o = Vector((s * 6.0, -13.6, 8.0))
                p, n = on(*o, *(Vector((s * 1.9, -8.7, 7.0)) - o))
                u = n.cross(Vector((0, 0, 1))).normalized()
                u = (u if u.y > 0 else -u) + Vector((0, 0, 0.25))
                v = n.cross(u).normalized()
                v = v if v.z > 0 else -v
                hull('ciemny', [p + u * a + v * b + n * c for a, b, c in ((-0.85, 0, 0.05), (0.8, 0.25, 0.05), (0, 0.62, 0.08), (0, -0.62, 0.08), (0, 0, -0.5))])
                hull('zywica', [p + u * a + v * b + n * c for a, b, c in ((-0.48, 0, 0.1), (0.48, 0.05, 0.1), (0, 0.38, 0.1), (0, -0.38, 0.1), (0, 0, 0.26), (0, 0, -0.3))])
                hull('ciemny', [(s * 0.62 + a, -15.03 - c, 3.85 + b) for a, b in ((-0.3, 0), (0.3, 0.1), (0, 0.42), (0, -0.36)) for c in (-0.2, 0.05)])
                # bristles cut into the flanks: slanting strokes on the shoulder and the haunch
                for k in range(13):
                    y = -3.4 + 1.25 * (k % 5) if k < 10 else 6.0 + 1.2 * (k - 10)
                    z = (9.6 - 1.9 * (k // 5) - 0.35 * (k % 5)) if k < 10 else 7.6
                    a, na = on(s * 9, y, z, -s)
                    b_, nb = on(s * 9, y + 1.5, z - 1.25, -s)
                    if a is None or b_ is None:
                        continue
                    w = Vector((0, 0.17, 0.2))
                    m = (a + b_) / 2 + (na + nb) * 0.02
                    q, nq = on(s * 9, m.y, m.z, -s)
                    face('dzik2', [a + na * 0.05, q + nq * 0.07 + w, b_ + nb * 0.05, q + nq * 0.07 - w], (s, 0, 0))
            # hooves cloven in the stone
            for s in (-1, 1):
                for y in (-3.4, 8.3):
                    for t in (-1, 1):
                        hull('dzik2', [(s * 3.05 + t * 0.62 + a * 0.55, y + b, z) for a, b, z in ((-1, -1.6, -0.6), (1, -1.6, -0.6), (-1, 1.0, -0.6), (1, 1.0, -0.6), (-0.8, -1.0, 1.0), (0.8, -1.0, 1.0), (-0.8, 0.8, 1.1), (0.8, 0.8, 1.1))])
    # the slab it stands on, broken, its edge in the mud; offerings of the wood round it (acorns, no more)
    with place((bx, by, 0), rz=rz):
        for k, (x, y, L, W, zt, a) in enumerate(((0.5, -3.6, 11.5, 7.5, 0.6, 0.06), (-0.5, 4.2, 10.5, 7.6, 0.72, -0.05), (0.4, 9.6, 8.6, 4.6, 0.5, 0.1))):
            q = random.Random(k)
            P = [(px * L / 2 * q.uniform(0.9, 1.08), py * W / 2 * q.uniform(0.9, 1.08)) for px, py in ((-1, -0.7), (-0.6, -1), (0.7, -1), (1, -0.5), (0.95, 0.8), (0.2, 1), (-0.9, 0.9))]
            hull('skala' if k % 2 else 'skala3', [(x + u * math.cos(a) - v * math.sin(a), y + u * math.sin(a) + v * math.cos(a), z) for u, v in P for z in (-2.6, zt - 0.3)] +
                 [(x + (u * math.cos(a) - v * math.sin(a)) * 0.95, y + (u * math.sin(a) + v * math.cos(a)) * 0.95, zt) for u, v in P], cut=True)


# ---------------------------------------------------------------- the ground
def ground():
    global G, LAND
    rr = random.Random(3)
    pts = [(edge_r(a) * math.cos(a), CY + edge_r(a) * math.sin(a)) for a in [math.tau * i / 72 for i in range(72)]]

    def ok(x, y):
        return edge_k(x, y) < 0.965 and ground_z(x, y) < 6
    rims = level(trod, 0.62, -62, 62, -66, 62, 2.0, ok) + level(trod, 0.25, -62, 62, -66, 62, 2.4, ok)
    rims += level(wallow_e, 1.0, 14, 56, -30, 12, 2.2, ok) + level(wallow_e, 0.62, 14, 56, -30, 12, 3.0, ok) + level(wallow_e, 1.2, 12, 58, -32, 14, 2.6, ok)
    rims += level(lambda x, y: path_d(x, y, BROOK)[0], 2.6, 30, 54, 1, 28, 2.4) + level(lambda x, y: path_d(x, y, OUT)[0], 2.8, 47, 66, -20, -8, 2.6, ok)
    rims += [(FX + dx, y) for y in (30.8, 32.6) for dx in (-6, -4, -2, 0, 2, 4, 6)]       # the fall's niche
    rims += level(lambda x, y: math.hypot(x - DEN[0] - 1, y - DEN[1]) + 0.9 * math.sin(3 * math.atan2(y - DEN[1], x - DEN[0]) + 1), 7.6, -46, -22, -22, 0, 2.0)
    fixed = []
    for p in pts + rims:
        if all((p[0] - q[0]) ** 2 + (p[1] - q[1]) ** 2 > 1.7 for q in fixed):
            fixed.append(p)
    pts = list(fixed)
    for i in range(-24, 25):
        for j in range(-26, 27):
            x = i * 3.5 + (j % 2) * 1.75 + rr.uniform(-0.6, 0.6)
            y = CY + j * 3.1 + rr.uniform(-0.55, 0.55)
            if edge_k(x, y) < 0.965 and all((x - a) ** 2 + (y - b) ** 2 > 4.0 for a, b in fixed):
                pts.append((x, y))
    v2, _, tr, *_ = delaunay_2d_cdt([Vector(p) for p in pts], [], [], 0, 1e-3)
    zs = [ground_z(p.x, p.y) for p in v2]
    allv, allt = [Vector((p.x, p.y, z)) for p, z in zip(v2, zs)], []
    for t in tr:
        P = [allv[i] for i in t]
        n = (P[1] - P[0]).cross(P[2] - P[0])
        if n.z < 0:
            P.reverse()
        c = (P[0] + P[1] + P[2]) / 3
        if n.length < 1e-3 or edge_k(c.x, c.y) > 1.0:
            continue
        allt.append(tuple(t))
        G = 'grunt_p' if c.y < CY else 'grunt_t'
        x, y = c.x, c.y
        slope = 1 - abs(n.normalized().z)
        e = wallow_e(x, y)
        w = trod(x, y)
        k = math.sin(x * 0.10 + 0.7) + math.sin(y * 0.115 - 0.4) + 0.5 * math.sin(x * 0.23 - y * 0.19) + rr.uniform(-0.3, 0.3)
        water = min(path_d(x, y, BROOK)[0], path_d(x, y, OUT)[0])
        if abs(x - FX) < 7 and 24.5 < y < 35 and c.z < 17:
            m = 'skala2'                      # wet rock in the fall's niche
        elif e < 1.0:
            m = 'bloto2' if e < 0.7 or k > 0.4 else 'bloto'
        elif e < 1.2 and c.z < 6:
            m = 'bloto' if k > -0.2 else 'ziemia'
        elif water < 2.6 and c.z < 8:
            m = 'skala2' if y > 25.5 else 'ziemia'
        elif ways_d(x, y, ('earth',)) < -0.6 and c.z > 8.5:
            m = 'sciezka2'
        elif slope > 0.42:
            m = 'skala2' if min(math.hypot(x - q[0], y - q[1]) - q[2] for q in KN) < 8 or x > 30 or k > 0.5 else 'ziemia2'
        elif slope > 0.2:
            m = 'trawa3' if k > -0.6 else 'sciolka'
        elif math.hypot(x - DEN[0] - 1, y - DEN[1]) + 0.9 * math.sin(3 * math.atan2(y - DEN[1], x - DEN[0]) + 1) < 7.6:
            m = 'ziemia' if k > 0.2 else 'ziemia2'
        elif w > 0.62:
            m = 'sciezka2' if k > 0.55 else 'sciezka'
        elif w > 0.25:
            m = 'skraj'
        elif math.hypot(x - OAK[0], y - OAK[1]) < 25 and k > 0.2:
            m = 'sciolka'                     # last year's leaves under the great crown
        else:
            m = 'trawa2' if k > 0.7 else 'trawa' if k > -0.8 else 'trawa3'
        face(m, P, (0, 0, 1))
    from mathutils.bvhtree import BVHTree
    LAND = BVHTree.FromPolygons(allv, allt)
    G = 'grunt_t'                           # a skirt going down into the terrain
    n = 72
    for i in range(n):
        a0, a1 = math.tau * i / n, math.tau * (i + 1) / n
        P = [(edge_r(a) * math.cos(a), CY + edge_r(a) * math.sin(a)) for a in (a0, a1)]
        z = [ground_z(*p) for p in P]
        face('skala2' if max(z) > 2.0 else 'ziemia', [(*P[0], z[0]), (*P[1], z[1]), (*P[1], -5), (*P[0], -5)], (math.cos(a0), math.sin(a0), 0))


# ---------------------------------------------------------------- the knolls' cliffs
def block(x, y, zt, zb, L, W, rz, seed, moss=True):
    """A weathered crag: one to three courses, each set back from the one under it, corners broken off, moss on the top
    and on some of the ledges. Local +Y looks into the knoll."""
    rr = random.Random(seed)
    H = zt - zb
    prof = [(-1, -0.45), (-0.62, -0.95), (0.35, -1), (0.92, -0.7), (1, 0.4), (0.4, 1), (-0.75, 0.9)]
    n = 1 if H < 6.5 else 2 if H < 14.5 or G == 'klify_t' else 3
    cuts = [0.0] + sorted(rr.uniform(0.86, 1.14) * (k + 1) / n for k in range(n - 1)) + [1.0]
    tone = [('skala2', 'skala', 'skala3'), ('skala', 'skala', 'skala2'), ('skala2', 'skala3', 'skala')][seed % 3]
    with place((x, y, 0), rz=rz):
        sx = sy = 0.0
        size = 1.12
        for c in range(n):
            lo, hi = zb + H * cuts[c], zb + H * cuts[c + 1]
            P = [(px * L / 2 * size * rr.uniform(0.86, 1.08) + sx, py * W / 2 * size * rr.uniform(0.86, 1.08) + sy) for px, py in prof]
            last = c == n - 1
            h = hi - lo
            tx, ty = rr.uniform(-0.07, 0.07), rr.uniform(-0.02, 0.10)
            hurt = {rr.randrange(4): rr.uniform(0.18, 0.5), rr.randrange(7): rr.uniform(0.1, 0.3)}
            T = []
            for k, (px, py) in enumerate(P):
                t = rr.uniform(0.80, 0.93)
                T.append((sx + (px - sx) * t, sy + (py - sy) * t, hi + tx * (px - sx) + ty * (py - sy) - (0 if last else 0.2)))
            S = [(px * 1.0, py * 1.0, hi - min(3.5, h * hurt.get(k, 0.06)) - 0.35) for k, (px, py) in enumerate(P)]
            m = tone[c + 3 - n] if n > 1 else tone[1]
            hull(m, [(px, py, lo - (0.0 if c == 0 else 0.7)) for px, py in P] + S + T)
            if last and moss:
                turf(('mech', 'mech2')[seed % 2], T, 0.34, 0.3, (rr.randrange(4),) if rr.random() < 0.6 else ())
            elif not last and rr.random() < (0.45 if G != 'klify_t' else 0.25):      # moss on the ledge's outer half
                turf(('mech2', 'mech')[seed % 2], [Vector(T[k]) + Vector((0, 0.15, 0.0)) for k in (0, 1, 2, 3)] + [Vector(T[3]).lerp(Vector(T[5]), 0.5), Vector(T[0]).lerp(Vector(T[6]), 0.6)], 0.22, 0.3)
            sy += rr.uniform(0.4, 1.1) * W / 6.5
            sx += rr.uniform(-0.7, 0.7)
            size *= rr.uniform(0.78, 0.92)
def cracks(n, seed):
    """Weather in the crags' big faces: thin dark clefts running down from an edge, forked, on the faces as they stand."""
    from mathutils.bvhtree import BVHTree
    rr = random.Random(seed)
    V, F, big = [], [], []
    for m, b in BM[G].items():
        b.normal_update()
        for f in b.faces:
            F.append(list(range(len(V), len(V) + len(f.verts))))
            V += [v.co.copy() for v in f.verts]
            if m.startswith('skala') and abs(f.normal.z) < 0.35 and f.calc_area() > 16:
                big.append((f.normal.copy(), [v.co.copy() for v in f.verts]))
    T = BVHTree.FromPolygons(V, F)
    rr.shuffle(big)
    done = 0
    for nrm, P in big:
        if done >= n:
            break
        c = sum(P, Vector()) / len(P)
        top = max(P, key=lambda p: p.z)
        up = Vector((0, 0, 1)) - nrm * nrm.z
        side = nrm.cross(up).normalized()
        a = c.lerp(top, 0.8)
        h = T.ray_cast(c + nrm * 6, -nrm)
        if not h[0] or (h[0] - c).length > 0.1:         # another crag stands before it
            continue
        L = (max(p.z for p in P) - min(p.z for p in P)) * rr.uniform(0.4, 0.62)
        pts, x = [], 0.0
        for t in (0, 0.3, 0.62, 1.0):
            pts.append(a + side * x - up * L * t + nrm * 0.05)
            x += rr.uniform(0.25, 0.6) * (1 if rr.random() < 0.7 else -1)
        W = (0.05, 0.11, 0.07, 0.0)
        for i in range(3):
            q = [pts[i] - side * W[i], pts[i] + side * W[i], pts[i + 1] + side * W[i + 1]] + ([pts[i + 1] - side * W[i + 1]] if i < 2 else [])
            face('szpara', q, nrm)
        q = pts[1] + side * (0.9 if x > 0 else -0.9) * rr.uniform(0.7, 1.2) - up * L * 0.24
        face('szpara', (pts[1], pts[1] - up * 0.18, q), nrm)
        done += 1


def cliffs():
    global G
    rr = random.Random(17)
    n = 0
    for ki, (kx, ky, r, h) in enumerate(KN):
        G = ('klify_l', 'klify_l', 'klify_t', 'klify_t', 'klify_p', 'klify_p', 'klify_p')[ki]
        tiers = [(1.0, 0.6)] if h < 9.5 else [(1.0, 0.4), (0.52, 4.6)] if h < 18 else [(1.0, 0.2), (0.66, 4.0), (0.32, 7.2)]
        for ti, (f, off) in enumerate(tiers):
            R = r + off
            cnt = max(5, int(math.tau * R / ((9.2 if ti == 0 else 10.5) * (1.12 if G == 'klify_t' else 1))))
            a0 = rr.uniform(0, 1)
            for k in range(cnt):
                a = a0 + math.tau * (k + rr.uniform(-0.2, 0.2)) / cnt
                q = R + rr.uniform(-0.7, 0.8)
                x, y = kx + q * math.cos(a), ky + q * math.sin(a)
                n += 1
                zt = h * f + (rr.uniform(-0.3, 0.6) if ti == 0 else rr.uniform(-2.4, 2.0))
                wd = ways_d(x, y)
                near = min((path_d(x, y, P) for _, _, P in WAYS), key=lambda t: t[0])
                if wd < 3.6 and zt > near[1] - 2.2:            # never higher than the way it carries
                    zt = near[1] - 2.6
                if ti == 0 and h > 18 and rr.random() < 0.3 and wd > 6:
                    zt += rr.uniform(1.5, 3.2)                 # a few crests over the top
                zb = min(ground_z(x + math.cos(a + d) * e, y + math.sin(a + d) * e) for d, e in ((0, 0), (0, 3.5), (1.1, 5), (-1.1, 5))) - 0.8
                if edge_k(x, y) > 0.9:
                    zb = min(zb, -2.0)                          # the outer ones stand on the meadow
                if zt - zb < 1.8 or edge_k(x, y) > (1.03 if ki in (3, 5) and ti == 0 else 0.985) or rr.random() < 0.1 * ti * (2.2 if G == 'klify_t' else 1):
                    continue
                if path_d(x, y, BROOK)[0] < 5.4 or way_free(x, y, 4) or wallow_e(x, y) < 1.3 or math.hypot(x - BOAR[0], y - BOAR[1]) < 12 or abs(x - OAK[0]) < 11.5 and y < 44:
                    continue
                block(x, y, zt, max(zb, zt - 27), rr.uniform(9.5, 13) * (1.1 if G == 'klify_t' else 1), rr.uniform(6.0, 8.0), a + math.pi / 2 + rr.uniform(-0.18, 0.18), 200 + n, ti == 0 or n % 2 == 0)
    for k, (x, y, zt, a) in enumerate(((-58.5, -21, 9.2, 1.9), (-59.5, -9, 13.2, 1.7), (-47.5, -16.5, 10.4, -1.55), (-46.8, -6.5, 13.0, -1.6), (60.5, 17, 11.5, 1.6), (59.5, 26, 15.0, 2.0),
                                       (51.0, 14.5, 9.6, -1.75), (50.6, 22.8, 13.4, -1.45))):
        G = 'klify_l' if x < 0 else 'klify_p'       # rock under the two earth ridges
        block(x, y, zt, -1, 11.5, 5.5, a, 360 + k, k % 2 == 0)
    G = 'klify_p'                           # the fall's niche: two cheeks, the wet dark wall between them
    for sx, zt in ((-1, 20.6), (1, 19.4)):
        block(42.9 + sx * 6.6, 28.9, zt, -1, 6.6, 6.6, -0.12 * sx, 340 + sx, True)
    hull('skala2', [(x, y, z) for x in (38, 48) for y in (29.6, 34) for z in (-1, 9)] + [(x, y, 17.75) for x in (38.4, 47.6) for y in (30.3, 34)] + [(43, 29.2, 13), (41, 29.0, 5)])
    for g in ('klify_l', 'klify_p', 'klify_t'):
        G = g
        cracks(14 if g != 'klify_t' else 10, len(g) + ord(g[-1]))
    G = 'glazy'
    for i, (x, y, r) in enumerate(((-19, 3, 2.3), (-21.5, 6.5, 1.5), (20, 34, 2.8), (23, 37, 1.8), (24.5, 21.5, 1.6), (-30, 25, 2.6), (-15, 41, 1.9),
                                   (-24, -61, 1.6), (-28, -57, 2.4), (-31.5, -55, 1.4), (-59, -16, 1.8), (62, -20, 1.6), (49, 5.5, 2.1), (-36, -31, 2.0), (39.5, -31, 2.4), (43, -28.5, 1.4), (-40, -23, 2.2), (-42.5, -1.5, 1.7))):
        z = ground_z(x, y)
        q = random.Random(460 + i)
        a = q.uniform(0, 3)
        rock(('skala', 'skala3', 'skala2')[i % 3], (x, y, z + r * 0.2), (r * 1.15, r * 0.85, r * 0.8), 460 + i, 13)
        if r > 1.7:
            rock('mech2' if i % 2 else 'mech', (x, y, z + r * 0.68), (r * 0.82, r * 0.62, r * 0.36), 480 + i, 10)


# ---------------------------------------------------------------- wood
def tube(path, radii, n, seed, mats=('kora', 'kora2', 'kora_z'), ridge=0.09, squash=0.0, caps=None, low=None):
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
            mt = (low or {}).get(i, mats)
            m = mt[2] if k % 2 == 0 and rr.random() < 0.55 else mt[rr.randrange(2)]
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
    """Tusk marks: pairs of short curved upward gouges of pale wood, laid on the trunk as it stands (group G)."""
    from mathutils.bvhtree import BVHTree
    rr = random.Random(seed)
    V, F = [], []
    for m, b in BM[G].items():
        if m == 'drewno_j':
            continue
        for f in b.faces:
            c = f.calc_center_median()
            if math.hypot(c.x - x, c.y - y) < r * 3 + 4 and c.z < z + 8:
                F.append(list(range(len(V), len(V) + len(f.verts))))
                V += [v.co.copy() for v in f.verts]
    T = BVHTree.FromPolygons(V, F)

    def on(a, h):
        o = Vector((math.cos(a), math.sin(a), 0))
        q = T.ray_cast(Vector((x, y, h)) + o * (r * 2 + 3), -o)
        return q[0] + o * 0.1 if q[0] else Vector((x, y, h)) + o * r
    for k in range(n):
        ak = a0 + (k - (n - 1) / 2) * 0.75 + rr.uniform(-0.1, 0.1)
        zz, l_ = z + rr.uniform(-0.5, 0.5), L * rr.uniform(0.8, 1.1)
        for s in (-1, 1):
            m, W = [], (0.03, 0.15, 0.12, 0.0)
            for t, w in zip((0.0, 0.35, 0.7, 1.0), W):
                a = ak + s * (0.2 + 0.24 * t * t) / max(0.7, r) + 0.12 * t
                m.append((on(a - w / r, zz + l_ * (t - 0.5)), on(a + w / r, zz + l_ * (t - 0.5))))
            o = (math.cos(ak), math.sin(ak), 0)
            for i in range(3):
                face('drewno_j', (m[i][0], m[i][1], m[i + 1][1], m[i + 1][0]) if i < 2 else (m[2][0], m[2][1], m[3][0]), o)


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
        while L > r * 1.4 and ground_z(x + math.cos(a) * (L + 1.2), y + math.sin(a) * (L + 1.2)) < z - 0.5:       # (it stays on the knoll's top)
            L -= 0.25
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
        lobe(e + Vector((0, 0, h * 0.03)), h * rr.uniform(0.18, 0.21), h * 0.165, seed * 7 + k, 7, TONES[(tone + (k == 3)) % 4])
    lobe(top + Vector((bend[0] * 0.2, bend[1] * 0.2, h * 0.34)), h * 0.20, h * 0.18, seed * 7 + 9, 8, TONES[tone])
    if score is not None:
        scores(x + bend[0] * 0.1, y + bend[1] * 0.1, r * 1.12, z + h * 0.09 + 0.4, score, seed, 3, 2.4)


def knoll_oaks():
    global G
    for i, (x, y, z, h, seed, tone, bend, score) in enumerate((
            (-51.5, -40.5, 9, 35, 11, 0, (-1.5, -2.0), -0.3), (-56, 11, 17, 36, 12, 1, (-3.0, 1.0), -0.6), (-36, 51, 25, 35, 13, 3, (-2, 3), None),
            (8, 58.5, 31, 34, 14, 0, (2, 2), None), (46.5, 42.5, 20, 38, 15, 2, (3, 2.5), -2.2), (55, -43.5, 11, 33, 16, 3, (2.5, -2.5), 2.6))):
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
                rub = c.y < oy - 3 and 1.0 < c.z < 6.5 and rr.random() < 0.75
                face('otarte' if rub and k % 2 else 'kora_j' if rub else bk(k), q, (c.x - ox, c.y - oy, 0.3))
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
            # the front pair rubbed smooth by backs, muddy at the foot
            tube(P, [2.3, 1.7, 1.5, 1.3, 0.8], 3, 60 + s + 2 * f, ('korzen', 'kora', 'korzen2'), low={0: ('korzen2', 'korzen', 'bloto2'), 1: ('otarte', 'kora_j', 'korzen')} if f < 0 else None)
            if f < 0:
                scores(P[1][0], P[1][1], 1.75, 5.6, -math.pi / 2 + s * 0.25, 64 + s, 3, 3.6)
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
            lobe((ox + q * 1.12 * math.cos(a), oy + q * sq * math.sin(a), z + rr.uniform(-2.0, 2.0)), r * rr.uniform(0.9, 1.1), h, 700 + n, 9, TONES[t])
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
    for k, (a, z, w, h) in enumerate(()):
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
            for sd in (-1, 1):                      # lesser roots grown along its flanks
                line = []
                for k, (x, y, z) in enumerate(Q):
                    dd = (Vector(Q[min(k + 1, len(Q) - 1)]) - Vector(Q[max(k - 1, 0)]))
                    v = Vector((-dd.y, dd.x, 0)).normalized() * sd * (rad[k] * (0.93 + 0.12 * math.sin(k * 2.1 + i + sd)))
                    line.append((x + v.x, y + v.y, z - 0.35 + 0.3 * math.sin(k * 1.7 + sd + i)))
                stem(('korzen2', 'kora'), line, 0.75, 0.4, 5, 1)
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
                o = a + s * sd * hw * 0.55 + Vector((0, 0, -hw * 0.6))
                if a.z - gz < 9:                # a side root that reaches the ground
                    stem('korzen2', [o, a + s * sd * hw * 1.3 + Vector((0, 0, -hw * 0.75)), a.lerp(e, 0.8) + Vector((0, 0, (gz - a.z) * 0.45)), Vector((e.x, e.y, gz - 0.6))], 0.8, 0.3, 5, 1)
                else:                           # one that hangs and curls
                    stem('korzen2', [o, a + s * sd * hw * 1.25 + Vector((0, 0, -hw * 0.8)), a + s * sd * hw * 1.45 + d * 1.2 + Vector((0, 0, -hw * 1.9))], 0.6, 0.12, 5, 1)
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
    """The sett: the plate of earth torn up with the fallen oak's roots, a deep dark hollow under it, one great root bowed
    over its mouth, straw and husks trodden into the doorstep, bristles left on every root."""
    global G
    rr = random.Random(77)
    with place((DEN[0], DEN[1], 0), rz=DEN[2]):         # local +X = the open side, towards the glade
        G = 'nora'
        A = [math.radians(t) for t in (0, 22, 46, 74, 104, 132, 158, 180)]
        prof = [(9.8 * math.cos(a) * rr.uniform(0.94, 1.06), 12.8 * math.sin(a) * rr.uniform(0.94, 1.06) + 1.0) for a in A]
        arch = [(4.6 * math.cos(a), 6.0 * math.sin(a)) for a in A]
        for i in range(7):                              # wedges round the mouth of the den
            (y0, z0), (y1, z1) = prof[i], prof[i + 1]
            (u0, w0), (u1, w1) = arch[i], arch[i + 1]
            lean = 0.16
            pts = []
            for (yy, zz, xf) in ((y0, z0, 0.6), (y1, z1, 0.6), (u0, w0, 1.8), (u1, w1, 1.8), ((y0 + u0) / 2, (z0 + w0) / 2, 2.6), ((y1 + u1) / 2, (z1 + w1) / 2, 2.6)):
                pts += [(xf + lean * zz, yy, zz - 0.8 * (zz < 1.5)), (-2.4 + lean * zz * 0.5, yy * 0.95, zz * 0.95 - 0.8 * (zz < 1.5))]
            hull(('ziemia', 'ziemia2', 'bloto')[i % 3], pts)
        # the hollow going back under the trunk: dark walls, a black end
        for sy in (-1, 1):
            hull('prochno', [(xx, sy * yy, zz) for xx, yy, zz in ((-2, 4.6, -0.6), (-2, 7.0, -0.6), (-9, 1.6, -0.6), (-9.5, 5.4, -0.6), (-2, 4.2, 4.0), (-2, 7.0, 5.6), (-9, 1.6, 3.6), (-9.5, 5.0, 4.0))])
        hull('prochno', [(xx, yy, zz) for xx, zz in ((-1.6, 5.6), (-9.5, 3.4), (-1.6, 7.6), (-9.5, 5.8)) for yy in (-6.4, 6.4)])
        hull('ciemny', [(-7.2, yy, zz) for yy in (-3.6, 3.6) for zz in (-0.4, 4.4)] + [(-8.8, yy, zz) for yy in (-3, 3) for zz in (-0.4, 3.8)])
        # the bed: a low nest of straw, a hollow pressed in its middle, straws sticking out over the doorstep
        n = 11
        rim = [(-2.6 + 4.0 * math.cos(t) * rr.uniform(0.9, 1.1), 3.3 * math.sin(t) * rr.uniform(0.9, 1.1)) for t in [math.tau * k / n for k in range(n)]]
        z = max(ground_z(*(XF @ Vector((x, y, 0))).xy) for x, y in rim)
        H_ = [rr.uniform(0.28, 0.6) for _ in range(n)]
        for k in range(n):
            j = (k + 1) % n
            a, b_ = rim[k], rim[j]

            def q(p, f, h):
                return (-2.6 + (p[0] + 2.6) * f, p[1] * f, z + h)
            face('sloma2' if k % 3 == 0 else 'sloma', (q(a, 1, -0.35), q(b_, 1, -0.35), q(b_, 0.82, H_[j]), q(a, 0.82, H_[k])), (a[0] + 2.6, a[1], 1))
            face('sloma2' if k % 2 else 'sloma', (q(a, 0.82, H_[k]), q(b_, 0.82, H_[j]), q(b_, 0.4, 0.12), q(a, 0.4, 0.12)), (0, 0, 1))
        face('sloma2', [(-2.6 + (p[0] + 2.6) * 0.4, p[1] * 0.4, z + 0.12) for p in rim], (0, 0, 1))
        for k in range(26):
            a = rr.uniform(-1.5, 1.5) if k < 18 else rr.uniform(0, 6)
            p = Vector((-2.6 + 3.5 * math.cos(a), 2.9 * math.sin(a), z + 0.3))
            d = Vector((math.cos(a + rr.uniform(-0.7, 0.7)), math.sin(a + rr.uniform(-0.7, 0.7)), rr.uniform(-0.05, 0.3))) * rr.uniform(1.2, 2.2)
            s = Vector((-d.y, d.x, 0)).normalized() * 0.09
            face('sloma', (p - s, p + s, p + d), (0, 0, 1))
        # the roots: one bowed right over the mouth, the rest thrown out like a mane round the plate; each one skin
        bow = [(3.4, -6.4, -0.8), (3.6, -5.6, 3.6), (3.5, -3.0, 6.9), (3.6, 0.6, 7.7), (3.5, 3.9, 6.6), (3.7, 5.7, 3.4), (3.6, 6.6, -0.8)]
        stem(('korzen', 'korzen2'), bow, 1.15, 0.95, 6, 2)
        T = (12, 34, 56, 78, 101, 124, 147, 168)
        for k, t in enumerate(T):
            a = math.radians(t + rr.uniform(-4, 4))
            L = (6.0, 8.2, 7.0, 9.0, 7.4, 9.2, 7.6, 6.2)[k]
            ca, sa = math.cos(a), math.sin(a)
            cv = -0.30 if a < math.pi / 2 else 0.30
            P = []
            for q_, xf in ((0.0, 1.0), (0.35, 2.7), (0.7, 3.2), (1.0, 2.2 + (k % 3) * 1.1)):
                aa = a + cv * q_ * q_ * 1.3
                rad = 6.2 + L * q_
                P.append((xf + 0.16 * (1 + rad * math.sin(aa)), rad * math.cos(aa), max(-0.6, 1.4 + rad * 0.98 * math.sin(aa) - 1.6 * q_ * q_)))
            stem(('korzen', 'korzen2') if k % 2 else ('korzen2', 'korzen'), P, (1.25, 0.95, 1.1)[k % 3], 0.2, 5, 2)
            m = Vector(P[2])
            d = (Vector(P[3]) - Vector(P[1])).normalized()
            up = Vector((0.7, 0.0, 0.8 if k % 2 else -0.5))
            stem('korzen2', [m - d * 0.4, m + d * 1.3 + up * 0.8, m + d * 2.9 + up * 1.9], 0.42, 0.09, 4, 1)
        for y, z0, z1 in ((-3.3, 6.6, 3.3), (-1.3, 7.2, 4.9), (2.5, 7.0, 4.1), (3.9, 6.0, 2.9)):      # rootlets over the mouth
            stem('korzen', [(3.6, y, z0), (4.0, y * 1.05, (z0 + z1) / 2), (3.7, y * 1.02 + 0.3, z1)], 0.24, 0.05, 3, 1)
        for k, (y, z) in enumerate(((-7.0, 4.6), (7.2, 5.4), (3.2, 10.0), (-3.0, 9.6), (-8.2, 1.4), (8.4, 1.6))):  # stones held in the earth
            rock('skala' if k % 2 else 'skala2', (2.0 + 0.16 * z, y, z), (0.9, 1.3, 1.1), 90 + k, 9)
        for k in range(5):
            a = math.radians(24 + 33 * k)
            y, z = 9.0 * math.cos(a), 12.4 * math.sin(a) + 1.4
            hull('mech' if k % 2 else 'mech2', [(xx + 0.13 * z, y + dy, z + dz) for xx in (-2.6, 0.9) for dy, dz in ((-2.6, -0.7), (2.6, -0.7), (-1.5, 0.7), (1.5, 0.6))])
        # tufts of bristle caught on the bow where backs scrape under it
        for k, i in enumerate((1.2, 1.7, 2.3, 3.0, 3.6, 4.2, 4.7)):
            a = Vector(bow[int(i)]).lerp(Vector(bow[int(i) + 1]), i % 1)
            for t in range(3):
                p = a + Vector((0.95, rr.uniform(-0.5, 0.5), rr.uniform(-0.6, 0.1)))
                d = Vector((rr.uniform(0.3, 0.7), rr.uniform(-0.4, 0.4), -rr.uniform(0.7, 1.2)))
                face('szczecina', (p + Vector((0, -0.12, 0)), p + Vector((0, 0.12, 0)), p + d), (1, 0, 0.3))
    # its trunk behind, running up onto the knoll of the second oak
    c, s = math.cos(DEN[2]), math.sin(DEN[2])
    G = 'klody'
    log((DEN[0] - 2 * c, DEN[1] - 2 * s, 11.4), (DEN[0] - 23 * c + 1, DEN[1] - 23 * s + 1, 13.2), 3.3, 2.5, 640, 0.75, 3)


# ---------------------------------------------------------------- the wallow, the brook, the churned earth
def water():
    global G
    G = 'woda'
    n = 30
    P = []
    for i in range(n):
        a = math.tau * i / n
        k = (1 + 0.09 * math.sin(3 * a + 1) + 0.05 * math.sin(5 * a)) * 0.95
        P.append(Vector((WALLOW[0] + WALLOW[2] * k * math.cos(a), WALLOW[1] + WALLOW[3] * k * math.sin(a), -0.95)))
    face('woda_b', P, (0, 0, 1))
    G = 'ryjowisko'
    for i, (px, py, r) in enumerate(((28.5, -14, 2.8), (39.5, -6.5, 2.4), (33.5, -4, 1.7), (37.5, -17, 2.0))):       # banks of mud where the boars roll
        rock('bloto', (px, py, -1.35), (r * 1.35, r * 1.0, 0.85), 80 + i, 13)
        rock('bloto2', (px + r * 0.5, py + r * 0.55, -1.3), (r * 0.7, r * 0.5, 0.75), 180 + i, 10)
    G = 'woda'

    def ribbon(Q, w, m, out=(0, -0.3, 1)):
        L, R = [], []
        for i, p in enumerate(Q):
            a, b_ = Vector(Q[max(0, i - 1)]), Vector(Q[min(len(Q) - 1, i + 1)])
            d = b_ - a
            s = Vector((-d.y, d.x, 0)).normalized() * w[i]
            L.append(Vector(p) + s)
            R.append(Vector(p) - s)
        for i in range(len(Q) - 1):
            face(m, (L[i], R[i], R[i + 1], L[i + 1]), out)
    # the fall: over the lip, down in one bowed sheet, into the pool
    fall = [(42.0, 34.5, 18.6), (42.0, 31.0, 18.3), (42.0, 28.9, 17.9), (41.95, 27.7, 16.2), (41.9, 26.9, 11.5), (41.85, 26.5, 6.0), (41.8, 26.3, -0.4)]
    ribbon(fall, [2.0, 2.1, 2.2, 2.1, 1.9, 2.1, 2.5], 'woda', (0, -1, 1))
    q = random.Random(4)
    for k in range(6):
        x = 40.4 + k * 0.62
        a, b_ = 17.0 - 2.4 * (k % 3), (1.2, 5.5, 0.4)[k % 3]
        z = [a, a * 0.62 + b_ * 0.38, b_]

        def yy(h):
            for (_, y0, z0), (_, y1, z1) in zip(fall, fall[1:]):
                if h >= z1:
                    return y0 + (y1 - y0) * (z0 - h) / (z0 - z1) - 0.12
            return 26.1
        ribbon([(x + q.uniform(-0.1, 0.1), yy(h), h) for h in z], [0.05, 0.22, 0.08], 'piana', (0, -1, 0.1))
    pool = [(POOL[0] + 6.2 * math.cos(t), POOL[1] + 6.4 * math.sin(t), 0.3) for t in [math.tau * k / 14 for k in range(14)]]
    face('woda', pool, (0, 0, 1))
    for k in range(7):                      # where it strikes: a low heap of foam, rings running out
        a = math.pi * (1 + k / 6)
        rock('piana', (41.8 + 2.5 * math.cos(a), 26.0 + 1.1 * math.sin(a), 0.32), (0.8, 0.6, 0.34), 75 + k, 8)
    for r_, d in ((3.6, 0.10), (4.9, 0.08)):
        for k in range(5):
            a0 = math.pi * (1.12 + 0.155 * k)
            pp = [(41.8 + r_ * math.cos(a) * 1.1, 25.8 + r_ * math.sin(a) * 0.8, 0.36) for a in (a0, a0 + 0.17, a0 + 0.34)]
            ribbon(pp, [0.03, d * 1.6, 0.03], 'piana', (0, 0, 1))
    G = 'glazy'
    for k, (x, y, q_) in enumerate(((49.2, 24.4, 1.7), (49.4, 16.2, 1.2), (36.0, 25.0, 1.8), (41.2, 13.6, 1.0), (49.0, 9.6, 1.1), (41.8, 8.6, 0.9), (46.6, 3.4, 1.2))):
        rock(('skala', 'skala3', 'skala2')[k % 3], (x, y, ground_z(x, y) + 0.3), (q_ * 1.2, q_ * 0.95, q_ * 0.85), 90 + k, 11)
    G = 'woda'
    ribbon([(43.0, 19.0, 0.29), (45.0, 16, 0.05), (45.4, 11, -0.3), (43.2, 5.5, -0.65)], [3.4] * 4, 'woda')
    ribbon([(43.2, 5.5, -0.65), (41.4, 2.5, -0.9), (40.4, -1.5, -0.95)], [3.4, 3.4, 3.4], 'woda_b')
    ribbon([(45, -13.2, -0.94), (50, -14, -1.05), (56, -14, -1.35), (65.5, -13, -1.7)], [4.2] * 4, 'woda_b')


def furrow(x, y, a, L, seed, w=1.5, n=3, bend=0.35):
    """Earth ripped open by snouts: one ragged dark trench in a torn edge of lighter soil, loose clods thrown to its sides."""
    rr = random.Random(seed)
    segs = max(4, int(L / 1.7))
    Q = []
    for i in range(segs + 1):
        t = i / segs - 0.5
        aa = a + bend * t
        Q.append(Vector((x + math.cos(aa) * L * t + 0.3 * math.sin(i * 1.9 + seed), y + math.sin(aa) * L * t, 0)))
    N = [Vector((-(Q[min(i + 1, segs)] - Q[max(i - 1, 0)]).y, (Q[min(i + 1, segs)] - Q[max(i - 1, 0)]).x, 0)).normalized() for i in range(segs + 1)]
    for m, k, dz in (('slad_m', 1.0, 0.06), ('slad_b', 0.5, 0.10)):
        W = [(0.0 if i in (0, segs) else w * k * rr.uniform(0.42, 0.85) * (0.6 if i in (1, segs - 1) else 1), 0.0 if i in (0, segs) else w * k * rr.uniform(0.42, 0.85) * (0.6 if i in (1, segs - 1) else 1)) for i in range(segs + 1)]
        A = [Q[i].lerp(Q[segs // 2], (1 - k) * 0.25) + N[i] * W[i][0] for i in range(segs + 1)]
        B = [Q[i].lerp(Q[segs // 2], (1 - k) * 0.25) - N[i] * W[i][1] for i in range(segs + 1)]
        for P in (A, B):
            for p in P:
                p.z = gz(p.x, p.y) + dz
        for i in range(segs):
            for f in ((A[i], B[i], B[i + 1]), (A[i], B[i + 1], A[i + 1])):
                if (f[1] - f[0]).cross(f[2] - f[0]).length > 0.01:
                    face(m, f, (0, 0, 1))
    for i in range(1, segs):
        for sd in (-1, 1):
            if rr.random() < 0.42:
                continue
            c = Q[i] + N[i] * sd * w * rr.uniform(0.7, 1.15) + (Q[i] - Q[i - 1]) * rr.uniform(-0.4, 0.4)
            q = rr.uniform(0.32, 0.72)
            rock(('ziemia', 'ziemia2', 'bloto')[rr.randrange(3)], (c.x, c.y, gz(c.x, c.y) - q * 0.02), (q * 1.25, q * 0.85, q * 0.62), seed * 9 + 2 * i + (sd > 0), 8, 0.4)


def hoof(x, y, a, s, m):
    """A boar's print: two halves of a cleft hoof and the dew claws behind, pressed in the soft earth."""
    ca, sa = math.cos(a), math.sin(a)
    z = gz(x, y)

    def at(u, v):
        return (x + (u * ca - v * sa) * s, y + (u * sa + v * ca) * s)
    if abs(gz(*at(0.8, 0)) - z) > 0.12 or abs(gz(*at(-0.8, 0)) - z) > 0.12:
        return
    for t in (-1, 1):
        P = [at(u, t * v) for u, v in ((-0.5, 0.08), (-0.45, 0.42), (0.1, 0.46), (0.75, 0.16), (0.2, 0.08))]
        face(m, [(*p, gz(*p) + 0.06) for p in P], (0, 0, 1))
        P = [at(u, t * v) for u, v in ((-0.95, 0.35), (-0.72, 0.3), (-0.74, 0.52))]
        face(m, [(*p, gz(*p) + 0.06) for p in P], (0, 0, 1))


def churned():
    global G
    G = 'ryjowisko'
    rr = random.Random(23)
    # ripped earth in bands round the Elite's ground and by the sett, all low
    for i, (x, y, a, L, w) in enumerate(((17.2, -26, 0.9, 10, 1.7), (20.6, -29.5, 0.75, 7, 1.4), (12.5, 6.4, 2.5, 8, 1.5), (-19.5, -26, 2.2, 10, 1.7), (-23.5, -24, 2.3, 7, 1.4),
                                         (-16.5, 4.0, 0.7, 8, 1.5), (-14, -56, 0.9, 7, 1.3), (-28, 14, 1.5, 9, 1.5), (14.5, -39.5, 1.1, 7, 1.3))):
        furrow(x, y, a, L, 900 + i, w)
    n = 30                                  # the churned rim of the wallow, thrown up high at the back, open to the glade
    for i in range(n):
        a = math.tau * i / n + rr.uniform(-0.08, 0.08)
        q = rr.uniform(1.06, 1.2)
        x, y = WALLOW[0] + WALLOW[2] * q * math.cos(a), WALLOW[1] + WALLOW[3] * q * math.sin(a)
        if path_d(x, y, BROOK)[0] < 3.4 or path_d(x, y, OUT)[0] < 3.4 or math.hypot(x - ELITE[0], y - ELITE[1]) < ELITE[2] + 1.4 or math.hypot(x - BOAR[0], y - BOAR[1]) < 9:
            continue
        rock(('bloto', 'bloto', 'bloto2')[i % 3], (x, y, gz(x, y) - 0.05), (rr.uniform(1.5, 2.5), rr.uniform(1.0, 1.5), rr.uniform(0.4, 0.7)), 600 + i, 18)
    G = 'slady'
    # splashes flung out of the wallow, puddles standing in the Elite's ground
    for i, (x, y, r, m) in enumerate(((16.4, -5.0, 2.3, 'slad_m'), (17.6, -14.5, 2.6, 'slad_m'), (12.6, -9.5, 1.5, 'slad_b'), (14.4, -18.4, 1.3, 'slad_b'), (10.8, -14.2, 0.8, 'slad_m'), (10.4, -4.4, 0.9, 'slad_m'))):
        flat(m, x, y, r, 30 + i, 0.09, 10, 0.8, i)
        for k in range(3):
            a = rr.uniform(2.2, 4.0)
            flat(m, x + (r + 1.1) * math.cos(a), y + (r + 1.1) * math.sin(a), 0.32, 60 + i * 3 + k, 0.09, 5)
    for i, (x, y, r) in enumerate(((3.6, -7.2, 1.7), (-6.4, -16.4, 2.1), (6.6, -17.6, 1.2), (-2.6, -41.6, 1.3))):
        flat('slad_m', x, y, r * 1.42, 40 + i, 0.06, 11, 0.75, i * 0.8)
        flat('woda_b', x, y, r, 40 + i, 0.10, 11, 0.75, i * 0.8)
    # prints: one great beast from the way in to the wallow, the sounder about the sett
    big = curve([(1.6, -58), (-0.6, -46), (1.0, -33), (0.5, -21), (6.5, -10.5), (15.5, -9.0)], 6)
    for i, p in enumerate(big[1:]):
        d = p - big[i]
        a = math.atan2(d.y, d.x)
        s = 0.62 * (-1) ** i
        hoof(p.x - s * math.sin(a), p.y + s * math.cos(a), a, 1.0, 'slad')
    for i in range(18):
        t = i / 17
        x, y = -5 - 21 * t, -14.0 - 1.4 * math.sin(3 * t) + 1.7 * (-1) ** i
        hoof(x, y, math.pi + rr.uniform(-0.5, 0.5), rr.uniform(0.55, 0.75), 'slad')


# ---------------------------------------------------------------- acorns, scored trunks, bushes, plants
def acorn(x, y, z, s, seed, up=False):
    rr = random.Random(seed)
    tilt = rr.uniform(-0.3, 0.3) if up else rr.uniform(1.15, 1.6)
    with place((x, y, z), rz=rr.uniform(0, math.tau), rx=tilt):
        R = [(math.cos(t), math.sin(t)) for t in [math.tau * k / 6 for k in range(6)]]
        hull('zoladz', [(0.62 * s * a, 0.62 * s * b, h * s) for a, b in R for h in (-0.1,)] + [(0.60 * s * a, 0.60 * s * b, -0.75 * s) for a, b in R] + [(0.28 * s * a, 0.28 * s * b, -1.25 * s) for a, b in R[::2]] + [(0, 0, -1.55 * s)])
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
    """A dead trunk the boars rub and score: bent, its bark gone low down, broken off slantwise, one bough left."""
    rr = random.Random(seed)
    z = ground_z(x, y)
    bx, by = 0.09 * h * math.cos(a0 + 2), 0.09 * h * math.sin(a0 + 2)
    P = [(x, y, z - 0.8), (x, y, z + h * 0.22), (x + bx * 0.6, y + by * 0.6, z + h * 0.5), (x + bx, y + by, z + h * 0.74)]
    tube(P, [r * 1.35, r * 0.98, r * 0.86, r * 0.84], 4, seed, ('kora', 'kora2', 'kora_z'), 0.08, low={0: ('otarte', 'otarte', 'kora_j')})
    n = 6
    for k in range(n):                      # the break: one high side, falling round to a low one
        a = k * math.tau / n
        t = 0.5 + 0.5 * math.cos(a - a0)
        hull('drewno_j' if k % 3 == 1 else 'kora_j', [(P[3][0] + q * r * math.cos(a + da), P[3][1] + q * r * math.sin(a + da), P[3][2] - 0.6) for q in (0.2, 0.84) for da in (-0.55, 0.55)] +
             [(P[3][0] + q * r * math.cos(a + 0.15), P[3][1] + q * r * math.sin(a + 0.15), P[3][2] + h * (0.03 + 0.24 * t * rr.uniform(0.8, 1.1)) * (1 if q > 0.6 else 0.7)) for q in (0.45, 0.8)])
    b = Vector(P[2])
    d = Vector((math.cos(a0 + 2.4), math.sin(a0 + 2.4), 0))
    stem(('kora2', 'kora'), [b, b + d * r * 1.7 + Vector((0, 0, 0.5)), b + d * r * 2.6 + Vector((0, 0, 1.7))], r * 0.4, r * 0.14, 5, 1, 'drewno_j')
    for k in range(5):
        a = k * math.tau / 5 + 0.4
        limb('korzen2', (x + 0.5 * r * math.cos(a), y + 0.5 * r * math.sin(a), z + 1.3), (x + 2.3 * r * math.cos(a), y + 2.3 * r * math.sin(a), z - 0.5), r * 0.45, r * 0.16, 5)
    scores(x, y, r * 1.0, z + 2.5, a0, seed, 2, 2.4)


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
    z = gz(x, y)
    for k in range(3):
        q = (k - 1) * s * 0.85
        px, py = x + math.cos(a) * q + rr.uniform(-0.4, 0.4), y + math.sin(a) * q + rr.uniform(-0.4, 0.4)
        rock(('lisc_d', 'mech2', 'trawa3')[k], (px, py, z + 0.2), (s * rr.uniform(0.75, 0.95), s * 0.66, s * (0.42 if k else 0.7)), seed * 3 + k, 13)
    for k in range(4):
        aa = a + rr.uniform(-0.5, 0.5)
        q = rr.uniform(-0.6, 0.6) * s
        b = Vector((x - math.sin(a) * q, y + math.cos(a) * q, z + 0.25))
        limb('kora_j', b, b + Vector((math.cos(aa) * s * 1.5, math.sin(aa) * s * 1.5, rr.uniform(0.3, 1.0))), 0.1, 0.03, 3)


def fern(x, y, s, seed):
    """Arching fronds, folded along the rib, seen from both sides."""
    rr = random.Random(seed)
    z = gz(x, y)
    n = 6
    for k in range(n):
        a = k * math.tau / n + rr.uniform(-0.3, 0.3)
        c, sn = math.cos(a), math.sin(a)
        L, w, h = s * rr.uniform(0.85, 1.2), 0.17 * s, s * rr.uniform(0.6, 0.85)

        def at(t, v, dz=0.0):
            r = L * t
            return Vector((x + c * r - sn * v, y + sn * r + c * v, z + h * (1 - (1 - t * 1.35) ** 2 * 1.0) * 0.9 * (1 if t < 0.75 else 0.94) + dz))
        m = 'paproc' if k % 2 else 'paproc2'
        root_, a1, b1, a2, b2, tip = at(0.0, 0, -0.1), at(0.42, w), at(0.42, -w), at(0.78, w * 0.7), at(0.78, -w * 0.7), at(1.12, 0)
        for f in ((root_, a1, b1), (a1, a2, b2, b1), (a2, tip, b2)):
            face(m, f, (0, 0, 1))
            face('paproc2', f, (0, 0, -1))


def bluebells(x, y, rx, ry, a, n, seed):
    """A drift: thick in its middle, thinning out along its length; nodding bells on bent stems."""
    rr = random.Random(seed)
    for k in range(n):
        u, v = rr.gauss(0, 0.42) * rx, rr.gauss(0, 0.42) * ry
        px, py = x + u * math.cos(a) - v * math.sin(a), y + u * math.sin(a) + v * math.cos(a)
        if trod(px, py) > 0.3 or edge_k(px, py) > 0.96 or wallow_e(px, py) < 1.15 or path_d(px, py, BROOK)[0] < 3.2 or way_free(px, py, 1.0):
            continue
        if abs(gz(px + 0.6, py) - gz(px - 0.6, py)) > 0.8:
            continue
        z = gz(px, py)
        h = rr.uniform(0.7, 1.25)
        t = rr.uniform(0, math.tau)
        dx, dy = 0.28 * math.cos(t), 0.28 * math.sin(t)
        s = Vector((-math.sin(t), math.cos(t), 0)) * 0.06
        base, top = Vector((px, py, z - 0.1)), Vector((px + dx, py + dy, z + h))
        for o in (1, -1):
            face('lodyga', (base - s, base + s, top), (o * math.cos(t), o * math.sin(t), 0.2))
        ring = [top + Vector((0.12 * math.cos(t) + 0.16 * math.cos(q), 0.12 * math.sin(t) + 0.16 * math.sin(q), -0.34)) for q in (t, t + 2.1, t + 4.2)]
        m = 'dzwonek' if rr.random() < 0.65 else 'dzwonek2'
        for i in range(3):
            f = (ring[i], ring[(i + 1) % 3], top + Vector((0, 0, 0.06)))
            c = sum(f, Vector()) / 3 - top
            face(m, f, (c.x, c.y, 0.2))
        if k % 3 == 0:                      # its strap leaves
            for o in (1, -1):
                e = base + Vector((0.6 * math.cos(t + 2 * o), 0.6 * math.sin(t + 2 * o), 0.55))
                w = Vector((-math.sin(t + 2 * o), math.cos(t + 2 * o), 0)) * 0.1
                face('lodyga', (base - w, base + w, e), (0, 0, 1))


def tuft(x, y, s, seed):
    rr = random.Random(seed)
    z = gz(x, y) - 0.1
    for k in range(5):
        a = k * 1.26 + rr.uniform(-0.3, 0.3)
        b = Vector((x + 0.2 * s * math.cos(a), y + 0.2 * s * math.sin(a), z))
        e = b + Vector((0.45 * s * math.cos(a), 0.45 * s * math.sin(a), s * rr.uniform(0.8, 1.25)))
        w = Vector((-math.sin(a), math.cos(a), 0)) * 0.13 * s
        for o in (1, -1):
            face('trawa2' if k % 2 else 'mech2', (b - w, b + w, e), (o * math.cos(a), o * math.sin(a), 0.1 * o))


def forester():
    """The woodcutter's spot by the way in: his pile under a lean-to of boards, a chopping block with the axe in it, split
    wood stacked by it, a lantern."""
    global G
    G = 'drwal'
    rr = random.Random(61)
    with place((23.5, -56.5, ground_z(23.5, -56.5)), rz=math.pi + 0.25):
        for i, (n, z) in enumerate(((7, 0.55), (6, 1.5), (5, 2.45))):
            for k in range(n):
                x = (k - (n - 1) / 2) * 1.12
                r = rr.uniform(0.48, 0.58)
                dy = rr.uniform(-0.25, 0.25)
                limb(('kora', 'kora2', 'kora_j')[(i + k) % 3], (x, -2.0 + dy, z), (x, 2.0 + dy, z), r, r * 0.96, 6)
                for sy in (-1, 1):
                    face('drewno_j', [(x + r * 0.8 * math.cos(t), 2.03 * sy + dy, z + r * 0.8 * math.sin(t)) for t in [math.tau * (k_ + 0.5) / 6 for k_ in range(6)]], (0, sy, 0))
        # the lean-to: four posts, two rails, lapped boards falling to the back, moss on them
        for sx in (-1, 1):
            limb('kora_z', (sx * 5.0, 2.6, -0.8), (sx * 5.0, 2.6, 6.3), 0.27, 0.22, 6)
            limb('kora_z', (sx * 5.0, -2.8, -0.8), (sx * 5.0, -2.8, 4.7), 0.27, 0.22, 6)
            beam('kora2', (sx * 5.0, 3.5, 6.35), (sx * 5.0, -3.6, 4.4), 0.34, 0.34)
        beam('kora2', (-5.6, 2.6, 5.85), (5.6, 2.6, 5.85), 0.3, 0.36)
        beam('kora2', (-5.6, -2.8, 4.35), (5.6, -2.8, 4.35), 0.3, 0.36)
        for k in range(8):
            x = -5.25 + 1.5 * k
            e = rr.uniform(-0.35, 0.35)
            z = 0.32 + 0.13 * (k % 2)
            beam(('kora_j', 'kora', 'kora2')[k % 3], (x, 4.0 + e, 6.5 + z), (x, -4.2 + e, 4.24 + z), 0.16, 1.62)
        hull('mech', [(x, y, 6.5 + 0.55 + (y - 4) * 0.276 + z) for x, y in ((-3.4, -3.6), (-0.6, -3.9), (0.4, -1.6), (-1.5, -0.2), (-3.6, -1.4)) for z in (-0.15, 0.12)])
        # the block, the axe driven into it, split wood round it
        cyl('kora', (9.0, -2.0, -0.3), 1.35, 2.0, 9, 1.25)
        cyl('drewno_j', (9.0, -2.0, 1.68), 1.12, 0.1, 9)
        limb('kora_j', (9.15, -2.1, 2.35), (10.9, -3.0, 3.5), 0.12, 0.1, 5)
        hull('zelazo', [(9.0, -2.35, 2.75), (9.3, -1.75, 2.75), (9.35, -2.4, 2.35), (9.6, -1.95, 2.35), (8.7, -2.15, 1.55), (8.95, -1.6, 1.55), (8.78, -1.95, 1.55)])
        for k in range(9):                  # a low stack of split billets beside it
            x, y, z = 7.6 + (k % 5) * 0.72 - 0.1 * (k // 5), -5.4 + rr.uniform(-0.12, 0.12), 0.34 + 0.6 * (k // 5)
            hull('drewno_j' if k % 3 else 'kora_j', [(x + dx, y + dy, z + dz) for dy in (-1.0, 1.0) for dx, dz in ((-0.34, -0.36), (0.34, -0.36), (0.05, 0.36))])
        for k in range(8):
            a, d = rr.uniform(0, math.tau), rr.uniform(1.8, 3.2)
            box('drewno_j', (9.0 + d * math.cos(a), -2.0 + d * math.sin(a), 0.07), (0.6, 0.26, 0.12), (0.1, 0.1, a * 2))
        # the lantern hung under the lean-to's front corner
        x, y, z = 4.2, 3.35, 4.5
        limb('zelazo', (x, y - 0.75, 5.9), (x, y, 5.7), 0.07, 0.07, 4)
        limb('zelazo', (x, y, 5.75), (x, y, z + 0.9), 0.05, 0.05, 4)
        box('zelazo', (x, y, z - 0.55), (0.8, 0.8, 0.16))
        box('ogien', (x, y, z), (0.5, 0.5, 0.95))
        for dx in (-1, 1):
            for dy in (-1, 1):
                box('zelazo', (x + dx * 0.32, y + dy * 0.32, z), (0.1, 0.1, 1.05))
        cyl('zelazo', (x, y, z + 0.5), 0.66, 0.45, 4, 0.1, (0, 0, math.pi / 4))
        LIGHTS.append((tuple(XF @ Vector((x, y + 0.6, z))), 140, (1.0, 0.62, 0.30)))


def small():
    global G
    rr = random.Random(9)
    G = 'zoledzie'
    for i, (x, y, n, s) in enumerate(((-24.5, -7.0, 7, 0.52), (17.0, 3.0, 6, 0.5), (-17.8, -4.6, 5, 0.46))):
        acorn_heap(x, y, n, s, 20 + i)
    G = 'pnie'
    for i, (x, y, h, r, a) in enumerate(((19.5, -36.5, 10.5, 1.5, 2.4), (-19, -38, 8.5, 1.45, 0.7), (-22, -1.5, 6.5, 1.3, -0.9))):
        snag(x, y, h, r, a, 70 + i)
    G = 'krzaki'
    for i, (x, y, a, s) in enumerate(((-26.0, -33.5, 0.6, 2.0), (30, -35.5, 2.9, 1.8), (46, -27, 0.4, 1.9), (-24, -53, 1.6, 1.7), (-13.5, -51.5, 1.4, 1.6), (17, 20, 1.2, 1.7))):
        trampled(x, y, a, s, 50 + i)

    def fit(x, y):
        return not (edge_k(x, y) > 0.95 or way_free(x, y, 3.0) or ways_d(x, y) < 1.4 or wallow_e(x, y) < 1.3 or trod(x, y) > 0.2 or math.hypot(x - DEN[0], y - DEN[1]) < 11 or
                    math.hypot(x - 21, y + 56) < 12 or math.hypot(x - ELITE[0], y - ELITE[1]) < ELITE[2] or math.hypot(x - BOAR[0], y - BOAR[1]) < 12.5 or
                    math.hypot(x - OAK[0], y - OAK[1]) < 16 or abs(x - OAK[0]) < 7.5 and y > -12 or path_d(x, y, BROOK)[0] < 3.4 or path_d(x, y, OUT)[0] < 3.4 or
                    math.hypot(x - POOL[0], y - POOL[1]) < 7.5 or max(ground_z(x + 1, y), ground_z(x - 1, y), ground_z(x, y + 1), ground_z(x, y - 1)) - ground_z(x, y) > 0.7 or
                    any(abs(math.hypot(x - q[0], y - q[1]) - q[2] - 3.5) < 4.6 for q in KN))
    # ferns in threes at the rocks' feet and under the trees, tufts between them
    G = 'runo'
    n, k = 0, 0
    while n < 8 and k < 4000:
        k += 1
        x, y = rr.uniform(-60, 60), rr.uniform(-60, 40)
        if not fit(x, y) or min(abs(math.hypot(x - q[0], y - q[1]) - q[2] - 9) for q in KN) > 4 and math.hypot(x - OAK[0], y - OAK[1]) > 24:
            continue
        for j, (dx, dy, s) in enumerate(((0, 0, 1.9), (1.9, 0.8, 1.35), (0.2, -1.9, 1.15))):
            fern(x + dx, y + dy, s * rr.uniform(0.9, 1.1), 1600 + 3 * n + j)
        n += 1
    n, k = 0, 0
    while n < 28 and k < 5000:
        k += 1
        x, y = rr.uniform(-60, 60), rr.uniform(-63, 40)
        if fit(x, y):
            tuft(x, y, rr.uniform(0.8, 1.5), 1700 + n)
            n += 1
    G = 'dzwonki'
    for i, (x, y, rx, ry, a, n) in enumerate(((-14, -58, 7, 3.2, 0.5, 46), (-24, -44.5, 5.5, 2.6, 0.2, 26), (13, -42.5, 4, 2.4, 1.1, 20), (30.5, -40, 5, 2.4, 0.4, 24), (-41, -25, 4, 3, 1.2, 16), (-20.5, 9.5, 5.5, 2.6, 1.0, 30),
                                              (17.5, 27.5, 5, 2.4, 0.6, 22), (-49, -42, 4.5, 3, 0.8, 16), (47, 36, 4, 3, 0.5, 14), (-51, 6, 4, 3, 0.5, 14), (-30, 21, 5, 2.4, 0.9, 20), (38, -56, 4.0, 2.2, 0.3, 14))):
        bluebells(x, y, rx, ry, a, n, 1900 + i)


def cull():
    """Drop what nobody can see: faces wholly under the floor, and undersides lying on it."""
    sys.path.insert(0, os.path.join(HERE, '..'))
    from zbedne import cull as inside
    allb = [b for g, mats in BM.items() if g not in ('grunt_p', 'grunt_t', 'woda', 'slady') for b in mats.values()]
    for b in allb:
        bmesh.ops.remove_doubles(b, verts=b.verts, dist=1e-4)
    hid = inside(allb)
    n = 0
    for g, mats in BM.items():
        if g in ('grunt_p', 'grunt_t', 'woda'):
            continue
        for m, b in mats.items():
            b.normal_update()
            out = []
            for f in b.faces:
                c = f.calc_center_median()
                if edge_k(c.x, c.y) > 0.95:
                    continue
                deep = all(v.co.z < gz(v.co.x, v.co.y) - 0.05 and edge_k(v.co.x, v.co.y) < 0.97 for v in f.verts) and c.z < gz(c.x, c.y)
                if deep or f.normal.z < -0.85 and c.z < gz(c.x, c.y) + 0.12:
                    out.append(f)
            n += sum(len(f.verts) - 2 for f in out)
            bmesh.ops.delete(b, geom=out, context='FACES')
    print('CULLED', n, hid)


# ---------------------------------------------------------------- the scene and the export
def material(name):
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
    org = Vector(((min(xs) + max(xs)) / 2, (min(ys) + max(ys)) / 2, min(zs)))
    bmesh.ops.translate(out, verts=out.verts, vec=-org)
    name = PREFIX + g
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


def main():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    ground()
    cliffs()
    boar_stone()
    knoll_oaks()
    grandfather()
    ways()
    den()
    water()
    churned()
    forester()
    small()
    cull()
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


main()
