"""Polana Królików: Króliczy Kopiec v03 (swiat.polana-krolikow): the Rabbit Glade of Szepczące Łąki
(meadows_rabbitfields, lvl 1-4), the home of the rabbits and the first hunting ground of the game.

v02 (2026-12-26, after the critic's 82): the same plan, the warren itself the hero. The burrow hill has bare earth under
its grass lips, the old cherry's roots running down its banks and framing the great doors, lookout holes under the crest,
earth trodden down before the holes. The runs on the glade are painted into the ground's own mesh (no plates). The garden
holds rows of true-size carrots and cabbages, nibbled and dug up; three giant carrots are left: the wonder of the garden,
the king's trophy, the treasure in the great burrow. The Elite's place is the court of the Rabbit King's mound (a door under a
crown of roots, the giant carrot on its top, small carrots brought to it); a mossy stone hare watches the way in.

v03 (2026-12-26, after the critic's 83): the burrows are dug INTO the hill (holes cut in its banks, flat floors, turf brows with
hanging grass, no ring on the small ones, fewer of them) and stand on the lesser mounds as turfed mouths; the spring runs down
the rock into one sheet of water; the bank over the great burrow has a turf lip, a scar of earth and a root running in; the
King's door wears a crown of roots with carrots and daisies.

Units: 1 Blender unit = 1 stud (the placement enlarges it 1.2 times). Origin = the middle of the glade at ground level; the
approach from -Y. Blender Z up, the GLB is Y up (game x, z, -y). One object per element group (krolik_<group>), own material
slots, object origin = bottom centre; the 1-stud marker `world_rabbit_glade_01__ref` at the origin.

    /tmp/bpyenv/bin/python build_v03.py [--ver v03] [--out dir]

Pictures: tools/swiat/podglad_gracza.py (the way in, the plaza, the Elite's place, from above, in the game's scale).
"""
import math
import os
import random
import sys

import bpy  # noqa: E402
import bmesh
from mathutils import Euler, Matrix, Vector
from mathutils.bvhtree import BVHTree
from mathutils.geometry import delaunay_2d_cdt

argv = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else sys.argv[1:]


def arg(name, default=None):
    return argv[argv.index(name) + 1] if name in argv else default


HERE = os.path.dirname(os.path.abspath(__file__))
VER = arg('--ver', 'v03')
REF = 'world_rabbit_glade_01'
PREFIX = 'krolik_'

PAL = {
    # sunny meadow
    'trawa': '#769846', 'trawa2': '#86A64F', 'trawa3': '#628240', 'trawa_j': '#99B65C', 'siano': '#B7A95E', 'siano2': '#9E9450',
    'sciezka': '#A98A5A', 'sciezka2': '#967849', 'ziemia': '#7A5A3C', 'ziemia2': '#8C6A48', 'grzadka': '#5F432E',
    'nora': '#94704A', 'nora2': '#7C5B3C', 'czern': '#1E1510', 'udept': '#8F9450', 'udept2': '#9A8A54', 'marchew_j': '#F6BE80', 'gleb': '#3B291C',
    # pale stone, water
    'skala': '#A79E8B', 'skala2': '#8C8473', 'skala3': '#B8AF9B', 'skala_m': '#6A675C', 'woda': '#5FAFB4', 'piana': '#E8F4EE',
    # roots, cherry, birches
    'korzen': '#7E6142', 'korzen2': '#664D35', 'kora': '#6B4C3E', 'kora2': '#7D5B4A', 'kwiat': '#F6C6D2', 'kwiat2': '#F0B2C6',
    'kwiat3': '#FBE3E6', 'brzoza': '#EDE8DC', 'brzoza2': '#3C3936', 'lisc': '#8FB544', 'lisc_j': '#B4CC58', 'lisc_d': '#6C933A',
    # vegetables
    'marchew': '#EE8F35', 'marchew2': '#C96F26', 'nac': '#5C9A3A', 'nac2': '#76B248', 'kapusta': '#9BC26C', 'kapusta2': '#84B45C',
    'kapusta3': '#D3E6A6',
    # fence, basket, picnic
    'plot': '#C9AE86', 'plot2': '#B0946C', 'drewno_j': '#EAD3A4', 'wiklina': '#C79A5A', 'wiklina2': '#A67C44',
    'koc_k': '#CBB88F', 'chleb': '#C88A48', 'gliniany': '#B8734E', 'metal': '#4A4A4E', 'ogien': '#FFB35C',
    # flowers and clover
    'lodyga': '#6A9A40', 'kon': '#4F9446', 'kon2': '#63A850', 'kon_k': '#D58AC4', 'kon_k2': '#F0E2F0', 'platek': '#FBF7EC', 'srodek': '#F2C43C',
    'jaskier': '#F6D243', 'chaber': '#5D7EE0',
}
EMIT = {'ogien': 5.0}
ROUGH = {'woda': 0.12, 'metal': 0.45, 'marchew': 0.5, 'marchew2': 0.5, 'ogien': 0.4}
METAL = {'metal': 0.5}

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


def limb(m, a, b_, r1, r2, n=5, cut=False):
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
    hull(m, pts, M, cut)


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
HARE = (-24.4, -54.0, 3.6)                 # the stone hare: its place, the level its mound is flattened to
PLAZA = (0.0, -27.0, 15.0)
GATE, DOOR = (0.0, -44.0), (0.0, -66.0)
HX, HY, SY = -2.0, 26.0, 0.85               # the burrow hill's middle, its y squeeze
A0 = math.radians(-62)                      # where the winding path leaves the meadow
TURN = 21.0                                 # height gained a turn
RHO0, PITCH, HW = 39.0, 13.6, 2.9           # the path's radius at the start, its loss a turn, half its width
DOOR0, DOOR1 = 320, 350                     # the great burrow: the columns of the outer bank it opens (degrees along the path)
CREST = 2 * TURN
GARDEN = (28.0, 58.0, -50.0, -24.0)         # x0, x1, y0, y1
GIANT = (43.4, -37.0)                       # the wonder of the garden
PICNIC = (-52.0, -23.0)
MOUNDS = [(-54, 4, 11.5, 9.5), (50, 39, 13, 9.0), (-49, 46, 14, 14.0), (-26, -54, 8.5, 4.0), (53.5, 19.5, 12.0, 11.5)]
KING = (53.5, 19.5)                         # the Rabbit King's mound over the Elite's circle
COURT = (43.7, -7.5, 13.0)                  # its court: the middle of that circle, trodden
RUNS = [   # trodden earth: points, half width
    ([(0, -66), (0.9, -54), (-0.8, -42), (0.4, -30), (-0.6, -18), (-1.0, -7)], 2.9),
    ([(0, -21), (8, -13.5), (15.6, -4.6)], 1.7),
    ([(4, -30), (14, -33), (23, -31), (32, -30.6)], 0.95),
    ([(13, -9), (22, -14), (32, -11), (43, -7.5)], 1.2),
    ([(56, -31.5), (61.5, -27), (60, -17), (50, -9)], 1.0),
    ([(44, -6), (46.8, 1), (49.6, 8.6)], 2.4),
    ([(-3, -28), (-13, -23.5), (-24.5, -21.2)], 1.0),
    ([(-38, -20.8), (-44, -20), (-47, -13), (-49.6, -6.4)], 0.85),
    ([(41, 3), (39.6, 13), (40.4, 22), (43.2, 27.4)], 1.0),
]
BROOK = [(-40.5, 10.5, 0.2), (-39.5, 3, 0.0), (-37, -6, -0.2), (-32, -15, -0.35), (-31, -24, -0.5), (-36, -33, -0.65), (-45, -39, -0.8),
         (-52.6, -41.4, -0.9)]          # it ends short of the edge, in reeds and wet earth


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


BULGES = ((302.0, 17.0, 4.4, 0.75), (280.0, 13.0, -3.1, 0.45), (222.0, 20.0, 2.8, 0.7), (190.0, 16.0, -2.2, 0.4))


def bulge(phi, s):
    """How far the outer bank stands out of its plain round at `phi`, `s` of its run up: a shoulder left of the great burrow,
    a hollow beside it; the same pair at the back (tools/kit/world_models.py krolik_bank knows it too)."""
    out = 0.0
    for c, half, amp, foot in BULGES:
        q = abs(phi - c) / half
        if q < 1:
            out += amp * 0.5 * (1 + math.cos(math.pi * q)) * (foot + (1 - foot) * s / 0.3 if s < 0.3 else (1 - s) / 0.7)
    return out


def bank(kind, phi, t):
    (r0, z0), (r1, z1) = bank_ends(kind, phi)
    s, w = prof(t)
    return hp(phi, r0 + (r1 - r0) * s + (bulge(phi, s) if kind == 0 else 0.0), z0 + (z1 - z0) * w)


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
        z *= smooth((math.hypot(x - COURT[0], y - COURT[1]) - 10) / 6)
        z *= smooth((math.hypot(x - PICNIC[0], y - PICNIC[1]) - 6) / 6)
    for mx, my, r, h in MOUNDS:
        q = math.hypot(x - mx, (y - my) * 1.1) / r
        if q < 1:
            z += h * (1 - q ** 2.6) ** 1.25 * smooth((1 - edge_k(x, y)) / 0.13)
    z += (HARE[2] - z) * (1 - smooth((math.hypot(x - HARE[0], y - HARE[1]) - 4.6) / 4.2))
    d, h = path_d(x, y, BROOK)
    d += 2.9 * smooth((-42.5 - x) / 8.5) * (d < 20 and y < -30)      # its bed narrows and rises to its end
    if d < 9:
        z += (h + 0.4 - z) * (1 - smooth((d - 3.8) / 5))
    if d < 5.2:
        z += min(0, h - 1.5 - z) * (1 - smooth((d - 1.4) / 3.0))
    d = math.hypot(x + 40.5, y - 9)          # the pool under the spring
    if d < 7.5:
        z += min(0, -1.3 - z) * (1 - smooth((d - 3.4) / 3.2))
    return z - 0.14 * smooth((0.4 - trod(x, y)) / 1.2)      # the runs lie a little under the grass


def run_line(pts, step=2.2):
    """Catmull-Rom through a run's points, a sample about every `step` studs."""
    P = [Vector(p) for p in pts]
    E = [P[0] * 2 - P[1]] + P + [P[-1] * 2 - P[-2]]
    out = []
    for i in range(1, len(E) - 2):
        m = max(2, int((E[i + 1] - E[i]).length / step))
        for k in range(m):
            t = k / m
            a, b, c, d = E[i - 1], E[i], E[i + 1], E[i + 2]
            out.append(0.5 * ((2 * b) + (c - a) * t + (2 * a - 5 * b + 4 * c - d) * t * t + (3 * b - a - 3 * c + d) * t ** 3))
    return out + [P[-1]]


LINES = []


def trod(x, y):
    """How far out of the trodden earth a point is (negative: in it)."""
    if not LINES:
        LINES.extend(([tuple(p) for p in run_line(pts)], hw) for pts, hw in RUNS)
    best = 99.0
    for line, hw in LINES:
        d = min(seg_d(x, y, a, b)[0] for a, b in zip(line, line[1:]))
        best = min(best, d - hw * (0.92 + 0.2 * math.sin(x * 0.7 + y * 0.9)))
    a = math.atan2(y - COURT[1], x - COURT[0])
    return min(best, math.hypot(x - COURT[0], y - COURT[1]) - COURT[2] * (0.62 + 0.08 * math.sin(3 * a) + 0.05 * math.sin(5 * a + 1)))


def ground_n(x, y):
    e = 0.8
    return Vector((ground_z(x - e, y) - ground_z(x + e, y), ground_z(x, y - e) - ground_z(x, y + e), 2 * e)).normalized()


