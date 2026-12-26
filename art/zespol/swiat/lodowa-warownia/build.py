"""Lodowa Warownia v01 (swiat.lodowa-warownia): the frozen knights' hold, the party ground of Lodowe Szczyty (90-95).

Pale ashlar walls half swallowed by blue ice. Two dragons, frozen where they had climbed the gate towers, hang their heads
over the road; between them the teeth of a broken portcullis of ice. The way runs through three open courtyards in one
row: the snowed-in training yard, the yard of the frozen fountain with its ring of stone knights, the great hall that has
lost its roof; then up a broad stair to the Elite's round place before the ice throne, a frozen fall and the keep, which
wears a crown of ice.

The sign is invented: the Ice Crown (five shards standing on a bent band). No letters, runes, crossing strokes, nothing
hanging from an arm; the knights carry spears, axes and shields, never a sword held point down.

Units: 1 Blender unit = 1 stud, Z up (the GLB is Y up). ONE origin for all four files, the same as twierdza-kultu's: on
the axis of the way in, at the courtyards' level (0). The gate looks to -Y. One mesh per material and file,
`warownia_<material>`, and the 1-stud marker cube `<file>__ref`. SOLIDS lists what is solid, file by file; LAMPS the
lights (tools/kit/world_models.py reads both). Geometry helpers from twierdza-kultu/build.py, sculpting from ../rzezba.py.

    /tmp/bpyenv/bin/python build.py [--ver v01] [--no-render] [--shots 1234] [--samples 24] [--pct 50] [--threads 2] [--scratch DIR]
"""
import math
import os
import random
import sys

import bpy  # noqa: E402
import bmesh
import numpy as np
from mathutils import Euler, Matrix, Vector

argv = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else sys.argv[1:]


def arg(name, default=None):
    return argv[argv.index(name) + 1] if name in argv else default


HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, '..'))
import rzezba as rz  # noqa: E402

OUT = arg('--scratch', HERE)
VER = arg('--ver', 'v01')
FILES = {k: 'world_ice_hold_%s_01' % k for k in ('gate', 'yard', 'hall', 'keep')}
PREFIX = 'warownia_'

PAL = {
    # pale stone, its shaded courses and foot; the hall's dark tiles
    'kam': '#B4B0A6', 'kam2': '#C6C2B7', 'kam3': '#97958F', 'cokol': '#74767E', 'plyta': '#A3A19B', 'plyta2': '#8B8C90', 'plyta3': '#5F6979',
    'posag': '#6B7688', 'posag2': '#434C60', 'posag3': '#A3ACB8',
    # ice, snow
    'lod': '#8CC6E6', 'lod2': '#5B9FD0', 'lod3': '#3C76AE', 'lod4': '#2C598C', 'bryla': '#7CC4EA', 'blask': '#6FDCFF', 'blask2': '#CBF5FF',
    'snieg': '#F0F4F9', 'snieg2': '#D6E1EE',
    # blue slate, timber, steel, cloth
    'lupek': '#3F5878', 'lupek2': '#4C688C', 'lupek3': '#334862', 'belki': '#4B3A31', 'deski': '#74594A', 'drewno': '#5C473B',
    'stal': '#8A97AB', 'stal2': '#566278', 'metal': '#32353F', 'zloto': '#C8A24C', 'granat': '#28457A', 'granat2': '#1C3158', 'znak': '#E9F1F8',
    'sloma': '#B39A62', 'futro': '#7B6250', 'igly': '#2F5148', 'mrok': '#121826',
    # light
    'ogien': '#FF9A3C', 'plomien': '#FFD070', 'zar': '#C8481C', 'okno': '#FFB65C',
}
EMIT = {'ogien': 1.6, 'plomien': 1.8, 'zar': 0.8, 'okno': 1.4, 'blask': 1.5, 'blask2': 1.8}
ROUGH = {'metal': 0.5, 'stal': 0.4, 'stal2': 0.45, 'zloto': 0.4, 'lod': 0.22, 'lod2': 0.22, 'lod3': 0.25, 'lod4': 0.3, 'bryla': 0.12, 'snieg': 0.8}
ALPHA = {'bryla': 0.28}
CTX = {'c_ground': '#E3EAF3', 'c_ground2': '#D8E2EE', 'c_ground3': '#CDD9E8', 'c_path': '#A9A9AC', 'c_pine': '#2B4B45', 'c_pine2': '#345850', 'c_pines': '#DCE6F0',
       'c_trunk': '#3A2E28', 'c_hill': '#8FA3BD', 'c_hill2': '#C9D6E6', 'c_man': '#D2341F', 'c_man2': '#2E3A66', 'c_foe': '#4C78A8', 'c_foe2': '#273C5C',
       'c_skin': '#D9C2A6', 'c_elite': '#2E6FB8'}
ALLPAL = dict(PAL, **CTX)
KAM, PLY, ICE, LUP = ('kam', 'kam2', 'kam3'), ('plyta', 'plyta2', 'kam3'), ('lod', 'lod2', 'lod3'), ('lupek', 'lupek2', 'lupek3')
WOOD = ('belki', 'drewno', 'deski')
D2R, PI = math.radians, math.pi
COLD, WARM = '#7FDCFF', '#FFA050'

# ---------------------------------------------------------------- the plan (all four files, one frame; places as twierdza-kultu)
GATE = (-182.0, -164.0)                 # the gatehouse from its face to its back
WALL1, WALL2 = -80.0, 7.0               # the walls between the courtyards
PIT = (0.0, -36.0)                      # the frozen fountain
ELITE, ELITE_R, ELITE_Z = (0.0, 129.0), 31.0, 7.0
STAIR = (83.0, 98.0, 22.0)              # foot, head, half-width
KEEP = (0.0, 183.0)
FRONT = 162.0                           # the plane of the keep's front
EAST = [(40, -173), (88, -174), (130, -126), (120, -80), (114, -36), (118, 7), (142, 54), (138, 112), (98, 161), (52, 176)]
WEST = [(-40, -173), (-92, -169), (-128, -118), (-122, -80), (-110, -34), (-116, 7), (-144, 50), (-140, 110), (-100, 162), (-52, 176)]


def lin(h):
    h = h.lstrip('#')
    out = []
    for i in (0, 2, 4):
        c = int(h[i:i + 2], 16) / 255
        out.append(c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4)
    return out


# ---------------------------------------------------------------- geometry store: file -> material -> bmesh
BM, SOLIDS, LAMPS = {}, {k: [] for k in FILES}, {k: [] for k in FILES}
G = 'gate'
XF = Matrix.Identity(4)


def part(name):
    global G
    G = name


def store(m):
    return BM.setdefault(G, {}).setdefault(m, bmesh.new())


def merge(src, m):
    b = store(m)
    mp = {v: b.verts.new(XF @ v.co) for v in src.verts}
    for f in src.faces:
        try:
            b.faces.new([mp[v] for v in f.verts])
        except ValueError:
            pass
    src.free()


def mtx(c, rot=(0, 0, 0)):
    return Matrix.Translation(Vector(c)) @ Euler(rot, 'XYZ').to_matrix().to_4x4()


class place:
    """with place(c, rz): build in local coordinates (s: scaled)."""

    def __init__(self, c, rz=0.0, rx=0.0, ry=0.0, s=1.0):
        self.M = mtx(c, (rx, ry, rz)) @ Matrix.Scale(s, 4)

    def __enter__(self):
        global XF
        self.old = XF
        XF = XF @ self.M

    def __exit__(self, *a):
        global XF
        XF = self.old


def hull(m, pts, M=None):
    b = bmesh.new()
    vs = [b.verts.new(Vector(p) if M is None else M @ Vector(p)) for p in pts]
    r = bmesh.ops.convex_hull(b, input=vs)
    junk = list({g for g in r['geom_interior'] + r['geom_unused'] if isinstance(g, bmesh.types.BMVert)})
    if junk:
        bmesh.ops.delete(b, geom=junk, context='VERTS')
    bmesh.ops.dissolve_limit(b, angle_limit=0.02, verts=b.verts, edges=b.edges)
    bmesh.ops.recalc_face_normals(b, faces=b.faces)
    merge(b, m)


def mir(pts):
    return [(s * x, y, z) for x, y, z in pts for s in (-1, 1)]


def box(m, c, s, rot=(0, 0, 0)):
    hull(m, [(sx * s[0] / 2, sy * s[1] / 2, sz * s[2] / 2) for sx in (-1, 1) for sy in (-1, 1) for sz in (-1, 1)], mtx(c, rot))


def boxr(m, x, y, z):
    box(m, (sum(x) / 2, sum(y) / 2, sum(z) / 2), (x[1] - x[0], y[1] - y[0], z[1] - z[0]))


def beam(m, a, b_, t, w=None):
    a, b_ = Vector(a), Vector(b_)
    d = b_ - a
    w = w or t
    M = Matrix.Translation((a + b_) / 2) @ d.to_track_quat('Z', 'Y').to_matrix().to_4x4()
    hull(m, [(sx * w / 2, sy * t / 2, sz * d.length / 2) for sx in (-1, 1) for sy in (-1, 1) for sz in (-1, 1)], M)


def ring(c, r, n, z=0.0, a0=0.5):
    return [(c[0] + r * math.cos(2 * PI * (i + a0) / n), c[1] + r * math.sin(2 * PI * (i + a0) / n), z) for i in range(n)]


def loft(m, rings):
    """A closed skin over rings of equal length; a last ring of one point is a tip."""
    b = bmesh.new()
    vs = [[b.verts.new(Vector(p)) for p in r] for r in rings]
    for a, c in zip(vs, vs[1:]):
        n = len(a)
        for i in range(n):
            j = (i + 1) % n
            b.faces.new((a[i], a[j], c[0]) if len(c) == 1 else (a[i], a[j], c[j], c[i]))
    b.faces.new(vs[0][::-1])
    if len(vs[-1]) > 2:
        b.faces.new(vs[-1])
    bmesh.ops.recalc_face_normals(b, faces=b.faces)
    merge(b, m)


def tube(m, pts, radii, n=5, flat=1.0):
    """A bent spine through pts, its radii along it (0 at the end: a point); `flat` narrows it across its bend."""
    P = [Vector(p) for p in pts]
    d0 = (P[1] - P[0]).normalized()
    bend = (P[-1] - P[0]).normalized()
    side = d0.cross(bend)
    side = side.normalized() if side.length > 1e-3 else d0.orthogonal().normalized()
    rings = []
    for i, (p, r) in enumerate(zip(P, radii)):
        if r <= 1e-3:
            rings.append([p])
            break
        d = (P[min(i + 1, len(P) - 1)] - P[max(i - 1, 0)]).normalized()
        u = d.cross(side).normalized()
        rings.append([p + side * (r * flat * math.cos(2 * PI * k / n)) + u * (r * math.sin(2 * PI * k / n)) for k in range(n)])
    loft(m, rings)


def rock(m, c, s, seed, n=11, flat=0.35):
    rr = random.Random(seed)
    pts = []
    for _ in range(n):
        z = rr.uniform(-1, 1)
        a = rr.uniform(0, 2 * PI)
        rad = math.sqrt(1 - z * z)
        k = rr.uniform(0.75, 1.0)
        pts.append((rad * math.cos(a) * k * s[0], rad * math.sin(a) * k * s[1], max(z * k, -flat) * s[2]))
    hull(m, pts, mtx(c, (0, 0, rr.uniform(0, 6.28))))


def quad(m, pts, out):
    v = [Vector(p) for p in pts]
    n = Vector((0, 0, 0))
    for i in range(len(v)):
        n += v[i].cross(v[(i + 1) % len(v)])
    if n.dot(Vector(out)) < 0:
        v.reverse()
    b = store(m)
    b.faces.new([b.verts.new(XF @ p) for p in v])


# ---------------------------------------------------------------- what is solid (the local frame turned about the vertical only)
def _turned(x, y):
    s = XF.to_scale().x
    p = XF @ Vector((x, y, 0))
    ex = XF.to_3x3() @ Vector((1, 0, 0))
    return p, s, math.degrees(math.atan2(ex.y, ex.x))


def sbox(x, y, z, yaw=0.0, kind='box'):
    p, s, turn = _turned(sum(x) / 2, sum(y) / 2)
    hx, hy = (x[1] - x[0]) / 2 * s, (y[1] - y[0]) / 2 * s
    a = (turn + yaw + 180) % 360 - 180
    z = (z[0] * s + p.z, z[1] * s + p.z)
    if kind == 'box':
        a = (a + 90) % 180 - 90
        if abs(abs(a) - 90) < 0.05:
            hx, hy, a = hy, hx, 0.0
    a = 0.0 if abs(a) < 0.05 else a
    SOLIDS[G].append((kind, (p.x - hx, p.x + hx), (p.y - hy, p.y + hy), z, a))


def scyl(x, y, r, z):
    p, s, _ = _turned(x, y)
    SOLIDS[G].append(('cyl', (round(p.x, 2), round(p.y, 2)), round(r * s, 2), (round(z[0] * s + p.z, 2), round(z[1] * s + p.z, 2))))


def lamp(p, rng, bright, colour, watt, lantern=False):
    LAMPS[G].append((tuple(round(q, 1) for q in XF @ Vector(p)), rng, bright, colour, watt, lantern))


# ---------------------------------------------------------------- snow, ice
def cap(x, y, z, t=0.9, over=0.35, seed=1):
    """A pad of snow lying on a level top: x, y ranges, the top's height."""
    rr = random.Random(seed)
    i = min(x[1] - x[0], y[1] - y[0]) * 0.2
    hull('snieg', [(px, py, z - 0.12) for px in (x[0] - over, x[1] + over) for py in (y[0] - over, y[1] + over)] +
         [(px, py, z + t * rr.uniform(0.8, 1.15)) for px in (x[0] + i, x[1] - i) for py in (y[0] + i, y[1] - i)])


def drift(x, y, rx, ry, h, seed, rz_=0.0, m='snieg'):
    """Snow blown together on the ground."""
    rr = random.Random(seed)
    n = 9
    k = [rr.uniform(0.82, 1.1) for _ in range(n)]
    M = mtx((x, y, 0), (0, 0, rz_))

    def r_(q, z, ox=0.0):
        return [M @ Vector((ox + rx * q * k[i] * math.cos(2 * PI * i / n), ry * q * k[i] * math.sin(2 * PI * i / n), z)) for i in range(n)]
    loft(m, [r_(1.0, -0.4), r_(0.62, h * 0.62, rx * 0.05), [M @ Vector((rx * 0.12, 0, h))]])


def icicle(x, y, z, L, r, m='lod'):
    loft(m, [[(x + r * math.cos(a), y + r * math.sin(a), z + 0.1) for a in (0.3, 2.4, 4.5)], [(x, y, z - L)]])


def fringe(a, b_, seed, gap=1.6, l0=1.0, l1=4.5, r=0.32):
    """A row of icicles under the edge a -> b."""
    rr = random.Random(seed)
    a, b_ = Vector(a), Vector(b_)
    n = max(1, int((b_ - a).length / gap))
    for i in range(n):
        if rr.random() < 0.3:
            continue
        p = a.lerp(b_, (i + rr.uniform(0.2, 0.8)) / n)
        L = l0 + (l1 - l0) * rr.random() ** 2
        icicle(p.x, p.y, p.z, L, r * (0.7 + L / l1 * 0.6), ICE[rr.random() < 0.3])


def crystal(p, d, L, r, m='lod', n=5, seed=0, tip=0.3):
    """One shard of ice from p along d."""
    d = Vector(d).normalized()
    q = Matrix.Translation(Vector(p)) @ d.to_track_quat('Z', 'Y').to_matrix().to_4x4()
    rr = random.Random(seed)
    a0 = rr.uniform(0, 1)
    c0, c1 = ring((0, 0), r * 0.82, n, 0, a0), ring((0, 0), r, n, L * (1 - tip), a0)
    c1 = [(x, y, z + x * 0.25 * rr.uniform(0.4, 1.0)) for x, y, z in c1]
    loft(m, [[q @ Vector(v) for v in c0], [q @ Vector(v) for v in c1], [q @ Vector((r * 0.15, 0, L))]])


def burst(x, y, z, seed, n=7, h=16.0, r=2.6, spread=0.55, glow=True, solid=True, mats=ICE, az=None, fan=2 * PI):
    """Shards that broke out of the ground (or a wall): the middle one the tallest."""
    rr = random.Random(seed)
    for k in range(n):
        a = rr.uniform(0, 6.28) if k == 0 else (az or 0.0) + fan * (k / n - 0.5) + rr.uniform(-0.2, 0.2)
        s = 0.12 if k == 0 else spread * rr.uniform(0.6, 1.25)
        L = h * (1.0 if k == 0 else rr.uniform(0.42, 0.8))
        o = 0 if k == 0 else r * rr.uniform(0.5, 1.1)
        crystal((x + o * math.cos(a), y + o * math.sin(a), z - 1.2), (math.cos(a) * s, math.sin(a) * s, 1), L + 1.2, r * (1.0 if k == 0 else rr.uniform(0.5, 0.8)),
                'blask' if glow and k == n - 1 else mats[(k + seed) % len(mats)], 6 if k == 0 else 5, seed * 7 + k)
    if solid:
        scyl(x, y, round(r * 1.9, 2), (0, round(z + h * 0.7, 1)))


def flow(a, b_, w, seed, m='lod2', bulge=1.4, n=6):
    """Water frozen as it ran down a face: a from the lip down to b, w wide; the side it bulges to is a -> b's horizontal lean."""
    a, b_ = Vector(a), Vector(b_)
    rr = random.Random(seed)
    d = b_ - a
    side = Vector((d.x, d.y, 0)).normalized() if Vector((d.x, d.y, 0)).length > 0.01 else Vector((0, -1, 0))
    t = Vector((-side.y, side.x, 0))
    rings = []
    for i in range(n + 1):
        f = i / n
        p = Vector((a.x + d.x * f ** 2.2, a.y + d.y * f ** 2.2, a.z + d.z * f))
        q = w / 2 * (0.75 + 0.25 * math.sin(f * 5 + seed)) * (1 + 0.45 * f ** 3)
        e = bulge * (0.7 + 0.5 * f + rr.uniform(-0.15, 0.25))
        rings.append([p + t * (q * u) + side * (e * v) for u, v in ((-1, -0.3), (-0.75, 0.55), (-0.3, 0.75 + rr.uniform(-0.2, 0.3)), (0.25, 0.8 + rr.uniform(-0.2, 0.3)), (0.8, 0.5), (1, -0.3))])
    loft(m, rings)


# ---------------------------------------------------------------- the sign: the Ice Crown
def sign(M, size, mat='znak', lift=0.12):
    """Five shards on a bent band, on the local XZ plane of M, facing local -Y; size: its width."""
    o = M.to_3x3() @ Vector((0, -1, 0))

    def q(p):
        quad(mat, [M @ Vector((x * size, -lift, z * size)) for x, z in p], o)
    # (the points stand shoulder to shoulder on the band: a crown's jagged edge, not a row of candles)
    def band(x):
        return -0.27 + 0.36 * x * x
    xs = [-0.5, -0.31, -0.115, 0.115, 0.31, 0.5]
    for k, (tx, h) in enumerate(((-0.52, 0.40), (-0.25, 0.42), (0, 0.66), (0.25, 0.42), (0.52, 0.40))):
        a, b_ = xs[k], xs[k + 1]
        za, zb = band(a) + 0.13, band(b_) + 0.13
        m_ = (a + b_) / 2
        q([(a, za), (b_, zb), (b_ * 0.35 + tx * 0.65, zb + h * 0.5), (tx, max(za, zb) + h), (a * 0.35 + tx * 0.65, za + h * 0.5)])
        q([(a, band(a) - 0.05), (b_, band(b_) - 0.05), (b_, band(b_) + 0.08), (m_, band(m_) + 0.08), (a, band(a) + 0.08)])


