"""Osada Kultystów v02 (swiat.osada-kultystow): the cult settlement round the Kurhan in Mroczny Bór (upland dark forest).

v02 (owner on v01: "very small, more little houses"): a real settlement of about 130 x 110 studs inside a palisade of
pointed stakes (front and sides) and a row of old standing stones behind the mound. The v01 heart is kept and moved
back: the big grassy burial mound (kurhan) with its stone-lined entrance cut and dark portal, the timber totem on its
crown, the ritual circle of eight carved stones with the altar, candle rings and green-violet braziers. Round it:
13 hooded huts in two lanes (west and east) and by the gate, a long meeting hall with a porch and smoke hoods, the cult
leader's taller hut with double horns, skull poles and its own fire, drying racks with herb bundles and pelts, a fenced
garden of strange glowing plants, fire pits, earth paths joining the gate, the lanes and two side exits, and an open
yard before the circle for monsters to roam.

The cult's marks are invented (no letters, no real religious signs, no crossing strokes, no T shapes): the
Eye-in-Spiral (an almond eye with a spiral pupil and three short rays), the Coil (a spiral with a wavy tail), the Arches
(three nested arches over a dot) and the Stream (a slow wave with dots beside it).

Units: 1 Blender unit = 1 stud. Origin = middle of the settlement at about ground level. Blender Z up, GLB Y up.
The gate and the front of everything face Blender -Y. One mesh per material, named kult_<material>; a 1-stud marker
cube `world_cult_village_01__ref` sits at the origin.

    /tmp/bpyenv/bin/python build.py [--ver v02] [--no-render] [--samples 24] [--shots 1234] [--threads 1]

Writes <ver>.glb and <ver>_1.png (approach through the gate), <ver>_2.png (3/4 game camera), <ver>_3.png (player eye
in the west lane, 5-stud figure), <ver>_4.png (plan from above, for the montage). Forest, far peaks and the figures
are render-only.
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
VER = arg('--ver', 'v02')
SAMPLES = int(arg('--samples', '24'))
RENDER = '--no-render' not in argv
MARKER = 'world_cult_village_01__ref'


def lin(h):
    h = h.lstrip('#')
    out = []
    for i in (0, 2, 4):
        c = int(h[i:i + 2], 16) / 255
        out.append(c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4)
    return out


# ---------------------------------------------------------------- palette (style C, cool dusk; Mroczny Bór)
PAL = {
    # ground
    'trawa': '#3F5A37', 'trawa2': '#36502F', 'trawa_k': '#56683A', 'mech': '#4E6A34', 'ziemia': '#4E4234',
    'ziemia2': '#3E352C', 'mrok': '#08080C',
    # stone
    'k_mid': '#6E7072', 'k_dark': '#4E5053', 'k_light': '#85878A', 'k_v': '#5C5866',
    # dark timber, thatch
    'belki': '#3A2A20', 'deski': '#4C392B', 'deski2': '#3F3026', 'strzecha': '#5A5C46', 'strzecha2': '#403C2E', 'strzecha3': '#4E5440',
    'drzwi': '#2E2219',
    # cloth, paint, bone, feather
    'sztandar': '#33243F', 'sztandar2': '#22202A', 'znak': '#D7CCB0', 'sznur': '#8E7C5C', 'kosc': '#E2D8BE',
    'pioro': '#24232A', 'pioro2': '#5E5246', 'wosk': '#D8CDB0', 'metal': '#232227',
    # emissive: carved glowing sigils, fire, candle flames, the glow inside the huts
    'runa': '#9DFF8A', 'ogien_z': '#5CFF3A', 'ogien_f': '#A050FF', 'plomyk': '#E4FFA0', 'wnetrze': '#7E4CB8',
    'zar': '#C46CFF',
    # v02: the strange garden, the drying racks
    'lodyga': '#4F5E36', 'lisc': '#4A3656', 'lisc2': '#2F4A3A', 'pak': '#C8FF7A', 'pak2': '#D08CFF', 'skora': '#7A6550',
}
EMIT = {'runa': 1.8, 'ogien_z': 1.5, 'ogien_f': 1.7, 'plomyk': 1.6, 'wnetrze': 0.9, 'zar': 1.6, 'pak': 1.3, 'pak2': 1.2}
ROUGH = {'metal': 0.45, 'sztandar': 0.95, 'sztandar2': 0.95}
CTX = {'c_ground': '#3A5232', 'c_ground2': '#34492E', 'c_pine': '#203D2B', 'c_pine2': '#27452F', 'c_trunk': '#33281F',
       'c_dead': '#463D35', 'c_rock': '#5E6064', 'c_hill': '#2E4430', 'c_far': '#36425C', 'c_far2': '#424F6E',
       'c_snow': '#DCE5F0', 'c_man': '#3C4560', 'c_cult': '#2A2236', 'c_mist': '#9AA8C0'}

R = random.Random(20261217)

# ---------------------------------------------------------------- geometry store: one bmesh per material
BM = {}
LIGHTS = []   # (pos, W, colour, game range)
GREEN = (0.5, 1.0, 0.35)
VIOLET = (0.7, 0.4, 1.0)
WARM = (1.0, 0.75, 0.45)


def bm(m):
    if m not in BM:
        BM[m] = bmesh.new()
    return BM[m]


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


def boxM(m, M, c, s):
    hx, hy, hz = s[0] / 2, s[1] / 2, s[2] / 2
    v = [(-hx, -hy, -hz), (hx, -hy, -hz), (hx, hy, -hz), (-hx, hy, -hz),
         (-hx, -hy, hz), (hx, -hy, hz), (hx, hy, hz), (-hx, hy, hz)]
    b = bm(m)
    vs = [b.verts.new(M @ (Vector(c) + Vector(p))) for p in v]
    for f in CUBE_F:
        b.faces.new([vs[i] for i in f])


def box(m, c, s, rot=(0, 0, 0)):
    boxM(m, mtx(c, rot), (0, 0, 0), s)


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
    """A square timber from point a to point b, t thick (w wide)."""
    a, b_ = Vector(a), Vector(b_)
    d = b_ - a
    L = d.length
    w = w or t
    q = d.to_track_quat('Z', 'Y')
    M = Matrix.Translation((a + b_) / 2) @ q.to_matrix().to_4x4() @ Matrix.Rotation(roll, 4, 'Z')
    hx, hy = w / 2, t / 2
    pts = [(sx * hx, sy * hy, sz * L / 2) for sx in (-1, 1) for sy in (-1, 1) for sz in (-1, 1)]
    hull(m, pts, M)


def pole(m, a, b_, r, n=6, r2=None):
    """A round log from a to b (n-sided), radius r tapering to r2."""
    a, b_ = Vector(a), Vector(b_)
    d = b_ - a
    q = d.to_track_quat('Z', 'Y').to_matrix().to_4x4()
    r2 = r if r2 is None else r2
    pts = []
    for i in range(n):
        an = 2 * math.pi * (i + 0.5) / n
        pts.append(a + q @ Vector((r * math.cos(an), r * math.sin(an), 0)))
        pts.append(b_ + q @ Vector((r2 * math.cos(an), r2 * math.sin(an), 0)))
    hull(m, pts)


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


def rock(m, c, s, seed, n=11, flat=0.0, rot=None):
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
    hull(m, pts, mtx(c, (0, 0, rr.uniform(0, 6.28)) if rot is None else rot))


def quad(m, q, out):
    b = bm(m)
    f = b.faces.new([b.verts.new(Vector(v)) for v in q])
    f.normal_update()
    if f.normal.dot(Vector(out)) < 0:
        f.normal_flip()


def tri(m, q, out):
    b = bm(m)
    f = b.faces.new([b.verts.new(Vector(v)) for v in q])
    f.normal_update()
    if f.normal.dot(Vector(out)) < 0:
        f.normal_flip()


def ribbon(m, p0, p1, width, out):
    """A flat stroke (2 tris) from p0 to p1, facing direction `out`."""
    p0, p1, out = Vector(p0), Vector(p1), Vector(out).normalized()
    d = (p1 - p0)
    if d.length < 1e-4:
        d = Vector((0, 0, 1)) * 0.08
        p1 = p0 + d
    side = d.cross(out).normalized() * (width / 2)
    ext = d.normalized() * (width * 0.3)
    quad(m, [p0 - ext - side, p0 - ext + side, p1 + ext + side, p1 + ext - side], out)


# ---------------------------------------------------------------- the cult's own marks (unit cell x -0.5..0.5, z 0..1)
def _arc(cx, cz, r, a0, a1, n):
    return [(cx + r * math.cos(a0 + (a1 - a0) * i / n), cz + r * math.sin(a0 + (a1 - a0) * i / n)) for i in range(n + 1)]


def _spiral(cx, cz, r0, r1, turns, n, a0=0.0, sgn=1):
    return [(cx + (r0 + (r1 - r0) * i / n) * math.cos(a0 + sgn * 2 * math.pi * turns * i / n),
             cz + (r0 + (r1 - r0) * i / n) * math.sin(a0 + sgn * 2 * math.pi * turns * i / n)) for i in range(n + 1)]


def _eye():
    top = [(-0.5 + i / 8, 0.5 + 0.27 * math.sin(math.pi * i / 8)) for i in range(9)]
    bot = [(-0.5 + i / 8, 0.5 - 0.27 * math.sin(math.pi * i / 8)) for i in range(9)]
    pupil = _spiral(0, 0.5, 0.02, 0.17, 1.6, 12, math.pi / 2)
    rays = [[(-0.2, 0.86), (-0.3, 1.0)], [(0, 0.87), (0, 1.02)], [(0.2, 0.86), (0.3, 1.0)]]
    return [top, bot, pupil] + rays


def _coil():
    """The Coil: a spiral that runs out into a wave along the ground (a sleeping serpent)."""
    sp = _spiral(-0.2, 0.62, 0.03, 0.26, 1.8, 16, 0.0, -1)
    ex, ez = sp[-1]
    tail = [(ex + (0.62 - ex) * i / 6, ez - (ez - 0.22) * min(1, i / 2) + 0.09 * math.sin(i * 1.6)) for i in range(1, 7)]
    return [sp, [sp[-1]] + tail]


def _arches():
    return [_arc(0, 0.25, r, 0.1, math.pi - 0.1, 7) for r in (0.46, 0.31, 0.16)] + [[(0, 0.06), (0, 0.1)]]


def _steps():
    """The Stream: a slow vertical wave with three dots beside it."""
    wave = [(0.16 * math.sin(i * math.pi / 6), 1.0 - i / 18) for i in range(19)]
    dots = [[(-0.4, 0.75), (-0.4, 0.8)], [(-0.4, 0.35), (-0.4, 0.4)], [(0.4, 0.55), (0.4, 0.6)]]
    return [wave] + dots


SIGILS = {'eye': _eye(), 'coil': _coil(), 'arches': _arches(), 'steps': _steps()}


def sigil(kind, M, size, mat='runa', width=0.18, lift=0.06):
    """Draws a mark on the local XZ plane of M (centred on x=0, z from 0 to size), facing local -Y."""
    out = M.to_3x3() @ Vector((0, -1, 0))
    for line in SIGILS[kind]:
        pts = [M @ Vector((x * size, -lift, z * size)) for x, z in line]
        for p0, p1 in zip(pts, pts[1:]):
            ribbon(mat, p0, p1, width, out)


# ---------------------------------------------------------------- layout (v02: everything of v01 moved back by OY)
OY = 14.0
C = Vector((0.0, -7.0 + OY))      # ritual circle centre
RING = 10.0                       # carved stones
MC = Vector((0.0, 19.0 + OY))     # mound centre
MRX, MRY, MH = 17.0, 14.0, 13.0   # mound radii and height (v01: 15 x 12.5, 12)
PY = 12.0 + OY                    # the portal face (y)
P0 = PY - 10.0                    # where the entrance cut starts
NW = 3.3                          # half-width of the cut entrance passage floor
NW2 = 5.0                         # ... where the mound's full height starts again
PRX, PRY = 66.0, 54.0             # the palisade / boundary ellipse
GATE_Y = -52.5
D2R = math.radians
HUTS = [  # (x, y, facing (deg, the way the door looks), W, D, H, seed, detail)
    (-52.0, -24.0, 4, 7.2, 8.0, 10.0, 1, 1),     # west lane, outer row
    (-54.0, -7.0, -4, 7.6, 8.4, 10.6, 2, 0),
    (-52.0, 16.0, 8, 7.0, 7.6, 9.6, 3, 0),
    (-25.0, -4.0, 184, 7.0, 7.8, 9.8, 4, 0),     # west lane, inner row
    (-27.0, 21.0, 196, 7.4, 8.0, 10.2, 5, 0),
    (52.0, -24.0, 178, 7.4, 8.2, 10.4, 6, 0),    # east lane, outer row
    (55.0, -8.0, 183, 7.0, 7.6, 9.8, 7, 0),
    (53.0, 14.0, 175, 7.8, 8.6, 11.2, 8, 0),
    (25.0, -5.0, -6, 7.2, 7.8, 10.0, 9, 0),      # east lane, inner row
    (26.0, -24.0, -2, 6.8, 7.4, 9.4, 10, 0),
    (-19.0, -41.0, 8, 7.6, 8.4, 10.6, 11, 1),    # by the gate, facing the path
    (20.0, -39.0, 172, 7.2, 8.0, 10.2, 12, 0),
    (-25.0, -24.0, 186, 6.6, 7.2, 9.2, 13, 0),
]
LEADER = (-41.0, 35.0, -38, 9.6, 10.6, 13.6, 21)
HALL = (39.0, 31.0, -100, 11.0, 19.0, 13.0, 22)
GARDEN = (-8.0, -30.0)
RACKS = [(-31.0, 9.0, 0.3), (31.0, 9.0, -0.2), (31.0, -40.0, 0.4), (-33.0, -38.0, 0.6)]
FIREPITS = [(-40.0, -14.0), (40.0, -15.0)]
FLATS = ([(C.x, C.y, 12.5, 17.0)] + [(x, y, 6.5, 10.0) for x, y, *_ in HUTS]
         + [(LEADER[0], LEADER[1], 8.0, 12.0), (HALL[0], HALL[1], 10.0, 14.0), (GARDEN[0], GARDEN[1], 6.0, 9.0)])


def smooth(e0, e1, x):
    t = min(1.0, max(0.0, (x - e0) / (e1 - e0)))
    return t * t * (3 - 2 * t)


def base(x, y):
    """Upland shelf: rising toward the mound (+Y), a raised back terrace beside the mound (leader, hall), a gentle swell,
    a rim rising beyond the palisade."""
    h = 0.04 * y + 0.6 * math.sin(x * 0.06 + 0.4) * math.cos(y * 0.05 + 1.1) + 0.25 * math.sin(x * 0.17 + y * 0.13)
    h += 1.8 * smooth(14.0, 24.0, y) * smooth(14.0, 22.0, abs(x))
    r = math.hypot(x / (PRX + 2), y / (PRY + 2))
    h += 2.6 * smooth(0.96, 1.2, r) * (0.6 + 0.4 * math.sin(math.atan2(y, x) * 3 + 0.5))
    return h


def mound(x, y):
    d = math.hypot((x - MC.x) / MRX, (y - MC.y) / MRY)
    if d >= 1:
        return 0.0
    m = MH * (0.5 + 0.5 * math.cos(math.pi * d)) ** 0.85
    if y < PY:
        m *= smooth(NW + 0.1, NW2 - 0.1, abs(x))
    return m


def floor_drop(x, y):
    """The entrance passage floor dips toward the portal."""
    if abs(x) < NW2 and P0 < y < PY:
        return -0.9 * smooth(P0, PY - 1.5, y) * (1 - smooth(NW, NW2, abs(x)))
    return 0.0


def ground0(x, y):
    h = base(x, y)
    for fx, fy, r0, r1 in FLATS:
        w = 1 - smooth(r0, r1, math.hypot(x - fx, y - fy))
        if w > 0:
            h = h * (1 - w) + base(fx, fy) * w
    return h


def ground(x, y):
    return ground0(x, y) + mound(x, y) + floor_drop(x, y)


def path_x(y):
    return 1.6 * math.sin(y * 0.11 + 0.8)


GX = (-70.0, 70.0)
GY = (-60.0, 60.0)


def _ell(cx, cy, rx, ry, n, a0=0.0, a1=2 * math.pi):
    return [(cx + rx * math.cos(a0 + (a1 - a0) * i / n), cy + ry * math.sin(a0 + (a1 - a0) * i / n)) for i in range(n + 1)]


# earth paths (polylines, half-width): the gate path, a ring round the circle, two lanes and their spurs to the side exits
PATHS = [
    ([(path_x(y), y) for y in range(-62, -4, 2)], 1.9),
    (_ell(C.x, C.y, 17.5, 16.0, 28), 1.6),
    ([(-16.0, 4.0), (-28.0, 4.0), (-40.0, 3.0), (-52.0, 4.5), (-70.0, 4.0)], 1.7),
    ([(16.0, 4.0), (28.0, 3.0), (40.0, 3.0), (52.0, 3.5), (70.0, 3.0)], 1.7),
    ([(-41.0, -44.0), (-40.0, -30.0), (-39.0, -14.0), (-40.0, 3.0), (-38.5, 16.0), (-37.0, 27.0), (-38.0, 30.0)], 1.8),
    ([(41.0, -44.0), (40.0, -30.0), (39.5, -14.0), (40.0, 3.0), (38.0, 14.0), (37.0, 19.0)], 1.8),
    ([(-41.0, -44.0), (-26.0, -47.0), (-10.0, -49.0), (path_x(-50), -50.0), (10.0, -49.0), (26.0, -46.0), (41.0, -44.0)], 1.5),
]


def path_d(x, y):
    """Distance from (x, y) to the nearest path's edge (negative = on the path)."""
    best = 1e9
    for pts, hw in PATHS:
        for a, b_ in zip(pts, pts[1:]):
            best = min(best, seg_dist((x, y), a, b_) - hw)
    return best


