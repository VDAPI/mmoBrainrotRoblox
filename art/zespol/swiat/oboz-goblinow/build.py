"""Obóz Goblinów v03 (swiat.oboz-goblinow): the goblin thieves' stash in the Szepczące Łąki (Gobliński Obóz / Kopiec).

Nothing in it is the goblins' own: a goblin's head made of a stolen rowing boat for a gate, a hill of gold with a junk
throne under a patchwork canopy, a fenced court for the Elite, eight houses of stolen things (a brewer's tun, a house of
doors, a pedlar's wagon ...), a stolen market stall, the cave behind a strongroom's door. The layout: the v03 block below.

Units: 1 Blender unit = 1 stud of the art; the game stands the model at 1.5. Origin = the camp's floor, the gate faces -Y at
y = -45, the bank closes the back (y > 38). One object an element (oboz_<element>), origin = bottom centre, plus the 1-stud
marker cube `oboz_goblinow__ref` at the scene's origin.

    /tmp/bpyenv/bin/python build.py --ver v03 [--no-render] [--samples 24] [--threads 1] [--shots 1234] [--pct 100]
        [--view "x,y,z;tx,ty,tz;lens" --out file.png]      one trial view instead of the shots

v01 is commit 042eab8 of this file, v02 the commit before v03; their GLBs and renders stay beside it.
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
VER = arg('--ver', 'v03')
SAMPLES = int(arg('--samples', '24'))
RENDER = '--no-render' not in argv

PAL = {
    # wood: brown, weathered grey, mossy; bark and cut ends
    'drewno': '#6E4A2E', 'deski': '#8A6240', 'deski_s': '#7E776A', 'deski_z': '#6A6E4C', 'deski_c': '#5A4232',
    'belki': '#4E3422', 'kora': '#5A4130', 'sloj': '#C9A574',
    # patchwork: rags and tin
    'lata_z': '#5A6B40', 'lata_m': '#A0843F', 'lata_f': '#5C4868', 'lata_r': '#7E6446', 'lata_n': '#475A70',
    'blacha': '#8C8F94', 'rdza': '#8A4E2C', 'miedz': '#B0683A', 'cien': '#17130F',
    # rope, iron, barrels, sacks, paint
    'lina': '#B39B6E', 'metal': '#2A2A2E', 'obrecz': '#3A3634', 'beczka': '#7A5233', 'worek': '#A8936A',
    'worek2': '#8E7A58', 'tusz': '#3A2C22', 'farba_n': '#3F6A8A', 'farba_z': '#5C7A56', 'farba_f': '#5F4A70', 'kolo': '#B5652F',
    # treasure
    'zloto': '#DDB24E', 'zloto_c': '#B5852F', 'srebro': '#C4C8CE', 'klejnot_r': '#C98A2C', 'klejnot_n': '#3A6EC8',
    'klejnot_z': '#3EA06A', 'aksamit': '#5E3A78', 'aksamit2': '#432A5A', 'dywan': '#3E4F6E', 'dywan2': '#A98E62',
    'lustro': '#A9C4D6', 'swieca': '#EFE6D2',
    # cauldron, fire ring, rocks, moss
    'zeliwo': '#2E2C2C', 'zupa': '#7A7A3A', 'rzepa': '#D8C8B8', 'rzepa_l': '#5E8A3A', 'kamien': '#8E8C88',
    'kamien2': '#6E6C68', 'popiol': '#3A3532', 'skala': '#7A766C', 'skala2': '#68645B', 'mech': '#55713C',
    'ziemia': '#5E4C38', 'liscie': '#6E7A3A', 'liscie2': '#8A7A3A', 'ubranie_b': '#D9D0B8', 'plotno': '#B9AC8C', 'plotno2': '#9A8A68',
    'bloto': '#64513C', 'bloto2': '#5D4B37', 'bloto3': '#403223', 'bloto4': '#554330', 'sloma': '#B49A58', 'mech_c': '#4A6436',
    # light
    'ogien': '#FFB35C', 'plomien': '#FF7A1F', 'plomien2': '#FFD27A', 'ref': '#FF00FF',
}
EMIT = {'ogien': 1.8, 'plomien': 1.2, 'plomien2': 1.8, 'g_eye': 2.5}
ROUGH = {'metal': 0.45, 'blacha': 0.5, 'zloto': 0.32, 'zloto_c': 0.4, 'srebro': 0.3, 'lustro': 0.08, 'miedz': 0.45,
         'klejnot_r': 0.2, 'klejnot_n': 0.2, 'klejnot_z': 0.2, 'zeliwo': 0.6, 'zupa': 0.35, 'aksamit': 0.95}
METAL = {'metal': 0.6, 'blacha': 0.7, 'zloto': 0.85, 'zloto_c': 0.8, 'srebro': 0.85, 'lustro': 0.9, 'miedz': 0.75,
         'zeliwo': 0.5}
CTX = {'c_grass': '#5E8048', 'c_grass2': '#4E7240', 'c_hill': '#4A6A3E', 'c_dirt': '#7A6850', 'c_dirt2': '#6A5A45',
       'c_rock': '#6E6A63', 'c_rock2': '#605D58', 'c_tree': '#3A5A30', 'c_tree2': '#46683A', 'c_trunk': '#4A3A2A',
       'c_snow': '#DCE5F0', 'c_far': '#3A4660', 'c_far2': '#465373', 'c_man': '#C2281E', 'c_flower': '#C8B8E0'}
ALLPAL = dict(PAL, **CTX)  # + GOB_COL (render-only goblins), added below

R = random.Random(20261217)
LIGHTS = []


def light(p, w, col):
    """Point light at local p (follows the current place() transform)."""
    LIGHTS.append((tuple(XF @ Vector(p)), w, col))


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
    """with place(c, rz[, s]): build in local coordinates (s = uniform scale, v02 reuses v01 elements scaled)."""

    def __init__(self, c, rz=0.0, rx=0.0, ry=0.0, s=1.0):
        self.M = mtx(c, (rx, ry, rz)) @ Matrix.Diagonal((s, s, s, 1.0))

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
    with place(c, rx=rot[0], ry=rot[1], rz=rot[2]):
        q = [(math.cos(2 * math.pi * (i + 0.5) / 8), math.sin(2 * math.pi * (i + 0.5) / 8)) for i in range(9)]

        def band(m, *prof):
            face(m, [[(r0 * a, r0 * b, z0), (r0 * d, r0 * e, z0), (r1 * d, r1 * e, z1), (r1 * a, r1 * b, z1)]
                     for (r0, z0), (r1, z1) in zip(prof, prof[1:]) for (a, b), (d, e) in zip(q, q[1:])])
        band('beczka', (r * 0.85, 0), (r, h * 0.5), (r * 0.85, h))
        for z, k in ((h * 0.18, 0.93), (h * 0.82, 0.93)):
            band('obrecz', (r * k, z - 0.14), (r * k, z + 0.14))
        face(lid, [[(r * 0.85 * a, r * 0.85 * b, h) for a, b in q[:8]]])
        if rot != (0, 0, 0):
            face('deski', [[(r * 0.85 * a, r * 0.85 * b, 0.0) for a, b in q[7::-1]]])


def crate(c, s=2.4, rz=0.0, rot=None, m='deski'):
    """A crate: four corner posts and a lid with a rim."""
    with place(c, rz=rz):
        h = s / 2
        boxr(m, -h, h, -h, h, -h, h - 0.08)
        for sx in (-1, 1):
            for sy in (-1, 1):
                box('belki', (sx * (h - 0.08), sy * (h - 0.08), 0), (0.3, 0.3, s))


def sack(c, s=1.0, rot=(0, 0, 0), seed=0, m='worek'):
    x, y, z = c
    blob(m, (x, y, z + 0.9 * s), (0.95 * s, 0.85 * s, 0.95 * s), seed, 10, rot)
    cyl(m, (x, y, z + 1.6 * s), 0.35 * s, 0.6 * s, 5, 0.5 * s, rot)
    cyl('lina', (x, y, z + 1.65 * s), 0.38 * s, 0.14 * s, 5, None, rot)


def apple(c, s=0.42):
    x, y, z = c
    cyl('jablko', (x, y, z), s, s * 0.9, 5, s * 0.75)


def coin_heap(c, r, h, m='zloto'):
    cyl(m, c, r, h, 7, r * 0.25)



def wheel(c, r, rot):
    M = mtx(c, rot)
    n = 10
    for i in range(n):
        a0 = 2 * math.pi * i / n
        a1 = 2 * math.pi * (i + 1) / n
        pts = []
        for a in (a0, a1):
            for rr_ in (r, r - 0.32):
                for z in (-0.22, 0.22):
                    pts.append((rr_ * math.cos(a), rr_ * math.sin(a), z))
        hull('kolo', pts, M)
    for i in range(5):
        a = 2 * math.pi * i / 5 + 0.3
        hull('deski', [(0.3 * math.cos(a) + dx, 0.3 * math.sin(a) + dy, dz) for dx, dy in ((0, 0),) for dz in (-0.1, 0.1)] +
             [((r - 0.3) * math.cos(a) + q * math.sin(a) * 0.12, (r - 0.3) * math.sin(a) - q * math.cos(a) * 0.12, dz)
              for q in (-1, 1) for dz in (-0.12, 0.12)] +
             [(0.4 * math.cos(a) + q * math.sin(a) * 0.12, 0.4 * math.sin(a) - q * math.cos(a) * 0.12, dz)
              for q in (-1, 1) for dz in (-0.12, 0.12)], M)
    hull('metal', [(0.5 * math.cos(2 * math.pi * i / 6), 0.5 * math.sin(2 * math.pi * i / 6), z)
                   for i in range(6) for z in (-0.35, 0.35)], M)




def coin(c, rot=None, s=1.0):
    rot = rot or (R.uniform(-0.3, 0.3), R.uniform(-0.3, 0.3), 0)
    cyl('zloto', c, 0.24 * s, 0.07 * s, 5, None, rot)


def goblet(c, h=1.1, m='zloto', tip=(0, 0, 0)):
    with place(c, rx=tip[0], ry=tip[1], rz=tip[2]):
        cyl(m, (0, 0, 0), 0.3 * h, 0.08 * h, 6, 0.18 * h)
        cyl(m, (0, 0, 0.08 * h), 0.07 * h, 0.42 * h, 4)
        cyl(m, (0, 0, 0.48 * h), 0.12 * h, 0.52 * h, 6, 0.34 * h)


def candlestick(c, h=2.0, m='zloto', lit=False, tip=(0, 0, 0)):
    with place(c, rx=tip[0], ry=tip[1], rz=tip[2]):
        cyl(m, (0, 0, 0), 0.42, 0.14, 6, 0.24)
        cyl(m, (0, 0, 0.14), 0.1, h - 0.4, 5)
        cyl(m, (0, 0, h * 0.45), 0.2, 0.2, 5)
        cyl(m, (0, 0, h - 0.26), 0.3, 0.16, 6, 0.36)
        cyl('swieca', (0, 0, h - 0.12), 0.12, 0.6, 5)
        if lit:
            flame((0, 0, h + 0.48), 0.22)


def crown(c, r=0.7, h=0.55, m='blacha', tip=(0, 0, 0), gem=True):
    """Tin (or gilded) crown: a band with 5 sharp points and a glass bead."""
    with place(c, rx=tip[0], ry=tip[1], rz=tip[2]):
        cyl(m, (0, 0, 0), r, h, 8, r * 1.05)
        for i in range(5):
            a = 2 * math.pi * i / 5
            x, y = math.cos(a) * r * 0.96, math.sin(a) * r * 0.96
            hull(m, [(math.cos(a + d) * r * 1.02, math.sin(a + d) * r * 1.02, h - 0.02) for d in (-0.36, 0.36)] +
                 [(math.cos(a) * r * 0.86, math.sin(a) * r * 0.86, h - 0.02), (x * 1.04, y * 1.04, h + 0.9 * r)])
        if gem:
            box('klejnot_r', (r * 1.0, 0, h * 0.5), (0.12, 0.26, 0.26), (0, 0, 0))


def plate(c, r=0.7, m='srebro', tip=(0, 0, 0)):
    cyl(m, c, r, 0.08, 7, r * 1.12, tip)


def chest(c, rz, s=1.0, tilt=0.0):
    """Chest with a forced lock: lid flung back, hasp torn off and hanging, gold inside."""
    with place(c, rz=rz, ry=tilt):
        W, D, H = 2.4 * s, 1.5 * s, 1.25 * s
        boxr('beczka', -W / 2, W / 2, -D / 2, D / 2, 0, H)
        for sx in (-1, 1):
            boxr('obrecz', sx * (W / 2 - 0.25 * s) - 0.12 * s, sx * (W / 2 - 0.25 * s) + 0.12 * s,
                 -D / 2 - 0.05, D / 2 + 0.05, 0, H + 0.02)
        boxr('obrecz', -W / 2 - 0.04, W / 2 + 0.04, -D / 2 - 0.04, D / 2 + 0.04, 0, 0.18 * s)
        with place((0, D / 2, H), rx=-2.05):
            boxr('beczka', -W / 2, W / 2, 0, D, -0.05, 0.42 * s)
            boxr('obrecz', -0.15 * s, 0.15 * s, -0.25 * s, D + 0.05, -0.08, 0.47 * s)
        hull('zloto', [(-W / 2 + 0.2, -D / 2 + 0.2, H - 0.2), (W / 2 - 0.2, -D / 2 + 0.2, H - 0.2),
                       (-W / 2 + 0.2, D / 2 - 0.2, H - 0.2), (W / 2 - 0.2, D / 2 - 0.2, H - 0.2),
                       (-0.3 * s, 0, H + 0.55 * s), (0.4 * s, 0.1 * s, H + 0.45 * s)])
        # broken hasp hanging askew + the lock on the ground
        box('metal', (0.1 * s, -D / 2 - 0.06, H - 0.45 * s), (0.22 * s, 0.08, 0.7 * s), (0, 0.6, 0))
        cyl('zloto', (-0.6 * s, -D / 2 - 0.5, 0.0), 0.55 * s, 0.22 * s, 6, 0.1 * s)


def junk_string(top, n, seed, L=2.2):
    """String of stolen tinware (pots, cups, spoons) hanging from top: a rattle alarm."""
    rr = random.Random(seed)
    x, y, z = top
    beam('lina', (x, y, z), (x, y, z - L), 0.07)
    for k in range(n):
        zz = z - 0.55 - k * (L / n)
        kind = rr.choice(('cup', 'spoon', 'pot', 'cup'))
        m = rr.choice(('blacha', 'miedz', 'blacha'))
        if kind == 'cup':
            cyl(m, (x, y, zz - 0.3), 0.22, 0.42, 6, 0.28, (rr.uniform(-0.3, 0.3), 0, 0))
        elif kind == 'spoon':
            beam(m, (x, y, zz), (x + 0.1, y, zz - 0.7), 0.06, 0.1)
            cyl(m, (x + 0.12, y, zz - 0.85), 0.16, 0.08, 5, None, (math.pi / 2, 0, 0))
        else:
            cyl(m, (x, y, zz - 0.45), 0.36, 0.5, 7, 0.42)


def shack(L, W, H, seed, roof='gable', pitch=0.7, tints=('deski', 'deski_s', 'deski_z'), door=0.0, window=None,
          patches=('lata_z', 'blacha', 'lata_m'), chimney=None, stilts=0.0):
    """Crooked plank shack. Local: ridge along X, door in the front wall (y = -W/2) at x = door, ground z = 0.
    roof='lean': mono-pitch, front wall H, back wall H*0.62."""
    rr = random.Random(seed)
    z0 = stilts
    Hb = H if roof == 'gable' else H * 0.62

    def top(x, y):  # top of the wall at (x, y)
        if roof == 'gable':
            return z0 + H + (W / 2 - abs(y)) * pitch
        return z0 + H + (Hb - H) * (y + W / 2) / W

    if stilts:
        for sx in (-1, 1):
            for sy in (-1, 1):
                limb('kora', (sx * (L / 2 - 0.4), sy * (W / 2 - 0.4), -0.3), (sx * (L / 2 - 0.3), sy * (W / 2 - 0.3), z0 + 0.2),
                     0.3, 0.26, 5)
        boxr('belki', -L / 2 - 0.2, L / 2 + 0.2, -W / 2 - 0.2, W / 2 + 0.2, z0 - 0.35, z0 + 0.05)
        # steps up to the door
        nst = int(math.ceil(z0 / 0.55))
        for k in range(nst):
            zz = z0 - k * 0.55
            boxr('deski_c' if k % 2 else 'deski_s', door - 1.0 + 0.05 * k, door + 1.0 + 0.05 * k,
                 -W / 2 - 0.25 - (k + 1) * 0.75, -W / 2 - 0.25 - k * 0.75, -0.2, zz - 0.05)
    # dark core: hides the inside behind gaps and the door
    hull('cien', [(sx * (L / 2 - 0.3), sy * (W / 2 - 0.3), z0) for sx in (-1, 1) for sy in (-1, 1)] +
         [(sx * (L / 2 - 0.3), sy * (W / 2 - 0.3), top(0, sy * (W / 2 - 0.3)) - 0.1) for sx in (-1, 1) for sy in (-1, 1)] +
         ([(sx * (L / 2 - 0.3), 0, top(0, 0) - 0.2) for sx in (-1, 1)] if roof == 'gable' else []))
    dw = 1.25

    def plank_row(p0, p1, along):
        p0, p1 = Vector(p0), Vector(p1)
        Lr = (p1 - p0).length
        d = (p1 - p0).normalized()
        nrm = Vector((d.y, -d.x, 0))
        u = 0.0
        while u < Lr - 0.05:
            w = min(rr.uniform(0.95, 1.5), Lr - u)
            c = p0 + d * (u + w / 2)
            u += w
            ht = top(c.x, c.y) - z0 + rr.uniform(-0.15, 0.35)
            m = rr.choice(tints)
            tilt = rr.uniform(-0.05, 0.05)
            rz = math.atan2(d.y, d.x)
            if along == 'front' and abs(c.x - door) < dw + 0.1:
                # door opening: planks only above the lintel
                zlo = 4.3
                if ht > zlo + 0.2:
                    box(m, (c.x, c.y, z0 + (zlo + ht) / 2), (w - 0.06, 0.26, ht - zlo), (0, tilt, rz))
                continue
            box(m, (c.x + nrm.x * rr.uniform(0, 0.06), c.y + nrm.y * rr.uniform(0, 0.06), z0 + ht / 2 - 0.1),
                (w - 0.06, 0.26, ht + 0.2), (0, tilt, rz))

    hl, hw = L / 2, W / 2
    plank_row((-hl, -hw), (hl, -hw), 'front')
    plank_row((hl, -hw), (hl, hw), 'side')
    plank_row((hl, hw), (-hl, hw), 'back')
    plank_row((-hl, hw), (-hl, -hw), 'side')
    # corner posts, cross rails (inside a hair, nailed planks across)
    for sx in (-1, 1):
        for sy in (-1, 1):
            limb('belki', (sx * (hl + 0.05), sy * (hw + 0.05), z0 - 0.2), (sx * (hl + 0.1), sy * (hw + 0.1), top(sx * hl, sy * hw) - 0.1),
                 0.22, 0.2, 4)
    for sy in (-1, 1):
        for zz in (1.2,):
            beam('belki', (-hl, sy * (hw + 0.17), z0 + zz), (hl, sy * (hw + 0.17), z0 + zz + rr.uniform(-0.4, 0.4)), 0.16, 0.34)
    # door: frame, lintel, a rag curtain half drawn
    beam('belki', (door - dw - 0.1, -hw - 0.17, z0), (door - dw - 0.05, -hw - 0.17, z0 + 4.4), 0.22, 0.3)
    beam('belki', (door + dw + 0.1, -hw - 0.17, z0), (door + dw + 0.15, -hw - 0.17, z0 + 4.35), 0.22, 0.3)
    beam('belki', (door - dw - 0.4, -hw - 0.2, z0 + 4.4), (door + dw + 0.5, -hw - 0.2, z0 + 4.25), 0.26, 0.34)
    hull(rr.choice(('lata_f', 'lata_r', 'lata_n')),
         [(door - dw + 0.05, -hw - 0.05, z0 + 4.2), (door + 0.15, -hw - 0.05, z0 + 4.2), (door - dw + 0.05, -hw - 0.05, z0 + 0.3),
          (door - 0.2, -hw - 0.05, z0 + 0.2), (door - dw + 0.05, -hw - 0.12, z0 + 4.2), (door - 0.25, -hw - 0.12, z0 + 0.25)])
    # window: glowing hole with two crooked bars and a shutter hanging off one hinge
    if window:
        wx, wside = window
        wy = -hw - 0.16 if wside < 0 else hw + 0.16
        zz = z0 + 2.9
        box('ogien', (wx, wy - 0.02 * wside, zz), (1.2, 0.1, 1.0))
        for q in (-0.25, 0.25):
            box('belki', (wx + q, wy, zz), (0.12, 0.14, 1.15), (0, 0.15 * q, 0))
        box('deski_c', (wx + 1.05, wy - 0.12 * wside, zz - 0.35), (0.7, 0.12, 1.2), (0, 0.5, 0.3))
        LIGHTS.append((tuple(XF @ Vector((wx, wy - 1.2 * wside, zz))), 140, (1.0, 0.62, 0.3)))
    # roof
    ov = 0.9
    if roof == 'gable':
        a = math.atan(pitch)
        slen = (hw + ov) / math.cos(a)
        for s in (-1, 1):
            x = -hl - 0.8
            k = 0
            while x < hl + 0.8:
                w = rr.uniform(1.05, 1.6)
                xc = x + w / 2
                x += w
                sag = 0.25 * math.sin(math.pi * (xc + hl) / L)
                zmid = z0 + H + (hw / 2) * pitch - ov * pitch / 2 - sag
                ymid = s * (hw + ov) / 2
                nrm = Vector((0, s * math.sin(a), math.cos(a)))
                cc = Vector((xc, ymid, z0 + H + (hw - (hw + ov) / 2) * pitch - sag)) + nrm * (0.16 + 0.05 * (k % 2))
                box(rr.choice(tints), cc, (w - 0.05, slen + rr.uniform(-0.2, 0.3), 0.2),
                    (-s * a + rr.uniform(-0.04, 0.04), 0, rr.uniform(-0.04, 0.04)))
                k += 1
            # patches on top
            for j in range(2):
                u = rr.uniform(-hl + 1.0, hl - 1.0)
                t = rr.uniform(0.3, 0.7)
                nrm = Vector((0, s * math.sin(a), math.cos(a)))
                p = Vector((u, s * (hw + ov) * (1 - t), z0 + H - ov * pitch + t * (hw + ov) * pitch - 0.25 * math.sin(math.pi * (u + hl) / L))) + nrm * 0.35
                m = patches[(j + (s > 0)) % len(patches)]
                box(m, p, (rr.uniform(1.3, 2.2), rr.uniform(1.2, 1.8), 0.1), (-s * a, 0, rr.uniform(-0.3, 0.3)))
        beam('belki', (-hl - 1.0, 0, z0 + H + hw * pitch + 0.15), (hl + 1.0, 0, z0 + H + hw * pitch - 0.1), 0.3, 0.4)
    else:
        a = math.atan((H - Hb) / W)
        slen = (W + 2 * ov) / math.cos(a)
        x = -hl - 0.8
        k = 0
        while x < hl + 0.8:
            w = rr.uniform(1.05, 1.6)
            xc = x + w / 2
            x += w
            nrm = Vector((0, math.sin(a), math.cos(a)))
            cc = Vector((xc, 0, z0 + (H + Hb) / 2)) + nrm * (0.2 + 0.05 * (k % 2))
            box(rr.choice(tints), cc, (w - 0.05, slen + rr.uniform(-0.2, 0.3), 0.2), (-a + rr.uniform(-0.03, 0.03), 0, 0))
            k += 1
        for j in range(3):
            u = rr.uniform(-hl + 1.0, hl - 1.0)
            t = rr.uniform(-0.3, 0.3)
            nrm = Vector((0, math.sin(a), math.cos(a)))
            p = Vector((u, t * W, z0 + (H + Hb) / 2 - t * (H - Hb))) + nrm * 0.42
            box(patches[j % len(patches)], p, (rr.uniform(1.3, 2.2), rr.uniform(1.2, 1.8), 0.1), (-a, 0, rr.uniform(-0.3, 0.3)))
        # rocks holding the roof down
        for j in range(3):
            u = -hl + L * (j + 0.5) / 3
            rock('kamien2', (u, -hw - 0.5, z0 + H + 0.75), (0.45, 0.4, 0.35), seed * 10 + j, 8)
    # crooked tin chimney
    if chimney:
        cx, cy = chimney
        zt = top(cx, cy) + 0.3
        pts = [(cx, cy, zt - 1.0), (cx + 0.2, cy, zt + 1.2), (cx - 0.25, cy + 0.1, zt + 2.4), (cx + 0.1, cy, zt + 3.3)]
        for i in range(3):
            limb('blacha' if i != 1 else 'rdza', pts[i], pts[i + 1], 0.38, 0.36, 6)
        cyl('rdza', Vector(pts[3]) + Vector((0, 0, -0.1)), 0.6, 0.3, 6, 0.2)


# ---------------------------------------------------------------- elements kept from v01 and v02
def cauldron():
    global G
    G = 'kociol'
    cx, cy = -9.5, -6.0
    for k in range(8):
        a = k * 2 * math.pi / 8
        rock('kamien' if k % 3 else 'kamien2', (cx + 1.9 * math.cos(a), cy + 1.9 * math.sin(a), 0.2), (0.55, 0.45, 0.4), 40 + k, 8)
    cyl('popiol', (cx, cy, 0.0), 1.6, 0.12, 8)
    for k in range(5):
        a = k * 2 * math.pi / 5 + 0.3
        limb('drewno', (cx + 1.4 * math.cos(a), cy + 1.4 * math.sin(a), 0.1), (cx + 0.3 * math.cos(a), cy + 0.3 * math.sin(a), 0.9),
             0.2, 0.16, 5)
    flame((cx, cy, 0.2), 1.3)
    flame((cx + 0.6, cy + 0.2, 0.2), 0.9)
    flame((cx - 0.5, cy - 0.3, 0.2), 0.9)
    light((cx, cy - 0.5, 2.6), 1500, (1.0, 0.5, 0.2))
    # crooked tripod with a chain and the big pot
    feet = [(cx + 2.8 * math.cos(a), cy + 2.8 * math.sin(a)) for a in (0.4, 2.5, 4.5)]
    apex = Vector((cx + 0.1, cy, 6.2))
    for k, (fx, fy) in enumerate(feet):
        limb('kora', (fx, fy, -0.3), apex + Vector((0.3 * math.cos(k * 2.1), 0.3 * math.sin(k * 2.1), 0.6)), 0.22, 0.17, 5)
    cyl('lina', apex + Vector((0, 0, -0.2)), 0.45, 0.5, 6)
    beam('metal', apex, (cx, cy, 3.9), 0.1)
    pts = []
    for zz, r in ((1.4, 0.8), (1.75, 1.45), (2.6, 1.75), (3.5, 1.6), (3.7, 1.5)):
        for i in range(10):
            a = 2 * math.pi * (i + 0.5) / 10
            pts.append((cx + r * math.cos(a), cy + r * math.sin(a), zz))
    hull('zeliwo', pts)
    cyl('zeliwo', (cx, cy, 3.55), 1.7, 0.22, 10)
    cyl('zupa', (cx, cy, 3.6), 1.45, 0.2, 10)
    beam('metal', (cx - 1.7, cy, 3.7), (cx, cy, 4.0), 0.07)
    beam('metal', (cx + 1.7, cy, 3.7), (cx, cy, 4.0), 0.07)
    for k in range(3):  # turnips bobbing
        a = k * 2.2
        cyl('rzepa', (cx + 0.7 * math.cos(a), cy + 0.7 * math.sin(a), 3.7), 0.32, 0.4, 5, 0.12)
    beam('drewno', (cx - 0.3, cy + 0.2, 3.6), (cx - 1.6, cy - 1.7, 6.0), 0.16)  # big ladle handle
    cyl('blacha', (cx - 1.6, cy - 1.7, 6.0), 0.4, 0.3, 6, 0.5, (0.6, 0.3, 0))
    plate((cx - 3.0, cy - 2.6, 0.03), 0.7, 'srebro')


def traps():
    global G
    G = 'pulapki'
    rr = random.Random(41)
    # bear traps (open jaws) in the grass before the palisade
    for (x, y, rz) in ((-9.5, -30.5, 0.3),):
        with place((x, y, 0.05), rz=rz):
            cyl('metal', (0, 0, 0), 0.4, 0.15, 6)
            boxr('rdza', -1.3, 1.3, -0.12, 0.12, 0, 0.12)
            for sg in (-1, 1):
                with place((0, 0, 0.1), rx=sg * 0.22):
                    n = 6
                    for i in range(n):
                        a0, a1 = math.pi * i / n, math.pi * (i + 1) / n
                        hull('rdza', [(1.15 * math.cos(a), sg * r * math.sin(a), z) for a in (a0, a1) for r in (1.15, 0.95)
                                      for z in (0, 0.14)])
                        am = (a0 + a1) / 2
                        hull('blacha', [(0.97 * math.cos(am) + q * 0.12, sg * 0.97 * math.sin(am), 0.1) for q in (-1, 1)] +
                             [(0.92 * math.cos(am), sg * 0.92 * math.sin(am) + sg * 0.1, 0.1),
                              (0.9 * math.cos(am), sg * 0.86 * math.sin(am), 0.5)])
            beam('metal', (1.3, 0, 0.05), (2.6, 0.4, 0.05), 0.08)
            cyl('metal', (2.7, 0.4, -0.2), 0.12, 0.45, 4)
    # tripwire with tin cans across the path, pegs on both sides
    for x in (-5.5, 5.8):
        limb('kora', (x, -29.0, -0.2), (x + 0.1, -29.0, 1.2), 0.14, 0.11, 4)
    beam('lina', (-5.5, -29.0, 0.8), (5.8, -29.0, 0.75), 0.05)
    for k, x in enumerate((-3.6, -1.2, 1.6, 3.9)):
        beam('lina', (x, -29.0, 0.78), (x, -29.0, 0.35), 0.04)
        cyl('blacha' if k % 2 else 'miedz', (x, -29.0, -0.05), 0.22, 0.42, 6, None, (0.2 * (k % 2), 0.3, 0))
    # leaf-covered pit (sticks + leaf mat, a goblin warning stick with a rag)
    with place((-15.5, -31.0, 0), rz=0.2):
        hull('cien', [(x, y, z) for x in (-2.1, 2.1) for y in (-1.8, 1.8) for z in (-0.02, 0.02)])
        for k in range(5):
            beam('kora', (-2.4, -1.6 + k * 0.8, 0.06), (2.4, -1.5 + k * 0.8 + rr.uniform(-0.2, 0.2), 0.06), 0.1)
        for k in range(9):
            x, y = rr.uniform(-1.8, 1.8), rr.uniform(-1.5, 1.5)
            box('liscie' if k % 2 else 'liscie2', (x, y, 0.14), (rr.uniform(0.9, 1.5), rr.uniform(0.7, 1.2), 0.08), (0, 0, rr.uniform(0, 3)))
        hull('cien', [(2.0, -0.4, 0.2), (2.4, 0.3, 0.2), (1.7, 0.4, 0.2), (2.0, -0.4, 0.22), (2.4, 0.3, 0.22)])
        limb('kora', (2.9, 1.9, -0.2), (3.0, 2.0, 2.0), 0.08, 0.06, 4)
        hull('lata_r', [(3.0, 2.0, 1.9), (3.0, 2.0, 1.4), (3.7, 2.2, 1.7)])
    # propped-basket trap with a gold coin as bait: an upturned wicker basket on a stick, string to the bushes
    with place((13.5, -31.0, 0), rz=-0.3):
        with place((0, 1.1, 0.0), rx=0.5):
            cyl('lina', (0, -1.1, 0.0), 1.35, 1.7, 9, 1.0)
            cyl('worek2', (0, -1.1, 1.7), 1.0, 0.18, 9, 0.85)
            for k in range(3):
                cyl('deski_c', (0, -1.1, 0.35 + k * 0.5), 1.38 - k * 0.11, 0.12, 9)
        limb('kora', (0, -1.0, 0), (0.0, -1.05, 1.0), 0.08, 0.07, 4)
        beam('lina', (0, -1.05, 0.4), (1.4, -5.0, 0.05), 0.04)
        coin((0, -0.2, 0.05), (0, 0, 0), 1.4)
        coin((0.5, 0.0, 0.05), (0, 0, 0), 1.2)


# ================================================================ v03: the thieves' stash (critics on v02, 75 points: ten
# near-identical shacks, a bare lawn with giant coins, the hoard small and lost, a gate like a gallows with pots on it, the
# Elite in the middle of the yard). The game stands the model at 1.5, so a player (5 studs) is PL_H = 3.33 here.
# Everything is built from things that are not the goblins' own. Layout (Blender, the gate faces -Y):
#   gate        (0, -45): a goblin's head: a stolen rowing boat keel up on a stack of furniture and an upended cart; the
#               way in (11 wide) is its mouth, a runner of mismatched rugs its tongue
#   yard        round (-10, -25), r 16 free; the totem of the game's own build stands at (-14, -2)
#   the court   the Elite's place, r 12.5 round (12, -5), fenced with bedsteads, cart sides, wheels and doors; ways in from
#               the yard (south-west) and from the kitchen (east), its north side open to the hoard
#   the hoard   (10, 18): the chief's junk throne up a stair of drawers on a hill of gold, under a patchwork canopy
#   west        the tun, the house of doors, the crooked tower, the patchwork tent; the stolen market stall (-33, -11)
#   east        the wagon, the tin lean-to, the turf burrow, the stilt shack; the kitchen (37, -10)
#   den         the bank of the Kopiec closing the back, the cave behind a stolen strongroom door
PL_H = 5.0 / 1.5
EA, EB, EYC = 60.0, 44.0, -1.0       # the palisade's ellipse
COURT = (12.0, -5.0, 14.0)           # the court's fence (the Elite's free circle is 12.5)
SOLIDS = []                          # what stops a body: (kind, x, y, half x, half y, yaw degrees, z0, z1), tools/kit reads it


def solid(x0, x1, y0, y1, z0, z1, kind='box'):
    """An invisible box of the game's collision in the current place()'s frame (its turn about z and its size only)."""
    c = XF @ Vector(((x0 + x1) / 2, (y0 + y1) / 2, 0))
    ax = XF.to_3x3() @ Vector((1, 0, 0))
    ay = XF.to_3x3() @ Vector((0, 1, 0))
    SOLIDS.append((kind, round(c.x, 2), round(c.y, 2), round((x1 - x0) / 2 * ax.length, 2), round((y1 - y0) / 2 * ay.length, 2),
                   round(math.degrees(math.atan2(ax.y, ax.x)) % 180.0, 1), round((XF @ Vector((0, 0, z0))).z, 2),
                   round((XF @ Vector((0, 0, z1))).z, 2)))


def solid_cyl(x, y, r, z0, z1):
    solid(x - r, x + r, y - r, y + r, z0, z1, 'cyl')


def face(m, polys):
    """Polygons as given (their normal by the order of the points)."""
    b = bmesh.new()
    for pts in polys:
        b.faces.new([b.verts.new(Vector(p)) for p in pts])
    merge(b, m)


def cloth(P, nu, nv, mats, seed, t=0.14, wrap=False, calm=False):
    """Patchwork: a sheet of nu x nv uneven patches, two-sided and closed at its rim; P(u, v) -> point, u and v 0..1, the
    top seen from the side of dP/du x dP/dv. No patch lies on another: they are the sheet."""
    rr = random.Random(seed)
    us = [0.0] + [(i + (rr.uniform(-0.22, 0.22) if not wrap else 0)) / nu for i in range(1, nu)] + [1.0]
    vs = [0.0] + [(j + rr.uniform(-0.2, 0.2)) / nv for j in range(1, nv)] + [1.0]
    pt = [[Vector(P(min(1, max(0, us[i] + (rr.uniform(-0.16, 0.16) / nu if 0 < i < nu and 0 < j < nv else 0))), vs[j]))
           for j in range(nv + 1)] for i in range(nu + 1)]
    if wrap:
        pt[nu] = pt[0]
    low = []
    for i in range(nu + 1):
        row = []
        for j in range(nv + 1):
            a = pt[min(i + 1, nu)][j] - pt[max(i - 1, 0)][j]
            b = pt[i][min(j + 1, nv)] - pt[i][max(j - 1, 0)]
            n = a.cross(b)
            row.append(pt[i][j] - (n.normalized() if n.length > 1e-6 else Vector((0, 0, 1))) * t)
        low.append(row)
    if wrap:
        low[nu] = low[0]
    last = {}
    for i in range(nu):
        for j in range(nv):
            pick = [m for m in mats if calm or m not in (last.get((i - 1, j)), last.get((i, j - 1)))] or list(mats)
            m = rr.choice(pick)
            last[(i, j)] = m
            face(m, [(pt[i][j], pt[i + 1][j], pt[i + 1][j + 1], pt[i][j + 1]),
                     (low[i][j + 1], low[i + 1][j + 1], low[i + 1][j], low[i][j])])
            if j == 0:
                face(m, [(low[i][0], low[i + 1][0], pt[i + 1][0], pt[i][0])])
            if j == nv - 1:
                face(m, [(pt[i][nv], pt[i + 1][nv], low[i + 1][nv], low[i][nv])])
            if not wrap and i == 0:
                face(m, [(low[0][j], pt[0][j], pt[0][j + 1], low[0][j + 1])])
            if not wrap and i == nu - 1:
                face(m, [(pt[nu][j], low[nu][j], low[nu][j + 1], pt[nu][j + 1])])
    return pt


def fringe(p0s, mats, seed, drop=0.9, n=2):
    """Ragged tongues of cloth hanging from an edge given as a list of points."""
    rr = random.Random(seed)
    for a, b in zip(p0s, p0s[1:]):
        for k in range(n):
            p, q = a.lerp(b, k / n + 0.02), a.lerp(b, (k + 1) / n - 0.02)
            d = drop * rr.uniform(0.45, 1.25)
            tip = p.lerp(q, rr.uniform(0.25, 0.75)) - Vector((0, 0, d))
            nrm = (q - p).cross(Vector((0, 0, 1))).normalized() * 0.05
            hull(rr.choice(mats), [p + nrm, q + nrm, tip, p - nrm, q - nrm])


# ---------------------------------------------------------------- floors: thin, never on one plane with the ground
def ground_z(x, y):
    """Just over the game's ground: level in the yard, a hair higher round it."""
    return 0.15 if math.hypot(x, y + 5) < 27 else 0.2


