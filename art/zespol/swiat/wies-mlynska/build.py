"""Wieś Młyńska v03 (swiat.wies-mlynska): the Mill Village of Dolina Młyńska (Data/Lands/millvale), the cosiest place
on the way from the capital to the coast.

A tall crooked watermill (stone base on the river's quay, three jettied timber storeys, a sagging shingle roof with
dormers, a boarded sack-hoist house, a lower wing) with two big undershot wheels in a mill race with a sluice; round
the road six crooked cottages of different shapes (catslide, L-shaped, tall jettied, round, half stone with an outside
stair, turf-roofed), a bakery with a big domed oven, a green with a huge old linden, a round bench, a well and long
tables under lantern strings, a washing jetty with a roofed wash-house, ducks' house, geese pen, haystacks, beehives,
the flour cart, low stone walls, hedges and a covered notice board. All windows have two transoms or a diagonal
lattice, the framing has posts and single braces only: no cross anywhere. Nothing hangs from a beam but small lanterns.

Units: 1 Blender unit = 1 stud. Origin = the road's west side in the middle of the village at ground level (map
millvale (-160, -258), y 3.9, rot 45). The road enters from -Y (the green's junction) and leaves over the game's own
timber bridge at +Y; the river runs along X at y 47..77, its water at z -3.9. The river bed, the road and the bridge
are the game's (render-only context here; teren.luau samples Logic/LandTerrain into the scratch file --teren).
Blender Z up, the GLB is Y up. One object per element group (wies_<group>), own material slots, object origin =
bottom centre (the wheels: the axle's middle); marker cube `world_mill_village_01__ref` at the scene origin.

    /tmp/bpyenv/bin/python build.py --ver v03 [--no-render] [--samples 24] [--shots 1234] [--pct 100]
        [--teren teren.json]
"""
import json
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
OUT = arg('--out', HERE)
SAMPLES = int(arg('--samples', '24'))
RENDER = '--no-render' not in argv
TEREN = arg('--teren', '/tmp/wies_scratch/teren.json')
REF = 'world_mill_village_01'
WATER = -3.9

PAL = {
    # ground
    'sciezka': '#6E6050', 'bruk': '#7E7B76', 'bruk2': '#928A7C', 'bruk3': '#69655F', 'kraweznik': '#A39B8B', 'gleba': '#54412F', 'trawa': '#4F6E45',
    'trawa2': '#5B7A4C', 'zywoplot': '#35532F', 'zywoplot2': '#406238', 'lisc': '#4E7A3A', 'mech': '#4B6338',
    # stone
    'kamien': '#8E8C88', 'kamien2': '#A7A49D', 'k_dark': '#5E5C59', 'mokry': '#3B4240',
    # walls: warm plasters
    'tynk': '#DCCBA6', 'tynk_r': '#C99B80', 'tynk_o': '#CFA868', 'tynk_z': '#A9B08C', 'tynk_b': '#D8D0BE',
    # timber
    'belki': '#3B2A1F', 'deski': '#8A6240', 'deski2': '#76522F', 'drewno': '#6E4A2E', 'stare': '#7E6A55',
    'drzwi': '#5A2E22', 'drzwi2': '#2F4652', 'okiennice': '#2F5A5E', 'okiennice2': '#7A3B2A', 'okiennice3': '#4C5E36',
    'wnetrze': '#1E1712', 'kora': '#4A3A2E', 'sloj': '#C9A574', 'wiklina': '#8A7048',
    # roofs: three shades each
    'lupek': '#3C4A63', 'lupek2': '#46556F', 'lupek3': '#333F56', 'sliwka': '#5C3F48', 'sliwka2': '#6A4A52',
    'sliwka3': '#4E353E', 'rdza': '#7C4A35', 'rdza2': '#8A5740', 'rdza3': '#6B3F2D', 'gont': '#51493F',
    'gont2': '#5D5449', 'gont3': '#453D35',
    # glow
    'okno': '#FFB95E', 'ogien': '#FFB35C', 'zar': '#F07A2E',
    # props
    'metal': '#1E1E22', 'lina': '#A8926A', 'worek': '#CDBB97', 'worek2': '#B09C74', 'beczka': '#6E5238',
    'obrecz': '#2E2A28', 'siano': '#CDB061', 'siano2': '#B4974A', 'ul': '#C9A55E', 'ul2': '#A8873E',
    'chleb': '#C98A45', 'chleb2': '#A86A30', 'plotno': '#DDD6C6', 'plotno2': '#8FA6B8', 'obrus': '#A8433A',
    'maka': '#E8E2D4', 'dynia': '#D0802E', 'kapusta': '#7FA05A', 'papier': '#D9CDA8',
    'jablko': '#B8402F', 'kwiat': '#E8D27A', 'kwiat2': '#D86A6A', 'kwiat3': '#C9A0D0', 'ges': '#E9E4D8', 'dziob': '#DE9430',
    'kaczka': '#7A6248', 'kaczka2': '#2F5E46', 'piana': '#CFE0E4',
    # the linden
    'pien': '#54402F', 'korona': '#3E6636', 'korona2': '#4D7A40', 'korona3': '#62904A',
}
EMIT = {'okno': 1.9, 'ogien': 3.2, 'zar': 1.2}
ROUGH = {'metal': 0.5, 'mokry': 0.4, 'piana': 0.6}
METAL = {'metal': 0.5}
CTX = {'c_grass': '#4F6E45', 'c_grass2': '#58784B', 'c_grass3': '#47643E', 'c_hill': '#466443', 'c_hill2': '#3D5A3F',
       'c_far': '#5C6780', 'c_far2': '#505C76', 'c_snow': '#A9B8D0', 'c_tree': '#2B4C35', 'c_tree2': '#24442F',
       'c_tree3': '#3C5E38', 'c_trunk': '#3B2A1F', 'c_road': '#6B5B48', 'c_bed': '#4E4A3C', 'c_man': '#3C4560',
       'c_water': '#17585F', 'c_plank': '#75685A', 'c_beam': '#4A382B'}
ALLPAL = dict(PAL, **CTX)
ROUGH['c_water'] = 0.08

bpy.ops.wm.read_factory_settings(use_empty=True)          # no default cube, lamp or camera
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


def tube(m, a, b_, t, w):
    """A square beam whose two ends are inside other things: its four sides."""
    a, b_ = Vector(a), Vector(b_)
    d = (b_ - a).normalized()
    u = d.cross(Vector((0, 1, 0)) if abs(d.y) < 0.9 else Vector((1, 0, 0))).normalized()
    v = d.cross(u)
    c = [u * (sx * w / 2) + v * (sy * t / 2) for sx, sy in ((-1, -1), (1, -1), (1, 1), (-1, 1))]
    for p, q in zip(c, c[1:] + c[:1]):
        quad(m, [a + p, b_ + p, b_ + q, a + q], p + q)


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


def lantern(c, size=1.0, light=True, hang=0.0):
    x, y, z = c
    s = size
    if hang:
        beam('metal', (x, y, z + 0.7 * s), (x, y, z + 0.7 * s + hang), 0.08)
    cyl('metal', (x, y, z + 0.45 * s), 0.6 * s, 0.55 * s, 4, 0, (0, 0, math.pi / 4))
    box('ogien', (x, y, z), (0.62 * s, 0.62 * s, 0.9 * s))
    box('metal', (x, y, z - 0.5 * s), (0.75 * s, 0.75 * s, 0.15 * s))
    if light:
        LIGHTS.append((tuple(XF @ Vector((x, y, z))), 200 * s * s, (1.0, 0.62, 0.30)))


def barrel(c, h=3.0, r=1.15, rot=(0, 0, 0), lid='deski'):
    M = mtx(c, rot)
    pts = []
    for zz, rr_ in ((0, r * 0.85), (h * 0.5, r), (h, r * 0.85)):
        for i in range(7):
            a = 2 * math.pi * (i + 0.5) / 7
            pts.append((rr_ * math.cos(a), rr_ * math.sin(a), zz))
    hull('beczka', pts, M)
    for zz, rr_ in ((h * 0.18, r * 0.93), (h * 0.82, r * 0.93)):
        P = [Vector((rr_ * 1.05 * math.cos(2 * math.pi * (i + 0.5) / 7), rr_ * 1.05 * math.sin(2 * math.pi * (i + 0.5) / 7), zz)) for i in range(7)]
        for p, q in zip(P, P[1:] + P[:1]):
            up = Vector((0, 0, 0.15))
            quad('obrecz', [M @ (p - up), M @ (q - up), M @ (q + up), M @ (p + up)], M.to_3x3() @ (p + q - Vector((0, 0, 2 * zz))))
    hull(lid, [(r * 0.8 * math.cos(2 * math.pi * (i + 0.5) / 7), r * 0.8 * math.sin(2 * math.pi * (i + 0.5) / 7),
                h + dz) for i in range(7) for dz in (-0.05, 0.04)], M)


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
    blob(m, (x, y, z + 0.9 * s), (0.95 * s, 0.85 * s, 0.95 * s), seed, 9, rot)
    cyl('lina', (x, y, z + 1.55 * s), 0.34 * s, 0.55 * s, 3, 0.52 * s, rot)


# ---------------------------------------------------------------- low-cost faces and the storybook warp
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
    """Post, jamb or shutter on a wall face: front and the two sides; a thin one is only its front."""
    if d < 0.1:
        return quad(m, [(x0, -d, z0), (x1, -d, z0), (x1, -d, z1), (x0, -d, z1)], (0, -1, 0))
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


KNOTS = []                                                     # heights at which the house being built bends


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
        global BM, XF, KNOTS
        self.bm, self.xf, self.nl, self.nf = BM, XF, len(LIGHTS), len(FX)
        BM, XF, KNOTS = {}, Matrix.Identity(4), [q[0] for q in self.k]

    def __exit__(self, *a):
        global BM, XF, G, KNOTS
        new, BM, XF, KNOTS = BM, self.bm, self.xf, []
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
    level(fr, x0 - 0.3, x1 + 0.3, 0.34 if zb < 9 else 0.1, zt, zt + 0.4, top=False, low=zb < 9)
    level(fr, x0 - 0.45, x1 + 0.45, 0.5, zb - 0.35, zb, low=False)
    for a in (x0 - 0.3, x1):                  # high up, where nobody sees its side, the jamb is flat
        upright(fr, a, a + 0.3, 0.3 if zb < 9 else 0.09, zb, zt)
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
            upright(sh, min(a, b_), max(a, b_), 0.24 if zb < 15 else 0.095, zb - 0.1, zt + 0.1)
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
        upright(m, x - t / 2, x + t / 2, 0.26 if z0 < 8.6 else 0.07, z0 + t, z1 - t)
    for xa, xb in braces:                     # from the foot at xa to the head at xb
        a, b_ = z0 + t, z1 - t
        s = 0.3 if xb > xa else -0.3
        e = 0.2 if z0 < 8.6 else 0.055
        q = [(xa, -e, a), (xa + 2.4 * s, -e, a), (xb, -e, b_), (xb - 2.4 * s, -e, b_)]
        quad(m, q, (0, -1, 0))
        if z0 >= 8.6:
            continue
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
        level(m[k % len(m)], x - w, x + w, 0.14, z - h, z + h, low=False)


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
                if z0 + b_ > 6.5:                                # its top is over everybody's eyes
                    continue
                quad(m, [(X, Y, b_), (xi, Y, b_), (xi, Y - sy * 0.14, b_), (X - sx * 0.14, yi, b_), (X, yi, b_)], (0, 0, 1))


# ---------------------------------------------------------------- crooked roofs
def curve(t, bell):
    return (1 - bell) * t + bell * t * t


def roof(x0, x1, f, r, b, mats, rows=4, segs=5, sag=1.0, gov=1.1, ov=1.6, bell=0.36, seed=1, gable='tynk', th=0.7,
         barge='belki', ends=(True, True), ridge=None):
    """Sagging bell-cast shingle roof, ridge along x. f/b = (wall y, wall top z) of the front and back eaves,
    r = (ridge y, ridge z). mats = three shades mixed per shingle patch. Also closes the gables."""
    global G
    rr = random.Random(seed)
    xa, xb = x0 - gov, x1 + gov
    us = [i / segs for i in range(segs + 1)]
    xs = [xa + (xb - xa) * u for u in us]
    dip = [-sag * (1 - (2 * u - 1) ** 2) + (rr.uniform(-0.18, 0.18) if 0 < u < 1 else 0) for u in us]
    fall, wide = {}, 0.6
    for sg, (yw, zw) in ((-1, f), (1, b)):
        run = abs(r[0] - yw)
        tw = ov / (ov + run)
        c = curve(tw, bell)
        over = 0.15 + 0.45 * sag                   # the sagging slope still clears the wall's top
        ze = (zw + over - r[1] * c) / (1 - c)
        ye = yw + sg * ov
        ts = [k / rows for k in range(rows + 1)]
        # one lip for every corner, shared by the shingle patches that meet there: no slit between them
        lips = [[(th if k == 0 else 0.34) + rr.uniform(-0.06, 0.08) for _ in xs] for k in range(rows)]
        P = [(ye + (r[0] - ye) * t, ze + (r[1] - ze) * curve(t, bell)) for t in ts]
        for i in range(segs):
            for k in range(rows):
                (ya, za), (yb, zb) = P[k], P[k + 1]
                d0, d1 = dip[i], dip[i + 1]
                w0, w1 = 0.25 + 0.75 * ts[k], 0.25 + 0.75 * ts[k + 1]
                l0, l1 = lips[k][i], lips[k][i + 1]
                m = mats[rr.choice((0, 0, 1, 2))]
                a0, a1 = (xs[i], ya, za + d0 * w0 + l0), (xs[i + 1], ya, za + d1 * w0 + l1)
                b1, b0 = (xs[i + 1], yb, zb + d1 * w1 + 0.03), (xs[i], yb, zb + d0 * w1 + 0.03)
                quad(m, [a0, a1, b1, b0], (0, sg * 0.3, 1))
                quad(mats[2], [a0, a1, (a1[0], ya, a1[2] - l1 - 0.05), (a0[0], ya, a0[2] - l0 - 0.05)], (0, sg, 0))
                if xb - xa > 12 and (k == 0 or k % 2):   # a house's roof: dark boards close under the shingles, over the soffit
                    e = min(k + 2, rows) if k else 1
                    hi = 0 if k else 0.4
                    we = 0.25 + 0.75 * ts[e]
                    f_ = (P[e][1] - P[k][1]) / 2 + P[k][1] - P[min(k + 1, rows)][1] if e == k + 2 else 0
                    old, G = G, 'podklad'
                    quad('wnetrze', [(xs[i], ya, za + d0 * w0 - 0.1 - f_ + hi), (xs[i + 1], ya, za + d1 * w0 - 0.1 - f_ + hi),
                                     (xs[i + 1], P[e][0], P[e][1] + d1 * we - 0.1 - f_), (xs[i], P[e][0], P[e][1] + d0 * we - 0.1 - f_)], (0, sg * 0.3, 1))
                    G = old
                if k == rows - 1:                  # how far the slope falls in the ridge cap's half width
                    fall[sg, i], fall[sg, i + 1] = ((q[2] - e[2]) * wide / max(0.1, abs(yb - ya)) for q, e in ((b0, a0), (b1, a1)))
            # soffit from the eave to the wall
            yi, zi = yw - sg * 0.1, zw + 0.1
            quad('belki', [(xs[i], ye, P[0][1] + dip[i] * 0.25), (xs[i + 1], ye, P[0][1] + dip[i + 1] * 0.25),
                           (xs[i + 1], yi, zi + dip[i + 1] * 0.25), (xs[i], yi, zi + dip[i] * 0.25)], (0, 0, -1))
        for e, (x, xw, out) in enumerate(((xa, x0, -1), (xb, x1, 1))):
            if not ends[e]:
                continue
            o_, low = x, 0.6
            for k in range(rows):                  # the bargeboard: one unbroken strip, over the shingles' ends, and its underside
                (ya, za), (yb, zb) = P[k], P[k + 1]
                up = max(0.5, max(q[0 if e == 0 else -1] for q in lips[k:k + 1]) + 0.08)
                quad(barge, [(o_, ya, za + up), (o_, yb, zb + 0.5), (o_, yb, zb - low), (o_, ya, za - low)], (out, 0, 0))
                quad(barge, [(o_, ya, za - low), (o_, yb, zb - low), (xw, yb, zb - low), (xw, ya, za - low)], (0, 0, -1))
            ye_, zo = P[0]                         # its foot at the eaves: closed in front and towards the wall
            quad(barge, [(o_, ye_, zo - low), (xw, ye_, zo - low), (xw, ye_, zo + 0.02), (o_, ye_, zo + 0.02)], (0, sg, 0))
            t_ = ov / (ov + run)
            zf = zo + (P[1][1] - zo) * min(1, t_ * rows)
            if xb - xa > 7:
                quad(barge, [(xw, ye_, zo - low), (xw, yw - sg * 0.2, zf - low), (xw, yw - sg * 0.2, zf), (xw, ye_, zo + 0.02)], (-out, 0, 0))
            # gable wall
            if gable:
                zlow = min(f[1], b[1]) - 0.12           # over the wall's top edge: no slit seen from below
                xg = xw + out * 0.03
                ks = [yw] + [p[0] for p in P if (p[0] - yw) * -sg > 0.01]
                sink = dip[1 if e == 0 else -2] * (gov / (xs[1] - xs[0]))         # the slope has begun to sag over the wall
                zs = [zw + over + sink * 0.4 - 0.06] + [p[1] + sink * (0.25 + 0.75 * t) - 0.06 for p, t in zip(P, ts) if (p[0] - yw) * -sg > 0.01]
                for j in range(len(ks) - 1):
                    lo = [zlow] + [q for q in KNOTS if zlow + 0.1 < q < max(zs[j], zs[j + 1]) - 0.1]
                    for za, zb in zip(lo, lo[1:] + [1e3]):       # cut where the house bends, so it stays behind its windows
                        poly = [(ks[j], zlow), (ks[j + 1], zlow), (ks[j + 1], zs[j + 1]), (ks[j], zs[j])]
                        for lim, s_ in ((za, 1), (zb, -1)):
                            new = []
                            for p, q in zip(poly, poly[1:] + poly[:1]):
                                dp, dq = (p[1] - lim) * s_, (q[1] - lim) * s_
                                if dp >= -1e-6:
                                    new.append(p)
                                if dp * dq < -1e-9:
                                    new.append((p[0] + (q[0] - p[0]) * dp / (dp - dq), lim))
                            poly = new
                        if len(poly) > 2:
                            quad(gable, [(xg, y_, z_) for y_, z_ in poly], (out, 0, 0))
    xs[0], xs[-1] = xa - 0.06, xb + 0.06           # the ridge's cap closes over the bargeboards
    for i in range(segs):
        for sg in (-1, 1):
            quad(ridge or mats[2], [(xs[i], r[0], r[1] + dip[i] + 0.55), (xs[i + 1], r[0], r[1] + dip[i + 1] + 0.55),
                                    (xs[i + 1], r[0] + sg * wide, r[1] + dip[i + 1] - fall[sg, i + 1]), (xs[i], r[0] + sg * wide, r[1] + dip[i] - fall[sg, i])],
                 (0, sg, 0.5))
    for x, out in ((xa, -1), (xb, 1)):
        quad(ridge or mats[2], [(x + out * 0.06, r[0], r[1] + 0.55), (x + out * 0.06, r[0] - wide, r[1] - fall[-1, 0 if out < 0 else segs]), (x + out * 0.06, r[0] + wide, r[1] - fall[1, 0 if out < 0 else segs])], (out, 0, 0))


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
    cyl('rdza', (x + lean, y, z1 + 0.4), 0.5, 1.0, 6, 0.4)
    if fire:
        FX.append(('smoke', tuple(round(q, 1) for q in XF @ Vector((x + lean, y, z1 + 1.6)))))


def flowers(x, y, n, r, seed):
    rr = random.Random(seed)
    for k in range(round(n * 0.7)):
        a, d = rr.uniform(0, 6.28), r * math.sqrt(rr.random())
        blob(('kwiat', 'kwiat2', 'kwiat3', 'lisc')[k % 4], (x + d * math.cos(a), y + d * math.sin(a), 0.32),
             (0.52, 0.52, 0.48), k, 6)


def daisy(c, r, m, tilt=(0, 0), heart='siano'):
    """An open flower: five pointed petals bent up round a raised heart."""
    with place(c, rx=tilt[0], ry=tilt[1]):
        for k in range(5):
            a = 2 * math.pi * k / 5
            q = [(0, 0, 0)] + [(e * r * math.cos(a + d), e * r * math.sin(a + d), z * r) for e, d, z in ((0.62, -0.5, 0.1), (1.0, 0, 0.16), (0.62, 0.5, 0.1))]
            quad(m, q, (0, 0, 1))
        cyl(heart, (0, 0, -0.02), 0.3 * r, 0.3 * r, 5, 0.16 * r)


def tulip(c, h, m, lean=(0, 0), r=0.24):
    """A cup on a stalk."""
    x, y, z = c
    top = Vector((x + lean[0], y + lean[1], z + h))
    limb('lisc', (x, y, z), top, 0.07, 0.07, 3)
    hull(m, [(top.x + q * r * math.cos(a), top.y + q * r * math.sin(a), top.z + e * r) for q, e in ((0.55, -0.25), (1.0, 0.9), (0.72, 2.2))
             for a in (0.3, 0.3 + 2 * math.pi / 3, 0.3 + 4 * math.pi / 3)])


def long_loaf(c, L, r, rz, m='chleb', rx=0.0):
    """A long loaf with three pale cuts across its flat back."""
    with place(c, rz=rz, rx=rx):
        hull(m, [(sx * L * u, sy * w * r, z * r) for sx in (-1, 1) for u, q in ((0.5, 0.45), (0.32, 1.0)) for sy in (-1, 1)
                 for w, z in ((0.95 * q, 0), (0.6 * q, 0.5 + 0.55 * q))])
        for x in (-0.2, 0.0, 0.2):
            quad('sloj', [(x * L + dx + dy * 0.5, dy * r * 0.95, 1.05 * r + 0.03) for dx, dy in ((-0.06, -0.55), (0.06, -0.55), (0.06, 0.55), (-0.06, 0.55))], (0, 0, 1))


