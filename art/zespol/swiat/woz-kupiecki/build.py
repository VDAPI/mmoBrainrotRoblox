"""Postój Kupców v03 (swiat.woz-kupiecki): the merchants' waystation on the Kupiecki Trakt, Szepczące Łąki (lvl 1-20).

v03 (critics, 2026-12-24: 87): the lanterns' string ends on a hook of the bay's corner post, not in its window; pointed
gate pennants with the merchants' gold ring; a gold horseshoe on the stable's board.
v02 (critics, 2026-12-24: a bare lawn, no gate, a plain inn, bare stall backs): the yard is packed earth with worn
cobbles in rings round the campfire, a strip of setts to the road and one to the inn. Over the pull-in stands a timber
gate with a bowed shingled beam and a broad board with a covered wagon. The inn "Pod Złotym Kuflem" is a crooked house
under several gables: a jettied ochre bay, dormers, a slate stair turret, a deep porch, and a stable wing with a hay
loft and horses looking out. New: the merchants' store by the wagons, the well, low dry-stone walls, strings of
lanterns, plank backs with hung carpets, crates and jars behind the stalls. Kept from v01 at their places: the two
covered wagons and their goods, the stalls, the campfire, the horse line, the paddock, the milestone, the signpost.
Free as before: the respawn point (0, -14), the wandering merchant (1, -34) and his wagon (-3, -28).

Units: 1 Blender unit = 1 stud. Origin = centre of the yard at ground level. The road runs along X at y = -57
(render-only context, 14 wide, edge at y = -50); the model sits on its +Y side. Blender Z up, the GLB is Y up.
One object per element group (postoj_<group>), each with its own material slots, object origin = bottom centre;
the 1-stud marker cube `world_merchant_waystation_01__ref` sits at the scene origin.

    /tmp/bpyenv/bin/python build.py --ver v03 [--no-render] [--samples 24] [--shots 1234] [--pct 100]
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
    # v02: three shades of each roof, warm plasters, setts, packed earth
    'rdza': '#7C4A35', 'rdza2': '#8A5740', 'rdza3': '#6B3F2D', 'lupek': '#3C4A63', 'lupek2': '#46556F', 'lupek3': '#333F56',
    'gont': '#5D5449', 'gont2': '#6A6053', 'gont3': '#4C443A', 'tynk_o': '#CFA868', 'tynk_z': '#A9B08C', 'deski2': '#76522F',
    'drzwi': '#5A2E22', 'k_dark': '#5E5C59', 'bruk': '#8B867C', 'bruk2': '#9A958A', 'bruk3': '#77736B', 'ziemia': '#7A6850',
    'dynia': '#D0802E', 'kwiat3': '#C9A0D0',
    # light
    'ogien': '#FFB35C', 'okno': '#FFB35C', 'wnetrze': '#E0904A', 'plomien': '#FF7A1F', 'plomien2': '#FFD27A',
}
EMIT = {'ogien': 1.8, 'okno': 1.6, 'wnetrze': 0.9, 'plomien': 1.2, 'plomien2': 1.8}
ROUGH = {'metal': 0.45, 'zloto': 0.35, 'zloto_c': 0.4, 'jablko': 0.55, 'woda': 0.1}
METAL = {'metal': 0.6, 'zloto': 0.85, 'zloto_c': 0.8}
CTX = {'c_grass': '#557A45', 'c_grass2': '#4A6E3D', 'c_hill': '#4E7040', 'c_ground': '#6A5A45', 'c_dirt': '#7A6850',
       'c_dirt2': '#6E5C48', 'c_rut': '#5A4A3A', 'c_gravel': '#7E7262', 'c_rock': '#6E6A63', 'c_pine': '#24442F',
       'c_pine2': '#2B4C35', 'c_trunk': '#3A2D22', 'c_snow': '#DCE5F0', 'c_far': '#3A4660', 'c_far2': '#465373',
       'c_man': '#C22A22', 'c_oak': '#3A5A34', 'c_oak2': '#46683C'}
ALLPAL = dict(PAL, **CTX)

R = random.Random(20261222)
LIGHTS = []
FX = []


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


# ---------------------------------------------------------------- walls, windows and crooked roofs (wies-mlynska/build.py's)
def quad(m, pts, out):
    """One flat face turned towards `out`."""
    v = [Vector(p) for p in pts]
    n = Vector((0, 0, 0))
    for i in range(len(v)):
        a, b_ = v[i], v[(i + 1) % len(v)]
        n += a.cross(b_)
    if n.dot(Vector(out)) < 0:
        v.reverse()
    b = BM.setdefault(G, {}).setdefault(m, bmesh.new())
    b.faces.new([b.verts.new(XF @ p) for p in v])


def fbox(m, x0, x1, y0, y1, z0, z1):
    """Box on a wall face: no back (the +y side sits in the wall)."""
    p = [(x, y, z) for z in (z0, z1) for y in (y0, y1) for x in (x0, x1)]
    quad(m, (p[0], p[1], p[5], p[4]), (0, -1, 0))
    quad(m, (p[0], p[2], p[6], p[4]), (-1, 0, 0))
    quad(m, (p[1], p[3], p[7], p[5]), (1, 0, 0))
    quad(m, (p[4], p[5], p[7], p[6]), (0, 0, 1))
    quad(m, (p[0], p[1], p[3], p[2]), (0, 0, -1))


def upright(m, x0, x1, d, z0, z1):
    """Post, jamb or shutter on a wall face: front and the two sides."""
    quad(m, [(x0, -d, z0), (x1, -d, z0), (x1, -d, z1), (x0, -d, z1)], (0, -1, 0))
    quad(m, [(x0, -d, z0), (x0, 0, z0), (x0, 0, z1), (x0, -d, z1)], (-1, 0, 0))
    quad(m, [(x1, -d, z0), (x1, 0, z0), (x1, 0, z1), (x1, -d, z1)], (1, 0, 0))


def lid(m, c, s, rz=0.0):
    """Box without its bottom."""
    x, y, z = c
    with place((x, y, z), rz=rz):
        a, b_, h = s[0] / 2, s[1] / 2, s[2] / 2
        quad(m, [(-a, -b_, h), (a, -b_, h), (a, b_, h), (-a, b_, h)], (0, 0, 1))
        for q, o_ in ((((-a, -b_), (a, -b_)), (0, -1, 0)), (((-a, b_), (a, b_)), (0, 1, 0)), (((-a, -b_), (-a, b_)), (-1, 0, 0)), (((a, -b_), (a, b_)), (1, 0, 0))):
            quad(m, [(*q[0], -h), (*q[1], -h), (*q[1], h), (*q[0], h)], o_)


def level(m, x0, x1, d, z0, z1, top=True, low=True):
    """Sill, plate or lintel on a wall face: front, top and bottom (one left out where nothing shows it)."""
    quad(m, [(x0, -d, z0), (x1, -d, z0), (x1, -d, z1), (x0, -d, z1)], (0, -1, 0))
    if top:
        quad(m, [(x0, -d, z1), (x1, -d, z1), (x1, 0, z1), (x0, 0, z1)], (0, 0, 1))
    if low:
        quad(m, [(x0, -d, z0), (x1, -d, z0), (x1, 0, z0), (x0, 0, z0)], (0, 0, -1))


class bent:
    """Everything built inside leans: knots (z, dx, dy, scale), linear between the storeys, so walls, posts and
    windows stay together."""

    def __init__(self, knots):
        self.k = knots

    def f(self, v):
        k = self.k
        z = v.z
        if z <= k[0][0]:
            a = b_ = k[0]
            t = 0
        else:
            for a, b_ in zip(k[:-1], k[1:]):
                if z <= b_[0]:
                    break
            t = (z - a[0]) / (b_[0] - a[0])
        dx, dy, s = (a[i] + (b_[i] - a[i]) * t for i in (1, 2, 3))
        return Vector((v.x * s + dx, v.y * s + dy, z))

    def __enter__(self):
        global BM, XF
        self.bm, self.xf, self.nl, self.nf = BM, XF, len(LIGHTS), len(FX)
        BM, XF = {}, Matrix.Identity(4)

    def __exit__(self, *a):
        global BM, XF, G
        new, BM, XF = BM, self.bm, self.xf
        for g, items in new.items():
            for m, b in items.items():
                for v in b.verts:
                    v.co = self.f(v.co)
                old, G = G, g
                merge(b, m)
                G = old
        for i in range(self.nl, len(LIGHTS)):
            p, w, c = LIGHTS[i]
            LIGHTS[i] = (tuple(XF @ self.f(Vector(p))), w, c)
        for i in range(self.nf, len(FX)):
            FX[i] = (FX[i][0], tuple(round(q, 1) for q in XF @ self.f(Vector(FX[i][1]))))


# ---------------------------------------------------------------- walls: local face y = 0, outward -y
def win(cx, w, zb, zt, style='t', sh=None, fl=False, fr='belki', glow='okno'):
    """Glowing window: two transoms ('t') or a diamond lattice ('d'); never a mullion across a transom."""
    x0, x1 = cx - w / 2, cx + w / 2
    quad(glow, [(x0, -0.05, zb), (x1, -0.05, zb), (x1, -0.05, zt), (x0, -0.05, zt)], (0, -1, 0))
    level(fr, x0 - 0.3, x1 + 0.3, 0.34, zt, zt + 0.4, top=False)
    level(fr, x0 - 0.45, x1 + 0.45, 0.5, zb - 0.35, zb, low=False)
    for a in (x0 - 0.3, x1):
        upright(fr, a, a + 0.3, 0.3, zb, zt)
    if style == 't':
        for t in (0.34, 0.67):
            z = zb + (zt - zb) * t
            quad(fr, [(x0, -0.14, z - 0.09), (x1, -0.14, z - 0.09), (x1, -0.14, z + 0.09), (x0, -0.14, z + 0.09)], (0, -1, 0))
    elif style == 'd':
        zm, xm = (zb + zt) / 2, cx
        for (xa, za), (xb, zb_) in (((x0, zm), (xm, zt)), ((xm, zt), (x1, zm)), ((x1, zm), (xm, zb)), ((xm, zb), (x0, zm))):
            quad(fr, [(xa, -0.14, za - 0.12), (xb, -0.14, zb_ - 0.12), (xb, -0.14, zb_ + 0.12), (xa, -0.14, za + 0.12)], (0, -1, 0))
    if sh:
        for sg in (-1, 1):
            a = cx + sg * (w / 2 + 0.38)
            b_ = a + sg * w * 0.5
            upright(sh, min(a, b_), max(a, b_), 0.24, zb - 0.1, zt + 0.1)
    if fl:
        fbox('deski2', x0 - 0.25, x1 + 0.25, -1.15, -0.1, zb - 1.05, zb - 0.35)
        n = 3
        for k in range(n):
            x = x0 + (k + 0.5) * w / n
            blob(('lisc', 'kwiat2', 'kwiat', 'kwiat3')[(k + int(abs(cx * 3))) % 4], (x, -0.68, zb - 0.12), (0.42, 0.42, 0.42), k, 6)


def door(cx, w, zb, zt, m='drzwi', fr='belki', canopy=None, lamp=1, step=True):
    x0, x1 = cx - w / 2, cx + w / 2
    # boards with a slightly arched head
    quad(m, [(x0, -0.08, zb), (x1, -0.08, zb), (x1, -0.08, zt - 0.7), (cx + w * 0.25, -0.08, zt), (cx - w * 0.25, -0.08, zt), (x0, -0.08, zt - 0.7)], (0, -1, 0))
    for k in (1, 2):
        x = x0 + w * k / 3
        quad(fr, [(x - 0.05, -0.12, zb), (x + 0.05, -0.12, zb), (x + 0.05, -0.12, zt - 0.3), (x - 0.05, -0.12, zt - 0.3)], (0, -1, 0))
    upright(fr, x0 - 0.5, x0, 0.4, zb, zt)
    upright(fr, x1, x1 + 0.5, 0.4, zb, zt)
    fbox(fr, x0 - 0.7, x1 + 0.7, -0.5, 0, zt, zt + 0.55)
    quad('metal', [(x1 - 0.65, -0.16, (zb + zt) / 2 - 0.2), (x1 - 0.3, -0.16, (zb + zt) / 2 - 0.2), (x1 - 0.3, -0.16, (zb + zt) / 2 + 0.2), (x1 - 0.65, -0.16, (zb + zt) / 2 + 0.2)], (0, -1, 0))
    if step:
        fbox('kamien2', x0 - 0.5, x1 + 0.5, -2.0, 0, -0.3, max(0.35, zb * 0.55))
        if zb > 0.9:
            fbox('kamien', x0 - 0.2, x1 + 0.2, -1.1, 0, 0, zb)
    if canopy:
        hull(canopy, [(x, y, z) for x in (x0 - 1.1, x1 + 1.1) for (y, z) in ((-2.6, zt + 0.7), (0, zt + 2.2), (0, zt + 2.6), (-2.6, zt + 1.05))])
        for x in (x0 - 0.6, x1 + 0.6):
            beam('belki', (x, -0.1, zt - 1.0), (x, -2.1, zt + 0.85), 0.3)
    if lamp:
        x = cx + lamp * (w / 2 + 1.25)
        fbox('metal', x - 0.1, x + 0.1, -0.8, 0, zt + 0.25, zt + 0.4)
        lantern((x, -0.75, zt - 0.6), 0.7)


def posts(L, z0, z1, xs, braces=(), m='belki', t=0.55):
    """Framing of one storey: sill, plate, posts and single braces, each leaning in its own bay (no X, no rail
    crossing a post)."""
    level(m, -L / 2 - 0.2, L / 2 + 0.2, 0.3, z0, z0 + t, low=False)
    level(m, -L / 2 - 0.2, L / 2 + 0.2, 0.3, z1 - t, z1, top=False)
    for x in [-L / 2 + t / 2, L / 2 - t / 2] + list(xs):
        upright(m, x - t / 2, x + t / 2, 0.26, z0 + t, z1 - t)
    for xa, xb in braces:                     # from the foot at xa to the head at xb
        a, b_ = z0 + t, z1 - t
        s = 0.3 if xb > xa else -0.3
        q = [(xa, -0.2, a), (xa + 2.4 * s, -0.2, a), (xb, -0.2, b_), (xb - 2.4 * s, -0.2, b_)]
        quad(m, q, (0, -1, 0))
        for i, j in ((1, 2), (3, 0)):
            quad(m, [q[i], q[j], (q[j][0], 0, q[j][2]), (q[i][0], 0, q[i][2])], (1 if i == 1 else -1, 0, 0))


def side(W, D, name, e=0.0):
    """Placement of a wall face of a W x D box (grown by e)."""
    return {'f': place((0, -D / 2 - e, 0)), 'b': place((0, D / 2 + e, 0), rz=math.pi),
            'l': place((-W / 2 - e, 0, 0), rz=-math.pi / 2), 'r': place((W / 2 + e, 0, 0), rz=math.pi / 2)}[name]


def ashlar(L, z0, z1, seed, n, m=('k_dark', 'kamien2'), skip=(0,)):
    """A few proud stones on a wall face, clear of the openings at the x in `skip`."""
    rr = random.Random(seed)
    for k in range(round(n * 0.7)):
        x, z = rr.uniform(-L / 2 + 1, L / 2 - 1), rr.uniform(z0 + 0.4, z1 - 0.5)
        w, h = rr.uniform(0.6, 1.1), rr.uniform(0.3, 0.45)
        if any(abs(x - q) < 2.1 + w for q in skip) and z > 1.8:
            z = 1.1
        if any(abs(x - q) < 2.4 + w for q in skip[1:]) and z < 1.8:
            continue
        level(m[k % len(m)], x - w, x + w, 0.14, z - h, z + h)


def quoins(W, D, z0, z1, m='kamien2'):
    n = max(2, int((z1 - z0) / 1.5))
    for k in range(n):
        a, b_ = z0 + (z1 - z0) * k / n, z0 + (z1 - z0) * (k + 0.86) / n
        w = 1.5 if k % 2 else 0.9
        for sx in (-1, 1):
            for sy in (-1, 1):
                X, Y = sx * (W / 2 + 0.14), sy * (D / 2 + 0.14)
                xi, yi = X - sx * w, Y - sy * (2.4 - w)
                quad(m, [(X, Y, a), (xi, Y, a), (xi, Y, b_), (X, Y, b_)], (0, sy, 0))
                quad(m, [(X, Y, a), (X, yi, a), (X, yi, b_), (X, Y, b_)], (sx, 0, 0))
                quad(m, [(X, Y, b_), (xi, Y, b_), (xi, Y - sy * 0.14, b_), (X - sx * 0.14, yi, b_), (X, yi, b_)], (0, 0, 1))


# ---------------------------------------------------------------- crooked roofs
def curve(t, bell):
    return (1 - bell) * t + bell * t * t


def roof(x0, x1, f, r, b, mats, rows=4, segs=5, sag=1.0, gov=1.1, ov=1.6, bell=0.36, seed=1, gable='tynk', th=0.7,
         barge='belki', ends=(True, True), ridge=None):
    """Sagging bell-cast shingle roof, ridge along x. f/b = (wall y, wall top z) of the front and back eaves,
    r = (ridge y, ridge z). mats = three shades mixed per shingle patch. Also closes the gables."""
    rr = random.Random(seed)
    xa, xb = x0 - gov, x1 + gov
    us = [i / segs for i in range(segs + 1)]
    xs = [xa + (xb - xa) * u for u in us]
    dip = [-sag * (1 - (2 * u - 1) ** 2) + (rr.uniform(-0.18, 0.18) if 0 < u < 1 else 0) for u in us]
    for sg, (yw, zw) in ((-1, f), (1, b)):
        run = abs(r[0] - yw)
        tw = ov / (ov + run)
        c = curve(tw, bell)
        over = 0.15 + 0.45 * sag                   # the sagging slope still clears the wall's top
        ze = (zw + over - r[1] * c) / (1 - c)
        ye = yw + sg * ov
        ts = [k / rows for k in range(rows + 1)]
        P = [(ye + (r[0] - ye) * t, ze + (r[1] - ze) * curve(t, bell)) for t in ts]
        for i in range(segs):
            for k in range(rows):
                (ya, za), (yb, zb) = P[k], P[k + 1]
                d0, d1 = dip[i], dip[i + 1]
                w0, w1 = 0.25 + 0.75 * ts[k], 0.25 + 0.75 * ts[k + 1]
                lip = (th if k == 0 else 0.34) + rr.uniform(-0.06, 0.08)
                m = mats[rr.choice((0, 0, 1, 2))]
                a0, a1 = (xs[i], ya, za + d0 * w0 + lip), (xs[i + 1], ya, za + d1 * w0 + lip)
                b1, b0 = (xs[i + 1], yb, zb + d1 * w1 + 0.03), (xs[i], yb, zb + d0 * w1 + 0.03)
                quad(m, [a0, a1, b1, b0], (0, sg * 0.3, 1))
                quad(mats[2], [a0, a1, (a1[0], ya, a1[2] - lip - 0.05), (a0[0], ya, a0[2] - lip - 0.05)], (0, sg, 0))
            # soffit from the eave to the wall
            yi, zi = yw - sg * 0.1, zw + 0.1
            quad('belki', [(xs[i], ye, P[0][1] + dip[i] * 0.25), (xs[i + 1], ye, P[0][1] + dip[i + 1] * 0.25),
                           (xs[i + 1], yi, zi + dip[i + 1] * 0.25), (xs[i], yi, zi + dip[i] * 0.25)], (0, 0, -1))
        for e, (x, xw, out) in enumerate(((xa, x0, -1), (xb, x1, 1))):
            if not ends[e]:
                continue
            for k in range(rows):
                (ya, za), (yb, zb) = P[k], P[k + 1]
                o_ = x + out * 0.03
                quad(barge, [(o_, ya, za + 0.62), (o_, yb, zb + 0.5), (o_, yb, zb - 0.75), (o_, ya, za - 0.45)], (out, 0, 0))
                quad(barge, [(o_, ya, za - 0.45), (o_, yb, zb - 0.75), (xw, yb, zb - 0.75), (xw, ya, za - 0.45)], (0, 0, -1))
            # gable wall
            if gable:
                zlow = min(f[1], b[1])
                xg = xw + out * 0.03
                ks = [yw] + [p[0] for p in P if (p[0] - yw) * -sg > 0.01]
                zs = [zw + over] + [p[1] for p in P if (p[0] - yw) * -sg > 0.01]
                for j in range(len(ks) - 1):
                    quad(gable, [(xg, ks[j], zlow), (xg, ks[j + 1], zlow), (xg, ks[j + 1], zs[j + 1]), (xg, ks[j], zs[j])], (out, 0, 0))
    for i in range(segs):
        for sg in (-1, 1):
            quad(ridge or mats[2], [(xs[i], r[0], r[1] + dip[i] + 0.55), (xs[i + 1], r[0], r[1] + dip[i + 1] + 0.55),
                                    (xs[i + 1], r[0] + sg * 0.85, r[1] + dip[i + 1] - 0.35), (xs[i], r[0] + sg * 0.85, r[1] + dip[i] - 0.35)],
                 (0, sg, 0.5))
    for x, out in ((xa, -1), (xb, 1)):
        quad(ridge or mats[2], [(x + out * 0.1, r[0], r[1] + 0.55), (x + out * 0.1, r[0] - 0.85, r[1] - 0.35), (x + out * 0.1, r[0] + 0.85, r[1] - 0.35)], (out, 0, 0))


def cone_roof(c, r, z0, h, n, mats, rows=4, bell=0.45, seed=1, tip=(0, 0), th=0.6):
    """Round bell-cast shingle roof whose tip leans by `tip`."""
    rr = random.Random(seed)
    cx, cy = c

    def P(k, i, dz=0.0):
        t = k / rows
        a = 2 * math.pi * i / n
        q = r * (1 - t)
        return (cx + q * math.cos(a) + tip[0] * t * t, cy + q * math.sin(a) + tip[1] * t * t, z0 + h * curve(t, bell) + dz)
    for i in range(n):
        o_ = (math.cos(2 * math.pi * (i + 0.5) / n), math.sin(2 * math.pi * (i + 0.5) / n), 0.6)
        for k in range(rows):
            lip = th if k == 0 else 0.32
            pts = [P(k, i, lip), P(k, i + 1, lip), P(k + 1, i + 1, 0.03), P(k + 1, i, 0.03)]
            if k == rows - 1:
                pts = pts[:3]
            quad(mats[rr.choice((0, 0, 1, 2))], pts, o_)
            quad(mats[2], [P(k, i, lip), P(k, i + 1, lip), P(k, i + 1, -0.05), P(k, i, -0.05)], (o_[0], o_[1], 0))
        quad('belki', [P(0, i), P(0, i + 1), (cx, cy, z0 + 0.4)], (0, 0, -1))
    cyl(mats[2], (cx + tip[0], cy + tip[1], z0 + h - 0.7), 0.5, 1.6, 6, 0.12)


def dormer(x, yf, z, w, h, depth, mats, wall='tynk', seed=1, style='t'):
    """Little house on the front slope: front at y = yf, floor z."""
    lid(wall, (x, yf + depth / 2, z + h / 2), (w, depth, h))
    with place((x, yf, 0)):
        win(0, w * 0.5, z + h * 0.24, z + h * 0.84, style)
        for sx in (-1, 1):
            upright('belki', sx * w / 2 - 0.2, sx * w / 2 + 0.2, 0.2, z, z + h)
    with place((x, yf + depth / 2, 0), rz=math.pi / 2):
        roof(-depth / 2, depth / 2, (-w / 2, z + h), (0, z + h + w * 0.62), (w / 2, z + h), mats, rows=2, segs=1, sag=0.0,
             gov=0.7, ov=0.7, seed=seed, gable=wall, th=0.4)


def chimney(x, y, z0, z1, s=2.2, m='kamien', lean=0.3, fire=True):
    zm = z0 + (z1 - z0) * 0.6
    lid(m, (x, y, (z0 + zm) / 2), (s, s, zm - z0))
    box(m, (x + lean * 0.5, y, (zm + z1) / 2 - 0.1), (s * 0.84, s * 0.84, z1 - zm + 0.2), (0, 0.05 if lean > 0 else -0.05, 0))
    box('k_dark', (x + lean, y, z1 + 0.15), (s * 1.12, s * 1.12, 0.6), (0, 0.05 if lean > 0 else -0.05, 0.04))
    cyl('dach2', (x + lean, y, z1 + 0.4), 0.5, 1.0, 6, 0.4)
    if fire:
        FX.append(('smoke', tuple(round(q, 1) for q in XF @ Vector((x + lean, y, z1 + 1.6)))))


def flowers(x, y, n, r, seed):
    rr = random.Random(seed)
    for k in range(round(n * 0.7)):
        a, d = rr.uniform(0, 6.28), r * math.sqrt(rr.random())
        blob(('kwiat', 'kwiat2', 'kwiat3', 'lisc')[k % 4], (x + d * math.cos(a), y + d * math.sin(a), 0.32),
             (0.52, 0.52, 0.46), k, 6)

def stone_wall(pts, h=2.0, seed=0, t=1.3):
    """Low dry-stone wall: uneven blocks and a cap course."""
    rr = random.Random(seed)
    for (ax, ay), (bx, by) in zip(pts[:-1], pts[1:]):
        L = math.hypot(bx - ax, by - ay)
        n = max(1, round(L / 3.8))
        rz = math.atan2(by - ay, bx - ax)
        for i in range(n):
            u = (i + 0.5) / n
            hh = h + rr.uniform(-0.25, 0.25)
            x, y = ax + (bx - ax) * u, ay + (by - ay) * u
            lid(('kamien', 'k_dark', 'kamien')[i % 3], (x, y, hh / 2 - 0.15), (L / n + 0.05, t + rr.uniform(-0.1, 0.15), hh + 0.3), rz)
            lid('kamien2', (x, y, hh + 0.15), (L / n * 0.92, t + 0.35, 0.32), rz + rr.uniform(-0.04, 0.04))

def lamp_post(x, y, h=7.0, rz=0.0):
    """Stone foot, a post and a lantern box on its top (nothing hangs)."""
    with place((x, y, 0), rz=rz):
        cyl('kamien', (0, 0, -0.2), 0.85, 0.9, 6, 0.65)
        cyl('belki', (0, 0, 0.5), 0.3, h - 0.5, 6, 0.24)
        boxr('belki', -0.5, 0.5, -0.5, 0.5, h - 0.05, h + 0.2)
        lantern((0, 0, h + 0.8), 1.05)



def plate(m, pts, z=0.22, skirt=0.45):
    """Flat ground patch with a skirt that goes down into the terrain."""
    quad(m, [(x, y, z) for x, y in pts], (0, 0, 1))
    cx, cy = sum(p[0] for p in pts) / len(pts), sum(p[1] for p in pts) / len(pts)
    for (xa, ya), (xb, yb) in zip(pts, pts[1:] + pts[:1]):
        n = (yb - ya, xa - xb, 0)
        if n[0] * ((xa + xb) / 2 - cx) + n[1] * ((ya + yb) / 2 - cy) < 0:
            n = (-n[0], -n[1], 0)
        quad(m, [(xa, ya, z), (xb, yb, z), (xb, yb, z - skirt), (xa, ya, z - skirt)], n)

def string(a, b_, sag=1.8, n=7, bulbs=True, light=True):
    """A rope with little lanterns."""
    P = [Vector(a).lerp(Vector(b_), i / n) - Vector((0, 0, sag * 4 * (i / n) * (1 - i / n))) for i in range(n + 1)]
    for i in range(n):
        for q, o_ in (((0, 0.09), (0, 1, 0.4)), ((0, -0.09), (0, -1, 0.4))) if abs(P[n].x - P[0].x) > abs(P[n].y - P[0].y) else (((0.09, 0), (1, 0, 0.4)), ((-0.09, 0), (-1, 0, 0.4))):
            u = Vector((q[0], q[1], -0.08))
            quad('lina', [P[i] + Vector((0, 0, 0.08)), P[i + 1] + Vector((0, 0, 0.08)), P[i + 1] + u, P[i] + u], o_)
        if bulbs and i:
            p = P[i]
            hull('ogien', [(p.x + dx, p.y + dy, p.z + dz) for dx, dy, dz in ((0.34, 0, -0.5), (-0.34, 0, -0.5), (0, 0.34, -0.5), (0, -0.34, -0.5), (0, 0, 0), (0, 0, -1.05))])
    if light:
        p = P[n // 2]
        LIGHTS.append(((p.x, p.y, p.z - 1.2), 170, (1.0, 0.62, 0.30)))

# ---------------------------------------------------------------- v02: the inn, the warehouse, the gate, the paved yard
LUPEK, RDZA, GONT = (('lupek', 'lupek2', 'lupek3'), ('rdza', 'rdza2', 'rdza3'), ('gont', 'gont2', 'gont3'))
INN = (-33.0, 38.5)
STABLE = (-13.0, 39.5)
STORE = (53.0, -35.5)
WELL = (10.5, 12.0)
FIRE = (-4.0, 2.0)
LAMPS = [(-27.0, -43.5), (-20.0, -22.0), (14.0, -18.0), (-15.0, 14.0), (15.5, 23.0), (-37.0, -9.6), (47.0, -21.0), (-36.0, 7.5)]
GATE = (1.0, -44.2, 13.0)        # middle x, y, half the opening
BAY_HOOK = (-21.97, 26.68, 15.36)   # the hook on the inn's bay, its east corner post


def tankard(M, s=1.0):
    """The inn's board: a gold tankard with its head of foam, fixed flat."""
    prism2('belki', [(-1.7 * s, -1.6 * s), (1.7 * s, -1.6 * s), (1.9 * s, 1.0 * s), (0, 1.9 * s), (-1.9 * s, 1.0 * s)], 0.3, M)
    prism2('zloto', [(-0.8 * s, -1.0 * s), (0.6 * s, -1.0 * s), (0.7 * s, 0.6 * s), (-0.9 * s, 0.6 * s)], 0.3, M @ Matrix.Translation((0, -0.2, 0)))
    prism2('piana', [(-1.0 * s, 0.6 * s), (0.8 * s, 0.6 * s), (0.7 * s, 1.0 * s), (0.1 * s, 1.15 * s), (-0.8 * s, 1.05 * s)], 0.34, M @ Matrix.Translation((0, -0.2, 0)))
    for a, b_ in (((0.65, 0.35), (1.15, 0.2)), ((1.15, 0.2), (1.1, -0.5)), ((1.1, -0.5), (0.6, -0.65))):
        beam('zloto', M @ Vector((a[0] * s, -0.25, a[1] * s)), M @ Vector((b_[0] * s, -0.25, b_[1] * s)), 0.2 * s)