# the carts' way from the gate to the foot of the hoard (its middle line), and where feet have trampled the ground dark
TRACK = [(-1.6, -39.6), (-3.6, -35.0), (-6.2, -29.4), (-7.6, -23.0), (-7.9, -16.4), (-7.4, -9.6), (-6.6, -3.0), (-5.0, 3.4), (-2.4, 8.6)]
TRODDEN = [(5.4, -38.0, 3.4, 2.6), (-17.6, -29.4, 3.7, 3.0), (2.4, -16.0, 4.6, 3.0), (-15.0, -17.6, 4.4, 2.8), (-27.0, -9.6, 3.4, 3.0),
           (2.2, 9.6, 3.6, 2.2), (12.0, 6.4, 4.4, 3.0), (27.6, -8.4, 3.6, 2.8)]
YARD = []                            # the skin's triangles: what lies on it asks yard_z() for the floor under it


def track_at(d):
    """The point and the unit normal of the carts' way at the part d (0..1) of its length."""
    q = [Vector(p) for p in TRACK]
    ls = [(b - a).length for a, b in zip(q, q[1:])]
    d *= sum(ls)
    for a, b, l in zip(q, q[1:], ls):
        if d <= l or b is q[-1]:
            t = (b - a) / l
            return a + t * d, Vector((t.y, -t.x))
        d -= l


def rut_lines():
    """Both ruts: (left edge, middle, right edge) points along the way, their width uneven."""
    rr = random.Random(77)
    out = []
    for side in (-1.55, 1.55):
        row = []
        for i in range(10):
            p, n = track_at(i / 9)
            c = p + n * (side + rr.uniform(-0.12, 0.12))
            w = rr.uniform(0.3, 0.5) * (0.35 if i in (0, 9) else 1)
            row.append((c - n * w, c, c + n * w))
        out.append(row)
    return out


def yard_z(x, y):
    """The height of the floor at a point: the skin's, or the grass round it."""
    for a, b, c in YARD:
        d = (b.x - a.x) * (c.y - a.y) - (c.x - a.x) * (b.y - a.y)
        u = ((x - a.x) * (c.y - a.y) - (c.x - a.x) * (y - a.y)) / d
        v = ((b.x - a.x) * (y - a.y) - (x - a.x) * (b.y - a.y)) / d
        if u >= 0 and v >= 0 and u + v <= 1:
            return a.z + u * (b.z - a.z) + v * (c.z - a.z)
    return 0.02


def yard_floor():
    """The trampled earth of the whole camp as one uneven skin in three close browns, its rim worn in tongues to the
    houses. The wheel ruts and the trodden patches are cut into the skin itself (nothing lies on it, nothing flickers);
    the way in runs out of it through the gate."""
    from mathutils.geometry import delaunay_2d_cdt
    rr = random.Random(5)
    n = 34
    lump = [rr.uniform(0, 6.28) for _ in range(3)]
    edge = []
    for i in range(n):
        a = 2 * math.pi * i / n
        w = 0.88 + 0.06 * math.sin(5 * a + lump[0]) + 0.05 * math.sin(9 * a + lump[1]) + rr.uniform(-0.025, 0.025)
        if abs(56 * math.cos(a)) < 11 and math.sin(a) < 0:
            w = 0.9
        edge.append(Vector((56 * w * math.cos(a), -3 + 43 * w * math.sin(a))))
    pts = list(edge)
    lines = []
    marks, trod = [], []
    for row in rut_lines():
        k = len(pts)
        for q in row:
            pts += q
        for i in range(len(row) - 1):
            lines += [(k + 3 * i + j, k + 3 * i + 3 + j) for j in range(3)]
        lines += [(k, k + 1), (k + 1, k + 2), (k + 3 * len(row) - 3, k + 3 * len(row) - 2), (k + 3 * len(row) - 2, k + 3 * len(row) - 1)]
        marks += [[row[i][0], row[i + 1][0], row[i + 1][2], row[i][2]] for i in range(len(row) - 1)]
    for x, y, a, b in TRODDEN:
        k, m = len(pts), 8
        ring = []
        for i in range(m):
            q, w = math.tau * (i + rr.uniform(-0.25, 0.25)) / m, rr.uniform(0.72, 1.12)
            ring.append(Vector((x + a * w * math.cos(q), y + b * w * math.sin(q))))
        pts += ring
        lines += [(k + i, k + (i + 1) % m) for i in range(m)]
        trod.append(ring)
    firm = len(pts)
    for _ in range(4000):
        p = Vector((rr.uniform(-54, 54), rr.uniform(-46, 40)))
        if math.hypot(p.x / 56, (p.y + 3) / 43) < 0.74 and all((p - q).length > (7.6 if k < n or k >= firm else 4.4) for k, q in enumerate(pts)):
            pts.append(p)
    low = [q[1] for row in rut_lines() for q in row]
    co, _, tri = delaunay_2d_cdt(pts, lines, [list(range(n))], 1, 1e-4)[:3]
    v = [Vector((p.x, p.y, ground_z(p.x, p.y) + (-0.075 if any((p - q).length < 0.02 for q in low) else rr.uniform(-0.015, 0.03)))) for p in co]

    def inside(p, ring):
        hit = False
        for a, b in zip(ring, ring[1:] + ring[:1]):
            if (a.y > p.y) != (b.y > p.y) and p.x < a.x + (p.y - a.y) * (b.x - a.x) / (b.y - a.y):
                hit = not hit
        return hit
    for t in tri:
        t = [v[k] for k in t]
        if (t[1] - t[0]).cross(t[2] - t[0]).z < 0:
            t.reverse()
        c = ((t[0] + t[1] + t[2]) / 3).to_2d()
        face('bloto3' if any(inside(c, m) for m in marks) else 'bloto4' if any(inside(c, m) for m in trod) else 'bloto2' if rr.random() < 0.35 else 'bloto', [t])
        YARD.append(t)
    rim = [min(range(len(co)), key=lambda k: (co[k] - e).length) for e in edge]
    for a, b in zip(rim, rim[1:] + rim[:1]):
        a, b = v[a], v[b]
        c = Vector((0, -3, 0))
        p, q = c + (a - c) * 1.03, c + (b - c) * 1.03
        face('bloto2', [(a, (p.x, p.y, -0.12), (q.x, q.y, -0.12), b)])
    # the way out to the road, laid on from the rim (its first row under the skin's), the same two ruts in it
    rows = [(-38.6, 4.2), (-43.6, 4.4), (-48.0, 5.2), (-55.4, 4.2), (-57.6, 3.4)]
    pts = [[Vector((u * w + rr.uniform(-0.5, 0.5), y + rr.uniform(-0.4, 0.4), z)) for u, z in ((-1.25, -0.08), (-0.95, 0.23))] +
           [Vector((x + 0.25 * math.sin(y) + rr.uniform(-0.08, 0.08), y, z)) for x, z in ((-2.75, 0.24), (-2.05, 0.15), (2.05, 0.15), (2.75, 0.24))] +
           [Vector((u * w + rr.uniform(-0.5, 0.5), y + rr.uniform(-0.4, 0.4), z)) for u, z in ((0.96, 0.23), (1.26, -0.08))]
           for y, w in rows]
    for v in pts[0]:
        v.z = -0.05
    for v in pts[-1]:
        v.z = -0.08
    for r0, r1 in zip(pts, pts[1:]):
        for i in range(7):
            face('bloto3' if i in (2, 4) else 'bloto2' if rr.random() < 0.4 else 'bloto', [(r0[i], r1[i], r1[i + 1]), (r0[i], r1[i + 1], r0[i + 1])])


