"""Cmentarzysko Mamutów v02 (swiat.cmentarzysko-mamutow): the Mammoth Graveyard on the open tundra of Lodowe Szczyty
(Frostpeak, lvl 80-95), a hunting ground.

A vast snowy hollow where the ancient giant mammoths came to die. A ring of wind-packed snow banks with frozen rocks
and snowed pines closes the hollow; the tundra road enters from the south through a gate of two giant planted tusks
(warm lanterns at their feet). In the middle, half sunk in snow and blue ice, the colossal skull: a domed cranium
taller than a house with two great tusks that curve forward and up into an arch you walk under. Around it three
huge bleached skeletons: one lying belly-down whose ribcage is a walkable bone tunnel (two ribs missing on each side
make the doorways), one collapsed and broken with snapped ribs sticking out of the snow, one sunk in an ice field.
Scattered bones: jaws, leg bones, lone tusks, vertebrae. In the south-east the tusk hunters' remains: a lean-to of
ribs under frozen hides (its lantern still burns), an abandoned sled loaded with tusks, broken spears, a cold fire
ring and a tripod of leg bones with a bone wind-chime; bone totems of invented design (stone cairn, vertebra stack,
ochre bands, a small skull with curled tusks) stand at the entrance and on the rim. Ice shards, a frozen meltwater
pool, snowdrifts. Wide open snowfields between the bones are left free for monster packs. Clean old bone only.

v02 (review of 2026-12-24, 64 points): the great skull and the tusks sculpted (../rzezba.py: distance fields), snow
and icicles on the bones, old ice grown through the skull, the hunters' work place (tusk saw, carvers' bench, hide frame,
a live fire), smooth gate tusks, no faces in the terrain's plane in the ring's gaps.

Units: 1 Blender unit = 1 stud. Origin = centre of the hollow at ground level (z 0 = flat terrain; the hollow is made
by the modelled snow banks of the rim, nothing goes below -0.5). The approach (tundra road) comes from -Y (game +Z).
Blender Z up, the GLB is Y up. One object per element group (mamuty_<group>), each with its own material slots,
object origin = bottom centre; the 1-stud marker cube `world_mammoth_graveyard_01__ref` sits at the scene origin.

    /tmp/bpyenv/bin/python build.py --ver v02 [--no-render] [--samples 24] [--shots 1234] [--pct 100]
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

argv = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else sys.argv[1:]


def arg(name, default=None):
    return argv[argv.index(name) + 1] if name in argv else default


HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, '..'))
import rzezba as rzb  # noqa: E402

VER = arg('--ver', 'v02')
SAMPLES = min(24, int(arg('--samples', '24')))
RENDER = '--no-render' not in argv
PCT = int(arg('--pct', '100'))
REF = 'world_mammoth_graveyard_01'
PREFIX = 'mamuty_'

PAL = {
    # snow and ice (style C: snow #DCE5F0)
    'snieg': '#E4EAF2', 'snieg2': '#D2DCE8', 'snieg3': '#BCC8D8', 'lod': '#A8D2E6', 'lod2': '#6EA4C6', 'lod3': '#4A7EA6',
    'lod_tafla': '#8EB8D0', 'lod_blask': '#9FE4FF',
    # bone: bleached old ivory, a cooler grey bone, dark sockets
    'kosc': '#D8C8A4', 'kosc2': '#BEAC88', 'kosc3': '#A89878', 'kiel': '#E6D4AC', 'kiel2': '#B89C70', 'oczodol': '#262A33', 'rysa': '#6F6350',
    # frozen rock, gravel, pines (style C)
    'skala': '#5C6168', 'skala2': '#4E545B', 'skala3': '#6E737A', 'zwir': '#7E7B76',
    'sosna': '#24442F', 'sosna2': '#203C2A', 'sosna3': '#2B4C35', 'kora': '#4A3A2E',
    # hunters: hides, fur, wood, rope, ochre, lantern
    'skora': '#8A6A4C', 'skora2': '#6E5440', 'futro': '#9A8A74', 'futro2': '#5E4E40', 'drewno': '#5E4A38',
    'belki': '#3B2A1F', 'lina': '#A8946C', 'ochra': '#9A5A36', 'krzemien': '#3E4048', 'wegiel': '#221F1E',
    'popiol': '#8A8784', 'metal': '#3A3836', 'ogien': '#FFB35C', 'zar': '#FF7A30',
}
EMIT = {'ogien': 4.0, 'zar': 3.0, 'lod_blask': 0.6}
ROUGH = {'lod': 0.18, 'lod2': 0.18, 'lod3': 0.2, 'lod_tafla': 0.06, 'lod_blask': 0.2, 'metal': 0.5, 'snieg': 0.95,
         'kiel': 0.55, 'kiel2': 0.6}
METAL = {'metal': 0.5}
CTX = {'c_snow': '#D6DEEA', 'c_snow2': '#C4CFDE', 'c_trail': '#C2C9D5', 'c_rock': '#4E545B', 'c_rock2': '#5C6168',
       'c_far': '#8A96B2', 'c_far2': '#7C88A6', 'c_cap': '#E4EAF4', 'c_pine': '#1E3A2A', 'c_man': '#C22A22'}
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
            nf = b.faces.new([mp[v] for v in f.verts])
            nf.smooth = f.smooth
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

def lantern(c, size=1.0, light=True, hang=0.0):
    x, y, z = c
    s = size
    if hang:
        beam('metal', (x, y, z + 0.7 * s), (x, y, z + 0.7 * s + hang), 0.08)
    cyl('metal', (x, y, z + 0.5 * s), 0.55 * s, 0.4 * s, 4, 0.1 * s, (0, 0, math.pi / 4))
    box('ogien', (x, y, z), (0.62 * s, 0.62 * s, 0.9 * s))
    for dx in (-1, 1):
        for dy in (-1, 1):
            box('metal', (x + dx * 0.34 * s, y + dy * 0.34 * s, z), (0.1 * s, 0.1 * s, 1.0 * s))
    box('metal', (x, y, z - 0.5 * s), (0.75 * s, 0.75 * s, 0.15 * s))
    if light:
        LIGHTS.append((tuple(XF @ Vector((x, y, z))), 240 * s * s, (1.0, 0.66, 0.34)))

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

def ash_drift(c, L, W, h, rz, seed, m='popiol'):
    """Low asymmetric ash drift / dune: wide flat base, crest pushed to the lee side."""
    rr = random.Random(seed)
    pts = []
    for i in range(12):
        a = 2 * math.pi * i / 12
        k = rr.uniform(0.85, 1.08)
        pts.append((L * math.cos(a) * k, W * math.sin(a) * k, -0.25))
    for t in (-0.55, -0.2, 0.2, 0.55):
        pts.append((t * L, W * 0.35 + rr.uniform(-0.1, 0.1) * W, h * (1 - 1.2 * t * t) * rr.uniform(0.85, 1.0)))
    for t in (-0.75, 0.0, 0.7):
        pts.append((t * L, -W * 0.45, h * 0.35 * (1 - t * t)))
    for i in range(10):
        a = 2 * math.pi * i / 10
        pts.append((0.68 * L * math.cos(a), 0.6 * W * math.sin(a) + 0.1 * W, h * 0.5 * rr.uniform(0.9, 1.05)))
    hull(m, pts, mtx(c, (0, 0, rz)))


def sack(c, s=1.0, rot=(0, 0, 0), seed=0, m='worek'):
    x, y, z = c
    blob(m, (x, y, z + 0.9 * s), (0.95 * s, 0.85 * s, 0.95 * s), seed, 12, rot)
    cyl(m, (x, y, z + 1.6 * s), 0.35 * s, 0.6 * s, 5, 0.5 * s, rot)
    cyl('lina', (x, y, z + 1.65 * s), 0.38 * s, 0.14 * s, 5, None, rot)



# ---------------------------------------------------------------- extra primitives (snow world)
def faces(m, polys, hint=None):
    """Open surface from point loops; hint (Vector or f(centroid)->Vector) says which side the normal faces."""
    b = bmesh.new()
    for p in polys:
        vs = [b.verts.new(Vector(q)) for q in p]
        try:
            f = b.faces.new(vs)
        except ValueError:
            continue
        f.normal_update()
        if hint is not None:
            c = f.calc_center_median()
            h = hint(c) if callable(hint) else Vector(hint)
            if f.normal.dot(h) < 0:
                f.normal_flip()
    merge(b, m)


def grid(m, rows, hint=(0, 0, 1), mats=None, back=None):
    """Quads between consecutive rows (equal length point lists). back = offset vector for a reversed underside."""
    polys = []
    ms = []
    for i in range(len(rows) - 1):
        for j in range(len(rows[i]) - 1):
            polys.append([rows[i][j], rows[i][j + 1], rows[i + 1][j + 1], rows[i + 1][j]])
            ms.append(mats(i, j) if mats else m)
    for mm in sorted(set(ms)):
        faces(mm, [p for p, q in zip(polys, ms) if q == mm], hint)
    if back is not None:
        bk = Vector(back)
        faces(back_m(m), [[tuple(Vector(q) + bk) for q in p] for p in polys], tuple(-Vector(hint)))


def back_m(m):
    return m


def tube(m, pts, radii, n=6, twist=0.0, smooth=False):
    """Swept tube along a polyline with per-point radius (closed, capped) - tusks, ribs."""
    pts = [Vector(p) for p in pts]
    sc = XF.to_scale()[0]
    if max(radii) * sc < 0.45:      # thin tubes (cords, small tusks) get fewer sides
        n = min(n, 4)
    elif max(radii) * sc < 0.9:
        n = min(n, 5)
    rings = []
    prev = None
    for i, p in enumerate(pts):
        if i == 0:
            t = pts[1] - pts[0]
        elif i == len(pts) - 1:
            t = pts[-1] - pts[-2]
        else:
            t = (pts[i + 1] - pts[i]).normalized() + (pts[i] - pts[i - 1]).normalized()
        t.normalize()
        if prev is None:
            ref = Vector((0, 0, 1)) if abs(t.z) < 0.9 else Vector((1, 0, 0))
            u = t.cross(ref).normalized()
        else:
            u = (prev - t * prev.dot(t)).normalized()
        v = t.cross(u)
        prev = u
        r = max(radii[i], 0.03)
        rings.append([p + (u * math.cos(2 * math.pi * k / n + twist) + v * math.sin(2 * math.pi * k / n + twist)) * r
                      for k in range(n)])
    b = bmesh.new()
    V = [[b.verts.new(q) for q in ring] for ring in rings]
    for i in range(len(V) - 1):
        for k in range(n):
            k2 = (k + 1) % n
            b.faces.new([V[i][k], V[i][k2], V[i + 1][k2], V[i + 1][k]]).smooth = smooth
    b.faces.new(V[0])
    b.faces.new(list(reversed(V[-1])))
    bmesh.ops.recalc_face_normals(b, faces=b.faces)
    merge(b, m)


def bez(p0, p1, p2, p3, k):
    """k points on a cubic Bezier."""
    out = []
    for i in range(k):
        t = i / (k - 1)
        a = (1 - t) ** 3
        bb = 3 * (1 - t) ** 2 * t
        c = 3 * (1 - t) * t * t
        d = t ** 3
        out.append(tuple(a * Vector(p0)[j] + bb * Vector(p1)[j] + c * Vector(p2)[j] + d * Vector(p3)[j] for j in range(3)))
    return out


def lerp(a, b, k):
    return [a + (b - a) * i / (k - 1) for i in range(k)]


def drift(c, L, W, h, rz, seed, m='snieg'):
    ash_drift(c, L, W, h, rz, seed, m)


def snowrock(c, s, seed, cap=0.55, m='skala'):
    """Frozen rock with a snow cap (flat-bottomed white hull on the upper part)."""
    rock(m, c, s, seed, 11, flat=0.3)
    rr = random.Random(seed + 7)
    x, y, z = c
    hull('snieg', [(x + s[0] * 0.8 * math.cos(a) * rr.uniform(0.75, 1.0), y + s[1] * 0.8 * math.sin(a) * rr.uniform(0.75, 1.0),
                    z + s[2] * cap) for a in [i * 2 * math.pi / 7 for i in range(7)]] +
         [(x + s[0] * 0.35 * math.cos(a), y + s[1] * 0.35 * math.sin(a), z + s[2] * (0.98 + rr.uniform(0, 0.1)))
          for a in [i * 2 * math.pi / 5 + 0.3 for i in range(5)]])


def shard(c, h, r, tilt, seed, m='lod'):
    """Ice shard: thin faceted prism to a point, leaning."""
    rr = random.Random(seed)
    x, y, z = c
    n = 5
    pts = [(r * math.cos(2 * math.pi * i / n) * rr.uniform(0.75, 1.1), r * math.sin(2 * math.pi * i / n) * rr.uniform(0.75, 1.1), -0.6)
           for i in range(n)]
    pts += [(r * 0.7 * math.cos(2 * math.pi * i / n + 0.4), r * 0.7 * math.sin(2 * math.pi * i / n + 0.4), h * 0.55) for i in range(n)]
    pts.append((rr.uniform(-0.2, 0.2) * r, rr.uniform(-0.2, 0.2) * r, h))
    hull(m, pts, mtx((x, y, z), (tilt * math.cos(seed), tilt * math.sin(seed), rr.uniform(0, 6.28))))


def crystal(c, h, r, ax, ay, seed, m='lod'):
    """a six-sided ice crystal: straight sides, a cut slanting point; leaning by ax, ay"""
    rr = random.Random(seed)
    n = 6
    k = [rr.uniform(0.82, 1.12) for _ in range(n)]
    pts = []
    for i in range(n):
        a = 2 * math.pi * i / n
        x, y = r * k[i] * math.cos(a), r * k[i] * math.sin(a)
        pts += [(x * 0.8, y * 0.8, -1.0), (x, y, h * 0.42), (x * 0.86, y * 0.86, h * (0.78 + 0.07 * math.sin(a + seed)))]
    pts.append((r * 0.15, -r * 0.1, h))
    hull(m, pts, mtx(c, (ax, ay, rr.uniform(0, 1))))


def ice_cluster(c, s, seed, k=6, glow=True):
    rr = random.Random(seed)
    x, y, z = c
    for i in range(k):
        a = rr.uniform(0, 6.28)
        d = rr.uniform(0, 1.8) * s * (0 if i == 0 else 1)
        h = s * rr.uniform(2.5, 5.5) * (1.4 if i == 0 else 1)
        m = 'lod_blask' if (glow and i == 0) else ('lod', 'lod2', 'lod')[i % 3]
        shard((x + d * math.cos(a), y + d * math.sin(a), z), h, s * rr.uniform(0.45, 0.8), rr.uniform(0.1, 0.45), seed * 13 + i, m)
    drift((x, y, z), 2.6 * s, 2.0 * s, 0.8 * s, rr.uniform(0, 3), seed + 5, 'snieg2')


def pine(x, y, h, seed, z0=0.0):
    rr = random.Random(seed)
    limb('kora', (x, y, z0 - 0.6), (x, y, z0 + h * 0.3), 0.45 * h / 14, 0.3 * h / 14, 5)
    tiers = 4
    for k in range(tiers):
        zb = z0 + h * (0.16 + 0.2 * k)
        H = h * (0.36 - 0.03 * k)
        Rr = h * (0.3 - 0.06 * k) * rr.uniform(0.9, 1.1)
        rot = rr.uniform(0, 3)
        cyl(('sosna', 'sosna2', 'sosna3')[(k + seed) % 3], (x, y, zb), Rr, H, 7, 0.0, (0, 0, rot))
        cyl('snieg' if k % 2 else 'snieg2', (x, y, zb + H * 0.38), Rr * 0.66, H * 0.64 + 0.05, 7, 0.0, (0, 0, rot))


def longbone(m, a, b_, r):
    """Leg bone: shaft with knobbed ends."""
    a, b_ = Vector(a), Vector(b_)
    limb(m, a, b_, r, r * 0.8, 6)
    blob('kosc2', tuple(a), (r * 1.9, r * 1.7, r * 1.6), int(a.x * 7 + a.y * 3) % 97, 7)
    blob('kosc2', tuple(b_), (r * 1.6, r * 1.5, r * 1.4), int(b_.x * 5 + b_.y * 11) % 97, 7)


def vertebra(c, s, rz=0.0, spine=True):
    """Mammoth vertebra: body disc + spinous process pointing back (no side processes)."""
    x, y, z = c
    cyl('kosc', (x, y, z), 0.75 * s, 0.7 * s, 7, 0.65 * s, (math.pi / 2, 0, rz))
    if spine:
        beam('kosc2', (x, y, z + 0.4 * s), (x - math.sin(rz) * 0.6 * s, y + math.cos(rz) * 0.6 * s, z + 1.6 * s), 0.3 * s, 0.5 * s)


# ---------------------------------------------------------------- mammoth skull and tusks (v02: sculpted, rzezba.py)
TUSK_ARCH = [(3.8, -9.0, 1.5), (6.4, -13.2, 0.8), (9.8, -18.0, 1.4), (12.0, -22.6, 4.0), (12.2, -26.2, 8.4),
             (10.4, -28.6, 12.6), (7.4, -29.6, 15.2), (4.4, -28.8, 16.4), (2.1, -27.0, 16.0)]
TUSK_DOWN = [(3.8, -9.0, 1.5), (5.4, -12.4, 0.5), (7.6, -15.6, 0.45), (9.4, -18.4, 1.8), (9.6, -20.4, 4.2),
             (8.0, -21.2, 6.2), (5.8, -20.6, 7.0)]


def put(m, v, f, smooth=True):
    """a sculpted mesh (arrays) in the current frame; m: a material or a list, one per triangle"""
    if len(f) == 0:
        return
    ms = np.array([m] * len(f) if isinstance(m, str) else m)
    for mm in sorted(set(ms.tolist())):
        b = bmesh.new()
        vs = {}
        for t in f[ms == mm]:
            q = []
            for i in t:
                if i not in vs:
                    vs[i] = b.verts.new(Vector(v[i]))
                q.append(vs[i])
            try:
                b.faces.new(q).smooth = smooth
            except ValueError:
                pass
        merge(b, mm)


def curve(pts, k):
    """k points along the Catmull-Rom curve through pts, evenly by length"""
    P = [np.array(p, float) for p in pts]
    P = [2 * P[0] - P[1]] + P + [2 * P[-1] - P[-2]]
    out = []
    for i in range(1, len(P) - 2):
        for j in range(12):
            t = j / 12
            a, b, c, d = P[i - 1:i + 3]
            out.append(0.5 * (2 * b + (c - a) * t + (2 * a - 5 * b + 4 * c - d) * t * t + (3 * b - a - 3 * c + d) * t ** 3))
    out.append(P[-2])
    L = np.concatenate([[0], np.cumsum([np.linalg.norm(b - a) for a, b in zip(out, out[1:])])])
    return [tuple(np.array([np.interp(q, L, [o[x] for o in out]) for x in range(3)])) for q in np.linspace(0, L[-1], k)]


def big_tusk(pts, r0, r1, k=30, n=11, seed=0, bands=True):
    """a great tusk: the curve smooth, the girth swelling past the root, growth rings, a worn darker root and tip,
    long drying cracks along it"""
    p = curve(pts, k)
    rr = random.Random(seed)
    rad = []
    for i in range(k):
        t = i / (k - 1)
        r = (r0 * (1 + 0.08 * math.sin(math.pi * min(1, t * 2.2)))) * (1 - t ** 1.7) + r1 * t ** 1.7
        rad.append(r * (1 + (0.022 * (-1) ** i + rr.uniform(-0.01, 0.01) if bands else 0)))
    a, b = max(2, int(k * 0.13)), int(k * 0.86)
    tube('kiel2', p[:a + 1], rad[:a + 1], n, smooth=True)
    tube('kiel', p[a:b + 1], rad[a:b + 1], n, smooth=True)
    tube('kiel2', p[b:], [x * (0.995 if i == 0 else 1) for i, x in enumerate(rad[b:])], n, smooth=True)
    for j in range(5 if r0 > 1.2 else 0):      # drying cracks
        i0 = rr.randrange(2, k - 12)
        an = rr.uniform(0.2, 2.9)
        line = []
        for i in range(i0, i0 + rr.randrange(3, 6)):
            t = (Vector(p[i + 1]) - Vector(p[i - 1])).normalized()
            u = t.cross(Vector((0, 0, 1))).normalized()
            w = u.cross(t)
            line.append((Vector(p[i]) + (u * math.cos(an) + w * math.sin(an)) * rad[i] * 1.012, (u * math.cos(an) + w * math.sin(an))))
            an += rr.uniform(-0.08, 0.08)
        ribbon('kosc3', line, 0.035 * r0)
    return p, rad


def ribbon(m, line, w):
    """a crack: a tapering dark strip lying on a surface; line: (point, normal) pairs"""
    L, Rr = [], []
    for i, (q, n) in enumerate(line):
        a = line[max(0, i - 1)][0]
        b = line[min(len(line) - 1, i + 1)][0]
        s = (b - a).normalized().cross(n).normalized() * w * (0.0 if i in (0, len(line) - 1) else 1 - 0.6 * i / len(line))
        L.append(tuple(q + s + n * 0.03))
        Rr.append(tuple(q - s + n * 0.03))
    for i in range(len(line) - 1):
        nm = line[i][1]
        polys = [[L[i], L[i + 1], Rr[i + 1], Rr[i]]]
        if i == 0:
            polys = [[L[0], L[1], Rr[1]]]
        elif i == len(line) - 2:
            polys = [[L[i], L[i + 1], Rr[i]]]
        faces(m, polys, tuple(nm))


def crack(tree, pts, w, seed=0, m='oczodol', wob=0.35):
    """a crack running over a surface near the given points (snapped on to `tree`)"""
    rr = random.Random(seed)
    line = []
    dense = curve(pts, max(5, len(pts) * 3))
    for i, p in enumerate(dense):
        q = Vector(p) + (Vector([rr.uniform(-wob, wob) for _ in range(3)]) if 0 < i < len(dense) - 1 else Vector())
        h = tree.find_nearest(q)
        n = h[1]
        if n.dot(h[0] - Vector((0, 1.5, 5))) < 0:
            n = -n
        line.append((h[0], n))
    ribbon(m, line, w)


def nose_field(P):
    S = np.stack([np.abs(P[..., 0]), P[..., 1], P[..., 2]], -1)
    return rzb.smin(rzb.ball(P, (0, -4.7, 8.9), (1.55, 2.7, 1.15)), rzb.ball(S, (1.45, -4.7, 8.0), (1.0, 2.5, 1.35)), 0.6)


EYE = (5.35, -3.7, 6.0)


def skull_field(P):
    """the skull in its own units (14 wide, 17 high, the face to -y): the high domed cranium, the long tusk sheaths
    side by side, the wide nasal opening over them, the orbits under their brows, the cheek arches standing off"""
    X = np.sqrt(P[..., 0] ** 2 + 0.01)
    S = np.stack([X, P[..., 1], P[..., 2]], -1)
    f = rzb.ball(P, (0, 2.8, 8.2), (5.5, 5.6, 6.0))
    f = rzb.smin(f, rzb.ball(S, (1.75, 2.2, 12.4), (3.5, 4.0, 4.1)), 2.0)                    # the high dome
    f = rzb.smin(f, rzb.cone(P, (0, -0.4, 11.6), (0, -2.6, 8.6), 3.3, 3.1), 1.4)             # the forehead's slope
    f = rzb.smin(f, rzb.ball(S, (2.4, 0.2, 3.2), (3.4, 5.4, 4.0)), 1.6)                      # the upper jaw
    f = rzb.smin(f, rzb.ball(S, (3.4, 5.4, 6.2), (3.0, 2.6, 4.4)), 1.6)                      # the back's bulges
    sh = rzb.chain(S, [(1.7, -2.6, 7.6), (2.35, -5.2, 5.2), (3.1, -7.4, 3.1), (3.9, -9.2, 1.65)], [1.6, 1.85, 1.95, 2.1], 0.5)
    f = rzb.smin(f, sh, 0.6)
    f = rzb.smin(f, rzb.cone(P, (0, -3.2, 6.2), (0, -5.8, 2.6), 1.9, 1.5), 0.9)               # the plate between them
    f = rzb.smin(f, rzb.ball(rzb.rot(S, (3.95, -9.3, 1.6), rx=0.55, rz=0.45), (0, 0, 0), (2.5, 0.7, 2.4)), 0.35)  # the sheath's lip
    f = rzb.smin(f, rzb.chain(S, [(2.7, -3.5, 9.2), (4.3, -3.6, 8.3), (5.9, -2.5, 7.5), (6.3, -0.9, 6.9)], [0.5, 0.85, 0.9, 0.6], 0.4), 0.8)  # brow
    f = rzb.smin(f, rzb.ball(S, (4.6, -2.7, 5.9), (2.1, 1.9, 2.0)), 0.9)                     # the orbit's ring
    f = rzb.cut(f, rzb.ball(S, (5.9, 1.2, 7.2), (1.7, 2.4, 2.4)), 0.8)                        # the temple's hollow
    f = rzb.smin(f, rzb.chain(S, [(5.2, -2.6, 4.0), (6.9, -0.8, 3.8), (7.3, 1.5, 4.2), (6.0, 4.2, 5.3)], [0.85, 0.7, 0.65, 0.9], 0.4), 0.45)  # arch
    f = rzb.cut(f, rzb.ball(rzb.rot(S, EYE, rz=0.5), (0, 0, 0), (1.25, 1.9, 1.2)), 0.3)       # the orbit
    f = rzb.cut(f, nose_field(P), 0.35)
    f = rzb.smin(f, rzb.chain(P, [(0, -3.2, 9.9), (0, -4.7, 9.0)], [0.9, 0.4]), 0.4)          # the nasal bone's peg
    f = rzb.cut(f, rzb.cone(P, (0, -8.6, 1.6), (0, -6.0, 6.4), 0.9, 0.35), 0.6)              # the furrow between the sheaths
    f = rzb.smin(f, rzb.chain(S, [(0, 7.6, 11.6), (3.0, 7.3, 10.2), (5.0, 6.2, 7.4)], [0.8, 0.8, 0.6], 0.3), 0.8)  # the nape's crest
    f = rzb.cut(f, rzb.ball(S, (1.8, 9.4, 7.8), (1.7, 1.5, 2.3)), 0.8)                        # the neck's muscle pits
    f = rzb.cut(f, rzb.ball(P, (0, 8.6, 3.6), (1.15, 1.9, 1.2)), 0.3)
    f = rzb.smin(f, rzb.ball(S, (1.75, 8.0, 2.7), (0.95, 0.9, 1.1)), 0.3)
    return f + 0.10 * rzb.noise(P, 1.1, 3) + 0.04 * rzb.noise(P, 2.4, 8)


SKULLS = {}


def skull_shape(tris):
    """(the shape, its painted vertices, triangles, materials)"""
    if tris not in SKULLS:
        big = tris > 2000
        s = rzb.Shape(skull_field, (-9, -12.5, -0.6), (9, 10.5, 17.6), 0.26 if big else 0.4, tris)

        def dark(P):   # deep in the openings
            S = np.abs(P * [1, 0, 0]) + P * [0, 1, 1]
            eye = np.maximum(rzb.ball(rzb.rot(S, EYE, rz=0.5), (0, 0, 0), (1.5, 2.2, 1.45)), -3.95 - P[:, 1] + 0.12 * np.abs(P[:, 0]))
            return np.minimum(np.minimum(np.maximum(nose_field(P) - 0.3, -4.75 - P[:, 1]), eye),
                              np.maximum(rzb.ball(P, (0, 8.6, 3.6), (1.3, 2.1, 1.35)), P[:, 1] - 8.1))
        zones = [('oczodol', dark)]
        if big:   # weathered hollows
            zones.insert(0, ('kosc2', lambda P: P[:, 2] - 2.6 - 0.9 * rzb.noise(P, 0.55, 4)))
            zones.insert(1, ('kosc2', lambda P: rzb.ball(np.abs(P * [1, 0, 0]) + P * [0, 1, 1], (6.1, 1.3, 7.2), (2.1, 2.3, 2.1)) +
                             0.3 * rzb.noise(P, 0.8, 6)))
        SKULLS[tris] = (s,) + rzb.paint(s.v, s.f, zones, 'kosc')
    return SKULLS[tris]


def tusk(pts, r0, r1, sx, m='kiel', cut=None, k0=11):
    p = [(sx * x, y, z) for x, y, z in pts]
    q = curve(p, k0)
    rad = [r0 + (r1 - r0) * (i / (k0 - 1)) ** 1.3 for i in range(k0)]
    k = k0
    if cut:
        k = k0 // 2 + 1
    tube(m, q[:k], rad[:k], 6, smooth=True)
    if cut:  # snapped end: jagged darker stump
        e = Vector(q[k - 1])
        hull('kiel2', [tuple(e + Vector((random.Random(cut + i).uniform(-1, 1), random.Random(cut * 3 + i).uniform(-1, 1),
                                         random.Random(cut * 7 + i).uniform(-1, 1))) * rad[k - 1] * 0.9) for i in range(8)])


def mskull(c, rz_=0.0, s=1.0, tusks=('arch', 'arch'), seed=0, tilt=0.0, snow=True, tris=620):
    """Mammoth skull facing local -Y, in the size its place needs; tusks per side: 'arch', 'down', 'cut', None."""
    _, v, f, mats = skull_shape(tris)
    with place(c, rz=rz_, rx=tilt):
        with scaled(s):
            put(mats, v, f)
            for sx in (-1, 1):
                st = tusks[0 if sx < 0 else 1]
                if st == 'arch':
                    tusk(TUSK_ARCH, 1.7, 0.28, sx, k0=11 if tris > 300 else 7)
                elif st == 'down':
                    tusk(TUSK_DOWN, 1.65, 0.3, sx, k0=11 if tris > 300 else 7)
                elif st == 'cut':
                    tusk(TUSK_DOWN, 1.65, 0.3, sx, cut=4, k0=11 if tris > 300 else 7)
            if snow:
                hull('snieg', [(sx * 3.1, y, 14.4) for sx in (-1, 1) for y in (0.0, 3.8)] + [(sx * 1.3, y, 14.4) for sx in (-1, 1) for y in (-1.3, 5.2)] +
                     [(sx * 1.6, y, 17.2) for sx in (-1, 1) for y in (0.8, 3.0)])


# ---------------------------------------------------------------- skeletons
SPINE = [(-17.0, 1.2), (-14.0, 3.8), (-11.0, 6.0), (-7.0, 7.0), (-3.0, 7.6), (1.0, 8.4), (4.0, 8.8), (7.0, 8.0),
         (9.5, 6.6), (11.5, 5.4)]


def pelvis_field(P):
    """a pelvis: two flaring wings from the sacrum, the hip joints, the ring under it open"""
    S = np.stack([np.sqrt(P[..., 0] ** 2 + 0.01), P[..., 1], P[..., 2]], -1)
    f = rzb.ball(P, (0, 0.2, 0.1), (1.3, 2.2, 1.1))
    f = rzb.smin(f, rzb.ball(rzb.rot(S, (3.4, 0.7, 1.0), rx=0.35, ry=0.5, rz=-0.35), (0, 0, 0), (2.6, 0.55, 2.3)), 0.7)
    f = rzb.smin(f, rzb.chain(S, [(1.6, 1.0, 2.6), (3.6, 1.5, 3.2), (5.5, 1.0, 1.8)], [0.35, 0.5, 0.45], 0.2), 0.4)
    f = rzb.smin(f, rzb.chain(S, [(3.0, -0.4, -0.4), (3.3, -1.0, -1.8), (1.7, -1.7, -3.4), (0, -1.9, -3.6)], [0.95, 1.15, 0.75, 0.65], 0.3), 0.6)
    return rzb.cut(f, rzb.ball(S, (4.4, -1.2, -1.9), 0.8), 0.25) + 0.05 * rzb.noise(P, 1.4, 2)


def spine_z(y):
    for (y0, z0), (y1, z1) in zip(SPINE, SPINE[1:]):
        if y0 <= y <= y1:
            return z0 + (z1 - z0) * (y - y0) / (y1 - y0)
    return SPINE[-1][1]


def mammoth(c, rz, s, seed, sink=0.0, missing=(), snapped=(), skull_tusks=('down', 'down'), skull=True,
            ice=False, legs=True):
    """Whole skeleton lying belly-down (head local +Y): vertebrae with spines, ribcage tunnel, pelvis, shoulder
    blades, splayed legs, the skull at the front. missing / snapped: (side, rib index) pairs."""
    rr = random.Random(seed)
    with place(c, rz=rz):
        with scaled(s):
            z0 = -sink
            # spine
            ys = [-16.5 + i * 1.75 for i in range(17)]
            for i, y in enumerate(ys):
                z = spine_z(y) + z0
                sc = 1.0 if -12 < y < 9 else 0.75
                cyl('kosc' if i % 2 else 'kosc3', (0, y, z), 0.85 * sc, 1.35, 6, 0.8 * sc, (math.pi / 2, 0, 0))
                hgt = 3.2 if 0 < y < 7 else (2.2 if -6 < y <= 0 else 1.2)
                if y > -15:
                    beam('kosc2', (0, y, z + 0.4), (0, y - 0.8, z + 0.4 + hgt * sc), 0.32, 0.55)
                if i % 3 == 1:   # snow caps on the spine
                    hull('snieg', [(sx * 0.6, y + dy, z + 0.75) for sx in (-1, 1) for dy in (-1.4, 1.4)] +
                         [(0, y, z + 1.15)])
            # ribs (10 pairs) -> a tunnel 10 studs wide, ~7 high inside
            for i in range(10):
                y = -8.0 + i * 1.65
                zs = spine_z(y) + z0
                w = 1.0 - ((y + 0.5) / 10.5) ** 2 * 0.35
                for sx in (-1, 1):
                    if (sx, i) in missing:
                        continue
                    pts = [(sx * 0.7, y, zs - 0.2), (sx * 3.4 * w, y - 0.2, zs - 0.1), (sx * 5.5 * w, y - 0.5, zs * 0.66 + z0 * 0.3),
                           (sx * 6.1 * w, y - 0.8, zs * 0.34 + z0 * 0.6), (sx * 5.6 * w, y - 1.0, -0.6)]
                    pts = bez(pts[0], (sx * 4.6 * w, y - 0.2, zs + 0.3), (sx * 6.6 * w, y - 0.7, zs * 0.45),
                              (sx * 5.5 * w, y - 1.0, -0.6), 6)
                    rad = [0.42, 0.44, 0.42, 0.38, 0.34, 0.3]
                    if (sx, i) in snapped:
                        k = 3 + (i % 2)
                        tube('kosc' if i % 2 else 'kosc3', pts[:k], rad[:k], 5)
                        # the snapped lower part lying in the snow
                        q = Vector(pts[-1])
                        tube('kosc3', [(q.x + sx * 0.8, q.y + 0.6, 0.15), (q.x + sx * 2.6, q.y + 2.2, 0.2), (q.x + sx * 3.6, q.y + 4.4, 0.2)],
                             [0.36, 0.34, 0.3], 5)
                    else:
                        tube('kosc' if i % 2 else 'kosc3', pts, rad, 5, smooth=True)
                        # snow along the top of the rib
                        if i % 2 == 0:
                            tube('snieg', [(p[0], p[1], p[2] + 0.34) for p in pts[1:3]], [0.3, 0.26], 4)
            # pelvis (wide plate with wings) and shoulder blades
            zp = spine_z(-12) + z0
            if 'pelvis' not in SKULLS:
                SKULLS['pelvis'] = rzb.Shape(pelvis_field, (-6.4, -3.4, -4.4), (6.4, 3.0, 4.2), 0.34, 210)
            pv = SKULLS['pelvis']
            put('kosc2', pv.v + np.array([0, -12.0, zp]), pv.f)
            for sx in (-1, 1):
                zsc = spine_z(6) + z0
                hull('kosc2', [(sx * 3.6, 7.4, zsc - 0.6), (sx * 4.2, 4.6, zsc - 0.8), (sx * 5.6, 6.6, zsc - 4.4),
                               (sx * 5.9, 5.4, zsc - 4.6), (sx * 3.9, 6.2, zsc - 0.2), (sx * 5.0, 5.8, zsc - 2.6)])
                if legs:
                    # hind leg: femur down-out from the hip, shin along the ground; front leg the same at the shoulder
                    longbone('kosc', (sx * 4.4, -11.6, max(zp - 2.0, 0.6)), (sx * 8.2, -9.6, 0.5), 0.5)
                    longbone('kosc3', (sx * 8.6, -9.0, 0.35), (sx * 9.2, -4.2, 0.35), 0.38)
                    longbone('kosc', (sx * 5.6, 6.6, max(zsc - 4.6, 0.8)), (sx * 8.4, 8.4, 0.5), 0.52)
                    longbone('kosc3', (sx * 8.8, 9.2, 0.35), (sx * 9.4, 14.0, 0.35), 0.4)
                # snow banked along the flanks, burying rib ends and the belly line
                drift((sx * 6.2, -1.0, 0), 11.0, 2.6, 1.7 + rr.uniform(-0.2, 0.3), 1.5708 + sx * 0.05, seed + 20 + sx,
                      'snieg2' if sx > 0 else 'snieg')
            drift((0, -1.0, 0), 8.0, 3.2, 0.9, 1.5708, seed + 30, 'snieg')
            # tail vertebrae trailing into the snow
            for k in range(4):
                vertebra((rr.uniform(-0.3, 0.3), -18.0 - k * 1.1, 0.25 - 0.05 * k), 0.5 - 0.05 * k, rr.uniform(-0.3, 0.3), False)
            if skull:
                mskull((0, 15.4, 0.0 - sink * 0.5), math.pi, 0.5, skull_tusks, seed + 40, tilt=-0.1, tris=300)
            if ice:
                for k in range(2):
                    a = rr.uniform(0, 6.28)
                    ice_cluster((math.cos(a) * 8, rr.uniform(-12, 8), 0), 0.9, seed + 50 + k, 4, k == 0)


# ---------------------------------------------------------------- the hollow: rim banks, drifts, pool
RX, RY = 56.0, 50.0


def gap_w(a):
    """0 inside a gap of the rim, 1 on the full bank, eased in between (angles in degrees)."""
    out = 1.0
    for ca, hw, ease in ((-90.0, 15.0, 9.0), (72.0, 9.0, 8.0), (196.0, 6.0, 7.0)):
        d = abs((a - ca + 180) % 360 - 180)
        if d < hw:
            return 0.0
        if d < hw + ease:
            t = (d - hw) / ease
            out = min(out, t * t * (3 - 2 * t))
    return out


def rimpt(a, dr, rr):
    k = 1 + 0.05 * math.sin(3 * a + 0.4) + 0.03 * math.cos(7 * a + 1.1)
    return (math.cos(a) * (RX + dr) * k, math.sin(a) * (RY + dr) * k)


def rim():
    global G
    G = 'zaspy'
    n = 80
    rr = random.Random(3)
    hs = [max(1.4, 4.4 + 2.4 * math.sin(2 * i * 2 * math.pi / n + 0.6) + 1.6 * math.sin(5 * i * 2 * math.pi / n + 2.0) +
              0.9 * math.sin(11 * i * 2 * math.pi / n) + rr.uniform(-0.6, 0.6)) for i in range(n)]
    off = [2.5 * math.sin(3 * i * 2 * math.pi / n + 1.0) + 1.5 * math.sin(7 * i * 2 * math.pi / n) for i in range(n)]
    # loops: (radial offset, height fraction)
    prof = [(12.0, -0.06), (7.0, 0.42), (4.0, 0.86), (0.0, 1.0), (-2.2, 0.78), (-4.8, 0.36), (-7.5, -0.06)]
    rows = []
    for dr, hf in prof:
        row = []
        for i in range(n + 1):
            a = 2 * math.pi * (i % n) / n
            g = gap_w(math.degrees(a) if math.degrees(a) <= 270 else math.degrees(a) - 360)
            x, y = rimpt(a, dr * (0.6 + 0.4 * g) + off[i % n] * g, rr)
            row.append((x, y, (hs[i % n] * hf * g if hf > 0 else -0.3) - 0.7 * (1 - g)))
        rows.append(row)

    def mat(i, j):
        if i == 2 or i == 3:
            return 'snieg'
        if i == 0:
            return 'snieg3'
        return 'snieg2' if (j // 3) % 2 else 'snieg'
    # (v02: no faces in the gaps: they lay in the terrain's own plane there and flickered black)
    for j in range(n):
        if max(r[q][2] for r in rows for q in (j, j + 1)) < 0.05:
            continue
        for i in range(len(rows) - 1):
            faces(mat(i, j), [[rows[i][j], rows[i][j + 1], rows[i + 1][j + 1], rows[i + 1][j]]], (0, 0, 1))
    # wind-carved cornices on the inner crest, wider drifts on the banks
    for k in range(20):
        a = 2 * math.pi * (k + rr.uniform(0, 0.6)) / 20
        ad = math.degrees(a) if math.degrees(a) <= 270 else math.degrees(a) - 360
        if gap_w(ad) < 0.5:
            continue
        x, y = rimpt(a, rr.uniform(-4, 3), rr)
        drift((x, y, rr.uniform(1.5, 3.5)), rr.uniform(5, 9), rr.uniform(2.5, 4), rr.uniform(1.6, 2.8), a + 1.5708, 400 + k,
              ('snieg', 'snieg2', 'snieg')[k % 3])
    # low drifts on the floor of the hollow
    for k, (x, y, L, W, h, rz) in enumerate(((-6, -14, 7, 3, 1.0, 0.3), (14, -40, 9, 3.5, 1.3, 0.1), (-24, -40, 8, 3, 1.1, -0.2),
                                            (44, 22, 8, 3.5, 1.4, 1.2), (-48, 8, 8, 3, 1.2, 1.6), (-12, 40, 9, 3.5, 1.2, 0.1),
                                            (50, -8, 6, 3, 1.0, 1.4), (-40, -20, 6, 2.5, 0.9, 0.8), (16, 46, 7, 3, 1.0, -0.2),
                                            (8, 8, 5, 2.2, 0.7, 0.4), (-20, 18, 6, 2.5, 0.8, 1.2))):
        drift((x, y, 0), L, W, h, rz, 500 + k, 'snieg2' if k % 2 else 'snieg')
    # frozen meltwater pool (NW) with a snow lip, patches of scraped gravel
    n2 = 18
    pc = (-28.0, 32.0)
    pool = [(pc[0] + 9.5 * math.cos(2 * math.pi * i / n2) * (1 + 0.08 * math.sin(3 * i)), pc[1] + 5.8 * math.sin(2 * math.pi * i / n2) *
             (1 + 0.08 * math.cos(2 * i)), 0.08) for i in range(n2)]
    faces('lod_tafla', [pool], (0, 0, 1))
    lip = [(pc[0] + (p[0] - pc[0]) * 1.22, pc[1] + (p[1] - pc[1]) * 1.3, 0.35) for p in pool]
    outer = [(pc[0] + (p[0] - pc[0]) * 1.45, pc[1] + (p[1] - pc[1]) * 1.6, -0.1) for p in pool]
    grid('snieg', [outer + outer[:1], lip + lip[:1], pool + pool[:1]], (0, 0, 1),
         lambda i, j: 'snieg2' if i == 1 else 'snieg')
    for k in range(5):  # pale cracks / pressure ridges on the ice
        a = 0.4 + k * 0.7
        x, y = pc[0] + math.cos(a) * 3, pc[1] + math.sin(a) * 1.8
        beam('lod', (x - 2.6 * math.cos(a + 1.2), y - 1.6 * math.sin(a + 1.2), 0.1), (x + 2.6 * math.cos(a + 1.2), y + 1.6 * math.sin(a + 1.2), 0.1),
             0.1, 0.25)


# ---------------------------------------------------------------- centrepiece
def icicles(tree, pts, seed, lo=0.8, hi=2.6, r=0.2, m='lod'):
    """icicles from the undersides over the given plan points (x, y, z from which to look up)"""
    rr = random.Random(seed)
    for (x, y, z) in pts:
        h = tree.ray_cast(Vector((x, y, z)), Vector((0, 0, 1)))
        if h[0] is None:
            continue
        L = rr.uniform(lo, hi)
        k = r * rr.uniform(0.8, 1.3)
        cone_down(m if rr.random() < 0.75 else 'lod2', tuple(h[0] + Vector((0, 0, 0.15))), k, L)


def cone_down(m, c, r, L, n=5):
    b = bmesh.new()
    top = [b.verts.new(Vector((c[0] + r * math.cos(6.2832 * i / n), c[1] + r * math.sin(6.2832 * i / n), c[2]))) for i in range(n)]
    tip = b.verts.new(Vector((c[0], c[1], c[2] - L)))
    for i in range(n):
        b.faces.new([top[(i + 1) % n], top[i], tip]).smooth = True
    merge(b, m)


def great_skull():
    """the colossal skull in the skull's own units (the frame: centre())"""
    global G
    sh, v, f, mats = skull_shape(2700)
    put(mats, v, f)
    tree = sh.bvh()
    # cracks: the dome split from the crown to the brow, hairlines on the temples, the sheaths, the back
    for k, (pts, w) in enumerate((
            ([(1.4, 3.5, 16.6), (0.9, 0.4, 16.2), (1.7, -1.6, 14.0), (1.2, -2.9, 12.4), (2.0, -4.0, 10.8)], 0.13),
            ([(1.6, -1.6, 14.0), (2.9, -1.0, 13.2), (3.8, -0.8, 11.6)], 0.08),
            ([(-3.4, 1.2, 14.4), (-4.2, 0.4, 12.4), (-4.2, -1.0, 10.6)], 0.1),
            ([(4.0, 4.4, 13.0), (4.9, 3.2, 11.2), (5.0, 1.8, 9.6)], 0.1),
            ([(-1.9, -5.0, 7.0), (-2.6, -6.6, 5.6), (-2.6, -8.2, 4.4)], 0.1),
            ([(-1.0, 8.0, 13.0), (-1.6, 8.6, 10.6), (-2.8, 8.4, 8.0), (-2.6, 8.2, 5.4)], 0.12),
            ([(2.4, -4.8, 7.4), (3.0, -6.2, 6.0), (4.0, -7.2, 4.4)], 0.08))):
        crack(tree, pts, w, 90 + k, 'rysa', 0.22)
    for sx in (-1, 1):
        p, rad = big_tusk([(sx * 3.9, -8.4, 1.75)] + [(sx * x, y, z) for x, y, z in TUSK_ARCH[1:]], 1.72, 0.22, 32, 10, 5 + sx)
        # frozen snow along the low run of the tusk, icicles under its rising arc
        G = 'snieg'

        def low(P, p=p, rad=rad):
            return rzb.chain(P, p[4:19], rad[4:19])
        lo = [min(q[i] for q in p[4:19]) - 2.2 for i in range(3)]
        hi = [max(q[i] for q in p[4:19]) + 2.4 for i in range(3)]
        v, f = rzb.snow(low, lo, hi, 0.3, 420, 0.95, 0.5, (), 0.6, 0.14, 8 + sx)
        put('snieg', v, f)
        G = 'lod'
        rr = random.Random(700 + sx)
        for i in range(17, 29):
            q = Vector(p[i])
            for _ in range(2 if i % 2 else 1):
                d = rr.uniform(-0.5, 0.5)
                o = q.lerp(Vector(p[i + 1]), rr.random())
                cone_down('lod' if rr.random() < 0.7 else 'lod2', (o.x + d * rad[i] * 0.4, o.y + d * rad[i] * 0.4, o.z - rad[i] * 0.8), 0.13 + 0.05 * rad[i],
                          rr.uniform(0.7, 2.4))
        G = 'czaszka'
    G = 'lod'
    # icicles: a curtain from the nose's lintel, the brows, the cheek arches, the sheaths' lips
    icicles(tree, [(-2.7 + 0.42 * i, -4.75 + 0.1 * abs(i - 6.5) * 0.7, 8.2) for i in range(14) if i not in (2, 5, 6, 9, 11)], 11, 0.3, 1.5, 0.15)
    for sx in (-1, 1):
        icicles(tree, [(sx * (4.2 + 0.3 * i), -4.3 + 0.32 * i, 6.0) for i in range(7)], 12 + sx, 0.4, 1.3, 0.13)
        icicles(tree, [(sx * (6.0 + 0.2 * i), -1.4 + 0.75 * i, 1.0) for i in range(6)], 14 + sx, 0.8, 2.4, 0.18)
    # snow lying on the dome, the brows, the arches, the sheaths
    G = 'snieg'
    v, f = rzb.snow(skull_field, (-9, -12, 2.4), (9, 10, 18.6), 0.3, 2600, 1.15, 0.6, [tree], 3.4, 0.18, 5)
    put('snieg', v, f)