# ---------------------------------------------------------------- the meadow
def ground():
    """One mesh: the grass with the trodden runs painted into it (finer triangles along their edges, three tones out to the
    grass), the garden's soil, the brook's bed; nothing lies over the ground."""
    global G
    rr = random.Random(3)
    pts, near = [], {}

    def put(x, y, gap):
        i, j = int(x // 3), int(y // 3)
        if any(math.hypot(x - p[0], y - p[1]) < gap for a in (-1, 0, 1) for b in (-1, 0, 1) for p in near.get((i + a, j + b), ())):
            return
        near.setdefault((i, j), []).append((x, y))
        pts.append((x, y))

    def ok(x, y):
        return edge_k(x, y) < 0.965 and hill_k(x, y) > 0.80
    n = 72
    for i in range(n):
        a = math.tau * i / n
        put(edge_r(a) * math.cos(a), CY + edge_r(a) * math.sin(a), 0.1)
    trod(0, 0)
    for line, hw in LINES:
        for i, p in enumerate(line):
            p, q = Vector(p), Vector(line[min(i + 1, len(line) - 1)]) - Vector(line[max(i - 1, 0)])
            nn = Vector((-q.y, q.x)).normalized()
            for w in (hw, -hw, hw + 1.4, -hw - 1.4, 0):
                c = p + nn * (w + rr.uniform(-0.25, 0.25))
                if ok(*c):
                    put(c.x, c.y, 1.0 if hw < 1.3 else 1.3)
    for q, k in ((0.35, 9), (0.62, 20), (0.80, 22), (1.0, 22)):
        for i in range(k):
            a = math.tau * (i + rr.uniform(-0.3, 0.3)) / k
            r = COURT[2] * (q + 0.08 * math.sin(3 * a) + 0.05 * math.sin(5 * a + 1))
            put(COURT[0] + r * math.cos(a), COURT[1] + r * math.sin(a), 1.4)
    for q, k in ((0, 1), (2.6, 6), (4.6, 11), (6.8, 13)):                   # the hare's flat, the mound's sides
        for i in range(k):
            put(HARE[0] + q * math.cos(math.tau * i / k), HARE[1] + q * math.sin(math.tau * i / k), 1.2)
    for q, k in ((0.45, 9), (0.66, 13), (0.80, 17), (0.92, 21)):            # the king's mound, round
        for i in range(k):
            a = math.tau * (i + 0.5 * (k % 4 == 1)) / k
            put(KING[0] + MOUNDS[4][2] * q * math.cos(a), KING[1] + MOUNDS[4][2] * q / 1.1 * math.sin(a), 1.5)
    B = run_line([p[:2] for p in BROOK], 3.0)                               # the brook's bed and banks
    for i, p in enumerate(B):
        q = B[min(i + 1, len(B) - 1)] - B[max(i - 1, 0)]
        nn = Vector((-q.y, q.x)).normalized()
        for w in (0, 2.6, -2.6, 4.9, -4.9):
            c = p + nn * w
            if ok(*c):
                put(c.x, c.y, 1.6)
    x0, x1, y0, y1 = GARDEN
    for k in range(9):                                                      # the garden's edge
        for x, y in ((x0 + (x1 - x0) * k / 8, y0 + 0.5), (x0 + (x1 - x0) * k / 8, y1 - 0.5), (x0 + 0.5, y0 + (y1 - y0) * k / 8), (x1 - 0.5, y0 + (y1 - y0) * k / 8)):
            put(x, y, 1.0)
    st = 4.1
    for i in range(-20, 21):
        for j in range(-23, 24):
            x, y = (i + 0.5 * (j % 2)) * st + rr.uniform(-0.7, 0.7), j * st * 0.88 + CY + rr.uniform(-0.6, 0.6)
            if ok(x, y):
                put(x, y, 2.3)
    v2, _, tr, *_ = delaunay_2d_cdt([Vector(p) for p in pts], [], [], 0, 1e-4)
    zs = [ground_z(p.x, p.y) for p in v2]
    for t in tr:
        P = [Vector((v2[i].x, v2[i].y, zs[i])) for i in t]
        if all(hill_k(p.x, p.y) < 0.90 for p in P) or (P[1] - P[0]).to_2d().to_3d().cross((P[2] - P[0]).to_2d().to_3d()).length < 0.03:
            continue
        x, y, _ = sum(P, Vector()) / 3
        nn = math.sin(x * 0.10 + 2) * math.cos(y * 0.11 + 1) + 0.6 * math.sin(x * 0.23 - y * 0.19) + rr.uniform(-0.18, 0.18)
        m = 'trawa_j' if nn > 0.95 else ('trawa2' if nn > 0.2 else ('trawa' if nn > -0.65 else 'trawa3'))
        q = trod(x, y) + rr.uniform(-0.2, 0.2)
        if x < -46 and path_d(x, y, BROOK)[0] < 2.7 + 2.0 * smooth((-46.5 - x) / 4) + rr.uniform(-0.7, 0.7) and edge_k(x, y) < 0.94:
            m = 'ziemia' if path_d(x, y, BROOK)[0] < 2.6 else 'ziemia2'      # wet earth round the brook's end
        elif path_d(x, y, BROOK)[0] < 2.7 or math.hypot(x + 40.5, y - 9) < 5:
            m = 'sciezka2'
        elif in_garden(x, y, -0.4):
            m = 'ziemia2' if rr.random() < 0.7 else 'ziemia'
        elif q < 0:
            m = 'sciezka2' if math.sin(x * 0.4 + 1) * math.cos(y * 0.33) + rr.uniform(-0.3, 0.3) > 0.4 else 'sciezka'
        elif q < 0.8:
            m = 'udept2'
        elif q < 1.7 or math.hypot(x - COURT[0], y - COURT[1]) < COURT[2] + rr.uniform(-1, 1):
            m = 'udept'
        elif hill_k(x, y) < 1.10 and abs(x) < 8 and y < 0:
            m = 'udept2'
        G = 'grunt_p' if y < CY else 'grunt_t'
        face(m, P, (0, 0, 1))
    G = 'grunt_t'                           # a skirt going down into the terrain
    for i in range(n):
        a0, a1 = math.tau * i / n, math.tau * (i + 1) / n
        P = [(edge_r(a) * math.cos(a), CY + edge_r(a) * math.sin(a)) for a in (a0, a1)]
        z = [ground_z(*p) + 0.02 for p in P]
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
    tone = (('trawa3', 'trawa3', 'trawa'), ('trawa3', 'trawa', 'trawa'), ('trawa', 'trawa2', 'trawa2'), ('trawa2', 'trawa2', 'trawa_j'))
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
                        m3 = sum(p3, Vector()) / 3
                        nn = math.sin(p0 * 0.085 + r * 0.9 + kind * 2) + 0.6 * math.sin(p0 * 0.21 + r * 1.7 + kind) + rr.uniform(-0.3, 0.3)
                        m = tone[r][0 if nn < -0.35 else 2 if nn > 0.6 else 1]
                        ph3 = p0 + (STEP if t[1] == 2 else 0) * 0.6
                        bare = math.sin(ph3 * 0.115 + kind * 1.9 + 0.6) + 0.55 * math.sin(ph3 * 0.31 + kind) + rr.uniform(-0.3, 0.3)
                        if r in (1, 2) and bare > (0.55 if r == 2 else 0.95) and bank_ends(kind, p0)[1][1] - bank_ends(kind, p0)[0][1] > 7 and not (kind == 0 and p0 > 295):
                            m = 'ziemia2' if (c + r) % 3 else 'nora2'       # the bank broken open under its turf
                        face(m, p3, (math.cos(a), math.sin(a), 0.6))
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
    for i, (kind, phi, t, s, n) in enumerate(((0, 303, 0.30, 4.7, 5), (0, 222, 0.34, 4.4, 5), (0, 120, 0.4, 3.4, 2), (1, 335, 0.36, 4.3, 5), (1, 74, 0.40, 4.4, 5),
                                              (1, 180, 0.36, 4.6, 2), (2, 440, 0.42, 4.4, 4), (2, 592, 0.4, 4.0, 2))):
        # an outcrop: one great block, lower ones broken off beside it, a shelf at its foot
        sg = -1 if i % 2 else 1
        for k, (q, dt, f, up) in enumerate(((0.0, 0.04, 1.16, 1.35), (0.74 * sg, -0.05, 0.95, 1.10), (-0.72 * sg, -0.07, 0.84, 1.0), (1.26 * sg, -0.12, 0.72, 0.85), (-0.22 * sg, -0.17, 0.98, 0.62))[:n]):
            rho = (bank(kind, phi, t) - Vector((HX, HY, 0))).to_2d().length
            ph = phi + math.degrees(q * s / rho)
            p, nn = bank_frame(kind, ph, max(0.05, t + dt))
            r, hh, az = s * f, s * f * up, math.atan2(nn.y, nn.x)
            with place(p - nn * r * 0.10, rz=az + rr.uniform(-0.22, 0.22), ry=-0.35 + 0.2 * nn.z, rx=sg * 0.13):
                N, t0 = 7, rr.uniform(0, 1)
                w = r * rr.uniform(0.62, 0.74)
                E = []
                for e in range(N):
                    c, d = math.cos(t0 + math.tau * e / N), math.sin(t0 + math.tau * e / N)
                    e_ = rr.uniform(0.88, 1.12) / max(abs(c), abs(d)) ** 0.55
                    E.append((w * e_ * c, hh * 0.52 * e_ * d))
                ox, oz = rr.uniform(-0.15, 0.15) * w, rr.uniform(0, 0.15) * hh
                deep = s * (0.30 if k in (0, 4) else 0.20)
                hull(('skala', 'skala2', 'skala3', 'skala', 'skala2')[(i + k) % 5], [(-s * 0.45, y * 1.1, z * 1.1) for y, z in E] + [(deep * rr.uniform(0.35, 0.65), y * 0.92, z * 0.92) for y, z in E] +
                     [(deep * rr.uniform(0.9, 1.15), y * 0.55 + ox, z * 0.55 + oz) for y, z in E[::2]])
                if k in (0, 2):
                    hull('trawa_j' if i % 2 else 'trawa2', [(x, y * w, hh * z) for x, y, z in ((deep, -0.7, 0.42), (deep * 1.2, 0.1, 0.46), (deep, 0.75, 0.40), (-s * 0.5, -0.9, 0.5), (-s * 0.5, 0.9, 0.5), (0, -0.5, 0.66), (0, 0.4, 0.70), (-s * 0.4, 0, 0.8))])


def crease():
    """The bank's end beside the path's foot: broken rock standing out of the turf, not a folded edge."""
    global G
    G = 'skalki'
    vs, fs = [], []                         # the bank as it stands
    for q in BM['kopiec_d'].values():
        q.verts.index_update()
        o = len(vs)
        vs += [v.co.copy() for v in q.verts]
        fs += [[o + v.index for v in f.verts] for f in q.faces]
    T = BVHTree.FromPolygons(vs, fs)
    d = Vector((-0.45, 0.89, 0))
    for k, (x, z, r, h) in enumerate(((13.4, 0.9, 2.5, 3.0), (15.2, 1.6, 1.9, 2.8), (13.6, 5.0, 2.4, 3.2), (12.0, 8.6, 1.9, 2.8), (13.9, 9.4, 2.2, 3.0), (12.6, 13.0, 2.0, 2.6), (13.0, 16.2, 1.7, 2.2), (11.6, 18.4, 1.5, 1.5))):
        p = T.ray_cast(Vector((x, 0, z)) - d * 30, d)[0]
        if p is None:
            continue
        rock(('skala2', 'skala', 'skala2')[k % 3], p + d * r * 0.42, (r * 1.2, r * 1.05, h), 940 + k, 15)
        if k in (2, 4, 6):
            blob('trawa2', p + d * r * 0.55 + Vector((0, 0, h * 0.74)), (r * 0.9, r * 0.8, 0.5), 950 + k, 10)


# ---------------------------------------------------------------- burrow doors
HILL = {}


def hill_tree(groups=('kopiec_d', 'kopiec_s', 'kopiec_g')):
    """The banks as they stand, before any hole is cut in them."""
    if groups not in HILL:
        vs, fs = [], []
        for g in groups:
            for q in BM[g].values():
                q.verts.index_update()
                o = len(vs)
                vs += [v.co.copy() for v in q.verts]
                fs += [[o + v.index for v in f.verts] for f in q.faces]
        HILL[groups] = BVHTree.FromPolygons(vs, fs)
    return HILL[groups]


def on_hill(q, n, off=0.0, groups=('kopiec_d', 'kopiec_s', 'kopiec_g')):
    """The point of the bank under q along n (or q itself), `off` proud of it."""
    h = hill_tree(groups).ray_cast(q + n * 6, -n, 14)[0]
    return (h if h else q) + n * off


def cut(group, P, n, deep):
    """A hole through the bank: the convex outline P swept along n is taken out of the group's faces."""
    c = sum(P, Vector()) / len(P)
    planes = []
    for a, b in zip(P, P[1:] + P[:1]):
        k = (b - a).cross(n).normalized()
        planes.append((a, k if k.dot(c - a) < 0 else -k))
    for b in BM[group].values():
        new = []
        for f in list(b.faces):
            V = [v.co.copy() for v in f.verts]
            if all(abs((v - c).dot(n)) > deep for v in V) or any(all((v - a).dot(k) > -1e-4 for v in V) for a, k in planes):
                continue
            rest, out = V, []
            for a, k in planes:
                d = [(v - a).dot(k) for v in rest]
                I, O = [], []
                for i, v in enumerate(rest):
                    j = (i + 1) % len(rest)
                    if d[i] <= 1e-5:
                        I.append(v)
                    if d[i] >= -1e-5:
                        O.append(v)
                    if d[i] * d[j] < 0 and min(abs(d[i]), abs(d[j])) > 1e-5:
                        m = v.lerp(rest[j], d[i] / (d[i] - d[j]))
                        I.append(m)
                        O.append(m)
                if len(O) > 2 and max(d) > 1e-5:
                    out.append(O)
                rest = I
                if len(rest) < 3:
                    break
            b.faces.remove(f)
            new += out
        for O in new:
            b.faces.new([b.verts.new(v) for v in O])
        bmesh.ops.delete(b, geom=[v for v in b.verts if not v.link_faces], context='VERTS')


def gtop(x, y):
    """The grass as its mesh stands (ground_z between its corners is a little off)."""
    h = hill_tree(('grunt_p', 'grunt_t')).ray_cast(Vector((x, y, 60)), Vector((0, 0, -1)))[0]
    return h.z if h else ground_z(x, y)


def blade(m, p, d, L, w, s):
    """One hanging or standing blade of grass, closed."""
    p, d, s = Vector(p), Vector(d).normalized(), Vector(s).normalized()
    hull(m, [p + s * w, p - s * w, p + d.cross(s) * w * 0.7, p + d * L])


def burrow(group, p, n, r, seed, ring=True):
    """A burrow dug into the bank: the hole is cut out of the hill, its floor flat and flush with the slope, an earth lip
    worn unevenly round it (none on the small ones), a turf brow over it, broken, with grass hanging in the mouth."""
    rr = random.Random(seed)
    p, n = Vector(p), Vector((n.x, n.y, max(0.05, n.z * 0.7))).normalized()
    u = Vector((-n.y, n.x, 0)).normalized()
    v = n.cross(u)
    v = -v if v.z < 0 else v
    N = 11 if r > 1.7 else 9
    wide, tall, lean = rr.uniform(0.92, 1.22), rr.uniform(0.86, 1.08), rr.uniform(-0.16, 0.16)
    ang = [math.tau * (i + 0.5) / N - math.pi / 2 for i in range(N)]
    j = [rr.uniform(0.93, 1.06) for _ in ang]
    C = [(math.cos(a) * wide * j[i], max(-0.62, math.sin(a) * tall * j[i])) for i, a in enumerate(ang)]

    def loop(k, d, dip=0.0, proud=True):
        """The outline `k` times as large, `d` over the bank (not proud: from the bank's middle point), sagging by dip."""
        o = []
        for i, (x, y) in enumerate(C):
            q = p + u * (x * k + lean * y) * r + v * (y * k - (dip * max(0, y))) * r
            dd = d[i] if isinstance(d, list) else d
            o.append(on_hill(q, n, dd) if proud else q + n * dd)
        return o
    up = [max(0.0, y) for _, y in C]                             # how much of a brow stands there
    big = 1.0 if ring else 0.55
    lip = [(0.05 + big * (0.30 * q + 0.10 * rr.random())) * r for q in up]
    brow = [1.18 + big * (0.16 * q + rr.uniform(0, 0.16)) for q in up]
    A = [on_hill(p + u * (x * k * 1.22 + lean * y) * r + v * y * k * 1.22 * r, n, -0.22) for (x, y), k in zip(C, brow)]
    B = [on_hill(p + u * (x * k + lean * y) * r + v * y * k * r, n, h) for (x, y), k, h in zip(C, brow, lip)]
    D = loop(0.95, [h * 0.72 for h in lip], 0.13)                # the lip's inner edge, sagging under the brow
    mid = sum(D, Vector()) / N
    E = [q + (mid - q) * 0.16 - n * (0.72 * r) for q in D]
    F = [q + (mid - q) * 0.34 - n * (1.30 * r) for q in D]
    hole = loop(1.03, 0.0)
    cut(group, hole, n, 2.2 * r + 1.5)
    for i in range(N):
        k = (i + 1) % N
        y = (C[i][1] + C[k][1]) / 2
        turf = y > (0.12 if ring else -0.25)
        c = sum((D[i], D[k], A[i], A[k]), Vector()) / 4
        out = n * 1.2 + (c - mid) / r * 0.8
        face(('trawa2', 'trawa_j')[(i + seed) % 2] if turf else ('nora', 'nora2')[i % 2], (A[i], A[k], B[k], B[i]), out)
        face(('trawa_j' if (i + seed) % 3 else 'trawa2') if turf and y > 0.3 else ('nora2', 'nora')[i % 2], (B[i], B[k], D[k], D[i]), n - (c - mid) / r * 0.3)
        q = (D[i], D[k], E[k], E[i])
        face('nora2' if y < -0.4 else 'ziemia', q, mid - sum(q, Vector()) / 4 - n * 0.3 * r)
        q = (E[i], E[k], F[k], F[i])
        face('gleb', q, mid - n * r - sum(q, Vector()) / 4)
    face('czern', F, n)
    for i in range(N):                                           # grass hanging over the mouth
        if C[i][1] > 0.35 and (r > 1.2 or i % 2):
            q = B[i].lerp(D[i], 0.6)
            blade(('trawa2', 'trawa3', 'trawa_j')[(i + seed) % 3], q + n * 0.05, Vector((0, 0, -1)) + n * 0.25 + u * rr.uniform(-0.3, 0.3), r * rr.uniform(0.34, 0.62), 0.16 * r ** 0.5, u)


def mouth(x, y, r, a, seed, earth=False, roots_=False):
    """A burrow's mouth on a lesser mound or on the flat: a turfed (or dug) hood running back into the slope, a flat
    floor of earth, a fan of dug earth that follows the ground before it. a: the way it looks."""
    rr = random.Random(seed)
    o = Vector((math.cos(a), math.sin(a), 0))
    s = Vector((-o.y, o.x, 0))
    c = Vector((x, y, 0))
    steep = max(0.0, (gtop(x, y) - gtop(*(c + o * r).to_2d())) / r)
    c += o * (0 if earth else (0.45 + 0.25 * steep) * r)
    z0 = min(gtop(*(c + o * 0.2 * r + s * q * r).to_2d()) for q in (-0.8, 0, 0.8))
    N = 9
    wide, tall, lean = rr.uniform(0.95, 1.2), rr.uniform(1.55, 1.75) * (1 + 0.22 * steep), rr.uniform(-0.14, 0.14)
    j = [rr.uniform(0.94, 1.07) for _ in range(N)]

    def loop(k, d, h=1.0, low=0.0, sag=0.0):
        L = []
        for i in range(N):
            t = math.pi * i / (N - 1)
            X, Z = wide * j[i] * math.cos(t) * k, tall * j[i] * math.sin(t) ** 0.8 * h
            q = c + s * (X + lean * Z) * r + o * (d + 0.12 * math.sin(i * 2.3 + seed) + sag * math.sin(t)) * r
            g = gtop(q.x, q.y)
            q.z = max(z0 + Z * r, g - 0.25) if 0 < i < N - 1 else g - 0.3
            if low:
                q.z = max(g - 0.35, z0 + Z * r - low * r)
            L.append(q)
        return L
    D = loop(0.92, 0.10, 0.94, 0, 0.10)
    B = loop(1.18, 0.02, 1.10, 0, 0.12)
    A = loop(1.52, -0.62, 1.12)
    Z = loop(1.62, -2.0, 0.92, 0.35)
    E = [q + (c + Vector((0, 0, z0 + 0.6 * r)) - q) * 0.12 - o * 0.42 * r for q in D]
    for q in E:
        q.z = max(q.z, z0 - 0.2)
    turf = ('nora2', 'nora') if earth else ('trawa2', 'trawa_j')
    for i in range(N - 1):
        t = math.pi * (i + 0.5) / (N - 1)
        w = s * math.cos(t) + Vector((0, 0, math.sin(t)))
        low = math.sin(t) < 0.5
        face(turf[i % 2] if i % 3 else ('ziemia2' if earth else 'trawa'), (Z[i], Z[i + 1], A[i + 1], A[i]), w)
        face(('ziemia2' if earth else 'nora2') if low else turf[(i + 1) % 2], (A[i], A[i + 1], B[i + 1], B[i]), w + o * 0.4)
        face(('nora2', 'nora')[i % 2] if low or earth or i % 3 != 1 else 'trawa_j', (B[i], B[i + 1], D[i + 1], D[i]), o - w * 0.1)
        face('gleb', (D[i], D[i + 1], E[i + 1], E[i]), -w + o * 0.2)
    face('czern', E, o)
    fl = []                                                      # the floor in the mouth and the fan of earth before it
    for d, w in ((-0.45, 0.80), (0.25, 1.0), (1.05, 1.22), (1.9, 0.95)):
        for q in (-1, 0, 1):
            e = c + o * d * r * (1.0 if q else 1.12) + s * q * w * r * rr.uniform(0.9, 1.08)
            g = gtop(e.x, e.y)
            e.z = g + (0.26 if q == 0 else 0.18) * (1 + 2.2 * steep) if d < 1 else g + (0.22 if q == 0 else 0.02) * (1 + 2.2 * steep) if d < 1.5 else g - 0.25
            fl.append(e)
    for e in range(3):
        for k in range(2):
            i = e * 3 + k
            face('nora' if (k + e) % 2 else 'nora2', (fl[i], fl[i + 1], fl[i + 4], fl[i + 3]), (o.x * 0.3, o.y * 0.3, 1))
    for i in range(2, N - 2):                                    # grass hanging over it
        if earth and i % 2:
            continue
        blade(('trawa2', 'trawa3', 'trawa_j')[(i + seed) % 3], B[i].lerp(D[i], 0.4) + o * 0.08, Vector((0, 0, -1)) + o * 0.3 + s * rr.uniform(-0.3, 0.3), r * rr.uniform(0.22, 0.42), 0.15 * r ** 0.5, s)


DOORS = [  # bank, degrees along the path, height on it, radius; the small ones are lookouts and side doors without a ring
    (0, 284, 0.36, 2.7), (0, 243, 0.42, 1.8), (0, 205, 0.4, 2.3), (0, 158, 0.42, 1.7),
    (1, 7, 0.60, 1.3), (1, 38, 0.44, 2.8), (1, 118, 0.42, 2.4), (1, 212, 0.45, 2.2), (1, 309, 0.42, 2.7), (1, 350, 0.50, 1.6),
    (2, 405, 0.42, 2.3), (2, 480, 0.45, 1.9),
    (2, 388, 0.76, 0.9), (1, 290, 0.70, 0.95), (1, 262, 0.30, 1.0)]


def doors():
    global G
    for i, (kind, phi, t, r) in enumerate(DOORS):
        G = 'nory_d' if kind == 0 else 'nory_g'
        p, n = bank_frame(kind, phi, t)
        burrow(('kopiec_d', 'kopiec_s', 'kopiec_g')[kind], p, n, r, 40 + i, r > 1.35)
        if r > 1.65:                        # dug earth sliding down the bank
            rho = (p - Vector((HX, HY, p.z))).length
            (_, z0), (_, z1) = bank_ends(kind, phi)
            up = (r * 0.8) / (z1 - z0)
            fan = []
            for e, w in enumerate((0.62, 0.85, 1.0, 0.95)):
                tt = max(0.01, t - up * 0.75 - e / 3 * min(t, r * 1.45 / (z1 - z0)))
                for sx in (-1, 0, 1):
                    q, nn = bank_frame(kind, phi + sx * math.degrees(w * r / rho), tt)
                    fan.append(on_hill(q, nn, (0.34 if sx == 0 else 0.10) if e < 3 else -0.18))
            for e in range(3):
                for k in range(2):
                    c = e * 3 + k
                    face('nora' if (k + e) % 2 else 'nora2', (fan[c], fan[c + 1], fan[c + 4], fan[c + 3]), n)
    G = 'nory_d'
    for i, (x, y, r) in enumerate(((-50.5, -3.3, 1.9), (44.6, 30.4, 2.1), (39.6, 38.5, 1.4), (-43.5, 37.6, 2.0), (-27, -59.2, 1.2))):
        n = ground_n(x, y)
        mouth(x, y, r, math.atan2(n.y, n.x), 90 + i)


def on_bank(kind, phi, t, off):
    p, n = bank_frame(kind, phi, t)
    return p + n * off


def roots():
    """The old cherry's roots: down from the crest over every bank, thinning out, into the ground at its foot; arches of
    root over the great doors; turf hanging over the path's lips."""
    global G
    rr = random.Random(47)
    M = ('korzen', 'korzen2', 'korzen')
    G = 'korzenie_k'
    for k, (kind, phi, sway, r) in enumerate(((2, 378, 9, 0.75), (2, 418, -8, 0.8), (2, 452, 8, 0.7), (2, 580, 9, 0.7), (2, 640, -8, 0.65),
                                              (1, 24, -7, 0.85), (1, 51, 6, 0.8), (1, 104, -6, 0.75), (1, 200, -6, 0.75), (1, 226, 6, 0.7), (1, 296, -6, 0.8), (1, 322, 6, 0.85),
                                              (0, 194, -5, 0.8), (0, 273, -5, 0.85), (0, 296, 5, 0.9))):
        P = []
        if kind == 2:                       # it leaves the trunk's foot
            a = A0 + math.radians(phi)
            P += [Vector((HX + 3.5 * math.cos(a), HY + 3.2 * math.sin(a), CREST + 0.9)), Vector((HX + 10 * math.cos(a), HY + 8.6 * math.sin(a), CREST + 0.6))]
        P += [on_bank(kind, phi + sway * q, t, o) for t, q, o in ((0.97, 0.0, 0.1), (0.78, 0.25, 0.35), (0.5, 0.15, 0.3), (0.24, 0.7, 0.3), (0.03, 1.0, -0.35))]
        n = len(P)
        tube(P[:1] + P[-5:] if n > 6 else P, [r * (1.0 - 0.62 * i / (n - 1)) for i in range(n)][:6], 3, 470 + k, M, 0.06)
        if k % 3:
            continue
        q = on_bank(kind, phi + sway * 0.15, 0.5, 0.3)   # a side root
        e = on_bank(kind, phi - sway * 1.1, 0.2, -0.15)
        tube([q, (q + e) / 2 + (on_bank(kind, phi, 0.35, 0.5) - on_bank(kind, phi, 0.35, 0.0)), e], [r * 0.5, r * 0.4, r * 0.14], 3, 520 + k, M, 0.05)
    for i, (kind, phi, t, r) in enumerate(DOORS):       # arches over the great doors
        if r < 2.2:
            continue
        p, n = bank_frame(kind, phi, t)
        n = Vector((n.x, n.y, max(0.05, n.z * 0.9))).normalized()
        u = Vector((-n.y, n.x, 0)).normalized()
        v = n.cross(u)
        v = -v if v.z < 0 else v
        for sg in (-1, 1) if not (kind, phi) in ((0, 205), (1, 118), (1, 212)) else (1,):   # two roots, crossing over the door
            P = []
            for a, k in ((-0.50, 1.62), (0.05, 1.50), (0.65, 1.52), (1.30, 1.62), (1.85, 1.95)):
                P.append(on_hill(p + (u * sg * math.cos(a) + v * math.sin(a)) * r * k * 0.98, n, 0.10 * r + (0.25 if sg > 0 and a > 1 else 0) - (0.55 if a < -0.4 or a > 1.8 else 0)))
            tube(P, [r * q for q in (0.25, 0.22, 0.19, 0.14, 0.05)], 3, 560 + 2 * i + (sg > 0), M, 0.06)
    front(M)
    G = 'darn'                              # turf hanging over the lips of the path and the crest
    for kind, f0, f1 in ((0, 60, 318), (1, 0, 360), (2, 362, 700)):
        ph = f0
        while ph < f1:
            q = on_bank(kind, ph, 0.985, 0.1)
            a = A0 + math.radians(ph)
            o, w = Vector((math.cos(a), math.sin(a) * SY, 0)).normalized(), rr.uniform(1.3, 2.4)
            s_ = Vector((-o.y, o.x, 0))
            L = rr.uniform(0.9, 1.9)
            hull(('trawa_j', 'trawa2')[int(ph) % 2], [q + s_ * w * x + o * y + Vector((0, 0, z)) for x, y, z in ((-1, -0.5, 0.05), (1, -0.5, 0.05), (-0.8, 0.55, -0.05), (0.8, 0.6, -0.05), (-0.45, 0.75, -L), (0.35, 0.8, -L * 0.8), (0, -0.4, -L * 0.5))])
            ph += rr.uniform(12, 24)


def front(M):
    """The bank over the great burrow: a thick turf lip hanging over it, the earth broken open under the lip, a root as
    thick as a man coming down over the brow and into the hollow."""
    global G
    T = ('kopiec_d', 'wielka_nora')
    rr = random.Random(29)
    c = math.radians((DOOR0 + DOOR1) / 2) + A0
    o = Vector((math.cos(c), math.sin(c), 0))
    m, k = bank(0, 335, 0), bank(0, 335, 0.5)
    o = Vector((m.x - k.x, m.y - k.y, 0)).normalized()
    s = Vector((-o.y, o.x, 0))

    def at(x, z, off=0.0):                  # x across, z up, on the bank's face
        q = m + s * x + Vector((0, 0, z))
        n = (o + Vector((0, 0, 0.45))).normalized()
        h = hill_tree(T).ray_cast(q + o * 9 + Vector((0, 0, 0)), -o, 34)[0]
        return (h if h else q) + n * off
    G = 'darn'
    # the scars: the earth slid out from under the turf, ragged, longer downhill, one tone with a darker heart
    for sd, L in enumerate((((0.6, 18.8), (2.6, 18.9), (5.2, 19.2), (8.4, 19.6), (9.0, 17.2), (8.0, 15.6), (8.9, 12.8), (7.6, 11.4), (6.3, 14.2), (4.6, 15.3), (3.4, 14.6), (1.9, 16.4)),
                            ((-13.2, 17.4), (-11.0, 17.6), (-8.0, 17.9), (-6.9, 16.6), (-8.4, 15.2), (-8.1, 13.6), (-8.8, 12.0), (-10.2, 11.0), (-11.6, 11.8), (-12.2, 13.8), (-13.0, 15.4)))):
        cx, cz = sum(p[0] for p in L) / len(L), sum(p[1] for p in L) / len(L)
        n = len(L)
        R = [[at(x, z, -0.12) for x, z in L]]
        for q in (0.80, 0.42):
            R.append([at(cx + (x - cx) * q * rr.uniform(0.88, 1.1), cz + (z - cz) * q * rr.uniform(0.88, 1.1), 0.20) for x, z in L])
        for e in range(2):
            for i in range(n):
                j = (i + 1) % n
                face('nora2' if e == 0 and L[i][1] < cz + 2 else 'ziemia', (R[e][i], R[e][j], R[e + 1][j], R[e + 1][i]), o)
        for i in range(n):
            face('ziemia', (R[2][i], R[2][(i + 1) % n], at(cx, cz, 0.2)), o)
        for x, z, r in ((0.1, 0.5, 0.95), (0.35, -0.15, 0.6), (-0.3, 0.2, 0.7)):
            rock('skala2' if r > 0.65 else 'skala', at(cx + x * 5, cz + z * 5, -0.05), (r * 1.2, r, r * 0.8), 2900 + 7 * sd + int(r * 10), 11)
    ph = 319.0
    while ph < 358:                         # the lip: heavy cushions of turf, broken lower edge
        q = ledge(ph, 1)
        w = rr.uniform(1.2, 2.9)
        L = rr.uniform(0.8, 2.9)
        a = A0 + math.radians(ph)
        d = Vector((math.cos(a), math.sin(a) * SY, 0)).normalized()
        t = Vector((-d.y, d.x, 0))
        e = rr.uniform(-0.5, 0.55)          # how far it hangs out
        hull(('trawa_j', 'trawa2', 'trawa')[rr.randrange(3)], [q + t * w * x + d * y + Vector((0, 0, z)) for x, y, z in ((-0.8, -1.2, 0.0), (0.9, -1.2, 0.0), (0, -0.6, rr.uniform(0.2, 0.55)), (-1.0, 0.5, 0.0), (0.95, 0.7, 0.05), (0.1, 1.0 + e, 0.22),
                                                                                                                       (-0.75, 1.3 + e, -0.6), (0.7, 1.2 + e, -0.45), (rr.uniform(-0.5, 0.4), 1.2 + e, -L), (0, -0.4, -L * 0.7))])
        for k in range(rr.randrange(3)):
            blade(('trawa2', 'trawa3')[k], q + d * (1.1 + e) + t * w * rr.uniform(-0.6, 0.6) + Vector((0, 0, -0.5)), Vector((0, 0, -1)) + d * 0.15, rr.uniform(1.0, 2.4), 0.24, t)
        ph += w * rr.uniform(2.1, 2.9)
    G = 'korzenie'                          # the root running in
    P = [ledge(343, 1) - o * 1.2 + Vector((0, 0, -0.5)), at(8.0, 18.2, 0.45), at(6.6, 15.6, 0.55), at(5.4, 13.6, 0.7)]
    P += [m + s * 4.5 + o * 0.35 + Vector((0, 0, 11.4)), m + s * 4.75 - o * 2.2 + Vector((0, 0, 8.2)), m + s * 5.3 - o * 4.2 + Vector((0, 0, 4.4)), m + s * 5.6 - o * 5.4 + Vector((0, 0, -0.4))]
    tube(P, [1.0, 1.15, 1.1, 1.0, 0.9, 0.72, 0.55, 0.42], 4, 2990, M, 0.08)
    tube([P[2], at(3.2, 15.4, 0.35), at(0.6, 15.7, 0.25), at(-1.8, 15.2, -0.15)], [0.6, 0.46, 0.32, 0.12], 3, 2991, M, 0.06)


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
    for (xa, da), (xb, db) in zip(fl[:5], fl[1:6]):     # the threshold falls away into the ground, no rim
        face('sciezka2', [L(xa, da, 0.16), L(xb, db, 0.16), L(xb * 1.12, db - 1.5, -0.3), L(xa * 1.12, da - 1.5, -0.3)], up)
    # a thick rim of earth and roots, a grass brow, stones at its feet
    G = 'korzenie'
    for k, (w, h, dd, r, tw) in enumerate(((W + 0.8, H + 0.8, -1.5, 1.05, 0.0), (W + 1.7, H + 1.7, -1.3, 0.75, 1.6), (W + 0.9, H + 1.3, -2.2, 0.5, 3.4))):
        P = []                              # three thick roots wound round each other
        for i in range(13):
            t = math.pi * (0.015 + 0.97 * i / 12)
            x, z = arch(t, w + 0.55 * math.sin(i * 1.05 + tw), h + 0.5 * math.sin(i * 1.05 + tw))
            P.append(L(x, dd + 0.18 * z + 0.45 * math.cos(i * 1.05 + tw), z - (0.9 if i in (0, 12) else 0)))
        tube(P, [r * (1.35 - 0.45 * math.sin(math.pi * i / 12)) for i in range(13)], 4 if k < 2 else 3, 61 + k, ('korzen', 'korzen2', 'korzen'), 0.07)
    for i, (x, e, r) in enumerate(((-6.9, -10.5, 0.8), (-7.6, -9.4, 0.6), (7.0, 10.8, 0.8), (7.7, 9.2, 0.6))):  # toes gripping the ground
        d = -2.4 - 1.6 * (i % 2)
        tube([L(x, -1.2, 2.6), L((x + e) / 2, -1.7 + d * 0.2, 1.1), L(e, d, 0.25), L(e * 1.12, d - 0.9, -0.5)], [r, r * 0.85, r * 0.6, r * 0.2], 3, 66 + i, ('korzen', 'korzen2', 'korzen'), 0.06)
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
            limb('korzen' if i % 2 else 'korzen2', P[k], P[k + 1], r * (1.3 - 0.13 * k), r * (1.17 - 0.13 * k), 4)
        limb('korzen', P[3], P[3] + (P[4] - P[3]) * 1.3 + (-o) * (1.6 if i % 2 else -1.6), r * 0.5, 0.1, 5)
    # the store of giant carrots, the straw nest, a lantern somebody left
    G = 'spizarnia'
    carrot(L(5.0, 17.9, 1.35), (-u + o * 0.06).normalized(), 10.0, 1.5, 70, 5)            # the treasure
    for i in range(8):                      # the store: true-size carrots in a heap
        x, d, z = 5.6 + 0.62 * ((i % 5) - 2), 13.0 + 0.55 * (i % 3) - 0.1 * i, 0.38 + (0.42 if i > 4 else 0)
        carrot(L(x, d, z), (o * (-1 if i % 2 else 1) + u * rr.uniform(-0.25, 0.25)).normalized(), rr.uniform(1.5, 1.9), 0.27, 71 + i, 2)
    for i, (x, d) in enumerate(((-6.4, 13.6), (-5.4, 14.6), (-6.7, 12.2))):
        cabbage(L(x, d, 0.1), 0.7, 85 + i, 5)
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
    n = 9 if L > 7 else 5 if L > 1.4 else 4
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
        face('marchew_j', prev[0], d)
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


def crop(x, y, z, seed):
    """A carrot in its bed: a finger of its shoulder over the soil, a tuft of leaves."""
    rr = random.Random(seed)
    cyl('marchew', (x, y, z - 0.15), 0.32, 0.36, 5, 0.22)
    for k in range(3):
        a = math.tau * k / 3 + rr.uniform(-0.4, 0.4)
        leafy((x, y, z + 0.18), (math.cos(a) * 0.55, math.sin(a) * 0.55, 1), rr.uniform(1.0, 1.6), 0.2, ('nac', 'nac2')[k % 2])


def giant(x, y, z, r, h, lean, seed, bites=(), crack=None):
    """A giant carrot standing in the soil: its shoulder `h` high, tapering down into the ground, dark grooves round it, a
    plume of leaves; `bites`: angles where the rabbits have been at it; `crack`: the angle of a split in its shoulder."""
    rr = random.Random(seed)
    A = [math.tau * i / 9 for i in range(9)]
    if crack is not None:                   # three close corners make the split
        A = [crack + a for a in (-0.13, 0.0, 0.13, 0.80, 1.52, 2.25, 3.00, 3.75, 4.55, 5.40)]
    n = len(A)
    R, groove = [], []
    lean = Vector((lean[0], lean[1], 0))
    wob = [rr.uniform(0.95, 1.05) for _ in A]
    # one long taper, its rings slight nips in it, the shoulder round
    for q, k, g in ((-0.12, 0.44, 0), (0.22, 0.60, 1), (0.25, 0.575, 1), (0.28, 0.645, 0), (0.50, 0.80, 1), (0.53, 0.765, 1), (0.56, 0.85, 0), (0.73, 0.96, 1), (0.755, 0.925, 1), (0.78, 0.985, 0),
                    (0.89, 0.97, 0), (0.965, 0.76, 0), (1.0, 0.34, 0)):
        if crack is None and 0.7 < q < 0.76:
            continue
        c = Vector((x, y, z + q * h)) + lean * (q ** 1.5 if q > 0 else 0)
        ring = []
        for i, a in enumerate(A):
            kk = k * wob[i] * rr.uniform(0.985, 1.015)
            b, dz = a, 0.03 * h * math.sin(2 * a + 5 * q) * (0 < q < 0.8)      # the rings run a little aslant
            if crack is not None and i == 1 and q > 0.7:
                kk *= {0.73: 0.97, 0.755: 0.90, 0.78: 0.80, 0.89: 0.68, 0.965: 0.60, 1.0: 0.8}[q]
                b += {0.755: 0.06, 0.78: -0.07, 0.89: 0.05}.get(q, 0)
            ring.append(c + Vector((math.cos(b), math.sin(b), 0)) * r * kk + Vector((0, 0, dz)))
        R.append(ring)
        groove.append(g)
    for e in range(len(R) - 1):
        for i in range(n):
            j = (i + 1) % n
            q = (R[e][i], R[e][j], R[e + 1][j], R[e + 1][i])
            a = (A[i] + (A[j] if j else A[0] + math.tau)) / 2
            bit = any(abs((a - b + math.pi) % math.tau - math.pi) < 0.42 for b in bites) and e in (3, 5, 6)
            split = crack is not None and i in (0, 1) and e >= 7
            m = ('gleb' if i else 'marchew_j') if split else 'marchew_j' if bit else 'marchew2' if groove[e] and groove[e + 1] else 'marchew'
            face(m, q, (math.cos(a), math.sin(a), 0.3))
    top = Vector((x, y, z + h * 0.99)) + lean
    face('nac', [p for p in R[-1]], (0, 0, 1))
    for k in range(9):
        a = math.tau * k / 9 + rr.uniform(-0.2, 0.2)
        sp = 0.28 if k % 3 == 0 else 0.62
        leafy(top + Vector((math.cos(a), math.sin(a), 0)) * r * 0.2, (math.cos(a) * sp, math.sin(a) * sp, 1), h * rr.uniform(0.85, 1.25) * (0.86 if crack is not None else 1), r * 0.30, ('nac', 'nac2')[k % 2])


def heap(x, y, r, h, seed, z=0.0, gap=None, follow=None):
    """A ring of dug earth round (x, y)."""
    rr = random.Random(seed)
    for k in range(7):
        a = math.tau * k / 7
        if gap is not None and abs((a - gap + math.pi) % math.tau - math.pi) < 0.5:
            continue
        s_ = rr.uniform(0.75, 1.15)
        px, py = x + r * math.cos(a), y + r * math.sin(a)
        rock(('nora2', 'ziemia2', 'ziemia')[k % 3], (px, py, (z if follow is None else ground_z(px, py) + follow) + 0.15), (1.5 * s_, 1.2 * s_, h * s_), seed + k, 9, 0.3)


def king():
    """The Rabbit King's mound over the Elite's circle: a door in its front under a crown of roots, flat stones up to it, on its top
    a giant carrot set in dug earth, lookout holes in its sides, small carrots brought before it."""
    global G
    rr = random.Random(81)
    f = Vector((COURT[0] - KING[0], COURT[1] - KING[1], 0)).normalized()     # to the court
    u = Vector((-f.y, f.x, 0))
    C = Vector((KING[0], KING[1], 0))

    def at(a, b, dz=0.0):
        p = C + f * a + u * b
        return Vector((p.x, p.y, ground_z(p.x, p.y) + dz))
    K = 1.24                                # the portal's size
    G = 'krol'
    p = at(9.3, 0)                          # the door
    mouth(p.x, p.y, 2.15 * K, math.atan2(f.y, f.x), 83)
    M = ('korzen', 'korzen2', 'korzen')
    top = p.z + 3.75 * K
    for sg in (-1, 1):                      # its arch of roots: thick legs gripping the ground with splayed toes
        for k, (w, h, e) in enumerate(((2.95 * K, 3.3 * K, 0.3), (3.75 * K, 3.8 * K, 1.2))):
            a0 = 10.2 - 1.0 * k
            q = [at(a0 + 0.9, sg * (w + 1.0), -1.3), at(a0 + 0.35, sg * (w + 0.45), 0.35), at(a0 - 0.1, sg * w, 1.7)]
            for i, (x, y, z) in enumerate(((0.80, 0.4, 0.74), (0.38, 0.6, 0.98), (-0.15, 0.7, 1.02))):
                b = C + f * (a0 - y) + u * sg * (w * x + (0.2 * k if i == 2 else 0))
                q.append(Vector((b.x, b.y, p.z + h * z)))
            tube(q, [K * r for r in (0.72, 0.80, 0.70, 0.60, 0.52, 0.36)], 3, 830 + k * 2 + (sg > 0), M, 0.07)
            for i, (da, db, r) in enumerate(((2.1, 0.5, 0.42), (0.5, 2.3, 0.44), (1.6, 1.8, 0.34))[:3 - k]):
                tube([at(a0 + 0.2, sg * (w + 0.35), 1.0), at(a0 + 0.35 + da * 0.55, sg * (w + 0.45 + db * 0.55), 0.38), at(a0 + 0.35 + da * 1.05, sg * (w + 0.45 + db * 1.05), -0.55)],
                     [r * 1.2, r * 1.1, r * 0.35], 3, 860 + i + 5 * k + 20 * (sg > 0), M, 0.05)
    # the crown: two roots plaited into a band that leans over the door, seven points with a daisy on each, carrots between
    cc = C + f * 8.4 + Vector((0, 0, top + 0.35))
    ax = (Vector((0, 0, 1)) + f * 0.30).normalized()
    bx = u.cross(ax).normalized()

    def crown(t, r, h):
        return cc + ((u * math.cos(t) * 1.0 + bx * math.sin(t) * 0.86) * r + ax * h) * K
    for k in range(2):
        tube([crown(math.tau * i / 12, 2.45 + 0.13 * math.cos(i * math.pi / 2 + k * math.pi), 0.30 + 0.24 * math.sin(i * math.pi / 2 + k * math.pi)) for i in range(13)], [0.38 * K] * 13, 2, 840 + k, M, 0.03)
    fs = math.atan2(f.dot(bx), f.dot(u))
    for k in range(7):                      # its points: broad at the band, blunt
        t = fs + (k - 3) * math.tau / 7
        h = 2.5 if k == 3 else 2.0 if k in (2, 4) else 1.7
        a, b = crown(t, 2.42, 0.2), crown(t, 2.85, 0.4 + h)
        w = (crown(t + 0.1, 2.42, 0.2) - crown(t - 0.1, 2.42, 0.2)).normalized() * K
        q = (b - a).normalized()
        o = w.cross(q).normalized() * K
        hull('korzen' if k % 2 else 'korzen2', [a + w * x + o * y for x in (-0.62, 0.62) for y in (-0.2, 0.2)] + [a.lerp(b, 0.55) + w * x + o * y for x in (-0.36, 0.36) for y in (-0.18, 0.18)] + [b + w * x + o * y for x in (-0.13, 0.13) for y in (-0.12, 0.12)])
        bloom(b + q * 0.18, (b - cc - ax * 2).normalized() * 0.55 + f * 0.9, 0.78 if k == 3 else 0.62, 'platek' if k % 2 else 'kon_k')
    for k in range(5):                      # small carrots hung on the band, tips down
        t = fs + (k - 2) * math.tau / 7 + math.tau / 14
        carrot(crown(t, 2.84, 0.45), (crown(t, 3.0, -1.0) - crown(t, 2.84, 0.45)).normalized(), 1.5, 0.32, 890 + k, 2)
    G = 'krol_s'
    for k, (a, b, r) in enumerate(((13.0, 0.4, 1.3), (15.3, -0.9, 1.1), (17.4, 0.7, 1.0))):   # flat stones up to the door
        q = at(a, b)
        cyl(('skala3', 'skala')[k % 2], (q.x, q.y, gtop(q.x, q.y) - 0.5), r * 1.08, 0.72, 8, r, (0, 0, k))
    G = 'krol'
    q = at(4.2, -8.0)                       # a side door
    nn = ground_n(q.x, q.y)
    mouth(q.x, q.y, 1.1, math.atan2(nn.y, nn.x), 87)
    G = 'krol_m'                            # the giant carrot on the top, the carrots brought to the king
    q = C - f * 0.8
    z = gtop(q.x, q.y)
    fa = math.atan2(f.y, f.x)
    tilt = u * 1.5 - f * 0.5
    giant(q.x, q.y, z + 0.1, 2.75, 9.0, (tilt.x, tilt.y), 88, (), fa + 0.35)
    G = 'krol'                              # earth thrown up round it: it has grown out of the mound
    P = []
    for i in range(9):
        a = math.tau * (i + rr.uniform(-0.25, 0.25)) / 9
        c, d = math.cos(a), math.sin(a)
        k = rr.uniform(0.9, 1.12)
        P += [Vector((q.x + 4.3 * k * c, q.y + 4.3 * k * d, gtop(q.x + 4.3 * k * c, q.y + 4.3 * k * d) - 0.4)), Vector((q.x + 1.9 * c, q.y + 1.9 * d, z + rr.uniform(1.1, 1.7)))]
    hull('ziemia2', P)
    for i in range(5):                      # clods on it
        a = fa + math.tau * (i + 0.5) / 5
        px, py = q.x + 3.1 * math.cos(a), q.y + 3.1 * math.sin(a)
        rock(('nora2', 'ziemia')[i % 2], (px, py, z + 0.55), (1.0, 0.8, 0.6), 89 + i, 9)
    for i, (a, k) in enumerate(((-0.75, 1.0), (0.25, 0.8), (1.15, 1.1), (2.6, 1.0), (4.2, 0.9))):      # roots gripping its base
        def on(rad, b, dz):
            return Vector((q.x + rad * math.cos(fa + b), q.y + rad * math.sin(fa + b), dz))
        e = on(4.9, a + 0.35, 0)
        tube([on(1.62, a - 0.42, z + 2.9 * k), on(2.0, a - 0.08, z + 2.0 * k), on(3.1, a + 0.12, z + 1.25), Vector((e.x, e.y, gtop(e.x, e.y) - 0.3))], [0.10, 0.30, 0.42, 0.26], 2, 870 + i, M, 0.05)
    court(M)


# degrees round the court, distance, width, height, number, thickness: one whole, one broken, one low and thick
ARCHES = ((102, 18.5, 6.6, 5.8, 0, 1.0), (32, 21.2, 5.6, 7.0, 1, 1.0), (13.5, 19.9, 6.6, 5.0, 2, 1.5))
SEAT = (47.8, 19.7)                         # the king's seat: degrees round the court, distance


def court(M):
    """The half-ring round the king's court, all of it outside the Elite's free circle: three arches of root grown out of the
    ground (one over the run to the next mound, one broken, one low and thick), the king's seat of stone and root, mossy stones between them, gnawed carrots along its edge."""
    global G
    rr = random.Random(82)

    def at(deg, r, s=0.0):
        a = math.radians(deg)
        x, y = COURT[0] + r * math.cos(a) - s * math.sin(a), COURT[1] + r * math.sin(a) + s * math.cos(a)
        return Vector((x, y, gtop(x, y)))
    G = 'krol'
    for deg, r, w, h, k, fat in ARCHES:
        a = math.radians(deg)
        o = Vector((math.cos(a), math.sin(a), 0))
        z0 = min(at(deg, r, sg * w / 2).z for sg in (-1, 1))
        for e, (dw, dh, do, rad) in enumerate(((0, 0, 0, 0.74), (0.55, 0.45, 0.7, 0.5))):       # a thick root, a thinner one twined round it
            P = []
            for i, t in enumerate((-0.2, 0.10, 0.27, 0.42, 0.58, 0.75, 0.92, 1.2)):
                x = math.cos(math.pi * max(0, min(1, t))) * (w / 2 + dw)
                x += (0.9 if t < 0 else -0.9 if t > 1 else 0)
                q = at(deg, r, x) + o * do * math.sin(i * 1.9 + k)
                q.z = q.z - 1.0 if t < 0 or t > 1 else z0 + (h + dh) * math.sin(math.pi * t) ** 0.7 * (1 + 0.06 * math.sin(i * 2 + k))
                P.append(q)
            rad *= fat
            if k != 1:
                tube(P, [rad * g for g in (1.25, 1.2, 1.0, 0.9, 0.84, 0.92, 1.1, 1.2)], 3 - e, 900 + 2 * k + e, M, 0.07)
                continue
            # the broken one: a tall stub, a short one, both splintered, its middle lying between them
            for Q in (P[:4 - e], [P[-1], P[-2], P[-2].lerp(P[-3], 0.45 - 0.2 * e)]):
                tube(Q, [rad * c for c in (1.35, 1.25, 1.05, 0.85)[:len(Q)]], 3 - e, 902 + e, M, 0.07, caps='drewno_j')
                d = (Q[-1] - Q[-2]).normalized()
                v = d.orthogonal().normalized()
                for b in range(3 - e):
                    c = Q[-1] + (v * math.cos(b * 2.1 + 0.4) + d.cross(v) * math.sin(b * 2.1 + 0.4)) * rad * 0.45
                    limb(('korzen', 'drewno_j')[b % 2], c - d * 0.3, c + d * (1.5 - 0.4 * b) * rad / 0.74, 0.30 * rad / 0.74, 0.0, 4)
        if k == 1:
            Q = [at(deg, r + b, c) + Vector((0, 0, z)) for b, c, z in ((1.0, 1.9, 0.50), (0.3, 0.7, 0.62), (-0.1, -0.6, 0.55), (0.3, -1.9, 0.35))]
            tube(Q, [0.62, 0.72, 0.74, 0.6], 3, 905, M, 0.07, caps='drewno_j')
        for sg in (-1, 1):                  # a toe at each foot
            q = at(deg, r, sg * w / 2)
            e = at(deg + 3 * sg, r + (1.6 if sg > 0 else -0.6), sg * (w / 2 + 1.9))
            tube([q + Vector((0, 0, 1.1)), q.lerp(e, 0.55) + Vector((0, 0, 0.35)), e - Vector((0, 0, 0.5))], [0.52 * fat, 0.46 * fat, 0.16], 3, 920 + 2 * k + sg, M, 0.05)
        if k == 1:
            continue
        q = at(deg, r, 0)
        q.z = z0 + h * 1.0 + 0.3 * (fat - 1)
        blob(('trawa2', 'trawa_j')[k % 2], q + Vector((0, 0, 0.62 - 0.5 * (fat - 1))), (1.3, 1.3 * fat, 0.42 + 0.3 * (fat - 1)), 930 + k, 9)
        for i in range(3):                  # turf hanging from it, one carrot hung up for the king
            blade(('trawa2', 'trawa3')[i % 2], q + Vector((-math.sin(a), math.cos(a), 0)) * (i - 1) * 0.8 - o * 0.7 + Vector((0, 0, 0.45)), Vector((0, 0, -1)), rr.uniform(0.9, 1.4), 0.2, (-math.sin(a), math.cos(a), 0))
    G = 'krol_s'
    for k, (deg, r, s, h) in enumerate(((23.6, 20.9, 1.6, 4.4), (18.6, 22.0, 1.2, 3.0), (85.5, 20.1, 1.5, 3.9))):   # mossy stones, leaning in a little
        q = at(deg, r)
        a = math.radians(deg)
        o, t = Vector((math.cos(a), math.sin(a), 0)), Vector((-math.sin(a), math.cos(a), 0))
        P, tilt = [], (0.42 if k % 2 else -0.42)       # a slab: five-sided, narrower and broken aslant at its top
        for i in range(5):
            b = math.tau * (i + rr.uniform(-0.25, 0.25)) / 5 + k
            c, d = math.cos(b) * s, math.sin(b) * s * 0.62
            P += [q + t * c * 1.15 + o * d * 1.2 - Vector((0, 0, 0.7)), q + t * (c * 0.98 + 0.12 * s) + o * (d - 0.2) + Vector((0, 0, h * rr.uniform(0.42, 0.6))),
                  q + t * (c * 0.52 - tilt * s * 0.35) + o * (d * 0.5 - 0.5) + Vector((0, 0, h * (0.86 + tilt * c / s * 0.45)))]
        hull(('skala2', 'skala', 'skala2')[k % 3], P)
        top = [p for p in P if p.z > q.z + h * 0.62]       # moss grown over its broken top and down its back
        c = sum(top, Vector()) / len(top)
        hull('trawa3', [c + (p - c) * 0.9 + Vector((0, 0, 0.22)) for p in top] + [c + (p - c) * 1.06 - Vector((0, 0, 0.35)) + o * 0.1 for p in top])
    # the king's seat: a flat stone on a block, a slab behind it, two roots growing round it and meeting over it
    def on(b, c, z):
        q = at(SEAT[0], SEAT[1] + b, c)
        return Vector((q.x, q.y, zs + z))
    zs = min(at(SEAT[0], SEAT[1] + b, c).z for b in (-1.5, 1.4) for c in (-1.8, 0, 1.8))
    hull('skala2', [on(b * k_, c * k_, z) for b, c in ((-1.0, -1.5), (-1.1, 1.4), (1.4, 1.6), (1.4, -1.6)) for k_, z in ((1.08, -0.7), (0.95, 1.5))])
    hull('skala3', [on(b * k_, c * k_, z) for b, c in ((-1.6, -1.2), (-1.75, 0.5), (-1.35, 1.75), (0.6, 2.1), (1.2, -2.0), (-0.5, -2.05)) for k_, z in ((1.0, 1.42), (1.03, 1.72), (0.95, 1.95))])
    hull('skala', [on(b, c, z) for b, c, z in ((0.9, -1.8, -0.7), (0.9, 1.8, -0.7), (2.0, -1.7, -0.7), (2.0, 1.7, -0.7), (1.05, -1.95, 2.6), (1.05, 1.9, 2.9), (1.9, -1.7, 2.6), (1.9, 1.7, 2.9), (1.4, -1.3, 4.4), (1.4, 0.2, 5.1),
                                                        (1.35, 1.3, 4.6), (2.0, -1.0, 4.2), (2.0, 1.0, 4.4))])
    for sg in (-1, 1):
        tube([on(-1.9, sg * 2.75, -0.6), on(-1.4, sg * 2.35, 0.9), on(-0.9, sg * 2.2, 2.5), on(0.6, sg * 2.3, 2.95), on(1.5, sg * 2.2, 4.3), on(1.55, sg * 1.25, 5.5), on(1.45, -sg * 0.45, 5.75 + 0.22 * sg)],
             [0.55, 0.48, 0.42, 0.42, 0.40, 0.34, 0.10], 3 if sg > 0 else 2, 940 + sg, M, 0.06)
    o = (on(-1, 0, 0) - on(0, 0, 0)).normalized()
    for c, z in ((-0.95, 5.55), (0.05, 5.95), (1.05, 5.65)):
        bloom(on(1.05, c, z), o + Vector((0, 0, 0.35)), 0.5 if c < -0.5 or c > 0.5 else 0.66, 'platek' if c > 0.5 or c < -0.5 else 'kon_k')
    G = 'marchewki'
    for k, (deg, r, d, L) in enumerate(((112, 14.2, 160, 1.7), (47, 14.6, 200, 2.1), (58, 15.2, 80, 1.7), (22, 14.4, 100, 2.2), (17, 13.4, 230, 1.7), (-14, 14.0, 140, 2.0),
                                        (78, 14.0, 330, 1.9))):       # gnawed and dropped along the court's edge
        q, b = at(deg, r), math.radians(d)
        carrot(q + Vector((0, 0, 0.26)), (math.cos(b), math.sin(b), -0.03), L, 0.32, 960 + k, 2, k % 3 != 2)


def bloom(c, d, r, m):
    """A daisy of solid petals looking along d."""
    d = Vector(d).normalized()
    s = d.orthogonal().normalized()
    t = d.cross(s)
    for k in range(6):
        a = math.tau * k / 6
        q, w = s * math.cos(a) + t * math.sin(a), s * -math.sin(a) + t * math.cos(a)
        hull(m, [c, c + q * r * 0.6 + w * r * 0.3, c + q * r * 0.6 - w * r * 0.3, c + q * r + d * 0.12 * r])
    hull('srodek', [c + (s * math.cos(math.tau * i / 5) + t * math.sin(math.tau * i / 5)) * r * 0.28 + d * r * 0.05 for i in range(5)] + [c + d * r * 0.3])


def stone_hare():
    """An old stone hare, moss on its back, sitting up on the low mound left of the way in and watching it."""
    global G
    G = 'zajac'
    x, y = HARE[:2]
    rim = [gtop(x + r * math.cos(a), y + r * math.sin(a)) for r in (1.5, 3.0) for a in [math.tau * i / 16 for i in range(16)]]
    z = min(rim) - 0.35
    print('HARE ground', round(min(rim), 2), round(max(rim), 2), 'plinth from', round(z - 0.8, 2))
    cyl('skala2', (x, y, z - 0.8), 2.9, 1.7, 9, 2.6)
    cyl('skala', (x, y, z + 0.85), 2.35, 0.5, 9, 2.2)
    with place((x, y, z + 1.3), rz=0.75):
        with scaled(1.55):
            a, b = 'skala3', 'skala'
            blob(a, (0, 0.35, 0.95), (0.85, 1.15, 1.0), 3, 20)
            blob(a, (0, -0.45, 1.5), (0.6, 0.72, 1.1), 4, 18, (0.25, 0, 0))
            blob(a, (0, -0.72, 2.6), (0.50, 0.66, 0.52), 5, 18)
            for sx in (-1, 1):
                hull(b, [(sx * q[0], q[1], q[2]) for q in ((0.08, -0.62, 2.85), (0.44, -0.62, 2.85), (0.08, -0.32, 2.85), (0.42, -0.32, 2.85), (0.06, -0.38, 3.8), (0.66, -0.40, 3.75), (0.14, -0.08, 3.75), (0.60, -0.1, 3.7), (0.38, 0.02, 4.7))])
                blob(b, (sx * 0.68, 0.45, 0.6), (0.36, 0.75, 0.62), 10, 12)
                hull(b, [(sx * 0.12, -0.7, 1.5), (sx * 0.46, -0.7, 1.5), (sx * 0.12, -1.0, 0), (sx * 0.46, -1.0, 0), (sx * 0.12, -0.45, 0), (sx * 0.46, -0.45, 0), (sx * 0.3, -1.25, 0), (sx * 0.3, -0.4, 1.6)])
                blob('czern', (sx * 0.43, -0.98, 2.68), (0.07, 0.10, 0.10), 9, 7)
            blob('trawa3', (0, 0.62, 1.72), (0.62, 0.85, 0.28), 11, 12, (-0.45, 0, 0))
            blob('trawa3', (0.1, -0.55, 3.03), (0.3, 0.34, 0.12), 12, 9)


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
        n = 11 if k % 2 == 0 else 9
        for s in range(n):
            x = x0 + 3.2 + (x1 - x0 - 6.4) * s / (n - 1) + rr.uniform(-0.25, 0.25)
            seg = int((x - x0 - 2.2) / (x1 - x0 - 4.4) * m)
            if (k, seg) in ((3, 2), (1, 5)) or k == 2 and abs(x - GIANT[0]) < 3.6 or (k * 5 + s * 3) % 11 == 0:
                continue
            if k % 2 == 0:
                G = 'marchewki'
                crop(x, yc + 0.35 * (1 if s % 2 else -1), 0.86, 300 + 20 * k + s)
            else:
                G = 'kapusty'
                cabbage((x, yc, 0.68), rr.uniform(0.66, 0.92), 400 + 20 * k + s, 4, (s + k) % 3 == 0)
    G = 'olbrzymka'                         # the wonder of the garden: the rabbits dig at it
    giant(GIANT[0], GIANT[1], 0.3, 2.5, 6.4, (0.9, -0.5), 351, (2.3, 5.0))
    G = 'warzywnik_z'
    heap(GIANT[0], GIANT[1], 3.5, 1.0, 352, 0.1, 2.6)
    for i, (x, y) in enumerate(((36.7, -31.7), (49.3, -42.6), (31.5, -44.6))):       # holes dug in the beds
        heap(x, y, 1.1, 0.45, 370 + 10 * i, 0.25)
        face('gleb', [(x + 0.95 * math.cos(math.tau * e / 7), y + 0.95 * math.sin(math.tau * e / 7), 0.24) for e in range(7)], (0, 0, 1))
    G = 'marchewki'                         # gnawed and dropped, on the way to the holes
    for i, (x, y, a, eaten) in enumerate(((33.5, -34.8, 0.4, True), (30.2, -32.0, 2.6, True), (25.6, -31.4, 3.3, False), (19.5, -31.9, 2.9, True), (38.2, -34.6, 1.3, False), (46.8, -39.8, 5.0, True), (52.6, -34.8, 0.7, True),
                                          (55.6, -31.9, 5.6, True), (60.8, -25.0, 1.9, True), (24.5, -13.4, 0.3, False))):
        carrot((x, y, ground_z(x, y) + 0.26), (math.cos(a), math.sin(a), -0.04), 1.8 if not eaten else 2.0, 0.28, 380 + i, 2, eaten)
    # the fence: weathered pickets on two rails, gaps chewed in it
    G = 'plotek'
    H = 3.0
    per = [((x0, y0), (x1, y0)), ((x1, y0), (x1, y1)), ((x1, y1), (x0, y1)), ((x0, y1), (x0, y0))]
    gaps = {0: [(9.5, 14.5)], 1: [(1.6, 7.4), (15, 21.5)], 2: [(6, 9)], 3: [(3.2, 9.6), (17.0, 23.8)]}      # the tunnels' heaps lie in gaps
    for e, (a, b_) in enumerate(per):
        a, b_ = Vector((*a, 0)), Vector((*b_, 0))
        L = (b_ - a).length
        d = (b_ - a) / L
        rz = math.atan2(d.y, d.x)
        out = Vector((d.y, -d.x, 0))
        n = round(L / 5.2)
        for k in range(n):
            p = a + d * L * k / n
            if any(g[0] + 0.3 < L * k / n < g[1] - 0.3 for g in gaps[e]):
                continue                    # no post stands in a gap
            cyl('plot2', (p.x, p.y, -0.6), 0.42, H + 0.9, 5, 0.36, (0, 0, k))
        s0 = 0.0
        for g0, g1 in gaps[e] + [(L, L)]:
            if g0 - s0 > 0.5:
                for z in (0.9, 2.1):
                    beam('plot2', a + d * (s0 + 0.0) + Vector((0, 0, z)), a + d * (g0 - 0.0) + Vector((0, 0, z + rr.uniform(-0.12, 0.12))), 0.2, 0.34, 0.0)
            s0 = g1
        m = int(L / 1.7)
        for k in range(m):
            t = (k + 0.5) * L / m
            ing = [g for g in gaps[e] if g[0] < t < g[1]]
            p = a + d * t + out * 0.32
            if ing:
                g = ing[0]
                edge = min(t - g[0], g[1] - t)
                if edge < 1.0:
                    picket(p.x, p.y, rz, H * 0.62, 'plot', rr.uniform(-0.15, 0.15), True)
                elif rr.random() < 0.6 and (e, g[0]) not in ((0, 9.5), (1, 1.6), (3, 17.0)):     # knocked flat in the grass
                    q = p + out * rr.uniform(1.0, 2.6)
                    with place((q.x, q.y, ground_z(q.x, q.y) + 0.12), rz=rr.uniform(0, 3)):
                        hull('plot', [(sx * 0.42, yy, zz) for sx in (-1, 1) for yy in (-1.4, 1.1) for zz in (-0.14, 0.14)] + [(0, 1.7, zz) for zz in (-0.14, 0.14)])
                continue
            picket(p.x, p.y, rz, H * rr.uniform(0.92, 1.08), 'plot' if rr.random() < 0.7 else 'plot2', rr.uniform(-0.05, 0.05), rr.random() < 0.12)
    # tunnels under the fence
    G = 'nory_d'
    for i, (x, y, a, r) in enumerate(((26.2, -45.4, math.pi, 1.5), (31.2, -45.2, 0.0, 1.3), (39.5, -52.3, -1.57, 1.6), (39.8, -46.8, 1.57, 1.2), (60.4, -45.5, 0.0, 1.5), )):
        mouth(x, y, r * 0.85, a, 120 + i, True)
    # a basket left by the gate
    G = 'piknik'
    basket(24.4, -40.0, 1.0, 0.4, 5)
    for i, (x, y) in enumerate(((23.9, -40.4), (24.8, -39.6), (24.7, -40.6), (23.8, -39.6))):
        carrot((x, y, 1.62), (0.2 * (i % 2) - 0.1, 0.12, -1), 1.5, 0.27, 354 + i, 2)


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
        lobe(e + Vector((0, 0, 0.8)), rr.uniform(6.3, 7.2), 5.4, 500 + k, 8, BLOOM[k % 4])
    for k in range(4):
        a = 0.7 + math.tau * k / 4
        lobe(T + Vector((5.6 * math.cos(a), 5.4 * math.sin(a), 9.0 + 0.8 * (k % 2))), 6.4, 5.4, 520 + k, 8, BLOOM[(k + 1) % 4])
    lobe(T + Vector((-0.4, 0, 13.8)), 5.6, 4.8, 530, 8, BLOOM[1])
    G = 'platki'                            # fallen petals on the crest and along the path below
    for k in range(56):
        if k < 24:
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
        limb('brzoza', P[i], P[i + 1], R[i], R[i + 1], 6, i == 0)
    limb('brzoza2', (x, y, z - 0.6), (x + lean[0] * 0.03, y, z + 0.8), 1.15, 0.92, 6, True)
    for k in range(4):                      # dark dashes of the bark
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
        lobe(c, s, s * 1.15, seed * 9 + k, 6, LEAF[(seed + k) % 3])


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
    W[-2:] = [4.0, 2.7]                     # it narrows into the reeds
    W.append(0.35)
    # one sheet: the pool's outline is open where the brook leaves it, and the brook starts on those two points
    lv, a0 = 0.04, math.radians(24)
    ring_ = [(-40.5 + 5.4 * math.cos(t), 9 + 5.1 * math.sin(t), lv) for t in [-a0 + (math.pi + 2 * a0) * k / 12 for k in range(13)]]
    face('woda', ring_, (0, 0, 1))
    R_, L_ = Vector(ring_[0]), Vector(ring_[-1])
    for i in range(2, len(Q)):
        d = Vector(Q[min(i + 1, len(Q) - 1)]) - Vector(Q[i - 1])
        s = Vector((-d.y, d.x, 0)).normalized() * W[i]
        z = min(lv, Q[i][2] - 0.02)
        r_, l_ = Vector((Q[i][0], Q[i][1], z)) + s, Vector((Q[i][0], Q[i][1], z)) - s
        if (r_ - R_).length + (l_ - L_).length > (l_ - R_).length + (r_ - L_).length:
            r_, l_ = l_, r_
        face('woda', (R_, L_, l_, r_), (0, 0, 1))
        R_, L_ = r_, l_
    # the spring comes out of the bank between pale stones and runs down over them, close to the rock
    fp = 267
    p0, n = bank_frame(0, fp, 0.62)
    s = Vector((-n.y, n.x, 0)).normalized()
    o = Vector((n.x, n.y, 0)).normalized()
    # four beds of rock step out of the bank, uneven, the water lying on each and breaking over its lip
    zt = p0.z + 0.9
    up = Vector((0, 0, 1))
    base = Vector((p0.x, p0.y, 0))
    lv = 0.04

    def on_bed(e, c, w, z, v, sink=0.0):
        """Over the bank `e` out, `c` across, half width `w`; v -1..1 across the sheet, its edges bent back into the bank."""
        return base + o * (e - ((0.62 if v > 0 else 0.36) * w + 0.25) * v * v - sink) + s * (c + w * v) + up * z
    BEDS = ((10.5, 2.0, 0.3, 2.0), (7.3, 3.2, 0.9, 2.7), (5.0, 4.1, 0.7, 3.1), (2.0, 5.2, 1.2, 3.6))      # level, lip, across, half width
    for k, (z, e, c, w) in enumerate(BEDS):
        low = (BEDS[k + 1][0] if k < 3 else -0.9) - 0.7
        pts = []
        for v in (-1.3, -0.5, 0.0, 0.5, 1.3):
            pts += [on_bed(e, c, w, z - 0.1 * (abs(v) > 1), v, 0.12), on_bed(e, c, w, low, v, 0.15 + 0.2 * (k % 2))]
        pts += [on_bed(e - 3.4, c, w, z + 0.4, v) for v in (-0.9, 0.9)] + [on_bed(e - 3.4, c, w, low, v) for v in (-0.9, 0.9)]
        hull(('skala2', 'skala_m', 'skala2', 'skala_m')[k], pts)
    rows = [(0.7 - 1.8, 0.0, 0.8, zt + 0.25, 0), (0.7, 0.0, 1.05, zt, 0)]
    pe = 0.7
    for k, (z, e, c, w) in enumerate(BEDS):
        rows += [(pe + 0.32, c - 0.15, w * 0.88, z + 0.34, 1), (e + 0.02, c, w * 0.97, z + 0.20, 0)]
        pe = e
    rows.append((pe + 0.40, 1.2, 3.8, lv - 0.05, 1))
    VS = (-1.0, -0.5, 0.0, 0.5, 1.0)
    L_ = [[on_bed(e, c, w, z, v, 0.2 * (abs(v) == 1)) for v in VS] for e, c, w, z, _ in rows]
    for k, (a, b) in enumerate(zip(L_, L_[1:])):
        fall = rows[k + 1][4]
        for i in range(4):
            face('woda', (a[i], a[i + 1], b[i + 1], b[i]), o + up * 0.5)
        if fall:                            # broken white strands down each fall, foam where it lands
            for e, v in enumerate((0.42, 1.25, 1.9, 2.75, 3.5)):
                if (k + 2 * e) % 5 == 4:
                    continue
                i, t = int(v), v - int(v)
                h = (0.05 + 0.03 * (e % 2) + 0.008 * k, 0.09 + 0.05 * (e % 3) + 0.01 * k)      # it widens on its way down, flat on the sheet
                q = [a[i].lerp(a[i + 1], t - h[0]), a[i].lerp(a[i + 1], t + h[0]), b[i].lerp(b[i + 1], t + h[1]), b[i].lerp(b[i + 1], t - h[1])]
                face('piana', [p + o * 0.05 + up * 0.03 for p in q], o + up * 0.3)
            if k < 9:
                for i in range(1 + k % 2, 4, 2):
                    p = b[i].lerp(b[i - 1], 0.5)
                    blob('piana', p + o * 0.12 - up * 0.05, (0.62, 0.34, 0.24), 95 + k + i, 6, (0, 0, math.atan2(s.y, s.x)))
    rows = [(on_bed(e, c, w, z, 0), w) for e, c, w, z, _ in rows]
    # the spring's mouth: a dark hole in the bank under a lintel of stone, the water running out over its lip
    q0 = rows[1][0]
    fr = lambda a, b, c: q0 + s * a + o * b + Vector((0, 0, c))  # noqa: E731
    face('czern', [fr(a, -1.15, c) for a, c in ((-1.7, -0.6), (1.7, -0.6), (1.5, 2.2), (0.5, 2.8), (-0.7, 2.8), (-1.5, 2.2))], o)
    for sg, m, h in ((-1, 'skala2', 2.7), (1, 'skala', 2.45)):
        hull(m, [fr(sg * a, b, c) for a, b, c in ((1.0, 0.25, -1.4), (2.9, 0.0, -1.5), (1.0, -2.2, -1.4), (3.0, -2.4, -1.4), (1.15, 0.10, h * 0.5), (2.7, -0.2, h * 0.6), (1.0, -0.4, h), (2.3, -0.6, h * 1.05), (1.0, -2.6, h), (2.4, -2.8, h))])
    hull('skala3', [fr(a, b, c) for a, b, c in ((-2.7, 0.35, 2.35), (-0.4, 0.8, 2.3), (2.6, 0.45, 2.15), (-2.9, -3.0, 2.4), (2.8, -3.0, 2.2), (-2.2, 0.0, 3.3), (0.5, 0.35, 3.6), (2.1, 0.0, 3.0), (-2.2, -3.2, 3.5), (2.2, -3.2, 3.2))])
    hull('trawa2', [fr(a, b, c) for a, b, c in ((-2.0, -0.1, 3.2), (0.5, 0.25, 3.5), (1.8, -0.1, 3.0), (-2.4, -3.4, 3.4), (2.4, -3.4, 3.2), (-1.2, -1.2, 3.95), (0.9, -1.2, 4.0), (0, -3.4, 4.2))])
    hull('skala_m', [fr(a, b, c) for a, b, c in ((-1.4, 0.12, -0.16), (1.4, 0.12, -0.16), (-1.2, -1.6, -0.06), (1.2, -1.6, -0.06), (-1.3, -0.1, -1.3), (1.3, -0.1, -1.3), (-1.2, -1.6, -1.3), (1.2, -1.6, -1.3))])
    foot = rows[-1][0]
    for k in range(9):                      # the foam: a ring round the foot, broken, and the churned water in it
        a = math.pi * (k + 0.5) / 9
        q = foot + s * math.cos(a) * 3.7 + o * (math.sin(a) * 2.2 - 0.5)
        blob('piana', Vector((q.x, q.y, lv + 0.02)), (0.85, 0.62, 0.30 + 0.12 * (k % 2)), 70 + k, 6, (0, 0, math.atan2(o.y, o.x) + a - math.pi / 2 + 1.57))
    for k in range(5):
        blob('piana', foot + s * (k - 2) * 1.35 + o * (0.15 - 0.22 * (k - 2) ** 2 + 0.3 * (k % 2)) - Vector((0, 0, 0.05)), (0.8, 0.6, 0.55), 80 + k, 6)
    R0, R1 = [], []                         # a thin ring of ripples outside it
    for k in range(12):
        a = math.pi * k / 11
        for L, r in ((R0, 4.35), (R1, 4.6 + 0.12 * (k % 2))):
            q = foot + s * math.cos(a) * r + o * math.sin(a) * (r - 1.0)
            L.append((q.x, q.y, lv + 0.07))
    for k in range(11):
        if k % 4 != 3:
            face('piana', (R0[k], R0[k + 1], R1[k + 1], R1[k]), (0, 0, 1))
    for k, (a, b, r) in enumerate(((-3.7, 1.0, 1.15), (3.6, 0.7, 1.3), (1.7, 3.4, 0.85), (-1.6, 3.9, 0.7))):    # wet stones it breaks on
        q = foot + s * a + o * b
        rock('skala_m', (q.x, q.y, lv + 0.10 * r), (r * 1.15, r, r * 0.95), 90 + k, 13)
    for k, (z, e, c, w) in enumerate(BEDS):                                # stones along both sides, seated on the beds' ends
        for sg in (-1, 1):
            r = (1.25, 1.5, 1.35, 1.7)[k] * (1.0 if sg > 0 else 1.12)
            rock(('skala', 'skala3', 'skala2')[(k + (sg > 0)) % 3], on_bed(e - (0.9 if sg > 0 else 0.55), c, w, z + (0.35, -0.1, 0.45, -0.5)[k] * r, sg * (1.0 + 0.62 * r / w)), (r * 1.05, r * 0.95, r * (1.15 if k % 2 else 0.9)), 30 + 2 * k + (sg > 0), 13)
    # the brook's end: reeds, stones, the bed run out into wet earth
    for k in range(15):
        a = math.tau * k / 15 + rr.uniform(-0.2, 0.2)
        q = Vector((-51.0 + 5.0 * math.cos(a) * rr.uniform(0.5, 1), -41.0 + 3.4 * math.sin(a) * rr.uniform(0.75, 1.1), 0))
        if q.x > -49.5 and abs(q.y + 40.4) < 2.4:
            continue
        q.z = gtop(q.x, q.y) - 0.3
        for i in range(2 + k % 2):
            t = rr.uniform(0, math.tau)
            c = Vector((math.cos(t), math.sin(t), 0))
            blade(('trawa3', 'nac', 'trawa2')[(k + i) % 3], q + c * 0.25, c * 0.22 + up, rr.uniform(2.6, 4.6), 0.2, (-c.y, c.x, 0))
        if k % 3 == 0:                      # a reed mace
            limb('ziemia', q + up * 0.2, q + up * 4.2, 0.07, 0.05, 3)
            limb('kora2', q + up * 3.5, q + up * 4.5, 0.17, 0.14, 5)
    for k, (x, y, r) in enumerate(((-47.6, -36.9, 1.0), (-50.6, -43.9, 1.2), (-53.2, -39.2, 0.9), (-46.4, -42.6, 0.8), (-54.2, -42.6, 0.75))):
        rock(('skala2', 'skala', 'skala_m')[k % 3], (x, y, gtop(x, y) + r * 0.2), (r * 1.25, r, r * 0.75), 740 + k, 10)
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
            rock(('skala', 'skala2', 'skala3')[k % 3], (q.x, q.y, ground_z(q.x, q.y) + r * 0.2), (r * 1.2, r, r * 0.75), 700 + k, 8)
    for i, (x, y, r) in enumerate(((22.5, -9.0, 2.6), (26.0, -11.0, 1.5), (-19, -7.5, 2.2), (-54.2, -10.6, 2.4), (-59, -30.5, 2.8), (62.8, 14.5, 1.9), (37.0, 29.5, 1.5), (-12, -61, 2.0), (12.5, -60.5, 1.6),
                                    (30, 58, 2.6), (-37, 58, 2.2), (63.5, 29, 1.9), (-61, 28, 2.4), (24, -58, 2.1), (-20.5, -10.5, 1.2))):
        blob(('skala', 'skala3', 'skala2')[i % 3], (x, y, ground_z(x, y) + r * 0.35), (r * 1.08, r, r * 0.86), 640 + i, 15, (0.15, 0.1, i))
        if i % 3 == 0:
            blob('trawa2', (x - 0.15, y + 0.2, ground_z(x, y) + r * 0.70), (r * 0.82, r * 0.76, r * 0.58), 660 + i, 11)


# ---------------------------------------------------------------- the forgotten picnic, the wolves' patch
def picnic():
    global G
    rr = random.Random(55)
    G = 'piknik'
    with place((PICNIC[0], PICNIC[1], ground_z(*PICNIC) + 0.12), rz=0.35):
        nx, ny, s = 5, 4, 1.65             # plain rough linen
        V = {}
        for i in range(nx + 1):
            for j in range(ny + 1):
                x, y = (i - nx / 2) * s, (j - ny / 2) * s
                z = 0.10 + 0.12 * math.sin(i * 1.7 + j * 0.8) + 0.09 * math.sin(j * 2.1)
                if i + j < 2:                # a corner tugged over by a rabbit
                    f = 1.5 * (2 - (i + j))
                    x, y, z = x + 1.0 * f, y + 0.8 * f, z + 0.42 * f * (1 if f < 3 else 0.7)
                V[i, j] = (x + rr.uniform(-0.12, 0.12), y + rr.uniform(-0.12, 0.12), z)
        for i in range(nx):
            for j in range(ny):
                face('koc_k', (V[i, j], V[i + 1, j], V[i + 1, j + 1], V[i, j + 1]), (0, 0, 1))
        for q, m in (((1.3, 1.5), 'chleb'), ((-0.5, 1.8), 'chleb')):
            blob(m, (*q, 0.52), (0.8, 0.42, 0.36), 5, 14, (0, 0, q[0]))
        cyl('gliniany', (-2.2, 0.6, 0.62), 0.45, 1.2, 7, 0.28, (1.5, 0, 0.8))
        cyl('gliniany', (-0.2, -1.6, 0.25), 0.9, 0.16, 8, 1.1)
        for k in range(3):
            blob('jaskier', (-0.2 + 0.45 * math.cos(k * 2.1), -1.6 + 0.45 * math.sin(k * 2.1), 0.66), (0.4, 0.4, 0.38), k, 9)
    basket(PICNIC[0] + 2.4, PICNIC[1] - 1.0, 1.15, 0.2, 6)
    carrot((PICNIC[0] + 2.7, PICNIC[1] - 0.8, 1.9), (-0.25, 0.1, -1), 1.6, 0.28, 361, 3)
    blob('chleb', (PICNIC[0] + 2.1, PICNIC[1] - 1.3, 1.45), (0.4, 0.85, 0.36), 9, 12, (0.7, 0, 0.6))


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
        z, h = ground_z(px, py), rr.uniform(0.6, 1.2)
        dx, dy = rr.uniform(-0.25, 0.25), rr.uniform(-0.35, 0.05)
        face('lodyga', [(px - 0.06, py, z - 0.1), (px + 0.06, py, z - 0.1), (px + dx, py + dy, z + h)], (0, -1, 0.2))
        c = Vector((px + dx, py + dy, z + h))
        if kind == 'rum':
            r = rr.uniform(0.26, 0.38)
            t0 = rr.uniform(0, 1)
            face('platek', [c + Vector((r * (1 if i % 2 else 0.62) * math.cos(t0 + math.tau * i / 12), r * (1 if i % 2 else 0.62) * math.sin(t0 + math.tau * i / 12), 0.10 + 0.25 * r * math.sin(t0 + math.tau * i / 12))) for i in range(12)], (0, -0.3, 1))
            face('srodek', [c + Vector((0.12 * math.cos(math.tau * i / 5), 0.12 * math.sin(math.tau * i / 5), 0.12)) for i in range(5)], (0, 0, 1))
        else:
            m = 'jaskier' if kind == 'jas' else 'chaber'
            r = 0.22 if kind == 'jas' else 0.26
            cyl(m, c, 0.08, 0.25, 5, r)


def small():
    global G
    rr = random.Random(77)

    def ok(x, y, pad=1.5):
        return edge_k(x, y) < 0.95 and not way_free(x, y, pad) and hill_k(x, y) > 1.06 and not in_garden(x, y, 3.2) and path_d(x, y, BROOK)[0] > 5.2 and \
            math.hypot(x - COURT[0], y - COURT[1]) > COURT[2] and trod(x, y) > 1.2 and math.hypot(x - KING[0], y - KING[1]) > 13.5 and math.hypot(x + 24, y + 54) > 4 and math.hypot(x - PICNIC[0], y - PICNIC[1]) > 7.5
    G = 'koniczyna'                          # clover in a few thick patches
    k = 0
    for cx, cy, R, n in ((-20, -44, 7, 4), (17, -55, 6, 3), (-19, 0, 5, 2), (34, -9, 6, 1), (-45, -52, 6, 1)):
        for _ in range(n):
            a, q = rr.uniform(0, math.tau), R * math.sqrt(rr.random())
            x, y = cx + q * math.cos(a), cy + q * math.sin(a)
            k += 1
            if ok(x, y):
                clover(x, y, 900 + k, 5, rr.uniform(0.5, 0.75))
    k = 0
    for cx, cy, R, n, kind in ((-12, -52, 6, 3, 'rum'), (11, -50, 5, 3, 'jas'), (22, -18, 5, 3, 'rum'), (-22, -31, 4, 3, 'cha'), (-60, -18, 5, 2, 'jas'), (-47, -31, 4, 2, 'rum'), (38, 3, 5, 3, 'cha'),
                               (14, -62, 6, 3, 'cha'), (59, 1, 4, 1, 'rum'), (-15, -13, 5, 2, 'jas')):
        for _ in range(n):
            a, q = rr.uniform(0, math.tau), R * math.sqrt(rr.random())
            x, y = cx + q * math.cos(a), cy + q * math.sin(a)
            k += 1
            if ok(x, y):
                G = 'kwiaty_l' if x < 0 else 'kwiaty_p'
                flowers(x, y, 1200 + k, kind, 4)
    G = 'kepki'                              # tufts of long grass by the hill's foot, the stones and the fence
    for k in range(46):
        if k < 24:
            p = bank(0, rr.choice((rr.uniform(20, 315), rr.uniform(160, 315))), 0)
            a = math.atan2(p.y - HY, p.x - HX)
            x, y = p.x + 0.8 * math.cos(a), p.y + 0.8 * math.sin(a)
        else:
            a = rr.uniform(0, math.tau)
            q = edge_r(a) * rr.uniform(0.6, 0.93)
            x, y = q * math.cos(a), CY + q * math.sin(a)
        if way_free(x, y, 1.5) or trod(x, y) < 1.2 or math.hypot(x - KING[0], y - KING[1]) < 13 or math.hypot(x + 24, y + 54) < 3.5 or in_garden(x, y, 1) or path_d(x, y, BROOK)[0] < 4.5 or hill_k(x, y) < 0.98:
            continue
        z = ground_z(x, y)
        for i in range(3):
            t = rr.uniform(0, math.tau)
            d = Vector((math.cos(t) * 0.45, math.sin(t) * 0.45, 1))
            s = Vector((-math.sin(t), math.cos(t), 0)) * 0.24
            b_, L = Vector((x + 0.3 * math.cos(t), y + 0.3 * math.sin(t), z - 0.2)), rr.uniform(1.5, 2.6)
            hull(('trawa_j', 'trawa2', 'trawa3')[(k + i) % 3], [b_ + s, b_ - s, b_ + Vector((math.cos(t), math.sin(t), 0)) * 0.2, b_ + d * L])


def material(name):
    m = bpy.data.materials.get(name)
    if m is None:
        m = bpy.data.materials.new(name)
        m.use_nodes = True
        p = m.node_tree.nodes.get('Principled BSDF')
        c = lin(PAL[name])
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


def main():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    ground()
    hill()
    doors()
    crease()
    great()
    roots()
    cherry()
    garden()
    birches()
    water()
    picnic()
    king()
    stone_hare()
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


main()