def straw(x, y, r, seed=0):
    """Strewn straw: loose stalks every way."""
    rr = random.Random(seed * 5 + 1)
    for k in range(9):
        a, q = rr.uniform(0, 6.28), rr.uniform(0, 0.8) * r
        b, L = a + rr.uniform(-0.9, 0.9), r * rr.uniform(0.35, 0.7)
        c = Vector((x + q * math.cos(a), y + q * math.sin(a), 0))
        c.z = yard_z(c.x, c.y) + 0.06 + 0.008 * k          # one end pressed into the earth, the other on the stalks under it
        d, e = Vector((math.cos(b) * L, math.sin(b) * L, 0.085 + 0.008 * k)), Vector((-math.sin(b), math.cos(b), 0)) * 0.07
        face('sloma', [(c - d - e, c + d - e, c + d + e, c - d + e)])


def rug(x, y, L, W, rz, cols, seed, bands=2, z=0.33):
    """A stolen carpet lying askew: border, field and lozenges in one skin (no layers), a curled and a torn corner, worn."""
    rr = random.Random(seed + 40)
    border, field, mark = cols
    us = [-L / 2, -L / 2 + 0.55] + [-L / 2 + 0.55 + (L - 1.1) * k / bands for k in range(1, bands)] + [L / 2 - 0.55, L / 2]
    vs = [-W / 2, -W / 2 + 0.5, W / 2 - 0.5, W / 2]
    up = {(0, 0): 0.35, (len(us) - 1, 3): 0.12}
    with place((x, y, 0), rz=rz):
        g = [[Vector((u + rr.uniform(-0.06, 0.06) + (0.5 if (i, j) == (0, 3) else 0), v + 0.14 * math.sin(u * 0.9 + seed), z + rr.uniform(-0.03, 0.05) + up.get((i, j), 0)))
              for j, v in enumerate(vs)] for i, u in enumerate(us)]
        for i in range(len(us) - 1):
            for j in range(3):
                a, b, c, d = g[i][j], g[i + 1][j], g[i + 1][j + 1], g[i][j + 1]
                if i in (0, len(us) - 2) or j != 1:
                    face(border, [(a, b, c, d)])
                    continue
                m = [a.lerp(b, 0.5), b.lerp(c, 0.5), c.lerp(d, 0.5), d.lerp(a, 0.5)]
                q = (a + b + c + d) / 4
                m = [q.lerp(p, 0.8) for p in m]
                face(mark, [m])
                for k, p in enumerate((a, b, c, d)):
                    p2 = (b, c, d, a)[k]
                    face(field, [(p, p2, m[k]), (p2, m[(k + 1) % 4], m[k])])
        rim = [g[i][0] for i in range(len(us))] + [g[-1][j] for j in (1, 2, 3)] + [g[i][3] for i in range(len(us) - 2, -1, -1)] + \
              [g[0][j] for j in (2, 1)]
        for a, b in zip(rim, rim[1:] + rim[:1]):
            face(border, [((a.x, a.y, 0.0), (b.x, b.y, 0.0), b, a)])


def boards(pts, w, seed, cols=('deski_s', 'deski', 'deski_c')):
    """Boards (cupboard doors, crate lids) thrown over the mud along a way."""
    rr = random.Random(seed)
    for k, (a, b) in enumerate(zip(pts, pts[1:])):
        a, b = Vector((*a, 0)), Vector((*b, 0))
        n = max(1, int((b - a).length / 1.25))
        rz = math.atan2((b - a).y, (b - a).x)
        for i in range(n):
            p = a.lerp(b, (i + 0.5) / n)
            box(rr.choice(cols), (p.x, p.y, ground_z(p.x, p.y) + 0.03 * (i % 2)), (1.05, w * rr.uniform(0.75, 1.1), 0.26),
                (rr.uniform(-0.02, 0.02), 0, rz + rr.uniform(-0.12, 0.12)))


# ---------------------------------------------------------------- stolen things
def door(w=2.3, h=4.2, m='farba_n', knob=1, t=0.22, holes=False):
    """A stolen house door standing in the local xz plane, its foot at z 0, its face to -Y: frame boards and two sunk panels."""
    boxr(m, -w / 2, w / 2, -t / 2, t / 2, 0, h)
    for z0, z1 in ((h * 0.09, h * 0.42), (h * 0.52, h * 0.9)):
        for s in (-1, 1):
            boxr('cien' if holes and z0 > h * 0.4 else 'deski_c', -w * 0.32, w * 0.32, min(s * t / 2, s * (t / 2 + 0.06)),
                 max(s * t / 2, s * (t / 2 + 0.06)), z0, z1)
    for s in (-1, 1):
        cyl('miedz', (knob * w * 0.41, s * (t / 2 + 0.1), h * 0.47), 0.13, 0.12, 4, None, (s * math.pi / 2, 0, 0))


def bed_end(w=3.0, h=2.6, m='drewno', m2='lata_n', seed=0):
    """A bedstead's headboard on its two turned posts, in the xz plane."""
    for s in (-1, 1):
        cyl(m, (s * w / 2, 0, -0.3), 0.17, h + 0.3, 6, 0.13)
        cyl('zloto_c' if seed % 2 else m, (s * w / 2, 0, h), 0.2, 0.32, 6, 0.08)
    n = 6
    pts = [(w / 2 * (2 * i / n - 1), h * 0.66 + 0.55 * math.cos((2 * i / n - 1) * 1.45)) for i in range(n + 1)]
    hull(m, [(x, y, z) for x, z in pts for y in (-0.11, 0.11)] + [(x, y, h * 0.24) for x in (-w / 2, w / 2) for y in (-0.11, 0.11)])
    boxr(m2, -w * 0.3, w * 0.3, -0.17, 0.17, h * 0.34, h * 0.68)


def cart_side(w=3.4, h=2.2, seed=0):
    """The side of somebody's cart: three rails on uprights."""
    rr = random.Random(seed)
    for k in range(3):
        z = 0.45 + k * (h - 0.5) / 2.4
        box(rr.choice(('farba_z', 'deski', 'deski_s')), (0, 0, z), (w, 0.16, 0.46), (0, rr.uniform(-0.05, 0.05), 0))
    for x in (-w * 0.42, 0.05, w * 0.42):
        beam('belki', (x, 0.15, -0.3), (x + rr.uniform(-0.1, 0.1), 0.15, h + rr.uniform(0, 0.4)), 0.16, 0.24)


def hoop(m, r, ri, z0, z1, n):
    """A flat ring in the local xy plane."""
    c = [(math.cos(2 * math.pi * i / n), math.sin(2 * math.pi * i / n)) for i in range(n + 1)]
    out = []
    for (a, b), (d, e) in zip(c, c[1:]):
        out += [[(r * a, r * b, z0), (r * d, r * e, z0), (r * d, r * e, z1), (r * a, r * b, z1)],
                [(ri * a, ri * b, z1), (ri * d, ri * e, z1), (ri * d, ri * e, z0), (ri * a, ri * b, z0)],
                [(r * a, r * b, z1), (r * d, r * e, z1), (ri * d, ri * e, z1), (ri * a, ri * b, z1)],
                [(ri * a, ri * b, z0), (ri * d, ri * e, z0), (r * d, r * e, z0), (r * a, r * b, z0)]]
    face(m, out)


def cartwheel(r=1.3, m='kolo', spokes=6, t=0.2):
    """A cart's wheel in the local xy plane (thinner and lighter than v01's)."""
    hoop(m, r, r * 0.83, -t / 2, t / 2, 8 if r < 1.9 else 11)
    for i in range(spokes - (r < 1.4)):
        a = 2 * math.pi * i / (spokes - (r < 1.4)) + 0.3
        c, q, e, w, h = math.cos(a), math.sin(a), r * 0.86, 0.09, 0.07
        g = [(-w, -h), (w, -h), (0, h)]
        face('deski', [[(-y0 * q, y0 * c, z0), (e * c - y0 * q, e * q + y0 * c, z0), (e * c - y1 * q, e * q + y1 * c, z1), (-y1 * q, y1 * c, z1)]
                       for (y0, z0), (y1, z1) in zip(g[1:] + g[:1], g)])
    cyl('metal', (0, 0, -t), r * 0.2, t * 2, 5)


def sign(kind, w=2.0, h=1.5, m='deski_c', rim='zloto_c'):
    """A shop's sign: a board in the xz plane round the local origin with its trade cut out of wood on it."""
    boxr(rim, -w / 2 - 0.1, w / 2 + 0.1, -0.07, 0.07, -h / 2 - 0.1, h / 2 + 0.1)
    boxr(m, -w / 2, w / 2, -0.13, 0.13, -h / 2, h / 2)
    k = min(w / 2.0, h / 1.5)

    def cut(m_, pts):
        hull(m_, [(x * k, y, z * k) for x, z in pts for y in (-0.22, -0.12)])
    if kind == 'ryba':
        cut('srebro', [(-0.55, 0), (-0.2, 0.3), (0.25, 0.26), (0.55, 0), (0.25, -0.26), (-0.2, -0.3)])
        cut('srebro', [(0.45, 0), (0.82, 0.32), (0.74, 0), (0.82, -0.32)])
    elif kind == 'but':
        cut('lata_r', [(-0.35, 0.55), (0.12, 0.55), (0.15, -0.5), (-0.35, -0.5)])
        cut('lata_r', [(0.0, -0.08), (0.62, -0.3), (0.62, -0.5), (0.0, -0.5)])
    elif kind == 'kufel':
        cut('beczka', [(-0.42, 0.42), (0.22, 0.42), (0.16, -0.52), (-0.36, -0.52)])
        cut('swieca', [(-0.5, 0.4), (-0.3, 0.62), (0.1, 0.62), (0.32, 0.4)])
        for a, b in (((0.2, 0.25), (0.55, 0.2)), ((0.55, 0.2), (0.52, -0.25)), ((0.52, -0.25), (0.18, -0.3))):
            beam('beczka', (a[0] * k, -0.17, a[1] * k), (b[0] * k, -0.17, b[1] * k), 0.09, 0.13)
    elif kind == 'podkowa':
        q = [(0.5 * math.cos(math.radians(a)), 0.5 * math.sin(math.radians(a)) + 0.05) for a in range(-50, 231, 40)]
        for a, b in zip(q, q[1:]):
            beam('blacha', (a[0] * k, -0.17, a[1] * k), (b[0] * k, -0.17, b[1] * k), 0.09, 0.2)
    else:  # a loaf
        cut('sloj', [(-0.65, -0.3), (0.65, -0.3), (0.7, 0.05), (0.35, 0.36), (-0.35, 0.36), (-0.7, 0.05)])
        for x in (-0.3, 0.0, 0.3):
            beam('beczka', ((x - 0.08) * k, -0.24, -0.02 * k), ((x + 0.1) * k, -0.24, 0.24 * k), 0.05, 0.09)


def chair(m='drewno', cushion='lata_n'):
    """A dining chair, its seat facing -Y."""
    boxr(m, -0.55, 0.55, -0.55, 0.55, 1.0, 1.16)
    boxr(cushion, -0.45, 0.45, -0.45, 0.42, 1.16, 1.3)
    for sx in (-1, 1):
        boxr(m, sx * 0.46 - 0.08, sx * 0.46 + 0.08, -0.52, -0.36, 0, 1.0)
        beam(m, (sx * 0.46, 0.46, 0), (sx * 0.46, 0.62, 2.7), 0.15)
    for z in (1.75, 2.35):
        boxr(m, -0.46, 0.46, 0.5, 0.62, z, z + 0.3)


def dresser(w=2.8, d=1.5, h=2.4, m='drewno', n=3, out=(0, 0, 0)):
    """A chest of drawers, its front to -Y; `out`: how far each drawer (from the bottom) is pulled."""
    boxr(m, -w / 2, w / 2, -d / 2, d / 2, 0, h)
    boxr('deski_c', -w / 2 - 0.1, w / 2 + 0.1, -d / 2 - 0.12, d / 2 + 0.05, h - 0.02, h + 0.16)
    dh = (h - 0.2) / n
    for k in range(n):
        z0 = 0.1 + k * dh
        q = out[k] if k < len(out) else 0
        boxr('deski', -w / 2 + 0.14, w / 2 - 0.14, -d / 2 - 0.12 - q, -d / 2 + 0.1, z0 + 0.05, z0 + dh - 0.05)
        for s in (-1, 1):
            cyl('miedz', (s * w * 0.24, -d / 2 - 0.12 - q, z0 + dh / 2), 0.1, 0.12, 4, None, (math.pi / 2, 0, 0))


def big_clock(h=4.6):
    """A grandfather clock, stopped at the hour it was stolen."""
    boxr('drewno', -0.75, 0.75, -0.45, 0.45, 0, h * 0.22)
    boxr('drewno', -0.5, 0.5, -0.36, 0.36, h * 0.2, h * 0.74)
    boxr('cien', -0.3, 0.3, -0.42, -0.34, h * 0.27, h * 0.7)
    cyl('zloto', (0.05, -0.4, h * 0.38), 0.2, 0.1, 7, None, (math.pi / 2, 0, 0))
    boxr('zloto', 0.0, 0.08, -0.48, -0.4, h * 0.38, h * 0.68)
    boxr('drewno', -0.72, 0.72, -0.45, 0.45, h * 0.74, h)
    hull('deski_c', [(-0.85, y, h) for y in (-0.5, 0.5)] + [(0.85, y, h) for y in (-0.5, 0.5)] + [(0, y, h + 0.55) for y in (-0.5, 0.5)])
    cyl('swieca', (0, -0.43, h * 0.87), 0.5, 0.1, 10, None, (math.pi / 2, 0, 0))
    beam('metal', (0, -0.57, h * 0.87), (0.22, -0.57, h * 0.87 + 0.24), 0.05)
    beam('metal', (0, -0.57, h * 0.87), (-0.1, -0.57, h * 0.87 + 0.16), 0.05)


def mirror(w=1.7, h=2.8):
    """A gilded mirror in the xz plane, its foot at z 0, its glass to -Y."""
    boxr('zloto', -w / 2, w / 2, -0.12, 0.12, 0, h)
    boxr('lustro', -w / 2 + 0.22, w / 2 - 0.22, -0.18, -0.1, 0.22, h - 0.22)
    hull('zloto', [(-w * 0.3, y, h - 0.02) for y in (-0.1, 0.1)] + [(w * 0.3, y, h - 0.02) for y in (-0.1, 0.1)] +
         [(0, y, h + 0.5) for y in (-0.1, 0.1)])


def portrait(w=1.6, h=2.0):
    """Somebody's uncle in a gilded frame."""
    boxr('zloto_c', -w / 2, w / 2, -0.1, 0.1, 0, h)
    boxr('tusz', -w / 2 + 0.2, w / 2 - 0.2, -0.17, -0.08, 0.2, h - 0.2)
    hull('farba_n', [(x, y, z) for y in (-0.22, -0.15) for x, z in ((-0.42, 0.22), (0.42, 0.22), (0.26, 0.75), (-0.26, 0.75))])
    hull('rzepa', [(0.24 * math.cos(a), y, 1.05 + 0.32 * math.sin(a)) for y in (-0.24, -0.15) for a in [k * math.pi / 3 for k in range(6)]])
    hull('beczka', [(-0.2, y, 0.95) for y in (-0.28, -0.22)] + [(0.2, y, 0.95) for y in (-0.28, -0.22)] + [(0, y, 1.04) for y in (-0.28, -0.22)])


def harp(h=3.4):
    """A gilded harp in the xz plane."""
    beam('zloto', (-0.9, 0, 0.1), (-0.95, 0, h), 0.24)
    beam('zloto', (-0.95, 0, h), (-0.1, 0, h - 0.45), 0.2)
    beam('zloto', (-0.1, 0, h - 0.45), (0.85, 0, h - 0.1), 0.2)
    beam('zloto', (0.85, 0, h - 0.1), (-0.8, 0, 0.2), 0.3)
    for k in range(4):
        x = -0.65 + k * 0.32
        beam('srebro', (x, 0, 0.45 + (x + 0.8) * 1.75), (x, 0, h - 0.5 + 0.08 * k), 0.04)
    boxr('zloto_c', -1.2, 0.2, -0.35, 0.35, -0.1, 0.16)


def bust(h=2.2):
    """A nobleman's marble bust, a goblin's pot for its hat."""
    boxr('kamien', -0.5, 0.5, -0.5, 0.5, 0, 0.9)
    hull('swieca', [(x, y, 0.9) for x in (-0.3, 0.3) for y in (-0.2, 0.2)] + [(x, y, 1.5) for x in (-0.6, 0.6) for y in (-0.25, 0.25)] +
         [(x, 0, 1.68) for x in (-0.25, 0.25)])
    blob('swieca', (0, -0.03, 2.05), (0.32, 0.34, 0.42), 3, 10)
    cyl('miedz', (0, 0, 2.2), 0.42, 0.4, 8, 0.34, (0.12, 0.1, 0))


def bathtub(gold=True):
    """A tin bath, full of coins."""
    n = 10

    def r(k, z):
        return [(k * 1.7 * math.cos(2 * math.pi * i / n), k * 0.95 * math.sin(2 * math.pi * i / n), z) for i in range(n)]
    hull('blacha', r(0.75, 0.25) + r(1.0, 1.35))
    hull('rdza', r(1.06, 1.3) + r(1.06, 1.45))
    if gold:
        hull('zloto', r(0.92, 1.44) + [(0.2, 0, 2.0), (-0.5, 0.1, 1.9), (0.8, -0.1, 1.75)])
    for x in (-0.9, 0.9):
        for y in (-0.45, 0.45):
            limb('miedz', (x, y, 0), (x * 0.9, y * 0.9, 0.4), 0.12, 0.17, 4)


def disc(c, n, r=0.2, t=0.07, m='zloto', seed=0):
    """A coin lying on a slope of normal n (no underside)."""
    q = Vector(n).to_track_quat('Z', 'Y').to_matrix().to_4x4()
    M = Matrix.Translation(Vector(c)) @ q
    k = 5
    lo = [M @ Vector((r * math.cos(i * math.tau / k + seed), r * math.sin(i * math.tau / k + seed), -0.05)) for i in range(k)]
    hi = [M @ Vector((r * math.cos(i * math.tau / k + seed), r * math.sin(i * math.tau / k + seed), t)) for i in range(k)]
    face(m, [hi] + [(lo[i], lo[(i + 1) % k], hi[(i + 1) % k], hi[i]) for i in range(k)])


GOLD = []


def gold_z(x, y):
    hits = [t.ray_cast(Vector((x, y, 50)), Vector((0, 0, -1)))[0] for t in GOLD]
    return max([h.z for h in hits if h] or [0.0])


def gold_heap(x, y, rx, ry, h, seed, coins=30, seg=14, rows=4, rz=0.0, mats=('zloto', 'zloto_c')):
    """A heap of coins: a lumpy hill of two golds, loose coins on its skin and at its foot."""
    rr = random.Random(seed)
    c, s = math.cos(rz), math.sin(rz)
    lump = [rr.uniform(0, 6.28) for _ in range(3)]

    def z(a, k):
        w = 1 + 0.16 * math.sin(3 * a + lump[0]) + 0.1 * math.sin(5 * a + lump[1])
        return max(-0.2, h * (1 - (k * 1.03) ** 1.35) * (w if k > 0.05 else 1) + 0.16 * h * math.sin(4 * k + 2 * a + lump[2]) * k * (1 - k))

    def p(a, k):
        e = 1 + 0.1 * math.sin(3 * a + lump[1]) + 0.05 * math.sin(7 * a)
        u, v = rx * k * e * math.cos(a), ry * k * e * math.sin(a)
        return Vector((x + u * c - v * s, y + u * s + v * c, -0.25 if k >= 1 else z(a, k)))
    g = [[p(2 * math.pi * (i + 0.5 * (j % 2)) / seg, [1.0, 0.8, 0.55, 0.28][j] if rows == 4 else [1.0, 0.66, 0.3][j]) for i in range(seg)]
         for j in range(rows)]
    top = p(0, 0)
    skin = []
    for j in range(rows - 1):
        for i in range(seg):
            a, b = g[j][i], g[j][(i + 1) % seg]
            q = (i if j % 2 == 0 else i + 1) % seg
            d, e = g[j + 1][(q - (0 if j % 2 else 0)) % seg], g[j + 1][(i + 1) % seg]
            # (rows are half a step apart: two triangles a step)
            if j % 2 == 0:
                tr = [(a, b, g[j + 1][i]), (b, g[j + 1][(i + 1) % seg], g[j + 1][i])]
            else:
                tr = [(a, b, g[j + 1][(i + 1) % seg]), (a, g[j + 1][(i + 1) % seg], g[j + 1][i])]
            for t in tr:
                face(mats[0] if rr.random() < 0.68 else mats[1], [t])
                skin.append(t)
    for i in range(seg):
        face(mats[0] if i % 3 else mats[1], [(g[-1][i], g[-1][(i + 1) % seg], top)])
        skin.append((g[-1][i], g[-1][(i + 1) % seg], top))
    from mathutils.bvhtree import BVHTree
    # (things stuck in the gold ask gold_z() how high its skin is)
    tree = BVHTree.FromPolygons([v for t in skin for v in t], [(3 * i, 3 * i + 1, 3 * i + 2) for i in range(len(skin))])
    GOLD.append(tree)
    for k in range(coins):
        a, q = rr.uniform(0, 6.28), rr.uniform(0.15, 1.12)
        if q >= 0.97:
            u, v = rx * q * math.cos(a), ry * q * math.sin(a)
            disc((x + u * c - v * s, y + u * s + v * c, 0.16), (rr.uniform(-0.2, 0.2), rr.uniform(-0.2, 0.2), 1), 0.2, 0.06,
                 'zloto', rr.uniform(0, 1))
            continue
        o = p(a, q)
        o = tree.ray_cast(Vector((o.x, o.y, 50)), Vector((0, 0, -1)))[0] or o
        n = (p(a + 0.15, q) - p(a - 0.15, q)).cross(p(a, max(0.02, q - 0.12)) - p(a, min(0.98, q + 0.12)))
        n = n.normalized() if n.length > 1e-6 else Vector((0, 0, 1))
        if n.z < 0:
            n = -n
        if k % 2:                                          # every other one lies half in the gold: its face alone
            d = (n + Vector((rr.uniform(-0.3, 0.3), rr.uniform(-0.5, 0.1), 0.3))).to_track_quat('Z', 'Y').to_matrix()
            face(rr.choice(('zloto', 'zloto_c', 'srebro')), [[o + n * 0.03 + d @ Vector((0.25 * math.cos(i * math.tau / 5), 0.25 * math.sin(i * math.tau / 5), 0)) for i in range(5)]])
            continue
        disc(o + n * 0.03, n + Vector((rr.uniform(-0.4, 0.4), rr.uniform(-0.4, 0.4), 0.3)), 0.23, 0.08,
             rr.choice(('zloto', 'zloto', 'zloto_c', 'srebro')), rr.uniform(0, 1))
    return p