def prism2(m, pts, d, M):
    hull(m, [(x, y, z) for x, z in pts for y in (-d / 2, d / 2)], M)


def inn():
    """'Pod Złotym Kuflem': a crooked house under four gables: the long rust-red roof, the jettied ochre bay to the yard,
    a dormer, a round stair turret in slate; a deep porch before the door, the stable wing with its loft on the east."""
    global G
    W, D = 22.0, 12.0
    with place((*INN, 0)), bent([(0, 0, 0, 1), (8.0, 0, 0, 1), (15.5, 0.5, -0.4, 1.02), (30, -1.1, 0.3, 1)]):
        G = 'karczma'
        boxr('kamien2', -W / 2 - 0.4, W / 2 + 0.4, -D / 2 - 0.4, D / 2 + 0.4, -0.6, 1.0)
        boxr('kamien', -W / 2, W / 2, -D / 2, D / 2, 1.0, 8.0)
        quoins(W, D, 1.0, 8.0)
        with side(W, D, 'f'):
            ashlar(W - 2, 1.4, 7.4, 11, 9, skip=(-2.6, -6.4))
            door(-2.6, 3.4, 1.0, 6.9, lamp=0, step=False)
            win(-6.3, 2.2, 3.2, 6.2, 'd', sh='okiennice')
        with side(W, D, 'b'):
            ashlar(W - 2, 1.4, 7.4, 12, 9)
            for u in (-6.5, 0, 6.5):
                win(u, 2.2, 3.2, 6.2, 'd')
        with side(W, D, 'l'):
            ashlar(D - 2, 1.4, 7.4, 13, 4)
            win(1.5, 2.2, 3.2, 6.2, 'd', sh='okiennice')
        G = 'karczma_pietro'
        j = 1.0
        boxr('belki', -W / 2 - j - 0.3, W / 2 + j + 0.3, -D / 2 - j - 0.3, D / 2 + j + 0.3, 8.0, 8.7)
        boxr('tynk', -W / 2 - j, W / 2 + j, -D / 2 - j, D / 2 + j, 8.7, 15.0)
        L = W + 2 * j
        with side(W, D, 'f', j):
            posts(L, 8.7, 15.0, (-8.6, -4.6, -0.6, 2.4), [(-11.6, -9.0)])
            win(-6.6, 2.5, 10.4, 13.6, fl=True)
            win(-2.6, 2.5, 10.4, 13.6, fl=True)
        with side(W, D, 'b', j):
            posts(L, 8.7, 15.0, (-8.0, -3.0, 3.0, 8.0), [(-11.6, -8.4), (11.6, 8.4), (-2.6, 0.4)])
            for u in (-5.5, 5.5):
                win(u, 2.5, 10.4, 13.6, sh='okiennice')
        for n in 'lr':
            with side(W, D, n, j):
                posts(D + 2 * j, 8.7, 15.0, (-2.2, 2.2), [(-6.6, -2.8), (6.6, 2.8)])
                win(0, 2.4, 10.4, 13.6, sh=None, fl=True)
        # the bay: a jettied wing under its own tall gable, on two stout posts beside the porch
        x0, x1, yb = 3.0, 10.6, -D / 2 - 4.6
        xm, bw = (x0 + x1) / 2, x1 - x0
        boxr('kamien', x0 + 0.5, x1 - 0.5, yb + 0.9, -D / 2, -0.6, 7.4)
        with place((xm, yb + 0.9, 0)):
            ashlar(bw - 1, 1.0, 7.0, 15, 4)
            win(0, 3.4, 2.8, 6.2, 'd', fl=True)
        for xx, rz in ((x0 + 0.5, -1), (x1 - 0.5, 1)):
            with place((xx, (yb + 0.9 - D / 2) / 2, 0), rz=rz * math.pi / 2):
                win(0, 1.5, 3.2, 6.0, 'd')
        boxr('belki', x0 - 0.3, x1 + 0.3, yb - 0.3, -D / 2, 7.4, 8.1)
        boxr('tynk_o', x0, x1, yb, -D / 2, 8.1, 16.4)
        with place((xm, yb, 0)):
            posts(bw, 8.1, 16.4, (), [])
            win(0, 3.6, 10.2, 13.8, 'd', fl=True)
            for sx in (-1, 1):
                beam('belki', (sx * (bw / 2 - 0.4), -0.1, 14.0), (sx * 2.0, -0.1, 16.2), 0.4)
            tankard(mtx((0, -0.45, 18.6)), 1.0)
        beam('metal', (x1 - 0.28, yb - 0.1, 15.3), (x1 - 0.28, yb - 0.75, 15.3), 0.16)     # BAY_HOOK
        beam('metal', (x1 - 0.28, yb - 0.72, 15.24), (x1 - 0.28, yb - 0.72, 15.62), 0.14)
        for xx, rz in ((x0, -1), (x1, 1)):
            with place((xx, (yb - D / 2 - 1) / 2, 0), rz=rz * math.pi / 2):
                posts(3.6, 8.1, 16.4, (), t=0.4)
        G = 'karczma_dach'
        e = D / 2 + j
        roof(-W / 2 - j, W / 2 + j, (-e, 15.0), (0.4, 27.6), (e, 15.0), RDZA, rows=5, segs=6, sag=1.7, ov=1.8, seed=3, gable='tynk')
        with place((xm, (yb + 0.4) / 2, 0), rz=math.pi / 2):
            h = (0.4 - yb) / 2
            roof(-h, h, (-bw / 2, 16.4), (0, 26.4), (bw / 2, 16.4), RDZA, rows=5, segs=3, sag=0.6, ov=1.3, seed=5, gable='tynk_o', ends=(True, False))
        for n in 'lr':
            with side(W + 2 * j, D + 2 * j, n, 0.05):
                win(0, 2.0, 18.2, 21.4, 'd')
        dormer(-4.6, -e + 1.4, 17.2, 4.4, 3.8, 5.0, RDZA, wall='tynk_o', seed=6, style='d')
        with place((0, 0, 0), rz=math.pi):
            dormer(4.6, -e + 1.4, 17.2, 4.0, 3.6, 5.0, RDZA, wall='tynk_o', seed=7, style='d')
        chimney(-8.2, 2.4, 19, 31.5, 2.6, lean=0.5)
        chimney(1.6, 3.0, 19, 29.4, 2.0, lean=-0.4)
        # the porch: a plank floor, four posts, a lean roof, a rail with flowers, lanterns, two benches
        G = 'karczma'
        px0, px1, py = -9.4, 2.4, -D / 2 - 4.4
        boxr('deski', px0, px1, py, -D / 2, -0.5, 1.0)
        boxr('kamien2', -4.7, -0.5, py - 1.0, py, -0.5, 0.55)
        for xx in (px0 + 0.4, -5.2, -0.1, px1 - 0.3):
            limb('belki', (xx, py + 0.45, 0.9), (xx, py + 0.45, 6.7), 0.36, 0.3, 6)
        level('belki', px0 - 0.2, px1 + 0.2, -(py + 0.75), 6.5, 7.0)
        rr = random.Random(19)
        for k in range(6):
            a, b_ = px0 - 0.6 + k * (px1 - px0 + 1.0) / 6, px0 - 0.6 + (k + 1) * (px1 - px0 + 1.0) / 6
            for q, (ya, za, yb_, zb_) in enumerate(((py - 0.9, 6.7, py + 1.9, 7.8), (py + 1.8, 7.8, -D / 2 - 0.6, 8.7))):
                o_ = rr.uniform(0, 0.14)
                quad(LUPEK[rr.randrange(3)], [(a, ya, za + 0.3 + o_), (b_, ya, za + 0.3 + o_), (b_, yb_, zb_ + 0.1), (a, yb_, zb_ + 0.1)], (0, -1, 2))
                quad('lupek3', [(a, ya, za + 0.3 + o_), (b_, ya, za + 0.3 + o_), (b_, ya, za - 0.2), (a, ya, za - 0.2)], (0, -1, 0))
        quad('belki', [(px0 - 0.6, py - 0.9, 6.5), (px1 + 0.4, py - 0.9, 6.5), (px1 + 0.4, -D / 2, 8.2), (px0 - 0.6, -D / 2, 8.2)], (0, 0, -1))
        for a, b_ in ((px0 + 0.4, -5.2), (-0.1, px1 - 0.3)):
            boxr('deski', a, b_, py + 0.3, py + 0.6, 3.1, 3.45)
            n = max(2, int((b_ - a) / 1.3))
            for k in range(1, n):
                xx = a + (b_ - a) * k / n
                boxr('belki', xx - 0.12, xx + 0.12, py + 0.33, py + 0.57, 1.0, 3.1)
            if b_ - a > 3:
                fbox('deski', a + 0.3, b_ - 0.3, py - 0.45, py + 0.3, 2.4, 3.1)
                for k in range(4):
                    blob(('kwiat', 'lisc', 'kwiat2', 'lisc')[k], (a + 0.7 + k * (b_ - a - 1.4) / 3, py - 0.05, 3.3), (0.5, 0.45, 0.42), k, 6)
        for xx in (-5.2, -0.1):
            lantern((xx, py + 0.45, 5.4), 0.8)
        boxr('deski', -9.0, -5.6, -D / 2 - 1.5, -D / 2 - 0.4, 2.2, 2.5)
        for xx in (-8.6, -6.0):
            boxr('belki', xx - 0.2, xx + 0.2, -D / 2 - 1.4, -D / 2 - 0.5, 1.0, 2.2)
        LIGHTS.append(((-2.6, -D / 2 - 2.4, 5.0), 520, (1.0, 0.6, 0.3)))
    # the stair turret at the west corner
    G = 'karczma_wieza'
    r, n = 3.9, 10
    with place((INN[0] - 11.6, INN[1] - 6.2, 0)), bent([(0, 0, 0, 1.06), (9, 0, 0, 1), (21, -0.5, -0.3, 1.02), (37, 0.6, -0.5, 1)]):
        def ring(m, ex, za, zb):
            for i in range(n):
                a0, a1 = 2 * math.pi * i / n, 2 * math.pi * (i + 1) / n
                quad(m, [((r + ex) * math.cos(a), (r + ex) * math.sin(a), z) for a, z in ((a0, za), (a1, za), (a1, zb), (a0, zb))],
                     (math.cos((a0 + a1) / 2), math.sin((a0 + a1) / 2), 0))
        ring('kamien2', 0.3, -0.6, 1.0)
        ring('kamien', 0.0, 1.0, 14.6)
        ring('tynk', 0.55, 14.9, 21.2)
        ring('belki', 0.75, 14.3, 15.0)
        ring('belki', 0.75, 20.6, 21.3)
        rf = r * math.cos(math.pi / n)
        for k in range(n):
            a = 2 * math.pi * (k + 0.5) / n
            with place((rf * math.cos(a), rf * math.sin(a), 0), rz=a + math.pi / 2):
                if 4 <= k <= 8:
                    ashlar(2.2, 1.2, 13.6, 20 + k, 4)
                    if k in (5, 7):
                        win(0, 1.3, 5.2 + (k - 5) * 1.6, 7.8 + (k - 5) * 1.6, 'd')
            with place(((rf + 0.53) * math.cos(a), (rf + 0.53) * math.sin(a), 0), rz=a + math.pi / 2):
                upright('belki', -1.55, -1.15, 0.2, 15.0, 20.6)
                if k % 2 == 1:
                    win(0.15, 1.5, 16.6, 19.4, 'd')
        cone_roof((0, 0), r + 2.1, 20.8, 15.5, n, LUPEK, rows=6, seed=31, tip=(1.3, -0.5), bell=0.5)
        limb('metal', (1.3, -0.5, 36.4), (1.3, -0.5, 39.0), 0.1, 0.06, 4)
        hull('zloto', [(1.3, -0.5 + dy, z) for dy in (-0.05, 0.05) for z in (37.6, 38.6)] + [(3.1, -0.5, 38.4), (3.1, -0.5, 38.0), (2.7, -0.5, 37.8)])


