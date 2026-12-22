"""Mglisty Rozstaj v01 (swiat.mglisty-rozstaj): the Misty Crossroads of Mroczny Bór (Duskwood, lvl 20-45; area
duskwood_crossroads 30-36, fast EXP).

A misty hollow in the old forest where four ways meet: the main road west (to the Dusk Gate and the Meadows) and
east (to the Blood Cliffs), the village road north (over the Black Stream to the cult's village) and a narrow old
trail south-west. The clearing is a shallow bowl ringed by a forested bank 5-10 studs high; the roads leave it through
cuttings with rocky sides (four road mouths, each with a carved waystone and a lantern post). In the middle of the
trodden plaza, on a stone-kerbed island and a stepped plinth, stands the tall carved signpost-totem: an octagonal post
with painted bands, a carved bear face low down and an owl on top, and seven pointed arm boards that spiral up the
post (each arm at its own height, one-sided, tilted; never two at one level, so the post never makes a cross).
North-west on a rooty mound an old gnarled giant tree with buttress roots, a hollow with glowing mushrooms and a
broad dark crown. North-east a terrace cut into the bank with stone steps and a retaining wall carries a ring of
mossy standing stones (two snapped, one fallen) round a rune-carved hearth stone. South-west by the west road a
travellers' shelter (shingle roof, plank walls, bench, lantern, firewood, barrel) and a stone well with a lid and a
bucket (no winch, nothing hanging). Lantern posts along the roads, invented rune stones with faint cold-glowing
glyphs, roots, mushroom clusters, ferns and boulders. The south-east of the bowl and the plaza are left open for the
packs (serpents, cultists and wraiths of the area).

Units: 1 Blender unit = 1 stud. Origin = the junction (the totem's foot) at road level. Blender +Y = game north
(-Z). Blender Z up, the GLB is Y up. One object per element group (rozstaj_<group>), each with its own material
slots, object origin = bottom centre; the 1-stud marker cube `world_misty_crossroads_01__ref` sits at the origin.
The model brings its own ground (the bowl, r 68): terrain must stay under it (see WPISY.md).

    /tmp/bpyenv/bin/python build.py --ver v01 [--no-render] [--samples 24] [--shots 1234] [--nomist]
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
SAMPLES = int(arg('--samples', '24'))
RENDER = '--no-render' not in argv
MIST = '--nomist' not in argv
REF = 'world_misty_crossroads_01'
PREFIX = 'rozstaj_'

PAL = {
    # ground: moss, forest grass (style C), dirt road, trodden plaza, flagstones
    'mech': '#3F5A3A', 'mech2': '#4A6640', 'trawa': '#557A45', 'trawa2': '#3F6136', 'ziemia': '#5F5242',
    'droga': '#6A5A48', 'droga2': '#54473A', 'plac': '#655646', 'bruk': '#7E7B76', 'bruk2': '#6E6B66',
    # stone: grey-green standing stones, moss on stone, carved grooves, cold-glowing runes
    'kamien': '#6E7270', 'kamien2': '#5C6168', 'kamien3': '#7E807A', 'mech_k': '#4E6A3E', 'ryt': '#25292B',
    'runa': '#8FE0D0',
    # wood: dark timber (style C), weathered grey boards, painted bands of the totem, shingles
    'drewno': '#5B3B26', 'drewno2': '#4A3020', 'belki': '#3B2A1F', 'deski': '#6E5038', 'stare': '#7E6A55',
    'stare2': '#6A5B4B', 'malowane': '#2F4652', 'czerwien': '#7A3A2E', 'ochra': '#B08A4A', 'gont': '#343B47',
    'gont2': '#2A3039', 'oczy': '#FFB35C', 'polana': '#8A6A4A', 'sloj': '#C9A574',
    # trees: bark, leaves (style C pines + dark broadleaf), dead wood
    'kora': '#3E3328', 'kora2': '#4A3D30', 'lisc': '#24442F', 'lisc2': '#2B4C35', 'lisc3': '#203C2A',
    'lisc4': '#34503A', 'igly': '#24442F', 'igly2': '#203C2A', 'martwe': '#4E463E', 'dziupla': '#141210',
    # mushrooms, ferns
    'grzyb': '#A8583A', 'grzyb2': '#D9C9A8', 'grzyb_sw': '#7FE0C8', 'paproc': '#3E6A3A', 'paproc2': '#4F7A44',
    # metal, fire, water, rope
    'metal': '#1E1E22', 'ogien': '#FFB35C', 'plomien': '#FF9A3C', 'plomien2': '#FFE2A0', 'woda': '#17585F',
    'lina': '#A8926A', 'beczka': '#5E4632', 'obrecz': '#2A2826', 'worek': '#8E7E5E',
}
EMIT = {'ogien': 3.2, 'plomien': 4.0, 'plomien2': 5.0, 'runa': 1.6, 'grzyb_sw': 1.4, 'oczy': 2.6}
ROUGH = {'woda': 0.08, 'metal': 0.5, 'malowane': 0.7, 'czerwien': 0.7, 'ochra': 0.7}
METAL = {'metal': 0.5}
CTX = {'c_ground': '#3F5A3A', 'c_ground2': '#3A4834', 'c_road': '#4E4438', 'c_trunk': '#2A221C',
       'c_fir': '#1C3326', 'c_fir2': '#1A2E23', 'c_leaf': '#223A28', 'c_hill': '#26303A', 'c_hill2': '#202834',
       'c_cliff': '#4A3432', 'c_cliff2': '#3E2C2C', 'c_man': '#3C4560', 'c_mist': '#AEB8CC'}
ALPHA = {'c_mist': 0.10}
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


def flame(c, s=1.0):
    x, y, z = c
    cyl('plomien', (x, y, z), 0.5 * s, 1.6 * s, 5, 0.0)
    cyl('plomien2', (x, y, z), 0.28 * s, 1.0 * s, 4, 0.0, (0, 0, 0.6))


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


def torch(c, h=5.0):
    x, y, z = c
    limb('kora', (x, y, z - 0.5), (x, y, z + h), 0.22, 0.17, 5)
    cyl('metal', (x, y, z + h - 0.2), 0.32, 0.5, 5, 0.42)
    flame((x, y, z + h + 0.25), 0.8)
    LIGHTS.append((tuple(XF @ Vector((x, y, z + h + 1.0))), 260, (1.0, 0.55, 0.25)))


def barrel(c, h=3.0, r=1.15, rot=(0, 0, 0), lid='deski'):
    M = mtx(c, rot)
    pts = []
    for zz, rr_ in ((0, r * 0.85), (h * 0.5, r), (h, r * 0.85)):
        for i in range(8):
            a = 2 * math.pi * (i + 0.5) / 8
            pts.append((rr_ * math.cos(a), rr_ * math.sin(a), zz))
    hull('beczka', pts, M)
    for zz, rr_ in ((h * 0.18, r * 0.93), (h * 0.82, r * 0.93)):
        hull('obrecz', [(rr_ * 1.04 * math.cos(2 * math.pi * (i + 0.5) / 8),
                         rr_ * 1.04 * math.sin(2 * math.pi * (i + 0.5) / 8), zz + dz)
                        for i in range(8) for dz in (-0.14, 0.14)], M)
    hull(lid, [(r * 0.8 * math.cos(2 * math.pi * (i + 0.5) / 8), r * 0.8 * math.sin(2 * math.pi * (i + 0.5) / 8),
                h + dz) for i in range(8) for dz in (-0.05, 0.04)], M)


def crate(c, s=2.4, rz=0.0, rot=None, m='deski'):
    rot = rot or (0, 0, rz)
    M = mtx(c, rot)
    h = s / 2
    pts = [(sx * h, sy * h, sz * h) for sx in (-1, 1) for sy in (-1, 1) for sz in (-1, 1)]
    hull(m, pts, M)
    # dark frame boards on the edges of two faces
    for sy in (-1, 1):
        for sx in (-1, 1):
            hull('belki', [(sx * (h + 0.05) + dx, sy * (h + 0.05) + dy, sz * h) for dx in (0, -sx * 0.32)
                           for dy in (0, -sy * 0.32) for sz in (-1, 1)], M)
    for sz in (-1, 1):
        hull('belki', [(sx * (h + 0.05), sy * (h + 0.05), sz * (h + 0.04) + dz)
                       for sx in (-1, 1) for sy in (-1, 1) for dz in (0, -sz * 0.3)], M)


def sack(c, s=1.0, rot=(0, 0, 0), seed=0, m='worek'):
    x, y, z = c
    blob(m, (x, y, z + 0.9 * s), (0.95 * s, 0.85 * s, 0.95 * s), seed, 12, rot)
    cyl(m, (x, y, z + 1.6 * s), 0.35 * s, 0.6 * s, 5, 0.5 * s, rot)
    cyl('lina', (x, y, z + 1.65 * s), 0.38 * s, 0.14 * s, 5, None, rot)


def apple(c, s=0.42):
    x, y, z = c
    cyl('jablko', (x, y, z), s, s * 0.9, 5, s * 0.75)


def coin_heap(c, r, h, m='zloto'):
    cyl(m, c, r, h, 7, r * 0.25)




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



# ---------------------------------------------------------------- the ground: a misty bowl with a bank, roads cut through
RMAX = 68.0
TX, TY = 34.0, 30.0        # the stone ring's terrace (top 3.2)
TERR = 3.2
TRX, TRY = -36.0, 27.0     # the giant tree on its mound
ROADS = [
    # name, half width, points (from the junction outwards)
    ('W', 6.0, [(0, 0), (-16, -1.0), (-32, -3.5), (-50, -7.5), (-74, -11)]),
    ('E', 6.0, [(0, 0), (16, -3.0), (32, -7.0), (50, -12.5), (74, -18)]),
    ('N', 5.0, [(0, 0), (4, 16), (9, 34), (15, 52), (21, 74)]),
    ('S', 3.0, [(0, 0), (-3, -14), (-8, -30), (-15, -48), (-23, -74)]),
]


def sstep(a, b, x):
    t = min(1.0, max(0.0, (x - a) / (b - a)))
    return t * t * (3 - 2 * t)


def noise2(x, y):
    return (math.sin(x * 0.071 + 1.3) * math.cos(y * 0.063 - 0.7) + 0.5 * math.sin(x * 0.17 - y * 0.13 + 2.1)
            + 0.3 * math.cos(x * 0.29 + y * 0.23)) / 1.8


def seg_dist(px, py, a, b):
    ax, ay = a
    bx, by = b
    dx, dy = bx - ax, by - ay
    t = max(0.0, min(1.0, ((px - ax) * dx + (py - ay) * dy) / (dx * dx + dy * dy)))
    return math.hypot(px - ax - t * dx, py - ay - t * dy)


def road_dist(x, y, road):
    pts = road[2]
    return min(seg_dist(x, y, pts[i], pts[i + 1]) for i in range(len(pts) - 1))


def roadmask(x, y):
    m = 0.0
    for rd in ROADS:
        hw = rd[1]
        m = max(m, 1 - sstep(hw + 1.5, hw + 8.0, road_dist(x, y, rd)))
    return m


def rim_h(a):
    return 6.6 + 1.8 * math.sin(3 * a + 0.5) + 1.0 * math.sin(5 * a + 1.9)


def H0(x, y):
    r = math.hypot(x, y)
    a = math.atan2(y, x)
    h = sstep(42, 58, r) * rim_h(a) * (1 - 0.9 * sstep(61, 68, r))
    h += 0.7 * noise2(x, y) * sstep(15, 24, r)
    t = 1 - sstep(14.5, 21, math.hypot(x - TX, y - TY))
    h = h * (1 - t) + TERR * t
    h += 2.3 * (1 - sstep(5, 15, math.hypot(x - TRX, y - TRY)))
    return h


def H(x, y):
    m = roadmask(x, y)
    return H0(x, y) * (1 - m)


def ground():
    global G
    G = 'polana'
    rings = [4.0, 8.0, 12.0, 15.0] + [18.0 + 3 * k for k in range(17)] + [RMAX]
    n = 88
    rr = random.Random(5)
    V = []
    for r in rings:
        ring = []
        for i in range(n):
            a = 2 * math.pi * i / n + (0.5 * math.pi / n if len(V) % 2 else 0)
            rj = r + (rr.uniform(-0.6, 0.6) if 4 < r < RMAX else 0)
            x, y = rj * math.cos(a), rj * math.sin(a)
            ring.append((x, y, H(x, y)))
        V.append(ring)

    def mat_at(pts):
        cx = sum(p[0] for p in pts) / len(pts)
        cy = sum(p[1] for p in pts) / len(pts)
        zs = [p[2] for p in pts]
        r = math.hypot(cx, cy)
        if r < 16 or roadmask(cx, cy) > 0.45:
            return 'ziemia'
        span = max(math.hypot(pts[i][0] - pts[j][0], pts[i][1] - pts[j][1]) for i in range(len(pts)) for j in range(i))
        if (max(zs) - min(zs)) / max(span, 0.1) > 0.62:
            return 'kamien2'
        nz = noise2(cx * 1.7 + 11, cy * 1.7 - 5)
        return 'trawa' if nz > 0.25 else ('mech2' if nz > -0.2 else 'mech')

    c = (0, 0, H(0, 0))
    for i in range(n):
        j = (i + 1) % n
        poly(mat_at([c, V[0][i], V[0][j]]), [c, V[0][i], V[0][j]])
    for k in range(len(V) - 1):
        A, B = V[k], V[k + 1]
        for i in range(n):
            j = (i + 1) % n
            q = [A[i], B[i], B[j], A[j]]
            m = mat_at(q)
            poly(m, [A[i], B[i], B[j]])
            poly(m, [A[i], B[j], A[j]])
    # skirt under the outer edge (hides the seam to the terrain)
    E = V[-1]
    for i in range(n):
        j = (i + 1) % n
        poly('ziemia', [E[i], (E[i][0], E[i][1], E[i][2] - 4), (E[j][0], E[j][1], E[j][2] - 4), E[j]])


def resample(pts, step):
    out = []
    for i in range(len(pts) - 1):
        a, b = Vector((*pts[i], 0)), Vector((*pts[i + 1], 0))
        L = (b - a).length
        k = max(1, int(L / step))
        for s in range(k):
            out.append(a.lerp(b, s / k))
    out.append(Vector((*pts[-1], 0)))
    return out


def road_strip(m, pts, off0, off1, lift, r0, rmax):
    P = [p for p in resample(pts, 2.0) if r0 <= p.length <= rmax]
    A, B = [], []
    for i, p in enumerate(P):
        q = P[min(i + 1, len(P) - 1)] - P[max(i - 1, 0)]
        nrm = Vector((-q.y, q.x, 0)).normalized()
        a = p + nrm * off0
        b = p + nrm * off1
        A.append((a.x, a.y, H(a.x, a.y) + lift))
        B.append((b.x, b.y, H(b.x, b.y) + lift))
    strip(m, A, B, closed=False)


def roads():
    global G
    G = 'drogi'
    rr = random.Random(31)
    for name, hw, pts in ROADS:
        road_strip('droga', pts, -hw, hw, 0.10, 12.5, RMAX - 0.3)
        if hw >= 5:
            for s in (-1, 1):
                road_strip('droga2', pts, s * hw * 0.32 - 0.5, s * hw * 0.32 + 0.5, 0.14, 15.5, RMAX - 0.6)
    # the trodden plaza: a ragged earth disc over the junction
    n = 40
    loop = []
    for i in range(n):
        a = 2 * math.pi * i / n
        r = 16.0 + 1.2 * math.sin(5 * a + 0.4) + rr.uniform(-0.5, 0.5)
        loop.append((r * math.cos(a), r * math.sin(a), 0.17))
    inner = [(6.9 * math.cos(2 * math.pi * i / n), 6.9 * math.sin(2 * math.pi * i / n), 0.17) for i in range(n)]
    strip('plac', loop, inner)
    # old flagstones worn into the plaza
    k = 0
    while k < 34:
        a = rr.uniform(0, 2 * math.pi)
        r = rr.uniform(8.2, 14.8)
        x, y = r * math.cos(a), r * math.sin(a)
        s = rr.uniform(0.9, 1.7)
        pts = []
        for j in range(6):
            aa = j * math.pi / 3 + rr.uniform(-0.3, 0.3)
            for z in (0.12, 0.26 + rr.uniform(0, 0.06)):
                pts.append((x + s * math.cos(aa) * rr.uniform(0.75, 1.1), y + s * 0.8 * math.sin(aa) * rr.uniform(0.75, 1.1), z))
        hull('bruk' if k % 3 else 'bruk2', pts)
        k += 1


# ---------------------------------------------------------------- the signpost-totem on its island
# arms: (direction in degrees, label paint, tilt); one arm per level, they spiral up the post
# every arm rises outwards (14-20 degrees), so two arms on opposite sides make a V with the post, never a cross bar
ARMS = [(187, 'stare', 16), (252, 'ochra', 12), (300, 'deski', 18), (346, 'malowane', 14), (30, 'stare2', 20),
        (74, 'czerwien', 13), (130, 'deski', 17)]


def totem():
    global G
    G = 'drogowskaz'
    with scaled(TOTEM_S):
        totem_body()


TOTEM_S = 1.5


def owl_body():
    hull('drewno', [(x * 1.0, y * 0.95, z) for x in (-1, 1) for y in (-1, 1) for z in (0, 2.0)]
         + [(x * 0.7, y * 0.7, 2.6) for x in (-1, 1) for y in (-1, 1)])
    for s in (-1, 1):  # folded wings: carved slabs hugging the body, pointing down
        hull('drewno2', [(s * 1.0, -0.8, 0.2), (s * 1.0, 0.8, 0.2), (s * 1.0, -0.85, 2.1), (s * 1.0, 0.85, 2.1),
                         (s * 1.25, -0.6, 0.6), (s * 1.25, 0.6, 0.6), (s * 1.25, -0.7, 1.9), (s * 1.25, 0.7, 1.9)])
    hull('stare', [(x * 0.95, y * 0.95, z) for x in (-1, 1) for y in (-1, 1) for z in (2.4, 3.9)])


def owl_face():
    for s in (-1, 1):
        cyl('belki', (0.92, s * 0.45, 0), 0.4, 0.1, 8, 0.4, (0, math.pi / 2, 0))
        cyl('oczy', (1.0, s * 0.45, 0), 0.2, 0.06, 6, 0.2, (0, math.pi / 2, 0))
        hull('stare', [(-0.3, s * 0.55, 0.7), (0.3, s * 0.55, 0.7), (-0.3, s * 0.95, 0.7), (0.3, s * 0.95, 0.7),
                       (0.0, s * 0.9, 1.6)])
    hull('ochra', [(0.95, -0.18, -0.15), (0.95, 0.18, -0.15), (0.95, 0, 0.15), (1.4, 0, -0.45)])


def totem_body():
    rr = random.Random(41)
    # stone kerb of the island and its mossy earth
    n = 18
    for i in range(n):
        a = 2 * math.pi * (i + rr.uniform(-0.15, 0.15)) / n
        rock('kamien2' if i % 2 else 'kamien', (4.3 * math.cos(a), 4.3 * math.sin(a), 0.25),
             (0.85, 0.65, 0.55), 4100 + i, 9, flat=0.4)
    cyl('mech', (0, 0, 0.1), 4.1, 0.45, 18, 3.6)
    # stepped octagonal plinth
    cyl('kamien', (0, 0, 0.3), 3.0, 0.8, 8, 2.9, (0, 0, math.pi / 8))
    cyl('kamien3', (0, 0, 1.1), 2.2, 0.7, 8, 2.1, (0, 0, math.pi / 8))
    cyl('mech_k', (0, 0, 1.05), 3.0, 0.12, 8, 2.3, (0, 0, math.pi / 8))
    for i in range(8):  # carved band of glyph notches on the plinth (short vertical grooves and dots)
        a = 2 * math.pi * i / 8
        with place((2.43 * math.cos(a), 2.43 * math.sin(a), 0.7), rz=a + math.pi / 2):
            box('ryt', (0, 0, 0), (0.18, 0.1, 0.5))
            box('runa', (0.6, 0, 0.1), (0.2, 0.08, 0.2))
            box('runa', (-0.6, 0, -0.1), (0.2, 0.08, 0.2))
    z0 = 1.8
    # the post: octagonal, slightly tapering, 16 studs over the plinth
    cyl('drewno', (0, 0, z0), 0.78, 6.0, 8, 0.72)
    cyl('drewno2', (0, 0, z0 + 6.0), 0.72, 7.6, 8, 0.64)
    # painted and carved bands
    for z, m in ((z0 + 0.6, 'czerwien'), (z0 + 4.9, 'ochra'), (z0 + 5.6, 'malowane'), (z0 + 12.0, 'czerwien')):
        cyl(m, (0, 0, z), 0.84, 0.35, 8, 0.84)
    for z in (z0 + 2.6, z0 + 13.0):
        cyl('belki', (0, 0, z), 0.9, 0.22, 8, 0.9)
    # carved bear face low on the post, looking down the west road
    with place((0, 0, z0 + 3.1), rz=math.radians(187)):
        hull('drewno', [(x, y, z) for x in (0.55, 1.35) for y in (-0.75, 0.75) for z in (-0.9, 0.9)])
        hull('drewno2', [(1.3, -0.4, -0.7), (1.3, 0.4, -0.7), (1.3, -0.35, 0.0), (1.3, 0.35, 0.0), (1.9, -0.25, -0.5),
                         (1.9, 0.25, -0.5), (1.9, -0.22, -0.1), (1.9, 0.22, -0.1)])
        box('belki', (1.95, 0, -0.3), (0.12, 0.3, 0.22))
        for s in (-1, 1):
            box('oczy', (1.38, s * 0.38, 0.35), (0.08, 0.22, 0.16))
            hull('drewno', [(0.9, s * 0.6, 0.8), (0.9, s * 0.95, 0.8), (1.1, s * 0.6, 0.8), (1.1, s * 0.95, 0.8),
                            (1.0, s * 0.8, 1.25)])
    # carved snake coiling round the post between the face and the arms (a band of offset blocks)
    for k in range(14):
        a = k * 0.9
        z = z0 + 6.4 + k * 0.33
        box('stare', (0.82 * math.cos(a), 0.82 * math.sin(a), z), (0.5, 0.36, 0.34), (0, 0, a))
    # the seven arms, spiralling up; each starts at the post and points one way only
    for i, (deg, paint, tilt) in enumerate(ARMS):
        z = z0 + 3.4 + i * 1.5
        L = 5.4 - (i % 3) * 0.5
        with place((0, 0, z), rz=math.radians(deg), ry=math.radians(-tilt)):
            hull(paint, [(0.55, -0.15, -0.45), (0.55, 0.15, -0.45), (0.55, -0.15, 0.45), (0.55, 0.15, 0.45),
                         (L, -0.15, -0.45), (L, 0.15, -0.45), (L, -0.15, 0.45), (L, 0.15, 0.45),
                         (L + 0.75, -0.15, 0.0), (L + 0.75, 0.15, 0.0)])
            # carved groove along the board (a run of invented letters: short ticks and a line)
            box('ryt', ((0.9 + L) / 2, -0.17, 0.0), (L - 1.1, 0.05, 0.09))
            for t in range(4):
                box('ryt', (1.3 + t * (L - 1.6) / 3.5, -0.17, 0.2 if t % 2 else -0.2), (0.1, 0.05, 0.3))
            box('belki', (0.7, 0, 0), (0.28, 0.42, 0.28))  # the peg through the post
    # the owl on top (wings folded on its body), well above the highest arm
    zt = z0 + 13.6
    with place((0, 0, zt)):
        owl_body()
    with place((0, 0, zt + 3.15), rz=math.radians(255)):  # the owl looks down the old south-west trail
        owl_face()
    # offerings on the plinth: three small lanterns standing on the step, stubs of candles, a pile of pebbles
    for k, a in enumerate((40, 160, 280)):
        ar = math.radians(a)
        lantern((2.55 * math.cos(ar), 2.55 * math.sin(ar), 1.6), 0.8, light=(k != 1))
    for k in range(5):
        a = math.radians(200 + k * 13)
        cyl('grzyb2', (2.4 * math.cos(a), 2.4 * math.sin(a), 1.1), 0.12, 0.3 + 0.1 * (k % 3), 5)
        flame((2.4 * math.cos(a), 2.4 * math.sin(a), 1.4 + 0.1 * (k % 3)), 0.18)
    for k in range(7):
        a = math.radians(95 + k * 9)
        rock('kamien3', (2.5 * math.cos(a) + rr.uniform(-0.2, 0.2), 2.5 * math.sin(a), 1.2), (0.25, 0.2, 0.18), 4300 + k, 6)


# ---------------------------------------------------------------- the giant tree
def chain(m, p0, d0, L, r0, r1, segs, rr, wob=0.35, n=7, up=0.0):
    p = Vector(p0)
    d = Vector(d0).normalized()
    for i in range(segs):
        d = (d + Vector((rr.uniform(-wob, wob), rr.uniform(-wob, wob), rr.uniform(-wob, wob) * 0.5 + up))).normalized()
        q = p + d * (L / segs)
        ra = r0 + (r1 - r0) * i / segs
        rb = r0 + (r1 - r0) * (i + 1) / segs
        limb(m, p, q, ra, rb, n)
        p = q
    return p, d


def leaf_blob(c, s, seed, m=None):
    rr = random.Random(seed)
    m = m or rr.choice(('lisc', 'lisc2', 'lisc3', 'lisc4'))
    blob(m, c, (s * rr.uniform(0.9, 1.15), s * rr.uniform(0.9, 1.15), s * rr.uniform(0.5, 0.68)), seed, 22,
         (0, 0, rr.uniform(0, 6.28)))


TREE_S = 1.45


def giant_tree():
    global G
    G = 'drzewo'
    with place((TRX, TRY, H(TRX, TRY))):
        with scaled(TREE_S):
            giant_tree_body()


def gz(lx, ly):
    """Ground height in the giant tree's scaled local frame."""
    return (H(TRX + lx * TREE_S, TRY + ly * TREE_S) - H(TRX, TRY)) / TREE_S


