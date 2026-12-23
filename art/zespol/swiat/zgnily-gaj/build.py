"""Zgniły Gaj v01 (swiat.zgnily-gaj): the Rotting Grove of Mroczny Bór (duskwood_heart, lvl 26-33), the home of the rot
ents and ghouls, where the forest's sickness spreads.

A ring of eight colossal dead, hollow trees (45-65 tall) on earth banks leans together over a floor of dark leaf mould;
three of them carry a knotted, sleeping face (ents at rest). In the middle of the back wall stands a great split stump:
thick glowing amber-green sap runs out of its cleft into a stagnant pool. Shelf fungi as big as platforms climb round the
stump and round one of the trees, pale roots arch over the way in and over the ledges, slime drips from them; puffballs,
ghoul burrows, old urns, leaning slabs with invented glyphs, a rusty lantern on a crooked post. Earth terraces on both
sides (left 0 -> 7 -> 11, right 0 -> 5.5 -> 10 -> 16). The plaza r 14 round (0, -19) and the way (0, -46) -> (0, -66)
stay flat and empty.

Units: 1 Blender unit = 1 stud. Origin = the middle of the grove at the floor's level; the approach from -Y. Blender Z
up, the GLB is Y up (game x, z, -y). One object per element group (gaj_<group>), own material slots, object origin =
bottom centre; the 1-stud marker `world_rotting_grove_01__ref` at the origin.

    /tmp/bpyenv/bin/python build.py --ver v01 [--no-render] [--samples 24] [--shots 1234] [--res 50] [--out dir] [--dbg cams]

Renders (Cycles, 1 thread): _1 the whole grove from above the way in, _2 the stump and its pool from the plaza, _3 a
sleeping ent and the fungus steps on the right ledge, _4 player eye on the approach. The context ground is the game's own terrain
(Logic/RegionTerrain, sampled at the suggested placement); the haze is render-only. Montage: python3 montage.py v01 "<tris>"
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
REF = 'world_rotting_grove_01'
PREFIX = 'gaj_'

PAL = {
    # leaf mould and earth, sickly moss
    'sciolka': '#3A2F2C', 'sciolka2': '#463833', 'sciolka3': '#54423A', 'ziemia': '#2F2729', 'ziemia2': '#3A3032', 'ciemny': '#121114',
    'sciezka': '#5A4A42', 'mech': '#5A5F38', 'mech2': '#6B6D40', 'mech3': '#44492F',
    # slate
    'skala': '#4C5159', 'skala2': '#41464E', 'skala3': '#5A5F67',
    # dead wood: ash grey with a violet cast; pale roots
    'kora': '#646269', 'kora2': '#504E57', 'kora_z': '#36343D', 'kora_s': '#817E84', 'prochno': '#211C20', 'korzen': '#A39A8E', 'korzen2': '#8A8178',
    # sap, slime, fungi
    'zywica': '#98A80E', 'zywica2': '#C4820A', 'zywica_c': '#5A6414', 'sluz': '#8A9C34',
    'huba': '#B5713C', 'huba2': '#8C4F32', 'huba_j': '#E3CDA0', 'purchawka': '#D8CDB8', 'purchawka2': '#B9A98F',
    # ghouls' things
    'urna': '#8A5C44', 'urna2': '#6E4838', 'plyta': '#6F7276', 'plyta2': '#5D6065', 'glif': '#24262B',
    'rdza': '#7C4A30', 'metal': '#3A3234', 'ogien': '#FFB35C', 'kosc': '#D9D3C4', 'kosc2': '#BFB8A6', 'oczodol': '#231F1D',
    'paproc': '#665A3A', 'paproc2': '#524A34',
}
EMIT = {'zywica': 0.42, 'zywica2': 0.45, 'ogien': 5.0}
ROUGH = {'zywica': 0.15, 'zywica2': 0.15, 'zywica_c': 0.2, 'sluz': 0.2, 'ogien': 0.4, 'metal': 0.5, 'rdza': 0.7}
METAL = {'metal': 0.4, 'rdza': 0.2}
CTX = {'c_g1': '#38433A', 'c_g2': '#414A3B', 'c_g3': '#463C34', 'c_cliff': '#3C434B', 'c_road': '#51443C', 'c_pine': '#1D342F',
       'c_pine2': '#253F38', 'c_far': '#3A465E', 'c_far2': '#313C54', 'c_man': '#51618C', 'c_trunk': '#2C2526',
       'c_ghoul': '#7E8672', 'c_ghoul2': '#59604F'}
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
# the edge of the grove's floor, counter-clockwise from the front right
FLOOR = [(13, -74), (14, -52), (22, -43), (27, -32), (28, -18), (28, -4), (27, 8), (24, 20), (18, 28), (10, 32), (-10, 32),
         (-18, 28), (-24, 18), (-27, 6), (-28, -8), (-28, -22), (-26, -34), (-21, -44), (-14, -52), (-13, -74)]
PLAZA = (0.0, -19.0, 14.0)
GATE, DOOR = (0.0, -46.0), (0.0, -66.0)
STUMP = (0.0, 45.0)
POOL = (0.5, 16.5, 13.0, 8.0)                # x, y, half axes
# flat shelves: x, y, r, z, blend
FLATS = [(-35, 1, 6.0, 7.0, 4.0), (-24, 35, 5.5, 11.0, 4.0), (34, -4, 6.0, 5.5, 4.0), (36, 17, 5.5, 10.0, 4.0), (43, 36, 7.5, 16.0, 5.0),
         (-51, 22, 6.5, 15.0, 5.0)]
# walkable earth ramps: half width, points (x, y, z)
RAMPS = [(3.4, [(-22, -30, 0.0), (-31, -20, 2.8), (-35.5, -9, 5.4), (-35, 1, 7.0)]),
         (3.2, [(-35, 1, 7.0), (-35, 14, 8.6), (-31, 25, 10.0), (-24, 34, 11.0)]),
         (3.4, [(22, -26, 0.0), (30, -16, 2.8), (34, -4, 5.5)]),
         (3.2, [(34, -4, 5.5), (36, 6, 7.8), (36, 17, 10.0)]),
         (3.2, [(36, 17, 10.0), (38, 27, 13.0), (43, 36, 16.0)])]
# the giants: x, y, height over the ground, radius, lean (dx, dy), the hollow's/face's direction in degrees, hollow (w, h) or None, face
GIANTS = {
    'l1': (-36, -38, 47, 4.9, (9, 5), 20, (0.62, 13), False),
    'l2': (-51, -9, 60, 6.6, (15, 1), 2, None, True),
    'l3': (-44, 24, 53, 6.0, (13, -7), -30, (0.75, 17), False),
    't1': (-30, 52, 65, 6.4, (11, -10), -62, None, True),
    't2': (25, 49, 61, 6.2, (-9, -11), -112, (0.7, 19), False),
    'p3': (53, 17, 57, 6.4, (-15, -5), 196, None, True),
    'p2': (48, -13, 51, 5.8, (-12, 3), 172, None, False),
    'p1': (36, -39, 45, 4.8, (-9, 6), 160, (0.62, 12), False),
}


def smooth(t):
    t = max(0.0, min(1.0, t))
    return t * t * (3 - 2 * t)


def seg_d(px, py, a, b_):
    ax, ay, bx, by = a[0], a[1], b_[0], b_[1]
    L2 = (bx - ax) ** 2 + (by - ay) ** 2
    t = max(0.0, min(1.0, ((px - ax) * (bx - ax) + (py - ay) * (by - ay)) / L2))
    return math.hypot(px - ax - t * (bx - ax), py - ay - t * (by - ay)), t


def bank_d(x, y):
    """Distance to the floor's edge: < 0 on the grove's floor."""
    d = min(seg_d(x, y, FLOOR[i], FLOOR[(i + 1) % len(FLOOR)])[0] for i in range(len(FLOOR)))
    ins = False
    for i in range(len(FLOOR)):
        (x0, y0), (x1, y1) = FLOOR[i], FLOOR[(i + 1) % len(FLOOR)]
        if (y0 > y) != (y1 > y) and x < x0 + (y - y0) / (y1 - y0) * (x1 - x0):
            ins = not ins
    return -d if ins else d


def edge_r(a):
    """The model's outline from (0, 1)."""
    c, s = abs(math.cos(a)), abs(math.sin(a))
    base = (c ** 2.7 + s ** 2.7) ** (-1 / 2.7)
    return base * (65.5 + 2.2 * math.sin(3 * a + 0.4) + 1.4 * math.sin(7 * a))


def edge_k(x, y):
    return math.hypot(x, y - 1) / edge_r(math.atan2(y - 1, x))


def way_free(x, y, pad=0.0):
    return math.hypot(x - PLAZA[0], y - PLAZA[1]) < PLAZA[2] + pad or (abs(x) < 6 + pad and y < -30)


def ramp_d(x, y):
    return min((seg_d(x, y, P[i], P[i + 1])[0] - hw) for hw, P in RAMPS for i in range(len(P) - 1))


def ground_z(x, y):
    d = bank_d(x, y)
    n = math.sin(x * 0.31 + 0.7) * math.cos(y * 0.27 + 0.4) + 0.5 * math.sin(x * 0.7 + y * 0.5)
    if d < 0:
        q = math.hypot((x - POOL[0]) / (POOL[2] + 3), (y - POOL[1]) / (POOL[3] + 3))
        z = 0.0 if way_free(x, y, 2.5) or y < -44 or q < 1 else 0.24 * n * smooth(-d / 5)
    else:
        k = edge_k(x, y)
        f = smooth((y + 62) / 34)                       # the banks die out towards the way in
        z = (7.0 + 2.5 * smooth((y - 10) / 30)) * smooth(d / 6.0) + (6.0 + 3.0 * smooth((y - 5) / 30)) * smooth((d - 12) / 5.5)
        z = z * (0.42 + 0.58 * f) + 0.8 * n * smooth(d / 6)
        z *= 1 - smooth((k - 0.82) / 0.18) * (0.95 if y < 20 else 0.95 - 0.5 * smooth((y - 20) / 25))
    for cx, cy, r, h, bl in FLATS:
        q = math.hypot(x - cx, y - cy)
        if q < r + bl:
            z += (h - z) * (1 - smooth((q - r) / bl))
    best = None
    for hw, P in RAMPS:
        for i in range(len(P) - 1):
            q, t = seg_d(x, y, P[i], P[i + 1])
            if best is None or q - hw < best[0]:
                best = (q - hw, P[i][2] + (P[i + 1][2] - P[i][2]) * t)
    if best[0] < 3.6:
        z += (best[1] - z) * (1 - smooth(best[0] / 3.6))
    return z


def root(pts, r0, r1, m='kora', n=5):
    k = len(pts) - 1
    for i in range(k):
        a, b_ = r0 + (r1 - r0) * i / k, r0 + (r1 - r0) * (i + 1) / k
        p, q = Vector(pts[i]), Vector(pts[i + 1])
        if i < k - 1:
            q = q + (q - p).normalized() * b_ * 0.45       # the joints overlap
        limb(m, p, q, a, b_, n)


