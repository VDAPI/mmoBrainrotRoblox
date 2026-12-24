"""Wiatrak na wzgórzu (swiat.wiatrak) v02: the miller's yard on a rise in Szepczące Łąki, seen from the city walls.

A smock mill (the octagonal stone base, a gallery, weatherboards, the shingled boat-shaped cap, six lattice sails) in the
middle of its yard: the grain store on staddle stones under thatch, a loaded cart, flour on its pallet, millstones being
dressed, sheaves, a heap of grain, hens, an apple tree, a fence of rails and willow, and a path of eight log steps from the
yard's gate down the bank to the meadow, two lantern posts and a waystone at its foot. (v01 of this file: git, 2026-12-17.)

Units: 1 Blender unit = 1 stud. Origin = the mill's middle at the base height of v01 (the yard is at 5). Z up here, the GLB is
Y up. The road side (door, sails, path) faces Blender -Y. The meadow's own ground round the place is in NAT: the bank
runs into it. Static part: one mesh per material, wiatrak_<material>. The sails are wiatrak_skrzydla_<material>, each with
its origin ON THE HUB (0, -7.6, 30.1), as in v01: the game spins them about the axle.

    /tmp/bpyenv/bin/python build.py [--ver v02] [--no-render] [--samples 24] [--shots 1234] [--res 100] [--out DIR]
"""
import math
import os
import random
import sys

import bpy  # noqa: E402  (first: it provides bmesh and mathutils)
import bmesh
from mathutils import Euler, Matrix, Vector

argv = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else sys.argv[1:]


def arg(name, default=None):
    return argv[argv.index(name) + 1] if name in argv else default


HERE = os.path.dirname(os.path.abspath(__file__))
VER = arg('--ver', 'v02')
SAMPLES = int(arg('--samples', '24'))
RENDER = '--no-render' not in argv

# style C (cool dusk) palette: city stone/timber, meadow grass, warm lanterns
PAL = {
    'k_mid': '#8E8C88', 'k_light': '#A7A49D', 'k_dark': '#5E5C58', 'k_cieply': '#A3947E', 'fuga': '#6E6A64',
    'drewno': '#4A3628', 'deski': '#6E5238', 'deski2': '#7F6246', 'deski3': '#94764F', 'belki2': '#5E4630',
    'jasne': '#D8CFBC', 'jasne2': '#C6BBA5', 'jasne3': '#E2D8C2',
    'dach': '#8A4632', 'dach2': '#743A2B', 'dach3': '#9C5A3E', 'podbitka': '#4A3324', 'metal': '#2A2A30', 'zloto': '#C9A04A',
    'drzwi': '#5C3B28', 'drzwi2': '#6A4730', 'okiennica': '#3F6468', 'okiennica2': '#2F4C52',
    'strzecha': '#B0935A', 'strzecha2': '#9A7E4A', 'siano': '#C2A35C', 'siano2': '#A98A4C', 'zboze': '#DDB24E',
    'plotno': '#E3D8BE', 'plotno2': '#A8553C', 'plotno3': '#C9BC9E', 'worek': '#C2A878', 'worek2': '#AE9468', 'sznur': '#8C7448',
    'trawa': '#557A45', 'trawa2': '#4A6E3D', 'trawa3': '#668A4C', 'sciezka': '#7A684F',
    'rzysko': '#96834A', 'kwiat': '#E8D27A', 'kwiat_c': '#C8584A', 'kora': '#5A4636', 'lisc': '#4F7A3E', 'lisc2': '#618C48', 'jablko': '#B8402E',
    'kura': '#E6DCC8', 'kura2': '#8E5A36', 'grzebien': '#B8402E', 'ogien': '#FFB35C',
}
EMIT = {'ogien': 1.8}
ROUGH = {'metal': 0.45, 'zloto': 0.4, 'plotno': 0.95, 'worek': 0.95}
CTX = {'c_grass': '#557A45', 'c_grass2': '#4C7040', 'c_ground': '#5F5242', 'c_road': '#7E7B76',
       'c_oak': '#3B5E34', 'c_oak2': '#45693A', 'c_birch': '#5E8040', 'c_trunk': '#3A2D22', 'c_bark': '#D9D4C8',
       'c_far': '#3A4660', 'c_far2': '#465373', 'c_snow': '#DCE5F0', 'c_field': '#8C8550', 'c_field2': '#6F7A42',
       'c_man': '#3C4560', 'c_red': '#C22A22', 'c_wall': '#7E7C78', 'c_okno': '#FFB35C'}

R = random.Random(20261217)


def lin(h):
    h = h.lstrip('#')
    out = []
    for i in (0, 2, 4):
        c = int(h[i:i + 2], 16) / 255
        out.append(c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4)
    return out


# ---------------------------------------------------------------- geometry store: one bmesh per material
BM = {}
STATIC = BM
SAILS = {}


def bm(m):
    if m not in BM:
        BM[m] = bmesh.new()
    return BM[m]


def merge(src, m):
    b = bm(m)
    mp = {v: b.verts.new(v.co) for v in src.verts}
    for f in src.faces:
        try:
            b.faces.new([mp[v] for v in f.verts])
        except ValueError:
            pass
    src.free()


CUBE_F = [(0, 3, 2, 1), (4, 5, 6, 7), (0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7)]


def mtx(c, rot=(0, 0, 0)):
    return Matrix.Translation(Vector(c)) @ Euler(rot, 'XYZ').to_matrix().to_4x4()


def boxM(m, M, c, s):
    hx, hy, hz = s[0] / 2, s[1] / 2, s[2] / 2
    v = [(-hx, -hy, -hz), (hx, -hy, -hz), (hx, hy, -hz), (-hx, hy, -hz),
         (-hx, -hy, hz), (hx, -hy, hz), (hx, hy, hz), (-hx, hy, hz)]
    b = bm(m)
    vs = [b.verts.new(M @ (Vector(c) + Vector(p))) for p in v]
    for f in CUBE_F:
        b.faces.new([vs[i] for i in f])


def box(m, c, s, rot=(0, 0, 0)):
    boxM(m, mtx(c, rot), (0, 0, 0), s)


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
    """A square timber from point a to point b, t thick (w wide)."""
    a, b_ = Vector(a), Vector(b_)
    d = b_ - a
    L = d.length
    w = w or t
    q = d.to_track_quat('Z', 'Y')
    M = Matrix.Translation((a + b_) / 2) @ q.to_matrix().to_4x4() @ Matrix.Rotation(roll, 4, 'Z')
    hx, hy = w / 2, t / 2
    pts = [(sx * hx, sy * hy, sz * L / 2) for sx in (-1, 1) for sy in (-1, 1) for sz in (-1, 1)]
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


def prism(m, pts2, depth, M):
    """A flat shape from a 2D outline in the local XZ plane, depth along local Y (centred)."""
    b = bmesh.new()
    vs = [b.verts.new((x, -depth / 2, z)) for x, z in pts2]
    f = b.faces.new(vs)
    r = bmesh.ops.extrude_face_region(b, geom=[f])
    nv = [g for g in r['geom'] if isinstance(g, bmesh.types.BMVert)]
    bmesh.ops.translate(b, verts=nv, vec=(0, depth, 0))
    bmesh.ops.recalc_face_normals(b, faces=b.faces)
    bmesh.ops.transform(b, matrix=M, verts=b.verts)
    merge(b, m)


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


# ---------------------------------------------------------------- layout (v02)
KT = 5.0                 # the yard's height
B0, B1 = KT - 0.8, KT + 7.4   # stone base bottom / top
BR = 6.0                 # stone base circumradius (octagon)
S0, S1 = B1, KT + 22.9   # smock bottom / top
SR0, SR1 = 5.3, 3.95     # smock circumradius bottom / top
HUB_Y, HUB_Z = -7.6, KT + 25.1
SAIL_R = 15.2            # sail tip radius from the hub
C8 = math.cos(math.pi / 8)
LIGHTS = []
SOLIDS = []              # what a player walks round (tools/kit/world_models.py): ('cyl', (x, y), r, z), ('box' | 'ramp', x, y, z, yaw)


def solid_box(f, x, y, z, kind='box'):
    """a box of the frame f = (x, y, turn in radians); a ramp climbs along its y from z[0] to z[1]"""
    c, s_ = math.cos(f[2]), math.sin(f[2])
    lx, ly = (x[0] + x[1]) / 2, (y[0] + y[1]) / 2
    cx, cy = f[0] + lx * c - ly * s_, f[1] + lx * s_ + ly * c
    hx, hy = (x[1] - x[0]) / 2, (y[1] - y[0]) / 2
    SOLIDS.append((kind, (cx - hx, cx + hx), (cy - hy, cy + hy), z, math.degrees(f[2])))


def solid_cyl(x, y, r_, z0, z1):
    SOLIDS.append(('cyl', (round(x, 2), round(y, 2)), r_, (round(z0, 2), round(z1, 2))))



# the Meadows' own ground round the place (Logic/MapTerrain, 8 studs apart, less the model's base 5.71): x -64 .. 64,
# y 64 .. -104 (the art's; world x = -468 + x, z = -96 - y)
NAT_X0, NAT_Y0, NAT_S = -64, 60, 8
NAT = [
    [5.7, 5.7, 5.6, 5.4, 5.2, 6.1, 6.1, 6.0, 6.3, 7.3, 8.2, 8.9, 9.4, 9.6, 8.7, 8.3, 8.6],
    [6.3, 6.1, 5.6, 5.5, 5.4, 6.0, 6.3, 6.2, 6.5, 6.9, 7.7, 8.7, 9.3, 9.5, 9.4, 9.3, 9.6],
    [6.5, 5.7, 5.4, 5.5, 5.4, 5.4, 6.0, 6.4, 6.7, 7.1, 7.9, 8.2, 8.2, 8.8, 10.1, 9.8, 10.2],
    [6.3, 5.6, 5.4, 5.3, 5.4, 5.6, 5.9, 6.4, 6.8, 7.5, 8.2, 7.7, 7.7, 8.8, 9.9, 10.1, 10.3],
    [6.0, 5.7, 5.8, 5.8, 5.4, 5.8, 6.0, 6.1, 6.3, 7.0, 7.6, 8.0, 8.8, 9.5, 10.2, 10.3, 10.8],
    [6.4, 6.2, 6.3, 5.9, 6.1, 6.5, 6.2, 5.9, 6.3, 7.1, 7.5, 8.3, 9.4, 10.1, 10.8, 10.9, 11.1],
    [7.1, 7.0, 6.8, 6.6, 6.4, 6.8, 6.4, 6.1, 6.5, 7.4, 7.9, 8.2, 9.3, 10.2, 10.7, 10.7, 10.8],
    [7.8, 7.8, 7.5, 7.1, 7.0, 6.7, 6.7, 6.7, 7.1, 7.6, 8.0, 8.5, 9.5, 10.0, 10.4, 10.3, 11.2],
    [8.1, 8.2, 8.1, 7.8, 7.4, 6.9, 6.9, 7.2, 7.5, 7.8, 8.0, 9.0, 10.0, 9.8, 9.6, 10.2, 11.6],
    [8.7, 8.3, 8.2, 8.4, 7.8, 7.3, 7.1, 7.1, 7.3, 7.6, 8.1, 9.0, 9.8, 9.7, 9.2, 10.4, 12.3],
    [9.0, 8.2, 8.1, 8.2, 7.7, 7.6, 7.2, 6.7, 6.7, 7.0, 7.6, 8.3, 9.0, 9.8, 10.4, 11.7, 13.3],
    [9.1, 8.5, 8.3, 7.6, 7.4, 7.5, 7.2, 6.5, 6.5, 6.5, 7.0, 7.7, 8.4, 9.7, 11.5, 12.9, 13.8],
    [9.4, 8.8, 8.1, 7.5, 7.4, 7.5, 7.2, 6.6, 6.4, 6.4, 7.1, 8.1, 8.9, 9.7, 11.5, 12.9, 14.3],
    [9.3, 8.7, 7.8, 7.7, 7.8, 7.9, 7.5, 7.0, 6.9, 7.5, 8.5, 9.0, 9.4, 10.0, 11.1, 12.4, 14.0],
    [9.0, 8.7, 8.5, 8.1, 7.9, 8.1, 7.6, 7.1, 7.1, 7.8, 9.1, 9.9, 10.3, 10.9, 12.2, 13.1, 14.1],
    [9.1, 8.9, 8.6, 8.3, 8.2, 7.8, 7.2, 7.4, 7.4, 7.9, 9.4, 11.4, 12.7, 13.4, 13.7, 14.7, 15.1],
    [9.3, 9.4, 9.1, 8.8, 8.4, 7.8, 7.1, 7.3, 7.7, 8.5, 10.2, 12.6, 14.5, 15.2, 15.0, 15.9, 16.0],
    [9.4, 9.6, 9.6, 9.2, 8.6, 7.6, 7.2, 7.1, 7.8, 9.5, 11.4, 13.3, 15.1, 15.8, 15.9, 16.2, 16.3],
    [9.6, 9.7, 9.6, 9.4, 8.9, 8.0, 7.7, 7.6, 8.3, 10.1, 12.1, 13.8, 15.4, 16.0, 15.8, 15.5, 15.2],
    [9.3, 9.4, 9.4, 9.3, 9.3, 9.0, 8.7, 8.7, 9.0, 10.3, 12.2, 14.5, 16.2, 16.3, 15.0, 14.4, 14.3],
    [9.3, 9.4, 9.4, 9.2, 9.1, 9.1, 9.2, 9.5, 10.2, 11.0, 11.9, 12.9, 14.1, 14.9, 14.7, 14.4, 14.7],
]
BASE = 5.71


def natural(x, y):
    u = min(max((x - NAT_X0) / NAT_S, 0), len(NAT[0]) - 1.001)
    v = min(max((NAT_Y0 - y) / NAT_S, 0), len(NAT) - 1.001)
    i, j = int(u), int(v)
    u, v = u - i, v - j
    a = NAT[j][i] * (1 - u) + NAT[j][i + 1] * u
    b = NAT[j + 1][i] * (1 - u) + NAT[j + 1][i + 1] * u
    return a * (1 - v) + b * v - BASE


YARD = [(0, 2, 15.5), (-6, -7, 13.5), (15, -9, 14.5), (4, -9, 15)]   # the level yard: these circles together


def yard_d(x, y):
    """studs outside the yard's edge (negative inside)"""
    ds = [math.hypot(x - a, y - b) - r for a, b, r in YARD]
    k = 3.0                                  # (a soft union: no notches between the circles)
    m = min(ds)
    return m - k * math.log(sum(math.exp(-(d - m) / k) for d in ds)) + 0.35 * math.sin(math.atan2(y + 4, x - 3) * 9)