def giant_tree_body():
    rr = random.Random(57)
    x0 = y0 = z0 = 0.0
    face = math.atan2(-TRY, -TRX)  # towards the junction
    # trunk: fat, twisting, leaning a little over the plaza
    lean = Vector((math.cos(face) * 0.12, math.sin(face) * 0.12, 1)).normalized()
    p = Vector((x0, y0, z0 - 1.5))
    rad = [4.6, 4.0, 3.5, 3.1, 2.8]
    for i, h in enumerate((4.0, 4.0, 3.5, 3.0)):
        q = p + lean * h + Vector((rr.uniform(-0.4, 0.4), rr.uniform(-0.4, 0.4), 0))
        limb('kora', p, q, rad[i], rad[i + 1], 9)
        p = q
    top = p
    # bark ridges (twisted lumps) up the trunk
    for k in range(9):
        a = k * 0.7 + 0.3
        z = z0 + 0.5 + k * 1.3
        rk = 4.1 - k * 0.15
        blob('kora2', (x0 + rk * math.cos(a), y0 + rk * math.sin(a), z), (0.9, 0.9, 1.6), 5700 + k, 8, (0, 0, a))
    # the hollow, facing the plaza, with glowing mushrooms in it
    hx, hy = x0 + 4.0 * math.cos(face), y0 + 4.0 * math.sin(face)
    blob('dziupla', (hx, hy, z0 + 2.4), (0.45, 1.3, 1.9), 5800, 12, (0, 0, face))
    for k in range(3):
        mushroom((hx + 0.6 * math.cos(face) + rr.uniform(-0.3, 0.3), hy + 0.6 * math.sin(face) + rr.uniform(-0.3, 0.3),
                  z0 + 0.4), 0.45 + 0.15 * k, glow=True, seed=k)
    # buttress roots spreading over the mound, two long ones snaking towards the plaza
    for k in range(9):
        a = 2 * math.pi * k / 9 + rr.uniform(-0.2, 0.2)
        L = rr.uniform(8, 12)
        pa = Vector((x0 + 2.8 * math.cos(a), y0 + 2.8 * math.sin(a), z0 + 2.6))
        pm = Vector((x0 + L * 0.5 * math.cos(a), y0 + L * 0.5 * math.sin(a), 0))
        pm.z = gz(pm.x, pm.y) + 0.7
        pe = Vector((x0 + L * math.cos(a), y0 + L * math.sin(a), 0))
        pe.z = gz(pe.x, pe.y) - 0.5
        limb('kora', pa, pm, 1.6, 0.95, 6)
        limb('kora2', pm, pe, 0.95, 0.3, 6)
    for k, da in enumerate((-0.35, 0.3)):
        a = face + da
        p = Vector((x0 + 9 * math.cos(a), y0 + 9 * math.sin(a), 0))
        p.z = gz(p.x, p.y) - 0.1
        for s in range(4):
            q = p + Vector((3.4 * math.cos(a + 0.3 * math.sin(s * 2.1 + k)), 3.4 * math.sin(a + 0.3 * math.sin(s * 2.1 + k)), 0))
            q.z = gz(q.x, q.y) + (0.35 if s % 2 == 0 else -0.25)
            limb('kora2', p, q, 0.7 - s * 0.1, 0.6 - s * 0.1, 5)
            p = q
    # boughs: three big limbs, each forking; crown blobs at the ends, two dead bare limbs
    ends = []
    for k, (ang, el, L) in enumerate(((face + 0.5, 0.55, 11), (face + 2.6, 0.75, 10), (face - 1.9, 0.6, 11),
                                      (face - 0.4, 1.05, 9))):
        d = Vector((math.cos(ang) * math.cos(el), math.sin(ang) * math.cos(el), math.sin(el)))
        e, dd = chain('kora', top, d, L, 2.2, 1.1, 3, rr, 0.22, 7)
        for j in range(3):
            d2 = (dd + Vector((rr.uniform(-0.8, 0.8), rr.uniform(-0.8, 0.8), rr.uniform(-0.1, 0.4)))).normalized()
            e2, _ = chain('kora2', e, d2, rr.uniform(5, 7.5), 1.0, 0.35, 2, rr, 0.3, 6)
            ends.append(e2)
    for k, (ang, el) in enumerate(((face + 1.6, 0.35), (face - 2.9, 0.25))):
        d = Vector((math.cos(ang) * math.cos(el), math.sin(ang) * math.cos(el), math.sin(el)))
        e, dd = chain('martwe', top + Vector((0, 0, -1.5 - k)), d, 9, 0.9, 0.25, 3, rr, 0.35, 5)
        chain('martwe', e - dd * 2.5, (dd + Vector((0, 0, 0.8))).normalized(), 3.5, 0.3, 0.08, 2, rr, 0.4, 4)
    for k, e in enumerate(ends):
        leaf_blob((e.x, e.y, e.z + 1.0), rr.uniform(4.6, 6.2), 5900 + k)
        if k % 2 == 0:
            leaf_blob((e.x + rr.uniform(-3, 3), e.y + rr.uniform(-3, 3), e.z - 0.6), rr.uniform(3.2, 4.2), 5950 + k)
    leaf_blob((top.x, top.y, top.z + 8.5), 7.0, 5990, 'lisc3')
    # mushrooms climbing the trunk (bracket fungi)
    for k in range(6):
        a = face + 1.2 + k * 0.5
        z = z0 + 3 + k * 1.3
        rk = 3.8 - k * 0.12
        with place((x0 + rk * math.cos(a), y0 + rk * math.sin(a), z), rz=a):
            hull('grzyb' if k % 2 else 'grzyb2', [(0, -0.7, 0), (0, 0.7, 0), (0.9, -0.5, 0.1), (0.9, 0.5, 0.1),
                                                  (0, -0.6, 0.3), (0, 0.6, 0.3), (0.6, 0, 0.35)])


