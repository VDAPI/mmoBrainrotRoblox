"""Chata nad Zamarzniętym Jeziorem / Obóz Traperów v01 (swiat.chata-traperow): a cosy, safe trappers' outpost on the
shore of a frozen lake, Lodowe Szczyty (lvl 70-100). PLAN.md §9 Frostpeak "chata nad zamarzniętym jeziorem", outposts
"Obóz Traperów, Schronisko".

On the land (-Y): a large log lodge (main hall with a steep snow-laden roof, a stone chimney, a covered porch with
pelts and antlers, warm windows) with a lower west wing; two smaller log cabins; a food cache on stilts; a fur-drying
rack with hoop stretchers; a row of three dog kennels and a loaded dog sled (no animals); a woodpile with a chopping
block; a lookout platform on the shore; snowy pines; the outpost kit: wagon-stop sign (wheel emblem), notice board,
campfire with log benches, lantern posts, log steps down to the ice and a stockfish rack. On the ice (+Y): four
ice-fishing holes with stools, rods, tip-up flags, buckets and windbreaks (one with a hide cone tent), a rowboat frozen
into the ice, cracks, a pressure ridge of ice slabs and snow drifts.

Units: 1 Blender unit = 1 stud. Origin = shore line at x 0, ICE LEVEL (z 0). Land z DZ = 2. Blender Z up, GLB Y up.
One mesh per group (multi-material), emissive parts in <group>_swiatlo; marker `world_trapper_lodge_01__ref`.

    /tmp/bpyenv/bin/python build.py --ver v01 [--no-render] [--samples 24] [--shots 123] [--threads 1] [--pct 100]

Writes <ver>.glb, <ver>_1.png (approach along the road), <ver>_2.png (3/4 game camera from the lake),
<ver>_3.png (player eye on the ice, 5-stud figure), <ver>_4.png (orthographic plan for the montage).
Ice sheet, shore bank, road, far pines, mountains, chimney smoke and the figure are render-only.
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
REF = 'world_trapper_lodge_01'

# ---------------------------------------------------------------- palette (Frostpeak: Lodowa Strażnica + trapper timber)
PAL = {
    # logs and timber
    'log': '#6A4A30', 'log2': '#5A3D27', 'log3': '#7A5636', 'czolo': '#B58E5E', 'deski': '#7C5636', 'belki': '#3C281A',
    'drzwi': '#4A3020', 'stare': '#76685A', 'kora': '#3A2D22',
    # roof, stone, iron
    'dach': '#474650', 'dach_l': '#34333B', 'kamien': '#8A8885', 'kamien2': '#A9A59E', 'k_dark': '#5C5A58',
    'metal': '#2B2B30', 'zloto': '#B08A4A', 'szczelina': '#14161E',
    # snow and ice
    'snieg': '#E4EAF1', 'snieg2': '#CBD5E2', 'lod': '#A9D6EA', 'lod2': '#6EA7C4', 'rysa': '#2C4E63', 'woda': '#10252F',
    # trappers' things
    'futro': '#6B5A48', 'futro2': '#8A6E50', 'futro3': '#D9D2C4', 'futro4': '#4A3A2E', 'skora': '#B89A70',
    'wiklina': '#8A7048', 'lina': '#A8926A', 'plotno': '#8E7B5C', 'okiennice': '#2F4F5A', 'czerwien': '#8C3A2A',
    'kosc': '#D8CDB4', 'papier': '#E8DEC4', 'ryba': '#9EAAB0', 'siano': '#C9AE6A', 'sosna': '#22402D',
    'sosna2': '#294A35', 'sztandar': '#1A4E58',
    # emissive
    'ogien': '#FFB35C', 'plomien': '#FF7A1F', 'okno': '#F4B862', 'zar': '#FF6A1A',
}
EMIT = {'ogien': 1.6, 'plomien': 0.9, 'okno': 1.5, 'zar': 1.8}
EMISSIVE = set(EMIT)
ROUGH = {'metal': 0.45, 'zloto': 0.4, 'lod': 0.2, 'lod2': 0.25, 'snieg': 0.75, 'woda': 0.05}
CTX = {'c_snow': '#DDE4EE', 'c_snow2': '#C9D3E0', 'c_path': '#AEB8C6', 'c_rut': '#8F98A6', 'c_rock': '#615A53',
       'c_pine': '#22402D', 'c_pine2': '#294A35', 'c_trunk': '#3A2D22', 'c_far': '#3A4660', 'c_far2': '#465373',
       'c_man': '#3C4560', 'c_man2': '#7A4A2E', 'c_bed': '#2A3E52'}

DZ = 2.0        # land level; ice is z 0


def lin(h):
    h = h.lstrip('#')
    out = []
    for i in (0, 2, 4):
        c = int(h[i:i + 2], 16) / 255
        out.append(c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4)
    return out


# ---------------------------------------------------------------- geometry store: group:material -> bmesh
BM = {}
G = 'oboz'
LIGHTS = []   # (pos, watts, range, colour)
SPOTS = []    # (name, x, y, facing rad)


def bm(m):
    k = G + ':' + m
    if k not in BM:
        BM[k] = bmesh.new()
    return BM[k]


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
XF = [Matrix.Identity(4)]


def X():
    return XF[-1]


def mtx(c, rot=(0, 0, 0)):
    return Matrix.Translation(Vector(c)) @ Euler(rot, 'XYZ').to_matrix().to_4x4()


class local:
    def __init__(self, c, rz=0.0, s=1.0, rx=0.0, ry=0.0):
        c = tuple(c) + (0.0,) * (3 - len(c))
        self.M = X() @ mtx(c, (rx, ry, rz)) @ Matrix.Scale(s, 4)

    def __enter__(self):
        XF.append(self.M)

    def __exit__(self, *a):
        XF.pop()


def P(p):
    return X() @ Vector(p)


def box(m, c, s, rot=(0, 0, 0)):
    hx, hy, hz = s[0] / 2, s[1] / 2, s[2] / 2
    v = [(-hx, -hy, -hz), (hx, -hy, -hz), (hx, hy, -hz), (-hx, hy, -hz),
         (-hx, -hy, hz), (hx, -hy, hz), (hx, hy, hz), (-hx, hy, hz)]
    M = X() @ mtx(c, rot)
    b = bm(m)
    vs = [b.verts.new(M @ Vector(p)) for p in v]
    for f in CUBE_F:
        b.faces.new([vs[i] for i in f])


def boxr(m, x0, x1, y0, y1, z0, z1, rot=(0, 0, 0)):
    box(m, ((x0 + x1) / 2, (y0 + y1) / 2, (z0 + z1) / 2), (abs(x1 - x0), abs(y1 - y0), abs(z1 - z0)), rot)


def hull(m, pts, M=None):
    b = bmesh.new()
    T = X() if M is None else X() @ M
    vs = [b.verts.new(T @ Vector(p)) for p in pts]
    r = bmesh.ops.convex_hull(b, input=vs)
    junk = list({g for g in r['geom_interior'] + r['geom_unused'] if isinstance(g, bmesh.types.BMVert)})
    if junk:
        bmesh.ops.delete(b, geom=junk, context='VERTS')
    bmesh.ops.dissolve_limit(b, angle_limit=0.01, verts=b.verts, edges=b.edges)
    bmesh.ops.recalc_face_normals(b, faces=b.faces)
    merge(b, m)


def beam(m, a, b_, t, w=None):
    a, b_ = Vector(a), Vector(b_)
    d = b_ - a
    L = d.length
    w = w or t
    q = d.to_track_quat('Z', 'Y')
    M = Matrix.Translation((a + b_) / 2) @ q.to_matrix().to_4x4()
    hx, hy = w / 2, t / 2
    hull(m, [(sx * hx, sy * hy, sz * L / 2) for sx in (-1, 1) for sy in (-1, 1) for sz in (-1, 1)], M)


def rope(a, b_, sag=0.4, t=0.12, m='lina'):
    a, b_ = Vector(a), Vector(b_)
    mid = (a + b_) / 2 - Vector((0, 0, sag))
    beam(m, a, mid, t)
    beam(m, mid, b_, t)


def log(m, a, b_, r, n=6, r2=None):
    a, b_ = Vector(a), Vector(b_)
    d = b_ - a
    r2 = r if r2 is None else r2
    q = d.to_track_quat('Z', 'Y')
    M = Matrix.Translation(a) @ q.to_matrix().to_4x4()
    pts = []
    for i in range(n):
        an = 2 * math.pi * (i + 0.5) / n
        pts.append((r * math.cos(an), r * math.sin(an), 0))
        pts.append((r2 * math.cos(an), r2 * math.sin(an), d.length))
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


def ell(m, c, r, nr=7, ns=4, rot=(0, 0, 0)):
    pts = []
    for j in range(1, ns):
        th = math.pi * j / ns
        for i in range(nr):
            ph = 2 * math.pi * (i + 0.5 * (j % 2)) / nr
            pts.append((r[0] * math.sin(th) * math.cos(ph), r[1] * math.sin(th) * math.sin(ph), r[2] * math.cos(th)))
    pts += [(0, 0, r[2]), (0, 0, -r[2])]
    hull(m, pts, mtx(c, rot))


def prism(m, pts2, depth, M=None):
    """Flat shape from a 2D outline in the local XZ plane, depth along local Y (centred)."""
    b = bmesh.new()
    vs = [b.verts.new((x, -depth / 2, z)) for x, z in pts2]
    f = b.faces.new(vs)
    r = bmesh.ops.extrude_face_region(b, geom=[f])
    nv = [g for g in r['geom'] if isinstance(g, bmesh.types.BMVert)]
    bmesh.ops.translate(b, verts=nv, vec=(0, depth, 0))
    bmesh.ops.recalc_face_normals(b, faces=b.faces)
    bmesh.ops.transform(b, matrix=X() @ (M if M is not None else Matrix.Identity(4)), verts=b.verts)
    merge(b, m)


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


def drift(c, sx, sy, h, seed, rz=0.0, m='snieg'):
    """Low soft snow drift lying on the ground at c (z of c = ground)."""
    rr = random.Random(seed)
    pts = []
    for i in range(9):
        a = 2 * math.pi * i / 9 + rr.uniform(-0.2, 0.2)
        k = rr.uniform(0.8, 1.05)
        pts.append((sx * k * math.cos(a), sy * k * math.sin(a), -0.05))
        pts.append((sx * 0.55 * k * math.cos(a), sy * 0.55 * k * math.sin(a), h * rr.uniform(0.6, 0.9)))
    pts.append((rr.uniform(-0.2, 0.2) * sx, rr.uniform(-0.2, 0.2) * sy, h))
    hull(m, pts, mtx(c, (0, 0, rz)))


def icicles(a, b, z, seed, lmax=2.4, step=1.1):
    rr = random.Random(seed)
    a, b = Vector(a), Vector(b)
    L = (b - a).length
    n = max(2, int(L / step))
    for i in range(n):
        if rr.random() < 0.25:
            continue
        t = (i + rr.uniform(0.15, 0.85)) / n
        p = a + (b - a) * t
        ln = rr.uniform(0.4, lmax) * (1.0 if rr.random() < 0.75 else 0.45)
        r = rr.uniform(0.16, 0.3)
        hull('lod', [(p.x + r * math.cos(k * 2.1 + 0.3), p.y + r * math.sin(k * 2.1 + 0.3), z) for k in range(3)]
             + [(p.x, p.y, z - ln)])


def disc(m, c, r, n, nrm, rot0=0.0):
    """Single-sided n-gon (cut log end), facing along the local direction nrm (unit axis vector)."""
    nv = Vector(nrm).normalized()
    u = nv.orthogonal().normalized()
    w = nv.cross(u)
    C = Vector(c)
    b = bm(m)
    pts = [C + (u * math.cos(2 * math.pi * i / n + rot0) + w * math.sin(2 * math.pi * i / n + rot0)) * r for i in range(n)]
    vs = [b.verts.new(X() @ p) for p in pts]
    f = b.faces.new(vs)
    f.normal_update()
    if f.normal.dot((X().to_3x3() @ nv)) < 0:
        f.normal_flip()


def lantern(c, size=1.0, watts=200, rng=16):
    x, y, z = c
    s = size
    cyl('metal', (x, y, z + 0.55 * s), 0.62 * s, 0.45 * s, 4, 0.12 * s, (0, 0, math.pi / 4))
    box('ogien', (x, y, z), (0.7 * s, 0.7 * s, 1.0 * s))
    box('metal', (x, y, z + 0.5 * s), (0.82 * s, 0.82 * s, 0.12 * s))
    box('metal', (x, y, z - 0.6 * s), (0.85 * s, 0.85 * s, 0.2 * s))
    hull('snieg', [(x - 0.3 * s, y - 0.3 * s, z + 0.95 * s), (x + 0.3 * s, y + 0.3 * s, z + 0.95 * s),
                   (x + 0.3 * s, y - 0.3 * s, z + 0.95 * s), (x, y, z + 1.25 * s)])
    LIGHTS.append((tuple(P((x, y, z))), watts * s * s, rng, (1.0, 0.64, 0.32)))


def lamp_post(x, y, h=7.0, arm=(0, 1), z=DZ):
    log('log2', (x, y, z - 0.3), (x, y, z + h), 0.32, 6, 0.26)
    ax, ay = x + arm[0] * 1.8, y + arm[1] * 1.8
    beam('belki', (x, y, z + h - 0.4), (ax, ay, z + h - 0.4), 0.28)
    beam('belki', (x, y, z + h - 1.6), (x + arm[0] * 1.0, y + arm[1] * 1.0, z + h - 0.5), 0.2)
    beam('metal', (ax, ay, z + h - 0.4), (ax, ay, z + h - 1.0), 0.07)
    lantern((ax, ay, z + h - 1.7), 0.8, 220, 18)
    hull('snieg', [(x - 0.3, y - 0.3, z + h), (x + 0.3, y + 0.3, z + h), (x - 0.3, y + 0.3, z + h), (x, y, z + h + 0.5)])


def wheel_emblem(c, r, depth=0.2, mat='zloto', n=10, spokes=6):
    """Carved wagon wheel (the outpost network's sign) in the local XZ plane at c."""
    x0, y0, z0 = c
    for i in range(n):
        a0 = 2 * math.pi * i / n
        a1 = 2 * math.pi * (i + 1) / n
        beam(mat, (x0 + r * math.cos(a0), y0, z0 + r * math.sin(a0)), (x0 + r * math.cos(a1), y0, z0 + r * math.sin(a1)),
             depth, r * 0.2)
    for i in range(spokes):
        a = math.pi * i / spokes * 2
        beam(mat, (x0, y0, z0), (x0 + r * 0.92 * math.cos(a), y0, z0 + r * 0.92 * math.sin(a)), depth * 0.9, r * 0.1)
    cyl(mat, (x0, y0 - depth * 0.6, z0), r * 0.22, depth * 1.2, 6, None, (math.pi / 2, 0, 0))


# ================================================================ log buildings
DL = 1.0      # log diameter
LR = 0.56     # log radius (slight overlap between rows)


def face_rz(face):
    return {'f': 0.0, 'b': math.pi, 'r': -math.pi / 2, 'l': math.pi / 2}[face]


def window(u, zc, half, w=2.4, h=2.4, shutters=True, lamp=True, seed=0):
    """Warm window on a log face whose outer surface is at local y = half + LR (local frame of the face)."""
    y0 = half + LR - 0.15
    boxr('okno', u - w / 2, u + w / 2, y0 - 0.2, y0 + 0.08, zc - h / 2, zc + h / 2)
    boxr('belki', u - 0.12, u + 0.12, y0, y0 + 0.2, zc - h / 2, zc + h / 2)
    boxr('belki', u - w / 2, u + w / 2, y0, y0 + 0.2, zc - 0.1, zc + 0.14)
    for s in (-1, 1):
        boxr('belki', u + s * (w / 2 + 0.2) - 0.22, u + s * (w / 2 + 0.2) + 0.22, y0 - 0.05, y0 + 0.4, zc - h / 2 - 0.2,
             zc + h / 2 + 0.3)
    boxr('belki', u - w / 2 - 0.55, u + w / 2 + 0.55, y0 - 0.05, y0 + 0.45, zc + h / 2, zc + h / 2 + 0.45)
    boxr('deski', u - w / 2 - 0.6, u + w / 2 + 0.6, y0 - 0.05, y0 + 0.75, zc - h / 2 - 0.42, zc - h / 2 - 0.12)
    hull('snieg', [(u - w / 2 - 0.55, y0 + 0.05, zc - h / 2 - 0.12), (u + w / 2 + 0.55, y0 + 0.05, zc - h / 2 - 0.12),
                   (u - w / 2 - 0.5, y0 + 0.72, zc - h / 2 - 0.12), (u + w / 2 + 0.5, y0 + 0.72, zc - h / 2 - 0.12),
                   (u - w / 2 + 0.1, y0 + 0.2, zc - h / 2 + 0.2), (u + w / 2 - 0.1, y0 + 0.2, zc - h / 2 + 0.2)])
    hull('snieg', [(u - w / 2 - 0.55, y0 + 0.1, zc + h / 2 + 0.45), (u + w / 2 + 0.55, y0 + 0.1, zc + h / 2 + 0.45),
                   (u - w / 2 - 0.5, y0 + 0.45, zc + h / 2 + 0.45), (u + w / 2 + 0.5, y0 + 0.45, zc + h / 2 + 0.45),
                   (u, y0 + 0.2, zc + h / 2 + 0.75)])
    icicles((u - w / 2 - 0.4, y0 + 0.65, 0), (u + w / 2 + 0.4, y0 + 0.65, 0), zc - h / 2 - 0.42, seed, 1.0, 0.7)
    if shutters:
        for s in (-1, 1):
            x0 = u + s * (w / 2 + 0.45)
            x1 = x0 + s * (w / 2 + 0.1)
            boxr('okiennice', x0, x1, y0 + 0.1, y0 + 0.35, zc - h / 2 - 0.1, zc + h / 2 + 0.1)
            for zz in (zc - h / 2 + 0.35, zc + h / 2 - 0.35):
                boxr('belki', x0, x1, y0 + 0.34, y0 + 0.46, zz - 0.13, zz + 0.13)
    if lamp:
        LIGHTS.append((tuple(P((u, y0 + 1.6, zc))), 160, 14, (1.0, 0.66, 0.34)))


def door(u, half, w=3.0, h=5.4, lamp=True):
    y0 = half + LR - 0.2
    for k in range(4):
        x0 = u - w / 2 + k * w / 4
        boxr('drzwi', x0 + 0.03, x0 + w / 4 - 0.03, y0 - 0.25, y0 + 0.12,
             DZ + 0.3, DZ + 0.3 + h)
    for zz in (DZ + 1.3, DZ + h - 0.7):
        boxr('belki', u - w / 2, u + w / 2, y0 + 0.1, y0 + 0.28, zz - 0.25, zz + 0.25)
        boxr('metal', u - w / 2 - 0.05, u - w / 2 + 1.1, y0 + 0.26, y0 + 0.34, zz - 0.12, zz + 0.12)
    beam('belki', (u - w / 2 + 0.3, y0 + 0.2, DZ + 1.5), (u + w / 2 - 0.3, y0 + 0.2, DZ + h - 0.9), 0.18, 0.4)
    cyl('metal', (u + w / 2 - 0.6, y0 + 0.3, DZ + 2.9), 0.28, 0.12, 6, None, (math.pi / 2, 0, 0))
    for s in (-1, 1):
        boxr('belki', u + s * (w / 2 + 0.25) - 0.28, u + s * (w / 2 + 0.25) + 0.28, y0 - 0.1, y0 + 0.5, DZ + 0.2,
             DZ + h + 0.6)
    boxr('belki', u - w / 2 - 0.8, u + w / 2 + 0.8, y0 - 0.1, y0 + 0.55, DZ + h + 0.3, DZ + h + 0.95)
    log('log2', (u - w / 2 - 0.5, y0 + 0.9, DZ + 0.25), (u + w / 2 + 0.5, y0 + 0.9, DZ + 0.25), 0.5, 6)
    if lamp:
        beam('metal', (u + w / 2 + 0.8, y0 + 0.2, DZ + h + 0.3), (u + w / 2 + 0.8, y0 + 1.3, DZ + h + 0.3), 0.12)
        lantern((u + w / 2 + 0.8, y0 + 1.2, DZ + h - 0.75), 0.75, 200, 16)


def gable_roof(W, D, ze, rise, ov=1.6, ovg=1.3, seed=0, snow=True, cross=True):
    """Steep plank roof, ridge along local X, eaves at y +-(D/2+ov); thick snow slab, ridge roll, icicles."""
    slope = rise / (D / 2)
    zr = ze + rise
    Y = D / 2 + ov
    zl = ze - ov * slope
    XG = W / 2 + ovg
    t = 0.45
    for s in (-1, 1):
        hull('dach', [(x, s * yy, z + dz) for x in (-XG, XG) for (yy, z) in ((0, zr), (Y, zl)) for dz in (0, t)])
        # dark course line at the eave (shingle edge)
        hull('dach_l', [(x, s * yy, z + dz) for x in (-XG - 0.05, XG + 0.05) for (yy, z) in ((Y - 1.0, zl + slope * 1.0),
                                                                                              (Y + 0.05, zl - 0.05))
                        for dz in (0, t + 0.08)])
        if snow:
            th = 0.9
            hull('snieg', [(x, s * yy, z) for x in (-XG + 0.1, XG - 0.1)
                           for (yy, z) in ((0, zr + t), (0, zr + t + th), (Y - 1.1, zl + slope * 1.1 + t),
                                           (Y - 1.1, zl + slope * 1.1 + t + th * 0.85))])
            log('snieg', (-XG + 0.15, s * (Y - 1.0), zl + slope * 1.0 + t + 0.25), (XG - 0.15, s * (Y - 1.0),
                zl + slope * 1.0 + t + 0.25), 0.55, 6)
            icicles((-XG + 0.3, s * (Y - 0.15), 0), (XG - 0.3, s * (Y - 0.15), 0), zl - 0.05, seed + (s > 0), 2.6, 1.0)
        # barge boards, crossing above the ridge
        for gx in (-XG - 0.05, XG + 0.05):
            beam('belki', (gx, s * (Y + 0.1), zl + 0.2), (gx, -s * 1.3, zr + 0.2 + 1.3 * slope), 0.32, 0.6)
    if snow:
        log('snieg', (-XG + 0.2, 0, zr + t + 0.55), (XG - 0.2, 0, zr + t + 0.55), 0.75, 6)
    log('log2', (-XG, 0, zr + 0.25), (XG, 0, zr + 0.25), 0.5, 6)
    return zr, slope


def log_house(W, D, H, rise, seed, openings=(), ov=1.6, ovg=1.3, chimney=None, pipe=None, gable_ends=(True, True)):
    """Log house in the current local frame, centred, front = +Y. openings: (face, kind, u[, z]) with face f/b/l/r,
    kind 'w' window / 'd' door. chimney: 'r' or 'l' stone stack outside that gable; pipe: (x, y) stove pipe."""
    rr = random.Random(seed)
    rows = int(round(H / DL))
    ze = DZ + 0.3 + rows * DL
    boxr('k_dark', -W / 2 - 0.4, W / 2 + 0.4, -D / 2 - 0.4, D / 2 + 0.4, DZ - 0.6, DZ + 0.3)
    for k in range(rows):
        z = DZ + 0.3 + DL / 2 + k * DL
        for s in (-1, 1):
            m = rr.choice(('log', 'log', 'log2', 'log3'))
            log(m, (-W / 2 - 0.9, s * D / 2, z), (W / 2 + 0.9, s * D / 2, z), LR, 6)
            zs = z + DL / 2 if k < rows - 1 else z + DL * 0.25
            m = rr.choice(('log', 'log', 'log2', 'log3'))
            log(m, (s * W / 2, -D / 2 - 0.9, zs), (s * W / 2, D / 2 + 0.9, zs), LR, 6)
            # pale cut ends of the long logs
            for e in (-1, 1):
                disc('czolo', (e * (W / 2 + 0.91), s * D / 2, z), LR * 0.85, 6, (e, 0, 0))
                disc('czolo', (s * W / 2, e * (D / 2 + 0.91), zs), LR * 0.85, 6, (0, e, 0))
    zr, slope = gable_roof(W, D, ze, rise, ov, ovg, seed)
    # gable triangles of shortening logs
    for gi, s in enumerate((-1, 1)):
        if not gable_ends[gi]:
            continue
        j = 0
        while True:
            zc = ze + DL / 2 + j * DL
            hw = (zr - zc - 0.4) / slope
            if hw < 0.6:
                break
            log(rr.choice(('log', 'log2', 'log3')), (s * W / 2, -hw, zc), (s * W / 2, hw, zc), LR, 6)
            j += 1
    # openings
    for o in openings:
        face, kind, u = o[0], o[1], o[2]
        half = D / 2 if face in 'fb' else W / 2
        with local((0, 0, 0), face_rz(face)):
            if kind == 'w':
                window(u, o[3] if len(o) > 3 else DZ + 4.0, half, seed=seed + int(u * 7))
            elif kind == 'ws':
                window(u, o[3], half, 1.8, 1.8, shutters=False, seed=seed + int(u * 7))
            else:
                door(u, half)
    if chimney:
        sx = 1 if chimney == 'r' else -1
        x0 = sx * (W / 2 + 0.7)
        x1 = sx * (W / 2 + 3.4)
        xa, xb = min(x0, x1), max(x0, x1)
        boxr('kamien', xa, xb, -1.8, 1.8, DZ - 0.6, ze - 1.0)
        hull('kamien', [(x, y, ze - 1.0) for x in (xa, xb) for y in (-1.8, 1.8)] +
             [(x, y, ze + 1.2) for x in (xa + (0.5 if sx < 0 else 0.0), xb - (0.0 if sx < 0 else 0.5)) for y in (-1.2, 1.2)])
        cxs = (xa + xb) / 2 - sx * 0.25
        boxr('kamien', cxs - 1.1, cxs + 1.1, -1.2, 1.2, ze + 1.0, zr + 3.2)
        boxr('k_dark', cxs - 1.4, cxs + 1.4, -1.5, 1.5, zr + 3.2, zr + 3.7)
        boxr('szczelina', cxs - 0.7, cxs + 0.7, -0.7, 0.7, zr + 3.6, zr + 3.75)
        hull('snieg', [(cxs + dx, dy, zr + 3.7) for dx in (-1.4, 1.4) for dy in (-1.5, -0.75)] + [(cxs, -1.1, zr + 4.1)])
        for k in range(26):
            z = rr.uniform(DZ + 0.4, zr + 2.6)
            wid = 1.2 if z > ze + 1.0 else 1.9
            side = rr.choice(('y-', 'y+', 'x'))
            m = rr.choice(('kamien2', 'kamien2', 'k_dark'))
            bw, bh = rr.uniform(0.8, 1.3), rr.choice((0.5, 0.6, 0.7))
            if side == 'x':
                xo = xb if sx > 0 else xa
                if z > ze + 1.0:
                    xo = cxs + sx * 1.1
                box(m, (xo + sx * 0.08, rr.uniform(-wid + bw / 2, wid - bw / 2), z), (0.2, bw, bh))
            else:
                yo = (-1.2 if z > ze + 1.0 else -1.8) if side == 'y-' else (1.2 if z > ze + 1.0 else 1.8)
                xs = (cxs - 0.6, cxs + 0.6) if z > ze + 1.0 else (xa + 0.5, xb - 0.5)
                box(m, (rr.uniform(*xs), yo + (0.08 if side == 'y+' else -0.08), z), (bw, 0.2, bh))
        SMOKE.append(tuple(P((cxs, 0, zr + 3.8))))
    if pipe:
        px, py = pipe
        zt = zr - abs(py) * slope
        cyl('metal', (px, py, zt - 0.5), 0.42, 3.2, 8)
        cyl('metal', (px, py, zt + 2.7), 0.7, 0.5, 8, 0.1)
        cyl('snieg', (px, py, zt + 2.95), 0.5, 0.25, 6, 0.1)
        SMOKE.append(tuple(P((px, py, zt + 3.3))))
    # snow drifts against the walls
    for k in range(5):
        s = rr.choice((-1, 1))
        if rr.random() < 0.5:
            drift((rr.uniform(-W / 2 + 2, W / 2 - 2), s * (D / 2 + 1.0), DZ), rr.uniform(2.0, 3.5), 1.4, rr.uniform(0.8, 1.6),
                  seed * 10 + k)
        else:
            drift((s * (W / 2 + 1.0), rr.uniform(-D / 2 + 2, D / 2 - 2), DZ), 1.4, rr.uniform(2.0, 3.5), rr.uniform(0.8, 1.6),
                  seed * 10 + k)
    return ze, zr


SMOKE = []


def pelt_frame(c, rz, w=2.0, h=2.8, mat='futro'):
    """Pelt stretched on a slim wooden frame, hung flat on a wall / stood up (local XZ plane)."""
    with local(c, rz):
        prism(mat, [(-w * 0.42, -h * 0.5), (-w * 0.5, -h * 0.2), (-w * 0.46, h * 0.25), (-w * 0.3, h * 0.5),
                    (w * 0.3, h * 0.5), (w * 0.46, h * 0.25), (w * 0.5, -h * 0.2), (w * 0.42, -h * 0.5)], 0.12)
        for s in (-1, 1):
            beam('wiklina', (s * w * 0.56, 0.1, -h * 0.6), (s * w * 0.56, 0.1, h * 0.6), 0.12)
        for z in (-h * 0.55, h * 0.55):
            beam('wiklina', (-w * 0.65, 0.1, z), (w * 0.65, 0.1, z), 0.12)


def hoop(c, rz, r=1.4, mat='skora', tilt=0.0):
    """Round willow hoop stretcher with a hide laced in it (local XZ plane)."""
    with local(c, rz, rx=tilt):
        n = 8
        prism(mat, [(r * 0.86 * math.cos(2 * math.pi * i / n), r * 0.86 * math.sin(2 * math.pi * i / n)) for i in range(n)],
              0.1)
        for i in range(n):
            a0, a1 = 2 * math.pi * i / n, 2 * math.pi * (i + 1) / n
            beam('wiklina', (r * math.cos(a0), 0, r * math.sin(a0)), (r * math.cos(a1), 0, r * math.sin(a1)), 0.14)


# ================================================================ the lodge
def lodge():
    global G
    G = 'chata'
    W, D, H = 28.0, 15.0, 8.0
    with local((-14.0, -27.0, 0), 0.0):
        ze, zr = log_house(W, D, H, 8.0, 11, openings=(
            ('f', 'd', -1.0), ('f', 'w', -7.5), ('f', 'w', -11.8), ('f', 'w', 5.5), ('f', 'w', 10.5),
            ('b', 'w', -6.0), ('b', 'w', 6.0), ('r', 'w', 4.6, DZ + 4.0)), chimney='r', gable_ends=(False, True),
            pipe=(-9.0, 2.6))
        # porch across the front: deck, posts, lean-to roof with snow and icicles, railing
        y0, y1 = D / 2 + 0.6, D / 2 + 5.0
        px0, px1 = -13.5, 13.5
        boxr('belki', px0, px1, y0, y1, DZ - 0.4, DZ + 0.2)
        for i in range(14):
            x = px0 + i * (px1 - px0) / 14
            boxr(('deski', 'stare')[i % 2], x + 0.05, x + (px1 - px0) / 14 - 0.05, y0, y1 + 0.1, DZ + 0.2, DZ + 0.55)
        zt_in, zt_out = ze - 0.4, ze - 2.4
        posts = (-13.0, -6.5, 4.5, 13.0)
        for x in posts:
            log('log2', (x, y1 - 0.4, DZ + 0.5), (x, y1 - 0.4, zt_out), 0.36, 6)
            beam('belki', (x, y1 - 0.4, zt_out - 1.4), (x + 1.2, y1 - 0.4, zt_out - 0.1), 0.25)
            beam('belki', (x, y1 - 0.4, zt_out - 1.4), (x - 1.2, y1 - 0.4, zt_out - 0.1), 0.25)
        log('log', (px0 - 0.8, y1 - 0.4, zt_out), (px1 + 0.8, y1 - 0.4, zt_out), 0.42, 6)
        yo = y1 + 0.8
        zo = zt_out - (yo - (y1 - 0.4)) * (zt_in - zt_out) / (y1 - 0.4 - D / 2)
        hull('dach', [(x, y, z + dz) for x in (px0 - 1.0, px1 + 1.0) for (y, z) in ((D / 2 + 0.4, zt_in), (yo, zo))
                      for dz in (0, 0.4)])
        hull('snieg', [(x, y, z) for x in (px0 - 0.9, px1 + 0.9) for (y, z) in ((D / 2 + 0.5, zt_in + 0.4),
                                                                                (D / 2 + 0.5, zt_in + 1.1),
                                                                                (yo - 0.4, zo + 0.55), (yo - 0.4, zo + 1.0))])
        log('snieg', (px0 - 0.8, yo - 0.4, zo + 0.8), (px1 + 0.8, yo - 0.4, zo + 0.8), 0.45, 6)
        icicles((px0 - 0.9, yo - 0.1, 0), (px1 + 0.9, yo - 0.1, 0), zo - 0.05, 77, 2.2, 0.9)
        for (a, b) in ((-13.0, -6.5), (4.5, 13.0)):
            beam('belki', (a, y1 - 0.4, DZ + 2.6), (b, y1 - 0.4, DZ + 2.6), 0.3)
            for k in range(1, 5):
                x = a + k * (b - a) / 5
                beam('deski', (x, y1 - 0.4, DZ + 0.55), (x, y1 - 0.4, DZ + 2.6), 0.18, 0.3)
            drift(((a + b) / 2, y1 + 0.9, DZ), (b - a) / 2, 1.2, 0.9, int(a * 3) + 300)
        # steps down from the porch (between posts -6.5 and 4.5)
        for k in range(2):
            boxr('deski', -5.0, 3.0, y1 + k * 0.9, y1 + 0.9 + k * 0.9, DZ - 0.3, DZ + 0.4 - k * 0.3)
        # porch lanterns under the roof
        for x in (-9.8, 8.8):
            beam('metal', (x, y1 - 0.4, zt_out - 0.2), (x, y1 - 0.4, zt_out - 0.8), 0.08)
            lantern((x, y1 - 0.4, zt_out - 1.4), 0.8, 240, 18)
        # pelts on the porch wall between the windows, antlers and a paw sign over the door
        yw = D / 2 + LR + 0.1
        for (x, m, ww, hh) in ((-14.0 + 4.6, 'futro', 1.6, 2.6), (3.0, 'futro2', 1.6, 2.4), (8.0, 'futro4', 1.4, 2.2),
                               (12.6, 'futro3', 1.2, 2.0)):
            pelt_frame((x, yw, DZ + 4.4), 0.0, ww, hh, m)
        za = DZ + 6.75
        for s in (-1, 1):
            beam('kosc', (-1.0, yw + 0.2, za), (-1.0 + s * 1.7, yw + 0.4, za + 0.9), 0.16)
            beam('kosc', (-1.0 + s * 0.9, yw + 0.3, za + 0.45), (-1.0 + s * 1.2, yw + 0.4, za + 1.25), 0.12)
            beam('kosc', (-1.0 + s * 1.3, yw + 0.35, za + 0.7), (-1.0 + s * 2.2, yw + 0.4, za + 1.2), 0.12)
        box('belki', (-1.0, yw + 0.15, za - 0.05), (1.0, 0.3, 0.7))
        # hanging sign on the porch beam: plank with a paw print
        for s in (-1, 1):
            beam('metal', (-1.0 + s * 1.4, y1 - 0.4, zt_out - 0.4), (-1.0 + s * 1.4, y1 - 0.4, zt_out - 1.0), 0.07)
        boxr('deski', -3.0, 1.0, y1 - 0.55, y1 - 0.25, zt_out - 2.4, zt_out - 1.0)
        with local((-1.0, y1 - 0.1, zt_out - 1.75), 0):
            ell('belki', (0, 0, -0.15), (0.42, 0.06, 0.34))
            for (dx, dz) in ((-0.55, 0.3), (-0.2, 0.5), (0.2, 0.5), (0.55, 0.3)):
                ell('belki', (dx, 0, dz), (0.15, 0.06, 0.18))
        # woodpile against the porch's east end and snowshoes by the door
        with local((W / 2 + 1.0, D / 2 + 2.2, 0), 0):
            woodpile(4.2, 3.2, 5, 101)
        for s in (-1, 1):
            with local((-1.0 + s * 2.6, yw + 0.3, DZ + 2.0), s * 0.12):
                ell('wiklina', (0, 0, 0), (0.55, 0.08, 1.1))
                ell('futro4', (0, 0.05, 0), (0.4, 0.06, 0.8))
        # benches on the porch
        for x in (-11.0, 7.0):
            boxr('deski', x - 1.6, x + 1.6, D / 2 + 1.1, D / 2 + 2.0, DZ + 1.6, DZ + 1.9)
            for dx in (-1.3, 1.3):
                boxr('belki', x + dx - 0.15, x + dx + 0.15, D / 2 + 1.2, D / 2 + 1.9, DZ + 0.55, DZ + 1.6)
        # the west wing (lower, ridge along X too)
        with local((-W / 2 - 5.6, 0.5, 0), 0):
            log_house(11.0, 12.0, 6.0, 5.6, 12, openings=(('f', 'w', 1.5, DZ + 3.4), ('l', 'w', 0.0, DZ + 3.4),
                                                          ('b', 'w', 0.0, DZ + 3.4)), ov=1.3, ovg=1.0,
                      pipe=(-2.0, -2.5), gable_ends=(True, False))
            # rack of skis / poles leaning on the wing front
            for k in range(3):
                beam('deski', (-4.0 + k * 0.7, 12.0 / 2 + 1.8, DZ), (-3.6 + k * 0.7, 12.0 / 2 + 0.7, DZ + 5.0), 0.12, 0.45)
    SPOTS.append(('lodge_door', -15.0, -27.0 + 15.0 / 2 + 3.0, 0.0))


def woodpile(L, Hh, n, seed, depth=2.4):
    """Stack of split firewood logs along local X (pale ends to +Y), a short roof of planks with snow."""
    rr = random.Random(seed)
    rows = int(Hh / 0.62)
    for j in range(rows):
        k = 0
        x = -L / 2 + 0.35 + (j % 2) * 0.3
        while x < L / 2 - 0.3:
            r = rr.uniform(0.26, 0.34)
            log(rr.choice(('log', 'log2', 'log3')), (x, -depth / 2, DZ + 0.35 + j * 0.6), (x, depth / 2, DZ + 0.35 + j * 0.6),
                r, 5)
            disc('czolo', (x, depth / 2 + 0.01, DZ + 0.35 + j * 0.6), r * 0.85, 5, (0, 1, 0))
            x += 0.66
            k += 1
    zt = DZ + rows * 0.6 + 0.25
    hull('deski', [(x, y, zt + dz + (y + depth / 2) * 0.15) for x in (-L / 2 - 0.4, L / 2 + 0.4)
                   for y in (-depth / 2 - 0.3, depth / 2 + 0.5) for dz in (0, 0.25)])
    hull('snieg', [(x, y, zt + 0.25 + dz + (y + depth / 2) * 0.15) for x in (-L / 2 - 0.3, L / 2 + 0.3)
                   for y in (-depth / 2 - 0.2, depth / 2 + 0.4) for dz in (0, 0.5)])
    for s in (-1, 1):
        beam('belki', (s * (L / 2 + 0.1), depth / 2 + 0.3, DZ), (s * (L / 2 + 0.1), depth / 2 + 0.3, zt + 0.5), 0.25)


# ================================================================ cabins, cache
def cabins():
    global G
    G = 'domki'
    with local((26.0, -30.0, 0), 0.45):
        log_house(13.0, 10.0, 6.0, 5.5, 21, openings=(('f', 'd', -2.5), ('f', 'w', 3.2, DZ + 3.6),
                                                       ('l', 'w', 0.0, DZ + 3.6), ('b', 'w', 2.0, DZ + 3.6)),
                  ov=1.4, ovg=1.1, pipe=(3.5, -1.8))
        with local((-6.5 - 1.6, -1.0, 0), math.pi / 2):
            woodpile(5.0, 2.6, 4, 211, 2.0)
        for k in range(2):
            with local((1.0 + k * 1.1, 5.0 + LR + 0.25, DZ + 1.9), 0.1 - k * 0.2):
                ell('wiklina', (0, 0, 0), (0.5, 0.08, 1.05))
                ell('futro4', (0, 0.05, 0), (0.35, 0.06, 0.75))
    SPOTS.append(('cabin_a_door', 26.0 - 2.5 * math.cos(0.45) - 8.0 * math.sin(0.45),
                  -30.0 - 2.5 * math.sin(0.45) + 8.0 * math.cos(0.45), 0.45))
    with local((44.0, -12.5, 0), 1.35):
        log_house(12.0, 9.5, 5.8, 5.2, 22, openings=(('f', 'd', 2.0), ('f', 'w', -3.0, DZ + 3.5),
                                                       ('r', 'w', 0.0, DZ + 3.5), ('l', 'ws', 0.0, DZ + 8.2)),
                  ov=1.4, ovg=1.1, pipe=(-3.0, -1.6))
        pelt_frame((-3.0 + 0.0, 9.5 / 2 + LR + 0.2, DZ + 6.4), 0.0, 1.2, 1.4, 'futro2')
    # food cache on stilts (west, behind the wing)
    with local((-50.0, -40.0, 0), 0.25):
        for sx in (-1, 1):
            for sy in (-1, 1):
                log('log2', (sx * 2.0, sy * 1.6, DZ - 0.3), (sx * 2.0, sy * 1.6, DZ + 7.0), 0.32, 6, 0.28)
                cyl('metal', (sx * 2.0, sy * 1.6, DZ + 3.6), 0.4, 1.1, 6)
        boxr('belki', -3.0, 3.0, -2.4, 2.4, DZ + 7.0, DZ + 7.5)
        with local((0, 0, 5.5), 0):
            rows = 3
            for k in range(rows):
                z = DZ + 0.3 + 0.5 + k * 0.9
                for s in (-1, 1):
                    log('log', (-2.8, s * 2.0, z), (2.8, s * 2.0, z), 0.48, 6)
                    log('log3', (s * 2.4, -2.5, z + 0.45), (s * 2.4, 2.5, z + 0.45), 0.48, 6)
            gable_roof(4.8, 4.0, DZ + 3.0, 2.4, 1.0, 0.8, 231)
            boxr('drzwi', 2.45, 2.75, -0.8, 0.8, DZ + 0.8, DZ + 2.7)
        beam('deski', (5.6, 0.6, DZ), (2.6, 0.6, DZ + 7.6), 0.2, 0.25)
        beam('deski', (5.6, -0.6, DZ), (2.6, -0.6, DZ + 7.6), 0.2, 0.25)
        for k in range(8):
            t = (k + 0.5) / 8
            beam('belki', (5.6 - 3.0 * t, -0.6, DZ + 7.6 * t), (5.6 - 3.0 * t, 0.6, DZ + 7.6 * t), 0.14)
        drift((0, 0, DZ), 3.6, 3.0, 0.9, 233)


# ================================================================ camp: fire, rack, kennels, sled, outpost
def campfire(cx, cy):
    rr = random.Random(41)
    for k in range(9):
        a = 2 * math.pi * k / 9
        rock('kamien' if k % 3 else 'k_dark', (cx + 1.9 * math.cos(a), cy + 1.9 * math.sin(a), DZ + 0.2), (0.6, 0.5, 0.45),
             400 + k)
    cyl('zar', (cx, cy, DZ + 0.05), 1.5, 0.2, 8)
    for k in range(5):
        a = k * 1.26 + 0.3
        beam('belki', (cx + 1.4 * math.cos(a), cy + 1.4 * math.sin(a), DZ + 0.25), (cx - 0.2 * math.cos(a),
             cy - 0.2 * math.sin(a), DZ + 1.1), 0.38)
    cyl('ogien', (cx, cy, DZ + 0.3), 0.9, 1.0, 6, 0.4)
    cyl('plomien', (cx + 0.3, cy, DZ + 0.6), 0.6, 2.4, 5, 0.0)
    cyl('ogien', (cx - 0.2, cy + 0.2, DZ + 0.6), 0.5, 3.0, 5, 0.0)
    cyl('plomien', (cx - 0.3, cy - 0.35, DZ + 0.5), 0.4, 1.8, 5, 0.0)
    LIGHTS.append((tuple(P((cx, cy, DZ + 2.6))), 2600, 30, (1.0, 0.56, 0.26)))
    for a in (0.3, 2.4, 4.5):
        beam('belki', (cx + 2.7 * math.cos(a), cy + 2.7 * math.sin(a), DZ), (cx, cy, DZ + 5.4), 0.22)
    beam('metal', (cx, cy, DZ + 5.2), (cx, cy, DZ + 3.3), 0.08)
    cyl('metal', (cx, cy, DZ + 2.4), 0.65, 1.0, 8, 0.85)
    # log benches on stumps around the fire, with a hide thrown over one
    for k, a in enumerate((0.9, 2.6, 4.2, 5.6)):
        bx, by = cx + 5.0 * math.cos(a), cy + 5.0 * math.sin(a)
        ta = a + math.pi / 2
        dx, dy = 1.9 * math.cos(ta), 1.9 * math.sin(ta)
        for s in (-1, 1):
            cyl('log2', (bx + s * dx * 0.7, by + s * dy * 0.7, DZ), 0.5, 1.0, 6)
        hull('log', [(bx + s * dx + ox, by + s * dy + oy, DZ + z) for s in (-1, 1)
                     for (ox, oy, z) in ((0.45 * math.cos(a), 0.45 * math.sin(a), 1.0), (-0.45 * math.cos(a), -0.45 * math.sin(a), 1.0),
                                         (0.4 * math.cos(a), 0.4 * math.sin(a), 1.6), (-0.4 * math.cos(a), -0.4 * math.sin(a), 1.6))])
        if k == 1:
            hull('futro3', [(bx + s * dx * 0.5 + ox, by + s * dy * 0.5 + oy, DZ + z) for s in (-1, 1)
                            for (ox, oy, z) in ((0.75 * math.cos(a), 0.75 * math.sin(a), 0.9), (-0.75 * math.cos(a), -0.75 * math.sin(a), 0.9),
                                                (0, 0, 1.75))])
        SPOTS.append(('bench%d' % k, bx, by, a + math.pi))
    # trodden snow ring
    cyl('snieg2', (cx, cy, DZ - 0.1), 7.5, 0.16, 12)


def drying_rack(c, rz):
    with local(c, rz):
        L = 9.0
        for x in (-L / 2, L / 2):
            for s in (-1, 1):
                beam('log2', (x, s * 1.6, DZ - 0.2), (x, 0, DZ + 5.4), 0.32)
        log('log', (-L / 2 - 0.6, 0, DZ + 5.0), (L / 2 + 0.6, 0, DZ + 5.0), 0.3, 6)
        beam('belki', (-L / 2, 0.9, DZ + 2.4), (L / 2, 0.9, DZ + 2.4), 0.22)
        hull('snieg', [(x, y, DZ + 5.3) for x in (-L / 2 - 0.5, L / 2 + 0.5) for y in (-0.25, 0.25)] +
             [(0, 0, DZ + 5.6), (-L / 2, 0, DZ + 5.5), (L / 2, 0, DZ + 5.5)])
        # pelts draped over the top pole
        for k, (x, m) in enumerate(((-3.2, 'futro'), (-1.0, 'futro3'), (1.3, 'futro2'), (3.4, 'futro4'))):
            w = 0.95 if m != 'futro3' else 0.75
            ln = 2.6 if k % 2 == 0 else 2.0
            for s in (-1, 1):
                hull(m, [(x + dx, s * yy, DZ + z) for dx in (-w, w) for (yy, z) in ((0.05, 5.35), (0.35, 5.0), (0.55, 5.0 - ln))] +
                     [(x + dx, s * 0.25, DZ + 5.0 - ln) for dx in (-w * 0.7, w * 0.7)])
        # hoops leaning on the rack, one standing pelt frame
        for k, x in enumerate((-3.0, 0.4, 3.2)):
            hoop((x, 1.9, DZ + 1.45), 0.0, 1.35, ('skora', 'futro2', 'skora')[k], tilt=-0.3)
        pelt_frame((-L / 2 - 2.2, -0.4, DZ + 1.7), 0.5, 1.6, 2.6, 'futro')
        beam('wiklina', (-L / 2 - 2.2, 0.4, DZ), (-L / 2 - 2.2, -0.2, DZ + 1.2), 0.15)
        # stretcher boards (stood on end) and a bundle on a stump
        for k in range(3):
            prism('skora' if k != 1 else 'futro4', [(-0.4, 0), (0.4, 0), (0.3, 2.4), (0, 2.8), (-0.3, 2.4)], 0.15,
                  mtx((L / 2 + 1.2 + k * 0.9, -1.0 + k * 0.2, DZ), (-0.15, 0, 0.2)))
        cyl('log2', (L / 2 + 1.5, 1.8, DZ), 0.7, 1.2, 7)
        ell('futro', (L / 2 + 1.5, 1.8, DZ + 1.6), (0.9, 0.7, 0.45))
        beam('lina', (L / 2 + 0.8, 1.8, DZ + 1.6), (L / 2 + 2.2, 1.8, DZ + 1.6), 0.18, 0.95)
    SPOTS.append(('trapper_rack', c[0] + 3.0 * math.sin(rz), c[1] + 3.0 * math.cos(rz) * -1, rz))


def kennels(c, rz):
    """Row of three dog kennels with straw, bowls and a tether line (no animals)."""
    with local(c, rz):
        for k in range(3):
            x = -4.4 + k * 4.4
            with local((x, 0, 0), 0):
                boxr('deski' if k != 1 else 'stare', -1.4, 1.4, -1.6, 1.6, DZ, DZ + 2.0)
                for s in (-1, 1):
                    hull('dach', [(x2, s * yy, DZ + z) for x2 in (-1.75, 1.75) for (yy, z) in ((0, 3.4), (2.0, 1.85))
                                  ] + [(x2, s * 2.0, DZ + 2.15) for x2 in (-1.75, 1.75)] + [(x2, 0, DZ + 3.7) for x2 in (-1.75, 1.75)])
                    hull('snieg', [(x2, s * yy, DZ + z) for x2 in (-1.65, 1.65) for (yy, z) in ((0, 3.7), (1.7, 2.45), (0, 4.1),
                                                                                                (1.7, 2.75))])
                prism('deski', [(-1.4, 2.0), (0, 3.35), (1.4, 2.0)], 2.9, mtx((0, 0, DZ)) @ Euler((0, 0, math.pi / 2)).to_matrix().to_4x4())
                prism('szczelina', [(-0.6, 0), (0.6, 0), (0.6, 1.0), (0.3, 1.4), (-0.3, 1.4), (-0.6, 1.0)], 0.1,
                      mtx((1.43, 0, DZ + 0.1)) @ Euler((0, 0, math.pi / 2)).to_matrix().to_4x4())
                hull('siano', [(1.45, -0.7, DZ), (1.45, 0.7, DZ), (2.4, -0.9, DZ), (2.4, 0.9, DZ), (1.7, 0, DZ + 0.3)])
                cyl('metal', (2.3, 1.2, DZ), 0.4, 0.3, 8, 0.48)
                boxr('belki', 1.4, 1.5, -0.6, 0.6, DZ + 2.4, DZ + 2.9)
                drift((-1.6, 0.8, DZ), 1.0, 1.6, 0.7, 500 + k)
        for y in (-6.6, 6.6):
            log('log2', (3.8, y, DZ - 0.3), (3.8, y, DZ + 2.4), 0.25, 5)
        rope((3.8, -6.6, DZ + 2.2), (3.8, 6.6, DZ + 2.2), 0.5, 0.1)


def sled(c, rz):
    with local(c, rz):
        L = 7.0
        for s in (-1, 1):
            y = s * 1.0
            beam('belki', (-L / 2, y, DZ + 0.15), (L / 2 - 1.2, y, DZ + 0.15), 0.22, 0.14)
            beam('belki', (L / 2 - 1.2, y, DZ + 0.15), (L / 2 - 0.2, y, DZ + 0.7), 0.22, 0.14)
            beam('belki', (L / 2 - 0.2, y, DZ + 0.7), (L / 2 - 0.4, y, DZ + 1.4), 0.2, 0.14)
            for x in (-2.8, -1.0, 0.9, 2.4):
                beam('deski', (x, y, DZ + 0.2), (x, y, DZ + 1.0), 0.16)
            beam('deski', (-L / 2 + 0.2, y, DZ + 0.2), (-L / 2 + 0.6, y, DZ + 3.0), 0.18)
        beam('deski', (-L / 2 + 0.6, -1.1, DZ + 3.0), (-L / 2 + 0.6, 1.1, DZ + 3.0), 0.18)
        beam('deski', (L / 2 - 0.4, -1.1, DZ + 1.4), (L / 2 - 0.4, 1.1, DZ + 1.4), 0.18)
        for k in range(7):
            x = -2.9 + k * 0.85
            boxr('deski', x, x + 0.7, -1.15, 1.15, DZ + 1.0, DZ + 1.18)
        ell('futro', (-1.2, 0, DZ + 1.9), (1.8, 1.0, 0.8))
        ell('futro3', (0.9, -0.1, DZ + 1.7), (1.0, 0.8, 0.6))
        boxr('stare', 1.6, 2.8, -0.8, 0.8, DZ + 1.18, DZ + 2.1)
        for x in (-1.9, -0.4, 1.0):
            beam('lina', (x, -1.05, DZ + 1.2), (x, 1.05, DZ + 1.2), 0.08)
            rope((x, -1.05, DZ + 1.2), (x, 1.05, DZ + 1.2), -0.95, 0.08)
        # harness lines lying in the snow ahead of the sled
        rope((L / 2 - 0.4, 0, DZ + 1.3), (L / 2 + 5.0, 0, DZ + 0.1), 0.3, 0.09)
        for k in range(3):
            beam('lina', (L / 2 + 1.2 + k * 1.3, -0.8, DZ + 0.05), (L / 2 + 1.2 + k * 1.3, 0.8, DZ + 0.05), 0.08)


def wagon_stop(c, rz):
    """Outpost wagon stop: tall post with a hanging wheel sign, a hitching rail, a bench and a lantern."""
    with local(c, rz):
        log('log2', (0, 0, DZ - 0.3), (0, 0, DZ + 8.0), 0.42, 6, 0.34)
        beam('belki', (0, 0, DZ + 7.4), (3.4, 0, DZ + 7.4), 0.36)
        beam('belki', (0, 0, DZ + 5.6), (1.6, 0, DZ + 7.3), 0.24)
        for x in (1.4, 3.0):
            beam('metal', (x, 0, DZ + 7.2), (x, 0, DZ + 6.7), 0.07)
        boxr('deski', 0.8, 3.6, -0.15, 0.15, DZ + 4.0, DZ + 6.8)
        boxr('belki', 0.7, 3.7, -0.18, 0.18, DZ + 6.6, DZ + 6.9)
        for s in (-1, 1):
            wheel_emblem((2.2, s * 0.2, DZ + 5.4), 1.0, 0.12)
        hull('snieg', [(x, y, DZ + 7.6) for x in (-0.2, 3.4) for y in (-0.22, 0.22)] + [(1.6, 0, DZ + 7.95)])
        hull('snieg', [(x, y, DZ + 6.9) for x in (0.7, 3.7) for y in (-0.2, 0.2)] + [(2.2, 0, DZ + 7.2)])
        lantern((-0.55, 0, DZ + 6.0), 0.8, 220, 18)
        beam('metal', (0, 0, DZ + 6.9), (-0.55, 0, DZ + 6.9), 0.08)
        # hitching rail
        for x in (-6.0, -2.5):
            log('log2', (x, 2.4, DZ - 0.3), (x, 2.4, DZ + 2.6), 0.24, 5)
        log('log', (-6.5, 2.4, DZ + 2.3), (-2.0, 2.4, DZ + 2.3), 0.22, 5)
        hull('snieg', [(-6.4, 2.2, DZ + 2.5), (-2.1, 2.2, DZ + 2.5), (-6.4, 2.6, DZ + 2.5), (-2.1, 2.6, DZ + 2.5), (-4.2, 2.4, DZ + 2.75)])
        # bench with a little roof
        with local((-4.5, -2.6, 0), 0):
            boxr('deski', -2.0, 2.0, -0.5, 0.5, DZ + 1.5, DZ + 1.8)
            for x in (-1.7, 1.7):
                boxr('belki', x - 0.15, x + 0.15, -0.4, 0.4, DZ, DZ + 1.5)
                log('log2', (x, -1.0, DZ), (x, -1.0, DZ + 4.4), 0.2, 5)
            hull('deski', [(x, y, z) for x in (-2.5, 2.5) for (y, z) in ((-1.6, DZ + 4.6), (1.2, DZ + 3.6), (-1.6, DZ + 4.85), (1.2, DZ + 3.85))])
            hull('snieg', [(x, y, z) for x in (-2.4, 2.4) for (y, z) in ((-1.5, DZ + 4.85), (1.1, DZ + 3.85), (-1.4, DZ + 5.3), (1.0, DZ + 4.2))])
            boxr('deski', -2.0, 2.0, -1.1, -0.9, DZ + 1.8, DZ + 3.2)
    SPOTS.append(('wagon', c[0], c[1], rz))


def notice_board(c, rz):
    with local(c, rz):
        for x in (-2.4, 2.4):
            log('log2', (x, 0, DZ - 0.3), (x, 0, DZ + 6.0), 0.3, 6)
        boxr('deski', -2.2, 2.2, -0.15, 0.15, DZ + 2.0, DZ + 5.0)
        boxr('belki', -2.4, 2.4, -0.2, 0.2, DZ + 1.8, DZ + 2.05)
        hull('dach', [(x, y, z) for x in (-3.0, 3.0) for (y, z) in ((-1.3, DZ + 5.6), (0.3, DZ + 6.5), (-1.3, DZ + 5.85), (0.3, DZ + 6.75),
                                                                    (1.3, DZ + 5.6), (1.3, DZ + 5.85))])
        hull('snieg', [(x, y, z) for x in (-2.9, 2.9) for (y, z) in ((-1.2, DZ + 5.85), (1.2, DZ + 5.85), (0.3, DZ + 6.75),
                                                                    (0.3, DZ + 7.2), (-1.1, DZ + 6.1), (1.1, DZ + 6.1))])
        icicles((-2.9, -1.25, 0), (2.9, -1.25, 0), DZ + 5.55, 612, 1.0, 0.7)
        rr = random.Random(61)
        for (x, z, w, h) in ((-1.4, 4.1, 1.0, 1.3), (-0.1, 4.3, 1.1, 0.9), (1.2, 4.0, 0.9, 1.2), (-0.8, 2.8, 1.2, 0.8),
                             (0.9, 2.7, 1.0, 0.9)):
            box('papier', (x, -0.2, DZ + z), (w, 0.06, h), (0, rr.uniform(-0.08, 0.08), 0))
            box('metal', (x, -0.25, DZ + z + h / 2 - 0.15), (0.12, 0.05, 0.12))
        lantern((2.9, -0.6, DZ + 4.8), 0.6, 140, 12)
        beam('metal', (2.4, 0, DZ + 5.4), (2.9, -0.6, DZ + 5.4), 0.06)
    SPOTS.append(('notice_board', c[0], c[1], rz))


def lookout(c, rz):
    """Timber lookout platform on the shore: four splayed poles, braces, deck at +12, rail, pyramid roof, ladder."""
    with local(c, rz):
        zt = DZ + 12.0
        for sx in (-1, 1):
            for sy in (-1, 1):
                log('log2', (sx * 2.6, sy * 2.6, DZ - 0.4), (sx * 1.9, sy * 1.9, zt + 4.0), 0.36, 6, 0.28)
        for (z0, z1) in ((DZ + 0.6, DZ + 6.0), (DZ + 6.0, zt - 0.4)):
            f0 = (z0 - DZ) / 16.0
            f1 = (z1 - DZ) / 16.0
            r0, r1 = 2.6 - 0.7 * f0, 2.6 - 0.7 * f1
            for s in (-1, 1):
                beam('belki', (-r0, s * r0, z0), (r1, s * r1, z1), 0.22)
                beam('belki', (s * r0, -r0, z0), (s * r1, r1, z1), 0.22)
        boxr('belki', -3.0, 3.0, -3.0, 3.0, zt - 0.5, zt)
        for k in range(8):
            x = -3.2 + k * 0.8
            boxr(('deski', 'stare')[k % 2], x + 0.03, x + 0.77, -3.2, 3.2, zt, zt + 0.3)
        for s in (-1, 1):
            beam('belki', (-3.1, s * 3.1, zt + 1.6), (3.1, s * 3.1, zt + 1.6), 0.24)
            beam('belki', (s * 3.1, -3.1, zt + 1.6), (s * 3.1, 3.1, zt + 1.6), 0.24)
        for s in (-1, 1):
            hull('snieg', [(x, y, zt + 0.3) for x in (-3.1, 3.1) for y in (s * 2.6, s * 3.2)] + [(0, s * 3.0, zt + 0.6)])
        # pyramid roof
        zr = zt + 4.0
        hull('dach', [(sx * 3.4, sy * 3.4, zr - 0.3) for sx in (-1, 1) for sy in (-1, 1)] +
             [(sx * 3.4, sy * 3.4, zr) for sx in (-1, 1) for sy in (-1, 1)] + [(0, 0, zr + 2.6)])
        hull('snieg', [(sx * 3.1, sy * 3.1, zr + 0.05) for sx in (-1, 1) for sy in (-1, 1)] + [(0, 0, zr + 3.0)] +
             [(sx * 2.0, sy * 2.0, zr + 1.2) for sx in (-1, 1) for sy in (-1, 1)])
        for sx in (-1, 1):
            icicles((-3.3, sx * 3.35, 0), (3.3, sx * 3.35, 0), zr - 0.3, 700 + sx, 1.6, 0.8)
        beam('belki', (0, 0, zr + 2.6), (0, 0, zr + 5.2), 0.14)
        prism('sztandar', [(0, 0), (2.2, -0.3), (1.6, -0.7), (2.0, -1.1), (0, -1.2)], 0.06, mtx((0.05, 0, zr + 5.1)))
        # ladder up the front face (-Y local)
        for s in (-1, 1):
            beam('deski', (s * 0.7, -4.6, DZ), (s * 0.7, -3.1, zt + 1.0), 0.2, 0.25)
        for k in range(14):
            t = (k + 0.5) / 14
            y = -4.6 + 1.5 * t
            beam('belki', (-0.7, y, DZ + t * (zt + 1.0 - DZ)), (0.7, y, DZ + t * (zt + 1.0 - DZ)), 0.12)
        # signal lantern and a horn rest
        beam('metal', (2.9, 2.9, zt + 3.5), (2.9, 2.9, zt + 3.0), 0.07)
        lantern((2.9, 2.9, zt + 2.4), 0.8, 260, 22)
        drift((0, 0, DZ), 3.6, 3.6, 0.7, 711)
    SPOTS.append(('lookout_top', c[0], c[1], rz))


def stockfish_rack(c, rz):
    with local(c, rz):
        for x in (-2.8, 2.8):
            for s in (-1, 1):
                beam('log2', (x, s * 1.0, DZ - 0.2), (x, 0, DZ + 4.0), 0.24)
        log('log', (-3.3, 0, DZ + 3.7), (3.3, 0, DZ + 3.7), 0.22, 5)
        hull('snieg', [(x, y, DZ + 3.9) for x in (-3.2, 3.2) for y in (-0.18, 0.18)] + [(0, 0, DZ + 4.15)])
        for k in range(9):
            x = -2.4 + k * 0.6
            for s in (-1, 1):
                ell('ryba', (x, s * 0.22, DZ + 2.7 + (k % 2) * 0.2), (0.12, 0.08, 0.7), 5, 3)
            beam('lina', (x, -0.22, DZ + 3.45), (x, 0.22, DZ + 3.45), 0.06)


def shore_steps(x, y):
    """Log steps from the land (z DZ) down onto the ice (z 0), with posts and a rope rail."""
    for k in range(4):
        z = DZ - k * 0.55
        log(('log', 'log2')[k % 2], (x - 2.6, y + k * 1.2, z - 0.25), (x + 2.6, y + k * 1.2, z - 0.25), 0.45, 6)
        boxr('snieg2', x - 2.4, x + 2.4, y + k * 1.2 - 0.6, y + k * 1.2 + 0.5, z - 0.7, z - 0.05)
    for s in (-1, 1):
        for k in (0, 3):
            log('log2', (x + s * 3.0, y + k * 1.2, DZ - k * 0.55 - 0.6), (x + s * 3.0, y + k * 1.2, DZ - k * 0.55 + 2.6),
                0.24, 5)
        rope((x + s * 3.0, y, DZ + 2.4), (x + s * 3.0, y + 3.6, DZ - 1.65 + 2.4), 0.3, 0.1)


def pine(x, y, s, seed, z=DZ):
    rr = random.Random(seed)
    cyl('kora', (x, y, z - 0.5), 0.5 * s, 2.4 * s, 5, 0.4 * s)
    for i, (rad, zz) in enumerate(((3.6, 1.6), (2.9, 4.3), (2.1, 6.9), (1.2, 9.1))):
        m = 'sosna' if (i + seed) % 2 else 'sosna2'
        cyl(m, (x, y, z + zz * s), rad * s, 3.8 * s, 6, 0.0, (0, 0, rr.uniform(0, 1)))
        cyl('snieg', (x, y, z + (zz + 1.4) * s), rad * s * 0.66, 2.3 * s, 6, 0.0, (0, 0, rr.uniform(0, 1)))


def camp():
    global G
    G = 'oboz'
    campfire(-3.0, -8.0)
    drying_rack((-42.0, -10.5), 0.35)
    kennels((16.0, -14.0), -0.25)
    sled((8.0, -2.5 - 3.2), 0.95)
    with local((10.0, -21.5, 0), 0.2):
        woodpile(5.5, 2.4, 4, 102)
    # chopping block with a hatchet, split wood
    cyl('log2', (5.5, -16.5, DZ), 0.9, 1.4, 7)
    cyl('czolo', (5.5, -16.5, DZ + 1.4), 0.85, 0.05, 7)
    beam('belki', (5.3, -16.5, DZ + 1.4), (4.9, -16.4, DZ + 2.9), 0.12, 0.16)
    hull('metal', [(5.5, -16.6, DZ + 1.35), (5.5, -16.4, DZ + 1.35), (4.9, -16.6, DZ + 1.6), (4.9, -16.4, DZ + 1.6),
                   (5.6, -16.6, DZ + 1.9), (5.6, -16.4, DZ + 1.9)])
    for k in range(4):
        a = k * 1.4
        beam('log3', (6.4 + 1.2 * math.cos(a), -16.0 + 1.2 * math.sin(a), DZ + 0.2),
             (6.4 + 1.2 * math.cos(a) + 0.9, -16.0 + 1.2 * math.sin(a) + 0.4, DZ + 0.2), 0.35)
    # barrels and crates near the lodge porch
    for (x, y, m) in ((-30.0, -16.0, 'log2'), (-31.4, -14.8, 'log')):
        cyl(m, (x, y, DZ), 0.85, 2.2, 8, 0.8)
        for z in (0.4, 1.8):
            cyl('metal', (x, y, DZ + z), 0.88, 0.14, 8)
        cyl('snieg', (x, y, DZ + 2.2), 0.75, 0.2, 8, 0.6)
    boxr('deski', -29.6, -27.6, -14.0, -12.2, DZ, DZ + 1.6)
    hull('snieg', [(-29.5, -13.9, DZ + 1.6), (-27.7, -12.3, DZ + 1.6), (-29.5, -12.3, DZ + 1.6), (-27.7, -13.9, DZ + 1.6),
                   (-28.6, -13.1, DZ + 1.95)])
    # outpost kit
    wagon_stop((40.0, -42.0), -0.75)
    notice_board((12.0, -30.0), -2.1)
    for (x, y, arm) in ((26.0, -16.0, (0, 1)), (1.0, -21.0, (1, 0)), (-20.0, -9.0, (0, 1)), (18.0, -40.0, (-1, 0)),
                        (31.0, -6.0, (0, 1))):
        lamp_post(x, y, 7.0, arm)
    stockfish_rack((22.0, -2.5 - 3.0), 0.1)
    lookout((-53.0, -9.0), 0.0)
    shore_steps(-6.0, -4.8)
    # fishing gear by the steps: rods leaning on a sawhorse, bucket, ice auger
    for k in range(3):
        beam('belki', (-10.5 + k * 0.4, -6.4, DZ), (-10.0 + k * 0.4, -4.6, DZ + 4.2), 0.1)
    boxr('belki', -11.4, -9.0, -6.2, -5.9, DZ + 1.6, DZ + 1.85)
    for x in (-11.2, -9.2):
        for s in (-1, 1):
            beam('belki', (x, -6.05 + s * 0.6, DZ), (x, -6.05, DZ + 1.7), 0.14)
    beam('metal', (-12.6, -6.6, DZ), (-12.2, -5.8, DZ + 3.4), 0.12)
    beam('belki', (-12.7, -5.9, DZ + 3.4), (-11.7, -5.7, DZ + 3.4), 0.14)
    # snowy pines (part of the place) behind and beside the camp
    rr = random.Random(9)
    for k, (x, y, s) in enumerate(((-58, -52, 1.6), (-46, -55, 1.9), (-33, -52, 1.5), (-20, -54, 1.8), (-6, -52, 1.4),
                                   (8, -54, 1.7), (22, -58, 1.3), (54, -24, 1.5), (58, -52, 1.6),
                                   (-61, -24, 1.7), (-60, -36, 1.3), (-25, -44, 1.1), (2, -44, 1.0), (50, 4, 1.2),
                                   (54, -40, 1.2), (58, -10, 1.0))):
        pine(x + rr.uniform(-1, 1), y + rr.uniform(-1, 1), s, k)
    # rocks on the shore line
    for k, (x, y, s) in enumerate(((-30, -3.5, 2.2), (-24, -2.6, 1.4), (14, -3.0, 1.8), (36, -2.0, 2.4), (-46, -2.0, 1.6),
                                   (48, -2.6, 1.8))):
        rock('kamien' if k % 2 else 'k_dark', (x, y, 0.6), (s, s * 0.8, s * 0.7), 800 + k)
        rock('snieg', (x, y, 0.6 + s * 0.45), (s * 0.75, s * 0.6, s * 0.35), 820 + k, 10, flat=0.2)


# ================================================================ on the ice
def ice_hole(c, rz, seed, tent=None, flag=True):
    """Ice-fishing hole: dark water disc, broken rim, snow ring, stool, rod, tip-up flag, bucket, lantern, windbreak."""
    rr = random.Random(seed)
    with local(c, rz):
        cyl('woda', (0, 0, -0.02), 1.3, 0.08, 10)
        for k in range(9):
            a = 2 * math.pi * k / 9 + rr.uniform(-0.1, 0.1)
            r = 1.55
            hull('lod' if k % 3 else 'lod2', [(r * math.cos(a + da) + dx, r * math.sin(a + da) + dy, z) for da in (-0.28, 0.28)
                                              for (dx, dy, z) in ((0, 0, -0.02), (0.35 * math.cos(a), 0.35 * math.sin(a), -0.02))]
                 + [(1.75 * math.cos(a), 1.75 * math.sin(a), rr.uniform(0.15, 0.35))])
        for k in range(5):
            a = rr.uniform(0, 2 * math.pi)
            drift((2.8 * math.cos(a), 2.8 * math.sin(a), 0), rr.uniform(0.8, 1.4), rr.uniform(0.5, 0.9), rr.uniform(0.25, 0.4),
                  seed * 7 + k, a)
        # three-legged stool facing the hole
        sy = -2.6
        cyl('deski', (0, sy, 1.55), 0.62, 0.22, 7)
        for k in range(3):
            a = 2 * math.pi * k / 3 + 0.5
            beam('belki', (0.45 * math.cos(a), sy + 0.45 * math.sin(a), 0), (0.2 * math.cos(a), sy + 0.2 * math.sin(a), 1.55), 0.14)
        # short ice rod on a forked stick, line into the water
        beam('belki', (0.9, -1.6, 0), (0.9, -1.6, 0.9), 0.1)
        beam('deski', (0.9, -2.1, 0.75), (0.5, 0.0, 1.3), 0.1)
        beam('lina', (0.5, 0.0, 1.3), (0.5, 0.0, -0.02), 0.03)
        if flag:
            beam('belki', (-1.4, 1.4, 0), (-1.0, 1.0, 2.6), 0.08)
            prism('czerwien', [(0, 0), (0.7, -0.2), (0, -0.5)], 0.04, mtx((-1.0, 1.0, 2.55), (0, 0, 0.6)))
        # bucket with a catch
        cyl('stare', (-1.4, -2.4, 0), 0.5, 0.75, 8, 0.6)
        cyl('metal', (-1.4, -2.4, 0.55), 0.6, 0.1, 8)
        ell('ryba', (-1.4, -2.4, 0.8), (0.42, 0.13, 0.11), 5, 3, (0.2, 0, 0.6))
        # lantern on a short pole
        beam('belki', (1.6, -3.4, 0), (1.6, -3.4, 2.6), 0.12)
        beam('metal', (1.6, -3.4, 2.5), (1.6, -2.9, 2.5), 0.06)
        lantern((1.6, -2.9, 1.95), 0.55, 120, 12)
        if tent == 'screen':
            # curved windbreak of hides on poles behind the stool
            pts = [(-2.6, -3.6), (-0.9, -4.4), (0.9, -4.4), (2.6, -3.6)]
            for (x, y) in pts:
                beam('belki', (x, y, 0), (x * 1.02, y - 0.3, 3.4), 0.14)
            for i in range(3):
                (xa, ya), (xb, yb) = pts[i], pts[i + 1]
                hull(('skora', 'plotno', 'skora')[i], [(xa, ya + 0.1, 0.05), (xb, yb + 0.1, 0.05), (xa, ya - 0.15, 3.0),
                                                       (xb, yb - 0.15, 3.0), (xa, ya + 0.0, 0.05), (xb, yb + 0.0, 0.05)])
            drift((0, -5.2, 0), 2.8, 1.0, 0.7, seed + 1)
        elif tent == 'cone':
            # hide cone tent behind the hole, open toward it, poles crossing at the top
            tx, ty, R, Ht = 0.0, -5.6, 3.0, 5.4
            n = 8
            for i in range(n):
                a0, a1 = 2 * math.pi * i / n, 2 * math.pi * (i + 1) / n
                if i in (1, 2):     # the doorway faces +Y (the hole)
                    continue
                hull(('skora', 'plotno')[i % 2], [(tx + R * math.cos(a0), ty + R * math.sin(a0), 0.0),
                                                 (tx + R * math.cos(a1), ty + R * math.sin(a1), 0.0),
                                                 (tx + R * 0.93 * math.cos(a0), ty + R * 0.93 * math.sin(a0), 0.05),
                                                 (tx, ty, Ht)])
            for i in range(n):
                a = 2 * math.pi * i / n
                beam('belki', (tx + R * 1.02 * math.cos(a), ty + R * 1.02 * math.sin(a), 0),
                     (tx - 0.45 * math.cos(a), ty - 0.45 * math.sin(a), Ht + 1.2), 0.12)
            cyl('szczelina', (tx, ty, 0.01), R * 0.85, 0.04, 8)
            cyl('zar', (tx, ty - 0.6, 0.05), 0.5, 0.2, 6)
            LIGHTS.append((tuple(P((tx, ty + 0.5, 1.4))), 260, 12, (1.0, 0.55, 0.25)))
            for k in range(2):
                hull('futro' if k else 'futro3', [(dx, dy, z) for dx in (-1.0, 1.0) for dy in (-0.6, 0.6)
                                                  for z in (0.05, 0.25)], mtx((tx - 0.8 + k * 1.4, ty - 1.0, 0), (0, 0, 0.3 + k * 0.9)))
    SPOTS.append(('ice_hole', c[0] + 2.6 * math.sin(rz),
                  c[1] + (-2.6) * math.cos(rz), rz))


def frozen_boat(c, rz):
    with local((c[0], c[1], -0.45), rz, rx=0.07, ry=-0.12):
        L, B = 9.0, 3.2
        sec = []
        for (y, w, zb) in ((-L / 2, 0.55, 0.2), (-L / 2 + 1.0, B * 0.42, -0.6), (-1.0, B / 2, -0.9), (1.5, B / 2, -0.9),
                           (L / 2 - 1.5, B * 0.36, -0.5), (L / 2, 0.08, 0.5)):
            for s in (-1, 1):
                sec += [(s * w, y, 0.95 + (0.35 if abs(y) > L / 2 - 1.2 else 0)), (s * w * 0.75, y, zb)]
        hull('belki', sec)
        hull('snieg', [(s * B / 2 * 0.86, y, 1.05) for s in (-1, 1) for y in (-1.6, 1.8)] +
             [(s * B * 0.36, y, 1.1) for s in (-1, 1) for y in (-3.0, 2.8)] + [(0, 0, 1.75), (0.4, 1.0, 1.65), (-0.3, -1.4, 1.6)])
        for s in (-1, 1):
            beam('deski', (s * (B / 2 + 0.02), -L / 2 + 0.6, 1.25), (s * (B / 2 + 0.02), L / 2 - 0.6, 1.2), 0.2, 0.3)
        beam('deski', (-B / 2, 0.2, 1.15), (B / 2, 0.2, 1.15), 0.24, 0.6)
        beam('deski', (3.2, 0.5, 0.9), (6.5, 2.2, 0.05), 0.12, 0.2)
        hull('deski', [(6.2, 2.0, 0.02), (7.2, 2.6, 0.02), (6.3, 2.2, 0.15), (7.1, 2.5, 0.15)])
    # ice heaved up around the hull, frost crust
    rr = random.Random(91)
    for k in range(12):
        a = 2 * math.pi * k / 12 + rr.uniform(-0.15, 0.15)
        d = rr.uniform(1.9, 2.6)
        px = c[0] + math.cos(rz) * (d * 0.95 * math.cos(a)) - math.sin(rz) * (d * 2.2 * math.sin(a))
        py = c[1] + math.sin(rz) * (d * 0.95 * math.cos(a)) + math.cos(rz) * (d * 2.2 * math.sin(a))
        hull('lod' if k % 3 else 'lod2', [(px + rr.uniform(-0.7, 0.7), py + rr.uniform(-0.7, 0.7), 0) for _ in range(4)] +
             [(px, py, rr.uniform(0.4, 0.9))])
    drift((c[0] + 3.5, c[1] - 1.0, 0), 3.0, 1.6, 0.6, 92, rz)


def crack(p0, ang, length, seed, w=0.24, branch=True):
    rr = random.Random(seed)
    x, y = p0
    a = ang
    done = 0.0
    while done < length:
        seg = rr.uniform(1.6, 3.0)
        a += rr.uniform(-0.55, 0.55)
        nx, ny = x + seg * math.cos(a), y + seg * math.sin(a)
        ww = w * (1 - 0.6 * done / length)
        beam('rysa', (x, y, 0.015), (nx, ny, 0.015), 0.03, ww)
        if branch and rr.random() < 0.22:
            crack((nx, ny), a + rr.choice((-1, 1)) * rr.uniform(0.6, 1.1), length * 0.3, seed * 3 + int(done), ww * 0.8, False)
        x, y = nx, ny
        done += seg


def shards(c, n, seed):
    """Cluster of ice slabs pushed up where two floes meet, half buried in snow."""
    rr = random.Random(seed)
    for k in range(n):
        a = rr.uniform(0, 2 * math.pi)
        d = rr.uniform(0, 2.2)
        w, h = rr.uniform(1.0, 2.2), rr.uniform(0.9, 2.2)
        box('lod' if rr.random() < 0.75 else 'lod2', (c[0] + d * math.cos(a), c[1] + d * math.sin(a), h * 0.25), (w, 0.3, h),
            (rr.uniform(-0.7, 0.7), rr.uniform(-0.25, 0.25), rr.uniform(0, 3.1)))
    drift((c[0], c[1], 0), 3.2, 2.2, 0.55, seed + 1, rr.uniform(0, 3))


def ice():
    global G
    G = 'lod'
    ice_hole((-22.0, 16.0), 0.3, 1, 'screen')
    ice_hole((2.0, 25.0), 0.0, 2, 'cone')
    ice_hole((22.0, 14.0), -0.35, 3, None)
    ice_hole((38.0, 30.0), -0.6, 4, 'screen')
    frozen_boat((-40.0, 30.0), 0.55)
    for (p, a, L, s) in (((-36.0, 26.0), 2.6, 12, 1), ((-36.0, 33.0), 1.0, 14, 2), ((-44.0, 29.0), -1.9, 9, 3),
                         ((2.0, 25.0), 0.4, 16, 4), ((2.0, 25.0), 2.7, 13, 5), ((22.0, 14.0), -0.3, 15, 6),
                         ((22.0, 14.0), 1.9, 10, 7), ((-22.0, 16.0), 1.4, 12, 8), ((-10.0, 6.0), 0.2, 20, 9),
                         ((38.0, 30.0), 1.2, 12, 10), ((48.0, 18.0), 2.4, 14, 11)):
        crack(p, a, L, 300 + s)
    for k, c in enumerate(((-18.0, 40.0), (-4.0, 43.0), (16.0, 41.0), (52.0, 40.0))):
        shards(c, 5, 550 + k)
    rr = random.Random(77)
    for k in range(6):
        x, y = rr.uniform(-50, 50), rr.uniform(6, 40)
        drift((x, y, 0), rr.uniform(4.0, 6.0), rr.uniform(0.9, 1.4), rr.uniform(0.3, 0.5), 900 + k, 0.35 + rr.uniform(-0.2, 0.2), 'snieg2')
    # a trail of marker sticks from the steps out to the holes
    for k, (x, y) in enumerate(((-6, 3.5), (-5, 9), (-2, 14.5), (0, 19.5))):
        beam('belki', (x, y, 0), (x + 0.2, y, 2.4), 0.1)
        prism('czerwien', [(0, 0), (0.5, -0.12), (0, -0.3)], 0.04, mtx((x + 0.2, y, 2.35)))


def build_all():
    lodge()
    cabins()
    camp()
    ice()


# ================================================================ materials, objects, export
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
    if name == 'metal':
        p.inputs['Metallic'].default_value = 0.6
    if name == 'zloto':
        p.inputs['Metallic'].default_value = 0.8
    if name in EMIT:
        p.inputs['Emission Color'].default_value = (*c, 1)
        p.inputs['Emission Strength'].default_value = EMIT[name]
    return m


def build_objects(prefix, pal, coll):
    groups = {}
    for key, b in BM.items():
        g, m = key.split(':', 1)
        part = g + ('_swiatlo' if m in EMISSIVE else '')
        groups.setdefault(part, []).append((m, b))
    objs = []
    for part, items in sorted(groups.items()):
        out = bmesh.new()
        mats = []
        for m, b in sorted(items):
            bmesh.ops.remove_doubles(b, verts=b.verts, dist=1e-4)
            idx = len(mats)
            mats.append(m)
            mp = {v: out.verts.new(v.co) for v in b.verts}
            for f in b.faces:
                try:
                    nf = out.faces.new([mp[v] for v in f.verts])
                    nf.material_index = idx
                except ValueError:
                    pass
            b.free()
        me = bpy.data.meshes.new(prefix + part)
        out.to_mesh(me)
        out.free()
        for m in mats:
            me.materials.append(material(m, pal[m]))
        ob = bpy.data.objects.new(prefix + part, me)
        coll.objects.link(ob)
        objs.append(ob)
    BM.clear()
    return objs


def tris(objs):
    return sum(len(p.vertices) - 2 for o in objs for p in o.data.polygons)


def marker(coll):
    me = bpy.data.meshes.new(REF + '__ref')
    b = bmesh.new()
    bmesh.ops.create_cube(b, size=1.0)
    b.to_mesh(me)
    b.free()
    ob = bpy.data.objects.new(REF + '__ref', me)
    ob.location = (-6.0, -8.0, DZ + 0.5)     # on the land at the top of the log steps down to the ice
    coll.objects.link(ob)
    return ob


# ---------------------------------------------------------------- render-only scene
def shore_y(x):
    return -1.0 + 1.2 * math.sin(x / 11.0 + 0.5) + 0.5 * math.sin(x / 4.3)


def land_h(x, y):
    s = shore_y(x)
    d = y - s
    if d < -4.0:
        base = DZ
        if y < -60:
            base += (-60 - y) * 0.35 + 2.0 * math.sin(x / 17.0)
        if abs(x) > 64:
            base += (abs(x) - 64) * 0.12
        return base
    if d < 0.0:
        t = (d + 4.0) / 4.0
        return DZ - t * (DZ + 0.6)
    return -0.6 - min(2.0, d * 0.2)


def figure(fx, fy, fz=0.0, rz=0.0):
    M = mtx((fx, fy, fz), (0, 0, rz))
    for (m, x0, x1, y0, y1, z0, z1) in (('c_man', -0.55, -0.05, -0.3, 0.3, 0, 2.2), ('c_man', 0.05, 0.55, -0.3, 0.3, 0, 2.2),
                                        ('c_man2', -0.65, 0.65, -0.38, 0.38, 2.2, 4.0), ('c_man2', -1.0, -0.68, -0.3, 0.3, 2.0, 3.9),
                                        ('c_man2', 0.68, 1.0, -0.3, 0.3, 2.0, 3.9), ('c_man', -0.4, 0.4, -0.4, 0.4, 4.0, 5.0)):
        hull(m, [(x, y, z) for x in (x0, x1) for y in (y0, y1) for z in (z0, z1)], M)


def context_scene(coll):
    global G
    G = 'ctx'
    rr = random.Random(7)
    # snowy land and shore bank (grid), ice sheet separate
    b = bm('c_snow')
    step = 4.0
    xs = [-260 + i * step for i in range(131)]
    ys = [-220 + j * 2.0 for j in range(121)]   # to y 20
    V = [[b.verts.new((x, y, land_h(x, y))) for y in ys] for x in xs]
    for i in range(len(xs) - 1):
        for j in range(len(ys) - 1):
            b.faces.new((V[i][j], V[i + 1][j], V[i + 1][j + 1], V[i][j + 1]))
    # road from the south-east to the wagon stop and the courtyard, side paths
    def path(pts, w, m='c_path'):
        for (a, b_) in zip(pts, pts[1:]):
            beam(m, (a[0], a[1], DZ + 0.02), (b_[0], b_[1], DZ + 0.02), 0.08, w)
    path([(120, -150), (80, -90), (50, -54), (32, -34), (18, -22), (4, -12)], 7.0)
    path([(4, -12), (-6, -10), (-6, -8)], 4.5)
    path([(4, -12), (-2, -16), (-10, -18)], 4.0)
    path([(18, -22), (24, -24)], 3.5)
    path([(4, -12), (16, -8), (34, -6)], 3.0)
    path([(-6, -10), (-24, -14), (-40, -14)], 3.0)
    for s in (-1, 1):
        path([(120 + s * 1.6, -150), (80 + s * 1.6, -90), (50 + s * 1.6, -54), (32 + s * 1.4, -34)], 0.6, 'c_rut')
    # ice sheet
    boxr('c_ice', -700, 700, -2, 400, -0.3, 0.0)
    # far shore hills, pines, mountains
    for k in range(40):
        x = -320 + k * 16 + rr.uniform(-6, 6)
        y = rr.uniform(150, 175)
        rock('c_snow2', (x, y, 0), (rr.uniform(20, 34), rr.uniform(12, 20), rr.uniform(8, 18)), 1000 + k, 12, flat=0.3)
    def cpine(x, y, s, z):
        cyl('c_trunk', (x, y, z - 0.5), 0.5 * s, 2.0 * s, 5)
        for i, (rad, zz) in enumerate(((3.4, 1.4), (2.7, 4.0), (1.9, 6.5), (1.1, 8.6))):
            cyl('c_pine' if (i + int(x)) % 2 else 'c_pine2', (x, y, z + zz * s), rad * s, 3.6 * s, 6, 0.0)
            cyl('c_snow', (x, y, z + (zz + 1.5) * s), rad * s * 0.62, 2.1 * s, 6, 0.0)
    for k in range(120):
        x = rr.uniform(-280, 280)
        y = rr.uniform(150, 190)
        cpine(x, y, rr.uniform(1.4, 2.4), rr.uniform(4, 10))
    for k in range(170):
        x = rr.uniform(-240, 240)
        y = rr.uniform(-200, -2)
        if -66 < x < 66 and y > -60:
            continue
        if land_h(x, y) < DZ - 0.1 and y > -40:
            continue
        # keep the road clear
        if abs((x - 120) + (y + 150) * (40 / 60)) < 14 and -160 < y < -40:
            continue
        cpine(x, y, rr.uniform(1.2, 2.2), land_h(x, y))
    for k in range(16):
        a = math.radians(30 + k * 8)
        d = rr.uniform(650, 850)
        x, y = d * math.cos(a), d * math.sin(a)
        h = rr.uniform(220, 360)
        r = rr.uniform(120, 180)
        cyl('c_far' if k % 2 else 'c_far2', (x, y, -20), r, h, 5, 0.0, (0, 0, rr.uniform(0, 3)))
        f = 0.4
        cyl('c_snow2', (x, y, -20 + h * (1 - f) - 0.5), r * f * 1.03, h * f + 0.8, 5, 0.0)
    for k in range(10):
        a = math.radians(200 + k * 14)
        d = rr.uniform(600, 800)
        x, y = d * math.cos(a), d * math.sin(a)
        h = rr.uniform(180, 300)
        r = rr.uniform(120, 170)
        cyl('c_far' if k % 2 else 'c_far2', (x, y, -20), r, h, 5, 0.0, (0, 0, rr.uniform(0, 3)))
        cyl('c_snow2', (x, y, -20 + h * 0.6 - 0.5), r * 0.4 * 1.03, h * 0.4 + 0.8, 5, 0.0)
    # chimney smoke (in game: ParticleEmitter)
    for (sx, sy, sz) in SMOKE:
        for k in range(7):
            t = k / 6
            ell('c_smoke', (sx - 3.0 * t * t * 3 + rr.uniform(-0.3, 0.3), sy + 1.0 * t * 3, sz + 1.2 + k * 2.2),
                (1.0 + k * 0.45, 1.0 + k * 0.4, 0.9 + k * 0.35), 7, 4)
    figure(-2.5, 22.5, 0.0, 2.6)


def smoke_material():
    m = bpy.data.materials.new('c_smoke')
    m.use_nodes = True
    nt = m.node_tree
    nt.nodes.clear()
    o = nt.nodes.new('ShaderNodeOutputMaterial')
    tr = nt.nodes.new('ShaderNodeBsdfTransparent')
    df = nt.nodes.new('ShaderNodeBsdfDiffuse')
    df.inputs['Color'].default_value = (*lin('#9AA3B5'), 1)
    mix = nt.nodes.new('ShaderNodeMixShader')
    mix.inputs[0].default_value = 0.3  # 0 = transparent, 1 = diffuse
    nt.links.new(tr.outputs[0], mix.inputs[1])
    nt.links.new(df.outputs[0], mix.inputs[2])
    nt.links.new(mix.outputs[0], o.inputs['Surface'])
    return m


def ice_material():
    m = bpy.data.materials.new('c_ice')
    m.use_nodes = True
    p = m.node_tree.nodes.get('Principled BSDF')
    p.inputs['Base Color'].default_value = (*lin('#9FBFD3'), 1)
    p.inputs['Roughness'].default_value = 0.34
    return m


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
    stops = [(0.0, '#C99478'), (0.05, '#A08EA6'), (0.16, '#56638E'), (0.38, '#283460'), (1.0, '#121931')]
    cr.elements[0].position, cr.elements[0].color = stops[0][0], (*lin(stops[0][1]), 1)
    cr.elements[1].position, cr.elements[1].color = stops[-1][0], (*lin(stops[-1][1]), 1)
    for pos, hx in stops[1:-1]:
        e = cr.elements.new(pos)
        e.color = (*lin(hx), 1)
    bg.inputs['Strength'].default_value = 1.0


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
    sc.view_settings.exposure = float(arg('--exp', '0.0'))
    setup_world()
    fm = bpy.data.materials.get('plomien')
    if fm:
        pn = fm.node_tree.nodes.get('Principled BSDF')
        pn.inputs['Base Color'].default_value = (0.05, 0.015, 0.0, 1)
        pn.inputs['Emission Color'].default_value = (1.0, 0.16, 0.02, 1)
        pn.inputs['Emission Strength'].default_value = 2.2
    sun = bpy.data.objects.new('sun', bpy.data.lights.new('sun', 'SUN'))
    sun.data.energy = 1.6
    sun.data.color = (1.0, 0.62, 0.45)
    sun.data.angle = 0.05
    sun.rotation_euler = Euler((math.radians(76), 0, math.radians(-120)), 'XYZ')
    sc.collection.objects.link(sun)
    fill = bpy.data.objects.new('fill', bpy.data.lights.new('fill', 'SUN'))
    fill.data.energy = 0.9
    fill.data.color = (0.55, 0.66, 1.0)
    fill.rotation_euler = Euler((math.radians(40), 0, math.radians(160)), 'XYZ')
    sc.collection.objects.link(fill)
    for i, (p, wgt, rng, col) in enumerate(LIGHTS):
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
    shots = [
        ((44.0, -66.0, 15.0), (-6.0, -16.0, 7.0), 24),            # (1) approach along the road from the south-east
        ((46.0, 58.0, 40.0), (-8.0, -14.0, 2.0), 24),            # (2) 3/4 game camera from the lake, north-east
        ((12.0, 34.0, 5.4), (-12.0, -22.0, 7.5), 24),              # (3) player eye on the ice by the cone tent
        ((0.0, -4.0, 330.0), (0.0, -4.0, 0.0), 30),               # (4) plan view, orthographic (footprint)
        ((-30.0, 8.0, 14.0), (-14.0, -26.0, 6.0), 24),           # (5) check: lodge front / porch
        ((24.0, 6.0, 10.0), (4.0, -12.0, 2.0), 24),            # (6) check: kennels, sled, woodpile
        ((-20.0, 50.0, 14.0), (-40.0, 26.0, 0.0), 24),           # (7) check: frozen boat, ice holes
        ((-30.0, 12.0, 12.0), (-48.0, -14.0, 7.0), 24),          # (8) check: lookout, drying rack
    ]
    only = [int(c) for c in arg('--shots', '123')]
    for i, (loc, tgt, lens) in enumerate(shots, 1):
        if i not in only:
            continue
        cam.location = loc
        look_at(cam, tgt)
        cam.data.lens = lens
        cam.data.type = 'ORTHO' if i == 4 else 'PERSP'
        cam.data.ortho_scale = 176.0
        cam.data.clip_end = 6000
        sc.render.filepath = os.path.join(HERE, '%s_%d.png' % (VER, i))
        bpy.ops.render.render(write_still=True)
        print('RENDER', sc.render.filepath)


def main():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    build_all()
    sc = bpy.context.scene
    model = bpy.data.collections.new('chata_traperow')
    sc.collection.children.link(model)
    objs = build_objects('traperzy_', PAL, model)
    mk = marker(model)
    bpy.context.view_layer.update()
    n = tris(objs)
    vs = [(o.matrix_world @ v.co) for o in objs for v in o.data.vertices]
    bb0 = [round(min(v[i] for v in vs), 1) for i in range(3)]
    bb1 = [round(max(v[i] for v in vs), 1) for i in range(3)]
    print('TRIS', n, 'OBJECTS', len(objs), 'BBOX', bb0, bb1, 'LIGHTS', len(LIGHTS))
    with open(os.path.join(HERE, 'stats.txt'), 'w') as f:
        f.write('%s tris=%d bbox x=%.1f..%.1f y=%.1f..%.1f z=%.1f..%.1f lights=%d\n' % (
            VER, n, bb0[0], bb1[0], bb0[1], bb1[1], bb0[2], bb1[2], len(LIGHTS)))
        for o in objs:
            f.write('%-28s %6d  mats %d\n' % (o.name, tris([o]), len(o.data.materials)))
        for p, w, r, col in LIGHTS:
            f.write('LIGHT (%.1f, %.1f, %.1f) %d %d\n' % (p[0], p[1], p[2], w, r))
        for s in SPOTS:
            f.write('SPOT %s (%.1f, %.1f) rz %.2f\n' % s)
        for s in SMOKE:
            f.write('SMOKE (%.1f, %.1f, %.1f)\n' % s)
    for o in objs:
        print('   %-30s %6d  mats %d' % (o.name, tris([o]), len(o.data.materials)))
    bpy.ops.object.select_all(action='DESELECT')
    for o in objs + [mk]:
        o.select_set(True)
    bpy.context.view_layer.objects.active = mk
    glb = os.path.join(HERE, VER + '.glb')
    bpy.ops.export_scene.gltf(filepath=glb, use_selection=True, export_yup=True, export_apply=True,
                              export_format='GLB', export_materials='EXPORT')
    print('GLB', glb, os.path.getsize(glb))
    if RENDER:
        mk.hide_render = True
        ctxc = bpy.data.collections.new('scena')
        sc.collection.children.link(ctxc)
        context_scene(ctxc)
        smoke_material()
        ice_material()
        build_objects('ctx_', {**CTX, **PAL, 'c_smoke': '#9AA3B5', 'c_ice': '#9FBFD3'}, ctxc)
        render_all()


main()
