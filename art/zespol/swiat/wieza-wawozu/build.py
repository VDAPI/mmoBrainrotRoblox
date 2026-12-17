"""Wieża strażnicy Wilczego Wąwozu (swiat.wieza-wawozu): the watchtower at the gorge pass Łąki -> Mroczny Bór.

An old stone tower set into the left gorge wall, its crown half fallen, a timber lookout platform cantilevered over
the road, a beacon brazier and a pole with the wolf pennant; a timber gate arch with a covered walkway spans the
road from the tower to a stone pier against the right gorge wall. Invented heraldry: a gold front-facing wolf head
on a navy field (the city banner colour), also carved in wood over the arch.

Units: 1 Blender unit = 1 stud. Origin = road centre under the gate, at road level. The road runs along Y; players
come from the Meadows at -Y (the front of the gate faces -Y) and go on to the Forest at +Y. Blender Z up, the GLB is
Y up. One mesh per material, named wieza_<material> like the city kit (KitColors: "<part>__<Material>" colours).
Passage: 18 studs between the gate posts (x -9..9), at least 14.6 clear under the arch timber.

    /tmp/bpyenv/bin/python build.py [--ver v01] [--no-render] [--samples 32]

Writes <ver>.glb and <ver>_1.png (approach along the road), <ver>_2.png (3/4), <ver>_3.png (player height under the
gate, 5-stud figure for scale) next to this file. The gorge cliffs, ground, road, pines and figure are render-only.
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

# colours = the city kit (KitColors city_tower_02 / city_gate_02 / bridges), style C
PAL = {
    'k_mid': '#8E8C88', 'k_light': '#A7A49D', 'k_dark': '#5E5C59', 'k_v': '#767470', 'fuga': '#3F3D3A',
    'rock': '#5C6168', 'rock2': '#4E545B', 'mech': '#3F6136', 'mech2': '#4F6E3C', 'zacieki': '#4C4A46',
    'drewno': '#3B2A1F', 'deski': '#2E2017', 'rzezba': '#6B4A30', 'dach': '#343B47', 'listwy': '#252A33',
    'metal': '#1E1E22', 'zloto': '#C9A050', 'sztandar': '#1E2A44', 'ogien': '#FFB35C', 'plomien': '#FF7A1F', 'szczelina': '#0E1220',
    'sadza': '#2A2725',
}
EMIT = {'ogien': 1.6, 'plomien': 0.9}
ROUGH = {'metal': 0.45, 'zloto': 0.4, 'sztandar': 0.9}
# render-only context colours (style C terrain)
CTX = {'c_rock': '#5C6168', 'c_rock2': '#4E545B', 'c_grass': '#557A45', 'c_grass2': '#3F6136', 'c_ground': '#5F5242',
       'c_cobble': '#7E7B76', 'c_cobble2': '#6C6965', 'c_pine': '#24442F', 'c_pine2': '#203C2A', 'c_trunk': '#29231E',
       'c_snow': '#DCE5F0', 'c_far': '#3A4660', 'c_man': '#3C4560'}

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


# ---------------------------------------------------------------- layout
TX, TY, TH = -16.9, 0.0, 6.5          # tower centre and half width (13 x 13)
TE = TX + TH                          # tower face toward the road: x = -10.4
SHAFT = 30.0                          # top of the solid shaft
PX0, PX1, PY = 10.4, 16.4, 3.2        # right pier: x 10.4..16.4, y -3.2..3.2
POST_X, POST_Y, POST_T = 9.7, 2.2, 1.4
LINTEL_Z = 17.0
DECK = 18.6


def masonry_face(x0, x1, z0, z1, axis, fixed, out, n, seed, skip=()):
    """Stone patches on a wall face: axis 'x' = face perpendicular to Y at y=fixed, outward sign out."""
    rr = random.Random(seed)
    for _ in range(n):
        w = rr.uniform(1.6, 3.2)
        hgt = rr.choice((1.0, 1.2, 1.4))
        u = rr.uniform(x0 + w / 2 + 0.3, x1 - w / 2 - 0.3)
        z = round(rr.uniform(z0 + 0.8, z1 - 0.8) / 1.4) * 1.4
        if any(a0 < u < a1 and b0 < z < b1 for a0, a1, b0, b1 in skip):
            continue
        m = rr.choice(('k_light', 'k_light', 'k_dark', 'k_v'))
        d = rr.uniform(0.12, 0.25)
        if axis == 'x':
            box(m, (u, fixed + out * d / 2, z), (w, d, hgt))
        else:
            box(m, (fixed + out * d / 2, u, z), (d, w, hgt))


def quoins(cx, cy, z0, z1, sx, sy, seed):
    rr = random.Random(seed)
    z, i = z0, 0
    while z < z1 - 0.6:
        hgt = min(1.5, z1 - z)
        long_x = i % 2 == 0
        lx, ly = (2.6, 1.5) if long_x else (1.5, 2.6)
        m = 'k_light' if rr.random() < 0.8 else 'k_mid'
        box(m, (cx - sx * (lx / 2 - 0.25), cy - sy * (ly / 2 - 0.25), z + hgt / 2), (lx, ly, hgt - 0.12))
        z += hgt
        i += 1


def slit(c, face, h=3.2):
    """Arrow slit on a face: face = (nx, ny) outward normal."""
    nx, ny = face
    x, y, z = c
    rot = (0, 0, 0) if ny else (0, 0, math.pi / 2)
    s = 1 if (ny or 0) + (nx or 0) > 0 else -1
    off = Vector((nx, ny, 0)) * 0.12
    # dark slot + cross arm
    box('szczelina', Vector(c) + off, (0.45, 0.2, h), rot)
    box('szczelina', Vector(c) + off + Vector((0, 0, 0.3)), (1.3, 0.2, 0.4), rot)
    # light stone surround
    for dz in (-h / 2 - 0.35, h / 2 + 0.35):
        box('k_light', Vector((x, y, z + dz)) + off * 1.4, (1.8, 0.3, 0.7), rot)
    for du in (-0.7, 0.7):
        d = Vector((du, 0, 0)) if ny else Vector((0, du, 0))
        box('k_light', Vector(c) + d + off * 1.4, (0.5, 0.3, h), rot)
    # rain streak under it
    box('zacieki', Vector((x, y, z - h / 2 - 1.9)) + off * 0.6, (0.7, 0.18, 2.4), rot)


def tower():
    x0, x1, y0, y1 = TX - TH, TX + TH, TY - TH, TY + TH
    # battered plinth (dark stone) and a moss ledge
    hull('k_dark', [(x0 - 1.3, y0 - 1.3, -2.0), (x1 + 1.3, y0 - 1.3, -2.0), (x1 + 1.3, y1 + 1.3, -2.0),
                    (x0 - 1.3, y1 + 1.3, -2.0), (x0 - 0.35, y0 - 0.35, 4.2), (x1 + 0.35, y0 - 0.35, 4.2),
                    (x1 + 0.35, y1 + 0.35, 4.2), (x0 - 0.35, y1 + 0.35, 4.2)])
    boxr('k_v', x0 - 0.6, x1 + 0.6, y0 - 0.6, y1 + 0.6, 4.2, 5.0)
    for i in range(7):
        u = R.uniform(x0, x1)
        box(R.choice(('mech', 'mech2')), (u, y0 - 0.45, 5.05), (R.uniform(1.5, 3.5), 0.5, 0.25))
    # the shaft
    boxr('k_mid', x0, x1, y0, y1, 4.2, SHAFT)
    # string courses
    for z in (15.0, 27.0):
        boxr('k_dark', x0 - 0.35, x1 + 0.35, y0 - 0.35, y1 + 0.35, z, z + 0.8)
        for i in range(4):
            box(R.choice(('mech', 'mech2')), (R.uniform(x0, x1), y0 - 0.3, z + 0.85), (R.uniform(1, 2.6), 0.5, 0.2))
    # corner quoins
    for cx, sx in ((x0, -1), (x1, 1)):
        for cy, sy in ((y0, -1), (y1, 1)):
            quoins(cx + sx * 0.25, cy + sy * 0.25, 5.0, SHAFT, sx, sy, int(cx * 7 + cy * 3))
    # masonry patches
    door = (TX - 2.6, TX + 2.6, 4, 12)
    ban = (TX - 2.6, TX + 2.6, 13, 27)
    masonry_face(x0, x1, 5.0, SHAFT, 'x', y0, -1, 34, 11, skip=(door, ban))
    masonry_face(y0, y1, 5.0, SHAFT, 'y', x1, 1, 22, 12, skip=((-3.5, 3.5, 15, 26),))
    masonry_face(y0, y1, 5.0, SHAFT, 'y', x0, -1, 22, 13)
    masonry_face(x0, x1, 5.0, SHAFT, 'x', y1, 1, 18, 14)
    # arrow slits
    slit((TX - 3.6, y0, 21.0), (0, -1))
    slit((TX + 3.4, y0, 9.5), (0, -1), 2.6)
    slit((x1, TY - 3.6, 9.5), (1, 0), 2.6)
    slit((x0, TY, 11.0), (-1, 0))
    slit((x0, TY + 2.0, 22.0), (-1, 0))
    slit((TX, y1, 18.0), (0, 1))
    # ground door on the approach face (-Y): arched stone frame, plank leaf, iron bands, step
    dy = y0
    boxr('szczelina', TX - 1.9, TX + 1.9, dy - 0.1, dy + 0.3, 4.2, 10.6)
    for i in range(5):
        u = TX - 1.6 + i * 0.8
        boxr('deski', u - 0.37, u + 0.37, dy - 0.32 - (i % 2) * 0.05, dy, 4.3, 10.0 + (0.4 if i in (1, 2, 3) else 0))
    for z in (5.6, 8.6):
        boxr('metal', TX - 1.8, TX + 1.8, dy - 0.45, dy - 0.25, z, z + 0.35)
    box('metal', (TX + 1.1, dy - 0.5, 7.2), (0.35, 0.25, 0.6))
    # voussoir arch
    n = 7
    for i in range(n):
        a = math.pi * (i + 0.5) / n
        cx, cz = TX + 2.6 * math.cos(a), 9.6 + 2.0 * math.sin(a)
        box('k_light' if i != 3 else 'k_mid', (cx, dy - 0.25, cz), (1.0 if i != 3 else 1.3, 0.6, 1.5 if i != 3 else 1.9),
            (0, -(a - math.pi / 2), 0))
    for sx in (-1, 1):
        for j in range(3):
            box('k_light', (TX + sx * 2.45, dy - 0.25, 5.0 + j * 1.6), (0.9 + (j % 2) * 0.4, 0.6, 1.5))
    boxr('k_dark', TX - 2.6, TX + 2.6, dy - 1.6, dy, 3.4, 4.25)
    boxr('k_dark', TX - 3.0, TX + 3.0, dy - 2.6, dy - 1.2, 2.6, 3.45)
    # lantern beside the door
    lantern((TX + 3.6, dy - 1.0, 9.4), bracket=(TX + 3.6, dy, 9.6))

    # ---- the broken crown (hollow walls 1.6 thick on top of the shaft)
    boxr('k_dark', x0 - 0.3, x1 + 0.3, y0 - 0.3, y1 + 0.3, SHAFT, SHAFT + 0.9)  # corbel course
    for i in range(12):  # corbels under it
        u = x0 + 0.7 + i * (2 * TH - 1.4) / 11
        hull('k_dark', [(u - 0.4, y0, SHAFT - 1.4), (u + 0.4, y0, SHAFT - 1.4), (u - 0.4, y0 - 0.3, SHAFT),
                        (u + 0.4, y0 - 0.3, SHAFT), (u - 0.4, y0, SHAFT), (u + 0.4, y0, SHAFT)])
        v = y0 + 0.7 + i * (2 * TH - 1.4) / 11
        hull('k_dark', [(x1, v - 0.4, SHAFT - 1.4), (x1, v + 0.4, SHAFT - 1.4), (x1 + 0.3, v - 0.4, SHAFT),
                        (x1 + 0.3, v + 0.4, SHAFT), (x1, v - 0.4, SHAFT), (x1, v + 0.4, SHAFT)])
    top0 = SHAFT + 0.9
    T = 1.6
    seg = 1.625
    nseg = 8
    # perimeter: walls N (+y) and W (-x) stand high, the NE / SW corners step down, S and E have fallen.
    def crown_h(side, i):
        # side order: W (y0->y1), N (x0->x1), E (y1->y0), S (x1->x0); the NW corner is the high one
        t = (i + 0.5) / nseg
        if side == 'W':
            base = 7.0 + 5.5 * t
        elif side == 'N':
            base = 12.5 - 10.0 * t ** 1.5
        elif side == 'E':
            base = 2.2 - 1.6 * t
        else:  # S, from x1 to x0
            base = 0.6 + 8.0 * t ** 2.2
        return max(0.5, base + random.Random(hash((side, i)) & 0xffff).uniform(-0.6, 0.6))

    for side in ('W', 'N', 'E', 'S'):
        for i in range(nseg):
            h = crown_h(side, i)
            crenel = h > 8.0 and i % 2 == 1
            hh = h - 1.6 if crenel else h
            a = i * seg
            if side == 'W':
                c = (x0 + T / 2, y0 + a + seg / 2)
                sz = (T, seg)
            elif side == 'N':
                c = (x0 + a + seg / 2, y1 - T / 2)
                sz = (seg, T)
            elif side == 'E':
                c = (x1 - T / 2, y1 - a - seg / 2)
                sz = (T, seg)
            else:
                c = (x1 - a - seg / 2, y0 + T / 2)
                sz = (seg, T)
            m = 'k_mid' if (i + len(side)) % 3 else 'k_v'
            box(m, (c[0], c[1], top0 + hh / 2), (sz[0] + 0.02, sz[1] + 0.02, hh))
            # broken tops: a tilted loose block on the low walls, moss on the high ones
            if hh < 4.5 and i % 2 == 0:
                box('k_light', (c[0], c[1], top0 + hh + 0.35), (sz[0] * 0.8, sz[1] * 0.9, 0.7), (0.15, -0.2, 0.3))
            elif not crenel and i % 3 == 0:
                box('mech', (c[0], c[1], top0 + hh + 0.12), (sz[0] * 0.9, sz[1] * 0.9, 0.24))
    # damage under the fallen corner: missing stones (dark) and a crack on the S and E faces
    for (u, z, w, h) in ((TX + 4.6, 28.6, 1.8, 1.0), (TX + 2.6, 27.8, 1.4, 0.9), (TX + 5.2, 25.9, 1.2, 1.1),
                         (TX + 3.8, 24.6, 0.4, 1.4), (TX + 4.2, 23.2, 0.4, 1.4), (TX + 3.6, 21.8, 0.4, 1.4)):
        box('fuga', (u, y0 - 0.06, z), (w, 0.2, h))
    for (v, z, w, h) in ((TY - 4.8, 28.4, 1.8, 1.0), (TY - 2.8, 29.0, 1.2, 0.8), (TY - 5.0, 26.2, 1.0, 1.0)):
        box('fuga', (x1 + 0.06, v, z), (0.2, w, h))
    # crack line on the west wall: dark staggered joints below the high corner
    for k, (u, z) in enumerate(((TY + 3.0, 33.5), (TY + 2.4, 35.0), (TY + 3.2, 36.4), (TY + 2.6, 37.8))):
        box('fuga', (x0 - 0.06, u, z), (0.2, 0.25, 1.5))
    # fallen stones on the platform and at the foot of the tower
    for k in range(5):
        box('k_mid', (x1 - 2.0 - R.uniform(0, 3), y0 + 1.6 + R.uniform(0, 3), top0 + 0.95), (1.4, 1.0, 0.9),
            (R.uniform(-0.3, 0.3), R.uniform(-0.3, 0.3), R.uniform(0, 3)))
    for k in range(9):
        box(R.choice(('k_mid', 'k_dark', 'k_light')), (x0 + R.uniform(-1.5, 8), y0 - R.uniform(2.6, 6.0), -0.2),
            (R.uniform(0.9, 1.8), R.uniform(0.8, 1.4), R.uniform(0.7, 1.2)),
            (R.uniform(-0.4, 0.4), R.uniform(-0.4, 0.4), R.uniform(0, 3)))
    return top0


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


def platform(top0):
    """Timber lookout over the fallen SE corner: floor, joists, struts, railing, a slate pent roof, brazier, pole."""
    x0, x1, y0, y1 = TX - TH, TX + TH, TY - TH, TY + TH
    fz = top0 + 0.6
    # floor extent: from inside the crown to 4.2 past the east wall and 3.6 past the south wall
    fx0, fx1, fy0, fy1 = x0 + T_IN, x1 + 4.2, y0 - 3.6, y1 - T_IN
    # joists sticking out under the floor
    for k in range(6):
        y = fy0 + 0.6 + k * (fy1 - fy0 - 1.2) / 5
        boxr('drewno', x1 - 5, fx1 + 0.5, y - 0.45, y + 0.45, fz - 1.3, fz - 0.4)
    for k in range(5):
        x = fx0 + 1.5 + k * (fx1 - fx0 - 2.5) / 4
        boxr('drewno', x - 0.45, x + 0.45, fy0 - 0.5, y0 + 5, fz - 1.3, fz - 0.4)
    # struts down to the wall
    for y in (fy0 + 0.8, TY - 0.5, fy1 - 2.0):
        beam('drewno', (x1 + 0.2, y, SHAFT - 6.5), (fx1 - 0.4, y, fz - 1.2), 0.8)
        box('metal', (x1 + 0.25, y, SHAFT - 6.5), (0.4, 1.0, 1.0))
    for x in (x0 + 2.5, TX + 1.0, x1 + 2.0):
        beam('drewno', (min(x, x1 - 0.8), y0 - 0.2, SHAFT - 6.5), (x, fy0 + 0.4, fz - 1.2), 0.8)
    # planks (two shades, slight jitter)
    n = int((fx1 - fx0) / 1.1)
    for k in range(n):
        x = fx0 + (k + 0.5) * (fx1 - fx0) / n
        L0 = fy0 + R.uniform(-0.2, 0.3)
        boxr('deski' if k % 3 else 'drewno', x - 0.5, x + 0.5, L0, fy1, fz - 0.4 + R.uniform(-0.04, 0.04), fz)
    # railing on the open edges (east and south), posts every ~2.6
    rz = fz + 3.2

    def rail(a, b):
        a, b = Vector(a), Vector(b)
        L = (b - a).length
        k = max(1, round(L / 2.6))
        for i in range(k + 1):
            p = a + (b - a) * (i / k)
            boxr('drewno', p.x - 0.35, p.x + 0.35, p.y - 0.35, p.y + 0.35, fz, rz + 0.3)
        beam('drewno', (a.x, a.y, rz), (b.x, b.y, rz), 0.5, 0.6)
        beam('deski', (a.x, a.y, fz + 1.6), (b.x, b.y, fz + 1.6), 0.35, 0.5)
        # cross braces in every other bay
        for i in range(0, k, 2):
            p, q = a + (b - a) * (i / k), a + (b - a) * ((i + 1) / k)
            beam('deski', (p.x, p.y, fz + 0.2), (q.x, q.y, rz - 0.2), 0.25, 0.35)

    c_se = (fx1 - 0.35, fy0 + 0.35)
    rail((fx1 - 0.35, fy1 - 0.4), c_se)
    rail(c_se, (x0 + 1.0, fy0 + 0.35))
    # lean-to slate roof in the north-west corner, resting on the standing ruin walls and two posts
    rx1, ry0 = TX + 3.2, TY - 2.4
    xa, xb = x0 + T_IN - 0.2, rx1 + 1.8          # high edge on the west wall, low eave past the posts
    ya, yb = ry0 - 1.8, y1 - T_IN + 0.2
    za, zb = fz + 8.4, fz + 5.9

    def rz_at(x):
        return za + (zb - za) * (x - xa) / (xb - xa)
    for py in (ry0 + 0.5, yb - 1.0):
        boxr('drewno', rx1 - 0.95, rx1 - 0.05, py - 0.45, py + 0.45, fz, rz_at(rx1) - 0.5)
        beam('drewno', (rx1 - 0.5, py, rz_at(rx1) - 2.2), (rx1 - 2.4, py, rz_at(rx1 - 2.4) - 0.6), 0.4)
    beam('drewno', (rx1 - 0.5, ya + 1.0, rz_at(rx1) - 0.6), (rx1 - 0.5, yb, rz_at(rx1) - 0.6), 0.7)
    beam('drewno', (xa + 0.3, ry0 + 0.5, rz_at(xa) - 0.5), (rx1 - 0.5, ry0 + 0.5, rz_at(rx1) - 0.5), 0.5)
    hull('dach', [(xa, ya, za), (xa, yb, za), (xb, ya, zb), (xb, yb, zb),
                  (xa, ya, za + 0.5), (xa, yb, za + 0.5), (xb, ya, zb + 0.5), (xb, yb, zb + 0.5)])
    for k in range(5):  # shingle strips across the slope
        x = xa + (k + 0.7) * (xb - xa) / 5.6
        beam('listwy', (x, ya - 0.05, rz_at(x) + 0.62), (x, yb, rz_at(x) + 0.62), 0.22, 0.45)
    beam('drewno', (xb + 0.1, ya - 0.1, zb + 0.1), (xb + 0.1, yb, zb + 0.1), 0.5, 0.6)
    beam('drewno', (xa, ya - 0.1, za + 0.1), (xb, ya - 0.1, zb + 0.1), 0.5, 0.5)
    # hanging lantern under the roof
    lantern((TX + 1.0, ry0 + 1.6, fz + 4.6), size=0.9)
    beam('metal', (TX + 1.0, ry0 + 1.6, fz + 5.2), (TX + 1.0, ry0 + 1.6, rz_at(TX + 1.0)), 0.12)

    # ---- the beacon brazier on the SE corner of the platform (warm fire against the cool dusk)
    bx, by = fx1 - 2.6, fy0 + 2.6
    hull('k_dark', [(bx - 1.2, by - 1.2, fz), (bx + 1.2, by - 1.2, fz), (bx + 1.2, by + 1.2, fz), (bx - 1.2, by + 1.2, fz),
                    (bx - 0.9, by - 0.9, fz + 2.2), (bx + 0.9, by - 0.9, fz + 2.2), (bx + 0.9, by + 0.9, fz + 2.2),
                    (bx - 0.9, by + 0.9, fz + 2.2)])
    bz = fz + 2.2
    cyl('metal', (bx, by, bz), 0.9, 1.6, 8, 1.75)          # iron bowl
    cyl('metal', (bx, by, bz + 1.6), 1.95, 0.3, 8, 1.95)    # rim
    for k in range(4):  # straps rising above the rim
        a = k * math.pi / 2 + math.pi / 4
        beam('metal', (bx + 1.0 * math.cos(a), by + 1.0 * math.sin(a), bz),
             (bx + 2.1 * math.cos(a), by + 2.1 * math.sin(a), bz + 2.4), 0.22)
    cyl('sadza', (bx, by, bz + 1.4), 1.6, 0.5, 8, 1.4)       # coals
    # flame: three chunky tongues
    for k, (dx, dy, hgt, r) in enumerate(((0, 0, 4.2, 1.15), (0.6, -0.5, 2.8, 0.8), (-0.6, 0.45, 3.2, 0.8),
                                          (0.3, 0.6, 2.2, 0.6))):
        rr = random.Random(50 + k)
        pts = []
        for i in range(6):
            a = i * math.pi / 3 + rr.uniform(-0.2, 0.2)
            pts.append((bx + dx + r * math.cos(a), by + dy + r * math.sin(a), bz + 1.7))
            pts.append((bx + dx + 0.55 * r * math.cos(a + 0.4), by + dy + 0.55 * r * math.sin(a + 0.4), bz + 1.7 + hgt * 0.45))
        pts.append((bx + dx + rr.uniform(-0.3, 0.3), by + dy + rr.uniform(-0.3, 0.3), bz + 1.7 + hgt))
        hull('plomien', pts)
    LIGHTS.append(((bx + 0.4, by - 2.6, bz + 6.8), 9000, 60))
    # soot on the wall next to it, firewood stack
    for k in range(6):
        y = fy1 - 1.6 - (k % 3) * 0.75
        z = fz + 0.4 + (k // 3) * 0.7
        cyl('drewno', (x1 + 1.6, y, z), 0.36, 2.8, 6, rot=(0, math.pi / 2, 0))

    # ---- beacon pole with the wolf pennant on the high NW corner
    px, py = x0 + 0.8, y1 - 0.8
    hz = top0 + 9.0
    boxr('drewno', px - 0.4, px + 0.4, py - 0.4, py + 0.4, hz - 3.0, hz + 14.0)
    for k in range(3):
        boxr('metal', px - 0.5, px + 0.5, py - 0.5, py + 0.5, hz - 2 + k * 1.2, hz - 1.6 + k * 1.2)
    beam('drewno', (px, py, hz + 12.6), (px + 6.5, py, hz + 12.6), 0.45)
    beam('drewno', (px, py, hz + 9.6), (px + 2.4, py, hz + 12.5), 0.35)
    cyl('zloto', (px, py, hz + 14.0), 0.45, 0.9, 6, 0.0)
    # pennant: long navy tongue from the arm, hanging and turned toward the approach
    banner((px + 3.9, py, hz + 12.1), 3.8, 10.5, (0, 0, 0))
    return fz


def gate():
    """Timber gate arch + covered walkway from the tower face (x=-10.4) to the right pier."""
    xL, xR = TE, PX0
    # posts: two pairs (front y=-POST_Y, back y=+POST_Y), each on a stone footing
    for sx in (-1, 1):
        for sy in (-1, 1):
            x, y = sx * POST_X, sy * POST_Y
            hull('k_dark', [(x - 1.2, y - 1.2, -0.5), (x + 1.2, y - 1.2, -0.5), (x + 1.2, y + 1.2, -0.5),
                            (x - 1.2, y + 1.2, -0.5), (x - 0.95, y - 0.95, 1.6), (x + 0.95, y - 0.95, 1.6),
                            (x + 0.95, y + 0.95, 1.6), (x - 0.95, y + 0.95, 1.6)])
            boxr('drewno', x - POST_T / 2, x + POST_T / 2, y - POST_T / 2, y + POST_T / 2, 1.6, LINTEL_Z)
            for z in (4.0, 12.5):  # iron bands
                boxr('metal', x - 0.8, x + 0.8, y - 0.8, y + 0.8, z, z + 0.4)
            # ties into the stone behind
            bxx = sx * (POST_X + 0.9)
            beam('metal', (x, y, 9.0), (bxx, y, 9.0), 0.3)
        # side braces between front and back posts
        beam('drewno', (sx * POST_X, -POST_Y, 6.0), (sx * POST_X, POST_Y, 12.0), 0.6)
        beam('drewno', (sx * POST_X, POST_Y, 6.0), (sx * POST_X, -POST_Y, 12.0), 0.6)
    # lintels and the arch timber on both faces
    for sy in (-1, 1):
        y = sy * POST_Y
        boxr('drewno', xL, xR, y - 0.9, y + 0.9, LINTEL_Z, LINTEL_Z + 1.5)
        # segmental arch: 7 chunky segments from post to post, underside 14.6 at the posts, 16.0 at the crown
        n = 7
        pts = []
        for i in range(n + 1):
            t = i / n
            x = -POST_X + 0.7 + t * (2 * POST_X - 1.4)
            u = x / (POST_X - 0.7)
            z = 14.6 + 1.4 * (1 - u * u)
            pts.append((x, z))
        for i in range(n):
            (xa, za), (xb, zb) = pts[i], pts[i + 1]
            beam('drewno', (xa, y, za + 0.45), (xb, y, zb + 0.45), 0.9 if sy < 0 else 0.8, 1.0)
        # king posts between arch and lintel
        for x in (-5.0, 0.0, 5.0):
            u = x / (POST_X - 0.7)
            z = 14.6 + 1.4 * (1 - u * u) + 0.9
            boxr('drewno', x - 0.35, x + 0.35, y - 0.35, y + 0.35, z, LINTEL_Z)
        # knee braces from posts to arch ends
        for sx in (-1, 1):
            beam('drewno', (sx * POST_X, y, 11.6), (sx * (POST_X - 2.6), y, 15.2), 0.7)
    # walkway deck: joists across, planks, railing, gabled slate roof
    for x in [xL + 1 + k * 2.2 for k in range(10)]:
        if x > xR - 0.5:
            break
        boxr('drewno', x - 0.35, x + 0.35, -POST_Y - 1.2, POST_Y + 1.2, LINTEL_Z + 1.5, DECK - 0.35)
        box('drewno', (x, -POST_Y - 1.35, LINTEL_Z + 1.25), (0.7, 0.4, 0.7))
    boxr('deski', xL, xR + 0.2, -POST_Y - 1.0, POST_Y + 1.0, DECK - 0.35, DECK)
    # front board along the deck edge (a fascia that reads from the road)
    boxr('drewno', xL, xR, -POST_Y - 1.25, -POST_Y - 0.85, LINTEL_Z + 1.4, DECK + 0.2)
    rz = DECK + 3.4
    for sy in (-1, 1):
        y = sy * (POST_Y + 0.6)
        for k in range(9):
            x = xL + 0.6 + k * (xR - xL - 1.2) / 8
            boxr('drewno', x - 0.35, x + 0.35, y - 0.35, y + 0.35, DECK, DECK + 7.0)
            if k < 8:
                xn = xL + 0.6 + (k + 1) * (xR - xL - 1.2) / 8
                # planked parapet (lower half) – crenel-like breastwork
                boxr('deski', x + 0.3, xn - 0.3, y - 0.2, y + 0.2, DECK, DECK + 2.3)
        beam('drewno', (xL, y, rz - 1.0), (xR, y, rz - 1.0), 0.5)
        beam('drewno', (xL, y, DECK + 7.0), (xR + 0.2, y, DECK + 7.0), 0.7)
    # roof: ridge along X, eaves past the deck, steep
    ey = POST_Y + 0.6 + 1.8
    zr0, zr1 = DECK + 7.2, DECK + 11.4
    xr1 = xR + 1.2
    for sy in (-1, 1):
        hull('dach', [(xL, sy * ey, zr0), (xr1, sy * ey, zr0), (xL, sy * ey, zr0 + 0.45), (xr1, sy * ey, zr0 + 0.45),
                      (xL, 0, zr1), (xr1, 0, zr1), (xL, 0, zr1 + 0.45), (xr1, 0, zr1 + 0.45)])
        for k in range(4):
            t = (k + 0.6) / 5
            z = zr0 + 0.45 + t * (zr1 - zr0) + 0.1
            yy = sy * ey * (1 - t) + sy * 0.12
            beam('listwy', (xL, yy, z), (xr1, yy, z), 0.22, 0.45)
        beam('drewno', (xL, sy * (ey + 0.1), zr0 + 0.05), (xr1, sy * (ey + 0.1), zr0 + 0.05), 0.6, 0.5)
    beam('listwy', (xL, 0, zr1 + 0.55), (xr1 + 0.1, 0, zr1 + 0.55), 0.6, 1.0)
    # open gable over the pier: boards + a carved wolf finial
    prism('drewno', [(-ey, 0), (ey, 0), (0, zr1 - zr0 + 0.2)], 0.4, mtx((xr1 - 0.2, 0, zr0), (0, 0, math.pi / 2)))
    hull('rzezba', [(xr1 + 0.1, 0, zr1 + 0.4), (xr1 + 0.1, 0, zr1 + 2.6), (xr1 + 0.1, 0.5, zr1 + 0.8),
                    (xr1 + 0.1, -0.5, zr1 + 0.8), (xr1 + 0.6, 0, zr1 + 1.0)])
    # the carved wolf head over the arch (front face) and a small one at the back
    for sy, s in ((-1, 1.6), (1, 1.1)):
        y = sy * (POST_Y + 0.95)
        rot = (0, 0, 0) if sy < 0 else (0, 0, math.pi)
        c = Vector((0, y, LINTEL_Z + 0.6))
        M = mtx(c, rot) @ Matrix.Scale(s, 4)
        prism('rzezba', WOLF, 0.5, M)
        # muzzle pushes forward, brow ridge
        hull('rzezba', [M @ Vector(p) for p in [(-0.32, 0, 0.05), (0.32, 0, 0.05), (-0.22, 0, -0.75), (0.22, 0, -0.75),
                                                 (-0.16, -0.75, -0.25), (0.16, -0.75, -0.25), (-0.1, -0.8, -0.62),
                                                 (0.1, -0.8, -0.62)]])
        prism('metal', [(-0.13, -0.55), (0.13, -0.55), (0, -0.7)], 0.3, M @ mtx((0, -0.72, 0)))
        for sx in (-1, 1):
            e = [(sx * x, z) for x, z in EYE]
            prism('ogien' if sy < 0 else 'metal', e if sx > 0 else e[::-1], 0.62, M)
            ear = [(sx * x, z) for x, z in EAR_IN]
            prism('metal', ear if sx > 0 else ear[::-1], 0.58, M)
    # small banners hanging from the front fascia
    for sx in (-1, 1):
        banner((sx * 5.6, -POST_Y - 1.35, LINTEL_Z + 1.2), 2.2, 4.0, (0, 0, 0), emblem=True)
    # lanterns on the front posts, facing the approach
    for sx in (-1, 1):
        lantern((sx * (POST_X - 0.3), -POST_Y - 2.0, 10.0), bracket=(sx * POST_X, -POST_Y - 0.7, 10.2))
    # gate leaves, open, flush against the passage sides behind the back posts
    for sx in (-1, 1):
        x = sx * (POST_X - 0.3)
        y0, y1 = POST_Y + 0.8, POST_Y + 9.4
        for k in range(6):
            y = y0 + (k + 0.5) * (y1 - y0) / 6
            boxr('deski', x - 0.25, x + 0.25, y - 0.68, y + 0.68, 0.4, 13.4 + (0.3 if k in (2, 3) else 0))
        for z in (2.5, 7.0, 11.5):
            boxr('metal', x - 0.4, x + 0.4, y0, y1, z, z + 0.45)
        beam('drewno', (x - sx * 0.35, y0 + 0.3, 2.7), (x - sx * 0.35, y1 - 0.3, 11.3), 0.5)
    # door from the walkway into the tower
    boxr('szczelina', TE, TE + 0.3, -1.7, 1.7, DECK, DECK + 5.4)
    hull('k_light', [(TE, -2.4, DECK + 5.4), (TE, 2.4, DECK + 5.4), (TE + 0.35, -2.4, DECK + 5.4), (TE + 0.35, 2.4, DECK + 5.4),
                     (TE, 0, DECK + 7.0), (TE + 0.35, 0, DECK + 7.0)])


T_IN = 1.6


def pier():
    """Stone pier on the right side, against the gorge wall; carries the walkway end and a banner."""
    x0, x1, y0, y1 = PX0, PX1, -PY, PY
    hull('k_dark', [(x0 - 0.8, y0 - 0.8, -1.5), (x1 + 2, y0 - 0.8, -1.5), (x1 + 2, y1 + 0.8, -1.5), (x0 - 0.8, y1 + 0.8, -1.5),
                    (x0 - 0.2, y0 - 0.2, 3.0), (x1, y0 - 0.2, 3.0), (x1, y1 + 0.2, 3.0), (x0 - 0.2, y1 + 0.2, 3.0)])
    boxr('k_mid', x0, x1, y0, y1, 3.0, DECK)
    for cy, sy in ((y0, -1), (y1, 1)):
        quoins(x0 - 0.25, cy + sy * 0.25, 3.2, DECK, -1, sy, int(cy * 5 + 7))
    masonry_face(x0, x1, 3.0, DECK, 'x', y0, -1, 9, 21, skip=((x0, x1, 7, 16.5),))
    masonry_face(y0, y1, 3.0, DECK, 'y', x0, -1, 10, 22)
    boxr('k_dark', x0 - 0.35, x1 + 0.35, y0 - 0.35, y1 + 0.35, DECK - 0.8, DECK)
    # low merlons on the pier top beside the walkway end
    for k, (cx, cy) in enumerate(((x1 - 0.8, y0 + 0.8), (x1 - 0.8, y1 - 0.8), (x1 - 0.8, 0.0))):
        boxr('k_mid', cx - 0.8, cx + 0.8, cy - 0.8, cy + 0.8, DECK, DECK + 2.4 - 0.6 * (k == 2))
    banner(((x0 + x1) / 2 + 0.2, y0 - 0.3, 16.2), 3.6, 8.6, (0, 0, 0))
    lantern((x0 - 0.9, y0 - 0.9, 6.4), bracket=(x0, y0, 6.6), light=False)


def buttress_rocks():
    """The gorge wall the tower and pier are set into (exported: the terrain meets these)."""
    k = 0
    for c, s in (((TX - 9, TY + 5, 4), (7, 9, 9)), ((TX - 7, TY - 6, 2), (6, 6, 5)), ((TX - 3, TY + 9.5, 3), (7, 5, 7)),
                 ((TX - 10, TY - 2, 10), (5, 8, 10)), ((TX + 4, TY + 9, 1), (5, 4, 4)), ((TX - 5, TY - 8.5, 0), (4.5, 3.5, 3)),
                 ((PX1 + 3, 5, 4), (6, 7, 9)), ((PX1 + 2, -5, 2), (5, 5, 6)), ((PX1 + 4, 0, 11), (5, 7, 9)),
                 ((PX0 + 1.5, 5.8, 1), (4, 3, 3)), ((PX0 + 0.5, -5.2, 0.2), (3, 2.5, 2))):
        rock('rock' if k % 2 else 'rock2', c, s, 300 + k)
        if k % 3 == 0:
            rock('mech2' if k % 2 else 'mech', (c[0], c[1], c[2] + s[2] * 0.75), (s[0] * 0.6, s[1] * 0.6, s[2] * 0.22), 400 + k)
        k += 1


# ---------------------------------------------------------------- render-only context
CTXBM = {}


def ctx_bm(m):
    if m not in CTXBM:
        CTXBM[m] = bmesh.new()
    return CTXBM[m]


def context_scene():
    global BM
    keep = BM
    BM = CTXBM
    rr = random.Random(7)
    # ground and road
    boxr('c_grass2', -2000, 2000, -2000, 2000, -1.0, -0.05)
    boxr('c_ground', -13, 13, -200, 400, -0.6, 0.02)
    for k in range(260):
        y = -200 + k * 2.3
        for j in range(5):
            x = -8 + j * 4 + (k % 2) * 2 + rr.uniform(-0.4, 0.4)
            if abs(x) < 9:
                box('c_cobble' if (j + k) % 3 else 'c_cobble2', (x, y, 0.05), (1.8, 2.0, 0.2), (0, 0, rr.uniform(-0.1, 0.1)))
    # gorge cliffs (L / R groups, so the 3/4 shot can drop the near side): behind the tower and pier they reach
    # about the tower's upper string course; toward the meadows (-Y) they step back and down, so the tower reads
    for side, g in ((-1, 'L:'), (1, 'R:')):
        for k in range(64):
            y = rr.uniform(-150, 170)
            back = max(0.0, (-y - 6) / 100)                     # 0 at the gate, 1 at 100 studs toward the meadows
            x0 = 27 if side < 0 else 21
            x = side * (x0 + rr.uniform(0, 12) + back * 70)
            hgt = (22 + rr.uniform(0, 9)) * (1 - 0.6 * min(1, back))
            rock(g + ('c_rock' if k % 2 else 'c_rock2'), (x, y, hgt * 0.3), (rr.uniform(9, 15), rr.uniform(9, 15), hgt),
                 900 + k + side * 100, 13)
    # pines on the cliff tops (ray cast onto the rocks)
    from mathutils.bvhtree import BVHTree
    for side, g in ((-1, 'L:'), (1, 'R:')):
        tmp = bmesh.new()
        for key in (g + 'c_rock', g + 'c_rock2'):
            src = CTXBM[key]
            mp = {v: tmp.verts.new(v.co) for v in src.verts}
            for f in src.faces:
                try:
                    tmp.faces.new([mp[v] for v in f.verts])
                except ValueError:
                    pass
        tree = BVHTree.FromBMesh(tmp)
        placed = 0
        for k in range(400):
            if placed >= 34:
                break
            y = rr.uniform(-60, 170)
            x = side * rr.uniform(26, 70)
            hit = tree.ray_cast(Vector((x, y, 200)), Vector((0, 0, -1)))
            if hit[0] is None or hit[0].z < 8 or hit[1].z < 0.6:
                continue
            z = hit[0].z - 0.8
            sc_ = rr.uniform(0.8, 1.3)
            cyl(g + 'c_trunk', (x, y, z), 0.5 * sc_, 2.0 * sc_, 5)
            for i, (rad, zz) in enumerate(((3.4, 1.4), (2.7, 4.0), (1.9, 6.5), (1.1, 8.6))):
                cyl(g + ('c_pine' if k % 2 else 'c_pine2'), (x, y, z + zz * sc_), rad * sc_, 3.6 * sc_, 6, 0.0)
            placed += 1
        tmp.free()
    # mountains far behind (the Forest highlands) with snow caps
    for k in range(9):
        x = -300 + k * 75 + rr.uniform(-20, 20)
        y = 380 + rr.uniform(-30, 60)
        h = rr.uniform(120, 200)
        w = rr.uniform(55, 85)
        rock('c_far', (x, y, 0), (w, 45, h), 2000 + k, 9, flat=0.05)
    # the 5-stud figure under the gate
    fx, fy = 0.4, 1.0
    boxr('c_man', fx - 0.55, fx - 0.05, fy - 0.3, fy + 0.3, 0, 2.2)
    boxr('c_man', fx + 0.05, fx + 0.55, fy - 0.3, fy + 0.3, 0, 2.2)
    boxr('c_man', fx - 0.65, fx + 0.65, fy - 0.38, fy + 0.38, 2.2, 4.0)
    boxr('c_man', fx - 1.0, fx - 0.68, fy - 0.3, fy + 0.3, 2.0, 3.9)
    boxr('c_man', fx + 0.68, fx + 1.0, fy - 0.3, fy + 0.3, 2.0, 3.9)
    box('c_man', (fx, fy, 4.5), (0.8, 0.8, 1.0))
    BM = keep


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
    # render only: the flame glows from inside instead of catching the sun (AgX turned the lit orange white)
    fm = bpy.data.materials.get('plomien')
    if fm:
        pn = fm.node_tree.nodes.get('Principled BSDF')
        pn.inputs['Base Color'].default_value = (0.05, 0.015, 0.0, 1)
        pn.inputs['Emission Strength'].default_value = 3.0
    # low warm sun (ColorShift_Top 255,170,120) from the west-southwest + a cool sky fill
    sun = bpy.data.objects.new('sun', bpy.data.lights.new('sun', 'SUN'))
    sun.data.energy = 2.6
    sun.data.color = (1.0, 0.58, 0.38)
    sun.data.angle = 0.05
    sun.rotation_euler = Euler((math.radians(75), 0, math.radians(40)), 'XYZ')  # from the meadows side, low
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
        # (1) approach along the road from the Meadows side, a little above eye height
        ((7.0, -110.0, 10.0), (-4.0, 0.0, 25.0), 34, ()),
        # (2) 3/4 from the meadows side and above (game camera ~35 deg), the near right cliff hidden
        ((66.0, -72.0, 54.0), (-6.0, 0.0, 25.0), 30, ('ctx_R:',)),
        # (3) player height just before the gate: the 5-stud figure under the arch
        ((-4.0, -24.0, 5.6), (1.0, 6.0, 12.0), 20, ()),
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
    top0 = tower()
    platform(top0)
    gate()
    pier()
    buttress_rocks()
    sc = bpy.context.scene
    model = bpy.data.collections.new('wieza_wawozu')
    sc.collection.children.link(model)
    objs = build_objects(BM, 'wieza_', PAL, model)
    n = tris(objs)
    zs = [(o.matrix_world @ v.co).z for o in objs for v in o.data.vertices]
    print('TRIS', n, 'HEIGHT', round(max(zs), 2), 'MATERIALS', len(objs))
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
