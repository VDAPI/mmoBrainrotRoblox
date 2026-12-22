"""Postój Kupców v01 (swiat.woz-kupiecki): the merchants' waystation on the Kupiecki Trakt, Szepczące Łąki (lvl 1-20).

A busy, safe roadside rest stop for caravans, set beside the trade road (not on it): a gravel pull-in leads off the
road into a wide open yard of packed earth. Two big covered merchant wagons with hooped canvas tops (one in the
merchants' blue with the gold ring mark, one cream with red stripes) stand parked on the east side with their goods
unloaded around them: crates, barrels, rolled carpets, sacks and wicker cages of chickens. Behind them a horse line
(hitching rail with a long trough) with three tethered horses and a fenced paddock with two more horses, a pack mule,
a haystack and bales. At the back west a small timber inn ("Pod Złotym Kuflem") of plaster and dark beams on a stone
plinth, warm windows, a porch with benches and a gold tankard board, a woodshed and trestle tables with benches in
front. A row of three striped market stalls (cloth and carpets, produce, pottery) faces the yard from the west. In the
middle a campfire ring with log benches and a pot. Lanterns sit on posts around the yard and at the pull-in; on the
verge a milestone and a signpost (arms at different heights), low kerb stones keep the road edge clear. A few oaks
frame the back. The middle of the yard stays open for players.

Units: 1 Blender unit = 1 stud. Origin = centre of the yard at ground level. The road runs along X at y = -57
(render-only context, 14 wide, edge at y = -50); the model sits on its +Y side. Blender Z up, the GLB is Y up.
One object per element group (postoj_<group>), each with its own material slots, object origin = bottom centre;
the 1-stud marker cube `world_merchant_waystation_01__ref` sits at the scene origin.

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
REF = 'world_merchant_waystation_01'
PREFIX = 'postoj_'

PAL = {
    # wood
    'drewno': '#6E4A2E', 'deski': '#8A6240', 'belki': '#3B2A1F', 'kora': '#5A4130', 'sloj': '#C9A574',
    # inn: plaster, stone plinth, slate-brown roof, shutters, warm windows
    'tynk': '#D8CDB6', 'kamien': '#8E8C88', 'kamien2': '#6E6C68', 'dach': '#5A3F36', 'dach2': '#41302A',
    'okiennice': '#2F4652', 'kwiat': '#C9603A', 'kwiat2': '#E0C050', 'lisc': '#4F7A32',
    # canvas
    'p_czerw': '#A2442F', 'p_krem': '#E6D3AE', 'p_nieb': '#3F587A', 'p_ziel': '#3F6B5A', 'p_musz': '#C9963A',
    'plotno': '#E2D6B8', 'kupiec': '#3E5A7A', 'cien': '#1A1612', 'lata': '#8A7350',
    # rope, metal, goods
    'lina': '#B39B6E', 'metal': '#2A2A2E', 'zloto': '#D4A548', 'zloto_c': '#B5852F',
    'jablko': '#B8352A', 'kapusta': '#7FA05A', 'chleb': '#C08A4A', 'ser': '#E0B850', 'beczka': '#7A5233',
    'obrecz': '#3A3634', 'sukno_f': '#5B3A6E', 'sukno_t': '#2F6B6E', 'sukno_s': '#D49A3A', 'dywan': '#7A2E2A',
    'dywan2': '#D4B07A', 'dywan3': '#2F5A6E', 'worek': '#A8936A', 'dzban': '#A8603E', 'dzban2': '#C47C52',
    'wiklina': '#A88A5A', 'kura': '#EDE6D6', 'kura2': '#9A6A3E', 'grzebien': '#C0392B', 'dziob': '#D49A3A',
    'piana': '#F2EEE2', 'popiol': '#3A3532', 'woz_kolo': '#B5652F', 'woz_farba': '#4A6E8A', 'woz2_farba': '#7A3B2E',
    'woz2_kolo': '#C9963A', 'siano': '#C9AE5A', 'siano2': '#A88E46', 'woda': '#3E5F73',
    # animals
    'kon': '#6B4630', 'kon2': '#B8AC98', 'kon3': '#3A2A22', 'mul': '#5E554C', 'grzywa': '#2E2420',
    'grzywa2': '#E8E0CC', 'pysk': '#3A302A', 'kopyto': '#2A2420', 'oczy': '#1C1A1A', 'but': '#4A3020',
    # trees
    'pien': '#4A3828', 'korona': '#3F6136', 'korona2': '#557A45', 'korona3': '#4A6E3D',
    # light
    'ogien': '#FFB35C', 'okno': '#FFB35C', 'wnetrze': '#E0904A', 'plomien': '#FF7A1F', 'plomien2': '#FFD27A',
}
EMIT = {'ogien': 1.8, 'okno': 1.6, 'wnetrze': 0.9, 'plomien': 1.2, 'plomien2': 1.8}
ROUGH = {'metal': 0.45, 'zloto': 0.35, 'zloto_c': 0.4, 'jablko': 0.55, 'woda': 0.1}
METAL = {'metal': 0.6, 'zloto': 0.85, 'zloto_c': 0.8}
CTX = {'c_grass': '#557A45', 'c_grass2': '#4A6E3D', 'c_hill': '#4E7040', 'c_ground': '#6A5A45', 'c_dirt': '#7A6850',
       'c_dirt2': '#6E5C48', 'c_rut': '#5A4A3A', 'c_gravel': '#7E7262', 'c_rock': '#6E6A63', 'c_pine': '#24442F',
       'c_pine2': '#2B4C35', 'c_trunk': '#3A2D22', 'c_snow': '#DCE5F0', 'c_far': '#3A4660', 'c_far2': '#465373',
       'c_man': '#3C4560', 'c_oak': '#3A5A34', 'c_oak2': '#46683C'}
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
    x0, x1 = min(x0, x1), max(x0, x1)
    y0, y1 = min(y0, y1), max(y0, y1)
    z0, z1 = min(z0, z1), max(z0, z1)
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



# ---------------------------------------------------------------- canvas
STRIPES = {'czerw': ('p_czerw', 'p_krem'), 'nieb': ('p_nieb', 'p_krem'), 'ziel': ('p_ziel', 'p_musz'),
           'musz': ('p_musz', 'p_krem')}

def scallops(p0, p1, n, z, depth, a, b, out):
    """Hanging triangular valance between p0 and p1 (xy), top at z; out = outward normal (xy)."""
    p0, p1 = Vector(p0), Vector(p1)
    o = Vector((out[0], out[1], 0)) * 0.08
    for i in range(n):
        q0 = p0.lerp(p1, i / n)
        q1 = p0.lerp(p1, (i + 1) / n)
        qm = (q0 + q1) / 2
        pts = []
        for d in (Vector((0, 0, 0)), o):
            pts += [Vector((q0.x, q0.y, z)) + d, Vector((q1.x, q1.y, z)) + d, Vector((qm.x, qm.y, z - depth)) + d]
        hull(a if i % 2 == 0 else b, pts)



def market_awning(L=8.0, D=4.5, h0=6.0, h1=4.4, stripes='nieb', ns=8):
    """Stolen market stall canopy. Local: along X, back at y=0 (high), front at y=-D (low)."""
    a, b = STRIPES[stripes]
    for i in range(ns):
        x0 = -L / 2 + L * i / ns
        x1 = -L / 2 + L * (i + 1) / ns
        hull(a if i % 2 == 0 else b, [(x0, 0, h0), (x1, 0, h0), (x0, -D, h1), (x1, -D, h1),
                                      (x0, 0, h0 - 0.15), (x1, 0, h0 - 0.15), (x0, -D, h1 - 0.15), (x1, -D, h1 - 0.15)])
    scallops((-L / 2, -D - 0.02), (L / 2, -D - 0.02), ns, h1 - 0.1, 0.75, a, b, (0, -1))
    for sx in (-1, 1):
        beam('drewno', (sx * (L / 2 - 0.2), -D + 0.2, 0), (sx * (L / 2 - 0.2), -D + 0.2, h1), 0.3)
        beam('drewno', (sx * (L / 2 - 0.2), -0.2, 0), (sx * (L / 2 - 0.2), -0.2, h0), 0.3)
    beam('drewno', (-L / 2, -D + 0.2, h1 - 0.1), (L / 2, -D + 0.2, h1 - 0.1), 0.25)



def wheel(c, r, rot, m='woz_kolo'):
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
        hull(m, pts, M)
    for i in range(5):
        a = 2 * math.pi * i / 5 + 0.3
        hull('deski', [(0.3 * math.cos(a) + dx, 0.3 * math.sin(a) + dy, dz) for dx, dy in ((0, 0),) for dz in (-0.1, 0.1)] +
             [((r - 0.3) * math.cos(a) + q * math.sin(a) * 0.12, (r - 0.3) * math.sin(a) - q * math.cos(a) * 0.12, dz)
              for q in (-1, 1) for dz in (-0.12, 0.12)] +
             [(0.4 * math.cos(a) + q * math.sin(a) * 0.12, 0.4 * math.sin(a) - q * math.cos(a) * 0.12, dz)
              for q in (-1, 1) for dz in (-0.12, 0.12)], M)
    hull('metal', [(0.5 * math.cos(2 * math.pi * i / 6), 0.5 * math.sin(2 * math.pi * i / 6), z)
                   for i in range(6) for z in (-0.35, 0.35)], M)


def horse(c, rz, col, mane, graze=False, mule=False, blanket=None, seed=0):
    """Stolen horse (or pack mule), local forward = +X, about 4.4 studs at the withers."""
    with place(c, rz=rz), scaled(0.86 if mule else 1.0):
        blob(col, (0, 0, 3.45), (2.2, 0.95, 1.0), seed, 12)
        blob(col, (1.35, 0, 3.55), (1.0, 0.92, 1.05), seed + 1, 10)
        blob(col, (-1.4, 0, 3.6), (1.05, 0.98, 1.05), seed + 2, 10)
        for lx in (1.45, -1.5):
            for ly in (-0.5, 0.5):
                kx = 0.1 if (lx > 0 and ly > 0 and graze) else 0.0
                limb(col, (lx, ly, 3.1), (lx + kx, ly, 0.45), 0.34, 0.2, 5)
                box('kopyto', (lx + kx, ly, 0.22), (0.46, 0.44, 0.44))
        if graze:
            nb, nt = Vector((1.9, 0, 3.9)), Vector((3.1, 0, 1.9))
            hb, ht = Vector((3.0, 0, 2.1)), Vector((3.5, 0, 0.45))
        else:
            nb, nt = Vector((1.9, 0, 3.9)), Vector((2.75, 0, 5.75))
            hb, ht = Vector((2.65, 0, 5.85)), Vector((4.05, 0, 4.75))
        limb(col, nb, nt, 0.68, 0.42, 6)
        limb(col, hb, ht, 0.46, 0.3, 6)
        limb('pysk', ht - (ht - hb).normalized() * 0.35, ht + (ht - hb).normalized() * 0.05, 0.31, 0.27, 6)
        up = Vector((0, 0, 1))
        side = Vector((0, 1, 0))
        for s in (-1, 1):
            ep = hb + (ht - hb) * 0.28 + side * s * 0.4
            box('oczy', ep, (0.18, 0.06, 0.14))
            eb = hb + side * s * 0.22 + up * 0.2
            elen = 1.0 if mule else 0.55
            limb(col if not mule else 'mul', eb, eb + Vector((-0.25, s * 0.25 * (2 if mule else 1), elen)), 0.15, 0.0, 4)
        # mane along the top of the neck, forelock, tail
        if mule:
            beam(mane, nb + Vector((-0.2, 0, 0.7)), nt + Vector((0, 0, 0.45)), 0.22, 0.12)
            limb(col, (-2.3, 0, 3.9), (-2.6, 0, 2.2), 0.14, 0.1, 4)
            limb(mane, (-2.6, 0, 2.3), (-2.65, 0, 1.4), 0.24, 0.05, 5)
        else:
            beam(mane, nb + Vector((-0.35, 0, 0.75)), nt + Vector((-0.15, 0, 0.45)), 0.3, 0.26)
            limb(mane, hb + up * 0.3, hb + (ht - hb) * 0.3 + up * 0.35, 0.18, 0.05, 4)
            limb(mane, (-2.2, 0, 4.0), (-2.9, 0, 1.4), 0.32, 0.12, 5)
        if blanket:   # a merchant's striped blanket with a saddle on top
            for i in range(4):
                x0 = -1.0 + i * 0.6
                boxr(STRIPES[blanket][i % 2], x0, x0 + 0.6, -1.05, 1.05, 3.95, 4.1)
                for s in (-1, 1):
                    boxr(STRIPES[blanket][i % 2], x0, x0 + 0.6, s * 1.05 - 0.06, s * 1.05 + 0.06, 2.9, 4.0)
            hull('but', [(-0.6, -0.7, 4.1), (0.6, -0.7, 4.1), (-0.6, 0.7, 4.1), (0.6, 0.7, 4.1), (-0.85, 0, 4.75),
                         (0.7, 0, 4.6)])
        if mule:      # pack saddle with two sacks
            boxr('lata', -0.9, 0.9, -1.0, 1.0, 4.0, 4.35)
            beam('drewno', (-0.7, 0, 4.55), (0.7, 0, 4.55), 0.25)
            for s in (-1, 1):
                sack((0.0, s * 1.35, 2.5), 0.75, (s * 0.15, 0, 0), seed + 5 + s, 'worek')



# ---------------------------------------------------------------- helpers
def lamp_post(x, y, h=5.2, size=0.95):
    """Lantern standing on top of a post (no arm, nothing hanging)."""
    boxr('kamien2', x - 0.6, x + 0.6, y - 0.6, y + 0.6, -0.2, 0.45)
    limb('drewno', (x, y, 0.3), (x, y, h), 0.24, 0.2, 6)
    boxr('belki', x - 0.5, x + 0.5, y - 0.5, y + 0.5, h - 0.05, h + 0.15)
    lantern((x, y, h + 0.15 + 0.55 * size), size, True)


def tree(x, y, s, seed):
    rr = random.Random(seed)
    limb('pien', (x, y, -0.4), (x + rr.uniform(-0.4, 0.4), y + rr.uniform(-0.4, 0.4), 7.5 * s), 1.1 * s, 0.7 * s, 6)
    for k in range(3):
        a = rr.uniform(0, 6.28) + k * 2.1
        limb('pien', (x, y, 5.5 * s), (x + 3.6 * s * math.cos(a), y + 3.6 * s * math.sin(a), 9.0 * s), 0.5 * s, 0.25 * s, 5)
    blob('korona', (x, y, 11.0 * s), (6.4 * s, 6.0 * s, 4.4 * s), seed, 14)
    for k in range(3):
        a = rr.uniform(0, 6.28) + k * 2.1
        blob(('korona2', 'korona3', 'korona2')[k], (x + 4.0 * s * math.cos(a), y + 4.0 * s * math.sin(a),
                                                     rr.uniform(9.0, 12.5) * s),
             (3.8 * s, 3.6 * s, 3.0 * s), seed + 10 + k, 12)


def log_bench(c, rz, L=3.6):
    with place(c, rz=rz):
        limb('kora', (-L / 2, 0, 0.55), (L / 2, 0, 0.55), 0.6, 0.55, 6)
        cyl('sloj', (-L / 2 - 0.02, 0, 0.55), 0.5, 0.05, 6, None, (0, math.pi / 2, 0))
        cyl('sloj', (L / 2 - 0.03, 0, 0.55), 0.48, 0.05, 6, None, (0, math.pi / 2, 0))


def mug(c, s=1.0):
    x, y, z = c
    cyl('drewno', (x, y, z), 0.22 * s, 0.5 * s, 6)
    cyl('piana', (x, y, z + 0.5 * s), 0.2 * s, 0.08 * s, 6)


def carpet_roll(c, L, r, rot, m1, m2):
    """Rolled carpet lying along its local X: body + lighter spiral ends."""
    M = mtx(c, rot)
    pts = [(sx * L / 2, r * math.cos(2 * math.pi * (i + 0.5) / 7), r * math.sin(2 * math.pi * (i + 0.5) / 7))
           for i in range(7) for sx in (-1, 1)]
    hull(m1, pts, M)
    for sx in (-1, 1):
        hull(m2, [(sx * (L / 2 + 0.02 * (1 + sx)), 0.8 * r * math.cos(2 * math.pi * (i + 0.5) / 7),
                   0.8 * r * math.sin(2 * math.pi * (i + 0.5) / 7)) for i in range(7)] +
             [(sx * (L / 2 + 0.06), 0.8 * r * math.cos(2 * math.pi * (i + 0.5) / 7),
               0.8 * r * math.sin(2 * math.pi * (i + 0.5) / 7)) for i in range(7)], M)
    for t in (-0.3, 0.3):
        hull('lina', [(t * L + dx, (r + 0.04) * math.cos(2 * math.pi * (i + 0.5) / 7),
                       (r + 0.04) * math.sin(2 * math.pi * (i + 0.5) / 7)) for i in range(7) for dx in (-0.08, 0.08)], M)


def chicken(c, rz, s=1.0, m='kura'):
    with place(c, rz=rz), scaled(s):
        blob(m, (0, 0, 0.45), (0.45, 0.32, 0.33), 5, 8)
        blob(m, (0.38, 0, 0.78), (0.17, 0.15, 0.18), 6, 6)
        hull('dziob', [(0.53, -0.04, 0.78), (0.53, 0.04, 0.78), (0.53, 0, 0.72), (0.66, 0, 0.76)])
        box('grzebien', (0.38, 0, 0.98), (0.2, 0.05, 0.1))
        hull(m, [(-0.35, -0.1, 0.55), (-0.35, 0.1, 0.55), (-0.6, 0, 0.95), (-0.5, 0, 0.5)])


def chicken_cage(c, rz, n=2, seed=0):
    """Wicker crate with vertical slats only, a couple of hens inside."""
    with place(c, rz=rz):
        W, D, H = 2.0, 1.4, 1.2
        boxr('wiklina', -W / 2, W / 2, -D / 2, D / 2, 0, 0.14)
        boxr('wiklina', -W / 2, W / 2, -D / 2, D / 2, H - 0.12, H)
        for k in range(7):
            x = -W / 2 + 0.05 + (W - 0.1) * k / 6
            for sy in (-1, 1):
                boxr('wiklina', x - 0.05, x + 0.05, sy * D / 2 - 0.05, sy * D / 2 + 0.05, 0.1, H - 0.1)
        for k in range(5):
            yy = -D / 2 + 0.05 + (D - 0.1) * k / 4
            for sx in (-1, 1):
                boxr('wiklina', sx * W / 2 - 0.05, sx * W / 2 + 0.05, yy - 0.05, yy + 0.05, 0.1, H - 0.1)
        rr = random.Random(seed)
        for k in range(n):
            chicken((-0.45 + k * 0.9, rr.uniform(-0.15, 0.15), 0.12), rr.uniform(-0.6, 0.6), 0.85,
                    'kura' if (k + seed) % 2 else 'kura2')


def basket(c, r, m):
    x, y, z = c
    cyl('wiklina', (x, y, z), r * 0.8, r * 0.8, 7, r)
    blob(m, (x, y, z + r * 0.8), (r * 0.9, r * 0.9, r * 0.35), int(r * 100), 8)
    if m == 'jablko':
        for k in range(4):
            a = k * 1.7
            apple((x + 0.45 * r * math.cos(a), y + 0.45 * r * math.sin(a), z + r * 0.95), 0.3)


def trestle_table(c, rz, L=5.0):
    with place(c, rz=rz):
        boxr('deski', -L / 2, L / 2, -1.1, 1.1, 2.55, 2.85)
        for sx in (-1, 1):
            x = sx * (L / 2 - 0.6)
            for sy in (-1, 1):
                beam('drewno', (x, 0, 2.55), (x, sy * 0.95, 0), 0.22)
            boxr('belki', x - 0.12, x + 0.12, -0.8, 0.8, 1.0, 1.25)
        for sy in (-1, 1):
            boxr('deski', -L / 2 + 0.2, L / 2 - 0.2, sy * 2.05 - 0.4, sy * 2.05 + 0.4, 1.45, 1.7)
            for sx in (-1, 1):
                boxr('drewno', sx * (L / 2 - 0.7) - 0.15, sx * (L / 2 - 0.7) + 0.15, sy * 2.05 - 0.3, sy * 2.05 + 0.3, 0, 1.45)
        mug((-1.4, -0.4, 2.85))
        mug((0.6, 0.5, 2.85))
        mug((1.6, -0.3, 2.85))
        cyl('dzban2', (-0.2, -0.2, 2.85), 0.6, 0.12, 8, 0.7)
        blob('chleb', (-0.2, -0.2, 3.15), (0.45, 0.3, 0.22), 3, 8)


# ---------------------------------------------------------------- the inn
def roof_slab(m, x0, x1, ya, za, yb, zb, th=0.45):
    """Roof plane between edge a (y, z) and edge b, from x0 to x1, thickness th downwards."""
    hull(m, [(x, y, z - d) for x in (x0, x1) for (y, z) in ((ya, za), (yb, zb)) for d in (0, th)])


def shingles(x0, x1, ya, za, yb, zb, n, m='dach2'):
    ang = math.atan2(zb - za, yb - ya)
    for k in range(1, n + 1):
        t = k / (n + 1)
        y, z = ya + (yb - ya) * t, za + (zb - za) * t
        box(m, (0.5 * (x0 + x1), y, z + 0.08), (x1 - x0, 0.55, 0.22), (ang, 0, 0))


def window(x, y, face, z0=4.2, w=2.8, h=2.6):
    """Window on a wall plane at y (face = -1 front / +1 back): frame, glass, one vertical mullion, shutters, flowers."""
    o = face * 0.22
    boxr('okno', x - w / 2, x + w / 2, y + o - 0.06, y + o + 0.06, z0, z0 + h)
    for sx in (-1, 1):
        boxr('belki', x + sx * w / 2 - 0.22, x + sx * w / 2 + 0.22, y + o - 0.15, y + o + 0.15, z0 - 0.2, z0 + h + 0.2)
    boxr('belki', x - w / 2 - 0.2, x + w / 2 + 0.2, y + o - 0.15, y + o + 0.15, z0 + h - 0.05, z0 + h + 0.3)
    boxr('belki', x - 0.09, x + 0.09, y + o - 0.12, y + o + 0.12, z0, z0 + h)
    for sx in (-1, 1):
        boxr('okiennice', x + sx * (w / 2 + 0.25), x + sx * (w / 2 + 1.55), y + o + face * 0.05, y + o + face * 0.25,
             z0 - 0.05, z0 + h + 0.05)
    # sill + flower box
    boxr('deski', x - w / 2 - 0.4, x + w / 2 + 0.4, y + o, y + o + face * 0.9, z0 - 0.55, z0 - 0.05)
    for k in range(5):
        blob('kwiat' if k % 2 else 'kwiat2', (x - w / 2 + 0.2 + k * (w - 0.4) / 4, y + o + face * 0.45, z0 + 0.05),
             (0.32, 0.3, 0.25), k, 6)
    blob('lisc', (x, y + o + face * 0.45, z0 - 0.05), (w / 2 + 0.2, 0.42, 0.22), 9, 10)


def inn():
    """Two-storey inn: stone ground floor, jettied plastered timber-framed upper floor, steep roof. Front faces -Y."""
    global G
    G = 'karczma'
    W, D = 14.0, 8.0          # half sizes of the ground floor walls
    z0, z1, z2 = 1.0, 9.8, 17.6   # floor on the plinth, upper floor, wall top
    J = 1.0                   # jetty of the upper floor (front and back)
    DU = D + J
    ridge = z2 + 1.12 * DU
    eave = 1.8
    with place((-30.0, 38.0, 0)):
        G = 'karczma'
        # plinth + stone ground floor with darker quoins
        boxr('kamien2', -W - 0.5, W + 0.5, -D - 0.5, D + 0.5, -0.4, z0)
        boxr('kamien', -W, W, -D, D, z0, z1)
        for sx in (-1, 1):
            for sy in (-1, 1):
                for k in range(6):
                    zz = z0 + k * 1.45
                    lx, ly = (1.6, 0.9) if k % 2 == 0 else (0.9, 1.6)
                    boxr('kamien2', sx * W - lx if sx > 0 else -W - 0.15, sx * W + 0.15 if sx > 0 else -W + lx,
                         sy * D - ly if sy > 0 else -D - 0.15, sy * D + 0.15 if sy > 0 else -D + ly, zz, zz + 1.35)
        # ground floor windows (stone lintel and sill, two vertical bars, warm glass), the door
        for face in (-1, 1):
            y = face * D
            for x in ((-10.0, -5.0, 5.0, 10.0) if face < 0 else (-9.0, -3.0, 3.0, 9.0)):
                boxr('okno', x - 1.3, x + 1.3, y + face * 0.02 - 0.05, y + face * 0.02 + 0.05, 3.6, 6.6)
                boxr('kamien2', x - 1.8, x + 1.8, y - 0.1 * -face, y + face * 0.35, 6.6, 7.4)
                boxr('kamien2', x - 1.7, x + 1.7, y - 0.1 * -face, y + face * 0.45, 3.1, 3.6)
                for bx in (-0.45, 0.45):
                    boxr('metal', x + bx - 0.07, x + bx + 0.07, y + face * 0.05 - 0.05, y + face * 0.05 + 0.05, 3.6, 6.6)
                for sx in (-1, 1):
                    boxr('okiennice', x + sx * 1.4, x + sx * 2.6, y + face * 0.1, y + face * 0.25, 3.5, 6.7)
        for sx in (-1, 1):
            x = sx * W
            for y in (-3.5, 3.5):
                boxr('okno', x + sx * 0.02 - 0.05, x + sx * 0.02 + 0.05, y - 1.2, y + 1.2, 3.6, 6.4)
                boxr('kamien2', x - 0.1 * -sx, x + sx * 0.35, y - 1.7, y + 1.7, 6.4, 7.2)
                boxr('kamien2', x - 0.1 * -sx, x + sx * 0.45, y - 1.6, y + 1.6, 3.1, 3.6)
        boxr('wnetrze', -2.2, 2.2, -D - 0.02, -D + 0.6, z0, 7.6)
        hull('kamien2', [(sx * 2.9, -D - 0.4 + dy, z) for sx in (-1, 1) for dy in (0, 0.6) for z in (7.6, 8.6)] +
             [(0, -D - 0.4 + dy, 9.2) for dy in (0, 0.6)])
        for sx in (-1, 1):
            boxr('kamien2', min(sx * 2.2, sx * 2.9), max(sx * 2.2, sx * 2.9), -D - 0.4, -D + 0.2, z0, 7.6)
        with place((-2.2, -D - 0.1, z0), rz=-1.25):
            boxr('deski', -0.05, 4.3, -0.14, 0.14, 0.05, 6.5)
            for z in (1.2, 5.0):
                boxr('metal', 0.0, 3.4, -0.18, -0.14, z, z + 0.25)
        LIGHTS.append((tuple(XF @ Vector((0.0, -D + 1.8, 4.5))), 520, (1.0, 0.6, 0.3)))
        # steps up to the door
        boxr('kamien2', -3.2, 3.2, -D - 1.9, -D - 0.5, 0, 0.5)
        boxr('kamien2', -3.2, 3.2, -D - 1.0, -D - 0.5, 0, 1.0)
        # jetty: floor beam and joist ends under the upper storey
        for face in (-1, 1):
            boxr('belki', -W - 0.3, W + 0.3, face * DU - 0.6, face * DU + 0.6, z1 - 0.7, z1)
            for k in range(15):
                x = -W + 0.6 + k * (2 * W - 1.2) / 14
                boxr('belki', x - 0.3, x + 0.3, face * D, face * (DU - 0.2), z1 - 1.3, z1 - 0.6)
        G = 'karczma_pietro'
        # upper storey: plaster with dark timber frame, single braces in the end panels, windows
        boxr('tynk', -W, W, -DU + 0.1, DU - 0.1, z1, z2)
        for face in (-1, 1):
            y = face * DU
            for x in (-W, -9.6, -5.2, -1.0, 1.0, 5.2, 9.6, W):
                boxr('belki', x - 0.4, x + 0.4, y - 0.25, y + 0.25, z1, z2)
            boxr('belki', -W - 0.2, W + 0.2, y - 0.3, y + 0.3, z2 - 0.8, z2)
            boxr('belki', -W - 0.2, W + 0.2, y - 0.3, y + 0.3, z1, z1 + 0.6)
            for sx in (-1, 1):
                beam('belki', (sx * 10.0, y + face * 0.05, z1 + 0.6), (sx * (W - 0.45), y + face * 0.05, z2 - 0.8), 0.45, 0.5)
            for x in (-7.4, -3.1, 3.1, 7.4):
                window(x, y, face, z1 + 2.2, 2.4, 2.8)
            if face < 0:   # the inn's board between the middle posts, fixed flat to the wall
                boxr('belki', -1.0, 1.0, y - 0.35, y - 0.2, z1 + 1.2, z2 - 1.2)
        for sx in (-1, 1):
            x = sx * W
            for y in (-DU, 0, DU):
                boxr('belki', x - 0.25, x + 0.25, y - 0.4, y + 0.4, z1, z2)
            boxr('belki', x - 0.3, x + 0.3, -DU, DU, z2 - 0.8, z2)
            with place((x, 0, 0), rz=sx * math.pi / 2):
                window(-4.5 * sx, 0, -1, z1 + 2.2, 2.4, 2.8)
            beam('belki', (x + sx * 0.05, -0.6 * sx, z1 + 0.6), (x + sx * 0.05, -(DU - 0.5) * sx, z2 - 0.8), 0.45, 0.5)
            # gable
            hull('tynk', [(sx * W * 0.999, -DU, z2), (sx * W * 0.999, DU, z2), (sx * W * 0.999, 0, ridge - 0.6),
                          (sx * (W - 0.4), -DU, z2), (sx * (W - 0.4), DU, z2), (sx * (W - 0.4), 0, ridge - 0.6)])
            cyl('belki', (sx * (W + 0.05), 0, z2 + 3.6), 1.1, 0.2, 8, None, (0, sx * math.pi / 2, 0))
            cyl('okno', (sx * (W + 0.12), 0, z2 + 3.6), 0.8, 0.2, 8, None, (0, sx * math.pi / 2, 0))
            for sy in (-1, 1):
                beam('belki', (sx * (W + 0.1), sy * 4.0, z2), (sx * (W + 0.1), sy * 1.4, z2 + 2.9), 0.4, 0.45)
        # sign: "Pod Złotym Kuflem" board flat on the front wall above the door (a gold tankard, no letters)
        with place((0, -DU - 0.35, z1 + 3.8)):
            boxr('belki', -2.9, 2.9, -0.2, 0.2, -1.6, 1.6)
            boxr('kupiec', -2.6, 2.6, -0.3, 0.1, -1.35, 1.35)
            boxr('zloto', -0.75, 0.55, -0.42, -0.3, -0.9, 0.6)
            boxr('piana', -0.85, 0.65, -0.44, -0.32, 0.45, 0.85)
            hull('zloto', [(0.55, dy, z) for dy in (-0.42, -0.3) for z in (0.3, -0.5)] +
                 [(1.3, dy, z) for dy in (-0.42, -0.3) for z in (0.3, -0.5)])
            boxr('kupiec', 0.62, 1.05, -0.47, -0.29, -0.32, 0.12)
            for sx in (-1, 1):
                cyl('zloto', (sx * 2.0, -0.36, 0.0), 0.32, 0.1, 6, None, (math.pi / 2, 0, 0))
        # roof
        G = 'karczma_dach'
        ey = DU + eave
        ez = z2 - eave * (ridge - z2) / DU
        for face in (-1, 1):
            roof_slab('dach', -W - 1.3, W + 1.3, face * ey, ez, 0.0, ridge)
            shingles(-W - 1.3, W + 1.3, face * ey, ez + 0.02, 0.0, ridge + 0.02, 7)
            beam('belki', (-W - 1.35, face * ey, ez - 0.35), (W + 1.35, face * ey, ez - 0.35), 0.35, 0.3)
        beam('dach2', (-W - 1.4, 0, ridge + 0.15), (W + 1.4, 0, ridge + 0.15), 0.6, 0.7, math.pi / 4)
        for sx in (-1, 1):
            for face in (-1, 1):
                beam('belki', (sx * (W + 1.35), face * ey, ez - 0.2), (sx * (W + 1.35), 0, ridge - 0.1), 0.4, 0.35)
        # a dormer on the front slope with a warm window
        t = 0.45
        yb, zb = -ey + (ey) * t, ez + (ridge - ez) * t
        boxr('tynk', -2.2, 2.2, yb - 0.4, yb + 3.0, zb - 1.0, zb + 3.2)
        boxr('belki', -2.4, 2.4, yb - 0.5, yb - 0.3, zb - 1.0, zb + 3.2)
        boxr('okno', -1.2, 1.2, yb - 0.55, yb - 0.45, zb + 0.1, zb + 2.4)
        boxr('belki', -0.08, 0.08, yb - 0.6, yb - 0.45, zb + 0.1, zb + 2.4)
        for sx in (-1, 1):
            hull('dach', [(sx * 0.0, yb - 1.0, zb + 5.0), (sx * 0.0, yb + 3.6, zb + 5.0), (sx * 3.0, yb - 1.0, zb + 2.6),
                          (sx * 3.0, yb + 3.6, zb + 2.6), (sx * 0.0, yb - 1.0, zb + 4.6), (sx * 3.0, yb - 1.0, zb + 2.2)])
        hull('tynk', [(-2.2, yb - 0.35, zb + 3.2), (2.2, yb - 0.35, zb + 3.2), (0, yb - 0.35, zb + 4.7),
                      (-2.2, yb, zb + 3.2), (2.2, yb, zb + 3.2), (0, yb, zb + 4.7)])
        # chimney on the east end, through the back slope
        boxr('kamien', 8.4, 10.8, 2.0, 4.4, 14.0, ridge + 3.0)
        boxr('kamien2', 8.1, 11.1, 1.7, 4.7, ridge + 3.0, ridge + 3.7)
        boxr('cien', 8.8, 10.4, 2.4, 4.0, ridge + 3.6, ridge + 3.75)
        G = 'karczma'
        # benches along the front wall under the jetty, lanterns by the door
        for sx in (-1, 1):
            boxr('deski', sx * 8.0 - 3.0, sx * 8.0 + 3.0, -D - 1.4, -D - 0.5, 0, 1.6)
            boxr('belki', sx * 8.0 - 2.8, sx * 8.0 + 2.8, -D - 1.35, -D - 0.55, 0, 1.4)
            lantern((sx * 3.6, -D - 0.6, 7.9), 0.8, True)
            boxr('kamien2', sx * 3.6 - 0.5, sx * 3.6 + 0.5, -D - 1.0, -D, 7.0, 7.3)
        # woodshed lean-to on the west gable with stacked logs, chopping block
        with place((-W, 0, 0)):
            for y in (-6.5, 6.5):
                boxr('belki', -5.4, -4.8, y - 0.3, y + 0.3, 0, 6.6)
            hull('dach', [(-5.9, y, 6.4 + d) for y in (-7.3, 7.3) for d in (0, 0.4)] +
                 [(0.0, y, 8.8 + d) for y in (-7.3, 7.3) for d in (0, 0.4)])
            for row in range(5):
                for k in range(10):
                    y = -5.6 + k * 1.3 + (row % 2) * 0.55
                    if y > 5.8:
                        continue
                    cyl('kora', (-4.0, y, 0.55 + row * 1.05), 0.55, 4.0, 6, None, (0, math.pi / 2, 0))
                    cyl('sloj', (-4.05, y, 0.55 + row * 1.05), 0.47, 0.06, 6, None, (0, math.pi / 2, 0))
            cyl('kora', (-8.0, -9.0, 0), 0.8, 1.1, 7)
            cyl('sloj', (-8.0, -9.0, 1.1), 0.72, 0.04, 7)
            beam('drewno', (-8.0, -9.0, 1.2), (-7.4, -8.7, 2.7), 0.18)
            box('metal', (-7.5, -8.75, 1.35), (0.7, 0.12, 0.5), (0, 0, 0.45))


def inn_yard():
    global G
    G = 'lawy'
    trestle_table((-40.0, 21.0, 0), 0.05)
    trestle_table((-23.0, 20.0, 0), -0.08)
    for (x, y) in ((-49.0, 23.5), (-31.5, 19.0)):
        barrel((x, y, 0), 3.0)
        mug((x - 0.3, y + 0.2, 3.05))
    barrel((-13.0, 27.0, 0), 2.6)
    barrel((-11.2, 27.6, 0), 2.6)
    barrel((-12.1, 27.3, 2.6), 2.4)
    sack((-14.5, 25.2, 0), 0.9, (0, 0, 0.4), 31)
    # a two-wheeled handcart resting on its shafts by the inn
    with place((-6.0, 31.0, 0), rz=0.5):
        with place((0, 0, 1.6), ry=-0.22):
            boxr('deski', -2.4, 2.4, -1.6, 1.6, 0, 0.3)
            for sy in (-1, 1):
                boxr('woz2_farba', -2.4, 2.4, sy * 1.6 - 0.1, sy * 1.6 + 0.1, 0.3, 1.3)
            sack((-1.0, -0.6, 0.3), 0.8, (0, 0, 0.3), 33)
            sack((0.6, 0.5, 0.3), 0.8, (0, 0, 1.2), 34)
            blob('kapusta', (1.4, -0.7, 0.8), (0.5, 0.5, 0.45), 35, 8)
        for sy in (-1, 1):
            wheel((0.2, sy * 1.95, 1.5), 1.5, (math.pi / 2, 0, 0), 'woz2_kolo')
            beam('drewno', (2.2, sy * 1.2, 2.1), (5.6, sy * 1.0, 0.15), 0.25)


# ---------------------------------------------------------------- campfire
def campfire():
    global G
    G = 'ognisko'
    cx, cy = -4.0, 2.0
    for k in range(10):
        a = k * 2 * math.pi / 10
        rock('kamien' if k % 3 else 'kamien2', (cx + 2.3 * math.cos(a), cy + 2.3 * math.sin(a), 0.25), (0.65, 0.55, 0.5), 40 + k, 9)
    cyl('popiol', (cx, cy, 0.0), 1.9, 0.12, 8)
    for k in range(5):
        a = k * 2 * math.pi / 5 + 0.3
        limb('drewno', (cx + 1.5 * math.cos(a), cy + 1.5 * math.sin(a), 0.1),
             (cx + 0.2 * math.cos(a), cy + 0.2 * math.sin(a), 1.5), 0.24, 0.18, 5)
    flame((cx, cy, 0.3), 1.9)
    flame((cx + 0.5, cy + 0.3, 0.3), 1.2)
    flame((cx - 0.5, cy - 0.2, 0.3), 1.3)
    LIGHTS.append((tuple(XF @ Vector((cx, cy, 3.2))), 2400, (1.0, 0.52, 0.22)))
    # a cooking pot set on three flat stones at the edge of the embers
    for k in range(3):
        a = 0.6 + k * 2.1
        box('kamien2', (cx + 1.7 + 0.55 * math.cos(a), cy - 1.6 + 0.55 * math.sin(a), 0.3), (0.5, 0.5, 0.6))
    cyl('metal', (cx + 1.7, cy - 1.6, 0.6), 0.75, 1.0, 8, 0.85)
    cyl('kapusta', (cx + 1.7, cy - 1.6, 1.55), 0.72, 0.06, 8)
    # log benches all round
    for k, a in enumerate((0.2, 1.5, 2.7, 3.9, 5.1)):
        log_bench((cx + 5.6 * math.cos(a), cy + 5.6 * math.sin(a), 0), a + math.pi / 2, 3.8 if k % 2 else 3.2)
    # a stump with mugs and a small woodpile
    cyl('kora', (cx - 3.6, cy - 6.2, 0), 0.6, 1.0, 6)
    cyl('sloj', (cx - 3.6, cy - 6.2, 1.0), 0.52, 0.04, 6)
    mug((cx - 3.8, cy - 6.1, 1.04))
    mug((cx - 3.35, cy - 6.4, 1.04))
    for k in range(5):
        cyl('kora', (cx + 6.5, cy + 3.8 + (k % 3) * 0.65 - 0.6, 0.35 + (k // 3) * 0.55), 0.32, 2.0, 5, None,
            (0, math.pi / 2, 0.2))


# ---------------------------------------------------------------- covered wagons
def covered_wagon(canvas='kupiec', paint='woz_farba', wheel_m='woz_kolo', mark=True, stripes=None, seed=0):
    """Local: along X, front (driver) at +X, wheels on the ground, bed floor at z 2.6."""
    rr = random.Random(seed)
    for xx in (-3.6, 3.6):
        boxr('belki', xx - 0.3, xx + 0.3, -3.1, 3.1, 1.75, 2.25)
        for sy in (-1, 1):
            wheel((xx, sy * 3.2, 2.0), 2.0, (math.pi / 2, 0, 0), wheel_m)
    boxr('belki', -5.0, 5.0, -0.35, 0.35, 2.0, 2.3)
    boxr('deski', -5.6, 5.6, -2.6, 2.6, 2.3, 2.7)
    for sy in (-1, 1):
        for k in range(3):
            boxr(paint if k != 1 else 'deski', -5.6, 5.6, sy * 2.6 - 0.12, sy * 2.6 + 0.12, 2.7 + k * 0.6, 3.3 + k * 0.6)
        for xx in (-5.4, -2.6, 0.0, 2.6, 5.4):
            boxr('belki', xx - 0.18, xx + 0.18, sy * 2.72 - 0.12, sy * 2.72 + 0.12, 2.3, 4.6)
    boxr('deski', 5.45, 5.75, -2.6, 2.6, 2.7, 4.2)
    boxr(paint, -5.8, -5.5, -2.6, 2.6, 2.7, 3.9)
    # canvas: flared ends, lower in the middle; hoops show as darker ribs
    R0, R1, zc = 2.95, 2.75, 4.4
    xs = [(-5.7, R0), (0.0, R1), (5.6, R0)]
    n = 8
    for j in range(2):
        (xa, ra), (xb, rb) = xs[j], xs[j + 1]
        for i in range(n):
            a0, a1 = math.pi * i / n, math.pi * (i + 1) / n
            m = canvas
            if stripes and i in (2, 5):
                m = stripes
            pts = []
            for x, r in ((xa, ra), (xb, rb)):
                for a in (a0, a1):
                    for dr in (0.0, -0.15):
                        pts.append((x, (r + dr) * math.cos(a), zc + (r + dr) * math.sin(a)))
            hull(m, pts)
    for x in (-4.4, -1.5, 1.5, 4.4):
        r = R1 + (R0 - R1) * abs(x) / 5.7 + 0.06
        for i in range(n):
            a0, a1 = math.pi * i / n, math.pi * (i + 1) / n
            hull('belki', [(x + dx, rr_ * math.cos(a), zc + rr_ * math.sin(a)) for a in (a0, a1) for rr_ in (r, r + 0.1)
                           for dx in (-0.12, 0.12)])
    # dark openings front and back (goods visible in the back)
    for sx, x in ((-1, -5.0), (1, 5.0)):
        hull('cien', [(x, 2.55 * math.cos(math.pi * i / 8), zc + 2.55 * math.sin(math.pi * i / 8) * 0.95) for i in range(9)] +
             [(x - sx * 0.05, 2.55 * math.cos(math.pi * i / 8), zc + 2.55 * math.sin(math.pi * i / 8) * 0.95) for i in range(9)])
    crate((-4.2, -1.1, 3.8), 2.1, 0.1)
    crate((-4.3, 1.2, 3.7), 1.9, -0.2)
    sack((-4.2, 0.2, 4.8), 0.7, (0, 0, 0.5), seed + 3)
    carpet_roll((-3.9, 0.0, 6.1), 3.8, 0.42, (0, 0, math.pi / 2 + 0.05), 'dywan', 'dywan2')
    # tie ropes at the flared ends
    for x in (-5.6, 5.5):
        for sy in (-1, 1):
            beam('lina', (x, sy * 2.9, 4.4), (x, sy * 2.7, 3.4), 0.1)
    if mark:  # the merchants' ring mark on both sides of the canvas
        a = math.radians(30)
        for s in (-1, 1):
            y = s * (R1 + 0.05) * math.cos(a)
            z = zc + (R1 + 0.05) * math.sin(a)
            M = mtx((0.0, y, z), (-s * (math.pi / 2 - a), 0, 0))
            hull('zloto', [(1.15 * math.cos(2 * math.pi * i / 12), 1.15 * math.sin(2 * math.pi * i / 12), dz)
                           for i in range(12) for dz in (0, 0.08)], M)
            hull(canvas if canvas != 'kupiec' else 'kupiec', [(0.85 * math.cos(2 * math.pi * i / 12), 0.85 * math.sin(2 * math.pi * i / 12), dz)
                                                               for i in range(12) for dz in (0.06, 0.12)], M)
            hull('zloto', [(0.4 * math.cos(2 * math.pi * i / 8), 0.4 * math.sin(2 * math.pi * i / 8), dz)
                           for i in range(8) for dz in (0.1, 0.16)], M)
    # driver's bench, footboard, a lantern on the bench end, a barrel strapped to the side
    boxr('deski', 4.6, 5.6, -2.4, 2.4, 4.4, 4.7)
    boxr('belki', 4.7, 5.5, -2.4, 2.4, 4.7, 5.6)
    boxr('deski', 5.6, 7.0, -2.2, 2.2, 3.0, 3.25, (0, -0.35, 0))
    lantern((5.1, -2.1, 5.3), 0.75, True)
    barrel((1.8, -3.2, 2.35), 1.6, 0.6, (math.pi / 2, 0, 0))
    boxr('deski', 0.6, 3.0, -3.4, -2.75, 2.15, 2.35)
    # the draw pole resting on the ground, a whippletree at its end
    beam('belki', (3.8, 0, 2.0), (11.0, 0, 0.35), 0.4)
    beam('belki', (11.0, -1.6, 0.3), (11.0, 1.6, 0.3), 0.32)


def wagons():
    global G
    G = 'woz'
    with place((30.0, -27.0, 0), rz=0.04), scaled(1.3):
        covered_wagon('kupiec', 'woz_farba', 'woz_kolo', mark=True, seed=1)
    G = 'woz2'
    with place((38.0, -6.0, 0), rz=0.6), scaled(1.3):
        covered_wagon('plotno', 'woz2_farba', 'woz2_kolo', mark=False, stripes='p_czerw', seed=2)


def goods():
    global G
    G = 'towary'
    # unloaded behind the blue wagon (its back faces west, towards the yard)
    crate((18.0, -30.5, 1.2), 2.4, 0.15)
    crate((18.2, -30.4, 3.4), 2.0, -0.1)
    crate((15.6, -29.8, 1.1), 2.2, 0.4)
    crate((18.6, -33.0, 1.0), 2.0, 0.0)
    barrel((14.8, -25.0, 0), 3.0)
    barrel((16.9, -24.6, 0), 3.0)
    barrel((15.9, -22.8, 0), 2.8)
    for k, (m1, m2) in enumerate((('dywan', 'dywan2'), ('dywan3', 'dywan2'), ('sukno_f', 'sukno_s'))):
        carpet_roll((12.2, -31.0 + k * 1.1, 0.5), 4.2, 0.5, (0, 0, math.pi / 2), m1, m2)
    carpet_roll((12.2, -30.45, 1.4), 4.2, 0.5, (0, 0, math.pi / 2), 'sukno_t', 'dywan2')
    carpet_roll((12.2, -29.35, 1.4), 4.2, 0.5, (0, 0, math.pi / 2), 'dywan', 'dywan2')
    for k in range(3):
        sack((20.6 + k * 1.3, -35.0 + (k % 2) * 0.5, 0), 0.85, (0, 0, k * 0.7), 50 + k)
    # behind the cream wagon (its back towards the yard, north-west of it): chicken cages, more cargo
    chicken_cage((26.0, -13.0, 0), 0.4, 2, 1)
    chicken_cage((28.2, -14.6, 0), 0.6, 2, 2)
    chicken_cage((27.0, -13.8, 1.2), 0.5, 1, 3)
    chicken((23.6, -11.6, 0), 2.2, 1.0, 'kura2')
    chicken((25.0, -16.8, 0), -0.5, 1.0, 'kura')
    crate((44.5, -17.5, 1.2), 2.4, 0.6)
    crate((44.6, -17.4, 3.3), 1.8, 0.2)
    barrel((48.5, -12.5, 0), 3.0)
    barrel((50.1, -11.0, 0), 3.0)
    sack((46.8, -20.0, 0), 0.9, (0, 0, 0.3), 60)
    sack((42.6, -20.2, 0), 0.8, (0, 0, 1.1), 61)
    # a handful of goods near the yard: a crate used as a seat by the stalls
    crate((-33.5, -12.0, 1.0), 2.0, 0.3)


# ---------------------------------------------------------------- stalls
def stall(stripes, kind, seed):
    market_awning(9.0, 4.6, 6.2, 4.6, stripes, 9)
    # counter on trestles under the front edge, front skirt board
    boxr('deski', -4.0, 4.0, -4.3, -2.5, 2.6, 2.9)
    boxr(STRIPES[stripes][0], -4.0, 4.0, -4.4, -4.3, 1.2, 2.6)
    for sx in (-1, 1):
        for sy in (-4.0, -2.8):
            boxr('drewno', sx * 3.4 - 0.15, sx * 3.4 + 0.15, sy - 0.15, sy + 0.15, 0, 2.6)
    rr = random.Random(seed)
    if kind == 'cloth':
        for k, m in enumerate(('sukno_f', 'sukno_t', 'sukno_s', 'p_czerw', 'dywan3')):
            cyl(m, (-3.0 + k * 1.5, -3.4, 3.45), 0.5, 1.4, 8, None, (math.pi / 2, 0, 0))
        boxr('dywan', -3.6, 0.2, -4.6, -2.6, 2.9, 2.96)
        boxr('dywan2', -3.2, -0.2, -4.62, -2.9, 2.96, 2.99)
        for k, (m1, m2) in enumerate((('dywan', 'dywan2'), ('dywan3', 'dywan2'), ('sukno_f', 'sukno_s'))):
            carpet_roll((2.6 - k * 0.6, -0.8, 2.4), 4.6, 0.42, (0, math.pi / 2 - 0.35, 0.2 * k), m1, m2)
        crate((-3.0, -0.9, 1.0), 2.0, 0.2)
    elif kind == 'produce':
        for k in range(4):
            basket((-2.8 + k * 1.85, -3.4, 2.9), 0.65, ('jablko', 'kapusta', 'jablko', 'chleb')[k])
        for k in range(3):
            blob('kapusta', (-2.6 + k * 0.9, -1.0, 0.5), (0.5, 0.5, 0.45), 70 + k, 8)
        cyl('ser', (2.4, -1.2, 0), 0.9, 0.7, 8)
        cyl('ser', (2.4, -1.2, 0.7), 0.8, 0.6, 8)
        sack((0.6, -0.8, 0), 0.9, (0, 0, 0.4), seed)
        crate((-2.4, -0.8, 2.4), 1.6, 0.1)
    else:  # pottery and lamps
        for k in range(5):
            jar_x = -3.2 + k * 1.55
            cyl('dzban' if k % 2 else 'dzban2', (jar_x, -3.4, 2.9), 0.4, 0.5, 7, 0.6)
            cyl('dzban' if k % 2 else 'dzban2', (jar_x, -3.4, 3.4), 0.6, 0.5, 7, 0.3)
            cyl('dzban2' if k % 2 else 'dzban', (jar_x, -3.4, 3.9), 0.28, 0.35, 6, 0.36)
        lantern((2.9, -2.9, 3.4), 0.7, True)
        for k in range(3):
            cyl('dzban', (-2.6 + k * 1.6, -0.9, 0), 0.5, 1.0, 7, 0.8)
            cyl('dzban2', (-2.6 + k * 1.6, -0.9, 1.0), 0.8, 0.5, 7, 0.4)
        crate((2.5, -0.9, 1.0), 2.0, 0.3)


def stalls():
    global G
    G = 'kramy'
    for y, st, kind in ((-32.0, 'czerw', 'cloth'), (-17.5, 'ziel', 'produce'), (-3.0, 'musz', 'pottery')):
        with place((-46.0, y, 0), rz=math.pi / 2), scaled(1.25):
            stall(st, kind, int(-y))


# ---------------------------------------------------------------- horse line and paddock
def horse_line():
    global G
    G = 'konie'
    y = 13.0
    for x in (22.5, 29.0, 35.5, 42.0):
        limb('kora', (x, y, -0.3), (x, y, 3.9), 0.3, 0.26, 6)
    beam('deski', (22.0, y - 0.3, 3.2), (42.5, y - 0.3, 3.2), 0.3, 0.45)
    # long plank trough on the far side of the rail
    with place((32.25, y + 1.4, 0)):
        boxr('deski', -8.5, 8.5, -0.75, 0.75, 0.0, 1.4)
        boxr('woda', -8.2, 8.2, -0.55, 0.55, 1.15, 1.3)
        boxr('belki', -8.6, 8.6, -0.85, 0.85, 1.3, 1.45)
        for x in (-7.5, 0, 7.5):
            boxr('belki', x - 0.2, x + 0.2, -0.9, 0.9, 0, 0.5)
    # three tethered horses facing the rail, heads over the trough
    for x, col, mane, bl, sd in ((25.8, 'kon', 'grzywa', 'nieb', 201), (32.3, 'kon2', 'grzywa2', None, 211),
                                 (38.8, 'kon3', 'grzywa', 'czerw', 221)):
        horse((x, y - 5.1, 0), math.pi / 2, col, mane, blanket=bl, seed=sd)
        beam('lina', (x, y - 0.9, 5.0), (x + 0.3, y - 0.3, 3.2), 0.08)
    # buckets and a saddle on the rail end
    cyl('beczka', (43.8, 11.6, 0), 0.5, 0.9, 7, 0.6)
    cyl('beczka', (21.2, 11.4, 0), 0.5, 0.9, 7, 0.6)
    with place((24.3, y - 0.3, 3.35)):
        hull('but', [(-0.7, -0.5, 0.15), (0.7, -0.5, 0.15), (-0.7, 0.5, 0.15), (0.7, 0.5, 0.15), (-0.9, 0, 0.7),
                     (0.8, 0, 0.6)])
        boxr('p_nieb', -0.65, 0.65, -0.62, -0.5, -1.5, 0.15)
        boxr('p_nieb', -0.65, 0.65, 0.5, 0.62, -1.5, 0.15)


def paddock():
    global G
    G = 'zagroda'
    x0, x1, y0, y1 = 21.0, 52.0, 20.0, 48.0
    gx = (24.0, 30.0)  # gate gap on the front side, towards the yard
    rr = random.Random(41)
    sides = [((x0, y0), (gx[0], y0)), ((gx[1], y0), (x1, y0)), ((x1, y0), (x1, y1)), ((x1, y1), (x0, y1)),
             ((x0, y1), (x0, y0))]
    for (ax, ay), (bx, by) in sides:
        a, b = Vector((ax, ay, 0)), Vector((bx, by, 0))
        n = max(1, int((b - a).length / 3.6 + 0.5))
        for k in range(n + 1):
            p = a.lerp(b, k / n)
            limb('kora', p + Vector((0, 0, -0.3)), p + Vector((rr.uniform(-0.08, 0.08), rr.uniform(-0.08, 0.08),
                                                              rr.uniform(3.7, 4.0))), 0.25, 0.22, 5)
        d = (b - a).normalized()
        nrm = Vector((-d.y, d.x, 0)) * 0.3
        for zz in (1.6, 3.1):
            beam('deski', a + nrm + Vector((0, 0, zz)), b + nrm + Vector((0, 0, zz)), 0.26, 0.42)
    # the gate swung open inwards
    with place((gx[1], y0, 0), rz=2.1):
        for zz in (1.6, 3.1):
            beam('deski', (0, 0, zz), (5.6, 0, zz), 0.26, 0.42)
        beam('deski', (0.3, 0, 1.6), (5.3, 0, 3.1), 0.22, 0.38)
        limb('kora', (5.7, 0, 0.2), (5.7, 0, 3.4), 0.2, 0.18, 5)
    # haystack and bales
    with place((45.5, 41.5, 0)):
        cyl('siano', (0, 0, 0), 4.0, 4.6, 9, 3.4)
        blob('siano2', (0, 0, 4.6), (3.4, 3.4, 2.6), 3, 12)
        limb('drewno', (0, 0, 5.0), (0.2, 0.1, 8.3), 0.16, 0.12, 5)
    for (hx, hy, hz, rz) in ((38.0, 45.5, 0, 0.05), (36.1, 45.3, 0, -0.1), (37.0, 45.4, 1.2, 0.1), (49.2, 33.0, 0, 1.5)):
        with place((hx, hy, hz), rz=rz):
            boxr('siano', -0.9, 0.9, -0.6, 0.6, 0, 1.2)
            for t in (-0.45, 0.45):
                boxr('lina', t - 0.07, t + 0.07, -0.63, 0.63, -0.02, 1.22)
    hull('siano2', [(40.0, 30.0, 0), (43.5, 30.4, 0), (40.4, 27.6, 0), (43.0, 27.4, 0), (41.8, 29.0, 0.7)])
    horse((41.5, 29.6, 0), 2.6, 'kon', 'grzywa', graze=True, seed=231)
    horse((30.0, 36.0, 0), -0.35, 'kon2', 'grzywa', seed=241)
    horse((27.0, 27.0, 0), 0.9, 'mul', 'grzywa', mule=True, seed=251)


# ---------------------------------------------------------------- road side: milestone, signpost, kerb, lanterns
def arm(y0, z, length, yaw, m='deski'):
    """Signpost arm: pointed board fixed to the post's side at height z, pointing along yaw."""
    with place((0, 0, z), rz=yaw):
        hull(m, [(0.25, -0.12, -0.42), (0.25, 0.12, -0.42), (0.25, -0.12, 0.42), (0.25, 0.12, 0.42),
                 (length - 0.7, -0.12, -0.42), (length - 0.7, 0.12, -0.42), (length - 0.7, -0.12, 0.42),
                 (length - 0.7, 0.12, 0.42), (length, -0.12, 0), (length, 0.12, 0)])
        boxr('belki', 0.7, length - 0.9, -0.15, 0.15, -0.08, 0.08)


