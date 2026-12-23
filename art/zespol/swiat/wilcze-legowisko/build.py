"""Wilcze Legowisko v01 (swiat.wilcze-legowisko): the Wolves' Den on Wilcze Wzgorza in Szepczace Laki (lvl 3-7).

A craggy tor of leaning, layered rock fangs (crest ~45 studs, with a lone wind-bent pine on it) closes the back of an
open grassy bowl. The howling rock, a long tapering slab, juts out of its face over the bowl's edge; a natural rock ramp
climbs to it along the tor's east side. At the foot three dark den hollows lie under leaning slabs, each with a bed of
flattened grass, tufts of shed fur and clean old bones. A spring runs down the west face into a small pool, its runnel
is lost in the reeds. Grassy banks ring the bowl; trodden paths fan out of the flat plaza to the dens, the ramp, over
the west bank and north through the gap between two leaning boulders. Claw-scratched trunks, tall grass, wildflowers.
Wild: no buildings, no props, no lights but the amber eyes in the dens' dark.

Units: 1 Blender unit = 1 stud. Origin = the footprint's middle at terrain level. The approach comes from -Y (at rot 0
the map's north), the tor is at +Y. Blender Z up, the GLB is Y up (game: x, z, -y). One object per element group
(legowisko_<group>), each with its own material slots, object origin = bottom centre; the 1-stud marker cube
`world_wolf_den_01__ref` sits at the scene origin.

    /tmp/bpyenv/bin/python build.py --ver v01 [--no-render] [--samples 24] [--shots 1234] [--scale 100]

Renders (Cycles, 1 thread): <ver>_1 3/4 game camera from the north-west, <ver>_2 low 3/4 from the other side, <ver>_3
top-down footprint, <ver>_4 player eye on the approach path. Ground outside the outline, trees, ridges and figures are
render-only. Montage: python3 montage.py v01 "<tris>"
"""
import math
import os
import random
import sys

import bpy  # noqa: E402
import bmesh
from mathutils import Euler, Matrix, Vector
from mathutils.bvhtree import BVHTree
from mathutils.geometry import delaunay_2d_cdt

argv = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else sys.argv[1:]


def arg(name, default=None):
    return argv[argv.index(name) + 1] if name in argv else default


HERE = os.path.dirname(os.path.abspath(__file__))
VER = arg('--ver', 'v01')
SAMPLES = int(arg('--samples', '24'))
OUT = arg('--out', HERE)      # scratch previews go elsewhere
RENDER = '--no-render' not in argv
REF = 'world_wolf_den_01'
PREFIX = 'legowisko_'

PAL = {
    # weathered grey rock in layers, dark undersides, the dens' dark
    'skala': '#84878A', 'skala2': '#6F7377', 'skala3': '#9A9C9A', 'skala_c': '#53565A', 'mrok': '#0B0A0C',
    # bright grass, trodden and flattened grass, earth
    'trawa': '#6E9A48', 'trawa2': '#5D8C3E', 'trawa3': '#7DA64B', 'mech': '#55803E', 'wygon': '#8E9A55',
    'sloma': '#B3A062', 'sloma2': '#9A8A52', 'ziemia': '#8C7A5E', 'ziemia2': '#7A6850', 'slad': '#5E4E3C',
    # bark, scratched wood, foliage
    'kora': '#4A3A2E', 'kora2': '#5E4B3A', 'drewno_j': '#C9A77A', 'martwe': '#8A7D6C', 'igly': '#35603A',
    'igly2': '#44743F', 'lisc': '#4F7A3A', 'lisc2': '#5D8C3E', 'trzcina': '#7C8A48',
    'kwiat_z': '#EAC94A', 'kwiat_b': '#F2EFE6', 'kwiat_f': '#9A78C0', 'kwiat_n': '#6F8FD0',
    # bones, fur, water, eyes
    'kosc': '#E6DFCE', 'kosc2': '#CFC5AE', 'oczodol': '#2A2420', 'siersc': '#A9A8A6', 'siersc2': '#6F6E70',
    'woda': '#5E92AE', 'woda2': '#DCEFF6', 'woda3': '#8EC3DA', 'oko': '#FFC23A',
}
EMIT = {'oko': 5.0}
ROUGH = {'woda': 0.08, 'woda2': 0.3, 'woda3': 0.15}
METAL = {}
CTX = {'c_grass': '#699446', 'c_grass2': '#648E42', 'c_hill': '#5B8440', 'c_road': '#7A6650', 'c_tree': '#2E5A34',
       'c_tree2': '#3A6A3A', 'c_far': '#4A5A78', 'c_far2': '#3E4C68', 'c_snow': '#DCE5F0', 'c_man': '#3C4560',
       'c_wolf': '#6A6A70', 'c_wolf2': '#4C4C54', 'c_trunk': '#3A2C22'}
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


# ---------------------------------------------------------------- layout
RX, RY = 66.0, 62.0                      # the footprint's outline
PX, PY, PR = 0.0, -20.0, 17.0            # the pack's plaza: flat, trodden, empty
PLZ = 0.4                                # its level over the terrain pad
RAMP = [(50.0, -7.0, None), (48.5, 9.0, 8.6), (38.5, 20.0, 14.4), (23.0, 23.0, 20.0), (8.0, 21.5, 24.6)]
RW = 4.6                                 # the ramp's half width
LR, LT = Vector((4.0, 24.0, 24.6)), Vector((-6.6, -2.0, 31.6))   # the howling rock: root and tip (top surface)
POOL = (-27.5, 4.0, 5.6, 4.6)
DENS = [(-14.0, 9.0, 0.06, 9.0, 7.6, 11), (20.0, 8.0, -0.12, 8.2, 6.8, 12), (-41.0, 9.5, 0.55, 7.6, 6.2, 13)]
GATE = [(-12.5, -48.5), (12.5, -49.5)]
PATHS = [   # trodden dirt: points, half width
    ([(0, -61.5), (0.6, -52), (-0.5, -43), (0, -35)], 3.0),
    ([(-6, -10), (-11, -2), (-14, 6)], 1.7),
    ([(6, -9), (13, 0), (19.5, 5)], 1.6),
    ([(15, -20), (30, -18), (42, -14), (50, -6.5)], 2.0),
    ([(-14, -24), (-30, -24), (-46, -20), (-60.5, -17)], 1.7),
    ([(-24, -23.5), (-35, -12), (-40.5, 2), (-40.8, 7)], 1.5),
    ([(-13, -14), (-19, -7), (-22.5, -2.5)], 1.3),
]


def smooth(t):
    t = max(0.0, min(1.0, t))
    return t * t * (3 - 2 * t)


def outline(a):
    k = 1 + 0.025 * math.sin(3 * a + 1.1) + 0.02 * math.sin(5 * a + 0.4) - 0.02
    return RX * k * math.cos(a), RY * k * math.sin(a)


def edge(x, y):
    """0 in the middle, 1 on the outline."""
    a = math.atan2(y / RY, x / RX)
    ox, oy = outline(a)
    return math.hypot(x, y) / math.hypot(ox, oy)


def land(x, y):
    """The grass: a flat plaza, banks round the bowl open to the north gate and low before the dens, falling to 0."""
    d = math.hypot(x - PX, y - PY)
    off = abs(math.degrees(math.atan2(x - PX, -(y - PY))))       # 0 = towards the gate
    bank = smooth((d - 21) / 17) * smooth((off - 14) / 26) * (6.0 + 1.6 * math.sin(x * 0.11 + 1) * math.cos(y * 0.09))
    tor = smooth((y + 6) / 10) * (1 - smooth((abs(x + 2) - 46) / 8))
    bank *= 1 - 0.86 * tor
    f = smooth((1 - edge(x, y)) / 0.26)
    return PLZ + (bank + 0.35 * smooth((d - 20) / 8) * math.sin(x * 0.4) * math.cos(y * 0.37)) * f - 0.9 * (1 - smooth((1 - edge(x, y)) / 0.05))


def dseg(px, py, pts):
    best = 1e9
    for (ax, ay), (bx, by) in zip(pts, pts[1:]):
        dx, dy = bx - ax, by - ay
        t = max(0, min(1, ((px - ax) * dx + (py - ay) * dy) / (dx * dx + dy * dy)))
        best = min(best, math.hypot(px - ax - dx * t, py - ay - dy * t))
    return best


def in_pool(x, y, pad=0.0):
    return ((x - POOL[0]) / (POOL[2] + pad)) ** 2 + ((y - POOL[1]) / (POOL[3] + pad)) ** 2 < 1


LAND = None


def bvh(groups=None, skip=()):
    vs, fs = [], []
    for g, mats in BM.items():
        if (groups and g not in groups) or g in skip:
            continue
        for b in mats.values():
            b.verts.index_update()
            o = len(vs)
            vs += [v.co.copy() for v in b.verts]
            fs += [[o + v.index for v in f.verts] for f in b.faces]
    return BVHTree.FromPolygons(vs, fs)


def top(tree, x, y, z0=90.0):
    h = tree.ray_cast(Vector((x, y, z0)), Vector((0, 0, -1)))
    return h[0].z if h[0] else None


def gz(x, y):
    z = top(LAND, x, y)
    return z if z is not None else 0.0