# ---------------------------------------------------------------- the ground
def ground():
    global G
    st = 3.4
    N = 22
    rr = random.Random(5)
    V = {}
    for i in range(-N, N + 1):
        for j in range(-N, N + 1):
            x, y = i * st, j * st + 1
            k = edge_k(x, y) if (i or j) else 0
            jx = 0 if k > 0.93 else rr.uniform(-0.5, 0.5)
            jy = 0 if k > 0.93 else rr.uniform(-0.5, 0.5)
            V[i, j] = (x + jx, y + jy, k)

    def snap(p):
        x, y, k = p
        if k > 1:
            x, y = x / k, 1 + (y - 1) / k
        return (x, y, ground_z(x, y))

    def mat(q):
        x, y, z = (sum(p[a] for p in q) / 3 for a in range(3))
        sl = max(p[2] for p in q) - min(p[2] for p in q)
        if ramp_d(x, y) < -0.7 or (abs(x) < 4.0 + 1.2 * math.sin(y * 0.4) and y < -36):
            return 'sciezka'
        if sl > 3.2:
            return rr.choice(('ziemia', 'ziemia2', 'ziemia2', 'mech3'))
        nn = math.sin(x * 0.16 + 1) * math.cos(y * 0.14 + 2) + 0.6 * math.sin(x * 0.33 - y * 0.29) + rr.uniform(-0.35, 0.35)
        if bank_d(x, y) < 0:
            return 'mech3' if nn > 1.0 else ('sciolka3' if nn > 0.5 else ('sciolka2' if nn > -0.1 else 'sciolka'))
        return 'mech' if nn > 0.45 else ('mech3' if nn > 0.0 else ('sciolka2' if nn > -0.5 else 'ziemia2'))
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
    G = 'grunt_t'            # a skirt going down into the terrain
    n = 72
    for i in range(n):
        a0, a1 = math.tau * i / n, math.tau * (i + 1) / n
        P = []
        for a in (a0, a1):
            r = edge_r(a)
            P.append((r * math.cos(a), 1 + r * math.sin(a)))
        z = [ground_z(*p) + 0.05 for p in P]
        face('ziemia', [(*P[0], z[0]), (*P[1], z[1]), (*P[1], -3), (*P[0], -3)], (math.cos(a0), math.sin(a0), 0))


# ---------------------------------------------------------------- mossy slabs and crags
def slab(x, y, z, L, W, H, rz, seed, moss=True):
    """A blocky slate slab: irregular hexagon with a tilted flat top at z, a moss cap."""
    rr = random.Random(seed)
    prof = [(-1, -0.55), (-0.45, -1), (0.6, -0.95), (1, -0.35), (0.92, 0.6), (0.2, 1), (-0.8, 0.8)]
    P = [(px * L / 2 * rr.uniform(0.88, 1.1), py * W / 2 * rr.uniform(0.88, 1.1)) for px, py in prof]
    tl = rr.uniform(-0.05, 0.05)
    with place((x, y, z), rz=rz):
        m = ('skala', 'skala2', 'skala3')[seed % 3]
        hull(m, [(px * 1.04, py * 1.06, -H) for px, py in P] + [(px * 1.02, py * 1.02, -0.5 + tl * px) for px, py in P] +
             [(px * 0.9, py * 0.88, tl * px) for px, py in P])
        if moss:
            hull(('mech', 'mech2', 'mech3')[seed % 3], [(px * 0.95, py * 0.93, tl * px - 0.25) for px, py in P] + [(px * 0.8, py * 0.76, tl * px + 0.38) for px, py in P])


def crag(x, y, z, L, W, H, rz, seed):
    """A weathered rock tower: a tapering broken main block with a sloping top, two lower shoulders, moss on each."""
    rr = random.Random(seed)
    with place((x, y, z), rz=rz):
        for k in range(3):
            if k == 0:
                cx, cy, ll, ww, top = 0, 0, L, W, 0.0
            else:
                a = rr.uniform(0, 1.2) + math.pi * k
                cx, cy, ll, ww, top = math.cos(a) * L * 0.42, math.sin(a) * W * 0.42, L * rr.uniform(0.6, 0.75), W * rr.uniform(0.55, 0.75), -H * rr.uniform(0.22, 0.5)
            A = [math.tau * i / 7 + rr.uniform(-0.28, 0.28) for i in range(7)]
            tx, ty = rr.uniform(-0.2, 0.2), rr.uniform(-0.2, 0.2)
            lx, ly = rr.uniform(-0.1, 0.1) * L, rr.uniform(-0.1, 0.1) * W

            def ring(q, zz, tilt=0.0):
                return [(cx + lx * q + ll / 2 * q * math.cos(a) * j, cy + ly * q + ww / 2 * q * math.sin(a) * j, zz + tilt * (tx * ll * math.cos(a) + ty * ww * math.sin(a))) for a, j in zip(A, J)]
            J = [rr.uniform(0.86, 1.14) for _ in A]
            t = ring(0.72, top, 1.0)
            hull(('skala', 'skala2', 'skala3')[(seed + k) % 3], ring(1.28, -H) + ring(1.02, top - (H + top) * 0.38, 1.6) + t)
            hull(('mech', 'mech2', 'mech3')[(seed + k) % 3], [(px, py, pz - 0.5) for px, py, pz in ring(0.76, top, 1.0)] + [(px, py, pz + 0.5) for px, py, pz in ring(0.56, top, 1.0)])


def rocks():
    global G
    G = 'skaly'
    rr = random.Random(23)
    n = 0
    for i in range(len(FLOOR) - 1):
        a, b_ = Vector(FLOOR[i]), Vector(FLOOR[(i + 1) % len(FLOOR)])
        L = (b_ - a).length
        m = max(1, int(L / 8.5))
        for k in range(m):
            p = a + (b_ - a) * ((k + 0.5) / m)
            u = (b_ - a).normalized()
            o = Vector((u.y, -u.x))
            for off in (2.6, 14.6):
                n += 1
                q = p + o * (off + rr.uniform(-0.7, 0.7)) + u * rr.uniform(-1.5, 1.5)
                g = ground_z(q.x + o.x * 1.6, q.y + o.y * 1.6)
                if rr.random() < 0.3 or q.y < -52 or ramp_d(q.x, q.y) < 4.0 or math.hypot(q.x - STUMP[0], q.y - STUMP[1]) < 19 or edge_k(q.x, q.y) > 0.9:
                    continue
                if any(math.hypot(q.x - t[0], q.y - t[1]) < 11.5 for t in GIANTS.values()) or any(math.hypot(q.x - b[0], q.y - b[1]) < 7 for b in BURROWS):
                    continue
                slab(q.x, q.y, g + 0.3, rr.uniform(6, 9), rr.uniform(4.5, 6), 7, math.atan2(u.y, u.x) + rr.uniform(-0.3, 0.3), 200 + n)
    # crags breaking out behind the ring: the cliffs of the back wall
    G = 'turnie'
    for i, (x, y, z, L, W, H, rz) in enumerate((
            (-15, 63, 32, 10, 8, 24, 0.1), (13, 63, 38, 11, 8, 30, -0.2),
            (-44, 46, 33, 11, 11, 26, 0.5), (43, 51, 36, 11, 10, 28, -0.4), (54, 41, 25, 9, 9, 18, 0.2),
            (-59, 6, 20, 8, 11, 16, 0.1), (59, 1, 19, 8, 11, 16, -0.1), (-50, -28, 14, 9, 8, 13, 0.6), (51, -29, 15, 9, 8, 14, -0.5))):
        crag(x, y, z, L, W, H, rz, 401 + i)