def roadside():
    global G
    G = 'trakt'
    # milestone: squat stone pillar with a pyramid cap, an inset panel with notches (like the game's milestones)
    with place((-34.0, -47.0, 0), rz=0.0):
        boxr('kamien2', -1.3, 1.3, -1.3, 1.3, -0.2, 0.4)
        boxr('kamien', -0.85, 0.85, -0.85, 0.85, 0.4, 3.0)
        hull('kamien', [(sx * 1.0, sy * 1.0, 3.0) for sx in (-1, 1) for sy in (-1, 1)] +
             [(sx * 1.0, sy * 1.0, 3.3) for sx in (-1, 1) for sy in (-1, 1)] + [(0, 0, 4.0)])
        boxr('kamien2', -0.55, 0.55, -0.9, -0.84, 1.0, 2.6)
        for k in range(4):
            boxr('belki', -0.36 + k * 0.24, -0.26 + k * 0.24, -0.94, -0.88, 1.5, 2.2)
    # signpost: post with a cap, three arms at different heights (never at one height on both sides)
    with place((20.0, -46.5, 0)):
        boxr('kamien2', -0.8, 0.8, -0.8, 0.8, -0.2, 0.5)
        boxr('belki', -0.25, 0.25, -0.25, 0.25, 0.3, 8.6)
        hull('dach', [(-0.6, -0.6, 8.6), (0.6, -0.6, 8.6), (-0.6, 0.6, 8.6), (0.6, 0.6, 8.6), (0, 0, 9.5)])
        arm(0, 7.7, 4.4, 0.0)                  # east, along the road towards the bandit crossroads
        arm(0, 6.3, 3.8, math.pi - 0.08)       # west, back to the city
        arm(0, 5.0, 3.2, math.pi / 2 + 0.25)   # into the yard
    # kerb stones along the verge, a gap at the pull-in
    rr = random.Random(77)
    x = -52.0
    while x < 54:
        if not (-24.0 < x < 16.0):
            box('kamien' if int(x) % 3 else 'kamien2', (x, -49.0, 0.25), (1.2, 0.9, 0.9), (0, 0, rr.uniform(-0.12, 0.12)))
            box('kamien', (x, -49.0, 0.72), (1.0, 0.75, 0.12), (0, 0, rr.uniform(-0.1, 0.1)))
        x += 4.0
    # entrance posts with lanterns
    G = 'latarnie'
    for (x, y) in ((-25.0, -45.0), (17.0, -45.0), (-20.0, -22.0), (10.0, -15.0), (-15.0, 14.0), (14.0, 22.0),
                   (-36.0, 6.5), (50.0, -27.0), (-36.0, -40.0)):
        lamp_post(x, y)