def centre():
    global G
    G = 'czaszka'
    SK, SY = 1.5, 22.0

    def W(x, y):
        return (x * SK, SY + y * SK, 0)
    with place((0.0, SY, -1.0)), scaled(SK):
        great_skull()
    G = 'zaspy'
    # buried in snow and ice to the jaw line, ice crust and shards round the base (skull-local positions)
    for k, (x, y, L, Wd, h, rz) in enumerate(((0, 9.4, 8, 3.2, 2.6, 0.0), (-7, 2.6, 4.5, 2.6, 1.7, 1.6), (7, 2.6, 4.5, 2.6, 1.6, 1.5),
                                             (-0.4, -6.6, 2.6, 1.2, 0.8, 0.3))):
        drift(W(x, y), L * SK, Wd * SK, h * SK, rz, 600 + k, 'snieg' if k % 2 else 'snieg2')
    G = 'lod'
    # old ice that grew through the skull: a crown of crystals behind the nape, a glow deep in the nose and the orbits
    with place((0.0, SY, -1.0)), scaled(SK):
        for k, (x, y, z, h, r, ax, ay) in enumerate(((-3.4, 8.6, 0.0, 17.5, 1.35, -0.30, -0.24), (-5.4, 7.4, 0.0, 12.0, 1.1, -0.18, -0.50),
                                                     (-1.2, 9.4, 0.0, 10.5, 1.0, -0.42, 0.02), (3.8, 9.0, 0.0, 13.0, 1.15, -0.34, 0.28),
                                                     (5.8, 7.6, 0.0, 8.0, 0.9, -0.2, 0.55), (-6.6, 5.4, 0.0, 6.5, 0.8, 0.0, -0.7),
                                                     (1.6, 10.2, 0.0, 6.0, 0.8, -0.6, 0.12))):
            crystal((x, y, z), h, r, ax, ay, 60 + k, ('lod2', 'lod', 'lod_blask', 'lod', 'lod2', 'lod', 'lod_blask')[k])
        for k, (x, y, z, h, ax, ay) in enumerate(((-0.9, -2.9, 7.2, 1.7, 0.5, 0.25), (0.5, -2.8, 7.2, 2.1, 0.45, -0.1), (1.7, -3.0, 7.0, 1.4, 0.6, -0.4),
                                                  (-4.6, -2.7, 4.9, 1.5, 0.4, -0.4), (4.6, -2.7, 4.9, 1.4, 0.4, 0.4))):
            crystal((x, y, z), h, 0.32, ax, ay, 70 + k, 'lod_blask')
    # (none east of the brow: the Elite's place stays free)
    for k, (x, y, s) in enumerate(((-8.4, -3.4, 0.8), )):
        ice_cluster(W(x, y), s, 650 + k, 5, False)
    G = 'zaspy'
    # snow drifts round the tusk roots where they touch the ground
    for sx in (-1, 1):
        drift(W(sx * 8.2, -15.8), 5.0, 2.4, 1.6, 1.0 * sx, 640 + sx, 'snieg')
    G = 'kosci'
    # the lower jaw lying apart (W of the skull)
    with place((-24.0, 30.0, 0.0), rz=0.9), scaled(1.3):
        # U-shaped mandible lying upright: two bone branches meeting in a spout at the front, rami rising at the back
        for sx in (-1, 1):
            tube('kosc', [(sx * 0.6, -3.6, 1.0), (sx * 2.4, -2.0, 1.2), (sx * 3.6, 0.6, 1.3), (sx * 4.0, 3.2, 1.3)],
                 [0.9, 1.15, 1.2, 1.1], 6)
            hull('kosc2', [(sx * 3.5, 2.6, 0.6), (sx * 4.5, 2.6, 0.6), (sx * 3.5, 4.6, 0.6), (sx * 4.5, 4.6, 0.6),
                           (sx * 3.6, 3.4, 5.4), (sx * 4.3, 4.6, 5.6), (sx * 3.6, 4.6, 4.6)])
            for t in range(3):   # ridged molar plates on top of each branch
                box('kosc3', (sx * (2.6 + t * 0.45), -1.2 + t * 1.3, 2.35), (1.0, 1.1, 0.35), (0, 0, -sx * 0.35))
        tube('kosc2', [(-0.6, -3.6, 1.0), (0.0, -4.6, 1.2), (0.6, -3.6, 1.0)], [0.8, 0.7, 0.8], 6)
        drift((0, -0.5, 0), 4.2, 2.6, 1.0, 0.0, 690, 'snieg2')


