"""Hrimvald's barrow (bossy.kurhan-hrimvalda): the open-world arena of the world boss on the Frost Peaks.

From far away the place is one giant crown lying on the snow: its points are the backs of the empty thrones of the dead
giant kings. In the east the barrow itself: a cyclopean front whose round lid burst into two halves, the king-sized mouth
still rimmed with broken ice, and over it the highest throne. The king's frozen vassals kneel along every way in.

Units: 1 = 1 stud. Origin = the middle of the fight = game (498, 32, 346) (the spot moved by 8, -14
off the lake road), placement rot 108: the main way in (-Y) looks
down the lake road (west, a little south), the barrow (+Y) stands in the east. game x = 498 + 0.309 x + 0.951 y,
z = 346 + 0.951 x - 0.309 y. z 0 = the arena's floor.
Everything repeated is one mesh placed many times. The ground is not in the GLB: `ground()` is the terrain proposal
(teren_v3.csv, a relief grid), drawn here only for the renders.

    lune run teren.luau > teren.csv; python3 build.py [--ver v3] [--no-render] [--shots 12345678] [--res 50] [--samples 32]
        [--cam x,y,z,tx,ty,tz,lens] [--fig boss|tel|none]
"""
import csv
import math
import os
import random
import sys

import bpy
import bmesh  # after bpy (it registers bmesh)
import numpy as np
from mathutils import Euler, Matrix, Vector, noise

argv = sys.argv[1:]


def arg(name, default=None):
    return argv[argv.index(name) + 1] if name in argv else default


HERE = os.path.dirname(os.path.abspath(__file__))
VER = arg('--ver', 'v3')
OUT = arg('--out', HERE)
PRE = 'kurhan_'

# name: (hex, roughness, metallic, emission, Roblox material)
PAL = {
    'kam': ('#66728A', 0.9, 0, 0, 'Slate'),
    'kam_c': ('#434D62', 0.95, 0, 0, 'Slate'),
    'kam_j': ('#8290A8', 0.9, 0, 0, 'Slate'),
    'kam_k': ('#A9B8CE', 0.9, 0, 0, 'Slate'),
    'wneka': ('#10151F', 0.95, 0, 0, 'Slate'),
    'lod': ('#8CC4DE', 0.25, 0, 0, 'Ice'),
    'lod_c': ('#3E83AD', 0.25, 0, 0, 'Ice'),
    'blask': ('#5CCBFF', 0.9, 0, 2.2, 'Neon'),
    'blask_c': ('#2C8FD6', 0.9, 0, 0.9, 'Neon'),
    'snieg': ('#DCE5F0', 0.8, 0, 0, 'Snow'),
    'zbroja': ('#72869F', 0.6, 0.2, 0, 'Metal'),
    'zbroja_c': ('#50617F', 0.8, 0.1, 0, 'Slate'),
    'zloto': ('#D9A441', 0.38, 0.35, 0, 'Metal'),
    'zloto_c': ('#8A6428', 0.5, 0.35, 0, 'Metal'),
    'plyta': ('#303A49', 0.95, 0, 0, 'Slate'),
    'plyta_b': ('#3B4758', 0.95, 0, 0, 'Slate'),
    'fuga': ('#1B222D', 0.95, 0, 0, 'Slate'),
    'zelazo': ('#1E1E22', 0.6, 0.4, 0, 'CorrodedMetal'),
    'ogien': ('#FF7A18', 0.9, 0, 1.6, 'Neon'),
    'ogien_j': ('#FFC25C', 0.9, 0, 2.4, 'Neon'),
    # renders only
    'c_man': ('#8A5A3C', 0.8, 0, 0, ''),
    'c_man2': ('#7A8492', 0.6, 0, 0, ''),
    'c_man3': ('#4F6B4A', 0.8, 0, 0, ''),
    'c_skora': ('#D8A883', 0.8, 0, 0, ''),
    # Hrimvald as MonsterLooks and his portrait have him: blue-grey skin, dark furs, a white beard, ice on the shoulders
    'c_boss': ('#8FB4D2', 0.8, 0, 0, ''),
    'c_futro': ('#525A68', 0.95, 0, 0, ''),
    'c_pas': ('#5F7488', 0.9, 0, 0, ''),
    'c_broda': ('#E4F2FF', 0.9, 0, 0, ''),
    'c_lod': ('#5FA9DC', 0.3, 0, 0.15, ''),
    'c_oko': ('#BFF0FF', 0.4, 0, 3.0, ''),
    't_cios': ('#FF8A2A', 0.9, 0, 1.6, ''),
    't_mroz': ('#5FC4FF', 0.9, 0, 1.6, ''),
}
R = random.Random(100)
BM = {}
INST = {}
G = 'x'
XF = Matrix.Identity(4)
N3 = noise.noise


def lin(h):
    h = h.lstrip('#')
    c = [int(h[i:i + 2], 16) / 255 for i in (0, 2, 4)]
    return [v / 12.92 if v <= 0.04045 else ((v + 0.055) / 1.055) ** 2.4 for v in c]


# ---------------------------------------------------------------------------------------------- geometry helpers
def group(name, inst=None):
    """Start an object; inst = [((x, y, z), rot z in degrees, (sx, sy, sz))] or None = once, in place."""
    global G
    G = name
    BM[name] = {}
    INST[name] = inst


def tgt(m):
    return BM[G].setdefault(m, bmesh.new())


def faces(m, pts, fs):
    b = tgt(m)
    vs = [b.verts.new(XF @ Vector(p)) for p in pts]
    for f in fs:
        if len(set(f)) > 2:
            try:
                b.faces.new([vs[i] for i in f])
            except ValueError:
                pass


class place:
    def __init__(self, c=(0, 0, 0), rz=0.0, rx=0.0, ry=0.0, s=1.0):
        self.M = Matrix.Translation(Vector(c)) @ Euler([math.radians(a) for a in (rx, ry, rz)]).to_matrix().to_4x4() \
            @ Matrix.Scale(s, 4)

    def __enter__(self):
        global XF
        self.old = XF
        XF = XF @ self.M

    def __exit__(self, *a):
        global XF
        XF = self.old


def hull(m, pts):
    b = bmesh.new()
    vs = [b.verts.new(Vector(p)) for p in pts]
    r = bmesh.ops.convex_hull(b, input=vs)
    junk = list({g for g in r['geom_interior'] + r['geom_unused'] if isinstance(g, bmesh.types.BMVert)})
    if junk:
        bmesh.ops.delete(b, geom=junk, context='VERTS')
    bmesh.ops.dissolve_limit(b, angle_limit=0.02, verts=b.verts, edges=b.edges)
    bmesh.ops.recalc_face_normals(b, faces=b.faces)
    b.verts.index_update()
    faces(m, [v.co for v in b.verts], [[v.index for v in f.verts] for f in b.faces])
    b.free()


def box(m, c, s, rot=(0, 0, 0)):
    with place(c, rx=rot[0], ry=rot[1], rz=rot[2]):
        hull(m, [(x * s[0] / 2, y * s[1] / 2, z * s[2] / 2) for x in (-1, 1) for y in (-1, 1) for z in (-1, 1)])


def cyl(m, c, r, h, n=8, r2=None, rot=(0, 0, 0)):
    r2 = r if r2 is None else r2
    pts = []
    for i in range(n):
        a = 2 * math.pi * (i + 0.5) / n
        pts.append((r * math.cos(a), r * math.sin(a), 0))
        pts.append((r2 * math.cos(a), r2 * math.sin(a), h))
    with place(c, rx=rot[0], ry=rot[1], rz=rot[2]):
        hull(m, pts)


def limb(m, a, b, r1, r2, n=6):
    a, b = Vector(a), Vector(b)
    d = b - a
    M = Matrix.Translation(a) @ d.to_track_quat('Z', 'Y').to_matrix().to_4x4()
    pts = []
    for i in range(n):
        an = 2 * math.pi * i / n
        pts.append(M @ Vector((r1 * math.cos(an), r1 * math.sin(an), 0)))
        pts.append(M @ Vector((r2 * math.cos(an), r2 * math.sin(an), d.length)))
    hull(m, pts)


def tube(m, path, radii, n=8, up=(0, 1, 0), flat=1.0, cap=True, tip=False, mats=None):
    """Swept tube; `up` = fixed binormal hint, flat = width along it relative to the radius across."""
    P = [Vector(p) for p in path]
    rings = []
    for i, p in enumerate(P):
        t = (P[min(i + 1, len(P) - 1)] - P[max(i - 1, 0)]).normalized()
        bi = Vector(up)
        bi = (bi - t * bi.dot(t)).normalized()
        nn = bi.cross(t).normalized()
        rings.append([p + nn * radii[i] * math.cos(2 * math.pi * k / n) + bi * radii[i] * flat *
                      math.sin(2 * math.pi * k / n) for k in range(n)])
    last = len(P) - 1
    for i in range(last):
        mm = mats(i) if mats else m
        if tip and i == last - 1:
            faces(mm, rings[i] + [P[-1]], [(k, (k + 1) % n, n) for k in range(n)])
        else:
            faces(mm, rings[i] + rings[i + 1], [(k, (k + 1) % n, (k + 1) % n + n, k + n) for k in range(n)])
    if cap:
        faces(mats(0) if mats else m, rings[0], [tuple(reversed(range(n)))])
        if not tip:
            faces(mats(last - 1) if mats else m, rings[-1], [tuple(range(n))])


def spline(ctrl, k=6):
    """Catmull-Rom through control points; returns points (any dimension)."""
    C = [np.array(c, float) for c in ctrl]
    C = [2 * C[0] - C[1]] + C + [2 * C[-1] - C[-2]]
    out = []
    for i in range(1, len(C) - 2):
        a, b, c, d = C[i - 1:i + 3]
        for j in range(k):
            t = j / k
            out.append(0.5 * (2 * b + (c - a) * t + (2 * a - 5 * b + 4 * c - d) * t * t +
                              (3 * b - a - 3 * c + d) * t ** 3))
    out.append(C[-2])
    return out


def spike(m, c, h, r, lean=(0, 0), n=5, seed=0, bottom=-0.6):
    """Faceted ice crystal: an irregular prism that narrows into a chisel point."""
    rr = random.Random(seed)
    pts = []
    a0 = rr.uniform(0, 6.28)
    k1 = rr.uniform(0.5, 0.66)
    for i in range(n):
        a = a0 + 2 * math.pi * (i + rr.uniform(-0.22, 0.22)) / n
        q = r * rr.uniform(0.85, 1.12)
        pts.append((c[0] + q * math.cos(a), c[1] + q * math.sin(a), c[2] + bottom))
        w = q * 0.74
        pts.append((c[0] + lean[0] * k1 + w * math.cos(a), c[1] + lean[1] * k1 + w * math.sin(a), c[2] + h * k1 * rr.uniform(0.86, 1.1)))
    pts.append((c[0] + lean[0], c[1] + lean[1], c[2] + h))
    hull(m, pts)


def rock(m, c, s, seed, n=12):
    rr = random.Random(seed)
    pts = []
    for i in range(n):
        z = -1 + 2 * (i + 0.5) / n
        a = i * 2.4 + rr.uniform(-0.4, 0.4)
        q = math.sqrt(1 - z * z)
        k = rr.uniform(0.8, 1.08)
        pts.append((c[0] + q * math.cos(a) * k * s[0], c[1] + q * math.sin(a) * k * s[1], c[2] + z * k * s[2]))
    hull(m, pts)

# ---------------------------------------------------------------------------------------------- stones
def stone(m, c, s, seed=0, ch=0.9, rot=(0, 0, 0), jit=0.35, taper=1.0):
    """A worn block: chamfered top edges, slightly crooked corners. c = the middle of its foot."""
    rr = random.Random(seed * 7 + 3)
    x, y, z = s[0] / 2, s[1] / 2, s[2]
    pts = []
    for sx in (-1, 1):
        for sy in (-1, 1):
            j = [rr.uniform(-jit, jit) for _ in range(5)]
            pts.append((sx * x + j[0], sy * y + j[1], 0))
            pts.append((sx * x * taper + j[2] * 0.5, sy * y * taper + j[3] * 0.5, z - ch + j[4]))
            pts.append((sx * (x * taper - ch), sy * (y * taper - ch), z + j[4]))
    with place(c, rx=rot[0], ry=rot[1], rz=rot[2]):
        hull(m, pts)


