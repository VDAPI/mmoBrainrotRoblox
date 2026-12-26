"""Ropuszy Mokradel v03 (swiat.ropuszy-mokradel): the Toads' Mire on the Whispering Meadows (lvl 5-8), reworked 2026-12-26.

A murky horseshoe pond bends round the toads' trodden island. Over it squats the landmark: an ancient toad of mossy stone
grown into the foot of a hollow stump, heavy-lidded amber eyes, its gape the way into the Toad King's hall (a seat of mud
and lily leaves). Two half-sunken stone toads flank the way in. What says "toads": webbed prints, frogspawn, the remains
of their meals. East of the way in the Elite's wallow, the snarers' gear round it (lean-to, net rack, cages, hoop net).
A dead willow hung with their nets leans over it. The toads' limbs, hands and webbed feet are built finger by finger
(hand, webfoot) and follow the ground. The big shapes are distance fields cut into facets (sculpt); v01 is build.py.

Units: 1 Blender unit = 1 stud (the game places it at scale 1.15: a player is 4.35 here). Origin = the ground's level, the
pond at -1 = the lake's level. The way in at -Y. One object per element group (mokradel_<group>), material slots by key.

    /tmp/bpyenv/bin/python build_v03.py --ver v03 [--no-render] [--samples 24] [--shots 1234] [--out DIR]
"""
import math
import os
import random
import sys

import numpy as np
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
SAMPLES = int(arg('--samples', '24'))
OUT = arg('--out', HERE)      # scratch previews go elsewhere
RENDER = '--no-render' not in argv
REF = 'world_toad_mire_01'
PREFIX = 'mokradel_'

PAL = {
    # turf, moss, mud (the turf's rim takes the meadow's own green)
    'trawa': '#5A6E38', 'trawa2': '#526637', 'trawa3': '#60733A', 'skraj': '#6A8445', 'mech': '#4F6330', 'mech2': '#6A7A38',
    'wygon': '#63613A', 'bloto': '#59493A', 'bloto2': '#463A2D', 'bloto3': '#665640', 'bloto_c': '#3E3226', 'dno': '#2F3426',
    # water and what floats on it
    'woda': '#33483A', 'woda2': '#4C5A40', 'woda3': '#263A34', 'kaluza': '#39443A', 'rzesa': '#6D7B35', 'rzesa2': '#586A30',
    'lisc_w': '#48602F', 'lisc_w2': '#587038', 'lisc_z': '#7F8148', 'lisc_s': '#34452A', 'platek_r': '#9A6B80', 'platek_b': '#C6BFA8',
    'srodek': '#B98F35', 'skrzek': '#A9B79A', 'kropka': '#22261F', 'ikra': '#A6B75A',
    # the stone toads
    'skora': '#66674F', 'skora2': '#777658', 'skora_c': '#4B4D3E', 'gardlo': '#7D7859', 'paszcza': '#744D3E', 'bursztyn': '#94661F',
    'zrenica': '#17130F', 'skora_m': '#7A7C61', 'gardlo_c': '#3A342B', 'suche': '#6E675A', 'suche2': '#5A5449', 'suche_c': '#3B362F',
    # the stump, willows, timber
    'kora': '#4E4335', 'kora2': '#5E5140', 'kora_c': '#372F25', 'drewno_w': '#6B5641', 'drewno_w2': '#5A4632', 'slom': '#8E7A54',
    'wierzba': '#51473A', 'wierzba2': '#5E5344', 'wit': '#6B7A3C', 'wit2': '#596A33', 'wit3': '#7D8848', 'deska': '#75664F',
    'deska2': '#625541', 'belka': '#463A2D', 'belka2': '#5C4B38', 'lina': '#9A8963',
    # reeds, flowers
    'trzcina': '#838749', 'trzcina2': '#66733C', 'sucha': '#A2966A', 'palka': '#4B3324', 'kwiat_z': '#C09C3A', 'kwiat_f': '#665F92',
    # mushrooms
    'kapelusz': '#7C5130', 'kapelusz2': '#5F3E28', 'kapelusz_r': '#8F3A2A', 'kapelusz_r2': '#6E2F25', 'krem': '#B7A985',
    'trzon': '#A0947A', 'huba': '#A2713F', 'huba2': '#7D5230', 'swiecik': '#8CCB9A', 'swiecik2': '#64A884',
    # what the toads leave, the snarers' gear
    'osc': '#B9B094', 'muszla': '#8A6F4E', 'muszla2': '#A68C66', 'skrzydlo': '#9FA58E', 'chityna': '#33402F', 'chityna2': '#4F4A2C',
    'wiklina': '#8E7750', 'wiklina2': '#6F5B3E', 'skora_z': '#7B6348', 'skora_z2': '#67503A', 'skora_z3': '#86512F', 'sloj': '#93A287',
    # stone, metal, light
    'skala': '#6C7065', 'skala2': '#595E55', 'skala_c': '#4A4F48', 'zelazo': '#3A3B3C', 'miedz': '#8A6238', 'zloto': '#B08C3C',
    'siec': '#A89C78', 'ogien': '#FFB35C', 'swietlik': '#E6EE86',
}
EMIT = {'swiecik': 0.9, 'swiecik2': 0.8, 'ogien': 3.0, 'swietlik': 3.0, 'ikra': 0.7}
ROUGH = {'skora_m': 0.6, 'woda': 0.12, 'woda2': 0.18, 'woda3': 0.1, 'kaluza': 0.1, 'skrzek': 0.15, 'lisc_w': 0.55, 'lisc_w2': 0.55, 'zloto': 0.45, 'miedz': 0.5,
         'bursztyn': 0.25, 'sloj': 0.2, 'chityna': 0.4, 'chityna2': 0.4}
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


def limb(m, a, b_, r1, r2, n=5, closed=False):
    """Tapered round timber/branch from a (radius r1) to b (radius r2). The end at a stands in the ground or in what it
    grows from, so it is left open; `closed` for one that shows."""
    a, b_ = Vector(a), Vector(b_)
    d = b_ - a
    M = Matrix.Translation(a) @ d.to_track_quat('Z', 'Y').to_matrix().to_4x4()
    ring = lambda r_, h: [M @ Vector((r_ * math.cos(math.tau * (i + 0.5) / n), r_ * math.sin(math.tau * (i + 0.5) / n), h)) for i in range(n)]
    A = ring(r1, 0)
    B = ring(r2, d.length) if r2 > 0.001 else None
    for i in range(n):
        j = (i + 1) % n
        poly(m, [A[i], A[j], B[j], B[i]] if B else [A[i], A[j], M @ Vector((0, 0, d.length))])
    if B:
        poly(m, B)
    if closed:
        poly(m, A[::-1])


def tube(ms, P, R, n=8, seed=0.0, tip=None):
    """A trunk or bough skinned over the points P (radii R) with one turn of facets all along; its start stays open."""
    P = [Vector(p) for p in P]
    f = Vector((1.0, 0.3, 0.0))
    rings = []
    for i, p in enumerate(P):
        d = (P[min(i + 1, len(P) - 1)] - P[max(i - 1, 0)]).normalized()
        u = (f - d * f.dot(d)).normalized()
        v = d.cross(u)
        rings.append([p + (u * math.cos(math.tau * k / n) + v * math.sin(math.tau * k / n)) * R[i] * (1 + 0.13 * math.sin(k * 2.3 + seed + i * 0.35)) for k in range(n)])
    for i in range(len(P) - 1):
        for k in range(n):
            q = [rings[i][k], rings[i][(k + 1) % n], rings[i + 1][(k + 1) % n], rings[i + 1][k]]
            m = ms[(k * 3 + i) % len(ms)] if k % 3 == 0 else ms[0]
            poly(m, q[:3])
            poly(m, [q[0], q[2], q[3]])
    e = P[-1] + (P[-1] - P[-2]).normalized() * (tip if tip is not None else R[-1] * 0.4)
    for k in range(n):
        poly(ms[-1], [rings[-1][k], rings[-1][(k + 1) % n], e])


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
DRY = [(PX, PY, 16.8), (SX, SY, 16.0), (4.6, 15.4, 7.2), (-51.0, 8.0, 5.0), (50.5, 7.0, 5.0)]     # kept out of the water
WAY = [(0, -62.5), (0.8, -54), (-0.4, -46), (0, -38)]
BRIDGE = [(14.2, -19.0), (22.5, -14.0), (32.5, -18.5), (41.0, -10.5), (37.5, 1.0), (28.5, 4.5), (20.5, 5.6), (13.0, 7.6), (7.5, 13.0)]
PADS = [(-3.5, -3.6, 4.6), (4.2, 3.6, 4.2), (-6.2, 6.6, 5.6), (-17.0, 1.5, 5.0), (-28.5, 6.5, 6.0), (-36.0, -8.5, 4.6),
        (-38.0, 17.0, 5.0), (-26.0, 24.0, 4.4), (-41.0, -23.5, 4.8), (14.2, -0.6, 3.8), (31.0, -7.0, 5.2),
        (36.5, -27.0, 4.6), (37.0, 23.5, 5.4), (46.5, -17.0, 4.0), (27.0, 17.8, 4.0)]
WILLOWS = [(-51.0, 9.0, 41.0, (13.0, -2.0), 1), (50.5, 8.5, 36.0, (-10.0, 3.0), 2), (-47.5, -36.0, 24.0, (6.0, 4.5), 3),
           (31.0, 47.0, 34.0, (6.0, -5.0), 4)]
PUNT = (-27.0, -13.0, 1.0)


def smooth(t):
    t = max(0.0, min(1.0, t))
    return t * t * (3 - 2 * t)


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