# ---------------------------------------------------------------- the dead giants
class Trunk:
    """A hollow dead trunk: an outer and an inner shell round a leaning axis, open along a gap (half angle `gap(z)`), a
    broken jagged top. `fa` = the gap's direction."""

    def __init__(self, x, y, z, h, r, lean, fa, gap=None, seed=1, n=16, prof=None, mats=('kora', 'kora2', 'kora_z'), jag=0.16, thick=0.72, split=0.0, twist=0.35, levels=None):
        rr = self.rr = random.Random(seed)
        self.x, self.y, self.z, self.h, self.r, self.lean, self.fa, self.split = x, y, z, h, r, lean, fa, split
        self.wob = [rr.uniform(-1, 1) for _ in range(4)]
        self.prof = prof or [(0, 1.75), (0.07, 1.3), (0.18, 1.08), (0.4, 0.97), (0.62, 0.86), (0.82, 0.72), (1, 0.66)]
        self.twist = twist
        self.n = n
        rib = [(1 + rr.uniform(-0.09, 0.09)) * (1.05 if k % 2 else 0.88) for k in range(n + 1)]
        rib[n] = rib[0]
        spike = [rr.uniform(-jag, jag * 0.35) - (jag * 0.7 if k % 2 == 0 else 0) for k in range(n + 1)]
        spike[n] = spike[0]
        T = levels or [0, 0.07, 0.17, 0.3, 0.44, 0.58, 0.72, 0.86, 1.0]
        O, I = [], []
        for i, t in enumerate(T):
            g = gap(t * h) if gap else 0.0
            ro, ri = [], []
            for k in range(n + 1):
                a = fa + g + (math.tau - 2 * g) * k / n + twist * t * (0 if gap else 1)
                tt = t + (spike[k] if i == len(T) - 1 else (spike[k] * 0.35 if i == len(T) - 2 else 0))
                R = self.rad(tt) * (rib[k] + (0 if k in (0, n) else rr.uniform(-0.03, 0.03)))
                sd = split * tt * h * (1 if 0 < k < n / 2 or k == 0 else (-1 if k > n / 2 else 0))
                c = self.axis(tt)
                side = Vector((-math.sin(fa), math.cos(fa), 0)) * sd
                ro.append(c + side + Vector((math.cos(a) * R, math.sin(a) * R, 0)))
                ri.append(c + side + Vector((math.cos(a) * R * thick, math.sin(a) * R * thick, 0)))
            O.append(ro)
            I.append(ri)
        self.O, self.I, self.T = O, I, T
        L = len(T)
        for i in range(L - 1):
            for k in range(n):
                q = [O[i][k], O[i][k + 1], O[i + 1][k + 1], O[i + 1][k]]
                c = (self.axis(T[i]) + self.axis(T[i + 1])) / 2
                face(mats[2] if k % 2 == 0 and rr.random() < 0.5 else mats[rr.randrange(2)], q, sum(q, Vector()) / 4 - c)
                deep = i < 3 or i > L - 4                # the inside is only seen through the gap and the broken top
                if gap and deep or i > L - 3:
                    q = [I[i][k], I[i][k + 1], I[i + 1][k + 1], I[i + 1][k]]
                    face('prochno', q, c - sum(q, Vector()) / 4)
            if gap and (gap(T[i] * h) > 0.02 or gap(T[i + 1] * h) > 0.02):
                for k in (0, n):
                    s = Vector((math.cos(fa), math.sin(fa), 0))
                    side = Vector((-math.sin(fa), math.cos(fa), 0)) * (-1 if k == 0 else 1)
                    face('kora_s', [O[i][k], I[i][k], I[i + 1][k], O[i + 1][k]], side + s * 0.1)
        for k in range(n):
            face('kora_s', [O[-1][k], O[-1][k + 1], I[-1][k + 1], I[-1][k]], (0, 0, 1))
        if gap:                                          # the dark throat over the hollow
            j = min(i for i, t in enumerate(T) if gap(t * h) < 0.02) if any(gap(t * h) < 0.02 for t in T) else None
            if j is not None and j + 1 < L:
                c = self.axis(T[j]) + Vector((0, 0, 1))
                for k in range(n):
                    face('ciemny', [I[j][k], I[j][k + 1], c], (0, 0, -1))

    def axis(self, t):
        w = self.wob
        s = self.r * 0.22 * math.sin(math.pi * min(1, max(0, t)))
        return Vector((self.x + self.lean[0] * max(0, t) ** 1.5 + s * w[0] * math.sin(5 * t + w[2]), self.y + self.lean[1] * max(0, t) ** 1.5 + s * w[1] * math.sin(5 * t + w[3]), self.z + t * self.h))

    def rad(self, t):
        P = self.prof
        for (a, ra), (b_, rb) in zip(P, P[1:]):
            if t <= b_:
                return self.r * (ra + (rb - ra) * max(0, (t - a) / (b_ - a)))
        return self.r * P[-1][1]

    def on(self, zz, a, k=1.0):
        """The point on the bark at height zz over the foot, direction a."""
        t = zz / self.h
        sh = self.split * zz * (1 if (a - self.fa) % math.tau < math.pi else -1)
        return self.axis(t) + Vector((math.cos(a), math.sin(a), 0)) * self.rad(t) * k + Vector((-math.sin(self.fa), math.cos(self.fa), 0)) * sh

    def roots(self, n, r0, reach, avoid=0.0, m=('korzen', 'korzen2', 'kora_s'), up=0.16):
        rr = self.rr
        for k in range(n):
            a = self.fa + avoid + (math.tau - 2 * avoid) * (k + 0.5 + rr.uniform(-0.22, 0.22)) / n
            L = reach * rr.uniform(0.65, 1.15)
            w = r0 * rr.uniform(0.75, 1.2)
            b_ = rr.uniform(-0.35, 0.35)
            P = [self.on(self.h * up * rr.uniform(0.6, 1.0), a, 0.92)]
            for q, da, lift in ((1.75, 0, w * 0.9), (1.75 + 0.45 * L / self.r, b_, w * 0.55), (1.75 + L / self.r, b_ * 2.2, -0.7)):
                px, py = self.x + math.cos(a + da) * self.r * q, self.y + math.sin(a + da) * self.r * q
                if edge_k(px, py) > 0.97 or way_free(px, py, 1.5) or ramp_d(px, py) < w + 0.4:
                    break
                P.append(Vector((px, py, ground_z(px, py) + lift)))
            if len(P) > 1:
                if len(P) < 4:
                    P[-1].z -= 1.6
                root(P, w, w * 0.32, m[k % len(m)], 5)

    def boughs(self, spec, toward):
        """Dead clawing boughs: (height share, turn from `toward`, length, up)."""
        rr = self.rr
        for t, da, L, up in spec:
            a = toward + da
            q0 = self.axis(t) + Vector((math.cos(a), math.sin(a), 0)) * self.rad(t) * 0.6
            d = Vector((math.cos(a), math.sin(a), 0))
            s = Vector((-d.y, d.x, 0)) * rr.choice((-1, 1))
            q1 = q0 + d * L * 0.42 + Vector((0, 0, L * up * 0.25))
            q2 = q1 + d * L * 0.28 + s * L * 0.16 + Vector((0, 0, L * up * 0.6))
            q3 = q2 + d * L * 0.34 - s * L * 0.05 + Vector((0, 0, L * up * 0.1))
            w = self.r * 0.036 * L ** 0.62 + 0.25
            root([q0, q1, q2, q3], w * 1.6, w * 0.25, 'kora' if rr.random() < 0.6 else 'kora2', 4)
            limb('kora_s', q1, q1 - s * L * 0.3 + d * L * 0.12 + Vector((0, 0, L * 0.2)), w * 0.7, 0.0, 4)
            limb('kora_s', q2, q2 + s * L * 0.3 + d * L * 0.1 + Vector((0, 0, L * 0.12)), w * 0.55, 0.0, 4)
            limb('kora_s', q3, q3 + s * L * 0.1 - d * 0.02 * L + Vector((0, 0, L * 0.17)), w * 0.35, 0.0, 4)


def fungus(c, a, R, seed, th=1.0, m=None):
    """A shelf fungus: a thick half disc growing from the bark at c towards a; its top is flat at c.z."""
    rr = random.Random(seed)
    ca, sa = math.cos(a), math.sin(a)

    def P(q, t, z):
        u, v = q * math.cos(t) * 0.98, q * math.sin(t) * 1.12
        return (c[0] + ca * u - sa * v, c[1] + sa * u + ca * v, c[2] + z)
    A = [-math.pi / 2 + math.pi * i / 7 for i in range(8)]
    J = [rr.uniform(0.92, 1.06) for _ in A]
    back = [P(-0.5 * R, t, z) for t, z in ((1.0, 0), (-1.0, 0), (1.0, -0.45 * th), (-1.0, -0.45 * th))]
    hull('huba_j', [P(R * j, t, -0.5 * th) for t, j in zip(A, J)] + [P(R * j * 0.97, t, -0.24 * th) for t, j in zip(A, J)] + [P(R * 0.3, t, -1.35 * th) for t in A[1:-1:2]] + back[2:])
    hull(m or ('huba' if seed % 2 else 'huba2'), [P(R * j * 0.985, t, -0.26 * th) for t, j in zip(A, J)] + [P(R * j * 0.86, t, 0) for t, j in zip(A, J)] + back)


def puffs(x, y, s, seed, n=5, z=None):
    """A cluster of puffballs, the biggest cracked open."""
    rr = random.Random(seed)
    for k in range(n):
        a, q = k * 2.4 + rr.uniform(0, 1), 0 if k == 0 else s * rr.uniform(1.0, 1.7)
        r = s * (1.0 if k == 0 else rr.uniform(0.35, 0.7))
        px, py = x + q * math.cos(a), y + q * math.sin(a)
        zz = ground_z(px, py) if z is None else z
        blob('purchawka' if k % 2 == 0 else 'purchawka2', (px, py, zz + r * 0.72), (r, r, r * 0.88), seed * 7 + k, 16 if k < 2 else 10)
        if k == 0:
            cyl('huba2', (px, py, zz + r * 1.42), r * 0.36, r * 0.16, 6, r * 0.2)
            cyl('ciemny', (px, py, zz + r * 1.55), r * 0.17, r * 0.06, 5)


def slime(c, L, seed, w=0.26, n=3, spread=1.2):
    """Strands of slime under a root or a shelf: thin, uneven, a heavy drop at the end."""
    rr = random.Random(seed)
    for k in range(n):
        x, y = c[0] + rr.uniform(-spread, spread), c[1] + rr.uniform(-spread, spread) * 0.6
        l_ = L * rr.uniform(0.4, 1.0)
        r = w * rr.uniform(0.7, 1.2)
        limb('sluz', (x, y, c[2] - l_), (x, y, c[2] + 0.4), r * 0.35, r * 1.5, 4)
        q = r * 1.15
        hull('sluz', [(x + q * math.cos(t), y + q * math.sin(t), c[2] - l_ - 0.35) for t in (0, 1.57, 3.14, 4.71)] + [(x, y, c[2] - l_ + 0.6), (x, y, c[2] - l_ - 0.8)])


def ent_face(T, zc, s, seed):
    """A sleeping face in the bark: heavy brows, closed lids, a long knot of a nose, a worn fold of a mouth, a moss beard."""
    rr = random.Random(seed)
    a0 = T.fa

    def P(u, v, out=0.0):                                 # u to the side, v up, out of the bark
        zz = zc + v * s
        t = zz / T.h
        R = T.rad(t) * 1.0
        an = a0 + u * s / R
        return T.axis(t) + Vector((math.cos(an), math.sin(an), 0)) * (R + out * s)
    for sd in (-1, 1):
        # the brow: a thick drooping ridge
        root([P(sd * 0.35, 1.55, 0.25), P(sd * 1.15, 2.05, 0.42), P(sd * 2.05, 1.7, 0.2), P(sd * 2.6, 0.85, 0.0)], 0.52 * s, 0.24 * s, 'kora_s', 6)
        # the socket's shade and the closed lid: a smooth bulge with a curved dark line under it
        hull('kora_z', [P(sd * 1.25 + 0.95 * math.cos(t), 0.85 + 0.72 * math.sin(t), 0.06) for t in [i * math.tau / 8 for i in range(8)]] + [P(sd * 1.25, 0.85, -0.6)])
        hull('kora', [P(sd * 1.25 + 0.78 * math.cos(t), 0.9 + 0.55 * math.sin(t), 0.12) for t in [i * math.tau / 8 for i in range(8)]] + [P(sd * 1.25 + dx, 0.85 + dz, 0.42) for dx, dz in ((-0.3, 0), (0.3, 0), (0, 0.22))])
        L = [P(sd * 1.25 - 0.8, 0.72, 0.2), P(sd * 1.25 - 0.35, 0.42, 0.33), P(sd * 1.25 + 0.35, 0.42, 0.33), P(sd * 1.25 + 0.8, 0.72, 0.2)]
        root(L, 0.1 * s, 0.1 * s, 'ciemny', 4)
        # a bag of old bark under the eye, the cheek's fold
        root([P(sd * 0.7, 0.0, 0.12), P(sd * 1.4, -0.22, 0.2), P(sd * 2.1, 0.15, 0.05)], 0.17 * s, 0.09 * s, 'kora_s', 4)
        root([P(sd * 0.62, -0.55, 0.1), P(sd * 1.35, -1.35, 0.15), P(sd * 1.45, -2.3, 0.0)], 0.2 * s, 0.1 * s, 'kora2', 4)
    hull('kora_s', [P(-0.24, 1.35, 0.2), P(0.24, 1.35, 0.2), P(-0.62, -0.75, 0.1), P(0.62, -0.75, 0.1), P(-0.3, -0.85, 0.82), P(0.34, -0.8, 0.8), P(0, 0.2, 0.62), P(0, -1.1, 0.4)])
    # the mouth: a long closed fold, the lower lip
    root([P(-1.15, -1.95, 0.08), P(-0.45, -1.72, 0.22), P(0.4, -1.76, 0.22), P(1.1, -2.05, 0.08)], 0.12 * s, 0.1 * s, 'ciemny', 4)
    root([P(-0.95, -2.3, 0.05), P(0.0, -2.12, 0.28), P(0.95, -2.38, 0.05)], 0.22 * s, 0.2 * s, 'kora', 5)
    for k in range(7):                                    # the beard: moss and rootlets
        u = -1.35 + 0.45 * k + rr.uniform(-0.1, 0.1)
        L = (2.6 - 0.9 * abs(u)) * rr.uniform(0.8, 1.15)
        hull(('mech', 'mech3', 'mech2')[k % 3], [P(u - 0.3, -2.55, 0.05), P(u + 0.3, -2.55, 0.05), P(u, -2.4, 0.42), P(u + 0.05, -2.6 - L, 0.12), P(u, -2.7, -0.3)])