def ground_mesh():
    xs = sorted(set([round(GX[0] + i * 3.2, 2) for i in range(45)] + [-NW, NW, -NW2, NW2, -1.6, 1.6]))
    ys = sorted(set([round(GY[0] + i * 3.2, 2) for i in range(39)] + [PY - 0.05, PY, P0 + 1.0, P0 + 4.0, P0 + 7.0]))
    xs = [x for x in xs if GX[0] <= x <= GX[1]]
    ys = [y for y in ys if GY[0] <= y <= GY[1]]
    rr = random.Random(5)
    b = bmesh.new()
    grid = []
    for j, y in enumerate(ys):
        row = []
        for i, x in enumerate(xs):
            edge = i in (0, len(xs) - 1) or j in (0, len(ys) - 1)
            jx = 0 if (edge or abs(abs(x) - NW) < 0.01 or abs(abs(x) - NW2) < 0.01) else rr.uniform(-0.35, 0.35)
            jy = 0 if (edge or abs(y - PY) < 0.1) else rr.uniform(-0.35, 0.35)
            px, py = x + jx, y + jy
            if abs(y - (PY - 0.05)) < 0.01 and abs(px) < NW2:
                z = ground0(px, py) + floor_drop(px, py)          # the foot of the earth face behind the portal
            else:
                z = ground(px, py)
            if not edge and mound(px, py) < 0.2:
                z += rr.uniform(-0.12, 0.12)
            if edge:
                z = ground(px, py) - 1.2
            row.append(b.verts.new((px, py, z)))
        grid.append(row)
    for j in range(len(ys) - 1):
        for i in range(len(xs) - 1):
            b.faces.new((grid[j][i], grid[j][i + 1], grid[j + 1][i + 1], grid[j + 1][i]))
    bmesh.ops.triangulate(b, faces=b.faces)
    bmesh.ops.recalc_face_normals(b, faces=b.faces)
    for f in b.faces:
        if f.normal.z < 0:
            f.normal_flip()
    # sort the triangles into materials by where they lie
    lay = b.faces.layers.int.new('mat')
    for f in b.faces:
        c = f.calc_center_median()
        x, y = c.x, c.y
        rc = math.hypot(x - C.x, y - C.y)
        mnd = mound(x, y)
        pd = path_d(x, y) + rr.uniform(-0.6, 0.6)
        if abs(x) < NW + 0.6 and P0 - 1.0 < y < PY + 0.3 and f.normal.z > 0.5:
            m = 'ziemia2'
        elif f.normal.z < 0.55:
            m = 'ziemia'
        elif mnd > 0.4:
            m = 'trawa_k' if rr.random() > 0.18 else 'mech'
        elif pd < 0:
            m = 'ziemia'
        elif pd < 1.4 and rr.random() < 0.5:
            m = 'ziemia2'
        elif abs(x - GARDEN[0]) < 7.0 and abs(y - GARDEN[1]) < 5.5:
            m = 'ziemia2'
        elif rc < 3.8:
            m = 'ziemia2'
        elif 5.6 < rc < 8.0 + 0.4 * math.sin(math.atan2(y - C.y, x) * 5):
            m = 'ziemia'
        elif rc < 12.5 and rr.random() < 0.35:
            m = 'ziemia'
        elif any(math.hypot(x - hx, y - hy) < 5.8 for hx, hy, *_ in HUTS + [LEADER, HALL]) and rr.random() < 0.6:
            m = 'ziemia'
        else:
            m = rr.choice(('trawa', 'trawa', 'trawa2', 'mech' if rr.random() < 0.3 else 'trawa2'))
        f[lay] = MATS.index(m)
    for m in set(MATS):
        sub = bmesh.new()
        vm = {}
        for f in b.faces:
            if MATS[f[lay]] != m:
                continue
            vs = []
            for v in f.verts:
                if v not in vm:
                    vm[v] = sub.verts.new(v.co)
                vs.append(vm[v])
            sub.faces.new(vs)
        if len(sub.faces):
            merge(sub, m)
        else:
            sub.free()
    b.free()


MATS = ['trawa', 'trawa2', 'trawa_k', 'mech', 'ziemia', 'ziemia2']