def jamb(P):
    """The doorway's cut wood, always looking into the doorway."""
    P = [Vector(p) for p in P]
    c = sum(P, Vector()) / 4
    n = (P[1] - P[0]).cross(P[2] - P[0])
    poly('drewno_w2', P if n.dot(Vector((SX, SY - 12, 3.0)) - c) > 0 else P[::-1])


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
                    jamb([O[q[0]][q[1]], O[e[0]][e[1]], I[e[0]][e[1]], I[q[0]][q[1]]])
                if not door(j, k):
                    jamb([O[j][k + 1], O[j][k], I[j][k], I[j][k + 1]])
                if not door(i, k + 1):
                    jamb([O[i][k + 1], O[j][k + 1], I[j][k + 1], I[i][k + 1]])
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
    for n, (deg, L, h0, bend, r0) in enumerate(((0, 17, 9.5, 2.0, 2.2), (34, 14, 9.0, 1.5, 2.0),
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
            limb('kora' if (n + i) % 2 else 'kora2', P[i], P[i + 1], R_[i], R_[i + 1], 6)
            if i:
                blob('kora', P[i], (R_[i] * 1.02,) * 3, n * 7 + i, 6)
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
        N = 5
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
    pts = [(r * math.cos(i * math.pi / 3), r * math.sin(i * math.pi / 3), 0) for i in range(6)]
    pts += [(r * 0.62 * math.cos(i * math.pi / 2), r * 0.62 * math.sin(i * math.pi / 2), r * 0.55) for i in range(4)]
    hull('swiecik' if seed % 2 else 'swiecik2', pts, mtx(t, (lean[1] * -0.2, lean[0] * 0.2, 0)))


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
    for k, (t, da, s) in enumerate(((0.30, 2.6, 1.15),)):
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
        blob(('wit', 'wit2', 'wit3')[k % 3], m + Vector((0, 0, s * 0.3)), (s * 1.15, s * 1.1, s * 0.62), seed * 31 + k, 10)
        blob(('wit2', 'wit', 'wit')[k % 3], e + Vector((0, 0, 0.3)), (s * 0.95, s * 0.95, s * 0.55), seed * 37 + k, 10)
        for q in range(5):
            b = a + rr.uniform(-1.5, 1.5)
            c = (e if q < 4 else m) + Vector((math.cos(b), math.sin(b), 0)) * s * rr.uniform(0.42, 0.7)
            low = max(gz(c.x, c.y), WAT) + rr.uniform(1.0, 5.0)
            if math.hypot(c.x - PX, c.y - PY) < PR + 1 or (abs(c.x) < 9 and c.y < PY):
                low = max(low, 13.0)
            L = min(h * rr.uniform(0.3, 0.5), c.z - low)
            if L > 2:
                strand(c + Vector((0, 0, 0.2)), L, rr.uniform(1.1, 2.0), ('wit', 'wit2', 'wit3')[q % 3], rr.uniform(-0.8, 0.8), b + math.pi / 2)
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
    n = 13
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
    while n < 26:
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
                                      (39.5, 26.0, 2.0, 'platek_r'), (-42.5, -26.0, 1.8, 'platek_r'))):
        lily((x, y, WAT + 0.4 - 0.1 * s), s, m, 200 + k)
    for k, (x, y, s, m) in enumerate(((-23.5, -2.5, 1.5, 'platek_r'), (-12.5, 1.0, 1.3, 'platek_b'), (10.5, 0.5, 1.4, 'platek_r'), 
                                      (-44.0, -13.0, 1.3, 'platek_b'))):
        lily((x, y, WAT - 0.04 - 0.1 * s), s, m, 230 + k)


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
                twig('belka', a, b, 0.24)
        if i == n - 1 and i % 3:       # the stringers run on to the last board, a sill beam under it bedded in the mud
            for a, b in zip(prevs, cur):
                twig('belka', a, b, 0.24)
        if i in (n - 1, n - 4):
            e = [p.to_3d() + v.to_3d() * s * 2.3 for s in (-1, 1)]
            beam('belka', (e[0].x, e[0].y, z - 0.42), (e[1].x, e[1].y, z - 0.42), 0.5, 0.5)
            for q in e:
                limb('belka', (q.x, q.y, FLOOR - 0.5), (q.x, q.y, z + 0.75), 0.42, 0.34, 6)
        if i % 3 == 0:
            prevs = cur
        if i % 7 == 3 and i < n - 4:                 # piles under the deck, leaning a little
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
        twig('lina', a - Vector((0, 0, 0.12)), c, 0.1)
        twig('lina', c, b - Vector((0, 0, 0.12)), 0.1)
    lamp(15.6, -22.6, PLZ, 5.6, (0.3, -0.2))
    lamp(38.9, -14.9, FLOOR, 9.0, (0.5, -0.2))
    lamp(31.4, 7.4, FLOOR, 8.6, (0.4, 0.3))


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
        limb('belka', a, b, 0.15, 0.12, 5, True)
        d = (b - a).normalized()
        u = d.cross(Vector((0, 0, 1))).normalized()
        cc = b + d * 1.5
        ring = [cc + d * 1.5 * math.cos(k * math.pi / 4 + math.pi) + u * 1.35 * math.sin(k * math.pi / 4 + math.pi) for k in range(8)]
        for k in range(8):
            beam('miedz', ring[k], ring[(k + 1) % 8], 0.17)
            w = ring[k].lerp(cc, 0.45) - Vector((0, 0, 1.9))
            w2 = ring[(k + 1) % 8].lerp(cc, 0.45) - Vector((0, 0, 1.9))
            tip = cc - Vector((0, 0, 3.1))
            twig('siec', ring[k], w, 0.05)
            twig('siec', w, tip, 0.05)
            twig('siec', w, w2, 0.05)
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
# ---------------------------------------------------------------- reeds, grass, frogspawn, fireflies
def blade(p, h, lean, a, m, w=0.24):
    limb(m, p, (p[0] + math.cos(a) * lean, p[1] + math.sin(a) * lean, p[2] + h), w, 0.0, 3)


def cattail(x, y, z, h, rr, s=1.0):
    a = rr.uniform(0, 6.28)
    l_ = rr.uniform(0.2, 1.0)
    t = Vector((x + math.cos(a) * l_, y + math.sin(a) * l_, z + h))
    b = Vector((x, y, z))
    limb('trzcina2', b, t, 0.17 * s, 0.06, 3)
    limb('palka', b.lerp(t, 0.74), b.lerp(t, 0.92), 0.38 * s, 0.34 * s, 5, True)


def walkway(x, y, padd=0.0):
    return math.hypot(x - PX, y - PY) < 16.3 + padd or (abs(x) < 7.5 + padd and y < PY) or dseg(x, y, BRIDGE) < 3.0 + padd or math.hypot(x - SX, y - (SY - 14)) < 7 + padd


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
        if edge(x, y) > 0.95 or shore(x, y) > -0.5 or walkway(x, y, p - 0.8) or math.hypot(x - SX, y - SY) < 11.5 or mud(x, y) > 0.3 or math.hypot(x - EL[0], y - EL[1]) < 17.5:
            return False
        if dseg(x, y, [(DRAG[0] - 2.5, DRAG[1]), (DRAG[0] + 5, DRAG[1] + 1)]) < 6.2 or any(math.hypot(x - b[0], y - b[1]) < 4.2 for b in BONES) \
                or math.hypot(x + 20.6, y + 49.3) < 11.5 or math.hypot(x - 20.6, y + 52.2) < 10.5 or math.hypot(x - WIL[0], y - WIL[1]) < 6:
            return False
        t = top(T, x, y, 14)
        return t is None or t < gz(x, y) + 0.05
    for g, want in (('trawy', 54), ('kwiaty', 14)):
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
                        twig('trawa2', (fx, fy, gz(fx, fy) - 0.1), (fx, fy, c[2] + h - 0.4), 0.05)
                        hull(col, [(fx - s, fy - s * 0.6, c[2] + h), (fx + s, fy - s * 0.6, c[2] + h), (fx, fy + s, c[2] + h), (fx, fy, c[2] + h - 0.5)])
            n += 1
        print(g, n, tries)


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


# ---------------------------------------------------------------- v02: the sculptor (a distance field cut into facets)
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


def sculpt(f, lo, hi, res, want, paint, floor=None):
    """Cut the field into about `want` facets; paint(middle, normal) -> material; facets under `floor` are left out."""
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
    for t in m2.loop_triangles:
        a, b, c = (vs[i] for i in t.vertices)
        n = (b - a).cross(c - a)
        if n.length < 1e-6 or (floor is not None and max(a.z, b.z, c.z) < floor):
            continue
        poly(paint((a + b + c) / 3, n.normalized()), [a, b, c])
    ev.to_mesh_clear()
    bpy.data.objects.remove(ob)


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


def ss(a, b, k):
    return -su(-a, b, k)


def hide_paint(seed, belly=None, mouth=None, wet=0.6, shine=None, inner='paszcza'):
    """The stone toad's skin: moss where rain lies, bare darker flanks, pale lips and throat, a dark wet foot."""
    rr = random.Random(seed)

    def paint(c, n):
        if mouth and mouth(c, n):
            return inner
        k = math.sin(c.x * 0.7 + seed) + math.sin(c.y * 0.6 + c.z * 0.4) + rr.uniform(-0.5, 0.5)
        if shine and shine(c, n) and k < 0.35:
            return 'skora_m'
        if n.z > 0.62 and k > -0.9:
            return 'mech2' if k > 0.75 else 'mech'
        if belly and belly(c, n):
            return 'gardlo'
        if c.z < wet:
            return 'skora_c'
        return 'skora2' if k > 0.35 else 'skora_c' if k < -1.0 else 'skora'
    return paint


def wart(m, p, n, r, h, seed, sink=0.1, k=5):
    """A low blunt bump seated `sink` deep in the surface at p with the normal n; no underside."""
    n = Vector(n).normalized()
    t = n.cross(Vector((0.3, 0.2, 1.0) if abs(n.z) < 0.9 else (1.0, 0.1, 0.0))).normalized()
    b = n.cross(t)
    A = [p + (t * math.cos(math.tau * i / k + seed) + b * math.sin(math.tau * i / k + seed)) * r - n * sink for i in range(k)]
    B = [p + (t * math.cos(math.tau * i / k + seed) + b * math.sin(math.tau * i / k + seed)) * r * 0.55 + n * h for i in range(k)]
    for i in range(k):
        poly(m, [A[i], A[(i + 1) % k], B[(i + 1) % k], B[i]])
    poly(m, B)


def hand(c, a, L, zf, m='skora2', m2='skora', spread=(-0.95, -0.32, 0.3, 0.9), side=1, high=0.0):
    """A toad's front foot on the surface zf(x, y): a flat palm at c, four blunt fingers fanned round the heading a."""
    c = Vector((c[0], c[1], 0))
    P = []
    for r_, h in ((0.36, -0.08), (0.30, 0.13), (0.15, 0.24)):
        for i in range(6):
            t = math.tau * i / 6 + a
            q = c + Vector((math.cos(t), math.sin(t), 0)) * r_ * L
            P.append((q.x, q.y, zf(q.x, q.y) + high + h * L))
    hull(m2, P)
    for k, (da, l_) in enumerate(zip(spread, (0.82, 1.06, 1.0, 0.74))):
        t = a + da * side
        d, s = Vector((math.cos(t), math.sin(t), 0)), Vector((-math.sin(t), math.cos(t), 0))
        P = []
        for u, w, h in ((0.2, 0.10, 0.17), (0.84, 0.115, 0.11), (1.0, 0.075, 0.06)):
            q = c + d * u * l_ * L
            z = zf(q.x, q.y) + high
            P += [(*(q + s * w * L).xy, z - 0.07 * L), (*(q - s * w * L).xy, z - 0.07 * L),
                  (*(q + s * w * 0.55 * L).xy, z + h * L), (*(q - s * w * 0.55 * L).xy, z + h * L)]
        hull(m if k % 2 else m2, P)


def webfoot(heel, a, L, zf, m='skora2', web='skora_c', half=0.52, side=1):
    """A toad's long hind foot lying forward from the heel: five toes with the web stretched between them."""
    heel = Vector((heel[0], heel[1], 0))
    n = 5

    def at(t, u, h):
        q = heel + Vector((math.cos(t), math.sin(t), 0)) * u * L
        return Vector((q.x, q.y, zf(q.x, q.y) + h * L))
    A = [a + side * half * (-1 + 2 * i / (n - 1)) for i in range(n)]
    len_ = (0.62, 0.82, 0.98, 1.0, 0.76)
    edge_ = []
    for i in range(n):
        edge_.append((A[i], len_[i] * 0.93))
        if i < n - 1:
            edge_.append(((A[i] + A[i + 1]) / 2, (len_[i] + len_[i + 1]) * 0.41))
    c0 = at(a, 0.12, 0.12)
    for (t0, u0), (t1, u1) in zip(edge_, edge_[1:]):
        mid0, mid1 = at(t0, u0 * 0.55, 0.085), at(t1, u1 * 0.55, 0.085)
        e0, e1 = at(t0, u0, 0.035), at(t1, u1, 0.035)
        b0, b1 = at(t0, u0, -0.06), at(t1, u1, -0.06)
        for P in ([c0, mid0, mid1], [mid0, e0, e1, mid1], [e0, b0, b1, e1]):
            up = (P[1] - P[0]).cross(P[2] - P[0])
            out = Vector((math.cos(a), math.sin(a), 0)) if P[1] is b0 else Vector((0, 0, 1))
            P = P if up.dot(out) > 0 else P[::-1]
            if len(P) == 4:
                poly(web, P[:3])
                poly(web, [P[0], P[2], P[3]])
            else:
                poly(web, P)
    for i in range(n):
        P = []
        s = Vector((-math.sin(A[i]), math.cos(A[i]), 0))
        for u, w, h in ((0.04, 0.05, 0.17), (0.88, 0.056, 0.09), (1.0, 0.035, 0.05)):
            q = at(A[i], u * len_[i], 0.0)
            P += [q + s * w * L - Vector((0, 0, 0.06 * L)), q - s * w * L - Vector((0, 0, 0.06 * L)), q + Vector((0, 0, h * L))]
        hull(m, P)


