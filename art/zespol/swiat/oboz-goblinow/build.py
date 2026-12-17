"""Obóz Goblinów v01 (swiat.oboz-goblinow): goblin thieves' camp in the Szepczące Łąki (Gobliński Obóz / Kopiec).

Greedy little gold-hoarding thieves dug in at the foot of a mossy rock bank (the Kopiec). A low, crooked palisade of
uneven stakes, its gaps stuffed with stolen junk (a painted door, a cartwheel, a round shield, a washtub), rings the
camp; the gate is two crooked posts with a tin crown nailed on top and strings of rattling pots and spoons (an alarm),
a tripwire hung with tin cans in front of it. Beside the gate a rickety three-pole lookout perch ends in a barrel nest
with a pot-gong. Inside: four crooked plank shacks with patchwork roofs (planks, tin sheets, rags) and wonky tin
chimneys; a cauldron on a tripod over a fire; an overloaded handcart of stolen goods; and, straight ahead of the gate,
the boss's hoard: a heap of coins bristling with goblets, candlesticks, tin crowns and plates, a stolen velvet armchair
throne on crates, chests with broken locks, sacks spilling coins, and the burrow door into the bank. Outside: bear
traps, a leaf-covered pit and an upturned basket on a stick baited with a coin.

Units: 1 Blender unit = 1 stud. Origin = centre of the camp floor; the gate faces -Y at y = -25; the rock bank closes
the back (y > 20). Separate objects, one per element (oboz_<element>), each with its own material slots; object
origin = bottom centre; plus the 1-stud marker cube `oboz_goblinow__ref` at the scene origin.

    /tmp/bpyenv/bin/python build.py --ver v02 [--no-render] [--samples 24] [--threads 1] [--shots 123] [--pct 100]

v02 (after the owner: "very small; bigger, monsters inside"): ~125 x 113 studs, see the v02 block below. v01 is
commit 042eab8 of this file.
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
SAMPLES = int(arg('--samples', '24'))
RENDER = '--no-render' not in argv

PAL = {
    # wood: brown, weathered grey, mossy; bark and cut ends
    'drewno': '#6E4A2E', 'deski': '#8A6240', 'deski_s': '#7E776A', 'deski_z': '#6A6E4C', 'deski_c': '#5A4232',
    'belki': '#4E3422', 'kora': '#5A4130', 'sloj': '#C9A574',
    # patchwork: rags and tin
    'lata_z': '#5E7A3A', 'lata_m': '#B89A3E', 'lata_f': '#6E4E7A', 'lata_r': '#9A5A36', 'lata_n': '#4A6280',
    'blacha': '#8C8F94', 'rdza': '#8A4E2C', 'miedz': '#B0683A', 'cien': '#17130F',
    # rope, iron, barrels, sacks, paint
    'lina': '#B39B6E', 'metal': '#2A2A2E', 'obrecz': '#3A3634', 'beczka': '#7A5233', 'worek': '#A8936A',
    'worek2': '#8E7A58', 'tusz': '#3A2C22', 'farba_n': '#3F6A8A', 'farba_c': '#A8463A', 'kolo': '#B5652F',
    # treasure
    'zloto': '#DDB24E', 'zloto_c': '#B5852F', 'srebro': '#C4C8CE', 'klejnot_r': '#C0303E', 'klejnot_n': '#3A6EC8',
    'klejnot_z': '#3EA06A', 'aksamit': '#7A2440', 'aksamit2': '#5A1A30', 'dywan': '#3F5A8A', 'dywan2': '#D4B07A',
    'lustro': '#A9C4D6', 'swieca': '#EFE6D2',
    # cauldron, fire ring, rocks, moss
    'zeliwo': '#2E2C2C', 'zupa': '#7A7A3A', 'rzepa': '#D8C8B8', 'rzepa_l': '#5E8A3A', 'kamien': '#8E8C88',
    'kamien2': '#6E6C68', 'popiol': '#3A3532', 'skala': '#7A766C', 'skala2': '#68645B', 'mech': '#55713C',
    'ziemia': '#5E4C38', 'liscie': '#6E7A3A', 'liscie2': '#8A7A3A', 'ubranie_b': '#D9D0B8', 'ubranie_c': '#A04A3A',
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
       'c_snow': '#DCE5F0', 'c_far': '#3A4660', 'c_far2': '#465373', 'c_man': '#3C4560', 'c_flower': '#C8B8E0'}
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
    cyl(m, c, r, 0.08, 8, r * 1.12, tip)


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
        box('rdza', (0.75 * s, -D / 2 - 0.7, 0.18 * s), (0.42 * s, 0.24 * s, 0.36 * s), (0, 0, 0.4))
        cyl('rdza', (0.75 * s, -D / 2 - 0.7, 0.36 * s), 0.16 * s, 0.2 * s, 5, 0.16 * s, (0.5, 0, 0))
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
            w = min(rr.uniform(0.7, 1.15), Lr - u)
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
                w = rr.uniform(0.8, 1.2)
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
                p = Vector((u, s * (hw + ov) * (1 - t), z0 + H - ov * pitch + t * (hw + ov) * pitch)) + nrm * 0.4
                m = patches[(j + (s > 0)) % len(patches)]
                box(m, p, (rr.uniform(1.3, 2.2), rr.uniform(1.2, 1.8), 0.1), (-s * a, 0, rr.uniform(-0.3, 0.3)))
        beam('belki', (-hl - 1.0, 0, z0 + H + hw * pitch + 0.15), (hl + 1.0, 0, z0 + H + hw * pitch - 0.1), 0.3, 0.4)
    else:
        a = math.atan((H - Hb) / W)
        slen = (W + 2 * ov) / math.cos(a)
        x = -hl - 0.8
        k = 0
        while x < hl + 0.8:
            w = rr.uniform(0.8, 1.2)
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


# ---------------------------------------------------------------- elements
PAL_PATH = [[(-3.6, -25.0), (-13.0, -26.2), (-23.5, -21.5), (-29.5, -11.0), (-30.5, 2.0), (-27.0, 13.0), (-18.0, 20.5)],
            [(3.6, -25.0), (12.5, -25.8), (23.0, -21.8), (29.0, -11.5), (30.5, 1.0), (27.5, 12.5), (19.0, 20.5)]]
# gaps stuffed with junk: (path index, approx x, approx y)
JUNK_GAPS = [(-18.6, -24.2), (26.6, -16.0), (-30.0, -4.0), (29.6, 7.0)]


def palisade():
    global G
    G = 'palisada'
    rr = random.Random(11)
    for seg in PAL_PATH:
        pts = [Vector((x, y, 0)) for x, y in seg]
        total = sum((pts[i + 1] - pts[i]).length for i in range(len(pts) - 1))
        n = int(total / 1.15)
        for k in range(n + 1):
            d = total * k / n
            for i in range(len(pts) - 1):
                L = (pts[i + 1] - pts[i]).length
                if d <= L + 1e-6:
                    p = pts[i].lerp(pts[i + 1], d / L)
                    break
                d -= L
            if any((p - Vector((gx, gy, 0))).length < 1.6 for gx, gy in JUNK_GAPS):
                continue
            near_gate = abs(abs(p.x) - 3.6) < 2.5 and p.y < -24
            h = rr.uniform(2.6, 4.2) + (0.8 if near_gate else 0)
            if rr.random() < 0.08:
                h *= 0.6
            r = rr.uniform(0.3, 0.42)
            lean = Vector((rr.uniform(-0.55, 0.55), rr.uniform(-0.55, 0.55), 0))
            top_ = p + lean + Vector((0, 0, h))
            limb('kora' if rr.random() < 0.7 else 'deski_s', p + Vector((0, 0, -0.4)), top_, r, r * 0.85, 5)
            tip = top_ + (top_ - p).normalized() * rr.uniform(0.7, 1.1)
            limb('sloj', top_ - (top_ - p).normalized() * 0.04, tip, r * 0.85, 0.0, 4)
        # one sagging rope lashing on the outside
        for i in range(len(seg) - 1):
            a = Vector((*seg[i], 1.5))
            b = Vector((*seg[i + 1], 1.5))
            nrm = Vector((-(b - a).y, (b - a).x, 0)).normalized()
            out = nrm if nrm.dot((a + b) / 2) > 0 else -nrm
            mid = (a + b) / 2 + out * 0.45 + Vector((0, 0, -0.4))
            beam('lina', a + out * 0.45, mid, 0.09)
            beam('lina', mid, b + out * 0.45, 0.09)
    # junk in the gaps: a painted door, a cartwheel, a round shield, a tin washtub
    gx, gy = JUNK_GAPS[0]
    with place((gx, gy, 0), rz=math.atan2(-26.2 + 21.5, -13.0 + 23.5) + 0.05, ry=0.08):
        boxr('farba_n', -1.3, 1.3, -0.12, 0.12, 0.0, 4.0)
        for zz in (0.8, 3.2):
            boxr('rdza', -1.3, 0.2, -0.18, -0.12, zz - 0.12, zz + 0.12)
        boxr('farba_c', -0.9, 0.9, -0.17, -0.12, 1.5, 2.6)
    gx, gy = JUNK_GAPS[1]
    with place((gx, gy, 1.75), rz=math.atan2(-11.5 + 21.8, 29.0 - 23.0), rx=math.pi / 2, ry=0.15):
        wheel((0, 0, 0), 1.9, (0, 0, 0))
    gx, gy = JUNK_GAPS[2]
    with place((gx, gy, 1.9), rz=math.pi / 2 + 0.05, rx=math.pi / 2 + 0.1):
        cyl('farba_c', (0, 0, -0.1), 1.6, 0.2, 10, 1.5)
        cyl('blacha', (0, 0, 0.1), 0.5, 0.25, 8, 0.25)
        box('lata_m', (0, 0, 0.12), (3.0, 0.4, 0.08), (0, 0, 0.7))
    gx, gy = JUNK_GAPS[3]
    with place((gx, gy, 0.0), rz=math.pi / 2):
        cyl('blacha', (0, 0, 0.0), 1.3, 1.5, 9, 1.65)
        cyl('rdza', (0, 0, 1.4), 1.72, 0.14, 9)
    # tin cans hanging on the palisade here and there
    for (x, y, zz) in ((-23.0, -21.0, 2.4), (-29.2, 8.0, 2.2), (22.6, -21.3, 2.5), (29.9, -2.0, 2.0), (-11.0, -25.6, 2.5)):
        beam('lina', (x, y, zz + 0.9), (x, y, zz + 0.2), 0.06)
        cyl('blacha', (x, y, zz - 0.4), 0.24, 0.6, 6)


def gate():
    global G
    G = 'brama'
    for x, lean in ((-3.9, -0.25), (3.9, 0.3)):
        limb('kora', (x, -25.0, -0.4), (x + lean, -25.1, 7.2), 0.55, 0.45, 6)
        cyl('lina', (x + lean * 0.3, -25.0, 2.2), 0.6, 0.4, 6)
    # crooked crossbar, sticking out on both sides
    beam('drewno', (-5.4, -25.1, 6.3), (5.6, -25.1, 6.9), 0.55, 0.6)
    beam('drewno', (-3.6, -25.15, 5.0), (-1.4, -25.15, 6.5), 0.3)
    # the camp's sign: a big tin crown nailed on the bar, a hammered gold disc in it
    crown((0.15, -25.1, 6.95), 1.45, 1.0, 'zloto_c', (0, 0, 0.05), gem=False)
    cyl('rdza', (0.15, -25.1, 6.95), 1.56, 0.3, 8, 1.6)
    box('klejnot_r', (0.15, -26.6, 7.5), (0.7, 0.3, 0.7), (0, 0.785, 0))
    for dx in (-0.95, 1.25):
        box('klejnot_n', (dx, -26.45, 7.45), (0.4, 0.25, 0.4), (0, 0.785, 0.15 * dx))
    # rattle strings of stolen tinware
    for k, x in enumerate((-2.6, -0.9, 1.0, 2.8)):
        zt = 6.3 + (x + 5.4) / 11.0 * 0.6 - 0.25
        junk_string((x, -25.35, zt), 3, 70 + k, 2.4 + 0.4 * (k % 2))
    # hanging stolen lanterns on the posts
    lantern((-4.9, -25.6, 5.0), 0.8, True, 1.0)
    lantern((5.3, -25.7, 5.5), 0.8, True, 1.0)
    beam('metal', (-4.2, -25.3, 6.3), (-4.9, -25.6, 6.3), 0.08)
    beam('metal', (4.4, -25.3, 6.8), (5.3, -25.7, 6.8), 0.08)


def lookout():
    global G
    G = 'czatownia'
    cx, cy = -10.5, -21.0
    zt = 11.0
    feet = [(cx - 2.2, cy - 1.4), (cx + 2.0, cy - 1.6), (cx + 0.2, cy + 2.4)]
    tops = [(cx - 0.75, cy - 0.45), (cx + 0.7, cy - 0.55), (cx + 0.05, cy + 0.85)]
    for (fx, fy), (tx, ty) in zip(feet, tops):
        limb('kora', (fx, fy, -0.4), (tx + 0.15, ty, zt + 0.4), 0.36, 0.26, 5)
    # cross braces (crooked)
    for zz in (3.0, 6.6):
        q = zz / zt
        P = [Vector((f[0] + (t[0] - f[0]) * q, f[1] + (t[1] - f[1]) * q, zz)) for f, t in zip(feet, tops)]
        for i in range(3):
            beam('deski_s', P[i] + Vector((0, 0, 0.3 * (i % 2))), P[(i + 1) % 3] - Vector((0, 0, 0.25 * (i % 2))), 0.2, 0.36)
    P0 = [Vector((f[0] + (t[0] - f[0]) * 0.27, f[1] + (t[1] - f[1]) * 0.27, 3.0)) for f, t in zip(feet, tops)]
    P1 = [Vector((f[0] + (t[0] - f[0]) * 0.6, f[1] + (t[1] - f[1]) * 0.6, 6.6)) for f, t in zip(feet, tops)]
    beam('deski_s', P0[0], P1[1], 0.18, 0.32)
    # ladder up the front leg pair
    la, lb = Vector((cx - 0.2, cy - 3.0, 0)), Vector((cx - 0.05, cy - 1.75, zt - 0.1))
    for s in (-0.55, 0.55):
        beam('deski', la + Vector((s, 0, 0)), lb + Vector((s * 0.9, 0, 0)), 0.16, 0.2)
    for k in range(1, 12):
        p = la.lerp(lb, k / 12)
        beam('deski_s', p + Vector((-0.6, 0, 0)), p + Vector((0.6, 0, 0.05 * (k % 3 - 1))), 0.12, 0.16)
    # platform + barrel nest
    with place((cx, cy, zt), rz=0.2):
        boxr('deski_c', -1.8, 1.8, -1.6, 1.6, -0.25, 0.05)
        h, r = 2.2, 1.45
        M = Matrix.Identity(4)
        pts = []
        for zz, rr_ in ((0, r * 0.9), (h * 0.5, r), (h, r * 0.92)):
            for i in range(9):
                a = 2 * math.pi * (i + 0.5) / 9
                pts.append((rr_ * math.cos(a), rr_ * math.sin(a), zz))
        hull('beczka', pts, M)
        for zz in (0.4, h - 0.3):
            cyl('obrecz', (0, 0, zz - 0.14), r * 1.02, 0.28, 9)
        cyl('cien', (0, 0, h - 0.01), r * 0.82, 0.04, 9)
        # rag sunshade on a stick, a spyglass leaning on the rim, the pot-gong with a ladle
        limb('kora', (1.1, 0.6, 0.3), (1.0, 0.7, h + 2.6), 0.1, 0.08, 4)
        hull('lata_m', [(1.0, 0.7, h + 2.6), (-1.0, 0.3, h + 2.2), (0.6, -1.3, h + 2.0), (1.0, 0.7, h + 2.45),
                        (-1.0, 0.3, h + 2.05), (0.6, -1.3, h + 1.85)])
        hull('lata_m', [(1.0, 0.7, h + 2.6), (0.6, -1.3, h + 2.0), (-0.3, -1.6, h + 1.4)])
        beam('miedz', (-0.6, -0.8, h + 0.5), (-1.3, -1.6, h + 0.9), 0.14)
        limb('kora', (-1.2, 0.4, h - 0.4), (-2.6, 0.5, h + 0.6), 0.1, 0.09, 4)
        beam('lina', (-2.5, 0.5, h + 0.5), (-2.5, 0.5, h - 0.4), 0.06)
        cyl('miedz', (-2.5, 0.5, h - 1.2), 0.6, 0.8, 8, 0.5)
        beam('blacha', (-2.0, 0.2, h - 0.8), (-2.2, 0.1, h + 0.4), 0.08, 0.12)
        # a tattered rag pennant
        limb('kora', (-0.6, 1.0, h - 0.2), (-0.7, 1.1, h + 3.6), 0.09, 0.07, 4)
        hull('lata_r', [(-0.7, 1.1, h + 3.5), (-0.7, 1.1, h + 2.5), (1.2, 1.4, h + 3.2), (1.4, 1.5, h + 2.9)])
    light((cx, cy - 1.0, zt + 4.0), 160, (1.0, 0.6, 0.3))


def burrow():
    """Mossy rock bank closing the back + the boss's burrow door framed with planks."""
    global G
    G = 'nora'
    rr = random.Random(5)
    blocks = [((-15, 25.5), (6.5, 5.0, 5.0)), ((-8, 26.5), (7.5, 5.5, 7.0)), ((0, 27.0), (8.5, 5.5, 8.0)),
              ((8, 26.5), (7.0, 5.5, 6.5)), ((15, 25.5), (6.0, 5.0, 4.6)), ((-5.2, 23.8), (3.2, 3.0, 3.2)),
              ((5.8, 23.6), (3.4, 3.0, 2.8)), ((-20, 23.0), (3.5, 3.0, 2.6)), ((20, 23.0), (3.4, 3.0, 2.4))]
    for k, ((x, y), s) in enumerate(blocks):
        rock('skala' if k % 2 else 'skala2', (x, y, 0.4 * s[2] - 0.5), s, 200 + k, 14, flat=0.4)
    # moss caps on top
    for k, ((x, y), s) in enumerate(blocks[:5]):
        rock('mech', (x + rr.uniform(-1, 1), y + 1.0, 0.4 * s[2] - 0.5 + s[2] * 0.55), (s[0] * 0.72, s[1] * 0.62, s[2] * 0.28),
             260 + k, 10, flat=0.3)
    # burrow: earthen mouth, plank frame, a round plank door left ajar, lantern
    hull('ziemia', [(x, y, z) for x in (-3.6, 3.6) for y in (20.2, 24.0) for z in (0.0, 4.6)] + [(0, 20.6, 6.2), (0, 24, 6.2)])
    hull('cien', [(x, 20.0, z) for x in (-2.4, 2.4) for z in (0.0, 3.6)] + [(-1.5, 20.0, 4.6), (1.5, 20.0, 4.6), (0, 20.0, 5.0),
                                                                          (0, 21.5, 2.0)])
    beam('belki', (-2.7, 19.7, -0.1), (-2.5, 19.7, 4.5), 0.42, 0.5)
    beam('belki', (2.7, 19.7, -0.1), (2.6, 19.7, 4.7), 0.42, 0.5)
    beam('drewno', (-3.6, 19.6, 4.6), (3.8, 19.6, 4.9), 0.5, 0.6)
    beam('deski_s', (-2.6, 19.5, 4.5), (-1.0, 19.5, 5.5), 0.3, 0.4)
    beam('deski_s', (2.6, 19.5, 4.6), (1.0, 19.5, 5.6), 0.3, 0.4)
    # round plank door swung open
    with place((2.6, 19.5, 0.0), rz=-1.25):
        for k in range(5):
            u = 0.4 + k * 0.82
            hgt = 2.2 + 2.0 * math.sqrt(max(0.0, 1 - ((u - 2.05) / 2.2) ** 2))
            box('deski' if k % 2 else 'deski_c', (u, 0, hgt / 2), (0.8, 0.24, hgt))
        for zz in (0.9, 3.0):
            box('rdza', (2.05, -0.16, zz), (3.9, 0.08, 0.26))
        cyl('miedz', (3.4, -0.25, 2.0), 0.26, 0.16, 6, None, (math.pi / 2, 0, 0))
    lantern((-3.4, 19.0, 3.6), 0.75, True, 0.9)
    beam('metal', (-3.0, 19.5, 4.5), (-3.4, 19.0, 4.5), 0.08)
    # trodden earth apron in front of the door
    hull('ziemia', [(x, y, z) for x in (-3.8, 3.8) for y in (17.0, 20.4) for z in (-0.1, 0.05)])