def icicle(m, c, L, r):
    x, y, z = c
    pts = [(x + r * math.cos(a), y + r * math.sin(a), z) for a in (0.4, 2.5, 4.6)] + [(x, y, z - L)]
    hull(m, pts)


def icicles(m, a, b, n, L, r, seed):
    rr = random.Random(seed)
    for i in range(n):
        t = (i + rr.uniform(0.15, 0.85)) / n
        icicle(m, [a[k] + (b[k] - a[k]) * t for k in range(3)], L * rr.uniform(0.35, 1.0), r * rr.uniform(0.7, 1.2))


def drift(m, c, s, seed):
    """A cap of snow: a low irregular dome on something flat (c = the middle of its foot)."""
    rr = random.Random(seed)
    pts = []
    for i in range(8):
        a = 2 * math.pi * i / 8 + rr.uniform(-0.2, 0.2)
        k = rr.uniform(0.85, 1.05)
        q = max(abs(math.cos(a)), abs(math.sin(a))) ** 0.6
        pts.append((c[0] + s[0] / 2 * math.cos(a) * k / q, c[1] + s[1] / 2 * math.sin(a) * k / q, c[2]))
        pts.append((c[0] + s[0] / 2 * math.cos(a) * k * 0.68 / q, c[1] + s[1] / 2 * math.sin(a) * k * 0.68 / q, c[2] + s[2] * rr.uniform(0.75, 1)))
    hull(m, pts)


def spire(m, x, y, z, w, d, h, top=0.0, lean=0.0, k=0.72):
    """One point of a throne's back: a slab that runs up into a chisel point."""
    pts = []
    for sy in (-1, 1):
        pts += [(x - w / 2, y + sy * d / 2, z), (x + w / 2, y + sy * d / 2, z), (x - w * 0.46 + lean * k, y + sy * d * 0.42, z + h * k),
                (x + w * 0.46 + lean * k, y + sy * d * 0.42, z + h * k), (x + lean + top, y + sy * d * 0.12, z + h)]
    hull(m, pts)


def ice_tip(x, y, z, w, d, h, lean=0.0, k=0.72, at=0.56):
    """Ice grown over the upper part of a spire (same numbers as the spire it covers)."""
    w2, l0 = w * (1 - 0.08 * at / k) + 1.0, lean * at
    pts = []
    for sy in (-1, 1):
        pts += [(x - w2 * 0.5 + l0, y + sy * d * 0.5, z + h * (at + 0.1)), (x + l0 - w2 * 0.2, y + sy * d * 0.52, z + h * at), (x + w2 * 0.5 + l0, y + sy * d * 0.5, z + h * (at + 0.05)),
                (x - w * 0.5 + lean * k, y + sy * d * 0.48, z + h * k), (x + w * 0.5 + lean * k, y + sy * d * 0.48, z + h * k), (x + lean, y + sy * d * 0.14, z + h * 1.05)]
    hull('lod', pts)


def mark(m, x, y, z, s, t=0.5):
    """The kings' sign: a crown of five strokes standing on a bent band."""
    for sx in (-1, 1):
        hull(m, [(x + sx * s * a, y + b * t, z + s * c) for b in (-1, 1) for a, c in ((0, -0.5), (0, -0.34), (0.52, -0.38), (0.52, -0.22))])
    for k in (-2, -1, 0, 1, 2):
        top, foot = 0.62 - 0.13 * abs(k), -0.26 + 0.055 * abs(k)
        w = 0.085 if k else 0.1
        hull(m, [(x + s * (k * 0.2 + a), y + b * t, z + s * (foot + 0.02)) for b in (-1, 1) for a in (-0.045, 0.045)] +
             [(x + s * (k * 0.25 + a), y + b * t, z + s * (foot + 0.62 * (top - foot))) for b in (-1, 1) for a in (-w, w)] +
             [(x + s * k * 0.285, y + b * t, z + s * top) for b in (-1, 1)])


def beast(m, m2, c, s, sx):
    """The head at the end of an armrest: a blunt ram of blocks looking to the front (-Y)."""
    with place(c, s=s):
        hull(m, [(a, b, z) for a, b, z in ((-3, 0, -3), (3, 0, -3), (-3.2, 0, 3.4), (3.2, 0, 3.4), (-2.6, -3.6, 3), (2.6, -3.6, 3), (-2.2, -4, -3), (2.2, -4, -3))])
        hull(m, [(a, b, z) for a, b, z in ((-2.4, -3, 1.6), (2.4, -3, 1.6), (-2.2, -3, -3), (2.2, -3, -3), (-1.5, -8, -0.6), (1.5, -8, -0.6), (-1.4, -7.8, -3.2), (1.4, -7.8, -3.2))])
        for k in (-1, 1):
            tube(m2, [(k * 2.4, -0.6, 2.6), (k * 5, 1.2, 4.2), (k * 6.4, -1.4, 1.4), (k * 5.6, -4.4, 0.2)], [1.5, 1.4, 1.0, 0], n=5, tip=True, cap=False)


# ---------------------------------------------------------------------------------------------- the kings' thrones
def polar(r, deg):
    """Point at `deg` degrees from the back (+Y), clockwise from above (+X = the right of one who looks at the barrow)."""
    a = math.radians(deg)
    return r * math.sin(a), r * math.cos(a)


RT = 109.0
def rt(s):
    """How far a throne's foot stands from the middle: the big ones a little farther, their footstools stay off the floor."""
    return RT + max(0, s - 1.1) * 45


THRONES = {             # angle: (mesh, scale)
    # one crown: a mirrored ring whose points rise from the main way in (93) over the sides (120, 136) to the king's (216)
    54: ('tron_b', 1.08), -54: ('tron_b', 1.08), 109: ('tron_a', 0.96), -109: ('tron_zlamany', 1.0), 144: ('tron_a', 0.74), -144: ('tron_a', 0.74),
}


def pillar(m, m2, x, y, w, d, h, seed, n=3, z0=0.0):
    """A pier of n crooked blocks."""
    z = z0
    for i in range(n):
        q = (h - z0) / n * (1.14 if i == 0 else 0.93)
        k = 1 - 0.035 * i
        stone(m if i % 2 == 0 else m2, (x + (i % 2) * 0.5, y, z), (w * k, d * k, q - 0.3), seed + i * 5, 0.8, jit=0.45)
        z += q


def flank(sx, seed):
    """The outer side of a throne, what one walks past at a side way in: a plinth, three ribs, two niches, a cornice with ice."""
    s = 1 if sx > 0 else -1
    X = lambda v: s * v
    stone('kam_c', (X(25.4), -1.5, -2), (8.4, 37, 9), seed + 40, 1.0)
    hull('kam_c', [(X(x), y, z) for x in (24, 26.5) for y in (-16, 15) for z in (6, 38)])
    ribs = (-16.4, -1.2, 14.6)
    for i, y in enumerate(ribs):
        stone('kam', (X(26.6), y, 6.6), (4.6, 4.2, 30), seed + 41 + i, 0.7, taper=0.94, jit=0.25)
    for a, b in zip(ribs, ribs[1:]):                   # pointed heads of the niches
        a, b = a + 2, b - 2
        for u, v in ((a, a + 5.2), (b, b - 5.2)):
            hull('kam', [(X(x), y, z) for x in (25, 28.2) for y, z in ((u, 37), (v, 37), (u, 28.5))])
        drift('snieg', (X(27.2), (a + b) / 2, 6.6), (4, b - a, 1.7), seed + 46)
    stone('kam_c', (X(26.6), -1, 36.2), (7.4, 38, 5.0), seed + 47, 1.0)      # the cornice
    drift('snieg', (X(27.4), -1, 41), (5, 34, 1.2), seed + 48)
    icicles('lod', (X(29.4), -18.5, 36.8), (X(29.4), 17, 36.8), 9, 11, 1.15, seed + 49)
    with place((X(26.7), 6.7, 20.5), rz=s * 90):
        mark('lod', 0, 0, 0, 10.5, 0.7)
    for dy, h, q in ((-1.8, 17, 2.0), (1.6, 11, 1.7), (3.6, 7, 1.2)):
        spike('lod', (X(26.9), -8.8 + dy, 7), h, q, (X(0.5), dy * 0.5), 5, seed + int(h))


def seat(kind, seed, ice=True):
    """The lower half all thrones share; the front is -Y, the origin the middle of the foot."""
    stone('kam_c', (0, -1, -3), (50, 42, 6.4), seed, 1.2)
    stone('kam_c', (0, -23, -3), (34, 12, 9.6), seed + 1, 1.0)                    # the footstool
    drift('snieg', (6, -23, 6.4), (18, 9, 1.3), seed)
    stone('kam', (0, 0, 3), (37, 32, 23), seed + 2, 1.0)                          # the seat's block
    hull('kam_c', [(x, -16.7, z) for x, z in ((-13, 6), (13, 6), (13, 21), (-13, 21))] + [(x, -15, z) for x, z in ((-14, 5), (14, 5), (14, 22), (-14, 22))])
    stone('kam', (0, -2, 25.6), (40, 36, 4.6), seed + 3, 0.9)                      # the slab one sits on
    drift('snieg', (3, 1, 30), (30, 24, 1.6), seed + 4)
    for sx in (-1, 1):
        pillar('kam', 'kam_c', sx * 21, -1, 9.4, 34, 43, seed + 5 + sx, 2, 3)            # arms
        stone('kam_c', (sx * 21, -3, 42.4), (11.5, 34, 5), seed + 7 + sx, 1.0)
        beast('kam', 'kam_c', (sx * 21, -19, 42.5), 1.35, sx)
        drift('snieg', (sx * 21, 0, 47.2), (9.6, 25, 1.7), seed + 9 + sx)
        icicles('lod', (sx * 16, -19.5, 43), (sx * 26, -19.5, 43), 3, 13, 1.1, seed + sx)
        flank(sx, seed)
    icicles('lod', (-17, -19.6, 26), (17, -19.6, 26), 6, 11, 1.1, seed + 20)
    for (x, y, h, r, lx, ly) in ((21, -23, 21, 4.0, 1, -3), (17.5, -26, 11, 2.6, -2, -2), (23.5, -20.5, 13, 2.8, 2, -2)) if ice else ():
        spike('lod', (x * (1 if seed % 2 else -1), y, -2), h, r, (lx * (1 if seed % 2 else -1), ly), 5, seed + int(h))


def behind(h):
    """The back of a throne, the first thing one sees from the road: a plinth, two ribs and a beam round one great sign of ice."""
    stone('kam_c', (0, 21, -2), (45, 9, 17), 61, 1.0)
    for x in (-17.4, 17.4):
        stone('kam_c', (x, 20.5, 14), (5, 6, h - 26), 63 + int(x), 0.8, taper=0.9)
    stone('kam_c', (0, 20.8, h - 12), (42, 8, 7), 64, 0.8)          # lies on the ribs' ends (nothing crosses)
    hull('kam_c', [(x, y, z) for y in (17, 19.6) for x in (-15.5, 15.5) for z in (14, h - 11)])
    with place((0, 20.0, (h + 1) / 2), rz=180):
        mark('lod', 0, 0, 0, 25, 1.0)
    icicles('lod', (-19, 23.6, h - 11.4), (19, 23.6, h - 11.4), 9, 11, 1.3, 70)
    drift('snieg', (0, 21, h - 5.4), (38, 7, 1.8), 66)
    drift('snieg', (-3, 22.5, 14.6), (38, 6, 1.6), 65)
    spike('lod', (-19, 25, -2), 25, 4.2, (-3, -1), 5, 66)


def flare(name):
    """The points of a crown open outwards: everything over the seat's back leans away from the ring's middle."""
    for b in BM[name].values():
        for v in b.verts:
            q = max(0, v.co.z - 66)
            v.co.y += 0.17 * q
            v.co.x *= 1 + 0.0042 * q