def flat_coin(x, y, z, rr, r=0.18):
    """A coin trodden into the floor: one tilted face, its lower rim in the earth."""
    q = Vector((rr.uniform(-0.24, 0.24), rr.uniform(-0.3, 0.1), 1)).to_track_quat('Z', 'Y').to_matrix()
    a = rr.uniform(0, 1.2)
    face('zloto' if rr.random() < 0.75 else 'zloto_c', [[Vector((x, y, z + 0.05)) + q @ Vector((r * math.cos(a + k * math.tau / 5), r * math.sin(a + k * math.tau / 5), 0)) for k in range(5)]])


def loose_coins(pts, seed, spread=0.8):
    rr = random.Random(seed)
    for x, y in pts:
        x, y = x + rr.uniform(-spread, spread), y + rr.uniform(-spread, spread)
        if (abs(x) < 3.2 and -49 < y < -20) or (7.8 < x < 13.4 and 1 < y < 9):      # on a rug
            disc((x, y, 0.3), (rr.uniform(-0.1, 0.1), rr.uniform(-0.1, 0.1), 1), 0.17, 0.05, 'zloto', rr.uniform(0, 1))
        else:
            flat_coin(x, y, 0.21 if -58 < y < -41 else yard_z(x, y), rr)


def coin_trail(n=54):
    """What the carts lose on their way: a coin here and there by the gate, handfuls at the foot of the hoard."""
    rr = random.Random(19)
    for k in range(n):
        d = ((k + 0.5) / n) ** 0.5
        p, q = track_at(d)
        p = p + q * rr.gauss(0, 0.75 + 0.7 * d)
        flat_coin(p.x, p.y, yard_z(p.x, p.y), rr, rr.uniform(0.16, 0.21))
    for x, y, a, h in ((-4.6, 5.0, 0.55, 0.2), (-2.9, 7.0, 0.8, 0.3), (-4.4, 8.4, 0.6, 0.24), (-0.6, 8.8, 1.0, 0.4)):
        cyl('zloto', (x, y, yard_z(x, y) - 0.04), a, h, 7, a * 0.3, (0, 0, x))


def rolled_rug(c, L, r, rz, cols, tilt=0.0):
    """A carpet rolled up and tied: border, field, border, its end coiled, a flap of it loose."""
    n = 7
    with place(c, rz=rz, ry=tilt):
        q = [(math.cos(math.tau * i / n), math.sin(math.tau * i / n)) for i in range(n + 1)]
        for x0, x1, m in ((-L / 2, -L / 2 + 0.5, cols[0]), (-L / 2 + 0.5, L / 2 - 0.5, cols[1]), (L / 2 - 0.5, L / 2, cols[0])):
            face(m, [[(x0, r * d, r * e + r), (x1, r * d, r * e + r), (x1, r * a, r * b + r), (x0, r * a, r * b + r)] for (a, b), (d, e) in zip(q, q[1:])])
        for s in (-1, 1):
            face(cols[1], [[(s * L / 2, s * r * a, r * b + r) for a, b in q[:n]]])
            face(cols[0], [[(s * (L / 2 + 0.03), s * r * 0.5 * a, r * 0.5 * b + r) for a, b in q[:n]]])
        face(cols[0], [[(-L / 2, 0, 0.04), (-L / 2, -r * 2.1, 0.05), (L / 2 - 0.3, -r * 1.8, 0.07), (L / 2, 0, 0.04)]])


def loot_pile(x, y, rz, kind):
    """A low pile of loot dropped at the yard's edge, waiting to be counted."""
    z = yard_z(x, y)
    with place((x, y, z - 0.05), rz=rz):
        if kind == 'skrzynie':          # crates and a carpet leaning on them
            crate((0, 0, 0.8), 1.6, 0.15)
            crate((1.75, 0.25, 0.6), 1.2, -0.25, m='deski_s')
            crate((0.15, 0.1, 2.0), 1.0, 0.6, m='deski_z')
            rolled_rug((-0.5, -1.25, 0.0), 4.0, 0.36, 0.12, ('lata_m', 'dywan'))
            coin_sack((-1.55, 0.35, 0), 0.6, 21, True)
            solid(-2.2, 2.5, -0.85, 0.9, 0, 1.6)
            solid(-2.5, 1.5, -1.7, -0.85, 0, 0.7)          # the carpet: stepped over
        elif kind == 'kufer':           # a chest that split when it fell: a stave out, the lid beside it, its gold run out
            with place((0, 0, 0.0), rx=0.12):
                boxr('beczka', -1.2, 1.2, -0.7, -0.55, 0, 0.55)
                boxr('beczka', -1.2, 1.2, 0.55, 0.7, 0, 1.15)
                for s in (-1, 1):
                    boxr('beczka', s * 1.2 - 0.09, s * 1.2 + 0.09, -0.7, 0.7, 0, 1.1)
                    boxr('obrecz', s * 0.75 - 0.12, s * 0.75 + 0.12, -0.75, 0.75, 0, 0.62)
            with place((0.35, 1.0, 0.42), rx=0.95, rz=0.2):
                boxr('beczka', -1.25, 1.25, -0.7, 0.7, -0.08, 0.2)
                for s in (-1, 1):
                    boxr('obrecz', s * 0.75 - 0.12, s * 0.75 + 0.12, -0.75, 0.75, -0.12, 0.25)
            gold_heap(0.0, -0.55, 1.6, 1.6, 1.0, 5, 6, 8, 3)
            goblet((-1.1, -1.75, 0.18), 0.8, 'srebro', (1.35, 0, 0.5))
            rolled_rug((2.2, -0.3, 0.0), 3.4, 0.34, 1.35, ('lata_f', 'dywan2'))
            solid(-1.4, 2.7, -1.2, 1.7, 0, 1.3)
        else:                           # tonight's: a crate, a keg on its side, a candlestick, plates
            crate((0, 0, 0.7), 1.4, 0.3, m='deski_s')
            barrel((1.0, 0.75, 0.6), 1.7, 0.66, (0, math.pi / 2, 0.5))
            candlestick((0.05, 0.0, 1.32), 1.5, 'zloto', False)
            plate((-0.75, -0.75, 0.36), 0.55, 'srebro', (0.85, 0, -0.6))
            coin_sack((-1.2, 0.35, 0), 0.6, 22)
            solid(-1.7, 1.7, -0.8, 1.4, 0, 1.4)


def coin_sack(c, s=0.8, seed=0, open_=False, m='worek'):
    """A sack of coins: tied, or open with the gold showing."""
    x, y, z = c
    if not open_:
        sack(c, s, (0, 0, seed * 1.3), 700 + seed, m)
        return
    blob(m, (x, y, z + 0.75 * s), (1.0 * s, 0.92 * s, 0.85 * s), 700 + seed, 10)
    cyl(m, (x, y, z + 1.2 * s), 0.62 * s, 0.35 * s, 8, 0.78 * s)
    cyl('zloto', (x, y, z + 1.45 * s), 0.66 * s, 0.3 * s, 7, 0.2 * s)


def pole_lamp(x, y, h=4.3):
    """A torch in a stolen pot on a crooked pole."""
    limb('kora', (x, y, -0.4), (x + 0.1, y, h), 0.18, 0.14, 4)
    cyl('metal', (x + 0.1, y, h - 0.1), 0.24, 0.4, 5, 0.36)
    flame((x + 0.1, y, h + 0.2), 0.62)
    LIGHTS.append((tuple(XF @ Vector((x, y, h + 0.8))), 220, (1.0, 0.55, 0.25)))


def pennant(x, y, h, rz, mats, seed):
    """A patchwork flag laced along its pole (no crossbar), a goblin's grin of gold on it."""
    with place((x, y, 0), rz=rz):
        limb('kora', (0, 0, -0.4), (0.15, 0, h), 0.2, 0.12, 5)
        cloth(lambda u, v: (0.2 + 2.5 * u, 0.25 * math.sin(u * 5) * u, h - 0.5 - 3.6 * v * (1 - 0.35 * u) - 0.5 * u), 3, 2, mats, seed, 0.1)
        cyl('zloto', (0.15, 0, h - 0.05), 0.26, 0.5, 6, 0.05)


# ---------------------------------------------------------------- the palisade
def ell(t, k=1.0):
    return Vector((EA * k * math.cos(t), EYC + EB * k * math.sin(t), 0.0))


def pal_paths():
    """Two crooked runs (left, right) from the gate round to the rock bank."""
    t0 = -math.pi / 2 - math.asin(8.6 / EA)
    t1 = -math.pi - math.asin((38.0 - EYC) / EB)
    out = []
    for s in (1, -1):
        run = []
        for i in range(27):
            t = t0 + (t1 - t0) * i / 26
            p = ell(t, 1.0 + 0.012 * math.sin(i * 1.7 + s))
            run.append(Vector((p.x * s, p.y, 0)))
        out.append(run)
    return out


PAL2 = pal_paths()


def along(path, d):
    for i in range(len(path) - 1):
        L = (path[i + 1] - path[i]).length
        if d <= L + 1e-6:
            return path[i].lerp(path[i + 1], d / L), (path[i + 1] - path[i]).normalized()
        d -= L
    return path[-1], (path[-1] - path[-2]).normalized()


def plen(path):
    return sum((path[i + 1] - path[i]).length for i in range(len(path) - 1))


JUNK = ['door', 'bed', 'cart', 'wheels', 'tin', 'table', 'doors', 'sign', 'cart', 'bed', 'door', 'oars', 'wheels', 'tin', 'doors', 'bed']


def junk_panel(kind, k):
    """What stands in a gap of the palisade, about 4 wide, its good side out (-Y) and in."""
    rr = random.Random(k * 13)
    lean = rr.uniform(-0.09, 0.09)
    if kind in ('door', 'doors'):
        cols = ('farba_n', 'farba_z', 'lata_m', 'deski_z', 'farba_f')
        for j in range(2 if kind == 'doors' else 1):
            with place((-1.15 + 2.35 * j if kind == 'doors' else 0, 0.1 * j, -0.15), ry=lean + 0.05 * j):
                door(2.2, 4.6 - 0.5 * j, cols[(k + j) % 5], 1 if j else -1)
        if kind == 'door':
            for s in (-1, 1):
                limb('kora', (s * 1.6, 0, -0.4), (s * 1.7, 0.1, 4.4), 0.36, 0.3, 5)
    elif kind == 'bed':
        with place((0, 0, 0), ry=lean):
            bed_end(3.6, 4.0, 'drewno', ('lata_n', 'lata_f', 'lata_z')[k % 3], k)
    elif kind == 'cart':
        with place((0, 0, 0), ry=lean):
            cart_side(4.0, 3.6, k)
    elif kind == 'wheels':
        for x, r, m in ((-1.0, 1.45, 'kolo'), (1.35, 1.1, 'farba_n')):
            with place((x, 0, r - 0.1), rx=math.pi / 2 + 0.06):
                cartwheel(r, m)
        beam('kora', (-2.1, 0.2, 2.4), (2.1, 0.2, 1.8), 0.24)
    elif kind == 'tin':
        for j, (x, w, h, m) in enumerate(((-1.1, 1.9, 4.2, 'blacha'), (0.75, 1.9, 3.7, 'rdza'))):
            box(m, (x, 0.13 * j, h / 2 - 0.1), (w, 0.12, h), (0, lean + 0.06 * j, 0))
        beam('belki', (-2.0, -0.2, 1.4), (1.8, -0.1, 1.7), 0.18, 0.34)
    elif kind == 'table':
        with place((0, 0, 1.9), ry=lean):
            cyl('drewno', (0, 0.1, 0), 1.95, 0.22, 10, None, (math.pi / 2, 0, 0))
            cyl('deski', (0, -0.12, 0), 1.5, 0.1, 10, None, (math.pi / 2, 0, 0))
        for x in (-0.9, 0.9):
            beam('drewno', (x, 0.2, 1.4), (x * 1.3, 1.5, 0.0), 0.2)
    elif kind == 'sign':
        for s in (-1, 1):
            limb('kora', (s * 1.5, 0.15, -0.4), (s * 1.45, 0.15, 4.0), 0.28, 0.22, 5)
        with place((0, -0.15, 2.9), ry=lean):
            sign('chleb', 3.0, 1.8, 'farba_n')
        with place((0.1, -0.15, 0.95), ry=-lean):
            sign('but', 2.6, 1.3, 'deski_s', 'deski_c')
    else:  # oars and a rudder
        for j in range(5):
            x = -1.6 + j * 0.8
            h = 4.6 + rr.uniform(-0.5, 0.7)
            limb('deski', (x, 0, -0.3), (x + 0.2, 0.1, h - 1.3), 0.13, 0.13, 5)
            hull('deski_s' if j % 2 else 'farba_n', [(x + 0.2 + q, y, z) for q, z in ((-0.12, h - 1.4), (0.12, h - 1.4), (-0.32, h - 0.8), (0.32, h - 0.8), (-0.28, h), (0.28, h))
                                                  for y in (0.04, 0.16)])
        beam('kora', (-2.0, 0.3, 1.4), (2.0, 0.3, 1.7), 0.26)


def stake(m, p, top, r, tip):
    """A sharpened pale from the ground up, no hidden ends."""
    ax = (top - p).normalized()
    q = [Vector((math.cos(2 * math.pi * i / 5), math.sin(2 * math.pi * i / 5), 0)) * r for i in range(6)]
    face(m, [[p + a - Vector((0, 0, 0.5)), p + b - Vector((0, 0, 0.5)), top + b * 0.86, top + a * 0.86] for a, b in zip(q, q[1:])])
    face('sloj', [[top + a * 0.86, top + b * 0.86, top + ax * tip] for a, b in zip(q, q[1:])])


def palisade():
    global G
    rr = random.Random(12)
    kk = 0
    for side, path in enumerate(PAL2):
        total = plen(path)
        step = total / 8
        gaps = [step * (k + 0.55) + rr.uniform(-0.8, 0.8) for k in range(8)]
        G = 'lupy_palisady'
        for d in gaps:
            p, t = along(path, d)
            rz = math.atan2(t.y, t.x) + (math.pi if side == 1 else 0)
            with place((p.x, p.y, 0), rz=rz + (math.pi if side == 0 else 0) * 0):
                junk_panel(JUNK[kk % len(JUNK)], kk)
            kk += 1
        G = 'palisada'
        d = 0.4
        while d < total:
            if any(abs(d - g) < 2.3 for g in gaps):
                d += 0.5
                continue
            p, t = along(path, d)
            wave = 0.5 + 0.5 * math.sin(d * 0.35 + side * 2)
            h = 3.2 + 1.6 * wave + rr.uniform(-0.4, 0.7)
            r = rr.uniform(0.4, 0.58)
            top_ = p + Vector((rr.uniform(-0.4, 0.4), rr.uniform(-0.4, 0.4), h))
            stake('kora' if rr.random() < 0.72 else 'deski_s', p, top_, r, rr.uniform(0.7, 1.1))
            d += rr.uniform(1.4, 1.95)
        for i in range(len(path) - 1):
            a, b = path[i], path[i + 1]
            c = (a + b) / 2
            with place((c.x, c.y, 0), rz=math.atan2((b - a).y, (b - a).x)):
                L = (b - a).length / 2 + 0.2
                solid(-L, L, -0.6, 0.6, -0.5, 9)


# ---------------------------------------------------------------- the gate: a goblin's head made of a stolen boat
def boat(L=8.6, B=2.7, H=3.1, cols=('farba_z', 'lata_z', 'deski_z')):
    """A rowing boat keel up over the local origin, along x; its gunwale at z 0."""
    n = 8
    prof = [(1.0, 0.0), (0.93, 0.42), (0.62, 0.8), (0.0, 1.0)]

    def p(i, j, s, off=0.0):
        t = -1 + 2 * i / n
        w = max(0.06, 1 - abs(t) ** 2.4)
        kb, kh = prof[j]
        return Vector((t * (L - off), s * max(0.02, B * w * kb - off), H * (0.55 + 0.45 * w) * kh - 0.55 * abs(t) ** 2 - (off if j else 0)))
    for s in (-1, 1):
        for i in range(n):
            for j in range(3):
                q = [p(i, j, s), p(i + 1, j, s), p(i + 1, j + 1, s), p(i, j + 1, s)]
                r = [p(i, j, s, 0.16), p(i + 1, j, s, 0.16), p(i + 1, j + 1, s, 0.16), p(i, j + 1, s, 0.16)]
                if s > 0:
                    q.reverse()
                    r.reverse()
                face(cols[j], [q])
                face('deski_c', [r[::-1]])
        for i in range(n):  # the gunwale
            a, b = p(i, 0, s), p(i + 1, 0, s)
            beam('belki', a, b, 0.3, 0.36)
    for i in range(n):  # the keel
        beam('belki', p(i, 3, 1) + Vector((0, 0, 0.1)), p(i + 1, 3, 1) + Vector((0, 0, 0.1)), 0.34, 0.3)
    for x in (-3.4, 0.0, 3.4):  # its benches, seen from under
        boxr('deski', x - 0.45, x + 0.45, -B * 0.82, B * 0.82, 0.35, 0.5)


def gate():
    global G
    G = 'brama'
    gy = -45.0
    # left: a wardrobe on two barrels' heads, a strongbox and a crate on it
    with place((-7.6, gy, 0), rz=0.06):
        boxr('drewno', -1.6, 1.6, -1.3, 1.3, -0.2, 4.6)
        boxr('deski_c', -1.8, 1.8, -1.5, 1.45, 4.5, 4.85)
        for s in (-1, 1):
            boxr('farba_f', s * 0.8 - 0.68, s * 0.8 + 0.68, -1.42, -1.28, 0.4, 4.2)
            boxr('lata_m', s * 0.8 - 0.42, s * 0.8 + 0.42, -1.5, -1.4, 2.5, 3.8)
            boxr('farba_n', s * 0.8 - 0.62, s * 0.8 + 0.62, 1.28, 1.4, 0.4, 4.2)
        with place((0.1, 0, 4.85), rz=0.16):
            boxr('beczka', -1.45, 1.45, -1.1, 1.1, 0, 1.5)
            for x in (-0.95, 0.95):
                boxr('obrecz', x - 0.16, x + 0.16, -1.18, 1.18, 0, 1.56)
            cyl('zloto_c', (0, -1.08, 0.8), 0.36, 0.16, 7, None, (math.pi / 2, 0, 0))
        boxr('deski_s', -1.2, 1.2, -1.0, 1.0, 6.36, 7.3)
        solid(-1.8, 1.8, -1.5, 1.5, 0, 9)
    # right: a cart stood on its tail, a wheel on its outer side, sacks at its foot
    with place((7.6, gy, 0), rz=-0.05):
        boxr('deski', -1.5, 1.5, -0.2, 0.2, -0.2, 7.1)
        for s in (-1, 1):
            boxr('deski_s', s * 1.5 - 0.14, s * 1.5 + 0.14, -1.35, 1.2, -0.2, 6.3)
            beam('belki', (s * 1.2, 0.35, -0.3), (s * 1.25, 0.35, 7.4), 0.4)
        for z in (1.2, 3.4, 5.6):
            boxr('belki', -1.35, 1.35, -0.45, -0.2, z - 0.2, z + 0.2)
        with place((0.0, -0.75, 3.4), rx=math.pi / 2):
            cartwheel(1.35, 'kolo')
        with place((0.15, 0.85, 3.6), rx=math.pi / 2):
            cartwheel(1.25, 'farba_n')
        solid(-1.8, 1.8, -1.4, 1.4, 0, 9)
    coin_sack((9.9, gy - 1.6, 0), 0.85, 1)
    coin_sack((9.2, gy - 2.7, 0), 0.7, 2, True)
    barrel((-10.2, gy - 1.2, 0), 2.1, 0.8)
    solid(8.4, 10.8, gy - 3.4, gy - 0.8, 0, 1.6)
    solid_cyl(-10.2, gy - 1.2, 0.85, 0, 2.2)
    # the head
    with place((0.0, gy, 7.35), ry=0.035):
        boat()
        # eyes: tarnished brass trays on the strakes, a small dull glow in them under heavy brows, one pupil bigger than
        # the other; a nose (a tin funnel), the ears
        for x, r, q in ((-2.6, 1.15, 0.42), (2.5, 1.0, 0.32)):
            with place((x, -2.42, 1.35), rx=math.pi / 2 - 0.42):
                cyl('zloto_c', (0, 0, 0), r, 0.2, 9, r * 0.9)
                cyl('rdza', (0, 0, 0.17), r * 0.76, 0.08, 9)
                cyl('ogien', (0, -0.1, 0.2), r * 0.52, 0.1, 7)
                cyl('cien', (0.1, -0.14, 0.27), q * 0.7, 0.12, 5)
        beam('belki', (-4.5, -1.7, 2.5), (-1.15, -2.85, 1.5), 0.36, 0.62)
        beam('belki', (4.3, -1.75, 2.35), (1.1, -2.85, 1.55), 0.36, 0.62)
        cyl('miedz', (0, -2.3, 0.75), 0.75, 2.1, 8, 0.16, (math.pi / 2 + 0.3, 0, 0))
        for s in (-1, 1):
            with place((s * 7.6, -0.4, 0.4), rz=s * 0.12):
                cloth(lambda u, v: (s * (5.2 * u), 0.5 * u, 2.3 * u ** 1.3 + (1 - u) ** 0.8 * (v - 0.4) * 2.6 * s + 0.35 * math.sin(u * 3) * v),
                      4, 2, ('lata_z', 'farba_z', 'deski_z'), 31 + s, 0.16)
                beam('kora', (0, 0.3, 0.2), (s * 5.0, 0.65, 2.1), 0.2)
        # its teeth: stakes' ends nailed under the gunwale, no two alike: long and short, crooked, two snapped off, gaps
        for x, w, h, lean, snap, m in ((-5.1, 0.24, 0.9, 0.2, 0, 'sloj'), (-4.35, 0.36, 1.6, 0.12, 0, 'plotno'), (-3.4, 0.3, 0.55, -0.1, 1, 'sloj'), (-2.75, 0.2, 0.85, 0.16, 0, 'plotno2'),
                                       (-1.3, 0.34, 0.6, 0.05, 1, 'plotno'), (1.7, 0.26, 1.1, -0.2, 0, 'sloj'), (2.45, 0.32, 0.7, 0.08, 0, 'zloto_c'), (3.9, 0.36, 0.5, 0.0, 1, 'plotno2'),
                                       (4.6, 0.34, 1.75, -0.14, 0, 'plotno'), (5.3, 0.2, 0.7, -0.2, 0, 'sloj')):
            y = -2.7 * (1 - (abs(x) / 8.6) ** 2.4) - 0.1
            z = -0.55 * (x / 8.6) ** 2
            end = [(x + lean * h - w * 0.75, y, z - h), (x + lean * h + w * 0.2, y, z - h * 0.6), (x + lean * h + w * 0.7, y, z - h * 0.85)] if snap else [(x + lean * h, y, z - h)]
            hull(m, [(x + q, y + v, z + 0.15) for q in (-w, w) for v in (-0.12, 0.12)] + end)
        # inside: the way's lamps on the benches' ends, a shop's sign to whoever leaves
        lantern((-3.4, 1.2, 0.0), 0.62, True, 0.0)
        lantern((3.4, 1.2, 0.0), 0.62, True, 0.0)
        with place((0, 2.55, 0.95), rz=math.pi, rx=0.3):
            sign('ryba', 3.0, 1.7, 'farba_n')
        for x, m, q in ((-3.3, 'blacha', 0.8), (3.4, 'miedz', 0.95)):
            with place((x, 2.3, 1.3), rx=-math.pi / 2 + 0.42):
                cyl(m, (0, 0, 0), q, 0.2, 9, q * 0.9)
                cyl('rdza', (0, 0, 0.18), q * 0.4, 0.14, 7)
    # stakes shoulder the gate's sides
    for x in (-9.9, -10.9, 9.9, 10.9):
        limb('kora', (x, gy + 0.9, -0.4), (x * 1.01, gy + 0.9, 5.2 + 0.4 * (abs(x) > 10)), 0.42, 0.36, 5)
        limb('sloj', (x * 1.01, gy + 0.9, 5.15 + 0.4 * (abs(x) > 10)), (x * 1.01, gy + 0.9, 6.4), 0.36, 0, 5)