def horse_head(x, y, z, col, mane):
    """A stabled horse looking out over its half-door (towards -y)."""
    limb(col, (x, y + 0.6, z), (x, y - 0.6, z + 1.8), 0.72, 0.46, 6)
    limb(col, (x, y - 0.5, z + 1.9), (x, y - 1.8, z + 0.9), 0.5, 0.32, 6)
    limb('pysk', (x, y - 1.6, z + 1.05), (x, y - 2.0, z + 0.72), 0.34, 0.28, 6)
    for s in (-1, 1):
        limb(col, (x + s * 0.24, y - 0.4, z + 2.2), (x + s * 0.34, y - 0.3, z + 2.85), 0.16, 0.0, 4)
        box('oczy', (x + s * 0.42, y - 0.95, z + 1.75), (0.08, 0.2, 0.18))
    beam(mane, (x, y + 0.9, z + 0.7), (x, y - 0.35, z + 2.35), 0.3, 0.26)


def stable_wing():
    """The stable wing against the inn's east gable: three stalls under a jettied hay loft, a sagging shingle roof."""
    global G
    G = 'stajnia'
    W, D = 17.0, 10.0
    with place((*STABLE, 0)), bent([(0, 0, 0, 1), (7, 0, 0, 1), (11, 0.4, -0.2, 1.01), (21, 0.9, 0.3, 1)]):
        boxr('kamien2', -W / 2 - 0.2, W / 2 + 0.2, -D / 2 - 0.2, D / 2 + 0.2, -0.6, 0.6)
        boxr('kamien', -W / 2, W / 2, D / 2 - 0.8, D / 2, 0.6, 7.0)
        for sx in (-1, 1):
            boxr('kamien', sx * W / 2 - (0.8 if sx > 0 else 0), sx * W / 2 + (0 if sx > 0 else 0.8), -D / 2, D / 2, 0.6, 7.0)
        quad('cien', [(-W / 2 + 0.8, D / 2 - 0.85, 0.6), (W / 2 - 0.8, D / 2 - 0.85, 0.6), (W / 2 - 0.8, D / 2 - 0.85, 7), (-W / 2 + 0.8, D / 2 - 0.85, 7)], (0, -1, 0))
        quad('siano2', [(-W / 2, -D / 2, 0.65), (W / 2, -D / 2, 0.65), (W / 2, D / 2 - 0.8, 0.65), (-W / 2, D / 2 - 0.8, 0.65)], (0, 0, 1))
        for k in range(4):
            xx = -W / 2 + 0.5 + k * (W - 1.0) / 3
            boxr('belki', xx - 0.45, xx + 0.45, -D / 2 - 0.1, -D / 2 + 0.8, 0.4, 7.0)
            if 0 < k < 3:
                boxr('deski2', xx - 0.15, xx + 0.15, -D / 2 + 0.8, D / 2 - 0.8, 0.6, 4.6)
                for s in (-1, 1):
                    beam('belki', (xx + s * 0.4, -D / 2 + 0.2, 5.0), (xx + s * 1.7, -D / 2 + 0.2, 6.9), 0.4)
        for k in range(3):
            xm = -W / 2 + 0.5 + (k + 0.5) * (W - 1.0) / 3
            if k == 1:                                  # the middle door stands open, a hay heap inside
                hull('deski', [(xm - 2.1 + dx, -D / 2 + dy, z) for dx, dy in ((0, 0), (0.25, 0), (-1.0, -3.0), (-0.75, -3.0)) for z in (0.7, 3.9)])
                blob('siano', (xm + 0.5, 1.0, 1.4), (2.0, 2.0, 1.7), 4, 10)
                continue
            fbox('deski', xm - 2.2, xm + 2.2, -D / 2 - 0.1, -D / 2 + 0.2, 0.7, 3.7)
            fbox('belki', xm - 2.2, xm + 2.2, -D / 2 - 0.25, -D / 2 - 0.1, 3.3, 3.8)
            horse_head(xm + (0.4 if k else -0.3), -D / 2 + 0.6, 3.4, 'kon' if k else 'kon3', 'grzywa2' if k else 'grzywa')
        lantern((-W / 2 + 0.5, -D / 2 - 0.6, 5.6), 0.7)
        lantern((W / 2 - 0.5, -D / 2 - 0.6, 5.6), 0.7)
        # the loft
        j = 0.8
        boxr('belki', -W / 2 - 0.2, W / 2 + j + 0.2, -D / 2 - j - 0.2, D / 2 + 0.2, 7.0, 7.6)
        boxr('deski2', -W / 2, W / 2 + j, -D / 2 - j, D / 2, 7.6, 11.0)
        with side(W, D, 'f', j):
            posts(W, 7.6, 11.0, (-5.4, -2.0, 2.0, 5.4), t=0.45)
            # the stable's board: a gold horseshoe, its heels up
            prism2('belki', [(-1.45, 8.15), (1.45, 8.15), (1.6, 9.9), (0.9, 10.35), (-0.9, 10.35), (-1.6, 9.9)], 0.3, mtx((0, -0.5, 0)))
            shoe = [math.radians(-235 + 290 * i / 8) for i in range(9)]
            for a0, a1 in zip(shoe, shoe[1:]):
                hull('zloto', [(q * math.cos(a), y_, 9.2 + 1.06 * q * math.sin(a)) for a in (a0, a1) for q in (0.44, 0.8) for y_ in (-0.78, -0.6)])
            win(-3.7, 1.6, 8.6, 10.2, 't')
            win(3.7, 1.6, 8.6, 10.2, 't')
        with side(W, D, 'r', j):
            posts(D, 7.6, 11.0, (-2, 2), t=0.45)
            win(0, 2.4, 11.8, 14.6, 'd')
        roof(-W / 2, W / 2 + j, (-D / 2 - j, 11.0), (0, 18.6), (D / 2, 11.0), GONT, rows=4, segs=5, sag=1.4, ov=1.5, seed=41, gable='deski2', ends=(False, True))