def ring_loaf(c, r, t, m='chleb2', n=7):
    x, y, z = c
    prof = ((r + t, 0.0), (r, 1.15 * t), (r - t, 0.0))
    for k in range(n):
        a0, a1 = 2 * math.pi * k / n, 2 * math.pi * (k + 1) / n
        for (ra, za), (rb, zb), o_ in ((prof[0], prof[1], 1), (prof[1], prof[2], -1)):
            am = (a0 + a1) / 2
            quad(m if k % 2 else 'chleb', [(x + q * math.cos(a), y + q * math.sin(a), z + h) for q, h, a in ((ra, za, a0), (ra, za, a1), (rb, zb, a1), (rb, zb, a0))],
                 (o_ * math.cos(am), o_ * math.sin(am), 1))


def wheat_ear(p, d, out, L, w, m='siano'):
    """An ear of wheat in relief from p along d (unit), lying on a face that looks along `out`: a stalk and five grains."""
    p, d, out = Vector(p), Vector(d).normalized(), Vector(out).normalized()
    s_ = out.cross(d)
    quad(m, [p + s_ * a + d * b_ for a, b_ in ((-0.12 * w, 0), (0.12 * w, 0), (0.12 * w, L * 0.95), (-0.12 * w, L * 0.95))], out)
    for k in range(5):
        t = 0.42 + 0.125 * k if k < 4 else 0.95
        e = (d + s_ * (0.75 if k % 2 else -0.75)).normalized() if k < 4 else d
        c = p + d * (L * t) + s_ * ((0.42 if k % 2 else -0.42) * w if k < 4 else 0)
        f, g_ = out.cross(e) * 0.3 * w, e * 0.62 * w
        top = c + out * 0.22 * w
        P = [c - g_, c + f, c + g_, c - f]
        for a, b_ in zip(P, P[1:] + P[:1]):
            quad(m, [a, b_, top], (a + b_) / 2 - c + out)


def bush(x, y, s, seed, m='zywoplot2'):
    blob(m, (x, y, s * 0.7), (s * 1.1, s, s * 0.9), seed, 10, (0, 0, seed))


def woodpile(x, y, rz, n=5, rows=3, L=2.6):
    """Logs with pale ends, stacked in a pyramid-less row between two stakes."""
    with place((x, y, 0), rz=rz):
        for k in range(rows):
            for i in range(n - (k % 2)):
                px = (i - (n - 1 - (k % 2)) / 2) * 0.98
                pz = 0.48 + k * 0.84
                quad_log(px, pz, L)
        for sx in (-1, 1):
            boxr('belki', sx * (n * 0.49 + 0.2) - 0.14, sx * (n * 0.49 + 0.2) + 0.14, -0.2, 0.2, 0, rows * 0.9 + 0.5)


def quad_log(px, pz, L):
    n = 5
    ring = [(px + 0.47 * math.cos(2 * math.pi * (i + 0.5) / n), pz + 0.47 * math.sin(2 * math.pi * (i + 0.5) / n)) for i in range(n)]
    for i in range(n):
        (xa, za), (xb, zb) = ring[i], ring[(i + 1) % n]
        if (za + zb) / 2 < pz - 0.05:
            continue
        quad('kora', [(xa, -L / 2, za), (xb, -L / 2, zb), (xb, L / 2, zb), (xa, L / 2, za)], ((xa + xb) / 2 - px, 0, (za + zb) / 2 - pz))
    for s in (-1, 1):
        quad('sloj', [(a, s * L / 2, z) for a, z in ring], (0, s, 0))


def garden(x0, x1, y0, y1, rows, seed, fence=True, gap=None):
    """Vegetable beds: earth ridges with cabbages, pumpkins and greens; a low wattle fence."""
    rr = random.Random(seed)
    for k in range(rows):
        y = y0 + (k + 0.5) * (y1 - y0) / rows
        hw = (y1 - y0) / rows * 0.32
        hull('gleba', [(x, y + dy, z) for x in (x0 + 0.6, x1 - 0.6) for dy, z in ((-hw, 0), (hw, 0), (-hw * 0.6, 0.35), (hw * 0.6, 0.35))])
        x = x0 + 1.5
        while x < x1 - 1:
            m, s = (('kapusta', 0.55), ('dynia', 0.5), ('lisc', 0.6))[k % 3]
            blob(m, (x, y, 0.35 + s * 0.5), (s, s, s * 0.8), int(x * 9 + y), 7)
            x += 2.1 + rr.uniform(-0.2, 0.3)
    if fence:
        pts = [(x0, y0), (x1, y0), (x1, y1), (x0, y1), (x0, y0)]
        for i in range(4):
            if i != gap:
                wattle(pts[i], pts[i + 1])


def wattle(a, b_, h=1.7, step=5.4):
    """Woven fence: stakes and one woven band."""
    a, b_ = Vector((a[0], a[1], 0)), Vector((b_[0], b_[1], 0))
    L = (b_ - a).length
    n = max(1, round(L / step))
    for i in range(n + 1):
        p = a + (b_ - a) * i / n
        cyl('kora', (p.x, p.y, -0.2), 0.16, h + 0.45, 3, 0.1)
    rz = math.atan2(b_.y - a.y, b_.x - a.x)
    c = (a + b_) / 2
    lid('wiklina', (c.x, c.y, h * 0.28), (L, 0.22, h * 0.52), rz)
    lid('stare', (c.x, c.y, h * 0.8), (L, 0.16, h * 0.4), rz)


def stone_wall(pts, h=2.0, seed=0, t=1.3):
    """Low dry-stone wall: uneven blocks and a cap course."""
    rr = random.Random(seed)
    for (ax, ay), (bx, by) in zip(pts[:-1], pts[1:]):
        L = math.hypot(bx - ax, by - ay)
        n = max(1, round(L / 4.6))
        rz = math.atan2(by - ay, bx - ax)
        for i in range(n):
            u = (i + 0.5) / n
            hh = h + rr.uniform(-0.25, 0.25)
            x, y = ax + (bx - ax) * u, ay + (by - ay) * u
            lid(('kamien', 'k_dark', 'kamien')[i % 3], (x, y, hh / 2 - 0.45), (L / n + 0.05, t + rr.uniform(-0.1, 0.15), hh + 0.9), rz)
            lid('kamien2', (x, y, hh + 0.15), (L / n * 0.92, t + 0.35, 0.32), rz + rr.uniform(-0.04, 0.04))


def hedge(pts, h=2.6, w=2.0, seed=0):
    rr = random.Random(seed)
    for (ax, ay), (bx, by) in zip(pts[:-1], pts[1:]):
        L = math.hypot(bx - ax, by - ay)
        n = max(1, round(L / 5.2))
        rz = math.atan2(by - ay, bx - ax)
        for i in range(n):
            u = (i + 0.5) / n
            l = L / n / 2 + 0.3
            hh = h + rr.uniform(-0.3, 0.4)
            hull(('zywoplot', 'zywoplot2')[i % 2], [(sx * l * k, sy * w / 2 * k, z) for sx in (-1, 1) for sy in (-1, 1)
                                                    for k, z in ((0.9, -0.2), (1.0, hh * 0.55), (0.72, hh))],
                 mtx((ax + (bx - ax) * u, ay + (by - ay) * u, 0), (0, 0, rz)))


def lamp_post(x, y, h=7.0, rz=0.0):
    """Stone foot, a post and a lantern box on its top (nothing hangs)."""
    with place((x, y, 0), rz=rz):
        cyl('kamien', (0, 0, -0.2), 0.85, 0.9, 6, 0.65)
        cyl('belki', (0, 0, 0.5), 0.3, h - 0.5, 5, 0.24)
        boxr('belki', -0.5, 0.5, -0.5, 0.5, h - 0.05, h + 0.2)
        lantern((0, 0, h + 0.8), 1.05)


# ---------------------------------------------------------------- layout
LUPEK, SLIWKA, RDZA, GONT = (('lupek', 'lupek2', 'lupek3'), ('sliwka', 'sliwka2', 'sliwka3'), ('rdza', 'rdza2', 'rdza3'),
                             ('gont', 'gont2', 'gont3'))
DARN = ('trawa', 'trawa2', 'mech')
MILL = (-39.0, 33.0)
WHEELS = [(-39.0, 54.5, 10.5, 4.6), (-60.0, 54.0, 8.5, 4.0)]    # x, y, radius, width
LINDEN = (40.0, -12.0)
PAD = (5.0, -54.4)                                              # the wagon stop's flat 16 x 16


def road_x(y):
    """Middle of the game's village road (Data/Lands/millvale road 5) at model y."""
    pts = [(26.9, -72.1), (5.66, 5.66), (-12.0, 58.6), (-34.6, 126.6)]
    for (xa, ya), (xb, yb) in zip(pts[:-1], pts[1:]):
        if y <= yb:
            break
    return xa + (xb - xa) * (y - ya) / (yb - ya)


# ---------------------------------------------------------------- the trodden and paved ground: one sheet of earth with
# worn edges over the terrain, on it the stones; nothing of it lies in one plane with another
GREEN = (18.5, -15.0, 15.4)                                     # the paved round of the village green
WELL = (27.5, -31.0)
LAMPS = [(1.4, -20.6), (0.9, -4.4), (12.4, 8.6), (-10.6, 20.4)]
BOARD, BOARD_YAW = (2.4, -39.4, 0), 66.0
_G = json.load(open(os.path.join(HERE, 'grunt.json')))         # the game's ground under the model (tools/world_audit dump)


def gz(x, y):
    """The terrain's height there, 0 on the levelled ground."""
    u, v = (x - _G['x']) / _G['st'], (y - _G['y']) / _G['st']
    i, j = int(max(0, min(len(_G['rows'][0]) - 2, u))), int(max(0, min(len(_G['rows']) - 2, v)))
    q = [_G['rows'][j + b][i + a] or 0.0 for a, b in ((0, 0), (1, 0), (0, 1), (1, 1))]
    fu, fv = max(0, min(1, u - i)), max(0, min(1, v - j))
    return (q[0] * (1 - fu) + q[1] * fu) * (1 - fv) + (q[2] * (1 - fu) + q[3] * fu) * fv


def gtop(x, y):
    """The highest the ground gets within a stud and a half."""
    return max(gz(x + a, y + b) for a in (-1.5, 0, 1.5) for b in (-1.5, 0, 1.5))


STREET = [(road_x(y), y) for y in (-53, -46, -38, -28, -18, -8, 0, 8, 16, 24, 32, 39.4)]
# (points, half width, share of the stones that lie there)
WAYS = [
    ([(28, -26), (36, -27.5), (44, -29.6), (51.6, -30.4)], 2.4, 0.75),              # the green to the catslide cottage
    ([(48.2, -46), (47.4, -38), (46.4, -30)], 2.0, 0.6),                            # in by the side gate from the respawn
    ([(46, 0.5), (51, -1.0), (54.6, -1.5)], 2.3, 0.75),                             # the tables to the L-shaped cottage
    ([(42, 17), (45.4, 21.6), (47.0, 23.4)], 2.2, 0.75),                            # to the tall one
    ([(27.5, 17), (25.6, 21), (25.0, 24.2)], 2.2, 0.75),                            # to the round one
    ([(37.5, 17), (39.5, 26), (42.6, 33), (45.0, 38.4)], 2.2, 0.7),                 # behind the houses to the washing jetty
    ([(5, -9), (-4, -9.6), (-10.6, -9.6)], 3.4, 0.9),                               # to the baker's counter
    ([(-6, -14), (-8.6, -20)], 2.6, 0.8),                                           # to the oven's mouth
    ([(13, -31), (3, -33.6), (-8, -37.4), (-17.0, -39.4)], 2.3, 0.75),              # to the stone cottage
    ([(-2, 13), (-12, 14.6), (-24, 15.8)], 4.2, 0.95),                              # the mill's lane
    ([(-46, 12), (-46.6, 4), (-45.8, -8), (-43.4, -20), (-41.6, -28.6)], 1.9, 0.6),  # to the turf-roofed cottage
    ([(-54, 14), (-62, 9), (-68.6, 4)], 1.8, 0.4),                                   # out to the hay meadow
    ([(11, 19), (16.4, 22.2), (18.0, 25.6), (17.6, 29.6)], 1.7, 0.6),                    # into the orchard
]


def seg_dist(x, y, a, b_):
    vx, vy = b_[0] - a[0], b_[1] - a[1]
    t = max(0.0, min(1.0, ((x - a[0]) * vx + (y - a[1]) * vy) / (vx * vx + vy * vy)))
    return math.hypot(x - a[0] - vx * t, y - a[1] - vy * t)


def line_dist(x, y, pts):
    return min(seg_dist(x, y, a, b_) for a, b_ in zip(pts[:-1], pts[1:]))


def slab_dist(x, y, cx, cy, hx, hy, r):
    qx, qy = abs(x - cx) - hx + r, abs(y - cy) - hy + r
    return math.hypot(max(qx, 0), max(qy, 0)) + min(max(qx, qy), 0) - r


def zones(x, y):
    """(signed distance, share of stones) of each part of the trodden ground at (x, y)."""
    out = [(math.hypot(x - GREEN[0], y - GREEN[1]) - GREEN[2] - 1.0, 0.0),
           (math.hypot(x - WELL[0], y - WELL[1]) - 6.9, 0.0),
           (slab_dist(x, y, 35.0, 9.2, 13.4, 10.4, 5.0), 0.85),                      # the feast terrace
           (slab_dist(x, y, -40.0, 15.6, 18.6, 6.7, 4.0), 0.95),                    # the mill yard
           (line_dist(x, y, STREET) - 5.7, 1.0)]
    out += [(line_dist(x, y, p) - w, q) for p, w, q in WAYS]
    return out


def wob(x, y):
    return (math.sin(x * 0.53 + 1.3 * math.sin(y * 0.31)) + math.sin(y * 0.61 + 1.1 * math.sin(x * 0.27 + 2)) + 0.6 * math.sin((x + y) * 1.13)) / 2.6


def trod(x, y):
    """Under 0: the trodden ground, its edge worn uneven."""
    return min(d for d, _ in zones(x, y)) + 0.62 * wob(x, y)


def paving():
    # the sheet's outline: marching squares over `trod`, thinned, then triangles between its corners
    st, x0, y0, nx, ny = 1.5, -75.0, -61.5, 100, 74
    V = [[trod(x0 + i * st, y0 + j * st) for i in range(nx + 1)] for j in range(ny + 1)]
    link = {}
    for j in range(ny):
        for i in range(nx):
            c = [(i, j), (i + 1, j), (i + 1, j + 1), (i, j + 1)]
            v = [V[q[1]][q[0]] for q in c]
            cut = {}
            for k in range(4):
                a, b_ = k, (k + 1) % 4
                if (v[a] < 0) != (v[b_] < 0):
                    t = v[a] / (v[a] - v[b_])
                    key = tuple(sorted((c[a], c[b_])))
                    cut[k] = (key, (x0 + st * (c[a][0] + (c[b_][0] - c[a][0]) * t), y0 + st * (c[a][1] + (c[b_][1] - c[a][1]) * t)))
            # walk with the inside on the left: from the edge that leaves it to the next that enters it
            for k in cut:
                if v[k] < 0 <= v[(k + 1) % 4]:
                    m = next(q for q in ((k + 1) % 4, (k + 2) % 4, (k + 3) % 4) if q in cut and v[q] >= 0 > v[(q + 1) % 4])
                    link[cut[k][0]] = (cut[m][0], cut[k][1])
    rings = []
    while link:
        k0 = k = next(iter(link))
        ring = []
        while k in link:
            nxt, p = link.pop(k)
            ring.append(p)
            k = nxt
        if k == k0 and len(ring) > 8:
            rings.append(ring)

    def thin(P, tol):
        if len(P) < 3:
            return P
        a, b_ = P[0], P[-1]
        k, d = max(((i, seg_dist(*P[i], a, b_) if a != b_ else math.dist(P[i], a)) for i in range(1, len(P) - 1)), key=lambda q: q[1])
        return [a, b_] if d < tol else thin(P[:k + 1], tol)[:-1] + thin(P[k:], tol)
    rings = [thin(r_ + [r_[0]], 0.48)[:-1] for r_ in rings]
    pts, edges = [], []
    for r_ in rings:
        n0 = len(pts)
        pts += r_
        edges += [(n0 + i, n0 + (i + 1) % len(r_)) for i in range(len(r_))]
    rim = len(pts)
    for i in range(-18, 13):                                     # inner points only where the terrain is not level
        for j in range(-14, 11):
            x, y = i * 4.0, j * 4.0
            if trod(x, y) < -1.6 and abs(gtop(x, y)) > 0.12:
                pts.append((x, y))
    P, _, F, *_ = __import__('mathutils').geometry.delaunay_2d_cdt([Vector(p) for p in pts], edges, [], 0, 1e-4)

    def h(p):
        return gtop(p.x, p.y) + 0.1
    for f in F:
        c = sum((P[i] for i in f), Vector((0, 0))) / 3
        if trod(c.x, c.y) < 0.15:
            quad('sciezka', [(P[i].x, P[i].y, h(P[i])) for i in f], (0, 0, 1))
    for a, b_ in edges:
        (xa, ya), (xb, yb) = pts[a], pts[b_]
        za, zb = gtop(xa, ya) + 0.1, gtop(xb, yb) + 0.1
        quad('sciezka', [(xa, ya, za), (xb, yb, zb), (xb, yb, zb - 0.45), (xa, ya, za - 0.45)], (yb - ya, xa - xb, 0))

    def stone(m, poly, z=0.1):
        poly = [Vector(p) for p in poly]
        c = sum(poly, Vector((0, 0))) / len(poly)
        t = max(gtop(p.x, p.y) for p in poly + [c]) + 0.1 + z
        quad(m, [(p.x, p.y, t) for p in poly], (0, 0, 1))
    rr = random.Random(90)
    tone = ('bruk', 'bruk', 'bruk2', 'bruk3', 'bruk')
    # the round of the green: rings of wedges about a wheel of the village's sign (seven spokes)
    gx, gy, gr = GREEN

    def wedge(m, r0, r1, a0, a1, z=0.1, cx=gx, cy=gy):
        g0, g1 = 0.09 / max(r0, 0.6), 0.09 / r1
        stone(m, [(cx + q * math.cos(a), cy + q * math.sin(a)) for q, a in ((r0, a0 + g0), (r1, a0 + g1), (r1, a1 - g1), (r0, a1 - g0))], z)
    millstone(gx, gy)
    r0 = 3.9
    for q, (n, w, ms) in enumerate(((0, 0.9, ()), (20, 2.6, ('bruk', 'bruk2')), (26, 2.7, ('bruk2', 'bruk', 'bruk3')), (30, 2.7, ('bruk', 'bruk3', 'bruk')), (30, 1.7, ('bruk3', 'bruk')))):
        a = rr.uniform(0, 1)
        W = [rr.uniform(0.8, 1.2) for _ in range(n)]
        for k in range(n):                                       # (the first ring is the millstone's own)
            b_ = a + 2 * math.pi * W[k] / sum(W)
            near = min(math.hypot(gx + r_ * math.cos(c) - WELL[0], gy + r_ * math.sin(c) - WELL[1]) for r_ in (r0, r0 + w) for c in (a, (a + b_) / 2, b_)) < 6.45
            if not near and (q < 3 or rr.random() > (0.04 if q == 3 else 0.14)):                    # a stone gone here and there, worn ground
                wedge(ms[k % len(ms)] if rr.random() < 0.75 else rr.choice(tone), r0, r0 + w, a, b_)
            a = b_
        r0 += w + 0.12
    # its kerb, open to the street and the ways
    n = 34
    for k in range(n):
        a0, a1 = 2 * math.pi * k / n, 2 * math.pi * (k + 0.94) / n
        am = (a0 + a1) / 2
        x, y = gx + (gr + 0.5) * math.cos(am), gy + (gr + 0.5) * math.sin(am)
        if min(line_dist(x, y, STREET) - 6.6, min(line_dist(x, y, p) - w - 0.9 for p, w, _ in WAYS),
               math.hypot(x - WELL[0], y - WELL[1]) - 6.6, slab_dist(x, y, 35.0, 9.2, 13.4, 10.4, 5.0)) < 0:
            continue
        P4 = [(gx + q * math.cos(a), gy + q * math.sin(a)) for q, a in ((gr + 0.1, a0), (gr + 1.0, a0), (gr + 1.0, a1), (gr + 0.1, a1))]
        slab4('kraweznik', P4, 0.42 + rr.uniform(-0.04, 0.05))
    # the well's round: a kerbed ring of slabs a step high, two benches on its edge
    wx, wy = WELL
    for q, (n, r0, r1, z) in enumerate(((10, 2.0, 3.9, 0.42), (15, 4.05, 6.2, 0.1))):
        for k in range(n):
            a0, a1 = 2 * math.pi * (k + 0.02) / n, 2 * math.pi * (k + 0.98) / n
            if q:
                wedge(('bruk2', 'bruk', 'bruk3')[k % 3], r0, r1, a0, a1, z, wx, wy)
            else:
                slab4(('kamien2', 'kraweznik')[k % 2], [(wx + r_ * math.cos(a), wy + r_ * math.sin(a)) for r_, a in ((r0, a0), (r1, a0), (r1, a1), (r0, a1))], z)
    # flagstones of the street, the yard, the terrace and the ways: cells round jittered points
    st = 3.15
    seeds = {}
    for j in range(-20, 14):
        for i in range(-25, 19):
            seeds[i, j] = Vector(((i + (j % 2) * 0.5 + rr.uniform(-0.27, 0.27)) * st, (j + rr.uniform(-0.27, 0.27)) * st * 0.92))
    for (i, j), p in seeds.items():
        if math.hypot(p.x - gx, p.y - gy) < gr + 1.6 or math.hypot(p.x - wx, p.y - wy) < 7.3:
            continue
        z = [(d, q) for d, q in zones(p.x, p.y) if q and d < -0.75]
        if not z:
            continue
        d, q = min(z)
        q = max(k for e, k in z)
        if min(e for e, _ in z) > -2.0:
            q *= 0.8                                             # thinner towards the edges
        if p.y < -46:
            q *= 0.55
        if rr.random() > q:
            continue
        cell = [Vector((p.x + a, p.y + b_)) for a, b_ in ((-2, -2), (2, -2), (2, 2), (-2, 2))]
        for di in (-2, -1, 0, 1, 2):
            for dj in (-2, -1, 0, 1, 2):
                o = seeds.get((i + di, j + dj))
                if o is None or not (di or dj):
                    continue
                nrm = (o - p).normalized()
                lim = (o - p).length / 2 - 0.1
                new = []
                for a, b_ in zip(cell, cell[1:] + cell[:1]):
                    da, db = (a - p).dot(nrm) - lim, (b_ - p).dot(nrm) - lim
                    if da <= 0:
                        new.append(a)
                    if (da < 0) != (db < 0) and da != db:
                        new.append(a.lerp(b_, da / (da - db)))
                cell = new
        out = []
        for a in cell:                                           # corners closer than half a stud are one
            if not out or (a - out[-1]).length > 0.95:
                out.append(a)
        if len(out) > 3 and (out[0] - out[-1]).length < 0.95:
            out.pop()
        if len(out) >= 3 and all(math.hypot(a.x - gx, a.y - gy) > gr + 1.1 and math.hypot(a.x - wx, a.y - wy) > 6.4 for a in out) \
                and max(trod(a.x, a.y) for a in out) < 0.1:
            stone(rr.choice(tone), out)
    for a, r_ in ((-1.4, 6.6), (-0.3, 6.6)):                   # the benches look at the well
        with place((wx + r_ * math.cos(a), wy + r_ * math.sin(a), 0), rz=a + math.pi / 2):
            bench(4.6)