def trees():
    global G
    G = 'drzewa'
    for (x, y, s, sd) in ((-55.0, -24.0, 1.0, 1), (-56.0, 8.0, 1.15, 2), (-58.0, 44.0, 1.1, 3), (-4.0, 48.0, 1.25, 4),
                          (9.0, 46.0, 0.9, 5), (55.0, -38.0, 1.0, 6), (56.0, 20.0, 1.05, 7)):
        tree(x, y, s, 600 + sd)
    # bushes by the inn and the paddock
    for k, (x, y) in enumerate(((-12.0, 40.0), (-12.5, 35.5), (54.0, 2.0), (17.5, 44.0), (-56.0, 24.0))):
        blob('korona3' if k % 2 else 'korona2', (x, y, 0.8), (2.0, 1.7, 1.4), 700 + k, 10)


# ---------------------------------------------------------------- render-only context
def context_scene():
    global G
    G = 'ctx'
    rr = random.Random(7)
    boxr('c_grass', -2000, 2000, -2000, 2000, -1.0, -0.06)
    # yard of packed earth + the gravel pull-in
    hull('c_dirt', [(52 * math.cos(a) * (1 + 0.04 * math.sin(3 * a)), -2 + 40 * math.sin(a) * (1 + 0.06 * math.cos(5 * a)), z)
                    for a in [i * 2 * math.pi / 24 for i in range(24)] for z in (-0.3, -0.03)])
    hull('c_dirt2', [(-24 + 42 * math.cos(a) * 0.5 + 21 - 4, -2 + 18 * math.sin(a), z)
                     for a in [i * 2 * math.pi / 16 for i in range(16)] for z in (-0.3, -0.02)])
    hull('c_gravel', [(x, y, z) for x, y in ((-26, -50.5), (18, -50.5), (12, -36), (-20, -36)) for z in (-0.3, 0.0)])
    # the road along X: dirt with two ruts and grassy middle strip
    boxr('c_ground', -600, 600, -64, -50, -0.6, 0.01)
    for yy in (-60.0, -54.0):
        boxr('c_rut', -600, 600, yy - 0.9, yy + 0.9, -0.6, 0.02)
    # gentle hills and far trees round the waystation
    k = 0
    while k < 22:
        a = rr.uniform(-0.4, math.pi + 0.4)
        d = rr.uniform(95, 190)
        x = math.cos(a) * d * 1.3
        y = 8 + math.sin(a) * d
        if y < -40:
            continue
        rock('c_hill' if k % 2 else 'c_grass2', (x, y, -6), (rr.uniform(30, 50), rr.uniform(24, 36), rr.uniform(8, 16)),
             300 + k, 12, flat=0.3)
        k += 1
    for side in (-1, 1):  # low swells beyond the road
        for k in range(5):
            rock('c_hill', (side * rr.uniform(40, 200), rr.uniform(-140, -95), -4),
                 (rr.uniform(26, 40), rr.uniform(16, 24), rr.uniform(6, 10)), 700 + k + side * 9, 11, flat=0.3)
    k = 0
    while k < 70:
        x = rr.uniform(-220, 220)
        y = rr.uniform(-160, 220)
        if (abs(x) < 66 and -70 < y < 60) or (-72 < y < -42):
            continue
        sc_ = rr.uniform(0.9, 1.4)
        if k % 3:
            cyl('c_trunk', (x, y, -1), 0.5 * sc_, 2.5 * sc_, 5)
            for rad, zz in ((3.4, 1.4), (2.7, 4.0), (1.9, 6.5), (1.1, 8.6)):
                cyl('c_pine' if k % 2 else 'c_pine2', (x, y, -1 + zz * sc_), rad * sc_, 3.6 * sc_, 6, 0.0)
        else:
            limb('c_trunk', (x, y, -1), (x, y, 6 * sc_), 0.8 * sc_, 0.5 * sc_, 5)
            blob('c_oak' if k % 2 else 'c_oak2', (x, y, 9 * sc_), (5 * sc_, 5 * sc_, 3.8 * sc_), 800 + k, 10)
        k += 1
    for k in range(10):
        x = -500 + k * 110 + rr.uniform(-25, 25)
        y = 620 + rr.uniform(-40, 80)
        h = rr.uniform(150, 230)
        r = rr.uniform(90, 130)
        cyl('c_far' if k % 2 else 'c_far2', (x, y, -5), r, h, 5, 0.0, (0, 0, rr.uniform(0, 3)))
        cyl('c_snow', (x, y, -5 + h * 0.7 - 0.5), r * 0.3 * 1.02, h * 0.3 + 0.6, 5, 0.0)
    for (fx, fy, frz) in FIGS:
        with place((fx, fy, 0), rz=frz):
            boxr('c_man', -0.55, -0.05, -0.3, 0.3, 0, 2.2)
            boxr('c_man', 0.05, 0.55, -0.3, 0.3, 0, 2.2)
            boxr('c_man', -0.65, 0.65, -0.38, 0.38, 2.2, 4.0)
            boxr('c_man', -1.0, -0.68, -0.3, 0.3, 2.0, 3.9)
            boxr('c_man', 0.68, 1.0, -0.3, 0.3, 2.0, 3.9)
            box('c_man', (0, 0, 4.5), (0.8, 0.8, 1.0))