def warehouse():
    """The merchants' store by the wagons: a stone foot, tall plank doors open on stacked goods, a jettied loft, slate."""
    global G
    G = 'sklad'
    W, D = 10.0, 11.0
    with place((*STORE, 0), rz=-math.pi / 2 - 0.12), bent([(0, 0, 0, 1), (7, 0, 0, 1), (12, -0.4, -0.2, 1.02), (23, 0.7, -0.5, 1)]):
        boxr('kamien', -W / 2, W / 2, -D / 2, D / 2, -0.6, 7.2)
        quoins(W, D, 0, 7.2)
        with side(W, D, 'f'):
            quad('cien', [(-2.6, -0.04, 0.4), (2.6, -0.04, 0.4), (2.6, -0.04, 6.4), (-2.6, -0.04, 6.4)], (0, -1, 0))
            for sx in (-1, 1):
                upright('belki', sx * 2.9 - 0.35, sx * 2.9 + 0.35, 0.5, 0, 6.7)
                hull('okiennice', [(sx * 2.6 + a * sx, b_, z) for a, b_ in ((0, -0.3), (0.2, -0.1), (1.9, -2.2), (2.1, -2.0)) for z in (0.5, 6.2)])
            fbox('belki', -3.4, 3.4, -0.7, 0, 6.4, 7.0)
            crate((-1.4, -0.6, 1.5), 2.2, 0.1)
            crate((1.3, -0.5, 1.3), 1.9, -0.2)
            sack((0.0, -1.2, 0.3), 0.8, (0, 0, 0.3), 5)
        for n in 'lrb':
            with side(W, D, n):
                ashlar(D - 2, 0.8, 6.6, 50, 5)
                win(0, 1.8, 3.4, 5.8, 'd')
        j = 0.9
        boxr('belki', -W / 2 - j - 0.2, W / 2 + j + 0.2, -D / 2 - j - 0.2, D / 2 + j + 0.2, 7.2, 7.8)
        boxr('tynk_z', -W / 2 - j, W / 2 + j, -D / 2 - j, D / 2 + j, 7.8, 13.0)
        for n in 'flrb':
            with side(W, D, n, j):
                L = (W if n in 'fb' else D) + 2 * j
                posts(L, 7.8, 13.0, (-1.8, 1.8), [(-L / 2 + 0.5, -2.2), (L / 2 - 0.5, 2.2)])
                win(0, 2.3, 9.2, 11.8, 't', fl=n == 'f')
        e = W / 2 + j
        with place((0, 0, 0), rz=math.pi / 2):
            roof(-D / 2 - j, D / 2 + j, (-e, 13.0), (0, 22.4), (e, 13.0), LUPEK, rows=5, segs=3, sag=0.9, ov=1.4, seed=43, gable='tynk_z')
        with side(W + 2 * j, D + 2 * j, 'f', 0.05):       # the merchants' gold ring
            prism2('kupiec', [(1.5 * math.cos(2 * math.pi * i / 12), 16.0 + 1.5 * math.sin(2 * math.pi * i / 12)) for i in range(12)], 0.3, mtx((0, -0.2, 0)))
            ring_flat((0, -0.4, 16.0), 0.85, 1.2, 12, 'zloto')


