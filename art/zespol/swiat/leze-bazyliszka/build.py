"""Leze Bazyliszka v02 (swiat.leze-bazyliszka): the Basilisk's Lair in the crags off the Ash Road, Spalone Pustkowia.

One honeycomb of basalt carries the whole place: the yard's floor of hexagons with glowing joints and ash blown over it,
the two steps and the rim of the Elite's stage, the terraces and the stair, the ring of organ pipes round it all. At the
back a colossal serpent of stone lies in the wall: its open jaw is the way into the lair, its body runs over the crest of
the left wall and its tail winds round the tower by the gate. Champions and a wyvern stand petrified where they fought
(dry grey stone, nothing gruesome), an empty shed skin hangs down the right wall to the nest.

Units: 1 Blender unit = 1 stud. Origin = the middle between the yard and the stage, z = 0 the terrain (the yard's tiles
0.3 over it). The way in comes from -Y (game +Z). Blender Z up, the GLB is Y up. One object per element group
(bazyl_<group>), each with its own material slots; the 1-stud marker cube `world_basilisk_lair_01__ref` sits at the origin.
What is solid is written down while it is built (SOLIDS; tools/kit/world_models.py reads it).

    /tmp/bpyenv/bin/python build.py --ver v02 [--no-render] [--samples 24] [--shots 1,2,3,4] [--res 100]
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
OUT = arg('--out', HERE)
VER = arg('--ver', 'v02')
SAMPLES = int(arg('--samples', '24'))
RENDER = '--no-render' not in argv
REF = 'world_basilisk_lair_01'

PAL = {
    # basalt columns: three cool blacks, a rusty one by the embers, ash-dusted tops
    'bazalt': '#30333D', 'bazalt2': '#3D404B', 'bazalt3': '#262830', 'bazalt_r': '#4E3833',
    'szczyt': '#53545D', 'szczyt_p': '#787572', 'stopien': '#8A8580',
    # the serpent's head
    'glowa': '#47494A', 'glowa2': '#3A3D3F', 'glowa3': '#565A57', 'luska': '#5F655D', 'kiel': '#B8B09C', 'mrok': '#0A0D0B',
    'zielen': '#59C46A', 'zielen2': '#2E7A48',
    # ash floor
    'popiol': '#6C6867', 'popiol2': '#605C5C', 'popiol3': '#7A7573', 'slad': '#494648', 'wal': '#8A8580',
    # petrified figures (dry pale stone, clean broken faces)
    'posag': '#A3A29C', 'posag2': '#8D8D89', 'posag3': '#B6B4AC', 'zlom': '#CBC8BE',
    # nest, eggs, shed skin
    'gruz': '#6A655F', 'gruz2': '#857F77', 'gruz3': '#524E4B', 'jajo': '#A9AD86', 'jajo_c': '#5F6B4C', 'jajo_j': '#C9C8A4',
    'wylinka': '#A39B7C', 'wylinka2': '#786F52', 'wylinka3': '#C4BC9C',
    # sulphur, embers, thorns
    'siarka': '#B9AE3E', 'siarka2': '#8E9A3C', 'siarka3': '#D6CB62', 'zar': '#FF5A14', 'zar2': '#FF8A2A', 'zuzel': '#1C1819',
    'ciern': '#2E2623', 'ciern2': '#41352F',
    # the floor's tiles, their joints; the petrified figures' dark crust; horns, tongue, the skin's eyes
    'plyta': '#4B4B52', 'plyta2': '#3F4048', 'plyta3': '#58565A', 'spoina': '#24242A', 'posag_c': '#6E6E6C', 'kiel_c': '#8B8474', 'jezyk': '#56434C',
    'wylinka_c': '#5F5B48', 'plyta_s': '#6B6867', 'luska2': '#6C7566',
}
EMIT = {'zar': 2.6, 'zar2': 2.2, 'zielen': 1.5, 'zielen2': 0.5}
ALPHA = {}
ROUGH = {'zielen': 0.4, 'jajo': 0.55, 'jajo_c': 0.55, 'jajo_j': 0.55, 'wylinka': 0.5, 'wylinka2': 0.5, 'wylinka3': 0.5}
METAL = {}
CTX = {'c_ash': '#5E5A5A', 'c_ash2': '#524F50', 'c_ash3': '#696462', 'c_road': '#7C7672', 'c_rock': '#35333A', 'c_rock2': '#413E46',
       'c_far': '#454159', 'c_far2': '#383650', 'c_volc': '#2C272B', 'c_lava': '#FF6A1F', 'c_smoke': '#3E3C48', 'c_smoke2': '#4A4754',
       'c_man': '#7E4636', 'c_man2': '#C8A88C', 'c_dead': '#2A2320', 'c_baz': '#59643F', 'c_baz2': '#3F4A30', 'c_baz3': '#8C8A5A', 'c_oko': '#FFC23A',
       'c_para': '#8A8A86'}
EMIT.update({'c_lava': 3.0, 'c_oko': 3.0})
ALPHA.update({'c_para': 0.13})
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


def tri(m, a, b, c):
    BMg = BM.setdefault(G, {}).setdefault(m, bmesh.new())
    try:
        BMg.faces.new([BMg.verts.new(XF @ Vector(p)) for p in (a, b, c)])
    except ValueError:
        pass


def ribbon(m, L, Rr):
    for i in range(len(L) - 1):
        poly(m, [L[i], Rr[i], Rr[i + 1], L[i + 1]])

def tube(m, pts, rad, n=8, up=(0, 0, 1), caps=(True, True), saw=0.0, pick=None, twist=0.0, scales=False):
    """A closed round body along `pts`; rad: one radius or (across, along up) a point; `pick` (ring, side) -> material."""
    P = [Vector(p) for p in pts]
    k = len(P)
    rows, old = [], None
    for i, p in enumerate(P):
        d = (P[min(i + 1, k - 1)] - P[max(i - 1, 0)]).normalized()
        u = Vector(up) if old is None else old
        u = u - d * u.dot(d)
        if u.length < 0.05:
            u = Vector((0, 1, 0)) - d * d.y
        u.normalize()
        old = u
        s = u.cross(d)
        r = rad[i] if not isinstance(rad, (int, float)) else rad
        rx, ry = r if isinstance(r, (tuple, list)) else (r, r)
        q = 1 + (saw if i % 2 else 0.0)
        rows.append([p + s * (rx * q * math.cos(2 * math.pi * (j + 0.5 + (0.5 if scales and i % 2 else 0)) / n + twist)) + u * (ry * q * math.sin(2 * math.pi * (j + 0.5 + (0.5 if scales and i % 2 else 0)) / n + twist)) for j in range(n)])
    if scales:
        scaled_faces(rows, pick)
    for i in range(0 if scales else k - 1):
        for j in range(n):
            a, b, c, d = rows[i][j], rows[i][(j + 1) % n], rows[i + 1][(j + 1) % n], rows[i + 1][j]
            mm = pick(i, j) if pick else m
            if (a - c).length < (b - d).length:
                tri(mm, a, b, c)
                tri(mm, a, c, d)
            else:
                tri(mm, a, b, d)
                tri(mm, b, c, d)
    for e, on in ((0, caps[0]), (-1, caps[1])):
        if on:
            c = sum(rows[e], Vector()) / n
            for j in range(n):
                a, b = rows[e][j], rows[e][(j + 1) % n]
                if e == 0:
                    tri(m, c, b, a)
                else:
                    tri(m, c, a, b)
    return rows


def scaled_faces(rows, pick):
    """The faces between rings turned by half a side one to the next: diamonds, rows of scales. `rows` ccw seen from the end
    they run to; pick(row of the scale, side) -> material."""
    n = len(rows[0])
    for i in range(len(rows) - 1):
        a, b = rows[i], rows[i + 1]
        for j in range(n):
            k = (j + 1) % n
            if i % 2 == 0:
                tri(pick(i, j), a[j], a[k], b[j])
                tri(pick(i + 1, j), a[k], b[k], b[j])
            else:
                tri(pick(i + 1, j), a[j], b[k], b[j])
                tri(pick(i, j), a[j], a[k], b[k])


def sheet(m, grid, thick, m2=None):
    """A cloth, a membrane: a grid of points (rows of columns) with a thickness: closed, seen from both sides."""
    nu, nv = len(grid), len(grid[0])
    G_ = [[Vector(p) for p in row] for row in grid]
    N = []
    for i in range(nu):
        N.append([])
        for j in range(nv):
            a = G_[min(i + 1, nu - 1)][j] - G_[max(i - 1, 0)][j]
            b = G_[i][min(j + 1, nv - 1)] - G_[i][max(j - 1, 0)]
            c = a.cross(b)
            if c.length < 1e-3 and i + 1 < nu:            # (rows meeting in one point: the next row's)
                a = G_[i + 1][j] - G_[i][j]
                c = a.cross(G_[i + 1][min(j + 1, nv - 1)] - G_[i + 1][max(j - 1, 0)])
            N[i].append(c.normalized() if c.length > 1e-6 else Vector((0, 0, 1)))
    A = [[G_[i][j] + N[i][j] * thick / 2 for j in range(nv)] for i in range(nu)]
    B = [[G_[i][j] - N[i][j] * thick / 2 for j in range(nv)] for i in range(nu)]
    for i in range(nu - 1):
        for j in range(nv - 1):
            tri(m, A[i][j], A[i + 1][j], A[i + 1][j + 1])
            tri(m, A[i][j], A[i + 1][j + 1], A[i][j + 1])
            tri(m2 or m, B[i][j], B[i + 1][j + 1], B[i + 1][j])
            tri(m2 or m, B[i][j], B[i][j + 1], B[i + 1][j + 1])
    rim = [(i, 0) for i in range(nu)] + [(nu - 1, j) for j in range(1, nv)] + [(i, nv - 1) for i in range(nu - 2, -1, -1)] + [(0, j) for j in range(nv - 2, 0, -1)]
    for (i, j), (k, q) in zip(rim, rim[1:] + rim[:1]):
        tri(m, A[i][j], B[i][j], B[k][q])
        tri(m, A[i][j], B[k][q], A[k][q])


# ---------------------------------------------------------------- what is solid (tools/kit reads it: art_solids)
SOLIDS = []


def sbox(x0, x1, y0, y1, z0, z1, yaw=0.0):
    SOLIDS.append(('box', (x0, x1), (y0, y1), (z0, z1), yaw))


def scyl(x, y, r, z0, z1):
    SOLIDS.append(('cyl', (round(x, 2), round(y, 2)), round(r, 2), (round(z0, 1), round(z1, 1))))


def sline(a, b, half, z0, z1):
    """An upright box along the plan line a-b."""
    L = math.hypot(b[0] - a[0], b[1] - a[1])
    x, y = (a[0] + b[0]) / 2, (a[1] + b[1]) / 2
    SOLIDS.append(('box', (x - L / 2, x + L / 2), (y - half, y + half), (z0, z1), math.degrees(math.atan2(b[1] - a[1], b[0] - a[0]))))


# ---------------------------------------------------------------- one honeycomb of basalt: floor, steps, terraces, walls
HEX = 2.3                    # circumradius of one column
MOUTH = 12.4                 # half width of the passage into the lair
YARD = (0.0, -37.0, 21.4)    # the pack's yard
STAGE = (0.0, 7.5, 18.4)     # the Elite's stage before the jaw
L0, L1, L2, LS = 0.3, 0.7, 1.1, 1.49    # yard, two steps, stage

HALF_IN = [(17.5, -72), (17.5, -62), (22, -57), (29.5, -51), (35, -42), (38, -30), (38.5, -12), (38, 6), (35.5, 18), (29, 27), (20, 32), (12.6, 34), (12.6, 62)]
HALF_OUT = [(17.5, -71), (26, -68), (37, -60), (46, -50), (54, -36), (58.5, -18), (60, 2), (58, 20), (53, 36), (44.5, 49), (33, 58.5), (20, 65), (0, 67)]


def side(poly, x, y):
    """Distance of the point (x >= 0) to a half outline; the side (+ outside) by the outline's own turn."""
    best, sg = 1e9, 1
    for (ax, ay), (bx, by) in zip(poly, poly[1:]):
        dx, dy = bx - ax, by - ay
        t = max(0.0, min(1.0, ((x - ax) * dx + (y - ay) * dy) / (dx * dx + dy * dy)))
        d = math.hypot(x - ax - t * dx, y - ay - t * dy)
        if d < best - 1e-9:
            best, sg = d, 1 if dx * (y - ay) - dy * (x - ax) < 0 else -1
    return best * sg


def smooth(a, b, t):
    t = min(1.0, max(0.0, (t - a) / (b - a)))
    return t * t * (3 - 2 * t)


def lerp(a, b, t):
    return a + (b - a) * min(1.0, max(0.0, t))


def interp(tab, t):
    if t <= tab[0][0]:
        return tab[0][1]
    for (a, va), (b, vb) in zip(tab, tab[1:]):
        if t <= b:
            return lerp(va, vb, (t - a) / (b - a))
    return tab[-1][1]


def noise2(x, y):
    def h(i, j):
        return random.Random((i * 73856093) ^ (j * 19349663) ^ 911).random()
    i, j = math.floor(x), math.floor(y)
    u, v = x - i, y - j
    u, v = u * u * (3 - 2 * u), v * v * (3 - 2 * v)
    return lerp(lerp(h(i, j), h(i + 1, j), u), lerp(h(i, j + 1), h(i + 1, j + 1), u), v)


# the stone serpent's body: out of the skull's nape, over the crest of the left wall, its tail wound round the gate's tower
TOWER = (-27.0, -60.0)
BODY = [(0, 56, 27, 9.4), (-9, 61, 32, 9.0), (-22, 58.5, 38, 8.6), (-34, 51, 41, 8.2), (-44, 39, 38, 7.7), (-50.5, 22, 32, 7.2), (-53, 4, 27.5, 6.7), (-52, -14, 24.5, 6.1),
        (-48, -30, 21.5, 5.4), (-41.5, -43, 19, 4.7), (-34.4, -51.5, 16.5, 4.0)]


