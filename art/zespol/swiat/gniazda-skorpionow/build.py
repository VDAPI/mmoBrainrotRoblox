"""Gniazda Skorpionow v01 (swiat.gniazda-skorpionow): the Scorpion Nests in the Scorpion Dunes, Spalone Pustkowia
(lvl 55-63), the home of the desert scorpions.

A sunken bowl of flat sand ringed by towering wind-carved fins of sandstone and basalt (30-61 studs) that lean in over
it like breaking waves, honeycombed with burrows from fist-size to one 14 studs wide (dark, walk-in, in the tallest
fin). The landmark is a colossal shed scorpion shell half buried in the ash: a dry, empty, split husk whose raised
claws make a walk-under arch and whose segmented tail curls high over the bowl. Clusters of pale translucent egg sacs
with a faint amber glow, funnel pits, drag trails, clean old bones; a half-buried caravan wreck with broken jars and a
last lantern, a tilted stone marker with invented glyphs by the way in. No gore: everything is dry, old and clean.

Units: 1 Blender unit = 1 stud. Origin = the middle of the bowl at sand level. The way in comes from -Y (game +Z at
rot 0). Blender Z up, the GLB is Y up. One object per element group (skorp_<group>), each with its own material slots,
object origin = bottom centre; the 1-stud marker cube `world_scorpion_nests_01__ref` sits at the scene origin.

    /tmp/bpyenv/bin/python build.py --ver v01 [--no-render] [--samples 24] [--shots 1234] [--res 100] [--out DIR]
"""
import math
import os
import random
import sys

import bpy  # noqa: E402
import bmesh
from mathutils import Euler, Matrix, Vector
from mathutils.bvhtree import BVHTree

argv = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else sys.argv[1:]


def arg(name, default=None):
    return argv[argv.index(name) + 1] if name in argv else default


HERE = os.path.dirname(os.path.abspath(__file__))
OUT = arg('--out', HERE)
VER = arg('--ver', 'v01')
SAMPLES = int(arg('--samples', '24'))
RENDER = '--no-render' not in argv
REF = 'world_scorpion_nests_01'

PAL = {
    # wind-carved sandstone (rust to ochre) and basalt
    'piask': '#94694F', 'piask2': '#7E5744', 'piask3': '#AE8566', 'piask4': '#69493D',
    'bazalt': '#45434C', 'bazalt2': '#57545E', 'bazalt3': '#35343C', 'warga': '#C09A72', 'warga2': '#77727A',
    'nora': '#2A1E1C', 'czern': '#0E0B0C',
    # sand and ash
    'piasek': '#A89272', 'piasek2': '#978163', 'piasek3': '#AE997A', 'slad': '#7C6A54', 'popiol': '#8C857E', 'popiol3': '#9E968D',
    # the shed shell
    'pancerz': '#E0BE86', 'pancerz2': '#CBA167', 'pancerz3': '#A67A48', 'staw': '#6B4730', 'wnetrze': '#3A2620', 'zadlo': '#4A2C22',
    # egg sacs
    'jajo': '#E9C48C', 'jajo2': '#DDAF70', 'jajo_rdzen': '#FFA83E', 'nici': '#CFC4AE',
    # caravan, marker, bones, bushes
    'drewno': '#6E5B49', 'deski': '#88745C', 'belki': '#4E4034', 'kora': '#5E5246', 'wegiel2': '#3A322E',
    'plotno': '#7D4A3A', 'plotno2': '#CDBB98', 'lina': '#A8946C', 'dzban': '#A8603E', 'dzban2': '#C47C52', 'dzban_c': '#4A2C22',
    'worek': '#A8966E', 'metal': '#2C2A2E', 'ogien': '#FFB35C', 'glaz': '#8D8577', 'glaz2': '#756E63', 'glif': '#3E3A38',
    'turkus': '#4F9A94', 'kosc': '#E2D9C4', 'kosc2': '#C8BCA2', 'oczodol': '#1A1512', 'zar': '#FF6A1F',
}
EMIT = {'jajo_rdzen': 3.0, 'ogien': 4.0, 'zar': 2.4, 'jajo': 0.18, 'jajo2': 0.18}
ALPHA = {'jajo': 0.42, 'jajo2': 0.5}
ROUGH = {'metal': 0.5, 'pancerz': 0.5, 'pancerz2': 0.5, 'pancerz3': 0.55, 'zadlo': 0.35, 'jajo': 0.35, 'jajo2': 0.35, 'bazalt': 0.75}
METAL = {'metal': 0.5}
CTX = {'c_sand': '#9C876A', 'c_sand2': '#8F7B60', 'c_sand3': '#A59075', 'c_road': '#8B7960', 'c_far': '#4A4258', 'c_far2': '#3A3448',
       'c_volc': '#2E2729', 'c_lava': '#FF6A1F', 'c_smoke': '#3E383E', 'c_smoke2': '#4A4248', 'c_rock': '#4A444A', 'c_man': '#3C5478',
       'c_man2': '#C8A88C', 'c_sc': '#B98A4C', 'c_sc2': '#6B3A2A'}
EMIT.update({'c_lava': 3.0})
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


def poly(m, pts):
    b = bmesh.new()
    vs = [b.verts.new(XF @ Vector(p)) for p in pts]
    b.faces.new(vs)
    BMg = BM.setdefault(G, {}).setdefault(m, bmesh.new())
    mp = {v: BMg.verts.new(v.co) for v in b.verts}
    for f in b.faces:
        BMg.faces.new([mp[v] for v in f.verts])
    b.free()


def jar(c, s=1.0, rot=(0, 0, 0), m='dzban', broken=False, seed=0):
    """Clay water jar: fat belly, narrow neck, lip; broken = lower half with jagged rim."""
    M = mtx(c, rot)
    rr = random.Random(seed)
    prof = [(0, 0.45), (0.35, 0.85), (1.0, 1.0), (1.6, 0.8), (2.05, 0.38), (2.45, 0.32), (2.6, 0.45)]
    n = 7
    rings = []
    for z, r in prof:
        rings.append([(r * s * math.cos(2 * math.pi * (i + 0.5) / n), r * s * math.sin(2 * math.pi * (i + 0.5) / n), z * s)
                      for i in range(n)])
    if broken:
        top = [(p[0], p[1], s * rr.uniform(0.7, 1.3)) for p in rings[2]]
        hull(m, rings[0] + rings[1] + top, M)
        hull('dzban_c', [(p[0] * 0.92, p[1] * 0.92, p[2] + 0.02) for p in rings[1]], M)
        return
    for a, b_ in ((0, 2), (2, 4)):
        hull(m, [p for r_ in rings[a:b_ + 1] for p in r_], M)
    hull('dzban2', rings[4] + rings[5] + rings[6], M)
    hull('dzban_c', [(p[0] * 0.6, p[1] * 0.6, p[2] + 0.03) for p in rings[6]], M)


def shard(c, s, seed, m='dzban'):
    rr = random.Random(seed)
    hull(m, [(c[0] + rr.uniform(-s, s), c[1] + rr.uniform(-s, s), c[2] + rr.uniform(0, 0.12)) for _ in range(5)])


def wheel(c, r, rot, m='drewno', spokes=6, broken=0):
    """Cart wheel: rim segments + hub + spokes; broken = number of missing rim segments/spokes."""
    M = mtx(c, rot)
    n = 10
    for i in range(n - broken):
        a0, a1 = 2 * math.pi * i / n, 2 * math.pi * (i + 1) / n
        hull(m, [((r - dr) * math.cos(a), (r - dr) * math.sin(a), dz) for a in (a0, a1) for dr in (0, 0.32)
                 for dz in (-0.2, 0.2)], M)
    hull('belki', [(0.42 * math.cos(2 * math.pi * i / 6), 0.42 * math.sin(2 * math.pi * i / 6), dz)
                   for i in range(6) for dz in (-0.35, 0.35)], M)
    for i in range(spokes - (1 if broken else 0)):
        a = 2 * math.pi * (i + 0.3) / spokes
        hull('belki', [(rr_ * math.cos(a) + dx, rr_ * math.sin(a) + dy, dz) for rr_ in (0.35, r - 0.2)
                       for dx, dy in ((-0.07 * math.sin(a), 0.07 * math.cos(a)), (0.07 * math.sin(a), -0.07 * math.cos(a)))
                       for dz in (-0.09, 0.09)], M)


