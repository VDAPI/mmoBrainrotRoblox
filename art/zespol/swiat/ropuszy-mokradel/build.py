"""Ropuszy Mokradel v01 (swiat.ropuszy-mokradel): the Toads' Mire on Zabie Oczko in Szepczace Laki (lvl 4-8).

A lush boggy hollow. A shallow horseshoe pond (wadeable, 1.3 deep) bends round a dry grassy island, the toads' plaza;
giant lily pads lie over it as stepping stones to the landmark: an enormous half-sunken mossy tree stump (~38 studs),
hollow, open at the front and at the broken top, the Toad King's hall with a mossy seat and softly glowing mushrooms.
Shelf mushrooms wind up its outside like steps to the low edge of the break. Four leaning willows trail their curtains
over the water. A crooked plank footbridge winds from the island to the hall's porch, a frog-catcher's abandoned punt
rots in the reeds with its net, creel and lantern. Two giant red toadstools flank the way in. Cattails, water lilies,
frogspawn, fireflies. No crosses, no hanging arms: every lantern stands ON its post.

Units: 1 Blender unit = 1 stud. Origin = the footprint's middle, z 0 = the map's height 0 (the water at -1 = the pond
level of the Meadows). The approach comes from -Y, the stump is at +Y. Blender Z up, the GLB is Y up (game: x, z, -y).
One object per element group (mokradel_<group>), each with its own material slots, object origin = bottom centre; the
1-stud marker cube `world_toad_mire_01__ref` sits at the scene origin.

    /tmp/bpyenv/bin/python build.py --ver v01 [--no-render] [--samples 24] [--shots 1234] [--scale 100] [--out DIR]

Renders (Cycles, 1 thread): <ver>_1 3/4 game camera, <ver>_2 low 3/4 from the other side, <ver>_3 top-down footprint,
<ver>_4 player eye on the approach path. Ground outside the outline, trees, ridges, toads and the figure are
render-only. Montage: python3 montage.py v01 "<tris>"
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
VER = arg('--ver', 'v01')
SAMPLES = int(arg('--samples', '24'))
OUT = arg('--out', HERE)      # scratch previews go elsewhere
RENDER = '--no-render' not in argv
REF = 'world_toad_mire_01'
PREFIX = 'mokradel_'

PAL = {
    # turf, moss, mud
    'trawa': '#6FA046', 'trawa2': '#5B9040', 'trawa3': '#86B650', 'mech': '#5F9A3C', 'mech2': '#7DB348',
    'wygon': '#9DB45C', 'bloto': '#85724F', 'bloto2': '#6B5B40', 'dno': '#4C5138',
    # water and what floats on it
    'woda': '#4FAE9C', 'woda2': '#72C4A6', 'lisc_w': '#4F9A3E', 'lisc_w2': '#6BB24A', 'lisc_z': '#A6CF6A',
    'lisc_s': '#3A7436', 'platek_r': '#F0A3C4', 'platek_b': '#F6F0E6', 'srodek': '#F2C343', 'skrzek': '#C9DCCB',
    'kropka': '#26302C',
    # the stump, willows, timber
    'kora': '#5F4F3A', 'kora2': '#716047', 'kora_c': '#463B2D', 'drewno_w': '#8E6A45', 'drewno_w2': '#7A5A3C',
    'slom': '#AC9468', 'wierzba': '#6A5A45', 'wierzba2': '#7A6850', 'wit': '#8DB84C', 'wit2': '#76A445', 'wit3': '#A3C75C',
    'deska': '#9A8566', 'deska2': '#86735A', 'belka': '#5E4C3A', 'lina': '#B7A27A',
    # reeds, flowers
    'trzcina': '#A3BC55', 'trzcina2': '#83A84A', 'palka': '#6B4227', 'kwiat_z': '#F2CB3D', 'kwiat_f': '#7E72C8',
    # mushrooms
    'kapelusz': '#C8412F', 'kapelusz2': '#B2372B', 'krem': '#EFE4C8', 'trzon': '#E3D5B6', 'huba': '#D9A05A',
    'huba2': '#B97A3C', 'swiecik': '#8FF0C4', 'swiecik2': '#5FD6B4',
    # stone, metal, light
    'skala': '#84897F', 'skala2': '#6E746C', 'zelazo': '#3C3E40', 'miedz': '#A8743E', 'zloto': '#D8AE48',
    'siec': '#CFC4A2', 'ogien': '#FFB35C', 'swietlik': '#F4FF8A',
}
EMIT = {'swiecik': 0.9, 'swiecik2': 0.8, 'ogien': 3.0, 'swietlik': 3.5}
ROUGH = {'woda': 0.12, 'woda2': 0.12, 'skrzek': 0.15, 'lisc_w': 0.55, 'lisc_w2': 0.55, 'zloto': 0.4, 'miedz': 0.45,
         'kapelusz': 0.55, 'kapelusz2': 0.55}
METAL = {'zloto': 0.6, 'miedz': 0.6, 'zelazo': 0.5}
CTX = {'c_grass': '#6B9A44', 'c_grass2': '#659241', 'c_hill': '#5B8440', 'c_road': '#7A6650', 'c_tree': '#2E5A34',
       'c_tree2': '#3A6A3A', 'c_far': '#4A5A78', 'c_far2': '#3E4C68', 'c_snow': '#DCE5F0', 'c_man': '#3C4560',
       'c_trunk': '#3A2C22', 'c_water': '#3C8A86', 'c_toad': '#6C8B3A', 'c_toad2': '#4F6C2E', 'c_belly': '#D2C88C',
       'c_eye': '#F0C040', 'c_pupil': '#14120F', 'c_king': '#7E8F34'}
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

# ---------------------------------------------------------------- extra primitives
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


# ---------------------------------------------------------------- layout
RX, RY = 67.0, 64.0                      # the footprint's outline
PX, PY, PR = 0.0, -24.0, 16.5            # the plaza: a flat dry island, empty
PLZ = 0.5
WAT = -1.0                               # water level = the Meadows' lakeLevel at ground y 0
FLOOR = -2.3                             # the ponds' bottom
SX, SY = 2.0, 29.0                       # the stump
PONDS = [(0.0, 6.0, 41.0, 13.5), (-31.0, 20.0, 18.0, 16.0), (36.5, -14.0, 17.0, 20.0), (-36.0, -16.0, 16.0, 19.0),
         (33.0, 21.0, 16.0, 13.0)]       # the terrain's holes: x, y, rx, ry
DRY = [(PX, PY, 16.8), (SX, SY, 16.0), (-51.0, 8.0, 5.0), (50.5, 7.0, 5.0)]     # kept out of the water
WAY = [(0, -62.5), (0.8, -54), (-0.4, -46), (0, -38)]
BRIDGE = [(14.2, -19.0), (22.5, -14.0), (32.5, -18.5), (41.0, -10.5), (37.5, 1.0), (28.5, 4.5), (20.5, 6.6), (10.2, 13.2)]
PADS = [(-3.5, -3.6, 4.6), (4.2, 3.6, 4.2), (-6.2, 6.6, 5.6), (-17.0, 1.5, 5.0), (-28.5, 6.5, 6.0), (-36.0, -8.5, 4.6),
        (-38.0, 17.0, 5.0), (-26.0, 24.0, 4.4), (-41.0, -23.5, 4.8), (14.2, -0.6, 3.8), (31.0, -7.0, 5.2),
        (36.5, -27.0, 4.6), (37.0, 23.5, 5.4), (46.5, -17.0, 4.0), (27.0, 17.8, 4.0)]
WILLOWS = [(-51.0, 9.0, 41.0, (13.0, -2.0), 1), (50.5, 8.5, 36.0, (-10.0, 3.0), 2), (-47.5, -36.0, 24.0, (6.0, 4.5), 3),
           (31.0, 47.0, 34.0, (6.0, -5.0), 4)]
PUNT = (-27.0, -13.0, 1.0)


def smooth(t):
    t = max(0.0, min(1.0, t))
    return t * t * (3 - 2 * t)


def outline(a):
    k = 1 + 0.03 * math.sin(3 * a + 0.4) + 0.022 * math.sin(5 * a + 1.4) - 0.03
    return RX * k * math.cos(a), RY * k * math.sin(a)


def edge(x, y):
    a = math.atan2(y / RY, x / RX)
    ox, oy = outline(a)
    return math.hypot(x, y) / math.hypot(ox, oy)


def shore(x, y):
    """Signed distance-ish in studs: > 0 in the water."""
    s = max((1 - math.hypot((x - cx) / rx, (y - cy) / ry)) * min(rx, ry) for cx, cy, rx, ry in PONDS)
    for cx, cy, r in DRY:
        s = min(s, math.hypot(x - cx, y - cy) - r)
    return s


def land(x, y):
    """Turf: flat island and way in, low tussocks by the water, mossy banks rising behind the stump and at the sides."""
    f = smooth((1 - edge(x, y)) / 0.2)
    dry = smooth(-shore(x, y) / 9)
    back = smooth((y - 18) / 26) * 6.5 + smooth((abs(x) - 44) / 14) * 2.6 * smooth((y + 50) / 20)
    calm = smooth((math.hypot(x - PX, y - PY) - 17) / 8) * smooth((abs(x) - 7) / 6 if y < PY else 1)
    hall = smooth((math.hypot(x - SX, y - SY) - 14) / 8)
    bump = 0.6 * math.sin(x * 0.31 + 1) * math.cos(y * 0.28) * dry
    return PLZ + ((back * dry * hall) + bump * hall) * f * calm - 1.2 * (1 - smooth((1 - edge(x, y)) / 0.05))


def ground_z(x, y):
    s = shore(x, y)
    if s <= 0:
        return land(x, y)
    return PLZ - 0.25 + (FLOOR - PLZ + 0.25) * smooth(s / 2.0)


def dseg(px, py, pts):
    best = 1e9
    for (ax, ay), (bx, by) in zip(pts, pts[1:]):
        dx, dy = bx - ax, by - ay
        t = max(0, min(1, ((px - ax) * dx + (py - ay) * dy) / (dx * dx + dy * dy)))
        best = min(best, math.hypot(px - ax - dx * t, py - ay - dy * t))
    return best


LAND = None


def bvh(groups=None, skip=()):
    vs, fs = [], []
    for g, mats in BM.items():
        if (groups and g not in groups) or g in skip:
            continue
        for b in mats.values():
            b.verts.index_update()
            o = len(vs)
            vs += [v.co.copy() for v in b.verts]
            fs += [[o + v.index for v in f.verts] for f in b.faces]
    return BVHTree.FromPolygons(vs, fs)


def top(tree, x, y, z0=90.0):
    h = tree.ray_cast(Vector((x, y, z0)), Vector((0, 0, -1)))
    return h[0].z if h[0] else None


def gz(x, y):
    z = top(LAND, x, y)
    return z if z is not None else 0.0


def contour(off):
    """Points on the shore line moved `off` studs into the water."""
    out = []
    for cx, cy, rx, ry in PONDS:
        k = 1 - off / min(rx, ry)
        n = int((rx + ry) * 1.05)
        out += [(cx + rx * k * math.cos(2 * math.pi * i / n), cy + ry * k * math.sin(2 * math.pi * i / n)) for i in range(n)]
    for cx, cy, r in DRY:
        n = int(r * 2.1) + 4
        out += [(cx + (r + off) * math.cos(2 * math.pi * i / n), cy + (r + off) * math.sin(2 * math.pi * i / n)) for i in range(n)]
    return [p for p in out if abs(shore(*p) - off) < 0.05]


def ground():
    global G, LAND
    rr = random.Random(3)
    pts = [outline(2 * math.pi * i / 64) for i in range(64)]
    c0, c1 = contour(0.0), contour(1.9)
    pts += c0 + c1
    st = 5.2
    for i in range(-14, 15):
        for j in range(-15, 16):
            x = i * st + (j % 2) * st / 2 + rr.uniform(-1.1, 1.1)
            y = j * st * 0.9 + rr.uniform(-1.0, 1.0)
            if edge(x, y) < 0.95 and not -1.6 < shore(x, y) < 3.6:
                pts.append((x, y))
    v2, _, tr, *_ = delaunay_2d_cdt([Vector(p) for p in pts], [], [], 0, 1e-3)
    zs = [ground_z(p.x, p.y) for p in v2]
    for t in tr:
        P = [Vector((v2[i].x, v2[i].y, zs[i])) for i in t]
        c = (P[0] + P[1] + P[2]) / 3
        if (P[1] - P[0]).cross(P[2] - P[0]).z < 0:
            P.reverse()
        s = shore(c.x, c.y)
        if (P[1] - P[0]).cross(P[2] - P[0]).length < 1e-4:
            continue
        k = math.sin(c.x * 0.09 + 0.7) + math.sin(c.y * 0.12 - 0.4) + rr.uniform(-0.55, 0.55)
        m = 'trawa3' if k > 0.5 else 'trawa' if k > -0.7 else 'trawa2'
        if s > 1.6:
            m = 'dno'
        elif s > 0.1:
            m = 'bloto' if k > 0 else 'bloto2'
        elif c.y > 40 and rr.random() < 0.5:
            m = 'mech'
        G = 'murawa'
        b = BM.setdefault(G, {}).setdefault(m, bmesh.new())
        b.faces.new([b.verts.new(p) for p in P])
        if max(p.z for p in P) > WAT and min(p.z for p in P) >= WAT:
            continue
        G = 'woda'
        b = BM.setdefault(G, {}).setdefault('woda2' if s < 3.2 or (k > 0.9 and s < 7) else 'woda', bmesh.new())
        b.faces.new([b.verts.new((p.x, p.y, WAT)) for p in P])
    LAND = bvh(['murawa'])


def patch(m, cx, cy, rx, ry, seed, dz=0.1, n=16, inner=True):
    rr = random.Random(seed)
    ks = [rr.uniform(0.86, 1.08) for _ in range(n)]
    rings = []
    for q in ((1.0, 0.55) if inner else (1.0,)):
        rings.append([(cx + rx * q * ks[i] * math.cos(2 * math.pi * i / n),
                       cy + ry * q * ks[i] * math.sin(2 * math.pi * i / n)) for i in range(n)])
    rings = [[(x, y, gz(x, y) + dz) for x, y in r] for r in rings]
    if inner:
        strip(m, rings[0], rings[1])
    c = (cx, cy, gz(cx, cy) + dz)
    r = rings[-1]
    for i in range(n):
        poly(m, [c, r[i], r[(i + 1) % n]])


def catmull(P, st):
    P = [Vector(p) for p in P]
    E = [P[0] * 2 - P[1]] + P + [P[-1] * 2 - P[-2]]
    line = []
    for i in range(1, len(E) - 2):
        m = max(2, int((E[i + 1] - E[i]).length / st))
        for k in range(m):
            t = k / m
            a, b, c, d = E[i - 1], E[i], E[i + 1], E[i + 2]
            line.append(0.5 * ((2 * b) + (c - a) * t + (2 * a - 5 * b + 4 * c - d) * t * t + (3 * b - a - 3 * c + d) * t ** 3))
    return line + [P[-1]]


def trodden():
    """The island's flattened grass, the way in, toad prints in the mud."""
    global G
    G = 'sciezki'
    patch('wygon', PX, PY, 13.5, 12.5, 5, 0.1, 22)
    patch('bloto', PX + 1.0, PY - 0.5, 8.0, 6.6, 6, 0.17, 16)
    patch('bloto', SX, SY - 14.2, 6.5, 2.4, 9, 0.1, 12, False)
    line = catmull(WAY, 2.4)
    rr = random.Random(40)
    rows = []
    for i, p in enumerate(line):
        t = (line[min(i + 1, len(line) - 1)] - line[max(i - 1, 0)]).normalized()
        nrm = Vector((-t.y, t.x))
        l_, r_ = 3.2 * rr.uniform(0.8, 1.2), 3.2 * rr.uniform(0.8, 1.2)
        rows.append([(q.x, q.y, gz(q.x, q.y) + 0.14) for q in (p + nrm * l_, p, p - nrm * r_)])
    for a, b in zip(rows, rows[1:]):
        for k in (0, 1):
            poly('bloto', [a[k], a[k + 1], b[k + 1], b[k]])
    for k in range(9):          # webbed prints hopping towards the hall
        x, y = (0.9 if k % 2 else -0.9) + 0.4 * math.sin(k), -57 + k * 4.6
        z = gz(x, y) + 0.2
        poly('bloto2', [(x - 0.25, y - 0.6, z), (x + 0.25, y - 0.6, z), (x + 0.8, y + 0.7, z), (x + 0.3, y + 0.45, z), (x, y + 0.95, z), (x - 0.3, y + 0.45, z), (x - 0.8, y + 0.7, z)])