def body_line():
    pts = [(Vector(p[:3]), p[3]) for p in BODY]
    out = []
    for i in range(len(pts) - 1):                       # Catmull-Rom through the points
        a, b, c, d = (pts[max(0, min(len(pts) - 1, i + k))] for k in (-1, 0, 1, 2))
        n = 5
        for k in range(n):
            t = k / n
            f = [0.5 * (2 * b[0][q] + (c[0][q] - a[0][q]) * t + (2 * a[0][q] - 5 * b[0][q] + 4 * c[0][q] - d[0][q]) * t * t + (3 * b[0][q] - a[0][q] - 3 * c[0][q] + d[0][q]) * t ** 3) for q in range(3)]
            out.append((Vector(f), b[1] + (c[1] - b[1]) * t))
    a0 = math.degrees(math.atan2(BODY[-1][1] - TOWER[1], BODY[-1][0] - TOWER[0]))
    R0 = math.hypot(BODY[-1][1] - TOWER[1], BODY[-1][0] - TOWER[0])
    n = 34
    for k in range(n + 1):
        t = k / n
        a = math.radians(a0 + 660 * t)
        r = 3.9 * (1 - t) ** 0.8 + 0.25
        q = lerp(R0, 5.3 + r * 0.9, t * 5) if t < 0.2 else 5.3 + r * 0.9
        z = 16.5 - 5.5 * smooth(0, 0.16, t) + 19.5 * smooth(0.12, 1.0, t)
        out.append((Vector((TOWER[0] + q * math.cos(a), TOWER[1] + q * math.sin(a), z)), r))
    return out


BLINE = body_line()
NB_ = 5 * (len(BODY) - 1)      # how many of its points lie along the wall

CREST_R = [(-72, 7), (-64, 9), (-54, 15), (-44, 24), (-34, 33), (-24, 29), (-12, 41), (2, 35), (14, 47), (28, 60), (40, 65), (50, 56), (60, 45), (68, 40)]
CREST_L = [(-72, 6), (-64, 8), (-50, 17), (-38, 25), (-24, 31), (-12, 28), (2, 36), (16, 42), (28, 52), (40, 66), (50, 62), (60, 47), (68, 40)]


def floor_level(x, y, d_wall):
    """The level of a floor tile."""
    d = math.hypot(x - STAGE[0], y - STAGE[1])
    if (abs(x) < MOUTH + 0.6 and y > 20) or d < STAGE[2]:
        return LS
    dy = math.hypot(x - YARD[0], y - YARD[1])
    if dy < YARD[2] or (abs(x) < 15 and y < -50):
        return L0
    if d < 20.9:
        return L2
    if d < 23.6:
        return L1
    k = noise2(x * 0.13 + 3, y * 0.13 + 8)
    if d_wall < 5.5:
        return L2 if k > 0.42 else L1
    return L1 if k > 0.5 else L0


def cell(x, y, rr):
    """(z0, top, kind) of the column at (x, y): floor, rim, step (walked), rock; None = nothing."""
    ax = abs(x)
    if y < -71.5 or y > 68.5 or y < -68.6 and ax > 14.5:
        return None
    din = side(HALF_IN, ax, y)
    if din < 0 and y < 62:
        d, a = math.hypot(x - STAGE[0], y - STAGE[1]), math.degrees(math.atan2(y - STAGE[1], x - STAGE[0]))
        if (21.6 if y < 0 else 20.9) < d < 24.6 and y < 24 and (-50 < a < 42 or a > 138 or a < -130) and not (-4 < a < 16 and x > 0) and rr.random() < 0.94:
            return -1.5, LS + 1.2 + 2.6 * smooth(-8, 20, y) + rr.choice((-0.4, 0.4, 1.4)) + rr.uniform(-0.2, 0.2), 'rim'
        return -1.0, floor_level(x, y, -din), 'floor'
    dout = side(HALF_OUT, ax, y)
    if dout > 0:
        return None
    t = din / (din - dout)
    if ax < 14.5 and 34 < y < 64:
        return (19.0, 38 + rr.uniform(-2, 2) - 0.3 * ax, 'rock') if y > 58 else None
    if ax < 25 and 27 < y < 43:                       # low beside the cheeks and the eyes
        return -1.5, (7.5 if ax < 19 else 11.0) + rr.uniform(-1.5, 1.5) + max(0.0, y - 36) * 0.5, 'rock'
    if ax < 19 and 27 < y < 59:
        return -1.5, 14 + rr.uniform(-1.5, 1.5), 'rock'
    # the left wall's stair: along the wall's foot from the yard up to a landing beside the head
    if x < 0 and din < 8.0 and -49 < y < 30:
        h = L0 + 9.2 * min(1.0, max(0.0, (y + 45) / 63))
        return -1.5, max(L0, round(h / 0.45) * 0.45), 'step'
    # the right wall's terraces, one jump each
    if x > 0 and din < 12.5 and -43 < y < 21:
        k = noise2(x * 0.12 + 5, y * 0.12)
        h = (3.3, 6.6, 9.9)[min(2, int(din / 4.2))] + (3.3 if k > 0.66 else -3.0 if k < 0.2 and din > 4.2 else 0.0)
        return -1.5, h + rr.uniform(-0.12, 0.12), 'step'
    h = interp(CREST_R if x > 0 else CREST_L, y)
    c, c2 = noise2(x * 0.085 + 31, y * 0.085 + 7), noise2(x * 0.2 + 3, y * 0.2 + 17)
    h = h * (0.76 + 0.46 * c) - (5.0 if h > 25 else 2.0) * round(c2 * 3) / 3
    if t > 0.74:                                      # the outer foot steps down like a scree of columns
        h *= lerp(0.94, 0.36, (t - 0.74) / 0.26) * rr.uniform(0.85, 1.12)
    elif din < 4 and not (x < 0 and y < -44):
        h *= rr.uniform(0.6, 0.95)
    h += rr.uniform(-1.6, 1.6)
    if x < 0 and 28 < y < 42 and din < 9:
        h = max(h, 12.5)
    dt = math.hypot(x - 26.5, y + 61)
    if dt < 7:                                        # the lower tower, right of the way in
        return -1.5, 27 - 2.2 * dt + rr.uniform(-2, 2), 'rock'
    if x < 0 or y > 50:
        dt = math.hypot(x - TOWER[0], y - TOWER[1])
        if dt < 4.6:
            return -1.5, 33.5 - 1.1 * dt + rr.uniform(-1.4, 1.4), 'rock'
        dd, pb, rb = min(((math.hypot(x - p.x, y - p.y), p, r) for p, r in BLINE[:NB_ + 2]), key=lambda q: q[0])
        if dd < rb + 1.0 and dt > 6:                  # under the body: no window between it and the wall
            return -1.5, pb.z - rb * 0.45, 'rock'
        if dd < rb + 5.5 and dt > 8 and y > TOWER[1] + 4:
            return -1.5, pb.z - rb * 0.55 - (dd - rb) * 0.5, 'rock'
        if dt < 11.8:
            return -1.5, 5.6 + rr.uniform(-2.2, 1.8) - max(0.0, dt - 8) * 0.6, 'rock'
        d, p, r = min(((math.hypot(x - p.x, y - p.y), p, r) for p, r in BLINE[:NB_]), key=lambda q: q[0])
        if d < r + 0.6:
            h = p.z - r * (0.62 if d < r * 0.7 else 0.35)
        elif din < side(HALF_IN, abs(p.x), p.y) and d < r + 9:
            h = min(h, p.z + (r * 0.75 if rr.random() < 0.13 else -r * rr.uniform(0.15, 0.6)))
    return -1.5, max(3.0, h), 'rock'


CELLS = {}
CORN = {}
ASHY, HOT = set(), {}
NB = [(1, 0), (0, 1), (-1, 1), (-1, 0), (0, -1), (1, -1)]


def hexpos(q, s):
    return HEX * math.sqrt(3) * (q + s / 2), HEX * 1.5 * s


def ideal(q, s, k):
    x, y = hexpos(q, s)
    return x + HEX * math.cos(math.radians(60 * k - 30)), y + HEX * math.sin(math.radians(60 * k - 30))


def ckey(q, s, k):
    x, y = ideal(q, s, k)
    return round(x / HEX * 20), round(y / HEX * 20)


def corner(q, s, k):
    """Shared corner of the honeycomb, pushed off its place so no two columns are alike."""
    key = ckey(q, s, k)
    for dx in (-1, 0, 1):
        for dy in (-1, 0, 1):
            if (key[0] + dx, key[1] + dy) in CORN:
                return (key[0] + dx, key[1] + dy), CORN[(key[0] + dx, key[1] + dy)]
    rr = random.Random(key[0] * 7919 + key[1])
    x, y = ideal(q, s, k)
    CORN[key] = (x + rr.uniform(-0.38, 0.38), y + rr.uniform(-0.38, 0.38))
    return key, CORN[key]


def kind(c):
    return CELLS[c][2] if c in CELLS else None


def drift(x, y):
    """Ash blown against the walls: how high it lies over the tiles."""
    d = -side(HALF_IN, abs(x), y)
    if y > 24 or d < -1 or math.hypot(x, y - 7.5) < 24:
        return 0.0
    return max(0.0, 1.0 - d / 5.5) * (0.35 + 1.0 * noise2(x * 0.16 + 40, y * 0.16))


# the way the beast drags itself: out of the jaw over the stage, across the yard, to the gate
DRAG = [(0, 34), (3, 22), (8.5, 11), (7, 0), (-3, -9), (-11.5, -18), (-11, -29), (-1, -37), (9, -44), (9, -54), (2, -66)]


def drag(x, y):
    best = 1e9
    for (ax, ay), (bx, by) in zip(DRAG, DRAG[1:]):
        dx, dy = bx - ax, by - ay
        t = max(0.0, min(1.0, ((x - ax) * dx + (y - ay) * dy) / (dx * dx + dy * dy)))
        best = min(best, math.hypot(x - ax - t * dx, y - ay - t * dy))
    return best


def tone(rr):
    return rr.choice(('bazalt', 'bazalt', 'bazalt2', 'bazalt3', 'bazalt2'))


def cracks(corners):
    """Glowing joints: walks along the honeycomb's edges from the walls' foot. -> {edge: True}"""
    graph = {}
    for (q, s), c in CELLS.items():
        if c[2] == 'floor':
            for k in range(6):
                a, b = corners[q, s, k][0], corners[q, s, (k + 1) % 6][0]
                if kind((q + NB[k][0], s + NB[k][1])) == 'floor':
                    graph.setdefault(a, set()).add(b)
                    graph.setdefault(b, set()).add(a)
    rr = random.Random(77)
    for (x, y), (dx, dy), n in (((34, -24), (-1, -0.25), 15), ((29, -44), (-0.8, 0.5), 9), ((-36, -26), (1, -0.5), 13), ((-24, -52), (0.7, 0.7), 8), ((25, -12), (-1, 0.15), 12),
                                ((-26, -8), (1, -0.35), 12), ((-33, 14), (0.7, -1), 9), ((9.5, 25), (-0.3, -1), 8), ((-9, 27), (-0.4, -1), 7), ((6, -61), (-0.4, 1), 7), ((31, 4), (-0.4, -1), 8)):
        at = min(graph, key=lambda c: (CORN[c][0] - x) ** 2 + (CORN[c][1] - y) ** 2)
        last = None
        for i in range(n):
            opts = [c for c in graph[at] if c != last and frozenset((at, c)) not in HOT]
            if not opts:
                break
            nx = max(opts, key=lambda c: (CORN[c][0] - CORN[at][0]) * dx + (CORN[c][1] - CORN[at][1]) * dy + rr.uniform(-1.3, 1.3))
            HOT[frozenset((at, nx))] = min(1.0, 0.45 + 0.8 * (1 - i / n))
            last, at = at, nx


