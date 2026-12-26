"""Grobowce Pustyni v02 (swiat.grobowce-pustyni): the necropolis of the ash kings, half swallowed by sand.

A lone crag of dark rock stands over the dunes. Its north face is the great tomb: a battered front 47 studs high with a
stepped portal, the carved mask of a crowned king over the sealed basalt door, galleries, a fluted cornice and two
colossal seated kings in painted niches (the west one whole with embers in its eyes, the east one without its head,
which lies in the sand below). A broad paved way runs to it between two pylons and seven shield-bearing sentinels of
basalt; before the podium's stairs lies the forecourt with its inlaid seal and a broken colonnade. East of the way is
the Elite's place: a round arena of radial slabs inside a ring of painted stelae, watched by the bust of a third
colossus that stands in the sand up to its chest. Three side tombs, each another story: one opened (its door slabs
thrown down, a cold light over the empty coffin), one caved in, one buried up to its lintel. The robbers' dig SE.

Everything stands on the ground (no sunken avenue any more: no hole in the terrain, no gap along its walls); every floor
is 0.3 over it. The dunes are the game's own terrain (pads in Data/WorldModels), the model only carries the sand lying
on its stones. No real symbols: the kingdom's own sign is a fan of five blades.

Units: 1 Blender unit = 1 stud (the placement enlarges by 1.48: a player is 3.4 here). Origin = the forecourt's middle
at ground level, the way in from -Y (game +Z). SOLIDS lists what is solid (tools/kit/world_models.py art_scene_solids).

    /tmp/bpyenv/bin/python build.py --ver v02 [--no-render] [--samples 24]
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
VER = arg('--ver', 'v02')
REF = 'world_desert_tombs_01'
PREFIX = 'grob_'

PAL = {
    # the tombs' sandstone (darker than the sand it stands in), the carving's dark tone, the old paint, the gilding
    'piaskowiec': '#9A7853', 'piaskowiec2': '#7B5E43', 'piaskowiec3': '#B08F64', 'rzezba': '#432D1F',
    'ochra': '#7C3725', 'lazur': '#2B5B60', 'braz': '#A87A36', 'braz_c': '#4B3A26',
    # the sentinels' basalt, the crag, the dark of the doorways
    'bazalt': '#343137', 'bazalt2': '#4A464C', 'skala': '#493B35', 'skala2': '#5A4940', 'skala3': '#6C574A', 'czern': '#0C0A09',
    # paving
    'plyta': '#8A7359', 'plyta2': '#75624D', 'plyta3': '#9B8362', 'szczelina': '#2C231C',
    # sand on the stones, dug earth
    'piasek': '#C2A878', 'ziemia': '#6E5A40', 'ziemia2': '#8A7350',
    # embers, the cold seal
    'zar': '#FF5A14', 'plomien': '#FF7A1E', 'plomien2': '#FFB04A', 'ogien': '#FFB35C', 'tur': '#6BE0FF', 'wegiel': '#221D1B',
    # wood, rope, urns
    'metal': '#3A3836', 'drewno': '#6E5B47', 'belki': '#4E4033', 'deski': '#7E6A50', 'lina': '#9A845E',
    'plotno': '#A5936F', 'plotno2': '#5F5139',
    'dzban': '#A8603E', 'dzban2': '#C47C52', 'dzban_c': '#5A3426',
}
EMIT = {'zar': 2.6, 'plomien': 2.2, 'plomien2': 2.6, 'ogien': 4.0, 'tur': 1.6}
ROUGH = {'braz': 0.5, 'braz_c': 0.6, 'metal': 0.5, 'bazalt': 0.6}
METAL = {'braz': 0.4, 'metal': 0.5}
ALLPAL = PAL

R = random.Random(20261226)
LIGHTS = []
SOLIDS = []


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


def poly(m, pts):
    b = bmesh.new()
    vs = [b.verts.new(XF @ Vector(p)) for p in pts]
    b.faces.new(vs)
    BMg = BM.setdefault(G, {}).setdefault(m, bmesh.new())
    mp = {v: BMg.verts.new(v.co) for v in b.verts}
    for f in b.faces:
        BMg.faces.new([mp[v] for v in f.verts])
    b.free()


def V(*a):
    return Vector(a)


# ---------------------------------------------------------------- what is solid, carved work
def solid(cx, cy, hx, hy, z0, z1, rz=0.0, kind='box'):
    """A solid block in the current frame (its turn and scale taken along)."""
    c = XF @ Vector((cx, cy, 0.0))
    s = XF.to_scale()[0]
    yaw = XF.to_euler('XYZ').z + rz
    SOLIDS.append((kind, (c.x - hx * s, c.x + hx * s), (c.y - hy * s, c.y + hy * s), (c.z + z0 * s, c.z + z1 * s), math.degrees(yaw)))


def solid_cyl(cx, cy, r, z0, z1):
    c = XF @ Vector((cx, cy, 0.0))
    s = XF.to_scale()[0]
    SOLIDS.append(('cyl', (round(c.x, 2), round(c.y, 2)), round(r * s, 2), (round(c.z + z0 * s, 2), round(c.z + z1 * s, 2))))


class face:
    """with face(p, n): local x to the right and z up on a wall seen from outside, -y out of it (as FRONT)."""

    def __init__(self, p, rz=0.0, lean=0.0):
        self.p = place(p, rz, -lean)

    def __enter__(self):
        self.p.__enter__()

    def __exit__(self, *a):
        self.p.__exit__(*a)


def rel(m, pts, d=0.2, y=0.0):
    """A flat figure standing `d` proud of the plane y (local FRONT: x right, z up; pts counter-clockwise, convex)."""
    b = bmesh.new()
    f = [b.verts.new((x, y - d, z)) for x, z in pts]
    k = [b.verts.new((x, y + 0.02, z)) for x, z in pts]
    n = len(pts)
    area = sum(pts[i][0] * pts[(i + 1) % n][1] - pts[(i + 1) % n][0] * pts[i][1] for i in range(n))
    if area < 0:
        f.reverse()
        k.reverse()
    b.faces.new(f)
    for i in range(n):
        j = (i + 1) % n
        b.faces.new([f[j], f[i], k[i], k[j]])
    merge(b, m)


def relb(m, x0, x1, z0, z1, d=0.2, y=0.0):
    rel(m, [(x0, z0), (x1, z0), (x1, z1), (x0, z1)], d, y)


def slab5(m, x0, x1, y0, y1, z0, z1, dz=(0, 0, 0, 0)):
    """A paving stone without its underside; dz: how far its four corners have sunk."""
    b = bmesh.new()
    lo = [b.verts.new(p) for p in ((x0, y0, z0), (x1, y0, z0), (x1, y1, z0), (x0, y1, z0))]
    hi = [b.verts.new(p) for p in ((x0, y0, z1 - dz[0]), (x1, y0, z1 - dz[1]), (x1, y1, z1 - dz[2]), (x0, y1, z1 - dz[3]))]
    b.faces.new(hi)
    for i in range(4):
        j = (i + 1) % 4
        b.faces.new([lo[i], lo[j], hi[j], hi[i]])
    merge(b, m)


def wedge_ring(m, r0, r1, a0, a1, z0, z1, dz=0.0):
    """A stone of a round floor: without its underside."""
    p = [(r * math.cos(a), r * math.sin(a)) for r, a in ((r0, a0), (r1, a0), (r1, a1), (r0, a1))]
    b = bmesh.new()
    lo = [b.verts.new((x, y, z0)) for x, y in p]
    hi = [b.verts.new((x, y, z1 - (dz if i in (1, 2) else 0))) for i, (x, y) in enumerate(p)]
    b.faces.new(hi)
    for i in range(4):
        j = (i + 1) % 4
        b.faces.new([lo[i], lo[j], hi[j], hi[i]])
    merge(b, m)


def blades(c, s=1.0, m='braz', d=0.2, y=0.0, base=True):
    """The kingdom's sign on a wall: a crown, five straight points falling to the sides over a bar."""
    cx, cz = c
    for i in range(-2, 3):
        x, w, h = i * 0.52, 0.21, 2.5 - 0.55 * abs(i)
        q = [(x - w, 0.35), (x + w, 0.35), (x * 1.22 + w, h - 0.55), (x * 1.28, h), (x * 1.22 - w, h - 0.55)]
        rel(m, [(cx + a * s, cz + b * s) for a, b in q], d, y)
    if base:
        relb(m, cx - 1.3 * s, cx + 1.3 * s, cz - 0.25 * s, cz + 0.15 * s, d, y)


def hourglass(c, s=1.0, m='braz', d=0.2, y=0.0):
    """The ash glass: two funnels between two bars, the heap in the lower one."""
    cx, cz = c
    for z0, z1 in ((-0.25, 0.1), (2.35, 2.7)):
        relb(m, cx - 1.15 * s, cx + 1.15 * s, cz + z0 * s, cz + z1 * s, d, y)
    rel(m, [(cx + a * s, cz + b * s) for a, b in ((-0.9, 2.2), (0.9, 2.2), (0.16, 1.3), (-0.16, 1.3))], d, y)
    rel(m, [(cx + a * s, cz + b * s) for a, b in ((-0.9, 0.25), (0.9, 0.25), (0.45, 0.72), (0, 0.95), (-0.45, 0.72))], d, y)


def coil(c, s=1.0, m='braz', d=0.2, y=0.0):
    """The sand viper: an angular coil with a wedge of a head lifted out of it."""
    cx, cz = c[0], c[1] + 1.15 * s
    p = []
    for i in range(7):
        a, r = math.radians(-100 + i * 66), 0.3 + 0.16 * i
        p.append((r * math.cos(a), r * math.sin(a), 0.1 + 0.018 * i))
    for i, ((x0, z0, w0), (x1, z1, w1)) in enumerate(zip(p, p[1:])):
        L = math.hypot(x1 - x0, z1 - z0)
        ux, uz = (x1 - x0) / L, (z1 - z0) / L
        q = [(x0 - uz * w0 - ux * w0, z0 + ux * w0 - uz * w0), (x0 + uz * w0 - ux * w0, z0 - ux * w0 - uz * w0), (x1 + uz * w1, z1 - ux * w1), (x1 - uz * w1, z1 + ux * w1)]
        rel(m, [(cx + a * s, cz + b * s) for a, b in q], d * (1.0 if i % 2 else 1.15), y)      # (no two in one plane)
    ex, ez, _ = p[-1]
    rel(m, [(cx + (ex + a) * s, cz + (ez + b) * s) for a, b in ((-0.16, -0.05), (0.2, -0.3), (0.62, 0.3), (0.42, 0.62), (0.0, 0.42))], d * 1.35, y)


def firebowl(c, s=1.0, m='braz', d=0.2, y=0.0):
    """The bowl the bearers carry: a foot, a wide bowl, three leaning tongues of fire."""
    cx, cz = c
    for q in (((-0.5, -0.25), (0.5, -0.25), (0.2, 0.3), (-0.2, 0.3)), ((-0.6, 0.35), (0.6, 0.35), (1.25, 1.0), (-1.25, 1.0)),
              ((-0.95, 1.15), (-0.35, 1.15), (-0.45, 1.75), (-0.75, 2.0)), ((-0.26, 1.15), (0.3, 1.15), (0.36, 1.9), (0.02, 2.65), (-0.2, 1.9)),
              ((0.4, 1.15), (0.95, 1.15), (0.95, 1.7), (0.62, 2.2))):
        rel(m, [(cx + a * s, cz + b * s) for a, b in q], d, y)


SIGNS = (blades, hourglass, coil, firebowl)


def crack(pts, w=0.16, y=0.0, d=0.05, m='szczelina'):
    """A dark split running over a wall, narrowing to its ends."""
    n = len(pts)
    for i in range(n - 1):
        (x0, z0), (x1, z1) = pts[i], pts[i + 1]
        w0, w1 = w * (0.25 if i == 0 else 1.0), w * (0.2 if i == n - 2 else 1.0)
        rel(m, [(x0 - w0, z0), (x0 + w0, z0), (x1 + w1, z1), (x1 - w1, z1)], d, y)


def masonry(x0, x1, z0, z1, n, seed, y=0.0, ms=('piaskowiec2', 'piaskowiec3'), d=0.09, h=1.5):
    """A few blocks of a wall in another tone, a hair proud of it, in level courses."""
    rr = random.Random(seed)
    rows = max(1, int((z1 - z0) / h))
    taken = set()
    for k in range(n):
        r = rr.randrange(rows)
        w = min(rr.uniform(1.6, 2.8), (x1 - x0) * 0.6)
        x = rr.uniform(x0, x1 - w)
        if any(q == r and x < b + 0.2 and x + w > a - 0.2 for q, a, b in taken):
            continue
        taken.add((r, x, x + w))
        relb(ms[k % len(ms)], x, x + w, z0 + r * h + 0.08, z0 + (r + 1) * h - 0.08, d + 0.02 * (k % 2), y)


def drift(pts_low, pts_high, m='piasek'):
    """Sand lying on a ledge or in a corner."""
    hull(m, list(pts_low) + list(pts_high))


def chevrons(m, x0, x1, z, h, step, d=0.12, y=0.0):
    """A band of pointed tongues hanging from z (the carved frieze)."""
    n = max(1, round((x1 - x0) / step))
    w = (x1 - x0) / n
    for i in range(n):
        x = x0 + w * i
        rel(m, [(x + 0.12 * w, z), (x + 0.5 * w, z - h), (x + 0.88 * w, z)], d, y)


def bearer(x, z, s, face_=1, m='rzezba', d=0.18, y=0.0, staff=True):
    """A hooded figure in profile walking towards `face_` with a bowl of fire held out."""
    def p(pts):
        return [(x + face_ * a * s, z + b * s) for a, b in pts]
    rel(m, p([(-0.95, 0.0), (0.75, 0.0), (0.5, 2.6), (-0.5, 2.6)]), d, y)
    rel(m, p([(-0.62, 2.6), (0.55, 2.6), (0.72, 3.5), (-0.35, 4.0), (-0.75, 3.5)]), d, y)
    rel(m, p([(-0.5, 3.95), (0.1, 3.95), (0.55, 4.35), (0.3, 4.95), (-0.35, 5.0)]), d, y)
    rel('ochra' if m != 'ochra' else 'rzezba', p([(0.45, 2.7), (1.5, 3.0), (1.5, 3.3), (0.5, 3.25)]), d, y)
    rel('braz', p([(1.2, 3.35), (1.8, 3.35), (2.05, 3.85), (0.95, 3.85)]), d, y)
    if staff:
        rel('braz', p([(-1.35, 0.0), (-1.2, 0.0), (-1.2, 4.9), (-1.35, 4.9)]), d, y)