def banner(M, w, h, seed, mat='granat', signed=True):
    """A torn banner flat on a wall: M's origin is the middle of its upper edge, it hangs down local -Z and looks to -Y."""
    rr = random.Random(seed)
    n = 4
    xs = [-w / 2 + w * i / n for i in range(n + 1)]
    dep = [0.5 if i % 2 else 0.25 for i in range(n + 1)]
    low = [-h * (rr.uniform(0.78, 0.88) if i % 2 else rr.uniform(0.92, 1.05)) for i in range(n + 1)]
    o = M.to_3x3() @ Vector((0, -1, 0))
    for i in range(n):
        f = [(xs[i], -dep[i], 0), (xs[i + 1], -dep[i + 1], 0), (xs[i + 1], -dep[i + 1] - 0.4, low[i + 1]), (xs[i], -dep[i] - 0.4, low[i])]
        quad(mat if i % 2 == 0 else mat + '2', [M @ Vector(p) for p in f], o)
    beam('metal', M @ Vector((-w * 0.58, -0.3, 0.2)), M @ Vector((w * 0.58, -0.3, 0.2)), 0.7)
    if signed:
        sign(M @ Matrix.Translation((0, -0.95, -h * 0.42)), w * 0.74)


# ---------------------------------------------------------------- walls
def ashlar(L, face, out, z0, z1, seed, n, w=(3.0, 6.0)):
    """Single stones standing a little proud of a wall's face (local x along it, the face at y = face, looking to `out`)."""
    rr = random.Random(seed)
    for _ in range(n):
        s, h = rr.uniform(*w), rr.choice((1.8, 2.3))
        x, z = rr.uniform(-L / 2 + s, L / 2 - s), z0 + round(rr.uniform(0, z1 - z0) / 2.6) * 2.6
        y = sorted((face - out * 0.3, face + out * 0.38))
        boxr(KAM[1 + rr.randrange(2)], (x - s / 2, x + s / 2), y, (z, z + h))


def merlons(x0, x1, y, z, seed, step=7.4, size=(3.9, 2.4, 4.0), ruin=0.1, m=None):
    rr = random.Random(seed)
    n = max(1, round((x1 - x0) / step))
    for i in range(n):
        x = x0 + (x1 - x0) * (i + 0.5) / n
        h = size[2] * (rr.uniform(0.3, 0.6) if rr.random() < ruin else rr.uniform(0.92, 1.05))
        boxr(m or KAM[rr.randrange(2)], (x - size[0] / 2, x + size[0] / 2), (y - size[1] / 2, y + size[1] / 2), (z - 0.3, z + h))
        cap((x - size[0] / 2, x + size[0] / 2), (y - size[1] / 2, y + size[1] / 2), z + h, 0.8, 0.25, seed * 9 + i)


def wall(a, b_, h, seed, out=1, thick=3.2, buttress=2, solid=True, stones=1.0, inner=True, ice=0, piers=2):
    """A curtain wall of pale ashlar from a to b; `out`: the side (right of a -> b: 1) its battlement and buttresses stand."""
    rr = random.Random(seed)
    a, b_ = Vector(a), Vector(b_)
    d = b_ - a
    L = d.length
    m = (a + b_) / 2
    with place((m.x, m.y, 0), math.atan2(d.y, d.x) + (0 if out > 0 else PI)):      # local -Y is outside
        T = thick
        hull('kam', [(x, y, z) for x in (-L / 2, L / 2) for y, z in ((-T - 1.4, -1), (-T, 9), (-T, h), (T, h), (T, 6), (T + 0.7, -1))])
        hull('cokol', [(x, y, z) for x in (-L / 2, L / 2) for y, z in ((-T - 1.9, -1), (-T - 1.6, 2.6), (T + 1.0, 2.2), (T + 1.2, -1))])
        for y in (-T - 0.3, T + 0.1):
            boxr('kam2', (-L / 2, L / 2), (y - 0.55, y + 0.55), (h - 3.4, h - 2.2))
        merlons(-L / 2 + 1, L / 2 - 1, -T + 1.0, h, seed + 1)
        n = max(1, round(L / 22))
        for i in range(n):
            x0, x1 = -L / 2 + L * i / n, -L / 2 + L * (i + 1) / n
            cap((x0 + 0.4, x1 - 0.4), (-T + 2.6, T + 0.2), h, rr.uniform(0.9, 1.6), 0.0, seed * 5 + i)
        ashlar(L, -T, -1, 10, h - 6, seed + 2, int(L / 8 * stones))
        ashlar(L, T, 1, 7, h - 6, seed + 3, int(L / 6 * stones))
        for i in range(piers):       # flat piers on the courtyard's side, snow on their shoulders
            x = -L / 2 + L * (i + 0.5) / piers
            hull('kam3', [(x + e, y, z) for e in (-1.7, 1.7) for y, z in ((T - 0.2, h - 6), (T + 1.3, h - 8), (T + 1.7, -1), (T - 0.2, -1))])
            hull('snieg', [(x + e, y, z) for e in (-1.7, 1.7) for y, z in ((T - 0.1, h - 6.1), (T + 1.5, h - 8.1), (T - 0.1, h - 4.4))])
        for i in range(buttress):
            x = -L / 2 + L * (i + 0.5) / buttress + rr.uniform(-2, 2)
            hull('kam3', [(x + s * w, y, z) for s in (-1, 1) for w, y, z in ((2.6, -T, h - 5), (2.6, -T - 5.2, -1), (2.4, -T - 4.6, 9), (2.0, -T - 2.0, h * 0.62), (2.6, -T, -1))])
            hull('snieg', [(x + s * 2.2, y, z) for s in (-1, 1) for y, z in ((-T + 0.1, h - 4.2), (-T - 2.1, h * 0.62 + 0.9), (-T - 2.4, h * 0.62 - 0.4), (-T + 0.1, h - 6))])
        fringe((-L / 2, -T - 0.7, h - 3.4), (L / 2, -T - 0.7, h - 3.4), seed + 4, 2.4)
        if inner:
            fringe((-L / 2, T + 0.5, h - 3.4), (L / 2, T + 0.5, h - 3.4), seed + 5, 2.2)
        for i in range(max(1, round(L / 24))):
            drift(rr.uniform(-L / 2 + 6, L / 2 - 6), T + 0.8, rr.uniform(8, 13), rr.uniform(3.0, 4.6), rr.uniform(2.4, 4.4), seed * 3 + i)
            drift(rr.uniform(-L / 2 + 6, L / 2 - 6), -T - 2.4, rr.uniform(8, 13), rr.uniform(4, 6), rr.uniform(3, 5), seed * 3 + i + 40)
        for i in range(ice):        # water that ran over the wall and froze
            x = rr.uniform(-L * 0.3, L * 0.3)
            for k in range(3):
                flow((x + k * 3.4 - 3.4, T - 0.4, h + 0.6 - k % 2), (x + k * 3.4 - 3.4, T + 2.6, -0.5), rr.uniform(3.4, 5), seed * 11 + k, ICE[k % 3], 1.5, 4)
        if solid:
            sbox((-L / 2, L / 2), (-T - 1.6, T + 0.9), (0, h))


def inner_banner(a, b_, t, z, w, h, thick=3.2):
    """A banner on a wall's face towards the courtyards."""
    a, b_ = Vector(a), Vector(b_)
    p = a.lerp(b_, t)
    d = (b_ - a).normalized()
    n = Vector((-d.y, d.x))
    if n.dot(Vector((0, 0)) - p) < 0:
        n = -n
    p = p + n * (thick + 0.9)
    banner(mtx((p.x, p.y, z), (0, 0, math.atan2(n.x, -n.y))), w, h, int(abs(p.x) + t * 100))


# ---------------------------------------------------------------- towers: four kinds
def slits(x, y, r, z, angles, w=1.1, h=5.0, glow='mrok'):
    for a in angles:
        with place((x + r * math.cos(a), y + r * math.sin(a), z), a + PI / 2):
            quad(glow, [(-w / 2, -0.08, -h / 2), (w / 2, -0.08, -h / 2), (w / 2, -0.08, h / 2), (-w / 2, -0.08, h / 2)], (0, -1, 0))
            for s in (-1, 1):
                boxr('kam2', sorted((s * w / 2, s * (w / 2 + 0.7))), (-0.35, 0.5), (-h / 2 - 0.3, h / 2 + 0.3))
            boxr('kam3', (-w / 2 - 1.0, w / 2 + 1.0), (-0.5, 0.5), (h / 2, h / 2 + 0.9))
            boxr('snieg', (-w / 2 - 0.9, w / 2 + 0.9), (-0.7, 0.5), (-h / 2 - 0.9, -h / 2 - 0.2))


def cone_roof(c, r, z, h, seed, n=10, rows=3, tip=(0, 0), snow=0.62, orb=True):
    """Blue slates in rows, the upper part under snow, a steel point."""
    rr = random.Random(seed)
    a0 = rr.uniform(0, 1)

    def at(t):
        return (c[0] + tip[0] * t, c[1] + tip[1] * t), r * (1 - t) * (1 - 0.25 * t * (1 - t) * 2)
    for k in range(rows):
        t0, t1 = k / rows, (k + 1) / rows
        (p, q), (p1, q1) = at(t0), at(t1)
        white = t0 > 1 - snow - 0.01
        e = 0.5 if not white else 0.9
        m = 'snieg' if white else LUP[k % 3]
        low = [(x, y, z + h * t0 + (rr.uniform(-1.4, 0.2) if white else -0.4)) for x, y, _ in ring(p, q + e, n, 0, a0)]
        under = ring(p, max(0.2, q - 0.9), n, z + h * t0 - 0.9, a0)
        loft(m, [under, low, [(p1[0], p1[1], z + h)] if k == rows - 1 else ring(p1, q1, n, z + h * t1, a0)])
    if orb:
        x, y = c[0] + tip[0], c[1] + tip[1]
        loft('metal', [ring((x, y), 0.55, 4, z + h - 2), [(x, y, z + h + 5)]])


def machicolation(c, r0, r1, z, h, n, seed, step=1):
    """The overhanging head of a round tower: brackets, a drum, merlons with snow, icicles."""
    x, y = c
    loft('kam3', [ring(c, r0, n, z - 3.6), ring(c, r1, n, z)])
    loft('kam2', [ring(c, r1, n, z), ring(c, r1, n, z + h)])
    loft('snieg', [ring(c, r1 - 0.6, n, z + h - 0.1), ring(c, r1 - 2.4, n, z + h + 1.2)])
    rr = random.Random(seed)
    for i in range(0, n, step):
        a = 2 * PI * (i + 1.0) / n
        w = r1 * math.pi / n * 0.62
        hh = 3.8 * (rr.uniform(0.35, 0.6) if rr.random() < 0.15 else 1)
        with place((x + (r1 * math.cos(PI / n) - 1.0) * math.cos(a), y + (r1 * math.cos(PI / n) - 1.0) * math.sin(a), z + h), a + PI / 2):
            boxr(KAM[i % 2], (-w, w), (-1.1, 1.1), (-0.3, hh))
            cap((-w, w), (-1.1, 1.1), hh, 0.8, 0.2, seed + i)
    for i in range(n):
        p, q = ring(c, r1 - 0.2, n, z)[i], ring(c, r1 - 0.2, n, z)[(i + 1) % n]
        fringe(p, q, seed * 3 + i, 2.6, 1.2, 5.0, 0.36)


def tower_round(x, y, r, h, hr, seed, solid=True, glow=(0, 2), roof=True):
    """Kind 1: a round tower with an overhanging battlement and a slate cone in its middle."""
    n = 12
    loft('cokol', [ring((x, y), r * 1.16, n, -1), ring((x, y), r * 1.1, n, 3)])
    loft('kam', [ring((x, y), r * 1.08, n, 0), ring((x, y), r, n, 12), ring((x, y), r * 0.96, n, h)])
    for z in (h * 0.36, h * 0.68):
        loft('kam2', [ring((x, y), r + 0.35, n, z), ring((x, y), r + 0.3, n, z + 1.1)])
    machicolation((x, y), r * 0.95, r * 1.18, h, 5.0, n, seed)
    rr = random.Random(seed)
    for i in range(7):
        a = 2 * PI * (rr.randrange(n) + 1) / n
        with place((x + r * 0.97 * math.cos(a), y + r * 0.97 * math.sin(a), rr.uniform(6, h - 8)), a + PI / 2):
            boxr(KAM[1 + i % 2], (-1.9, 1.9), (-0.45, 1.0), (0, 2.2))
    slits(x, y, r * 0.955, h * 0.53, [2 * PI * (k * 3 + 1) / n for k in range(4)])
    if roof:
        loft('kam3', [ring((x, y), r * 0.78, 10, h + 4), ring((x, y), r * 0.74, 10, h + 13)])
        slits(x, y, r * 0.735, h + 9.4, [2 * PI * (k * 2 + 1.5) / 10 for k in range(5)], 1.5, 3.8, 'okno')
        cone_roof((x, y), r * 1.0, h + 12.6, hr, seed, 10, 3, (rr.uniform(-1, 1), rr.uniform(-1, 1)))
    for k in range(3):
        a = rr.uniform(0, 6.28)
        drift(x + r * 1.15 * math.cos(a), y + r * 1.15 * math.sin(a), 6, 4, 3, seed + k, a + PI / 2)
    if solid:
        scyl(x, y, round(r * 1.14, 2), (0, h + 5))


def tower_square(x, y, r, h, hr, seed, rz_=0.0, solid=True):
    """Kind 2: a square tower with corner piers, a jettied timber storey under a steep snowed hip roof."""
    rr = random.Random(seed)
    with place((x, y, 0), rz_):
        q = r * 0.92
        hull('cokol', [(sx * (q + 1.6), sy * (q + 1.6), -1) for sx in (-1, 1) for sy in (-1, 1)] + [(sx * (q + 1.0), sy * (q + 1.0), 4) for sx in (-1, 1) for sy in (-1, 1)])
        boxr('kam', (-q, q), (-q, q), (0, h))
        for sx in (-1, 1):
            for sy in (-1, 1):
                boxr('kam3', sorted((sx * (q - 2.4), sx * (q + 0.7))), sorted((sy * (q - 2.4), sy * (q + 0.7))), (0, h - 5))
                beam('belki', (sx * (q - 1), sy * (q - 1), h - 6), (sx * (q + 2.6), sy * (q + 2.6), h + 0.4), 1.2)
                beam('belki', (sx * (q + 2.3), sy * (q + 2.3), h), (sx * (q + 2.3), sy * (q + 2.3), h + 12.4), 1.4)
        w = q + 2.2
        boxr('deski', (-w, w), (-w, w), (h, h + 12))
        for z in (h + 0.3, h + 5.0, h + 11.7):
            for s in (-1, 1):
                beam('belki', (-w - 0.6, s * w, z), (w + 0.6, s * w, z), 1.1)
                beam('belki', (s * w, -w - 0.6, z), (s * w, w + 0.6, z), 1.1)
        for k in range(4):
            with place((0, 0, 0), k * PI / 2):
                for X in (-w * 0.42, w * 0.42):
                    boxr('okno' if (k + seed) % 2 else 'mrok', (X - 1.3, X + 1.3), (-w - 0.25, -w + 0.3), (h + 6.3, h + 9.8))
                    for e in (-1.5, 1.5):
                        boxr('belki', (X + e - 0.25, X + e + 0.25), (-w - 0.55, -w), (h + 5, h + 10.4))
                ashlar(2 * q - 6, -q, -1, 6, h - 10, seed * 5 + k, 4)
                quad('mrok', [(-0.6, -q - 0.1, h * 0.5), (0.6, -q - 0.1, h * 0.5), (0.6, -q - 0.1, h * 0.5 + 5), (-0.6, -q - 0.1, h * 0.5 + 5)], (0, -1, 0))
                fringe((-w - 1, -w - 1.8, h + 11.6), (w + 1, -w - 1.8, h + 11.6), seed * 7 + k, 2.0, 1.0, 4.0, 0.3)
        e = w + 2.4
        z = h + 11.6
        # slates under a blanket of snow that has slid off along the eaves
        hull(LUP[seed % 3], [(sx * e, sy * e, z) for sx in (-1, 1) for sy in (-1, 1)] + [(sx * e, sy * e, z + 0.9) for sx in (-1, 1) for sy in (-1, 1)] + [(sx * 2.2, 0, z + hr) for sx in (-1, 1)])
        hull('snieg', [(sx * e * 0.80, sy * e * 0.80, z + hr * 0.17 + rr.uniform(0, 0.8)) for sx in (-1, 1) for sy in (-1, 1)] +
             [(sx * e * 0.78, sy * e * 0.78, z + hr * 0.17 + 2.4) for sx in (-1, 1) for sy in (-1, 1)] + [(sx * 2.9, sy * 0.4, z + hr + 1.0) for sx in (-1, 1) for sy in (-1, 1)])
        for s in (-1, 1):
            loft('metal', [ring((s * 2.2, 0), 0.5, 4, z + hr - 1), [(s * 2.6, 0, z + hr + 6)]])
        drift(q + 1.5, 0, 4.5, 8, 3.4, seed)
        drift(-3, -q - 1.5, 8, 4.5, 3.0, seed + 1)
        if solid:
            sbox((-q - 1.2, q + 1.2), (-q - 1.2, q + 1.2), (0, h + 12))


def tower_broken(x, y, r, h, seed, away=0.0, solid=True):
    """Kind 3: a tower the ice has burst: a ring of standing masonry of uneven height round great shards, a frozen fall on `away`'s side."""
    rr = random.Random(seed)
    n = 12
    loft('cokol', [ring((x, y), r * 1.18, n, -1), ring((x, y), r * 1.12, n, 3.4)])
    tops = [h * (0.98 - 0.52 * max(0.0, math.cos(2 * PI * (i + 1.0) / n - away)) ** 1.3 - (0.10 if i % 3 == 1 else 0) + rr.uniform(-0.03, 0.03)) for i in range(n)]
    A, B = ring((x, y), r * 1.05, n), ring((x, y), r * 0.72, n)
    for i in range(n):
        j = (i + 1) % n
        t = tops[i]
        hull(KAM[(i * 2 + seed) % 3 if i % 2 else 0], [(*A[i][:2], -1), (*A[j][:2], -1), (*B[i][:2], -1), (*B[j][:2], -1),
                                                      (*A[i][:2], t + rr.uniform(-1.6, 1.6)), (*A[j][:2], t + rr.uniform(-1.6, 1.6)), (*B[i][:2], t), (*B[j][:2], t + 0.8)])
        ma = 2 * PI * (i + 1.0) / n
        with place((x + r * 0.87 * math.cos(ma), y + r * 0.87 * math.sin(ma), 0), ma + PI / 2):
            cap((-r * 0.2, r * 0.2), (-r * 0.12, r * 0.12), t + 0.6, 1.3, 0.2, seed + i)
    loft('lod3', [ring((x, y), r * 0.74, 9, 2), ring((x, y), r * 0.6, 9, h * 0.74), [(x, y, h * 0.86)]])
    burst(x, y, h * 0.55, seed + 3, 8, h * 0.95, r * 0.42, 0.42, True, False)
    ca, sa = math.cos(away), math.sin(away)
    for k in range(4):
        o = (k - 1.5) * r * 0.42
        flow((x + ca * r * 0.9 - sa * o, y + sa * r * 0.9 + ca * o, h * (0.52 + 0.05 * (k % 2))), (x + ca * r * 1.6 - sa * o * 1.3, y + sa * r * 1.6 + ca * o * 1.3, -0.6), r * 0.5, seed + 10 + k, ICE[k % 3], 1.8, 5)
    for k in range(5):
        a = away + rr.uniform(-1.3, 1.3)
        d = r * rr.uniform(1.5, 1.9)
        rock(KAM[k % 3], (x + d * math.cos(a), y + d * math.sin(a), 0.4), (2.4, 2.0, 1.7), seed * 3 + k, 9)
    for a in (away + 2.0, away + 3.6):
        slits(x, y, r * 1.02, h * 0.5, [2 * PI * (round((a % (2 * PI)) / (2 * PI) * n)) / n])
    if solid:
        scyl(x, y, round(r * 1.14, 2), (0, round(h * 0.55, 1)))
        scyl(x, y, round(r * 0.8, 2), (round(h * 0.55, 1), round(h * 1.1, 1)))


