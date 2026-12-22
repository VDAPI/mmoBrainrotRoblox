"""Cmentarzysko Mamutów v01 (swiat.cmentarzysko-mamutow): the Mammoth Graveyard on the open tundra of Lodowe Szczyty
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

Units: 1 Blender unit = 1 stud. Origin = centre of the hollow at ground level (z 0 = flat terrain; the hollow is made
by the modelled snow banks of the rim, nothing goes below -0.5). The approach (tundra road) comes from -Y (game +Z).
Blender Z up, the GLB is Y up. One object per element group (mamuty_<group>), each with its own material slots,
object origin = bottom centre; the 1-stud marker cube `world_mammoth_graveyard_01__ref` sits at the scene origin.

    /tmp/bpyenv/bin/python build.py --ver v01 [--no-render] [--samples 24] [--shots 1234] [--pct 100]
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
    'kosc': '#D8C8A4', 'kosc2': '#BEAC88', 'kosc3': '#A89878', 'kiel': '#E6D4AC', 'kiel2': '#B89C70', 'oczodol': '#262A33',
    # frozen rock, gravel, pines (style C)
    'skala': '#5C6168', 'skala2': '#4E545B', 'skala3': '#6E737A', 'zwir': '#7E7B76',
    'sosna': '#24442F', 'sosna2': '#203C2A', 'sosna3': '#2B4C35', 'kora': '#4A3A2E',
    # hunters: hides, fur, wood, rope, ochre, lantern
    'skora': '#8A6A4C', 'skora2': '#6E5440', 'futro': '#9A8A74', 'futro2': '#5E4E40', 'drewno': '#5E4A38',
    'belki': '#3B2A1F', 'lina': '#A8946C', 'ochra': '#9A5A36', 'krzemien': '#3E4048', 'wegiel': '#221F1E',
    'popiol': '#8A8784', 'metal': '#3A3836', 'ogien': '#FFB35C',
}
EMIT = {'ogien': 4.0, 'lod_blask': 0.6}
ROUGH = {'lod': 0.18, 'lod2': 0.18, 'lod3': 0.2, 'lod_tafla': 0.06, 'lod_blask': 0.2, 'metal': 0.5, 'snieg': 0.95,
         'kiel': 0.55, 'kiel2': 0.6}
METAL = {'metal': 0.5}
CTX = {'c_snow': '#D6DEEA', 'c_snow2': '#C4CFDE', 'c_trail': '#C2C9D5', 'c_rock': '#4E545B', 'c_rock2': '#5C6168',
       'c_far': '#8A96B2', 'c_far2': '#7C88A6', 'c_cap': '#E4EAF4', 'c_pine': '#1E3A2A', 'c_man': '#3C4560'}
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


def tube(m, pts, radii, n=6, twist=0.0):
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
            b.faces.new([V[i][k], V[i][k2], V[i + 1][k2], V[i + 1][k]])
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


# ---------------------------------------------------------------- mammoth skull and tusks
TUSK_ARCH = [(3.8, -9.0, 1.5), (6.4, -13.2, 0.8), (9.8, -18.0, 1.4), (12.0, -22.6, 4.0), (12.2, -26.2, 8.4),
             (10.4, -28.6, 12.6), (7.4, -29.6, 15.2), (4.4, -28.8, 16.4), (2.1, -27.0, 16.0)]
TUSK_DOWN = [(3.8, -9.0, 1.5), (5.4, -12.4, 0.5), (7.6, -15.6, 0.45), (9.4, -18.4, 1.8), (9.6, -20.4, 4.2),
             (8.0, -21.2, 6.2), (5.8, -20.6, 7.0)]


def tusk(pts, r0, r1, sx, m='kiel', cut=None):
    p = [(sx * x, y, z) for x, y, z in pts]
    if cut:
        p = p[:cut]
    k = len(p)
    rad = [r0 + (r1 - r0) * (i / (k - 1)) ** 0.9 for i in range(k)] if not cut else \
        [r0 + (r1 - r0) * (i / (len(pts) - 1)) ** 0.9 for i in range(k)]
    tube(m, p, rad, 7)
    # a darker growth band near the root
    q0, q1 = Vector(p[0]), Vector(p[1])
    tube('kiel2', [tuple(q0 + (q1 - q0) * 0.25), tuple(q0 + (q1 - q0) * 0.5)], [r0 * 1.06, r0 * 1.04], 7)
    if cut:  # snapped end: jagged darker stump
        e = Vector(p[-1])
        hull('kiel2', [tuple(e + Vector((random.Random(cut + i).uniform(-1, 1), random.Random(cut * 3 + i).uniform(-1, 1),
                                         random.Random(cut * 7 + i).uniform(-1, 1))) * rad[-1] * 0.9) for i in range(8)])


def mskull(c, rz=0.0, s=1.0, tusks=('arch', 'arch'), seed=0, tilt=0.0, snow=True):
    """Mammoth skull facing local -Y: tall domed cranium, big nasal opening, tusk sheaths, tusks (style per side:
    'arch', 'down', 'cut', None)."""
    with place(c, rz=rz, rx=tilt):
        with scaled(s):
            P = []
            for sx in (-1, 1):
                P += [(sx * 6.0, 8.0, 0.0), (sx * 6.6, 7.2, 7.5), (sx * 4.2, 6.2, 12.2), (sx * 4.6, 0.5, 12.0),
                      (sx * 5.2, -4.8, 9.0), (sx * 4.6, -7.0, 4.2), (sx * 3.4, -6.6, 1.2), (sx * 5.2, 0.0, 0.0),
                      (sx * 4.2, -5.0, 0.4), (sx * 7.2, -1.2, 5.2), (sx * 6.9, 2.4, 6.4)]
            P += [(0, 5.2, 13.4), (0, 1.0, 13.0), (0, 8.6, 6.0), (0, -7.3, 3.0)]
            hull('kosc', P)
            # brow ridge and the forehead plate (slightly darker bone)
            hull('kosc2', [(sx * 4.8, -4.2, z) for sx in (-1, 1) for z in (8.6, 10.0)] +
                 [(sx * 3.8, -2.8, 11.2) for sx in (-1, 1)] + [(sx * 4.6, -4.9, 8.2) for sx in (-1, 1)])
            # nasal opening (big dark hole on the face), eye sockets
            # wide oval nasal opening high on the face, a dark cleft between the tusk sheaths
            hull('oczodol', [(sx * 2.5, -5.55, 7.9) for sx in (-1, 1)] + [(sx * 1.6, -5.15, 9.1) for sx in (-1, 1)] +
                 [(sx * 1.5, -5.95, 6.9) for sx in (-1, 1)] + [(0, -4.6, 8.2)])
            for sx in (-1, 1):
                # orbits: deep sockets on the front corners under a heavy brow, the cheek arch running back below them
                hull('oczodol', [(sx * 4.3, -5.35, 7.0), (sx * 5.5, -4.75, 7.0), (sx * 4.5, -5.25, 8.3), (sx * 5.4, -4.7, 8.2),
                                 (sx * 5.0, -5.6, 7.6), (sx * 6.0, -3.6, 7.6)])
                hull('kosc2', [(sx * 4.0, -5.4, 8.5), (sx * 5.9, -4.6, 8.5), (sx * 4.2, -5.0, 9.3), (sx * 6.0, -4.0, 9.1),
                               (sx * 5.0, -5.6, 8.7)])
                beam('kosc2', (sx * 5.4, -4.7, 5.9), (sx * 6.9, -0.8, 5.0), 0.7, 0.9)
                # a crack running down the dome
                beam('kosc3', (sx * 2.0, 2.0, 12.95), (sx * 3.8, -1.5, 11.6), 0.12, 0.3)
                # tusk sheaths
                tube('kosc2', [(sx * 3.0, -5.6, 3.6), (sx * 3.4, -7.4, 2.4), (sx * 3.8, -9.0, 1.5)], [1.9, 2.05, 2.1], 7)
                st = tusks[0 if sx < 0 else 1]
                if st == 'arch':
                    tusk(TUSK_ARCH, 1.6, 0.28, sx)
                elif st == 'down':
                    tusk(TUSK_DOWN, 1.55, 0.3, sx)
                elif st == 'cut':
                    tusk(TUSK_DOWN, 1.55, 0.3, sx, cut=4)
            # the back of the skull: a heavy occipital ridge, the dark foramen and two condyles low down
            hull('kosc2', [(sx * 5.4, 7.6, z) for sx in (-1, 1) for z in (6.4, 8.2)] + [(sx * 3.4, 6.6, 11.4) for sx in (-1, 1)] +
                 [(0, 8.9, 7.4), (0, 7.4, 11.0)])
            hull('oczodol', [(sx * 1.1, 8.25, z) for sx in (-1, 1) for z in (2.6, 4.4)] + [(0, 8.6, 3.5)])
            for sx in (-1, 1):
                blob('kosc3', (sx * 1.9, 8.2, 2.4), (0.8, 0.7, 1.0), 31 + sx, 8)
            # snow on the dome
            if snow:
                hull('snieg', [(sx * 3.8, y, 11.6) for sx in (-1, 1) for y in (-1.0, 5.6)] +
                     [(sx * 2.4, y, 13.3) for sx in (-1, 1) for y in (0.8, 4.8)] + [(0, 3.0, 13.9)])


# ---------------------------------------------------------------- skeletons
SPINE = [(-17.0, 1.2), (-14.0, 3.8), (-11.0, 6.0), (-7.0, 7.0), (-3.0, 7.6), (1.0, 8.4), (4.0, 8.8), (7.0, 8.0),
         (9.5, 6.6), (11.5, 5.4)]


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
            ys = [-16.5 + i * 1.55 for i in range(19)]
            for i, y in enumerate(ys):
                z = spine_z(y) + z0
                sc = 1.0 if -12 < y < 9 else 0.75
                cyl('kosc' if i % 2 else 'kosc3', (0, y, z), 0.85 * sc, 1.15, 7, 0.8 * sc, (math.pi / 2, 0, 0))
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
                              (sx * 5.5 * w, y - 1.0, -0.6), 7)
                    rad = [0.42, 0.44, 0.42, 0.4, 0.36, 0.33, 0.3]
                    if (sx, i) in snapped:
                        k = 3 + (i % 2)
                        tube('kosc' if i % 2 else 'kosc3', pts[:k], rad[:k], 5)
                        # the snapped lower part lying in the snow
                        q = Vector(pts[-1])
                        tube('kosc3', [(q.x + sx * 0.8, q.y + 0.6, 0.15), (q.x + sx * 2.6, q.y + 2.2, 0.2), (q.x + sx * 3.6, q.y + 4.4, 0.2)],
                             [0.36, 0.34, 0.3], 5)
                    else:
                        tube('kosc' if i % 2 else 'kosc3', pts, rad, 5)
                        # snow along the top of the rib
                        tube('snieg', [(p[0], p[1], p[2] + 0.34) for p in pts[1:3]], [0.3, 0.26], 4)
            # pelvis (wide plate with wings) and shoulder blades
            zp = spine_z(-12) + z0
            hull('kosc2', [(sx * 4.6, -12.5, zp - 0.4) for sx in (-1, 1)] + [(sx * 4.0, -11.0, zp + 1.8) for sx in (-1, 1)] +
                 [(sx * 1.5, -13.6, zp - 1.6) for sx in (-1, 1)] + [(sx * 2.5, -10.4, zp - 1.0) for sx in (-1, 1)] +
                 [(sx * 3.8, -12.0, zp - 2.8) for sx in (-1, 1)])
            for sx in (-1, 1):
                box('oczodol', (sx * 2.6, -12.0, zp - 1.4), (1.4, 0.9, 1.2), (0, 0, sx * 0.3))
                zsc = spine_z(6) + z0
                hull('kosc2', [(sx * 3.6, 7.4, zsc - 0.6), (sx * 4.2, 4.6, zsc - 0.8), (sx * 5.6, 6.6, zsc - 4.4),
                               (sx * 5.9, 5.4, zsc - 4.6), (sx * 3.9, 6.2, zsc - 0.2), (sx * 5.0, 5.8, zsc - 2.6)])
                if legs:
                    # hind leg: femur down-out from the hip, shin along the ground; front leg the same at the shoulder
                    longbone('kosc', (sx * 4.4, -11.6, max(zp - 2.0, 0.6)), (sx * 8.2, -9.6, 0.5), 0.5)
                    longbone('kosc3', (sx * 8.6, -9.0, 0.35), (sx * 9.2, -4.2, 0.35), 0.38)
                    longbone('kosc', (sx * 5.6, 6.6, max(zsc - 4.6, 0.8)), (sx * 8.4, 8.4, 0.5), 0.52)
                    longbone('kosc3', (sx * 8.8, 9.2, 0.35), (sx * 9.4, 14.0, 0.35), 0.4)
                    for t in range(4):  # toe bones
                        blob('kosc2', (sx * (8.8 + t * 0.6), 14.8 + rr.uniform(-0.2, 0.2), 0.25), (0.35, 0.5, 0.3), seed + t, 7)
                # snow banked along the flanks, burying rib ends and the belly line
                drift((sx * 6.2, -1.0, 0), 11.0, 2.6, 1.7 + rr.uniform(-0.2, 0.3), 1.5708 + sx * 0.05, seed + 20 + sx,
                      'snieg2' if sx > 0 else 'snieg')
            drift((0, -1.0, 0), 8.0, 3.2, 0.9, 1.5708, seed + 30, 'snieg')
            # tail vertebrae trailing into the snow
            for k in range(5):
                vertebra((rr.uniform(-0.3, 0.3), -18.0 - k * 1.1, 0.25 - 0.05 * k), 0.5 - 0.05 * k, rr.uniform(-0.3, 0.3), False)
            if skull:
                mskull((0, 15.4, 0.0 - sink * 0.5), math.pi, 0.5, skull_tusks, seed + 40, tilt=-0.1)
            if ice:
                for k in range(4):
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
    n = 120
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
            row.append((x, y, max(-0.3, hs[i % n] * hf * g) if hf > 0 else -0.3))
        rows.append(row)

    def mat(i, j):
        if i == 2 or i == 3:
            return 'snieg'
        if i == 0:
            return 'snieg3'
        return 'snieg2' if (j // 3) % 2 else 'snieg'
    grid('snieg', rows, (0, 0, 1), mat)
    # wind-carved cornices on the inner crest, wider drifts on the banks
    for k in range(26):
        a = 2 * math.pi * (k + rr.uniform(0, 0.6)) / 26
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
def centre():
    global G
    G = 'czaszka'
    SK, SY = 1.5, 22.0

    def W(x, y):
        return (x * SK, SY + y * SK, 0)
    mskull((0.0, SY, -1.0), 0.0, SK, ('arch', 'arch'), 1)
    # buried in snow and ice to the jaw line, ice crust and shards round the base (skull-local positions)
    for k, (x, y, L, Wd, h, rz) in enumerate(((0, 8.5, 8, 3.6, 2.8, 0.0), (-7, 2, 4.5, 3.4, 2.1, 1.6), (7, 2, 4.5, 3.4, 2.0, 1.5),
                                             (-4, -6.2, 3.2, 1.7, 1.1, 0.3), (4.2, -6.4, 3.2, 1.6, 1.0, -0.3))):
        drift(W(x, y), L * SK, Wd * SK, h * SK, rz, 600 + k, 'snieg' if k % 2 else 'snieg2')
    for k, (x, y, s) in enumerate(((-8.5, 5.5, 1.5), (8.8, 6.0, 1.3), (-7.0, -5.5, 0.9), (9.0, -3.5, 1.0), (1.5, 11.0, 1.3))):
        ice_cluster(W(x, y), s, 650 + k, 5, k in (0, 1, 4))
    # snow drifts round the tusk roots where they touch the ground
    for sx in (-1, 1):
        drift(W(sx * 8.2, -15.8), 5.0, 2.4, 1.6, 1.0 * sx, 640 + sx, 'snieg')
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
        mskull((-12.0, 22.0, -0.6), 2.4, 0.46, ('arch', 'cut'), 23, tilt=0.15)
    G = 'szkielet_c'   # sunk in the ice field (NE)
    mammoth((24.0, 36.0, 0.0), 2.3, 0.82, 33, sink=2.6, missing={(1, 1), (-1, 5), (1, 8)}, snapped={(-1, 2), (1, 6), (-1, 9)},
            skull_tusks=('down', 'down'), ice=True)


def loose_bones():
    global G
    G = 'kosci'
    rr = random.Random(44)
    # lone tusks lying in the snow
    for k, (x, y, rz, s) in enumerate(((-12, -30, 0.5, 0.55), (52, -16, 2.0, 0.5), (-46, 26, 3.6, 0.6), (8, -24, 4.2, 0.4))):
        with place((x, y, -0.2), rz=rz):
            with scaled(s):
                p = [(0, 0, 0.9), (3, 0.6, 0.7), (7, 2.4, 0.8), (10.5, 5.4, 1.6), (12.4, 9.0, 3.2), (12.0, 12.0, 4.6)]
                tube('kiel', p[:5 if k % 2 else 6], [1.5, 1.4, 1.2, 0.95, 0.7, 0.35][:5 if k % 2 else 6], 7)
                drift((5, 1.4, 0), 4.0, 2.0, 1.6, 0.25, 800 + k, 'snieg')
    # leg bones, vertebrae, a pelvis, small skulls of calves
    for k in range(9):
        a = rr.uniform(0, 6.28)
        x, y = [(-18, 2), (-4, -36), (24, -4), (50, 24), (-50, -12), (6, 36), (-30, 44), (32, -40), (-20, -20)][k]
        L = rr.uniform(4, 7)
        longbone('kosc' if k % 2 else 'kosc3', (x, y, 0.35), (x + L * math.cos(a), y + L * math.sin(a), 0.3), rr.uniform(0.4, 0.55))
        for j in range(2):
            vertebra((x + rr.uniform(-3, 3), y + rr.uniform(-3, 3), 0.3), rr.uniform(0.5, 0.75), rr.uniform(0, 6))
    for k, (x, y, rz) in enumerate(((-44, -30, 0.8), (30, 50, 3.0), (-4, -42, 2.4))):
        mskull((x, y, -0.3), rz, 0.22, ('down', 'down') if k != 1 else ('cut', None), 860 + k, tilt=0.1)


# ---------------------------------------------------------------- entrance gate of planted tusks
def gate():
    global G
    G = 'brama'
    gy = -50.0
    for sx in (-1, 1):
        p = [(sx * 10.6, gy, -1.2), (sx * 11.0, gy + 0.4, 4.0), (sx * 10.4, gy + 0.8, 9.0), (sx * 8.6, gy + 1.0, 13.4),
             (sx * 6.0, gy + 1.0, 16.4), (sx * 3.4, gy + 0.6, 17.9), (sx * 1.7, gy, 17.8)]
        tube('kiel', p, [1.9, 1.75, 1.5, 1.2, 0.9, 0.6, 0.3], 8)
        # rope lashing rings and a cairn round the root
        for z, r in ((1.2, 2.0), (2.0, 2.0)):
            cyl('lina', (sx * 10.65, gy + 0.05, z), r, 0.3, 8)
        cyl('ochra', (sx * 10.7, gy + 0.2, 3.2), 1.95, 0.45, 8)
        for j in range(7):
            a = 2 * math.pi * j / 7
            snowrock((sx * 10.6 + math.cos(a) * 2.6, gy + math.sin(a) * 2.4, 0.3), (1.1, 0.9, 0.9), 70 + j + (sx + 1) * 10, 0.6, 'skala2')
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
    for k in range(6):
        a = 2 * math.pi * k / 6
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
    for k in range(6):
        a = 2 * math.pi * k / 6 + rr.uniform(-0.2, 0.2)
        rock('skala' if k % 2 else 'skala2', (x + math.cos(a) * 1.3 * s, y + math.sin(a) * 1.3 * s, z + 0.3 * s), (0.8 * s, 0.7 * s, 0.6 * s),
             seed * 10 + k, 8)
    rock('skala3', (x, y, z + 0.9 * s), (1.0 * s, 0.9 * s, 0.6 * s), seed * 10 + 9, 8)
    zz = z + 1.4 * s
    for k in range(4):
        cyl('kosc' if k % 2 else 'kosc3', (x, y, zz), 0.8 * s * (1 - 0.08 * k), 0.75 * s, 7, 0.7 * s * (1 - 0.08 * k), (0, 0, rr.uniform(0, 1)))
        zz += 0.75 * s
        cyl('ochra' if k % 2 == 0 else 'lina', (x, y, zz - 0.05 * s), 0.72 * s * (1 - 0.08 * k), 0.16 * s, 7)
        zz += 0.1 * s
    mskull((x, y, zz - 0.2 * s), rz, 0.2 * s, ('down', 'down'), seed + 1, tilt=-0.25, snow=True)
    with place((x, y, zz), rz=rz):
        for k, dx in enumerate((-0.9, -0.3, 0.3, 0.9)):
            L = (1.2 + 0.4 * (k % 2)) * s
            beam('lina', (dx * s, -1.5 * s, 0.6 * s), (dx * s, -1.55 * s, 0.6 * s - L), 0.05)
            hull('kosc', [(dx * s + ddx, -1.55 * s + ddy, 0.6 * s - L + dz) for ddx, ddy, dz in
                          ((0.15, 0, 0), (-0.15, 0, 0), (0, 0.1, 0), (0, -0.1, 0), (0, 0, -0.55 * s), (0, 0, 0.1))])
    drift((x, y, z), 2.2 * s, 1.6 * s, 0.6 * s, rr.uniform(0, 3), seed + 7, 'snieg')


def camp():
    global G
    G = 'oboz'
    cx, cy = 24.0, -27.0
    lean_to((cx + 4.0, cy - 3.0, 0.0), 0.5)
    # cold fire ring: stones, grey ash, charred logs in a three-point star, a dusting of snow
    fx, fy = cx - 4.5, cy + 2.0
    for k in range(9):
        a = 2 * math.pi * k / 9
        snowrock((fx + math.cos(a) * 2.0, fy + math.sin(a) * 2.0, 0.15), (0.55, 0.45, 0.45), 300 + k, 0.7, 'skala2')
    cyl('popiol', (fx, fy, -0.1), 1.6, 0.22, 8, 1.4)
    for k in range(3):
        a = 2 * math.pi * k / 3 + 0.4
        beam('wegiel', (fx + math.cos(a) * 0.2, fy + math.sin(a) * 0.2, 0.25), (fx + math.cos(a) * 1.4, fy + math.sin(a) * 1.4, 0.2), 0.3)
    hull('snieg', [(fx + math.cos(a) * 0.9, fy + math.sin(a) * 0.9, 0.12) for a in (0.3, 1.9, 3.5, 5.0)] + [(fx + 0.2, fy, 0.3)])
    # logs to sit on: a big vertebra and a leg bone
    vertebra((fx - 3.4, fy - 1.2, 0.5), 0.9, 0.4, False)
    longbone('kosc3', (fx + 1.0, fy + 3.2, 0.45), (fx + 4.6, fy + 2.6, 0.45), 0.45)
    # abandoned sled, half sunk, tipped
    sled((cx - 12.0, cy - 6.0, -0.15), 0.9, 0.12)
    drift((cx - 12.0, cy - 9.5, 0), 4.2, 1.6, 1.0, 0.9, 310, 'snieg')
    # broken spears: stuck in the snow and lying (kept apart, none crossing)
    for k, (x, y, dx, dy, h, br) in enumerate(((cx - 1, cy + 6, 0.8, 0.3, 6.5, False), (cx + 1.6, cy + 6.6, -0.4, 0.6, 5.5, True),
                                               (cx + 3.8, cy + 6.0, 0.9, 0.9, 6.0, False), (cx - 8, cy + 9, 0.0, 1.5, 4.0, True),
                                               (cx + 10, cy - 8, 1.2, -0.4, 5.0, True))):
        spear((x, y, -0.4), (x + dx, y + dy, h), br, 320 + k)
    for k, (x, y, a) in enumerate(((cx - 6, cy - 1, 0.2), (cx + 8, cy + 3, 1.9), (cx - 15, cy + 2, 2.8))):
        spear((x, y, 0.2), (x + 5 * math.cos(a), y + 5 * math.sin(a), 0.25), k != 1, 340 + k)
    # bone wind-chime tripod beside the lean-to
    chime_tripod((cx + 11.0, cy + 2.0, 0.0), 7.5, 350)
    # a hide stretching frame? no - a pile of sawn tusk pieces and a mallet
    for k in range(4):
        tube('kiel', [(cx + 1 + k * 0.9, cy - 9, 0.4), (cx + 1.6 + k * 0.9, cy - 12, 0.45)], [0.42, 0.36], 6)
    beam('drewno', (cx + 5.4, cy - 9.0, 0.25), (cx + 7.4, cy - 10.6, 0.25), 0.16)
    box('drewno', (cx + 7.6, cy - 10.8, 0.4), (0.7, 0.7, 1.2), (0, 0, 0.7))


def totems():
    global G
    G = 'totemy'
    for k, (x, y, s, rz) in enumerate(((-20.0, -48.0, 1.1, 0.0), (21.0, -46.0, 1.0, -0.2), (-50.0, 30.0, 1.0, -1.9),
                                       (52.0, 32.0, 0.95, 2.2), (-16.0, 6.0, 1.15, 1.2))):
        totem((x, y, 0.0), s, rz, 1500 + k * 10)
    chime_tripod((14.0, 6.0, 0.0), 8.0, 1600)


# ---------------------------------------------------------------- ice, rocks, pines
def ice():
    global G
    G = 'lod'
    for k, (x, y, s) in enumerate(((-48, -30, 1.4), (44, -34, 1.0), (-20, 44, 1.3), (48, -2, 1.1), (-52, 0, 1.0),
                                   (-6, 46, 0.9), (30, -10, 0.8), (-22, -16, 0.9), (54, 14, 1.2), (-38, 42, 0.8), (12, -46, 0.7))):
        ice_cluster((x, y, 0), s, 1700 + k, 6, k % 3 == 0)
    # a tall ice spire on the north rim as a silhouette landmark
    for k in range(5):
        shard((-6 + k * 2.4, 54 + (k % 2) * 1.6, 1.5), 16 - abs(k - 2) * 4, 2.2 - abs(k - 2) * 0.4, 0.15 * (k - 2), 1800 + k,
              ('lod2', 'lod', 'lod_blask', 'lod', 'lod3')[k])


def rocks():
    global G
    G = 'skaly'
    rr = random.Random(77)
    for k in range(22):
        a = 2 * math.pi * (k + rr.uniform(-0.3, 0.3)) / 22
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
    while k < 22 and tries < 200:
        tries += 1
        a = rr.uniform(0, 2 * math.pi)
        ad = math.degrees(a) if math.degrees(a) <= 270 else math.degrees(a) - 360
        if gap_w(ad) < 0.6 or (-130 < ad < -50):   # keep the south (road side) open
            continue
        x, y = rimpt(a, rr.uniform(4.0, 10.0), rr)
        pine(x, y, rr.uniform(11, 19), 2000 + k, 0.5)
        k += 1


# ---------------------------------------------------------------- render-only context
FIGS = [(-2.0, -34.0, 0.3), (-31.0, -3.0, 1.6), (2.0, -16.0, 2.9)]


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
        with place((fx, fy, 0), rz=frz):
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
    fill.data.energy = 0.8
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
        ((74.0, -86.0, 58.0), (0.0, 6.0, 8.0), 24, 'PERSP'),        # (1) 3/4 game camera from the SE
        ((-92.0, 22.0, 30.0), (4.0, 4.0, 5.0), 26, 'PERSP'),        # (2) from the NW rim over the ice pool
        ((1.5, -76.0, 5.0), (0.0, 10.0, 10.0), 24, 'PERSP'),          # (3) player eye on the tundra road, gate ahead
        ((0.0, 0.0, 300.0), (0.0, 0.0001, 0.0), 0, 'ORTHO'),         # (4) top-down footprint
        ((44.0, -58.0, 16.0), (24.0, -26.0, 3.0), 30, 'PERSP'),       # (5) check: hunters' camp
        ((-6.0, -30.0, 9.0), (-33.0, -4.0, 5.0), 26, 'PERSP'),       # (6) check: ribcage tunnel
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
