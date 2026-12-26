"""Klify Nietoperzy v02 (swiat.klify-nietoperzy): the Bat Cliffs of Krwawe Urwiska, Mroczny Bor (lvl 40-45).

A ring of tall bedded rock towers (17-73 studs) round a broad bowl. The way in runs under a great natural arch; a worn
trail leads through the bowl to the GREAT ROOST, a cave 24 wide and 21 high under the tallest towers and their high
window: bats hang from its roof in clusters, faint eyes in the dark, guano on its floor. Before its mouth the Elite's
place: a floor stained pale, ringed at the back by broken stalagmites and two leaning stone fangs. On the west side the
marsh witch's perch: a rock shelf with steps, her hide canopy, cauldron, herbs and jars (the one warm light). On the east
side the switchback ledge (three legs, 7 wide) climbs to the lookout 27 studs over the bowl.

v02 (2026-12-26, after the critics): the rock is no longer turned drums: one solid (a distance field, ../rzezba.py) cut by
tilted beds of unequal thickness, hard ones standing out, soft ones eaten back, split into blocks by upright joints; real
ledges, overhangs, slots; the blue-lit hollows are gone; the floor has a trail, puddles, banks and fallen stalactites,
all of them outside the free circles (CIRCLES).

Units: 1 Blender unit = 1 stud. Origin = the middle of the bowl at floor level. The way in comes from -Y (game +Z).
Blender Z up, the GLB is Y up. One object per element group (klify_<group>), each with its own material slots, object
origin = bottom centre; the 1-stud marker cube `world_bat_cliffs_01__ref` sits at the scene origin. The red is rust
coloured rock only: no blood; nothing hangs on ropes but the witch's herbs.

    /tmp/bpyenv/bin/python build.py --ver v02 [--no-render] [--samples 24] [--shots 1234] [--res 100]
"""
import math
import os
import random
import sys

import bpy  # noqa: E402
import bmesh
import numpy as np
from mathutils import Euler, Matrix, Vector
from mathutils.bvhtree import BVHTree
from mathutils.geometry import delaunay_2d_cdt

argv = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else sys.argv[1:]


def arg(name, default=None):
    return argv[argv.index(name) + 1] if name in argv else default


HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, '..'))
import rzezba as rz  # noqa: E402

OUT = arg('--out', HERE)
VER = arg('--ver', 'v02')
SAMPLES = int(arg('--samples', '24'))
STEP = float(arg('--grid', '0.8'))
RENDER = '--no-render' not in argv
REF = 'world_bat_cliffs_01'

PAL = {
    # rust-red iron rock (matte, brown-leaning) and slate beds
    'rdza': '#6C433B', 'rdza2': '#5B3A35', 'rdza3': '#7E5549', 'rdza_c': '#3C2A2A',
    'lupek': '#5C6168', 'lupek2': '#454A53', 'polka': '#85736A', 'gardziel': '#211F27',
    'guano': '#A29B90', 'guano2': '#8B847A', 'guano3': '#665C57',
    # floor
    'ziemia': '#574A47', 'ziemia2': '#665753', 'ziemia3': '#473E40', 'ziemia4': '#372F32', 'sciezka': '#83705F', 'sciezka2': '#917D69', 'woda': '#4B5F6B',
    # dead trees, bats, fungus
    'kora': '#4A413E', 'kora2': '#5E5350', 'nietoperz': '#2B2530', 'skrzydlo': '#4A3D50', 'oko': '#BC8440',
    'grzyb': '#8E3CF5', 'grzyb2': '#6A2CC8', 'trzon': '#8E86A0',
    # the witch's and other small things
    'kosc': '#D6CFBE', 'kosc2': '#A89F8B', 'metal': '#26262B', 'ogien': '#FFB35C', 'glina': '#6A5A58', 'glina2': '#4C5260',
    'ziolo': '#4F6A45', 'ziolo2': '#7A7440', 'swieca': '#CFC7B6', 'wegiel': '#2A2628', 'skora': '#6E5A44', 'skora2': '#574536',
    'drewno': '#5A4636', 'drewno2': '#47382C', 'wywar': '#7BE04E', 'opar': '#8BE868', 'plotno': '#6A5F78',
    # what the hunters left: painted wood, steel, dyed cloth
    'tarcza': '#94783F', 'tarcza2': '#3C525F', 'stal': '#8E969E',
}
EMIT = {'oko': 0.8, 'grzyb': 0.95, 'grzyb2': 0.6, 'ogien': 4.0, 'wywar': 3.0, 'opar': 1.2}
ALPHA = {'opar': 0.35}
ROUGH = {'metal': 0.5, 'woda': 0.12}
METAL = {'metal': 0.5}
CTX = {'c_ground': '#4C4543', 'c_ground2': '#433F3F', 'c_road': '#6E6058', 'c_pine': '#24442F', 'c_pine2': '#203C2A',
       'c_pine3': '#2B4C35', 'c_trunk': '#3A302B', 'c_far': '#3A3E58', 'c_far2': '#2E3350', 'c_red': '#6A4238',
       'c_man': '#3C5478', 'c_man2': '#C8A88C', 'c_bat': '#1C1822', 'c_moon': '#DDE6F4'}
ALLPAL = dict(PAL, **CTX)

LIGHTS = []
# the circles kept free of everything one could bump into (x, y, r): the plaza, the Elite's place, the bowl's largest
CIRCLES = [(2.0, -24.4, 23.6), (5.0, 13.5, 17.8), (3.6, -7.3, 27.8)]


def free(x, y, r=0.0):
    """whether a thing of radius r at (x, y) stays out of the circles and the way in"""
    return all(math.hypot(x - a, y - b) > c + r for a, b, c in CIRCLES) and not (abs(x) < 14 + r and y < -20)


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


def lantern(c, s=1.0):
    """An old hunter's lantern standing on a flat stone (the only warm light)."""
    x, y, z = c
    rock('lupek', (x, y, z + 0.25), (1.2, 1.0, 0.6), int(x * 7 + y * 3), 9)
    z += 1.35
    cyl('metal', (x, y, z + 0.5 * s), 0.6 * s, 0.45 * s, 4, 0.1 * s, (0, 0, math.pi / 4))
    box('ogien', (x, y, z), (0.62 * s, 0.62 * s, 0.9 * s))
    for dx in (-1, 1):
        for dy in (-1, 1):
            box('metal', (x + dx * 0.34 * s, y + dy * 0.34 * s, z), (0.1 * s, 0.1 * s, 1.0 * s))
    box('metal', (x, y, z - 0.52 * s), (0.8 * s, 0.8 * s, 0.16 * s))
    LIGHTS.append(((x, y, z + 0.2), 420, (1.0, 0.66, 0.34)))


# ---------------------------------------------------------------- the rock: one solid of tilted beds and upright joints
def tri(m, a, b, c):
    b_ = BM.setdefault(G, {}).setdefault(m, bmesh.new())
    try:
        b_.faces.new([b_.verts.new(p) for p in (a, b, c)])
    except ValueError:
        pass