# ---------------------------------------------------------------- skeletons and loose bones
def skeletons():
    global G
    G = 'szkielet_a'   # the ribcage tunnel (W)
    mammoth((-33.0, -6.0, 0.0), 0.12, 1.12, 11, sink=0.4, missing={(1, 4), (1, 5), (-1, 3), (-1, 4)},
            snapped={(-1, 8), (1, 9)}, skull_tusks=('down', 'cut'))
    G = 'szkielet_b'   # collapsed and broken (E)
    mammoth((38.0, 6.0, 0.0), -0.55, 0.9, 22, sink=2.2, missing={(-1, 0), (1, 2), (-1, 6), (1, 7), (-1, 9)},
            snapped={(1, 0), (1, 3), (-1, 2), (1, 5), (-1, 7), (1, 8)}, skull=False, legs=False)
    with place((38.0, 6.0, 0.0), rz=-0.55):  # its skull rolled off to the side, one tusk snapped
        mskull((-12.0, 22.0, -0.6), 2.4, 0.46, ('arch', 'cut'), 23, tilt=0.15, tris=300)
    G = 'szkielet_c'   # sunk in the ice field (NE)
    mammoth((24.0, 36.0, 0.0), 2.3, 0.82, 33, sink=2.6, missing={(1, 1), (-1, 5), (1, 8)}, snapped={(-1, 2), (1, 6), (-1, 9)},
            skull_tusks=('down', 'down'), ice=True, legs=False)