# ---------------------------------------------------------------- standing stones
def slab_pts(w, d, h, rr):
    """A weathered upright slab: chipped sections, tapering, a ragged top."""
    pts = []
    bulge = rr.uniform(0.0, 0.07)
    for z in (0.0, h * 0.35, h * 0.7):
        t = z / h
        sx = w / 2 * (1 - 0.2 * t + bulge * math.sin(t * math.pi)) * rr.uniform(0.95, 1.05)
        sy = d / 2 * (1 - 0.14 * t)
        for px, py in ((1, 0.5), (0.72, 1), (-0.72, 1), (-1, 0.5), (-1, -0.5), (-0.72, -1), (0.72, -1), (1, -0.5)):
            j = rr.uniform(0.86, 1.0) if abs(py) < 1 else 1.0
            zz = z + (rr.uniform(-0.5, 0.5) if z > 0 else 0)
            pts.append((px * sx * j, py * sy * j, zz))
    sx, sy = w / 2 * 0.72, d / 2 * 0.8
    slope = rr.uniform(-0.2, 0.2) * w
    for px in (-0.9, -0.3, 0.3, 0.9):
        for py in (-0.65, 0.6):
            pts.append((px * sx, py * sy, h - (abs(px) ** 1.5) * h * 0.08 + px * slope + rr.uniform(-0.35, 0.2)))
    return pts


def standing_stone(p, facing, w, d, h, mat, marks, seed, tilt=0.0, mark_size=None, both=False, skirt=True):
    """A carved stone at p (xy) whose carved face looks toward `facing` (an angle); marks are drawn up its face."""
    rr = random.Random(seed)
    x, y = p
    z = ground(x, y) - 1.2
    # local -Y is the carved face: rotate so that -Y points along `facing`
    M = mtx((x, y, z), (0, 0, facing + math.pi / 2)) @ Euler((tilt, 0, 0), 'XYZ').to_matrix().to_4x4()
    hh = h + 1.2
    hull(mat, slab_pts(w, d, hh, rr), M)
    # moss cap and skirt
    hull('mech', [M @ Vector((rr.uniform(-0.3, 0.3) * w, rr.uniform(-0.45, 0.45) * d, hh * rr.uniform(0.9, 0.99) + 0.05))
                  for _ in range(7)] + [M @ Vector((0, 0, hh * 0.86))])
    pts = []
    for k in range(8 if skirt else 0):
        a = 2 * math.pi * k / 8
        pts.append(M @ Vector((math.cos(a) * w * 0.56, math.sin(a) * d * 0.62, 0.9)))
        pts.append(M @ Vector((math.cos(a) * w * 0.52, math.sin(a) * d * 0.58, 1.2 + rr.uniform(0.2, 0.7))))
    if pts:
        hull('mech', pts)
    size = mark_size or min(w * 0.62, 1.9)
    zc = hh * 0.86 - size
    faces = (-1, 1) if both else (-1,)
    for face in faces:
        for k, kind in enumerate(marks):
            zz = zc - k * size * 1.25
            if zz < 1.6:
                break
            sx, sy = w / 2 * (1 - 0.2 * zz / hh), d / 2 * (1 - 0.14 * zz / hh)
            Mf = M @ Matrix.Translation((0, face * (sy + 0.03), zz))
            if face > 0:
                Mf = Mf @ Matrix.Rotation(math.pi, 4, 'Z')
            sigil(kind, Mf, size * (1.0 if k == 0 else 0.8), 'runa', 0.17 + 0.03 * size)
    return M, hh


def circle():
    """Eight carved stones, the candle ring, the trodden ground and the altar."""
    front = -math.pi / 2
    kinds = [['eye', 'steps'], ['coil', 'arches'], ['arches', 'eye'], ['steps', 'coil']]
    spec = [(38, 2.6, 1.5, 6.5), (72, 2.4, 1.4, 5.2), (108, 2.8, 1.6, 7.4), (142, 2.5, 1.5, 6.0)]
    k = 0
    for sgn in (-1, 1):
        for i, (deg, w, d, h) in enumerate(spec):
            a = front + sgn * math.radians(deg + R.uniform(-3, 3))
            p = (C.x + RING * math.cos(a), C.y + RING * math.sin(a))
            facing = a + math.pi + R.uniform(-0.12, 0.12)
            mat = ('k_mid', 'k_dark', 'k_v', 'k_mid')[(i + (sgn > 0)) % 4]
            standing_stone(p, facing, w, d, h, mat, kinds[(i + (sgn > 0) * 2) % 4], 300 + k, R.uniform(-0.06, 0.06))
            # a cluster of candles at the foot of every other stone
            if (i + (sgn > 0)) % 2 == 0:
                fx, fy = C.x + (RING - 1.7) * math.cos(a), C.y + (RING - 1.7) * math.sin(a)
                candles(fx, fy, 2 + (i % 2), 400 + k)
            k += 1
    # candle ring (pairs) on the trodden ring, leaving the path and the way to the mound open
    for i in range(14):
        a = 2 * math.pi * (i + 0.5) / 14
        if abs(math.sin(a)) > 0.94:
            continue
        x, y = C.x + 6.8 * math.cos(a), C.y + 6.8 * math.sin(a)
        candles(x, y, 1 + i % 2, 500 + i, spread=0.35)
    altar()


def candle(x, y, h=0.7, r=0.16, light=False):
    z = ground(x, y) - 0.05
    cyl('wosk', (x, y, z), r, h, 4, r * 0.92, (0, 0, x * 3.1))
    cyl('plomyk', (x, y, z + h + 0.05), 0.1 + r * 0.25, 0.36, 3, 0.0, (0, 0, y * 2.3))
    if light:
        LIGHTS.append(((x, y, z + h + 0.6), 10, (0.85, 1.0, 0.6), 6))


def candles(x, y, n, seed, spread=0.55):
    rr = random.Random(seed)
    for k in range(n):
        a = rr.uniform(0, 6.28)
        rad = 0 if k == 0 else rr.uniform(0.25, spread)
        candle(x + rad * math.cos(a), y + rad * math.sin(a), rr.uniform(0.4, 1.1), rr.uniform(0.13, 0.2), light=(k == 0 and seed % 3 == 0))


def bowl(c, r, mat='metal', fire='ogien_z'):
    x, y, z = c
    cyl(mat, (x, y, z), r * 0.6, r * 0.55, 8, r)
    cyl('zar', (x, y, z + r * 0.42), r * 0.86, 0.1, 8)
    for k, (dx, dy, hh, rad) in enumerate(((0, 0, 1.5, 0.45), (0.32, 0.15, 1.0, 0.3), (-0.3, -0.12, 1.1, 0.3))):
        cyl(fire, (x + dx * r, y + dy * r, z + r * 0.45), rad * r, hh * r, 5, 0.0, (0, 0, k))


def charm(top, length, seed, feathers=2, bones=2):
    """A cord hanging from `top` with small bones and feathers tied along it."""
    rr = random.Random(seed)
    tx, ty, tz = top
    bot = Vector((tx + rr.uniform(-0.1, 0.1), ty + rr.uniform(-0.1, 0.1), tz - length))
    beam('sznur', top, bot, 0.06)
    for k in range(bones):
        z = tz - length * (0.35 + 0.5 * k / max(1, bones))
        p = Vector((tx, ty, z))
        a = rr.uniform(0, 6.28)
        d = Vector((math.cos(a) * 0.12, math.sin(a) * 0.12, 0.55))
        beam('kosc', p - d / 2, p + d / 2, 0.12)
        rock('kosc', p - d / 2, (0.14, 0.14, 0.12), seed * 10 + k, 6)
        rock('kosc', p + d / 2, (0.14, 0.14, 0.12), seed * 10 + k + 5, 6)
    for k in range(feathers):
        a = rr.uniform(0, 6.28)
        p = bot + Vector((0.05 * k, 0, 0.1 * k))
        M = mtx(p, (rr.uniform(-0.3, 0.3), 0, a))
        prism('pioro' if k % 2 == 0 else 'pioro2', [(0, 0), (0.12, -0.25), (0.06, -1.0), (0, -1.15), (-0.06, -1.0), (-0.12, -0.25)],
              0.04, M)


def skull(c, facing, s=1.0, antlers=True):
    """An animal skull (deer), bleached bone, no blood."""
    M = mtx(c, (0, 0, facing + math.pi / 2))
    hull('kosc', [(sx * 0.42 * s, sy * s, sz * s) for sx, sy, sz in
                  ((-1, 0.2, 0.3), (1, 0.2, 0.3), (-1, 0.3, -0.2), (1, 0.3, -0.2), (-0.8, -0.2, 0.45), (0.8, -0.2, 0.45),
                   (-0.4, -1.0, 0.0), (0.4, -1.0, 0.0), (-0.3, -1.05, -0.25), (0.3, -1.05, -0.25), (0, 0.45, 0.1))], M)
    for sx in (-1, 1):
        box('mrok', tuple(M @ Vector((sx * 0.28 * s, -0.32 * s, 0.26 * s))), (0.2 * s, 0.2 * s, 0.14 * s), (0, 0, facing))
    if antlers:
        for sx in (-1, 1):
            p0 = M @ Vector((sx * 0.3 * s, 0.05 * s, 0.4 * s))
            p1 = M @ Vector((sx * 0.9 * s, 0.2 * s, 1.3 * s))
            p2 = M @ Vector((sx * 1.1 * s, 0.1 * s, 2.2 * s))
            beam('kosc', p0, p1, 0.14 * s)
            beam('kosc', p1, p2, 0.11 * s)
            beam('kosc', p1.lerp(p2, 0.3), M @ Vector((sx * 1.5 * s, -0.2 * s, 1.75 * s)), 0.09 * s)


def altar():
    rr = random.Random(41)
    gz = ground(C.x, C.y)
    for sx in (-2.0, 2.0):
        rock('k_dark', (C.x + sx, C.y, gz + 0.3), (0.95, 1.8, 1.2), 2200 + int(sx * 10), 10, 0.4)
    top = gz + 1.45
    pts = []
    for sx in (-1, 1):
        for sy in (-1, 1):
            for sz, k in ((0, 1.0), (0.9, 0.93)):
                pts.append((C.x + sx * 3.5 * k + rr.uniform(-0.12, 0.12), C.y + sy * 2.2 * k + rr.uniform(-0.1, 0.1), top + sz))
    for sx, sy in ((0, -1.05), (0, 1.05), (-1.05, 0), (1.05, 0)):
        pts.append((C.x + sx * 3.5, C.y + sy * 2.2, top + 0.45))
    hull('k_v', pts)
    st = top + 0.9
    # the Eye carved in the slab's top, read from the path side (its rays point at the mound)
    Mt = mtx((C.x, C.y - 1.55, st + 0.01), (-math.pi / 2, 0, 0))
    sigil('eye', Mt, 3.1, 'runa', 0.2, 0.0)
    # bowl of green fire, candles at the corners, a skull, feathers and charms laid on it
    bowl((C.x + 2.2, C.y + 0.9, st), 0.75)
    LIGHTS.append(((C.x + 2.2, C.y + 0.9, st + 1.8), 160, GREEN, 18))
    for cx, cy in ((-3.0, -1.6), (-2.6, -1.8), (3.0, -1.6), (-3.0, 1.6), (2.9, 1.7), (2.55, 1.85)):
        candle(C.x + cx, C.y + cy, rr.uniform(0.6, 1.2), 0.18)
    LIGHTS.append(((C.x - 2.8, C.y - 1.6, st + 1.6), 14, (0.85, 1.0, 0.6), 6))
    skull((C.x - 2.1, C.y + 1.0, st + 0.3), -math.pi / 2 + 0.3, 0.6, True)
    for k in range(3):
        M = mtx((C.x - 0.6 + k * 0.5, C.y + 1.6, st + 0.03), (-math.pi / 2, 0, 0.3 + k * 0.25))
        prism('pioro' if k != 1 else 'pioro2', [(0, 0), (0.14, -0.3), (0.07, -1.2), (0, -1.35), (-0.07, -1.2), (-0.14, -0.3)], 0.04, M)
    # candles on the ground round the altar
    for sx, sy in ((-4.4, -2.6), (4.3, -2.7), (-4.3, 2.6), (4.4, 2.5)):
        candles(C.x + sx, C.y + sy, 3, 2300 + int(sx * 10 + sy))