def cracked_pier(x, y, w, d, seed):
    """The outer pier of tron_a with its one great wound: the third block burst, its half lies at the foot."""
    stone('kam_c', (x, y, 0), (w, d, 19.4), seed, 0.8, jit=0.45)
    stone('kam', (x + 0.4, y, 19.7), (w, d, 13.5), seed + 5, 0.8, jit=0.45)
    a, b, c, e = x - w / 2, x + w / 2, y - d / 2, y + d / 2
    hull('kam_c', [(a, c, 33), (b, c, 33), (b, y - 2, 33), (a + 3.4, e, 33), (a, e, 33), (a, c, 53), (b - 3, c, 53), (b - 5, y - 4, 53), (a + 1, e - 3, 53), (a, e - 3, 53)])
    spike('lod', (x + 2.4, y + 4, 31), 17, 4.0, (1.5, 1.5), 5, 21)
    with place((x + 1.4, y + 0.8, 52.4), ry=5, rx=-4):
        stone('kam', (0, 0, 0), (w * 0.94, d * 0.94, 17), seed + 15, 0.8, jit=0.45)
    with place((x + 7.5, y + 9, 2.5), rx=24, ry=-17, rz=38):
        stone('kam', (0, 0, -4), (11, 9, 12), seed + 3, 1.0, jit=1.3)


def throne_a(name, inst, broken=False):
    group(name, inst)
    seat(name, 11 if not broken else 24)
    if broken:
        # snapped across: the stump of the back, its top lies behind it on the ground
        hull('kam', [(x, y, z) for y in (9, 19) for x, z in ((-20, 24), (20, 24), (-20, 70), (-13, 78), (-5, 66), (6, 60), (12, 50), (20, 47))])
        for sx, h in ((-1, 74), (1, 50)):
            hull('kam_c', [(sx * a, y, z) for a in (18, 25.5) for y in (6, 21) for z in (0, h if a < 20 else h - 7)])
        drift('snieg', (10, 14, 49), (16, 9, 2.4), 5)
        spike('lod', (13, 12, 44), 24, 4.4, (4, -3), 5, 6)
        spike('lod', (4, 13, 54), 19, 4.4, (-2, -2), 5, 8)
        hull('kam', [(x, y, z) for x, y, z in ((-14, 44, -3), (16, 40, -3), (-18, 60, -3), (22, 58, -3), (-13, 45, 10), (13, 42, 13), (-14, 58, 14), (18, 57, 9))])
        with place((8, 50, 7), rx=-74, rz=28):
            spire('kam_c', 0, 0, 0, 15, 9, 46)
            spire('kam_c', -14, 0, -4, 11, 8, 32)
        drift('snieg', (0, 51, 11.5), (24, 13, 3), 9)
        return
    stone('kam', (0, 14, 24), (39, 10, 52), 31, 0.6, taper=0.95)                    # the back
    hull('kam_c', [(x, 8.3, z) for x, z in ((-12, 36), (12, 36), (12, 70), (0, 80), (-12, 70))] + [(x, 10, z) for x, z in ((-13.5, 34), (13.5, 34), (13.5, 71), (0, 82), (-13.5, 71))])
    mark('lod', 0, 8.2, 57, 15)
    pillar('kam_c', 'kam', -21.5, 13.5, 9.6, 15, 69, 32, 4)
    cracked_pier(21.5, 13.5, 9.6, 15, 34)
    shoulder(-1, 63)
    shoulder(1, 63)
    for sx in (-1, 1):
        points(((sx * 21, 13.5, 67, 9.0, 11, 33, sx * 4.5), (sx * 11.2, 14, 72, 10.4, 9.6, 41, sx * 1.8)), 'kam')
    points(((0, 14, 72, 13.4, 11, 50, 0),), 'kam')
    behind(81)
    icicles('lod', (-17, 7.6, 76), (17, 7.6, 76), 5, 9, 1.0, 40)
    drift('snieg', (0, 25, -1), (50, 16, 5), 41)
    flare(name)


def shoulder(sx, z):
    """The cornice round the outer post of a back, ice under it."""
    stone('kam_c', (sx * 23.4, 13.5, z), (10.4, 18.4, 4.6), 90 + sx, 0.9)
    icicles('lod', (sx * 28, 5.5, z + 0.4), (sx * 28, 21.5, z + 0.4), 5, 10, 1.1, 92 + sx)


def points(rows, m):
    """The crown's points: a stone blade each, its upper half ice."""
    for x, y, z, w, d, h, lean in rows:
        spire(m, x, y, z, w, d, h, lean=lean, k=0.5)
        ice_tip(x, y, z, w, d, h, lean, k=0.5, at=0.36)


def throne_b(name, inst):
    group(name, inst)
    seat(name, 52, False)                              # its foot stands at a side way in: kept clear
    # the king's disc on a square back, three points over it between two great horns
    hull('kam', [(x * k, y, z) for y, k in ((8.8, 0.95), (11, 1.0), (19, 1.0)) for x, z in ((19.5, 24), (19.5, 76), (15, 82), (-15, 82), (-19.5, 76), (-19.5, 24))])
    for sx in (-1, 1):
        points(((sx * 12.4, 14, 76, 12, 9.6, 36, sx * 1.8),), 'kam')
    points(((0, 14, 80, 14.5, 11, 43, 0),), 'kam')
    C = (0, 8.4, 70)
    for q0, q1, m, dep in ((16, 12.6, 'kam_c', 1.6), (9.4, 6.8, 'lod', 1.0)):
        k = 14
        P = [(q * math.cos(2 * math.pi * i / k), y, C[2] + q * math.sin(2 * math.pi * i / k)) for q, y in ((q0, C[1] + 1.5), (q0, C[1] - dep), (q1, C[1] - dep), (q1, C[1] + 1.5)) for i in range(k)]
        faces(m, P, [(a * k + i, a * k + (i + 1) % k, (a + 1) * k + (i + 1) % k, (a + 1) * k + i) for a in range(3) for i in range(k)])
    rock('lod', (0, 8.6, 70), (3.4, 1.6, 3.4), 3, 9)
    for i in range(7):
        a = math.pi * (i - 0.0) / 6
        x, z = math.cos(a), math.sin(a)
        with place((x * 11, 8.1, 70 + z * 11), ry=-math.degrees(a)):
            box('kam_c', (0, 0, 0), (3.2, 1.2, 1.1))
    for sx in (-1, 1):
        pillar('kam_c', 'kam', sx * 21.8, 13.5, 9.6, 15, 63, 53 + sx, 3)
        shoulder(sx, 57)
        c = spline([(17, 13.5, 63, 6.6), (27, 13, 69, 6.2), (34, 11, 81, 5.0), (33, 8, 95, 3.3), (26, 6, 108, 0)], 3)
        tube('kam', [(sx * p[0], p[1], p[2]) for p in c], [p[3] * (1.06 if i % 2 else 0.95) for i, p in enumerate(c)], n=7, up=(0, 1, 0), tip=True, mats=lambda i, n=len(c): 'lod' if i >= n - 5 else 'kam')
        icicles('lod', (sx * 24, 13, 64), (sx * 34, 11, 76), 3, 12, 1.1, 57 + sx)
    behind(72)
    drift('snieg', (0, 25, -1), (50, 16, 5), 59)
    icicles('lod', (-13, 8, 40), (13, 8, 40), 4, 7, 0.9, 60)
    flare(name)


def thrones():
    where = {}
    for deg, (m, s) in THRONES.items():
        x, y = polar(rt(s), deg)
        where.setdefault(m, []).append(((x, y, 0), -deg, (s, s, s)))
    throne_a('tron_a', where['tron_a'])
    throne_b('tron_b', where['tron_b'])
    throne_a('tron_zlamany', where['tron_zlamany'], True)


def crowns():
    """Every dead king's crown still lies on his seat (gold: the only warm thing here but the fires)."""
    inst = []
    for deg, (m, s) in THRONES.items():
        if m == 'tron_zlamany':
            x, y = polar(91, deg - 13)
            inst.append(((x, y, 1.9), (17, 6, 40), (1.25,) * 3))
        else:
            x, y = polar(rt(s) - 7 * s, deg)
            inst.append(((x, y, 31.2 * s), (4, -5, -deg + 9), (1.3 * s,) * 3))
    group('korona', inst)
    n = 9
    ring = []
    for q, z in ((7.6, 0), (8.2, 3.6), (7.0, 3.6), (6.6, 0)):
        ring += [(q * math.cos(2 * math.pi * i / 18), q * math.sin(2 * math.pi * i / 18), z) for i in range(18)]
    faces('zloto', ring, [(a * 18 + i, a * 18 + (i + 1) % 18, (a + 1) % 4 * 18 + (i + 1) % 18, (a + 1) % 4 * 18 + i) for a in range(4) for i in range(18)])
    for i in range(n):
        a = 2 * math.pi * (i + 0.5) / n
        with place((7.6 * math.cos(a), 7.6 * math.sin(a), 3.2), rz=math.degrees(a) - 90):
            h = 8.6 if i % 3 == 0 else 5.6
            hull('zloto', [(-2.1, 0, 0), (2.1, 0, 0), (-1.7, 0.9, 0.4), (1.7, 0.9, 0.4), (0, 1.6, h), (-1.5, 0.3, h * 0.45), (1.5, 0.3, h * 0.45)])
            if i % 3 == 0:
                rock('lod', (0, 1.0, 1.6), (1.1, 0.8, 1.4), i, 7)
    ring = [(q * math.cos(2 * math.pi * i / 12), q * math.sin(2 * math.pi * i / 12), z) for q, z in ((8.5, 0.4), (8.7, 1.3)) for i in range(12)]
    faces('zloto_c', ring, [(i, (i + 1) % 12, (i + 1) % 12 + 12, i + 12) for i in range(12)])


# ---------------------------------------------------------------------------------------------- the barrow
FY = 96.0            # the plane of the barrow's front
MW, MH = 38.0, 66.0  # half width and height of the mouth


def arch(k=1.0, n=9):
    """Outline of the mouth (x, z), from the left foot over the top to the right foot."""
    out = [(-MW * k, -1.0)]
    for i in range(n + 1):
        a = math.pi * (1 - i / n)
        out.append((MW * k * math.cos(a) * (1.0 if 0 < i < n else 1.0), 38 + (MH - 38) * k * math.sin(a)))
    out.append((MW * k, -1.0))
    return out