def loose_bones():
    global G
    G = 'kosci'
    rr = random.Random(44)
    # lone tusks lying in the snow
    for k, (x, y, rz, s) in enumerate(((-12, -30, 0.5, 0.55), (52, -16, 2.0, 0.5), (-46, 26, 3.6, 0.6), (8, -24, 4.2, 0.4))):
        with place((x, y, -0.2), rz=rz):
            with scaled(s):
                p = [(0, 0, 0.9), (3, 0.6, 0.7), (7, 2.4, 0.8), (10.5, 5.4, 1.6), (12.4, 9.0, 3.2), (12.0, 12.0, 4.6)]
                tube('kiel', p[:5 if k % 2 else 6], [1.5, 1.4, 1.2, 0.95, 0.7, 0.35][:5 if k % 2 else 6], 8, smooth=True)
                drift((5, 1.4, 0), 4.0, 2.0, 1.6, 0.25, 800 + k, 'snieg')
    # leg bones, vertebrae, a pelvis, small skulls of calves
    for k in range(7):
        a = rr.uniform(0, 6.28)
        x, y = [(-18, 2), (-22, -34), (24, -4), (50, 24), (-50, -12), (6, 36), (-30, 44), (32, -40), (-20, -20)][k]
        L = rr.uniform(4, 7)
        longbone('kosc' if k % 2 else 'kosc3', (x, y, 0.35), (x + L * math.cos(a), y + L * math.sin(a), 0.3), rr.uniform(0.4, 0.55))
        for j in range(1):
            vertebra((x + rr.uniform(-3, 3), y + rr.uniform(-3, 3), 0.3), rr.uniform(0.5, 0.75), rr.uniform(0, 6))
    for k, (x, y, rz) in enumerate(((-44, -30, 0.8), (30, 50, 3.0), (-14, -38, 2.4))):
        mskull((x, y, -0.3), rz, 0.22, ('down', 'down') if k != 1 else ('cut', None), 860 + k, tilt=0.1, tris=150)