# ---------------------------------------------------------------- braziers
def brazier(x, y, seed):
    rr = random.Random(seed)
    gz = ground(x, y)
    top = gz + 3.2
    legs = []
    for k in range(3):
        a = 2 * math.pi * k / 3 + rr.uniform(-0.2, 0.2)
        foot = Vector((x + 1.15 * math.cos(a), y + 1.15 * math.sin(a), gz - 0.2))
        legs.append(foot)
        beam('metal', foot, (x + 0.35 * math.cos(a), y + 0.35 * math.sin(a), top - 0.2), 0.16)
    cyl('metal', (x, y, top - 0.5), 0.45, 0.8, 7, 1.15)
    cyl('metal', (x, y, top + 0.28), 1.15, 0.12, 7, 1.22)
    cyl('zar', (x, y, top + 0.25), 1.0, 0.12, 7)
    for k, (dx, dy, h, r, m) in enumerate(((0, 0, 3.0, 0.75, 'ogien_z'), (0.35, 0.25, 2.1, 0.5, 'ogien_f'),
                                           (-0.4, 0.1, 2.3, 0.48, 'ogien_f'), (0.05, -0.4, 1.8, 0.45, 'ogien_z'),
                                           (-0.1, 0.45, 1.4, 0.4, 'ogien_f'))):
        cyl(m, (x + dx, y + dy, top + 0.3), r, h * rr.uniform(0.9, 1.1), 5, 0.0, (rr.uniform(-0.1, 0.1), rr.uniform(-0.1, 0.1), k))
    LIGHTS.append(((x, y, top + 2.0), 260, GREEN, 22))
    LIGHTS.append(((x + 0.3, y + 0.2, top + 1.2), 120, VIOLET, 14))


# ---------------------------------------------------------------- huts
def charm_lite(top, length, seed):
    """A cheaper charm: a cord, one bone, one feather."""
    rr = random.Random(seed)
    tx, ty, tz = top
    bot = Vector((tx + rr.uniform(-0.1, 0.1), ty + rr.uniform(-0.1, 0.1), tz - length))
    beam('sznur', top, bot, 0.06)
    p = Vector((tx, ty, tz - length * 0.5))
    beam('kosc', p - Vector((0.05, 0, 0.25)), p + Vector((0.05, 0, 0.25)), 0.13)
    M = mtx(bot, (rr.uniform(-0.3, 0.3), 0, rr.uniform(0, 6.28)))
    prism('pioro' if seed % 2 else 'pioro2', [(0, 0), (0.12, -0.25), (0, -1.1), (-0.12, -0.25)], 0.04, M)


def hut(x, y, facing, W, D, H, seed, detail=1, kind='hut'):
    """A hooded hut. kind 'hall' = the long meeting hall (taller walls, wide door, porch, smoke hoods); 'leader' = the
    cult leader's hut (double horns, more charms, skull poles, the Coil under the Eye)."""
    rr = random.Random(seed)
    gz = ground(x, y) - 0.15
    big = kind != 'hut'
    # local frame: front (door) at local -Y looks along `facing`
    M = mtx((x, y, gz), (0, 0, facing + math.pi / 2))
    E = W / 2 + 1.5          # eave half-span
    ze = 2.5 if kind == 'hall' else 1.4   # eave height
    t = 0.6                  # roof thickness
    yb = D / 2 + 0.9
    yfE, yfR = -(D / 2 + 1.0), -(D / 2 + 3.2)
    zR, zRf = H, H - 0.5

    def zr(xl):                 # underside of the roof over local x
        return H - 0.75 - abs(xl) / E * (H - ze)

    # stone footing and the low log walls under the eaves
    courses = 3 if kind == 'hall' else 2
    nrock = 6 if kind == 'hall' else (4 if detail or big else 0)
    for sx in (-1, 1):
        for k in range(courses):
            z0 = 0.45 + k * 0.75
            beam('belki', M @ Vector((sx * (W / 2 - 0.1), -D / 2 - 0.3, z0)), M @ Vector((sx * (W / 2 - 0.1), D / 2 + 0.3, z0)), 0.7)
        for k in range(nrock):
            q = M @ Vector((sx * (W / 2 + 0.2), -D / 2 + (k + 0.5 * (nrock == 2)) * D / max(1, nrock - 1), 0))
            rock('k_dark', (q.x, q.y, ground(q.x, q.y)), (0.7, 0.6, 0.45), seed * 100 + k + sx * 7, 7, 0.2)
    # roof: two thatch slabs whose ridge sweeps forward like a hood
    tiers = 4 if kind == 'hall' else 3
    for sx in (-1, 1):
        nrm = Vector((sx * (H - ze), 0, E)).normalized()
        R0b, R0f = Vector((0, yb, zR)), Vector((0, yfR, zRf))
        E0b, E0f = Vector((sx * E, yb, ze)), Vector((sx * E, yfE, ze))
        # shingled tiers of thatch: each tier's lower edge stands proud of the next, ragged along its lip
        for i in range(tiers):
            f0, f1 = max(0.0, i / tiers - 0.04), (i + 1) / tiers + 0.03
            lip = nrm * (0.42 - 0.08 * i)
            jb, jf = Vector((0, rr.uniform(0, 0.35), 0)), Vector((0, -rr.uniform(0, 0.35), 0))
            a_b, a_f = R0b.lerp(E0b, f0), R0f.lerp(E0f, f0)
            c_b, c_f = R0b.lerp(E0b, f1) + lip + jb, R0f.lerp(E0f, f1) + lip + jf
            top = [a_b, a_f, c_b, c_f]
            pts = top + [p - nrm * t for p in top]
            pts.append(R0b.lerp(E0b, f1).lerp(R0f.lerp(E0f, f1), 0.5) + lip * 1.25)   # a sag in the lip's middle
            hull(('strzecha', 'strzecha3')[(i + seed) % 2] if kind == 'hut' else ('strzecha', 'strzecha3')[i % 2],
                 [M @ p for p in pts])
        # a thick ragged thatch fringe along the eave
        e0 = E0b - nrm * 0.1 + Vector((0, 0.3, 0))
        e1 = E0f - nrm * 0.1 - Vector((0, 0.3, 0))
        beam('strzecha2', M @ e0, M @ e1, 0.7, 1.0)
        for k in range(2 if (detail or big) else 1):
            f = rr.uniform(0.2, 0.8)
            q = Vector((sx * E * f, rr.uniform(-D / 2, D / 2), zR + (ze - zR) * f)) + nrm * 0.1
            rock('mech', tuple(M @ q), (rr.uniform(0.6, 1.1), rr.uniform(0.6, 1.0), 0.3), seed * 50 + k + sx, 7, 0.2,
                 (0, 0, rr.uniform(0, 6)))
    # ridge cap, and the hood's tip turning up into a horn of timber hung with charms
    beam('strzecha2', M @ Vector((0, yb + 0.1, zR + 0.15)), M @ Vector((0, yfR - 0.1, zRf + 0.15)), 0.6, 0.9)
    tip = M @ Vector((0, yfR - 0.2, zRf + 0.1))
    if kind == 'leader':
        # two horns curling out and up from the hood's tip, like a stag's
        for sx in (-1, 1):
            h1 = M @ Vector((sx * 0.9, yfR - 1.1, zRf + 1.0))
            h2 = M @ Vector((sx * 1.9, yfR - 1.3, zRf + 2.3))
            h3 = M @ Vector((sx * 2.2, yfR - 0.9, zRf + 3.4))
            beam('belki', tip, h1, 0.36)
            beam('belki', h1, h2, 0.28)
            beam('belki', h2, h3, 0.2)
            charm_lite(tuple(M @ Vector((sx * 1.7, yfR - 1.25, zRf + 1.9))), 2.0, seed * 3 + sx)
    else:
        horn = M @ Vector((0, yfR - 1.3, zRf + 1.0))
        horn2 = M @ Vector((0, yfR - 1.6, zRf + 2.1))
        beam('belki', tip, horn, 0.35)
        beam('belki', horn, horn2, 0.26)
        charm_lite(tuple(M @ Vector((0, yfR - 1.2, zRf + 0.7))), 2.1, seed * 3 + 1)
    if kind == 'hall':
        # two smoke hoods on the ridge: little gabled caps on stubby posts
        for yy in (-D / 4, D / 4):
            c = Vector((0, yy, zR + 0.4))
            for sy in (-1, 1):
                beam('belki', M @ (c + Vector((0, sy * 0.7, 0))), M @ (c + Vector((0, sy * 0.7, 1.0))), 0.25)
            pts = [c + Vector((sx * 1.3, sy * 1.2, 1.0)) for sx in (-1, 1) for sy in (-1, 1)]
            pts += [c + Vector((0, sy * 1.35, 2.0)) for sy in (-1, 1)]
            hull('strzecha2', [M @ p for p in pts])
            box('wnetrze', tuple(M @ (c + Vector((0, 0, 0.55)))), (0.8, 1.0, 0.7), (0, 0, facing + math.pi / 2))
    # bone chimes along the hood's front edges
    for sx in ((-1, 1) if (detail or big) else ()):
        for f in (0.45, 0.8):
            p = M @ Vector((sx * E * f, yfR + (yfE - yfR) * f - 0.1, zRf + (ze - zRf) * f - 0.35))
            charm_lite(tuple(p), 1.1 + rr.uniform(0, 0.6), seed * 7 + int(f * 10) + sx)
    # gables: upright planks, alternating tones, fitted under the roof
    dw = 1.4 if kind == 'hall' else (1.15 if kind == 'leader' else 1.0)   # door scale
    for gy, door in ((-D / 2, True), (D / 2, False)):
        n = 8 if big else (6 if detail else 4)
        for k in range(n):
            x0, x1 = -W / 2 - 0.2 + k * (W + 0.4) / n, -W / 2 - 0.2 + (k + 1) * (W + 0.4) / n
            outl = [(x0, 0), (x1, 0), (x1, zr(x1))]
            if x0 < 0 < x1:
                outl.append((0, zr(0)))
            outl.append((x0, zr(x0)))
            prism('deski' if (k + seed) % 2 else 'deski2', outl, 0.35, M @ Matrix.Translation((0, gy, 0)))
        if not door and (detail or big):
            # a small octagonal smoke-window high in the back gable, a dim violet glow behind its bars
            Mw = M @ Matrix.Translation((0, gy + 0.2, zr(0) - 2.2))
            oct_ = [(0.75 * math.cos(2 * math.pi * (k + 0.5) / 8), 0.75 * math.sin(2 * math.pi * (k + 0.5) / 8)) for k in range(8)]
            prism('wnetrze', oct_, 0.1, Mw)
            prism('belki', [(x * 1.35, z * 1.35) for x, z in oct_], 0.06, Mw @ Matrix.Translation((0, -0.05, 0)))
            for bx in (-0.25, 0.25):
                beam('belki', Mw @ Vector((bx, 0.12, -0.7)), Mw @ Vector((bx, 0.12, 0.7)), 0.12)
        if door:
            Mf = M @ Matrix.Translation((0, gy - 0.18, 0))
            # dark doorway with the violet glow inside, a door leaf hanging half open, a frame of posts and lintel
            boxM('wnetrze', Mf, (0, -0.02, 1.75 * dw), (2.1 * dw, 0.06, 3.5 * dw))
            beam('belki', Mf @ Vector((-1.25 * dw, -0.1, 0)), Mf @ Vector((-1.25 * dw, -0.1, 3.9 * dw)), 0.4)
            beam('belki', Mf @ Vector((1.25 * dw, -0.1, 0)), Mf @ Vector((1.25 * dw, -0.1, 3.9 * dw)), 0.4)
            beam('belki', Mf @ Vector((-1.7 * dw, -0.15, 3.9 * dw)), Mf @ Vector((1.7 * dw, -0.15, 3.9 * dw)), 0.45)
            Md = Mf @ Matrix.Translation((1.05 * dw, -0.15, 0)) @ Matrix.Rotation(math.radians(-62), 4, 'Z')
            boxM('drzwi', Md, (-1.0 * dw, 0, 1.75 * dw), (2.0 * dw, 0.2, 3.5 * dw))
            # the painted Eye over the door (glows faintly)
            sigil('eye', Mf @ Matrix.Translation((0, -0.05, 3.9 * dw + 0.5)), 1.7 * dw, 'runa', 0.2)
            if kind == 'leader':
                for sx in (-1, 1):
                    sigil('coil', Mf @ Matrix.Translation((sx * 2.6, -0.05, 1.2)), 1.3, 'runa', 0.17)
            if kind == 'hall':
                for sx in (-1, 1):
                    sigil('arches', Mf @ Matrix.Translation((sx * 3.1, -0.05, 1.0)), 1.4, 'runa', 0.17)
            LIGHTS.append((tuple(Mf @ Vector((0, -1.4, 2.2))), 60 if not big else 110, VIOLET, 10 if not big else 14))
            # a step stone and a few candles by the door
            rock('k_mid', tuple(Mf @ Vector((0, -1.0, 0.0))), (1.4 * dw, 0.8, 0.35), seed + 70, 8, 0.3, (0, 0, facing))
            q = Mf @ Vector((1.9 * dw, -0.9, 0))
            candles(q.x, q.y, 3 if (detail or big) else 2, seed * 13)
            if big:
                q = Mf @ Vector((-1.9 * dw, -0.9, 0))
                candles(q.x, q.y, 3, seed * 17)
            if kind == 'hall':
                # a porch: two carved posts and a heavy beam carrying the hood's tip
                for sx in (-1, 1):
                    q = M @ Vector((sx * 2.9, yfR + 0.6, 0))
                    pole('belki', (q.x, q.y, ground(q.x, q.y) - 0.4), M @ Vector((sx * 2.9, yfR + 0.6, zRf - 1.6)), 0.32, 6, 0.28)
                    sigil('steps', M @ Matrix.Translation((sx * 2.9, yfR + 0.25, 1.6)), 1.3, 'runa', 0.15, 0.0)
                beam('belki', M @ Vector((-3.4, yfR + 0.6, zRf - 1.5)), M @ Vector((3.4, yfR + 0.6, zRf - 1.5)), 0.5)
    # a pole in front of the hut with a skull and charms, or a woodpile beside it
    if kind == 'leader' or (kind == 'hut' and seed % 3 == 1):
        for sx in ((-1, 1) if kind == 'leader' else (-1,)):
            q = M @ Vector((sx * (W / 2 + 1.2), -D / 2 - 3.6, 0))
            pole('belki', (q.x, q.y, ground(q.x, q.y) - 0.5), (q.x, q.y, ground(q.x, q.y) + 5.2), 0.22, 6, 0.17)
            skull((q.x, q.y, ground(q.x, q.y) + 5.1), facing, 0.75, True)
            charm_lite((q.x + 0.25, q.y, ground(q.x, q.y) + 4.4), 1.8, seed * 31 + sx)
    elif kind == 'hut' and seed % 3 == 2:
        q = M @ Vector((W / 2 + 1.0, D / 4, 0))
        gq = ground(q.x, q.y)
        for k in range(5 if detail else 3):
            r0 = k // 3
            o = (k % 3) * 0.55 - 0.55 + r0 * 0.28
            a = M.to_3x3() @ Vector((0, 1, 0))
            c = Vector((q.x, q.y, gq + 0.3 + r0 * 0.5)) + (M.to_3x3() @ Vector((o, 0, 0)))
            pole('belki' if k % 2 else 'deski', c - a * 1.3, c + a * 1.3, 0.28, 6)
    return M