def ground():
    global G, LAND
    G = 'murawa'
    rr = random.Random(3)
    pts = []
    n = 64
    for i in range(n):
        x, y = outline(2 * math.pi * i / n)
        pts.append((x, y))
    st = 5.0
    for i in range(-14, 15):
        for j in range(-14, 15):
            x = i * st + (j % 2) * st / 2 + rr.uniform(-1.1, 1.1)
            y = j * st * 0.9 + rr.uniform(-1.0, 1.0)
            if edge(x, y) < 0.955 and not in_pool(x, y, 1.2):
                pts.append((x, y))
    # the pool's bowl
    for k, pad in ((14, 0.9), (12, -0.6)):
        for i in range(k):
            a = 2 * math.pi * i / k
            pts.append((POOL[0] + (POOL[2] + pad) * math.cos(a), POOL[1] + (POOL[3] + pad) * math.sin(a)))
    pts.append((POOL[0], POOL[1]))
    v2, _, tr, *_ = delaunay_2d_cdt([Vector(p) for p in pts], [], [], 0, 1e-4)
    zs = [land(p.x, p.y) if not in_pool(p.x, p.y, 0.2) else -0.6 for p in v2]
    for t in tr:
        P = [Vector((v2[i].x, v2[i].y, zs[i])) for i in t]
        c = (P[0] + P[1] + P[2]) / 3
        if (P[1] - P[0]).cross(P[2] - P[0]).z < 0:
            P.reverse()
        k = math.sin(c.x * 0.09 + 0.7) + math.sin(c.y * 0.12 - 0.4) + rr.uniform(-0.55, 0.55)
        m = 'trawa3' if k > 0.6 else 'trawa' if k > -0.7 else 'trawa2'
        if in_pool(c.x, c.y, 0.2):
            m = 'ziemia2'
        b = BM.setdefault(G, {}).setdefault(m, bmesh.new())
        b.faces.new([b.verts.new(p) for p in P])
    LAND = bvh(['murawa'])


def patch(m, cx, cy, rx, ry, seed, dz=0.1, n=16, inner=True):
    """A flat irregular patch laid over the grass (a fan of three rings, so it follows the ground)."""
    rr = random.Random(seed)
    ks = [rr.uniform(0.86, 1.08) for _ in range(n)]
    rings = []
    for q in ((1.0, 0.55) if inner else (1.0,)):
        rings.append([(cx + rx * q * ks[i] * math.cos(2 * math.pi * i / n),
                       cy + ry * q * ks[i] * math.sin(2 * math.pi * i / n)) for i in range(n)])
    rings = [[(x, y, gz(x, y) + dz) for x, y in r] for r in rings]
    if inner:
        strip(m, rings[0], rings[1])
    c = (cx, cy, gz(cx, cy) + dz)
    r = rings[-1]
    for i in range(n):
        poly(m, [c, r[i], r[(i + 1) % n]])


def trodden():
    """The plaza's flattened grass and bare earth, the paths, paw prints."""
    global G
    G = 'sciezki'
    patch('wygon', PX, PY, PR, PR - 1, 5, 0.1, 22)
    patch('ziemia', PX - 1, PY - 0.5, PR * 0.66, PR * 0.58, 6, 0.17, 18)
    patch('ziemia2', PX + 3.5, PY + 2.5, 5.0, 3.6, 7, 0.23, 11, False)
    patch('ziemia2', PX - 6, PY - 4, 3.6, 2.6, 8, 0.23, 10, False)
    for pi, (pts, hw) in enumerate(PATHS):
        rr = random.Random(40 + pi)
        P = [Vector(p) for p in pts]
        line = []
        # Catmull-Rom through the points, a sample every ~2.4 studs
        E = [P[0] * 2 - P[1]] + P + [P[-1] * 2 - P[-2]]
        for i in range(1, len(E) - 2):
            m = max(2, int((E[i + 1] - E[i]).length / 2.4))
            for k in range(m):
                t = k / m
                a, b, c, d = E[i - 1], E[i], E[i + 1], E[i + 2]
                line.append(0.5 * ((2 * b) + (c - a) * t + (2 * a - 5 * b + 4 * c - d) * t * t + (3 * b - a - 3 * c + d) * t ** 3))
        line.append(P[-1])
        rows = []
        for i, p in enumerate(line):
            t = (line[min(i + 1, len(line) - 1)] - line[max(i - 1, 0)]).normalized()
            nrm = Vector((-t.y, t.x))
            end = min(1.0, 0.45 + 0.3 * min(i, len(line) - 1 - i))
            l_, r_ = hw * end * rr.uniform(0.8, 1.2), hw * end * rr.uniform(0.8, 1.2)
            rows.append([(q.x, q.y, gz(q.x, q.y) + 0.14) for q in (p + nrm * l_, p, p - nrm * r_)])
        for a, b in zip(rows, rows[1:]):
            for k in (0, 1):
                poly('ziemia', [a[k], a[k + 1], b[k + 1], b[k]])
        # paw prints along the path (a pad and four toes, dents in the earth)
        if pi in (0, 3, 4):
            for i in range(2, len(line) - 2, 2):
                t = (line[i + 1] - line[i - 1]).normalized()
                side = 0.75 if i % 4 else -0.75
                paw(line[i] + Vector((-t.y, t.x)) * side, math.atan2(-t.x, t.y) + rr.uniform(-0.2, 0.2))
    for k, (x, y, r) in enumerate(((-3, -26, 0.4), (-1, -22.5, 0.2), (-3.4, -19.5, 0.3), (-1.6, -16, 0.1), (5, -27, -0.7), (7.8, -24, -0.8))):
        paw(Vector((x, y)), r)


def paw(p, a):
    ca, sa = math.cos(a), math.sin(a)
    z = gz(p.x, p.y) + 0.29

    def w(x, y):
        return (p.x + x * ca - y * sa, p.y + x * sa + y * ca, z)
    poly('slad', [w(-0.42, -0.3), (w(0.42, -0.3)), w(0.3, 0.2), w(0, 0.35), w(-0.3, 0.2)])
    for x, y in ((-0.52, 0.45), (-0.2, 0.75), (0.2, 0.75), (0.52, 0.45)):
        poly('slad', [w(x - 0.14, y - 0.18), w(x + 0.14, y - 0.18), w(x, y + 0.26)])


# ---------------------------------------------------------------- the tor
DIP = (0.20, 0.10)       # the strata's common dip: every bed rises towards +x and the back


def shard(cx, cy, rx, ry, h, lean=(0, 0), taper=0.4, seed=0, layer=7.0, cut=0.7, cut_a=None, z0=-1.5, rz=None, cap=None, tone=None):
    """One leaning rock fin of 2-5 tilted beds: an angular, flattened cross-section, the top broken off aslant."""
    rr = random.Random(seed)
    n = rr.choice((5, 6, 6))
    rz = rr.uniform(-0.5, 0.5) if rz is None else rz
    cz, sz = math.cos(rz), math.sin(rz)
    base = []
    for i in range(n):
        a = 2 * math.pi * (i + rr.uniform(-0.27, 0.27)) / n + 0.4
        k = rr.uniform(0.86, 1.14)
        x, y = rx * k * math.cos(a), ry * k * math.sin(a)
        base.append((x * cz - y * sz, x * sz + y * cz))
    cut_a = rr.uniform(0, 6.28) if cut_a is None else cut_a

    def ring(zz, s=1.0, flat=False, jit=0.04, o=(0, 0)):
        u = max(0.0, zz) / h
        q = (1 - taper * u ** 1.2) * s
        out = []
        for x, y in base:
            j = rr.uniform(1 - jit, 1 + jit)
            X, Y = x * q * j, y * q * j
            tilt = 0 if flat else DIP[0] * X + DIP[1] * Y
            out.append(Vector((cx + lean[0] * u + X + o[0], cy + lean[1] * u + Y + o[1], zz + tilt)))
        return out
    z, k = z0, 0
    tones = ['skala', 'skala2', 'skala3', 'skala']
    while True:
        z1 = z + layer * rr.uniform(0.65, 1.4) * (1.3 if k == 0 else 1)
        last = h - z1 < layer * 0.55
        o = (rr.uniform(-0.45, 0.45), rr.uniform(-0.45, 0.45)) if k else (0, 0)
        s0 = rr.uniform(0.95, 1.05)
        lo = ring(z - 0.5, s0, k == 0, o=o)
        m = tone if tone and rr.random() < 0.6 else rr.choice(tones)
        if last:
            hi = ring(h, s0 * 0.97, o=o)
            c = sum(hi, Vector()) / n
            if cap:
                hull(m, lo + hi)
                hull(cap, [c + (p - c) * rr.uniform(0.84, 1.03) - Vector((0, 0, 0.5)) for p in hi] + [c + (p - c) * 0.7 + Vector((0, 0, 0.5)) for p in hi])
            else:
                R_ = max(rx, ry) * (1 - taper)
                for p in hi:
                    t = ((p.x - c.x) * math.cos(cut_a) + (p.y - c.y) * math.sin(cut_a)) / max(0.1, R_)
                    p.z += (t - 1) * cut * R_ + rr.uniform(-0.3, 0.3)
                hull(m, lo + [p for p in hi if p.z > z + 0.3])
            return
        hi = ring(z1, s0 * rr.uniform(0.94, 1.0), o=o)
        hull(m, lo + hi)
        # the weathered joint between two beds: a thin dark course set a little back
        c = sum(hi, Vector()) / n
        hull('skala_c', [c + (p - c) * 0.95 + Vector((0, 0, d)) for p in hi for d in (-0.5, 0.7)])
        z, k = z1 + 0.25, k + 1