# ---------------------------------------------------------------- entrance gate of planted tusks
def gate():
    global G
    G = 'brama'
    gy = -50.0
    for sx in (-1, 1):
        p = [(sx * 10.6, gy, -1.2), (sx * 11.0, gy + 0.4, 4.0), (sx * 10.4, gy + 0.8, 9.0), (sx * 8.6, gy + 1.0, 13.4),
             (sx * 6.0, gy + 1.0, 16.4), (sx * 3.4, gy + 0.6, 17.9), (sx * 1.7, gy, 17.8)]
        q, rad = big_tusk(p, 1.95, 0.22, 20, 10, 25 + sx)
        rr = random.Random(730 + sx)
        for i in range(9, 18):   # icicles under the arc, snow along its back
            o = Vector(q[i]).lerp(Vector(q[i + 1]), rr.random())
            cone_down('lod' if i % 3 else 'lod2', (o.x, o.y + rr.uniform(-0.2, 0.2), o.z - rad[i] * 0.82), 0.12 + 0.05 * rad[i], rr.uniform(0.5, 1.8))
        lo = [min(o[i] for o in q[8:18]) - 1.8 for i in range(3)]
        hi = [max(o[i] for o in q[8:18]) + 2.0 for i in range(3)]
        put('snieg', *rzb.snow(lambda P: rzb.chain(P, q[8:18], rad[8:18]), lo, hi, 0.3, 150, 0.6, 0.33, (), 9.0, 0.08, 3 + sx))
        # rope lashing rings and a cairn round the root
        for z, r in ((1.2, 2.25), (2.0, 2.25)):
            cyl('lina', (sx * 10.65, gy + 0.05, z), r, 0.3, 8)
        cyl('ochra', (sx * 10.7, gy + 0.2, 3.2), 2.2, 0.5, 10)
        for j in range(5):
            a = 2 * math.pi * j / 5 + 0.3
            snowrock((sx * 10.6 + math.cos(a) * 2.6, gy + math.sin(a) * 2.4, 0.3), (1.5, 1.1, 1.0), 70 + j + (sx + 1) * 10, 0.6, 'skala2')
        # bone chimes hanging from the tusks: short cords with teeth and vertebra discs
        for j, t in enumerate((0.45, 0.62)):
            q = Vector(p[3]).lerp(Vector(p[4]), t * 2 - 0.7) if j == 0 else Vector(p[4]).lerp(Vector(p[5]), 0.5)
            L = 2.6 + j * 0.8
            beam('lina', tuple(q - Vector((0, 0, 0.4))), tuple(q - Vector((0, 0, L))), 0.07)
            for d in (0.6, 0.6 + L * 0.45, L):
                cyl('kosc2', (q.x, q.y, q.z - d - 0.25), 0.32, 0.4, 6, 0.24)
        # lanterns on bone posts at the feet of the gate
        lx = sx * 14.0
        cyl('kosc3', (lx, gy - 2.0, -0.2), 0.55, 3.4, 7, 0.45)
        cyl('kosc2', (lx, gy - 2.0, 3.1), 0.75, 0.35, 7)
        lantern((lx, gy - 2.0, 4.1), 1.3)
        drift((sx * 13, gy + 2, 0), 5, 2.6, 1.3, 0.2 * sx, 720 + sx, 'snieg')


