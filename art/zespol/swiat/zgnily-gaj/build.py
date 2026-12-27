"""Zgniły Gaj v02 (swiat.zgnily-gaj): the Rotting Grove of Mroczny Bór (duskwood_heart, lvl 26-33), the home of the rot
ents, where the forest's sickness spreads.

A ring of eight colossal dead trees (45-65 tall) on earth banks leans together over a floor of leaf mould; three of them
carry a sleeping face. Against the back wall stands the Mother: the oldest ent, dead on her feet, a hollow bole 28 across
whose mouth has fallen open. Thick slime runs from it in layered ropes into a pool in the crook of her arms and over its
dam into the basin between her hands: the Elite's place (flat, solid), its bank crowned with crusted roots and spore pods.
Channels carry the slime on over the plaza, past a cart, a well, a chest, arms and helmets the grove has swallowed. Ents'
prints lead in from the gate of wound roots; two torn holes show where they grew, a young one asleep in the left one.
Terraces on both sides (left 0 -> 7 -> 11, right 0 -> 5.5 -> 10 -> 16), shelf fungi climbed round the Mother and one tree.
v01 (2026-12-22; its script: this file's history) had a split stump with a sap fall, ghoul burrows, urns, slabs with signs.

Units: 1 Blender unit = 1 stud. Origin = the middle of the grove at the floor's level; the approach from -Y. Blender Z
up, the GLB is Y up (game x, z, -y). One object per element group (gaj_<group>), own material slots, object origin =
bottom centre; the 1-stud marker `world_rotting_grove_01__ref` at the origin.

    /tmp/bpyenv/bin/python build.py --ver v02 [--no-render] [--samples 24] [--shots 1234] [--res 50] [--out dir] [--dbg cams]

Renders (Cycles): _1 the whole grove from above the way in, _2 the Mother from the plaza, _3 a sleeping ent and the fungus
steps on the right ledge, _4 player eye on the approach. The context ground is the game's own terrain (Logic/RegionTerrain,
sampled at the suggested placement); the haze is render-only. Montage: python3 montage.py v02 "<tris>"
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
VER = arg('--ver', 'v02')
SAMPLES = int(arg('--samples', '24'))
RENDER = '--no-render' not in argv
REF = 'world_rotting_grove_01'
PREFIX = 'gaj_'

PAL = {
    # leaf mould, trodden earth, black mud, moss; `trawa_b`: the forest's own floor along the outline
    'sciolka': '#3B312B', 'sciolka2': '#453930', 'ziemia': '#2E2725', 'ziemia2': '#383029', 'ciemny': '#121114', 'bloto': '#292320', 'slad': '#2C2521',
    'sciezka': '#5E4F41', 'mech': '#526331', 'mech2': '#67773A', 'mech3': '#3E4A2D', 'trawa_b': '#36462B',
    # slate
    'skala': '#41443F', 'skala2': '#363936', 'skala3': '#4C4F48',
    # dead wood: brown-grey bark in three tones, bare worn wood, rot; roots
    'kora': '#675E56', 'kora2': '#4D443E', 'kora_z': '#2D2827', 'kora_s': '#83755F', 'prochno': '#241D1B', 'korzen': '#6A5C4B', 'korzen2': '#4F4338',
    # slime: a dark body, a middle tone, few bright runs; the glow only in the pods and the Mother's eyes; the pool's crust
    'sluz_c': '#2F3E1B', 'sluz': '#566B22', 'sluz_j': '#93A63E', 'zywica': '#B4CB52', 'crust': '#5C5436',
    # fungi, spore pods, dead leaves, ferns
    'huba': '#A4683C', 'huba2': '#7A4A31', 'huba_j': '#C9B188', 'strak': '#75633F', 'strak2': '#54472F',
    'lisc': '#8A5528', 'lisc2': '#694629', 'lisc3': '#A0713A', 'paproc': '#5B6434', 'paproc2': '#474D2B',
    # what the travellers left; plain old stones
    'deski': '#64503C', 'deski2': '#46382B', 'stal': '#6E747A', 'rdza': '#7A4A30', 'metal': '#3A3234', 'zloto': '#B08F3E', 'plotno': '#8A7C62',
    'plyta': '#6A6F70', 'plyta2': '#565B5E', 'ogien': '#FFB35C',
}
EMIT = {'zywica': 0.9, 'ogien': 5.0}
ROUGH = {'zywica': 0.3, 'sluz': 0.22, 'sluz_c': 0.2, 'sluz_j': 0.2, 'bloto': 0.85, 'slad': 0.85, 'ogien': 0.4, 'metal': 0.5, 'rdza': 0.7, 'stal': 0.45}
METAL = {'metal': 0.4, 'rdza': 0.2, 'stal': 0.5}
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


def hull(m, pts, M=None, drop=None):
    b = bmesh.new()
    vs = [b.verts.new(Vector(p) if M is None else M @ Vector(p)) for p in pts]
    r = bmesh.ops.convex_hull(b, input=vs)
    junk = list({g for g in r['geom_interior'] + r['geom_unused'] if isinstance(g, bmesh.types.BMVert)})
    if junk:
        bmesh.ops.delete(b, geom=junk, context='VERTS')
    bmesh.ops.dissolve_limit(b, angle_limit=0.01, verts=b.verts, edges=b.edges)
    bmesh.ops.recalc_face_normals(b, faces=b.faces)
    if drop is not None:                                  # the side lying against another body
        d = Vector(drop).normalized()
        bmesh.ops.delete(b, geom=[f for f in b.faces if f.normal.dot(d) > 0.75], context='FACES')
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
ELITE = (1.0, 8.6, 14.4)                     # the Elite's basin (Data/WorldModels camp.elite)
POOL = (0.0, 25.2, 11.6, 5.0)                # the pool under the Mother's mouth: x, y, half axes
POOL_Z = 0.72
CART = (25.2, -10.8, 0.9)
WELL = (-25.8, -12.2, 2.5)
CHEST = (19.4, -5.2, 0.55)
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
        q = math.hypot(x - ELITE[0], y - ELITE[1])
        z = 0.0 if way_free(x, y, 3.5) or y < -44 or q < 21 else 0.24 * n * smooth(-d / 5)
        t = math.degrees(math.atan2(y - ELITE[1], x - ELITE[0]))
        side = smooth((abs(t + 90) - 48) / 22) if t < 90 and t > -270 else 1.0        # open towards the plaza
        z += 0.95 * side * max(0.0, 1 - ((q - 18.0) / 3.1) ** 2) if abs(q - 18.0) < 3.1 and y < 24 else 0.0
    else:
        k = edge_k(x, y)
        f = smooth((y + 62) / 34)                       # the banks die out towards the way in
        z = (7.0 + 2.5 * smooth((y - 10) / 30)) * smooth(d / 6.0) + (6.0 + 3.0 * smooth((y - 5) / 30)) * smooth((d - 12) / 5.5)
        z = z * (0.42 + 0.58 * f) + 0.8 * n * smooth(d / 6)
        z *= 1 - smooth((k - 0.82) / 0.18) * (0.95 if y < 20 else 0.95 - 0.5 * smooth((y - 20) / 25))
    # (2026-12-27: the outline dips under the forest's ground, no disc's edge over it)
    z -= 0.75 * smooth((edge_k(x, y) - 0.88) / 0.12) if y < 32 else 0.0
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


# ---------------------------------------------------------------- roots, strands: one smooth closed tube
def hsh(*v):
    """A steady pseudo-random share 0..1 of a few numbers."""
    x = 0.0
    for i, q in enumerate(v):
        x += q * (12.9898, 78.233, 37.719, 4.581)[i % 4]
    x = math.sin(x) * 43758.5453
    return x - math.floor(x)


def curve(P, sub):
    """Catmull-Rom through P, `sub` stretches between two points."""
    V = [Vector(p) for p in P]
    Q = []
    for i in range(len(V) - 1):
        a, b_, c, d = V[max(0, i - 1)], V[i], V[i + 1], V[min(len(V) - 1, i + 2)]
        for k in range(sub):
            t = k / sub
            Q.append(0.5 * ((2 * b_) + (c - a) * t + (2 * a - 5 * b_ + 4 * c - d) * t * t + (3 * b_ - a - 3 * c + d) * t ** 3))
    Q.append(V[-1])
    return Q


def tube(m, P, R, n=5, sub=2, moss=None, under=None, jit=0.1, seed=1, flat=1.0, tip=True):
    """A closed gnarled tube along P (radii R at the points): `moss` on the faces looking up, `under` on those looking
    down; `flat` < 1 squeezes it in its second axis."""
    Q = curve(P, sub)
    k = len(Q)
    rs = []
    for i in range(k):
        t = i / sub
        j = min(int(t), len(R) - 2)
        rs.append(R[j] + (R[j + 1] - R[j]) * (t - j))
    up = Vector((0.13, 0.31, 1.0))
    d0 = (Q[1] - Q[0]).normalized()
    if abs(d0.dot(up.normalized())) > 0.9:
        up = Vector((1.0, 0.2, 0.1))
    u = (up - d0 * up.dot(d0)).normalized()
    rings = []
    for i in range(k):
        d = (Q[min(k - 1, i + 1)] - Q[max(0, i - 1)]).normalized()
        u = (u - d * u.dot(d)).normalized()
        v = d.cross(u)
        rings.append([Q[i] + (u * math.cos(a) * flat + v * math.sin(a)) * rs[i] * (1 + jit * (2 * hsh(seed, i, q) - 1))
                      for q, a in enumerate([math.tau * (q + 0.5) / n for q in range(n)])])
    end = k - 1
    for i in range(end):
        c = (Q[i] + Q[i + 1]) / 2
        for q in range(n):
            f = [rings[i][q], rings[i][(q + 1) % n], rings[i + 1][(q + 1) % n], rings[i + 1][q]]
            o = sum(f, Vector()) / 4 - c
            nz = o.normalized().z if o.length > 1e-5 else 0
            mm = m
            if moss and nz > 0.45 and hsh(seed, i // 2, 7) < 0.62:
                mm = moss
            elif under and nz < -0.35:
                mm = under
            face(mm, f, o)
    face(under or m, rings[0], Q[0] - Q[1])
    if tip and rs[-1] > 0.05:
        d = (Q[-1] - Q[-2]).normalized()
        a = Q[-1] + d * rs[-1] * 1.4
        for q in range(n):
            f = [rings[-1][q], rings[-1][(q + 1) % n], a]
            face(m, f, sum(f, Vector()) / 3 - Q[-1] + d * 0.01)
    else:
        face(m, rings[-1], Q[-1] - Q[-2])
    return Q


def root(pts, r0, r1, m='korzen', n=5, moss='mech3', sub=2, seed=None, under='korzen2'):
    k = len(pts) - 1
    return tube(m, pts, [r0 + (r1 - r0) * i / k for i in range(k + 1)], n, sub, moss, under if m == 'korzen' else None, 0.12,
                seed if seed is not None else pts[0][0] * 1.7 + pts[0][1])


def curtain(c, d, L, n, spread, seed, mats=('mech3', 'mech', 'mech2')):
    """Hanging moss: `n` thin three-sided strands under c along the direction d."""
    rr = random.Random(seed)
    c, d = Vector(c), Vector((d[0], d[1], 0)).normalized()
    s = Vector((-d.y, d.x, 0))
    for k in range(n):
        p = c + d * spread * ((k + 0.5) / n * 2 - 1) + s * rr.uniform(-0.25, 0.25)
        w = rr.uniform(0.28, 0.5)
        l_ = L * rr.uniform(0.45, 1.0)
        a = [p + d * w, p - d * w * 0.8 + s * w * 0.5, p - d * w * 0.1 - s * w * 0.6]
        b = p + Vector((rr.uniform(-0.2, 0.2), rr.uniform(-0.2, 0.2), -l_))
        mid = p + Vector((0, 0, -l_ * 0.3))
        for i in range(3):
            f = [a[i], a[(i + 1) % 3], b]
            face(mats[k % len(mats)], f, sum(f, Vector()) / 3 - mid)


def patch(m, x, y, rx, ry, seed, h=0.13, n=11, rz=0.0, edge=None, z=None, k0=0.78):
    """A flat stain on the ground with an uneven outline, its rim sunk into the earth."""
    rr = random.Random(seed)
    A = [math.tau * (i + rr.uniform(-0.3, 0.3)) / n for i in range(n)]
    J = [rr.uniform(0.72, 1.15) for _ in A]

    def pt(a, j, k, dz):
        u, v = rx * j * k * math.cos(a), ry * j * k * math.sin(a)
        px, py = x + u * math.cos(rz) - v * math.sin(rz), y + u * math.sin(rz) + v * math.cos(rz)
        return Vector((px, py, (ground_z(px, py) if z is None else z) + dz))
    I = [pt(a, j, k0, h) for a, j in zip(A, J)]
    O = [pt(a, j, 1.0, -0.12) for a, j in zip(A, J)]
    c = pt(0, 0, 0, h)
    for i in range(n):
        j = (i + 1) % n
        face(m, [c, I[i], I[j]], (0, 0, 1))
        face(edge or m, [I[i], O[i], O[j], I[j]], (0, 0, 1))


def stream(P, W, seed, m='sluz_c', bank='bloto', h=0.28):
    """A slime channel along P (x, y) of half widths W: the wet mud's band with the slime in it."""
    Q = curve([(x, y, 0) for x, y in P], 2)
    k = len(Q)
    rows = []
    for i, q in enumerate(Q):
        t = i / 2
        j = min(int(t), len(W) - 2)
        w = (W[j] + (W[j + 1] - W[j]) * (t - j)) * (0.8 + 0.4 * hsh(seed, i))
        d = (Q[min(k - 1, i + 1)] - Q[max(0, i - 1)]).normalized()
        s = Vector((-d.y, d.x, 0))
        row = []
        for off, dz in ((w * 1.55 + 0.7 * hsh(seed, i, 3), -0.1), (w * 1.2, 0.11), (w, h), (-w, h), (-w * 1.2, 0.11), (-w * 1.55 - 0.7 * hsh(seed, i, 5), -0.1)):
            p = q + s * off
            row.append(Vector((p.x, p.y, ground_z(p.x, p.y) + (dz if 0 < i < k - 1 else -0.1))))
        rows.append(row)
    for a, b_ in zip(rows, rows[1:]):
        for c in range(5):
            face(m if c == 2 else bank, [a[c], a[c + 1], b_[c + 1], b_[c]], (0, 0, 1))