def crag(cx, cy, rx, ry, h, lean=(0, 0), taper=0.4, seed=0, layer=7.0, cap=None, sats=5, cut=0.8, front=True):
    """A fang of the tor: a main fin and lower fins broken off round its foot, mostly on the side one sees."""
    rr = random.Random(seed * 13 + 1)
    shard(cx, cy, rx, ry, h, lean, taper, seed, layer, cut, cut_a=rr.uniform(0.6, 2.4), cap=cap)
    for k in range(sats):
        if front:
            a = -math.pi / 2 + (k - (sats - 1) / 2) * (4.2 / max(1, sats - 1)) + rr.uniform(-0.25, 0.25)
        else:
            a = math.pi / 2 + (k - (sats - 1) / 2) * 1.1
        q = rr.uniform(0.72, 0.95)
        s = rr.uniform(0.36, 0.56)
        hh = h * (0.40 + 0.47 * ((k * 2 + seed) % sats) / max(1, sats - 1)) * rr.uniform(0.92, 1.06)
        ca, sa = math.cos(a), math.sin(a)
        shard(cx + rx * q * ca, cy + ry * q * sa, rx * s, ry * s * 0.9, hh, (lean[0] * 0.55 - ca * rx * 0.24, lean[1] * 0.55 - sa * ry * 0.24),
              0.42, seed * 31 + k, layer * 1.1, 1.0, cut_a=a + math.pi + rr.uniform(-0.7, 0.7), rz=a + math.pi / 2 if k % 2 else None)


def tor():
    global G
    G = 'turnia'
    crag(6, 41, 12.5, 10, 48, (-3, -3), 0.52, 101, 9, 'trawa', 8, 1.3)
    for k, (x, y, rx, ry, h, ca) in enumerate(((-2.5, 34.5, 4.2, 3.6, 41.5, 0.3), (12.5, 35.5, 4.4, 3.4, 38.5, 2.4), (6.0, 32.5, 4.0, 3.0, 33.5, 1.5), (14.0, 41.5, 4.2, 4.2, 43.5, 3.3), (-4.5, 42.5, 4.0, 4.4, 45.0, 0.0))):
        shard(x, y, rx, ry, h, ((3 - x) * 0.12, 0.6), 0.45, 1400 + k, 9.5, 1.9, cut_a=ca)
    for k, (x, y, rx, ry, h, ca) in enumerate(((-2.2, 36.2, 2.6, 3.0, 50.5, 0.5), (7.4, 35.6, 2.7, 2.4, 47.5, 2.6), (6.6, 41.5, 3.0, 2.6, 52.0, 3.9), (1.6, 33.4, 3.2, 2.0, 44.0, 1.4), (-1.0, 41.6, 2.2, 2.4, 48.5, -0.6))):
        shard(x, y, rx, ry, h, (0, 0), 0.4, 1450 + k, 7.5, 1.5, cut_a=ca, z0=29)
    crag(-13, 40, 9.5, 8.5, 43, (-7, -4), 0.55, 102, 9, None, 6, 1.7)
    crag(23, 42, 9, 8.5, 37, (6, -3), 0.55, 103, 8.5, None, 5, 1.7)
    crag(-5, 29, 10.5, 7.5, 21, (-1, -1.5), 0.2, 104, 6.5, None, 0, 0.25)
    crag(9, 51, 10, 6.5, 28, (2, 1), 0.45, 107, 7, None, 3, front=False)
    crag(-13, 51, 8, 6, 23, (-2, 1), 0.45, 109, 6.5, None, 3, front=False)
    G = 'skrzydla'
    crag(-28, 35, 8.5, 8, 32, (-7, -3), 0.55, 111, 8, None, 5, 1.7)
    crag(-41, 27, 7.5, 7, 22, (-6, -2), 0.5, 112, 7, None, 4, 1.6)
    crag(-53, 18, 5.5, 5.5, 13, (-4, -1), 0.45, 113, 5, None, 3)
    crag(-23, 24, 8.5, 6.5, 15.5, (-1.5, -1), 0.3, 114, 5.5, 'trawa', 0)
    crag(38, 38, 8, 7.5, 28, (6, -1), 0.55, 115, 7.5, None, 4, 1.7)
    crag(51, 27, 6, 6, 18, (5, 0), 0.5, 116, 6, None, 3, 1.5)
    crag(-33, 46, 7.5, 6, 16, (-3, 2), 0.45, 117, 5.5, None, 2, front=False)
    crag(28, 51, 8, 5.5, 17, (2, 2), 0.45, 118, 5.5, None, 2, front=False)
    crag(44, 45, 6, 5, 11, (3, 1), 0.4, 119, 5, 'mech', 2, front=False)
    # fallen slabs and boulders at the foot
    G = 'glazy'
    rr = random.Random(130)
    for k, (x, y, s) in enumerate(((-31, 13.5, 2.0), (5, 13, 1.8), (9.5, 11.5, 1.1), (-4.0, 14.5, 1.5), (31.5, 9, 2.4), (35, 5, 1.2), (-52, 6, 2.4),
                                   (-48, 1, 1.2), (57, 12, 2.6), (59, 5, 1.4), (-59, 25, 2.6), (53, 36, 2.6), (-46, 38, 3.0), (-20, 57, 2.2),
                                   (17, 57.5, 1.8), (38, 52, 1.8), (-34, -33, 2.0), (-31, -36, 1.1), (35, -36, 2.4), (38, -33, 1.2),
                                   (47, -31, 2.0), (-56, -28, 2.2), (-22, -52, 1.6), (24, -53, 1.9), (27.5, -9, 1.9), (24.5, -11.5, 0.9))):
        m = ('skala', 'skala2', 'skala3')[k % 3]
        z = gz(x, y)
        rock(m, (x, y, z + s * 0.35), (s * 1.25, s, s * rr.uniform(0.8, 1.15)), 500 + k, 12, 0.5)
        if s > 1.8:
            blob('mech', (x, y, z + s * 1.0), (s * 0.62, s * 0.5, 0.3), 560 + k, 9)
    # the natural gate: two leaning stones with smaller ones at their feet
    for k, (x, y) in enumerate(GATE):
        sg = -1 if x < 0 else 1
        shard(x, y, 3.6, 3.0, 13 if k == 0 else 10, (sg * 3.0, 0.8), 0.42, 580 + k, 6, 1.1, cut_a=math.pi if sg > 0 else 0, z0=gz(x, y) - 1.5)
        shard(x + sg * 3.4, y + 1.2, 2.6, 2.4, 7.5 if k == 0 else 6, (sg * 1.6, 0.4), 0.35, 584 + k, 5, 1.0, cut_a=math.pi if sg > 0 else 0, z0=gz(x, y) - 1.5)
        rock('skala2', (x + sg * 6.4, y + 2.6, gz(x, y) + 0.8), (2.0, 1.7, 1.8), 590 + k, 12, 0.5)
        rock('skala3', (x + sg * 1.5, y - 4.2, gz(x, y) + 0.4), (1.4, 1.1, 1.1), 592 + k, 11, 0.5)


def howling_rock():
    """The ledge: a long slab rising out of the tor's face to a blunt tip over the bowl, two broken beds under it."""
    global G
    G = 'skala_wycia'
    d = (LT - LR)
    f = Vector((d.x, d.y, 0)).normalized()
    s = Vector((-f.y, f.x, 0))
    L = Vector((d.x, d.y, 0)).length
    rr = random.Random(150)

    def P(u, v, dz):
        """u along (0 root .. 1 tip), v across in studs, dz from the top plane."""
        p = LR + d * u + s * v
        return (p.x, p.y, p.z + dz)
    # the walking bed: a broad plate in three broken lengths, its end snapped off aslant in two teeth
    W = [(-0.12, 7.6, 7.2, 3.4), (0.30, 7.0, 6.4, 3.0), (0.68, 5.9, 6.3, 2.4), (0.93, 5.2, 4.6, 1.7)]
    for i in range(3):
        pts = []
        for (u, wl, wr, t) in (W[i], W[i + 1]):
            for sg, w in ((-1, wr), (1, wl)):
                pts += [P(u, sg * w, 0), P(u, sg * (w + 0.5), -0.8), P(u + 0.01, sg * (w - 0.6), -t)]
        hull(('skala3', 'skala', 'skala3')[i], pts)
    hull('skala', [P(0.9, 5.2, -0.05), P(0.9, 0.4, -0.05), P(1.06, 3.6, -0.1), P(1.03, 1.2, -0.15), P(0.9, 4.8, -1.8), P(0.9, 0.6, -1.8), P(1.02, 2.9, -1.1)])
    hull('skala2', [P(0.9, 0.2, -0.25), P(0.9, -4.6, -0.25), P(0.985, -1.0, -0.4), P(0.97, -3.8, -0.4), P(0.9, 0.0, -1.9), P(0.9, -4.0, -1.7)])
    # thinner beds under it, each stepping back towards the tor
    for (u1, w, z0_, z1_, m, sk) in ((0.74, 5.0, -2.3, -4.9, 'skala2', 0.5), (0.54, 5.6, -4.4, -7.6, 'skala', -0.6), (0.36, 5.4, -7.0, -11.5, 'skala2', 0.6), (0.2, 6.2, -10.8, -17.0, 'skala3', 0)):
        k = d.z * u1
        hull(m, [P(-0.1, sg * w, z) for sg in (-1, 1) for z in (z0_, z1_)] + [P(u1, sk + w * 0.75, z0_), P(u1 * 0.94, sk - w * 0.8, z0_), P(u1 * 0.86, sk + w * 0.65, z1_ - k * 0.3), P(u1 * 0.8, sk - w * 0.65, z1_ - k * 0.3), P(u1 * 1.05, sk - w * 0.1, (z0_ * 0.6 + z1_ * 0.4))])
    hull('skala_c', [P(u, sg * 4.4, z) for u, z in ((0, -2.0), (0, -16), (0.62, -2.6), (0.24, -11)) for sg in (-1, 1)])
    # moss along the ledge's edges, never on the walking line
    for (u, v, a, b) in ((0.12, 6.4, 2.6, 0.9), (0.42, -5.6, 2.4, 0.9), (0.62, 5.2, 1.9, 0.8)):
        p = P(u, v, 0.0)
        blob('mech', p, (b, a, 0.3), int(100 * u), 9, (math.atan2(d.z, L) * 0.9, 0, -0.35))