# ---------------------------------------------------------------- tusk hunters' remains
def lean_to(c, rz):
    with place(c, rz=rz):
        ribs = []
        for i, x in enumerate((-4.4, -2.2, 0.0, 2.2, 4.4)):
            pts = bez((x, 3.6, -0.5), (x, 2.4, 5.4), (x, -1.0, 6.4), (x, -3.6, 4.6), 6)
            tube('kosc' if i % 2 else 'kosc3', pts, [0.36, 0.34, 0.32, 0.3, 0.28, 0.26], 5)
            ribs.append(pts)
        # front posts (two tusks) and the front bar
        for sx in (-1, 1):
            tube('kiel', [(sx * 4.8, -4.0, -0.4), (sx * 4.9, -3.9, 2.4), (sx * 4.7, -3.7, 4.9)], [0.45, 0.4, 0.34], 6)
        beam('drewno', (-5.4, -3.75, 4.85), (5.4, -3.75, 4.85), 0.32)
        # hides stitched over the ribs (top side + underside), with snow on the upper part
        rows = []
        for pts in ribs:
            rows.append([(p[0], p[1], p[2] + 0.36) for p in pts[1:]])
        cols = [[rows[i][j] for i in range(len(rows))] for j in range(len(rows[0]))]
        grid('skora', cols, (0.0, 0.4, 1.0), lambda i, j: ('skora', 'skora2', 'futro')[(i + 2 * j) % 3])
        grid('skora2', [[(p[0], p[1], p[2] - 0.22) for p in row] for row in cols], (0.0, -0.4, -1.0))
        sn = [[(p[0], p[1], p[2] + 0.16) for p in row] for row in cols[:3]]
        grid('snieg', sn, (0.0, 0.4, 1.0))
        # under it: fur bedding, packs, a stone lamp-ledge with the lantern still burning
        for k, (x, y) in enumerate(((-2.6, 0.8), (0.0, 1.2), (2.4, 0.6))):
            blob('futro' if k % 2 else 'futro2', (x, y, 0.3), (1.4, 1.6, 0.45), 90 + k, 10)
        sack((3.4, -1.6, 0), 0.8, (0, 0.2, 0.4), 93, 'skora2')
        cyl('skala2', (-3.6, -2.2, -0.2), 0.8, 1.0, 6, 0.7)
        lantern((-3.6, -2.2, 1.35), 0.8)
        drift((0, 4.4, 0), 6.0, 2.0, 1.4, 0.0, 95, 'snieg')


def sled(c, rz, roll):
    with place(c, rz=rz, ry=roll):
        for sx in (-1, 1):
            tube('drewno', [(sx * 1.4, -3.6, 0.3), (sx * 1.4, 2.8, 0.3), (sx * 1.4, 3.9, 0.6), (sx * 1.4, 4.5, 1.3), (sx * 1.35, 4.4, 1.9)],
                 [0.17, 0.17, 0.17, 0.16, 0.14], 4)
            for y in (-3.0, -1.0, 1.0, 2.6):
                beam('belki', (sx * 1.4, y, 0.4), (sx * 1.3, y, 1.0), 0.16)
            beam('belki', (sx * 1.35, -3.4, 0.9), (sx * 1.3, -3.9, 2.9), 0.16)
        for k in range(8):
            box('drewno' if k % 2 else 'belki', (0, -3.2 + k * 0.85, 1.05), (3.1, 0.55, 0.12))
        beam('belki', (-1.4, -3.95, 2.85), (1.4, -3.95, 2.85), 0.18)
        # the load: two tusks lashed together, a rolled hide, rope bands; snow on top
        for j, sx in enumerate((-0.55, 0.55)):
            tube('kiel', [(sx, -3.4, 1.55), (sx * 1.1, -0.4, 1.7), (sx * 1.4, 2.2, 2.0), (sx * 1.6, 3.6, 2.6)], [0.45, 0.42, 0.34, 0.2], 6)
        limb('skora', (0, -2.6, 2.4), (0, 0.6, 2.4), 0.6, 0.6, 7)
        for y in (-2.0, 0.0, 1.6):
            cyl('lina', (0, y, 1.0), 1.15, 0.18, 6, None, (math.pi / 2, 0, 0))
        hull('snieg', [(sx * 1.0, y, 2.9) for sx in (-1, 1) for y in (-2.4, 0.2)] + [(0, -1.0, 3.3)])


def spear(a, b_, broken, seed, lying=False):
    a, b_ = Vector(a), Vector(b_)
    d = (b_ - a).normalized()
    if broken:
        b2 = a + (b_ - a) * 0.6
        beam('drewno', tuple(a), tuple(b2), 0.17)
        hull('drewno', [tuple(b2 + Vector((random.Random(seed + i).uniform(-0.15, 0.15), random.Random(seed * 3 + i).uniform(-0.15, 0.15),
                                             random.Random(seed * 5 + i).uniform(0, 0.5)))) for i in range(6)])
    else:
        beam('drewno', tuple(a), tuple(b_), 0.17)
        cyl('lina', tuple(b_ - d * 0.5), 0.18, 0.4, 5)
        hull('krzemien', [tuple(b_ + d * 1.4), tuple(b_ + Vector((0.32, 0, 0)) + d * 0.2), tuple(b_ - Vector((0.32, 0, 0)) + d * 0.2),
                          tuple(b_ + Vector((0, 0.1, 0))), tuple(b_ - Vector((0, 0.1, 0)))])


def chime_tripod(c, h=7.0, seed=0):
    rr = random.Random(seed)
    x, y, z = c
    top = Vector((x, y, z + h))
    for k in range(3):
        a = 2 * math.pi * k / 3 + 0.3
        longbone('kosc', (x + math.cos(a) * 2.6, y + math.sin(a) * 2.6, z - 0.3), tuple(top + Vector((math.cos(a) * 0.25, math.sin(a) * 0.25, 0.5))), 0.3)
    cyl('lina', tuple(top - Vector((0, 0, 0.1))), 0.5, 0.7, 6)
    # hoop of bent bone hung under the apex, strands of teeth and vertebra discs
    hz = z + h - 1.6
    for k in range(3):
        a = 2 * math.pi * k / 3 + 0.3
        beam('lina', tuple(top), (x + math.cos(a) * 0.9, y + math.sin(a) * 0.9, hz), 0.06)
    ring = [(x + math.cos(2 * math.pi * k / 9) * 1.0, y + math.sin(2 * math.pi * k / 9) * 1.0, hz) for k in range(10)]
    tube('kosc2', ring, [0.12] * 10, 4)
    for k in range(5):
        a = 2 * math.pi * k / 5
        sx, sy = x + math.cos(a) * 1.0, y + math.sin(a) * 1.0
        L = rr.uniform(1.6, 2.8)
        beam('lina', (sx, sy, hz), (sx, sy, hz - L), 0.05)
        for d in (L * 0.5, L):
            if (k + int(d * 10)) % 2:
                hull('kosc', [(sx + dx, sy + dy, hz - d + dz) for dx, dy, dz in ((0.18, 0, 0), (-0.18, 0, 0), (0, 0.12, 0), (0, -0.12, 0),
                                                                              (0, 0, -0.7), (0, 0, 0.12))])
            else:
                cyl('kosc3', (sx, sy, hz - d - 0.2), 0.3, 0.3, 6, 0.22)


