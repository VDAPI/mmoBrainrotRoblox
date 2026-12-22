"""Polana Królików: Króliczy Kopiec v01 (swiat.polana-krolikow): the Rabbit Glade of Szepczące Łąki
(meadows_rabbitfields, lvl 1-4), the home of the rabbits and the first hunting ground of the game.

A sunny open meadow round one great burrow hill: 42 high, a soft layered mound of grass cushions with small pale rock
faces and round burrow doors of many sizes, a grassy path winding twice round it to the crest, a blossoming cherry on top
(70 high in all). In its foot, straight ahead of the way in, a burrow 12 wide and 11 high that a player walks into: a
root-lined hollow with a straw nest, a store of giant carrots and a lantern. Front right a fenced vegetable patch with
oversized carrots and cabbages that the rabbits raided (gaps chewed in the fence, tunnels under it, a carrot stuck in a
tunnel); front left a spring falling from the hill, a brook with stepping stones and a forgotten picnic; clover, flowers,
round boulders, birches, three lesser mounds; far right one patch of trampled grass with wolf tracks. The open meadow
r 15 round (0, -27) and the way (0, -44) -> (0, -66) stay flat and empty.

Units: 1 Blender unit = 1 stud. Origin = the middle of the glade at ground level; the approach from -Y. Blender Z up, the
GLB is Y up (game x, z, -y). One object per element group (krolik_<group>), own material slots, object origin = bottom
centre; the 1-stud marker `world_rabbit_glade_01__ref` at the origin.

    /tmp/bpyenv/bin/python build.py --ver v01 [--no-render] [--samples 24] [--shots 1234] [--res 50] [--out dir] [--dbg cams]

Renders (Cycles, 1 thread): _1 the raided vegetable patch, _2 hero 3/4 from above the approach, _3 the great burrow,
_4 player eye on the approach. The context ground is the game's own terrain (Logic/MeadowsTerrain, sampled at the
suggested placement); haze, far trees, rabbits, the wolf and the man are render-only. Montage: python3 montage.py v01 "<tris>"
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
REF = 'world_rabbit_glade_01'
PREFIX = 'krolik_'

PAL = {
    # sunny meadow
    'trawa': '#7C9E4A', 'trawa2': '#8DAE55', 'trawa3': '#698A45', 'trawa_j': '#A2BE62', 'siano': '#B7A95E', 'siano2': '#9E9450',
    'sciezka': '#C4A26A', 'sciezka2': '#B49160', 'ziemia': '#7A5A3C', 'ziemia2': '#8C6A48', 'grzadka': '#5F432E',
    'nora': '#A07A52', 'nora2': '#8A6643', 'czern': '#1E1510', 'gleb': '#3B291C',
    # pale stone, water
    'skala': '#C6BCA8', 'skala2': '#AEA491', 'skala3': '#D6CDBA', 'woda': '#5FAFB4', 'piana': '#E8F4EE',
    # roots, cherry, birches
    'korzen': '#94744F', 'korzen2': '#7C5F42', 'kora': '#6B4C3E', 'kora2': '#7D5B4A', 'kwiat': '#F6C6D2', 'kwiat2': '#F0B2C6',
    'kwiat3': '#FBE3E6', 'brzoza': '#EDE8DC', 'brzoza2': '#3C3936', 'lisc': '#8FB544', 'lisc_j': '#B4CC58', 'lisc_d': '#6C933A',
    # vegetables
    'marchew': '#F29A40', 'marchew2': '#DE8230', 'nac': '#5C9A3A', 'nac2': '#76B248', 'kapusta': '#A9CF78', 'kapusta2': '#84B45C',
    'kapusta3': '#D3E6A6',
    # fence, basket, picnic
    'plot': '#C9AE86', 'plot2': '#B0946C', 'drewno_j': '#EAD3A4', 'wiklina': '#C79A5A', 'wiklina2': '#A67C44',
    'koc_n': '#4F78B0', 'koc_k': '#F3E9D2', 'chleb': '#C88A48', 'gliniany': '#B8734E', 'metal': '#4A4A4E', 'ogien': '#FFB35C',
    # flowers and clover
    'lodyga': '#6A9A40', 'kon': '#4F9446', 'kon2': '#63A850', 'kon_k': '#D58AC4', 'kon_k2': '#F0E2F0', 'platek': '#FBF7EC', 'srodek': '#F2C43C',
    'jaskier': '#F6D243', 'chaber': '#5D7EE0',
}
EMIT = {'ogien': 5.0}
ROUGH = {'woda': 0.12, 'metal': 0.45, 'marchew': 0.5, 'marchew2': 0.5, 'ogien': 0.4}
METAL = {'metal': 0.5}
CTX = {'c_g1': '#7C9E4A', 'c_g2': '#88AA52', 'c_g3': '#72934A', 'c_road': '#BE9E68', 'c_leaf': '#7FA544', 'c_leaf2': '#6A9040',
       'c_leaf3': '#A3BE50', 'c_far': '#7F9CC8', 'c_far2': '#6F8CB8', 'c_man': '#51618C', 'c_trunk': '#7A5E48',
       'c_kr': '#B08D66', 'c_kr2': '#8E6E50', 'c_kr3': '#F2EADC', 'c_nos': '#E0A0A0', 'c_oko': '#1C1614', 'c_wilk': '#7C808A', 'c_wilk2': '#5C6069'}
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
PLAZA = (0.0, -27.0, 15.0)
GATE, DOOR = (0.0, -44.0), (0.0, -66.0)
HX, HY, SY = -2.0, 26.0, 0.85               # the burrow hill's middle, its y squeeze
A0 = math.radians(-62)                      # where the winding path leaves the meadow
TURN = 21.0                                 # height gained a turn
RHO0, PITCH, HW = 39.0, 13.6, 2.9           # the path's radius at the start, its loss a turn, half its width
DOOR0, DOOR1 = 320, 350                     # the great burrow: the columns of the outer bank it opens (degrees along the path)
CREST = 2 * TURN
GARDEN = (28.0, 58.0, -50.0, -24.0)         # x0, x1, y0, y1
TRAMP = (51.0, -6.0, 9.0)                   # where a wolf pack lay
PICNIC = (-52.0, -23.0)
MOUNDS = [(-54, 4, 11.5, 9.5), (50, 38, 14, 17.0), (-49, 46, 14, 14.0), (-26, -54, 8.5, 4.0)]
BROOK = [(-40.5, 10.5, 0.2), (-39.5, 3, 0.0), (-37, -6, -0.2), (-32, -15, -0.35), (-31, -24, -0.5), (-36, -33, -0.65), (-45, -39, -0.8),
         (-56, -42, -0.95), (-68, -47, -1.15)]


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


def edge_r(a):
    c, s = abs(math.cos(a)), abs(math.sin(a))
    return (c ** 2.6 + s ** 2.6) ** (-1 / 2.6) * (66.0 + 1.8 * math.sin(3 * a + 0.9) + 1.3 * math.sin(7 * a + 1))


def edge_k(x, y):
    return math.hypot(x, y - CY) / edge_r(math.atan2(y - CY, x))


def way_free(x, y, pad=0.0):
    return math.hypot(x - PLAZA[0], y - PLAZA[1]) < PLAZA[2] + pad or (abs(x) < 6 + pad and y < -20) or (abs(x) < 7 + pad and -20 < y < 0)


def in_garden(x, y, pad=0.0):
    x0, x1, y0, y1 = GARDEN
    return x0 - pad < x < x1 + pad and y0 - pad < y < y1 + pad


# ---- the hill: a path (angle phi 0..720 degrees from A0) winding up; soft banks between its turns
def warp(a):
    return 1 + 0.028 * math.sin(3 * a + 0.5) + 0.02 * math.sin(5 * a + 2)


def hp(phi, rho, z):
    a = A0 + math.radians(phi)
    k = rho * warp(a)
    return Vector((HX + k * math.cos(a), HY + k * SY * math.sin(a), z))


def ledge(phi, side):
    """side -1 inner, +1 outer edge of the path."""
    u = phi / 360
    return hp(phi, RHO0 - PITCH * u + side * HW, TURN * u)


def rho_of(phi, side):
    return RHO0 - PITCH * phi / 360 + side * HW


RC = rho_of(720, 1)                         # the crest's rim runs in from the path's outer to its inner edge over a turn


def bank_ends(kind, phi):
    """(rho, z) at the foot and at the head of a bank. kind 0: meadow -> path (phi 0..360), 1: path -> the next turn
    (0..360), 2: path -> the crest (360..720)."""
    u = phi / 360
    if kind == 0:
        return (rho_of(0, 1) + (rho_of(0, -1) - rho_of(0, 1)) * u, 0.0), (rho_of(phi, 1), TURN * u)
    if kind == 1:
        return (rho_of(phi, -1), TURN * u), (rho_of(phi + 360, 1), TURN * (u + 1))
    return (rho_of(phi, -1), TURN * u), (RC - 2 * HW * (u - 1), CREST)


ROWS = [(0.0, 0.0), (0.16, 0.36), (0.36, 0.66), (0.66, 0.89), (1.0, 1.0)]     # the cushion's profile (run, rise)


def prof(t):
    t = max(0.0, min(0.9999, t)) * (len(ROWS) - 1)
    i = int(t)
    f = t - i
    return tuple(ROWS[i][k] * (1 - f) + ROWS[i + 1][k] * f for k in (0, 1))


def bank(kind, phi, t):
    (r0, z0), (r1, z1) = bank_ends(kind, phi)
    s, w = prof(t)
    return hp(phi, r0 + (r1 - r0) * s, z0 + (z1 - z0) * w)


def bank_frame(kind, phi, t):
    p = bank(kind, phi, t)
    du = bank(kind, phi + 2, t) - bank(kind, phi - 2, t)
    dv = bank(kind, phi, min(1, t + 0.1)) - bank(kind, phi, max(0, t - 0.1))
    n = du.cross(dv).normalized()
    a = A0 + math.radians(phi)
    if n.dot(Vector((math.cos(a), math.sin(a), 0.5))) < 0:
        n = -n
    return p, n


def hill_k(x, y):
    """Distance from the hill's middle over its foot (< 1 on the hill)."""
    a = math.atan2((y - HY) / SY, x - HX)
    phi = math.degrees(a - A0) % 360
    return math.hypot(x - HX, (y - HY) / SY) / (warp(a) * bank_ends(0, phi)[0][0])


def ground_z(x, y):
    n = math.sin(x * 0.13 + 1.3) * math.cos(y * 0.12) + 0.5 * math.sin(x * 0.31 + y * 0.27)
    z = 0.0
    if not way_free(x, y, 2.0) and not in_garden(x, y, 2):
        z = 0.5 * n + 0.45
        z *= smooth((math.hypot(x - PLAZA[0], y - PLAZA[1]) - PLAZA[2] - 2) / 10) if y > -44 else smooth((abs(x) - 8) / 9)
        z *= smooth((hill_k(x, y) - 1.02) / 0.25)
        gx = max(GARDEN[0] - x, x - GARDEN[1], GARDEN[2] - y, y - GARDEN[3])
        z *= smooth((gx - 2) / 8)
        z *= 0.3 + 0.7 * smooth((math.hypot(x - TRAMP[0], y - TRAMP[1]) - 7) / 6)
        z *= smooth((math.hypot(x - PICNIC[0], y - PICNIC[1]) - 6) / 6)
    for mx, my, r, h in MOUNDS:
        q = math.hypot(x - mx, (y - my) * 1.1) / r
        if q < 1:
            z += h * (1 - q ** 2.6) ** 1.25 * smooth((1 - edge_k(x, y)) / 0.13)
    d, h = path_d(x, y, BROOK)
    if d < 9:
        z += (h + 0.4 - z) * (1 - smooth((d - 3.8) / 5))
    if d < 5.2:
        z += min(0, h - 1.5 - z) * (1 - smooth((d - 1.4) / 3.0))
    d = math.hypot(x + 40.5, y - 9)          # the pool under the spring
    if d < 7.5:
        z += min(0, -1.3 - z) * (1 - smooth((d - 3.4) / 3.2))
    return z