def millstone(gx, gy):
    """The green's low middle, two steps one walks over: a ring of dressed slabs with ears of wheat, in it the village's first
    millstone in its iron hoop, dressed in seven harps of furrows, the iron rynd with three arms in its eye."""
    n, R0, R1, z0, z1 = 21, 3.3, 4.85, 0.3, 0.42              # low: the village road runs over its edge

    def ring(r_, k, z, m_=n):
        a = 2 * math.pi * k / m_
        return (gx + r_ * math.cos(a), gy + r_ * math.sin(a), z)
    for k in range(14):
        g = 0.02
        slab4(('kraweznik', 'bruk3')[k % 2], [ring(q, k + e, 0, 14)[:2] for q, e in ((R0 - 0.1, g), (R1, g), (R1, 1 - g), (R0 - 0.1, 1 - g))], z0)
        if k % 2:
            a = 2 * math.pi * (k + 0.5) / 14
            wheat_ear(ring(R0 + 0.12, k + 0.5, z0 + 0.03, 14), (math.cos(a), math.sin(a), 0), (0, 0, 1), 1.25, 0.42)
    for k in range(n):
        a = 2 * math.pi * (k + 0.5) / n
        o_ = (math.cos(a), math.sin(a), 0)
        quad('metal', [ring(R0, k, -0.1), ring(R0, k + 1, -0.1), ring(R0, k + 1, z1 - 0.06), ring(R0, k, z1 - 0.06)], o_)
        quad('metal', [ring(R0, k, z1 - 0.06), ring(R0, k + 1, z1 - 0.06), ring(R0 - 0.2, k + 1, z1), ring(R0 - 0.2, k, z1)], (0, 0, 1))
        quad('kamien2', [ring(R0 - 0.2, k, z1), ring(R0 - 0.2, k + 1, z1), ring(0.9, k + 1, z1), ring(0.9, k, z1)], (0, 0, 1))
    quad('wnetrze', [ring(0.9, k, z1 - 0.05) for k in range(n)], (0, 0, 1))
    for h in range(7):
        a = 2 * math.pi * h / 7
        d, e = Vector((math.cos(a), math.sin(a), 0)), Vector((-math.sin(a), math.cos(a), 0))
        for j, (r_, off) in enumerate(((1.0, 0.0), (1.55, 0.62), (2.15, 1.2))):     # each harp: one long furrow, two shorter beside it
            far = math.sqrt((R0 - 0.3) ** 2 - off ** 2)
            c = Vector((gx, gy, z1 + 0.04)) + e * off
            quad('k_dark', [c + d * r_ - e * 0.07, c + d * far - e * 0.11, c + d * far + e * 0.11, c + d * r_ + e * 0.07], (0, 0, 1))
    for k in range(3):
        a = 2 * math.pi * k / 3 + 0.4
        with place((gx, gy, z1), rz=a):
            lid('metal', (0.55, 0, 0.02), (1.1, 0.34, 0.16))
    cyl('metal', (gx, gy, z1 - 0.04), 0.42, 0.24, 7, 0.34)


def slab4(m, P4, z):
    """A dressed slab with its sides, sunk into the ground."""
    b0 = max(gtop(*p) for p in P4)
    quad(m, [(x, y, b0 + z) for x, y in P4], (0, 0, 1))
    c = sum((Vector(p) for p in P4), Vector((0, 0))) / 4
    for a, b_ in zip(P4, P4[1:] + P4[:1]):
        mid = (Vector(a) + Vector(b_)) / 2 - c
        quad(m, [(*a, b0 + z), (*b_, b0 + z), (*b_, b0 - 0.2), (*a, b0 - 0.2)], (mid.x, mid.y, 0))


def bench(L=4.6, back=False, m='deski'):
    """A plank on two stones (local: along x, looking to +y)."""
    lid(m, (0, 0, 1.72), (L, 1.25, 0.26))
    for sx in (-1, 1):
        lid('kamien', (sx * L * 0.34, 0, 0.8), (0.75, 1.0, 1.6))
    if back:
        lid(m, (0, -0.62, 2.95), (L, 0.18, 0.9), 0)
        for sx in (-1, 1):
            lid('belki', (sx * L * 0.42, -0.72, 1.75), (0.26, 0.2, 3.5))


# ---------------------------------------------------------------- the watermill
def mill():
    global G
    G = 'mlyn'
    W, D = 22.0, 21.0
    z1, z2, z3, zr = 13.0, 23.0, 33.0, 52.0
    j1, j2 = 0.9, 1.8
    with place((MILL[0], MILL[1], 0)), bent([(0, 0, 0, 1.03), (z1, 0, 0, 1.0), (z2, 0.55, -0.1, 1.0), (z3, -0.35, 0.35, 1.02),
                                             (zr, 1.3, 0.5, 1.0), (zr + 9, 1.9, 0.6, 1.0)]):
        boxr('kamien', -W / 2, W / 2, -D / 2, D / 2, -1.5, z1)
        quoins(W, D, 0, z1)
        for n, L, s in (('f', W, 1), ('b', W, 2), ('l', D, 3), ('r', D, 4)):
            with side(W, D, n):
                ashlar(L - 4, 0.6, z1 - 0.4, s, 16, skip={'f': (-6.8, 0.2, 5.0, 7.5), 'r': (-4.5, 3.0), 'b': (-6.0, 6.0), 'l': ()}[n])
        boxr('tynk', -W / 2 - j1, W / 2 + j1, -D / 2 - j1, D / 2 + j1, z1 + 0.7, z2)
        boxr('belki', -W / 2 - j1 - 0.3, W / 2 + j1 + 0.3, -D / 2 - j1 - 0.3, D / 2 + j1 + 0.3, z1, z1 + 0.75)
        boxr('tynk', -W / 2 - j2, W / 2 + j2, -D / 2 - j2, D / 2 + j2, z2 + 0.7, z3)
        boxr('belki', -W / 2 - j2 - 0.3, W / 2 + j2 + 0.3, -D / 2 - j2 - 0.3, D / 2 + j2 + 0.3, z2, z2 + 0.75)
        for sy in (-1, 1):                                            # joist ends
            for k in range(5):
                x = -W / 2 + 1.4 + k * (W - 2.8) / 4
                hull('belki', [(x + dx, sy * (D / 2 + y), z) for dx in (-0.3, 0.3) for y, z in ((0, z1 - 1.4), (0, z1), (1.0, z1))])
        for sx in (-1, 1):
            for k in range(4):
                y = -D / 2 + 1.4 + k * (D - 2.8) / 3
                hull('belki', [(sx * (W / 2 + x), y + dy, z) for dy in (-0.3, 0.3) for x, z in ((0, z1 - 1.4), (0, z1), (1.0, z1))])
        # stone storey: the big door to the yard, small windows
        with side(W, D, 'f'):
            door(5.0, 4.6, 0.6, 8.2, canopy='lupek', lamp=-1)
            win(-6.8, 2.0, 5.2, 8.6, 'd')
            win(0.2, 1.8, 5.4, 8.6, 'd')
        with side(W, D, 'r'):
            win(-4.5, 2.2, 5.0, 8.6, 'd')
            win(3.0, 2.2, 5.0, 8.6, 'd')
        with side(W, D, 'b'):
            win(6.0, 2.0, 7.4, 10.6, 'd')
            win(-6.0, 2.0, 7.4, 10.6, 'd')
        # first timber storey
        a, b_ = z1 + 0.7, z2
        with side(W, D, 'f', j1):
            posts(W + 2 * j1, a, b_, (-8.4, -4.1, 0.3, 4.3, 8.4), [(-11.2, -8.8), (11.2, 8.8)])
            win(-6.2, 2.2, a + 2.6, a + 6.6, sh='okiennice', fl=True)
            win(6.3, 2.2, a + 2.6, a + 6.6, sh='okiennice', fl=True)
        with side(W, D, 'b', j1):
            posts(W + 2 * j1, a, b_, (-8.0, -3.6, 3.6, 8.0), [(-11.2, -8.4), (11.2, 8.4)])
            door(0, 3.2, a + 0.4, a + 7.0, lamp=1, step=False)
            win(-5.8, 2.2, a + 2.8, a + 6.6)
            win(5.8, 2.2, a + 2.8, a + 6.6)
        with side(W, D, 'r', j1):
            posts(D + 2 * j1, a, b_, (-7.6, -3.0, 1.6, 6.4), [(-10.8, -8.0), (10.8, 6.8), (-0.8, 1.2)])
            win(-5.2, 2.4, a + 2.6, a + 6.6, sh='okiennice', fl=True)
            win(4.0, 2.4, a + 2.6, a + 6.6, sh='okiennice', fl=True)
        with side(W, D, 'l', j1):
            posts(D + 2 * j1, a, b_, (-6.0, 0, 6.0), [(-10.8, -6.4), (10.8, 6.4)])
        # second timber storey
        a, b_ = z2 + 0.7, z3
        with side(W, D, 'f', j2):
            posts(W + 2 * j2, a, b_, (-8.6, 1.4, 4.4, 9.0), [(12.0, 9.4), (1.8, 4.0)])
            win(6.7, 2.4, a + 2.6, a + 6.6, 'd')
        with side(W, D, 'b', j2):
            posts(W + 2 * j2, a, b_, (-8.4, -3.8, 0, 3.8, 8.4), [(-12.0, -8.8), (12.0, 8.8)])
            for x in (-6.1, 6.1):
                win(x, 2.4, a + 2.6, a + 6.6, 'd', sh='okiennice')
            win(-1.9, 1.7, a + 2.6, a + 6.6, 'd')
            win(1.9, 1.7, a + 2.6, a + 6.6, 'd')
        with side(W, D, 'r', j2):
            posts(D + 2 * j2, a, b_, (-7.4, -2.4, 2.4, 7.4), [(-11.6, -7.8), (11.6, 7.8)])
            win(-4.9, 2.4, a + 2.6, a + 6.6, 'd', sh='okiennice')
            win(0, 2.2, a + 2.6, a + 6.6, 'd')
            win(4.9, 2.4, a + 2.6, a + 6.6, 'd', sh='okiennice')
        with side(W, D, 'l', j2):
            posts(D + 2 * j2, a, b_, (-7.4, -2.4, 2.4, 7.4), [(-11.6, -7.8), (11.6, 7.8)])
            win(-4.9, 2.4, a + 2.6, a + 6.6, 'd', sh='okiennice')
            win(4.9, 2.4, a + 2.6, a + 6.6, 'd', sh='okiennice')
        # the roof, its gables with an attic floor, dormers
        G = 'mlyn_dach'
        E = D / 2 + j2
        roof(-W / 2 - j2, W / 2 + j2, (-E, z3), (0, zr), (E, z3), LUPEK, rows=6, segs=6, sag=1.7, gov=1.6, ov=2.0, seed=5, gable='tynk_o', th=0.8)
        for n in ('l', 'r'):
            with side(W + 2 * j2, D + 2 * j2, n):
                fbox('belki', -E, E, -0.35, 0, z3 - 0.3, z3 + 0.5)
                for x, t in ((-6.4, 4.6), (-3.2, 8.6), (3.2, 8.6), (6.4, 4.6)):
                    fbox('belki', x - 0.3, x + 0.3, -0.28, 0, z3 + 0.5, z3 + t)
                win(0, 2.6, z3 + 2.6, z3 + 6.8, 'd', sh='okiennice2')
                win(0, 1.4, z3 + 10.0, z3 + 12.4, 'd')
        for x in (3.9, 9.6):
            dormer(x, -E + 1.6, z3 + 2.4, 4.0, 4.6, 6.0, LUPEK, seed=int(x * 3))
        with place((0, 0, 0), rz=math.pi):
            for x in (-7.4, 0.0, 7.4):
                dormer(x, -E + 1.6, z3 + 2.4, 4.0, 4.6, 6.0, LUPEK, seed=int(x * 5 + 40))
        # the sack hoist: a closed boarded house under its own roof, on two big brackets, a double rope to the cart
        hx, hy = -4.0, -E - 2.6
        boxr('deski', hx - 2.6, hx + 2.6, hy - 2.4, -E, z2 + 3.2, z3 + 1.8)
        for k in range(4):
            x = hx - 2.0 + k * 1.33
            fbox('deski2', x - 0.1, x + 0.1, hy - 2.55, hy - 2.4, z2 + 3.4, z3 + 1.6)
        with place((hx, hy - 2.4, 0)):
            win(0, 1.8, z2 + 6.6, z2 + 9.4, 'd')
            fbox('belki', -2.8, 2.8, -0.3, 0, z2 + 3.0, z2 + 3.7)
        for sx in (-1, 1):
            hull('belki', [(hx + sx * 2.2 + dx, y, z) for dx in (-0.3, 0.3) for y, z in ((-E, z2 - 1.8), (-E, z2 - 0.4), (hy - 1.9, z2 + 3.2), (hy - 0.6, z2 + 3.2))])
        with place((hx, (hy - 2.4 - E + 3) / 2, 0), rz=math.pi / 2):
            dd = (-E + 3 - hy + 2.4) / 2
            roof(-dd, dd, (-2.6, z3 + 1.8), (0, z3 + 5.8), (2.6, z3 + 1.8), RDZA, rows=3, segs=2, sag=0.2, gov=0.9, ov=0.9, seed=8, gable='deski')
        for dx in (-0.35, 0.35):
            boxr('lina', hx + dx - 0.09, hx + dx + 0.09, hy - 0.8, hy - 0.62, 4.9, z2 + 3.2)
        # the gallery over the wheel
        G = 'mlyn'
        y0, y1 = D / 2 + 0.9, D / 2 + 4.2
        boxr('deski', -W / 2 + 0.5, W / 2 - 0.5, y0, y1, z1 + 0.35, z1 + 0.8)
        for k in range(5):
            x = -W / 2 + 0.9 + k * (W - 1.8) / 4
            boxr('belki', x - 0.18, x + 0.18, y1 - 0.4, y1, z1 + 0.8, z1 + 3.8)
            hull('belki', [(x + dx, y, z) for dx in (-0.22, 0.22) for y, z in ((D / 2, z1 - 3.4), (D / 2, z1 - 2.4), (y1 - 0.3, z1 + 0.35), (y1 - 1.3, z1 + 0.35))])
        boxr('belki', -W / 2 + 0.5, W / 2 - 0.5, y1 - 0.42, y1 + 0.02, z1 + 3.8, z1 + 4.15)
        for k in range(4):
            fl = -W / 2 + 3.2 + k * 5.2
            blob(('kwiat2', 'lisc', 'kwiat3', 'lisc')[k], (fl, y1 + 0.1, z1 + 1.2), (1.2, 0.5, 0.6), k, 8)
        G = 'mlyn_dach'
        chimney(-7.6, 4.6, z3 + 4, zr + 2.6, 2.8, lean=-0.4)
        # weather vane: a fish on a rod
        cyl('metal', (10.4, 0, zr - 1.4), 0.14, 5.0, 5)
        hull('metal', [(8.6, 0.1, zr + 3.9), (10.4, 0.1, zr + 4.6), (10.4, 0.1, zr + 3.2), (11.7, 0.1, zr + 3.9), (10.4, -0.1, zr + 3.9)])
        hull('metal', [(8.8, 0.08, zr + 3.9), (7.8, 0.08, zr + 4.5), (7.8, 0.08, zr + 3.3), (8.4, -0.08, zr + 3.9)])
    # the lower wing over the second wheel
    G = 'mlyn_skrzydlo'
    W2, D2 = 18.0, 17.0
    with place((-58.5, 34.5, 0)), bent([(0, 0, 0, 1.02), (8, 0, 0, 1.0), (17, 0.4, 0.2, 1.02), (31, -0.6, 0.2, 1.0)]):
        boxr('kamien', -W2 / 2, W2 / 2, -D2 / 2, D2 / 2, -1.5, 8)
        quoins(W2, D2, 0, 8)
        boxr('tynk_o', -W2 / 2 - 0.6, W2 / 2, -D2 / 2 - 0.6, D2 / 2 + 0.6, 8.6, 17)
        boxr('belki', -W2 / 2 - 0.9, W2 / 2, -D2 / 2 - 0.9, D2 / 2 + 0.9, 8, 8.7)
        for n, L, s in (('f', W2, 21), ('b', W2, 22), ('l', D2, 23)):
            with side(W2, D2, n):
                ashlar(L - 4, 0.6, 7.6, s, 7, skip=(-2.6, 3.6))
                win(-2.6, 2.0, 3.2, 6.2, 'd')
                if n != 'f':
                    win(3.6, 2.0, 3.2, 6.2, 'd')
        with side(W2, D2, 'f'):
            door(3.6, 3.2, 0.5, 6.6, 'drzwi2', lamp=-1)
        for n, L in (('f', W2 + 1.2), ('b', W2 + 1.2), ('l', D2 + 1.2)):
            with side(W2, D2, n, 0.6):
                posts(L, 8.7, 17, (-5.4, -1.4, 1.4, 5.4), [(-L / 2 + 0.6, -5.8), (L / 2 - 0.6, 5.8)])
                win(-3.4, 2.2, 11.0, 14.6, fl=n == 'f', sh=None)
                win(3.4, 2.2, 11.0, 14.6, fl=n == 'f', sh=None)
        e = D2 / 2 + 0.6
        roof(-W2 / 2 - 0.6, W2 / 2 + 2, (-e, 17), (0, 30), (e, 17), SLIWKA, rows=4, segs=4, sag=1.2, ov=1.8, seed=9, gable='tynk_o', ends=(True, False))
        with side(W2 + 1.2, D2 + 1.2, 'l'):
            win(0, 2.2, 20.0, 23.4, 'd')
            fbox('belki', -e, e, -0.32, 0, 16.8, 17.5)
        dormer(-2.0, -e + 1.4, 18.6, 3.8, 4.0, 5.0, SLIWKA, wall='tynk_o', seed=13)


def wheel(i):
    """Undershot wheel, axle along Y through the object's origin (it turns there)."""
    global G
    G = 'kolo_%d' % (i + 1)
    x, y, r, w = WHEELS[i]
    z = WATER + r - 1.7
    n, spokes = (16, 9) if i == 0 else (14, 7)
    with place((x, y, z)):
        for s in (-1, 1):
            ys = s * (w / 2 - 0.25)
            for k in range(n):
                a0, a1 = 2 * math.pi * k / n, 2 * math.pi * (k + 1) / n
                P = {(e, d, f): ((r - d) * math.cos(a), ys + f * 0.22, (r - d) * math.sin(a)) for e, a in ((0, a0), (1, a1))
                     for d in (0.5, 1.7) for f in (-1, 1)}
                am, m = (a0 + a1) / 2, 'drewno' if k % 2 else 'belki'
                for f in (-1, 1):
                    quad(m, [P[0, 0.5, f], P[1, 0.5, f], P[1, 1.7, f], P[0, 1.7, f]], (0, f, 0))
                for d, q in ((0.5, 1), (1.7, -1)):
                    quad(m, [P[0, d, -1], P[1, d, -1], P[1, d, 1], P[0, d, 1]], (q * math.cos(am), 0, q * math.sin(am)))
            for k in range(spokes):
                a = 2 * math.pi * (k + 0.25) / spokes
                tube('drewno', (0.6 * math.cos(a), ys, 0.6 * math.sin(a)), ((r - 1.5) * math.cos(a), ys, (r - 1.5) * math.sin(a)), 0.34, 0.42)
        for k in range(n):
            a = 2 * math.pi * (k + 0.5) / n
            with place(((r - 0.95) * math.cos(a), 0, (r - 0.95) * math.sin(a)), ry=-a):   # a paddle: its ends are in the rims
                for z_, o_ in ((0.11, 1), (-0.11, -1)):
                    quad('mokry' if k % 3 == 0 else 'deski2', [(-0.95, -w / 2, z_), (0.95, -w / 2, z_), (0.95, w / 2, z_), (-0.95, w / 2, z_)], (0, 0, o_))
                quad('mokry' if k % 3 == 0 else 'deski2', [(0.95, -w / 2, -0.11), (0.95, w / 2, -0.11), (0.95, w / 2, 0.11), (0.95, -w / 2, 0.11)], (1, 0, 0))
        cyl('belki', (0, w / 2 + 0.6, 0), 1.25, w + 1.2, 8, None, (math.pi / 2, 0, 0))
        cyl('metal', (0, w / 2 + 0.2, 0), 1.4, 0.35, 8, None, (math.pi / 2, 0, 0))
        cyl('metal', (0, -w / 2 + 0.15, 0), 1.4, 0.35, 8, None, (math.pi / 2, 0, 0))