def ring_flat(c, r0, r1, n, m):
    x, y, z = c
    for i in range(n):
        a0, a1 = 2 * math.pi * i / n, 2 * math.pi * (i + 1) / n
        quad(m, [(x + r * math.cos(a), y, z + r * math.sin(a)) for r, a in ((r0, a0), (r1, a0), (r1, a1), (r0, a1))], (0, -1, 0))


def gate():
    """The timber gate over the pull-in: two stout braced posts on stone feet, a bowed beam under a little shingle roof,
    and the broad board with a covered wagon on two short chains under its middle; lanterns on the posts."""
    global G
    G = 'brama'
    gx, gy, h = GATE
    with place((gx, gy, 0)):
        for sx in (-1, 1):
            x = sx * h
            cyl('kamien', (x, 0, -0.4), 1.5, 1.7, 8, 1.15)
            boxr('belki', x - 0.6, x + 0.6, -0.6, 0.6, 1.0, 14.6)
            for zz in (2.2, 12.4):
                boxr('kamien2' if zz < 3 else 'obrecz', x - 0.72, x + 0.72, -0.72, 0.72, zz, zz + 0.4)
            beam('belki', (x - sx * 0.4, 0, 10.0), (x - sx * 3.8, 0, 14.0), 0.6)
            boxr('belki', x - 0.35, x + 0.35, -2.0, -0.5, 9.2, 9.6)
            lantern((x, -1.6, 10.2), 1.0)
            for f in (0, math.pi):                       # a pennant on either face: a point below, the gold ring on it
                with place((x, 0, 0), rz=f):
                    prism2('p_nieb' if sx < 0 else 'p_czerw', [(-1.05, 8.9), (1.05, 8.9), (0.95, 5.2), (0, 3.3), (-0.95, 5.2)], 0.12, mtx((0, -0.8, 0)))
                    prism2('zloto', [(-1.15, 8.6), (1.15, 8.6), (1.15, 8.95), (-1.15, 8.95)], 0.2, mtx((0, -0.84, 0)))
                    ring_flat((0, -0.9, 6.7), 0.42, 0.72, 12, 'zloto')
        n = 6
        P = [Vector((-h - 1.6 + (2 * h + 3.2) * k / n, 0, 14.0 + 1.1 * math.sin(math.pi * k / n))) for k in range(n + 1)]
        rr = random.Random(8)
        for a, b_ in zip(P, P[1:]):
            beam('belki', a, b_, 0.9, 1.0)
            for s in (-1, 1):
                o_ = rr.uniform(0, 0.15)
                quad(RDZA[rr.randrange(3)], [a + Vector((0, 0, 1.9)), b_ + Vector((0, 0, 1.9)), b_ + Vector((0, s * 1.7, 0.7 + o_)), a + Vector((0, s * 1.7, 0.7 + o_))], (0, s, 1.5))
                quad('rdza3', [a + Vector((0, s * 1.7, 0.7 + o_)), b_ + Vector((0, s * 1.7, 0.7 + o_)), b_ + Vector((0, s * 1.7, 0.4)), a + Vector((0, s * 1.7, 0.4))], (0, s, 0))
                quad('belki', [a + Vector((0, s * 1.7, 0.4)), b_ + Vector((0, s * 1.7, 0.4)), b_ + Vector((0, 0, 0.45)), a + Vector((0, 0, 0.45))], (0, 0, -1))
        for p, s in ((P[0], -1), (P[-1], 1)):
            quad('belki', [p + Vector((0, 0, 1.9)), p + Vector((0, 1.7, 0.4)), p + Vector((0, -1.7, 0.4))], (s, 0, 0))
        # the board: a covered wagon in relief, on both faces
        for sx in (-1, 1):
            beam('metal', (sx * 2.6, 0, 13.4), (sx * 2.6, 0, 14.9), 0.3)
        prism2('deski', [(-4.0, 9.0), (4.0, 9.0), (4.4, 11.0), (3.8, 12.9), (-3.8, 12.9), (-4.4, 11.0)], 0.5, Matrix.Translation((0, 0, 0.9)))
        for f in (-1, 1):
            def at(m, pts, d=0.14):
                prism2(m, pts, d, Matrix.Translation((0, f * 0.3, 0.9)))
            at('belki', [(-2.6, 10.2), (2.4, 10.2), (2.7, 10.9), (-2.8, 10.9)], 0.2)
            at('plotno', [(-2.7, 10.9), (2.6, 10.9), (2.9, 11.8), (1.4, 12.4), (0, 12.25), (-1.5, 12.4), (-3.0, 11.8)], 0.16)
            for x in (-1.6, 1.5):
                at('zloto', [(x + 0.72 * math.cos(2 * math.pi * i / 8), 10.05 + 0.72 * math.sin(2 * math.pi * i / 8)) for i in range(8)], 0.3)
                at('belki', [(x + 0.4 * math.cos(2 * math.pi * i / 6), 10.05 + 0.4 * math.sin(2 * math.pi * i / 6)) for i in range(6)], 0.4)
    # low dry-stone walls with their cap stones either side, down to the milestone and the signpost
    stone_wall([(-14.2, -44.0), (-22.0, -44.4), (-31.0, -46.8)], 2.0, 3)
    stone_wall([(23.0, -47.6), (34.0, -47.2), (44.0, -46.6)], 2.0, 4)
    for k, (x, y) in enumerate(((-16.5, -42.2), (-21.5, -42.4), (28.0, -45.4), (40.0, -45.0))):
        flowers(x, y, 6, 1.1, 60 + k)