def hoard():
    """The boss's heap: a coin mound bristling with stolen shinies, the throne before it, forced chests, sacks."""
    global G
    G = 'skarb'
    rr = random.Random(23)
    cx, cy = 1.5, 12.5
    # coin mound: a few overlapping faceted domes
    for k, (dx, dy, rx_, ry_, h) in enumerate(((0, 0, 5.8, 4.4, 4.2), (-3.4, -0.6, 3.0, 2.8, 2.2), (3.6, 0.4, 3.2, 2.8, 2.4),
                                              (0.8, -2.6, 2.6, 1.8, 1.2))):
        pts = []
        for i in range(9):
            a = 2 * math.pi * i / 9 + k
            pts.append((cx + dx + rx_ * math.cos(a), cy + dy + ry_ * math.sin(a), 0.0))
            pts.append((cx + dx + rx_ * 0.62 * math.cos(a + 0.3), cy + dy + ry_ * 0.62 * math.sin(a + 0.3), h * 0.62))
        pts.append((cx + dx + rr.uniform(-0.4, 0.4), cy + dy + rr.uniform(-0.3, 0.3), h))
        hull('zloto' if k != 3 else 'zloto_c', pts)
    # shinies stuck in the heap
    for (x, y, z, tip) in ((-1.5, -1.4, 2.9, (0.3, 0.2, 0)), (1.2, -0.6, 3.5, (-0.2, 0.3, 0)), (-3.6, 0.2, 1.7, (0.1, -0.5, 0)),
                           (3.0, -1.4, 1.8, (0.4, 0.4, 0))):
        goblet((cx + x, cy + y, z), rr.uniform(1.1, 1.5), rr.choice(('zloto', 'srebro')), tip)
    for (x, y, z, h, tip) in ((-0.6, 0.6, 3.4, 2.6, (0.15, -0.2, 0)), (2.3, 0.9, 2.2, 2.2, (-0.3, 0.25, 0)),
                              (-2.6, 1.2, 2.0, 2.4, (0.2, -0.35, 0))):
        candlestick((cx + x, cy + y, z), h, 'zloto', False, tip)
    crown((cx + 0.3, cy + 0.2, 4.0), 0.75, 0.6, 'zloto', (0.25, -0.2, 0))
    crown((cx + 4.6, cy - 1.8, 0.0), 0.6, 0.5, 'blacha', (1.2, 0, 0.6))
    crown((cx - 4.0, cy - 2.3, 0.6), 0.55, 0.45, 'blacha', (0.4, 0.1, 0))
    for (x, y, z, r, tip) in ((-2.0, 1.6, 2.7, 0.9, (1.0, 0, 0.3)), (1.9, 1.8, 2.8, 1.0, (1.1, -0.2, 0)),
                              (4.6, 0.6, 0.8, 0.8, (0.9, 0.3, 1.2)), (-4.9, -1.0, 0.2, 0.7, (0.2, 0, 0))):
        plate((cx + x, cy + y, z), r, rr.choice(('srebro', 'zloto_c')), tip)
    # gilded mirror leaning on the back of the heap
    with place((cx - 1.0, cy + 2.6, 1.0), rz=0.15, rx=-0.32):
        cyl('zloto', (0, 0, 2.0), 1.35, 0.22, 10, None, (math.pi / 2, 0, 0))
        cyl('lustro', (0, -0.08, 2.0), 1.08, 0.1, 10, None, (math.pi / 2, 0, 0))
        boxr('zloto', -0.35, 0.35, -0.12, 0.12, 0.0, 0.9)
    # gems scattered on top
    for k in range(7):
        a = rr.uniform(0, 6.28)
        d = rr.uniform(0.6, 3.4)
        x, y = cx + math.cos(a) * d * 1.2, cy + math.sin(a) * d * 0.8
        z = max(0.3, 4.0 * (1 - d / 4.6)) + 0.1
        box(('klejnot_r', 'klejnot_n', 'klejnot_z')[k % 3], (x, y, z), (0.36, 0.36, 0.36), (0.6, 0.6, a))
    # scattered coins around the heap
    for k in range(22):
        a = rr.uniform(0, 6.28)
        d = rr.uniform(5.3, 7.8)
        coin((cx + math.cos(a) * d * 1.05, cy - 1 + math.sin(a) * d * 0.75, 0.03))
    # throne: a stolen velvet armchair on two crates, facing the gate
    tx, ty = -4.0, 5.6
    crate((tx - 1.35, ty, 1.2), 2.4, 0.05)
    crate((tx + 1.35, ty + 0.1, 1.2), 2.4, -0.08)
    with place((tx, ty + 0.2, 2.45), rz=0.04):
        for sx in (-1, 1):
            for sy in (-1, 1):
                cyl('zloto_c', (sx * 1.15, sy * 0.9, 0), 0.16, 0.8, 5, 0.12)
        boxr('zloto_c', -1.4, 1.4, -1.15, 1.15, 0.75, 1.05)
        hull('aksamit', [(sx * 1.3, sy * 1.05, z) for sx in (-1, 1) for sy in (-1, 1) for z in (1.0, 1.35)] +
             [(0, -1.1, 1.5), (0, 0.6, 1.55)])
        # tall back with a gilded rim and a crest
        hull('aksamit2', [(sx * 1.3, y, z) for sx in (-1, 1) for y in (0.95, 1.25) for z in (1.0, 3.9)] +
             [(0, 1.1, 4.7), (0, 1.25, 4.7)])
        for sx in (-1, 1):
            beam('zloto', (sx * 1.38, 1.1, 1.0), (sx * 1.38, 1.1, 4.0), 0.22)
            beam('zloto', (sx * 1.38, 1.1, 4.0), (0, 1.1, 4.8), 0.22)
            # armrests
            boxr('aksamit', sx * 1.55 - 0.25, sx * 1.55 + 0.25, -1.1, 1.0, 1.8, 2.15)
            boxr('zloto_c', sx * 1.55 - 0.2, sx * 1.55 + 0.2, -1.0, -0.6, 1.0, 1.8)
        cyl('zloto', (0, 1.12, 4.9), 0.35, 0.5, 6, 0.0)
        box('klejnot_r', (0, 0.88, 3.3), (0.5, 0.3, 0.5), (0, 0.785, 0))
        # the boss's tin crown left on the seat
        crown((0.5, -0.3, 1.5), 0.5, 0.42, 'zloto', (0.35, 0.2, 0))
    # coin "carpet" step in front of the throne, two lit candlesticks beside it
    hull('zloto_c', [(tx + x, y, z) for x in (-2.6, 2.6) for y in (2.6, 4.1) for z in (0.0, 0.18)] + [(tx, 3.4, 0.4)])
    candlestick((tx - 3.4, ty - 0.6, 0.0), 3.6, 'zloto', True)
    candlestick((tx + 3.4, ty - 0.4, 0.0), 3.2, 'srebro', True)
    light((tx, ty - 2.5, 4.5), 300, (1.0, 0.68, 0.36))
    light((cx, cy - 5.0, 8.0), 600, (1.0, 0.75, 0.42))
    # chests with forced locks
    chest((cx - 6.8, cy - 2.2, 0), 0.55, 1.0)
    chest((cx + 6.9, cy - 1.6, 0), -0.6, 1.1)
    chest((cx + 7.6, cy + 1.6, 0), -1.2, 0.75, 0.0)
    # sacks spilling coins
    for k, (x, y, s, rz, tipped) in enumerate(((-8.6, 0.6, 1.0, 0.3, False), (-5.2, 2.6, 0.9, 1.5, True),
                                               (8.4, -4.2, 1.05, -0.4, False), (5.6, 3.0, 0.8, 2.6, True))):
        if tipped:
            with place((cx + x, cy + y, 0.75 * s), rz=rz, rx=math.pi / 2 - 0.15):
                sack((0, 0, -0.9 * s), s, (0, 0, 0), 50 + k)
            d = Vector((math.cos(rz + math.pi / 2), math.sin(rz + math.pi / 2), 0))
            base = Vector((cx + x, cy + y, 0)) - d * 1.9 * s
            coin_heap(base, 0.9 * s, 0.35 * s)
            for j in range(4):
                coin(base - d * (0.8 + j * 0.5) + Vector((rr.uniform(-0.6, 0.6), rr.uniform(-0.6, 0.6), 0.03)))
        else:
            sack((cx + x, cy + y, 0), s, (rr.uniform(-0.15, 0.15), rr.uniform(-0.15, 0.15), rz), 50 + k)