def skull(c, s=1.0, rz=0.0, horns=True, seed=0, tilt=0.0):
    """Bleached horned animal skull lying on the sand (invented beast, no blood)."""
    with place(c, rz=rz, rx=tilt):
        hull('kosc', [(x * s, y * s, z * s) for x, y, z in
                      ((-0.7, -0.6, 0), (0.7, -0.6, 0), (-0.75, 0.6, 0), (0.75, 0.6, 0), (-0.65, -0.4, 0.95),
                       (0.65, -0.4, 0.95), (-0.6, 0.55, 0.9), (0.6, 0.55, 0.9), (-0.3, -2.0, 0.05), (0.3, -2.0, 0.05),
                       (-0.25, -1.9, 0.45), (0.25, -1.9, 0.45))])
        for sx in (-1, 1):
            box('oczodol', (sx * 0.42 * s, -0.62 * s, 0.6 * s), (0.36 * s, 0.12 * s, 0.32 * s), (0.3, 0, sx * 0.4))
            box('oczodol', (sx * 0.1 * s, -1.95 * s, 0.28 * s), (0.12 * s, 0.1 * s, 0.14 * s))
            if horns:
                p0 = Vector((sx * 0.6 * s, 0.3 * s, 0.8 * s))
                p1 = p0 + Vector((sx * 1.0 * s, 0.5 * s, 0.5 * s))
                p2 = p1 + Vector((sx * 0.6 * s, 0.9 * s, -0.2 * s))
                p3 = p2 + Vector((sx * -0.2 * s, 0.7 * s, -0.4 * s))
                limb('kosc2', p0, p1, 0.26 * s, 0.2 * s, 5)
                limb('kosc2', p1, p2, 0.2 * s, 0.13 * s, 5)
                limb('kosc2', p2, p3, 0.13 * s, 0.0, 4)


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


def thorn_bush(c, s, seed):
    rr = random.Random(seed)
    x, y, z = c
    for k in range(7):
        a = rr.uniform(0, 6.28)
        el = rr.uniform(0.5, 1.1)
        L = rr.uniform(1.6, 2.8) * s
        p1 = Vector((x + math.cos(a) * math.cos(el) * L, y + math.sin(a) * math.cos(el) * L, z + math.sin(el) * L))
        limb('wegiel2' if k % 2 else 'kora', (x, y, z), p1, 0.12 * s, 0.03, 4)
        p2 = p1 + Vector((math.cos(a + 0.8) * 0.9 * s, math.sin(a + 0.8) * 0.9 * s, 0.4 * s))
        beam('kora', p1, p2, 0.06)


# ---------------------------------------------------------------- faces with a sure outside
WALL = []        # triangles of the rock, for ray casts
MOUTHS = []      # (centre, normal, radius) of every burrow


def tri(m, a, b, c, wall=False):
    BMg = BM.setdefault(G, {}).setdefault(m, bmesh.new())
    a, b, c = XF @ Vector(a), XF @ Vector(b), XF @ Vector(c)
    if (b - a).cross(c - a).length < 1e-5:
        return
    BMg.faces.new([BMg.verts.new(p) for p in (a, b, c)])
    if wall:
        WALL.append((a, b, c))


def quad(m, a, b, c, d, wall=False):
    if (a - c).length < (b - d).length:
        tri(m, a, b, c, wall)
        tri(m, a, c, d, wall)
    else:
        tri(m, a, b, d, wall)
        tri(m, b, c, d, wall)


def quad_to(m, a, b, c, d, side):
    """A quad facing the direction `side`."""
    a, b, c, d = Vector(a), Vector(b), Vector(c), Vector(d)
    if (c - a).cross(d - b).dot(Vector(side)) < 0:
        a, b, c, d = d, c, b, a
    quad(m, a, b, c, d)


# ---------------------------------------------------------------- the fins: strata, wind carving, burrows
SAND_L = [(-9, 'piask4'), (4.0, 'piask2'), (9.0, 'piask'), (17.0, 'piask3'), (21.0, 'piask2'), (28.0, 'piask'), (35.5, 'bazalt2'), (38.0, 'piask3'),
          (44.0, 'piask'), (51.0, 'piask2'), (54.0, 'piask3')]
BAS_L = [(-9, 'bazalt3'), (6.0, 'bazalt'), (17.0, 'bazalt2'), (21.0, 'bazalt'), (30.0, 'bazalt3'), (35.5, 'bazalt2'), (42.0, 'bazalt')]
MIX = {'piask': 'piask2', 'piask2': 'piask4', 'piask3': 'piask', 'piask4': 'piask2', 'bazalt': 'bazalt3', 'bazalt2': 'bazalt', 'bazalt3': 'bazalt'}


def rockmat(p, rr, basalt):
    """The layers run at one height and one tilt through every fin, so the ring reads as one carved rock."""
    z = p.z + 0.07 * p.x + 0.04 * p.y + rr.uniform(-1.0, 1.0)
    m = 'piask4'
    for z0, name in (BAS_L if basalt else SAND_L):
        if z >= z0:
            m = name
    return MIX[m] if rr.random() < 0.13 else m


def burrow(loop, m, lip, rr, depth, fill=0.68, drop=0.0):
    """A burrow cut into the patch bounded by `loop` (ccw from outside): the rock round it, a raised crusty lip, a dark
    throat. `drop` moves the hole down in the patch (a mouth one walks into)."""
    if len(loop) < 8:
        loop = [p for i, a in enumerate(loop) for p in (a, (a + loop[(i + 1) % len(loop)]) / 2)]
    n = len(loop)
    c = sum(loop, Vector()) / n
    nor = Vector()
    for i in range(n):
        nor += (loop[i] - c).cross(loop[(i + 1) % n] - c)
    nor.normalize()
    u = Vector((0, 0, 1)).cross(nor).normalized()
    v = nor.cross(u)
    lo = [((p - c).dot(u), (p - c).dot(v), (p - c).dot(nor)) for p in loop]
    hu = min(max(p[0] for p in lo), -min(p[0] for p in lo))
    hv = min(max(p[1] for p in lo), -min(p[1] for p in lo))
    ru, rv = min(hu * fill, 7.0), hv * fill
    hole, rim, mid, end = [], [], [], []
    a0 = math.atan2(lo[0][1] / hv, lo[0][0] / hu)
    inw = (-nor + Vector((0, 0, 0.05))).normalized()
    for i, (pu, pv, pw) in enumerate(lo):
        a = math.atan2(pv / hv, pu / hu)
        k = rr.uniform(0.92, 1.08)
        x, y = ru * k * math.cos(a), rv * k * math.sin(a) - drop
        f = min(1.0, math.hypot(x, y) / max(0.1, math.hypot(pu, pv)))
        base = c + u * x + v * y + nor * (pw * f)
        out_ = (u * math.cos(a) + v * math.sin(a))
        j = 0.10 * min(ru, rv) + 0.2
        hole.append(base + out_ * j * 1.2)
        rim.append(base + nor * j * rr.uniform(0.9, 1.6) + out_ * j * 0.35)
        mid.append(base - out_ * 0.1 * ru + inw * depth * 0.35)
        end.append(c + u * x * 0.62 + v * (y * 0.62 - drop * 0.3) + inw * depth)
    for i in range(n):
        j = (i + 1) % n
        quad(m, loop[i], loop[j], hole[j], hole[i], True)
        quad(lip, hole[i], hole[j], rim[j], rim[i])
        quad('nora', rim[i], rim[j], mid[j], mid[i])
        quad('czern', mid[i], mid[j], end[j], end[i])
    for i in range(1, n - 1):
        tri('czern', end[0], end[i], end[i + 1])
    cc = c - v * drop
    MOUTHS.append((cc, nor, min(ru, rv)))
    return cc, nor, ru, rv