def paving():
    """Packed earth with worn cobbles: rings of setts round the campfire, a strip to the gate and one to the inn's
    porch; stones lost here and there (more towards the edge), three greys, no two quite level."""
    global G
    G = 'bruk'
    rr = random.Random(77)
    fx, fy = FIRE
    P = []
    for k in range(26):                         # the trodden yard's edge
        a = 2 * math.pi * k / 26
        x, y = fx + 5 + 35.0 * math.cos(a), fy - 10 + 33.5 * math.sin(a)
        q = 1 + 0.05 * math.sin(3 * a + 1) + rr.uniform(-0.03, 0.03)
        P.append((min(43, max(-41.0, x * q)), max(-44.5, y * q)))
    plate('ziemia', P, 0.16, 0.7)
    plate('ziemia', [(-12.0, -51.5), (14.0, -51.5), (13.0, -40.0), (-11.0, -40.0)], 0.19, 0.7)
    # trodden ground under the stalls and before the stable
    plate('ziemia', [(-50.5, -39.5), (-40.0, -41.0), (-33.0, -36.0), (-33.0, 0.0), (-37.0, 5.5), (-49.5, 4.0), (-51.5, -18.0)], 0.13, 0.7)
    plate('ziemia', [(-21.5, 21.0), (-8.0, 19.0), (16.0, 19.0), (17.0, 27.0), (6.0, 35.5), (-4.0, 34.8), (-21.5, 34.8)], 0.12, 0.7)
    plate('ziemia', [(43.0, -44.0), (48.5, -42.0), (48.0, -29.0), (43.0, -20.0), (36.0, -22.0), (34.0, -40.0)], 0.13, 0.7)

    def sett(cs, z):
        quad(('bruk', 'bruk2', 'bruk3')[rr.choice((0, 0, 1, 2))], [(x, y, z + rr.uniform(-0.02, 0.02)) for x, y in cs], (0, 0, 1))
    r = 3.7
    while r < 25:
        w = rr.uniform(1.6, 2.1)
        n = max(9, round(2 * math.pi * r / 2.9))
        ph = rr.random()
        lost = 0.06 + 0.45 * max(0.0, (r - 14) / 11) ** 2
        for i in range(n):
            if rr.random() < lost:
                continue
            a0, a1 = 2 * math.pi * (i + ph) / n, 2 * math.pi * (i + 1 + ph) / n
            g0, g1 = 0.1 / r, 0.1 / r
            q0, q1 = r + rr.uniform(0.0, 0.12), r + w - rr.uniform(0.06, 0.25)
            sett([(fx + q * math.cos(a), fy + q * math.sin(a)) for q, a in ((q0, a0 + g0), (q1, a0 + g0), (q1, a1 - g1), (q0, a1 - g1))], 0.3)
        r += w + 0.08
    # the strip to the gate, laid in courses
    y = -51.0
    while y < -21.5:
        d = rr.uniform(1.7, 2.2)
        x = -8.4 + rr.uniform(-0.8, 0.8)
        while x < 10.2:
            w = rr.uniform(2.4, 3.6)
            if math.hypot(x + w / 2 - fx, y + d / 2 - fy) > 25.3 and rr.random() > 0.05 + 0.25 * (abs(x + w / 2 - 1) / 10) ** 3:
                sett([(x, y), (x + w - 0.14, y + rr.uniform(-0.08, 0.08)), (x + w - 0.14, y + d - 0.14), (x, y + d - 0.14)], 0.31)
            x += w
        y += d
    # to the porch
    a, b_ = Vector((-21.5, 17.5)), Vector((-35.4, 26.6))
    d = (b_ - a).normalized()
    s = Vector((-d.y, d.x))
    t = 0.0
    while t < (b_ - a).length:
        u = -3.6 + rr.uniform(-0.4, 0.4)
        while u < 3.4:
            w = rr.uniform(2.0, 2.8)
            if rr.random() > 0.08:
                sett([a + d * (t + p) + s * (u + q) for p, q in ((0, 0), (1.7, 0), (1.7, w - 0.13), (0, w - 0.13))], 0.33)
            u += w
        t += 1.85
    plate('ziemia', [a + s * 5, b_ + s * 5.4, b_ - s * 5.4, a - s * 5], 0.21, 0.7)