# ---------------------------------------------------------------- banners (one-armed poles: the cloth hangs beside the pole)
def banner(x, y, facing, h=9.0, seed=0, side=1):
    rr = random.Random(seed)
    gz = ground(x, y)
    M = mtx((x, y, gz), (0, 0, facing + math.pi / 2))
    pole('belki', M @ Vector((0, 0, -0.6)), M @ Vector((0, 0, h)), 0.2, 6, 0.16)
    # the arm goes out to one side only and ends in a hook; the pole's top ends in a carved knob
    arm_x = side * 2.9
    beam('belki', M @ Vector((0, 0, h - 0.5)), M @ Vector((arm_x, 0, h - 0.5)), 0.2)
    beam('belki', M @ Vector((arm_x, 0, h - 0.5)), M @ Vector((arm_x + side * 0.35, 0, h - 0.05)), 0.16)
    rock('belki', tuple(M @ Vector((0, 0, h + 0.15))), (0.3, 0.3, 0.35), seed + 9, 7)
    for f in (0.3, 0.7):
        charm_lite(tuple(M @ Vector((arm_x * f, 0.12, h - 0.6))), 1.0 + f, seed * 5 + int(f * 10))
    # cloth: vertical strips swaying slightly, a ragged forked tail
    x0, x1 = (0.25, arm_x - side * 0.15) if side > 0 else (arm_x - side * 0.15, -0.25)
    z1, z0 = h - 0.65, h - 6.4
    n = 4
    cols = []
    for i in range(n + 1):
        u = i / n
        xx = x0 + (x1 - x0) * u
        yy = 0.18 * math.sin(u * math.pi * 1.6 + seed)
        zb = z0 + (0.7 if i in (1, 3) else (0 if i == 2 else 0.35)) + rr.uniform(-0.1, 0.1)
        cols.append((xx, yy, zb))
    b = bmesh.new()
    rows = []
    for xx, yy, zb in cols:
        rows.append([b.verts.new(M @ Vector((xx, yy + 0.1 * math.sin(k * 1.4), z1 + (zb - z1) * k / 3))) for k in range(4)])
    for i in range(n):
        for k in range(3):
            b.faces.new((rows[i][k], rows[i + 1][k], rows[i + 1][k + 1], rows[i][k + 1]))
    merge(b, 'sztandar')
    # a darker band at the top, the Eye painted big and the Coil under it, on both faces
    cx = (x0 + x1) / 2
    for face in (-1, 1):
        Mf = M @ Matrix.Translation((cx, face * 0.24, z1 - 3.35))
        if face > 0:
            Mf = Mf @ Matrix.Rotation(math.pi, 4, 'Z')
        sigil('eye', Mf, 2.3, 'znak', 0.22, 0.0)
        Mc = M @ Matrix.Translation((cx, face * 0.3, z0 + 0.95))
        if face > 0:
            Mc = Mc @ Matrix.Rotation(math.pi, 4, 'Z')
        sigil('coil', Mc, 1.3, 'znak', 0.16, 0.0)
        beam('sztandar2', M @ Vector((x0, face * 0.2, z1 - 0.2)), M @ Vector((x1, face * 0.2, z1 - 0.2)), 0.06, 0.5)