def lancet(w, h):
    """A hollow's half angle by height: widest low, closing unevenly to a point."""
    return lambda z: 0.0 if z >= h else w * (1 - (z / h) ** 2.2) * (0.86 + 0.14 * math.cos(z * 0.9))


def giants():
    global G
    for i, (key, (x, y, h, r, lean, deg, hol, fc)) in enumerate(GIANTS.items()):
        G = 'drzewo_' + key
        fa = math.radians(deg)
        zb = ground_z(x, y) - 1.0
        lv = None
        if hol:
            q = hol[1] / h
            lv = [0, q * 0.3, q * 0.62, q * 0.86, q, q + (1 - q) * 0.3, q + (1 - q) * 0.58, q + (1 - q) * 0.82, 1.0]
        T = Trunk(x, y, zb, h, r, lean, fa, lancet(*hol) if hol else None, 51 + i * 7, levels=lv)
        T.roots(8, r * 0.27, r * 2.0, avoid=0.5 if hol else 0.0)
        tw = math.atan2(-10 - y, -x)
        rr = random.Random(80 + i)
        spec = [(0.93, rr.uniform(-0.5, 0.0), h * 0.3, 0.7), (0.86, rr.uniform(0.6, 1.0), h * 0.27, 0.9), (0.8, -1.3, h * 0.28, 0.6), (0.72, 2.4, h * 0.22, 0.9),
                (0.68, 0.35, h * 0.2, 0.35), (0.9, 3.4, h * 0.2, 1.3)]
        T.boughs(spec, tw)
        if fc:
            ent_face(T, h * 0.36, r * 0.44, 300 + i)
            for sd in (-1, 1):                            # the arms: two old boughs sunk down, the fingers in the earth
                a = fa + sd * 1.35
                q0 = T.on(h * 0.40, a, 0.7)
                q1 = q0 + Vector((math.cos(a + sd * 0.1) * r * 1.1, math.sin(a + sd * 0.1) * r * 1.1, -1.0))
                px, py = T.x + math.cos(fa + sd * 1.15) * r * 1.85, T.y + math.sin(fa + sd * 1.15) * r * 1.85
                g = ground_z(px, py)
                q2 = Vector((px, py, g + h * 0.13))
                fx, fy = T.x + math.cos(fa + sd * 0.75) * r * 1.8, T.y + math.sin(fa + sd * 0.75) * r * 1.8
                q3 = Vector((fx, fy, ground_z(fx, fy) + 1.0))
                q15 = q1.lerp(q2, 0.55) + Vector((math.cos(a), math.sin(a), 0)) * r * 0.22
                root([q0, q1, q15, q2, q3], r * 0.25, r * 0.14, 'kora2', 6)
                for f in range(3):
                    b_ = fa + sd * 0.62 + (f - 1) * 0.55
                    ex, ey = fx + math.cos(b_) * 2.6, fy + math.sin(b_) * 2.6
                    limb('kora_s', q3, (ex, ey, ground_z(ex, ey) - 0.4), r * 0.085, 0.1, 4)
        for k in range(3):                                # small shelves on the bark
            a = tw + rr.uniform(-1.2, 1.2)
            if fc and abs(math.remainder(a - fa, math.tau)) < 0.75:
                a = fa + 1.0
            zz = h * rr.uniform(0.34, 0.66)
            p = T.on(zz, a, 0.95)
            fungus(p, a, rr.uniform(1.4, 2.2), 900 + i * 5 + k, 0.7)
        TREES[key] = T


TREES = {}


def stump():
    """The great split stump, the sap in its cleft, the pool; the shelf fungi climb round it."""
    global G
    G = 'pniak'
    x, y = STUMP
    fa = -math.pi / 2
    h = 37.0
    T = Trunk(x, y, -0.6, h, 14.2, (0, 1.5), fa, lambda z: 0.17 + 0.0052 * z, 5, n=24, jag=0.2, thick=0.7, split=0.085, twist=0,
              prof=[(0, 1.5), (0.08, 1.24), (0.2, 1.07), (0.5, 0.96), (1, 1.0)], levels=[0, 0.08, 0.2, 0.36, 0.54, 0.76, 1.0])
    G = 'pniak_korzenie'
    T.roots(13, 1.9, 15, avoid=0.62, up=0.3)
    for sd in (-1, 1):                                    # the two great roots holding the pool
        root([T.on(10, fa + sd * 0.6, 0.9), (sd * 12.5, 26.5, 4.8), (sd * 15.5, 19.5, 2.4), (sd * 16.5, 12.0, 1.0), (sd * 14.0, 5.6, -0.7)], 2.4, 0.7, 'korzen', 7)
        limb('korzen2', (sd * 15.5, 19.5, 2.2), (sd * 21.0, 14.5, -0.4), 1.1, 0.4, 5)
    # ---- the sap
    G = 'zywica'
    rr = random.Random(77)
    hull('zywica_c', [(sx, 49.5, z) for sx in (-7.5, 7.5) for z in (0, 20)] + [(sx, 42, z) for sx in (-5, 5) for z in (0, 15)])
    # the flow: overlapping tongues, steep in the cleft, spreading below
    flow = [(25.0, 3.4, 45.0), (21.0, 2.6, 38.0), (15.5, 2.0, 33.5), (9.5, 2.4, 30.6), (4.6, 3.3, 27.6), (1.8, 4.6, 24.6), (0.55, 6.2, 21.0)]
    def tongue(m, dx, kw, dy, i0, i1):
        for i in range(i0, i1):
            (z0, w0, y0), (z1, w1, y1) = flow[i], flow[i + 1]
            x0, x1, w0, w1 = dx * w0, dx * w1, w0 * kw, w1 * kw
            y0, y1 = y0 + dy, y1 + dy
            hull(m, [(x0 + sx * w0, y0 + 0.9, z0) for sx in (-1, 1)] + [(x0 + sx * w0 * 0.5, y0 - 0.5, z0 + 0.2) for sx in (-1, 1)] +
                 [(x1 + sx * w1, y1 + 0.9, z1) for sx in (-1, 1)] + [(x1 + sx * w1 * 0.5, y1 - 0.6, z1 + 0.1) for sx in (-1, 1)] + [(x0, y0 + 3.5, z0 - 1), (x1, y1 + 4, max(0, z1 - 1))])
    tongue('zywica', 0.0, 0.95, 0.0, 0, 6)                # the body of the flow, strands of older amber sap over it
    tongue('zywica2', -0.52, 0.17, -0.45, 1, 6)
    tongue('zywica2', 0.34, 0.12, -0.75, 0, 4)
    tongue('zywica_c', 0.72, 0.13, -0.2, 2, 6)
    # the pool: a skin of sap, crust islands, bubbles, lumps of earth and stones round it
    px, py, ax, ay = POOL
    A = [math.tau * i / 22 for i in range(22)]
    W = [1 + 0.07 * math.sin(3 * a + 1) + 0.05 * math.sin(5 * a) for a in A]

    def ring(k, z):
        return [(px + ax * k * w * math.cos(a), py + ay * k * w * math.sin(a), z) for a, w in zip(A, W)]
    poly('zywica_c', ring(1.0, 0.34))
    poly('zywica', ring(0.86, 0.42))
    for k, (u, v, s) in enumerate(((-0.45, -0.2, 2.0), (0.42, -0.35, 1.7), (0.55, 0.3, 1.5), (-0.62, 0.35, 1.4), (0.0, -0.62, 1.3), (-0.1, -0.05, 1.0))):
        cx, cy = px + ax * u, py + ay * v
        hull('zywica_c' if k % 2 else 'mech3', [(cx + s * math.cos(t) * rr.uniform(0.8, 1.2), cy + 0.7 * s * math.sin(t) * rr.uniform(0.8, 1.2), z) for t in [i * math.tau / 7 for i in range(7)] for z in (0.3, 0.52)])
    for k in range(9):
        a, q = rr.uniform(0, math.tau), rr.uniform(0.15, 0.75)
        s = rr.uniform(0.35, 0.8)
        blob('zywica2' if k % 3 else 'zywica', (px + ax * q * math.cos(a), py + ay * q * math.sin(a), 0.42), (s, s, s * 0.8), 40 + k, 9)
    G = 'staw_brzeg'
    for i in range(22):
        a = A[i] + rr.uniform(-0.08, 0.08)
        if abs(math.sin(a) - 1) < 0.12:
            continue
        s = rr.uniform(1.2, 2.1)
        rock(('ziemia2', 'ziemia', 'mech3', 'sciolka2', 'skala2')[i % 5], (px + (ax * 1.06) * W[i] * math.cos(a), py + (ay * 1.08) * W[i] * math.sin(a), 0.1), (s, s * 0.85, s * rr.uniform(0.4, 0.62)), 520 + i, 11)
    LIGHTS.append(((px, py - 1, 5.0), 1500, (0.80, 0.95, 0.22)))
    LIGHTS.append(((0, 34.0, 20.0), 900, (0.95, 0.88, 0.25)))
    LIGHTS.append(((0, 45, 29.0), 1500, (0.95, 0.85, 0.25)))
    # ---- shelf fungi: steps from the left ledge (11) round the back of the left half up to the stump's rim, and on the right
    G = 'huby'
    for i, (deg, z) in enumerate(STEPS):
        a = math.radians(deg)
        fungus(T.on(z + 0.6, a, 0.92), a, 5.0 if i else 5.4, 930 + i, 1.25)
    for i, (deg, z, R) in enumerate(((-50, 12.5, 4.8), (-34, 18.5, 4.2), (-55, 24.0, 3.4), (-10, 10.5, 4.4), (-132, 21.5, 4.4), (-122, 14.5, 3.6))):
        a = math.radians(deg)
        fungus(T.on(z + 0.6, a, 0.92), a, R, 960 + i, 1.0)
        slime(T.on(z - 0.5, a, 1.12), 4.5, 970 + i, n=2)
    # steps round the hollow tree on the right ledge (p2): 5.5 -> 25
    t = TREES['p2']
    for i in range(6):
        a = math.radians(140 + 42 * i)
        z = 8.6 + 3.2 * i
        fungus(t.on(z - t.z, a, 0.9), a, 4.5, 990 + i, 1.25)
        if i in (2, 3, 4):
            slime(t.on(z - t.z - 1.0, a, 1.35), 3.4, 980 + i, n=2)
    TREES['pniak'] = T


STEPS = [(196, 14.4), (172, 18.2), (148, 21.5), (124, 24.4), (100, 27.2), (83, 29.6)]


# ---------------------------------------------------------------- arches, slime, burrows, the ghouls' things
def arch(P, r0, r1, seed, m='korzen'):
    """A great pale root arching over a way: a smooth curve through P, side rootlets, slime under it."""
    rr = random.Random(seed)
    V = [Vector(p) for p in P]
    Q = []
    for i in range(len(V) - 1):
        a, b_, c, d = V[max(0, i - 1)], V[i], V[i + 1], V[min(len(V) - 1, i + 2)]
        for t in (0.0, 0.5):
            Q.append(0.5 * ((2 * b_) + (c - a) * t + (2 * a - 5 * b_ + 4 * c - d) * t * t + (3 * b_ - a - 3 * c + d) * t ** 3))
    Q.append(V[-1])
    n = len(Q) - 1
    for i in range(n):
        ra, rb = (r0 + (r1 - r0) * (j / n) for j in (i, i + 1))
        limb(m, Q[i], Q[i + 1] + (Q[i + 1] - Q[i]).normalized() * rb * 0.3, ra, rb, 7)
    for k in range(2, n, 2):
        d = Vector((rr.uniform(-1, 1), rr.uniform(-1, 1), rr.uniform(0.3, 1.0))) * rr.uniform(2.0, 3.6)
        limb('korzen2', Q[k], Q[k] + d, 0.4, 0.07, 4)
    return Q