def broken(m, x0, x1, y0, y1, z0, z1, z2, seed, n=3, fall=1, ax='x', h=1.4):
    """A torn wall: whole up to z1, over it courses of squared blocks stepping down from z2 to its end (`fall`: 1 towards
    the greater x, -1 the lesser; ax: the way the wall runs); the last stones lie loose."""
    rr = random.Random(seed)
    m2 = {'piaskowiec': 'piaskowiec2', 'piaskowiec2': 'piaskowiec'}.get(m, m)
    if ax == 'y':
        x0, x1, y0, y1 = y0, y1, x0, x1

    def bx(mm, a0, a1, b0, b1, c0, c1, turn=0.0):
        c, q = ((a0 + a1) / 2, (b0 + b1) / 2), (a1 - a0, b1 - b0)
        if ax == 'y':
            c, q = c[::-1], q[::-1]
        box(mm, (*c, (c0 + c1) / 2), (*q, c1 - c0), (0, 0, turn))
    bx(m, x0, x1, y0, y1, z0, z1)
    rows = max(1, round((z2 - z1) / h))
    h = (z2 - z1) / rows
    w = (x1 - x0) / n
    for part, (b0, b1) in enumerate(((y0, y1),) if y1 - y0 < 4.5 else ((y0, y0 + (y1 - y0) * 0.45), (y0 + (y1 - y0) * 0.45, y1))):
        ht = []
        for i in range(n):
            t = i / max(1, n - 1)
            k = rows * min(1.0, 1.3 * (1 - t)) + rr.uniform(-0.45, 0.45) - 0.6 * part
            ht.append(max(0, min(rows, round(k), ht[-1] if ht else rows)))
        if n > 1 and not part:
            ht[0] = rows
        if fall < 0:
            ht.reverse()
        for c in range(rows):
            on = [i for i in range(n) if ht[i] > c]
            if not on:
                continue
            a0, a1 = x0 + w * on[0], x0 + w * (on[-1] + 1)
            # the torn end: every other course a half stone shorter or longer
            off = w * 0.22 * (1 if c % 2 else -1)
            if fall > 0 and a1 < x1 - 0.01:
                a1 += off
            if fall < 0 and a0 > x0 + 0.01:
                a0 -= off
            e = 0.05 + 0.1 * (c % 2)
            a0, a1 = max(a0, x0 + e), min(a1, x1 - e)
            q0, q1 = b0 + (e if b0 == y0 else 0.0), b1 - (e if b1 == y1 else 0.0)
            zc = z1 + c * h
            L = min(w * 0.95, (a1 - a0) * 0.6)
            if fall > 0:
                bx(m2 if c % 2 == 0 else m, a0, a1 - L, q0, q1, zc, zc + h)
                bx(m if c % 2 == 0 else m2, a1 - L + 0.08, a1, q0 + 0.12, q1 - 0.05, zc, zc + h * 0.96, rr.uniform(-0.05, 0.05))
            else:
                bx(m2 if c % 2 == 0 else m, a0 + L, a1, q0, q1, zc, zc + h)
                bx(m if c % 2 == 0 else m2, a0, a0 + L - 0.08, q0 + 0.12, q1 - 0.05, zc, zc + h * 0.96, rr.uniform(-0.05, 0.05))


def snapped(m, x0, x1, y0, y1, z0, z1, z2, seed):
    """One stone broken off: a blunt slanting break with a single step in it (no spikes)."""
    rr = random.Random(seed)
    xm = x0 + (x1 - x0) * rr.uniform(0.5, 0.64)
    d = (z2 - z1) * 0.3
    for a, b, za, zb in ((x0, xm, z2 - d, z2), (xm, x1, z1 + d, z1)):
        hull(m, [(x, y, z0) for x in (a, b) for y in (y0, y1)] + [(a, y0, za - d * 0.4), (a, y1, za), (b, y0, zb - d * 0.4), (b, y1, zb)])


def flame(c, s=1.0):
    x, y, z = c
    cyl('plomien', (x, y, z), 0.5 * s, 1.7 * s, 5, 0.0)
    cyl('plomien2', (x + 0.3 * s, y - 0.2 * s, z), 0.3 * s, 1.1 * s, 4, 0.0, (0.1, 0.15, 0.6))


def brazier(c, h=3.0, s=1.0, energy=420):
    """A bronze bowl of embers on a waisted basalt foot."""
    x, y, z = c
    cyl('bazalt2', (x, y, z - 0.1), 1.05 * s, 0.6 * s, 6, 0.8 * s)
    cyl('bazalt', (x, y, z + 0.45 * s), 0.5 * s, h - 0.6 * s, 6, 0.42 * s)
    cyl('braz', (x, y, z + h - 0.3 * s), 0.6 * s, 0.95 * s, 8, 1.6 * s)
    cyl('zar', (x, y, z + h + 0.45 * s), 1.42 * s, 0.4 * s, 8, 0.9 * s)
    flame((x, y, z + h + 0.75 * s), 1.2 * s)
    p = XF @ Vector((x, y, z + h + 1.8 * s))
    LIGHTS.append(((round(p.x, 1), round(p.y, 1), round(p.z, 1)), energy * s * s, (1.0, 0.55, 0.25)))
    solid_cyl(x, y, 1.1 * s, z - 0.3, z + h + 0.7 * s)


# ---------------------------------------------------------------- the ash kings
def king_head(s=1.0, eyes='zar', crown=5, lite=False, m='piaskowiec3', m2='piaskowiec2', beard=True):
    """A stone king's head facing -Y from the neck's top: a calm mask under a heavy brow, a hanging cowl, a fan of
    blades for a crown (`crown`: how many are left)."""
    with scaled(s):
        hull(m, [(sx * a, y, z) for sx in (-1, 1) for a, y, z in
                 ((0.62, -2.0, 0.1), (1.35, -1.55, 0.9), (1.62, -1.3, 2.5), (1.5, -1.5, 3.7), (1.5, -1.45, 4.4), (1.5, 1.4, 0.3), (1.6, 1.4, 4.4))])
        hull(m2, [(sx * a, y, z) for sx in (-1, 1) for a, y, z in ((1.7, 0.9, -1.3), (1.7, 1.65, -1.3), (1.6, 0.9, 4.4), (1.6, 1.75, 4.4))])
        for sx in (-1, 1):
            box('rzezba', (sx * 0.8, -1.55, 2.74), (1.1, 0.3, 0.56), (0, sx * -0.10, sx * 0.13))
            box(eyes, (sx * 0.8, -1.63, 2.7), (0.78, 0.3, 0.2), (0, sx * -0.14, sx * 0.13))
            hull(m2, [(sx * a, y, z) for a, y, z in ((0.12, -1.5, 3.0), (0.12, -2.0, 3.08), (0.12, -1.95, 3.6), (0.12, -1.4, 3.7),
                                                     (1.66, -1.2, 3.2), (1.6, -1.72, 3.28), (1.6, -1.65, 3.75), (1.6, -1.2, 3.8))])
            # the cowl's hanging sides
            hull(m2, [(sx * a, y, z) for a, y, z in ((1.5, -1.15, 4.5), (1.62, -0.95, 1.6), (1.5, -1.25, -1.5), (2.75, -0.9, -1.5), (2.3, -0.7, 3.6),
                                                     (1.55, 1.7, 4.5), (2.5, 1.6, -1.2), (1.4, 1.6, -1.2))])
            if not lite:
                for k in range(4):
                    z = -1.0 + k * 1.05
                    w0, w1 = 2.78 - k * 0.12, 1.5 + 0.03 * k
                    hull('rzezba', [(sx * a, y, zz) for a in (w1, w0) for y in (-1.42 + 0.12 * k + (0.32 if a == w0 else 0.0), -0.7)
                                    for zz in (z, z + 0.38)])
        hull(m, [(-0.2, -1.6, 3.4), (0.2, -1.6, 3.4), (-0.42, -2.2, 1.85), (0.42, -2.2, 1.85), (-0.4, -1.4, 1.7), (0.4, -1.4, 1.7)])
        if not lite:
            box('rzezba', (0, -1.78, 1.12), (1.3, 0.3, 0.17))
        if beard:
            hull(m2, [(sx * a, y, z) for sx in (-1, 1) for a, y, z in ((0.5, -2.15, 0.45), (0.5, -1.5, 0.3), (0.36, -2.4, -2.3), (0.36, -1.9, -2.3))])
        hull(m2, [(sx * a, y, z) for sx in (-1, 1) for a, y, z in ((1.75, -1.72, 4.3), (1.85, 1.8, 4.3), (1.5, -1.3, 5.3), (1.5, 1.5, 5.3))])
        hull('braz', [(sx * a, y, z) for sx in (-1, 1) for a, y in ((1.88, -1.86), (1.98, 1.9)) for z in (4.15, 4.6)])
        for i in range(5):
            if i >= crown:
                continue
            k = (i + 2) % 5 - 2 if crown < 5 else i - 2
            L = 4.2 - 0.75 * abs(k)
            with place((k * 0.72, -0.9 + 0.16 * abs(k), 4.9), ry=k * 0.10, rx=0.05):
                hull('braz' if not lite else m2, [(sx * w, y, z) for sx in (-1, 1) for w, y, z in ((0.33, -0.35, -0.3), (0.33, 0.4, -0.3), (0.36, -0.25, L - 1.0), (0.36, 0.25, L - 1.0))]
                     + [(0, 0, L)])


def torso(m='piaskowiec', m3='piaskowiec3', left=True, right=True, stump=None):
    """A king's body from the waist (z 0) to the neck (z 10.4), arms laid down to the knees before it (-Y)."""
    hull(m, [(sx * a, y, z) for sx in (-1, 1) for a, y, z in ((2.7, -1.0, 0), (2.7, 2.4, 0), (4.3, -2.0, 6.0), (4.3, 2.6, 6.0),
                                                              (5.3, -1.3, 8.4), (5.3, 2.4, 8.4), (3.0, -1.0, 9.6), (3.0, 2.0, 9.6))])
    # the broad collar: painted, edged with gold
    hull('lazur', [(sx * a, y, z) for sx in (-1, 1) for a, y, z in ((3.4, -2.3, 6.3), (4.9, -1.75, 8.35), (2.0, -1.35, 9.85), (3.4, -1.4, 6.3), (4.9, -1.0, 8.45), (2.0, 0.2, 9.85))])
    hull('braz', [(sx * a, y, z) for sx in (-1, 1) for a, y, z in ((3.2, -2.45, 5.75), (3.5, -2.45, 6.3), (3.2, -1.5, 5.75), (3.5, -1.5, 6.3))])
    hull('ochra', [(sx * a, y, z) for sx in (-1, 1) for a, y, z in ((2.95, -1.35, 0.0), (2.95, 2.6, 0.0), (3.05, -1.45, 1.1), (3.05, 2.6, 1.1))])
    for sx, on in ((-1, left), (1, right)):
        hull(m3, [(sx * a, y, z) for a, y, z in ((4.7, -1.5, 8.9), (4.7, 2.3, 8.9), (6.6, -1.0, 8.2), (6.6, 1.9, 8.2), (6.9, -0.9, 6.0),
                                                 (6.9, 1.7, 6.0), (4.6, -1.3, 6.0), (4.6, 1.9, 6.0))])
        if on:
            limb(m, (sx * 5.8, 0.3, 6.6), (sx * 5.7, -0.8, 1.7), 1.25, 1.1, 6)
            limb(m, (sx * 5.7, -0.4, 1.9), (sx * 3.6, -6.3, 1.7), 1.1, 0.8, 6)
            hull('braz', [(sx * a, y, z) for a, y, z in ((3.0, -5.6, 0.9), (4.9, -5.0, 0.9), (3.0, -5.6, 2.5), (4.9, -5.0, 2.5), (3.4, -4.6, 0.9), (5.3, -4.0, 0.9), (3.4, -4.6, 2.5), (5.3, -4.0, 2.5))])
            hull(m3, [(sx * a, y, z) for a, y, z in ((2.3, -8.0, 0.8), (4.2, -8.0, 0.8), (2.4, -7.7, 1.9), (4.1, -7.7, 1.9), (2.5, -5.7, 0.8), (4.6, -5.4, 0.8), (2.6, -5.7, 2.3), (4.4, -5.4, 2.3))])
        else:
            limb(m, (sx * 5.8, 0.3, 6.6), (sx * 5.9, 0.0, 3.6), 1.25, 1.15, 6)
    cyl(m, (0, 0.4, 9.2), 1.7, 1.6, 8)