def toad_arch(u, Z):
    """Signed distance or so to the mouth's arch (u, z), > 0 outside: wide, flat-topped, its corners down at the ground."""
    return (np.abs(u / 11.6) ** 2.5 + np.abs(Z / 9.6) ** 2.5) ** (1 / 2.5) * 9.8 - 9.8


def great_toad():
    """The landmark: an ancient toad of stone grown into the stump's foot, its gaping mouth the way into the hall."""
    global G
    G = 'glowa'
    def f(X, Y, Z):
        u = X - SX
        d = ell(u, Y, Z, (0, 16, 8.5), (15.5, 9.5, 8.2))
        d = su(d, ell(u, Y, Z, (0, 11.5, 12.0), (9.0, 5.5, 3.4)), 2.0)                       # the snout
        for s in (-1, 1):
            d = su(d, ell(u, Y, Z, (s * 14.0, 14.5, 3.4), (4.6, 5.2, 6.4)), 2.2)            # jowls
            d = su(d, ell(u, Y, Z, (s * 9.6, 11.6, 16.2), (4.4, 4.1, 3.7)), 1.2)            # brows
            d = su(d, ell(u, Y, Z, (s * 12.5, 19.5, 12.5), (4.6, 5.0, 3.2)), 1.5)           # the glands behind the eyes
            d = su(d, ell(u, Y, Z, (s * 13.4, 20.5, 4.5), (3.6, 5.6, 7.0)), 1.6)            # the neck, closed onto the stump
            d = su(d, cap(u, Y, Z, (s * 16.5, 17.5, 5.5), (s * 21.6, 16.0, 4.6), 3.6, 2.7), 1.6)
            d = su(d, cap(u, Y, Z, (s * 21.8, 16.0, 4.6), (s * 21.2, 11.4, -0.9), 2.5, 1.75), 1.0)
        arch = toad_arch(u, Z)
        yf = 16 - 9.5 * np.sqrt(np.clip(1 - (u / 15.5) ** 2 - ((Z - 8.5) / 8.2) ** 2, 0, 1))
        yf = np.where(Z < 8.5, np.minimum(yf, 12.5), yf) - 0.5
        d = su(d, np.sqrt((arch - 0.9) ** 2 + np.clip(np.abs(Y - yf) - 0.6, 0, None) ** 2) - 0.95, 0.7)     # the rolled lip
        d = ss(d, arch, 0.5)                                                                 # the gape
        for s in (-1, 1):
            d = ss(d, ell(u, Y, Z, (s * 2.5, 6.2, 13.2), (0.75, 1.3, 0.5)), 0.4)             # nostrils
            lid = Z - (16.75 + 0.3 * (np.abs(u) - 10.3))                                   # heavy lids, low at the snout
            d = ss(d, np.maximum(ell(u, Y, Z, (s * 10.4, 7.8, 15.9), (2.9, 2.6, 2.3)), lid), 0.3)
        hall_ = np.sqrt((X - SX - LEAN[0] * Z) ** 2 + (Y - SY - LEAN[1] * Z) ** 2) - 10.6
        return np.maximum(d, -hall_)
    inside = lambda c, n: toad_arch(np.float64(c.x - SX), np.float64(c.z)) < 0.9 and (Vector((c.x - SX, 0, c.z - 1)).dot(n) < -0.3)
    lips = lambda c, n: toad_arch(np.float64(c.x - SX), np.float64(c.z)) < 2.0 or (c.z < 5 and n.z < -0.2)
    # wet stone, where the light slides off: over the eyes, along the snout's ridge and down the back
    wetskin = lambda c, n: 0.35 < n.z < 0.86 and (c.z > 15.5 or abs(c.x - SX) < 9 and 10.5 < c.z and c.y < 13 or abs(c.x - SX) > 10 and c.z > 10.5)
    sculpt(f, (-25.5, 2.0, -2.6), (29.5, 27.0, 21.5), 0.62, 1620, hide_paint(3, lips, inside, 0.2, wetskin), -2.2)
    for s in (-1, 1):                    # amber eyes under heavy lids
        c = Vector((SX + s * 10.3, 9.9, 15.7))
        blob('bursztyn', c, (2.45, 2.3, 2.2), 11, 20, (0, 0, 0))
        n = Vector((s * 0.35, -0.93, 0.05)).normalized()
        t = Vector((-n.y, n.x, 0))
        hull('zrenica', [c + n * 1.7 + t * a + Vector((0, 0, b + 0.1)) for a, b in ((-1.3, 0), (-0.6, 0.42), (0.6, 0.42), (1.3, 0), (0.6, -0.42), (-0.6, -0.42))]
             + [c + n * 2.27 + t * a + Vector((0, 0, b + 0.1)) for a, b in ((-0.55, 0.18), (0.55, 0.18), (0.55, -0.18), (-0.55, -0.18))])

    H = bvh(['glowa'])
    zw = lambda x, y: WAT - 0.12              # spread fingers at the waterline
    hand((SX - 21.2, 10.9), math.radians(-94), 5.6, zw, 'skora_m', 'skora2', side=-1)
    hand((SX + 21.2, 11.3), math.radians(-52), 5.2, zw, 'skora_m', 'skora2')
    rr = random.Random(5)
    seats = [(s * u, y, r) for s in (-1, 1) for u, y, r in (
        (12.6, 19.0, 1.25), (14.6, 17.4, 0.9), (11.2, 16.6, 0.8), (13.4, 14.6, 0.7), (15.6, 20.2, 0.8), (9.0, 13.4, 0.75), (7.4, 9.8, 0.65),
        (6.2, 14.4, 0.8), (3.0, 12.4, 0.6), (17.0, 15.2, 0.75), (10.6, 11.2, 0.6))] + [(-4.6, 17.0, 0.95), (4.4, 16.6, 1.05), (0.9, 9.4, 0.5), (-1.6, 14.8, 0.55)]
    for k, (u, y, r) in enumerate(seats):
        h = H.ray_cast(Vector((SX + u + rr.uniform(-0.4, 0.4), y + rr.uniform(-0.4, 0.4), 40)), Vector((0, 0, -1)))
        if h[0] and h[0].z > 3:
            wart('skora_m' if k % 3 else 'skora2', h[0], h[1], r, r * 0.42, k, 0.35 * r)
    for s in (-1, 1):                    # and on the cheeks and the forelegs, seen from the plaza
        for k, (u, z, r) in enumerate(((12.6, 9.6, 0.7), (14.8, 7.4, 0.85), (13.4, 5.2, 0.55), (16.0, 4.6, 0.6), (21.4, 3.4, 0.6))):
            h = H.ray_cast(Vector((SX + s * u, -6, z)), Vector((0, 1, 0)))
            if h[0]:
                wart('skora_m' if k % 2 else 'skora2', h[0], h[1], r, r * 0.4, k, 0.35 * r)

    # the old tree's roots crept over the stone, moss beards on the lip
    G = 'korzenie'
    for pts, r0 in (([(1.0, 18.5), (0.2, 14.5), (1.4, 10.5), (0.4, 7.6)], 0.95), ([(7.5, 18.0), (8.0, 14.6), (6.6, 10.6), (7.6, 8.2)], 0.7),
                    ([(-5.5, 18.0), (-3.6, 14.0), (-4.4, 10.0), (-3.4, 7.8)], 0.75), ([(-9.5, 21.5), (-14.5, 17.5), (-17.0, 13.2), (-16.2, 9.6)], 1.0),
                    ([(13.5, 21.5), (17.8, 17.8), (20.4, 14.4), (19.4, 10.2)], 0.9)):
        line = []
        for q in catmull(pts, 2.0):
            z = top(H, q.x, q.y)
            if z is None or line and z < line[-1].z - 4.5:
                break
            line.append(Vector((q.x, q.y, z + 0.12)))
        n = len(line) - 1
        for i in range(n):
            limb('kora' if i % 3 else 'kora2', line[i], line[i + 1], r0 * (1 - 0.72 * i / n), r0 * (1 - 0.72 * (i + 1) / n), 5)
    G = 'glowa'
    for k in range(9):
        u = (-9.6, -8.3, -5.2, -3.9, 0.9, 2.2, 5.6, 8.4, 9.7)[k]
        z = 9.6 * (1 - abs(u / 11.6) ** 2.5) ** 0.4
        h = H.ray_cast(Vector((SX + u, -4, z + 0.9)), Vector((0, 1, 0)))
        if h[0] is None:
            continue
        p, L, w = h[0] + Vector((0, 0.35, 0.3)), (2.3, 1.2, 0.8, 1.6, 0.6, 1.1, 0.8, 1.7, 1.2)[k], (1.1, 0.8, 1.3, 0.9, 1.4, 0.9, 1.5, 1.2, 0.8)[k]
        hull('mech' if k % 3 else 'mech2', [p + Vector((-w, -0.45, 0)), p + Vector((w, -0.45, 0)), p + Vector((-w, 0.3, 0)), p + Vector((w, 0.3, 0)),
                                             p + Vector((-w * 0.6, -0.5, -L * 0.55)), p + Vector((w * 0.6, -0.5, -L * 0.55)), p + Vector((-w * 0.45, -0.25, -L)), p + Vector((w * 0.2, -0.25, -L * 0.86))])