def columns():
    global G
    for q in range(-40, 41):
        for s in range(-24, 24):
            x, y = hexpos(q, s)
            c = cell(x, y, random.Random(q * 1009 + s * 9176 + 5))
            if c:
                CELLS[(q, s)] = c
    C = {(q, s, k): corner(q, s, k) for q, s in CELLS for k in range(6)}
    cracks(C)
    hotc = {c for e in HOT for c in e}
    for (q, s), (z0, z1, knd) in CELLS.items():
        if knd != 'floor' or any(C[q, s, k][0] in hotc for k in range(6)):
            continue
        x, y = hexpos(q, s)
        d, dy = -side(HALF_IN, abs(x), y), math.hypot(x - YARD[0], y - YARD[1])
        n = noise2(x * 0.075 + 60, y * 0.075 + 12)
        lim = 0.32 if d < 4 else 0.38 if d < 9 else 0.5
        g, r = drag(x, y), math.hypot(x - STAGE[0], y - STAGE[1])
        step = STAGE[2] - 2.5 < r < 23.8 and y < 20
        if y < 24 and not step and g > 2.4 and (n > lim or g < 5.6 and noise2(x * 0.3 + 9, y * 0.3) > 0.3):
            ASHY.add((q, s))
        if y < -62 or y > 40:
            ASHY.add((q, s))
    # the height of the ground at every corner of the honeycomb: the joints' bottom, the ash's face
    low = {}
    for (q, s), (z0, z1, knd) in CELLS.items():
        for k in range(6):
            key, (cx, cy) = C[q, s, k]
            if key in low:
                continue
            three = [(q, s), (q + NB[k - 1][0], s + NB[k - 1][1]), (q + NB[k][0], s + NB[k][1])]
            fl = [c for c in three if kind(c) == 'floor']
            if not fl:
                continue
            if any(c not in CELLS for c in three):
                low[key] = -0.7
            elif all(c in ASHY for c in fl):
                low[key] = sum(CELLS[c][1] for c in fl) / len(fl) + 0.06 + drift(cx, cy)
            else:
                low[key] = min(CELLS[c][1] for c in fl) - 0.17
    tops = {}
    for (q, s), (z0, z1, knd) in sorted(CELLS.items()):
        x, y = hexpos(q, s)
        rr = random.Random(q * 31 + s * 7717 + 9)
        keys, P = zip(*(C[q, s, k] for k in range(6)))
        mid = (sum(p[0] for p in P) / 6, sum(p[1] for p in P) / 6)
        if knd == 'floor':
            G = 'dno'
            if (q, s) in ASHY:
                top = z1 + 0.1 + drift(x, y)
                tops[q, s] = top - 0.03
                n = noise2(x * 0.2, y * 0.2 + 30)
                m = 'popiol3' if n > 0.6 else 'popiol2' if n < 0.33 else 'popiol'
                for k in range(6):
                    tri(m, (*mid, top), (*P[k], low[keys[k]]), (*P[(k + 1) % 6], low[keys[(k + 1) % 6]]))
                continue
            tops[q, s] = z1
            n = noise2(x * 0.11 + 7, y * 0.11 + 3) + rr.uniform(-0.2, 0.2)
            m = 'plyta3' if n > 0.70 else 'plyta2' if n < 0.38 else 'plyta'
            r = math.hypot(x - STAGE[0], y - STAGE[1])
            if y > -20 and z1 in (L1, L2) and r < 23.8 and y < 20:
                m = 'plyta' if z1 == L2 else 'plyta3'            # the two steps
            elif STAGE[2] - 4.2 < r < STAGE[2] and y < 22:
                m = 'stopien' if rr.random() < 0.7 else 'szczyt_p'    # the stage's worn, pale edge
            elif drag(x, y) < 2.4:
                m = 'plyta_s'
            elif r < STAGE[2]:
                m = 'plyta3' if n > 0.4 else 'plyta'
            dz = rr.uniform(-0.05, 0.05)
            ins = []
            for k in range(6):
                hot = any(frozenset((keys[k], keys[j % 6])) in HOT for j in (k - 1, k + 1))
                f = 0.40 if hot else 0.24 + rr.uniform(-0.05, 0.08)
                v = Vector((mid[0] - P[k][0], mid[1] - P[k][1]))
                v = v.normalized() * f
                ins.append(Vector((P[k][0] + v.x, P[k][1] + v.y, z1 + dz)))
            poly(m, ins)
            for k in range(6):
                j = (k + 1) % 6
                a, b = Vector((*P[k], low[keys[k]])), Vector((*P[j], low[keys[j]]))
                e = frozenset((keys[k], keys[j]))
                if e in HOT and a.z > -0.4 and b.z > -0.4:
                    w = 0.62 * HOT[e]
                    a1, b1 = a.lerp(ins[k], w), b.lerp(ins[j], w)
                    poly('spoina', [a1, b1, ins[j], ins[k]])
                    poly('zar', [a, b, b1, a1])
                else:
                    poly('spoina', [a, b, ins[j], ins[k]])
            continue
        G = {'step': 'tarasy', 'rim': 'tarasy'}.get(knd) or ('kolumny_l' if x < -12 else 'kolumny_p' if x > 12 else 'kolumny_tyl')
        tilt = (0, 0) if knd == 'step' else (rr.uniform(-0.26, 0.26), rr.uniform(-0.26, 0.26))
        top = [z1 + (px - mid[0]) * tilt[0] + (py - mid[1]) * tilt[1] for px, py in P]
        tops[q, s] = z1
        t0 = tone(rr)
        if knd == 'step':
            mt = 'stopien' if rr.random() < 0.6 else 'szczyt_p'
        else:
            mt = 'szczyt_p' if rr.random() < 0.3 else 'szczyt'
        near = knd == 'rim' or knd == 'step' and (z1 < 5 or x < 0)
        ring = [Vector((P[k][0], P[k][1], top[k])) for k in range(6)]
        if near:                                       # worn edges where one walks beside them
            ins = [p + (Vector((mid[0], mid[1], p.z)) - p).normalized() * 0.3 for p in ring]
            ring = [p - Vector((0, 0, 0.22)) for p in ring]
            poly(mt, ins)
            for k in range(6):
                poly('szczyt', [ring[k], ring[(k + 1) % 6], ins[(k + 1) % 6], ins[k]])
        else:
            poly(mt, ring)
        if z0 > 0:
            poly('bazalt3', [Vector((P[k][0], P[k][1], z0)) for k in reversed(range(6))])
        for k in range(6):
            j = (k + 1) % 6
            A, B = P[k], P[j]
            nq = (q + NB[k][0], s + NB[k][1])
            hi0, hi1 = ring[k].z, ring[j].z
            if nq not in CELLS:
                b0 = b1 = z0
            elif kind(nq) == 'floor':
                b0, b1 = low.get(keys[k], 0) - 0.05, low.get(keys[j], 0) - 0.05
            else:
                n0, n1, nk = CELLS[nq]
                if n0 > z0 + 1:
                    b0 = b1 = z0
                else:
                    b0 = b1 = max(z0, n1 - (0.3 if nk == 'step' else 1.35))
            if b0 >= hi0 and b1 >= hi1:
                continue
            b0, b1 = min(b0, hi0 - 0.01), min(b1, hi1 - 0.01)
            m = t0
            if not near and hi0 - b0 > 15 and side(HALF_IN, abs(mid[0]), mid[1]) < 10:             # a cross joint: the upper part a shade off
                f = rr.uniform(0.35, 0.7)
                m2 = rr.choice(('bazalt', 'bazalt2', 'bazalt3'))
                z_, y_ = lerp(b0, hi0, f), lerp(b1, hi1, f)
                poly(m, [(A[0], A[1], b0), (B[0], B[1], b1), (B[0], B[1], y_), (A[0], A[1], z_)])
                poly(m2, [(A[0], A[1], z_), (B[0], B[1], y_), (B[0], B[1], hi1), (A[0], A[1], hi0)])
            else:
                poly(m, [(A[0], A[1], b0), (B[0], B[1], b1), (B[0], B[1], hi1), (A[0], A[1], hi0)])
    solid_cells(tops)


def solid_cells(tops):
    """The honeycomb as boxes: one flat base under the whole floor, then runs of like height along the rows."""
    w = HEX * math.sqrt(3) / 2
    rows = {}
    for (q, s), z in tops.items():
        rows.setdefault(s, []).append((hexpos(q, s)[0], z, CELLS[q, s]))
    base = []
    for s, row in sorted(rows.items()):
        y = hexpos(0, s)[1]
        x0, x1 = min(r[0] for r in row) - w, max(r[0] for r in row) + w
        if base and abs(base[-1][0] - x0) < 3.2 and abs(base[-1][1] - x1) < 3.2:
            base[-1][3] = y + 0.75 * HEX
            base[-1][0], base[-1][1] = max(base[-1][0], x0), min(base[-1][1], x1)
        else:
            base.append([x0, x1, y - 0.75 * HEX, y + 0.75 * HEX])
        row.sort()
        run = None
        for x, z, (z0, z1, knd) in row + [(1e9, 0, (0, 0, None))]:
            big = z > 13
            if run and x - run[1] < 2.2 * w and z0 == run[4] and ((big and run[5] and abs(z - run[2]) < 6) or (not big and not run[5] and abs(z - run[3]) < (0.12 if z < 11 else 0.8))):
                run[1] = x
                run[6].append(z)
                run[2] = sum(run[6]) / len(run[6])
                continue
            if run and run[2] > L0 + 0.12:
                sbox(run[0] - w, run[1] + w, y - 0.75 * HEX, y + 0.75 * HEX, run[4] if run[4] > 0 else -1.0, run[2] if run[5] else run[3])
            run = [x, x, z, z, z0, big, [z]]
    for x0, x1, y0, y1 in base:
        sbox(x0, x1, y0, y1, -1.0, L0)


def ground_top(x, y):
    """The highest column top under (x, y)."""
    s = y / (HEX * 1.5)
    q = x / (HEX * math.sqrt(3)) - s / 2
    best, bd = None, 9e9
    for qi in range(math.floor(q) - 1, math.floor(q) + 3):
        for si in range(math.floor(s) - 1, math.floor(s) + 3):
            px, py = hexpos(qi, si)
            d = (px - x) ** 2 + (py - y) ** 2
            if d < bd:
                bd, best = d, (qi, si)
    c = CELLS.get(best)
    return c[1] if c else 0.0


def prism(c, h, rot, r=1.9, seed=0, m='bazalt2'):
    """A loose basalt column (leaning, fallen or broken off)."""
    rr = random.Random(seed)
    M = mtx(c, rot)
    pts = []
    for k in range(6):
        a = math.radians(60 * k + 30)
        q = r * rr.uniform(0.86, 1.1)
        pts += [(q * math.cos(a), q * math.sin(a), 0), (q * math.cos(a), q * math.sin(a), h + rr.uniform(-0.6, 0.6) * min(1, h / 4))]
    hull(m, pts, M)


def fallen():
    """Fallen columns and blocks at the walls' foot, off the yard and the ways."""
    global G
    G = 'zwaly'
    for i, (x, y, L, rz, sc) in enumerate(((27.5, -47.5, 10, 0.55, 1.0), (32.5, -28.5, 8, 1.35, 1.0), (-30.0, -43.0, 9, 2.2, 1.0))):
        z = floor_level(x, y, 9) - 0.15
        with place((x, y, z + 1.45 * sc), rz=rz):
            prism((-L / 2, 0, 0), L, (0, math.pi / 2, 0), 1.75 * sc, 340 + i, ('bazalt2', 'bazalt')[i % 2])
            prism((L / 2 + 1.3, 0.8, -0.1), 2.6, (0.2, math.pi / 2, 0.35), 1.6 * sc, 360 + i, 'bazalt2')
        c, s = math.cos(rz), math.sin(rz)
        sline((x - c * L / 2, y - s * L / 2), (x + c * (L / 2 + 0.4), y + s * (L / 2 + 0.4)), 1.5 * sc, -0.5, z + 2.9 * sc)
        ex, ey = x + c * (L / 2 + 1.3) - s * 0.8, y + s * (L / 2 + 1.3) + c * 0.8          # the piece broken off its end, turned
        sline((ex, ey), (ex + 2.6 * math.cos(rz + 0.35), ey + 2.6 * math.sin(rz + 0.35)), 1.45 * sc, -0.5, z + 2.8 * sc)
    rr = random.Random(17)
    for i in range(26):
        k = rr.randrange(1, 10)
        (ax, ay), (bx, by) = HALF_IN[k], HALF_IN[k + 1]
        t, sg = rr.random(), rr.choice((-1, 1))
        d = rr.uniform(0.8, 3.4)
        L = math.hypot(bx - ax, by - ay)
        x, y = ax + (bx - ax) * t - (by - ay) / L * d, ay + (by - ay) * t + (bx - ax) / L * d
        x *= sg
        if y > 26 or (x < 0 and -50 < y < -38):
            continue
        s = rr.uniform(0.4, 1.1)
        rock(rr.choice(('bazalt', 'bazalt2', 'gruz3')), (x, y, floor_level(x, y, 2) + s * 0.25), (s, s * rr.uniform(0.7, 1.1), s * 0.75), 400 + i, 9, 0.4)


# ---------------------------------------------------------------- the serpent's head over the lair, its body on the wall
HEAD = (0.0, 10.0, 0.95)
# from the nape in the cliff to the snout: (y, half width, roof z, brow z, lip z, palate z)
SK = [(47, 16.0, 36.0, 31.5, 16.0, 18.0), (42, 17.8, 38.0, 33.5, 15.0, 17.5), (36, 18.2, 37.4, 33.0, 13.5, 17.0), (31, 16.4, 34.0, 30.0, 12.8, 16.6),
      (26, 13.8, 29.0, 25.0, 12.9, 16.2), (21, 11.8, 25.4, 21.8, 13.2, 15.8), (17, 9.4, 22.8, 19.6, 13.8, 15.6), (14.2, 6.0, 20.0, 17.6, 14.4, 15.4)]


def roof(x, y):
    """The skull's upper face."""
    y = max(14.2, min(47, y))
    a, b = next((p, q) for p, q in zip(SK, SK[1:]) if q[0] <= y <= p[0])
    t = (a[0] - y) / (a[0] - b[0])
    w, zr, zb, zl = (a[i] + (b[i] - a[i]) * t for i in (1, 2, 3, 4))
    return interp([(0, zr), (0.34, zr - 0.5), (0.72, zb + 0.6), (0.98, zb + (zl - zb) * 0.33)], min(0.98, abs(x) / w)), w