# ---------------------------------------------------------------- the lookouts (their decks and ladders as in v02)
def lookout(x, y, rz, k, cols, seed):
    """Three crooked poles, a deck of cupboard doors, the barrel nest, a patchwork parasol over the scout."""
    global G
    G = 'czatownia'
    with place((x, y, 0), rz=rz, s=k):
        zt = 11.0
        feet = [(-2.2, -1.4), (2.0, -1.6), (0.2, 2.4)]
        tops = [(-0.75, -0.45), (0.7, -0.55), (0.05, 0.85)]
        P = lambda i, z: Vector((feet[i][0] + (tops[i][0] - feet[i][0]) * z / zt, feet[i][1] + (tops[i][1] - feet[i][1]) * z / zt, z))
        for i in range(3):
            limb('kora', P(i, -0.5), P(i, zt), 0.36, 0.27, 5)
        for i, (z0, z1) in enumerate(((2.2, 4.4), (4.6, 6.8), (6.9, 9.2))):
            beam('deski_s', P(i, z0), P((i + 1) % 3, z1), 0.2, 0.36)
            beam('deski', P((i + 1) % 3, z0 + 0.2), P((i + 2) % 3, z0 + 0.5), 0.2, 0.36)
        la, lb = Vector((-0.2, -3.0, 0)), Vector((-0.05, -1.75, zt - 0.1))
        for s in (-0.5, 0.5):
            beam('deski', la + Vector((s, 0, -0.2)), lb + Vector((s, 0, 0.9)), 0.14, 0.18)
        for q in range(1, 11):
            p = la.lerp(lb, q / 11)
            beam('deski_s', p + Vector((-0.58, 0, 0)), p + Vector((0.58, 0, 0.05 * (q % 3 - 1))), 0.11, 0.15)
        with place((0, 0, zt), rz=0.2):
            boxr('deski_c', -1.8, 0.0, -1.6, 1.6, -0.25, 0.05)
            boxr('farba_n', 0.0, 1.8, -1.6, 1.6, -0.25, 0.03)
            h, r = 2.2, 1.45
            n = 10
            pts = [(rr_ * math.cos(2 * math.pi * (i + 0.5) / n), rr_ * math.sin(2 * math.pi * (i + 0.5) / n), z)
                   for z, rr_ in ((0, r * 0.9), (h * 0.5, r), (h, r * 0.92)) for i in range(n)]
            hull('beczka', pts)
            for z in (0.4, h - 0.3):
                cyl('obrecz', (0, 0, z - 0.14), r * 1.03, 0.28, n)
            cyl('cien', (0, 0, h + 0.01), r * 0.78, 0.05, n)
            limb('kora', (0.9, 0.75, 0.3), (0.35, 0.3, h + 3.9), 0.11, 0.09, 5)
            cloth(lambda u, v: (0.35 + (0.1 + 2.5 * v) * math.cos(-u * math.tau), 0.3 + (0.1 + 2.5 * v) * math.sin(-u * math.tau),
                                h + 3.8 - 1.35 * v ** 1.4 + (0.22 * math.cos(u * math.tau * 4) * v)), 8, 2, cols, seed, 0.1, True)
            beam('miedz', (-0.6, -0.9, h + 0.35), (-1.2, -2.0, h + 0.75), 0.18)
            # its rest: a forked stick lashed to the rim, the tube in the fork
            q = Vector((-0.71, -1.1, h + 0.42))
            beam('kora', (-0.66, -1.02, h - 0.35), q - Vector((0, 0, 0.12)), 0.15)
            for s in (-1, 1):
                beam('kora', q - Vector((0, 0, 0.16)), q + Vector((s * 0.2, -s * 0.11, 0.24)), 0.09)
            with place((0, -1.5, 1.05), rx=0.1):
                sign('ryba' if seed % 2 else 'kufel', 1.5, 1.1, 'deski_s')
    light((x, y - 1.0, 11 * k + 4.0), 160, (1.0, 0.6, 0.3))


def lookouts():
    lookout(-28.0, -33.0, 0.0, 1.3, ('plotno2', 'lata_m', 'plotno2', 'lata_r'), 21)
    lookout(30.0, -36.0, 0.6, 1.0, ('lata_f', 'lata_r', 'lata_f', 'blacha'), 22)


# ---------------------------------------------------------------- the hoard and the chief's throne
HX, HY = 10.0, 18.0


def hoard():
    """The hero: a hill of gold in front of which a stair of drawers climbs to the chief's throne."""
    global G
    G = 'zloto'
    gold_heap(HX - 6.4, HY + 1.0, 6.6, 5.6, 4.6, 1, 34)
    gold_heap(HX + 6.6, HY + 1.2, 6.4, 5.4, 4.0, 2, 32)
    gold_heap(HX, HY + 4.2, 6.6, 3.6, 4.4, 3, 6)
    gold_heap(HX - 10.6, HY - 3.8, 2.7, 2.2, 1.5, 4, 9, 10, 3)
    gold_heap(HX + 10.8, HY - 3.4, 2.5, 2.2, 1.4, 5, 8, 10, 3)
    for x, y, a, b, h in ((HX - 6.4, HY + 1.0, 6.6, 5.6, 4.6), (HX + 6.6, HY + 1.2, 6.4, 5.4, 4.0), (HX, HY + 4.2, 6.6, 3.6, 4.4)):
        for p, q, z in ((0.92, 0.36, 0.3), (0.7, 0.68, 0.45), (0.36, 0.9, 0.3), (0.45, 0.45, 0.72)):
            solid(x - a * p, x + a * p, y - b * q, y + b * q, 0, h * z)
    G = 'skarb'
    # shinies stuck in the hills (each foot sunk in the gold under it)
    with place((HX - 9.6, HY + 1.6, 2.2), rz=0.35, ry=-0.1, rx=0.08):
        big_clock(4.6)
    with place((HX - 6.3, HY + 0.6, 3.8), rz=0.2, ry=0.14):
        harp(3.0)
    with place((HX - 7.4, HY - 3.0, 1.35), rz=0.25, rx=-0.35):
        portrait()
    with place((HX + 8.8, HY + 0.2, 1.9), rz=-0.35, rx=-0.22):
        mirror()
    with place((HX + 5.6, HY + 0.2, 3.2), rz=-0.2, rx=-0.1, ry=0.08):
        bust()
    with place((HX + 11.2, HY - 0.2, 0), rz=-0.9):
        bathtub()
    def on(x, y, sink):
        return (HX + x, HY + y, gold_z(HX + x, HY + y) - sink)
    goblet(on(-4.6, -1.4, 0.14), 1.2, 'zloto', (0.3, 0.2, 0))
    goblet(on(3.9, -1.2, 0.14), 1.0, 'srebro', (-0.2, 0.4, 0))
    candlestick(on(-3.9, 0.2, 0.12), 2.2, 'zloto', True, (0.05, -0.12, 0))
    candlestick(on(3.9, 0.6, 0.12), 2.0, 'srebro', True, (0.0, 0.14, 0))
    crown(on(7.2, -2.7, 0.15), 0.6, 0.45, 'zloto', (0.35, -0.1, 0))
    for x, y, m, t in ((-8.8, -2.6, 'srebro', (0.9, 0.2, 0.3)), (5.0, -2.5, 'miedz', (0.8, -0.2, 0))):
        plate(on(x, y, -0.3), 0.75, m, t)
    # at the foot: forced chests, sacks of coins, rolled rugs, a globe of a lamp
    for x, y, rz, s in ((HX - 10.8, HY - 7.0, 0.7, 0.85), (HX + 9.4, HY - 6.4, -0.6, 0.9), (HX - 5.2, HY - 5.4, 0.2, 0.75)):
        chest((x, y, 0), rz, s)
        solid(x - 1.0, x + 1.0, y - 0.8, y + 0.8, 0, 1.6)
    for k, (x, y, s, o) in enumerate(((-13.2, -5.4, 0.9, 0), (-12.8, -3.2, 0.75, 1), (-7.2, -5.6, 0.7, 1), (5.4, -5.0, 0.85, 0), (6.8, -4.6, 0.7, 1),
                                      (12.4, -5.2, 0.8, 0), (-13.0, 0.6, 0.85, 0), (-12.2, 2.4, 0.7, 0), (12.9, 2.6, 0.85, 0))):
        coin_sack((HX + x, HY + y, 0), s, k, bool(o), 'worek' if k % 3 else 'worek2')
    solid(HX - 14.0, HX - 11.4, HY - 6.2, HY + 3.4, 0, 1.5)
    solid(HX + 11.4, HX + 13.8, HY - 6.0, HY + 3.4, 0, 1.5)
    with place((HX + 13.2, HY + 5.2, 0), rz=0.2):
        for k, (x, z) in enumerate(((-0.45, 0.4), (0.45, 0.4), (0.0, 1.1))):
            m = ('lata_f', 'lata_n', 'lata_m')[k]
            cyl(m, (x, 2.0, z), 0.42, 4.0, 7, None, (math.pi / 2, 0, 0))
            for y in (-2.02, 2.02):
                cyl('swieca', (x, y + 0.02, z), 0.3, 0.05, 6, None, (math.pi / 2, 0, 0))


def throne():
    """The stair of drawers, the platform of chests of drawers and the throne: a cart's wheel for its halo, spoons and
    trays for its rays, two barrels' halves for its arms, somebody's velvet cushions."""
    global G
    G = 'tron'
    x0, y0 = HX, HY
    tz = 3.3
    with place((x0, y0, 0)):
        for s, m, w in ((-1, 'drewno', 2.7), (1, 'farba_z', 2.7)):    # the platform: two dressers side by side
            with place((s * 1.42, -0.5, 0)):
                dresser(w, 3.2, tz - 0.16, m, 3)
        # the stair: a wide chest whose drawers are pulled out one less than the other
        for k, (d, z) in enumerate(((4.05, 0.82), (3.2, 1.64), (2.35, 2.46))):
            y1 = -2.1
            boxr(('deski', 'deski_s', 'deski')[k], -1.7, 1.7, y1 - d + 0.0, y1, 0.0 if k == 0 else z - 0.8, z)
            boxr('belki', -1.8, 1.8, y1 - d - 0.12, y1 - d, z - 0.7, z + 0.02)
            for s in (-1, 1):
                cyl('miedz', (s * 0.9, y1 - d - 0.12, z - 0.34), 0.13, 0.13, 6, None, (math.pi / 2, 0, 0))
            solid(-1.8, 1.8, y1 - d - 0.1, y1 - d + 1.2, 0, z)
        solid(-2.8, 2.8, -2.2, 1.7, 0, tz)
        # a runner down the stair's middle
        for k, (ya, yb, za, zb) in enumerate(((-6.35, -6.35, 0.1, 0.9), (-6.35, -5.4, 0.9, 0.9), (-5.45, -5.45, 0.9, 1.72), (-5.45, -4.55, 1.72, 1.72),
                                              (-4.6, -4.6, 1.72, 2.54), (-4.6, -2.3, 2.54, 2.54))):
            hull('aksamit' if k % 2 else 'aksamit2', [(x, y + (-0.05 if za != zb else 0), z + q) for x in (-0.8, 0.8) for y, z in ((ya, za), (yb, zb)) for q in (0, 0.1)] +
                 ([(x, ya + 0.06, z) for x in (-0.8, 0.8) for z in (za, zb)] if za != zb else []))
        with place((0, 0.1, tz)):
            boxr('deski_c', -1.5, 1.5, -1.1, 1.1, 0, 1.0)               # the seat: a strongbox
            for x in (-1.0, 1.0):
                boxr('zloto_c', x - 0.14, x + 0.14, -1.17, 1.15, 0, 1.04)
            cyl('zloto', (0, -1.1, 0.55), 0.3, 0.14, 7, None, (math.pi / 2, 0, 0))
            hull('aksamit', [(x, y, 1.02) for x in (-1.1, 1.1) for y in (-1.05, 0.8)] + [(x, y, 1.45) for x in (-0.95, 0.95) for y in (-0.85, 0.7)])
            for s in (-1, 1):                                           # the arms: barrels' halves
                with place((s * 1.95, -0.1, 0)):
                    barrel((0, 0, 0), 2.0, 0.62, lid='zloto_c')
                    blob('klejnot_n' if s < 0 else 'klejnot_z', (0, 0, 2.25), (0.32, 0.32, 0.34), 60 + s, 9)
            # the back: a door for a board, the wheel over it, rays of cutlery and oars round the wheel
            with place((0, 1.15, 0.6), rx=-0.07):
                boxr('farba_f', -1.35, 1.35, -0.16, 0.16, 0, 3.9)
                boxr('aksamit', -0.95, 0.95, -0.3, -0.15, 0.7, 3.4)
                boxr('zloto_c', -1.5, -1.25, -0.22, 0.22, 0, 4.1)
                boxr('zloto_c', 1.25, 1.5, -0.22, 0.22, 0, 4.1)
                with place((0, 0.3, 5.0)):
                    with place((0, 0, 0), rx=math.pi / 2):
                        cartwheel(2.15, 'zloto_c', 9, 0.24)
                    cyl('zloto', (0, -0.2, 0), 1.0, 0.22, 10, 0.9, (math.pi / 2, 0, 0))
                    # a grin beaten into the tray: two eyes and a jagged mouth
                    for s in (-1, 1):
                        hull('cien', [(s * 0.2, y, 0.12) for y in (-0.5, -0.4)] + [(s * 0.62, y, 0.36) for y in (-0.5, -0.4)] + [(s * 0.55, y, 0.08) for y in (-0.5, -0.4)])
                    for k in range(5):
                        u = -0.5 + k * 0.25
                        hull('cien', [(u - 0.13, y, -0.22 - 0.1 * (1 - (u / 0.5) ** 2)) for y in (-0.5, -0.4)] + [(u + 0.13, y, -0.22 - 0.1 * (1 - (u / 0.5) ** 2)) for y in (-0.5, -0.4)] +
                             [(u, y, -0.5 - 0.12 * (1 - (u / 0.5) ** 2)) for y in (-0.5, -0.4)])
                    for k in range(7):                                   # the rays: ladles, oars and pans by turns
                        a = math.radians(12 + 26 * k)
                        c, s = math.cos(a), math.sin(a)
                        r1 = 3.6 if k % 2 else 4.2
                        beam(('srebro', 'zloto')[k % 2], (2.1 * c, 0, 2.1 * s), (r1 * c, 0, r1 * s), 0.12, 0.22)
                        cyl(('srebro', 'miedz')[k % 2], (r1 * c + 0.3 * c, 0.1, r1 * s + 0.3 * s), 0.46 if k % 2 else 0.38, 0.16, 6, None, (math.pi / 2, 0, 0))
                    crown((0, 0, 2.2), 0.62, 0.5, 'zloto', (0.0, 0.1, 0), False)
            solid(-2.4, 2.4, 0.8, 1.6, 0, 8.0)
            solid(-1.5, 1.5, -1.1, 0.9, 0, 1.4)
            solid(-2.6, -1.4, -0.8, 0.8, 0, 2.2)
            solid(1.4, 2.6, -0.8, 0.8, 0, 2.2)
    light((x0, y0 - 2, 8.5), 700, (1.0, 0.8, 0.42))


CANOPY = {'x': (HX - 14.6, HX + 14.6), 'y': (HY - 5.6, HY + 8.6)}


def canopy():
    """The great patchwork over the hoard: every sheet, sail and tablecloth of the Meadows sewn into one, on six
    mismatched poles, highest over the throne's wheel."""
    global G
    G = 'baldachim'
    x0, x1 = CANOPY['x']
    y0, y1 = CANOPY['y']

    def P(u, v):
        x, y = x0 + (x1 - x0) * u, y0 + (y1 - y0) * v
        ridge = 1 - abs(2 * u - 1)                     # 0 at the sides, 1 over the throne
        z = 11.2 + 6.4 * ridge ** 1.25 - 1.0 * math.sin(math.pi * min(1, 2 * abs(u - 0.5)) if abs(u - 0.5) < 0.5 else 0)
        z -= 6.0 * v ** 1.2 * (0.55 + 0.45 * ridge) + 0.9 * math.sin(math.pi * v)
        return (x, y + (0.9 * math.sin(math.pi * u * 2) * (1 - v)), z)
    mats = ('plotno2', 'plotno2', 'plotno2', 'lata_r', 'lata_r', 'lata_f', 'lata_f', 'plotno', 'lata_n', 'lata_m', 'lata_z')
    pt = cloth(P, 10, 5, mats, 71, 0.16, False, True)
    fringe([pt[i][0] for i in range(11)], mats, 72, 1.5, 2)
    fringe([pt[0][j] for j in range(5, -1, -1)], mats, 73, 1.0, 1)
    fringe([pt[10][j] for j in range(6)], mats, 74, 1.0, 1)
    # the poles: a mast, a bedpost, an oar, a ladder; ropes to pegs
    for u, v, m, r in ((0.0, 0.0, 'kora', 0.3), (1.0, 0.0, 'deski', 0.28), (0.5, 0.0, 'belki', 0.36), (0.0, 1.0, 'drewno', 0.26), (1.0, 1.0, 'kora', 0.28)):
        p = Vector(P(u, v))
        foot = Vector((p.x + (0.8 if u == 1 else -0.8 if u == 0 else 0), p.y + (0 if v == 0 else 0.5), -0.5))
        if u == 0.5:       # the ridge's pole stands behind the throne, a boom of its own through the cloth
            q = Vector((HX, HY + 2.6, -0.3))
            a = Vector(P(0.5, 0.58))
            limb('belki', q, (HX, HY + 2.6, a.z + 2.2), 0.42, 0.3, 6)
            limb('belki', (HX, HY + 2.8, a.z - 0.2), p + Vector((0, -0.5, -0.1)), 0.24, 0.2, 5)
            for k in range(4):
                cyl(('miedz', 'blacha', 'zloto', 'lata_m')[k], (HX, HY + 2.6, a.z + 0.9 + 0.42 * k), 0.7 - 0.1 * k, 0.34, 8, 0.45 - 0.1 * k)
            continue
        limb(m, foot, p + Vector((0, 0, 0.5)), r, r * 0.8, 6)
        cyl('lina', p + Vector((0, 0, -0.35)), r * 1.25, 0.5, 6)
        solid_cyl(foot.x, foot.y, 0.45, 0, 9)
        out = Vector((foot.x + (2.6 if u == 1 else -2.6), foot.y + (-1.6 if v == 0 else 1.6), 0))
        beam('lina', p, out, 0.07)
        limb('kora', out + Vector((0, 0, -0.3)), out + Vector((0.1 if u else -0.1, 0, 0.7)), 0.12, 0.1, 4)
    # shop signs sewn on the front hem's ends, a chandelier's crown of lamps on the poles
    for u, kind, m in ((0.17, 'kufel', 'farba_n'), (0.83, 'podkowa', 'farba_z')):
        p = Vector(P(u, 0.0))
        with place(p + Vector((0, -0.05 if u > 0.5 else -0.3, -0.35)), ry=0.32 if u > 0.5 else -0.32):
            sign(kind, 2.4, 1.8, m)
    for u, s in ((0.0, 1), (1.0, -1)):
        p = Vector(P(u, 0.0))
        with place((p.x + s * -0.35, p.y - 0.55, 6.2)):
            lantern((0, 0, 0), 0.7)