def shacks():
    global G
    G = 'chaty'
    # (centre, rz, L, W, H, seed, roof, door x, window, chimney, stilts)
    spec = [((-19.5, -9.0), 0.55, 8.0, 6.5, 5.0, 1, 'gable', 0.8, (-2.0, -1), (2.2, 1.6), 0.0),
            ((-19.5, 9.5), 1.35, 9.0, 6.0, 5.4, 2, 'lean', -1.5, (2.0, -1), None, 0.0),
            ((19.0, 9.5), -1.25, 8.5, 6.5, 4.8, 3, 'gable', 1.0, (-2.2, -1), (-2.6, 1.5), 1.6),
            ((19.5, -9.5), -0.6, 7.5, 6.0, 4.9, 4, 'gable', -0.8, None, (2.0, -1.2), 0.0)]
    tintsets = [('deski', 'deski_s', 'deski_c'), ('deski_s', 'deski_z', 'deski'), ('deski_z', 'deski', 'deski_c'),
                ('deski_c', 'deski_s', 'deski_z')]
    patchsets = [('lata_z', 'blacha', 'lata_m'), ('rdza', 'lata_f', 'blacha'), ('lata_m', 'lata_n', 'rdza'),
                 ('blacha', 'lata_r', 'lata_z')]
    for i, ((x, y), rz, L, W, H, seed, roof, dx, win, chim, st) in enumerate(spec):
        with place((x, y, 0), rz=rz, ry=(0.035 if i % 2 else -0.03)):
            shack(L, W, H, seed, roof, 0.75 if i != 3 else 0.9, tintsets[i], dx, win, patchsets[i], chim, st)
    # washing line of stolen laundry between the two left shacks
    a, b = Vector((-13.8, -2.6, 4.6)), Vector((-14.6, 4.2, 4.2))
    for p in (a, b):
        limb('kora', (p.x, p.y, -0.3), (p.x, p.y, p.z + 0.5), 0.16, 0.13, 4)
    mid = (a + b) / 2 + Vector((0, 0, -0.5))
    beam('lina', a, mid, 0.06)
    beam('lina', mid, b, 0.06)
    for k, (t, m, kind) in enumerate(((0.18, 'ubranie_c', 'shirt'), (0.42, 'lata_n', 'sock'), (0.6, 'ubranie_b', 'shirt'),
                                      (0.8, 'lata_m', 'sock'))):
        p = a.lerp(mid, t * 2) if t < 0.5 else mid.lerp(b, (t - 0.5) * 2)
        d = (b - a).normalized()
        rz = math.atan2(d.y, d.x)
        with place(p, rz=rz):
            if kind == 'shirt':
                hull(m, [(-0.7, -0.05, 0), (0.7, -0.05, 0), (-0.6, -0.05, -1.6), (0.6, -0.05, -1.6), (-0.7, 0.05, 0), (0.7, 0.05, 0),
                         (-0.6, 0.05, -1.6), (0.6, 0.05, -1.6)])
                for s in (-1, 1):
                    box(m, (s * 0.95, 0, -0.35), (0.5, 0.1, 0.7), (0, s * 0.4, 0))
            else:
                box(m, (0, 0, -0.5), (0.3, 0.1, 1.0))
                box(m, (0.2, 0, -1.0), (0.55, 0.1, 0.3))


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
    # seats: upturned buckets, a log, a sack of turnips and a stolen silver plate
    for (x, y) in ((cx - 4.0, cy + 1.4), (cx + 3.8, cy + 1.6), (cx + 0.4, cy - 4.0)):
        cyl('beczka', (x, y, 0), 0.75, 1.3, 7, 0.6)
        cyl('obrecz', (x, y, 0.95), 0.66, 0.16, 7)
    with place((cx - 2.0, cy + 4.0, 0.5), rz=0.3):
        limb('kora', (-1.6, 0, 0), (1.6, 0, 0), 0.5, 0.45, 6)
    sack((cx + 3.7, cy - 3.0, 0), 0.9, (0, 0.3, 0.5), 77, 'worek2')
    for k in range(4):
        cyl('rzepa', (cx + 4.6 + k * 0.45, cy - 3.8 + 0.3 * (k % 2), 0.0), 0.32, 0.45, 5, 0.12, (0, 1.2, k))
        cyl('rzepa_l', (cx + 4.6 + k * 0.45, cy - 3.8 + 0.3 * (k % 2), 0.4), 0.1, 0.5, 4, 0.2)
    plate((cx - 3.0, cy - 2.6, 0.03), 0.7, 'srebro')