def head():
    global G
    G = 'glowa_weza'
    rr = random.Random(71)
    with place(HEAD):
        rings = []
        for y, w, zr, zb, zl, zp in SK:
            half = [(0.0, zr), (0.34 * w, zr - 0.5), (0.72 * w, zb + 0.6), (0.98 * w, lerp(zb, zl, 0.33)), (1.0 * w, lerp(zb, zl, 0.68)), (0.93 * w, zl), (0.72 * w, zl + 0.6), (0.42 * w, zp)]
            rings.append([Vector((x, y, z)) for x, z in half] + [Vector((-x, y, z)) for x, z in reversed(half[1:])])
        n = len(rings[0])
        for i in range(len(rings) - 1):
            for j in range(n):
                k = (j + 1) % n
                m = 'glowa2' if 5 <= j <= 9 else ('glowa', 'glowa3')[(i + min(j, n - 1 - j)) % 2] if j in (3, 4, 10, 11) else 'glowa2'
                tri(m, rings[i][j], rings[i + 1][k], rings[i][k])
                tri(m, rings[i][j], rings[i + 1][j], rings[i + 1][k])
        c = sum(rings[-1], Vector()) / n + Vector((0, -0.9, 0))
        for j in range(n):
            tri('glowa', rings[-1][(j + 1) % n], rings[-1][j], c)
        for j in range(n):
            k = (j + 1) % n
            tri('glowa2', rings[0][j], rings[0][k], Vector((0, 47.5, 26)))
        # clear rows of shields from the snout to the nape, each lapping over the one behind it, a keel on every middle one
        ys = [16.2 + 0.0 * k for k in range(1)]
        while ys[-1] < 45.5:
            ys.append(ys[-1] + 2.35 + 0.045 * (ys[-1] - 16))
        for row, y in enumerate(ys):
            w = roof(0, y)[1]
            size = 2.35 + 0.045 * (y - 16)
            cnt = max(3, int(round(1.52 * w / (size * 1.02))))
            if (cnt + row) % 2:
                cnt += 1
            for k in range(cnt):
                x = (k - (cnt - 1) / 2) * 1.52 * w / cnt
                if abs(x) > 0.62 * w and 20 < y < 33:      # the brow lies there
                    continue
                z = roof(x, y)[0]
                e = 0.4
                nx = Vector((e * 2, 0, roof(x + e, y)[0] - roof(x - e, y)[0])).normalized()
                ny = Vector((0, 1.6, roof(x, y + 0.8)[0] - roof(x, y - 0.8)[0])).normalized()
                nz = nx.cross(ny).normalized()
                hs, hl = 0.52 * 1.52 * w / cnt, size * 0.62
                p = Vector((x, y, z))
                mid = abs(x) < 0.3 * w / 2
                F = [(-0.92, 0.9, 0.0), (0.92, 0.9, 0.0), (1.0, -0.3, 0.42), (-1.0, -0.3, 0.42), (0.0, -1.25, 0.62), (0, 0.2, 0.85 if mid else 0.6), (0, 0.9, 0.2), (0.0, 0.0, -0.7)]
                hull('luska' if row % 2 else 'glowa3', [p + nx * a * hs + ny * b * hl + nz * (d * (size / 3.0)) for a, b, d in F])
        # the shield over the snout, the lip's plates
        hull('luska', [(-3.0, 12.8, 19.6), (3.0, 12.8, 19.6), (0, 14.6, 22.4), (-3.8, 13.8, 16.2), (3.8, 13.8, 16.2), (0, 11.9, 17.6), (0, 13.4, 14.5), (0, 16.8, 18.0)])
        for sx in (-1, 1):
            lip = [(5.6, 13.6, 15.4), (9.2, 16.4, 15.0), (11.8, 20.9, 14.5), (14.0, 26.0, 14.2), (16.6, 31.0, 14.2), (18.3, 36.4, 14.9), (18.0, 42.0, 16.2)]
            for k, (a, b) in enumerate(zip(lip, lip[1:])):
                a, b = Vector((sx * a[0], a[1], a[2])), Vector((sx * b[0], b[1], b[2]))
                o = Vector((sx * 0.75, -0.35, 0))
                hull('glowa3' if k % 2 else 'luska', [a.lerp(b, t) + o * q + Vector((0, 0, z)) for t, q, z in ((0.03, 1, -1.0), (0.97, 1, -1.0), (0.06, 0.9, 1.3), (0.94, 0.9, 1.3), (0.5, 1.8, 0.2), (0.1, -1, -0.8), (0.9, -1, -0.8),
                                                                                                                (0.1, -1, 0.9), (0.9, -1, 0.9))])
            # the brow: a heavy ridge in three plates over the eye, a horn at its end
            for k, (p, q, h, t) in enumerate((((9.6, 20.6, 25.0), (13.8, 24.6, 28.4), 1.3, 1.6), ((12.4, 23.6, 27.8), (17.2, 29.6, 31.4), 1.8, 2.2), ((15.6, 28.6, 31.0), (18.4, 35.0, 33.4), 1.7, 2.3))):
                a, b = Vector((sx * p[0], p[1], p[2])), Vector((sx * q[0], q[1], q[2]))
                d = (b - a).normalized()
                o = d.cross(Vector((0, 0, 1))).normalized() * sx
                hull(('luska', 'glowa3', 'luska')[k], [a + o * t * f + Vector((0, 0, h * g)) for f, g in ((1, 0), (0.5, 1), (-1.2, 0.8), (-1.2, -0.8), (0.4, -0.9))] + [b + o * t * f + Vector((0, 0, h * g)) for f, g in ((1.1, 0.1), (0.5, 1.2), (-1.2, 1), (-1.2, -0.8), (0.4, -0.9))])
            n_ = Vector((sx * 0.80, -0.60, 0.02)).normalized()         # the way the eye looks
            t_ = Vector((sx * 0.60, 0.80, 0.26)).normalized()
            u_ = n_.cross(t_) * (-1 if n_.cross(t_).z < 0 else 1)
            o_ = Vector((sx * 14.6, 23.9, 24.0))
            hull('mrok', [o_ + t_ * a_ + u_ * b_ + n_ * d_ for a_, b_ in ((-4.3, -0.9), (-1.6, 2.1), (2.2, 2.5), (4.4, 1.1), (1.9, -2.3), (-1.5, -2.2)) for d_ in (-2.6, 0.15)])
            hull('zielen', [o_ + t_ * a_ + u_ * b_ + n_ * d_ for a_, b_, d_ in ((-3.5, -0.6, 0.1), (-1.5, 1.4, 0.35), (1.6, 1.75, 0.35), (3.5, 0.8, 0.1), (1.6, -1.45, 0.35), (-1.4, -1.5, 0.35), (0, 0, 0.85))])
            hull('mrok', [o_ + t_ * a_ + u_ * b_ + n_ * d_ for a_, b_ in ((0.05, 1.95), (0.5, 0.1), (0.05, -1.75), (-0.4, 0.1)) for d_ in (0.0, 1.08)])
            hull('glowa3', [o_ + t_ * a_ + u_ * b_ + n_ * d_ for a_, b_ in ((-4.4, -1.4), (-1.5, -2.5), (2.0, -2.7), (4.6, 0.4), (2.2, -3.6), (-1.8, -3.5)) for d_ in (-1.5, 0.75)])     # the lower lid
            hull('mrok', [(sx * 3.4, 13.7, 18.3), (sx * 5.4, 14.8, 19.0), (sx * 4.8, 14.4, 17.3), (sx * 4.2, 17.2, 18.0)])
            # fangs: two great ones and a row of small teeth (pale limestone, dry)
            for x, y, z, L, r, dy in ((8.9, 19.0, 14.4, 9.4, 1.6, 2.6), (11.6, 25.0, 13.6, 4.6, 0.85, 0.8), (13.6, 29.2, 13.4, 3.8, 0.8, 0.6), (15.0, 33.6, 13.8, 3.2, 0.7, 0.4), (5.0, 15.6, 14.8, 3.0, 0.6, 0.6)):
                tube('kiel', [(sx * x, y, z + 0.8), (sx * (x + 0.15), y - 0.5, z - L * 0.3), (sx * (x + 0.05), y - 0.2 + dy * 0.1, z - L * 0.65), (sx * (x - 0.3), y + dy * 0.55, z - L)], [r, r * 0.85, r * 0.55, 0.06], 5)
            # the crown: horns behind the brow, swept back
            for k, (x, y, z, L, r) in enumerate(((3.4, 34.5, 36.0, 16.0, 1.9), (9.0, 35.5, 35.0, 14.0, 1.9), (14.2, 36.4, 32.4, 11.5, 1.8), (17.2, 38.6, 27.6, 9.0, 1.6))):
                tube('kiel_c' if k % 2 else 'glowa3', [(sx * x, y, z - 1.5), (sx * (x + 0.8 + k), y + 1.0, z + L * 0.38), (sx * (x + 1.3 + k * 1.8), y + 4.0, z + L * 0.72), (sx * (x + 1.2 + k * 2.2), y + 8.5, z + L)], [r, r * 0.78, r * 0.48, 0.08], 6)
            # cheeks down to the ground: the jaw's hinge; the lower jaw along the floor with its teeth
            for k, (y, x, zt) in enumerate(((41, 17.4, 17.5), (36, 17.2, 14.5), (31.4, 16.4, 10.4), (27, 15.2, 6.6), (22.8, 14.0, 4.2), (18.8, 12.6, 3.0))):
                hull(('glowa2', 'glowa', 'glowa3')[k % 3], [(sx * (x + dx), y + dy, z) for dx, dy, z in ((-3.2, -2.7, -2), (-3.2, 2.7, -2), (2.2, 2.7, -2), (2.2, -2.7, -2), (-2.4, -2.2, zt * 0.9), (-2.2, 2.5, zt), (0.9, 2.3, zt * 0.84), (0.8, -2.1, zt * 0.7))])
                sbox(sx * x - 2.4 - 0.5 * sx, sx * x + 2.4 - 0.5 * sx, y + HEAD[1] - 2.6, y + HEAD[1] + 2.6, -0.5, zt * 0.85 + HEAD[2])
            for k, (y, x, z, L) in enumerate(((31.0, 13.9, 9.4, 3.0), (26.6, 12.8, 5.8, 2.8), (22.4, 11.7, 3.6, 2.6), (18.4, 10.6, 2.4, 3.4))):
                tube('kiel', [(sx * x, y, z - 0.8), (sx * (x - 0.1), y - 0.1, z + L * 0.5), (sx * (x - 0.6), y + 0.4, z + L)], [0.75, 0.5, 0.05], 5)
        # the tongue: out over the sill, forked, its tips curled up
        T_ = [(0.6, 46, 1.0), (-0.9, 40, 0.8), (-0.6, 34, 0.72), (0.9, 28.5, 0.75), (0.8, 23.6, 0.72)]
        for a, b, h_ in zip(T_, T_[1:], (3.2, 2.8, 2.4, 2.0)):
            sline((a[0], a[1] + HEAD[1]), (b[0], b[1] + HEAD[1]), h_ * 0.85, -0.5, a[2] + HEAD[2] + 0.38)
        tube('jezyk', T_, [(3.4, 0.5), (3.0, 0.5), (2.6, 0.48), (2.2, 0.46), (1.9, 0.44)], 8)
        for sx in (-1, 1):
            tube('jezyk', [(0.8 + sx * 0.7, 24.2, 0.72), (0.8 + sx * 1.9, 21.4, 0.7), (0.8 + sx * 3.0, 19.0, 0.75), (0.8 + sx * 3.3, 16.8, 1.5), (0.8 + sx * 2.9, 15.6, 2.9)], [(1.1, 0.42), (0.95, 0.38), (0.7, 0.32), (0.45, 0.26), 0.05], 6)
    hy, hz = HEAD[1], HEAD[2]
    for sx in (-1, 1):
        sline((0.8 + sx * 0.8, 34.0), (0.8 + sx * 3.1, 28.4), 0.7, -0.5, 2.3)
        scyl(0.8 + sx * 3.2, 26.6, 0.7, -0.5, 3.6)
    for a, b in zip(SK, SK[1:]):
        w = min(a[1], b[1])
        sbox(-w, w, b[0] + hy, a[0] + hy, min(a[4], b[4]) + hz + 0.4, (a[3] + b[3]) / 2 + hz)
    for sx in (-1, 1):
        scyl(sx * 8.9, 29.2, 1.15, 6.4, 16.5)
    # the throat: walls run into the dark, green crystals and a dim glow at the back
    G = 'gardziel'
    for sx in (-1, 1):
        for y0, y1 in ((36, 43), (43, 50), (50, 57), (57, 67)):
            o = 0.35 * ((y0 // 7) % 2)
            hull('bazalt3' if (y0 // 7) % 2 else 'bazalt', [(sx * x, y, z) for x, z in ((11.5 + o, -1), (11.9 + o, 8), (10.6 + o, 19.2), (14.8, -1), (14.8, 19.2)) for y in (y0, y1)])
        sbox(sx * 13.3 - 1.7, sx * 13.3 + 1.7, 36, 67, -1.0, 19.0)
    hull('mrok', [(x, y, z) for x in (-12.4, 12.4) for y in (62.4, 66.6) for z in (-1, 20)])
    hull('bazalt3', [(x, y, z) for x in (-14.6, 14.6) for y in (55.5, 66.8) for z in (18.2, 21)])
    sbox(-13, 13, 62.4, 66, -1.0, 20.0)
    sbox(-14, 14, 56, 66, 18.2, 38.0)
    for i, (x, y, s, rz) in enumerate(((-9.4, 52, 1.1, 0.4), (-8.0, 59.4, 1.7, 1.2), (8.6, 57, 1.5, 2.2), (9.6, 48.6, 0.9, 3.0), (3.4, 60.8, 1.3, 0.8))):
        for k in range(3):
            a = rz + k * 2.1
            limb('zielen' if k == 0 else 'zielen2', (x + math.cos(a) * 0.5 * s, y + math.sin(a) * 0.5 * s, LS - 0.3),
                 (x + math.cos(a) * 1.3 * s, y + math.sin(a) * 1.3 * s, LS + (3.4 - k * 0.8) * s), 0.5 * s, 0.0, 5)
        rock('bazalt3', (x, y, LS + 0.2), (1.5 * s, 1.3 * s, 0.8 * s), 500 + i, 9, 0.3)
        scyl(x, y, 1.0 * s, 0, LS + 2.2 * s)
    LIGHTS.append(((0, 57.5, 7.5), 2300, (0.36, 1.0, 0.48)))
    LIGHTS.append(((0, 50, 10), 900, (0.36, 1.0, 0.48)))


def body():
    """The stone serpent on the wall: scales in two shades like a net, spines down its back, the tail round the tower."""
    global G
    G = 'cialo'
    P, rad = [p for p, _ in BLINE], [r for _, r in BLINE]
    n = 9

    def pick(i, j):
        if j in (0, 1, 2, 3):                          # rows of scales on the back, darker plates under it
            return ('luska2', 'luska', 'luska2', 'glowa3')[i % 4]
        return 'glowa' if i % 2 else 'glowa2'
    tube('glowa3', P, rad, n, saw=0.07, pick=pick, scales=True)
    for i in range(3, len(P) - 6, 2):
        d = (P[i + 1] - P[i - 1]).normalized()
        if i < NB_:
            u = (Vector((0, 0, 1)) - d * d.z).normalized()
        else:
            u = Vector((P[i].x - TOWER[0], P[i].y - TOWER[1], 0)).normalized() * 0.75 + Vector((0, 0, 0.65))
        r = rad[i]
        s = d.cross(u).normalized()
        b, h = P[i] + u * r * 0.86, r * (0.62 if i < NB_ else 0.8)
        hull('kiel_c', [b + d * r * 0.42, b - d * r * 0.42, b + s * r * 0.16, b - s * r * 0.16, b + u * h + d * r * 0.55])
    for i in range(0, len(P) - 4, 3):
        a, b = P[i], P[min(i + 3, len(P) - 1)]
        r = min(rad[i], rad[min(i + 3, len(P) - 1)])
        sline((a.x, a.y), (b.x, b.y), r * 0.85, min(a.z, b.z) - r * 0.8, max(a.z, b.z) + r * 0.7)


# ---------------------------------------------------------------- sulphur, thorns
VENTS = []


def vent(x, y, s, seed):
    """A sulphur vent: a low crusted cone with a dark throat, yellow-green terraces of crust round it."""
    rr = random.Random(seed)
    z0 = floor_level(x, y, 3) - 0.1
    VENTS.append((x, y, z0 + 1.7 * s))
    n = 9
    with place((x, y, z0)):
        for k, (r, z, m) in enumerate(((3.9, 0.3, 'siarka2'), (2.9, 0.55, 'siarka'), (2.1, 0.85, 'siarka3'))):
            hull(m, [(r * s * math.cos(a) * q, r * s * math.sin(a) * q, zz) for a in [2 * math.pi * j / n + k for j in range(n)] for q in [rr.uniform(0.78, 1.12)] for zz in (0.0, z * s)])
        hull('gruz', [(1.7 * s * math.cos(a) * rr.uniform(0.9, 1.1), 1.7 * s * math.sin(a), 0.3) for a in [j * 0.9 for j in range(7)]] + [(0.95 * s * math.cos(a), 0.95 * s * math.sin(a), s * rr.uniform(1.4, 1.8)) for a in [j * 0.9 + 0.4 for j in range(7)]])
        hull('siarka3', [(1.12 * s * math.cos(a), 1.12 * s * math.sin(a), s * z) for a in [j * 0.9 + 0.2 for j in range(7)] for z in (1.6, 1.62)])
        cyl('mrok', (0, 0, 1.5 * s), 0.68 * s, 0.28 * s, 7)
        for k in range(5):
            a, d, q = rr.uniform(0, 6.28), rr.uniform(3.6, 5.0) * s, rr.uniform(0.3, 0.7) * s
            rock(('siarka', 'siarka2', 'siarka3')[k % 3], (d * math.cos(a), d * math.sin(a), 0.25), (q, q * 0.8, q * 0.6), seed * 9 + k, 8, 0.3)
    scyl(x, y, 1.6 * s, 0, z0 + 1.6 * s)
    scyl(x, y, 3.3 * s, 0, z0 + 0.4 * s)


def sulphur():
    global G
    G = 'siarka'
    for i, (x, y, s) in enumerate(((32.8, -36.4, 1.1), (-33.6, -20.0, 1.15))):
        vent(x, y, s, 700 + i)


def thorn(x, y, s, seed, z=0.0):
    """A dead thorn bush: arching bare canes with long spines."""
    rr = random.Random(seed)
    for k in range(6):
        a = 6.28 * k / 6 + rr.uniform(-0.4, 0.4)
        L = rr.uniform(2.2, 3.6) * s
        up = rr.uniform(1.6, 3.0) * s
        p0 = Vector((x, y, z - 0.2))
        p1 = p0 + Vector((math.cos(a) * L * 0.45, math.sin(a) * L * 0.45, up))
        p2 = p0 + Vector((math.cos(a) * L, math.sin(a) * L, up * 0.75))
        limb('ciern' if k % 2 else 'ciern2', p0, p1, 0.2 * s, 0.13 * s, 3)
        limb('ciern2' if k % 2 else 'ciern', p1, p2, 0.13 * s, 0.0, 3)
        q = p0.lerp(p1, 0.6)
        limb('ciern2', q, q + Vector((math.cos(a + 1.4) * 0.8 * s, math.sin(a + 1.4) * 0.8 * s, 0.5 * s)), 0.08 * s, 0.0, 3)


def thorns():
    global G
    G = 'ciernie'
    for i, (x, y, s) in enumerate(((-35.0, -34, 1.2), (35.0, -31, 1.2), (-34.6, 23, 1.1))):
        thorn(x, y, s, 800 + i, floor_level(x, y, 2) + 0.2)


# ---------------------------------------------------------------- the nest and the shed skin
NEST = (28.6, 13.6)


def egg(c, h, rot, seed):
    """A mottled egg: a tapered ellipsoid, dark blotches where a few seeded points are near."""
    rr = random.Random(seed)
    M = mtx(c, rot)
    n, k = 9, 7
    r = h * 0.36
    spots = [(rr.uniform(0, 6.28), rr.uniform(-0.75, 0.95), rr.uniform(0.3, 0.55)) for _ in range(9)]
    rows = []
    for i in range(k + 1):
        t = -1 + 2 * i / k
        q = math.sqrt(max(0.0, 1 - t * t)) * (1 - 0.16 * t)
        rows.append([M @ Vector((r * q * math.cos(2 * math.pi * (j + 0.5 * (i % 2)) / n), r * q * math.sin(2 * math.pi * (j + 0.5 * (i % 2)) / n), h * 0.5 * (t + 1))) for j in range(n)])

    def mm(i, j):
        t = -1 + 2 * (i + 0.5) / k
        a = 2 * math.pi * (j + 0.5) / n
        for sa, st, sr in spots:
            d = math.hypot(math.cos(a) - math.cos(sa), math.sin(a) - math.sin(sa)) * math.sqrt(max(0.05, 1 - t * t))
            if d * d + (t - st) ** 2 < sr * sr:
                return 'jajo_c'
        return 'jajo_j' if rr.random() < 0.22 else 'jajo'
    for i in range(k):
        for j in range(n):
            a, b, c_, d = rows[i][j], rows[i][(j + 1) % n], rows[i + 1][(j + 1) % n], rows[i + 1][j]
            m_ = mm(i, j)
            if i:
                tri(m_, a, b, c_)
            if i < k - 1:
                tri(m_, a, c_, d)
            elif i == k - 1:
                pass


def nest():
    global G
    G = 'gniazdo'
    x0, y0 = NEST
    rr = random.Random(91)
    z0 = L1
    cyl('gruz3', (x0, y0, z0 - 0.6), 5.6, 1.2, 12, 5.0)
    for lay, (r, z, s, cnt) in enumerate(((6.8, 0.5, 1.6, 15), (6.0, 1.6, 1.6, 13), (5.4, 2.5, 1.0, 11))):
        for i in range(cnt):
            a = 2 * math.pi * (i + 0.5 * lay) / cnt + rr.uniform(-0.08, 0.08)
            dip = 0.55 if abs((math.degrees(a) - 205 + 180) % 360 - 180) < 36 else 1.0
            if dip < 1 and lay == 2:
                continue
            q = s * rr.uniform(0.85, 1.2)
            m = rr.choice(('gruz', 'gruz2', 'gruz3', 'gruz', 'bazalt2')) if rr.random() < 0.86 else 'posag2'
            hull(m, [(px * q * rr.uniform(0.75, 1.05), py * q * rr.uniform(0.6, 0.95), pz * q * rr.uniform(0.6, 0.9)) for px in (-1, 1) for py in (-1, 1) for pz in (-1, 1)],
                 mtx((x0 + r * math.cos(a), y0 + r * math.sin(a), z0 + z * dip), (rr.uniform(-0.4, 0.4), rr.uniform(-0.4, 0.4), a + math.pi / 2)))
    for i in range(12):
        a = 2 * math.pi * i / 12 + 0.1
        low = abs((math.degrees(a) - 205 + 180) % 360 - 180) < 36
        c, s = math.cos(a), math.sin(a)
        for r, h, k in ((7.3, 1.05, 2.1), (5.9, 1.1, 2.3 if low else 3.2)):
            SOLIDS.append(('box', (x0 + r * c - h, x0 + r * c + h), (y0 + r * s - 1.95, y0 + r * s + 1.95), (-0.5, z0 + k), math.degrees(a)))
    scyl(x0, y0, 5.2, -0.5, z0 + 0.6)
    G = 'jaja'
    for i, (dx, dy, h, rx, ry) in enumerate(((0.4, 0.5, 6.2, 0.08, -0.05), (-2.7, 1.6, 5.2, -0.12, -0.25), (2.7, 2.2, 5.4, -0.2, 0.2), (2.6, -1.7, 4.8, 0.2, 0.28), (-1.3, -2.5, 4.6, 0.32, -0.1))):
        egg((x0 + dx, y0 + dy, z0 + 0.35), h, (rx, ry, i * 1.1), 950 + i)
        mid = mtx((x0 + dx, y0 + dy, z0 + 0.35), (rx, ry, i * 1.1)) @ Vector((0, 0, h * 0.55))      # (they lean)
        scyl(mid.x, mid.y, h * 0.37, 0, z0 + 0.62 * h)
        scyl(mid.x, mid.y, h * 0.24, 0, z0 + 0.97 * h)


def sheds():
    """The great shed skin: hung over the crest of the right wall, down the terraces, sagging from edge to edge, the empty
    mask of the head on the floor by the nest. A closed, crumpled tube with rings of belly plates and a net on its back."""
    global G
    G = 'wylinka'
    plan = [(60, -11), (57, -10.6), (54, -10), (51.6, -9), (50.0, -6.5), (49.0, -3), (46.6, -0.4), (43.6, -1.4), (42.2, -4.6), (42.0, -8.5), (40.4, -12), (37, -14.4), (33.4, -14.6), (30.4, -12.4), (28.4, -9.0), (27.6, -5.4)]
    dense = []
    for a, b in zip(plan, plan[1:]):
        k = max(1, int(math.hypot(b[0] - a[0], b[1] - a[1]) / 0.5))
        dense += [(a[0] + (b[0] - a[0]) * i / k, a[1] + (b[1] - a[1]) * i / k) for i in range(k)]
    dense.append(plan[-1])
    top = [max(ground_top(x + dx, y + dy) for dx, dy in ((0, 0), (1.6, 0), (-1.6, 0), (0, 1.6), (0, -1.6))) for x, y in dense]
    hang = []                                           # the taut line over the steps: no steeper than it must be
    for i, z in enumerate(top):
        hang.append(max(top[j] - 6.0 * abs(i - j) * 0.5 for j in range(len(top))))
    line = [Vector((x, y, z)) for (x, y), z in zip(dense, hang)]
    pts, acc = [line[0]], 0.0
    for a, b in zip(line, line[1:]):
        L = (b - a).length
        t = 1.6 - acc
        while t <= L:
            pts.append(a.lerp(b, t / L))
            t += 1.6
        acc = L - (t - 1.6)
    n = len(pts)
    for _ in range(3):
        pts = [pts[0]] + [Vector(((pts[i - 1].x + pts[i].x * 2 + pts[i + 1].x) / 4, (pts[i - 1].y + pts[i].y * 2 + pts[i + 1].y) / 4, max(pts[i].z, (pts[i - 1].z + pts[i].z * 2 + pts[i + 1].z) / 4))) for i in range(1, n - 1)] + [pts[-1]]
    rr = random.Random(4)
    m = 10
    rows, size = [], []
    for i, p in enumerate(pts):
        d = (pts[min(i + 1, n - 1)] - pts[max(i - 1, 0)]).normalized()
        h = Vector((d.x, d.y, 0)).normalized()
        s = Vector((h.y, -h.x, 0))
        u = s.cross(d).normalized()
        t = i / (n - 1)
        left = (n - 1 - i) * 1.6                       # studs to the mask's snout
        w = 3.3 * (0.75 + 0.25 * min(1, t * 3))
        steep = abs(d.z)
        hh = w * lerp(0.5, 0.3, steep)
        if left < 11:                                   # the mask: neck, jowls, snout
            w = interp([(0, 0.9), (1.6, 1.9), (3.2, 2.2), (4.8, 3.0), (6.4, 3.9), (8.0, 3.5), (9.6, 2.3), (11, 2.6)], left)
            hh = interp([(0, 0.7), (1.6, 1.3), (3.2, 1.6), (4.8, 2.5), (6.4, 2.5), (8.0, 2.0), (9.6, 1.3), (11, 1.3)], left)
        size.append((w, hh))
        rib = 1.0 + (0.07 if i % 2 else -0.04)
        crum = 0.05 * math.sin(i * 1.9) * min(1, max(0, left - 9) / 4)
        ring = []
        for j in range(m):
            a = 2 * math.pi * (j + 0.5 + 0.5 * (i % 2)) / m
            cx, cz = math.cos(a), math.sin(a)
            lift = max(-0.12, cz) if left > 11 else cz * (1 if cz > 0 else 0.25)
            fold = 1 + 0.16 * math.sin(j * 2.2 + i * 0.4) * (1 if left > 11 else 0.0)
            ring.append(p + s * (w * rib * cx * (1 + crum) * (1 + 0.4 * (fold - 1))) + u * (hh * rib * lift * fold + 0.35))
        rows.append(ring)
    # (their sides run against the way: turned round for the faces)
    scaled_faces([[r[(m - 1 - j - (i % 2)) % m] for j in range(m)] for i, r in enumerate(rows)],
                 lambda i, j: ('wylinka2', 'wylinka', 'wylinka3', 'wylinka')[i % 4] if 5 <= j <= 8 else ('wylinka', 'wylinka3')[i % 2])
    c = sum(rows[-1], Vector()) / m
    for j in range(m):
        tri('wylinka2', c, rows[-1][(j + 1) % m], rows[-1][j])
    # the torn end over the crest: jagged lips, the hollow seen inside
    d = (pts[0] - pts[1]).normalized()
    c = sum(rows[0], Vector()) / m
    inner = [q.lerp(c, 0.12) for q in rows[0]]
    for j in range(m):
        k = (j + 1) % m
        lip = (rows[0][j] + rows[0][k]) / 2 + d * rr.uniform(0.8, 2.2)
        tri('wylinka', rows[0][j], rows[0][k], lip)
        tri('wylinka2', inner[k], inner[j], lip)
        tri('mrok', inner[j], inner[k], c - d * 1.5)
    # the mask's empty eyes
    i = n - 1 - round(4.6 / 1.6)
    for sg in (-1, 1):
        j = 1 if sg > 0 else 3
        q = (rows[i][j] + rows[i][j + 1 if sg < 0 else j - 1]) / 2
        o = sum(rows[i], Vector()) / m
        v = (q - o).normalized()
        a = (pts[i + 1] - pts[i - 1]).normalized()
        b = v.cross(a)
        hull('wylinka_c', [q + a * 0.75 * math.cos(k) + b * 0.45 * math.sin(k) + v * e for k in (0, 1.05, 2.1, 3.14, 4.2, 5.25) for e in (-0.4, 0.14)])
    for i in range(n - 1):                              # solid wherever one can reach it: ring by ring, as wide as drawn
        a, b = pts[i], pts[i + 1]
        L = math.hypot(b.x - a.x, b.y - a.y)
        if a.z < 16 and L > 0.3:
            e = Vector((b.x - a.x, b.y - a.y, 0)) / L
            s = Vector((e.y, -e.x, 0))
            across = [(q - (a + b) / 2).dot(s) for q in rows[i] + rows[i + 1]]
            mid = (a + b) / 2 + s * (max(across) + min(across)) / 2
            top_ = (max(q.z for q in rows[i]) + max(q.z for q in rows[i + 1])) / 2 - 0.35
            sline(tuple(mid - e * (L / 2 + 0.3))[:2], tuple(mid + e * (L / 2 + 0.3))[:2], (max(across) - min(across)) * 0.46, -0.5, top_)


# ---------------------------------------------------------------- the petrified: three champions, a broken one, a wyvern
FIGLIST = []


def ring_at(c, sx, fy, rx, ry, n, zig=0.0):
    return [c + sx * (rx * (1 + (zig if j % 2 else -zig)) * math.cos(2 * math.pi * (j + 0.5) / n)) + fy * (ry * (1 + (zig if j % 2 else -zig)) * math.sin(2 * math.pi * (j + 0.5) / n)) for j in range(n)]


def skin_rings(mats, rows, caps=(True, True)):
    """Faces between rings (each ccw seen from the end they run to)."""
    n = len(rows[0])
    for i in range(len(rows) - 1):
        for j in range(n):
            k = (j + 1) % n
            m = mats[i] if isinstance(mats, (list, tuple)) else mats
            tri(m, rows[i][j], rows[i][k], rows[i + 1][k])
            tri(m, rows[i][j], rows[i + 1][k], rows[i + 1][j])
    m0, m1 = (mats[0], mats[-1]) if isinstance(mats, (list, tuple)) else (mats, mats)
    for e, on, m in ((0, caps[0], m0), (-1, caps[1], m1)):
        if on:
            c = sum(rows[e], Vector()) / n
            for j in range(n):
                k = (j + 1) % n
                tri(m, c, rows[e][k], rows[e][j]) if e == 0 else tri(m, c, rows[e][j], rows[e][k])


def champion(c, rz, s, J, helm='crest', cloak=None, skip=(), seed=0):
    """A warrior turned to stone. J: joints (x right, y back, z up, facing -Y): hip, chest, head, knee / foot / elb / hand
    L, R, look; plate armour, pleated skirt, helmet, a cloak of folds."""
    with place(c, rz=rz), scaled(s):
        V = {k: Vector(v) for k, v in J.items()}
        hip, ch, hd = V['hip'], V['chest'], V['head']
        up = (ch - hip).normalized()
        sh = V.get('sh', Vector((1, 0, 0)))
        sh = (sh - up * sh.dot(up)).normalized()
        hs = V.get('hs', Vector((1, 0, 0)))
        hs = (hs - up * hs.dot(up)).normalized()
        L = (ch - hip).length

        def at(t, rx, ry, zig=0.0, off=0.0):
            x = hs.lerp(sh, min(1, max(0, t))).normalized()
            y = up.cross(x)
            return ring_at(hip + up * L * t + y * off, x, y, rx, ry, 8, zig)
        if 'torso' not in skip:
            # the cuirass: ribs, a cut under the breast, the breastplate, the gorget
            skin_rings(['posag2', 'posag', 'posag', 'posag', 'posag', 'posag3', 'posag2', 'posag2'],
                       [at(-0.1, 0.5, 0.36), at(0.1, 0.5, 0.37), at(0.22, 0.45, 0.33), at(0.48, 0.55, 0.40), at(0.54, 0.64, 0.46, off=-0.02), at(0.86, 0.74, 0.5, off=-0.03), at(1.04, 0.56, 0.38), at(1.1, 0.36, 0.31), at(1.24, 0.29, 0.28)])
            skin_rings('posag3', [at(0.1, 0.55, 0.42), at(0.13, 0.58, 0.45), at(0.22, 0.56, 0.43), at(0.25, 0.5, 0.38)])
            y = up.cross(sh)
            q = hip + up * L * 0.72 - y * 0.46          # the keel of the breastplate
            hull('posag3', [q + sh * dx + up * dz - y * dy for dx, dz, dy in ((-0.17, 0.26, 0), (0.17, 0.26, 0), (0, -0.3, 0), (0, 0.1, 0.12), (-0.22, 0, -0.06), (0.22, 0, -0.06), (0, 0, -0.2))])
        if 'legs' not in skip:
            # the skirt of straps
            kn = (V['kneeL'] + V['kneeR']) / 2
            low = hip.lerp(kn, 0.62)
            skin_rings(['posag2', 'posag'], [ring_at(hip + up * 0.12, hs, up.cross(hs), 0.52, 0.4, 12), ring_at(hip.lerp(low, 0.45), hs, up.cross(hs), 0.70, 0.60, 12, 0.05),
                                              ring_at(low, hs, up.cross(hs), 0.82, 0.78 + 0.25 * abs(V['kneeL'].y - V['kneeR'].y) / 2, 12, 0.09)][::-1])
        for S_, a in (('L', -1), ('R', 1)):
            if 'legs' not in skip:
                h0, k_, f_ = hip + hs * a * 0.3 - up * 0.1, V['knee' + S_], V['foot' + S_]
                d = V.get('toe' + S_, Vector((0, -1, 0))).normalized()
                an = f_ + Vector((0, 0, 0.3))
                tube('posag', [h0, h0.lerp(k_, 0.4), h0.lerp(k_, 0.85), k_], [0.3, 0.33, 0.25, 0.22], 6)
                back = -d * 0.09
                tube('posag2', [k_ + Vector((0, 0, 0.06)), k_.lerp(an, 0.12), k_.lerp(an, 0.4) + back, k_.lerp(an, 0.85), an - Vector((0, 0, 0.12))], [0.25, 0.27, 0.29, 0.2, 0.22], 6)
                fw = (k_ - h0).cross(an - k_).cross(k_ - an)
                fw = -fw.normalized() if fw.length > 0.05 else d
                if fw.dot(d) < 0:
                    fw = -fw
                hull('posag3', [k_ + fw * e + Vector((x, 0, z)) for e, x, z in ((0.3, 0, 0.0), (0.2, 0.17, 0.05), (0.2, -0.17, 0.05), (0.2, 0, 0.28), (0.22, 0, -0.26), (-0.05, 0.2, 0), (-0.05, -0.2, 0))])
                q = d.cross(Vector((0, 0, 1)))
                n_ = Vector((0, 0, 1))
                hull('posag2', [f_ + d * t + q * b * w + n_ * z for t, w, z in ((-0.26, 0.17, 0), (0.25, 0.22, 0), (0.62, 0.14, 0), (0.6, 0.12, 0.14), (0.2, 0.17, 0.34), (-0.24, 0.16, 0.34)) for b in (-1, 1)])
            if 'arm' + S_ not in skip:
                s0 = ch + sh * a * 0.8 + up * 0.02
                e_, h_ = V['elb' + S_], V['hand' + S_]
                tube('posag', [s0, s0.lerp(e_, 0.35), s0.lerp(e_, 0.8), e_], [0.24, 0.25, 0.18, 0.17], 6)
                tube('posag3', [e_.lerp(s0, 0.06), e_.lerp(h_, 0.25), e_.lerp(h_, 0.85), h_], [0.2, 0.22, 0.15, 0.13], 6)
                blob('posag', h_ + (h_ - e_).normalized() * 0.1, (0.19, 0.19, 0.2), seed + 5 + a, 8)
                # the shoulder's two plates
                o = (s0 - ch).normalized()
                ad = (e_ - s0).normalized()
                for k, (r, z) in enumerate(((0.4, 0.02), (0.33, 0.26))):
                    p = s0 + ad * z
                    hull('posag3' if k == 0 else 'posag2', [p + ad.cross(o).normalized() * r * math.cos(t) * 0.95 + (o * 0.75 - ad * 0.55).normalized() * r * math.sin(t) for t in (0, 0.8, 1.57, 2.34, 3.14)]
                         + [p + ad * 0.24 + ad.cross(o).normalized() * r * math.cos(t) * 1.06 + (o - ad * 0.1).normalized() * r * 1.02 * math.sin(t) for t in (0, 0.8, 1.57, 2.34, 3.14)])
        if 'head' not in skip:
            f = V.get('look', Vector((0, -1, 0))).normalized()
            q = f.cross(Vector((0, 0, 1))).normalized()
            hu = q.cross(f).normalized()

            def h(x, y, z):
                return hd + q * x + f * y + hu * z
            tube('posag', [ch + up * 0.2, hd + hu * 0.12], [0.2, 0.19], 7)
            # the face: brow, nose, cheeks, chin, under the helmet's brim
            hull('posag3', [h(x, y, z) for x, y, z in ((0, 0.42, 0.40), (0.24, 0.3, 0.42), (-0.24, 0.3, 0.42), (0.27, 0.2, 0.18), (-0.27, 0.2, 0.18), (0.12, 0.34, -0.1), (-0.12, 0.34, -0.1), (0.2, -0.2, 0.0), (-0.2, -0.2, 0.0), (0.24, -0.2, 0.5), (-0.24, -0.2, 0.5))])
            hull('posag3', [h(x, y, z) for x, y, z in ((0, 0.4, 0.38), (0.05, 0.4, 0.14), (-0.05, 0.4, 0.14), (0, 0.52, 0.15), (0, 0.3, 0.1), (0, 0.3, 0.38))])
            for a in (-1, 1):
                hull('posag_c', [h(a * x, y, z) for x, y, z in ((0.07, 0.42, 0.32), (0.21, 0.35, 0.34), (0.2, 0.36, 0.25), (0.08, 0.42, 0.24), (0.14, 0.2, 0.3))])
            hull('posag_c', [h(x, y, z) for x, y, z in ((-0.1, 0.4, 0.05), (0.1, 0.4, 0.05), (-0.07, 0.4, -0.03), (0.07, 0.4, -0.03), (0, 0.2, 0.0))])
            skin_rings(['posag2', 'posag', 'posag', 'posag'], [ring_at(h(0, -0.03, z), q, f, rx, ry, 8) for z, rx, ry in ((0.38, 0.42, 0.5), (0.5, 0.41, 0.48), (0.68, 0.37, 0.43), (0.86, 0.24, 0.3), (0.95, 0.08, 0.1))])
            hull('posag2', [h(x, y, z) for x, y, z in ((0.36, -0.1, 0.42), (-0.36, -0.1, 0.42), (0.36, -0.42, 0.42), (-0.36, -0.42, 0.42), (0.3, -0.3, 0.0), (-0.3, -0.3, 0.0), (0.24, -0.55, -0.08), (-0.24, -0.55, -0.08), (0.32, 0.0, 0.2), (-0.32, 0.0, 0.2))])
            for a in (-1, 1):
                hull('posag2', [h(a * x, y, z) for x, y, z in ((0.31, 0.1, 0.42), (0.31, 0.32, 0.42), (0.27, 0.36, 0.05), (0.27, 0.16, -0.06), (0.36, 0.12, 0.4), (0.33, 0.2, 0.0))])
            if helm == 'crest':
                arc = [(0.42, 0.72), (0.3, 1.02), (0.02, 1.26), (-0.32, 1.22), (-0.62, 0.98), (-0.78, 0.6), (-0.8, 0.2)]
                inn = [(0.36, 0.66), (0.24, 0.8), (0.0, 0.92), (-0.26, 0.86), (-0.42, 0.66), (-0.5, 0.42), (-0.52, 0.2)]
                for k in range(len(arc) - 1):
                    hull('posag3' if k % 2 else 'posag2', [h(x, y, z) for x in (-0.09, 0.09) for y, z in (arc[k], arc[k + 1], inn[k], inn[k + 1])])
            elif helm == 'horns':
                for a in (-1, 1):
                    tube('posag3', [h(a * 0.32, -0.05, 0.6), h(a * 0.62, -0.02, 0.72), h(a * 0.78, 0.1, 1.0), h(a * 0.74, 0.22, 1.3)], [0.13, 0.11, 0.07, 0.02], 6)
        if cloak:
            # `cloak` = (dx, dy, z of the hem, its half width): folds falling from the shoulders to the hem
            dx, dy, z, w = cloak
            y = up.cross(sh)
            a0 = ch + up * 0.1 + y * 0.44
            b0 = Vector((hip.x + dx, hip.y + dy, z))
            grid = []
            for i in range(5):
                t = i / 4
                row = []
                for j in range(7):
                    u = j / 3 - 1
                    wd = lerp(0.72, w, t ** 0.8)
                    p = a0.lerp(b0, t) + Vector((0, 0, 0.36 * math.sin(math.pi * t) * (1 if dy > 0.9 else 0.3))) + y * 0.13 * math.sin(2 * math.pi * t)
                    row.append(p + sh * u * wd + y * (0.13 * (0.2 + t) * (1 if j % 2 else -1) - 0.3 * u * u * (1 - 0.6 * t)))
                grid.append(row)
            sheet('posag', grid, 0.11, 'posag2')


def plinth(x, y, r, z, seed, z1=0.45):
    """The stone that crept from the feet over the basalt: a cracked pale crust."""
    rr = random.Random(seed)
    for k in range(4):
        a = 6.28 * k / 4 + rr.uniform(-0.3, 0.3)
        d = r * 0.42 if k else 0
        q = r * (0.72 if k else 0.85)
        h = z1 * (1.0 if k == 0 else rr.uniform(0.94, 1.0))
        c = (x + d * math.cos(a), y + d * math.sin(a))
        hull('posag2' if k % 2 else 'posag_c', [(c[0] + q * math.cos(b) * rr.uniform(0.75, 1.1), c[1] + q * math.sin(b) * rr.uniform(0.75, 1.1), z - 0.25) for b in [j * 1.047 for j in range(6)]]
             + [(c[0] + q * 0.72 * math.cos(b), c[1] + q * 0.72 * math.sin(b), z + h) for b in [j * 1.047 + 0.2 for j in range(6)]])


def jagged(c, r, seed, rot=(0, 0, 0)):
    """A clean break: a pale rough face like snapped masonry."""
    rr = random.Random(seed)
    hull('zlom', [(r * math.cos(a) * rr.uniform(0.8, 1.0), r * 0.75 * math.sin(a) * rr.uniform(0.8, 1.0), z) for a in [k * 0.9 for k in range(7)] for z in (-0.08, rr.uniform(0.05, 0.32))], mtx(c, rot))


def rubble(x, y, n, spread, seed, z=0.3):
    rr = random.Random(seed)
    for i in range(n):
        a, d = rr.uniform(0, 6.28), rr.uniform(0.2, 1) * spread
        q = rr.uniform(0.25, 0.65)
        rock(rr.choice(('posag', 'posag2', 'zlom')), (x + d * math.cos(a), y + d * math.sin(a), z + 0.2 * q), (q, q * 0.8, q * 0.7), seed * 7 + i, 7, 0.4)


def blade(m, a, b, w, t):
    """A sword's blade from the guard a to the point b."""
    a, b = Vector(a), Vector(b)
    d = (b - a).normalized()
    s = d.cross(Vector((0.3, 0.2, 1))).normalized()
    u = s.cross(d)
    hull(m, [a + s * w, a - s * w, a + u * t, a - u * t, a.lerp(b, 0.82) + s * w * 0.8, a.lerp(b, 0.82) - s * w * 0.8, a.lerp(b, 0.82) + u * t, a.lerp(b, 0.82) - u * t, b])


def round_shield(c, n, r):
    """A round shield: rim, dished face, boss."""
    c, n = Vector(c), Vector(n).normalized()
    s = n.cross(Vector((0, 0, 1))).normalized()
    u = s.cross(n)
    rows = [ring_at(c + n * h, s, u, q * r, q * r, 12) for q, h in ((0.92, -0.12), (1.0, -0.06), (1.0, 0.04), (0.88, 0.1), (0.84, 0.04), (0.42, 0.2), (0.32, 0.36), (0.12, 0.46))]
    # ring_at runs s -> u; s x u = n x ... : towards -n or +n, told by the sign
    if s.cross(u).dot(n) < 0:
        rows = [r_[::-1] for r_ in rows]
    skin_rings(['posag2', 'posag3', 'posag3', 'posag2', 'posag', 'posag3', 'posag3'], rows)
    for k in range(6):
        a = math.pi / 6 + k * math.pi / 3
        blob('posag3', c + n * 0.13 + (s * math.cos(a) + u * math.sin(a)) * r * 0.93, (0.07, 0.07, 0.07), k, 6)


def statues():
    global G
    J = dict
    s = 1.75

    def reg(name, x, y, z, r, top, front=2.4, back=2.6):
        FIGLIST.append((name, x, y))
        plinth(x, y, r, z, int(x * 13 + y))
        f = (math.sin(rz), -math.cos(rz))
        sline((x + f[0] * front, y + f[1] * front), (x - f[0] * back, y - f[1] * back), 1.45, -0.5, z + top)
        scyl(x, y, r * 0.95, -0.5, z + 0.35)
    G = 'posagi_ludzie'
    # 1 the shield bearer: braced low behind a great round shield, facing the jaw
    x, y, z, rz = -24.6, -12.6, L0 if floor_level(-24.6, -12.6, 9) == L0 else L1, math.radians(140)
    reg('tarczownik', x, y, z, 3.2, 8.0, 3.4, 2.8)
    p = (x, y, z + 0.42)
    champion(p, rz, s, J(hip=(0, 0.3, 1.95), chest=(0.05, -0.12, 3.3), head=(0.1, -0.42, 3.75), kneeL=(-0.55, -1.0, 1.5), footL=(-0.6, -1.2, 0), kneeR=(0.55, 0.65, 0.95), footR=(0.65, 1.7, 0), toeR=(0.35, -1, 0),
                         sh=(1, 0.35, 0), elbL=(-1.1, -0.95, 3.1), handL=(-0.55, -1.35, 3.2), elbR=(1.25, 0.6, 2.65), handR=(1.7, 0.2, 1.95), look=(-0.1, -1, 0.35)), cloak=(-0.2, 1.7, 0.35, 1.05), seed=10)
    with place(p, rz=rz), scaled(s):
        round_shield((-0.55, -1.72, 3.15), (-0.12, -1, 0.42), 1.3)
        blade('posag3', (1.75, 0.05, 1.85), (2.5, -1.6, 0.9), 0.13, 0.05)
        limb('posag2', (1.66, 0.33, 2.02), (1.76, 0.02, 1.85), 0.08, 0.08, 6)
        blob('posag2', (1.77, 0.0, 1.85), (0.22, 0.22, 0.1), 12, 8)
    # 2 the swordsman: the blade swung high over the shoulder, striding at the jaw, the cloak thrown back
    x, y, z, rz = 21.0, -7.2, L1, math.radians(207)
    reg('miecznik', x, y, z, 3.2, 9.0, 2.7, 3.2)
    p = (x, y, z + 0.42)
    champion(p, rz, s, J(hip=(0, 0.05, 2.35), chest=(-0.08, -0.25, 3.75), head=(-0.1, -0.42, 4.25), kneeL=(-0.42, -1.0, 1.75), footL=(-0.45, -1.35, 0), kneeR=(0.42, 0.6, 1.2), footR=(0.5, 1.6, 0), toeR=(0.3, -1, 0),
                         sh=(1, -0.3, 0.12), elbL=(-1.35, -0.85, 3.7), handL=(-1.0, -1.65, 4.1), elbR=(1.15, 0.2, 4.55), handR=(0.75, 0.45, 5.45), look=(-0.05, -1, 0.3)), helm='horns', cloak=(0.5, 2.0, 0.9, 1.2), seed=20)
    with place(p, rz=rz), scaled(s):
        blade('posag3', (0.72, 0.62, 5.6), (0.35, 2.55, 7.35), 0.17, 0.06)
        limb('posag2', (0.78, 0.3, 5.3), (0.72, 0.62, 5.6), 0.09, 0.09, 6)
        blob('posag2', (0.72, 0.63, 5.6), (0.26, 0.2, 0.16), 13, 8)
    # 3 the spearman giving ground by the yard's side, the spear levelled at the stage
    x, y, z, rz = -29.0, -31.0, L1, math.radians(215)
    reg('włócznik', x, y, z, 3.2, 8.4, 2.6, 2.6)
    p = (x, y, z + 0.42)
    champion(p, rz, s, J(hip=(0, 0.2, 2.2), chest=(0.05, 0.12, 3.6), head=(0.0, -0.08, 4.1), kneeL=(-0.5, -0.8, 1.55), footL=(-0.55, -1.35, 0), kneeR=(0.5, 0.75, 1.2), footR=(0.6, 1.65, 0), toeR=(0.6, -1, 0),
                         sh=(1, 0.5, 0), elbL=(-0.85, -0.95, 2.95), handL=(-0.2, -1.6, 3.15), elbR=(1.15, 0.7, 2.7), handR=(0.75, 0.1, 2.35), look=(-0.2, -1, 0.15)), seed=30, cloak=(0.1, 0.95, 0.5, 0.95))
    with place(p, rz=rz), scaled(s):
        a, b = Vector((1.55, 1.5, 1.7)), Vector((-1.35, -3.6, 4.2))
        limb('posag2', a, b, 0.085, 0.085, 6)
        d = (b - a).normalized()
        q = d.cross(Vector((0, 0, 1))).normalized()
        hull('posag3', [b - d * 0.1 + q * 0.09, b - d * 0.1 - q * 0.09, b + d * 0.35 + q * 0.24, b + d * 0.35 - q * 0.24, b + d * 1.2, b + d * 0.3 + Vector((0, 0, 0.09)), b + d * 0.3 - Vector((0, 0, 0.09))])
    # 4 broken: the legs still stand, the upper half has fallen like a column's drum
    G = 'posagi_zwalone'
    x, y, z, rz = 27.4, -46.0 + 5.5, L1, 2.6
    FIGLIST.append(('złamany', x, y))
    plinth(x, y, 2.8, z, 88)
    sline((x + math.sin(rz) * 1.9, y - math.cos(rz) * 1.9), (x - math.sin(rz) * 2.6, y + math.cos(rz) * 2.6), 1.5, -0.5, z + 5.2)
    p = (x, y, z + 0.42)
    B = J(hip=(0, 0.1, 2.35), chest=(0, 0, 3.75), head=(0, 0, 4.2), kneeL=(-0.42, -0.75, 1.6), footL=(-0.45, -1.0, 0), kneeR=(0.42, 0.55, 1.25), footR=(0.5, 1.4, 0))
    champion(p, rz, s, B, skip=('torso', 'head', 'armL', 'armR'), seed=80)
    with place(p, rz=rz), scaled(s):
        hull('posag', [(a * 0.5, b * 0.36 + 0.1, zz) for a in (-1, 1) for b in (-1, 1) for zz in (2.2, 2.62)])
        jagged((0, 0.1, 2.64), 0.56, 81)
    x2, y2 = x - 4.6, y + 1.2
    with place((x2, y2, L0 + 0.95), rz=0.9, rx=math.radians(78)), scaled(s):
        champion((0, 0, 0), 0, 1.0, J(hip=(0, 0, 0), chest=(0, 0, 1.4), head=(0, 0, 1.85), elbL=(-1.15, -0.25, 0.75), handL=(-0.7, -0.75, 1.4), elbR=(1.1, 0.1, 0.55), handR=(1.25, -0.15, -0.4), kneeL=(0, 0, 0), kneeR=(0, 0, 0), footL=(0, 0, 0), footR=(0, 0, 0)), skip=('legs',), seed=85)
        jagged((0, 0, -0.16), 0.55, 82, (math.pi, 0, 0))
    a = 0.9 + math.pi / 2
    dd = (-math.sin(0.9), math.cos(0.9))
    # (the bust lies along its own up: from the break towards the head)
    sline((x2 + dd[0] * 0.4, y2 + dd[1] * 0.4), (x2 - dd[0] * 4.4, y2 - dd[1] * 4.4), 1.6, -0.5, L0 + 1.9)
    rubble(x - 2.0, y - 1.4, 8, 2.6, 83, L0)
    wyvern()


def membrane(fingers, thick, sag, seed):
    """The skin between a wing's fingers: fingers = polylines from the wrist out, the free edge scalloped."""
    for k in range(len(fingers) - 1):
        A, B = [Vector(p) for p in fingers[k]], [Vector(p) for p in fingers[k + 1]]
        n = len(A)
        grid = []
        for i in range(n):
            row = []
            for j in range(4):
                t = j / 3
                p = A[i].lerp(B[i], t)
                e = math.sin(math.pi * t)
                base = A[0].lerp(B[0], t)
                p = p.lerp(base, 0.16 * e * (i / (n - 1)) ** 2) + Vector(sag) * e * (i / (n - 1))
                row.append(p)
            grid.append(row)
        sheet('posag' if k % 2 else 'posag2', grid, thick, 'posag2')


WYVERN = (-29.2, 9.6, 0.58)      # its place left of the stage and its turn


def wyvern():
    """A wyvern caught as it rose from the floor: one wing lifted, the other a crutch on the ground, the neck thrown back."""
    global G
    G = 'posag_wywerny'
    x, y, rz = WYVERN
    z = L1
    FIGLIST.append(('wywerna', x, y))
    plinth(x, y, 5.2, z, 97, 0.5)
    with place((x, y, z + 0.4), rz=rz):
        # body and neck in one line, facing -Y
        spine = [(0, 6.2, 4.2), (0, 4.2, 5.0), (0, 1.8, 6.4), (0, -0.8, 8.2), (0, -2.6, 10.2), (-0.5, -3.2, 12.4), (-1.0, -2.6, 14.6), (-0.4, -2.7, 16.6), (0.9, -3.8, 18.0)]
        rad = [(1.1, 1.1), (1.9, 1.8), (2.4, 2.3), (2.5, 2.7), (1.8, 2.1), (1.25, 1.45), (1.0, 1.15), (0.9, 1.0), (0.85, 0.85)]
        dense, rd = [], []
        for i in range(len(spine) - 1):
            for t in (0, 0.5):
                dense.append(Vector(spine[i]).lerp(Vector(spine[i + 1]), t))
                rd.append((lerp(rad[i][0], rad[i + 1][0], t), lerp(rad[i][1], rad[i + 1][1], t)))
        dense.append(Vector(spine[-1]))
        rd.append(rad[-1])
        tube('posag', dense, rd, 9, up=(0, 1, 0.5), saw=0.06, pick=lambda i, j: ('posag2' if (i // 2 + j) % 2 else 'posag') if j < 5 else ('posag3' if i % 2 else 'posag'))
        for i in range(2, len(dense) - 1):              # the spines along the back
            d = (dense[i + 1] - dense[i - 1]).normalized()
            u = Vector((0, d.z, -d.y)) if d.z > 0 else Vector((0, 0, 1))
            u = u.normalized()
            if u.y < 0:
                u = -u
            b, r = dense[i] + u * rd[i][1] * 0.9, rd[i][1]
            hull('posag3', [b + d * 0.5, b - d * 0.5, b + Vector((0.16, 0, 0)), b - Vector((0.16, 0, 0)), b + u * (0.5 + 0.35 * r) + d * 0.3])
        # the tail over the floor, a barb at its end
        tail = [(0, 5.4, 4.4), (0.4, 8.0, 3.0), (1.6, 10.4, 1.5), (4.0, 12.0, 0.7), (6.8, 11.6, 0.55), (8.6, 9.6, 0.8), (9.0, 7.4, 1.6)]
        tube('posag2', tail, [1.2, 1.0, 0.8, 0.6, 0.45, 0.32, 0.2], 7, saw=0.05)
        hull('posag3', [(9.0, 7.6, 1.3), (9.0, 7.0, 1.4), (9.7, 6.6, 1.9), (8.3, 6.5, 2.0), (9.0, 5.2, 2.6), (9.0, 7.0, 2.1)])
        # the head: jaws open, horns, brows
        hx, hy, hz = 0.9, -4.4, 18.2
        with place((hx, hy, hz), rz=0.75, rx=0.2):
            hull('posag', [(a * w, q, h) for a in (-1, 1) for w, q, h in ((0.9, 0.7, -0.5), (0.95, 0.5, 0.7), (0.62, -1.6, 0.62), (0.7, -1.4, 0.0), (0.3, -3.3, 0.35), (0.32, -3.2, -0.05), (0.85, 0.4, -0.1))])
            hull('posag2', [(a * w, q, h) for a in (-1, 1) for w, q, h in ((0.8, 0.6, -0.55), (0.75, 0.2, -1.0), (0.5, -1.4, -1.35), (0.24, -2.7, -1.75), (0.26, -2.75, -1.45), (0.6, -0.8, -0.75))])
            for a in (-1, 1):
                hull('posag3', [(a * p, q, h) for p, q, h in ((0.5, -1.2, 0.6), (0.95, -0.9, 0.5), (1.05, 0.4, 0.95), (0.55, 0.5, 1.15), (0.8, -0.3, 0.3))])
                hull('posag_c', [(a * p, q, h) for p, q, h in ((0.72, -1.05, 0.45), (0.95, -0.35, 0.5), (0.92, -0.4, 0.2), (0.74, -0.95, 0.2), (0.5, -0.6, 0.35))])
                tube('posag3', [(a * 0.6, 0.4, 0.8), (a * 1.0, 1.7, 1.3), (a * 1.15, 3.0, 1.2), (a * 1.0, 4.0, 1.9)], [0.36, 0.28, 0.18, 0.04], 6)
                for q, h, L in ((-3.0, 0.05, 0.75), (-2.3, 0.05, 0.5), (-1.7, 0.02, 0.5)):
                    limb('zlom', (a * 0.27 + a * (q + 3) * 0.2, q, h + 0.1), (a * 0.27 + a * (q + 3) * 0.2, q - 0.1, h - L), 0.13, 0.0, 4)
                    limb('zlom', (a * 0.22 + a * (q + 3) * 0.2, q + 0.4, -1.55 + (q + 3) * 0.25), (a * 0.22 + a * (q + 3) * 0.2, q + 0.4, -1.0 + (q + 3) * 0.2), 0.11, 0.0, 4)
        # the hind legs with their claws
        for a, k_, f_ in ((-1, (-3.2, 0.6, 3.2), (-3.0, 2.6, 0.9)), (1, (3.4, 1.0, 3.0), (3.1, 3.2, 0.9))):
            h0 = Vector((a * 1.7, 2.8, 5.6))
            k_, f_ = Vector(k_), Vector(f_)
            toe = f_ + Vector((a * 0.2, -1.6, -0.75))
            tube('posag', [h0, h0.lerp(k_, 0.45), h0.lerp(k_, 0.85), k_], [1.35, 1.45, 0.9, 0.72], 8)
            tube('posag2', [k_, k_.lerp(f_, 0.4), f_], [0.74, 0.6, 0.42], 7)
            tube('posag2', [f_, f_.lerp(toe, 0.6), toe], [0.42, 0.42, 0.5], 7)
            for b in (-0.75, 0, 0.75):
                tube('posag3', [toe + Vector((b * 0.5, -0.1, 0)), toe + Vector((b * 1.0, -0.9, 0.12)), toe + Vector((b * 1.3, -1.7, -0.12))], [0.3, 0.26, 0.04], 5)
        # the wing lifted (its left), four fingers fanned up and back
        sh = Vector((-2.0, -0.8, 9.2))
        el, wr = Vector((-5.0, 1.8, 12.2)), Vector((-7.4, 2.6, 17.2))
        tube('posag', [sh, sh.lerp(el, 0.5), el, el.lerp(wr, 0.5), wr], [0.95, 0.7, 0.55, 0.42, 0.45], 7)
        limb('posag3', wr, wr + Vector((-0.4, -1.8, 0.9)), 0.28, 0, 5)
        tips = [Vector((-10.4, 4.0, 27.0)), Vector((-15.6, 8.6, 21.0)), Vector((-13.0, 8.6, 14.8)), Vector((-6.6, 7.2, 10.8))]
        fing = []
        for t in tips:
            fing.append([wr.lerp(t, u) + Vector((-1.0, 0.4, 0.9)) * math.sin(math.pi * u) * 0.9 for u in (0, 0.33, 0.66, 1.0)])
        body_edge = [Vector((-1.9, 0.2, 9.0)), Vector((-2.2, 1.6, 8.0)), Vector((-2.2, 3.0, 6.8)), Vector((-1.6, 4.6, 5.6))]
        for f in fing:
            tube('posag3', f, [0.32, 0.26, 0.2, 0.05], 5)
        membrane(fing, 0.2, (0.5, 0.9, -0.3), 1)
        membrane([fing[-1], [el.lerp(body_edge[0], 0.15 + 0.85 * 0)] + body_edge[1:]], 0.2, (0, 0.9, 0), 2)
        # the other wing: the wrist on the floor, the fingers folded back
        sh = Vector((2.0, -0.8, 9.0))
        el, wr = Vector((6.0, 1.2, 8.8)), Vector((8.4, -3.4, 0.9))
        tube('posag', [sh, sh.lerp(el, 0.5), el, el.lerp(wr, 0.5), wr], [0.95, 0.7, 0.58, 0.45, 0.5], 7)
        for b in (-0.8, 0.1, 0.9):
            tube('posag3', [wr + Vector((b * 0.4, 0, -0.3)), wr + Vector((b, -0.9, -0.35)), wr + Vector((b * 1.2, -1.7, -0.8))], [0.3, 0.22, 0.04], 5)
        tips = [Vector((13.2, 4.8, 9.4)), Vector((11.8, 8.4, 5.4)), Vector((8.0, 9.4, 2.6))]
        fing = [[wr.lerp(t, u) + Vector((0.9, 0, 0.8)) * math.sin(math.pi * u) for u in (0, 0.33, 0.66, 1.0)] for t in tips]
        for f in fing:
            tube('posag3', f, [0.32, 0.26, 0.2, 0.05], 5)
        membrane(fing, 0.2, (0.4, 0.8, -0.2), 3)
        membrane([fing[-1], [el.lerp(Vector((2.0, 0.4, 8.6)), 0.1), Vector((2.6, 1.9, 7.6)), Vector((2.4, 3.2, 6.6)), Vector((1.7, 4.6, 5.6))]], 0.2, (0, 0.7, 0), 4)
    # what is solid: legs and body, the propped wing as a wall, the tail
    M = mtx((x, y, z + 0.4), (0, 0, rz))

    def w(px, py):
        q = M @ Vector((px, py, 0))
        return q.x, q.y
    sline(w(0, 5.8), w(0, -3.2), 2.2, 4.4, 13.0)
    for px, k in ((-3.05, 1.45), (3.2, 1.55)):
        sline(w(px, 3.6), w(px, -0.4), k, -0.5, 6.6)
    sline(w(-1.9, -0.8), w(-5.4, 2.0), 0.8, 8.0, 14.0)
    sline(w(8.3, -4.6), w(8.3, -2.2), 1.2, -0.5, 6.0)
    sline(w(8.3, -2.6), w(8.1, 9.0), 1.1, -0.5, 4.8)
    sline(w(9.0, -1.0), w(12.4, 6.0), 0.9, 2.8, 9.5)
    sline(w(2.2, -0.6), w(6.2, 1.2), 0.8, 7.0, 10.4)
    sline(w(0.2, 6.5), w(2.0, 11.0), 1.1, -0.5, 4.6)
    sline(w(1.6, 10.4), w(3.4, 12.4), 1.0, -0.5, 2.8)
    sline(w(2.6, 11.6), w(8.4, 10.4), 0.8, -0.5, 1.7)
    scyl(*w(8.9, 8.0), 0.7, -0.5, 2.6)


# ---------------------------------------------------------------- render-only context
FIGS = [(-3.0, -36.0, 0.2, 0.13), (3.4, -1.5, 2.9, 0.12), (-41.0, 18.0, 1.2, 8.7)]


def basilisk(c, rz, s):
    """A stand-in for the monster (render only, for scale)."""
    with place(c, rz=rz), scaled(s):
        P = [Vector(p) for p in ((0, -3.4, 2.2), (0, -1.6, 1.5), (0, 0.6, 1.5), (0.5, 2.6, 1.1), (1.4, 4.4, 0.8), (1.0, 6.4, 0.5), (0.0, 7.8, 0.3))]
        for i, (r0, r1) in enumerate(((0.75, 1.15), (1.15, 1.25), (1.25, 0.9), (0.9, 0.6), (0.6, 0.35), (0.35, 0.05))):
            limb('c_baz' if i % 2 else 'c_baz2', P[i], P[i + 1], r0, r1, 7)
        hull('c_baz', [(a * 0.7, -3.0, z) for a in (-1, 1) for z in (1.8, 2.8)] + [(a * 0.4, -5.2, z) for a in (-1, 1) for z in (1.75, 2.3)] + [(a * 0.8, -3.9, 2.2) for a in (-1, 1)])
        for a in (-1, 1):
            hull('c_oko', [(a * 0.68, -4.1, 2.55), (a * 0.82, -3.7, 2.6), (a * 0.72, -3.9, 2.8)])
            for y in (-1.4, 1.2):
                limb('c_baz2', (a * 0.9, y, 1.5), (a * 2.0, y - 0.2, 1.3), 0.42, 0.3, 5)
                limb('c_baz2', (a * 2.0, y - 0.2, 1.3), (a * 2.2, y - 0.6, 0.0), 0.3, 0.25, 5)
        for i in range(7):
            y = -2.8 + i * 0.75
            limb('c_baz3', (0, y, 2.4 - 0.05 * i), (0, y + 0.5, 3.5 - 0.12 * i), 0.22, 0, 4)


def context_scene():
    global G
    G = 'ctx'
    rr = random.Random(9)
    poly('c_ash', [(-900, -900, -0.06), (900, -900, -0.06), (900, 900, -0.06), (-900, 900, -0.06)])
    for k in range(30):
        a, d = rr.uniform(0, 6.28), rr.uniform(78, 220)
        if math.sin(a) * d < -118:
            continue
        cyl('c_ash2' if k % 2 else 'c_ash3', (math.cos(a) * d, math.sin(a) * d, -0.4), rr.uniform(8, 24), 0.36 + 0.0012 * k, 9, rr.uniform(6, 18))
    pts = [(0, -61), (1, -80), (0, -100), (0, -122)]
    for i in range(len(pts) - 1):
        (x0, y0), (x1, y1) = pts[i], pts[i + 1]
        poly('c_road', [(x0 - 5, y0, 0.0), (x0 + 5, y0, 0.0), (x1 + 5, y1, 0.0), (x1 - 5, y1, 0.0)])
    poly('c_road', [(-400, -119, 0.01), (-400, -133, 0.01), (400, -133, 0.01), (400, -119, 0.01)])
    # the terraced edge of the map behind the lair
    for k in range(26):
        x = -260 + k * 21
        h = rr.uniform(14, 34)
        y = 118 + 0.0006 * x * x + rr.uniform(-8, 14)
        rock('c_rock' if k % 2 else 'c_rock2', (x, y, h * 0.2), (18, 14, h), 3100 + k, 12, 0.3)
    for k in range(26):
        a, d = rr.uniform(0, 6.28), rr.uniform(92, 190)
        x, y = math.cos(a) * d, math.sin(a) * d
        if y < -50 and abs(x) < 40 or -140 < y < -110 or y > 80:
            continue
        limb('c_dead', (x, y, -0.5), (x + rr.uniform(-1, 1), y + rr.uniform(-1, 1), 10), 0.8, 0.3, 5)
        for j in range(3):
            aa = rr.uniform(0, 6.28)
            limb('c_dead', (x, y, 5 + j * 1.5), (x + 3 * math.cos(aa), y + 3 * math.sin(aa), 8 + j * 1.5), 0.3, 0.05, 4)
    for k in range(20):
        x = -1700 + k * 180 + rr.uniform(-60, 60)
        cyl('c_far' if k % 2 else 'c_far2', (x, 1350 + rr.uniform(-150, 150), -5), rr.uniform(170, 280), rr.uniform(90, 210), 6, 0.0, (0, 0, rr.uniform(0, 3)))
    VX, VY = 640.0, 1500.0
    cyl('c_volc', (VX, VY, -10), 560, 520, 12, 80)
    cyl('c_lava', (VX, VY, 507), 74, 4, 12, 66)
    for k in range(5):
        a = -math.pi / 2 + (k - 2.6) * 0.3
        p0 = Vector((VX + 74 * math.cos(a), VY + 74 * math.sin(a), 506))
        p1 = Vector((VX + 330 * math.cos(a), VY + 330 * math.sin(a), 214 + rr.uniform(-30, 30)))
        beam('c_lava', p0, p1, 4.0, 11.0)
    for x, y, z in VENTS:       # steam over the vents (ParticleEmitter in the game)
        for k in range(5):
            blob('c_para', (x + 0.5 * k + rr.uniform(-0.3, 0.3), y, z + 0.8 + k * 1.7), (0.6 + 0.34 * k, 0.6 + 0.34 * k, 0.6 + 0.3 * k), int(x * 10) + k, 10)
    basilisk((9.0, -8.0, 0.1), 0.6, 1.25)
    basilisk((1.5, 23.0, 0.1), 0.25, 1.7)
    for fx, fy, frz, fz in FIGS:
        with place((fx, fy, fz), rz=frz):
            boxr('c_man', -0.95, -0.05, -0.45, 0.45, 0, 2.0)
            boxr('c_man', 0.05, 0.95, -0.45, 0.45, 0, 2.0)
            boxr('c_man', -0.95, 0.95, -0.48, 0.48, 2.0, 3.9)
            for sx in (-1, 1):
                box('c_man', (sx * 1.35, 0, 2.95), (0.7, 0.8, 1.9))
            box('c_man2', (0, 0, 4.45), (1.0, 1.0, 1.05))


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
    if name in ALPHA:
        p.inputs['Alpha'].default_value = ALPHA[name]
        m.surface_render_method = 'BLENDED'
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
    name = ('bazyl_' if g != 'ctx' else 'ctx_') + g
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
    stops = [(0.0, '#B9826C'), (0.05, '#8A6C7C'), (0.16, '#525474'), (0.4, '#2B2F50'), (1.0, '#15182E')]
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
    sc.view_settings.exposure = float(arg('--exposure', '1.1'))
    setup_world()
    sun = bpy.data.objects.new('sun', bpy.data.lights.new('sun', 'SUN'))
    sun.data.energy = 2.5
    sun.data.color = (1.0, 0.8, 0.66)
    sun.data.angle = 0.05
    sun.rotation_euler = Euler((math.radians(54), 0, math.radians(-30)), 'XYZ')
    sc.collection.objects.link(sun)
    fill = bpy.data.objects.new('fill', bpy.data.lights.new('fill', 'SUN'))
    fill.data.energy = 1.2
    fill.data.color = (0.55, 0.65, 1.0)
    fill.rotation_euler = Euler((math.radians(40), 0, math.radians(150)), 'XYZ')
    sc.collection.objects.link(fill)
    for i, (p, wgt, col) in enumerate(LIGHTS):
        L = bpy.data.lights.new('pt%d' % i, 'POINT')
        L.energy = wgt
        L.color = col
        L.shadow_soft_size = 0.6
        o = bpy.data.objects.new('pt%d' % i, L)
        o.location = p
        sc.collection.objects.link(o)
    cam = bpy.data.objects.new('cam', bpy.data.cameras.new('cam'))
    sc.collection.objects.link(cam)
    sc.camera = cam
    shots = [
        ((58.0, -112.0, 60.0), (-3.0, 3.0, 17.0), 26, 'PERSP'),       # (1) 3/4 from the south-east: the spiral arm
        ((12.0, -122.0, 88.0), (0.0, 1.0, 15.5), 26, 'PERSP'),        # (2) game camera from above: the floor, the terraces
        ((-13.0, -25.0, 6.4), (6.0, 22.0, 13.5), 19, 'PERSP'),        # (3) on the floor among the petrified, towards the jaw
        ((3.0, -64.0, 5.5), (-1.0, 10.0, 19.0), 18, 'PERSP'),          # (4) player eye on the way in, through the gate
        ((0.0, 0.0, 320.0), (0.0, 0.0001, 0.0), 0, 'ORTHO'),          # (5) top-down (check only)
        ((4.0, 2.0, 8.0), (28.0, 14.0, 4.0), 18, 'PERSP'),            # (6) the nest (check only)
        ((-44.0, -22.0, 24.5), (18.0, 14.0, 10.0), 17, 'PERSP'),      # (7) from the lookout (check only)
        ((85.0, 130.0, 60.0), (0.0, 0.0, 20.0), 25, 'PERSP'),         # (8) the back (check only)
        ((-2.0, -5.0, 6.0), (-26.0, -14.0, 3.0), 20, 'PERSP'),        # (9) the west statues (check only)
        ((2.0, -14.0, 6.0), (24.0, -28.0, 3.0), 22, 'PERSP'),         # (10) the east statues
        ((0.0, 0.0, 6.0), (0.0, 30.0, 14.0), 17, 'PERSP'),            # (11) the jaw
        ((-2.0, 1.0, 5.5), (-2.0, 14.0, 3.0), 18, 'PERSP'),           # (12) statues before the jaw
    ]
    only = [int(c) for c in arg('--shots', '1,2,3,4').split(',')]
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
        sc.render.filepath = os.path.join(OUT if i < 5 else '/tmp/lb', '%s_%d.png' % (VER, i))
        bpy.ops.render.render(write_still=True)
        print('RENDER', sc.render.filepath)


def build_scene():
    columns()
    fallen()
    head()
    body()
    sulphur()
    thorns()
    nest()
    sheds()
    statues()


def main():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    build_scene()
    sc = bpy.context.scene
    model = bpy.data.collections.new('leze_bazyliszka')
    sc.collection.children.link(model)
    objs = []
    for g in sorted(BM):
        o = build_group(g, BM[g], model)
        objs.append(o)
        print('  %-18s %6d tris  %d mats' % (o.name, tris([o]), len(o.data.materials)))
    BM.clear()
    n = tris(objs)
    ref = marker(model)
    bpy.context.view_layer.update()
    vs = [(o.matrix_world @ v.co) for o in objs for v in o.data.vertices]
    print('TRIS', n, 'OBJECTS', len(objs), 'BBOX', [round(min(v[i] for v in vs), 1) for i in range(3)],
          [round(max(v[i] for v in vs), 1) for i in range(3)])
    print('LIGHTS', [tuple(round(c, 1) for c in p) for p, _, _ in LIGHTS])
    for o in objs + [ref]:
        o.select_set(True)
    bpy.context.view_layer.objects.active = objs[0]
    glb = os.path.join(OUT, VER + '.glb')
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