def mill_race():
    global G
    G = 'mlynowka'
    # the quay under the mill, wet foot
    for x, sx in ((-70.0, -1), (-25.0, 1)):
        quad('k_dark', [(x, 41, -6.8), (x, 48.6, -6.8), (x, 48.6, 0.12), (x, 41, 0.12)], (sx, 0, 0))
    with place((0, 48.6, 0), rz=math.pi):
        ds = [0.0] + [(k % 3) * 0.18 for k in range(9)] + [0.0]
        for k in range(9):
            x0, d = 25.0 + k * 5.0, ds[k + 1]
            m = 'kamien' if k % 2 else 'k_dark'
            quad(m, [(x0, -d, -6.8), (x0 + 5, -d, -6.8), (x0 + 5, -d, 0.1), (x0, -d, 0.1)], (0, -1, 0))
            for x, e, o_ in ((x0, ds[k], -1), (x0 + 5, ds[k + 2], 1)):       # the side of a panel that stands out
                if d > e:
                    quad(m, [(x, -d, -6.8), (x, -e, -6.8), (x, -e, 0.1), (x, -d, 0.1)], (o_, 0, 0))
            boxr('kamien2', x0 + 0.1, x0 + 4.9, -0.6, 0.3, -0.1, 0.4)
        fbox('mokry', 24.8, 70.2, -0.75, 0, -7.2, WATER + 0.6)
    quad('kamien2', [(-70, 41, 0.12), (-25, 41, 0.12), (-25, 48.7, 0.12), (-70, 48.7, 0.12)], (0, 0, 1))
    # axles and their inner bearings on the quay, the outer ones on the race wall
    for x, y, r, w in WHEELS:
        z = WATER + r - 1.7
        cyl('belki', (x, 60.6, z), 0.62, 60.6 - 43.0, 7, None, (math.pi / 2, 0, 0))
        for yy in (47.6, 60.2):
            hull('kamien', [(x + sx * a, yy + sy * b_, zz) for sx in (-1, 1) for sy in (-1, 1)
                            for a, b_, zz in ((1.9, 0.9, -5.0 if yy > 50 else 0), (1.0, 0.7, z - 0.4))])
            box('drewno', (x, yy, z), (2.4, 1.3, 1.6))
    # the race wall in the river: low, the water runs free past it
    boxr('mokry', -70.0, -25.0, 59.2, 61.4, -8.6, WATER + 0.35)
    for k in range(9):
        h = 1.0 + (k % 3) * 0.16
        lid('kamien' if k % 2 else 'k_dark', (-67.5 + k * 5.0, 60.3, WATER + 0.3 + h / 2), (4.9, 1.9, h))
    # the sluice: a gate house of three boards with toothed racks, a plank walk, a small roof
    sx = -70.5
    for y in (49.6, 53.0, 56.4, 59.8):
        boxr('belki', sx - 0.45, sx + 0.45, y - 0.4, y + 0.4, -8.0, 4.6)
    for k, (y, lift) in enumerate(((51.3, 1.6), (54.7, 2.6), (58.1, 0.6))):
        boxr('deski2', sx - 0.16, sx + 0.16, y - 1.35, y + 1.35, -7.4 + lift, WATER + 0.7 + lift)
        boxr('stare', sx - 0.12, sx + 0.12, y - 0.22, y + 0.22, WATER + 0.7 + lift, 2.6)
        cyl('metal', (sx + 0.35, y, 2.2), 0.75, 0.25, 8, None, (0, math.pi / 2, 0))
    boxr('deski', sx - 2.6, sx - 0.5, 48.6, 61.0, 0.2, 0.55)
    boxr('belki', sx - 2.7, sx - 2.4, 48.6, 61.0, 3.0, 3.3)
    for y in (49.0, 54.7, 60.6):
        boxr('belki', sx - 2.75, sx - 2.35, y - 0.2, y + 0.2, -6.0 if y > 50 else 0, 3.1)
    with place((sx - 1.0, 54.7, 0), rz=math.pi / 2):
        roof(-5.6, 5.6, (-1.9, 4.6), (0, 7.4), (1.9, 4.6), GONT, rows=2, segs=3, sag=0.35, gov=0.8, ov=0.8, seed=31, gable='deski', th=0.4)
        boxr('belki', -5.6, 5.6, -1.95, -1.6, 4.3, 4.7)
        boxr('belki', -5.6, 5.6, 0.6, 1.0, 4.3, 4.7)
    for y in (49.0, 60.6):
        boxr('belki', sx - 2.95, sx - 2.55, y - 0.2, y + 0.2, 3.0, 4.6)
    lantern((sx - 1.5, 48.2, 1.3), 0.9)
    for x in (-48.6, -25.8):
        boxr('belki', x - 0.25, x + 0.25, 47.2, 47.7, 0.0, 5.76)
        lantern((x, 47.45, 6.3), 1.0)
    # foam where the paddles leave the water, mossy stones at the quay's foot
    rr = random.Random(4)
    for x, y, r, w in WHEELS:
        for k in range(9):
            px, py = x + r * 0.35 + rr.uniform(0, r * 0.9), y + rr.uniform(-w / 2, w / 2)
            blob('piana', (px, py, WATER + 0.05), (rr.uniform(0.6, 1.3), rr.uniform(0.4, 0.7), 0.22), k, 5)
    for k in range(8):
        rock('mokry' if k % 2 else 'k_dark', (-24.6 + rr.uniform(-0.6, 1.6), 44.5 + k * 0.9, -2.6 - k * 0.45), (1.5, 1.2, 1.1), 40 + k, 9)
    for k in range(5):
        rock('mokry', (-74 + rr.uniform(-1, 1), 45 + k * 1.6, -3.1 - k * 0.6), (1.6, 1.4, 1.3), 60 + k, 9)
    # millstones leaning on the yard wall
    for x, y, a in ((-26.6, 25.0, 0.25), (-26.0, 28.6, 0.3)):
        cyl('kamien2', (x, y, 1.9), 2.0, 0.7, 12, None, (0, math.pi / 2 - a, 0))
        cyl('wnetrze', (x + 0.62, y, 2.12), 0.4, 0.2, 6, None, (0, math.pi / 2 - a, 0))


# ---------------------------------------------------------------- cottages
def cottage_catslide():
    """C1: broad, low, the back roof sweeping almost to the ground, one eyebrow dormer."""
    W, D = 16.0, 11.0
    with place((58.0, -31.5, 0), rz=math.radians(-112)), bent([(0, 0, 0, 1), (9.3, 0.3, 0, 1.02), (21, -0.9, 0.3, 1)]):
        boxr('kamien', -W / 2 - 0.3, W / 2 + 0.3, -D / 2 - 0.3, D / 2 + 3.3, -0.6, 1.0)
        boxr('tynk_o', -W / 2, W / 2, -D / 2, D / 2 + 3, 1.0, 4.6)
        boxr('tynk_o', -W / 2, W / 2, -D / 2, D / 2 - 4.5, 4.6, 8.0)
        with side(W, D, 'f'):
            posts(W, 1.0, 8.0, (-5.4, -1.0, 3.2, 6.2 - 0.2), [(-7.6, -5.8), (7.6, 6.4)])
            door(1.0, 3.2, 1.0, 6.5, 'drzwi2')
            win(-3.3, 2.6, 3.3, 6.4, sh='okiennice2', fl=True)
            win(4.7, 1.8, 3.3, 6.4, fl=True)
        for n in ('l', 'r'):
            with side(W, D, n):
                posts(D - 0.2, 1.0, 4.9, (-1.8, 1.8), t=0.45)
                win(0, 2.2, 5.6, 8.6, 'd')
        roof(-W / 2, W / 2, (-D / 2, 8.0), (-0.6, 20.0), (D / 2 + 3, 4.4), SLIWKA, rows=5, segs=4, sag=1.3, ov=1.7, seed=3, gable='tynk_o')
        for n in ('l', 'r'):
            with side(W, D, n, 0.05):
                win(0 if n == 'l' else 0.2, 1.6, 12.0, 14.6, 'd')
        dormer(3.4, -D / 2 + 0.7, 9.4, 3.8, 3.6, 4.6, SLIWKA, wall='tynk_o', seed=6)
        chimney(-5.0, 1.6, 8, 22.4, 2.4, lean=0.4)


def cottage_l():
    """C2: L-shaped, two storeys, a low wing with the workshop window reaching to the green."""
    W, D = 17.0, 10.0
    with place((60.5, -3.0, 0), rz=math.radians(-88)), bent([(0, 0, 0, 1), (9, 0, 0, 1), (16, -0.5, -0.3, 1.02), (29, 0.5, 0.2, 1)]):
        boxr('kamien', -W / 2, W / 2, -D / 2, D / 2, -0.6, 9.0)
        quoins(W, D, 0, 9.0)
        with side(W, D, 'f'):
            ashlar(W - 4, 0.6, 8.2, 41, 8, skip=(-6.0, -1.6))
            door(-1.6, 3.0, 0.7, 6.8, 'drzwi', canopy='lupek', lamp=-1)
            win(-6.0, 2.2, 3.4, 6.6, 'd', fl=True)
        with side(W, D, 'r'):
            ashlar(D - 4, 0.6, 8.2, 42, 5)
            win(0, 2.4, 3.4, 6.6, 'd')
        with side(W, D, 'l'):
            ashlar(D - 4, 0.6, 8.2, 43, 5)
            win(0, 2.4, 3.4, 6.6, 'd')
        boxr('belki', -W / 2 - 0.9, W / 2 + 0.9, -D / 2 - 0.9, D / 2 + 0.9, 9.0, 9.6)
        boxr('tynk_z', -W / 2 - 0.6, W / 2 + 0.6, -D / 2 - 0.6, D / 2 + 0.6, 9.6, 16.0)
        with side(W, D, 'f', 0.6):
            posts(W + 1.2, 9.6, 16.0, (-7.0, -3.4, -0.6, 3.0, 6.8), [(-9.0, -7.4), (9.0, 7.2), (-0.2, 2.6)])
            win(-5.2, 2.2, 11.2, 14.4, sh=None, fl=True)
            win(4.9, 2.2, 11.2, 14.4)
        for n in ('l', 'r'):
            with side(W, D, n, 0.6):
                posts(D + 1.2, 9.6, 16.0, (-2.0, 2.0), [(-5.3, -2.4), (5.3, 2.4)])
                win(0, 2.4, 11.2, 14.4, sh='okiennice3')
        e = D / 2 + 0.6
        roof(-W / 2 - 0.6, W / 2 + 0.6, (-e, 16), (0, 27.5), (e, 16), LUPEK, rows=4, segs=4, sag=1.3, ov=1.6, seed=12, gable='tynk_z')
        for n in ('l', 'r'):
            with side(W + 1.2, D + 1.2, n, 0.05):
                win(0, 1.8, 18.6, 21.6, 'd')
        # the wing
        x0, x1, y0 = 2.6, 9.4, -D / 2 - 7.0
        boxr('kamien', x0 - 0.2, x1 + 0.2, y0 - 0.2, -D / 2, -0.6, 1.2)
        boxr('deski', x0, x1, y0, -D / 2, 1.2, 7.2)
        with place(((x0 + x1) / 2, y0, 0)):
            posts(x1 - x0, 1.2, 7.2, ())
            win(0, 3.6, 2.8, 6.2, sh=None, fl=True)
        with place((x0, (y0 - D / 2) / 2, 0), rz=-math.pi / 2):
            win(0, 2.0, 2.8, 6.0)
        with place((x1, (y0 - D / 2) / 2, 0), rz=math.pi / 2):
            win(0, 2.0, 2.8, 6.0)
        with place(((x0 + x1) / 2, (y0 - D / 2 + 1.5) / 2, 0), rz=math.pi / 2):
            h = (-D / 2 + 1.5 - y0) / 2
            roof(-h, h, (-3.4, 7.2), (0, 13.2), (3.4, 7.2), LUPEK, rows=4, segs=3, sag=0.5, ov=1.2, seed=14, gable='tynk_z', ends=(True, False))
        chimney(-5.6, 1.8, 16, 30.0, 2.3, lean=-0.4)


def cottage_tall():
    """C3: narrow, three storeys, each jettied further, the gable to the green, leaning."""
    W, D = 10.5, 10.5
    with place((52.0, 25.5, 0), rz=math.radians(-48)), bent([(0, 0, 0, 1), (7.5, 0, 0, 1), (15, 0.8, -0.2, 1.02), (22.5, 0.3, -0.7, 1.04),
                                                            (38, 1.9, -0.3, 1.0)]):
        boxr('kamien', -W / 2, W / 2, -D / 2, D / 2, -0.6, 7.5)
        quoins(W, D, 0, 7.5)
        with side(W, D, 'f'):
            door(-2.0, 3.0, 0.7, 6.4, 'drzwi', lamp=1)
            win(2.9, 1.6, 3.2, 6.0, 'd')
        for n in ('l', 'r', 'b'):
            with side(W, D, n):
                ashlar(W - 4, 0.6, 7, 51, 5)
                win(0, 2.2, 3.2, 6.0, 'd')
        for k, (za, zb, j, m) in enumerate(((7.5, 15.0, 0.7, 'tynk_r'), (15.0, 22.5, 1.4, 'tynk'))):
            boxr('belki', -W / 2 - j - 0.3, W / 2 + j + 0.3, -D / 2 - j - 0.3, D / 2 + j + 0.3, za, za + 0.6)
            boxr(m, -W / 2 - j, W / 2 + j, -D / 2 - j, D / 2 + j, za + 0.6, zb)
            for n in ('f', 'l', 'r', 'b'):
                with side(W, D, n, j):
                    L = W + 2 * j
                    posts(L, za + 0.6, zb, (-3.9, 0, 3.9) if k == 0 else (-2.0, 2.0), [(-L / 2 + 0.5, -4.2), (L / 2 - 0.5, 4.2)] if k else ())
                    if k == 0:
                        win(-2.0, 1.9, za + 2.4, za + 5.4, fl=n == 'f')
                        win(2.0, 1.9, za + 2.4, za + 5.4, fl=n == 'f')
                    else:
                        win(0, 2.6, za + 2.4, za + 5.6, 'd', sh=None, fl=n == 'f')
        e = W / 2 + 1.4
        with place((0, 0, 0), rz=math.pi / 2):
            roof(-e, e, (-e, 22.5), (0, 36.5), (e, 22.5), RDZA, rows=5, segs=3, sag=0.8, ov=1.4, seed=22, gable='tynk_r')
        for n in ('f', 'b'):
            with side(W + 2.8, D + 2.8, n, 0.05):
                fbox('belki', -e, e, -0.3, 0, 22.2, 22.9)
                win(0, 2.0, 25.0, 28.4, 'd', sh='okiennice' if n == 'f' else None)
        chimney(3.4, 2.6, 24, 37.5, 2.0, lean=0.5)


def cottage_round():
    """C4: round stone cottage under a tall leaning cone, porch and a lean-to wood shed."""
    r, n = 6.6, 12
    with place((27.5, 31.0, 0), rz=math.radians(-6)), bent([(0, 0, 0, 1.04), (9, 0, 0, 1.0), (26, 0.4, -0.3, 1)]):
        def ring(m, ra, rb, za, zb):
            for i in range(n):
                a0, a1 = 2 * math.pi * i / n, 2 * math.pi * (i + 1) / n
                quad(m, [(ra * math.cos(a0), ra * math.sin(a0), za), (ra * math.cos(a1), ra * math.sin(a1), za),
                         (rb * math.cos(a1), rb * math.sin(a1), zb), (rb * math.cos(a0), rb * math.sin(a0), zb)],
                     (math.cos((a0 + a1) / 2), math.sin((a0 + a1) / 2), 0))
        ring('kamien', r + 0.4, r + 0.15, -0.6, 3.4)
        ring('kamien2', r + 0.35, r + 0.35, 3.4, 3.9)
        ring('tynk_b', r, r, 3.4, 9.6)
        rf = r * math.cos(math.pi / n)
        for k in range(n):                       # faces: the wall middle of every side
            a = 2 * math.pi * (k + 0.5) / n
            with place((rf * math.cos(a), rf * math.sin(a), 0), rz=a + math.pi / 2):
                fbox('belki', -1.75, -1.35, -0.2, 0, 3.9, 9.6)
                if k == 8:
                    pass
                elif k % 2 == 0:
                    win(0.1, 1.9, 5.0, 8.0, 'd', fl=k == 10)
                else:
                    ashlar(2.4, 0.4, 3.2, 60 + k, 2)
        with place((rf * math.cos(2 * math.pi * 8.5 / n), rf * math.sin(2 * math.pi * 8.5 / n), 0), rz=2 * math.pi * 8.5 / n + math.pi / 2):
            boxr('kamien', -2.4, 2.4, -1.6, 0.6, 0, 7.6)
            with place((0, -1.6, 0)):
                door(0, 3.0, 0.5, 6.4, 'drzwi2', lamp=1)
            with place((0, -0.6, 0), rz=math.pi / 2):
                roof(-1.2, 2.2, (-2.4, 7.6), (0, 11.2), (2.4, 7.6), GONT, rows=3, segs=2, sag=0.1, gov=0.8, ov=0.7, seed=61, gable='kamien', ends=(True, False))
        cone_roof((0, 0), r + 1.7, 8.9, 17.5, n, GONT, rows=6, seed=62, tip=(1.5, 0.6))
        chimney(4.2, 2.6, 6, 21.0, 2.0, lean=0.4)


def cottage_stair():
    """C5: stone below, dark boards above, an outside stair to the upper door under the eave, half in ivy."""
    W, D = 15.0, 11.0
    with place((-23.5, -39.0, 0), rz=math.radians(80)), bent([(0, 0, 0, 1), (8.5, 0, 0, 1), (16, 0.7, -0.2, 1.03), (29, -0.7, 0.3, 1)]):
        boxr('kamien', -W / 2, W / 2, -D / 2, D / 2, -0.6, 8.5)
        quoins(W, D, 0, 8.5)
        for n, L, s in (('f', W, 71), ('b', W, 72), ('l', D, 73), ('r', D, 74)):
            with side(W, D, n):
                ashlar(L - 4, 0.6, 8, s, 6, skip=(4.8, 0.6, -4.0) if n == 'f' else (0,))
                if n != 'f':
                    win(0, 2.4, 3.2, 6.4, 'd')
        with side(W, D, 'f'):
            win(4.8, 2.6, 3.0, 6.4, 'd', fl=True)
            door(0.6, 3.0, 0.7, 6.6, 'drzwi', lamp=1)
        boxr('belki', -W / 2 - 0.8, W / 2 + 0.8, -D / 2 - 0.8, D / 2 + 0.8, 8.5, 9.1)
        boxr('stare', -W / 2 - 0.5, W / 2 + 0.5, -D / 2 - 0.5, D / 2 + 0.5, 9.1, 16.0)
        for n, L in (('f', W + 1), ('b', W + 1), ('l', D + 1), ('r', D + 1)):
            with side(W, D, n, 0.5):
                k = -L / 2 + 1.0
                gaps = ((-4.8, 2.1), (1.0, 1.7), (5.0, 1.7)) if n == 'f' else ((0, 2.9),)
                while k < L / 2 - 0.6:
                    if any(abs(k + 0.375 - gx) < gw for gx, gw in gaps):      # no board across a window
                        k += 1.6
                        continue
                    quad('deski2', [(k, -0.06, 9.2), (k + 0.75, -0.06, 9.2), (k + 0.75, -0.06, 15.9), (k, -0.06, 15.9)], (0, -1, 0))
                    k += 1.6
                if n == 'f':
                    door(-4.8, 2.8, 9.1, 15.2, 'drzwi2', lamp=1, step=False)
                    win(1.0, 2.0, 11.2, 14.4)
                    win(5.0, 2.0, 11.2, 14.4)
                else:
                    win(0, 2.6, 11.2, 14.4, sh='okiennice2')
        # the stair along the front: solid stone treads, a landing on posts, one handrail
        y0, y1 = -D / 2 - 3.6, -D / 2 - 0.5
        boxr('deski', -W / 2 - 0.4, -2.6, y0, y1, 8.6, 9.1)
        for x in (-W / 2, -3.0):
            boxr('belki', x - 0.25, x + 0.25, y0 + 0.1, y0 + 0.6, 0, 12.0)
        boxr('belki', -W / 2, -3.0, y0 + 0.15, y0 + 0.5, 11.7, 12.05)
        for k in range(9):
            zt = 8.6 - (k + 0.5) * 0.92
            boxr('kamien2' if k % 2 else 'kamien', -W / 2 - 0.4 - (k + 1) * 1.0, -W / 2 - 0.4 - k * 1.0, y0, y1, max(0, zt - 1.8) if k < 7 else 0, zt)
        beam('belki', (-W / 2, y0 + 0.3, 11.9), (-W / 2 - 9.0, y0 + 0.3, 3.4), 0.3)
        boxr('belki', -W / 2 - 9.1, -W / 2 - 8.7, y0 + 0.1, y0 + 0.5, 0, 3.6)
        e = D / 2 + 0.5
        roof(-W / 2 - 0.5, W / 2 + 0.5, (-e, 16), (0, 28), (e, 16), RDZA, rows=4, segs=4, sag=1.4, ov=2.0, seed=24, gable='stare')
        for n in ('l', 'r'):
            with side(W + 1, D + 1, n, 0.05):
                win(0, 2.0, 18.6, 21.6, 'd')
        dormer(2.6, -e + 1.2, 17.6, 3.8, 3.8, 4.8, RDZA, wall='stare', seed=25)
        chimney(-4.6, 2.0, 17, 30.4, 2.4, lean=0.4)
        for k in range(7):                       # ivy
            blob('lisc' if k % 2 else 'zywoplot2', (W / 2 - 0.4 - (k % 2) * 0.9, -D / 2 - 0.25, 1.2 + k * 1.15), (1.0, 0.35, 0.9), 80 + k, 8)


def cottage_turf():
    """C6: long, low, log walls and a flowering turf roof."""
    W, D = 17.0, 10.5
    with place((-47.0, -31.0, 0), rz=math.radians(128)), bent([(0, 0, 0, 1), (7.4, 0.2, 0, 1.02), (19, 0.9, 0.2, 1)]):
        boxr('kamien', -W / 2 - 0.3, W / 2 + 0.3, -D / 2 - 0.3, D / 2 + 0.3, -0.6, 1.0)
        boxr('drewno', -W / 2, W / 2, -D / 2, D / 2, 1.0, 7.4)
        for n, L in (('f', W), ('b', W), ('l', D), ('r', D)):
            with side(W, D, n):
                for k in range(4):
                    fbox('stare' if k % 2 else 'deski2', -L / 2 - 0.5, L / 2 + 0.5, -0.3, 0, 1.1 + k * 1.58, 2.5 + k * 1.58)
                if n == 'f':
                    with place((0, -0.25, 0)):
                        door(-1.6, 3.2, 1.0, 6.1, 'okiennice3')
                        win(3.8, 2.8, 3.0, 6.0, sh='okiennice', fl=True)
                        win(-6.0, 1.8, 3.0, 6.0, fl=True)
                else:
                    with place((0, -0.25, 0)):
                        win(0, 2.4, 3.0, 6.0, 'd')
        roof(-W / 2, W / 2, (-D / 2, 7.4), (0, 17.5), (D / 2, 7.4), DARN, rows=3, segs=4, sag=1.1, ov=1.9, bell=0.2, seed=33, gable='deski2', th=1.0, ridge='trawa2')
        for n in ('l', 'r'):
            with side(W, D, n, 0.05):
                win(0, 1.8, 10.0, 12.8, 'd')
        rr = random.Random(34)
        for k in range(12):
            u, t = rr.uniform(-W / 2, W / 2), rr.uniform(0.15, 0.8)
            blob(('kwiat', 'kwiat3', 'kwiat2')[k % 3], (u, -D / 2 * (1 - t), 8.0 + 9.0 * (0.8 * t + 0.2 * t * t)), (0.4, 0.4, 0.35), k, 6)
        chimney(5.4, 1.8, 8, 19.4, 2.4, lean=-0.3)