def ruined_head():
    """The third king: another man, and a ruined one. The right half of his brow, the eye and that side of the crown have
    come off and show the rough stone; the nose and the beard are stumps, the mouth hangs open. Behind: a pleated
    headcloth held by three dark bands, split from the crown down."""
    m, m2 = 'piaskowiec3', 'piaskowiec2'
    hull(m2, [(sx * a, y, z) for sx in (-1, 1) for a, y, z in ((1.2, -1.25, 0.3), (1.4, -1.1, 4.3), (1.5, 1.3, 0.3), (1.55, 1.3, 4.3))])
    # what is left of the face: the left half up to the band, the right jaw with a torn upper edge
    hull(m, [(-0.75, -1.95, 0.0), (0.2, -2.0, 0.0), (-1.5, -1.5, 0.75), (-1.7, -1.2, 2.3), (-1.6, -1.4, 4.4), (0.75, -1.55, 4.4), (0.2, -1.72, 2.0), (-1.6, 0.0, 0.5), (-1.6, 0.0, 4.4), (0.6, -1.0, 4.4), (0.2, -1.0, 0.2)])
    hull(m, [(0.18, -2.0, 0.0), (0.75, -1.95, 0.0), (1.5, -1.5, 0.75), (1.68, -1.2, 1.9), (0.18, -1.74, 2.0), (0.9, -1.5, 2.35), (1.6, 0.0, 0.5), (1.6, 0.0, 1.7), (0.18, -1.0, 0.2)])
    hull(m2, [(1.0, -1.62, 3.5), (1.62, -1.3, 3.3), (1.0, -1.5, 4.3), (1.6, -1.3, 4.3), (1.1, -0.9, 3.4), (1.6, -0.6, 4.3)])
    hull(m2, [(0.3, -1.6, 2.0), (0.62, -1.5, 2.1), (0.55, -1.5, 3.4), (0.75, -1.5, 4.35), (0.3, -1.0, 2.0), (0.8, -1.0, 4.35), (0.8, -1.0, 2.1)])
    hull('rzezba', [(1.15, -1.45, 2.1), (1.66, -1.2, 1.8), (1.2, -1.3, 2.7), (1.62, -1.15, 3.4), (1.6, -0.6, 1.8), (1.6, -0.6, 3.4), (1.1, -0.9, 2.1)])
    box('czern', (0.92, -1.12, 2.86), (0.66, 0.3, 0.7), (0, 0.2, 0))
    box('rzezba', (-0.8, -1.52, 2.74), (1.1, 0.3, 0.62), (0, -0.16, -0.13))
    box('zar', (-0.8, -1.6, 2.64), (0.74, 0.3, 0.17), (0, -0.20, -0.13))
    hull(m2, [(-a, y, z) for a, y, z in ((-0.1, -1.5, 3.05), (-0.1, -1.98, 3.1), (-0.1, -1.95, 3.5), (-0.1, -1.4, 3.6), (1.72, -1.1, 3.5), (1.66, -1.66, 3.55), (1.66, -1.6, 4.05), (1.6, -1.1, 4.1))])
    hull(m2, [(-0.24, -1.55, 3.2), (0.24, -1.55, 3.2), (-0.34, -2.0, 2.55), (0.3, -1.9, 2.7), (-0.4, -1.5, 2.2), (0.36, -1.5, 2.3)])
    box('czern', (0.02, -1.84, 1.0), (1.25, 0.3, 0.42), (0.1, 0.07, 0))
    for sx in (-1, 1):      # the deep lines beside the mouth
        beam('rzezba', (sx * 0.6, -1.7 - 0.1 * (sx < 0), 1.75), (sx * 0.95, -1.7 - 0.06 * (sx < 0), 1.05), 0.13)
    hull(m2, [(-0.5, -2.1, 0.4), (0.5, -2.1, 0.4), (-0.5, -1.4, 0.3), (0.5, -1.4, 0.3), (-0.42, -2.2, -0.9), (0.42, -2.15, -0.35), (-0.42, -1.5, -0.9), (0.42, -1.5, -0.35)])
    pts = [(-0.35, -1.5, 4.4), (-0.75, -1.62, 3.7), (-0.4, -1.66, 2.95)]
    for a, b in zip(pts, pts[1:]):
        beam('szczelina', a, b, 0.16)

    # the headcloth
    def ring(deg, z, k=1.0):
        t = (4.5 - z) / 6.2
        rx, ry = 1.72 + 1.75 * t - 0.6 * t * t, 1.75 + 0.95 * t - 0.4 * t * t
        a = math.radians(deg)
        return (k * rx * math.cos(a), 0.1 + k * ry * math.sin(a), z)
    A0, A1, N = -36.0, 216.0, 10
    st = (A1 - A0) / N
    for i in range(N):
        a = A0 + i * st
        low = -1.7 - 0.5 * math.sin(math.radians(max(0, min(180, a + st / 2))))
        hull(m2 if i % 2 else 'piaskowiec', [ring(q, z, k) for z in (4.5, 1.4, low) for q, k in ((a, 0.98), (a + st / 2, 1.09), (a + st, 0.98), (a + st / 2, 0.7))])
    for z, hh in ((2.95, 0.42), (0.95, 0.42), (-1.05, 0.42)):
        n = 6
        for i in range(n):
            if (z, i) == (0.95, 4):
                continue        # a piece of the band has come off
            a, b = A0 + (A1 - A0) * i / n, A0 + (A1 - A0) * (i + 1) / n
            hull('rzezba', [ring(q, zz, k) for q in (a, b) for zz in (z, z + hh) for k in (0.95, 1.18)])
    pts = [ring(q, z, 1.1) for q, z in ((74, 4.4), (84, 3.5), (72, 2.6), (86, 1.6), (74, 0.4), (80, -0.9), (70, -1.9))]
    for k, (a, b) in enumerate(zip(pts, pts[1:])):
        beam('czern', a, b, 0.3, 0.26 - 0.025 * k)
    # the cap and what is left of the crown
    hull(m2, [(x, y, z) for x, y, z in ((-1.75, -1.66, 4.3), (0.7, -1.66, 4.3), (1.75, -0.4, 4.3), (1.8, 1.75, 4.3), (-1.8, 1.75, 4.3), (-1.45, -1.3, 5.3), (0.4, -1.3, 5.2), (1.2, 0.0, 4.9), (1.4, 1.45, 5.3), (-1.45, 1.45, 5.3))])
    for x0, x1, y0, y1 in ((-1.92, 0.55, -1.86, -1.5), (-1.98, -1.6, -1.5, 1.6), (-1.98, 1.98, 1.6, 1.98), (1.6, 1.98, 0.3, 1.6)):
        boxr('braz', x0, x1, y0, y1, 4.12, 4.6)
    for k, L, whole in ((-2, 2.9, True), (-1, 3.6, True), (0, 1.9, False), (1, 0.9, False)):
        with place((k * 0.72, -0.9 + 0.16 * abs(k), 4.9), ry=k * 0.10, rx=0.05):
            if whole:
                hull('braz', [(sx * w, y, z) for sx in (-1, 1) for w, y, z in ((0.33, -0.35, -0.3), (0.33, 0.4, -0.3), (0.36, -0.25, L - 1.0), (0.36, 0.25, L - 1.0))] + [(0, 0, L)])
            else:
                hull('braz', [(sx * 0.33, y, -0.3) for sx in (-1, 1) for y in (-0.35, 0.4)] + [(-0.35, -0.28, L), (-0.35, 0.3, L - 0.1), (0.35, -0.28, L - 0.5), (0.35, 0.3, L - 0.6)])


def seated_king(whole=True):
    """A colossus on its throne, 33 studs with the crown; local: facing -Y, the origin under the seat."""
    # the plinth with its carved band, the throne
    boxr('piaskowiec2', -7.4, 7.4, -10.4, 3.2, 0, 1.5)
    chevrons('rzezba', -7.2, 7.2, 1.35, 1.1, 1.2, 0.12, -10.4)
    boxr('piaskowiec2', -6.6, 6.6, -2.4, 3.2, 1.5, 10.2)
    boxr('piaskowiec', -5.0, 5.0, 1.6, 3.6, 10.2, 21.0)
    for sx in (-1, 1):
        with face((sx * 6.6, 0.4, 1.5), sx * math.pi / 2):
            relb('ochra', -2.2, 2.2, 1.0, 7.8, 0.12)
            hourglass((0, 2.8), 1.25, 'piaskowiec3', 0.3)
        boxr('braz', min(sx * 5.9, sx * 6.9), max(sx * 5.9, sx * 6.9), -2.7, 3.2, 9.7, 10.35)
        # legs: shin, knee, thigh, foot
        x = sx * 3.1
        hull('piaskowiec', [(x + a, y, z) for a in (-1.35, 1.35) for y, z in ((-7.2, 1.5), (-4.4, 1.5), (-8.2, 10.3), (-4.2, 10.3))])
        hull('piaskowiec3', [(x + a, y, z) for a, y, z in ((-1.6, -8.5, 9.4), (1.6, -8.5, 9.4), (-1.6, -8.2, 11.6), (1.6, -8.2, 11.6), (-1.9, 0.5, 9.4),
                                                           (1.9, 0.5, 9.4), (-1.9, 0.5, 12.2), (1.9, 0.5, 12.2))])
        hull('piaskowiec3', [(x + a, y, z) for a, y, z in ((-1.4, -10.1, 1.5), (1.4, -10.1, 1.5), (-1.4, -4.6, 1.5), (1.4, -4.6, 1.5), (-1.2, -9.9, 2.3), (1.2, -9.9, 2.3), (-1.2, -6.8, 3.4), (1.2, -6.8, 3.4))])
        for k in range(3):      # greaves
            zz = 3.6 + k * 2.0
            yf = -7.2 - (zz - 1.5) / 8.8
            hull('rzezba', [(x + a, y, z) for a in (-1.42, 1.42) for y in (yf - 0.14, yf + 1.2) for z in (zz, zz + 0.45)])
    # the kilt's front falling between the knees
    hull('ochra', [(sx * a, y, z) for sx in (-1, 1) for a, y, z in ((1.75, -8.3, 11.7), (1.75, -4.0, 12.0), (1.25, -8.0, 3.4), (1.25, -5.0, 3.4))])
    with face((0, -8.25, 7.0), 0, -0.03):
        blades((0, 0.6), 0.9, 'braz', 0.22)
        for k in range(3):
            relb('braz', -1.1, 1.1, -2.9 + k * 0.7, -2.65 + k * 0.7, 0.2)
    with place((0, 0, 11.2)):
        torso(right=whole)
    solid(0, -3.6, 7.4, 6.8, 0, 11.6)
    solid(0, 0.8, 6.9, 2.8, 11.6, 21.5)
    if whole:
        with place((0, 0.1, 21.4)):
            king_head(1.25, 'zar', 5)
        solid(0, 0, 3.4, 2.6, 21.5, 33.0)
    else:
        snapped('piaskowiec2', -1.5, 1.5, -0.8, 1.6, 21.4, 21.9, 23.2, 4)
        limb('piaskowiec', (4.4, -9.4, 2.3), (7.0, -8.9, 2.3), 1.0, 0.8, 6)     # the fallen forearm on the plinth