def totem(c, s=1.0, rz=0.0, seed=0):
    """Invented bone totem: stone cairn, stacked vertebra discs with ochre bands, a calf skull with curled tusks on
    top, strands of teeth under the jaw. Single upright column, no cross-pieces."""
    rr = random.Random(seed)
    x, y, z = c
    for k in range(5):
        a = 2 * math.pi * k / 5 + rr.uniform(-0.2, 0.2)
        rock('skala' if k % 2 else 'skala2', (x + math.cos(a) * 1.3 * s, y + math.sin(a) * 1.3 * s, z + 0.3 * s), (0.95 * s, 0.8 * s, 0.6 * s),
             seed * 10 + k, 7)
    rock('skala3', (x, y, z + 0.8 * s), (1.35 * s, 1.25 * s, 0.9 * s), seed * 10 + 9, 10)
    zz = z + 0.95 * s
    for k in range(4):
        cyl('kosc' if k % 2 else 'kosc3', (x, y, zz), 0.8 * s * (1 - 0.08 * k), 0.86 * s, 6, 0.7 * s * (1 - 0.08 * k), (0, 0, rr.uniform(0, 1)))
        zz += 0.86 * s
        cyl('ochra' if k % 2 == 0 else 'lina', (x, y, zz - 0.05 * s), 0.74 * s * (1 - 0.08 * k), 0.16 * s, 6)
        zz += 0.1 * s
    mskull((x, y, zz - 0.2 * s), rz, 0.2 * s, ('down', 'down'), seed + 1, tilt=-0.25, snow=True, tris=150)
    with place((x, y, zz), rz=rz):
        for k, dx in enumerate((-0.9, -0.3, 0.3, 0.9)):
            L = (1.2 + 0.4 * (k % 2)) * s
            beam('lina', (dx * s, -1.5 * s, 0.6 * s), (dx * s, -1.55 * s, 0.6 * s - L), 0.05)
            hull('kosc', [(dx * s + ddx, -1.55 * s + ddy, 0.6 * s - L + dz) for ddx, ddy, dz in
                          ((0.15, 0, 0), (-0.15, 0, 0), (0, 0.1, 0), (0, -0.1, 0), (0, 0, -0.55 * s), (0, 0, 0.1))])
    drift((x, y, z), 2.2 * s, 1.6 * s, 0.6 * s, rr.uniform(0, 3), seed + 7, 'snieg')


def flame(c, s=1.0):
    x, y, z = c
    for k, (dx, dy, h, r) in enumerate(((0, 0, 2.3, 0.62), (0.5, 0.2, 1.5, 0.42), (-0.42, 0.3, 1.7, 0.42), (0.05, -0.5, 1.2, 0.38))):
        hull('ogien' if k % 2 == 0 else 'zar', [(x + dx * s + r * s * math.cos(a), y + dy * s + r * s * math.sin(a), z + h * s * 0.28) for a in
                                               [i * 1.2566 + k for i in range(5)]] +
             [(x + dx * s, y + dy * s, z), (x + dx * 0.6 * s + 0.14 * s, y + dy * 0.6 * s, z + h * s)])


def saw_block(c, rz):
    """the tusk sawyers' bench: a great tusk's length in two notched stumps, half sawn through, the bow saw in the cut,
    ivory rounds and dust under it"""
    with place(c, rz=rz):
        for sx in (-1, 1):
            cyl('belki', (sx * 2.4, 0, -0.3), 0.95, 1.7, 8, 0.85)
            cyl('drewno', (sx * 2.4, 0, 1.4), 0.82, 0.12, 8)
        p = curve([(-5.2, 0.7, 2.1), (-2.4, 0, 2.25), (1.0, -0.1, 2.3), (4.4, 0.5, 2.6)], 8)
        tube('kiel', p, [1.0, 1.0, 0.98, 0.94, 0.9, 0.84, 0.78, 0.7], 9, smooth=True)
        cyl('kiel2', (4.38, 0.5, 2.6), 0.66, 0.1, 9, None, (0, math.pi / 2 - 0.1, 0.17))
        cyl('kiel2', (-5.28, 0.72, 2.08), 0.92, 0.1, 9, None, (0, math.pi / 2, -0.25))
        # the bow saw standing in its cut
        boxr('metal', 0.36, 0.42, -2.0, 1.8, 2.5, 2.9)
        tube('drewno', curve([(0.39, -2.0, 2.4), (0.39, -2.2, 4.0), (0.39, -0.1, 4.7), (0.39, 2.0, 4.0), (0.39, 1.8, 2.4)], 9), [0.13] * 9, 4)
        for k, (x, y, r) in enumerate(((0.6, -2.0, 0.85), (1.7, -2.5, 0.8), (1.1, -2.2, 0.75), (-1.0, -1.9, 0.9))):
            cyl('kiel' if k % 2 else 'kosc', (x, y, 0.05 + (0.35 if k == 2 else 0)), r, 0.35, 9)
        hull('kiel', [(0.3 + math.cos(a) * 1.3, math.sin(a) * 0.9, 0.03) for a in (0, 1, 2, 3, 4, 5)] + [(0.3, 0, 0.3)])


def hide_frame(c, rz):
    """a hide drying on a leaning frame of poles: laced to it all round, two props behind"""
    with place(c, rz=rz), place((0, 0, 0), rx=-0.24):
        for sx in (-1, 1):
            limb('belki', (sx * 2.7, 0, -0.5), (sx * 2.5, 0, 6.2), 0.2, 0.15, 5)
            limb('drewno', (sx * 2.5, 0.1, 5.2), (sx * 2.7, 3.2, -0.6), 0.15, 0.17, 5)
        limb('belki', (-3.1, 0.05, 5.7), (3.1, -0.05, 5.8), 0.16, 0.14, 5)
        limb('belki', (-3.2, 0.05, 0.6), (3.2, 0.05, 0.55), 0.16, 0.15, 5)
        rim = [(-1.9, 5.0), (-0.8, 5.25), (0.5, 4.95), (1.8, 5.2), (1.55, 3.9), (2.0, 2.4), (1.7, 1.2), (0.5, 1.5), (-0.6, 1.1), (-1.85, 1.35),
               (-1.5, 2.8), (-2.0, 4.0)]
        n = len(rim)
        for y, m, h in ((-0.12, 'futro', (0, -1, 0)), (0.02, 'skora', (0, 1, 0))):
            faces(m, [[(0, y + 0.2, 3.2), (rim[i][0], y, rim[i][1]), (rim[(i + 1) % n][0], y, rim[(i + 1) % n][1])] for i in range(n)], h)
        faces('futro2', [[(x * 0.5, -0.16 + 0.1, 3.2 + (z - 3.2) * 0.55) for x, z in rim]], (0, -1, 0))
        for i in range(n):
            x, z = rim[i]
            q = (max(-2.6, min(2.6, x * 1.6)), 0, z) if abs(x) > 1.4 else (x, 0, 5.75 if z > 3 else 0.6)
            beam('lina', (x * 0.97, -0.05, 3.2 + (z - 3.2) * 0.97), q, 0.07)


def bench(c, rz):
    """the carvers' bench: a slab on two stumps; a half-carved horn, a mallet and chisels, a lantern"""
    with place(c, rz=rz):
        for sx in (-1, 1):
            cyl('belki', (sx * 1.9, 0, -0.3), 0.6, 2.2, 7, 0.55)
        box('drewno', (0, 0, 2.05), (5.4, 1.9, 0.3))
        tube('kiel', curve([(-1.6, 0.1, 2.5), (-0.6, -0.4, 2.45), (0.3, 0.2, 2.6), (0.6, 0.7, 3.1)], 7), [0.34, 0.33, 0.3, 0.26, 0.2, 0.14, 0.06], 7, smooth=True)
        cyl('ochra', (-1.0, -0.2, 2.45), 0.36, 0.2, 7, None, (0, math.pi / 2, -0.5))
        cyl('drewno', (1.2, -0.45, 2.4), 0.28, 0.7, 6, None, (0, math.pi / 2, 0.5))
        beam('belki', (1.5, -0.3, 2.4), (1.0, 0.7, 2.35), 0.13)
        for k in range(3):
            beam('metal', (-0.2 + k * 0.3, -0.75, 2.27), (0.1 + k * 0.3, -0.1, 2.27), 0.08)
        lantern((2.1, 0.35, 2.75), 0.75)
        sack((-3.6, 0.4, 0), 0.8, (0, 0.1, 0.4), 97, 'skora2')


def camp():
    global G
    G = 'oboz'
    cx, cy = 24.0, -27.0
    lean_to((cx + 4.0, cy - 3.0, 0.0), 0.5)
    # the fire that still burns: stones, ash, charred logs in a three-point star, the flames
    fx, fy = cx - 4.5, cy + 0.8
    for k in range(9):
        a = 2 * math.pi * k / 9
        rock('skala2' if k % 2 else 'skala', (fx + math.cos(a) * 2.0, fy + math.sin(a) * 2.0, 0.2), (0.6, 0.5, 0.5), 300 + k, 8)
    cyl('popiol', (fx, fy, -0.1), 1.7, 0.24, 8, 1.4)
    for k in range(3):
        a = 2 * math.pi * k / 3 + 0.4
        limb('wegiel', (fx + math.cos(a) * 0.1, fy + math.sin(a) * 0.1, 0.75), (fx + math.cos(a) * 1.7, fy + math.sin(a) * 1.7, 0.25), 0.2, 0.24, 5)
    flame((fx, fy, 0.35), 1.0)
    LIGHTS.append(((fx, fy, 2.4), 700, (1.0, 0.55, 0.25)))
    # seats: a big vertebra and a leg bone, a fur over it
    vertebra((fx - 3.4, fy - 1.2, 0.5), 0.9, 0.4, False)
    longbone('kosc3', (fx - 3.4, fy - 3.6, 0.45), (fx + 0.4, fy - 4.2, 0.45), 0.45)
    saw_block((cx + 14.0, cy + 12.0, 0.0), 1.15)   # (clear of the way from the plaza to the Elite, by the fire)
    hide_frame((cx + 9.6, cy + 6.6, 0.0), -0.95)
    bench((cx + 12.5, cy + 0.6, 0.0), 1.15)
    # the sled, loaded for the way back
    sled((cx - 12.0, cy - 6.0, -0.15), 0.9, 0.12)
    drift((cx - 12.0, cy - 9.5, 0), 4.2, 1.6, 1.0, 0.9, 310, 'snieg')
    # spears stuck in the snow by the lean-to, one lying broken (kept apart, none crossing)
    for k, (x, y, dx, dy, h, br) in enumerate(((cx + 9.8, cy - 6.4, 0.8, 0.3, 6.5, False), (cx + 11.4, cy - 5.4, 0.5, 0.6, 6.0, False),
                                               (cx + 12.6, cy - 3.9, 1.0, 0.4, 4.2, True))):
        spear((x, y, -0.4), (x + dx, y + dy, h), br, 320 + k)
    # sawn tusks stacked for the sled, a mallet
    for k in range(5):
        x = cx + 1 + k * 0.95 if k < 3 else cx + 1.5 + (k - 3) * 0.95
        z = 0.42 if k < 3 else 1.2
        tube('kiel', curve([(x, cy - 8.6, z), (x + 0.25, cy - 10.4, z + 0.02), (x + 0.7, cy - 12.4, z + 0.1)], 5), [0.46, 0.44, 0.42, 0.38, 0.32], 7, smooth=True)
        cyl('kiel2', (x, cy - 8.55, z), 0.4, 0.06, 7, None, (math.pi / 2, 0, 0))


def totems():
    global G
    G = 'totemy'
    for k, (x, y, s, rz) in enumerate(((-20.0, -48.0, 1.1, 0.0), (21.0, -46.0, 1.0, -0.2), (-50.0, 30.0, 1.0, -1.9),
                                       (52.0, 32.0, 0.95, 2.2), (-16.0, 6.0, 1.15, 1.2))):
        totem((x, y, 0.0), s, rz, 1500 + k * 10)