def bakery():
    global G
    G = 'piekarnia'
    W, D = 17.0, 12.0
    with place((-17.5, -9.0, 0), rz=math.radians(94)):
        with bent([(0, 0, 0, 1), (9, 0, 0, 1), (16.5, 0.6, -0.3, 1.02), (31, -0.8, 0.2, 1)]):
            boxr('kamien', -W / 2 - 0.3, W / 2 + 0.3, -D / 2 - 0.3, D / 2 + 0.3, -0.6, 1.2)
            boxr('tynk_r', -W / 2, W / 2, -D / 2, D / 2, 1.2, 9.0)
            with side(W, D, 'f'):
                posts(W, 1.2, 9.0, (-6.4, -3.0, 0.4, 6.8), ())
                door(-1.3, 2.9, 1.2, 7.4, 'drzwi2', lamp=-1)
                win(3.6, 5.4, 3.6, 7.6, 't')
                # the counter with loaves under a striped awning
                boxr('deski', 0.6, 6.8, -2.0, 0, 3.0, 3.35)
                for x in (1.0, 6.4):
                    boxr('belki', x - 0.18, x + 0.18, -1.9, -1.5, 0, 3.0)
                blob('chleb2', (1.35, -1.15, 3.62), (0.62, 0.55, 0.4), 0, 9)
                blob('chleb', (6.1, -1.0, 3.62), (0.6, 0.55, 0.42), 3, 9)
                for k, (x, y, z, a) in enumerate(((2.75, -1.35, 3.35, 0.12), (2.85, -0.65, 3.35, -0.1), (2.8, -1.0, 3.75, 0.3))):
                    long_loaf((x, y, z), 1.7, 0.36, a, ('chleb', 'chleb2', 'chleb')[k])
                ring_loaf((4.65, -1.05, 3.36), 0.44, 0.24)
                for k in range(6):
                    xa = 0.3 + k * 1.1
                    hull('obrus' if k % 2 else 'plotno', [(x, y, z) for x in (xa, xa + 1.1) for y, z in ((-0.1, 8.8), (-0.1, 8.95), (-3.0, 7.3), (-3.0, 7.45), (-3.0, 6.8))])
                for x in (0.5, 6.7):
                    beam('belki', (x, -0.1, 5.6), (x, -2.8, 7.2), 0.2)
            with side(W, D, 'r'):
                posts(D, 1.2, 9.0, (-2.0, 2.0), [(-5.6, -2.4), (5.6, 2.4)])
                win(0, 2.6, 3.6, 7.0, sh='okiennice3', fl=True)
            with side(W, D, 'b'):
                posts(W, 1.2, 9.0, (-4.0, 0, 4.0), [(-8.2, -4.4), (8.2, 4.4)])
                win(-2.0, 2.4, 3.6, 7.0)
                win(2.0, 2.4, 3.6, 7.0)
            boxr('belki', -W / 2 - 1.1, W / 2 + 1.1, -D / 2 - 1.1, D / 2 + 1.1, 9.0, 9.6)
            boxr('tynk', -W / 2 - 0.8, W / 2 + 0.8, -D / 2 - 0.8, D / 2 + 0.8, 9.6, 16.5)
            for n, L in (('f', W + 1.6), ('b', W + 1.6), ('l', D + 1.6), ('r', D + 1.6)):
                with side(W, D, n, 0.8):
                    if L > 15:
                        posts(L, 9.6, 16.5, (-6.4, -2.6, 2.6, 6.4), [(-L / 2 + 0.6, -6.8), (L / 2 - 0.6, 6.8)])
                        for x in (-4.5, 0, 4.5):
                            win(x, 2.2, 11.4, 14.8, fl=n == 'f' and x != 0)
                    else:
                        posts(L, 9.6, 16.5, (-2.2, 2.2), [(-L / 2 + 0.6, -2.6), (L / 2 - 0.6, 2.6)])
                        win(0, 2.6, 11.4, 14.8, sh=None)
            e = D / 2 + 0.8
            roof(-W / 2 - 0.8, W / 2 + 0.8, (-e, 16.5), (0, 29.5), (e, 16.5), GONT, rows=4, segs=5, sag=1.5, ov=1.7, seed=35, gable='tynk')
            for n in ('l', 'r'):
                with side(W + 1.6, D + 1.6, n, 0.05):
                    win(0, 2.0, 19.4, 22.6, 'd')
            dormer(-3.4, -e + 1.2, 18.2, 3.8, 4.0, 5.0, GONT, seed=36)
            dormer(4.2, -e + 1.2, 18.2, 3.8, 4.0, 5.0, GONT, seed=37)
            # a hanging-free sign: a painted loaf on a board flat on the wall
            with side(W, D, 'f', 0.8):
                fbox('deski2', -1.6, 1.6, -0.45, 0, 9.7, 11.0)
                blob('chleb', (0, -0.5, 10.35), (1.1, 0.22, 0.45), 3, 10)
        # the great domed oven at the side, its mouth to the road, a stout chimney
        ox, r = -W / 2 - 5.2, 5.0
        cyl('kamien', (ox, 0, -0.4), r + 0.7, 2.6, 12, r + 0.5)
        n, rows = 12, 4
        rr = random.Random(38)
        for k in range(rows):
            f0, f1 = math.pi / 2 * k / rows, math.pi / 2 * (k + 1) / rows
            for i in range(n):
                a0, a1 = 2 * math.pi * (i + k * 0.5) / n, 2 * math.pi * (i + 1 + k * 0.5) / n
                P = [(ox + r * math.cos(f) * math.cos(a) * 1.0, r * math.cos(f) * math.sin(a), 2.2 + 1.18 * r * math.sin(f))
                     for f, a in ((f0, a0), (f0, a1), (f1, a1), (f1, a0))]
                quad(rr.choice(('rdza2', 'rdza2', 'rdza', 'tynk_r')), P if k < rows - 1 else P[:3], (P[0][0] - ox, P[0][1], 2))
        hull('kamien2', [(ox + sx * 2.3, y, z) for sx in (-1, 1) for y in (-r - 1.0, -r + 2.4) for z in (2.0, 5.2)] +
             [(ox + sx * 1.3, y, 6.7) for sx in (-1, 1) for y in (-r - 1.0, -r + 2.4)])
        quad('zar', [(ox - 1.4, -r - 1.04, 2.6), (ox + 1.4, -r - 1.04, 2.6), (ox + 1.4, -r - 1.04, 4.5), (ox + 0.7, -r - 1.04, 5.5),
                     (ox - 0.7, -r - 1.04, 5.5), (ox - 1.4, -r - 1.04, 4.5)], (0, -1, 0))
        boxr('kamien2', ox - 2.6, ox + 2.6, -r - 2.2, -r - 0.8, 1.9, 2.4)
        LIGHTS.append((tuple(XF @ Vector((ox, -r - 2.4, 4.2))), 150, (1.0, 0.45, 0.18)))
        chimney(ox, 1.4, 6.4, 15.6, 2.4, 'rdza', lean=0.3)
        # peel, flour sacks, firewood
        beam('stare', (ox + 3.4, -r - 0.9, 0.1), (ox + 3.0, -r + 0.7, 7.4), 0.2)
        box('deski', (ox + 2.95, -r + 0.9, 8.1), (1.1, 0.18, 1.7), (-0.2, 0, 0))
        sack((ox + 4.4, -r - 1.6, 0), 1.0, seed=5)
        sack((ox + 5.9, -r - 1.2, 0), 0.9, seed=6, m='worek2')
        woodpile(ox - 6.6, 0.5, 0.1, 5, 3)


# ---------------------------------------------------------------- the old linden and its round bench
def linden():
    global G
    G = 'lipa'
    x, y = LINDEN
    with place((x, y, 0)):
        rr = random.Random(50)
        n = 9
        prof = [(0, 3.6), (1.4, 2.6), (6.0, 2.1), (11.0, 2.5)]
        P = [[(q * (1 + 0.16 * math.sin(3 * a + k)) * math.cos(a) + z * 0.05, q * (1 + 0.16 * math.sin(3 * a + k)) * math.sin(a), z)
              for a in [2 * math.pi * i / n for i in range(n)]] for k, (z, q) in enumerate(prof)]
        for k in range(3):
            for i in range(n):
                j = (i + 1) % n
                a = 2 * math.pi * (i + 0.5) / n
                quad('pien' if (i + k) % 3 else 'kora', [P[k][i], P[k][j], P[k + 1][j], P[k + 1][i]], (math.cos(a), math.sin(a), 0.1))
        for k in range(7):                       # roots
            a = 2 * math.pi * k / 7 + 0.2
            limb('pien', (1.8 * math.cos(a), 1.8 * math.sin(a), 0.9), (4.3 * math.cos(a), 4.3 * math.sin(a), -0.2), 0.9, 0.3, 5)
        tips = []
        for k, (a, d, z) in enumerate(((0.3, 8.5, 19), (1.5, 8.0, 21), (2.6, 9.0, 18), (3.8, 8.5, 20), (5.0, 8.8, 18.5), (0.9, 3.0, 25))):
            p = (d * math.cos(a), d * math.sin(a), z)
            limb('pien', (0.5 + math.cos(a) * 0.9, math.sin(a) * 0.9, 9.6), p, 1.15, 0.5, 6)
            tips.append(p)
        # the crown: leafy masses in three greens, darker below
        lobes = [(0, 0, 27, 9.5, 8.6), (0.5, 0.5, 33, 6.4, 5.4)]
        for k, (px, py, pz) in enumerate(tips[:5]):
            lobes.append((px * 1.05, py * 1.05, pz + 1.5, 6.6, 5.2))
            a = math.atan2(py, px) + 0.63
            lobes.append((7.6 * math.cos(a), 7.6 * math.sin(a), pz + 6.5, 5.6, 4.8))
            lobes.append((11.4 * math.cos(a), 11.4 * math.sin(a), pz - 1.4, 3.9, 3.0))
        for k, (px, py, pz, s, h) in enumerate(lobes):
            blob(('korona2', 'korona3', 'korona')[1 if pz > 27 else (0 if k % 3 else 2)], (px, py, pz), (s, s, h), 500 + k, 20)
        for k in range(9):                      # sprigs that break the outline
            a, d = rr.uniform(0, 6.28), rr.uniform(9, 14)
            blob('korona3' if k % 2 else 'korona2', (d * math.cos(a), d * math.sin(a), rr.uniform(16, 25)), (1.9, 1.9, 1.5), 540 + k, 8)
        # round bench
        n = 10
        for i in range(n):
            a = 2 * math.pi * (i + 0.5) / n
            a0, a1 = 2 * math.pi * (i + 0.03) / n, 2 * math.pi * (i + 0.97) / n
            hull('deski', [(q * math.cos(b_), q * math.sin(b_), z) for q in (4.5, 6.1) for b_ in (a0, a1) for z in (1.75, 2.1)])
            box('belki', (5.3 * math.cos(a), 5.3 * math.sin(a), 0.85), (1.2, 0.45, 1.8), (0, 0, a))
        flowers(-5.0, -6.6, 7, 1.4, 1)
        flowers(6.6, 3.0, 7, 1.4, 2)
        flowers(1.0, 7.4, 6, 1.4, 3)
        # small lanterns on the lower branches
        for a, d, z in ((2.7, 7.0, 13.2), (3.7, 8.6, 13.6), (4.6, 7.6, 13.0), (1.6, 7.2, 13.4)):
            lantern((d * math.cos(a), d * math.sin(a), z), 0.75, hang=3.0)


# ---------------------------------------------------------------- the green: paving, well, feast tables, lights, board
def flag(x, y, r, seed, z=0.25):
    rr = random.Random(seed)
    k = 5 + seed % 2
    a0 = rr.uniform(0, 6)
    quad('bruk' if seed % 3 else 'bruk2', [(x + r * rr.uniform(0.75, 1.1) * math.cos(a0 + 2 * math.pi * i / k),
                                            y + r * rr.uniform(0.75, 1.1) * math.sin(a0 + 2 * math.pi * i / k), z) for i in range(k)], (0, 0, 1))


def plate(m, pts, z=0.22, skirt=0.45):
    """Flat ground patch with a skirt that goes down into the terrain."""
    quad(m, [(x, y, z) for x, y in pts], (0, 0, 1))
    cx, cy = sum(p[0] for p in pts) / len(pts), sum(p[1] for p in pts) / len(pts)
    for (xa, ya), (xb, yb) in zip(pts, pts[1:] + pts[:1]):
        n = (yb - ya, xa - xb, 0)
        if n[0] * ((xa + xb) / 2 - cx) + n[1] * ((ya + yb) / 2 - cy) < 0:
            n = (-n[0], -n[1], 0)
        quad(m, [(xa, ya, z), (xb, yb, z), (xb, yb, z - skirt), (xa, ya, z - skirt)], n)


def path(pts, w, seed, m='sciezka', stones=0.5):
    """A trodden path 0.12 thick with flagstones."""
    rr = random.Random(seed)
    L, Rr = [], []
    h = 0.07 + seed * 0.012                     # no two patches in one plane
    for i, (x, y) in enumerate(pts):
        a, b_ = pts[max(0, i - 1)], pts[min(len(pts) - 1, i + 1)]
        d = Vector((b_[0] - a[0], b_[1] - a[1])).normalized()
        q = w / 2 * rr.uniform(0.9, 1.12)
        L.append((x - d.y * q, y + d.x * q))
        Rr.append((x + d.y * q, y - d.x * q))
    for i in range(len(pts) - 1):
        quad(m, [(*L[i], h), (*Rr[i], h), (*Rr[i + 1], h), (*L[i + 1], h)], (0, 0, 1))
        for E_, s in ((L, 1), (Rr, -1)):
            quad(m, [(*E_[i], h), (*E_[i + 1], h), (*E_[i + 1], -0.35), (*E_[i], -0.35)],
                 (-s * (pts[i + 1][1] - pts[i][1]), s * (pts[i + 1][0] - pts[i][0]), 0))
        seg = math.hypot(pts[i + 1][0] - pts[i][0], pts[i + 1][1] - pts[i][1])
        for k in range(int(seg * w * 0.05 * stones * 2)):
            t = rr.random()
            s = rr.uniform(-0.38, 0.38)
            px = pts[i][0] + (pts[i + 1][0] - pts[i][0]) * t - (pts[i + 1][1] - pts[i][1]) / seg * s * w
            py = pts[i][1] + (pts[i + 1][1] - pts[i][1]) * t + (pts[i + 1][0] - pts[i][0]) / seg * s * w
            flag(px, py, rr.uniform(0.6, 1.0), rr.randrange(999), 0.27 + rr.uniform(0, 0.03))


def surface(p, d=(0, 0, -1)):
    """The first front met from p along d in what is built so far."""
    from mathutils.bvhtree import BVHTree
    best = None
    for g, items in BM.items():
        for b in () if g == 'podklad' else items.values():
            b.normal_update()
            hit, n, _, far = BVHTree.FromBMesh(b).ray_cast(Vector(p), Vector(d), 60)
            if hit is not None and n.dot(Vector(d)) < 0 and (best is None or far < best[1]):
                best = (hit, far)
    return best[0]


def mast(p, foot=(0, 0)):
    """An iron rod on a roof with a plate at its foot and a ring that a string's end is tied to; a stay leans against it."""
    p = Vector(p)
    h = surface(p + Vector((0, 0, 0.6)))
    print('  mast', tuple(round(q, 2) for q in p), 'on the roof at', round(h.z, 2))
    cyl('metal', (p.x, p.y, h.z - 0.35), 0.13, p.z - h.z + 0.75, 5, 0.1)
    cyl('metal', (p.x, p.y, h.z - 0.3), 0.42, 0.55, 6, 0.24)
    cyl('metal', (p.x, p.y, p.z - 0.16), 0.27, 0.32, 6)
    q = p + Vector((foot[0], foot[1], 0))
    k = surface(q + Vector((0, 0, 0.6)))
    beam('metal', (p.x, p.y, p.z - 0.3), k - Vector((0, 0, 0.15)), 0.12)