def arches():
    global G
    G = 'korzenie_luki'
    g = ground_z
    a1 = arch([(-19.5, -50, g(-19, -50) - 1), (-17.5, -48, 9.0), (-10.5, -48.5, 15.0), (-3, -46, 20.5), (6, -47.5, 18.0), (12.5, -46, 12.0), (15.5, -49, 4.5), (18.5, -52, g(18, -52) - 1)], 2.3, 0.9, 61)
    a2 = arch([(21, -44, g(21, -44) - 1), (18.5, -43, 12), (12, -45, 20.5), (3, -44, 24.0), (-5.0, -46.5, 21.0), (-12, -43.5, 21.5), (-19.5, -43, 14), (-24, -40, g(-24, -40) - 1)], 2.0, 0.8, 62, 'korzen2')
    a3 = arch([(-29.5, -2, g(-29, -2) - 1), (-31, -3.5, 15), (-36, -4.5, 19), (-42, -5, 14.5), (-44, -5, 8)], 1.5, 1.1, 63)
    a4 = arch([(29.6, 9, g(29, 9) - 1), (31, 8.5, 16), (36, 9, 20.5), (42, 11, 17), (46, 13, 11)], 1.5, 1.1, 64)
    G = 'sluz'
    for i, (Q, ks) in enumerate(((a1, (3, 5, 8, 9)), (a2, (4, 6, 9, 11)), (a3, (3, 5)), (a4, (3, 5)))):
        for k in ks:
            q = Q[k]
            slime((q.x, q.y, q.z - 0.6), 5.2 if i < 2 else 2.6, 1000 + 20 * i + k, n=2, spread=1.0)
    for i, (key, zz, a) in enumerate((('l1', 27, 0.6), ('l3', 25, -0.8), ('t2', 27, -1.7), ('p2', 24, 2.7), ('p1', 26, 2.4), ('t1', 36, -0.5))):
        T = TREES[key]
        slime(T.on(zz, a, 1.02), 7, 1090 + i, 0.32, 2, 1.4)


# x, y, the mouth's direction, size, floor
BURROWS = [(-27.5, 9.5, -0.2, 1.0), (28.6, 5.5, 3.2, 0.95), (-22.5, 24.5, -0.75, 0.95), (25.5, -36.5, 2.6, 0.85)]
PITS = [(-20.5, -8.5, 2.6), (20.5, -10.0, 2.4)]


def burrows():
    """The ghouls' hollows: dark holes dug into the banks with the thrown-out earth before them, and two dug-up pits."""
    global G
    G = 'nory'
    for i, (x, y, a, s) in enumerate(BURROWS):
        rr = random.Random(600 + i)
        with place((x + 2.4 * math.cos(a), y + 2.4 * math.sin(a), 0), rz=a):       # local +X out of the bank
            with scaled(s):
                hull('ziemia2', [(-4.5, sy * 6.2, z) for sy in (-1, 1) for z in (-0.5, 4)] + [(-0.2, sy * 5.6, -0.5) for sy in (-1, 1)] + [(-0.8, sy * 3.0, 6.6) for sy in (-1, 1)] + [(-4.5, 0, 9.5), (-4.5, 3, 8.5), (-4.5, -3, 8.5)])
                hull('ciemny', [(0.12 - 0.12 * abs(z) / 6, 3.1 * math.cos(t), z) for t, z in [(q, max(-0.2, 5.6 * math.sin(q))) for q in [j * math.pi / 8 for j in range(9)]]] + [(-2, 0, 1), (-2, 0, 3)])
                for k in range(8):                        # the rim: lumps of earth and stones
                    q = math.pi * (k + 0.2) / 7.4
                    rock(('ziemia', 'ziemia2', 'skala2', 'mech3')[k % 4], (0.1, 4.0 * math.cos(q), 5.9 * math.sin(q) + 0.3), (1.2, 1.5, 1.35), 620 + 10 * i + k, 9)
                root([(-1, -5.2, 5.5), (0.9, -2.2, 7.6), (0.9, 1.8, 7.3), (0.4, 4.6, 4.2), (1.4, 5.4, -0.4)], 0.65, 0.32, 'korzen', 5)
                for k, (px, py, r) in enumerate(((3.0, 4.2, 1.9), (4.6, 2.8, 1.3), (2.8, -4.3, 1.7), (4.8, -3.0, 1.1))):
                    rock(('sciolka3', 'ziemia2')[k % 2], (px, py, 0.05), (r * 1.3, r, r * 0.6), 660 + 10 * i + k, 10)
                for k in range(4):                        # claw furrows on the threshold
                    box('ziemia', (3.2, -1.3 + 0.85 * k, 0.05), (4.2, 0.28, 0.16), (0, 0, 0.05 * (k - 1.5)))
    for i, (x, y, r) in enumerate(PITS):
        rr = random.Random(690 + i)
        cyl('ciemny', (x, y, 0.1), r, 0.22, 9)
        for k in range(10):
            a = math.tau * k / 10
            s = rr.uniform(0.9, 1.5)
            rock(('sciolka3', 'ziemia2', 'ziemia')[k % 3], (x + r * 1.18 * math.cos(a), y + r * 1.1 * math.sin(a), 0.1), (s, s, s * 0.62), 700 + 20 * i + k, 9)


def urn(x, y, s, seed, tip=None, broken=False, z=None):
    z = ground_z(x, y) if z is None else z
    m, m2 = ('urna', 'urna2') if seed % 2 else ('urna2', 'urna')
    prof = [(0.55, 0), (1.0, 0.7), (1.15, 1.35), (0.85, 2.0), (0.5, 2.35), (0.72, 2.75)]
    n = 8
    with place((x, y, z + (0.75 * s if tip is not None else -0.1)), rz=tip or seed, rx=1.42 if tip is not None else 0.06):
        R = []
        for r, zz in prof:
            R.append([(r * s * math.cos(math.tau * k / n), r * s * math.sin(math.tau * k / n), zz * s) for k in range(n)])
        for i in range(len(R) - 1):
            for k in range(n):
                if broken and i > 1 and k in (0, 1, 2, 3):
                    continue
                q = [R[i][k], R[i][(k + 1) % n], R[i + 1][(k + 1) % n], R[i + 1][k]]
                c = sum((Vector(p) for p in q), Vector()) / 4
                face(m2 if i == 2 else m, q, (c.x, c.y, 0.001))
                if broken or i == 4:
                    face('ciemny', [Vector((p[0] * 0.93, p[1] * 0.93, p[2])) for p in q], (-c.x, -c.y, 0.001))
        poly('ciemny', [(p[0] * 0.98, p[1] * 0.98, p[2]) for p in R[4 if not broken else 1]])
    if broken:
        rr = random.Random(seed)
        for k in range(5):
            a, q = rr.uniform(0, 6.28), rr.uniform(1.4, 2.7) * s
            px, py = x + q * math.cos(a), y + q * math.sin(a)
            hull(m if k % 2 else m2, [(px + 0.45 * s * math.cos(t), py + 0.35 * s * math.sin(t), ground_z(px, py) + zz) for t in (a, a + 2, a + 4) for zz in (0.02, 0.16)])


def slab_glyph(x, y, w, h, rz, tilt, seed, kind, roll=0.0):
    """An old standing slab, its top worn round, with an invented sign cut in: rings, scales, a spiral of dashes."""
    rr = random.Random(seed)
    t = 0.9
    with place((x, y, ground_z(x, y) - 0.9), rz=rz, rx=tilt, ry=roll):
        out = [(-0.5, 0), (0.52, 0), (0.5, 0.45), (0.44, 0.72), (0.12, 0.86), (-0.16, 1.0), (-0.46, 0.97), (-0.5, 0.5)]
        P = [(u * w * rr.uniform(0.95, 1.04), v * h * rr.uniform(0.98, 1.02)) for u, v in out]
        hull('plyta' if seed % 2 else 'plyta2', [(u, sy * t * 0.5, v) for u, v in P for sy in (-1, 1)] + [(u * 0.92, -t * 0.62, v * 0.965 + 0.1) for u, v in P])
        yy = -t * 0.62 - 0.03

        def ln(a, b_, q=0.24):
            beam('glif', (a[0] * w, yy, a[1] * h), (b_[0] * w, yy, b_[1] * h), q, q)

        def arc(cx, cy, r, a0, a1, m=5):
            R = [(cx + r * math.cos(a0 + (a1 - a0) * i / m), cy + r * (w / h) * math.sin(a0 + (a1 - a0) * i / m)) for i in range(m + 1)]
            for p, q in zip(R, R[1:]):
                ln(p, q)
        if kind == 0:                                     # three waves, a slanted dash over them
            for j in range(3):
                W = [(-0.33 + 0.165 * i, 0.3 + 0.14 * j + (0.035 if i % 2 else -0.035)) for i in range(5)]
                for p, q in zip(W, W[1:]):
                    ln(p, q)
            ln((-0.26, 0.72), (-0.08, 0.80), 0.34)
        elif kind == 1:                                   # scales: rows of small arcs
            for j, n in enumerate((3, 2, 3)):
                for i in range(n):
                    arc((i - (n - 1) / 2) * 0.25, 0.32 + 0.16 * j, 0.1, 0.1, math.pi - 0.1, 3)
        else:                                             # a coil
            P2 = [(0.04 + 0.034 * i, 0.9 * i) for i in range(9)]
            C = [(r * math.cos(a), 0.5 + r * (w / h) * math.sin(a)) for r, a in P2]
            for p, q in zip(C, C[1:]):
                ln(p, q)
        hull('mech3' if seed % 2 else 'mech', [(u * 0.9, sy * t * 0.62, v + 0.12) for u, v in P[3:7] for sy in (-1, 1)] + [(u * 0.7, 0, v + 0.45) for u, v in P[3:7]])


def bone(x, y, a, s, seed, z=None):
    z = ground_z(x, y) if z is None else z
    with place((x, y, z + 0.2 * s), rz=a):
        limb('kosc', (-1.4 * s, 0, 0), (1.4 * s, 0, 0), 0.17 * s, 0.15 * s, 5)
        for sx in (-1, 1):
            for sy in (-1, 1):
                blob('kosc2', (sx * 1.45 * s, sy * 0.17 * s, 0.02), (0.26 * s, 0.22 * s, 0.22 * s), seed, 6)