def ramp():
    """The natural way up: broad rock beds stepping along the tor's east side, a trodden turf strip on top."""
    global G
    G = 'rampa'
    rr = random.Random(170)
    pts = [Vector((x, y, gz(x, y) + 0.1 if z is None else z)) for x, y, z in RAMP]
    pts.append(Vector((LR.x, LR.y, LR.z)))
    dirs = []
    for i in range(len(pts)):
        t = pts[min(i + 1, len(pts) - 1)] - pts[max(i - 1, 0)]
        t.z = 0
        t.normalize()
        dirs.append(Vector((-t.y, t.x, 0)))           # to the walker's left: the outer (south) side is +
    for i in range(len(pts) - 1):
        a, b = pts[i], pts[i + 1]
        na, nb = dirs[i], dirs[i + 1]
        wa, wb = RW + 0.4, RW + 0.4
        for bed in range(3):
            cuts = [0.0, rr.uniform(0.32, 0.68), 1.0]
            for u0, u1 in zip(cuts, cuts[1:]):
                q = []
                push = rr.uniform(-0.1, 1.1) if bed else rr.uniform(0.0, 0.5)
                for u in (u0, u1):
                    p = a.lerp(b, u)
                    nn = na.lerp(nb, u).normalized()
                    zt = p.z * (1 - bed / 3) + (0 if bed == 0 else rr.uniform(-0.3, 0.5))
                    zb = -1.5 if bed == 2 else p.z * (1 - (bed + 1) / 3) - 0.5
                    for sg in (-1, 1):
                        w = (wa * (1 + 0.15 * bed) + push * (sg > 0) * (1 + 0.4 * bed) + rr.uniform(-0.15, 0.25) * bed)
                        for ww, z in ((w, zt), (w + rr.uniform(0.4, 1.0), max(zb + 0.4, zt - rr.uniform(0.9, 2.0))), (w + rr.uniform(0.2, 0.9), zb)):
                            e = p + nn * sg * ww
                            q.append((e.x, e.y, z))
                hull(rr.choice(('skala', 'skala2', 'skala', 'skala3')) if bed else ('skala2' if i % 2 else 'skala'), q)
        # the turf and the worn strip
        N = 4
        for (m, w, dz) in (('trawa', RW * 0.86, 0.1), ('ziemia', RW * 0.42, 0.2)):
            rows = []
            for k in range(N + 1):
                u = k / N
                c = a.lerp(b, u)
                nn = na.lerp(nb, u).normalized()
                l_, r_ = w * rr.uniform(0.84, 1.08) if 0 < k < N else w, w * rr.uniform(0.84, 1.08) if 0 < k < N else w
                if i == len(pts) - 2 and k == N:
                    l_ = r_ = w * 0.4
                rows.append([c + nn * l_ + Vector((0, 0, dz)), c - nn * r_ + Vector((0, 0, dz))])
            for p, q in zip(rows, rows[1:]):
                poly(m, [p[1], q[1], q[0], p[0]])
    # fins of rock standing against its outer side, all below the tread
    for (i, u, r, q) in ((1, 0.15, 3.0, 0.72), (1, 0.62, 3.4, 0.9), (2, 0.05, 3.2, 0.7), (2, 0.42, 2.6, 0.92), (3, 0.42, 3.2, 0.84), (0, 0.8, 2.6, 0.7), (3, 0.85, 3.2, 0.68), (4, 0.4, 3.0, 0.8)):
        c = pts[i].lerp(pts[i + 1], u)
        nn = dirs[i].lerp(dirs[i + 1], u).normalized()
        e = c + nn * (RW + 2.6)
        shard(e.x, e.y, r, r * 0.8, c.z * q, (-nn.x * 2.2, -nn.y * 2.2), 0.4, 172 + i * 7 + int(u * 10), 5.5, 1.1, cut_a=math.atan2(-nn.y, -nn.x))
    # a few edge stones on the outer side
    for (i, u, s) in ((0, 0.55, 0.9), (1, 0.35, 1.2), (1, 0.85, 0.8), (2, 0.5, 1.1), (3, 0.25, 0.8)):
        c = pts[i].lerp(pts[i + 1], u) + dirs[i].lerp(dirs[i + 1], u) * (RW + 0.1)
        rock('skala2', (c.x, c.y, c.z + s * 0.3), (s * 1.2, s, s), 180 + i * 10 + int(u * 10), 11, 0.5)


# ---------------------------------------------------------------- dens
def bed(x, y, r, seed, z=None):
    """A wolf's bed: grass pressed flat into a ring, straw-coloured, a little hollow in the middle."""
    rr = random.Random(seed)
    z = gz(x, y) if z is None else z
    n = 13
    for ring_, (q0, q1, h0, h1, m) in enumerate(((1.12, 0.78, 0.05, 0.5, 'sloma2'), (0.78, 0.45, 0.5, 0.22, 'sloma'))):
        A = [(x + r * q0 * rr.uniform(0.94, 1.08) * math.cos(-2 * math.pi * i / n), y + r * q0 * rr.uniform(0.94, 1.08) * math.sin(-2 * math.pi * i / n), z + h0) for i in range(n)]
        B = [(x + r * q1 * math.cos(-2 * math.pi * i / n), y + r * q1 * math.sin(-2 * math.pi * i / n), z + h1) for i in range(n)]
        if ring_ == 0:
            keep = B
        else:
            A = keep
        strip(m, list(reversed(A)), list(reversed(B)))
    poly('sloma2', list(reversed([(x + r * 0.45 * math.cos(-2 * math.pi * i / n), y + r * 0.45 * math.sin(-2 * math.pi * i / n), z + 0.22) for i in range(n)])))
    for k in range(int(9 * r / 2.5)):
        a = rr.uniform(0, 6.28)
        q = r * rr.uniform(0.75, 1.0)
        p = Vector((x + q * math.cos(a), y + q * math.sin(a), z + 0.35))
        limb(rr.choice(['sloma', 'sloma2', 'wygon']), p, p + Vector((-math.sin(a), math.cos(a), 0)) * rr.uniform(0.9, 1.6) + Vector((math.cos(a) * 0.4, math.sin(a) * 0.4, rr.uniform(0.05, 0.35))), 0.16, 0.0, 3)


def fur(x, y, z, seed, s=1.0):
    """A tuft of shed fur: a few soft flat wisps."""
    rr = random.Random(seed)
    a0 = rr.uniform(0, 6.28)
    for k in range(3):
        a = a0 + k * 2.1 + rr.uniform(-0.4, 0.4)
        p = Vector((x, y, z + 0.08))
        limb(('siersc', 'siersc2')[(seed + k) % 2 if k else 0], p, p + Vector((math.cos(a) * 0.9 * s, math.sin(a) * 0.9 * s, 0.28 * s)), 0.3 * s, 0.04, 4)


def long_bone(c, L, a, seed, tilt=0.0):
    p, q = Vector(c), Vector(c) + Vector((math.cos(a) * L, math.sin(a) * L, tilt))
    m = 'kosc' if seed % 3 else 'kosc2'
    r = 0.13 + 0.03 * L
    limb(m, p, q, r, r * 0.85, 4)
    for e, s in ((p, 1), (q, -1)):
        blob(m, e, (r * 1.75, r * 1.75, r * 1.4), seed, 6)