def barrow():
    # the front: big rough courses either side of the mouth, stepping back; the hill (terrain) closes round them
    group('fronton')
    rr = random.Random(4)
    for sx in (-1, 1):
        z = -2.0
        for row, (h, x1, dy) in enumerate(((15, 72, 0), (14, 69, 1.5), (14, 66, 3), (13, 62, 4.5), (12, 58, 6))):
            x0 = MW + 7
            n = 2
            cuts = [x0 + (x1 - x0) * (i + (rr.uniform(-0.18, 0.18) if 0 < i < n else 0)) / n for i in range(n + 1)]
            for a, b in zip(cuts, cuts[1:]):
                stone(rr.choice(('kam', 'kam', 'kam_c')), (sx * (a + b) / 2, FY + 11 + dy + rr.uniform(-1, 1), z), (b - a - 0.5, 23, h - 0.35), rr.randint(0, 999), 1.0)
            if row in (1, 3, 4):
                drift('snieg', (sx * (x1 - 5), FY + 6 + dy, z + h - 0.7), (10, 11, 2), row * 3 + sx)
            z += h
    for i, (x, w, h) in enumerate(((-34, 30, 54), (-3, 31, 61), (30, 33, 56))):      # great stones under the throne's back
        stone('kam_c' if i != 1 else 'kam', (x, FY + 50, 10), (w, 17, h), 300 + i, 1.4)
    for sx in (-1, 1):
        stone('kam_c', (sx * 52, FY + 34, 10), (15, 30, 56), 310 + sx, 1.4)
    # the voussoirs of the mouth
    P = arch(1.0, 9)
    for i, (a, b) in enumerate(zip(P, P[1:])):
        t = 9.5 if 0 < i < len(P) - 2 else 9.0
        c = Vector((0, 30))
        va, vb = Vector(a), Vector(b)
        na = Vector((math.copysign(1, a[0]), 0)) if i in (0,) else (va - c).normalized()
        nb = Vector((math.copysign(1, b[0]), 0)) if i == len(P) - 2 else (vb - c).normalized()
        if i in (0, len(P) - 2):                     # the feet: three blocks each
            sx = -1 if i == 0 else 1
            for k in range(3):
                stone('kam_j' if k != 1 else 'kam', (sx * (MW + 4.7), FY + 6, -2 + 13.4 * k), (10.4, 17, 13.2), 70 + k + sx * 5, 0.9)
            continue
        big = 5.0 if i == 5 else 0.0                 # the keystone stands out
        q = [va, vb, vb + nb * (t + big), va + na * (t + big)]
        mid = sum(q, Vector((0, 0))) / 4
        q = [mid + (v - mid) * 0.965 for v in q]
        y0 = FY - 2.5 - (2.5 if big else 0) - (i % 2) * 0.8
        hull('kam_j' if i % 2 else 'kam', [(v.x, y0 + 0.9, v.y) for v in q] + [(mid.x + (v.x - mid.x) * 0.88, y0, mid.y + (v.y - mid.y) * 0.88) for v in q] + [(v.x, FY + 15, v.y) for v in q])
    icicles('lod', (-20, FY - 1.5, 55), (20, FY - 1.5, 55), 0, 9, 1.1, 5)

    # what is behind the mouth: a dark passage narrowing in frames to a heart of blue light
    group('komora')
    rows = [(FY + 2, 1.0), (FY + 15, 0.99), (FY + 15, 0.93), (FY + 27, 0.92), (FY + 27, 0.86), (FY + 40, 0.85)]
    V, F = [], []
    for y, k in rows:
        V += [(x, y, max(z, 0.05)) for x, z in arch(k, 9)]
    n = len(arch(1, 9))
    for r in range(len(rows) - 1):
        for i in range(n - 1):
            faces('wneka' if r % 2 == 0 else 'kam_c', [V[r * n + i], V[r * n + i + 1], V[(r + 1) * n + i + 1], V[(r + 1) * n + i]], [(0, 1, 2, 3)])
        faces('wneka', [V[r * n], V[r * n + n - 1], V[(r + 1) * n + n - 1], V[(r + 1) * n]], [(0, 1, 2, 3)])
    last = V[-n:]
    faces('blask_c', last, [tuple(range(n))])
    for i in range(15):                               # the heart: a fan of light on the end wall, wider than the king
        a = math.radians(6 + 12 * i)
        ca, sa = math.cos(a), math.sin(a)
        L = (31 + 15 * sa ** 2) * (1.0 if i % 2 == 0 else 0.76)
        y = FY + 36.5 - (i % 3)
        P = [(ca * L * t + ca * 4, y - 3 * t, 7 + sa * L * t) for t in (0, 0.55, 1)]
        tube('blask' if i % 2 == 0 else 'lod', P, [1.2, 3.1, 0], n=5, tip=True, cap=False)

    # the ice that sealed the mouth: burst outwards, its teeth still in the frame
    group('zator')
    rr = random.Random(9)
    P = arch(0.99, 13)
    for i, (x, z) in enumerate(P):
        for k in range(2):
            c = Vector((0, 27))
            p = Vector((x, max(z, 1)))
            if i in (0, len(P) - 1):
                p = Vector((x, 5 + k * 19))
            d = (c - p).normalized()
            t = Vector((-d.y, d.x))
            p = p + t * ((k - 0.5) * 5 if 0 < i < len(P) - 1 else 0)
            L = rr.uniform(6, 12) * (1.2 if k else 0.8)
            w = rr.uniform(2.8, 4.2)
            y = FY + 3 + rr.uniform(-1, 1)
            tip = p + d * L + t * rr.uniform(-3, 3)
            hull('lod' if (i + k) % 3 else 'lod_c', [((p - d * 1.5 + t * w * s).x, y + e, (p - d * 1.5 + t * w * s).y) for s in (-1, 1) for e in (-1.7, 1.7)] + [((p + d * L * 0.5 + t * w * 0.6 * s).x, y + e - 1, (p + d * L * 0.5 + t * w * 0.6 * s).y) for s in (-1, 1) for e in (-1, 1)] + [(tip.x, y - 2.5, tip.y)])
    # the plug: a breast of ice right across the mouth, 13 to 16 high, no way in; the light burns over it
    for i, (x, h, w) in enumerate(((-35.5, 18.5, 5.4), (-28, 15, 5.6), (-20, 16, 5.6), (-12, 13.4, 5.6), (-4, 14.2, 5.6), (4, 13, 5.6), (12, 14.4, 5.6), (20, 13.6, 5.6), (28, 15.6, 5.6), (35.5, 19, 5.4))):
        y, e = FY + 6 + (i % 2) * 1.6, rr.uniform(-1.5, 1.5)
        hull('lod_c' if i in (1, 4, 7) else 'lod', [(x + a * w * 1.1, y + b, -1) for a in (-1, 1) for b in (-5, 4)] + [(x + a * w * 0.92 + e * 0.5, y + b - 1, h * (0.8 + 0.07 * a * e)) for a in (-1, 1) for b in (-3.4, 3)] +
             [(x + e * 2.2, y - 3 - i % 3, h * (1.12 + 0.16 * (i % 3)))])
    for (x, y, s, h) in ((-31, 87, 5, 5), (30, 86, 6, 4.5), (-24, 90.5, 3.4, 3), (22, 90, 3, 2.4), (39, 84, 3.6, 3), (-41, 84, 4, 2.6)):
        with place((x, y, h * 0.3), rz=x * 7, rx=14):
            rock('lod', (0, 0, 0), (s, s * 0.7, h), int(x) + 60, 9)


def lid():
    """The barrow's round lid, burst in two; the halves stand against the front like a broken moon."""
    q = 36.0
    n = 22
    # the crack runs along local z (x = 0), jagged
    crack = [(0.0, -q), (3.2, -24), (-2.4, -13), (2.6, -3), (-3.0, 8), (2.2, 19), (-1.0, 27), (0.4, q)]
    for name, side, inst in (('wieko_l', -1, ((-49, 88.5, 28.5), (-7, -9, 10), (0.84,) * 3)), ('wieko_p', 1, ((54.0, 86.5, 26.5), (-10, 17, -12), (0.84,) * 3))):
        group(name, [inst])

        def sec(r0, r1, y0, y1, m, shrink=0.0):
            """The part of a ring r0..r1 on this side of the crack, a slab from y0 (front) to y1."""
            k = n // 2
            for i in range(k):
                a0, a1 = -math.pi / 2 + math.pi * i / k, -math.pi / 2 + math.pi * (i + 1) / k
                pts = []
                for a in (a0, a1):
                    for r in (r0, r1):
                        x, z = side * r * math.cos(a), r * math.sin(a)
                        zs = [c[1] for c in crack]
                        cx = float(np.interp(z, zs, [c[0] for c in crack]))
                        x = max(x, cx + 0.05) if side > 0 else min(x, cx - 0.05)
                        pts.append((x, z))
                if r0 < 1:
                    pts = [(float(np.interp(0, [c[1] for c in crack], [c[0] for c in crack])), 0)] + [pts[1], pts[3]]
                    A = [(x, y, z) for y in (y0, y1) for x, z in pts]
                    faces(m, A, [(0, 1, 2) if side < 0 else (0, 2, 1)])
                else:
                    a, b, c, d = pts        # a inner a0, b outer a0, c inner a1, d outer a1
                    A = [(x, y, z) for y in (y0, y1) for x, z in (a, b, d, c)]
                    faces(m, A, [(0, 1, 2, 3), (7, 6, 5, 4), (1, 5, 6, 2), (3, 7, 4, 0), (0, 4, 5, 1), (2, 6, 7, 3)])
        # the body (front and back faces, rim, the broken edge)
        k = 11
        rim = [(side * q * math.cos(-math.pi / 2 + math.pi * i / k), q * math.sin(-math.pi / 2 + math.pi * i / k)) for i in range(k + 1)]
        cr = list(reversed(crack[1:-1]))
        out = rim + cr
        m = len(out)
        faces('kam', [(x, -3.6, z) for x, z in out] + [(x, 4.0, z) for x, z in out], [tuple(range(m)) if side > 0 else tuple(reversed(range(m))), tuple(range(m, 2 * m))])
        faces('kam_c', [(x, y, z) for y in (-3.6, 4.0) for x, z in out], [(i, (i + 1) % m, (i + 1) % m + m, i + m) for i in range(m)])
        sec(29.5, 34.4, -5.2, -3.5, 'kam_j')
        sec(19.5, 21.5, -4.6, -3.5, 'kam_c')
        sec(9.0, 11.0, -4.6, -3.5, 'kam_c')
        for i in range(5):                            # the kings' marks between the rings, once alight
            a = math.radians(-72 + 36 * i)
            x, z = side * 25.4 * math.cos(a), 25.4 * math.sin(a)
            with place((x, 0, z), ry=-side * math.degrees(a) + side * 90):
                mark('lod', 0, -3.7, 0, 5.6, 0.45)
        for i in range(8):
            a = math.radians(-78 + 22.3 * i)
            with place((side * 15.2 * math.cos(a), -3.8, 15.2 * math.sin(a)), ry=-side * math.degrees(a)):
                box('kam_c', (0, 0, 0), (5.6, 0.8, 0.9))
        for i in range(4):
            a = math.radians(38 + i * 14)
            with place((side * 34.0 * math.cos(a), 0, 34.0 * math.sin(a)), ry=side * (90 - math.degrees(a))):
                drift('snieg', (0, 0, 0.3), (10, 7.5, 2.0), i)


SIGN = 'kam_c'          # the sign on the seat's front is dull stone


def high_throne():
    """Hrimvald's own throne over the mouth: its back is the crown's highest point."""
    B = 67.0                                        # the seat's foot, on the front's top course
    y0 = FY + 14
    group('tron_krola')
    with place((0, y0, 0)):
        stone('kam_c', (0, 4, B - 3), (92, 40, 8), 91, 1.4)
        stone('kam', (0, 5, B + 5), (47, 32, 21), 92, 1.2)
        stone('kam_j', (0, 3, B + 25.6), (52, 38, 5), 93, 1.0)
        hull('wneka', [(x, -12, z + B) for x, z in ((-17, 8), (17, 8), (17, 22), (-17, 22))] + [(x, -10, z + B) for x, z in ((-18.5, 7), (18.5, 7), (18.5, 23.5), (-18.5, 23.5))])
        mark(SIGN, 0, -11.8, B + 15, 9.6, 0.6)
        drift('snieg', (-4, 6, B + 30.2), (38, 24, 2.2), 94)
        for sx in (-1, 1):
            pillar('kam', 'kam_c', sx * 28, 4, 12.6, 38, B + 42, 95 + sx, 2, B + 5)
            stone('kam_c', (sx * 28, 2, B + 41), (15, 40, 6), 97 + sx, 1.2)
            beast('kam', 'kam_j', (sx * 28, -17, B + 41), 2.0, sx)
            drift('snieg', (sx * 28, 6, B + 46.7), (12, 26, 2.2), 99 + sx)
            icicles('lod', (sx * 21, -17, B + 41), (sx * 35, -17, B + 41), 4, 17, 1.5, 101 + sx)
    icicles('lod', (-44, y0 - 15.5, B - 2), (44, y0 - 15.5, B - 2), 13, 15, 1.5, 103)
    icicles('lod', (-24, y0 - 15.6, B + 26), (24, y0 - 15.6, B + 26), 7, 11, 1.4, 104)

    group('oparcie')
    with place((0, y0 + 20, 0)):
        stone('kam_j', (0, 0, B + 2), (52, 12, 62), 105, 0.8, taper=0.96)
        prof = [(-16, 34), (16, 34), (16, 66), (0, 80), (-16, 66)]      # a dark empty niche: his own crown stands before it
        hull('wneka', [(x, -7, z + B) for x, z in prof] + [(x * 1.12, -5, B + 55 + (z - 55) * 1.08) for x, z in prof])
        for sx in (-1, 1):                                # its bright frame
            hull('kam_k', [(sx * x, y, B + z) for x, z in ((17, 33), (20.6, 33), (17, 66.5), (20.6, 68)) for y in (-9.4, -5)])
            hull('kam_k', [(sx * x, y, B + z) for x, z in ((17, 66.5), (20.6, 68), (0, 81.4), (0, 85.6)) for y in (-9.4, -5)])
        with place((0, 6.5, B + 37), rz=180):
            mark('kam_c', 0, 0, 0, 24, 1.1)
        stone('kam_c', (0, 6.4, B + 2), (50, 5, 14), 121, 0.8)
        stone('kam_c', (0, 6.4, B + 56), (50, 5, 7), 122, 0.8)
        for sx in (-1, 1):
            pillar('kam', 'kam_j', sx * 29.5, 0, 13.6, 20, B + 63, 106 + sx, 4, B - 2)
            spire('kam_j', sx * 30, 0, B + 62, 11, 15, 30, lean=sx * 6)
            ice_tip(sx * 30, 0, B + 62, 11, 15, 30, sx * 6, at=0.5)
            spire('kam_c', sx * 43, 2, B - 2, 15, 15, 62, lean=sx * 9)
            spire('kam_j', sx * 19, 0, B + 63, 14, 11, 44, lean=sx * 4)
            ice_tip(sx * 19, 0, B + 63, 14, 11, 44, sx * 4, at=0.6)
            drift('snieg', (sx * 23, -0.5, B + 63.6), (8, 10, 2.4), 109 + sx)
            spike('lod', (sx * 35, -5, B + 6), 46, 7, (sx * 9, -4), 6, 110 + sx)
            spike('lod_c', (sx * 27, -7, B + 40), 30, 4.4, (sx * 2, -5), 5, 113 + sx)
        spire('kam_k', 0, 0, B + 60, 25, 14, 87)            # the one great point over everything
        ice_tip(0, 0, B + 60, 25, 14, 84.5, at=0.62)
        hull('kam_c', [(q * a, y, B + 99 + q2 * b) for q, q2, y in ((8.0, 12.0, -7.6), (9.4, 13.6, -4)) for a, b in ((0, 1), (1, 0.1), (0, -1), (-1, 0.1))])
        for sy in (-1, 1):                                # the king's stone, seen from the road and from behind
            hull('blask', [(0, sy * 7, B + 109), (5.6, sy * 7, B + 100), (0, sy * 7, B + 89.5), (-5.6, sy * 7, B + 100), (0, sy * 10.6, B + 100.5)])
    icicles('lod', (-24, y0 + 12.4, B + 66), (24, y0 + 12.4, B + 66), 7, 12, 1.4, 120)