# ---------------------------------------------------------------- the ring of standing stones on its terrace
def standing_stone(c, h, w, d, rz, seed, broken=False, tilt=(0.0, 0.0), runes=0):
    rr = random.Random(seed)
    x, y, z = c
    top = h if not broken else h * rr.uniform(0.45, 0.6)
    with place((x, y, z), rz=rz, rx=tilt[0], ry=tilt[1]):
        pts = [(sx * w / 2 * rr.uniform(0.9, 1.1), sy * d / 2 * rr.uniform(0.85, 1.1), -1.2) for sx in (-1, 1) for sy in (-1, 1)]
        pts += [(sx * w / 2 * rr.uniform(0.85, 1.0), sy * d / 2 * rr.uniform(0.8, 1.0), top * 0.55) for sx in (-1, 1) for sy in (-1, 1)]
        if broken:
            pts += [(rr.uniform(-w / 2, w / 2), rr.uniform(-d / 2, d / 2), top + rr.uniform(-0.6, 0.5)) for _ in range(5)]
        else:
            pts += [(sx * w * 0.32, sy * d * 0.35, top - 0.3) for sx in (-1, 1) for sy in (-1, 1)] + [(rr.uniform(-0.2, 0.2) * w, 0, top + 0.2)]
        hull('kamien' if seed % 3 else 'kamien3', pts)
        # moss on the top and down one side
        if not broken:
            hull('mech_k', [(sx * w * 0.36, sy * d * 0.4, top - 0.6) for sx in (-1, 1) for sy in (-1, 1)]
                 + [(sx * w * 0.2, sy * d * 0.3, top + 0.1) for sx in (-1, 1) for sy in (-1, 1)])
        hull('mech_k', [(w * 0.5 + 0.06, sy * d * 0.42, zz) for sy in (-1, 1) for zz in (-0.3, top * 0.35)]
             + [(w * 0.38, sy * d * 0.42, zz) for sy in (-1, 1) for zz in (-0.3, top * 0.35)])
        # carved invented runes on the face towards the centre (-y): spiral steps, a zigzag, rows of dots
        for k in range(runes):
            zc = 0.9 + k * 1.5
            kind = (seed + k) % 3
            if kind == 0:  # zigzag
                for j in range(4):
                    box('runa', (-0.35 + j * 0.23, -d / 2 - 0.02, zc + (0.15 if j % 2 else -0.15)), (0.3, 0.06, 0.1),
                        (0, 0.8 if j % 2 else -0.8, 0))
            elif kind == 1:  # three nested arcs open downwards
                for j in range(3):
                    rad = 0.18 + j * 0.15
                    for t in range(5):
                        a = math.pi * (t + 0.5) / 5
                        box('runa', (rad * math.cos(a), -d / 2 - 0.02, zc - 0.2 + rad * math.sin(a)), (0.09, 0.06, 0.09))
            else:  # a stem with side ticks on one side only, and a dot
                box('runa', (0, -d / 2 - 0.02, zc), (0.08, 0.06, 0.9))
                for j in range(3):
                    box('runa', (0.17, -d / 2 - 0.02, zc - 0.3 + j * 0.3), (0.26, 0.06, 0.07), (0, -0.5, 0))
                box('runa', (-0.3, -d / 2 - 0.02, zc + 0.35), (0.12, 0.06, 0.12))


