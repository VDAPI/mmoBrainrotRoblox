"""Strażnicy Popielnych Schodów (swiat.posagi-schodow): the pass Spalone Pustkowia -> Lodowe Szczyty (lvl 70).

Two colossal guardian statues carved from dark basalt flank the foot of a rock-cut switchback stair: the axe guardian
(bearded, winged helm, both hands on the pommel of a great axe planted head-down) and the shield guardian (fin-crested
helm, heater shield on the left arm, spear upright in the right hand). Invented heraldry: two peaks over a flame (the
way from the burnt lands up to the ice). Ash drifts pile at their feet, frost and snow creep over the upper parts.
Between them a carved portal (18 studs clear) opens on cut steps that climb a slot in the cliff and switch back along
a ledge with a parapet.

Units: 1 Blender unit = 1 stud. Blender Z up, the GLB is Y up. Players come from the Wastes at -Y and climb toward +Y.
Three independent sets, each an empty with one mesh per material (named <set>__<material>):
  posag_topor   axe guardian, origin = plinth bottom centre, placed at (-18, -4, 0), turned 8 deg toward the road
  posag_tarcza  shield guardian, origin = plinth bottom centre, placed at (18, -4, 0), turned -8 deg
  schody_brama  forecourt, portal, steps, cut rock, parapets; origin = road centre at the foot of the first step

    /tmp/bpyenv/bin/python build.py [--ver v01] [--no-render] [--samples 32] [--shots 123]

Writes <ver>.glb and <ver>_1.png (approach from below), <ver>_2.png (3/4), <ver>_3.png (player height at the
gateway with a 5-stud figure) next to this file. Cliffs, ash plain, far peaks and the figure are render-only.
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
VER = arg('--ver', 'v01')
SAMPLES = int(arg('--samples', '32'))
RENDER = '--no-render' not in argv

PAL = {
    'bazalt': '#343A46', 'bazalt2': '#1E222A', 'bazalt_j': '#535B68', 'twarz': '#4A525F',
    'schod': '#565A62', 'skala': '#3B404A', 'skala2': '#30343C',
    'popiol': '#8D8881', 'popiol2': '#6F6A64', 'szron': '#AFC2D6', 'snieg': '#DCE5F0', 'lod': '#8DB8DA',
    'braz': '#6E5A3A', 'metal': '#1E1E22', 'ogien': '#FFB35C', 'plomien': '#FF7A1F', 'zar': '#FF5A1A',
}
EMIT = {'ogien': 1.6, 'plomien': 0.9, 'zar': 1.2}
ROUGH = {'metal': 0.45, 'braz': 0.5, 'lod': 0.25, 'szron': 0.6, 'snieg': 0.75}
CTX = {'c_ash': '#6A655F', 'c_ash2': '#57524D', 'c_rock': '#3D424C', 'c_rock2': '#323740', 'c_snow': '#DCE5F0',
       'c_snow2': '#A9B6CC', 'c_far': '#3A4660', 'c_burnt': '#1F1B19', 'c_man': '#3C4560'}

SETS = {  # name: (location, z rotation deg)
    'posag_topor': ((-18.0, -4.0, 0.0), 8.0),
    'posag_tarcza': ((18.0, -4.0, 0.0), -8.0),
    'schody_brama': ((0.0, 0.0, 0.0), 0.0),
}


def lin(h):
    h = h.lstrip('#')
    out = []
    for i in (0, 2, 4):
        c = int(h[i:i + 2], 16) / 255
        out.append(c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4)
    return out


# ---------------------------------------------------------------- geometry store: one bmesh per (set, material)
STORES = {k: {} for k in SETS}
CTXBM = {}
CUR = STORES['schody_brama']
LIGHTS = {k: [] for k in SETS}   # local (pos, watts, range)


def use(name):
    global CUR
    CUR = STORES[name] if name in STORES else CTXBM


def bm(m):
    if m not in CUR:
        CUR[m] = bmesh.new()
    return CUR[m]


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


def box(m, c, s, rot=(0, 0, 0)):
    hx, hy, hz = s[0] / 2, s[1] / 2, s[2] / 2
    v = [(-hx, -hy, -hz), (hx, -hy, -hz), (hx, hy, -hz), (-hx, hy, -hz),
         (-hx, -hy, hz), (hx, -hy, hz), (hx, hy, hz), (-hx, hy, hz)]
    M = mtx(c, rot)
    b = bm(m)
    vs = [b.verts.new(M @ Vector(p)) for p in v]
    for f in CUBE_F:
        b.faces.new([vs[i] for i in f])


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


def jbox(m, x0, x1, y0, y1, z0, z1, j, seed, top_j=None):
    """A box with every corner jittered by up to j: cut rock / weathered stone."""
    rr = random.Random(seed)
    tj = j if top_j is None else top_j
    pts = []
    for x in (x0, x1):
        for y in (y0, y1):
            for z in (z0, z1):
                jj = tj if z == z1 else j
                pts.append((x + rr.uniform(-jj, jj), y + rr.uniform(-jj, jj), z + rr.uniform(-jj, jj) * 0.6))
    hull(m, pts)


def ring(c, rx, ry, n, rot=0.0):
    return [(c[0] + rx * math.cos(rot + 2 * math.pi * (i + 0.5) / n), c[1] + ry * math.sin(rot + 2 * math.pi * (i + 0.5) / n), c[2])
            for i in range(n)]


def limb(m, a, b_, r1, r2, n=6):
    """A tapered n-sided limb segment from a to b."""
    a, b_ = Vector(a), Vector(b_)
    d = b_ - a
    q = d.to_track_quat('Z', 'Y')
    M = Matrix.Translation(a) @ q.to_matrix().to_4x4()
    pts = [(r1 * math.cos(2 * math.pi * i / n), r1 * math.sin(2 * math.pi * i / n), 0) for i in range(n)]
    pts += [(r2 * math.cos(2 * math.pi * i / n), r2 * math.sin(2 * math.pi * i / n), d.length) for i in range(n)]
    hull(m, pts, M)


def beam(m, a, b_, t, w=None):
    a, b_ = Vector(a), Vector(b_)
    d = b_ - a
    w = w or t
    q = d.to_track_quat('Z', 'Y')
    M = Matrix.Translation((a + b_) / 2) @ q.to_matrix().to_4x4()
    pts = [(sx * w / 2, sy * t / 2, sz * d.length / 2) for sx in (-1, 1) for sy in (-1, 1) for sz in (-1, 1)]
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


def rock(m, c, s, seed, n=13, flat=0.0, spin=True):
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
    hull(m, pts, mtx(c, (0, 0, rr.uniform(0, 6.28) if spin else 0)))


def drift(m, c, sx, sy, h, seed, n=11):
    """A low mound (ash or snow) sitting on z = c[2]: flat bottom, soft top."""
    rr = random.Random(seed)
    pts = ring((c[0], c[1], c[2] - 0.05), sx, sy, 9, rr.uniform(0, 6))
    for _ in range(n):
        a = rr.uniform(0, 2 * math.pi)
        k = rr.uniform(0.2, 0.8)
        pts.append((c[0] + sx * k * math.cos(a), c[1] + sy * k * math.sin(a), c[2] + h * (1 - k * k) * rr.uniform(0.8, 1.0)))
    hull(m, pts)


class Xf:
    """Applies M to everything built inside the block (new verts are appended at the end of each bmesh)."""

    def __init__(self, M):
        self.M = M

    def __enter__(self):
        self.n = {m: len(b.verts) for m, b in CUR.items()}

    def __exit__(self, *a):
        for m, b in CUR.items():
            b.verts.ensure_lookup_table()
            vs = list(b.verts[self.n.get(m, 0):])
            if vs:
                bmesh.ops.transform(b, matrix=self.M, verts=vs)


HEAD_K = 1.3
HEAD_M = Matrix.Translation((0, -0.4, 34.6)) @ Matrix.Scale(HEAD_K, 4) @ Matrix.Translation((0, 0.4, -34.6))
STATUE_K = 1.06


def icicle(c, length, r=0.28):
    cyl('lod', c, r, length, 5, 0.0, rot=(math.pi, 0, 0))


def frost(c, s, seed):
    """A thin flattened frost crust."""
    rock('szron', c, s, seed, 10)


# ---------------------------------------------------------------- heraldry: two peaks over a flame
PEAKS = [(-1.0, -0.25), (-0.5, 0.85), (-0.18, 0.4), (0.32, 1.1), (1.0, -0.25)]
FLAME = [(0.0, -0.32), (0.3, -0.66), (0.2, -1.0), (0.0, -1.1), (-0.2, -1.0), (-0.3, -0.66)]


def emblem(c, size, face_rot, depth=0.3, peak='braz', flame='braz'):
    M = mtx(c, face_rot) @ Matrix.Scale(size, 4)
    prism(peak, PEAKS, depth / size, M)
    prism(flame, FLAME, depth / size, M)


# ---------------------------------------------------------------- the guardians (local: plinth bottom centre, face -Y)
Z0 = 5.6   # plinth top = soles


def plinth(seed):
    rr = random.Random(seed)
    jbox('bazalt2', -7.6, 7.6, -7.6, 7.6, -0.6, 1.6, 0.25, seed)
    boxr('bazalt', -6.6, 6.6, -6.6, 6.6, 1.6, 4.6)
    hull('bazalt_j', [(sx * 6.7, sy * 6.7, 4.5) for sx in (-1, 1) for sy in (-1, 1)] +
         [(sx * 7.2, sy * 7.2, 5.1) for sx in (-1, 1) for sy in (-1, 1)] +
         [(sx * 7.0, sy * 7.0, Z0) for sx in (-1, 1) for sy in (-1, 1)])
    # front panel: sunk frame + emblem + a broken corner
    boxr('bazalt2', -4.6, 4.6, -6.75, -6.5, 2.0, 4.2)
    emblem((0, -6.85, 3.1), 1.15, (0, 0, 0), depth=0.35)
    for sx in (-1, 1):   # corner pilasters
        boxr('bazalt_j', sx * 6.9 - 0.7, sx * 6.9 + 0.7, -6.9 - 0.1, -5.5, 1.6, 4.6)
    # cracks
    beam('bazalt2', (5.8, -6.65, 4.4), (4.6, -6.65, 2.2), 0.18, 0.22)
    beam('bazalt2', (-6.65, -2.0, 4.3), (-6.65, 1.5, 2.6), 0.18, 0.22)
    # ash: drifts against the base, a skin on the plinth top around the feet
    for k, (x, y, sx, sy, h) in enumerate(((-6.5, -8.6, 5.0, 3.2, 1.7), (3.5, -9.0, 5.5, 3.0, 1.3), (8.6, -4.0, 3.0, 5.0, 1.5),
                                           (-8.8, 1.0, 3.2, 6.0, 1.9), (8.4, 4.5, 3.0, 4.5, 1.2), (0.0, 8.6, 6.0, 2.6, 1.0))):
        drift('popiol' if k % 2 == 0 else 'popiol2', (x, y, 0), sx, sy, h, seed + k)
    drift('popiol', (-3.0, -4.0, Z0), 3.4, 2.2, 0.55, seed + 20)
    drift('popiol2', (4.2, -3.2, Z0), 2.4, 3.0, 0.45, seed + 21)
    drift('popiol', (5.4, -6.6, Z0), 1.8, 0.7, 0.35, seed + 22)
    # rubble from the weathered statue, half sunk in the ash
    for k in range(5):
        a = rr.uniform(-2.4, 0.4)
        rock('bazalt' if k % 2 else 'bazalt_j', (math.cos(a) * 9.6, math.sin(a) * 9.0 - 2, 0.3), (0.9, 0.8, 0.7), seed + 40 + k, 9)


def legs():
    for sx in (-1, 1):
        x = sx * 2.9
        hull('bazalt', [(x - 1.5, -3.7, Z0), (x + 1.5, -3.7, Z0), (x - 1.5, 1.4, Z0), (x + 1.5, 1.4, Z0),
                        (x - 1.2, -3.2, Z0 + 0.9), (x + 1.2, -3.2, Z0 + 0.9), (x - 1.3, -1.6, Z0 + 2.0),
                        (x + 1.3, -1.6, Z0 + 2.0), (x - 1.3, 1.2, Z0 + 2.1), (x + 1.3, 1.2, Z0 + 2.1)])
        boxr('bazalt_j', x - 1.45, x + 1.45, -2.6, -2.1, Z0 + 0.3, Z0 + 1.4)   # sabaton lame
        hull('bazalt', [(x + a * 1.35, y * 1.45 - 0.3, Z0 + 1.9) for a in (-1, 1) for y in (-1, 1)] +
             [(x + a * 1.7, y * 1.8 - 0.4, 15.2) for a in (-1, 1) for y in (-1, 1)])
        beam('bazalt_j', (x, -2.25, Z0 + 2.4), (x, -2.25, 14.6), 0.5, 0.9)    # greave ridge
        hull('bazalt_j', [(x - 1.8, -1.0, 14.4), (x + 1.8, -1.0, 14.4), (x - 1.6, -2.6, 15.0), (x + 1.6, -2.6, 15.0),
                          (x - 1.5, -2.7, 16.6), (x + 1.5, -2.7, 16.6), (x - 1.8, -0.6, 17.3), (x + 1.8, -0.6, 17.3),
                          (x, -3.0, 15.8)])
        hull('bazalt2', [(x + a * 1.9, y * 1.9 - 0.3, 15.5) for a in (-1, 1) for y in (-1, 1)] +
             [(x * 0.8 + a * 2.3, y * 2.2, 22.5) for a in (-1, 1) for y in (-1, 1)])


def torso(seed, beard):
    # skirt core and hanging tassets
    hull('bazalt2', [(a * 4.5, y * 3.0 + 0.3, 23.6) for a in (-1, 1) for y in (-1, 1)] +
         [(a * 5.3, y * 3.6 + 0.3, 17.6) for a in (-1, 1) for y in (-1, 1)])
    for k, x in enumerate((-3.6, -1.2, 1.2, 3.6)):
        tilt = 0.12 + abs(x) * 0.02
        box('bazalt', (x * 1.07, -3.55 - 0.35, 20.3), (2.25, 0.6, 6.4), (tilt, 0, -x * 0.03))
        box('bazalt_j', (x * 1.07, -3.95 - 0.35, 17.55), (2.3, 0.7, 0.7), (tilt, 0, -x * 0.03))
    for sx in (-1, 1):
        box('bazalt', (sx * 5.35, 0.3, 20.3), (0.6, 6.2, 6.3), (0, -sx * 0.14, 0))
        box('bazalt_j', (sx * 5.75, 0.3, 17.6), (0.7, 6.3, 0.7), (0, -sx * 0.14, 0))
    boxr('bazalt_j', -4.8, 4.8, -3.3, 3.8, 23.1, 24.6)    # belt
    boxr('braz', -1.0, 1.0, -3.55, -3.1, 23.0, 24.7)
    # cuirass
    hull('bazalt', [(a * 4.3, y, 24.4) for a in (-1, 1) for y in (-2.6, 3.1)] +
         [(a * 5.7, y, 29.0) for a in (-1, 1) for y in (-3.6, 3.4)] + [(0, -4.25, 29.4), (0, -4.0, 31.6)] +
         [(a * 6.4, y, 32.4) for a in (-1, 1) for y in (-3.0, 3.2)] +
         [(a * 4.6, y, 33.6) for a in (-1, 1) for y in (-2.2, 2.6)])
    for z, w in ((25.4, 4.5), (26.9, 4.9)):       # belly lames
        hull('bazalt_j', [(a * w, -2.95 - (z - 24.4) * 0.17, z) for a in (-1, 1)] +
             [(a * w, -2.95 - (z - 24.4) * 0.17 - 0.35, z + 0.25) for a in (-1, 1)] +
             [(a * w, -2.6 - (z - 24.4) * 0.17, z + 0.55) for a in (-1, 1)] + [(0, -3.6 - (z - 24.4) * 0.17, z + 0.25)])
    emblem((0, -4.3, 29.6), 1.7, (0.08, 0, 0), depth=0.4)
    beam('bazalt2', (2.6, -3.9, 31.0), (3.9, -3.5, 28.4), 0.16, 0.22)   # crack
    # cloak hanging from the shoulders to the plinth (also carries the statue)
    hull('bazalt', [(a * 5.6, 2.8, 32.6) for a in (-1, 1)] + [(a * 5.6, 3.9, 32.6) for a in (-1, 1)] +
         [(a * 7.0, 3.6, Z0) for a in (-1, 1)] + [(a * 7.0, 5.9, Z0) for a in (-1, 1)] + [(0, 6.6, 12.0)])
    for x in (-4.6, -1.5, 1.6, 4.7):
        beam('bazalt2', (x * 0.8, 4.6, 30.5), (x, 6.0 + abs(x) * 0.05, Z0 + 0.3), 0.7, 1.1)
    boxr('bazalt_j', -5.2, 5.2, 2.4, 4.0, 32.0, 33.4)    # cloak clasp bar
    # gorget and head (built at base size, scaled up by HEAD_K around the neck)
    xf = Xf(HEAD_M)
    xf.__enter__()
    cyl('bazalt_j', (0, 0.0, 33.1), 2.75, 2.2, 8, 2.35)
    hull('twarz', [(a * 1.7, y, 35.0) for a in (-1, 1) for y in (-2.5, 0.8)] +
         [(a * 2.25, y, 37.0) for a in (-1, 1) for y in (-2.8, 1.4)] +
         [(a * 2.3, y, 39.4) for a in (-1, 1) for y in (-2.75, 1.6)] + [(a * 1.9, y, 40.6) for a in (-1, 1) for y in (-2.3, 1.2)])
    for sx in (-1, 1):  # eye sockets, cheekbones
        hull('bazalt2', [(sx * 0.3, -2.86, 38.45), (sx * 1.7, -2.78, 38.5), (sx * 1.6, -2.8, 37.45), (sx * 0.45, -2.88, 37.5),
                         (sx * 0.95, -2.5, 37.95)])
        hull('twarz', [(sx * 1.2, -2.85, 37.3), (sx * 2.1, -2.6, 37.4), (sx * 1.9, -2.5, 36.5), (sx * 1.2, -2.7, 36.6)])
    hull('twarz', [(-0.45, -2.75, 38.4), (0.45, -2.75, 38.4), (-0.6, -2.8, 36.9), (0.6, -2.8, 36.9),
                   (0, -3.55, 37.25), (0, -3.25, 38.0)])        # nose, its tip broken off flat
    boxr('bazalt2', -0.8, 0.8, -2.85, -2.6, 36.05, 36.3)          # mouth
    # weathering: a crack across the face, rain streaks down from the brow
    rr = random.Random(seed)
    cx = rr.choice((-1, 1))
    beam('bazalt2', (cx * 0.4, -2.9, 40.4), (cx * 1.9, -2.75, 36.9), 0.12, 0.16)
    beam('bazalt2', (cx * 1.3, -2.8, 38.3), (cx * 2.15, -2.55, 37.6), 0.1, 0.14)
    for x in (-1.25, 0.95):
        beam('bazalt2', (x, -2.78, 37.4), (x + 0.1, -2.72, 35.6), 0.08, 0.22)
    # helm: dome, heavy brow, cheek guards
    hull('bazalt', ring((0, 0.25, 38.3), 2.75, 3.05, 10) + ring((0, 0.25, 41.0), 2.55, 2.8, 10) +
         ring((0, 0.3, 42.4), 1.4, 1.6, 8) + [(0, 0.3, 42.9)])
    hull('bazalt_j', [(a * 2.85, -2.2, 38.4) for a in (-1, 1)] + [(a * 2.6, -3.15, 38.6) for a in (-1, 1)] +
         [(a * 2.6, -3.1, 39.6) for a in (-1, 1)] + [(a * 2.85, -2.2, 39.8) for a in (-1, 1)] + [(0, -3.4, 39.1)])
    for sx in (-1, 1):
        hull('bazalt', [(sx * 2.2, -2.3, 38.4), (sx * 2.95, -2.0, 38.4), (sx * 2.2, -1.9, 35.6), (sx * 2.7, -1.3, 35.6),
                        (sx * 2.2, 1.2, 38.4), (sx * 2.95, 1.2, 38.4), (sx * 2.3, 0.6, 35.8), (sx * 2.8, 0.6, 35.8)])
    if beard:   # long square beard on the chest, two carved braids
        hull('twarz', [(a * 1.7, -2.6, 36.2) for a in (-1, 1)] + [(a * 1.7, -1.4, 35.4) for a in (-1, 1)] +
             [(a * 1.5, -4.25, 32.4) for a in (-1, 1)] + [(a * 0.9, -4.7, 30.6) for a in (-1, 1)] +
             [(a * 0.9, -3.9, 30.4) for a in (-1, 1)])
        for sx in (-1, 1):
            beam('bazalt2', (sx * 0.75, -3.25, 35.4), (sx * 0.55, -4.75, 31.0), 0.25, 0.3)
        boxr('braz', -1.05, 1.05, -4.85, -4.2, 31.2, 31.9)   # beard ring
        for sx in (-1, 1):   # moustache drooping into the beard
            hull('twarz', [(0, -3.05, 36.85), (0, -3.25, 36.5), (sx * 1.5, -2.95, 36.3), (sx * 1.7, -2.85, 35.2),
                           (sx * 1.3, -2.7, 35.3), (sx * 0.4, -2.75, 36.9)])
    else:       # nasal guard
        boxr('bazalt_j', -0.3, 0.3, -3.25, -2.85, 37.2, 39.4)
    # frost and snow on the helm
    drift('snieg', (0, 0.3, 42.1), 1.8, 2.1, 0.75, seed + 1)
    frost((-1.9, -0.6, 41.2), (1.0, 1.3, 0.45), seed + 2)
    frost((1.7, 1.4, 41.0), (1.2, 1.0, 0.45), seed + 3)
    hull('snieg', [(a * 2.5, -3.2, 39.65) for a in (-1, 1)] + [(a * 2.6, -2.3, 39.85) for a in (-1, 1)] + [(0, -3.1, 39.95)])
    frost((1.4, -3.0, 39.3), (0.9, 0.35, 0.4), seed + 4)
    xf.__exit__()


def pauldron(sx, seed, broken=False):
    x = sx * 6.7
    hull('bazalt', ring((x, 0.2, 34.6), 2.8, 3.3, 8) + ring((x + sx * 0.4, 0.2, 33.4), 3.5, 3.95, 10) +
         ring((x + sx * 0.9, 0.2, 31.6), 3.5, 4.0, 10))
    hull('bazalt_j', ring((x + sx * 1.1, 0.2, 31.7), 3.7, 4.2, 10) + ring((x + sx * 1.5, 0.2, 30.5), 3.6, 4.0, 10))
    if not broken:
        hull('bazalt', ring((x + sx * 1.6, 0.2, 30.6), 3.4, 3.8, 10) + ring((x + sx * 2.0, 0.2, 29.2), 3.2, 3.5, 10))
    else:   # the lowest lame broken off: a jagged stub and rubble below
        hull('bazalt', [(x + sx * 1.6 + a, 0.2 + b, 30.5) for a in (-2.6, 2.6) for b in (-3.4, 3.4)] +
             [(x + sx * 1.9 + 1.5, -2.0, 29.4), (x + sx * 1.8 - 1.0, 2.6, 29.6)])
    hull('bazalt_j', ring((x, 0.2, 34.5), 2.95, 3.45, 8) + ring((x, 0.2, 34.9), 2.4, 2.9, 8))
    # snow cap and frost; icicles along the front rim
    drift('snieg', (x + sx * 0.2, 0.2, 34.85), 2.3, 2.8, 0.9, seed)
    frost((x + sx * 2.2, -1.2, 33.4), (1.3, 1.4, 0.5), seed + 1)
    for k, dy in enumerate((-3.2, -2.2, -0.8, 1.0)):
        icicle((x + sx * (1.5 + k * 0.25), dy - 0.6, 30.2 if broken else 29.1), 1.1 + (k % 2) * 0.8, 0.22)


def gauntlet(c, along=(0, 0, 1)):
    hull('bazalt', [(c[0] + a * 1.15, c[1] + b * 1.2, c[2] + h) for a in (-1, 1) for b in (-1, 1) for h in (-1.15, 1.15)])
    boxr('bazalt_j', c[0] - 1.25, c[0] + 1.25, c[1] - 1.3, c[1] - 0.9, c[2] - 0.5, c[2] + 0.9)   # knuckles
    frost((c[0], c[1], c[2] + 1.2), (0.9, 0.9, 0.3), int(abs(c[0]) * 100))


def arm(sh, el, hand):
    limb('bazalt', sh, el, 1.75, 1.5, 7)
    rock('bazalt_j', el, (1.6, 1.6, 1.5), int(abs(el[0] * 37)), 10)   # elbow cop
    d = Vector(hand) - Vector(el)
    cuff = Vector(hand) - d.normalized() * 1.5
    limb('bazalt', el, cuff, 1.4, 1.75, 7)
    limb('bazalt_j', cuff - d.normalized() * 0.4, cuff + d.normalized() * 0.2, 1.95, 1.95, 7)


def winged_helm():
    for sx in (-1, 1):  # stone wings swept back and up
        prism('bazalt', [(0, 0), (0.6, 1.2), (3.6, 4.8), (2.5, 2.6), (3.0, 1.6), (1.6, 0.4)], 0.55,
              mtx((sx * 2.75, -0.6, 39.6), (0, 0, math.pi / 2 + sx * 0.25)))
        hull('snieg', [(sx * 2.75, y, z) for y, z in ((1.0, 40.9), (2.6, 43.0), (3.6, 44.35))] +
             [(sx * 3.1, y, z) for y, z in ((1.0, 40.9), (2.6, 43.0), (3.6, 44.35))] +
             [(sx * 2.92, 2.4, 43.3), (sx * 2.92, 1.0, 41.3)])


def axe_guardian():
    plinth(310)
    legs()
    torso(330, beard=True)
    pauldron(-1, 340)
    pauldron(1, 350, broken=True)
    with Xf(HEAD_M):
        winged_helm()
    # arms down to the pommel of the planted axe
    for sx in (-1, 1):
        arm((sx * 6.6, 0.4, 31.6), (sx * 7.7, -1.4, 26.6), (sx * 1.3, -5.0, 25.3))
        gauntlet((sx * 1.3, -5.0, 25.3))
    # the great axe, head down on the plinth front, haft up between the hands
    limb('bazalt', (0, -5.3, 7.0), (0, -5.0, 27.0), 0.8, 0.72, 8)
    cyl('braz', (0, -5.0, 26.9), 1.0, 0.9, 8, 0.6)
    for z in (14.0, 19.5):
        cyl('braz', (0, -5.2, z), 0.95, 0.7, 8)
    M = mtx((0, -5.35, 0), (0, 0, 0))
    for sx in (-1, 1):
        bit = [(0.7, 12.4), (2.6, 12.0), (5.0, 13.8), (5.9, 11.2), (6.1, 9.0), (5.7, 6.6), (4.6, 5.0), (2.6, 7.2), (0.7, 7.4)]
        bit = [(sx * x, z) for x, z in bit]
        if sx < 0:
            bit.reverse()
        prism('bazalt', bit, 1.1, M)
        edge = [(5.0, 13.8), (5.9, 11.2), (6.1, 9.0), (5.7, 6.6), (4.6, 5.0), (4.9, 6.7), (5.25, 9.0), (5.05, 11.2), (4.4, 13.0)]
        edge = [(sx * x, z) for x, z in edge]
        if sx < 0:
            edge.reverse()
        prism('bazalt_j', edge, 1.25, M)
        emblem((sx * 3.3, -6.0, 9.5), 0.85, (0, 0, 0), depth=0.25)
    hull('bazalt_j', [(a * 1.3, -5.35 + b, z) for a in (-1, 1) for b in (-0.8, 0.8) for z in (6.6, 13.0)])  # socket
    hull('bazalt', [(a * 0.9, -5.35 + b, 6.7) for a in (-1, 1) for b in (-0.6, 0.6)] + [(0, -5.35, Z0)])     # spike
    drift('popiol', (0, -5.6, Z0), 2.6, 1.6, 0.9, 361)
    drift('snieg', (4.8, -5.35, 13.6), 0.9, 0.6, 0.35, 362)
    drift('snieg', (-4.8, -5.35, 13.6), 0.9, 0.6, 0.35, 363)
    LIGHTS['posag_topor'].append(((0, -10.5, 2.6), 1500, 22))
    fire_bowl((0, -9.4, 0))


def shield_guardian():
    plinth(410)
    legs()
    torso(430, beard=False)
    pauldron(-1, 440)
    pauldron(1, 450)
    with Xf(HEAD_M):
        fin_crest()
    shield_guardian_rest()


def fin_crest():
    prism('bazalt_j', [(-2.6, 0), (-2.4, 1.1), (-0.8, 2.6), (1.4, 3.3), (3.6, 3.0), (3.4, 1.6), (2.8, 0)], 0.7,
          mtx((0, 0.3, 41.6), (0, 0, math.pi / 2)))
    hull('snieg', [(a, y, z) for a in (-0.5, 0.5) for y, z in ((-0.5, 44.25), (1.7, 44.95), (3.5, 44.7))] +
         [(0, 0.6, 44.2), (0, 2.9, 44.1)])


def shield_guardian_rest():
    # right arm (statue's right = -X) holds the spear, left arm the shield
    sp = (-6.6, -3.8)
    arm((-6.6, 0.4, 31.6), (-8.2, -1.0, 26.2), (sp[0], sp[1], 25.0))
    gauntlet((sp[0], sp[1], 25.0))
    limb('bazalt', (sp[0], sp[1], Z0), (sp[0], sp[1], 49.6), 0.6, 0.55, 8)
    cyl('braz', (sp[0], sp[1], 48.6), 0.85, 1.6, 8, 0.6)
    hull('bazalt', [(sp[0], sp[1], 49.8)] + ring((sp[0], sp[1], 52.2), 1.45, 0.45, 8) + [(sp[0], sp[1], 56.8)])
    hull('bazalt_j', [(sp[0] + a, sp[1], 52.2) for a in (-1.5, 1.5)] + [(sp[0], sp[1] + b, 52.2) for b in (-0.18, 0.18)] +
         [(sp[0], sp[1], 49.8), (sp[0], sp[1], 56.8)])
    beam('bazalt', (sp[0] - 1.6, sp[1], 49.2), (sp[0] + 1.6, sp[1], 49.2), 0.5, 0.5)   # lugs
    for x in (-1.3, 1.2):
        icicle((sp[0] + x, sp[1], 49.0), 0.9, 0.16)
    frost((sp[0], sp[1], 51.0), (0.7, 0.4, 0.8), 455)
    arm((6.6, 0.4, 31.6), (8.6, -1.0, 26.0), (6.9, -3.8, 22.6))
    # heater shield: rim, face, emblem; frost on its upper rim
    SH = [(-5.6, 6.6), (5.6, 6.6), (5.5, 1.5), (4.8, -2.2), (3.2, -5.0), (0.0, -7.6), (-3.2, -5.0), (-4.8, -2.2), (-5.5, 1.5)]
    M = mtx((7.2, -5.6, 21.4), (0.06, 0, -0.32))
    prism('bazalt_j', SH, 0.9, M)
    inner = [(x * 0.86, z * 0.86 + 0.25) for x, z in SH]
    prism('bazalt', inner, 1.4, M)
    emblem(M @ Vector((0, -0.75, 0.8)), 2.9, (0.06, 0, -0.32), depth=0.3)
    boxr_m = M @ Vector((0, -0.2, 6.75))
    box('snieg', boxr_m, (11.0, 1.4, 0.55), (0.06, 0, -0.32))
    for k, x in enumerate((-4.6, -2.0, 1.2, 3.9)):
        p = M @ Vector((x, -0.6, 6.4))
        icicle(p, 0.9 + (k % 2) * 0.7, 0.2)
    frost(M @ Vector((-3.4, -0.75, 4.2)), (1.6, 0.4, 1.0), 456)
    LIGHTS['posag_tarcza'].append(((0, -10.5, 2.6), 1500, 22))
    fire_bowl((0, -9.4, 0))


def fire_bowl(c):
    """Low iron offering bowl with embers in front of a plinth."""
    x, y, z = c
    for a in range(3):
        ang = a * 2 * math.pi / 3 + 0.4
        beam('metal', (x + math.cos(ang) * 1.3, y + math.sin(ang) * 1.3, z), (x + math.cos(ang) * 0.7, y + math.sin(ang) * 0.7, z + 1.8), 0.22)
    cyl('metal', (x, y, z + 1.6), 0.7, 0.9, 8, 1.35)
    cyl('zar', (x, y, z + 2.35), 1.15, 0.25, 8, 1.0)
    for k, (dx, dy, h, r) in enumerate(((0, 0, 2.1, 0.75), (0.45, 0.25, 1.4, 0.45), (-0.4, -0.2, 1.2, 0.4))):
        cyl('plomien', (x + dx, y + dy, z + 2.5), r, h, 5, 0.0, rot=(0, 0, k))


# ---------------------------------------------------------------- the gateway and the stair (local = world)
W = 9.0        # half width of the passage (18 clear)
STEP_T, STEP_R = 2.0, 1.0
F1_Y0, F1_N = 2.0, 14          # flight 1: y 2..30, z 0..14
LAND1 = (30.0, 38.0, 14.0)     # landing behind the slot (y0, y1, z)
F2_N, F2_T = 13, 2.4           # flight 2 runs toward -X along the ledge at y 30..38
F2_X0 = -W


def tread(m, x0, x1, y0, y1, ztop, seed):
    jbox(m, x0, x1, y0, y1, ztop - 1.4, ztop, 0.08, seed, top_j=0.06)


def stairs():
    rr = random.Random(5)
    # forecourt: worn basalt slabs, some lifted or missing; ash drifts over the edges
    for i in range(-6, 6):
        for j in range(4):
            if (i, j) in ((-5, 0), (4, 1), (-2, 3)):
                continue
            x0, y0 = i * 4.4, -14.0 + j * 4.0
            h = rr.uniform(0.15, 0.3)
            jbox('schod' if (i + j) % 3 else 'skala', x0 + 0.1, x0 + 4.3, y0 + 0.1, y0 + 3.9, -0.6, h, 0.06, 700 + i * 10 + j, top_j=0.1)
    for k, (x, y, sx, sy, h) in enumerate(((-24, -10, 6, 4, 1.4), (-14, -15, 7, 2.6, 0.9), (7, -15.2, 8, 2.4, 0.8),
                                           (24, -8, 5, 5, 1.6), (-4, -6, 2.6, 1.6, 0.4), (5, -2.5, 2.0, 1.2, 0.35))):
        drift('popiol' if k % 2 == 0 else 'popiol2', (x, y, 0.15), sx, sy, h, 720 + k)
    for k in range(6):   # embers glinting in the ash near the Wastes side
        x = rr.uniform(-22, 22)
        box('zar', (x, rr.uniform(-15.5, -13.5), 0.35), (rr.uniform(0.3, 0.7), rr.uniform(0.2, 0.5), 0.15), (0, 0, rr.uniform(0, 3)))
    # flight 1 up the slot
    for i in range(F1_N):
        y0 = F1_Y0 + i * STEP_T
        tread('schod', -W, W, y0, y0 + STEP_T + 0.1, (i + 1) * STEP_R, 800 + i)
        if i < 3:   # ash on the lowest steps
            drift('popiol', (rr.uniform(-7, 7), y0 + 1.0, (i + 1) * STEP_R), rr.uniform(1.5, 3.0), 0.9, 0.3, 820 + i)
            drift('popiol2', (rr.choice((-1, 1)) * 7.6, y0 + 1.0, (i + 1) * STEP_R), 1.5, 0.9, 0.45, 830 + i)
        if i >= 9:  # frost reaches down to the upper steps
            frost((rr.uniform(-6, 6), y0 + 1.0, (i + 1) * STEP_R), (2.0, 0.9, 0.15), 840 + i)
    for sx in (-1, 1):   # lanterns up the slot walls
        lantern((sx * (W - 0.55), 21.0, 12.4), s=0.9)
    # landing 1 behind the slot, then flight 2 to the left along a ledge cut into the cliff
    y0, y1, zl = LAND1
    jbox('schod', -W - 1, W + 6, y0, y1, zl - 3, zl, 0.1, 860)
    for i in range(F2_N):
        x1 = F2_X0 - i * F2_T
        tread('schod', x1 - F2_T - 0.1, x1, y0, y1 - 2.2, zl + (i + 1) * STEP_R, 870 + i)
        boxr('skala2', x1 - F2_T - 0.1, x1, y0, y1 - 2.2, 0, zl + (i + 1) * STEP_R - 1.4)   # solid under the steps
        if i >= 5:
            drift('snieg', (x1 - F2_T / 2, y0 + 2.5, zl + (i + 1) * STEP_R), 1.0, 2.0, 0.35, 880 + i)
    xe = F2_X0 - F2_N * F2_T
    zt = zl + F2_N * STEP_R
    jbox('schod', xe - 8, xe + 0.1, y0, y1 + 8, 0, zt, 0.15, 890)         # landing 2 (turn)
    drift('snieg', (xe - 4, y0 + 4, zt), 3.6, 3.0, 0.6, 891)
    # flight 3 starts back to the right on the next ledge (the rest continues off the model)
    for i in range(5):
        xa = xe + i * F2_T
        tread('schod', xa, xa + F2_T + 0.1, y1, y1 + 6.0, zt + (i + 1) * STEP_R, 900 + i)
        boxr('skala2', xa, xa + F2_T + 0.1, y1, y1 + 6.0, 0, zt + (i + 1) * STEP_R - 1.4)
        drift('snieg', (xa + 1.2, y1 + 3, zt + (i + 1) * STEP_R), 1.1, 2.4, 0.4, 910 + i)
    # parapet along the outer edge of flight 2 (stepped blocks + caps), snow on the caps
    for i in range(0, F2_N, 2):
        x1 = F2_X0 - i * F2_T
        zb = zl + (i + 1) * STEP_R
        jbox('bazalt', x1 - 2 * F2_T + 0.2, x1 - 0.1, y0 - 0.2, y0 + 1.2, zb - 1.2, zb + 2.6, 0.08, 920 + i)
        boxr('bazalt_j', x1 - 2 * F2_T + 0.05, x1 + 0.05, y0 - 0.4, y0 + 1.4, zb + 2.6, zb + 3.1)
        if i >= 4:
            hull('snieg', [(x1 - 2 * F2_T + 0.1, y0 - 0.35, zb + 3.1), (x1, y0 - 0.35, zb + 3.1), (x1 - 2 * F2_T + 0.1, y0 + 1.35, zb + 3.1),
                           (x1, y0 + 1.35, zb + 3.1), (x1 - F2_T, y0 + 0.5, zb + 3.6)])
            icicle((x1 - F2_T * 0.6, y0 - 0.42, zb + 2.7), 0.8, 0.18)
            icicle((x1 - F2_T * 1.4, y0 - 0.42, zb + 2.7), 1.3, 0.2)
    for i in (2, 6, 10):   # lanterns on the parapet
        x1 = F2_X0 - i * F2_T
        lantern((x1 - F2_T, y0 + 0.5, zl + (i + 1) * STEP_R + 3.1))


def cut_rock():
    """The cliff the stair is cut into: a front block with the slot, a higher block behind the ledges."""
    rr = random.Random(9)
    # front block (y 10..30): left and right of the slot, stepped faces, rising toward the portal
    for side in (-1, 1):
        xs = [W, W + 5, W + 11, W + 18, W + 26]
        for k in range(4):
            xa, xb = side * xs[k], side * xs[k + 1]
            x0, x1 = min(xa, xb), max(xa, xb)
            top = 19.0 - k * 2.4 + rr.uniform(-1.0, 1.0)
            jbox('skala' if k % 2 else 'skala2', x0, x1, 10.0 + k * 0.8, 30.0, -0.5, top, 0.6, 1000 + side * 10 + k, top_j=1.2)
            if top > 14:
                frost(((x0 + x1) / 2, 14 + k, top + 0.1), (2.4, 2.6, 0.35), 1050 + side * 10 + k)
        # slot walls: chisel marks as shallow grooves
        for k in range(4):
            beam('skala2', (side * (W + 0.05), 12 + k * 4.5, 2 + k * 0.6), (side * (W + 0.05), 13 + k * 4.5, 15 + k), 0.3, 0.5)
    # the block with the ledges (y 38..)
    for k in range(6):
        x0 = -44 + k * 10
        top = 34 + rr.uniform(-2, 3) + (8 if k < 2 else 0)
        jbox('skala' if k % 2 else 'skala2', x0, x0 + 10.6, 44.0, 54.0, -0.5, top, 0.6, 1100 + k, top_j=1.5)
        drift('snieg', (x0 + 5, 48, top + 0.2), 5.0, 4.4, 1.2, 1110 + k)
    for k in range(4):
        x0 = -30 + k * 12
        jbox('skala2', x0, x0 + 12, 38.0, 44.0, -0.5, 27.0 + rr.uniform(-1, 1), 0.5, 1120 + k)
        frost((x0 + 6, 41, 27.3), (4.0, 2.4, 0.4), 1130 + k)


def lantern(c, light=True, s=1.0):
    x, y, z = c
    boxr('metal', x - 0.5 * s, x + 0.5 * s, y - 0.5 * s, y + 0.5 * s, z, z + 0.25 * s)
    boxr('ogien', x - 0.38 * s, x + 0.38 * s, y - 0.38 * s, y + 0.38 * s, z + 0.25 * s, z + 1.35 * s)
    for sx in (-1, 1):
        for sy in (-1, 1):
            boxr('metal', x + sx * 0.45 * s - 0.08, x + sx * 0.45 * s + 0.08, y + sy * 0.45 * s - 0.08, y + sy * 0.45 * s + 0.08, z, z + 1.45 * s)
    cyl('metal', (x, y, z + 1.4 * s), 0.7 * s, 0.6 * s, 4, 0.0, rot=(0, 0, math.pi / 4))
    if light:
        LIGHTS['schody_brama'].append(((x, y, z + 0.8 * s), 420 * s * s, 18))


def portal():
    """Carved gate frame at the mouth of the slot: jambs, lintel with the emblem, a cornice; braziers in front."""
    yf, yb = 7.4, 10.6
    for sx in (-1, 1):
        xi, xo = sx * W, sx * (W + 4.2)
        x0, x1 = min(xi, xo), max(xi, xo)
        boxr('bazalt2', x0 - 0.5, x1 + 0.5, yf - 0.8, yb, -0.4, 1.6)               # base
        boxr('bazalt', x0, x1, yf, yb, 1.6, 19.0)                                     # shaft
        for z in (5.0, 10.0, 15.0):                                                   # carved bands
            boxr('bazalt_j', x0 - 0.15, x1 + 0.15, yf - 0.2, yb - 0.4, z, z + 0.7)
        boxr('bazalt2', x0 + 1.0, x1 - 1.0, yf - 0.12, yf + 0.2, 6.3, 9.3)            # sunk panel
        boxr('bazalt_j', x0 - 0.4, x1 + 0.4, yf - 0.5, yb, 18.4, 19.6)              # capital
        lantern((sx * (W + 0.55), yf + 1.6, 9.6), s=1.1)
    boxr('bazalt', -W - 4.6, W + 4.6, yf - 0.4, yb, 19.6, 23.6)                       # lintel
    boxr('bazalt_j', -W - 5.2, W + 5.2, yf - 1.0, yb, 23.6, 24.6)                     # cornice
    boxr('bazalt', -W - 3.6, W + 3.6, yf - 0.2, yb, 24.6, 26.4)                       # attic
    # lintel relief: emblem in a carved roundel with the flame glowing warm, two peaks bronze
    cyl('bazalt2', (0, yf - 0.4, 21.6), 2.4, 0.3, 10, rot=(math.pi / 2, 0, 0))
    emblem((0, yf - 0.75, 21.9), 1.8, (0, 0, 0), depth=0.4, flame='zar')
    for sx in (-1, 1):  # chevrons of carved peaks along the lintel
        for k in range(3):
            xc = sx * (4.6 + k * 2.6)
            prism('bazalt_j', [(-1.0, -0.8), (0.0, 0.9), (1.0, -0.8)], 0.4, mtx((xc, yf - 0.5, 21.7)))
    # frost on the cornice, icicles under it
    hull('snieg', [(-W - 5.1, yf - 0.9, 24.6), (W + 5.1, yf - 0.9, 24.6), (-W - 4.0, yb, 24.6), (W + 4.0, yb, 24.6),
                   (0, yf + 0.6, 25.0)])
    drift('snieg', (0, yf + 1.6, 26.4), 9.0, 1.8, 0.8, 1201)
    for k in range(9):
        icicle((-W - 4.2 + k * 2.6 + (k % 3) * 0.3, yf - 0.85, 23.6), 0.7 + (k % 3) * 0.55, 0.2)
    # braziers in front of the jambs
    for sx in (-1, 1):
        bx, by = sx * (W + 2.2), yf - 3.0
        cyl('bazalt2', (bx, by, 0), 1.3, 1.0, 8, 1.1)
        cyl('bazalt', (bx, by, 1.0), 0.65, 3.6, 8, 0.55)
        cyl('metal', (bx, by, 4.4), 0.9, 1.1, 8, 1.7)
        cyl('zar', (bx, by, 5.3), 1.5, 0.25, 8, 1.3)
        for k, (dx, dy, h, r) in enumerate(((0, 0, 2.6, 0.95), (0.6, 0.3, 1.6, 0.55), (-0.5, -0.3, 1.5, 0.5))):
            cyl('plomien', (bx + dx, by + dy, 5.45), r, h, 5, 0.0, rot=(0, 0, k))
        LIGHTS['schody_brama'].append(((bx, by, 7.6), 4000, 34))


def build_sets():
    for name, fn in (('posag_topor', axe_guardian), ('posag_tarcza', shield_guardian)):
        use(name)
        fn()
        for bb in CUR.values():
            bmesh.ops.scale(bb, vec=(STATUE_K,) * 3, verts=bb.verts)
        LIGHTS[name] = [(Vector(p) * STATUE_K, w, r) for p, w, r in LIGHTS[name]]
    use('schody_brama')
    stairs()
    cut_rock()
    portal()


# ---------------------------------------------------------------- render-only context
def context_scene():
    use('ctx')
    rr = random.Random(7)
    boxr('c_ash2', -2000, 2000, -2000, 2000, -1.0, -0.05)
    for k in range(70):   # ash dunes on the Wastes side
        x = rr.uniform(-160, 160)
        y = rr.uniform(-260, -18)
        if abs(x) < 14 and y > -80:
            continue
        drift('c_ash' if k % 2 else 'c_ash2', (x, y, -0.1), rr.uniform(8, 22), rr.uniform(5, 12), rr.uniform(0.8, 3.0), 3000 + k)
    for k in range(10):   # burnt dead trees
        x = rr.choice((-1, 1)) * rr.uniform(30, 90)
        y = rr.uniform(-140, -25)
        h = rr.uniform(7, 13)
        limb('c_burnt', (x, y, 0), (x + rr.uniform(-1, 1), y, h), 0.7, 0.25, 5)
        for b in range(3):
            a = rr.uniform(0, 6.28)
            zb = h * rr.uniform(0.45, 0.85)
            limb('c_burnt', (x, y, zb), (x + math.cos(a) * 3.5, y + math.sin(a) * 3.5, zb + 2.5), 0.3, 0.08, 4)
    # cliffs left and right of the stair; grey ash low, snow higher up
    for side, g in ((-1, 'L:'), (1, 'R:')):
        for k in range(26):
            y = rr.uniform(-10, 120)
            x = side * (rr.uniform(46, 80) + max(0, -y) * 1.5)
            if side > 0 and y < 30:
                x = side * (rr.uniform(38, 70))
            hgt = rr.uniform(30, 55) + max(0, y) * 0.3
            r0 = rr.uniform(13, 20)
            cyl(g + ('c_rock' if k % 2 else 'c_rock2'), (x, y, -1), r0, hgt, 6, r0 * 0.28, rot=(rr.uniform(-0.08, 0.08), rr.uniform(-0.08, 0.08), rr.uniform(0, 3)))
            if hgt > 40:
                rock(g + 'c_snow', (x, y, hgt * 0.98), (r0 * 0.34, r0 * 0.34, 1.6), 4100 + k + side * 50, 9)
    for k in range(12):   # the mountain wall behind (Lodowe Szczyty), snow on the upper part
        x = -110 + k * 20 + rr.uniform(-6, 6)
        y = 70 + rr.uniform(0, 30)
        h = rr.uniform(70, 110)
        wd = rr.uniform(20, 28)
        sp = rr.uniform(0, 3)
        cyl('c_rock2' if k % 2 else 'c_rock', (x, y, 0), wd, h, 7, 0.0, rot=(0, 0, sp))
        cyl('c_snow', (x, y, h * 0.58), wd * 0.42 * 1.03, h * 0.42 + 0.3, 7, 0.0, rot=(0, 0, sp))
    for k in range(9):
        x = -360 + k * 90 + rr.uniform(-20, 20)
        y = 420 + rr.uniform(-30, 60)
        h = rr.uniform(160, 240)
        wd = rr.uniform(70, 100)
        sp = rr.uniform(0, 3)
        cyl('c_far', (x, y, 0), wd, h, 7, 0.0, rot=(0, 0, sp))
        cyl('c_snow2', (x, y, h * 0.55), wd * 0.45 * 1.02, h * 0.45 + 0.5, 7, 0.0, rot=(0, 0, sp))
    # the 5-stud figure at the foot of the stair
    fx, fy = 1.2, -1.5
    boxr('c_man', fx - 0.55, fx - 0.05, fy - 0.3, fy + 0.3, 0.2, 2.4)
    boxr('c_man', fx + 0.05, fx + 0.55, fy - 0.3, fy + 0.3, 0.2, 2.4)
    boxr('c_man', fx - 0.65, fx + 0.65, fy - 0.38, fy + 0.38, 2.4, 4.2)
    boxr('c_man', fx - 1.0, fx - 0.68, fy - 0.3, fy + 0.3, 2.2, 4.1)
    boxr('c_man', fx + 0.68, fx + 1.0, fy - 0.3, fy + 0.3, 2.2, 4.1)
    box('c_man', (fx, fy, 4.7), (0.8, 0.8, 1.0))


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
    p.inputs['Roughness'].default_value = ROUGH.get(name, 0.9)
    if name == 'metal':
        p.inputs['Metallic'].default_value = 0.6
    if name == 'braz':
        p.inputs['Metallic'].default_value = 0.7
    if name in EMIT:
        p.inputs['Emission Color'].default_value = (*c, 1)
        p.inputs['Emission Strength'].default_value = EMIT[name]
    return m


def build_objects(store, prefix, pal, coll, parent=None):
    objs = []
    for mname, b in sorted(store.items()):
        bmesh.ops.remove_doubles(b, verts=b.verts, dist=1e-4)
        me = bpy.data.meshes.new(prefix + mname)
        b.to_mesh(me)
        b.free()
        key = mname.split(':')[-1]
        me.materials.append(material(key, pal[key]))
        ob = bpy.data.objects.new(prefix + mname.replace(':', '_'), me)
        coll.objects.link(ob)
        if parent is not None:
            ob.parent = parent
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


def world_lights():
    out = []
    for name, (loc, rz) in SETS.items():
        M = mtx(loc, (0, 0, math.radians(rz)))
        out += [(M @ Vector(p), w, r) for p, w, r in LIGHTS[name]]
    return out


def render_all():
    sc = bpy.context.scene
    sc.render.engine = 'CYCLES'
    sc.cycles.device = 'CPU'
    sc.cycles.samples = SAMPLES
    sc.cycles.use_denoising = True
    sc.cycles.max_bounces = 4
    sc.render.threads_mode = 'FIXED'
    sc.render.threads = 3
    sc.render.resolution_x, sc.render.resolution_y = 1280, 800
    sc.view_settings.view_transform = 'AgX'
    sc.view_settings.look = 'AgX - Medium High Contrast'
    sc.view_settings.exposure = float(arg('--exposure', '0.35'))
    setup_world()
    for nm in ('plomien',):
        fm = bpy.data.materials.get(nm)
        if fm:
            pn = fm.node_tree.nodes.get('Principled BSDF')
            pn.inputs['Base Color'].default_value = (0.05, 0.015, 0.0, 1)
            pn.inputs['Emission Strength'].default_value = 4.0
            pn.inputs['Emission Color'].default_value = (1.0, 0.25, 0.03, 1)
    sun = bpy.data.objects.new('sun', bpy.data.lights.new('sun', 'SUN'))
    sun.data.energy = 2.2
    sun.data.color = (1.0, 0.66, 0.5)
    sun.data.angle = 0.05
    sun.rotation_euler = Euler((math.radians(72), 0, math.radians(-35)), 'XYZ')
    sc.collection.objects.link(sun)
    fill = bpy.data.objects.new('fill', bpy.data.lights.new('fill', 'SUN'))
    fill.data.energy = 1.4
    fill.data.color = (0.55, 0.65, 1.0)
    fill.rotation_euler = Euler((math.radians(40), 0, math.radians(150)), 'XYZ')
    sc.collection.objects.link(fill)
    for i, (p, wgt, rad) in enumerate(world_lights()):
        L = bpy.data.lights.new('pt%d' % i, 'POINT')
        L.energy = wgt
        L.color = (1.0, 0.66, 0.34)
        L.shadow_soft_size = 0.6
        o = bpy.data.objects.new('pt%d' % i, L)
        o.location = p
        sc.collection.objects.link(o)
    cam = bpy.data.objects.new('cam', bpy.data.cameras.new('cam'))
    sc.collection.objects.link(cam)
    sc.camera = cam
    shots = [
        ((6.0, -94.0, 5.0), (0.0, 4.0, 28.0), 32, ()),            # (1) approach from below, on the ash plain
        ((-74.0, -62.0, 54.0), (-6.0, 10.0, 18.0), 28, ('ctx_L_',)),  # (2) 3/4, game camera ~35 deg
        ((-3.0, -27.0, 5.4), (0.5, 6.0, 14.0), 17, ()),           # (3) player height at the gateway
        ((0.0, -70.0, 30.0), (0.0, -4.0, 30.0), 40, ()),          # (4) review only: statues front
    ]
    only = [int(c) for c in arg('--shots', '123')]
    for i, (loc, tgt, lens, hide) in enumerate(shots, 1):
        if i not in only:
            continue
        for o in bpy.data.objects:
            o.hide_render = any(o.name.startswith(h) for h in hide)
        cam.location = loc
        look_at(cam, tgt)
        cam.data.lens = lens
        cam.data.clip_end = 3000
        sc.render.filepath = os.path.join(HERE, '%s_%d.png' % (VER, i))
        bpy.ops.render.render(write_still=True)
        print('RENDER', sc.render.filepath)


def main():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    build_sets()
    sc = bpy.context.scene
    allobjs = []
    for name, (loc, rz) in SETS.items():
        coll = bpy.data.collections.new(name)
        sc.collection.children.link(coll)
        root = bpy.data.objects.new(name, None)
        root.empty_display_type = 'PLAIN_AXES'
        root.location = loc
        root.rotation_euler = (0, 0, math.radians(rz))
        coll.objects.link(root)
        objs = build_objects(STORES[name], name + '__', PAL, coll, root)
        zs = [v.co.z for o in objs for v in o.data.vertices]
        print('SET', name, 'TRIS', tris(objs), 'HEIGHT', round(max(zs), 2), 'MESHES', len(objs))
        allobjs += [root] + objs
    meshes = [o for o in allobjs if o.type == 'MESH']
    print('TRIS_TOTAL', tris(meshes), 'MATERIALS', len({o.data.materials[0].name for o in meshes}))
    bpy.context.view_layer.update()
    for o in allobjs:
        o.select_set(True)
    bpy.context.view_layer.objects.active = meshes[0]
    glb = os.path.join(HERE, VER + '.glb')
    bpy.ops.export_scene.gltf(filepath=glb, use_selection=True, export_yup=True, export_apply=True,
                              export_format='GLB', export_materials='EXPORT')
    print('GLB', glb, os.path.getsize(glb))
    if RENDER:
        context_scene()
        ctxc = bpy.data.collections.new('scena')
        sc.collection.children.link(ctxc)
        build_objects(CTXBM, 'ctx_', CTX, ctxc)
        render_all()


main()