# ---------------------------------------------------------------------------------------------- terrain (proposal)
TER = np.array([[float(v) for v in r] for r in csv.reader(open(os.path.join(HERE, 'teren.csv')))])
Y0 = 32.0                                            # the arena's level in the game


def smooth(a, b, v):
    t = min(1, max(0, (v - a) / (b - a)))
    return t * t * (3 - 2 * t)


AT = (498, 346)
SN, CS = math.sin(math.radians(108)), math.cos(math.radians(108))


def game(x, y):
    return AT[0] - CS * x + SN * y, AT[1] + SN * x + CS * y


ROADS = [((-200, 442), (120, 440), (260, 436), (400, 462), (500, 520), (562, 570)), ((548, 664), (548, 476), (732, 476))]


def road_dist(x, y):
    """Distance from the nearest road's middle (half width 5 and 4)."""
    g = Vector(game(x, y))
    best = 1e9
    for pts in ROADS:
        for a, b in zip(pts, pts[1:]):
            a, d = Vector(a), Vector(b) - Vector(a)
            best = min(best, (g - a - d * min(1, max(0, (g - a).dot(d) / d.length_squared))).length)
    return best


def sight(x, y):
    """How far a point lies to the left of the line from the lake road (460 from the middle) past the crown's left edge."""
    a, d = Vector((-50, -460)), Vector((-86, 520)).normalized()
    v = Vector((x, y)) - a
    return d.x * v.y - d.y * v.x


def terrain(x, y):
    """Today's ground with the end of the South Ridge taken down: it now runs out before the line of sight."""
    h = terrain0(x, y)
    if y < -470 or y > 40:
        return h
    # the mountain behind the Giants' Hold keeps its peak: it moves 76 west along the ridge, off the road's line of sight
    if x < -20:
        h = max(h, terrain0(x + 29, y + 70) * smooth(-400, -360, y) * (1 - smooth(-200, -150, y)))
    d = sight(x, y)
    cap = 1.0 + (1.9 - 1.7 * smooth(-215, -165, y)) * max(0, d - 12 + 9 * N3(Vector((x, y, 0)) * 0.02))
    k = smooth(-90, -150, -x) if x > 90 else 0            # the far side of the road stays as it is
    return h if h <= cap else (cap + (h - cap) * k)


def terrain0(x, y):
    """Today's ground (over the arena's level) at a Blender point."""
    gx, gz = game(x, y)
    i, j = (gx + 50) / 6, (gz - 60) / 6
    i, j = min(max(i, 0), TER.shape[1] - 1.001), min(max(j, 0), TER.shape[0] - 1.001)
    a, b = int(i), int(j)
    u, v = i - a, j - b
    return float((TER[b, a] * (1 - u) + TER[b, a + 1] * u) * (1 - v) + (TER[b + 1, a] * (1 - u) + TER[b + 1, a + 1] * u) * v) - Y0


def ground(x, y):
    r = math.hypot(x, y)
    if r < 80:
        return -0.4
    deg = math.degrees(math.atan2(x, y))
    base = terrain(x, y) * smooth(112, 142, r) * smooth(56, 84, math.hypot(x, y + 145))      # the ring and the avenue are level
    # the ring bank behind the thrones, open at the ways in
    cut = 1.0
    for d, w in ((180, 34), (83, 27), (-83, 27)):
        off = abs((deg - d + 180) % 360 - 180)
        cut *= smooth(w * 0.62, w * 1.0, off * min(r, 160) / 118)
    n = N3(Vector((x, y, 0)) * 0.03)
    bank = (10 + 5 * n) * smooth(108, 126, r) * (1 - smooth(130, 152, r)) * cut * smooth(7, 20, road_dist(x, y))
    # the barrow behind the front
    q = math.hypot(x / 78, (y - 142) / 68)
    hill = (54 + 5 * n) * (1 - smooth(0.42, 1.12, q)) if y > 60 else 0
    front = smooth(FY + 1, FY + 16, y + max(0, abs(x) - 50) * -0.12)
    hill *= front if abs(x) < 72 else front
    if abs(x) < MW + 6 and y < FY + 41:                  # the chamber (the terrain is cut out under the model)
        hill = 0
    return max(base, 0) * (1 - (hill > 1)) + bank * (1 - smooth(0.9, 1.1, 2 - q)) + hill if hill > 1 else base + bank


# ---------------------------------------------------------------------------------------------- the vassals
LANES = (-83, 83)                    # the side ways in (between the thrones)


def vassals():
    A, B = [], []
    rr = random.Random(8)

    def put(lst, x, y, tx, ty, s):
        rz = math.degrees(math.atan2(ty - y, tx - x)) + 90 + rr.uniform(-5, 5)
        lst.append(((x, y, 0 if math.hypot(x, y) < 100 else ground(x, y) - 0.3), rz, (s,) * 3))

    for i in range(4):                          # the avenue to the main way in: four pairs with air between them
        for sx in (-1, 1):
            y = -101 - 25 * i
            put(A if (i + (sx > 0)) % 2 else B, sx * (37, 33, 31, 30)[i], y - (7 if i == 0 else 0), sx * 7, y + 11, 1.7)
    for d in LANES:                             # one at each side of a side way in, behind the fire, bowed to the king
        for sx in (-1, 1):
            a = math.radians(d)
            ax, sd = Vector((math.sin(a), math.cos(a))), Vector((math.cos(a), -math.sin(a)))
            p, t = ax * 129 + sd * sx * 24.5, ax * 98 + sd * sx * 5
            put(A if sx > 0 else B, p.x, p.y, t.x, t.y, 1.32)
    for name, inst in (('holdownik_w', A), ('holdownik_t', B)):
        group(name, inst)
        kneeler(name[-1] == 't')


def kneeler(shield):
    """A giants' vassal frozen on one knee, 10.6 to the helm at scale 1; looks to -Y, the head bowed."""
    D, S, I, W = 'zbroja_c', 'zbroja', 'lod', 'snieg'
    hull(S, [(-2.2, 1.0, 2.9), (2.2, 1.0, 2.9), (-2.1, -1.2, 3.2), (2.1, -1.2, 3.2), (-2.8, 0.6, 7.6), (2.8, 0.6, 7.6), (-2.5, -2.5, 7.2), (2.5, -2.5, 7.2), (-1.5, -0.8, 8.8), (1.5, -0.8, 8.8)])
    limb(D, (1.2, -0.3, 3.4), (1.7, -4.0, 4.7), 1.35, 1.2, 5)              # the raised knee
    limb(S, (1.7, -4.1, 5.0), (1.7, -3.6, 0.9), 1.15, 0.8, 6)
    hull(D, [(1.7 + a, b, c) for a in (-0.95, 0.95) for b, c in ((-5.6, 0), (-2.6, 0), (-2.8, 1.2), (-4.6, 1.2), (-5.6, 0.5))])
    limb(D, (-1.3, -0.2, 3.4), (-1.6, -1.6, 0.8), 1.35, 1.2, 5)            # the knee on the ground
    limb(S, (-1.6, -1.4, 0.8), (-1.6, 3.6, 0.7), 1.0, 0.8, 5)
    # the cloak: seven heavy folds from the collar to a torn hem, a belt drawn over it
    for i in range(7):
        u = (i - 3) / 3
        out, w = (0.0 if i % 2 else 0.55), 0.62
        x1, y1 = u * 2.5, 1.35 - 0.7 * u * u + out * 0.6
        x2, y2 = u * 2.2, 1.55 - 0.6 * u * u + out * 0.4
        x3, y3, z3 = u * 4.0, 5.0 - 2.3 * u * u + out, (0.1, 0.9, 0, 0.5, 0.2, 1.1, 0)[i]
        hull(D, [(x1 * 0.8 + a * 0.42, y1 - 1.0 + b, 8.8) for a in (-1, 1) for b in (0, 0.5)] + [(x1 + a * w * 0.8, y1 + b, 7.4) for a in (-1, 1) for b in (-0.8, 0.3)] + [(x2 + a * w * 0.7, y2 + b, 4.5) for a in (-1, 1) for b in (-0.9, 0)])
        hull(D, [(x2 + a * w * 0.7, y2 + b, 4.2) for a in (-1, 1) for b in (-0.9, 0)] + [(x3 + a * w * 1.15, y3 + b, z3) for a in (-1, 1) for b in (-1.6, 0)] + [(x3 * 0.86, y3 + 0.35, z3 + 1.2)])
    P = [(q * 1.0 * math.cos(math.radians(a)), 0.1 + q * 0.86 * math.sin(math.radians(a)), z) for q, z in ((2.75, 3.9), (3.0, 4.35), (2.75, 4.95)) for a in range(-30, 211, 30)]
    faces(S, P, [(r * 9 + i, r * 9 + i + 1, r * 9 + i + 10, r * 9 + i + 9) for r in range(2) for i in range(8)])
    hull(S, [(a, b, c) for a, c in ((-0.95, 3.7), (0.95, 3.7), (-0.95, 5.2), (0.95, 5.2)) for b in (2.2, 3.0)])
    for sx in (-1, 1):                                                     # the belt's hanging ends
        hull(S, [(sx * 0.5 + a, b + c * -0.32, c) for a in (-0.3, 0.3) for b, c in ((3.85, 3.9), (4.15, 3.9), (4.35, 1.6), (4.65, 1.6))])
    for i in range(5):                                                     # the fur collar
        a = math.radians(20 + 35 * i)
        rock(W, (2.3 * math.cos(a), 0.0 + 1.35 * math.sin(a), 8.75), (1.0, 0.8, 0.6), i, 7)
    for sx in (-1, 1):
        rock(S, (sx * 3.3, -0.7, 7.9), (1.75, 1.7, 1.25), 4 + sx, 9)
        limb(D, (sx * 3.4, -0.9, 7.4), (sx * (3.2 if sx < 0 else 2.9), -3.2, 5.9), 0.85, 0.7, 5)
    hull(D, [(x, y, z) for x, y, z in ((-2.3, -2.2, 7.3), (2.3, -2.2, 7.3), (-1.8, -3.0, 6.6), (1.8, -3.0, 6.6), (0, -2.7, 4.6), (-1.7, -1.3, 4.9), (1.7, -1.3, 4.9), (0, -1.2, 7.8))])   # the breastplate
    hull(D, [(x, y, z) for x, y, z in ((-1.5, -1.3, 4.3), (1.5, -1.3, 4.3), (-1.7, -2.6, 2.0), (0.9, -3.2, 1.6), (-0.4, -2.3, 1.0), (-1.2, -0.6, 2.2), (1.0, -0.6, 2.2))])          # the tabard
    with place((0, -2.6, 8.7), rx=34):                                     # the bowed head
        hull(S, [(-1.3, -1.3, 0.1), (1.3, -1.3, 0.1), (-1.35, 1.1, -0.9), (1.35, 1.1, -0.9), (-1.2, -1.2, 1.1), (1.2, -1.2, 1.1), (-1.1, 1.0, 1.2), (1.1, 1.0, 1.2), (0, -0.7, 2.1), (0, 0.6, 2.0)])
        hull(D, [(x, y, z) for x in (-1.0, 1.0) for y, z in ((-1.1, 0.3), (-1.15, -1.0), (0.6, -1.0), (0.6, 0.3))])                      # the face in the helm's shade
        hull(S, [(x, y, z) for x, y, z in ((-0.26, -1.65, 0.5), (0.26, -1.65, 0.5), (-0.2, -1.7, -0.85), (0.2, -1.7, -0.85), (0, -1.2, 0.5), (0, -1.1, -0.85))])     # the nose guard
        for sx in (-1, 1):
            hull(S, [(sx * a, y, z) for a in (0.95, 1.4) for y, z in ((-1.35, 0.2), (0.4, 0.2), (-1.2, -1.2), (0.2, -1.3))])           # cheek plates
            tube(D, [(sx * 1.1, 0, 0.8), (sx * 2.5, -0.3, 1.3), (sx * 2.8, -0.7, 3.3)], [0.58, 0.45, 0], n=5, tip=True, cap=False)
        drift(W, (0, 0.3, 1.45), (2.3, 2.3, 0.9), 6)
    for x, L in ((-0.8, 1.9), (0.0, 3.1), (0.78, 2.3)):                     # a beard frozen to icicles
        hull(I, [(x + a, y, 7.6) for a in (-0.46, 0.46) for y in (-3.9, -2.9)] + [(x * 0.75, -3.75, 7.6 - L)])
    for sx in (-1, 1):                                                     # knee cop and greave edge
        rock(D, (1.7, -4.5, 5.2) if sx > 0 else (-1.6, -2.1, 1.0), (1.45, 1.15, 1.05), 9 + sx, 9)
    limb(D, (-3.2, -3.0, 6.0), (-3.5, -3.3, 6.9), 0.8, 0.75, 5)              # a fist round the shaft
    limb(D, (2.9, -3.2, 5.9), (1.6, -4.5, 6.2), 0.72, 0.62, 5)               # the other forearm on the knee
    x = -3.5
    if shield:                                                            # an axe with its head up, a round shield at the knee
        limb(D, (x, -3.4, 0), (x, -3.4, 12.4), 0.32, 0.3, 4)
        hull(S, [(x - 0.3, -3.4, 9.2), (x - 0.3, -3.4, 11.6), (x - 3.0, -3.4, 8.3), (x - 3.4, -3.4, 10.2), (x - 2.9, -3.4, 12.6), (x - 1, -3.9, 10.4), (x - 1, -2.9, 10.4)])
        with place((3.9, -4.4, 2.7), rx=84, rz=20):
            cyl(S, (0, 0, -0.25), 2.9, 0.5, 9)
            rock(D, (0, 0, 0.4), (1.0, 1.0, 0.6), 3, 7)
    else:                                                                 # a long spear, its leaf to the sky
        limb(D, (x, -3.4, 0), (x, -3.4, 14.2), 0.32, 0.28, 4)
        hull(S, [(x, -3.4, 17.6), (x - 0.85, -3.4, 14.9), (x + 0.85, -3.4, 14.9), (x, -3.0, 14.8), (x, -3.8, 14.8), (x, -3.4, 13.8)])
    s = 1 if shield else -1
    for (px, py, h, r, lx) in ((3.3 * s, 2.4, 6.2, 1.5, 1.2), (-3.4 * s, 3.0, 4.4, 1.3, -1.0), (0.4, 5.0, 5.0, 1.4, 0.2), (3.6 * s, -1.0, 3.2, 1.1, 1.2)):
        spike(I, (px, py, 0), h, r, (lx, 0.6), 5, int(h * 10))
    for sx in (-1, 1):
        drift(W, (sx * 3.4, -0.7, 8.75), (3.0, 2.9, 0.9), 3 + sx)
    drift(W, (0, 1.0, -0.4), (9.5, 11.5, 0.9), 9)