def deer_skull(c, s, rz, seed, antlers=True):
    """An old stag's skull, bleached clean."""
    rr = random.Random(seed)
    with place(c, rz=rz):
        hull('kosc', [(x * s, y * s, z * s) for x, y, z in ((-0.5, 0.5, 0), (0.5, 0.5, 0), (-0.55, -0.3, 0), (0.55, -0.3, 0), (-0.4, 0.45, 0.85),
                                                          (0.4, 0.45, 0.85), (-0.45, -0.3, 0.75), (0.45, -0.3, 0.75))])
        hull('kosc2', [(x * s, y * s, z * s) for x, y, z in ((-0.42, -0.3, 0), (0.42, -0.3, 0), (-0.36, -0.3, 0.62), (0.36, -0.3, 0.62), (-0.2, -1.6, 0.02),
                                                           (0.2, -1.6, 0.02), (-0.16, -1.5, 0.32), (0.16, -1.5, 0.32))])
        for sx in (-1, 1):
            box('oczodol', (sx * 0.47 * s, -0.12 * s, 0.48 * s), (0.18 * s, 0.32 * s, 0.28 * s), (0, 0, sx * 0.2))
            if antlers:
                p = [Vector((sx * x * s, y * s, z * s)) for x, y, z in ((0.28, 0.4, 0.8), (0.9, 0.9, 1.6), (1.5, 0.8, 2.6), (1.45, 0.3, 3.5))]
                for a, b, r in ((0, 1, 0.12), (1, 2, 0.1), (2, 3, 0.075)):
                    limb('kosc2', p[a], p[b], r * s, r * 0.75 * s, 4)
                limb('kosc2', p[1], p[1] + Vector((sx * 0.15, -0.8, 0.75)) * s, 0.08 * s, 0.0, 4)
                limb('kosc2', p[2], p[2] + Vector((sx * 0.65, 0.35, 0.7)) * s, 0.08 * s, 0.0, 4)


def ribs(c, s, rz, n=5):
    """An old rib cage lying on its side in the grass."""
    with place(c, rz=rz):
        for k in range(n + 2):
            blob('kosc2', (0, (k - n / 2) * 0.75 * s, 0.35 * s), (0.28 * s, 0.33 * s, 0.26 * s), k, 6)
        for k in range(n):
            y = (k - n / 2 + 0.7) * 0.78 * s
            h = (1.7 - 0.13 * (k - 1.5) ** 2) * s
            pts = [Vector((0.1 * s, y, 0.4 * s)), Vector((0.75 * s, y - 0.1 * s, h)), Vector((1.75 * s, y - 0.25 * s, h * 0.95)), Vector((2.35 * s, y - 0.35 * s, h * 0.35))]
            for a, b, r in ((0, 1, 0.12), (1, 2, 0.11), (2, 3, 0.09)):
                limb('kosc', pts[a], pts[b], r * s, r * s * 0.8, 4)


def den(x, y, rz, w, h, seed):
    """A hollow under leaning slabs: two unequal jamb slabs leaning together, a tilted brow slab, the dark behind."""
    global G
    rr = random.Random(seed)
    z = gz(x, y)
    side = 1 if seed % 2 else -1
    hw = w / 2
    G = 'nory'
    with place((x, y, z), rz=rz):
        # jambs lean over the opening
        for sg in (-1, 1):
            t = 1.25 if sg == side else 0.9
            in0, in1 = sg * hw, sg * hw * 0.62
            ou0, ou1 = sg * (hw + 3.6 * t), sg * (hw * 0.62 + 2.6 * t)
            hh = h * (1.12 if sg == side else 0.92)
            hull('skala' if sg == side else 'skala2',
                 [(in0, -0.6, -1), (ou0, 0.4, -1), (in0, 9, -1), (ou0, 9, -1), (in1, -0.2, hh), (ou1, 0.8, hh * 0.93),
                  (in1, 9, hh), (ou1, 9, hh), (ou0 * 1.03, 1.6, hh * 0.45), ((in0 + ou0) / 2, -1.5, hh * 0.3)])
        # the brow: a thick slab tipped to one side, its lip over the mouth
        a, b = h * 1.02, h * 0.84
        zl, zr = (a, b) if side < 0 else (b, a)
        W = hw + 3.2
        th = 2.9
        hull('skala3', [(-W, -1.6, zl), (W, -1.2, zr), (-W * 0.75, -3.2, zl + 0.9), (W * 0.7, -3.4, zr + 0.8), (0.3 * side, -3.9, (zl + zr) / 2 + 0.9),
                        (-W, 9, zl + 1.4), (W, 9, zr + 1.4), (-W * 0.9, -1.8, zl + th), (W * 0.9, -2.2, zr + th * 0.8), (-W * 0.8, 9, zl + th + 2), (W * 0.8, 9, zr + th + 1.6)])
        cap = []
        for k in range(9):
            an = 2 * math.pi * k / 9
            q = rr.uniform(0.72, 1.1)
            cx_, cy_ = W * (0.12 * side + 0.8 * q * math.cos(an)), 3.6 + 4.9 * q * math.sin(an)
            zz = zl + th + (zr + th * 0.8 - zl - th) * (cx_ / (1.8 * W) + 0.5) + (cy_ + 2) / 11 * 1.8
            cap += [(cx_, cy_, zz - 0.6), (cx_ * 0.8, 3.6 + (cy_ - 3.6) * 0.8, zz + 0.4)]
        hull('mech' if seed == 13 else 'trawa2', cap)
        # the dark behind and the trodden floor running into it
        hull('mrok', [(sx * hw * q, yy, zz) for sx in (-1, 1) for yy in (4.6, 9) for q, zz in ((1.1, -0.5), (0.72, h * 1.05))])
        poly('ziemia2', [(-hw * 0.95, -2.2, 0.2), (hw * 0.9, -2.6, 0.2), (hw * 0.95, 4.7, 0.22), (-hw * 0.95, 4.7, 0.22)])
        # claw marks on the jamb's front
        for k in range(4):
            u = side * (hw + 1.1 + k * 0.42)
            beam('skala_c', (u - side * 0.25, -1.62 + 0.36 * k * 0.4, h * 0.52), (u + side * 0.1, -1.72 + 0.36 * k * 0.4, h * 0.24), 0.2, 0.13)
        # amber eyes in the dark
        for ex, ez in (((-0.22 * w, h * 0.33), (0.12 * w, h * 0.42)) if seed == 11 else ((0.05 * w, h * 0.38),)):
            for sg in (-1, 1):
                hull('oko', [(ex + sg * 0.34 + dx, 4.5 + dy, ez + dz) for dx, dy, dz in ((-0.17, 0, sg * 0.05), (0.17, 0, sg * 0.05), (0, 0, 0.12), (0, 0, -0.1), (0, 0.2, 0))])
    G = 'legowiska'
    M = mtx((x, y, z), (0, 0, rz))
    p = M @ Vector((-side * 0.8, 1.4, 0))
    bed(p.x, p.y, hw * 0.66, seed * 7, z + 0.2)
    G = 'kosci'
    for k in range(6):
        q = M @ Vector((rr.uniform(-hw * 1.2, hw * 1.2), rr.uniform(-7.0, -2.8), 0))
        long_bone((q.x, q.y, gz(q.x, q.y) + 0.22), rr.uniform(1.0, 2.1), rr.uniform(0, 6.28), seed * 10 + k)
    G = 'legowiska'
    for k in range(5):
        q = M @ Vector((rr.uniform(-hw * 1.3, hw * 1.3), rr.uniform(-6.5, 0.5), 0))
        fur(q.x, q.y, gz(q.x, q.y) + 0.15, seed * 20 + k, rr.uniform(0.8, 1.3))


def dens():
    global G
    for d in DENS:
        den(*d)
    # day beds in the lee of the banks
    G = 'legowiska'
    for k, (x, y, r) in enumerate(((-26, -15, 2.7), (24, -27, 2.6), (22.5, -5.5, 2.2), (-22, -34, 2.4))):
        bed(x, y, r, 300 + k)
        fur(x + r * 0.9, y - r * 0.8, gz(x + r * 0.9, y - r * 0.8) + 0.05, 320 + k)
        fur(x + 0.2, y + 0.2, gz(x, y) + 0.2, 330 + k, 0.8)
    G = 'kosci'
    ribs((-5.0, 4.5, gz(-5, 4.5)), 1.35, 0.9)
    deer_skull((-7.2, 1.0, gz(-7.2, 1.0)), 1.35, 0.5, 1)
    deer_skull((28.5, 1.5, gz(28.5, 1.5)), 1.0, -0.7, 2, False)
    deer_skull((-33.5, 0.5, gz(-33.5, 0.5)), 1.0, 0.9, 3)
    ribs((26, -34.5, gz(26, -34.5)), 1.0, -0.5, 4)
    deer_skull((29.5, -31.5, gz(29.5, -31.5)), 1.1, -0.9, 4)
    rr = random.Random(340)
    for k, (x, y) in enumerate(((-2, 1.5), (-3, 7.5), (2, 5), (23, -32), (28, -35), (-31, -2), (-37, 0), (31, 0), (12, -4.5), (-19, -1))):
        long_bone((x, y, gz(x, y) + 0.22), rr.uniform(1.2, 2.4), rr.uniform(0, 6.28), 350 + k)