# ---------------------------------------------------------------- the burial mound
def kurhan():
    rr = random.Random(77)
    # kerb stones round the foot, broken at the entrance cut
    n = 30
    for k in range(n):
        a = 2 * math.pi * k / n
        x, y = MC.x + MRX * 0.97 * math.cos(a), MC.y + MRY * 0.97 * math.sin(a)
        if abs(x) < NW2 + 1.2 and y < MC.y:
            continue
        if rr.random() < 0.15:
            continue
        rock(rr.choice(('k_mid', 'k_dark', 'k_light')), (x, y, ground0(x, y) + 0.1),
             (rr.uniform(0.9, 1.5), rr.uniform(0.7, 1.1), rr.uniform(0.6, 1.0)), 3000 + k, 9, 0.3,
             (0, 0, a + math.pi / 2 + rr.uniform(-0.2, 0.2)))
    # stacked dry-stone walls lining the cut passage, following the mound's slope
    for sx in (-1, 1):
        y = P0 + 0.2
        while y < PY:
            hgt = mound(sx * NW2, y) + floor_drop(sx * NW, y)
            zf = ground(sx * NW, y)
            ztop = ground(sx * NW2, y) + 0.2
            z = zf - 0.2
            course = 0
            while z < ztop - 0.15:
                ch = rr.uniform(0.6, 0.9)
                ln = rr.uniform(1.3, 2.0)
                xx = sx * (NW + 0.85 + rr.uniform(-0.1, 0.1))
                rock(rr.choice(('k_mid', 'k_dark', 'k_light', 'k_mid')), (xx, y + ln / 2 + (0.5 if course % 2 else 0), z + ch / 2),
                     (1.0, ln / 2 + 0.05, ch / 2 + 0.05), 3100 + int(y * 10) + course * 7 + sx, 8, 0.0, (0, 0, rr.uniform(-0.08, 0.08)))
                z += ch * 0.95
                course += 1
            del hgt
            y += 1.75
        # a flat capstone row along the wall's top
        for k in range(4):
            y0 = P0 + 1.0 + k * 2.3
            rock('k_light', (sx * (NW + 1.0), y0, ground(sx * NW2, y0) + 0.25), (1.2, 1.3, 0.35), 3300 + k + sx * 9, 8, 0.2)
    # the portal: two jambs, a heavy lintel, a darker threshold slab; the dark way in between them
    zf = ground(0, PY - 0.3)
    hj = 4.4
    for sx in (-1, 1):
        hull('k_dark', [(sx * 2.25 + dx, PY - 0.2 + dy, zf - 0.4 + dz) for dx in (-0.75, 0.75) for dy in (-0.6, 0.6)
                        for dz in (0, hj + 0.4)] + [(sx * 2.25, PY - 0.75, zf + hj * 0.6)])
    lz = zf + hj
    hull('k_mid', [(sx * 3.9 + rr.uniform(-0.15, 0.15), PY - 0.25 + dy, lz + dz) for sx in (-1, -0.85, 0.85, 1)
                   for dy in (-0.85, 0.75) for dz in (0, 1.4 if abs(sx) < 1 else 1.2)])
    boxM('mrok', mtx((0, PY - 0.25, zf + hj / 2 - 0.1)), (0, 0, 0), (3.0, 0.2, hj + 0.2))
    boxM('wnetrze', mtx((0, PY - 0.13, zf + 0.6)), (0, 0, 0), (2.4, 0.06, 0.9))   # a faint violet glow low in the dark
    LIGHTS.append(((0, PY - 1.2, zf + 1.2), 90, VIOLET, 12))
    # the Eye carved on the lintel's face, the Arches on the jambs
    sigil('eye', mtx((0, PY - 1.12, lz + 0.12)), 1.25, 'runa', 0.15, 0.0)
    for sx in (-1, 1):
        sigil('arches', mtx((sx * 2.25, PY - 0.82, zf + 1.5)), 1.1, 'runa', 0.14, 0.0)
    rock('k_light', (0, PY - 1.6, zf - 0.15), (2.6, 1.0, 0.3), 3400, 8, 0.2, (0, 0, 0))
    # steps down into the cut: three worn stones
    for k, yy in enumerate((P0 + 0.6, P0 + 3.0, P0 + 5.6)):
        rock('k_mid', (0.2 * math.sin(k), yy, ground(0, yy) - 0.1), (2.3, 0.75, 0.3), 3500 + k, 8, 0.25, (0, 0, 0.05 * k))
    # candles on the passage floor and skulls in niches
    for k, (xx, yy) in enumerate(((-2.4, 4.0), (2.5, 5.8), (-2.5, 8.4), (2.4, 10.4), (-1.9, 10.6))):
        candles(xx, yy + OY, 2 + k % 2, 3600 + k)
    skull((-2.85, 6.8 + OY, ground(-NW, 6.8 + OY) + 1.7), 0.0, 0.45, False)
    skull((2.85, 9.0 + OY, ground(NW, 9.0 + OY) + 2.1), math.pi, 0.45, False)
    # a cairn and the cult's timber totem on the crown
    tz = ground(MC.x, MC.y)
    for k in range(7):
        a = 2 * math.pi * k / 7
        rock(rr.choice(('k_mid', 'k_dark')), (MC.x + 1.6 * math.cos(a), MC.y + 1.6 * math.sin(a), tz + 0.1), (0.8, 0.7, 0.6), 3700 + k, 8, 0.2)
    pole('belki', (MC.x, MC.y, tz - 0.6), (MC.x, MC.y, tz + 8.0), 0.45, 7, 0.36)
    # carved board with the Eye on both faces, a hood-like cap, feathers
    Mb = mtx((MC.x, MC.y, tz + 4.6))
    boxM('deski', Mb, (0, 0, 1.2), (2.6, 0.4, 2.8))
    for face in (-1, 1):
        Mf = Mb @ Matrix.Translation((0, face * 0.2, 0.05))
        if face > 0:
            Mf = Mf @ Matrix.Rotation(math.pi, 4, 'Z')
        sigil('eye', Mf, 2.3, 'runa', 0.2, 0.03)
    hull('belki', [(MC.x + sx * 0.95, MC.y + sy * 0.8, tz + 8.0) for sx in (-1, 1) for sy in (-1, 1)]
         + [(MC.x, MC.y - 0.8, tz + 9.8), (MC.x, MC.y + 0.7, tz + 9.4)])
    for sx in (-1, 1):
        charm((MC.x + sx * 1.0, MC.y - 0.3, tz + 7.9), 2.6, 3800 + sx, 3, 1)
    for sx in (-1, 1):
        charm((MC.x + sx * 1.3, MC.y, tz + 4.5), 1.8, 3810 + sx, 2, 2)
    LIGHTS.append(((MC.x, MC.y - 2.0, tz + 5.5), 40, GREEN, 10))
    # a few small stones and old bones scattered on the slopes
    for k in range(6):
        a = rr.uniform(0.2, math.pi - 0.2) if k % 2 else rr.uniform(math.pi + 0.3, 2 * math.pi - 0.3)
        d = rr.uniform(0.35, 0.85)
        x, y = MC.x + MRX * d * math.cos(a), MC.y + MRY * d * math.sin(a)
        if abs(x) < NW2 + 0.5 and y < PY + 1:
            continue
        rock('k_dark', (x, y, ground(x, y)), (0.6, 0.5, 0.35), 3900 + k, 7, 0.2)


# ---------------------------------------------------------------- gate, banners, extras
def gate():
    # two tall gate stones on the path, their Eye looking at whoever comes up it
    top = []
    for sx in (-1, 1):
        x, y = path_x(GATE_Y) + sx * 4.4, GATE_Y
        M, hh = standing_stone((x, y), -math.pi / 2 + sx * 0.05, 2.7, 1.7, 9.5, 'k_mid' if sx < 0 else 'k_v',
                               ['eye', 'coil'], 4000 + sx, -0.03, 2.0, both=True)
        top.append(M @ Vector((-sx * 0.6, 0, hh - 0.9)))
        candles(x + sx * 1.0, y - 1.4, 3, 4010 + sx)
    LIGHTS.append(((path_x(GATE_Y), GATE_Y - 2.0, ground(0, GATE_Y - 2.0) + 5.0), 50, GREEN, 10))
    # a sagging cord strung between them with bones and feathers hanging from it
    a, b2 = top
    n = 8
    pts = []
    for i in range(n + 1):
        u = i / n
        p = a.lerp(b2, u)
        p.z -= 1.4 * math.sin(math.pi * u)
        pts.append(p)
    for p0, p1 in zip(pts, pts[1:]):
        beam('sznur', p0, p1, 0.08)
    for i in range(1, n):
        if i in (2, 4, 6):
            charm(tuple(pts[i]), 0.6 + 0.5 * (i % 3), 4100 + i, 1, 1)
        else:
            charm_lite(tuple(pts[i]), 0.6 + 0.5 * (i % 3), 4100 + i)


def dead_tree(x, y, seed):
    """A bare dead tree by a hut, hung with charms."""
    rr = random.Random(seed)
    gz = ground(x, y)
    base = Vector((x, y, gz - 0.5))
    top = base + Vector((0.8, -0.4, 11.0))
    pole('belki', base, top, 0.75, 6, 0.2)
    for k, (f, a, L) in enumerate(((0.45, 0.5, 4.2), (0.6, 2.4, 3.6), (0.75, 4.0, 3.0), (0.86, 1.4, 2.2))):
        p = base.lerp(top, f)
        q = p + Vector((math.cos(a) * L, math.sin(a) * L, L * 0.55))
        pole('belki', p, q, 0.28 - 0.04 * k, 5, 0.07)
        charm_lite(tuple(p.lerp(q, 0.7)), 1.3 + 0.4 * (k % 2), seed * 9 + k)
    for k in range(4):
        a = 2 * math.pi * k / 4 + 0.4
        pole('belki', base + Vector((0, 0, 0.6)), base + Vector((math.cos(a) * 2.0, math.sin(a) * 2.0, 0.2)), 0.35, 5, 0.15)


def outcrops():
    """Old grey rock breaking through the upland by the boundary (the ground climbs there)."""
    for k, (x, y, s_) in enumerate(((-46, -38, 2.6), (47, -37, 2.4), (60, 24, 2.8), (-61, 24, 3.0),
                                   (-62, -14, 2.0), (63, -12, 1.8), (-30, -46, 1.5), (30, -47, 1.7), (-16, 46, 2.2))):
        rock(('k_dark', 'k_mid')[k % 2], (x, y, ground(x, y) - 0.4), (s_ * 1.4, s_, s_ * 0.7), 5000 + k, 10, 0.3)
        rock('mech', (x + 0.3, y + 0.2, ground(x, y) - 0.4 + s_ * 0.62), (s_ * 0.9, s_ * 0.7, s_ * 0.2), 5100 + k, 8, 0.3)
    # logs to sit on round the circle and by the fire pits
    for k, (x, y, a) in enumerate(((-15.0, 11.0, 1.2), (15.5, 10.0, -1.1), (-13.5, -1.0, 0.6), (13.0, -2.0, -0.7),
                                   (-43.5, -11.0, 1.4), (-36.6, -17.0, 1.3), (43.6, -12.0, -1.4), (36.4, -18.0, -1.2))):
        g = ground(x, y)
        d = Vector((math.cos(a), math.sin(a), 0)) * 2.2
        pole('belki', Vector((x, y, g + 0.35)) - d, Vector((x, y, g + 0.35)) + d, 0.45, 6)


def _ell_pts(a0, a1, step, rx=PRX, ry=PRY):
    """Points every `step` studs along the boundary ellipse from angle a0 to a1."""
    out = []
    a = a0
    while a < a1:
        out.append((a, rx * math.cos(a), ry * math.sin(a)))
        a += step / math.hypot(rx * math.sin(a), ry * math.cos(a))
    return out


def palisade():
    """Pointed stakes on the front and the sides, rails on the inside, open at the gate and at two side exits."""
    rr = random.Random(88)

    def gap(x, y):
        return abs(x - path_x(y)) < 7.2 and y < 0 or (abs(x) > 48 and abs(y - 3.5) < 4.6)

    for a0, a1 in ((-math.pi / 2 - 1.95, -math.pi / 2), (-math.pi / 2, 0.36)):
        run = []
        for a, x, y in _ell_pts(a0, a1, 1.25):
            if gap(x, y):
                if run:
                    rails(run)
                run = []
                continue
            g = ground(x, y)
            h = rr.uniform(4.4, 6.0)
            out = Vector((math.cos(a) / PRX, math.sin(a) / PRY, 0)).normalized()
            lean = out * rr.uniform(0.0, 0.35)
            r_ = rr.uniform(0.58, 0.7)
            rot = rr.uniform(0, 1.5)
            mat = 'belki' if rr.random() < 0.7 else 'deski2'
            ring0, ring1 = [], []
            for k in range(4):
                an = rot + 2 * math.pi * k / 4
                ring0.append(Vector((x + r_ * math.cos(an), y + r_ * math.sin(an), g - 0.8)))
                ring1.append(Vector((x + lean.x + r_ * 0.9 * math.cos(an), y + lean.y + r_ * 0.9 * math.sin(an), g + h - 1.0)))
            tipv = Vector((x + lean.x * 1.1, y + lean.y * 1.1, g + h))
            for k in range(4):
                k2 = (k + 1) % 4
                mid = (ring0[k] + ring1[k2]) / 2
                oo = mid - Vector((x, y, mid.z))
                quad(mat, [ring0[k], ring0[k2], ring1[k2], ring1[k]], oo)
                tri(mat, [ring1[k], ring1[k2], tipv], oo + Vector((0, 0, 0.6)))
            run.append((x - out.x * 0.55, y - out.y * 0.55, g))
        if run:
            rails(run)
    # taller gate posts with skulls, at the ends of the palisade by the gate
    for sx in (-1, 1):
        x = path_x(GATE_Y) + sx * 7.6
        y = -PRY * math.sqrt(max(0.0, 1 - (x / PRX) ** 2))
        g = ground(x, y)
        pole('belki', (x, y, g - 0.8), (x, y, g + 7.6), 0.55, 6, 0.42)
        skull((x, y - 0.3, g + 7.5), -math.pi / 2, 0.8, True)
        charm_lite((x + sx * 0.5, y - 0.4, g + 6.6), 2.0, 8800 + sx)


def rails(run):
    for i in range(0, len(run) - 1, 6):
        j = min(i + 6, len(run) - 1)
        if j <= i:
            continue
        a, b_ = Vector(run[i]), Vector(run[j])
        for zz in (2.4,):
            beam('belki', (a.x, a.y, a.z + zz), (b_.x, b_.y, b_.z + zz), 0.32)


