"""Kryjówka Przemytników v02 (swiat.kryjowka-przemytnikow): the smugglers' den in the ENLARGED hall of the tunnel Ścieżka
Przemytników (Meadows -> Duskwood, lvl 20). Needs in Data/Terrain/Tunnels: halls r 45, h 40 and the bigger dock (WPISY.md);
the middle stays at world (690, -762), floor y 9, the openings and the walking line do not move.

Re-laid, not scaled: people-sized pieces keep v01's size. A two-masted smugglers' ship lies in a wide lagoon (r 22) beside
a timber quay, a rowing boat with a lantern on the open water, a seep falling down the far wall. A crane tower 35 high, three
levels of galleries (z 9, 18, 26.5), four long rope bridges (two over the water), a look-out tower. The boss's cabin, an old
ship's stern, hangs on the left wall at level 2, reached by two real flights of stairs. Fighting floor r 18, walking line
x -9..9 free.

Units: 1 Blender unit = 1 stud. Origin = middle of the hall at floor level. The way in (Meadows) comes from -Y, the way on
(Duskwood) leaves at +Y, the lagoon is at +X. Blender Z up, the GLB is Y up. One object per element group
(kryjowka_<group>), origin = bottom centre; the 1-stud cube `world_smuggler_den_01__ref` sits at the scene origin. The
rock, the floor, the water and the people are render-only (ctx) and NOT in the GLB. v01's source is build.py.

    /tmp/bpyenv/bin/python v02_build.py [--no-render] [--samples 24] [--shots 1234] [--scale 100] [--out DIR]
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
OUT = arg('--out', HERE)
SAMPLES = int(arg('--samples', '24'))
RENDER = '--no-render' not in argv
REF = 'world_smuggler_den_01'

PAL = {
    'deski': '#8A6B4A', 'deski2': '#775A3E', 'deski3': '#9A7B56', 'belki': '#4A3527', 'belki2': '#5C4330', 'pal': '#3B3129',
    'mokre': '#33332D', 'kadlub': '#5B3F2C', 'kadlub2': '#6E4C33', 'pas': '#2F5B60', 'pas2': '#B98A45', 'rufa': '#6B4229',
    'rufa2': '#7D5033', 'zloto': '#C99B45', 'moneta': '#E8B84E', 'metal': '#35343A', 'lina': '#B09468', 'siec': '#C2A878',
    'zagiel': '#B7693A', 'zagiel2': '#8E4A2E', 'plotno': '#D2C29C', 'papier': '#DCCB9E', 'tusz': '#3A2C22', 'farba': '#E4D6B4',
    'j_teal': '#2F8A86', 'j_wino': '#8C3350', 'j_szafran': '#D89A3A', 'j_fiolet': '#6A4A92', 'j_nieb': '#4F7FA8',
    'beczka': '#7A5434', 'obrecz': '#34343A', 'skrzynia': '#94714B', 'skrzynia2': '#7C6044', 'worek': '#A8946C',
    'szklo': '#3E6B5A', 'zielen': '#4C6B46', 'kamien': '#59626E', 'kamien2': '#4A525E', 'kamien3': '#6B7580', 'glina': '#A8643E',
    'ogien': '#FFB35C', 'okno': '#FFC06A', 'ksiezyc': '#CFE2FF', 'fala': '#3F7383', 'fala2': '#5F95A3', 'piana': '#A9C8D0',
}
EMIT = {'ogien': 5.0, 'okno': 1.7, 'ksiezyc': 3.0}
ROUGH = {'metal': 0.45, 'zloto': 0.35, 'moneta': 0.3, 'szklo': 0.2, 'mokre': 0.35, 'fala': 0.4, 'fala2': 0.4, 'piana': 0.5, 'kamien': 0.5, 'kamien2': 0.5, 'kamien3': 0.5,
         'j_teal': 0.45, 'j_wino': 0.45, 'j_szafran': 0.45, 'j_fiolet': 0.45, 'j_nieb': 0.45}
METAL = {'c_woda': 0.35, 'metal': 0.5, 'zloto': 0.7, 'moneta': 0.7}
CTX = {'c_sciana': '#46505E', 'c_sciana2': '#3B4452', 'c_sciana3': '#525D6B', 'c_strop': '#39414E', 'c_strop2': '#434C5A',
       'c_grunt': '#4F4A46', 'c_grunt2': '#454242', 'c_mokry': '#2C3036', 'c_woda': '#0E3B47', 'c_man': '#3C4E78',
       'c_skora': '#C89A78', 'c_buty': '#2E2A2A'}
ROUGH.update({'c_woda': 0.05, 'c_mokry': 0.25, 'c_sciana': 0.42, 'c_sciana2': 0.42, 'c_sciana3': 0.42, 'c_strop': 0.5, 'c_strop2': 0.5})
ALLPAL = dict(PAL, **CTX)

R = random.Random(20261223)
LIGHTS = []
HR, HH = 45.0, 40.0                 # the hall (Data/Terrain/Tunnels: r, h)
LAG = (30.7, 6.4, 22.0)             # the lagoon: x, y, r (proposed `dock` in Data/Terrain/Tunnels)
Z1, Z2, Z3 = 9.0, 18.0, 26.5         # gallery levels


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


def sack(c, s=1.0, rot=(0, 0, 0), seed=0, m='worek'):
    x, y, z = c
    blob(m, (x, y, z + 0.9 * s), (0.95 * s, 0.85 * s, 0.95 * s), seed, 12, rot)
    cyl(m, (x, y, z + 1.6 * s), 0.35 * s, 0.6 * s, 5, 0.5 * s, rot)
    cyl('lina', (x, y, z + 1.65 * s), 0.38 * s, 0.14 * s, 5, None, rot)


def P(r, deg, z=0.0):
    a = math.radians(deg)
    return Vector((r * math.cos(a), r * math.sin(a), z))


def slab(m, pts, off):
    """Closed solid: a polygon and its copy moved by `off`."""
    o = Vector(off)
    hull(m, [Vector(p) for p in pts] + [Vector(p) + o for p in pts])


def rope(a, b, sag=0.0, n=1, t=0.12, m='lina'):
    a, b = Vector(a), Vector(b)
    prev = a
    for i in range(1, n + 1):
        u = i / n
        p = a.lerp(b, u) - Vector((0, 0, sag * 4 * u * (1 - u)))
        beam(m, prev, p, t)
        prev = p


def lantern(c, s=1.0, w=150, hang=0.0, light=True):
    x, y, z = c
    global G
    g = G
    if hang:
        beam('metal', (x, y, z + 0.9 * s), (x, y, z + 0.9 * s + hang), 0.09)
    cyl('metal', (x, y, z + 0.5 * s), 0.62 * s, 0.5 * s, 4, 0.0, (0, 0, math.pi / 4))
    box('metal', (x, y, z - 0.55 * s), (0.85 * s, 0.85 * s, 0.14 * s))
    for sx in (-1, 1):
        box('metal', (x + sx * 0.36 * s, y - sx * 0.36 * s, z), (0.11 * s, 0.11 * s, 1.1 * s))
    G = 'swiatlo'
    box('ogien', (x, y, z), (0.6 * s, 0.6 * s, 0.95 * s))
    G = g
    if light:
        LIGHTS.append((tuple(XF @ Vector((x, y, z))), w * s * s, (1.0, 0.60, 0.28)))


def ring(m, c, r, t, w, n, M=None, seg=None):
    """A ring of n closed segments in the local XY plane (t radial, w along Z)."""
    M = M or mtx(c)
    for i in (seg or range(n)):
        a0, a1 = 2 * math.pi * i / n, 2 * math.pi * (i + 1) / n
        hull(m, [((r - d) * math.cos(a), (r - d) * math.sin(a), z) for a in (a0, a1) for d in (0, t) for z in (-w / 2, w / 2)], M)


WARP = None       # when set, `face` lays its points on a curved cloth


def face(m, pts):
    """One flat polygon (counter-clockwise seen from its front), for painted marks."""
    b = bmesh.new()
    b.faces.new([b.verts.new(WARP(Vector(p)) if WARP else Vector(p)) for p in pts])
    merge(b, m)


# ---------------------------------------------------------------- invented marks (flat, in the local XZ plane, front = -Y)
def mark(k, s=1.0, m='farba'):
    lift = [0.0]

    def b(x, z, w, h, r=0.0):
        lift[0] += 0.014        # overlapping strokes never share a plane
        M = mtx((x * s, -0.03 - lift[0], z * s), (0, r, 0))
        face(m, [M @ Vector(p) for p in ((-w * s / 2, 0, -h * s / 2), (w * s / 2, 0, -h * s / 2), (w * s / 2, 0, h * s / 2), (-w * s / 2, 0, h * s / 2))])
    if k == 0:      # the gang's mark: a big fish hook with an eye and a barb
        b(0.36, 0.3, 0.17, 0.85)
        for i in range(4):
            a = math.radians(-22.5 - 45 * i)
            b(0.36 * math.cos(a), -0.12 + 0.36 * math.sin(a), 0.17, 0.33, -a)
        b(-0.26, 0.06, 0.15, 0.42, 0.5)
        b(0.36, 0.86, 0.3, 0.3, 0.785)
    elif k == 1:    # two waves
        for z in (-0.25, 0.25):
            for i in range(4):
                b(-0.52 + i * 0.35, z, 0.44, 0.15, 0.6 if i % 2 else -0.6)
    elif k == 2:    # a lantern: lozenge over a bar
        face(m, [(x * s, -0.03, z * s) for x, z in ((0, -0.36), (0.34, 0.12), (0, 0.6), (-0.34, 0.12))])
        b(0, -0.56, 0.8, 0.14)
    elif k == 3:    # three slanted strokes
        for i in range(3):
            b(-0.38 + i * 0.38, 0, 0.16, 1.0, 0.35)
    else:           # two chevrons
        for z in (-0.3, 0.2):
            b(-0.22, z, 0.62, 0.16, -0.6)
            b(0.22, z, 0.62, 0.16, 0.6)


# ---------------------------------------------------------------- goods
def crate(c, s=2.6, rz=0.0, k=0, h=None):
    """A crate: a body, two frame bands and a mark on two sides; no crossing battens."""
    h = h or s
    with place(c, rz):
        box('skrzynia' if k % 2 else 'skrzynia2', (0, 0, h / 2 + 0.03), (s, s, h + 0.06))
        box('belki2', (0, 0, h + 0.03), (0.16, s - 0.1, 0.1))
        for z in (0.17, h - 0.17):
            box('belki2', (0, 0, z), (s + 0.16, s + 0.16, 0.34))
        for q in (0, 1):
            with place((0, 0, h / 2), rz=q * math.pi):
                with place((0, -s / 2 - 0.02, 0)):
                    mark((k + q * 2) % 5, s * 0.3)


def barrel(c, h=3.0, r=1.15, rot=(0, 0, 0), k=0):
    n = 7
    with place(c, rot[2], rot[0], rot[1]):
        an = [2 * math.pi * (i + 0.5) / n for i in range(n)]
        hull('beczka', [(q * r * math.cos(a), q * r * math.sin(a), z) for a in an for q, z in ((0.82, 0), (1, h / 2), (0.82, h))])
        for z in (0.2, 0.8):
            cyl('obrecz', (0, 0, h * z - 0.13), r * 0.97, 0.26, n)
        if k:
            box('farba' if k % 2 else 'j_teal', (0, 0, h + 0.02), (r * 0.9, r * 0.35, 0.06), (0, 0, k))


def oil(c, s=1.0, k=0):
    """A lantern-oil can: a glazed jug with a cork."""
    x, y, z = c
    cyl('szklo' if k % 2 else 'glina', (x, y, z), 0.62 * s, 1.15 * s, 6, 0.55 * s)
    cyl('szklo' if k % 2 else 'glina', (x, y, z + 1.15 * s), 0.55 * s, 0.4 * s, 6, 0.2 * s)
    cyl('lina', (x, y, z + 1.5 * s), 0.17 * s, 0.35 * s, 5)


def silk(c, L=4.2, r=0.5, rz=0.0, m='j_teal', tie=True):
    """A roll of silk with a paler end and a tie, lying along local X."""
    with place(c, rz):
        cyl(m, (-L / 2, 0, r), r, L, 6, None, (0, math.pi / 2, 0))
        for sx in (-1, 1):
            face('plotno', [(sx * (L / 2 + 0.02), sx * q * r * 0.5, r + z * r * 0.5) for q, z in ((-1, 0), (0, -1), (1, 0), (0, 1))])
        if tie:
            box('lina', (0, 0, r), (0.16, 2.06 * r, 2.06 * r), (0.78, 0, 0))


def silk_stack(c, rz, cols, L=4.2, r=0.55):
    i = 0
    with place(c, rz):
        for row, n in enumerate((4, 3, 1)):
            for q in range(n):
                silk((R.uniform(-0.2, 0.2), (q - (n - 1) / 2) * 2.05 * r, row * 1.75 * r), L, r, 0, cols[i % len(cols)], row == 2 or q == 0)
                i += 1


def coffer(c, rz=0.0, s=1.0, open_=False):
    """A bound coffer with a rounded lid; open ones brim with coins."""
    with place(c, rz):
        box('belki2', (0, 0, 0.75 * s), (3.0 * s, 1.9 * s, 1.5 * s))
        for x in (-1.1, 1.1):
            box('zloto', (x * s, 0, 0.76 * s), (0.26 * s, 2.0 * s, 1.56 * s))
        prof = [(-1.0, 0), (1.0, 0), (0.85, 0.55), (0, 0.85), (-0.85, 0.55)]
        with place((0, 0.95 * s if open_ else 0, 1.5 * s), 0, -1.75 if open_ else 0):
            oy = -0.95 * s if open_ else 0
            for m, x0, x1, k in (('rufa', -1.5, 1.5, 1.0), ('zloto', -1.24, -0.98, 1.05), ('zloto', 0.98, 1.24, 1.05)):
                hull(m, [(x * s, oy + y * 0.95 * k * s, z * k * s) for x in (x0, x1) for y, z in prof])
        if open_:
            hull('moneta', [(x * s, y * s, 1.45 * s) for x in (-1.25, 1.25) for y in (-0.75, 0.75)] +
                 [(x * s, y * s, 1.95 * s) for x in (-0.6, 0.5) for y in (-0.25, 0.3)])
        else:
            box('zloto', (0, -1.0 * s, 1.45 * s), (0.5 * s, 0.16 * s, 0.6 * s))


def rope_coil(c, r=1.0):
    ring('lina', (c[0], c[1], c[2] + 0.18), r, 0.45, 0.36, 7)
    ring('lina', (c[0], c[1], c[2] + 0.5), r * 0.9, 0.4, 0.32, 7)


# ---------------------------------------------------------------- floor
PLAZA = (-9.0, -6.0, 18.0)


def floor():
    """A flat plank floor r 18 over the middle (tops at 0.12), a boardwalk to both openings; ends broken unevenly."""
    global G
    G = 'podloga'
    rr = random.Random(3)
    w = 2.9
    y = -43.0
    while y < 43.5:
        dx = (y / HR) ** 2 * 1.2
        if PLAZA[1] - 19.4 < y < PLAZA[1] + 19.4:
            x0 = PLAZA[0] - math.sqrt(max(0, 19.8 ** 2 - (y - PLAZA[1]) ** 2)) + rr.uniform(-0.8, 0.6)
            x1 = 9.3 + rr.uniform(-0.1, 0.1)
            x0 = min(x0, -5.0)
        else:
            x0, x1 = -5.2 + dx + rr.uniform(-0.9, 0.9), 5.6 + dx + rr.uniform(-0.9, 0.9)
        n = 1 if x1 - x0 < 13 else max(2, round((x1 - x0) / 9.0))
        cuts = [x0] + [x0 + (x1 - x0) * (q + rr.uniform(-0.22, 0.22)) / n for q in range(1, n)] + [x1]
        for a, b in zip(cuts, cuts[1:]):
            m = ('deski2', 'belki2', 'deski', 'deski2', 'deski')[rr.randrange(5)]
            box(m, ((a + b) / 2, y, -0.13), (b - a - 0.12, w - 0.14, 0.5), (0, 0, rr.uniform(-0.006, 0.006)))
        y += w
    # the gang's mark painted on the planks: the fish hook, a wave under it
    with place((PLAZA[0], PLAZA[1] + 2.0, 0.13), rx=-math.pi / 2):
        mark(0, 7.6, 'pas2')
    with place((PLAZA[0], PLAZA[1] - 8.0, 0.13), rx=-math.pi / 2):
        for i in range(8):
            M = mtx((-6.2 + i * 1.77, -0.03 - 0.015 * (i % 2), 0), (0, 0.55 if i % 2 else -0.55, 0))
            face('pas2', [M @ Vector(p) for p in ((-1.12, 0, -0.34), (1.12, 0, -0.34), (1.12, 0, 0.34), (-1.12, 0, 0.34))])


# ---------------------------------------------------------------- quay
def quay_x(y):
    return 16.4 + 0.8 * math.sin(y * 0.28)


def quay():
    global G
    G = 'nabrzeze'
    rr = random.Random(12)
    y = -7.6
    while y < 20.4:
        w = rr.uniform(1.7, 2.2)
        out = quay_x(y) - 0.3 + rr.uniform(-0.5, 0.7)
        x0 = 9.6 + rr.uniform(-0.15, 0.15)
        z = 0.5 + 0.12 * math.sin(y * 0.8) + rr.uniform(-0.05, 0.05)
        m = ('deski', 'deski2', 'deski3', 'deski')[rr.randrange(4)]
        box(m, ((x0 + out) / 2, y + w / 2, z), (out - x0, w - 0.12, 0.34), (rr.uniform(-0.02, 0.02), rr.uniform(-0.015, 0.015), rr.uniform(-0.03, 0.03)))
        y += w
    for x in (10.2, 15.2):
        beam('belki', (x, -7.4, 0.12), (x + 0.2, 20.6, 0.12), 0.45, 0.55)
    for k, y in enumerate((-6.8, -1.4, 5.2, 11.6, 19.6)):
        x = quay_x(y) + 0.3
        lean = rr.uniform(-0.35, 0.35)
        h = (3.4, 2.6, 2.2, 3.2, 4.2)[k]
        limb('mokre', (x + 0.2, y, -6), (x + 0.1, y + lean * 0.3, -0.3), 0.68, 0.62, 6)
        limb('pal', (x + 0.1, y + lean * 0.3, -0.3), (x - 0.1, y + lean, h), 0.62, 0.54, 6)
        ring('lina', (x, y + lean * 0.7, 1.4), 0.8, 0.22, 0.5, 5)
    # mooring lines to the ship, rope coils
    rope((16.4, -6.8, 1.9), (20.0, -7.6, 6.2), 0.7, 3, 0.18)
    rope((17.0, 11.6, 1.9), (20.6, 15.4, 6.0), 0.7, 3, 0.18)
    rope_coil((11.3, -1.4, 0.68), 1.05)
    rope_coil((14.6, -4.0, 0.68), 0.9)
    silk_stack((12.4, 14.6, 0.7), 1.5, ('j_wino', 'j_teal', 'j_szafran', 'j_fiolet', 'j_nieb'))
    barrel((11.1, -5.9, 0.68), 2.6, 1.0, k=1)
    barrel((13.4, -6.2, 0.68), 2.6, 1.0, k=2)
    crate((11.4, 8.8, 0.68), 2.5, 0.15, 1)
    for i in range(5):
        oil((10.8 + (i % 3) * 1.15, 5.0 + (i // 3) * 1.1, 0.68), 0.85, i)
    # a gangplank up to the ship's rail
    a, b = Vector((15.4, 2.6, 0.75)), Vector((20.4, 3.2, 4.7))
    beam('deski3', a, b, 0.24, 2.4)
    for i in range(1, 6):
        p = a.lerp(b, i / 6)
        box('belki2', p + Vector((0, 0, 0.19)), (0.2, 2.4, 0.14))
    # boulders on the shore
    for k, (x, y, s) in enumerate(((16.4, -10.8, 1.6), (20.6, -15.8, 1.2), (24.0, -18.0, 1.9), (28.6, -17.6, 1.3), (33.8, -17.4, 1.7), (18.6, 23.4, 1.5),
                                   (22.4, 26.8, 1.8), (27.0, 28.6, 1.3))):
        rock('kamien' if k % 2 else 'kamien2', (x, y, -0.1), (s * 1.3, s, s * 0.8), 40 + k, 10)
    # dolphins: mooring piles standing in the open water, a lantern on each
    for x, y, h in ((28.6, -11.4, 3.4), (37.0, 8.6, 4.4)):
        for q in range(3):
            an = q * 2.1 + 0.4
            limb('mokre' if q else 'pal', (x + 1.1 * math.cos(an), y + 1.1 * math.sin(an), -5.5), (x + 0.25 * math.cos(an), y + 0.25 * math.sin(an), h - q * 0.6), 0.45, 0.38, 6)
        ring('lina', (x, y, h - 1.7), 0.95, 0.25, 0.6, 6)
        lantern((x, y, h + 0.8), 1.15, 170)


# ---------------------------------------------------------------- the ship: a two-masted smuggler
BOAT = (25.2, 5.6, -1.0)     # middle of the hull at the water line
ST = [  # y (bow = -), half beam at rail, half beam at the bilge, rail z, bilge z, keel z (over the water)
    (-15.8, 0.3, 0.15, 9.6, 3.6, 1.4), (-13.2, 2.5, 1.0, 8.6, 1.3, -1.4), (-9.6, 4.2, 2.6, 7.3, 0.2, -2.6),
    (-5.0, 5.0, 3.8, 6.0, -0.4, -3.0), (0.4, 5.2, 4.2, 5.6, -0.5, -3.1), (5.6, 5.0, 3.9, 6.0, -0.4, -3.0),
    (10.4, 4.6, 3.1, 8.2, 0.3, -2.6), (15.0, 4.0, 2.4, 9.8, 1.7, -1.2)]


def sail_on(my, top, zb, zt, boom, peak, bx, belly, mk):
    """A mast with a gaff sail: every spar leaves the mast on ONE side and slants, so no yard ever crosses it."""
    lean = 1.4
    at = lambda z: Vector((0, my + lean * (z + 1.5) / (top + 1.5), z))
    limb('belki2', (0, my, -1.5), at(top), 0.62, 0.26, 7)
    cyl('zloto', at(top) - Vector((0, 0, 0.1)), 0.36, 0.5, 6, 0.0)
    gb, ge = at(zt - peak * 0.72) + Vector((0, 0.5, 0)), Vector((bx * 0.66, at(zt).y + peak, zt))
    bb, be = at(zb) + Vector((0, 0.6, 0)), Vector((bx, my + boom, zb + 1.1))
    limb('belki2', gb, ge, 0.3, 0.17, 5)
    limb('belki2', bb, be, 0.34, 0.2, 5)
    nx, nz = 5, 6
    def sail(u, v):
        lo, hi = bb.lerp(be, u * 0.95 + 0.02), gb.lerp(ge, u * 0.97 + 0.02)
        p = lo.lerp(hi, v)
        p.x += belly * math.sin(math.pi * u) * math.sin(math.pi * (0.15 + 0.7 * v)) + 0.18 * math.sin(u * 19)
        p.z += -0.4 * math.sin(math.pi * u) * (1 - v)
        return p
    for i in range(nx):
        for j in range(nz):
            q = [sail(i / nx, j / nz), sail((i + 1) / nx, j / nz), sail((i + 1) / nx, (j + 1) / nz), sail(i / nx, (j + 1) / nz)]
            m = 'zagiel2' if j in (1, 4) else 'zagiel'
            for t in ((q[0], q[1], q[2]), (q[0], q[2], q[3])):
                face(m, t)
                face(m, [p + Vector((-0.07, 0, 0)) for p in reversed(t)])
    if mk:
        global WARP
        w, h = (be - bb).length, (sail(0.5, 1) - sail(0.5, 0)).length
        for sd in (-1, 1):          # painted on the cloth itself, both sides
            WARP = lambda p: sail(0.52 + sd * p.x / w, 0.5 + p.z / h) + Vector((sd * (0.13 - p.y) - 0.03, 0, 0))
            mark(0, mk, 'farba')
        WARP = None
    for sx in (-1, 1):
        for yy in (my - 1.2, my + 1.4):
            beam('lina', (sx * 4.9, yy, 6.0), at(top * 0.84) + Vector((sx * 0.15, 0, 0)), 0.13)
    beam('lina', be, at(top * 0.95), 0.1)
    return at


def boat():
    global G
    G = 'statek'
    with place(BOAT, rz=-0.1, ry=0.02):
        def sec(i):
            y, w1, w2, z1, z2, zk = ST[i]
            zm = z1 - (z1 - z2) * 0.45
            wm = w1 * 0.55 + w2 * 0.45 + 0.4
            zn = z1 - (z1 - z2) * 0.22
            wn = w1 * 0.78 + w2 * 0.22 + 0.28
            return y, [(w1, z1), (wn, zn), (wm, zm), (w2, z2), (0.0, zk)]
        mats = ['kadlub2', 'pas', 'kadlub', 'mokre']
        for i in range(len(ST) - 1):
            ya, a = sec(i)
            yb, b = sec(i + 1)
            for sx in (-1, 1):
                for j in range(4):          # outer and inner skin; the rail cap closes the top
                    for t, m in ((0.0, mats[j]), (0.34, 'kadlub2' if j < 2 else 'kadlub')):
                        A, B, C, D = [Vector((sx * max(0.0, s[q][0] - t), y, s[q][1])) for y, s, q in ((ya, a, j), (yb, b, j), (yb, b, j + 1), (ya, a, j + 1))]
                        for tri in ((A, D, C), (A, C, B)):
                            face(m, tri if (sx > 0) == (t == 0.0) else tuple(reversed(tri)))
                beam('pas2', (sx * a[0][0], ya, a[0][1] + 0.08), (sx * b[0][0], yb, b[0][1] + 0.08), 0.3, 0.56)
                if i == 5 or i == 6:        # lit side windows of the after castle
                    u = 0.62 if i == 5 else 0.5
                    p = Vector((sx * (a[1][0] * (1 - u) + b[1][0] * u + 0.12), ya + (yb - ya) * u, (a[1][1] * (1 - u) + b[1][1] * u) - 0.15))
                    box('zloto', p, (0.24, 1.5, 1.4))
                    box('okno', p + Vector((sx * 0.1, 0, 0)), (0.2, 1.1, 1.0))
        # stem post from the keel to the rail
        for (z0, y0), (z1, y1) in (((1.2, -15.75), (3.7, -15.95)), ((3.7, -15.95), (10.1, -16.1))):
            beam('belki2', (0, y0, z0), (0, y1, z1), 0.7, 1.05)
        beam('belki2', (0, -13.2, -1.5), (0, -15.75, 1.4), 0.7, 0.8)
        # transom with a row of lit windows
        y, s = sec(len(ST) - 1)
        slab('kadlub', [(sx * w, y, z) for w, z in s for sx in (-1, 1)], (0, 0.35, 0))
        for k in range(4):
            x = (k - 1.5) * 1.75
            box('zloto', (x, y + 0.42, 6.6), (1.4, 0.12, 1.7))
            box('okno', (x, y + 0.5, 6.6), (1.05, 0.12, 1.35))
        # decks: fore deck, a waist with the open hold, a high after deck
        def deck(m, y0, y1, z, hole=None):
            n = max(1, int((y1 - y0) / 1.7))
            for q in range(n):
                ya, yb = y0 + (y1 - y0) * q / n, y0 + (y1 - y0) * (q + 1) / n
                ym = (ya + yb) / 2
                i = next((e for e in range(len(ST) - 1) if ST[e][0] <= ym <= ST[e + 1][0]), 0)
                u = (ym - ST[i][0]) / (ST[i + 1][0] - ST[i][0])
                w = 99.0
                for v, zz in ((u, z), (max(0.0, u - 0.3), z - 0.15), (min(1.0, u + 0.3), z - 0.15)):      # inside the hull at this height
                    ring_ = [(p0[0] + (p1[0] - p0[0]) * v, p0[1] + (p1[1] - p0[1]) * v) for p0, p1 in zip(sec(i)[1], sec(i + 1)[1])]
                    for (wa, za), (wb, zb_) in zip(ring_, ring_[1:]):
                        if zb_ <= zz <= za:
                            w = min(w, wb + (wa - wb) * (zz - zb_) / (za - zb_))
                w = min(w, ST[i][1] + (ST[i + 1][1] - ST[i][1]) * u) - 0.25
                mm = m if q % 2 else 'deski2'
                if hole and hole[0] < ym < hole[1]:
                    for sx in (-1, 1):
                        box(mm, (sx * (w + 2.4) / 2, ym, z), (w - 2.4, yb - ya - 0.06, 0.25))
                else:
                    box(mm, (0, ym, z), (2 * w, yb - ya - 0.06, 0.25))
        deck('deski', -8.4, 6.6, 3.5, hole=(-3.6, 3.2))
        deck('deski3', -13.6, -8.4, 5.7)
        deck('deski3', 6.6, 14.9, 6.7)
        box('kadlub2', (0, -8.4, 4.6), (8.4, 0.3, 2.2))
        box('kadlub2', (0, 6.7, 5.1), (9.4, 0.3, 3.2))
        box('belki', (-1.6, 6.52, 4.9), (1.7, 0.16, 2.7))
        box('okno', (1.6, 6.5, 5.3), (1.6, 0.14, 1.2))
        for i in range(3):          # steps up to the after deck
            box('deski', (3.5, 6.2 - i * 0.7, 6.0 - i * 0.85), (1.9, 0.7, 0.25))
        for sx in (-1, 1):          # hatch coaming, goods down in the hold
            box('belki', (sx * 2.45, -0.2, 3.95), (0.34, 7.0, 0.95))
        for yy in (-3.7, 3.3):
            box('belki', (0, yy, 3.95), (5.2, 0.34, 0.95))
        crate((-1.1, -2.2, 1.6), 2.1, 0.1, 1)
        crate((1.2, -2.0, 1.3), 2.1, -0.1, 2)
        crate((1.0, 1.6, 1.5), 2.2, 0.2, 3)
        for q, m in enumerate(('j_szafran', 'j_wino', 'j_teal')):
            silk((-1.7 + q * 0.95, 1.2, 2.2), 3.0, 0.48, 1.55, m, False)
        # bowsprit, a carved lantern-fish head, rudder, tiller
        limb('belki2', (0, -13.0, 7.9), (0, -21.5, 12.4), 0.44, 0.2, 6)
        hull('pas2', [(0, -15.6, 11.0), (0.45, -15.7, 9.6), (-0.45, -15.7, 9.6), (0.4, -17.6, 10.3), (-0.4, -17.6, 10.3), (0, -16.7, 8.4), (0, -18.3, 9.1)])
        box('kadlub', (0, 15.8, 1.6), (0.36, 1.4, 6.6))
        beam('belki2', (0, 15.4, 9.0), (0.4, 11.4, 8.7), 0.3)
        # fore mast and the taller main mast
        fore = sail_on(-6.2, 28.5, 9.4, 24.4, 8.2, 6.4, 2.6, 1.1, 0)
        main_ = sail_on(6.0, 34.0, 11.4, 29.4, 8.8, 4.6, 3.2, 1.5, 3.6)
        tip = Vector((0, -21.2, 12.3))
        beam('lina', tip, fore(27.0), 0.14)
        beam('lina', fore(28.0), main_(33.0), 0.12)
        for i in range(4):          # a furled jib along the stay
            a, b = tip.lerp(fore(27.0), 0.08 + i * 0.13), tip.lerp(fore(27.0), 0.22 + i * 0.13)
            limb('zagiel2' if i % 2 else 'zagiel', a, b, (0.22, 0.4, 0.36, 0.26)[i], (0.42, 0.38, 0.28, 0.12)[i], 5)
        t = main_(33.4)
        face('j_teal', [t, t + Vector((0.7, 4.0, -0.7)), t - Vector((0, 0, 1.3))])
        face('j_teal', [t - Vector((0, 0, 1.3)), t + Vector((0.7, 4.0, -0.7)), t])
        # lanterns: stern, bow, waist; barrels, a coffer
        for sx in (-1, 1):
            beam('metal', (sx * 3.4, 14.8, 9.8), (sx * 3.4, 15.0, 11.8), 0.18)
            lantern((sx * 3.4, 15.0, 12.5), 1.4, 210)
        beam('metal', (3.3, -10.8, 7.6), (3.3, -10.8, 9.2), 0.15)
        lantern((3.3, -10.8, 9.8), 1.15, 170)
        beam('metal', (4.9, 1.0, 5.6), (4.9, 1.0, 7.2), 0.15)
        lantern((4.9, 1.0, 7.8), 1.05, 170)
        barrel((-3.6, 5.4, 3.6), 2.4, 0.95)
        barrel((-3.4, -6.8, 3.6), 2.4, 0.95)
        coffer((-2.0, 11.0, 6.85), 0.5, 1.0)


def rowboat():
    """A small rowing boat on the open water: thwarts, shipped oars, a lantern on a bow stick, two sacks."""
    global G
    G = 'lodka'
    with place((34.8, -0.6, -1.0), rz=0.75):
        S = [(-4.4, 0.15, 1.75, 0.5), (-2.4, 1.25, 1.3, -0.45), (0.4, 1.6, 1.15, -0.6), (3.4, 1.15, 1.45, -0.35)]
        for (y0, w0, z0, k0), (y1, w1, z1, k1) in zip(S, S[1:]):
            for sx in (-1, 1):
                hull('kadlub2', [(sx * w0, y0, z0), (sx * w1, y1, z1), (sx * (w0 - 0.14), y0, z0), (sx * (w1 - 0.14), y1, z1),
                                 (sx * w0 * 0.55, y0, k0), (sx * w1 * 0.55, y1, k1), (sx * w0 * 0.5, y0, k0 + 0.16), (sx * w1 * 0.5, y1, k1 + 0.16)])
                beam('pas2', (sx * w0, y0, z0 + 0.05), (sx * w1, y1, z1 + 0.05), 0.16, 0.3)
            hull('deski2', [(sx * w * 0.6, y, k + d) for y, w, k in ((y0, w0, k0), (y1, w1, k1)) for sx in (-1, 1) for d in (0, 0.2)])
        slab('kadlub', [(-1.15, 3.4, 1.45), (1.15, 3.4, 1.45), (0.65, 3.4, -0.35), (-0.65, 3.4, -0.35)], (0, 0.2, 0))
        for y, w in ((-1.6, 2.0), (1.4, 2.3)):
            box('deski3', (0, y, 0.8), (w, 0.7, 0.16))
        for sx in (-1, 1):
            beam('deski3', (sx * 0.7, -2.6, 1.35), (sx * 1.0, 3.9, 1.72), 0.17)
            box('deski3', (sx * 1.03, 4.6, 1.76), (0.5, 1.6, 0.1), (0.04, 0, 0))
        beam('metal', (0, -3.7, 1.0), (0, -3.9, 3.2), 0.13)
        lantern((0, -3.9, 3.8), 1.0, 170)
        sack((0.1, 0.1, -0.35), 0.75, (0, 0, 0.4), 3)


# ---------------------------------------------------------------- the crane
CR = (13.2, 26.6)
TIP = Vector((18.6, 8.6, 34.2))


def crane():
    global G
    G = 'dzwig'
    cx, cy = CR
    foot, head = 3.6, 2.4
    # four splayed legs, girts, one zig-zag brace per side (never an X)
    legs = []
    for sx, sy in ((-1, -1), (1, -1), (1, 1), (-1, 1)):
        a, b = Vector((cx + sx * foot, cy + sy * foot, -0.6)), Vector((cx + sx * head, cy + sy * head, Z3 - 0.3))
        limb('belki', a, b, 0.62, 0.46, 6)
        legs.append((a, b))
    lev = (0.04, 0.34, 0.56, 0.78, 0.97)
    for q in range(4):
        (a0, b0), (a1, b1) = legs[q], legs[(q + 1) % 4]
        for k, u in enumerate(lev[1:]):
            beam('belki2', a0.lerp(b0, u), a1.lerp(b1, u), 0.34, 0.5)
        for k in range(1, 4):
            u, v = lev[k], lev[k + 1]
            s0, s1 = ((a0, b0), (a1, b1)) if (k + q) % 2 else ((a1, b1), (a0, b0))
            beam('belki2', s0[0].lerp(s0[1], u), s1[0].lerp(s1[1], v), 0.3, 0.36)
    # the lookout platform (level 3) with rails, a shingled hat
    for i in range(6):
        box('deski' if i % 2 else 'deski3', (cx, cy - 2.75 + i * 1.1, Z3 - 0.08), (6.6, 1.02, 0.3))
    for sx, sy in ((-1, -1), (1, -1), (1, 1), (-1, 1)):
        limb('belki2', (cx + sx * 3.0, cy + sy * 3.0, Z3), (cx + sx * 2.7, cy + sy * 2.7, 31.5), 0.24, 0.2, 5)
    beam('belki2', (cx - 3, cy - 3, Z3 + 2.6), (cx + 3, cy - 3, Z3 + 2.6), 0.22)
    for i in range(4):
        with place((cx, cy, 0), rz=i * math.pi / 2):
            for m, z0, z1, r0, r1 in (('pas', 31.2, 32.5, 3.9, 2.5), ('j_teal', 32.3, 34.4, 2.75, 0.25)):
                hull(m, [(-r0, -r0, z0), (r0, -r0, z0), (r1, -r1, z1), (-r1, -r1, z1), (-r0, -r0, z0 + 0.25), (r0, -r0, z0 + 0.25),
                         (0, 0, z0 + 0.4)])
    lantern((cx, cy, 30.1), 1.2, 260, hang=1.2)
    for i in range(3):          # the half-way platform (level 2) for the lower bridge
        box('deski' if i % 2 else 'deski3', (cx, cy - 1.8 + i * 1.8, Z2 - 0.1), (6.4, 1.7, 0.3))
    # the treadwheel on the plaza side of the legs: a walked drum with spokes and treads
    with place((cx - 0.1, cy, 5.1)):
        W = Matrix.Rotation(math.pi / 2, 4, 'Y')
        for sx in (-1, 1):
            ring('deski2', (0, 0, 0), 4.3, 0.5, 0.36, 14, Matrix.Translation((sx * 1.55, 0, 0)) @ W)
            for k in range(3):
                a = k * math.pi / 3 + 0.3
                d = Vector((0, math.cos(a), math.sin(a)))
                beam('belki2', d * -4.0 + Vector((sx * 1.55, 0, 0)), d * 4.0 + Vector((sx * 1.55, 0, 0)), 0.26, 0.34)
        for k in range(14):
            a = 2 * math.pi * (k + 0.5) / 14
            box('deski3', (0, 4.0 * math.cos(a), 4.0 * math.sin(a)), (2.9, 1.5, 0.16), (a + math.pi / 2, 0, 0))
        cyl('belki', (-3.0, 0, 0), 0.45, 6.0, 7, None, (0, math.pi / 2, 0))
        cyl('lina', (1.9, 0, 0), 0.75, 0.9, 8, None, (0, math.pi / 2, 0))
    # slanted boom: two spars that meet at the big sheave, rungs between them, stays from the tower's head
    d = Vector((TIP.x - cx, TIP.y - cy, 0)).normalized()
    side = Vector((-d.y, d.x, 0))
    root = Vector((cx, cy, 0)) + d * 2.4 + Vector((0, 0, 18.5))
    for s in (-1, 1):
        limb('belki2', root + side * s * 1.9, TIP + side * s * 0.45, 0.46, 0.3, 6)
        rope(Vector((cx, cy, 31.2)) + side * s * 1.6 + d * 2.4, TIP + side * s * 0.4, 0.15, 2, 0.14)
    beam('belki', root - side * 2.4, root + side * 2.4, 0.55)
    for u in (0.2, 0.4, 0.6, 0.8):
        q = root.lerp(TIP, u)
        w = 1.9 + (0.45 - 1.9) * u
        beam('belki', q - side * w, q + side * w, 0.24)
    Q = Matrix.Translation(TIP) @ side.to_track_quat('Z', 'Y').to_matrix().to_4x4()
    ring('zloto', (0, 0, 0), 1.1, 0.4, 0.36, 10, Q)
    hull('metal', [(0.55 * math.cos(a), 0.55 * math.sin(a), z) for a in [i * math.pi / 3 for i in range(6)] for z in (-0.6, 0.6)], Q)
    # hoist rope: drum -> tower head sheave -> boom sheave -> block -> net
    beam('lina', (cx + 2.3, cy, 5.8), root + Vector((0, 0, 0.6)), 0.16)
    beam('lina', root + Vector((0, 0, 0.6)), TIP + Vector((0, 0, 1.0)), 0.16)
    drop = TIP + d * 1.0
    net = Vector((drop.x, drop.y, 14.6))
    for s in (-0.28, 0.28):
        beam('lina', drop + side * s, net + side * s + Vector((0, 0, 5.2)), 0.13)
    hull('belki', [net + side * a + d * b + Vector((0, 0, z)) for a in (-0.6, 0.6) for b in (-0.35, 0.35) for z in (4.1, 5.4)])
    ring('zloto', (0, 0, 0), 0.55, 0.2, 0.9, 8, Matrix.Translation(net + Vector((0, 0, 4.7))) @ d.to_track_quat('Z', 'Y').to_matrix().to_4x4())
    beam('metal', net + Vector((0, 0, 4.1)), net + Vector((0, 0, 3.4)), 0.24)
    # the full net: crates, a barrel, silk rolls bulging in a wide mesh bag
    G = 'siec'
    with place(net, rz=0.4):
        crate((-1.15, -1.0, -2.1), 2.3, 0.1, 1)
        crate((1.2, -0.85, -2.2), 2.3, -0.12, 2)
        crate((0.25, 1.35, -2.1), 2.3, 0.5, 3)
        crate((0.1, -0.2, 0.25), 2.4, 0.7, 5)
        barrel((-1.75, 0.8, -1.7), 2.5, 0.9, (0.1, 0.15, 0))
        silk((0.5, 1.45, 0.3), 3.6, 0.45, 0.3, 'j_wino')
        silk((-0.5, -1.65, 0.3), 3.6, 0.45, -0.2, 'j_szafran')
        prof = [(0.0, -2.75), (2.3, -2.6), (3.3, -1.9), (3.15, 0.35), (2.35, 1.9), (0.95, 2.9), (0.12, 3.5)]
        n = 8
        def np(k, j):
            a = 2 * math.pi * (k + 0.5 * (j % 2)) / n
            return Vector((prof[j][0] * math.cos(a), prof[j][0] * math.sin(a), prof[j][1]))
        for k in range(n):
            for j in range(1, 5):          # diamond mesh
                beam('siec', np(k, j), np(k, j + 1), 0.13)
                beam('siec', np(k, j), np(k - 1 if j % 2 == 0 else k + 1, j + 1), 0.13)
            beam('siec', np(k, 5), np(k, 6), 0.13)
            if k % 2:
                beam('siec', np(k, 1), Vector((0, 0, -2.75)), 0.13)


# ---------------------------------------------------------------- galleries
def gallery(r0, r1, a0, a1, z, posts=None, rail=True, gaps=(), brackets=False, m=('deski', 'deski2', 'deski3'), base=0.0):
    """An arc of radial planks between the angles, an edge beam, posts (or wall brackets) and a rope-and-pole rail."""
    rm = (r0 + r1) / 2
    n = max(2, int(math.radians(a1 - a0) * rm / 2.6))
    rr = random.Random(int(a0 * 7 + z * 13))
    for i in range(n):
        u0, u1 = a0 + (a1 - a0) * (i + 0.03) / n, a0 + (a1 - a0) * (i + 0.97) / n
        ri, ro = r0 - rr.uniform(0, 0.45), r1
        slab(m[rr.randrange(len(m))], [P(ri, u0, z), P(ri, u1, z), P(ro, u1, z), P(ro, u0, z)], (0, 0, -0.3))
    k = max(1, int(round(math.radians(a1 - a0) * r0 / 9.6)))
    an = [a0 + (a1 - a0) * i / k for i in range(k + 1)]
    an[0] += 0.8
    an[-1] -= 0.8
    for i, a in enumerate(an):
        p = P(r0 + 0.35, a)
        if posts:
            limb('belki', p + Vector((0, 0, base - 0.4)), p + Vector((0, 0, z - 0.3)), 0.44, 0.38, 5)
            beam('belki2', p + Vector((0, 0, z - 2.5)), P(r0 + 2.8, a, z - 0.5), 0.32, 0.4)
        if brackets:
            beam('belki', P(r1, a, z - 3.4), P(r0 + 0.5, a, z - 0.6), 0.42, 0.5)
        beam('belki', P(r0 + 0.1, a, z - 0.55), P(r1, a, z - 0.55), 0.42, 0.5)
        if i < k:
            beam('belki', P(r0 + 0.35, a, z - 0.6), P(r0 + 0.35, an[i + 1], z - 0.6), 0.42, 0.55)
    if rail:
        nr = max(2, int(math.radians(a1 - a0) * r0 / 4.6))
        for i in range(nr + 1):
            a = a0 + 0.8 + (a1 - a0 - 1.6) * i / nr
            b = a0 + 0.8 + (a1 - a0 - 1.6) * (i + 1) / nr
            mid = (a + b) / 2
            limb('belki2', P(r0 + 0.2, a, z - 0.2), P(r0 + 0.15, a, z + 3.0 + rr.uniform(-0.15, 0.2)), 0.22, 0.18, 4)
            if i < nr and not any(g0 < mid < g1 for g0, g1 in gaps):
                beam('deski2', P(r0 + 0.18, a, z + 2.8), P(r0 + 0.18, b, z + 2.8), 0.2, 0.3)
                rope(P(r0 + 0.18, a, z + 1.5), P(r0 + 0.18, b, z + 1.35), 0, 1, 0.13)


def ladder(a, b, w=1.7, m='belki2'):
    a, b = Vector(a), Vector(b)
    d = (b - a)
    side = Vector((-d.y, d.x, 0))
    side = side.normalized() if side.length > 0.05 else Vector((-a.y, a.x, 0)).normalized()
    top = b + d.normalized() * 1.6
    for s in (-1, 1):
        beam(m, a + side * s * w / 2, top + side * s * w / 2, 0.28)
    n = int(d.length / 1.3)
    for i in range(1, n + 1):
        q = a.lerp(b, i / (n + 0.4))
        beam('deski3', q - side * w / 2, q + side * w / 2, 0.2)


def rope_bridge(a, b, sag, w=2.6, seed=1, pennants=True):
    a, b = Vector(a), Vector(b)
    rr = random.Random(seed)
    L = (b - a).length
    d = (b - a).normalized()
    side = Vector((-d.y, d.x, 0)).normalized()
    f = lambda u: a.lerp(b, u) - Vector((0, 0, sag * 4 * u * (1 - u)))
    n = int(L / 1.55)
    for i in range(n):
        q = f((i + 0.5) / n)
        t = f((i + 1) / n) - f(i / n)
        box(('deski', 'deski2', 'deski3')[rr.randrange(3)], q, (1.3, w + rr.uniform(-0.3, 0.4), 0.2),
            (0, -math.atan2(t.z, Vector((t.x, t.y)).length), math.atan2(d.y, d.x) + rr.uniform(-0.05, 0.05)))
    k = max(4, round(L / 5.6))
    for s in (-1, 1):
        o = side * s * w / 2
        for i in range(k):
            u0, u1 = i / k, (i + 1) / k
            up = lambda u: Vector((0, 0, 2.9 - 0.5 * math.sin(math.pi * u)))
            beam('lina', f(u0) + o, f(u1) + o, 0.18)
            beam('lina', f(u0) + o + up(u0), f(u1) + o + up(u1), 0.2)
            if i:
                beam('lina', f(u0) + o, f(u0) + o + up(u0), 0.11)
            if pennants and s == -1:
                for j in range(2):
                    u = (i + 0.3 + j * 0.45) / k
                    q = f(u) + o + up(u)
                    slab(('j_teal', 'j_szafran', 'j_wino', 'plotno')[(i * 2 + j) % 4],
                         [q - d * 0.42, q + d * 0.42, q - Vector((0, 0, 1.15))], side * 0.07)


def stairs(a, b, w, n, posts=()):
    """A straight flight with treads, two strings, posts and handrails; `posts` = where a prop stands under it."""
    a, b = Vector(a), Vector(b)
    d = Vector((b.x - a.x, b.y - a.y, 0)).normalized()
    side = Vector((-d.y, d.x, 0))
    run = Vector((b.x - a.x, b.y - a.y, 0)).length
    rz = math.atan2(d.y, d.x)
    for i in range(n):
        q = a.lerp(b, (i + 0.5) / n)
        box('deski3' if i % 2 else 'deski', (q.x, q.y, a.z + (i + 1) * (b.z - a.z) / n - 0.14), (run / n + 0.15, w, 0.28), (0, 0, rz))
    for s in (-1, 1):
        o = side * s * (w / 2 - 0.05)
        beam('belki', a + o + Vector((0, 0, -0.2)), b + o + Vector((0, 0, -0.5)), 0.4, 0.75)
        for u in (0.02, 0.35, 0.68, 1.0):
            q = a.lerp(b, u) + o
            limb('belki2', q, q + Vector((0, 0, 3.2)), 0.22, 0.18, 4)
        beam('deski2', a + o + Vector((0, 0, 3.0)), b + o + Vector((0, 0, 3.0)), 0.22, 0.3)
    for u, z in posts:
        q = a.lerp(b, u)
        limb('belki', (q.x, q.y, z), (q.x, q.y, q.z - 0.6), 0.42, 0.42, 6)


ST1 = ((-14.6, 32.0, 0.0), (-28.8, 22.4, Z1))        # floor -> level 1
ST2 = (P(38.5, 224, Z1), P(38.9, 201.5, Z2))         # level 1 -> level 2, up to the cabin's door


def galleries():
    global G
    # left wall: level 1 runs all round under the cabin, level 2 meets its doors, level 3 its poop deck
    G = 'galeria_1'
    gallery(36.9, 44.4, 111, 249, Z1, posts=True, gaps=((139, 147),))
    G = 'galeria_2'
    gallery(40.3, 44.4, 111, 169, Z2, posts=True, base=Z1)
    gallery(40.3, 44.4, 191, 249, Z2, posts=True, base=Z1, gaps=((196, 204), (243, 252)))
    G = 'galeria_3'
    gallery(41.2, 44.4, 111, 169, Z3, posts=True, base=Z2, gaps=((108, 117), (147, 153)))
    gallery(41.2, 44.4, 191, 214, Z3, posts=True, base=Z2)
    # right wall over the lagoon: level 1 with the nooks, level 2 to the way in, level 3 for the crane's bridge
    G = 'galeria_prawa'
    gallery(38.6, 44.4, -31, 25, Z1, brackets=True, gaps=((-31, -25), (-5, 0)))
    gallery(40.3, 44.4, -69, 29, Z2, brackets=True, gaps=((-72, -61), (-5, 0), (6, 13), (23, 30)))
    gallery(41.2, 44.4, 5, 27, Z3, brackets=True, gaps=((6, 12), (20, 28)))
    G = 'schody'
    stairs(*ST1, 3.8, 11, ((0.62, -0.3),))
    stairs(*ST2, 2.9, 10)
    # ladders (TrussParts in the game)
    ladder(P(39.6, 150, Z2), P(41.0, 150, Z3))
    ladder(P(36.6, -28, 0), P(38.4, -28, Z1))
    ladder(P(38.9, -3, Z1), P(40.1, -3, Z2))
    ladder(P(40.0, 9, Z2), P(41.0, 9, Z3))
    ladder((CR[0] + 1.4, CR[1] - 5.4, 0.2), (CR[0] + 1.4, CR[1] - 3.3, Z3))
    # rope bridges: over the way in, over the way out to the crane, and two long ones over the water
    G = 'mosty'
    rope_bridge(P(40.5, 246, Z2 - 0.05), P(40.5, -66, Z2 - 0.05), 1.7, seed=4)
    rope_bridge(P(41.4, 113.5, Z3 - 0.05), (CR[0] - 3.3, CR[1] + 0.6, Z3 - 0.05), 1.7, seed=6)
    rope_bridge((CR[0] + 3.2, CR[1] + 0.4, Z3 - 0.05), P(41.3, 24, Z3 - 0.05), 1.6, seed=7, pennants=False)
    rope_bridge((CR[0] + 3.4, CR[1] + 1.0, Z2 - 0.05), P(40.4, 26.5, Z2 - 0.05), 1.6, seed=8)


# ---------------------------------------------------------------- the boss's cabin: a ship's stern built into the wall
def cabin():
    global G
    G = 'kajuta'
    with place((-44.3, 0, Z2)):
        W = 8.6
        ys = [-W, -5.3, -1.8, 1.8, 5.3, W]
        xs = [9.4, 10.2, 10.6, 10.6, 10.2, 9.4]
        for i in range(8):
            y = -W + (i + 0.5) * 2 * W / 8
            box('deski2' if i % 2 else 'deski', (4.9, y, -0.05), (9.2, 2.05, 0.34))
        for i in range(5):
            y0, y1, x0, x1 = ys[i], ys[i + 1], xs[i], xs[i + 1]
            def F(u, z, o=0.0):
                lean = 0.10 * z
                return Vector((x0 + (x1 - x0) * u + lean + o, y0 + (y1 - y0) * u, z))
            def panel(m, z0, z1, o=0.0, t=0.4, u0=0.0, u1=1.0):
                slab(m, [F(u0, z0, o), F(u1, z0, o), F(u1, z1, o), F(u0, z1, o)], (-t, 0, 0))
            # the counter under the windows, curving in like a real stern
            low = [Vector((6.6, y0 * 0.66, -2.3)), Vector((6.6, y1 * 0.66, -2.3))]
            slab('rufa', [F(0, -0.1), F(1, -0.1), F(1, 0.1) * 1, low[1], low[0]], (-0.5, 0, 0.25))
            panel('rufa2', 0.0, 1.1)
            panel('pas', 1.1, 1.9, 0.08)
            panel('rufa2', 5.9, 6.6)
            panel('pas', 6.6, 7.3, 0.08)
            panel('rufa', 7.3, 8.4)
            # window: gilded frame, arched, two upright bars only
            panel('belki', 1.9, 5.9, -0.12, 0.3)
            G_ = [F(0.14, 2.2, 0.0), F(0.86, 2.2, 0.0), F(0.86, 4.7, 0.0), F(0.66, 5.5, 0.0), F(0.34, 5.5, 0.0), F(0.14, 4.7, 0.0)]
            G = 'swiatlo'
            slab('okno', G_, (-0.2, 0, 0))
            G = 'kajuta'
            for u in (0.38, 0.62):
                beam('zloto', F(u, 2.1, 0.06), F(u, 5.6, 0.06), 0.13)
            beam('zloto', F(0.08, 2.05, 0.1), F(0.92, 2.05, 0.1), 0.26, 0.34)
            beam('zloto', F(0.12, 4.75, 0.06), F(0.34, 5.6, 0.06), 0.2)
            beam('zloto', F(0.34, 5.6, 0.06), F(0.66, 5.6, 0.06), 0.2)
            beam('zloto', F(0.66, 5.6, 0.06), F(0.88, 4.75, 0.06), 0.2)
        for i in range(6):          # carved pilasters
            z0, z1 = Vector((xs[i] + 0.1, ys[i], -0.1)), Vector((xs[i] + 0.98, ys[i], 8.6))
            beam('belki2', z0, z1, 0.5, 0.55)
            blob('zloto', z0.lerp(z1, 0.66) + Vector((0.3, 0, 0)), (0.3, 0.36, 0.5), i, 7)
            hull('zloto', [Vector((xs[i] + 0.35, ys[i] + s * 0.32, -0.2)) for s in (-1, 1)] + [Vector((xs[i] + 0.1, ys[i] * 0.95, -1.5)), Vector((xs[i] - 0.4, ys[i], -0.3))])
        # taffrail: a carved crest over the windows with the gang's mark
        crest = [(-W - 0.3, 0), (-W - 0.1, 2.2), (-5.4, 2.6), (-2.8, 4.1), (0, 4.7), (2.8, 4.1), (5.4, 2.6), (W + 0.1, 2.2), (W + 0.3, 0)]
        for (y0, z0), (y1, z1) in zip(crest, crest[1:]):
            fx = lambda y: 11.35 - 0.0165 * y * y
            slab('rufa2', [(fx(y0), y0, 8.4), (fx(y1), y1, 8.4), (fx(y1) + 0.2, y1, 8.4 + z1), (fx(y0) + 0.2, y0, 8.4 + z0)], (-0.35, 0, 0))
            beam('zloto', (fx(y0) + 0.15, y0, 8.5 + z0), (fx(y1) + 0.15, y1, 8.5 + z1), 0.4, 0.5)
        with place((11.55, 0, 10.4), rz=math.pi / 2):
            mark(0, 2.3, 'zloto')
        for s in (-1, 1):
            with place((11.1, s * 5.6, 9.6), rz=math.pi / 2):
                mark(1, 1.1, 'zloto')
        # side walls with doorways onto the gallery
        for s in (-1, 1):
            for x0, x1, z0, z1, m in ((0.1, 0.9, 0, 8.4, 'rufa'), (4.9, 9.5, 0, 8.4, 'rufa'), (0.9, 4.9, 6.6, 8.4, 'rufa2')):
                box(m, ((x0 + x1) / 2, s * W, (z0 + z1) / 2), (x1 - x0, 0.4, z1 - z0))
            for x in (0.9, 4.9):
                box('belki2', (x, s * W, 3.4), (0.4, 0.66, 6.8))
            box('zloto', (2.9, s * (W + 0.05), 6.7), (4.5, 0.66, 0.35))
            G = 'swiatlo'
            box('okno', (7.2, s * (W + 0.18), 4.0), (1.7, 0.12, 2.2))
            G = 'kajuta'
            box('zloto', (7.2, s * (W + 0.2), 2.75), (2.3, 0.26, 0.3))
            box('zloto', (7.2, s * (W + 0.2), 5.2), (2.3, 0.26, 0.3))
        # poop deck (level 2), rails, the old wheel, stern lanterns
        for i in range(8):
            y = -W + (i + 0.5) * 2 * W / 8
            xe = 10.75 - 0.018 * y * y          # the planks end behind the curved taffrail
            box('deski3' if i % 2 else 'deski', ((0.1 + xe) / 2, y, Z3 - Z2 - 0.16), (xe - 0.1, 2.05, 0.32))
        with place((6.2, 0, Z3 - Z2)):
            box('belki2', (-0.7, 0, 1.3), (0.8, 0.8, 2.6))
            M = Matrix.Translation((0, 0, 2.9)) @ Matrix.Rotation(math.pi / 2, 4, 'Y')
            ring('kadlub2', (0, 0, 0), 1.5, 0.28, 0.3, 10, M)
            for k in range(5):
                a = k * math.pi / 5 + 0.2
                v = Vector((0, math.cos(a), math.sin(a)))
                beam('zloto', Vector((0, 0, 2.9)) - v * 2.0, Vector((0, 0, 2.9)) + v * 2.0, 0.17)
            cyl('zloto', (-0.3, 0, 2.9), 0.35, 0.6, 6, None, (0, math.pi / 2, 0))
        for y in (-8.0, 8.0):
            beam('zloto', (10.6, y, 10.4), (10.9, y, 11.9), 0.24)
            lantern((10.9, y, 12.7), 1.45, 210)
        # bed, desk and coffer inside, seen through the doors; posts and knees under the stern
        box('j_wino', (3.0, 0, 0.9), (4.2, 3.4, 1.1))
        box('belki2', (0.7, 0, 1.6), (0.4, 3.6, 2.8))
        LIGHTS.append((tuple(XF @ Vector((4.5, 0, 5.6))), 260, (1.0, 0.62, 0.3)))
        for s in (-1, 1):
            # knees from the lower gallery's edge up to the stern, a lantern on each
            limb('belki', (7.4, s * 6.6, -Z1 - 0.3), (7.4, s * 6.6, -0.3), 0.6, 0.5, 6)
            limb('belki', (7.4, s * 6.6, -Z2 - 0.3), (7.4, s * 6.6, -Z1), 0.66, 0.6, 6)
            beam('belki2', (7.5, s * 6.6, -4.2), (9.7, s * 6.0, -0.4), 0.5, 0.65)
            beam('belki2', (7.4, s * 6.6, -3.6), (7.4, s * 3.0, -0.9), 0.42, 0.55)
            beam('belki', (0.2, s * 6.6, -0.6), (9.2, s * 6.6, -0.6), 0.5, 0.6)
            lantern((8.3, s * 6.6, -4.6), 1.05, 190)


# ---------------------------------------------------------------- life: tables, maps, washing, nooks
def life():
    global G
    G = 'zycie'
    # the counting table under the cabin: coins in piles, a scale, ledgers, coffers
    with place((-32.0, 0, 0)):
        box('deski3', (0, 0, 2.75), (3.4, 7.4, 0.32))
        for y in (-2.9, 2.9):
            box('belki2', (0, y, 1.3), (2.6, 0.45, 2.6))
        rr = random.Random(6)
        for i in range(15):
            x, y = rr.uniform(-1.2, 1.3), rr.uniform(-3.2, 1.3)
            cyl('moneta', (x, y, 2.9), 0.27, rr.uniform(0.2, 1.0), 6)
        cyl('moneta', (0.3, -1.0, 2.9), 1.0, 0.75, 8, 0.2)
        beam('zloto', (-0.2, 2.2, 2.9), (-0.2, 2.2, 4.7), 0.16)
        beam('zloto', (-0.2, 1.3, 4.5), (-0.2, 3.1, 4.8), 0.13)
        for y, z in ((1.3, 3.6), (3.1, 3.9)):
            cyl('zloto', (-0.2, y, z), 0.25, 0.18, 7, 0.5)
            for s in (-1, 1):
                beam('metal', (-0.2, y + s * 0.4, z + 0.15), (-0.2, y, z + 0.85 + (0.0 if y < 2 else 0.05)), 0.05)
        box('j_teal', (0.9, 2.4, 3.05), (1.0, 1.3, 0.3), (0, 0, 0.3))
        lantern((-1.1, -3.1, 3.5), 0.8, 90)
        for y in (-2.0, 1.4):
            cyl('belki2', (2.6, y, 0), 0.7, 1.6, 6, 0.6)
    coffer((-33.8, 5.8, 0), 1.9, 1.2, True)
    coffer((-33.6, -6.0, 0), 1.2, 1.15, True)
    coffer((-35.6, -8.4, 0), 0.9, 1.1)
    coffer((-35.6, 8.6, 0), 2.2, 1.1)
    for x, y, z in ((-31.4, 6.0, 0.1), (-31.6, -6.6, 0.1)):
        cyl('moneta', (x, y, 0), 0.9, 0.4, 7, 0.25)
    # the map wall: a big board on the rock with charts, pins and threads; on the front left
    with place(P(38.9, 209, 0), rz=math.radians(209 - 90)):     # local -Y faces the hall
        box('belki2', (0, 0.1, 4.6), (9.4, 0.4, 5.4))
        for z in (1.9, 7.3):
            box('belki', (0, -0.05, z), (9.9, 0.55, 0.4))
        sheets = ((-2.6, 4.9, 3.6, 3.4, 0.03), (1.4, 5.5, 3.4, 2.4, -0.05), (3.5, 3.4, 1.9, 2.2, 0.08), (0.7, 3.1, 2.6, 1.7, 0.04), (3.9, 5.9, 1.2, 1.5, -0.1))
        for x, z, w, h, r_ in sheets:
            box('papier', (x, -0.16, z), (w, 0.1, h), (0, r_, 0))
        # coast lines, islands and a dotted course
        pts = [(-4.0, 6.0), (-3.4, 5.3), (-3.6, 4.6), (-2.8, 4.1), (-2.5, 3.5)]
        for a, b in zip(pts, pts[1:]):
            beam('pas', (a[0], -0.24, a[1]), (b[0], -0.24, b[1]), 0.1, 0.2)
        for x, z, s in ((-1.7, 5.5, 0.35), (-1.3, 4.3, 0.28), (1.1, 5.6, 0.5), (2.3, 5.2, 0.3)):
            cyl('zielen', (x, -0.2, z), s, 0.1, 5, None, (math.pi / 2, 0, 0))
        for x, z in ((-3.0, 5.6), (-2.5, 5.2), (-2.1, 4.8), (-1.8, 4.4), (0.2, 5.9), (0.6, 5.0), (1.7, 5.0), (2.0, 5.9), (0.2, 3.1), (0.8, 3.3), (1.3, 3.0)):
            box('j_wino', (x, -0.24, z), (0.2, 0.1, 0.2), (0, 0.6, 0))
        beam('j_wino', (-1.8, -0.32, 4.4), (0.2, -0.32, 5.9), 0.06)
        beam('j_wino', (2.0, -0.32, 5.9), (3.3, -0.32, 3.8), 0.06)
        lantern((-5.6, -0.9, 6.0), 0.9, 120, hang=1.4)
    # the card table: a barrel top, cards, mugs, stools
    with place((-24.4, -26.0, 0)):
        barrel((0, 0, 0), 2.4, 1.15)
        cyl('deski3', (0, 0, 2.4), 2.1, 0.28, 9)
        for i in range(9):
            a = i * 0.7
            box('papier' if i % 3 else 'j_nieb', (1.25 * math.cos(a) * (0.5 + 0.5 * (i % 2)), 1.25 * math.sin(a) * (0.5 + 0.5 * (i % 2)), 2.71 + 0.01 * i),
                (0.42, 0.62, 0.05), (0, 0, a * 1.7))
        for a in (0.5, 2.4, 4.4):
            cyl('metal', (1.6 * math.cos(a), 1.6 * math.sin(a), 2.68), 0.24, 0.5, 6)
            cyl('belki2', (3.3 * math.cos(a + 0.3), 3.3 * math.sin(a + 0.3), 0), 0.75, 1.7, 6, 0.62)
        cyl('moneta', (0.1, 0.2, 2.68), 0.55, 0.28, 7, 0.2)
        cyl('plotno', (-0.9, 0.9, 2.68), 0.16, 0.7, 5, 0.12)
        G = 'swiatlo'
        cyl('ogien', (-0.9, 0.9, 3.38), 0.11, 0.35, 4, 0.0)
        G = 'zycie'
        LIGHTS.append((tuple(XF @ Vector((-0.4, 0.4, 4.4))), 70, (1.0, 0.6, 0.28)))
    # the drying line along the front-left gallery: small shirts, socks, a striped blanket, pegged by their hems
    a, b = P(36.8, 226.5, 15.6), P(36.8, 245, 15.6)
    for p in (a, b):
        beam('belki2', p + Vector((0, 0, 0.2)), P(37.4, math.degrees(math.atan2(p.y, p.x)), Z1), 0.24)
    d = (b - a).normalized()
    L = (b - a).length
    rope(a, b, 0.5, 5, 0.1)
    line = lambda s: a + d * s - Vector((0, 0, 0.5 * 4 * (s / L) * (1 - s / L)))
    nrm = Vector((-d.y, d.x, 0)) * 0.1
    def cloth(m, s, pts):
        slab(m, [line(s + u) + Vector((0, 0, v)) for u, v in pts], nrm)
    def shirt(m, s, k=1.0):
        cloth(m, s, [(0, 0.05), (1.5 * k, 0.05), (1.45 * k, -2.0 * k), (0.05, -2.0 * k)])
        cloth(m, s, [(0, 0.05), (0, -0.55 * k), (-0.75 * k, -1.35 * k), (-1.05 * k, -0.95 * k)])
        cloth(m, s, [(1.5 * k, 0.05), (1.5 * k, -0.55 * k), (2.25 * k, -1.35 * k), (2.55 * k, -0.95 * k)])
    shirt('plotno', 1.3)
    cloth('j_szafran', 4.3, [(0, 0.05), (0.5, 0.05), (0.5, -1.1), (0, -1.1)])
    cloth('j_szafran', 5.0, [(0, 0.05), (0.5, 0.05), (0.5, -1.1), (0, -1.1)])
    for i in range(4):
        cloth('j_nieb' if i % 2 else 'plotno', 5.9 + i * 0.6, [(0, 0.05), (0.6, 0.05), (0.6, -2.5), (0, -2.5)])
    shirt('j_teal', 9.6, 0.95)
    # sleeping nooks on the right gallery over the lagoon: box bunks with curtains and a small light
    G = 'legowiska'
    for k, a in enumerate((-24, -10, 4, 18)):
        with place(P(42.5, a, Z1), rz=math.radians(a - 90)):     # local -Y faces the hall, X along the wall
            for x in (-3.0, 3.0):
                box('belki2', (x, 0, 3.0), (0.4, 2.9, 6.0))
            box('kadlub2', (0, 1.3, 3.0), (6.0, 0.3, 6.0))
            hull('rufa', [(sx * 3.4, y, z) for sx in (-1, 1) for y, z in ((-1.9, 5.9), (-1.9, 6.2), (1.5, 6.9), (1.5, 7.2))])
            box('deski2', (0, -0.1, 0.9), (5.7, 2.6, 0.9))
            box('deski2', (0, -1.45, 1.2), (5.7, 0.2, 0.9))
            box(('j_nieb', 'j_wino', 'zielen', 'j_fiolet')[k], (0.6, -0.1, 1.55), (4.3, 2.4, 0.5))
            blob('plotno', (-2.2, -0.1, 1.75), (0.65, 0.95, 0.4), k, 8)
            cm = ('j_szafran', 'j_teal', 'j_wino', 'plotno')[k]
            for x, w in ((2.4, 0.5), (1.85, 0.42), (1.35, 0.36)):
                hull(cm, [(x + s * w * 0.55, -1.75 + 0.1 * q, z) for s in (-1, 1) for q in (-1, 1) for z in (5.9,)] +
                     [(2.55 + s * w * 0.4, -1.75 + 0.12 * q, 3.4) for s in (-1, 1) for q in (-1, 1)])
            hull(cm, [(2.6 + s * 0.42, -1.75 + 0.2 * q, z) for s in (-1, 1) for q in (-1, 1) for z in (3.4, 1.7)])
            lantern((-1.6, -0.6, 4.7), 0.62, 130, hang=0.7)
    # hammocks under the back-left gallery
    G = 'zycie'
    for k, a in enumerate((119, 127)):
        p, q = P(37.8, a - 2.6, 4.6), P(43.4, a + 2.4, 4.8)
        n = 5
        prev = None
        for i in range(n + 1):
            u = i / n
            c = p.lerp(q, u) - Vector((0, 0, 1.5 * 4 * u * (1 - u)))
            e = (q - p).normalized()
            s = Vector((-e.y, e.x, 0)) * (0.15 + 1.15 * math.sin(math.pi * u))
            if prev:
                slab(('j_teal', 'j_szafran')[k], [prev[0] - prev[1], prev[0] + prev[1], c + s, c - s], (0, 0, -0.14))
            prev = (c, s)
    # the look-out over the way in: a telescope on a post, a stool
    limb('zloto', P(42.4, -52, Z2 + 3.2), P(39.6, -53, Z2 + 3.7), 0.22, 0.32, 7)
    beam('belki2', P(41.4, -52.4, Z2), P(41.4, -52.4, Z2 + 3.3), 0.2)


def goods():
    global G
    G = 'kontrabanda'
    # front right of the way in: the big stack
    for x, y, s, rz, k in ((16.0, -36.4, 3.0, 0.3, 1), (19.6, -34.0, 3.0, 0.75, 2), (23.2, -31.0, 2.8, 0.6, 6)):
        crate((x, y, 0), s, rz, k)
    crate((17.6, -35.2, 3.0), 2.7, 0.5, 3)
    crate((21.4, -32.4, 3.0), 2.5, 0.9, 4)
    with place((19.0, -28.6, 0), rz=0.7):
        for x, z in ((-1.2, 1.1), (1.2, 1.1), (0, 3.15)):
            barrel((x, 1.4, z), 2.8, 1.1, (math.pi / 2, 0, 0))
    for i in range(6):
        oil((13.4 + (i % 3) * 1.2, -32.6 + (i // 3) * 1.2, 0), 0.9, i)
    # front left beside the way in, before the gallery
    crate((-14.2, -36.6, 0), 2.9, -0.3, 2)
    crate((-14.0, -36.4, 2.9), 2.3, 0.2, 1)
    crate((-17.6, -34.6, 0), 2.6, 0.5, 5)
    barrel((-20.6, -32.4, 0), k=4)
    sack((-18.6, -31.8, 0), 1.1, (0, 0, 0.4), 3)
    sack((-22.6, -30.6, 0), 1.0, (0, 0, 1.4), 4)
    # left wall under the gallery: silk racks either side of the counting table, barrels
    silk_stack((-35.4, -14.0, 0), 1.95, ('j_teal', 'j_szafran', 'j_wino', 'j_nieb', 'j_fiolet'), 4.4, 0.62)
    silk_stack((-35.0, 14.8, 0), 1.2, ('j_fiolet', 'j_wino', 'j_szafran', 'j_teal'), 4.4, 0.62)
    crate((-32.6, 19.4, 0), 2.8, 0.5, 3)
    crate((-32.6, 19.4, 2.8), 2.2, 0.9, 6)
    barrel((-22.6, 31.6, 0), k=1)
    barrel((-19.8, 33.4, 0), k=2)
    # beside the way out, behind the crane
    crate((14.0, 35.6, 0), 3.0, 0.3, 5)
    crate((17.6, 33.4, 0), 2.7, -0.4, 2)
    crate((14.6, 35.2, 3.0), 2.2, 0.0, 4)
    # goods up on the galleries
    G = 'ladunek_gora'
    crate(P(42.4, 157, Z1), 2.3, 0.2, 3)
    barrel(P(42.4, 234, Z1), 2.4, 0.95, k=2)
    crate(P(42.8, 239, Z1), 2.3, 0.2, 4)
    crate(P(43.0, 128, Z2), 2.1, 0.1, 1)
    barrel(P(43.0, 211, Z2), 2.2, 0.85, k=3)
    coffer(P(43.0, 17, Z3), 2.0, 0.9)


def lamps():
    """Lanterns hanging from the galleries' edges and on posts by both openings (brackets point AWAY from the way)."""
    global G
    G = 'latarnie'
    for a, z in ((120, Z1), (236, Z1), (120, Z2), (140, Z2), (230, Z2)):
        r = 36.4 if z == Z1 else 39.8
        beam('belki2', P(r + 0.9, a, z - 0.8), P(r - 0.3, a, z - 0.8), 0.22)
        lantern(P(r, a, z - 2.5), 1.1, 190, hang=0.6)
    for a in (118, 206):
        lantern(P(43.4, a, Z3 - 2.6), 1.0, 170, hang=1.0)
    for a, z in ((-58, Z2), (-34, Z2), (22.5, Z3)):
        lantern(P(39.9 if z == Z2 else 40.8, a, z - 2.6), 1.1, 190, hang=1.4)
    for x, y in ((-11.0, -41.0), (11.4, -40.8), (-11.0, 41.0), (11.4, 40.8)):
        limb('belki', (x, y, -0.4), (x, y, 7.6), 0.36, 0.28, 6)
        sx = -1 if x < 0 else 1
        beam('belki2', (x, y, 7.2), (x + sx * 1.1, y, 8.0), 0.24)
        lantern((x + sx * 1.05, y, 6.4), 1.1, 200, hang=0.6)
    for y, h in ((-6.8, 3.4), (11.6, 3.2), (19.6, 4.2)):
        lantern((quay_x(y) + 0.2, y, h + 0.75), 1.05, 150)


