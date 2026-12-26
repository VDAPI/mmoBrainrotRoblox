"""Gniazda Skorpionow v02 (swiat.gniazda-skorpionow): the Scorpion Nests in the Scorpion Dunes, Spalone Pustkowia
(lvl 55-63), the home of the desert scorpions.

A bowl of soft sand ringed by nest towers of layered, wind-worn clay (sandstone and basalt, 17-57 studs): hard beds
stand out as ledges with dust on them, buttresses run down to wide feet, burrows of every size sit in clusters with the
sand thrown out under them; from a few a pincer or a sting looks out. The landmark is the colossal shed shell of a
scorpion crouched over the plaza: its two claws lie open on the sand and the way passes between them to the face, whose
empty eyes glow with the clutch inside; the tail arches high over the back. The Elite's circle to the east is fenced with
moulted plates and ribs. Ember cracks of the volcano run through the ash to the towers' feet. No gore: dry and old.

Units: 1 Blender unit = 1 stud. Origin = the middle of the bowl at sand level. The way in comes from -Y (game +Z at
rot 0). Blender Z up, the GLB is Y up. One object per element group (skorp_<group>), each with its own material slots,
object origin = bottom centre; the 1-stud marker cube `world_scorpion_nests_01__ref` sits at the scene origin.

    /tmp/bpyenv/bin/python build.py --ver v02 [--no-render] [--samples 24] [--shots 1234] [--res 100] [--out DIR]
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
VER = arg('--ver', 'v02')
SAMPLES = int(arg('--samples', '24'))
RENDER = '--no-render' not in argv
REF = 'world_scorpion_nests_01'

PAL = {
    # wind-carved sandstone (rust to ochre) and basalt
    'piask': '#94694F', 'piask2': '#7E5744', 'piask3': '#AE8566', 'piask4': '#69493D',
    'bazalt': '#45434C', 'bazalt2': '#57545E', 'bazalt3': '#35343C', 
    'nora': '#33231D', 'czern': '#0E0B0C',
    # sand and ash
    'piasek': '#A29070', 'piasek2': '#917E61', 'piasek3': '#AD9B7A', 'slad': '#8C7A5E', 'popiol': '#7F776F', 'popiol2': '#81766A',
    # the shed shell
    'pancerz': '#E0BE86', 'pancerz2': '#C2955C', 'pancerz3': '#A67A48', 'staw': '#6B4730', 'wnetrze': '#3A2620', 'zadlo': '#4A2C22',
    # egg sacs
    'jajo': '#E9C48C', 'jajo2': '#DDAF70', 'jajo_rdzen': '#FFA23A', 'skorupa': '#C2A273', 'skorupa2': '#8E6B47',
    # the live ones in their burrows
    'skor': '#8A5530', 'skor2': '#5E3622', 'nici': '#CFC4AE',
    # caravan, marker, bones, bushes
    'drewno': '#6E5B49', 'deski': '#88745C', 'belki': '#4E4034', 'kora': '#5E5246', 'wegiel2': '#3A322E',
    'plotno': '#7D4A3A', 'plotno2': '#CDBB98', 'lina': '#A8946C', 'dzban': '#A8603E', 'dzban2': '#C47C52', 'dzban_c': '#4A2C22',
    'worek': '#A8966E', 'metal': '#2C2A2E', 'ogien': '#FFB35C', 'glaz': '#8D8577', 'glaz2': '#756E63', 'glaz3': '#B5A88E',
    'kosc': '#E2D9C4', 'kosc2': '#C8BCA2', 'oczodol': '#1A1512', 'zar': '#FF6A1F',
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
    for i in range(9):
        a = 2 * math.pi * i / 9
        k = rr.uniform(0.85, 1.08)
        pts.append((L * math.cos(a) * k, W * math.sin(a) * k, -0.25))
    for t in (-0.5, 0.0, 0.5):
        pts.append((t * L, W * 0.35 + rr.uniform(-0.1, 0.1) * W, h * (1 - 1.2 * t * t) * rr.uniform(0.85, 1.0)))
    for t in (-0.75, 0.0, 0.7):
        pts.append((t * L, -W * 0.45, h * 0.35 * (1 - t * t)))
    for i in range(7):
        a = 2 * math.pi * i / 7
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
        limb('wegiel2' if k % 2 else 'kora', (x, y, z), p1, 0.13 * s, 0.04, 3)
        p2 = p1 + Vector((math.cos(a + 0.8) * 0.9 * s, math.sin(a + 0.8) * 0.9 * s, 0.4 * s))
        limb('kora', p1, p2, 0.05, 0.0, 3)


# ---------------------------------------------------------------- faces with a sure outside
MOUTHS = []      # (centre, normal, radius) of every burrow


def tri(m, a, b, c):
    BMg = BM.setdefault(G, {}).setdefault(m, bmesh.new())
    a, b, c = XF @ Vector(a), XF @ Vector(b), XF @ Vector(c)
    if (b - a).cross(c - a).length < 1e-5:
        return
    BMg.faces.new([BMg.verts.new(p) for p in (a, b, c)])


def quad(m, a, b, c, d):
    if (a - c).length < (b - d).length:
        tri(m, a, b, c)
        tri(m, a, c, d)
    else:
        tri(m, a, b, d)
        tri(m, b, c, d)


def quad_to(m, a, b, c, d, side):
    """A quad facing the direction `side`."""
    a, b, c, d = Vector(a), Vector(b), Vector(c), Vector(d)
    if (c - a).cross(d - b).dot(Vector(side)) < 0:
        a, b, c, d = d, c, b, a
    quad(m, a, b, c, d)


def loft(m, rings, caps=(True, True), capm=None):
    """A closed skin over rings of equal length, its outside found from the volume. m: a name or f(row, column)."""
    T, n = [], len(rings[0])
    mm = m if callable(m) else (lambda i, j: m)
    for i in range(len(rings) - 1):
        for j in range(n):
            k = (j + 1) % n
            a, b, c, d = rings[i][j], rings[i][k], rings[i + 1][k], rings[i + 1][j]
            if (a - c).length < (b - d).length:
                T += [(mm(i, j), a, b, c), (mm(i, j), a, c, d)]
            else:
                T += [(mm(i, j), a, b, d), (mm(i, j), b, c, d)]
    solid = list(T)
    for e, (r, on) in enumerate(((rings[0], caps[0]), (rings[-1], caps[1]))):
        c = sum(r, Vector()) / n
        q = [(capm or mm(0 if e == 0 else len(rings) - 2, 0), *((r[(j + 1) % n], r[j], c) if e == 0 else (r[j], r[(j + 1) % n], c))) for j in range(n)]
        solid += q
        if on:
            T += q
    o = sum((p for r in rings for p in r), Vector()) / (n * len(rings))
    vol = sum((a - o).dot((b - o).cross(c - o)) for _, a, b, c in solid)
    for mt, a, b, c in T:
        tri(mt, a, b, c) if vol > 0 else tri(mt, a, c, b)


def sweep(m, path, radii, n=7, ph=0.5, caps=(True, True), up=(0, 0, 1), keel=0.0):
    """A tube along `path`; radii: (across, up) or one number at each point; keel: every other corner pushed out."""
    P = [Vector(p) for p in path]
    rings = []
    for i, p in enumerate(P):
        d = (P[min(i + 1, len(P) - 1)] - P[max(i - 1, 0)]).normalized()
        u = d.cross(Vector(up))
        u = u.normalized() if u.length > 0.05 else Vector((1, 0, 0))
        v = u.cross(d)
        r = radii[i] if isinstance(radii[i], tuple) else (radii[i], radii[i])
        rings.append([p + (u * r[0] * math.cos(2 * math.pi * (j + ph) / n) + v * r[1] * math.sin(2 * math.pi * (j + ph) / n)) * (1 + (keel if j % 2 else 0))
                      for j in range(n)])
    loft(m, rings, caps)


# ---------------------------------------------------------------- the towers: wind-worn clay in layers, burrows dug into them
SOFT = ['piask4', 'piask2', 'piask', 'piask4', 'piask', 'piask2', 'piask', 'piask4', 'piask']
HARD = ['piask', 'piask3', 'piask3', 'piask', 'piask3', 'piask3', 'piask', 'piask3', 'piask3']
SOFT_B = ['bazalt3', 'bazalt', 'bazalt3', 'bazalt', 'bazalt', 'bazalt3', 'bazalt', 'bazalt']
HARD_B = ['bazalt', 'bazalt2', 'bazalt2', 'bazalt', 'bazalt2', 'bazalt2', 'bazalt', 'bazalt2']


def burrow(loop, m, crust, rr, depth, fill=0.68, drop=0.0, flat=0.62, far=False):
    """A burrow dug into the patch bounded by `loop` (ccw from outside): the wall caves in towards an uneven mouth with a
    flat sill, then an earthen throat that loses its light. No rim is stamped on it."""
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
    hole, mid, end = [], [], []
    inw = (-nor + Vector((0, 0, 0.05))).normalized()
    dent = min(1.1, 0.16 * min(ru, rv) + 0.12)
    for pu, pv, pw in lo:
        a = math.atan2(pv / hv, pu / hu)
        k = rr.uniform(0.86, 1.08)
        x, y = ru * k * math.cos(a), rv * k * math.sin(a) * (flat if pv < 0 else 1.0) - drop
        f = min(1.0, math.hypot(x, y) / max(0.1, math.hypot(pu, pv)))
        base = c + u * x + v * y + nor * (pw * f)
        out_ = (u * math.cos(a) + v * math.sin(a))
        hole.append(base + inw * dent)
        mid.append(base - out_ * 0.12 * ru + inw * (dent + depth * 0.3))
        end.append(c + u * x * 0.6 + v * (y * 0.6 - drop * 0.3) + inw * (dent + depth))
    for i in range(n):
        j = (i + 1) % n
        quad(m, loop[i], loop[j], hole[j], hole[i])
        quad(crust, hole[i], hole[j], mid[j], mid[i])
        if not far:
            quad('nora', mid[i], mid[j], end[j], end[i])
    e = mid if far else end
    mc = sum(e, Vector()) / n
    for i in range(n):
        tri('czern', mc, e[i], e[(i + 1) % n])
    cc = c - v * drop
    MOUTHS.append((cc, nor, min(ru, rv)))
    return cc, nor, ru, rv, u, v


def spoil(c, nor, w, drop, out, m):
    """The sand thrown out of a burrow, heaped on the ledge under it."""
    side = Vector((0, 0, 1)).cross(nor).normalized()
    b = c + Vector((0, 0, -drop))
    hull(m, [b + side * w * t + nor * o + Vector((0, 0, z)) for t, o, z in
             ((-1.1, -0.9, -0.3), (1.1, -0.9, -0.3), (-0.75, out * 0.7, -0.25), (0.1, out, -0.3), (0.8, out * 0.65, -0.25), (-0.35, -0.8, drop * 0.5), (0.4, -0.8, drop * 0.62))])


def tower(cx, cy, L, T, h, seed, lean=(0, 0), rot=0.0, basalt=False, n=13, holes=6, big=(), top=0.4, slant=0.3, focus=(0, -14), spoils=True, mids=()):
    """A nest tower: layers of clay the wind has cut back between harder beds that stand out as ledges, buttresses
    running down to a wide foot, dust lying on the ledges. L x T in plan (turned by rot), leaning by `lean` at the top.
    big = [(angle of the mouth in degrees (world), rows, columns, drop, depth)]: walk-in burrows at the foot."""
    rr = random.Random(seed)
    cr, sr = math.cos(rot), math.sin(rot)
    ph, m_ = rr.uniform(0, 6.28), rr.choice((3, 4))
    ang = [2 * math.pi * j / n + rr.uniform(-0.1, 0.1) for j in range(n)]
    lob = [0.20 * math.cos(m_ * a + ph) + rr.uniform(-0.06, 0.06) for a in ang]
    dip = rr.uniform(0, 6.28)
    zoff = [0.9 * math.sin(a + dip) + rr.uniform(-0.3, 0.3) for a in ang]
    S, H, dust = (SOFT_B, HARD_B, 'popiol') if basalt else (SOFT, HARD, 'piasek3')

    def ring(z, f, jit, brk=None):
        out = []
        t = max(0.0, z) / h
        s = (1 - (1 - top) * t ** 1.4) * f
        for j in range(n):
            a = ang[j]
            q = s * (1 + lob[j] * (1.15 - 0.6 * t) + (0.26 + 0.75 * max(0.0, lob[j])) * max(0.0, 1 - z / 8.0) ** 1.6) * (1 + jit[j])
            if brk and brk[j]:
                q *= 0.92
            x, y = L / 2 * q ** 0.9 * math.cos(a), T / 2 * q * math.copysign(abs(math.sin(a)) ** 1.1, math.sin(a))
            hj = 1 + slant * 0.26 * math.cos(a) * min(1.0, t * 1.2)
            zz = z if z < 1 else z * hj + zoff[j] * (1 if z > 4 else 0.3)
            b = max(0.0, zz) / h
            out.append(Vector((cx + x * cr - y * sr + lean[0] * b ** 1.5, cy + x * sr + y * cr + lean[1] * b ** 1.5, zz)))
        return out
    rings, kind = [ring(-2.0, 1.02, [0] * n)], []
    z = rr.uniform(3.0, 3.8)
    b = 0
    while True:
        J = [rr.uniform(-0.035, 0.035) for _ in range(n)]
        rings.append(ring(z, 0.95, J))
        kind.append(('soft', b))
        last = z > h - 5.5
        # how far the bed stands out at each side: a ledge here, worn away there
        p1, p2 = rr.uniform(0, 6.28), rr.uniform(0, 6.28)
        out_ = [max(-0.02, min(0.17, 0.075 + 0.075 * math.sin(a + p1) + 0.055 * math.sin(3 * a + p2) + rr.uniform(-0.02, 0.02))) for a in ang]
        th = rr.uniform(0.9, 2.0)
        if b % 4 == 0:                                      # a thick bed with a face of its own
            rings.append(ring(z + 0.25, 0.95, [q * 0.9 for q in out_]))
            kind.append(('under', b))
            th += 0.5
        rings.append(ring(z + th, 0.96, out_))
        kind.append(('hard', b))
        z += th
        if last:
            break
        rings.append(ring(z + 0.12, 0.93, [min(q, 0.02) for q in out_]))
        kind.append(('ledge', b))
        z += rr.choice((3.0, 4.2, 5.2, 6.8)) * rr.uniform(0.9, 1.1)
        b += 1
    rings.append(ring(z + 0.2, 0.6, [0] * n))
    kind.append(('ledge', b))
    rings.append(ring(z + rr.uniform(1.6, 3.4), 0.34, [0] * n))
    kind.append(('soft', b + 1))
    used = set()

    def mouth(ang_, i0, ni, nj, drop, depth, fill):
        a = math.radians(ang_) - rot
        a = math.atan2(math.sin(a) / T, math.cos(a) / L)
        j0 = round(a / (2 * math.pi) * n - nj / 2)
        J = [(j0 + d) % n for d in range(nj + 1)]
        used.update((i, J[d]) for i in range(i0, i0 + ni) for d in range(nj))
        loop = [rings[i0][j] for j in J] + [rings[i][J[-1]] for i in range(i0 + 1, i0 + ni)] \
            + [rings[i0 + ni][j] for j in reversed(J)] + [rings[i][J[0]] for i in range(i0 + ni - 1, i0, -1)]
        r = burrow(loop, S[1], S[0], rr, depth, fill, drop, 0.95)
        print('  BIG burrow', [round(q, 1) for q in r[0]], 'width', round(2 * r[2], 1), 'height', round(2 * r[3], 1), 'n', [round(q, 2) for q in r[1]])
        for k in range(8):                                      # rough stones the digging left round the mouth
            q = math.pi * (k / 7.0) * 1.16 - 0.25
            p = r[0] + r[4] * (r[2] * 1.12 * math.cos(q)) + r[5] * (r[3] * 1.08 * math.sin(q)) - r[1] * 0.75
            s = rr.uniform(0.75, 1.35) * min(1.0, r[2] / 5)
            blob((H if k % 3 else S)[1], p, (s * 1.7, s * 1.5, s * 1.25), seed * 7 + k, 9, (0, 0, k))
        return r
    out = [mouth(*q) for q in big]
    for ang_, zt in mids:                                   # burrows as wide as two bays, higher up
        rows = [i for i, (kd, _) in enumerate(kind) if kd == 'soft' and i > 0 and rings[i + 1][0].z - rings[i][0].z > 3.0]
        i0 = min(rows, key=lambda i: abs(rings[i][0].z - zt))
        a = math.radians(ang_) - rot
        j0 = round(math.atan2(math.sin(a) / T, math.cos(a) / L) / (2 * math.pi) * n - 1) % n
        if any((i0, (j0 + d) % n) in used for d in (0, 1)):
            continue
        used.update((i0, (j0 + d) % n) for d in (0, 1))
        A, B = [rings[i0][(j0 + d) % n] for d in range(3)], [rings[i0 + 1][(j0 + d) % n] for d in range(3)]
        lp = [A[0], (A[0] + A[1]) / 2, A[1], (A[1] + A[2]) / 2, A[2], (A[2] + B[2]) / 2, B[2], (B[2] + B[1]) / 2, B[1], (B[1] + B[0]) / 2, B[0], (B[0] + A[0]) / 2]
        r = burrow(lp, S[1], S[0], rr, 4.0, 0.78, 0.2, 0.8)
        low = r[3] * 0.8 + 0.4
        spoil(r[0], r[1], r[2] * 0.8, low, 1.7, dust)
        out.append(r)
    # the small burrows sit in two or three clusters, not all over
    foc = math.atan2(focus[1] - cy, focus[0] - cx)
    cells = []
    for i, (kd, b) in enumerate(kind):
        if kd != 'soft' or i == 0 or i >= len(rings) - 3 or rings[i + 1][0].z - rings[i][0].z < 2.0:
            continue
        for j in range(n):
            if (i, j) in used:
                continue
            q = (rings[i][j], rings[i][(j + 1) % n], rings[i + 1][(j + 1) % n], rings[i + 1][j])
            cen = sum(q, Vector()) / 4
            nn = (q[2] - q[0]).cross(q[3] - q[1]).normalized()
            w = min((q[1] - q[0]).length, (q[2] - q[3]).length)
            if w > 2.0 and nn.x * math.cos(foc) + nn.y * math.sin(foc) > 0.1:
                cells.append((i, j, cen, w))
    seeds = rr.sample(cells, min(3, len(cells)))
    cells.sort(key=lambda e: min((e[2] - s[2]).length for s in seeds) + rr.uniform(0, 5))
    pick = {}
    for i, j, cen, w in cells:
        if len(pick) >= holes:
            break
        if (i, (j - 1) % n) in pick and (i, (j + 1) % n) in pick:
            continue
        pick[(i, j)] = rr.choice((0.36, 0.46, 0.62, 0.86))
    for i, (kd, b) in enumerate(kind):
        for j in range(n):
            if (i, j) in used:
                continue
            k = (j + 1) % n
            q = [rings[i][j], rings[i][k], rings[i + 1][k], rings[i + 1][j]]
            cen = sum(q, Vector()) / 4
            bi = min(b, 99) % len(S)
            if (i, j) in pick:
                f = pick[(i, j)]
                loop = [p for e in range(4) for p in (q[e], (q[e] + q[(e + 1) % 4]) / 2)]
                r = burrow(loop, S[bi], S[0], rr, 2.6 * f + 0.6 if cen.z < h * 0.6 else 1.0, f, (1 - f) * rr.uniform(-0.6, 1.0), far=cen.z > 22)
                if spoils and f > 0.45 and rr.random() < 0.75:
                    low = r[3] * 0.62 + ((r[0] - r[5] * r[3] * 0.62).z - rings[i][j].z)
                    spoil(r[0], r[1], r[2] * 0.9, max(0.6, low), rr.uniform(0.8, 1.3), dust)
                out.append(r)
                continue
            if kd == 'soft':
                m = S[bi]
            elif kd == 'hard':
                m = H[bi]
            elif kd == 'under':
                m = S[0]
            else:
                m = dust if (rings[i][j] - rings[i + 1][j]).length + (rings[i][k] - rings[i + 1][k]).length > 1.3 else S[bi]
            quad(m, *q)
    r = rings[-1]
    c = sum(r, Vector()) / n + Vector((0, 0, 0.6))
    for j in range(n):
        tri(H[1], r[j], r[(j + 1) % n], c)
    return out


def bridge(pts, radii, seed, n=8):
    """A natural stone arch between two towers."""
    rr = random.Random(seed)
    P = [Vector(p) for p in pts]
    rings = []
    for i, p in enumerate(P):
        d = (P[min(i + 1, len(P) - 1)] - P[max(i - 1, 0)]).normalized()
        u = Vector((0, 0, 1)).cross(d).normalized()
        v = d.cross(u)
        rd, rh = radii[i]
        rings.append([p + u * (rd * rr.uniform(0.85, 1.12) * math.cos(2 * math.pi * j / n)) + v * (rh * rr.uniform(0.85, 1.12) * math.sin(2 * math.pi * j / n)) for j in range(n)])
    loft(lambda i, j: 'piask3' if j in (1, 2) else 'piask4' if j in (5, 6) else 'piask2', rings, (False, False))


HOLES = {}


def fins():
    global G
    R = math.radians
    G = 'pletwa_glowna'     # east: the tallest tower with the great burrow, its two lower shoulders
    HOLES['e'] = tower(48, 14, 40, 19, 57, 11, (-14, -7), R(114), n=14, holes=4, big=[(205, 0, 9, 3, 2.6, 10.0, 0.74)], slant=0.45, mids=((182, 18), (228, 25), (200, 36)))
    tower(45, 36, 15, 12, 33, 12, (-3, -3), R(20), n=9, holes=3, top=0.45)
    HOLES['e2'] = tower(55.5, -7, 14, 13, 38, 13, (-5, 0), R(80), n=9, holes=4, top=0.42)
    G = 'pletwa_zach'       # west
    HOLES['w'] = tower(-55, 13, 34, 17, 54, 23, (12, -4), R(82), n=12, holes=5, big=[(-20, 0, 5, 2, 1.2, 7.0, 0.68)], slant=-0.4, mids=((10, 17), (-45, 26), (-8, 36)))
    HOLES['w2'] = tower(-56, -9, 14, 12, 29, 24, (4, -1), R(70), n=9, holes=3, top=0.45)
    G = 'pletwa_pln'        # the north pair
    tower(-50, 50, 25, 16, 47, 31, (6, -8), R(38), True, n=11, holes=4, slant=-0.4, mids=((-50, 14), (-35, 27)))
    tower(38, 55, 26, 15, 45, 47, (-3, -9), R(-34), n=11, holes=4, slant=0.4, mids=((-110, 18),))
    G = 'pletwa_brama'      # the two that lean together over the way in
    HOLES['gw'] = tower(-36, -46, 25, 14, 46, 53, (10, 3), R(66), n=12, holes=5, big=[(5, 0, 5, 2, 1.2, 5.0, 0.66)], slant=0.3, focus=(0, -34), mids=((20, 14), (-15, 24)))
    HOLES['ge'] = tower(38, -47, 23, 14, 40, 61, (-9, 3), R(116), True, n=11, holes=4, big=[(172, 0, 5, 2, 1.2, 5.0, 0.62)], slant=0.35, focus=(0, -34), mids=((160, 13), (195, 22)))
    G = 'pletwa_boki'       # shorter ones between
    HOLES['sw'] = tower(-56, -25, 20, 12, 35, 71, (8, 4), R(110), True, n=10, holes=2, slant=-0.3, mids=((20, 11),))
    HOLES['se'] = tower(56.5, -25, 20, 12, 41, 83, (-9, 3), R(70), n=10, holes=3, slant=0.3, mids=((165, 11), (150, 24)))
    tower(-24, 63, 18, 10, 23, 97, (0, -2), R(6), True, n=8, holes=2)
    G = 'odlamki'           # low stumps and fallen blocks at the feet
    tower(-48, -37, 12, 8, 17, 101, (2, 2), R(60), n=7, holes=1, top=0.5)
    tower(53, -42, 13, 8, 20, 103, (-2, 2), R(120), True, n=7, holes=1, top=0.5)
    tower(56, 41, 14, 9, 27, 107, (-4, -2), R(130), True, n=7, holes=1)
    tower(-60, 36, 13, 9, 25, 109, (4, -2), R(60), n=7, holes=1)
    bridge([(-52, 24, 27), (-52, 29, 31), (-50.5, 35, 32.5), (-48, 41, 30), (-46, 46, 25)], [(4.5, 4.5), (3.0, 2.8), (2.4, 2.2), (3.0, 3.0), (4.5, 4.8)], 5)
    for k, (x, y, s) in enumerate(((-43, -4, 2.6), (-40, 1, 1.4), (45, -3, 2.2), (-31, -33, 1.7), (31, 36, 2.4), (28, 40, 1.4), (24, -46, 1.5),
                                   (-46, 33, 2.8), (48, -46, 2.2), (-18, -60, 1.3), (47, -34, 1.6), (33, 2, 0.9), (42, 4.5, 1.1))):
        rock(('piask2', 'bazalt', 'piask', 'bazalt3')[k % 4], (x, y, s * 0.35), (s * 1.3, s, s * 0.85), 200 + k, 11, 0.5)


# ---------------------------------------------------------------- sand: soft sheets that sink under the dunes' own sand
SHEETS = []


def gz(x, y):
    """The top of the sheets there (0: the dunes' own ground)."""
    z = 0.0
    for bv in SHEETS:
        h = bv.ray_cast(Vector((x, y, 9)), Vector((0, 0, -1)), 20)
        if h[0] is not None:
            z = max(z, h[0].z)
    return z


def sheet(m, cx, cy, rx, ry, h, seed, n=36, fs=(0.3, 0.58, 0.82, 0.95, 1.0), lob=0.2, rim=None, rz=0.0, sink=0.4):
    """A low spread of sand, higher in the middle; its uneven edge dives under what it lies on, so no cut edge shows."""
    rr = random.Random(seed)
    p = [rr.uniform(0, 6.28) for _ in range(5)]
    ed = []
    for i in range(n):
        a = 2 * math.pi * i / n
        ed.append(1 + lob * (0.5 * math.sin(2 * a + p[0]) + 0.45 * math.sin(3 * a + p[1]) + 0.4 * math.sin(7 * a + p[2]) + 0.35 * math.sin(11 * a + p[3])) + rr.uniform(-0.04, 0.04))
    V = []
    for f in fs:
        r = []
        for i in range(n):
            a = 2 * math.pi * i / n
            k = f * (1 + (ed[i] - 1) * f * f)
            x, y = rx * k * math.cos(a), ry * k * math.sin(a)
            x, y = cx + x * math.cos(rz) - y * math.sin(rz), cy + x * math.sin(rz) + y * math.cos(rz)
            up = (rim(f) if rim else h * (1 - 0.35 * f)) * rr.uniform(0.8, 1.15)
            r.append(Vector((x, y, gz(x, y) + (up if f < 1 else -sink))))
        V.append(r)
    c = Vector((cx, cy, gz(cx, cy) + (rim(0) if rim else h)))
    T = [(c, V[0][i], V[0][(i + 1) % n]) for i in range(n)]
    for a, b in zip(V, V[1:]):
        for i in range(n):
            j = (i + 1) % n
            T += [(a[i], b[i], b[j]), (a[i], b[j], a[j])]
    for t in T:
        tri(m, *t)
    vs = [q for t in T for q in t]
    SHEETS.append(BVHTree.FromPolygons(vs, [(3 * i, 3 * i + 1, 3 * i + 2) for i in range(len(T))]))


def ribbon(m, path, w, dz, seed, wob=0.15, tip=0.0, edge=-0.12):
    """A low strip on the sand, narrowing to nothing at both ends; its sides dive under the sand, so it throws no line."""
    rr = random.Random(seed)
    P = [Vector((x, y, 0)) for x, y in path]
    prev = None
    n = len(P) - 1
    for i, p in enumerate(P):
        d = (P[min(i + 1, n)] - P[max(i - 1, 0)]).normalized()
        nr = Vector((d.y, -d.x, 0))
        t = i / n
        ww = w * max(tip, min(1.0, 3.2 * min(t, 1 - t))) * rr.uniform(1 - wob, 1 + wob) / 2 + 0.02
        cur = [p - nr * ww, p.copy(), p + nr * ww]
        z = max(gz(q.x, q.y) for q in cur + [p + d * 0.7, p - d * 0.7])
        for q, e in zip(cur, (edge, dz, edge)):
            q.z = (z if e == dz else gz(q.x, q.y)) + e
        if prev:
            for e in (0, 1):
                quad_to(m, prev[e], prev[e + 1], cur[e + 1], cur[e], (0, 0, 1))
        prev = cur


def curve(a, b, bend, n=9):
    a, b = Vector(a), Vector(b)
    d = b - a
    nr = Vector((-d.y, d.x))
    return [tuple(a + d * (i / n) + nr * bend * math.sin(math.pi * i / n) * (1 + 0.25 * math.sin(i * 2.1))) for i in range(n + 1)]


ELITE = (24.0, -12.0)
TRAILS = [((2, -24), (33, 7), 0.16), ((-8, -20), (-41, 7), -0.16), ((22, -14), (31, -39), 0.14), ((-9, -34), (-31, -45), 0.12), ((-4, -14), (-9, 5), 0.10),
          ((27, -9), (37, 6), -0.2)]


def tracks(P, gap, s=1.0, m='slad'):
    """Pricks of eight feet on both sides of a drag line."""
    for i in range(1, len(P) - 1):
        p, q = Vector(P[i]), Vector(P[i + 1])
        d = (q - p).normalized()
        for sd in (-1, 1):
            for e in (0.0, 0.5):
                c = p + (q - p) * e + Vector((d.y, -d.x)) * sd * (gap + 0.4 * ((i + int(2 * e)) % 2))
                f = Matrix.Rotation(sd * 0.5, 2) @ d
                r = Vector((f.y, -f.x))
                z = gz(c.x, c.y) + 0.12
                a, b_, c_ = c - f * 0.5 * s + r * 0.2 * s, c + f * 0.6 * s, c - f * 0.5 * s - r * 0.2 * s
                tri(m, (a.x, a.y, z), (c_.x, c_.y, z), (b_.x, b_.y, z))


def sand():
    global G
    G = 'piasek'
    sheet('piasek', 0, -10, 41, 45, 0.24, 1, 42, lob=0.16)
    sheet('piasek3', -4, -34, 19, 17, 0.15, 2, 30, (0.45, 0.85, 1.0), 0.3, sink=0.25)
    sheet('piasek3', -8, 4, 15, 10, 0.15, 3, 26, (0.5, 0.85, 1.0), 0.32, sink=0.25)
    # the volcano's ash lies round the feet of the towers, where the cracks breathe
    for k, (x, y, rx, ry, rz) in enumerate(((-42, -13, 12, 8, 1.1), (41, 27, 13, 8, 2.0), (-37, 39, 12, 9, 0.5), (44, -33, 11, 7, 1.9), (-27, -51, 9, 6, 0.8))):
        sheet('popiol2', x, y, rx, ry, 0.17, 20 + k, 18, (0.55, 0.87, 1.0), 0.34, rz=rz, sink=0.3)
    # the Elite's sand: trodden dark inside a low thrown-up ring
    prof = {0: 0.16, 0.45: 0.14, 0.76: 0.16, 0.87: 0.62, 0.94: 0.5}
    sheet('piasek2', ELITE[0], ELITE[1], 19.5, 19.0, 0.2, 7, 34, (0.45, 0.76, 0.87, 0.94, 1.0), 0.07, rim=lambda f: prof.get(f, 0), sink=0.35)
    G = 'slady'
    # wind ripples in three calm places: low ridges, thin at both ends
    rr = random.Random(3)
    for cx, cy, a, m, w in ((-12, -44, 0.25, 'piasek', 7), (6, -52, 0.1, 'piasek3', 6), (-17, -18, 0.5, 'piasek3', 6.5), (10, -31, 0.3, 'piasek', 6)):
        for k in range(3):
            L = w * rr.uniform(0.6, 1.0)
            o = Vector((cx - math.sin(a) * k * 1.7 + rr.uniform(-1, 1), cy + math.cos(a) * k * 1.7))
            P = [o + Vector((math.cos(a), math.sin(a))) * L * (t / 3 - 1) + Vector((-math.sin(a), math.cos(a))) * 0.35 * math.sin(t * 1.4 + k) for t in range(7)]
            z = max(gz(p.x, p.y) for p in P)
            A = [Vector((p.x, p.y, z + 0.02 + 0.13 * math.sin(math.pi * t / 6))) for t, p in enumerate(P)]
            nr = Vector((-math.sin(a), math.cos(a), 0))
            for t in range(6):
                w0, w1 = 0.75 * math.sin(math.pi * t / 6), 0.75 * math.sin(math.pi * (t + 1) / 6)
                lo0, lo1 = Vector((A[t].x, A[t].y, z - 0.1)), Vector((A[t + 1].x, A[t + 1].y, z - 0.1))
                quad_to(m, A[t], A[t + 1], lo1 + nr * w1 * 0.6, lo0 + nr * w0 * 0.6, (nr.x, nr.y, 1))
                quad_to(m, A[t], A[t + 1], lo1 - nr * w1, lo0 - nr * w0, (-nr.x, -nr.y, 1))
    for k, (a, b, bend) in enumerate(TRAILS):       # drag trails from the plaza to the burrows
        P = curve(a, b, bend, 9)
        ribbon('slad', P, 1.5, 0.08, 40 + k, 0.12)
        tracks(P, 1.8)
    for k in range(5):                              # what the Elite drags round its own circle
        a0, r = k * 1.32, (11.6, 9.4, 12.6, 6.2, 10.6)[k]
        P = [(ELITE[0] + (r - t * 0.12) * math.cos(a0 + t * 0.12), ELITE[1] + (r - t * 0.12) * math.sin(a0 + t * 0.12)) for t in range(10)]
        ribbon('slad', P, 1.5, 0.08, 60 + k, 0.14)
        if k % 2 == 0:
            tracks(P, 1.5, 0.9)
    G = 'zaspy'
    drifts = [(-44, 22, 14, 4.5, 4.2, 1.45), (-35, 47, 11, 5, 3.6, 0.35), (24, 51, 13, 5, 4.2, -0.35), (-48, -18, 8, 4, 2.6, 1.7), (50, -20, 9, 4, 2.6, 1.3),
              (-39, -54, 9, 5, 3.0, 1.2), (41, -55, 9, 5, 3.0, 1.9), (61, 4, 15, 5.5, 4.4, 2.0), (-64, 6, 15, 5, 4.6, 1.45), (6, 61, 13, 5, 3.8, 0.1),
              (48, 27, 10, 5, 3.6, 2.2), (-53, 34, 9, 5, 3.6, 0.9), (-36, 60, 13, 5, 4.6, 0.5), (30, 63, 13, 4.5, 4.4, -0.4)]
    for k, (x, y, L, W, h, rz) in enumerate(drifts):
        ash_drift((x, y, 0), L, W, h, rz, 60 + k, ('piasek', 'popiol2', 'piasek2')[k % 3])


FUNNELS = [(-30, -8, 4.0), (-27, -38, 3.0), (-37, 27, 3.4), (15, -48.5, 2.6)]


def funnels():
    """Ant-lion like pits: a thrown-up ring and a dark throat, modelled above the ground so that no terrain hole is needed."""
    global G
    G = 'leje'
    for k, (x, y, r) in enumerate(FUNNELS):
        rr = random.Random(300 + k)
        n = 14
        prof = [(1.75, -0.5, 'piasek2'), (1.35, 0.4, 'piasek'), (1.0, 0.95, 'piasek'), (0.72, 0.62, 'piasek3'), (0.4, 0.26, 'piasek2'), (0.2, 0.16, 'slad'), (0.0, 0.1, 'czern')]
        jj = [rr.uniform(0.88, 1.12) for _ in range(n)]
        g0 = gz(x, y) + 0.05
        rings = [[Vector((x + r * f * jj[i] * math.cos(2 * math.pi * i / n), y + r * f * jj[i] * math.sin(2 * math.pi * i / n),
                          g0 + z * r / 3.6 * (jj[i] ** 2 if z > 0.3 else 1))) for i in range(n)] for f, z, _ in prof]
        for a in range(len(prof) - 1):
            for i in range(n):
                j = (i + 1) % n
                if a == len(prof) - 2:
                    tri('czern', rings[a][i], rings[a][j], rings[a + 1][0])
                else:
                    quad(prof[a + 1][2], rings[a][i], rings[a][j], rings[a + 1][j], rings[a + 1][i])


# ember cracks: from the volcano's side through the ash to the towers' feet
CRACKS = [(((-51, -13), (-24, -17)), 1), (((-46, -20), (-41, -7)), 0), (((-43, 41), (-31, 36)), 1), (((52, 30), (36, 27)), 0),
          (((52, -34), (39, -36)), 1), (((-31, -53), (-13, -56)), 1), (((37, 4), (18.5, 2)), 1)]


def cracks():
    global G
    G = 'zar'
    for k, ((a, b), branch) in enumerate(CRACKS):
        rr = random.Random(90 + k)

        def jag(a, b, n, w):
            a, b = Vector(a), Vector(b)
            nr = Vector((-(b - a).y, (b - a).x)).normalized()
            return [tuple(a.lerp(b, i / n) + nr * (rr.uniform(-w, w) if 0 < i < n else 0)) for i in range(n + 1)]
        P = jag(a, b, 8 if (Vector(b) - Vector(a)).length > 16 else 6, 1.0)
        sets = [(P, 1.0)]
        if branch:
            q = Vector(P[3])
            d = (Vector(b) - Vector(a)).normalized()
            sets.append((jag(q, q + Matrix.Rotation(0.9, 2) @ d * 5.5, 4, 0.5), 0.7))
        for P, w in sets:
            G = 'zar'
            ribbon('czern', P, 2.4 * w, 0.13, 700 + k, 0.35, edge=0.04)
            ribbon('zar', P, 0.85 * w, 0.24, 710 + k, 0.45, edge=0.1)
            G = 'odlamki'
            for i in range(1, len(P) - 1, 2):                      # lifted crust along it
                x, y = P[i]
                s = rr.uniform(0.5, 0.95) * w
                o = rr.choice((-1, 1)) * (0.95 * w + s * 0.6)
                dd = (Vector(b) - Vector(a)).normalized()
                rock('bazalt3' if i % 2 else 'bazalt', (x - dd.y * o, y + dd.x * o, gz(x, y) + 0.12), (s * 1.3, s, 0.42), 800 + k * 9 + i, 8, 0.5)
        m = Vector(sets[0][0][3])
        if k in (0, 2, 4, 5, 6):
            LIGHTS.append(((m.x, m.y, 1.6), 260, (1.0, 0.42, 0.16)))


# ---------------------------------------------------------------- the landmark: the shed shell, whole, over the plaza
HUSK = (-6.6, 33.4, 0.0)
HUSK_RZ = 0.07


def plate(y0, w0, h0, y1, w1, h1, zb, m, th=0.45, n=8, a0=0.0, a1=math.pi, jag=0.0, seed=0, inner=True, innerm='wnetrze'):
    """An arched shell plate from y0 (front) to y1 (back): outside, dark inside, both rims. a0..a1: part of the arch."""
    rr = random.Random(seed)
    A = [a0 + (a1 - a0) * i / n for i in range(n + 1)]
    J = [rr.uniform(-jag, jag) for _ in A]

    def pt(y, w, h, a):
        k = 1.06 if abs(a - math.pi / 2) < 0.01 else 1.0      # a low keel
        return Vector((w * math.copysign(abs(math.cos(a)) ** 0.8, math.cos(a)), y, zb + h * k * max(0.0, math.sin(a)) ** 0.9))
    F = [pt(y0 + J[i], w0, h0, a) for i, a in enumerate(A)]
    B = [pt(y1 + J[i] * 0.5, w1, h1, a) for i, a in enumerate(A)]
    Fi = [pt(y0 + J[i], w0 - th, h0 - th, a) for i, a in enumerate(A)]
    Bi = [pt(y1 + J[i] * 0.5, w1 - th, h1 - th, a) for i, a in enumerate(A)]
    for i in range(n):
        am = (A[i] + A[i + 1]) / 2
        o_ = Vector((math.cos(am), 0, math.sin(am)))
        quad_to(m, F[i], F[i + 1], B[i + 1], B[i], o_)
        if inner:
            quad_to(innerm, Fi[i], Fi[i + 1], Bi[i + 1], Bi[i], -o_)
        quad_to('pancerz3', F[i], F[i + 1], Fi[i + 1], Fi[i], (0, -1, 0))
        quad_to('pancerz3', B[i], B[i + 1], Bi[i + 1], Bi[i], (0, 1, 0))
    for i, s in ((0, -1), (n, 1)):
        o_ = Vector((math.sin(A[i]) * -s * -1, 0, -abs(math.cos(A[i])) - 0.01)) if 0 < A[i] < math.pi else Vector((0, 0, -1))
        if 0 < A[i] < math.pi:
            o_ = Vector((-math.sin(A[i]) * s, 0, math.cos(A[i]) * s))
        quad_to('pancerz3', F[i], B[i], Bi[i], Fi[i], o_)


def tail_seg(a, b, r, m):
    a, b = Vector(a), Vector(b)
    d = b - a
    M = Matrix.Translation(a) @ d.to_track_quat('Z', 'X').to_matrix().to_4x4()
    L = d.length
    pts = [(r * f * (1.0 if i % 2 else 1.1) * math.cos(math.pi / 4 * i), r * f * (1.0 if i % 2 else 1.1) * math.sin(math.pi / 4 * i), L * t)
           for t, f in ((0.03, 0.8), (0.2, 1.0), (0.80, 1.16), (0.97, 0.94)) for i in range(8)]
    hull(m, pts, M)
    limb('staw', a - d * 0.1, a + d * 0.14, r * 0.7, r * 0.7, 7)
    dn = d.normalized()
    up = Vector((1, 0, 0)).cross(dn).normalized()        # outside of the curl
    if up.y < 0 and abs(dn.y) < 0.9 and dn.z > 0.3:
        up = -up
    for s in (-1, 1):                                       # two rows of blunt keel spines on the back
        for t in (0.42, 0.82):
            p = a + d * t + up * r * 0.92 + Vector((s * r * 0.5, 0, 0))
            limb('pancerz3', p, p + up * r * 0.5 + dn * r * 0.3, r * 0.22, 0.0, 4)


def leg(hip, knee, shin, tip, broken=False):
    hip, knee, shin, tip = (Vector(p) for p in (hip, knee, shin, tip))
    sweep('pancerz2', [hip, hip.lerp(knee, 0.45), hip.lerp(knee, 0.93)], [1.5, 2.15, 1.75], 6, 0.0)
    blob('staw', knee, (1.75, 1.75, 1.75), 7, 9)
    if broken:
        sweep('pancerz', [knee, knee.lerp(shin, 0.5)], [1.7, 1.45], 6, 0.0, (True, True))
        limb('wnetrze', knee.lerp(shin, 0.45), knee.lerp(shin, 0.505), 1.0, 1.0, 6)
        return
    sweep('pancerz', [knee.lerp(shin, 0.05), knee.lerp(shin, 0.4), shin], [1.6, 1.85, 1.1], 6, 0.0)
    limb('staw', shin.lerp(knee, 0.04), shin.lerp(tip, 0.06), 0.95, 0.95, 6)
    sweep('pancerz3', [shin.lerp(tip, 0.04), shin.lerp(tip, 0.5), tip], [1.0, 0.85, 0.12], 5, 0.0)
    limb('pancerz3', knee + Vector((0, 0, 1.2)), knee + (knee - hip).normalized() * 1.6 + Vector((0, 0, 2.6)), 0.55, 0.0, 4)


def finger(P, R, m, teeth, tn=3):
    """A curved pincer finger with a dark tip and blunt teeth on its inner side."""
    P = [Vector(p) for p in P]
    k = len(P) - 2
    sweep(m, P[:k + 1], R[:k + 1], 7, 0.0, (True, True), keel=0.1)
    sweep('zadlo', [P[k].lerp(P[k - 1], 0.12), P[k].lerp(P[k + 1], 0.5), P[k + 1]], [R[k] * 1.05 if not isinstance(R[k], tuple) else (R[k][0] * 1.05, R[k][1] * 1.05),
                                                       R[k + 1], 0.08], 6, 0.0)
    for i in range(1, k):
        for t in (0.1, 0.6)[: tn]:
            p = P[i].lerp(P[i + 1], t)
            r = max(R[i]) if isinstance(R[i], tuple) else R[i]
            limb('pancerz3', p, p + Vector(teeth).normalized() * r * 1.55, r * 0.34, 0.0, 4)


def claw(s, lift=0.0):
    """One great claw lying open on the sand: upper arm, forearm, a broad keeled palm and two curved fingers, the upper one
    raised."""
    sweep('pancerz2', [(s * 6.5, -12.5, 6.0), (s * 13.0, -10.6, 8.4), (s * 18.4, -9.0, 8.4)], [(1.8, 2.0), (2.6, 2.9), (2.2, 2.5)], 7, 0.0, keel=0.08)
    blob('staw', (s * 19.2, -9.4, 8.0), (2.5, 2.5, 2.5), 9, 11)
    limb('pancerz3', (s * 18.6, -8.6, 9.6), (s * 20.4, -6.6, 13.0), 0.8, 0.0, 4)
    sweep('pancerz', [(s * 19.6, -10.4, 7.6), (s * 21.4, -12.8, 6.4), (s * 21.8, -15.2, 5.2)], [(2.1, 2.4), (3.0, 3.1), (2.1, 2.2)], 7, 0.0, keel=0.08)
    blob('staw', (s * 21.8, -15.8, 4.9), (2.2, 2.0, 2.2), 9, 10)
    P = [(s * 22.0, -16.4, 4.6), (s * 22.4, -18.6, 4.6), (s * 21.8, -22.4, 4.5), (s * 20.0, -26.6, 4.3), (s * 18.2, -29.0, 4.2)]
    sweep(lambda i, j: 'pancerz' if j in (0, 1, 2, 3) else 'pancerz2', P, [(2.0, 2.2), (4.6, 3.9), (5.4, 4.6), (4.6, 4.0), (3.2, 2.9)], 8, 0.0, keel=0.05)
    # a dark-edged keel over the palm and knobs along its outer side
    sweep('pancerz3', [(s * 23.0, -17.6, 8.0), (s * 22.6, -22.0, 9.3), (s * 20.4, -27.0, 8.2)], [0.45, 0.8, 0.4], 5)
    for e in range(4):
        a = (0.15, 0.4, 0.65, 0.9)[e]
        p = Vector(P[1]).lerp(Vector(P[3]), a) + Vector((s * (4.9 - 0.8 * abs(a - 0.45)), 0.6 + 0.8 * a, 1.2))
        limb('pancerz3', p - Vector((s * 0.6, 0, 0)), p + Vector((s * 1.4, 0.2, 0.5)), 0.7, 0.0, 5)
    finger([(s * 20.6, -25.8, 6.2), (s * 21.4, -29.4, 9.8 + lift), (s * 20.0, -33.4, 11.9 + lift), (s * 16.4, -36.2, 11.6 + lift), (s * 12.0, -36.8, 8.6 + lift)],
           [(2.6, 2.3), (2.5, 2.2), (2.1, 1.9), (1.5, 1.4), 0.95], 'pancerz2', (-s * 0.6, 0.35, -0.75))
    finger([(s * 18.4, -26.4, 3.0), (s * 17.6, -30.4, 2.2), (s * 15.2, -33.6, 1.7), (s * 11.8, -35.2, 1.5), (s * 8.4, -34.9, 2.4)],
           [(2.2, 1.9), (1.9, 1.7), (1.5, 1.4), (1.1, 1.0), 0.65], 'pancerz', (s * 0.35, -0.5, 0.8))


def husk():
    global G
    with place(HUSK, rz=HUSK_RZ):
        G = 'wylinka_tulow'
        zb = 3.0

        def sec(y, w, zt, z0, g=0.7):
            h = zt - z0
            R = [(w * 0.80, z0), (w, z0 + h * 0.32), (w * 0.90, z0 + h * 0.66), (w * 0.56, z0 + h * 0.93), (w * 0.17, zt), (0, zt - g)]
            return [Vector((x, y, z)) for x, z in R] + [Vector((-x, y, z)) for x, z in reversed(R[:-1])]
        # the head shield: one broad wedge with a groove down the middle, its front sloping down to the face
        loft(lambda i, j: 'pancerz2' if j in (0, 9) or i == 0 else 'pancerz',
             [sec(-18.2, 5.0, 7.4, 3.6, 0.3), sec(-17.4, 6.6, 9.2, 3.0, 0.5), sec(-13.6, 8.9, 12.8, 2.4, 0.8), sec(-8.0, 10.4, 14.4, 2.0, 0.9), sec(-3.6, 11.2, 15.0, 2.0, 0.9)],
             capm='pancerz2')
        loft('staw', [sec(-4.0, 10.2, 14.0, 1.6, 0.0), sec(-2.4, 10.2, 13.8, 1.6, 0.0)])
        plate(-4.6, 11.0, 12.2, -3.0, 11.9, 12.9, 2.0, 'pancerz3', n=8, inner=False)        # the shield's thick back rim
        P = [(0.1, -14.2, 12.0, 0.12), (-0.5, -12.0, 13.0, 0.55), (0.35, -9.6, 13.8, 0.7), (-0.35, -6.8, 14.4, 1.0), (0.2, -3.8, 14.9, 1.35)]
        for (x0, y0, z0, w0), (x1, y1, z1, w1) in zip(P, P[1:]):       # the split it climbed out by, wider to the back
            quad_to('oczodol', (x0 - w0, y0, z0 + 0.1), (x0 + w0, y0, z0 + 0.1), (x1 + w1, y1, z1 + 0.1), (x1 - w1, y1, z1 + 0.1), (0, 0, 1))
        for s in (-1, 1):
            # great empty eyes; the clutch inside glows through them
            blob('oczodol', (s * 3.4, -15.9, 10.1), (2.1, 1.75, 1.8), 4, 14, (0.5, 0, 0))
            blob('zar', (s * 3.35, -17.3, 9.95), (0.72, 0.6, 0.72), 6, 14, (0.3, 0, 0))
            sweep('pancerz3', [(s * 1.0, -17.2, 10.6), (s * 3.2, -16.5, 12.2), (s * 6.0, -14.6, 12.4)], [(0.8, 0.6), (1.1, 0.7), (0.5, 0.4)], 5)
            for e in range(3):
                blob('oczodol', (s * (6.75 + e * 0.66), -16.9 + e * 1.7, 7.9 + e * 0.35), (0.75, 0.75, 0.68), 6, 12)
            # the two small jaws under the face
            sweep('pancerz2', [(s * 2.3, -16.5, 5.4), (s * 2.7, -20.2, 5.3), (s * 2.3, -22.0, 4.4)], [(1.7, 1.7), (2.0, 1.9), (1.3, 1.2)], 7)
            finger([(s * 3.0, -21.0, 4.7), (s * 3.1, -22.8, 3.9), (s * 2.6, -24.2, 2.7), (s * 1.6, -24.8, 1.7)], [0.9, 0.85, 0.65, 0.4], 'pancerz3', (-s, 0, -0.3), 0)
            finger([(s * 1.5, -21.2, 4.2), (s * 1.3, -22.6, 3.3), (s * 1.0, -23.4, 2.6), (s * 0.7, -23.8, 1.9)], [0.7, 0.6, 0.45, 0.3], 'pancerz3', (s, 0, 0), 0)
        # seven back plates over a dark hollow, each lapping over the next
        W = [(11.0, 11.6), (11.7, 12.3), (12.1, 12.6), (12.0, 12.2), (11.2, 11.3), (9.9, 9.9), (8.2, 8.3), (6.6, 6.8)]
        core = [[Vector((w * 0.93 * x, y, 0.6 + (h * 0.93 + zb - 0.6) * z)) for x, z in
                 ((0.8, 0), (1, 0.35), (0.86, 0.7), (0.5, 0.94), (0, 1.0), (-0.5, 0.94), (-0.86, 0.7), (-1, 0.35), (-0.8, 0))] for y, (w, h) in zip([-3 + 3.35 * i for i in range(8)], W)]
        loft('wnetrze', core)
        for i in range(7):
            y = -3.2 + i * 3.35
            (w, h), (w1, h1) = W[i], W[i + 1]
            args = (y, w - 0.5, h - 0.85, y + 3.7, w1 + 0.95, h1 + 0.95, zb)
            m = ('pancerz', 'pancerz2')[i % 2]
            if i in (1, 2):                                  # broken open on the right flank: the eggs inside show
                plate(*args, m, n=6, a0=math.pi * (0.40 if i == 1 else 0.46), a1=math.pi, jag=0.35, seed=10 + i)
                plate(*args, m, n=2, a0=0.0, a1=math.pi * 0.12, jag=0.2, seed=20 + i)
            else:
                plate(*args, m, n=8, jag=0.1, seed=10 + i, inner=False)
            for a in ((0.5,) if i in (1, 2) else (0.5, 0.27, 0.73)):       # blunt keels along the back
                c = Vector(((w1 + 0.5) * math.copysign(abs(math.cos(a * math.pi)) ** 0.8, 0.5 - a) if a != 0.5 else 0, y + 2.9, zb + (h1 + 0.4) * math.sin(a * math.pi) ** 0.9))
                o = Vector((math.cos(a * math.pi), 0, math.sin(a * math.pi)))
                limb('pancerz3', c - o * 0.4 - Vector((0, 1.3, 0)), c + o * 1.9 + Vector((0, 1.3, 0)), 1.05, 0.0, 4)
        for k, (a, y, r) in enumerate(((0.33, 1.4, 1.5), (0.26, 3.9, 1.8), (0.36, 5.0, 1.2), (0.20, 1.6, 1.2), (0.30, 6.6, 1.1))):
            w, h = 11.0, 11.6
            p = Vector((w * math.cos(a * math.pi) ** 0.8, y, zb + h * math.sin(a * math.pi) ** 0.9))
            blob('jajo_rdzen' if k % 2 == 0 else 'skorupa', p, (r * 0.8, r * 0.8, r), 430 + k, 12, (0, 0.6, 0))
        G = 'wylinka_nogi'
        for s in (-1, 1):
            for i, (hy, k, t) in enumerate((((-7), (17.0, -1.0, 18.0), (28.5, -4.5)), ((-1), (18.6, 5.5, 19.5), (30.5, 6.0)), ((5), (17.6, 11.8, 18.5), (28.5, 16.0)),
                                            ((11), (14.0, 18.0, 16.0), (22.5, 24.0)))):
                knee = Vector((s * k[0], k[1], k[2] - (0.8 if s < 0 else 0)))
                tip = Vector((s * t[0], t[1], -0.6))
                shin = knee.lerp(tip, 0.58) + Vector((s * 1.8, 0, 2.0))
                leg((s * 9.2, hy, 5.4), knee, shin, tip, broken=(i, s) == (2, -1))
        limb('pancerz', (-22.5, 9.5, 1.0), (-27.5, 13.0, 0.9), 1.4, 0.9, 6)        # the broken leg's end, dropped beside it
        limb('pancerz3', (-27.3, 12.9, 0.9), (-32.0, 14.5, 0.5), 0.8, 0.1, 5)
        G = 'wylinka_ogon'
        P = [(0, 18.5, 8.0), (0, 25.0, 12.0), (0.3, 29.3, 19.0), (0.6, 30.0, 27.5), (0.6, 26.8, 35.5), (0.3, 20.0, 40.6), (0, 12.0, 42.2)]
        for i in range(6):
            tail_seg(P[i], P[i + 1], (4.7, 4.5, 4.2, 4.0, 3.7, 3.4)[i], ('pancerz', 'pancerz2')[i % 2])
        limb('staw', (0, 12.6, 42.1), (0, 10.6, 41.9), 2.2, 2.2, 7)
        sweep('pancerz', [(0, 11.4, 42.0), (0, 9.0, 42.4), (0, 5.4, 41.6), (0, 2.4, 39.4), (0, 1.2, 37.4)], [2.4, 4.0, 4.4, 3.2, 1.9], 8, 0.0, keel=0.05)
        sweep('zadlo', [(0, 1.7, 38.2), (0, -0.2, 35.4), (0, -0.4, 32.0), (0, 1.2, 28.6)], [1.75, 1.45, 0.95, 0.06], 6, 0.0, up=(1, 0, 0))
        limb('pancerz3', (0, 4.2, 37.8), (0, 2.6, 34.6), 0.8, 0.0, 5)
        G = 'wylinka_kleszcze'
        claw(1)
        claw(-1, 0.9)
    G = 'zaspy'                                               # ash and sand blown against it
    ash_drift((HUSK[0] - 13.5, HUSK[1] + 5, 0), 12, 4.5, 4.4, HUSK_RZ + 1.65, 91, 'popiol2')
    ash_drift((HUSK[0] + 11.5, HUSK[1] + 12, 0), 9, 3.6, 3.4, HUSK_RZ + 1.75, 93, 'piasek')
    ash_drift((HUSK[0] + 1, HUSK[1] + 25, 0), 9, 6, 5.4, 0.2, 92, 'piasek2')
    for s in (-1, 1):                                         # the palms lie in the sand
        p = mtx(HUSK, (0, 0, HUSK_RZ)) @ Vector((s * 24.6, -21.0, 0))
        ash_drift((p.x, p.y, 0), 7, 2.4, 1.7, 1.45 + s * 0.1, 94 + s, 'piasek')


# ---------------------------------------------------------------- eggs
def egg(c, r, seed, kind, sunk=0.6, tilt=(0, 0, 0)):
    """One leathery egg, its foot in the sand. 'glow': a clear shell over an amber core; 'shell': a mottled closed one;
    'open': hatched, a jagged cup with its lid beside it."""
    rr = random.Random(seed)
    n = 7 if r > 1.1 else 5
    prof = [(-0.9, 0.5), (-0.2, 0.96), (0.45, 0.95), (1.05, 0.66), (1.42, 0.24)]
    M = mtx((c[0], c[1], c[2] + r * (1 - sunk)), tilt)
    a0 = rr.uniform(0, 1)

    def ring(z, q, jag=0.0):
        return [M @ Vector((q * r * math.cos(2 * math.pi * (i + a0) / n), q * r * math.sin(2 * math.pi * (i + a0) / n), (z + rr.uniform(-jag, jag)) * r)) for i in range(n)]
    if kind == 'glow':
        loft(('jajo', 'jajo2')[seed % 2], [ring(z, q) for z, q in prof], (False, True))
        blob('jajo_rdzen', tuple(M @ Vector((0, 0, 0.2 * r))), (r * 0.56, r * 0.56, r * 0.8), seed, 8, tilt)
    elif kind == 'shell':
        R = [ring(z, q) for z, q in prof]
        pick = [[rr.random() < 0.3 for _ in range(n)] for _ in range(4)]
        loft(lambda i, j: 'skorupa2' if pick[i][j] else 'skorupa', R, (False, True))
    else:
        R = [ring(-0.9, 0.5), ring(-0.2, 0.96), ring(0.42, 0.94, 0.28)]
        I = [ring(-0.35, 0.6), [p + (M @ Vector((0, 0, p2 * 0)) - M @ Vector()) for p, p2 in zip(R[2], [0] * n)]]
        o = sum(R[2], Vector()) / n
        I[1] = [o + (p - o) * 0.86 + Vector((0, 0, 0.02)) for p in R[2]]
        for a, b in zip(R, R[1:]):
            for i in range(n):
                j = (i + 1) % n
                quad('skorupa', a[i], a[j], b[j], b[i])
        for i in range(n):
            j = (i + 1) % n
            quad('skorupa2', R[2][i], R[2][j], I[1][j], I[1][i])
            quad('wnetrze', I[1][i], I[1][j], I[0][j], I[0][i])
            if 0 < i < n - 1:
                tri('wnetrze', I[0][0], I[0][i], I[0][i + 1])
        a = rr.uniform(0, 6.28)                               # the lid, tipped on the sand
        p = Vector((c[0] + r * 1.75 * math.cos(a), c[1] + r * 1.75 * math.sin(a), c[2] + 0.1))
        hull('skorupa2', [p + Vector((q * r * math.cos(b), q * r * math.sin(b), z * r)) for q, z in ((0.62, 0), (0.42, 0.34), (0.12, 0.46)) for b in [2 * math.pi * k / 6 for k in range(6)]])


def eggs(c, sizes, seed, spread=1.0, light=0):
    """A clutch: the big ones in the middle, small ones round them, on a low heap of dug sand; sizes: (radius, kind)."""
    rr = random.Random(seed)
    done = []
    R = 1.1 * math.sqrt(sum(r * r for r, _ in sizes)) * spread + 1.2
    g0 = gz(*c)
    n = 14
    ed = [rr.uniform(0.86, 1.16) for _ in range(n)]
    rows = [[Vector((c[0] + R * f * ed[i] * math.cos(2 * math.pi * i / n), c[1] + R * f * ed[i] * math.sin(2 * math.pi * i / n), g0 + z)) for i in range(n)]
            for f, z in ((1.5, -0.5), (1.12, 0.35), (0.6, 0.6))]
    for a, b in zip(rows, rows[1:]):
        for i in range(n):
            quad('piasek2', a[i], a[(i + 1) % n], b[(i + 1) % n], b[i])
    for i in range(n):
        tri('piasek2', rows[2][i], rows[2][(i + 1) % n], Vector((c[0], c[1], g0 + 0.65)))
    for k, (r, kind) in enumerate(sizes):
        best = None
        for q in range(400):
            a, d = rr.uniform(0, 6.28), 0 if k == 0 else rr.uniform(0.1, 1.1) * R
            x, y = c[0] + d * math.cos(a), c[1] + d * math.sin(a)
            if all(math.hypot(x - o[0], y - o[1]) > 0.93 * (r + o[2]) for o in done) and (best is None or d < best[2]):
                best = (x, y, d)
        if not best:
            continue
        x, y, d = best
        done.append((x, y, r))
        z = g0 + (0.55 if d < R * 0.8 else 0.3)
        o = Vector((y - c[1], x - c[0])) / max(R, 1)
        egg((x, y, z), r, seed + k, kind, rr.uniform(0.45, 0.8), (-0.32 * o.x + rr.uniform(-0.1, 0.1), 0.32 * o.y + rr.uniform(-0.1, 0.1), 0))
    if light:
        LIGHTS.append(((c[0] * 0.95, c[1] * 0.95, 6.0), light * 0.62, (1.0, 0.58, 0.24)))


g_, s_, o_ = 'glow', 'shell', 'open'
CLUTCHES = [('jaja', (-17.5, 9.0), [(2.1, g_), (1.5, s_), (1.7, s_), (1.3, g_), (0.9, s_), (1.4, o_), (0.8, g_), (0.7, s_), (1.0, s_)], 401, 900),
            ('jaja', (33.5, 24), [(2.0, s_), (1.6, g_), (1.4, s_), (1.5, o_), (1.0, g_), (0.8, s_), (0.7, g_)], 402, 700),
            ('jaja', (-42, -14), [(1.9, g_), (1.4, s_), (1.5, o_), (1.1, g_), (0.8, s_), (0.7, s_)], 403, 600),
            ('jaja2', (-24.5, -50), [(1.4, s_), (1.1, g_), (0.8, s_), (1.0, o_), (0.6, g_)], 404, 380),
            ('jaja2', (42, -28), [(1.7, g_), (1.3, s_), (1.2, o_), (0.9, g_), (0.7, s_)], 406, 420),
            ('jaja2', (-36, 38), [(1.9, s_), (1.5, g_), (1.2, s_)], 407, 500)]


def nests():
    global G
    for g, c, sizes, seed, li in CLUTCHES:
        G = g
        eggs(c, sizes, seed, 1.0, li)


# ---------------------------------------------------------------- those who live here: a pincer or a tail out of a burrow
def frame(p, nor):
    """Local frame at p: -Y out of the wall, Z up."""
    y = -Vector((nor[0], nor[1], 0)).normalized()
    x = y.cross(Vector((0, 0, 1)))
    return Matrix.Translation(Vector(p)) @ Matrix(((x.x, y.x, 0), (x.y, y.y, 0), (x.z, y.z, 1))).to_4x4()


def peek(b, s, what):
    global XF
    c, nor, ru, rv = b[0], b[1], b[2], b[3]
    old = XF
    XF = XF @ frame(c - Vector((0, 0, rv * 0.35)), nor) @ Matrix.Scale(s, 4)
    if what == 'tail':
        P = [(0, 2.4, 0.2), (0.1, 0.2, 0.5), (0.1, -1.7, 1.5), (0, -2.6, 3.1), (0, -2.3, 4.7)]
        for i in range(4):
            tail_bit(P[i], P[i + 1], 0.8 - 0.07 * i, ('skor', 'skor2')[i % 2])
        sweep('zadlo', [(0, -2.3, 4.6), (0, -3.1, 5.4), (0, -4.1, 5.1), (0, -4.6, 3.8)], [0.5, 0.66, 0.4, 0.03], 5, 0.0)
    else:
        for q in ((-1, 1) if what == 'two' else (1,)):
            sweep('skor2', [(q * 0.9, 2.2, 0.2), (q * 1.3, -0.4, 0.5), (q * 1.2, -1.4, 0.4)], [0.42, 0.55, 0.45], 5)
            sweep('skor', [(q * 1.2, -1.3, 0.4), (q * 1.35, -2.4, 0.45), (q * 1.1, -3.5, 0.4)], [(0.5, 0.45), (1.05, 0.8), (0.7, 0.55)], 6, 0.0, keel=0.06)
            sweep('skor2', [(q * 1.55, -3.2, 0.6), (q * 1.5, -4.3, 0.9), (q * 0.9, -5.2, 0.6)], [0.42, 0.34, 0.04], 4)
            sweep('zadlo', [(q * 0.75, -3.2, 0.2), (q * 0.45, -4.0, 0.15), (q * 0.3, -4.8, 0.15)], [0.34, 0.24, 0.04], 4)
        for q in (-1, 1):
            blob('zar', (q * 0.42, 0.9, 0.95), (0.2, 0.2, 0.17), 3, 7)
    XF = old


def tail_bit(a, b, r, m):
    a, b = Vector(a), Vector(b)
    sweep(m, [a.lerp(b, 0.0), a.lerp(b, 0.7), a.lerp(b, 1.03)], [r * 0.8, r * 1.1, r * 0.8], 5, 0.0)


def dwellers():
    global G
    G = 'lokatorzy'
    n = 0
    for key, what, lo, hi, big in (('e', 'two', 5, 34, 1.0), ('w', 'tail', 4, 30, 1.0), ('gw', 'one', 4, 22, 0.9), ('ge', 'tail', 4, 20, 0.9), ('se', 'two', 3, 30, 0.9)):
        near = [b for b in HOLES[key] if b[0].z > lo and b[0].z < hi and min(b[2], b[3]) > 0.7]
        if not near:
            continue
        b = max(near, key=lambda q: min(q[2], q[3]) - 0.04 * q[0].z)
        s = min(2.4 if key == 'e' else 1.6, min(b[2] / 1.6, b[3] / 1.05)) * big
        peek(b, s, what)
        n += 1
        print('  DWELLER', key, what, [round(v, 1) for v in b[0]], round(s, 2))


def scorp(x, y, rz, s, tail=True):
    """A shed shell of a common scorpion, dry and flat."""
    with place((x, y, gz(x, y) + 0.05), rz=rz), scaled(s):
        for i, (w, h) in enumerate(((1.0, 0.8), (1.3, 1.0), (1.35, 1.05), (1.2, 0.95), (0.9, 0.75))):
            hull(('pancerz', 'pancerz2')[i % 2], [(w * a, -2.0 + i * 0.85 + b * (0.5 if b > 0 else 0.42), z * (1 if b > 0 else 0.9)) for a, z in ((-1, 0.1), (-0.7, h * 0.8), (0, h), (0.7, h * 0.8), (1, 0.1)) for b in (-1, 1)])
        P = [(0, 1.8, 0.5), (0.1, 3.0, 1.1), (0.2, 3.6, 2.2), (0.1, 3.2, 3.4), (0, 2.2, 3.9)] if tail else [(0, 1.8, 0.4), (0.3, 3.0, 0.4), (0.9, 4.1, 0.35), (1.8, 4.8, 0.35), (2.8, 5.0, 0.3)]
        for k in range(4):
            limb(('pancerz2', 'pancerz')[k % 2], P[k], P[k + 1], 0.44, 0.38, 6)
        d = Vector((0, -1.0, -0.7)) if tail else Vector((1.0, -0.4, 0))
        limb('zadlo', P[4], Vector(P[4]) + d, 0.42, 0.0, 5)
        for q in (-1, 1):
            limb('oczodol', (q * 0.35, -2.35, 0.62), (q * 0.37, -2.52, 0.66), 0.17, 0.12, 5)
            limb('pancerz2', (q * 0.7, -2.1, 0.5), (q * 2.0, -3.0, 0.6), 0.26, 0.34, 5)
            hull('pancerz', [(q * (2.05 + a), -3.7 + b, z) for a, b in ((-0.4, 0.8), (0.35, 0.9), (0.65, 0.1), (-0.5, 0), (-0.35, -0.7), (0.5, -0.7)) for z in (0.15, 0.95)])
            sweep('pancerz2', [(q * 2.4, -4.3, 0.6), (q * 2.35, -5.2, 0.6), (q * 1.75, -6.0, 0.5)], [0.3, 0.26, 0.03], 4)
            sweep('pancerz3', [(q * 1.8, -4.3, 0.5), (q * 1.5, -5.0, 0.45), (q * 1.25, -5.6, 0.4)], [0.24, 0.18, 0.03], 4)
            for i in range(3):
                limb('pancerz3', (q * 1.0, -1.2 + i * 1.0, 0.6), (q * 2.5, -1.6 + i * 1.4, 1.25), 0.15, 0.15, 3)
                limb('pancerz3', (q * 2.5, -1.6 + i * 1.4, 1.3), (q * 3.4, -1.7 + i * 1.6, 0.0), 0.16, 0.0, 3)


ARENA = [(-88, 1.0, 0), (-66, 1.35, 1), (-44, 1.1, 0), (22, 1.0, 1), (72, 1.3, 0), (92, 1.0, 1), (113, 1.2, 0), (-22, 0.9, 1)]


def arena():
    """The Elite's circle: moulted back plates stood in the thrown-up sand like a broken fence, ribs between them, its own
    last moult watching from the east."""
    global G
    G = 'arena'
    rr = random.Random(44)
    for k, (a, s, m) in enumerate(ARENA):
        a = math.radians(a)
        r = 18.4
        x, y = ELITE[0] + r * math.cos(a), ELITE[1] + r * math.sin(a)
        # the plate's arch stands upright, hollow side in, leaning out
        old = XF
        with place((x, y, gz(x, y) - 1.0), rz=a + math.pi / 2, rx=math.pi / 2 + 0.22 + 0.1 * (k % 3)):
            with scaled(s):
                plate(-0.5, 2.9, 1.7, 3.0, 2.5, 1.5, 0.0, ('pancerz', 'pancerz2')[m], 0.26, 4, jag=0.12, seed=30 + k, innerm='pancerz2')
                plate(2.5, 2.2, 1.15, 5.4 + (k % 2) * 0.7, 1.15, 0.6, 0.0, ('pancerz2', 'pancerz')[m], 0.22, 4, jag=0.6, seed=50 + k, innerm='pancerz3')
        assert XF == old
    for k, a in enumerate((-77, -55, -33, 82, 103, 125, 33, -10)):
        a = math.radians(a)
        x, y = ELITE[0] + 18.8 * math.cos(a), ELITE[1] + 18.8 * math.sin(a)
        o = Vector((math.cos(a), math.sin(a), 0))
        h = rr.uniform(2.6, 4.4)
        p = Vector((x, y, gz(x, y) - 0.4))
        sweep('kosc2', [p, p + o * 0.9 + Vector((0, 0, h * 0.5)), p + o * 0.3 + Vector((0, 0, h)), p - o * 1.2 + Vector((0, 0, h * 1.25))], [0.42, 0.38, 0.28, 0.05], 5, up=(-o.y, o.x, 0))
    scorp(45.2, -11.5, -0.45, 1.65)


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
    wheel((19.5, -51.5, 0.9), 2.6, (0.34, 0.1, 0.4), spokes=7, broken=2)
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
    """The travellers' warning: a leaning slab, a scorpion carved on it in low relief and nothing else."""
    global G
    G = 'znak'
    with place((-16.5, -60.5, -1.0), rz=0.32, ry=0.15, rx=-0.10):
        hull('glaz', [(sx * w, sy * t, z) for z, w, t in ((0, 3.5, 1.3), (7.0, 3.3, 1.15), (10.6, 2.6, 1.0)) for sx in (-1, 1) for sy in (-1, 1)] + [(-1.2, 0.2, 12.6), (0.9, -0.2, 12.9), (1.8, 0.1, 11.6)])
        hull('glaz2', [(sx * w, sy * t, z) for z, w, t in ((0, 4.3, 2.1), (1.7, 3.9, 1.8)) for sx in (-1, 1) for sy in (-1, 1)])
        M = Matrix.Translation(Vector((0, -1.2, 6.6))) @ Matrix.Rotation(-0.045, 4, 'X')
        hull('glaz2', [(w * sx, y, z) for z, w in ((-4.0, 2.3), (-3.2, 2.7), (3.0, 2.45), (4.3, 1.4)) for sx in (-1, 1) for y in (-0.1, 0.35)], M)     # the smoothed field

        def bar(P, r):
            for (a, b_) in zip(P, P[1:]):
                a, b_ = Vector((a[0], 0, a[1])), Vector((b_[0], 0, b_[1]))
                d = (b_ - a).normalized()
                q = Vector((-d.z, 0, d.x)) * r
                a, b_ = a - d * r * 0.4, b_ + d * r * 0.4
                hull('glaz3', [p + w * k + Vector((0, y, 0)) for p in (a, b_) for k, y in ((1, 0.0), (-1, 0.0), (0.55, -0.32), (-0.55, -0.32)) for w in (q,)], M)

        def lump(x, z, rx, rz_):
            hull('glaz3', [(x + rx * k * math.cos(t), y, z + rz_ * k * math.sin(t)) for k, y in ((1, 0.0), (0.62, -0.42)) for t in [2 * math.pi * i / 8 for i in range(8)]], M)
        lump(0, -1.3, 0.72, 0.62)
        for i, (z, w) in enumerate(((-0.5, 0.8), (0.2, 0.74), (0.85, 0.6))):
            lump(0, z, w, 0.42)
        bar([(0, 1.3), (-0.15, 2.0), (0.15, 2.8), (0.85, 3.1), (1.35, 2.6), (1.1, 2.05)], 0.27)
        for q in (-1, 1):
            bar([(q * 0.5, -1.6), (q * 1.35, -1.75), (q * 1.55, -2.5)], 0.2)
            lump(q * 1.5, -2.75, 0.42, 0.5)
            bar([(q * 1.75, -3.0), (q * 1.45, -3.65)], 0.14)
            bar([(q * 1.25, -3.0), (q * 1.0, -3.5)], 0.12)
            for i in range(4):
                z = -1.1 + i * 0.55
                bar([(q * 0.6, z), (q * 1.45, z + 0.35), (q * 2.05, z - 0.35 + i * 0.12)], 0.12)
    ash_drift((-18, -59.2, 0), 5, 2.2, 1.7, 0.4, 97, 'piasek')
    for k, (x, y, s) in enumerate(((-12.6, -62.4, 0.9), (-20.8, -62, 1.2), (-12.2, -57.4, 0.6))):
        rock('glaz2', (x, y, 0.2), (s, s, s * 0.7), 520 + k, 9)


def bones():
    global G
    G = 'kosci'
    # a pack beast's old ribcage, clean and half in the sand
    with place((-33, -24, 0), rz=0.9):
        for i in range(8):
            x = -4.9 + i * 1.4
            r = 2.9 - 0.18 * abs(i - 3) ** 1.3
            box('kosc2', (x, 0, r * 1.5 - 0.25), (1.0, 0.6, 0.55), (0, 0.1 * (i % 3 - 1), 0))
            for s in (-1, 1):
                if (i, s) in ((5, 1), (6, 1), (1, -1)):
                    continue
                q = [(x, s * r * a, r * b) for a, b in ((0.1, 1.45), (0.75, 1.15), (1.0, 0.5), (0.82, -0.25))]
                for k in range(3):
                    limb('kosc', q[k], q[k + 1], 0.29 - 0.03 * k, 0.26 - 0.05 * k, 4)
    skull((-27.5, -30.5, 0.2), 1.5, 2.2, True, 1, 0.12)
    skull((38.5, 0.8, 0.3), 1.35, -1.9, True, 2, 0.1)
    skull((13.5, -55, 0.1), 0.9, -1.0, False, 3, 0.0)
    rr = random.Random(77)
    for k, (x, y) in enumerate(((12, -20), (34, -19), (-39, -4), (-33, 16), (17, -24), (-20, -43))):
        a = rr.uniform(0, 6.28)
        L = rr.uniform(1.2, 2.2)
        d = Vector((math.cos(a) * L, math.sin(a) * L, 0))
        p = Vector((x, y, 0))
        z = max(gz(*(p + d * e).xy) for e in (-1, 0, 1)) + 0.22
        p.z = z
        limb('kosc', p - d, p + d, 0.24, 0.22, 5)
        for e in (-1, 1):
            blob('kosc2', p + d * e, (0.42, 0.42, 0.34), k, 7)
    G = 'krzaki'
    for k, (x, y, s) in enumerate(((-22, -55, 1.2), (30, -52, 1.2), (-48, 2, 1.3), (37, 31, 1.2), (-47, -31, 1.1))):
        thorn_bush((x, y, 0), s, 600 + k)


def litter():
    global G
    G = 'wylinki_male'
    for x, y, rz, s in ((-35, 4, 2.4, 1.2),):
        scorp(x, y, rz, s)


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
    SHEETS.clear()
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
    """The plaza, the Elite's circle, the way in and the way between the claws are free."""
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

    def top(x, y):
        h = bv.ray_cast(Vector((x, y, 9)), Vector((0, 0, -1)), 9.5)
        return (h[0].z, tag[h[2]]) if h[0] is not None else (0, '')
    for name, cx, cy in (('PLAZA', -2, -38.5), ('ELITE', *ELITE), ('COURT before the face', -5, 1)):
        near = min((math.hypot(i / 2, j / 2), top(cx + i / 2, cy + j / 2), cx + i / 2, cy + j / 2) for i in range(-60, 61) for j in range(-60, 61) if top(cx + i / 2, cy + j / 2)[0] > 1.5)
        print(name, 'free to', near)
    for y in range(-70, 10, 5):
        l = next((x for x in range(0, 60) if top(-x, y)[0] > 1.5), 60)
        r = next((x for x in range(0, 60) if top(x, y)[0] > 1.5), 60)
        print('  WAY y', y, -l, r)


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
    sc.render.threads = 2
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
    cracks()
    husk()
    nests()
    dwellers()
    arena()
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
    for o in objs:
        q = [o.matrix_world @ v.co for v in o.data.vertices]
        print('   ', o.name, [round(f(v[i] for v in q)) for f in (min, max) for i in (0, 1)])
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