FIGS = [(-8.0, -12.0, 1.2), (-38.0, -14.0, 0.0)]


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
    name = (PREFIX if g != 'ctx' else 'ctx_') + g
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
    sc.render.threads = 1
    sc.render.resolution_x, sc.render.resolution_y = 1280, 800
    sc.view_settings.view_transform = 'AgX'
    sc.view_settings.look = 'AgX - Medium High Contrast'
    sc.view_settings.exposure = float(arg('--exposure', '0.35'))
    setup_world()
    sun = bpy.data.objects.new('sun', bpy.data.lights.new('sun', 'SUN'))
    sun.data.energy = 2.4
    sun.data.color = (1.0, 0.6, 0.4)
    sun.data.angle = 0.05
    sun.rotation_euler = Euler((math.radians(68), 0, math.radians(-38)), 'XYZ')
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
        ((62.0, -96.0, 24.0), (-4.0, -2.0, 3.0), 22),       # (1) from the road, east, over the wagons
        ((-74.0, -98.0, 66.0), (2.0, 2.0, 0.0), 24),        # (2) 3/4 overview (game camera)
        ((66.0, 74.0, 34.0), (-8.0, -4.0, 2.0), 22),        # (3) from behind the paddock, north-east
        ((-58.0, -57.0, 5.0), (-6.0, -6.0, 4.5), 20),       # (4) player eye on the road, arriving from the west
    ]
    only = [int(c) for c in arg('--shots', '1234')]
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


def main():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    inn()
    inn_yard()
    campfire()
    wagons()
    goods()
    stalls()
    horse_line()
    paddock()
    roadside()
    trees()
    sc = bpy.context.scene
    model = bpy.data.collections.new('postoj_kupcow')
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
    print('LIGHTS', len(LIGHTS), [tuple(round(c, 1) for c in p) for p, _, _ in LIGHTS])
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