def smooth(t):
    t = min(max(t, 0.0), 1.0)
    return t * t * (3 - 2 * t)


def spline(pts, step=0.5):
    out = []
    P = [Vector(p) for p in pts]
    P = [P[0] * 2 - P[1]] + P + [P[-1] * 2 - P[-2]]
    for i in range(1, len(P) - 2):
        n = max(2, int((P[i + 1] - P[i]).length / step))
        for k in range(n):
            t = k / n
            a, b, c, d = P[i - 1], P[i], P[i + 1], P[i + 2]
            out.append(0.5 * ((2 * b) + (c - a) * t + (2 * a - 5 * b + 4 * c - d) * t * t + (3 * b - a - 3 * c + d) * t ** 3))
    out.append(P[-2])
    return out


# the path: from the mill's door through the yard's gate, down the bank in steps and on over the meadow to the road
PATH = spline([(0, -6.0), (0.4, -12), (1.6, -19), (1.2, -26), (-2.2, -33), (-5.6, -40), (-6.2, -47), (-4.6, -54)])
PATH_L = [0.0]
for _a, _b in zip(PATH, PATH[1:]):
    PATH_L.append(PATH_L[-1] + (_b - _a).length)
PW = 2.5                 # half the path's width
S_TOP = next(l for p, l in zip(PATH, PATH_L) if p.y < -21.2)   # the first step's edge
N_STEPS, TREAD = 8, 2.55
S_END = S_TOP + N_STEPS * TREAD
Z_END = natural(*PATH[min(range(len(PATH)), key=lambda i: abs(PATH_L[i] - S_END))]) + 0.15
RISE = (KT - Z_END) / N_STEPS


def path_at(l):
    for i in range(len(PATH) - 1):
        if PATH_L[i + 1] >= l:
            t = (l - PATH_L[i]) / max(1e-6, PATH_L[i + 1] - PATH_L[i])
            d = (PATH[i + 1] - PATH[i]).normalized()
            return PATH[i].lerp(PATH[i + 1], t), d
    return PATH[-1], (PATH[-1] - PATH[-2]).normalized()


def path_near(x, y):
    """(distance to the path's middle, how far along it)"""
    best = (1e9, 0.0)
    p = Vector((x, y))
    for i in range(len(PATH) - 1):
        a, b = PATH[i], PATH[i + 1]
        t = max(0.0, min(1.0, (p - a).dot(b - a) / (b - a).length_squared))
        d = (p - a.lerp(b, t)).length
        if d < best[0]:
            best = (d, PATH_L[i] + (PATH_L[i + 1] - PATH_L[i]) * t)
    return best


def path_z(l):
    """the ramp the steps lie on (their middles)"""
    if l < S_TOP:
        return KT
    if l < S_END:
        return KT + (Z_END - KT) * (l - S_TOP) / (S_END - S_TOP)
    p, _ = path_at(l)
    return natural(p.x, p.y) + 0.15


BANK = 13.0              # the yard's bank: from its edge down to the meadow


def ground(x, y):
    d = yard_d(x, y)
    n = natural(x, y)
    z = KT if d < 0 else KT + (n - KT) * smooth(d / BANK)
    pd, pl = path_near(x, y)
    if pl > S_TOP - 1 and pd < PW + 3.6:
        t = smooth((pd - PW - 0.3) / 3.3)
        z = path_z(pl) * (1 - t) + z * t
    return z


def oct_pts(r, z, rot=0.0):
    return [(r * math.cos(rot + (i + 0.5) * math.pi / 4), r * math.sin(rot + (i + 0.5) * math.pi / 4), z) for i in range(8)]


def face_frame(a, apothem, z, tilt=0.0):
    """Matrix on an octagon face (face normal at angle a), local x outward, y along the face, z up."""
    c = (apothem * math.cos(a), apothem * math.sin(a), z)
    return mtx(c, (0, 0, a)) @ Euler((0, -tilt, 0), 'XYZ').to_matrix().to_4x4()


FRONT = -math.pi / 2     # face toward the road (-Y)


def shell(m, vs, fs, up=None):
    """The faces `fs` over the points `vs`, turned outward; an open one so that its first face looks along `up`."""
    b = bmesh.new()
    v = [b.verts.new(Vector(p)) for p in vs]
    for f in fs:
        b.faces.new([v[i] for i in f])
    bmesh.ops.recalc_face_normals(b, faces=b.faces)
    b.faces.ensure_lookup_table()
    b.normal_update()
    if up is not None and b.faces[0].normal.dot(Vector(up)) < 0:
        bmesh.ops.reverse_faces(b, faces=b.faces)
    merge(b, m)


def quadstrip(m, rows, both=True):
    """A sheet over the grid of points `rows`, seen from both its sides."""
    b = bmesh.new()
    A = [[b.verts.new(Vector(p)) for p in r] for r in rows]
    for j in range(len(A) - 1):
        for i in range(len(A[0]) - 1):
            q = (A[j][i], A[j][i + 1], A[j + 1][i + 1], A[j + 1][i])
            b.faces.new(q)
            if both:
                o = (q[1].co - q[0].co).cross(q[2].co - q[0].co).normalized() * -0.015
                b.faces.new([b.verts.new(v.co + o) for v in reversed(q)])
    merge(b, m)


def wheel(m, c, r, M3, spokes=8, t=0.3, w=0.32, hub='metal'):
    """A spoked wheel in the local XZ plane of the turn M3 (its axle along local Y)."""
    M = Matrix.Translation(Vector(c)) @ M3.to_4x4()
    n = 12
    for k in range(n):
        a0, a1 = 2 * math.pi * k / n, 2 * math.pi * (k + 1) / n
        pts = []
        for a in (a0, a1):
            for rr_ in (r, r - t):
                for y in (-w / 2, w / 2):
                    pts.append((rr_ * math.cos(a), y, rr_ * math.sin(a)))
        hull(m, pts, M)
    for k in range(spokes):
        a = 2 * math.pi * (k + 0.5) / spokes
        beam(m, M @ Vector((0.1 * math.cos(a), 0, 0.1 * math.sin(a))), M @ Vector(((r - t * 0.6) * math.cos(a), 0, (r - t * 0.6) * math.sin(a))), 0.17)
    hull(hub, [M @ Vector((0.34 * math.cos(a), y, 0.34 * math.sin(a))) for a in [math.pi * k / 4 for k in range(8)] for y in (-w * 0.8, w * 0.8)])


# ---------------------------------------------------------------- ground: the yard, its bank, the path
def worn(x, y):
    """how far inside the trodden soil of the yard (positive inside): the path, the turning place before the granary"""
    pd, pl = path_near(x, y)
    w = 0.45 * math.sin(x * 0.9) + 0.4 * math.sin(y * 0.8 + 1.3)
    return max(PW + 0.25 - pd, 7.6 - math.hypot((x - 8.5) * 0.8, y + 12.0) + w if yard_d(x, y) < -1 else -9,
               3.4 - math.hypot(x + 7.0, y + 11.5) + w * 0.6, 3.2 - math.hypot(x - 1, y + 9) + w * 0.4)


FIELDS = [(-26, -8.5, -30, -15), (10, 30, -33.5, -24)]   # (x0, x1, y0, y1): the two strips of wheat on the bank


def field(x, y):
    """studs inside a strip of wheat (positive), its corners round, kept off the fence, the path and the bank's foot"""
    best = -99.0
    for x0, x1, y0, y1 in FIELDS:
        hx, hy = (x1 - x0) / 2 - 3, (y1 - y0) / 2 - 3
        dx, dy = max(abs(x - (x0 + x1) / 2) - hx, 0), max(abs(y - (y0 + y1) / 2) - hy, 0)
        best = max(best, 3 - math.hypot(dx, dy))
    yd = yard_d(x, y)
    return min(best, yd - 0.8, BANK - 4.0 - yd, path_near(x, y)[0] - PW - 1.8)


def land():
    """The grass over the yard and its bank down to the meadow, the trodden soil in it; its rim goes under the meadow."""
    step = 2.3
    b = bmesh.new()
    rr = random.Random(3)
    x0, x1, y0, y1 = -36, 46, -58, 34
    nx, ny = int((x1 - x0) / step) + 1, int((y1 - y0) / step) + 1

    def out(x, y):
        """past the sheet's rim (positive): the bank's foot, but the path's bed goes on to its end"""
        pd, pl = path_near(x, y)
        return min(yard_d(x, y) - BANK - 0.8, max(pd - PW - 4.9, pl - PATH_L[-1] + 0.4))
    pts = {}
    for j in range(ny):
        for i in range(nx):
            x, y = x0 + i * step + (step / 2 if j % 2 else 0), y0 + j * step
            # a corner near the soil's edge moves onto it (a clean edge)
            zone = worn if abs(worn(x, y)) < abs(field(x, y)) else field
            w = zone(x, y)
            if abs(w) < step * 0.55:
                e = 0.05
                g = Vector((zone(x + e, y) - zone(x - e, y), zone(x, y + e) - zone(x, y - e))) / (2 * e)
                if g.length > 0.2:
                    v = g * (-w / g.length_squared)
                    if v.length < step * 0.6:
                        x, y = x + v.x, y + v.y
            elif out(x, y) < -2.5 and yard_d(x, y) > 0.5:
                x, y = x + rr.uniform(-0.3, 0.3), y + rr.uniform(-0.3, 0.3)
            pts[i, j] = (x, y, out(x, y))
    vs = {}

    def V(k):
        if k not in vs:
            x, y, o = pts[k]
            z = ground(x, y)
            if yard_d(x, y) > 1 and path_near(x, y)[0] > PW + 1.0:
                z += 0.16 * math.sin(x * 1.7) * math.sin(y * 1.3)
            z -= 1.3 * smooth((o + 3.2) / 3.2)          # its rim dips under the meadow in an even line
            vs[k] = b.verts.new((x, y, z))
        return vs[k]
    tris_ = []
    for j in range(ny - 1):
        for i in range(nx - 1):
            a, c, d, e = (i, j), (i + 1, j), (i, j + 1), (i + 1, j + 1)
            tris_ += [(a, c, e), (a, e, d)] if j % 2 else [(a, c, d), (c, e, d)]
    zones = {}
    for t in tris_:
        if any(pts[k][2] > 0 for k in t):
            continue
        cx, cy = sum(pts[k][0] for k in t) / 3, sum(pts[k][1] for k in t) / 3
        if math.hypot(cx, cy) < 4.4:
            continue                                   # under the mill
        if worn(cx, cy) > 0:
            m = 'sciezka'
        elif field(cx, cy) > 0:
            m = 'rzysko'
        else:
            m = 'trawa2' if math.sin(cx * 0.23 + 1) * math.sin(cy * 0.19) + 0.35 * math.sin(cx * 0.61 + cy * 0.4) > 0.42 else 'trawa'
        zones.setdefault(m, []).append([V(k).co.copy() for k in t])
    b.free()
    for m, ts in zones.items():
        q = bm(m)
        for t in ts:
            f = q.faces.new([q.verts.new(p) for p in t])
            f.normal_update()
            if f.normal.z < 0:
                f.normal_flip()