def cart():
    """Overloaded two-wheeled handcart of stolen goods, shafts on the ground."""
    global G
    G = 'woz'
    rr = random.Random(9)
    with place((10.5, -16.0, 0), rz=0.45):
        zb = 1.9
        # bed and sides
        boxr('deski', -3.0, 3.0, -1.9, 1.9, zb, zb + 0.3)
        for sy in (-1, 1):
            boxr('deski_s', -3.0, 3.0, sy * 1.9 - 0.12, sy * 1.9 + 0.12, zb + 0.3, zb + 1.3)
            for x in (-2.8, 0.0, 2.8):
                boxr('belki', x - 0.15, x + 0.15, sy * 1.9 - 0.2, sy * 1.9 + 0.2, zb, zb + 1.5)
        boxr('deski_s', 2.85, 3.1, -1.9, 1.9, zb + 0.3, zb + 1.2)
        # shafts down to the ground (front at -X)
        for sy in (-1, 1):
            beam('drewno', (-2.8, sy * 1.2, zb + 0.1), (-7.2, sy * 0.9, 0.2), 0.26)
        beam('drewno', (-6.6, -1.0, 0.45), (-6.6, 1.0, 0.45), 0.2)
        # mismatched wheels
        beam('metal', (0.6, -2.4, 1.8), (0.6, 2.4, 1.8), 0.2)
        wheel((0.6, -2.35, 1.85), 1.85, (math.pi / 2, 0, 0))
        with place((0.6, 2.35, 1.6)):
            for i in range(9):
                a0, a1 = 2 * math.pi * i / 9, 2 * math.pi * (i + 1) / 9
                hull('farba_n', [(r * math.cos(a), z, r * math.sin(a)) for a in (a0, a1) for r in (1.62, 1.3) for z in (-0.2, 0.2)])
            cyl('metal', (0, -0.3, 0), 0.4, 0.6, 6, None, (-math.pi / 2, 0, 0))
            for i in range(4):
                a = i * math.pi / 4
                beam('deski_c', (0, 0, 0), (1.35 * math.cos(a), 0, 1.35 * math.sin(a)), 0.18)
                beam('deski_c', (0, 0, 0), (-1.35 * math.cos(a), 0, -1.35 * math.sin(a)), 0.18)
        beam('drewno', (2.9, 0.0, zb), (3.2, 0, 0.0), 0.25)  # prop at the back
        # load: sacks, a cloth bundle, a copper pot, a crate, an upside-down chair, a candlestick, a mirror
        zl = zb + 0.3
        for k, (x, y, s) in enumerate(((-1.8, -0.8, 1.0), (-1.6, 0.9, 0.95), (1.9, -0.9, 0.85))):
            sack((x, y, zl), s, (rr.uniform(-0.25, 0.25), rr.uniform(-0.25, 0.25), rr.uniform(0, 3)), 90 + k)
        blob('lata_f', (-0.4, 0.2, zl + 1.6), (1.3, 1.0, 0.8), 97, 12, (0.2, 0.1, 0.4))
        beam('lina', (-0.4, -0.9, zl + 1.0), (-0.4, 1.2, zl + 2.4), 0.08)
        cyl('miedz', (-2.0, 0.0, zl + 1.6), 0.9, 1.1, 8, 0.75, (0.35, 0.0, 0.0))
        cyl('miedz', (-2.0, 0.0, zl + 1.6), 0.35, 0.3, 6, None, (0.35 + math.pi, 0.0, 0.0))
        crate((1.1, 0.9, zl + 0.75), 1.5, 0.2)
        with place((0.6, 0.0, zl + 2.1), ry=math.pi):  # chair, legs up
            boxr('drewno', -0.9, 0.9, -0.9, 0.9, -0.15, 0.15)
            for sx in (-1, 1):
                for sy in (-1, 1):
                    boxr('drewno', sx * 0.75 - 0.1, sx * 0.75 + 0.1, sy * 0.75 - 0.1, sy * 0.75 + 0.1, -1.6, 0.0)
            boxr('drewno', -0.9, 0.9, 0.7, 0.9, 0.0, 1.8)
        candlestick((2.2, 0.8, zl + 1.5), 2.4, 'srebro', False, (0.0, -0.4, 0))
        with place((2.3, -0.6, zl), ry=-0.35):
            boxr('zloto', -0.12, 0.12, -1.0, 1.0, 0.0, 2.6)
            boxr('lustro', -0.16, -0.12, -0.8, 0.8, 0.2, 2.4)
        # lashing ropes over the load
        for x in (-1.2, 1.4):
            beam('lina', (x, -2.0, zb + 1.3), (x, -0.5, zl + 2.4), 0.08)
            beam('lina', (x, -0.5, zl + 2.4), (x, 2.0, zb + 1.3), 0.08)
        # coins dribbling out of the back
        coin_heap((3.8, 0.4, 0), 0.7, 0.25)
    for k in range(9):
        coin((14.2 - k * 1.1 + rr.uniform(-0.4, 0.4), -13.2 + k * 1.6 + rr.uniform(-0.4, 0.4), 0.03))