def tower_lantern(x, y, r, h, seed, solid=True, light=True):
    """Kind 4: a slender eight-sided tower that carries a cold light: a glowing shard between eight posts under a snowed cap."""
    n = 8
    loft('cokol', [ring((x, y), r * 1.24, n, -1), ring((x, y), r * 1.14, n, 4)])
    loft('kam', [ring((x, y), r * 1.06, n, 0), ring((x, y), r * 0.82, n, h)])
    for i in range(n):
        A, B = ring((x, y), r * 1.1, n, 0)[i], ring((x, y), r * 0.86, n, h)[i]
        beam('kam3', (*A[:2], -1), B, 1.7)
    for z, q in ((h * 0.3, 0.99), (h * 0.62, 0.92)):
        loft('kam2', [ring((x, y), r * q + 0.7, n, z), ring((x, y), r * q + 0.6, n, z + 1.3)])
    slits(x, y, r * 0.86, h * 0.46, [2 * PI * (k * 2 + 1) / n for k in range(4)], 1.2, 6, 'blask')
    loft('kam3', [ring((x, y), r * 0.84, n, h - 2.5), ring((x, y), r * 1.22, n, h)])
    loft('kam2', [ring((x, y), r * 1.22, n, h), ring((x, y), r * 1.2, n, h + 1.6)])
    loft('snieg', [ring((x, y), r * 1.12, n, h + 1.5), ring((x, y), r * 0.7, n, h + 2.6)])
    H = h + 15
    for i in range(n):
        p = ring((x, y), r * 0.98, n)[i]
        beam(KAM[i % 2], (*p[:2], h + 1), (*p[:2], H + 0.5), 1.5)
    crystal((x, y, h + 1.4), (0.03, 0.02, 1), 13.0, r * 0.34, 'blask', 6, seed, 0.4)
    for k in range(4):
        a = k * 1.57 + 0.5
        crystal((x + 1.6 * math.cos(a), y + 1.6 * math.sin(a), h + 1.2), (math.cos(a) * 0.4, math.sin(a) * 0.4, 1), 6.5, r * 0.17, ICE[k % 2], 5, seed + k)
    loft('kam2', [ring((x, y), r * 1.05, n, H), ring((x, y), r * 1.22, n, H + 1.8)])
    loft('lupek', [ring((x, y), r * 1.32, n, H + 1.6), ring((x, y), r * 0.86, n, H + 5.5)])
    loft('snieg', [ring((x, y), r * 1.02, n, H + 4.2), ring((x, y), r * 0.5, n, H + 9), [(x, y, H + 15)]])
    loft('metal', [ring((x, y), 0.5, 4, H + 13), [(x, y, H + 21)]])
    for i in range(n):
        R_ = ring((x, y), r * 1.26, n, H + 1.7)
        fringe(R_[i], R_[(i + 1) % n], seed * 3 + i, 1.7, 1, 4, 0.3)
    if light:
        lamp((x, y, h + 9), 46, 1.8, COLD, 1300)
    drift(x + r, y, 4, 7, 3.4, seed)
    drift(x - 2, y - r - 1, 8, 4, 3.0, seed + 1)
    if solid:
        scyl(x, y, round(r * 1.16, 2), (0, h + 16))


# ---------------------------------------------------------------- fires, knights, props
def flames(c, r, h, seed, n=5):
    rr = random.Random(seed)
    x, y, z = c
    for k in range(n):
        a = 2 * PI * k / n + rr.uniform(-0.3, 0.3)
        q = r * (rr.uniform(0.45, 0.7) if k else 0)
        hh = h * (rr.uniform(0.45, 0.8) if k else 1.0)
        b = r * rr.uniform(0.34, 0.46)
        px, py = x + q * math.cos(a), y + q * math.sin(a)
        lx, ly = rr.uniform(-0.12, 0.12) * h, rr.uniform(-0.12, 0.12) * h
        loft('plomien' if k % 3 == 0 else 'ogien', [ring((px, py), b * 0.6, 5, z), ring((px, py), b, 5, z + hh * 0.28), [(px + lx, py + ly, z + hh)]])


def brazier(x, y, z, s, seed, light=36, solid=True, post=3.4):
    """A steel bowl of warm fire on a square stone post."""
    with place((x, y, z), 0.0, s=s):
        boxr('cokol', (-1.5, 1.5), (-1.5, 1.5), (-0.5, 0.8))
        hull('kam', [(sx * a, sy * a, q) for sx in (-1, 1) for sy in (-1, 1) for a, q in ((1.1, 0.7), (0.8, post))])
        loft('metal', [ring((0, 0), 0.8, 8, post), ring((0, 0), 2.0, 8, post + 1.5)])
        loft('stal2', [ring((0, 0), 2.1, 8, post + 1.4), ring((0, 0), 2.1, 8, post + 1.9)])
        for k in range(4):
            a = PI / 4 + k * PI / 2
            crystal((1.9 * math.cos(a), 1.9 * math.sin(a), post + 1.3), (math.cos(a) * 0.35, math.sin(a) * 0.35, 1), 2.4, 0.22, 'stal2', 4)
        loft('zar', [ring((0, 0), 1.7, 8, post + 1.7), ring((0, 0), 1.0, 8, post + 2.2)])
        flames((0, 0, post + 1.9), 1.4, 4.4, seed)
        if light:
            lamp((0, 0, post + 4.5), light, 1.8, WARM, light * 26)
        if solid:
            scyl(0, 0, 1.7, (0, post + 1.9))


def knight(x, y, z, yaw, s, seed=0, m='posag', m2='posag2', weapon='spear', broken=0, snow=True, shield=True, eyes=None):
    """A knight of the hold, about 6.6 high, front -Y: plate, a long tabard, a helm with the ice crown's shards. broken 1: no
    head, 2: only the legs and the tabard's hem."""
    rr = random.Random(seed)
    if m == 'posag':
        carving(x, y, z, yaw, s, broken, shield, eyes is None)
    with place((x, y, z), yaw, s=s):
        for sx in (-1, 1):
            loft(m2, [ring((sx * 0.62, 0), 0.52, 5, 0), ring((sx * 0.58, 0), 0.5, 5, 2.4)])
            boxr(m2, sorted((sx * 0.2, sx * 1.05)), (-1.05, 0.5), (0, 0.5))
        top = 2.9 if broken == 2 else 4.9
        k = [(1.0 if i % 2 else 0.92) for i in range(8)]

        def r_(rx, ry, q):
            return [(rx * k[i] * math.cos(2 * PI * (i + .5) / 8), ry * k[i] * math.sin(2 * PI * (i + .5) / 8), q) for i in range(8)]
        if broken == 2:
            loft(m, [r_(1.35, 1.0, 1.1), r_(1.1, 0.8, 2.6), [(0.4, 0.2, 3.5)]])
            return
        loft(m, [r_(1.35, 1.0, 1.1), r_(1.0, 0.72, 2.9), r_(1.35, 0.9, 4.3), r_(0.7, 0.55, top)])
        loft('zloto' if m == 'stal' else m2, [r_(1.08, 0.8, 2.75), r_(1.08, 0.8, 3.1)])
        for sx in (-1, 1):
            hull(m2, [(sx * a, b, c) for a, b, c in ((1.0, -0.75, 4.2), (1.0, 0.75, 4.2), (2.05, -0.6, 3.9), (2.05, 0.6, 3.9), (1.0, -0.5, 5.05), (1.0, 0.5, 5.05), (1.7, 0, 5.0))])
        beam(m, (1.65, 0, 4.2), (1.95, -0.5, 2.9), 0.62)
        beam(m, (1.95, -0.5, 2.9), (1.75, -1.35, 3.0), 0.56)
        beam(m, (-1.65, 0, 4.2), (-1.8, -0.7, 2.9), 0.62)
        # the cloak behind
        hull(m2, [(sx * a, b, c) for sx in (-1, 1) for a, b, c in ((1.1, 0.7, 4.7), (1.5, 1.15, 0.5), (1.3, 0.8, 0.5), (1.0, 0.5, 4.7))])
        if not broken:
            loft(m2, [ring((0, 0), 0.62, 7, 4.8), ring((0, -0.05), 0.72, 7, 5.6), ring((0, 0), 0.6, 7, 6.2), [(0, 0.05, 6.6)]])
            boxr(eyes or 'mrok', (-0.46, 0.46), (-0.76, -0.55), (5.5, 5.68))
            for sx, h in ((-0.55, 1.0), (0, 1.5), (0.55, 1.0)):
                hull(m, [(sx + a, b, 6.0 if a else 6.0) for a in (-0.16, 0.16) for b in (-0.35, 0.1)] + [(sx * 1.3, -0.05, 6.0 + h)])
        elif snow:
            cap((-0.7, 0.7), (-0.5, 0.5), 4.85, 0.5, 0.1, seed)
        if weapon == 'spear':
            beam(m2, (1.8, -1.4, 0), (1.8, -1.4, 7.6), 0.26)
            hull('stal' if m == 'stal' else m, [(1.8 + a, -1.4 + b, c) for a, b, c in ((-0.38, 0, 8.1), (0.38, 0, 8.1), (0, -0.14, 8.1), (0, 0.14, 8.1), (0, 0, 9.6), (0, 0, 7.4))])
        elif weapon == 'axe':
            beam(m2, (1.8, -1.4, 0), (1.8, -1.4, 6.6), 0.3)
            hull('stal' if m == 'stal' else m, [(1.8 + a, -1.4 + b, c) for b in (-0.12, 0.12) for a, c in ((0.1, 6.3), (0.1, 5.3), (1.5, 6.9), (1.7, 5.8), (1.3, 4.7))])
        if shield:
            hull('granat' if m == 'stal' else m, [(-1.75 + a, -1.2 + b, c) for a, b, c in ((-1.05, 0.1, 4.6), (1.05, 0.1, 4.6), (0, -0.35, 4.7), (-1.0, 0.1, 2.8), (1.0, 0.1, 2.8), (0, -0.35, 2.8), (0, 0, 1.2), (0, 0.25, 4.4), (0, 0.25, 2.4))])
        if snow:
            for sx in (-1, 1):
                hull('snieg', [(sx * a, b, c) for a, b, c in ((1.05, -0.5, 5.02), (1.05, 0.5, 5.02), (1.95, 0, 4.6), (1.75, 0.45, 4.7), (1.75, -0.45, 4.7), (1.45, 0, 5.4))])


def crown_mark(m, x, y, z, w, d=0.12, lean=0.0):
    """The Ice Crown in low relief on a front at y: a bent band and five teeth."""
    for i in range(5):
        a = (i - 2) / 2
        h = w * (1.25 - 0.45 * abs(a))
        y0 = y + lean * abs(a)
        hull(m, [(x + a * w * 0.8 + q, y0 + e, z + w * 0.12) for q in (-w * 0.17, w * 0.17) for e in (-d, d)] + [(x + a * w * 0.95, y0, z + h)])
    hull(m, [(x + q, y + lean * (abs(q) / w) + e, z + c) for q in (-w, 0, w) for e in (-d, d) for c in (-w * 0.12, w * 0.2)])


def carving(x, y, z, yaw, s, broken, shield, glow):
    """What the sculptor cut into the stone knights: read from the road, in a dark, a middle and a pale stone (one light grey
    on snow burned out to plain white in the game). broken as knight()."""
    with place((x, y, z), yaw, s=s):
        # the snow that settled on the feet
        hull('snieg', [(a, b, c) for a, b, c in ((-1.5, -1.0, 0), (1.5, -1.0, 0), (1.6, 0.9, 0), (-1.6, 0.9, 0), (-0.8, -0.5, 0.55), (0.9, -0.4, 0.5), (0.6, 0.6, 0.7), (-0.7, 0.6, 0.65))])
        if broken == 2:
            return
        # the tabard's front panel with its pale hem, the pleats of the skirt on either side
        hull('posag2', [(a, b, c) for a, b, c in ((-0.55, -0.72, 2.8), (0.55, -0.72, 2.8), (-0.68, -1.16, 0.85), (0.68, -1.16, 0.85), (-0.55, -0.4, 2.8), (0.55, -0.4, 2.8), (-0.68, -0.7, 0.85), (0.68, -0.7, 0.85))])
        boxr('posag3', (-0.72, 0.72), (-1.22, -0.8), (0.72, 0.98))
        crown_mark('posag3', 0, -1.0, 1.45, 0.42, 0.13)
        for sx in (-1, 1):
            beam('posag2', (sx * 0.95, -0.62, 2.75), (sx * 1.18, -0.86, 1.1), 0.16)
            beam('posag2', (sx * 1.08, -0.1, 2.75), (sx * 1.42, -0.1, 1.1), 0.16)
            # greaves and knees
            hull('posag3', [(sx * 0.62 + a, b, c) for a, b, c in ((-0.4, -0.45, 1.0), (0.4, -0.45, 1.0), (0, -0.75, 1.15), (0, -0.62, 0.55), (-0.25, -0.4, 0.55), (0.25, -0.4, 0.55))])
            # the rims of the shoulder plates
            beam('posag3', (sx * 1.0, -0.84, 4.24), (sx * 2.08, -0.68, 3.92), 0.18)
            beam('posag3', (sx * 2.12, -0.66, 3.94), (sx * 2.12, 0.62, 3.94), 0.18)
            hull('posag3', [(sx * 1.9 + a, -0.55 + b, 2.85 + c) for a in (-0.4, 0.4) for b in (-0.4, 0.4) for c in (-0.2, 0.2)])       # gauntlet cuffs
        # the belt's buckle, the breastplate's keel and its lower edge
        boxr('posag3', (-0.34, 0.34), (-1.0, -0.6), (2.68, 3.16))
        hull('posag3', [(0, -1.08, 4.0), (-0.14, -0.86, 4.55), (0.14, -0.86, 4.55), (-0.16, -0.8, 3.2), (0.16, -0.8, 3.2), (0, -0.92, 3.2), (0, -0.3, 3.9)])
        for sx in (-1, 1):
            beam('posag2', (sx * 0.15, -0.95, 3.75), (sx * 1.05, -0.68, 4.05), 0.13)
        if not broken:
            # the helm: brow, nose guard, cheeks, and a cold light behind the slit
            boxr('posag3', (-0.66, 0.66), (-0.86, -0.4), (5.7, 5.92))
            boxr('posag3', (-0.1, 0.1), (-0.94, -0.5), (4.95, 5.75))
            for sx in (-1, 1):
                hull('posag', [(sx * a, b, c) for a, b, c in ((0.18, -0.86, 5.46), (0.62, -0.6, 5.46), (0.2, -0.8, 4.85), (0.5, -0.45, 4.85), (0.5, -0.2, 5.4), (0.2, -0.2, 5.0))])
            if glow:
                boxr('blask', (-0.44, 0.44), (-0.8, -0.55), (5.5, 5.68))
            hull('snieg', [(a, b, c) for a, b, c in ((-0.5, 0.1, 6.0), (0.5, 0.1, 6.0), (0.4, 0.6, 6.0), (-0.4, 0.6, 6.0), (0, 0.3, 6.75))])
        else:
            hull('posag2', [(-0.6, -0.4, 4.8), (0.6, -0.4, 4.8), (0.5, 0.5, 4.8), (-0.5, 0.5, 4.8), (0.35, 0.1, 5.5), (-0.3, -0.1, 5.05)])
        if shield:
            q = [(-2.8, -1.12, 4.62), (-0.7, -1.12, 4.62), (-0.75, -1.12, 2.8), (-1.75, -1.24, 1.15), (-2.75, -1.12, 2.8)]
            for a, b_ in zip(q, q[1:] + q[:1]):
                beam('posag3', a, b_, 0.24)
            hull('posag2', [(-1.75 + a, b, c) for a, b, c in ((-0.72, -1.36, 4.3), (0.72, -1.36, 4.3), (0, -1.62, 4.4), (-0.7, -1.36, 2.9), (0.7, -1.36, 2.9), (0, -1.62, 2.9), (0, -1.3, 1.75), (0, -1.1, 3.5))])
            crown_mark('blask' if glow else 'posag3', -1.75, -1.62, 3.05, 0.5, 0.1, 0.2)
        # ice hanging from the arm and the hem
        for a, b, c, h in ((1.75, -0.95, 2.75, 0.9), (1.95, -0.6, 2.7, 0.6), (-2.3, -1.0, 2.9, 0.7), (0.5, -1.05, 0.75, 0.5), (-0.4, -1.05, 0.75, 0.4)):
            hull('lod', [(a + 0.12 * math.cos(t), b + 0.12 * math.sin(t), c) for t in (0, 2.1, 4.2)] + [(a, b, c - h)])


def iced(x, y, yaw, seed, weapon='axe', s=1.15, tall=10.0):
    """A knight frozen where he stood, in a clear block of ice."""
    rr = random.Random(seed)
    knight(x, y, 0.3, yaw, s, seed, 'stal2', 'metal', weapon, 0, False, True, 'blask')
    lo = [(x + 5.0 * rr.uniform(0.88, 1.12) * math.cos(2 * PI * i / 7), y + 4.7 * rr.uniform(0.85, 1.15) * math.sin(2 * PI * i / 7)) for i in range(7)]
    hull('bryla', [(px, py, -0.4) for px, py in lo] + [(x + (px - x) * 0.92, y + (py - y) * 0.92, tall * rr.uniform(0.75, 0.95)) for px, py in lo] + [(x + rr.uniform(-1, 1), y, tall * 1.12)])
    for k in range(4):
        a = rr.uniform(0, 6.28)
        crystal((x + 4.6 * math.cos(a), y + 4.6 * math.sin(a), -0.6), (math.cos(a) * 0.5, math.sin(a) * 0.5, 1), rr.uniform(3, 5.5), 0.8, ICE[k % 3], 5, seed + k)
    scyl(x, y, 4.8, (0, tall))


def plinth(x, y, yaw, w, h, seed):
    with place((x, y, 0), yaw):
        boxr('cokol', (-w / 2 - 0.6, w / 2 + 0.6), (-w / 2 - 0.6, w / 2 + 0.6), (-3.0, 1.2))
        boxr('kam3', (-w / 2, w / 2), (-w / 2, w / 2), (1.0, h - 0.6))
        boxr('kam2', (-w / 2 - 0.4, w / 2 + 0.4), (-w / 2 - 0.4, w / 2 + 0.4), (h - 0.7, h))
        cap((-w / 2 - 0.2, w / 2 + 0.2), (w * 0.12, w / 2 + 0.2), h, 0.7, 0.1, seed)
        sbox((-w / 2 - 0.4, w / 2 + 0.4), (-w / 2 - 0.4, w / 2 + 0.4), (0, h))


def slab(x, y, rx, ry, rz_, seed, z=0.22, mats=PLY):
    rr = random.Random(seed)
    M = mtx((x, y, 0), (0, 0, rz_))
    pts = [(sx * rx * rr.uniform(0.9, 1.0), sy * ry * rr.uniform(0.9, 1.0)) for sx, sy in ((-1, -1), (1, -1), (1, 1), (-1, 1))]
    loft(mats[rr.randrange(len(mats))], [[M @ Vector((p[0] * 1.03, p[1] * 1.03, -0.3)) for p in pts], [M @ Vector((p[0], p[1], z)) for p in pts]])


def way(a, b_, half, seed, step=6.2, holes=0.15):
    """A paved road of dressed flags from a to b, some under the snow."""
    rr = random.Random(seed)
    a, b_ = Vector(a), Vector(b_)
    d = b_ - a
    n = max(1, round(d.length / step))
    t = d.normalized()
    q = Vector((-t.y, t.x))
    rows = max(1, round(half * 2 / step))
    for i in range(n):
        for k in range(rows):
            if rr.random() < holes:
                continue
            p = a + d * ((i + 0.5 + (0.25 if k % 2 else -0.25)) / n) + q * (-half + 2 * half * (k + 0.5) / rows)
            slab(p.x, p.y, step * 0.47, half / rows * 0.95, math.atan2(t.y, t.x), rr.randrange(10 ** 6), rr.uniform(0.12, 0.26))


def crates(x, y, yaw, seed):
    rr = random.Random(seed)
    with place((x, y, 0), yaw):
        for cx, cy, cz, s in ((0, 0, 0, 3.2), (3.5, 0.5, 0, 2.7), (0.6, 0.2, 3.2, 2.3)):
            a = rr.uniform(-0.2, 0.2)
            box('deski', (cx, cy, cz + s / 2), (s, s, s), (0, 0, a))
            box('belki', (cx, cy, cz + s * 0.82), (s * 1.08, s * 1.08, s * 0.16), (0, 0, a))
            if cz or cx > 1:
                with place((cx, cy, 0), a):
                    cap((-s / 2, s / 2), (-s / 2, s / 2), cz + s, 0.6, 0.15, seed)
        c = (-3.0, 0.6)
        loft('drewno', [ring(c, 1.1, 8, 0), ring(c, 1.45, 8, 1.6), ring(c, 1.1, 8, 3.2)])
        loft('metal', [ring(c, 1.38, 8, 0.8), ring(c, 1.44, 8, 1.2)])
        loft('snieg', [ring(c, 1.1, 8, 3.1), ring(c, 0.5, 8, 3.7)])
        sbox((-4.4, 4.9), (-1.7, 1.9), (0, 3.2))