# ---------------------------------------------------------------------------------------------- small things
def gate():
    """Two standing stones at the end of the avenue and the fires that mark every way in."""
    inst = []
    for sx in (-1, 1):
        inst.append(((sx * 44, -92, -2), 14 * sx, (1, 1, 1) if sx < 0 else (0.94, 1, 0.86)))
    group('strazniczy', inst)
    hull('kam', [(-9, -5, 0), (9, -5, 0), (-9, 5, 0), (9, 5, 0), (-8, -4.4, 46), (7.4, -4.4, 40), (-8, 4.4, 46), (7.4, 4.4, 40), (-3.4, -2.4, 62), (0.8, -2.4, 57), (-3.2, 2.4, 62)])
    hull('kam_c', [(x, -5.8, z) for x, z in ((-5.4, 12), (5.4, 12), (4.8, 37), (-5, 42))] + [(x * 1.1, -4.2, z) for x, z in ((-5.4, 11), (5.4, 11), (4.8, 38), (-5, 43))])
    for k, s in ((17, 5.6), (26.5, 5.2), (35.5, 4.8)):
        mark('lod', -0.1, -5.9, k, s, 0.45)
    drift('snieg', (4.4, 0, 43), (6, 6, 2), 3)
    drift('snieg', (0, 0, 1), (24, 16, 3.6), 4)
    group('misa', FIRES)
    for i in range(3):
        a = 2 * math.pi * i / 3 + 0.5
        limb('kam_c', (4.0 * math.cos(a), 4.0 * math.sin(a), -1), (2.6 * math.cos(a), 2.6 * math.sin(a), 6.6), 1.3, 0.9, 4)
    cyl('zelazo', (0, 0, 5.8), 2.8, 3.2, 9, 5.2)
    ring = [(q * math.cos(2 * math.pi * i / 9), q * math.sin(2 * math.pi * i / 9), z) for q, z in ((5.6, 8.4), (5.7, 9.6), (4.4, 9.6)) for i in range(9)]
    faces('zelazo', ring, [(a * 9 + i, a * 9 + (i + 1) % 9, (a + 1) * 9 + (i + 1) % 9, (a + 1) * 9 + i) for a in range(2) for i in range(9)])
    for i, (x, y, h, r) in enumerate(((0, 0, 11, 2.3), (1.8, 1.0, 7.4, 1.7), (-1.9, 0.6, 8, 1.7), (0.3, -2.0, 6.4, 1.6))):
        spike('ogien_j' if i == 0 else 'ogien', (x, y, 9.2), h, r, (0.6 - i * 0.4, 0.3), 5, i + 40)


def side_fire(d, k):
    x, y = polar(111, d)
    a = math.radians(d)
    x, y = x + 18 * k * math.cos(a), y - 18 * k * math.sin(a)
    return (x, y, ground(x, y))


SIDE = ((-83, 1), (-83, -1), (83, 1), (83, -1))
FIRES = [((sx * 30, -87, 0), 0, (1.15,) * 3) for sx in (-1, 1)] + \
    [(side_fire(d, k), 0, (0.92,) * 3) for d, k in SIDE]


def rubble():
    """Clusters of ice and boulders that tie the thrones to the ground; never on a way in."""
    ice, rk = [], []
    for deg, (m, s) in THRONES.items():
        for sg in (-1, 1):
            x, y = polar(RT + 20, deg + sg * 11 * s)
            if road_dist(x, y) < 12:
                continue
            ice.append(((x, y, ground(x, y) - 2), deg * 3 + sg * 50, (s * 1.35,) * 3))
        x, y = polar(RT + 34, deg + 8)
        if road_dist(x, y) < 24:
            continue
        rk.append(((x, y, ground(x, y) - 2), deg, (1.5,) * 3))
    for sx in (-1, 1):                      # the narrow cracks between the thrones by the gate: ice, no way in
        for q, dd, k in ((96, 127, 1.4), (104, 130.5, 1.9), (111, 126, 2.0), (120, 130, 1.8)):
            x, y = polar(q, sx * dd)
            ice.append(((x, y, -2), q * 31, (k,) * 3))
    for sx in (-1, 1):
        for x, y, k in ((78, 112, 2.0), (92, 104, 1.4), (62, 130, 1.5), (46, 175, 1.3)):
            ice.append(((sx * x, y, ground(sx * x, y) - 3), sx * x, (k,) * 3))
        for x, y, k in ((71, 100, 1.7), (84, 122, 2.1), (58, 152, 1.5), (30, 186, 1.8)):
            rk.append(((sx * x, y, ground(sx * x, y) - 3), sx * x * 2, (k,) * 3))
    for sx in (-1, 1):
        rk.append(((sx * 62, -92, -2), 30 * sx, (1.3,) * 3))
        ice.append(((sx * 55, -99, -2), 80 * sx, (1.2,) * 3))
    group('kry', ice)
    for (x, y, h, r, lx, ly, m) in ((0, 0, 21, 3.4, 2, 1, 'lod'), (4, 1, 13, 2.6, 5, 1, 'lod'), (-3.6, 1.4, 15, 2.6, -4, 2, 'lod'), (0.6, -3.4, 9, 2.2, 1, -4, 'lod'), (-3, -3, 7, 1.8, -3, -3, 'lod')):
        spike(m, (x, y, 0), h, r, (lx, ly), 5, int(h))
    group('glazy', rk)
    rock('kam_c', (0, 0, 3), (8, 6.4, 6.4), 3, 12)
    rock('kam_c', (8.6, 2.4, 1.6), (4.6, 4.2, 4), 5, 10)
    drift('snieg', (-0.4, 0, 7.4), (8.6, 7, 1.3), 4)
    drift('snieg', (8.4, 2.4, 4.4), (5, 4.6, 1.0), 6)


def floor():
    """Dark flagstones at the ground's level: rings of worn slabs round a cracked middle, nothing over 0.1."""
    group('posadzka')
    rr = random.Random(12)

    def slab(m, pts, z):
        c = sum((Vector(p) for p in pts), Vector((0, 0))) / len(pts)
        faces(m, [(*(c + (Vector(p) - c) * (1 - 0.32 / max(0.5, (Vector(p) - c).length))), z) for p in pts], [tuple(range(len(pts)))])

    faces('fuga', [(76 * math.cos(2 * math.pi * i / 40) , 76 * math.sin(2 * math.pi * i / 40), -0.15) for i in range(40)], [tuple(range(40))])
    rings = ((0, 11, 7), (11, 24, 13), (24, 38, 19), (38, 52, 25), (52, 66, 31), (66, 79, 36))
    for k, (r0, r1, n) in enumerate(rings):
        off = rr.uniform(0, 1)
        w = [rr.uniform(0.75, 1.25) for _ in range(n)]
        cum = np.cumsum([0] + w) / sum(w)
        for i in range(n):
            if k == 5 and rr.random() < 0.3:
                continue                              # the edge is broken, snow lies there
            a0, a1 = ((cum[i] + off) * 2 * math.pi, (cum[i + 1] + off) * 2 * math.pi)
            q1 = r1 - (rr.uniform(0, 5) if k == 5 else 0)
            P = [(r0 * math.cos(a0), r0 * math.sin(a0)), (q1 * math.cos(a0), q1 * math.sin(a0)), (q1 * math.cos((a0 + a1) / 2) * 1.0, q1 * math.sin((a0 + a1) / 2) * 1.0), (q1 * math.cos(a1), q1 * math.sin(a1)), (r0 * math.cos(a1), r0 * math.sin(a1))]
            if r0 == 0:
                P = P[:-1]
            slab('plyta_b' if (i * 7 + k * 3) % 5 < 2 else 'plyta', P, 0.08)
    # frozen cracks running from the mouth into the ring (flat, dull ice, not Neon: the telegraphs stay the brightest)
    group('pekniecia')
    for deg0, L, sd in ((0, 88, 1), (-24, 60, 2), (21, 66, 3), (-9, 40, 4), (10, 34, 5)):
        r2 = random.Random(sd)
        a = math.radians(-90 + deg0)
        p = Vector((deg0 * 0.6, 92))
        n = int(L / 9)
        for i in range(n):
            q = p + Vector((math.cos(a), math.sin(a))) * 9
            t = Vector((-math.sin(a), math.cos(a)))
            w0, w1 = 1.5 * (1 - i / n) + 0.12, 1.5 * (1 - (i + 1) / n) + 0.12
            faces('lod_c', [(*(p + t * w0), 0.095), (*(p - t * w0), 0.095), (*(q - t * w1), 0.095), (*(q + t * w1), 0.095)], [(0, 1, 2, 3)])
            p = q
            a += r2.uniform(-0.5, 0.5) + (math.radians(-90 + deg0) - a) * 0.4