def stone_ring():
    global G
    G = 'krag'
    rr = random.Random(63)
    n = 11
    for k in range(n):
        a = 2 * math.pi * k / n + 0.2 + rr.uniform(-0.08, 0.08)
        r = 11.5 + rr.uniform(-0.4, 0.4)
        x, y = TX + r * math.cos(a), TY + r * math.sin(a)
        if k == 4:  # the fallen one lies outwards
            with place((x, y, TERR + 0.4), rz=a, ry=math.radians(84)):
                hull('kamien', [(sx * 1.5, sy * 0.85, zz) for sx in (-1, 1) for sy in (-1, 1) for zz in (-0.1, 8.5)])
                hull('mech_k', [(1.55, sy * 0.75, zz) for sy in (-1, 1) for zz in (0.5, 7.5)] + [(1.3, sy * 0.75, zz) for sy in (-1, 1) for zz in (0.5, 7.5)])
            continue
        broken = k in (2, 8)
        standing_stone((x, y, TERR), rr.uniform(8.4, 11.0), rr.uniform(2.8, 3.4), rr.uniform(1.4, 1.8),
                       a - math.pi / 2, 6300 + k, broken, (rr.uniform(-0.05, 0.05), rr.uniform(-0.06, 0.06)),
                       runes=(2 if k % 3 == 0 else 0))
        if broken:  # the snapped-off top lying by its foot
            rock('kamien3', (x + 2.6 * math.cos(a + 0.6), y + 2.6 * math.sin(a + 0.6), TERR + 0.5), (1.6, 0.9, 0.7), 6400 + k, 10, flat=0.4)
    # the hearth stone in the middle: a low round slab with a ring of glowing glyphs and a cold spiral
    cyl('kamien2', (TX, TY, TERR - 0.3), 3.2, 0.9, 12, 3.0)
    cyl('kamien', (TX, TY, TERR + 0.6), 2.9, 0.12, 12, 2.9)
    for k in range(12):
        a = 2 * math.pi * k / 12
        box('runa' if k % 2 else 'ryt', (TX + 2.45 * math.cos(a), TY + 2.45 * math.sin(a), TERR + 0.74), (0.5, 0.16, 0.05), (0, 0, a + math.pi / 2))
    for k in range(16):  # spiral of dots
        a = k * 0.62
        rad = 0.25 + k * 0.1
        box('runa', (TX + rad * math.cos(a), TY + rad * math.sin(a), TERR + 0.74), (0.16, 0.16, 0.05))
    # the terrace's retaining wall of dry stones on its slope (gap for the steps) and the steps up from the plaza
    u = Vector((-TX, -TY, 0)).normalized()
    sa = math.atan2(u.y, u.x)
    for k in range(34):
        a = sa + 0.42 + (2 * math.pi - 0.84) * k / 33
        x, y = TX + 15.2 * math.cos(a), TY + 15.2 * math.sin(a)
        if math.hypot(x, y) > 56:
            continue
        rock('kamien2' if k % 2 else 'kamien', (x, y, TERR - 0.9), (1.5, 1.0, 1.4), 6500 + k, 8, flat=0.5)
    nst = 6
    for k in range(nst):
        dd = 15.4 + k * 1.15
        x, y = TX + u.x * dd, TY + u.y * dd
        zt = TERR - (k + 0.5) * TERR / (nst + 0.3)
        with place((x, y, 0), rz=sa):
            boxr('kamien3' if k % 2 else 'kamien', -0.6, 0.6, -3.2, 3.2, -1.5, zt)
            boxr('mech_k', -0.62, -0.2, -3.25, -2.5, zt - 0.6, zt + 0.06)
    for s in (-1, 1):  # cheek stones beside the steps, each with a glowing rune stone
        with place((TX + u.x * 15.6, TY + u.y * 15.6, 0), rz=sa):
            rock('kamien', (0.4, s * 4.4, TERR - 0.6), (1.6, 1.1, 2.0), 6600 + s, 10, flat=0.4)
    for k in range(4):  # mossy rubble on the terrace
        a = rr.uniform(0, 6.28)
        r = rr.uniform(5, 8)
        rock('kamien2', (TX + r * math.cos(a), TY + r * math.sin(a), TERR), (0.6, 0.5, 0.35), 6700 + k, 7)