def dummy(x, y, yaw, seed):
    """A training post without arms: a straw body on a post, an old helm, a shield before it, snow on its shoulders."""
    with place((x, y, 0), yaw):
        loft('belki', [ring((0, 0), 1.5, 6, -0.4), ring((0, 0), 1.1, 6, 0.9)])
        loft('drewno', [ring((0, 0), 0.5, 5, 0.5), ring((0, 0), 0.5, 5, 2.4)])
        loft('sloma', [ring((0, 0), 0.9, 8, 1.9), ring((0, 0), 1.5, 8, 3.4), ring((0, 0), 1.5, 8, 5.0), ring((0, 0), 0.6, 8, 5.9)])
        loft('futro', [ring((0, 0), 1.56, 8, 3.7), ring((0, 0), 1.56, 8, 4.2)])
        loft('snieg', [ring((0, 0), 1.35, 8, 5.2), ring((0, 0), 0.7, 8, 6.2)])
        loft('stal2', [ring((0, 0), 0.8, 7, 5.9), ring((0, 0), 0.95, 7, 6.8), ring((0, 0), 0.6, 7, 7.5), [(0, 0, 7.9)]])
        if seed % 2 == 0:
            with place((0, -1.5, 4.0), rx=PI / 2):
                loft('granat', [ring((0, 0), 1.6, 8, -0.1), ring((0, 0), 1.5, 8, 0.25)])
                loft('stal', [ring((0, 0), 0.6, 6, 0.2), ring((0, 0), 0.25, 6, 0.6)])
        scyl(0, 0, 1.6, (0, 7.5))


def target(x, y, yaw, seed):
    """An archery butt on its trestle, capped with snow."""
    with place((x, y, 0), yaw):
        for s in (-1, 1):
            beam('belki', (s * 2.4, -1.2, -0.3), (s * 1.0, 0.9, 7.4), 0.55)
        beam('belki', (0, 3.2, -0.3), (0, 0.8, 7.0), 0.55)
        with place((0, -0.5, 4.3), rx=PI / 2 - 0.25):
            loft('sloma', [ring((0, 0), 2.9, 10, -0.4), ring((0, 0), 2.9, 10, 0.4)])
            for r, m, z in ((2.2, 'granat', 0.44), (1.5, 'znak', 0.5), (0.75, 'granat', 0.56)):
                loft(m, [ring((0, 0), r, 10, 0.3), ring((0, 0), r, 10, z)])
        hull('snieg', [(a, b, c) for a, b, c in ((-1.8, 0.0, 6.6), (1.8, 0.0, 6.6), (-1.6, 1.0, 6.5), (1.6, 1.0, 6.5), (-0.6, 0.5, 7.9), (0.6, 0.5, 7.9))])
        sbox((-2.8, 2.8), (-1.6, 2.6), (0, 7.4))


def rack(x, y, yaw, seed):
    """Spears and axes in a rack."""
    rr = random.Random(seed)
    with place((x, y, 0), yaw):
        for s in (-1, 1):
            beam('belki', (s * 4.5, 0, -0.4), (s * 4.5, 0, 5.2), 0.8)
        for z in (1.4, 4.4):
            beam('drewno', (-5.0, 0, z), (5.0, 0, z), 0.55)
        cap((-5, 5), (-0.3, 0.3), 4.7, 0.5, 0.15, seed)
        for k in range(5):
            X = -3.4 + k * 1.7
            h = rr.uniform(7.0, 8.6)
            beam('deski', (X, -0.9, 0), (X, 0.45, h), 0.26)
            if k % 3 == 1:
                hull('stal', [(X + p, 0.42 + q, h - 0.3 + z) for p, z in ((-0.1, 0.3), (1.4, 0.7), (1.5, -1.0), (-0.1, -0.6)) for q in (-0.1, 0.1)])
            else:
                hull('stal', [(X, 0.45, h + 1.6), (X - 0.4, 0.45, h + 0.3), (X + 0.4, 0.45, h + 0.3), (X, 0.25, h), (X, 0.6, h)])
        sbox((-5.0, 5.0), (-1.0, 0.7), (0, 5.2))


def pine(x, y, h, seed, solid=True):
    """A fir bowed under snow."""
    rr = random.Random(seed)
    loft('belki', [ring((x, y), h * 0.045, 5, -1), ring((x, y), h * 0.03, 5, h * 0.3)])
    for k in range(3):
        t = k / 3
        r, z = h * 0.23 * (1 - t * 0.72), h * (0.16 + 0.27 * k)
        a0 = rr.random()
        loft('igly', [ring((x, y), r * 0.5, 7, z + 0.6, a0), ring((x, y), r, 7, z, a0), [(x, y, z + h * 0.42)]])
        loft('snieg', [ring((x, y), r * 0.82, 7, z + h * 0.06, a0), [(x, y, z + h * 0.44)]])
    if solid:
        scyl(x, y, round(h * 0.05 + 0.4, 2), (0, h * 0.7))


def longhouse(x, y, yaw, L, W, h, rise, seed, door=0.0, chimney=True, bank=1):
    """A stone house deep in snow: quoins, warm windows, boarded gables, a slate roof under a heavy blanket; the door on local -Y."""
    rr = random.Random(seed)
    with place((x, y, 0), yaw):
        hx, hy = L / 2, W / 2
        boxr('cokol', (-hx - 0.5, hx + 0.5), (-hy - 0.5, hy + 0.5), (-1, 2.0))
        boxr('kam', (-hx, hx), (-hy, hy), (0, h))
        for sx in (-1, 1):
            for sy in (-1, 1):
                boxr('kam3', sorted((sx * (hx - 1.6), sx * (hx + 0.5))), sorted((sy * (hy - 1.6), sy * (hy + 0.5))), (0, h))
            hull('deski', [(sx * (hx - 0.5) + d, yy, z) for d in (-0.4, 0.4) for yy, z in ((-hy, h - 0.2), (hy, h - 0.2), (0, h + rise - 0.8))])
            X = sx * (hx + 0.2)
            beam('belki', (X, -hy, h), (X, hy, h), 1.0)
            beam('belki', (X, 0, h), (X, 0, h + rise - 1), 0.9)
            for q in (-1, 1):
                beam('belki', (sx * (hx + 1.9), q * (hy + 2.0), h - 1.6), (sx * (hx + 1.9), 0, h + rise + 0.2), 1.0, 0.7)
        nb = max(2, round(L / 9))
        for sy in (-1, 1):
            for i in range(nb):
                X = -hx + L * (i + 0.5) / nb
                if sy < 0 and abs(X - door) < 4:
                    continue
                boxr('okno' if (i + seed) % 3 else 'mrok', (X - 1.1, X + 1.1), sorted((sy * (hy - 0.2), sy * (hy + 0.12))), (h * 0.42, h * 0.78))
                boxr('kam2', (X - 1.8, X + 1.8), sorted((sy * hy, sy * (hy + 0.5))), (h * 0.78, h * 0.78 + 0.9))
                boxr('kam2', (X - 1.8, X + 1.8), sorted((sy * hy, sy * (hy + 0.6))), (h * 0.42 - 0.8, h * 0.42))
        boxr('belki', (door - 2.8, door + 2.8), (-hy - 0.5, -hy + 0.2), (0, 8.4))
        boxr('deski', (door - 2.1, door + 2.1), (-hy - 0.75, -hy), (0, 7.6))
        for z in (1.8, 5.4):
            boxr('metal', (door - 2.1, door + 2.1), (-hy - 0.9, -hy), (z, z + 0.6))
        # the roof: slates at the eaves, snow above them
        for s in (-1, 1):
            def P(t, u, up):
                return (u * (hx + 1.8), s * (hy + 2.0) * (1 - t), h - 1.4 + (rise + 1.4) * t + up)
            hull(LUP[(seed + (s > 0)) % 3], [P(t, u, up) for t in (0, 1) for u in (-1, 1) for up in (-0.7, 0.4)])
            n = 3
            for i in range(n):
                u0, u1 = -1 + 2 * i / n, -1 + 2 * (i + 1) / n
                e = rr.uniform(0.04, 0.2)
                th = rr.uniform(1.5, 2.1)
                hull('snieg', [P(e, u * 0.99, 0.2) for u in (u0, u1)] + [P(e + 0.06, u * 0.99, th) for u in (u0, u1)] + [P(1, u * 0.99, q) for u in (u0, u1) for q in (0.2, 1.7)])
            fringe((-hx - 1.6, s * (hy + 1.9), h - 1.9), (hx + 1.6, s * (hy + 1.9), h - 1.9), seed * 3 + s, 1.5, 0.8, 3.6, 0.28)
        if chimney:
            boxr('kam3', (hx * 0.45 - 1.7, hx * 0.45 + 1.7), (1.0, 4.4), (h, h + rise + 5))
            boxr('kam2', (hx * 0.45 - 2.1, hx * 0.45 + 2.1), (0.6, 4.8), (h + rise + 4.6, h + rise + 5.8))
            cap((hx * 0.45 - 2.1, hx * 0.45 + 2.1), (0.6, 4.8), h + rise + 5.8, 0.6, 0.1, seed)
        for i in range(2 + bank):
            drift(rr.uniform(-hx, hx), hy + 1.0, 9, 3.6, rr.uniform(2.6, 4.5), seed + i)
        for sx in (-1, 1):
            drift(sx * (hx + 0.8), rr.uniform(-3, 3), 3.4, 7, 3.2, seed + 10 + sx)
        sbox((-hx - 0.6, hx + 0.6), (-hy - 0.8, hy + 0.6), (0, h + rise * 0.5))


# ---------------------------------------------------------------- the dragons of the gate
def mesh(m, v, f):
    b = bmesh.new()
    vs = [b.verts.new(Vector(p)) for p in v]
    for t in f:
        try:
            b.faces.new([vs[int(i)] for i in t])
        except ValueError:
            pass
    merge(b, m)


def _head(P):
    Q = P.copy()
    Q[..., 0] = np.abs(Q[..., 0])
    f = rz.ball(Q, (0, 0.5, 0), (4.9, 6.4, 4.4))
    f = rz.smin(f, rz.cone(Q, (1.1, -3, -0.8), (0.9, -16.2, -2.4), 3.3, 2.0), 1.6)
    f = rz.smin(f, rz.ball(Q, (1.7, -16.6, -1.0), (1.4, 1.9, 1.3)), 1.0)
    f = rz.smin(f, rz.cone(Q, (0, -5, 2.0), (0, -14.5, 0.2), 1.6, 0.9), 1.2)
    f = rz.smin(f, rz.cone(Q, (2.0, -7.4, 2.5), (5.0, 1.2, 4.6), 1.0, 1.7), 0.7)
    f = rz.smin(f, rz.ball(Q, (4.2, 1.5, -2.6), (2.5, 4.4, 3.0)), 1.2)
    f = rz.smin(f, rz.cone(Q, (0, 4, 0), (0, 12, 0.5), 4.2, 4.4), 2.0)
    f = rz.cut(f, rz.ball(Q, (5.0, -4.4, 1.3), (1.9, 2.3, 1.35)), 0.3)
    f = rz.cut(f, rz.ball(Q, (1.9, -18.4, -0.8), (0.7, 1.2, 0.6)), 0.2)
    f = rz.cut(f, rz.cone(Q, (0, -4, -5.4), (0, -20, -7.6), 1.6, 2.6), 0.5)
    jaw = rz.cone(Q, (0.9, 1.5, -5.0), (0.5, -13.0, -11.6), 2.5, 1.3)
    jaw = rz.smin(jaw, rz.cone(Q, (0, -13.4, -11.6), (0, -13.6, -14.0), 1.0, 0.3), 0.8)
    return rz.smin(f, jaw, 1.0) + 0.09 * rz.noise(P, 1.1, 3)


HEAD = None


def dragon_head(c, yaw, pitch, s, seed, broken=False):
    """The head: sculpted, front -Y, jaws open; horns, teeth, a frill of shards, snow on its brow, icicles from its jaw."""
    global HEAD
    if HEAD is None:
        sh = rz.Shape(_head, (-8, -20, -15.5), (8, 13.5, 8), 0.45, 2100)
        v, f, names = rz.paint(sh.v, sh.f, [('lod', lambda p: 0.9 * p[:, 2] - 0.10 * p[:, 1] - 0.8), ('lod4', lambda p: np.minimum(
            rz.ball(np.abs(p) * [1, 0, 0] + p * [0, 1, 1], (4.6, -4.4, 1.3), (2.1, 2.6, 1.6)), rz.cone(p, (0, -2, -5.6), (0, -18, -7.6), 1.9, 2.4)))], 'lod2')
        sn = rz.snow(_head, (-8, -20, -4), (8, 13, 9), 0.6, 260, 0.9, 0.55, (), 0.5, 0.2, seed)
        HEAD = (v, f, names, sn)
    v, f, names, (sv, sf) = HEAD
    with place(c, yaw, pitch, 0, s):
        for m in set(names):
            mesh(m, v, f[names == m])
        mesh('snieg', sv, sf)
        for sx in (-1, 1):
            hull('blask2', [(sx * a, b, q) for a, b, q in ((3.7, -6.3, 1.2), (4.9, -4.6, 2.0), (5.2, -3.0, 1.6), (4.7, -4.4, 0.6), (3.6, -4.4, 1.2))])
            # horns: two pairs, swept back
            H = [(sx * 3.6, 3.0, 3.6), (sx * 5.6, 8.0, 7.0), (sx * 7.0, 14.0, 8.4), (sx * 6.6, 20.5, 12.4)]
            if broken and sx < 0:
                tube('lod3', H[:3], [1.9, 1.6, 1.3], 6)
            else:
                tube('lod3', H, [1.9, 1.6, 1.1, 0], 6)
            tube('lod3', [(sx * 5.4, 4.0, -1.0), (sx * 8.2, 8.0, -0.4), (sx * 9.4, 13.4, 2.4)], [1.2, 0.8, 0], 5)
            tube('lod3', [(sx * 5.2, 3.0, -4.0), (sx * 7.6, 6.6, -5.4), (sx * 8.4, 10.6, -5.0)], [1.0, 0.7, 0], 5)
            for k, (y, L) in enumerate(((-16.6, 3.0), (-13.8, 1.9), (-11.2, 2.4), (-8.4, 1.7))):
                x = sx * (2.0 + 0.16 * (17 + y))
                loft('blask2', [[(x + 0.5 * math.cos(q), y + 0.5 * math.sin(q), -3.5 - 0.08 * (y + 17)) for q in (0.3, 2.4, 4.5)], [(x * 1.03, y + 0.2, -4.0 - L)]])
            for k, (y, L) in enumerate(((-12.6, 2.6), (-10.0, 1.7), (-7.0, 1.9))):
                x, z = sx * 1.55, -10.3 + (y + 12.6) * -0.0 + (y + 12.6) * 0.42
                loft('blask2', [[(x + 0.42 * math.cos(q), y + 0.42 * math.sin(q), z - 0.4) for q in (0.3, 4.5, 2.4)], [(x * 1.05, y - 0.3, z + L)]])
        for k in range(4):
            crystal((0, 2.5 + k * 3.0, 3.6), (0, 0.9, 1), 4.6 - 0.5 * k, 0.8, 'lod3', 4, k)
        rr = random.Random(seed)
        for k in range(5):
            y = -13.0 + k * 2.8
            icicle(rr.uniform(-0.8, 0.8), y, -12.6 + (y + 13) * 0.44, rr.uniform(2.5, 7.0), 0.5, ICE[k % 2])


def dragon(cx, cy, R, s, top, seed):
    """A dragon frozen round a gate tower: one and three quarter turns up from its foot, never lower than 27 over the
    passage's side; wings half open, the head hung out over the road and turned to its axis."""
    P, rad = [], []
    n = 30
    for i in range(n + 1):
        t = i / n
        a = t * 1.75 * 2 * PI
        z = -1.5 + 30 * min(1.0, a / PI) ** 0.8 + max(0.0, a - PI) / (1.25 * 2 * PI) * (top - 28.5)
        r = 0.7 + 3.3 * min(1.0, t * 1.7) ** 0.8
        q = R + r * 0.62
        P.append((cx + s * q * math.cos(a), cy + q * math.sin(a), z))
        rad.append(r)
    H = Vector((cx - s * 5.0, cy - R - 21.0, top + 7.0))
    yaw = -s * 0.32
    back = H + Vector((-math.sin(yaw) * 13, math.cos(yaw) * 13, 3.6))
    e = Vector(P[-1])
    P += [(e.x - s * 1.6, e.y - 4.6, e.z + 4.5), tuple(e.lerp(back, 0.72) + Vector((0, 0, 3.6))), tuple(back)]
    rad += [4.3, 4.7, 5.0]
    # the body: a paler belly would be lost on the wall; two tones along its length
    tube('lod2', P, rad, 7)
    for i in range(3, len(P) - 1, 1):
        a, b_, c = Vector(P[i - 1]), Vector(P[i]), Vector(P[i + 1])
        d = (c - a).normalized()
        o = Vector((b_.x - cx, b_.y - cy, 0)).normalized() * 0.55 + Vector((0, 0, 1))
        o = (o - d * o.dot(d)).normalized()
        crystal(b_ + o * rad[i] * 0.75, o + d * -0.5, 2.0 + rad[i] * 0.75, 0.3 + rad[i] * 0.17, 'lod3' if i % 2 else 'lod', 4, i)
        if i % 3 == 0 and i < n:
            hull('snieg', [tuple(b_ + d * u * 2.6 + Vector((0, 0, rad[i] * 0.72)) + o * v + Vector((0, 0, w))) for u in (-1, 1) for v, w in ((-0.8, 0.2), (1.2, 0.0), (0.2, 1.3))])
    # claws that hold the battlement
    for a in (-0.25 * PI, 1.25 * PI):
        px, py = cx + (R + 1.5) * math.cos(a), cy + (R + 1.5) * math.sin(a)
        for k in range(3):
            q = a + (k - 1) * 0.13
            tube('lod3', [(cx + R * 0.85 * math.cos(q), cy + R * 0.85 * math.sin(q), top - 3), (px + (k - 1), py, top - 2.6), (px * 1.0 + (k - 1), py + 0.4, top - 8)], [1.3, 1.1, 0], 5)
    # the wing on the outer side: arm, three fingers, membranes of ice torn at their edge
    S = Vector((cx + s * R * 0.75, cy + 4, top - 2))
    W = Vector((cx + s * (R + 15), cy + 10, top + 33))
    tube('lod2', [S, S.lerp(W, 0.5) + Vector((s * 5, 0, -2)), W], [2.8, 2.1, 1.4], 6)
    tips = [W + Vector((s * 5, 1, 13)), W + Vector((s * 21, 5, -8)), W + Vector((s * 17, 8, -27)), W + Vector((s * 3, 8, -37)), S + Vector((-s * 1, 8, -4))]
    crystal(W, (s * 0.4, 0.1, 1), 13, 1.2, 'lod3', 5, seed)
    for k, t in enumerate(tips[1:4]):
        mid = W.lerp(t, 0.5) + Vector((s * 2.4, 0, 2.0 - k))
        tube('lod3', [W, mid, t], [1.2, 0.9, 0], 5)
    for k in range(1, 4):
        a, b_ = tips[k], tips[k + 1]
        ma, mb = W.lerp(a, 0.5) + Vector((s * 2.4, 0, 2.0 - (k - 1))), (W.lerp(b_, 0.5) + Vector((s * 2.4, 0, 2.0 - k)) if k < 3 else S.lerp(W, 0.5) + Vector((s * 5, 0, -2)))
        bay = a.lerp(b_, 0.5).lerp(W, 0.24)
        g = Vector((0, 0.45, 0))
        for tri in ((W, ma, mb), (ma, a, bay), (mb, ma, bay), (mb, bay, b_)):
            hull('lod' if k % 2 else 'lod2', [p + g for p in tri] + [p - g for p in tri])
    rr = random.Random(seed)
    for k in range(9):
        p = tips[1 + k % 3].lerp(tips[2 + k % 3], rr.uniform(0.05, 0.3))
        icicle(p.x, p.y, p.z + 0.6, rr.uniform(3, 8), 0.5, ICE[k % 2])
    dragon_head(H, yaw, 0.26, 1.28, seed, s < 0)
    lamp(H + Vector((0, -12, -12)), 40, 1.7, COLD, 1100)