# ---------------------------------------------------------------- the stump: the Toad King's hall
NC = 40
LEAN = (0.045, 0.02)


def rim_h(a):
    """The broken top: low over the right shoulder of the front, a tall splintered wall at the back left."""
    d = math.cos(a - math.radians(118))
    k = 31.0 + 8.5 * d
    j = int(round(a / (2 * math.pi) * NC)) % NC
    k += (3.0, 1.6, -1.0, -2.2, -0.6, 2.2, 4.6, 3.2, 0.4, -2.4, -1.6)[j % 11] * (0.35 + 0.65 * smooth(d + 0.6))
    return k


def stump_r(a, z):
    rib = 0.055 * math.sin(7 * a + 0.5) + 0.04 * math.sin(11 * a + 2.0)
    flare = 5.0 * math.exp(-max(z, -2) / 4.2)
    return (11.6 + flare * (1 + 0.35 * math.sin(7 * a + 0.5)) - 0.045 * max(0, z)) * (1 + rib)


def stump_p(a, z, dr=0.0, inner=False):
    r = 9.4 + 0.25 * math.sin(5 * a) - 0.03 * max(0, z) if inner else stump_r(a, z) + dr
    return Vector((SX + LEAN[0] * z + r * math.cos(a), SY + LEAN[1] * z + r * math.sin(a), z))