def clutter():
    """What gathers in a yard: grass in the joints' edge, a notice board, flower tubs, a pallet of sacks."""
    global G
    G = 'drobiazgi'
    rr = random.Random(90)
    for k in range(13):
        a = rr.uniform(0, 6.28)
        q = rr.uniform(22.5, 26.5)
        x, y = FIRE[0] + q * math.cos(a), FIRE[1] + q * math.sin(a)
        if (abs(x - 1) < 11 and y < -18) or math.hypot(x - WELL[0], y - WELL[1]) < 5:
            continue
        for s in range(3):
            limb('lisc', (x + 0.3 * s, y, 0.1), (x + 0.5 * s - 0.35, y + rr.uniform(-0.4, 0.4), rr.uniform(0.9, 1.5)), 0.22, 0.0, 3)
    with place((-24.5, -40.0, 0), rz=0.5):              # the notice board, facing the gate
        for sx in (-1, 1):
            limb('belki', (sx * 2.3, 0, -0.4), (sx * 2.3, 0, 5.6), 0.28, 0.24, 5)
        boxr('deski', -2.4, 2.4, -0.15, 0.15, 2.0, 5.0)
        for x, z, w, h, m in ((-1.4, 3.7, 1.2, 1.7, 'p_krem'), (0.3, 3.4, 1.0, 1.3, 'plotno'), (1.5, 3.9, 0.9, 1.4, 'p_krem'), (0.4, 4.45, 0.8, 0.5, 'p_musz')):
            quad(m, [(x - w / 2, -0.2, z - h / 2), (x + w / 2, -0.2, z - h / 2 + 0.06), (x + w / 2, -0.2, z + h / 2 + 0.06), (x - w / 2, -0.2, z + h / 2)], (0, -1, 0))
        for s in (-1, 1):
            quad('rdza' if s < 0 else 'rdza3', [(-3.0, 0, 6.5), (3.0, 0, 6.5), (3.0, s * 1.2, 5.5), (-3.0, s * 1.2, 5.5)], (0, s, 1))
            quad('belki', [(-3.0, 0, 6.3), (3.0, 0, 6.3), (3.0, s * 1.2, 5.4), (-3.0, s * 1.2, 5.4)], (0, 0, -1))
    for k, (x, y) in enumerate(((-32.6, 25.6), (-38.9, 25.6), (-23.2, 26.6))):
        cyl('beczka', (x, y, -0.1), 0.95, 1.3, 7, 1.1)
        cyl('obrecz', (x, y, 0.5), 1.07, 0.18, 7)
        for q in range(4):
            blob(('kwiat', 'kwiat2', 'lisc', 'kwiat3')[(q + k) % 4], (x + 0.5 * math.cos(q * 1.6), y + 0.5 * math.sin(q * 1.6), 1.45), (0.55, 0.5, 0.45), q, 6)
    with place((-34.2, -26.0, 0), rz=0.15):             # sacks and jars waiting for a buyer
        boxr('deski2', -1.9, 1.9, -1.6, 1.6, 0.1, 0.5)
        for q, (x, y, z) in enumerate(((-0.9, -0.6, 0.5), (0.9, -0.5, 0.5), (0.0, 0.8, 0.5))):
            sack((x, y, z), 0.8, (0, 0, q), 70 + q)