# ---------------------------------------------------------------- 1: the gatehouse and the front
CX = 29.0


def gatehouse():
    y0, y1 = GATE
    ym = (y0 + y1) / 2
    for s, h in ((1, 56.0), (-1, 60.0)):
        x, r, n = s * CX, 13.0, 14
        loft('cokol', [ring((x, ym), r * 1.12, n, -1), ring((x, ym), r * 1.06, n, 3.4)])
        loft('kam', [ring((x, ym), r * 1.05, n, 0), ring((x, ym), r, n, 12), ring((x, ym), r * 0.97, n, h)])
        for z in (h * 0.33, h * 0.68):
            loft('kam2', [ring((x, ym), r + 0.35, n, z), ring((x, ym), r + 0.3, n, z + 1.2)])
        rr = random.Random(31 + s)
        for i in range(16):
            a = 2 * PI * (rr.randrange(n) + 1) / n
            with place((x + r * 0.975 * math.cos(a), ym + r * 0.975 * math.sin(a), rr.uniform(5, h - 8)), a + PI / 2):
                boxr(KAM[1 + i % 2], (-2.0, 2.0), (-0.5, 1.0), (0, 2.3))
        slits(x, ym, r * 0.96, h * 0.5, [2 * PI * k / n for k in (4, 9, 11, 13)], 1.3, 6)
        machicolation((x, ym), r * 0.95, r * 1.14, h, 5.0, n, 40 + s)
        if s > 0:
            loft('kam3', [ring((x, ym), r * 0.76, 10, h + 4), ring((x, ym), r * 0.72, 10, h + 15)])
            slits(x, ym, r * 0.71, h + 10.4, [2 * PI * (k * 2 + 1.5) / 10 for k in range(5)], 1.6, 4.2, 'okno')
            cone_roof((x, ym), r * 1.0, h + 14.6, 34, 43, 10, 4, (1.5, 1.0))
        else:
            tops = [9, 5, 12, 15, 8, 4, 10, 14, 6, 11]
            for i in range(10):
                A, B = ring((x, ym), r * 0.8, 10), ring((x, ym), r * 0.56, 10)
                j = (i + 1) % 10
                hull(KAM[i % 3], [(*A[i][:2], h + 3), (*A[j][:2], h + 3), (*B[i][:2], h + 3), (*B[j][:2], h + 3), (*A[i][:2], h + 4 + tops[i]), (*A[j][:2], h + 6 + tops[i]), (*B[i][:2], h + 4 + tops[i]), (*B[j][:2], h + 5.4 + tops[i])])
            burst(x, ym, h + 4, 44, 9, 42, 4.6, 0.42, True, False)
        scyl(x, ym, round(r * 1.07, 2), (0, h + 5))
        dragon(x, ym, r, s, h - 1.0, 50 + s)
        brazier(s * 19.5, -203.0, 0, 1.9, 60 + s, 40)
        for k in range(3):
            drift(x + s * (6 + 5 * k), ym - r - 2 + k * 2.0, 8, 4.5, 4.2 - k * 0.6, 70 + k + 5 * s)
            drift(x + s * (2 + 6 * k), ym + r + 1.4 - k * 1.5, 7, 4, 3.6, 80 + k + 5 * s)
    # the bridge over the passage: a flat arch of voussoirs, the wall over it, the Ice Crown on its face
    def arch(t):
        return -17 + 34 * t, 25.0 + 4.6 * math.sin(PI * t)
    m = 9
    for i in range(m):
        (xa, za), (xb, zb) = arch(i / m), arch((i + 1) / m)
        hull(KAM[i % 2 + (i == 4)] if i != 4 else 'kam3', [(x, y, z) for y in (y0 - 0.8, y1 + 0.8) for x, z in ((xa + 0.05, za), (xb - 0.05, zb), (xa + 0.05, 33.4 if i != 4 else 35), (xb - 0.05, 33.4 if i != 4 else 35))])
    boxr('kam', (-17, 17), (y0, y1), (31.0, 47))
    boxr('kam3', (-17, 17), (y0 - 0.7, y1 + 0.7), (44.4, 46.2))
    for y in (y0 + 0.6, y1 - 0.6):
        merlons(-15.6, 15.6, y, 47, 90 + int(y), 6.2, (3.6, 2.2, 4.0))
    cap((-15.5, 15.5), (y0 + 2, y1 - 2), 47, 1.4, 0, 9)
    ashlar(32, y0, -1, 35, 43, 91, 8)
    ashlar(32, y1, 1, 35, 43, 92, 6)
    # the shield with the sign, held by two brackets of steel
    hull('granat2', [(x, y, z) for y in (y0 - 1.7, y0) for x, z in ((-7.5, 45.5), (7.5, 45.5), (7.5, 35.5), (4.2, 31.4), (-4.2, 31.4), (-7.5, 35.5))])
    for a, b_ in (((-7.5, 45.5), (7.5, 45.5)), ((7.5, 45.5), (7.5, 35.5)), ((7.5, 35.5), (4.2, 31.4)), ((4.2, 31.4), (-4.2, 31.4)), ((-4.2, 31.4), (-7.5, 35.5)), ((-7.5, 35.5), (-7.5, 45.5))):
        beam('stal', (a[0], y0 - 1.6, a[1]), (b_[0], y0 - 1.6, b_[1]), 0.9)
    sign(mtx((0, y0 - 1.75, 37.6)), 11.0, 'blask2', 0.12)
    cap((-7.8, 7.8), (y0 - 2.2, y0), 46, 1.0, 0, 8)
    fringe((-15, y0 - 0.9, 26.6), (15, y0 - 0.9, 26.6), 93, 1.9, 1.0, 4.0, 0.4)
    # the broken portcullis of ice: whole at the sides, only its teeth left over the way
    y = ym + 1
    low = {-14.2: -0.5, -11.4: 13.5, -8.4: 17.0, -5.4: 20.4, -2.4: 22.6, 0.6: 21.6, 3.6: 22.8, 6.6: 19.0, 9.6: 16.2, 12.4: 12.4, 14.4: -0.5}
    for i, (x, z) in enumerate(low.items()):
        T = Vector((x, y, 30))
        if z < 0:
            tube('lod2', [(x, y, -0.5), (x, y, 14), (x, y, 30)], [1.4, 1.1, 1.2], 5)
        else:
            loft(ICE[i % 2], [ring((x, y), 1.0, 5, 30), ring((x, y), 0.9, 5, z + 4), [(x + 0.2, y, z)]])
    for z in (24.6,):
        beam('lod2', (-15, y, z), (15, y, z), 1.3)
    for s in (-1, 1):
        beam('lod2', (s * 15, y, 17.5), (s * 8.4, y, 17.5), 1.2)
        burst(s * 15.6, y - 1, 0, 95 + s, 5, 7.5, 1.3, 0.5, False, False, ICE, PI if s > 0 else 0, 2.6)
        # the jambs
        boxr('kam3', sorted((s * 14.2, s * 18)), (y0 - 0.5, y1 + 0.5), (-1, 26.5))
        sbox((13.8, 20) if s > 0 else (-20, -13.8), (y0 - 1, y1 + 1), (0, 47))
    sbox((-15, 15), (y0 - 1.0, y1 + 1), (25.0, 47))


def approach():
    way((0, -222), (0, -158), 9.0, 5, 6.4, 0.12)
    rr = random.Random(8)
    for s in (-1, 1):
        for i in range(3):          # ice that broke up through the road's banks
            x, y_ = s * (30 + i * 10), -203 + i * 4.0
            burst(x, y_, 0, 100 + i + (s > 0) * 5, 5, 9 + 3.0 * i, 1.7 + 0.3 * i, 0.6, False)
            drift(x - s * 4, y_ - 3, 7, 4.5, 2.2, 110 + i + (s > 0) * 5)
        # a stone knight on either side of the road, spear and axe
        plinth(s * 21.5, -212.0, 0, 6.4, 3.4, 120 + s)
        knight(s * 21.5, -212.0, 3.4, s * -0.35, 1.9, 7, 'posag', 'posag2', 'spear' if s > 0 else 'axe', 0)
        scyl(s * 21.5, -212.0, 2.6, (3.4, 15))


def gate_file():
    part('gate')
    gatehouse()
    approach()
    wall(EAST[0], EAST[1], 27, 101, ice=1)
    wall(WEST[0], WEST[1], 27, 102, out=-1)
    tower_square(EAST[1][0], EAST[1][1], 10.0, 34, 26, 110, D2R(12))
    tower_round(WEST[1][0], WEST[1][1], 10.5, 40, 24, 111)
    crates(-50, -163.5, 0.05, 5)
    rack(50, -165.5, PI, 6)


# ---------------------------------------------------------------- 2: the training yard under snow
def fire_ring(x, y, r, light=32):
    for k in range(8):
        a = 2 * PI * k / 8
        rock(KAM[k % 3], (x + r * math.cos(a), y + r * math.sin(a), 0.3), (r * 0.38, r * 0.3, 1.1), 400 + k, 8)
    for k in range(4):
        a = k * 1.57 + 0.4
        beam(WOOD[k % 2], (x + r * 0.8 * math.cos(a), y + r * 0.8 * math.sin(a), 0.5), (x, y, 2.6), 0.75)
    flames((x, y, 0.4), r * 0.7, r * 1.7, 33, 6)
    lamp((x, y, 4.0), light, 1.8, WARM, light * 26)
    scyl(x, y, r * 1.1, (0, 2.0))


def lean_to(x, y, yaw, L, seed):
    """An open shed against the wall (its back on local +Y): posts, a slanted roof under snow, straw, a manger, shields."""
    with place((x, y, 0), yaw):
        for i in range(4):
            X = -L / 2 + L * i / 3
            beam('belki', (X, -5, -0.5), (X, -5, 8.6), 1.2)
            beam('belki', (X, -5.8, 8.4), (X, 5, 13.2), 0.9)
            scyl(X, -5, 0.8, (0, 8.6))
        beam('belki', (-L / 2 - 1, -5, 8.4), (L / 2 + 1, -5, 8.4), 1.1)
        hull('deski', [(sx * (L / 2 + 1.4), yy, z) for sx in (-1, 1) for yy, z in ((-7, 8.3), (-7, 8.9), (5.4, 13.8), (5.4, 13.2))])
        for i in range(3):
            u0, u1 = -L / 2 - 1.2 + (L + 2.4) * i / 3, -L / 2 - 1.2 + (L + 2.4) * (i + 1) / 3
            k = 0.3 * ((i * 7 + seed) % 3)
            hull('snieg', [(u, yy, z) for u in (u0, u1) for yy, z in ((-6.4 + k, 8.95), (-5.6 + k, 10.9 + k), (5.4, 15.4 + k), (5.4, 13.7))])
        fringe((-L / 2 - 1, -7, 8.3), (L / 2 + 1, -7, 8.3), seed, 1.5, 0.8, 3.0, 0.28)
        boxr('kam3', (-L / 2 - 1, L / 2 + 1), (4.2, 5.6), (-0.5, 13.2))
        for k, X in enumerate((-L * 0.3, L * 0.02, L * 0.3)):
            box('sloma', (X, 2.0, 1.3), (4.2, 2.6, 2.6), (0, 0, 0.1 * (k - 1)))
        box('sloma', (-L * 0.28, 2.2, 3.7), (3.8, 2.4, 2.3), (0, 0, 0.12))
        boxr('drewno', (L * 0.08, L * 0.4), (-1.6, 0.4), (0.6, 2.2))
        sbox((-L / 2 - 1, L / 2 + 1), (-2.0, 5.6), (0, 14))


def ballista(x, y, yaw, seed):
    """The garrison's great crossbow on its carriage, snowed in, its bolt still laid."""
    with place((x, y, 0), yaw):
        for s in (-1, 1):
            beam('belki', (s * 2.6, -4.5, 1.6), (s * 2.6, 6.5, 1.6), 1.1)
            for yy in (-3, 4.6):
                with place((s * 3.8, yy, 2.0), ry=PI / 2):
                    loft('drewno', [ring((0, 0), 2.0, 10, -0.45), ring((0, 0), 2.0, 10, 0.45)])
                    loft('metal', [ring((0, 0), 0.6, 6, -0.7), ring((0, 0), 0.6, 6, 0.7)])
            beam('belki', (s * 2.4, 0, 1.6), (0, 0, 7.4), 1.0)
            tube('stal2', [(0, -6.0, 8.8), (s * 6, -5.0, 9.2), (s * 10.5, -1.6, 9.8)], [0.85, 0.7, 0.4], 6)
            beam('futro', (s * 10.3, -1.8, 9.75), (0, 4.0, 8.9), 0.2)
        beam('belki', (0, -7.6, 8.2), (0, 9.0, 7.0), 1.5, 2.0)
        beam('deski', (0, -11.5, 9.4), (0, 4.0, 8.6), 0.5)
        crystal((0, -11, 9.4), (0, -1, 0.05), 3.6, 0.75, 'stal', 4)
        hull('snieg', [(a, b, c) for a, b, c in ((-1.2, 1, 9.0), (1.2, 1, 9.0), (-1.1, 8.6, 8.2), (1.1, 8.6, 8.2), (0, 2, 10.2), (0, 7.6, 9.4))])
        drift(0, 5, 6, 5, 1.8, seed)
        sbox((-4.8, 4.8), (-6.5, 8.5), (0, 8.5))


def pylon(x, y, h, seed, lean=0, w=3.4):
    """A square gate pier of the inner walls: the stump of an arch springing from it, a brazier or ice on top."""
    boxr('cokol', (x - w - 0.7, x + w + 0.7), (y - w - 0.7, y + w + 0.7), (-1, 2.6))
    boxr('kam', (x - w, x + w), (y - w, y + w), (0, h))
    for z in (h * 0.4, h - 1.4):
        boxr('kam2', (x - w - 0.5, x + w + 0.5), (y - w - 0.5, y + w + 0.5), (z, z + 1.4))
    for sy in (-1, 1):
        sign(mtx((x, y + sy * w, h * 0.68), (0, 0, 0 if sy < 0 else PI)), 4.6, 'zloto', 0.12)
    if lean:
        P = [(x + lean * w * 0.8, h - 7.0), (x + lean * (w + 3.4), h - 2.4), (x + lean * (w + 7.6), h + 0.6)]
        for k in range(2):
            (xa, za), (xb, zb) = P[k], P[k + 1]
            hull(KAM[1 + k], [(px, py, pz) for py in (y - w * 0.75, y + w * 0.75) for px, pz in ((xa, za), (xb, zb), (xa, za + 5.6 - k), (xb, zb + 4.6 - k * 1.8))])
        cap(tuple(sorted((x + lean * w, x + lean * (w + 6.4)))), (y - w * 0.7, y + w * 0.7), h + 2.2, 1.0, 0, seed)
        fringe((x + lean * (w + 1), y, h - 4.4), (x + lean * (w + 7), y, h + 0.4), seed, 1.2, 1.5, 4.5, 0.35)
    sbox((x - w - 0.5, x + w + 0.5), (y - w - 0.5, y + w + 0.5), (0, h))


def yard_file():
    part('yard')
    for k, (a, b_) in enumerate(((1, 2), (2, 3))):
        wall(EAST[a], EAST[b_], 25, 120 + k, ice=k)
        wall(WEST[a], WEST[b_], 25, 124 + k, out=-1, ice=1 - k)
    tower_broken(EAST[2][0], EAST[2][1], 11.0, 44, 130, PI * 0.80)
    tower_lantern(WEST[2][0], WEST[2][1], 9.6, 40, 131)
    way((0, -158), (0, -84), 8.0, 15, 6.4, 0.25)
    # the west side: the guards' house and their fire, the shed; the east side: posts, butts, racks, the great crossbow
    longhouse(-97, -139, D2R(47), 28, 16, 10, 11, 1, door=-4.0)
    fire_ring(-68, -121, 3.4)
    for k, (x, y, a) in enumerate(((-61.5, -117, 1.2), (-66, -129, 2.9), (-74.5, -115, 0.9))):
        with place((x, y, 0), a):
            loft(WOOD[k], [[(sx, 1.0 * math.cos(q * 1.047), 1.0 + 1.0 * math.sin(q * 1.047)) for q in range(6)] for sx in (-3.6, 3.6)])
            cap((-3.4, 3.4), (-0.5, 0.5), 1.9, 0.4, 0, k)
            sbox((-3.6, 3.6), (-1, 1), (0, 1.9))
    lean_to(-112.0, -102, PI / 2, 23, 3)
    ballista(80, -146, D2R(-38), 4)
    for i, (x, y, a) in enumerate(((66, -128, -1.5), (76, -121, -1.3), (65, -115, -1.7), (77, -108, -1.5), (66, -101, -1.4))):
        dummy(x, y, a, 20 + i)
    target(104, -112, D2R(-82), 1)
    target(103, -98, D2R(-96), 2)
    rack(100, -87.6, PI, 9)
    rack(59, -85.6, PI, 10)
    crates(58, -152, -0.6, 12)
    crates(-64, -154, 0.5, 13)
    iced(-59, -88.0, 0.5, 14, 'axe')
    iced(73, -89.5, -0.7, 15, 'spear', 1.1, 11.5)
    pine(-111, -85, 25, 16)
    pine(112, -132, 24, 17)
    pine(-78, -160, 20, 18)
    burst(97, -128, 0, 19, 7, 14, 2.2)
    # the wall to the fountain: the middle way 30 wide between two piers with the stumps of an arch, a second gap 28 wide in the west
    h = 19
    wall((22.0, WALL1), EAST[3], h, 140, buttress=0, piers=0, thick=2.6)
    wall((-67.0, WALL1), (-22.0, WALL1), h, 141, buttress=0, piers=0, thick=2.6, ice=1)
    wall(WEST[3], (-103.0, WALL1), h, 142, buttress=0, piers=0, thick=2.6)
    for s in (-1, 1):
        pylon(s * 19.0, WALL1, 25, 150 + s, -s)
        brazier(s * 19.0, WALL1, 25.0, 1.3, 152 + s, None, False, 1.2)
        with place((s * 31, WALL1 - 3.0, 0)):
            banner(mtx((0, 0, 15.4)), 7.0, 12, 160 + s)
    lamp((0, -84, 20), 44, 1.6, WARM, 900)
    pylon(-67.0, WALL1, 20, 156, w=2.8)
    pylon(-103.0, WALL1, 17, 157, w=2.8)
    for a, b_, t in ((EAST[1], EAST[2], 0.30), (EAST[2], EAST[3], 0.62), (WEST[1], WEST[2], 0.60), (WEST[2], WEST[3], 0.30)):
        inner_banner(a, b_, t, 20.0, 7.6, 13)
    # what the frost broke off the east tower
    for k, (x, y, r) in enumerate(((104, -121, 3.6), (99, -117, 2.6), (108, -104, 2.2), (92, -134, 2.4), (111, -119, 2.8))):
        rock(KAM[k % 3], (x, y, r * 0.35), (r, r * 0.8, r * 0.75), 900 + k, 10)
        drift(x - 1.5, y - 1.5, r * 1.5, r * 1.2, r * 0.45, 910 + k)
        if r > 2.5:
            scyl(x, y, r * 0.8, (0, r))
    # the rail: posts and ropes on the ring's east and west side, helms and shields hung on them after the last bout
    for s in (-1, 1):
        N = [(s * (54.0 + 1.6 * abs(q) ** 2), -124 + q * 8.0) for q in (-2, -1, 0, 1, 2)]
        for k, (x, y) in enumerate(N):
            loft('drewno', [ring((x, y), 0.75, 6, -0.6), ring((x, y), 0.65, 6, 4.6)])
            loft('snieg', [ring((x, y), 0.85, 6, 4.5), [(x, y, 5.5)]])
            scyl(x, y, 0.8, (0, 4.6))
            if k:
                beam('belki', (*N[k - 1], 3.6), (x, y, 3.6), 0.4)
                if k != 2:
                    beam('belki', (*N[k - 1], 1.8), (x, y, 1.8), 0.4)
            if k in (1, 3):
                with place((x - s * 0.9, y, 2.9), PI / 2 * -s, rx=PI / 2):
                    loft('granat', [ring((0, 0), 1.7, 8, -0.1), ring((0, 0), 1.5, 8, 0.3)])
                    loft('stal', [ring((0, 0), 0.6, 6, 0.2), ring((0, 0), 0.25, 6, 0.7)])
    # the sparring ground: swept bare inside a low bank of snow and a ring of posts' stumps
    rr = random.Random(77)
    c = (0, -121)
    for r, n, w in ((3.6, 5, 2.4), (10.2, 11, 3.6), (17.6, 18, 3.4)):
        for i in range(n):
            a = 2 * PI * (i + 0.5) / n
            if rr.random() < 0.1 or abs(r * math.cos(a)) < 9.6:
                continue
            slab(c[0] + r * math.cos(a), c[1] + r * math.sin(a), w, r * PI / n * 0.9, a, 850 + i + int(r), rr.uniform(0.12, 0.22))
    for k in range(20):
        a = 2 * PI * k / 20
        if abs(math.cos(a)) > 0.45:
            drift(25.5 * math.cos(a), c[1] + 25.5 * math.sin(a), 4.6, 1.9, 0.8, 860 + k, a + PI / 2, 'snieg2')
    for k in range(16):
        x, y = rr.uniform(-48, 48), rr.uniform(-154, -90)
        if abs(x) > 14 and math.hypot(x, y + 121) > 30:
            slab(x, y, rr.uniform(1.5, 3.0), rr.uniform(1.5, 2.4), rr.uniform(0, 3), 880 + k, 0.13)