def fin(cx, cy, L, T, h, seed, lean, rot=0.0, slant=0.0, basalt=False, n=12, step=5.0, holes=0.3, big=(), focus=(0, -10), top=0.42, zmin=5.0):
    """A wind-carved fin: a long lens in plan (L x T, long axis turned by rot), undercut at the foot, belly and ledges
    above, the crest slanting up to one end (slant -1..1), the whole blade leaning by `lean` (x, y studs at the top).
    big = [(angle of the patch's middle in degrees (world), first ring, rings, columns, drop)]."""
    rr = random.Random(seed)
    z0 = -2.0
    side = [rr.uniform(0.92, 1.1) * (1.06 if j % 2 else 0.95) for j in range(n)]
    dang = [rr.uniform(-0.12, 0.12) for _ in range(n)]
    cr, sr = math.cos(rot), math.sin(rot)
    zs = [z0, 1.5]
    z = 1.5
    while z < h - step * 1.5:
        z += rr.uniform(0.85, 1.2) * step
        zs.append(z)
    zs += [h - step * 0.45, h]
    rings = []
    ph = rr.uniform(0, 6.28)
    for i, z in enumerate(zs):
        t = max(0.0, z) / h
        s = 1 - (1 - top) * t ** 1.6
        s += 0.20 * max(0.0, 1 - z / 4.0)                         # sand-worn foot
        s -= 0.15 * math.exp(-((z - 7.5) / 3.6) ** 2)             # the wind's undercut
        s += 0.07 * math.sin(z * 0.42 + ph) + (0.085 if i % 2 else -0.05)
        if i == len(zs) - 1:
            s *= 0.55
        ring = []
        for j in range(n):
            a = 2 * math.pi * j / n + dang[j]
            k = side[j] * rr.uniform(0.95, 1.05)
            ca, sa = math.cos(a), math.sin(a)
            x = L / 2 * s ** 0.8 * k * ca
            y = T / 2 * s * k * math.copysign(abs(sa) ** 1.15, sa)
            hj = 1 + slant * 0.30 * ca - abs(slant) * 0.12
            zz = z if z <= 1.5 else 1.5 + (z - 1.5) * (1 + (hj - 1) * min(1.0, t * 1.2)) + rr.uniform(-0.5, 0.5)
            q = max(0.0, zz) / h
            ring.append(Vector((cx + x * cr - y * sr + lean[0] * q ** 1.5, cy + x * sr + y * cr + lean[1] * q ** 1.5, zz)))
        rings.append(ring)
    lip = 'warga2' if basalt else 'warga'
    used = set()
    for ang, i0, ni, nj, drop, depth in big:
        a = math.radians(ang) - rot
        a = math.atan2(math.sin(a) / T, math.cos(a) / L)
        jm = a / (2 * math.pi) * n - nj / 2
        j0 = round(jm)
        cells = [(i, (j0 + dj) % n) for i in range(i0, i0 + ni) for dj in range(nj)]
        used.update(cells)
        J = [(j0 + d) % n for d in range(nj + 1)]
        loop = [rings[i0][j] for j in J] + [rings[i][J[-1]] for i in range(i0 + 1, i0 + ni)] \
            + [rings[i0 + ni][j] for j in reversed(J)] + [rings[i][J[0]] for i in range(i0 + ni - 1, i0, -1)]
        cen = sum(loop, Vector()) / len(loop)
        r = burrow(loop, rockmat(cen, rr, basalt), lip, rr, depth, 0.7, drop)
        print('  BIG burrow', [round(q, 1) for q in r[0]], 'width', round(2 * r[2], 1), 'height', round(2 * r[3], 1), 'n', [round(q, 2) for q in r[1]])
    small = set()
    for i in range(len(rings) - 1):
        for j in range(n):
            if (i, j) in used:
                continue
            k = (j + 1) % n
            q = (rings[i][j], rings[i][k], rings[i + 1][k], rings[i + 1][j])
            cen = sum(q, Vector()) / 4
            nn = (q[2] - q[0]).cross(q[3] - q[1])
            m = rockmat(cen, rr, basalt)
            to = Vector((focus[0] - cen.x, focus[1] - cen.y, 0)).normalized()
            w = min((q[1] - q[0]).length, (q[2] - q[3]).length)
            hh = min((q[3] - q[0]).length, (q[2] - q[1]).length)
            if nn.length > 8 and w > 2.4 and hh > 2.6 and cen.z > zmin and i < len(rings) - 2 and nn.normalized().dot(to) > 0.2 \
                    and rr.random() < holes and (i - 1, j) not in small and (i, (j - 1) % n) not in small:
                burrow([Vector(p) for p in q], m, lip, rr, min(3.0, 0.7 * min(w, hh)) * (1 if cen.z < 0.55 * h else 0.45 if cen.z < 0.7 * h else 0.22), 0.32 + 0.5 * rr.random() ** 0.8)
                small.add((i, j))
                continue
            quad(m, *q, True)
    r = rings[-1]
    c = sum(r, Vector()) / n + Vector((0, 0, 0.8))
    for j in range(n):
        tri('bazalt2' if basalt else 'piask3', r[j], r[(j + 1) % n], c, True)
    return rings


def bridge(pts, radii, seed, n=8):
    """A natural stone arch between two fins: rings swept along pts."""
    rr = random.Random(seed)
    P = [Vector(p) for p in pts]
    side = [(1.1 if j % 2 else 0.92) * rr.uniform(0.92, 1.08) for j in range(n)]
    rings = []
    for i, p in enumerate(P):
        d = (P[min(i + 1, len(P) - 1)] - P[max(i - 1, 0)]).normalized()
        u = Vector((0, 0, 1)).cross(d).normalized()
        v = d.cross(u)
        rd, rh = radii[i]
        rings.append([p + u * (rd * side[j] * rr.uniform(0.92, 1.08) * math.cos(2 * math.pi * j / n))
                      + v * (rh * side[j] * rr.uniform(0.92, 1.08) * math.sin(2 * math.pi * j / n)) for j in range(n)])
    for i in range(len(rings) - 1):
        for j in range(n):
            k = (j + 1) % n
            q = (rings[i][j], rings[i][k], rings[i + 1][k], rings[i + 1][j])
            quad(rockmat(sum(q, Vector()) / 4, rr, False), *q, True)


def fins():
    global G
    G = 'pletwa_glowna'     # east: the tallest fin with the great burrow
    fin(47, 14, 46, 23, 58, 11, (-15, -8), math.radians(116), 0.5, False, 15, 5.6, 0.5, [(205, 0, 3, 3, 1.3, 11.0)], focus=(0, -14))
    G = 'pletwa_zach'       # west: sandstone, over the husk's flank
    fin(-55, 12, 40, 17, 56, 23, (13, -5), math.radians(82), -0.5, False, 14, 5.2, 0.5, [(-20, 1, 2, 2, 0, 7.0)])
    G = 'pletwa_pln'        # the north pair with the stone arch between them
    fin(-46, 49, 27, 15, 49, 31, (6, -9), math.radians(38), -0.5, True, 12, 5.2, 0.45, [(-55, 2, 2, 2, 0, 6.0)])
    fin(29, 53, 32, 15, 47, 47, (-1, -11), math.radians(-24), 0.55, False, 13, 5.2, 0.5, [(-110, 1, 2, 2, 0, 6.0)])
    G = 'pletwa_brama'      # the two that lean together over the way in
    fin(-34, -45, 27, 13, 48, 53, (11, 3), math.radians(66), 0.35, False, 13, 5.0, 0.5, [(5, 1, 1, 2, 0, 4.5)], focus=(0, -30))
    fin(36, -46, 25, 13, 41, 61, (-10, 3), math.radians(116), 0.4, True, 13, 4.8, 0.45, [(175, 1, 1, 2, 0, 4.5)], focus=(0, -30))
    G = 'pletwa_boki'       # shorter ones between
    fin(-56, -24, 23, 12, 37, 71, (9, 4), math.radians(110), -0.4, True, 12, 4.8, 0.45, [(20, 0, 2, 2, 0.5, 5.0)])
    fin(58, -23, 25, 12, 43, 83, (-10, 3), math.radians(70), 0.4, False, 12, 4.8, 0.5, [(165, 0, 2, 2, 0.5, 5.0)])
    fin(-14, 64, 22, 10, 21, 97, (0, -3), math.radians(6), 0.5, True, 10, 4.6, 0.3)
    G = 'odlamki'           # low stumps and fallen blocks at the feet
    fin(-47, -37, 12, 7, 17, 101, (3, 2), math.radians(60), 0.6, False, 9, 4.2, 0.4)
    fin(52, -41, 13, 7, 20, 103, (-3, 2), math.radians(120), 0.6, True, 9, 4.2, 0.4)
    fin(58, 41, 16, 9, 27, 107, (-5, -3), math.radians(130), 0.5, True, 9, 4.6, 0.3)
    fin(-61, 38, 15, 9, 25, 109, (5, -3), math.radians(60), 0.5, False, 9, 4.6, 0.3)
    bridge([(-53, 22, 27), (-52, 28, 32), (-49.5, 34, 33.5), (-46, 41, 30), (-44, 46, 25)], [(4.5, 4.5), (3.2, 3.0), (2.7, 2.5), (3.2, 3.2), (4.5, 4.8)], 5)
    for k, (x, y, s) in enumerate(((-41, -3, 3.2), (-37, 2, 1.7), (40, -14, 2.8), (36, -18, 1.5), (33, 33, 3.4), (28, 36, 1.8), (-30, -30, 2.0), (20, -36, 1.7),
                                   (-46, 34, 3.0), (48, -44, 2.2), (-17, -60, 1.6), (18, -62, 1.9), (39, 38, 1.6))):
        rock(('piask', 'bazalt', 'piask2', 'bazalt2')[k % 4], (x, y, s * 0.35), (s * 1.3, s, s * 0.9), 200 + k, 11, 0.5)


# ---------------------------------------------------------------- sand: the floor, drifts, funnels, trails
def disc(m, c, rx, ry, z, seed, n=22, jit=0.06):
    rr = random.Random(seed)
    poly(m, [(c[0] + rx * (1 + rr.uniform(-jit, jit)) * math.cos(2 * math.pi * i / n),
              c[1] + ry * (1 + rr.uniform(-jit, jit)) * math.sin(2 * math.pi * i / n), z) for i in range(n)])