def boundary_stones():
    """Behind the mound the palisade gives way to a row of old standing stones; every third bears the Eye."""
    rr = random.Random(77)
    k = 0
    for a, x, y in _ell_pts(0.44, math.pi - 0.44, 11.5, PRX - 1.0, PRY - 1.0):
        x += rr.uniform(-0.8, 0.8)
        y += rr.uniform(-0.8, 0.8)
        facing = math.atan2(-y, -x) + rr.uniform(-0.2, 0.2)
        h = rr.uniform(4.0, 6.8)
        marks = ['eye'] if k % 3 == 1 else []
        standing_stone((x, y), facing, rr.uniform(2.0, 2.8), rr.uniform(1.2, 1.6), h, ('k_mid', 'k_dark', 'k_v')[k % 3],
                       marks, 7100 + k, rr.uniform(-0.12, 0.12), 1.6, False, False)
        # a low stone or two between the tall ones
        a2 = a + 4.7 / math.hypot(PRX * math.sin(a), PRY * math.cos(a))
        if a2 < math.pi - 0.44 and k % 2:
            rock('k_dark', ((PRX - 1) * math.cos(a2), (PRY - 1) * math.sin(a2), ground((PRX - 1) * math.cos(a2), (PRY - 1) * math.sin(a2)) + 0.2),
                 (1.1, 0.8, 0.7), 7200 + k, 8, 0.3)
        k += 1


def drying_rack(x, y, ang, seed):
    """Two leaning A-frames and a pole between them, hung with herb bundles, a stretched pelt and a charm."""
    rr = random.Random(seed)
    M = mtx((x, y, ground(x, y)), (0, 0, ang))
    L, hh = 2.4, 3.3
    for sx in (-1, 1):
        apex = M @ Vector((sx * L, 0, hh))
        for sy in (-1, 1):
            q = M @ Vector((sx * L, sy * 1.0, 0))
            pole('belki', (q.x, q.y, ground(q.x, q.y) - 0.3), apex, 0.13, 5, 0.1)
    pole('belki', M @ Vector((-L - 0.4, 0, hh - 0.05)), M @ Vector((L + 0.4, 0, hh - 0.05)), 0.12, 5)
    for k in range(5):
        u = -L + 0.6 + k * (2 * L - 1.2) / 4
        top = M @ Vector((u, 0, hh - 0.15))
        if k == 2:
            # a pelt hung over the pole
            boxM('skora', M, (u, 0, hh - 0.95), (1.4, 0.08, 1.7))
            boxM('skora', M, (u, 0.12, hh - 0.25), (1.3, 0.2, 0.3))
        elif k == 4 and seed % 2:
            charm_lite(tuple(top), 1.4, seed * 3)
        else:
            beam('sznur', top, top - Vector((0, 0, 0.4)), 0.05)
            cyl('lodyga' if k % 2 else 'strzecha2', tuple(top - Vector((0, 0, 1.55))), 0.06, 1.2, 5, rr.uniform(0.3, 0.42))


def firepit(x, y, seed):
    rr = random.Random(seed)
    g = ground(x, y)
    for k in range(7):
        a = 2 * math.pi * k / 7
        rock('k_dark', (x + 1.3 * math.cos(a), y + 1.3 * math.sin(a), g + 0.05), (0.5, 0.42, 0.35), seed + k, 7, 0.2)
    cyl('zar', (x, y, g - 0.05), 1.05, 0.2, 7)
    for k in range(3):
        a = k * 2.1 + rr.uniform(-0.2, 0.2)
        pole('belki', (x + 1.0 * math.cos(a), y + 1.0 * math.sin(a), g + 0.1), (x + 0.15 * math.cos(a), y + 0.15 * math.sin(a), g + 0.9), 0.14, 5)
    for k, (dx, dy, h, r, m) in enumerate(((0, 0, 1.8, 0.5, 'ogien_z'), (0.3, 0.2, 1.1, 0.3, 'ogien_f'), (-0.3, -0.1, 1.2, 0.32, 'ogien_f'))):
        cyl(m, (x + dx, y + dy, g + 0.2), r, h, 5, 0.0, (0, 0, k))
    LIGHTS.append(((x, y, g + 2.2), 160, GREEN, 16))


def plant(x, y, kind, seed):
    rr = random.Random(seed)
    g = ground(x, y) + 0.45
    if kind == 0:
        # pod stalks: thin stems, a glowing pod on each, two broad leaves at the foot
        for k in range(rr.choice((2, 3))):
            a = rr.uniform(0, 6.28)
            h = rr.uniform(1.6, 2.8)
            top = Vector((x + 0.35 * math.cos(a), y + 0.35 * math.sin(a), g + h))
            pole('lodyga', (x, y, g - 0.2), top, 0.08, 4, 0.05)
            rock('pak' if (seed + k) % 3 else 'pak2', top + Vector((0, 0, 0.18)), (0.28, 0.28, 0.36), seed * 7 + k, 7)
        for k in range(2):
            a = rr.uniform(0, 6.28)
            d = Vector((math.cos(a), math.sin(a), 0))
            s_ = Vector((-d.y, d.x, 0))
            c0 = Vector((x, y, g))
            hull('lisc2', [c0 - s_ * 0.1, c0 + s_ * 0.1, c0 + d * 0.7 + s_ * 0.38 + Vector((0, 0, 0.35)),
                           c0 + d * 0.7 - s_ * 0.38 + Vector((0, 0, 0.35)), c0 + d * 1.3 + Vector((0, 0, 0.15)),
                           c0 + d * 0.6 + Vector((0, 0, 0.42))])
    elif kind == 1:
        # a violet head of curled leaves with a pale pod in its heart
        rock('lisc', (x, y, g + 0.1), (0.85, 0.85, 0.5), seed, 9, 0.3)
        rock('pak2', (x, y, g + 0.55), (0.25, 0.25, 0.22), seed + 1, 6)
    else:
        # a tall fiddlehead curling into a spiral at the top
        h = rr.uniform(2.4, 3.2)
        pole('lodyga', (x, y, g - 0.2), (x, y, g + h), 0.11, 4, 0.08)
        a0 = rr.uniform(0, 6.28)
        prev = Vector((x, y, g + h))
        for i in range(1, 6):
            an = a0 + i * 1.15
            p = Vector((x + 0.5 * (1 - i / 6) * math.cos(an), y + 0.5 * (1 - i / 6) * math.sin(an), g + h + 0.3 + 0.35 * math.sin(i * 0.9)))
            beam('lisc', prev, p, 0.12)
            prev = p
        rock('pak', prev, (0.14, 0.14, 0.14), seed + 3, 6)


def garden():
    """A wattle-fenced plot of strange glowing plants in three raised beds, open toward the path."""
    gx, gy = GARDEN
    ang = 0.08
    M = mtx((gx, gy, 0), (0, 0, ang))
    hw, hd = 5.6, 4.2
    rr = random.Random(55)
    # fence posts along the four sides, rails between, a gap on the east side facing the path
    corners = [(-hw, -hd), (hw, -hd), (hw, hd), (-hw, hd)]
    for i in range(4):
        a, b_ = Vector(corners[i]), Vector(corners[(i + 1) % 4])
        n = max(2, int((b_ - a).length / 2.8))
        posts = []
        for k in range(n + 1):
            u = k / n
            if i == 1 and 0.3 < u < 0.7:
                posts.append(None)
                continue
            q = M @ Vector((*(a.lerp(b_, u)), 0))
            g = ground(q.x, q.y)
            pole('belki', (q.x, q.y, g - 0.4), (q.x, q.y, g + rr.uniform(1.5, 1.9)), 0.12, 4, 0.1)
            posts.append((q.x, q.y, g))
        for p0, p1 in zip(posts, posts[1:]):
            if p0 is None or p1 is None:
                continue
            for zz in (0.95,):
                beam('deski2', (p0[0], p0[1], p0[2] + zz), (p1[0], p1[1], p1[2] + zz), 0.1, 0.16)
    # raised beds and their plants
    for j, by in enumerate((-2.6, 0.0, 2.6)):
        c = M @ Vector((-0.6, by, 0))
        g = ground(c.x, c.y)
        hull('ziemia2', [M @ Vector((sx * 4.0, by + sy * 0.9, 0)) + Vector((0, 0, g + (0.45 if abs(sy) < 1 else -0.2)))
                         for sx in (-1, 1) for sy in (-1, -0.6, 0.6, 1)])
        for k in range(4):
            q = M @ Vector((-3.6 + k * 2.2 + rr.uniform(-0.3, 0.3), by + rr.uniform(-0.2, 0.2), 0))
            plant(q.x, q.y, (0, 1, 0, 2, 1, 0, 0, 1, 2, 0, 1, 0)[j * 4 + k], 5600 + j * 10 + k)
    LIGHTS.append(((gx, gy, ground(gx, gy) + 3.5), 60, (0.75, 1.0, 0.5), 12))


def build_model():
    ground_mesh()
    kurhan()
    circle()
    for k in range(4):
        a = -math.pi / 2 + math.radians((50, 130, -50, -130)[k])
        brazier(C.x + 13.0 * math.cos(a), C.y + 13.0 * math.sin(a), 6000 + k)
    for x, y, f, W, D, H, s_, det in HUTS:
        hut(x, y, D2R(f), W, D, H, s_, det)
    x, y, f, W, D, H, s_ = LEADER
    ML = hut(x, y, D2R(f), W, D, H, s_, 1, 'leader')
    q = ML @ Vector((0, -D / 2 - 8.0, 0))
    brazier(q.x, q.y, 6100)
    x, y, f, W, D, H, s_ = HALL
    MH_ = hut(x, y, D2R(f), W, D, H, s_, 1, 'hall')
    # braziers framing the yard before the circle
    for sx in (-1, 1):
        brazier(path_x(-24.0) + sx * 7.5, -24.0, 6300 + sx)
    banner(path_x(-45) - 9.0, -45.0, -math.pi / 2 + 0.15, 9.0, 11, 1)
    banner(path_x(-45) + 9.0, -45.0, -math.pi / 2 - 0.15, 9.0, 12, -1)
    banner(-7.0, P0 + 1.2, -math.pi / 2 + 0.25, 10.0, 13, 1)
    banner(7.0, P0 + 1.2, -math.pi / 2 - 0.25, 10.0, 14, -1)
    q = ML @ Vector((6.5, -D / 2 - 2.0, 0))
    banner(q.x, q.y, D2R(LEADER[2]), 10.5, 15, -1)
    gate()
    palisade()
    boundary_stones()
    garden()
    for k, (x, y, a) in enumerate(RACKS):
        drying_rack(x, y, a, 7300 + k)
    for k, (x, y) in enumerate(FIREPITS):
        firepit(x, y, 7400 + k * 10)
    dead_tree(-23.0, 42.0, 71)
    dead_tree(22.0, 41.0, 72)
    outcrops()


def _face(x, y):
    """Huts look toward the circle (the angle the door faces), with a slight twist."""
    return math.atan2(C.y - y, C.x - x) + 0.12 * (1 if x > 0 else -1)


# ---------------------------------------------------------------- render-only context
CTXBM = {}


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
    if name in EMIT:
        p.inputs['Emission Color'].default_value = (*c, 1)
        p.inputs['Emission Strength'].default_value = EMIT[name]
    return m