# ---------------------------------------------------------------- 3: the frozen fountain
def flat(m, pts, z):
    quad(m, [(x, y, z) for x, y in pts], (0, 0, 1))


def fountain():
    px, py = PIT
    n = 12
    loft('cokol', [ring(PIT, 9.4, n, -0.6), ring(PIT, 9.2, n, 0.9)])
    for i in range(n):
        a0, a1 = 2 * PI * i / n, 2 * PI * (i + 1) / n
        hull(KAM[i % 2], [(px + r * math.cos(a), py + r * math.sin(a), z) for a in (a0 + 0.012, a1 - 0.012) for r, z in ((9.0, 0.5), (7.4, 0.5), (9.2, 2.4), (7.2, 2.4))])
        if i % 3 != 1:
            am = (a0 + a1) / 2
            with place((px + 8.0 * math.cos(am), py + 8.0 * math.sin(am), 0), am + PI / 2):
                cap((-2.0, 2.0), (-0.8, 0.8), 2.4, 0.5, 0, i)
    loft('lod2', [ring(PIT, 7.5, n, 0.4), ring(PIT, 7.5, n, 1.9)])
    loft('kam3', [ring(PIT, 2.6, 8, 0), ring(PIT, 1.5, 8, 4.5), ring(PIT, 1.6, 8, 8.4), ring(PIT, 5.6, 8, 10.4), ring(PIT, 5.7, 8, 11.3)])
    loft('lod', [ring(PIT, 5.0, 8, 11.2), ring(PIT, 4.0, 8, 12.0)])
    loft('kam', [ring(PIT, 1.3, 8, 11.5), ring(PIT, 1.0, 8, 15.5), ring(PIT, 3.0, 8, 17.2), ring(PIT, 3.1, 8, 17.9)])
    for k in range(9):          # the water as it froze: from the lower bowl's rim, then the upper's
        a = 2 * PI * k / 9 + 0.15
        c, s = math.cos(a), math.sin(a)
        if k % 4 != 3:
            flow((px + 5.2 * c, py + 5.2 * s, 11.6), (px + 7.0 * c, py + 7.0 * s, 1.6), 2.7, 300 + k, ICE[k % 2], 0.8, 4)
        if k % 2 == 0:
            flow((px + 2.7 * c, py + 2.7 * s, 18.2), (px + 4.5 * c, py + 4.5 * s, 11.6), 1.8, 310 + k, ICE[(k + 1) % 2], 0.6, 3)
    for k in range(6):          # the jets, bent outwards, and the crown of ice they made
        a = 2 * PI * k / 6
        c, s = math.cos(a), math.sin(a)
        tube('lod', [(px, py, 17.8), (px + 1.4 * c, py + 1.4 * s, 22.4), (px + 3.6 * c, py + 3.6 * s, 23.8), (px + 5.0 * c, py + 5.0 * s, 20.4)], [0.8, 0.65, 0.5, 0], 5)
    crystal((px, py, 17), (0.02, 0.03, 1), 13, 1.5, 'blask', 6, 5, 0.45)
    loft('lod2', [ring(PIT, 1.5, 7, 1.8), ring(PIT, 2.9, 7, 2.1), [(px + 0.6, py, 6.6)]])
    lamp((px, py, 14), 60, 2.4, COLD, 4200)
    scyl(px, py, 9.2, (0, 2.6))
    scyl(px, py, 6.0, (2.6, 18))


def pond_floor():
    px, py = PIT
    rr = random.Random(5)
    # the overflow: a sheet of ice round the basin, four frozen runnels, the ring channel between stone curbs
    n = 22
    R_ = [rr.uniform(13.0, 16.5) for _ in range(n)]
    for i in range(n):
        j = (i + 1) % n
        a, b_ = 2 * PI * i / n, 2 * PI * j / n
        flat('lod' if i % 5 else 'lod2', [(px + 9.0 * math.cos(a), py + 9.0 * math.sin(a)), (px + R_[i] * math.cos(a), py + R_[i] * math.sin(a)), (px + R_[j] * math.cos(b_), py + R_[j] * math.sin(b_)), (px + 9.0 * math.cos(b_), py + 9.0 * math.sin(b_))], 0.16)
    n = 40
    for i in range(n):
        a, b_ = 2 * PI * i / n, 2 * PI * (i + 1) / n

        def at(r, q):
            return px + r * math.cos(q), py + r * math.sin(q)
        flat('lod2' if i % 3 else 'lod', [at(28.6, a), at(31.0, a), at(31.0, b_), at(28.6, b_)], 0.14)
        if i % 10 in (0, 9) or rr.random() < 0.2:
            continue
        am = (a + b_) / 2
        for r in (27.7, 31.9):
            slab(*at(r, am), 0.75, r * PI / n * 0.93, am, 900 + i + int(r), 0.42, KAM)
    for q in range(4):
        a = q * PI / 2 + PI / 4
        c, s = math.cos(a), math.sin(a)
        flat('lod2', [(px + c * r - s * w, py + s * r + c * w) for r, w in ((13, -1.3), (28.8, -1.1), (28.8, 1.1), (13, 1.3))], 0.13)
        for k in range(4):
            for w in (-2.1, 2.1):
                slab(px + c * (17 + k * 3.0) - s * w, py + s * (17 + k * 3.0) + c * w, 1.35, 0.6, a, 950 + q * 8 + k, 0.36, KAM)
    for r, n in ((20.4, 20), (24.6, 24)):
        for i in range(n):
            a = 2 * PI * (i + 0.5) / n
            if abs(((a - PI / 4) % (PI / 2)) - PI / 4) > PI / 4 - 0.16 or rr.random() < 0.16:
                continue
            slab(px + r * math.cos(a), py + r * math.sin(a), 1.85, r * PI / n * 0.92, a, 970 + i + int(r), rr.uniform(0.14, 0.24))


def facade():
    """The great hall's front, standing alone: a portal 30 wide and 23 high under one cracked beam of stone, a stepped gable
    broken at one shoulder, the hall's sign over the beam."""
    y0, y1 = WALL2 - 3.4, WALL2 + 3.4
    for s in (-1, 1):
        x0, x1 = 15.0, 24.0
        boxr('cokol', sorted((s * (x0 - 0.6), s * (x1 + 0.6))), (y0 - 1.4, y1 + 1.4), (-1, 3))
        boxr('kam', sorted((s * x0, s * x1)), (y0 - 0.8, y1 + 0.8), (0, 24))
        boxr('kam', sorted((s * x1, s * 60)), (y0, y1), (0, 27 if s > 0 else 31))
        for k in range(3):
            X = s * (31 + k * 10.0)
            boxr('kam3', (X - 1.6, X + 1.6), (y0 - 1.5, y0 + 0.2), (0, 23 - 2 * (s > 0)))
            hull('snieg', [(X + a, b_, c) for a in (-1.6, 1.6) for b_, c in ((y0 - 1.6, 23 - 2 * (s > 0)), (y0 + 0.1, 23 - 2 * (s > 0)), (y0 + 0.1, 25.4 - 2 * (s > 0)))])
        boxr('kam2', sorted((s * 24, s * 60)), (y0 - 0.5, y1 + 0.5), (24.4 - 4 * (s > 0), 25.8 - 4 * (s > 0)))
        with place((s * 42, WALL2, 0)):
            ashlar(34, -3.4, -1, 5, 18, 252 + s, 7)
            ashlar(34, 3.4, 1, 5, 18, 255 + s, 7)
        for sy in (-1, 1):
            hull('kam2', [(s * a, b_, c) for a, b_, c in ((15.2, sy * 4.6 + WALL2, 18.0), (15.2, WALL2, 18.0), (11.6, sy * 4.4 + WALL2, 23.4), (11.6, WALL2, 23.4), (15.2, WALL2, 23.4), (15.2, sy * 4.6 + WALL2, 23.4))])
        with place((s * 19.5, y0 - 0.9, 0)):
            banner(mtx((0, 0, 21.0)), 6.4, 13, 256 + s)
        sbox((x0, 60.5) if s > 0 else (-60.5, -x0), (y0 - 1.0, y1 + 1.0), (0, 26))
    boxr('kam3', (-24.5, 24.5), (y0 - 1.1, y1 + 1.1), (23.2, 29.0))
    hull('mrok', [(x, y, z) for y in (y0 - 1.16, y1 + 1.16) for x, z in ((4.0, 23.1), (4.5, 23.1), (5.6, 26.2), (5.2, 26.3), (4.6, 29.1))])
    # the hall's side of it: torn hangings, the shields of the hold's companies in a row
    for s in (-1, 1):
        banner(mtx((s * 32, y1 + 0.5, 21.0), (0, 0, PI)), 8.0, 15, 262 + s, 'granat')
        for k in range(3):
            X = s * (40.5 + k * 6.2)
            with place((X, y1 + 0.1, 14.5 + (k % 2) * 1.6), PI, rx=PI / 2):
                loft(('granat', 'stal2', 'granat2')[k], [ring((0, 0), 2.3, 10, -0.2), ring((0, 0), 2.1, 10, 0.5)])
                loft('stal', [ring((0, 0), 0.8, 6, 0.4), ring((0, 0), 0.3, 6, 1.0)])
    # the gable's steps; the east shoulder has fallen, ice holds what is left
    for x0, x1, z in ((-24, -16, 38), (-16, -8, 45), (-8, 8, 51), (8, 14, 44), (14, 19, 34)):
        boxr('kam', (x0, x1), (y0, y1), (28.8, z))
        boxr('kam2', (x0 - 0.3, x1 + 0.3), (y0 - 0.4, y1 + 0.4), (z - 1.2, z))
        cap((x0, x1), (y0, y1), z, 1.3, 0.3, int(z))
    for s in (-1, 1):
        cap((25, 59.5) if s > 0 else (-59.5, -25), (y0 + 0.4, y1 - 0.4), 27 if s > 0 else 31, 1.4, 0.3, 270 + s)
    for sy, y in ((-1, y0), (1, y1)):
        with place((0, y, 39.0), 0 if sy < 0 else PI):
            with place((0, 0, 0), rx=PI / 2):
                loft('granat2', [ring((0, 0), 7.0, 14, -0.3), ring((0, 0), 7.0, 14, 0.7)])
                loft('stal', [ring((0, 0), 7.8, 14, -0.3), ring((0, 0), 7.6, 14, 0.4)])
            sign(mtx((0, -0.72, -1.4)), 11.0, 'blask2' if sy < 0 else 'znak', 0.1)
    fringe((-24, y0 - 1.0, 23.2), (24, y0 - 1.0, 23.2), 271, 1.6, 0.8, 4.2, 0.4)
    fringe((-24, y1 + 1.0, 23.2), (24, y1 + 1.0, 23.2), 272, 1.8, 0.8, 4.2, 0.4)
    for k in range(3):
        flow((19.6 + k * 2.6, y0 + 0.2, 34 - k * 3), (19.6 + k * 2.6, y0 - 3.4, 1), 3.4, 273 + k, ICE[k % 3], 1.3, 5)
    burst(16, WALL2, 38, 274, 6, 17, 2.4, 0.6, True, False)
    sbox((-24.5, 24.5), (y0 - 1.1, y1 + 1.1), (23.2, 50))


def hall_ruin():
    """What stands of the great hall in the third courtyard: side walls of piers and tall square windows, two hearths, piers
    down either side with stumps of the roof's beams, long tables under the snow, a chequered floor."""
    rr = random.Random(9)
    X = 63.0
    ys = [14.0, 25.0, 36.0, 58.0, 69.0, 80.0]
    for s in (-1, 1):
        tops = [27, 33, 30, 34, 22, 14] if s < 0 else [24, 17, 28, 31, 33, 25]
        for i, (y, t) in enumerate(zip(ys, tops)):
            boxr(KAM[i % 2], (s * X - 2.4, s * X + 2.4), (y - 2.6, y + 2.6), (-1, t))
            boxr('kam2', (s * X - 2.9, s * X + 2.9), (y - 3.1, y + 3.1), (t * 0.62, t * 0.62 + 1.2))
            cap((s * X - 2.4, s * X + 2.4), (y - 2.6, y + 2.6), t, 1.2, 0.3, 500 + i)
            boxr('cokol', (s * X - 3.0, s * X + 3.0), (y - 3.2, y + 3.2), (-1, 2.4))
        for i in range(5):
            a, b_ = ys[i] + 2.6, ys[i + 1] - 2.6
            if i in (2, 4):        # the hearth; the way out to the side yard
                continue
            boxr('kam', (s * X - 1.8, s * X + 1.8), (a, b_), (-1, 8.0))
            boxr('kam2', (s * X - 2.4, s * X + 2.4), (a, b_), (8.0, 9.2))
            cap((s * X - 2.0, s * X + 2.0), (a + 0.3, b_ - 0.3), 9.2, 0.9, 0, 510 + i)
            t = min(tops[i], tops[i + 1])
            if t > 21:
                boxr('kam3', (s * X - 2.2, s * X + 2.2), (a - 0.4, b_ + 0.4), (t - 6.5, t - 3.4))
                cap((s * X - 2.2, s * X + 2.2), (a, b_), t - 3.4, 1.2, 0.2, 520 + i)
                fringe((s * (X - 2.2), a, t - 6.5), (s * (X - 2.2), b_, t - 6.5), 530 + i + (s > 0) * 9, 1.2, 1, 5, 0.4)
                # a pane of ice where the glass was, broken
                hull('lod' if i % 2 else 'lod2', [(s * X + e, y_, z) for e in (-0.3, 0.3) for y_, z in ((a, 9), (b_, 9), (b_, 13 + 3 * (i % 2)), ((a + b_) / 2, 11.5), (a, t - 6.6))])
        # the solid of the wall in two runs, the door between them
        for y0, y1 in ((WALL2, 71.6), (77.4, 83.2)):
            sbox((s * X - 3.0, s * X + 3.0), (y0, y1), (0, 17))
        # the hearth, wide enough to roast an ox: warm in the west, choked with ice in the east
        with place((s * (X - 0.5), 47, 0), -s * PI / 2):       # local -Y looks into the hall
            for q in (-1, 1):
                boxr('kam3', sorted((q * 5.6, q * 8.6)), (-4.6, 3), (-1, 12))
            boxr('kam3', (-8.6, 8.6), (1.6, 3.4), (-1, 13))
            boxr('mrok', (-5.8, 5.8), (1.2, 1.7), (0, 11))
            boxr('kam2', (-9.6, 9.6), (-5.6, 3.4), (11.6, 14.2))
            hull('kam', [(sx * a, b_, c) for sx in (-1, 1) for a, b_, c in ((8.2, -4.4, 14.2), (8.2, 3.2, 14.2), (4.6, -1.6, 27), (4.6, 3.2, 27), (4.0, -1.2, 38 + sx * 2), (4.0, 3.0, 38 + sx))])
            cap((-9.4, 9.4), (-5.4, -3.6), 14.2, 0.8, 0.1, 5)
            cap((-4.0, 4.0), (-1.2, 3.0), 38.5, 1.2, 0.3, 6)
            sign(mtx((0, -3.3, 20.0), (-0.21, 0, 0)), 8.0, 'zloto', 0.2)
            boxr('kam3', (-6.6, 6.6), (-6.4, -4.4), (-0.5, 0.9))
            if s < 0:
                for k in range(3):
                    beam(WOOD[k % 2], (-4 + k * 0.5, -2.4 + k * 1.3, 0.9 + 0.3 * k), (4, -1.0 - k * 0.9, 1.0 + 0.4 * k), 1.0)
                flames((0, -1.4, 1.2), 3.2, 8.0, 540, 6)
                lamp((0, -6.0, 6.0), 46, 2.2, WARM, 1900)
            else:
                burst(0, -1.0, 0, 541, 9, 10.5, 2.0, 0.65, True, False)
                lamp((0, -6.5, 6.0), 34, 1.5, COLD, 900)
            sbox((-8.8, 8.8), (-5.4, 3.4), (0, 26))
        # the piers inside: stumps of beams on brackets, one pier fallen
        for i, (y, t) in enumerate(((20, 31), (35, 22), (57, 33), (68, 28)) if s < 0 else ((20, 34), (35, 30), (57, 9), (68, 32))):
            x = s * 45.5
            boxr('cokol', (x - 2.6, x + 2.6), (y - 2.6, y + 2.6), (-1, 1.8))
            loft(KAM[i % 2], [ring((x, y), 2.3, 8, 1.6), ring((x, y), 1.95, 8, t * 0.96) if t > 12 else [(px, py, t + 0.5 * px * s % 2) for px, py, _ in ring((x, y), 2.1, 8)]])
            if t > 26:
                boxr('kam2', (x - 2.7, x + 2.7), (y - 2.7, y + 2.7), (t - 1.6, t + 0.6))
                cap((x - 2.7, x + 2.7), (y - 2.7, y + 2.7), t + 0.6, 0.9, 0.2, 550 + i)
                e = rr.uniform(5, 9)
                beam('belki', (x + s * 14, y, t - 6.0), (x - s * e, y, t + 4.0), 2.0)
                beam('drewno', (x - s * 0.5, y, t - 9), (x + s * 7, y, t - 2.8), 1.3)
                hull('snieg', [(x + s * a, y + q * 0.9, z) for q in (-1, 1) for a, z in ((9, t - 1.6), (-e + 1, t + 4.6), (3, t + 2.6))] + [(x + s * 2, y, t + 3.4)])
            scyl(x, y, 2.5, (0, max(12.0, t)))
        # a long table with its benches, cups and plates under the snow
        for y0, y1 in ((23.0, 32.0), (62.0, 71.5)):
            x = s * 53.5
            boxr('deski', (x - 2.2, x + 2.2), (y0, y1), (3.0, 3.6))
            for y in (y0 + 1.2, y1 - 1.2):
                boxr('belki', (x - 1.6, x + 1.6), (y - 0.5, y + 0.5), (-0.3, 3.1))
            cap((x - 1.9, x + 1.0), (y0 + 1.6, y1 - 0.8), 3.6, 0.6, 0, int(y0))
            for q in (-1, 1):
                boxr('drewno', (x + q * 3.9 - 0.7, x + q * 3.9 + 0.7), (y0 + 0.5, y1 - 0.5), (1.4, 1.9))
                boxr('belki', (x + q * 3.9 - 0.5, x + q * 3.9 + 0.5), (y0 + 1.4, y0 + 2.2), (-0.3, 1.5))
                boxr('belki', (x + q * 3.9 - 0.5, x + q * 3.9 + 0.5), (y1 - 2.2, y1 - 1.4), (-0.3, 1.5))
            for k in range(3):
                loft('stal' if k % 2 else 'zloto', [ring((x + 1.5, y0 + 1.6 + k * 2.9), 0.22, 5, 3.6), ring((x + 1.5, y0 + 1.6 + k * 2.9), 0.42, 5, 4.5)])
            sbox((x - 2.4, x + 2.4), (y0, y1), (0, 3.6))
    # the fallen pier's drums
    for k, (x, y, a) in enumerate(((53.5, 57.6, 0.5), (50.0, 53.2, 0.9))):
        with place((x, y, 1.7), a, 0, PI / 2):
            loft(KAM[k], [ring((0, 0), 2.0, 8, -2.4), ring((0, 0), 2.0, 8, 2.4)])
        scyl(x, y, 2.4, (0, 3.6))
    # the chequered floor, half of it under snow
    for i in range(-5, 6):
        for j in range(9):
            x, y = i * 7.0, 17.0 + j * 7.6
            q = 0.10 + 0.05 * abs(i) + (0.25 if 2 < j < 6 and abs(i) > 3 else 0)
            if rr.random() < q or y > 80:
                continue
            slab(x, y, 3.42, 3.7, 0, 560 + i * 11 + j, 0.14 + 0.05 * rr.random(), ('plyta3',) if (i + j) % 2 else ('plyta', 'kam2'))