def stone_toad(x, y, rz, s, seed, tilt=(0.0, 0.0), sink=0.8, want=760):
    """A squatting toad of weathered stone, half sunken: they flank the way in. The body is sculpted down into the ground;
    the limbs are its own: bent forelegs on four blunt fingers, the hind legs folded, their long webbed feet forward."""
    M = mtx((x, y, gz(x, y) - sink * s), (tilt[0], tilt[1], rz)) @ Matrix.Scale(s, 4)
    Mi = np.array(M.inverted())

    def f(X, Y, Z):
        x_, y_, z_ = (Mi[i][0] * X + Mi[i][1] * Y + Mi[i][2] * Z + Mi[i][3] for i in range(3))
        d = ell(x_, y_, z_, (0, 2.0, 3.0), (3.9, 4.6, 3.7))
        d = su(d, ell(x_, y_, z_, (0, 1.5, 0.0), (4.2, 5.4, 2.4)), 1.0)                     # the belly spread on the ground
        d = su(d, ell(x_, y_, z_, (0, -1.9, 4.2), (3.8, 3.2, 2.2)), 0.9)
        for q in (-1, 1):
            d = su(d, ell(x_, y_, z_, (q * 2.35, -2.3, 6.0), (1.35, 1.35, 1.25)), 0.35)
            d = su(d, cap(x_, y_, z_, (q * 3.1, 4.4, 1.3), (q * 4.5, 0.9, 2.4), 2.1, 1.4), 0.35)       # the thigh, knee up
            d = ss(d, ell(x_, y_, z_, (q * 2.75, -3.45, 6.1), (0.85, 0.75, 0.62)), 0.15)
            d = ss(d, ell(x_, y_, z_, (q * 0.7, -5.2, 5.0), (0.22, 0.5, 0.18)), 0.1)
        line = np.abs(z_ - (3.75 - 0.055 * x_ ** 2)) - 0.36                                    # the wide mouth's line
        d = np.maximum(d, -np.maximum(np.maximum(line, y_ + 1.2), -d - 0.55))
        return d * s
    R_ = 7.6 * s
    glow = lambda c, n: 0.3 < n.z < 0.8 and c.z > gz(x, y) + 4.2 * s
    crease = lambda c, n: (lambda v: abs(v[2] - 3.75 + 0.055 * v[0] ** 2) < 0.62 and v[1] < -1.0 and (abs(n.z) > 0.5 or v[1] > -1.6 or abs(v[2] - 3.75 + 0.055 * v[0] ** 2) < 0.2))(Mi @ np.array((*c, 1)))
    p = hide_paint(seed, lambda c, n: n.z < 0.25 and (Mi @ np.array((*c, 1)))[1] < -0.8 and (Mi @ np.array((*c, 1)))[2] < 3.7, crease, -99, glow, 'gardlo_c')
    n0 = {m: len(b.faces) for m, b in BM.get(G, {}).items()}
    sculpt(f, (x - R_, y - R_, gz(x, y) - 2.4), (x + R_, y + R_, gz(x, y) + 8.6 * s), 0.36 * s, want, p, gz(x, y) - 1.8)
    T = BVHTree.FromPolygons(*(lambda F: ([v.co.copy() for g in F for v in g.verts], [tuple(range(sum(len(h.verts) for h in F[:i]), sum(len(h.verts) for h in F[:i + 1]))) for i in range(len(F))]))(
        [g for m, b in BM[G].items() for g in list(b.faces)[n0.get(m, 0):]]))
    up = (M.to_3x3() @ Vector((0, 0, 1))).normalized()
    for k, (u, v, r) in enumerate(((2.6, 0.6, 0.5), (-2.7, 0.9, 0.55), (1.5, 2.8, 0.42), (-1.3, 2.2, 0.36), (2.6, 3.4, 0.34), (-2.5, 3.6, 0.4), (0.3, 0.4, 0.3), (-0.4, 4.4, 0.36), (1.2, -2.6, 0.28), (-1.0, -3.4, 0.24))):
        h = T.ray_cast(M @ Vector((u, v, 12)), -up)
        if h[0]:
            wart('skora_m' if k % 3 else 'skora2', h[0], h[1], r * s, r * 0.42 * s, k, 0.35 * r * s)
    fx, fy = (M.to_3x3() @ Vector((0, -1, 0))).xy
    head = math.atan2(fy, fx)
    for q in (-1, 1):
        # the foreleg: shoulder, elbow out, wrist set down in front of it
        sh, el = M @ Vector((q * 2.9, -1.2, 3.1)), M @ Vector((q * 4.6, -2.1, 2.5))
        w = M @ Vector((q * 4.3, -4.3, 0))
        w.z = gz(w.x, w.y) + 0.42 * s
        limb('skora', sh, el, 1.25 * s, 1.0 * s, 6)
        blob('skora2', el, (1.04 * s,) * 3, 3 + q, 8)
        limb('skora2', el, w, 0.95 * s, 0.62 * s, 6)
        hand((w.x, w.y), head + q * 0.12, 2.5 * s, gz, 'skora2', 'skora', side=q)
        # the hind leg folded: knee, shin back down to the heel, the webbed foot forward beside the body
        kn, he = M @ Vector((q * 4.75, 0.7, 2.6)), M @ Vector((q * 5.35, 4.3, 0))
        he.z = gz(he.x, he.y) + 0.4 * s
        limb('skora', kn, he, 1.05 * s, 0.62 * s, 6)
        blob('skora2', kn, (1.12 * s, 1.12 * s, 1.0 * s), 5 + q, 10)
        blob('skora', he, (0.72 * s, 0.72 * s, 0.6 * s), 8 + q, 8)
        webfoot((he.x, he.y), head + q * 0.42, 5.0 * s, gz, 'skora2', 'skora_c', 0.42, q)
    for q in (-1, 1):                    # dull amber left in the sockets
        blob('bursztyn', M @ Vector((q * 2.7, -3.0, 6.05)), (0.72 * s,) * 3, 4, 10)
        hull('zrenica', [M @ Vector((q * 2.7 + u + q * 0.12, v, 6.08 + w)) for u, v, w in ((-0.4, -3.6, 0), (0.4, -3.6, 0), (0, -3.72, 0.13), (0, -3.72, -0.13), (0, -3.4, 0))])


# ---------------------------------------------------------------- v02: the ground, its mud in it
EL = (50.0, -50.0, 16.4)                 # the Elite's place: trodden mud, the snarers' gear round it
ELR = 26.5
LURE = [(2, -45), (13, -40.5), (27, -41.5), (40, -48)]          # the beaten way from the gate to it


def outline(a):
    k = 1 + 0.03 * math.sin(3 * a + 0.4) + 0.022 * math.sin(5 * a + 1.4) - 0.03
    x, y = RX * k * math.cos(a), RY * k * math.sin(a)
    r, L = math.hypot(x, y), math.hypot(EL[0], EL[1])
    t = math.atan2(y, x)
    o = abs((t - math.atan2(EL[1], EL[0]) + math.pi) % (2 * math.pi) - math.pi)
    rad = ELR * (1 + 0.04 * math.sin(9 * t))
    if L * math.sin(min(o, 1.5)) < rad:
        r = max(r, L * math.cos(o) + math.sqrt(rad ** 2 - (L * math.sin(o)) ** 2))
    return r * math.cos(t), r * math.sin(t)


def land(x, y):
    f = smooth((1 - edge(x, y)) / 0.2)
    dry = smooth(-shore(x, y) / 9)
    back = smooth((y - 18) / 26) * 6.5 + smooth((abs(x) - 44) / 14) * 2.6 * smooth((y + 24) / 18)
    calm = smooth((math.hypot(x - PX, y - PY) - 17) / 8) * smooth((abs(x) - 7) / 6 if y < PY else 1)
    de = math.hypot(x - EL[0], y - EL[1])
    calm *= smooth((de - 17.5) / 6) * smooth((dseg(x, y, LURE) - 5) / 5)
    hall = smooth((math.hypot(x - SX, y - SY) - 14) / 8)
    bump = 0.6 * math.sin(x * 0.31 + 1) * math.cos(y * 0.28) * dry
    a = math.atan2(y - EL[1], x - EL[0])
    berm = 0.75 * math.exp(-((de - 19.6) / 1.5) ** 2) * smooth((math.cos(a - 0.0) + 0.45) / 0.5)      # the wallow's pushed-up rim
    return PLZ + ((back * dry * hall) + bump * hall) * f * calm + berm - 1.2 * (1 - smooth((1 - edge(x, y)) / 0.05))


def mud(x, y):
    """How trodden the ground is, 0..1: the plaza, the ways, the hall's porch, the Elite's wallow; ragged at its edges."""
    w = 1.6 * math.sin(x * 0.55 + y * 0.21) + 1.3 * math.sin(y * 0.63 - x * 0.3 + 2)
    k = 1 - smooth((math.hypot((x - PX) / 1.08, y - PY) - 7.5 + w) / 6.5)
    k = max(k, 1 - smooth((dseg(x, y, WAY) - 2.4 + 0.6 * w) / 4.0), 0.85 * (1 - smooth((dseg(x, y, LURE) - 1.6 + 0.6 * w) / 4.0)))
    k = max(k, 1 - smooth((math.hypot(x - SX, (y - SY + 14) * 1.5) - 6 + 0.5 * w) / 4))
    de = math.hypot(x - EL[0], y - EL[1])
    return max(k, 1 - smooth((de - 12.5 + w) / 5.0))


def mud_line(th, gap=2.1):
    """Points along the trodden mud's edge, where mud() crosses th: the turf's facets follow it, so the edge reads clear."""
    st, out = 1.0, []
    V = {}
    for i in range(-30, 80):
        for j in range(-78, 4):
            V[i, j] = mud(i * st, j * st)
    for (i, j), v in V.items():
        for di, dj in ((1, 0), (0, 1)):
            w = V.get((i + di, j + dj))
            if w is None or (v < th) == (w < th):
                continue
            t = (th - v) / (w - v)
            p = ((i + di * t) * st, (j + dj * t) * st)
            if edge(*p) < 0.955 and shore(*p) < -1.6 and all(math.hypot(p[0] - q[0], p[1] - q[1]) > gap for q in out):
                out.append(p)
    return out


def ground():
    global G, LAND
    rr = random.Random(3)
    pts = [outline(2 * math.pi * i / 76) for i in range(76)]
    pts += contour(0.0) + contour(1.9)
    rims = [p for th in (0.58, 0.24) for p in mud_line(th)]
    pts += rims

    def near_mud(x, y):
        return min(math.hypot(x - PX, y - PY) - 13.5, math.hypot(x - EL[0], y - EL[1]) - 20, dseg(x, y, WAY) - 6.5, dseg(x, y, LURE) - 5.5) < 0
    for st, fine in ((6.0, False), (2.9, True)):
        for i in range(-36, 37):
            for j in range(-40, 41):
                x = i * st + (j % 2) * st / 2 + rr.uniform(-0.2, 0.2) * st
                y = j * st * 0.9 + rr.uniform(-0.18, 0.18) * st
                if edge(x, y) < 0.965 and not -1.4 < shore(x, y) < 3.6 and near_mud(x, y) == fine \
                        and all((x - a) ** 2 + (y - b) ** 2 > (2.0 if fine else 6.0) for a, b in rims):
                    pts.append((x, y))
    v2, _, tr, *_ = delaunay_2d_cdt([Vector(p) for p in pts], [], [], 0, 1e-3)
    zs = [ground_z(p.x, p.y) for p in v2]
    for t in tr:
        P = [Vector((v2[i].x, v2[i].y, zs[i])) for i in t]
        c = (P[0] + P[1] + P[2]) / 3
        if (P[1] - P[0]).cross(P[2] - P[0]).z < 0:
            P.reverse()
        if (P[1] - P[0]).cross(P[2] - P[0]).length < 1e-4 or edge(c.x, c.y) > 1.0:
            continue
        s = shore(c.x, c.y)
        k = math.sin(c.x * 0.09 + 0.7) + math.sin(c.y * 0.12 - 0.4) + rr.uniform(-0.55, 0.55) * smooth((min(dseg(c.x, c.y, WAY), math.hypot(c.x - PX, c.y - PY) - 10) - 8) / 14)
        e = edge(c.x, c.y)
        thin = smooth((0.985 - e) / 0.2)          # the way frays into the meadow at the turf's rim, no cut end
        w = mud(c.x, c.y) * (0.12 + 0.88 * thin) + rr.uniform(-0.03, 0.03) * (1 + 3 * (1 - thin))
        if s > 1.6:
            m = 'dno'
        elif s > -0.35:
            m = 'bloto2'
        elif w > 0.58 or s > -1.3:
            m = 'bloto2' if math.sin(c.x * 0.5) + math.sin(c.y * 0.6 + 1) + rr.uniform(-0.5, 0.5) > 0.75 else 'bloto'
        elif w > 0.24:
            m = 'bloto3'
        elif s > -2.4 and k > 0:
            m = 'wygon'
        elif e > 0.93:
            m = 'skraj'
        elif e > 0.8 and c.y < -30:           # the turf lightens towards the meadow, no hard step
            m = 'trawa3'
        elif c.y > 34 and rr.random() < 0.5 or k > 1.1:
            m = 'mech'
        else:
            m = 'trawa3' if k > 0.45 else 'trawa' if k > -0.6 else 'trawa2'
        G = 'murawa'
        b = BM.setdefault(G, {}).setdefault(m, bmesh.new())
        b.faces.new([b.verts.new(p) for p in P])
        if max(p.z for p in P) > WAT and min(p.z for p in P) >= WAT:
            continue
        G = 'woda'
        b = BM.setdefault(G, {}).setdefault('woda2' if s < 3.0 else 'woda3' if s > 7.5 + k else 'woda', bmesh.new())
        b.faces.new([b.verts.new((p.x, p.y, WAT)) for p in P])
    LAND = bvh(['murawa'])