# ---------------------------------------------------------------- rock: stalactites, a column, the glowing crack
CC = (24.0, 17.0)
CRACK = [(CC[0] + x * 1.9, CC[1] + y * 1.3) for x, y in ((-3.6, 1.3), (-1.7, 0.0), (-0.2, 0.5), (1.9, -1.2), (3.6, -1.6), (2.0, 0.0), (0.2, 1.5), (-1.9, 1.3))]
MOON_TO = Vector((9.0, -17.0, -39.0))         # soft moonlight on the open water beside the ship


def stone():
    global G
    G = 'stalaktyty'
    rr = random.Random(8)
    spots = [(-30, 26, 8), (-33, 14, 5), (-23, 34, 7), (-25, -30, 8), (-34, -14, 5.5), (39, 13, 9), (36.5, 6, 12), (34, -3, 6),
             (40, -8, 8), (31, -19, 9), (-4, 14, 8), (1, 19, 6), (-14, 20, 7.5), (4, 2, 7), (-22, 11, 9.5), (-3, -17, 6), (-20, -16, 11),
             (6, -30, 7.5), (-9, -34, 6), (-10, 3, 4), (29, 31, 7)]
    for k, (x, y, L) in enumerate(spots):
        r = 0.65 + L * 0.16
        m = ('kamien', 'kamien2', 'kamien3')[k % 3]
        dx, dy = rr.uniform(-0.3, 0.3), rr.uniform(-0.3, 0.3)
        limb(m, (x + dx, y + dy, HH - L * 0.45), (x, y, HH + 0.8), r * 0.5, r * 1.3, 6)
        limb(m, (x + dx, y + dy, HH - L * 0.45), (x + dx * 1.3, y + dy * 1.3, HH - L), r * 0.5, 0.0, 6)
    # one grown-together column, floor to roof, beside the waterfall
    x, y = 23.4, 35.6
    for m, z0, z1, r0, r1 in (('kamien2', -0.6, 9, 3.3, 1.9), ('kamien', 9, 22, 1.9, 1.5), ('kamien3', 22, 31, 1.5, 2.0), ('kamien2', 31, 40.8, 2.0, 3.8)):
        limb(m, (x + 0.2 * math.sin(z0), y, z0), (x + 0.2 * math.sin(z1), y, z1), r0, r1, 8)
    # stalagmites at the foot of the walls and in the lagoon
    for k, (x, y, h, r) in enumerate(((41.6, 13.0, 4.6, 1.8), (42.6, 7.4, 3.0, 1.5), (41.8, -8.0, 3.6, 1.6), (-41.0, 13.6, 2.6, 1.3), (-20.6, 36.6, 4.0, 1.5),
                                      (32.0, -27.6, 4.6, 1.8), (35.4, -22.6, 3.0, 1.5), (27.6, 33.6, 3.4, 1.5), (-31.0, -29.0, 3.0, 1.4), (38.6, -14.6, 2.6, 1.3))):
        wet = math.hypot(x - LAG[0], y - LAG[1]) < LAG[2]
        cyl(('kamien', 'kamien3', 'kamien2')[k % 3], (x, y, -5.0 if wet else -0.4), r * 1.3, h + (5.0 if wet else 0.4), 7, r * 0.2)
    # the crack: a jagged pale slit between rock lips; it only glows, there is no beam
    G = 'swiatlo'
    slab('ksiezyc', [(x, y, HH - 0.1) for x, y in CRACK], (0, 0, 0.3))
    G = 'stalaktyty'
    n = len(CRACK)
    for i in range(n):
        a, b = Vector((*CRACK[i], HH)), Vector((*CRACK[(i + 1) % n], HH))
        o = Vector(((a + b).x / 2 - CC[0], (a + b).y / 2 - CC[1], 0))
        o = o.normalized() * 2.4
        hull('kamien2' if i % 2 else 'kamien', [a + Vector((0, 0, 0.6)), b + Vector((0, 0, 0.6)), a - Vector((0, 0, rr.uniform(0.4, 1.1))), b - Vector((0, 0, rr.uniform(0.4, 1.1))),
                                              a + o + Vector((0, 0, 0.6)), b + o + Vector((0, 0, 0.6)), (a + b) / 2 + o * 0.8 - Vector((0, 0, rr.uniform(0.6, 1.6)))])