def bench(x, y, yaw, seed):
    with place((x, y, 0), yaw):
        for s in (-1, 1):
            boxr('kam3', (s * 3 - 0.6, s * 3 + 0.6), (-0.9, 0.9), (-0.4, 1.7))
        boxr('kam2', (-4.4, 4.4), (-1.2, 1.2), (1.6, 2.3))
        cap((-4.2, 4.2), (-1.0, 1.0), 2.3, 0.6, 0.1, seed)
        sbox((-4.4, 4.4), (-1.2, 1.2), (0, 2.6))


def hall_file():
    part('hall')
    for k, (a, b_) in enumerate(((3, 4), (4, 5))):
        wall(EAST[a], EAST[b_], 26, 200 + k, ice=1 - k)
        wall(WEST[a], WEST[b_], 26, 204 + k, out=-1, ice=k)
    tower_round(EAST[5][0], EAST[5][1], 10.0, 38, 22, 210)
    tower_square(WEST[5][0], WEST[5][1], 10.0, 40, 28, 211, D2R(-8))
    fountain()
    pond_floor()
    way((0, WALL1 + 4), (0, PIT[1] - 34), 8.0, 25, 6.0, 0.15)
    way((0, PIT[1] + 34), (0, WALL2 + 5), 8.0, 26, 6.0, 0.15)
    # the ring of stone knights that guard the water, some of them broken by the frost
    for k, (deg, br, w) in enumerate(((16, 0, 'spear'), (43, 1, 'axe'), (137, 0, 'axe'), (164, 0, 'spear'), (196, 2, None), (222, 0, 'spear'), (318, 0, 'axe'), (344, 0, 'spear'))):
        a = D2R(deg)
        x, y = PIT[0] + 60.0 * math.cos(a), PIT[1] + 41.0 * math.sin(a)
        yaw = math.atan2(PIT[1] - y, PIT[0] - x) + PI / 2
        plinth(x, y, yaw, 7.0, 4.4, 220 + k)
        knight(x, y, 4.4, yaw, 2.3, 230 + k, 'posag', 'posag2', w, br)
        if br != 2:
            scyl(x, y, 3.0, (4.4, 18))
        if k in (1, 4):
            rock('posag', (x + 6, y - 3.5, 0.8), (1.6, 1.4, 1.5), 240 + k, 10)
            burst(x - 5.5, y - 3, 0, 242 + k, 5, 7, 1.2, 0.6, False, False)
    # the garden of the west side: firs, benches; the armoury in the east
    for k, (x, y, h) in enumerate(((-96, -58, 30), (-84, -8, 27), (-101, -30, 24), (-70, 0 - 6, 18))):
        pine(x, y, h, 245 + k)
    bench(-79, -32, -PI / 2, 1)
    bench(-79, -45, -PI / 2, 2)
    longhouse(94, -38, -PI / 2, 38, 17, 11, 12, 3, door=3.0)
    rack(80.6, -58, D2R(90), 11)
    crates(105, -12, 1.4, 14)
    burst(-104, -8, 0, 250, 7, 17, 2.4)
    iced(76, -68, -0.6, 251, 'spear', 1.15, 11)
    # the wall to the hall: the facade in the middle, a second gap 28 wide in the east
    h = 20
    wall((60, WALL2), (67.0, WALL2), h, 260, buttress=0, piers=0, thick=2.6)
    wall((102.0, WALL2), EAST[5], h, 261, buttress=0, piers=0, thick=2.6)
    wall(WEST[5], (-60, WALL2), h, 262, buttress=0, piers=0, thick=2.6, ice=1)
    pylon(67.0, WALL2, 21, 263, w=2.8)
    pylon(102.0, WALL2, 18, 264, w=2.8)
    facade()
    hall_ruin()


# ---------------------------------------------------------------- 4: the keep's side yards, the Elite's place, the throne, the keep
def elite_place():
    ex, ey = ELITE
    z = ELITE_Z
    loft('kam3', [ring(ELITE, ELITE_R - 0.4, 32, -1), ring(ELITE, ELITE_R - 0.4, 32, z - 0.15)])
    n = 40
    for i in range(n):
        a = 2 * PI * (i + 0.5) / n
        c, s = math.cos(a), math.sin(a)
        x, y = ex + ELITE_R * c, ey + ELITE_R * s
        if y > ey + 28 or (y < ey - 14 and abs(x) < STAIR[2] + 1) or (abs(y - ey) < 8.4):
            continue
        with place((x, y, 0), a + PI / 2):
            boxr(KAM[i % 2], (-2.45, 2.45), (-0.9, 1.6), (-1, z - 0.8))
            boxr('kam2', (-2.5, 2.5), (-1.2, 1.7), (z - 0.9, z + 0.1))
            if i % 2:
                fringe((-2.4, -1.2, z - 0.8), (2.4, -1.2, z - 0.8), 500 + i, 1.4, 0.8, 3.0, 0.3)
    rr = random.Random(17)
    for r, m, w, mats in ((28.0, 32, 2.5, ('plyta', 'kam3')), (20.4, 22, 2.9, ('plyta2', 'plyta')), (13.2, 14, 3.0, ('plyta', 'kam2'))):
        for i in range(m):
            a = 2 * PI * (i + 0.5) / m
            if rr.random() < 0.05:
                continue
            with place((ex + r * math.cos(a), ey + r * math.sin(a), z - 0.1)):
                slab(0, 0, w * 0.96, r * PI / m * 0.95, a, 1000 + i + int(r), 0.2, mats)
    # ice let into the floor: a ring, and the crown before the throne
    for i in range(32):
        a, b_ = 2 * PI * i / 32, 2 * PI * (i + 1) / 32
        flat('lod2' if i % 2 else 'lod', [(ex + r * math.cos(q), ey + r * math.sin(q)) for r, q in ((23.4, a), (24.9, a), (24.9, b_), (23.4, b_))], z + 0.13)
    loft('plyta3', [ring(ELITE, 9.6, 18, z - 0.3), ring(ELITE, 9.6, 18, z + 0.08)])
    sign(Matrix.Translation((ex, ey - 2.2, z + 0.1)) @ Euler((-PI / 2, 0, 0)).to_matrix().to_4x4(), 14.0, 'blask', 0.08)
    scyl(ex, ey, ELITE_R - 0.3, (0, z))
    # the broad stair
    y0, y1, hw = STAIR
    steps = 7
    run = (y1 - y0) / steps
    for k in range(steps):
        ya = y0 + run * k
        w = hw + 0.4 * (steps - k)
        boxr(PLY[k % 3], (-w, w), (ya, ey - 12 if k == steps - 1 else ya + run + 0.6), (-0.5 if k < steps - 1 else k - 0.5, k + 1.0))
        for s in (-1, 1):
            cap(tuple(sorted((s * (w - 3.4 - (k * 3) % 4), s * (w - 0.3)))), (ya + 0.4, ya + run - 0.1), k + 1.0, 0.45, 0, k)
    sbox((-hw - 0.5, hw + 0.5), (y0 - 0.6, y1 - 1.0), (0, z), kind='ramp')
    sbox((-hw - 0.5, hw + 0.5), (y1 - 1.0, ey - 12), (0, z))
    for s in (-1, 1):
        x = s * (hw + 5.6)
        boxr('cokol', (x - 4.2, x + 4.2), (y0 + 2, y1 + 8), (-1, 2.0))
        boxr('kam', (x - 3.6, x + 3.6), (y0 + 2.6, y1 + 7), (0, z + 1.6))
        boxr('kam2', (x - 4.1, x + 4.1), (y0 + 2.1, y1 + 7.5), (z + 1.6, z + 2.5))
        cap((x - 3.6, x + 3.6), (y0 + 12, y1 + 7), z + 2.5, 0.9, 0.2, 545 + s)
        brazier(x, y0 + 7.2, z + 2.4, 1.6, 550 + s, 40, False, 2.6)
        sbox((x - 4.4, x + 4.4), (y0 + 2.0, y1 + 7.6), (0, z + 2.5))
        scyl(x, y0 + 7.2, 2.6, (z + 2.5, z + 12))
        # the side ramps down to the yard's aisles, 16 wide
        R0, R1 = ELITE_R - 1.0, ELITE_R + 18.0
        with place((ex, ey, 0), 0 if s > 0 else PI):
            hull('plyta', [(R0, y, q) for y in (-8, 8) for q in (-0.5, z)] + [(R1, y, q) for y in (-8, 8) for q in (-0.5, 0.05)])
            for k in range(6):
                t = (k + 0.5) / 6
                X, Z = R0 + (R1 - R0) * t, z * (1 - t)
                hull(PLY[k % 3], [(X + d, y, Z - d * z / 19.0 + q) for d in (-1.25, 1.25) for y in (-7.4, 7.4) for q in (-0.2, 0.12)])
            for sy in (-1, 1):
                hull('kam3', [(X, y, q) for X, zt in ((R0 - 0.6, z + 1.5), (R1, 1.3)) for y in (sy * 8.0, sy * 9.6) for q in (-0.5, zt)])
                hull('snieg', [(X, y, zt + q) for X, zt in ((R0, z + 1.5), (R1 - 0.6, 1.4)) for y in (sy * 8.0, sy * 9.6) for q in (-0.2, 0.0)] + [(X, sy * 8.8, zt + 0.8) for X, zt in ((R0 + 0.6, z + 1.4), (R1 - 1.4, 1.5))])
            with place(((R0 + R1) / 2, 0, 0), PI / 2):
                sbox((-8.1, 8.1), (-9.5, 9.5), (0, z), kind='ramp')
                for sy in (-1, 1):
                    q = (8.0, 9.6) if sy > 0 else (-9.6, -8.0)
                    sbox(q, (-9.5, 0), (0, 4.6))
                    sbox(q, (0, 9.5), (0, 8.4))
    # shards on the terrace's rim, behind and beside
    for k, deg in enumerate((-36, 38, 142, 216)):
        a = D2R(deg)
        x, y = ex + (ELITE_R + 1.4) * math.cos(a), ey + (ELITE_R + 1.4) * math.sin(a)
        burst(x, y, 0, 560 + k, 7, 25 - 4 * (deg in (-36, 216)), 2.5, 0.34, True, False, ICE, a, 3.0)
        scyl(x, y, 3.0, (0, 20))


def throne():
    """The ice throne: two steps of stone, a seat for a giant, a back of shards that grew up the wall."""
    z = ELITE_Z
    hull('kam3', [(sx * a, y, q) for sx in (-1, 1) for q in (z - 0.5, z + 1.3) for a, y in ((14.5, 162), (14.5, 157), (10.5, 154.4))])
    hull('kam2', [(sx * a, y, q) for sx in (-1, 1) for q in (z + 1.0, z + 2.6) for a, y in ((11, 162), (11, 158), (8, 155.6))])
    hull('lod2', mir([(5.2, 156.2, z + 2.4), (4.6, 156.4, z + 7.6), (5.2, 162, z + 2.4), (4.6, 162, z + 7.8)]))
    hull('lod', mir([(4.9, 156.0, z + 7.4), (4.9, 162, z + 7.6), (4.7, 156.2, z + 8.3), (4.7, 162, z + 8.5)]))
    hull('blask', mir([(3.2, 156.05, z + 3.6), (2.4, 156.05, z + 6.6), (3.2, 156.6, z + 3.6), (2.4, 156.6, z + 6.6)]))
    for s in (-1, 1):
        hull('lod3', [(s * a, y, q) for a, y, q in ((4.6, 155.6, z + 2.4), (7.6, 155.8, z + 2.4), (4.8, 155.4, z + 12.4), (7.0, 155.4, z + 12.0), (4.6, 162, z + 2.4), (7.8, 162, z + 2.4), (4.8, 162, z + 13.4), (7.0, 162, z + 13.0))])
        crystal((s * 6.0, 156.2, z + 11.6), (s * 0.25, -0.25, 1), 6.0, 1.1, 'blask', 5, 3 + s)
        crystal((s * 7.6, 156.8, z + 1.5), (s * 0.55, -0.12, 1), 9.0, 1.5, 'lod', 5, 5 + s)
        crystal((s * 10.4, 158, z + 0.6), (s * 0.7, -0.05, 1), 12.0, 1.7, 'lod2', 5, 7 + s)
    for x, L, m, y in ((0, 41, 'lod', 160.4), (-3.6, 35, 'lod2', 160.8), (3.6, 36, 'lod2', 160.8), (-7.0, 29, 'lod', 160.6), (7.0, 27, 'lod', 160.6), (-10.6, 22, 'lod3', 160.9), (10.6, 24, 'lod3', 160.9), (-14, 15, 'lod2', 160.4), (14, 13, 'lod2', 160.4)):
        crystal((x * 0.8, y + (1.9 if abs(x) < 8 else 0.6), z + 1), (x * 0.034, -0.02, 1), L, 2.5 - abs(x) * 0.05, m, 6, int(x * 3), 0.34)
    # its back: one tall dressed slab of clear blue with the crown let into it
    hull('lod3', mir([(4.7, y, q) for y, q in ((159.2, z + 8), (160.6, z + 8), (159.6, z + 23), (160.6, z + 23))] + [(2.2, 159.8, z + 29.5), (2.2, 160.6, z + 29.5)]))
    for s in (-1, 1):
        beam('lod', (s * 4.7, 159.1, z + 8), (s * 4.7, 159.5, z + 23.2), 1.1)
        beam('lod', (s * 4.7, 159.5, z + 23), (s * 2.0, 159.7, z + 29.8), 1.1)
    sign(mtx((0, 159.35, z + 18), (-0.027, 0, 0)), 7.4, 'blask2', 0.12)
    for s in (-1, 1):
        crystal((s * 6.9, 159.8, z + 8), (s * 0.06, -0.02, 1), 20, 1.0, 'blask2' if s > 0 else 'blask', 5, 11 + s, 0.5)
    lamp((0, 151, z + 14), 52, 2.2, COLD, 2800)
    sbox((-14.5, 14.5), (156.4, 163), (z - 1, z + 28))


def keep():
    F, B, hw, h = FRONT, 204.0, 27.0, 92.0
    hull('cokol', [(sx * a, y, q) for sx in (-1, 1) for a, y, q in ((hw + 2, F - 0.6, -1), (hw + 1, F - 0.3, 10), (hw + 2, B + 2, -1), (hw + 1, B + 1, 10))])
    hull('kam', [(sx * a, y, q) for sx in (-1, 1) for a, y, q in ((hw, F, 0), (hw - 1.5, F + 0.8, h), (hw, B, 0), (hw - 1.5, B - 0.8, h))])
    for z in (34, 64):
        boxr('kam2', (-hw - 0.3, hw + 0.3), (F - 0.5, B + 0.5), (z, z + 1.6))
    boxr('kam3', (-hw - 0.8, hw + 0.8), (F - 1.2, B + 1.2), (h - 3, h))
    merlons(-17, 17, F - 0.1, h, 601, 6.0, (3.6, 2.4, 4.6))
    merlons(-17, 17, B - 0.6, h, 602, 6.0, (3.6, 2.4, 4.6))
    for s in (-1, 1):
        with place((s * (hw + 0.1), (F + B) / 2, 0), PI / 2):
            merlons(-13, 13, 0, h, 603 + s, 6.0, (3.6, 2.4, 4.6))
            ashlar(30, -s * -1.0, s * 1 if s < 0 else -1, 14, 86, 605 + s, 0)
    cap((-hw + 2, hw - 2), (F + 2, B - 2), h, 1.6, 0, 6)
    with place((0, F, 0)):
        for s in (-1, 1):
            with place((s * 13.4, 0, 0)):
                ashlar(9, 0.2, -1, 36, 86, 610 + s, 8)
    with place((0, B, 0)):
        ashlar(36, -0.2, 1, 12, 84, 612, 14)
    # four corner turrets: the front ones round and unlike, the back ones taller
    for k, (x, y, r, t, roof) in enumerate(((-hw, F + 2, 8.6, 104, True), (hw, F + 2, 8.6, 82, False), (-hw, B - 2, 7.6, 100, False), (hw, B - 2, 8.0, 118, True))):
        n = 10
        loft('cokol', [ring((x, y), r * 1.12, n, -1), ring((x, y), r * 1.06, n, 8)])
        loft('kam', [ring((x, y), r * 1.04, n, 0), ring((x, y), r * 0.96, n, t)])
        for z in (34, 64):
            loft('kam2', [ring((x, y), r + 0.5, n, z), ring((x, y), r + 0.4, n, z + 1.6)])
        out = -PI / 2 if y < 180 else PI / 2
        side = 0 if x > 0 else PI
        al = [2 * PI * (round(((q % (2 * PI)) / (2 * PI)) * n - 0.0)) / n for q in (out, side)]
        for z, g in ((25, 'okno'), (52, 'mrok'), (78, 'okno')):
            if z < t - 8:
                slits(x, y, r * 0.965, z, al, 1.4, 6.0, g)
        machicolation((x, y), r * 0.94, r * 1.2, t, 4.6, n, 620 + k)
        if roof:
            loft('kam3', [ring((x, y), r * 0.8, 8, t + 4), ring((x, y), r * 0.76, 8, t + 11)])
            slits(x, y, r * 0.71, t + 8, [2 * PI * (i + 1) / 8 for i in (0, 2, 4, 6)], 1.3, 3.4, 'okno')
            cone_roof((x, y), r * 1.06, t + 10.6, 30, 630 + k, 10, 3, (1.0, 0.5))
        else:
            burst(x, y, t + 3, 640 + k, 7, 26, 3.2, 0.42, k == 1, False)
        scyl(x, y, round(r * 1.1, 2), (0, 60))
    sbox((-hw - 1, hw + 1), (F - 0.8, B + 1), (0, 90))
    # the upper tier, broken open by the crown of ice that grew in it
    hull('kam', [(sx * a, y, q) for sx in (-1, 1) for a, y, q in ((16.5, F + 7, h), (15.5, F + 7.6, 119), (16.5, B - 7, h), (15.5, B - 7.6, 119))])
    boxr('kam2', (-17, 17), (F + 6.4, B - 6.4), (105, 106.6))
    boxr('kam3', (-17, 17), (F + 6.4, B - 6.4), (116, 119.4))
    for y in (F + 7.4, B - 7.4):
        merlons(-15, 15, y, 119.4, 650 + int(y), 6.0, (3.6, 2.2, 4.4), 0.3)
    for s in (-1, 1):
        with place((s * 15.8, (F + B) / 2, 0), PI / 2):
            merlons(-11, 11, 0, 119.4, 653 + s, 6.0, (3.6, 2.2, 4.4), 0.3)
        for y in (F + 7.2,):
            with place((s * 9, y, 98.5)):
                boxr('okno', (-1.4, 1.4), (-0.2, 0.4), (-3.5, 3.5))
                boxr('kam2', (-2.2, 2.2), (-0.6, 0.4), (3.5, 4.5))
                boxr('kam2', (-2.2, 2.2), (-0.8, 0.4), (-4.5, -3.5))
    c = (0.0, (F + B) / 2)
    for k in range(9):
        a = -PI / 2 + 2 * PI * k / 9
        L = 56 if k == 0 else (48, 40, 44, 36, 36, 44, 40, 48)[k - 1]
        q = 10.0
        crystal((c[0] + q * math.cos(a), c[1] + q * math.sin(a), 112), (0.30 * math.cos(a), 0.30 * math.sin(a), 1), L, 4.0 if k % 2 == 0 else 3.3, ICE[k % 3], 6, 660 + k, 0.42)
    crystal((c[0], c[1], 112), (0.02, 0.0, 1), 74, 5.0, 'blask', 6, 670, 0.45)
    lamp((0, F - 2, 128), 60, 2.0, COLD, 6000)
    # the mouth high in the front and the fall that froze as it left it, down behind the throne
    boxr('mrok', (-8.6, 8.6), (F - 0.1, F + 1.2), (66, 84))
    for s in (-1, 1):
        boxr('kam2', sorted((s * 8.6, s * 11)), (F - 1.8, F + 1), (64, 84))
    boxr('kam3', (-12.4, 12.4), (F - 2.4, F + 1), (84, 87.6))
    cap((-12.4, 12.4), (F - 2.4, F - 0.4), 87.6, 1.0, 0.2, 7)
    fringe((-8.4, F - 1.0, 84), (8.4, F - 1.0, 84), 671, 1.1, 2, 9, 0.6)
    for k in range(5):
        x = -7.2 + k * 3.6
        flow((x, F + 0.6, 74 + (k % 2) * 3), (x * 1.25, F - (0.2 if abs(x) < 6 else 2.6), 6), 5.0, 680 + k, ICE[(k * 2) % 3], 1.5, 8)
    for s in (-1, 1):
        icicle(s * 5.4, F - 2.6, 62, 16, 1.3, 'lod')
        icicle(s * 1.8, F - 2.9, 52, 13, 1.2, 'blask')
        banner(mtx((s * 14.6, F - 0.9, 58.0)), 7.0, 27, 700 + s)
    # the wings that tie the keep to the walls
    for s in (-1, 1):
        x0, x1 = 34.0, 56.0
        X = sorted((s * x0, s * x1))
        boxr('cokol', (X[0] - 0.8, X[1] + 0.8), (166.2, 187.8), (-1, 5))
        boxr('kam', X, (167, 187), (0, 46))
        boxr('kam2', (X[0] - 0.5, X[1] + 0.5), (166.5, 187.5), (28, 29.4))
        boxr('kam3', (X[0] - 0.9, X[1] + 0.9), (166.1, 187.9), (43.4, 46))
        merlons(X[0] + 0.5, X[1] - 0.5, 167.2, 46, 710 + s, 6.6)
        cap((X[0] + 0.5, X[1] - 0.5), (169, 187), 46, 1.6, 0.2, 712 + s)
        fringe((X[0], 166.0, 43.4), (X[1], 166.0, 43.4), 714 + s, 1.8, 1, 6, 0.45)
        with place(((X[0] + X[1]) / 2, 167, 0)):
            ashlar(20, 0, -1, 7, 40, 716 + s, 7)
            for dx in (-5, 5):
                for z in (17, 36):
                    boxr('okno' if (dx > 0) == (z > 20) else 'mrok', (dx - 1.3, dx + 1.3), (-0.15, 0.4), (z - 3, z + 3))
                    boxr('kam2', (dx - 2.1, dx + 2.1), (-0.6, 0.4), (z + 3, z + 4))
                    boxr('kam2', (dx - 2.1, dx + 2.1), (-0.8, 0.4), (z - 4, z - 3))
        for k in range(2):
            drift(s * (40 + 10 * k), 165, 9, 5, 4.6, 718 + k + 3 * s)
        sbox(tuple(X), (166.4, 187.6), (0, 46))