def ribbon(m, path, w, z, seed, wob=0.15):
    rr = random.Random(seed)
    P = [Vector((x, y, z)) for x, y in path]
    prev = None
    for i, p in enumerate(P):
        d = (P[min(i + 1, len(P) - 1)] - P[max(i - 1, 0)]).normalized()
        nr = Vector((d.y, -d.x, 0))
        ww = w * (1 if 0 < i < len(P) - 1 else 0.35) * rr.uniform(1 - wob, 1 + wob) / 2
        cur = (p - nr * ww, p + nr * ww)
        if prev:
            quad_to(m, prev[0], prev[1], cur[1], cur[0], (0, 0, 1))
        prev = cur


def curve(a, b, bend, n=9):
    a, b = Vector(a), Vector(b)
    d = b - a
    nr = Vector((-d.y, d.x))
    return [tuple(a + d * (i / n) + nr * bend * math.sin(math.pi * i / n) * (1 + 0.25 * math.sin(i * 2.1))) for i in range(n + 1)]


TRAILS = [((3, -20), (28, 5), 0.14), ((-6, -16), (-37, 9), -0.16), ((8, -26), (45, -20), 0.12), ((-8, -26), (-43, -19), 0.10), ((6, 2), (17, 38), -0.12)]


def sand():
    global G
    G = 'piasek'
    disc('piasek', (0, -14), 40, 44, 0.04, 1, 28)
    disc('piasek3', (0, -18), 19, 17.5, 0.08, 2, 22)
    rr = random.Random(3)
    for k in range(16):         # wind ripples on the calm sand
        a, d = rr.uniform(0, 6.28), rr.uniform(8, 32)
        x, y = d * math.cos(a), -10 + d * math.sin(a)
        L = rr.uniform(3.5, 7)
        ribbon('piasek2', [(x - L, y - 0.5), (x - L / 3, y + 0.35), (x + L / 3, y - 0.1), (x + L, y + 0.6)], 0.55, 0.11, k)
    G = 'slady'                 # drag trails: a smooth groove, claw pricks on both sides, up to the burrows
    for k, (a, b, bend) in enumerate(TRAILS):
        P = curve(a, b, bend, 10)
        ribbon('slad', P, 1.5, 0.13, 40 + k, 0.3)
        for i in range(1, len(P) - 1):
            p, q = Vector(P[i]), Vector(P[i + 1])
            d = (q - p).normalized()
            for s in (-1, 1):
                for e in (0.0, 0.5):
                    c = p + (q - p) * e + Vector((d.y, -d.x)) * s * (2.0 + 0.4 * ((i + int(2 * e)) % 2))
                    f = Matrix.Rotation(s * 0.5, 2) @ d
                    r = Vector((f.y, -f.x))
                    tri('slad', (*(c - f * 0.55 + r * 0.2), 0.13), (*(c + f * 0.6), 0.13), (*(c - f * 0.55 - r * 0.2), 0.13))
    face_up('slad')
    G = 'zaspy'
    drifts = [(-44, 20, 15, 5, 4.6, 1.45), (-29, 45, 13, 5, 4.0, 0.35), (19, 46, 14, 5, 4.2, -0.35), (-46, -20, 9, 4, 3.0, 1.7), (49, -22, 10, 4, 3.0, 1.3),
              (-37, -52, 10, 5, 3.0, 1.2), (38, -53, 10, 5, 3.2, 1.9), (59, 6, 17, 6, 5.0, 2.0), (-64, 6, 17, 5, 5.0, 1.45), (-1, 55, 14, 5, 3.6, 0.1),
              (45, 34, 12, 6, 4.2, 2.2), (-52, 34, 10, 5, 4.0, 0.9), (-35, 60, 15, 5, 5.0, 0.5), (26, 61, 15, 4.5, 5.0, -0.4)]
    for k, (x, y, L, W, h, rz) in enumerate(drifts):
        ash_drift((x, y, 0), L, W, h, rz, 60 + k, ('piasek', 'popiol', 'piasek2')[k % 3])


def face_up(m):
    b = BM[G][m]
    for f in list(b.faces):
        f.normal_update()
        if f.normal.z < 0:
            f.normal_flip()


FUNNELS = [(30, -21, 4.4), (-27, -11, 4.0), (30, -6, 3.4), (-22, -38, 3.2), (18, 21, 4.2), (-34, 28, 3.4)]


def funnels():
    """Ant-lion like pits: a thrown-up ring and a dark throat, modelled above the ground so that no terrain hole is needed."""
    global G
    G = 'leje'
    for k, (x, y, r) in enumerate(FUNNELS):
        rr = random.Random(300 + k)
        n = 14
        prof = [(1.5, -0.05, 'piasek2'), (1.12, 0.75, 'piasek'), (0.98, 0.95, 'piasek3'), (0.62, 0.5, 'piasek2'), (0.3, 0.16, 'slad'), (0.0, 0.1, 'czern')]
        jj = [rr.uniform(0.92, 1.08) for _ in range(n)]
        rings = [[Vector((x + r * f * jj[i] * math.cos(2 * math.pi * i / n), y + r * f * jj[i] * math.sin(2 * math.pi * i / n),
                          z * r / 3.6 * (jj[i] if z > 0.3 else 1))) for i in range(n)] for f, z, _ in prof]
        for a in range(len(prof) - 1):
            for i in range(n):
                j = (i + 1) % n
                if a == len(prof) - 2:
                    tri('czern', rings[a][i], rings[a][j], rings[a + 1][0])
                else:
                    quad(prof[a + 1][2], rings[a][i], rings[a][j], rings[a + 1][j], rings[a + 1][i])


# ---------------------------------------------------------------- the landmark: the shed shell
HUSK = (-9.0, 36.0, -0.6)
HUSK_RZ = 0.27
HUSK_S = 0.92


def plate(y0, w0, h0, y1, w1, h1, zb, m, th=0.45, n=8, a0=0.0, a1=math.pi, jag=0.0, seed=0):
    """An arched shell plate from y0 (front) to y1 (back): outside, dark inside, both rims. a0..a1: part of the arch."""
    rr = random.Random(seed)
    A = [a0 + (a1 - a0) * i / n for i in range(n + 1)]
    J = [rr.uniform(-jag, jag) for _ in A]

    def pt(y, w, h, a):
        k = 1.05 if abs(a - math.pi / 2) < 0.01 else 1.0      # a low keel
        return Vector((w * math.cos(a), y, zb + h * k * math.sin(a)))
    F = [pt(y0 + J[i], w0, h0, a) for i, a in enumerate(A)]
    B = [pt(y1 + J[i] * 0.5, w1, h1, a) for i, a in enumerate(A)]
    Fi = [pt(y0 + J[i], w0 - th, h0 - th, a) for i, a in enumerate(A)]
    Bi = [pt(y1 + J[i] * 0.5, w1 - th, h1 - th, a) for i, a in enumerate(A)]
    for i in range(n):
        am = (A[i] + A[i + 1]) / 2
        o_ = Vector((math.cos(am), 0, math.sin(am)))
        quad_to(m, F[i], F[i + 1], B[i + 1], B[i], o_)
        quad_to('wnetrze', Fi[i], Fi[i + 1], Bi[i + 1], Bi[i], -o_)
        quad_to('pancerz3', F[i], F[i + 1], Fi[i + 1], Fi[i], (0, -1, 0))
        quad_to('pancerz3', B[i], B[i + 1], Bi[i + 1], Bi[i], (0, 1, 0))
    for i, s in ((0, -1), (n, 1)):
        quad_to('pancerz3', F[i], B[i], Bi[i], Fi[i], (0, 0, -1) if a0 == 0 and i == 0 or i == n and a1 >= math.pi else (s * 1.0, 0, 0))


def tail_seg(a, b, r, m, k):
    a, b = Vector(a), Vector(b)
    d = b - a
    M = Matrix.Translation(a) @ d.to_track_quat('Z', 'X').to_matrix().to_4x4()
    L = d.length
    pts = [(r * f * (1.0 if i % 2 else 1.1) * math.cos(math.pi / 4 * i), r * f * (1.0 if i % 2 else 1.1) * math.sin(math.pi / 4 * i), L * t)
           for t, f in ((0.0, 0.84), (0.2, 1.0), (0.82, 1.14), (1.0, 0.9)) for i in range(8)]
    hull(m, pts, M)
    limb('staw', a - d * 0.1, a + d * 0.14, r * 0.62, r * 0.62, 7)
    dn = d.normalized()
    up = Vector((1, 0, 0)).cross(dn).normalized()        # outside of the curl
    for s in (-1, 1):                                       # two rows of blunt keel spines on the back
        p = a + d * 0.8 + up * r * 1.0 + Vector((s * r * 0.45, 0, 0))
        limb('pancerz3', p, p + up * r * 0.42 + dn * r * 0.35, r * 0.2, 0.0, 4)


def finger(P, r0, r1, m, teeth):
    n = len(P) - 1
    for i in range(n):
        a, b = Vector(P[i]), Vector(P[i + 1])
        ra, rb = r0 + (r1 - r0) * i / n, r0 + (r1 - r0) * (i + 1) / n
        limb(m if i < n - 1 else 'zadlo', a, b + (b - a) * (0.06 if i < n - 1 else 0), ra, rb if i < n - 1 else 0.12, 6)
        if teeth and i < n - 1:
            for t in (0.3, 0.75):
                p = a.lerp(b, t)
                limb('pancerz3', p, p + teeth * (ra * 1.45), ra * 0.32, 0.0, 4)