def string(a, b_, sag=1.8, n=7, bulbs=True, light=True):
    """A rope with little lanterns."""
    P = [Vector(a).lerp(Vector(b_), i / n) - Vector((0, 0, sag * 4 * (i / n) * (1 - i / n))) for i in range(n + 1)]
    for i in range(n):
        for q, o_ in (((0, 0.09), (0, 1, 0.4)), ((0, -0.09), (0, -1, 0.4))) if abs(P[n].x - P[0].x) > abs(P[n].y - P[0].y) else (((0.09, 0), (1, 0, 0.4)), ((-0.09, 0), (-1, 0, 0.4))):
            u = Vector((q[0], q[1], -0.08))
            quad('lina', [P[i] + Vector((0, 0, 0.08)), P[i + 1] + Vector((0, 0, 0.08)), P[i + 1] + u, P[i] + u], o_)
        if bulbs and i:
            p = P[i]
            hull('ogien', [(p.x + dx, p.y + dy, p.z + dz) for dx, dy, dz in ((0.36, 0, -0.5), (-0.18, 0.31, -0.5), (-0.18, -0.31, -0.5), (0, 0, 0), (0, 0, -1.05))])
    if light:
        p = P[n // 2]
        LIGHTS.append(((p.x, p.y, p.z - 1.2), 170, (1.0, 0.62, 0.30)))


def table(x, y, rz, L=13.0, seed=0):
    rr = random.Random(seed)
    with place((x, y, 0), rz=rz):
        boxr('deski', -L / 2, L / 2, -1.5, 1.5, 2.9, 3.2)
        quad('obrus', [(-L / 2 + 1, -0.55, 3.23), (L / 2 - 1, -0.55, 3.23), (L / 2 - 1, 0.55, 3.23), (-L / 2 + 1, 0.55, 3.23)], (0, 0, 1))
        for sx in (-1, 1):
            boxr('belki', sx * L * 0.38 - 0.25, sx * L * 0.38 + 0.25, -1.2, 1.2, 0, 2.9)
            boxr('deski2', -L / 2 + 0.3, L / 2 - 0.3, sx * 2.9 - 0.55, sx * 2.9 + 0.55, 1.6, 1.9)
            for k in (-1, 1):
                boxr('belki', k * L * 0.36 - 0.2, k * L * 0.36 + 0.2, sx * 2.9 - 0.4, sx * 2.9 + 0.4, 0, 1.6)
        for k in range(9):
            u = -L / 2 + 1.2 + k * (L - 2.4) / 8
            s = 0.9 * (1 if k % 2 else -1)
            c = k % 4
            if c == 0:
                blob('chleb', (u, s * 0.6, 3.5), (0.7, 0.45, 0.35), k, 8)
            elif c == 1:
                cyl('drewno', (u, s, 3.2), 0.28, 0.7, 5, 0.32)
            elif c == 2:
                blob('dynia', (u, 0, 3.6), (0.55, 0.55, 0.42), k, 8)
            else:
                cyl('kamien2', (u, s, 3.2), 0.55, 0.12, 6, 0.6)
        for u in (-L * 0.22, L * 0.22):
            cyl('plotno', (u, 0, 3.2), 0.16, 0.6, 5)
            cyl('ogien', (u, 0, 3.8), 0.14, 0.42, 4, 0.0)


POLES = [(25.5, 1.5), (46.0, 3.0), (45.5, 16.5), (26.0, 17.5)]


def green():
    global G
    G = 'plac'
    paving()
    # the well: round stone kerb, four short posts, a cone roof, the bucket stands on the kerb
    with place((27.5, -31.0, 0)):
        for i in range(10):
            a = 2 * math.pi * i / 10
            box(('kamien', 'kamien2', 'k_dark')[i % 3], (2.3 * math.cos(a), 2.3 * math.sin(a), 1.2), (0.9, 1.5, 2.6), (0, 0, a))
        cyl('wnetrze', (0, 0, 1.4), 1.95, 0.4, 10)
        for i in range(4):
            a = math.pi / 4 + math.pi / 2 * i
            cyl('belki', (2.35 * math.cos(a), 2.35 * math.sin(a), 2.4), 0.24, 4.4, 5)
        cone_roof((0, 0), 3.7, 6.5, 4.6, 8, SLIWKA, rows=3, seed=91, tip=(0.3, 0.2), th=0.4)
        cyl('drewno', (1.4, -1.9, 2.5), 0.5, 0.9, 7, 0.6)
        cyl('obrecz', (1.4, -1.9, 2.75), 0.6, 0.12, 7)
    table(35.6, 5.6, 0.03, 14, 1)
    table(35.8, 13.2, 0.03, 14, 2)
    for x, y in POLES:
        cyl('kamien', (x, y, -0.2), 0.7, 0.8, 6, 0.5)
        cyl('belki', (x, y, 0.4), 0.26, 10.6, 6, 0.18)
        blob('kwiat2', (x, y, 11.0), (0.5, 0.5, 0.5), 3, 7)
        blob('lisc', (x, y, 1.0), (0.75, 0.75, 0.55), 4, 7)
    T = [(p[0], p[1], 10.6) for p in POLES]
    lx, ly = LINDEN
    string((lx - 3.0, ly + 5.5, 15.5), T[0], 1.4)
    string((lx + 2.0, ly + 5.5, 15.5), T[1], 1.2, 6)
    string(T[0], T[3], 1.6)
    string(T[1], T[2], 1.6)
    string(T[3], T[2], 1.8)
    string(T[3], (27.6, 24.0, 10.6), 0.8, 4)
    mast((-9.6, -5.0, 17.6), (-1.3, 0))
    string((-9.6, -5.0, 17.6), (lx - 9.0, ly + 1.5, 19.0), 3.0, 12)
    # harvest: a barrel with a tap, pumpkins, a wheat sheaf
    barrel((47.6, 9.0, 1.2), 3.0, 1.2, (0, 0, 0))
    boxr('belki', 46.2, 49.0, 7.7, 10.3, 0, 1.2)
    for k, (x, y, s) in enumerate(((48.2, 12.6, 1.1), (49.8, 12.0, 0.8), (22.6, 19.6, 1.0), (21.2, 18.6, 0.7), (44.0, 20.4, 0.9))):
        blob('dynia', (x, y, s * 0.7), (s, s, s * 0.78), k, 10)
        cyl('lisc', (x, y, s * 1.35), 0.14, 0.4, 4, 0.08)
    for x, y in ((23.8, -0.2), (47.6, 4.6)):
        cyl('siano', (x, y, 0), 0.9, 1.6, 7, 0.45)
        cyl('siano2', (x, y, 1.5), 0.45, 1.7, 7, 1.1)
    # lamp posts: four round the green and along the street (the gate and the bridgehead carry their own)
    for x, y in LAMPS:
        lamp_post(x, y)
    # the covered notice board
    with place(BOARD, rz=math.radians(BOARD_YAW)):
        for sx in (-1, 1):
            boxr('belki', sx * 3.0 - 0.3, sx * 3.0 + 0.3, -0.3, 0.3, -0.2, 7.0)
            cyl('kamien', (sx * 3.0, 0, -0.2), 0.75, 0.9, 6, 0.6)
        boxr('deski2', -2.7, 2.7, -0.15, 0.2, 2.0, 6.4)
        for k, (x, z, w, h) in enumerate(((-1.8, 4.9, 1.1, 1.4), (-0.5, 5.2, 0.9, 1.1), (0.9, 4.8, 1.2, 1.5), (2.0, 5.3, 0.7, 0.9), (-1.6, 3.2, 1.3, 1.0), (0.1, 3.3, 1.0, 1.2), (1.6, 3.0, 1.2, 1.0))):
            quad('papier' if k % 3 else 'plotno', [(x - w / 2, -0.2, z - h / 2), (x + w / 2, -0.2, z - h / 2 + 0.06), (x + w / 2, -0.2, z + h / 2), (x - w / 2, -0.2, z + h / 2 - 0.05)], (0, -1, 0))
        roof(-3.2, 3.2, (-0.7, 6.9), (0, 9.0), (0.7, 6.9), RDZA, rows=2, segs=3, sag=0.25, gov=0.7, ov=1.1, seed=92, gable='deski', th=0.35)
        with place((3.0, -0.75, 5.2)):
            lantern((0, 0, 0), 0.75)
            boxr('metal', -0.06, 0.06, 0, 0.5, 0.75, 0.9)


# ---------------------------------------------------------------- yards: gardens, walls, animals, hay, bees, the cart
def goose(x, y, rz, seed, m='ges', s=1.0, float_=False):
    with place((x, y, 0), rz=rz):
        z = 0.95 * s if not float_ else 0.25
        blob(m, (0, 0, z), (0.95 * s, 0.6 * s, 0.55 * s), seed, 9)
        hull(m, [(-0.7 * s, dy, z + 0.2) for dy in (-0.25 * s, 0.25 * s)] + [(-1.35 * s, 0, z + 0.55 * s), (-0.6 * s, 0, z + 0.5 * s)])
        nk = 0.95 * s if m == 'ges' else 0.45 * s
        limb(m, (0.65 * s, 0, z + 0.15 * s), (0.9 * s, 0, z + 0.3 * s + nk), 0.24 * s, 0.15 * s, 5)
        blob('kaczka2' if m != 'ges' else m, (1.0 * s, 0, z + 0.4 * s + nk), (0.32 * s, 0.24 * s, 0.24 * s), 2, 7)
        hull('dziob', [(1.25 * s, dy, z + 0.36 * s + nk + dz) for dy, dz in ((-0.1, 0), (0.1, 0), (0, 0.12))] + [(1.65 * s, 0, z + 0.33 * s + nk)])
        if not float_:
            for sy in (-1, 1):
                boxr('dziob', -0.06, 0.06, sy * 0.22 - 0.06, sy * 0.22 + 0.06, 0, z - 0.3)


def haystack(x, y, s, seed):
    n = 9
    rr = random.Random(seed)
    prof = [(0, 2.4), (1.6, 2.9), (4.0, 2.2), (6.4, 0.5)]
    P = [[((q + rr.uniform(-0.15, 0.15)) * s * math.cos(2 * math.pi * i / n) + x, (q + rr.uniform(-0.15, 0.15)) * s * math.sin(2 * math.pi * i / n) + y, z * s)
          for i in range(n)] for z, q in prof]
    for k in range(3):
        for i in range(n):
            a = 2 * math.pi * (i + 0.5) / n
            quad('siano' if (i + k) % 3 else 'siano2', [P[k][i], P[k][(i + 1) % n], P[k + 1][(i + 1) % n], P[k + 1][i]], (math.cos(a), math.sin(a), 0.4))
    cyl('kora', (x, y, 6.0 * s), 0.18, 1.6, 4, 0.1)


def yards():
    global G
    G = 'obejscia'
    # the flour cart under the hoist, its sacks; the hoist's ropes end in the cart
    with place((-43.2, 16.4, 0), rz=0.0):
        boxr('deski', -4.0, 4.0, -1.9, 1.9, 2.4, 2.8)
        for sy in (-1, 1):
            boxr('deski2', -4.0, 4.0, sy * 1.9 - 0.12, sy * 1.9 + 0.12, 2.8, 4.0)
            for wx, r in ((-2.5, 1.7), (2.5, 1.7)):
                cartwheel((wx, sy * 2.35, r), r)
            beam('drewno', (4.0, sy * 1.1, 2.4), (8.0, sy * 1.0, 0.4), 0.28)
        boxr('deski2', -4.1, -3.85, -1.9, 1.9, 2.8, 4.0)
        for k, (x, y, z) in enumerate(((-2.6, -0.8, 2.8), (-2.6, 0.9, 2.8), (-0.7, 0.9, 2.8), (2.4, -0.8, 2.8), (2.4, 0.9, 2.8), (0.2, -0.8, 2.8), (-2.5, 0.0, 4.4))):
            sack((x, y, z), 0.95, (0, 0, k), 20 + k, 'worek' if k % 2 else 'maka')
    for k, (x, y) in enumerate(((-36.0, 20.0), (-37.6, 19.2), (-50.4, 21.0), (-48.8, 22.2 - 0.6), (-25.2, 20.4))):
        sack((x, y, 0), 1.0, (0, 0, k), 30 + k, 'worek2' if k % 2 else 'worek')
    barrel((-29.6, 20.6, 0))
    sack((-27.4, 21.0, 0), 1.0, seed=77)
    crate((-52.0, 20.2, 1.2), 2.4, 0.2)
    # the geese's pen behind the bakery, closed but for its little gate to the lane
    pen = [(-27.6, -15.4), (-27.0, -4.2), (-33.0, -3.2), (-37.6, -6.6), (-38.2, -14.6), (-35.4, -16.8), (-27.6, -15.4)]
    for k, (a, b_) in enumerate(zip(pen[:-1], pen[1:])):
        if k != 2:
            wattle(a, b_)
    for k, (x, y, rz) in enumerate(((-30.5, -6.4, 0.5), (-34.4, -9.0, 2.2), (-29.8, -10.8, 4.0), (-34.6, -13.4, 1.0))):
        goose(x, y, rz, k)
    boxr('deski2', -33.4, -30.4, -14.4, -13.4, 0, 0.8)
    # hay: two stacks and a loose heap with a rake
    haystack(-60.0, 2.0, 1.25, 1)
    haystack(-65.0, 10.0, 1.0, 2)
    haystack(-52.6, 4.4, 0.75, 3)
    beam('stare', (-56.4, 5.4, 0.1), (-57.6, 3.2, 5.4), 0.16)
    # beehives: straw skeps under a boarded shelf-roof
    with place((-63.0, -10.0, 0), rz=math.radians(72)):
        boxr('deski2', -5.2, 5.2, -0.9, 0.9, 1.3, 1.6)
        for x in (-4.6, 0, 4.6):
            boxr('belki', x - 0.2, x + 0.2, -0.7, 0.7, 0, 1.3)
        for k in range(4):
            x = -3.9 + k * 2.6
            for z, q, h, q2 in ((1.6, 1.05, 0.7, 1.12), (2.3, 1.12, 0.6, 0.95), (2.9, 0.95, 0.7, 0.35)):
                cyl('ul' if z != 2.3 else 'ul2', (x, 0, z), q, h, 7, q2)
            boxr('wnetrze', x - 0.22, x + 0.22, -1.16, -0.9, 1.65, 1.95)
        for x in (-5.0, 5.0):
            boxr('belki', x - 0.18, x + 0.18, 0.6, 0.95, 0, 5.4)
        hull('gont', [(x, y, z) for x in (-5.8, 5.8) for y, z in ((-1.7, 4.4), (1.3, 5.6), (1.3, 5.9), (-1.7, 4.7))])
        for x in (-5.0, 5.0):
            beam('belki', (x, 0.7, 3.4), (x, -1.3, 4.5), 0.25)
        flowers(-3, -3.2, 9, 1.8, 11)
        flowers(3, -3.4, 9, 1.8, 12)
    # gardens: by the hives, behind the bakery, east of the green; each fenced with a gap for a gate
    garden(-62.5, -50.5, -21.0, -14.0, 2, 1, gap=1)
    garden(58.5, 69.0, 12.0, 18.0, 2, 2, gap=3)
    garden(-35.6, -26.4, -27.6, -20.2, 2, 5, gap=3)
    # woodpiles
    woodpile(65.6, 5.6, math.radians(90), 5, 3)
    boxr('kora', -37.8, -36.0, -39.4, -37.6, 0, 1.5)                    # chopping block
    beam('drewno', (-36.9, -38.5, 1.6), (-35.2, -38.1, 3.0), 0.2)
    # the mill yard: a grindstone in its trestle, a handcart with sacks, two spare millstones laid flat
    with place((-30.2, 11.2, 0), rz=0.35):
        for sy in (-1, 1):
            for sx in (-1, 1):
                beam('belki', (sx * 1.5, sy * 0.75, 0), (sx * 0.35, sy * 0.75, 2.6), 0.3)
            lid('belki', (0, sy * 0.75, 2.6), (1.6, 0.34, 0.4))
        cyl('kamien2', (0, 0.32, 2.75), 1.65, 0.64, 11, None, (math.pi / 2, 0, 0))
        cyl('metal', (0, 1.2, 2.75), 0.16, 2.2, 5, None, (math.pi / 2, 0, 0))
        boxr('mokry', -1.5, 1.5, -0.45, 0.45, 0.1, 0.75)
    cyl('kamien', (-55.8, 11.4, 0.1), 1.9, 0.75, 11)
    cyl('kamien2', (-55.6, 11.2, 0.85), 1.8, 0.7, 11)
    cyl('wnetrze', (-55.6, 11.2, 1.52), 0.42, 0.08, 6)
    barrow(-24.6, 18.4, 2.5)
    # benches by the doors, barrels under the eaves, tubs of flowers
    for x, y, rz in ((52.7, -36.2, 158), (54.6, 4.0, 92), (-41.6, -21.6, 38), (-10.7, -15.6, 184)):
        with place((x, y, 0), rz=math.radians(rz)) if x > 0 or y > -12 else place((x, y, 0), rz=math.radians(rz)):
            bench(4.2, back=False, m='deski2')
    for k, (x, y) in enumerate(((51.6, -26.4), (55.0, -5.2), (44.4, 25.8), (-9.8, -4.0), (-38.6, -31.6), (-16.4, -34.6))):
        tub(x, y, 60 + k)
    # walls and hedges round the village: closed yards, open only to the street, the side gate, the lane to the hay
    G = 'mury'
    stone_wall([(4.2, -43.3), (-13.0, -43.6)], seed=1)
    stone_wall([(33.8, -43.3), (44.6, -44.0)], seed=2)
    stone_wall([(52.0, -44.6), (58.0, -45.6)], seed=8)
    stone_wall([(-30.4, -46.2), (-31.5, -51.5), (-43.0, -47.0), (-53.5, -40.5)], seed=3)
    stone_wall([(-12.8, 37.6), (-20.4, 38.0), (-20.0, 23.5)], seed=4)
    stone_wall([(14.6, 25.0), (6.6, 26.0), (5.6, 36.6)], h=1.8, seed=5)
    stone_wall([(4.0, 37.6), (19.8, 37.4)], h=1.8, seed=9)
    stone_wall([(34.6, 34.6), (41.4, 38.4)], h=1.7, seed=6)
    stone_wall([(48.4, 38.4), (61.0, 36.0)], h=1.7, seed=7)
    for x, y in ((44.9, -44.0), (51.6, -44.6)):                   # the side gate's posts
        cyl('kamien', (x, y, -0.3), 1.0, 3.4, 6, 0.85)
        cyl('kamien2', (x, y, 3.1), 1.15, 0.4, 6, 0.9)
        blob('lisc', (x, y, 3.9), (0.9, 0.9, 0.6), int(x), 7)
        blob('kwiat2', (x + 0.3, y - 0.3, 4.3), (0.5, 0.5, 0.4), int(x), 6)
    hedge([(58.0, -45.5), (69.0, -40.0), (70.0, -24.0), (70.5, 9.0)], seed=1)
    hedge([(70.5, 21.0), (62.0, 34.0)], seed=3)
    hedge([(-54.5, -39.5), (-61.0, -31.0), (-64.5, -22.5)], seed=4)
    hedge([(-70.5, 14.0), (-70.0, 30.0)], seed=5)
    wattle((-70.2, -0.6), (-68.6, -7.0))
    for k, (x, y, s) in enumerate(((-12.6, -29.6, 1.3), (54.6, -21.5, 1.5), (49.6, 33.6, 1.4), (66.0, 24.0, 1.8), 
                                   (-46.0, -42.5, 1.6), (-67.0, 21.0, 1.6), (-22.6, 40.0, 1.4), (-23.6, 9.4, 1.2), (22.0, 23.6, 0.9), (43.8, -21.6, 1.1))):
        bush(x, y, s, 700 + k, 'zywoplot2' if k % 2 else 'zywoplot')
    for k, (x, y) in enumerate(((49.5, -24.4), (-9.2, 3.2), (-40.6, -17.6), (52.0, 9.5), (-14.6, -30.6), (31.4, -22.6), (-6.4, -40.8),
                                (10.4, 28.4), (-15.6, 24.6), (13.0, 14.0))):
        if trod(x, y) > 1.2:
            flowers(x, y, 8, 1.7, 20 + k)
    # orchards: behind the stone cottage, over the bank by the bridge, by the hay; low apple trees with fruit
    for k, (x, y, s) in enumerate(((-39.4, -44.2, 0.8), (-34.0, -45.6, 0.72), (11.4, 32.4, 0.85), (17.0, 31.6, 0.7), (-66.0, -14.6, 0.85), (64.5, 29.0, 1.0))):
        apple_tree(x, y, s, k)
    crate((13.6, 28.8, 0.75), 1.5, 0.3)
    for dx, dy in ((-0.3, -0.25), (0.35, 0.2), (-0.2, 0.4)):
        blob('jablko', (13.6 + dx, 28.8 + dy, 1.62), (0.33, 0.33, 0.3), 3, 6)
    # behind the houses: ivy, a ladder, a trellis with roses, water butts under the eaves
    G = 'obejscia'
    backs()


def barrow(x, y, rz):
    """A handcart with three sacks."""
    with place((x, y, 0), rz=rz):
        boxr('deski2', -1.7, 1.7, -1.1, 1.1, 1.25, 1.5)
        for sy in (-1, 1):
            boxr('deski', -1.7, 1.7, sy * 1.1 - 0.08, sy * 1.1 + 0.08, 1.5, 2.1)
            cartwheel((0.5, sy * 1.4, 1.15), 1.15)
            beam('drewno', (-1.6, sy * 0.8, 1.35), (-4.0, sy * 0.7, 2.3), 0.2)
            boxr('belki', -1.5, -1.3, sy * 0.8 - 0.1, sy * 0.8 + 0.1, 0, 1.3)
        for k, (a, b_, z) in enumerate(((-0.8, -0.4, 1.5), (0.7, 0.35, 1.5), (0.9, -0.5, 1.5))):
            sack((a, b_, z), 0.75, (0, 0, k), 90 + k, ('worek', 'maka', 'worek2')[k])


def tub(x, y, seed, rich=False):
    """Half a barrel full of flowers; a rich one with open daisies and tulips."""
    cyl('beczka', (x, y, -0.1), 0.95, 1.35, 6, 1.1)
    blob('lisc', (x, y, 1.4), (1.15, 1.15, 0.6), seed, 8)
    if rich:
        for k in range(5):
            a = seed + k * 1.257
            c, s_ = math.cos(a), math.sin(a)
            if k % 2:
                daisy((x + 0.55 * c, y + 0.55 * s_, 2.02), 0.52, ('plotno', 'kwiat3')[k // 2], (-0.1 * s_, 0.1 * c))
            else:
                tulip((x + 0.42 * c, y + 0.42 * s_, 1.6), 0.95 + 0.12 * k, ('jablko', 'kwiat', 'kwiat2')[k // 2], (0.3 * c, 0.3 * s_))
        return
    for k in range(3):
        a = seed + k * 2.1
        blob(('kwiat2', 'kwiat', 'kwiat3')[(seed + k) % 3], (x + 0.62 * math.cos(a), y + 0.62 * math.sin(a), 1.85), (0.48, 0.48, 0.42), k, 5)


def apple_tree(x, y, s, k):
    limb('pien', (x, y, -0.3), (x + 0.5 * s, y, 5.4 * s), 0.65 * s, 0.4 * s, 5)
    for a, b_, q in ((-2.2, 0.6, 6.6), (2.4, -0.7, 6.8)):
        limb('pien', (x + 0.4 * s, y, 4.0 * s), (x + a * s, y + b_ * s, q * s), 0.32 * s, 0.2 * s, 4)
    L = ((0.4, 0, 8.6, 3.5), (-2.3, 0.8, 7.2, 2.6), (2.7, -0.8, 7.4, 2.7), (0.5, 2.1, 9.4, 2.3))
    for j, (dx, dy, dz, q) in enumerate(L):
        blob(('korona', 'korona2', 'korona', 'korona3')[j], (x + dx * s, y + dy * s, dz * s), (q * s, q * s, q * 0.8 * s), 800 + k * 7 + j, 11)
    for j in range(5):
        a = k + j * 2.4
        dx, dy, dz, q = L[j % 3]
        blob('jablko', (x + (dx + q * 0.86 * math.cos(a)) * s, y + (dy + q * 0.86 * math.sin(a)) * s, (dz - q * 0.34) * s), (0.36, 0.36, 0.36), j, 5)


def backs():
    def ivy(n, seed, x0, w=0.7):
        rr = random.Random(seed)
        for k in range(n):
            blob(('lisc', 'zywoplot2', 'mech')[k % 3], (x0 + rr.uniform(-w, w), -0.1, 0.9 + k * 1.1), (1.15 - k * 0.06, 0.4, 0.85), seed + k, 8)

    def trellis(w, h, seed):
        for k in range(4):
            fbox('stare', -w / 2 + k * w / 3 - 0.09, -w / 2 + k * w / 3 + 0.09, -0.35, -0.2, 0.1, h)
        for k in range(5):
            a = -w / 2 + (k + 0.5) * w / 5
            blob('lisc', (a, -0.45, 1.2 + (k * 7 % 5) * h * 0.17), (0.95, 0.35, 0.8), seed + k, 7)
            blob(('kwiat2', 'kwiat')[k % 2], (a + 0.2, -0.75, 1.5 + (k * 7 % 5) * h * 0.17), (0.4, 0.3, 0.36), k, 6)
    # (x, y, facing of the wall in degrees: local -y looks out)
    for (x, y), a, what in (((-23.5, -9.4), -86, 'bakery'), ((-28.9, -38.0), -100, 'stone'), ((65.5, -4.6), 92, 'ell'), ((56.0, 29.0), 132, 'tall'), ((-51.2, -34.4), -52, 'turf')):
        with place((x, y, 0), rz=math.radians(a)):
            if what == 'bakery':                                 # the baker's wood under the windows
                with place((-0.4, -1.5, 0)):
                    woodpile(0, 0, 0, 6, 3, 2.2)
                barrel((5.4, -1.4, 0), 2.8, 1.05)
            elif what == 'stone':
                ivy(5, 210, 5.6)
                barrel((3.2, -1.4, 0), 2.6, 1.0)
                boxr('stare', -5.0, -4.7, -0.9, -0.6, 0, 7.6)      # a ladder leaning flat on the wall
                boxr('stare', -3.6, -3.3, -0.9, -0.6, 0, 7.6)
                for k in range(6):
                    boxr('deski2', -4.7, -3.6, -0.85, -0.68, 0.9 + k * 1.15, 1.1 + k * 1.15)
            elif what == 'ell':
                trellis(4.6, 5.4, 220)
                barrel((-4.4, -1.3, 0), 2.8, 1.05)
            elif what == 'tall':
                ivy(6, 230, 3.6)
            else:
                with place((-5.0, 0, 0)):
                    trellis(3.6, 4.6, 240)


# ---------------------------------------------------------------- the ways in: the gate from the crossroads, the bridgehead
def pier(x, y, w, h, lamp=1.0):
    """A squared stone pier with a foot, quoins, a cap and a lantern box standing on it."""
    z = gz(x, y)
    with place((x, y, z)):
        lid('k_dark', (0, 0, 0.3), (w + 0.7, w + 0.7, 1.4))
        lid('kamien', (0, 0, h / 2 + 0.4), (w, w, h - 0.8))
        n = int(h / 1.5)
        for k in range(1, n):
            q = 0.5 if k % 2 else 0.32
            if h > 6 and k == n - 1:
                continue
            for sx in (-1, 1):
                lid(('kamien2', 'kraweznik')[k % 2], (sx * (w / 2 - q * w / 2 + 0.1), 0, 0.6 + k * 1.45), (q * w, w + 0.2, 0.95))
        lid('kamien2', (0, 0, h + 0.2), (w + 0.7, w + 0.7, 0.5))
        lid('kraweznik', (0, 0, h + 0.6), (w * 0.8, w * 0.8, 0.4))
        if lamp:
            lantern((0, 0, h + 0.8 + 0.58 * lamp), lamp)


GATE_Y, GATE_X = -43.3, 13.2


def gate():
    """The village gate: two stone piers 23.6 apart, over them a timber arch under its own shingle roof with the
    village's sign, a mill wheel of seven spokes and two ears of wheat; roses climb one pier."""
    global G
    G = 'brama'
    cx = road_x(GATE_Y)
    with place((cx, GATE_Y, 0)):
        for sx in (-1, 1):
            pier(sx * GATE_X, 0, 2.8, 8.6, 0)
            for sy in (-1, 1):                                   # lanterns on brackets, one at each face of a pier
                boxr('metal', sx * GATE_X - 0.08, sx * GATE_X + 0.08, min(sy * 1.4, sy * 2.3), max(sy * 1.4, sy * 2.3), 7.0, 7.15)
                lantern((sx * GATE_X, sy * 2.2, 6.2), 0.9, light=sy < 0)
            boxr('belki', sx * GATE_X - 0.7, sx * GATE_X + 0.7, -1.0, 1.0, 9.4, 11.6)
        n = 10

        def arc(k, off=0.0):
            t = -1 + 2 * k / n
            return Vector((t * (GATE_X + 0.4), 0, 11.0 + 5.4 * math.cos(t * math.pi / 2) ** 0.8 + off if abs(t) < 0.999 else 11.0 + off))
        for k in range(n):
            a, b_ = arc(k), arc(k + 1)
            for sy in (-1, 1):                                   # carved wedges on the ribs, light and dark, proud by turns
                if k not in (4, 5):
                    for h in (0, 1):
                        p, q, w_ = a.lerp(b_, h / 2 + 0.03), a.lerp(b_, h / 2 + 0.47), 0.2 if h else 0.09
                        y0_, y1_ = sy * 1.09, sy * (1.1 + w_)
                        m = ('deski', 'drewno')[h]
                        lo, hi = -1.49 if h else -1.38, 0.3
                        F = [(p.x, y1_, p.z + lo), (q.x, y1_, q.z + lo), (q.x, y1_, q.z + hi), (p.x, y1_, p.z + hi)]
                        quad(m, F, (0, sy, 0))
                        quad(m, [F[0], F[1], (q.x, y0_, q.z + lo), (p.x, y0_, p.z + lo)], (0, 0, -1))
                        if h:                                    # its side towards the middle of the road
                            i, j, e, o_ = (1, 2, q, 1) if k < 5 else (0, 3, p, -1)
                            quad(m, [F[i], F[j], (e.x, y0_, e.z + hi), (e.x, y0_, e.z + lo)], (o_, 0, 0))
                if k in (2, 4, 6, 8):                            # an iron strap round the rib
                    y1_ = sy * 1.4
                    F = [(a.x - 0.2, y1_, a.z - 1.57), (a.x + 0.2, y1_, a.z - 1.57), (a.x + 0.2, y1_, a.z + 0.3), (a.x - 0.2, y1_, a.z + 0.3)]
                    quad('metal', F, (0, sy, 0))
                    for i, j, o_ in ((0, 1, (0, 0, -1)), (0, 3, (-1, 0, 0)), (1, 2, (1, 0, 0))):
                        quad('metal', [F[i], F[j], (F[j][0], sy * 0.6, F[j][2]), (F[i][0], sy * 0.6, F[i][2])], o_)
            for sy in (-1, 1):                                   # the two ribs, a boarded band between them
                for y_ in (-0.25, 0.25):
                    quad('belki', [(a.x, sy * 0.85 + y_, a.z - 1.5), (b_.x, sy * 0.85 + y_, b_.z - 1.5), (b_.x, sy * 0.85 + y_, b_.z + 0.4), (a.x, sy * 0.85 + y_, a.z + 0.4)], (0, y_, 0))
                quad('belki', [(a.x, sy * 0.85 - 0.25, a.z - 1.5), (b_.x, sy * 0.85 - 0.25, b_.z - 1.5), (b_.x, sy * 0.85 + 0.25, b_.z - 1.5), (a.x, sy * 0.85 + 0.25, a.z - 1.5)], (0, 0, -1))
            quad('deski2', [(a.x, -0.6, a.z - 1.2), (b_.x, -0.6, b_.z - 1.2), (b_.x, 0.6, b_.z - 1.2), (a.x, 0.6, a.z - 1.2)], (0, 0, -1))
        for sx in (-1, 1):                                       # knees from the piers into the ribs
            for sy in (-1, 1):
                p = arc(5 + sx * 3)
                beam('belki', (sx * (GATE_X - 1.4), sy * 0.85, 7.2), (p.x, sy * 0.85, p.z - 1.1), 0.45, 0.5)
        rr = random.Random(12)
        for k in range(n):                                       # the roof follows the arch
            a, b_ = arc(k), arc(k + 1)
            for sy in (-1, 1):
                m = RDZA[rr.choice((0, 0, 1, 2))]
                for (y0_, z0_), (y1_, z1_), lip in (((2.7, 0.0), (1.4, 1.25), 0.4), ((1.4, 1.25), (0, 2.7), 0.3)):
                    quad(m, [(a.x, sy * y0_, a.z + z0_ + lip), (b_.x, sy * y0_, b_.z + z0_ + lip), (b_.x, sy * y1_, b_.z + z1_), (a.x, sy * y1_, a.z + z1_)], (0, sy, 1))
                    quad('rdza3', [(a.x, sy * y0_, a.z + z0_ + lip), (b_.x, sy * y0_, b_.z + z0_ + lip), (b_.x, sy * y0_, b_.z + z0_ - 0.1), (a.x, sy * y0_, a.z + z0_ - 0.1)], (0, sy, 0))
                quad('belki', [(a.x, sy * 2.7, a.z - 0.1), (b_.x, sy * 2.7, b_.z - 0.1), (b_.x, 0, b_.z + 0.5), (a.x, 0, a.z + 0.5)], (0, sy * 0.1, -1))
        for k, out in ((0, -1), (n, 1)):
            p = arc(k)
            quad('belki', [(p.x + out * 0.02, y, p.z + z) for y, z in ((-2.7, 0.0), (0, 0.6), (2.7, 0.0), (1.4, 1.5), (0, 2.75), (-1.4, 1.5))], (out, 0, 0))
        # the keystone and, standing off it on an iron axle, the village's sign: a carved mill wheel, on both sides; ears of wheat
        hull('kamien2', [(x, sy * y, z) for sy in (-1, 1) for x, y, z in ((-1.4, 1.34, 12.65), (1.4, 1.34, 12.65), (-2.45, 1.34, 16.35), (2.45, 1.34, 16.35))])
        for sy in (-1, 1):
            with place((0, sy * 1.34, 14.75), rz=0 if sy < 0 else math.pi):
                level('kraweznik', -1.45, 1.45, 0.2, -1.75, -1.3)
                n_, ro, ri, y0_, y1_ = 14, 1.72, 1.24, -0.42, -0.8       # local -y looks at the traveller
                C = lambda q, k, y: (q * math.cos(2 * math.pi * k / n_), y, q * math.sin(2 * math.pi * k / n_))
                for k in range(n_):
                    am = 2 * math.pi * (k + 0.5) / n_
                    c, s_ = math.cos(am), math.sin(am)
                    quad('deski', [C(ro, k, y1_), C(ro, k + 1, y1_), C(ri, k + 1, y1_), C(ri, k, y1_)], (0, -1, 0))
                    quad('drewno', [C(ro, k, y0_), C(ro, k + 1, y0_), C(ri, k + 1, y0_), C(ri, k, y0_)], (0, 1, 0))
                    quad('drewno', [C(ro, k, y1_), C(ro, k + 1, y1_), C(ro, k + 1, y0_), C(ro, k, y0_)], (c, 0, s_))
                    quad('drewno', [C(ri, k, y1_), C(ri, k + 1, y1_), C(ri, k + 1, y0_), C(ri, k, y0_)], (-c, 0, -s_))
                    if k % 2:                                    # paddles
                        with place(C(ro + 0.12, k + 0.5, (y0_ + y1_) / 2), ry=-am):
                            lid('belki', (0, 0, 0), (0.36, 0.5, 0.2))
                for k in range(7):
                    a = 2 * math.pi * (k + 0.25) / 7
                    tube('belki', (0.2 * math.cos(a), -0.6, 0.2 * math.sin(a)), (1.3 * math.cos(a), -0.6, 1.3 * math.sin(a)), 0.2, 0.2)
                cyl('metal', (0, 0.05, 0), 0.2, 1.1, 6, None, (math.pi / 2, 0, 0))
                cyl('kwiat', (0, -0.5, 0), 0.42, 0.45, 7, 0.3, (math.pi / 2, 0, 0))
                for sx in (-1, 1):                               # beside the stone, following the arch
                    wheat_ear((sx * 2.35, -0.02, 1.0), (sx * 1.0, 0, -0.13), (0, -1, 0), 3.0, 0.8)
        # roses up the west pier, tubs at both feet
        rr = random.Random(13)
        for k in range(9):
            a = -2.4 + k * 0.55
            r_ = 1.5 + 0.1 * (k % 2)
            x, y, z = -GATE_X + r_ * max(-0.95, min(0.95, 1.4 * math.cos(a))), r_ * max(-0.95, min(0.95, 1.4 * math.sin(a))), 1.2 + k * 1.05
            blob(('lisc', 'zywoplot2')[k % 2], (x, y, z), (0.95, 0.95, 0.85), 300 + k, 8)
            blob('kwiat2', (x * 1.0 + 0.5 * math.cos(a), y + 0.6 * math.sin(a), z + 0.3), (0.46, 0.46, 0.42), k, 6)
        tub(GATE_X - 2.9, -0.2, 71, True)
        tub(-GATE_X + 2.9, 0.2, 72, True)


def bridgehead():
    """The two piers where the street meets the timber bridge."""
    global G
    G = 'brama'
    for x in (-13.2, 3.4):
        pier(x, 37.6, 2.2, 4.4, 1.15)
    tub(-13.6, 34.6, 74)
    tub(3.8, 34.4, 75)


# ---------------------------------------------------------------- life on the street: a stall, hens, pennants
def life():
    global G
    G = 'brama'
    # the greengrocer's stall by the street: counter with crates, a striped cloth on four posts
    with place((-1.6, -27.4, 0), rz=math.radians(78)):
        for sx in (-1, 1):
            boxr('belki', sx * 3.6 - 0.16, sx * 3.6 + 0.16, -1.95, -1.65, 0, 6.6)
            boxr('belki', sx * 3.6 - 0.16, sx * 3.6 + 0.16, 1.65, 1.95, 0, 7.9)
        boxr('deski', -3.9, 3.9, -1.9, 0.2, 2.7, 3.0)
        quad('okiennice', [(-3.8, -1.75, 0.5), (3.8, -1.75, 0.5), (3.8, -1.75, 2.7), (-3.8, -1.75, 2.7)], (0, -1, 0))
        boxr('deski2', -3.7, 3.7, 0.0, 0.2, 0.1, 2.7)
        n = 6
        for k in range(n):
            xa, xb = -4.3 + k * 8.6 / n, -4.3 + (k + 1) * 8.6 / n
            m = 'plotno' if k % 2 else 'obrus'
            top = [(xa, -2.8, 6.4), (xb, -2.8, 6.4), (xb, 0.4, 8.0), (xa, 0.4, 8.0)]
            quad(m, top, (0, -0.4, 1))
            quad(m, [(x, y, z - 0.05) for x, y, z in top], (0, 0, -1))
            top = [(xa, 2.3, 7.7), (xb, 2.3, 7.7), (xb, 0.4, 8.0), (xa, 0.4, 8.0)]
            quad(m, top, (0, 0.4, 1))
            quad(m, [(x, y, z - 0.05) for x, y, z in top], (0, 0, -1))
            for sy in (-1, 1):                                   # the scalloped hem
                quad(m, [(xa, -2.8, 6.4), (xb, -2.8, 6.4), (xb - 0.25, -2.85, 5.75), ((xa + xb) / 2, -2.85, 5.55), (xa + 0.25, -2.85, 5.75)], (0, sy, 0))
        rr = random.Random(14)
        for k, (x, m, s) in enumerate(((-2.7, 'jablko', 0.4), (-0.9, 'kapusta', 0.5), (0.9, 'dynia', 0.5), (2.7, 'chleb', 0.45))):
            with place((x, -0.95, 3.0), rx=0.25):
                lid('wiklina', (0, 0, 0.32), (1.6, 1.5, 0.64))
                if m == 'chleb':                                  # long loaves on end in their basket, a round one before them
                    for a, b_, q in ((-0.45, 0.2, 0.2), (0.05, 0.3, -0.1), (0.5, 0.15, -0.25)):
                        with place((a, b_, 1.0), rx=math.pi / 2 - 0.3):
                            long_loaf((0, 0, -0.14), 1.6, 0.27, math.pi / 2 + q, 'chleb2' if a > 0.4 else 'chleb')
                    blob('chleb2', (0.0, -0.36, 0.72), (0.5, 0.36, 0.3), 5, 8)
                    continue
                for a, b_ in ((-0.35, -0.3), (0.35, -0.29), (-0.34, 0.3), (0.35, 0.3), (0, 0)):
                    blob(m, (a, b_, 0.76 + (0.24 if a == 0 else 0)), (s * 0.9, s * 0.88, s * 0.8), k, 7)
        lantern((3.1, -1.2, 4.0), 0.0001 + 0.55, light=False)
        # a bucket of cut flowers by the counter's foot
        cyl('drewno', (-4.7, -1.3, 0.05), 0.62, 1.15, 7, 0.8)
        blob('lisc', (-4.7, -1.3, 1.25), (0.8, 0.8, 0.4), 6, 8)
        for k in range(6):
            a = k * 1.05
            c, s_ = math.cos(a), math.sin(a)
            if k % 2:
                daisy((-4.7 + 0.5 * c, -1.3 + 0.5 * s_, 1.72), 0.44, ('plotno', 'kwiat2', 'kwiat')[k // 2], (-0.1 * s_, 0.1 * c), 'dynia')
            else:
                tulip((-4.7 + 0.3 * c, -1.3 + 0.3 * s_, 1.3), 1.0, ('jablko', 'kwiat3', 'kwiat')[k // 2], (0.28 * c, 0.28 * s_), 0.2)
        crate((-2.6, 3.0, 0.9), 1.7, 0.2)
        crate((-0.6, 3.1, 0.75), 1.5, -0.3)
    for k, (x, y, rz) in enumerate(((-6.4, -24.4, 0.6), (-8.4, -31.2, 2.4), (-5.4, 7.2, 4.0), (-50.4, 6.2, 1.2))):
        hen(x, y, rz, k)
    # pennants over the street, from the bakery's gable to the round cottage's eave
    mast((22.4, 26.4, 13.2), (1.0, 1.0))
    h = surface((0, -0.6, 15.95), (-1, 0, 0))
    print('  eye on the eaves', tuple(round(q, 2) for q in h))
    box('metal', (h.x, h.y, h.z), (0.24, 0.5, 0.5))
    cyl('metal', (h.x + 0.3, h.y, h.z - 0.16), 0.24, 0.32, 6)
    pennants((h.x + 0.3, h.y, h.z), (22.4, 26.4, 13.2), 1.3, 13)


def hen(x, y, rz, k):
    m = ('ges', 'rdza2', 'chleb2')[k % 3]
    with place((x, y, gz(x, y)), rz=rz):
        blob(m, (0, 0, 0.72), (0.62, 0.42, 0.42), k, 8)
        hull(m, [(-0.4, dy, 0.8) for dy in (-0.18, 0.18)] + [(-0.95, 0, 1.35), (-0.45, 0, 1.0)])
        hull(m, [(0.25, dy, 0.8) for dy in (-0.2, 0.2)] + [(0.55, dy, 1.4) for dy in (-0.12, 0.12)] + [(0.7, 0, 1.2)])
        hull('obrus', [(0.4, 0, 1.4), (0.66, 0, 1.4), (0.42, 0, 1.62), (0.6, 0.06, 1.58)])
        hull('dziob', [(0.6, dy, 1.24) for dy in (-0.07, 0.07)] + [(0.6, 0, 1.36), (0.86, 0, 1.24)])
        for sy in (-1, 1):
            quad('dziob', [(0, sy * 0.15 - 0.05, 0.1), (0, sy * 0.15 + 0.05, 0.1), (0, sy * 0.15 + 0.05, 0.4), (0, sy * 0.15 - 0.05, 0.4)], (1, 0, 0))


def pennants(a, b_, sag, n):
    string(a, b_, sag, 8, bulbs=False, light=False)
    d = (Vector(b_) - Vector(a)).normalized()
    P = [Vector(a).lerp(Vector(b_), t) - Vector((0, 0, sag * 4 * t * (1 - t))) for t in [(k + 0.5) / n for k in range(n)]]
    for k, p in enumerate(P):
        m = ('obrus', 'kwiat', 'okiennice', 'plotno')[k % 4]
        for s in (-1, 1):
            quad(m, [(p.x - d.x * 0.7, p.y - d.y * 0.7, p.z), (p.x + d.x * 0.7, p.y + d.y * 0.7, p.z), (p.x, p.y, p.z - 1.7)], (d.y * s, -d.x * s, 0))


def cartwheel(c, r):
    """Cart wheel in the XZ plane with five spokes."""
    M = mtx(c, (math.pi / 2, 0, 0))
    n = 7
    for i in range(n):
        a0, a1 = 2 * math.pi * i / n, 2 * math.pi * (i + 1) / n
        P = {(e, d, z): M @ Vector(((r - d) * math.cos(a), (r - d) * math.sin(a), z)) for e, a in enumerate((a0, a1)) for d in (0, 0.3) for z in (-0.16, 0.16)}
        o_ = M.to_3x3() @ Vector((math.cos((a0 + a1) / 2), math.sin((a0 + a1) / 2), 0))
        ax = M.to_3x3() @ Vector((0, 0, 1))
        for z in (-0.16, 0.16):
            quad('drewno', [P[0, 0, z], P[1, 0, z], P[1, 0.3, z], P[0, 0.3, z]], ax * z)
        for d, q in ((0, 1), (0.3, -1)):
            quad('drewno', [P[0, d, -0.16], P[1, d, -0.16], P[1, d, 0.16], P[0, d, 0.16]], o_ * q)
    for i in range(5):
        a = 2 * math.pi * (i + 0.3) / 5
        old = M @ Vector((0.2 * math.cos(a), 0.2 * math.sin(a), 0)), M @ Vector(((r - 0.2) * math.cos(a), (r - 0.2) * math.sin(a), 0))
        limb('belki', old[0], old[1], 0.13, 0.13, 3)
    hull('belki', [(0.36 * math.cos(2 * math.pi * i / 6), 0.36 * math.sin(2 * math.pi * i / 6), dz) for i in range(6) for dz in (-0.3, 0.3)], M)


# ---------------------------------------------------------------- the washing jetty, the boat, the ducks
def jetty():
    global G
    G = 'pomost'
    D = WATER + 1.0
    # steps down the bank
    for k in range(7):
        y = 38.6 + k * 1.7
        boxr('kamien2' if k % 2 else 'kamien', 42.2, 47.8, y, y + 1.8, -0.35 - k * 0.42 - 1.4, 0.05 - k * 0.42)
    x0, x1, y0, y1 = 40.0, 52.0, 50.0, 62.5
    boxr('deski', x0, x1, y0, y1, D - 0.35, D)
    for k in range(6):
        quad('deski2', [(x0, y0 + 0.4 + k * 2.1, D + 0.07), (x1, y0 + 0.4 + k * 2.1, D + 0.07), (x1, y0 + 1.3 + k * 2.1, D + 0.07), (x0, y0 + 1.3 + k * 2.1, D + 0.07)], (0, 0, 1))
    for x in (x0 + 0.4, x1 - 0.4):
        for y in (y0 + 0.8, 56.4, y1 - 0.4):
            cyl('mokry', (x, y, -9.0), 0.45, D + 9.0 + (1.6 if y > 60 else 0), 6)
    # the wash-house: four posts and a mossy roof over the washing stones
    px0, px1, py0, py1 = 41.0, 51.0, 53.4, 61.4
    for x in (px0, px1):
        for y in (py0, py1):
            boxr('belki', x - 0.28, x + 0.28, y - 0.28, y + 0.28, D, D + 7.2)
    roof(px0 - 0.4, px1 + 0.4, (py0 - 0.4, D + 7.2), ((py0 + py1) / 2, D + 12.6), (py1 + 0.4, D + 7.2), DARN, rows=3, segs=4, sag=0.8, ov=1.4, seed=45, gable='deski2', th=0.6, ridge='mech')
    for y in (py0 - 0.05, py1 + 0.05):
        boxr('belki', px0 - 0.4, px1 + 0.4, y - 0.3, y + 0.3, D + 6.7, D + 7.3)
    lantern((px0 + 0.0, py0 - 0.75, D + 5.2), 0.85)
    boxr('metal', px0 - 0.06, px0 + 0.06, py0 - 0.75, py0, D + 6.0, D + 6.15)
    for k in range(3):                             # washing boards at the edge, sloping to the water
        x = 43.2 + k * 2.9
        hull('kamien2', [(x + dx, y, z) for dx in (-0.95, 0.95) for y, z in ((y1 - 2.2, D), (y1 - 2.2, D + 1.3), (y1 - 0.1, D), (y1 - 0.1, D + 0.35))])
        if k != 1:
            blob('plotno' if k else 'plotno2', (x, y1 - 1.5, D + 1.15), (0.8, 0.6, 0.3), k, 9)
    for k, (x, y, m) in enumerate(((49.6, 56.0, 'plotno'), (42.6, 55.4, 'plotno2'))):
        cyl('wiklina', (x, y, D), 0.85, 1.0, 8, 1.05)
        blob(m, (x, y, D + 1.1), (0.85, 0.85, 0.45), k, 8)
    # sheets drying on a line on the bank
    a, b_ = (52.0, 41.6), (62.6, 40.0)
    for p in (a, b_):
        cyl('belki', (p[0], p[1], -1.6), 0.22, 7.6, 5, 0.16)
    string((a[0], a[1], 5.6), (b_[0], b_[1], 5.4), 0.5, 6, bulbs=False, light=False)
    for k, (t, w, h, m) in enumerate(((0.2, 2.2, 3.2, 'plotno'), (0.46, 1.6, 2.4, 'plotno2'), (0.72, 2.4, 3.3, 'plotno'))):
        c = Vector((a[0] + (b_[0] - a[0]) * t, a[1] + (b_[1] - a[1]) * t, 5.05))
        with place(tuple(c), rz=math.atan2(b_[1] - a[1], b_[0] - a[0])):
            hull(m, [(sx * w / 2 * q, dy + yy, z) for sx in (-1, 1) for q, yy, z in ((1, 0, 0), (0.94, 0.35, -h)) for dy in (-0.05, 0.05)])
    # a rowing boat moored below the jetty
    with place((57.6, 58.6, WATER), rz=0.2):
        n = [(-3.8, 0.9), (-1.6, 1.5), (1.4, 1.5), (4.4, 0.05)]
        for sy in (-1, 1):
            for (xa, wa), (xb, wb) in zip(n[:-1], n[1:]):
                quad('drewno', [(xa, sy * wa, 1.1), (xb, sy * wb, 1.1 + (0.5 if xb > 4 else 0)), (xb * 0.92, sy * wb * 0.6, -0.5), (xa * 0.92, sy * wa * 0.6, -0.5)], (0, sy, 0))
                quad('deski2', [(xa, sy * wa * 0.94, 1.1), (xb, sy * wb * 0.94, 1.1 + (0.5 if xb > 4 else 0)), (xb * 0.92, sy * wb * 0.55, 0.0), (xa * 0.92, sy * wa * 0.55, 0.0)], (0, -sy, 0.2))
        quad('drewno', [(-3.8, -0.9, 1.1), (-3.8, 0.9, 1.1), (-3.5, 0.55, -0.5), (-3.5, -0.55, -0.5)], (-1, 0, 0))
        quad('deski2', [(-3.6, -0.6, 0.15), (-1.6, -1.0, 0.15), (1.4, -1.0, 0.15), (4.0, 0, 0.15), (1.4, 1.0, 0.15), (-1.6, 1.0, 0.15), (-3.6, 0.6, 0.15)], (0, 0, 1))
        for x in (-1.8, 1.2):
            boxr('deski', x - 0.4, x + 0.4, -1.35, 1.35, 0.7, 0.85)
        beam('stare', (-2.6, 0.6, 0.95), (3.4, 1.0, 1.25), 0.18)
    # ducks' house on the bank with a ramp to the water
    with place((26.5, 44.6, 0), rz=math.radians(172)):
        for sx in (-1, 1):
            for sy in (-1, 1):
                boxr('belki', sx * 1.8 - 0.2, sx * 1.8 + 0.2, sy * 1.4 - 0.2, sy * 1.4 + 0.2, -4.2, 0.2)
        boxr('deski', -2.2, 2.2, -1.8, 1.8, 0.0, 3.0)
        with place((0, -1.8, 0)):
            fbox('okiennice', -0.95, 0.95, -0.12, 0, 0.1, 2.3)
            quad('wnetrze', [(-0.6, -0.15, 0.2), (0.6, -0.15, 0.2), (0.6, -0.15, 1.5), (0, -0.15, 2.0), (-0.6, -0.15, 1.5)], (0, -1, 0))
        roof(-2.2, 2.2, (-1.8, 3.0), (0, 5.6), (1.8, 3.0), RDZA, rows=3, segs=2, sag=0.2, gov=0.7, ov=0.8, seed=46, gable='deski', th=0.35)
        hull('deski2', [(x, y, z) for x in (-0.8, 0.8) for y, z in ((-1.8, 0.05), (-1.8, 0.25), (-7.8, -4.1), (-7.8, -3.9))])
    with place((0, 0, WATER)):
        for k, (x, y, rz) in enumerate(((26.0, 57.0, 0.4), (29.4, 59.4, 0.9), (23.4, 60.4, 2.8), (32.4, 56.6, -0.3))):
            goose(x, y, rz, k, 'kaczka', 0.8, True)
    rr = random.Random(47)
    for k in range(14):                            # reeds
        x = rr.choice((rr.uniform(11, 21), rr.uniform(33, 38), rr.uniform(63, 70)))
        y = 50.6 + rr.uniform(-0.8, 2.2) + (x - 40) * 0.03
        cyl('mech' if k % 2 else 'trawa2', (x, y, -5.4), 0.28, rr.uniform(3.6, 5.4), 3, 0.03, (rr.uniform(-0.12, 0.12), rr.uniform(-0.12, 0.12), 0))


# ---------------------------------------------------------------- render-only context: the game's terrain, river, road
# the pads WPISY proposes: (x, y, rIn, rOut), all level with z 0
PADS = [(-46, 14, 18, 26), (-24, -22, 24, 32), (-51, -24, 15, 18.5), (-60, -8, 9, 14), (32, -8, 26, 34), (56, -28, 14, 22), (58, 14, 14, 20),
        (30, 26, 12, 16), (5, -52, 14, 20)]


def pad_mask(x, y):
    m = 0.0
    for px, py, a, b_ in PADS:
        d = math.hypot(x - px, y - py)
        t = min(1.0, max(0.0, (b_ - d) / (b_ - a)))
        m = max(m, t * t * (3 - 2 * t))
    return m


def pine(x, y, z, s, m):
    limb('c_trunk', (x, y, z - 0.5), (x, y, z + 3 * s), 0.5 * s, 0.4 * s, 5)
    for k in range(4):
        cyl(m, (x, y, z + (2.5 + k * 3.0) * s), (4.2 - k * 0.9) * s, 4.2 * s, 7, 0.4 * s)


def round_tree(x, y, z, s, seed):
    limb('c_trunk', (x, y, z - 0.5), (x, y, z + 6 * s), 0.7 * s, 0.45 * s, 5)
    blob('c_tree3', (x, y, z + 9 * s), (4.6 * s, 4.4 * s, 3.8 * s), seed, 14)
    blob('c_tree', (x + 1.8 * s, y + 1.0 * s, z + 11.4 * s), (3.0 * s, 2.8 * s, 2.5 * s), seed + 1, 12)


def terrain_ctx(T, near):
    nx = int(round((T['x1'] - T['x0']) / T['st'])) + 1
    ny = int(round((T['y1'] - T['y0']) / T['st'])) + 1
    d = T['d']
    rr = random.Random(6)

    def at(i, j):
        k = (j * nx + i) * 3
        x, y = T['x0'] + i * T['st'], T['y0'] + j * T['st']
        h = d[k]
        if near and d[k + 1] == 99:
            h *= 1 - pad_mask(x, y)
        if near:
            h -= 0.06
        return x, y, h, d[k + 1], d[k + 2]
    b = {m: BM.setdefault('ctx', {}).setdefault(m, bmesh.new()) for m in ('c_grass', 'c_grass2', 'c_grass3', 'c_road', 'c_bed', 'c_water')}
    for j in range(ny - 1):
        for i in range(nx - 1):
            q = [at(i, j), at(i + 1, j), at(i + 1, j + 1), at(i, j + 1)]
            cx, cy = q[0][0] + T['st'] / 2, q[0][1] + T['st'] / 2
            if not near and -129 < cx < 129 and -129 < cy < 149:
                continue
            wet = [p for p in q if p[3] != 99]
            road = min(p[4] for p in q)
            if len(wet) >= 3 or min(p[2] for p in q) < -2.6:
                m = 'c_bed'
            elif road <= 0.01 and near:
                m = 'c_road'
            else:
                n = math.sin(cx * 0.07) + math.sin(cy * 0.09 + cx * 0.03) + rr.uniform(-0.3, 0.3)
                m = 'c_grass' if n > -0.4 else 'c_grass3'
                if n > 1.0:
                    m = 'c_grass2'
            dz = 0 if near else -0.5
            b[m].faces.new([b[m].verts.new((p[0], p[1], p[2] + dz)) for p in q])
            if wet:
                w = sum(p[3] for p in wet) / len(wet)
                b['c_water'].faces.new([b['c_water'].verts.new((p[0], p[1], w)) for p in q])


def game_bridge():
    """Stand-in for Structures.woodBridge at the crossing (deck 4.64 over the map's 0 = z 0.74, 11 wide, 46 long)."""
    with place((-13.15, 62.23, 0.74), rz=math.atan2(0.9487, -0.3162) - math.pi / 2):
        boxr('c_plank', -5.5, 5.5, -23, 23, -0.6, 0)
        for k in range(24):
            boxr('c_beam', -5.5, 5.5, -22.6 + k * 1.95, -22.45 + k * 1.95, 0, 0.04)
        for s in (-1, 1):
            boxr('c_beam', s * 5.2 - 0.2, s * 5.2 + 0.2, -23, 23, 2.4, 2.8)
            boxr('c_beam', s * 4.5 - 0.4, s * 4.5 + 0.4, -23, 23, -1.6, -0.6)
            for k in range(4):
                y = -22.6 + k * 45.2 / 3
                boxr('c_beam', s * 5.2 - 0.25, s * 5.2 + 0.25, y - 0.25, y + 0.25, -0.3, 2.7)
                cyl('c_beam', (s * 4.5, y, -8.5), 0.45, 8, 6)


def context_scene():
    global G
    G = 'ctx'
    rr = random.Random(9)
    T = json.load(open(TEREN))
    terrain_ctx(T['near'], True)
    terrain_ctx(T['far'], False)
    game_bridge()
    F = T['far']
    nx = int(round((F['x1'] - F['x0']) / F['st'])) + 1

    def ground(x, y):
        i, j = int((x - F['x0']) / F['st']), int((y - F['y0']) / F['st'])
        return F['d'][(j * nx + i) * 3], F['d'][(j * nx + i) * 3 + 1], F['d'][(j * nx + i) * 3 + 2]
    for k, (x, y) in enumerate(T['trees']):
        if abs(x) < 540 and abs(y) < 540 and math.hypot(x, y) > 82:
            round_tree(x, y, ground(x, y)[0] - 0.6, rr.uniform(1.2, 1.7), 3100 + k)
    k = 0
    while k < 150:                                  # the filler's undergrowth stand-in, far from the cameras' lines
        a, d = rr.uniform(0, 6.283), rr.uniform(120, 520)
        x, y = d * math.cos(a), d * math.sin(a)
        h, w, r = ground(x, y)
        if w != 99 or r < 14 or h < -1:
            continue
        if any(math.hypot(x - c[0][0], y - c[0][1]) < 60 for c in SHOTS):
            continue
        if rr.random() < 0.55:
            pine(x, y, h - 0.5, rr.uniform(1.5, 2.6), ('c_tree', 'c_tree2')[k % 2])
        else:
            round_tree(x, y, h - 0.5, rr.uniform(1.1, 1.8), 3300 + k)
        k += 1
    poly = [(-6000, -6000, -7), (6000, -6000, -7), (6000, 6000, -7), (-6000, 6000, -7)]
    quad('c_hill2', poly, (0, 0, 1))
    for k in range(34):
        a = 2 * math.pi * k / 34 + rr.uniform(-0.06, 0.06)
        d = rr.uniform(620, 820)
        blob('c_hill' if k % 2 else 'c_hill2', (d * math.cos(a), d * math.sin(a), -12), (rr.uniform(110, 170), rr.uniform(90, 150), rr.uniform(32, 60)), 3000 + k, 18)
    for k in range(26):
        a = 2 * math.pi * k / 26 + rr.uniform(-0.08, 0.08)
        d = rr.uniform(1700, 2200)
        x, y, r, h = d * math.cos(a), d * math.sin(a), rr.uniform(240, 340), rr.uniform(170, 330)
        cyl('c_far' if k % 2 else 'c_far2', (x, y, -5), r, h, 6, 0.0, (0, 0, rr.uniform(0, 3)))
        if h > 230:
            t = 0.32
            cyl('c_snow', (x, y, -5 + h * (1 - t)), r * t * 1.03, h * t * 1.02, 6, 0.0, (0, 0, 0))
    for (fx, fy, fz, frz) in FIGS:
        with place((fx, fy, fz), rz=frz):
            boxr('c_man', -0.55, -0.05, -0.3, 0.3, 0, 2.2)
            boxr('c_man', 0.05, 0.55, -0.3, 0.3, 0, 2.2)
            boxr('c_man', -0.65, 0.65, -0.38, 0.38, 2.2, 4.0)
            boxr('c_man', -1.0, -0.68, -0.3, 0.3, 2.0, 3.9)
            boxr('c_man', 0.68, 1.0, -0.3, 0.3, 2.0, 3.9)
            box('c_man', (0, 0, 4.5), (0.8, 0.8, 1.0))


FIGS = [(14.0, -24.0, 0, 0.2), (-28.0, 14.0, 0, 1.6), (30.5, -3.5, 0, 2.4)]
SHOTS = [
    ((70, 158, 46), (-14, 12, 9), 34, 'PERSP'),         # 1 across the river: the mill, its wheels, the bridge
    ((-62, -122, 84), (-2, -2, 4), 30, 'PERSP'),         # 2 three quarters from above, the approach side
    ((12, -30, 14), (34, 8, 5), 26, 'PERSP'),            # 3 the green: the feast tables under the linden
    ((20.5, -66, 5.2), (0, 8, 15), 24, 'PERSP'),        # 4 player's eyes on the road by the junction
]

if arg('--cam'):                                        # previews: --cam "x,y,z,tx,ty,tz,lens/..."
    SHOTS = [(tuple(q[:3]), tuple(q[3:6]), q[6], 'PERSP') for q in ([float(v) for v in c.split(',')] for c in arg('--cam').split('/'))]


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
    if g.startswith('kolo_'):                     # a wheel turns about its axle
        x, y, r, _ = WHEELS[int(g[-1]) - 1]
        org = Vector((x, y, WATER + r - 1.7))
    bmesh.ops.translate(out, verts=out.verts, vec=-org)
    name = ('wies_' if g != 'ctx' else 'ctx_') + g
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
    stops = [(0.0, '#B9907E'), (0.04, '#9A93A8'), (0.12, '#5A6890'), (0.36, '#2A3560'), (1.0, '#141B33')]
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
    sc.cycles.transparent_max_bounces = 8
    sc.render.threads_mode = 'FIXED'
    sc.render.threads = 1
    sc.render.resolution_x, sc.render.resolution_y = 1280, 800
    sc.render.resolution_percentage = int(arg('--pct', '100'))
    sc.view_settings.view_transform = 'AgX'
    sc.view_settings.look = 'AgX - Medium High Contrast'
    sc.view_settings.exposure = float(arg('--exposure', '0.85'))
    setup_world()
    sun = bpy.data.objects.new('sun', bpy.data.lights.new('sun', 'SUN'))
    sun.data.energy = 2.4
    sun.data.color = (1.0, 0.6, 0.42)
    sun.data.angle = 0.05
    sun.rotation_euler = Euler((math.radians(70), 0, math.radians(-70)), 'XYZ')
    sun.visible_glossy = False
    sc.collection.objects.link(sun)
    fill = bpy.data.objects.new('fill', bpy.data.lights.new('fill', 'SUN'))
    fill.data.energy = 2.1
    fill.data.color = (0.55, 0.65, 1.0)
    fill.rotation_euler = Euler((math.radians(50), 0, math.radians(165)), 'XYZ')     # from the river side
    fill.visible_glossy = False
    sc.collection.objects.link(fill)
    for i, (p, wgt, col) in enumerate(LIGHTS):
        L = bpy.data.lights.new('pt%d' % i, 'POINT')
        L.energy = wgt
        L.color = col
        L.shadow_soft_size = 0.6 if wgt < 5000 else 3.0
        o = bpy.data.objects.new('pt%d' % i, L)
        o.location = p
        sc.collection.objects.link(o)
    cam = bpy.data.objects.new('cam', bpy.data.cameras.new('cam'))
    sc.collection.objects.link(cam)
    sc.camera = cam
    only = [int(c) for c in arg('--shots', '1234')]
    for i, (loc, tgt, lens, kind) in enumerate(SHOTS, 1):
        if i not in only:
            continue
        cam.location = loc
        look_at(cam, tgt)
        cam.data.type = kind
        cam.data.lens = lens
        cam.data.clip_end = 8000
        sc.render.filepath = os.path.join(OUT, '%s_%d.png' % (VER, i))
        bpy.ops.render.render(write_still=True)
        print('RENDER', sc.render.filepath)


def main():
    mill()
    wheel(0)
    wheel(1)
    mill_race()
    global G
    G = 'chaty_1'
    cottage_catslide()
    cottage_l()
    cottage_turf()
    G = 'chaty_2'
    cottage_tall()
    cottage_round()
    cottage_stair()
    bakery()
    linden()
    green()
    yards()
    gate()
    bridgehead()
    life()
    jetty()
    sc = bpy.context.scene
    model = bpy.data.collections.new('wies_mlynska')
    sc.collection.children.link(model)
    objs = []
    for g in sorted(BM):
        o = build_group(g, BM[g], model)
        objs.append(o)
        print('  %-18s %6d tris  %d mats' % (o.name, tris([o]), len(o.data.materials)))
    BM.clear()
    bpy.context.view_layer.update()
    if '--no-cull' not in argv:
        cull(objs)
    n = tris(objs)
    ref = marker(model)
    bpy.context.view_layer.update()
    vs = [(o.matrix_world @ v.co) for o in objs for v in o.data.vertices]
    print('TRIS', n, 'OBJECTS', len(objs), 'BBOX', [round(min(v[i] for v in vs), 1) for i in range(3)],
          [round(max(v[i] for v in vs), 1) for i in range(3)])
    print('LIGHTS', [tuple(round(c, 1) for c in p) for p, _, _ in LIGHTS])
    print('FX', FX)
    check_free(objs)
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
        build_group('ctx', BM['ctx'], ctxc)
        render_all()


# how large on a screen a face must be to count as seen, in steradians (5e-4: about 20 x 20 pixels); deep in a corner 4 times that
TINY = float(arg('--tiny', '5e-4'))
LEAST = float(arg('--least', '0.25'))                               # the share of rays that must get away for a face to stay


def cull(objs):
    """Faces nobody can see go: the back of a beam in a wall, the bottom of a post in the ground. From points just over a
    face rays leave over its half sphere; a ray is stopped by the front of another face or by the ground."""
    from mathutils.bvhtree import BVHTree
    solid = [o for o in objs if 'kolo_' not in o.name and 'podklad' not in o.name]
    V, F = [], []
    for o in solid:
        n0 = len(V)
        V += [o.matrix_world @ v.co for v in o.data.vertices]
        F += [tuple(n0 + i for i in p.vertices) for p in o.data.polygons]
    st = _G['st']
    for j in range(len(_G['rows']) - 1):                         # the terrain, half a stud lower than it is
        for i in range(len(_G['rows'][0]) - 1):
            q = [(i, j), (i + 1, j), (i + 1, j + 1), (i, j + 1)]
            z = [_G['rows'][b_][a] for a, b_ in q]
            if None in z:
                continue
            n0 = len(V)
            V += [Vector((_G['x'] + a * st, _G['y'] + b_ * st, h - 0.5)) for (a, b_), h in zip(q, z)]
            F.append((n0, n0 + 1, n0 + 2, n0 + 3))
    T = BVHTree.FromPolygons(V, F)
    dirs = []
    for k in range(90):                                          # a Fibonacci half sphere, the steep ones first
        z = 1 - (k + 0.5) / 90 * 0.985
        a = k * 2.399963
        dirs.append(Vector((math.sqrt(1 - z * z) * math.cos(a), math.sqrt(1 - z * z) * math.sin(a), z)))
    random.Random(1).shuffle(dirs)

    def free(p, d):
        for _ in range(12):
            hit, n, _i, _d = T.ray_cast(p, d, 400)
            if hit is None:
                return True
            if n.dot(d) > 0:
                return False
            p = hit + d * 1e-3
        return False
    # the eyes of the players on the ground (and a jump over it), every five studs, none in a house
    eyes = []
    for i in range(-18, 19):
        for j in range(-15, 13):
            for h in (5, 11):
                e = Vector((i * 5.0 + 0.7, j * 5.0 + 0.4, max(gz(i * 5.0, j * 5.0), WATER) + h))
                inside = 0
                for d in (Vector((1, 0.02, 0)), Vector((-1, 0.02, 0)), Vector((0.02, 1, 0)), Vector((0.02, -1, 0))):
                    hit, n, _i, _d = T.ray_cast(e, d, 60)
                    inside += hit is not None and n.dot(d) > 0
                if inside < 2:
                    eyes.append(e)

    def met(spots, n, area, least):
        """Somebody sees it, from two places at least and not as a speck."""
        times = 0
        for e in eyes:
            for p in spots:
                d = e - p
                far = d.length
                if d.dot(n) <= 0 or area * d.dot(n) / far ** 3 < least:
                    continue
                d /= far
                p, left = p + n * 0.012, far
                clear = False
                while True:
                    hit, m, _i, k = T.ray_cast(p, d, left)
                    if hit is None:
                        clear = True
                        break
                    if m.dot(d) > 0:
                        break
                    p, left = hit + d * 1e-3, left - k - 1e-3
                if clear:
                    times += 1
                    if times > 1:
                        return True
                    break
        return False
    gone = 0
    for o in solid:
        b = bmesh.new()
        b.from_mesh(o.data)
        dead = []
        for f in b.faces:
            n = (o.matrix_world.to_3x3() @ f.normal).normalized()
            q = n.to_track_quat('Z', 'Y')
            W = [o.matrix_world @ v.co for v in f.verts]
            c = sum(W, Vector()) / len(W)
            spots = [c] + [c.lerp(w, 0.93) for w in W] + [c.lerp((w + W[i - 1]) / 2, 0.93) for i, w in enumerate(W)]
            if abs(n.z) < 0.35 and any(k in o.data.materials[f.material_index].name for k in ('lupek', 'sliwka', 'rdza', 'gont')):
                continue                                         # the steps between the courses of a roof all stay
            big = f.calc_area() > 2.5
            if big:                                              # a wall between its timbers: every stud and a half of it
                for i in range(1, len(W) - 1):
                    k = max(2, int(max((W[i] - W[0]).length, (W[i + 1] - W[0]).length, (W[i + 1] - W[i]).length) / 1.3))
                    spots += [W[0] + (W[i] - W[0]) * ((a + 0.4) / (k + 1)) + (W[i + 1] - W[0]) * ((b_ + 0.4) / (k + 1))
                              for a in range(k + 1) for b_ in range(k + 1 - a)]
            need, seen = 0 if big else LEAST * len(dirs) * len(spots), 0
            for d in dirs:
                seen += sum(free(p + n * 0.012, q @ d) for p in spots)
                if seen > need:
                    break
            else:
                if seen == 0 or not met(spots[:9], n, f.calc_area(), TINY if seen > need / 5 else 4 * TINY):
                    dead.append(f)
        gone += sum(len(f.verts) - 2 for f in dead)
        bmesh.ops.delete(b, geom=dead, context='FACES')
        b.to_mesh(o.data)
        b.free()
    print('CULLED', gone)


def check_free(objs):
    """The game's road (10 wide), bridge (11 wide), the river past the race wall and the wagon stop stay free."""
    hit = {}
    for o in objs:
        for v in o.data.vertices:
            p = o.matrix_world @ v.co
            if abs(p.x - road_x(p.y)) * 0.95 < 5.6 and 0.75 < p.z < 11.5 and p.y > -72:
                hit.setdefault(('road', o.name), []).append(tuple(round(c, 1) for c in p))
            if abs(p.x - PAD[0]) < 8 and abs(p.y - PAD[1]) < 7.8 and 0.4 < p.z < 9:
                hit.setdefault(('pad', o.name), []).append(tuple(round(c, 1) for c in p))
            if math.hypot(p.x - 46.7, p.y + 52.3) < 5 and p.z > 0.4:
                hit.setdefault(('respawn', o.name), []).append(tuple(round(c, 1) for c in p))
            if p.y > 63.5 and p.z < 6:
                hit.setdefault(('river', o.name), []).append(tuple(round(c, 1) for c in p))
    for k, v in hit.items():
        print('NOT FREE', k, len(v), v[:3])
    print('FREE' if not hit else 'CHECK')


main()