def fern(x, y, s, seed):
    rr = random.Random(seed)
    z = ground_z(x, y)
    for k in range(6):
        a = k * math.tau / 6 + rr.uniform(-0.3, 0.3)
        c, sn = math.cos(a), math.sin(a)
        L = s * rr.uniform(0.85, 1.2)
        w = 0.15 * s
        p1 = (x + c * L * 0.5, y + sn * L * 0.5, z + 0.8 * s)
        p2 = (x + c * L, y + sn * L, z + 0.3 * s)
        m = 'paproc' if k % 2 else 'paproc2'
        face(m, [(x, y, z), (p1[0] - sn * w, p1[1] + c * w, p1[2]), (p1[0] + sn * w, p1[1] - c * w, p1[2])], (0, 0, 1))
        face(m, [(p1[0] - sn * w, p1[1] + c * w, p1[2]), p2, (p1[0] + sn * w, p1[1] - c * w, p1[2])], (0, 0, 1))


def lantern():
    """A rusty lantern on the top of a crooked leaning post, still burning."""
    global G
    G = 'latarnia'
    x, y = 13.5, -39.5
    with place((x, y, 0), rx=0.10, ry=0.2, rz=0.4):
        root([(0, 0, -0.8), (0.25, 0, 3.2), (-0.1, 0.1, 6.4)], 0.36, 0.26, 'kora_z', 6)
        for k in range(4):
            rock('skala2', (0.9 * math.cos(k * 1.6), 0.9 * math.sin(k * 1.6), 0.2), (0.7, 0.6, 0.5), 30 + k, 8)
        with place((-0.1, 0.1, 6.4), rx=0.12):
            cyl('rdza', (0, 0, 0), 0.85, 0.3, 6)
            cyl('ogien', (0, 0, 0.3), 0.5, 1.4, 6)
            for k in range(3):
                a = k * math.tau / 3
                box('metal', (0.66 * math.cos(a), 0.66 * math.sin(a), 1.0), (0.13, 0.13, 1.5))
            cyl('rdza', (0, 0, 1.7), 1.0, 0.75, 6, 0.22)
            cyl('metal', (0, 0, 2.4), 0.16, 0.4, 5)
    LIGHTS.append(((x + 0.8, y - 2.4, 7.4), 1500, (1.0, 0.62, 0.30)))


def snag(x, y, h, r, seed, lean=(0, 0)):
    """A thin dead trunk: a broken tip, a few bare twigs."""
    rr = random.Random(seed)
    z = ground_z(x, y)
    top = Vector((x + lean[0], y + lean[1], z + h))
    b0 = Vector((x, y, z - 1))
    limb('kora2' if seed % 2 else 'kora_z', b0, b0.lerp(top, 0.62), r, r * 0.6, 6)
    limb('kora', b0.lerp(top, 0.62), top, r * 0.6, 0.12, 5)
    for k in range(4):
        q = b0.lerp(top, rr.uniform(0.4, 0.88))
        a = seed + k * 2.2
        L = h * rr.uniform(0.12, 0.24)
        limb('kora_s', q, q + Vector((math.cos(a) * L, math.sin(a) * L, L * 0.55)), r * 0.3, 0.05, 4)


def small():
    global G
    G = 'purchawki'
    for i, (x, y, s, n) in enumerate(((-21.5, -21.5, 1.8, 6), (22.0, 3.0, 2.0, 6), (-17.5, 27.0, 1.7, 5), (20.5, 22.5, 1.8, 6), (-41.5, 9.0, 1.3, 4), (49, 39.0, 1.5, 4), (-15.5, -42.5, 1.2, 4), (22, -31.0, 1.3, 4), (-19.5, 37.0, 1.2, 4))):
        puffs(x, y, s, 1200 + i, n)
    G = 'urny'
    for i, (x, y, s, tip, br) in enumerate(((-25.6, -1.2, 1.35, None, False), (-23.0, 0.4, 1.0, 0.7, False), (-22.6, -15.5, 1.1, None, True), (24.4, 12.2, 1.4, None, False), (22.0, 13.6, 1.05, None, True), (24.6, -4.6, 1.1, 2.3, False),
                                           (-17.0, 20.0, 1.2, None, True), (18.8, -34.5, 1.15, None, False), (39.5, -8.5, 1.1, None, True))):
        urn(x, y, s, 1300 + i, tip, br)
    G = 'plyty'
    for i, (x, y, w, h, rz, tilt, kind, roll) in enumerate(((-12.6, -53.5, 4.2, 9.0, 0.35, -0.12, 0, 0.10), (13.2, -55.0, 4.0, 7.6, -0.42, 0.14, 2, -0.12), (-23.8, -13.5, 4.0, 7.2, 1.3, -0.16, 1, 0.08), (23.2, -16.0, 3.8, 6.8, -1.2, -0.18, 0, 0.1),
                                                          (40.5, 40.5, 3.8, 7.4, -0.75, -0.1, 1, 0.1), (17.0, 27.5, 3.6, 6.4, -0.6, -0.12, 2, -0.16))):
        slab_glyph(x, y, w, h, rz, tilt, 1401 + i, kind, roll)
    for i, (x, y, rz) in enumerate(((-19.0, 0.8, 0.5), (20.0, -23.0, 1.1))):       # fallen, broken slabs
        z = ground_z(x, y)
        with place((x, y, z + 0.35), rz=rz, rx=0.1):
            hull('plyta2', [(u, v, zz) for u, v in ((-3, -1.7), (0.2, -1.8), (0.7, -0.2), (0.1, 1.7), (-2.8, 1.5)) for zz in (-0.4, 0.4)])
        with place((x, y, z + 0.3), rz=rz + 0.16, ry=0.08):
            hull('plyta', [(u, v, zz) for u, v in ((1.0, -1.7), (3.2, -1.4), (3.6, 0.4), (2.6, 1.6), (0.8, 1.5), (1.4, -0.1)) for zz in (-0.4, 0.4)])
    G = 'kosci'
    for i, (x, y, a, s) in enumerate(((-24.5, -9.5, 0.4, 1.1), (-23.6, -12.0, 1.7, 0.9), (24.6, 4.8, 2.4, 1.1), (23.4, 7.8, 0.6, 0.9), (-18, 18.6, 1.0, 1.0), (19.6, -33.0, 0.3, 0.9), (17.6, -10.5, 1.3, 1.0), (-16.6, 9.0, 2.2, 0.9))):
        bone(x, y, a, s, 1500 + i)
    G = 'uschniete'
    for i, (x, y, h, r, l_) in enumerate(((-58, -20, 27, 0.9, (3, 1)), (-60, 20, 31, 1.0, (4, -2)), (-37, 57, 34, 1.1, (3, -4)), (57, -22, 25, 0.9, (-4, 1)), (60, 26, 30, 1.0, (-5, -2)), (35, 58, 33, 1.0, (-2, -5)), (-24, -56, 17, 0.7, (3, 2)),
                                         (26, -57, 18, 0.7, (-3, 3)), (13, 63, 28, 0.9, (2, -3)), (-54, 46, 24, 0.9, (4, -2)))):
        snag(x, y, h, r, 1600 + i, l_)
    G = 'runo'
    rr = random.Random(151)
    n = k = 0
    while n < 48 and k < 6000:
        k += 1
        x, y = rr.uniform(-60, 60), rr.uniform(-60, 56)
        d = bank_d(x, y)
        if way_free(x, y, 3.2) or ramp_d(x, y) < 2.6 or edge_k(x, y) > 0.93 or math.hypot(x - STUMP[0], y - STUMP[1]) < 17 or (d < 0 and d < -5):
            continue
        if any(math.hypot(x - q[0], y - q[1]) < 8 for q in BURROWS + list(GIANTS.values())):
            continue
        if max(abs(ground_z(x + 1, y) - ground_z(x - 1, y)), abs(ground_z(x, y + 1) - ground_z(x, y - 1))) > 2.0:
            continue
        fern(x, y, rr.uniform(1.6, 2.7), 1700 + n)
        n += 1