def leg(hip, knee, shin, tip, broken=False):
    limb('pancerz2', hip, knee, 1.15, 1.35, 6)
    blob('staw', knee, (1.25, 1.25, 1.25), 7, 9)
    if broken:
        k, s = Vector(knee), Vector(shin)
        limb('pancerz', k, k.lerp(s, 0.45), 1.15, 0.95, 6)
        limb('wnetrze', k.lerp(s, 0.4), k.lerp(s, 0.462), 0.7, 0.7, 5)
        return
    limb('pancerz', knee, shin, 1.15, 0.75, 6)
    limb('pancerz3', shin, tip, 0.75, 0.15, 5)


def husk():
    global G
    with place(HUSK, rz=HUSK_RZ, ry=0.07), scaled(HUSK_S):
        G = 'wylinka_tulow'
        zb = 4.6
        # head shield, split along the back where the animal climbed out
        plate(-20.5, 6.2, 5.6, -13.5, 9.4, 8.0, zb, 'pancerz', a0=0.0, a1=math.pi * 0.47, n=5, jag=0.5, seed=1)
        plate(-20.5, 6.2, 5.6, -13.5, 9.4, 8.0, zb, 'pancerz', a0=math.pi * 0.55, a1=math.pi, n=5, jag=0.5, seed=2)
        plate(-13.7, 9.6, 8.3, -7.0, 10.4, 9.6, zb, 'pancerz2', a0=0.0, a1=math.pi * 0.46, n=5, jag=0.6, seed=3)
        plate(-13.7, 9.6, 8.3, -7.0, 10.4, 9.6, zb, 'pancerz2', a0=math.pi * 0.57, a1=math.pi, n=5, jag=0.6, seed=4)
        for s in (-1, 1):
            blob('staw', (s * 2.7, -18.6, zb + 6.1), (1.0, 1.1, 0.8), 3, 9)          # empty eye bumps
            blob('oczodol', (s * 2.75, -19.2, zb + 6.3), (0.62, 0.7, 0.6), 4, 8)
            for e in (0, 1, 2):
                blob('oczodol', (s * (5.0 + e * 0.45), -19.4 + e * 1.3, zb + 3.6 + e * 0.2), (0.4, 0.4, 0.4), 5, 7)
            limb('pancerz2', (s * 2.0, -19.5, zb + 2.4), (s * 1.9, -24.0, zb + 0.6), 1.5, 1.2, 6)      # chelicerae
            limb('zadlo', (s * 1.9, -23.6, zb + 0.8), (s * 1.0, -25.8, zb - 1.6), 0.9, 0.0, 5)
        # back plates, each overlapping the next, narrow dark gaps between them
        W = [(10.6, 9.8), (11.4, 10.6), (11.9, 11.0), (11.9, 11.0), (11.3, 10.4), (10.2, 9.4), (8.6, 8.0)]
        for i, (w, h) in enumerate(W):
            y = -6.9 + i * 3.55
            w1, h1 = W[min(i + 1, 6)]
            plate(y, w - 0.35, h - 0.5, y + 3.75, (w + w1) / 2 + 0.65, (h + h1) / 2 + 0.45, zb, ('pancerz', 'pancerz2')[i % 2], n=8, jag=0.12, seed=10 + i)
        for y, a, q in ((-3.6, 1.05, 1.25), (6.6, 2.15, 1.5), (11.0, 1.2, 1.0)):     # punched holes: nothing inside
            c = Vector((11.55 * math.cos(a), y, zb + 10.75 * math.sin(a)))
            u, v = Vector((-math.sin(a), 0, math.cos(a))), Vector((0, 1, 0))
            hull('oczodol', [c + (u * math.cos(k * 0.9) * (1.25 if k % 2 else 0.8) + v * math.sin(k * 0.9) * (1.2 if k % 3 else 0.8)) * q + Vector((math.cos(a), 0, math.sin(a))) * e
                             for k in range(7) for e in (-0.5, 0.12)])
        # pale ribs of the belly inside, seen from the side and through the split
        for i in range(6):
            y = -5 + i * 3.55
            for s in (-1, 1):
                limb('pancerz3', (s * (W[i][0] - 0.6), y, zb + 0.6), (s * 3.2, y, 0.3), 0.5, 0.35, 5)
        G = 'wylinka_nogi'
        for i, (yh, yk, yt) in enumerate(((-13, -18, -21), (-7.5, -8, -7), (-1.5, 3, 7), (4.5, 13, 20))):
            for s in (-1, 1):
                kz = (12.5, 14.5, 14.5, 12.5)[i]
                out = (15.5, 18.5, 18.5, 16.0)[i]
                leg((s * 9.4, yh, zb + 1.6), (s * out, yk, kz), (s * (out + 6.0), (yk + yt) / 2 + 0.5, 6.0), (s * (out + 8.5), yt, -1.0),
                    broken=(i, s) in ((1, -1), (3, 1)))
        G = 'wylinka_ogon'
        P = [(0, 17.5, 7.5), (0.4, 26.0, 13.0), (1.0, 31.0, 23.0), (1.4, 31.0, 35.0), (1.2, 25.5, 45.5), (0.6, 15.5, 51.5), (0, 4.0, 52.0)]
        for i in range(6):
            tail_seg(P[i], P[i + 1], (5.2, 4.9, 4.6, 4.3, 4.0, 3.7)[i], ('pancerz', 'pancerz2')[i % 2], i)
        hull('pancerz', [(x * 4.1, 1.0 + y * 5.2, 49.5 + z * 4.2) for x, y, z in          # the bulb
                         [(math.cos(a) * math.cos(b), math.sin(b), math.sin(a) * math.cos(b)) for a in [k * math.pi / 4 for k in range(8)] for b in (-1.0, -0.35, 0.35, 1.0)]])
        finger([(0, -3.0, 48.6), (0, -8.0, 45.5), (0, -10.8, 40.0), (0, -10.2, 33.5)], 1.9, 0.7, 'pancerz3', None)
        G = 'wylinka_kleszcze'
        for s in (-1, 1):
            limb('pancerz2', (s * 7.0, -16.5, 6.0), (s * 14.0, -20.0, 11.0), 1.7, 2.1, 7)
            blob('staw', (s * 14.2, -20.2, 11.1), (2.1, 2.1, 2.1), 9, 10)
            limb('pancerz', (s * 14.2, -20.2, 11.1), (s * 15.2, -31.0, 7.0), 2.0, 2.6, 7)
            blob('staw', (s * 15.1, -31.6, 6.6), (2.2, 1.8, 2.4), 9, 10)
            # the palm stands on its wrist in the sand, broad and keeled, the two fingers close over the way
            hull('pancerz', [(s * (13.6 + 4.9 * f * math.cos(a) - 0.07 * z), -38.0 + 5.6 * f * math.sin(a), z)
                             for z, f in ((-1.5, 0.36), (2.0, 0.5), (6.5, 0.84), (11.0, 1.06), (15.0, 0.96), (18.0, 0.62)) for a in [k * math.pi / 4 + 0.2 for k in range(8)]])
            hull('staw', [(s * (13.9 + 2.9 * math.cos(a)), -38.0 + 3.3 * math.sin(a), z) for z in (-1.0, 1.6) for a in [k * math.pi / 4 for k in range(8)]])
            for e in range(5):                               # knobs up the outer keel, and one ridge over the front
                blob('pancerz3', (s * (17.0 + (0.4, 1.0, 1.35, 1.2, 0.3)[e]), -38.2, 4.6 + e * 2.7), (0.8, 0.9, 0.8), e, 8)
            limb('pancerz3', (s * 14.6, -41.6, 4.4), (s * 13.6, -43.7, 11.0), 0.45, 0.6, 5)
            limb('pancerz3', (s * 13.6, -43.7, 11.0), (s * 13.2, -42.0, 16.6), 0.6, 0.35, 5)
            t_in = Vector((-s * 0.45, 0, -0.75)).normalized()
            finger([(s * 14.4, -38.5, 13.5), (s * 13.6, -39.0, 20.0), (s * 10.8, -39.4, 25.0), (s * 6.4, -39.6, 27.8), (s * 1.4, -39.8, 28.2)], 3.5, 1.2, 'pancerz2', t_in)
            t_up = Vector((s * 0.35, 0, 0.8)).normalized()
            finger([(s * 10.8, -36.6, 13.0), (s * 9.0, -36.8, 17.6), (s * 5.8, -37.2, 20.6), (s * 1.6, -37.6, 21.8)], 2.6, 1.0, 'pancerz', t_up)
    # ash blown over one flank
    G = 'zaspy'
    ash_drift((HUSK[0] - 13, HUSK[1] + 4, 0), 14, 6, 5.0, HUSK_RZ + 1.75, 91, 'popiol')
    ash_drift((HUSK[0] - 5, HUSK[1] + 20, 0), 10, 6, 4.4, 0.5, 92, 'popiol3')