def well():
    """The yard's well: a round stone kerb, two posts and a small shingle roof, the windlass, buckets, a stone trough."""
    global G
    G = 'studnia'
    with place((*WELL, 0), rz=0.35):
        for i in range(10):
            a = 2 * math.pi * i / 10
            box(('kamien', 'kamien2', 'bruk2')[i % 3], (2.4 * math.cos(a), 2.4 * math.sin(a), 1.2), (0.95, 1.6, 2.7 + 0.12 * (i % 2)), (0, 0, a))
        cyl('woda', (0, 0, 1.2), 2.0, 0.2, 10)
        for sx in (-1, 1):
            boxr('belki', sx * 2.5 - 0.3, sx * 2.5 + 0.3, -0.3, 0.3, 2.2, 7.0)
            for sy in (-1, 1):
                beam('belki', (sx * 2.5, sy * 0.2, 5.2), (sx * 2.5, sy * 2.0, 7.1), 0.3)
        limb('drewno', (-2.6, 0, 4.2), (2.6, 0, 4.2), 0.42, 0.42, 7)
        limb('metal', (2.6, 0, 4.2), (3.4, 0, 4.2), 0.12, 0.12, 4)
        limb('metal', (3.4, 0, 4.3), (3.4, 0, 3.0), 0.12, 0.12, 4)
        beam('lina', (0.3, 0, 4.0), (0.3, 0, 2.6), 0.14)
        cyl('beczka', (0.3, 0, 1.7), 0.5, 1.0, 7, 0.65)
        roof(-2.8, 2.8, (-1.6, 6.9), (0, 10.0), (1.6, 6.9), GONT, rows=3, segs=3, sag=0.4, gov=0.8, ov=1.1, seed=51, gable='deski2', th=0.45)
        cyl('beczka', (-3.4, -1.9, 0.2), 0.6, 1.1, 7, 0.75)
        boxr('kamien2', 3.6, 5.4, -2.6, 2.0, -0.3, 1.5)
        boxr('woda', 3.95, 5.05, -2.2, 1.6, 1.3, 1.56)


def stall_back(kind):
    """The stall's back to the way behind it: planks under the awning's high edge, goods stacked and hung on them."""
    for k in range(6):
        x0 = -4.35 + k * 1.45
        boxr('deski' if k % 2 else 'deski2', x0, x0 + 1.4, -0.05, 0.2, 0.1, 5.5 + 0.25 * (k % 3))
    for zz in (1.4, 4.4):
        boxr('belki', -4.4, 4.4, 0.2, 0.4, zz, zz + 0.35)
    if kind == 'cloth':
        for x, w, m, m2 in ((-2.7, 2.6, 'dywan', 'dywan2'), (0.5, 2.2, 'dywan3', 'dywan2'), (3.2, 1.6, 'sukno_f', 'sukno_s')):
            boxr(m, x - w / 2, x + w / 2, 0.4, 0.52, 0.9, 5.0)
            quad(m2, [(x - w * 0.33, 0.56, 1.5), (x + w * 0.33, 0.56, 1.5), (x + w * 0.33, 0.56, 4.4), (x - w * 0.33, 0.56, 4.4)], (0, 1, 0))
            quad(m, [(x - w * 0.18, 0.6, 2.2), (x, 0.6, 1.8), (x + w * 0.18, 0.6, 2.2), (x + w * 0.18, 0.6, 3.7), (x, 0.6, 4.1), (x - w * 0.18, 0.6, 3.7)], (0, 1, 0))
    elif kind == 'produce':
        for x, z, s in ((-3.0, 0.9, 1.8), (-1.0, 0.9, 1.8), (-2.0, 2.65, 1.7)):
            crate((x, 1.5, z), s, 0.08 * x)
        sack((1.4, 1.4, 0), 0.9, (0, 0, 0.4), 8)
        sack((2.9, 1.3, 0), 0.8, (0, 0, 1.4), 9)
        blob('dynia', (0.4, 1.3, 0.5), (0.65, 0.65, 0.5), 3, 8)
    else:
        boxr('deski', -4.0, 4.0, 0.4, 1.3, 2.9, 3.1)
        for k in range(5):
            cyl('dzban' if k % 2 else 'dzban2', (-3.2 + k * 1.6, 0.85, 3.1), 0.5, 0.9, 7, 0.32)
        barrel((-3.0, 1.5, 0), 2.6, 1.0)
        barrel((3.0, 1.6, 0), 2.6, 1.0)
        for k in range(3):
            cyl('dzban2' if k % 2 else 'dzban', (-0.9 + k * 1.2, 1.2, 0), 0.5, 1.5, 7, 0.4)


def bunting():
    """Strings of little lanterns over the yard, high over the heads: gate to lamp posts, the inn to the well's side."""
    global G
    G = 'girlandy'
    string((-20.0, -22.0, 9.0), (GATE[0] - GATE[2], GATE[1], 14.0), 2.2, 7)
    string((GATE[0] + GATE[2], GATE[1], 14.0), (14.0, -18.0, 9.0), 2.2, 7)
    string((-20.0, -22.0, 9.0), (-37.0, -9.0, 9.0), 1.6, 5, light=False)
    string((-15.0, 14.0, 9.0), BAY_HOOK, 1.4, 4)      # to the hook on the bay's corner post, clear of its window


def inn_yard():
    global G
    G = 'lawy'
    trestle_table((-43.5, 20.0, 0), 0.05)
    trestle_table((-17.0, 25.0, 0), -0.08)
    for (x, y) in ((-49.5, 22.5), (-12.0, 23.0)):
        barrel((x, y, 0), 3.0)
        mug((x - 0.3, y + 0.2, 3.05))
    barrel((-20.8, 32.2, 0), 2.6)
    barrel((-20.8, 29.8, 0), 2.6)
    barrel((-20.8, 31.0, 2.6), 2.4)
    sack((-19.0, 30.6, 0), 0.9, (0, 0, 0.4), 31)
    # a two-wheeled handcart resting on its shafts by the inn
    with place((4.0, 33.0, 0), rz=0.5):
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
            am = (a0 + a1) / 2
            quad('belki', [(x + dx, (r + 0.08) * math.cos(a), zc + (r + 0.08) * math.sin(a)) for a, dx in ((a0, -0.14), (a0, 0.14), (a1, 0.14), (a1, -0.14))],
                 (0, math.cos(am), math.sin(am)))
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
            stall_back(kind)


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
    for (x, y) in LAMPS:
        lamp_post(x, y)


def trees():
    global G
    G = 'drzewa'
    for (x, y, s, sd) in ((-55.0, -24.0, 1.0, 1), (-56.0, 8.0, 1.15, 2), (-58.0, 44.0, 1.1, 3), (1.5, 51.0, 1.15, 4),
                          (12.5, 47.5, 0.9, 5), (58.0, -14.0, 0.95, 6), (56.0, 20.0, 1.05, 7)):
        tree(x, y, s, 600 + sd)
    # bushes by the inn and the paddock
    for k, (x, y) in enumerate(((-56.0, 33.0), (-2.0, 45.5), (54.0, 2.0), (17.5, 44.0), (-56.0, 24.0))):
        blob('korona3' if k % 2 else 'korona2', (x, y, 0.8), (2.0, 1.7, 1.4), 700 + k, 10)


# ---------------------------------------------------------------- render-only context
def context_scene():
    global G
    G = 'ctx'
    rr = random.Random(7)
    boxr('c_grass', -2000, 2000, -2000, 2000, -1.0, 0.08)
    # the road along X: dirt with two ruts and grassy middle strip
    boxr('c_ground', -600, 600, -64, -50, -0.6, 0.12)
    for yy in (-60.0, -54.0):
        boxr('c_rut', -600, 600, yy - 0.9, yy + 0.9, -0.6, 0.14)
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


FIGS = [(3.0, -54.0, 3.1), (-10.0, -10.0, 0.5), (-24.0, 12.0, 0.6)]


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
    sc.render.resolution_x, sc.render.resolution_y = 1280, 720
    sc.render.resolution_percentage = int(arg('--pct', '100'))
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
    shots = [                                               # (eye, target, field of view in degrees)
        ((-10.0, -80.0, 12.5), (-1.0, 0.0, 9.5), 72),        # (1) from the road, through the gate
        ((-2.0, -27.0, 12.5), (-22.0, 24.0, 8.5), 82),      # (2) the yard and the inn, the player's camera
        ((-14.0, 4.0, 12.5), (40.0, -20.0, 4.0), 82),       # (3) the yard towards the wagons and the store
        ((8.0, -106.0, 80.0), (3.0, -4.0, 0.0), 58),        # (4) from above
    ]
    only = [int(c) for c in arg('--shots', '1234')]
    for i, (loc, tgt, lens) in enumerate(shots, 1):
        if i not in only:
            continue
        cam.location = loc
        look_at(cam, tgt)
        cam.data.angle = math.radians(lens)
        cam.data.clip_end = 3000
        sc.render.filepath = os.path.join(HERE, '%s_%d.png' % (VER, i))
        bpy.ops.render.render(write_still=True)
        print('RENDER', sc.render.filepath)


def main():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    inn()
    stable_wing()
    warehouse()
    gate()
    paving()
    clutter()
    well()
    bunting()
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