# ---------------------------------------------------------------- the travellers' shelter and the well
SHX, SHY = -32.0, -20.5


def footing(x0, x1, y0, y1, m='kamien2'):
    zs = [H(x, y) for x in (x0, (x0 + x1) / 2, x1) for y in (y0, (y0 + y1) / 2, y1)]
    top = max(zs) + 0.35
    boxr(m, x0, x1, y0, y1, min(zs) - 0.8, top)
    return top


def shelter():
    global G
    G = 'schronienie'
    rr = random.Random(71)
    x0, y0 = SHX, SHY
    W, D = 11.0, 7.0
    fz = footing(x0 - W / 2 - 0.4, x0 + W / 2 + 0.4, y0 - D / 2 - 0.4, y0 + D / 2 + 0.4)
    with place((x0, y0, fz)):
        boxr('deski', -W / 2, W / 2, -D / 2, D / 2, 0, 0.25)  # plank floor
        for i in range(9):
            boxr('belki', -W / 2 + i * W / 8 - 0.05, -W / 2 + i * W / 8 + 0.05, -D / 2, D / 2, 0.25, 0.27)
        eave_f, eave_b = 6.0, 4.6
        posts = [(-W / 2 + 0.3, D / 2 - 0.3, eave_f), (W / 2 - 0.3, D / 2 - 0.3, eave_f), (-W / 2 + 0.3, -D / 2 + 0.3, eave_b),
                 (W / 2 - 0.3, -D / 2 + 0.3, eave_b), (0, -D / 2 + 0.3, eave_b)]
        for px, py, ph in posts:
            boxr('drewno', px - 0.3, px + 0.3, py - 0.3, py + 0.3, 0, ph)
        # top plates
        boxr('belki', -W / 2, W / 2, D / 2 - 0.65, D / 2 + 0.05, eave_f, eave_f + 0.55)
        boxr('belki', -W / 2, W / 2, -D / 2 - 0.05, -D / 2 + 0.65, eave_b, eave_b + 0.55)
        for sx in (-1, 1):
            beam('belki', (sx * (W / 2 - 0.3), -D / 2 + 0.3, eave_b + 0.4), (sx * (W / 2 - 0.3), D / 2 - 0.3, eave_f + 0.4), 0.5)
        # back wall and side walls: vertical planks only
        nb = 18
        for i in range(nb):
            xx = -W / 2 + 0.3 + (W - 0.6) * (i + 0.5) / nb
            boxr('stare' if i % 3 else 'stare2', xx - 0.29, xx + 0.29, -D / 2 + 0.05, -D / 2 + 0.3, 0.25, eave_b - rr.uniform(0, 0.15))
        for sx in (-1, 1):
            for i in range(7):
                yy = -D / 2 + 0.6 + (D - 1.6) * (i + 0.5) / 7
                hgt = 2.6 if yy > 0.6 else eave_b - 0.2
                boxr('stare' if i % 2 else 'stare2', sx * (W / 2 - 0.3) - 0.12, sx * (W / 2 - 0.3) + 0.12, yy - 0.37, yy + 0.37, 0.25, hgt)
        # mono-pitch shingle roof sloping to the back, overhanging all round
        zf, zb = eave_f + 0.9, eave_b + 0.75
        ov = 1.4
        hull('gont', [(sx * (W / 2 + ov), yy, zz + dz) for sx in (-1, 1)
                      for yy, zz in ((D / 2 + ov, zf + 0.25), (-D / 2 - ov, zb - 0.25)) for dz in (0, 0.35)])
        for i in range(6):  # shingle courses
            t = (i + 0.5) / 6
            yy = D / 2 + ov - t * (D + 2 * ov)
            zz = zf + 0.25 + (zb - zf - 0.5) * t + 0.42
            beam('gont2', (-(W / 2 + ov + 0.05), yy, zz), ((W / 2 + ov + 0.05), yy, zz), 0.16, 0.5)
        boxr('belki', -(W / 2 + ov + 0.1), W / 2 + ov + 0.1, D / 2 + ov - 0.2, D / 2 + ov + 0.1, zf - 0.05, zf + 0.6)
        # bench along the back wall, a small table, a lantern on a shelf, firewood, a barrel and a sack
        boxr('deski', -W / 2 + 0.8, W / 2 - 0.8, -D / 2 + 0.4, -D / 2 + 1.7, 1.7, 2.05)
        for xx in (-W / 2 + 1.3, 0, W / 2 - 1.3):
            boxr('belki', xx - 0.2, xx + 0.2, -D / 2 + 0.6, -D / 2 + 1.5, 0.25, 1.7)
        boxr('deski', -1.4, 1.4, -0.2, 1.4, 2.5, 2.75)
        for sx in (-1, 1):
            boxr('belki', sx * 1.0 - 0.18, sx * 1.0 + 0.18, 0.4, 0.8, 0.25, 2.5)
        cyl('grzyb2', (0.6, 0.6, 2.75), 0.14, 0.45, 5)
        flame((0.6, 0.6, 3.2), 0.2)
        boxr('belki', -2.2, 0.2, -D / 2 + 0.3, -D / 2 + 0.95, 3.9, 4.05)  # shelf
        lantern((-1.0, -D / 2 + 0.65, 4.55), 0.9)
        for k in range(4):  # firewood stack against the east wall, outside
            for j in range(5 - k):
                cyl('polana', (W / 2 + 0.75, -D / 2 + 1.0 + j * 0.85 + k * 0.42, 0.45 + k * 0.72), 0.38, 2.3, 6,
                    None, (0, math.pi / 2, 0))
                cyl('sloj', (W / 2 + 0.75 + 1.16, -D / 2 + 1.0 + j * 0.85 + k * 0.42, 0.45 + k * 0.72), 0.3, 0.05, 6,
                    None, (0, math.pi / 2, 0))
        barrel((-W / 2 + 1.3, D / 2 - 1.2, 0.25), 2.6, 0.95)
        sack((-W / 2 + 2.9, D / 2 - 0.9, 0.25), 0.8, seed=3)
    # lantern post at the shelter's front corner by the road
    lantern_post((x0 - W / 2 - 1.0, y0 + D / 2 + 1.6), 6.5)