# ---------------------------------------------------------------- egg sacs
def eggs(c, n, s, seed, spread=1.0, light=0):
    rr = random.Random(seed)
    done = []
    for k in range(n):
        for _ in range(30):
            r = s * rr.uniform(0.7, 1.25) * (1.0 if k else 1.45)
            a, d = rr.uniform(0, 6.28), (0 if k == 0 else rr.uniform(0.8, 1.0 + 0.35 * n ** 0.6) * s * 1.7 * spread)
            x, y = c[0] + d * math.cos(a), c[1] + d * math.sin(a)
            if all(math.hypot(x - q[0], y - q[1]) > 0.78 * (r + q[2]) for q in done):
                break
        else:
            continue
        done.append((x, y, r))
        z = c[2] + r * 0.8
        rot = (rr.uniform(-0.25, 0.25), rr.uniform(-0.25, 0.25), 0)
        blob(('jajo', 'jajo2')[k % 2], (x, y, z), (r, r, r * 1.3), seed + k, 18, rot)
        blob('jajo_rdzen', (x, y, z - 0.1 * r), (r * 0.56, r * 0.56, r * 0.78), seed + k, 8, rot)
        if k % 2 == 0:                                      # threads down to the sand
            for q in range(2):
                b = rr.uniform(0, 6.28)
                beam('nici', (x + r * 0.7 * math.cos(b), y + r * 0.7 * math.sin(b), z + r * 0.4), (x + r * 1.7 * math.cos(b), y + r * 1.7 * math.sin(b), c[2]), 0.1)
    if light:
        LIGHTS.append(((c[0] * 0.93, c[1] * 0.93, c[2] + s * 5.5), light * 0.62, (1.0, 0.58, 0.24)))


def nests():
    global G
    G = 'jaja'
    eggs((27, 20, 0), 9, 1.5, 401, 1.0, 900)         # beside the great burrow
    eggs((36, -5, 0), 7, 1.35, 402, 1.0, 600)
    eggs((-41, -9, 0), 8, 1.4, 403, 1.0, 700)
    eggs((-22, -30, 0), 6, 1.15, 404, 1.0, 420)
    G = 'jaja2'
    eggs((10, 41, 0), 8, 1.4, 405, 1.0, 700)
    eggs((44, -31, 0), 6, 1.2, 406, 1.0, 420)
    eggs((-41, 38, 0), 6, 1.4, 407, 1.0, 500)
    # a clutch inside the empty shell, glowing through the split and the gaps between the plates
    M = mtx(HUSK, (0, 0, HUSK_RZ))
    p = M @ Vector((0, -5, 0.8))
    eggs((p.x, p.y, 0), 7, 1.35, 408, 1.0, 1300)


# ---------------------------------------------------------------- caravan wreck, marker, bones
def wreck():
    global G
    G = 'karawana'
    with place((25, -35, -1.7), rz=2.35, ry=0.24, rx=-0.2):
        for i in range(6):                                   # bed of planks, two missing
            if i != 3:
                box('deski' if i % 2 else 'drewno', (0.15 * (i % 3), -2.4 + i * 0.96, 2.0), (12.5 - (i % 3) * 0.7, 0.84, 0.3), (0, 0, 0.01 * (i - 2)))
        for sy in (-1, 1):
            box('belki', (0, sy * 2.95, 2.1), (13.0, 0.4, 0.6))
            box('deski', (-1.2 if sy > 0 else 0.6, sy * 3.05, 3.1), (10.0 if sy > 0 else 11.5, 0.25, 1.2))
            box('drewno', (-2.6 if sy > 0 else 0.3, sy * 3.1, 4.3), (6.4 if sy > 0 else 10.6, 0.25, 1.0))
        box('drewno', (-6.4, 0, 3.4), (0.3, 5.9, 2.7))
        for x, h, cut in ((-5.2, 5.2, 9), (-1.8, 5.6, 9), (1.8, 5.4, 7), (5.0, 4.8, 2)):     # bows
            Q = [(x, 3.1 * math.cos(math.pi * k / 8), 3.6 + h * math.sin(math.pi * k / 8) ** 0.8) for k in range(9)]
            for k in range(min(8, cut)):
                beam('belki', Q[k], Q[k + 1], 0.32)
        # torn canvas over the first two bows and one side
        for k in range(1, 7):
            a0, a1 = math.pi * k / 8, math.pi * (k + 1) / 8

            def cv(x, h, a, drop=0.0):
                return Vector((x, 3.3 * math.cos(a), 3.75 + h * math.sin(a) ** 0.8 - drop))
            x1 = (1.8, 2.6, 0.4, -0.6, 1.9, 1.2)[k - 1]
            for x0, x2, m in ((-5.9, -2.6 - 0.9 * (k % 3), 'plotno2'), (-2.6, x1, 'plotno')):
                if (k, m) in ((4, 'plotno2'), (3, 'plotno'), (6, 'plotno')):      # torn away
                    continue
                q = [cv(x0, 5.4, a0), cv(x2, 5.5, a0, 0.2), cv(x2, 5.5, a1, 0.3), cv(x0, 5.4, a1)]
                for off in (0.0, -0.12):
                    qq = [p + Vector((0, 0, off)) for p in q]
                    quad_to(m, *qq, (0, math.cos(a0 + 0.2) * (1 if off == 0 else -1), 1 if off == 0 else -1))
        wheel((-4.2, -3.8, 1.9), 2.6, (math.pi / 2, 0, 0), spokes=7)
        wheel((4.4, 3.9, 1.5), 2.6, (math.pi / 2, 0.2, 0), spokes=7, broken=3)
        beam('belki', (6.2, 0.6, 1.9), (13.0, 2.4, 0.6), 0.5)
    wheel((14.5, -47.5, 0.9), 2.6, (0.34, 0.1, 0.4), spokes=7, broken=2)
    ash_drift((28.5, -38, 0), 9.5, 4.4, 4.2, 2.45, 95, 'piasek')
    ash_drift((21.5, -30.6, 0), 6.5, 2.8, 2.0, 2.7, 96, 'piasek2')
    for k, (x, y, s, rot, br) in enumerate(((20.5, -40.5, 1.0, (0, 0, 0.3), False), (18.6, -42.4, 0.85, (1.45, 0.2, 0.5), False), (22.0, -44.0, 1.0, (0.2, 0.1, 0), True),
                                            (17.4, -38.6, 0.8, (0.3, 0, 1.0), True), (23.2, -37.6, 0.75, (1.5, 0, 2.0), False))):
        jar((x, y, 0.8 if rot[0] > 1 else -0.1), s, rot, broken=br, seed=k)
    for k in range(9):
        shard((17 + (k * 1.7) % 7, -45 + (k * 2.3) % 8, 0.05), 0.42, 500 + k)
    for x, y, z, s, rot in ((21.5, -47.5, 0.8, 2.2, (0.2, 0.15, 0.4)), (35.0, -35.0, 0.6, 2.4, (0.35, -0.2, 1.0))):
        M = mtx((x, y, z), rot)
        h = s / 2
        hull('deski', [(a * h, b * h, c * h) for a in (-1, 1) for b in (-1, 1) for c in (-1, 1)], M)
        for a in (-1, 1):
            for b in (-1, 1):
                hull('belki', [(a * (h + 0.06) + da, b * (h + 0.06) + db, c * (h + 0.05)) for da in (0, -a * 0.34) for db in (0, -b * 0.34) for c in (-1, 1)], M)
    # the last lantern of the caravan, set on a flat stone, still burning
    x, y = 16.2, -50.6
    rock('glaz2', (x, y, 0.35), (1.5, 1.3, 0.7), 77, 10)
    cyl('metal', (x, y, 0.95), 0.62, 0.2, 6)
    box('ogien', (x, y, 1.75), (0.72, 0.72, 1.1))
    for dx in (-1, 1):
        for dy in (-1, 1):
            box('metal', (x + dx * 0.42, y + dy * 0.42, 1.75), (0.12, 0.12, 1.25))
    cyl('metal', (x, y, 2.35), 0.72, 0.55, 6, 0.12)
    LIGHTS.append(((x - 0.6, y - 1.4, 2.6), 900, (1.0, 0.66, 0.34)))