def build_objects(store, prefix, pal, coll):
    objs = []
    for mname, b in sorted(store.items()):
        bmesh.ops.remove_doubles(b, verts=b.verts, dist=1e-4)
        me = bpy.data.meshes.new(prefix + mname)
        b.to_mesh(me)
        b.free()
        me.materials.append(material(mname, pal[mname]))
        ob = bpy.data.objects.new(prefix + mname, me)
        coll.objects.link(ob)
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
    stops = [(0.0, '#B07E70'), (0.05, '#8A7E9C'), (0.16, '#46527E'), (0.4, '#263058'), (1.0, '#121830')]
    cr.elements[0].position, cr.elements[0].color = stops[0][0], (*lin(stops[0][1]), 1)
    cr.elements[1].position, cr.elements[1].color = stops[-1][0], (*lin(stops[-1][1]), 1)
    for pos, hx in stops[1:-1]:
        e = cr.elements.new(pos)
        e.color = (*lin(hx), 1)
    bg.inputs['Strength'].default_value = 1.1


def pine(x, y, z, s, k):
    cyl('c_trunk', (x, y, z - 0.5), 0.6 * s, 3.0 * s, 5)
    for rad, zz in ((3.6, 2.0), (2.9, 4.8), (2.1, 7.4), (1.3, 9.8)):
        cyl('c_pine' if k % 2 else 'c_pine2', (x, y, z + zz * s), rad * s, 3.9 * s, 6, 0.0, (0, 0, k * 0.7))


def ctx_h(x, y):
    """The forest floor round the model: the model's own ground under it, slopes climbing away from the clearing."""
    r = math.hypot(x / 71.0, y / 61.0)
    z = ground0(x, y) - 0.45
    if r > 1.0:
        z += (r - 1) * 16 * (0.7 + 0.3 * math.sin(math.atan2(y, x) * 3))
    if y > 62:
        z += (y - 62) * 0.25
    return z


def seg_dist(p, a, b):
    p, a, b = Vector((p[0], p[1])), Vector((a[0], a[1])), Vector((b[0], b[1]))
    d = b - a
    t = max(0.0, min(1.0, (p - a).dot(d) / d.length_squared))
    return (p - (a + d * t)).length


def figure(fx, fy, mat='c_man', hood=False):
    fz = ground(fx, fy)
    box(mat, (fx - 0.3, fy, fz + 1.1), (0.5, 0.6, 2.2))
    box(mat, (fx + 0.3, fy, fz + 1.1), (0.5, 0.6, 2.2))
    box(mat, (fx, fy, fz + 3.1), (1.3, 0.76, 1.8))
    box(mat, (fx - 0.84, fy, fz + 2.95), (0.32, 0.6, 1.9))
    box(mat, (fx + 0.84, fy, fz + 2.95), (0.32, 0.6, 1.9))
    box(mat, (fx, fy, fz + 4.5), (0.8, 0.8, 1.0))
    if hood:
        # a hooded robe (a cultist stand-in): a cone over the body
        cyl(mat, (fx, fy, fz), 1.0, 4.6, 6, 0.25)
        cyl(mat, (fx, fy, fz + 4.0), 0.6, 1.4, 6, 0.0)


def context_scene(figs, cultists):
    global BM
    keep = BM
    BM = CTXBM
    rr = random.Random(7)
    # the forest floor round the clearing (a coarse heightfield just under the model's edges)
    b = bmesh.new()
    S, N = 320.0, 96
    vs = []
    for j in range(N + 1):
        row = []
        for i in range(N + 1):
            x, y = -S + 2 * S * i / N, -S + 2 * S * j / N
            row.append(b.verts.new((x, y, ctx_h(x, y) + rr.uniform(-0.2, 0.2))))
        vs.append(row)
    for j in range(N):
        for i in range(N):
            b.faces.new((vs[j][i], vs[j][i + 1], vs[j + 1][i + 1], vs[j + 1][i]))
    bmesh.ops.triangulate(b, faces=b.faces)
    merge(b, 'c_ground')
    # pines on the slopes round the clearing (more behind the mound), some dead trees
    for k in range(230):
        a = rr.uniform(0, 2 * math.pi)
        rx = rr.uniform(1.1, 3.0)
        x, y = 72 * rx * math.cos(a), 62 * rx * math.sin(a)
        if y < -60 and abs(x) < 14 + (-y - 60) * 0.35:
            continue          # keep the path's way open
        if any(seg_dist((x, y), cam, tgt) < 16 or math.hypot(x - cam[0], y - cam[1]) < 34 for cam, tgt, *_ in SHOTS[:3]):
            continue          # and the cameras' view
        z = ctx_h(x, y)
        pine(x, y, z, rr.uniform(1.5, 2.6), k)
    # far snowy peaks
    for k in range(10):
        x = -460 + k * 100 + rr.uniform(-25, 25)
        y = 720 + rr.uniform(-40, 80)
        h = rr.uniform(140, 200)
        r = rr.uniform(90, 130)
        cyl('c_far' if k % 2 else 'c_far2', (x, y, 0), r, h, 5, 0.0, (0, 0, rr.uniform(0, 3)))
        cyl('c_snow', (x, y, h * 0.7 - 0.5), r * 0.31, h * 0.3 + 0.6, 5, 0.0, (0, 0, 0))
    for fx, fy in figs:
        figure(fx, fy)
    for fx, fy in cultists:
        figure(fx, fy, 'c_cult', True)
    BM = keep


SHOTS = [
    # (1) approach through the gate, eye height a little above the player
    ((-7.0, -79.0, 0.0), (2.0, -8.0, 5.0), 25, 12.5),
    # (2) 3/4 game camera from above, the whole settlement
    ((-46.0, -102.0, 0.0), (3.0, 3.0, 0.0), 28, 70.0),
    # (3) player eye in the west lane, looking up it to the leader's hut and the mound
    ((-37.0, -36.0, 0.0), (-36.0, 20.0, 5.5), 22, 5.4),
    # (4) plan straight down (orthographic), for the montage
    ((0.0, 0.0, 0.0), (0.0, 0.0, 0.0), 0, 200.0),
]
FIGS = [(-38.5, -27.0), (2.5, -49.0)]
CULT = [(-4.8, 12.2), (4.9, 11.8), (0.2, 15.0), (-40.0, -10.0), (-37.0, -16.5), (36.0, 22.0), (-36.0, 27.0)]


def render_all():
    sc = bpy.context.scene
    sc.render.engine = 'CYCLES'
    sc.cycles.device = 'CPU'
    sc.cycles.samples = SAMPLES
    sc.cycles.use_denoising = True
    sc.cycles.max_bounces = 4
    sc.render.threads_mode = 'FIXED'
    sc.render.threads = int(arg('--threads', '1'))
    sc.render.resolution_x, sc.render.resolution_y = 1280, 800
    sc.render.resolution_percentage = int(arg('--pct', '100'))
    sc.view_settings.view_transform = 'AgX'
    sc.view_settings.look = 'AgX - Medium High Contrast'
    sc.view_settings.exposure = float(arg('--exposure', '1.05'))
    setup_world()
    sun = bpy.data.objects.new('sun', bpy.data.lights.new('sun', 'SUN'))
    sun.data.energy = 2.2
    sun.data.color = (1.0, 0.6, 0.42)
    sun.data.angle = 0.05
    sun.rotation_euler = Euler((math.radians(72), 0, math.radians(-40)), 'XYZ')
    sc.collection.objects.link(sun)
    fill = bpy.data.objects.new('fill', bpy.data.lights.new('fill', 'SUN'))
    fill.data.energy = 1.0
    fill.data.color = (0.55, 0.65, 1.0)
    fill.rotation_euler = Euler((math.radians(40), 0, math.radians(150)), 'XYZ')
    sc.collection.objects.link(fill)
    for i, (p, wgt, col, rng) in enumerate(LIGHTS):
        L = bpy.data.lights.new('pt%d' % i, 'POINT')
        L.energy = wgt
        L.color = col
        L.shadow_soft_size = 0.5
        o = bpy.data.objects.new('pt%d' % i, L)
        o.location = p
        sc.collection.objects.link(o)
    cam = bpy.data.objects.new('cam', bpy.data.cameras.new('cam'))
    sc.collection.objects.link(cam)
    sc.camera = cam
    only = [int(c) for c in arg('--shots', '1234')]
    for i, (loc, tgt, lens, eye) in enumerate(SHOTS, 1):
        if i not in only:
            continue
        cam.location = loc
        sc.view_settings.exposure = float(arg('--exposure', '1.05')) + (0.9 if i == 4 else 0.0)
        for o in bpy.data.objects:
            if o.name.startswith('ctx_c_pine') or o.name.startswith('ctx_c_trunk'):
                o.hide_render = (i == 4)
        sun.rotation_euler = Euler((math.radians(28 if i == 4 else 72), 0, math.radians(-40)), 'XYZ')
        if i == 4:
            cam.location.z = eye
            cam.rotation_euler = (0, 0, 0)
            cam.data.type = 'ORTHO'
            cam.data.ortho_scale = 150.0
            sc.render.resolution_x, sc.render.resolution_y = 1000, 860
        else:
            cam.data.type = 'PERSP'
            sc.render.resolution_x, sc.render.resolution_y = 1280, 800
            cam.location.z = ground(loc[0], loc[1]) + eye
            look_at(cam, tgt)
            cam.data.lens = lens
        cam.data.clip_end = 4000
        sc.render.filepath = os.path.join(HERE, '%s_%d.png' % (VER, i))
        bpy.ops.render.render(write_still=True)
        print('RENDER', sc.render.filepath)


def main():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    build_model()
    sc = bpy.context.scene
    model = bpy.data.collections.new('osada_kultystow')
    sc.collection.children.link(model)
    objs = build_objects(BM, 'kult_', PAL, model)
    bpy.context.view_layer.update()
    n = tris(objs)
    co = [(o.matrix_world @ v.co) for o in objs for v in o.data.vertices]
    print('TRIS', n, 'OBJECTS', len(objs), 'BBOX', [round(min(c[i] for c in co), 1) for i in range(3)],
          [round(max(c[i] for c in co), 1) for i in range(3)])
    for o in sorted(objs, key=lambda o: -tris([o])):
        print('  ', o.name, tris([o]))
    # the 1-stud marker cube at the origin (tools/studio/sort_imports.luau files the import by it)
    cube = bpy.data.meshes.new(MARKER)
    cb = bmesh.new()
    bmesh.ops.create_cube(cb, size=1.0)
    cb.to_mesh(cube)
    cb.free()
    marker = bpy.data.objects.new(MARKER, cube)
    model.objects.link(marker)
    for o in objs + [marker]:
        o.select_set(True)
    bpy.context.view_layer.objects.active = objs[0]
    glb = os.path.join(HERE, VER + '.glb')
    bpy.ops.export_scene.gltf(filepath=glb, use_selection=True, export_yup=True, export_apply=True,
                              export_format='GLB', export_materials='EXPORT')
    print('GLB', glb, os.path.getsize(glb))
    bpy.data.objects.remove(marker)
    print('LIGHTS (blender xyz, W, colour, game range)')
    for p, w, col, rng in LIGHTS:
        print('  ', tuple(round(c, 1) for c in p), w, tuple(round(c, 2) for c in col), rng)
    if RENDER:
        context_scene(FIGS, CULT)
        ctxc = bpy.data.collections.new('scena')
        sc.collection.children.link(ctxc)
        build_objects(CTXBM, 'ctx_', CTX, ctxc)
        render_all()


main()