def well():
    global G
    G = 'studnia'
    x0, y0 = -18.5, -33.0
    z0 = H(x0, y0)
    n = 10
    for row in range(3):
        for i in range(n):
            a = 2 * math.pi * (i + (0.5 if row % 2 else 0)) / n
            with place((x0, y0, z0 - 0.4 + row * 0.85), rz=a):
                boxr('kamien' if (i + row) % 3 else 'kamien3', 2.05, 2.95, -0.72, 0.72, 0, 0.82)
    cyl('kamien2', (x0, y0, z0 + 2.15), 3.15, 0.35, n, 3.0, (0, 0, math.pi / n))
    cyl('mech_k', (x0, y0, z0 + 2.5), 3.0, 0.06, n, 2.6, (0, 0, math.pi / n))
    cyl('woda', (x0, y0, z0 + 0.5), 2.1, 0.05, 10)
    # a plank lid half drawn over the shaft, a bucket and a coil of rope on the rim
    with place((x0 - 0.7, y0, z0 + 2.5), rz=0.25):
        for i in range(5):
            boxr('stare' if i % 2 else 'stare2', -2.2 + i * 0.66, -1.62 + i * 0.66, -2.3, 2.3, 0, 0.18)
        boxr('belki', -2.2, 1.1, -1.6, -1.15, 0.18, 0.36)
        boxr('belki', -2.2, 1.1, 1.15, 1.6, 0.18, 0.36)
    cyl('beczka', (x0 + 2.3, y0 + 1.4, z0 + 2.5), 0.6, 1.0, 8, 0.75)
    cyl('obrecz', (x0 + 2.3, y0 + 1.4, z0 + 3.3), 0.78, 0.12, 8)
    cyl('woda', (x0 + 2.3, y0 + 1.4, z0 + 3.42), 0.66, 0.02, 8)
    for k in range(3):
        cyl('lina', (x0 + 2.2, y0 - 1.6, z0 + 2.52 + k * 0.16), 0.75 - k * 0.12, 0.14, 8, None)
    # a stone trough beside it
    with place((x0 + 4.5, y0 - 2.6, H(x0 + 4.5, y0 - 2.6)), rz=0.5):
        boxr('kamien2', -2.0, 2.0, -0.8, 0.8, -0.3, 1.0)
        boxr('woda', -1.7, 1.7, -0.55, 0.55, 0.85, 0.9)


# ---------------------------------------------------------------- lanterns, waystones, rocks, trees, mushrooms
def lantern_post(xy, h=6.5, rz=0.0):
    x, y = xy
    z = H(x, y)
    rock('kamien2', (x, y, z + 0.1), (0.9, 0.9, 0.5), int(x * 7 + y * 3) % 997, 8, flat=0.4)
    cyl('belki', (x, y, z - 0.5), 0.28, h + 0.5, 6, 0.22)
    cyl('belki', (x, y, z + h - 0.05), 0.42, 0.25, 6)
    lantern((x, y, z + h + 0.75), 1.2)
    cyl('metal', (x, y, z + h + 1.6), 0.15, 0.5, 4, 0.0)


def mushroom(c, s=1.0, glow=False, seed=0):
    rr = random.Random(seed * 31 + 7)
    x, y, z = c
    tl = (rr.uniform(-0.15, 0.15), rr.uniform(-0.15, 0.15), 0)
    cyl('grzyb2', (x, y, z - 0.1), 0.16 * s, 0.9 * s, 5, 0.12 * s, tl)
    cap = 'grzyb_sw' if glow else 'grzyb'
    cyl(cap, (x + tl[1] * -0.8 * s, y + tl[0] * 0.8 * s, z + 0.75 * s), 0.55 * s, 0.35 * s, 7, 0.0, tl)


def mushroom_patch(x, y, n, seed, glow_every=3, spread=1.6):
    rr = random.Random(seed)
    for k in range(n):
        px, py = x + rr.uniform(-spread, spread), y + rr.uniform(-spread, spread)
        mushroom((px, py, H(px, py)), rr.uniform(0.5, 1.15), glow=(k % glow_every == 0), seed=seed + k)


def fern(x, y, s, seed):
    rr = random.Random(seed)
    z = H(x, y)
    for k in range(6):
        a = 2 * math.pi * k / 6 + rr.uniform(-0.3, 0.3)
        L = s * rr.uniform(1.6, 2.2)
        d = (math.cos(a), math.sin(a))
        hull('paproc' if k % 2 else 'paproc2', [(x, y, z), (x + d[0] * L * 0.5 - d[1] * 0.35 * s, y + d[1] * L * 0.5 + d[0] * 0.35 * s, z + L * 0.55),
                                               (x + d[0] * L * 0.5 + d[1] * 0.35 * s, y + d[1] * L * 0.5 - d[0] * 0.35 * s, z + L * 0.55),
                                               (x + d[0] * L, y + d[1] * L, z + L * 0.25)])


def face_rz(fx, fy):
    """rz that turns a stone's carved face (local -y) towards direction (fx, fy)."""
    return math.atan2(fx, -fy)


def waystone(x, y, rz, h, seed):
    z = H(x, y)
    standing_stone((x, y, z), h, 1.7, 1.0, rz, seed, runes=2)


def fir(x, y, h, seed):
    rr = random.Random(seed)
    z = H(x, y) - 0.6
    limb('kora', (x, y, z), (x, y, z + h * 0.35), 0.6, 0.45, 6)
    tiers = 4
    for k in range(tiers):
        zb = z + h * (0.18 + 0.19 * k)
        r = h * (0.32 - 0.06 * k)
        cyl(('igly', 'igly2', 'lisc2')[k % 3], (x, y, zb), r, h * 0.3, 8, 0.0, (0, 0, rr.uniform(0, 1)))


def old_tree(x, y, h, seed, dead=False):
    rr = random.Random(seed)
    z = H(x, y) - 0.6
    top, d = chain('kora' if not dead else 'martwe', (x, y, z), (0, 0, 1), h * 0.55, 1.2, 0.7, 3, rr, 0.12, 6)
    for k in range(3 if not dead else 4):
        a = 2 * math.pi * k / 3 + rr.uniform(-0.4, 0.4)
        dd = Vector((math.cos(a) * 0.7, math.sin(a) * 0.7, 0.8))
        e, _ = chain('kora2' if not dead else 'martwe', top, dd, h * 0.35, 0.6, 0.15, 2, rr, 0.3, 5)
        if not dead:
            leaf_blob((e.x, e.y, e.z + 0.8), h * 0.22, seed * 10 + k)
    if not dead:
        leaf_blob((top.x, top.y, top.z + h * 0.32), h * 0.26, seed * 10 + 9)


def outcrop(x, y, s, seed, n=4):
    rr = random.Random(seed)
    for k in range(n):
        px, py = x + rr.uniform(-s, s), y + rr.uniform(-s, s)
        sz = s * rr.uniform(0.45, 0.9)
        rock('kamien2' if k % 2 else 'kamien', (px, py, H(px, py) + sz * 0.15), (sz * 1.3, sz, sz * rr.uniform(0.7, 1.2)), seed * 10 + k, 10, flat=0.3)
        if k == 0:
            hull('mech_k', [(px + rr.uniform(-sz, sz) * 0.8, py + rr.uniform(-sz, sz) * 0.7, H(px, py) + sz * rr.uniform(0.6, 1.0)) for _ in range(7)])