def marker_stone():
    """The travellers' warning: a leaning slab with invented signs (a curled tail, three claw strokes, burrow rings)."""
    global G
    G = 'znak'
    with place((-14.5, -60, -1.0), rz=0.28, ry=0.17, rx=-0.10):
        hull('glaz', [(sx * w, sy * t, z) for z, w, t in ((0, 3.1, 1.2), (7.5, 2.75, 1.0), (11.3, 2.1, 0.85)) for sx in (-1, 1) for sy in (-1, 1)] + [(-0.8, 0.2, 13.2), (1.2, -0.2, 12.4)])
        hull('glaz2', [(sx * w, sy * t, z) for z, w, t in ((0, 3.8, 1.9), (1.9, 3.4, 1.5)) for sx in (-1, 1) for sy in (-1, 1)])

        def fy(z):
            return -(1.2 - 0.2 * z / 7.5 if z < 7.5 else 1.0 - 0.15 * (z - 7.5) / 3.8) - 0.03
        Q = [(1.35 * (1 - k / 13) * math.cos(0.9 + k * 0.62), 8.9 + 1.35 * (1 - k / 13) * math.sin(0.9 + k * 0.62)) for k in range(11)]
        for (x0, z0), (x1, z1) in zip(Q, Q[1:]):
            beam('turkus', (x0, fy(z0), z0), (x1, fy(z1), z1), 0.26)
        for k in (-1, 0, 1):
            beam('glif', (k * 1.0 - 0.35, fy(6.6), 6.7), (k * 1.0 + 0.25, fy(5.2), 5.3), 0.24)
        for k in (-1, 0, 1):
            cyl('glif', (k * 1.25, fy(3.9) + 0.12, 3.9 + 0.25 * abs(k)), 0.46, 0.22, 8, None, (math.pi / 2, 0, 0))
    ash_drift((-16, -58.6, 0), 5, 2.2, 1.7, 0.4, 97, 'piasek')
    for k, (x, y, s) in enumerate(((-11, -62.4, 0.9), (-18.6, -62, 1.2), (-10.4, -57, 0.6))):
        rock('glaz2', (x, y, 0.2), (s, s, s * 0.7), 520 + k, 9)


def bones():
    global G
    G = 'kosci'
    # a pack beast's old ribcage, clean and half in the sand
    with place((-28, -23, 0), rz=0.7):
        for i in range(8):
            x = -4.9 + i * 1.4
            r = 2.9 - 0.18 * abs(i - 3) ** 1.3
            box('kosc2', (x, 0, r * 1.5 - 0.25), (0.8, 0.6, 0.55), (0, 0.1 * (i % 3 - 1), 0))
            for s in (-1, 1):
                if (i, s) in ((5, 1), (6, 1), (1, -1)):
                    continue
                q = [(x, s * r * a, r * b) for a, b in ((0.1, 1.45), (0.75, 1.15), (1.0, 0.5), (0.82, -0.15))]
                for k in range(3):
                    limb('kosc', q[k], q[k + 1], 0.24 - 0.03 * k, 0.21 - 0.05 * k, 5)
    skull((-34.5, -28.5, 0.05), 1.5, 2.2, True, 1, 0.12)
    skull((22, 8, 0), 1.1, -0.6, True, 2, 0.1)
    skull((13.5, -54, 0), 0.9, -1.0, False, 3, 0.0)
    rr = random.Random(77)
    for k, (x, y) in enumerate(((33, -1), (24.5, 14.5), (31, 24), (-37, -4), (-33, 14), (16, 32), (21, -20), (-20, -40), (40, -26), (-47, 26))):
        a = rr.uniform(0, 6.28)
        L = rr.uniform(1.4, 2.6)
        d = Vector((math.cos(a) * L, math.sin(a) * L, 0))
        p = Vector((x, y, 0.28))
        limb('kosc', p - d, p + d, 0.2, 0.2, 5)
        for e in (-1, 1):
            blob('kosc2', p + d * e, (0.36, 0.36, 0.32), k, 7)
    G = 'krzaki'
    for k, (x, y, s) in enumerate(((-20, -51, 1.2), (39, -46, 1.3), (-49, 1, 1.4), (35, 29, 1.2), (12, 55, 1.4), (-48, -36, 1.1), (52, -33, 1.2), (-28, 41, 1.2))):
        thorn_bush((x, y, 0), s, 600 + k)


def small_husk(x, y, rz, s):
    """A shed shell of a common scorpion, dry and flat."""
    with place((x, y, 0.1), rz=rz), scaled(s):
        for i, (w, h) in enumerate(((1.0, 0.7), (1.3, 0.95), (1.35, 1.0), (1.2, 0.9), (0.9, 0.7))):
            hull(('pancerz', 'pancerz2')[i % 2], [(w * a, -2.0 + i * 0.85 + b * 0.5, z) for a, z in ((-1, 0.1), (-0.7, h * 0.8), (0, h), (0.7, h * 0.8), (1, 0.1)) for b in (-1, 1)])
        P = [(0, 2.0, 0.5), (0.2, 3.1, 1.2), (0.3, 3.7, 2.3), (0.2, 3.3, 3.4), (0, 2.3, 3.9)]
        for k in range(4):
            limb('pancerz2', P[k], P[k + 1], 0.42, 0.36, 5)
        limb('zadlo', P[4], (0, 1.4, 3.2), 0.4, 0.0, 5)
        for q in (-1, 1):
            limb('pancerz2', (q * 0.7, -2.2, 0.5), (q * 2.0, -3.4, 0.6), 0.25, 0.3, 5)
            hull('pancerz', [(q * (2.0 + a), -4.2 + b, z) for a, b in ((-0.5, 0.8), (0.5, 0.8), (0.45, -0.3), (-0.45, -0.3), (-0.5 * 1, -1.3), (0.1, -1.4)) for z in (0.2, 0.8)])
            for i in range(3):
                beam('pancerz3', (q * 1.1, -1.2 + i * 1.0, 0.5), (q * 2.6, -1.6 + i * 1.4, 0.9), 0.16)
                beam('pancerz3', (q * 2.6, -1.6 + i * 1.4, 0.9), (q * 3.3, -1.7 + i * 1.6, 0.0), 0.12)


def litter():
    global G
    G = 'wylinki_male'
    for x, y, rz, s in ((31.5, 12, 1.0, 1.15), (-35, 5, 2.4, 1.05), (39, -20, -0.7, 1.0), (22, 30, 0.4, 1.2), (-27, -5, -2.0, 0.9)):
        small_husk(x, y, rz, s)
    # ember cracks in the basalt feet: the volcano's warmth keeps the nests
    G = 'zar'
    rr = random.Random(5)
    for k, (x, y, a, L) in enumerate(((-49, -13, 1.2, 7), (-33.5, 41, 0.5, 7), (53, 32, 2.2, 6), (20.5, -42, 1.7, 0))):
        if not L:
            continue
        P = [(x + math.cos(a) * L * (i / 5 - 0.5) + rr.uniform(-0.6, 0.6), y + math.sin(a) * L * (i / 5 - 0.5) + rr.uniform(-0.6, 0.6)) for i in range(6)]
        ribbon('czern', P, 1.5, 0.14, 700 + k)
        ribbon('zar', P, 0.6, 0.18, 710 + k)
        LIGHTS.append(((x, y, 1.6), 260, (1.0, 0.42, 0.16)))


# ---------------------------------------------------------------- render-only context
FIGS = [(1.5, -58, 0.1), (-1.0, -6.0, 0.3)]


def live_scorpion(x, y, rz, s):
    with place((x, y, 0.1), rz=rz), scaled(s):
        for i, (w, h) in enumerate(((1.0, 1.2), (1.3, 1.5), (1.4, 1.6), (1.25, 1.5), (0.9, 1.2))):
            hull('c_sc', [(w * a, -2.0 + i * 0.85 + b * 0.5, z) for a, z in ((-1, 0.6), (-0.7, h * 0.9), (0, h), (0.7, h * 0.9), (1, 0.6), (0, 0.4)) for b in (-1, 1)])
        P = [(0, 2.0, 1.0), (0, 3.2, 1.9), (0, 3.7, 3.2), (0, 3.0, 4.4), (0, 1.7, 4.8)]
        for k in range(4):
            limb('c_sc', P[k], P[k + 1], 0.45, 0.4, 6)
        limb('c_sc2', P[4], (0, 0.6, 4.0), 0.45, 0.0, 5)
        for q in (-1, 1):
            limb('c_sc', (q * 0.7, -2.2, 0.9), (q * 2.1, -3.2, 1.3), 0.28, 0.35, 5)
            hull('c_sc', [(q * (2.1 + a), -3.9 + b, z) for a, b in ((-0.3, 0.8), (0.4, 0.8), (0.65, 0), (-0.5, 0), (-0.35, -0.7), (0.45, -0.7)) for z in (0.8, 1.6)])
            limb('c_sc2', (q * 2.45, -4.5, 1.2), (q * 1.9, -6.2, 1.2), 0.32, 0.03, 5)
            limb('c_sc2', (q * 1.8, -4.4, 1.2), (q * 1.6, -5.8, 1.2), 0.24, 0.03, 5)
            for i in range(4):
                limb('c_sc2', (q * 1.1, -1.4 + i * 0.9, 0.9), (q * 2.6, -2.0 + i * 1.3, 1.7), 0.17, 0.15, 4)
                limb('c_sc2', (q * 2.6, -2.0 + i * 1.3, 1.7), (q * 3.6, -2.2 + i * 1.5, 0.0), 0.15, 0.05, 4)