# ---------------------------------------------------------------------------------------------- output
AMB = (lin('#8FA9D6'), float(arg('--ambient', '0.0')))


def material(name):
    m = bpy.data.materials.get(name)
    if m:
        return m
    hx, rough, metal, emit, _ = PAL[name]
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    nt = m.node_tree
    p = nt.nodes['Principled BSDF']
    c = (*lin(hx), 1)
    p.inputs['Base Color'].default_value = c
    p.inputs['Roughness'].default_value = rough
    p.inputs['Metallic'].default_value = metal
    p.inputs['Specular IOR Level'].default_value = 0.25
    if emit:
        p.inputs['Emission Color'].default_value = c
        p.inputs['Emission Strength'].default_value = emit
    elif '--no-render' not in argv and name[:3] in ('kam', 'sni', 'lod', 'ply', 'wne', 'zbr'):
        grain(m, c, 0.12 if name[:3] in ('kam', 'ply', 'wne') else 0.05)
    return m


def grain(m, c, bump, scale=0.35, dark=0.7):
    """Stands for the Roblox material's own texture."""
    nt = m.node_tree
    p, N, L = nt.nodes['Principled BSDF'], nt.nodes.new, nt.links.new
    geo, nz, mx, bp = N('ShaderNodeNewGeometry'), N('ShaderNodeTexNoise'), N('ShaderNodeMixRGB'), N('ShaderNodeBump')
    nz.inputs['Scale'].default_value, nz.inputs['Detail'].default_value = scale, 6
    mx.inputs[1].default_value = (*[v * dark for v in c[:3]], 1)
    mx.inputs[2].default_value = (*[min(1, v * (2 - dark) * 0.97) for v in c[:3]], 1)
    bp.inputs['Strength'].default_value, bp.inputs['Distance'].default_value = bump * 4, 0.6
    L(geo.outputs['Position'], nz.inputs['Vector'])
    L(nz.outputs[0], mx.inputs[0])
    L(mx.outputs[0], p.inputs['Base Color'])
    L(nz.outputs[0], bp.inputs['Height'])
    L(bp.outputs[0], p.inputs['Normal'])


def make(name, coll, pre=PRE):
    items = BM[name]
    out = bmesh.new()
    mats = sorted(items)
    for mi, mn in enumerate(mats):
        b = items[mn]
        mp = {v: out.verts.new(v.co) for v in b.verts}
        for f in b.faces:
            try:
                out.faces.new([mp[v] for v in f.verts]).material_index = mi
            except ValueError:
                pass
        b.free()
    if name in ('wieko_l', 'wieko_p'):
        bmesh.ops.recalc_face_normals(out, faces=out.faces)
    me = bpy.data.meshes.new(pre + name)
    out.verts.ensure_lookup_table()
    org = Vector()
    if INST[name] is None and pre == PRE:
        lo = [min(v.co[i] for v in out.verts) for i in range(3)]
        hi = [max(v.co[i] for v in out.verts) for i in range(3)]
        org = Vector(((lo[0] + hi[0]) / 2, (lo[1] + hi[1]) / 2, lo[2]))
        bmesh.ops.translate(out, verts=out.verts, vec=-org)
    out.to_mesh(me)
    out.free()
    for mn in mats:
        me.materials.append(material(mn))
    obs = []
    for k, (loc, rz, sc) in enumerate(INST[name] or [(tuple(org), 0, (1, 1, 1))]):
        ob = bpy.data.objects.new(pre + name + ('_%02d' % (k + 1) if INST[name] else ''), me)
        ob.location, ob.scale = loc, sc
        ob.rotation_euler = [math.radians(a) for a in rz] if isinstance(rz, tuple) else (0, 0, math.radians(rz))
        coll.objects.link(ob)
        obs.append(ob)
    return obs


def tri(me):
    return sum(len(p.vertices) - 2 for p in me.polygons)


# ---------------------------------------------------------------------------------------------- the renders' world
def world_mesh(coll):
    m = bpy.data.materials.new('t_snieg')
    m.use_nodes = True
    nt = m.node_tree
    p, N, L = nt.nodes['Principled BSDF'], nt.nodes.new, nt.links.new
    geo, sep, ramp, mx, nz, ad = (N('ShaderNode' + t) for t in ('NewGeometry', 'SeparateXYZ', 'ValToRGB', 'MixRGB', 'TexNoise', 'Math'))
    nz.inputs['Scale'].default_value = 0.06
    ad.operation = 'MULTIPLY_ADD'
    ad.inputs[1].default_value, ad.inputs[2].default_value = 0.16, -0.08
    ad2 = N('ShaderNodeMath')
    L(geo.outputs['Position'], nz.inputs['Vector'])
    L(geo.outputs['Normal'], sep.inputs[0])
    L(nz.outputs[0], ad.inputs[0])
    L(sep.outputs[2], ad2.inputs[0])
    L(ad.outputs[0], ad2.inputs[1])
    ramp.color_ramp.elements[0].position, ramp.color_ramp.elements[1].position = 0.64, 0.74
    L(ad2.outputs[0], ramp.inputs[0])
    L(ramp.outputs[0], mx.inputs[0])
    mx.inputs[1].default_value, mx.inputs[2].default_value = (*lin('#4E545B'), 1), (*lin('#C9D5E4'), 1)
    L(mx.outputs[0], p.inputs['Base Color'])
    p.inputs['Roughness'].default_value = 0.85
    road = bpy.data.materials.new('t_droga')
    road.use_nodes = True
    road.node_tree.nodes['Principled BSDF'].inputs['Base Color'].default_value = (*lin('#5F6470'), 1)
    V, F, M = [], [], []
    st = 3.0
    xs = [st * i for i in range(-100, 101)]
    ys = [st * i for i in range(-200, 100)]
    for x in xs:
        for y in ys:
            e = smooth(0, 60, min(x - xs[0], xs[-1] - x, y - ys[0], ys[-1] - y))
            V.append((x, y, ground(x, y) * e - 4.3 * (1 - e)))
    k = len(ys)
    for i in range(len(xs) - 1):
        for j in range(k - 1):
            F.append((i * k + j, (i + 1) * k + j, (i + 1) * k + j + 1, i * k + j + 1))
            M.append(0)
    me = bpy.data.meshes.new('t_teren')
    me.from_pydata(V, [], F)
    me.materials.append(m)
    me.materials.append(road)
    for f, mi in zip(me.polygons, M):
        f.material_index, f.use_smooth = mi, True
    coll.objects.link(bpy.data.objects.new('t_teren', me))
    V, F = [], []
    for pts, hw in zip(ROADS, (5, 4)):
        for a, b in zip(pts, pts[1:]):
            a, b = Vector(a), Vector(b)
            n = max(1, int((b - a).length / 4))
            t = (b - a).normalized()
            side = Vector((-t.y, t.x)) * hw
            for i in range(n):
                q = []
                for u, w in ((i / n, -1), (i / n, 1), ((i + 1.15) / n, 1), ((i + 1.15) / n, -1)):
                    g = a + (b - a) * u + side * w * (1 + 0.12 * math.sin(i * 1.7 + w)) - Vector(AT)
                    q.append((-CS * g.x + SN * g.y, SN * g.x + CS * g.y))
                if all(xs[0] + 60 < x < xs[-1] - 60 and ys[0] + 60 < y < ys[-1] - 60 for x, y in q):
                    F.append(tuple(range(len(V), len(V) + 4)))
                    V += [(x, y, ground(x, y) + 0.9) for x, y in q]
    me = bpy.data.meshes.new('t_droga')
    me.from_pydata(V, [], F)
    me.materials.append(road)
    coll.objects.link(bpy.data.objects.new('t_droga', me))
    # the plain beyond, a rim of peaks
    rr = random.Random(2)
    far = [(3000 * math.cos(2 * math.pi * i / 32), 3000 * math.sin(2 * math.pi * i / 32), -4) for i in range(32)]
    me = bpy.data.meshes.new('t_dal')
    me.from_pydata(far, [], [tuple(range(32))])
    me.materials.append(m)
    coll.objects.link(bpy.data.objects.new('t_dal', me))
    V, F = [], []
    for i in range(46):
        a = 2 * math.pi * (i + rr.uniform(-0.3, 0.3)) / 46
        d, h, w = rr.uniform(640, 1000), rr.uniform(110, 300), rr.uniform(120, 220)
        o = len(V)
        n = 9
        for ring, (q, z) in enumerate(((1.0, -8), (0.62, 0.36), (0.3, 0.72))):
            for t in range(n):
                b = 2 * math.pi * t / n
                kq = q * w * rr.uniform(0.72, 1.2)
                V.append((d * math.cos(a) + kq * math.cos(b), d * math.sin(a) + kq * math.sin(b), z if ring == 0 else h * z * rr.uniform(0.85, 1.15)))
        V.append((d * math.cos(a), d * math.sin(a), h))
        for ring in range(2):
            F += [(o + ring * n + t, o + ring * n + (t + 1) % n, o + (ring + 1) * n + (t + 1) % n, o + (ring + 1) * n + t) for t in range(n)]
        F += [(o + 2 * n + t, o + 2 * n + (t + 1) % n, o + 3 * n) for t in range(n)]
    me = bpy.data.meshes.new('t_gory')
    me.from_pydata(V, [], F)
    m2 = m.copy()
    r2 = next(q for q in m2.node_tree.nodes if q.type == 'VALTORGB')
    r2.color_ramp.elements[0].position, r2.color_ramp.elements[1].position = 0.5, 0.56
    me.materials.append(m2)
    coll.objects.link(bpy.data.objects.new('t_gory', me))


def player(x, y, z, rz, k=0):
    m = ('c_man', 'c_man2', 'c_man3')[k % 3]
    with place((x, y, z), rz=rz):
        for sx in (-1, 1):
            box('c_futro', (sx * 0.5, 0, 1), (0.9, 0.9, 2))
            box(m, (sx * 1.5, 0, 3), (0.9, 0.9, 2))
        box(m, (0, 0, 3), (2, 1, 2))
        box('c_skora', (0, 0, 4.6), (1.2, 1.2, 1.2))


def boss(x, y, rz):
    """Hrimvald's volume: 68 to the crown, shoulders at (+-14.5, 47), the wrists at 22 (anim-hrimvald/poses.luau)."""
    with place((x, y, 0), rz=rz):
        for sx in (-1, 1):
            limb('c_futro', (sx * 5, 0, 27), (sx * 8, -2, 14), 5.4, 4.6, 7)
            limb('c_pas', (sx * 8, -2, 14), (sx * 9, 1, 1), 4.4, 3.8, 7)
            hull('c_futro', [(sx * 9 + a, b, c) for a in (-3.8, 3.8) for b, c in ((-7, 0), (4, 0), (-6, 2.4), (3, 5))])
            limb('c_boss', (sx * 14.5, 1, 47), (sx * 20, 0, 34), 5.2, 4, 7)
            limb('c_boss', (sx * 20, 0, 34), (sx * 20, -7, 22), 3.8, 3.2, 7)
            limb('c_pas', (sx * 20, -1.5, 32), (sx * 20, -5.6, 25), 4.6, 4.2, 7)
            rock('c_boss', (sx * 20, -8, 19), (4, 4, 4.4), 3, 10)
            rock('c_futro', (sx * 14, 1, 48.6), (8, 7.4, 5), 4 + sx, 11)
            rock('c_lod', (sx * 15, -0.6, 51), (6.4, 6, 3.6), 6 + sx, 10)
            for a, b, h in ((13, 0, 8), (17.5, 1, 9.5), (20.5, -1, 6)):
                spike('c_lod', (sx * a, b, 51), h, 2.0, (sx * 2.4, 1), 4, int(a))
        hull('c_futro', [(-8, -5, 25), (8, -5, 25), (-8, 5, 25), (8, 5, 25), (-13, -6, 44), (13, -6, 44), (-13, 7, 45), (13, 7, 45), (-7, -4, 52), (7, -4, 52), (0, 7, 52)])
        hull('c_pas', [(a, b, z) for a, b in ((-8.6, -5.8), (8.6, -5.8), (-8.6, 5.8), (8.6, 5.8)) for z in (26, 30.5)])
        hull('c_futro', [(-7, -5.6, 27), (7, -5.6, 27), (-6, -6.4, 14), (0, -7, 11), (6, -6.4, 14), (0, -4, 27)])
        hull('c_futro', [(-12, 7, 50), (12, 7, 50), (-16, 12, 6), (16, 12, 6), (-13, 9, 6), (13, 9, 6), (0, 6, 50)])       # the cloak
        rock('c_boss', (0, -4, 56.5), (5, 5.4, 6), 5, 12)
        hull('c_broda', [(-5, -7, 55.4), (5, -7, 55.4), (-5.4, -9, 47), (5.4, -9, 47), (-2.6, -9, 36), (2, -9, 33), (-3, -4, 54), (3, -4, 54)])
        for sx in (-1, 1):
            hull('c_broda', [(sx * a, b, z) for a, b, z in ((3.6, -5, 60), (5.8, -3, 60), (4, 1, 60), (4.4, -6, 47), (7.4, -4, 46), (5, 1, 48))])
        cyl('c_pas', (0, -4, 60), 5.6, 2.2, 9, 5.9)
        for i in range(9):
            a = math.radians(-120 + 30 * i)
            spike('c_lod', (5 * math.sin(a), -4 - 5 * math.cos(a), 61.6), 7.4 - abs(i - 4) * 0.7, 1.35, (1.6 * math.sin(a), -math.cos(a)), 4, i)
        for sx in (-1, 1):
            rock('c_oko', (sx * 1.9, -9.0, 57.4), (0.9, 0.5, 0.5), 2, 8)


