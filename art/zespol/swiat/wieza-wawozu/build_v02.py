"""Wieża strażnicy Wilczego Wąwozu v02 (swiat.wieza-wawozu): watchtower and gatehouse at the gorge pass
Łąki -> Mroczny Bór (lvl 20).

v02 (after the owner's 51/100 on v01): one clear subject, warm readable materials, no rock walls in the model.
A proud square stone tower (city wall kit stone) with a ruined crown: the back and left battlements still stand with
merlons, the front-right corner has fallen, and the garrison patched a timber lookout with a little red-roofed
shelter over the gap. The signal brazier burns on the highest standing corner. A sturdy half-timbered gatehouse
(warm oak, light plaster, red shingle roof) spans the road from the tower to a stone pier; a carved wolf head over the
passage, gold-wolf-on-navy banners (invented heraldry) on the tower and the pier. Outside the gate a guard hut with a
weapon rack, a firewood stack, a barrel and a bench; two lantern posts along the road.

Units: 1 Blender unit = 1 stud. Origin = road centre under the gate, road level. Road along Y; players come from
the Meadows at -Y (front faces -Y) and go on to the Forest at +Y. Blender Z up, GLB Y up. One mesh per material,
named wieza_<material>. Passage: 17.6 between the gate posts (x -8.8..8.8), 16 under the lintel, >= 14 clear at x +-8
under the knee braces.

    /tmp/bpyenv/bin/python build.py --ver v02 [--no-render] [--samples 32] [--shots 123]

Writes <ver>.glb and <ver>_1.png (approach along the road), <ver>_2.png (3/4 from above), <ver>_3.png (player
height under the gate, 5-stud figure). Ground, road, hills, pines, mountains and figure are render-only.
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
SAMPLES = int(arg('--samples', '32'))
RENDER = '--no-render' not in argv

# stone = city wall kit (KitColors city_wall_02 / city_tower_02); wood lighter and warmer than v01 (owner: the gate
# read as a dark mass); roof = the windmill's red shingle (rated 100); plaster = windmill 'jasne'
PAL = {
    'k_mid': '#8E8C88', 'k_light': '#A7A49D', 'k_dark': '#5E5C59', 'k_v': '#9A968E', 'fuga': '#3F3D3A',
    'mech': '#3F6136', 'mech2': '#4F6E3C', 'zacieki': '#6E6B66', 'skala': '#77736B',
    'drewno': '#6E4A2E', 'deski': '#8A6240', 'belki': '#4E3422', 'rzezba': '#B08250', 'tynk': '#D8CFBC',
    'dach': '#7A3F2E', 'listwy': '#552C21', 'kora': '#5A4130', 'sloj': '#C9A574',
    'metal': '#2A2A2E', 'zloto': '#C9A050', 'sztandar': '#1E2A44', 'ogien': '#FFB35C', 'plomien': '#FF7A1F',
    'szczelina': '#14161E', 'okno': '#F4B862',
}
EMIT = {'ogien': 1.6, 'plomien': 0.9, 'okno': 1.4}
ROUGH = {'metal': 0.45, 'zloto': 0.4, 'sztandar': 0.9}
# render-only context colours (style C terrain)
CTX = {'c_rock': '#6A6862', 'c_rock2': '#5C5B57', 'c_grass': '#557A45', 'c_grass2': '#4A6E3D', 'c_hill': '#4E7040',
       'c_ground': '#5F5242', 'c_cobble': '#8A867E', 'c_cobble2': '#77736C', 'c_pine': '#24442F', 'c_pine2': '#2B4C35',
       'c_trunk': '#3A2D22', 'c_snow': '#DCE5F0', 'c_far': '#3A4660', 'c_far2': '#465373', 'c_man': '#3C4560'}

R = random.Random(20261217)


def lin(h):
    h = h.lstrip('#')
    out = []
    for i in (0, 2, 4):
        c = int(h[i:i + 2], 16) / 255
        out.append(c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4)
    return out


# ---------------------------------------------------------------- geometry store: one bmesh per material
BM = {}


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


def beam(m, a, b_, t, w=None):
    """A square timber from point a to point b, t thick (w wide)."""
    a, b_ = Vector(a), Vector(b_)
    d = b_ - a
    L = d.length
    w = w or t
    q = d.to_track_quat('Z', 'Y')
    M = Matrix.Translation((a + b_) / 2) @ q.to_matrix().to_4x4()
    hx, hy = w / 2, t / 2
    pts = [(sx * hx, sy * hy, sz * L / 2) for sx in (-1, 1) for sy in (-1, 1) for sz in (-1, 1)]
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


def rock(m, c, s, seed, n=13, flat=0.0):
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


# ---------------------------------------------------------------- heraldry: front-facing wolf head
WOLF_R = [(0.0, 0.36), (0.18, 0.52), (0.46, 1.16), (0.60, 0.50), (0.82, 0.34), (0.66, 0.12), (0.62, -0.12),
          (0.34, -0.30), (0.17, -0.86), (0.0, -0.98)]
WOLF = WOLF_R + [(-x, z) for x, z in reversed(WOLF_R[1:-1])]
EAR_IN = [(0.27, 0.58), (0.45, 0.98), (0.52, 0.54)]
EYE = [(0.12, 0.14), (0.42, 0.26), (0.34, 0.06)]
NOSE = [(-0.13, -0.72), (0.13, -0.72), (0.0, -0.92)]


def wolf_emblem(c, size, face_rot, depth=0.08, gold='zloto', dark='sztandar'):
    """Gold wolf head + dark eyes/ears/nose, facing the local -Y of face_rot (both sides)."""
    M = mtx(c, face_rot) @ Matrix.Scale(size, 4)
    prism(gold, WOLF, depth / size, M)
    for sx in (1, -1):
        for shape in (EAR_IN, EYE):
            pts = [(sx * x, z) for x, z in shape]
            if sx < 0:
                pts.reverse()
            prism(dark, pts, depth / size + 0.06, M)
    prism(dark, NOSE, depth / size + 0.06, M)


def banner(c, w, h, face_rot, emblem=True, tails=True):
    """A hanging banner: navy cloth with a swallowtail, gold rod and edging, the wolf head. Top centre at c."""
    t = 0.5 if tails else 0.0
    out = [(-w / 2, 0), (w / 2, 0), (w / 2, -h), (0, -h + 1.2 * t * w / 2) if tails else (w / 2, -h), (-w / 2, -h)]
    if not tails:
        out = [(-w / 2, 0), (w / 2, 0), (w / 2, -h), (-w / 2, -h)]
    M = mtx(c, face_rot)
    prism('sztandar', out, 0.18, M)
    # rod + finials
    beam('metal', M @ Vector((-w / 2 - 0.5, 0, 0.15)), M @ Vector((w / 2 + 0.5, 0, 0.15)), 0.3)
    for sx in (-1, 1):
        hull('zloto', [M @ Vector(p) for p in [(sx * (w / 2 + 0.5), 0, 0.5), (sx * (w / 2 + 0.75), 0, 0.15),
                                                (sx * (w / 2 + 0.5), 0.2, 0.15), (sx * (w / 2 + 0.5), -0.2, 0.15),
                                                (sx * (w / 2 + 0.5), 0, -0.2)]])
    # gold edging: top band and side strips
    e = 0.22
    prism('zloto', [(-w / 2, -0.25), (w / 2, -0.25), (w / 2, -0.25 - e), (-w / 2, -0.25 - e)], 0.24, M)
    for sx in (-1, 1):
        x0 = sx * (w / 2 - 0.2)
        prism('zloto', [(x0 - e / 2, -0.25), (x0 + e / 2, -0.25), (x0 + e / 2, -h + 0.1), (x0 - e / 2, -h + 0.1)][::1 if sx > 0 else 1], 0.24, M)
    if emblem:
        wolf_emblem(M @ Vector((0, 0, -h * 0.42)), w * 0.34, face_rot, depth=0.28)


def lantern(c, bracket=None, size=1.0, light=True):
    x, y, z = c
    s = size
    if bracket is not None:
        bx, by, bz = bracket
        beam('metal', (bx, by, bz + 0.9 * s), (x, y, bz + 0.9 * s), 0.22 * s)
        beam('metal', (bx, by, bz - 0.4 * s), (x + (bx - x) * 0.2, y + (by - y) * 0.2, bz + 0.9 * s), 0.18 * s)
        beam('metal', (x, y, bz + 0.9 * s), (x, y, z + 0.95 * s), 0.12 * s)
    cyl('metal', (x, y, z + 0.55 * s), 0.62 * s, 0.45 * s, 4, 0.12 * s, (0, 0, math.pi / 4))  # cap
    box('ogien', (x, y, z), (0.7 * s, 0.7 * s, 1.0 * s))
    for dx in (-1, 1):
        for dy in (-1, 1):
            box('metal', (x + dx * 0.38 * s, y + dy * 0.38 * s, z), (0.12 * s, 0.12 * s, 1.1 * s))
    box('metal', (x, y, z - 0.6 * s), (0.85 * s, 0.85 * s, 0.2 * s))
    if light:
        LIGHTS.append(((x, y, z), 260 * s * s, 18))


LIGHTS = []



# ---------------------------------------------------------------- layout
TX, TY, TH = -18.0, 0.0, 6.0          # tower centre and half width (12 x 12): x -24..-12, y -6..6
SHAFT = 33.0                          # top of the solid shaft (corbel course on top)
POST_X, POST_Y, POST_T = 9.7, 3.4, 1.8  # gate posts: inner faces at x +-8.8
LINTEL = 16.0                         # underside of the lintel
FLOOR = 17.4                          # upper storey floor
WALL_TOP = 24.6                       # upper storey wall plate
GX0, GX1 = -12.0, 13.8                # gatehouse from the tower face to the right pier's outer face
PIER0 = 10.6                          # right stone pier x 10.6..13.8
GY = 4.4                              # gatehouse upper walls y -4.4..4.4 (front jettied to -5.0)
JET = 5.0


def masonry_face(x0, x1, z0, z1, axis, fixed, out, n, seed, skip=()):
    """Stone patches on a wall face: axis 'x' = face perpendicular to Y at y=fixed, outward sign out."""
    rr = random.Random(seed)
    for _ in range(n):
        w = rr.uniform(1.6, 3.0)
        hgt = rr.choice((1.0, 1.2, 1.4))
        u = rr.uniform(x0 + w / 2 + 0.3, x1 - w / 2 - 0.3)
        z = round(rr.uniform(z0 + 0.8, z1 - 0.8) / 1.4) * 1.4
        if any(a0 - w / 2 < u < a1 + w / 2 and b0 < z < b1 for a0, a1, b0, b1 in skip):
            continue
        m = rr.choice(('k_light', 'k_light', 'k_v', 'k_dark'))
        d = rr.uniform(0.12, 0.22)
        if axis == 'x':
            box(m, (u, fixed + out * d / 2, z), (w, d, hgt))
        else:
            box(m, (fixed + out * d / 2, u, z), (d, w, hgt))


def quoins(cx, cy, z0, z1, sx, sy, seed):
    rr = random.Random(seed)
    z, i = z0, 0
    while z < z1 - 0.6:
        hgt = min(1.5, z1 - z)
        lx, ly = (2.6, 1.5) if i % 2 == 0 else (1.5, 2.6)
        m = 'k_light' if rr.random() < 0.85 else 'k_v'
        box(m, (cx - sx * (lx / 2 - 0.25), cy - sy * (ly / 2 - 0.25), z + hgt / 2), (lx, ly, hgt - 0.12))
        z += hgt
        i += 1


def slit(c, face, h=3.0):
    """Arrow slit; face = (nx, ny) outward normal."""
    nx, ny = face
    x, y, z = c
    rot = (0, 0, 0) if ny else (0, 0, math.pi / 2)
    off = Vector((nx, ny, 0)) * 0.12
    box('szczelina', Vector(c) + off, (0.45, 0.2, h), rot)
    box('szczelina', Vector(c) + off + Vector((0, 0, 0.3)), (1.3, 0.2, 0.4), rot)
    for dz in (-h / 2 - 0.35, h / 2 + 0.35):
        box('k_light', Vector((x, y, z + dz)) + off * 1.4, (1.8, 0.3, 0.7), rot)
    for du in (-0.7, 0.7):
        d = Vector((du, 0, 0)) if ny else Vector((0, du, 0))
        box('k_light', Vector(c) + d + off * 1.4, (0.5, 0.3, h), rot)


def lit_window(c, face, w=1.8, h=2.6):
    """A small warm window in a stone wall with a light stone surround, a sill and a round head."""
    nx, ny = face
    rot = (0, 0, 0) if ny else (0, 0, math.pi / 2)
    off = Vector((nx, ny, 0))
    C = Vector(c)
    box('okno', C + off * 0.1, (w, 0.2, h), rot)
    box('belki', C + off * 0.22, (0.22, 0.2, h), rot)
    box('belki', C + off * 0.22 + Vector((0, 0, 0.2)), (w, 0.2, 0.22), rot)
    for du in (-1, 1):
        d = Vector((du * (w / 2 + 0.3), 0, 0)) if ny else Vector((0, du * (w / 2 + 0.3), 0))
        box('k_light', C + d + off * 0.2, (0.6, 0.35, h + 0.4), rot)
    box('k_light', C + off * 0.25 + Vector((0, 0, h / 2 + 0.45)), (w + 1.4, 0.4, 0.8), rot)
    box('k_dark', C + off * 0.4 + Vector((0, 0, -h / 2 - 0.25)), (w + 1.2, 0.8, 0.45), rot)


def tower():
    x0, x1, y0, y1 = TX - TH, TX + TH, TY - TH, TY + TH
    # battered plinth and a moss ledge
    hull('k_dark', [(x0 - 1.4, y0 - 1.4, -2.0), (x1 + 1.0, y0 - 1.4, -2.0), (x1 + 1.0, y1 + 1.4, -2.0),
                    (x0 - 1.4, y1 + 1.4, -2.0), (x0 - 0.35, y0 - 0.35, 3.6), (x1 + 0.2, y0 - 0.35, 3.6),
                    (x1 + 0.2, y1 + 0.35, 3.6), (x0 - 0.35, y1 + 0.35, 3.6)])
    boxr('k_v', x0 - 0.6, x1 + 0.3, y0 - 0.6, y1 + 0.6, 3.6, 4.3)
    for i in range(6):
        box(R.choice(('mech', 'mech2')), (R.uniform(x0, x1 - 2), y0 - 0.45, 4.35), (R.uniform(1.5, 3.0), 0.5, 0.22))
    boxr('k_mid', x0, x1, y0, y1, 3.6, 24.0)
    # one string course
    for z in (18.0,):
        boxr('k_dark', x0 - 0.3, x1 + 0.05, y0 - 0.3, y1 + 0.3, z, z + 0.7)
    for cx, sx in ((x0, -1), (x1, 1)):
        for cy, sy in ((y0, -1), (y1, 1)):
            if cx == x1 and cy == y1:
                continue                                      # hidden behind the gatehouse
            quoins(cx + sx * 0.25, cy + sy * 0.25, 4.3, 24.0 if (cx == x1 and cy == y0) else SHAFT, sx, sy,
                   int(cx * 7 + cy * 3))
    door = (TX - 2.6, TX + 2.6, 3, 10.5)
    ban = (TX - 3.8, TX + 2.6, 17, 30)
    brk = (TX - 1.5, x1, 23, 40)
    win = (TX + 1.6, TX + 5.2, 9.5, 15)
    masonry_face(x0, x1, 4.3, SHAFT, 'x', y0, -1, 34, 11, skip=(door, ban, win, brk))
    masonry_face(y0, y1, 4.3, SHAFT, 'y', x0, -1, 22, 13)
    masonry_face(x0, x1, 4.3, 31.0, 'x', y1, 1, 14, 14)
    masonry_face(y0, y1, 24.6, 31.0, 'y', x1, 1, 4, 12, skip=((y0, y0 + 9, 23, 40),))
    slit((TX - 3.8, y0, 12.0), (0, -1), 2.6)
    slit((x0, TY, 11.0), (-1, 0))
    slit((x0, TY + 2.0, 24.0), (-1, 0))
    slit((TX + 2.0, y1, 20.0), (0, 1))
    lit_window((TX + 3.4, y0, 12.2), (0, -1))
    # big banner on the approach face
    banner((TX - 0.6, y0 - 0.35, 29.4), 4.6, 11.2, (0, 0, 0))
    # ground door: arched stone frame, plank leaf (warm), iron bands, steps
    dy = y0
    boxr('szczelina', TX - 1.9, TX + 1.9, dy - 0.1, dy + 0.3, 3.6, 10.0)
    for i in range(5):
        u = TX - 1.6 + i * 0.8
        boxr('deski' if i % 2 else 'drewno', u - 0.38, u + 0.38, dy - 0.32, dy, 3.7, 9.4 + (0.4 if i in (1, 2, 3) else 0))
    for z in (5.0, 8.0):
        boxr('metal', TX - 1.8, TX + 1.8, dy - 0.45, dy - 0.25, z, z + 0.35)
    box('metal', (TX + 1.1, dy - 0.5, 6.6), (0.35, 0.25, 0.6))
    n = 7
    for i in range(n):
        a = math.pi * (i + 0.5) / n
        cx, cz = TX + 2.6 * math.cos(a), 9.0 + 2.0 * math.sin(a)
        box('k_light' if i != 3 else 'k_v', (cx, dy - 0.25, cz), (1.0 if i != 3 else 1.3, 0.6, 1.5 if i != 3 else 1.9),
            (0, -(a - math.pi / 2), 0))
    for sx in (-1, 1):
        for j in range(3):
            box('k_light', (TX + sx * 2.45, dy - 0.25, 4.4 + j * 1.6), (0.9 + (j % 2) * 0.4, 0.6, 1.5))
    boxr('k_dark', TX - 2.6, TX + 2.6, dy - 1.6, dy, 2.8, 3.65)
    boxr('k_dark', TX - 3.0, TX + 3.0, dy - 2.6, dy - 1.2, 1.9, 2.85)
    boxr('k_dark', TX - 3.4, TX + 3.4, dy - 3.6, dy - 2.2, 0.9, 1.95)
    lantern((TX - 3.8, dy - 1.0, 8.6), bracket=(TX - 3.8, dy, 8.8))

    # ---- the broken crown. Above z 24 the shaft is a grid of 1.5 columns: the front-right (SE) corner has
    # broken away in a stepped breach down to ~25; the rest stands to the corbel course with battlements on top.
    top0 = SHAFT + 0.9
    n, c = 8, 1.5
    full = {}
    for i in range(n):
        for j in range(n):
            u, v = (i + 0.5) / n, 1 - (j + 0.5) / n
            sb = u + v
            h = SHAFT
            if sb > 1.35:
                h = max(24.6, SHAFT - (sb - 1.35) * 17 + random.Random(i * 31 + j).uniform(-0.7, 0.5))
            full[i, j] = h >= SHAFT
            cx, cy = x0 + (i + 0.5) * c, y0 + (j + 0.5) * c
            boxr('k_mid' if (i + j) % 4 else 'k_v', cx - c / 2, cx + c / 2, cy - c / 2, cy + c / 2, 24.0, h)
            if not full[i, j]:
                box('k_light', (cx, cy, h + 0.05), (c - 0.1, c - 0.1, 0.2))     # bright broken edge
                if (i + 2 * j) % 3 == 0:      # loose broken blocks on the steps
                    box('k_light', (cx, cy, h + 0.3), (1.2, 1.0, 0.6), (0.15, -0.2, (i + j) * 0.7))
                elif (i + j) % 3 == 1:
                    box('mech2', (cx, cy, h + 0.08), (1.3, 1.3, 0.18))
    # corbel course + crown walls only where the shaft is whole
    T = 1.6
    def crown_cell(i, j, hgt, crenel, out):
        cx, cy = x0 + (i + 0.5) * c, y0 + (j + 0.5) * c
        ox, oy = out
        boxr('k_dark', cx - c / 2 - (0.35 if ox < 0 and i == 0 else 0) + (0 if ox <= 0 else 0),
             cx + c / 2 + (0.35 if ox > 0 else 0), cy - c / 2 - (0.35 if oy < 0 else 0),
             cy + c / 2 + (0.35 if oy > 0 else 0), SHAFT, top0)
        if ox:
            box('k_dark', (cx + ox * 0.15, cy, SHAFT - 0.6), (0.3, 0.7, 1.2))
        if oy:
            box('k_dark', (cx, cy + oy * 0.15, SHAFT - 0.6), (0.7, 0.3, 1.2))
        wx = (cx - c / 2, cx + c / 2) if not ox else ((x0, x0 + T) if ox < 0 else (x1 - T, x1))
        wy = (cy - c / 2, cy + c / 2) if not oy else ((y0, y0 + T) if oy < 0 else (y1 - T, y1))
        hh = hgt - (1.6 if crenel else 0)
        boxr('k_mid' if (i * 3 + j) % 5 else 'k_v', wx[0], wx[1], wy[0], wy[1], top0, top0 + hh)
        box('k_light', ((wx[0] + wx[1]) / 2, (wy[0] + wy[1]) / 2, top0 + hh + 0.15),
            (wx[1] - wx[0] + (0 if crenel else 0.3), wy[1] - wy[0] + (0 if crenel else 0.3), 0.3))
    for j in range(n):                                    # W wall (front to back), high at the front
        if full[0, j]:
            crown_cell(0, j, 7.4 - 0.45 * j, j % 3 == 2, (-1, 0))
    for i in range(1, n):                                 # N wall
        if full[i, n - 1]:
            crown_cell(i, n - 1, 4.6 - 0.12 * i + (0.6 if i == 1 else 0), i % 3 == 0, (0, 1))
    for i in range(1, n):                                 # S wall, up to the breach (stepping down)
        if full[i, 0]:
            crown_cell(i, 0, (0, 7.2, 4.6)[i] if i < 3 else 1.0, False, (0, -1))
    for j in range(1, n - 1):                             # E wall: low broken stumps where it still stands
        if full[n - 1, j]:
            crown_cell(n - 1, j, 1.0 + 0.4 * (j % 2), False, (1, 0))
    # the SW corner stands as a solid stump with the signal brazier on top
    CH = 9.4
    boxr('k_mid', x0 - 0.15, x0 + 3.1, y0 - 0.15, y0 + 3.1, top0, top0 + CH)
    quoins(x0 - 0.05, y0 - 0.05, top0, top0 + CH, -1, -1, 77)
    boxr('k_dark', x0 - 0.6, x0 + 3.55, y0 - 0.6, y0 + 3.55, top0 + CH, top0 + CH + 0.7)
    for i in range(3):
        box('k_dark', (x0 + 0.5 + i * 1.05, y0 - 0.4, top0 + CH - 0.4), (0.6, 0.5, 0.8))
        box('k_dark', (x0 - 0.4, y0 + 0.5 + i * 1.05, top0 + CH - 0.4), (0.5, 0.6, 0.8))
    brazier((x0 + 1.5, y0 + 1.5, top0 + CH + 0.7), 1.15)
    # cracks running down from the breach on the front and the road side
    for (u, z, w, h) in ((x0 + 6.3, 30.0, 0.4, 1.4), (x0 + 6.0, 28.6, 0.4, 1.4), (x0 + 6.4, 27.2, 0.4, 1.4),
                         (x0 + 8.6, 23.4, 1.4, 0.9), (x0 + 10.2, 22.6, 1.0, 1.0), (x0 + 9.4, 21.6, 0.4, 1.2)):
        box('fuga', (u, y0 - 0.06, z), (w, 0.2, h))
    for (v, z, w, h) in ((y0 + 8.4, 30.2, 0.4, 1.4), (y0 + 8.0, 28.8, 0.4, 1.2)):
        box('fuga', (x1 + 0.06, v, z), (0.2, w, h))
    # moss tufts on the corbel course
    for k in range(3):
        box(R.choice(('mech', 'mech2')), (R.uniform(x0, x0 + 4), y0 - 0.5, top0 + 0.05), (R.uniform(0.8, 1.6), 0.6, 0.25))
    # rubble from the fallen corner at the foot of the tower and by the road
    for k in range(10):
        box(R.choice(('k_mid', 'k_v', 'k_light')), (x1 - R.uniform(0, 7), y0 - R.uniform(4.6, 8.5), 0.2),
            (R.uniform(0.9, 1.7), R.uniform(0.8, 1.3), R.uniform(0.7, 1.1)),
            (R.uniform(-0.4, 0.4), R.uniform(-0.4, 0.4), R.uniform(0, 3)))
    return top0


def brazier(c, s=1.0):
    """Iron signal bowl on a short stand with three chunky flame tongues; a strong warm point light."""
    x, y, z = c
    cyl('metal', (x, y, z), 0.5 * s, 1.0 * s, 6, 0.4 * s)
    cyl('metal', (x, y, z + 1.0 * s), 0.8 * s, 1.1 * s, 8, 1.6 * s)
    for k in range(8):
        a = k * math.pi / 4
        box('metal', (x + 1.6 * s * math.cos(a), y + 1.6 * s * math.sin(a), z + 2.25 * s), (0.25 * s, 0.25 * s, 0.6 * s))
    for (dx, dy, h, r) in ((0, 0, 3.6, 1.0), (0.6, -0.5, 2.6, 0.7), (-0.6, 0.4, 2.4, 0.7), (0.2, 0.7, 2.0, 0.55)):
        cyl('plomien', (x + dx * s, y + dy * s, z + 1.8 * s), r * s, h * s, 5, 0.0, (0, 0, k + dx))
    LIGHTS.append(((x, y, z + 3.5 * s), 2600 * s, 60))


def lookout(top0):
    """Timber lookout patched over the fallen front-right corner: deck on joists and struts, a railing,
    a little gabled shelter with a red shingle roof facing the road, and the wolf pennant pole."""
    x0, x1, y0, y1 = TX - TH, TX + TH, TY - TH, TY + TH
    fz = top0 + 1.3
    fx0, fx1, fy0, fy1 = TX - 1.5, x1 + 2.5, TY - 1.8, y1 - 1.6
    # joists sticking out past the deck (beam ends read as patched work)
    for k in range(5):
        y = fy0 + 0.6 + k * (fy1 - fy0 - 1.2) / 4
        boxr('belki', fx0 - 0.3, fx1 + 0.5, y - 0.45, y + 0.45, fz - 1.2, fz - 0.35)
    # posts standing in the breach, with braces, carrying the deck
    for (px, py, pz) in ((x1 - 1.0, fy0 + 0.6, 26.0), (TX + 1.6, fy0 + 0.6, 30.0), (x1 + 1.8, fy0 + 0.6, 24.0)):
        boxr('drewno', px - 0.45, px + 0.45, py - 0.45, py + 0.45, pz - 0.3, fz - 1.2)
        boxr('k_dark', px - 0.8, px + 0.8, py - 0.8, py + 0.8, pz - 0.5, pz + 0.1)
        beam('drewno', (px, py, fz - 4.0), (px - 2.4, py, fz - 1.2), 0.4)
    # struts from the whole wall below the breach out to the deck edges
    for y in (fy0 + 0.6, fy1 - 0.6):
        beam('drewno', (x1 + 0.2, y, 27.0), (fx1 - 0.4, y, fz - 1.1), 0.8)
        box('metal', (x1 + 0.25, y, 27.0), (0.4, 1.0, 1.0))
    # planks, two warm shades
    n = int((fx1 - fx0) / 1.1)
    for k in range(n):
        x = fx0 + (k + 0.5) * (fx1 - fx0) / n
        boxr('deski' if k % 3 else 'drewno', x - 0.5, x + 0.5, fy0 + R.uniform(-0.2, 0.3), fy1,
             fz - 0.4 + R.uniform(-0.04, 0.04), fz)
    rz = fz + 3.0

    def rail(a, b):
        a, b = Vector(a), Vector(b)
        k = max(1, round((b - a).length / 2.6))
        for i in range(k + 1):
            p = a + (b - a) * (i / k)
            boxr('drewno', p.x - 0.35, p.x + 0.35, p.y - 0.35, p.y + 0.35, fz, rz + 0.3)
        beam('deski', (a.x, a.y, rz), (b.x, b.y, rz), 0.5, 0.6)
        beam('deski', (a.x, a.y, fz + 1.5), (b.x, b.y, fz + 1.5), 0.35, 0.5)
        for i in range(0, k, 2):
            p, q = a + (b - a) * (i / k), a + (b - a) * ((i + 1) / k)
            beam('drewno', (p.x, p.y, fz + 0.2), (q.x, q.y, rz - 0.2), 0.25, 0.35)

    c_se = (fx1 - 0.35, fy0 + 0.35)
    rail((fx1 - 0.35, fy1 - 0.4), c_se)
    rail(c_se, (fx0 + 0.35, fy0 + 0.35))
    rail((fx0 + 0.35, fy0 + 0.35), (fx0 + 0.35, fy1 - 0.4))
    # the shelter: 4 posts, gable facing the road (-Y), ridge along Y
    sx0, sx1, sy0, sy1 = TX + 0.6, fx1 - 0.4, fy0 + 0.3, fy1
    ez = fz + 5.6
    for px in (sx0 + 0.4, sx1 - 0.4):
        for py in (sy0 + 0.4, sy1 - 0.4):
            boxr('drewno', px - 0.4, px + 0.4, py - 0.4, py + 0.4, fz, ez)
        beam('belki', (px, sy0 - 0.4, ez + 0.2), (px, sy1 + 0.4, ez + 0.2), 0.6, 0.7)
        beam('drewno', (px, sy0 + 0.4, ez - 1.6), (px, sy0 + 2.0, ez), 0.35)
    beam('belki', (sx0 - 0.3, sy0 + 0.4, ez + 0.2), (sx1 + 0.3, sy0 + 0.4, ez + 0.2), 0.6, 0.7)
    mx, ov = (sx0 + sx1) / 2, 1.0
    hw = (sx1 - sx0) / 2 + ov
    rise = 3.4
    yA, yB = sy0 - 1.2, sy1 + 0.8
    for sgn in (-1, 1):
        xe = mx + sgn * hw
        hull('dach', [(mx, yA, ez + 0.6 + rise), (mx, yB, ez + 0.6 + rise), (xe, yA, ez + 0.3), (xe, yB, ez + 0.3),
                      (mx, yA, ez + 1.0 + rise), (mx, yB, ez + 1.0 + rise), (xe, yA, ez + 0.7), (xe, yB, ez + 0.7)])
        for k in range(4):
            t = (k + 0.6) / 4.4
            xx, zz = mx + sgn * hw * t, ez + 0.6 + rise - rise * t + 0.45
            beam('listwy', (xx, yA - 0.05, zz), (xx, yB + 0.05, zz), 0.2, 0.4)
        beam('belki', (mx, yA - 0.15, ez + 1.0 + rise), (xe, yA - 0.15, ez + 0.6), 0.45, 0.5)   # barge board
    beam('belki', (mx, yA - 0.3, ez + 1.25 + rise), (mx, yB + 0.3, ez + 1.25 + rise), 0.6, 0.7)  # ridge
    # gable boards (warm) with a little carved wolf disc
    prism('deski', [(-hw + ov + 0.2, 0), (hw - ov - 0.2, 0), (0, rise)], 0.3, mtx((mx, sy0 + 0.1, ez + 0.6)))
    wolf_emblem((mx, sy0 - 0.15, ez + 1.6), 0.8, (0, 0, 0), 0.2, gold='zloto', dark='sztandar')
    lantern((mx, sy0 + 1.2, ez - 1.3), size=0.85)
    # pennant pole from the shelter ridge
    px, py = mx, sy1 - 0.4
    cyl('drewno', (px, py, ez + rise), 0.3, 9.0, 6, 0.22)
    beam('metal', (px, py, ez + rise + 8.4), (px - 3.6, py, ez + rise + 8.4), 0.22)
    pts = [(0, 0), (-3.4, 0), (-3.4, -6.5), (-1.7, -5.3), (0, -6.5)]
    prism('sztandar', [(x, z) for x, z in pts], 0.16, mtx((px, py, ez + rise + 8.2)))
    wolf_emblem((px - 1.7, py - 0.12, ez + rise + 5.8), 1.0, (0, 0, 0), 0.24)
    hull('zloto', [(px, py, ez + rise + 9.6), (px - 0.3, py, ez + rise + 8.9), (px + 0.3, py, ez + rise + 8.9),
                   (px, py - 0.3, ez + rise + 8.9), (px, py + 0.3, ez + rise + 8.9)])
    # firewood bundle and a water bucket on the deck
    for k in range(4):
        cyl('kora', (TX - 0.6, fy0 + 1.0 + k * 0.7, fz + 0.4 + (k % 2) * 0.5), 0.35, 2.4, 6, rot=(0, math.pi / 2, 0))


def gate():
    # stone abutment between the tower and the left posts, and the right stone pier carrying the upper storey
    boxr('k_mid', GX0 - 0.2, -POST_X - POST_T / 2, -GY, GY, 0, FLOOR)
    boxr('k_mid', PIER0, GX1, -GY, GY, 0, FLOOR)
    hull('k_dark', [(PIER0 - 0.2, -GY - 1.0, -1), (GX1 + 1.2, -GY - 1.0, -1), (GX1 + 1.2, GY + 1.0, -1),
                    (PIER0 - 0.2, GY + 1.0, -1), (PIER0, -GY - 0.3, 3.0), (GX1 + 0.3, -GY - 0.3, 3.0),
                    (GX1 + 0.3, GY + 0.3, 3.0), (PIER0, GY + 0.3, 3.0)])
    quoins(GX1 + 0.25, -GY - 0.25, 3.0, FLOOR, 1, -1, 31)
    quoins(GX1 + 0.25, GY + 0.25, 3.0, FLOOR, 1, 1, 32)
    masonry_face(PIER0, GX1 - 1.2, 3.0, FLOOR, 'x', -GY, -1, 8, 33, skip=((PIER0, GX1, 4, 16),))
    masonry_face(-GY, GY, 3.0, FLOOR, 'y', GX1, 1, 10, 34)
    banner(((PIER0 + GX1) / 2 - 0.3, -GY - 0.35, FLOOR - 1.0), 2.8, 9.0, (0, 0, 0))
    # posts on stone footings, both faces
    for sx in (-1, 1):
        for sy in (-1, 1):
            x, y = sx * POST_X, sy * POST_Y
            boxr('k_dark', x - 1.4, x + 1.4, y - 1.4, y + 1.4, 0, 1.8)
            boxr('k_light', x - 1.15, x + 1.15, y - 1.15, y + 1.15, 1.8, 2.3)
            boxr('drewno', x - POST_T / 2, x + POST_T / 2, y - POST_T / 2, y + POST_T / 2, 2.3, FLOOR)
            for z in (4.0, 12.5):
                boxr('metal', x - POST_T / 2 - 0.08, x + POST_T / 2 + 0.08, y - POST_T / 2 - 0.08,
                     y + POST_T / 2 + 0.08, z, z + 0.35)
            # knee braces into the lintel (keep >= 14 clear at x +-8)
            beam('drewno', (x - sx * 0.7, y, 13.4), (x - sx * 3.4, y, LINTEL + 0.2), 0.7)
    for sy in (-1, 1):
        y = sy * POST_Y
        boxr('belki', -POST_X - 1.0, POST_X + 1.0, y - 0.9, y + 0.9, LINTEL, LINTEL + 1.4)
        # floor joists across, ends visible on the front face
    for k in range(13):
        x = -10 + k * 20 / 12
        boxr('belki', x - 0.35, x + 0.35, -JET - 0.1, GY, FLOOR - 0.7, FLOOR)
    boxr('drewno', -POST_X - 1.0, POST_X + 1.0, -GY + 0.2, GY - 0.2, LINTEL + 0.7, FLOOR - 0.3)  # passage ceiling
    # ---- the upper storey: half-timber, plaster, front jettied to -JET
    for (yf, out) in ((-JET, -1), (GY, 1)):
        # plaster infill (slightly recessed) and timber frame on the face
        boxr('tynk', GX0, GX1, yf - out * 0.05 if out < 0 else yf - 0.6, yf + 0.6 if out < 0 else yf + 0.05,
             FLOOR, WALL_TOP)
        fy = yf + out * 0.2
        boxr('drewno', GX0, GX1 + 0.3, fy - 0.35, fy + 0.35, FLOOR, FLOOR + 0.9)          # sill
        boxr('drewno', GX0, GX1 + 0.3, fy - 0.35, fy + 0.35, WALL_TOP - 0.8, WALL_TOP)    # plate
        posts = [GX0 + 0.5, -7.2, -2.8, 2.8, 7.2, GX1 - 0.2]
        for a, b in zip(posts, posts[1:]):                                                 # rail at 0.42
            if out > 0 or abs(a + b) > 12 or abs(a + b) < 1:
                boxr('drewno', a, b, fy - 0.25, fy + 0.25, 20.2, 20.7)
        for px in posts:
            boxr('drewno', px - 0.45, px + 0.45, fy - 0.35, fy + 0.35, FLOOR + 0.9, WALL_TOP - 0.8)
        # braces in the end bays
        for (a, b) in ((posts[0], posts[1]), (posts[4], posts[5])):
            beam('drewno', (a + 0.4, fy, FLOOR + 0.9), (b - 0.4, fy, WALL_TOP - 0.8), 0.55)
            beam('drewno', (b - 0.4, fy, FLOOR + 0.9), (a + 0.4, fy, WALL_TOP - 0.8), 0.55)
        if out < 0:
            for cx in (-5.0, 5.0):
                window((cx, fy, 21.2), -1)
    # jetty brackets under the front overhang
    for px in (-7.2, -2.8, 2.8, 7.2):
        beam('drewno', (px, -GY + 0.3, LINTEL + 1.2), (px, -JET + 0.2, FLOOR - 0.4), 0.5)
    # right gable end wall (x = GX1): plaster with frame
    boxr('tynk', GX1 - 0.6, GX1 + 0.05, -JET, GY, FLOOR, WALL_TOP)
    for py in (-JET + 0.3, -0.3, GY - 0.3):
        boxr('drewno', GX1 - 0.1, GX1 + 0.45, py - 0.4, py + 0.4, FLOOR, WALL_TOP)
    beam('drewno', (GX1 + 0.15, -JET + 0.6, FLOOR + 0.8), (GX1 + 0.15, -0.7, WALL_TOP - 0.7), 0.5)
    beam('drewno', (GX1 + 0.15, GY - 0.6, FLOOR + 0.8), (GX1 + 0.15, 0.1, WALL_TOP - 0.7), 0.5)
    window((GX1 + 0.2, 2.2, 21.2), 1, side=True)
    # roof: ridge along X, eaves past both faces, gable end at the right, into the tower on the left
    ov = 1.6
    ya, yb = -JET - ov, GY + ov
    ym = (ya + yb) / 2
    rise = 7.0
    ez, rzz = WALL_TOP - 0.3, WALL_TOP - 0.3 + rise
    xa, xb = GX0 - 0.1, GX1 + 1.4
    for ye in (ya, yb):
        hull('dach', [(xa, ym, rzz), (xb, ym, rzz), (xa, ye, ez), (xb, ye, ez),
                      (xa, ym, rzz + 0.5), (xb, ym, rzz + 0.5), (xa, ye, ez + 0.5), (xb, ye, ez + 0.5)])
        for k in range(5):
            t = (k + 0.6) / 5.6
            yy, zz = ye + (ym - ye) * t, ez + rise * t + 0.55
            beam('listwy', (xa, yy, zz), (xb + 0.05, yy, zz), 0.22, 0.45)
        beam('belki', (xa, ye - 0.05 * (1 if ye > 0 else -1), ez), (xb, ye, ez), 0.55, 0.6)   # eave board
        beam('belki', (xb + 0.05, ym, rzz + 0.55), (xb + 0.05, ye, ez + 0.4), 0.5, 0.6)       # barge board
    beam('belki', (xa, ym, rzz + 0.75), (xb + 0.4, ym, rzz + 0.75), 0.7, 0.8)                 # ridge
    # gable triangle: warm boards + carved wolf finial
    hw = (GY + JET) / 2
    prism('deski', [(-hw, 0), (hw, 0), (0, rise - 0.3)], 0.4,
          mtx((GX1 + 0.6, (GY - JET) / 2, WALL_TOP), (0, 0, math.pi / 2)))
    hull('rzezba', [(xb + 0.3, ym, rzz + 1.0), (xb + 1.4, ym, rzz + 2.6), (xb + 0.6, ym - 0.4, rzz + 1.4),
                    (xb + 0.6, ym + 0.4, rzz + 1.4), (xb + 0.2, ym, rzz + 2.2)])
    # the carved wolf head over the passage on the front: a round shield board + 3D-ish head
    wc = Vector((0.0, -JET - 0.45, 19.2))
    cyl('belki', wc, 2.7, 0.5, 10, rot=(math.pi / 2, 0, 0))
    cyl('zloto', wc + Vector((0, -0.05, 0)), 2.85, 0.4, 10, rot=(math.pi / 2, 0, 0))
    cyl('sztandar', wc + Vector((0, -0.3, 0)), 2.45, 0.2, 10, rot=(math.pi / 2, 0, 0))
    wolf_emblem(wc + Vector((0, -0.75, -0.1)), 1.75, (0, 0, 0), 0.5, gold='rzezba', dark='belki')
    hull('rzezba', [(-0.5, wc.y - 0.9, wc.z - 0.6), (0.5, wc.y - 0.9, wc.z - 0.6), (0, wc.y - 1.9, wc.z - 1.05),
                    (-0.32, wc.y - 1.7, wc.z - 1.5), (0.32, wc.y - 1.7, wc.z - 1.5), (0, wc.y - 0.9, wc.z - 1.75)])
    box('belki', (0, wc.y - 1.95, wc.z - 1.1), (0.5, 0.3, 0.35))
    for sx in (-1, 1):
        box('ogien', (sx * 0.48, wc.y - 1.05, wc.z + 0.15), (0.4, 0.2, 0.22))
    # gold rings either side
    for sx in (-1, 1):
        cyl('zloto', (sx * 3.0, wc.y + 0.1, wc.z), 0.35, 0.3, 6, rot=(math.pi / 2, 0, 0))
    # lanterns on the front posts, facing the approach
    for sx in (-1, 1):
        lantern((sx * (POST_X + 0.2), -POST_Y - 1.9, 9.8), bracket=(sx * (POST_X + 0.2), -POST_Y - 0.9, 10.0))
    # gate leaves, open, flush against the passage sides behind the back posts
    for sx in (-1, 1):
        x = sx * 8.5
        for k in range(8):
            y = POST_Y + 1.2 + k * 1.05
            boxr('deski' if k % 2 else 'drewno', x - 0.25, x + 0.25, y - 0.5, y + 0.5, 0.6, 12.6 + (k % 3) * 0.2)
        for z in (2.6, 10.2):
            boxr('belki', x - sx * 0.45 - 0.2, x - sx * 0.45 + 0.2, POST_Y + 0.6, POST_Y + 9.1, z, z + 0.8)
        beam('belki', (x - sx * 0.45, POST_Y + 0.9, 3.4), (x - sx * 0.45, POST_Y + 8.8, 10.2), 0.6)


def window(c, out, side=False):
    """Upper-storey window: warm glass, frame, cross, shutters open, sill (WZORZEC)."""
    x, y, z = c
    w, h = 1.6, 2.4
    if not side:
        boxr('okno', x - w / 2, x + w / 2, y - 0.15, y + 0.15, z - h / 2, z + h / 2)
        boxr('belki', x - 0.12, x + 0.12, y + out * 0.25, y + out * 0.35, z - h / 2, z + h / 2)
        boxr('belki', x - w / 2, x + w / 2, y + out * 0.25, y + out * 0.35, z + 0.1, z + 0.32)
        for sx in (-1, 1):
            boxr('belki', x + sx * (w / 2 + 0.1) - 0.2, x + sx * (w / 2 + 0.1) + 0.2, y + out * 0.2, y + out * 0.45,
                 z - h / 2 - 0.2, z + h / 2 + 0.2)
            xs = x + sx * (w / 2 + 0.6)
            boxr('sztandar', xs - 0.4, xs + 0.4, y + out * 0.3, y + out * 0.5, z - h / 2, z + h / 2)
        boxr('drewno', x - w / 2 - 0.5, x + w / 2 + 0.5, y + out * 0.2, y + out * 0.8, z - h / 2 - 0.45, z - h / 2 - 0.1)
    else:
        boxr('okno', x - 0.15, x + 0.15, y - w / 2, y + w / 2, z - h / 2, z + h / 2)
        boxr('belki', x + 0.25, x + 0.35, y - 0.12, y + 0.12, z - h / 2, z + h / 2)
        boxr('belki', x + 0.25, x + 0.35, y - w / 2, y + w / 2, z + 0.1, z + 0.32)
        for sy in (-1, 1):
            ys = y + sy * (w / 2 + 0.6)
            boxr('sztandar', x + 0.3, x + 0.5, ys - 0.4, ys + 0.4, z - h / 2, z + h / 2)
        boxr('drewno', x + 0.2, x + 0.8, y - w / 2 - 0.5, y + w / 2 + 0.5, z - h / 2 - 0.45, z - h / 2 - 0.1)
    LIGHTS.append(((x, y + out * 1.5 if not side else y, z) if not side else (x + 1.5, y, z), 90, 10))


def guard_hut():
    """Small guard hut outside the gate on the right: stone plinth, warm plank walls, red roof, lit window,
    door toward the road; weapon rack, firewood stack, barrel, bench."""
    hx0, hx1, hy0, hy1 = 16.0, 24.0, -19.0, -10.0
    boxr('k_dark', hx0 - 0.4, hx1 + 0.4, hy0 - 0.4, hy1 + 0.4, -0.5, 1.3)
    boxr('deski', hx0, hx1, hy0, hy1, 1.3, 8.6)
    # horizontal plank lines and corner posts
    for z in (2.6, 3.9, 5.2, 6.5, 7.8):
        boxr('drewno', hx0 - 0.12, hx0, hy0, hy1, z, z + 0.18)
        boxr('drewno', hx0, hx1, hy0 - 0.12, hy0, z, z + 0.18)
    for cx in (hx0, hx1):
        for cy in (hy0, hy1):
            boxr('belki', cx - 0.45, cx + 0.45, cy - 0.45, cy + 0.45, 1.3, 8.9)
    # door on the road side (-x face), plank leaf, iron straps, lintel, step
    dy = (hy0 + hy1) / 2 + 1.4
    boxr('belki', hx0 - 0.35, hx0 + 0.1, dy - 1.9, dy + 1.9, 1.3, 7.4)
    boxr('drewno', hx0 - 0.25, hx0 + 0.1, dy - 1.5, dy + 1.5, 1.3, 6.9)
    for z in (2.8, 5.6):
        boxr('metal', hx0 - 0.4, hx0 - 0.2, dy - 1.4, dy + 1.4, z, z + 0.3)
    boxr('k_dark', hx0 - 1.6, hx0, dy - 2.0, dy + 2.0, 0, 0.8)
    lantern((hx0 - 1.0, dy - 2.6, 6.8), bracket=(hx0, dy - 2.6, 7.0), size=0.85)
    # lit window on the approach face (-y)
    wx = (hx0 + hx1) / 2 + 0.8
    boxr('okno', wx - 1.0, wx + 1.0, hy0 - 0.15, hy0 + 0.1, 4.0, 6.2)
    boxr('belki', wx - 0.1, wx + 0.1, hy0 - 0.3, hy0 - 0.15, 4.0, 6.2)
    boxr('belki', wx - 1.3, wx + 1.3, hy0 - 0.4, hy0 - 0.1, 6.2, 6.6)
    boxr('belki', wx - 1.4, wx + 1.4, hy0 - 0.7, hy0 - 0.1, 3.6, 4.0)
    for sx in (-1, 1):
        boxr('sztandar', wx + sx * 1.8 - 0.7, wx + sx * 1.8 + 0.7, hy0 - 0.35, hy0 - 0.15, 4.0, 6.2)
    LIGHTS.append(((wx, hy0 - 1.5, 5.0), 80, 10))
    # roof: ridge along Y, eaves over the road side and the back, gable toward the approach
    ov = 1.4
    xa, xb = hx0 - ov - 0.6, hx1 + ov
    xm = (hx0 + hx1) / 2
    ya, yb = hy0 - ov, hy1 + ov
    rise, ez = 5.2, 8.6
    for xe in (xa, xb):
        hull('dach', [(xm, ya, ez + rise), (xm, yb, ez + rise), (xe, ya, ez - 0.6), (xe, yb, ez - 0.6),
                      (xm, ya, ez + rise + 0.45), (xm, yb, ez + rise + 0.45), (xe, ya, ez - 0.15), (xe, yb, ez - 0.15)])
        for k in range(4):
            t = (k + 0.6) / 4.6
            xx, zz = xe + (xm - xe) * t, ez - 0.6 + (rise + 0.6) * t + 0.5
            beam('listwy', (xx, ya - 0.05, zz), (xx, yb + 0.05, zz), 0.2, 0.42)
        beam('belki', (xm, ya - 0.1, ez + rise + 0.45), (xe, ya - 0.1, ez - 0.2), 0.45, 0.5)
    beam('belki', (xm, ya - 0.3, ez + rise + 0.7), (xm, yb + 0.3, ez + rise + 0.7), 0.6, 0.7)
    hw = (hx1 - hx0) / 2
    prism('deski', [(-hw, 0), (hw, 0), (0, rise - 0.2)], 0.3, mtx((xm, hy0 + 0.05, 8.6)))
    beam('drewno', (xm, hy0 - 0.25, 8.7), (xm, hy0 - 0.25, 8.6 + rise - 0.4), 0.35)
    boxr('k_mid', hx1 - 1.8, hx1 - 0.2, hy1 - 2.3, hy1 - 0.7, ez, ez + rise + 1.8)
    boxr('k_dark', hx1 - 2.0, hx1, hy1 - 2.5, hy1 - 0.5, ez + rise + 1.8, ez + rise + 2.3)
    # weapon rack against the road face, left of the door (toward the approach)
    ry = hy0 + 1.6
    for dyy in (-1.6, 1.6):
        boxr('drewno', hx0 - 1.3, hx0 - 0.8, ry + dyy - 0.25, ry + dyy + 0.25, 0, 5.0)
    for z in (1.2, 4.4):
        boxr('belki', hx0 - 1.4, hx0 - 0.7, ry - 2.0, ry + 2.0, z, z + 0.35)
    for k in range(4):
        yy = ry - 1.2 + k * 0.8
        beam('drewno', (hx0 - 1.2, yy, 0.6), (hx0 - 0.9, yy, 7.2), 0.18)
        hull('metal', [(hx0 - 0.9, yy, 7.1), (hx0 - 0.85, yy, 8.4), (hx0 - 0.9, yy - 0.25, 7.3), (hx0 - 0.9, yy + 0.25, 7.3)])
    for k, yy in enumerate((ry - 0.9, ry + 0.9)):       # two round shields, navy with a gold rim and boss
        cyl('zloto', (hx0 - 1.6, yy, 2.6), 0.95, 0.15, 10, rot=(0, -math.pi / 2, 0))
        cyl('sztandar', (hx0 - 1.75, yy, 2.6), 0.8, 0.15, 10, rot=(0, -math.pi / 2, 0))
        cyl('zloto', (hx0 - 1.9, yy, 2.6), 0.25, 0.2, 6, rot=(0, -math.pi / 2, 0))
    # firewood stack under the approach-side eave: logs with light end grain
    for row, n in enumerate((6, 5, 4)):
        for k in range(n):
            x = hx0 + 1.2 + k * 1.0 + row * 0.5
            z = 0.55 + row * 0.85
            cyl('kora', (x, hy0 - 3.2, z), 0.45, 2.6, 6, rot=(-math.pi / 2, 0, 0))
            cyl('sloj', (x, hy0 - 3.25, z), 0.36, 0.1, 6, rot=(math.pi / 2, 0, 0))
    for sx in (hx0 + 0.6, hx0 + 7.4):
        boxr('belki', sx - 0.2, sx + 0.2, hy0 - 3.4, hy0 - 0.4, 0, 3.4)
    # chopping block with an axe, barrel, bench
    cyl('kora', (hx0 - 2.6, hy0 - 4.0, 0), 0.8, 1.4, 7)
    cyl('sloj', (hx0 - 2.6, hy0 - 4.0, 1.4), 0.72, 0.08, 7)
    beam('drewno', (hx0 - 2.6, hy0 - 4.0, 1.5), (hx0 - 2.0, hy0 - 4.6, 3.2), 0.16)
    hull('metal', [(hx0 - 2.6, hy0 - 4.0, 1.45), (hx0 - 2.3, hy0 - 4.3, 1.45), (hx0 - 2.4, hy0 - 4.0, 2.1),
                   (hx0 - 2.6, hy0 - 3.9, 1.9), (hx0 - 2.5, hy0 - 4.1, 1.5)])
    cyl('deski', (hx0 - 1.4, hy1 - 1.4, 0), 1.0, 2.4, 8, 1.0)
    cyl('metal', (hx0 - 1.4, hy1 - 1.4, 0.5), 1.05, 0.2, 8)
    cyl('metal', (hx0 - 1.4, hy1 - 1.4, 1.8), 1.05, 0.2, 8)
    boxr('deski', hx0 - 1.3, hx0 - 0.3, dy + 2.4, dy + 5.6, 1.6, 2.0)
    for yy in (dy + 2.7, dy + 5.3):
        boxr('belki', hx0 - 1.1, hx0 - 0.5, yy - 0.2, yy + 0.2, 0, 1.6)


def lamp_post(x, y, side):
    """Timber lantern post along the road; the arm reaches over the road edge."""
    boxr('k_dark', x - 0.9, x + 0.9, y - 0.9, y + 0.9, -0.3, 0.8)
    boxr('drewno', x - 0.4, x + 0.4, y - 0.4, y + 0.4, 0.8, 9.0)
    ax = x - side * 2.4
    beam('drewno', (x + side * 0.3, y, 8.6), (ax, y, 8.6), 0.45)
    beam('drewno', (x, y, 6.6), (x - side * 1.3, y, 8.5), 0.35)
    beam('metal', (ax + side * 0.3, y, 8.4), (ax + side * 0.3, y, 7.6), 0.12)
    lantern((ax + side * 0.3, y, 6.9), size=0.9)


def boulders():
    """Only a few modest mossy boulders where the model meets the gorge sides (the terrain makes the gorge)."""
    for (c, s, seed) in (((-27.5, 5.5, 2.0), (4.5, 5.0, 5.5), 1), ((-26.0, -7.0, 0.8), (2.6, 2.4, 2.2), 2),
                         ((16.8, 2.5, 1.6), (3.4, 3.8, 4.0), 3), ((26.5, -6.5, 1.0), (2.8, 2.6, 2.6), 4),
                         ((-12.5, -15.0, 0.3), (1.6, 1.4, 1.1), 5), ((11.5, -20.0, 0.3), (1.3, 1.5, 1.0), 6)):
        rock('skala', c, s, 500 + seed, 11, flat=0.3)
        rr = random.Random(seed)
        box(rr.choice(('mech', 'mech2')), (c[0], c[1], c[2] + s[2] * 0.62), (s[0] * 0.9, s[1] * 0.8, 0.3),
            (rr.uniform(-0.15, 0.15), rr.uniform(-0.15, 0.15), rr.uniform(0, 3)))


# ---------------------------------------------------------------- render-only context
CTXBM = {}


def ctx_bm(m):
    if m not in CTXBM:
        CTXBM[m] = bmesh.new()
    return CTXBM[m]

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
    p.inputs['Roughness'].default_value = ROUGH.get(name, 0.88)
    if name in ('metal',):
        p.inputs['Metallic'].default_value = 0.6
    if name == 'zloto':
        p.inputs['Metallic'].default_value = 0.8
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
        me.materials.append(material(mname.split(':')[-1], pal[mname.split(':')[-1]]))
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
    cr = ramp.color_ramp  # Generated Z = view direction z (-1..1): warm band at the horizon, navy above
    stops = [(0.0, '#C98A6A'), (0.05, '#9C8AA0'), (0.16, '#4E5B86'), (0.4, '#2A3560'), (1.0, '#141B33')]
    cr.elements[0].position, cr.elements[0].color = stops[0][0], (*lin(stops[0][1]), 1)
    cr.elements[1].position, cr.elements[1].color = stops[-1][0], (*lin(stops[-1][1]), 1)
    for pos, hx in stops[1:-1]:
        e = cr.elements.new(pos)
        e.color = (*lin(hx), 1)
    bg.inputs['Strength'].default_value = 1.1




def context_scene():
    global BM
    keep = BM
    BM = CTXBM
    rr = random.Random(7)
    boxr('c_grass', -2000, 2000, -2000, 2000, -1.0, -0.05)
    boxr('c_ground', -13, 13, -220, 400, -0.6, 0.02)
    for k in range(270):
        y = -220 + k * 2.3
        for j in range(5):
            x = -8 + j * 4 + (k % 2) * 2 + rr.uniform(-0.4, 0.4)
            if abs(x) < 9:
                box('c_cobble' if (j + k) % 3 else 'c_cobble2', (x, y, 0.05), (1.8, 2.0, 0.2),
                    (0, 0, rr.uniform(-0.1, 0.1)))
    # the pass: grassy shoulders rising to both sides, low rock ledges only behind the gate (the gorge proper)
    for side, g in ((-1, 'L:'), (1, 'R:')):
        for k in range(22):
            y = rr.uniform(-200, 260)
            near = max(0.0, 1 - abs(y - 30) / 160)
            x = side * (58 + rr.uniform(0, 40) + (1 - near) * 50)
            hgt = 8 + 16 * near + rr.uniform(0, 6)
            rock(g + ('c_hill' if k % 3 else 'c_grass2'), (x, y, -hgt * 0.3), (rr.uniform(26, 40), rr.uniform(26, 40), hgt),
                 300 + k + side * 50, 12, flat=0.3)
        for k in range(9):
            y = rr.uniform(24, 120)
            x = side * (38 + rr.uniform(0, 16) + max(0, y - 30) * 0.05)
            hgt = rr.uniform(9, 16)
            rock(g + ('c_rock' if k % 2 else 'c_rock2'), (x, y, hgt * 0.2), (rr.uniform(6, 10), rr.uniform(7, 11), hgt),
                 900 + k + side * 100, 11)
    # pines on the shoulders (ray cast)
    from mathutils.bvhtree import BVHTree
    for side, g in ((-1, 'L:'), (1, 'R:')):
        tmp = bmesh.new()
        for key in [k for k in CTXBM if k.startswith(g)]:
            src = CTXBM[key]
            mp = {v: tmp.verts.new(v.co) for v in src.verts}
            for f in src.faces:
                try:
                    tmp.faces.new([mp[v] for v in f.verts])
                except ValueError:
                    pass
        tree = BVHTree.FromBMesh(tmp)
        placed = 0
        for k in range(900):
            if placed >= 60:
                break
            y = rr.uniform(-120, 240)
            x = side * rr.uniform(40, 120)
            hit = tree.ray_cast(Vector((x, y, 300)), Vector((0, 0, -1)))
            if hit[0] is None or hit[1].z < 0.55:
                continue
            z = hit[0].z - 0.8
            sc_ = rr.uniform(0.9, 1.5)
            cyl(g + 'c_trunk', (x, y, z), 0.5 * sc_, 2.0 * sc_, 5)
            for i, (rad, zz) in enumerate(((3.4, 1.4), (2.7, 4.0), (1.9, 6.5), (1.1, 8.6))):
                cyl(g + ('c_pine' if k % 2 else 'c_pine2'), (x, y, z + zz * sc_), rad * sc_, 3.6 * sc_, 6, 0.0)
            placed += 1
        tmp.free()
    # the Forest beyond the gate: pines along the road behind
    for k in range(70):
        y = rr.uniform(40, 260)
        x = rr.choice((-1, 1)) * rr.uniform(16, 60)
        sc_ = rr.uniform(1.0, 1.7)
        cyl('c_trunk', (x, y, 0), 0.5 * sc_, 2.0 * sc_, 5)
        for rad, zz in ((3.4, 1.4), (2.7, 4.0), (1.9, 6.5), (1.1, 8.6)):
            cyl('c_pine' if k % 2 else 'c_pine2', (x, y, zz * sc_), rad * sc_, 3.6 * sc_, 6, 0.0)
    # far snowy peaks
    for k in range(10):
        x = -420 + k * 95 + rr.uniform(-25, 25)
        y = 620 + rr.uniform(-40, 80)
        h = rr.uniform(160, 240)
        r = rr.uniform(90, 130)
        cyl('c_far' if k % 2 else 'c_far2', (x, y, -5), r, h, 5, 0.0, (0, 0, rr.uniform(0, 3)))
        f = 0.3
        cyl('c_snow', (x, y, -5 + h * (1 - f) - 0.5), r * f * 1.02, h * f + 0.6, 5, 0.0, (0, 0, 0))
    # 5-stud figure under the gate
    fx, fy = 0.6, 0.0
    boxr('c_man', fx - 0.55, fx - 0.05, fy - 0.3, fy + 0.3, 0, 2.2)
    boxr('c_man', fx + 0.05, fx + 0.55, fy - 0.3, fy + 0.3, 0, 2.2)
    boxr('c_man', fx - 0.65, fx + 0.65, fy - 0.38, fy + 0.38, 2.2, 4.0)
    boxr('c_man', fx - 1.0, fx - 0.68, fy - 0.3, fy + 0.3, 2.0, 3.9)
    boxr('c_man', fx + 0.68, fx + 1.0, fy - 0.3, fy + 0.3, 2.0, 3.9)
    box('c_man', (fx, fy, 4.5), (0.8, 0.8, 1.0))
    BM = keep


def render_all(model_objs):
    sc = bpy.context.scene
    sc.render.engine = 'CYCLES'
    sc.cycles.device = 'CPU'
    sc.cycles.samples = SAMPLES
    sc.cycles.use_denoising = True
    sc.cycles.max_bounces = 4
    sc.render.threads_mode = 'FIXED'
    sc.render.threads = 2
    sc.render.resolution_x, sc.render.resolution_y = 1280, 800
    sc.view_settings.view_transform = 'AgX'
    sc.view_settings.look = 'AgX - Medium High Contrast'
    sc.view_settings.exposure = 0.2
    setup_world()
    fm = bpy.data.materials.get('plomien')
    if fm:
        pn = fm.node_tree.nodes.get('Principled BSDF')
        pn.inputs['Base Color'].default_value = (0.05, 0.015, 0.0, 1)
        pn.inputs['Emission Color'].default_value = (1.0, 0.16, 0.02, 1)
        pn.inputs['Emission Strength'].default_value = 2.2
    sun = bpy.data.objects.new('sun', bpy.data.lights.new('sun', 'SUN'))
    sun.data.energy = 2.6
    sun.data.color = (1.0, 0.58, 0.38)
    sun.data.angle = 0.05
    sun.rotation_euler = Euler((math.radians(72), 0, math.radians(34)), 'XYZ')  # low, from the meadows, front-right
    sc.collection.objects.link(sun)
    fill = bpy.data.objects.new('fill', bpy.data.lights.new('fill', 'SUN'))
    fill.data.energy = 0.9
    fill.data.color = (0.55, 0.65, 1.0)
    fill.rotation_euler = Euler((math.radians(40), 0, math.radians(-140)), 'XYZ')
    sc.collection.objects.link(fill)
    for i, (p, wgt, rad) in enumerate(LIGHTS):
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
        ((10.0, -98.0, 8.0), (-3.0, 0.0, 23.0), 35, ()),       # (1) approach along the road from the Meadows
        ((60.0, -88.0, 48.0), (-4.0, -2.0, 19.0), 30, ()),     # (2) 3/4 from above (game camera)
        ((-3.5, -24.0, 5.4), (1.0, 4.0, 13.0), 19, ()),        # (3) player height before the gate, figure inside
        ((2.0, -40.0, 36.0), (-16.0, 0.0, 32.0), 40, ()),      # (4) work shot of the crown (--shots 4)
    ]
    only = [int(c) for c in arg('--shots', '123')]
    for i, (loc, tgt, lens, hide) in enumerate(shots, 1):
        if i not in only:
            continue
        cam.location = loc
        look_at(cam, tgt)
        cam.data.lens = lens
        cam.data.clip_end = 3000
        sc.render.filepath = os.path.join(HERE, '%s_%d.png' % (VER, i))
        bpy.ops.render.render(write_still=True)
        print('RENDER', sc.render.filepath)


def main():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    top0 = tower()
    lookout(top0)
    gate()
    guard_hut()
    lamp_post(11.6, -30.0, 1)
    lamp_post(-11.6, -46.0, -1)
    boulders()
    sc = bpy.context.scene
    model = bpy.data.collections.new('wieza_wawozu')
    sc.collection.children.link(model)
    objs = build_objects(BM, 'wieza_', PAL, model)
    n = tris(objs)
    vs = [(o.matrix_world @ v.co) for o in objs for v in o.data.vertices]
    print('TRIS', n, 'MATERIALS', len(objs), 'BBOX', [round(min(v[i] for v in vs), 1) for i in range(3)],
          [round(max(v[i] for v in vs), 1) for i in range(3)])
    for o in objs:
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
        build_objects(CTXBM, 'ctx_', CTX, ctxc)
        render_all(objs)


main()