def sentinel(state='whole', seed=0, hand=1):
    """A standing guardian of basalt behind its tall shield, about 17 studs on its plinth; local: facing -Y. `hand`: the side
    of its spear, away from who comes up the way, so that no shaft ever stands before a head."""
    boxr('piaskowiec2', -2.7, 2.7, -2.7, 2.4, -0.4, 1.9)
    boxr('piaskowiec3', -2.95, 2.95, -2.95, 2.6, 1.9, 2.4)
    with face((0, -2.7, 0.0)):
        chevrons('rzezba', -2.5, 2.5, 1.8, 1.2, 1.0, 0.12)
    z = 2.4
    top = 4.4 if state == 'waist' else 7.4
    hull('bazalt', [(sx * a, y, zz) for sx in (-1, 1) for a, y, zz in ((2.1, -1.5, z), (2.1, 1.7, z), (1.55, -1.0, z + top), (1.55, 1.3, z + top))])
    for sx in (-1, 1):          # the robe's folds
        hull('bazalt2', [(sx * a, y, zz) for a, y, zz in ((1.5, -1.75, z), (2.35, -1.6, z), (2.35, 0.6, z), (1.25, -1.2, z + top - 0.3), (1.75, -1.1, z + top - 0.3), (1.75, 0.6, z + top - 0.3))])
    if state == 'waist':
        snapped('bazalt', -1.5, 1.5, -1.0, 1.3, z + top - 0.1, z + top + 0.3, z + top + 1.8, seed)
        solid(0, -0.1, 2.9, 2.7, -0.3, z)
        solid(0, -0.1, 2.1, 1.7, z, z + top + 0.6)
    else:
        hull('bazalt', [(sx * a, y, zz) for sx in (-1, 1) for a, y, zz in ((1.55, -1.0, z + 7.2), (1.55, 1.3, z + 7.2), (2.5, -1.1, z + 10.4), (2.5, 1.4, z + 10.4), (1.2, -0.8, z + 11.2), (1.2, 1.0, z + 11.2))])
        hull('ochra', [(sx * a, y, zz) for sx in (-1, 1) for a, y, zz in ((1.62, -1.12, z + 7.0), (1.62, 1.4, z + 7.0), (1.66, -1.14, z + 7.5), (1.66, 1.42, z + 7.5))])
        for sx in (-1, 1):
            hull('bazalt2', [(sx * a, y, zz) for a, y, zz in ((1.9, -1.2, z + 11.1), (1.9, 1.4, z + 11.1), (3.3, -0.9, z + 10.2), (3.3, 1.1, z + 10.2), (3.2, -0.8, z + 9.1), (3.2, 1.0, z + 9.1), (2.0, -1.2, z + 9.2), (2.0, 1.4, z + 9.2))])
            limb('bazalt', (sx * 2.75, 0.0, z + 9.6), (sx * 2.5, -1.4, z + 7.0), 0.55, 0.5, 5)
            limb('bazalt', (sx * 2.5, -1.3, z + 7.1), (sx * 3.45, -2.9, z + 7.5) if sx == hand else (sx * 0.5, -2.2, z + 7.6), 0.5, 0.42, 5)
        # the shield it leans on
        with face((0, -1.9, z)):
            rel('bazalt2', [(-1.55, 0.6), (0, -0.05), (1.55, 0.6), (1.75, 6.6), (0, 7.5), (-1.75, 6.6)], 0.5)
            rel('ochra', [(-1.2, 0.95), (0, 0.45), (1.2, 0.95), (1.35, 6.3), (0, 6.95), (-1.35, 6.3)], 0.6)
            (blades, hourglass, coil)[seed // 3 % 3]((0, 3.1), 1.0, 'braz', 0.75)
            relb('braz', -1.05, 1.05, 1.5, 1.8, 0.72)
        # the spear in its outer hand: dark bronze, slanting away from the body, its point under the crown's band
        with place((hand * 2.5, -2.5, z), ry=hand * 0.15, rx=0.09):
            limb('drewno', (0, 0, 0), (0, 0, 8.9), 0.17, 0.15, 5)
            hull('braz_c', [(0.24, 0, 8.7), (-0.24, 0, 8.7), (0.42, 0, 9.5), (-0.42, 0, 9.5), (0, 0, 11.2), (0, 0.13, 9.5), (0, -0.13, 9.5)])
        with face((0, 1.7, z), math.pi, 0.05):       # the cloak down its back
            rel('ochra', [(-1.5, 0.3), (1.5, 0.3), (1.15, 7.0), (-1.15, 7.0)], 0.22)
            hourglass((0, 3.2), 0.72, 'braz', 0.34)
            chevrons('bazalt2', -1.35, 1.35, 2.0, 1.1, 0.9, 0.32)
        if state == 'whole':
            with place((0, 0.1, z + 11.6)):
                king_head(0.62, 'zar', 5, lite=True, m='bazalt2', m2='bazalt', beard=False)
        else:
            cyl('bazalt2', (0, 0.1, z + 11.1), 0.8, 0.7, 6, 0.55, (0.2, 0.1, 0))
        solid(0, -0.1, 2.9, 2.7, -0.3, z)
        solid(0, -0.3, 3.1, 1.9, z, 13.0)


# ---------------------------------------------------------------- the crag
def pillar(x, y, r, h, seed, m, sand=True):
    """A shoulder of the crag: stepped, split blocks of rock with slanting heads, sand lying on the ledges."""
    rr = random.Random(seed)
    n = 7
    a0 = rr.uniform(0, 6.28)
    z, rad = -1.0, r
    parts = 4 if h > 45 else 3 if h > 24 else 2
    tones = ['skala', 'skala2', 'skala3']
    t = tones.index(m)
    for p in range(parts):
        last = p == parts - 1
        z1 = h if last else h * (p + 1) / parts * rr.uniform(0.82, 1.12)
        r1 = rad * rr.uniform(0.84, 0.94) * (0.8 if last else 1.0)
        ks = [rr.uniform(0.72, 1.18) for _ in range(n)]
        ox, oy = rr.uniform(-0.16, 0.16) * r, rr.uniform(-0.16, 0.16) * r
        dip, da = (0.45 if last else 0.12) * r1, rr.uniform(0, 6.28)

        def ring(q, zz, tilt=0.0, lift=0.0):
            return [(x + ox + q * k * math.cos(a0 + i * math.tau / n), y + oy + q * k * math.sin(a0 + i * math.tau / n),
                     zz + lift + tilt * math.cos(a0 + i * math.tau / n - da)) for i, k in enumerate(ks)]
        hull(tones[(t + p) % 3], ring(rad, z) + ring(rad * 1.02, z + (z1 - z) * 0.55) + ring(r1, z1, dip))
        if sand and rr.random() < (0.85 if not last else 0.3):
            hull('piasek', ring(r1 * 0.94, z1 - 0.3, dip) + ring(r1 * 0.6, z1, dip * 0.6, 0.5))
        z, rad = z1 - 1.5, r1 * rr.uniform(0.86, 0.96)


CRAG = [  # x, y, r, height
    (-38, 33, 6.0, 25), (-43, 39, 6.0, 15), (-37, 42, 7.5, 42), (-42, 51, 7.0, 25), (-32, 53, 9.5, 58), (-33, 63, 7.0, 30),
    (-23, 42, 9.0, 64), (-17, 53, 12.0, 78), (-21, 65, 7.5, 44), (-8, 44, 9.5, 73), (-2, 55, 13.0, 92), (-8, 66, 7.5, 52),
    (8, 44, 9.5, 66), (13, 55, 11.5, 76), (7, 67, 7.0, 42), (21, 42, 9.0, 55), (25, 53, 11.0, 60), (21, 64, 8.0, 46), (32, 41, 7.5, 40),
    (35, 53, 8.0, 45), (32, 64, 6.5, 24), (38, 34, 6.0, 21), (43, 41, 6.0, 12), (42, 50, 6.5, 22)]


def crag():
    global G
    G = 'turnia'
    for i, (x, y, r, h) in enumerate(CRAG):
        pillar(x, y, r, h, 300 + i, ('skala', 'skala2', 'skala3')[(i * 5 + i // 3) % 3])
        solid_cyl(x, y, r * 0.95, -1.0, h * 0.9)
    for i, (x, y, s) in enumerate(((-45, 34, 2.2), (-47, 46, 2.8), (47, 47, 2.4), (45, 34, 1.7), (-26, 70, 2.6), (14, 71, 2.8), (37, 66, 2.2))):
        rock('skala2' if i % 2 else 'skala', (x, y, s * 0.3), (s * 1.2, s, s * 0.9), 940 + i, 11)
        solid_cyl(x, y, s, -0.5, s * 0.9)


# ---------------------------------------------------------------- the great tomb's front
POD = 3.0                  # the podium's top
FY = 26.0                  # the front's foot (y), leaning back
LEAN = 0.07


def gallery(x0, x1, z0, z1, n, y=0.0, depth=2.2):
    """A row of dark openings between pillars."""
    relb('czern', x0, x1, z0, z1, 0.0, y + depth)
    w = (x1 - x0) / n
    for i in range(n + 1):
        x = x0 + w * i
        boxr('piaskowiec3', x - 0.42, x + 0.42, y + 0.1, y + depth, z0, z1)
        boxr('piaskowiec2', x - 0.62, x + 0.62, y - 0.12, y + depth, z1 - 0.7, z1)


def cornice(x0, x1, z, y=0.0, h=3.2, out=1.7, step=1.55, back=6.0):
    """The flared cornice over a carved roll: dark leaves on it, a slab with sand on top."""
    boxr('ochra', x0 - 0.12, x1 + 0.12, y - 0.3, y + 1.0, z, z + 0.8)
    hull('piaskowiec', [(x, yy, zz) for x in (x0, x1) for yy, zz in ((y - 0.1, z + 0.8), (y + back, z + 0.8), (y - out, z + h), (y + back, z + h))])
    n = round((x1 - x0) / step)
    w = (x1 - x0) / n
    t = (out - 0.1) / (h - 0.8)
    for i in range(n):
        x = x0 + w * (i + 0.5)
        hull('lazur' if i % 2 else 'rzezba', [(x + a, y - 0.1 - t * (zz - z - 0.8) - dd, zz) for a, zz in ((-0.38 * w, z + 1.0), (0.38 * w, z + 1.0), (0.38 * w, z + h - 0.5), (-0.38 * w, z + h - 0.5))
                                               for dd in (0.12, -0.2)])
    boxr('piaskowiec3', x0 - 0.3, x1 + 0.3, y - out - 0.3, y + back, z + h, z + h + 0.9)


def great_front():
    global G
    G = 'grobowiec'
    with place((0, FY, POD), rx=-LEAN):
        # the two wings: outer and inner piers, the painted niches behind the colossi, the galleries over them
        for sx in (-1, 1):
            def X(a, b):
                return min(sx * a, sx * b), max(sx * a, sx * b)
            a, b = X(29.0, 33.5)
            boxr('piaskowiec', a, b, 0, 9, -3, 31.5)
            a, b = X(10.0, 13.0)
            boxr('piaskowiec', a, b, 0, 9, -3, 31.5)
            a, b = X(13.0, 29.0)
            boxr('ochra', a, b, 4.2, 9, -3, 31.1)
            boxr('piaskowiec2', a, b, 1.2, 4.4, 29.6, 31.3)
            boxr('piaskowiec3', a, b, 0.0, 4.6, 30.6, 31.45)
            with face((sx * 21.0, 4.2, 0)):      # rays of blades behind the king's head
                for k in range(9):
                    an = (k - 4) * 0.36
                    for r0, r1, w, mm in ((7.0, 11.8, 0.55, 'braz' if k % 2 == 0 else 'lazur'),):
                        c, s_ = math.cos(an), math.sin(an)
                        rel(mm, [(s_ * r + c * q, 19.0 + c * r - s_ * q) for r, q in ((r0, -0.2), (r0, 0.2), (r1 - 1.2, w), (r1, 0), (r1 - 1.2, -w))][::-1], 0.25)
            # carved piers: walking bearers one over another
            for k in range(4):
                if sx > 0 and k == 3:
                    continue
                with face((sx * 31.25, 0, 1.0 + k * 7.4)):
                    relb('piaskowiec3', -1.95, 1.95, 0.0, 6.7, 0.1)
                    bearer(-0.3 * -sx, 0.4, 1.12, -sx, 'rzezba' if k % 2 else 'ochra', 0.22, -0.1)
            for k in range(6):
                with face((sx * 11.5, 0, 1.0 + k * 5.0)):
                    if k % 2 == 0:
                        rel('rzezba', [(-1.0, 0), (1.0, 0), (1.0, 3.2), (0, 4.4), (-1.0, 3.2)], 0.16)
                        (hourglass if k == 2 else blades)((0, 1.2), 0.75, 'piaskowiec3', 0.3)
                    else:
                        chevrons('rzezba', -1.1, 1.1, 4.0, 1.4, 2.2, 0.16)
                        chevrons('ochra', -1.1, 1.1, 2.6, 1.4, 2.2, 0.16)
            # over the niche: the gallery, and the cornice (the east wing has lost its corner)
            hi = 33.5 if sx < 0 else 24.0
            a, b = X(10.0, hi)
            boxr('piaskowiec2', a, b, 0, 9, 31.5, 33.0)
            boxr('piaskowiec', a, b, 2.6, 9, 33.0, 38.0)
            boxr('piaskowiec', a, b, 0, 9, 38.0, 39.6)
            a, b = X(11.4, hi - 1.6)
            gallery(a, b, 33.0, 38.0, 7 if sx < 0 else 4)
            a, b = X(hi - 1.7, hi)
            boxr('piaskowiec', a, b, 0, 3, 33.0, 38.0)
            a, b = X(10.0, hi)
            chevrons('rzezba', a, b, 32.8, 1.0, 1.4, 0.12)
            cornice(a, b, 39.6)
        broken('piaskowiec', 24.0, 33.5, 0.2, 9, 31.5, 32.0, 38.9, 77, 5)
        broken('piaskowiec2', 24.0, 27.4, 0.9, 8, 38.0, 39.2, 42.0, 78, 2)
        # the middle: the stepped doorway
        for k, (w, y0, h, m) in enumerate(((7.4, -3.0, 19.2, 'piaskowiec'), (6.2, -1.6, 18.0, 'piaskowiec2'), (5.0, -0.2, 16.8, 'ochra'), (4.0, 1.2, 15.6, 'piaskowiec3'))):
            wo = (10.4, 7.4, 6.2, 5.0)[k]
            for sx in (-1, 1):
                boxr(m, min(sx * w, sx * wo), max(sx * w, sx * wo), y0, 9, -3, h if k else 46.0)
            boxr(m, -w, w, y0, 9, h, 20.6 if k == 0 else (19.2, 18.0, 16.8)[k - 1])
        boxr('piaskowiec', -7.4, 7.4, -1.6, 9, 20.6, 46.0)      # the sunk field of the mask
        boxr('ochra', -7.4, 7.4, -1.8, -1.55, 20.6, 42.0)
        boxr('piaskowiec3', -8.4, 8.4, -3.9, -1.0, 19.4, 21.0)  # its sill
        chevrons('lazur', -8.2, 8.2, 20.8, 1.1, 1.37, 0.12, -3.9)
        boxr('piaskowiec', -7.4, 7.4, -3.0, 0, 42.0, 46.0)
        for sx in (-1, 1):      # the jambs' figures
            for k in range(3):
                with face((sx * 8.9, -3.0, 0.6 + k * 6.2)):
                    bearer(-0.15 * -sx, 0.2, 0.95, -sx, 'rzezba' if k != 1 else 'lazur', 0.22, 0.0, False)
            for k in range(4):
                with face((sx * 8.9, -3.0, 21.6 + k * 5.0)):
                    rel('rzezba', [(-0.9, 0), (0.9, 0), (0.9, 3.0), (0, 4.2), (-0.9, 3.0)], 0.16)
                    rel('piaskowiec3', [(-0.45, 0.4), (0.45, 0.4), (0.45, 2.7), (0, 3.4), (-0.45, 2.7)], 0.3)
        with face((0, -3.0, 43.0)):
            for k in range(-4, 5):
                rel('rzezba', [(k * 1.6 - 0.5, 0.2), (k * 1.6 + 0.5, 0.2), (k * 1.6 + 0.5, 1.8), (k * 1.6, 2.6), (k * 1.6 - 0.5, 1.8)], 0.15)
        cornice(-10.8, 10.8, 46.0, -3.0, 3.6, 2.0, 1.45, 11.0)
        boxr('piaskowiec2', -6.5, 6.5, -1.0, 6.0, 50.4, 52.4)
        # the king's mask over the door
        with place((0, -2.6, 22.6), rx=0.10):
            king_head(1.75, 'zar', 5)
        # the sealed door
        boxr('bazalt', -4.0, 4.0, 2.6, 4.0, -0.2, 15.6)
        with face((0, 2.6, 0)):
            relb('bazalt2', -3.6, -0.12, 0.6, 15.0, 0.25)
            relb('bazalt2', 0.12, 3.6, 0.6, 15.0, 0.25)
            for sx in (-1, 1):
                for z in (1.4, 4.6, 11.0, 13.6):
                    relb('braz', min(sx * 0.5, sx * 3.4), max(sx * 0.5, sx * 3.4), z, z + 0.55, 0.42)
            n = 12
            for r0, r1, mm, dd in ((2.75, 2.05, 'braz', 0.55), (1.75, 1.35, 'tur', 0.62)):
                for i in range(n):
                    a0, a1 = math.tau * (i + 0.04) / n, math.tau * (i + 0.96) / n
                    rel(mm, [(r * math.cos(a), 8.0 + r * math.sin(a)) for r, a in ((r1, a0), (r0, a0), (r0, a1), (r1, a1))], dd)
            blades((0, 7.35), 0.55, 'tur', 0.62)
        # splits in the old stone, sand on every ledge the wind reaches
        for pts, w, y in ((((-32.5, 31), (-31.6, 26), (-32.4, 21), (-31.8, 17), (-32.6, 12)), 0.17, 0.0), (((-9.4, 41), (-8.7, 36), (-9.6, 32), (-8.8, 27.5)), 0.15, -3.0),
                          (((32.8, 28), (31.0, 22), (32.2, 16), (30.2, 9), (31.2, 4)), 0.2, 0.0), (((10.9, 30.5), (12.3, 25), (11.0, 19), (12.2, 13), (11.6, 8)), 0.17, 0.0),
                          (((9.6, 21), (8.2, 15), (9.4, 10), (8.4, 5)), 0.17, -3.0), (((-19, 37.9), (-18.2, 39.6)), 0.15, 0.0)):
            crack([(a, b) for a, b in pts], w, y - 0.1 if abs(pts[0][0]) > 25 else y, 0.16)
        for x0, x1, z, y0, y1 in ((-32.5, -12.0, 43.6, -1.6, 5.0), (11.5, 22.5, 43.6, -1.4, 5.0), (-10.2, 3.0, 50.4, -4.8, 6.5)):
            drift([(x, y, z) for x in (x0, x1) for y in (y0, y1)], [(x0 + 3, y1 - 1.5, z + 1.6), (x1 - 4, y1 - 2.2, z + 1.2), ((x0 + x1) / 2, y0 + 2.4, z + 0.9)])
        for sx in (-1, 1):
            with face((sx * 33.5, 4.5, 0), sx * math.pi / 2):
                masonry(-4.0, 4.0, 0, 30, 16, 150 + sx, h=2.0)
            with face((sx * 10.4, 1.0, 0), sx * math.pi / 2):
                masonry(-3.8, -0.8, 20, 45, 7, 153 + sx, h=2.0)
    # the podium: a carved base, stairs let into it between cheeks
    boxr('piaskowiec2', -34, -9.8, 16.5, 32, -0.5, 2.2)
    boxr('piaskowiec2', 9.8, 34, 16.5, 32, -0.5, 2.2)
    boxr('piaskowiec2', -9.8, 9.8, 19.0, 32, -0.5, 2.2)
    for sx in (-1, 1):
        boxr('piaskowiec3', min(sx * 9.4, sx * 34.4), max(sx * 9.4, sx * 34.4), 16.1, 28, 2.2, POD)
        with face((sx * 21.9, 16.5, 0)):
            chevrons('rzezba', -11.8, 11.8, 2.1, 1.5, 1.7, 0.14)
        boxr('piaskowiec', min(sx * 8.0, sx * 10.2), max(sx * 8.0, sx * 10.2), 14.4, 18.4, -0.5, 3.6)
        boxr('piaskowiec3', min(sx * 7.8, sx * 10.4), max(sx * 7.8, sx * 10.4), 14.2, 18.6, 3.6, 4.2)
        with face((sx * 9.1, 14.4, 0)):
            firebowl((0, 1.0), 0.85, 'braz', 0.2)
        brazier((sx * 9.1, 16.4, 4.2), 1.8, 0.95, 400)
        solid(sx * 9.1, 16.4, 1.3, 2.2, -0.5, 4.2)
    boxr('piaskowiec3', -9.4, 9.4, 19.4, 28, 2.2, POD)
    for i in range(6):
        boxr('piaskowiec3' if i % 2 else 'piaskowiec2', -8.0, 8.0, 14.6 + i * 0.8, 19.6, -0.3, 0.5 * (i + 1))
    solid(-22, 24.0, 12.2, 7.6, -0.5, POD)
    solid(22, 24.0, 12.2, 7.6, -0.5, POD)
    solid(0, 25.6, 9.9, 6.0, -0.5, POD)
    solid(0, 17.1, 8.0, 2.6, 0.1, POD, 0.0, 'ramp')
    solid(0, 32.0, 33.5, 3.0, 0, 44.0)
    for sx in (-1, 1):
        solid(sx * 31.2, 28.5, 2.3, 3.5, 0, 40.0)
        solid(sx * 11.5, 28.5, 1.6, 3.5, 0, 40.0)
        solid(sx * 7.6, 28.0, 2.9, 5.0, 0, 44.0)
    solid(0, 30.0, 5.0, 1.4, 0, 44.0)
    # sand blown up against the podium's back corners, behind the thrones
    for sx in (-1, 1):
        drift([(sx * a, b, POD - 0.1) for a, b in ((28.6, 28.6), (34.0, 28.0), (33.8, 18.6), (30.4, 19.6), (29.2, 24.0))], [(sx * 32.6, 28.0, POD + 3.4), (sx * 33.2, 23.6, POD + 1.9), (sx * 30.4, 28.2, POD + 2.0)])
        drift([(sx * a, b, POD - 0.1) for a, b in ((10.4, 25.6), (13.4, 27.4), (13.2, 20.4), (11.0, 19.8))], [(sx * 12.0, 25.4, POD + 1.5)])
    G = 'kolosy'
    with place((-21.0, 27.6, POD)):
        seated_king(True)
    with place((21.0, 27.6, POD)):
        seated_king(False)
        with face((2.0, -2.35, 11.2)):
            crack([(1.2, 6.6), (0.3, 4.6), (1.4, 3.0), (0.6, 1.2)], 0.16, 0.0, 0.3)
    for sx in (-1, 1):      # sand in the kings' laps
        drift([(-sx * 21.0 + a, b, POD + 11.7) for a, b in ((-1.9, 25.4), (1.9, 25.4), (1.6, 20.0), (-1.6, 20.0))], [(-sx * 21.0, 25.2, POD + 13.4), (-sx * 21.0, 22.0, POD + 12.6)])
    # its head, fallen to the podium's foot and half sunk
    with place((30.6, 8.6, -0.2), rz=-0.7, rx=-0.42, ry=-0.5):
        king_head(1.45, 'czern', 3)
    solid_cyl(31.0, 9.6, 3.4, -0.5, 5.6)
    # what fell from the east wing's corner
    rr = random.Random(41)
    G = 'gruz'
    for k, (x, y, z) in enumerate(((31.5, 19.5, 3.4), (28.6, 17.9, 3.6), (33.0, 22.4, 3.8), (36.4, 17.0, 0.6), (37.4, 21.0, 0.9), (39.4, 16.4, 0.4), (35.0, 13.8, 0.5), (39.0, 24.5, 0.8))):
        s = rr.uniform(1.4, 2.6)
        box(('piaskowiec', 'piaskowiec2', 'piaskowiec3')[k % 3], (x, y, z), (s * 1.3, s, s * 0.8), (rr.uniform(-0.4, 0.4), rr.uniform(-0.4, 0.4), rr.uniform(0, 3)))
        solid(x, y, s * 0.55, s * 0.5, z - 1.0, z + s * 0.4)


# ---------------------------------------------------------------- the way in: pylons, paving, sentinels
FL = 0.3                   # every floor's top
AVX = 10.0                 # the way's half width


def paving(x0, x1, y0, y1, nx, ny, seed, runner=None, skip=None):
    """A floor of big slabs over a dark bed: some sunk at a corner, some gone under the sand."""
    rr = random.Random(seed)
    boxr('szczelina', x0, x1, y0, y1, -0.6, 0.12)
    dx, dy = (x1 - x0) / nx, (y1 - y0) / ny
    for i in range(nx):
        for j in range(ny):
            a, b = x0 + i * dx, y0 + j * dy
            if skip and skip(a + dx / 2, b + dy / 2):
                continue
            k = rr.random()
            edge = i in (0, nx - 1)
            if edge and k < 0.16:
                continue
            m = runner if runner and i == nx // 2 else rr.choice(('plyta', 'plyta2', 'plyta3', 'plyta'))
            dz = [0, 0, 0, 0]
            if k > 0.72:
                dz[rr.randrange(4)] = rr.uniform(0.06, 0.13)
            slab5(m, a + 0.09, a + dx - 0.09, b + 0.09, b + dy - 0.09, -0.2, FL + rr.choice((0.0, 0.02, -0.03)), dz)


def pylon(sx, whole):
    """A battered gate tower at the way's mouth."""
    with place((sx * 16.6, -73.0, 0)):
        H = 17.0 if whole else 8.0
        w1 = 5.4 - 1.5 * H / 17
        d1 = 4.0 - 1.1 * H / 17
        boxr('piaskowiec2', -6.0, 6.0, -4.6, 4.6, -0.5, 1.4)
        hull('piaskowiec', [(a, b, 1.4) for a in (-5.4, 5.4) for b in (-4.0, 4.0)] + [(a, b, H) for a in (-w1, w1) for b in (-d1, d1)])
        lean = 1.1 / 15.6
        with face((0, -4.0, 1.4), 0, lean):
            if whole:
                relb('ochra', -3.0, 3.0, 1.2, 13.2, 0.12)
                bearer(-0.5 * -sx, 1.6, 1.0, -sx, 'piaskowiec3', 0.3, 0.0)
                blades((0, 8.6), 1.45, 'braz', 0.35)
                for z in (0.5, 13.6):
                    relb('rzezba', -4.0, 4.0, z, z + 0.45, 0.2)
            else:
                relb('ochra', -3.0, 3.0, 1.2, 5.0, 0.12)
                bearer(0.5, 1.4, 0.72, -sx, 'piaskowiec3', 0.3, 0.0)
                relb('rzezba', -4.4, 4.4, 0.5, 0.95, 0.2)
            for a, b in ((-4.6, -3.1), (3.1, 4.6)):
                masonry(a, b, 1.2, H - 4.4, 7 if whole else 3, 70 + int(a) + sx, 0.0, h=1.7)
        with face((sx * 5.4, 0, 1.4), sx * math.pi / 2, 1.5 / 15.6):
            masonry(-3.2, 3.2, 0.6, H - 4, 10 if whole else 4, 75 + sx, 0.0, h=1.7)
            relb('rzezba', -2.4, 2.4, 0.2, 0.6, 0.2)
        with face((0, 4.0, 1.4), math.pi, 1.1 / 15.6):
            masonry(-4.4, 4.4, 0.6, H - 4, 11 if whole else 5, 79 + sx, 0.0, h=1.7)
        with face((-sx * 5.4, 0, 1.4), -sx * math.pi / 2, 1.5 / 15.6):
            top = 13.0 if whole else 5.0
            relb('rzezba', -2.4, 2.4, 0.8, 1.2, 0.2)
            relb('lazur', -1.8, 1.8, 1.7, top - 0.3, 0.14)
            (firebowl if whole else hourglass)((0, 2.4), 1.0, 'braz', 0.3)
            if whole:
                blades((0, 8.0), 1.0, 'braz', 0.3)
        if whole:
            cornice(-w1, w1, H, -d1, 2.6, 1.0, 1.3, 2 * d1)
            solid(0, 0, 5.4, 4.0, -0.5, 20.0)
        else:
            broken('piaskowiec', -w1, w1, -d1, d1, H - 0.1, H + 0.3, H + 4.5, 12, 4, sx)
            for k, (x, y, s) in enumerate(((7.4, -1.5, 2.4), (8.2, 3.2, 1.8), (5.0, 6.4, 2.1), (9.8, 0.6, 1.4))):
                box('piaskowiec' if k % 2 else 'piaskowiec2', (sx * x, y, s * 0.25), (s * 1.4, s, s), (0.2, 0.3 * (k - 1.5), k * 1.1))
                solid(sx * x, y, s * 0.6, s * 0.5, -0.5, s * 0.7)
            solid(0, 0, 5.4, 4.0, -0.5, 9.5)
        solid(0, 0, 6.0, 4.6, -0.5, 1.4)


# x side, y, state
SENTINELS = [(-1, -59.0, 'whole'), (1, -59.0, 'whole'), (-1, -44.0, 'waist'), (1, -44.0, 'whole'), (-1, -29.0, 'whole'), (-1, -15.5, 'headless')]


def way_in():
    global G
    G = 'aleja'
    paving(-AVX, AVX, -76.6, -14.3, 5, 13, 11, 'bazalt2')
    solid(0, -45.45, AVX, 31.15, -0.6, FL - 0.04)
    G = 'pylony'
    pylon(-1, True)
    pylon(1, False)
    # low walls between the sentinels, broken, sand over their feet
    rr = random.Random(17)
    for sx in (-1, 1):
        for y0, y1 in (((-67.0, -62.5), (-55.5, -47.5), (-40.5, -32.5), (-25.5, -19.0)) if sx < 0 else ((-67.0, -62.5), (-55.5, -47.5))):
            n = max(1, round((y1 - y0) / 4))
            for i in range(n):
                a, b = y0 + (y1 - y0) * i / n, y0 + (y1 - y0) * (i + 1) / n
                if (sx, i, y0) in ((-1, 1, -40.5), (1, 1, -55.5)):      # (the coffins' places)
                    continue
                h = rr.choice((2.8, 2.8, 2.1))
                x0, x1 = sorted((sx * 12.6, sx * 14.4))
                boxr('piaskowiec' if i % 2 else 'piaskowiec2', x0, x1, a + 0.05, b - 0.05, -0.5, h)
                if h > 2.5:
                    boxr('piaskowiec3', x0 - 0.3, x1 + 0.3, a + 0.02, b - 0.02, h, h + 0.6)
                with face((sx * 12.6, (a + b) / 2, 0), -sx * math.pi / 2):
                    chevrons('rzezba', -(b - a) / 2 + 0.2, (b - a) / 2 - 0.2, h - 0.2, 1.3, 1.25, 0.12)
                solid(sx * 13.5, (a + b) / 2, 1.0, (b - a) / 2, -0.5, h + 0.5)
    G = 'straznicy'
    for k, (sx, y, state) in enumerate(SENTINELS):
        with place((sx * 13.8, y, 0), rz=-sx * math.pi / 2):
            sentinel(state, 60 + k * 3, -sx)
    # what the broken ones have lost, off the way
    with place((-19.8, -43.0, 0.2), rz=0.5, rx=-1.2, ry=0.3):
        king_head(0.62, 'czern', 3, lite=True, m='bazalt2', m2='bazalt', beard=False)
    with place((-19.2, -49.2, 0.7), rz=2.2, rx=1.45):
        hull('bazalt', [(sx * a, y, zz) for sx in (-1, 1) for a, y, zz in ((1.5, -1.0, 0), (1.5, 1.3, 0), (2.5, -1.1, 3.4), (2.5, 1.4, 3.4), (1.2, -0.8, 4.2), (1.2, 1.0, 4.2))])
        for sx in (-1, 1):
            hull('bazalt2', [(sx * a, y, zz) for a, y, zz in ((1.9, -1.2, 4.1), (1.9, 1.4, 4.1), (3.3, -0.9, 3.2), (3.3, 1.1, 3.2), (3.2, -0.8, 2.1), (3.2, 1.0, 2.1), (2.0, -1.2, 2.2), (2.0, 1.4, 2.2))])
    solid(-19.4, -47.0, 2.4, 3.0, -0.5, 1.9, 0.5)
    with place((-19.6, -17.0, 0.3), rz=-0.9, rx=-1.0, ry=-0.5):
        king_head(0.62, 'czern', 4, lite=True, m='bazalt2', m2='bazalt', beard=False)
    solid_cyl(-19.6, -17.4, 1.5, -0.5, 2.2)


# ---------------------------------------------------------------- the forecourt and its colonnade
def column(x, y, h, seed=0, cap=True, z=FL, r=1.55):
    """A painted pillar: a drum base, a banded shaft, a spreading capital; a torn top where it has none."""
    rr = random.Random(900 + seed)
    cyl('piaskowiec2', (x, y, z - 0.4), r * 1.45, 1.2, 8, r * 1.35)
    zt = z + h
    if cap:
        cyl('piaskowiec', (x, y, z + 0.8), r, h - 3.4, 8, r * 0.84)
        cyl('ochra', (x, y, zt - 4.6), r * 0.98, 1.1, 8, r * 0.98)
        cyl('piaskowiec3', (x, y, zt - 2.7), r * 0.86, 2.0, 8, r * 1.5)
        cyl('lazur', (x, y, zt - 3.1), r * 0.98, 0.5, 8)
        boxr('piaskowiec2', x - r * 1.35, x + r * 1.35, y - r * 1.35, y + r * 1.35, zt - 0.7, zt)
    else:
        n = 8
        hull('piaskowiec', [(x + r * math.cos(math.tau * i / n), y + r * math.sin(math.tau * i / n), z + 0.8) for i in range(n)] +
             [(x + r * 0.9 * math.cos(math.tau * i / n), y + r * 0.9 * math.sin(math.tau * i / n), zt - rr.uniform(0, 2.2)) for i in range(n)])
    cyl('rzezba', (x, y, z + 2.0), r * 1.03, 0.5, 8)
    solid_cyl(x, y, r * 1.3, -0.4, zt)


def drum_row(x, y, rz, n, seed, r=1.45):
    """A fallen pillar: its drums in a row, sunk a little."""
    rr = random.Random(seed)
    with place((x, y, 0), rz=rz):
        p = 0.0
        for i in range(n):
            L = rr.uniform(2.4, 3.6)
            cyl('piaskowiec' if i % 2 else 'piaskowiec3', (p, rr.uniform(-0.4, 0.4), r * 0.62), r, L, 8, r * 0.95, (0, math.pi / 2, rr.uniform(-0.16, 0.16)))
            p += L + rr.uniform(0.2, 0.9)
        solid(p / 2, 0, p / 2, r * 0.95, -0.4, r * 1.55)


def forecourt():
    global G
    G = 'dziedziniec'
    paving(-25.0, 25.0, -14.0, 14.3, 10, 6, 21, None, lambda x, y: math.hypot(x, y) < 8.0)
    solid(0, 0.15, 25.0, 14.15, -0.6, FL - 0.04)
    # the seal: rings of basalt and pale stone, the fan of blades in gold
    zi = FL + 0.07
    cyl('szczelina', (0, 0, -0.2), 10.2, FL + 0.22, 20)
    for i in range(20):
        if i in (3, 12):
            continue
        a0, a1 = math.tau * (i + 0.05) / 20, math.tau * (i + 0.95) / 20
        wedge_ring('bazalt2' if i % 2 else 'bazalt', 8.0, 10.1, a0, a1, 0.0, zi, 0.05 * (i % 3 == 0))
    for i in range(14):
        a0, a1 = math.tau * (i + 0.05) / 14, math.tau * (i + 0.95) / 14
        wedge_ring('piaskowiec3' if i % 2 else 'plyta3', 5.4, 7.75, a0, a1, 0.0, zi)
    cyl('bazalt', (0, 0, 0.0), 5.15, zi, 14)
    with place((0, -2.6, zi), rx=-math.pi / 2):
        blades((0, 0), 2.1, 'braz', 0.06)
    G = 'kolumny'
    for sx in (-1, 1):
        for y in (3.5, 11.0):
            column(sx * 21.5, y, 15.0, int(y) + sx)
        # the lintel over the standing pair, dark tongues on it
        with place((sx * 21.5, 7.25, FL + 15.0)):
            boxr('piaskowiec', -2.0, 2.0, -6.2, 6.2, 0, 2.3)
            boxr('piaskowiec3', -2.4, 2.4, -6.5, 6.5 if sx < 0 else 4.2, 2.3, 3.1)
            for s2 in (-1, 1):
                with face((s2 * 2.0, 0, 0), s2 * math.pi / 2):
                    chevrons('rzezba', -5.9, 5.9, 2.1, 1.4, 1.45, 0.12)
            with face((0, -6.2, 0)):
                coil((0, 0.35), 0.6, 'braz', 0.2)
    column(-21.5, -4.0, 9.5, 3, False)
    column(-21.5, -11.5, 6.0, 4, False)
    drum_row(-25.5, -7.0, 2.75, 4, 31)
    column(21.5, -4.0, 5.0, 5, False)
    # (nothing east of the forecourt's south corner: the wide way on to the Elite's ring)
    for x, y in ((-17.5, -11.2), (-17.5, 9.5), (17.5, 9.5)):
        brazier((x, y, FL), 3.4, 1.05)


# ---------------------------------------------------------------- the Elite's ring
EX, EY = 46.5, -20.3


def stele(h, seed, whole=True, w=2.5):
    """A tall painted stone of the ring; local: its face -Y, towards the ring's middle."""
    boxr('piaskowiec2', -w - 0.5, w + 0.5, -1.5, 1.7, -0.5, 1.2)
    t = 0.86
    hull('piaskowiec', [(sx * w, y, 1.2) for sx in (-1, 1) for y in (-1.0, 1.2)] + [(sx * w * t, y, h) for sx in (-1, 1) for y in (-0.8, 1.0)])
    lean = 0.2 / (h - 1.2)
    with face((0, -1.0, 1.2), 0, lean):
        relb('ochra' if seed % 2 else 'lazur', -w * 0.72, w * 0.72, 0.7, h - 2.6, 0.12)
        bearer(0.1, 1.0, 1.0, 1 if seed % 3 else -1, 'piaskowiec3', 0.28, 0.0, False)
        if h > 11:
            (hourglass, coil, firebowl)[seed % 3]((0, 7.4), 0.95, 'braz', 0.3)
    with face((0, -1.0, 1.2), 0, lean):
        crack([(-w * 0.62, h - 1.4), (-w * 0.3, h - 2.7), (-w * 0.55, h - 3.9), (-w * 0.2, h - 5.0)], 0.12, 0.0, 0.17)
    if whole:
        boxr('piaskowiec3', -w - 0.1, w + 0.1, -1.3, 1.4, h, h + 1.0)
        for sx in (-1, 0, 1):
            hull('piaskowiec2', [(sx * w * 0.62 + a, y, h + 1.0) for a in (-0.7, 0.7) for y in (-0.7, 0.8)] + [(sx * w * 0.62, 0, h + (3.4 if sx == 0 else 2.6))])
    else:
        snapped('piaskowiec', -w * t, w * t, -0.8, 1.0, h - 0.1, h + 0.1, h + 1.9, seed)
    with face((0, 1.2, 1.2), math.pi, lean):
        chevrons('rzezba', -w * 0.8, w * 0.8, h - 2.4, 1.5, 1.3, 0.14)
        relb('ochra', -w * 0.85, w * 0.85, 0.8, 1.6, 0.14)
        relb('rzezba', -w * 0.62, w * 0.62, 2.6, h - 5.0, 0.1)
    solid(0, 0.1, w + 0.2, 1.3, -0.5, h + 1.0)


def elite_ring():
    global G
    G = 'krag'
    with place((EX, EY, 0)):
        cyl('szczelina', (0, 0, -0.4), 16.2, 0.52, 24)
        cyl('bazalt', (0, 0, 0.0), 4.3, FL + 0.03, 12)
        with place((0, 0, FL + 0.03), rz=-math.pi / 2):
            with place((0, -2.1, 0), rx=-math.pi / 2):
                coil((0, 0.6), 1.75, 'braz', 0.05)
        rr = random.Random(33)
        for r0, r1, n, ms in ((4.5, 8.4, 12, ('plyta3', 'plyta')), (8.6, 12.4, 18, ('plyta2', 'plyta')), (12.6, 16.1, 24, ('bazalt2', 'plyta3'))):
            for i in range(n):
                if r0 > 8 and rr.random() < 0.07:
                    continue
                g = 0.09 / r1
                a0, a1 = math.tau * i / n + g, math.tau * (i + 1) / n - g
                wedge_ring(ms[i % 2], r0, r1, a0, a1, 0.0, FL + rr.choice((0, 0.02, -0.03)), rr.choice((0, 0, 0, 0.1)))
        solid_cyl(0, 0, 16.0, -0.5, FL - 0.04)
        for k, (deg, h, whole) in enumerate(((112, 12.5, True), (84, 13.5, True), (56, 7.0, False), (-56, 13.5, True), (-84, 9.0, False), (-112, 12.5, True))):
            a = math.radians(deg)
            with place((20.0 * math.cos(a), 20.0 * math.sin(a), 0), rz=a - math.pi / 2):
                stele(h, k + 3, whole)
        for deg in (131, 34, -34, -131):
            a = math.radians(deg)
            brazier((18.7 * math.cos(a), 18.7 * math.sin(a), 0.0), 3.6, 1.15, 460)
    # the third king in the sand up to the chest, looking down on the ring
    G = 'krol'
    with place((71.5, EY, -9.6), rz=-math.pi / 2 - 0.06, rx=0.06, ry=-0.05):
        with scaled(1.62):
            torso(left=False, right=False)
            with place((0, -0.1, 10.3), rz=0.0, rx=0.1), scaled(1.42):
                ruined_head()
            # its back: the painted collar goes round, a split down the spine
            hull('lazur', [(sx * a, y, z) for sx in (-1, 1) for a, y, z in ((3.4, 2.9, 6.4), (4.9, 2.6, 8.4), (2.2, 2.2, 9.75), (3.4, 1.8, 6.4), (4.9, 1.6, 8.5), (2.2, 1.2, 9.8))])
            hull('braz', [(sx * a, y, z) for sx in (-1, 1) for a, y, z in ((3.3, 3.0, 5.9), (3.5, 3.0, 6.45), (3.3, 2.0, 5.9), (3.5, 2.0, 6.45))])
    solid(71.5, EY, 4.0, 11.0, -0.5, 1.6)
    solid(71.0, EY, 3.4, 4.4, 0, 24.0)
    solid(71.5, EY, 3.6, 10.6, 1.6, 4.4)
    # sand: a little on the south shoulder, a whole drift up the north one to the headcloth
    drift([(70.0 + a, EY - b, 4.0) for a, b in ((-1.4, 5.0), (3.6, 5.0), (-1.2, 10.4), (3.2, 10.4))], [(71.2, EY - 6.0, 5.7), (71.4, EY - 8.6, 5.2)])
    drift([(x, EY + y, -0.3) for x, y in ((67.6, 5.5), (66.8, 10.0), (69.0, 15.0), (74.0, 17.0), (80.0, 13.5), (82.0, 7.0), (79.0, 1.5))],
          [(70.6, EY + 5.4, 8.0), (73.6, EY + 4.4, 10.6), (76.2, EY + 3.6, 8.4), (71.4, EY + 9.4, 6.6), (75.6, EY + 9.0, 6.4)])
    solid(74.4, EY + 8.0, 3.6, 5.0, -0.5, 4.4)
    # a blade of the crown fallen point up into the sand before it
    solid(68.4, EY - 13.0, 1.0, 0.8, -0.5, 4.4)
    with place((67.8, EY - 13.0, 0.4), rz=0.4, rx=0.12, ry=0.34):
        hull('braz', [(sx * w, y, z) for sx in (-1, 1) for w, y, z in ((0.78, -0.6, -1.6), (0.78, 0.6, -1.2), (0.82, -0.5, 3.6), (0.82, 0.5, 3.6))] + [(0, 0, 5.8)])


# ---------------------------------------------------------------- the three side tombs
def opened_tomb():
    """East: open, its door slabs thrown down, a cold light over the coffin inside. Local: front -Y at y 0."""
    H = 14.0
    for sx in (-1, 1):
        hull('piaskowiec', [(sx * a, y, z) for a, y, z in ((3.0, 0, 0), (9.6, 0, 0), (3.0, 14, 0), (9.6, 14, 0), (3.0, 0.8, H), (8.8, 0.8, H), (3.0, 13.2, H), (8.8, 13.2, H))])
        with face((sx * 6.3, 0, 0), 0, 0.8 / H):
            relb('ochra', -2.2, 2.2, 1.6, 11.0, 0.12)
            bearer(-0.3 * -sx, 2.0, 1.25, -sx, 'piaskowiec3', 0.3)
            relb('rzezba', -3.0, 3.0, 11.6, 12.1, 0.2)
        with face((sx * 9.6, 7, 0), sx * math.pi / 2, 0.8 / H):
            chevrons('rzezba', -6.0, 6.0, 11.6, 2.0, 2.0, 0.14)
            for k in range(3):
                relb('rzezba', -4.6 + k * 3.6, -2.6 + k * 3.6, 2.0, 8.0, 0.1)
            for k in range(4):
                masonry(-6.4 + k * 3.6, -4.8 + k * 3.6, 1.4, 9.0, 3, 130 + k + sx, 0.0)
        boxr('piaskowiec2', min(sx * 2.7, sx * 10.1), max(sx * 2.7, sx * 10.1), -0.6, 14.4, -0.5, 1.2)
        solid(sx * 6.3, 7.0, 3.3, 7.2, -0.5, 18.0)
        # painted pillars by the door
        hull('piaskowiec3', [(sx * a, y, z) for a in (2.7, 3.9) for y, z in ((-0.9, 0), (0.6, 0), (-0.4, 10.4), (0.9, 10.4))])
    boxr('piaskowiec2', -3.0, 3.0, 11.0, 14.0, -0.4, H)
    boxr('lazur', -3.0, 3.0, 10.7, 11.0, 0.2, 10.0)
    with face((0, 10.7, 0)):
        blades((0, 5.6), 1.2, 'braz', 0.2)
    boxr('piaskowiec', -3.0, 3.0, 0.9, 13.0, 10.0, H - 0.15)
    boxr('piaskowiec3', -4.4, 4.4, -1.0, 1.4, 10.0, 11.6)
    chevrons('lazur', -4.2, 4.2, 11.4, 1.1, 1.05, 0.12, -1.0)
    with place((0, 0.8, 0)):
        cornice(-9.0, 9.0, H, 0, 2.8, 1.2, 1.5, 12.6)
    hull('piaskowiec2', [(sx * a, y, z) for sx in (-1, 1) for a, y, z in ((5.6, 3.0, H + 3.6), (5.6, 11.6, H + 3.6), (4.6, 4.2, H + 7.0), (4.6, 10.6, H + 7.0))])
    with face((0, 3.0, H + 3.6), 0, 0.34):
        firebowl((0, 0.9), 0.85, 'braz', 0.25)
    # inside: the floor, the coffin with its lid pushed off
    boxr('plyta2', -3.0, 3.0, -0.4, 10.8, -0.4, FL)
    boxr('bazalt', -1.6, 1.6, 5.2, 9.8, FL, 2.0)
    boxr('tur', -1.1, 1.1, 5.7, 9.3, 1.95, 2.12)
    box('bazalt2', (1.5, 6.6, 1.5), (2.6, 4.6, 0.5), (0, 0.95, 0.12))
    solid(0, 7.4, 1.7, 2.4, 0, 2.6)
    solid(0, 12.4, 3.2, 1.6, -0.5, 18.0)
    solid(0, 5.0, 3.0, 5.6, -0.5, FL)
    p = XF @ Vector((0, 6.0, 5.0))
    LIGHTS.append(((round(p.x, 1), round(p.y, 1), round(p.z, 1)), 260, (0.42, 0.88, 1.0)))
    # the two leaves of the door: one down flat and broken, one leaning on the wall
    box('bazalt', (-1.2, -4.4, 0.3), (3.0, 5.0, 0.7), (0.05, 0.03, 0.35))
    box('bazalt', (0.9, -8.6, 0.2), (2.8, 2.6, 0.7), (-0.1, 0.08, 0.8))
    box('braz', (-1.2, -4.4, 0.62), (2.6, 0.5, 0.2), (0.05, 0.03, 0.35))
    box('bazalt', (5.7, -1.9, 4.2), (3.0, 0.7, 8.6), (-0.26, 0, 0.06))
    box('braz', (5.7, -2.3, 4.2), (2.6, 0.2, 0.5), (-0.26, 0, 0.06))
    solid(5.7, -1.4, 1.6, 1.4, -0.5, 8.0)
    solid(-1.2, -4.4, 1.5, 2.5, -0.5, 0.62, 0.35)


def fallen_tomb():
    """West: its roof and front caved in; the painted back wall stands in the open. Local: front -Y at y 0."""
    boxr('piaskowiec2', -11.0, 11.0, -0.8, 14.6, -0.5, 1.0)
    # what stands: the west wall, the back wall with its paintings, a torn front corner
    hull('piaskowiec', [(-10.4, y, 1.0) for y in (0, 14)] + [(-7.6, y, 1.0) for y in (0, 14)] + [(-9.8, y, 13.0) for y in (0.6, 13.6)] + [(-7.6, y, 13.0) for y in (0.6, 13.6)])
    boxr('piaskowiec', -7.6, 3.0, 11.6, 14.0, 1.0, 13.0)
    broken('piaskowiec', 3.0, 10.4, 11.6, 14.0, 1.0, 4.0, 11.0, 51, 4)
    with face((-2.3, 11.6, 1.0)):
        relb('ochra', -5.0, 5.0, 1.0, 10.6, 0.12)
        for k in range(3):
            bearer(-3.4 + k * 3.1, 1.4, 1.15, 1, ('piaskowiec3', 'lazur', 'piaskowiec3')[k], 0.3, 0.0, False)
        chevrons('rzezba', -5.0, 5.0, 10.4, 1.4, 1.4, 0.25)
        relb('braz', -5.0, 5.0, 10.8, 11.2, 0.25)
    boxr('piaskowiec3', -10.6, 1.0, 10.8, 14.6, 13.0, 14.0)
    boxr('piaskowiec3', -10.6, -7.0, 0.0, 10.8, 13.0, 14.0)
    broken('piaskowiec', -7.6, -4.0, 0.2, 2.6, 1.0, 5.0, 10.6, 52, 3)
    with face((-8.9, 0.0, 1.0), 0, 0.05):
        relb('ochra', -1.2, 1.2, 0.8, 9.6, 0.12)
        blades((0, 5.6), 0.85, 'braz', 0.3)
    broken('piaskowiec', 8.0, 10.4, 0.4, 11.6, 1.0, 2.0, 6.2, 53, 5, -1, 'y')
    with face((-3.0, 14.0, 1.0), math.pi):
        masonry(-5.6, 6.8, 0.5, 11.5, 14, 141)
    with face((-8.9, 0.0, 1.0), 0, 0.05):
        masonry(-1.4, 1.3, 9.8, 11.6, 2, 142)
    with face((-10.4, 7.0, 1.0), -math.pi / 2, 0.05):
        masonry(-6.4, 6.4, 0.5, 8.6, 13, 143)
        chevrons('rzezba', -6.0, 6.0, 11.0, 2.0, 2.0, 0.14)
    # the roof's slabs, slid down on the rubble; a pillar left standing under nothing
    box('piaskowiec2', (4.4, 7.4, 4.0), (5.4, 9.0, 1.3), (0.10, 0.62, 0.05))
    box('piaskowiec3', (-1.6, 6.6, 3.2), (5.2, 8.4, 1.2), (0.42, -0.24, 0.1))
    box('piaskowiec2', (2.4, 0.6, 1.8), (7.0, 3.0, 1.4), (0.35, 0.12, -0.25))
    column(-4.2, 6.4, 8.0, 14, False, 1.0, 1.1)
    rr = random.Random(57)
    for k in range(9):
        s = rr.uniform(1.0, 2.3)
        x, y = rr.uniform(-3, 11), rr.uniform(-6.5, -1.0)
        box(('piaskowiec', 'piaskowiec2', 'piaskowiec3')[k % 3], (x, y, s * 0.25), (s * 1.4, s, s * 0.9), (rr.uniform(-0.4, 0.4), rr.uniform(-0.4, 0.4), rr.uniform(0, 3)))
        solid(x, y, s * 0.55, s * 0.5, -0.5, s * 0.6)
    solid(-9.1, 7.0, 1.5, 7.2, -0.5, 14.0)
    solid(0, 12.8, 10.5, 1.4, -0.5, 13.0)
    solid(1.6, 6.0, 9.2, 6.6, -0.5, 3.4)
    solid(-5.6, 1.4, 1.8, 1.4, -0.5, 9.0)


def buried_tomb():
    """South-west: only the head of its front looks out of the dune. Local: front -Y at y 0, the ground at z 0."""
    with place((0, 0, -0.6), rx=-0.09, ry=0.05):
        for sx in (-1, 1):
            hull('piaskowiec', [(sx * a, y, z) for a, y, z in ((3.4, 0, -2), (9.6, 0, -2), (3.4, 14, -2), (9.6, 14, -2), (3.4, 0.4, 4.4), (9.2, 0.4, 4.4), (3.4, 13.6, 4.4), (9.2, 13.6, 4.4))])
            with face((sx * 6.4, 0.1, 0), 0, 0.06):
                relb('ochra', -2.4, 2.4, -0.5, 3.6, 0.14)
                (hourglass if sx < 0 else coil)((0, 1.0), 0.85, 'braz', 0.3)
        boxr('czern', -3.4, 3.4, 1.6, 13, -2, 2.2)
        boxr('piaskowiec3', -4.8, 4.8, -0.9, 2.0, 2.2, 4.0)
        chevrons('lazur', -4.6, 4.6, 3.8, 1.2, 1.15, 0.12, -0.9)
        boxr('piaskowiec', -9.2, 9.2, 0.6, 13.6, 4.0, 5.0)
        cornice(-9.6, 9.6, 4.6, 0.2, 2.8, 1.3, 1.6, 13.4)
        hull('piasek', [(-9.6, 13, 8.0), (-9.4, 5, 8.2), (9.5, 13, 8.0), (4.0, 3.5, 8.2), (0, 9, 9.8), (-5, 10, 9.6), (9.6, 8, 8.2)])
    solid(0, 6.6, 9.6, 7.0, -0.5, 7.4)
    # two of its pillars' heads beside the slot
    for x, y, t in ((-6.8, -5.4, 0.16), (6.4, -6.2, -0.22)):
        cyl('piaskowiec3', (x, y, -0.6), 1.2, 2.2, 8, 2.1, (t, t * 0.6, 0.2))
        box('piaskowiec2', (x + t * 1.4, y - t * 2.2, 1.95), (3.8, 3.8, 0.8), (t, t * 0.6, 0.2))
        solid(x, y, 1.9, 1.9, -0.5, 2.2)


def side_tombs():
    global G
    G = 'grobowiec_w'
    with place((58.0, 11.5, 0), rz=-0.10), scaled(1.12):
        opened_tomb()
    G = 'grobowiec_z'
    with place((-55.5, 15.0, 0), rz=0.32), scaled(1.22):
        fallen_tomb()
    G = 'grobowiec_pd'
    with place((-45.0, -52.0, 0), rz=0.72):
        buried_tomb()


# ---------------------------------------------------------------- obelisks, urns, the robbers' dig, stones
def obelisk(c, h, w, rz=0.0, rx=0.0, ry=0.0, seed=0, z0=0.0, tip=True):
    """A basalt needle with gilded cap and a column of carved signs on two faces; sunk 2 studs."""
    with place(c, rz=rz, rx=rx, ry=ry):
        hull('bazalt', [(sx * w / 2, sy * w / 2, -2.0) for sx in (-1, 1) for sy in (-1, 1)] + [(sx * w * 0.36, sy * w * 0.36, h) for sx in (-1, 1) for sy in (-1, 1)])
        if tip:
            hull('braz', [(sx * w * 0.36, sy * w * 0.36, h) for sx in (-1, 1) for sy in (-1, 1)] + [(0, 0, h + w * 0.95)])
        t = w * 0.14 / (h + 2)
        for r_ in (0, math.pi / 2):
            with face((math.sin(r_) * w / 2 * 0.98, -math.cos(r_) * w / 2 * 0.98, -2.0), r_, t):
                n = int(h // 3.2)
                for k in range(n):
                    z = 3.2 + k * 3.1
                    q = 1 - 0.28 * z / (h + 2)
                    if (k + seed) % 3 == 0:
                        blades((0, z + 0.5), 0.42 * w * q / 1.3, 'braz', 0.12)
                    elif (k + seed) % 3 == 1:
                        for j in range(2):
                            relb('piaskowiec3', -w * 0.26 * q, w * 0.26 * q, z + 0.3 + j * 0.8, z + 0.65 + j * 0.8, 0.12)
                    else:
                        rel('piaskowiec3', [(-w * 0.24 * q, z + 0.3), (w * 0.24 * q, z + 0.3), (0, z + 1.9)], 0.12)


def obelisks():
    global G
    G = 'obeliski'
    obelisk((-37.0, -20.0, 0), 23.0, 3.4, 0.3, 0.05, -0.13, 1)
    solid(-37.4, -20.0, 1.9, 1.8, -0.5, 14.0, 0.3)
    obelisk((-66.0, -8.0, 0), 17.0, 3.0, -0.4, -0.12, 0.2, 2)
    solid(-65.2, -7.8, 2.0, 1.8, -0.5, 12.0)
    # one in three pieces on the ground
    obelisk((-30.0, -66.0, 0.6), 7.0, 3.0, 0.9, math.pi / 2 - 0.06, 0.0, 0)
    solid(-27.3, -68.2, 1.7, 4.8, -0.5, 1.9, 0.9)
    with place((-21.0, -72.0, 0.7), rz=1.3, rx=0.2):
        hull('bazalt', [(a, b, c) for a in (-1.2, 1.2) for b in (-1.8, 1.4) for c in (-1.1, 1.1)])
    solid(-21.0, -72.0, 1.4, 1.8, -0.5, 1.7, 1.3)


def shard(c, s, seed, m='dzban'):
    rr = random.Random(seed)
    hull(m, [(c[0] + rr.uniform(-s, s), c[1] + rr.uniform(-s, s), c[2] + rr.uniform(0, 0.12)) for _ in range(5)])


def urn(c, s=1.0, rot=(0, 0, 0), m='dzban', seed=0):
    M = mtx(c, rot)
    prof = [(0, 0.4), (0.9, 0.9), (1.7, 0.95), (2.5, 0.42), (2.9, 0.4), (3.1, 0.6)]
    n = 6
    ring = [[(r * s * math.cos(math.tau * (i + 0.5) / n), r * s * math.sin(math.tau * (i + 0.5) / n), z * s) for i in range(n)] for z, r in prof]
    hull(m, ring[0] + ring[1] + ring[2] + ring[3], M)
    hull('dzban2', ring[3] + ring[4] + ring[5], M)


def urns():
    global G
    G = 'urny'
    rr = random.Random(61)
    spots = [(-13.4, 20.4, POD, 1.1), (-12.6, 22.4, POD, 0.8), (12.9, 20.6, POD, 0.95), (48.4, 9.6, 0, 1.0), (47.0, 11.0, 0, 0.75), (66.4, 8.4, 0, 0.9),
             (-24.0, 12.6, 0.2, 1.0), (-26.4, 11.2, 0, 0.8), (-45.6, 12.0, 0, 1.0), (-36.5, -46.0, 0, 0.9), (-24.5, -58.0, 0, 1.0)]
    for k, (x, y, z, s) in enumerate(spots):
        lying = k % 4 == 3
        urn((x, y, z + (0.75 * s if lying else -0.12)), s, (math.pi / 2, 0, k * 1.3) if lying else (0.06 * (k % 3 - 1), 0.08, k), 'dzban' if k % 3 else 'dzban_c')
        for j in range(1):
            shard((x + rr.uniform(-2, 2), y - rr.uniform(1.0, 2.0), z + 0.02), 0.4 * s, 700 + k * 3 + j)


DIG = (38.0, -60.0)


def dig():
    global G
    G = 'wykop'
    with place((DIG[0], DIG[1], 0.0), rz=0.6):
        n = 12
        rr = random.Random(3)
        cyl('czern', (0, 0, 0.0), 3.5, 0.16, n)
        ring = lambda r, z, j: [(r * (1 + rr.uniform(-j, j)) * math.cos(math.tau * i / n), r * (1 + rr.uniform(-j, j)) * math.sin(math.tau * i / n), z + rr.uniform(-j, j) * 3) for i in range(n)]
        a, b, c = ring(3.3, 0.1, 0.0), ring(4.9, 1.3, 0.09), ring(7.6, -0.4, 0.06)
        for lo, hi, m in ((a, b, 'ziemia'), (b, c, 'ziemia2')):
            for i in range(n):
                j = (i + 1) % n
                poly(m, [lo[i], hi[i], hi[j]])
                poly(m, [lo[i], hi[j], lo[j]])
        boxr('piaskowiec2', -2.6, 2.6, 1.4, 3.6, -0.2, 1.1)     # the head of a grave's door they dug down to
        with face((0, 1.4, 0.2)):
            blades((0, 0.25), 0.3, 'braz', 0.12)
        blob('ziemia2', (7.4, 3.4, 0.2), (3.4, 2.5, 2.0), 11, 12)
        blob('ziemia', (4.8, 7.4, 0.1), (2.6, 2.0, 1.4), 12, 10)
        solid_cyl(7.4, 3.4, 2.6, -0.5, 1.8)
        apex = V(0.2, 0.0, 8.0)
        for k in range(3):
            an = math.pi / 2 + k * math.tau / 3 + 0.2
            limb('drewno', (5.9 * math.cos(an), 5.9 * math.sin(an), -0.2), apex + V(0.25 * math.cos(an), 0.25 * math.sin(an), 0.2), 0.22, 0.16, 5)
        beam('lina', (0.2, 0.0, 7.6), (0.2, 0.0, 2.9), 0.1)
        cyl('belki', (0.2, 0.0, 1.7), 0.65, 1.2, 7, 0.8)
        solid_cyl(0, 0, 5.4, -0.5, 1.2)
        with place((-5.4, -5.6, 0), rz=0.3):
            crate((0, 0, 1.15), 2.4)
            lantern((0, 0, 2.85), 0.85)
            crate((-2.4, 0.9, 0.85), 1.8, 0.7)
            solid(-1.0, 0.3, 2.4, 1.6, -0.3, 2.4)
        limb('drewno', (4.6, 7.2, 1.0), (5.3, 8.3, 4.6), 0.11, 0.1, 5)
        hull('metal', [(4.6 + dx, 7.2 + dy, 1.2 + dz) for dx, dy, dz in ((-0.45, 0.1, 0.0), (0.45, -0.1, 0.0), (-0.4, 0.15, -1.0), (0.4, -0.05, -1.0), (0, 0.05, -1.4), (0, 0.2, -0.5))])
        urn((2.0, -7.6, 0), 0.8, m='dzban')
        urn((3.8, -7.0, 0), 0.7, m='dzban_c')
        with place((10.2, -3.0, 0.0), rz=0.6):
            box('bazalt2', (0, 0, 0.5), (2.8, 6.2, 0.9), (0.0, 0.1, 0.0))
            box('braz', (0, -1.2, 0.98), (2.4, 0.5, 0.12), (0.0, 0.1, 0.0))
            solid(0, 0, 1.4, 3.1, -0.3, 1.0)


COFFIN = [(1.3, 0.7), (2.05, 5.9), (1.5, 7.7), (0.8, 8.5)]        # half width at height


def wrapped(lean=0.0, arms=(None, None), nod=0.12):
    """One of the buried, whole in its linen: a dark-banded shroud, a bowed head, two cold sparks for eyes. `arms`: where
    the hands are (None: under the linen)."""
    with place((0, 0.1, 0.8), rx=lean):
        hull('plotno', [(sx * a, y, z) for sx in (-1, 1) for a, y, z in ((0.55, -0.4, 0), (0.55, 0.4, 0), (0.95, -0.55, 2.6), (0.9, 0.5, 2.6), (1.25, -0.5, 4.4), (1.25, 0.5, 4.4), (0.5, -0.35, 5.1), (0.5, 0.35, 5.1))])
        for k, (z, w, t) in enumerate(((0.75, 0.74, 0.16), (1.75, 0.9, -0.14), (2.75, 1.05, 0.15), (3.75, 1.2, -0.13))):
            box('plotno2', (0, -0.03, z), (2 * w, 1.2, 0.24), (0, t, 0))
        with place((0, -0.05, 5.0), rx=nod):
            hull('plotno', [(sx * a, y, z) for sx in (-1, 1) for a, y, z in ((0.34, -0.5, 0.0), (0.34, 0.35, 0.0), (0.58, -0.55, 0.8), (0.58, 0.5, 0.8), (0.4, -0.35, 1.5), (0.4, 0.35, 1.5))])
            box('plotno2', (0, -0.02, 1.12), (1.2, 1.16, 0.2), (0, 0.16, 0))
            box('plotno2', (0, -0.05, 0.22), (0.92, 1.08, 0.2), (0, -0.14, 0))
            box('czern', (0, -0.52, 0.72), (0.94, 0.16, 0.34))
            for sx in (-1, 1):
                box('tur', (sx * 0.24, -0.6, 0.72), (0.2, 0.1, 0.14))
        for sx, hand in zip((-1, 1), arms):
            if hand:
                h = V(*hand)
                limb('plotno', (sx * 1.1, -0.1, 4.3), tuple(h), 0.36, 0.25, 5)
                box('plotno2', tuple(h * 0.85 + V(sx * 1.1, -0.1, 4.3) * 0.15), (0.62, 0.62, 0.24), (0.5, 0.2 * sx, 0))
                box('plotno', tuple(h), (0.5, 0.62, 0.4), (0.2, 0, 0.2))
                hull('plotno', [(h.x + a, h.y + b, h.z + c) for a in (-0.13, 0.13) for b, c in ((-0.05, 0.0), (0.06, 0.0), (-0.12, -1.9), (0.0, -2.1))])   # a loose end


def coffin_lid(sign):
    """The lid lying on its back edge: local as the coffin, its painted side -Y, the foot at z 0."""
    pts = [(sx * w * 1.04, z - 0.7) for sx in (-1, 1) for w, z in COFFIN]
    hull('bazalt', [(x, y, z) for x, z in pts for y in (0.0, 0.5)])
    ring_ = [(w * 0.72, 0.35 + (z - 0.7) * 0.92) for w, z in COFFIN]
    with face((0, 0, 0)):
        rel('ochra', [(-ring_[0][0], ring_[0][1]), *ring_, *[(-x, z) for x, z in ring_[:0:-1]]], 0.1)
        sign((0, 3.4), 0.85, 'braz', 0.22)
        relb('braz', -0.95, 0.95, 1.6, 1.85, 0.2)


def coffin(kind):
    """An upright coffin of the court, opened from the inside; local: facing -Y on the ground, 8.5 studs high.
    'hold': its dead stands in it, a hand on the rim; 'step': it leans out with both arms before it; 'peer': the lid pushed
    half aside, the hand on its edge."""
    boxr('piaskowiec2', -2.4, 2.4, -1.5, 1.5, -0.5, 0.75)
    line = [(-w, z) for w, z in COFFIN] + [(w, z) for w, z in COFFIN[::-1]]
    hull('bazalt', [(x, y, z) for x, z in line for y in (0.8, 1.25)])
    n = len(line)
    for i in range(n):
        (x0, z0), (x1, z1) = line[i], line[(i + 1) % n]
        k = 0.8
        q = [(x0, z0), (x1, z1), (x1 * k, 4.4 + (z1 - 4.4) * 0.92), (x0 * k, 4.4 + (z0 - 4.4) * 0.92)]
        hull('bazalt2', [(x, y, z) for x, z in q for y in (-0.8, 0.9)])
    with face((0, 0.8, 0)):
        rel('lazur', [(x * 0.86, 4.4 + (z - 4.4) * 0.95) for x, z in line], 0.08)
        for k in range(3):
            rel('braz', [(-0.12 + (k - 1) * 0.5, 6.9), (0.12 + (k - 1) * 0.5, 6.9), ((k - 1) * 0.6, 7.7)], 0.16)
    if kind == 'hold':
        wrapped(0.03, (None, (1.75, -1.0, 3.0)))
        with place((-4.6, 0.3, 0.15), rx=-0.12, ry=0.10):
            coffin_lid(hourglass)
    elif kind == 'step':
        wrapped(0.26, ((-0.75, -2.3, 3.5), (1.0, -2.0, 2.5)), -0.08)
    else:
        wrapped(0.05, (None, (1.35, -1.25, 3.7)), 0.16)
        with place((-1.35, -1.32, 0.72), ry=-0.10, rz=0.06):
            coffin_lid(coil)
    solid(0, 0, 2.3, 1.5, -0.5, 8.6)


def coffins():
    """Three of the court's dead have opened their graves: two in the way's walls, one on the forecourt by the stairs."""
    global G
    G = 'trumny'
    with place((-13.4, -33.9, 0), rz=math.pi / 2):
        coffin('peer')
    with place((14.0, -49.15, 0), rz=-math.pi / 2):
        coffin('step')
    with place((11.6, -53.7, 0.05), rz=-math.pi / 2, rx=-0.17):       # its lid set against the wall
        coffin_lid(firebowl)
        solid(0, 0.3, 1.9, 0.5, -0.4, 7.4)
    with place((-13.9, 14.9, 0.1), rz=0.12):
        coffin('hold')


def stones():
    """Blocks lying about, few and by what they fell from; thin sand over the pavings' edges."""
    global G
    G = 'gruz'
    rr = random.Random(91)
    for k, (x, y) in enumerate(((-30.5, 4.0), (-29.0, -2.5), (-41.0, 7.5), (26.8, -44.0), (29.6, -46.5), (-23.5, -35.5), (-58.0, -30.0), (-61.0, -33.0), (62.0, -44.5), (-68.0, 4.0), (20.0, -78.5), (-26.5, -14.5))):
        s = rr.uniform(1.2, 2.4)
        if k % 4 == 3:
            rock('skala2', (x, y, s * 0.2), (s * 1.1, s, s * 0.8), 950 + k, 9)
        else:
            box(('piaskowiec', 'piaskowiec2', 'piaskowiec3')[k % 3], (x, y, s * 0.2), (s * 1.4, s, s * 0.9), (rr.uniform(-0.35, 0.35), rr.uniform(-0.35, 0.35), rr.uniform(0, 3)))
        solid(x, y, s * 0.6, s * 0.5, -0.5, s * 0.6)
    G = 'piasek'
    for k, (x, y, L, W, rz) in enumerate(((-9.4, -66.0, 5.5, 2.2, 1.4), (9.2, -52.0, 6.5, 2.4, 1.7), (-9.6, -36.5, 5.0, 1.9, 1.6), (9.6, -30.0, 7.0, 2.6, 1.5), (-24.0, -10.5, 5.0, 2.8, 0.8),
                                          (23.5, -10.0, 6.0, 3.4, -0.5), (24.0, 13.0, 4.0, 2.4, 0.4), (-22.5, 14.0, 6.0, 2.0, 0.1), (57.5, -9.8, 5.0, 2.2, -0.8), (57.8, -31.0, 5.5, 2.4, 0.8),
                                          (34.0, -31.5, 4.6, 2.0, -0.8), (3.0, 14.6, 5.0, 1.3, 0.05), (-14.0, -13.6, 5.5, 1.6, 0.0))):
        # flat tongues of sand, their rims under the paving's top
        n = 9
        q = random.Random(800 + k)
        rim = [(L * math.cos(math.tau * i / n) * q.uniform(0.85, 1.1), W * math.sin(math.tau * i / n) * q.uniform(0.85, 1.1), -0.3) for i in range(n)]
        hull('piasek', [(a, b, FL - 0.25) for a, b, _ in rim] + [(a * 0.55, b * 0.55, FL + 0.28) for a, b, _ in rim] + [(0, 0, FL + 0.36)], mtx((x, y, 0), (0, 0, rz)))


def build_scene():
    way_in()
    forecourt()
    elite_ring()
    crag()
    great_front()
    side_tombs()
    obelisks()
    urns()
    dig()
    coffins()
    stones()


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
    org = Vector(((min(xs) + max(xs)) / 2, (min(ys) + max(ys)) / 2, min(zs))) 
    bmesh.ops.translate(out, verts=out.verts, vec=-org)
    name = PREFIX + g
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


def main():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    build_scene()
    sys.path.insert(0, os.path.join(HERE, '..'))
    from zbedne import cull
    print('CULLED', cull([b for g in BM.values() for b in g.values()], lambda x, y: 0.0))
    sc = bpy.context.scene
    model = bpy.data.collections.new('grobowce_pustyni')
    sc.collection.children.link(model)
    objs = []
    for g in sorted(BM):
        o = build_group(g, BM[g], model)
        objs.append(o)
        print('  %-22s %6d tris  %d mats' % (o.name, tris([o]), len(o.data.materials)))
    BM.clear()
    ref = marker(model)
    bpy.context.view_layer.update()
    vs = [(o.matrix_world @ v.co) for o in objs for v in o.data.vertices]
    print('TRIS', tris(objs), 'OBJECTS', len(objs), 'BBOX', [round(min(v[i] for v in vs), 1) for i in range(3)],
          [round(max(v[i] for v in vs), 1) for i in range(3)])
    print('LIGHTS', [p for p, _, _ in LIGHTS])
    for o in objs + [ref]:
        o.select_set(True)
    bpy.context.view_layer.objects.active = objs[0]
    glb = os.path.join(HERE, VER + '.glb')
    bpy.ops.export_scene.gltf(filepath=glb, use_selection=True, export_yup=True, export_apply=True,
                              export_format='GLB', export_materials='EXPORT')
    print('GLB', glb, os.path.getsize(glb))


main()