# ---------------------------------------------------------------- ice, rocks, pines
def ice():
    global G
    G = 'lod'
    for k, (x, y, s) in enumerate(((-48, -30, 1.4), (44, -34, 1.0), (-20, 44, 1.3), (48, -2, 1.1), (-52, 0, 1.0),
                                   (-6, 46, 0.9), (30, -10, 0.8), (-22, -16, 0.9), (54, 14, 1.2), (-38, 42, 0.8))):
        ice_cluster((x, y, 0), s, 1700 + k, 5, k % 3 == 0)
    # a tall ice spire on the north rim as a silhouette landmark
    for k in range(5):
        shard((-6 + k * 2.4, 54 + (k % 2) * 1.6, 1.5), 16 - abs(k - 2) * 4, 2.2 - abs(k - 2) * 0.4, 0.15 * (k - 2), 1800 + k,
              ('lod2', 'lod', 'lod_blask', 'lod', 'lod3')[k])


def rocks():
    global G
    G = 'skaly'
    rr = random.Random(77)
    for k in range(18):
        a = 2 * math.pi * (k + rr.uniform(-0.3, 0.3)) / 18
        ad = math.degrees(a) if math.degrees(a) <= 270 else math.degrees(a) - 360
        if gap_w(ad) < 0.3:
            continue
        x, y = rimpt(a, rr.uniform(-1, 5), rr)
        s = rr.uniform(2.0, 4.2)
        snowrock((x, y, rr.uniform(2.0, 4.0)), (s * 1.3, s, s * rr.uniform(0.9, 1.5)), 1000 + k, 0.55,
                 ('skala', 'skala2', 'skala3')[k % 3])
    # frozen boulders inside the hollow
    for k, (x, y, s) in enumerate(((-44, -14, 2.4), (40, 40, 2.0), (-8, 30, 1.6), (30, -44, 1.6), (-28, 22, 1.4), (56, -6, 2.0))):
        snowrock((x, y, s * 0.3), (s * 1.3, s, s * 1.1), 1100 + k, 0.6, 'skala2' if k % 2 else 'skala')
    # two tall frozen crags flanking the north-east exit
    for k, (x, y) in enumerate(((10.0, 55.0), (26.0, 50.0))):
        pass


def pines():
    global G
    G = 'sosny'
    rr = random.Random(88)
    k = 0
    tries = 0
    while k < 13 and tries < 200:
        tries += 1
        a = rr.uniform(0, 2 * math.pi)
        ad = math.degrees(a) if math.degrees(a) <= 270 else math.degrees(a) - 360
        if gap_w(ad) < 0.6 or (-130 < ad < -50):   # keep the south (road side) open
            continue
        x, y = rimpt(a, rr.uniform(4.0, 10.0), rr)
        pine(x, y, rr.uniform(11, 19), 2000 + k, 0.5)
        k += 1


# ---------------------------------------------------------------- render-only context
FIGS = [(1.5, -64.0, 0.0), (1.4, -18.0, 0.0), (24.0, 4.0, 0.5), (13.5, -32.0, -0.9)]


def context_scene():
    global G
    G = 'ctx'
    rr = random.Random(9)
    S = 3000
    faces('c_snow', [[(-S, -S, -0.05), (S, -S, -0.05), (S, S, -0.05), (-S, S, -0.05)]], (0, 0, 1))
    # the tundra road from the south
    pts = [(0, -60), (2, -100), (-4, -150), (6, -220), (0, -320)]
    for (x0, y0), (x1, y1) in zip(pts, pts[1:]):
        faces('c_trail', [[(x0 - 4, y0, 0.0), (x0 + 4, y0, 0.0), (x1 + 4, y1, 0.0), (x1 - 4, y1, 0.0)]], (0, 0, 1))
    # tundra drifts and boulders around, far pines
    for k in range(40):
        a = rr.uniform(0, 2 * math.pi)
        d = rr.uniform(80, 260)
        x, y = math.cos(a) * d, math.sin(a) * d
        if y < -55 and abs(x) < 20:
            continue
        ash_drift((x, y, 0), rr.uniform(14, 34), rr.uniform(6, 12), rr.uniform(2, 5), rr.uniform(0, 3), 3000 + k,
                  'c_snow2' if k % 2 else 'c_snow')
    for k in range(16):
        a = rr.uniform(0, 2 * math.pi)
        d = rr.uniform(85, 220)
        x, y = math.cos(a) * d, math.sin(a) * d
        if y < -55 and abs(x) < 25:
            continue
        rock('c_rock' if k % 2 else 'c_rock2', (x, y, 1.0), (rr.uniform(3, 7), rr.uniform(3, 6), rr.uniform(2.5, 6)), 3100 + k, 10, flat=0.3)
    for k in range(60):
        a = rr.uniform(0.15, math.pi - 0.15) if k % 3 else rr.uniform(0, 2 * math.pi)
        d = rr.uniform(90, 300)
        x, y = math.cos(a) * d * 1.2, math.sin(a) * d
        if y < -55 and abs(x) < 25:
            continue
        h = rr.uniform(10, 20)
        cyl('c_pine', (x, y, 0), h * 0.3, h, 6, 0.0, (0, 0, rr.uniform(0, 3)))
        cyl('c_cap', (x, y, h * 0.45), h * 0.17, h * 0.57, 6, 0.0)
    # the Frostpeak mountains closing the horizon: rock cones with snow caps
    for k in range(16):
        a = math.radians(rr.uniform(20, 160)) if k < 12 else math.radians(rr.uniform(-160, -20))
        d = rr.uniform(1100, 1700)
        x, y = math.cos(a) * d, math.sin(a) * d
        h = rr.uniform(260, 480)
        r = rr.uniform(260, 400)
        rot = rr.uniform(0, 3)
        cyl('c_far' if k % 2 else 'c_far2', (x, y, -5), r, h, 6, 0.0, (0, 0, rot))
        cyl('c_cap', (x, y, -5 + h * 0.52), r * 0.5, h * 0.49, 6, 0.0, (0, 0, rot))
    for (fx, fy, frz) in FIGS:
        with place((fx, fy, 0), rz=frz), scaled(0.5):   # 5 studs in the game, which doubles the art
            boxr('c_man', -0.55, -0.05, -0.3, 0.3, 0, 2.2)
            boxr('c_man', 0.05, 0.55, -0.3, 0.3, 0, 2.2)
            boxr('c_man', -0.65, 0.65, -0.38, 0.38, 2.2, 4.0)
            boxr('c_man', -1.0, -0.68, -0.3, 0.3, 2.0, 3.9)
            boxr('c_man', 0.68, 1.0, -0.3, 0.3, 2.0, 3.9)
            box('c_man', (0, 0, 4.5), (0.8, 0.8, 1.0))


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
                nf.smooth = f.smooth
            except ValueError:
                pass
        b.free()
    xs = [v.co.x for v in out.verts]
    ys = [v.co.y for v in out.verts]
    zs = [v.co.z for v in out.verts]
    org = Vector(((min(xs) + max(xs)) / 2, (min(ys) + max(ys)) / 2, min(zs))) if g != 'ctx' else Vector()
    bmesh.ops.translate(out, verts=out.verts, vec=-org)
    name = (PREFIX if g != 'ctx' else 'ctx_') + g
    for e in out.edges:   # sculpted (smooth) faces keep their hard edges
        e.smooth = len(e.link_faces) == 2 and e.calc_face_angle(0) < 0.75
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
    stops = [(0.0, '#D9A088'), (0.05, '#A88C98'), (0.16, '#5E6A8E'), (0.4, '#2E3A60'), (1.0, '#141A30')]
    cr.elements[0].position, cr.elements[0].color = stops[0][0], (*lin(stops[0][1]), 1)
    cr.elements[1].position, cr.elements[1].color = stops[-1][0], (*lin(stops[-1][1]), 1)
    for pos, hx in stops[1:-1]:
        e = cr.elements.new(pos)
        e.color = (*lin(hx), 1)
    bg.inputs['Strength'].default_value = 1.0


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
    sc.render.resolution_percentage = PCT
    sc.view_settings.view_transform = 'AgX'
    sc.view_settings.look = 'AgX - Medium High Contrast'
    sc.view_settings.exposure = float(arg('--exposure', '-0.1'))
    setup_world()
    sun = bpy.data.objects.new('sun', bpy.data.lights.new('sun', 'SUN'))
    sun.data.energy = 2.4
    sun.data.color = (1.0, 0.66, 0.47)
    sun.data.angle = 0.05
    sun.rotation_euler = Euler((math.radians(70), 0, math.radians(-128)), 'XYZ')
    sc.collection.objects.link(sun)
    fill = bpy.data.objects.new('fill', bpy.data.lights.new('fill', 'SUN'))
    fill.data.energy = 1.25
    fill.data.color = (0.55, 0.65, 1.0)
    fill.rotation_euler = Euler((math.radians(40), 0, math.radians(40)), 'XYZ')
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
        ((3.0, -83.0, 7.5), (0.0, 0.0, 9.5), 24, 'PERSP'),         # (1) the tundra road, the gate, the skull behind it
        ((3.5, -31.0, 6.0), (-0.5, 20.0, 10.0), 21, 'PERSP'),       # (2) the plaza between the tusks
        ((27.0, -7.0, 6.5), (10.0, 24.0, 8.5), 21, 'PERSP'),         # (3) the Elite's place beside the skull
        ((44.0, -104.0, 82.0), (0.0, -2.0, 0.0), 30, 'PERSP'),      # (4) from above
        ((8.0, -40.0, 5.5), (28.0, -25.0, 2.5), 24, 'PERSP'),       # (5) check: hunters' camp
        ((-6.0, -30.0, 9.0), (-33.0, -4.0, 5.0), 26, 'PERSP'),      # (6) check: ribcage tunnel
    ]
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
        sc.render.filepath = os.path.join(HERE if i <= 4 else '/tmp', '%s_%d.png' % (VER, i))
        bpy.ops.render.render(write_still=True)
        print('RENDER', sc.render.filepath)


def main():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    rim()
    centre()
    skeletons()
    loose_bones()
    gate()
    camp()
    totems()
    ice()
    rocks()
    pines()
    sc = bpy.context.scene
    model = bpy.data.collections.new('cmentarzysko_mamutow')
    sc.collection.children.link(model)
    objs = []
    for g in sorted(BM):
        o = build_group(g, BM[g], model)
        objs.append(o)
        print('  %-22s %6d tris  %d mats' % (o.name, tris([o]), len(o.data.materials)))
    BM.clear()
    n = tris(objs)
    ref = marker(model)
    bpy.context.view_layer.update()
    vs = [(o.matrix_world @ v.co) for o in objs for v in o.data.vertices]
    lo = [round(min(v[i] for v in vs), 1) for i in range(3)]
    hi = [round(max(v[i] for v in vs), 1) for i in range(3)]
    print('TRIS', n, 'OBJECTS', len(objs), 'BBOX', lo, hi)
    print('LIGHTS', [tuple(round(c, 1) for c in p) for p, _, _ in LIGHTS])
    with open(os.path.join(HERE, 'stats.txt'), 'w') as f:
        f.write('tris=%d objects=%d bbox=%s..%s\n' % (n, len(objs), lo, hi))
        for o in objs:
            f.write('%s %d\n' % (o.name, tris([o])))
    for o in objs + [ref]:
        o.select_set(True)
    bpy.context.view_layer.objects.active = objs[0]
    glb = os.path.join(HERE, VER + '.glb')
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