# ---------------------------------------------------------------- spring and pool
def spring():
    global G
    G = 'zrodlo'
    x, y, rx, ry = POOL
    rr = random.Random(200)
    n = 14
    pl = [(x + rx * 0.97 * math.cos(2 * math.pi * i / n) * rr.uniform(0.95, 1.05), y + ry * 0.97 * math.sin(2 * math.pi * i / n) * rr.uniform(0.95, 1.05), 0.18) for i in range(n)]
    poly('woda', pl)
    patch_ = [(x + rx * 0.5 * math.cos(2 * math.pi * i / 8) - 0.5, y + 1.7 + ry * 0.34 * math.sin(2 * math.pi * i / 8), 0.24) for i in range(8)]
    poly('woda3', patch_)
    # stones round the pool, open towards the plaza where the wolves drink
    for i in range(17):
        a = 2 * math.pi * i / 17
        if -1.35 < (a if a < math.pi else a - 2 * math.pi) < -0.35:
            continue
        s = rr.uniform(0.6, 1.15)
        px, py = x + (rx + 0.6) * math.cos(a), y + (ry + 0.6) * math.sin(a)
        rock(('skala', 'skala2', 'skala3', 'mech')[rr.randrange(4)], (px, py, gz(px, py) + 0.2), (s * 1.15, s, s * 0.8), 210 + i, 10, 0.5)
    # the fall: found on the rock's face by rays, three broken drops into the pool
    T = bvh(['skrzydla', 'glazy'])
    xs = -24.6
    pts = []
    for z in (13.6, 11.5, 9.4, 7.3, 5.2, 3.1, 1.2):
        h = T.ray_cast(Vector((xs, -4, z)), Vector((0, 1, 0)))
        pts.append(Vector((xs, (h[0].y if h[0] else 16) - 0.28, z)))
    for i in range(1, len(pts)):
        pts[i].y = min(pts[i].y, pts[i - 1].y)
    pts.insert(0, Vector((xs, pts[0].y + 2.2, 14.1)))
    y_end = y + ry * 0.75
    pts[-1] = Vector((xs, min(pts[-2].y - 0.2, pts[-1].y), 1.0))
    pts.append(Vector((xs - 0.4, y_end, 0.3)))
    ws = [0.55, 0.7, 1.0, 0.8, 1.15, 0.95, 1.3, 1.5, 1.7]
    for i, (a, b) in enumerate(zip(pts, pts[1:])):
        w0, w1 = ws[i], ws[i + 1]
        o = Vector((0, -0.14, 0.05))
        poly('woda3', [a + Vector((-w0, 0, 0)), b + Vector((-w1, 0, 0)), b + Vector((w1, 0, 0)), a + Vector((w0, 0, 0))])
        for q0, q1, hw_ in ((-0.45, -0.3, 0.16), (0.4, 0.5, 0.11)):
            if (i + (q0 > 0)) % 3 == 2:
                continue
            poly('woda2', [a + o + Vector((w0 * q0 - hw_, 0, 0)), b + o + Vector((w1 * q1 - hw_ * 0.6, 0, 0)), b + o + Vector((w1 * q1 + hw_ * 0.6, 0, 0)), a + o + Vector((w0 * q0 + hw_, 0, 0))])
        # broken rock lips carry the water off the face
        if 0 < i < len(pts) - 1:
            sg = -1 if i % 2 else 1
            rock('skala2' if i % 2 else 'skala3', (xs + sg * (w0 + 0.75), (a.y + b.y) / 2 + 0.1, (a.z + b.z) / 2), (1.1, 1.0, 1.5), 240 + i, 10)
    for k in range(6):
        a = k * 1.05
        blob('woda2', (xs - 0.4 + 1.1 * math.cos(a), y_end - 0.2 + 0.7 * math.sin(a), 0.28), (0.4, 0.35, 0.22), 260 + k, 7)
    # the runnel out of the pool, lost in the reeds
    run = [(-30.5, 0.3), (-31.6, -3.5), (-29.8, -7.5), (-31.0, -11.0), (-30.0, -14.0)]
    rows = []
    for i, (px, py) in enumerate(run):
        w = 0.95 - 0.12 * i
        rows.append([(px - w, py, gz(px - w, py) + 0.16), (px + w, py, gz(px + w, py) + 0.16)])
    for a, b in zip(rows, rows[1:]):
        poly('woda', [a[1], a[0], b[0], b[1]])
    for k in range(26):
        if k < 13:
            px, py = -30.3 + rr.uniform(-2.2, 2.2), -14.8 + rr.uniform(-1.8, 1.6)
        else:
            a = rr.uniform(1.9, 4.2)
            px, py = x + (rx + rr.uniform(-0.7, 0.9)) * math.cos(a), y + (ry + rr.uniform(-0.7, 0.9)) * math.sin(a)
        z = max(gz(px, py), -0.2)
        limb('trzcina', (px, py, z - 0.2), (px + rr.uniform(-0.5, 0.5), py + rr.uniform(-0.5, 0.5), z + rr.uniform(2.0, 3.6)), 0.14, 0.0, 3)


# ---------------------------------------------------------------- trees
def scratches(p, r, z, a, seed):
    """Claw marks: two sets of four pale raking cuts on the trunk's side at angle a."""
    rr = random.Random(seed)
    for q in range(2):
        aa = a + (q - 0.5) * 0.9
        z0 = z + q * 1.5
        for k in range(4):
            b = aa + (k - 1.5) * 0.26 / max(0.6, r)
            t0, t1 = p(z0 + 1.7 + rr.uniform(-0.15, 0.15)), p(z0 + rr.uniform(-0.2, 0.2))
            u0, u1 = Vector((math.cos(b), math.sin(b), 0)), Vector((math.cos(b + 0.16), math.sin(b + 0.16), 0))
            beam('drewno_j', t0 + u0 * r * 0.96, t1 + u1 * r * 1.0, 0.24, 0.13)


def oak(x, y, h, lean, seed, face, crown=True):
    rr = random.Random(seed)
    z = gz(x, y)
    r = 1.15
    b0 = Vector((x, y, z - 0.6))
    b1 = Vector((x + lean[0], y + lean[1], z + h * 0.62))
    hull('kora', [(x + 1.9 * math.cos(i * 1.05 + seed), y + 1.9 * math.sin(i * 1.05 + seed), z - 0.4) for i in range(6)] +
         [(x + 1.1 * math.cos(i * 1.05), y + 1.1 * math.sin(i * 1.05), z + 1.5) for i in range(6)])
    limb('kora', b0, b1, r, 0.8, 7)
    scratches(lambda zz: b0.lerp(b1, (zz + 0.6) / (h * 0.62 + 0.6)) * 1.0, r, 2.6, face, seed)
    if not crown:
        for k in range(5):       # the splintered break
            a = k * 1.26
            limb('drewno_j' if k % 2 else 'kora2', b1 + Vector((0.45 * math.cos(a), 0.45 * math.sin(a), -0.4)), b1 + Vector((0.5 * math.cos(a), 0.5 * math.sin(a), rr.uniform(0.8, 2.2))), 0.32, 0.0, 4)
        limb('kora2', b0.lerp(b1, 0.72), b0.lerp(b1, 0.72) + Vector((-1.6, 1.2, 2.4)), 0.35, 0.08, 5)
        return
    for k in range(4):
        a = face + k * 1.57 + rr.uniform(-0.3, 0.3)
        e = b1 + Vector((math.cos(a) * h * 0.22, math.sin(a) * h * 0.22, h * rr.uniform(0.16, 0.3)))
        limb('kora', b1 - Vector((0, 0, 0.6)), e, 0.42, 0.18, 5)
        s = h * rr.uniform(0.18, 0.23)
        blob(('lisc', 'lisc2')[k % 2], e + Vector((0, 0, s * 0.3)), (s, s * 0.95, s * 0.78), seed * 5 + k, 13)
    blob('lisc2', b1 + Vector((0, 0, h * 0.36)), (h * 0.22, h * 0.22, h * 0.17), seed * 5 + 9, 13)


def lone_tree():
    """The howling tree on the crest: an old pine bent by the wind, its few boughs all streaming to the lee side."""
    global G
    G = 'drzewo_wycia'
    T = bvh(['turnia'])
    x0, y0 = 2.6, 37.6
    z = top(T, x0, y0) - 0.5
    P = [Vector((x0, y0, z)), Vector((x0 - 0.9, y0 - 0.2, z + 4.0)), Vector((x0 - 0.4, y0 - 0.5, z + 7.6)), Vector((x0 + 1.9, y0 - 0.7, z + 10.8)), Vector((x0 + 5.4, y0 - 0.8, z + 13.4)), Vector((x0 + 9.4, y0 - 0.9, z + 14.8))]
    R_ = [1.25, 1.0, 0.85, 0.66, 0.44, 0.12]
    for i in range(5):
        limb('kora' if i % 2 else 'kora2', P[i], P[i + 1], R_[i], R_[i + 1] * 1.02, 7)
        if 0 < i < 5:
            blob('kora', P[i], (R_[i] * 1.03, R_[i] * 1.03, R_[i] * 0.8), i, 9)
    for k in range(5):      # roots gripping the rock
        a = k * 1.26 + 0.3
        e = Vector((x0 + 3.0 * math.cos(a), y0 + 2.8 * math.sin(a), 0))
        e.z = (top(T, e.x, e.y) or z) - 0.2
        limb('kora', (x0 + 0.5 * math.cos(a), y0 + 0.5 * math.sin(a), z + 1.6), e, 0.5, 0.14, 5)
    # boughs: start on the trunk, run upwards and to the lee, flat streaming needles on them
    rr = random.Random(402)
    for k, (i, u, dx, dy, dz, s) in enumerate(((1, 0.7, 5.0, 2.2, 1.0, 0.8), (2, 0.1, 6.0, -2.4, 0.9, 0.95), (2, 0.9, 5.2, 2.8, 0.5, 0.95), (3, 0.4, 4.6, -3.0, 2.8, 1.0), (3, 0.9, 4.0, 2.4, 3.4, 0.9), (4, 0.3, 6.4, -1.4, -0.4, 1.0), (4, 0.85, 4.4, -0.2, 1.6, 1.1))):
        a = P[i].lerp(P[i + 1], u)
        e = a + Vector((dx, dy, dz))
        m = a.lerp(e, 0.5) + Vector((0, 0, 0.8))
        limb('kora', a, m, 0.32, 0.22, 5)
        limb('kora', m, e, 0.22, 0.08, 5)
        for j, (t, dd) in enumerate(((0.62, 0.7), (1.0, 0.45))):
            c = m.lerp(e, t) + Vector((0.6, rr.uniform(-0.4, 0.4), dd))
            blob('igly' if (k + j) % 2 else 'igly2', c, (2.9 * s * rr.uniform(0.9, 1.1), 1.7 * s, 0.75 * s), 410 + k * 3 + j, 12, (rr.uniform(-0.15, 0.15), -0.16, rr.uniform(-0.25, 0.25)))
    # two dead stubs on the windward side
    limb('martwe', P[1].lerp(P[2], 0.4), P[1].lerp(P[2], 0.4) + Vector((-1.9, -0.5, 1.5)), 0.26, 0.05, 5)
    limb('martwe', P[2].lerp(P[3], 0.3), P[2].lerp(P[3], 0.3) + Vector((-1.4, 0.5, 1.9)), 0.22, 0.04, 5)