# ---------------------------------------------------------------- the Elite's court
def court():
    """The ring where the tallyman settles quarrels: a low fence of furniture, posts with trophies at its ways in."""
    global G
    G = 'krag'
    cx, cy, r = COURT
    rr = random.Random(8)
    kinds = {}
    seg = 14.4
    a = 0.0
    k = 0
    # ways in: south-west (222, to the yard), east (0, to the kitchen), the whole north front (55 .. 125) before the throne
    while a < 360:
        mid = a + seg / 2

        def gap(c, w):
            return abs((mid - c + 180) % 360 - 180) < w
        if not (gap(222, 28) or gap(2, 18) or gap(90, 38)):
            q = math.radians(mid)
            with place((cx + r * math.cos(q), cy + r * math.sin(q), 0), rz=q + math.pi / 2 + rr.uniform(-0.06, 0.06)):
                kind = ('bed', 'cart', 'door', 'wheel', 'crates', 'bed', 'table', 'cart', 'wheel', 'door')[k % 10]
                if kind == 'bed':
                    bed_end(3.1, 2.5, ('drewno', 'deski_c')[k % 2], ('lata_n', 'lata_m', 'lata_f')[k % 3], k)
                elif kind == 'cart':
                    cart_side(3.4, 2.0, k + 3)
                elif kind == 'door':
                    with place((0, 0, 1.05), ry=math.pi / 2 + 0.05):   # a door on its side
                        with place((0, 0, -1.7)):
                            door(2.0, 3.4, ('farba_n', 'farba_z')[k % 2])
                    for s in (-1, 1):
                        limb('kora', (s * 1.5, 0.3, -0.3), (s * 1.5, 0.3, 2.4), 0.16, 0.13, 5)
                elif kind == 'wheel':
                    with place((-0.75, 0, 1.0), rx=math.pi / 2):
                        cartwheel(1.05, 'kolo')
                    with place((1.0, 0.1, 0.8), rx=math.pi / 2):
                        cartwheel(0.85, 'farba_n')
                    beam('kora', (-1.8, 0.17, 1.9), (1.8, 0.17, 1.55), 0.18)
                elif kind == 'crates':
                    crate((-0.8, 0, 0.75), 1.5, 0.1)
                    crate((0.9, 0.05, 0.6), 1.2, -0.2, m='deski_s')
                    coin_sack((-0.7, 0, 1.38), 0.55, 4, True)
                else:
                    with place((0, 0, 1.15)):                          # a table on its side
                        boxr('drewno', -1.7, 1.7, -0.1, 0.1, -1.1, 1.1)
                        for sx in (-1, 1):
                            beam('drewno', (sx * 1.4, 0.1, 0.9), (sx * 1.4, 1.5, 0.8), 0.18)
                            beam('drewno', (sx * 1.4, 0.1, -0.95), (sx * 1.4, 1.5, -1.0), 0.18)
                solid(-1.8, 1.8, -0.3, 0.45, 0, 2.6)
            k += 1
        a += seg
    # the ways' posts: a stack of helmets and pans on a pole, a goblin's mask of a barrel lid, a flag laced to it
    for c, w in ((222, 31), (2, 22)):
        for s in (-1, 1):
            q = math.radians(c + s * w)
            x, y = cx + (r + 0.1) * math.cos(q), cy + (r + 0.1) * math.sin(q)
            limb('belki', (x, y, -0.4), (x, y, 6.3), 0.34, 0.26, 6)
            for z in (1.6, 3.2):
                cyl('lina', (x, y, z), 0.42, 0.34, 5)
            with place((x, y, 6.5), rz=q + (math.pi / 2 if s * (1 if c == 222 else -1) else 0)):
                goblin_mask(1.0, 0.2)
                cyl(('blacha', 'miedz')[s > 0], (0, 0, 0.62), 0.8, 0.62, 8, 0.5, (0.0, 0.12 * s, 0))
            solid_cyl(x, y, 0.4, 0, 8)
            LIGHTS.append(((x, y, 6), 60, (1.0, 0.7, 0.4)))
    # the floor: a trampled ring, a round rug from some hall in its middle, straw at the fence
    G = 'podloga'
    n = 12
    with place((cx + 0.3, cy + 0.2, 0), rz=0.2):
        R_ = [(0.0, 'dywan2'), (1.3, 'aksamit2'), (2.9, 'lata_r'), (3.7, 'aksamit2'), (4.7, None)]
        for (r0, m), (r1, _) in zip(R_, R_[1:]):
            for i in range(n):
                p = [(q * math.cos(b * math.tau / n), q * math.sin(b * math.tau / n), 0.33) for q, b in ((r0, i), (r1, i), (r1, i + 1), (r0, i + 1))]
                face(m, [p if r0 > 0 else [p[0], p[1], p[2]]])
        for i in range(n):
            a0, a1 = i * math.tau / n, (i + 1) * math.tau / n
            face('aksamit2', [((4.75 * math.cos(a0), 4.75 * math.sin(a0), -0.1), (4.75 * math.cos(a1), 4.75 * math.sin(a1), -0.1),
                            (4.7 * math.cos(a1), 4.7 * math.sin(a1), 0.33), (4.7 * math.cos(a0), 4.7 * math.sin(a0), 0.33))])
    for x, y, q in ((3.0, -12.0, 1), (18.0, -14.6, 2), (21.8, 2.0, 3), (2.6, 1.6, 4)):
        straw(x, y, 1.1, q)


def goblin_mask(r=1.0, d=0.3):
    """A goblin's face of a barrel's lid: long ears, two tin eyes, a jagged mouth; round the local origin, to -Y."""
    cyl('farba_z', (0, -d + 0.1, 0), r, 0.18, 10, r * 0.94, (math.pi / 2, 0, 0))
    for s in (-1, 1):
        hull('farba_z', [(s * r * 0.8, y, z) for y in (-d - 0.02, -d + 0.1) for z in (-0.15 * r, 0.4 * r)] + [(s * r * 1.6, -d + 0.05, 1.05 * r)])
        cyl('ogien', (s * r * 0.4, -d - 0.08, r * 0.22), r * 0.2, 0.1, 6, None, (math.pi / 2, 0, 0))
    hull('cien', [(x * r, y, z * r) for y in (-d - 0.15, -d - 0.05) for x, z in ((-0.55, -0.2), (0.55, -0.2), (0.35, -0.6), (-0.35, -0.6))])
    for x in (-0.32, 0.02, 0.34):
        hull('swieca', [((x + q) * r, y, -0.2 * r) for q in (-0.12, 0.12) for y in (-d - 0.24, -d - 0.14)] + [(x * r, -d - 0.19, -0.48 * r)])


# ---------------------------------------------------------------- the goblins' houses, no two alike
def facing(x, y, tx=0.0, ty=-6.0):
    d = Vector((tx - x, ty - y))
    return math.atan2(d.x, -d.y)


def stovepipe(x, y, z, seed=0, h=3.0):
    rr = random.Random(seed)
    p = Vector((x, y, z))
    for k in range(3):
        q = p + Vector((rr.uniform(-0.4, 0.4), rr.uniform(-0.2, 0.2), h / 3))
        limb(('blacha', 'rdza', 'blacha')[k], p, q, 0.34, 0.32, 5)
        p = q - Vector((0, 0, 0.05))
    cyl('rdza', p - Vector((0, 0, 0.05)), 0.62, 0.32, 7, 0.12)


def house_tun():
    """A brewer's great tun on its side: a round front, a tap nobody dares to turn."""
    r, L, z = 3.7, 8.4, 3.45
    n = 14
    with place((0, 0, z), rx=-math.pi / 2):
        hull('beczka', [(q * r * math.cos(2 * math.pi * (i + 0.5) / n), q * r * math.sin(2 * math.pi * (i + 0.5) / n), w)
                        for q, w in ((0.9, -L / 2), (1.0, 0), (0.9, L / 2)) for i in range(n)])
        for w, q in ((-L / 2 + 0.7, 0.96), (-1.3, 1.02), (1.3, 1.02), (L / 2 - 0.7, 0.96)):
            cyl('obrecz', (0, 0, w - 0.22), r * q, 0.44, n)
    y = -L / 2
    with place((0, y, z), rx=math.pi / 2):
        cyl('deski', (0, 0, 0.0), r * 0.8, 0.12, n)
    hull('cien', [(x, q, w) for q in (y - 0.24, y - 0.1) for x, w in ((-1.35, 0.4), (0.95, 0.4), (0.95, 4.0), (0.3, 4.7), (-0.7, 4.7), (-1.35, 4.0))])
    beam('belki', (-1.5, y - 0.3, -0.1), (-1.45, y - 0.3, 4.1), 0.26)
    beam('belki', (1.1, y - 0.3, -0.1), (1.05, y - 0.3, 4.1), 0.26)
    beam('belki', (-1.5, y - 0.3, 4.0), (-0.6, y - 0.3, 4.95), 0.26)
    beam('belki', (1.1, y - 0.3, 4.0), (0.3, y - 0.3, 4.95), 0.26)
    with place((1.2, y - 0.35, 0.1), rz=-0.9):
        with place((1.15, 0, 0)):
            door(2.1, 4.1, 'farba_n')
    cyl('ogien', (-2.0, y - 0.12, 4.1), 0.55, 0.14, 8, None, (math.pi / 2, 0, 0))
    light((-2.0, y - 1.5, 4.0), 140, (1.0, 0.62, 0.3))
    cyl('miedz', (2.1, y, 3.7), 0.36, 1.0, 7, 0.3, (math.pi / 2, 0, 0))
    cyl('miedz', (2.1, y - 0.8, 3.0), 0.22, 0.8, 6)
    beam('drewno', (2.1, y - 0.8, 3.9), (2.1, y - 0.8, 4.6), 0.2, 0.5)
    for q in (-2.6, 2.6):   # the chocks
        for s in (-1, 1):
            hull('belki', [(s * 1.4, q + w, -0.3) for w in (-0.4, 0.4)] + [(s * 3.4, q + w, -0.3) for w in (-0.4, 0.4)] + [(s * 3.2, q + w, 1.5) for w in (-0.4, 0.4)])
    boxr('deski_s', -1.9, 1.5, y - 1.6, y + 0.1, -0.2, 0.35)
    stovepipe(0.8, 1.4, z + r - 0.3, 5)
    solid(-3.7, 3.7, -L / 2, L / 2, 0, 7.2)


def house_doors():
    """A house of nothing but doors: every one from another village."""
    cols = ('farba_n', 'lata_m', 'farba_z', 'deski_c', 'farba_f', 'deski_s', 'deski_z', 'lata_n')
    L, W, H = 7.6, 5.8, 4.9
    hull('cien', [(sx * (L / 2 - 0.25), sy * (W / 2 - 0.25), z) for sx in (-1, 1) for sy in (-1, 1) for z in (0, H - 0.12 - 0.62 * (sy > 0))])
    k = 0
    for x in (-2.7, 2.7):
        with place((x, -W / 2, 0), ry=0.03 * (1 if x > 0 else -1)):
            door(2.15, H + 0.12 * (k % 2) + 0.06, cols[k], 1)
        k += 1
    with place((1.35, -W / 2 - 0.1, 0.05), rz=-1.0):   # the one that opens
        with place((1.1, 0, 0)):
            door(2.1, 4.3, 'farba_z')
    boxr('cien', -1.45, 1.4, -W / 2 + 0.05, -W / 2 + 0.24, 0, 4.4)
    boxr('belki', -1.75, 1.75, -W / 2 - 0.15, -W / 2 + 0.2, 4.4, 5.0)
    for s in (-1, 1):
        for y in (-1.8, 0.35, 2.2):
            with place((s * L / 2, y, 0), rz=s * math.pi / 2, ry=0.03 * (k % 3 - 1)):
                door(2.05 if y < 2 else 1.6, H - 0.12 * (y + 1.8), cols[k % 8], 1 if k % 2 else -1)
            k += 1
    for x in (-2.6, -0.2, 2.3):
        boxr(cols[k % 8], x - 1.15, x + 1.15, W / 2 - 0.12, W / 2 + 0.12, 0, H - 0.5)
        k += 1
    # the roof: doors and tin laid flat, one with its glass lit, a chair to sit and watch from
    a = math.atan(0.12)
    for j, x in enumerate((-3.4, -1.15, 1.1, 3.35)):
        with place((x, 0, H - 0.04 + 0.06 * (j % 2)), rx=-a, rz=0.03 * (j - 1.5)):
            if j == 2:
                box('blacha', (0, 0, 0), (2.35, W + 1.6, 0.16))
            else:
                boxr(cols[(j * 3 + 1) % 8], -1.15, 1.15, -W / 2 - 0.8, W / 2 + 0.7, -0.1, 0.1)
                for y in (-1.8, 1.7):
                    boxr('deski_c', -0.75, 0.75, y - 1.2, y + 1.2, 0.08, 0.16)
    with place((-1.2, -0.6, H + 0.1), rz=0.3):
        chair('farba_n', 'lata_m')
    stovepipe(2.9, 1.2, H - 0.25, 9, 2.6)
    box('ogien', (-2.7, -W / 2 - 0.2, 3.55), (1.0, 0.12, 1.1))
    light((-2.7, -W / 2 - 1.4, 3.4), 140, (1.0, 0.62, 0.3))
    solid(-L / 2, L / 2, -W / 2, W / 2, 0, H + 0.7)


def plank_wall(x0, x1, y, z0, z1, rr, tints, hole=None):
    """Upright planks along x at y, uneven at the top; hole = (x0, x1, z0, z1) left open."""
    x = x0
    while x < x1 - 0.05:
        w = min(rr.uniform(1.0, 1.6), x1 - x)
        c, h = x + w / 2, rr.uniform(-0.1, 0.25)
        spans = [(z0, z1 + h)]
        if hole and hole[0] < c < hole[1]:
            spans = [(z0, hole[2]), (hole[3], z1 + h)]
        for a, b in spans:
            if b - a > 0.15:
                box(rr.choice(tints), (c, y + rr.uniform(-0.05, 0.05), (a + b) / 2), (w - 0.05, 0.24, b - a), (0, rr.uniform(-0.02, 0.02), 0))
        x += w


def house_tower():
    """The crooked tower: three rooms that did not fit beside one another."""
    rr = random.Random(33)
    tints = ('deski', 'deski_s', 'deski_z', 'deski_c')
    for k, (dx, dy, rz, w, z0, h) in enumerate(((0, 0, 0.0, 6.0, 0.0, 5.0), (0.55, -0.35, 0.13, 6.6, 5.1, 4.3), (-0.45, -0.1, -0.12, 4.6, 9.6, 3.6))):
        with place((dx, dy, 0), rz=rz, ry=(0.0, 0.03, -0.045)[k]):
            hull('cien', [(sx * (w / 2 - 0.2), sy * (w / 2 - 0.2), z) for sx in (-1, 1) for sy in (-1, 1) for z in (z0, z0 + h)])
            for side in range(4):
                with place((0, 0, 0), rz=side * math.pi / 2):
                    hole = (-1.3, 1.3, 0, 4.3) if (k, side) == (0, 0) else (-1.0, 1.0, z0 + 1.3, z0 + 2.9) if side == 0 else None
                    plank_wall(-w / 2, w / 2, -w / 2, z0, z0 + h, rr, tints, hole)
                    if side != 0:
                        beam('belki', (-w / 2, -w / 2 - 0.2, z0 + 1.2 + 0.4 * side), (w / 2, -w / 2 - 0.2, z0 + 1.0 + 0.6 * side), 0.16, 0.32)
                    limb('belki', (-w / 2, -w / 2, z0 - 0.3), (-w / 2, -w / 2, z0 + h + 0.2), 0.26, 0.24, 5)
            if k:
                boxr('belki', -w / 2 - 0.25, w / 2 + 0.25, -w / 2 - 0.25, w / 2 + 0.25, z0 - 0.34, z0 - 0.02)
                box('ogien', (0, -w / 2 - 0.0, z0 + 2.1), (1.9, 0.1, 1.5))
                for x in (-0.33, 0.33):
                    box('belki', (x, -w / 2 - 0.12, z0 + 2.1), (0.12, 0.14, 1.7), (0, 0.1 * x, 0))
                with place((1.75, -w / 2 - 0.16, z0 + 2.0), ry=0.16):
                    boxr(('farba_n', 'farba_z')[k - 1], -0.5, 0.5, -0.08, 0.08, -0.9, 0.9)
                light((0, -w / 2 - 1.5, z0 + 2.0), 130, (1.0, 0.62, 0.3))
    for s in (-1, 1):
        beam('belki', (s * 1.42, -3.15, -0.1), (s * 1.4, -3.15, 4.5), 0.28)
    beam('belki', (-1.8, -3.2, 4.45), (1.8, -3.2, 4.3), 0.3, 0.36)
    hull('lata_n', [(-1.25, y, z) for y in (-3.1, -3.0) for z in (0.3, 4.2)] + [(-0.1, y, 4.2) for y in (-3.1, -3.0)] + [(-0.6, y, 0.3) for y in (-3.1, -3.0)])
    # the hat: a tall patched cone knocked sideways
    cloth(lambda u, v: (-0.45 + (3.9 * v ** 1.15 + 0.12) * math.cos(-u * math.tau) + 1.3 * (1 - v) ** 2,
                        -0.1 + (3.9 * v ** 1.15 + 0.12) * math.sin(-u * math.tau), 13.0 + 6.0 * (1 - v) ** 1.05 - 0.4 * v),
          9, 4, ('lata_f', 'lata_f', 'deski_c', 'lata_r', 'lata_n', 'lata_f'), 34, 0.16, True, True)
    cyl('zloto_c', (0.85, -0.1, 18.7), 0.35, 1.0, 6, 0.05)
    # a ladder up the side, a cart's side for a balcony
    with place((0.55, -3.9, 5.05), rz=0.13):
        boxr('deski_s', -2.2, 2.2, -0.9, 0.4, -0.12, 0.1)
        with place((0, -0.85, 0.05)):
            cart_side(4.2, 1.4, 5)
        for s in (-1, 1):
            beam('belki', (s * 1.9, -0.7, -0.1), (s * 1.9, 0.8, -1.7), 0.2)
    solid(-3.4, 3.4, -3.4, 3.4, 0, 13)


def house_tent():
    """The washerwoman's whole line, sewn into one tent."""
    mats = ('plotno2', 'lata_m', 'lata_z', 'plotno2', 'lata_n', 'lata_r')
    H, r = 8.6, 4.5
    cloth(lambda u, v: ((0.25 + r * v ** 1.1) * math.cos(-1.35 - u * (math.tau - 0.42)) + 0.5 * (1 - v), (0.25 + r * v ** 1.1) * math.sin(-1.35 - u * (math.tau - 0.42)),
                        H * (1 - v) ** 0.92 + (0.25 * math.cos(u * 44) if v > 0.95 else 0)), 10, 4, mats, 51, 0.14, False, True)
    hull('cien', [(0.4, -0.4, 6.4)] + [(x, -3.5, 0) for x in (-1.6, 1.6)] + [(x, -1.4, 0) for x in (-1.6, 1.6)])
    for k in range(6):
        a = k * math.tau / 6 + 0.2
        limb('kora', (0.5 + 0.1 * math.cos(a), 0.1 * math.sin(a), H - 0.6), (0.5 + 1.0 * math.cos(a), 1.0 * math.sin(a), H + 1.7), 0.12, 0.08, 4)
    limb('kora', (-1.75, -4.4, -0.3), (0.2, -0.6, 7.4), 0.16, 0.12, 5)
    limb('kora', (1.75, -4.4, -0.3), (0.7, -0.6, 7.4), 0.16, 0.12, 5)
    for k in range(7):
        a = 0.2 + k * 0.6
        rock('kamien2', (4.6 * math.cos(a), 4.6 * math.sin(a), 0.1), (0.5, 0.4, 0.4), 610 + k, 8)
    solid_cyl(0, 0, 3.9, 0, 4.0)
    solid_cyl(0, 0, 2.0, 4.0, 8.0)


def house_wagon():
    """A pedlar's covered wagon that never reached its market: one wheel off, the hood patched, a stovepipe through it."""
    zb = 1.7
    with place((0, 0, 0), ry=0.055):
        boxr('farba_n', -4.2, 4.2, -2.1, 2.1, zb, zb + 0.35)
        for s in (-1, 1):
            boxr('farba_n', -4.2, 4.2, s * 2.1 - 0.13, s * 2.1 + 0.13, zb + 0.3, zb + 1.7)
            boxr('lata_m', -4.3, 4.3, s * 2.22 - 0.1, s * 2.22 + 0.1, zb + 1.5, zb + 1.8)
            for x in (-2.9, 0.0, 2.9):
                boxr('belki', x - 0.14, x + 0.14, s * 2.28 - 0.08, s * 2.28 + 0.08, zb, zb + 1.5)
        cloth(lambda u, v: (-4.7 + 9.4 * v, -2.35 * math.cos(math.pi * u) * (1.04 + 0.06 * math.cos(v * 19)),
                            zb + 1.55 + 3.5 * math.sin(math.pi * u) ** 0.8 * (1 + 0.05 * math.cos(v * 19))),
              6, 6, ('plotno', 'plotno2', 'plotno', 'lata_m', 'plotno2', 'lata_n'), 41, 0.14)
        for x in (-4.0, 4.0):
            hull('cien', [(x, 2.0 * math.cos(math.radians(a)), zb + 1.6 + 3.0 * math.sin(math.radians(a))) for a in range(0, 181, 30)] +
                 [(x + 0.1, y, zb + 0.4) for y in (-1.9, 1.9)])
        boxr('ogien', -2.0, -0.9, -2.3, -2.2, zb + 0.55, zb + 1.25)
        light((-1.4, -3.6, 2.8), 140, (1.0, 0.62, 0.3))
        stovepipe(1.8, 0.6, zb + 4.5, 12, 2.6)
    for x, y, r, m in ((-2.9, -2.65, 1.7, 'kolo'), (-2.9, 2.65, 1.7, 'kolo'), (2.9, 2.65, 1.5, 'kolo')):
        with place((x, y, r - 0.15), rx=math.pi / 2):
            cartwheel(r, m, 7)
    with place((4.5, -3.4, 1.0), rx=1.15, rz=0.5):    # the one that came off
        cartwheel(1.6, 'kolo', 7)
    crate((2.9, -2.2, 0.75), 1.5, 0.1)
    # the tail's step, its door curtain
    for k, (w, z) in enumerate(((1.3, 0.55), (0.7, 1.15))):
        boxr('deski_s', -4.9 - w, -4.2, -0.9, 0.9, -0.1, z)
    with place((0.4, -2.45, zb + 1.0)):
        sign('podkowa', 1.8, 1.2, 'deski_c')
    solid(-4.9, 4.7, -2.7, 2.7, 0, 6.6)


def house_turf():
    """A hole in a heap of turf: a wheel's rim for its door frame, a barrel's lid for its door, stolen windows."""
    n = 11
    for q, z0, m, sd in ((1.0, 0.0, 'mech', 1),):
        rr = random.Random(77)
        pts = []
        for w, z in ((1.0, -0.4), (0.96, 1.4), (0.74, 3.6), (0.4, 5.0), (0.0, 5.5)):
            for i in range(n):
                a = 2 * math.pi * (i + 0.5 * w) / n
                k = rr.uniform(0.93, 1.05)
                pts.append((6.0 * w * k * math.cos(a), 0.8 + 5.2 * w * k * math.sin(a), z))
        hull(m, pts)
    hull('ziemia', [(x, y, z) for x, z in ((-3.4, -0.2), (3.4, -0.2), (3.1, 2.6), (1.6, 4.7), (-1.6, 4.7), (-3.1, 2.6)) for y in (-4.9, 0)])
    with place((0, -4.95, 2.05), rx=math.pi / 2):
        cyl('cien', (0, 0, 0), 1.95, 0.1, 12)
        hoop('kolo', 2.2, 1.85, 0.0, 0.35, 12)
    with place((1.9, -5.3, 2.0), rz=-1.05):
        with place((1.8, 0, 0), rx=math.pi / 2):
            cyl('deski', (0, 0, -0.1), 1.8, 0.2, 12)
            cyl('miedz', (1.2, 0, 0.1), 0.18, 0.16, 6)
        box('rdza', (1.8, -0.14, 0.7), (3.0, 0.08, 0.22))
        box('rdza', (1.8, -0.14, -0.7), (3.0, 0.08, 0.22))
    for s in (-1, 1):
        with place((s * 3.6, -4.2, 2.5), rz=s * 0.55):
            boxr('belki', -0.75, 0.75, -0.35, 0.3, -0.75, 0.75)
            boxr('ogien', -0.55, 0.55, -0.42, -0.3, -0.55, 0.55)
            boxr('belki', -0.06, 0.06, -0.48, -0.4, -0.6, 0.6)
    light((0, -6.6, 3.0), 150, (1.0, 0.62, 0.3))
    stovepipe(-2.0, 1.6, 4.6, 14, 3.4)
    with place((2.0, 0.6, 5.0), rz=0.6):    # goblins like to sit on the roof
        chair('drewno', 'lata_f')
    for k, (x, y) in enumerate(((-4.6, -4.0), (4.9, -3.6), (-5.6, -1.6))):
        rock('kamien2', (x, y, 0.2), (0.8, 0.7, 0.6), 640 + k, 9)
    solid_cyl(0, 0.8, 4.9, 0, 4.4)
    solid(-3.4, 3.4, -5.0, 0, 0, 4.7)


HOUSES = [((-46.0, -20.5), house_tun, 0.0), ((-50.0, -4.0), house_doors, 0.0), ((-46.5, 13.5), house_tower, 0.0), ((-34.5, 27.0), house_tent, 0.0),
          ((46.5, -21.0), house_wagon, 0.0), ((47.5, 13.5), house_turf, 0.0)]