def traps():
    global G
    G = 'pulapki'
    rr = random.Random(41)
    # bear traps (open jaws) in the grass before the palisade
    for (x, y, rz) in ((-9.0, -30.5, 0.3), (8.0, -31.5, -0.5), (-21.0, -27.5, 0.9), (20.0, -27.0, 1.2)):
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
                        hull('blacha', [(0.92 * math.cos(am) + q * 0.12, sg * 0.92 * math.sin(am), 0.1) for q in (-1, 1)] +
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


def props():
    global G
    G = 'drobiazgi'
    rr = random.Random(13)
    # torches on stakes
    for (x, y) in ((-6.5, -19.0), (6.5, -22.5), (-11.5, 6.5), (12.5, 3.0), (-6.0, 19.0), (6.0, 19.5)):
        torch((x, y, 0), 5.0 + rr.uniform(-0.4, 0.4))
    # barrels and crates by the shacks
    for (x, y, h, r) in ((-25.0, -4.0, 2.4, 0.95), (-24.0, -2.2, 2.0, 0.85), (24.8, 2.8, 2.4, 0.95), (13.5, -4.0, 2.2, 0.9)):
        barrel((x, y, 0), h, r)
    for (x, y, s, rz) in ((-14.0, 14.0, 2.2, 0.3), (-12.7, 15.4, 1.6, -0.2), (24.0, -2.0, 2.0, 0.5), (14.0, 15.0, 2.0, 0.6)):
        crate((x, y, s / 2), s, rz)
    # loot overflow near the gate inside: a broken chest and a stack of plates
    chest((-4.6, -14.0, 0), 0.7, 0.85)
    for k in range(5):
        plate((4.0, -11.8, 0.09 * k), 0.75 - 0.03 * k, 'srebro' if k % 2 else 'zloto_c', (0.04, 0.03, 0))
    goblet((4.9, -10.8, 0), 1.2, 'zloto', (0.0, 0, 0))
    goblet((3.2, -10.5, 0.3), 1.1, 'srebro', (math.pi / 2, 0, 0.6))
    crown((-13.6, 15.0, 2.2), 0.6, 0.45, 'blacha', (0, 0, 0.3))
    # a spade and pick leaning by the burrow (they dig)
    beam('drewno', (-5.4, 18.4, 0.0), (-5.0, 19.7, 4.6), 0.18)
    box('blacha', (-5.45, 18.2, 0.5), (0.9, 0.12, 1.1), (0.27, 0, 0))
    beam('drewno', (5.0, 18.6, 0.0), (4.7, 19.7, 4.0), 0.18)
    hull('metal', [(3.6, 19.6, 4.0), (5.8, 19.7, 4.1), (4.7, 19.7, 4.4), (3.6, 19.5, 3.9), (5.8, 19.6, 4.0)])
    # gold coins strewn along the paths (the thieves are careless)
    for k in range(16):
        t = k / 16
        x = 0.0 + rr.uniform(-1.6, 1.6)
        y = -22 + t * 22
        coin((x, y, 0.03))


# ================================================================ v02: the big camp (owner on v01: "very small; bigger,
# monsters inside"). ~125 x 113 studs. The v01 elements above are reused, placed and scaled with place(...); the
# palisade, the shack ring, the loot plaza, the den, the cookfire and the yard props are new.
# Layout (Blender, gate faces -Y):
#   gate + traps   gate (0, -45), passage 11 studs, spiked funnel inside, traps outside (y -49...-61)
#   lookouts       big perch west of the gate (-28, -33), small perch east (30, -36)
#   shack ring     10 shacks along the palisade, doors to the yard
#   cookfire       east (30, -12): cauldron, spit fire, log benches
#   storage        west (-30, -12): overloaded cart, barrels, washing line
#   loot plaza     centre-back: chief's throne (0, 10) facing the gate, coin mound behind, loot piles around
#   den            rock bank of the Kopiec closing the back (y > 38), big cave mouth (0, 41.5) + two small burrows
#   yard           open trodden ground x -22...22, y -38...2: room for many goblins to fight
EC, EA, EB = 0.0, 60.0, 44.0          # palisade ellipse: centre y, semi-axes
EYC = -1.0
GATE_Y = -45.0


def ell(t, k=1.0):
    return Vector((EA * k * math.cos(t), EYC + EB * k * math.sin(t), 0.0))


def pal_paths():
    """Two crooked polylines (left, right) from the gate posts round to the rock bank (y ~ 38)."""
    rr = random.Random(31)
    t0 = -math.pi / 2 - math.asin(6.4 / EA)
    t1 = -math.pi - math.asin((38.0 - EYC) / EB)
    n = 26
    left = []
    for i in range(n + 1):
        t = t0 + (t1 - t0) * i / n
        k = 1.0 + (rr.uniform(-0.025, 0.025) if 0 < i < n else 0.0)
        left.append(ell(t, k))
    right = [Vector((-p.x, p.y, 0)) + (Vector((rr.uniform(-0.6, 0.6), rr.uniform(-0.6, 0.6), 0)) if 0 < i < n else Vector())
             for i, p in enumerate(left)]
    return [left, right]


PAL2 = pal_paths()


def along(path, d):
    """Point and unit tangent at distance d along a polyline."""
    for i in range(len(path) - 1):
        L = (path[i + 1] - path[i]).length
        if d <= L + 1e-6:
            return path[i].lerp(path[i + 1], d / L), (path[i + 1] - path[i]).normalized()
        d -= L
    return path[-1], (path[-1] - path[-2]).normalized()


def plen(path):
    return sum((path[i + 1] - path[i]).length for i in range(len(path) - 1))


# junk-stuffed gaps: (path index, fraction along, kind)
GAPS2 = [(0, 0.22, 'door'), (1, 0.30, 'wheel'), (0, 0.55, 'shield'), (1, 0.62, 'tub'), (0, 0.82, 'wheel'),
         (1, 0.86, 'door')]


def palisade2():
    global G
    G = 'palisada'
    rr = random.Random(12)
    gaps = []
    for pi_, f, kind in GAPS2:
        p, t = along(PAL2[pi_], plen(PAL2[pi_]) * f)
        gaps.append((p, t, kind))
    for path in PAL2:
        total = plen(path)
        n = int(total / 1.42)
        for k in range(n + 1):
            p, tng = along(path, total * k / n)
            if any((p - g[0]).length < 1.7 for g in gaps):
                continue
            near_gate = k < 3
            h = rr.uniform(3.4, 5.0) + (1.2 if near_gate else 0)
            if rr.random() < 0.07:
                h *= 0.62
            r = rr.uniform(0.32, 0.45)
            lean = Vector((rr.uniform(-0.5, 0.5), rr.uniform(-0.5, 0.5), 0))
            top_ = p + lean + Vector((0, 0, h))
            limb('kora' if rr.random() < 0.7 else 'deski_s', p + Vector((0, 0, -0.4)), top_, r, r * 0.85, 4)
            tip = top_ + (top_ - p).normalized() * rr.uniform(0.7, 1.1)
            limb('sloj', top_ - (top_ - p).normalized() * 0.04, tip, r * 0.85, 0.0, 4)
        # rope lashing on the outside, every other segment
        for i in range(0, len(path) - 1, 2):
            a = path[i] + Vector((0, 0, 1.8))
            b = path[i + 1] + Vector((0, 0, 1.8))
            nrm = Vector((-(b - a).y, (b - a).x, 0)).normalized()
            out = nrm if nrm.dot(Vector(((a + b) / 2).xy.to_3d()) - Vector((0, EYC, 0))) > 0 else -nrm
            mid = (a + b) / 2 + out * 0.5 + Vector((0, 0, -0.35))
            beam('lina', a + out * 0.5, mid, 0.09)
            beam('lina', mid, b + out * 0.5, 0.09)
    for k, (p, t, kind) in enumerate(gaps):
        rz = math.atan2(t.y, t.x)
        if kind == 'door':
            with place((p.x, p.y, 0), rz=rz, ry=0.08 * (1 if k % 2 else -1)):
                boxr('farba_n' if k % 2 == 0 else 'farba_c', -1.3, 1.3, -0.12, 0.12, 0.0, 4.2)
                for zz in (0.8, 3.3):
                    boxr('rdza', -1.3, 0.2, -0.18, -0.12, zz - 0.12, zz + 0.12)
                boxr('lata_m', -0.9, 0.9, -0.17, -0.12, 1.5, 2.6)
        elif kind == 'wheel':
            with place((p.x, p.y, 1.75), rz=rz, rx=math.pi / 2, ry=0.15):
                wheel((0, 0, 0), 1.9, (0, 0, 0))
        elif kind == 'shield':
            with place((p.x, p.y, 1.9), rz=rz, rx=math.pi / 2 + 0.1):
                cyl('farba_c', (0, 0, -0.1), 1.6, 0.2, 10, 1.5)
                cyl('blacha', (0, 0, 0.1), 0.5, 0.25, 8, 0.25)
                box('lata_m', (0, 0, 0.12), (3.0, 0.4, 0.08), (0, 0, 0.7))
        else:
            with place((p.x, p.y, 0.0), rz=rz):
                cyl('blacha', (0, 0, 0.0), 1.3, 1.5, 9, 1.65)
                cyl('rdza', (0, 0, 1.4), 1.72, 0.14, 9)
    # tin cans hanging on the palisade here and there
    for path in PAL2:
        total = plen(path)
        for f in (0.1, 0.4, 0.7, 0.93):
            p, t = along(path, total * f)
            beam('lina', p + Vector((0, 0, 3.4)), p + Vector((0, 0, 2.7)), 0.06)
            cyl('blacha', p + Vector((0, 0, 2.1)), 0.24, 0.6, 6)


def cheval(c, rz, L=6.0, n=4):
    """Spiked barrier: a log with crossed sharpened stakes (funnel inside the gate)."""
    with place(c, rz=rz):
        limb('kora', (-L / 2, 0, 0.9), (L / 2, 0, 0.95), 0.3, 0.27, 5)
        for i in range(n):
            x = -L / 2 + 0.5 + (L - 1.0) * i / (n - 1)
            for s in (-1, 1):
                a = Vector((x, -s * 1.3, 0.0))
                b = Vector((x + 0.1, s * 1.5, 2.2))
                limb('kora', a, b, 0.14, 0.12, 4)
                limb('sloj', b, b + (b - a).normalized() * 0.6, 0.12, 0.0, 4)


def gate_zone():
    with place((0, -10.0, 0), s=1.4):
        gate()
    global G
    G = 'brama'
    # funnel of spiked barriers just inside the gate
    for x, y, rz in ((-10.5, -39.0, 0.35), (10.5, -39.0, -0.35), (-17.5, -35.0, 0.7), (17.5, -35.0, -0.7)):
        cheval((x, y, 0), rz)
    # a warning board on a stake in front of the gate (a tin crown painted with a cross-out: "ours")
    limb('kora', (7.8, -49.5, -0.3), (8.0, -49.6, 4.2), 0.16, 0.13, 4)
    with place((8.0, -49.8, 3.4), rz=0.1, ry=0.12):
        boxr('deski_c', -1.3, 1.3, -0.1, 0.1, -0.8, 0.8)
        crown((0, -0.12, -0.45), 0.55, 0.4, 'zloto_c', (math.pi / 2, 0, 0), gem=False)
    with place((0, -17.5, 0), s=1.15):
        traps()


def lookouts():
    with place((-14.35, -5.7, 0), s=1.3):          # v01 perch (-10.5, -21) -> (-28, -33), platform at 14.3
        lookout()
    with place((30.0, -36.0, 0), rz=0.6):
        with place((10.5, 21.0, 0)):                 # small perch east of the gate, platform at 11
            lookout()


def den():
    """The Kopiec bank: v01 bank scaled 1.6 (cave mouth 7.7 x 7.4 at y 39.5), filler rocks to the palisade ends,
    two small side burrows, a hanging lantern string, crates by the mouth."""
    with place((0, 8.0, 0), s=1.6):
        burrow()
    global G
    G = 'nora'
    rr = random.Random(55)
    # a continuous ridge along the back arc: taller towards the cave, dark rock with moss caps
    ridge = [(-46.0, 37.0, 6.0, 5.0, 6.5), (-38.5, 42.0, 7.0, 6.0, 8.5), (-30.0, 41.5, 6.5, 5.5, 8.0),
             (-27.0, 48.0, 8.5, 6.5, 11.0), (-18.0, 50.0, 9.0, 6.5, 13.5), (-9.0, 52.0, 9.0, 6.5, 15.5),
             (0.0, 53.0, 10.0, 6.5, 17.0), (9.5, 52.0, 9.0, 6.5, 15.0), (18.5, 50.0, 9.0, 6.5, 13.0),
             (27.5, 48.0, 8.5, 6.5, 11.5), (30.5, 41.5, 6.5, 5.5, 8.0), (39.0, 42.0, 7.0, 6.0, 8.5),
             (46.5, 37.0, 6.0, 5.0, 6.0), (-11.0, 44.5, 5.5, 4.0, 9.0), (11.5, 44.0, 5.5, 4.0, 8.5)]
    for k, (x, y, sx, sy, sz) in enumerate(ridge):
        rock('skala2' if k % 3 else 'skala', (x, y, 0.4 * sz - 0.6), (sx, sy, sz), 900 + k, 12, flat=0.4)
        rock('mech', (x + rr.uniform(-0.8, 0.8), y + 0.8, 0.4 * sz - 0.6 + sz * 0.56), (sx * 0.74, sy * 0.66, sz * 0.25),
             950 + k, 9, flat=0.3)
    # two small burrows (goblin-sized holes) left and right of the cave
    for x, y, rz in ((-17.0, 41.5, 0.25), (17.5, 41.8, -0.25)):
        with place((x, y, 0), rz=rz):
            hull('ziemia', [(px, py, pz) for px in (-2.4, 2.4) for py in (-0.6, 2.0) for pz in (0.0, 3.4)] + [(0, -0.2, 4.4)])
            hull('cien', [(px, -0.75, pz) for px in (-1.3, 1.3) for pz in (0.0, 2.4)] + [(0, -0.75, 3.1), (0, 0.4, 1.2)])
            beam('belki', (-1.6, -0.9, -0.1), (-1.5, -0.9, 3.0), 0.3, 0.36)
            beam('belki', (1.6, -0.9, -0.1), (1.5, -0.9, 3.1), 0.3, 0.36)
            beam('drewno', (-2.2, -0.95, 3.0), (2.3, -0.95, 3.2), 0.36, 0.42)
    # lantern string across the cave mouth
    a, b = Vector((-7.0, 38.6, 9.0)), Vector((7.0, 38.6, 9.4))
    mid = (a + b) / 2 + Vector((0, -0.4, -1.4))
    beam('lina', a, mid, 0.07)
    beam('lina', mid, b, 0.07)
    for t in (0.3, 0.7):
        p = a.lerp(mid, t * 2) if t < 0.5 else mid.lerp(b, (t - 0.5) * 2)
        lantern((p.x, p.y, p.z - 1.0), 0.6, True, 0.5)
    # crates and a coin trail into the cave
    for (x, y, s_, rz) in ((-9.5, 35.5, 2.2, 0.3), (-8.6, 33.4, 1.6, -0.4), (9.8, 35.0, 2.0, 0.5)):
        crate((x, y, s_ / 2), s_, rz)
    for k in range(10):
        coin((rr.uniform(-1.5, 1.5), 28.0 + k * 1.1, 0.03))


def plaza():
    """Loot plaza: v01 hoard scaled 1.3 (throne at (0, 10.3) facing the gate, coin mound behind) + loot piles around,
    gilded banner poles and torches ringing it."""
    with place((5.2, 3.0, 0), s=1.3):
        hoard()
    global G
    G = 'skarb'
    rr = random.Random(77)
    # second heap, west of the throne
    cx, cy = -13.0, 19.0
    for k, (dx, dy, rx_, ry_, h) in enumerate(((0, 0, 4.2, 3.4, 3.0), (2.6, -1.0, 2.2, 2.0, 1.6))):
        pts = []
        for i in range(8):
            a = 2 * math.pi * i / 8 + k
            pts.append((cx + dx + rx_ * math.cos(a), cy + dy + ry_ * math.sin(a), 0.0))
            pts.append((cx + dx + rx_ * 0.6 * math.cos(a + 0.3), cy + dy + ry_ * 0.6 * math.sin(a + 0.3), h * 0.6))
        pts.append((cx + dx, cy + dy, h))
        hull('zloto' if k == 0 else 'zloto_c', pts)
    goblet((cx - 1.0, cy - 0.8, 2.0), 1.4, 'srebro', (0.3, 0.2, 0))
    candlestick((cx + 0.6, cy + 0.4, 2.3), 2.6, 'zloto', False, (0.2, -0.3, 0))
    crown((cx - 0.2, cy + 0.2, 2.9), 0.7, 0.55, 'zloto', (0.3, 0.1, 0))
    plate((cx + 2.2, cy + 1.2, 1.6), 0.9, 'srebro', (1.0, 0.2, 0.4))
    chest((cx - 4.8, cy - 3.0, 0), 0.9, 1.1)
    chest((cx + 3.0, cy - 5.6, 0), -0.3, 0.9)
    for k, (x, y, s_) in enumerate(((-19.0, 14.0, 1.1), (-18.0, 16.4, 0.9), (-7.5, 25.5, 1.0))):
        sack((x, y, 0), s_, (0, 0, rr.uniform(0, 3)), 400 + k)
    # east: a stolen suit of armour on a stake (helmet + round shield), a rack of plates and goblets
    with place((18.0, 12.0, 0), rz=-0.5):
        limb('kora', (0, 0, -0.3), (0, 0, 5.0), 0.18, 0.15, 4)
        beam('kora', (-1.4, 0, 3.6), (1.4, 0, 3.7), 0.18)
        hull('blacha', [(x, y, z) for x in (-0.9, 0.9) for y in (-0.6, 0.6) for z in (2.0, 3.7)] + [(0, -0.75, 3.0)])
        cyl('blacha', (0, 0, 4.8), 0.62, 0.9, 8, 0.4)
        box('metal', (0, -0.6, 5.2), (0.9, 0.08, 0.16))
        cyl('farba_n', (1.5, -0.5, 2.8), 1.2, 0.16, 10, None, (math.pi / 2 - 0.2, 0, 0.2))
        cyl('zloto_c', (1.5, -0.66, 2.8), 0.35, 0.18, 6, 0.2, (math.pi / 2 - 0.2, 0, 0.2))
    chest((14.5, 6.5, 0), -0.8, 1.0)
    for k in range(4):
        plate((-8.0, 6.0, 0.09 * k), 0.8 - 0.04 * k, 'srebro' if k % 2 else 'zloto_c', (0.04, 0.03, 0))
    goblet((-7.0, 7.4, 0), 1.3, 'zloto')
    # banner poles: crooked poles with patchwork flags and a hammered gold disc (the camp's "coin" sign)
    for k, (x, y) in enumerate(((-9.0, 2.0), (9.5, 2.5), (-21.0, 22.0), (21.5, 21.0))):
        top_ = Vector((x + rr.uniform(-0.3, 0.3), y, 9.0))
        limb('kora', (x, y, -0.3), top_, 0.2, 0.15, 4)
        m = ('lata_r', 'lata_n', 'lata_z', 'lata_f')[k]
        hull(m, [top_ + Vector((0, 0, -0.3)), top_ + Vector((0, 0, -3.4)), top_ + Vector((2.6, 0.3, -0.6)),
                 top_ + Vector((2.3, 0.3, -2.8)), top_ + Vector((0.05, 0.08, -0.3)), top_ + Vector((2.6, 0.38, -0.6))])
        cyl('zloto', top_ + Vector((1.25, 0.5, -1.9)), 0.62, 0.1, 8, None, (math.pi / 2, 0, 0))
        crown(top_ + Vector((0, 0, 0.05)), 0.4, 0.3, 'blacha', (0, 0, 0), gem=False)
    # plaza torches (ring)
    G = 'drobiazgi'
    for (x, y) in ((-6.0, 3.0), (6.5, 3.5), (-17.0, 9.0), (17.0, 8.5), (-15.0, 28.0), (16.0, 29.0)):
        torch((x, y, 0), 5.4 + rr.uniform(-0.4, 0.4))


SHACKS2 = [  # (centre, L, W, H, seed, roof, door x, window, chimney, stilts)
    ((-47.0, -21.0), 8.0, 6.5, 5.0, 1, 'gable', 0.8, (-2.0, -1), (2.2, 1.6), 0.0),
    ((-51.5, -4.0), 9.0, 6.0, 5.4, 2, 'lean', -1.5, (2.0, -1), None, 0.0),
    ((-49.0, 12.5), 8.5, 6.5, 4.8, 3, 'gable', 1.0, (-2.2, -1), (-2.6, 1.5), 1.8),
    ((-39.5, 26.5), 7.5, 6.0, 4.9, 4, 'gable', -0.8, None, (2.0, -1.2), 0.0),
    ((-25.0, 32.5), 7.0, 5.5, 4.6, 5, 'lean', 0.6, (-1.8, -1), None, 0.0),
    ((47.5, -20.0), 8.5, 6.5, 5.2, 6, 'lean', 1.2, (-2.2, -1), None, 0.0),
    ((51.5, -3.0), 8.0, 6.5, 5.0, 7, 'gable', -0.9, (2.0, -1), (2.4, 1.6), 0.0),
    ((49.0, 13.0), 9.0, 6.5, 5.3, 8, 'gable', 0.9, (-2.4, -1), (-2.4, 1.4), 0.0),
    ((39.5, 27.0), 7.5, 6.0, 4.7, 9, 'gable', 0.0, None, None, 1.6),
    ((25.5, 32.5), 7.0, 5.5, 4.5, 10, 'lean', -0.7, (1.8, -1), None, 0.0),
]


def laundry(a, b, items):
    a, b = Vector(a), Vector(b)
    for p in (a, b):
        limb('kora', (p.x, p.y, -0.3), (p.x, p.y, p.z + 0.5), 0.16, 0.13, 4)
    mid = (a + b) / 2 + Vector((0, 0, -0.5))
    beam('lina', a, mid, 0.06)
    beam('lina', mid, b, 0.06)
    for t, m, kind in items:
        p = a.lerp(mid, t * 2) if t < 0.5 else mid.lerp(b, (t - 0.5) * 2)
        d = (b - a).normalized()
        with place(p, rz=math.atan2(d.y, d.x)):
            if kind == 'shirt':
                hull(m, [(sx * 0.7 * (1 if z == 0 else 0.86), sy * 0.05, z) for sx in (-1, 1) for sy in (-1, 1) for z in (0, -1.6)])
                for s in (-1, 1):
                    box(m, (s * 0.95, 0, -0.35), (0.5, 0.1, 0.7), (0, s * 0.4, 0))
            else:
                box(m, (0, 0, -0.5), (0.3, 0.1, 1.0))
                box(m, (0.2, 0, -1.0), (0.55, 0.1, 0.3))


def shacks2():
    global G
    G = 'chaty'
    tintsets = [('deski', 'deski_s', 'deski_c'), ('deski_s', 'deski_z', 'deski'), ('deski_z', 'deski', 'deski_c'),
                ('deski_c', 'deski_s', 'deski_z')]
    patchsets = [('lata_z', 'blacha', 'lata_m'), ('rdza', 'lata_f', 'blacha'), ('lata_m', 'lata_n', 'rdza'),
                 ('blacha', 'lata_r', 'lata_z')]
    for i, ((x, y), L, W, H, seed, roof, dx, win, chim, st) in enumerate(SHACKS2):
        x *= 0.94 if abs(x) > 40 else 1.0
        d = Vector((-x, 4.0 - y)).normalized()           # doors face the yard / plaza
        rz = math.atan2(d.x, -d.y)
        with place((x, y, 0), rz=rz, ry=(0.035 if i % 2 else -0.03)):
            shack(L, W, H, seed, roof, 0.75 if i % 4 != 3 else 0.9, tintsets[i % 4], dx, win, patchsets[(i * 3) % 4], chim, st)
    laundry((-44.0, -13.5, 4.6), (-45.5, -6.5, 4.2), ((0.2, 'ubranie_c', 'shirt'), (0.45, 'lata_n', 'sock'),
                                                      (0.62, 'ubranie_b', 'shirt'), (0.82, 'lata_m', 'sock')))
    laundry((43.0, 19.0, 4.4), (33.0, 23.5, 4.8), ((0.25, 'lata_f', 'sock'), (0.5, 'ubranie_b', 'shirt'),
                                                   (0.75, 'lata_r', 'sock')))


def cookfire():
    """Cookfire: v01 cauldron moved to (30, -12) + a spit over a second fire (turnips and a string of mushrooms),
    log benches and a woodpile."""
    with place((39.5, -6.0, 0)):
        cauldron()
    global G
    G = 'kociol'
    cx, cy = 37.5, -2.5
    for k in range(7):
        a = k * 2 * math.pi / 7
        rock('kamien2' if k % 2 else 'kamien', (cx + 1.6 * math.cos(a), cy + 1.6 * math.sin(a), 0.15), (0.5, 0.42, 0.35), 980 + k, 8)
    cyl('popiol', (cx, cy, 0.0), 1.3, 0.1, 8)
    flame((cx, cy, 0.15), 1.0)
    flame((cx + 0.5, cy - 0.3, 0.15), 0.7)
    light((cx, cy, 2.2), 700, (1.0, 0.5, 0.2))
    for s in (-1, 1):  # Y-forks
        limb('kora', (cx + s * 2.3, cy, -0.3), (cx + s * 2.3, cy, 2.6), 0.14, 0.12, 4)
        limb('kora', (cx + s * 2.3, cy, 2.4), (cx + s * 2.6, cy, 3.1), 0.1, 0.08, 4)
        limb('kora', (cx + s * 2.3, cy, 2.4), (cx + s * 2.0, cy, 3.1), 0.1, 0.08, 4)
    beam('metal', (cx - 3.0, cy, 2.75), (cx + 3.0, cy, 2.75), 0.1)
    beam('drewno', (cx + 3.0, cy, 2.75), (cx + 3.4, cy - 0.8, 2.2), 0.12)
    for k in range(4):
        cyl('rzepa', (cx - 1.4 + k * 0.95, cy, 2.45), 0.38, 0.6, 5, 0.3)
    for k in range(3):
        cyl('liscie2', (cx - 0.9 + k * 0.95, cy, 2.55), 0.34, 0.5, 6, 0.1)
    # log benches
    for (x, y, rz) in ((26.0, -5.0, 0.9), (34.0, -18.0, 0.2), (41.0, 1.5, -0.3), (24.0, -15.5, -0.6)):
        with place((x, y, 0.5), rz=rz):
            limb('kora', (-1.8, 0, 0), (1.8, 0, 0), 0.5, 0.45, 6)
    # woodpile
    with place((42.5, -11.0, 0), rz=-0.4):
        for j, (y, z) in enumerate(((-0.9, 0.35), (0, 0.35), (0.9, 0.35), (-0.45, 1.05), (0.45, 1.05), (0, 1.75))):
            limb('drewno' if j % 2 else 'kora', (-1.6, y, z), (1.6, y, z), 0.36, 0.36, 5)
        for s in (-1, 1):
            limb('kora', (s * 1.2, -1.5, -0.2), (s * 1.2, -1.5, 2.0), 0.1, 0.09, 4)
            limb('kora', (s * 1.2, 1.5, -0.2), (s * 1.2, 1.5, 2.0), 0.1, 0.09, 4)


def storage():
    """West storage: the v01 overloaded cart, barrels, crates."""
    with place((-40.5, 4.0, 0)):
        cart()


def props2():
    global G
    G = 'drobiazgi'
    rr = random.Random(14)
    for (x, y) in ((-7.0, -38.0), (7.0, -38.5), (-22.0, -18.0), (22.0, -24.0), (-36.0, 4.0), (36.0, 8.0),
                   (-31.0, 20.0), (31.0, 21.0), (0.0, 34.0)):
        torch((x, y, 0), 5.2 + rr.uniform(-0.4, 0.4))
    for (x, y, h, r) in ((-41.0, -14.0, 2.4, 0.95), (-40.0, -12.0, 2.0, 0.85), (-44.0, 3.5, 2.4, 0.95),
                         (45.0, 3.5, 2.4, 0.95), (43.5, 5.4, 2.0, 0.85), (-34.0, 30.0, 2.2, 0.9), (33.0, 31.0, 2.2, 0.9),
                         (-20.5, -30.5, 2.2, 0.9), (44.0, -27.5, 2.2, 0.9)):
        barrel((x, y, 0), h, r)
    for (x, y, s, rz) in ((-42.0, 19.0, 2.2, 0.3), (-41.0, 21.4, 1.6, -0.2), (42.5, 19.5, 2.0, 0.5), (-31.0, -24.0, 2.0, 0.4),
                          (-29.5, -22.2, 1.5, 0.1), (41.0, -6.5, 1.8, -0.3)):
        crate((x, y, s / 2), s, rz)
    # loot overflow by the gate: a broken chest, a stack of plates
    chest((-11.5, -30.0, 0), 0.7, 0.85)
    for k in range(5):
        plate((12.0, -30.5, 0.09 * k), 0.75 - 0.03 * k, 'srebro' if k % 2 else 'zloto_c', (0.04, 0.03, 0))
    goblet((13.0, -29.4, 0), 1.2, 'zloto', (0.0, 0, 0))
    # coins strewn along the main path and to the side zones (careless thieves)
    for k in range(26):
        coin((rr.uniform(-2.0, 2.0), -42.0 + k * 1.65, 0.03))
    for k in range(12):
        t = k / 12
        coin((-8.0 - t * 22.0 + rr.uniform(-1, 1), -14.0 + t * 4 + rr.uniform(-1, 1), 0.03))
        coin((8.0 + t * 20.0 + rr.uniform(-1, 1), -14.0 + t * 2 + rr.uniform(-1, 1), 0.03))
    # a spade and pick leaning by the cave
    beam('drewno', (-6.4, 36.6, 0.0), (-6.0, 37.9, 4.6), 0.18)
    box('blacha', (-6.45, 36.4, 0.5), (0.9, 0.12, 1.1), (0.27, 0, 0))
    beam('drewno', (6.4, 36.6, 0.0), (6.1, 37.7, 4.0), 0.18)
    hull('metal', [(5.0, 37.6, 4.0), (7.2, 37.7, 4.1), (6.1, 37.7, 4.4), (5.0, 37.5, 3.9), (7.2, 37.6, 4.0)])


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
    """Stand-ins for the render: ~38 goblins around the yard so the owner sees monsters inside and the scale."""
    global G
    G = 'ctx'
    k = [0]

    def g(x, y, rz, *a, **kw):
        k[0] += 1
        kw.setdefault('seed', k[0])
        goblin((x, y, kw.pop('z', 0.0)), rz, *a, **kw)

    def face(x, y, tx, ty):
        return math.atan2(tx - x, -(ty - y))
    # gate guards with spears, two by the funnel
    g(-4.2, -48.5, face(-4.2, -48.5, 0, -70), 'stand', 'spear')
    g(4.4, -48.2, face(4.4, -48.2, 0, -70), 'stand', 'spear')
    g(-13.0, -36.0, face(-13, -36, 0, -50), 'stand', 'club')
    # lookouts
    g(-28.0, -33.0, 0.3, 'stand', None, z=15.2)
    g(29.6, -34.2, 0.6, 'stand', None, z=11.2)
    # yard: a pack charging the player (player figure at (1.5, -27) in the gate shot)
    for i, (x, y) in enumerate(((-3.5, -20.0), (4.5, -18.5), (0.5, -15.5), (8.5, -22.5), (-7.5, -23.5), (-1.0, -11.0))):
        g(x, y, face(x, y, 1.5, -27.0), 'charge', ('dagger', 'club', 'spear')[i % 3])
    # yard: more goblins milling about, a pair sparring
    for i, (x, y, rz) in enumerate(((-16.0, -8.0, 0.4), (-12.5, -6.0, 3.6), (14.0, -4.0, -1.0), (17.5, -2.5, 2.1),
                                    (-4.0, -2.0, 1.2), (10.0, -32.0, 2.8))):
        g(x, y, rz, 'charge' if i < 4 else 'stand', ('dagger', 'club')[i % 2])
    # plaza: the chief on the throne, goblins on and around the heap, one carrying a sack to the cave
    g(0.0, 10.6, 0.0, 'sit', None, s=1.25, chief=True, z=4.3)
    g(5.5, 15.2, 2.6, 'stand', None, z=2.2)
    g(10.5, 13.0, 3.6, 'stand', 'dagger')
    g(-10.5, 14.5, 3.4, 'stand', None)
    g(-14.5, 15.0, 0.4, 'carry', None)
    g(2.0, 30.5, 0.1, 'carry', None)
    g(-4.0, 6.0, 2.9, 'stand', 'spear')
    g(4.2, 6.2, 3.4, 'stand', 'spear')
    # cookfire
    for i, (x, y) in enumerate(((27.0, -9.5), (33.0, -9.0), (29.5, -16.0), (35.5, -5.5), (39.5, -2.0))):
        g(x, y, face(x, y, 30.0, -12.0), 'sit' if i in (1, 4) else 'stand', 'dagger' if i == 2 else None)
    # storage / cart
    g(-33.0, -9.0, 1.9, 'carry', None)
    g(-27.5, -13.5, 0.5, 'stand', 'club')
    # shack ring
    for i, (x, y) in enumerate(((-40.0, -19.0), (-44.0, -3.0), (-41.5, 10.5), (42.0, -18.0), (44.0, -1.0), (41.5, 11.5),
                                (-34.0, 24.0), (33.5, 24.5))):
        g(x, y, face(x, y, 0, 0) + rr_off(i), 'stand', ('dagger', None, 'club')[i % 3])
    # den: two at the cave mouth, one peeking from a small burrow
    g(-2.5, 35.5, 0.3, 'stand', 'spear')
    g(3.0, 36.0, -0.2, 'stand', 'club')
    g(-17.0, 39.6, 0.2, 'stand', None)
    return k[0]


def rr_off(i):
    return (-0.5, 0.3, 0.0, 0.5, -0.3, 0.2, 0.0, -0.2)[i % 8]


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
    org = Vector(((min(xs) + max(xs)) / 2, (min(ys) + max(ys)) / 2, max(0.0, min(zs)))) if g != 'ctx' else Vector()
    bmesh.ops.translate(out, verts=out.verts, vec=-org)
    name = ('oboz_' if g != 'ctx' else 'ctx_') + g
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
    sc.view_settings.exposure = float(arg('--exposure', '0.35'))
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
        ((34.0, -112.0, 30.0), (0.0, -4.0, 0.0), 31),      # (1) approach across the meadow, traps before the gate
        ((78.0, -100.0, 78.0), (0.0, 2.0, 0.0), 30),        # (2) 3/4 game camera, whole camp
        ((-2.2, -41.0, 6.0), (0.8, 0.0, 3.4), 22),         # (3) player eye in the gate, 5-stud figure, goblins charging
    ]
    only = [int(c) for c in arg('--shots', '123')]
    for i, (loc, tgt, lens) in enumerate(shots, 1):
        if i not in only:
            continue
        cam.location = loc
        look_at(cam, tgt)
        cam.data.lens = lens
        cam.data.clip_end = 3000
        sc.render.filepath = os.path.join(HERE, '%s_%d.png' % (VER, i))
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
    placed = []
    for k in range(300):  # darker trodden patches (irregular), never overlapping (coplanar overlaps render black)
        px, py = rr.uniform(-40, 40), rr.uniform(-36, 28)
        rx_, ry_ = rr.uniform(3.0, 6.5), rr.uniform(2.2, 4.5)
        if any(abs(px - qx) < rx_ + qrx + 0.6 and abs(py - qy) < ry_ + qry + 0.6 for qx, qy, qrx, qry in placed):
            continue
        if (px / 54) ** 2 + ((py + 1) / 38) ** 2 > 0.8 or len(placed) >= 22:
            continue
        placed.append((px, py, rx_, ry_))
        a0 = rr.uniform(0, 6.28)
        hull('c_dirt2', [(px + rx_ * math.cos(a0 + j * 0.9) * rr.uniform(0.75, 1.0), py + ry_ * math.sin(a0 + j * 0.9) * rr.uniform(0.75, 1.0), z)
                         for j in range(7) for z in (-0.3, -0.012)])
    # the Kopiec: grassy hill rising behind the rock bank, gentle swells around
    hull('c_hill', [(90 * math.cos(a), 74 + 34 * math.sin(a), -1.0) for a in [j * 2 * math.pi / 14 for j in range(14)]] +
         [(60 * math.cos(a), 74 + 18 * math.sin(a), 22 + 4 * math.cos(3 * a)) for a in [j * 2 * math.pi / 10 + 0.2 for j in range(10)]] +
         [(-20.0, 78.0, 30.0), (14.0, 76.0, 32.0)])
    for k in range(16):  # trees on the Kopiec
        x = -62 + k * 8.2 + rr.uniform(-2, 2)
        y = 66 + rr.uniform(0, 16)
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
    # 5-stud figure (player) just inside the gate, facing the charging goblins
    G = 'ctx'
    with place((1.5, -27.0, 0), rz=0.1):
        boxr('c_man', -0.55, -0.05, -0.3, 0.3, 0, 2.2)
        boxr('c_man', 0.05, 0.55, -0.3, 0.3, 0, 2.2)
        boxr('c_man', -0.65, 0.65, -0.38, 0.38, 2.2, 4.0)
        boxr('c_man', -1.0, -0.68, -0.3, 0.3, 2.0, 3.9)
        boxr('c_man', 0.68, 1.0, -0.3, 0.3, 2.0, 3.9)
        box('c_man', (0, 0, 4.5), (0.8, 0.8, 1.0))
        beam('g_blade', (0.85, 0.1, 2.1), (1.1, 1.6, 4.4), 0.12, 0.3)


def main():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    palisade2()
    gate_zone()
    lookouts()
    den()
    plaza()
    shacks2()
    cookfire()
    storage()
    props2()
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
        build_group('ctx', BM['ctx'], ctxc)
        render_all()


main()