def ground_n(x, y):
    e = 0.8
    return Vector((ground_z(x - e, y) - ground_z(x + e, y), ground_z(x, y - e) - ground_z(x, y + e), 2 * e)).normalized()


# ---------------------------------------------------------------- the meadow
def ground():
    global G
    st = 3.4
    N = 23
    rr = random.Random(3)
    V = {}
    for i in range(-N, N + 1):
        for j in range(-N, N + 1):
            x, y = i * st, j * st + CY
            k = edge_k(x, y) if (i or j) else 0
            if k < 0.93:
                x, y = x + rr.uniform(-0.6, 0.6), y + rr.uniform(-0.6, 0.6)
            V[i, j] = (x, y, k)

    def snap(p):
        x, y, k = p
        if k > 1:
            x, y = x / k, CY + (y - CY) / k
        return (x, y, ground_z(x, y))

    def mat(q):
        x, y, z = (sum(p[a] for p in q) / 3 for a in range(3))
        if path_d(x, y, BROOK)[0] < 2.6 or math.hypot(x + 40.5, y - 9) < 5:
            return 'sciezka2'
        if math.hypot(x - TRAMP[0], y - TRAMP[1]) < TRAMP[2] + rr.uniform(-1.5, 1):
            return 'siano' if rr.random() < 0.6 else 'siano2'
        way = abs(x - 1.2 * math.sin(y * 0.16)) < 3.6 and y < -40
        if way:
            return 'sciezka' if rr.random() < 0.8 else 'sciezka2'
        if hill_k(x, y) < 1.12 and abs(x) < 9 and y < 0:
            return 'nora' if rr.random() < 0.6 else 'nora2'
        nn = math.sin(x * 0.10 + 2) * math.cos(y * 0.11 + 1) + 0.6 * math.sin(x * 0.23 - y * 0.19) + rr.uniform(-0.22, 0.22)
        return 'trawa_j' if nn > 0.85 else ('trawa2' if nn > 0.2 else ('trawa' if nn > -0.6 else 'trawa3'))
    for i in range(-N, N):
        for j in range(-N, N):
            c = [V[i, j], V[i + 1, j], V[i + 1, j + 1], V[i, j + 1]]
            if sum(p[2] > 1 for p in c) > 3 or all(hill_k(p[0], p[1]) < 0.86 for p in c):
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
        face('trawa3', [(*P[0], z[0]), (*P[1], z[1]), (*P[1], -5), (*P[0], -5)], (math.cos(a0), math.sin(a0), 0))


# ---------------------------------------------------------------- the burrow hill
STEP = 5


