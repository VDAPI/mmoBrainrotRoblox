"""Chata nad Zamarzniętym Jeziorem / Obóz Traperów v03 (swiat.chata-traperow): the trappers' winter home by the frozen
lake, Lodowe Szczyty (lvl 70-100), a safe, warmly lit settlement.

From the ice (+Y) a beaten track between snow-heaped lanterns climbs log steps under an arch of shed antlers to the great
log lodge: a tall gable with a lit window and an elk's antlers over a deep porch, hides and snowshoes, a lean-to full of
firewood, a field-stone chimney, a lower wing; a second lit gable over the back door looks on the road's side (-Y). Round
it the common fire with half-log benches, the fur yard (long rack, hides laced in frames, bales), the sled dogs' long
house, loaded sleds, the fish rack, two cabins, a cache on stilts, the lookout, the wagon stop and the notice board. On the
ice four fishing holes in v01's places: two huts on runners, a hide tent with a fire, a hide screen; the frozen boat,
pressure ridges, cracks. v03: something big comes down from the peaks: giant footprints over the ice to the fish and in
through the torn back fence, a gate post scored by claws, a sledge broken in two, a print drawn on the notice board; the
snowshoes hang in pairs with their webbing open; the western hut stands off the view. `cull` drops the faces nobody can
see. (v01, v02: git history, v01.glb, v02.glb.)

Units: 1 Blender unit = 1 stud. Origin = shore line at x 0, ICE LEVEL (z 0). Land z DZ = 2. Blender Z up, GLB Y up.
One mesh per group (multi-material), emissive parts in <group>_swiatlo; marker `world_trapper_lodge_01__ref`.

    /tmp/bpyenv/bin/python build.py --ver v03 [--no-render] [--samples 24] [--shots 1234] [--threads 1] [--pct 100]

Writes <ver>.glb, <ver>_1.png (from the lake), _2 (the fire), _3 (from the road's side), _4 (from above); montage.py joins
them. The ground (the placement's pads), ice, far pines, mountains, smoke and the red figure are render-only.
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
VER = arg('--ver', 'v03')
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
    'snieg': '#E4EAF1', 'snieg2': '#CBD5E2', 'snieg3': '#B4C1D2', 'slad': '#7E95BC', 'lod': '#A9D6EA', 'lod2': '#6EA7C4', 'rysa': '#2C4E63', 'woda': '#10252F',
    # trappers' things
    'futro': '#6B5A48', 'futro2': '#8A6E50', 'futro3': '#D9D2C4', 'futro4': '#4A3A2E', 'skora': '#B89A70',
    'wiklina': '#8A7048', 'lina': '#A8926A', 'plotno': '#8E7B5C', 'okiennice': '#2F4F5A', 'czerwien': '#8C3A2A',
    'kosc': '#D8CDB4', 'papier': '#E8DEC4', 'ryba': '#9EAAB0', 'ryba2': '#C08F6E', 'siano': '#C9AE6A', 'sosna': '#22402D',
    'sosna2': '#294A35', 'sztandar': '#1A4E58',
    # emissive
    'ogien': '#FFB35C', 'plomien': '#FF7A1F', 'okno': '#F4B862', 'zar': '#FF6A1A',
}
EMIT = {'ogien': 1.6, 'plomien': 0.9, 'okno': 1.5, 'zar': 1.8}
EMISSIVE = set(EMIT)
ROUGH = {'metal': 0.45, 'zloto': 0.4, 'lod': 0.2, 'lod2': 0.25, 'snieg': 0.75, 'woda': 0.05}
CTX = {'c_snow': '#DDE4EE', 'c_snow2': '#C9D3E0', 'c_path': '#AEB8C6', 'c_rut': '#8F98A6', 'c_rock': '#615A53',
       'c_pine': '#22402D', 'c_pine2': '#294A35', 'c_trunk': '#3A2D22', 'c_far': '#3A4660', 'c_far2': '#465373',
       'c_man': '#B0221C', 'c_man2': '#C22A22', 'c_bed': '#2A3E52'}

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
    for i in range(7):
        a = 2 * math.pi * i / 7 + rr.uniform(-0.2, 0.2)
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


def wheel_emblem(c, r, depth=0.2, mat='zloto', n=10, spokes=6):
    """Carved wagon wheel (the outpost network's sign) in the local XZ plane at c."""
    x0, y0, z0 = c
    for i in range(n):
        a = 2 * math.pi * (i + 0.5) / n
        q = r * math.cos(math.pi / n)
        box(mat, (x0 + q * math.cos(a), y0, z0 + q * math.sin(a)), (2 * r * math.sin(math.pi / n) * 1.12, depth, r * 0.2), (0, -a - math.pi / 2, 0))
    for i in range(spokes):
        a = math.pi * i / spokes * 2
        box(mat, (x0 + r * 0.46 * math.cos(a), y0, z0 + r * 0.46 * math.sin(a)), (r * 0.92, depth * 0.9, r * 0.11), (0, -a, 0))
    cyl(mat, (x0, y0 + depth * 0.6, z0), r * 0.22, depth * 1.2, 6, None, (math.pi / 2, 0, 0))


# ================================================================ v02: shared pieces
DL = 1.0      # log diameter
LR = 0.56     # log radius (slight overlap between rows)


def rod(m, a, b_, r=0.06):
    """Three-sided stick: cords, tines, twigs (8 triangles)."""
    log(m, a, b_, r, 3)


def clog(m, a, b_, r, n=6, ends=(True, True), end='czolo'):
    """A log whose cut ends are its own faces (pale wood); an end that is never seen is left open."""
    a, b_ = Vector(a), Vector(b_)
    d = b_ - a
    M = X() @ Matrix.Translation(a) @ d.to_track_quat('Z', 'Y').to_matrix().to_4x4()
    ang = [2 * math.pi * (i + 0.5) / n for i in range(n)]
    pts = [[M @ Vector((r * math.cos(q), r * math.sin(q), z)) for q in ang] for z in (0, d.length)]
    b = bm(m)
    v = [[b.verts.new(p) for p in ring] for ring in pts]
    for i in range(n):
        j = (i + 1) % n
        b.faces.new((v[0][i], v[0][j], v[1][j], v[1][i]))
    c = bm(end)
    for k in (0, 1):
        if ends[k]:
            ring = [c.verts.new(p) for p in pts[k]]
            c.faces.new(ring if k else ring[::-1])


def face_rz(face):
    return {'f': 0.0, 'b': math.pi, 'r': -math.pi / 2, 'l': math.pi / 2}[face]


def antlers(c, rz, s=1.0, plaque=True, rx=0.0):
    """Shed elk antlers on a wooden plaque (local XZ plane, facing +Y; 5.4 s wide)."""
    with local(c, rz, s, rx):
        if plaque:
            prism('deski', [(0, -1.0), (0.6, -0.35), (0.65, 0.55), (0, 0.8), (-0.65, 0.55), (-0.6, -0.35)], 0.3)
            prism('belki', [(0, -0.6), (0.36, -0.2), (0.4, 0.4), (-0.4, 0.4), (-0.36, -0.2)], 0.46)
        if s < 0.9:
            for d in (-1, 1):
                pts = [(0.12 * d, 0.15, 0.1), (1.3 * d, 0.65, 0.6), (2.3 * d, 0.75, 1.75), (2.4 * d, 0.5, 2.9)]
                for k in range(3):
                    log('kosc', pts[k], pts[k + 1], 0.22 - k * 0.05, 3, 0.17 - k * 0.05)
                for k, (dx, dy, dz) in ((1, (-0.15, 0.5, 1.4)), (2, (-0.6, 0.15, 1.35)), (2, (0.65, 0.2, 0.75))):
                    log('kosc', pts[k], Vector(pts[k]) + Vector((dx * d, dy, dz)), 0.14, 3, 0.03)
            return
        for d in (-1, 1):
            pts = [(0.12 * d, 0.15, 0.1), (0.95 * d, 0.5, 0.4), (1.75 * d, 0.75, 0.95), (2.3 * d, 0.8, 1.85), (2.45 * d, 0.55, 2.9)]
            for k in range(4):
                log('kosc', pts[k], pts[k + 1], 0.19 - k * 0.035, 4, 0.155 - k * 0.035)
            for k, (dx, dy, dz) in ((1, (-0.1, 0.7, 1.0)), (2, (-0.25, 0.35, 1.45)), (3, (-0.55, 0.15, 1.35)), (3, (0.65, 0.2, 0.75))):
                p = Vector(pts[k])
                log('kosc', p, p + Vector((dx * d, dy, dz)), 0.12, 3, 0.03)


HIDE = [(0.09, 0.5), (0.2, 0.42), (0.44, 0.47), (0.5, 0.4), (0.38, 0.26), (0.33, 0.05), (0.36, -0.16), (0.52, -0.38),
        (0.44, -0.47), (0.22, -0.36), (0.07, -0.42)]


def hide(c, rz, w, h, mat, rx=0.0, skin=None, frame=False):
    """A whole hide spread flat (local XZ plane, facing +Y); `skin`: its scraped side shown; `frame`: laced into poles."""
    with local(c, rz, 1.0, rx):
        ring = [(x * w, z * h) for x, z in HIDE] + [(-x * w, z * h) for x, z in reversed(HIDE)]
        prism(mat, ring, 0.14)
        if skin:
            b = bm(skin)       # (one face, 0.12 before the fur)
            f = b.faces.new([b.verts.new(X() @ Vector((x * 0.8, 0.12, z * 0.84 + 0.01 * h))) for x, z in ring])
            f.normal_update()
            if f.normal.dot(X().to_3x3() @ Vector((0, 1, 0))) < 0:
                f.normal_flip()
        if frame:
            fw, fh = w * 0.64, h * 0.62
            for s in (-1, 1):
                log('log', (s * fw, 0, -fh - 0.6), (s * fw, 0, fh + 0.5), 0.2, 5)
                log('log3', (-fw - 0.5, 0, s * fh), (fw + 0.5, 0, s * fh), 0.17, 5)
                for (x, z, tx, tz) in ((0.47, 0.44, fw, fh * 0.86), (0.36, 0.15, fw, h * 0.18), (0.48, -0.42, fw, -fh * 0.86),
                                       (0.1, 0.47, w * 0.16, fh), (0.3, -0.38, w * 0.3, -fh)):
                    rod('lina', (s * x * w, 0, z * h), (s * tx, 0, tz), 0.07)


def quad(m, pts, nrm):
    """One flat face looking along the local direction nrm."""
    f = bm(m).faces.new([bm(m).verts.new(P(p)) for p in pts])
    f.normal_update()
    if f.normal.dot(X().to_3x3() @ Vector(nrm)) < 0:
        f.normal_flip()


SHOE = [(0.0, 0.5), (0.115, 0.47), (0.185, 0.37), (0.2, 0.24), (0.17, 0.09), (0.1, -0.09), (0.035, -0.26),
        (-0.035, -0.26), (-0.1, -0.09), (-0.17, 0.09), (-0.2, 0.24), (-0.185, 0.37), (-0.115, 0.47)]


def snowshoe(c, rz, h=2.4, roll=0.0, rx=0.0):
    """One snowshoe on a wall (local XZ plane, facing +Y): a bent ash teardrop with an open rawhide web over the logs, two
    toe bars, the binding, a long tail."""
    with local(c, rz, 1.0, rx, roll):
        k = 0.8
        ring = [[(x * h * q, y, (z - 0.12) * h * (q if z > 0 else 1) + 0.12 * h) for x, z in SHOE]
                for q, y in ((1.06, 0.0), (1.06, 0.2), (k, 0.2), (k, 0.02))]
        n = len(SHOE)
        for i in range(n):
            j = (i + 1) % n
            mid = Vector(((SHOE[i][0] + SHOE[j][0]) / 2, 0, (SHOE[i][1] + SHOE[j][1]) / 2 - 0.15))
            for r0, r1, d in ((ring[0], ring[1], mid), (ring[1], ring[2], Vector((0, 1, 0))), (ring[2], ring[3], -mid)):
                quad('czolo', [r0[i], r0[j], r1[j], r1[i]], d)

        def half(z):        # half the frame's inner width at the height z
            for (xa, za), (xb, zb) in zip(SHOE, SHOE[1:]):
                if zb <= z <= za and xa >= 0 and xb > 0:
                    return (xa + (xb - xa) * (za - z) / (za - zb)) * k * 1.06
            return 0.0
        t = 0.02
        for up in (-1, 1):  # the web: strips slanting both ways, cut at the frame
            for q in range(6):
                z0 = -0.12 + q * 0.105
                e = [(sx * half(z), z) for sx in (-1, 1) for z in (max(-0.24, min(0.46, z0 + up * sx * 0.075)),)]
                (xa, za), (xb, zb) = e
                quad('skora', [(xa * h, 0.12, (za - t) * h), (xb * h, 0.12, (zb - t) * h), (xb * h, 0.12, (zb + t) * h), (xa * h, 0.12, (za + t) * h)], (0, 1, 0))
        for z in (0.3, 0.08):
            w = half(z) * h
            boxr('belki', -w, w, 0.08, 0.24, z * h - 0.07, z * h + 0.07)
        boxr('czerwien', -0.09 * h, 0.09 * h, 0.1, 0.3, 0.13 * h, 0.23 * h)
        beam('czolo', (0, 0.1, -0.24 * h), (0, 0.1, -0.56 * h), 0.16, 0.15)


def shoe_pair(c, rz, h=2.4):
    """The two of a pair side by side, tails down, each on its own peg."""
    with local(c, rz):
        for s in (-1, 1):
            snowshoe((s * 0.27 * h, 0, 0), 0, h, s * 0.04)
            box('belki', (s * 0.27 * h, 0.15, 0.44 * h), (0.14, 0.5, 0.14))


def window(u, zc, half, w=2.6, h=2.4, shutters=True, lamp=True, seed=0):
    """Warm three-light window on a log face whose outer surface is at local y = half + LR (the face's local frame)."""
    y0 = half + LR - 0.15
    boxr('okno', u - w / 2, u + w / 2, y0 - 0.2, y0 + 0.08, zc - h / 2, zc + h / 2)
    for s in (-1, 1):
        boxr('belki', u + s * w / 6 - 0.1, u + s * w / 6 + 0.1, y0, y0 + 0.22, zc - h / 2, zc + h / 2)
        boxr('belki', u + s * (w / 2 + 0.2) - 0.22, u + s * (w / 2 + 0.2) + 0.22, y0 - 0.05, y0 + 0.4, zc - h / 2 - 0.2,
             zc + h / 2 + 0.3)
    boxr('belki', u - w / 2 - 0.55, u + w / 2 + 0.55, y0 - 0.05, y0 + 0.45, zc + h / 2, zc + h / 2 + 0.45)
    boxr('deski', u - w / 2 - 0.6, u + w / 2 + 0.6, y0 - 0.05, y0 + 0.75, zc - h / 2 - 0.42, zc - h / 2 - 0.12)
    for (zz, d, up) in ((zc - h / 2 - 0.14, 0.72, 0.36), (zc + h / 2 + 0.43, 0.46, 0.34)):
        hull('snieg', [(u + s * (w / 2 + 0.55), y0 + dy, zz) for s in (-1, 1) for dy in (0.0, d)] +
             [(u + s * (w / 2 - 0.1), y0 + 0.2, zz + up) for s in (-1, 1)])
    if shutters:
        for s in (-1, 1):
            x0 = u + s * (w / 2 + 0.42)
            x1 = x0 + s * 1.2
            boxr('okiennice', x0, x1, y0 + 0.02, y0 + 0.35, zc - h / 2 - 0.1, zc + h / 2 + 0.1)
    if lamp:
        LIGHTS.append((tuple(P((u, y0 + 1.6, zc))), 160, 14, (1.0, 0.66, 0.34)))


def door(u, half, w=3.4, h=6.0, lamp=True, zb=0.5):
    """Plank door with iron straps and a heavy log frame; `zb`: its sill over the land."""
    y0 = half + LR - 0.2
    z0 = DZ + zb
    boxr('belki', u - w / 2, u + w / 2, y0 - 0.4, y0 - 0.1, z0, z0 + h)
    for k in range(4):
        x0 = u - w / 2 + k * w / 4
        boxr('drzwi', x0 + 0.05, x0 + w / 4 - 0.05, y0 - 0.25, y0 + 0.14, z0, z0 + h)
    for zz in (z0 + 1.0, z0 + h - 1.0):
        boxr('metal', u - w / 2, u + w * 0.3, y0 + 0.1, y0 + 0.24, zz - 0.17, zz + 0.17)
    cyl('metal', (u + w / 2 - 0.5, y0 + 0.36, z0 + 2.8), 0.26, 0.3, 6, None, (math.pi / 2, 0, 0))
    for s in (-1, 1):
        log('log2', (u + s * (w / 2 + 0.4), y0 + 0.15, z0 - 0.3), (u + s * (w / 2 + 0.4), y0 + 0.15, z0 + h + 0.3), 0.48, 6)
    log('log2', (u - w / 2 - 1.2, y0 + 0.2, z0 + h + 0.5), (u + w / 2 + 1.2, y0 + 0.2, z0 + h + 0.5), 0.55, 6)
    if lamp:
        x = u + w / 2 + 1.5
        beam('metal', (x, y0 - 0.2, z0 + h - 0.7), (x, y0 + 0.9, z0 + h - 0.7), 0.16)
        lantern((x, y0 + 0.75, z0 + h - 1.75), 0.75, 200, 16)


def snow_blanket(XG, Y, zr, slope, t, side, th, seed, gap=(0.35, 1.7)):
    """The snow lying on one roof side: an uneven quilt, its lower edge scalloped (the shingles show under it), a round lip."""
    rr = random.Random(seed * 2 + (side > 0))
    n = max(3, int(XG * 2 / 3.4))
    b = bmesh.new()
    rows = []
    ridge = random.Random(seed)
    rth = [th * ridge.uniform(0.85, 1.35) for _ in range(n + 1)]
    for i in range(n + 1):
        x = -XG + 2 * XG * i / n
        end = Y - rr.uniform(*gap)
        k = 0.5 if i in (0, n) else 1.0
        col = []
        for (f, tt) in ((0.0, rth[i]), (0.33, th * rr.uniform(0.75, 1.15)), (0.68, th * rr.uniform(0.8, 1.3)),
                        (0.93, th * rr.uniform(0.95, 1.4)), (1.0, th * 0.55), (0.985, -0.1)):
            y = end * f
            col.append(b.verts.new((x, side * y, zr + t - y * slope + (tt * k if tt > 0 else tt))))
        rows.append(col)
    for i in range(n):
        for j in range(5):
            b.faces.new((rows[i][j], rows[i + 1][j], rows[i + 1][j + 1], rows[i][j + 1]))
    for e in (0, n):
        base = b.verts.new((rows[e][0].co.x, 0, zr + t - 0.1))
        b.faces.new([base] + rows[e])
    bmesh.ops.recalc_face_normals(b, faces=b.faces)
    up = sum(f.normal.z * f.calc_area() for f in b.faces)
    if up < 0:
        bmesh.ops.reverse_faces(b, faces=b.faces)
    bmesh.ops.transform(b, matrix=X(), verts=b.verts)
    merge(b, 'snieg')


def horns(x, z, s=1.0):
    """The ridge's carved finial: a pair of horns bending apart (no crossed boards)."""
    log('belki', (x, 0, z - 0.9), (x, 0, z + 0.5 * s), 0.34 * s, 4, 0.3 * s)
    for d in (-1, 1):
        p = [(x, 0, z + 0.25 * s), (x, d * 0.8 * s, z + 0.75 * s), (x, d * 1.05 * s, z + 1.7 * s)]
        log('belki', p[0], p[1], 0.24 * s, 4, 0.19 * s)
        log('belki', p[1], p[2], 0.19 * s, 4, 0.05 * s)


def gable_roof(W, D, ze, rise, ov=1.6, ovg=1.3, seed=0, th=0.95, ends=(True, True), horn=1.0):
    """Steep shingled roof, ridge along local X, eaves at y +-(D/2+ov): courses at the eave, the snow quilt, icicles,
    barge boards that meet at the ridge under a pair of carved horns. `ends`: which gable ends show (-X, +X)."""
    slope = rise / (D / 2)
    zr = ze + rise
    Y = D / 2 + ov
    zl = ze - ov * slope
    XG = W / 2 + ovg
    t = 0.45
    for s in (-1, 1):
        hull('dach', [(x, s * yy, z + dz) for x in (-XG, XG) for (yy, z) in ((0, zr), (Y, zl)) for dz in (0, t)])
        for k in range(2):      # two shingle courses at the eave
            ya, yb = Y + 0.12 - k * 0.85, Y - 0.85 - k * 0.85
            hull('dach_l' if k == 0 else 'dach', [(x, s * yy, zr - yy * slope + dz) for x in (-XG - 0.06, XG + 0.06)
                                                  for (yy, dz) in ((ya, -0.12), (ya, t + 0.2), (yb, t - 0.1), (yb, 0.0))])
        snow_blanket(XG - 0.12, Y, zr, slope, t, s, th, seed)
        icicles((-XG + 0.3, s * (Y - 0.05), 0), (XG - 0.3, s * (Y - 0.05), 0), zl + 0.12, seed + (s > 0), 2.4, 1.5)
        for e, gx in enumerate((-XG - 0.05, XG + 0.05)):
            if ends[e]:
                beam('belki', (gx, s * (Y + 0.1), zl + 0.15), (gx, 0, zr + 0.3), 0.36, 0.75)
    for e, gx in enumerate((-XG - 0.05, XG + 0.05)):
        if ends[e] and horn:
            horns(gx, zr + 0.75, horn)
    return zr, slope


def log_walls(W, D, rows, rr):
    boxr('k_dark', -W / 2 - 0.5, W / 2 + 0.5, -D / 2 - 0.5, D / 2 + 0.5, DZ - 0.8, DZ + 0.34)
    for k in range(rows):
        z = DZ + 0.3 + DL / 2 + k * DL
        zs = z + DL / 2 if k < rows - 1 else z + DL * 0.25
        for s in (-1, 1):
            clog(rr.choice(('log', 'log', 'log2', 'log3')), (-W / 2 - 0.9, s * D / 2, z), (W / 2 + 0.9, s * D / 2, z), LR)
            clog(rr.choice(('log', 'log', 'log2', 'log3')), (s * W / 2, -D / 2 - 0.9, zs), (s * W / 2, D / 2 + 0.9, zs), LR)


def gable_logs(x, ze, zr, slope, rr):
    j = 0
    while True:
        zc = ze + DL / 2 + j * DL
        hw = (zr - zc - 0.4) / slope
        if hw < 0.6:
            break
        clog(rr.choice(('log', 'log2', 'log3')), (x, -hw, zc), (x, hw, zc), LR, 6, (False, False))
        j += 1


def log_house(W, D, H, rise, seed, openings=(), ov=1.6, ovg=1.3, chimney=None, pipe=None, gable_ends=(True, True), th=0.95,
              horn=1.0):
    """Log house in the current local frame, centred, front = +Y. openings: (face, kind, u[, z]) with face f/b/l/r, kind
    'w' window / 'd' door / 'a' antlers / 'h' a hide. chimney: 'r'/'l' stone stack outside that gable; pipe: (x, y)."""
    rr = random.Random(seed)
    rows = int(round(H / DL))
    ze = DZ + 0.3 + rows * DL
    log_walls(W, D, rows, rr)
    zr, slope = gable_roof(W, D, ze, rise, ov, ovg, seed, th, gable_ends, horn)
    for gi, s in enumerate((-1, 1)):
        if gable_ends[gi]:
            gable_logs(s * W / 2, ze, zr, slope, rr)
    for o in openings:
        face, kind, u = o[0], o[1], o[2]
        half = D / 2 if face in 'fb' else W / 2
        with local((0, 0, 0), face_rz(face)):
            if kind == 'w':
                window(u, o[3] if len(o) > 3 else DZ + 4.4, half, seed=seed + int(u * 7))
            elif kind == 'wn':      # (no shutters: something hangs beside it)
                window(u, o[3] if len(o) > 3 else DZ + 4.4, half, shutters=False, seed=seed + int(u * 7))
            elif kind == 'ws':
                window(u, o[3], half, 2.0, 1.8, shutters=False, seed=seed + int(u * 7))
            elif kind == 'a':
                antlers((u, half + LR + 0.05, o[3]), 0, o[4])
            elif kind == 'h':
                hide((u, half + LR + 0.03, o[3]), 0, o[4], o[5], o[6], skin='skora')
            else:
                door(u, half, 3.0, 5.6, zb=0.3)
                boxr('deski', u - 2.2, u + 2.2, half + 0.4, half + 2.2, DZ - 0.3, DZ + 0.3)
    if chimney:
        stone_chimney(W, ze, zr, 1 if chimney == 'r' else -1, rr)
    if pipe:
        px, py = pipe
        zt = zr - abs(py) * slope
        cyl('metal', (px, py, zt - 0.5), 0.45, 4.0, 8)
        cyl('metal', (px, py, zt + 3.4), 0.8, 0.55, 8, 0.1)
        SMOKE.append(tuple(P((px, py, zt + 4.1))))
    for k in range(3):      # snow drifted against the walls
        s = rr.choice((-1, 1))
        if k % 2:
            drift((rr.uniform(-W / 2 + 2, W / 2 - 2), -(D / 2 + 1.0), DZ), rr.uniform(2.4, 4.0), 1.5, rr.uniform(0.9, 1.8), seed * 10 + k)
        else:
            drift((s * (W / 2 + 1.0), rr.uniform(-D / 2 + 2, D / 2 - 2), DZ), 1.4, rr.uniform(2.0, 3.5), rr.uniform(0.8, 1.6),
                  seed * 10 + k)
    return ze, zr


def stone(m, x0, x1, y0, y1, z0, z1, back):
    """A box without its hidden face; `back`: that face's index in CUBE_F."""
    b = bm(m)
    v = [b.verts.new(P(p)) for p in ((x0, y0, z0), (x1, y0, z0), (x1, y1, z0), (x0, y1, z0), (x0, y0, z1), (x1, y0, z1), (x1, y1, z1), (x0, y1, z1))]
    for i, f in enumerate(CUBE_F):
        if i != back:
            b.faces.new([v[k] for k in f])


def stone_chimney(W, ze, zr, sx, rr):
    """The great field-stone stack outside a gable: courses of stones round a dark core, a cap, a hot flue."""
    x0 = sx * (W / 2 + 0.5)
    x1 = sx * (W / 2 + 3.7)
    xa, xb = min(x0, x1), max(x0, x1)
    cx = (xa + xb) / 2
    hull('k_dark', [(x, y, z) for (x, y, z) in [(a, b, DZ - 0.6) for a in (xa, xb) for b in (-2.3, 2.3)] +
                    [(a, b, ze - 0.4) for a in (xa, xb) for b in (-2.1, 2.1)]])
    hull('k_dark', [(a, b, ze - 0.5) for a in (xa, xb) for b in (-2.1, 2.1)] +
         [(cx + a, b, ze + 1.8) for a in (-1.3, 1.3) for b in (-1.35, 1.35)])
    boxr('k_dark', cx - 1.3, cx + 1.3, -1.35, 1.35, ze + 1.6, zr + 3.6)
    z = DZ
    k = 0
    while z < zr + 3.2:
        h = rr.uniform(1.15, 1.6)
        low = z < ze - 0.6
        hx, hy = ((xb - xa) / 2, 2.2) if low else (1.3, 1.35)
        if low or z > ze + 1.7:
            for fc in range(4):
                along = hy if fc < 2 else hx
                m = 2
                off = (k % 2) * 0.35
                for q in range(m):
                    a0 = -along + 2 * along * q / m + (off if q else -0.12)
                    a1 = -along + 2 * along * (q + 1) / m + (off if q < m - 1 else 0.12)
                    d = rr.uniform(0.1, 0.24)
                    mat = rr.choice(('kamien', 'kamien', 'kamien2', 'k_dark'))
                    if fc < 2:
                        s = (-1, 1)[fc]
                        stone(mat, *sorted((cx + s * (hx - 0.1), cx + s * (hx + d))), a0 + 0.04, a1 - 0.04, z + 0.04, z + h - 0.04, 5 if s > 0 else 3)
                    else:
                        s = (-1, 1)[fc - 2]
                        stone(mat, cx + a0 + 0.04, cx + a1 - 0.04, *sorted((s * (hy - 0.1), s * (hy + d))), z + 0.04, z + h - 0.04, 2 if s > 0 else 4)
        z += h
        k += 1
    boxr('kamien', cx - 1.8, cx + 1.8, -1.85, 1.85, zr + 3.5, zr + 4.1)
    boxr('zar', cx - 0.75, cx + 0.75, -0.8, 0.8, zr + 4.05, zr + 4.2)
    for s in (-1, 1):
        hull('snieg', [(cx + a, s * b, zr + 4.05) for a in (-1.75, 1.75) for b in (0.95, 1.8)] +
             [(cx + a, s * 1.35, zr + 4.6) for a in (-1.2, 1.2)])
    SMOKE.append(tuple(P((cx, 0, zr + 4.4))))


SMOKE = []


# ================================================================ the lodge
def lean_to(x0, x1, y0, y1, zi, zo, seed, posts=2):
    """A shed roof along a wall (from y0 at the wall to y1): beam on posts, planks, snow with a scalloped edge."""
    for k in range(posts):
        x = x0 + 0.6 + (x1 - x0 - 1.2) * k / (posts - 1)
        log('log2', (x, y1 - 0.7, DZ - 0.3), (x, y1 - 0.7, zo + 0.1), 0.38, 6)
    log('log', (x0 - 0.4, y1 - 0.7, zo + 0.1), (x1 + 0.4, y1 - 0.7, zo + 0.1), 0.4, 6)
    hull('dach', [(x, y, z + dz) for x in (x0 - 0.6, x1 + 0.6) for (y, z) in ((y0, zi), (y1, zo)) for dz in (0.2, 0.6)])
    rr = random.Random(seed)
    n = max(2, int((x1 - x0) / 2.6))
    for k in range(n):
        xa, xb = x0 - 0.5 + (x1 - x0 + 1.0) * k / n, x0 - 0.5 + (x1 - x0 + 1.0) * (k + 1) / n
        ye = y1 - rr.uniform(0.1, 0.7)
        ze_ = zi + (zo - zi) * (ye - y0) / (y1 - y0)
        a = rr.uniform(0.75, 1.05)
        hull('snieg', [(x, y, z) for x in (xa - 0.02, xb + 0.02) for (y, z) in ((y0, zi + 0.5), (ye, ze_ + 0.5))] +
             [(x, y, z + a) for x in (xa, xb) for (y, z) in ((y0, zi + 0.4), (ye - 0.5, ze_ + 0.5))])
    icicles((x0 - 0.4, y1 - 0.05, 0), (x1 + 0.4, y1 - 0.05, 0), zo + 0.3, seed, 1.9, 1.3)


def cross_gable(cx, GW, sgn, yin, yout, ze, zg, seed, win=(5.4, 3.4), rack=1.0, horn=1.0, setback=0.9, zwin=1.4):
    """A tall log gable standing out of the hall over an entrance: roof, face of logs with a great warm window, antlers."""
    rr = random.Random(seed)
    L = yout - yin
    with local((cx, sgn * (yin + yout) / 2, 0), sgn * math.pi / 2):
        zr, slope = gable_roof(L, GW, ze, zg - ze, 1.5, 1.3, seed, 1.05, (False, True), horn)
        xf = L / 2 - setback
        gable_logs(xf, ze, zr, slope, rr)
        with local((0, 0, 0), -math.pi / 2):
            w, h = win
            zc = ze + zwin + h / 2
            y = xf + LR
            boxr('okno', -w / 2, w / 2, y - 0.4, y + 0.04, zc - h / 2, zc + h / 2)
            n = 4 if w > 4 else 3
            for k in range(1, n):
                x = -w / 2 + w * k / n
                boxr('belki', x - 0.13, x + 0.13, y - 0.1, y + 0.24, zc - h / 2, zc + h / 2)
            for s in (-1, 1):
                boxr('belki', s * (w / 2 + 0.22) - 0.26, s * (w / 2 + 0.22) + 0.26, y - 0.2, y + 0.36, zc - h / 2 - 0.3, zc + h / 2 + 0.3)
                boxr('belki', -w / 2 - 0.7, w / 2 + 0.7, y - 0.2, y + 0.42, zc + s * (h / 2 + 0.24) - 0.24, zc + s * (h / 2 + 0.24) + 0.24)
            hull('snieg', [(s * (w / 2 + 0.6), y + d, zc - h / 2 - 0.02) for s in (-1, 1) for d in (0.0, 0.4)] +
                 [(s * (w / 2 - 0.3), y + 0.12, zc - h / 2 + 0.32) for s in (-1, 1)])
            hull('snieg', [(s * (w / 2 + 0.6), y + d, zc + h / 2 + 0.46) for s in (-1, 1) for d in (0.0, 0.4)] +
                 [(s * (w / 2 - 0.3), y + 0.12, zc + h / 2 + 0.8) for s in (-1, 1)])
            LIGHTS.append((tuple(P((0, y + 1.8, zc))), 420, 20, (1.0, 0.66, 0.34)))
            antlers((0, y + 0.1, zc + h / 2 + 1.35), 0, rack)
    return zr


def paw_sign(c, w=4.4, h=1.9):
    """The lodge's sign: a plank with a wolf's paw burnt in (local XZ plane, facing +Y)."""
    with local(c):
        boxr('deski', -w / 2, w / 2, -0.15, 0.15, -h / 2, h / 2)
        for s in (-1, 1):
            boxr('belki', -w / 2 - 0.12, w / 2 + 0.12, -0.2, 0.24, s * h / 2 - 0.15, s * h / 2 + 0.15)
        ell('drzwi', (0, 0.15, -0.28), (0.42, 0.1, 0.34), 7, 4)
        for (dx, dz) in ((-0.62, 0.12), (-0.24, 0.42), (0.24, 0.42), (0.62, 0.12)):
            ell('drzwi', (dx, 0.15, dz), (0.17, 0.1, 0.22), 6, 3)


def firewood(x0, x1, y0, y1, h, seed, face=1):
    """Split logs stacked along local X, pale ends to face*Y, uneven top."""
    rr = random.Random(seed)
    j = 0
    r = 0.44
    while (j + 1) * r * 1.8 < h:
        z = DZ + 0.36 + j * r * 1.78
        x = x0 + r + (j % 2) * r
        while x < x1 - r * 0.6:
            top = (j + 2) * r * 1.8 >= h
            if not (top and rr.random() < 0.35):
                rk = r * rr.uniform(1.04, 1.14)
                yf = (y1 if face > 0 else y0) + face * rr.uniform(-0.12, 0.12)
                yb = y0 if face > 0 else y1
                clog(rr.choice(('log', 'log2', 'log3')), (x, yb, z), (x, yf, z), rk, 5, (False, True))
            x += r * 2
        j += 1


def lodge():
    global G
    G = 'chata'
    W, D, H = 30.0, 14.0, 9.0
    with local((-14.0, -28.0, 0), 0.0):
        ze, zr = log_house(W, D, H, 9.0, 11, openings=(
            ('f', 'wn', -12.4), ('f', 'wn', -5.7, DZ + 4.8), ('f', 'w', 1.7, DZ + 4.8), ('f', 'w', 11.0),
            ('b', 'w', -11.0), ('b', 'w', -1.8), ('b', 'h', -6.4, DZ + 4.9, 4.4, 5.0, 'futro'),
            ('r', 'w', 4.6, DZ + 4.4), ('r', 'ws', 0.0, DZ + 12.6)), chimney=None, gable_ends=(True, True), pipe=(-10.5, 2.4), th=1.15,
            horn=1.2)
        G = 'komin'
        stone_chimney(W, ze, zr, 1, random.Random(5))
        # the great gable over the entrance, looking on the lake
        G = 'ganek'
        GX, GY = -2.0, 13.6
        cross_gable(GX, 13.0, 1, 1.0, GY, ze, zr - 0.5, 31, (5.6, 3.2), 1.0, 1.35)
        hf = GY - 0.9
        log('log', (GX - 7.6, hf, ze - 0.1), (GX + 7.6, hf, ze - 0.1), 0.72, 7)
        for s in (-1, 1):
            disc('czolo', (GX + s * 7.62, hf, ze - 0.1), 0.62, 7, (s, 0, 0))
            for x in (6.0, 2.9):
                log('log2' if x > 3 else 'log', (GX + s * x, hf, DZ - 0.3), (GX + s * x, hf, ze - 0.2), 0.66 if x > 3 else 0.52, 7)
                for z in (DZ + 1.2, ze - 1.6):
                    cyl('metal', (GX + s * x, hf, z), 0.72 if x > 3 else 0.58, 0.3, 7)
                cyl('kamien', (GX + s * x, hf, DZ - 0.3), 1.0, 0.95, 7, 0.85)
            log('log', (GX + s * 6.0, 7.2, ze - 0.5), (GX + s * 6.0, hf, ze - 0.5), 0.5, 6)
            beam('belki', (GX + s * 5.7, hf, ze - 2.3), (GX + s * 4.2, hf, ze - 0.5), 0.4)
            # porch lanterns on the inner posts
            beam('metal', (GX + s * 2.9, hf, ze - 2.6), (GX + s * 2.9, hf + 1.1, ze - 2.6), 0.16)
            lantern((GX + s * 2.9, hf + 1.0, ze - 3.55), 0.85, 260, 18)
        paw_sign((GX, hf + 0.75, ze - 0.95), 4.2, 1.9)
        door(GX, 7.0, 3.6, 6.2, zb=0.55)
        boxr('belki', GX - 6.8, GX + 6.8, 7.2, GY + 0.1, DZ - 0.5, DZ + 0.25)
        for i in range(9):
            x = GX - 6.75 + i * 1.5
            boxr(('deski', 'stare')[i % 2], x + 0.03, x + 1.47, 7.2, GY + 0.2, DZ + 0.2, DZ + 0.55)
        log('log3', (GX - 3.2, GY + 0.9, DZ + 0.05), (GX + 3.2, GY + 0.9, DZ + 0.05), 0.42, 6)
        for s in (-1, 1):       # benches by the door with a fur thrown over
            boxr('deski', GX + s * 4.7 - 1.4, GX + s * 4.7 + 1.4, 9.4, 10.8, DZ + 1.75, DZ + 2.05)
            for d in (-1.0, 1.0):
                boxr('belki', GX + s * 4.7 + d - 0.2, GX + s * 4.7 + d + 0.2, 9.6, 10.6, DZ + 0.5, DZ + 1.8)
            hull('futro3' if s > 0 else 'futro', [(GX + s * 4.7 + a, b, DZ + 2.0) for a in (-0.9, 0.9) for b in (9.3, 10.9)] +
                 [(GX + s * 4.7 + a, 10.1, DZ + 2.4) for a in (-0.6, 0.6)] +
                 [(GX + s * 4.7 + a, 10.95, DZ + 1.1) for a in (-0.7, 0.7)])
        # right of it: the winter's firewood under a lean-to; left: hides drying under the eaves
        lean_to(5.8, 14.6, 7.5, 11.6, ze - 0.9, ze - 3.0, 77, 3)
        firewood(6.0, 14.2, 8.4, 10.6, 3.6, 101)
        shoe_pair((-9.05, 7.0 + LR + 0.02, DZ + 4.9), 0, 2.7)
        # the side towards the road: a smaller gable over the back door, lit, with its own antlers; wood and tools
        G = 'tyl'
        cross_gable(7.5, 9.0, -1, 2.0, 11.0, ze, ze + 6.6, 32, (3.4, 2.2), 0.62, 1.0, 0.9, 0.7)
        with local((7.5, 0, 0), math.pi):
            for s in (-1, 1):
                log('log2', (s * 4.1, 10.1, DZ - 0.3), (s * 4.1, 10.1, ze), 0.5, 7)
                cyl('kamien', (s * 4.1, 10.1, DZ - 0.3), 0.85, 0.9, 7, 0.7)
            log('log', (-5.2, 10.1, ze - 0.1), (5.2, 10.1, ze - 0.1), 0.55, 6)
            door(0.0, 7.0, 3.0, 5.8, zb=0.3)
            boxr('deski', -4.4, 4.4, 7.2, 10.8, DZ - 0.4, DZ + 0.34)
        with local((-2.0, 0, 0), math.pi):
            lean_to(3.2, 12.2, 7.5, 11.2, ze - 0.9, ze - 3.0, 78, 3)
        # the west wing (lower)
        G = 'skrzydlo'
        with local((-W / 2 - 5.4, 0.5, 0), 0):
            log_house(10.8, 11.0, 6.0, 6.0, 12, openings=(('f', 'w', 1.6, DZ + 3.6), ('l', 'w', 0.0, DZ + 3.6),
                                                          ('l', 'a', 0.0, DZ + 8.2, 0.7), ('b', 'w', 0.0, DZ + 3.6)), ov=1.3,
                      ovg=1.0, pipe=(-2.0, -2.2), gable_ends=(True, False))
            for k in range(4):      # skis leaning on its front
                beam('deski', (-4.3 + k * 0.6, 5.5 + 1.8, DZ - 0.1), (-3.9 + k * 0.6, 5.5 + 0.62, DZ + 5.4), 0.12, 0.42)
    SPOTS.append(('lodge_door', -16.0, -12.6, 0.0))


# ================================================================ cabins, cache
def cabins():
    global G
    G = 'domek_a'
    with local((26.0, -30.0, 0), 0.45):
        log_house(13.0, 10.0, 7.0, 6.6, 21, openings=(('f', 'd', -2.5), ('f', 'w', 3.2, DZ + 4.0), 
                                                       ('l', 'w', 0.0, DZ + 4.0), ('b', 'w', 2.4, DZ + 4.0),
                                                       ('l', 'a', 0.0, DZ + 9.0, 0.75)),
                  ov=1.5, ovg=1.2, pipe=(3.5, -1.8))
        with local((6.5 + 0.6, 0, 0), -math.pi / 2):
            firewood(-3.4, 3.4, -0.25, 1.7, 2.4, 211)
        shoe_pair((-5.35, 5.0 + LR + 0.02, DZ + 4.1), 0, 2.3)
        with local((0, 0, 0), math.pi):
            shoe_pair((-2.6, 5.0 + LR + 0.02, DZ + 4.3), 0, 2.7)
        sled_leaning((6.0, 5.0 + LR, DZ))
    SPOTS.append(('cabin_a_door', 26.0 - 2.5 * math.cos(0.45) - 8.0 * math.sin(0.45),
                  -30.0 - 2.5 * math.sin(0.45) + 8.0 * math.cos(0.45), 0.45))
    G = 'domek_b'
    with local((44.0, -12.5, 0), 1.35):
        log_house(12.0, 9.5, 7.0, 6.4, 22, openings=(('f', 'd', 2.0), ('f', 'w', -3.0, DZ + 4.0), ('r', 'w', 0.0, DZ + 4.0),
                                                       ('r', 'a', 0.0, DZ + 8.6, 0.85), ('l', 'ws', 0.0, DZ + 8.6),
                                                       ('l', 'h', 0.0, DZ + 4.2, 3.8, 4.6, 'futro')),
                  ov=1.5, ovg=1.2, pipe=(-3.0, -1.6))
    # the food cache on stilts (west, behind the wing), out of the bears' reach
    G = 'spizarnia'
    with local((-50.0, -40.0, 0), 0.25):
        for sx in (-1, 1):
            for sy in (-1, 1):
                log('log2', (sx * 2.0, sy * 1.6, DZ - 0.3), (sx * 2.0, sy * 1.6, DZ + 7.1), 0.36, 6, 0.3)
                cyl('metal', (sx * 2.0, sy * 1.6, DZ + 3.6), 0.42, 1.1, 6)
        boxr('belki', -3.0, 3.0, -2.4, 2.4, DZ + 7.0, DZ + 7.5)
        with local((0, 0, 7.2), 0):
            for k in range(3):
                z = DZ + 0.75 + k * 0.9
                for s in (-1, 1):
                    log('log', (-2.8, s * 2.0, z), (2.8, s * 2.0, z), 0.5, 6)
                    log('log3', (s * 2.4, -2.5, z + 0.35), (s * 2.4, 2.5, z + 0.35), 0.5, 6)
            zr, sl = gable_roof(4.8, 4.0, DZ + 3.2, 3.2, 1.0, 0.8, 231, 0.7, (True, True), 0.0)
            for s in (-1, 1):
                prism('deski', [(-2.0, 0), (2.0, 0), (0, 3.1)], 0.3, mtx((s * 2.4, 0, DZ + 3.2), (0, 0, math.pi / 2)))
            boxr('drzwi', 2.6, 3.0, -0.9, 0.9, DZ + 0.5, DZ + 2.9)
        for s in (-1, 1):
            beam('deski', (5.8, s * 0.7, DZ - 0.1), (2.9, s * 0.7, DZ + 7.9), 0.2, 0.28)
        for k in range(8):
            t = (k + 0.6) / 8
            beam('belki', (5.8 - 2.9 * t, -0.7, DZ + 7.8 * t), (5.8 - 2.9 * t, 0.7, DZ + 7.8 * t), 0.16)
        drift((0, 0, DZ), 3.6, 3.0, 0.9, 233)


# ================================================================ camp
def campfire(cx, cy):
    rr = random.Random(41)
    trod_disc(cx, cy, 8.2, 14, 40)
    for k in range(10):
        a = 2 * math.pi * k / 10
        rock('kamien' if k % 3 else 'k_dark', (cx + 2.3 * math.cos(a), cy + 2.3 * math.sin(a), DZ + 0.3), (0.8, 0.65, 0.65), 400 + k)
    cyl('zar', (cx, cy, DZ - 0.1), 1.9, 0.5, 9, 1.5)
    for k in range(6):
        a = k * 1.05 + 0.3
        log('belki', (cx + 1.9 * math.cos(a), cy + 1.9 * math.sin(a), DZ + 0.3), (cx + 0.15 * math.cos(a + 1), cy + 0.15 * math.sin(a + 1),
            DZ + 1.9), 0.27, 5)
    for (dx, dy, r, h, z, m) in ((0, 0, 1.15, 3.8, 0.3, 'plomien'), (0.55, 0.2, 0.7, 2.6, 0.3, 'ogien'), (-0.5, 0.35, 0.65, 3.0, 0.3, 'ogien'),
                                 (-0.2, -0.6, 0.65, 2.2, 0.3, 'ogien'), (0.75, -0.5, 0.5, 1.9, 0.3, 'plomien'), (-0.95, -0.3, 0.5, 1.7, 0.3, 'plomien')):
        rz = rr.uniform(0, 3)
        cyl(m, (cx + dx, cy + dy, DZ + z), r * 0.7, h * 0.3, 5, r, (0, 0, rz))
        cyl(m, (cx + dx, cy + dy, DZ + z + h * 0.3), r, h * 0.7, 5, 0.0, (rr.uniform(-0.08, 0.08), rr.uniform(-0.08, 0.08), rz))
    LIGHTS.append((tuple(P((cx, cy, DZ + 3.0))), 3400, 34, (1.0, 0.56, 0.26)))
    # an iron pot in the coals' edge, a spit-kettle on a flat stone; four half-log benches on stumps, furs over them
    px, py = cx + 1.5, cy + 2.6
    rock('kamien2', (px, py, DZ + 0.2), (1.0, 0.8, 0.5), 431)
    cyl('metal', (px, py, DZ + 0.5), 0.6, 0.9, 8, 0.78)
    cyl('metal', (px, py, DZ + 1.4), 0.85, 0.14, 8)
    for k, a in enumerate((0.25, 1.95, 3.55, 5.0)):
        bx, by = cx + 6.0 * math.cos(a), cy + 6.0 * math.sin(a)
        with local((bx, by, 0), a - math.pi / 2):       # +Y away from the fire
            for s in (-1, 1):
                cyl('log2', (s * 1.8, 0, DZ - 0.1), 0.62, 1.2, 6)
            hull('log', [(s * 2.8, y, DZ + z) for s in (-1, 1) for (y, z) in ((-0.72, 1.75), (0.72, 1.75), (-0.6, 1.25), (0.6, 1.25), (0, 1.0))])
            hull('czolo', [(s * 2.75, y, DZ + z) for s in (-1, 1) for (y, z) in ((-0.62, 1.74), (0.62, 1.74), (-0.62, 1.82), (0.62, 1.82))])
            if k != 2:
                m = ('futro', 'futro3', '', 'futro4')[k]
                x0 = (-0.9, 0.7, 0, 0.2)[k]
                hull(m, [(x0 + d, y, DZ + 1.8) for d in (-1.1, 1.1) for y in (-0.85, 0.85)] +
                     [(x0 + d, y, DZ + 2.12) for d in (-0.9, 0.9) for y in (-0.5, 0.5)] + [(x0 + d, 0.98, DZ + 0.8) for d in (-0.8, 0.8)])
        SPOTS.append(('bench%d' % k, bx, by, a + math.pi))


def trod_disc(cx, cy, r, n, seed, m='snieg3', z=DZ):
    """Snow trodden flat by boots: a low plate with a sloped rim, its rim under the snow."""
    rr = random.Random(seed)
    b = bmesh.new()
    a_ = [2 * math.pi * i / n for i in range(n)]
    k = [rr.uniform(0.9, 1.08) for _ in range(n)]
    out = [b.verts.new((cx + r * q * math.cos(a), cy + r * q * math.sin(a), z - 0.25)) for a, q in zip(a_, k)]
    inn = [b.verts.new((cx + (r * q - 0.9) * math.cos(a), cy + (r * q - 0.9) * math.sin(a), z + 0.16)) for a, q in zip(a_, k)]
    for i in range(n):
        j = (i + 1) % n
        b.faces.new((out[i], out[j], inn[j], inn[i]))
    b.faces.new(inn)
    bmesh.ops.transform(b, matrix=X(), verts=b.verts)
    merge(b, m)


def trail(pts, w, m='snieg3', seed=0, h=0.16):
    """A beaten path over the snow or the ice: a low ribbon of (x, y, z) points, both edges sunk, uneven in width."""
    rr = random.Random(seed)
    b = bmesh.new()
    pts = [Vector(p) for p in pts]
    rows = []
    for i, p in enumerate(pts):
        d = (pts[min(i + 1, len(pts) - 1)] - pts[max(i - 1, 0)])
        nx = Vector((-d.y, d.x, 0)).normalized()
        if i in (0, len(pts) - 1):
            p = p - Vector((0, 0, 0.45))
        a, c = w / 2 * rr.uniform(0.82, 1.12), w / 2 * rr.uniform(0.82, 1.12)
        rows.append([b.verts.new(p + nx * a - Vector((0, 0, 0.3))), b.verts.new(p + nx * (a - 0.6) + Vector((0, 0, h))),
                     b.verts.new(p - nx * (c - 0.6) + Vector((0, 0, h))), b.verts.new(p - nx * c - Vector((0, 0, 0.3)))])
    for r0, r1 in zip(rows, rows[1:]):
        for j in range(3):
            b.faces.new((r0[j], r0[j + 1], r1[j + 1], r1[j]))
    bmesh.ops.recalc_face_normals(b, faces=b.faces)
    if sum(f.normal.z for f in b.faces) < 0:
        bmesh.ops.reverse_faces(b, faces=b.faces)
    merge(b, m)


def lamp_post(x, y, h=6.2, z=DZ):
    """A lantern standing on a log post (no arm)."""
    log('log2', (x, y, z - 0.5), (x, y, z + h), 0.42, 6, 0.32)
    cyl('snieg', (x, y, z - 0.1), 1.1, 0.7, 7, 0.4)
    box('belki', (x, y, z + h + 0.08), (1.05, 1.05, 0.24))
    lantern((x, y, z + h + 0.95), 1.05, 240, 18)


def antler_arch(c, half=4.6, h=9.6):
    """The camp's gate: shed antlers of many winters piled on a bent log bow over the way up from the ice."""
    rr = random.Random(8)
    with local(c):
        n = 9
        bow = []
        for i in range(n + 1):
            t = math.pi * i / n
            x = -half * math.cos(t) * (1.0 + 0.08 * math.sin(t))
            z = (h - 1.0) * (max(0.0, math.sin(t)) ** 0.62)
            bow.append(Vector((x, 0, z)))
        for a, b_ in zip(bow, bow[1:]):
            log('log2', DZ_(a, -0.4 if a.z < 0.1 else 0), DZ_(b_, -0.4 if b_.z < 0.1 else 0), 0.5, 6)
        for k in range(21):
            t = n * (0.16 + 0.68 * (k + 0.5) / 21)
            i = min(int(t), n - 1)
            p = bow[i].lerp(bow[i + 1], t - i)
            d = (bow[i + 1] - bow[i]).normalized()
            out = Vector((d.z, 0, -d.x))
            if out.dot(p - Vector((0, 0, h * 0.35))) < 0:
                out = -out
            side = 1 if k % 2 else -1
            y = side * rr.uniform(0.15, 0.6)
            base = DZ_(p, 0) + Vector((0, y, 0))
            up = 1 if rr.random() < 0.6 else -1
            q1 = base + d * up * rr.uniform(0.9, 1.3) + out * rr.uniform(0.4, 0.9) + Vector((0, side * 0.35, 0))
            q2 = q1 + d * up * rr.uniform(0.6, 1.1) + out * rr.uniform(0.7, 1.2) + Vector((0, side * rr.uniform(-0.1, 0.4), 0))
            log('kosc', base, q1, 0.24, 4, 0.2)
            log('kosc', q1, q2, 0.2, 4, 0.05)
            log('kosc', q1, q1 + out * 1.1 - d * up * 0.35, 0.14, 3, 0.03)
            log('kosc', base.lerp(q1, 0.5), base.lerp(q1, 0.5) + out * 0.9 + Vector((0, side * 0.45, 0)), 0.14, 3, 0.03)
        for s in (-1, 1):
            for k in range(3):
                a = k * 2.1 + s
                rock('kamien' if k else 'k_dark', (s * half + 1.0 * math.cos(a), 1.0 * math.sin(a), DZ + 0.25), (0.8, 0.7, 0.75), 60 + k + s)
            lantern((s * (half + 1.7), 0.3, DZ + 2.35), 0.9, 240, 18)
            log('log2', (s * (half + 1.7), 0.3, DZ - 0.4), (s * (half + 1.7), 0.3, DZ + 1.75), 0.45, 6)
        antlers((0, 0.35, DZ + h - 0.9), 0, 1.0)


def DZ_(p, d):
    return Vector((p.x, p.y, p.z + DZ + d))


def fur_yard(c, rz):
    """The trappers' trade: a long high rack hung with whole pelts, and hides laced into standing frames."""
    with local(c, rz):
        L = 11.0
        for x in (-L / 2, 0, L / 2):
            for s in (-1, 1):
                log('log2', (x, s * 1.9, DZ - 0.3), (x, s * 0.12, DZ + 7.3), 0.26, 5)
        log('log', (-L / 2 - 0.9, 0, DZ + 7.0), (L / 2 + 0.9, 0, DZ + 7.0), 0.34, 6)
        for s in (-1, 1):
            log('log3', (-L / 2 - 0.5, s * 1.05, DZ + 3.6), (L / 2 + 0.5, s * 1.05, DZ + 3.6), 0.2, 5)
        hull('snieg', [(x, y, DZ + 7.2) for x in (-L / 2 - 0.8, L / 2 + 0.8) for y in (-0.32, 0.32)] +
             [(x, 0, DZ + 7.75) for x in (-L / 3, L / 4)])
        for k, (x, m, w, ln) in enumerate(((-4.1, 'futro', 2.3, 4.6), (-1.5, 'futro3', 1.9, 3.8), (1.4, 'futro4', 2.3, 4.9),
                                           (4.1, 'futro2', 2.1, 4.2))):
            for s in (-1, 1):
                with local((x, s * 0.36, DZ + 7.3), 0, 1.0, s * 0.13):
                    prism(m, [(-w * 0.42, 0), (w * 0.42, 0), (w * 0.5, -ln * 0.3), (w * 0.4, -ln * 0.62), (w * 0.52, -ln * 0.95),
                              (w * 0.3, -ln), (w * 0.12, -ln * 0.84), (0, -ln * 1.12), (-w * 0.12, -ln * 0.84), (-w * 0.3, -ln),
                              (-w * 0.52, -ln * 0.95), (-w * 0.4, -ln * 0.62), (-w * 0.5, -ln * 0.3)], 0.16)
            box(m, (x, 0, DZ + 7.4), (w * 0.84, 0.9, 0.24))
    # great hides in standing frames, leaning on props, turned to the lake
    for (dx, dy, rz2, w, h, m) in ((9.2, 1.4, -0.25, 4.6, 5.2, 'futro'), (-9.0, -2.2, 0.5, 4.2, 4.8, 'futro4')):
        with local((c[0] + dx, c[1] + dy, 0), rz2):
            H_ = h * 0.62 + 0.6
            hide((0, 0, DZ + H_ - 0.15), 0, w, h, m, 0.16, 'skora', True)
            for s in (-1, 1):
                log('log2', (s * w * 0.5, -2.6, DZ - 0.2), (s * w * 0.62, -0.62, DZ + H_ + h * 0.42), 0.16, 5)
    # baled furs on a bench under the rack's end
    with local((c[0] + 0.6, c[1] + 3.6, 0), rz + 0.1):
        boxr('deski', -2.4, 2.4, -0.8, 0.8, DZ + 1.3, DZ + 1.6)
        for s in (-1, 1):
            boxr('belki', s * 1.8 - 0.25, s * 1.8 + 0.25, -0.6, 0.6, DZ - 0.1, DZ + 1.35)
        for (x, z, m) in ((-1.4, 1.55, 'futro2'), (0.1, 1.55, 'futro3'), (1.5, 1.55, 'futro'), (-0.6, 2.35, 'futro4'), (0.9, 2.35, 'futro2')):
            bale(x, 0, DZ + z, m)
    SPOTS.append(('trapper_rack', c[0] - 1.0, c[1] + 6.0, rz))


def bale(x, y, z, m, s=1.0):
    w, d, h = 0.72 * s, 0.75 * s, 0.85 * s
    hull(m, [(x + a * w * k, y + b * d * k, z + zz) for a in (-1, 1) for b in (-1, 1) for (k, zz) in ((0.86, 0), (1.0, h * 0.3), (1.0, h * 0.7), (0.8, h))])
    box('lina', (x, y, z + h / 2), (0.16, d * 2.08, h * 1.06))


def kennels(c, rz):
    """The sled dogs' long house: four stalls under one snowy roof, straw, bowls, the chain rail (the dogs are out)."""
    with local(c, rz):
        n, w = 4, 3.3
        L = n * w
        boxr('belki', -L / 2, L / 2, -2.0, 1.9, DZ - 0.3, DZ + 0.4)
        boxr('deski', -L / 2, L / 2, -2.1, -1.8, DZ + 0.2, DZ + 3.4)
        for k in range(n + 1):
            x = -L / 2 + k * w
            log('log2', (x, 2.0, DZ - 0.3), (x, 2.0, DZ + 4.4), 0.27, 6)
            boxr('deski', x - 0.14, x + 0.14, -2.0, 1.9, DZ + 0.2, DZ + 3.5)
        for k in range(n):
            x = -L / 2 + (k + 0.5) * w
            boxr(('deski', 'stare')[k % 2], x - w / 2 + 0.1, x + w / 2 - 0.1, 1.72, 1.98, DZ + 3.0, DZ + 4.3)
            for s in (-1, 1):
                boxr(('deski', 'stare')[k % 2], x + s * (w / 2 - 0.42) - 0.32, x + s * (w / 2 - 0.42) + 0.32, 1.72, 1.98, DZ + 0.3, DZ + 3.1)
            hull('siano', [(x + a, b, DZ + 0.35) for a in (-1.35, 1.35) for b in (-1.7, 2.0)] + [(x + a, b, DZ + 0.95) for a in (-0.9, 0.9) for b in (-1.4, 0.9)])
            hull('siano', [(x + a, b, DZ - 0.1) for a in (-1.1, 1.1) for b in (1.9, 3.5)] + [(x, 2.0, DZ + 0.55)])
            cyl('metal', (x + 1.2, 3.1, DZ - 0.05), 0.42, 0.45, 7, 0.55)
        hull('dach', [(x, y, z + d) for x in (-L / 2 - 0.7, L / 2 + 0.7) for (y, z) in ((-2.9, DZ + 3.2), (2.9, DZ + 4.5)) for d in (0, 0.35)])
        rr = random.Random(17)
        for k in range(5):
            xa, xb = -L / 2 - 0.6 + (L + 1.2) * k / 5, -L / 2 - 0.6 + (L + 1.2) * (k + 1) / 5
            y1 = 2.8 - rr.uniform(0.0, 0.5)
            a = rr.uniform(0.8, 1.15)
            hull('snieg', [(x, y, DZ + 3.2 + 0.3 + (y + 2.9) * 0.224 + d) for x in (xa, xb) for (y, d) in
                           ((-2.8, 0), (y1, 0), (-2.4, a), (y1 - 0.5, a), (y1 + 0.05, a * 0.5))])
        icicles((-L / 2, 2.85, 0), (L / 2, 2.85, 0), DZ + 4.55, 41, 1.0, 1.2)
        # end walls' snow and the picket line along the yard
        for s in (-1, 1):
            drift((s * (L / 2 + 0.9), -0.6, DZ), 1.3, 2.2, 1.3, 520 + s)
        hang = [(-L / 2 + 0.2, 5.0), (L / 2 - 0.2, 5.0)]
        for (x, y) in hang:
            log('log2', (x, y, DZ - 0.4), (x, y, DZ + 1.8), 0.27, 5)
        rope((hang[0][0], 5.0, DZ + 1.5), (hang[1][0], 5.0, DZ + 1.5), 0.55, 0.12, 'metal')
        for k in range(3):      # a harness hung on the front posts
            x = -L / 2 + (k + 1) * w
            hull('futro4', [(x + a, 2.3, DZ + z) for (a, z) in ((-0.35, 3.0), (0.35, 3.0), (-0.45, 1.9), (0.45, 1.9), (0, 1.5))] + [(x, 2.15, DZ + 3.2), (x, 2.45, DZ + 2.4)])


def sled(c, rz, z=DZ, load=True, line=True):
    """A working dog sled 8 long: bent ash runners, stanchions, a slatted bed, the handle bow, bales under lashings."""
    with local((c[0], c[1], z), rz):
        L = 8.0
        for s in (-1, 1):
            y = s * 1.15
            run = [(-L / 2 - 1.0, 0.1), (L / 2 - 1.4, 0.1), (L / 2 - 0.5, 0.45), (L / 2, 1.1), (L / 2 - 0.35, 1.7)]
            for (a, b_) in zip(run, run[1:]):
                beam('belki', (a[0], y, a[1]), (b_[0], y, b_[1]), 0.24, 0.24)
            beam('deski', (-L / 2 + 0.4, y, 1.15), (L / 2 - 0.3, y, 1.65), 0.2)
            for x in (-3.2, -1.2, 0.9, 2.6):
                beam('deski', (x, y, 0.1), (x, y, 1.45), 0.2)
            beam('deski', (-L / 2 + 0.2, y, 0.1), (-L / 2 - 0.6, y, 3.4), 0.24)
        beam('deski', (-L / 2 - 0.6, -1.3, 3.4), (-L / 2 - 0.6, 1.3, 3.4), 0.26)
        beam('deski', (L / 2 - 0.3, -1.3, 1.6), (L / 2 - 0.3, 1.3, 1.6), 0.24)
        for k in range(6):
            x = -3.3 + k * 1.1
            boxr('deski', x, x + 0.9, -1.25, 1.25, 1.0, 1.2)
        if load:
            for (x, y, zz, m, s) in ((-2.5, 0, 1.15, 'futro', 1.45), (-0.4, 0.1, 1.15, 'futro3', 1.35), (1.6, 0, 1.15, 'futro2', 1.3),
                                     (-1.5, -0.1, 2.25, 'futro4', 1.2)):
                bale(x, y, zz, m, s)
        if line:        # the gang line laid out ahead in the snow
            trail_line = [(L / 2 - 0.3, 0, 1.5), (L / 2 + 1.4, 0, 0.05), (L / 2 + 6.4, 0.3, 0.05)]
            for a, b_ in zip(trail_line, trail_line[1:]):
                rod('lina', a, b_, 0.13)
            for k in range(3):
                x = L / 2 + 2.0 + k * 1.8
                for s in (-1, 1):
                    rod('lina', (x, 0.05 * k, 0.05), (x + 1.3, s * 1.1, 0.03), 0.11)


def sled_leaning(c):
    """An empty sled stood up on its handle against a wall."""
    with local(c):
        for s in (-1, 1):
            beam('belki', (s * 0.9, 1.5, -0.1), (s * 0.9, 0.12, 5.6), 0.2, 0.22)
            beam('belki', (s * 0.9, 0.12, 5.6), (s * 0.9, 0.75, 6.4), 0.2, 0.22)
        for k in range(5):
            t = 0.12 + k * 0.17
            beam('deski', (-1.0, 1.5 - 1.38 * t, -0.1 + 5.7 * t), (1.0, 1.5 - 1.38 * t, -0.1 + 5.7 * t), 0.16, 0.5)


def wagon_stop(c, rz):
    """The outposts' wagon stop: a board with the wheel between two posts under a little roof, a bench, a hitching rail."""
    with local(c, rz):
        for s in (-1, 1):
            log('log2', (s * 2.3, 0, DZ - 0.4), (s * 2.3, 0, DZ + 8.45), 0.42, 6, 0.36)
            drift((s * 2.3, 0, DZ), 1.2, 1.1, 0.7, 40 + s)
        boxr('deski', -2.1, 2.1, -0.18, 0.18, DZ + 3.2, DZ + 6.9)
        for z in (3.2, 6.9):
            boxr('belki', -2.3, 2.3, -0.26, 0.26, DZ + z - 0.2, DZ + z + 0.2)
        wheel_emblem((0, 0, DZ + 5.05), 1.4, 0.74)
        for s in (-1, 1):
            hull('dach', [(x, s * y, DZ + z) for x in (-3.1, 3.1) for (y, z) in ((0, 8.4), (0, 8.75), (1.5, 7.2), (1.5, 7.5))])
            hull('snieg', [(x, s * y, DZ + z) for x in (-3.0, 3.0) for (y, z) in ((0, 8.7), (0, 9.4), (1.3, 7.6), (1.15, 8.2))])
        lantern((3.35, 0.0, DZ + 4.1), 0.85, 220, 18)
        log('log2', (3.35, 0, DZ - 0.4), (3.35, 0, DZ + 3.5), 0.3, 6)
        for x in (-8.0, -4.2):
            log('log2', (x, 1.0, DZ - 0.3), (x, 1.0, DZ + 2.7), 0.28, 5)
        log('log', (-8.6, 1.0, DZ + 2.4), (-3.6, 1.0, DZ + 2.4), 0.26, 5)
        hull('snieg', [(x, y, DZ + 2.6) for x in (-8.5, -3.7) for y in (0.8, 1.2)] + [(-6.2, 1.0, DZ + 2.95)])
        with local((6.6, 0, 0), 0):
            boxr('deski', -1.8, 1.8, -0.6, 0.6, DZ + 1.5, DZ + 1.8)
            hull('snieg', [(x, y, DZ + 1.78) for x in (-1.7, 1.0) for y in (-0.5, 0.5)] + [(-0.6, 0, DZ + 2.15)])
            for x in (-1.4, 1.4):
                cyl('log2', (x, 0, DZ - 0.1), 0.45, 1.65, 6)
    SPOTS.append(('wagon', c[0], c[1], rz))


def notice_board(c, rz):
    with local(c, rz):
        for x in (-2.4, 2.4):
            log('log2', (x, 0, DZ - 0.3), (x, 0, DZ + 6.2), 0.32, 6)
        boxr('deski', -2.2, 2.2, -0.15, 0.15, DZ + 2.0, DZ + 5.2)
        boxr('belki', -2.4, 2.4, -0.2, 0.2, DZ + 1.8, DZ + 2.05)
        hull('dach', [(x, y, z) for x in (-3.0, 3.0) for (y, z) in ((-1.4, DZ + 5.5), (0.0, DZ + 6.6), (-1.4, DZ + 5.8), (0.0, DZ + 6.9),
                                                                    (1.4, DZ + 5.5), (1.4, DZ + 5.8))])
        hull('snieg', [(x, y, z) for x in (-2.9, 2.9) for (y, z) in ((-1.3, DZ + 5.8), (1.3, DZ + 5.8), (0.0, DZ + 7.5), (-1.1, DZ + 6.4),
                                                                    (1.1, DZ + 6.4))])
        rr = random.Random(61)
        for (x, z, w, h) in ((-1.4, 4.1, 1.0, 1.3), (-0.1, 4.3, 1.1, 0.9), (1.2, 4.0, 0.9, 1.2), (-0.8, 2.8, 1.2, 0.8), (0.9, 2.7, 1.0, 0.9)):
            for f in (-1, 1):
                box('papier', (x * -f, f * 0.2, DZ + z), (w, 0.14, h), (0, rr.uniform(-0.08, 0.08), 0))
        for f in (-1, 1):       # the warning: a giant's footprint drawn on the middle sheet
            box('papier', (0, f * 0.27, DZ + 3.75), (1.7, 0.12, 2.3))
            with local((0, f * 0.35, DZ + 3.65), 0 if f > 0 else math.pi):
                quad('drzwi', [(x * 0.5, 0, z * 0.5) for x, z in ((-0.45, -1.7), (0.45, -1.7), (0.7, -0.4), (0.95, 0.7), (-0.8, 0.9), (-0.65, -0.4))], (0, 1, 0))
                for (x, z, r) in ((0.78, 1.25, 0.26), (0.2, 1.55, 0.23), (-0.35, 1.55, 0.2), (-0.82, 1.35, 0.18)):
                    quad('drzwi', [((x + r * math.cos(a)) * 0.5, 0, (z + r * 1.3 * math.sin(a)) * 0.5) for a in (0.3, 1.87, 3.44, 5.01)], (0, 1, 0))
    SPOTS.append(('notice_board', c[0], c[1], rz))


def lookout(c, rz):
    """Timber lookout on the shore: four splayed legs, one slanting brace a storey, deck at +12, rail, roof, ladder."""
    with local(c, rz):
        zt = DZ + 12.0
        for sx in (-1, 1):
            for sy in (-1, 1):
                log('log2', (sx * 2.6, sy * 2.6, DZ - 0.4), (sx * 1.9, sy * 1.9, zt + 4.0), 0.38, 6, 0.3)
        for i, (z0, z1) in enumerate(((DZ + 0.8, DZ + 4.6), (DZ + 4.6, DZ + 8.4), (DZ + 8.4, zt - 0.4))):
            r0, r1 = 2.6 - 0.7 * (z0 - DZ) / 16.0, 2.6 - 0.7 * (z1 - DZ) / 16.0
            f = 1 if i % 2 else -1
            beam('belki', (-f * r0, r0, z0), (f * r1, r1, z1), 0.26)
            beam('belki', (r0, f * r0, z0), (r1, -f * r1, z1), 0.26)
            beam('belki', (-r0, -f * r0, z0), (-r1, f * r1, z1), 0.26)
        boxr('belki', -3.0, 3.0, -3.0, 3.0, zt - 0.5, zt)
        for k in range(8):
            x = -3.2 + k * 0.8
            boxr(('deski', 'stare')[k % 2], x + 0.03, x + 0.77, -3.2, 3.2, zt - 0.05, zt + 0.3)
        for s in (-1, 1):
            for z in (0.95, 1.6):
                beam('belki', (-3.1, s * 3.1, zt + z), (3.1, s * 3.1, zt + z), 0.24)
                beam('belki', (s * 3.1, -3.1, zt + z), (s * 3.1, 3.1, zt + z), 0.24)
            for t in (-1, 1):
                log('belki', (s * 3.1, t * 3.1, zt - 0.1), (s * 3.1, t * 3.1, zt + 1.7), 0.17, 5)
            hull('snieg', [(x, y, zt + 0.28) for x in (-3.1, 3.1) for y in (s * 2.6, s * 3.1)] + [(0, s * 2.95, zt + 0.7)])
        zr = zt + 4.0
        hull('dach', [(sx * 3.4, sy * 3.4, zr - 0.3) for sx in (-1, 1) for sy in (-1, 1)] +
             [(sx * 3.4, sy * 3.4, zr) for sx in (-1, 1) for sy in (-1, 1)] + [(0, 0, zr + 3.2)])
        hull('snieg', [(sx * 3.0, sy * 3.0, zr + 0.2) for sx in (-1, 1) for sy in (-1, 1)] + [(0, 0, zr + 3.9)] +
             [(sx * 2.4, sy * 2.4, zr + 1.55) for sx in (-1, 1) for sy in (-1, 1)])
        for s in (-1, 1):
            icicles((-3.2, s * 3.3, 0), (3.2, s * 3.3, 0), zr - 0.15, 700 + s, 1.5, 1.3)
        beam('belki', (0, 0, zr + 3.4), (0, 0, zr + 7.0), 0.18)
        prism('czerwien', [(0, 0), (2.6, -0.45), (1.8, -0.85), (2.4, -1.35), (0, -1.5)], 0.08, mtx((0.05, 0, zr + 6.9), (0, 0, 0.5)))
        for s in (-1, 1):
            beam('deski', (s * 0.7, -4.6, DZ), (s * 0.7, -3.1, zt + 1.6), 0.2, 0.25)
        for k in range(13):
            t = (k + 0.5) / 14
            y = -4.6 + 1.5 * t
            beam('belki', (-0.7, y, DZ + t * (zt + 1.6 - DZ)), (0.7, y, DZ + t * (zt + 1.6 - DZ)), 0.14)
        lantern((2.3, 2.3, zt + 2.4), 0.9, 320, 22)
        beam('metal', (2.3, 2.3, zt + 3.2), (2.3, 2.3, zt + 4.1), 0.1)
        drift((0, 0, DZ), 3.6, 3.6, 0.7, 711)
    SPOTS.append(('lookout_top', c[0], c[1], rz))


def fish(m, c, s=1.0, rz=0.0):
    """A whole fish hung by the tail, head down (local XZ plane)."""
    with local(c, rz, s):
        hull(m, [(0, 0, 0.0), (0.3, 0.0, -0.75), (-0.3, 0, -0.75), (0, 0.14, -0.8), (0, -0.14, -0.8), (0.2, 0, -1.5), (-0.2, 0, -1.5), (0, 0, -1.95)])
        prism(m, [(0, -0.15), (0.32, 0.35), (0, 0.2), (-0.32, 0.35)], 0.09)


def fish_rack(c, rz):
    """Stockfish: two tiers of split fish on a long rack with a snowy ridge."""
    with local(c, rz):
        L = 9.0
        for x in (-L / 2, L / 2):
            for s in (-1, 1):
                log('log2', (x, s * 1.7, DZ - 0.3), (x, s * 0.1, DZ + 6.0), 0.24, 5)
        log('log', (-L / 2 - 0.7, 0, DZ + 5.7), (L / 2 + 0.7, 0, DZ + 5.7), 0.3, 6)
        hull('snieg', [(x, y, DZ + 5.9) for x in (-L / 2 - 0.6, L / 2 + 0.6) for y in (-0.28, 0.28)] + [(x, 0, DZ + 6.35) for x in (-2.5, 3)])
        for s in (-1, 1):
            log('log3', (-L / 2 - 0.4, s * 1.0, DZ + 3.2), (L / 2 + 0.4, s * 1.0, DZ + 3.2), 0.17, 5)
        for k in range(10):
            x = -L / 2 + 0.65 + k * 0.86
            fish('ryba' if k % 3 else 'ryba2', (x, 0, DZ + 5.35), 1.0 + 0.1 * (k % 2), 0.15 if k % 2 else -0.2)
        for k in range(8):
            x = -L / 2 + 1.0 + k * 1.0
            fish('ryba2' if k % 3 else 'ryba', (x, 1.0, DZ + 2.9), 0.95, 0.1)


def shore_steps(x, y):
    """Broad log steps from the land (z DZ) down the bank onto the ice (z 0), with posts and a rope rail."""
    for k in range(4):
        z, yk = DZ + 0.1 - k * 0.5, y + k * 1.75
        log(('log', 'log2')[k % 2], (x - 3.2, yk, z - 0.3), (x + 3.2, yk, z - 0.3), 0.45, 6)
        boxr('snieg2', x - 3.0, x + 3.0, yk - 1.6, yk + 0.1, z - 2.2, z + 0.06)
    for s in (-1, 1):
        for k in (0, 3):
            log('log2', (x + s * 3.6, y + k * 1.75, DZ - k * 0.5 - 1.2), (x + s * 3.6, y + k * 1.75, DZ - k * 0.5 + 2.6), 0.27, 5)
        rope((x + s * 3.6, y, DZ + 2.3), (x + s * 3.6, y + 5.25, DZ + 0.8), 0.3, 0.14)


def pine(x, y, s, seed, z=DZ):
    """An old spruce: drooping star-shaped boughs, each carrying its own snow, the crown a little off the plumb."""
    rr = random.Random(seed)
    cyl('kora', (x, y, z - 0.8), 0.62 * s, 3.2 * s, 6, 0.45 * s)
    lx, ly = rr.uniform(-0.05, 0.05), rr.uniform(-0.05, 0.05)
    tiers = ((3.9, 2.0, 4.0), (3.1, 4.6, 3.8), (2.2, 7.1, 3.5), (1.25, 9.5, 3.3))
    n = 6
    for i, (rad, zz, hh) in enumerate(tiers):
        cx, cy, cz = x + lx * zz * s, y + ly * zz * s, z + zz * s
        a0 = rr.uniform(0, 1)
        m = 'sosna' if (i + seed) % 2 else 'sosna2'
        for part in range(2):
            b = bmesh.new()
            ring = []
            for k in range(n * 2):
                a = a0 + math.pi * k / n
                q = rad * (rr.uniform(0.92, 1.1) if k % 2 == 0 else 0.66)
                dz = -0.75 if k % 2 == 0 else 0.0
                if part:
                    q *= 0.74 if k % 2 == 0 else 0.62
                    dz = dz * 0.6 + hh * 0.36
                ring.append(b.verts.new((cx + q * s * math.cos(a), cy + q * s * math.sin(a), cz + dz * s)))
            top = b.verts.new((cx, cy, cz + (hh + (0.42 if part else 0.0)) * s))
            for k in range(n * 2):
                b.faces.new((ring[k], ring[(k + 1) % (n * 2)], top))
            if not part:
                low = b.verts.new((cx, cy, cz + 0.5 * s))
                for k in range(n):
                    b.faces.new((ring[(2 * k + 1) % (2 * n)], ring[2 * k], low))
                    b.faces.new((ring[(2 * k + 2) % (2 * n)], ring[2 * k + 1], low))
            bmesh.ops.transform(b, matrix=X(), verts=b.verts)
            merge(b, 'snieg' if part else m)


PINES = ((-58, -50, 1.6), (-46, -54, 1.9), (-21, -55, 1.8), (-7, -53, 1.45), (24, -55, 1.4), (55, -26, 1.5),
         (57, -50, 1.7), (-62, -24, 1.7), (54, -39, 1.25), (57, -8, 1.1))


def camp():
    global G
    G = 'oboz'
    campfire(1.0, -10.6)
    kennels((18.6, -15.6), 0.0)
    with local((-14.0, -28.0, 0), 0):
        with local((9.0, 13.6, 0)):     # the chopping block by the firewood, before the lean-to
            cyl('log2', (0, 0, DZ - 0.1), 1.0, 1.6, 7)
            disc('czolo', (0, 0, DZ + 1.52), 0.9, 7, (0, 0, 1))
            beam('deski', (0.2, 0, DZ + 1.75), (-1.3, 0.2, DZ + 3.2), 0.16, 0.2)
            hull('metal', [(0.25 + a, y, DZ + z) for y in (-0.12, 0.12) for (a, z) in ((-0.25, 1.4), (0.25, 1.45), (-0.3, 2.1), (0.15, 2.2))])
            for k in range(5):
                a = k * 1.3 + 0.4
                q = (1.9 * math.cos(a), 1.4 * math.sin(a))
                log('log3', (q[0], q[1], DZ + 0.2), (q[0] + 1.1 * math.cos(a * 2), q[1] + 1.1 * math.sin(a * 2), DZ + 0.2), 0.3, 5)
    # barrels and crates by the wing
    for (x, y, m) in ((-31.0, -18.4, 'log2'), (-32.8, -17.0, 'log')):
        cyl(m, (x, y, DZ - 0.05), 0.95, 2.6, 8, 0.9)
        for z in (0.4, 2.0):
            cyl('metal', (x, y, DZ + z), 0.99, 0.18, 8)
        cyl('snieg', (x, y, DZ + 2.5), 0.85, 0.35, 8, 0.6)
    boxr('deski', -30.0, -27.6, -16.6, -14.6, DZ - 0.05, DZ + 1.8)
    for x in (-29.8, -27.8):
        boxr('belki', x - 0.14, x + 0.14, -16.7, -14.5, DZ - 0.1, DZ + 1.86)
    hull('snieg', [(-28.8 + a, -15.6 + b, DZ + 1.75) for a in (-1.1, 1.1) for b in (-0.9, 0.9)] + [(-28.7, -15.6, DZ + 2.25)])
    wagon_stop((40.0, -42.0), -0.75)
    notice_board((14.0, -34.5), -2.9)
    for (x, y) in ((8.0, -23.5), (-26.5, -9.0), (17.0, -44.0), (31.5, -20.5)):
        lamp_post(x, y)
    shore_steps(-15.0, -5.0)
    sled((26.0, -6.6), 0.12, line=False)
    G = 'brama'
    antler_arch((-15.0, -6.6, 0))
    G = 'futra'
    fur_yard((-41.5, -13.2), 0.12)
    G = 'wieza'
    lookout((-53.0, -9.0), 0.0)
    G = 'oboz'
    fish_rack((12.5, -5.6), 0.0)
    # beaten paths: the lake steps to the door and the fire, on to the fur yard, the kennels, the cabins and the road's lane
    z = DZ
    G = 'sciezki'
    trail([(-15.2, -5.4, z), (-15.6, -9.0, z), (-16.0, -12.6, z)], 6.4, seed=1)
    trail([(-13.6, -9.0, z), (-10.0, -9.8, z), (-6.0, -10.4, z)], 4.4, seed=2)
    trail([(-17.6, -10.2, z), (-24.0, -11.8, z), (-31.0, -10.6, z), (-38.0, -8.2, z)], 3.6, seed=3)
    trail([(7.6, -12.2, z), (9.2, -18.0, z), (9.4, -24.0, z), (9.6, -32.0, z), (10.2, -40.0, z), (12.0, -46.0, z)], 4.6, seed=4)
    trail([(8.6, -9.0, z), (15.0, -8.9, z), (23.0, -9.1, z), (31.0, -11.0, z), (35.6, -13.4, z)], 2.8, seed=5)
    trail([(9.8, -25.0, z), (14.0, -23.0, z), (19.4, -23.6, z)], 3.2, seed=6)
    trail([(10.4, -40.0, z), (18.0, -40.6, z), (27.0, -40.0, z), (36.0, -38.6, z)], 4.0, seed=7)
    trail([(8.0, -37.4, z), (2.0, -40.4, z), (-6.0, -40.6, z)], 3.2, seed=8)
    G = 'sosny'
    rr = random.Random(9)
    for k, (x, y, s) in enumerate(PINES):
        pine(x, y, s, k)
    # rocks and snow banks along the shore line
    for k, (x, y, s) in enumerate(((-30, -2.6, 2.2), (-25.6, -1.8, 1.4), (4.5, -1.6, 1.9), (35, -2.0, 2.6), (-46, -2.0, 2.0), (47, -2.2, 2.0),
                                   (18.5, -1.8, 1.6))):
        rock('kamien' if k % 2 else 'k_dark', (x, y, 0.5), (s, s * 0.8, s * 0.8), 800 + k)
        rock('snieg', (x, y, 0.5 + s * 0.42), (s * 0.85, s * 0.68, s * 0.45), 820 + k, 12, flat=0.2)


# ================================================================ on the ice
def ice_hut(cy, rz=0.0, seed=1):
    """A fishing hut on runners, open to the hole (local +Y), lit from inside by its lantern and stove."""
    W, D, H = 6.4, 5.4, 6.2
    with local((0, cy, 0), rz):
        for s in (-1, 1):
            hull('belki', [(s * 2.6 + a, y, z) for a in (-0.2, 0.2) for (y, z) in ((-3.6, 0.0), (3.6, 0.0), (-3.6, 0.45), (3.6, 0.45), (4.4, 0.75), (4.4, 0.45))])
        boxr('deski', -W / 2, W / 2, -D / 2, D / 2, 0.4, 0.62)
        for k in range(4):      # plank walls
            m = ('deski', 'stare')[k % 2]
            y0 = -D / 2 + k * D / 4
            for s in (-1, 1):
                boxr(m, s * W / 2 - 0.13, s * W / 2 + 0.13, y0 + 0.02, y0 + D / 4 - 0.02, 0.4, H)
            x0 = -W / 2 + k * W / 4
            boxr(m, x0 + 0.02, x0 + W / 4 - 0.02, -D / 2 - 0.13, -D / 2 + 0.13, 0.4, H)
        for s in (-1, 1):
            boxr('stare', s * (W / 2 - 0.55) - 0.55, s * (W / 2 - 0.55) + 0.55, D / 2 - 0.13, D / 2 + 0.13, 0.4, H)
            boxr('belki', s * (W / 2 + 0.05) - 0.22, s * (W / 2 + 0.05) + 0.22, D / 2 - 0.25, D / 2 + 0.25, 0.4, H + 0.1)
            boxr('okno', s * (W / 2 + 0.16) - 0.06, s * (W / 2 + 0.16) + 0.06, -0.8, 0.8, 3.0, 4.4)
            for yy in (-0.9, 0.0, 0.9):
                boxr('belki', s * (W / 2 + 0.2) - 0.1, s * (W / 2 + 0.2) + 0.1, yy - 0.1, yy + 0.1, 2.85, 4.55)
        boxr('belki', -W / 2, W / 2, D / 2 - 0.2, D / 2 + 0.2, H - 0.35, H + 0.15)
        with local((0, 0, 0), math.pi / 2):
            zr, sl = gable_roof(D, W, H, 3.0, 0.8, 0.9, seed, 0.75, (False, True), 0.0)
            for s in (-1, 1):
                prism('deski', [(-W / 2, 0), (W / 2, 0), (0, 2.9)], 0.24, mtx((s * D / 2, 0, H), (0, 0, math.pi / 2)))
        antlers((0, D / 2 + 0.2, H + 0.85), 0, 0.42)
        boxr('czolo', -W / 2 + 0.12, W / 2 - 0.12, -D / 2 + 0.12, -D / 2 + 0.24, 0.6, H)
        for s in (-1, 1):
            boxr('czolo', s * (W / 2 - 0.2) - 0.07, s * (W / 2 - 0.2) + 0.07, -D / 2 + 0.2, D / 2 - 0.2, 0.6, H)
            boxr('okno', s * (W / 2 - 0.27) - 0.04, s * (W / 2 - 0.27) + 0.04, -0.8, 0.8, 3.0, 4.4)
        boxr('okno', -1.9, 0.7, -D / 2 + 0.2, -D / 2 + 0.3, 3.2, 4.6)
        for x in (-1.9, -0.6, 0.7):
            boxr('belki', x - 0.1, x + 0.1, -D / 2 + 0.2, -D / 2 + 0.42, 3.1, 4.7)
        # inside: a bench with furs along the back, the stove with its pipe, a lantern from the ridge
        boxr('deski', -W / 2 + 0.2, W / 2 - 1.8, -D / 2 + 0.2, -D / 2 + 1.5, 1.7, 2.0)
        for x in (-2.6, 0.8):
            boxr('belki', x - 0.15, x + 0.15, -D / 2 + 0.3, -D / 2 + 1.4, 0.6, 1.75)
        hull('futro3', [(x, y, 1.95) for x in (-2.4, 0.2) for y in (-D / 2 + 0.15, -D / 2 + 1.6)] + [(x, -D / 2 + 0.8, 2.35) for x in (-2.0, -0.2)])
        boxr('metal', 1.55, 2.85, -D / 2 + 0.35, -D / 2 + 1.65, 0.6, 2.2)
        boxr('zar', 1.8, 2.6, -D / 2 + 1.6, -D / 2 + 1.7, 1.0, 1.7)
        cyl('metal', (2.2, -D / 2 + 1.0, 2.1), 0.24, 7.4, 7)
        cyl('metal', (2.2, -D / 2 + 1.0, 9.3), 0.45, 0.35, 7, 0.1)
        SMOKE.append(tuple(P((2.2, -D / 2 + 1.0, 9.9))))
        beam('metal', (0, 0.4, 5.9), (0, 0.4, H + 3.0), 0.08)
        lantern((0, 0.4, 5.3), 0.6, 500, 14)
        for s in (-1, 1):
            drift((s * (W / 2 + 0.5), -0.4, 0), 1.0, 2.6, 0.8, seed + s + 3)
        drift((0, -D / 2 - 0.6, 0), 3.0, 1.1, 1.0, seed + 9)


def ice_hole(c, rz, seed, tent=None):
    """Ice-fishing hole: dark water disc, broken rim, snow ring, stool, rod, tip-up flag, bucket; a hut, a tent or a screen."""
    rr = random.Random(seed)
    with local(c, rz):
        trod_disc(0, -1.4, 5.2, 12, seed + 5, 'snieg2', -0.02)
        cyl('woda', (0, 0, -0.3), 1.3, 0.52, 10)
        for k in range(9):
            a = 2 * math.pi * k / 9 + rr.uniform(-0.1, 0.1)
            hull('lod' if k % 3 else 'lod2', [(q * math.cos(a + da), q * math.sin(a + da), -0.1) for da in (-0.37, 0.37) for q in (1.32, 2.0)]
                 + [(1.55 * math.cos(a), 1.55 * math.sin(a), rr.uniform(0.42, 0.7))])
        sy = -2.6       # three-legged stool facing the hole
        cyl('deski', (0, sy, 1.5), 0.72, 0.3, 7)
        for k in range(3):
            a = 2 * math.pi * k / 3 + 0.5
            beam('belki', (0.55 * math.cos(a), sy + 0.55 * math.sin(a), 0), (0.25 * math.cos(a), sy + 0.25 * math.sin(a), 1.6), 0.17)
        # short ice rod on a forked stick, line into the water; the tip-up flag
        beam('belki', (1.0, -1.7, 0), (1.0, -1.7, 1.0), 0.16)
        beam('deski', (1.0, -2.5, 0.8), (0.35, 0.0, 1.6), 0.13)
        rod('lina', (0.35, 0.0, 1.6), (0.35, 0.0, 0.1), 0.035)
        beam('belki', (-1.9, 1.2, -0.1), (-1.6, 1.0, 3.2), 0.13)
        prism('czerwien', [(0, 0), (1.1, -0.3), (0, -0.75)], 0.08, mtx((-1.6, 1.0, 3.15), (0, 0, 0.6)))
        # bucket with the catch, two fish on the snow
        cyl('stare', (-1.9, -2.6, 0), 0.6, 1.0, 8, 0.74)
        cyl('metal', (-1.9, -2.6, 0.7), 0.76, 0.14, 8)
        for k in range(2):
            ell('ryba' if k else 'ryba2', (-2.0 + k * 0.3, -2.6, 1.05), (0.7, 0.18, 0.18), 6, 3, (0, 0.35 - k * 0.7, 0.5 + k))
            ell('ryba2' if k else 'ryba', (-3.2 + k * 0.5, -1.2 + k * 0.4, 0.22), (0.75, 0.24, 0.16), 6, 3, (0, 0, 0.4 + k * 0.5))
        if tent == 'hut':
            if c[0] > 0:
                ice_hut(-8.2, 0.0, seed)
        elif tent == 'screen':
            pts = [(-3.0, -4.6), (-1.1, -5.7), (1.1, -5.7), (3.0, -4.6)]
            for (x, y) in pts:
                log('belki', (x, y, -0.2), (x * 1.03, y - 0.4, 5.0), 0.15, 5)
            for i in range(3):
                (xa, ya), (xb, yb) = pts[i], pts[i + 1]
                hull(('skora', 'plotno', 'skora')[i], [(xa, ya, 0.1), (xb, yb, 0.1), (xa * 1.02, ya - 0.35, 4.4), (xb * 1.02, yb - 0.35, 4.4),
                                                       (xa, ya - 0.18, 0.1), (xb, yb - 0.18, 0.1)])
            drift((0, -6.6, 0), 3.4, 1.2, 1.0, seed + 1)
            log('log2', (2.4, -3.6, -0.2), (2.4, -3.6, 1.7), 0.3, 6)
            lantern((2.4, -3.6, 2.3), 0.8, 240, 14)
        elif tent == 'cone':
            # the hide tent behind the hole, open towards it, its poles spreading at the top
            tx, ty, R, Ht = 0.0, -7.2, 4.0, 7.6
            n = 8
            for i in range(n):
                a0, a1 = 2 * math.pi * i / n, 2 * math.pi * (i + 1) / n
                if i in (1, 2):     # the doorway faces +Y (the hole)
                    continue
                lowz = 0.0
                hull(('skora', 'plotno')[i % 2], [(tx + R * math.cos(a), ty + R * math.sin(a), lowz) for a in (a0, a1)] +
                     [(tx + R * 0.93 * math.cos(a), ty + R * 0.93 * math.sin(a), lowz) for a in (a0, a1)] +
                     [(tx + 0.42 * math.cos(a), ty + 0.42 * math.sin(a), Ht) for a in (a0, a1)])
                hull('snieg', [(tx + q * math.cos(a), ty + q * math.sin(a), z) for a in (a0, a1) for (q, z) in
                               ((R + 0.9, -0.1), (R - 0.25, -0.1), (R - 0.05, 0.75))])
            for i in range(n):
                a = 2 * math.pi * i / n
                top = 0.75 + 0.2 * (i % 3)
                log('belki', (tx + R * 1.03 * math.cos(a), ty + R * 1.03 * math.sin(a), -0.1),
                    (tx + 0.5 * math.cos(a), ty + 0.5 * math.sin(a), Ht + 0.1), 0.14, 4)
                log('belki', (tx + 0.5 * math.cos(a), ty + 0.5 * math.sin(a), Ht), (tx + top * math.cos(a), ty + top * math.sin(a), Ht + 1.2 + 0.3 * (i % 2)), 0.12, 4)
            cyl('lina', (tx, ty, Ht - 0.35), 0.72, 0.5, 8, 0.66)
            cyl('siano', (tx, ty, -0.1), R * 0.9, 0.32, 8)
            for k in range(5):
                a = 1.257 * k
                rock('k_dark', (tx + 0.85 * math.cos(a), ty + 0.2 + 0.85 * math.sin(a), 0.3), (0.4, 0.35, 0.35), 90 + k)
            cyl('zar', (tx, ty + 0.2, 0.15), 0.75, 0.3, 6)
            cyl('plomien', (tx, ty + 0.2, 0.4), 0.5, 1.5, 5, 0.0)
            LIGHTS.append((tuple(P((tx, ty + 0.6, 2.2))), 520, 14, (1.0, 0.55, 0.25)))
            for s in (-1, 1):
                hull('futro' if s > 0 else 'futro3', [(s * 2.2 + dx, ty - 0.9 + dy, z) for dx in (-0.8, 0.8) for dy in (-1.2, 1.2) for z in (0.15,)] +
                     [(s * 2.2 + dx, ty - 0.9 + dy, 0.55) for dx in (-0.55, 0.55) for dy in (-0.9, 0.9)])
    SPOTS.append(('ice_hole', c[0] + 2.6 * math.sin(rz), c[1] + (-2.6) * math.cos(rz), rz))


def frozen_boat(c, rz):
    """A rowing boat the ice caught in the autumn, half full of snow, floes heaved up round the hull."""
    with local((c[0], c[1], -0.35), rz, rx=0.06, ry=-0.16):
        L, B = 10.0, 3.8
        st = [(-L / 2, 0.75, 0.0, 1.5), (-L / 2 + 1.6, 1.5, -0.7, 1.15), (0.2, B / 2, -0.9, 1.0), (L / 2 - 2.0, 1.35, -0.6, 1.25), (L / 2, 0.14, 0.3, 1.95)]
        for (a, b_) in zip(st, st[1:]):
            hull('belki', [(s * w * k, y, z) for (y, w, zb, zt) in (a, b_) for s in (-1, 1) for (k, z) in ((1, zt), (0.6, zb))])
            for s in (-1, 1):
                beam('deski', (s * (a[1] + 0.03), a[0], a[3] + 0.05), (s * (b_[1] + 0.03), b_[0], b_[3] + 0.05), 0.24, 0.34)
        hull('snieg', [(s * 1.5, y, 1.0) for s in (-1, 1) for y in (-2.6, 2.0)] + [(0, -3.8, 1.2), (0, 3.6, 1.3), (0.2, -1.4, 1.75), (-0.2, 1.2, 1.7)])
        for y in (-2.2, 1.0):
            beam('deski', (-1.75, y, 1.25), (1.75, y, 1.25), 0.24, 0.8)
        beam('deski', (-0.9, -3.6, 1.6), (0.8, 3.4, 1.75), 0.18, 0.26)
        hull('deski', [(0.7 + a, 3.2 + b, 1.75 + z) for a in (-0.3, 0.3) for b in (0, 1.6) for z in (-0.07, 0.07)])
    rr = random.Random(91)
    for k in range(9):
        a = 2 * math.pi * k / 9 + rr.uniform(-0.15, 0.15)
        ex, ey = 2.3 * math.cos(a), 5.0 * math.sin(a)
        px, py = c[0] + math.cos(rz) * ex - math.sin(rz) * ey, c[1] + math.sin(rz) * ex + math.cos(rz) * ey
        slab(px, py, rr, 1.0, 1.3)
    drift((c[0] + 3.5, c[1] - 1.0, 0), 3.4, 1.8, 0.7, 92, rz)


def slab(x, y, rr, w, h):
    """One tilted plate of ice, its foot under the ice."""
    a, t = rr.uniform(0, 6.28), rr.uniform(0.3, 0.75)
    w *= rr.uniform(0.8, 1.4)
    pts = [(-w, 0), (w * 0.8, 0), (w, h * 0.7), (w * 0.2, h * rr.uniform(1.0, 1.4)), (-w * 0.8, h * 0.8)]
    prism(rr.choice(('lod', 'lod', 'lod2')), pts, rr.uniform(0.3, 0.5), mtx((x, y, -0.35), (t, 0, a)))


def crack(p0, ang, length, seed, w=0.34, branch=True):
    rr = random.Random(seed)
    x, y = p0
    a = ang
    done = 0.0
    while done < length:
        seg = rr.uniform(2.2, 3.8)
        a += rr.uniform(-0.55, 0.55)
        nx, ny = x + seg * math.cos(a), y + seg * math.sin(a)
        ww = w * (1 - 0.6 * done / length)
        o = Vector((y - ny, nx - x, 0)).normalized() * ww * 0.7
        b = bm('rysa')
        e = [(b.verts.new(X() @ (Vector((q, r, -0.08)) + o)), b.verts.new(X() @ Vector((q, r, 0.13))), b.verts.new(X() @ (Vector((q, r, -0.08)) - o)))
             for q, r in ((x, y), (nx, ny))]
        for j in (0, 1):
            f = b.faces.new((e[0][j], e[0][j + 1], e[1][j + 1], e[1][j]))
            f.normal_update()
            if f.normal.z < 0:
                f.normal_flip()
        if branch and rr.random() < 0.3:
            crack((nx, ny), a + rr.choice((-1, 1)) * rr.uniform(0.6, 1.1), length * 0.35, seed * 3 + int(done), ww * 0.8, False)
        x, y = nx, ny
        done += seg


def ridge(pts, seed, h=1.6):
    """A pressure ridge: plates of ice pushed up along a line, snow blown into it."""
    rr = random.Random(seed)
    for (a, b_) in zip(pts, pts[1:]):
        d = math.dist(a, b_)
        n = max(2, int(d / 1.7))
        for k in range(n):
            t = (k + rr.uniform(0.2, 0.8)) / n
            slab(a[0] + (b_[0] - a[0]) * t + rr.uniform(-0.7, 0.7), a[1] + (b_[1] - a[1]) * t + rr.uniform(-0.7, 0.7), rr, 1.2, h * rr.uniform(0.6, 1.3))
        ang = math.atan2(b_[1] - a[1], b_[0] - a[0])
        drift(((a[0] + b_[0]) / 2, (a[1] + b_[1]) / 2, 0), d * 0.55, 1.7, 0.75, seed + int(a[0]), ang)


HOLES = (((-22.0, 16.0), 0.3, 'hut'), ((2.0, 25.0), 0.0, 'cone'), ((22.0, 14.0), -0.35, 'hut'), ((38.0, 30.0), -0.6, 'screen'))


HUT = ((-35.0, 10.0), -0.62)     # the western hut: aside of its hole, off the line of sight from the lake to the lodge


def ice():
    global G
    G = 'lod'
    for k, (c, rz, tent) in enumerate(HOLES):
        ice_hole(c, rz, 210 + k * 10, tent)
    with local((*HUT[0], 0), HUT[1]):
        ice_hut(0.0, 0.0, 210)
    trail([(-26.2, 14.4, 0), (-28.4, 13.4, 0), (-30.8, 12.4, 0)], 2.6, seed=26)
    G = 'jezioro'
    frozen_boat((-40.0, 30.0), 0.55)
    sled((-6.5, 9.0), 1.25, 0.0)
    for s, (p, a, L) in enumerate((((-24.5, 18.0), 2.4, 13), ((3.5, 27.0), 0.6, 15), ((0.0, 27.0), 2.3, 12), ((24.0, 15.6), 0.35, 14),
                                   ((40.0, 31.6), 0.9, 12), ((-44.0, 34.0), 2.2, 10), ((8.0, 3.0), 0.5, 11))):
        crack(p, a, L, 300 + s)
    ridge([(-62, 41), (-52, 45), (-43, 44)], 550, 2.2)
    ridge([(54, 41), (60, 35), (62, 27)], 560, 2.2)
    # the way over the ice: a beaten track from the lake to the steps, side tracks to the holes, lanterns on snow heaps
    trail([(-13.0, 51.0, 0), (-14.5, 42.0, 0), (-12.4, 33.0, 0), (-13.4, 24.0, 0), (-12.6, 15.0, 0), (-14.6, 7.0, 0), (-15.0, 2.2, 0)], 5.2, seed=20)
    trail([(-13.0, 21.0, 0), (-17.6, 19.4, 0)], 2.8, seed=21)
    trail([(-12.6, 27.0, 0), (-7.0, 27.6, 0), (-2.4, 25.6, 0)], 2.8, seed=22)
    trail([(6.4, 25.4, 0), (13.0, 21.0, 0), (17.6, 16.4, 0)], 2.6, seed=23)
    trail([(26.4, 16.6, 0), (31.0, 21.6, 0), (34.0, 27.0, 0)], 2.6, seed=24)
    trail([(-26.4, 18.0, 0), (-31.6, 22.4, 0), (-36.0, 27.0, 0)], 2.4, seed=25)
    for k, (x, y) in enumerate(((-9.4, 38.0), (-17.4, 30.0), (-9.0, 20.0), (-18.4, 5.6))):
        cyl('snieg', (x, y, -0.1), 1.5, 1.2, 8, 0.7)
        log('log2', (x, y, 0.2), (x, y, 2.6), 0.24, 6)
        lantern((x, y, 3.1), 0.8, 240, 16)
    rr = random.Random(77)
    for k, (x, y) in enumerate(((-52, 26), (-30, 38), (14, 36), (48, 12), (30, 40), (-34, 8), (52, 20))):
        drift((x, y, 0), rr.uniform(5.0, 8.0), rr.uniform(1.2, 2.0), rr.uniform(0.35, 0.55), 900 + k, 0.35 + rr.uniform(-0.2, 0.2), 'snieg2')


# ================================================================ what comes down from the peaks
SOLE = [(-1.55, -0.42), (-1.75, 0.1), (-1.4, 0.58), (-0.2, 0.72), (0.95, 1.0), (1.3, 0.3), (1.2, -0.6), (0.65, -1.0), (-0.3, -0.7)]


def footprint(x, y, yaw, left, z, s=1.15):
    """A giant's footprint, ~4.5 long: the snow pressed dark and hard, four toes, a rim pushed up round the sole."""
    with local((x, y, z), yaw, s):
        f = -1 if left else 1
        up = (0, 0, 1)
        q = [(u, v * f) for u, v in SOLE]
        quad('slad', [(u, v, 0.06) for u, v in q], up)
        n = len(q)
        for i in range(n):
            a, b_ = q[i], q[(i + 1) % n]
            if a[0] > 0.9 and b_[0] > 0.9:      # (open towards the toes)
                continue
            o = ((a[0] + b_[0]) / 2, (a[1] + b_[1]) / 2, 0)
            quad('snieg2', [(*a, 0.05), (*b_, 0.05), (b_[0] * 1.14, b_[1] * 1.22, 0.3), (a[0] * 1.14, a[1] * 1.22, 0.3)], (-o[0], -o[1], 2))
            quad('snieg', [(a[0] * 1.14, a[1] * 1.22, 0.3), (b_[0] * 1.14, b_[1] * 1.22, 0.3), (b_[0] * 1.36, b_[1] * 1.55, -0.04), (a[0] * 1.36, a[1] * 1.55, -0.04)],
                 (o[0], o[1], 2))
        for (u, v, r) in ((2.05, 1.0, 0.44), (2.35, 0.25, 0.39), (2.2, -0.48, 0.34), (1.85, -1.1, 0.3)):
            quad('slad', [(u + r * 1.25 * math.cos(a), (v + r * math.sin(a)) * f, 0.065) for a in [k * math.tau / 5 for k in range(5)]], up)


def stride(pts, z=0.02, over=(), step=5.0, gap=1.3, start=0):
    """Footprints along a line of points; `over`: (x0, x1, z) where the line crosses a beaten track that lies higher."""
    d, k = 0.0, start
    for a, b_ in zip(pts, pts[1:]):
        a, b_ = Vector(a), Vector(b_)
        L = (b_ - a).length
        u = (b_ - a) / L
        while d < L:
            q = a + u * d + Vector((-u.y, u.x)) * gap * (1 if k % 2 else -1)
            zz = next((h for x0, x1, h in over if x0 < q.x < x1), z)
            footprint(q.x, q.y, math.atan2(u.y, u.x), bool(k % 2), zz)
            k += 1
            d += step
        d -= L


def claws(c, rz, h, r):
    """Four parallel gouges torn slantwise into a post of the radius r, the pale wood showing (facing local +Y)."""
    with local(c, rz):
        for i in range(4):
            a0, l = (1.5 - i) * 0.46, h * (0.42, 0.5, 0.48, 0.36)[i]

            def at(turn, z, out):
                a = a0 + turn
                return (math.sin(a) * (r + out), math.cos(a) * (r + out), z)
            hull('czolo', [at(0.3, l, -0.05), at(-0.3, -l, -0.05), at(0.02, 0.25 * l, 0.05), at(0.24, 0.25 * l, 0.05), at(-0.24, -0.25 * l, 0.05),
                           at(-0.02, -0.25 * l, 0.05), at(0, 0, -0.1)])


def raid():
    """What the camp fears: a yeti came over the ice for the fish, and through the back fence from the forest."""
    global G
    G = 'slady'
    stride([(-31.0, 31.5), (-20.0, 25.5), (-10.0, 21.5), (-1.0, 11.0), (9.0, 3.6)], 0.03, ((-16.4, -9.2, 0.18),))
    stride([(-14.6, -50.6), (-13.0, -44.0), (-2.0, -42.8)], DZ + 0.03, start=1)
    # the back fence: two rails on posts, whole on both sides, torn open towards the forest
    G = 'plot'
    left = [(-37.0, -44.0), (-31.0, -46.8), (-25.0, -48.4), (-19.6, -48.6)]
    right = [(-8.6, -48.6), (-5.4, -48.3), (-2.0, -47.9)]
    for run in (left, right):
        for k, (x, y) in enumerate(run):
            gate = (x, y) in (left[-1], right[0])
            log('log2', (x, y, DZ - 0.4), (x, y, DZ + (6.0 if gate else 3.9)), 0.62 if gate else 0.3, 7 if gate else 5, 0.52 if gate else 0.24)
            if not gate:
                cyl('snieg', (x, y, DZ + 3.85), 0.36, 0.3, 5, 0.12)
        for (a, b_) in zip(run, run[1:]):
            for z in (1.5, 3.0):
                log(('log', 'log3')[z > 2], (*a, DZ + z), (*b_, DZ + z + 0.15), 0.2, 4)
    hull('snieg', [(-19.6 + 0.5 * math.cos(a), -48.6 + 0.5 * math.sin(a), DZ + 5.95) for a in (0.4, 1.7, 2.9, 4.2, 5.5)] + [(-19.6, -48.6, DZ + 6.4)])
    for rz, z in ((math.pi * 0.86, 4.2), (-0.95, 4.3), (-0.55, 2.2)):     # scored from the forest and from the yard
        claws((-19.6, -48.6, DZ + z), rz, 2.0, 0.56)
    # the other gate post snapped off at the height of a man, its top and the rails flung into the yard
    x, y = right[0]
    for k in range(4):
        a = k * 1.57 + 0.4
        hull('czolo', [(x + 0.4 * math.cos(a + d), y + 0.4 * math.sin(a + d), DZ + 5.9) for d in (-0.6, 0.6)] + [(x, y, DZ + 5.9), (x + 0.36 * math.cos(a), y + 0.36 * math.sin(a), DZ + 6.5 + 0.35 * (k % 2))])
    claws((x, y, DZ + 4.0), 0.5, 2.0, 0.56)
    claws((x, y, DZ + 4.0), math.pi, 2.0, 0.56)
    log('log3', (-18.6, -48.4, DZ + 2.9), (-16.2, -46.6, DZ + 0.15), 0.2, 4)
    clog('log', (-12.0, -47.6, DZ + 0.2), (-8.9, -48.2, DZ + 1.5), 0.2, 4, (True, False))
    clog('log3', (-18.2, -43.6, DZ + 0.2), (-15.4, -46.0, DZ + 0.25), 0.21, 5)
    clog('log', (-9.6, -45.4, DZ + 0.2), (-7.4, -43.9, DZ + 0.3), 0.2, 5)
    # the sledge that stood in the way: broken in two, one runner snapped, the load torn open
    G = 'sanie'
    with local((3.4, -44.0, DZ), 0.3):
        for part, (at, rz, rx, ry) in enumerate((((-2.1, 0.2, 0.55), 0.25, 0.42, 0.12), ((2.3, -0.3, 0.75), -0.45, -0.3, -0.42))):
            with local(at, rz, 1.0, rx, ry):
                d = 1 if part else -1
                for s in (-1, 1):
                    e = 1.9 if s > 0 or part else 1.1
                    beam('belki', (d * -1.7, s * 1.15, -0.35), (d * e, s * 1.15, -0.35), 0.24)
                    if part:
                        beam('belki', (e, s * 1.15, -0.35), (e + 0.8, s * 1.15, 0.5), 0.24)
                    beam('deski', (-1.6, s * 1.15, 0.85), (1.8, s * 1.15, 0.9), 0.2)
                    for x in (-1.1, 1.0):
                        beam('deski', (x, s * 1.15, -0.35), (x, s * 1.15, 0.8), 0.2)
                for k in range(3):
                    boxr('deski', -1.6 + k * 1.1, -0.7 + k * 1.1, -1.25, 1.25 - (0.9 if d * (k - 1) < 0 else 0), 0.55, 0.75)
                if not part:
                    for s in (-1, 1):
                        beam('deski', (-1.7, s * 1.15, -0.2), (-2.5, s * 1.15, 2.6), 0.24)
        for k, (x, y, a) in enumerate(((0.1, 0.9, 0.5), (-0.1, -1.2, -0.7), (0.5, 0.1, 1.2))):      # splintered boards between
            hull('czolo', [(x - 0.7 * math.cos(a), y - 0.7 * math.sin(a), 0.1), (x + 0.6 * math.cos(a), y + 0.6 * math.sin(a), 0.1),
                           (x + 0.15 * math.sin(a), y - 0.15 * math.cos(a), 0.1), (x + 0.4 * math.cos(a), y + 0.4 * math.sin(a), 0.45)])
        bale(0.3, 3.0, 0.0, 'futro2', 1.3)
        bale(3.6, 2.2, 0.0, 'futro', 1.25)
        hull('futro3', [(-2.6 + 1.5 * math.cos(a) * q, 3.1 + 1.0 * math.sin(a) * q, z) for a in (0.2, 1.3, 2.2, 3.5, 4.6, 5.6) for q, z in ((1, 0.0), (0.7, 0.32))])


def build_all():
    lodge()
    cabins()
    camp()
    ice()
    raid()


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


def cull(objs):
    """Drops the faces nobody can see: seen from no direction out of 60 at any of their points, past every other face (each
    counts as solid from both sides) and the ground under the land and the ice."""
    V, F = [], []
    for o in objs:
        n = len(V)
        V += [v.co.copy() for v in o.data.vertices]
        F += [[n + i for i in p.vertices] for p in o.data.polygons]
    tree = BVHTree.FromPolygons(V, F)
    ways = []
    for k in range(90):
        z = 1 - 2 * (k + 0.5) / 90
        r = math.sqrt(1 - z * z)
        ways.append(Vector((r * math.cos(k * 2.399963), r * math.sin(k * 2.399963), z)))
    gone = 0
    for o in objs:
        me = o.data
        b = bmesh.new()
        b.from_mesh(me)
        dead = []
        for f in b.faces:
            c = f.calc_center_median()
            nn = f.normal
            pts = [c + nn * 0.012] + [c.lerp(v.co, t) + nn * 0.012 for v in f.verts for t in (0.5, 0.93)] + \
                  [c.lerp((e.verts[0].co + e.verts[1].co) / 2, 0.9) + nn * 0.012 for e in f.edges]
            seen = False
            for p in pts:
                if p.z < (DZ - 0.35 if p.y < -6 else -0.12):      # under the snow, under the ice
                    continue
                for d in ways:
                    if d.dot(nn) < 0.05 or (d.z < -0.05 and p.z / -d.z < 9):
                        continue
                    if tree.ray_cast(p, d, 9.0)[0] is None:
                        seen = True
                        break
                if seen:
                    break
            if not seen:
                dead.append(f)
        gone += sum(len(f.verts) - 2 for f in dead)
        bmesh.ops.delete(b, geom=dead, context='FACES')
        b.to_mesh(me)
        b.free()
    print('CULLED', gone)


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


PADS = ((-18, -30, 25, 30), (28, -28, 23, 28), (-50, -22, 14, 19), (1, -15, 11, 15), (-15, -12, 7.5, 12), (-38, -15, 11, 15),
        (13, -13, 9, 13), (11, -44, 6, 12))     # the placement's (Data/WorldModels trapper_camp): the game's own ground


def land_h(x, y):
    nat = -0.6 + 7.8 * min(1.0, max(0.0, (-y - 8.0) / 24.0))
    t = max(min(1.0, max(0.0, (b - math.hypot(x - px, y - py)) / (b - a))) for px, py, a, b in PADS)
    return nat * (1 - t) + DZ * t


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
    b = bm('c_snow')
    xs = [-260 + i * 4.0 for i in range(48)] + [-70 + i * 1.5 for i in range(95)] + [76 + i * 4.0 for i in range(46)]
    ys = [-220 + j * 5.0 for j in range(30)] + [-70 + j * 1.5 for j in range(55)]
    V = [[b.verts.new((x, y, land_h(x, y))) for y in ys] for x in xs]
    for i in range(len(xs) - 1):
        for j in range(len(ys) - 1):
            b.faces.new((V[i][j], V[i + 1][j], V[i + 1][j + 1], V[i][j + 1]))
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
        if (-68 < x < 70 and y > -66) or y > -22 or abs(x - 11) < 16:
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
    # (camera, target, lens, the red player 5 studs tall)
    shots = [
        ((-10.5, 52.0, 9.5), (-13.0, -12.0, 8.0), 21, (-12.6, 33.0, 0.2)),    # (1) from the lake, up the beaten track
        ((6.4, 1.5, 8.6), (-6.0, -17.0, 6.0), 20, (-3.8, -4.6, 1.9)),          # (2) the common fire and the lodge
        ((14.5, -65.0, 15.0), (0.0, -28.0, 6.0), 20, (11.5, -49.0, 2.2)),       # (3) down the lane from the road's side
        ((22.0, 78.0, 74.0), (-2.0, -9.0, 0.0), 26, (-12.6, 33.0, 0.2)),        # (4) from above
        ((-31.0, 4.0, 8.0), (-43.0, -15.0, 5.5), 20, (-33.0, -6.0, 2.0)),       # (5) check: the fur yard, the lookout
        ((22.0, 27.0, 7.0), (20.0, 4.0, 4.0), 20, (17.0, 17.0, 0.2)),           # (6) check: the fishing hut
        ((-8.0, 34.0, 6.0), (4.0, 14.0, 4.0), 22, (6.0, 28.0, 0.2)),            # (7) check: the hide tent
        ((-5.4, -41.2, 7.0), (-15.0, -49.6, 3.6), 17, (-16.6, -44.6, 2.0)),      # (8) the torn fence, the prints, the sledge
        ((-24.6, -9.6, 6.6), (-23.0, -21.0, 6.4), 24, (-27.0, -15.0, 2.2)),     # (9) check: the snowshoes on the lodge
    ]
    only = [int(c) for c in arg('--shots', '1234')]
    for i, (loc, tgt, lens, man) in enumerate(shots, 1):
        if i not in only:
            continue
        for o in [o for o in sc.objects if o.name.startswith('man_')]:
            bpy.data.objects.remove(o)
        figure(*man, 0.3)
        build_objects('man_', CTX, sc.collection)
        cam.location = loc
        look_at(cam, tgt)
        cam.data.lens = lens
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
    print('TRIS before', tris(objs))
    cull(objs)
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