# ---------------------------------------------------------------- render-only context
# the game's terrain round the suggested placement, studs over the floor: rows y -300..300, columns x -300..300, step 12
TERRAIN = """
-4 -3 -3 -4 -5 -7 -11 -8 -6 -4 -3 -3 -2 -2 -4 -6 -8 -9 -11 -14 -12 -13 -15 -14 -15 -15 -12 -16 -15 -13 -11 -8 -5 -4 -2 -1 -2 -2 -2 -1 -2 -2 -2 -3 -3 -3 -3 -3 -2 -2 -2
-4 -3 -3 -5 -7 -8 -11 -7 -5 -3 -3 -3 -2 -3 -4 -5 -8 -10 -13 -15 -15 -12 -13 -15 -15 -12 -14 -15 -14 -14 -12 -10 -7 -5 -4 -2 -3 -2 -2 -1 -1 -2 -2 -3 -3 -2 -2 -2 -1 -1 0
-3 -3 -4 -6 -8 -11 -8 -6 -5 -3 -3 -3 -3 -3 -4 -6 -9 -11 -14 -15 -15 -15 -12 -14 -15 -13 -14 -15 -14 -14 -13 -11 -8 -6 -4 -3 -3 -2 -1 -1 -2 -2 -2 -1 -1 -1 -2 -2 -1 -1 2
-3 -3 -6 -8 -11 -8 -7 -5 -3 -3 -3 -2 -3 -4 -5 -6 -9 -11 -14 -15 -16 -16 -16 -15 -15 -15 -14 -14 -14 -14 -13 -11 -9 -6 -4 -3 -3 -2 -1 -2 -1 -2 -1 -0 -0 -0 -1 -2 -1 -1 2
-3 -3 -7 -11 -8 -7 -5 -4 -3 -3 -3 -3 -3 -3 -5 -7 -9 -11 -14 -16 -16 -17 -16 -15 -15 -15 -13 -10 -11 -11 -11 -11 -9 -7 -4 -3 -3 -2 -2 -1 -1 -2 -1 -0 1 0 -1 -1 -1 0 3
-3 -5 -10 -9 -7 -5 -4 -4 -3 -2 -3 -3 -3 -2 -4 -6 -8 -11 -14 -15 -16 -16 -13 -15 -15 -15 -15 -14 -14 -14 -14 -12 -9 -6 -4 -3 -3 -2 -2 -2 -1 -1 -0 0 0 0 -0 -1 -1 1 4
-7 -9 -10 -7 -6 -4 -3 -3 -3 -2 -3 -3 -3 -3 -3 -5 -8 -11 -12 -14 -14 -13 -16 -17 -16 -12 -16 -15 -15 -15 -15 -13 -10 -6 -3 -3 -2 -2 -1 -1 -1 -0 -0 1 0 -0 0 -0 -0 0 4
-8 -11 -7 -6 -4 -4 -3 -3 -3 -2 -2 -3 -3 -2 -4 -5 -8 -10 -11 -11 -13 -16 -16 -16 -16 -15 -16 -15 -15 -15 -15 -14 -11 -7 -4 -3 -2 -1 -1 -1 -1 0 1 1 0 1 1 -0 -0 -0 1
-11 -8 -6 -5 -3 -3 -3 -3 -2 -2 -2 -2 -1 -2 -3 -4 -6 -8 -8 -12 -14 -16 -16 -15 -16 -15 -14 -15 -14 -15 -14 -13 -11 -7 -5 -3 -2 -2 -2 -2 -1 -0 -0 0 1 1 0 0 -0 -1 0
-8 -7 -5 -3 -3 -2 -2 -3 -3 -3 -2 -2 -1 -2 -2 -3 -4 -5 -7 -9 -13 -14 -15 -16 -15 -14 -15 -15 -14 -14 -14 -13 -10 -5 -3 -3 -2 -2 -1 -1 -1 -1 -1 -0 0 0 -0 -0 -1 -1 -0
-7 -6 -4 -3 -3 -3 -2 -2 -2 1 3 3 -0 -0 -1 -1 -2 -3 -5 -9 -13 -15 -14 -15 -16 -14 -14 -15 -14 -14 -15 -13 -8 -3 -2 -1 -2 -1 -1 -1 -1 -1 -1 -1 -0 -0 0 -0 -1 -1 0
-6 -5 -3 -2 -2 -2 -3 -2 -1 5 7 7 4 0 1 -0 -1 -2 -2 -7 -11 -13 -14 -15 -15 -14 -14 -14 -14 -14 -14 -12 -6 -2 -1 -1 -0 -0 -1 -1 -1 -1 -2 -1 -1 -0 0 -0 -1 -1 1
-5 -4 -3 -3 -2 -2 -2 -2 0 7 7 8 9 3 2 1 1 -0 -1 -3 -6 -10 -11 -12 -13 -13 -13 -12 -13 -13 -12 -10 -3 -0 0 0 0 0 -1 -1 -1 -1 -1 -1 -2 -1 -0 -1 -1 -0 2
-4 -3 -3 -2 -2 -2 -2 -2 1 7 7 8 10 6 2 2 1 1 0 -0 -2 -6 -6 -6 -7 -7 -6 -5 -6 -7 -7 -3 -1 -1 -1 0 0 0 -1 -1 -1 -1 -2 -1 -2 -1 -1 -1 -0 1 3
-4 -4 -3 -3 -2 -1 -1 -1 -1 6 7 9 10 7 3 3 2 1 1 -0 -0 -3 -1 -1 -1 -1 -1 -1 -2 -2 -1 -1 -1 -1 -0 1 1 0 0 -1 -1 -2 -2 -2 -2 -1 -1 -0 1 2 4
-5 -4 -3 -3 -2 -2 -1 -1 -1 3 7 8 10 6 3 2 1 1 0 -1 -0 -0 -0 -0 -0 1 0 -0 -2 -0 -1 -1 -1 -2 -0 1 1 0 -1 -1 -2 -3 -2 -3 -2 1 4 5 3 2 4
-7 -6 -4 -2 -2 -3 -2 -2 -2 -1 4 7 7 3 2 1 1 1 1 0 -1 0 0 0 1 1 1 0 -1 -1 -1 -1 -1 -1 -1 -0 -1 -1 -2 -2 -3 -4 -4 -4 2 6 7 8 6 2 2
-7 -8 -9 -7 -3 -2 -2 -2 -2 -1 -0 2 2 1 2 2 1 1 1 -0 -0 -0 0 1 0 0 1 0 -0 -0 0 -0 -1 -1 -2 -1 -1 -2 -2 -3 -4 -4 -4 -1 5 6 7 7 7 3 3
-7 -9 -10 -9 -5 -2 -2 -2 -1 -2 -2 -1 -1 1 1 2 1 0 1 0 -0 -0 0 0 -1 -1 -1 -1 -0 0 0 -1 -1 -1 -2 -2 -1 -2 -2 -2 -3 -4 -4 0 5 6 7 8 7 2 3
-7 -9 -8 -8 -6 -2 -2 -2 -1 -1 -2 -2 -1 -0 1 2 1 0 1 1 1 0 0 -0 -1 -2 -1 -1 -1 -1 -0 -2 -2 -2 -1 -2 -2 -1 -2 -2 -2 -3 -3 -0 4 6 7 8 4 0 2
-7 -8 -9 -9 -9 -5 -2 -2 -2 -2 -2 -1 -1 -1 0 2 1 1 1 1 1 0 1 0 -1 -2 -1 -1 -1 -0 -1 -2 -2 -2 -1 -1 -1 -1 -1 -1 -1 -2 -3 -3 0 3 5 3 1 1 2
-7 -7 -8 -8 -9 -8 -5 -4 -2 -1 -1 -1 -1 -1 1 2 1 1 1 1 1 1 1 1 0 -0 -1 -1 -1 -1 -1 -1 -2 -2 -1 -0 -1 -0 -0 -0 -1 -2 -3 -3 -2 -2 1 1 1 1 3
-9 -8 -8 -7 -9 -8 -6 -6 -5 -4 -3 -2 -1 -0 0 1 1 1 1 1 1 1 1 1 0 -0 -0 -0 -0 -1 -1 -0 -0 -0 -1 0 0 0 -0 -0 -0 -1 -2 -3 -2 -2 -0 0 1 0 2
-9 -10 -9 -7 -8 -9 -8 -8 -6 -4 -3 -2 -2 -1 -0 1 1 1 0 1 1 1 2 1 0 0 -0 0 1 0 -0 0 -0 -0 0 0 0 0 1 0 0 -0 -1 -2 -2 -2 -1 -0 -0 -1 1
-9 -10 -9 -8 -8 -9 -8 -9 -6 -4 -3 -3 -2 -1 -1 0 1 1 1 1 1 1 1 1 0 0 0 1 1 0 0 0 -1 -1 -0 -1 -0 1 1 1 0 -0 -2 -1 -2 -2 -2 -1 -0 -0 1
-10 -8 -8 -8 -8 -9 -9 -6 -3 -3 -3 -2 -2 -1 -0 0 0 0 0 0 0 0 1 0 0 1 1 1 1 1 1 -0 -1 -1 -1 -1 0 1 1 0 0 -1 -2 -2 -2 -1 -1 -0 0 1 2
-10 -8 -7 -8 -7 -9 -9 -6 -4 -3 -2 -2 -2 -2 -0 0 -0 -0 -1 -1 -0 -1 -1 -1 -1 0 1 2 2 2 1 0 0 0 -0 -0 0 1 1 1 0 -1 -2 -2 -2 -2 -1 -1 -0 1 1
-9 -8 -6 -7 -8 -8 -8 -7 -5 -3 -2 -2 -1 -2 -1 0 -0 -1 -0 -1 -1 -2 -1 -1 -0 0 0 1 1 2 1 0 1 1 2 1 0 0 0 1 1 0 -1 -2 -3 -2 -2 -1 -0 0 1
-9 -9 -7 -6 -7 -6 -7 -7 -7 -4 -2 -2 -1 -1 -0 -0 -1 -1 0 -1 -1 -1 -2 1 4 6 7 4 2 2 3 2 2 3 3 2 1 0 1 1 1 1 -1 -2 -3 -2 -2 -2 -1 -1 0
-8 -8 -7 -6 -6 -5 -5 -5 -6 -4 -2 -2 -1 -1 -0 -0 -0 1 1 0 -0 -0 1 7 8 8 9 9 4 3 4 4 5 5 4 2 1 1 1 2 1 1 0 -1 -2 -2 -2 -2 -2 -1 -0
-8 -8 -7 -8 -6 -5 -3 -2 -3 -4 -2 -1 -2 -2 1 4 4 2 0 0 0 0 3 8 8 8 8 9 5 4 5 6 7 6 4 3 2 1 2 2 1 1 1 0 -0 -2 -1 -1 -2 -2 0
-9 -7 -8 -8 -6 -3 -3 -2 -2 -3 -1 -1 -1 -2 3 8 8 6 1 0 -0 -0 1 6 8 8 8 7 2 3 4 6 7 7 5 4 2 2 1 1 0 0 0 -0 -0 -1 -0 -0 -0 -0 0
-9 -8 -7 -10 -7 -3 -3 -2 -2 -2 -2 -1 -2 -1 5 8 8 9 4 -0 -0 -0 -1 2 5 6 5 2 1 3 5 7 11 7 6 5 3 1 -0 -0 -0 0 -0 -1 -1 -0 -0 -0 1 1 2
-8 -7 -7 -9 -6 -3 -3 -4 -4 -2 -2 -1 -2 -1 5 7 8 8 6 -1 -0 -0 -1 -1 -0 -0 -0 0 1 4 6 7 15 7 6 6 4 3 1 -1 -1 -1 -1 -2 -1 -1 0 1 3 3 4
-7 -7 -7 -6 -5 -3 -2 -3 -4 -3 -3 -2 -1 -1 4 7 8 7 5 -1 -1 -1 -1 -1 -0 -1 -1 -0 1 4 6 7 16 11 7 7 6 4 2 0 -1 -1 -1 -2 -1 0 1 3 4 5 5
-7 -7 -7 -7 -5 -3 -3 -3 -3 -3 -3 -2 -1 -1 1 6 7 7 5 0 0 -1 -0 -0 -0 -0 -0 0 1 4 6 9 19 17 9 8 8 6 5 3 1 1 1 0 1 2 4 5 6 5 4
-7 -7 -7 -8 -6 -4 -3 -3 -3 -3 -3 -2 -2 -1 -1 2 6 6 2 -0 -0 1 -0 0 0 -0 0 1 2 5 7 12 23 25 18 10 8 8 7 5 4 3 3 4 4 5 7 9 8 5 4
-7 -7 -7 -7 -5 -3 -3 -3 -4 -3 -3 -3 -2 -1 -1 -1 1 1 -1 -0 -0 -0 -0 0 0 0 0 1 4 5 6 16 27 33 27 22 15 8 7 7 6 5 6 7 8 10 16 26 31 5 4
-7 -7 -7 -6 -4 -3 -4 -4 -4 -3 -3 -3 -2 -2 -2 -1 -2 -2 -2 -1 -0 -1 0 1 0 0 1 3 4 5 8 20 28 38 38 31 28 23 19 17 14 15 17 23 30 41 55 63 59 5 3
-8 -8 -8 -6 -4 -3 -4 -4 -3 -3 -4 -3 -3 -2 -2 -2 -2 -2 -1 -1 -1 -0 0 0 0 0 3 4 5 6 13 25 36 42 44 42 39 35 35 34 32 37 45 55 64 73 79 79 72 40 4
-8 -9 -10 -8 -5 -3 -3 -4 -4 -3 -3 -3 -2 -3 -2 -2 -2 -2 -1 -1 -1 -1 -1 -1 -0 2 3 5 6 13 24 30 39 46 49 47 45 43 41 40 42 52 66 78 84 85 86 85 77 71 5
-7 -10 -10 -7 -4 -3 -3 -4 -3 -3 -2 -3 -3 -3 -3 -2 -2 -2 -2 -1 -1 -2 -1 -0 1 4 5 6 11 23 31 36 41 48 51 50 48 48 46 44 46 59 75 87 90 89 87 87 82 75 59
-7 -7 -6 -4 -3 -3 -3 -3 -3 -3 -2 -2 -3 -3 -2 -2 -2 -2 -2 -1 -1 -0 1 2 5 6 7 9 20 30 33 36 41 49 51 53 51 51 49 48 48 58 74 87 92 89 87 88 87 81 75
-4 -3 -3 -3 -3 -3 -3 -3 -3 -3 -3 -2 -2 -2 -1 -1 -1 -0 -1 -0 0 1 2 4 6 7 11 18 26 34 36 37 42 50 54 57 55 54 52 50 49 54 69 83 91 92 90 89 87 83 78
-4 -4 -3 -3 -3 -3 -3 -3 -3 -2 -1 -1 -1 0 1 1 1 1 2 1 2 4 4 4 6 13 25 31 34 37 38 39 44 51 56 63 62 58 56 52 51 52 62 77 90 96 96 93 89 86 81
-3 -4 -3 -3 -3 -3 -3 -2 -1 -0 0 1 1 2 3 3 3 3 4 3 4 5 5 7 13 25 33 37 38 39 41 42 46 51 54 59 65 64 60 56 54 54 56 70 86 95 100 97 92 87 84
-4 -4 -3 -3 -3 -3 -2 -1 0 2 2 2 3 4 4 5 5 5 4 4 6 8 12 18 27 33 39 40 41 42 43 45 49 53 55 57 60 64 64 60 56 55 54 63 79 90 99 100 95 89 86
-4 -4 -4 -4 -3 -2 -1 0 2 3 4 4 4 4 8 11 13 12 10 15 19 23 27 30 36 40 41 42 43 44 47 50 54 58 59 57 59 63 66 64 60 58 58 60 71 82 94 102 99 92 89
-4 -4 -4 -3 -1 -0 1 3 5 5 6 5 10 15 21 25 26 27 27 28 30 31 35 37 40 42 43 42 44 47 50 53 56 60 63 60 60 62 65 66 63 62 61 60 62 72 85 97 102 96 91
-4 -4 -3 -1 1 2 4 5 6 6 11 19 25 29 30 30 33 32 32 33 36 38 41 42 44 45 45 45 46 48 50 53 56 60 62 64 64 65 66 65 63 62 61 60 58 64 75 90 101 99 93
-3 -2 -1 1 3 4 5 5 9 17 25 31 31 34 35 36 36 36 36 37 39 41 44 47 49 49 49 49 50 52 54 56 57 58 59 61 62 62 63 64 63 60 60 60 58 58 68 82 95 99 94
"""
TG = [[float(v) for v in row.split()] for row in TERRAIN.strip().split('\n')]