def figures(coll, fig):
    names = []

    def g(n):
        group(n, [((0, 0, 0), 0, (1, 1, 1))])
        names.append(n)
    if fig != 'pusto':
        g('gracze')
        crowd = {'droga': [(-46, -436, 10), (-40, -430, 0), (-48, -425, 5)], 'droga2': [(-4, -300, 5), (-12, -296, 0), (-7, -290, 0)], 'boczne': [(*(Vector(polar(r, 83)) + Vector((0, w))), a) for r, w, a in
                                        ((139, 6, 90), (136, -3, 95), (131, 12, 85), (128, 2, 90), (124, -9, 80), (118, 7, 90), (113, -3, 100), (107, 10, 90), (101, 1, 90), (95, -8, 85))],
                 'wejscie': [(11, -72, 180), (-12, -66, 185), (19, -62, 170), (-22, -70, 175), (3, -50, 180)],
                 'boss': [(9, -52, 0), (-13, -47, 0), (22, -38, 30), (-30, -30, -40), (2, -62, 0), (34, -14, 60), (-38, 6, -90), (14, -66, 0), (-20, -62, 0), (30, 30, 130)],
                 'zblizenie': [(-9, 40, 0), (4, 34, 10)]}.get(fig, [])
        for i, (x, y, a) in enumerate(crowd):
            player(x, y, max(0, ground(x, y)), a, i)
    if fig in ('boss', 'wejscie', 'droga', 'droga2', 'boczne'):
        g('hrimvald')
        boss(0, 8, 90 if fig == 'boczne' else 0)
    if fig == 'boss':
        g('krag')
        for x, y, q, m in ((6, -26, 16, 't_cios'), (-34, 10, 9, 't_mroz'), (36, 22, 9, 't_mroz')):
            P = [(x + k * q * math.cos(2 * math.pi * i / 40), y + k * q * math.sin(2 * math.pi * i / 40), 0.16) for k in (1, 0.92) for i in range(40)]
            faces(m, P, [(i, (i + 1) % 40, (i + 1) % 40 + 40, i + 40) for i in range(40)])
    return [o for n in names if BM[n] for o in make(n, coll, 'tlo_')]


LAMPS = [                                            # the game's lamps: position, colour, range, brightness, watts here
    ((-30, -87, 17), '#FFA04A', 48, 2.4, 60000), ((30, -87, 17), '#FFA04A', 48, 2.4, 60000),
    *[((*side_fire(d, k)[:2], 15), '#FFA04A', 40, 2.2, 34000) for d, k in SIDE],
    ((0, 122, 30), '#58C8FF', 60, 3.4, 210000), ((-34, 91, 24), '#58C8FF', 50, 2.6, 60000), ((34, 91, 24), '#58C8FF', 50, 2.6, 60000),
    ((0, 116, 168), '#7FD6FF', 45, 2.0, 30000),        # the stone at the top; nothing lights the niche behind his head
]


def lights(coll):
    def add(kind, p, w, hx, size, tg=None):
        L = bpy.data.lights.new('l', kind)
        L.energy, L.color = w, lin(hx)
        if kind == 'SUN':
            L.angle = size
        else:
            L.shadow_soft_size = size
        o = bpy.data.objects.new('l', L)
        o.location = p
        if tg:
            o.rotation_euler = (Vector(tg) - Vector(p)).to_track_quat('-Z', 'Y').to_euler()
        coll.objects.link(o)
    assert len(LAMPS) <= 10
    for p, hx, _, _, w in LAMPS:
        add('POINT', p, w * float(arg('--lamps', '0.5')), hx, 2.5)
    s = [float(v) for v in arg('--sun', '-90,-120,75').split(',')]
    add('SUN', s, float(arg('--sunw', '3.6')), '#FFE2CC', 0.02, (0, 0, 0))    # the low evening sun from the west


def render_all(tlo):
    sc = bpy.context.scene
    sc.render.engine = 'CYCLES'
    sc.cycles.device = 'CPU'
    sc.cycles.samples = int(arg('--samples', '32'))
    sc.cycles.use_denoising = True
    sc.cycles.max_bounces = 4
    sc.cycles.diffuse_bounces = 2
    sc.cycles.sample_clamp_indirect = 4
    sc.render.threads_mode = 'FIXED'
    sc.render.threads = 4
    sc.render.resolution_x, sc.render.resolution_y = 1280, 720
    sc.render.resolution_percentage = int(arg('--res', '100'))
    sc.render.image_settings.file_format = 'JPEG'
    sc.render.image_settings.quality = 92
    sc.view_settings.view_transform = 'AgX'
    sc.view_settings.look = 'AgX - Medium High Contrast'
    sc.view_settings.exposure = float(arg('--exposure', '0.5'))
    w = bpy.data.worlds.new('w')
    sc.world = w
    w.use_nodes = True
    nt = w.node_tree
    N, L = nt.nodes.new, nt.links.new
    tc, sep, ramp = N('ShaderNodeTexCoord'), N('ShaderNodeSeparateXYZ'), N('ShaderNodeValToRGB')
    L(tc.outputs['Generated'], sep.inputs[0])
    L(sep.outputs[2], ramp.inputs[0])
    e = ramp.color_ramp.elements
    e[0].position, e[0].color = 0.0, (*lin('#A99DB4'), 1)
    e[1].position, e[1].color = 0.5, (*lin('#1B315E'), 1)
    for pos, hx in ((0.08, '#8E95BA'), (0.22, '#4B679C')):
        e.new(pos).color = (*lin(hx), 1)
    L(ramp.outputs[0], nt.nodes['Background'].inputs[0])
    nt.nodes['Background'].inputs[1].default_value = float(arg('--sky', '2.0'))
    cam = bpy.data.objects.new('cam', bpy.data.cameras.new('cam'))
    cam.data.clip_end = 4000
    sc.collection.objects.link(cam)
    sc.camera = cam
    shots = [('droga', (-50, -460, 9), (2, 20, 72), 36), ('wejscie', (5, -118, 15), (0, 40, 54), 17), ('boss', (-70, -300, 330), (0, 40, 34), 25),
             ('zblizenie', (-34, -44, 9), (6, 96, 36), 27), ('boczne', (172, 38, 25), (0, -2, 25), 20), ('droga2', (-9, -326, 9), (0, 20, 64), 24),
             ('plecy', (75, -215, 14), (55, -92, 48), 26),
             ('pusto', (-113.5, 15, 11), (-125, 40, 8.4), 25)]
    if arg('--cam'):
        v = [float(t) for t in arg('--cam').split(',')]
        shots = [(arg('--fig', 'boss'), v[:3], v[3:6], v[6])]
    only = arg('--shots', '12345678')
    for i, (fig, loc, tg, lens) in enumerate(shots, 1):
        if str(i) not in only:
            continue
        obs = figures(tlo, fig)
        cam.location = loc
        cam.rotation_euler = (Vector(tg) - Vector(loc)).to_track_quat('-Z', 'Y').to_euler()
        cam.data.lens = lens
        sc.render.filepath = os.path.join(OUT, f'{VER}_{i}.jpg')
        bpy.ops.render.render(write_still=True)
        for o in obs:
            bpy.data.objects.remove(o)


def checks(obs):
    """The arena's contract on the finished meshes."""
    tall = 0
    for o in obs:
        W = o.matrix_world
        P = [W @ v.co for v in o.data.vertices]
        tall = max(tall, max(p.z for p in P))
        bad = [math.hypot(p.x, p.y) for p in P if math.hypot(p.x, p.y) < 78 and p.z > 0.11]
        if bad:
            print('CONTRACT: over the floor inside 78:', o.name, len(bad), 'nearest', round(min(bad), 1))
    # two cracks between the thrones are closed by ice (rubble)
    # the ways in: a player's column 0.5..12 high must be free along each axis
    for d in (180, *LANES):
        free = (99,)
        a = math.radians(d)
        ax, sd = Vector((math.sin(a), math.cos(a))), Vector((math.cos(a), -math.sin(a)))
        for o in obs:
            W = o.matrix_world
            for v in o.data.vertices:
                p = W @ v.co
                q = Vector((p.x, p.y))
                if 78 < q.dot(ax) < 175 and 1.5 < p.z - max(0, ground(p.x, p.y)) < 14:
                    free = min(free, (abs(q.dot(sd)), o.name, round(q.dot(ax))))
        print(f'WAY {d}: free half width', free)
    print(f'TOP {tall:.1f}')
    near = sorted((min(road_dist(*(o.matrix_world @ v.co).to_2d()) for v in o.data.vertices if (o.matrix_world @ v.co).z < 25), o.name) for o in obs if min((o.matrix_world @ v.co).z for v in o.data.vertices) < 25)
    print('ROAD nearest to its middle:', [(round(d, 1), n) for d, n in near[:5]])


def main():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    sc = bpy.context.scene
    for f in (thrones, crowns, barrow, lid, high_throne, vassals, gate, rubble, floor):
        f()
    model = bpy.data.collections.new('KURHAN')
    sc.collection.children.link(model)
    obs, lines, placed, uniq = [], [], 0, 0
    names = list(BM)
    for g in names:
        o = make(g, model)
        t = tri(o[0].data)
        obs += o
        placed += t * len(o)
        uniq += t
        lines.append(f'{PRE}{g} tri={t} x{len(o)} mat={",".join(m.name for m in o[0].data.materials)}')
    scene = sum(len(o.data.materials) for o in obs)
    lines.insert(0, f'{VER} meshes={len(names)} scene_parts={scene} unique={uniq} placed={placed} max={max(tri(o.data) for o in obs)}')
    print('\n'.join(lines))
    bpy.context.view_layer.update()
    checks(obs)
    if '--no-export' not in argv:
        open(os.path.join(OUT, f'{VER}_stats.txt'), 'w').write('\n'.join(lines) + '\n')
        with open(os.path.join(OUT, f'teren_{VER}.csv'), 'w') as f:
            f.write('# relief: Blender x -240..160 (columns), y -460..230 (rows), rot 108, step 5; studs over y 32\n')
            for y in range(-460, 231, 5):
                f.write(','.join(f'{ground(x, y):.1f}' for x in range(-240, 161, 5)) + '\n')
        for o in obs:
            o.select_set(True)
        bpy.context.view_layer.objects.active = obs[0]
        bpy.ops.export_scene.gltf(filepath=os.path.join(OUT, VER + '.glb'), use_selection=True, export_yup=True, export_format='GLB')
    if '--no-render' not in argv:
        tlo = bpy.data.collections.new('TLO')
        sc.collection.children.link(tlo)
        world_mesh(tlo)
        lights(tlo)
        render_all(tlo)


main()