def trees():
    global G
    G = 'drzewa'
    oak(-55.5, -9, 14.5, (-1.2, 0.8), 21, 0.1)
    oak(56.5, -16, 12.0, (1.4, 0.6), 22, 3.0)
    oak(-38, -37, 12.5, (0.9, 0.2), 23, 0.6, False)
    oak(29.0, -44.0, 13.0, (0.6, -0.8), 24, 2.2)
    oak(60.5, -3, 13.0, (1.2, 0.2), 25, 3.3)
    # a fallen trunk on the east bank, raked by claws
    a, b = Vector((31.5, -22.5, gz(31.5, -22.5) + 0.75)), Vector((41.5, -25.5, 0))
    b.z = gz(b.x, b.y) + 0.8
    limb('martwe', a, b, 1.15, 0.85, 7)
    d = (b - a).normalized()
    for q in range(2):
        for k in range(4):
            c = a.lerp(b, 0.3 + q * 0.3) + d * k * 0.42
            beam('drewno_j', c + Vector((-0.5, -0.95, 0.35)) , c + Vector((-0.2, -0.25, 1.02)), 0.2, 0.13)
    for k in range(5):
        an = k * 1.26
        limb('kora', a - d * 0.1, a - d * 1.4 + Vector((0, 1.5 * math.cos(an), 1.4 * math.sin(an))), 0.4, 0.05, 4)
    limb('martwe', a.lerp(b, 0.75), a.lerp(b, 0.75) + Vector((1.4, 0.6, 2.4)), 0.35, 0.06, 5)
    # bushes against the rocks
    for k, (x, y, s) in enumerate(((-58, 12, 1.5), (56, 19, 1.4), (-47, -11, 1.2), (52, -25, 1.3), (-38, -45, 1.4), (40, -44, 1.2), (-9.0, 57, 1.4), (47, 38, 1.5), (-52, 32, 1.5))):
        for j in range(2):
            rr = random.Random(k * 9 + j)
            blob(('lisc', 'lisc2', 'mech')[(k + j) % 3], (x + rr.uniform(-1, 1) * s, y + rr.uniform(-1, 1) * s, gz(x, y) + 0.7 * s), (1.35 * s, 1.2 * s, s), 700 + k * 2 + j, 10)


# ---------------------------------------------------------------- grass and flowers
def tuft(c, s, rr, ms=('trawa', 'trawa3', 'trawa2')):
    x, y, z = c
    for j in range(rr.randint(3, 5)):
        a = rr.uniform(0, 6.28)
        h = s * rr.uniform(1.0, 1.8)
        lx, ly = math.cos(a) * 0.38 * s, math.sin(a) * 0.38 * s
        limb(rr.choice(ms), (x + lx * 0.4, y + ly * 0.4, z - 0.15), (x + lx * 1.7, y + ly * 1.7, z + h), 0.17 * s, 0.0, 3)


def flower(c, col, rr):
    x, y, z = c
    limb('trawa2', (x, y, z - 0.1), (x + rr.uniform(-0.3, 0.3), y + rr.uniform(-0.3, 0.3), z + 1.0), 0.28, 0.0, 3)
    for j in range(rr.randint(4, 6)):
        fx, fy = x + rr.uniform(-1.0, 1.0), y + rr.uniform(-1.0, 1.0)
        h, s = rr.uniform(0.6, 1.3), rr.uniform(0.18, 0.27)
        hull(col, [(fx - s, fy - s * 0.6, z + h), (fx + s, fy - s * 0.6, z + h), (fx, fy + s, z + h), (fx, fy, z + h - 0.4)])


def greenery():
    global G
    rr = random.Random(71)
    T = bvh(skip=('murawa',))

    def free(x, y, pad):
        if edge(x, y) > 0.95 or math.hypot(x - PX, y - PY) < PR + pad or in_pool(x, y, 1.2):
            return False
        if any(dseg(x, y, p) < hw + pad for p, hw in PATHS) or (abs(x) < 6 and y < PY):
            return False
        for d in DENS:
            if math.hypot(x - d[0], y - d[1]) < 5.5:
                return False
        t = top(T, x, y)
        return t is None or t < gz(x, y) + 0.05
    for (g, want, pad) in (('trawy', 230, 0.8), ('trawy2', 215, 0.6), ('kwiaty', 140, 1.0)):
        G = g
        n = tries = 0
        while n < want and tries < 9000:
            tries += 1
            x, y = rr.uniform(-RX, RX), rr.uniform(-RY, RY)
            if not free(x, y, pad):
                continue
            if g != 'kwiaty':
                # tall grass thickest on the banks
                if rr.random() > 0.35 + 0.13 * gz(x, y):
                    continue
                tuft((x, y, gz(x, y)), rr.uniform(0.9, 1.7) if g == 'trawy' else rr.uniform(1.3, 2.1), rr, ('trawa', 'trawa3', 'trawa2', 'wygon'))
            else:
                # drifts of one colour
                k = math.sin(x * 0.13 + 2) + math.sin(y * 0.15 - x * 0.05)
                if rr.random() > 0.35 + 0.3 * abs(k):
                    continue
                col = 'kwiat_z' if k > 0.7 else 'kwiat_b' if k > -0.1 else 'kwiat_f' if k > -1.0 else 'kwiat_n'
                flower((x, y, gz(x, y)), col, rr)
            n += 1
        print(g, n, tries)
    # grass on the crest, on caps and ledges
    G = 'kwiaty'
    T2 = bvh(['turnia', 'skrzydla', 'glazy'])
    for k in range(60):
        x, y = rr.uniform(-40, 40), rr.uniform(20, 55)
        h = T2.ray_cast(Vector((x, y, 90)), Vector((0, 0, -1)))
        if h[0] and h[1].z > 0.93 and dseg(x, y, [p[:2] for p in RAMP]) > RW + 1:
            tuft((x, y, h[0].z), rr.uniform(0.6, 1.1), rr)


# ---------------------------------------------------------------- walk checks (printed, not exported)
def checks():
    T = bvh()
    bad = 0
    for i in range(-16, 17):
        for j in range(-16, 17):
            if math.hypot(i, j) <= 16:
                z = top(T, PX + i, PY + j)
                bad += z > PLZ + 0.9
    # single-sided surfaces must face up or towards the bowl (the game culls back faces)
    for g, ms in (('murawa', None), ('sciezki', None), ('rampa', ('trawa', 'ziemia')), ('zrodlo', ('woda', 'woda3', 'woda2')), ('nory', ('ziemia2',)), ('legowiska', ('sloma', 'sloma2'))):
        for m, b in BM[g].items():
            if ms is None or m in ms:
                b.normal_update()
                # solids (closed hulls) have no boundary edges, sheets do
                n = sum(1 for f in b.faces if any(len(e.link_faces) == 1 for e in f.edges) and f.normal.z < -0.05)
                if n:
                    print('  FACES DOWN', g, m, n, 'of', len(b.faces))
    print('PLAZA r16 blocked samples:', bad)
    b2 = [(x, y, round(top(T, x, y), 1)) for y in range(-57, -35) for x in range(-6, 7) if top(T, x, y) > land(x, y) + 0.9]
    print('GATE WAY |x|<=6 blocked:', b2)
    line = [Vector(p[:2]) for p in RAMP] + [Vector(LR.xy), Vector(LT.xy)]
    worst = 0
    zs = []
    for a, b in zip(line, line[1:]):
        n = int((b - a).length)
        t = (b - a).normalized()
        nn = Vector((-t.y, t.x))
        for k in range(n):
            p = a.lerp(b, k / n)
            row = [top(T, p.x + nn.x * v, p.y + nn.y * v, 34 if b == line[-1] else 90) for v in (-1.8, 0, 1.8)]
            zs.append(row[1])
            if max(row) - min(row) > 1.6:
                print('  ramp side step', [round(c, 1) for c in p], [round(r, 1) for r in row])
    steps = [b - a for a, b in zip(zs, zs[1:])]
    print('RAMP', round(zs[0], 1), '->', round(zs[-1], 1), 'max step per stud', round(max(steps), 2), round(min(steps), 2))


def build_scene():
    ground()
    trodden()
    tor()
    howling_rock()
    ramp()
    spring()
    dens()
    lone_tree()
    trees()
    greenery()
    checks()