def stump():
    global G
    G = 'pien'
    rr = random.Random(8)
    zl = [-3.0, 0.2, 3.0, 6.0, 9.0, 11.5, 14.0]
    nr = len(zl) + 4
    ang = [2 * math.pi * i / NC for i in range(NC)]

    def zat(i, k):
        if k < len(zl):
            return zl[k] + (0.0 if k < 2 else 0.5 * math.sin(i * 1.7 + k))
        t = (k - len(zl) + 1) / 4
        return 14.0 + (rim_h(ang[i]) - 14.0) * t
    O = [[stump_p(ang[i], zat(i, k)) for k in range(nr)] for i in range(NC)]
    I = [[stump_p(ang[i], zat(i, k) - (0.7 if k == nr - 1 else 0), inner=True) for k in range(nr)] for i in range(NC)]
    dc = NC * 3 // 4                  # the door's middle column (-Y)
    half = {1: 5, 2: 5, 3: 4, 4: 3, 5: 2}   # columns to each side, per row of cells

    def door(i, k):
        d = (i - dc + NC // 2) % NC - NC // 2     # cell i spans i..i+1
        h = half.get(k, 0)
        return -h <= d < h
    for i in range(NC):
        j = (i + 1) % NC
        for k in range(nr - 1):
            if door(i, k):
                for (q, e) in (((i, k), (i, k + 1)), ) if not door((i - 1) % NC, k) else ():
                    poly('drewno_w2', [O[q[0]][q[1]], O[e[0]][e[1]], I[e[0]][e[1]], I[q[0]][q[1]]])
                if not door(j, k):
                    poly('drewno_w2', [O[j][k + 1], O[j][k], I[j][k], I[j][k + 1]])
                if not door(i, k + 1):
                    poly('drewno_w2', [O[i][k + 1], O[j][k + 1], I[j][k + 1], I[i][k + 1]])
                continue
            groove = math.sin(7 * (ang[i] + 0.08) + 0.5)
            m = 'kora_c' if groove < -0.45 else 'kora' if groove < 0.5 else 'kora2'
            wet = 0.55 * math.sin(ang[i] * 2 + 0.9) + 0.35 * math.sin(k * 0.9 + i * 0.5)
            if (k <= 2 and wet > -0.15) or (k > 2 and wet > 0.62):
                m = 'mech' if (i + k) % 3 else 'mech2'
            for P in ([O[i][k], O[j][k], O[j][k + 1]], [O[i][k], O[j][k + 1], O[i][k + 1]]):
                poly(m, P)
            poly('drewno_w' if (i * 3 + k) % 4 else 'drewno_w2', [I[j][k], I[i][k], I[i][k + 1], I[j][k + 1]])
        poly('slom' if i % 3 else 'drewno_w', [O[i][nr - 1], O[j][nr - 1], I[j][nr - 1], I[i][nr - 1]])
    # splinters standing on the high side of the break
    for k in range(5):
        a = math.radians(66 + k * 23 + rr.uniform(-3, 3))
        z = rim_h(a)
        w = rr.uniform(0.09, 0.14)
        hull('slom' if k % 2 else 'kora2', [stump_p(a + s_ * w, z - 4.5, d_) for s_ in (-1, 1) for d_ in (0.3, -1.6)]
             + [stump_p(a + w * 0.4 + s_ * 0.03, z + rr.uniform(1.0, 3.0), d_) for s_ in (-1, 1) for d_ in (-0.2, -1.1)])
    # floor: trodden mud, a mossy rug
    f = [stump_p(a, 0.2, inner=True) for a in ang[::2]]
    f = [Vector((p.x, p.y, PLZ + 0.12)) for p in f]
    for i in range(len(f)):
        poly('bloto', [(SX, SY, PLZ + 0.16), f[i], f[(i + 1) % len(f)]])
    G = 'korzenie'
    # great roots: (angle, reach, start height, side bend)
    for n, (deg, L, h0, bend, r0) in enumerate(((-40, 13, 9.5, 4.5, 2.1), (-126, 14, 10.0, -5.0, 2.2), (0, 17, 9.5, 2.0, 2.2), (34, 14, 9.0, 1.5, 2.0),
                                                 (66, 14, 8.0, -2.0, 2.0), (100, 13, 8.5, 2.0, 1.9), (140, 15, 9.0, 4.0, 2.0), (178, 17, 8.0, -4.0, 2.2),
                                                 (212, 14, 7.0, 3.0, 1.9))):
        a = math.radians(deg)
        u, s = Vector((math.cos(a), math.sin(a), 0)), Vector((-math.sin(a), math.cos(a), 0))
        c = Vector((SX, SY, 0))
        P = [c + u * 9.8 + Vector((0, 0, h0)), c + u * 14.2 + s * bend * 0.15 + Vector((0, 0, h0 * 0.72)),
             c + u * (14 + L * 0.4) + s * bend * 0.5 + Vector((0, 0, h0 * 0.42)),
             c + u * (14 + L * 0.75) + s * bend * 0.9 + Vector((0, 0, 1.0)), c + u * (14 + L) + s * bend * 1.3 + Vector((0, 0, -2.6))]
        for i in range(1, 4):
            g_ = gz(P[i].x, P[i].y)
            P[i].z = max(P[i].z, g_ + (1.0 if i == 3 else 1.8))
        g_ = gz(P[4].x, P[4].y)
        P[4].z = g_ - 1.0
        R_ = [r0 * 1.25, r0, r0 * 0.8, r0 * 0.6, r0 * 0.25]
        for i in range(4):
            limb('kora' if (n + i) % 2 else 'kora2', P[i], P[i + 1], R_[i], R_[i + 1], 7)
            if i:
                blob('kora', P[i], (R_[i] * 1.02,) * 3, n * 7 + i, 8)
        for i in (0, 1, 2):          # moss saddles on top
            if (n + i) % 3 != 0:
                m = P[i].lerp(P[i + 1], 0.5) + Vector((0, 0, R_[i] * 0.55))
                d = P[i + 1] - P[i]
                blob('mech2' if n % 2 else 'mech', m, (d.length * 0.42, R_[i] * 0.95, R_[i] * 0.55), n * 5 + i, 11,
                     (0, -math.atan2(d.z, math.hypot(d.x, d.y)), math.atan2(d.y, d.x)))
    # a young shoot of the old tree on the high edge
    G = 'pedy'
    a = math.radians(112)
    p0 = stump_p(a, rim_h(a) - 3.5, -1.0)
    p1 = p0 + Vector((-0.8, -0.6, 5.0))
    p2 = p1 + Vector((1.2, -0.8, 4.4))
    limb('kora2', p0, p1, 0.75, 0.5, 6)
    limb('kora2', p1, p2, 0.5, 0.2, 6)
    for k, (dx, dy, dz, s) in enumerate(((0, 0, 1.4, 2.7), (2.6, 0.4, -0.6, 2.1), (-2.5, 0.8, -1.2, 2.2), (0.6, -2.4, -1.4, 2.0), (0.4, 2.2, -1.0, 1.9))):
        if k:
            limb('kora2', p1.lerp(p2, 0.5), p2 + Vector((dx, dy, dz)), 0.22, 0.1, 4)
        blob(('wit', 'wit3', 'wit2')[k % 3], p2 + Vector((dx, dy, dz)), (s, s * 0.95, s * 0.75), 60 + k, 14)
    # moss tongues drooping over the front of the break
    for k in range(17):
        a = math.radians(-150 + k * 15 + rr.uniform(-4, 4))
        z = rim_h(a)
        p = stump_p(a, z - 0.6, 0.15)
        L = rr.uniform(2.0, 5.0)
        q = stump_p(a, z - 0.6 - L, 0.45)
        s = Vector((-math.sin(a), math.cos(a), 0)) * rr.uniform(0.7, 1.3)
        o = Vector((math.cos(a), math.sin(a), 0)) * 0.5
        hull('mech2' if k % 2 else 'mech', [p - s, p + s, p + o - s * 0.8, p + o + s * 0.8, q, q + o * 0.4, p.lerp(q, 0.5) + s * 0.8 + o * 0.5, p.lerp(q, 0.5) - s * 0.8 + o * 0.5, p - o * 3 + Vector((0, 0, 0.5))])


def shelf(p, a, r, seed=0, m='huba', up=0.0):
    """A bracket mushroom on a trunk at p, growing outwards along the angle a: banded, flat on top."""
    with place(p, rz=a, ry=up):
        N = 7 if r > 2.4 else 5
        for mat, k, z0, z1 in (('krem', 1.0, -0.75, -0.12), (m, 1.03, -0.12, 0.12), ('huba2' if m == 'huba' else 'huba', 0.66, 0.1, 0.24))[:3 if r > 2.4 else 2]:
            P = []
            for i in range(N + 1):
                b = -math.pi / 2 + math.pi * i / N
                w = r * k * (1 + 0.05 * math.sin(i * 2.1 + seed))
                P.append((w * math.cos(b) * 1.05 - 0.5 * (i in (0, N)), w * math.sin(b), z1))
                q = 0.5 if mat == 'krem' else 0.97
                P.append((w * q * math.cos(b) - 0.5 * (i in (0, N)), w * q * math.sin(b), z0 * r * 0.42 if mat == 'krem' else z0))
            hull(mat, P)


HUBS = []


def shelves():
    """Brackets as steps: from the back of the right-hand root up and round the front to the low edge of the break."""
    global G
    G = 'huby'
    n = 7
    for k in range(n):
        deg = -7 - k * 11.5
        z = 10.4 + k * 2.3
        a = math.radians(deg)
        p = stump_p(a, z, -0.4)
        r = 3.7 - 0.06 * k
        HUBS.append((p.x + math.cos(a) * r * 0.5, p.y + math.sin(a) * r * 0.5, z))
        shelf(p, a, r, k)
    for deg, z, r in ((-128, 12.5, 2.6), (-138, 15.5, 2.1), (-122, 17.5, 1.6), (170, 11, 3.0), (182, 14.2, 2.4), (160, 16.5, 1.8), (95, 15, 2.8), (-104, 21.5, 1.9), (-112, 19.6, 1.3)):
        a = math.radians(deg)
        shelf(stump_p(a, z, -0.3), a, r, int(z), 'huba')


def glowcap(c, h, r, seed, lean=(0, 0)):
    x, y, z = c
    t = Vector((x + lean[0], y + lean[1], z + h))
    limb('trzon', (x, y, z - 0.2), t, r * 0.3, r * 0.18, 5)
    pts = [(r * math.cos(i * math.pi / 4), r * math.sin(i * math.pi / 4), 0) for i in range(8)]
    pts += [(r * 0.62 * math.cos(i * math.pi / 2), r * 0.62 * math.sin(i * math.pi / 2), r * 0.55) for i in range(4)]
    hull('swiecik' if seed % 2 else 'swiecik2', pts, mtx(t, (lean[1] * -0.2, lean[0] * 0.2, 0)))


def hall():
    """Inside: a mossy seat on a shelf-mushroom dais, glowing caps along the wall, the king's hoard of lost trifles."""
    global G
    G = 'sala'
    z = PLZ + 0.1
    rr = random.Random(12)
    with place((SX + 0.3, SY + 5.6, z)):
        rock('skala', (0, 0.4, 0.6), (4.2, 2.8, 1.3), 3, 16, 0.7)
        rock('skala2', (0.2, 1.5, 2.6), (2.7, 1.4, 2.9), 4, 14)
        blob('mech2', (0, -0.3, 1.7), (2.6, 1.7, 0.55), 5, 14)
        blob('mech', (0.3, 1.7, 5.0), (1.8, 1.0, 0.8), 6, 12)
        for s in (-1, 1):           # brackets as arm rests
            shelf((s * 2.5, 0.6, 2.2), -math.pi / 2, 1.3, 2)
    # a ring of reeds and marsh marigolds left as a crown on the seat's back
    with place((SX + 0.5, SY + 7.2, z + 5.5), rx=0.3):
        for i in range(8):
            a, b = i * math.pi / 4, (i + 1) * math.pi / 4
            beam('zloto', (math.cos(a), math.sin(a), 0), (math.cos(b), math.sin(b), 0), 0.3)
            limb('zloto', (math.cos(a), math.sin(a), 0), (1.15 * math.cos(a), 1.15 * math.sin(a), 0.95), 0.2, 0.0, 4)
    # glowing mushrooms along the wall
    for k in range(12):
        a = math.radians(-38 + k * 256 / 11)
        rad = 8.0 + rr.uniform(-0.6, 0.3)
        if 70 < math.degrees(a) < 110:
            rad = 8.6
        x, y = SX + rad * math.cos(a), SY + rad * math.sin(a)
        h = rr.uniform(1.2, 4.6)
        glowcap((x, y, z), h, 0.5 + h * 0.2, k, (-0.7 * math.cos(a), -0.7 * math.sin(a)))
        glowcap((x - 0.9 * math.sin(a), y + 0.9 * math.cos(a), z), h * 0.45, 0.35 + h * 0.08, k + 1)
    for k in range(7):              # and small ones on the wood, higher up
        a = math.radians(-20 + k * 36)
        p = stump_p(a, 6 + 2.4 * (k % 4), inner=True)
        shelf(p, a + math.pi, 1.0 + 0.2 * (k % 3), k, 'swiecik2')
    for x, y, e in ((SX - 5, SY + 1, 260), (SX + 5.5, SY + 2, 260), (SX, SY + 3, 200)):
        LIGHTS.append(((x, y, 5.5), e, (0.5, 1.0, 0.78)))
    # the hoard: a dented helm, a boot, copper pots, a few coins and beads
    with place((SX - 5.4, SY + 3.8, z), rz=0.6):
        cyl('miedz', (0, 0, 0), 1.0, 1.2, 8, 0.75)
        cyl('miedz', (0.1, 0, 1.2), 0.9, 0.2, 8, 1.0)
        cyl('zelazo', (1.9, -0.6, 0), 0.8, 0.8, 8, 0.65)
        blob('zelazo', (1.9, -0.6, 0.9), (0.68, 0.68, 0.6), 3, 12)
        box('bloto2', (-1.6, -0.9, 0.25), (0.6, 1.4, 0.5))
        box('bloto2', (-1.6, -0.4, 0.8), (0.6, 0.6, 1.0))
    for k in range(6):
        a = rr.uniform(0, 6.28)
        cyl('zloto', (SX + 4.2 + 1.5 * math.cos(a), SY + 3.6 + 1.3 * math.sin(a), z), 0.36, 0.14, 5)


# ---------------------------------------------------------------- willows
def strand(p, L, w, m, sway, rz):
    M = mtx(p, (0, 0, rz))
    hull(m, [(-w * 0.3, 0, 0), (w * 0.3, 0, 0), (-w * 0.5, 0.12, -L * 0.45), (w * 0.5, -0.12, -L * 0.45), (sway, 0, -L)], M)


def willow(x, y, h, lean, seed):
    rr = random.Random(seed * 17)
    z = gz(x, y)
    r = 1.1 + h * 0.034
    P = [Vector((x, y, z - 1.0)), Vector((x + lean[0] * 0.05, y + lean[1] * 0.05, z + h * 0.16)),
         Vector((x + lean[0] * 0.28, y + lean[1] * 0.35, z + h * 0.36)), Vector((x + lean[0] * 0.62, y + lean[1] * 0.6, z + h * 0.56)),
         Vector((x + lean[0], y + lean[1], z + h * 0.74))]
    R_ = [r * 1.25, r, r * 0.86, r * 0.7, r * 0.45]
    for i in range(4):
        limb('wierzba' if i % 2 else 'wierzba2', P[i], P[i + 1], R_[i], R_[i + 1] * 1.02, 7)
        if i:
            blob('wierzba', P[i], (R_[i] * 1.04,) * 3, i, 9)
    for k in range(6):               # roots, some into the water
        a = k * 1.05 + seed
        e = Vector((x + math.cos(a) * r * 3.2, y + math.sin(a) * r * 3.2, 0))
        e.z = gz(e.x, e.y) - 0.5
        limb('wierzba', (x + math.cos(a) * r * 0.5, y + math.sin(a) * r * 0.5, z + r * 1.3), e, r * 0.5, 0.16, 5)
    # brackets on the outer side of the bend
    la = math.atan2(lean[1], lean[0])
    for k, (t, da, s) in enumerate(((0.30, 2.6, 1.15), (0.6, 2.2, 0.85), (0.45, -1.7, 0.95))):
        c = P[1].lerp(P[2], t) if t < 0.8 else P[2].lerp(P[3], 0.2)
        a = la + da
        shelf(c + Vector((math.cos(a), math.sin(a), 0)) * r * 0.7, a, r * 1.25 * s, k)
    # boughs arch out of the crown, foliage clouds on them and long curtains hanging down
    nb = 6
    crown = P[4]
    for k in range(nb):
        a = la + 2 * math.pi * k / nb + rr.uniform(-0.2, 0.2)
        reach = h * rr.uniform(0.22, 0.30) * (1.15 if math.cos(a - la) > 0.3 else 1.0)
        s0 = P[3].lerp(P[4], rr.uniform(0.3, 0.9))
        m = s0 + Vector((math.cos(a) * reach * 0.55, math.sin(a) * reach * 0.55, h * rr.uniform(0.14, 0.2)))
        e = s0 + Vector((math.cos(a) * reach, math.sin(a) * reach, h * rr.uniform(0.06, 0.12)))
        limb('wierzba', s0, m, r * 0.34, r * 0.22, 5)
        limb('wierzba', m, e, r * 0.22, 0.08, 5)
        s = h * rr.uniform(0.115, 0.14)
        blob(('wit', 'wit2', 'wit3')[k % 3], m + Vector((0, 0, s * 0.3)), (s * 1.15, s * 1.1, s * 0.62), seed * 31 + k, 12)
        blob(('wit2', 'wit', 'wit')[k % 3], e + Vector((0, 0, 0.3)), (s * 0.95, s * 0.95, s * 0.55), seed * 37 + k, 11)
        for q in range(8):
            b = a + rr.uniform(-1.5, 1.5)
            c = (e if q < 7 else m) + Vector((math.cos(b), math.sin(b), 0)) * s * rr.uniform(0.6, 0.92)
            low = max(gz(c.x, c.y), WAT) + rr.uniform(1.0, 5.0)
            if math.hypot(c.x - PX, c.y - PY) < PR + 1 or (abs(c.x) < 9 and c.y < PY):
                low = max(low, 13.0)
            L = min(h * rr.uniform(0.3, 0.5), c.z - low)
            if L > 2:
                strand(c + Vector((0, 0, 0.2)), L, rr.uniform(1.0, 1.7), ('wit', 'wit2', 'wit3')[q % 3], rr.uniform(-0.8, 0.8), b + math.pi / 2)
    blob('wit3', crown + Vector((0, 0, h * 0.19)), (h * 0.16, h * 0.155, h * 0.1), seed, 15)


def willows():
    global G
    for x, y, h, lean, s in WILLOWS:
        G = 'wierzba%d' % s
        willow(x, y, h, lean, s)


# ---------------------------------------------------------------- lily pads and flowers
def pad(x, y, r, seed):
    """A giant leaf: a cleft disc 0.4 thick with a turned-up edge and pale veins, its top 0.45 over the water."""
    rr = random.Random(seed)
    n = 15
    a0 = rr.uniform(0, 6.28)
    z = WAT + 0.42
    c = Vector((x, y, z))
    ks = [rr.uniform(0.95, 1.04) for _ in range(n + 1)]

    def ring(k, dz):
        return [Vector((x + r * k * ks[i] * math.cos(a0 + 0.2 + (2 * math.pi - 0.4) * i / n), y + r * k * ks[i] * math.sin(a0 + 0.2 + (2 * math.pi - 0.4) * i / n), z + dz)) for i in range(n + 1)]
    A, B, C, D = ring(0.88, 0.0), ring(1.0, 0.42), ring(1.02, 0.34), ring(0.84, -0.6)
    m = 'lisc_w' if seed % 2 else 'lisc_w2'
    for i in range(n):
        poly(m if i % 2 else ('lisc_w2' if m == 'lisc_w' else 'lisc_w'), [c, A[i], A[i + 1]])
        poly('lisc_z', [A[i], B[i], B[i + 1], A[i + 1]])
        poly('lisc_s', [B[i], D[i], D[i + 1], B[i + 1]])
    for q in (0, n):
        P = [c, B[q], D[q], Vector((x, y, z - 0.6))]
        poly('lisc_s', P if q else P[::-1])
    for i in range(1, n, 2):
        d = (A[i] - c)
        s = Vector((-d.y, d.x, 0)).normalized() * 0.13
        u = Vector((0, 0, 0.05))
        poly('lisc_z', [c + u + d * 0.08 - s, c + u + d * 0.95 - s * 0.4, c + u + d * 0.95 + s * 0.4, c + u + d * 0.08 + s])


def lily(c, s, m, seed):
    """An open water lily: two rings of pointed petals round a gold heart."""
    rr = random.Random(seed)
    x, y, z = c
    a0 = rr.uniform(0, 6.28)
    for n, R0, up, k in ((7, 1.0, 0.45, 1.15), (5, 0.66, 0.85, 1.05)):
        for i in range(n):
            a = a0 + 2 * math.pi * i / n + (0.45 if n == 5 else 0)
            u, v = Vector((math.cos(a), math.sin(a), 0)), Vector((-math.sin(a), math.cos(a), 0))
            o = Vector((x, y, z + 0.1 * s))
            hull(m if n == 7 or m == 'platek_b' else 'platek_b', [o, o + (u * R0 * 0.55 + Vector((0, 0, up * 0.4))) * s + v * 0.27 * s * k, o + (u * R0 * 0.55 + Vector((0, 0, up * 0.4))) * s - v * 0.27 * s * k,
                     o + (u * R0 + Vector((0, 0, up))) * s])
    cyl('srodek', (x, y, z + 0.1 * s), 0.24 * s, 0.42 * s, 6, 0.3 * s)


def lilies():
    global G
    G = 'liscie'
    for k, (x, y, r) in enumerate(PADS):
        pad(x, y, r, 100 + k)
    # small leaves in drifts, in the open water
    rr = random.Random(31)
    n = 0
    taken = [(x, y, r) for x, y, r in PADS]
    while n < 36:
        x, y = rr.uniform(-53, 53), rr.uniform(-34, 36)
        r = rr.uniform(0.8, 1.7)
        if shore(x, y) < 2.0 or dseg(x, y, BRIDGE) < 2.6 or any(math.hypot(x - a, y - b) < c + r + 0.25 for a, b, c in taken):
            continue
        if min(math.hypot(x - a, y - b) - c for a, b, c in PADS) > 4.5 or math.hypot(x - PUNT[0], y - PUNT[1]) < 5:
            continue
        taken.append((x, y, r))
        a0 = rr.uniform(0, 6.28)
        c = (x, y, WAT + 0.1)
        P = [(x + r * math.cos(a0 + 0.25 + 5.78 * i / 7), y + r * math.sin(a0 + 0.25 + 5.78 * i / 7), WAT + 0.16) for i in range(8)]
        for i in range(7):
            poly('lisc_w' if n % 3 else 'lisc_w2', [c, P[i], P[i + 1]])
        n += 1
    G = 'grzybienie'
    for k, (x, y, s, m) in enumerate(((-19.5, 2.6, 2.2, 'platek_r'), (-31.5, 8.6, 2.6, 'platek_b'), (-9.2, 9.4, 1.9, 'platek_b'), (33.5, -4.6, 2.2, 'platek_r'),
                                      (39.5, 26.0, 2.4, 'platek_r'), (-42.5, -26.0, 2.0, 'platek_r'), (38.5, -29.0, 1.8, 'platek_b'), (-40.5, 19.5, 2.0, 'platek_b'))):
        lily((x, y, WAT + 0.45), s, m, 200 + k)
    for k, (x, y, s, m) in enumerate(((-23.5, -2.5, 1.5, 'platek_r'), (-12.5, 1.0, 1.3, 'platek_b'), (10.5, 0.5, 1.4, 'platek_r'), (12.0, 7.5, 1.6, 'platek_b'), (-33.0, 0.5, 1.7, 'platek_r'),
                                      (25.0, -8.5, 1.5, 'platek_b'), (44.5, -24.0, 1.5, 'platek_r'), (-31.5, 14.8, 1.5, 'platek_r'), (31.0, 25.5, 1.4, 'platek_b'), (-44.0, -13.0, 1.5, 'platek_b'), (-34.0, -28.5, 1.3, 'platek_r'))):
        lily((x, y, WAT + 0.05), s, m, 230 + k)


# ---------------------------------------------------------------- the footbridge and the punt
def lamp(x, y, z, h, tilt=(0, 0), s=1.0):
    """A lantern standing on top of its post."""
    t = Vector((x + tilt[0], y + tilt[1], z + h))
    limb('belka', (x, y, z - 1.5), t, 0.34, 0.26, 6)
    cyl('belka', t, 0.62 * s, 0.22, 6)
    cyl('ogien', t + Vector((0, 0, 0.22)), 0.42 * s, 1.0 * s, 6, 0.5 * s)
    for i in range(4):
        a = i * math.pi / 2 + 0.4
        u = Vector((math.cos(a), math.sin(a), 0)) * 0.56 * s
        beam('zelazo', t + u + Vector((0, 0, 0.2)), t + u + Vector((0, 0, 1.25 * s)), 0.1)
    cyl('zelazo', t + Vector((0, 0, 1.2 * s)), 0.82 * s, 0.7 * s, 6, 0.12)
    LIGHTS.append(((t.x, t.y, t.z + 2.0), 420 * s, (1.0, 0.66, 0.34)))


DECK = []


def footbridge():
    global G
    G = 'kladka'
    rr = random.Random(55)
    line = catmull(BRIDGE, 1.45)
    n = len(line)

    def dz(i):
        t = i / (n - 1)
        return PLZ + 0.12 + 1.0 * smooth(t / 0.12) * smooth((1 - t) / 0.12) + 0.18 * math.sin(i * 0.55)
    prevs = None
    for i, p in enumerate(line):
        t = (line[min(i + 1, n - 1)] - line[max(i - 1, 0)]).normalized()
        v = Vector((-t.y, t.x))
        z = dz(i)
        DECK.append((p.x, p.y, z))
        w = 4.4 + rr.uniform(-0.5, 0.5)
        off = rr.uniform(-0.25, 0.25)
        if i not in (17, 38):          # two boards rotted through (a short hop, the stringers stay)
            box('deska' if rr.random() < 0.6 else 'deska2', (p.x + v.x * off, p.y + v.y * off, z), (w, 1.22, 0.26),
                (rr.uniform(-0.04, 0.04), rr.uniform(-0.04, 0.04), math.atan2(v.y, v.x) + rr.uniform(-0.09, 0.09)))
        cur = [p.to_3d() + v.to_3d() * s * 1.5 + Vector((0, 0, z - 0.32)) for s in (-1, 1)]
        if prevs and i % 3 == 0:
            for a, b in zip(prevs, cur):
                beam('belka', a, b, 0.32, 0.34)
        if i % 3 == 0:
            prevs = cur
        if i % 7 == 3:                 # piles under the deck, leaning a little
            for s in (-1, 1):
                q = p.to_3d() + v.to_3d() * s * 1.95
                limb('belka', (q.x + rr.uniform(-0.4, 0.4), q.y + rr.uniform(-0.4, 0.4), FLOOR - 0.7), (q.x, q.y, z + 0.5 + rr.uniform(0, 0.5)), 0.4, 0.32, 6)
    # one rope rail on the outer side: stakes and a sagging rope tied at their tops
    st = []
    for i in range(4, n - 4, 6):
        p = line[i]
        t = (line[i + 1] - line[i - 1]).normalized()
        q = p.to_3d() + Vector((t.y, -t.x, 0)) * 2.35
        e = Vector((q.x + rr.uniform(-0.25, 0.25), q.y + rr.uniform(-0.25, 0.25), dz(i) + 2.7 + rr.uniform(-0.2, 0.3)))
        limb('belka', (q.x, q.y, FLOOR - 0.5), e, 0.26, 0.2, 5)
        st.append(e)
    for k, (a, b) in enumerate(zip(st, st[1:])):
        if k == 4:
            limb('lina', a, (a.x, a.y, 0.4), 0.09, 0.06, 4)      # the rope torn here
            continue
        c = a.lerp(b, 0.5) - Vector((0, 0, 0.75))
        beam('lina', a - Vector((0, 0, 0.12)), c, 0.16)
        beam('lina', c, b - Vector((0, 0, 0.12)), 0.16)
    lamp(15.6, -22.6, PLZ, 5.6, (0.3, -0.2))
    lamp(38.9, -14.9, FLOOR, 9.0, (0.5, -0.2))
    lamp(26.2, 8.6, FLOOR, 8.6, (0.4, 0.3))


def punt():
    """The frog-catcher's flat boat, half full of duckweed, its net, creel and still-burning lantern."""
    global G
    G = 'czolno'
    x, y, rz = PUNT
    with place((x, y, WAT - 0.35), rz=rz, rx=0.07, ry=0.03):
        def hw(t):
            return 1.75 * (1 - 0.45 * abs(t) ** 3)
        N = 6
        for i in range(N):
            t0, t1 = -1 + 2 * i / N, -1 + 2 * (i + 1) / N
            a, b = t0 * 6.4, t1 * 6.4
            za, zb = 0.9 * abs(t0) ** 3, 0.9 * abs(t1) ** 3
            hull('deska2' if i % 2 else 'deska', [(px, s * hw(t) * 0.88, z + d) for px, t, z in ((a, t0, za), (b, t1, zb)) for s in (-1, 1) for d in (0, 0.25)])
            for s in (-1, 1):
                if (i, s) == (4, 1):        # a stove-in plank
                    continue
                hull('deska' if i % 2 else 'deska2', [(px, s * (hw(t) * k + o), z + d) for px, t, z in ((a, t0, za), (b, t1, zb)) for k, d in ((0.86, 0.1), (1.0, 1.5)) for o in (0, 0.2)])
                beam('belka', (a, s * (hw(t0) + 0.1), za + 1.5), (b, s * (hw(t1) + 0.1), zb + 1.5), 0.26, 0.34)
        for s in (-1, 1):
            box('belka', (s * 6.4, 0, 1.75), (0.5, 2.3, 1.6))
        box('deska', (-2.4, 0, 1.2), (1.1, 3.1, 0.22))
        box('deska', (2.6, 0, 1.2), (1.1, 3.1, 0.22))
        poly('woda2', [(-5.2, -1.2, 0.62), (0, -1.6, 0.4), (3.6, -1.5, 0.45), (3.6, 1.5, 0.45), (0, 1.6, 0.4), (-5.2, 1.2, 0.62)])
        # the creel (with a lid ajar) and a jar of frogspawn
        cyl('siec', (0.4, -0.6, 0.4), 0.75, 1.5, 8, 0.95)
        cyl('lina', (0.4, -0.6, 1.3), 1.0, 0.2, 8)
        cyl('lina', (0.75, -0.6, 1.95), 0.95, 0.15, 8, None, (0, 0.5, 0))
        cyl('skrzek', (-2.4, 0.7, 1.3), 0.4, 0.95, 7, 0.36)
        cyl('lina', (-2.4, 0.7, 2.25), 0.4, 0.14, 7)
        # the pole of the landing net leans out over the bow: a hoop and its bag
        a, b = Vector((1.0, 1.2, 0.8)), Vector((-7.4, 2.6, 6.8))
        limb('belka', a, b, 0.15, 0.12, 5)
        d = (b - a).normalized()
        u = d.cross(Vector((0, 0, 1))).normalized()
        cc = b + d * 1.5
        ring = [cc + d * 1.5 * math.cos(k * math.pi / 4 + math.pi) + u * 1.35 * math.sin(k * math.pi / 4 + math.pi) for k in range(8)]
        for k in range(8):
            beam('miedz', ring[k], ring[(k + 1) % 8], 0.17)
            w = ring[k].lerp(cc, 0.45) - Vector((0, 0, 1.9))
            w2 = ring[(k + 1) % 8].lerp(cc, 0.45) - Vector((0, 0, 1.9))
            tip = cc - Vector((0, 0, 3.1))
            beam('siec', ring[k], w, 0.07)
            beam('siec', w, tip, 0.07)
            beam('siec', w, w2, 0.07)
            beam('siec', ring[k].lerp(w, 0.5), ring[(k + 1) % 8].lerp(w2, 0.5), 0.07)
        # the lantern standing on the bow block
        with place((6.4, 0, 2.55)):
            cyl('zelazo', (0, 0, 0), 0.5, 0.15, 6)
            cyl('ogien', (0, 0, 0.15), 0.34, 0.85, 6, 0.4)
            for i in range(4):
                a_ = i * math.pi / 2 + 0.4
                beam('zelazo', (0.45 * math.cos(a_), 0.45 * math.sin(a_), 0.1), (0.45 * math.cos(a_), 0.45 * math.sin(a_), 1.05), 0.09)
            cyl('zelazo', (0, 0, 1.0), 0.66, 0.55, 6, 0.1)
            LIGHTS.append((tuple(XF @ Vector((0.0, 0, 2.2))), 300, (1.0, 0.66, 0.34)))


# ---------------------------------------------------------------- toadstools, boulders
def toadstool(x, y, h, r, seed, lean=(0, 0)):
    rr = random.Random(seed)
    z = gz(x, y)
    a, b, c = Vector((x, y, z - 0.5)), Vector((x + lean[0] * 0.2, y + lean[1] * 0.2, z + h * 0.45)), Vector((x + lean[0], y + lean[1], z + h))
    limb('trzon', a, b, r * 0.3, r * 0.2, 8)
    limb('trzon', b, c, r * 0.2, r * 0.17, 8)
    d = b.lerp(c, 0.45)
    cyl('krem', d - Vector((0, 0, h * 0.07)), r * 0.42, h * 0.07, 9, r * 0.2)         # the skirt
    M = mtx(c - Vector((0, 0, r * 0.12)), (-lean[1] * 0.07, lean[0] * 0.07, 0))
    n = 10
    prof = ((1.0, 0.0), (0.93, 0.27), (0.68, 0.56), (0.34, 0.74), (0.0, 0.8))
    R_ = [[M @ Vector((r * k * math.cos(2 * math.pi * i / n), r * k * math.sin(2 * math.pi * i / n), r * q)) for i in range(n)] for k, q in prof]
    for j in range(len(prof) - 2):
        for i in range(n):
            poly('kapelusz' if (i + j) % 3 else 'kapelusz2', [R_[j][i], R_[j][(i + 1) % n], R_[j + 1][(i + 1) % n], R_[j + 1][i]])
    for i in range(n):
        poly('kapelusz', [R_[3][i], R_[3][(i + 1) % n], M @ Vector((0, 0, r * 0.8))])
        poly('krem', [M @ Vector((0, 0, r * 0.14)), R_[0][(i + 1) % n], R_[0][i]])
    for k in range(9 if r > 5 else 6):   # pale flecks on the cap
        t = (0.15, 0.62, 0.62, 0.62, 0.62, 0.9, 0.9, 0.9, 0.9)[k] * rr.uniform(0.92, 1.03)
        aa = k * 1.65 + rr.uniform(-0.3, 0.3)
        q = 0.8 - 0.8 * t * t * (0.72 if t < 0.8 else 0.9)
        s = r * rr.uniform(0.1, 0.17)
        blob('krem', M @ Vector((r * t * math.cos(aa), r * t * math.sin(aa), r * q)), (s, s, s * 0.55), seed * 3 + k, 7, (-t * 0.8 * math.sin(aa), t * 0.8 * math.cos(aa), 0))


def mushrooms():
    global G
    G = 'muchomory'
    toadstool(-14.0, -50.5, 14.0, 6.6, 1, (0.9, 0.6))
    toadstool(14.2, -49.0, 11.5, 5.6, 2, (-0.6, 0.5))
    toadstool(19.5, -53.0, 6.5, 3.2, 3, (0.8, -0.4))
    toadstool(-20.5, -53.5, 7.5, 3.4, 4, (-0.8, -0.2))
    toadstool(-19.0, 48.5, 11.0, 5.0, 5, (-0.8, -0.8))
    toadstool(-13.0, 53.0, 7.0, 3.2, 6, (0.5, -0.2))
    toadstool(55.0, -31.0, 8.5, 3.9, 7, (-0.6, 0.3))
    toadstool(-57.0, -12.0, 7.5, 3.5, 8, (0.7, 0.2))
    toadstool(47.5, 30.5, 9.5, 4.3, 9, (0.5, -0.8))


def boulders():
    """Moss-capped bluffs behind the hollow, boulders on the banks, stones for toads by the water."""
    global G
    G = 'glazy'
    for k, (x, y, sx, sy, h) in enumerate(((-33, 46, 8, 6.5, 23), (-43, 38.5, 6.5, 6, 15), (-25, 53, 6.5, 4.5, 15), (12, 54.5, 8, 5, 21), (21, 52, 5.5, 4.5, 13), (2, 56.5, 5.5, 3.8, 12), (48, 41, 6.5, 5.5, 14))):
        rr = random.Random(80 + k)
        z = gz(x, y) - 1.5
        n = 7
        a0 = rr.uniform(0, 1)
        lx, ly = rr.uniform(-1.8, 1.8), rr.uniform(-1.6, 0.4)
        zz = 0
        for lay in range(3 if h > 9 else 2):     # leaning beds, each a little smaller
            hh = h / (3 if h > 9 else 2)
            q = 1 - 0.23 * lay
            pts = []
            for i in range(n):
                a = a0 + lay * 0.35 + 2 * math.pi * i / n
                w = rr.uniform(0.78, 1.1)
                for kk, zk in ((q * w, zz), (q * w * 0.92, zz + hh * rr.uniform(0.8, 1.06))):
                    pts.append((x + lx * lay + sx * kk * math.cos(a), y + ly * lay + sy * kk * math.sin(a), z + zk))
            hull(('skala', 'skala2')[(lay + k) % 2], pts)
            zz += hh * 0.86
        blob('mech2' if k % 2 else 'mech', (x + lx * lay, y + ly * lay, z + zz + 0.2), (sx * q * 0.95, sy * q * 0.95, 1.0), 90 + k, 16)
        for q_ in range(2):
            a = -math.pi / 2 + (q_ - 0.5) * 1.1
            blob('mech', (x + sx * (0.86 if q_ else 0.7) * math.cos(a), y + sy * (0.86 if q_ else 0.7) * math.sin(a), z + h * (0.31 if q_ else 0.6)), (2.2, 1.6, 0.7), 95 + k * 2 + q_, 10)
    for k, (x, y, s) in enumerate(((-54, -27, 2.4), (57, -8, 2.6), (-18.6, -36, 1.7), (21, -34, 2.0), (-60, 26, 2.3), (57, 23, 2.2), (-22, 38, 1.9), (-5, -7.6, 1.2), (54, -19, 1.6), (-29, -53, 2.2), (32, -48, 2.4))):
        z = max(gz(x, y), WAT)
        rock('skala' if k % 2 else 'skala2', (x, y, z + 0.3 * s), (s * 1.2, s, s * 0.9), 120 + k, 14)
        blob('mech2', (x, y, z + s * 0.92), (s * 0.85, s * 0.7, s * 0.32), 140 + k, 9)


# ---------------------------------------------------------------- reeds, grass, frogspawn, fireflies
def blade(p, h, lean, a, m, w=0.24):
    limb(m, p, (p[0] + math.cos(a) * lean, p[1] + math.sin(a) * lean, p[2] + h), w, 0.0, 3)


def cattail(x, y, z, h, rr, s=1.0):
    a = rr.uniform(0, 6.28)
    l_ = rr.uniform(0.2, 1.0)
    t = Vector((x + math.cos(a) * l_, y + math.sin(a) * l_, z + h))
    b = Vector((x, y, z))
    limb('trzcina2', b, t, 0.17 * s, 0.06, 3)
    limb('palka', b.lerp(t, 0.74), b.lerp(t, 0.92), 0.38 * s, 0.34 * s, 5)


def walkway(x, y, padd=0.0):
    return math.hypot(x - PX, y - PY) < 16.3 + padd or (abs(x) < 7.5 + padd and y < PY) or dseg(x, y, BRIDGE) < 3.0 + padd or math.hypot(x - SX, y - (SY - 14)) < 7 + padd


def reeds():
    global G
    rr = random.Random(66)
    clumps = [(-49, -4, 5), (-50, -28, 5), (-37, -35, 4.5), (-23.5, -28.5, 3), (-44, 28, 5), (-30, 35, 4.5), (-17, 20.5, 2.6), (51, -27, 5), (39, -34, 4.5), (22, -29, 3),
              (52.5, -5, 4), (47, 20, 4), (38, 33, 4.5), (24, 28, 3), (-47, 16, 3.5), (21, -5.5, 2.4), (-33, -5, 2.0), (45, 0, 3)]
    for g, sel in (('szuwary', clumps[::2]), ('szuwary2', clumps[1::2])):
        G = g
        for cx, cy, r in sel:
            for k in range(int(r * 2.95)):
                a, d = rr.uniform(0, 6.28), r * math.sqrt(rr.random())
                x, y = cx + d * math.cos(a) * 1.3, cy + d * math.sin(a)
                if walkway(x, y) or edge(x, y) > 0.95 or not -3.5 < shore(x, y) < 5 or any(math.hypot(x - q[0], y - q[1]) < q[2] + 0.2 for q in PADS):
                    continue
                if math.hypot(x - PUNT[0], y - PUNT[1]) < 4.5:
                    continue
                z = gz(x, y) - 0.2
                h = rr.uniform(6.5, 11.5) + max(0, -z)
                if k % 4 == 0:
                    cattail(x, y, z, h * 1.12, rr, 1.25)
                for q in range(3):
                    blade((x + rr.uniform(-0.5, 0.5), y + rr.uniform(-0.5, 0.5), z), h * rr.uniform(0.6, 1.0), rr.uniform(0.5, 2.6), rr.uniform(0, 6.28), 'trzcina' if (k + q) % 3 else 'trzcina2', 0.36)


def tuft(c, s, rr, ms):
    x, y, z = c
    for j in range(rr.randint(3, 4)):
        a = rr.uniform(0, 6.28)
        lx, ly = math.cos(a) * 0.38 * s, math.sin(a) * 0.38 * s
        limb(rr.choice(ms), (x + lx * 0.4, y + ly * 0.4, z - 0.15), (x + lx * 1.8, y + ly * 1.8, z + s * rr.uniform(1.0, 1.8)), 0.21 * s, 0.0, 3)


def greenery():
    global G
    rr = random.Random(71)
    T = bvh(skip=('murawa',))

    def free(x, y, p):
        if edge(x, y) > 0.95 or shore(x, y) > -0.5 or walkway(x, y, p - 0.8) or math.hypot(x - SX, y - SY) < 11.5:
            return False
        t = top(T, x, y, 14)
        return t is None or t < gz(x, y) + 0.05
    for g, want in (('trawy', 118), ('kwiaty', 50)):
        G = g
        n = tries = 0
        while n < want and tries < 9000:
            tries += 1
            x, y = rr.uniform(-RX, RX), rr.uniform(-RY, RY)
            if not free(x, y, 0.9):
                continue
            c = (x, y, gz(x, y))
            if g == 'trawy':
                tuft(c, rr.uniform(0.9, 1.9), rr, ('trawa', 'trawa3', 'trawa2', 'mech2'))
            else:
                k = math.sin(x * 0.13 + 2) + math.sin(y * 0.15 - x * 0.05)
                if shore(x, y) > -7:         # yellow and violet flags along the water, marigolds
                    col = 'kwiat_z' if k > -0.1 else 'kwiat_f'
                    h = rr.uniform(2.2, 3.6)
                    for q in range(3):
                        blade((c[0], c[1], c[2] - 0.1), h * rr.uniform(0.6, 1.0), 0.8, q * 2.1, 'trawa2', 0.25)
                    limb('trawa2', c, (x, y, c[2] + h), 0.1, 0.05, 3)
                    for q in range(3):
                        a = q * 2.09 + x
                        t = Vector((x, y, c[2] + h))
                        hull(col, [t, t + Vector((math.cos(a) * 0.5 - math.sin(a) * 0.3, math.sin(a) * 0.5 + math.cos(a) * 0.3, 0.35)), t + Vector((math.cos(a) * 0.5 + math.sin(a) * 0.3, math.sin(a) * 0.5 - math.cos(a) * 0.3, 0.35)), t + Vector((math.cos(a) * 0.95, math.sin(a) * 0.95, -0.1))])
                else:
                    col = 'platek_b' if k > 0.3 else 'kwiat_z' if k > -0.8 else 'platek_r'
                    for q in range(3):
                        fx, fy, h, s = x + rr.uniform(-1, 1), y + rr.uniform(-1, 1), rr.uniform(0.7, 1.4), rr.uniform(0.2, 0.3)
                        hull(col, [(fx - s, fy - s * 0.6, c[2] + h), (fx + s, fy - s * 0.6, c[2] + h), (fx, fy + s, c[2] + h), (fx, fy, c[2] + h - 0.5)])
            n += 1
        print(g, n, tries)


def spawn_and_flies():
    global G
    rr = random.Random(91)
    G = 'skrzek'
    for cx, cy, n in ((-14.5, -5.6, 11), (9.6, -4.0, 8), (-24.0, 13.5, 11), (27.5, -24.0, 9)):
        for k in range(n):
            a, d = k * 2.4, 0.42 * math.sqrt(k) * 1.15
            s = rr.uniform(0.42, 0.6)
            c = Vector((cx + d * math.cos(a) * 1.25, cy + d * math.sin(a), WAT + 0.08 + 0.3 * max(0, 1 - d / 1.9)))
            blob('skrzek', c, (s, s, s * 0.8), k, 9)
            blob('kropka', c + Vector((0, 0, s * 0.66)), (s * 0.34, s * 0.34, s * 0.3), k, 5)
    G = 'swietliki'
    n = 0
    while n < 40:
        x, y = rr.uniform(-54, 54), rr.uniform(-52, 48)
        if edge(x, y) > 0.92:
            continue
        z = max(gz(x, y), WAT) + rr.uniform(2.5, 11)
        s = rr.uniform(0.16, 0.26)
        hull('swietlik', [(x + s, y, z), (x - s, y, z), (x, y + s, z), (x, y - s, z), (x, y, z + s), (x, y, z - s)])
        n += 1


# ---------------------------------------------------------------- walk checks (printed, not exported)
def checks():
    T = bvh(skip=('swietliki',))
    bad = [(i, j, round(top(T, PX + i, PY + j), 1)) for i in range(-16, 17) for j in range(-16, 17)
           if math.hypot(i, j) <= 15.5 and not -0.2 < top(T, PX + i, PY + j, 11) - PLZ < 0.9]
    print('PLAZA r15.5 blocked:', len(bad), bad[:6])
    b2 = [(x, y, round(top(T, x, y, 11), 1)) for y in range(-60, -38) for x in range(-6, 7) if abs(top(T, x, y, 11) - PLZ) > 0.9]
    print('WAY |x|<=6 blocked:', b2[:8])
    b3 = [(x, y, round(top(T, x, y, 7.5), 1)) for y in range(14, 29) for x in range(-1, 6) if abs(top(T, x, y, 7.5) - PLZ) > 0.9]
    print('DOOR lane blocked:', b3[:8])
    for a, b in zip(DECK, DECK[1:]):
        if abs(a[2] - b[2]) > 0.5:
            print('  bridge step', a, b)
    for p in DECK[2:-2]:
        t = top(T, p[0], p[1], p[2] + 6)
        if t > p[2] + 1:
            print('  over the bridge', [round(c, 1) for c in p], round(t, 1))
    print('HUBS steps', [round(math.dist(a, b), 1) for a, b in zip(HUBS, HUBS[1:])], 'to rim', round(rim_h(math.radians(-90.5)), 1))
    for a, b in ((0, 2), (0, 1), (2, 3), (3, 4)):
        p, q = PADS[a], PADS[b]
        print('  pad gap', a, b, round(math.hypot(p[0] - q[0], p[1] - q[1]) - p[2] - q[2], 1))
    for g, ms in (('murawa', None), ('sciezki', None), ('woda', None)):
        for m, b in BM[g].items():
            b.normal_update()
            n = sum(1 for f in b.faces if f.normal.z < -0.05)
            if n:
                print('  FACES DOWN', g, m, n)


def build_scene():
    ground()
    trodden()
    stump()
    shelves()
    hall()
    willows()
    lilies()
    footbridge()
    punt()
    mushrooms()
    boulders()
    reeds()
    greenery()
    spawn_and_flies()
    checks()


# ---------------------------------------------------------------- render-only context
def toad(c, rz, s=1.0, king=False):
    m = 'c_king' if king else 'c_toad'
    with place(c, rz=rz), scaled(s):
        blob(m, (0, 0.3, 1.15), (1.35, 1.6, 1.1), 3, 22, (0.35, 0, 0))
        blob('c_belly', (0, -0.55, 0.85), (1.05, 0.95, 0.8), 4, 16)
        blob(m, (0, -1.05, 1.9), (1.15, 0.95, 0.62), 5, 18)
        blob('c_belly', (0, -1.25, 1.62), (1.0, 0.85, 0.36), 6, 14)
        for q in (-1, 1):
            blob('c_toad2', (q * 1.25, 0.9, 0.65), (0.62, 1.05, 0.7), 7, 12)
            limb('c_toad2', (q * 0.85, -0.6, 1.0), (q * 1.15, -1.2, 0.05), 0.36, 0.22, 5)
            blob('c_toad2', (q * 1.2, -1.45, 0.1), (0.42, 0.5, 0.13), 8, 8)
            blob('c_eye', (q * 0.68, -1.25, 2.45), (0.4, 0.4, 0.4), 9, 14)
            blob('c_pupil', (q * 0.74, -1.53, 2.5), (0.2, 0.16, 0.12), 10, 8)
        if king:
            for i in range(7):
                a, b = i * math.tau / 7, (i + 1) * math.tau / 7
                hull('zloto', [(0.62 * math.cos(t), -0.8 + 0.62 * math.sin(t), 2.4 + z) for t in (a, b) for z in (0, 0.35)] + [(0.7 * math.cos((a + b) / 2), -0.8 + 0.7 * math.sin((a + b) / 2), 3.15)])


def man(x, y, z, rz):
    with place((x, y, z), rz=rz):
        boxr('c_man', -0.55, -0.05, -0.3, 0.3, 0, 2.2)
        boxr('c_man', 0.05, 0.55, -0.3, 0.3, 0, 2.2)
        boxr('c_man', -0.65, 0.65, -0.38, 0.38, 2.2, 4.0)
        boxr('c_man', -1.0, -0.68, -0.3, 0.3, 2.0, 3.9)
        boxr('c_man', 0.68, 1.0, -0.3, 0.3, 2.0, 3.9)
        box('c_man', (0, 0, 4.5), (0.8, 0.8, 1.0))


def context_scene():
    global G
    G = 'ctx'
    rr = random.Random(9)
    n = 72
    L = [[], [], [], []]

    def hill(x, y):
        d = math.hypot(x, y)
        return 11 * smooth((d - 85) / 80) * (0.55 + 0.45 * math.sin(x * 0.021 + 1) * math.cos(y * 0.018)) * smooth((y + 40) / 60)
    for i in range(n):
        a = 2 * math.pi * i / n
        x, y = outline(a)
        for q, l in ((0.985, L[0]), (1.5, L[1]), (2.8, L[2]), (16, L[3])):
            l.append((x * q, y * q, -0.35 if q < 1 else 0.0 if q == 1.5 else hill(x * q, y * q) if q < 4 else -4.0))
    strip('c_grass', L[1], L[0])
    strip('c_grass2', L[2], L[1])
    strip('c_hill', L[3], L[2])
    poly('c_road', [(-3.2, -61, 0.1), (2.8, -61, 0.1), (4, -170, 0.6), (-2, -170, 0.6)])
    for k, (cx, cy, rx, ry) in enumerate(((-125, -80, 52, 62), (95, -95, 26, 18), (-60, -150, 34, 26))):
        poly('c_water', [(cx + rx * math.cos(i * math.tau / 26) * rr.uniform(0.94, 1.04), cy + ry * math.sin(i * math.tau / 26) * rr.uniform(0.94, 1.04), 0.4) for i in range(26)])
        for i in range(60):
            a = rr.uniform(0, 6.28)
            blade((cx + rx * 1.02 * math.cos(a), cy + ry * 1.02 * math.sin(a), 0), rr.uniform(4, 9), 1.0, a, 'trzcina', 0.4)
    for k in range(60):
        a = rr.uniform(-0.2, math.pi + 0.2)
        d = rr.uniform(105, 300)
        x, y = math.cos(a) * d, math.sin(a) * d
        z = hill(x, y) - 0.5
        h = rr.uniform(9, 16)
        limb('c_trunk', (x, y, z - 1), (x, y, z + h * 0.5), 0.7, 0.4, 5)
        blob('c_tree' if k % 2 else 'c_tree2', (x, y, z + h * 0.7), (h * 0.35, h * 0.35, h * 0.38), 3000 + k, 12)
    for k in range(12):
        x = -1400 + k * 250 + rr.uniform(-60, 60)
        y = 1400 + rr.uniform(-150, 150)
        h = rr.uniform(220, 360)
        r = rr.uniform(200, 280)
        rz = rr.uniform(0, 3)
        cyl('c_far' if k % 2 else 'c_far2', (x, y, -5), r, h, 6, 0.0, (0, 0, rz))
        cyl('c_snow', (x, y, h * 0.72 - 5), r * 0.28 + 2, h * 0.28 + 1, 6, 0.0, (0, 0, rz))
    # scale: a player on the way in, toads on the island and on the leaves, the king in his hall
    man(1.6, -47, gz(1.6, -47) + 0.2, 0.2)
    zp = WAT + 0.42
    for x, y, z, r, s in ((-5, -19, PLZ + 0.1, 0.3, 1.2), (5.5, -17, PLZ + 0.1, -0.4, 1.05), (8, -28, PLZ + 0.1, -1.0, 1.15), (-8, -29, PLZ + 0.1, 0.9, 1.0),
                          (-16.0, 0.2, zp, 0.5, 1.1), (-27, 4.5, zp, 0.4, 1.25), (30.5, -8, zp, -0.6, 1.1), (36.0, 22, zp, -0.4, 1.15), (-41, -22, zp, 0.6, 1.05)):
        toad((x, y, z), r, s)
    toad((SX + 0.3, SY + 5.0, PLZ + 2.1), 0.0, 1.55, True)
    for p, e, c in LIGHTS:
        lt = bpy.data.objects.new('pl', bpy.data.lights.new('pl', 'POINT'))
        lt.data.energy, lt.data.color, lt.data.shadow_soft_size = e * 2.2, c, 0.5
        lt.location = p
        bpy.context.scene.collection.objects.link(lt)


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
    sc.render.resolution_percentage = int(arg('--scale', '100'))
    sc.view_settings.view_transform = 'AgX'
    sc.view_settings.look = 'AgX - Medium High Contrast'
    sc.view_settings.exposure = float(arg('--exposure', '0.45'))
    setup_world()
    sun = bpy.data.objects.new('sun', bpy.data.lights.new('sun', 'SUN'))
    sun.data.energy = 2.8
    sun.data.color = (1.0, 0.70, 0.50)
    sun.data.angle = 0.05
    sun.rotation_euler = Euler((math.radians(60), 0, math.radians(-48)), 'XYZ')
    sc.collection.objects.link(sun)
    fill = bpy.data.objects.new('fill', bpy.data.lights.new('fill', 'SUN'))
    fill.data.energy = 1.4
    fill.data.color = (0.55, 0.65, 1.0)
    fill.rotation_euler = Euler((math.radians(40), 0, math.radians(150)), 'XYZ')
    sc.collection.objects.link(fill)
    cam = bpy.data.objects.new('cam', bpy.data.cameras.new('cam'))
    sc.collection.objects.link(cam)
    sc.camera = cam
    shots = [
        ((-27.0, -100.0, 58.0), (1.0, 5.0, 9.0), 24.5, 'PERSP'),         # (1) 3/4 game camera
        ((82.0, -66.0, 27.0), (2.0, 10.0, 13.0), 23, 'PERSP'),        # (2) low from the other side: the footbridge
        ((0.0, 0.0, 300.0), (0.0, 0.0001, 0.0), 0, 'ORTHO'),          # (3) top-down footprint
        ((1.0, -76.0, 5.2), (0.5, 20.0, 15.5), 21, 'PERSP'),          # (4) player eye on the approach path
    ]
    if arg('--dbg'):     # scratch close-up: --dbg x,y,z,tx,ty,tz,lens (writes <ver>_dbg.png, not committed)
        v = [float(c) for c in arg('--dbg').split(',')]
        shots = [(tuple(v[0:3]), tuple(v[3:6]), v[6], 'PERSP')]
    only = [int(c) for c in arg('--shots', '1234')]
    for i, (loc, tgt, lens, kind) in enumerate(shots, 1):
        if i not in only:
            continue
        cam.location = loc
        look_at(cam, tgt)
        cam.data.type = kind
        if kind == 'ORTHO':
            cam.data.ortho_scale = 215.0
            cam.rotation_euler = (0, 0, 0)
        else:
            cam.data.lens = lens
        cam.data.clip_end = 4000
        sc.render.filepath = os.path.join(OUT, '%s_%s.png' % (VER, 'dbg' + arg('--tag', '') if arg('--dbg') else i))
        bpy.ops.render.render(write_still=True)
        print('RENDER', sc.render.filepath)


def main():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    build_scene()
    sc = bpy.context.scene
    model = bpy.data.collections.new('ropuszy_mokradel')
    sc.collection.children.link(model)
    objs = []
    for g in sorted(BM):
        o = build_group(g, BM[g], model)
        objs.append(o)
        print('  %-24s %6d tris  %d mats' % (o.name, tris([o]), len(o.data.materials)))
    BM.clear()
    n = tris(objs)
    ref = marker(model)
    bpy.context.view_layer.update()
    vs = [(o.matrix_world @ v.co) for o in objs for v in o.data.vertices]
    print('TRIS', n, 'OBJECTS', len(objs), 'BBOX', [round(min(v[i] for v in vs), 1) for i in range(3)],
          [round(max(v[i] for v in vs), 1) for i in range(3)])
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