def steps():
    """The way up the bank: every step a log across the path with two pegs, its tread of packed soil and flat stones."""
    rr = random.Random(17)
    for k in range(N_STEPS + 1):
        l = S_TOP + k * TREAD
        p, d = path_at(l)
        n = Vector((-d.y, d.x))
        z = KT - k * RISE                             # the tread above this log
        for a, b_ in ((-1, 1),):
            w = PW + rr.uniform(0.1, 0.35)
            q0, q1 = p + n * (a * w), p + n * (b_ * w)
            cylbeam('belki2' if k % 2 else 'deski', (q0.x, q0.y, z - 0.12), (q1.x, q1.y, z - 0.12 + rr.uniform(-0.05, 0.05)), 0.36, 7)
        for s in (-1, 1):
            q = p + n * (s * (PW - 0.25)) + d * 0.42
            beam('drewno', (q.x, q.y, z - 1.3), (q.x, q.y, z + 0.16), 0.24)
        if k == N_STEPS:
            break
        # the tread: soil from this log to the next one
        l1 = l + TREAD
        rows = []
        for u in (0.0, 0.34, 0.67, 1.0):
            pp, dd = path_at(l + (l1 - l) * u)
            nn = Vector((-dd.y, dd.x))
            zz = z - RISE + 0.02
            rows.append([(pp.x + nn.x * w * (PW + 0.1), pp.y + nn.y * w * (PW + 0.1), zz - (0.5 if abs(w) > 0.99 else 0) * 0)
                         for w in (-1.0, -0.33, 0.33, 1.0)])
        quadstrip_up('sciezka', rows)
        # its sides down into the bank
        for s in (0, 3):
            quadstrip('sciezka', [[r[s] for r in rows], [(r[s][0], r[s][1], r[s][2] - 1.2) for r in rows]])
        for j in range(2):
            pp, dd = path_at(l + TREAD * rr.uniform(0.35, 0.72))
            nn = Vector((-dd.y, dd.x))
            o = (j - 0.5) * 2.3 + rr.uniform(-0.3, 0.3)
            slabstone((pp.x + nn.x * o, pp.y + nn.y * o, z - RISE + 0.02), rr.uniform(0.62, 0.85), rr)
    # stones along both sides, some with a tuft of grass behind
    for k in range(20):
        l = S_TOP - 1 + (S_END - S_TOP + 9) * (k // 2) / 10 + rr.uniform(-0.4, 0.4)
        s = -1 if k % 2 else 1
        pp, dd = path_at(l)
        nn = Vector((-dd.y, dd.x))
        o = s * (PW + rr.uniform(0.65, 1.1))
        x, y = pp.x + nn.x * o, pp.y + nn.y * o
        r = rr.uniform(0.45, 0.85)
        rock(rr.choice(('k_mid', 'k_dark', 'k_light')), (x, y, ground(x, y) + 0.05), (r * 1.2, r, r * 0.8), 600 + k, 9, 0.35)
        if k % 3 == 0:
            tuft(x + nn.x * s * 0.8, y + nn.y * s * 0.8, rr)


def quadstrip_up(m, rows):
    q = bm(m)
    for j in range(len(rows) - 1):
        for i in range(len(rows[0]) - 1):
            f = q.faces.new([q.verts.new(p) for p in (rows[j][i], rows[j][i + 1], rows[j + 1][i + 1], rows[j + 1][i])])
            f.normal_update()
            if f.normal.z < 0:
                f.normal_flip()


def cylbeam(m, a, b_, r, n=6, r2=None):
    a, b_ = Vector(a), Vector(b_)
    d = b_ - a
    r2 = r if r2 is None else r2
    M = Matrix.Translation(a) @ d.to_track_quat('Z', 'Y').to_matrix().to_4x4()
    pts = []
    for i in range(n):
        an = 2 * math.pi * (i + 0.5) / n
        pts += [(r * math.cos(an), r * math.sin(an), 0), (r2 * math.cos(an), r2 * math.sin(an), d.length)]
    hull(m, pts, M)


def slabstone(c, r, rr, m=None, up=0.12):
    """A flat stone bedded in the ground: its top `up` over it, its foot well under."""
    n = rr.randrange(5, 8)
    a0 = rr.uniform(0, 6.28)
    pts = []
    for i in range(n):
        a = a0 + 2 * math.pi * (i + rr.uniform(-0.18, 0.18)) / n
        q = r * rr.uniform(0.82, 1.1)
        pts += [(c[0] + q * math.cos(a), c[1] + q * math.sin(a), c[2] + up), (c[0] + q * 1.12 * math.cos(a), c[1] + q * 1.12 * math.sin(a), c[2] - 0.35)]
    hull(m or rr.choice(('k_mid', 'k_light', 'k_mid')), pts)


def tuft(x, y, rr, m='trawa3', h=1.15, n=4, z=None):
    z = ground(x, y) if z is None else z
    for k in range(n):
        a = rr.uniform(0, 6.28)
        bx, by = x + 0.22 * math.cos(a), y + 0.22 * math.sin(a)
        t = Vector((x + rr.uniform(0.35, 0.75) * math.cos(a), y + rr.uniform(0.35, 0.75) * math.sin(a), z + h * rr.uniform(0.7, 1.15)))
        s = Vector((-math.sin(a), math.cos(a), 0)) * 0.13
        p0, p1 = Vector((bx, by, z - 0.2)) - s, Vector((bx, by, z - 0.2)) + s
        o = Vector((math.cos(a), math.sin(a), 0)) * 0.1
        shell(m, (p0, p1, p0.lerp(p1, 0.5) + o, t), ((1, 2, 3), (0, 1, 3), (2, 0, 3)), o)


def yard_edge(a, inset):
    """the point of the yard's edge, `inset` inside it, on the ray from its middle (4, -4) at the angle a"""
    r = 6.0
    while yard_d(4 + r * math.cos(a), -4 + r * math.sin(a)) < -inset and r < 60:
        r += 0.1
    return 4 + r * math.cos(a), -4 + r * math.sin(a)


def fence():
    """A post-and-rail fence round the yard with panels of woven willow, open at the path; every rail ends in its posts."""
    rr = random.Random(5)
    ring = [yard_edge(math.radians(a), 1.1) for a in range(0, 360, 1)]
    cum = [0.0]
    for p, q in zip(ring, ring[1:] + ring[:1]):
        cum.append(cum[-1] + math.dist(p, q))
    # the gate: where the path leaves the yard
    g = min(range(360), key=lambda i: path_near(*ring[i])[0])
    left = next(i for i in range(g, g + 60) if path_near(*ring[i % 360])[0] > PW + 0.75) % 360      # clockwise and counter-
    right = next(i for i in range(g, g - 60, -1) if path_near(*ring[i % 360])[0] > PW + 0.75) % 360
    total = cum[-1]
    l0, l1 = cum[left], cum[right] + (total if cum[right] < cum[left] else 0)
    n = round((l1 - l0) / 3.7)
    posts = []
    for k in range(n + 1):
        l = (l0 + (l1 - l0) * k / n) % total
        i = max(j for j in range(360) if cum[j] <= l + 1e-9)
        a, b_ = Vector(ring[i]), Vector(ring[(i + 1) % 360])
        p = a.lerp(b_, (l - cum[i]) / max(1e-6, cum[i + 1] - cum[i]))
        posts.append(Vector((p.x, p.y, ground(p.x, p.y))))
    for k, p in enumerate(posts[1:-1], 1):
        lean = Vector((rr.uniform(-0.1, 0.1), rr.uniform(-0.1, 0.1), 0))
        cylbeam('drewno', p - Vector((0, 0, 0.8)), p + lean + Vector((0, 0, 3.0)), 0.25, 5, 0.2)
    wattle = {2, 3, n - 4, n - 3}
    for k in range(n):
        a, b_ = posts[k], posts[k + 1]
        if k in wattle:
            d = (b_ - a).normalized()
            nn = Vector((-d.y, d.x, 0))
            for s in range(1, 4):                    # stakes, the withies running before and behind them by turns
                q = a.lerp(b_, s / 4)
                beam('deski', q - Vector((0, 0, 0.5)), q + Vector((0, 0, 2.55)), 0.17)
            for j in range(6):
                z = 0.32 + j * 0.4
                last = a + Vector((0, 0, z))
                for s in range(1, 5):
                    q = a.lerp(b_, s / 4) + Vector((0, 0, z)) + (nn * (0.13 if (s + j) % 2 else -0.13) if s < 4 else Vector())
                    beam('deski2' if j % 2 else 'siano2', last, q, 0.16, 0.36)
                    last = q
        else:
            for hh, t in ((1.15, 0.24), (2.3, 0.27)):
                beam('deski' if k % 3 else 'deski2', a + Vector((0, 0, hh + rr.uniform(-0.12, 0.12))), b_ + Vector((0, 0, hh + rr.uniform(-0.12, 0.12))), t, t * 1.5)
    for k in range(0, n, 2):                          # (solid: two panels at a time)
        a, b_ = posts[k], posts[min(k + 2, n)]
        m = (a + b_) / 2
        solid_box((m.x, m.y, math.atan2(b_.y - a.y, b_.x - a.x)), (-(b_ - a).length / 2, (b_ - a).length / 2), (-0.35, 0.35), (min(a.z, b_.z) - 1, max(a.z, b_.z) + 2.8))
    for p in (posts[0], posts[-1]):
        solid_cyl(p.x, p.y, 0.7, p.z - 1, p.z + 6)
    # the gate's two posts: stout, on a stone foot, a lantern standing on each
    for p in (posts[0], posts[-1]):
        rock('k_mid', (p.x, p.y, p.z + 0.1), (0.85, 0.8, 0.55), int(p.x * 10) + 77, 11, 0.5)
        beam('drewno', p - Vector((0, 0, 0.8)), p + Vector((0, 0, 4.3)), 0.62)
        box('deski', (p.x, p.y, p.z + 4.38), (0.95, 0.95, 0.2))
        lantern((p.x, p.y, p.z + 4.97), 0.72)
    # its leaf stands open into the yard, hung on the right post, its lower corner on the ground
    p = posts[-1] if posts[-1].x > posts[0].x else posts[0]
    e = p + Vector((1.5, 3.7, 0))
    e.z = KT
    u = (e - p)
    m = (p + e) / 2
    solid_box((m.x, m.y, math.atan2(u.y, u.x)), (-u.length / 2, u.length / 2), (-0.25, 0.25), (KT - 0.5, KT + 2.8))
    for hh in (0.55, 1.45, 2.4):
        beam('deski', p + Vector((0, 0, hh)), e + Vector((0, 0, hh)), 0.2, 0.42)
    for s in (0.12, 0.98):
        beam('deski2', p + u * s + Vector((0, 0, 0.03)), p + u * s + Vector((0, 0, 2.75)), 0.24, 0.4)
    beam('deski2', p + u * 0.14 + Vector((0, 0, 0.5)), p + u * 0.97 + Vector((0, 0, 2.4)), 0.2, 0.34)
    return posts


# ---------------------------------------------------------------- the mill
def stone_base():
    for k in range(4):                                # the octagon: two bars and the same turned by 45 degrees
        solid_box((0, 0, k * math.pi / 4), (-5.9, 5.9), (-2.6, 2.6), (0, B1))
        solid_box((0, 0, k * math.pi / 4), (-5.0, 5.0), (-2.1, 2.1), (B1, S1))
    solid_box((0, 0, 0), (-2.5, 2.5), (-7.6, -5.4), (KT - 1, KT + 0.33))
    solid_box((0, 0, 0), (-2.15, 2.15), (-6.7, -5.4), (KT - 1, KT + 0.74))
    hull('fuga', oct_pts(BR + 0.12, B0) + oct_pts(BR - 0.12, B1))
    side = 2 * BR * math.sin(math.pi / 8)
    rr = random.Random(21)
    H = [1.35, 1.2, 1.15, 1.1, 1.05, 1.0]
    tilt = math.atan(0.24 / (B1 - B0))
    for i in range(8):
        a = i * math.pi / 4
        front = abs(math.sin(a) + 1) < 0.01
        z = KT - 0.3
        for row, h in enumerate(H):
            ap = (BR + 0.12 - 0.24 * (z + h / 2 - B0) / (B1 - B0)) * C8
            M = face_frame(a, ap, z + h / 2, tilt)
            u = -side / 2 + (0.55 if row % 2 else 0.95)
            end = side / 2 - (0.55 if row % 2 else 0.95)
            while u < end - 0.05:
                w = rr.uniform(1.0, 1.75)
                if end - u - w < 0.75:
                    w = end - u
                if not (front and abs(u + w / 2) < 2.35 and z < KT + 5.9):
                    m = rr.choice(('k_light', 'k_light', 'k_mid', 'k_mid', 'k_dark', 'k_cieply'))
                    d = 0.3 + rr.uniform(0, 0.16)
                    # a dressed block: its face a little smaller than its bed
                    y0, y1, zz = u + 0.05, u + w - 0.05, h / 2 - 0.05
                    pts = [(-0.1, y, s * zz) for y in (y0, y1) for s in (-1, 1)] + [(d, y, s * (zz - 0.11)) for y in (y0 + 0.11, y1 - 0.11) for s in (-1, 1)]
                    hull(m, pts, M)
                u += w
            z += h
    for i in range(8):                                # quoins
        a = (i + 0.5) * math.pi / 4
        z = KT - 0.3
        for row, h in enumerate(H):
            rad = BR + 0.12 - 0.24 * (z + h / 2 - B0) / (B1 - B0)
            M = mtx((rad * math.cos(a), rad * math.sin(a), z + h / 2), (0, 0, a))
            w = 1.05 if row % 2 else 1.65
            t = math.pi / 8
            pts = []
            for s in (-1, 1):
                for q, o in ((0.0, 0.34), (w * 0.62, 0.34), (w * 0.62, -0.25)):
                    x = -q * math.sin(t) + o * math.cos(t)
                    y = s * (q * math.cos(t) + o * math.sin(t))
                    pts += [(x, y, e * (h / 2 - 0.05)) for e in (-1, 1)]
            hull('k_light' if (row + i) % 3 else 'k_cieply', pts, M)
            z += h
    hull('k_dark', oct_pts(BR + 0.85, B0 - 0.3) + oct_pts(BR + 0.6, KT + 0.35))    # the footing
    hull('k_dark', oct_pts(BR + 0.3, B1 - 0.6) + oct_pts(BR + 0.55, B1 - 0.35) + oct_pts(BR + 0.55, B1 - 0.1))
    # two small windows in the stone, with a stone surround
    for a in (0.0, math.pi, math.pi / 2):
        M = face_frame(a, BR * C8, KT + 4.4)
        boxM('ogien', M, (0.3, 0, 0), (0.3, 1.25, 1.6))
        for s in (-1, 1):
            boxM('k_light', M, (0.35, s * 0.86, 0), (0.6, 0.5, 2.1))
        boxM('k_light', M, (0.38, 0, 1.12), (0.66, 2.5, 0.55))
        boxM('k_light', M, (0.42, 0, -1.05), (0.75, 2.6, 0.4))
        for s in (-1, 1):
            for o in (-0.4, 0.4):
                beam('drewno', M @ Vector((0.48, -0.6, o - s * 0.4)), M @ Vector((0.48, 0.6, o + s * 0.4)), 0.08)
        LIGHTS.append((tuple(M @ Vector((1.4, 0, 0))), 60, 8))


def door():
    ap = BR * C8
    M = face_frame(FRONT, ap, 0)
    zt = KT + 0.75                 # threshold
    boxM('k_dark', M, (0.1, 0, zt + 2.55), (0.3, 3.2, 5.1))
    for k in range(5):
        boxM('drzwi' if k % 2 else 'drzwi2', M, (0.32, -1.2 + k * 0.6, zt + 2.45), (0.2, 0.56, 4.9))
    for zz in (zt + 1.0, zt + 3.9):
        boxM('metal', M, (0.46, 0, zz), (0.1, 2.9, 0.26))
        for s in (-1, 0, 1):
            boxM('metal', M, (0.5, s * 1.1, zz), (0.14, 0.2, 0.36))
    wheel_ring = [M @ Vector((0.52, 0.95 + 0.24 * math.cos(t), zt + 2.45 + 0.24 * math.sin(t))) for t in [math.pi * k / 4 for k in range(9)]]
    for p, q in zip(wheel_ring, wheel_ring[1:]):
        beam('metal', p, q, 0.09)
    for sy in (-1, 1):                                # stone jambs and an arch of wedges
        for k in range(4):
            boxM('k_light' if k % 2 else 'k_cieply', M, (0.3, sy * (1.95 - 0.12 * (k % 2)), zt + 0.62 + k * 1.24), (0.75, 0.95 + 0.24 * (k % 2), 1.18))
    for k in range(7):
        t0, t1 = math.pi * k / 7, math.pi * (k + 1) / 7
        pts = []
        for t in (t0 + 0.02, t1 - 0.02):
            for q in (1.55, 2.5 if k != 3 else 2.75):
                for x in (0.0, 0.7 if k != 3 else 0.86):
                    pts.append((x, q * math.cos(t), zt + 4.75 + q * 0.42 * math.sin(t) + (q - 1.55) * 0.55))
        hull('k_light' if k % 2 else 'k_mid', pts, M)
    # steps: two broad stones (an even way in)
    boxM('k_light', M, (1.25, 0, KT + 0.02), (1.7, 5.0, 0.62))
    boxM('k_mid', M, (0.6, 0, KT + 0.36), (1.1, 4.3, 0.76))
    # a shingled hood on two brackets
    for sy in (-1, 1):
        beam('drewno', M @ Vector((0.1, sy * 2.35, zt + 4.6)), M @ Vector((2.3, sy * 2.35, zt + 6.05)), 0.32)
        beam('drewno', M @ Vector((0.0, sy * 2.35, zt + 6.1)), M @ Vector((2.7, sy * 2.35, zt + 6.1)), 0.32)
    beam('drewno', M @ Vector((2.6, -2.8, zt + 6.15)), M @ Vector((2.6, 2.8, zt + 6.15)), 0.34)
    shingles([M @ Vector((0.1, -3.1, zt + 7.35)), M @ Vector((0.1, 3.1, zt + 7.35))], [M @ Vector((3.2, -3.1, zt + 6.15)), M @ Vector((3.2, 3.1, zt + 6.15))], 3, 7, 5)


def shingles(top, low, rows, n, seed, mats=('dach', 'dach', 'dach2', 'dach', 'dach3')):
    """Shingles over the slope between the edges `top` and `low` (two points each, or longer polylines), a board under them."""
    rr = random.Random(seed)

    def at(line, u):
        u = min(max(u, 0.0), 1.0) * (len(line) - 1)
        i = min(int(u), len(line) - 2)
        return Vector(line[i]).lerp(Vector(line[i + 1]), u - i)
    nrm = (at(low, 0.5) - at(top, 0.5)).cross(at(top, 1) - at(top, 0)).normalized()
    if nrm.z < 0:
        nrm = -nrm
    for j in range(rows):
        v0, v1 = j / rows, (j + 1) / rows + 0.05
        o = 0.5 if j % 2 else 0.0
        for i in range(n + (1 if o else 0)):
            u0, u1 = max(0.0, (i - o) / n), min(1.0, (i + 1 - o) / n)
            if u1 - u0 < 0.01:
                continue
            g = 0.004
            a, b_ = at(top, u0 + g).lerp(at(low, u0 + g), v0), at(top, u1 - g).lerp(at(low, u1 - g), v0)
            e = rr.uniform(-0.02, 0.05)
            c, d = at(top, u1 - g).lerp(at(low, u1 - g), v1 + e), at(top, u0 + g).lerp(at(low, u0 + g), v1 + e)
            up, th = nrm * rr.uniform(0.2, 0.3), nrm * 0.02
            shell(rr.choice(mats), (a + th, b_ + th, c + up, d + up, c - nrm * 0.05, d - nrm * 0.05),
                  ((3, 2, 1, 0), (5, 4, 2, 3), (4, 1, 2), (0, 5, 3)), nrm)
    # the board under them
    A, B = [at(top, u) for u in (0, 1)], [at(low, u) for u in (0, 1)]
    if len(top) == 2:
        hull('podbitka', [p - nrm * k for p in A + B for k in (0.0, 0.22)])


def lantern(c, size=1.0, light=True, energy=260):
    """A lantern standing on what is under it (its foot at c.z - 0.7 size)."""
    x, y, z = c
    s = size
    cyl('metal', (x, y, z + 0.52 * s), 0.66 * s, 0.5 * s, 4, 0.1 * s, (0, 0, math.pi / 4))
    cyl('metal', (x, y, z + 0.95 * s), 0.12 * s, 0.22 * s, 5, 0.05 * s)
    box('ogien', (x, y, z), (0.62 * s, 0.62 * s, 1.0 * s))
    for dx in (-1, 1):
        for dy in (-1, 1):
            box('metal', (x + dx * 0.36 * s, y + dy * 0.36 * s, z), (0.13 * s, 0.13 * s, 1.1 * s))
    box('metal', (x, y, z - 0.6 * s), (0.92 * s, 0.92 * s, 0.22 * s))
    if light:
        LIGHTS.append(((x, y, z), energy * s * s, 18))


def gallery():
    """The reefing stage: a deck of radial boards on braced brackets, a railing with crossed slats between its posts."""
    z = B1
    GR = BR + 1.4                                     # (the turning sails pass 0.3 before its front)
    rr = random.Random(8)
    for i in range(8):
        a0, a1 = (i - 0.5) * math.pi / 4, (i + 0.5) * math.pi / 4
        p0, p1 = Vector((math.cos(a0), math.sin(a0), 0)), Vector((math.cos(a1), math.sin(a1), 0))
        for k in range(4):
            q0, q1 = p0.lerp(p1, k / 4), p0.lerp(p1, (k + 1) / 4 - 0.02)
            m = ('deski', 'deski2', 'deski', 'deski3')[(k + i) % 4]
            hull(m, [q * r + Vector((0, 0, zz)) for q in (q0, q1) for r in (SR0 - 0.4, GR) for zz in (z - 0.12, z + 0.1 + 0.03 * ((k + i) % 2))])
    pts = [Vector((GR * 0.97 * math.cos((i + 0.5) * math.pi / 4), GR * 0.97 * math.sin((i + 0.5) * math.pi / 4), z)) for i in range(8)]
    for i in range(8):
        a = (i + 0.5) * math.pi / 4
        d = Vector((math.cos(a), math.sin(a), 0))
        beam('drewno', d * (BR + 0.1) + Vector((0, 0, z - 2.7)), d * (GR - 0.2) + Vector((0, 0, z - 0.4)), 0.42, 0.5)
        beam('drewno', d * (BR - 0.4) + Vector((0, 0, z - 0.34)), d * (GR + 0.15) + Vector((0, 0, z - 0.34)), 0.42, 0.45)
        beam('drewno', pts[i] - Vector((0, 0, 0.3)), pts[i] + Vector((0, 0, 2.55)), 0.4)
        hull('drewno', [pts[i] + Vector((sx * 0.3, sy * 0.3, 2.55)) for sx in (-1, 1) for sy in (-1, 1)] + [pts[i] + Vector((0, 0, 2.95))])
        p, q = pts[i], pts[(i + 1) % 8]
        beam('deski', p + Vector((0, 0, 2.2)), q + Vector((0, 0, 2.2)), 0.28, 0.34)
        beam('deski', p + Vector((0, 0, 0.55)), q + Vector((0, 0, 0.55)), 0.2, 0.28)
        beam('drewno', p * 1.02 + Vector((0, 0, -0.3)), q * 1.02 + Vector((0, 0, -0.3)), 0.36, 0.6)
        for k in range(1, 5):
            c = p.lerp(q, k / 5)
            beam('deski2', c + Vector((0, 0, 0.5)), c + Vector((0, 0, 2.15)), 0.16, 0.26)
    # flower boxes hang on the railing at the front corners
    for i in (5, 6, 4, 7):
        c = pts[i].lerp(pts[(i + 1) % 8], 0.5)
        o = Vector((c.x, c.y, 0)).normalized()
        t = Vector((-o.y, o.x, 0))
        yaw = math.atan2(o.y, o.x)
        cc = c + o * 0.3 + Vector((0, 0, 1.55))
        box('deski3', cc, (0.55, 2.6, 0.55), (0, 0, yaw))
        for k in range(5):
            q = cc + t * (-1.0 + 0.5 * k) + Vector((0, 0, 0.32))
            rock('trawa3', q, (0.36, 0.36, 0.28), 40 * i + k, 6)
            rock('kwiat' if k % 2 else 'kwiat_c', q + o * 0.12 + Vector((0, 0, 0.24)), (0.2, 0.2, 0.15), 90 * i + k, 5)


def smock_r(z):
    t = (z - S0) / (S1 - S0)
    return SR0 + (SR1 - SR0) * t


TILT = math.atan((SR0 - SR1) * C8 / (S1 - S0))


def smock():
    hull('jasne2', oct_pts(SR0, S0) + oct_pts(SR1, S1))
    rr = random.Random(12)
    n = 12
    for i in range(8):                                # overlapping weatherboards, each its own tone
        a = i * math.pi / 4
        for k in range(n):
            z0, z1 = S0 + 0.5 + (S1 - S0 - 0.9) * k / n, S0 + 0.5 + (S1 - S0 - 0.9) * (k + 1) / n
            r0, r1 = smock_r(z0), smock_r(z1)
            h0, h1 = r0 * math.sin(math.pi / 8) - 0.2, r1 * math.sin(math.pi / 8) - 0.2
            M = mtx((0, 0, 0), (0, 0, a))
            m = rr.choice(('jasne', 'jasne', 'jasne', 'jasne2', 'jasne3'))
            e = rr.uniform(0.17, 0.25)
            q = bm(m)
            A0, A1 = r0 * C8, r1 * C8
            vs = [q.verts.new(M @ Vector(p)) for p in ((A0 + e, -h0, z0), (A0 + e, h0, z0), (A1 + 0.03, h1, z1 + 0.05), (A1 + 0.03, -h1, z1 + 0.05),
                                                       (A0 - 0.05, h0, z0), (A0 - 0.05, -h0, z0))]
            q.faces.new([vs[j] for j in (0, 1, 2, 3)])
            q.faces.new([vs[j] for j in (0, 5, 4, 1)])
    for p0, p1 in zip(oct_pts(SR0 + 0.14, S0), oct_pts(SR1 + 0.14, S1)):
        beam('drewno', p0, p1, 0.62)
    hull('drewno', oct_pts(SR0 + 0.4, S0) + oct_pts(SR0 + 0.4, S0 + 0.55))
    zm = S0 + 8.4
    hull('drewno', oct_pts(smock_r(zm) + 0.28, zm) + oct_pts(smock_r(zm + 0.55) + 0.28, zm + 0.55))
    for i in range(8):                                # braces in the lower storey, one in every second face leaning
        if i % 2 == 0 and i != 2:
            continue
        a = i * math.pi / 4
        za, zb = S0 + 0.6, zm
        s = 1 if i in (1, 5) else -1
        pa = face_frame(a, smock_r(za) * C8 + 0.24, za) @ Vector((0, -s * 1.7, 0))
        pb = face_frame(a, smock_r(zb) * C8 + 0.2, zb) @ Vector((0, s * 1.35, 0))
        beam('drewno', pa, pb, 0.3, 0.46)
    # the door onto the gallery, at the back right
    Md = face_frame(math.pi / 4, smock_r(S0 + 2) * C8, S0 + 2.0, TILT)
    boxM('k_dark', Md, (0.2, 0, 0.3), (0.2, 2.0, 3.9))
    for kk in range(3):
        boxM('drzwi' if kk % 2 else 'drzwi2', Md, (0.32, -0.64 + kk * 0.64, 0.25), (0.14, 0.6, 3.7))
    for sy in (-1, 1):
        boxM('drewno', Md, (0.32, sy * 1.12, 0.3), (0.34, 0.34, 4.2))
    boxM('drewno', Md, (0.34, 0, 2.4), (0.42, 2.8, 0.4))
    for a, zc in ((FRONT, S0 + 4.8), (0.0, S0 + 4.8), (math.pi, S0 + 4.8), (math.pi / 2, S0 + 4.8),
                  (FRONT + math.pi / 4, S0 + 11.3), (FRONT - math.pi / 4, S0 + 11.3)):
        window(face_frame(a, smock_r(zc) * C8, zc, TILT))


def window(M):
    """A lit window with slanted glazing bars, painted shutters open beside it, a sill on two brackets."""
    boxM('ogien', M, (0.2, 0, 0), (0.24, 1.35, 1.9))
    for s in (-1, 1):
        for o in (-0.45, 0.45):
            beam('drewno', M @ Vector((0.34, -0.62, o - s * 0.5)), M @ Vector((0.34, 0.62, o + s * 0.5)), 0.08)
        boxM('drewno', M, (0.32, s * 0.8, 0), (0.3, 0.27, 2.3))
        S = M @ mtx((0.42, s * 1.0, 0), (0, 0, s * 0.35))
        boxM('okiennica', S, (0, s * 0.5, 0), (0.14, 1.0, 2.05))
        for zz in (-0.62, 0.62):
            boxM('okiennica2', S, (0.09, s * 0.5, zz), (0.1, 0.94, 0.2))
    boxM('drewno', M, (0.36, 0, 1.18), (0.42, 2.1, 0.3))
    boxM('drewno', M, (0.45, 0, -1.12), (0.62, 2.2, 0.26))
    LIGHTS.append((tuple(M @ Vector((1.0, 0, 0))), 70, 10))


def cap():
    """The cap: an upturned boat of shingles with swept eaves, the sails' shaft out of its planked front gable."""
    z0 = S1
    hull('drewno', oct_pts(SR1 + 0.55, z0 - 0.35) + oct_pts(SR1 + 0.55, z0 + 0.4))
    prof = [(5.5, 0.15), (4.85, 1.15), (4.2, 2.5), (3.25, 3.95), (1.95, 5.15), (0.0, 6.0)]      # (half width, height)
    ys = [HUB_Y + 1.35, -4.0, -1.5, 1.2, 3.8, 5.7]

    def P(j, y, k=0.0):
        x, z = prof[j]
        t = (y - ys[0]) / (ys[-1] - ys[0])
        nar = 1 - 0.13 * smooth((t - 0.55) / 0.45) - 0.05 * smooth((0.3 - t) / 0.3)
        lift = 0.75 * (2 * t - 1) ** 2 * (1 if j else 0.5)          # the ridge sways like a boat's keel
        return Vector((x * nar + k, y, z0 + z + lift))
    core = bmesh.new()
    grid = [[core.verts.new(P(j, y) * 1.0 - Vector((0, 0, 0.1))) for y in ys] for j in range(6)]
    grid2 = [[core.verts.new(Vector((-v.co.x, v.co.y, v.co.z))) for v in r] for r in grid]
    for g, s in ((grid, 1), (grid2, -1)):
        for j in range(5):
            for i in range(5):
                f = [g[j][i], g[j][i + 1], g[j + 1][i + 1], g[j + 1][i]]
                core.faces.new(f if s > 0 else f[::-1])
                core.faces.new([core.verts.new(v.co - Vector((0, 0, 0.12))) for v in (reversed(f) if s > 0 else f)])
    merge(core, 'podbitka')
    rows = {0: 1, 1: 2, 2: 2, 3: 2, 4: 2}
    for s in (-1, 1):
        for j in range(5):
            lo = [Vector((s * P(j, y).x, y, P(j, y).z)) for y in ys]
            hi = [Vector((s * P(j + 1, y).x, y, P(j + 1, y).z)) for y in ys]
            shingles(hi, lo, rows[j], 9, 30 + j + (7 if s > 0 else 0))
        # the eave's board under the lowest row
        for a, b_ in zip(ys, ys[1:]):
            pa, pb = P(0, a), P(0, b_)
            beam('drewno', (s * (pa.x - 0.12), a, pa.z - 0.04), (s * (pb.x - 0.12), b_, pb.z - 0.04), 0.4, 0.42)
    # ridge of carved timber ending in a curl at both ends
    R_ = [P(5, y) + Vector((0, 0, 0.12)) for y in ys]
    for a, b_ in zip(R_, R_[1:]):
        beam('drewno', a, b_, 0.6, 0.55)
    for p, s in ((R_[0], -1), (R_[-1], 1)):
        q = p + Vector((0, 0.5 * s if s < 0 else 0.85, 0.55))         # (shorter over the sails)
        beam('drewno', p - Vector((0, s * 0.1, 0)), q, 0.52)
        beam('drewno', q - Vector((0, s * 0.1, 0.05)), q + Vector((0, s * 0.15, 0.75)), 0.42)
        rock('drewno', q + Vector((0, s * 0.05, 0.95)), (0.36, 0.42, 0.36), 5, 10)
    # gables: upright planks cut to the roof, a frame along the slope
    for y, s, i in ((ys[0] + 0.45, -1, 0), (ys[-1] - 0.45, 1, 5)):
        edge = [(P(j, ys[i]).x - 0.32, P(j, ys[i]).z - 0.18) for j in range(6)]

        def top(x):
            x = abs(x)
            for (xa, za), (xb, zb) in zip(edge, edge[1:]):
                if xb <= x <= xa:
                    return za + (zb - za) * (xa - x) / max(1e-6, xa - xb)
            return edge[0][1] if x > edge[0][0] else edge[-1][1]
        n = 9
        w = 2 * edge[0][0] / n
        for k in range(n):
            xa, xb = -edge[0][0] + k * w + 0.03, -edge[0][0] + (k + 1) * w - 0.03
            hull(('deski', 'deski2', 'deski3')[k % 3], [(x, y + d * 0.13 + 0.05 * (k % 2) * s, z) for x in (xa, xb) for d in (-1, 1) for z in (z0 + 0.2, top(x))])
        ye = ys[i] + s * 0.06                         # the barge boards close the shingles' ends
        for sx in (-1, 1):
            for j in range(5):
                a, b_ = P(j, ys[i]), P(j + 1, ys[i])
                beam('drewno', (sx * (a.x + 0.06), ye, a.z + 0.02), (sx * (b_.x + 0.06 * (j < 4)), ye, b_.z + 0.02), 0.3, 0.66, math.pi / 2)
    # the back gable's little window
    M = mtx((0, ys[-1] - 0.3, z0 + 2.9), (0, 0, math.pi / 2))
    boxM('ogien', M, (0.05, 0, 0), (0.2, 1.1, 1.1))
    for t0 in range(8):
        a, b_ = math.pi * t0 / 4, math.pi * (t0 + 1) / 4
        beam('drewno', M @ Vector((0.18, 0.78 * math.cos(a), 0.78 * math.sin(a))), M @ Vector((0.18, 0.78 * math.cos(b_), 0.78 * math.sin(b_))), 0.24, 0.34)
    LIGHTS.append((tuple(M @ Vector((1.0, 0, 0))), 50, 8))
    # the windshaft and its bearing beam
    cyl('drewno', (0, -5.0, HUB_Z), 0.78, HUB_Y * -1 - 5.0 - 0.5, 10, rot=(math.pi / 2, 0, 0))
    cyl('metal', (0, -6.35, HUB_Z), 0.86, 0.3, 10, rot=(math.pi / 2, 0, 0))
    boxr('drewno', -2.3, 2.3, -6.55, -5.6, HUB_Z - 1.55, HUB_Z - 0.78)
    for sx in (-1, 1):
        beam('drewno', (sx * 1.8, -6.1, HUB_Z - 1.4), (sx * 1.1, -5.7, z0 + 0.1), 0.34)
    # the weather-vane on the back of the ridge: an ear of wheat on its pole
    vy = 3.9
    vz = P(5, vy).z
    beam('metal', (0, vy, vz - 0.2), (0, vy, vz + 3.3), 0.16)
    V = mtx((0, vy, vz + 2.6), (0, 0, math.radians(35)))
    beam('zloto', V @ Vector((-2.0, 0, 0)), V @ Vector((1.0, 0, 0)), 0.15)
    for k in range(4):
        for s in (-1, 1):
            hull('zloto', [V @ Vector(p) for p in ((0.35 + k * 0.42, 0.07, s * 0.05), (0.35 + k * 0.42, -0.07, s * 0.05), (0.62 + k * 0.42, 0, s * 0.42), (0.9 + k * 0.42, 0, s * 0.3), (0.8 + k * 0.42, 0, s * 0.02))])
    hull('zloto', [V @ Vector(p) for p in ((2.0, 0.07, 0.1), (2.0, -0.07, 0.1), (2.0, 0, -0.12), (2.75, 0, 0))])
    hull('zloto', [V @ Vector(p) for p in ((-1.5, 0.05, 0), (-1.5, -0.05, 0), (-2.5, 0, 0.55), (-2.2, 0, 0.0), (-2.5, 0, -0.55))])
    rock('metal', (0, vy, vz + 3.35), (0.2, 0.2, 0.24), 3, 8)
    # the tail pole down to the yard: braces from the cap, a winch wheel, its foot on a sledge of beams
    ty = 13.2
    tz = ground(0, ty)
    top_ = Vector((0, 5.1, z0 + 0.35))
    foot = Vector((0, ty, tz + 1.15))
    beam('drewno', top_, foot, 0.66)
    for sx in (-1, 1):
        beam('drewno', (sx * 3.4, 4.7, z0 + 0.3), tuple(top_.lerp(foot, 0.38)), 0.34)
        beam('drewno', (sx * 1.3, ty + 1.6, tz + 0.05), (sx * 1.3, ty - 1.9, tz + 0.25), 0.5)
        beam('drewno', (sx * 1.3, ty - 0.1, tz + 0.2), (sx * 0.35, ty - 0.15, tz + 2.3), 0.34)
    beam('drewno', (-1.6, ty + 0.9, tz + 0.35), (1.6, ty + 0.9, tz + 0.35), 0.44)
    beam('drewno', (-1.6, ty - 1.2, tz + 0.45), (1.6, ty - 1.2, tz + 0.45), 0.44)
    beam('drewno', (-0.6, ty - 0.12, tz + 2.0), (1.55, ty - 0.12, tz + 2.0), 0.36)
    wheel('deski', (1.35, ty - 0.12, tz + 2.0), 1.55, Matrix.Rotation(math.pi / 2, 3, 'Z'), 8, 0.26, 0.28)


# ---------------------------------------------------------------- sails (separate objects, origin on the hub)
N_SAILS = 6


def sails():
    """Six sails: a stock each, a board along its leading edge, an open lattice behind it with a canvas spread or half
    furled by turns: a many-armed mill wheel, never a cross, whatever the angle it stops at."""
    global BM
    keep = BM
    BM = SAILS
    rr = random.Random(41)
    cyl('drewno', (0, 0.9, 0), 1.55, 1.9, 12, rot=(math.pi / 2, 0, 0))
    for yy in (0.62, -0.5):
        cyl('metal', (0, yy + 0.2, 0), 1.64, 0.34, 12, rot=(math.pi / 2, 0, 0))
    cyl('metal', (0, -1.0, 0), 0.75, 0.45, 8, 0.3, rot=(math.pi / 2, 0, 0))
    r0, r1 = 4.4, SAIL_R

    def width(r):
        return 2.1 + 1.55 * (r - r0) / (r1 - r0)
    for k in range(N_SAILS):
        th = math.radians(30 + 360 / N_SAILS * k + 8)
        d = Vector((math.cos(th), 0, math.sin(th)))
        t = Vector((-math.sin(th), 0, math.cos(th)))

        def P(r, u, y=0.0):
            return d * r + t * u + Vector((0, y + 0.10 * u - 0.12, 0))       # (the blade a little twisted out of the wind)
        # the stock, thinner to its tip, an iron strap at the hub
        a, b_ = P(1.0, 0), P(r1 + 0.25, 0)
        q = (b_ - a).to_track_quat('Z', 'Y').to_matrix().to_4x4()
        L = (b_ - a).length
        hull('drewno', [Matrix.Translation(a) @ q @ Vector((sx * w, sy * w, z)) for z, w in ((0, 0.42), (L, 0.24)) for sx in (-1, 1) for sy in (-1, 1)])
        beam('metal', P(2.3, 0), P(2.6, 0), 0.92)
        # the leading board: three planks, stepped
        for j, (ra, rb, w) in enumerate(((r0 - 0.4, 8.2, 0.75), (8.2, 11.8, 0.95), (11.8, r1, 1.12))):
            hull('deski' if j % 2 else 'deski2', [P(r, u, y) for r in (ra + 0.03, rb - 0.03) for u in (-0.25, -0.25 - w) for y in (-0.22, -0.08)])
        # the lattice: cross bars through the stock, three laths along them
        nb = 8
        for i in range(nb):
            r = r0 + (r1 - r0 - 0.15) * i / (nb - 1)
            beam('drewno', P(r, -0.3, -0.12), P(r, width(r) + 0.12, -0.12), 0.17, 0.24)
        for f in (0.36, 0.7, 1.0):
            beam('drewno', P(r0, width(r0) * f, -0.12), P(r1 - 0.12, width(r1) * f, -0.12), 0.15 if f < 1 else 0.24, 0.2)
        # the canvas before the lattice, bellied by the wind; the reefed ones start farther out over a furled roll
        c0 = r0 + 0.35 if k % 2 == 0 else 8.9
        c1 = r1 - 0.35
        nu, nr = 4, 7
        rows_f, rows_b = [], []
        for i in range(nr + 1):
            r = c0 + (c1 - c0) * i / nr
            f, bk = [], []
            for j in range(nu + 1):
                u = 0.3 + (width(r) - 0.35 - 0.25 * math.sin(math.pi * i / nr)) * j / nu
                bel = 0.42 * math.sin(math.pi * j / nu) * (0.45 + 0.55 * math.sin(math.pi * i / nr))
                f.append(P(r, u, -0.27 - bel))
                bk.append(P(r, u, -0.255 - bel))
            rows_f.append(f)
            rows_b.append(bk)
        for i in range(nr):
            m = 'plotno2' if i in (nr - 2,) else 'plotno'
            q = bm(m)
            for rows, back in ((rows_f, False), (rows_b, True)):
                for j in range(nu):
                    p = [rows[i][j], rows[i][j + 1], rows[i + 1][j + 1], rows[i + 1][j]]
                    f = q.faces.new([q.verts.new(v) for v in p])
                    f.normal_update()
                    if (f.normal.y > 0) != back:
                        f.normal_flip()
        if k % 2:
            roll = [P(c0 - 0.05, u, -0.5) for u in (0.2, width(c0) * 0.35, width(c0) * 0.7, width(c0) + 0.05)]
            for j, (p, q) in enumerate(zip(roll, roll[1:])):
                cylbeam('plotno', p, q + (q - p).normalized() * 0.05, 0.36, 7)
                cylbeam('sznur', p.lerp(q, 0.42), p.lerp(q, 0.56), 0.4, 7)
        for r, u in ((c1, width(c1) - 0.1), (c0 + 0.2, width(c0) - 0.1), (c1, 0.3)):       # lashings at the corners
            beam('sznur', P(r - 0.1, u, -0.32), P(r + 0.32, u + 0.05, -0.1), 0.13)
    BM = keep


# ---------------------------------------------------------------- the miller's yard
def sack(c, s=1.0, rot=0.0, lie=False, m='worek', open_=False):
    rr = random.Random(int(c[0] * 100 + c[1] * 37 + c[2] * 11))
    M = mtx(c, (0, 0, rot))
    if lie:                                           # on its side, full, sagging over what is under it
        pts = []
        for x, r in ((-1.0, 0.38), (-0.7, 0.62), (0.0, 0.72), (0.6, 0.62), (0.92, 0.3)):
            for k in range(7):
                a = 2 * math.pi * (k + 0.5) / 7
                pts.append((x * s, r * 1.05 * math.cos(a) * s * rr.uniform(0.95, 1.05), max(0.0, 0.42 + r * 0.72 * math.sin(a)) * s))
        hull(m, pts, M)
        hull('sznur', [M @ Vector((x * s, 0.27 * s * math.cos(a), (0.42 + 0.24 * math.sin(a)) * s)) for x in (0.86, 1.02) for a in [math.pi * k / 2 for k in range(4)]])
        hull(m, [M @ Vector((x * s, q * s * math.cos(a), (0.42 + q * math.sin(a)) * s)) for x, q in ((1.0, 0.2), (1.32, 0.38)) for a in [math.pi * k / 2 for k in range(4)]])
        return
    pts = []
    for k in range(8):
        a = 2 * math.pi * k / 8
        for zz, rad in ((0.0, 0.62), (0.4, 0.8), (1.0, 0.72), (1.45, 0.5 if not open_ else 0.6)):
            rj = rad * rr.uniform(0.94, 1.05) * s
            pts.append((rj * math.cos(a) * 1.12, rj * math.sin(a) * 0.92, zz * s))
    hull(m, pts, M)
    if open_:
        for k in range(8):                            # the rolled rim, the grain heaped in it
            a0, a1 = 2 * math.pi * k / 8, 2 * math.pi * (k + 1) / 8
            beam(m, M @ Vector((0.62 * s * math.cos(a0), 0.55 * s * math.sin(a0), 1.5 * s)), M @ Vector((0.62 * s * math.cos(a1), 0.55 * s * math.sin(a1), 1.5 * s)), 0.24 * s)
        hull('zboze', [M @ Vector((0.55 * s * math.cos(a), 0.48 * s * math.sin(a), 1.48 * s)) for a in [math.pi * k / 4 for k in range(8)]] + [M @ Vector((0.05, 0, 1.85 * s)), M @ Vector((-0.2 * s, 0.1, 1.8 * s))])
    else:
        hull('sznur', [M @ Vector((0.27 * s * math.cos(a), 0.25 * s * math.sin(a), zz * s)) for a in [math.pi * k / 3 for k in range(6)] for zz in (1.42, 1.58)])
        hull(m, [M @ Vector((q * s * math.cos(a), q * s * math.sin(a), zz * s)) for q, zz in ((0.2, 1.55), (0.42, 1.95)) for a in [math.pi * k / 3 for k in range(6)]])


def cart(c, rot):
    """A two-wheeled cart loaded with flour, its shafts on a trestle."""
    M = mtx(c, (0, 0, rot))
    wz = 1.55
    solid_box((c[0], c[1], rot), (-2.1, 2.1), (-2.8, 2.5), (c[2] - 0.5, c[2] + 4.0))
    solid_box((c[0], c[1], rot), (-1.6, 1.6), (-6.4, -5.2), (c[2] - 0.5, c[2] + 2.0))

    def T(p):
        return tuple(M @ Vector(p))
    for sx in (-1, 1):
        wheel('deski', T((sx * 1.95, 0, wz)), wz, Matrix.Rotation(rot + math.pi / 2, 3, 'Z'), 8, 0.3, 0.32)
    beam('drewno', T((-2.1, 0, wz)), T((2.1, 0, wz)), 0.34)
    for k in range(4):
        boxM(('deski2', 'deski3')[k % 2], M, (-1.13 + k * 0.75, -0.2, wz + 0.42), (0.71, 5.2, 0.2))
    for y in (-2.2, 0.0, 1.9):
        boxM('drewno', M, (0, y, wz + 0.22), (3.1, 0.3, 0.24))
    for sx in (-1, 1):
        for kk in range(2):
            boxM('deski' if kk else 'deski2', M, (sx * 1.55, -0.2, wz + 0.8 + kk * 0.56), (0.15, 5.2, 0.48))
        for yy in (-2.5, -0.2, 2.1):
            boxM('drewno', M, (sx * 1.68, yy, wz + 0.95), (0.2, 0.28, 1.5))
    for kk in range(2):
        boxM('deski2', M, (0, 2.35, wz + 0.8 + kk * 0.56), (3.0, 0.15, 0.48))
    for sx in (-1, 1):
        beam('drewno', T((sx * 1.05, -2.4, wz + 0.25)), T((sx * 0.95, -6.6, wz + 0.45)), 0.27)
    # the trestle under the shafts
    beam('deski', T((-1.6, -5.9, wz + 0.16)), T((1.6, -5.9, wz + 0.16)), 0.3)
    for sx in (-1, 1):
        for dy in (-0.7, 0.7):
            beam('deski', T((sx * 1.35, -5.9, wz + 0.15)), T((sx * 1.6, -5.9 + dy, -0.15)), 0.2)
    bz = wz + 0.52
    for p, r, lie, s in (((-0.5, 1.45, bz), 0.1, True, 0.95), ((0.5, 1.3, bz), 3.0, True, 0.95), ((-0.5, -0.05, bz), 0.2, True, 0.95),
                         ((0.5, -0.1, bz), 3.3, True, 0.95), ((0.05, 0.7, bz + 0.73), 0.4, True, 0.95), ((-0.7, -1.6, bz), 0.4, False, 0.85),
                         ((0.75, -1.65, bz), -0.3, False, 0.85)):
        sack(T(p), s, rot + r, lie, 'worek' if (p[0] + p[1]) > 0 else 'worek2')


def barrel(c, m='deski', open_=None):
    x, y, z = c
    pts = []
    for zz, rad in ((0, 0.66), (0.6, 0.82), (1.2, 0.82), (1.85, 0.66)):
        pts += [(x + rad * math.cos(2 * math.pi * k / 10), y + rad * math.sin(2 * math.pi * k / 10), z + zz) for k in range(10)]
    hull(m, pts)
    for zz, rad in ((0.25, 0.75), (1.42, 0.78)):
        cyl('metal', (x, y, z + zz), rad + 0.03, 0.15, 10)
    cyl(open_ or 'deski2', (x, y, z + 1.84), 0.54, 0.06 if open_ is None else 0.16, 10, 0.54 if open_ is None else 0.3)


def millstone(M, r=1.7, t=0.55, m='k_light', eye=True):
    """A millstone, its face up along local z, dressed with curved furrows round a dark eye."""
    hull(m, [M @ Vector((r * f * math.cos(a), r * f * math.sin(a), z)) for a in [2 * math.pi * k / 16 for k in range(16)] for f, z in ((1.0, 0.06), (1.0, t - 0.1), (0.95, t), (0.95, 0.0))])
    for k in range(7):
        a = 2 * math.pi * k / 7
        p = [M @ Vector((q * math.cos(a + w), q * math.sin(a + w), t + 0.01)) for q, w in ((0.42 * r, 0.0), (0.68 * r, 0.2), (0.92 * r, 0.5))]
        for u, v in zip(p, p[1:]):
            beam('k_dark', u, v, 0.05, 0.13)
    if eye:
        hull('k_dark', [M @ Vector((0.27 * r * math.cos(a), 0.27 * r * math.sin(a), z)) for a in [math.pi * k / 4 for k in range(8)] for z in (t - 0.1, t + 0.04)])
        hull('metal', [M @ Vector((0.16 * r * math.cos(a), 0.16 * r * math.sin(a), z)) for a in [math.pi * k / 3 for k in range(6)] for z in (t, t + 0.07)])


def sheaf(x, y, z, s, rr, lean=(0, 0), m=None):
    """A bound sheaf: straw flaring from its band up to the bent heads of the wheat."""
    M = mtx((x, y, z), (lean[0], lean[1], rr.uniform(0, 6.28)))
    n = 7
    ring = lambda r, zz, o=0.0: [M @ Vector((r * s * math.cos(2 * math.pi * (k + o) / n), r * s * math.sin(2 * math.pi * (k + o) / n), zz * s)) for k in range(n)]
    hull('siano', ring(0.62, -0.1) + ring(0.32, 1.45))
    hull('siano2', ring(0.32, 1.4, 0.5) + ring(0.62, 2.35, 0.5))
    hull('sznur', ring(0.37, 1.3) + ring(0.37, 1.52))
    for k in range(7):
        a = 2 * math.pi * k / 7 + rr.uniform(-0.2, 0.2)
        r = 0.5 if k % 2 else 0.3
        p = M @ Vector((r * s * math.cos(a), r * s * math.sin(a), 2.2 * s))
        q = M @ Vector(((r + 0.32) * s * math.cos(a), (r + 0.32) * s * math.sin(a), rr.uniform(2.85, 3.15) * s))
        d = (q - p) * 0.5
        side = d.cross(Vector((0, 0, 1))).normalized() * 0.13 * s
        fr = side.cross(d).normalized() * 0.12 * s
        hull('zboze', [p, p + d + side, p + d - side, p + d + fr, p + d - fr, q])


def granary(c, rot):
    """The grain store on its mushroom-shaped staddle stones (no mouse climbs them): plank walls, a deep thatch, steps."""
    M = mtx(c, (0, 0, rot))
    rr = random.Random(66)
    hx, hy, zf = 4.3, 3.4, 2.1
    f = (c[0], c[1], rot)
    solid_box(f, (-hx - 0.2, hx + 0.2), (-hy - 0.25, hy + 0.25), (KT - 0.5, KT + zf + 5.4))
    solid_box(f, (-hx - 1.0, hx + 1.0), (-hy - 1.2, hy + 1.2), (KT + zf + 5.2, KT + zf + 8.0))
    solid_box(f, (-hx - 1.0, hx + 1.0), (-1.8, 1.8), (KT + zf + 8.0, KT + zf + 11.0))
    solid_box(f, (-2.4, 0.4), (-hy - 3.1, -hy), (KT, KT + zf), 'ramp')
    for x in (-3.6, 0, 3.6):
        for y in (-2.7, 2.7):
            p = M @ Vector((x, y, 0))
            cyl('k_mid', (p.x, p.y, p.z - 0.5), 0.62, 1.8, 7, 0.4)
            cyl('k_light', (p.x, p.y, p.z + 1.25), 0.95, 0.3, 9, 0.62)
    for y in (-2.7, 2.7):
        beam('drewno', M @ Vector((-hx - 0.3, y, zf - 0.28)), M @ Vector((hx + 0.3, y, zf - 0.28)), 0.55)
    for k in range(8):
        x = -hx + (k + 0.5) * 2 * hx / 8
        boxM(('deski', 'deski3')[k % 2], M, (x, 0, zf + 0.1), (2 * hx / 8 - 0.05, 2 * hy + 0.5, 0.22))
    zt = zf + 5.4
    ridge = zt + 5.6
    for side in range(4):                             # walls of lying planks, corner posts
        L = hx if side % 2 == 0 else hy
        D = hy if side % 2 == 0 else hx
        F = M @ Matrix.Rotation(side * math.pi / 2, 4, 'Z')
        rows = 6
        for k in range(rows):
            z = zf + 0.2 + k * 0.88
            boxM(rr.choice(('deski', 'deski2', 'deski3', 'deski2')), F, (0, -D + 0.05 + 0.06 * (k % 2), z + 0.44), (2 * L - 0.3, 0.26, 0.9))
        for s in (-1, 1):
            boxM('drewno', F, (s * (L - 0.05), -D + 0.05, zf + 2.75), (0.5, 0.5, 5.5))
        boxM('drewno', F, (0, -D - 0.02, zt - 0.05), (2 * L + 0.5, 0.45, 0.42))
    for s in (-1, 1):                                 # gables
        for k in range(5):
            ya, yb = -hy + 2 * hy * k / 5 + 0.02, -hy + 2 * hy * (k + 1) / 5 - 0.02
            top = lambda y: zt + (ridge - 0.5 - zt) * (1 - abs(y) / (hy + 0.25))
            ym = [ya, yb] + ([0.0] if ya < 0 < yb else [])
            hull(('deski2', 'deski')[k % 2], [M @ Vector((s * (hx - 0.1) + d, y, z)) for d in (-0.12, 0.12) for y in ym for z in (zt - 0.1, top(y))])
    # the door on the front (local -y), its hatch in the gable, steps up to it
    for k in range(4):
        boxM('drzwi' if k % 2 else 'drzwi2', M, (-1.0 + (k - 1.5) * 0.6, -hy - 0.12, zf + 2.35), (0.56, 0.2, 4.2))
    for s in (-1, 1):
        boxM('drewno', M, (-1.0 + s * 1.38, -hy - 0.12, zf + 2.4), (0.34, 0.36, 4.5))
    boxM('drewno', M, (-1.0, -hy - 0.14, zf + 4.7), (3.5, 0.42, 0.36))
    for zz in (zf + 1.1, zf + 3.7):
        boxM('metal', M, (-1.0, -hy - 0.25, zz), (2.2, 0.08, 0.22))
    W = M @ mtx((2.4, -hy - 0.02, zf + 3.2), (0, 0, FRONT))
    boxM('ogien', W, (0.1, 0, 0), (0.2, 1.1, 1.3))
    for s in (-1, 1):
        boxM('drewno', W, (0.18, s * 0.66, 0), (0.24, 0.22, 1.6))
        boxM('drewno', W, (0.2, 0, s * 0.76), (0.3, 1.6, 0.22))
        for e in (-1, 1):                             # a lattice of slanted bars: a lozenge in the middle, no upright
            beam('drewno', W @ Vector((0.24, -e * 0.55, -s * 0.65)), W @ Vector((0.24, e * 0.55, s * 0.05)), 0.08)
    LIGHTS.append((tuple(W @ Vector((1.0, 0, 0))), 60, 9))
    for k in range(3):
        boxM('deski2' if k % 2 else 'deski3', M, (-1.0, -hy - 0.75 - k * 0.78, zf - 0.32 - k * 0.62), (2.8, 0.84, 0.2))
    for s in (-1, 1):
        beam('drewno', M @ Vector((-1.0 + s * 1.3, -hy + 0.1, zf - 0.15)), M @ Vector((-1.0 + s * 1.3, -hy - 3.0, 0.0)), 0.3, 0.42)
    # the thatch: thick, sagging a little, cut in steps, a ridge of twisted straw with pegs
    ye, ze = hy + 1.5, zt - 1.15
    for s in (-1, 1):
        rows = 5
        for j in range(rows):
            v0, v1 = j / rows, (j + 1) / rows
            for i in range(6):
                xa, xb = -hx - 1.1 + (2 * hx + 2.2) * i / 6, -hx - 1.1 + (2 * hx + 2.2) * (i + 1) / 6
                pts = []
                for x in (xa, xb):
                    sg = 0.35 * (1 - (x / (hx + 1.1)) ** 2)
                    for v, th in ((v0, 0.55), (v1, 0.85)):
                        y, z = 0.12 + (ye - 0.12) * v, ridge - (ridge - ze) * v - sg * (1 - v * 0.5)
                        pts += [M @ Vector((x, s * (y + 0.45 * th), z + 0.55 * th + 0.1 * ((i * 7 + j * 3) % 3 - 1) * (v > v0))), M @ Vector((x, s * y, z - 0.1))]
                hull(('strzecha', 'strzecha2', 'strzecha')[(i + j * 2) % 3], pts)
    for i in range(7):
        x = -hx - 1.25 + (2 * hx + 2.5) * i / 7
        x1 = x + (2 * hx + 2.5) / 7
        sg = lambda q: 0.35 * (1 - (q / (hx + 1.3)) ** 2)
        cylbeam('siano2' if i % 2 else 'strzecha2', M @ Vector((x, 0, ridge + 0.42 - sg(x))), M @ Vector((x1, 0, ridge + 0.42 - sg(x1))), 0.52, 7)
    for i in range(3):
        x = -3.0 + 3.0 * i
        for s in (-1, 1):
            beam('drewno', M @ Vector((x, -s * 0.28, ridge + 0.8)), M @ Vector((x, s * 1.15, ridge - 0.25)), 0.15)
    for s in (-1, 1):                                 # barge boards on the gables
        for t in (-1, 1):
            beam('drewno', M @ Vector((s * (hx + 1.12), 0, ridge - 0.1)), M @ Vector((s * (hx + 1.12), t * (ye - 0.1), ze - 0.05)), 0.24, 0.5)


def hen(x, y, rot, m, z=KT):
    M = mtx((x, y, z), (0, 0, rot))
    hull(m, [M @ Vector(p) for p in ((-0.55, 0, 0.75), (-0.3, 0.28, 0.5), (-0.3, -0.28, 0.5), (0.25, 0.26, 0.5), (0.25, -0.26, 0.5), (0, 0.2, 0.28), (0, -0.2, 0.28),
                                     (0.42, 0, 0.75), (-0.1, 0, 0.86))])
    hull(m, [M @ Vector(p) for p in ((0.3, 0.12, 0.65), (0.3, -0.12, 0.65), (0.42, 0.1, 1.05), (0.42, -0.1, 1.05), (0.62, 0.0, 1.12), (0.6, 0, 0.92), (0.45, 0, 1.2))])
    hull(m, [M @ Vector(p) for p in ((-0.45, 0.1, 0.72), (-0.45, -0.1, 0.72), (-0.85, 0, 1.15), (-0.7, 0, 0.7), (-0.6, 0, 1.05))])
    hull('zboze', [M @ Vector(p) for p in ((0.58, 0.05, 1.0), (0.58, -0.05, 1.0), (0.78, 0, 0.98), (0.6, 0, 1.08))])
    hull('grzebien', [M @ Vector(p) for p in ((0.4, 0.03, 1.15), (0.4, -0.03, 1.15), (0.6, 0, 1.12), (0.48, 0, 1.34), (0.58, 0, 1.28))])
    for s in (-1, 1):
        beam('zboze', M @ Vector((0.03, s * 0.12, 0.35)), M @ Vector((0.06, s * 0.13, -0.02)), 0.07)


def apple_tree(x, y, s, seed):
    rr = random.Random(seed)
    z = ground(x, y)
    p = [Vector((x, y, z - 0.5)), Vector((x + 0.35 * s, y - 0.2 * s, z + 2.2 * s)), Vector((x + 0.1 * s, y + 0.2 * s, z + 4.4 * s))]
    cylbeam('kora', p[0], p[1], 0.75 * s, 7, 0.5 * s)
    cylbeam('kora', p[1] - Vector((0, 0, 0.1)), p[2], 0.52 * s, 7, 0.4 * s)
    for k in range(4):
        a = 2 * math.pi * k / 4 + 0.4
        cylbeam('kora', p[0] + Vector((math.cos(a) * 1.3 * s, math.sin(a) * 1.3 * s, 0.35)), p[0] + Vector((0, 0, 1.3 * s)), 0.2 * s, 5, 0.4 * s)
    solid_cyl(x + 0.15 * s, y, 0.75 * s, z - 0.5, z + 4.4 * s)
    tops = []
    for k in range(6):
        a = 2 * math.pi * k / 6 + rr.uniform(-0.3, 0.3)
        q = p[2] + Vector((math.cos(a) * rr.uniform(1.8, 2.5) * s, math.sin(a) * rr.uniform(1.8, 2.5) * s, rr.uniform(0.7, 2.0) * s))
        cylbeam('kora', p[2] - Vector((0, 0, 0.3)), q, 0.3 * s, 5, 0.16 * s)
        tops.append(q + Vector((0, 0, 0.6 * s)))
    tops.append(p[2] + Vector((0, 0, 3.0 * s)))
    for k, q in enumerate(tops):
        r = rr.uniform(1.65, 2.1) * s
        rock('lisc' if k % 2 else 'lisc2', q, (r, r, r * 0.8), seed * 10 + k, 22)
        for j in range(2):                            # apples half in the leaves
            a, b_ = rr.uniform(0, 6.28), rr.uniform(-0.75, 0.05)
            v = Vector((math.cos(a) * math.cos(b_), math.sin(a) * math.cos(b_), math.sin(b_) * 0.8)) * r * 0.7
            rock('jablko', q + v, (0.28, 0.28, 0.28), seed * 50 + k * 5 + j, 8)


SHORT = 0.9                  # the step of the wheat's short rows


def wheat_patch(x0, x1, y0, y1, seed):
    """A strip of ripe wheat: rows of clumps, their long thin ears bent one way, and between them shorter, denser rows of
    single stalks, on tilled soil the sheet draws."""
    def ear(top, tip, w_, full):
        ax = (tip - top).normalized()
        u = ax.cross(Vector((0, 0, 1))).normalized() * w_
        w = u.cross(ax).normalized() * w_
        if full:                                      # a slim spindle, seven times as long as broad: no lozenge
            mid = top.lerp(tip, 0.36)
            shell('zboze', (mid + u * 1.15 - w * 0.6, mid + w * 1.2, mid - u * 1.15 - w * 0.6, top - ax * 0.15, tip),
                  ((0, 1, 4), (1, 2, 4), (2, 0, 4), (1, 0, 3), (2, 1, 3), (0, 2, 3)))
            return
        mid = top - ax * 0.1
        shell('zboze', (mid + u * 1.15 - w * 0.6, mid + w * 1.2, mid - u * 1.15 - w * 0.6, tip), ((0, 1, 3), (1, 2, 3), (2, 0, 3), (2, 1, 0)))
    rr = random.Random(seed)
    y = y0
    while y < y1:
        x = x0 + rr.uniform(0, 0.5)
        while x < x1:
            px, py = x + rr.uniform(-0.2, 0.2), y + rr.uniform(-0.15, 0.15)
            if field(px, py) > 0.35:
                z = ground(px, py)
                for j in range(3):                    # three stalks, each a blade with its bent ear
                    a = 2 * math.pi * j / 3 + rr.uniform(-0.6, 0.6)
                    h = rr.uniform(2.1, 2.9)
                    foot = Vector((px + 0.12 * math.cos(a), py + 0.12 * math.sin(a), z - 0.3))
                    top = Vector((px + 0.55 * math.cos(a) + 0.15, py + 0.55 * math.sin(a), z + h * 0.74))
                    sd = Vector((-math.sin(a), math.cos(a), 0)) * 0.1
                    out_ = Vector((math.cos(a), math.sin(a), 0)) * 0.003
                    straw = 'siano' if (j + int(px * 3)) % 3 else 'siano2'
                    shell(straw, (foot - sd + out_, foot + sd + out_, top), ((0, 1, 2),), out_)
                    shell(straw, (foot - sd - out_, foot + sd - out_, top), ((0, 1, 2),), -out_)
                    ear(top, top + Vector((0.4 + 0.26 * math.cos(a), 0.26 * math.sin(a), h * 0.33)), 0.08, True)
            x += 1.75
        x = x0 + rr.uniform(0, 0.4)
        while x < x1:                                 # the short row between
            px, py = x + rr.uniform(-0.15, 0.15), y + 0.87 + rr.uniform(-0.2, 0.2)
            if field(px, py) > 0.35:
                z, a, h = ground(px, py), rr.uniform(0, 6.28), rr.uniform(1.4, 1.9)
                foot = Vector((px, py, z - 0.3))
                top = foot + Vector((0.2 * math.cos(a) + 0.12, 0.2 * math.sin(a), 0.3 + h * 0.72))
                for sg in (-1, 1):
                    shell('siano2', (foot - Vector((0.13, 0, 0)), foot + Vector((0.13, 0, 0)), top), ((0, 1, 2),), Vector((0, sg * 0.003, 0)))
                ear(top, top + Vector((0.3 + 0.18 * math.cos(a), 0.18 * math.sin(a), h * 0.4)), 0.062, False)
            x += SHORT
        y += 1.75


def props():
    rr = random.Random(31)
    gy = KT
    # the cart on the turning place, back to the granary, its shafts towards the gate
    cart((8.6, -14.6, gy), math.radians(-52))
    granary((19.2, -6.0, gy), math.radians(-24))
    # flour by the mill's door: a stack on a pallet, two open sacks of grain before it
    for k in range(4):
        boxr('deski2' if k % 2 else 'deski', 4.0 + k * 0.95, 4.85 + k * 0.95, -8.6, -5.9, gy + 0.18, gy + 0.36)
    for y in (-8.3, -7.2, -6.2):
        boxr('drewno', 3.95, 7.75, y - 0.17, y + 0.17, gy - 0.1, gy + 0.2)
    for p, r, m in (((4.9, -8.0, 0.36), 1.5, 'worek'), ((6.2, -8.0, 0.36), 1.62, 'worek2'), ((4.95, -6.6, 0.36), 1.5, 'worek2'), ((6.6, -6.5, 0.36), 1.6, 'worek'),
                    ((5.5, -7.9, 1.32), 1.45, 'worek'), ((5.6, -6.6, 1.32), 1.7, 'worek'), ((5.5, -7.2, 2.08), 0.2, 'worek2')):
        sack((p[0], p[1], gy + p[2]), 0.98, r, True, m)
    sack((3.6, -9.6, gy), 0.95, 0.2, False, 'worek2', True)
    sack((5.1, -9.9, gy), 0.85, 1.1, False, 'worek', True)
    # the wooden scoop in the first of them
    beam('deski3', (3.75, -9.65, gy + 1.65), (4.55, -9.35, gy + 2.65), 0.13)
    solid_box((0, 0, 0), (3.9, 7.8), (-8.7, -5.8), (gy - 0.5, gy + 3.1))
    for x, y in ((3.6, -9.6), (5.1, -9.9)):
        solid_cyl(x, y, 0.8, gy - 0.5, gy + 1.8)
    solid_box((-8.2, -11.7, 0), (-1.6, 1.6), (-1.8, 1.8), (gy - 0.5, gy + 1.45))
    solid_cyl(-12.5, -6.8, 1.65, gy - 0.5, gy + 1.15)
    solid_box((-7.0, 0.2, 0), (-0.9, 0.9), (-1.6, 1.6), (gy - 0.5, gy + 3.0))
    for x, y in ((-4.6, -7.9), (-6.3, -7.2), (-5.3, -9.5)):
        solid_cyl(x, y, 0.8, gy - 0.5, gy + 1.9)
    solid_cyl(14.0, 2.4, 1.9, gy - 0.5, gy + 3.2)
    solid_cyl(-14.1, 1.8, 1.5, gy - 0.5, gy + 3.2)
    solid_cyl(21.4, -15.3, 1.5, gy - 0.5, gy + 1.3)
    solid_box((0, 13.2, 0), (-1.8, 1.8), (-1.9, 1.7), (ground(0, 13.2) - 0.5, ground(0, 13.2) + 3.6))
    # millstones: one on a low trestle, being dressed (hammer and pick on it), a worn pair stacked, one against the wall
    for s in (-1, 1):
        beam('drewno', (-8.2 + s * 0.95, -13.4, gy + 0.55), (-8.2 + s * 0.95, -10.0, gy + 0.55), 0.5)
        for y in (-13.0, -10.4):
            box('drewno', (-8.2 + s * 0.95, y, gy + 0.12), (0.7, 0.6, 0.6))
    millstone(mtx((-8.2, -11.7, gy + 0.8), (0, 0, 0.3)), 1.85, 0.6)
    beam('deski3', (-8.0, -12.6, gy + 1.5), (-7.0, -11.3, gy + 1.5), 0.16)
    box('metal', (-7.05, -11.35, gy + 1.54), (0.3, 0.75, 0.24), (0, 0, 0.6))
    millstone(mtx((-12.6, -6.8, gy - 0.05), (0.0, 0.0, 0.2)), 1.75, 0.6, 'k_mid', False)
    millstone(mtx((-12.45, -6.7, gy + 0.55), (0.0, 0.0, 1.2)), 1.6, 0.55, 'k_light')
    # (leaning: its foot on the ground 1.0 before the wall, its upper edge on the stones)
    ap = (BR + 0.45) * math.cos(math.pi / 8) + 0.25
    ML = mtx((-ap - 1.02, 0.2, gy + 1.62)) @ Euler((0, math.radians(-68), 0), 'XYZ').to_matrix().to_4x4() @ Matrix.Rotation(0.4, 4, 'Z')
    millstone(ML, 1.72, 0.5, 'k_cieply')
    # grain: sheaves standing together by the granary and behind the mill, a heap on a sailcloth with a wooden shovel
    for k, (x, y) in enumerate(((13.0, 1.6), (14.4, 2.9), (12.8, 3.6), (15.4, 1.6))):
        sheaf(x, y, ground(x, y), 1.15, rr, (rr.uniform(-0.1, 0.1), rr.uniform(-0.1, 0.1)))
    for k, (x, y) in enumerate(((-13.6, 1.4), (-14.8, 2.6), (-13.3, 3.3), (-14.7, 0.1))):
        sheaf(x, y, ground(x, y), 1.15, rr, (rr.uniform(-0.1, 0.1), rr.uniform(-0.1, 0.1)))
    hx, hy = 21.4, -15.3
    hull('plotno3', [(hx + 3.1 * math.cos(t) * (1 + 0.1 * math.sin(5 * t)), hy + 2.5 * math.sin(t), gy + 0.1) for t in [2 * math.pi * k / 12 for k in range(12)]] +
         [(hx + 3.0 * math.cos(t), hy + 2.4 * math.sin(t), gy - 0.2) for t in [2 * math.pi * k / 12 for k in range(12)]])
    pts = [(hx, hy, gy + 1.75), (hx + 0.35, hy + 0.2, gy + 1.65)]
    for f, zz in ((1.0, 0.1), (0.72, 0.65), (0.36, 1.35)):
        pts += [(hx + 2.35 * f * math.cos(t + f) * rr.uniform(0.94, 1.05), hy + 1.9 * f * math.sin(t + f) * rr.uniform(0.94, 1.05), gy + zz) for t in [2 * math.pi * k / 11 for k in range(11)]]
    hull('zboze', pts)
    beam('deski3', (hx - 1.0, hy - 0.6, gy + 0.75), (hx - 2.6, hy - 1.9, gy + 3.6), 0.17)
    hull('deski3', [(hx - 0.55, hy + 0.0, gy + 0.55), (hx - 0.3, hy - 0.55, gy + 0.5), (hx - 0.85, hy - 0.15, gy + 1.15), (hx - 0.5, hy - 0.8, gy + 1.1), (hx - 1.1, hy - 0.62, gy + 1.0)])
    # barrels and a bushel under the hood's side, a bench by the wall
    barrel((-4.6, -7.9, gy))
    barrel((-6.3, -7.2, gy), 'deski2', 'zboze')
    barrel((-5.3, -9.5, gy), 'deski2')
    # an apple tree behind the west fence corner, a smaller one by the granary
    apple_tree(-13.0, 9.2, 1.25, 7)
    apple_tree(26.2, 1.2, 1.0, 9)
    # hens after the spilled grain
    for x, y, r, m in ((16.6, -14.6, 0.4, 'kura'), (17.4, -16.6, 1.6, 'kura2'), (14.9, -17.2, 2.7, 'kura')):
        hen(x, y, r, m)
    for k in range(9):
        x, y = 17.6 + rr.uniform(-1.6, 1.4), -15.3 + rr.uniform(-1.6, 1.4)
        rock('zboze', (x, y, gy + 0.02), (0.22, 0.2, 0.09), 900 + k, 6)
    # flat stones from the door to the gate and over to the granary's steps
    for k in range(9):
        p, d = path_at(3.6 + k * 1.75)
        n = Vector((-d.y, d.x))
        for s in (-1, 1):
            q = p + n * (s * 0.95 + rr.uniform(-0.2, 0.2)) + d * (0.4 * s)
            slabstone((q.x, q.y, gy), rr.uniform(0.72, 0.92), rr)
    for k in range(2):
        slabstone((11.4 + k * 1.95, -12.1 - 0.12 * k, gy), rr.uniform(0.65, 0.85), rr)
    # the foot of the way: a lantern post either side, a milestone with an ear of wheat cut in it
    p, d = path_at(S_END + 3.0)
    n = Vector((-d.y, d.x))
    for s in (-1, 1):
        q = p + n * s * (PW + 1.2)
        z = ground(q.x, q.y)
        solid_cyl(q.x, q.y, 0.6, z - 0.5, z + 6.5)
        rock('k_mid', (q.x, q.y, z + 0.15), (0.95, 0.85, 0.6), 340 + s, 11, 0.6)
        beam('drewno', (q.x, q.y, z - 1.0), (q.x, q.y, z + 4.9), 0.55)
        box('deski', (q.x, q.y, z + 4.98), (0.95, 0.95, 0.22))
        lantern((q.x, q.y, z + 5.65), 0.82, True, 320)
        tuft(q.x + 0.9, q.y - 0.5, rr)
    p, d = path_at(PATH_L[-1] - 1.0)
    n = Vector((-d.y, d.x))
    q = p - n * (PW + 1.9)
    waystone(q, math.atan2(-d.y, -d.x) + math.radians(200))
    # wheat on the bank west and east of the path, corn poppies in it
    for k, f in enumerate(FIELDS):
        wheat_patch(*f, 5 + k)
    # rocks and tufts on the bank, flowers
    for k in range(11):
        a = rr.uniform(0, 2 * math.pi)
        x, y = yard_edge(a, -rr.uniform(3, 10))
        if path_near(x, y)[0] < PW + 2.5 or y < -14:
            continue
        s = rr.uniform(0.7, 1.7)
        zz = ground(x, y)
        rock('k_mid' if k % 2 else 'k_dark', (x, y, zz + 0.1), (s * 1.3, s, s * 0.75), 700 + k, 12, 0.4)
        tuft(x + s * 1.2, y, rr)
    for k in range(24):
        a = rr.uniform(0, 2 * math.pi)
        x, y = yard_edge(a, rr.uniform(-9, 0.6))
        if path_near(x, y)[0] < PW + 1.5 or worn(x, y) > -0.6:
            continue
        tuft(x, y, rr, h=1.2)
        if k % 2:
            zz = ground(x, y)
            for j in range(2):
                b_ = rr.uniform(0, 6.28)
                rock('kwiat' if k % 4 == 1 else 'kwiat_c', (x + 0.4 * math.cos(b_), y + 0.4 * math.sin(b_), zz + rr.uniform(0.75, 1.0)), (0.2, 0.2, 0.14), 990 + k * 3 + j, 5)
                beam('trawa3', (x + 0.1 * math.cos(b_), y + 0.1 * math.sin(b_), zz - 0.1), (x + 0.4 * math.cos(b_), y + 0.4 * math.sin(b_), zz + 0.8), 0.07)


def waystone(q, rot):
    """A standing stone at the meadow's end of the path: an ear of wheat cut in its face, gilded once."""
    z = ground(q.x, q.y)
    solid_box((q.x, q.y, rot + math.pi / 2), (-1.15, 1.15), (-0.5, 0.5), (z - 0.5, z + 3.8))
    M = mtx((q.x, q.y, z), (0.05, 0, rot + math.pi / 2))
    hull('k_light', [M @ Vector(p) for p in ((-1.15, -0.45, -1), (1.15, -0.45, -1), (-1.15, 0.5, -1), (1.15, 0.5, -1), (-1.05, -0.4, 2.9), (1.0, -0.4, 3.1), (-0.95, 0.4, 2.9),
                                             (0.9, 0.4, 3.1), (-0.45, -0.32, 3.75), (0.35, -0.32, 3.85), (-0.4, 0.3, 3.7), (0.3, 0.3, 3.8))])
    y = -0.44
    for a, b_ in (((-0.12, 0.55), (0.02, 1.4)), ((0.02, 1.4), (0.05, 3.2))):
        beam('zloto', M @ Vector((a[0], y, a[1])), M @ Vector((b_[0], y, b_[1])), 0.1)
    for k in range(4):
        for s in (-1, 1):
            zz = 1.55 + k * 0.4
            hull('zloto', [M @ Vector(p) for p in ((0.03, y - 0.05, zz), (0.03, y + 0.06, zz), (0.03 + s * 0.42, y, zz + 0.32), (0.03 + s * 0.3, y, zz + 0.52), (0.03 + s * 0.08, y, zz + 0.3))])
    hull('trawa2', [M @ Vector(p) for p in ((-1.12, -0.44, 2.75), (-1.12, 0.45, 2.6), (-0.5, -0.4, 3.72), (-0.45, 0.36, 3.7), (0.36, 0.34, 3.8), (0.3, -0.2, 3.92), (-0.4, 0, 3.95), (-0.95, 0, 3.15))])


# ---------------------------------------------------------------- render-only context
CTXBM = {}


def road_dist(x, y):
    return abs(y + 107 - 0.1 * x)


def context_scene():
    global BM
    keep = BM
    BM = CTXBM
    rr = random.Random(7)
    boxr('c_grass2', -3000, 3000, -3000, 3000, -4.0, -3.3)
    q = bm('c_grass')                                  # the meadow round the place as the game has it, level farther off
    xs = [-3000, -300, -120] + list(range(-64, 65, 4)) + [120, 300, 3000]
    ys = [-3000, -300, -160] + list(range(-100, 61, 4)) + [120, 300, 3000]
    vs = {}
    for x in xs:
        for y in ys:
            far = max(abs(x) - 64, y - 60, -100 - y, 0)
            z = natural(x, y)
            z += (1.0 - z) * smooth(far / 200)
            vs[x, y] = q.verts.new((x, y, z - 0.1 if yard_d(x, y) < BANK - 1.5 or path_near(x, y)[0] < 5 else z))
            if yard_d(x, y) < BANK - 8:
                vs[x, y].co.z = min(z, ground(x, y)) - 1.5
    for x, x1 in zip(xs, xs[1:]):
        for y, y1 in zip(ys, ys[1:]):
            q.faces.new((vs[x, y], vs[x1, y], vs[x1, y1], vs[x, y1]))
    for k in range(40):                                # the trodden way on to the merchant road, and the road
        y0, y1 = -52 - k * 1.4, -52 - (k + 1) * 1.4
        x0, x1 = -4.6 + 4 * math.sin(k * 0.09), -4.6 + 4 * math.sin((k + 1) * 0.09)
        f = [q2 for q2 in ((x0 - 2, y0), (x0 + 2, y0), (x1 + 2, y1), (x1 - 2, y1))]
        b = bm('c_ground')
        b.faces.new([b.verts.new((x, y, natural(x, y) + 0.12)) for x, y in f])
    for k in range(-40, 40):
        b = bm('c_road')
        b.faces.new([b.verts.new((x, y, max(natural(x, y), natural(x, y + 6)) + 0.1)) for x, y in ((k * 8, -113 + k * 0.8), (k * 8 + 8, -112.2 + k * 0.8), (k * 8 + 8, -99.2 + k * 0.8), (k * 8, -100 + k * 0.8))])
    # trees: oaks (lumpy crowns) and birches, kept off the road and the knoll
    placed = 0
    for k in range(400):
        if placed > 46:
            break
        x, y = rr.uniform(-260, 260), rr.uniform(-160, 260)
        if math.hypot(x, y) < 62 or road_dist(x, y) < 12:
            continue
        if abs(x - (-14 + (y + 90) * 0.1)) < 40 and y < 0:     # keep the view from the road open
            continue
        s = rr.uniform(0.8, 1.4)
        if k % 3:
            cyl('c_trunk', (x, y, natural(x, y) - 0.5), 0.8 * s, 6 * s, 6, 0.5 * s)
            for j in range(4):
                rock('c_oak' if j % 2 else 'c_oak2', (x + rr.uniform(-2.5, 2.5) * s, y + rr.uniform(-2.5, 2.5) * s,
                                                      (8 + rr.uniform(0, 3)) * s + 1), (4.5 * s, 4.5 * s, 3.6 * s), 3000 + k * 7 + j, 10)
        else:
            cyl('c_bark', (x, y, natural(x, y) - 0.5), 0.4 * s, 9 * s, 5, 0.25 * s)
            for j in range(3):
                rock('c_birch', (x + rr.uniform(-1, 1) * s, y + rr.uniform(-1, 1) * s, (6.5 + j * 2.2) * s + 1),
                     (2.6 * s, 2.6 * s, 2.4 * s), 5000 + k * 5 + j, 9)
        placed += 1
    # rolling hills and far snowy mountains
    for k in range(12):
        x = -500 + k * 90 + rr.uniform(-20, 20)
        rock('c_grass', (x, 330 + rr.uniform(-40, 40), -6), (rr.uniform(70, 110), 60, rr.uniform(18, 34)), 7000 + k, 10, 0.1)
    for k in range(13):
        x = -1000 + k * 160 + rr.uniform(-60, 60)
        y = 1150 + rr.uniform(-80, 220)
        h = rr.choice((0.6, 0.75, 0.9, 1.05)) * rr.uniform(150, 200)
        w = h * rr.uniform(0.75, 1.0)
        cyl('c_far' if k % 2 else 'c_far2', (x, y, -1), w, h, 6, 0.0, (0, 0, k * 0.4))
        cyl('c_snow', (x, y, h * 0.7 - 1), w * 0.3 * 1.03, h * 0.3 + 0.5, 6, 0.0, (0, 0, k * 0.4))
    # players, 5 studs, for the scale
    for fx, fy in ((-4.9, -43.0), (-1.6, -14.5), (12.6, -17.6)):
        fz = ground(fx, fy)
        for x0, x1, z0, z1 in ((-0.55, -0.05, 0, 2.0), (0.05, 0.55, 0, 2.0), (-0.62, 0.62, 2.0, 3.9), (-1.05, -0.66, 1.9, 3.9), (0.66, 1.05, 1.9, 3.9), (-0.42, 0.42, 4.0, 5.0)):
            boxr('c_red', fx + x0, fx + x1, fy - 0.33, fy + 0.33, fz + z0, fz + z1)
    BM = keep


# ---------------------------------------------------------------- materials, objects, export, render
def material(name, hexc):
    m = bpy.data.materials.get(name)
    if m:
        return m
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    p = m.node_tree.nodes.get('Principled BSDF')
    c = lin(hexc)
    p.inputs['Base Color'].default_value = (*c, 1)
    p.inputs['Roughness'].default_value = ROUGH.get(name, 0.88)
    if name == 'metal':
        p.inputs['Metallic'].default_value = 0.6
    if name in EMIT:
        p.inputs['Emission Color'].default_value = (*c, 1)
        p.inputs['Emission Strength'].default_value = EMIT[name]
    return m


def build_objects(store, prefix, pal, coll, origin=None):
    objs = []
    for mname, b in sorted(store.items()):
        bmesh.ops.remove_doubles(b, verts=b.verts, dist=1e-4)
        me = bpy.data.meshes.new(prefix + mname)
        b.to_mesh(me)
        b.free()
        me.materials.append(material(mname, pal[mname]))
        ob = bpy.data.objects.new(prefix + mname, me)
        if origin is not None:
            ob.location = origin
        coll.objects.link(ob)
        objs.append(ob)
    return objs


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
    stops = [(0.0, '#C98A6A'), (0.05, '#9C8AA0'), (0.16, '#4E5B86'), (0.4, '#2A3560'), (1.0, '#141B33')]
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
    sc.view_settings.exposure = 0.75
    setup_world()
    sun = bpy.data.objects.new('sun', bpy.data.lights.new('sun', 'SUN'))
    sun.data.energy = 2.6
    sun.data.color = (1.0, 0.58, 0.38)
    sun.data.angle = 0.05
    sun.rotation_euler = Euler((math.radians(74), 0, math.radians(-50)), 'XYZ')
    sc.collection.objects.link(sun)
    fill = bpy.data.objects.new('fill', bpy.data.lights.new('fill', 'SUN'))
    fill.data.energy = 0.9
    fill.data.color = (0.55, 0.65, 1.0)
    fill.rotation_euler = Euler((math.radians(40), 0, math.radians(140)), 'XYZ')
    sc.collection.objects.link(fill)
    for i, (p, wgt, rad) in enumerate(LIGHTS):
        L = bpy.data.lights.new('pt%d' % i, 'POINT')
        L.energy = wgt
        L.color = (1.0, 0.66, 0.34)
        L.shadow_soft_size = 0.5
        o = bpy.data.objects.new('pt%d' % i, L)
        o.location = p
        sc.collection.objects.link(o)
    cam = bpy.data.objects.new('cam', bpy.data.cameras.new('cam'))
    sc.collection.objects.link(cam)
    sc.camera = cam
    shots = [
        ((-20.0, -92.0, 9.0), (2.0, -8.0, 17.5), 33),       # (1) from the meadow, before the path's foot
        ((-14.5, -24.0, 13.2), (7.0, -8.5, 9.8), 17),       # (2) the yard
        ((30.5, -24.0, 13.5), (5.0, -6.0, 13.0), 18),       # (3) the granary, the heap of grain, the mill
        ((52.0, -62.0, 50.0), (3.0, -10.0, 13.0), 28),      # (4) from above
    ]
    only = [int(c) for c in arg('--shots', '1234')]
    for i, (loc, tgt, lens) in enumerate(shots, 1):
        if i not in only:
            continue
        cam.location = loc
        look_at(cam, tgt)
        cam.data.lens = lens
        cam.data.clip_end = 4000
        sc.render.filepath = os.path.join(arg('--out', HERE), '%s_%d.png' % (VER, i))
        bpy.ops.render.render(write_still=True)
        print('RENDER', sc.render.filepath)


def build_scene():
    land()
    steps()
    fence()
    stone_base()
    door()
    gallery()
    smock()
    cap()
    props()
    sails()


def main():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    build_scene()
    sc = bpy.context.scene
    model = bpy.data.collections.new('wiatrak')
    sc.collection.children.link(model)
    objs = build_objects(BM, 'wiatrak_', PAL, model)
    sobjs = build_objects(SAILS, 'wiatrak_skrzydla_', PAL, model, origin=(0, HUB_Y, HUB_Z))
    allo = objs + sobjs
    bpy.context.view_layer.update()
    n, ns = tris(allo), tris(sobjs)
    zs = [(o.matrix_world @ v.co).z for o in allo for v in o.data.vertices]
    print('TRIS', n, 'SAILS', ns, 'HEIGHT', round(max(zs), 2), 'OBJECTS', len(allo),
          'MATERIALS', len({o.data.materials[0].name for o in allo}))
    for o in sorted(allo, key=lambda o: -tris([o]))[:12]:
        print('  ', o.name, tris([o]))
    for o in allo:
        o.select_set(True)
    bpy.context.view_layer.objects.active = allo[0]
    glb = os.path.join(arg('--out', HERE) if '--draft' in argv else HERE, VER + '.glb')
    bpy.ops.export_scene.gltf(filepath=glb, use_selection=True, export_yup=True, export_apply=True,
                              export_format='GLB', export_materials='EXPORT')
    print('GLB', glb, os.path.getsize(glb))
    if RENDER:
        context_scene()
        ctxc = bpy.data.collections.new('scena')
        sc.collection.children.link(ctxc)
        build_objects(CTXBM, 'ctx_', CTX, ctxc)
        render_all()

    print('LIGHTS', [(tuple(round(c, 1) for c in p), w) for p, w, r in LIGHTS])


if __name__ == '__main__':
    main()