def dressing():
    rr = random.Random(83)
    global G
    # lantern posts along the roads (lanterns stand on the posts, nothing hangs)
    G = 'latarnie'
    for xy in ((-17, 6.0), (-44, -14.5), (17, 4.5), (43, -1.0), (-5.5, 17), (19, 40), (0.5, -24), (-10.5, -52)):
        lantern_post(xy)
    # waystones at the four road mouths and two by the plaza
    G = 'runy'
    for k, (rd, side) in enumerate((('W', 1), ('E', -1), ('N', 1), ('S', -1))):
        name, hw, pts = [r for r in ROADS if r[0] == rd][0]
        p = Vector((*pts[-2], 0)).lerp(Vector((*pts[-1], 0)), 0.15)
        q = Vector((*pts[-1], 0)) - Vector((*pts[-2], 0))
        nrm = Vector((-q.y, q.x, 0)).normalized()
        s = p + nrm * side * (hw + 2.6)
        waystone(s.x, s.y, face_rz(-nrm.x * side, -nrm.y * side), 4.6 + (k % 2) * 0.8, 7100 + k)
    waystone(-12.0, 13.5, face_rz(12.0, -13.5), 3.6, 7110)
    waystone(13.5, -15.5, face_rz(-13.5, 15.5), 3.2, 7111)
    # rocks: outcrops on the bank, rock faces flanking the road cuttings
    G = 'skaly'
    for k, (x, y, s) in enumerate(((-60, 14, 3.4), (-52, -36, 3.0), (-4, -62, 3.2), (30, -54, 3.6), (58, -36, 3.0),
                                   (60, 18, 3.4), (-14, 60, 3.0), (48, 50, 3.2), (-46, 44, 2.6), (64, -2, 2.4))):
        outcrop(x, y, s, 7200 + k)
    for name, hw, pts in ROADS:
        p = Vector((*pts[-2], 0))
        q = Vector((*pts[-1], 0)) - p
        nrm = Vector((-q.y, q.x, 0)).normalized()
        for t in (0.35, 0.7):
            c = p + q * t
            for s in (-1, 1):
                e = c + nrm * s * (hw + 5.5)
                if e.length > RMAX - 1:
                    continue
                rock('kamien2', (e.x, e.y, H(e.x, e.y) * 0.6), (2.6, 2.0, 2.6), int(7300 + t * 10 + s + hw * 7), 10, flat=0.3)
    # trees on the bank: firs, old broadleaves and a few dead snags; a fallen log in the clearing's edge
    G = 'drzewa'
    for k, (x, y, h) in enumerate(((-58, 28, 22), (-62, -26, 20), (-40, -50, 19), (12, -63, 21), (44, -48, 18),
                                   (63, 6, 22), (56, 34, 19), (-30, 58, 21), (36, 58, 20), (-56, 46, 18), (2, 63, 17))):
        fir(x, y, h, 7400 + k)
    for k, (x, y, h) in enumerate(((-46, -34, 15), (54, -24, 16), (-18, 58, 15), (60, 44, 14))):
        old_tree(x, y, h, 7500 + k)
    for k, (x, y, h) in enumerate(((22, -58, 11), (-58, 4, 10), (40, 47, 9))):
        old_tree(x, y, h, 7600 + k, dead=True)
    lx, ly = 37.0, -24.0
    a, b = Vector((lx - 6.6, ly - 2.4, 0)), Vector((lx + 6.6, ly + 2.4, 0))
    a.z, b.z = H(a.x, a.y) + 1.0, H(b.x, b.y) + 0.85
    limb('kora', a, b, 1.2, 0.95, 7)
    limb('kora2', a - (b - a).normalized() * 0.4, a, 1.25, 1.25, 7)
    cyl('sloj', tuple(a - (b - a).normalized() * 0.45), 1.12, 0.05, 7, None, (0, math.pi / 2, math.atan2(b.y - a.y, b.x - a.x)))
    m = a.lerp(b, 0.6)
    limb('martwe', m, m + Vector((-0.8, 2.4, 2.2)), 0.35, 0.12, 5)
    mushroom_patch(lx - 2, ly + 1.8, 5, 7700)
    # roots, mushrooms and ferns all over
    G = 'grzyby'
    for k, (x, y, n) in enumerate(((-26, 18, 7), (-44, 18, 6), (-30, 36, 5), (-40, 34, 5), (-20, 28, 4), (24, 26, 4),
                                   (-28, -26, 4), (-15, -29, 3), (36, -13, 3), (10, -40, 4), (-54, -22, 4), (28, 47, 4),
                                   (50, 22, 3), (-8, 44, 4), (-36, -40, 4))):
        mushroom_patch(x, y, n, 7800 + k * 17, glow_every=2 if k < 5 else 3)
    # a fairy ring of pale mushrooms in the open south-east (walk-through, no collision)
    for k in range(14):
        a = 2 * math.pi * k / 14
        x, y = 26 + 5.5 * math.cos(a), -27 + 5.5 * math.sin(a)
        mushroom((x, y, H(x, y)), 0.55 + 0.15 * (k % 3), glow=(k % 2 == 0), seed=7900 + k)
    for k, (x, y) in enumerate(((-24, 12), (-48, 12), (-22, 40), (-44, 38), (22, 18), (46, 18), (-40, -8), (-24, -40),
                                (-6, -40), (8, -48), (46, -8), (-52, -24), (30, 42), (-6, 50), (52, -14), (-56, 26),
                                (12, 52), (-34, -46))):
        fern(x, y, rr.uniform(0.9, 1.3), 8000 + k)
    G = 'korzenie'
    for k, (x, y, a, L) in enumerate(((-55, -30, 0.6, 9), (50, -40, 2.4, 8), (-6, 56, -1.4, 8), (54, 26, 3.6, 7),
                                      (-28, -48, 1.2, 7), (20, 56, -2.2, 7))):
        p = Vector((x, y, 0))
        for s in range(4):
            q = p + Vector((L / 4 * math.cos(a + 0.4 * math.sin(s * 1.7)), L / 4 * math.sin(a + 0.4 * math.sin(s * 1.7)), 0))
            limb('kora2', (p.x, p.y, H(p.x, p.y) + (0.3 if s % 2 else -0.1)), (q.x, q.y, H(q.x, q.y) + (-0.1 if s % 2 else 0.3)),
                 0.55 - s * 0.09, 0.46 - s * 0.09, 5)
            p = q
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
        p.inputs['Roughness'].default_value = 1.0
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
    stops = [(0.0, '#B07A62'), (0.05, '#7A6670'), (0.16, '#46506A'), (0.4, '#262C46'), (1.0, '#121628')]
    cr.elements[0].position, cr.elements[0].color = stops[0][0], (*lin(stops[0][1]), 1)
    cr.elements[1].position, cr.elements[1].color = stops[-1][0], (*lin(stops[-1][1]), 1)
    for pos, hx in stops[1:-1]:
        e = cr.elements.new(pos)
        e.color = (*lin(hx), 1)
    bg.inputs['Strength'].default_value = 1.1




# ---------------------------------------------------------------- render-only context
FIGS = [(-48.0, -7.0, -1.45), (6.0, 9.0, 2.6), (28.0, 31.0, 0.3)]


def context_scene():
    global G
    G = 'ctx'
    rr = random.Random(9)
    # forest floor round the model's bowl
    n = 88
    inner = []
    outer = []
    for i in range(n):
        a = 2 * math.pi * i / n
        x, y = (RMAX - 0.4) * math.cos(a), (RMAX - 0.4) * math.sin(a)
        inner.append((x, y, H(x, y) - 0.05))
        outer.append((900 * math.cos(a), 900 * math.sin(a), 0.5))
    strip('c_ground', outer, inner)
    # the roads running on into the forest
    for name, hw, pts in ROADS:
        p = Vector((*pts[-2], 0))
        d = (Vector((*pts[-1], 0)) - p).normalized()
        nrm = Vector((-d.y, d.x, 0))
        A, B = [], []
        for k in range(9):
            c = p + d * (24 + k * 30)
            A.append(tuple(c + nrm * hw + Vector((0, 0, 0.6))))
            B.append(tuple(c - nrm * hw + Vector((0, 0, 0.6))))
        strip('c_road', A, B, closed=False)

    def on_road(x, y):
        for name, hw, pts in ROADS:
            p = Vector((*pts[-2], 0))
            d = (Vector((*pts[-1], 0)) - p).normalized()
            v = Vector((x, y, 0)) - p
            t = v.dot(d)
            if t > -10 and (v - d * t).length < hw + 9:
                return True
        return False

    # the dark forest round the clearing: firs and broadleaves
    k = 0
    while k < 230:
        a = rr.uniform(0, 2 * math.pi)
        d = rr.uniform(72, 260)
        x, y = d * math.cos(a), d * math.sin(a)
        if on_road(x, y):
            continue
        az = math.degrees(a)
        if d < 210 and (abs((az + 133 + 180) % 360 - 180) < 28 or abs((az - 44 + 180) % 360 - 180) < 28):
            continue  # keep the two 3/4 camera views open
        h = rr.uniform(18, 30)
        if k % 3:
            cyl('c_trunk', (x, y, 0), 0.7, h * 0.3, 5, 0.5)
            for t in range(3):
                cyl('c_fir' if (k + t) % 2 else 'c_fir2', (x, y, h * (0.2 + 0.22 * t)), h * (0.3 - 0.07 * t), h * 0.34, 7, 0.0)
        else:
            cyl('c_trunk', (x, y, 0), 0.9, h * 0.6, 5, 0.6)
            blob('c_leaf', (x, y, h * 0.75), (h * 0.3, h * 0.3, h * 0.24), 3000 + k, 12)
        k += 1
    # far hills, and the red Blood Cliffs to the east
    for k in range(16):
        a = 2 * math.pi * k / 16 + rr.uniform(-0.1, 0.1)
        d = rr.uniform(520, 700)
        cyl('c_hill' if k % 2 else 'c_hill2', (d * math.cos(a), d * math.sin(a), -5), rr.uniform(180, 260), rr.uniform(60, 120), 7, 20)
    for k in range(9):
        y = -260 + k * 60 + rr.uniform(-10, 10)
        pass
    for (fx, fy, frz) in FIGS:
        with place((fx, fy, H(fx, fy)), rz=frz):
            boxr('c_man', -0.55, -0.05, -0.3, 0.3, 0, 2.2)
            boxr('c_man', 0.05, 0.55, -0.3, 0.3, 0, 2.2)
            boxr('c_man', -0.65, 0.65, -0.38, 0.38, 2.2, 4.0)
            boxr('c_man', -1.0, -0.68, -0.3, 0.3, 2.0, 3.9)
            boxr('c_man', 0.68, 1.0, -0.3, 0.3, 2.0, 3.9)
            box('c_man', (0, 0, 4.5), (0.8, 0.8, 1.0))
    # ground mist standing in the bowl (render only; in the game it is the area's mist effect)