WF = 35.0         # the waterfall's bearing on the wall


def seep():
    """Water runs out of the wall under the roof and steps down three wet ledges into the lagoon."""
    global G
    G = 'wodospad'
    rr = random.Random(21)
    with place(P(44.6, WF, 0), rz=math.radians(WF + 90)):      # local -Y... X along the wall, +Y into the hall
        # ledges and the wet chute's sides
        led = ((31.0, 0.6, 2.2), (21.0, 2.0, 2.8), (10.0, 3.4, 3.4), (1.2, 4.8, 3.8))
        for k, (z, out, w) in enumerate(led):
            rock('kamien2', (0.2 * k, out * 0.45, z - 1.1), (w + 1.2, out * 0.62 + 0.9, 1.3), 70 + k, 12)
            for s in (-1, 1):
                rock('kamien' if s > 0 else 'kamien3', (s * (w + 0.9), out * 0.4, z - 2.8), (1.4, 1.1 + out * 0.3, 3.4), 80 + k * 2 + s, 11)
        # the water: narrow ragged strands from ledge to ledge, dark rock showing between them
        steps = [(31.6, 1.2, 1.2), (21.2, 2.7, 1.9), (10.2, 4.4, 2.5), (-1.0, 6.0, 3.0)]
        for k, ((z0, y0, w0), (z1, y1, w1)) in enumerate(zip(steps, steps[1:])):
            n = 9
            for i in range(n):
                u = -1 + 2 * (i + 0.5) / n
                h = (0.5, 0.26, 0.42, 0.2, 0.46, 0.3)[(i * 5 + k * 2) % 6] / n * 2
                yt, yb = y0 + 0.35 + rr.uniform(-0.3, 0.45), y1 - 0.8 + rr.uniform(-0.6, 0.4)
                c1 = u * w1 * 0.95 + rr.uniform(-0.15, 0.15)
                m = ('fala', 'fala2', 'fala', 'piana', 'fala', 'fala2', 'fala')[(i + k * 2) % 7]
                hull(m, [(u * w0 + q * h * w0 * 0.9, y, z) for q in (-1, 1) for y, z in ((y0 - 0.8, z0 + 0.1), (yt, z0 - 0.35))] +
                     [(c1 + q * h * w1 * 0.55, yb + d, z1 + rr.uniform(-0.1, 0.4)) for q in (-1, 1) for d in (-0.12, 0.12)])
            for i in range(3):          # foam where it lands
                blob('piana', (rr.uniform(-0.8, 0.8) * w1, y1 - 0.5 + rr.uniform(-0.4, 0.5), z1 + 0.1), (1.2, 0.8, 0.35), 90 + k * 3 + i, 7)
    LIGHTS.append((tuple(P(38.6, WF, 6.0)), 60, (0.6, 0.82, 1.0)))