def print_(x, y, a, s, m='bloto_c'):
    """A webbed print pressed into the mud, the toes along `a`."""
    ca, sa = math.cos(a - math.pi / 2), math.sin(a - math.pi / 2)
    z = gz(x, y) + 0.13
    L = [(-0.28, -0.6), (0.28, -0.6), (0.5, 0.0), (0.62, 0.3), (0.62, 0.95), (0.25, 0.6), (0.0, 1.15), (-0.25, 0.6), (-0.62, 0.95), (-0.62, 0.3), (-0.5, 0.0)]
    P = [(x + (u * ca - v * sa) * s, y + (u * sa + v * ca) * s) for u, v in L]
    if all(abs(gz(*p) + 0.13 - z) < 0.12 for p in P):
        poly(m, [(p[0], p[1], z) for p in P])


def trodden():
    """Webbed prints of all sizes in the mud, puddles standing in it, clods along its edges."""
    global G
    G = 'sciezki'
    rr = random.Random(40)
    for k in range(11):          # a great one hopping home
        print_((1.5 if k % 2 else -1.5) + 0.4 * math.sin(k), -59 + k * 3.7, math.pi / 2 + rr.uniform(-0.2, 0.2), 1.25)
    for k in range(11):          # small ones all over the plaza
        a, d = k * 2.4, 3.5 + 8.5 * math.sqrt(k / 11)
        print_(PX + d * math.cos(a), PY + d * math.sin(a), a + rr.uniform(0.6, 2.4), rr.uniform(0.55, 0.95))
    for k in range(12):          # round the wallow
        a = k * math.tau / 12 + 0.2
        print_(EL[0] + 12.2 * math.cos(a), EL[1] + 11.6 * math.sin(a), a + math.pi / 2, 1.3 if k % 2 else 1.0)
    for x, y, r, sd in ((-4.5, -29.5, 2.3, 1), (6.5, -19.0, 1.7, 2), (3.5, -44, 1.3, 3), (46.5, -53.0, 3.6, 4), (54.5, -46.5, 2.3, 5), (57, -56, 1.6, 6)):
        q = random.Random(sd)
        n = 11
        ks = [q.uniform(0.75, 1.1) for _ in range(n)]
        P = [(x + r * 1.35 * ks[i] * math.cos(math.tau * i / n), y + r * ks[i] * math.sin(math.tau * i / n)) for i in range(n)]
        z = max(gz(*p) for p in P) + 0.1
        poly('kaluza', [(a, b, z) for a, b in P])
        for i in range(0, n, 4):
            a, b = P[i]
            if math.hypot(a - PX, b - PY) > 0:
                rock('bloto3', (a, b, z - 0.04), (0.5 * r ** 0.4, 0.38 * r ** 0.4, 0.2), sd * 20 + i, 7)


# ---------------------------------------------------------------- v02: what floats and what grows
def duckweed():
    global G
    G = 'rzesa'
    rr = random.Random(77)
    seeds = [(-22, -8, 6), (-44, 4, 6), (-31, 27, 6), (-12, 4, 4), (-44, -18, 5), (24, -2, 4), (44, -5, 4), (43, -28, 5), (27, -24, 4), (31, 25, 6),
             (42, 16, 5), (-36, 12, 5), (11, 5, 3)]
    n = 0
    for cx, cy, r in seeds:
        for _ in range(5):
            a, d = rr.uniform(0, 6.28), r * math.sqrt(rr.random())
            x, y, q = cx + d * math.cos(a) * 1.3, cy + d * math.sin(a), rr.uniform(0.7, 2.3)
            m = 7
            P = [(x + q * 1.3 * rr.uniform(0.7, 1.15) * math.cos(math.tau * i / m), y + q * rr.uniform(0.7, 1.15) * math.sin(math.tau * i / m)) for i in range(m)]
            if min(shore(*p) for p in P) < 0.7:
                continue
            z = WAT + 0.05 + 0.0021 * n
            poly('rzesa' if n % 3 else 'rzesa2', [(a_, b_, z) for a_, b_ in P])
            n += 1


def mushrooms():
    global G
    G = 'muchomory'
    toadstool(29.4, -58.2, 7.2, 3.1, 3, (0.8, -0.4))
    toadstool(-35.0, -44.6, 8.4, 3.6, 4, (-0.8, 0.2), True)
    toadstool(-32.6, -47.6, 3.6, 1.6, 15, (0.4, -0.5))
    toadstool(-19.0, 48.5, 11.0, 4.6, 5, (-0.8, -0.8))
    toadstool(-13.0, 53.0, 7.0, 3.0, 6, (0.5, -0.2), True)
    toadstool(-57.0, -12.0, 7.5, 3.3, 8, (0.7, 0.2))
    toadstool(47.5, 30.5, 9.5, 4.0, 9, (0.5, -0.8), True)


def toadstool(x, y, h, r, seed, lean=(0, 0), red=False):
    """An old bog mushroom: the cap drooping at a torn rim, a piece bitten out of it, dull flecks."""
    rr = random.Random(seed)
    z = gz(x, y)
    a, b, c = Vector((x, y, z - 0.5)), Vector((x + lean[0] * 0.2, y + lean[1] * 0.2, z + h * 0.45)), Vector((x + lean[0], y + lean[1], z + h))
    limb('trzon', a, b, r * 0.27, r * 0.17, 7)
    limb('trzon', b, c, r * 0.17, r * 0.13, 7)
    cyl('krem', b.lerp(c, 0.5) - Vector((0, 0, h * 0.06)), r * 0.34, h * 0.06, 7, r * 0.16)
    M = mtx(c - Vector((0, 0, r * 0.12)), (-lean[1] * 0.14, lean[0] * 0.14, rr.uniform(0, 6)))
    n = 9 if r > 2.5 else 7
    prof = ((1.0, -0.16), (0.9, 0.2), (0.62, 0.46), (0.26, 0.66))
    rag = [rr.uniform(0.86, 1.08) for _ in range(n)]
    drop = [rr.uniform(-0.16, 0.05) for _ in range(n)]
    bite = {rr.randrange(n)} | ({rr.randrange(n)} if r > 3 else set())
    for i in bite:
        rag[i] = 0.66
        drop[i] = 0.28
    R_ = [[M @ Vector((r * k * (rag[i] if j == 0 else min(1, rag[i] + 0.12) if j == 1 else 1) * math.cos(math.tau * i / n), r * k * (rag[i] if j == 0 else min(1, rag[i] + 0.12) if j == 1 else 1) * math.sin(math.tau * i / n),
                       r * (q + (drop[i] if j == 0 else 0)))) for i in range(n)] for j, (k, q) in enumerate(prof)]
    A, B = ('kapelusz_r', 'kapelusz_r2') if red else ('kapelusz', 'kapelusz2')
    shell = [t for j in range(3) for i in range(n) for q in ([R_[j][i], R_[j][(i + 1) % n], R_[j + 1][(i + 1) % n], R_[j + 1][i]],)
             for t in (q[:3], [q[0], q[2], q[3]])] + [[R_[3][i], R_[3][(i + 1) % n], M @ Vector((0, 0, r * 0.7))] for i in range(n)]
    capt = BVHTree.FromPolygons([v for t in shell for v in t], [(3 * i, 3 * i + 1, 3 * i + 2) for i in range(len(shell))])
    for j in range(3):
        for i in range(n):
            q = [R_[j][i], R_[j][(i + 1) % n], R_[j + 1][(i + 1) % n], R_[j + 1][i]]
            mm = B if j == 0 or (i * 5 + j) % 4 == 0 else A
            poly(mm, q[:3])
            poly(mm, [q[0], q[2], q[3]])
    for i in range(n):
        poly(A, [R_[3][i], R_[3][(i + 1) % n], M @ Vector((0, 0, r * 0.7))])
        poly('krem', [M @ Vector((0, 0, r * 0.12)), R_[0][(i + 1) % n], R_[0][i]])
    for k in range(5 if r > 2.5 else 0):
        t = (0.3, 0.55, 0.62, 0.7, 0.74)[k]
        aa = k * 2.2 + rr.uniform(-0.3, 0.3)
        q = 0.68 - 0.5 * t * t
        s = r * rr.uniform(0.07, 0.12)
        up = M.to_3x3() @ Vector((0, 0, 1))
        h = capt.ray_cast(M @ Vector((r * t * math.cos(aa), r * t * math.sin(aa), r * 2)), -up)
        if h[0]:
            wart('krem', h[0], h[1], s, s * 0.45, seed + k, 0.12 * r)


CRAGS = [(-33, 46, 8, 6.5, 23), (-43, 38.5, 6.5, 6, 15), (-25, 53, 6.5, 4.5, 15), (12, 54.5, 8, 5, 21), (21, 52, 5.5, 4.5, 13), (2, 56.5, 5.5, 3.8, 12), (48, 41, 6.5, 5.5, 14)]


def boulders():
    """Mossy crags behind the hollow: leaning slabs cracked apart, moss on their sloping tops; stones on the banks."""
    global G
    G = 'glazy'
    for k, (x, y, sx, sy, h) in enumerate(CRAGS):
        rr = random.Random(80 + k)
        z = gz(x, y) - 1.5
        for q, (ox, oy, w, hh) in enumerate(((0, 0.15, 0.72, 1.0), (-0.55, -0.25, 0.62, 0.68), (0.55, -0.3, 0.6, 0.5))[:3 if h > 14 else 2]):
            cx, cy, H_ = x + ox * sx, y + oy * sy, h * hh * rr.uniform(0.92, 1.05)
            lx, ly = rr.uniform(-0.12, 0.12) * H_, rr.uniform(-0.02, 0.1) * H_
            sl, sd = rr.uniform(0.15, 0.42), rr.uniform(0, 6.28)
            pts, topp = [], []
            m = 6 if q else 7
            for i in range(m):
                a = i * math.tau / m + rr.uniform(-0.38, 0.38)
                u, v = math.cos(a) * sx * w, math.sin(a) * sy * w
                pts.append((cx + u * 1.2, cy + v * 1.2, z))
                e = rr.uniform(0.92, 1.18)
                pts.append((cx + u * e + lx * 0.5, cy + v * e + ly * 0.5, z + H_ * rr.uniform(0.3, 0.68)))
                e = rr.uniform(0.42, 0.86)
                t = Vector((cx + u * e + lx, cy + v * e + ly, z + H_ * (1.0 if i % 2 else rr.uniform(0.8, 0.96)) - sl * 1.5 * (u * e * math.cos(sd) + v * e * math.sin(sd))))
                pts.append(t)
                topp.append(t)
            hull(('skala', 'skala2', 'skala_c')[(k + q) % 3], pts)
            m = sum(topp, Vector()) / len(topp)
            hull('mech2' if (k + q) % 3 == 0 else 'mech', [m + (t - m) * 1.05 - Vector((0, 0, 0.5 if i % 2 else rr.uniform(0.8, 2.2))) for i, t in enumerate(topp)] + [m + (t - m) * 0.72 + Vector((0, 0, 0.4)) for t in topp])
    for k, (x, y, s) in enumerate(((-54, -27, 2.4), (58.5, -8, 2.6), (-23, -37, 1.6), (-60, 26, 2.3), (57, 23, 2.2), (-22, 38, 1.9), (-36, -50.5, 2.0), (54.5, -20.5, 1.6))):
        z = max(gz(x, y), WAT)
        rock('skala' if k % 2 else 'skala2', (x, y, z + 0.3 * s), (s * 1.25, s, s * 0.85), 120 + k, 13)
        blob('mech2' if k % 3 == 0 else 'mech', (x, y, top(bvh(['glazy']), x, y) - s * 0.06), (s * 0.9, s * 0.74, s * 0.3), 140 + k, 9)