def houses():
    global G
    for (x, y), fn, turn in HOUSES:
        G = fn.__name__.replace('house_', 'chata_')
        with place((x, y, 0), rz=facing(x, y) + turn):
            fn()
    # two plank shacks as well, the lean-to under tin and the one on stilts
    G = 'chata_deski'
    with place((50.5, -3.5, 0), rz=facing(50.5, -3.5), ry=0.04):
        shack(8.6, 6.0, 5.2, 7, 'lean', 0.75, ('deski_s', 'deski', 'blacha'), -1.2, (2.0, -1), ('rdza', 'blacha', 'lata_m'), (2.6, 1.0))
        solid(-4.4, 4.4, -3.1, 3.1, 0, 6.5)
        with place((3.5, -3.75, 0), rz=0.05):
            dresser(2.2, 1.2, 2.2, 'farba_z', 3, (0.5, 0.0, 0.25))
            solid(-1.2, 1.2, -1.2, 0.7, 0, 2.3)
    with place((35.0, 27.5, 0), rz=facing(35.0, 27.5), ry=-0.03):
        shack(6.6, 5.6, 4.5, 9, 'gable', 1.0, ('deski_z', 'deski_c', 'deski'), 0.0, (-2.3, -1), ('lata_f', 'lata_m', 'blacha'), None, 2.2)
        solid(-3.4, 3.4, -2.9, 2.9, 0, 9.5)
        solid(-1.1, 1.3, -6.0, -2.9, 0, 1.0)


# ---------------------------------------------------------------- the stall, the kitchen, the carts
def stall():
    """The stolen market stall, awning and all: the pedlar's price board still on it. Its front to +X (the yard)."""
    global G
    G = 'stragan'
    with place((-34.0, -9.0, 0), rz=math.pi / 2 - 0.12):
        boxr('farba_z', -3.2, 3.2, -1.0, 0.9, 0.0, 1.9)
        boxr('deski', -3.5, 3.5, -1.25, 1.0, 1.9, 2.1)
        for x in (-2.1, 0.0, 2.1):
            boxr('deski_c', x - 0.85, x + 0.85, -1.08, -0.98, 0.3, 1.6)
        for x in (-3.3, 3.3):
            limb('drewno', (x, -1.1, -0.3), (x * 1.02, -1.2, 5.1), 0.17, 0.15, 5)
            limb('drewno', (x, 2.0, -0.3), (x * 1.02, 2.1, 6.3), 0.17, 0.15, 5)
        for k in range(8):    # the awning in faded stripes, one torn short
            u0, u1 = -3.9 + k * 0.975, -3.9 + (k + 1) * 0.975
            cut = 0.55 if k == 5 else 0.0
            cloth(lambda u, v: (u0 + (u1 - u0) * u, 2.4 - (4.6 - cut * 2) * v, 6.5 - 1.6 * v - 0.35 * math.sin(math.pi * v)), 1, 2, (('plotno2', 'dywan')[k % 2],), k, 0.1)
            z = 6.5 - 1.6 - 0.02
            if not cut:
                hull(('plotno2', 'dywan')[k % 2], [(u0 + 0.02, -2.2, z), (u1 - 0.02, -2.2, z), ((u0 + u1) / 2, -2.2, z - 0.8), (u0 + 0.02, -2.1, z), (u1 - 0.02, -2.1, z)])
        goblet((-2.6, -0.3, 2.1), 0.8, 'zloto')
        goblet((-2.0, 0.2, 2.1), 0.7, 'srebro')
        cyl('miedz', (-1.0, -0.1, 2.1), 0.55, 0.7, 8, 0.45)
        coin_sack((0.2, 0.1, 2.1), 0.55, 3, True)
        crown((1.2, -0.3, 2.1), 0.42, 0.34, 'zloto', (0, 0, 0), False)
        candlestick((2.0, 0.3, 2.1), 1.3, 'srebro')
        for j in range(4):
            plate((2.8, -0.3, 2.1 + 0.1 * j), 0.5 - 0.03 * j, ('srebro', 'miedz')[j % 2])
        with place((0, 2.2, 3.6)):
            sign('chleb', 2.6, 1.6, 'deski_s')
        boxr('deski_s', -3.3, 3.3, 2.0, 2.16, 0.2, 4.4)
        solid(-3.5, 3.5, -1.3, 2.3, 0, 4.6)
    for k, (x, y, s) in enumerate(((-34.6, -14.6, 1.6), (-36.4, -15.0, 1.4), (-35.4, -14.8, 1.2))):
        crate((x, y, s / 2 if k < 2 else 2.2), s, 0.3 * k)
    solid(-37.3, -33.7, -15.9, -13.7, 0, 2.8)
    for x, y in ((-36.6, -3.6), (-38.2, -4.2)):
        barrel((x, y, 0), 2.1, 0.8, lid='zloto_c' if x > -37 else 'deski')
        solid_cyl(x, y, 0.85, 0, 2.1)


def loot_cart(x, y, rz, seed):
    """A handcart of tonight's takings, its shafts on the ground."""
    global G
    G = 'woz'
    rr = random.Random(seed)
    with place((x, y, 0), rz=rz, s=0.82):
        zb = 1.6
        boxr('deski', -2.6, 2.6, -1.6, 1.6, zb, zb + 0.25)
        for s in (-1, 1):
            boxr('deski_s', -2.6, 2.6, s * 1.6 - 0.1, s * 1.6 + 0.1, zb + 0.2, zb + 1.15)
            for q in (-2.4, 0.0, 2.4):
                boxr('belki', q - 0.13, q + 0.13, s * 1.75 - 0.1, s * 1.75 + 0.1, zb, zb + 1.35)
            beam('drewno', (-2.5, s * 1.0, zb + 0.1), (-6.0, s * 0.75, 0.15), 0.22)
        beam('metal', (0.5, -2.1, 1.5), (0.5, 2.1, 1.5), 0.18)
        for s, r, m in ((-1, 1.6, 'kolo'), (1, 1.45, 'farba_n')):
            with place((0.5, s * 2.05, 1.5), rx=math.pi / 2):
                cartwheel(r, m)
        zl = zb + 0.25
        with place((-1.2, 0.2, zl), rz=0.3, rx=-0.12):
            dresser(2.2, 1.3, 2.4, 'farba_z', 3, (0, 0.3, 0))
        with place((1.4, 0.2, zl), rz=1.3, ry=0.25):
            big_clock(4.2)
        blob('lata_f', (0.3, -0.7, zl + 0.8), (1.0, 0.8, 0.8), 97, 12)
        coin_sack((2.0, -0.9, zl), 0.6, 5, True)
        with place((-1.2, 0.2, zl + 2.55), rz=0.8, ry=math.pi):
            with place((0, 0, -1.3)):
                chair('drewno', 'lata_n')
        cyl('miedz', (-0.2, 0.9, zl + 1.0), 0.6, 0.8, 8, 0.5, (0.4, 0, 0))
        beam('lina', (0.1, -1.75, zb + 1.1), (0.1, 0.2, zl + 2.9), 0.07)
        beam('lina', (0.1, 0.2, zl + 2.9), (0.1, 1.75, zb + 1.1), 0.07)
        beam('drewno', (2.4, 0.0, zb), (2.7, 0, -0.2), 0.22)
        solid(-2.9, 2.9, -2.2, 2.2, 0, 3.6)


def kitchen():
    """The kitchen: a cauldron over the fire, a stolen sofa and odd chairs round it, a table of a door on two barrels."""
    global G
    G = 'kociol'
    x, y = 37.0, -10.0
    with place((x, y, 0), s=0.85):
        with place((9.5, 6.0, 0)):
            cauldron()
    solid_cyl(x, y, 1.7, 0, 3.6)
    G = 'kuchnia'
    with place((x + 0.6, y - 6.8, 0), rz=math.pi):      # the sofa
        boxr('aksamit2', -2.2, 2.2, -0.8, 0.8, 0.25, 1.0)
        for q in (-1.05, 1.05):
            hull('aksamit', [(q + a, b, 1.0) for a in (-1.0, 1.0) for b in (-0.8, 0.5)] + [(q + a, b, 1.35) for a in (-0.85, 0.85) for b in (-0.7, 0.4)])
        hull('aksamit2', [(a, 0.5, 0.9) for a in (-2.2, 2.2)] + [(a, 0.95, 0.9) for a in (-2.2, 2.2)] + [(a, 1.0, 2.4) for a in (-2.0, 2.0)] + [(0, 1.0, 2.7), (0, 0.7, 2.7)] + [(a, 0.7, 2.4) for a in (-2.0, 2.0)])
        for s in (-1, 1):
            cyl('aksamit2', (s * 2.35, 0.7, 1.25), 0.38, 1.6, 7, None, (math.pi / 2, 0, 0))
            for q in (-0.6, 0.7):
                cyl('zloto_c', (s * 2.0, q, -0.1), 0.12, 0.4, 5)
        boxr('lata_m', -0.5, 0.45, -0.72, 0.3, 1.32, 1.44)
        solid(-2.7, 2.7, -0.9, 1.1, 0, 2.6)
    for px, py, m, c in ((x + 4.8, y - 2.4, 'farba_n', 'lata_m'), (x - 3.0, y + 4.4, 'drewno', 'lata_f')):
        with place((px, py, 0), rz=math.atan2(x - px, -(y - py))):
            chair(m, c)
            solid(-0.6, 0.6, -0.6, 0.6, 0, 1.4)
    with place((x + 1.0, y + 8.6, 0), rz=0.12):          # the table
        for s in (-1, 1):
            barrel((s * 1.7, 0, 0), 2.0, 0.75)
        with place((-2.4, 0, 2.18), ry=math.pi / 2):
            with place((0, 0, 0), rz=math.pi / 2):
                door(2.2, 4.8, 'farba_z')
        for k, (a, m) in enumerate(((-1.7, 'srebro'), (0.1, 'miedz'), (1.6, 'srebro'))):
            plate((a, 0.2 * (k % 2), 2.33), 0.42, m)
        goblet((-0.8, -0.5, 2.33), 0.7, 'zloto')
        for k in range(3):
            cyl('rzepa', (1.0 + 0.4 * k, 0.55, 2.36), 0.26, 0.36, 5, 0.1)
        cyl('beczka', (-1.0, 0.45, 2.38), 0.24, 0.45, 6)
        solid(-2.6, 2.6, -1.1, 1.1, 0, 2.4)
    with place((x + 10.2, y - 1.6, 0), rz=-1.1):          # the pantry's sacks and a barrel
        sack((0, 0, 0), 0.8, (0, 0, 0), 81, 'worek2')
        sack((1.5, 0.3, 0), 0.7, (0, 0.2, 1), 82)
        barrel((0.7, 1.4, 0), 2.1, 0.8)
        solid(-0.8, 2.2, -0.7, 2.1, 0, 1.6)


# ---------------------------------------------------------------- the den
def boulder(m, c, s, seed, n=16, moss=True):
    """A boulder with a pelt of moss that follows its own top."""
    rr = random.Random(seed)
    pts = []
    for i in range(n):
        z = -0.35 + 1.35 * (i + 0.5) / n
        a = i * 2.4 + rr.uniform(-0.35, 0.35)
        rad = math.sqrt(max(0.0, 1 - max(0.0, z) ** 2))
        k = rr.uniform(0.8, 1.04)
        pts.append(Vector((rad * math.cos(a) * k * s[0], rad * math.sin(a) * k * s[1], max(z * k * s[2], -0.6 if moss else -9))))
    M = mtx(c, (0, 0, rr.uniform(0, 6.28)))
    hull(m, pts, M)
    if moss:
        hi = max(p.z for p in pts)
        cap = [Vector((p.x * 1.05, p.y * 1.05, p.z + 0.3)) for p in pts if p.z > hi * 0.5]
        if len(cap) >= 4:
            hull('mech' if seed % 3 else 'mech_c', cap + [Vector((p.x * 0.8, p.y * 0.8, p.z - 0.6)) for p in cap], M)


def den():
    """The Kopiec's bank and the cave: a strongroom's round door off its hinges, gold glinting inside."""
    global G
    G = 'nora'
    ridge = [(-49.0, 35.5, 6.0, 5.0, 6.0), (-43.0, 40.5, 6.8, 6.0, 8.0), (-33.0, 43.5, 7.0, 5.0, 9.5), (-24.0, 45.5, 7.5, 6.5, 11.0),
             (-14.8, 47.5, 7.0, 6.5, 13.0), (-9.0, 53.0, 7.5, 6.0, 17.0), (1.0, 55.0, 9.0, 5.5, 19.5), (10.5, 53.0, 7.5, 6.0, 16.0),
             (15.0, 47.0, 7.0, 6.5, 12.0), (24.5, 45.5, 7.5, 6.5, 11.5), (33.5, 43.0, 7.0, 5.0, 8.5), (43.0, 40.5, 6.8, 6.0, 8.5), (49.0, 35.5, 5.6, 5.0, 5.6)]
    for k, (x, y, a, b, h) in enumerate(ridge):
        boulder('skala' if k % 2 else 'skala2', (x, y, -0.4), (a, b, h), 900 + k)
    # the mouth: a vault of boulders, dark in its depth
    for k, (x, y, z, a, b, h) in enumerate(((-8.0, 43.2, -0.4, 4.0, 3.8, 10.6), (8.2, 43.4, -0.4, 4.0, 3.8, 10.0), (0.0, 44.8, 7.9, 8.6, 4.0, 5.4))):
        boulder('skala2' if k == 2 else 'skala', (x, y, z), (a, b, h), 930 + k)
    hull('cien', [(x, y, z) for x in (-5.4, 5.4) for y in (47.0, 48.6) for z in (-0.2, 8.2)])
    for s in (-1, 1):
        hull('skala2', [(s * 4.1, y, z) for y in (40.8, 48.0) for z in (-0.3, 8.6)] + [(s * 6.5, y, z) for y in (41.6, 48.0) for z in (-0.3, 8.6)])
    hull('skala2', [(x, y, z) for x in (-5.0, 5.0) for y in (41.4, 48.0) for z in (7.4, 9.0)])
    beam('belki', (-4.0, 40.6, -0.3), (-3.8, 40.6, 7.2), 0.6, 0.7)
    beam('belki', (4.0, 40.6, -0.3), (3.7, 40.6, 7.5), 0.6, 0.7)
    beam('drewno', (-5.0, 40.5, 7.2), (5.0, 40.5, 7.6), 0.7, 0.8)
    with place((0.0, 40.0, 8.2), rz=0.0):
        with place((0, 0.35, 0.35)):
            goblin_mask(1.25, 0.3)
    # the strongroom's door, leaning where it was dropped
    with place((7.6, 38.6, 2.85), rz=0.5, rx=math.pi / 2 - 0.2):
        cyl('metal', (0, 0, -0.25), 3.0, 0.5, 14)
        cyl('blacha', (0, 0, 0.2), 2.5, 0.2, 14, 2.4)
        for k in range(7):
            a = k * math.tau / 7
            cyl('zloto_c', (2.72 * math.cos(a), 2.72 * math.sin(a), 0.22), 0.2, 0.16, 6)
        for k in range(5):
            a = k * math.tau / 5 + 0.3
            beam('miedz', (0, 0, 0.6), (1.35 * math.cos(a), 1.35 * math.sin(a), 0.6), 0.16)
        cyl('miedz', (0, 0, 0.3), 0.4, 0.5, 8)
    solid(5.0, 10.6, 37.4, 40.4, 0, 6.0)
    gold_heap(1.6, 45.6, 2.6, 1.7, 1.7, 9, 10, 10, 3)
    coin_sack((-2.8, 44.6, 0), 0.8, 7, True)
    lantern((-2.6, 45.9, 2.52), 0.6)
    cyl('kamien2', (-2.6, 45.9, -0.2), 0.7, 2.4, 7, 0.6)
    solid(-51, -30, 38.5, 59, 0, 10)
    solid(-30, -4.4, 42, 59, 0, 12)
    solid(4.4, 30, 42, 59, 0, 12)
    solid(30, 51, 38.5, 59, 0, 10)
    solid(-4.4, 4.4, 43.6, 59, 0, 19)
    # two burrows as before, a stolen shutter and a barrel's hoop round them
    for x, y, rz, m in ((-19.5, 40.4, 0.22, 'farba_n'), (21.0, 40.2, -0.22, 'farba_z')):
        with place((x, y, 0), rz=rz):
            hull('ziemia', [(px, py, pz) for px in (-2.4, 2.4) for py in (-0.6, 3.6) for pz in (-0.2, 3.0)] + [(0, -0.4, 4.3), (0, 3.4, 4.3)])
            hull('cien', [(px, -0.75, pz) for px in (-1.3, 1.3) for pz in (0.0, 2.4)] + [(0, -0.75, 3.1), (0, 0.4, 1.2)])
            beam('belki', (-1.6, -0.9, -0.3), (-1.5, -0.9, 3.0), 0.3, 0.36)
            beam('belki', (1.6, -0.9, -0.3), (1.5, -0.9, 3.1), 0.3, 0.36)
            beam('drewno', (-2.2, -0.95, 3.0), (2.3, -0.95, 3.2), 0.36, 0.42)
            with place((1.9, -1.1, 0.0), rz=-0.7):
                with place((0.8, 0, 0)):
                    door(1.5, 2.8, m)
            solid(-2.4, 2.4, -0.8, 3.0, 0, 4.0)


# ---------------------------------------------------------------- everything else
def traps_v03():
    with place((0, -27.0, 0.14), s=0.8):
        traps()


def yard():
    """The floors of the yard and the small finds along its edges; the free circles stay free."""
    global G
    G = 'podloga'
    # the tongue: rugs laid end to end from the mouth to the court and on from its middle to the stair
    yard_floor()
    pal = [('aksamit2', 'aksamit', 'lata_r'), ('dywan', 'dywan2', 'lata_n'), ('lata_r', 'lata_f', 'plotno2'), ('lata_z', 'plotno2', 'farba_z')]
    for k, (x, y, L, W, rz) in enumerate(((0.0, -45.2, 6.4, 4.4, 1.6), (0.3, -37.8, 6.2, 4.0, 1.5), (0.5, -30.4, 6.0, 4.4, 1.66), (0.2, -23.4, 5.8, 3.8, 1.5),
                                          (10.6, 4.9, 6.6, 4.2, 1.6))):
        rug(x, y, L, W, rz, pal[k % 4], k)
    rug(-30.6, -21.0, 5.4, 3.4, 0.4, pal[1], 11)
    rug(31.2, 3.0, 5.0, 3.4, 1.3, pal[2], 12)
    boards(((-28.8, -8.6), (-22.6, -9.6)), 2.4, 1)
    boards(((26.6, -4.6), (31.2, -6.8)), 2.6, 2)
    boards(((-4.4, 27.0), (-1.6, 33.6), (-0.4, 39.4)), 2.8, 3)
    boards(((-39.4, 10.6), (-33.0, 8.2)), 2.2, 4)
    for k, (x, y, r) in enumerate(((-22.6, -21.6, 1.4), (-17.4, -6.6, 1.1), (6.6, -36.4, 1.2), (-27.4, 9.4, 1.5), (-41.6, 20.6, 1.4), (29.0, 9.4, 1.3),
                                   (40.6, 20.4, 1.4), (-13.6, 30.4, 1.4), (30.6, -17.6, 1.2), (-40.0, -27.4, 1.3), (14.0, 30.0, 1.2), (-33.0, 17.6, 1.2))):
        straw(x, y, r, 20 + k)
    # the goblins' dice board: a table's top on the ground, played with coins (nothing to bump into)
    with place((-17.5, -29.5, 0.18), rz=0.5):
        cyl('deski', (0, 0, -0.3), 2.0, 0.42, 12)
        for k in range(6):
            a = k * 1.05
            disc((1.2 * math.cos(a), 1.2 * math.sin(a), 0.14), (0, 0, 1), 0.2, 0.08 + 0.1 * (k % 3))
        for q in ((-0.2, 0.1, 0.3), (0.35, -0.2, 0.32)):
            box('swieca', q, (0.4, 0.4, 0.4), (0, 0, q[0] * 3))
    loose_coins([(-1.5, -40.5), (2.6, -34.0), (-2.4, -28.0), (3.0, -21.0), (-5.6, -21.4), (-9.0, -16.0), (5.4, -13.4), (12.6, 7.6), (6.0, 9.0), (14.6, 8.6), (-1.0, 11.4),
                 (-3.6, 14.4), (-4.2, 21.6), (-3.0, 28.4), (-1.6, 35.6), (1.2, 38.4), (0.4, 41.6), (-25.0, -12.4),
                 (18.4, 1.4), (6.4, -9.8), (25.6, 9.6), (0.6, -49.6), (2.0, -55.0)], 4)
    coin_trail()
    G = 'drobiazgi'
    # along the edges: chests, barrels, a pile of boots, a stack of chairs, wheels leaning on the fence
    for x, y, rz, s in ((-38.6, 2.4, 1.2, 0.8),):
        chest((x, y, 0), rz, s)
        solid(x - 0.9, x + 0.9, y - 0.9, y + 0.9, 0, 1.6)
    for x, y, h, r in ((-36.0, -26.6, 2.1, 0.8), (40.4, -27.4, 2.1, 0.8), (22.6, -39.0, 2.1, 0.8), (-26.0, -40.0, 2.1, 0.8), (42.0, 23.0, 2.1, 0.8),
                       (-26.6, 33.0, 2.1, 0.8), (12.6, 36.0, 2.1, 0.8)):
        barrel((x, y, 0), h, r)
        solid_cyl(x, y, r + 0.05, 0, h)
    for x, y, s, rz in ((-23.6, -40.6, 1.6, 0.3), (-24.8, -38.4, 1.3, 0.1), (24.6, -38.6, 1.6, 0.4), (-9.6, 36.4, 1.6, 0.4), (-8.4, 34.8, 1.3, 0.1)):
        crate((x, y, s / 2 - 0.02), s, rz)
        solid(x - s / 2 - 0.1, x + s / 2 + 0.1, y - s / 2 - 0.1, y + s / 2 + 0.1, 0, s)
    with place((-28.4, 17.4, 0), rz=0.6):       # the signpost of three villages, all of it stolen: shop signs up one post
        limb('belki', (0, 0.2, -0.4), (0.25, 0.2, 7.4), 0.32, 0.26, 6)
        for k, (kind, m, z) in enumerate((('but', 'farba_n', 6.0), ('ryba', 'deski_c', 4.1), ('kufel', 'farba_z', 2.3))):
            with place((0.1 * (3 - k), -0.15, z), ry=(0.1, -0.12, 0.07)[k], rz=(0.15, -0.2, 0.1)[k]):
                sign(kind, 2.5 - 0.2 * k, 1.5, m)
        solid_cyl(0, 0.2, 0.7, 0, 7)
    for k, (x, y) in enumerate(((-10.8, -41.8), (10.6, -40.8), (-28.4, -25.0), (-28.6, 0.6), (-19.0, 9.6), (-29.4, 26.4), (-6.6, 38.0), (30.4, 19.4), (27.6, -22.6), (41.0, 5.6), (27.0, 33.0))):
        pole_lamp(x, y, 4.2 + 0.3 * (k % 3))
        solid_cyl(x, y, 0.3, 0, 4.4)
    G = 'choragwie'
    for k, (x, y, h, rz) in enumerate(((-7.4, 9.4, 11.0, 2.9), (27.6, 12.0, 10.0, 0.2), (-30.4, 32.6, 9.5, 0.5), (28.6, 36.0, 9.0, 2.6))):
        pennant(x, y, h, rz, (('lata_f', 'lata_m', 'lata_n'), ('lata_z', 'plotno', 'lata_m'), ('lata_n', 'plotno2', 'lata_f'), ('lata_m', 'lata_z', 'lata_n'))[k], 90 + k)
        solid_cyl(x, y, 0.3, 0, 9)