# ---------------------------------------------------------------- render-only context
def wolf(c, rz, s=1.0, howl=False, m='c_wolf', pitch=0.0):
    with place((c[0], c[1], c[2] - 0.5 * s), rz=rz, rx=pitch):
        with scaled(s):
            hull(m, [(sx * w, y, z) for sx in (-1, 1) for y, w, z in ((-1.7, 0.5, 2.0), (-1.7, 0.45, 3.5), (0.2, 0.48, 2.1), (0.2, 0.42, 3.3), (1.6, 0.42, 2.1), (1.6, 0.36, 3.2))])
            for sx in (-0.38, 0.38):
                for y in (-1.4, 1.35):
                    limb('c_wolf2', (sx, y, 2.6), (sx, y - 0.1, 0.55), 0.34, 0.2, 5)
            limb('c_wolf2', (0, 1.5, 3.0), (0, 3.4, 1.5), 0.24, 0.3, 5)
            hd = Vector((0, -2.4, 5.0)) if howl else Vector((0, -2.6, 3.9))
            limb(m, (0, -1.3, 3.0), hd, 0.62, 0.45, 6)
            blob(m, hd, (0.52, 0.55, 0.5), 5, 12)
            limb('c_wolf2', hd, hd + (Vector((0, -0.75, 1.15)) if howl else Vector((0, -1.3, -0.25))), 0.3, 0.14, 5)
            for sx in (-1, 1):
                limb('c_wolf2', hd + Vector((sx * 0.3, 0.2, 0.3)), hd + Vector((sx * 0.38, 0.55 if howl else 0.25, 0.95)), 0.17, 0.0, 4)


def man(x, y, z, rz):
    with place((x, y, z), rz=rz):
        boxr('c_man', -0.55, -0.05, -0.3, 0.3, 0, 2.2)
        boxr('c_man', 0.05, 0.55, -0.3, 0.3, 0, 2.2)
        boxr('c_man', -0.65, 0.65, -0.38, 0.38, 2.2, 4.0)
        boxr('c_man', -1.0, -0.68, -0.3, 0.3, 2.0, 3.9)
        boxr('c_man', 0.68, 1.0, -0.3, 0.3, 2.0, 3.9)
        box('c_man', (0, 0, 4.5), (0.8, 0.8, 1.0))


def context_scene():
    global G
    G = 'ctx'
    rr = random.Random(9)
    n = 72
    L = [[], [], [], []]

    def hill(x, y):
        d = math.hypot(x, y)
        return 9 * smooth((d - 90) / 90) * (0.5 + 0.5 * math.sin(x * 0.021 + 1) * math.cos(y * 0.018)) * (1 - 0.9 * math.exp(-(x / 30) ** 2) * (y < 0))
    for i in range(n):
        a = 2 * math.pi * i / n
        x, y = outline(a)
        for q, l in ((0.985, L[0]), (1.5, L[1]), (2.8, L[2]), (16, L[3])):
            l.append((x * q, y * q, -0.35 if q < 1 else 0.0 if q == 1.5 else hill(x * q, y * q) if q < 4 else -4.0))
    strip('c_grass', L[1], L[0])
    strip('c_grass2', L[2], L[1])
    strip('c_hill', L[3], L[2])
    poly('c_road', [(-3.2, -60, 0.06), (2.8, -60, 0.06), (4, -170, 0.6), (-2, -170, 0.6)])
    for k in range(64):
        a = rr.uniform(0, 2 * math.pi)
        d = rr.uniform(105, 300)
        x, y = math.cos(a) * d, math.sin(a) * d
        if (abs(x) < 25 and y < 0) or (y < -40 and d < 150):
            continue
        z = hill(x, y) - 0.5
        h = rr.uniform(9, 16)
        limb('c_trunk', (x, y, z - 1), (x, y, z + h * 0.5), 0.7, 0.4, 5)
        blob('c_tree' if k % 2 else 'c_tree2', (x, y, z + h * 0.7), (h * 0.35, h * 0.35, h * 0.38), 3000 + k, 12)
    for k in range(12):
        x = -1400 + k * 250 + rr.uniform(-60, 60)
        y = 1400 + rr.uniform(-150, 150)
        h = rr.uniform(220, 360)
        r = rr.uniform(200, 280)
        rz = rr.uniform(0, 3)
        cyl('c_far' if k % 2 else 'c_far2', (x, y, -5), r, h, 6, 0.0, (0, 0, rz))
        cyl('c_snow', (x, y, h * 0.72 - 5), r * 0.28 + 2, h * 0.28 + 1, 6, 0.0, (0, 0, rz))
    # scale: a player on the path, the pack on the plaza, its leader on the howling rock
    man(1.2, -44, gz(1.2, -44) + 0.2, 0.2)
    d = LT - LR
    p = LR + d * 0.84
    wolf((p.x, p.y, p.z), math.atan2(d.x, -d.y), 1.25, True, pitch=-math.atan2(d.z, math.hypot(d.x, d.y)) * 0.6)
    for x, y, r in ((-5, -16, 0.4), (4.5, -13, -0.5), (8, -24, -0.9), (-9, -25, 1.2)):
        wolf((x, y, gz(x, y) + 0.2), r, 1.0)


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
    stops = [(0.0, '#C08A64'), (0.05, '#94706A'), (0.16, '#5A5068'), (0.4, '#2E2C48'), (1.0, '#16172A')]
    cr.elements[0].position, cr.elements[0].color = stops[0][0], (*lin(stops[0][1]), 1)
    cr.elements[1].position, cr.elements[1].color = stops[-1][0], (*lin(stops[-1][1]), 1)
    for pos, hx in stops[1:-1]:
        e = cr.elements.new(pos)
        e.color = (*lin(hx), 1)
    bg.inputs['Strength'].default_value = 1.6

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
    sc.render.resolution_percentage = int(arg('--scale', '100'))
    sc.view_settings.view_transform = 'AgX'
    sc.view_settings.look = 'AgX - Medium High Contrast'
    sc.view_settings.exposure = float(arg('--exposure', '0.45'))
    setup_world()
    sun = bpy.data.objects.new('sun', bpy.data.lights.new('sun', 'SUN'))
    sun.data.energy = 2.8
    sun.data.color = (1.0, 0.70, 0.50)
    sun.data.angle = 0.05
    sun.rotation_euler = Euler((math.radians(60), 0, math.radians(-48)), 'XYZ')
    sc.collection.objects.link(sun)
    fill = bpy.data.objects.new('fill', bpy.data.lights.new('fill', 'SUN'))
    fill.data.energy = 1.4
    fill.data.color = (0.55, 0.65, 1.0)
    fill.rotation_euler = Euler((math.radians(40), 0, math.radians(150)), 'XYZ')
    sc.collection.objects.link(fill)
    cam = bpy.data.objects.new('cam', bpy.data.cameras.new('cam'))
    sc.collection.objects.link(cam)
    sc.camera = cam
    shots = [
        ((-66.0, -90.0, 50.0), (2.0, 8.0, 14.5), 24, 'PERSP'),        # (1) 3/4 game camera
        ((84.0, -74.0, 26.0), (-2.0, 14.0, 19.0), 22, 'PERSP'),       # (2) low from the other side: the ramp, the ledge
        ((0.0, 0.0, 300.0), (0.0, 0.0001, 0.0), 0, 'ORTHO'),          # (3) top-down footprint
        ((1.5, -76.0, 5.2), (-1.0, 20.0, 21.0), 20, 'PERSP'),         # (4) player eye on the approach path
    ]
    if arg('--dbg'):     # scratch close-up: --dbg x,y,z,tx,ty,tz,lens (writes <ver>_dbg.png, not committed)
        v = [float(c) for c in arg('--dbg').split(',')]
        shots = [(tuple(v[0:3]), tuple(v[3:6]), v[6], 'PERSP')]
    only = [int(c) for c in arg('--shots', '1234')]
    for i, (loc, tgt, lens, kind) in enumerate(shots, 1):
        if i not in only:
            continue
        cam.location = loc
        look_at(cam, tgt)
        cam.data.type = kind
        if kind == 'ORTHO':
            cam.data.ortho_scale = 215.0
            cam.rotation_euler = (0, 0, 0)
        else:
            cam.data.lens = lens
        cam.data.clip_end = 4000
        sc.render.filepath = os.path.join(OUT, '%s_%s.png' % (VER, 'dbg' + arg('--tag', '') if arg('--dbg') else i))
        bpy.ops.render.render(write_still=True)
        print('RENDER', sc.render.filepath)


def main():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    build_scene()
    sc = bpy.context.scene
    model = bpy.data.collections.new('wilcze_legowisko')
    sc.collection.children.link(model)
    objs = []
    for g in sorted(BM):
        o = build_group(g, BM[g], model)
        objs.append(o)
        print('  %-24s %6d tris  %d mats' % (o.name, tris([o]), len(o.data.materials)))
    BM.clear()
    n = tris(objs)
    ref = marker(model)
    bpy.context.view_layer.update()
    vs = [(o.matrix_world @ v.co) for o in objs for v in o.data.vertices]
    print('TRIS', n, 'OBJECTS', len(objs), 'BBOX', [round(min(v[i] for v in vs), 1) for i in range(3)],
          [round(max(v[i] for v in vs), 1) for i in range(3)])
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