def reeds():
    global G
    rr = random.Random(66)
    clumps = [(-49, -4, 5), (-50, -28, 5), (-37, -35, 4.5), (-23.5, -28.5, 3), (-44, 28, 5), (-30, 35, 4.5), (-17, 20.5, 2.6), (51, -27, 3.5), (39, -34, 4.0), (22, -29, 3),
              (52.5, -5, 4), (47, 20, 4), (38, 33, 4.5), (24, 28, 3), (-47, 16, 3.5), (21, -5.5, 2.4), (-33, -5, 2.0), (45, 0, 3)]
    for g, sel in (('szuwary', clumps[::2]), ('szuwary2', clumps[1::2])):
        G = g
        for cx, cy, r in sel:
            for k in range(int(r * 1.75)):
                a, d = rr.uniform(0, 6.28), r * math.sqrt(rr.random())
                x, y = cx + d * math.cos(a) * 1.3, cy + d * math.sin(a)
                if walkway(x, y) or edge(x, y) > 0.95 or not -3.5 < shore(x, y) < 5 or any(math.hypot(x - q[0], y - q[1]) < q[2] + 0.2 for q in PADS):
                    continue
                if math.hypot(x - PUNT[0], y - PUNT[1]) < 4.5 or math.hypot(x - EL[0], y - EL[1]) < 19:
                    continue
                z = gz(x, y) - 0.2
                h = rr.uniform(6.0, 11.0) + max(0, -z)
                if k % 4 == 0:
                    cattail(x, y, z, h * 1.12, rr, 1.15)
                w = rr.uniform(0, 6.28)          # a clump leans one way
                for q in range(4):
                    bx, by = x + rr.uniform(-0.6, 0.6), y + rr.uniform(-0.6, 0.6)
                    blade((bx, by, min(z, gz(bx, by) - 0.2)), h * rr.uniform(0.5, 1.0), rr.uniform(0.5, 2.8), w + rr.uniform(-1.2, 1.2), ('trzcina', 'trzcina2', 'sucha', 'trzcina2')[(k + q) % 4], 0.34)


def spawn_and_flies():
    """Frogspawn in jellied heaps and long strings in the shallows, a dull glow in every egg; a few fireflies."""
    global G
    rr = random.Random(91)
    G = 'skrzek'
    for cx, cy, n in ((-14.5, -5.2, 9), (9.6, -4.4, 7), (-24.0, 13.5, 5), (26.5, -24.0, 6), (-20.5, -21.0, 6)):
        for k in range(n):
            a, d = k * 2.4, 0.5 * math.sqrt(k) * 1.2
            s = rr.uniform(0.5, 0.78)
            c = Vector((cx + d * math.cos(a) * 1.35, cy + d * math.sin(a), WAT + 0.1 + 0.4 * max(0, 1 - d / 2.0)))
            blob('skrzek', c, (s, s, s * 0.8), k, 7)
            blob('ikra' if k % 3 else 'kropka', c + Vector((0, 0, s * 0.66)), (s * 0.42, s * 0.42, s * 0.36), k, 5)
    G = 'swietliki'
    n = 0
    while n < 12:
        x, y = rr.uniform(-54, 54), rr.uniform(-40, 48)
        if edge(x, y) > 0.92:
            continue
        z = max(gz(x, y), WAT) + rr.uniform(2.5, 9)
        s = rr.uniform(0.12, 0.2)
        hull('swietlik', [(x + s, y, z), (x - s, y, z), (x, y + s, z), (x, y - s, z), (x, y, z + s), (x, y, z - s)])
        n += 1


# ---------------------------------------------------------------- v02: what the toads leave
class lay:
    """with lay(x, y, a): build on the ground's own slope there, turned by a."""

    def __init__(self, x, y, a, dz=0.0, r=1.2):
        n = Vector((gz(x - r, y) - gz(x + r, y), gz(x, y - r) - gz(x, y + r), 2 * r)).normalized()
        z = max(gz(x, y), (gz(x - r, y) + gz(x + r, y)) / 2, (gz(x, y - r) + gz(x, y + r)) / 2)
        self.M = Matrix.Translation((x, y, z + dz)) @ Vector((0, 0, 1)).rotation_difference(n).to_matrix().to_4x4() @ Matrix.Rotation(a, 4, 'Z')

    def __enter__(self):
        global XF
        self.old = XF
        XF = XF @ self.M

    def __exit__(self, *a):
        global XF
        XF = self.old


def fishbone(x, y, a, s):
    with lay(x, y, a, 0.0, 1.6), scaled(s):
        twig('osc', (-1.6, 0, 0.1), (1.6, 0, 0.1), 0.11)
        for i in range(5):
            u, L = -1.2 + i * 0.55, 0.75 * math.sin(0.6 + i * 0.42)
            for q in (-1, 1):
                limb('osc', (u, 0, 0.1), (u - 0.35, q * L, 0.03), 0.07, 0.03, 3)
        hull('osc', [(1.5, 0.3, 0), (1.5, -0.3, 0), (2.4, 0, 0.0), (1.6, 0.25, 0.36), (1.6, -0.25, 0.36), (2.2, 0, 0.26), (1.5, 0.3, -0.12), (1.5, -0.3, -0.12), (2.4, 0, -0.12)])
        hull('osc', [(-1.55, 0, -0.08), (-2.3, 0.55, -0.08), (-2.3, -0.55, -0.08), (-1.55, 0, 0.2), (-2.3, 0.5, 0.08), (-2.3, -0.5, 0.08)])


def snail(x, y, r, seed):
    z = gz(x, y)
    a = seed * 1.7
    with place((x, y, z + r * 0.45), rz=a, rx=0.35):
        for i, (d, q) in enumerate(((0, 1.0), (0.42, 0.7), (0.72, 0.42))):
            blob(('muszla', 'muszla2')[i % 2], (d * r, 0.1 * r * i, 0.12 * r * i), (r * q * 0.62, r * q * 0.75, r * q * 0.75), seed + i, 12)


DRAG = (-19.8, -35.0)
BONES = [(15.6, -39.6, 0.7, 0.95), (-9.8, -41.0, 2.5, 0.85)]


def leftovers():
    """The toads' table: wings and shells of giant dragonflies and beetles, fish bones, snail shells."""
    global G
    G = 'zer'

    def wing(p, a, L, w):
        """A wing spread flat on the ground, bending with it."""
        d, sd = Vector((math.cos(a), math.sin(a), 0)), Vector((-math.sin(a), math.cos(a), 0))
        p = Vector((p[0], p[1], 0))

        def q(t, k, h):
            v = p + d * L * t + sd * w * k
            return Vector((v.x, v.y, gz(v.x, v.y) + h))
        rim = [(0, -0.12), (0.3, -0.45), (0.8, -0.5), (1.0, 0.2), (0.85, 0.8), (0.35, 0.7), (0, 0.12)]
        for i in range(1, 6):
            for A in ([q(0, 0, 0.3), q(*rim[i], 0.13), q(*rim[i + 1], 0.13)],):
                poly('skrzydlo', A)
        for i in range(6):
            (t0, k0), (t1, k1) = rim[i], rim[i + 1]
            poly('skrzydlo', [q(t0, k0, -0.05), q(t1, k1, -0.05), q(t1, k1, 0.13), q(t0, k0, 0.13)])
        for t0, t1 in ((0.0, 0.5), (0.5, 0.96)):
            beam('chityna', q(t0, 0.02, 0.36 - 0.2 * t0), q(t1, 0.1, 0.36 - 0.2 * t1), 0.11)
    x, y = DRAG                          # a dragonfly longer than a man, left lying on the mud
    for i in range(6):
        u, v, r = x + 0.95 * i, y + 0.12 * i + 0.05 * i * i, 0.42 - 0.03 * i
        blob('chityna' if i % 2 else 'chityna2', (u, v, gz(u, v) + r * 0.62), (0.8, r, r), 20 + i, 9)
    blob('chityna2', (x - 1.1, y - 0.1, gz(x - 1.1, y) + 0.5), (0.95, 0.75, 0.7), 27, 10)
    blob('chityna', (x - 2.2, y - 0.25, gz(x - 2.2, y) + 0.4), (0.6, 0.75, 0.55), 28, 10)
    wing((x - 1.3, y + 0.35), 1.95, 4.2, 1.0)
    wing((x - 0.6, y + 0.35), 1.15, 4.4, 1.1)
    wing((x - 0.9, y - 0.45), -1.2, 3.7, 1.0)
    for x, y, r, k in ((18.5, -37.8, 1.3, 1), (21.0, -36.2, 0.85, 2), (-26.6, -38.0, 0.9, 3)):
        if r:
            snail(x, y, r, k)
    for x, y, a, s in BONES:
        fishbone(x, y, a, s)
    for x, y, a, s in ((23.3, -39.2, 0.4, 1.0), (-26.0, -33.6, 2.2, 0.8)):      # an emptied beetle: two wing cases ajar
        z = gz(x, y)
        for q in (-1, 1):
            M = mtx((x + q * 0.55 * s * math.cos(a), y + q * 0.55 * s * math.sin(a), z + 0.24 * s), (0.15, q * 0.5, a))
            blob_pts = [(0.75 * s * math.cos(t) * math.sin(v), 1.5 * s * math.sin(t) * math.sin(v), 0.75 * s * math.cos(v)) for v in (0.2, 1.0, 1.5) for t in (0, 1.25, 2.5, 3.77, 5.0)]
            hull('chityna2' if q > 0 else 'chityna', blob_pts, M)


# ---------------------------------------------------------------- v02: the snarers' camp at the Elite's wallow
def twig(m, a, b_, r):
    """A withy, a cord: three sides, no ends."""
    a, b_ = Vector(a), Vector(b_)
    M = (b_ - a).to_track_quat('Z', 'Y').to_matrix()
    c = [M @ Vector((r * math.cos(q * math.tau / 3), r * math.sin(q * math.tau / 3), 0)) for q in range(3)]
    for i in range(3):
        j = (i + 1) % 3
        poly(m, [a + c[i], a + c[j], b_ + c[j], b_ + c[i]])


def hoop(m, c, r, t, rot, n=9, cut=0):
    M = mtx(c, rot)
    P = [M @ Vector((r * math.cos(math.tau * i / n), r * math.sin(math.tau * i / n), 0)) for i in range(n)]
    for i in range(n - cut):
        twig(m, P[i], P[(i + 1) % n], t * 0.6)