def context_scene():
    global G
    G = 'ctx'
    rr = random.Random(9)
    poly('c_sand', [(-1500, -1500, -0.02), (1500, -1500, -0.02), (1500, 1500, -0.02), (-1500, 1500, -0.02)])
    poly('c_road', [(-5, -57, 0.0), (5, -57, 0.0), (9, -120, 0.0), (22, -170, 0.0), (10, -170, 0.0), (-2, -120, 0.0)])
    k = 0
    while k < 46:                       # the dune sea round the bowl
        a, d = rr.uniform(0, 6.28), rr.uniform(98, 330)
        x, y = math.cos(a) * d * 1.05, math.sin(a) * d
        k += 1
        if y < -50 and abs(x) < 45 + (-y - 50) * 0.35:
            continue
        ash_drift((x, y, 0), rr.uniform(30, 58), rr.uniform(12, 20), rr.uniform(7, 13), 1.57 + rr.uniform(-0.35, 0.35), 3000 + k, 'c_sand2' if k % 2 else 'c_sand3')
    for k in range(16):
        x = -1700 + k * 230 + rr.uniform(-60, 60)
        cyl('c_far' if k % 2 else 'c_far2', (x, 1300 + rr.uniform(-150, 150), -5), rr.uniform(180, 260), rr.uniform(90, 190), 6, 0.0, (0, 0, rr.uniform(0, 3)))
    VX, VY = 620.0, 1750.0
    cyl('c_volc', (VX, VY, -10), 560, 400, 12, 85)
    cyl('c_lava', (VX, VY, 387), 80, 4, 12, 72)
    for k in range(5):
        a = -math.pi / 2 + (k - 2) * 0.28 + rr.uniform(-0.08, 0.08)
        zl = 160 + rr.uniform(-60, 60)
        beam('c_lava', (VX + 78 * math.cos(a), VY + 78 * math.sin(a), 384), (VX + (90 + 1.2 * (390 - zl)) * math.cos(a), VY + (90 + 1.2 * (390 - zl)) * math.sin(a), zl), 5.0, 11.0)
    for k in range(6):
        blob('c_smoke' if k % 2 else 'c_smoke2', (VX + k * 55, VY + 40 + k * 30, 450 + k * 60), (80 + k * 18, 70 + k * 12, 50 + k * 8), 3300 + k, 14)
    for x, y, rz, s in ((20, -13, 0.7, 1.3), (-15, -13, -0.7, 1.25), (28, 6, 1.0, 1.5)):
        live_scorpion(x, y, rz, s)
    for fx, fy, frz in FIGS:
        with place((fx, fy, 0), rz=frz):
            boxr('c_man', -0.95, -0.05, -0.45, 0.45, 0, 2.0)
            boxr('c_man', 0.05, 0.95, -0.45, 0.45, 0, 2.0)
            boxr('c_man', -0.95, 0.95, -0.48, 0.48, 2.0, 3.9)
            for sx in (-1, 1):
                box('c_man', (sx * 1.35, 0, 2.95), (0.7, 0.8, 1.9))
            box('c_man2', (0, 0, 4.45), (1.0, 1.0, 1.05))


def check():
    """The plaza, the straight way out and the walk under the claws are free."""
    allp, polys, tag = [], [], []
    for g, ms in BM.items():
        if g in ('piasek', 'slady', 'zar'):
            continue
        for b in ms.values():
            b.verts.index_update()
            k = len(allp)
            allp += [v.co.copy() for v in b.verts]
            for f in b.faces:
                polys.append([k + v.index for v in f.verts])
                tag.append(g)
    bv = BVHTree.FromPolygons(allp, polys)

    def low(x, y):
        h = bv.ray_cast(Vector((x, y, -0.4)), Vector((0, 0, 1)), 80)
        return (h[0].z, tag[h[2]]) if h[0] is not None else (99, '')
    for r in range(12, 26):
        bad = [(low(i, j), i, j) for i in range(-r, r + 1) for j in range(-20 - r, -19 + r) if math.hypot(i, j + 20) <= r and low(i, j)[0] < 9]
        if bad:
            print('PLAZA (0,-20) free r', r - 1, 'first obstacle', bad[0])
            break
    for hw in range(4, 16):
        bad = [(low(i, j), i, j) for i in (-hw, hw) for j in range(-74, -18) if low(i, j)[0] < 12]
        if bad:
            print('WAY free half width', hw - 1, bad[0])
            break
    print('WAY lowest overhead x -8..8:', min(low(i, j) for i in range(-8, 9) for j in range(-74, -18)))
    M = mtx(HUSK, (0, 0, HUSK_RZ))
    for x in range(-9, 10):
        z = min(low(*(M @ Vector((x * HUSK_S, y * HUSK_S, 0))).xy) for y in (-42, -40, -38, -36, -34))
        print('  CLAW arch x', round(x * HUSK_S, 1), 'overhead', round(z[0], 1), z[1])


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
    if '--bf' in argv:                      # check: faces seen from behind glow magenta
        nt = m.node_tree
        geo, em, mix = nt.nodes.new('ShaderNodeNewGeometry'), nt.nodes.new('ShaderNodeEmission'), nt.nodes.new('ShaderNodeMixShader')
        em.inputs[0].default_value, em.inputs[1].default_value = (1, 0, 1, 1), 3
        nt.links.new(geo.outputs['Backfacing'], mix.inputs[0])
        nt.links.new(p.outputs[0], mix.inputs[1])
        nt.links.new(em.outputs[0], mix.inputs[2])
        nt.links.new(mix.outputs[0], nt.nodes['Material Output'].inputs[0])
        return m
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
    name = ('skorp_' if g != 'ctx' else 'ctx_') + g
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
    sc.view_settings.exposure = float(arg('--exposure', '0.95'))
    setup_world()
    sun = bpy.data.objects.new('sun', bpy.data.lights.new('sun', 'SUN'))
    sun.data.energy = 2.2
    sun.data.color = (1.0, 0.74, 0.58)
    sun.data.angle = 0.05
    sun.rotation_euler = Euler((math.radians(50), 0, math.radians(-24)), 'XYZ')
    sc.collection.objects.link(sun)
    fill = bpy.data.objects.new('fill', bpy.data.lights.new('fill', 'SUN'))
    fill.data.energy = 1.6
    fill.data.color = (0.55, 0.65, 1.0)
    fill.rotation_euler = Euler((math.radians(40), 0, math.radians(150)), 'XYZ')
    sc.collection.objects.link(fill)
    for i, (p, wgt, col) in enumerate(LIGHTS):
        L = bpy.data.lights.new('pt%d' % i, 'POINT')
        L.energy = wgt * 1.7
        L.color = col
        L.shadow_soft_size = 0.6
        o = bpy.data.objects.new('pt%d' % i, L)
        o.location = p
        sc.collection.objects.link(o)
    cam = bpy.data.objects.new('cam', bpy.data.cameras.new('cam'))
    sc.collection.objects.link(cam)
    sc.camera = cam
    shots = [
        ((3.0, -115.0, 41.0), (0.0, 0.0, 21.0), 23, 'PERSP'),      # (1) 3/4 over the way in
        ((22.0, -124.0, 104.0), (0.0, 0.0, 13.0), 29, 'PERSP'),       # (2) game camera from above
        ((14.0, -36.0, 6.5), (-6.0, 20.0, 20.0), 18, 'PERSP'),       # (3) in the bowl: the shell, its claws and tail
        ((2.0, -92.0, 5.4), (-1.0, 0.0, 22.0), 20, 'PERSP'),         # (4) player eye on the way in
        ((0.0, 0.0, 320.0), (0.0, 0.0001, 0.0), 0, 'ORTHO'),          # (5) top-down (check only)
        ((-14.0, -20.0, 7.0), (40.0, 12.0, 22.0), 18, 'PERSP'),      # (6) the great burrow (check only)
        ((20.0, -26.0, 9.0), (-45.0, 0.0, 20.0), 18, 'PERSP'),         # (7) the west side (check only)
        ((4.0, -52.0, 7.0), (24.0, -37.0, 3.0), 24, 'PERSP'),        # (8) the caravan (check only)
        ((-6.0, -74.0, 6.0), (-14.0, -60.0, 5.5), 28, 'PERSP'),      # (9) the marker (check only)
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
        sc.render.filepath = os.path.join(OUT if i < 5 else '/tmp/gs', '%s_%d.png' % (VER, i))
        bpy.ops.render.render(write_still=True)
        print('RENDER', sc.render.filepath)


def main():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    fins()
    print('BURROWS', len(MOUTHS))
    sand()
    funnels()
    husk()
    nests()
    wreck()
    marker_stone()
    bones()
    litter()
    check()
    sc = bpy.context.scene
    model = bpy.data.collections.new('gniazda_skorpionow')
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