def keep_file():
    part('keep')
    for i in range(5, 9):
        wall(EAST[i], EAST[i + 1], 28, 300 + i, buttress=1, stones=0.7)
        wall(WEST[i], WEST[i + 1], 28, 310 + i, out=-1, buttress=1, stones=0.7)
    tower_lantern(EAST[7][0], EAST[7][1], 10.5, 48, 311)
    tower_broken(WEST[7][0], WEST[7][1], 12.0, 48, 312, -0.15 * PI)
    for a, b_, t in ((EAST[5], EAST[6], 0.75), (EAST[6], EAST[7], 0.5), (EAST[8], EAST[9], 0.5), (WEST[6], WEST[7], 0.45), (WEST[8], WEST[9], 0.5)):
        inner_banner(a, b_, t, 22.0, 8.0, 14)
    # the west aisle: the chapter's house, its woodpile, firs; the east aisle: the place where the ice broke in
    longhouse(-101, 46, PI / 2, 42, 18, 11, 13, 5, door=-6.0)
    for k in range(9):
        r = k if k < 5 else k - 4.5
        z = 0.9 if k < 5 else 2.5
        with place((-79.5, 74 + r * 1.9, z), 0, 0, PI / 2):
            loft(WOOD[k % 3], [ring((0, 0), 0.95, 6, -3), ring((0, 0), 0.95, 6, 3)])
    cap((-82.4, -76.6), (75, 81.4), 3.3, 0.8, 0.2, 9)
    sbox((-82.6, -76.4), (73, 82.6), (0, 4))
    pine(-116, 88, 30, 320)
    pine(-84, 104, 24, 321)
    pine(-104, 140, 27, 322)
    crates(-80, 20, 1.5, 323)
    iced(-74, 128, 0.9, 324, 'spear', 1.15, 11)
    burst(-84, 142, 0, 325, 7, 19, 2.6)
    burst(112, 42, 0, 330, 11, 40, 5.4, 0.62)
    burst(98, 60, 0, 331, 7, 22, 3.2, 0.6)
    for k, (x, y, a, w) in enumerate(((94, 36, -0.8, 'axe'), (84, 52, -1.5, 'spear'), (92, 78, -2.2, 'axe'))):
        iced(x, y, a, 333 + k, w, 1.15, 10.5 + k)
    for k, (x, y) in enumerate(((104, 100), (90, 120), (78, 146))):
        pine(x, y, 28 - 3 * k, 340 + k)
    crates(108, 122, 0.4, 345)
    for s in (-1, 1):           # the two colossi beside the stair
        with place((s * 50, 92, 0), -s * 0.18):
            plinth(0, 0, 0, 14, 5.5, 350 + s)
            knight(0, 0, 5.5, 0, 4.5, 352, 'posag', 'posag2', 'spear' if s > 0 else 'axe', 0, True, True, 'blask')
            scyl(0, 0, 6.0, (5.5, 34))
    elite_place()
    throne()
    keep()


def build_scene():
    gate_file()
    yard_file()
    hall_file()
    keep_file()


# ---------------------------------------------------------------- the scene for the renders
def figure(x, y, z=0.0, yaw=0.0, m='c_man', m2='c_man2', s=1.0):
    with place((x, y, z), yaw, s=s):
        for sx in (-1, 1):
            boxr(m2, sorted((sx * 0.08, sx * 0.92)), (-0.45, 0.45), (0, 2))
            boxr(m, sorted((sx * 1.05, sx * 1.8)), (-0.45, 0.45), (2, 4))
        boxr(m, (-1, 1), (-0.5, 0.5), (2, 4))
        boxr('c_skin' if m == 'c_man' else m2, (-0.6, 0.6), (-0.6, 0.6), (4.05, 5.2))


def context_scene():
    part('ctx')
    rr = random.Random(4)
    st = 24
    for i in range(-22, 22):
        for j in range(-20, 24):
            x, y = i * st, j * st
            for t in (((x, y), (x + st, y), (x + st, y + st)), ((x, y), (x + st, y + st), (x, y + st))):
                quad(rr.choice(('c_ground', 'c_ground', 'c_ground2', 'c_ground3')), [(p[0], p[1], -0.02) for p in t], (0, 0, 1))
    boxr('c_path', (-9, 9), (-480, -222), (-0.5, 0.05))
    k = 0
    while k < 200:
        a, d = rr.uniform(0, 2 * PI), rr.uniform(170, 430)
        x, y = d * math.cos(a), d * math.sin(a)
        if (abs(x) < 164 and -206 < y < 222) or (abs(x) < 80 and -400 < y < 0) or (y < -200 and -260 < x < -60 and y > -340):
            continue
        k += 1
        h = rr.uniform(24, 52)
        loft('c_trunk', [ring((x, y), h * 0.03, 5, -1), ring((x, y), h * 0.02, 5, h * 0.4)])
        for t in range(3):
            q = t / 3
            r, z = h * 0.2 * (1 - q * 0.75), h * (0.2 + 0.26 * t)
            loft('c_pine' if (t + k) % 2 else 'c_pine2', [ring((x, y), r, 7, z, 0.2), [(x, y, z + h * 0.32)]])
            loft('c_pines', [ring((x, y), r * 0.72, 7, z + h * 0.1, 0.2), [(x, y, z + h * 0.34)]])
    for k in range(26):
        a = 2 * PI * k / 26
        d, h, w = rr.uniform(640, 760), rr.uniform(110, 230), rr.uniform(110, 160)
        c = (d * math.cos(a), d * math.sin(a))
        o = rr.uniform(-30, 30)
        loft('c_hill', [ring(c, w, 7, -10, rr.random()), ring((c[0] + o * 0.6, c[1]), w * 0.42, 7, h * 0.6, rr.random())])
        loft('c_hill2', [ring((c[0] + o * 0.6, c[1]), w * 0.45, 7, h * 0.55, rr.random()), [(c[0] + o, c[1], h)]])
    for x, y, a in ((-3, -226, PI), (4, -222, PI), (0, -219, PI), (7, -228, PI), (-6, 22, PI), (5, 18, PI), (0, -70, PI), (-7, -150, PI)):
        figure(x, y, 0, a)
    figure(-12, 108, ELITE_Z, 2.8)
    for k, (x, y, a) in enumerate(((-20, -120, 0.4), (22, -128, -0.4), (0, -106, 0), (-34, -100, 0.5), (36, -104, -0.6), (-18, -52, 2.4), (20, -48, -2.2), (-22, -20, 0.9),
                                   (16, -14, -0.6), (30, -34, -1.4), (-24, 46, 0.2), (26, 50, -0.2), (0, 62, 0), (-32, 34, 0.4), (32, 30, -0.4))):
        knight(x, y, 0, a, 1.05, k, 'c_foe', 'c_foe2', ('axe', 'spear')[k % 2], 0, False, True, 'blask')
    knight(9, 128, ELITE_Z, -0.2, 2.3, 3, 'c_elite', 'c_foe2', 'axe', 0, False, True, 'blask2')


SHOTS = [
    ((24, -318, 9.5), (0, -178, 50), 23, 'PERSP'),            # 1 the way to the gate
    ((6, -157, 9), (-3, -20, 21), 18, 'PERSP'),               # 2 yard 1 from the gate
    ((-10, -77, 9.5), (6, 30, 24), 18, 'PERSP'),              # 3 yard 2 from the middle gap
    ((18, 15, 9), (-5, 140, 50), 17, 'PERSP'),                # 4 yard 3, the hall and the keep
    ((0, 4, 700), (0, 0, 0), 0, 'ORTHO'),                     # 5 top view
    ((-250, -330, 230), (0, 0, 10), 30, 'PERSP'),             # 6 the whole from the air
    ((-9, 106, 16), (2, 160, 27), 18, 'PERSP'),              # 7 on the Elite's place
    ((-8, -136, 9), (-95, -118, 12), 19, 'PERSP'),            # 8 yard 1, the guards' house
    ((6, -136, 9), (100, -116, 12), 19, 'PERSP'),             # 9 the training side
    ((-30, 40, 9), (100, 44, 16), 18, 'PERSP'),               # a the hall's east side
    ((0, 113, 14), (0, -80, 24), 19, 'PERSP'),                # b back from the stair to the gate
    ((34, -62, 9), (-76, -24, 16), 19, 'PERSP'),              # c the garden and the knights
    ((190, -430, 60), (0, 40, 60), 34, 'PERSP'),              # d from afar
    ((0, -212, 7), (-9, -170, 50), 17, 'PERSP'),              # e under the dragons
    ((-28, -62, 9), (96, -26, 15), 19, 'PERSP'),              # f the armoury, the second gap
    ((-88, 98, 10), (-8, 134, 24), 19, 'PERSP'),              # g the west aisle, the side ramp
    ((84, 14, 9), (112, 90, 16), 18, 'PERSP'),                # h the ice in the east aisle
    ((30, 40, 9), (-90, 50, 14), 18, 'PERSP'),                # i the hall's west side
    ((250, 260, 170), (0, 40, 40), 30, 'PERSP'),              # j from behind
    ((-72, 24, 9), (-110, 110, 16), 18, 'PERSP'),             # k the west aisle
    ((9, -243, 7), (21.5, -212, 10.5), 38, 'PERSP'),          # l the stone knight by the gate, close
    ((-6, -246, 7), (-21.5, -212, 10.5), 38, 'PERSP'),        # m the other one
    ((0, 64, 9), (0, 100, 24), 17, 'PERSP'),                  # n the colossi beside the stair
]
KEYS = '123456789abcdefghijklmn'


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
    p.inputs['Metallic'].default_value = 0.4 if name.startswith(('metal', 'stal', 'zloto')) else 0.0
    if name in ALPHA:
        p.inputs['Alpha'].default_value = ALPHA[name]
        m.blend_method = 'BLEND'
    if name in EMIT:
        p.inputs['Emission Color'].default_value = (*c, 1)
        p.inputs['Emission Strength'].default_value = EMIT[name]
    return m


def emit(coll, items, name):
    """One object per material of a file, triangulated."""
    objs = []
    for m in sorted(items):
        b = items[m]
        bmesh.ops.triangulate(b, faces=b.faces)
        bad = [f for f in b.faces if f.calc_area() < 1e-5]
        if bad:
            bmesh.ops.delete(b, geom=bad, context='FACES')
        me = bpy.data.meshes.new(name + m)
        b.to_mesh(me)
        b.free()
        me.materials.append(material(m))
        ob = bpy.data.objects.new(name + m, me)
        coll.objects.link(ob)
        objs.append(ob)
    return objs


def marker(coll, name):
    me = bpy.data.meshes.new(name + '__ref')
    b = bmesh.new()
    bmesh.ops.create_cube(b, size=1.0)
    b.to_mesh(me)
    b.free()
    ob = bpy.data.objects.new(name + '__ref', me)
    ob.location = (0, 0, 0.5)
    ob.hide_render = True
    coll.objects.link(ob)
    return ob


def tris(objs):
    return sum(len(p.vertices) - 2 for o in objs for p in o.data.polygons)

def setup_world():
    sc = bpy.context.scene
    w = bpy.data.worlds.new('frost')
    sc.world = w
    w.use_nodes = True
    nt = w.node_tree
    nt.nodes.clear()
    tc = nt.nodes.new('ShaderNodeTexCoord')
    sep = nt.nodes.new('ShaderNodeSeparateXYZ')
    ramp_ = nt.nodes.new('ShaderNodeValToRGB')
    bg = nt.nodes.new('ShaderNodeBackground')
    out = nt.nodes.new('ShaderNodeOutputWorld')
    nt.links.new(tc.outputs['Generated'], sep.inputs[0])
    nt.links.new(sep.outputs['Z'], ramp_.inputs[0])
    nt.links.new(ramp_.outputs[0], bg.inputs['Color'])
    nt.links.new(bg.outputs[0], out.inputs[0])
    cr = ramp_.color_ramp
    stops = [(0.0, '#C9D4E4'), (0.12, '#A9BEDB'), (0.4, '#6F90C0'), (1.0, '#41639C')]
    cr.elements[0].position, cr.elements[0].color = stops[0][0], (*lin(stops[0][1]), 1)
    cr.elements[1].position, cr.elements[1].color = stops[-1][0], (*lin(stops[-1][1]), 1)
    for pos, hx in stops[1:-1]:
        cr.elements.new(pos).color = (*lin(hx), 1)
    bg.inputs['Strength'].default_value = 0.85


def render_all():
    sc = bpy.context.scene
    sc.render.engine = 'CYCLES'
    sc.cycles.device = 'CPU'
    sc.cycles.samples = int(arg('--samples', '24'))
    sc.cycles.use_denoising = True
    sc.cycles.max_bounces = 3
    sc.render.threads_mode = 'FIXED'
    sc.render.threads = int(arg('--threads', '2'))
    sc.render.use_persistent_data = True
    sc.render.resolution_x, sc.render.resolution_y = 1280, 800
    sc.render.resolution_percentage = int(arg('--pct', '100'))
    sc.view_settings.view_transform = 'AgX'
    sc.view_settings.look = 'AgX - Medium High Contrast'
    sc.view_settings.exposure = float(arg('--exposure', '0.0'))
    setup_world()
    for name, en, col, rot in (('sun', 2.3, (1.0, 0.86, 0.72), (56, 0, -42)), ('fill', 0.35, (0.6, 0.7, 1.0), (48, 0, 140))):
        L = bpy.data.objects.new(name, bpy.data.lights.new(name, 'SUN'))
        L.data.energy = en
        L.data.color = col
        L.data.angle = 0.05
        L.rotation_euler = Euler([D2R(a) for a in rot], 'XYZ')
        sc.collection.objects.link(L)
    i = 0
    for f in FILES:
        for p, _, _, col, watt, _ in LAMPS[f]:
            L = bpy.data.lights.new('pt%d' % i, 'POINT')
            i += 1
            L.energy = watt * 1.6
            L.color = lin(col)
            L.shadow_soft_size = 1.0
            L.use_shadow = False
            o = bpy.data.objects.new(L.name, L)
            o.location = p
            sc.collection.objects.link(o)
    cam = bpy.data.objects.new('cam', bpy.data.cameras.new('cam'))
    sc.collection.objects.link(cam)
    sc.camera = cam
    for key in arg('--shots', '1234567'):
        loc, tgt, lens, kind = SHOTS[KEYS.index(key)]
        cam.location = loc
        cam.rotation_euler = (Vector(tgt) - cam.location).to_track_quat('-Z', 'Y').to_euler()
        cam.data.type = kind
        if kind == 'ORTHO':
            cam.data.ortho_scale = 760.0
            cam.rotation_euler = (0, 0, 0)
        else:
            cam.data.lens = lens
        cam.data.clip_end = 4000
        sc.view_settings.exposure = float(arg('--exposure', '0.0')) + (0.2 if kind == 'ORTHO' else 0.0)
        sc.render.filepath = os.path.join(OUT, '%s_%s.png' % (VER, key))
        bpy.ops.render.render(write_still=True)
        print('RENDER', sc.render.filepath, flush=True)


def main():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    build_scene()
    from zbedne import cull
    sc = bpy.context.scene
    total = 0
    for f, name in FILES.items():
        gone = cull([b for m, b in BM[f].items() if m != 'bryla'], lambda x, y: 0.0, 0.25) if '--no-cull' not in argv else 0
        coll = bpy.data.collections.new(f)
        sc.collection.children.link(coll)
        objs = emit(coll, BM[f], PREFIX)
        ref = marker(coll, name)
        bpy.context.view_layer.update()
        vs = [o.matrix_world @ v.co for o in objs for v in o.data.vertices]
        n = tris(objs)
        total += n
        print('FILE', name, 'tris', n, 'meshes', len(objs), 'largest', max(tris([o]) for o in objs), 'culled', gone, 'solids', len(SOLIDS[f]), 'lights', len(LAMPS[f]),
              'box', [round(min(v[i] for v in vs), 1) for i in range(3)], [round(max(v[i] for v in vs), 1) for i in range(3)], flush=True)
        bpy.ops.object.select_all(action='DESELECT')
        names = {}
        for o in objs + [ref]:
            names[o] = o.name.split('.')[0]
        for o, nm in names.items():        # the same names in every file: the others step aside for the export
            other = bpy.data.objects.get(nm)
            if other is not None and other != o:
                other.name = nm + '_x%d' % len(bpy.data.objects)
            o.name = nm
            o.select_set(True)
        if '--scratch' not in argv:
            path = os.path.join(HERE, '%s_%s.glb' % (VER, f))
            bpy.ops.export_scene.gltf(filepath=path, use_selection=True, export_yup=True, export_apply=True, export_format='GLB', export_materials='EXPORT')
            print('GLB', path, os.path.getsize(path))
    print('TOTAL', total)
    if '--no-render' not in argv:
        context_scene()
        ctx = bpy.data.collections.new('ctx')
        sc.collection.children.link(ctx)
        emit(ctx, BM['ctx'], 'ctx_')
        render_all()


main()