def cage(x, y, z, rz, s=1.0, broken=False, rx=0.0):
    """A wicker toad cage: a round basket of withies, hooped, the lid tied down (or torn open from inside)."""
    with place((x, y, z), rz=rz, rx=rx), scaled(s):
        n = 7
        cyl('deska2', (0, 0, 0), 1.7, 0.25, n)
        for i in range(n):
            a = math.tau * i / n
            p, q, t = [Vector((r * math.cos(a), r * math.sin(a), h)) for r, h in ((1.55, 0.2), (1.8, 1.5), (1.25, 2.8))]
            if broken and i in (4, 5):
                limb('wiklina2', p, p + Vector((math.cos(a) * 1.1, math.sin(a) * 1.1, 0.9)), 0.1, 0.04, 4)
                continue
            twig('wiklina' if i % 2 else 'wiklina2', p, q, 0.13)
            twig('wiklina' if i % 2 else 'wiklina2', q, t, 0.13)
        for h, r in ((0.9, 1.74), (1.9, 1.76)):
            hoop('wiklina2', (0, 0, h), r, 0.17, (0, 0, 0), n, 3 if broken else 0)
        if not broken:
            cyl('wiklina', (0, 0, 2.75), 1.35, 0.4, n, 0.6)
            hoop('lina', (0, 0, 3.25), 0.4, 0.14, (1.57, 0, 0), 5)


def snarers():
    """The Snarers' Camp: a hide lean-to, the toad nets drying on their rack, cages, hoop nets, snare stakes, forked poles;
    all of it behind the rim of the trodden wallow."""
    global G
    G = 'wnyki'
    rr = random.Random(314)

    def at(deg, d):
        a = math.radians(deg)
        x, y = EL[0] + d * math.cos(a), EL[1] + d * math.sin(a)
        return x, y, gz(x, y), a
    # the lean-to: patched hides over a frame of crooked poles, its open side towards the wallow
    x, y, z, a = at(-3, 22.4)
    with place((x, y, z), rz=a + math.pi / 2):          # local -y looks away from, +y towards the middle
        F = [Vector((-4.4, 2.2, 6.6)), Vector((0.2, 2.5, 7.0)), Vector((4.6, 2.1, 6.4))]
        B_ = [Vector((-4.6, -2.6, 2.6)), Vector((0.1, -2.9, 2.9)), Vector((4.7, -2.5, 2.5))]
        for p in F:
            limb('belka', (p.x * 1.03, p.y + 0.3, -0.8), p + Vector((0, 0, 0.5)), 0.32, 0.22, 5)
        for p in B_:
            limb('belka', (p.x * 1.03, p.y - 0.2, -0.8), p + Vector((0, 0, 0.3)), 0.28, 0.2, 5)
        limb('belka2', F[0] + Vector((-1.1, 0, -0.1)), F[2] + Vector((1.1, 0, -0.1)), 0.22, 0.2, 5, True)
        limb('belka2', B_[0] + Vector((-1.1, 0, -0.1)), B_[2] + Vector((1.1, 0, -0.1)), 0.2, 0.2, 5, True)
        N = 4
        rows = []
        for j in range(4):
            t = j / 3
            rows.append([(F[0].lerp(F[2], i / N) + Vector((0, 0.8, -0.35))).lerp(B_[0].lerp(B_[2], i / N) + Vector((0, -0.9, -0.5)), t)
                         + Vector(((i / N - 0.5) * 1.6, 0, 0.42 - 0.75 * math.sin(math.pi * t) + 0.2 * math.sin(i * 2.6 + j))) for i in range(N + 1)])
        for j in range(3):
            for i in range(N):
                q = [rows[j][i], rows[j + 1][i], rows[j + 1][i + 1], rows[j][i + 1]]
                m = ('skora_z', 'skora_z2', 'skora_z3')[(i * 2 + j) % 3]
                hull(m, q + [p + Vector((0, 0, 0.16)) for p in q])
        rock('skora_z2', (-2.3, -0.4, 0.12), (2.0, 1.0, 0.5), 5, 12)          # the bed of hides
        blob('skora_z3', (-3.3, -0.4, 0.2), (0.6, 0.8, 0.45), 6, 10)
        box('deska', (2.8, -0.9, 0.5), (2.2, 1.5, 2.0), (0, 0, 0.15))
        box('belka', (2.8, -0.9, 1.56), (2.4, 1.7, 0.16), (0, 0, 0.15))
        cyl('sloj', (2.5, -0.8, 1.64), 0.42, 0.95, 7, 0.36)
        cyl('lina', (2.5, -0.8, 2.59), 0.42, 0.14, 7)
        blob('ikra', (2.5, -0.8, 1.98), (0.3, 0.3, 0.26), 3, 8)
    x, y, z, a = at(13, 20.4)
    lamp(x, y, z, 5.0, (0.2, 0.1), 0.9)
    # the drying rack: two crossed trestles, a ridge pole, the net sagging over it
    x, y, z, a = at(31, 21.8)
    with place((x, y, z), rz=a + math.pi / 2):
        for s in (-1, 1):
            for q in (-1, 1):
                limb('belka', (s * 5.0, q * 1.7, -0.6), (s * 4.7, -q * 0.35, 6.6), 0.26, 0.2, 5)
        limb('belka2', (-5.9, 0, 6.0), (5.9, 0.1, 6.15), 0.22, 0.18, 5, True)
        X = [-4.3 + i * 1.0751 for i in range(9)]
        def net(px, t):
            return Vector((px + 0.35 * math.sin(t * 5 + px), 0.25 + 1.9 * t ** 1.4, 6.1 - 5.2 * t - 0.5 * math.sin(math.pi * (px + 4.3) / 8.6) * (1 - t)))
        for i, px in enumerate(X):
            for k in range(3):
                twig('siec', net(px, k / 3), net(px, (k + 1) / 3), 0.06)
        for k in range(6):
            for i in range(8):
                if (i, k) in ((5, 2), (6, 2), (5, 3)):         # torn here
                    continue
                twig('siec', net(X[i], k / 5), net(X[i + 1], k / 5), 0.06)
        for i in range(0, 9, 2):
            blob('wiklina', net(X[i], 1.0), (0.3, 0.3, 0.3), i, 6)
    # cages north of the wallow: a pile, one torn open
    x, y, z, a = at(57, 20.6)
    cage(x, y, z, 0.3, 1.0)
    cage(x - 3.4, y + 1.9, gz(x - 3.4, y + 1.9), 1.1, 0.95)
    cage(x - 1.7, y + 1.1, z + 3.0, 2.0, 0.8, False, 0.06)
    x, y, z, a = at(82, 20.0)
    cage(x, y, z + 0.1, 2.0, 1.05, True, 0.32)
    x, y, z, a = at(-150, 20.8)          # hoop nets: three hoops and the bag between them, lying on the bank
    with place((x, y, z + 1.15), rz=-0.9):
        for i, r in enumerate((1.25, 1.05, 0.8)):
            hoop('wiklina', (i * 1.8, 0, -0.08 * i), r, 0.17, (0, 1.57, 0), 8)
        for k in range(6):
            t = math.tau * k / 6
            p = [Vector((i * 1.8, r * math.cos(t), r * math.sin(t) - 0.08 * i)) for i, r in enumerate((1.25, 1.05, 0.8))] + [Vector((5.2, 0, -0.7))]
            for q, w in zip(p, p[1:]):
                twig('siec', q, w, 0.055)
    # a felled log with forked poles and a hoop leaning on it, a barrel and a creel
    x, y, z, a = at(101, 21.0)
    with place((x, y, z), rz=a + math.pi / 2):
        limb('kora', (-3.4, 0, 0.6), (3.2, 0.2, 0.75), 0.85, 0.72, 8, True)
        blob('mech', (-1.2, 0.1, 1.3), (1.4, 0.6, 0.25), 4, 10)
        for i, u in enumerate((-2.2, -0.8, 0.9)):
            t = Vector((u + 0.5, -1.3 - 0.2 * i, 5.8 + 0.5 * i))
            b = Vector((u, 1.9, 0.1))
            limb('belka2', b, t, 0.14, 0.11, 5)
            d = (t - b).normalized()
            for s in (-0.32, 0.32):
                limb('zelazo', t, t + d * 1.2 + Vector((s, 0, 0)), 0.1, 0.0, 4)
        cyl('deska2', (-5.0, 0.2, -0.1), 0.95, 2.2, 9, 0.95)
        for h in (0.35, 1.6):
            cyl('zelazo', (-5.0, 0.2, h), 1.0, 0.2, 9)
        q = XF @ Vector((4.6, 0.5, 0))
        h = gz(q.x, q.y) - z - 0.12
        cyl('wiklina', (4.6, 0.5, h), 0.75, 1.3, 9, 1.0)
        cyl('wiklina2', (4.6, 0.5, h + 1.3), 1.06, 0.18, 9)
    # stakes with rags along the outer rim
    for k, deg in enumerate((-17, 12, 47, 70, 128)):
        x, y, z, a = at(deg, 23.3)
        h = 3.4 + (k % 3) * 0.8
        limb('belka', (x, y, z - 1.0), (x + rr.uniform(-0.5, 0.5), y + rr.uniform(-0.5, 0.5), z + h), 0.3, 0.1, 5)
        if k % 2 == 0:
            hull('skora_z3', [(x - 0.1, y - 0.3, z + h - 0.9), (x + 0.2, y - 0.3, z + h - 0.9), (x, y - 1.5, z + h - 1.2), (x, y - 1.2, z + h - 2.0), (x, y - 0.3, z + h - 1.7), (x + 0.15, y - 0.8, z + h - 1.3)])


# ---------------------------------------------------------------- v03: the dead willow over the Elite's wallow
WIL = (EL[0] + 24.4 * math.cos(math.radians(-40)), EL[1] + 24.4 * math.sin(math.radians(-40)))


