"""Farma na Łąkach v01 (swiat.farma-lak): the Meadow Farmstead of Szepczące Łąki (lvl 1-20), Bartosz's farm.

A lived-in starter farmstead troubled by monsters. Around an open packed-earth yard (left free for players and the
farmer): a big two-storey timber-frame farmhouse (stone plinth, plastered ground floor, jettied upper floor, framing
of posts and single-direction braces only, glowing windows with vertical mullions and shutters, flower boxes, a
porch with a lantern, a stone chimney) under a thick thatched roof; a tall plank barn with big double doors (one leaf
open on a hay-filled threshing floor) and an open hayloft door full of hay; a granary on stone staddle mushrooms; a
chicken coop on legs with a wattle run and hens; a pigsty with a mud pen and pigs; a roofed well (bucket standing on
the rim, nothing hangs); a hay cart, round and square hay bales, a woodpile, troughs, barrels and sacks. A path
comes from the road in the south between a wheat field and a mown hay meadow (both behind rail fences, a gate frame
of two posts and a plank), the vegetable garden west of the yard (cabbages, carrots, pumpkins, beans) with
scarecrows (forked pole, sack body, hat, arms hanging down, never a T), an apple orchard and straw beehives north of
the house, and in the north-west the trampled corner where rabbits, boars and goblins raid the crops: torn and
flattened fence, trampled beds, rabbit burrows, boar wallow and dug earth, a goblin's dropped sack and broken basket.

Units: 1 Blender unit = 1 stud. Origin = centre of the yard at ground level. The approach (path from the merchant
road) comes from -Y (game +Z). Blender Z up, the GLB is Y up. One object per element group (farma_<group>), each with
its own material slots, object origin = bottom centre; the 1-stud marker cube `world_meadow_farm_01__ref` sits at the
scene origin.

    /tmp/bpyenv/bin/python build.py --ver v01 [--no-render] [--samples 24] [--shots 1234]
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
REF = 'world_meadow_farm_01'

PAL = {
    # ground
    'trawa': '#62904C', 'trawa2': '#5F8A4A', 'trawa_c': '#476B3C', 'klepisko': '#7E6B50', 'sciezka': '#6E5C45',
    'gleba': '#5F4A36', 'gleba2': '#4E3D2D', 'bloto': '#4A3B2C', 'kaluza': '#3A3A34', 'czern': '#14110F',
    'stern': '#A9A862', 'stern2': '#B8A65E',
    # crops
    'pszenica': '#D4B25A', 'pszenica2': '#E3C877', 'kapusta': '#7FA05A', 'kapusta2': '#9BBA6E', 'nac': '#4E8A3A',
    'marchew': '#D07A32', 'dynia': '#D88A2E', 'dynia2': '#B86A22', 'fasola': '#3F6E35', 'zdeptane': '#8A8A4E',
    'siano': '#D2B866', 'siano2': '#B89C4E', 'siano3': '#C4A85A',
    # buildings
    'tynk': '#E6DCC4', 'tynk2': '#D8CCB0', 'belki': '#3B2A1F', 'deski': '#8A6240', 'drewno': '#6E4A2E',
    'stodola': '#7A4A32', 'stodola2': '#6A3E2A', 'drzwi': '#2E2017', 'okiennice': '#2F5A4E', 'okno': '#F4B862',
    'strzecha': '#A68C55', 'strzecha2': '#8C7444', 'strzecha_l': '#7D6738', 'gont': '#4B3A35', 'gont_l': '#362A26',
    'kamien': '#8E8C88', 'kamien2': '#A7A49D', 'k_dark': '#5E5C59', 'wnetrze': '#1E1712',
    'kwiat': '#E8D27A', 'kwiat2': '#D86A6A', 'kwiat3': '#E6C8D2', 'lisc': '#4E7A3A',
    # props
    'metal': '#1E1E22', 'ogien': '#FFB35C', 'lina': '#A8926A', 'worek': '#B9A27A', 'worek2': '#9E8A64',
    'beczka': '#6E5238', 'obrecz': '#2E2A28', 'kora': '#4A3A2E', 'sloj': '#C9A574', 'wiklina': '#8A7048',
    'kapelusz': '#7A6438', 'szmata': '#6E7E9A', 'szmata2': '#9A5A44', 'woda': '#3E6F7A',
    # orchard, hives, animals
    'pien': '#5A4230', 'korona': '#3F6E35', 'korona2': '#4E7E3E', 'korona3': '#5E8A44', 'jablko': '#C0392B',
    'jablko2': '#D9A23A', 'ul': '#C9A55E', 'ul2': '#A8873E', 'kura': '#EDE6D6', 'grzebien': '#B83A2E',
    'swinia': '#D9A08E', 'swinia2': '#B88070', 'dziob': '#E0A030',
}
EMIT = {'okno': 2.2, 'ogien': 3.0}
ROUGH = {'woda': 0.1, 'kaluza': 0.15, 'metal': 0.5, 'jablko': 0.5, 'bloto': 0.55}
METAL = {'metal': 0.5}
CTX = {'c_grass': '#62904C', 'c_grass2': '#5A8546', 'c_hill': '#5A8448', 'c_hill2': '#527A42', 'c_far': '#4A5A6E',
       'c_far2': '#3E4C60', 'c_tree': '#2B4C35', 'c_tree2': '#24442F', 'c_tree3': '#3F6136', 'c_trunk': '#3B2A1F',
       'c_road': '#7E6B50', 'c_man': '#3C4560', 'c_rock': '#6C7178'}
ALLPAL = dict(PAL, **CTX)

R = random.Random(20261222)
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


def jar(c, s=1.0, rot=(0, 0, 0), m='dzban', broken=False, seed=0):
    """Clay water jar: fat belly, narrow neck, lip; broken = lower half with jagged rim."""
    M = mtx(c, rot)
    rr = random.Random(seed)
    prof = [(0, 0.45), (0.35, 0.85), (1.0, 1.0), (1.6, 0.8), (2.05, 0.38), (2.45, 0.32), (2.6, 0.45)]
    n = 7
    rings = []
    for z, r in prof:
        rings.append([(r * s * math.cos(2 * math.pi * (i + 0.5) / n), r * s * math.sin(2 * math.pi * (i + 0.5) / n), z * s)
                      for i in range(n)])
    if broken:
        top = [(p[0], p[1], s * rr.uniform(0.7, 1.3)) for p in rings[2]]
        hull(m, rings[0] + rings[1] + top, M)
        hull('dzban_c', [(p[0] * 0.92, p[1] * 0.92, p[2] + 0.02) for p in rings[1]], M)
        return
    for a, b_ in ((0, 2), (2, 4)):
        hull(m, [p for r_ in rings[a:b_ + 1] for p in r_], M)
    hull('dzban2', rings[4] + rings[5] + rings[6], M)
    hull('dzban_c', [(p[0] * 0.6, p[1] * 0.6, p[2] + 0.03) for p in rings[6]], M)


def shard(c, s, seed, m='dzban'):
    rr = random.Random(seed)
    hull(m, [(c[0] + rr.uniform(-s, s), c[1] + rr.uniform(-s, s), c[2] + rr.uniform(0, 0.12)) for _ in range(5)])


def wheel(c, r, rot, m='drewno', spokes=6, broken=0):
    """Cart wheel: rim segments + hub + spokes; broken = number of missing rim segments/spokes."""
    M = mtx(c, rot)
    n = 10
    for i in range(n - broken):
        a0, a1 = 2 * math.pi * i / n, 2 * math.pi * (i + 1) / n
        hull(m, [((r - dr) * math.cos(a), (r - dr) * math.sin(a), dz) for a in (a0, a1) for dr in (0, 0.32)
                 for dz in (-0.2, 0.2)], M)
    hull('belki', [(0.42 * math.cos(2 * math.pi * i / 6), 0.42 * math.sin(2 * math.pi * i / 6), dz)
                   for i in range(6) for dz in (-0.35, 0.35)], M)
    for i in range(spokes - (1 if broken else 0)):
        a = 2 * math.pi * (i + 0.3) / spokes
        hull('belki', [(rr_ * math.cos(a) + dx, rr_ * math.sin(a) + dy, dz) for rr_ in (0.35, r - 0.2)
                       for dx, dy in ((-0.07 * math.sin(a), 0.07 * math.cos(a)), (0.07 * math.sin(a), -0.07 * math.cos(a)))
                       for dz in (-0.09, 0.09)], M)




# ---------------------------------------------------------------- small helpers
def ground_poly(m, pts, z=0.06):
    poly(m, [(x, y, z) for x, y in pts])


def ellipse_pts(cx, cy, rx, ry, n, seed, jit=0.08, rot=0.0):
    rr = random.Random(seed)
    out = []
    for i in range(n):
        a = 2 * math.pi * i / n
        k = 1 + rr.uniform(-jit, jit)
        x, y = rx * k * math.cos(a), ry * k * math.sin(a)
        out.append((cx + x * math.cos(rot) - y * math.sin(rot), cy + x * math.sin(rot) + y * math.cos(rot)))
    return out


def slab(m, x0, x1, y0, y1, h=0.12, z=0.0):
    boxr(m, x0, x1, y0, y1, z, z + h)


def plate(m, pts, h, z=0.0):
    """Extruded flat polygon (convex)."""
    hull(m, [(x, y, z) for x, y in pts] + [(x, y, z + h) for x, y in pts])


def gable_slab(m, x0, x1, ye, ze, yr, zr, th):
    """One roof slope as a slab: eave line (ye, ze) to ridge line (yr, zr), along x from x0 to x1, thickness th up."""
    hull(m, [(x, y, z + dz) for x in (x0, x1) for (y, z) in ((ye, ze), (yr, zr)) for dz in (0, th)])


def thatch_roof(x0, x1, y0, y1, ze, zr, ov=1.8, gov=1.2, th=1.1, along='x', m='strzecha', bands=True):
    """Thatched gable roof, ridge along x (or y): slopes, darker eave rolls, ridge roll, two stepped bands."""
    if along == 'y':
        with place(((x0 + x1) / 2, (y0 + y1) / 2, 0), rz=math.pi / 2):
            thatch_roof(-(y1 - y0) / 2, (y1 - y0) / 2, -(x1 - x0) / 2, (x1 - x0) / 2, ze, zr, ov, gov, th, 'x', m, bands)
        return
    ym = (y0 + y1) / 2
    half = (y1 - y0) / 2
    s = (zr - ze) / half
    for sg in (-1, 1):
        ye = ym + sg * (half + ov)
        zee = ze - ov * s
        gable_slab(m, x0 - gov, x1 + gov, ye, zee, ym, zr, th)
        # eave roll
        hull('strzecha_l', [(x, ye + sg * dy, zee + dz) for x in (x0 - gov - 0.1, x1 + gov + 0.1)
                            for dy, dz in ((0.25, -0.15), (0.25, th + 0.1), (-0.8, th + 0.6), (-0.8, -0.05))])
        if bands:
            for t in (0.36, 0.68):
                yb = ye + (ym - ye) * t
                zb = zee + (zr - zee) * t
                hull('strzecha2', [(x, yb + sg * dy, zb + th + dz) for x in (x0 - gov + 0.05, x1 + gov - 0.05)
                                   for dy, dz in ((0.0, -0.02), (0.0, 0.35), (-1.1, 0.35 + 1.1 * s), (-1.1, 1.1 * s - 0.02))])
    # ridge roll
    hull('strzecha_l', [(x, ym + 1.1 * math.cos(a), zr + th - 0.2 + 0.9 * math.sin(a)) for x in (x0 - gov - 0.2, x1 + gov + 0.2)
                        for a in (0, 0.8, 1.57, 2.34, 3.14)] + [(x, ym, zr) for x in (x0 - gov - 0.2, x1 + gov + 0.2)])


def shingle_roof(x0, x1, y0, y1, ze, zr, ov=1.8, gov=1.0, th=0.7, along='x', m='gont', rows=5):
    if along == 'y':
        with place(((x0 + x1) / 2, (y0 + y1) / 2, 0), rz=math.pi / 2):
            shingle_roof(-(y1 - y0) / 2, (y1 - y0) / 2, -(x1 - x0) / 2, (x1 - x0) / 2, ze, zr, ov, gov, th, 'x', m, rows)
        return
    ym = (y0 + y1) / 2
    half = (y1 - y0) / 2
    s = (zr - ze) / half
    for sg in (-1, 1):
        ye = ym + sg * (half + ov)
        zee = ze - ov * s
        gable_slab(m, x0 - gov, x1 + gov, ye, zee, ym, zr, th)
        for k in range(rows):
            t = (k + 0.15) / rows
            yb = ye + (ym - ye) * t
            zb = zee + (zr - zee) * t
            hull('gont_l', [(x, yb + sg * dy, zb + th + dz) for x in (x0 - gov, x1 + gov)
                            for dy, dz in ((0.0, -0.02), (0.0, 0.22), (-0.9, 0.22 + 0.9 * s), (-0.9, 0.9 * s - 0.02))])
        boxr('belki', x0 - gov, x1 + gov, ye - 0.15, ye + 0.15, zee - 0.35, zee + th) if sg < 0 else \
            boxr('belki', x0 - gov, x1 + gov, ye - 0.15, ye + 0.15, zee - 0.35, zee + th)
    hull('gont_l', [(x, ym + dy, zr + th + dz) for x in (x0 - gov - 0.1, x1 + gov + 0.1)
                    for dy, dz in ((-0.9, -0.5), (0.9, -0.5), (0, 0.45))])


def gable_tri(m, x, y0, y1, z0, z1, th=0.6, sgn=1):
    """Triangular gable wall in the plane x = const, from y0..y1 at z0 up to the apex z1."""
    ym = (y0 + y1) / 2
    pts = []
    for dx in (0, sgn * th):
        pts += [(x + dx, y0, z0), (x + dx, y1, z0), (x + dx, ym, z1)]
    hull(m, pts)


def facade(L, z0, z1, opens, step=3.2, brace=True, flower=False, mats=('belki', 'okiennice')):
    """Timber framing on a wall face in local coordinates: the wall surface is y = 0 from x -L/2..L/2, outward -y.
    Only vertical posts, sill/wall plates and braces all leaning the same way (no X, no crossing).
    opens: (cx, w, zb, zt, kind) with kind 'win' / 'door' / 'gap'."""
    tm, sm = mats
    T = 0.62
    boxr(tm, -L / 2 - 0.2, L / 2 + 0.2, -0.32, 0.02, z0, z0 + T)
    boxr(tm, -L / 2 - 0.2, L / 2 + 0.2, -0.32, 0.02, z1 - T, z1)
    za, zb_ = z0 + T, z1 - T
    sides = []
    for cx, w, b, t, kind in opens:
        sides += [cx - w / 2 - T / 2, cx + w / 2 + T / 2]
    n = max(2, round(L / step))
    xs = [-L / 2 + T / 2 + i * (L - T) / n for i in range(n + 1)]
    keep = []
    for x in xs:
        ok = True
        for cx, w, b, t, kind in opens:
            if cx - w / 2 - T * 1.6 < x < cx + w / 2 + T * 1.6:
                ok = False
        if ok:
            keep.append(x)
    posts = sorted(set([round(v, 3) for v in keep + sides]))
    for x in posts:
        boxr(tm, x - T / 2, x + T / 2, -0.3, 0.0, za, zb_)
    if brace:
        bays = list(zip(posts[:-1], posts[1:]))
        for (xa, xb) in (bays[0], bays[-1]):
            if xb - xa < 1.6:
                continue
            busy = any(xa - 0.1 < cx < xb + 0.1 for cx, w, b, t, k in opens)
            if busy:
                continue
            hull(tm, [(x, y, z) for (x, z) in ((xa + T / 2, za), (xa + T / 2 + 0.8, za), (xb - T / 2 - 0.8, zb_), (xb - T / 2, zb_))
                  for y in (-0.26, -0.02)])
    for cx, w, b, t, kind in opens:
        x0, x1 = cx - w / 2, cx + w / 2
        if kind == 'win':
            boxr(tm, x0, x1, -0.3, 0.0, t, t + 0.45)          # lintel between the posts
            boxr(tm, x0 - 0.1, x1 + 0.1, -0.55, 0.0, b - 0.4, b)  # sill
            boxr('okno', x0, x1, -0.08, 0.15, b, t)
            boxr(tm, cx - 0.11, cx + 0.11, -0.22, 0.0, b, t)  # one vertical mullion, no transom
            for sg in (-1, 1):
                xa = cx + sg * (w / 2 + T)
                boxr(sm, min(xa, xa + sg * w * 0.55), max(xa, xa + sg * w * 0.55), -0.5, -0.32, b - 0.05, t + 0.05)
            if flower:
                boxr('deski', x0 - 0.2, x1 + 0.2, -1.2, -0.5, b - 1.2, b - 0.45)
                for k in range(4):
                    blob(('kwiat', 'lisc', 'kwiat2', 'lisc')[k], (x0 + (k + 0.5) * w / 4, -0.85, b - 0.3), (0.42, 0.35, 0.35), k + int(cx * 7), 6)
        elif kind == 'door':
            boxr(tm, x0, x1, -0.3, 0.0, t, t + 0.6)
            boxr('drzwi', x0, x1, -0.12, 0.15, b, t)
            for k in range(1, 3):
                boxr('belki', x0 + k * w / 3 - 0.06, x0 + k * w / 3 + 0.06, -0.18, 0.0, b + 0.2, t - 0.1)
            boxr('metal', x1 - 0.7, x1 - 0.45, -0.3, -0.1, (b + t) / 2 - 0.15, (b + t) / 2 + 0.15)


# ---------------------------------------------------------------- the farmhouse
HX0, HX1, HY0, HY1 = 12.0, 40.0, 13.5, 26.5


def farmhouse():
    global G
    G = 'dom'
    L, D = HX1 - HX0, HY1 - HY0
    cx = (HX0 + HX1) / 2
    # plinth, ground floor, jettied upper floor
    boxr('kamien', HX0 - 0.4, HX1 + 0.4, HY0 - 0.4, HY1 + 0.4, -0.5, 1.2)
    for k in range(9):
        boxr('k_dark' if k % 2 else 'kamien2', HX0 - 0.45 + k * 3.2, HX0 - 0.45 + k * 3.2 + 1.6, HY0 - 0.5, HY0 - 0.38, 0.2, 0.9)
    boxr('tynk', HX0, HX1, HY0, HY1, 1.2, 9.4)
    boxr('belki', HX0 - 0.3, HX1 + 0.3, HY0 - 1.3, HY1 + 1.3, 9.4, 10.0)       # floor frame / jetty sill
    for k in range(14):                                                    # joist ends under the jetty
        x = HX0 + 0.8 + k * (L - 1.6) / 13
        boxr('belki', x - 0.3, x + 0.3, HY0 - 1.2, HY0, 8.9, 9.4)
        boxr('belki', x - 0.3, x + 0.3, HY1, HY1 + 1.2, 8.9, 9.4)
    boxr('tynk2', HX0, HX1, HY0 - 1.0, HY1 + 1.0, 10.0, 17.2)
    # framing and windows
    with place((cx, HY0, 0)):
        facade(L, 1.2, 9.4, [(-10.5, 2.6, 3.6, 7.2, 'win'), (-5.0, 2.6, 3.6, 7.2, 'win'), (0.0, 3.6, 1.2, 7.6, 'door'),
                             (5.5, 2.6, 3.6, 7.2, 'win'), (10.5, 2.6, 3.6, 7.2, 'win')], flower=True)
    with place((cx, HY0 - 1.0, 0)):
        facade(L, 10.0, 17.2, [(-9.5, 2.4, 11.6, 15.4, 'win'), (-3.2, 2.4, 11.6, 15.4, 'win'), (3.2, 2.4, 11.6, 15.4, 'win'),
                               (9.5, 2.4, 11.6, 15.4, 'win')])
    with place((cx, HY1, 0), rz=math.pi):
        facade(L, 1.2, 9.4, [(-6.0, 2.6, 3.6, 7.2, 'win'), (6.0, 2.6, 3.6, 7.2, 'win'), (11.0, 3.2, 1.2, 7.4, 'door')])
    with place((cx, HY1 + 1.0, 0), rz=math.pi):
        facade(L, 10.0, 17.2, [(-6.0, 2.4, 11.6, 15.4, 'win'), (6.0, 2.4, 11.6, 15.4, 'win')])
    for sx, rz in ((HX0, -math.pi / 2), (HX1, math.pi / 2)):
        yc = (HY0 + HY1) / 2
        with place((sx, yc, 0), rz=rz):
            facade(D, 1.2, 9.4, [(0.0, 2.6, 3.6, 7.2, 'win')], flower=(sx == HX1))
        with place((sx, yc, 0), rz=rz):
            facade(D + 2.0, 10.0, 17.2, [(-2.5, 2.2, 11.6, 15.2, 'win'), (2.5, 2.2, 11.6, 15.2, 'win')])
        # gable: plastered triangle with vertical studs only, a small loft window
        sg = -1 if sx == HX0 else 1
        zr = 17.2 + 1.2 * (D / 2 + 1.0)
        gable_tri('tynk', sx, HY0 - 1.0, HY1 + 1.0, 17.2, zr, 0.6, -sg)
        boxr('belki', sx + sg * 0.32 - 0.16, sx + sg * 0.32 + 0.16, HY0 - 1.2, HY1 + 1.2, 17.2, 17.8)
        for k in range(-3, 4):
            y = yc + k * 2.4
            top = zr - 1.2 * abs(y - yc) - 0.6
            if abs(k) == 0:
                continue
            boxr('belki', sx + sg * 0.3 - 0.15, sx + sg * 0.3 + 0.15, y - 0.3, y + 0.3, 17.8, max(18.0, top))
        boxr('okno', sx + sg * 0.25 - 0.12, sx + sg * 0.25 + 0.12, yc - 0.7, yc + 0.7, 19.6, 21.6)
        boxr('belki', sx + sg * 0.4 - 0.12, sx + sg * 0.4 + 0.12, yc - 0.1, yc + 0.1, 19.6, 21.6)
    zr = 17.2 + 1.2 * (D / 2 + 1.0)
    thatch_roof(HX0, HX1, HY0 - 1.0, HY1 + 1.0, 17.2, zr, ov=1.9, gov=1.3, th=1.2)
    # stone chimney through the back slope
    boxr('kamien', 33.0, 35.6, 21.0, 23.6, 1.0, zr + 3.6)
    boxr('k_dark', 32.7, 35.9, 20.7, 23.9, zr + 3.3, zr + 3.9)
    boxr('czern', 33.5, 35.1, 21.5, 23.1, zr + 3.9, zr + 4.0)
    # dormer-less front: porch on two posts with a shingled pent roof
    for x in (cx - 2.8, cx + 2.8):
        boxr('belki', x - 0.35, x + 0.35, HY0 - 3.8, HY0 - 3.1, 1.2, 8.6)
        boxr('kamien', x - 0.6, x + 0.6, HY0 - 4.05, HY0 - 2.85, 0.0, 1.3)
    boxr('belki', cx - 3.4, cx + 3.4, HY0 - 3.9, HY0 - 3.0, 8.4, 9.0)
    hull('gont', [(x, y, z) for x in (cx - 4.0, cx + 4.0) for (y, z) in ((HY0 - 4.6, 8.7), (HY0, 9.9), (HY0, 10.4), (HY0 - 4.6, 9.2))])
    boxr('kamien2', cx - 3.0, cx + 3.0, HY0 - 3.6, HY0, 0.0, 1.2)      # doorstep
    boxr('kamien2', cx - 2.2, cx + 2.2, HY0 - 4.8, HY0 - 3.6, 0.0, 0.6)
    # benches by the door and a lantern on a wall shelf
    for x0 in (cx - 9.0, cx + 4.6):
        boxr('deski', x0, x0 + 4.2, HY0 - 1.6, HY0 - 0.5, 2.6, 3.0)
        for x in (x0 + 0.4, x0 + 3.6):
            boxr('belki', x - 0.2, x + 0.2, HY0 - 1.4, HY0 - 0.7, 1.2, 2.6)
    boxr('belki', cx + 2.0, cx + 2.8, HY0 - 0.9, HY0, 6.6, 6.9)
    lantern((cx + 2.4, HY0 - 0.45, 7.45), 0.85)
    # smoke fx point printed in WPISY
    FX.append(('smoke', (34.3, 22.3, round(zr + 4.0, 1))))


# ---------------------------------------------------------------- the barn
BX0, BX1, BY0, BY1 = -27.0, -1.0, 24.0, 44.0


def barn():
    global G
    G = 'stodola'
    W = BX1 - BX0
    cx = (BX0 + BX1) / 2
    boxr('kamien', BX0 - 0.4, BX1 + 0.4, BY0 - 0.4, BY1 + 0.4, -0.5, 1.0)
    boxr('stodola', BX0, BX1, BY0, BY1, 1.0, 13.0)
    zr = 13.0 + 1.15 * (W / 2 + 0.6)
    for y, sg in ((BY0, 1), (BY1, -1)):
        hull('stodola', [(x, y + dy, z) for dy in (0, sg * 0.6) for (x, z) in ((BX0 - 0.6, 13.0), (BX1 + 0.6, 13.0), (cx, zr))])
    # corner posts, sill and wall plates
    for x in (BX0, BX1):
        for y in (BY0, BY1):
            boxr('belki', x - 0.5, x + 0.5, y - 0.5, y + 0.5, 1.0, 13.0)
    for y, sg in ((BY0, -1), (BY1, 1)):
        boxr('belki', BX0 - 0.5, BX1 + 0.5, y + sg * 0.5 - 0.25, y + sg * 0.5 + 0.25, 12.4, 13.0)
    for x, sg in ((BX0, -1), (BX1, 1)):
        boxr('belki', x + sg * 0.5 - 0.25, x + sg * 0.5 + 0.25, BY0 - 0.5, BY1 + 0.5, 12.4, 13.0)
    # vertical battens: front gable (around the doors) and the yard-facing east side
    DX0, DX1 = cx - 6.5, cx + 6.5
    x = BX0 + 1.4
    while x < BX1 - 1.0:
        if not (DX0 - 1.0 < x < DX1 + 1.0):
            top = min(zr - 1.15 * abs(x - cx) - 0.4, zr)
            boxr('stodola2', x - 0.18, x + 0.18, BY0 - 0.2, BY0, 1.0, top)
        else:
            top = zr - 1.15 * abs(x - cx) - 0.4
            if top > 11.6 and not (cx - 2.8 < x < cx + 2.8):
                boxr('stodola2', x - 0.18, x + 0.18, BY0 - 0.2, BY0, 11.6, top)
        x += 1.7
    y = BY0 + 1.6
    while y < BY1 - 1.0:
        boxr('stodola2', BX1, BX1 + 0.2, y - 0.18, y + 0.18, 1.0, 12.4)
        y += 1.9
    # big door: frame, dark threshing floor inside with hay, left leaf closed, right leaf swung open
    boxr('wnetrze', DX0, DX1, BY0 - 0.05, BY0 + 6.0, 1.0, 11.0)
    boxr('belki', DX0 - 0.7, DX0, BY0 - 0.6, BY0 + 0.2, 1.0, 11.6)
    boxr('belki', DX1, DX1 + 0.7, BY0 - 0.6, BY0 + 0.2, 1.0, 11.6)
    boxr('belki', DX0 - 0.7, DX1 + 0.7, BY0 - 0.6, BY0 + 0.2, 11.0, 11.7)
    boxr('deski', DX0, DX1, BY0 - 0.2, BY0 + 6.0, 0.95, 1.05)
    for k, (hx, hs) in enumerate(((cx - 2.0, 3.0), (cx + 2.2, 2.4), (cx - 4.0, 2.0))):
        blob('siano' if k % 2 == 0 else 'siano3', (hx, BY0 + 4.5, 1.5), (hs, 2.2, hs * 0.9), 70 + k, 10)

    def leaf(m='deski'):
        boxr(m, 0, 6.5, -0.25, 0.1, 1.2, 10.8)
        for k in range(1, 6):
            boxr('stodola2', k * 1.08 - 0.08, k * 1.08 + 0.08, -0.36, -0.25, 1.4, 10.6)
        boxr('belki', 0.2, 6.3, -0.55, -0.25, 1.8, 2.6)
        boxr('belki', 0.2, 6.3, -0.55, -0.25, 9.4, 10.2)
        hull('belki', [(x, y, z) for (x, z) in ((0.3, 2.6), (1.2, 2.6), (6.2, 9.4), (5.3, 9.4)) for y in (-0.5, -0.27)])
    with place((DX0, BY0 - 0.35, 0)):
        leaf('stodola')
    with place((DX1, BY0 - 0.35, 0), rz=math.pi + math.radians(112)):
        leaf('stodola')
    # hayloft door in the gable: dark opening with hay, a small leaf open
    boxr('wnetrze', cx - 2.2, cx + 2.2, BY0 - 0.25, BY0 + 1.0, 14.6, 19.0)
    boxr('belki', cx - 2.8, cx - 2.2, BY0 - 0.6, BY0, 14.0, 19.6)
    boxr('belki', cx + 2.2, cx + 2.8, BY0 - 0.6, BY0, 14.0, 19.6)
    boxr('belki', cx - 2.8, cx + 2.8, BY0 - 0.6, BY0, 19.0, 19.6)
    boxr('belki', cx - 3.2, cx + 3.2, BY0 - 1.2, BY0, 13.9, 14.6)
    blob('siano', (cx, BY0 - 0.2, 15.6), (2.0, 1.4, 1.2), 81, 10)
    blob('siano3', (cx - 1.0, BY0 - 0.8, 15.0), (1.2, 0.9, 0.7), 82, 8)
    with place((cx + 2.8, BY0 - 0.3, 0), rz=-1.9):
        boxr('stodola', 0, 4.2, -0.2, 0.0, 14.7, 18.9)
        boxr('belki', 0.2, 4.0, -0.35, -0.2, 15.2, 15.7)
        boxr('belki', 0.2, 4.0, -0.35, -0.2, 17.9, 18.4)
    # small side door on the east wall and a wall lantern on a shelf by the big door
    with place((BX1, 36.0, 0), rz=math.pi / 2):
        boxr('drzwi', -1.6, 1.6, -0.35, 0.1, 1.0, 7.6)
        boxr('belki', -2.1, 2.1, -0.5, 0.0, 7.6, 8.2)
        boxr('belki', -2.1, -1.6, -0.5, 0.0, 1.0, 7.6)
        boxr('belki', 1.6, 2.1, -0.5, 0.0, 1.0, 7.6)
    boxr('belki', DX1 + 1.0, DX1 + 1.9, BY0 - 0.9, BY0 - 0.1, 7.6, 7.9)
    lantern((DX1 + 1.45, BY0 - 0.5, 8.45), 0.85)
    # roof: dark shingles, ridge along y
    shingle_roof(BX0, BX1, BY0, BY1, 13.0, zr, ov=1.6, gov=1.3, th=0.8, along='y', rows=6)
    # barge boards along the gables (no crossing finials)
    for y in (BY0 - 1.3, BY1 + 1.3):
        for sg in (-1, 1):
            a = (cx + sg * (W / 2 + 1.6), y, 13.0 - 1.15 * 1.6 + 0.3)
            b_ = (cx + sg * 0.6, y, zr + 0.6)
            hull('belki', [(a[0] + 0, a[1] + dy, a[2] + dz) for dy in (-0.2, 0.2) for dz in (0, 0.7)] +
                 [(b_[0], b_[1] + dy, b_[2] + dz) for dy in (-0.2, 0.2) for dz in (0, 0.7)])


# ---------------------------------------------------------------- granary on staddle stones
def granary():
    global G
    G = 'spichlerz'
    cx, cy = 47.0, -9.0
    for ix in (-4, 0, 4):
        for iy in (-3, 0, 3):
            x, y = cx + ix, cy + iy
            cyl('kamien', (x, y, 0), 0.75, 1.9, 7, 0.38)
            cyl('kamien2', (x, y, 1.9), 1.15, 0.5, 8, 1.0)
    boxr('belki', cx - 5.6, cx + 5.6, cy - 4.3, cy + 4.3, 2.4, 3.1)
    boxr('deski', cx - 5.2, cx + 5.2, cy - 4.0, cy + 4.0, 3.1, 8.6)
    for x in (cx - 5.2, cx + 5.2):
        for y in (cy - 4.0, cy + 4.0):
            boxr('belki', x - 0.4, x + 0.4, y - 0.4, y + 0.4, 3.1, 8.6)
    k = cy - 3.2
    while k < cy + 3.4:
        if not (cy - 1.8 < k < cy + 1.8):
            boxr('drewno', cx - 5.45, cx - 5.2, k - 0.15, k + 0.15, 3.1, 8.4)
        k += 1.3
    k = cx - 4.4
    while k < cx + 4.6:
        boxr('drewno', k - 0.15, k + 0.15, cy - 4.25, cy - 4.0, 3.1, 8.4)
        k += 1.3
    boxr('belki', cx - 5.6, cx + 5.6, cy - 4.4, cy + 4.4, 8.4, 9.0)
    # door on the yard side (-X), detached stone steps (rats cannot climb the gap)
    with place((cx - 5.2, cy, 0), rz=-math.pi / 2):
        boxr('drzwi', -1.4, 1.4, -0.3, 0.1, 3.2, 7.4)
        boxr('belki', -1.9, 1.9, -0.45, 0.0, 7.4, 7.9)
        boxr('metal', 0.7, 0.95, -0.45, -0.3, 5.1, 5.5)
    for k in range(3):
        boxr('kamien2' if k % 2 else 'kamien', cx - 9.6 + k * 1.1, cx - 6.0, cy - 1.6, cy + 1.6, 0, 0.8 + k * 0.75)
    thatch_roof(cx - 5.2, cx + 5.2, cy - 4.0, cy + 4.0, 9.0, 14.0, ov=1.4, gov=1.0, th=1.0, along='y', bands=False)
    for y, sg in ((cy - 4.0, 1), (cy + 4.0, -1)):
        hull('deski', [(x, y + dy, z) for dy in (0, sg * 0.4) for (x, z) in ((cx - 5.6, 9.0), (cx + 5.6, 9.0), (cx, 14.0))])
    # sacks waiting by the steps
    for k, (sx, sy) in enumerate(((cx - 9.0, cy + 3.0), (cx - 10.4, cy + 3.6), (cx - 9.6, cy - 3.2))):
        sack((sx, sy, 0), 0.9, (0, 0, k), seed=200 + k)


# ---------------------------------------------------------------- chicken coop and run, pigsty
def coop():
    global G
    G = 'zagrody'
    cx, cy = -22.0, 9.0
    for x in (cx - 2.4, cx + 2.4):
        for y in (cy - 1.8, cy + 1.8):
            boxr('belki', x - 0.25, x + 0.25, y - 0.25, y + 0.25, 0, 1.8)
    boxr('deski', cx - 2.8, cx + 2.8, cy - 2.2, cy + 2.2, 1.8, 5.2)
    k = cx - 2.3
    while k < cx + 2.5:
        boxr('drewno', k - 0.12, k + 0.12, cy - 2.4, cy - 2.2, 1.8, 5.2)
        k += 1.15
    hull('strzecha', [(x, y, z) for x in (cx - 3.6, cx + 3.6) for (y, z) in ((cy - 3.2, 4.8), (cy + 3.2, 6.6), (cy + 3.2, 7.5), (cy - 3.2, 5.7))])
    boxr('wnetrze', cx - 0.6, cx + 0.6, cy - 2.5, cy - 2.2, 1.9, 3.3)
    hull('deski', [(x, y, z) for x in (cx - 0.55, cx + 0.55) for (y, z) in ((cy - 2.4, 1.85), (cy - 6.0, 0.05), (cy - 6.0, 0.3), (cy - 2.4, 2.1))])
    for k in range(4):
        t = (k + 0.5) / 4
        boxr('belki', cx - 0.55, cx + 0.55, cy - 2.4 - 3.6 * t - 0.08, cy - 2.4 - 3.6 * t + 0.08, 1.95 - 1.8 * t + 0.1, 1.95 - 1.8 * t + 0.25)
    # the wattle run in front
    run = [(-29.0, 6.0), (-29.0, -4.0), (-15.0, -4.0), (-15.0, 6.0)]
    for (a, b_) in zip(run[:-1], run[1:]):
        wattle(a, b_, gaps=[(-22.0, -4.0, 1.4)])
    for k, (hx, hy, r) in enumerate(((-25, 0, 0.3), (-19, 2, 2.0), (-23, -2, 4.0), (-17.5, -1.5, 1.0), (-10, -6, 2.6),
                                     (-26.5, 3.5, 5.1), (-7, -9, 0.8))):
        hen((hx, hy, 0), r, k)


def wattle(a, b_, h=2.6, gaps=()):
    ax, ay = a
    bx, by = b_
    L = math.hypot(bx - ax, by - ay)
    n = max(1, round(L / 2.6))
    ux, uy = (bx - ax) / L, (by - ay) / L
    for i in range(n + 1):
        t = i / n
        x, y = ax + (bx - ax) * t, ay + (by - ay) * t
        if any(math.hypot(x - gx, y - gy) < gr for gx, gy, gr in gaps):
            continue
        limb('kora', (x, y, -0.2), (x, y, h + 0.25), 0.15, 0.12, 4)
    for i in range(n):
        t0, t1 = i / n, (i + 1) / n
        p0 = (ax + (bx - ax) * t0, ay + (by - ay) * t0)
        p1 = (ax + (bx - ax) * t1, ay + (by - ay) * t1)
        mid = ((p0[0] + p1[0]) / 2, (p0[1] + p1[1]) / 2)
        if any(math.hypot(mid[0] - gx, mid[1] - gy) < gr + 0.8 for gx, gy, gr in gaps):
            continue
        for z0 in (0.35, 1.3):
            beam('wiklina', (p0[0], p0[1], z0 + 0.45), (p1[0], p1[1], z0 + 0.45), 0.2, 0.85, roll=math.atan2(uy, ux) * 0 + 0)


def hen(c, rz, seed):
    with place(c, rz=rz):
        blob('kura', (0, 0, 0.75), (0.55, 0.38, 0.42), seed, 8)
        blob('kura', (0.45, 0, 1.15), (0.24, 0.2, 0.26), seed + 1, 6)
        box('grzebien', (0.47, 0, 1.45), (0.22, 0.06, 0.16))
        cyl('dziob', (0.66, 0, 1.12), 0.08, 0.16, 4, 0.0, (0, math.pi / 2, 0))
        hull('kura', [(x, dy, z) for (x, z) in ((-0.4, 0.8), (-0.4, 1.0), (-0.75, 1.3)) for dy in (-0.12, 0.12)])
        for dy in (-0.15, 0.15):
            boxr('dziob', -0.04, 0.04, dy - 0.04, dy + 0.04, 0.0, 0.4)


def pig(c, rz, seed, s=1.0):
    with place(c, rz=rz):
        with scaled(s):
            blob('swinia', (0, 0, 1.35), (1.45, 0.85, 0.78), seed, 12)
            blob('swinia', (1.45, 0, 1.45), (0.55, 0.5, 0.5), seed + 1, 8)
            cyl('swinia2', (1.85, 0, 1.35), 0.26, 0.3, 6, None, (0, math.pi / 2, 0))
            for dy in (-0.3, 0.3):
                hull('swinia2', [(1.3, dy, 1.85), (1.55, dy, 1.85), (1.5, dy * 1.5, 2.2), (1.3, dy, 1.95)])
            for dx in (-0.85, 0.85):
                for dy in (-0.42, 0.42):
                    boxr('swinia2', dx - 0.18, dx + 0.18, dy - 0.18, dy + 0.18, 0.0, 0.8)


def rail_fence(pts, gaps=(), step=6.0, h=3.0, broken=(), m='drewno', post='belki'):
    """Posts + two rails; the top rail lies flush on the post tops (nothing sticks above it)."""
    for (a, b_) in zip(pts[:-1], pts[1:]):
        ax, ay = a
        bx, by = b_
        L = math.hypot(bx - ax, by - ay)
        n = max(1, round(L / step))
        ux, uy = (bx - ax) / L, (by - ay) / L
        ps = [(ax + (bx - ax) * i / n, ay + (by - ay) * i / n) for i in range(n + 1)]
        for i, (x, y) in enumerate(ps):
            if any(math.hypot(x - gx, y - gy) < gr - 0.5 for gx, gy, gr in gaps):
                continue
            boxr(post, x - 0.25, x + 0.25, y - 0.25, y + 0.25, -0.3, h - 0.2)
        for i in range(n):
            p0, p1 = ps[i], ps[i + 1]
            mid = ((p0[0] + p1[0]) / 2, (p0[1] + p1[1]) / 2)
            if any(math.hypot(mid[0] - gx, mid[1] - gy) < gr for gx, gy, gr in gaps):
                continue
            if any(math.hypot(mid[0] - gx, mid[1] - gy) < gr for gx, gy, gr in broken):
                continue
            for z in (1.3, h - 0.05):
                beam(m, (p0[0], p0[1], z), (p1[0], p1[1], z), 0.3, 0.32)


def pigsty():
    global G
    G = 'zagrody'
    x0, x1, y0, y1 = 45.0, 62.0, 8.0, 27.0
    # low stone shed at the back with a shingled pent roof
    boxr('kamien', x0, x1, y1 - 6.0, y1, 0, 4.2)
    boxr('wnetrze', x0 + 2, x0 + 5, y1 - 6.05, y1 - 5.6, 0.2, 3.0)
    boxr('wnetrze', x1 - 5, x1 - 2, y1 - 6.05, y1 - 5.6, 0.2, 3.0)
    hull('gont', [(x, y, z) for x in (x0 - 0.8, x1 + 0.8) for (y, z) in ((y1 - 7.8, 4.0), (y1 + 0.8, 6.6), (y1 + 0.8, 7.2), (y1 - 7.8, 4.6))])
    boxr('belki', x0 - 0.8, x1 + 0.8, y1 - 7.9, y1 - 7.5, 3.6, 4.1)
    # mud pen
    ground_poly('bloto', [(x0 + 0.5, y0 + 0.5), (x1 - 0.5, y0 + 0.5), (x1 - 0.5, y1 - 6.2), (x0 + 0.5, y1 - 6.2)], 0.07)
    ground_poly('kaluza', ellipse_pts(54.0, 13.0, 3.2, 1.8, 9, 5), 0.11)
    rail_fence([(x0, y1 - 6.0), (x0, y0), (x1, y0), (x1, y1 - 6.0)], step=4.3, h=2.8, gaps=[(x0, 14.0, 1.8)])
    # gate leaf open into the yard
    with place((x0, 12.2, 0), rz=2.3):
        boxr('belki', -0.2, 0.2, -0.2, 0.2, 0, 2.7)
        for z in (0.8, 2.2):
            boxr('drewno', 0, 3.4, -0.15, 0.15, z, z + 0.32)
        hull('drewno', [(x, y, z) for (x, z) in ((0.2, 1.1), (0.7, 1.1), (3.2, 2.2), (2.7, 2.2)) for y in (-0.12, 0.12)])
    # trough and pigs
    boxr('drewno', x0 + 3, x0 + 8, y0 + 1.2, y0 + 2.6, 0, 1.1)
    boxr('woda', x0 + 3.3, x0 + 7.7, y0 + 1.5, y0 + 2.3, 1.0, 1.12)
    pig((x0 + 5.0, y0 + 4.2, 0), 1.7, 300)
    pig((x0 + 11.5, y0 + 5.6, 0.1), -2.4, 310, 1.1)
    pig((x0 + 8.2, y0 + 9.0, 0), 0.4, 320, 0.75)


# ---------------------------------------------------------------- yard: well, cart, hay, woodpile, lanterns, ground
def well(cx, cy):
    cyl('kamien', (cx, cy, 0), 2.3, 2.5, 10, 2.2)
    cyl('kamien2', (cx, cy, 2.5), 2.45, 0.35, 10)
    cyl('czern', (cx, cy, 2.86), 1.6, 0.02, 10)
    for k in range(10):
        a = 2 * math.pi * (k + 0.5) / 10
        box('k_dark', (cx + 2.31 * math.cos(a), cy + 2.31 * math.sin(a), 1.0 + (k % 3) * 0.55), (0.9, 0.9, 0.18), (0, 0, a + math.pi / 2))
    for sx in (-1, 1):
        boxr('belki', cx + sx * 2.1 - 0.3, cx + sx * 2.1 + 0.3, cy - 0.3, cy + 0.3, 2.5, 6.8)
    cyl('drewno', (cx - 2.0, cy, 4.8), 0.32, 4.0, 6, None, (0, math.pi / 2, 0))
    cyl('lina', (cx - 0.9, cy, 4.8), 0.58, 1.8, 7, None, (0, math.pi / 2, 0))
    boxr('metal', cx + 2.4, cx + 2.55, cy - 0.06, cy + 0.06, 4.0, 4.9)
    boxr('metal', cx + 2.4, cx + 2.55, cy - 0.06, cy + 0.9, 3.95, 4.1)
    for sg in (-1, 1):
        hull('gont', [(x, y, z) for x in (cx - 3.0, cx + 3.0) for (y, z) in ((cy + sg * 2.4, 6.0), (cy, 8.1), (cy, 8.5), (cy + sg * 2.4, 6.45))])
    # bucket standing on the rim (nothing hangs)
    cyl('drewno', (cx + 1.6, cy - 1.4, 2.86), 0.45, 0.9, 7, 0.55)
    cyl('obrecz', (cx + 1.6, cy - 1.4, 3.35), 0.56, 0.12, 7)
    # stone trough beside
    boxr('kamien', cx - 1.5, cx + 2.5, cy - 4.8, cy - 3.2, 0, 1.1)
    boxr('woda', cx - 1.2, cx + 2.2, cy - 4.5, cy - 3.5, 0.9, 1.0)


def cart(c, rz):
    with place(c, rz=rz):
        boxr('deski', -3.0, 3.0, -1.6, 1.6, 2.0, 2.4)
        for sy in (-1, 1):
            boxr('drewno', -3.0, 3.0, sy * 1.6 - 0.12, sy * 1.6 + 0.12, 2.4, 2.9)
            boxr('drewno', -3.0, 3.0, sy * 1.6 - 0.12, sy * 1.6 + 0.12, 3.9, 4.2)
            for x in (-2.8, -0.9, 0.9, 2.8):
                boxr('belki', x - 0.12, x + 0.12, sy * 1.6 - 0.12, sy * 1.6 + 0.12, 2.4, 4.2)
            wheel((0.2, sy * 1.95, 1.65), 1.65, (math.pi / 2, 0, 0), spokes=7)
        cyl('belki', (0.2, -2.3, 1.65), 0.16, 4.6, 5, None, (-math.pi / 2, 0, 0))
        for sy in (-0.7, 0.7):
            beam('drewno', (3.0, sy, 2.2), (7.6, sy * 0.8, 0.25), 0.26, 0.26)
        blob('siano', (-0.3, 0, 4.0), (3.0, 1.75, 1.6), 401, 12)
        blob('siano3', (0.9, 0.3, 4.9), (1.6, 1.2, 0.8), 402, 8)
        cyl('belki', (7.6, 0, 0), 0.6, 0.3, 6)   # chock under the shaft ends


def round_bale(c, rz, r=1.6, L=2.3):
    with place(c, rz=rz):
        cyl('siano', (0, -L / 2, r), r, L, 10, None, (-math.pi / 2, 0, 0))
        for sy in (-1, 1):
            cyl('siano2', (0, sy * (L / 2 + 0.01) - (0.02 if sy < 0 else 0), r), r * 0.75, 0.03, 8, None, (-math.pi / 2, 0, 0))
        cyl('lina', (0, -0.15, r), r + 0.04, 0.3, 10, None, (-math.pi / 2, 0, 0))


def square_bale(c, rz):
    with place(c, rz=rz):
        boxr('siano3', -1.25, 1.25, -0.7, 0.7, 0, 1.25)
        for x in (-0.6, 0.6):
            boxr('lina', x - 0.06, x + 0.06, -0.73, 0.73, -0.01, 1.27)


def woodpile(x0, y0, y1):
    boxr('belki', x0 - 1.6, x0 + 0.2, y0, y1, 0, 0.4)
    k = 0
    y = y0 + 0.5
    while y < y1 - 0.4:
        for row in range(4):
            if row == 3 and k % 2:
                continue
            cyl('sloj' if (k + row) % 3 == 0 else 'kora', (x0 - 1.6, y, 0.85 + row * 0.85), 0.42, 1.8, 6, None, (0, math.pi / 2, 0))
        y += 0.86
        k += 1
    hull('gont', [(x, y, z) for (x, z) in ((x0 - 2.6, 4.4), (x0 + 0.2, 5.6), (x0 + 0.2, 6.0), (x0 - 2.6, 4.8)) for y in (y0 - 0.4, y1 + 0.4)])
    for y in (y0 - 0.1, y1 + 0.1):
        boxr('belki', x0 - 2.3, x0 - 1.9, y - 0.2, y + 0.2, 0, 4.6)
    # chopping block with an axe and split logs
    cyl('sloj', (x0 - 5.0, y0 + 2.0, 0), 0.9, 1.4, 7)
    beam('belki', (x0 - 5.0, y0 + 2.1, 1.35), (x0 - 4.0, y0 + 2.6, 2.4), 0.14, 0.14)
    box('metal', (x0 - 5.05, y0 + 2.05, 1.45), (0.5, 0.12, 0.45), (0, 0, 0.45))
    for k in range(4):
        cyl('sloj', (x0 - 6.5 + k * 0.5, y0 + 3.2 + (k % 2) * 0.6, 0.3), 0.3, 1.2, 5, None, (0, math.pi / 2, k * 0.8))


def lamp_post(x, y, h=5.0):
    boxr('belki', x - 0.3, x + 0.3, y - 0.3, y + 0.3, -0.3, h)
    boxr('belki', x - 0.5, x + 0.5, y - 0.5, y + 0.5, h, h + 0.25)
    lantern((x, y, h + 0.8), 0.95)


def yard():
    global G
    G = 'podworze'
    # packed earth of the yard and the paths
    ground_poly('klepisko', ellipse_pts(4.0, 4.0, 26.0, 18.5, 22, 11, 0.07), 0.05)
    path = [(1.0, -61.0), (0.0, -48.0), (1.5, -36.0), (2.5, -24.0), (3.0, -16.0)]
    strip('sciezka', [(x + 3.4, y, 0.07) for x, y in path], [(x - 3.4, y, 0.07) for x, y in path], closed=False)
    ground_poly('sciezka', [(-17.5, 14.0), (-10.5, 14.0), (-11.0, 24.0), (-17.0, 24.0)], 0.07)   # to the barn doors
    ground_poly('klepisko', [(-2.0, 18.0), (8.0, 18.0), (9.0, 50.0), (1.0, 50.0)], 0.055)          # to the orchard and hives
    well(15.0, 2.0)
    cart((2.5, 25.0, 0), 1.25)
    for k, (x, y, rz) in enumerate(((4.0, 34.0, 0.1), (4.2, 36.0, 0.05), (6.6, 34.3, 1.6), (4.1, 34.9, 0.1))):
        square_bale((x, y, 0 if k < 3 else 1.25), rz)
    square_bale((4.3, 37.8, 0), -0.1)
    square_bale((4.2, 36.9, 1.25), 0.0)
    woodpile(HX0 - 0.6, 15.0, 25.0)
    lamp_post(-4.5, -22.0, 4.6)
    lamp_post(8.5, -2.0, 4.6)
    # barrels, sacks, a pitchfork leaning on the barn
    for k, (x, y) in enumerate(((-0.5, 22.6), (-0.4, 20.4), (10.6, 11.0))):
        barrel((x, y, 0), 2.6, 1.0, (0, 0, k))
    for k, (x, y) in enumerate(((-3.5, 21.0), (-4.6, 21.9), (11.8, 9.0))):
        sack((x, y, 0), 0.85, (0, 0, k * 1.3), seed=500 + k)
    beam('drewno', (-1.6, 22.1, 0.0), (-0.6, 23.6, 5.8), 0.16, 0.16)
    for dx in (-0.3, 0.0, 0.3):
        beam('metal', (-0.6 + dx, 23.6, 5.6), (-0.4 + dx, 23.9, 6.9), 0.08, 0.08)
    crate((24.0, 10.2, 1.0), 2.0, 0.2)
    crate((21.5, 10.4, 0.9), 1.8, -0.3)
    # flower bed and bushes along the house front, a kennel with the farm dog
    for k in range(9):
        x = HX0 + 1.5 + k * 3.1
        if abs(x - 26.0) < 4.5:
            continue
        blob(('kwiat', 'kwiat2', 'kwiat3')[k % 3], (x, HY0 - 2.0, 0.5), (1.0, 0.7, 0.55), 1500 + k, 7)
        blob('lisc', (x + 1.2, HY0 - 2.1, 0.4), (0.9, 0.7, 0.5), 1520 + k, 7)
    for k, (x, y, r) in enumerate(((HX1 + 2.4, HY0 + 1.0, 1.8), (HX1 + 2.0, HY1 - 1.5, 2.2), (HX0 - 3.5, HY1 + 2.5, 2.0))):
        blob('korona2' if k % 2 else 'korona3', (x, y, r * 0.8), (r, r * 0.9, r * 0.85), 1550 + k, 10)
    with place((38.0, 8.0, 0), rz=-0.2):
        boxr('deski', -1.4, 1.4, -1.0, 1.4, 0, 2.2)
        hull('gont', [(x, y, z) for x in (-1.7, 1.7) for (y, z) in ((-1.4, 2.0), (0.2, 3.2), (1.8, 2.0), (0.2, 3.5))])
        boxr('wnetrze', -0.6, 0.6, -1.05, -0.95, 0.1, 1.5)
        blob('drewno', (0.3, -2.4, 0.5), (1.1, 0.5, 0.45), 1560, 8)
        blob('drewno', (-0.6, -2.6, 0.75), (0.4, 0.35, 0.35), 1561, 6)
        blob('drzwi', (-0.55, -2.35, 1.05), (0.14, 0.1, 0.2), 1562, 5)
        cyl('drewno', (1.3, -3.2, 0), 0.4, 0.3, 6, 0.45)
    for k, x in enumerate((30.0, 31.2)):
        cyl('metal' if k else 'kamien2', (x, 10.6, 0), 0.5, 1.5, 7, 0.38)


# ---------------------------------------------------------------- fields, garden, scarecrows
def scarecrow(c, rz, seed, lean=0.0):
    """Forked pole, sack body in an old shirt, arms hanging down (never a T), straw tufts, a floppy hat."""
    with place(c, rz=rz, ry=lean):
        limb('kora', (0, 0, -0.4), (0, 0, 6.4), 0.2, 0.16, 5)
        for sx in (-1, 1):
            limb('kora', (0, 0, 6.1), (sx * 0.75, 0.05, 7.4), 0.13, 0.1, 4)     # the fork holds the shoulders
        hull('szmata' if seed % 2 else 'szmata2', [(x, y, z) for (x, z) in ((-0.95, 7.5), (0.95, 7.5), (0.8, 5.0), (-0.8, 5.0))
                                                   for y in (-0.45, 0.45)] + [(0, 0.6, 6.2), (0, -0.6, 6.2)])
        blob('worek2', (0, 0, 4.9), (0.75, 0.5, 0.55), seed, 8)
        for sx in (-1, 1):
            limb('szmata' if seed % 2 else 'szmata2', (sx * 0.85, 0, 7.3), (sx * 1.25, -0.15, 5.1), 0.3, 0.24, 5)
            cyl('siano', (sx * 1.27, -0.15, 5.15), 0.25, 0.75, 5, 0.05, (math.pi, 0, sx * 0.2))
        for k in range(3):
            cyl('siano', (-0.4 + k * 0.4, 0, 4.4), 0.18, 0.9, 4, 0.03, (math.pi + (k - 1) * 0.25, 0, 0))
        blob('worek', (0, 0, 8.25), (0.62, 0.55, 0.7), seed + 1, 9)
        box('belki', (-0.22, -0.55, 8.35), (0.18, 0.06, 0.12))
        box('belki', (0.22, -0.55, 8.35), (0.18, 0.06, 0.12))
        box('belki', (0, -0.56, 7.95), (0.42, 0.05, 0.06))
        cyl('lina', (0, 0, 7.6), 0.34, 0.2, 6)
        with place((0, 0, 8.75), rx=0.12, ry=-0.1):
            cyl('kapelusz', (0, 0, 0), 1.15, 0.12, 9, 1.05)
            cyl('kapelusz', (0, 0, 0.1), 0.62, 0.75, 7, 0.48)
            cyl('szmata2', (0, 0, 0.12), 0.64, 0.18, 7)
        for k in range(4):
            a = k * 1.6 + 0.4
            cyl('siano', (0.55 * math.cos(a), 0.55 * math.sin(a), 8.7), 0.12, 0.5, 4, 0.02, (math.pi, 0.3 * math.cos(a), 0))


def cabbage(c, s, seed, m='kapusta'):
    x, y, z = c
    blob(m, (x, y, z + 0.45 * s), (0.75 * s, 0.75 * s, 0.5 * s), seed, 8)
    blob('kapusta2', (x, y, z + 0.75 * s), (0.42 * s, 0.42 * s, 0.32 * s), seed + 1, 6)


GX0, GX1, GY0, GY1 = -51.0, -31.0, -20.0, 18.0   # vegetable garden = the quest's fence_1..4 corners


def garden():
    global G
    G = 'ogrod'
    beds = [GX0 + 2.6 + k * 3.7 for k in range(5)]
    for k, bx in enumerate(beds):
        boxr('gleba', bx - 1.35, bx + 1.35, GY0 + 1.5, GY1 - 1.5, -0.2, 0.32)
        y = GY0 + 2.6
        j = 0
        while y < GY1 - 2.0:
            trampled = y > GY1 - 9.0 and k <= 2
            if k in (0, 2):
                if trampled and j % 2:
                    blob('zdeptane', (bx + R.uniform(-0.5, 0.5), y, 0.35), (0.8, 0.6, 0.12), 900 + j + k * 40, 6)
                else:
                    cabbage((bx + (0.6 if j % 2 else -0.6), y, 0.3), 0.95 if not trampled else 0.6, 600 + j + k * 40)
                y += 2.0
            elif k == 1:
                for dx in (-0.6, 0.6):
                    cyl('nac', (bx + dx, y, 0.3), 0.32, 0.9 if not trampled else 0.25, 4, 0.05)
                    if j % 3 == 0:
                        cyl('marchew', (bx + dx + 0.3, y + 0.4, 0.28), 0.14, 0.3, 4, 0.08, (0, 1.3, 0))
                y += 1.4
            elif k == 3:
                if j % 2 == 0:
                    with place((bx, y, 0.3), rz=j):
                        cyl('dynia', (0, 0, 0), 0.75, 0.55, 8, 0.85)
                        cyl('dynia2', (0, 0, 0.55), 0.85, 0.35, 8, 0.4)
                        cyl('belki', (0, 0, 0.85), 0.08, 0.25, 4)
                        blob('fasola', (1.1, 0.4, 0.15), (0.6, 0.5, 0.15), j + 700, 6)
                y += 2.3
            else:
                limb('kora', (bx, y, 0.0), (bx + 0.05, y, 4.6), 0.1, 0.07, 4)
                blob('fasola', (bx, y, 2.8), (0.55, 0.5, 1.8), j + 800, 8)
                y += 2.0
            j += 1
    # fence on the quest corners; the gate faces the yard (east side), the north side torn by the raiders
    rail_fence([(GX1, GY0), (GX0, GY0), (GX0, GY1)], step=6.4, h=2.8)
    rail_fence([(GX0, GY1), (GX1, GY1)], step=5.0, h=2.8, broken=[(-44.0, GY1, 3.0)])
    rail_fence([(GX1, GY1), (GX1, GY0)], step=6.4, h=2.8, gaps=[(GX1, 0.0, 2.2)])
    with place((GX1, -2.2, 0), rz=-1.0):
        for z in (0.7, 2.1):
            boxr('drewno', 0, 4.2, -0.12, 0.12, z, z + 0.3)
        hull('drewno', [(x, y, z) for (x, z) in ((0.2, 1.0), (0.7, 1.0), (4.0, 2.1), (3.5, 2.1)) for y in (-0.1, 0.1)])
        boxr('belki', -0.25, 0.25, -0.25, 0.25, -0.3, 2.6)
    boxr('belki', GX1 - 0.25, GX1 + 0.25, 2.0, 2.5, -0.3, 2.6)
    scarecrow((-38.8, -11.0, 0), 0.3, 1)
    scarecrow((-45.6, 6.0, 0), -0.4, 2, lean=0.06)
    # watering can, basket and hoe by the gate
    cyl('metal', (-29.0, -4.5, 0), 0.5, 1.0, 7, 0.45)
    beam('metal', (-29.0, -4.0, 0.8), (-29.0, -3.0, 1.2), 0.12, 0.12)
    cyl('wiklina', (-29.2, 4.2, 0), 0.75, 1.0, 7, 0.95)
    cabbage((-29.2, 4.2, 0.8), 0.6, 999)
    beam('belki', (-30.6, 6.0, 0.0), (-30.4, 6.9, 4.4), 0.12, 0.12)


def fields():
    global G
    G = 'pola'
    # wheat field south-east of the path
    WX0, WX1, WY0, WY1 = 11.0, 62.0, -60.0, -22.0
    boxr('gleba2', WX0, WX1, WY0, WY1, -0.2, 0.12)
    rr = random.Random(55)
    y = WY0 + 2.4
    k = 0
    while y < WY1 - 1.8:
        x = WX0 + 1.4
        while x < WX1 - 2.0:
            L = min(rr.uniform(5.0, 8.0), WX1 - 1.4 - x)
            if k >= 7 and x < WX0 + 16:          # the corner by the path already reaped: stubble and stooks
                boxr('stern2', x, x + L, y - 1.4, y + 1.4, 0.1, 0.35)
                x += L
                continue
            h = rr.uniform(2.4, 3.1)
            m = 'pszenica' if rr.random() < 0.7 else 'pszenica2'
            hull(m, [(xx, yy, 0.1) for xx in (x, x + L) for yy in (y - 1.6, y + 1.6)] +
                 [(xx, yy, h + dh) for xx, dh in ((x + 0.15, 0.0), (x + L - 0.15, rr.uniform(-0.2, 0.2))) for yy in (y - 1.35, y + 1.35)] +
                 [(x + L * 0.5, y, h + rr.uniform(0.1, 0.25))])
            x += L + 0.05
        y += 4.2
        k += 1
    for k, (x, y) in enumerate(((15.5, -27.0), (21.0, -28.5), (26.0, -26.2), (17.0, -32.5))):
        cyl('siano3', (x, y, 0.05), 1.2, 3.0, 8, 0.25)
        cyl('lina', (x, y, 1.9), 0.6, 0.3, 8, 0.5)
        cyl('siano', (x, y, 2.5), 0.55, 0.9, 6, 0.0)
    scarecrow((36.0, -41.4, 2.0), 0.15, 3)
    # hay meadow (mown, stubble) south-west of the path
    MX0, MX1, MY0, MY1 = -62.0, -10.0, -60.0, -26.0
    boxr('stern', MX0, MX1, MY0, MY1, -0.2, 0.1)
    rr = random.Random(66)
    for k in range(5):                      # windrows of drying hay, wavy and broken
        y = MY0 + 4.0 + k * 6.4
        x = MX0 + 2.0
        while x < MX1 - 3.0:
            L = min(rr.uniform(5.0, 9.0), MX1 - 2.0 - x)
            y2 = y + rr.uniform(-0.6, 0.6)
            hull('siano3' if (k + int(x)) % 3 else 'siano2',
                 [(xx, yy, 0.1) for xx in (x, x + L) for yy in (y2 - 1.0, y2 + 1.0)] +
                 [(xx, y2 + dy, 0.6 + rr.uniform(-0.1, 0.15)) for xx in (x + 0.8, x + L - 0.8) for dy in (-0.4, 0.4)])
            x += L + rr.uniform(0.6, 2.0)
    for k, (x, y, rz) in enumerate(((-50.0, -50.0, 0.4), (-44.0, -38.0, 1.2), (-31.0, -47.0, 2.5), (-20.0, -35.0, 0.9),
                                     (-55.0, -33.0, 2.0), (-37.0, -31.0, 0.2))):
        round_bale((x, y, 0.05), rz)
    for k, (x, y) in enumerate(((-26.0, -54.0), (-15.5, -47.0), (-58.0, -44.0))):   # stooks of sheaves
        cyl('siano3', (x, y, 0.05), 1.3, 3.2, 8, 0.25)
        cyl('lina', (x, y, 2.0), 0.62, 0.3, 8, 0.52)
        cyl('siano', (x, y, 2.6), 0.6, 1.0, 6, 0.0)
    # fences round the fields, gaps by the path; a gate where the path meets them
    rail_fence([(WX0, WY1), (WX0, WY0), (WX1, WY0), (WX1, WY1), (WX0 + 10.0, WY1)], step=7.0)
    rail_fence([(MX1, MY1), (MX1, MY0), (MX0, MY0), (MX0, MY1), (MX1 - 14.0, MY1)], step=7.0)
    for x in (MX1 + 0.3, WX0 - 0.3):
        boxr('belki', x - 0.4, x + 0.4, -24.0 - 0.4, -24.0 + 0.4, -0.3, 3.6)
    with place((WX0 - 0.3, -24.0, 0), rz=math.pi - 0.5):
        for z in (0.9, 2.5):
            boxr('drewno', 0.3, 6.5, -0.14, 0.14, z, z + 0.35)
        hull('drewno', [(x, y, z) for (x, z) in ((0.6, 1.2), (1.1, 1.2), (6.3, 2.5), (5.8, 2.5)) for y in (-0.12, 0.12)])
        boxr('drewno', 6.2, 6.6, -0.14, 0.14, 0.6, 2.85)


# ---------------------------------------------------------------- orchard and beehives
def apple_tree(x, y, s, seed):
    rr = random.Random(seed)
    limb('pien', (x, y, -0.3), (x + 0.3, y, 3.6 * s), 0.55 * s, 0.38 * s, 6)
    for k in range(2):
        a = rr.uniform(0, 6.28)
        limb('pien', (x + 0.2, y, 3.0 * s), (x + 1.8 * s * math.cos(a), y + 1.8 * s * math.sin(a), 5.0 * s), 0.3 * s, 0.15 * s, 5)
    for k in range(3):
        a = k * 2.1 + rr.uniform(-0.3, 0.3)
        d = 1.4 * s
        cx, cy, cz = x + d * math.cos(a), y + d * math.sin(a), (6.4 + rr.uniform(-0.4, 0.6)) * s
        blob(('korona', 'korona2', 'korona3')[k], (cx, cy, cz), (2.7 * s, 2.5 * s, 2.0 * s), seed + k, 12)
    for k in range(6):
        a = rr.uniform(0, 6.28)
        cyl('jablko' if k % 3 else 'jablko2', (x + 3.1 * s * math.cos(a), y + 3.1 * s * math.sin(a), (5.2 + rr.uniform(-0.8, 1.6)) * s),
            0.32, 0.5, 5, 0.25)


def orchard():
    global G
    G = 'sad'
    k = 0
    for iy, y in enumerate((40.0, 49.5, 58.5)):
        for ix, x in enumerate((27.0, 37.0, 47.0, 57.0)):
            if (ix, iy) == (0, 0):
                continue
            apple_tree(x + (2.0 if iy % 2 else 0.0), y, 1.0 + 0.08 * ((ix + iy) % 3), 1000 + k * 7)
            k += 1
    for k in range(9):   # windfalls
        x, y = R.uniform(24, 60), R.uniform(38, 60)
        cyl('jablko', (x, y, 0), 0.3, 0.45, 5, 0.22)
    # ladder leaning on a tree (rails and rungs), apple baskets
    with place((44.0, 45.0, 0), rz=0.3, rx=-0.32):
        for sx in (-0.7, 0.7):
            boxr('drewno', sx - 0.14, sx + 0.14, -0.14, 0.14, 0, 7.0)
        for k in range(1, 7):
            boxr('drewno', -0.56, 0.56, -0.1, 0.1, k * 1.0 - 0.1, k * 1.0 + 0.1)
    for k, (x, y) in enumerate(((41.5, 43.0), (39.8, 44.0), (52.0, 54.5))):
        cyl('wiklina', (x, y, 0), 0.8, 1.1, 7, 1.0)
        for j in range(3):
            cyl('jablko', (x + 0.35 * math.cos(j * 2.1), y + 0.35 * math.sin(j * 2.1), 1.0), 0.3, 0.45, 5, 0.22)
    # two big old oaks shading the orchard's corner and the back of the barn
    for (x, y, sc, sd) in ((-8.0, 54.0, 1.0, 1700), (60.0, 30.0, 0.9, 1710)):
        rr = random.Random(sd)
        limb('pien', (x, y, -0.5), (x + 0.4, y, 7.0 * sc), 1.3 * sc, 0.9 * sc, 7)
        for k in range(4):
            a = k * 1.57 + rr.uniform(-0.3, 0.3)
            limb('pien', (x + 0.3, y, 5.5 * sc), (x + 4.5 * sc * math.cos(a), y + 4.5 * sc * math.sin(a), 10.5 * sc), 0.6 * sc, 0.25 * sc, 5)
        for k in range(5):
            a = k * 1.26 + rr.uniform(-0.2, 0.2)
            d = 4.0 * sc if k else 0.0
            blob(('korona', 'korona2', 'korona3', 'korona2', 'korona')[k], (x + d * math.cos(a), y + d * math.sin(a), (13.5 if k == 0 else 11.5) * sc),
                 (5.6 * sc, 5.2 * sc, 4.2 * sc), sd + k, 14)
    # beehives: straw skeps on a plank stand under a small pent roof, at the orchard's west edge
    hx0, hx1, hy = 11.0, 21.0, 55.0
    boxr('deski', hx0, hx1, hy - 1.0, hy + 1.0, 1.4, 1.8)
    for x in (hx0 + 0.6, hx1 - 0.6):
        for dy in (-0.7, 0.7):
            boxr('belki', x - 0.2, x + 0.2, hy + dy - 0.2, hy + dy + 0.2, 0, 1.4)
    for x in (hx0 - 0.2, hx1 + 0.2):
        boxr('belki', x - 0.25, x + 0.25, hy + 1.6, hy + 2.1, 0, 5.6)
    hull('gont', [(x, y, z) for x in (hx0 - 1.0, hx1 + 1.0) for (y, z) in ((hy - 2.4, 4.4), (hy + 2.6, 5.6), (hy + 2.6, 6.0), (hy - 2.4, 4.8))])
    for k in range(4):
        x = hx0 + 1.4 + k * 2.45
        cyl('ul', (x, hy, 1.8), 1.0, 1.0, 9, 0.95)
        cyl('ul2', (x, hy, 2.75), 0.98, 0.22, 9, 0.9)
        cyl('ul', (x, hy, 2.95), 0.9, 0.75, 9, 0.55)
        cyl('ul2', (x, hy, 3.65), 0.55, 0.35, 8, 0.0)
        boxr('czern', x - 0.3, x + 0.3, hy - 1.02, hy - 0.9, 1.8, 2.15)
    # flowers by the hives (bees' pasture)
    for k in range(14):
        x, y = R.uniform(9, 24), R.uniform(57.5, 61)
        blob(('kwiat', 'kwiat3', 'kwiat2')[k % 3], (x, y, 0.35), (0.45, 0.45, 0.3), 1200 + k, 6)


# ---------------------------------------------------------------- the trampled corner (rabbits, boars, goblins)
def raided():
    global G
    G = 'szkody'
    # a turnip patch north of the garden, half trampled
    ground_poly('gleba', [(-60.0, 21.5), (-33.0, 21.5), (-33.0, 46.0), (-60.0, 46.0)], 0.08)
    rr = random.Random(77)
    for row in range(6):
        y = 24.0 + row * 3.9
        x = -58.0
        while x < -35.0:
            dmg = (x < -44.0 and y > 30.0) or rr.random() < 0.25
            if dmg:
                blob('zdeptane', (x, y + rr.uniform(-0.5, 0.5), 0.12), (1.1, 0.7, 0.1), int(x * 13 + y * 7), 6, (0, 0, rr.uniform(0, 3)))
                if rr.random() < 0.4:
                    hull('kapusta2', [(x + rr.uniform(-0.6, 0.6), y + rr.uniform(-0.6, 0.6), 0.1 + rr.uniform(0, 0.15)) for _ in range(5)])
            else:
                blob('nac', (x, y, 0.5), (0.7, 0.7, 0.55), int(x * 17 + y * 3), 7)
                cyl('kwiat3', (x + 0.3, y - 0.2, 0.1), 0.35, 0.35, 5, 0.2)
            x += 2.6
    # torn fence on the patch's west and north edge: posts knocked askew, rails on the ground
    for k, (x, y, rx, ry) in enumerate(((-61.0, 24.0, 0.0, 0.0), (-61.0, 31.0, 0.3, 0.1), (-61.0, 38.0, -0.15, 0.4),
                                        (-61.0, 45.0, 0.0, 0.0), (-54.0, 47.5, 0.5, 0.0), (-47.0, 47.5, 0.0, 0.0),
                                        (-40.0, 47.5, -0.35, -0.2), (-33.0, 47.5, 0.0, 0.0))):
        with place((x, y, 0), rx=rx, ry=ry):
            boxr('belki', -0.25, 0.25, -0.25, 0.25, -0.3, 2.8)
    beam('drewno', (-61.0, 24.0, 2.75), (-61.0, 30.4, 0.3), 0.3, 0.32)
    beam('drewno', (-47.0, 47.5, 2.75), (-40.0, 47.5, 2.75), 0.3, 0.32)
    beam('drewno', (-47.0, 47.5, 1.3), (-40.6, 47.5, 1.3), 0.3, 0.32)
    beam('drewno', (-61.0, 45.0, 2.75), (-54.0, 47.5, 2.75), 0.3, 0.32)
    for k, (a, b_) in enumerate((((-59.5, 33.5), (-57.0, 39.2)), ((-60.0, 40.0), (-55.6, 42.0)), ((-52.0, 49.0), (-46.0, 50.5)),
                                  ((-45.0, 15.5), (-41.0, 13.9)), ((-43.5, 20.0), (-38.0, 20.8)))):
        beam('drewno', (a[0], a[1], 0.17), (b_[0], b_[1], 0.17), 0.3, 0.32)
    # torn garden-fence boards trampled into the bed (the old TornWattle)
    for k, (x, y, rz) in enumerate(((-44.5, 19.5, 0.3), (-42.0, 22.5, -0.6))):
        with place((x, y, 0.1), rz=rz):
            boxr('deski', -1.8, 1.8, -0.5, 0.5, 0, 0.25)
    # rabbit burrows (earth mounds with dark holes)
    for k, (x, y, rz) in enumerate(((-56.0, 33.0, 0.5), (-50.0, 42.0, 2.0), (-38.0, 38.0, 1.0), (-57.5, 43.5, 3.0),
                                    (-36.0, 27.0, 4.2))):
        with place((x, y, 0), rz=rz):
            hull('gleba', [(math.cos(a) * 1.6, math.sin(a) * 1.3, 0) for a in [i * 0.9 for i in range(7)]] +
                 [(0.4, 0.0, 0.9), (-0.6, 0.2, 0.7), (0.0, -0.6, 0.6)])
            hull('czern', [(1.35 + dx, dy, dz) for dx in (0, 0.15) for dy in (-0.45, 0.45) for dz in (0.05, 0.6)])
    # boar wallow: a muddy hollow with puddles and churned clods
    ground_poly('bloto', ellipse_pts(-47.5, 35.0, 5.5, 3.8, 12, 31, 0.15, 0.4), 0.12)
    ground_poly('kaluza', ellipse_pts(-48.0, 35.3, 2.6, 1.5, 9, 32, 0.1, 0.4), 0.16)
    for k in range(16):
        a = rr.uniform(0, 6.28)
        d = rr.uniform(5.5, 8.5)
        rock('gleba2' if k % 2 else 'gleba', (-47.5 + d * math.cos(a), 35.0 + d * math.sin(a) * 0.75, 0.1),
             (rr.uniform(0.5, 1.0), rr.uniform(0.4, 0.8), rr.uniform(0.3, 0.6)), 400 + k, 7, flat=0.2)
    for k in range(10):   # hoof prints (little dark pairs) towards the fence gap
        x, y = -47.0 + k * 0.4, 31.0 - k * 1.3
        for d in (-0.15, 0.15):
            boxr('bloto', x + d - 0.1, x + d + 0.1, y - 0.25, y + 0.25, 0.08, 0.12)
    # goblin traces: a dropped patched sack spilling turnips, a broken basket, a crude spear stuck in the ground
    sack((-39.0, 31.0, 0), 1.1, (0.0, 1.35, 0.3), seed=880, m='worek2')
    boxr('szmata2', -39.6, -38.4, 30.7, 31.4, 1.4, 1.6)
    for k in range(5):
        cyl('kwiat3', (-36.6 + k * 0.6, 31.4 + (k % 2) * 0.7, 0.05), 0.42, 0.55, 6, 0.25)
        cyl('nac', (-36.6 + k * 0.6, 31.4 + (k % 2) * 0.7, 0.6), 0.2, 0.5, 4, 0.05)
    with place((-42.5, 26.0, 0), rz=0.6, rx=1.45):
        cyl('wiklina', (0, 0, 0), 0.85, 1.15, 7, 1.0)
    for k in range(3):
        beam('wiklina', (-41.0 + k * 0.7, 27.5, 0.1), (-40.0 + k * 0.5, 28.3, 0.2), 0.12, 0.12)
    # a crude goblin spear dropped on the ground, pointing at the house (lying, so no upright pole near the fence)
    limb('kora', (-44.0, 40.5, 0.2), (-38.5, 43.0, 0.35), 0.13, 0.1, 4)
    hull('k_dark', [(-38.5 + dx, 43.0 + dy, 0.35 + dz) for dx, dy, dz in ((0, -0.2, 0), (0, 0.2, 0), (0, 0, 0.2), (0, 0, -0.2), (0.95, 0.45, 0.0))])
    # gnawed and dragged cabbages on the way out of the garden
    for k, (x, y) in enumerate(((-34.0, 20.5), (-36.5, 25.0), (-58.5, 21.0), (-50.5, 47.9))):
        cabbage((x, y, 0.05), 0.55, 1400 + k, 'kapusta2')


# ---------------------------------------------------------------- render-only context
def round_tree(x, y, s, seed, mats=('c_tree3', 'c_tree')):
    limb('c_trunk', (x, y, -0.5), (x, y, 5 * s), 0.6 * s, 0.4 * s, 5)
    blob(mats[0], (x, y, 8 * s), (4.2 * s, 4.0 * s, 3.6 * s), seed, 12)
    blob(mats[1], (x + 1.5 * s, y + 1.0 * s, 10 * s), (2.8 * s, 2.6 * s, 2.4 * s), seed + 1, 10)


def pine(x, y, s, m):
    limb('c_trunk', (x, y, -0.5), (x, y, 3 * s), 0.5 * s, 0.4 * s, 5)
    for k in range(4):
        cyl(m, (x, y, (2.5 + k * 3.0) * s), (4.2 - k * 0.9) * s, 4.2 * s, 7, 0.4 * s)


def context_scene():
    global G
    G = 'ctx'
    rr = random.Random(9)
    poly('c_grass', [(-1200, -1200, 0), (1200, -1200, 0), (1200, 1200, 0), (-1200, 1200, 0)])
    # the path continues south to the merchant road (east-west)
    poly('c_road', [(-2.4, -61, 0.04), (4.4, -61, 0.04), (8, -190, 0.04), (0, -190, 0.04)])
    poly('c_road', [(-900, -196, 0.05), (900, -196, 0.05), (900, -182, 0.05), (-900, -182, 0.05)])
    # gentle green hills, a hedge of trees round the farm, the forest north, far blue ridges
    for k in range(16):
        a = rr.uniform(0, 2 * math.pi)
        d = rr.uniform(150, 420)
        x, y = math.cos(a) * d, math.sin(a) * d
        if y < -120 and abs(x) < 120:
            continue
        blob('c_hill' if k % 2 else 'c_hill2', (x, y, -8), (rr.uniform(60, 120), rr.uniform(50, 100), rr.uniform(14, 30)), 3000 + k, 16)
    k = 0
    while k < 46:
        a = rr.uniform(0, 2 * math.pi)
        d = rr.uniform(78, 190)
        x, y = math.cos(a) * d * 1.05, math.sin(a) * d
        if y < -55 and abs(x) < 55:
            continue
        if x < 0 and y < 0 and d < 175:          # keep the camera's line of sight (south-west) clear
            continue
        if y < -150 and -40 < x < 60:
            continue
        if y > 40 or rr.random() < 0.4:
            pine(x, y, rr.uniform(1.4, 2.2), ('c_tree', 'c_tree2', 'c_tree3')[k % 3])
        else:
            round_tree(x, y, rr.uniform(1.1, 1.6), 3100 + k)
        k += 1
    for k in range(12):
        x = -1500 + k * 270 + rr.uniform(-60, 60)
        y = 1300 + rr.uniform(-150, 150)
        cyl('c_far' if k % 2 else 'c_far2', (x, y, -5), rr.uniform(200, 280), rr.uniform(140, 260), 6, 0.0, (0, 0, rr.uniform(0, 3)))
    for k in range(8):
        rock('c_rock', (rr.uniform(-160, 160), rr.uniform(70, 160), 0.5), (rr.uniform(3, 6), rr.uniform(2, 5), rr.uniform(2, 4)), 3500 + k, 9, flat=0.3)
    for (fx, fy, frz) in FIGS:
        with place((fx, fy, 0), rz=frz):
            boxr('c_man', -0.55, -0.05, -0.3, 0.3, 0, 2.2)
            boxr('c_man', 0.05, 0.55, -0.3, 0.3, 0, 2.2)
            boxr('c_man', -0.65, 0.65, -0.38, 0.38, 2.2, 4.0)
            boxr('c_man', -1.0, -0.68, -0.3, 0.3, 2.0, 3.9)
            boxr('c_man', 0.68, 1.0, -0.3, 0.3, 2.0, 3.9)
            box('c_man', (0, 0, 4.5), (0.8, 0.8, 1.0))


FIGS = [(-6.0, -13.0, 0.3), (2.0, 0.0, 2.6)]     # the farmer's spot (Data/Areas/meadows NPC_SPOTS.farmer) and a player
FX = []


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
    org = Vector(((min(xs) + max(xs)) / 2, (min(ys) + max(ys)) / 2, min(zs))) if g != 'ctx' else Vector()
    bmesh.ops.translate(out, verts=out.verts, vec=-org)
    name = ('farma_' if g != 'ctx' else 'ctx_') + g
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
    stops = [(0.0, '#D9A27A'), (0.05, '#B08C84'), (0.16, '#6E6E8C'), (0.4, '#3A4466'), (1.0, '#1C2238')]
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
    sc.render.threads = 1
    sc.render.resolution_x, sc.render.resolution_y = 1280, 800
    sc.view_settings.view_transform = 'AgX'
    sc.view_settings.look = 'AgX - Medium High Contrast'
    sc.view_settings.exposure = float(arg('--exposure', '0.55'))
    setup_world()
    sun = bpy.data.objects.new('sun', bpy.data.lights.new('sun', 'SUN'))
    sun.data.energy = 3.2
    sun.data.color = (1.0, 0.62, 0.42)
    sun.data.angle = 0.05
    sun.rotation_euler = Euler((math.radians(66), 0, math.radians(-40)), 'XYZ')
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
        ((-92.0, -118.0, 84.0), (4.0, 4.0, 0.0), 24, 'PERSP'),       # (1) 3/4 game camera from the south-west
        ((118.0, -58.0, 58.0), (0.0, 10.0, 4.0), 24, 'PERSP'),       # (2) from the south-east over the wheat field
        ((2.0, 0.0, 300.0), (2.0, 0.0001, 0.0), 0, 'ORTHO'),          # (3) top-down footprint
        ((3.0, -56.0, 5.6), (6.0, 12.0, 8.0), 20, 'PERSP'),          # (4) player eye on the path from the road
        ((-30.0, -16.0, 9.0), (-42.0, 2.0, 5.0), 26, 'PERSP'),       # (5) check: garden, scarecrows (not in the montage)
        ((-30.0, 30.0, 14.0), (-48.0, 38.0, 1.0), 24, 'PERSP'),      # (6) check: the trampled corner (not in the montage)
    ]
    only = [int(c) for c in arg('--shots', '1234')]
    for i, (loc, tgt, lens, kind) in enumerate(shots, 1):
        if i not in only:
            continue
        cam.location = loc
        look_at(cam, tgt)
        cam.data.type = kind
        if kind == 'ORTHO':
            cam.data.ortho_scale = 200.0
            cam.rotation_euler = (0, 0, 0)
        else:
            cam.data.lens = lens
        cam.data.clip_end = 4000
        sc.render.filepath = os.path.join(HERE, '%s_%d.png' % (VER, i))
        bpy.ops.render.render(write_still=True)
        print('RENDER', sc.render.filepath)


def main():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    farmhouse()
    barn()
    granary()
    coop()
    pigsty()
    yard()
    garden()
    fields()
    orchard()
    raided()
    sc = bpy.context.scene
    model = bpy.data.collections.new('farma_lak')
    sc.collection.children.link(model)
    objs = []
    for g in sorted(BM):
        o = build_group(g, BM[g], model)
        objs.append(o)
        print('  %-18s %6d tris  %d mats' % (o.name, tris([o]), len(o.data.materials)))
    BM.clear()
    n = tris(objs)
    ref = marker(model)
    bpy.context.view_layer.update()
    vs = [(o.matrix_world @ v.co) for o in objs for v in o.data.vertices]
    print('TRIS', n, 'OBJECTS', len(objs), 'BBOX', [round(min(v[i] for v in vs), 1) for i in range(3)],
          [round(max(v[i] for v in vs), 1) for i in range(3)])
    print('LIGHTS', [tuple(round(c, 1) for c in p) for p, _, _ in LIGHTS])
    print('FX', FX)
    for o in objs + [ref]:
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
        build_group('ctx', BM['ctx'], ctxc)
        render_all()


main()