# ---------------------------------------------------------------- render-only context: the rock, the floor, the water
def tunnel_dir(s):
    """Local direction of the passage outward from the hall: s = -1 the way in, +1 the way out (rot 227)."""
    return Vector((0.0448, -0.999, 0)) if s < 0 else Vector((0.0349, 0.9994, 0))


def noise(a, b, k=0):
    return (math.sin(a * 3.1 + b * 1.7 + k) + math.sin(a * 7.3 - b * 2.9 + k * 2) * 0.6 + math.sin(a * 13.7 + b * 5.1 + k * 3) * 0.35) / 1.95


def quad(m, pts):
    b = BM.setdefault(G, {}).setdefault(m, bmesh.new())
    for t in ((0, 1, 2), (0, 2, 3)) if len(pts) == 4 else ((0, 1, 2),):
        b.faces.new([b.verts.new(Vector(pts[i])) for i in t])


def context_scene():
    global G
    rr = random.Random(5)
    # walls: facets outside r 45 only (the voxel wall never comes nearer), openings 20 wide and 18 high
    na, zs = 112, [-6, -2, 1.5, 5, 9, 13.5, 18, 22, 26, 30, 34, 38, 42]
    openA = math.degrees(math.asin(10.0 / HR))
    ang = lambda i: 360.0 * i / na
    def wp(i, j):
        i %= na
        rad = HR + 0.3 + 1.0 + 0.95 * noise(ang(i) * 0.09, zs[j] * 0.35) + rr_t[(i, j)]
        return P(rad, ang(i), zs[j])
    rr_t = {(i, j): rr.uniform(-0.3, 0.7) for i in range(na) for j in range(len(zs))}
    for i in range(na):
        am = (ang(i) + ang(i + 1)) / 2
        for j in range(len(zs) - 1):
            G = 'sciana_%d' % (int(am // 45))
            ed = min(abs(am - 90), abs(am - 270))
            if ed < openA and zs[j + 1] <= 18.0:
                continue
            quad(('c_sciana', 'c_sciana2', 'c_sciana3')[rr.randrange(3)], [wp(i, j), wp(i + 1, j), wp(i + 1, j + 1), wp(i, j + 1)])
    # roof
    G = 'strop'
    rs = [0, 8, 16, 23, 31, 39, 48]
    rz = {(i, j): HH + 0.35 + 1.0 * (0.5 + 0.5 * noise(i * 0.7, j * 1.9, 2)) + rr.uniform(0, 0.5) for i in range(48) for j in range(len(rs))}
    grp = (48, 8, 4, 2, 1, 1, 1)        # coarser facets towards the middle, so the roof shows no star of thin wedges
    rp = lambda i, j: P(rs[j] + (1.6 * math.sin(i // grp[j] * 2.3) if 0 < j < 6 else 0), 7.5 * (i - i % grp[j]), rz[((i - i % grp[j]) % 48 if j else 0, j)])
    for i in range(48):
        for j in range(len(rs) - 1):
            pts = [rp(i, j), rp(i, j + 1), rp(i + 1, j + 1), rp(i + 1, j)]
            for t in (pts[:3], [pts[0], pts[2], pts[3]]):
                if (t[1] - t[0]).cross(t[2] - t[0]).length > 1e-3:
                    quad(('c_strop', 'c_strop2')[rr.randrange(2)], t)
    # tunnels
    for s in (-1, 1):
        G = 'tunel'
        d = tunnel_dir(s)
        n = Vector((-d.y, d.x, 0))
        L = [42.5 + 3.5 * i for i in range(17)]
        prof = [(-10, 0), (-10.2, 6), (-10.0, 12), (-9.6, 18.2), (-3, 18.6), (3, 18.4), (9.6, 18.2), (10.0, 12), (10.2, 6), (10, 0)]
        jit = {(i, j): (rr.uniform(0, 1.2), rr.uniform(0, 1.0)) for i in range(len(L)) for j in range(len(prof))}
        def tp(i, j):
            x, z = prof[j]
            jx, jz = jit[(i, j)]
            return d * L[i] + n * (x + (jx if x > 0 else -jx)) + Vector((0, 0, z + (jz if z > 17 else 0)))
        for i in range(len(L) - 1):
            for j in range(len(prof) - 1):
                quad(('c_sciana', 'c_sciana2', 'c_sciana3')[rr.randrange(3)], [tp(i, j), tp(i + 1, j), tp(i + 1, j + 1), tp(i, j + 1)])
            quad('c_grunt', [d * L[i] + n * 12, d * L[i + 1] + n * 12, d * L[i + 1] - n * 12, d * L[i] - n * 12])
        quad('c_sciana2', [d * 97 + n * 12 - Vector((0, 0, 1)), d * 97 - n * 12 - Vector((0, 0, 1)), d * 97 - n * 12 + Vector((0, 0, 21)), d * 97 + n * 12 + Vector((0, 0, 21))])
        for t in (60, 87):
            LIGHTS.append((tuple(d * t + n * 7 + Vector((0, 0, 10))), 380, (1.0, 0.6, 0.28)))
    # floor: a height field with the lagoon's bowl
    G = 'grunt'
    st = 1.5
    def hz(x, y):
        e = math.hypot(x - LAG[0], y - LAG[1])
        z = -5.0 * min(1, max(0, (LAG[2] - e) / 3))
        return z - 0.1 + 0.12 * noise(x * 0.4, y * 0.4)
    k = int(48 / st)
    for i in range(-k, k):
        for j in range(-k, k):
            x, y = i * st, j * st
            if math.hypot(x + st / 2, y + st / 2) > 47.5:
                continue
            e = math.hypot(x + st / 2 - LAG[0], y + st / 2 - LAG[1])
            m = 'c_mokry' if e < LAG[2] + 1.6 else ('c_grunt', 'c_grunt2')[rr.randrange(2)]
            quad(m, [(x, y, hz(x, y)), (x + st, y, hz(x + st, y)), (x + st, y + st, hz(x + st, y + st)), (x, y + st, hz(x, y + st))])
    G = 'woda'
    n = 56
    for i in range(n):
        a, b = 2 * math.pi * i / n, 2 * math.pi * (i + 1) / n
        r = LAG[2] - 0.3
        quad('c_woda', [(LAG[0], LAG[1], -1), (LAG[0] + r * math.cos(a), LAG[1] + r * math.sin(a), -1), (LAG[0] + r * math.cos(b), LAG[1] + r * math.sin(b), -1)])
    G = 'ludzie'
    for fx, fy, fz, frz in FIGS:
        with place((fx, fy, fz), rz=frz):
            for s in (-1, 1):
                boxr('c_buty', s * 0.5 - 0.42, s * 0.5 + 0.42, -0.42, 0.42, 0, 2.0)
                boxr('c_skora', s * 1.32 - 0.34, s * 1.32 + 0.34, -0.4, 0.4, 2.0, 3.95)
            boxr('c_man', -0.95, 0.95, -0.5, 0.5, 2.0, 4.0)
            box('c_skora', (0, 0, 4.55), (1.0, 1.0, 1.05))


FIGS = [(-5.0, -13.0, 0.12, 2.5), (13.6, -1.0, 0.7, 1.9), (-38.6, 14.6, Z2, 2.2), (13.0, 23.6, Z3, 0.3), (-16.0, 4.0, 0.12, 0.9), (29.0, 22.6, 24.9, 0.2),
        (22.4, 8.4, 2.6, 1.2)]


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
    p.inputs['Roughness'].default_value = ROUGH.get(name, 0.85)
    p.inputs['Metallic'].default_value = METAL.get(name, 0.0)
    if name in EMIT:
        p.inputs['Emission Color'].default_value = (*c, 1)
        p.inputs['Emission Strength'].default_value = EMIT[name]
    if name.startswith('fala'):
        p.inputs['Alpha'].default_value = 0.75
    if name == 'c_woda':        # small ripples, so the lanterns draw long streaks as on the game's terrain water
        nt = m.node_tree
        tx = nt.nodes.new('ShaderNodeTexNoise')
        tx.inputs['Scale'].default_value = 0.9
        tx.inputs['Detail'].default_value = 3.0
        co = nt.nodes.new('ShaderNodeTexCoord')
        nt.links.new(co.outputs['Object'], tx.inputs['Vector'])
        bp = nt.nodes.new('ShaderNodeBump')
        bp.inputs['Strength'].default_value = 0.16
        bp.inputs['Distance'].default_value = 0.5
        nt.links.new(tx.outputs['Fac'], bp.inputs['Height'])
        nt.links.new(bp.outputs['Normal'], p.inputs['Normal'])
    return m


def build_group(g, items, coll, ctx=False):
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
    org = Vector(((min(xs) + max(xs)) / 2, (min(ys) + max(ys)) / 2, min(zs))) if not ctx else Vector()
    bmesh.ops.translate(out, verts=out.verts, vec=-org)
    name = ('ctx_' if ctx else 'kryjowka_') + g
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


def render_all():
    sc = bpy.context.scene
    sc.render.engine = 'CYCLES'
    sc.cycles.device = 'CPU'
    sc.cycles.samples = SAMPLES
    sc.cycles.use_denoising = True
    sc.cycles.max_bounces = 5
    sc.cycles.diffuse_bounces = 3
    sc.cycles.transparent_max_bounces = 8
    sc.cycles.sample_clamp_indirect = 3.0
    sc.render.threads_mode = 'FIXED'
    sc.render.threads = 1
    sc.render.resolution_x, sc.render.resolution_y = 1280, 800
    sc.render.resolution_percentage = int(arg('--scale', '100'))
    sc.view_settings.view_transform = 'AgX'
    sc.view_settings.look = 'AgX - Medium High Contrast'
    sc.view_settings.exposure = float(arg('--exposure', '0.75'))
    w = bpy.data.worlds.new('noc')
    sc.world = w
    w.use_nodes = True
    w.node_tree.nodes['Background'].inputs[0].default_value = (*lin('#1B2440'), 1)
    w.node_tree.nodes['Background'].inputs[1].default_value = 0.7
    # cool ambience of the rock (the look `meadows_hideout`): big soft areas that the camera does not see
    for loc, rot, e, size in (((-8, -4, 33.0), (0, 0, 0), 15000, 50), ((33, 2, 32.0), (0, 0.2, 0), 9000, 20)):
        L = bpy.data.lights.new('chlod', 'AREA')
        L.energy, L.color, L.size = e, (0.42, 0.62, 1.0), size
        o = bpy.data.objects.new('chlod', L)
        o.location, o.rotation_euler = loc, rot
        o.visible_camera = False
        o.visible_glossy = False
        sc.collection.objects.link(o)
    # moonlight from the crack: wide and soft, no visible beam
    s = bpy.data.lights.new('ksiezyc', 'SPOT')
    s.energy, s.color, s.spot_size, s.spot_blend, s.shadow_soft_size = 90000, (0.70, 0.84, 1.0), 0.95, 1.0, 2.5
    o = bpy.data.objects.new('ksiezyc', s)
    o.location = Vector((*CC, HH - 1.5))
    o.rotation_euler = MOON_TO.to_track_quat('-Z', 'Y').to_euler()
    sc.collection.objects.link(o)
    for i, (p, wgt, col) in enumerate(LIGHTS):
        L = bpy.data.lights.new('pt%d' % i, 'POINT')
        L.energy = wgt * 5.0
        L.color = col
        L.shadow_soft_size = 0.7
        L.use_shadow = True
        o = bpy.data.objects.new('pt%d' % i, L)
        o.location = p
        sc.collection.objects.link(o)
    for ob in bpy.data.objects:
        if ob.name.startswith('kryjowka_swiatlo'):
            ob.visible_shadow = False
    cam = bpy.data.objects.new('cam', bpy.data.cameras.new('cam'))
    sc.collection.objects.link(cam)
    sc.camera = cam
    shots = [
        ((29.0, -27.0, 23.5), (7.0, 6.0, 6.5), 14, ()),                    # (1) wide: from the gallery at the way in, over the lagoon
        ((-3.5, -39.0, 5.8), (6.0, 0.0, 13.0), 15, ()),                    # (2) player eye in the way in
        ((12.5, -8.0, 7.6), (-40.0, 2.0, 15.0), 17, ()),                  # (3) from the quay to the boss's cabin and its stairs
        ((-30.0, -20.0, 22.0), (22.0, 8.0, 8.0), 15, ()),                  # (4) from the cabin's side over the plaza to the ship
        ((-70.0, -84.0, 104.0), (0.5, 0.0, 6.0), 32, ('strop', 'sciana_4', 'sciana_5', 'tunel')),   # (5) cut-away
        ((0.0, 0.0, 160.0), (0, 0.001, 0), 0, ('strop', 'tunel')),         # (6) plan
        ((4.0, 41.0, 6.0), (8.0, -6.0, 11.0), 16, ()),                     # (7) check: from the way out
        ((26.0, -24.0, 6.4), (31.0, 14.0, 11.0), 17, ()),                   # (8) check: the lagoon from its front shore
    ]
    for i, (loc, tgt, lens, hide) in enumerate(shots, 1):
        if str(i) not in arg('--shots', '1234'):
            continue
        for ob in bpy.data.objects:
            if ob.name.startswith('ctx_'):
                ob.hide_render = ob.name[4:] in hide
            if ob.name.startswith('kryjowka_stalaktyty'):
                ob.hide_render = 'strop' in hide
        cam.location = loc
        look_at(cam, tgt)
        cam.data.type = 'PERSP' if lens else 'ORTHO'
        if lens:
            cam.data.lens = lens
        else:
            cam.data.ortho_scale = 150.0
            cam.rotation_euler = (0, 0, 0)
        cam.data.clip_end = 4000
        sc.render.filepath = os.path.join(OUT, '%s_%d.png' % (VER, i))
        bpy.ops.render.render(write_still=True)
        print('RENDER', sc.render.filepath)


def main():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    for f in (floor, quay, boat, rowboat, crane, galleries, cabin, life, goods, lamps, stone, seep):
        f()
    sc = bpy.context.scene
    model = bpy.data.collections.new('kryjowka')
    sc.collection.children.link(model)
    objs = []
    for g in sorted(BM):
        o = build_group(g, BM[g], model)
        objs.append(o)
        print('  %-26s %6d tris  %d mats' % (o.name, tris([o]), len(o.data.materials)))
    BM.clear()
    n = tris(objs)
    ref = marker(model)
    bpy.context.view_layer.update()
    vs = [(o.matrix_world @ v.co) for o in objs for v in o.data.vertices]
    print('TRIS', n, 'OBJECTS', len(objs), 'BBOX', [round(min(v[i] for v in vs), 1) for i in range(3)],
          [round(max(v[i] for v in vs), 1) for i in range(3)])
    # fits the hall: radius, and what stands in the free zones under 14 studs (plaza, walking line, the elite's spot)
    for o in objs:
        q = [o.matrix_world @ v.co for v in o.data.vertices]
        far = max(math.hypot(v.x, v.y) for v in q)
        print('  FIT %-24s r %.1f z %.1f..%.1f' % (o.name, far, min(v.z for v in q), max(v.z for v in q)))
    dg = bpy.context.evaluated_depsgraph_get()
    bad = set()
    def scan(x, y, tag):
        hit, loc, _, _, ob, _ = sc.ray_cast(dg, Vector((x, y, 0.4)), Vector((0, 0, 1)), distance=13.6)
        if hit:
            bad.add((tag, ob.name, round(loc.x), round(loc.y), round(loc.z, 1)))
    for i in range(-24, 25):
        for j in range(-88, 89):
            x, y = i * 0.5, j * 0.5
            if math.hypot(x, y) < 44 and abs(x) <= 9:
                scan(x, y, 'line9' if abs(x) > 6 else 'line6')
    for i in range(-36, 37):
        for j in range(-36, 37):
            x, y = i * 0.5, j * 0.5
            if math.hypot(x, y) <= PLAZA[2]:
                scan(PLAZA[0] + x, PLAZA[1] + y, 'plaza')
            if math.hypot(x, y) <= 4:
                scan(6.6 + x, -12.2 + y, 'elite')
    print('BLOCKED', sorted(bad)[:60])
    for p, w, _ in LIGHTS:
        print('LIGHT (%.1f, %.1f, %.1f) %d' % (*p, w))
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
        for g in sorted(BM):
            build_group(g, BM[g], ctxc, True)
        render_all()


main()