def dead_willow():
    """A drowned willow on the wallow's outer rim: a split hollow trunk, its crown long broken, bare boughs with a few
    withies left. The snarers have thrown a toad net over its fork and pegged it down, cages stand stacked at its foot."""
    global G
    G = 'martwa'
    rr = random.Random(41)
    x, y = WIL
    z = gz(x, y)
    a = math.radians(-40)
    t_, o_ = Vector((-math.sin(a), math.cos(a), 0)), Vector((math.cos(a), math.sin(a), 0))       # along the rim, outwards
    B = Vector((x, y, z))
    P = [B - Vector((0, 0, 1.0)), B + t_ * 0.2 + Vector((0, 0, 3.4)), B + t_ * 1.5 + o_ * 0.5 + Vector((0, 0, 8.6)),
         B + t_ * 4.2 + o_ * 0.7 + Vector((0, 0, 13.6)), B + t_ * 8.0 + o_ * 0.2 + Vector((0, 0, 18.2))]
    R_ = [3.0, 2.25, 1.9, 1.5, 0.95]
    tube(('suche', 'suche2', 'suche_c'), P, R_, 9)
    for k in range(6):                   # roots gripping the rim
        q = k * 1.05 + 0.4
        e = Vector((x + math.cos(q) * 6.0, y + math.sin(q) * 6.0, 0))
        e.z = gz(e.x, e.y) - 1.1
        limb('suche2' if k % 2 else 'suche', (x + math.cos(q) * 1.3, y + math.sin(q) * 1.3, z + 2.2), e, 0.95, 0.25, 5)
    # the split: a dark hollow in the trunk towards the wallow, its lips of pale wood
    n = -o_
    c = B.lerp(P[2], 0.55) + n * 1.75
    hull('suche_c', [c + t_ * u + Vector((0, 0, h)) + n * w for u, h, w in ((-0.75, -2.0, 0.42), (0.75, -2.1, 0.42), (0.85, 0.3, 0.4), (-0.6, 0.6, 0.4), (0.25, 2.8, 0.22), (-0.7, -2.0, -0.6), (0.7, -2.0, -0.6), (0.2, 2.8, -0.6))])
    for s in (-1, 1):
        limb('slom' if s > 0 else 'suche', c + t_ * s * 0.95 - Vector((0, 0, 2.6)) + n * 0.2, c + t_ * (0.25 + s * 0.3) + Vector((0, 0, 3.0)) + n * 0.12, 0.42, 0.2, 5)
    # the broken crown: splintered leader, bare boughs
    F = P[3]
    for (p, r0), d1, d2, r1 in (((P[4], 0.95), t_ * 3.4 + Vector((0, 0, 3.6)), t_ * 7.6 - o_ * 1.2 + Vector((0, 0, 5.4)), 0.55),
                                ((P[4], 0.8), -t_ * 0.6 + o_ * 1.6 + Vector((0, 0, 4.2)), -t_ * 2.4 + o_ * 3.4 + Vector((0, 0, 8.4)), 0.42),
                                ((F, 1.0), -t_ * 3.4 + o_ * 1.2 + Vector((0, 0, 4.6)), -t_ * 7.6 + o_ * 2.4 + Vector((0, 0, 8.0)), 0.55),
                                ((P[2], 0.85), -t_ * 4.4 - o_ * 0.4 + Vector((0, 0, 3.2)), -t_ * 8.2 + o_ * 0.4 + Vector((0, 0, 7.6)), 0.5)):
        m, e = p + d1, p + d2
        tube(('suche', 'suche2'), [p, m, e], [r0, r1, 0.12], 6, r0)
        for q in range(2):               # forked twigs
            b = m.lerp(e, 0.15 + 0.4 * q)
            v = (e - m).normalized() * 2.2 + Vector((rr.uniform(-1.6, 1.6), rr.uniform(-1.6, 1.6), rr.uniform(0.6, 2.0)))
            limb('suche2', b, b + v, r1 * 0.42, 0.05, 4)
        for q in range(2):               # the last dry withies
            b = m.lerp(e, 0.35 + 0.4 * q)
            strand(b, rr.uniform(2.6, 5.2), rr.uniform(0.6, 1.0), 'sucha' if q % 2 else 'wit2', rr.uniform(-0.6, 0.6), rr.uniform(0, 3))
    blob('mech', P[2] + Vector((0, 0, 1.0)) - t_ * 0.9, (1.7, 1.6, 0.9), 4, 11)
    blob('mech2', P[3] + Vector((0, 0, 1.1)) - t_ * 0.6, (1.6, 1.3, 0.7), 5, 10)
    shelf(B + Vector((0, 0, 5.4)) + t_ * 2.3, math.atan2(t_.y, t_.x), 1.7, 2)      # the net hangs on the other side
    shelf(B + Vector((0, 0, 7.4)) + t_ * 2.8, math.atan2(t_.y, t_.x), 1.25, 3)
    # the toad net thrown over the lowest bough and pegged out in a fan, floats on its hem
    top_a, top_b = P[2] - t_ * 1.6 + n * 0.9 + Vector((0, 0, 1.3)), P[2] - t_ * 6.2 + n * 0.2 + Vector((0, 0, 5.0))
    N, K = 6, 5

    def net(i, k):
        t, v = i / (N - 1), k / (K - 1)
        up = top_a.lerp(top_b, t)
        lo = B - t_ * (2.4 + 8.2 * t) + n * (2.4 - 0.2 * t)
        lo.z = gz(lo.x, lo.y) + 0.12
        p = up.lerp(lo, v)
        return p + n * (0.7 * math.sin(math.pi * v) * (0.5 + 0.5 * math.sin(math.pi * t))) - Vector((0, 0, 0.9 * math.sin(math.pi * v)))
    for i in range(N):
        for k in range(K - 1):
            twig('siec', net(i, k), net(i, k + 1), 0.07)
    for k in range(K):
        for i in range(N - 1):
            if (i, k) not in ((2, 2), (3, 2)):
                twig('siec' if k else 'lina', net(i, k), net(i + 1, k), 0.07 if k else 0.13)
    for i in (0, 2, 5):
        p = net(i, K - 1)
        limb('belka', p - Vector((0, 0, 0.7)), p + Vector((0.1, 0.1, 0.9)), 0.17, 0.12, 4)
    for i in (1, 3, 5):
        blob('wiklina', net(i, K - 1) + Vector((0, 0, 0.15)), (0.36, 0.36, 0.34), i, 7)
    # cages stacked against the trunk
    for d, w, h, rz, sc in ((4.3, 1.2, 0, 0.4, 0.95), (6.9, -0.5, 0, 1.5, 0.85)):
        q = B + t_ * d + n * w
        cage(q.x, q.y, gz(q.x, q.y) - 0.05, rz, sc)
    # a landing net and a forked pole leant on the trunk
    for u, w in ((2.6, 2.7), (3.3, 2.4)):
        b = B + t_ * (u - 0.6) + n * (w + 0.9)
        b.z = gz(b.x, b.y) - 0.2
        e = B + t_ * 1.6 + n * 1.0 + Vector((0, 0, 8.0 + (u - 2.6)))
        limb('belka2', b, e, 0.15, 0.12, 5)
    hoop('miedz', B + t_ * 1.75 + n * 1.1 + Vector((0, 0, 9.2)), 1.15, 0.2, (1.2, 0, a), 8)


# ---------------------------------------------------------------- v02: the Toad King's seat
def leaf(m, m2, base, tip, w, up):
    """A big lily leaf standing on its stalk: a rounded blade with a raised rib."""
    base, tip = Vector(base), Vector(tip)
    d, s = tip - base, (tip - base).cross(Vector(up)).normalized()
    n = s.cross(d).normalized()
    P = [base + d * t + s * w * k + n * (0.35 * abs(k)) for t, k in ((0, 0), (0.12, 0.6), (0.4, 1), (0.72, 0.85), (0.94, 0.4), (1.0, 0), (0.94, -0.4), (0.72, -0.85), (0.4, -1), (0.12, -0.6))]
    c = base + d * 0.45
    for i in range(len(P)):
        a, b = P[i], P[(i + 1) % len(P)]
        poly(m if i % 2 else m2, [c + n * 0.09, a + n * 0.09, b + n * 0.09])
        poly('lisc_s', [c - n * 0.09, b - n * 0.09, a - n * 0.09])
    beam('lisc_z', base, tip - d * 0.05, 0.22)


def hall():
    """Inside: the king's seat of mud and lily leaves, spawn at its foot, glowing caps along the wall, lost trifles."""
    global G
    G = 'sala'
    z = PLZ + 0.1
    rr = random.Random(12)
    with place((SX + 0.3, SY + 5.6, z)):
        rock('bloto2', (0, 0.3, 0.5), (4.4, 3.0, 1.35), 3, 18, 0.7)
        rock('bloto', (0.1, 1.0, 1.4), (3.2, 2.2, 1.3), 9, 16, 0.7)
        cyl('lisc_w', (0, 0.1, 2.35), 2.7, 0.25, 11, 2.9)
        cyl('lisc_z', (0, 0.1, 2.5), 2.95, 0.16, 11, 2.85)
        cyl('lisc_w2', (0, 0.1, 2.62), 2.7, 0.08, 11)
        for k, (u, v, L, w) in enumerate(((0, 0.35, 5.6, 2.0), (-2.2, 0.0, 4.9, 1.8), (2.2, 0.0, 4.9, 1.8), (-3.5, -0.5, 3.6, 1.4), (3.5, -0.5, 3.6, 1.4))):
            leaf('lisc_w' if k % 2 else 'lisc_w2', 'lisc_w2' if k % 2 else 'lisc_w', (u * 0.55, 2.0 + v * 0.3, 1.9), (u * 1.05, 2.5 + v * 0.3, 2.1 + L), w, (0, -1, 0.2))
        for s in (-1, 1):
            for k in range(5):
                a, d = k * 2.4, 0.42 * math.sqrt(k)
                q = 0.42 + 0.06 * (k % 3)
                c = Vector((s * 3.8 + d * math.cos(a), -1.3 + d * math.sin(a), 0.35 + 0.35 * max(0, 1 - d)))
                blob('skrzek', c, (q, q, q * 0.8), k, 8)
                blob('ikra', c + Vector((0, 0, q * 0.6)), (q * 0.42,) * 3, k, 5)
    with place((SX + 0.3, SY + 8.13, z + 6.85), rx=-0.09, ry=0.07):            # the crown of tarnished gold, pulled down over the seat's middle leaf
        for i in range(8):
            a, b = i * math.pi / 4, (i + 1) * math.pi / 4
            beam('zloto', (math.cos(a), math.sin(a), 0), (math.cos(b), math.sin(b), 0), 0.3)
            limb('zloto', (math.cos(a), math.sin(a), 0), (1.15 * math.cos(a), 1.15 * math.sin(a), 0.95), 0.2, 0.0, 4)
    for k in range(7):
        a = math.radians(-38 + k * 256 / 6)
        rad = 8.0 + rr.uniform(-0.6, 0.3)
        if 70 < math.degrees(a) < 110:
            rad = 8.6
        x, y = SX + rad * math.cos(a), SY + rad * math.sin(a)
        h = rr.uniform(1.2, 4.2)
        glowcap((x, y, z), h, 0.45 + h * 0.17, k, (-0.7 * math.cos(a), -0.7 * math.sin(a)))
        glowcap((x - 0.9 * math.sin(a), y + 0.9 * math.cos(a), z), h * 0.45, 0.35 + h * 0.08, k + 1)
    for k in range(5):
        a = math.radians(-20 + k * 52)
        p = stump_p(a, 6 + 2.4 * (k % 4), inner=True)
        shelf(p, a + math.pi, 0.9 + 0.2 * (k % 3), k, 'swiecik2')
    for x, y, e in ((SX - 5, SY + 1, 200), (SX + 5.5, SY + 2, 200), (SX, SY + 3, 160)):
        LIGHTS.append(((x, y, 5.5), e, (0.62, 0.95, 0.6)))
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


def gate():
    global G
    G = 'straznicy'
    stone_toad(-20.6, -49.3, 0.62, 1.3, 21, (0.0, 0.05), 0.5, 430)
    stone_toad(20.6, -52.2, -0.55, 1.14, 22, (-0.05, -0.08), 0.75, 400)


def cull():
    """Drop the faces nobody can see: wholly under the ground, and the undersides of the planks and of what lies on it."""
    n = 0
    for g, mats in BM.items():
        if g in ('murawa', 'woda', 'swietliki'):
            continue
        for m, b in mats.items():
            b.normal_update()
            out = []
            for f in b.faces:
                deep = all(v.co.z < gz(v.co.x, v.co.y) - 0.04 and edge(v.co.x, v.co.y) < 0.97 for v in f.verts)
                c = f.calc_center_median()
                low = f.normal.z < -0.85 and (g == 'kladka' and m.startswith('deska') or c.z < gz(c.x, c.y) + (0.45 if g != 'glowa' else 0.0))
                if deep or low:
                    out.append(f)
            n += sum(len(f.verts) - 2 for f in out)
            bmesh.ops.delete(b, geom=out, context='FACES')
    print('CULLED', n)


def build_scene():
    ground()
    trodden()
    stump()
    shelves()
    great_toad()
    hall()
    willows()
    lilies()
    duckweed()
    footbridge()
    punt()
    gate()
    mushrooms()
    boulders()
    reeds()
    leftovers()
    snarers()
    dead_willow()
    greenery()
    spawn_and_flies()
    checks()
    cull()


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