DIP = (0.17, -0.08)     # how much a bed climbs per stud of x and y
RB = random.Random(4)
# beds from below: (bottom in bed heights, how far it stands out, family)
BEDS = []
_z = -24.0
while _z < 100:
    soft = len(BEDS) % 2 == 1
    th = RB.uniform(1.2, 2.4) if soft else RB.choice((3.4, 5.2, 7.5, 10.0, 12.5))
    fam = 'lupek' if _z < 3 or 27 < _z < 33 else ('rdza', 'rdza2', 'rdza', 'rdza3')[len(BEDS) // 2 % 4]
    BEDS.append((_z, RB.uniform(-1.5, -0.8) if soft else RB.uniform(-0.1, 0.9), 'soft' if soft else fam))
    _z += th
BED_Z = np.array([b[0] for b in BEDS])
BED_OUT = np.array([b[1] for b in BEDS])
RN = np.random.RandomState(7)
CELL = 7.2
SEEDS = RN.uniform(0.12, 0.88, (40, 40, 2))      # one joint block's middle per cell of CELL studs
HASH = RN.uniform(-1, 1, (4096,))


def bed_height(x, y, z):
    return z - DIP[0] * x - DIP[1] * y + 0.7 * np.sin(x * 0.09 + 1.0) + 0.6 * np.sin(y * 0.11 + 0.4)


def beds_at(x, y, z):
    return np.clip(np.searchsorted(BED_Z, bed_height(x, y, z)) - 1, 0, len(BEDS) - 2)


def blocks_at(x, y):
    """the number of the joint block a plan point lies in, and how far it is to the joint"""
    i0, j0 = np.floor((x + 128) / CELL).astype(int), np.floor((y + 128) / CELL).astype(int)
    best = np.full(x.shape, 1e9)
    second = np.full(x.shape, 1e9)
    num = np.zeros(x.shape, int)
    for di in (-1, 0, 1):
        for dj in (-1, 0, 1):
            i, j = np.clip(i0 + di, 0, 39), np.clip(j0 + dj, 0, 39)
            s = SEEDS[i, j]
            d = np.hypot(x + 128 - (i + s[..., 0]) * CELL, y + 128 - (j + s[..., 1]) * CELL)
            near = d < best
            second = np.where(near, best, np.minimum(second, d))
            num = np.where(near, i * 40 + j, num)
            best = np.where(near, d, best)
    return num, (second - best) / 2


# towers and walls: middle, radii, height, turn, corners, taper (share of the radius at the top), kind of top, lean, foot
M = []


def mass(cx, cy, rx, ry, h, seed, rot=0.0, n=7, taper=0.5, top='cut', lean=(0.0, 0.0), crag=3.0, z0=-3.0, under=0.0):
    rr = random.Random(seed)
    corners = [(2 * math.pi * (j + rr.uniform(-0.22, 0.22)) / n, rr.uniform(0.84, 1.04)) for j in range(n)]
    slope = (rr.uniform(-0.55, 0.55), rr.uniform(-0.55, 0.55))
    M.append(dict(c=(cx, cy), r=(rx, ry), h=h, rot=rot, corners=corners, taper=taper, top=top, lean=lean, slope=slope, crag=crag,
                  z0=z0, seed=seed, under=under))


def layout():
    # north: the tallest towers over the great roost, its roof and back
    mass(-15, 48, 13, 12.5, 73, 101, 0.3, 8, 0.36, lean=(3, 0))
    mass(-28, 45, 9, 9, 49, 102, 0.5, 7, 0.26, 'sharp', (-2, 1))
    mass(26, 50, 11.5, 11.5, 61, 105, 0.9, 8, 0.38, lean=(-3, 0))
    mass(38, 48, 9, 8.5, 42, 107, 0.1, 7, 0.45)
    mass(5, 49, 23, 15.5, 33.5, 153, 0.02, 9, 0.8, crag=2.2)
    mass(-24, 50, 16, 10, 41, 151, 0.18, 8, 0.62, crag=4)
    mass(46, 51, 8, 6.5, 31, 160, 0.3, 7, 0.6)
    # west
    mass(-39, 37, 10.5, 10, 56, 111, 0.7, 7, 0.36, lean=(-1, 2))
    mass(-51, 20, 10, 16, 41, 154, 0.12, 8, 0.6, crag=4)
    mass(-55, 7, 9.5, 11, 52, 113, 0.0, 7, 0.4, lean=(1, 1))
    mass(-54, -13, 9.5, 14, 34, 155, -0.1, 8, 0.6, crag=4)
    mass(-49, -27, 9.5, 9, 47, 116, 0.4, 7, 0.24, 'sharp', (1, 0))
    mass(-40, -37, 9, 7.5, 24, 156, 0.5, 7, 0.6)
    mass(-46, -33.5, 7, 6.5, 19, 161, 0.7, 7, 0.65)
    # east, behind the switchback, and the south-east corner
    mass(66, 12, 7.5, 18, 41, 157, 0.0, 8, 0.6, crag=4)
    mass(63.5, -20, 7, 15, 35, 158, 0.12, 8, 0.6, crag=4)
    mass(53, 43, 10.5, 10, 54, 121, 0.2, 7, 0.38, lean=(1, 0))
    mass(65.5, 27, 7.5, 9, 46, 122, 0.0, 7, 0.26, 'sharp', (0, 1))
    mass(67, 3, 7.5, 10, 58, 123, 0.0, 7, 0.4, lean=(-1, 0))
    mass(52, -41, 10, 8.5, 51, 125, 0.6, 7, 0.36, lean=(-1, 1))
    mass(42, -43, 8, 6.5, 27, 159, 0.1, 7, 0.6)
    # the gate's feet
    mass(-28, -46, 9.5, 9.5, 55, 131, 0.5, 7, 0.36, lean=(2, 0))
    mass(-38, -43, 7, 7, 30, 132, 0.2, 7, 0.3, 'sharp')
    mass(29, -48, 9.5, 9, 41, 133, 0.2, 7, 0.45, lean=(-1, 0))
    mass(39, -47, 7, 6.5, 26, 134, 0.6, 7, 0.4)


ARCH = [(-30, 17), (-26, 26), (-20, 31.5), (-12, 35.4), (-3, 36.6), (6, 35.0), (14, 31.2), (21, 26.5), (26.5, 20.5), (30, 12)]
ARCH_R = [(5.5, 5.5), (6.6, 6.2), (6.0, 5.4), (5.2, 4.3), (4.8, 3.8), (4.8, 3.9), (5.2, 4.5), (5.8, 5.4), (6.0, 5.8), (5.5, 5)]
WINDOW = [(-9, 41), (-3, 46), (4, 48.4), (11, 47.4), (18, 43), (23, 36)]
WINDOW_R = [(5, 5), (4.4, 4.0), (3.9, 3.0), (3.9, 3.0), (4.4, 3.8), (4, 4)]

# the ledge: three legs (x, y, z from .. to), the landings and the lookout (plan outlines, top)
LEGS = [((35.5, -24.0, 0.15), (37.2, 19.5, 9.0)), ((45.2, 20.5, 9.0), (45.2, -22.0, 18.0)), ((52.8, -23.0, 18.0), (52.6, 21.0, 27.0))]
LAND1 = [(33.0, 18.6), (41, 18.0), (49.5, 19.0), (50.0, 28.5), (42, 31.0), (35.0, 29.4), (32.4, 24.5)]
LAND2 = [(41.4, -21.0), (40.8, -28.0), (45.5, -31.5), (52.5, -31.2), (57.0, -27.5), (57.4, -21.0)]
LOOK = [(35.0, 23.5), (38.5, 18.8), (44.0, 20.2), (49.0, 19.6), (57.5, 20.0), (58.0, 34.5), (49.0, 37.0), (40.0, 36.0), (36.4, 31.0)]
# the witch's shelf and the steps to it (middle, half sizes, turn, top)
PERCH_Z = 6.4
CAULDRON, POLE = (-32.4, -3.6), (-30.6, 0.2)
PERCH = [(-30.0, -5.6), (-28.8, 1.5), (-30.0, 8.0), (-34.5, 12.0), (-44.0, 13.0), (-47, -8), (-38.5, -9.6), (-34.5, -8.4)]
STAIR = [((-30.4, -18.6), (3.4, 1.7), 0.10, 1.05), ((-31.0, -16.2), (3.4, 1.7), 0.05, 2.1), ((-31.8, -13.9), (3.3, 1.7), -0.05, 3.2),
         ((-32.6, -11.6), (3.3, 1.7), -0.12, 4.3), ((-33.6, -9.2), (3.4, 1.9), -0.2, 5.35)]
# the great roost: ellipsoids cut out of the rock (middle, radii)
CAVE = [((5.0, 39.0, 3.0), (12.6, 15.0, 18.5)), ((4.0, 48.0, 4.0), (14.5, 11.0, 15.5)), ((-6.5, 45.0, 1.0), (7.0, 7.0, 9.0)), ((15.5, 47.0, 0.0), (6.0, 7.0, 8.0))]
# smaller roosts: slots under hard beds, clefts, dark holes of unlike shapes (middle, radii, turn, tilt)
SLOTS = [((-24.5, 34.5, 20), (5.5, 4.5, 1.6), 0.5, 0.12), ((-13, 36, 38), (3.4, 4.2, 1.5), 0.1, 0.13), ((-10.5, 36.5, 52), (1.5, 4.0, 3.6), 0.0, 0.25),
         ((-42, 23, 24), (4.0, 6.5, 1.7), 0.0, 0.1), ((-47, 5, 27), (3.6, 1.4, 5.2), 0.0, 0.12), ((-46, -13, 19), (4.0, 5.6, 1.6), 0.0, 0.1),
         ((-31, 29.5, 33), (3.0, 3.0, 2.2), 0.7, 0.1), ((-42, -24, 25), (3.6, 1.2, 4.6), 0.4, 0.0), ((25, 40, 39), (4.2, 3.6, 1.5), 0.0, 0.13),
         ((21, 40, 27), (1.3, 4.4, 3.8), 0.2, 0.1), ((58.5, 6, 37), (3.6, 4.6, 1.5), 0.0, 0.1), ((46, 35, 38), (3.6, 3.2, 1.8), 0.6, 0.1),
         ((41, 1, 5.6), (4.2, 5.0, 1.5), 0.0, 0.1), ((49, -8, 14.2), (3.4, 4.0, 1.3), 0.0, 0.1), ((41, -14, 10.2), (3.4, 1.3, 3.0), 0.0, 0.1),
         ((45, -33, 25), (3.8, 3.2, 1.6), 0.4, 0.1), ((-21, -40, 29), (3.6, 3.6, 1.6), 0.2, 0.1), ((36, 38, 24), (3.2, 3.6, 2.4), 0.2, 0.2)]


def poly_dist(x, y, pts):
    """distance to the outline of a convex-ish plan (ccw or cw), negative inside (the largest edge distance)"""
    a = sum(p[0] * q[1] - q[0] * p[1] for p, q in zip(pts, pts[1:] + pts[:1]))
    out = np.full(x.shape, -1e9)
    for p, q in zip(pts, pts[1:] + pts[:1]):
        dx, dy = q[0] - p[0], q[1] - p[1]
        L = math.hypot(dx, dy)
        s = 1 if a > 0 else -1
        out = np.maximum(out, ((x - p[0]) * dy - (y - p[1]) * dx) * s / L)
    return out


def band(x, z, pts, rs):
    """(distance to the bent line pts in the upright plane, the radii there): an arch"""
    best = np.full(x.shape, 1e9)
    rd, rh = np.zeros(x.shape), np.zeros(x.shape)
    for (a, b), (r0, r1) in zip(zip(pts, pts[1:]), zip(rs, rs[1:])):
        dx, dz = b[0] - a[0], b[1] - a[1]
        t = np.clip(((x - a[0]) * dx + (z - a[1]) * dz) / (dx * dx + dz * dz), 0, 1)
        d = np.hypot(x - a[0] - t * dx, z - a[1] - t * dz)
        k = d < best
        best = np.where(k, d, best)
        rd, rh = np.where(k, r0[0] + (r1[0] - r0[0]) * t, rd), np.where(k, r0[1] + (r1[1] - r0[1]) * t, rh)
    return best, rd, rh


def leg_shape(x, y, z, leg, west, east):
    (x0, y0, z0), (x1, y1, z1) = leg
    t = np.clip((y - y0) / (y1 - y0), 0, 1)
    xc, top = x0 + (x1 - x0) * t, z0 + (z1 - z0) * t
    side = np.maximum(xc - west - x, x - xc - east)
    return np.maximum(side, np.maximum(min(y0, y1) - y, y - max(y0, y1))), z - top, xc, top


def carve(x, y, z):
    """the hollows (negative inside), at any points"""
    q = np.stack([x, y, z], -1)
    c = np.full(x.shape, 1e3)
    for m, r in CAVE:
        c = np.minimum(c, rz.ball(q, m, r))
    for m, r, turn, tilt in SLOTS:
        near = (np.abs(x - m[0]) < 12) & (np.abs(y - m[1]) < 12) & (np.abs(z - m[2]) < 9)
        if near.any():
            p = rz.rot(q[near], m, 0.0, tilt, turn)
            c[near] = np.minimum(c[near], rz.ball(p, (0, 0, 0), r))
    return c


def rock_field():
    lo, hi = (-68.0, -66.0, -3.2), (76.0, 67.0, 77.0)
    ax = [np.arange(lo[i], hi[i] + STEP, STEP) for i in range(3)]
    F = np.full([len(a) for a in ax], 30.0)

    def sub(x0, x1, y0, y1, z0, z1):
        s = tuple(slice(max(0, int((a - ax[i][0]) / STEP)), max(0, int((b - ax[i][0]) / STEP) + 2))
                  for i, (a, b) in enumerate(((x0, x1), (y0, y1), (z0, z1))))
        x, y, z = np.meshgrid(*(ax[i][s[i]] for i in range(3)), indexing='ij')
        num, joint = blocks_at(x + 0.05 * z, y - 0.04 * z)
        bed = beds_at(x, y, z)
        # how far the block stands out: its bed's own measure, its own, and a dark joint between two of them
        own = HASH[(num * 31 + (bed // 3) * 977) % 4096]
        out = BED_OUT[bed] + 1.0 * own - 0.9 * np.clip(1 - joint / 0.55, 0, 1)
        return s, x, y, z, num, bed, out

    for m in M:
        (cx, cy), (rx, ry) = m['c'], m['r']
        R = max(rx, ry) * 1.35 + 5 + max(map(abs, m['lean']))
        s, x, y, z, num, bed, out = sub(cx - R, cx + R, cy - R, cy + R, m['z0'], m['h'] + 8)
        H = m['h'] - m['z0']
        # the tower steps in at the top of each hard bed: a ledge there
        pair = np.minimum(bed | 1, len(BEDS) - 2)
        ztop = BED_Z[pair] + (z - bed_height(x, y, z))
        t = np.clip((ztop - m['z0']) / H, 0, 1)
        k = 1 - (1 - (m['taper'] if m['top'] == 'cut' else 0.16)) * t ** 1.2 + 0.2 * np.clip(1 - t * H / 9, 0, 1) ** 1.5
        px, py = x - cx - m['lean'][0] * t ** 1.4, y - cy - m['lean'][1] * t ** 1.4
        c_, s_ = math.cos(m['rot']), math.sin(m['rot'])
        px, py = px * c_ + py * s_, -px * s_ + py * c_
        d = np.full(x.shape, -1e9)
        for a, q in m['corners']:
            nx, ny = math.cos(a) / rx, math.sin(a) / ry
            L = math.hypot(nx, ny)
            d = np.maximum(d, (px * nx + py * ny - q * k) / L)
        amp = np.clip(k * 1.4, 0.35, 1.0)
        d = d - out * amp
        # the broken crown: a slanted cut, every block ending at its own height
        jag = HASH[(num * 17 + m['seed']) % 4096] * m['crag']
        ztip = m['h'] - 2.0 + m['slope'][0] * px + m['slope'][1] * py + jag
        d = np.maximum(d, (z - ztip) * 0.85)
        F[s] = np.minimum(F[s], d)

    for pts, rs, yc, bend in ((ARCH, ARCH_R, -47.0, 0.0), (WINDOW, WINDOW_R, 47.6, 0.0)):
        x0, x1 = pts[0][0] - 9, pts[-1][0] + 9
        zz = [p[1] for p in pts]
        s, x, y, z, num, bed, out = sub(x0, x1, yc - 11, yc + 11, min(zz) - 9, max(zz) + 9)
        d, rd, rh = band(x, z, pts, rs)
        a, b = d - rh, np.abs(y - yc) - rd
        d = np.maximum(np.maximum(a, b), (a + b) * 0.72 + 0.7) - out * 0.75
        F[s] = rz.smin(F[s], d, 1.2)

    # the ledge's own rock: walls of blocks, a true walk on top
    for leg, west, east in ((LEGS[0], 4.2, 7.0), (LEGS[1], 4.0, 5.0), (LEGS[2], 4.2, 8.0)):
        s, x, y, z, num, bed, out = sub(28, 64, -28, 25, -3.2, 30)
        side, over, xc, top = leg_shape(x, y, z, leg, west, east)
        foot = np.clip((top - z) / 9.0, 0, 1) * 1.2
        F[s] = np.minimum(F[s], np.maximum(side - (out * 0.75 + foot) * np.clip((top - z) / 1.5, 0, 1), over))
    for outline, top, low in ((LAND1, 9.0, -3.2), (LAND2, 18.0, -3.2), (LOOK, 27.0, 20.8), (PERCH, PERCH_Z, -3.2)):
        xs, ys = [p[0] for p in outline], [p[1] for p in outline]
        s, x, y, z, num, bed, out = sub(min(xs) - 5, max(xs) + 5, min(ys) - 5, max(ys) + 5, low - 2, top + 3)
        d = poly_dist(x, y, outline)
        if low > 0:         # the lookout's slab: its underside climbs to the front edge
            d = np.maximum(d - out * 0.4, low + 2.2 * np.clip((46 - x) / 9, 0, 1) + 0.7 * HASH[(num * 13) % 4096] - z)
        else:
            d = d - (out * 0.7 + np.clip((top - z) / 9, 0, 1)) * np.clip((top - z) / 1.5, 0, 1)
        F[s] = np.minimum(F[s], np.maximum(d, z - top))
    s, x, y, z, num, bed, out = sub(49, 61, 18, 39, -3.2, 27)
    F[s] = np.minimum(F[s], np.maximum(poly_dist(x, y, [(50, 20.5), (59, 20), (59, 36), (50, 37)]), z - 27.0))

    # hollows, then the air over every walk
    x, y, z = np.meshgrid(*ax, indexing='ij')
    s = tuple(slice(None) for _ in range(3))
    num, joint = blocks_at(x + 0.05 * z, y - 0.04 * z)
    bed = beds_at(x, y, z)
    rough = BED_OUT[bed] * 0.8 + 0.9 * HASH[(num * 31 + (bed // 3) * 977) % 4096]
    F = np.maximum(F, -(carve(x, y, z) + rough * 0.8))
    for leg in LEGS:
        side, over, xc, top = leg_shape(x, y, z, leg, 3.7, 3.7)
        F = np.maximum(F, -np.maximum(side, np.maximum(-over, over - 10.5)))
    for outline, top, high in ((LAND1, 9.0, 10.5), (LAND2, 18.0, 11.0), (LOOK, 27.0, 14.0), (PERCH, PERCH_Z, 13.0)):
        F = np.maximum(F, -np.maximum(poly_dist(x, y, outline) + 0.6, np.maximum(top - z, z - top - high)))
    # the bowl's own air (the circles, the way in under the arch)
    for a, b, c in CIRCLES:
        F = np.maximum(F, -np.maximum(np.hypot(x - a, y - b) - c, z - 24.0))
    F = np.maximum(F, -np.maximum(np.maximum(np.abs(x) - 14.0, y + 20.0), z - 25.0))
    for a in range(3):
        for e in (0, -1):
            q = [slice(None)] * 3
            q[a] = e
            F[tuple(q)] = np.maximum(F[tuple(q)], 1e-3)
    return F, [a[0] for a in ax]


def thin_seen(v, f, tris, weight):
    """the mesh decimated to about `tris` triangles, more of them where `weight` (0..1 per vertex) is low"""
    me = bpy.data.meshes.new('rk')
    me.from_pydata([tuple(p) for p in v], [], [tuple(int(i) for i in q) for q in f])
    ob = bpy.data.objects.new('rk', me)
    bpy.context.scene.collection.objects.link(ob)
    n = sum(len(p.vertices) - 2 for p in me.polygons)
    g = ob.vertex_groups.new(name='w')
    for k in range(5):
        ids = np.nonzero((weight * 4.999).astype(int) == k)[0]
        g.add([int(i) for i in ids], 0.05 + k / 4.3, 'REPLACE')      # (0 would lock them)
    d = ob.modifiers.new('d', 'DECIMATE')
    d.ratio = tris / n
    d.use_collapse_triangulate = True
    d.vertex_group = 'w'
    d.vertex_group_factor = 0.01
    m2 = ob.evaluated_get(bpy.context.evaluated_depsgraph_get()).to_mesh()
    m2.calc_loop_triangles()
    vv = np.array([tuple(p.co) for p in m2.vertices])
    ff = np.array([tuple(t.vertices) for t in m2.loop_triangles])
    bpy.data.objects.remove(ob)
    return vv, ff


BVH = None
ROCK = []     # the rock's corners a, b, c and normals (arrays), kept for what is laid on it
GUANO = [(-13, 36, 33, 7), (5, 36, 33, 13), (24, 39, 30, 6), (-24, 34, 17, 6), (-42, 24, 22, 7), (-45, -12, 17, 7), (-20, -39, 27, 6), (42, 2, 27, 5)]      # (x, y, z, reach): ledges under the roosts, stained pale


def cliffs(tris=16700):
    """the rock's mesh into the groups skaly_n / _z / _w / _brama by place, coloured by bed, block and slope"""
    global BVH, G
    F, lo = rock_field()
    v, q = rz.nets(F, lo, STEP)
    q = rz.solids(v, q)
    keep = v[q].max(1)[:, 2] > -1.6        # (the feet in the ground are open below: nobody sees them)
    q = q[keep]
    used = np.unique(q)
    new = np.full(len(v), -1)
    new[used] = np.arange(len(used))
    v, q = v[used], new[q]
    # what the bowl does not see may be coarse: faces turned away from its middle, crowns
    a = v[q]
    n = np.cross(a[:, 2] - a[:, 0], a[:, 3] - a[:, 1])
    n /= np.linalg.norm(n, axis=1)[:, None] + 1e-9
    vn = np.zeros_like(v)
    for k in range(4):
        np.add.at(vn, q[:, k], n)
    to = np.stack([3 - v[:, 0], -5 - v[:, 1]], -1)
    to /= np.linalg.norm(to, axis=1)[:, None] + 1e-9
    away = np.clip(0.55 - (vn[:, :2] * to).sum(1) / (np.linalg.norm(vn, axis=1) + 1e-9), 0, 1)
    front = v[:, 1] < -26
    far = np.hypot(v[:, 0] - 3, v[:, 1]) > 44
    w = np.where(front | ~far, 0.15, np.clip(away, 0.15, 0.8)) + np.clip((v[:, 2] - 45) / 90, 0, 0.15)
    v, f = thin_seen(v, q, tris * 2, np.clip(w, 0, 0.999))
    for _ in range(4):
        print('  thinned to', len(f))
        if len(f) < tris * 1.04:
            break
        v, f = rz.thin(v, f, tris)
    BVH = BVHTree.FromPolygons([Vector(p) for p in v], [tuple(int(i) for i in t) for t in f])
    a, b, c = (v[f[:, i]] for i in range(3))
    n = np.cross(b - a, c - a)
    n /= np.linalg.norm(n, axis=1)[:, None] + 1e-12
    m = (a + b + c) / 3
    inside = m - n * 0.5
    bed = beds_at(inside[:, 0], inside[:, 1], inside[:, 2])
    num, _ = blocks_at(inside[:, 0] + 0.05 * inside[:, 2], inside[:, 1] - 0.04 * inside[:, 2])
    tone = HASH[(num * 53 + (bed // 2) * 211) % 4096]
    cut = carve(m[:, 0], m[:, 1], m[:, 2])
    group = np.where(m[:, 1] < -36, 0, np.where(m[:, 0] > 31, 1, np.where(m[:, 1] > 27, 2, 3)))
    names = ('skaly_brama', 'skaly_wschod', 'skaly_polnoc', 'skaly_zachod')
    for k in range(len(f)):
        fam = BEDS[bed[k]][2]
        nz = n[k][2]
        p = m[k]
        if cut[k] < 1.0 and nz < 0.75:       # in a hollow: darker the deeper
            deep = p[1] - 33 if abs(p[0] - 5) < 20 and p[1] > 30 and p[2] < 24 else 3 - np.linalg.norm(cut[k])
            if p[2] > 24 or abs(p[0] - 5) > 20:
                col = 'gardziel' if cut[k] < -0.3 else 'rdza_c'
            else:       # the great roost: a dark roof, its back wall beds of slate and rust one can still read
                col = 'gardziel' if p[2] > 13.5 and deep > 3 and nz < -0.2 else 'lupek2' if deep > 12 else 'rdza_c' if fam == 'soft' else 'rdza2'
        elif nz > 0.72:
            col = 'polka' if fam != 'lupek' else 'lupek'
        elif nz < -0.55:
            col = 'rdza_c'
        elif fam == 'soft':
            col = 'rdza_c' if tone[k] < 0.3 else 'lupek2'
        elif fam == 'lupek':
            col = 'lupek' if tone[k] > -0.2 else 'lupek2'
        else:
            col = fam if tone[k] > -0.5 else {'rdza': 'rdza2', 'rdza2': 'rdza', 'rdza3': 'rdza'}[fam]
        if nz > 0.45 and any(abs(p[2] - g[2]) < 3.5 and math.hypot(p[0] - g[0], p[1] - g[1]) < g[3] for g in GUANO):
            col = 'guano2'
        G = names[group[k]]
        tri(col, *(Vector(v[i]) for i in f[k]))
    ROCK.extend((a, b, c, n))
    print('ROCK', len(f))
    return F, lo


def cast(o, d, far=200):
    h = BVH.ray_cast(Vector(o), Vector(d).normalized(), far)
    return (h[0], h[1]) if h[0] is not None else (None, None)


# ---------------------------------------------------------------- the floor of the bowl
def smooth(t):
    t = min(1.0, max(0.0, t))
    return t * t * (3 - 2 * t)


def gz(x, y):
    """the ground: level in the circles and the ways, banks up to the walls, the roost's floor climbing inwards"""
    d = min(math.hypot(x - a, y - b) - c for a, b, c in CIRCLES)
    k = smooth((d - 1.0) / 13.0)
    if y < -26:
        k *= smooth((abs(x) - 15) / 8)
    k *= 1 - 0.85 * smooth((x - 21) / 5) * smooth((4 - y) / 8)            # the ledge's foot
    k *= 1 - 0.8 * smooth((8.5 - math.hypot(x + 28.5, y + 21)) / 5)       # the foot of the witch's steps
    z = 0.2 + 1.7 * k + 0.22 * k * math.sin(x * 0.55 + 1) * math.cos(y * 0.47)
    # between the two fight circles and the walls the bowl's floor swells and dips a little
    f = min(math.hypot(x - a, y - b) - c for a, b, c in CIRCLES[:2])
    if y > -26:
        z += 0.85 * smooth((f - 0.4) / 6.5) * (1 - k) * (0.62 + 0.38 * math.sin(x * 0.42 + 0.6) * math.cos(y * 0.36 + 0.5)) * \
            (1 - smooth((x - 27) / 4) * smooth((4 - y) / 8)) * (1 - smooth((13 - math.hypot(x + 28.5, y + 21)) / 5))
    if y > 31:
        z = max(z * (1 - smooth((y - 31) / 4)), 0.2 + 2.2 * smooth((y - 32) / 24) + 0.25 * math.sin(x * 0.8) * smooth((y - 33) / 6))
    return z


TRAIL = [(0.4, -65, 4.6), (1.4, -57, 4.4), (-1.0, -48, 4.0), (-3.6, -38, 3.6), (-2.2, -28, 3.3), (3.4, -18, 3.1), (7.2, -8, 2.9), (5.6, 3, 2.8),
         (2.2, 13, 2.7), (3.2, 23, 2.9), (5.4, 32, 3.4), (5.2, 40, 2.4), (3.6, 46, 0.6)]
SIDE1 = [(-3.0, -33.5, 2.2), (6, -33.6, 2.2), (15, -31.6, 2.2), (24, -28.6, 2.2), (31, -27.0, 2.5), (35.2, -23.4, 2.9)]
SIDE2 = [(-3.4, -31.0, 1.7), (-11, -27.4, 1.7), (-19, -25.0, 1.8), (-26, -22.6, 2.0), (-30.0, -20.4, 2.6)]
PUDDLES = [(-20.5, 6.5, 3.6, 2.3, 0.5), (24.8, 6.0, 2.7, 4.2, 0.2), (12.5, 36.5, 3.6, 2.2, 0.3), (-13.0, -33.5, 2.6, 1.7, 0.6), (16.8, -13.6, 3.5, 2.1, 0.3),
           (-8.5, 25.0, 2.7, 1.8, -0.3)]
SLABS = [(-19.4, 0.4, 3.0, 1.8, 0.4), (-15.8, 2.4, 1.6, 1.1, 1.0), (-22.6, -2.6, 1.8, 1.2, -0.3), (25.6, -3.4, 1.9, 2.9, 0.1), (23.2, -0.2, 1.2, 1.6, 0.5),
         (-21.8, 13.6, 1.8, 1.2, 0.2), (24.4, 11.0, 1.2, 1.9, 0.2)]
SPLATS = [(-8.6, 20.6, 1.5), (-4.6, 27.2, 1.2), (17.0, 24.4, 1.7), (19.8, 14.6, 1.3), (13.0, 28.4, 1.2), (-1.2, 30.4, 1.4), (-10.4, 11.8, 1.1),
          (-2.6, 40.6, 1.5), (9.4, 44.6, 1.7), (-25.0, -2.0, 1.2), (28.6, 20.0, 1.4), (17.4, 5.0, 1.0)]


def ring_pts(x, y, rx, ry, rot, n, rr, jit=0.16):
    out = []
    for k in range(n):
        a = 2 * math.pi * k / n
        q = rr.uniform(1 - jit, 1 + jit)
        u, w = rx * q * math.cos(a), ry * q * math.sin(a)
        out.append((x + u * math.cos(rot) - w * math.sin(rot), y + u * math.sin(rot) + w * math.cos(rot)))
    return out


def in_poly(x, y, pts):
    c = False
    for (a, b), (d, e) in zip(pts, pts[-1:] + pts[:-1]):
        if (b > y) != (e > y) and x < (d - a) * (y - b) / (e - b) + a:
            c = not c
    return c


def ribbon(path, rr, step=3.4):
    """the ragged outline of a trodden way along path (x, y, half width)"""
    P = []
    for i in range(len(path) - 1):
        p0, p1, p2, p3 = path[max(i - 1, 0)], path[i], path[i + 1], path[min(i + 2, len(path) - 1)]
        n = max(1, round(math.hypot(p2[0] - p1[0], p2[1] - p1[1]) / step))
        for k in range(n):
            t = k / n
            P.append(tuple(0.5 * (2 * b + (c - a) * t + (2 * a - 5 * b + 4 * c - d) * t * t + (3 * b - a - 3 * c + d) * t ** 3) for a, b, c, d in zip(p0, p1, p2, p3)))
    P.append(path[-1])
    L, Rr = [], []
    for i, p in enumerate(P):
        a, b = P[max(i - 1, 0)], P[min(i + 1, len(P) - 1)]
        dx, dy = b[0] - a[0], b[1] - a[1]
        q = math.hypot(dx, dy)
        w0, w1 = p[2] * rr.uniform(0.8, 1.2), p[2] * rr.uniform(0.8, 1.2)
        L.append((p[0] - dy / q * w0, p[1] + dx / q * w0))
        Rr.append((p[0] + dy / q * w1, p[1] - dx / q * w1))
    return L + Rr[::-1]


def floor(field, lo):
    global G
    G = 'niecka'
    rr = random.Random(31)
    k = int((1.4 - lo[2]) / STEP)

    def solid(x, y):
        i, j = int(round((x - lo[0]) / STEP)), int(round((y - lo[1]) / STEP))
        return field[i, j, k] if 0 <= i < field.shape[0] and 0 <= j < field.shape[1] else 9.0

    def inside(x, y):
        if y < -45:
            return abs(x) < 17.5 + 1.2 * math.sin(y * 1.3) - max(0, (-52 - y)) * 0.75 and y > -65
        return math.hypot(x - 2, y - 2) < (61 if abs(x - 5) < 14 else 58) and -48 < x < 62

    # the bowl's own air at the ground, flooded from its middle, two studs into the rock
    cell = 1.0
    ok, stack = set(), [(3, -5)]
    while stack:
        q = stack.pop()
        if q in ok or not inside(*q) or solid(*q) < (-3.4 if q[1] < 45 else -99):
            continue
        ok.add(q)
        stack += [(q[0] + 1, q[1]), (q[0] - 1, q[1]), (q[0], q[1] + 1), (q[0], q[1] - 1)]
    trails = [ribbon(p, rr) for p in (TRAIL, SIDE1, SIDE2)]
    outer = [ring_pts(x, y, a, b, r, 9, rr) for x, y, a, b, r in PUDDLES]
    inner = [[(x + (p[0] - x) * 0.86, y + (p[1] - y) * 0.86) for p in o] for (x, y, *_), o in zip(PUDDLES, outer)]
    ex, ey, _ = CIRCLES[1]
    ring = [ring_pts(ex, ey, r, r, 0.1, 20, rr, 0.09) for r in (12.6, 18.4)]
    pts, edges = [], []
    for o in trails + outer + inner + ring:
        n = len(pts)
        pts += o
        edges += [(n + i, n + (i + 1) % len(o)) for i in range(len(o))]
    s = 3.7
    for j in range(-20, 20):
        for i in range(-16, 20):
            x, y = (i + 0.5 * (j % 2)) * s + rr.uniform(-0.9, 0.9), j * s * 0.88 + rr.uniform(-0.9, 0.9)
            if (round(x), round(y)) in ok and all(math.hypot(x - p[0], y - p[1]) > 1.5 for p in pts):
                pts.append((x, y))
    # a rim along the edge of the flooded ground
    edge = [q for q in ok if sum((q[0] + a, q[1] + b) in ok for a, b in ((1, 0), (-1, 0), (0, 1), (0, -1))) < 4]
    for x, y in sorted(edge):
        if all(math.hypot(x - p[0], y - p[1]) > 2.3 for p in pts):
            pts.append((x, y))
    vs, _, fs, *_ = delaunay_2d_cdt([Vector(p) for p in pts], edges, [], 0, 1e-4)
    z = [gz(p.x, p.y) for p in vs]
    wet = {}
    for (x, y, *_), o in zip(PUDDLES, inner):
        low = min(gz(*p) for p in o) - 0.07
        for i, p in enumerate(vs):
            if any(abs(p.x - a) < 1e-3 and abs(p.y - b) < 1e-3 for a, b in o) or in_poly(p.x, p.y, o):
                z[i] = low
                wet[i] = 1
    used = {}
    for f in fs:
        if (round(sum(vs[i].x for i in f) / 3), round(sum(vs[i].y for i in f) / 3)) in ok:
            for a, b in zip(f, f[1:] + f[:1]):
                used[frozenset((a, b))] = used.get(frozenset((a, b)), 0) + 1
    for e, n in used.items():
        for i in e if n == 1 else ():
            if vs[i].y < -44:
                z[i] = -0.4
    for f in fs:
        cx, cy = sum(vs[i].x for i in f) / 3, sum(vs[i].y for i in f) / 3
        if (round(cx), round(cy)) not in ok:
            continue
        pal = math.sin(cx * 0.17 + 1.3) * math.cos(cy * 0.15 - 0.4) + rr.uniform(-0.22, 0.22)
        m = 'ziemia2' if pal > 0.35 else 'ziemia3' if pal < -0.4 else 'ziemia'
        if in_poly(cx, cy, ring[1]) or cy > 30:
            m = 'ziemia3' if in_poly(cx, cy, ring[0]) or rr.random() < 0.14 else 'ziemia4'
        if any(in_poly(cx, cy, t) for t in trails):
            m = 'sciezka' if rr.random() < 0.6 else 'sciezka2'
        if any(in_poly(cx, cy, t) for t in outer):
            m = 'woda' if all(i in wet for i in f) else 'ziemia3'
        a, b, c = (Vector((vs[i].x, vs[i].y, z[i])) for i in f)
        if (b - a).cross(c - a).z < 0:
            b, c = c, b
        tri(m, a, b, c)


# ---------------------------------------------------------------- walks: the ledge's worn strip, its rim stones, the witch's steps
def ledge():
    global G
    G = 'polka'
    rr = random.Random(5)
    for (a, b) in LEGS:
        n = 11
        rows = []
        for i in range(n + 1):
            p = Vector(a).lerp(Vector(b), i / n)
            row = []
            for q in (-1, 1):       # each side: the worn edge, and its skirt sunk into the rock beside it
                w = rr.uniform(1.7, 2.6)
                e = p + Vector((q * w, 0, 0.1))
                o = p + Vector((q * (w + 0.45), 0, 0))
                low = [h.z for h in (cast((o.x, o.y + d, p.z + 2.5), (0, 0, -1), 6)[0] for d in (-1.5, 0, 1.5)) if h is not None]
                o.z = min(low + [p.z - 0.3]) - 0.35
                row.append((o, e))
            rows.append([row[0][0], row[0][1], p + Vector((0, 0, 0.1)), row[1][1], row[1][0]])
        if a[1] > b[1]:
            rows = [k[::-1] for k in rows]
        for i, (u, w) in enumerate(zip(rows, rows[1:])):
            for j in range(4):
                m = 'polka' if j in (0, 3) else 'sciezka' if (i + j) % 3 else 'sciezka2'
                tri(m, u[j], u[j + 1], w[j + 1])
                tri(m, u[j], w[j + 1], w[j])
        for u, t in ((rows[0], -1), (rows[-1], 1)):      # its two ends go down into the landing
            y = Vector((0, 0.5 * t * (1 if a[1] < b[1] else -1), -0.6))
            for j in range(1, 3):
                c, d = (u[j], u[j + 1]) if t < 0 else (u[j + 1], u[j])
                tri('polka', c, c + y, d + y)
                tri('polka', c, d + y, d)
    G = 'krawedz'

    def rim(a, b, k, z0, z1):
        for i in range(k):
            t = (i + rr.uniform(0.2, 0.8)) / k
            x, y, z = a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t, z0 + (z1 - z0) * t
            s = rr.uniform(0.55, 1.1)
            p = cast((x, y, z + 3), (0, 0, -1), 8)[0]
            z = p.z if p is not None else z
            rock(rr.choice(('lupek', 'rdza2', 'lupek2', 'rdza')), (x, y, z - s * 0.12), (s, s * rr.uniform(0.8, 1.3), s * rr.uniform(0.6, 0.9)), rr.randrange(9999), 9, 0.5)
    rim((32.4, -12), (33.6, 16), 5, 2.4, 8.4)
    rim((41.9, 15), (41.9, -19), 6, 11.2, 17.2)
    rim((49.4, -18), (49.2, 16), 6, 19, 26)
    rim((33.4, 20), (33.2, 27), 2, 9, 9)
    rim((36.6, 24), (37.2, 30.5), 3, 27, 27)
    rim((38.6, 20.6), (47, 20.8), 3, 27, 27)
    lantern((33.9, 28.0, 9))
    lantern((55.0, -28.0, 18))
    lantern((38.8, 33.6, 27), 1.1)
    lantern((31.2, -29.6, gz(31.2, -29.6)))
    G = 'schody'
    for (cx, cy), (hx, hy), rot, top in STAIR:
        ring = ring_pts(cx, cy, hx, hy, rot, 4, rr, 0.0)
        box_ = [(-1, -1), (-0.2, -1.06), (1, -0.94), (1.04, 0.1), (0.96, 1), (0.1, 1.05), (-1, 1), (-1.05, 0.2)]
        c, s = math.cos(rot), math.sin(rot)
        top_, low = [], []
        for u, w in box_:
            u, w = u * hx * rr.uniform(0.95, 1.02), w * hy * rr.uniform(0.95, 1.02)
            top_.append((cx + u * c - w * s, cy + u * s + w * c, top))
            low.append((cx + 1.06 * (u * c - w * s), cy + 1.06 * (u * s + w * c), -0.8))
        hull('lupek' if rr.random() < 0.5 else 'polka', top_ + low)


# ---------------------------------------------------------------- stalactites, fallen ones, fangs
def spike(m, a, b, r, rr, n=5, bend=0.25):
    """a dripstone from its root a to its tip b: a swollen root, a waist, a point"""
    a, b = Vector(a), Vector(b)
    d = b - a
    L = d.length
    q = d.to_track_quat('Z', 'Y').to_matrix()
    off = q @ Vector((rr.uniform(-bend, bend) * r, rr.uniform(-bend, bend) * r, 0))
    b_ = BM.setdefault(G, {}).setdefault(m, bmesh.new())
    rings = []
    for t, k in ((-0.06, 1.15), (0.22, 0.78), (0.62, 0.44)):
        rings.append([b_.verts.new(XF @ (a + d * t + off * (4 * t * (1 - t)) + q @ Vector((r * k * math.cos(2 * math.pi * i / n) * rr.uniform(0.88, 1.12),
                      r * k * math.sin(2 * math.pi * i / n) * rr.uniform(0.88, 1.12), 0)))) for i in range(n)])
    tip = b_.verts.new(XF @ b)
    for lo_, hi_ in zip(rings, rings[1:]):
        for i in range(n):
            b_.faces.new([lo_[i], lo_[(i + 1) % n], hi_[(i + 1) % n], hi_[i]])
    for i in range(n):
        b_.faces.new([rings[-1][i], rings[-1][(i + 1) % n], tip])
    return L


def drum(m, a, b, r1, r2, rr, n=6, rag=0.35):
    """a broken length of dripstone from a to b: both ends ragged breaks"""
    a, b = Vector(a), Vector(b)
    d = b - a
    q = d.to_track_quat('Z', 'Y').to_matrix()
    pts = []
    for p, r, s in ((a, r1, -1), (b, r2, 1)):
        for i in range(n):
            w = 2 * math.pi * i / n
            pts.append(p + q @ Vector((r * math.cos(w), r * math.sin(w), s * rr.uniform(0, rag * r))))
    hull(m, pts)


def lump(m, pts, radii, rr, n=7, rag=0.0, m2=None):
    """a grown stone along pts: a bulging column of uneven rings; `rag`: its top broken off, else drawn to a point"""
    P = [Vector(p) for p in pts]
    skew = [rr.uniform(0.82, 1.16) for _ in range(n)]
    rings = []
    for i, p in enumerate(P):
        last = i == len(P) - 1
        rings.append([p + Vector((radii[i] * skew[k] * rr.uniform(0.9, 1.1) * math.cos(2 * math.pi * k / n + 0.25 * i), radii[i] * skew[k] * rr.uniform(0.9, 1.1) *
                      math.sin(2 * math.pi * k / n + 0.25 * i), rr.uniform(-0.15, 0.15) * radii[i] + (rr.uniform(-0.2, 1.0) * rag if last else 0))) for k in range(n)])
    for i, (lo_, hi_) in enumerate(zip(rings, rings[1:])):
        mm = m2 if m2 and i % 2 else m
        for k in range(n):
            tri(mm, lo_[k], lo_[(k + 1) % n], hi_[(k + 1) % n])
            tri(mm, lo_[k], hi_[(k + 1) % n], hi_[k])
    c = sum(rings[-1], Vector()) / n - Vector((0, 0, 0.3 * rag))
    for k in range(n):
        tri('polka' if rag else m, rings[-1][k], rings[-1][(k + 1) % n], c)


def fallen(x, y, L, r, yaw, seed, cuts=(0.42, 0.72)):
    """a stalactite come down: its thick root end, one or two broken lengths, the point, all lying in one line"""
    rr = random.Random(seed)
    d = Vector((math.cos(yaw), math.sin(yaw), 0))
    side = Vector((-d.y, d.x, 0))
    p = Vector((x, y, 0)) - d * L / 2
    ends = [0.0] + list(cuts) + [1.0]
    for i, (t0, t1) in enumerate(zip(ends, ends[1:])):
        r0, r1 = r * (1 - 0.82 * t0), r * (1 - 0.82 * t1)
        off = side * rr.uniform(-0.5, 0.5) * (i > 0)
        turn = side * rr.uniform(-0.1, 0.1) * L * (i > 0)
        a, b = p + d * (t0 * L + 0.35 * i) + off, p + d * (t1 * L + 0.35 * i - 0.2) + off + turn
        a.z, b.z = gz(a.x, a.y) + r0 * 0.62, gz(b.x, b.y) + r1 * 0.62
        m = 'polka' if i % 2 == 0 else 'rdza3'
        if t1 < 1:
            drum(m, a, b, r0, r1, rr)
        else:
            spike(m, a, b, r0, rr, 6)
    for k in range(4):
        q = p + d * rr.uniform(0, L * 0.8) + side * rr.choice((-1, 1)) * rr.uniform(r + 0.4, r + 1.8)
        if free(q.x, q.y, 0.5):
            s = rr.uniform(0.35, 0.7)
            rock(rr.choice(('polka', 'rdza2')), (q.x, q.y, gz(q.x, q.y) + s * 0.25), (s, s, s * 0.7), seed + k, 8, 0.5)


FALLEN = [(-26.0, 21.6, 11.0, 1.8, 1.2, 1), (27.2, 13.2, 8.5, 1.35, 1.45, 2), (-27.5, -33.0, 9.5, 1.5, 2.35, 3), (30.6, 25.0, 6.0, 1.1, 1.9, 4),
          (-29.6, 15.6, 5.5, 0.95, 0.2, 5), (23.0, -40.5, 6.0, 1.1, 0.3, 6)]
STUMPS = [(26.2, 19.0, 1.3, 3.2), (24.8, 25.4, 2.6, 11.5), (-16.4, 25.6, 2.6, 10.0), (-18.0, 17.2, 1.9, 6.4), (-8.6, 34.0, 1.3, 7.0), (19.4, 35.0, 1.2, 5.0)]
FANGS = [((-11.2, 30.8), (-6.6, 32.2), 15.0, 2.3), ((21.8, 32.0), (17.0, 32.6), 17.5, 2.5)]


def under(x, y, z, far=60):
    return cast((x, y, z), (0, 0, 1), far)[0]


def dripstone():
    global G
    rr = random.Random(41)
    G = 'stalaktyty'

    def hang(x, y, z0, L, r, far=60):
        p = under(x, y, z0, far)
        if p is None:
            return
        spike(rr.choice(('polka', 'rdza3', 'rdza2', 'lupek')), p, p + Vector((rr.uniform(-0.2, 0.2), rr.uniform(-0.2, 0.2), -L)), r, rr)
    # the roost's brow: a row of teeth, long at the sides, short over the way in
    for i in range(15):
        x = -7.5 + i * 1.75 + rr.uniform(-0.5, 0.5)
        side = abs(x - 5) / 12
        for y in np.arange(31.0, 37.0, 0.6):
            p = under(x, float(y), 6, 20)
            if p is not None:
                hang(x, float(y) + 0.7, 6, (2.0 + 3.6 * side) * rr.uniform(0.7, 1.25), rr.uniform(0.45, 0.85), 20)
                break
    for i in range(12):
        hang(rr.uniform(-6, 16), rr.uniform(38, 53), 8, rr.uniform(1.6, 4.6), rr.uniform(0.4, 0.8), 18)
    # the gate's arch, the lookout's slab
    for x in (-16.5, -13.2, -9.6, -3.0, 0.6, 4.2, 11.2, 14.4, 17.6):
        hang(x, -47 + rr.uniform(-2.6, 2.6), 14, rr.uniform(1.8, 4.4), rr.uniform(0.5, 0.95), 30)
    for x, y in ((38.5, 24), (41, 30.0), (43.5, 23.5), (40.5, 27.0), (46, 29.5)):
        hang(x, y, 14, rr.uniform(1.2, 2.4), rr.uniform(0.35, 0.6), 14)
    G = 'odlamki'
    for a in FALLEN:
        fallen(*a)
    for x, y, r, h in STUMPS:
        z = gz(x, y)
        u, w = rr.uniform(-0.5, 0.5), rr.uniform(-0.5, 0.5)
        lump('rdza2', [(x, y, z - 0.8), (x + u * 0.2, y, z + h * 0.16), (x + u * 0.5, y + w * 0.4, z + h * 0.42), (x + u * 0.7, y + w * 0.7, z + h * 0.7), (x + u, y + w, z + h)],
             [r * 1.75, r * 1.25, r * 0.84, r * 0.9, r * 0.58] if h < 6.4 else [r * 1.7, r * 1.15, r * 0.88, r * 0.7, r * 0.44], rr, 7, r * 0.9, 'rdza')
    G = 'kly'
    for (x, y), (tx, ty), h, r in FANGS:
        z = gz(x, y)
        a, b = Vector((x, y, z - 1.2)), Vector((tx, ty - 1.0, z + h))
        pts, rad = [], []
        for t, k in ((0, 1.6), (0.1, 1.2), (0.26, 0.86), (0.36, 0.95), (0.52, 0.66), (0.62, 0.7), (0.8, 0.36), (1.0, 0.04)):
            pts.append(a.lerp(b, t) + Vector(((x - tx) * 0.9 * t * (1 - t), 0, 0)))
            rad.append(r * k)
        lump('rdza2', pts, rad, rr, 8, 0.0, 'rdza')
        for q in (-1, 1):       # lesser ones grown at its foot
            fx, fy = x + q * r * 1.35, y + rr.uniform(-0.6, 0.8)
            if free(fx, fy, r * 0.4):
                hh = h * rr.uniform(0.22, 0.36)
                lump('rdza3', [(fx, fy, gz(fx, fy) - 0.6), (fx, fy, z + hh * 0.35), (fx + 0.2, fy, z + hh)], [r * 0.6, r * 0.36, 0.05], rr, 6)


# ---------------------------------------------------------------- bats, guano
def bat(p, rz_, s, rr, eyes=True):
    """a roosting bat: hooked to the rock at p, wings folded round it, ears, two faint eyes; it looks along its local -Y"""
    with place(p, rz=rz_, ry=rr.uniform(-0.08, 0.08)):
        def S(*pts):
            return [(x * s, y * s, z * s) for x, y, z in pts]
        hull('nietoperz', S((-0.16, 0, 0.35), (0.16, 0, 0.35), (0, 0.42, -0.9), (0.44, 0, -1.2), (-0.44, 0, -1.2), (0, -0.4, -1.3), (0, 0, -2.3)))
        for q in (-1, 1):
            hull('skrzydlo', S((q * 0.1, -0.12, 0.25), (q * 0.78, 0.12, -0.55), (q * 0.6, -0.42, -1.2), (q * 0.08, -0.5, -1.45), (q * 0.42, 0.1, -2.15)))
            hull('nietoperz', S((q * 0.1, -0.1, -2.5), (q * 0.36, -0.05, -2.4), (q * 0.24, 0.1, -2.45), (q * 0.42, -0.02, -3.2)))
        hull('nietoperz', S((-0.32, 0.05, -2.2), (0.32, 0.05, -2.2), (0, 0.3, -2.35), (-0.2, -0.1, -2.72), (0.2, -0.1, -2.72), (0, -0.52, -2.4), (0, -0.2, -2.05)))
        if eyes:
            for q in (-1, 1):
                poly('oko', S((q * 0.08, -0.45, -2.4), (q * 0.25, -0.3, -2.36), (q * 0.22, -0.32, -2.52), (q * 0.09, -0.42, -2.5)) if q < 0 else
                     S((0.08, -0.45, -2.4), (0.09, -0.42, -2.5), (0.22, -0.32, -2.52), (0.25, -0.3, -2.36)))


def bats():
    global G
    G = 'nietoperze'
    rr = random.Random(23)
    n = 0
    for cx, cy, z0, far, r, k in ((0.0, 36.5, 7, 20, 3.4, 9), (9.6, 37.0, 7, 20, 3.6, 10), (4.6, 42.5, 7, 20, 3.6, 9), (-4.5, 44.0, 6, 16, 2.6, 5), (13.6, 44.5, 6, 16, 2.6, 5),
                                  (-7.0, -46.6, 14, 30, 2.6, 5), (8.0, -47.4, 14, 30, 2.4, 4), (41.8, 26.5, 14, 14, 2.4, 3)):
        done = []
        for _ in range(60):
            a, d = rr.uniform(0, 6.283), r * math.sqrt(rr.random())
            x, y = cx + d * math.cos(a), cy + d * math.sin(a)
            if len(done) >= k or any(math.hypot(x - u, y - w) < 1.5 for u, w in done):
                continue
            p = under(x, y, z0, far)
            if p is None:
                continue
            done.append((x, y))
            bat(p, rr.uniform(-0.7, 0.7) + (math.pi if cy < 0 and rr.random() < 0.3 else 0), rr.uniform(0.95, 1.5), rr)
            n += 1
    # a pair of eyes in the dark of some slots
    G = 'oczy'
    for i, (m, r, *_) in enumerate(SLOTS):
        if i % 2 == 0:
            to = Vector((3 - m[0], -5 - m[1], 0)).normalized()
            c = Vector(m) - to * 0.6
            sd = Vector((-to.y, to.x, 0))
            for q in (-1, 1):
                e = c + sd * (0.34 * q)
                u = Vector((0, 0, 0.16))
                tri('oko', e - sd * 0.2, e + sd * 0.2 - u * 0.4, e + u)
    print('BATS', n)


def clip(pts, uv, outline):
    """the polygon pts (its plan uv alongside) cut to a convex counter-clockwise outline"""
    for (ax, ay), (bx, by) in zip(outline, outline[1:] + outline[:1]):
        side = [(bx - ax) * (w - ay) - (by - ay) * (u - ax) for u, w in uv]
        np_, nu = [], []
        for i in range(len(pts)):
            j = (i + 1) % len(pts)
            if side[i] >= 0:
                np_.append(pts[i])
                nu.append(uv[i])
            if (side[i] >= 0) != (side[j] >= 0):
                t = side[i] / (side[i] - side[j])
                np_.append(pts[i].lerp(pts[j], t))
                nu.append((uv[i][0] + (uv[j][0] - uv[i][0]) * t, uv[i][1] + (uv[j][1] - uv[i][1]) * t))
        pts, uv = np_, nu
        if len(pts) < 3:
            return []
    return pts


def lip(ang, z, reach=9.0, o=(3, -5)):
    """the ledge's lip or the overhang's foot nearest to height z on the face seen at the angle: (point, view)"""
    a = math.radians(ang)
    v = Vector((math.cos(a), math.sin(a), 0))
    best, last, flat = None, None, False
    for zz in np.arange(z + reach, z - reach, -0.3):
        p, n = cast((o[0], o[1], zz), v)
        d = None if p is None else (p - Vector((o[0], o[1], zz))).length
        if last is not None and d is not None and (abs(d - last) > 0.55 or flat) and abs(n.z) < 0.7 and (best is None or abs(zz - z) < abs(best[0].z - z)):
            best = (p, v)
        last, flat = d, d is not None and abs(n.z) > 0.5
    return best


def streak(p, v, L, w, m, lean):
    """a thin run of guano from p down, wide near its root and drawn to a point: a shape projected on the rock's faces"""
    sd = Vector((-v.y, v.x, 0))
    out = [(x * w + lean * t, 0.1 - t * L) for x, t in ((-0.6, 0), (-1, 0.18), (-0.6, 0.6), (0, 1), (0.55, 0.65), (1, 0.22), (0.7, 0))]
    A, B, C, N = ROCK
    mid = (A + B + C) / 3 - np.array(p)
    lo_, hi_ = np.minimum(np.minimum(A, B), C), np.maximum(np.maximum(A, B), C)
    S = np.stack([(q - np.array(p)) @ np.array(sd) for q in (A, B, C)])
    keep = (S.min(0) < w + abs(lean)) & (S.max(0) > -w - abs(lean)) & (hi_[:, 2] > p.z - L) & (lo_[:, 2] < p.z + 0.2) & \
        (N @ np.array(v) < -0.25) & (np.abs(N[:, 2]) < 0.8) & (np.abs(mid @ np.array(v)) < 14)
    for k in np.nonzero(keep)[0]:
        P = [Vector(q[k]) for q in (A, B, C)]
        uv = [((q - p).dot(sd), q.z - p.z) for q in P]
        n = Vector(N[k])
        q = clip(P, uv, out)
        if len(q) < 3:
            continue
        c = sum(q, Vector()) / len(q)
        if abs((c - p).dot(v)) > 2.6 or c.z < 0.8 or BVH.ray_cast(c + n * 0.05, -v, 6)[0] is not None:
            continue
        q = [e + n * 0.05 for e in q]
        for i in range(1, len(q) - 1):
            if (q[i] - q[0]).cross(q[i + 1] - q[0]).length > 0.004:
                tri(m, q[0], q[i], q[i + 1])


# groups of runs: the angle from the bowl, about what height, how many, the longest
STREAKS = [(97, 33, 4, 6.5), (74, 27, 3, 6), (111, 36, 3, 8), (121, 21, 4, 5), (128, 38, 3, 9), (147, 24, 5, 7), (166, 28, 3, 7), (189, 19, 4, 6),
           (207, 25, 3, 7), (61, 38, 4, 8), (46, 25, 2, 5), (12, 14, 3, 4), (338, 14, 3, 4), (318, 25, 3, 6), (104, 51, 3, 9), (24, 38, 2, 7)]


def splash(x, y, r, rr):
    """a low, ragged splash of droppings: a grey middle running out into the ground, a few drops round it"""
    n = rr.choice((9, 10, 11))
    turn = rr.uniform(0, 6.28)
    R = [rr.choice((0.55, 0.8, 1.05, 1.35)) * rr.uniform(0.85, 1.15) for _ in range(n)]
    P = [(math.cos(turn + 2 * math.pi * i / n), math.sin(turn + 2 * math.pi * i / n)) for i in range(n)]

    def at(i, k, up):
        u, w = x + P[i % n][0] * r * k, y + P[i % n][1] * r * k * 0.8
        return Vector((u, w, gz(u, w) + up))
    mid = Vector((x, y, gz(x, y) + 0.2))
    for i in range(n):
        j = (i + 1) % n
        a, b = at(i, 0.5 * R[i], 0.15), at(j, 0.5 * R[j], 0.15)
        c, d = at(i, R[i], -0.08), at(j, R[j], -0.08)
        tri('guano2', mid, a, b)
        tri('guano3', a, c, d)
        tri('guano3', a, d, b)
    for _ in range(2):
        a, q = rr.uniform(0, 6.28), r * rr.uniform(1.4, 2.0)
        u, w, e = x + q * math.cos(a), y + q * math.sin(a) * 0.8, rr.uniform(0.2, 0.42)
        ring = [Vector((u + e * math.cos(t * 1.257), w + e * 0.8 * math.sin(t * 1.257), gz(u, w) - 0.05)) for t in range(5)]
        for t in range(5):
            tri('guano3', Vector((u, w, gz(u, w) + 0.13)), ring[t], ring[(t + 1) % 5])


def guano():
    global G
    G = 'guano'
    rr = random.Random(52)
    n = 0
    for a, z, k, L in STREAKS:
        first = lip(a, z)
        if first is None:
            print('  no ledge at', a, z)
            continue
        off = 0.0
        for i in range(k):
            at = lip(a + off, first[0].z, 2.4)
            off += rr.choice((0.5, 0.8, 1.3, 2.0)) * 20 / max(14, (first[0] - Vector((3, -5, 0))).length)
            if at is None:
                continue
            streak(at[0], at[1], L * rr.choice((0.35, 0.5, 0.75, 1.0)) * rr.uniform(0.85, 1.15), rr.uniform(0.09, 0.24), rr.choice(('guano', 'guano2', 'guano2')), rr.uniform(-0.25, 0.25))
            n += 1
    print('STREAKS', n)
    for x, y, r in SPLATS:
        splash(x, y, r, rr)
    # heaps on the roost's floor under the clusters
    for x, y, r in ((0, 38.5, 2.6), (9.6, 40.5, 3.0), (4.4, 46.4, 3.4), (-4.6, 44, 2.0), (13.6, 45, 2.2)):
        z = gz(x, y)
        n = 8
        pts = []
        for i in range(n):
            a = 2 * math.pi * i / n
            q = r * rr.uniform(0.7, 1.25)
            pts.append((x + q * math.cos(a), y + q * math.sin(a), z - 0.4))
            pts.append((x + 0.5 * q * math.cos(a), y + 0.5 * q * math.sin(a), z + r * rr.uniform(0.12, 0.22)))
        pts.append((x + 0.2, y, z + r * 0.3))
        hull('guano2', pts)


# ---------------------------------------------------------------- dead trees, fungus, scree, bones
def dead_tree(base, d, h, seed, r0=0.9):
    """a dead twisted tree gripping the rock: a wandering trunk that turns up to the light, crooked upward branches"""
    rr = random.Random(seed)
    d = Vector(d).normalized()
    p0 = Vector(base) - d * 1.2
    r, swirl = r0, rr.uniform(0, 6.28)
    for i in range(5):
        q = p0 + d * h / 5 * rr.uniform(0.85, 1.15)
        r2 = r * 0.77
        limb('kora' if i % 2 else 'kora2', p0, q, r, r2, 5)
        if i >= 1:
            a = swirl + i * 2.4
            bd = (d * 0.5 + Vector((math.cos(a), math.sin(a), rr.uniform(0.15, 0.6)))).normalized()
            bp, br, BL = q, r2 * 0.62, h * rr.uniform(0.15, 0.22)
            for s in range(3):
                bq = bp + bd * BL
                limb('kora2' if s % 2 else 'kora', bp, bq, br, br * 0.55 if s < 2 else 0.0, 4 if s < 1 else 3)
                bp, br = bq, br * 0.55
                bd = (bd + Vector((rr.uniform(-0.6, 0.6), rr.uniform(-0.6, 0.6), rr.uniform(0.1, 0.75)))).normalized()
                BL *= 0.85
        p0, r = q, r2
        d = (d * 0.8 + Vector((math.cos(swirl + i * 1.7) * 0.42, math.sin(swirl + i * 1.7) * 0.42, 0.55))).normalized()
    limb('kora', p0, p0 + d * h * 0.2, r, 0.0, 4)
    for k in range(4):
        a = k * 1.57 + rr.uniform(-0.3, 0.3)
        e = Vector(base) + Vector((math.cos(a) * r0 * 2.6, math.sin(a) * r0 * 2.6, -r0 * rr.uniform(0.6, 1.2)))
        limb('kora', Vector(base) + Vector((0, 0, r0 * 0.5)), e, r0 * 0.5, r0 * 0.12, 4)


TREES = [(-20.5, -57.5, 13, 9, 1.05), (56, 33.5, 11, 8, 0.85), (4.5, 47.6, 11, 7, 0.85), (-41, 18, 11, 6, 0.85)]


def drop(x, y, z=120):
    return cast((x, y, z), (0, 0, -1), 200)[0]


def trees():
    global G
    G = 'drzewa'
    for x, y, h, s, r in TREES:
        p = drop(x, y)
        dead_tree(p if p is not None else (x, y, 0), (0.1, 0.05, 1), h, 400 + s, r)


def mushroom(x, y, z, s, rr):
    lx, ly = rr.uniform(-0.25, 0.25) * s, rr.uniform(-0.25, 0.25) * s
    limb('trzon', (x, y, z - 0.3), (x + lx, y + ly, z + s * 1.4), 0.2 * s, 0.13 * s, 4)
    cyl(rr.choice(('grzyb', 'grzyb2')), (x + lx, y + ly, z + s * 1.25), 0.75 * s, 0.5 * s, 6, 0.2 * s, (rr.uniform(-0.2, 0.2), rr.uniform(-0.2, 0.2), 0))


def foot(ang, z=1.6, back=1.4, o=(3, -5)):
    """a point on the ground at the wall's foot seen from the bowl's middle"""
    a = math.radians(ang)
    v = Vector((math.cos(a), math.sin(a), 0))
    p, _ = cast((o[0], o[1], z), v)
    return None if p is None else p - v * back


def small_things():
    global G
    rr = random.Random(61)
    G = 'grzyby'
    for a, k in ((118, 5), (141, 4), (208, 4), (58, 4), (232, 3)):
        c = foot(a)
        if c is None:
            continue
        for i in range(k):
            x, y = c.x + rr.uniform(-1.8, 1.8), c.y + rr.uniform(-1.4, 1.4)
            if free(x, y, 1.0):
                mushroom(x, y, gz(x, y), rr.uniform(0.5, 1.3), rr)
        LIGHTS.append(((c.x, c.y, c.z + 1.5), 90, (0.5, 0.2, 1.0)))
    G = 'piarg'
    for k in range(34):
        a = 50 + k * 6.6 + rr.uniform(-3, 3)
        s = rr.choice((0.7, 1.0, 1.4, 1.9, 2.4))
        p = foot(a, 1.6, s * 0.6)
        if p is None or not free(p.x, p.y, s + 0.4) or (abs(p.x - 5) < 13 and p.y > 28) or math.hypot(p.x + 31, p.y + 15) < 8.5:
            continue
        rock(rr.choice(('rdza', 'rdza2', 'lupek', 'rdza3', 'lupek2')), (p.x, p.y, gz(p.x, p.y) + s * 0.25), (s, s * rr.uniform(0.7, 1.1), s * rr.uniform(0.6, 0.95)), 700 + k, 10, 0.6)
    for x, y, s in ((-17.4, -60.5, 2.2), (18.5, -60, 2.0), (-46, -52, 2.8), (47, -54, 2.6), (-65.5, -24, 2.6), (-66, 24, 2.8), (-38, 60, 2.6), (45, 59, 2.6)):
        p = drop(x, y)
        if p is None or p.z < 1:
            rock(rr.choice(('rdza', 'rdza2', 'lupek')), (x, y, s * 0.3), (s, s * 0.85, s * 0.8), rr.randrange(9999), 11, 0.6)
    # old, clean, small bones: under the roosts and round the Elite's place
    G = 'kosci'
    for x, y, k in ((-14.0, 15.6, 4), (15.0, 34.6, 4), (-6.2, 38.0, 4), (23.6, 11.8, 4)):
        for i in range(k):
            a = rr.uniform(0, 6.28)
            px, py, L = x + rr.uniform(-1.6, 1.6), y + rr.uniform(-1.5, 1.5), rr.uniform(0.8, 1.9)
            if not free(px, py, 0.4):
                continue
            q = (px + L * math.cos(a), py + L * math.sin(a))
            limb('kosc' if i % 2 else 'kosc2', (px, py, gz(px, py) + 0.12), (q[0], q[1], gz(*q) + 0.18), 0.14, 0.1, 4)
        with place((x + 0.5, y + 0.6, gz(x, y)), rz=rr.uniform(0, 6)):
            hull('kosc', [(-0.4, 0.4, 0), (0.4, 0.4, 0), (-0.45, 0.2, 0.75), (0.45, 0.2, 0.75), (-0.4, -0.3, 0.05), (0.4, -0.3, 0.05), (-0.18, -1.2, 0.05), (0.18, -1.2, 0.05),
                          (-0.15, -1.1, 0.32), (0.15, -1.1, 0.32), (-0.35, -0.3, 0.7), (0.35, -0.3, 0.7)])
            for sx in (-1, 1):
                box('gardziel', (sx * 0.3, -0.45, 0.45), (0.2, 0.2, 0.22))


    # flat ones strewn along the dark ring round the Elite's place: nothing to stumble on
    ex, ey, _ = CIRCLES[1]
    for i in range(24):
        a, q = rr.uniform(0, 6.28), rr.uniform(13.8, 18.0)
        x, y, L, t = ex + q * math.cos(a), ey + q * math.sin(a), rr.uniform(0.7, 1.7), rr.uniform(0, 6.28)
        if abs(x - 5) < 6 or y > 29:
            continue
        e = (x + L * math.cos(t), y + L * math.sin(t))
        limb('kosc' if i % 3 == 0 else 'kosc2', (x, y, gz(x, y) + 0.08), (*e, gz(*e) + 0.1), 0.13, 0.1, 4)
        if i % 2:
            blob('kosc2', (x, y, gz(x, y) + 0.1), (0.24, 0.2, 0.17), i, 6)
    # the ribs of a stag, half sunk, west of it
    with place((-21.5, 10.6, gz(-21.5, 10.6)), rz=0.5):
        limb('kosc2', (0, -2.6, 0.1), (0, 2.8, 0.2), 0.2, 0.14, 5)
        for i in range(4):
            y, h = -1.8 + i * 1.15, (1.7, 2.0, 1.8, 1.3)[i]
            for q in (-1, 1):
                if (i, q) != (3, 1):
                    limb('kosc', (q * h * 0.62, y, -0.3), (q * h * 0.7, y + 0.1, h * 0.6), 0.13, 0.12, 4)
                    limb('kosc', (q * h * 0.7, y + 0.1, h * 0.6), (q * h * 0.3, y + 0.3, h * 1.15), 0.12, 0.04, 4)
    # low shelves of the bed rock coming through the floor, outside both fight circles
    G = 'plyty'
    for x, y, a, b, t in SLABS:
        z = gz(x, y)
        o = ring_pts(x, y, a, b, t, 7, rr, 0.2)
        hull(rr.choice(('rdza2', 'rdza3')), [(p, q, z - 0.7) for p, q in o] + [(x + (p - x) * 0.86, y + (q - y) * 0.86, z + 0.16) for p, q in o])


# ---------------------------------------------------------------- the marsh witch's perch
def sheet(m, m2, rows):
    """cloth or hide of point rows, both sides drawn"""
    for i in range(len(rows) - 1):
        for j in range(len(rows[0]) - 1):
            a, b, c, d = rows[i][j], rows[i][j + 1], rows[i + 1][j + 1], rows[i + 1][j]
            n = (b - a).cross(d - a).normalized() * 0.07
            mm = m if (i + j) % 3 else m2
            tri(mm, a + n, b + n, c + n)
            tri(mm, a + n, c + n, d + n)
            tri(mm, a - n, c - n, b - n)
            tri(mm, a - n, d - n, c - n)


def witch():
    global G
    G = 'wiedzma'
    rr = random.Random(88)
    z = PERCH_Z
    # the canopy: two crooked posts at the edge, a patched hide drawn over them and back to the rock, its front hem ragged
    posts = [(-31.8, 2.4), (-32.2, 10.2)]
    tops, herbs = [], []
    for x, y in posts:
        a, b, c = Vector((x, y, z - 0.4)), Vector((x - 0.5, y + rr.uniform(-0.4, 0.4), z + 4.2)), Vector((x + 0.1, y, z + 9.0))
        limb('drewno', a, b, 0.42, 0.34, 6)
        limb('drewno2', b - (b - a) * 0.05, c, 0.35, 0.24, 6)
        tops.append(c)
        herbs += [b.lerp(c, t) + Vector((0.34, q, 0)) for t, q in ((0.34, 0.1), (0.1, -0.2))[:1 if y < 5 else 2]]
    a, b = tops
    u = (b - a).normalized()
    a, b = a - u * 1.0, b + u * 0.8
    rows = []
    for i in range(5):
        t = (i - 1) / 3
        row = []
        for j in range(5):
            s = j / 4
            p = a.lerp(b, s) + Vector((0.5 - 12.4 * t, 0, 0.1 + 1.6 * t - 2.0 * t * (1 - t) - 0.35 * math.sin(math.pi * s) + (0.5 if j in (1, 3) else 0)))
            if i == 0:
                p = a.lerp(b, s) + Vector((1.5, 0, -1.5 - (1.0 if j % 2 else 0)))
            row.append(p)
        rows.append(row)
    sheet('skora', 'plotno', rows)
    # the hide hangs down its side towards the gate too, torn: seen from there the canopy is cloth, not a bare arm on a post
    edge = [r[0] for r in rows[1:]]
    drops = [2.1, 3.0, 1.9, 2.6]
    sheet('plotno', 'skora', [edge, [p + Vector((0.2, -0.5, -d * 0.55)) for p, d in zip(edge, drops)],
                              [p + Vector((0.1 * (-1) ** k, -0.7, -d)) for k, (p, d) in enumerate(zip(edge, drops))]])
    # herbs tied in bundles to the posts
    for p in herbs:
        cyl(rr.choice(('ziolo', 'ziolo2')), (p.x, p.y, p.z - 1.2), 0.42, 1.5, 5, 0.12)
    # her charm pole at the shelf's edge, seen from under the arch: a tall crooked stem bound with cloth, a bat's wing of
    # hide on one side, a jar of her brew alight in its forked top
    px, py = POLE
    stem = [Vector((px, py, z - 0.8)), Vector((px + 0.5, py - 0.3, z + 4.6)), Vector((px + 0.1, py + 0.1, z + 9.6)), Vector((px + 0.8, py - 0.4, z + 14.2))]
    for i, (p, q) in enumerate(zip(stem, stem[1:])):
        limb('drewno' if i % 2 == 0 else 'drewno2', p, q + (q - p).normalized() * 0.15, 0.5 - 0.1 * i, 0.42 - 0.1 * i, 6)
    for t, m in ((0.35, 'plotno'), (0.62, 'skora'), (0.9, 'plotno')):
        p = stem[1].lerp(stem[2], t)
        cyl(m, (p.x, p.y, p.z), 0.52, 0.55, 7, 0.46, (0.12, 0.1, 0))
    top = stem[-1]
    for t in (0.6, 2.7, 4.8):
        d = Vector((math.cos(t), math.sin(t), 0))
        limb('drewno2', top - Vector((0, 0, 0.3)), top + d * 0.95 + Vector((0, 0, 0.7)), 0.17, 0.13, 4)
        limb('drewno2', top + d * 0.95 + Vector((0, 0, 0.7)), top + d * 0.75 + Vector((0, 0, 2.3)), 0.13, 0.02, 4)
    cyl('wywar', (top.x, top.y, top.z + 0.15), 0.42, 0.75, 7, 0.66)
    cyl('wywar', (top.x, top.y, top.z + 0.9), 0.66, 0.6, 7, 0.3)
    LIGHTS.append(((top.x + 0.9, top.y - 1.0, top.z + 1.2), 500, (0.45, 1.0, 0.3)))
    p = stem[2] + Vector((0, 0, 3.0))
    d = Vector((0.8, 0.6, 0))
    sheet('plotno', 'plotno', [[p, p + d * 1.8 + Vector((0, 0, 0.9)), p + d * 3.6 + Vector((0, 0, 0.5)), p + d * 5.0 + Vector((0, 0, -0.9))],
                               [p - Vector((0, 0, 3.6)), p + d * 1.4 + Vector((0, 0, -2.2)), p + d * 2.7 + Vector((0, 0, -2.6)), p + d * 4.6 + Vector((0, 0, -2.0))]])
    # the cauldron over its fire, near the edge: seen from the way in
    cx, cy = CAULDRON
    for i in range(6):
        t = i * 1.047
        rock('lupek2', (cx + 1.5 * math.cos(t), cy + 1.5 * math.sin(t), z + 0.2), (0.6, 0.5, 0.5), 20 + i, 8, 0.5)
    for i in range(3):
        t = i * 2.1 + 0.4
        limb('wegiel', (cx + 1.0 * math.cos(t), cy + 1.0 * math.sin(t), z + 0.15), (cx - 0.3 * math.cos(t), cy - 0.3 * math.sin(t), z + 0.5), 0.2, 0.14, 4)
        cyl('ogien', (cx + 0.4 * math.cos(t), cy + 0.4 * math.sin(t), z + 0.2), 0.3, 0.9, 4, 0.0)
    cyl('metal', (cx, cy, z + 1.0), 0.95, 0.9, 9, 1.7)
    cyl('metal', (cx, cy, z + 1.9), 1.7, 1.0, 9, 1.4)
    cyl('metal', (cx, cy, z + 2.85), 1.6, 0.22, 9)
    # the brew stands over the rim, runs down the pot's side and gives off a slow green vapour
    cyl('wywar', (cx, cy, z + 3.0), 1.42, 0.35, 9, 1.05)
    cyl('wywar', (cx, cy, z + 3.33), 1.05, 0.25, 9, 0.4)
    for t, h in ((-0.9, 1.5), (-0.2, 0.9), (-1.9, 1.1), (0.7, 1.3), (-2.8, 0.8)):
        d = Vector((math.cos(t), math.sin(t), 0))
        o = Vector((cx, cy, z))
        limb('wywar', o + d * 1.6 + Vector((0, 0, 3.15)), o + d * 1.72 + Vector((0, 0, 3.05 - h)), 0.24, 0.09, 4)
    lump('opar', [(cx + a, cy + b, z + 3.3 + h) for a, b, h in ((0, 0, 0), (0.25, -0.2, 0.8), (0.1, 0.1, 1.8), (-0.35, 0.3, 2.8), (-0.1, 0.1, 3.9), (0.35, -0.2, 5.2))],
         [0.7, 0.62, 0.5, 0.42, 0.26, 0.04], rr, 6)
    for t in (0.5, 2.6, 4.7):
        limb('metal', (cx + 1.2 * math.cos(t), cy + 1.2 * math.sin(t), z + 1.6), (cx + 1.6 * math.cos(t), cy + 1.6 * math.sin(t), z - 0.1), 0.15, 0.11, 4)
    limb('drewno', (cx - 0.5, cy + 0.4, z + 3.0), (cx - 1.7, cy + 1.6, z + 5.4), 0.11, 0.08, 4)
    LIGHTS.append(((cx + 1.6, cy - 1.2, z + 4.6), 1500, (0.4, 1.0, 0.25)))
    # her stump, the shelf stone with jars and candles against the rock
    cyl('drewno', (-38.0, -2.4, z - 0.1), 0.95, 1.5, 7, 0.8)
    cyl('drewno2', (-38.0, -2.4, z + 1.4), 0.7, 0.06, 7)
    with place((-41.6, 1.4, z), rz=1.45):
        rock('lupek', (0, 0, 0.6), (2.7, 1.2, 1.3), 5, 12, 0.6)
        box('lupek2', (0, 0, 1.75), (5.0, 2.0, 0.35), (0.02, -0.02, 0.05))
        for px, py, s, m in ((-1.9, 0.3, 0.6, 'glina'), (-1.0, 0.5, 0.45, 'glina2'), (1.7, 0.35, 0.7, 'glina2'), (0.9, 0.55, 0.4, 'glina')):
            cyl(m, (px, py, 1.9), 0.55 * s, 0.7 * s, 6, 0.95 * s)
            cyl(m, (px, py, 1.9 + 0.7 * s), 0.95 * s, 0.7 * s, 6, 0.45 * s)
            cyl('wywar' if s > 0.5 else 'metal', (px, py, 1.9 + 1.4 * s), 0.42 * s, 0.18 * s, 6)
        for px, py, h in ((-0.1, -0.3, 0.9), (0.3, 0.1, 0.6), (-0.4, 0.2, 0.5)):
            cyl('swieca', (px, py, 1.9), 0.17, h, 5)
            cyl('ogien', (px, py, 1.9 + h), 0.12, 0.4, 4, 0.0)
    LIGHTS.append(((-39.6, 1.6, z + 3.6), 420, (1.0, 0.62, 0.3)))
    # a bed of furs under the canopy, a basket, her staff against the post
    with place((-38.6, 8.0, z), rz=0.2):
        hull('skora2', [(-2.9, -1.5, 0), (2.9, -1.4, 0), (2.8, 1.5, 0), (-2.8, 1.6, 0), (-2.5, -1.1, 0.55), (2.5, -1.0, 0.45), (2.4, 1.1, 0.5), (-2.4, 1.2, 0.6)])
        hull('plotno', [(-1.0, -1.7, 0.1), (2.6, -1.6, 0.1), (2.6, 1.7, 0.1), (-1.0, 1.8, 0.1), (-0.8, -1.2, 0.8), (2.3, -1.1, 0.7), (2.3, 1.2, 0.72), (-0.8, 1.3, 0.85)])
        hull('skora', [(-2.6, -0.9, 0.5), (-1.4, -0.9, 0.5), (-1.4, 0.9, 0.5), (-2.6, 0.9, 0.5), (-2.4, -0.6, 1.05), (-1.6, -0.6, 1.05), (-1.6, 0.6, 1.05), (-2.4, 0.6, 1.05)])
    cyl('drewno', (-34.2, 9.6, z), 0.75, 1.1, 7, 1.05)
    cyl('ziolo', (-34.2, 9.6, z + 1.05), 0.85, 0.4, 6, 0.3)
    limb('drewno2', (-32.9, 1.4, z), (-32.1, 2.1, z + 5.6), 0.14, 0.12, 5)
    cyl('grzyb2', (-32.15, 2.05, z + 5.5), 0.55, 0.6, 6, 0.12)
    # her sign at the foot of the steps: a crooked post, a lamp, a bat's wing of hide
    x, y = -26.6, -23.6
    zz = gz(x, y)
    limb('drewno', (x, y, zz - 0.6), (x - 0.4, y + 0.2, zz + 3.4), 0.36, 0.28, 6)
    limb('drewno2', (x - 0.4, y + 0.2, zz + 3.2), (x + 0.2, y, zz + 6.6), 0.28, 0.16, 6)
    limb('drewno2', (x, y + 0.1, zz + 5.4), (x + 2.0, y - 0.6, zz + 6.3), 0.13, 0.08, 4)
    p = Vector((x + 0.05, y + 0.08, zz + 5.2))
    sheet('plotno', 'plotno', [[p, p + Vector((-1.4, 0.5, 0.9)), p + Vector((-2.9, 1.0, 0.7))],
                               [p - Vector((0, 0, 1.6)), p + Vector((-1.2, 0.45, -0.5)), p + Vector((-2.6, 0.9, -0.9))]])
    with place((x + 1.8, y - 0.55, zz + 4.9)):
        cyl('metal', (0, 0, 0.5), 0.5, 0.45, 4, 0.08)
        box('ogien', (0, 0, 0), (0.5, 0.5, 0.8), (0, 0, 0.78))
        box('metal', (0, 0, -0.48), (0.75, 0.75, 0.16), (0, 0, 0.78))
        limb('metal', (0, 0, 0.9), (0.02, 0, 1.35), 0.05, 0.05, 3)
    LIGHTS.append(((x + 1.8, y - 0.55, zz + 5.0), 300, (1.0, 0.66, 0.34)))


def shield(at, yaw, tilt, s, quarters=3):
    """a round shield leaning back, its painted face quartered, a steel rim and boss"""
    with place(at, rz=yaw, rx=tilt), scaled(s):
        cyl('drewno2', (0, 0, -0.14), 1.45, 0.18, 12)
        for k in range(12):
            a, b = 2 * math.pi * k / 12, 2 * math.pi * (k + 1) / 12
            tri('tarcza' if k // quarters % 2 else 'tarcza2', Vector(XF @ Vector((0, 0, 0.1))), XF @ Vector((1.35 * math.cos(a), 1.35 * math.sin(a), 0.07)), XF @ Vector((1.35 * math.cos(b), 1.35 * math.sin(b), 0.07)))
            if k != 4:
                beam('stal', (1.42 * math.cos(a), 1.42 * math.sin(a), 0.02), (1.42 * math.cos(b), 1.42 * math.sin(b), 0.02), 0.34, 0.2)
        cyl('stal', (0, 0, 0.05), 0.46, 0.34, 8, 0.2)


def trophies():
    """what hunters left at the Elite's place, bright enough to be read from the plaza: a painted shield against the
    western stalagmite and a helm beside it; in the east a planted spear with a torn pennon, a second shield, a pack"""
    global G
    G = 'lupy'
    x, y, r, _ = STUMPS[3]
    sx, sy = x + 1.3, y - r * 1.5
    shield((sx, sy, gz(sx, sy) + 1.75), 0.3, 1.15, 1.35)
    x, y = -14.6, 20.8
    with place((x, y, gz(x, y) + 0.62), rz=0.5, ry=0.35), scaled(1.35):
        cyl('stal', (0, 0, -0.5), 0.72, 0.6, 8, 0.7)
        cyl('stal', (0, 0, 0.1), 0.7, 0.55, 8, 0.25)
        cyl('tarcza', (0, 0, 0.02), 0.76, 0.14, 8)
        box('gardziel', (0, -0.62, -0.22), (0.7, 0.16, 0.22))
    x, y = 22.6, 20.6
    a = Vector((x, y, gz(x, y) - 0.5))
    b = Vector((x + 1.1, y + 0.5, gz(x, y) + 8.4))
    limb('drewno', a, b, 0.17, 0.14, 6)
    u = (b - a).normalized()
    limb('stal', b - u * 0.2, b + u * 0.6, 0.18, 0.4, 4)
    limb('stal', b + u * 0.6, b + u * 2.0, 0.4, 0.0, 4)
    p = b - u * 0.5
    d = Vector((-0.94, -0.34, 0))
    sheet('tarcza', 'tarcza2', [[p, p + d * 1.5 + Vector((0, 0.15, -0.2)), p + d * 3.0 + Vector((0, 0, -0.1)), p + d * 4.3 + Vector((0, 0.2, -0.9))],
                                [p - u * 2.2, p - u * 2.0 + d * 1.4 + Vector((0, 0.15, 0)), p - u * 1.3 + d * 2.6, p - u * 1.2 + d * 3.9 + Vector((0, 0.2, -0.3))]])
    x, y, r, _ = STUMPS[0]
    shield((x - 0.6, y - r * 1.6, gz(x, y - 2) + 1.2), -0.35, 1.0, 1.0, 6)
    x, y = 23.9, 22.2
    with place((x, y, gz(x, y)), rz=0.5):
        hull('skora', [(-0.9, -0.6, -0.1), (0.9, -0.6, -0.1), (0.9, 0.6, -0.1), (-0.9, 0.6, -0.1), (-0.7, -0.5, 1.3), (0.7, -0.5, 1.2), (0.7, 0.5, 1.3), (-0.7, 0.5, 1.4)])
        limb('skora2', (-1.1, 0, 1.55), (1.1, 0, 1.5), 0.36, 0.36, 6)


def deep_light():
    """the roost is dark; a little cold light on its back wall shows its depth"""
    LIGHTS.append(((5.0, 47.0, 7.0), 2600, (0.5, 0.55, 0.95)))
    LIGHTS.append(((5.0, 33.0, 5.0), 260, (0.55, 0.6, 1.0)))


# ---------------------------------------------------------------- render-only context
FIGS = [(-3.0, -27.0, 0.2, 0.2), (45.2, -0.8, 1.5, 13.5), (41.5, 27.0, 1.9, 27.0), (6, 8, 2.6, 0.2), (-36.4, -5.4, 0.6, 6.4)]


def pine(x, y, h, m):
    cyl('c_trunk', (x, y, -1), h * 0.035, h * 0.25, 5)
    for k in range(4):
        cyl(m, (x, y, h * (0.14 + 0.2 * k)), h * (0.2 - 0.04 * k), h * 0.32, 7, 0.0, (0, 0, x + k))


def fly_bat(c, s, rz, flap):
    with place(c, rz=rz):
        hull('c_bat', [(0, -1 * s, 0), (0, 1 * s, 0), (0.4 * s, 0, 0), (-0.4 * s, 0, 0), (0, 0, 0.4 * s), (0, 0, -0.3 * s)])
        for sx in (-1, 1):
            hull('c_bat', [(sx * 0.2 * s, -0.7 * s, 0), (sx * 0.2 * s, 0.6 * s, 0), (sx * 2.0 * s, -0.8 * s, flap * s), (sx * 2.0 * s, 0.5 * s, flap * s), (sx * 1.9 * s, 0, flap * s + 0.1)])
            hull('c_bat', [(sx * 2.0 * s, -0.8 * s, flap * s), (sx * 2.0 * s, 0.5 * s, flap * s), (sx * 1.9 * s, 0, flap * s + 0.1), (sx * 4.0 * s, 0.6 * s, flap * 0.4 * s)])


def context_scene():
    global G
    G = 'ctx'
    rr = random.Random(9)
    poly('c_ground', [(-900, -900, -0.06), (900, -900, -0.06), (900, 900, -0.06), (-900, 900, -0.06)])
    for k in range(26):
        a, d = rr.uniform(0, 6.28), rr.uniform(75, 200)
        cyl('c_ground2', (math.cos(a) * d, math.sin(a) * d, -0.4), rr.uniform(8, 22), 0.36 + 0.0012 * k, 9, rr.uniform(6, 18))
    pts = [(0, -62), (-2, -76), (-8, -92), (-18, -110), (-30, -130)]
    for i in range(len(pts) - 1):
        (x0, y0), (x1, y1) = pts[i], pts[i + 1]
        poly('c_road', [(x0 - 5, y0, 0.0), (x0 + 5, y0, 0.0), (x1 + 5, y1, 0.0), (x1 - 5, y1, 0.0)])
    poly('c_road', [(-400, -128, 0.01), (-400, -142, 0.01), (400, -142, 0.01), (400, -128, 0.01)])
    k = 0
    while k < 150:
        a, d = rr.uniform(0, 6.28), rr.uniform(88, 330)
        x, y = math.cos(a) * d, math.sin(a) * d
        k += 1
        if y < -58 and (abs(x) < 46 or d < 150):
            continue
        pine(x, y, rr.uniform(22, 40), ('c_pine', 'c_pine2', 'c_pine3')[k % 3])
    for k in range(22):
        x = -1500 + k * 145
        cyl('c_far' if k % 2 else 'c_far2', (x, 1150 + rr.uniform(-120, 120), -5), rr.uniform(120, 230), rr.uniform(90, 230), 5, 0.0, (0, 0, rr.uniform(0, 3)))
        cyl('c_far2', (1200 + rr.uniform(-100, 100), x, -5), rr.uniform(120, 230), rr.uniform(90, 200), 5, 0.0, (0, 0, rr.uniform(0, 3)))
    for fx, fy, frz, fz in FIGS:
        with place((fx, fy, fz), rz=frz):
            boxr('c_man', -0.95, -0.05, -0.45, 0.45, 0, 2.0)
            boxr('c_man', 0.05, 0.95, -0.45, 0.45, 0, 2.0)
            boxr('c_man', -0.95, 0.95, -0.48, 0.48, 2.0, 3.9)
            for sx in (-1, 1):
                box('c_man', (sx * 1.35, 0, 2.95), (0.7, 0.8, 1.9))
            box('c_man2', (0, 0, 4.45), (1.0, 1.0, 1.05))
    for x, y, z, s, rz, f in ((-14, 0, 44, 1.0, 0.5, 0.9), (6, 12, 52, 0.9, 1.2, -0.5), (18, -8, 38, 1.0, -0.6, 0.8), (-30, 14, 58, 0.8, 2.0, 0.4), (30, 30, 66, 0.8, 0.2, 0.9),
                              (-4, 24, 34, 1.0, 0.9, 0.7), (-46, -4, 60, 0.8, 1.5, -0.4), (8, -20, 47, 0.9, 2.6, 0.8)):
        fly_bat((x, y, z), s, rz, f)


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
    name = ('klify_' if g != 'ctx' else 'ctx_') + g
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
    sc.render.threads = 2
    sc.render.resolution_x, sc.render.resolution_y = 1280, 800
    sc.render.resolution_percentage = int(arg('--res', '100'))
    sc.view_settings.view_transform = 'AgX'
    sc.view_settings.look = 'AgX - Medium High Contrast'
    sc.view_settings.exposure = float(arg('--exposure', '0.95'))
    setup_world()
    sun = bpy.data.objects.new('sun', bpy.data.lights.new('sun', 'SUN'))
    sun.data.energy = 2.5
    sun.data.color = (1.0, 0.74, 0.58)
    sun.data.angle = 0.05
    sun.rotation_euler = Euler((math.radians(58), 0, math.radians(-42)), 'XYZ')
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
        ((-72.0, -122.0, 36.0), (2.0, -4.0, 27.0), 25, 'PERSP'),      # (1) 3/4 from the south-west
        ((-6.0, -150.0, 118.0), (3.0, -4.0, 12.0), 27, 'PERSP'),      # (2) from above: the bowl, the ledge
        ((9.0, -22.0, 10.0), (3.0, 40.0, 13.0), 20, 'PERSP'),         # (3) from the plaza: the great roost
        ((-7.0, -90.0, 5.4), (0.0, -10.0, 23.0), 19, 'PERSP'),        # (4) player's eye on the way in, under the arch
        ((-12.0, -17.0, 9.0), (-38.0, 4.0, 10.0), 22, 'PERSP'),       # (5) the witch's perch
        ((5.0, 24.0, 6.0), (5.0, 46.0, 11.0), 17, 'PERSP'),           # (6) in the roost's mouth
        ((47.0, 27.0, 32.5), (-20.0, -4.0, 14.0), 17, 'PERSP'),       # (7) from the lookout
        ((-22.0, -8.0, 10.0), (40.0, 6.0, 16.0), 19, 'PERSP'),        # (8) the switchback
        ((0.0, 0.0, 320.0), (0.0, 0.0001, 0.0), 0, 'ORTHO'),          # (9) top-down (check only)
        ((95.0, 120.0, 50.0), (0.0, 0.0, 20.0), 25, 'PERSP'),         # (a) the back (check only)
        ((-22.0, -10.5, 14.5), (-38.5, 3.0, 8.5), 22, 'PERSP'),       # (b) the perch, close
        ((4.0, -8.0, 9.0), (3.0, 34.0, 8.0), 21, 'PERSP'),            # (c) the Elite's place
        ((70.0, -125.0, 9.0), (0.0, -20.0, 20.0), 26, 'PERSP'),       # (d) from the road, south-east
        ((5.0, 24.0, 12.0), (-28.0, -18.0, 5.0), 24, 'PERSP'),        # (e) from the Elite's place to the steps
        ((-6.0, 2.0, 9.0), (-26.0, 24.0, 5.0), 22, 'PERSP'),          # (f) the north-west corner
    ]
    only = [int(c, 16) for c in arg('--shots', '123456')]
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
        sc.render.filepath = os.path.join(OUT, '%s_%d.png' % (VER, i))
        bpy.ops.render.render(write_still=True)
        print('RENDER', sc.render.filepath)


def check():
    """the walks with their headroom, the circles and the way in free of everything but the flat floor"""
    allp, polys = [], []
    for g, ms in BM.items():
        if g == 'niecka':
            continue
        for b in ms.values():
            b.verts.index_update()
            k = len(allp)
            allp += [v.co.copy() for v in b.verts]
            polys += [[k + v.index for v in f.verts] for f in b.faces]
    bv = BVHTree.FromPolygons(allp, polys)
    walk = [Vector(a).lerp(Vector(b), i / 8) for a, b in LEGS for i in range(9)]
    walk += [Vector(p) for p in ((41, 24, 9), (49, -26, 18), (48, 28, 27), (40, 26, 27), (-37, 4, PERCH_Z), (-36, -6, PERCH_Z))]
    for p in walk:
        up = bv.ray_cast(p + Vector((0, 0, 1)), Vector((0, 0, 1)), 60)
        dn = bv.ray_cast(p + Vector((0, 0, 1)), Vector((0, 0, -1)), 60)
        if (up[0] is not None and up[3] < 7) or dn[0] is None or abs(dn[0].z - p.z) > 0.4:
            print('  WALK?', [round(c, 1) for c in p], 'ground', dn[0] and round(dn[0].z, 2), 'room', up[3] and round(up[3], 1))
    for x, y, r in CIRCLES:
        bad = set()
        for i in range(-30, 31):
            for j in range(-30, 31):
                if math.hypot(i, j) < r - 0.2:
                    h = bv.ray_cast(Vector((x + i, y + j, 13)), Vector((0, 0, -1)), 14)
                    if h[0] is not None and h[0].z > gz(x + i, y + j) + 0.4:
                        bad.add((round(x + i), round(y + j)))
        print('CIRCLE', (x, y, r), 'obstacles', len(bad), sorted(bad)[:6])
    low = 99
    for i in range(-13, 14):
        for j in range(-70, -24):
            h = bv.ray_cast(Vector((i, j, -0.5)), Vector((0, 0, 1)), 60)
            low = min(low, h[0].z) if h[0] is not None else low
    print('GATE x -13..13: lowest overhead', round(low, 1))


def main():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    layout()
    field, lo = cliffs()
    floor(field, lo)
    ledge()
    dripstone()
    bats()
    guano()
    trees()
    small_things()
    witch()
    trophies()
    deep_light()
    check()
    sc = bpy.context.scene
    model = bpy.data.collections.new('klify_nietoperzy')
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