def bubble(x, y, z, r, seed, m='sluz_j'):
    """A dome of five sides."""
    A = [math.tau * k / 5 + seed for k in range(5)]
    B = [Vector((x + r * math.cos(a), y + r * math.sin(a), z - 0.05)) for a in A]
    C = [Vector((x + r * 0.68 * math.cos(a + 0.3), y + r * 0.68 * math.sin(a + 0.3), z + r * 0.55)) for a in A]
    for i in range(5):
        j = (i + 1) % 5
        f = [B[i], B[j], C[j], C[i]]
        face(m, f, sum(f, Vector()) / 4 - Vector((x, y, z)))
        face(m, [C[i], C[j], Vector((x, y, z + r * 0.8))], (0, 0, 1))


def leaves(x, y, r, n, seed, z=None, mats=('lisc', 'lisc2', 'lisc3')):
    """Fallen dead leaves lying about, each a bent diamond on the ground."""
    rr = random.Random(seed)
    for k in range(n):
        a, q = rr.uniform(0, math.tau), r * math.sqrt(rr.uniform(0.02, 1))
        px, py, t, s = x + q * math.cos(a), y + q * math.sin(a), rr.uniform(0, 6.28), rr.uniform(0.35, 0.6)
        zz = (ground_z(px, py) if z is None else z) + 0.12
        u, v = Vector((math.cos(t), math.sin(t), 0)) * s, Vector((-math.sin(t), math.cos(t), 0)) * s * 0.5
        p = Vector((px, py, zz))
        up = Vector((0, 0, 0.13))
        face(mats[k % len(mats)], [p - u, p - v, p + u + up], (0, 0, 1))
        face(mats[k % len(mats)], [p - u, p + u + up, p + v], (0, 0, 1))


# ---------------------------------------------------------------- the ground
def ground():
    """The grove's floor and banks: wet black mud by the basin, trodden earth from the way in, leaf mould round it, moss
    up the banks, and the forest's own green towards the outline, so that the place has no hard edge."""
    global G
    st = 4.0
    N = 19
    rr = random.Random(5)
    V = {}
    for i in range(-N, N + 1):
        for j in range(-N, N + 1):
            x, y = i * st, j * st + 1
            k = edge_k(x, y) if (i or j) else 0
            jx = 0 if k > 0.93 else rr.uniform(-0.6, 0.6)
            jy = 0 if k > 0.93 else rr.uniform(-0.6, 0.6)
            V[i, j] = (x + jx, y + jy, k)

    def snap(p):
        x, y, k = p
        if k > 1:
            x, y = x / k, 1 + (y - 1) / k
        return (x, y, ground_z(x, y))

    def mat(q):
        x, y, z = (sum(p[a] for p in q) / 3 for a in range(3))
        sl = max(p[2] for p in q) - min(p[2] for p in q)
        n1 = math.sin(x * 0.15 + 1) * math.cos(y * 0.13 + 2) + 0.5 * math.sin(x * 0.31 - y * 0.27)
        d = bank_d(x, y)
        if edge_k(x, y) + 0.05 * n1 > 0.88 and sl < 3.4:
            return 'trawa_b'
        if ramp_d(x, y) < -0.5:
            return 'sciezka'
        w = 5.2 + 1.8 * math.sin(y * 0.21 + 0.6) + 1.0 * n1
        if y < -40 and abs(x + 1.5 * math.sin(y * 0.16)) < w:
            return 'sciezka'
        if d < 0:
            e = math.hypot((x - ELITE[0]) / 17.5, (y - ELITE[1] - 3) / 17.0) + 0.09 * n1
            if e < 1:
                return 'bloto'
            p = math.hypot(x / 15.0, (y + 25) / 15.0) + 0.16 * n1
            return 'sciezka' if p < 1.0 else ('sciolka2' if p < 1.5 or n1 > 0.1 else 'sciolka')
        if sl > 3.0:
            return 'ziemia' if n1 < 0.1 else 'ziemia2'
        return 'mech' if n1 > 0.95 else ('mech3' if n1 > -0.25 or n1 < -0.95 else 'sciolka')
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
        face('trawa_b', [(*P[0], z[0]), (*P[1], z[1]), (*P[1], -3), (*P[0], -3)], (math.cos(a0), math.sin(a0), 0))


def ent_print(x, y, a, s, seed):
    """The print of a walking tree: a sunken heel and four root-toes, wet."""
    patch('slad', x, y, 1.5 * s, 1.15 * s, seed, 0.1, 8, a)
    for k, t in enumerate((-0.75, -0.25, 0.25, 0.75)):
        b_ = a + t
        q = 2.35 * s
        patch('slad', x + math.cos(b_) * q, y + math.sin(b_) * q, 1.15 * s, 0.34 * s, seed + k + 1, 0.1, 5, b_)