def ctx_z(x, y):
    i, j = max(0.0, min(49.999, (x + 300) / 12)), max(0.0, min(49.999, (y + 300) / 12))
    a, b_ = int(i), int(j)
    u, v = i - a, j - b_
    return ((TG[b_][a] * (1 - u) + TG[b_][a + 1] * u) * (1 - v) + (TG[b_ + 1][a] * (1 - u) + TG[b_ + 1][a + 1] * u) * v)


def ghoul(x, y, rz, s=1.0):
    """A crouched figure for scale only."""
    with place((x, y, ground_z(x, y)), rz=rz):
        with scaled(s):
            hull('c_ghoul', [(sx * 0.75, yy, z) for sx in (-1, 1) for yy, z in ((-0.9, 3.6), (0.2, 4.4), (0.8, 2.2), (0.0, 2.0))])
            blob('c_ghoul', (0, -1.55, 4.2), (0.62, 0.72, 0.7), 3, 12)
            for sx in (-1, 1):
                root([(sx * 0.8, -0.5, 3.8), (sx * 1.35, -1.0, 2.2), (sx * 1.0, -1.9, 0.6)], 0.3, 0.2, 'c_ghoul', 5)
                root([(sx * 0.45, 0.4, 2.2), (sx * 0.8, -0.5, 1.2), (sx * 0.6, 0.2, 0)], 0.42, 0.25, 'c_ghoul2', 5)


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
                if k < 1.25:                    # meets the model's edge
                    g = ground_z(px, py) if k < 1 else ground_z(px / k, 1 + (py - 1) / k)
                    z += (g - 0.25 - z) * (1 - smooth((k - 1.0) / 0.25))
                    if k < 0.985:
                        z -= 1.5
                q.append((px, py, z))
            steep = max(p[2] for p in q) - min(p[2] for p in q) > 6.5
            fl = y < 0
            road = fl and abs(x + f / 2) < 5 + 2 * math.sin(y * 0.05)
            face('c_cliff' if steep else ('c_road' if road else rr.choice(('c_g1', 'c_g2', 'c_g3') if fl else ('c_g1', 'c_g2'))), q, (0, 0, 1))
    poly('c_g1', [(4000 * math.cos(a), 4000 * math.sin(a), -9) for a in [i * math.tau / 24 for i in range(24)]])
    k = 0
    while k < 260:
        a, d = rr.uniform(0, math.tau), rr.uniform(74, 290)
        x, y = math.cos(a) * d, math.sin(a) * d
        if edge_k(x, y) < 1.12 or (y < -40 and abs(x) < 34 + 0.12 * abs(y)):
            k += 0 if rr.random() < 0.8 else 1
            continue
        z = ctx_z(x, y)
        h = rr.uniform(24, 42) * (0.7 if y < -60 and abs(x) < 90 else 1)
        limb('c_trunk', (x, y, z - 1), (x, y, z + h * 0.3), 1.0, 0.7, 5)
        for q in range(3):
            cyl('c_pine' if (k + q) % 2 else 'c_pine2', (x, y, z + h * (0.18 + 0.25 * q)), h * (0.22 - 0.05 * q), h * 0.4, 6, 0.0, (0, 0, rr.uniform(0, 1)))
        k += 1
    for k in range(12):
        x = -1500 + k * 270 + rr.uniform(-60, 60)
        y = 1300 + rr.uniform(-150, 150)
        cyl('c_far' if k % 2 else 'c_far2', (x, y, -5), rr.uniform(230, 320), rr.uniform(260, 400), 6, 0.0, (0, 0, k * 0.4))
    for (fx, fy, frz) in ((3.0, -47.0, 0.1),):
        with place((fx, fy, ground_z(fx, fy)), rz=frz):
            boxr('c_man', -0.55, -0.05, -0.3, 0.3, 0, 2.2)
            boxr('c_man', 0.05, 0.55, -0.3, 0.3, 0, 2.2)
            boxr('c_man', -0.65, 0.65, -0.38, 0.38, 2.2, 4.0)
            boxr('c_man', -1.0, -0.68, -0.3, 0.3, 2.0, 3.9)
            boxr('c_man', 0.68, 1.0, -0.3, 0.3, 2.0, 3.9)
            box('c_man', (0, 0, 4.5), (0.8, 0.8, 1.0))
    ghoul(-15.5, 2.0, 0.9, 1.25)
    ghoul(13.5, -3.0, -0.9, 1.2)
    ghoul(-27.0, -10.5, 1.2, 1.15)


HAZE = '#6F90A6'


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
    """Render only (after the export): haze by distance, thicker near the gully's bottom, in every material."""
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
        dens = mth('ADD', mth('MULTIPLY', low, 0.0022), 0.0009)
        fac = mth('MINIMUM', mth('SUBTRACT', 1.0, mth('EXPONENT', mth('MULTIPLY', mth('MULTIPLY', cam.outputs['View Distance'], dens), -1.0))), 0.86)
        em = N.new('ShaderNodeEmission')
        em.name = 'haze'
        em.inputs['Color'].default_value = (*lin(HAZE), 1)
        em.inputs['Strength'].default_value = 0.42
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
    stops = [(0.0, '#8E8A92'), (0.05, '#6E7A92'), (0.16, '#475876'), (0.4, '#283654'), (1.0, '#141C32')]
    cr.elements[0].position, cr.elements[0].color = stops[0][0], (*lin(stops[0][1]), 1)
    cr.elements[1].position, cr.elements[1].color = stops[-1][0], (*lin(stops[-1][1]), 1)
    for pos, hx in stops[1:-1]:
        e = cr.elements.new(pos)
        e.color = (*lin(hx), 1)
    bg.inputs['Strength'].default_value = 1.6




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
    sc.view_settings.exposure = float(arg('--exposure', '1.0'))
    setup_world()
    for name, e, col, rot in (('sun', 3.6, (1.0, 0.74, 0.52), (41, 0, 2)), ('fill', 1.5, (0.52, 0.70, 1.0), (50, 0, -58))):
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
        ((-10.0, -112.0, 68.0), (0.0, 6.0, 21.0), 24, 'PERSP'),      # (1) the whole grove from above the way in
        ((-11.0, -22.0, 8.5), (1.0, 34.0, 17.0), 20, 'PERSP'),        # (2) the plaza: the split stump and its pool
        ((9.0, -27.0, 8.5), (47.5, -2.0, 21.5), 20, 'PERSP'),         # (3) a sleeping ent and the fungus steps on the right ledge
        ((2.0, -80.0, 5.6), (0.0, 0.0, 20.0), 19, 'PERSP'),          # (4) player eye on the approach road
        ((0.0, 0.0, 300.0), (0.0, 0.0001, 0.0), 0, 'ORTHO'),         # (5) top-down check: --shots 5 --out <dir>, not committed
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
    rocks()
    giants()
    stump()
    arches()
    burrows()
    lantern()
    small()
    sc = bpy.context.scene
    model = bpy.data.collections.new('zgnily_gaj')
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
    # the plaza and the way in are flat and empty; the ramps and the fungus steps can be walked (nothing above them)
    dg = bpy.context.evaluated_depsgraph_get()

    def probe(name, pts, top, tol):
        bad = set()
        for x, y, z in pts:
            hit, loc, _, _, ob, _ = sc.ray_cast(dg, Vector((x, y, z + top)), Vector((0, 0, -1)))
            if not hit or abs(loc.z - z) > tol:
                bad.add((round(x), round(y), ob.name if ob else None, round(loc.z - z, 1)))
        print('OPEN', name, 'ok' if not bad else sorted(bad, key=str)[:14])
    probe('plaza', [(PLAZA[0] + r * math.cos(a), PLAZA[1] + r * math.sin(a), 0) for r in (0, 4, 8, 12, 14) for a in [i * math.tau / 24 for i in range(24)]], 9.5, 0.2)
    probe('way in', [(x, y, 0) for y in range(-64, -20, 2) for x in (-4, -2, 0, 2, 4)], 12, 0.2)
    st = TREES['pniak']
    probe('fungus steps', [tuple(st.on(z + 0.6, math.radians(d), 1.0) + Vector((math.cos(math.radians(d)) * 2, math.sin(math.radians(d)) * 2, 0))) for d, z in STEPS], 7, 0.3)
    p2 = TREES['p2']
    probe('fungus steps right', [tuple(p2.on(8.6 + 3.2 * i - p2.z, math.radians(140 + 42 * i), 1.0) + Vector((math.cos(math.radians(140 + 42 * i)) * 2.5, math.sin(math.radians(140 + 42 * i)) * 2.5, 0))) for i in range(6)], 7, 0.3)
    for i, (hw, P) in enumerate(RAMPS):
        pts = []
        for a, b_ in zip(P, P[1:]):
            L = math.hypot(b_[0] - a[0], b_[1] - a[1])
            for t in [k / 8 for k in range(9)]:
                for o in (-2, 0, 2):
                    pts.append((a[0] + (b_[0] - a[0]) * t - (b_[1] - a[1]) / L * o, a[1] + (b_[1] - a[1]) * t + (b_[0] - a[0]) / L * o, a[2] + (b_[2] - a[2]) * t))
        probe('ramp %d' % i, pts, 7.5, 1.3)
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