def mist_volume(coll):
    b = bmesh.new()
    bmesh.ops.create_cone(b, cap_ends=True, segments=32, radius1=80, radius2=80, depth=9.0)
    bmesh.ops.translate(b, verts=b.verts, vec=Vector((0, 0, 4.0)))
    me = bpy.data.meshes.new('mist')
    b.to_mesh(me)
    b.free()
    ob = bpy.data.objects.new('mist', me)
    coll.objects.link(ob)
    m = bpy.data.materials.new('mist')
    m.use_nodes = True
    nt = m.node_tree
    nt.nodes.clear()
    out = nt.nodes.new('ShaderNodeOutputMaterial')
    vol = nt.nodes.new('ShaderNodeVolumePrincipled')
    tc = nt.nodes.new('ShaderNodeTexCoord')
    sep = nt.nodes.new('ShaderNodeSeparateXYZ')
    mr = nt.nodes.new('ShaderNodeMapRange')
    mr.inputs['From Min'].default_value = 0.0
    mr.inputs['From Max'].default_value = 1.0
    mr.inputs['To Min'].default_value = float(arg('--mist', '0.04'))
    mr.inputs['To Max'].default_value = 0.0
    nt.links.new(tc.outputs['Generated'], sep.inputs[0])
    nt.links.new(sep.outputs['Z'], mr.inputs['Value'])
    # fade out towards the cylinder's side: radial distance of the generated XY from the middle
    vm = nt.nodes.new('ShaderNodeVectorMath')
    vm.operation = 'SUBTRACT'
    vm.inputs[1].default_value = (0.5, 0.5, 0.0)
    sep2 = nt.nodes.new('ShaderNodeSeparateXYZ')
    cmb = nt.nodes.new('ShaderNodeCombineXYZ')
    ln = nt.nodes.new('ShaderNodeVectorMath')
    ln.operation = 'LENGTH'
    fade = nt.nodes.new('ShaderNodeMapRange')
    fade.interpolation_type = 'SMOOTHSTEP'
    fade.inputs['From Min'].default_value = 0.36
    fade.inputs['From Max'].default_value = 0.5
    fade.inputs['To Min'].default_value = 1.0
    fade.inputs['To Max'].default_value = 0.0
    mul = nt.nodes.new('ShaderNodeMath')
    mul.operation = 'MULTIPLY'
    nt.links.new(tc.outputs['Generated'], vm.inputs[0])
    nt.links.new(vm.outputs[0], sep2.inputs[0])
    nt.links.new(sep2.outputs['X'], cmb.inputs['X'])
    nt.links.new(sep2.outputs['Y'], cmb.inputs['Y'])
    nt.links.new(cmb.outputs[0], ln.inputs[0])
    nt.links.new(ln.outputs['Value'], fade.inputs['Value'])
    nt.links.new(mr.outputs['Result'], mul.inputs[0])
    nt.links.new(fade.outputs['Result'], mul.inputs[1])
    nt.links.new(mul.outputs[0], vol.inputs['Density'])
    vol.inputs['Color'].default_value = (*lin('#B8C4DA'), 1)
    nt.links.new(vol.outputs[0], out.inputs['Volume'])
    me.materials.append(m)


SHOTS = [
    ((-92.0, -98.0, 66.0), (2.0, 4.0, 5.0), 24, 'PERSP'),          # (1) 3/4 hero from the south-west
    ((96.0, 92.0, 58.0), (-4.0, -2.0, 6.0), 24, 'PERSP'),          # (2) 3/4 from the north-east, over the stone ring
    ((0.0, 0.0, 300.0), (0.0, 0.0001, 0.0), 0, 'ORTHO'),           # (3) top-down footprint (check)
    ((-72.0, -10.8, 5.0), (0.0, 2.0, 12.0), 24, 'PERSP'),            # (4) player eye on the west road, entering
    ((16.0, -20.0, 9.0), (0.0, 0.0, 15.0), 24, 'PERSP'),            # (5) check: the totem
    ((-14.0, -2.0, 10.0), (-28.0, -26.0, 3.0), 24, 'PERSP'),        # (6) check: shelter and well
    ((-8.0, 4.0, 8.0), (-36.0, 27.0, 10.0), 24, 'PERSP'),           # (7) check: the giant tree
]


def render_all():
    sc = bpy.context.scene
    sc.render.engine = 'CYCLES'
    sc.cycles.device = 'CPU'
    sc.cycles.samples = SAMPLES
    sc.cycles.use_denoising = True
    sc.cycles.max_bounces = 4
    sc.cycles.transparent_max_bounces = 10
    sc.render.threads_mode = 'FIXED'
    sc.render.threads = 1
    sc.render.resolution_x, sc.render.resolution_y = 1280, 800
    sc.render.resolution_percentage = int(arg('--pct', '100'))
    sc.view_settings.view_transform = 'AgX'
    sc.view_settings.look = 'AgX - Medium High Contrast'
    sc.view_settings.exposure = float(arg('--exposure', '1.3'))
    setup_world()
    sun = bpy.data.objects.new('sun', bpy.data.lights.new('sun', 'SUN'))
    sun.data.energy = 2.0
    sun.data.color = (1.0, 0.62, 0.45)
    sun.data.angle = 0.05
    sun.rotation_euler = Euler((math.radians(68), 0, math.radians(-110)), 'XYZ')
    sun.visible_glossy = False
    sc.collection.objects.link(sun)
    fill = bpy.data.objects.new('fill', bpy.data.lights.new('fill', 'SUN'))
    fill.data.energy = 1.5
    fill.data.color = (0.55, 0.65, 1.0)
    fill.rotation_euler = Euler((math.radians(40), 0, math.radians(60)), 'XYZ')
    fill.visible_glossy = False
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
    only = [int(c) for c in arg('--shots', '1234')]
    for i, (loc, tgt, lens, kind) in enumerate(SHOTS, 1):
        if i not in only:
            continue
        cam.location = loc
        look_at(cam, tgt)
        cam.data.type = kind
        if kind == 'ORTHO':
            cam.data.ortho_scale = 160.0
            cam.rotation_euler = (0, 0, 0)
        else:
            cam.data.lens = lens
        cam.data.clip_end = 4000
        sc.render.filepath = os.path.join(HERE, '%s_%d.png' % (VER, i))
        bpy.ops.render.render(write_still=True)
        print('RENDER', sc.render.filepath)


def main():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    ground()
    roads()
    totem()
    giant_tree()
    stone_ring()
    shelter()
    well()
    dressing()
    sc = bpy.context.scene
    model = bpy.data.collections.new('mglisty_rozstaj')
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
    print('TRIS', n, 'OBJECTS', len(objs), 'BBOX', [round(min(v[i] for v in vs), 1) for i in range(3)],
          [round(max(v[i] for v in vs), 1) for i in range(3)])
    print('LIGHTS', len(LIGHTS))
    for p, w, _ in LIGHTS:
        print('  LIGHT (%.1f, %.1f, %.1f) %d' % (p[0], p[1], p[2], w))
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
        if MIST:
            mist_volume(ctxc)
        render_all()


main()