def floor_wear():
    """What the floor tells: the slime's channels from the basin, wet hollows, the prints of the ents, drifts of leaves."""
    global G
    G = 'kaluze'
    stream([(-9.5, -4.0), (-13.5, -11), (-11.0, -19), (-14.5, -27), (-12.0, -36), (-9.8, -44)], [1.5, 1.15, 0.95, 0.8, 0.6, 0.25], 3)
    stream([(11.5, -4.0), (15.4, -9.0), (20.5, -12.0)], [1.4, 1.1, 1.5], 8)
    stream([(-13.5, -11), (-18.0, -13.8), (-22.6, -13.4)], [0.8, 0.7, 0.9], 9)
    for i, (x, y, rx, ry, rz) in enumerate(((22.6, -11.4, 5.6, 4.4, 0.8), (-24.0, -13.2, 4.8, 4.2, 0.2), (3.5, -33.5, 3.0, 1.7, 0.4), (6.5, -17.0, 3.6, 2.0, -0.5), (-3.5, -46, 2.0, 1.2, 0.8))):
        patch('bloto', x, y, rx, ry, 40 + i, 0.12, 12, rz)
        patch('sluz_c', x, y, rx * 0.66, ry * 0.62, 60 + i, 0.21, 10, rz, z=None)
    for i, (x, y, r) in enumerate(((-13.6, -27.5, 0.5), (-11.4, -18.6, 0.6), (15.8, -9.6, 0.55), (20.4, -13.4, 0.7), (7.2, -17.3, 0.6), (-13.2, -10.3, 0.7), (3.0, -33.4, 0.45), (-21.6, -11.6, 0.6))):
        bubble(x, y, 0.22, r, i, 'sluz')
        bubble(x + r * 1.5, y + r * 0.7, 0.22, r * 0.55, i + 3, 'sluz_j' if i % 2 else 'sluz')
    G = 'slady'
    for i, (x, y, a, s) in enumerate(((0.8, -51.5, 1.45, 1.0), (-2.4, -42.8, 1.75, 1.05), (3.2, -39.5, 1.4, 1.05), (-3.4, -29.5, 1.7, 1.1), (2.2, -21.0, 1.3, 1.1))):
        ent_print(x, y, a, s, 100 + 7 * i)
    G = 'liscie'
    for i, (x, y, r, n) in enumerate(((-7.5, -51, 5, 9), (8.5, -45, 4, 8), (-19, -24, 5, 12), (17.5, -30, 4, 9), (8, -10, 5, 7), (-6, -20, 6, 9), (22, -5, 4, 9), (-22, -4, 4, 9), (6, -58, 4, 6))):
        leaves(x, y, r, n, 200 + i)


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
        for k in range(2):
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
            hull(('skala', 'skala2', 'skala3')[(seed + k) % 3], ring(1.28, min(-H, max(-H - 6.0, -3.5 - z))) + ring(1.02, top - (H + top) * 0.38, 1.6) + t)
            if k == 0:
                hull(('mech', 'mech3')[seed % 2], [(px, py, pz - 0.5) for px, py, pz in ring(0.76, top, 1.0)] + [(px, py, pz + 0.5) for px, py, pz in ring(0.56, top, 1.0)])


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
                if any(math.hypot(q.x - t[0], q.y - t[1]) < 11.5 for t in GIANTS.values()) or any(math.hypot(q.x - b[0], q.y - b[1]) < 6 for b in PITS + [WELL, CART]):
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
    """A dead giant: a barked shell round a leaning axis with buttress folds at its foot, ridges and furrows, a broken jagged
    top, opened along a gap (half angle `gap(z)`) where it is hollow. `fa` = the gap's direction."""

    def __init__(self, x, y, z, h, r, lean, fa, gap=None, seed=1, n=16, prof=None, jag=0.16, thick=0.74, levels=None, folds=5, keep_clear=None, foot=None):
        rr = self.rr = random.Random(seed)
        self.x, self.y, self.z, self.h, self.r, self.lean, self.fa, self.seed = x, y, z, h, r, lean, fa, seed
        self.wob = [rr.uniform(-1, 1) for _ in range(4)]
        self.prof = prof or [(0, 1.45), (0.07, 1.18), (0.18, 1.04), (0.4, 0.95), (0.62, 0.84), (0.82, 0.7), (1, 0.62)]
        off = rr.uniform(0, 1)
        self.fold = [fa + (0.75 if gap else 0.4) + (math.tau - (1.5 if gap else 0.8)) * (k + 0.5 + rr.uniform(-0.2, 0.2)) / folds + off * 0.1 for k in range(folds)]
        self.fold = [a for a in self.fold if keep_clear is None or abs(math.remainder(a - keep_clear, math.tau)) > 0.75]
        self.n = n
        self.twist = rr.choice((-1, 1)) * 0.55
        spike = [rr.uniform(-jag, jag * 0.5) - (jag * 0.8 if k % 3 == 0 else 0) for k in range(n + 1)]
        spike[n] = spike[0]
        T = levels or [0, 0.05, 0.12, 0.22, 0.36, 0.5, 0.64, 0.8, 1.0]
        O, I = [], []
        for i, t in enumerate(T):
            g = gap(t * h) if gap else 0.0
            ro, ri = [], []
            for k in range(n + 1):
                a = fa + g + (math.tau - 2 * g) * k / n + (0 if gap else self.twist * t)
                tt = t + (spike[k] if i == len(T) - 1 else (spike[k] * 0.35 if i == len(T) - 2 else 0))
                kk = k % n if not gap else k
                R = self.rad(tt) * self.lobe(a, t) * (1 + (0.085 if kk % 2 else -0.075) + 0.05 * (2 * hsh(seed, kk, i) - 1))
                c = self.axis(tt)
                ro.append(c + Vector((math.cos(a) * R, math.sin(a) * R, 0)))
                ri.append(c + Vector((math.cos(a) * self.rad(tt) * thick, math.sin(a) * self.rad(tt) * thick, 0)))
            O.append(ro)
            I.append(ri)
        if foot:                                         # the flare runs down the falling bank and into it: foot(x, y) = the ground
            for p in O[0] + I[0]:
                low = min(foot(p.x + dx, p.y + dy) for dx in (-1.2, 0, 1.2) for dy in (-1.2, 0, 1.2)) - 0.8
                if low < p.z:
                    p.x, p.y = p.x + (p.x - x) * 0.012 * (p.z - low), p.y + (p.y - y) * 0.012 * (p.z - low)
                    p.z = low
        self.O, self.I, self.T = O, I, T
        L = len(T)
        for i in range(L - 1):
            for k in range(n):
                q = [O[i][k], O[i][k + 1], O[i + 1][k + 1], O[i + 1][k]]
                c = (self.axis(T[i]) + self.axis(T[i + 1])) / 2
                b = hsh(seed, k, (i + k % 2) // 2)
                m = 'kora_z' if b < 0.24 else ('kora' if (k % 2) ^ (b > 0.7) else 'kora2')
                if i < 3 and hsh(seed, k // 2, 5) < 0.5 - 0.13 * i:
                    m = 'mech3' if k % 3 else 'mech'
                if i > 2 and hsh(seed, k, 11) > 0.93 and 0.2 < T[i] < 0.75:
                    m = 'kora_s'                         # a strip where the bark has come off
                face(m, q, sum(q, Vector()) / 4 - c)
                if gap and gap(T[i] * h) > 0.02 or i > L - 4:
                    q = [I[i][k], I[i][k + 1], I[i + 1][k + 1], I[i + 1][k]]
                    face('prochno', q, c - sum(q, Vector()) / 4)
            if gap and (gap(T[i] * h) > 0.02 or gap(T[i + 1] * h) > 0.02):
                for k in (0, n):
                    s = Vector((math.cos(fa), math.sin(fa), 0))
                    side = Vector((-math.sin(fa), math.cos(fa), 0)) * (-1 if k == 0 else 1)
                    face('kora_s', [O[i][k], I[i][k], I[i + 1][k], O[i + 1][k]], side + s * 0.1)
        for k in range(n):
            face('kora_s', [O[-1][k], O[-1][k + 1], I[-1][k + 1], I[-1][k]], (0, 0, 1))
        c = self.axis(T[-3]) + Vector((0, 0, 0.5))       # the dark floor of the broken top
        for k in range(n):
            face('ciemny', [I[-3][k], I[-3][k + 1], c], (0, 0, 1))
        if gap:                                          # the dark throat over the hollow
            j = min(i for i, t in enumerate(T) if gap(t * h) < 0.02)
            c = self.axis(T[j]) + Vector((0, 0, 1))
            for k in range(n):
                face('ciemny', [I[j][k], I[j][k + 1], c], (0, 0, -1))

    def lobe(self, a, t):
        """The buttress folds' share at the height share t."""
        k = max(0.0, 1 - t / 0.24) ** 1.7
        return 1 + 0.55 * k * max(math.exp(-(math.remainder(a - f, math.tau) / 0.27) ** 2) for f in self.fold)

    def axis(self, t):
        w = self.wob
        s = self.r * 0.3 * math.sin(math.pi * min(1, max(0, t)))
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
        return self.axis(t) + Vector((math.cos(a), math.sin(a), 0)) * self.rad(t) * k

    def plates(self, n, lo=0.16, hi=0.78, keep=None):
        """Loose plates of bark standing off the trunk, a dark split beside some."""
        rr = self.rr
        for k in range(n):
            t, a = rr.uniform(lo, hi), rr.uniform(0, math.tau)
            if keep and keep(t, a):
                continue
            w, l_ = self.r * rr.uniform(0.2, 0.34), self.h * rr.uniform(0.05, 0.1)
            P = []
            for u, v, o in ((-0.7, -0.75, 0.93), (0.1, -1.1, 0.93), (0.8, -0.6, 0.93), (0.9, 0.5, 0.93), (0.0, 1.0, 0.93), (-0.9, 0.55, 0.93),
                            (-0.5, -0.55, 1.18), (0.1, -0.85, 1.22), (0.62, -0.4, 1.18), (0.6, 0.35, 1.13), (-0.6, 0.35, 1.13)):
                P.append(self.on(t * self.h + v * l_, a + u * w / self.r, o))
            hull(('kora', 'kora2', 'kora_s')[k % 3] if k % 5 else 'mech3', P, None, (-math.cos(a), -math.sin(a), 0))
            if k % 3 == 0:
                b_ = a + 1.7 * w / self.r
                hull('ciemny', [self.on(t * self.h + v * l_ * 1.5, b_ + u * w * 0.4 / self.r, o) for u, v, o in ((-0.5, 0, 1.0), (0.5, 0, 1.0), (0, 1, 0.98), (0.1, -1, 0.98), (0, 0.4, 1.12), (0, -0.4, 1.12))], None, (-math.cos(b_), -math.sin(b_), 0))

    def roots(self, r0, reach, m='korzen'):
        """The folds run on over the ground as roots and sink into it."""
        rr = self.rr
        for k, a in enumerate(self.fold):
            L = reach * rr.uniform(0.75, 1.15)
            w = r0 * rr.uniform(0.85, 1.2)
            b_ = rr.uniform(-0.3, 0.3)
            q0 = self.rad(0.03) * 1.25 / self.r
            P = [self.on(self.h * 0.07, a, 0.95)]
            for q, da, lift in ((q0, 0, w * 0.75), (q0 + 0.4 * L / self.r, b_, w * 0.5), (q0 + 0.75 * L / self.r, b_ * 0.6, w * 0.25), (q0 + L / self.r, b_ * 2.0, -w * 1.1)):
                px, py = self.x + math.cos(a + da) * self.r * q, self.y + math.sin(a + da) * self.r * q
                if edge_k(px, py) > 0.97 or way_free(px, py, 1.5) or ramp_d(px, py) < w + 0.4:
                    break
                P.append(Vector((px, py, ground_z(px, py) + lift)))
            if len(P) > 2:
                P[-1].z = ground_z(P[-1].x, P[-1].y) - w * 1.1
                root(P, w, w * 0.4, m if k % 3 else 'kora2', 5, sub=1, seed=self.seed + k)

    def boughs(self, spec, toward, moss=True):
        """Dead clawing boughs: (height share, turn from `toward`, length, up)."""
        rr = self.rr
        for i, (t, da, L, up) in enumerate(spec):
            a = toward + da
            d = Vector((math.cos(a), math.sin(a), 0))
            q0 = self.axis(t) + d * self.rad(t) * 0.55
            s = Vector((-d.y, d.x, 0)) * rr.choice((-1, 1))
            q1 = q0 + d * L * 0.36 + Vector((0, 0, L * up * 0.12))
            q2 = q1 + d * L * 0.26 + s * L * 0.2 + Vector((0, 0, L * up * 0.5))
            q3 = q2 + d * L * 0.26 - s * L * 0.1 + Vector((0, 0, L * up * 0.05))
            q4 = q3 + d * L * 0.16 + s * L * 0.14 + Vector((0, 0, L * up * 0.35))
            w = self.r * 0.03 * L ** 0.62 + 0.25
            tube('kora' if i % 2 else 'kora2', [q0, q1, q2, q3, q4], [w * 1.9, w * 1.25, w * 0.95, w * 0.6, w * 0.12], 5, 1, 'mech3', 'kora_z', 0.14, i + self.seed, tip=False)
            for q, e, r_, k in ((q1, d * 0.16 - s * 0.3 + Vector((0, 0, 0.24)), 0.6, 1), (q2, d * 0.2 + s * 0.3 + Vector((0, 0, 0.1)), 0.5, 1)):
                p1 = q + e * L * 0.55 + Vector((0, 0, -0.03 * L))
                tube('kora2', [q, p1, q + e * L], [w * r_ * 1.1, w * r_ * 0.65, 0.05], 3, 1, None, None, 0.1, 2, tip=False)
            if moss:
                for q, r_ in ((q0.lerp(q1, 0.75), 1.3), (q2, 0.8)):
                    curtain(q - Vector((0, 0, w * r_ * 0.55)), d, self.h * rr.uniform(0.09, 0.17), 3, L * 0.09, self.seed + i)


def fungus(c, a, R, seed, th=1.0, m=None, n=7):
    """A shelf fungus: a thick half disc growing from the bark at c towards a; its top is flat at c.z."""
    rr = random.Random(seed)
    ca, sa = math.cos(a), math.sin(a)

    def P(q, t, z):
        u, v = q * math.cos(t) * 0.98, q * math.sin(t) * 1.12
        return (c[0] + ca * u - sa * v, c[1] + sa * u + ca * v, c[2] + z)
    A = [-math.pi / 2 + math.pi * i / n for i in range(n + 1)]
    J = [rr.uniform(0.92, 1.06) for _ in A]
    if n < 7:                                            # a small one: one body, its pale underside, no back
        rim = [P(R * j, t, -0.3 * th) for t, j in zip(A, J)]
        top = [P(R * j * 0.8, t, 0) for t, j in zip(A, J)]
        k = P(R * 0.1, 0, -1.3 * th)
        o = P(0, 0, 0)
        for i in range(n):
            face(m or ('huba' if seed % 2 else 'huba2'), [rim[i], rim[i + 1], top[i + 1], top[i]], (*(Vector(rim[i]) - Vector(o)).to_2d(), 0.5))
            face('huba_j', [rim[i], rim[i + 1], k], (0, 0, -1))
        face(m or ('huba' if seed % 2 else 'huba2'), top, (0, 0, 1))
        return
    back = [P(-0.5 * R, t, z) for t, z in ((1.0, 0), (-1.0, 0), (1.0, -0.45 * th), (-1.0, -0.45 * th))]
    hull('huba_j', [P(R * j, t, -0.5 * th) for t, j in zip(A, J)] + [P(R * j * 0.97, t, -0.24 * th) for t, j in zip(A, J)] + [P(R * 0.3, t, -1.35 * th) for t in A[1:-1:2]] + back[2:])
    hull(m or ('huba' if seed % 2 else 'huba2'), [P(R * j * 0.985, t, -0.26 * th) for t, j in zip(A, J)] + [P(R * j * 0.86, t, 0) for t, j in zip(A, J)] + back)


def lancet(w, h):
    """A hollow's half angle by height: widest low, closing unevenly to a point."""
    return lambda z: 0.0 if z >= h else w * (1 - (z / h) ** 2.2) * (0.86 + 0.14 * math.cos(z * 0.9))


def ent_face(T, zc, s, seed):
    """A sleeping face in the bark: drooping brows, sunk closed lids, a knot of a nose, a slack hollow mouth, a beard of moss."""
    rr = random.Random(seed)
    a0 = T.fa

    def P(u, v, out=0.0):                                 # u to the side, v up, out of the bark
        zz = zc + v * s
        t = zz / T.h
        an = a0 + u * s / T.rad(t)
        return T.axis(t) + Vector((math.cos(an), math.sin(an), 0)) * (T.rad(t) * 1.03 + out * s)
    for sd in (-1, 1):
        tube('kora_s', [P(sd * 0.25, 1.25, 0.2), P(sd * 1.05, 1.95, 0.42), P(sd * 1.95, 1.6, 0.3), P(sd * 2.6, 0.55, 0.0)], [0.42 * s, 0.55 * s, 0.42 * s, 0.18 * s], 6, 2, 'mech3', 'kora_z', 0.14, seed + sd)
        hull('ciemny', [P(sd * 1.2 + 0.95 * math.cos(t), 0.85 + 0.6 * math.sin(t), 0.1) for t in [i * math.tau / 8 for i in range(8)]] + [P(sd * 1.2, 0.85, -0.5)])
        hull('kora2', [P(sd * 1.2 + 0.72 * math.cos(t), 0.98 + 0.4 * math.sin(t), 0.12) for t in [i * math.tau / 8 for i in range(8)]] + [P(sd * 1.2 + dx, 0.88 + dz, 0.36) for dx, dz in ((-0.3, 0), (0.3, 0), (0, 0.16))])
        tube('kora', [P(sd * 0.6, -0.1, 0.05), P(sd * 1.5, -0.35, 0.22), P(sd * 1.9, -1.3, 0.1), P(sd * 1.5, -2.4, 0.0)], [0.16 * s, 0.26 * s, 0.24 * s, 0.1 * s], 5, 1, None, 'kora_z', 0.12, seed)
    hull('kora_s', [P(-0.24, 1.35, 0.1), P(0.24, 1.35, 0.1), P(-0.62, -0.65, 0.0), P(0.62, -0.65, 0.0), P(-0.3, -0.8, 0.8), P(0.34, -0.72, 0.76), P(0, 0.3, 0.5), P(0, -1.05, 0.35)])
    # the mouth: a slack dark hollow with a heavy lip under it
    hull('ciemny', [P(u, v, 0.12) for u, v in ((-1.05, -1.75), (-0.55, -1.42), (0.5, -1.45), (1.0, -1.8), (0.6, -2.15), (-0.6, -2.12))] + [P(0, -1.8, -0.5)])
    tube('kora', [P(-1.25, -1.75, 0.02), P(-0.6, -2.25, 0.26), P(0.55, -2.28, 0.26), P(1.2, -1.8, 0.02)], [0.15 * s, 0.25 * s, 0.25 * s, 0.15 * s], 5, 1, None, 'kora_z', 0.1, seed)
    for k in range(6):                                    # the beard: moss and rootlets
        u = -1.35 + 0.54 * k + rr.uniform(-0.1, 0.1)
        L = (3.1 - 1.0 * abs(u)) * rr.uniform(0.8, 1.15)
        hull(('mech3', 'mech', 'mech3', 'mech2')[k % 4], [P(u - 0.34, -2.4, 0.05), P(u + 0.34, -2.4, 0.05), P(u, -2.3, 0.4), P(u + 0.05, -2.5 - L, 0.12), P(u, -2.6, -0.25)])


def tier(T, a, zz, n, R, seed, step=2.6):
    """A stair of shelf fungi one over another, the biggest lowest."""
    rr = random.Random(seed)
    for k in range(n):
        b_ = a + rr.uniform(-0.3, 0.3)
        fungus(T.on(zz + k * step * rr.uniform(0.85, 1.15), b_, 0.95), b_, R * (1 - 0.6 * k / n) * rr.uniform(0.85, 1.1), seed + k, 0.75, None, 5)


def giants():
    global G
    for i, (key, (x, y, h, r, lean, deg, hol, fc)) in enumerate(GIANTS.items()):
        G = 'drzewo_' + key
        fa = math.radians(deg)
        zb = ground_z(x, y) - 1.2
        lv = None
        if hol:
            q = hol[1] / h
            lv = [0, q * 0.25, q * 0.6, q * 0.86, q, q + (1 - q) * 0.3, q + (1 - q) * 0.58, q + (1 - q) * 0.82, 1.0]
        T = Trunk(x, y, zb, h, r, lean, fa, lancet(*hol) if hol else None, 51 + i * 7, levels=lv, keep_clear=-0.2 if key == 't1' else None, foot=ground_z)   # (t1: by the Mother's lowest step)
        T.roots(r * 0.3, r * 1.7)
        tw = math.atan2(-10 - y, -x)
        rr = random.Random(80 + i)

        def off(t, a, f=fa, c=fc, hh=hol, hq=h):
            d = abs(math.remainder(a - f, math.tau))
            return (c and d < 1.0 and 0.1 < t < 0.6) or (hh and d < 0.9 and t * hq < hh[1] + 3)
        T.plates(9, keep=off)
        T.boughs([(0.9, rr.uniform(-0.5, 0.0), h * 0.33, 0.6), (0.84, rr.uniform(0.7, 1.1), h * 0.28, 0.8), (0.78, -1.3, h * 0.3, 0.55), (0.7, 2.6, h * 0.24, 0.5)], tw)
        if fc:
            ent_face(T, h * 0.36, r * 0.46, 300 + i)
            for sd in (-1, 1):                            # the arms: two old boughs sunk down, the fingers in the earth
                a = fa + sd * 1.35
                q0 = T.on(h * 0.42, a, 0.7)
                q1 = q0 + Vector((math.cos(a) * r * 0.75, math.sin(a) * r * 0.75, -h * 0.035))
                k = 1.55 if key == 't1' and sd > 0 else 1.95        # (clear of the Mother's lowest step)
                px, py = T.x + math.cos(fa + sd * 1.15) * r * k, T.y + math.sin(fa + sd * 1.15) * r * k
                q2 = Vector((px, py, ground_z(px, py) + h * 0.15))
                fx, fy = T.x + math.cos(fa + sd * 0.75) * r * 1.8, T.y + math.sin(fa + sd * 0.75) * r * 1.8
                q3 = Vector((fx, fy, ground_z(fx, fy) + 1.0))
                qm = q1.lerp(q2, 0.45) + Vector((math.cos(a), math.sin(a), 0)) * r * 0.3
                Q = tube('kora2', [q0, q1, qm, q2, q3], [r * 0.34, r * 0.32, r * 0.26, r * 0.18, r * 0.21], 5, 1, 'mech3', 'kora_z', 0.14, i + sd)
                curtain(Q[1] - Vector((0, 0, r * 0.12)), Q[2] - Q[0], r * 0.9, 4, r * 0.18, 340 + i)
                for f in range(3):
                    b_ = fa + sd * 0.62 + (f - 1) * 0.6
                    ex, ey = fx + math.cos(b_) * 3.0, fy + math.sin(b_) * 3.0
                    tube('kora_s', [q3, q3.lerp(Vector((ex, ey, ground_z(ex, ey))), 0.55) + Vector((0, 0, 0.7)), (ex, ey, ground_z(ex, ey) - 0.4)], [r * 0.12, r * 0.1, 0.12], 4, 1, None, None, 0.1, f)
        a = tw + (1.05 if fc else rr.choice((-0.9, 0.9)))
        tier(T, a, h * (0.3 if key != 'p2' else 0.62), 3, r * 0.42, 900 + i * 7, h * 0.05)
        TREES[key] = T


TREES = {}
STEPS = [(196, 14.4), (172, 18.2), (148, 21.5), (124, 24.4), (100, 27.2), (72, 29.6)]


# ---------------------------------------------------------------- the Mother of the grove
MOUTH = (0.62, 11.6, 5.8)                       # half width (angle), middle's height, half height
EYES = [(-0.46, 23.6, 0.155, 1.75), (0.46, 23.6, 0.155, 1.75)]


class Mother:
    """The oldest ent, dead on its feet: one skin of bark over a broken bole 28 across, with the face sunk into it: a mouth
    fallen open, two hollow eyes, the brows and the nose in relief. axis / rad / on / z / h as a Trunk's."""

    def __init__(self):
        self.x, self.y = STUMP
        self.z, self.h, self.r = -0.6, 38.0, 13.6
        self.prof = [(0, 1.22), (0.08, 1.1), (0.2, 1.02), (0.45, 1.0), (0.7, 0.95), (1, 0.93)]
        cu = [0.155, 0.305, 0.46, 0.62, 0.80, 1.0, 1.25, 1.5, 1.75, 2.0, 2.25, 2.5, 2.75, 2.95]
        U = [-u for u in reversed(cu)] + [0.0] + cu
        Z = [-0.6, 2.8, MOUTH[1] - MOUTH[2], 8.7, MOUTH[1], 14.5, MOUTH[1] + MOUTH[2], 19.6, 23.6 - 1.75, 23.6, 23.6 + 1.75, 27.8, 31.0, 34.5, 38.0]
        n, k = len(U), len(Z)
        grid = {(i, j): [U[i], Z[j]] for i in range(n) for j in range(k)}
        fixed, holes = set(), []
        ui = {round(u, 3): i for i, u in enumerate(U)}
        for (c, zc, hu, hz), (i0, i1), (j0, j1), sq in (((0.0, MOUTH[1], MOUTH[0], MOUTH[2]), (ui[-0.62], ui[0.62]), (2, 6), 0.55),
                                                       ((*EYES[0][:2], EYES[0][2], EYES[0][3]), (ui[-0.62], ui[-0.305]), (8, 10), 1.0), ((*EYES[1][:2], EYES[1][2], EYES[1][3]), (ui[0.305], ui[0.62]), (8, 10), 1.0)):
            for i in range(i0, i1 + 1):
                for j in range(j0, j1 + 1):
                    p, q = (U[i] - c) / hu, (Z[j] - zc) / hz
                    p2 = p * (1 - sq + sq * math.sqrt(max(0, 1 - q * q / 2)))
                    q2 = q * (1 - sq + sq * math.sqrt(max(0, 1 - p * p / 2)))
                    if hu > 0.3:
                        q2 += -0.16 * p2 * p2 + (0.09 * math.sin(i * 2.4) if j in (j0, j1) else 0)   # slack corners, an uneven lip
                    else:
                        q2 += (0.38 if c > 0 else -0.38) * p2                # the eyes slant under the brows
                    grid[i, j] = [c + p2 * hu, zc + q2 * hz]
                    fixed.add((i, j))
            holes.append((i0, i1, j0, j1))
        for _ in range(3):
            new = {}
            for (i, j), v in grid.items():
                if (i, j) in fixed or not 0 < i < n - 1 or not 0 < j < k - 2:
                    continue
                nb = [grid[i - 1, j], grid[i + 1, j], grid[i, j - 1], grid[i, j + 1]]
                new[i, j] = [0.5 * v[0] + 0.5 * sum(q[0] for q in nb) / 4, 0.5 * v[1] + 0.5 * sum(q[1] for q in nb) / 4]
            grid.update(new)
        rr = random.Random(12)
        for i in range(n):                                # the broken crown: two horns of wood over the temples, low at the brow
            u = abs(U[i])
            grid[i, k - 1][1] += 9.0 * math.exp(-((u - 0.95) / 0.28) ** 2) - 3.5 * math.exp(-(u / 0.4) ** 2) + (2.2 if i % 2 else -1.8) + rr.uniform(-1, 1)
            if u > 2.7:
                grid[i, k - 1][1] = 31.3 + 0.5 * (i % 2)
                grid[i, k - 2][1] = 30.4
                grid[i, k - 3][1] = 29.2
        S = {key: self.skin(u, z, key[0], key[1]) for key, (u, z) in grid.items()}
        self.S = S

        def inside(i, j):
            return any(a <= i < b and c <= j < d for a, b, c, d in holes)

        def quad(i, j, i2):
            return [S[i, j], S[i2, j], S[i2, j + 1], S[i, j + 1]]
        for i in range(n):
            i2 = (i + 1) % n
            for j in range(k - 1):
                if inside(i, j):
                    continue
                q = quad(i, j, i2)
                c = self.axis(0.5)
                c.z = sum(p.z for p in q) / 4
                b = hsh(3, i, (j + i % 2) // 2)
                m = 'kora_z' if b < 0.2 else ('kora' if (i % 2) ^ (b > 0.75) else 'kora2')
                uu = abs(grid[i, j][0])
                if uu < 0.8 and grid[i, j][1] > 16:      # the face: furrows running down it, no patches
                    m = ('kora2', 'kora', 'kora_z', 'kora', 'kora2', 'kora')[(i + (j > 10)) % 6]
                if j < 2 and hsh(i // 2, 4) < 0.55 or (j == 6 and uu > 0.7 and b > 0.6):
                    m = 'mech3' if i % 3 else 'mech'
                face(m, q, sum(q, Vector()) / 4 - c)
        inner = {}
        for i in range(n):                                # the hollow crown
            for j in (k - 3, k - 2, k - 1):
                c = self.axis(0.5)
                p = S[i, j]
                inner[i, j] = Vector((c.x + (p.x - c.x) * 0.84, c.y + (p.y - c.y) * 0.84, p.z - (0.4 if j == k - 1 else 0)))
        for i in range(n):
            i2 = (i + 1) % n
            for j in (k - 3, k - 2):
                q = [inner[i, j], inner[i2, j], inner[i2, j + 1], inner[i, j + 1]]
                c = self.axis(0.5)
                c.z = sum(p.z for p in q) / 4
                face('prochno', q, c - sum(q, Vector()) / 4)
            face('kora_s', [S[i, k - 1], S[i2, k - 1], inner[i2, k - 1], inner[i, k - 1]], (0, 0, 1))
            c = Vector((self.x, self.y + 1.0, 31.2))       # filled with the slime that finds its way out below
            p, q = inner[i, k - 3].copy(), inner[i2, k - 3].copy()
            p.z = q.z = 31.1
            a, b = c.lerp(p, 0.45 + 0.25 * hsh(i, 6)), c.lerp(q, 0.45 + 0.25 * hsh(i2, 6))
            face('sluz_c', [p, q, b, a], (0, 0, 1))
            face('sluz', [a, b, c], (0, 0, 1))
        for h_, (i0, i1, j0, j1) in enumerate(holes):     # the cavities: a lip of torn wood, rot, darkness
            loop = [(i, j0) for i in range(i0, i1)] + [(i1, j) for j in range(j0, j1)] + [(i, j1) for i in range(i1, i0, -1)] + [(i0, j) for j in range(j1, j0, -1)]
            A = [S[p] for p in loop]
            mid = sum(A, Vector()) / len(A)
            deep = (3.0, 8.5) if h_ == 0 else (0.9, 2.2)
            B = [mid + (p - mid) * 0.86 + Vector((0, deep[0], 0)) for p in A]
            C = [mid + (p - mid) * 0.62 + Vector((0, deep[1], 0)) for p in A]
            for P, Q, m in ((A, B, 'kora_s' if h_ == 0 else 'kora_z'), (B, C, 'prochno')):
                for q in range(len(P)):
                    r = (q + 1) % len(P)
                    f = [P[q], P[r], Q[r], Q[q]]
                    c = sum(f, Vector()) / 4
                    face(m, f, Vector((mid.x - c.x, 0, mid.z - c.z)))
            bk = sum(C, Vector()) / len(C)
            for q in range(len(C)):
                face('ciemny', [C[q], C[(q + 1) % len(C)], bk], (0, -1, 0))
            if h_:                                        # a last ember deep in the eye
                blob('zywica', (mid.x, mid.y + 1.5, mid.z - 0.1), (0.62, 0.4, 0.5), 5 + h_, 9)

    def skin(self, u, z, i, j):
        au = abs(u)
        t = (z - self.z) / self.h
        R = self.rad(t)
        g = math.exp
        zb = 24.6 + 2.6 * min(1.0, au / 0.42) - 3.0 * max(0.0, (au - 0.42) / 0.3) ** 2
        D = 2.6 * g(-((z - zb) / 1.35) ** 2) * (1 if au < 0.72 else g(-((au - 0.72) / 0.12) ** 2))
        D += 2.7 * g(-(u / 0.13) ** 2) * (max(0.0, min(1.0, (27 - z) / 6.5)) if z > 18.4 else g(-((z - 18.4) / 1.1) ** 2))
        D -= 1.3 * g(-((au - 0.46) / 0.16) ** 2 - ((z - 23.4) / 2.2) ** 2)
        D += 1.5 * g(-((au - 0.82) / 0.17) ** 2 - ((z - 18.5) / 3.0) ** 2)
        ro = math.hypot(u / MOUTH[0], (z - MOUTH[1]) / MOUTH[2])
        D += 1.5 * g(-((ro - 1.0) / 0.3) ** 2)
        if au > 0.7:
            D += (0.55 if i % 2 else -0.5) + 0.5 * (hsh(i, j) - 0.5)
        k = max(0.0, 1 - t / 0.2) ** 1.6                  # the foot's folds, none under the mouth
        D += 5.0 * k * max(g(-((au - f) / 0.16) ** 2) for f in (1.0, 1.75, 2.5))
        R += D
        c = self.axis(t)
        return Vector((c.x + R * math.sin(u), c.y - R * math.cos(u), z))

    def axis(self, t):
        return Vector((self.x, self.y + 1.2 * max(0, t), self.z + t * self.h))

    rad = Trunk.rad
    on = Trunk.on


def slime_rope(P, R, m, seed, n=5):
    tube(m, P, R, n if R[1] > 0.4 else 4, 2 if R[1] > 0.4 else 1, None, None, 0.12, seed, 0.75)


def mother():
    """The Mother, her arms round the Elite's basin, the slime out of her mouth and the pool under it."""
    global G
    G = 'matka'
    T = Mother()
    TREES['pniak'] = T
    rr = random.Random(77)
    yc = STUMP[1]
    for sd in (-1, 1):                                    # the brows over the relief, grown on into the antlers
        tube('kora_s', [(sd * 1.0, yc - 16.6, 24.0), (sd * 4.2, yc - 16.4, 26.2), (sd * 8.4, yc - 13.6, 26.7), (sd * 12.0, yc - 9.6, 23.6), (sd * 13.8, yc - 6.0, 19.0)], [0.6, 1.35, 1.45, 1.0, 0.3], 6, 2, 'mech3', 'kora_z', 0.3, 5 + sd)
        # the antlers: two great dead boughs from the temples
        P = [(sd * 8, yc - 1, 28.0), (sd * 14.0, yc - 4, 36.0), (sd * 15.5, yc - 7.5, 45.0), (sd * 21.5, yc - 9, 51.0), (sd * 23.0, yc - 13, 60.0)]
        Q = tube('kora2', P, [3.0, 2.3, 1.7, 1.1, 0.12], 6, 2, 'mech3', 'kora_z', 0.14, 9 + sd, tip=False)
        for q, e, w in ((P[1], (sd * 9.5, -5, 4.5), 1.1), (P[2], (sd * -5.5, -4.5, 9.0), 0.95), (P[2], (sd * 10.5, -1, 2.0), 0.8), (P[3], (sd * 6.5, 1, 8.0), 0.7), (P[3], (sd * -1.5, -8.5, 3.0), 0.6)):
            q, e = Vector(q), Vector(e)
            tube('kora', [q, q + e * 0.5 + Vector((0, 0, -0.8)), q + e], [w, w * 0.6, 0.08], 5, 1, None, 'kora_z', 0.12, 3, tip=False)
        for q, L, sp in ((3, 7.5, 1.0), (5, 9.5, 2.0), (6, 6.0, 0.8)):
            curtain(Q[q] - Vector((0, 0, 0.8)), Q[q + 1] - Q[q - 1], L, 6, sp, 41 + sd)
        c = Vector(P[1]) + Vector((sd * 4.8, -2.5, 0.9))
        curtain(c, (sd * 9.5, -5), 7.0, 5, 2.4, 45 + sd)
    for u, z, l_, w, m in ((0.0, 29.6, 2.6, 0.13, 'kora_s'), (0.24, 30.6, 2.2, 0.1, 'kora'), (-0.27, 31.0, 2.8, 0.11, 'kora2'), (0.55, 30.2, 2.6, 0.12, 'kora'), (-0.6, 29.8, 2.4, 0.12, 'kora_s'),
                           (0.86, 13.5, 3.0, 0.1, 'kora_s'), (-0.88, 12.0, 3.4, 0.1, 'kora'), (0.84, 7.4, 2.4, 0.1, 'kora'), (-0.8, 6.6, 2.0, 0.09, 'kora_s'), (1.05, 24.0, 3.2, 0.1, 'kora'), (-1.08, 23.0, 3.0, 0.1, 'kora_s')):   # plates of bark
        hull(m, [T.skin(u + du * w, z + dz * l_, 0, 0) + Vector((math.sin(u), -math.cos(u), 0)) * o for du, dz, o in ((-0.8, -0.7, -0.5), (0.1, -1.05, -0.5), (0.9, -0.6, -0.5), (0.9, 0.6, -0.5), (0, 1, -0.5), (-0.9, 0.6, -0.5), (-0.5, -0.5, 0.6), (0.1, -0.8, 0.75), (0.6, -0.4, 0.6), (0.55, 0.4, 0.5), (-0.5, 0.4, 0.5))], None, (-math.sin(u), math.cos(u), 0))
    for u, z, l_ in ((0.13, 30.0, 3.4), (-0.14, 28.6, 2.4), (0.42, 31.0, 3.0), (-0.45, 30.6, 3.6)):                                                # splits
        hull('ciemny', [T.skin(u + du, z + dz * l_, 0, 0) + Vector((math.sin(u), -math.cos(u), 0)) * o for du, dz, o in ((-0.022, 0, -0.3), (0.022, 0, -0.3), (0.01, 1, -0.3), (-0.01, -1, -0.3), (0, 0.3, 0.3), (0, -0.4, 0.3))])
    for i, (u, L) in enumerate(((-0.5, 2.0), (-0.33, 3.2), (-0.12, 2.2), (0.16, 1.6), (0.37, 3.0), (0.52, 2.2))):    # splinters of the torn lip
        z = MOUTH[1] + MOUTH[2] * math.sqrt(1 - (u / MOUTH[0]) ** 2 * 0.75)
        x, y = math.sin(u) * 14.9, yc - math.cos(u) * 14.9
        tube('kora_s' if i % 2 else 'kora', [(x, y + 0.6, z + 0.6), (x * 0.99, y + 0.3, z - L * 0.4), (x * 0.97, y + 0.1, z - L)], [0.75, 0.5, 0.06], 4, 1, None, None, 0.2, i, tip=False)
    for sd in (-1, 1):                                    # moss hanging from the jaw and the brows' ends
        a = -math.pi / 2 + sd * 0.86
        curtain(T.on(10.8, a, 1.13), (-math.sin(a), math.cos(a)), 6.0, 6, 2.2, 51 + sd)
        curtain((sd * 12.8, yc - 8.4, 21.0), (1, sd), 5.0, 4, 1.2, 54 + sd)
    G = 'matka_rece'
    for sd, o in ((-1, 0.3), (1, 1.3)):                   # the arms: from the shoulders round the basin, the hands on the ground
        P = [(sd * 11.5, 36.5, 14.5), (sd * 17.2, 30.0, 11.5), (sd * (18.6 + o * 0.5), 22.0, 5.8), (sd * (18.4 + o), 14.0, 2.6), (sd * (17.8 + o), 7.5, 1.6)]
        tube('korzen', P, [3.0, 2.5, 2.0, 1.55, 1.6], 6, 2, 'mech3', 'korzen2', 0.16, 21 + sd)
        tube('korzen2', [(sd * 12.5, 34.0, 10.0), (sd * 18.6, 28.5, 8.6), (sd * 17.0, 21.5, 6.3), (sd * (19.9 + o), 15.0, 2.6), (sd * (19.2 + o), 10.0, 0.2)], [1.3, 1.1, 0.9, 0.75, 0.4], 5, 2, 'mech3', None, 0.14, 31 + sd)
        curtain((sd * 17.8, 26.0, 7.2), (0, 1), 4.6, 7, 3.2, 47 + sd)
        for f, (dx, dy) in enumerate(((-3.6, -3.4), (-1.3, -5.6), (1.6, -5.4), (3.9, -2.8))):
            h = Vector((sd * (17.8 + o), 7.2, 1.5))
            e = Vector((sd * (17.8 + o + dx), 7.2 + dy, 0))
            tube('korzen', [h, h.lerp(e, 0.5) + Vector((0, 0, 0.75)), h.lerp(e, 0.85) + Vector((0, 0, -0.1)), (e.x + sd * dx * 0.1, e.y + dy * 0.1, -0.4)], [1.0, 0.76, 0.52, 0.16], 4, 1, None, 'korzen2', 0.12, f)
        # the Mother's roots, over the ground to the sides and behind
        for u, L, w in ((1.0, 5, 1.9), (1.75, 10, 1.7), (2.5, 11, 1.7)):
            if sd < 0 and u == 1.75:                       # (under the lowest steps)
                continue
            a = -math.pi / 2 + sd * u
            Q = [T.on(5.5, a, 1.05)]
            for q, lift in ((17.5, 1.1), (17.5 + L * 0.55, 0.6), (17.5 + L, -1.6)):
                b_ = a + (0.12 if q > 18 else 0) * sd
                px, py = STUMP[0] + math.cos(b_) * q, STUMP[1] + math.sin(b_) * q
                Q.append((px, py, ground_z(px, py) + lift))
            tube('korzen', Q, [w * 1.2, w, w * 0.7, w * 0.4], 6, 2, 'mech3', 'korzen2', 0.14, int(u * 9) + sd)
    # ---- the slime: a dark sheet over the lip, ropes of it in front, a few bright runs
    G = 'sluz_spad'
    yl = yc - 15.6                                        # the lip's face
    zp = POOL_Z
    xs = [-6.4, -5.0, -3.4, -1.8, 0.0, 1.9, 3.6, 5.2, 6.5]
    rows = []
    for k, (dy, z, w) in enumerate(((7.0, 7.6, 0.7), (1.6, 7.1, 0.95), (-0.9, 6.3, 1.0), (-1.7, 4.4, 0.92), (-2.0, 2.6, 0.84), (-3.0, zp - 0.1, 1.12))):
        rows.append([Vector((x * w, yl + dy - 0.55 * math.sin(i * 1.9 + 0.6 * k) - (0.5 if i % 2 else 0) + (x / 7) ** 2 * (1.5 if k > 1 else 0), z + 0.35 * math.sin(i * 2.3 + k) * (0 if k in (0, 5) else 1))) for i, x in enumerate(xs)])
    for a, b_ in zip(rows, rows[1:]):
        for i in range(len(xs) - 1):
            face('sluz_c' if (i + 1) % 3 else 'sluz', [a[i], a[i + 1], b_[i + 1], b_[i]], (0, -1, 0.5))
    for i, (x, w, m) in enumerate(((-4.6, 0.85, 'sluz'), (-1.1, 1.05, 'sluz'), (1.3, 0.7, 'sluz'), (3.0, 1.0, 'sluz'), (-3.4, 0.27, 'sluz_j'), (0.3, 0.34, 'sluz_j'), (4.0, 0.24, 'sluz_j'))):
        d = -0.75 if m != 'sluz_j' else -1.45
        slime_rope([(x * 0.8, yl + 4.2, 8.0), (x * 0.95, yl + 0.4 + d, 7.35), (x, yl - 1.7 + d, 5.4), (x * 0.96, yl - 2.1 + d, 3.2), (x * 1.04, yl - 3.0 + d, zp + 0.1)], [w * 0.7, w * 1.05, w * 0.8, w * 0.62, w * 1.5], m, 70 + i)
        if w > 0.7:
            patch('sluz', x * 1.05, yl - 3.6 + d, w * 2.4, w * 1.5, 80 + i, 0.1 + 0.03 * (i % 3), 8, z=zp + 0.1)
    for i, (u, L, w) in enumerate(((-0.42, 5.5, 0.3), (-0.24, 3.4, 0.24), (0.08, 4.6, 0.3), (0.3, 6.2, 0.34), (0.46, 3.0, 0.22))):   # drops from the upper jaw
        z = MOUTH[1] + MOUTH[2] * math.sqrt(1 - (u / MOUTH[0]) ** 2 * 0.8) - 0.8
        x, y = math.sin(u) * 14.6, yc - math.cos(u) * 14.6
        tube('sluz' if i % 2 else 'sluz_c', [(x, y, z + 1.2), (x, y - 0.1, z - L * 0.4), (x, y - 0.1, z - L * 0.85), (x, y - 0.1, z - L)], [w * 2.0, w * 0.8, w * 0.7, w * 1.5], 5, 1, None, None, 0.1, i)
    # ---- the pool in the crook of her arms: a dam of earth and roots, crust along the shore, darker towards the middle
    G = 'staw'
    px, py, ax, ay = POOL
    n = 20
    A = [math.tau * i / n for i in range(n)]
    W = [1 + 0.06 * math.sin(3 * a + 1) + 0.05 * math.sin(7 * a) for a in A]

    def ring(k, z, j=0.0, sd=0):
        return [Vector((px + ax * k * w * (1 + j * (hsh(i, sd) - 0.5)) * math.cos(a), py + ay * k * w * (1 + j * (hsh(i, sd) - 0.5)) * math.sin(a), z)) for i, (a, w) in enumerate(zip(A, W))]
    R = [ring(1.28, -0.4), ring(1.13, zp + 0.2, 0.08, 1), ring(1.0, zp + 0.17, 0.06, 2), ring(0.95, zp, 0.05, 3), ring(0.74, zp + 0.05, 0.3, 4), ring(0.42, zp, 0.5, 5)]
    for k, m in enumerate((None, 'bloto', 'bloto', 'crust', 'sluz_c')):
        for i in range(n):
            j = (i + 1) % n
            mm = m or ('ziemia' if hsh(i, 9) < 0.55 else 'mech3')
            if k == 3 and hsh(i // 2, 8) < 0.45:
                mm = 'sluz_c'
            face(mm, [R[k][i], R[k][j], R[k + 1][j], R[k + 1][i]], (math.cos(A[i]), math.sin(A[i]), 2.0))
    for i in range(n):
        face('sluz', [R[5][i], R[5][(i + 1) % n], Vector((px, py, zp))], (0, 0, 1))
    for k, (u, v, s) in enumerate(((-0.6, -0.35, 1.5), (0.5, -0.5, 1.7), (0.72, 0.1, 1.2), (-0.3, -0.62, 1.0), (-0.78, 0.25, 1.1))):   # rafts of crust
        patch('crust', px + ax * u, py + ay * v, s * 1.3, s * 0.85, 110 + k, 0.16, 8, k, z=zp + 0.03)
    for k, (u, v, s) in enumerate(((-0.35, -0.2, 0.75), (-0.22, -0.3, 0.42), (0.28, -0.32, 0.62), (0.4, -0.18, 0.36), (0.02, -0.58, 0.5), (-0.62, 0.0, 0.45), (0.6, -0.3, 0.4), (0.12, -0.42, 0.3))):
        bubble(px + ax * u, py + ay * v, zp + 0.05, s, k, 'sluz_j' if k % 3 == 1 else 'sluz')
    for k in range(3):                                    # the dam's roots
        a0 = math.radians((196, 238, 287)[k])
        Q = []
        for i in range(5):
            a = a0 + i * 0.24
            q = 1.12 + 0.05 * math.sin(i * 2.1 + k)
            Q.append((px + ax * q * math.cos(a), py + ay * q * math.sin(a), zp + 0.15 + 0.3 * math.sin(i * 1.5 + k)))
        tube('korzen', [(Q[0][0], Q[0][1] , -0.3)] + Q[1:4] + [(Q[4][0], Q[4][1] - 0.4, -0.4)], [0.4, 0.62, 0.55, 0.5, 0.25], 5, 2, 'mech3', 'korzen2', 0.14, 130 + k)
    for k, (deg, w) in enumerate(((228, 1.0), (262, 1.5), (300, 1.1))):   # it spills over the dam into the basin
        a = math.radians(deg)
        P = [(px + ax * q * math.cos(a), py + ay * q * math.sin(a), z) for q, z in ((0.86, zp - 0.1), (1.04, zp + 0.3), (1.2, zp - 0.35), (1.34, 0.12), (1.5, 0.0))]
        tube('sluz', P, [w * 0.7, w * 0.8, w * 0.7, w * 0.9, w * 0.5], 6, 2, None, None, 0.14, 140 + k, 0.4)
    leaves(px - 6, py - 2.5, 2.5, 4, 150, zp)
    leaves(px + 6, py - 2.6, 2.5, 4, 151, zp)
    G = 'huby'
    for i, (deg, z) in enumerate(STEPS):
        a = math.radians(deg)
        fungus(T.on(z + 0.6, a, 0.97), a, 5.0 if i else 5.4, 930 + i, 1.25, None, 7)
    for i, (deg, z, R_) in enumerate(((-28, 21.0, 3.6), (-22, 17.6, 4.4), (-16, 14.0, 5.0), (-34, 25.0, 2.7), (-150, 24.6, 2.6), (-143, 28.0, 2.0))):
        a = math.radians(deg)
        fungus(T.on(z + 0.6, a, 0.98), a, R_, 960 + i, 1.0, None, 6)
        if i in (1, 2, 4):
            curtain(T.on(z - 0.2, a, 1.16), (-math.sin(a), math.cos(a)), 3.4, 4, 1.4, 970 + i)
    t = TREES['p2']                                       # the steps round the tree on the right ledge
    for i in range(6):
        a = math.radians(140 + 42 * i)
        z = 8.6 + 3.2 * i
        fungus(t.on(z - t.z, a, 0.95 if i else 0.85), a, 4.5, 990 + i, 1.25)
    LIGHTS.append(((0.0, 25.0, 8.0), 1500, (0.72, 0.9, 0.35)))
    LIGHTS.append(((0.0, 33.0, 11.5), 900, (0.72, 0.9, 0.35)))


def basin():
    """The Elite's place: the sunken floor between the Mother's hands: a film of slime over black mud, its bank with a crown of
    crusted roots and spore pods."""
    global G
    G = 'niecka'
    ex, ey, er = ELITE
    patch('sluz_c', 0.6, 8.6, 13.2, 11.2, 160, 0.15, 20, 0.1, 'bloto', k0=0.84)
    stream([(-5.4, 17.6), (-6.6, 12.0), (-6.0, 7.0), (-8.4, 1.5), (-9.5, -4.0)], [1.3, 0.6, 1.1, 0.4, 0.8], 4, 'sluz', 'sluz_c', 0.24)
    stream([(-0.8, 17.0), (0.6, 11.5), (0.0, 7.0), (1.4, 2.5)], [1.5, 0.7, 1.2, 0.15], 5, 'sluz', 'sluz_c', 0.24)
    stream([(6.2, 17.6), (7.6, 12.0), (7.6, 6.0), (10.2, 0.5), (11.5, -4.0)], [1.2, 0.5, 1.0, 0.45, 0.8], 6, 'sluz', 'sluz_c', 0.24)
    for i, (x, y, rx, ry, rz) in enumerate(((-3.0, 1.8, 2.6, 1.1, 0.4), (4.4, 8.4, 1.9, 1.0, -0.5), (-9.4, 9.0, 1.3, 2.2, 0.2), (11.4, 9.0, 1.2, 2.0, -0.2))):    # rafts of crust
        patch('crust', x, y, rx, ry, 164 + i, 0.27, 8, rz)
    for i in range(6):
        a, q = i * 2.4, 4 + 8.5 * hsh(i, 2)
        bubble(ex + q * math.cos(a), ey + q * math.sin(a), 0.22, 0.35 + 0.35 * hsh(i, 4), i, 'sluz_j' if i % 4 == 0 else 'sluz')
    G = 'wieniec'
    for i, (a0, a1) in enumerate(((150, 196), (188, 226), (-46, -8), (-16, 30))):   # the crusted roots along the bank
        Q = []
        for k in range(6):
            a = math.radians(a0 + (a1 - a0) * k / 5)
            q = 16.4 + 0.9 * math.sin(k * 2.2 + i)
            x, y = ex + q * math.cos(a), ey + q * math.sin(a)
            Q.append((x, y, ground_z(x, y) + (0.35 + 0.35 * math.sin(k * 1.9 + i) if 0 < k < 5 else -0.7)))
        tube('korzen', Q, [0.35, 0.6, 0.7, 0.62, 0.5, 0.2], 5, 1, 'crust', 'korzen2', 0.16, 180 + i)
    for i, (deg, q, n) in enumerate(((203, 18.2, 4), (230, 18.6, 3), (-24, 18.4, 3), (-50, 18.8, 3))):
        a = math.radians(deg)
        pods(ex + q * math.cos(a), ey + q * math.sin(a), 1.0, 190 + 9 * i, n)


def pods(x, y, s, seed, n=4):
    """Spore pods: ribbed bulbs on bent stalks, split at the top over a glowing core."""
    rr = random.Random(seed)
    for k in range(n):
        a, q = k * 2.4 + rr.uniform(0, 1), 0 if k == 0 else s * rr.uniform(1.7, 2.3)
        r = s * (1.25 if k == 0 else rr.uniform(0.55, 0.85))
        px, py = x + q * math.cos(a), y + q * math.sin(a)
        zz = ground_z(px, py)
        h = r * rr.uniform(0.45, 0.8)
        t = Vector((px + rr.uniform(-0.25, 0.25) * s, py + rr.uniform(-0.25, 0.25) * s, zz + h))
        tube('strak2', [(px, py, zz - 0.4), t], [0.62 * r, 0.4 * r], 5, 1, None, None, 0.1, k)
        A = [math.tau * i / 6 for i in range(6)]
        R = [[t + Vector((r * w * math.cos(b_) * (1.08 if i % 2 else 0.94), r * w * math.sin(b_) * (1.08 if i % 2 else 0.94), r * z)) for i, b_ in enumerate(A)] for w, z in ((0.42, -0.2), (1.0, 0.4), (0.92, 1.0), (0.62, 1.42))]
        c = t + Vector((0, 0, r * 0.7))
        for i in range(3):
            for j in range(6):
                f = [R[i][j], R[i][(j + 1) % 6], R[i + 1][(j + 1) % 6], R[i + 1][j]]
                face('strak' if (j + i) % 2 else 'strak2', f, sum(f, Vector()) / 4 - c)
        face('strak2', R[0], (0, 0, -1))
        top = t + Vector((0, 0, r * 1.7))
        for j in range(6):
            f = [R[3][j], R[3][(j + 1) % 6], top]
            face('zywica', f, sum(f, Vector()) / 3 - c)
            if j % 2 == 0 or k == 0:
                p, q_ = R[3][j], R[3][(j + 1) % 6]
                e = (p + q_) / 2 + ((p + q_) / 2 - top) * 0.35 + Vector((0, 0, r * 0.62))
                o = (p + q_) / 2 - top
                face('strak2', [p, q_, e], o)
                face('strak', [p, q_, e], -o)


# ---------------------------------------------------------------- the gate, the hollows, what the grove has swallowed
def braid(P, r0, r1, seed, strands=3):
    """An arch of roots wound round each other: strands about one curve, moss on their backs."""
    Q = curve(P, 2)
    n = len(Q)
    for s in range(strands):
        S, R = [], []
        for i in range(0, n, 1):
            d = (Q[min(n - 1, i + 1)] - Q[max(0, i - 1)]).normalized()
            u = Vector((0, 1, 0)) - d * d.y
            u.normalize()
            v = d.cross(u)
            t = i / (n - 1)
            w = (r0 + (r1 - r0) * t)
            a = math.tau * s / strands + 4.4 * t + 0.5 * math.sin(3 * t + seed + s)
            S.append(Q[i] + (u * math.cos(a) + v * math.sin(a)) * w * (0.62 + 0.25 * math.sin(7 * t + s * 2)))
            R.append(w * (0.78 if s == 0 else 0.6) * (1 + 0.2 * math.sin(5 * t + 2 * s)))
        tube(('korzen', 'kora2', 'korzen2')[s % 3], S, R, 6 if s == 0 else (5 if s == 1 else 4), 1, 'mech3' if s % 2 == 0 else 'mech', 'kora_z', 0.14, seed + s)
    return Q


def arches():
    global G
    G = 'korzenie_luki'
    g = ground_z
    a1 = braid([(-19.5, -50, g(-19, -50) - 1), (-17.5, -48, 9.0), (-10.5, -48.5, 15.5), (-3, -46, 20.0), (6, -47.5, 18.0), (12.5, -46.5, 12.5), (16.5, -49, 5.0), (18.5, -51, g(18, -51) - 1)], 2.5, 1.2, 61)
    a2 = braid([(21, -44, g(21, -44) - 1), (18.5, -43, 12), (12, -44, 20.0), (3, -44, 24.5), (-6.0, -45, 24.0), (-14, -43.5, 20.5), (-20, -42.5, 12), (-23, -40, g(-23, -40) - 1)], 2.2, 1.1, 62)
    a3 = braid([(-29.5, -2, g(-29, -2) - 1), (-31, -3.5, 15), (-36, -4.5, 19), (-42, -5, 14.5), (-45, -6, 8)], 1.5, 1.1, 63, 2)
    a4 = braid([(29.6, 9, g(29, 9) - 1), (31, 8.5, 16), (36, 9, 20.5), (42, 11, 17), (48, 13, 12)], 1.5, 1.1, 64, 2)
    for i, (Q, ks, L) in enumerate(((a1, (3, 5, 7, 9), 5.0), (a2, (3, 5, 7, 9, 11), 6.0), (a3, (3, 5), 4.5), (a4, (3, 5), 4.5))):
        for k in ks:
            d = Q[k + 1] - Q[k - 1]
            curtain(Q[k] - Vector((0, 0, 1.2)), d, L, 5, 1.7, 1000 + 20 * i + k)
            if k % 4 == 3:                               # dead twigs on the back
                e = Vector((d.x * 0.25, (hsh(i, k) - 0.5) * 5, 4.2 + 2 * hsh(k, i)))
                tube('kora2', [Q[k], Q[k] + e * 0.55 + Vector((0.5, 0.3, 0)), Q[k] + e], [0.55, 0.32, 0.05], 4, 1, None, None, 0.1, k, tip=False)
    for k, (x, y, z, L) in enumerate(((-3.4, -46.4, 18.6, 3.2), (2.2, -46.6, 18.0, 2.2), (7.4, -47.2, 15.9, 2.6), (-8.0, -47.8, 15.8, 1.8))):   # a few slow drops under the gate
        tube('sluz', [(x, y, z + 0.8), (x, y, z - L * 0.5), (x, y, z - L * 0.9), (x, y, z - L)], [0.5, 0.2, 0.16, 0.36], 5, 1, None, None, 0.1, k)


PITS = [(-23.4, 3.0, 2.7), (23.6, 2.0, 2.5)]


def cradles():
    """Where an ent pulled itself out of the ground: a torn hole, the earth thrown up round it, broken root ends. In the left one
    a young one is still asleep, sunk to its waist."""
    global G
    G = 'wykroty'
    for i, (x, y, r) in enumerate(PITS):
        rr = random.Random(690 + i)
        patch('ciemny', x, y, r * 1.15, r * 1.1, 700 + i, 0.16, 10)
        for k in range(9):
            a = math.tau * k / 9
            s = rr.uniform(1.0, 1.6)
            rock(('sciolka', 'ziemia2', 'ziemia')[k % 3], (x + r * 1.2 * math.cos(a), y + r * 1.15 * math.sin(a), 0.05), (s, s, s * 0.6), 700 + 20 * i + k, 9)
        for k in range(5):
            a = math.tau * (k + 0.3) / 5 + i
            p = Vector((x + r * 1.5 * math.cos(a), y + r * 1.45 * math.sin(a), -0.3))
            q = Vector((x + r * 0.85 * math.cos(a + 0.1), y + r * 0.85 * math.sin(a + 0.1), 1.3))
            e = Vector((x + r * 0.55 * math.cos(a + 0.45), y + r * 0.55 * math.sin(a + 0.45), rr.uniform(1.4, 2.6)))
            tube('korzen', [p, q, e], [0.42, 0.34, 0.1], 4, 1, None, 'korzen2', 0.14, k)
    G = 'sadzonka'
    x, y, r = PITS[0]
    T = Trunk(x, y, -0.4, 6.4, 1.5, (0.8, -0.4), -0.35, None, 33, 10, [(0, 1.1), (0.3, 1.0), (0.6, 1.05), (1, 0.75)], 0.12, 0.7, [0, 0.25, 0.5, 0.75, 1.0], 3)
    a0 = T.fa

    def P(u, z, o):
        return T.on(z, a0 + u, o)
    for sd in (-1, 1):
        tube('kora_s', [P(sd * 0.15, 4.45, 1.12), P(sd * 0.55, 4.8, 1.2), P(sd * 1.05, 4.2, 1.08)], [0.2, 0.26, 0.1], 5, 1, 'mech3', None, 0.1, 2)
        hull('ciemny', [P(sd * 0.5 + 0.3 * math.cos(t), 4.1 + 0.3 * math.sin(t), 1.1) for t in [i * math.tau / 6 for i in range(6)]] + [P(sd * 0.5, 4.1, 0.8)])
        q = P(sd * 1.5, 3.8, 0.8)
        d = Vector((math.cos(a0 + sd * 1.3), math.sin(a0 + sd * 1.3), 0))
        f = Vector((math.cos(a0), math.sin(a0), 0))
        tube('kora2', [q, q + d * 1.6 + Vector((0, 0, 0.2)), q + d * 2.0 + f * 1.2 + Vector((0, 0, -2.2)), q + d * 1.4 + f * 2.2 + Vector((0, 0, -2.9))], [0.42, 0.36, 0.28, 0.12], 5, 1, 'mech3', None, 0.12, 4)
        e = Vector((-0.6, sd * 1.7, 1.9 if sd > 0 else 1.1))
        k1 = T.axis(0.95) + e * 0.7
        tube('kora', [T.axis(0.8), k1, k1 + Vector((0.5, sd * 0.2, 1.2)), k1 + Vector((0.2, sd * 1.2, 2.0))], [0.42, 0.3, 0.2, 0.04], 4, 1, 'mech3', None, 0.1, 3, tip=False)
        tube('kora', [k1, k1 + Vector((-0.4, sd * 1.5, 0.5))], [0.2, 0.04], 3, 1, None, None, 0.1, 3, tip=False)
        curtain(k1 - Vector((0, 0, 0.2)), (0, 1), 1.8, 3, 0.7, 60 + sd)
    hull('kora_s', [P(-0.12, 4.2, 1.05), P(0.12, 4.2, 1.05), P(-0.22, 3.4, 1.05), P(0.22, 3.4, 1.05), P(0, 3.45, 1.4)])
    hull('ciemny', [P(u, z, 1.1) for u, z in ((-0.4, 2.8), (0, 3.0), (0.4, 2.8), (0.25, 2.5), (-0.25, 2.5))] + [P(0, 2.75, 0.8)])


def shaft(m, a, b_, r, n=5):
    tube(m, [a, b_], [r, r], n, 1, None, None, 0.05, 1, tip=False)


def wheel(c, r, rz, rx, broken=False):
    with place(c, rz=rz, rx=rx):                          # the axle along local Z
        n = 10
        for k in range(n if not broken else 7):
            a0, a1 = math.tau * k / n, math.tau * (k + 1) / n
            hull('deski2', [(q * math.cos(a), q * math.sin(a), z) for a in (a0, a1) for q in (r * 0.82, r) for z in (-0.2, 0.2)])
        cyl('deski', (0, 0, -0.35), 0.42, 0.7, 6)
        for k in range(5):
            a = math.tau * (k + 0.5) / 5 * (0.68 if broken else 1)
            beam('deski', (0.3 * math.cos(a), 0.3 * math.sin(a), 0), (r * 0.85 * math.cos(a), r * 0.85 * math.sin(a), 0), 0.2)


def cart():
    """A merchant's cart gone down by its head into the slime: the bed eaten through, one wheel off, the load spilled."""
    global G
    G = 'woz'
    x, y, rz = CART
    with place((x, y, 0.75), rz=rz, rx=0.12, ry=0.17):
        for k in range(5):                                # the bed's boards, two eaten short
            w = 0.72
            v = -1.6 + 0.8 * k
            e = (4.0, 2.2, 4.0, 3.1, 4.0)[k]
            hull(('deski', 'deski2')[k % 2], [(u, v + s * w / 2 * (1 if u < 3 else 0.6), z) for u in (-4.0, e) for s in (-1, 1) for z in (0.9, 1.15)])
        for s in (-1, 1):
            box('deski2', (0, s * 1.75, 0.72), (8.0, 0.34, 0.4))
            for u in (-3.7, -1.2, 1.4):
                box('deski2', (u, s * 2.05, 1.95), (0.32, 0.26, 2.3))
            hull('deski', [(u, s * 1.92 + t, z) for u, z0, z1 in ((-4.0, 1.4, 2.2), (0.8 + s, 1.4, 2.1)) for t in (-0.1, 0.1) for z in (z0, z1)])
        hull('deski', [(u, s * 1.92 + t, z) for s in (-1,) for u in (-4.0, 2.4) for t in (-0.1, 0.1) for z in (2.4, 3.0)])
        beam('deski2', (-2.4, -2.9, 0.35), (-2.4, 2.9, 0.35), 0.36)
        beam('deski2', (3.8, 0.4, 0.7), (7.6, 0.9, 0.1), 0.34)
        wheel((-2.4, -2.7, 0.35), 1.9, 0.0, math.pi / 2)
        wheel((-2.4, 2.7, 0.35), 1.9, 0.3, math.pi / 2, True)
    with place((x, y, 0), rz=rz):
        wheel((-2.6, 4.6, 0.5), 1.8, 0.7, 0.2)
        for i, (u, v, m) in enumerate(((3.4, -0.6, 'sluz'), (2.0, 1.2, 'sluz_c'), (4.2, 1.0, 'sluz_c'))):    # slime climbing the boards
            blob(m, (u, v, 0.7), (1.6, 1.0, 0.75), 720 + i, 11)
        for i, (u, v, a) in enumerate(((-5.4, 0.2, 0.3), (2.2, 4.0, 1.0))):    # sacks and a box
            with place((u, v, 0), rz=a):
                if i:
                    box('deski', (0, 0, 0.75), (2.0, 1.6, 1.7), (0.1, 0.12, 0))
                    box('deski2', (0, 0, 0.75), (2.12, 0.3, 1.8), (0.1, 0.12, 0))
                else:
                    blob('plotno', (0, 0, 0.55), (1.15, 0.85, 0.8), 5, 14)
                    blob('plotno', (1.6, 0.5, 0.35), (0.9, 0.7, 0.55), 6, 12)


def well():
    """An old well the slime has risen in: a leaning ring of stones, half its roof down, the slime over its lip."""
    global G
    G = 'studnia'
    x, y, r = WELL
    with place((x, y, 0), rx=0.05, ry=-0.07):
        n = 10
        for lay in range(3):
            for k in range(n):
                if lay == 2 and k in (6, 7):
                    continue
                a = math.tau * (k + 0.5 * (lay % 2)) / n
                w = math.pi / n * 0.95
                j = 0.12 * hsh(lay, k)
                hull(('plyta', 'plyta2', 'skala3')[int(3 * hsh(k, lay, 4))], [(q * math.cos(b_), q * math.sin(b_), z) for b_ in (a - w, a + w) for q in (r - 0.8, r + j) for z in (-0.5 + lay * 1.0, 0.44 + lay * 1.0)])
        A = [math.tau * k / 12 for k in range(12)]
        poly('sluz', [((r - 0.6) * math.cos(a), (r - 0.6) * math.sin(a), 2.0) for a in A])
        bubble(0.4, 0.3, 2.0, 0.5, 1, 'sluz_j')
        bubble(-0.5, -0.2, 2.0, 0.32, 2, 'sluz')
        for s in (-1, 1):
            beam('deski2', (0, s * (r + 0.1), 0.0), (0, s * (r + 0.1), 6.6 if s > 0 else 5.2), 0.5)
        beam('deski2', (0, -r - 0.5, 5.0), (0, r + 0.5, 6.4), 0.42)
        for k in range(5):                                # what is left of the roof
            v = -r - 0.6 + k * 1.15
            z = 4.6 + (v + r) / (2 * r) * 1.25
            if k not in (1,):
                hull(('deski', 'deski2')[k % 2], [(u, v + t, z + dz + h) for t in (0, 1.0) for u, dz in ((0, 0.75), (2.5, -0.9)) for h in (0, 0.18)])
            if k > 2:
                hull(('deski2', 'deski')[k % 2], [(u, v + t, z + dz + h) for t in (0, 1.0) for u, dz in ((0, 0.75), (-2.5, -0.9)) for h in (0, 0.18)])
        for v in (-r + 0.1, r - 0.1):                     # the rafters under the boards
            z = 4.6 + (v + r) / (2 * r) * 1.25
            for s in ((1,) if v < 0 else (1, -1)):
                beam('deski2', (0, v, z + 0.62), (s * 2.5, v, z - 1.03), 0.26)
        a = math.tau * 6.75 / n                          # over the broken lip
        P = [(q * math.cos(a), q * math.sin(a), z) for q, z in ((r - 1.6, 1.9), (r - 0.4, 1.98), (r + 0.25, 1.2), (r + 0.5, 0.3), (r + 1.8, 0.05))]
        tube('sluz', P, [0.6, 0.85, 0.75, 0.9, 0.7], 6, 2, None, None, 0.12, 4, 0.5)
    beam('deski', (x + 1.4, y - r - 1.3, 0.15), (x + 4.2, y - r - 0.4, 0.2), 0.7, 0.18)


def axe(x, y, z, a, tilt, s=1.0):
    """A bearded axe standing with its haft in the mud, the blade to one side."""
    with place((x, y, z), rz=a, rx=tilt):
        tube('deski2', [(0, 0, 0), (0.12 * s, 0, 2.2 * s), (0, 0, 4.3 * s)], [0.17 * s, 0.14 * s, 0.17 * s], 5, 1, None, None, 0.08, 1, tip=False)
        box('rdza', (0.05 * s, 0, 3.75 * s), (0.5 * s, 0.4 * s, 0.7 * s))
        hull('stal', [(0.2 * s, t, z_) for t in (-0.12 * s, 0.12 * s) for z_ in (3.5 * s, 4.0 * s)] + [(1.3 * s, 0, 4.35 * s), (1.45 * s, 0, 3.6 * s), (1.15 * s, 0, 2.6 * s)])


def helmet(x, y, z, a, tilt, s=1.0):
    """An open-faced helmet with a brow band and a nose guard, lying where it fell."""
    with place((x, y, z), rz=a, rx=tilt):
        A = [math.tau * k / 8 for k in range(8)]
        R = [[Vector((s * w * math.cos(b_), s * w * 1.12 * math.sin(b_), s * h)) for b_ in A] for w, h in ((0.8, -0.1), (0.84, 0.35), (0.62, 0.85))]
        c = Vector((0, 0, 0.3 * s))
        for i in range(2):
            for j in range(8):
                f = [R[i][j], R[i][(j + 1) % 8], R[i + 1][(j + 1) % 8], R[i + 1][j]]
                face('rdza' if i == 0 else 'stal', f, sum(f, Vector()) / 4 - c)
        for j in range(8):
            face('stal', [R[2][j], R[2][(j + 1) % 8], Vector((0, 0, 1.08 * s))], (0, 0, 1))
        face('ciemny', R[0], (0, 0, -1))
        box('rdza', (0, -0.92 * s, 0.0), (0.2 * s, 0.14 * s, 0.7 * s))


def shield(x, y, z, a, tilt, s=1.0):
    with place((x, y, z), rz=a, rx=tilt):
        A = [math.tau * k / 10 for k in range(10)]
        hull('deski', [(1.5 * s * math.cos(b_), t, 1.5 * s * math.sin(b_)) for b_ in A for t in (-0.12, 0.12)])
        beam('rdza', (-1.55 * s, 0, 0.35 * s), (1.5 * s, 0, 0.35 * s), 0.34, 0.24)
        beam('rdza', (-1.4 * s, 0, -0.6 * s), (1.4 * s, 0, -0.6 * s), 0.34, 0.24)
        cyl('stal', (0, -0.1, 0), 0.45 * s, 0.4 * s, 7, 0.2 * s, (math.pi / 2, 0, 0))


def chest():
    """A strongbox half sunk in the bank, its lid sprung, coins under the slime."""
    global G
    G = 'lupy'
    x, y, rz = CHEST
    with place((x, y, -0.35), rz=rz, rx=0.12, ry=0.1):
        for s in (-1, 1):
            box('deski', (0, s * 0.95, 0.85), (3.2, 0.22, 1.7))
            box('deski', (s * 1.5, 0, 0.85), (0.22, 1.7, 1.7))
            for u in (-1.1, 1.1):
                box('rdza', (u, s * 1.06, 0.85), (0.3, 0.1, 1.76))
        box('sluz_c', (0, 0, 0.8), (2.9, 1.75, 1.2))
        for k in range(7):
            cyl('zloto', (-1.0 + 0.33 * k, -0.45 + 0.9 * hsh(k, 1), 1.38), 0.24, 0.12, 6, None, (0.3 * hsh(k), 0.3 * hsh(k, 2), 0))
        with place((0, 1.05, 1.72), rx=-1.15):
            hull('deski2', [(u, v, z) for u in (-1.65, 1.65) for v, z in ((-2.0, 0), (0, 0), (-1.6, 0.55), (-0.4, 0.55))])
            for u in (-1.1, 1.1):
                hull('rdza', [(u + t, v, z) for t in (-0.16, 0.16) for v, z in ((-2.08, -0.02), (0.05, -0.02), (-1.64, 0.65), (-0.36, 0.65))])


def swallowed():
    """The travellers' arms round the floor's edge, half taken by moss, roots and slime."""
    global G
    chest()
    G = 'lupy'
    for i, (x, y, z, a, t, s) in enumerate(((-17.6, -4.6, -0.7, 0.5, 0.22, 1.15), (-20.3, -6.2, -0.9, 1.9, -0.3, 1.0), (15.2, 1.0, -0.8, 1.0, 0.25, 1.1), (21.4, -7.2, -0.7, 0.2, -0.2, 1.0), (-20.6, -19.4, -0.7, 2.6, 0.3, 1.05))):
        axe(x, y, z, a, t, s)
        patch('sluz_c' if i in (0, 2) else 'bloto', x, y, 1.1, 0.8, 740 + i, 0.18, 7)
    for i, (x, y, z, a, t, s) in enumerate(((-18.9, -3.2, 0.2, 0.7, 0.25, 0.95), (16.6, -8.6, 0.2, -0.8, -0.3, 0.95), (17.6, -7.4, 0.25, 2.2, 1.1, 0.9), (-25.3, -10.6, 0.3, 0.4, 0.2, 0.9))):
        helmet(x, y, z, a, t, s)
    shield(-20.8, -8.4, 0.95, 0.9, -0.42, 1.0)
    shield(26.0, -9.4, 0.9, -0.9, 0.35, 0.95)
    beam('deski2', (-15.8, -7.6, 0.12), (-21.0, -3.0, 0.5), 0.2)     # a spear trodden into the mud
    hull('stal', [(-15.3, -8.05, 0.1), (-14.6, -8.7, 0.12), (-15.95, -7.75, 0.12), (-15.65, -7.4, 0.12), (-15.75, -7.6, 0.32)])


def grave(x, y, w, h, rz, tilt, seed, roll=0.0):
    """A plain old gravestone, broken off aslant, its face bare: worn edges, a crack, moss, a root over its foot."""
    rr = random.Random(seed)
    t = 1.0
    z = ground_z(x, y)
    with place((x, y, z - 0.9), rz=rz, rx=tilt, ry=roll):
        out = [(-0.5, 0), (0.5, 0), (0.5, 0.55), (0.42, 0.68), (0.1, 0.8), (-0.12, 0.98), (-0.42, 0.95), (-0.5, 0.86)]
        P = [(u * w * rr.uniform(0.95, 1.04), v * h * rr.uniform(0.98, 1.02)) for u, v in out]
        hull('plyta' if seed % 2 else 'plyta2', [(u, t * 0.5, v) for u, v in P] + [(u, -t * 0.3, v) for u, v in P] + [(u * 0.88, -t * 0.55, 0.05 + v * 0.94) for u, v in P])
        hull('plyta2' if seed % 2 else 'skala2', [(0, y_, z_) for y_, z_ in ((-0.1, 0),)] + [(u * w * 0.62, q, v) for u, q, v in ((-1, 0.75, 0), (1, 0.75, 0), (-1, -0.95, 0), (1, -0.95, 0), (-0.94, 0.65, 1.5), (0.94, 0.65, 1.5), (-0.94, -0.85, 1.5), (0.94, -0.85, 1.4))])
        hull('mech3' if seed % 2 else 'mech', [(u * 0.98, sy * t * 0.56, v - 0.25) for u, v in P[3:7] for sy in (-1, 1)] + [(u * 0.8, 0, v + 0.35) for u, v in P[3:7]])
        hull('ciemny', [(u * w, -t * 0.55 - o, v * h) for u, v, o in ((0.42, 0.52, 0), (0.1, 0.42, 0), (-0.06, 0.28, 0), (0.12, 0.36, 0), (0.42, 0.47, 0), (0.1, 0.39, 0.04))])
        tube('korzen', [(-w * 0.75, -0.6, 0.6), (-w * 0.4, -0.85, 2.6), (w * 0.05, -0.75, 3.0), (w * 0.4, -0.95, 1.9), (w * 0.8, -1.3, 0.6)], [0.2, 0.36, 0.34, 0.32, 0.2], 5, 2, 'mech3', 'korzen2', 0.14, seed)
    with place((x + w * 0.75 * math.cos(rz - 0.6), y + w * 0.75 * math.sin(rz - 0.6) - 1.2, z + 0.25), rz=rz + 0.7, rx=0.12):   # the piece that broke off
        hull('plyta2' if seed % 2 else 'plyta', [(u * w * 0.36, v * w * 0.26, s * 0.35) for u, v in ((-1, -0.8), (0.7, -1), (1, 0.3), (0.2, 1), (-0.8, 0.7)) for s in (-1, 1)])


def fern(x, y, s, seed):
    """A drooping fern: seven fronds rising from one crown and bending over, two-sided."""
    rr = random.Random(seed)
    z = ground_z(x, y)
    for k in range(6):
        a = k * math.tau / 6 + rr.uniform(-0.3, 0.3)
        d, v = Vector((math.cos(a), math.sin(a), 0)), Vector((-math.sin(a), math.cos(a), 0))
        L, w = s * rr.uniform(0.85, 1.2), 0.24 * s
        p0 = Vector((x, y, z - 0.1))
        p1 = p0 + d * L * 0.45 + Vector((0, 0, 0.75 * s))
        p2 = p0 + d * L + Vector((0, 0, 0.42 * s))
        m = ('paproc', 'paproc2', 'lisc2')[(k + seed) % 3] if seed % 3 == 0 else ('paproc' if k % 2 else 'paproc2')
        for f in ([p0, p1 + v * w, p1 - v * w], [p1 - v * w, p1 + v * w, p2]):
            face(m, f, (0, 0, 1))
            face(m, f, (0, 0, -1))


def toadstools(x, y, s, seed, n=4):
    rr = random.Random(seed)
    for k in range(n):
        a, q = k * 2.4 + rr.uniform(0, 1), 0 if k == 0 else s * rr.uniform(0.9, 1.6)
        r = s * (0.8 if k == 0 else rr.uniform(0.35, 0.6))
        px, py = x + q * math.cos(a), y + q * math.sin(a)
        z = ground_z(px, py)
        h = r * rr.uniform(1.4, 2.2)
        cyl('huba_j', (px, py, z - 0.3), r * 0.26, h + 0.4, 4, r * 0.2)
        cyl('huba' if (k + seed) % 2 else 'huba2', (px, py, z + h), r, r * 0.72, 6, r * 0.3, (0.12, 0.1 * (k - 1), 0))


def snag(x, y, h, r, seed, lean=(0, 0)):
    """A thin dead trunk: a broken tip, a few bare twigs."""
    rr = random.Random(seed)
    z = ground_z(x, y)
    top = Vector((x + lean[0], y + lean[1], z + h))
    b0 = Vector((x, y, z - 1))
    b0.z = min(ground_z(x + dx, y + dy) for dx in (-2.4, 0, 2.4) for dy in (-2.4, 0, 2.4)) - 0.8     # (its foot in the falling bank)
    tube('kora2' if seed % 2 else 'kora_z', [b0, b0.lerp(top, 0.35) + Vector((0.6, -0.3, 0)), b0.lerp(top, 0.7), top], [r * 1.3, r * 0.85, r * 0.55, 0.1], 5, 1, 'mech3', None, 0.12, seed, tip=False)
    for k in range(3):
        q = b0.lerp(top, 0.42 + 0.17 * k + rr.uniform(-0.03, 0.03))
        a = seed + k * 1.3
        L = h * rr.uniform(0.14, 0.26)
        tube('kora2', [q, q + Vector((math.cos(a) * L * 0.6, math.sin(a) * L * 0.6, L * 0.55)), q + Vector((math.cos(a) * L * 0.8, math.sin(a) * L * 0.8, L * 1.25))], [r * 0.36, r * 0.24, 0.04], 3, 1, None, None, 0.1, k, tip=False)


GRAVES = [(-13.2, -54.5, 4.0, 8.2, 0.35, -0.12, 0.10), (13.8, -55.5, 3.8, 6.6, -0.42, 0.14, -0.12), (-23.6, -37.5, 3.6, 6.4, 0.9, -0.16, 0.08), (26.8, 9.0, 3.4, 6.0, -1.2, -0.18, 0.1)]


def small():
    global G
    G = 'plyty'
    for i, (x, y, w, h, rz, tilt, roll) in enumerate(GRAVES):
        grave(x, y, w, h, rz, tilt, 1401 + i, roll)
    G = 'straki'
    for i, (x, y, s, n) in enumerate(((-41.5, 9.0, 1.2, 2), (48, 39.0, 1.3, 3), (-29.5, 38.5, 1.1, 2))):
        pods(x, y, s, 1200 + i, n)
    G = 'grzyby'
    for i, (x, y, s, n) in enumerate(((21.8, -34.5, 1.3, 3), (26.4, -2.5, 1.3, 4), (-27.0, -4.5, 1.3, 4), (-25.0, 14.5, 1.4, 3))):
        toadstools(x, y, s, 1250 + i, n)
    G = 'uschniete'
    for i, (x, y, h, r, l_) in enumerate(((-58, -20, 27, 0.9, (3, 1)), (-60, 20, 31, 1.0, (4, -2)), (-37, 57, 34, 1.1, (3, -4)), (57, -22, 25, 0.9, (-4, 1)), (60, 26, 30, 1.0, (-5, -2)), (35, 58, 33, 1.0, (-2, -5)), (-24, -56, 17, 0.7, (3, 2)),
                                         (26, -57, 18, 0.7, (-3, 3)))):
        snag(x, y, h, r, 1600 + i, l_)
    G = 'runo'
    rr = random.Random(151)
    n = k = 0
    while n < 30 and k < 6000:
        k += 1
        x, y = rr.uniform(-60, 60), rr.uniform(-60, 56)
        d = bank_d(x, y)
        if way_free(x, y, 5.2) or ramp_d(x, y) < 2.6 or edge_k(x, y) > 0.95 or math.hypot(x - STUMP[0], y - STUMP[1]) < 19 or d < -4:
            continue
        if any(math.hypot(x - q[0], y - q[1]) < 8 for q in list(GIANTS.values())) or any(math.hypot(x - q[0], y - q[1]) < 5.5 for q in PITS + [WELL, CART]):
            continue
        if math.hypot(x - ELITE[0], y - ELITE[1]) < 21 or max(abs(ground_z(x + 1, y) - ground_z(x - 1, y)), abs(ground_z(x, y + 1) - ground_z(x, y - 1))) > 2.0:
            continue
        fern(x, y, rr.uniform(1.8, 3.0), 1700 + n)
        n += 1


def lantern():
    """A rusty lantern on the top of a crooked leaning post, still burning."""
    global G
    G = 'latarnia'
    x, y = 13.5, -39.5
    with place((x, y, 0), rx=0.10, ry=0.2, rz=0.4):
        root([(0, 0, -0.8), (0.25, 0, 3.2), (-0.1, 0.1, 6.5)], 0.36, 0.26, 'kora2', 6)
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


def buried(p):
    """Under the ground's surface for certain (its triangles cut the slopes' curves)."""
    if edge_k(p.x, p.y) > 0.97:
        return False
    return p.z < ground_z(p.x, p.y) - (0.13 if bank_d(p.x, p.y) < -3.5 else 0.7)


def in_wood(p):
    """Inside a solid stretch of a bole."""
    for key, T in TREES.items():
        t = (p.z - T.z) / T.h
        lo = (GIANTS[key][6][1] + 2.0) / T.h if key in GIANTS and GIANTS[key][6] else 0.03
        if key == 'pniak':
            if t < 0.03 or t > 0.74 or (p.y < T.y - 3 and 5 < p.z < 27):
                continue
        elif not lo < t < 0.62:
            continue
        c = T.axis(t)
        if math.hypot(p.x - c.x, p.y - c.y) < T.rad(t) * 0.84:
            return True
    return False


def build_group(g, items, coll):
    if g != 'ctx' and not g.startswith('grunt'):         # faces wholly in the earth are never seen
        for m, b in items.items():
            bmesh.ops.delete(b, geom=[f for f in b.faces if all(buried(v.co) for v in f.verts)], context='FACES')
            if m not in ('prochno', 'ciemny'):
                bmesh.ops.delete(b, geom=[f for f in b.faces if all(in_wood(v.co) for v in f.verts)], context='FACES')
            bmesh.ops.delete(b, geom=[v for v in b.verts if not v.link_faces], context='VERTS')
    items = {m: b for m, b in items.items() if b.faces}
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
    mother()
    basin()
    floor_wear()
    arches()
    cradles()
    cart()
    well()
    swallowed()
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