def hill():
    global G
    rr = random.Random(12)
    J = {}

    def bv(kind, phi, row):
        if row in (0, 4) or kind == 0 and phi in (DOOR0, DOOR1):
            if kind == 0 and row == 0:
                p = bank(0, phi, 0)
                return Vector((p.x, p.y, -0.7))
            return bank(kind, phi, row / 4)
        key = (kind if phi % 360 else 9, phi, row)
        # a shared seam: the outer bank's last column is the next turn's first
        if kind == 0 and phi == 360:
            return bv(1, 0, row)
        if kind == 1 and phi == 360:
            return bv(2, 360, row)
        if key not in J:
            p, n = bank_frame(kind, phi, row / 4)
            (_, z0), (_, z1) = bank_ends(kind, phi)
            J[key] = p + n * rr.uniform(-0.55, 0.65) * min(1, (z1 - z0) / 8)
        return J[key]
    tone = (('trawa3', 'trawa3', 'trawa'), ('trawa', 'trawa3', 'trawa'), ('trawa', 'trawa2', 'trawa2'), ('trawa_j', 'trawa2', 'trawa_j'))
    for kind, f0 in ((0, 0), (1, 0), (2, 360)):
        G = ('kopiec_d', 'kopiec_s', 'kopiec_g')[kind]
        for c in range(360 // STEP):
            p0, p1 = f0 + c * STEP, f0 + (c + 1) * STEP
            if kind == 0 and DOOR0 <= p0 < DOOR1:
                continue
            a = A0 + math.radians(p0 + STEP / 2)
            for r in range(4):
                q = [bv(kind, p0, r), bv(kind, p1, r), bv(kind, p1, r + 1), bv(kind, p0, r + 1)]
                tr = ((0, 1, 2), (0, 2, 3)) if (c + r) % 2 else ((0, 1, 3), (1, 2, 3))
                for t in tr:
                    p3 = [q[i] for i in t]
                    if (p3[1] - p3[0]).cross(p3[2] - p3[0]).length > 0.02:
                        face(rr.choice(tone[r]), p3, (math.cos(a), math.sin(a), 0.6))
    G = 'sciezka'
    for c in range(720 // STEP):            # the winding path: a worn middle, grass at its lips
        p0, p1 = c * STEP, (c + 1) * STEP
        L = [[ledge(p, -1).lerp(ledge(p, 1), t) - Vector((0, 0, 0.22 if 0 < t < 1 and 0 < p < 720 else 0)) for t in (0, 0.15, 0.84, 1)] for p in (p0, p1)]
        for i, m in enumerate(('trawa', 'sciezka' if rr.random() < 0.75 else 'sciezka2', 'trawa_j')):
            face(m, (L[0][i], L[1][i], L[1][i + 1], L[0][i + 1]), (0, 0, 1))
    G = 'kopiec_g'                          # the crest: a soft dome
    rim = [bank(2, 360 + k * STEP, 1) for k in range(360 // STEP + 1)]
    mid = [p.lerp(Vector((HX, HY, CREST)), 0.5) + Vector((0, 0, 1.1)) for p in rim[::4]]
    top = Vector((HX, HY, CREST + 1.4))
    for k in range(len(rim) - 1):
        face(rr.choice(('trawa_j', 'trawa2')), (rim[k], rim[k + 1], mid[k // 4]), (0, 0, 1))
        if k % 4 == 3:
            face('trawa_j', (rim[k + 1], mid[k // 4 + 1], mid[k // 4]), (0, 0, 1))
    for k in range(len(mid) - 1):
        face(rr.choice(('trawa_j', 'trawa2')), (mid[k], mid[k + 1], top), (0, 0, 1))
    face('trawa2', (rim[-1], mid[-1], mid[0], rim[0]), (math.cos(A0 + 1.6), math.sin(A0 + 1.6), 1))
    # pale rock faces peeping out of the banks
    G = 'skalki'
    for i, (kind, phi, t, s, n) in enumerate(((0, 303, 0.35, 5.2, 3), (0, 226, 0.4, 5.0, 3), (0, 180, 0.35, 4.6, 2), (0, 120, 0.4, 3.6, 2), (1, 20, 0.30, 4.8, 3), (1, 58, 0.45, 4.0, 2),
                                              (1, 95, 0.35, 5.0, 3), (1, 185, 0.4, 5.2, 3), (1, 236, 0.35, 5.0, 2), (1, 286, 0.42, 5.0, 3), (1, 334, 0.30, 4.6, 2), (2, 384, 0.40, 4.8, 3),
                                              (2, 445, 0.45, 5.0, 3), (2, 505, 0.4, 4.6, 2), (2, 590, 0.4, 4.0, 2))):
        for k in range(n):
            off = (k - (n - 1) / 2) * s * 0.95
            rho = (bank(kind, phi, t) - Vector((HX, HY, 0))).to_2d().length
            ph = phi + math.degrees(off / rho)
            p, nn = bank_frame(kind, ph, t + (0.10 if k % 2 else -0.04))
            hh = s * rr.uniform(0.95, 1.4) * (1.15 if k == n // 2 else 0.8)
            az = math.atan2(nn.y, nn.x)
            with place(p - nn * s * 0.10, rz=az + rr.uniform(-0.25, 0.25), ry=-0.35 + 0.5 * nn.z * 0.4):
                N, t0 = 7, rr.uniform(0, 1)
                w = s * rr.uniform(0.68, 0.88)
                E = []
                for e in range(N):
                    c, d = math.cos(t0 + math.tau * e / N), math.sin(t0 + math.tau * e / N)
                    q = rr.uniform(0.85, 1.12) / max(abs(c), abs(d)) ** 0.55
                    E.append((w * q * c, hh * 0.52 * q * d))
                ox, oz = rr.uniform(-0.12, 0.12) * w, rr.uniform(0, 0.12) * hh
                hull(('skala', 'skala3', 'skala2')[(i + k) % 3], [(-s * 0.45, y * 1.1, z * 1.1) for y, z in E] + [(s * rr.uniform(0.04, 0.16), y * 0.9, z * 0.9) for y, z in E] +
                     [(s * rr.uniform(0.20, 0.28), y * 0.5 + ox, z * 0.5 + oz) for y, z in E[::2]])
                if k == n // 2:
                    hull('trawa_j' if i % 2 else 'trawa2', [(x, y * w, hh * z) for x, y, z in ((s * 0.22, -0.7, 0.44), (s * 0.28, 0.1, 0.50), (s * 0.2, 0.75, 0.42), (-s * 0.5, -0.9, 0.5), (-s * 0.5, 0.9, 0.5), (0, -0.5, 0.68), (0, 0.4, 0.70), (-s * 0.4, 0, 0.8))])


# ---------------------------------------------------------------- burrow doors
def burrow(p, n, r, seed, spill=True, stones=False):
    """A round burrow door: an earth ring standing out of the slope with a grass brow, a funnel into the dark, dug earth."""
    rr = random.Random(seed)
    p = Vector(p)
    n = Vector((n.x, n.y, max(0.05, n.z * 0.9))).normalized()
    lift = 0.15 + 0.2 * r
    u = Vector((-n.y, n.x, 0)).normalized()
    v = n.cross(u)
    if v.z < 0:
        v = -v
    N = 10 if r > 1.8 else 8
    j = [rr.uniform(0.93, 1.09) for _ in range(N)]

    def ring(k, d):
        return [p + (u * math.cos(math.tau * i / N) + v * math.sin(math.tau * i / N)) * r * k * j[i] + n * (d * r + (lift if d > 0 else 0)) for i in range(N)]
    R = [ring(1.62, -0.75), ring(1.42, 0.30), ring(1.04, 0.42), ring(0.90, 0.02)]
    for i in range(N):
        i2 = (i + 1) % N
        up = math.sin(math.tau * (i + 0.5) / N)
        c = p + n * -0.2 * r
        for a in range(3):
            q = (R[a][i], R[a][i2], R[a + 1][i2], R[a + 1][i])
            m = ('trawa2' if up > -0.35 else 'nora2') if a == 0 else ('trawa_j' if up > 0.25 else ('nora' if i % 2 else 'nora2')) if a == 1 else 'gleb'
            mid = sum(q, Vector()) / 4
            face(m, q, (mid - c) if a == 0 else (n + (mid - c) * 0.2) if a == 1 else (c - mid + n * 0.5))
    face('czern', R[3], n)
    if stones:
        for i in range(N):
            if math.sin(math.tau * i / N) > -0.5:
                q = R[2][i] + (R[1][i] - R[2][i]) * 0.4
                rock(('skala', 'skala3', 'skala2')[i % 3], q, (r * 0.34, r * 0.34, r * 0.32), seed * 20 + i, 9)
    if spill:
        q = p + n * r * 0.6 - v * r * 1.02
        o = Vector((n.x, n.y, 0)).normalized()
        hull('nora', [q + u * a * r + o * b * r + Vector((0, 0, c * r)) for a, b, c in ((-1.0, -0.3, 0.05), (1.0, -0.3, 0.05), (-0.8, 0.9, -0.45), (0.9, 0.8, -0.45), (0, 1.35, -0.6), (0, 0.4, 0.12), (-0.6, -0.4, -0.7), (0.6, -0.4, -0.7))])


DOORS = [  # bank, degrees along the path, height on it, radius
    (0, 300, 0.80, 1.0), (0, 284, 0.36, 2.7), (0, 243, 0.42, 1.9), (0, 205, 0.4, 2.3), (0, 158, 0.42, 1.8), (0, 90, 0.5, 1.1),
    (1, 7, 0.62, 1.5), (1, 38, 0.44, 3.0), (1, 73, 0.55, 1.6), (1, 118, 0.42, 2.5), (1, 160, 0.5, 1.7), (1, 212, 0.45, 2.3),
    (1, 262, 0.55, 1.6), (1, 268, 0.12, 1.1), (1, 309, 0.42, 2.8), (1, 352, 0.45, 1.8),
    (2, 366, 0.60, 1.3), (2, 405, 0.42, 2.5), (2, 424, 0.6, 1.2), (2, 470, 0.45, 2.0), (2, 540, 0.45, 1.6)]


def doors():
    global G
    for i, (kind, phi, t, r) in enumerate(DOORS):
        G = 'nory_d' if kind == 0 else 'nory_g'
        p, n = bank_frame(kind, phi, t)
        burrow(p, n, r, 40 + i, False, r > 2.4)
        if r > 1.7:                         # dug earth sliding down the bank
            rho = (p - Vector((HX, HY, p.z))).length
            (_, z0), (_, z1) = bank_ends(kind, phi)
            up = (r * 0.8) / (z1 - z0)
            fan = []
            for e, w in enumerate((0.8, 1.1, 1.15, 0.7)):
                tt = max(0.01, t - up * 0.75 - e / 3 * min(t, r * 1.7 / (z1 - z0)))
                for sx in (-1, 0, 1):
                    q, nn = bank_frame(kind, phi + sx * math.degrees(w * r / rho), tt)
                    fan.append(q + nn * ((0.75 if sx == 0 else 0.5) if e < 3 else 0.25))
            for e in range(3):
                for k in range(2):
                    c = e * 3 + k
                    face('nora' if (k + e) % 2 else 'nora2', (fan[c], fan[c + 1], fan[c + 4], fan[c + 3]), n)
    G = 'nory_d'
    for i, (x, y, r) in enumerate(((-50.5, -3.3, 1.9), (-45.6, 1.6, 1.2), (45.0, 29.2, 2.4), (51.5, 27.6, 1.4), (39.4, 37.5, 1.5), (-43.5, 37.6, 2.0), (-49.5, 35.4, 1.2), (-27, -59.2, 1.2))):
        n = ground_n(x, y)
        burrow((x, y, ground_z(x, y) + r * 0.25), n, r, 90 + i, True, r > 2.2)


# ---------------------------------------------------------------- the great burrow
def great():
    global G
    rr = random.Random(8)
    G = 'wielka_nora'
    c = (DOOR0 + DOOR1) / 2
    M = bank(0, c, 0)
    a = math.atan2(M.y - bank(0, c, 0.5).y, M.x - bank(0, c, 0.5).x)
    o, u, up = Vector((math.cos(a), math.sin(a), 0)), Vector((-math.sin(a), math.cos(a), 0)), Vector((0, 0, 1))

    def L(x, d, z):                         # local: x across, d into the hill, z up
        return M + u * x - o * d + up * z
    W, H = 6.1, 11.2

    def arch(th, w=W, h=H):
        return w * math.copysign(abs(math.cos(th)) ** 0.86, math.cos(th)), h * max(0.0, math.sin(th)) ** 0.9
    # the opened bank's edge: up the left column, along the path's lip, down the right one
    left = [bank(0, DOOR0, r / 4) for r in range(5)]
    right = [bank(0, DOOR1, r / 4) for r in range(5)]
    lip = [ledge(p, 1) for p in range(DOOR0 + STEP, DOOR1, STEP)]
    B = left + lip + right[::-1]
    th = []
    for p in B:
        d = p - M
        th.append(max(0.0, min(math.pi, math.atan2(d.z, d.dot(u)))))
    A, F = [], []
    for p, t in zip(B, th):
        x, z = arch(t)
        A.append(L(x, -1.0 + 0.16 * z, z))
        x2, z2 = arch(t, W + 2.6, H + 2.6)
        q = L(x2, -1.3 + 0.30 * z2, z2)
        F.append(q if (p - M).length > (q - M).length * 0.95 else p.lerp(q, 0.5))
    for i in range(len(B) - 1):
        s = 1 if i < 0 else 0
        for P0, P1, m in ((B, F, ('trawa', 'trawa2')), (F, A, ('nora2', 'nora'))):
            face(m[(i + s) % 2], (P0[i], P0[i + 1], P1[i + 1], P1[i]), o + up * 0.3)
    # the hollow: rings going in
    n = 12
    rings = []
    for d, w, h, z in ((-1.0, W, H, 0), (2.5, 5.7, 10.4, 0), (6.5, 7.6, 11.6, 0), (12, 8.6, 12.2, 0), (17, 7.2, 10.2, 0), (20.5, 3.6, 5.6, 0)):
        R = []
        for k in range(n + 1):
            t = math.pi * k / n
            x, zz = arch(t, w, h)
            j = 0 if d < 0 else rr.uniform(-0.35, 0.35)
            R.append(L(x * (1 + 0.05 * j), d + (0.16 * zz if d < 0 else j), zz + z - (0.4 if k in (0, n) else 0)))
        rings.append(R)
    for i in range(len(rings) - 1):
        mid = L(0, (-1, 2.5, 6.5, 12, 17)[i] + 2, 4)
        for k in range(n):
            q = (rings[i][k], rings[i][k + 1], rings[i + 1][k + 1], rings[i + 1][k])
            face(('nora', 'nora2', 'ziemia2')[rr.randrange(3)], q, mid - sum(q, Vector()) / 4)
    face('ziemia', rings[-1], o)
    fl = [(-6.4, -2.4), (-4.2, -4.6), (-1.0, -3.8), (2.2, -5.4), (4.6, -3.7), (6.5, -2.6), (6.2, 2.5), (8.2, 7), (9.2, 12), (7.8, 17), (4, 21), (-4, 21), (-7.8, 17), (-9.2, 12), (-8.2, 7), (-6.2, 2.5)]
    face('nora', [L(x, d, 0.16) for x, d in fl], up)
    # a thick rim of earth and roots, a grass brow, stones at its feet
    G = 'korzenie'
    for k, (w, h, dd, r, m) in enumerate(((W + 0.9, H + 0.9, -1.5, 0.95, 'korzen'), (W + 2.0, H + 1.9, -1.0, 0.6, 'korzen2'))):
        P = []
        for i in range(11):
            t = math.pi * (0.02 + 0.96 * i / 10)
            x, z = arch(t, w + 0.35 * math.sin(i * 1.9 + k), h + 0.4 * math.sin(i * 2.3 + k * 2))
            P.append(L(x, dd + 0.18 * z, z - (0.8 if i in (0, 10) else 0)))
        for i in range(10):
            w0, w1 = r * (1.25 - 0.4 * math.sin(math.pi * i / 10)), r * (1.25 - 0.4 * math.sin(math.pi * (i + 1) / 10))
            limb(m, P[i], P[i + 1], w0, w1, 6)
    for i, (x, r) in enumerate(((-8.6, 1.5), (9.0, 1.4), (-10.6, 0.9), (11.2, 0.8))):
        rock(('skala', 'skala3')[i % 2], L(x, -1.6, 0.5), (r, r * 0.9, r * 0.9), 60 + i, 14)
    for i in range(9):                      # grass hanging over the brow
        t = math.pi * (0.2 + 0.6 * i / 8)
        x, z = arch(t, W + 2.9, H + 2.7)
        q = L(x, -0.6 + 0.26 * z, z)
        s = rr.uniform(0.9, 1.4)
        hull(('trawa_j', 'trawa2')[i % 2], [q + u * dx * s + up * dz * s - o * dd * s for dx, dz, dd in ((-1.6, 0.3, 0.5), (1.6, 0.3, 0.5), (-1.2, 0.8, 0), (1.2, 0.8, 0), (-0.7, -0.9, -0.55), (0.5, -1.2, -0.6), (0, 0.4, -0.9), (0, 0.9, 1.2))])
    for i, (d, w, h, r, t0, t1) in enumerate(((4.2, 6.2, 10.6, 0.5, 0.03, 0.62), (7.0, 7.6, 11.4, 0.55, 0.97, 0.30), (10.2, 8.4, 11.9, 0.6, 0.02, 0.66), (13.4, 8.3, 11.6, 0.55, 0.98, 0.38), (16.4, 7.3, 10.3, 0.5, 0.05, 0.6))):
        P = []                              # roots running up the walls and over the vault, thinning out
        for k in range(8):
            t = math.pi * (t0 + (t1 - t0) * k / 7)
            x, z = arch(t, w, h)
            P.append(L(x * 0.97, d + 0.9 * math.sin(k * 0.9 + i), z * 0.97 - (0.5 if k == 0 else 0)))
        for k in range(7):
            limb('korzen' if i % 2 else 'korzen2', P[k], P[k + 1], r * (1.3 - 0.13 * k), r * (1.17 - 0.13 * k), 5)
        limb('korzen', P[3], P[3] + (P[4] - P[3]) * 1.3 + (-o) * (1.6 if i % 2 else -1.6), r * 0.5, 0.1, 5)
    # the store of giant carrots, the straw nest, a lantern somebody left
    G = 'spizarnia'
    for i, (x, d, z, ln, j) in enumerate(((4.6, 14.6, 1.0, 7.4, 0.04), (4.9, 16.9, 1.0, 7.8, -0.05), (4.4, 18.9, 1.0, 6.6, 0.03), (4.9, 15.7, 2.6, 7.0, -0.03), (4.5, 17.8, 2.6, 6.8, 0.05), (4.7, 16.8, 4.2, 6.4, 0.0))):
        carrot(L(x, d, z), (-u + o * j).normalized(), ln, 1.05, 70 + i)
    for i, (x, d, z) in enumerate(((-6.6, 13.4, 1.5), (6.6, 11.4, 1.4))):
        cabbage(L(x, d, z - 1.2), 1.7, 80 + i, 5)
    q = L(-5.2, 8.6, 0.1)
    for k in range(12):
        t = math.tau * k / 12
        c2 = q + Vector((2.9 * math.cos(t), 2.5 * math.sin(t), 0.45))
        d2 = Vector((-math.sin(t), math.cos(t), rr.uniform(-0.1, 0.25)))
        beam(('siano', 'siano2')[k % 2], c2 - d2 * 1.1, c2 + d2 * 1.1, 0.7, 0.95, rr.uniform(0, 1.5))
    face('siano', [q + Vector((2.8 * math.cos(math.tau * k / 9), 2.4 * math.sin(math.tau * k / 9), 0.35)) for k in range(9)], up)
    q = L(6.0, 7.2, 0.16)
    lantern(q)


def lantern(q):
    x, y, z = q
    cyl('metal', (x, y, z), 0.62, 0.22, 6)
    cyl('ogien', (x, y, z + 0.22), 0.42, 0.95, 6, 0.36)
    for k in range(3):
        a = k * math.tau / 3 + 0.4
        limb('metal', (x + 0.52 * math.cos(a), y + 0.52 * math.sin(a), z + 0.2), (x + 0.46 * math.cos(a), y + 0.46 * math.sin(a), z + 1.25), 0.06, 0.06, 4)
    cyl('metal', (x, y, z + 1.2), 0.6, 0.45, 6, 0.16)
    LIGHTS.append(((x, y, z + 2.6), 620, (1.0, 0.68, 0.36)))


# ---------------------------------------------------------------- vegetables
def leafy(p, d, L, w, m):
    """One feathery carrot leaf: a bent, pointed blade with thickness."""
    p, d = Vector(p), Vector(d).normalized()
    s = d.cross(Vector((0, 0, 1)))
    s = s.normalized() if s.length > 0.05 else Vector((1, 0, 0))
    n = s.cross(d)
    hull(m, [p + s * 0.08, p - s * 0.08, p + d * L * 0.55 + s * w + n * 0.12 * L, p + d * L * 0.55 - s * w + n * 0.12 * L, p + d * L * 0.6 + n * (0.12 * L + 0.16), p + d * L - n * 0.12 * L])


def carrot(p, d, L, r, seed, leaves=4, eaten=False):
    """A giant carrot: shoulder at p, the tip L along d."""
    rr = random.Random(seed)
    p, d = Vector(p), Vector(d).normalized()
    s = d.orthogonal().normalized()
    t = d.cross(s)
    n = 7
    prev = None
    P = ((-0.02, 0.45), (0.05, 0.95), (0.30, 0.92), (0.62, 0.6), (0.92, 0.2)) if not eaten else ((-0.02, 0.45), (0.05, 0.95), (0.30, 0.92), (0.5, 0.74))
    for i, (q, k) in enumerate(P):
        c = p + d * L * q + s * 0.05 * L * math.sin(q * 3 + seed)
        ring = [c + (s * math.cos(math.tau * a / n) + t * math.sin(math.tau * a / n)) * r * k * rr.uniform(0.95, 1.05) for a in range(n)]
        if prev:
            for a in range(n):
                b_ = (a + 1) % n
                qd = (prev[0][a], prev[0][b_], ring[b_], ring[a])
                face('marchew2' if i == 2 and a % 3 == 0 or i == 3 and a % 3 == 1 else 'marchew', qd, sum(qd, Vector()) / 4 - (prev[1] + c) / 2)
        else:
            face('marchew2', ring, -d)
        prev = (ring, c)
    if eaten:
        face('drewno_j', prev[0], d)
    else:
        tip = p + d * L * 1.02
        for a in range(n):
            face('marchew2', (prev[0][a], prev[0][(a + 1) % n], tip), (prev[0][a] + prev[0][(a + 1) % n]) / 2 - prev[1])
    for k in range(leaves):
        a = math.tau * k / max(1, leaves) + seed
        v = -d * 1.0 + (s * math.cos(a) + t * math.sin(a)) * (0.35 + 0.3 * (k % 2))
        leafy(p - d * 0.02 * L, v, L * rr.uniform(0.5, 0.75) * (1 if L < 6 else 0.7), r * 0.42, ('nac', 'nac2')[k % 2])


def cabbage(p, r, seed, leaves=7, eaten=False):
    rr = random.Random(seed)
    x, y, z = p
    blob('kapusta3' if eaten else 'kapusta', (x, y, z + r * 0.78), (r * 0.74, r * 0.74, r * 0.72), seed, 13)
    for k in range(leaves):
        if eaten and k % 3 == 1:
            continue
        a = math.tau * k / leaves + rr.uniform(-0.15, 0.15)
        f = 1.0 if k % 2 else 0.86
        ca, sa = math.cos(a), math.sin(a)

        def q(rad, side, h):
            return (x + ca * rad * r - sa * side * r, y + sa * rad * r + ca * side * r, z + h * r)
        hull('kapusta2' if k % 2 else 'kapusta', [q(0.35, -0.2, 0.05), q(0.35, 0.2, 0.05), q(0.95 * f, -0.55, 0.42), q(0.95 * f, 0.55, 0.42), q(1.18 * f, -0.34, 0.95), q(1.22 * f, 0.3, 0.9), q(0.80 * f, 0.0, 0.32), q(1.02 * f, 0, 0.42)])


def picket(x, y, a, h, m, lean=0.0, chew=False, z=0.0):
    with place((x, y, z), rz=a, ry=lean):
        w, t = 0.42, 0.14
        top = [(-w, h * 0.86), (0, h), (w, h * 0.86)] if not chew else [(-w, h * 0.62), (-0.1, h * 0.95), (w, h * 0.7)]
        hull(m, [(sx * w, sy * t, -0.5) for sx in (-1, 1) for sy in (-1, 1)] + [(xx, sy * t, zz) for xx, zz in top for sy in (-1, 1)], cut=True)
        if chew:
            hull('drewno_j', [(xx * 0.98, sy * (t + 0.03), zz + 0.04) for xx, zz in top for sy in (-1, 1)] + [(xx * 0.98, sy * (t + 0.03), zz - 0.25) for xx, zz in top for sy in (-1, 1)])


def garden():
    global G
    rr = random.Random(21)
    x0, x1, y0, y1 = GARDEN
    G = 'warzywnik'
    nr = 5
    for k in range(nr):                     # tilled beds running along x, a path between each
        G = 'warzywnik'
        yc = y0 + 3.6 + k * (y1 - y0 - 7.2) / (nr - 1)
        m = 8
        for s in range(m):
            xa, xb = x0 + 2.2 + (x1 - x0 - 4.4) * s / m, x0 + 2.2 + (x1 - x0 - 4.4) * (s + 1) / m
            if (k, s) in ((3, 2), (1, 5)):      # dug through
                continue
            j0, j1 = 0.25 * math.sin(s * 1.7 + k), 0.25 * math.sin((s + 1) * 1.7 + k)
            hull('grzadka' if (s + k) % 3 else 'ziemia', [(xa, yc - 1.7, 0), (xb, yc - 1.7, 0), (xa, yc + 1.7, 0), (xb, yc + 1.7, 0), (xa, yc - 0.8 + j0, 0.85), (xb, yc - 0.8 + j1, 0.85),
                                                            (xa, yc + 0.8 + j0, 0.85), (xb, yc + 0.8 + j1, 0.85)], cut=True)
        n = 7
        for s in range(n):
            x = x0 + 4 + (x1 - x0 - 8) * s / (n - 1) + rr.uniform(-0.4, 0.4)
            if (k, s) in ((3, 2), (1, 5), (1, 4), (2, 0), (4, 5), (0, 2)):
                continue
            if k % 2 == 0:
                big = 1.0 + 0.45 * ((s * 3 + k) % 4 == 1)
                tl = Vector((rr.uniform(-0.18, 0.18), rr.uniform(-0.18, 0.18), -1))
                G = 'marchewki'
                carrot((x, yc, 0.7 + 2.3 * big), tl, 5.2 * big, 1.15 * big, 300 + 10 * k + s, 5)
            else:
                G = 'kapusty'
                cabbage((x, yc, 0.55), rr.uniform(1.75, 2.35), 400 + 10 * k + s, 7, (s + k) % 3 == 0)
    G = 'marchewki'
    carrot((31.5, -37.6, 1.0), (0.95, 0.35, -0.05), 5.4, 1.1, 350, 4, True)       # gnawed and dropped
    carrot((41.0, -27.4, 1.0), (-0.6, 0.75, -0.08), 5.0, 1.05, 351, 3)
    carrot((25.2, -31.2, 1.15), (1, -0.25, -0.10), 6.6, 1.2, 352, 4)              # being pulled out under the fence
    carrot((21.6, -14.5, 0.9), (0.75, -0.55, -0.03), 5.0, 0.95, 353, 3, True)     # lost on the way to the great burrow
    # the fence: weathered pickets on two rails, gaps chewed in it
    G = 'plotek'
    H = 3.4
    per = [((x0, y0), (x1, y0)), ((x1, y0), (x1, y1)), ((x1, y1), (x0, y1)), ((x0, y1), (x0, y0))]
    gaps = {0: [(9.5, 14.5)], 1: [(15, 21.5)], 2: [(6, 9)], 3: [(3.2, 9.6), (17.0, 21.0)]}
    for e, (a, b_) in enumerate(per):
        a, b_ = Vector((*a, 0)), Vector((*b_, 0))
        L = (b_ - a).length
        d = (b_ - a) / L
        rz = math.atan2(d.y, d.x)
        out = Vector((d.y, -d.x, 0))
        n = round(L / 5.2)
        for k in range(n):
            p = a + d * L * k / n
            cyl('plot2', (p.x, p.y, -0.6), 0.42, H + 0.9, 5, 0.36, (0, 0, k))
        s0 = 0.0
        for g0, g1 in gaps[e] + [(L, L)]:
            if g0 - s0 > 0.5:
                for z in (1.0, 2.4):
                    beam('plot2', a + d * (s0 + 0.0) + Vector((0, 0, z)), a + d * (g0 - 0.0) + Vector((0, 0, z + rr.uniform(-0.12, 0.12))), 0.2, 0.34, 0.0)
            s0 = g1
        m = int(L / 1.55)
        for k in range(m):
            t = (k + 0.5) * L / m
            ing = [g for g in gaps[e] if g[0] < t < g[1]]
            p = a + d * t + out * 0.32
            if ing:
                g = ing[0]
                edge = min(t - g[0], g[1] - t)
                if edge < 1.0:
                    picket(p.x, p.y, rz, H * 0.62, 'plot', rr.uniform(-0.15, 0.15), True)
                elif rr.random() < 0.6:     # knocked flat in the grass
                    q = p + out * rr.uniform(1.0, 2.6)
                    with place((q.x, q.y, ground_z(q.x, q.y) + 0.12), rz=rr.uniform(0, 3)):
                        hull('plot', [(sx * 0.42, yy, zz) for sx in (-1, 1) for yy in (-1.4, 1.1) for zz in (-0.14, 0.14)] + [(0, 1.7, zz) for zz in (-0.14, 0.14)])
                continue
            picket(p.x, p.y, rz, H * rr.uniform(0.92, 1.08), 'plot' if rr.random() < 0.7 else 'plot2', rr.uniform(-0.05, 0.05), rr.random() < 0.12)
    # tunnels under the fence
    G = 'nory_d'
    for i, (x, y, a, r) in enumerate(((26.2, -45.4, math.pi, 1.5), (31.2, -45.2, 0.0, 1.3), (39.5, -52.3, -1.57, 1.6), (39.8, -46.8, 1.57, 1.2), (60.4, -45.5, 0.0, 1.5), (45.5, -22.0, 1.57, 1.3))):
        n = Vector((math.cos(a), math.sin(a), 1.1)).normalized()
        with_mound(x, y, r, a, 120 + i)
    # a basket left by the gate
    G = 'piknik'
    basket(24.4, -40.0, 1.3, 0.4, 5)
    carrot((23.9, -40.6, 2.6), (0.2, 0.3, -1), 2.6, 0.45, 354, 3)
    carrot((24.9, -39.6, 2.5), (-0.3, 0.1, -1), 2.6, 0.45, 355, 3)


def with_mound(x, y, r, a, seed):
    """A tunnel's mouth: a heap of dug earth with a door in it."""
    rr = random.Random(seed)
    z = ground_z(x, y)
    o = Vector((math.cos(a), math.sin(a), 0))
    s = Vector((-o.y, o.x, 0))
    c = Vector((x, y, z)) - o * r * 0.9
    hull('nora2', [c + o * q * r + s * w * r + Vector((0, 0, h * r)) for q, w, h in ((1.1, -1.5, -0.2), (1.1, 1.5, -0.2), (0.75, -0.9, 1.35), (0.75, 0.9, 1.3), (0.2, 0, 1.75), (-1.3, -1.2, -0.2), (-1.4, 1.1, -0.2), (-0.2, 1.9, -0.2), (-0.2, -1.9, -0.2))])
    burrow(Vector((x, y, z + r * 0.62)) + o * r * 0.05, o + Vector((0, 0, 0.5)), r * 0.72, seed, True)


def basket(x, y, r, rz, seed, tilt=0.0):
    z = ground_z(x, y)
    with place((x, y, z), rz=rz, rx=tilt):
        N = 10
        lv = ((0.0, 0.78), (0.45, 0.95), (0.9, 1.0), (1.3, 0.94))
        for i in range(3):
            for k in range(N):
                a0, a1 = math.tau * k / N, math.tau * (k + 1) / N
                q = [(lv[i + e][1] * r * math.cos(a), lv[i + e][1] * r * math.sin(a), lv[i + e][0] * r) for a, e in ((a0, 0), (a1, 0), (a1, 1), (a0, 1))]
                face('wiklina' if (i + k) % 2 else 'wiklina2', q, (math.cos(a0), math.sin(a0), 0))
        for k in range(N):
            a0, a1 = math.tau * k / N, math.tau * (k + 1) / N
            limb('wiklina2', (0.95 * r * math.cos(a0), 0.95 * r * math.sin(a0), 1.3 * r), (0.95 * r * math.cos(a1), 0.95 * r * math.sin(a1), 1.3 * r), 0.12 * r, 0.12 * r, 4)
        face('gleb', [(0.92 * r * math.cos(math.tau * k / N), 0.92 * r * math.sin(math.tau * k / N), 0.9 * r) for k in range(N)], (0, 0, 1))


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

def lobe(c, r, h, seed, n=9, tone=('kwiat3', 'kwiat', 'kwiat2')):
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


TONES = [('kwiat3', 'kwiat', 'kwiat2'), ('lisc', 'lisc', 'lisc_d'), ('lisc_j', 'lisc_j', 'lisc'), ('zloty', 'lisc_j', 'lisc')]


BLOOM = [('kwiat3', 'kwiat', 'kwiat2'), ('kwiat3', 'kwiat3', 'kwiat'), ('kwiat', 'kwiat', 'kwiat2'), ('kwiat3', 'kwiat', 'kwiat')]
LEAF = [('lisc_j', 'lisc', 'lisc_d'), ('lisc_j', 'lisc_j', 'lisc'), ('lisc', 'lisc', 'lisc_d')]


def cherry():
    """The old cherry on the crest: a leaning trunk, wide boughs, clouds of blossom."""
    global G
    rr = random.Random(33)
    x, y, z = HX + 0.5, HY + 1.5, CREST + 1.0
    G = 'wisnia'
    P = [(x, y, z - 1.4), (x + 0.6, y, z + 2.4), (x + 0.2, y - 0.4, z + 5.6), (x - 1.0, y - 0.4, z + 9.0)]
    tube(P, [3.6, 2.2, 1.9, 2.0], 4, 34, ('kora', 'kora2', 'kora'))
    for k in range(6):
        a = 0.4 + math.tau * k / 6
        limb('kora' if k % 2 else 'kora2', (x + math.cos(a), y + math.sin(a), z + 0.9), (x + math.cos(a) * 5.2, y + math.sin(a) * 5.2, z - 1.0), 0.8, 0.2, 5)
    T = Vector(P[-1])
    G = 'kwiaty_w'
    for k in range(7):
        a = 0.2 + math.tau * k / 7
        R = 11.2 if k % 2 else 9.4
        e = T + Vector((R * math.cos(a), R * 0.9 * math.sin(a), (1.8, 4.0)[k % 2] + rr.uniform(-0.5, 0.5)))
        G = 'wisnia'
        m = T + (e - T) * 0.5 + Vector((0, 0, 1.3))
        root([T - Vector((0, 0, 0.8)), m, e], 1.05, 0.4, 'kora2', 5)
        G = 'kwiaty_w'
        lobe(e + Vector((0, 0, 0.8)), rr.uniform(6.3, 7.2), 5.4, 500 + k, 9, BLOOM[k % 4])
    for k in range(4):
        a = 0.7 + math.tau * k / 4
        lobe(T + Vector((5.6 * math.cos(a), 5.4 * math.sin(a), 9.0 + 0.8 * (k % 2))), 6.4, 5.4, 520 + k, 8, BLOOM[(k + 1) % 4])
    lobe(T + Vector((-0.4, 0, 13.8)), 5.6, 4.8, 530, 8, BLOOM[1])
    G = 'platki'                            # fallen petals on the crest and along the path below
    for k in range(70):
        if k < 34:
            a, q = rr.uniform(0, math.tau), rr.uniform(2.5, 9)
            px, py, pz = HX + q * math.cos(a), HY + q * 0.85 * math.sin(a), CREST + 1.5 - 0.10 * q
        else:
            p = ledge(rr.uniform(250, 715), 0) + Vector((rr.uniform(-1.5, 1.5), rr.uniform(-1.2, 1.2), 0))
            px, py, pz = p.x, p.y, p.z + 0.1
        s, t = rr.uniform(0.22, 0.42), rr.uniform(0, 6)
        face(('kwiat', 'kwiat3', 'kwiat2')[k % 3], [(px + s * math.cos(t + i * 2.09), py + s * math.sin(t + i * 2.09), pz + 0.08) for i in range(3)], (0, 0, 1))


def birch(x, y, h, seed, lean=(0.8, 0.0)):
    global G
    rr = random.Random(seed)
    z = ground_z(x, y)
    G = 'brzozy'
    P = [Vector((x, y, z - 0.8)), Vector((x + lean[0] * 0.3, y + lean[1] * 0.3, z + h * 0.3)), Vector((x + lean[0], y + lean[1], z + h * 0.62)), Vector((x + lean[0] * 1.6, y + lean[1] * 1.6, z + h * 0.9))]
    R = [0.95, 0.68, 0.5, 0.2]
    for i in range(3):
        limb('brzoza', P[i], P[i + 1], R[i], R[i + 1], 6)
    limb('brzoza2', (x, y, z - 0.6), (x + lean[0] * 0.03, y, z + 0.8), 1.15, 0.92, 6)
    for k in range(6):                      # dark dashes of the bark
        t = rr.uniform(0.08, 0.58)
        i = 0 if t < 0.3 else 1
        f = t / 0.3 if i == 0 else (t - 0.3) / 0.32
        c, r = P[i].lerp(P[i + 1], f), R[i] + (R[i + 1] - R[i]) * f
        a = rr.uniform(-3.4, 0.3)
        c = c + Vector((math.cos(a), math.sin(a), 0)) * r * 0.93
        box('brzoza2', c, (0.12, r * rr.uniform(0.7, 1.1), 0.2), (0, 0, a))
    G = 'liscie_b'
    for k in range(4):
        a = seed + k * 2.2
        q = (2.0, 1.7, 1.3, 0.0)[k]
        c = P[2].lerp(P[3], (0.0, 0.35, 0.75, 1.15)[k]) + Vector((q * math.cos(a), q * math.sin(a), 0))
        s = h * (0.165, 0.16, 0.14, 0.11)[k]
        lobe(c, s, s * 1.15, seed * 9 + k, 7, LEAF[(seed + k) % 3])


def birches():
    for i, (x, y, h, l) in enumerate(((-61, -9, 21, (-1.2, 0.4)), (-57, 10, 24, (0.6, 1.0)), (-49, 53, 22, (1.0, 0.5)), (-57.5, 45, 19, (-1, 0)), (55, 44, 23, (1.2, 0.4)), (49.5, 48, 20, (-0.8, 0.8)),
                                       (-41, -57.5, 18, (-0.7, -0.5)))):
        birch(x, y, h, 61 + i, l)


# ---------------------------------------------------------------- the spring, the brook, the stepping stones
def ribbon(Q, w, m, out=(0, -0.2, 1)):
    A, B = [], []
    for i, p in enumerate(Q):
        a, b_ = Vector(Q[max(0, i - 1)]), Vector(Q[min(len(Q) - 1, i + 1)])
        d = b_ - a
        s = Vector((-d.y, d.x, 0)).normalized() * w[i]
        A.append(Vector(p) + s)
        B.append(Vector(p) - s)
    for i in range(len(Q) - 1):
        face(m, (A[i], B[i], B[i + 1], A[i + 1]), out)


def water():
    global G
    rr = random.Random(14)
    G = 'potok'
    P = BROOK
    Q, W = [], []
    for i in range(len(P) - 1):
        for t in (0, 0.5):
            Q.append([P[i][k] + (P[i + 1][k] - P[i][k]) * t for k in range(3)])
            W.append(4.3 + 0.3 * math.sin(i * 2.1 + t * 3))
    Q.append(list(P[-1]))
    W.append(4.2)
    k = edge_k(*Q[-1][:2])
    Q[-1][0], Q[-1][1] = Q[-1][0] / k, CY + (Q[-1][1] - CY) / k
    ribbon(Q[1:], W[1:], 'woda')
    face('woda', [(-40.5 + 5.3 * math.cos(t), 9 + 5.0 * math.sin(t), 0.14) for t in [math.tau * k / 12 for k in range(12)]], (0, 0, 1))
    # the spring leaps out of the bank between pale stones
    fp = 267
    p0, n = bank_frame(0, fp, 0.62)
    s = Vector((-n.y, n.x, 0)).normalized()
    o = Vector((n.x, n.y, 0)).normalized()
    pth = [p0 - o * 1.5 + Vector((0, 0, 0.2)), p0 + o * 0.9 + Vector((0, 0, 0.1)), p0 + o * 2.0 + Vector((0, 0, -1.2))]
    foot = bank(0, fp, 0) + o * 1.6
    pth += [pth[-1].lerp(foot, 0.5) + Vector((0, 0, -0.6)) + o * 0.5, Vector((foot.x, foot.y, 0.1))]
    ribbon(pth, [1.3, 1.4, 1.6, 1.9, 2.5], 'woda', o + Vector((0, 0, 0.4)))
    for k in (-1, 0, 1):
        q = [a + s * k * 0.75 + o * 0.12 for a in pth[1:]]
        ribbon(q, [0.08, 0.28, 0.3, 0.55], 'piana', o + Vector((0, 0, 0.4)))
    for k in range(4):
        rock('piana', foot + s * (k - 1.5) * 1.2 + o * 0.7, (0.8, 0.7, 0.45), 70 + k, 8)
    for k, (a, b_, r) in enumerate(((-2.9, 0.4, 1.9), (2.9, 0.4, 2.0), (0.2, -0.6, 1.9), (-3.4, -3.6, 1.9), (3.5, -3.8, 1.7), (-4.2, -7.4, 1.8), (4.4, -7.6, 2.0))):
        q = p0 + s * a + Vector((0, 0, b_)) + o * (-0.4 if b_ > -1 else 1.2 if b_ > -5 else 2.6)
        if k == 2:
            q = p0 + o * -0.9 + Vector((0, 0, 1.9))
        rock(('skala', 'skala3', 'skala2')[k % 3], q, (r * 1.15, r * 1.15, r), 30 + k, 15)
    # stepping stones to the picnic meadow
    G = 'kamienie'
    for k, (x, y, r) in enumerate(((-26.6, -21.2, 1.5), (-29.6, -20.6, 1.6), (-32.8, -21.2, 1.6), (-36.0, -20.8, 1.5))):
        cyl(('skala', 'skala3')[k % 2], (x, y, -1.9), r * 1.1, 2.25, 9, r, (0, 0, k))
    k = 0
    for i in range(1, len(Q) - 1):          # pebbles and small stones on the banks
        for sd in (-1, 1):
            if rr.random() < 0.48 or abs(Q[i][1] + 21) < 3:
                continue
            d = Vector((Q[i + 1][0] - Q[i][0], Q[i + 1][1] - Q[i][1], 0)).normalized()
            q = Vector(Q[i]) + Vector((-d.y, d.x, 0)) * sd * (W[i] + rr.uniform(0.1, 0.9))
            r = rr.uniform(0.6, 1.25)
            k += 1
            rock(('skala', 'skala2', 'skala3')[k % 3], (q.x, q.y, ground_z(q.x, q.y) + r * 0.2), (r * 1.2, r, r * 0.75), 700 + k, 10)
    for i, (x, y, r) in enumerate(((22.5, -9.0, 2.6), (26.0, -11.0, 1.5), (-19, -7.5, 2.2), (-49, -9, 2.4), (-59, -30.5, 2.8), (62, 2, 2.2), (44, 12, 2.7), (47.5, 9.5, 1.5), (-12, -61, 2.0), (12.5, -60.5, 1.6),
                                    (30, 58, 2.6), (-37, 58, 2.2), (62.5, 27, 1.9), (-61, 28, 2.4), (24, -58, 2.1), (-20.5, -10.5, 1.2))):
        blob(('skala', 'skala3', 'skala2')[i % 3], (x, y, ground_z(x, y) + r * 0.35), (r * 1.08, r, r * 0.86), 640 + i, 24, (0.15, 0.1, i))
        if i % 3 == 0:
            blob('trawa2', (x - 0.15, y + 0.2, ground_z(x, y) + r * 0.70), (r * 0.82, r * 0.76, r * 0.58), 660 + i, 16)


# ---------------------------------------------------------------- the forgotten picnic, the wolves' patch
def picnic():
    global G
    rr = random.Random(55)
    G = 'piknik'
    with place((PICNIC[0], PICNIC[1], ground_z(*PICNIC) + 0.12), rz=0.35):
        nx, ny, s = 7, 6, 1.45
        V = {}
        for i in range(nx + 1):
            for j in range(ny + 1):
                x, y = (i - nx / 2) * s, (j - ny / 2) * s
                z = 0.10 + 0.12 * math.sin(i * 1.7 + j * 0.8) + 0.09 * math.sin(j * 2.1)
                if i + j < 3:                # a corner tugged over by a rabbit
                    f = 3 - (i + j)
                    x, y, z = x + 1.0 * f, y + 0.8 * f, z + 0.42 * f * (1 if f < 3 else 0.7)
                V[i, j] = (x + rr.uniform(-0.12, 0.12), y + rr.uniform(-0.12, 0.12), z)
        for i in range(nx):
            for j in range(ny):
                face('koc_n' if (i + j) % 2 else 'koc_k', (V[i, j], V[i + 1, j], V[i + 1, j + 1], V[i, j + 1]), (0, 0, 1))
        for q, m in (((1.6, 1.4), 'chleb'), ((-0.6, 2.2), 'chleb')):
            blob(m, (*q, 0.62), (1.15, 0.6, 0.5), 5, 14, (0, 0, q[0]))
        cyl('gliniany', (-2.6, 0.7, 0.75), 0.65, 1.6, 7, 0.4, (1.5, 0, 0.8))
        cyl('gliniany', (-0.2, -1.6, 0.25), 0.9, 0.16, 8, 1.1)
        for k in range(3):
            blob('jaskier', (-0.2 + 0.45 * math.cos(k * 2.1), -1.6 + 0.45 * math.sin(k * 2.1), 0.66), (0.4, 0.4, 0.38), k, 9)
    basket(PICNIC[0] + 3.0, PICNIC[1] - 1.6, 1.7, 0.2, 6)
    carrot((PICNIC[0] + 3.4, PICNIC[1] - 1.4, 3.1), (-0.25, 0.1, -1), 2.8, 0.5, 361, 4)
    blob('chleb', (PICNIC[0] + 2.6, PICNIC[1] - 2.0, 2.2), (0.55, 1.2, 0.5), 9, 12, (0.7, 0, 0.6))


def wolves():
    """One quiet hint: grass pressed flat in three hollows, wolf tracks leaving, a tuft of grey fur."""
    global G
    rr = random.Random(66)
    G = 'slady'
    X, Y, _ = TRAMP
    for k in range(3):
        a = 0.6 + k * 2.1
        cx, cy = X + 4.0 * math.cos(a), Y + 4.0 * math.sin(a)
        z = ground_z(cx, cy)
        for i in range(11):                 # blades swept round each sleeping place
            t = math.tau * i / 11
            p = Vector((cx + 2.5 * math.cos(t), cy + 2.1 * math.sin(t), z + 0.22))
            d = Vector((-math.sin(t), math.cos(t), rr.uniform(-0.02, 0.16)))
            leafy(p - d * 0.8, d, rr.uniform(2.0, 2.8), 0.34, ('siano', 'siano2', 'trawa3')[(i + k) % 3])
        face('siano2', [(cx + 2.2 * math.cos(t), cy + 1.8 * math.sin(t), z + 0.24) for t in [math.tau * i / 8 for i in range(8)]], (0, 0, 1))
    for k in range(7):                      # tracks towards the birches
        x, y = X + 5 + k * 0.7 + (k % 2) * 1.2, Y + 7 + k * 2.6
        z, a = ground_z(x, y) + 0.14, 1.3
        with place((x, y, z), rz=a - 1.57):
            face('ziemia', [(-0.42, -0.4, 0), (0.42, -0.4, 0), (0.3, 0.15, 0), (0, 0.32, 0), (-0.3, 0.15, 0)], (0, 0, 1))
            for tx, ty in ((-0.55, 0.45), (-0.2, 0.8), (0.2, 0.8), (0.55, 0.45)):
                face('ziemia', [(tx - 0.14, ty - 0.2, 0), (tx + 0.14, ty - 0.2, 0), (tx + 0.1, ty + 0.2, 0), (tx, ty + 0.36, 0), (tx - 0.1, ty + 0.2, 0)], (0, 0, 1))


# ---------------------------------------------------------------- clover, flowers
def clover(x, y, seed, n=5, big=1.0):
    rr = random.Random(seed)
    for k in range(n):
        a, q = math.tau * k / n + rr.uniform(-0.4, 0.4), rr.uniform(0.5, 1.9) * big
        px, py = x + q * math.cos(a), y + q * math.sin(a)
        z, h = ground_z(px, py), rr.uniform(0.8, 1.5) * big
        face('lodyga', [(px - 0.09, py, z - 0.1), (px + 0.09, py, z - 0.1), (px, py, z + h)], (0, -1, 0.2))
        if k % 5 == 3:                       # a flower head
            blob('kon_k' if seed % 3 else 'kon_k2', (px, py, z + h + 0.35 * big), (0.42 * big, 0.42 * big, 0.46 * big), seed + k, 9)
            continue
        m = 'kon' if (k + seed) % 2 else 'kon2'
        lv = 4 if (seed * 7 + k) % 23 == 0 else 3
        for i in range(lv):                  # three heart-shaped leaflets
            t = math.tau * i / lv + a
            c, s = math.cos(t), math.sin(t)

            def q3(r, w, zz):
                return (px + (c * r - s * w) * big, py + (s * r + c * w) * big, z + h + zz * big)
            face(m, [q3(0, 0, 0), q3(0.55, -0.45, 0.2), q3(0.92, -0.26, 0.12), q3(0.8, 0, 0.06), q3(0.92, 0.26, 0.12), q3(0.55, 0.45, 0.2)], (0, 0, 1))


def flowers(x, y, seed, kind, n=6, spread=2.4):
    """A tuft of meadow flowers: 'rum' daisies, 'jas' buttercups, 'cha' cornflowers."""
    rr = random.Random(seed)
    for k in range(n):
        a, q = rr.uniform(0, math.tau), rr.uniform(0.2, spread)
        px, py = x + q * math.cos(a), y + q * math.sin(a)
        z, h = ground_z(px, py), rr.uniform(0.8, 1.7)
        dx, dy = rr.uniform(-0.25, 0.25), rr.uniform(-0.35, 0.05)
        face('lodyga', [(px - 0.09, py, z - 0.1), (px + 0.09, py, z - 0.1), (px + dx, py + dy, z + h)], (0, -1, 0.2))
        c = Vector((px + dx, py + dy, z + h))
        if kind == 'rum':
            r = rr.uniform(0.42, 0.6)
            t0 = rr.uniform(0, 1)
            face('platek', [c + Vector((r * (1 if i % 2 else 0.62) * math.cos(t0 + math.tau * i / 12), r * (1 if i % 2 else 0.62) * math.sin(t0 + math.tau * i / 12), 0.10 + 0.25 * r * math.sin(t0 + math.tau * i / 12))) for i in range(12)], (0, -0.3, 1))
            hull('srodek', [c + Vector((0.2 * math.cos(math.tau * i / 5), 0.2 * math.sin(math.tau * i / 5), 0.1)) for i in range(5)] + [c + Vector((0, 0, 0.3))])
        else:
            m = 'jaskier' if kind == 'jas' else 'chaber'
            r = 0.36 if kind == 'jas' else 0.42
            cyl(m, c, 0.12, 0.38, 6, r)


def small():
    global G
    rr = random.Random(77)

    def ok(x, y, pad=1.5):
        return edge_k(x, y) < 0.95 and not way_free(x, y, pad) and hill_k(x, y) > 1.06 and not in_garden(x, y, 3.2) and path_d(x, y, BROOK)[0] > 5.2 and \
            math.hypot(x - TRAMP[0], y - TRAMP[1]) > 10 and math.hypot(x - PICNIC[0], y - PICNIC[1]) > 7.5
    G = 'koniczyna'                          # clover in a few thick patches
    k = 0
    for cx, cy, R, n in ((-20, -44, 7, 7), (17, -55, 6, 5), (-19, 0, 5, 4), (-60, 18, 6, 5), (34, -9, 6, 6), (62, -14, 4, 3), (-45, -52, 6, 5), (20, 60, 5, 3)):
        for _ in range(n):
            a, q = rr.uniform(0, math.tau), R * math.sqrt(rr.random())
            x, y = cx + q * math.cos(a), cy + q * math.sin(a)
            k += 1
            if ok(x, y):
                clover(x, y, 900 + k, 5, rr.uniform(0.85, 1.35))
    k = 0
    for cx, cy, R, n, kind in ((-12, -52, 6, 5, 'rum'), (11, -50, 5, 4, 'jas'), (22, -18, 5, 5, 'rum'), (-22, -31, 4, 4, 'cha'), (-60, -18, 5, 4, 'jas'), (-47, -31, 4, 3, 'rum'), (38, 3, 5, 4, 'cha'),
                               (-47, 25, 6, 4, 'rum'), (14, -62, 6, 4, 'cha'), (62, -30, 3, 3, 'jas'), (50, 22, 5, 4, 'rum'), (-24, -64, 5, 3, 'cha'), (-20, 62, 6, 3, 'jas'), (35, 58, 5, 3, 'jas'), (-15, -13, 5, 3, 'jas')):
        for _ in range(n):
            a, q = rr.uniform(0, math.tau), R * math.sqrt(rr.random())
            x, y = cx + q * math.cos(a), cy + q * math.sin(a)
            k += 1
            if ok(x, y):
                G = 'kwiaty_l' if x < 0 else 'kwiaty_p'
                flowers(x, y, 1200 + k, kind, 5)
    G = 'kepki'                              # tufts of long grass by the hill's foot, the stones and the fence
    for k in range(64):
        if k < 34:
            p = bank(0, rr.choice((rr.uniform(20, 315), rr.uniform(160, 315))), 0)
            a = math.atan2(p.y - HY, p.x - HX)
            x, y = p.x + 0.8 * math.cos(a), p.y + 0.8 * math.sin(a)
        else:
            a = rr.uniform(0, math.tau)
            q = edge_r(a) * rr.uniform(0.6, 0.93)
            x, y = q * math.cos(a), CY + q * math.sin(a)
        if way_free(x, y, 1.5) or in_garden(x, y, 1) or path_d(x, y, BROOK)[0] < 4.5 or hill_k(x, y) < 0.98:
            continue
        z = ground_z(x, y)
        for i in range(4):
            t = rr.uniform(0, math.tau)
            d = Vector((math.cos(t) * 0.45, math.sin(t) * 0.45, 1))
            s = Vector((-math.sin(t), math.cos(t), 0)) * 0.24
            b_, L = Vector((x + 0.3 * math.cos(t), y + 0.3 * math.sin(t), z - 0.2)), rr.uniform(1.5, 2.6)
            hull(('trawa_j', 'trawa2', 'trawa3')[(k + i) % 3], [b_ + s, b_ - s, b_ + d * 0.15 + s * 0.2, b_ + d * L])


# ---------------------------------------------------------------- render-only context
# the game's terrain round the suggested placement, studs over the model's floor: rows y -300..300, columns x -300..300, step 12
TERRAIN = """
18 19 18 18 15 10 5 3 3 2 1 0 -1 -1 -1 -1 -1 -1 -1 1 2 2 1 1 2 1 1 1 0 0 1 0 0 0 0 -1 -1 -1 -0 -0 -0 -0 -2 -2 -2 -2 -2 -1 -1 -1 -1
16 18 18 18 15 11 6 3 3 2 1 0 -0 -1 -1 -0 0 1 0 1 2 2 3 5 5 4 1 0 -0 -1 -0 -0 0 0 0 -0 -0 -0 0 1 1 1 -1 -2 -2 -2 -1 -1 -1 -0 -0
13 17 20 17 14 10 7 3 1 3 1 0 -0 -0 -0 1 1 1 1 2 2 4 7 7 7 6 3 0 0 0 -0 -0 0 0 -0 -0 0 1 1 2 2 1 0 -1 -1 -1 -1 -1 -0 1 1
12 15 18 17 15 11 8 5 3 2 0 -1 -1 -0 0 0 1 1 2 3 4 6 7 7 7 7 3 -0 -0 -0 0 1 -0 -1 -0 1 1 2 2 3 3 2 1 0 -0 0 -0 -0 0 1 1
10 14 14 16 15 11 8 6 4 1 0 -1 -1 -1 -0 -0 1 2 2 3 4 6 7 7 7 6 1 -1 -0 -0 1 1 -0 -0 0 1 1 2 3 3 3 2 2 1 0 1 1 -0 0 1 2
8 11 13 13 12 11 8 5 4 2 2 1 -1 -0 0 0 0 2 2 3 4 4 7 7 7 4 0 -1 -0 0 1 1 0 1 0 1 2 2 3 3 3 3 2 1 -0 0 1 -0 0 1 1
5 8 11 12 11 10 8 7 6 5 3 1 -0 -0 0 1 1 1 2 2 3 4 4 3 2 1 1 0 0 -0 0 0 0 1 0 1 1 2 2 2 3 3 2 2 1 0 0 0 0 1 1
4 6 10 11 10 8 9 9 8 8 5 2 0 -0 0 1 2 2 2 1 2 3 2 2 2 1 1 1 1 0 0 -0 -0 0 -0 -0 0 1 1 2 3 3 3 3 2 1 1 1 1 1 1
6 7 8 9 9 8 8 8 8 8 6 3 0 -0 0 2 2 2 1 1 2 1 1 2 2 2 2 2 2 1 1 0 -0 -0 -0 -0 0 1 1 2 3 3 3 3 2 1 1 1 1 1 0
8 9 9 8 8 7 7 7 7 9 6 4 2 1 2 2 2 2 2 1 1 1 1 1 1 2 2 2 2 1 0 -0 -0 -0 -0 -0 -0 0 1 2 2 3 3 2 2 1 1 1 1 2 3
8 9 10 8 8 8 7 7 7 7 5 4 3 2 2 2 2 2 2 1 1 1 1 1 1 2 2 2 2 1 0 -0 -0 -0 -0 -0 -0 0 1 2 2 3 3 2 2 1 1 1 1 2 4
7 7 8 8 8 8 7 7 7 7 5 4 3 2 2 2 2 1 1 1 1 1 1 1 2 2 3 2 2 1 0 -0 -0 -0 -0 -1 -0 0 2 2 2 2 3 3 4 3 1 1 1 0 4
7 7 8 8 8 8 7 7 7 9 6 4 2 1 1 1 1 1 1 1 1 1 1 2 2 2 2 2 2 2 0 -0 -0 0 -0 -0 -0 -0 1 1 1 2 3 3 3 4 3 1 0 -1 -1
7 7 8 9 8 7 7 6 7 8 6 3 1 1 1 1 1 1 0 1 1 2 1 1 2 2 1 2 2 1 1 0 1 1 1 0 0 -0 0 1 1 2 2 2 3 3 3 1 -0 -1 -0
7 7 9 7 8 8 8 6 6 6 4 2 1 0 -0 0 0 0 0 1 2 1 1 1 2 2 2 2 1 1 1 1 1 1 1 1 1 1 0 1 1 2 1 2 3 3 2 1 -0 -0 -0
7 7 7 6 6 7 6 5 6 4 3 3 1 -0 -0 -0 -0 0 2 2 1 -0 1 1 1 1 1 2 2 1 1 1 1 2 2 2 1 0 0 1 1 1 1 2 4 4 3 0 -1 -1 -0
7 7 7 6 7 7 6 6 6 5 3 2 1 0 -0 -0 -0 -0 1 2 1 0 0 0 1 1 1 1 1 1 1 1 2 2 2 2 1 0 0 1 1 1 1 2 4 4 3 0 -1 -1 -0
6 6 8 8 8 9 9 9 8 6 3 1 1 0 -0 0 0 -1 0 0 0 0 1 1 1 1 1 1 1 1 1 2 2 2 2 2 1 1 0 0 1 1 2 2 3 3 2 1 1 -0 -1
5 5 6 9 9 9 11 12 11 7 3 1 0 -0 -0 0 0 1 0 0 0 1 1 1 2 1 1 1 2 2 2 2 2 1 1 2 1 0 -0 -0 -0 1 1 1 1 1 1 1 1 0 -0
4 3 3 7 7 8 10 12 12 8 4 1 1 0 1 1 1 1 0 0 0 0 0 1 2 2 2 2 2 2 2 2 2 1 2 3 2 1 0 -0 -0 1 1 1 1 0 1 2 2 1 1
4 4 3 4 5 5 6 9 10 9 5 2 1 1 1 1 1 1 0 0 -0 -1 0 1 2 2 2 2 2 1 2 2 1 2 2 2 2 1 0 -0 -0 1 1 1 1 0 0 1 2 2 1
5 5 7 4 3 3 2 4 7 9 6 3 2 2 2 1 1 1 -0 -1 -1 -1 -1 -0 1 1 1 0 1 2 2 2 2 3 3 2 1 1 -0 -0 1 1 1 1 1 0 0 0 1 2 2
6 8 8 6 6 4 3 3 6 7 5 3 2 1 2 1 1 0 -0 -1 -1 -2 -1 -0 1 1 1 0 1 2 2 2 2 3 2 2 2 1 -0 -0 0 1 1 0 1 1 -0 0 1 2 3
8 10 9 8 7 7 6 6 6 6 4 3 1 1 1 1 1 1 0 -0 -1 -1 -1 -1 -0 0 1 1 1 2 2 2 1 2 2 2 2 1 1 1 1 1 0 -0 1 1 -0 0 1 2 2
8 11 12 9 8 8 8 7 6 5 4 2 1 0 0 0 0 0 1 2 1 0 -1 -1 -2 -1 -0 -0 1 1 1 1 1 1 1 2 2 2 1 1 2 2 0 -0 0 1 1 0 2 2 3
9 12 13 11 10 8 8 8 7 6 5 3 1 -0 -0 -0 -0 0 1 2 2 1 0 -1 -2 -1 -0 -0 0 1 1 1 1 1 1 2 2 2 1 2 2 2 1 0 1 1 1 1 1 2 2
9 11 13 14 12 9 7 7 7 7 5 3 0 -1 -0 -0 -0 0 1 2 3 2 1 -0 -1 -1 0 0 0 -0 1 1 0 0 0 2 2 2 1 2 2 2 1 1 1 1 1 1 1 2 2
8 10 11 12 14 12 8 6 7 8 7 3 -0 -1 -1 -1 0 0 1 2 3 3 2 1 0 -0 -0 0 0 -1 -0 -0 -0 -0 -0 0 1 2 1 2 2 2 2 1 1 0 0 1 2 2 2
7 8 9 11 12 10 7 6 7 8 6 3 0 -1 -1 -1 -0 -0 0 1 2 2 1 0 -1 -1 -0 -0 -0 -1 -0 -0 -0 -1 -1 0 1 1 2 2 2 2 2 1 1 1 1 1 2 3 2
5 6 8 9 10 8 6 5 6 7 5 3 1 -0 -1 -1 -1 -1 -1 -1 -0 -0 -1 -1 -2 -2 -0 -0 -0 -1 -0 -1 -1 -1 -1 -1 -0 1 2 3 2 2 1 1 2 2 2 2 2 3 3
4 5 6 8 9 9 6 4 5 7 4 2 1 0 -1 -1 -2 -2 -1 -2 -2 -2 -3 -2 -3 -2 -1 -1 -0 -1 0 -0 -1 -1 -1 -0 -1 -0 1 3 3 2 2 2 2 3 3 1 1 2 2
2 3 5 6 7 9 6 3 2 4 3 1 -0 -1 -1 -1 -2 -2 -2 -3 -3 -3 -3 -3 -2 -2 -2 -1 -1 -1 -1 -1 -1 -1 -1 -1 -1 -0 1 1 1 1 2 3 3 3 3 2 0 0 1
0 2 3 5 6 7 8 5 2 2 1 0 -1 -2 -1 -1 -2 -2 -2 -3 -3 -3 -3 -3 -2 -2 -1 -1 -1 -1 -1 -2 -1 -2 -2 -2 -1 -0 0 0 1 2 3 3 2 2 2 2 0 -1 -0
-1 0 2 3 4 6 7 6 3 2 1 -0 -2 -2 -1 -1 -2 -2 -2 -2 -3 -2 -3 -3 -3 -2 -1 -2 -1 -1 -1 -1 -1 -1 -2 -1 -2 -2 -0 1 1 2 3 3 2 2 2 2 1 -0 -1
-3 -1 0 2 3 4 6 6 2 1 0 -0 -1 -1 -1 -1 -1 -2 -2 -2 -3 -3 -3 -3 -3 -2 -1 -1 -1 -1 -1 -2 -1 -1 -1 -1 -1 -1 -0 1 2 2 3 3 2 3 3 1 1 -0 -0
-4 -3 -1 0 1 3 4 5 2 -0 -0 -0 -1 -1 -1 -1 -2 -2 -2 -3 -3 -3 -3 -2 -2 -2 -1 -1 -1 -2 -2 -1 -1 -1 -1 -1 -0 0 0 1 2 3 3 3 3 3 3 2 2 1 2
-6 -4 -3 -1 0 2 3 4 3 3 1 -0 -0 -1 -1 -1 -2 -2 -3 -3 -2 -2 -3 -3 -1 -2 -2 -1 -1 -1 -2 -1 -0 -0 -0 -0 0 0 1 1 1 3 3 3 2 2 3 3 3 3 3
-8 -6 -4 -3 -1 0 2 3 4 5 3 1 0 -1 -1 -1 -1 -2 -2 -2 -1 -2 -2 -2 -1 -1 -1 -1 -1 -1 -1 -1 0 0 1 1 1 0 1 1 2 3 3 4 3 3 4 4 4 4 4
-5 -8 -6 -4 -3 -1 0 2 4 5 5 3 1 -1 -1 -1 -2 -1 -1 -0 -0 -1 -0 -0 -0 -1 -1 -1 -1 -1 0 1 1 1 1 1 0 -0 0 2 2 2 3 4 3 3 4 4 4 4 4
-3 -5 -8 -5 -4 -3 -1 -0 2 4 5 3 1 -0 -1 -2 -2 -2 -1 -1 1 1 0 0 0 -0 -1 -1 -1 0 1 1 2 2 2 2 1 1 1 2 3 2 3 4 3 3 4 4 4 4 4
-2 -4 -5 -8 -5 -4 -3 -3 -1 3 3 0 -0 0 -0 -1 -1 -2 -1 -0 1 0 1 1 1 1 -1 -0 -0 1 1 2 3 3 3 3 2 2 1 2 2 2 4 4 3 4 4 4 4 5 5
-2 -2 -4 -6 -8 -5 -3 -4 -3 -1 -1 -3 -3 -1 -0 -0 -1 -2 -2 -0 1 -0 0 0 0 0 -0 0 1 1 3 3 2 2 3 4 3 3 2 2 2 3 4 4 4 4 4 4 4 4 4
-1 -2 -3 -4 -7 -7 -4 -5 -4 -3 -4 -6 -6 -4 -1 -2 -1 -1 -3 -3 -2 -2 -2 -0 1 -0 -1 -1 0 2 3 3 2 2 2 3 3 3 3 2 2 4 4 4 4 4 4 3 3 3 4
-0 -1 -2 -3 -5 -8 -5 -5 -5 -5 -5 -7 -8 -6 -6 -6 -6 -5 -6 -6 -5 -4 -3 -1 -0 0 -0 -0 0 1 2 3 2 2 2 2 2 3 2 2 3 4 3 3 3 4 4 3 3 3 4
1 0 -2 -4 -4 -7 -9 -7 -6 -6 -7 -8 -8 -7 -7 -8 -7 -7 -7 -7 -6 -5 -4 -2 -1 -0 -0 -0 0 1 2 2 3 3 3 2 2 2 2 2 2 3 3 3 3 4 4 3 4 3 2
1 0 -3 -5 -7 -8 -11 -10 -8 -8 -8 -9 -9 -8 -8 -8 -8 -7 -7 -9 -8 -6 -5 -4 -2 -1 -1 -1 -0 1 1 2 3 3 4 3 2 2 3 2 2 3 3 3 3 3 3 3 3 3 2
1 0 -3 -8 -10 -11 -11 -11 -11 -10 -8 -9 -10 -10 -10 -10 -8 -8 -8 -9 -9 -7 -6 -5 -3 -1 -0 0 -0 1 1 2 3 3 3 2 2 2 2 2 1 2 2 3 2 2 3 3 3 2 1
1 -1 -6 -10 -11 -13 -13 -13 -12 -11 -11 -11 -12 -12 -12 -11 -10 -10 -9 -9 -9 -9 -9 -7 -4 -2 -0 0 0 1 2 2 3 3 2 2 2 2 2 2 1 1 1 1 0 1 1 2 3 2 1
1 -2 -8 -11 -13 -14 -15 -15 -14 -12 -13 -13 -14 -15 -14 -13 -11 -11 -10 -9 -9 -9 -9 -8 -5 -4 -2 -2 -3 -3 -0 2 3 4 3 2 2 3 3 3 2 2 0 -0 -1 -0 0 1 2 2 1
1 -4 -10 -11 -13 -16 -16 -16 -15 -13 -14 -15 -16 -16 -16 -15 -13 -12 -11 -9 -8 -9 -8 -7 -7 -6 -5 -6 -7 -7 -5 2 3 4 3 3 3 3 3 2 2 2 0 -1 -1 -1 -0 1 1 1 1
2 -3 -10 -12 -14 -15 -16 -16 -15 -15 -15 -16 -16 -16 -16 -16 -15 -14 -12 -10 -8 -9 -8 -8 -10 -10 -8 -8 -8 -8 -6 1 4 4 4 4 4 3 2 1 1 1 1 -0 -0 -1 -1 -0 -0 1 1
"""
TG = [[float(v) for v in row.split()] for row in TERRAIN.strip().split('\n')]


def ctx_z(x, y):
    i, j = max(0.0, min(49.999, (x + 300) / 12)), max(0.0, min(49.999, (y + 300) / 12))
    a, b_ = int(i), int(j)
    u, v = i - a, j - b_
    return ((TG[b_][a] * (1 - u) + TG[b_][a + 1] * u) * (1 - v) + (TG[b_ + 1][a] * (1 - u) + TG[b_ + 1][a + 1] * u) * v)


def rabbit(x, y, rz, s=1.0, z=None, up=False, m='c_kr'):
    """Render only: a wild field rabbit facing local -Y, sitting (up) or crouching."""
    with place((x, y, ground_z(x, y) if z is None else z), rz=rz):
        with scaled(s):
            hy, hz = (-0.75, 2.35) if up else (-1.35, 1.75)
            blob(m, (0, 0.35, 0.95), (0.85, 1.15, 0.95), 3, 22)
            blob(m, (0, -0.5, 1.35 if up else 1.1), (0.62, 0.75, 1.0 if up else 0.7), 4, 18, (0.3, 0, 0))
            blob(m, (0, hy, hz), (0.55, 0.68, 0.55), 5, 20)
            blob('c_kr3', (0, hy - 0.42, hz - 0.18), (0.34, 0.34, 0.26), 6, 12)
            blob('c_nos', (0, hy - 0.74, hz - 0.06), (0.09, 0.08, 0.07), 6, 7)
            blob('c_kr3', (0, 1.5, 0.95), (0.42, 0.4, 0.42), 7, 14)
            blob('c_kr3', (0, -0.72, 0.9), (0.42, 0.45, 0.5), 8, 12)
            for sx in (-1, 1):
                limb(m, (sx * 0.22, hy + 0.1, hz + 0.35), (sx * 0.3, hy + 0.3, hz + 1.15), 0.17, 0.24, 6)
                limb(m, (sx * 0.3, hy + 0.3, hz + 1.15), (sx * 0.34, hy + 0.5, hz + 1.9), 0.24, 0.05, 6)
                blob('c_oko', (sx * 0.46, hy - 0.2, hz + 0.12), (0.1, 0.13, 0.14), 9, 8)
                blob(m, (sx * 0.7, 0.45, 0.55), (0.38, 0.75, 0.6), 10, 14)
                blob('c_kr2', (sx * 0.62, -0.25, 0.16), (0.24, 0.6, 0.18), 11, 10)
                blob('c_kr2', (sx * 0.3, -1.0, 0.18), (0.18, 0.36, 0.2), 12, 9)


def wolf(x, y, rz, s=1.0):
    with place((x, y, ground_z(x, y)), rz=rz):
        with scaled(s):
            hull('c_wilk', [(sx * w, yy, zz) for sx in (-1, 1) for w, yy, zz in ((0.6, -1.4, 1.7), (0.5, 1.8, 1.8), (0.55, -1.2, 3.0), (0.45, 1.8, 2.8))])
            hull('c_wilk2', [(sx * w, yy, zz) for sx in (-1, 1) for w, yy, zz in ((0.5, -1.3, 2.2), (0.45, -1.2, 3.2), (0.4, -2.3, 2.7), (0.4, -2.2, 3.5))])
            hull('c_wilk', [(sx * w, yy, zz) for sx in (-1, 1) for w, yy, zz in ((0.45, -2.1, 2.7), (0.42, -2.1, 3.5), (0.2, -3.5, 2.7), (0.17, -3.4, 3.0))])
            limb('c_wilk2', (0, 1.8, 2.6), (0, 3.3, 1.7), 0.3, 0.1, 5)
            for sx in (-1, 1):
                hull('c_wilk2', [(sx * 0.12, -2.2, 3.4), (sx * 0.42, -2.2, 3.4), (sx * 0.28, -2.0, 3.3), (sx * 0.3, -2.15, 4.05)])
                for yy in (-1.1, 1.5):
                    limb('c_wilk2', (sx * 0.42, yy, 2.0), (sx * 0.42, yy, 0), 0.27, 0.16, 5)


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
                    z += (min(g, 2) - 0.03 - z) * (1 - smooth((k - 1.0) / 0.3))
                    if k < 0.90:
                        z -= 2.5
                q.append((px, py, z))
            road = abs(x + f / 2) < 5 and y < 0
            face('c_road' if road else rr.choice(('c_g1', 'c_g2', 'c_g1', 'c_g3')), q, (0, 0, 1))
    k = 0
    while k < 60:                           # single trees of the meadow
        a, d = rr.uniform(0, math.tau), rr.uniform(95, 285)
        x, y = math.cos(a) * d, math.sin(a) * d
        k += 1
        if y < -60 and abs(x) < 46 - y * 0.2 or edge_k(x, y) < 1.25:
            continue
        z, h = ctx_z(x, y), rr.uniform(15, 24)
        limb('c_trunk', (x, y, z - 1), (x, y, z + h * 0.55), 0.9, 0.5, 5)
        for q in range(4):
            aa, R = q * 2.1 + k, (0 if q == 3 else h * 0.18)
            lobe((x + R * math.cos(aa), y + R * math.sin(aa), z + h * (0.85 if q == 3 else 0.62 + 0.03 * q)), h * 0.24, h * 0.19, k * 5 + q, 7, (('c_leaf3', 'c_leaf', 'c_leaf2'), ('c_leaf', 'c_leaf', 'c_leaf2'))[k % 2])
    for k in range(14):
        x = -1700 + k * 260 + rr.uniform(-60, 60)
        cyl('c_far' if k % 2 else 'c_far2', (x, 1500 + rr.uniform(-150, 150), -40), rr.uniform(240, 380), rr.uniform(130, 230), 7, 0.0, (0, 0, k * 0.4))
    for k in range(22):                     # soft hills between
        a = math.radians(-8 + 196 * k / 21)
        d = 560 + 160 * (k % 3)
        blob('c_leaf2' if k % 2 else 'c_leaf', (d * math.cos(a), d * math.sin(a), -12), (170, 120, rr.uniform(24, 48)), 30 + k, 26, (0, 0, a + 1.57))
    face('c_g1', [(2600 * math.cos(t), 2600 * math.sin(t), -14) for t in [math.tau * k / 24 for k in range(24)]], (0, 0, 1))
    with place((3.5, -47.0, 0), rz=0.1):
        for m in (-1, 1):
            boxr('c_man', min(m * 0.55, m * 0.05), max(m * 0.55, m * 0.05), -0.3, 0.3, 0, 2.2)
            boxr('c_man', min(m * 1.0, m * 0.68), max(m * 1.0, m * 0.68), -0.3, 0.3, 2.0, 3.9)
        boxr('c_man', -0.65, 0.65, -0.38, 0.38, 2.2, 4.0)
        box('c_man', (0, 0, 4.5), (0.8, 0.8, 1.0))
    p1, p2 = ledge(345, 0), ledge(395, 0)
    for i, (x, y, rz, s, up, m, z) in enumerate(((-6.5, -24, 0.7, 1.2, True, 'c_kr', None), (7.5, -20, -0.5, 1.2, False, 'c_kr2', None), (11, -33, 1.9, 1.15, True, 'c_kr', None), (-11, -36, 2.4, 1.1, False, 'c_kr', None),
                                                  (2.2, -5.5, 0.15, 1.3, True, 'c_kr', None), (-19.5, -18, -1.2, 1.1, False, 'c_kr2', None), (24.4, -34, -1.7, 1.15, True, 'c_kr2', None), (46.5, -33, 0.9, 1.15, True, 'c_kr', None),
                                                  (34.6, -31.2, 2.0, 1.1, False, 'c_kr', None), (-47.5, -19.5, -1.0, 1.1, True, 'c_kr', None), (p1.x, p1.y, 0.4, 1.15, True, 'c_kr', p1.z - 0.1), (p2.x, p2.y, -0.5, 1.15, True, 'c_kr2', p2.z - 0.1))):
        rabbit(x, y, rz, s, z, up, m)
    wolf(56, 6, 0.6, 1.15)


HAZE = '#C3D6E4'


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
        dens = mth('ADD', mth('MULTIPLY', low, 0.0002), 0.0005)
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
    stops = [(0.0, '#F0E0C2'), (0.06, '#D6DCDA'), (0.18, '#A6CBEA'), (0.42, '#6FAAE2'), (1.0, '#3F7FC8')]
    cr.elements[0].position, cr.elements[0].color = stops[0][0], (*lin(stops[0][1]), 1)
    cr.elements[1].position, cr.elements[1].color = stops[-1][0], (*lin(stops[-1][1]), 1)
    for pos, hx in stops[1:-1]:
        e = cr.elements.new(pos)
        e.color = (*lin(hx), 1)
    bg.inputs['Strength'].default_value = 0.7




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
    sc.view_settings.look = 'AgX - Punchy'
    sc.view_settings.exposure = float(arg('--exposure', '0.5'))
    setup_world()
    for name, e, col, rot in (('sun', 5.4, (1.0, 0.86, 0.66), (46, 0, 32)), ('fill', 0.7, (0.55, 0.72, 1.0), (52, 0, -60))):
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
        ((14.0, -24.0, 15.0), (44.0, -40.0, 1.0), 20, 'PERSP'),         # (1) the raided vegetable patch
        ((-24.0, -124.0, 50.0), (0.0, 4.0, 21.0), 23.5, 'PERSP'),       # (2) hero: from above the approach
        ((-3.0, -22.0, 5.6), (0.6, 0.0, 6.2), 20, 'PERSP'),            # (3) the great burrow from the open meadow
        ((1.0, -76.0, 5.6), (-1.0, 0.0, 24.0), 17, 'PERSP'),           # (4) player eye on the approach
        ((0.0, 0.0, 300.0), (0.0, 0.0001, 0.0), 0, 'ORTHO'),           # (5) top-down check: --shots 5 --out <dir>, not committed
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
    hill()
    doors()
    great()
    cherry()
    garden()
    birches()
    water()
    picnic()
    wolves()
    small()
    sc = bpy.context.scene
    model = bpy.data.collections.new('polana_krolikow')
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
    # the open meadow, the way in, the great burrow and the winding path can be walked (nothing above them)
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
    probe('burrow', [(x, y, 0.1) for y in range(-14, 12, 2) for x in (-2, 0, 2)], 8.5, 0.6)
    probe('path', [tuple(ledge(p, -1).lerp(ledge(p, 1), t)) for p in range(4, 720, 6) for t in (0.3, 0.5, 0.7)], 8, 0.7)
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