def loot():
    global G
    G = 'lupy_placu'
    loot_pile(13.4, -20.7, 0.06, 'skrzynie')
    loot_pile(-21.6, -3.6, -0.35, 'kufer')
    loot_pile(12.6, -41.2, 0.35, 'beczulka')


def junk_hill():
    """What nobody has found a use for yet: a hill of the Meadows' furniture, wheels and pots, higher than two men."""
    global G
    G = 'graty'
    x, y = -25.4, 12.6
    gold_heap(x, y, 4.8, 4.2, 3.4, 61, 0, 11, 3, 0.4, ('deski_c', 'worek2'))
    with place((x - 0.6, y - 0.4, 2.7), rz=0.6, rx=-0.3, ry=0.22):
        dresser(2.6, 1.4, 2.6, 'farba_z', 3, (0.3, 0.7, 0))
    with place((x + 2.2, y - 2.2, 1.0), rz=0.35, rx=-0.55):
        bed_end(3.0, 2.6, 'drewno', 'lata_f', 2)
    with place((x - 2.9, y - 2.4, 1.45), rz=-0.5, rx=math.pi / 2 - 0.45):
        cartwheel(1.7, 'kolo')
    with place((x + 1.6, y + 0.4, 2.9), rz=1.2, rx=math.pi / 2 - 0.9):
        cartwheel(1.25, 'farba_n')
    with place((x + 0.5, y + 1.2, 3.2), rz=-0.4, ry=0.3):
        chair('drewno', 'lata_m')
    barrel((x + 3.4, y + 1.4, 0.75), 2.0, 0.78, (1.45, 0, 0.9))
    with place((x - 3.0, y + 1.4, 1.0), rz=0.4, ry=-0.35):         # a still, its coil bent
        blob('miedz', (0, 0, 0.8), (1.1, 1.1, 1.0), 88, 14)
        limb('miedz', (0, 0, 1.6), (0.2, 0, 2.8), 0.4, 0.2, 7)
        limb('miedz', (0.15, 0, 2.7), (-1.5, -0.4, 2.2), 0.19, 0.12, 6)
    with place((x + 0.2, y - 3.4, 0.6), rz=0.2, rx=-0.7):
        door(2.2, 4.0, 'farba_n')
    with place((x - 0.9, y - 0.6, 5.35), ry=0.3, rz=0.5):
        cyl('blacha', (0, 0, 0), 0.7, 0.75, 8, 0.85)
    solid_cyl(x, y, 4.2, 0, 1.7)
    solid_cyl(x - 0.2, y - 0.2, 2.7, 0, 3.4)
    solid(x - 1.9, x + 0.9, y - 1.6, y + 1.0, 0, 5.2)
    solid(x - 1.4, x + 3.8, y - 3.8, y - 1.6, 0, 2.6)


def build_all():
    palisade()
    gate()
    lookouts()
    hoard()
    throne()
    canopy()
    court()
    houses()
    stall()
    loot_cart(18.4, -31.0, 0.75, 9)
    kitchen()
    den()
    traps_v03()
    yard()
    loot()
    junk_hill()


# ---------------------------------------------------------------- render-only stand-ins: goblins (not in the GLB)
GOB_COL = {'g_skin': '#6E9A3A', 'g_skin2': '#5E8A34', 'g_tunic': '#6B4A2B', 'g_tunic2': '#8A6B4A', 'g_eye': '#FFE08A',
           'g_blade': '#B8BCC2', 'g_chief': '#7A2440'}


def goblin(c, rz=0.0, pose='stand', weapon='dagger', s=1.0, chief=False, seed=0):
    """~2.9-stud goblin (game: humanoid height 0.7 x size 0.8): big head, long ears, nose, short legs.
    pose: stand | charge (leaning in, weapon raised) | carry (sack on the back) | sit."""
    rr = random.Random(seed)
    skin = 'g_skin' if seed % 2 else 'g_skin2'
    tun = 'g_chief' if chief else ('g_tunic' if seed % 3 else 'g_tunic2')
    lean = 0.3 if pose == 'charge' else 0.0
    with place(c, rz=rz, s=s):
        if pose == 'sit':
            for sx in (-1, 1):
                boxr(tun, sx * 0.3 - 0.17, sx * 0.3 + 0.17, -0.9, 0.0, 0.55, 0.85)
                boxr(skin, sx * 0.3 - 0.15, sx * 0.3 + 0.15, -1.0, -0.7, 0.0, 0.6)
            hip = 0.75
        else:
            st = 0.25 if pose == 'charge' else 0.0
            for sx in (-1, 1):
                beam(skin, (sx * 0.3, sx * st, 0.15), (sx * 0.28, 0.0, 1.15), 0.3, 0.32)
                box('g_tunic', (sx * 0.3, sx * st - 0.12, 0.1), (0.36, 0.55, 0.22))
            hip = 1.1
        with place((0, 0, hip), rx=-lean):
            hull(tun, [(x, y, z) for x in (-0.48, 0.48) for y in (-0.3, 0.3) for z in (0.0, 0.85)] + [(0, -0.36, 0.4)])
            boxr('g_tunic2' if tun != 'g_tunic2' else 'g_tunic', -0.5, 0.5, -0.33, 0.33, 0.0, 0.18)
            hz = 0.85 + 0.48
            blob(skin, (0, -0.05, hz), (0.55, 0.5, 0.48), 3000 + seed, 12)
            cyl(skin, (0, -0.45, hz - 0.05), 0.14, 0.42, 4, 0.05, (math.pi / 2 + 0.25, 0, 0))   # nose
            for sx in (-1, 1):
                hull(skin, [(sx * 0.45, 0.0, hz + 0.12), (sx * 0.45, 0.0, hz - 0.12), (sx * 0.45, 0.12, hz),
                            (sx * 1.25, 0.15, hz + 0.38)])   # ears
                box('g_eye', (sx * 0.2, -0.47, hz + 0.1), (0.14, 0.06, 0.1))
            if chief:
                crown((0, 0, hz + 0.38), 0.42, 0.35, 'zloto', (0, 0, 0))
            # arms
            for sx in (-1, 1):
                sh = Vector((sx * 0.6, 0, 0.75))
                if pose == 'charge' and sx > 0:
                    hand = Vector((0.75, -0.35, 1.75))
                elif pose == 'carry':
                    hand = Vector((sx * 0.45, -0.1, 1.05))
                elif pose == 'sit':
                    hand = Vector((sx * 0.75, -0.55, 0.2))
                else:
                    hand = Vector((sx * 0.8, -0.25 * rr.random(), 0.05))
                beam(skin, sh, hand, 0.22, 0.24)
                if sx > 0 and weapon and pose != 'carry':
                    if weapon == 'dagger':
                        beam('g_blade', hand, hand + (Vector((0.1, -0.3, 1.0)) if pose == 'charge' else Vector((0.1, -0.5, -0.3))), 0.08, 0.2)
                    elif weapon == 'spear':
                        beam('drewno', hand + Vector((0, 0, -1.4)), hand + Vector((0, -0.1, 1.6)), 0.1)
                        cyl('g_blade', hand + Vector((0, -0.1, 1.55)), 0.14, 0.5, 4, 0.0)
                    elif weapon == 'club':
                        limb('drewno', hand, hand + Vector((0.1, -0.2, 1.2)), 0.08, 0.2, 5)
            if pose == 'carry':
                sack((0, 0.75, 0.25), 0.75, (0.3, 0, 0), 3100 + seed)


ALLPAL.update(GOB_COL)


def goblins():
    """Stand-ins for the renders, in the game's size (2.9 studs there): the yard is a monsters' place."""
    global G
    G = 'ctx'
    k = 0
    for x, y, tx, ty, pose, weapon, z, s_, chief in (
            (-4.6, -48.6, 0, -70, 'stand', 'spear', 0, 1, 0), (4.7, -48.4, 0, -70, 'stand', 'spear', 0, 1, 0),
            (-28, -33, 0, -60, 'stand', None, 15.2, 1, 0), (30, -36, 0, -60, 'stand', None, 11.8, 1, 0),
            (-14, -20, 0, -40, 'charge', 'club', 0, 1, 0), (-7, -17, 0, -40, 'charge', 'dagger', 0, 1, 0), (-18, -28, 0, -40, 'stand', 'spear', 0, 1, 0),
            (-24, -19, 0, -10, 'carry', None, 0, 1, 0), (-2, -25, 0, -45, 'charge', 'spear', 0, 1, 0),
            (12.5, -4.5, 0, -20, 'charge', 'club', 0, 1.75, 0), (10.0, 18.0, 6, 0, 'sit', None, 4.0, 1.25, 1),
            (3.4, 16.6, 0, 0, 'stand', None, 3.6, 1, 0), (0.6, 9.4, 10, 0, 'stand', 'dagger', 0, 1, 0), (35.0, -14.6, 37, -10, 'stand', 'club', 0, 1, 0),
            (40.6, -7.0, 37, -10, 'stand', None, 0, 1, 0), (-38, -17, 0, 0, 'stand', None, 0, 1, 0), (-28.6, -6.4, 0, -20, 'stand', None, 0, 1, 0),
            (-3.0, 32.0, 0, 45, 'carry', None, 0, 1, 0), (-24.6, 18.0, 0, 0, 'stand', 'dagger', 0, 1, 0), (28.6, 22.4, 0, 0, 'stand', 'club', 0, 1, 0)):
        k += 1
        goblin((x, y, z), math.atan2(tx - x, -(ty - y)), pose, weapon, 0.667 * s_, bool(chief), k)
    return k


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
    p.inputs['Roughness'].default_value = ROUGH.get(name, 0.88)
    p.inputs['Metallic'].default_value = METAL.get(name, 0.0)
    if name in EMIT:
        p.inputs['Emission Color'].default_value = (*c, 1)
        if name.startswith('plomien'):
            p.inputs['Base Color'].default_value = (0.05, 0.015, 0.0, 1)
            p.inputs['Emission Color'].default_value = (1.0, 0.2, 0.03, 1) if name == 'plomien' else (1.0, 0.55, 0.12, 1)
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
    org = Vector(((min(xs) + max(xs)) / 2, (min(ys) + max(ys)) / 2, max(0.0, min(zs)))) if g not in ('ctx', 'gracz') else Vector()
    bmesh.ops.translate(out, verts=out.verts, vec=-org)
    name = ('oboz_' if g not in ('ctx', 'gracz') else 'ctx_') + g
    me = bpy.data.meshes.new(name)
    out.to_mesh(me)
    out.free()
    for mname in mats:
        me.materials.append(material(mname))
    ob = bpy.data.objects.new(name, me)
    ob.location = org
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
    stops = [(0.0, '#C98A6A'), (0.05, '#9C8AA0'), (0.16, '#4E5B86'), (0.4, '#2A3560'), (1.0, '#141B33')]
    cr.elements[0].position, cr.elements[0].color = stops[0][0], (*lin(stops[0][1]), 1)
    cr.elements[1].position, cr.elements[1].color = stops[-1][0], (*lin(stops[-1][1]), 1)
    for pos, hx in stops[1:-1]:
        e = cr.elements.new(pos)
        e.color = (*lin(hx), 1)
    bg.inputs['Strength'].default_value = 1.1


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
    sc.view_settings.exposure = float(arg('--exposure', '0.85'))
    setup_world()
    sun = bpy.data.objects.new('sun', bpy.data.lights.new('sun', 'SUN'))
    sun.data.energy = 2.4
    sun.data.color = (1.0, 0.6, 0.4)
    sun.data.angle = 0.05
    sun.rotation_euler = Euler((math.radians(70), 0, math.radians(-38)), 'XYZ')
    sc.collection.objects.link(sun)
    fill = bpy.data.objects.new('fill', bpy.data.lights.new('fill', 'SUN'))
    fill.data.energy = 0.9
    fill.data.color = (0.55, 0.65, 1.0)
    fill.rotation_euler = Euler((math.radians(40), 0, math.radians(150)), 'XYZ')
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
    shots = [
        ((7.0, -86.0, 11.5), (-0.5, -20.0, 7.0), 30),      # (1) from the road: the gate's head, the canopy behind it
        ((-17.0, -39.0, 9.0), (6.0, 6.0, 6.2), 24),          # (2) inside: the yard, the court, the hoard
        ((0.5, -21.5, 8.0), (12.0, 8.0, 5.0), 24),           # (3) the Elite's place before the throne
        ((30.0, -84.0, 82.0), (0.0, -3.0, 0.0), 33),         # (4) from above
    ]
    if arg('--view'):
        v = [[float(q) for q in p.split(',')] for p in arg('--view').split(';')]
        shots = [(tuple(v[0]), tuple(v[1]), v[2][0])]
    only = [1] if arg('--view') else [int(c) for c in arg('--shots', '1234')]
    for i, (loc, tgt, lens) in enumerate(shots, 1):
        if i not in only:
            continue
        cam.location = loc
        look_at(cam, tgt)
        cam.data.lens = lens
        cam.data.clip_end = 3000
        sc.render.filepath = arg('--out') or os.path.join(HERE, '%s_%d.png' % (VER, i))
        bpy.ops.render.render(write_still=True)
        print('RENDER', sc.render.filepath)


def context_scene():
    """Render-only: meadow, the Kopiec hill behind the bank, trees, far snowy peaks, the goblins, a 5-stud figure."""
    global G
    G = 'ctx'
    rr = random.Random(7)
    boxr('c_grass', -2000, 2000, -2000, 2000, -1.0, -0.06)
    # trodden camp floor + the path out of the gate
    hull('c_dirt', [(57 * math.cos(a) * (1 + 0.04 * math.sin(3 * a)), EYC + 41 * math.sin(a) * (1 + 0.05 * math.cos(5 * a)), z)
                    for a in [i * 2 * math.pi / 24 for i in range(24)] for z in (-0.3, -0.02)])
    hull('c_dirt2', [(x, y, z) for x in (-4.0, 4.0) for y in (-130.0, -44.0) for z in (-0.3, -0.03)])
    # the Kopiec: grassy hill rising behind the rock bank, gentle swells around
    hull('c_hill', [(90 * math.cos(a), 88 + 34 * math.sin(a), -1.0) for a in [j * 2 * math.pi / 14 for j in range(14)]] +
         [(60 * math.cos(a), 90 + 18 * math.sin(a), 22 + 4 * math.cos(3 * a)) for a in [j * 2 * math.pi / 10 + 0.2 for j in range(10)]] +
         [(-20.0, 92.0, 30.0), (14.0, 90.0, 32.0)])
    for k in range(16):  # trees on the Kopiec
        x = -62 + k * 8.2 + rr.uniform(-2, 2)
        y = 80 + rr.uniform(0, 16)
        z = 20.0 + 6 * (1 - abs(x) / 70) - 3
        s_ = rr.uniform(1.0, 1.4)
        limb('c_trunk', (x, y, z - 1), (x, y, z + 5 * s_), 0.6 * s_, 0.45 * s_, 5)
        blob('c_tree' if k % 2 else 'c_tree2', (x, y, z + 7.5 * s_), (4.2 * s_, 4.0 * s_, 3.6 * s_), 800 + k, 14)
    for k in range(14):
        a = rr.uniform(0.1, math.pi - 0.1)
        d = rr.uniform(110, 190)
        rock('c_hill' if k % 2 else 'c_grass2', (math.cos(a) * d * 1.3, 20 + math.sin(a) * d * 0.8, -6),
             (rr.uniform(30, 46), rr.uniform(20, 30), rr.uniform(10, 22)), 320 + k, 12, flat=0.3)
    for k in range(60):
        a = rr.uniform(-0.25, math.pi + 0.25)
        d = rr.uniform(78, 170)
        x = math.cos(a) * d * 1.2
        y = 10 + math.sin(a) * d
        z = max(0.0, min(20, (d - 78) * 0.22))
        s_ = rr.uniform(1.0, 1.6)
        limb('c_trunk', (x, y, z - 1), (x + rr.uniform(-0.5, 0.5), y, z + 5 * s_), 0.6 * s_, 0.45 * s_, 5)
        blob('c_tree' if k % 2 else 'c_tree2', (x, y, z + 7.5 * s_), (4.2 * s_, 4.0 * s_, 3.6 * s_), 500 + k, 14)
    for k in range(18):
        x = rr.choice((-1, 1)) * rr.uniform(40, 120)
        y = rr.uniform(-150, -70)
        s_ = rr.uniform(1.0, 1.4)
        limb('c_trunk', (x, y, -1), (x, y, 5 * s_), 0.6 * s_, 0.45 * s_, 5)
        blob('c_tree' if k % 2 else 'c_tree2', (x, y, 7.5 * s_), (4.2 * s_, 4.0 * s_, 3.6 * s_), 600 + k, 14)
    for k in range(90):
        x, y = rr.uniform(-80, 80), rr.uniform(-110, -62)
        if abs(x) < 5:
            continue
        box('c_flower', (x, y, 0.1), (0.35, 0.35, 0.35), (0.5, 0.5, rr.uniform(0, 3)))
    for k in range(10):
        x = -560 + k * 120 + rr.uniform(-25, 25)
        y = 620 + rr.uniform(-40, 80)
        h = rr.uniform(170, 260)
        r = rr.uniform(100, 140)
        cyl('c_far' if k % 2 else 'c_far2', (x, y, -5), r, h, 5, 0.0, (0, 0, rr.uniform(0, 3)))
        cyl('c_snow', (x, y, -5 + h * 0.7 - 0.5), r * 0.3 * 1.02, h * 0.3 + 0.6, 5, 0.0)
    n = goblins()
    print('GOBLINS (render only)', n)
    G = 'gracz'      # the player: 5 studs in the game's scale, red (renders only)
    for x, y, rz in ((1.2, -61.0, 0.0), (-9.5, -27.5, -0.4), (6.6, -11.6, -0.5)):
        with place((x, y, 0), rz=rz, s=PL_H / 5.0):
            for q in (-1, 1):
                boxr('c_man', q * 0.55 - 0.42, q * 0.55 + 0.42, -0.5, 0.5, 0, 2.0)
                boxr('c_man', q * 1.45 - 0.42, q * 1.45 + 0.42, -0.5, 0.5, 2.0, 4.0)
            boxr('c_man', -0.98, 0.98, -0.5, 0.5, 2.02, 4.0)
            boxr('c_man', -0.6, 0.6, -0.6, 0.6, 4.05, 5.0)
    G = 'ctx'


def cull_hidden():
    """Drops the faces nobody can see: under things standing on the ground, inside other bodies, pressed onto a wall (every
    ray off the face meets something at once or the inside of a body)."""
    from mathutils.bvhtree import BVHTree
    verts, polys = [], []
    for items in BM.values():
        for b in items.values():
            b.normal_update()
            k = len(verts)
            b.verts.index_update()
            verts += [v.co.copy() for v in b.verts]
            polys += [[k + v.index for v in f.verts] for f in b.faces]
    tree = BVHTree.FromPolygons(verts, polys)
    dirs = [Vector((math.sin(t) * math.cos(a), math.sin(t) * math.sin(a), math.cos(t)))
            for t, n in ((0.05, 1), (0.6, 5), (1.15, 8), (1.45, 8)) for a in [2 * math.pi * (i + 0.3) / n for i in range(n)]]
    cut = 0
    for items in BM.values():
        for b in items.values():
            dead = []
            for f in b.faces:
                n = f.normal
                if n.length < 0.5:
                    dead.append(f)
                    continue
                hi = max(v.co.z for v in f.verts)            # undersides nobody can get his eyes under
                if n.z < -0.95 and hi < 1.3 or n.z < -0.8 and hi < 0.7:
                    dead.append(f)
                    continue
                c = f.calc_center_median()
                q = n.to_track_quat('Z', 'Y')
                seen = False
                for p in [c] + [c.lerp(v.co, k) for k in (0.88, 0.5, 0.985) for v in f.verts]:
                    o = p + n * 0.012
                    if o.z < -0.02:
                        continue
                    for d in dirs:
                        w = q @ d
                        if o.z + w.z * 0.3 < 0:
                            continue
                        loc, nn, _, dist = tree.ray_cast(o, w)
                        if loc is None or (nn.dot(w) < 0 and dist > 0.5):
                            seen = True
                            break
                    if seen:
                        break
                if not seen:
                    dead.append(f)
            cut += len(dead)
            bmesh.ops.delete(b, geom=dead, context='FACES')
    print('CULLED faces', cut)


def main():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    build_all()
    cull_hidden()
    sc = bpy.context.scene
    model = bpy.data.collections.new('oboz_goblinow')
    sc.collection.children.link(model)
    objs = []
    for g in sorted(BM):
        o = build_group(g, BM[g], model)
        objs.append(o)
        print('  %-18s %6d tris  %d mats' % (o.name, tris([o]), len(o.data.materials)))
    BM.clear()
    n = tris(objs)
    bpy.context.view_layer.update()
    vs = [(o.matrix_world @ v.co) for o in objs for v in o.data.vertices]
    print('TRIS', n, 'OBJECTS', len(objs), 'BBOX', [round(min(v[i] for v in vs), 1) for i in range(3)],
          [round(max(v[i] for v in vs), 1) for i in range(3)], 'LIGHTS', len(LIGHTS))
    # 1-stud marker cube at the scene origin (the frame for Import 3D / sort_imports)
    me = bpy.data.meshes.new('oboz_goblinow__ref')
    b = bmesh.new()
    bmesh.ops.create_cube(b, size=1.0)
    b.to_mesh(me)
    b.free()
    me.materials.append(material('ref'))
    ref = bpy.data.objects.new('oboz_goblinow__ref', me)
    model.objects.link(ref)
    for o in objs + [ref]:
        o.select_set(True)
    bpy.context.view_layer.objects.active = objs[0]
    glb = os.path.join(HERE, VER + '.glb')
    bpy.ops.export_scene.gltf(filepath=glb, use_selection=True, export_yup=True, export_apply=True,
                              export_format='GLB', export_materials='EXPORT')
    print('GLB', glb, os.path.getsize(glb))
    if RENDER:
        ref.hide_render = True
        context_scene()
        ctxc = bpy.data.collections.new('scena')
        sc.collection.children.link(ctxc)
        for g in list(BM):
            build_group(g, BM[g], ctxc)
        render_all()


main()
