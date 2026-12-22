"""Grobowce Pustyni v01 (swiat.grobowce-pustyni): the necropolis of Spalone Pustkowia (lvl 45-70), a hunting ground.

The burial field of an invented ash-desert kingdom, half drowned in volcanic ash. From the south the old approach
road drops by a ramp into a sunken processional avenue (20 studs wide, 2.4 below the ground) between stone retaining
walls; ten beast-headed sentinels (an invented ash-drake head with ram horns and a crest, ember eyes on the ones
still whole) stand on plinths along it, most of them broken: headless, snapped at the waist with the torso lying on
the paving, or only feet on a plinth. Stairs lead up to the forecourt: a wide cracked paved plaza with an inlaid
seal-ring, stone-pedestal braziers glowing with embers and a ruined colonnade on both sides (standing columns, an
architrave, snapped and toppled columns as rows of drums). North of it the great stepped tomb (three tiers on a
podium, ~30 studs to the beacon brazier on its crown) with a pylon portal and a sealed basalt door carrying a cold
turquoise seal-ring glyph; two lying guardian beasts flank its stairs; a corner of the second tier has collapsed.
Three smaller stepped mausoleums with dark open doorways stand west, east and south-west (the south-west one half
collapsed). Obelisks with invented glyphs (rings, zigzags, chevrons, lenses, claws; nothing religious) stand or
lean half-buried in ash dunes; urns are scattered, and south-east lies the grave-robbers' abandoned dig: a pit down
to a buried lintel, a pole tripod hoist, ladder, ropes, shovel, pick, a lantern on a crate and the urns they
dragged out. West and east of the forecourt wide ash plains are left open for monster groups.

Units: 1 Blender unit = 1 stud. Origin = centre of the forecourt at ground level. The approach road comes from -Y
(game +Z). Blender Z up, the GLB is Y up. One object per element group (grob_<group>), each with its own material
slots, object origin = bottom centre; the 1-stud marker cube `world_desert_tombs_01__ref` sits at the scene origin.
The avenue is modelled 2.4 studs below 0: terrain must leave the rectangle x -11.6..11.6, y -72..-10 open (WPISY.md).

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
REF = 'world_desert_tombs_01'
PREFIX = 'grob_'

PAL = {
    # ash, dug earth
    'popiol': '#A8A097', 'popiol2': '#8E877F', 'popiol3': '#B5AEA4', 'popiol4': '#948D84', 'ziemia': '#6A5E52', 'ziemia2': '#7E7062',
    'szczelina': '#2A231E',
    # stone: sandstone of the tombs, carvings, scorch, basalt, the dark of the doorways
    'piaskowiec': '#B9A98D', 'piaskowiec2': '#A08F74', 'piaskowiec3': '#CDBD9E', 'rzezba': '#5E5042',
    'sadza': '#3A322C', 'wegiel': '#221D1B', 'wegiel2': '#332C28', 'bazalt': '#3E3D44', 'bazalt2': '#55535C', 'czern': '#0C0A09',
    'plyta': '#9C9282', 'plyta2': '#928878', 'plyta3': '#A69C8D',
    # embers, flames, the cold seal
    'zar': '#FF5A14', 'plomien': '#FF7A1E', 'plomien2': '#FFB04A', 'ogien': '#FFB35C', 'tur': '#6BE0FF',
    # bronze, wood, rope, cloth, urns
    'braz': '#8A6A44', 'metal': '#3A3836', 'drewno': '#7A6A58', 'belki': '#5A4C3E', 'deski': '#8E7E68',
    'kora': '#5E5246', 'lina': '#A8946C', 'worek': '#A8966E', 'plotno': '#CFC2A2', 'plotno2': '#B3A584',
    'dzban': '#A8603E', 'dzban2': '#C47C52', 'dzban_c': '#5A3426', 'alabaster': '#D8CFBC',
}
EMIT = {'zar': 2.6, 'plomien': 2.2, 'plomien2': 2.6, 'ogien': 4.0, 'tur': 1.6}
ROUGH = {'braz': 0.55, 'metal': 0.5, 'bazalt': 0.6, 'alabaster': 0.5}
METAL = {'braz': 0.25, 'metal': 0.5}
CTX = {'c_ash': '#8C857D', 'c_ash2': '#7E7870', 'c_ash3': '#9C958C', 'c_trail': '#77706A', 'c_rock': '#3E3C42',
       'c_rock2': '#4A474E', 'c_far': '#4A4258', 'c_far2': '#3A3448', 'c_volc': '#2E2729', 'c_lava': '#FF6A1F',
       'c_smoke': '#3E383E', 'c_smoke2': '#4A4248', 'c_dead': '#2A2320', 'c_man': '#3C4560'}
EMIT.update({'c_lava': 3.0})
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


def skull(c, s=1.0, rz=0.0, horns=True, seed=0, tilt=0.0):
    """Bleached horned animal skull lying on the sand (invented beast, no blood)."""
    with place(c, rz=rz, rx=tilt):
        hull('kosc', [(x * s, y * s, z * s) for x, y, z in
                      ((-0.7, -0.6, 0), (0.7, -0.6, 0), (-0.75, 0.6, 0), (0.75, 0.6, 0), (-0.65, -0.4, 0.95),
                       (0.65, -0.4, 0.95), (-0.6, 0.55, 0.9), (0.6, 0.55, 0.9), (-0.3, -2.0, 0.05), (0.3, -2.0, 0.05),
                       (-0.25, -1.9, 0.45), (0.25, -1.9, 0.45))])
        for sx in (-1, 1):
            box('oczodol', (sx * 0.42 * s, -0.62 * s, 0.6 * s), (0.36 * s, 0.12 * s, 0.32 * s), (0.3, 0, sx * 0.4))
            box('oczodol', (sx * 0.1 * s, -1.95 * s, 0.28 * s), (0.12 * s, 0.1 * s, 0.14 * s))
            if horns:
                p0 = Vector((sx * 0.6 * s, 0.3 * s, 0.8 * s))
                p1 = p0 + Vector((sx * 1.0 * s, 0.5 * s, 0.5 * s))
                p2 = p1 + Vector((sx * 0.6 * s, 0.9 * s, -0.2 * s))
                p3 = p2 + Vector((sx * -0.2 * s, 0.7 * s, -0.4 * s))
                limb('kosc2', p0, p1, 0.26 * s, 0.2 * s, 5)
                limb('kosc2', p1, p2, 0.2 * s, 0.13 * s, 5)
                limb('kosc2', p2, p3, 0.13 * s, 0.0, 4)


def ash_drift(c, L, W, h, rz, seed, m='popiol'):
    """Low asymmetric ash drift / dune: wide flat base, crest pushed to the lee side."""
    rr = random.Random(seed)
    pts = []
    for i in range(12):
        a = 2 * math.pi * i / 12
        k = rr.uniform(0.85, 1.08)
        pts.append((L * math.cos(a) * k, W * math.sin(a) * k, -0.25))
    for t in (-0.55, -0.2, 0.2, 0.55):
        pts.append((t * L, W * 0.35 + rr.uniform(-0.1, 0.1) * W, h * (1 - 1.2 * t * t) * rr.uniform(0.85, 1.0)))
    for t in (-0.75, 0.0, 0.7):
        pts.append((t * L, -W * 0.45, h * 0.35 * (1 - t * t)))
    for i in range(10):
        a = 2 * math.pi * i / 10
        pts.append((0.68 * L * math.cos(a), 0.6 * W * math.sin(a) + 0.1 * W, h * 0.5 * rr.uniform(0.9, 1.05)))
    hull(m, pts, mtx(c, (0, 0, rz)))


def thorn_bush(c, s, seed):
    rr = random.Random(seed)
    x, y, z = c
    for k in range(7):
        a = rr.uniform(0, 6.28)
        el = rr.uniform(0.5, 1.1)
        L = rr.uniform(1.6, 2.8) * s
        p1 = Vector((x + math.cos(a) * math.cos(el) * L, y + math.sin(a) * math.cos(el) * L, z + math.sin(el) * L))
        limb('wegiel2' if k % 2 else 'kora', (x, y, z), p1, 0.12 * s, 0.03, 4)
        p2 = p1 + Vector((math.cos(a + 0.8) * 0.9 * s, math.sin(a + 0.8) * 0.9 * s, 0.4 * s))
        beam('kora', p1, p2, 0.06)



# ---------------------------------------------------------------- layout constants
FLOOR = -2.4               # avenue paving level
AVX = 10.0                 # inner face of the avenue walls (|x|)
AVT = 1.6                  # wall thickness
AV_RAMP = -72.0            # south mouth of the ramp (ground level)
AV_S = -58.0               # foot of the ramp
AV_N = -15.0               # foot of the north stairs
FC_X, FC_Y = 27.0, 10.0    # forecourt half extents (x), y -10..10
PAVE = 0.15                # forecourt paving top


def V(*a):
    return Vector(a)


# ---------------------------------------------------------------- invented glyphs (no religious symbols)
def glyph(p, u, v, n, kind, s=1.0, m='rzezba', t=0.14):
    """Carved line glyph centred at p on a face (u right, v up, n out). Kinds: 0 hexagon ring with a chevron,
    1 zigzag, 2 chevrons, 3 triangle with a base bar, 4 seed (lens with a midline), 5 double wave, 6 claw strokes,
    7 double ring. No dots in rings or lenses (no sun or eye signs), nothing cross-shaped."""
    p, u, v, n = Vector(p), Vector(u), Vector(v), Vector(n)

    def P(a, b):
        return p + u * (a * s) + v * (b * s) + n * 0.04

    def quad(pts):
        q = [Vector(x) for x in pts]
        if ((q[1] - q[0]).cross(q[2] - q[1])).dot(n) < 0:
            q.reverse()
        poly(m, q)

    def L(a0, b0, a1, b1):
        A, B = P(a0, b0), P(a1, b1)
        d = (B - A).normalized()
        w = n.cross(d) * (t * s / 2)
        A, B = A - d * (t * s / 2), B + d * (t * s / 2)
        quad([A - w, B - w, B + w, A + w])

    def dot(a, b, r=0.11):
        quad([P(a - r, b - r), P(a + r, b - r), P(a + r, b + r), P(a - r, b + r)])

    def ring(r, k=8):
        for i in range(k):
            a0, a1 = 2 * math.pi * i / k, 2 * math.pi * (i + 1) / k
            L(r * math.cos(a0), r * math.sin(a0), r * math.cos(a1), r * math.sin(a1))

    kind %= 8
    if kind == 0:
        ring(0.45, 6)
        L(-0.22, -0.12, 0.0, 0.14)
        L(0.0, 0.14, 0.22, -0.12)
    elif kind == 1:
        pts = [(-0.5, -0.12), (-0.25, 0.18), (0.0, -0.12), (0.25, 0.18), (0.5, -0.12)]
        for a, b in zip(pts, pts[1:]):
            L(a[0], a[1], b[0], b[1])
    elif kind == 2:
        for k in range(3):
            b = 0.42 - k * 0.32
            L(-0.4, b, 0.0, b - 0.22)
            L(0.0, b - 0.22, 0.4, b)
    elif kind == 3:
        tri = [(-0.45, -0.36), (0.45, -0.36), (0.0, 0.42)]
        for i in range(3):
            L(*tri[i], *tri[(i + 1) % 3])
        L(-0.22, -0.16, 0.22, -0.16)
    elif kind == 4:
        for sb in (1, -1):
            pts = [(a, sb * 0.26 * math.cos(math.pi * a)) for a in (-0.5, -0.25, 0.0, 0.25, 0.5)]
            for a, b in zip(pts, pts[1:]):
                L(a[0], a[1], b[0], b[1])
        L(-0.3, 0.0, 0.3, 0.0)
    elif kind == 5:
        for b0 in (0.2, -0.2):
            pts = [(-0.5 + i * 0.25, b0 + (0.1 if i % 2 else -0.1)) for i in range(5)]
            for a, b in zip(pts, pts[1:]):
                L(a[0], a[1], b[0], b[1])
    elif kind == 6:
        for k in range(3):
            L(-0.42 + k * 0.32, -0.42, -0.18 + k * 0.32, 0.42)
    else:
        ring(0.45)
        ring(0.2, 6)


def glyph_row(p, u, v, n, kinds, s, step, m='rzezba'):
    p, u = Vector(p), Vector(u)
    w = (len(kinds) - 1) * step
    for i, k in enumerate(kinds):
        glyph(p + u * (-w / 2 + i * step), u, v, n, k, s, m)


FRONT = ((1, 0, 0), (0, 0, 1), (0, -1, 0))     # face pointing -Y: u, v, n


# ---------------------------------------------------------------- the invented guardian beast head
def drake_head(s=1.0, eyes='zar', m='piaskowiec', m2='piaskowiec2'):
    """Ash-drake head facing -Y from the neck top: long snout, heavy brows, ram horns curling back, a crest fin."""
    def S(pts):
        return [(x * s, y * s, z * s) for x, y, z in pts]

    hull(m, S([(-0.75, 0.8, 0), (0.75, 0.8, 0), (-0.8, 0.8, 1.5), (0.8, 0.8, 1.5), (-0.85, -0.5, 1.7), (0.85, -0.5, 1.7),
               (-0.75, -0.6, 0.3), (0.75, -0.6, 0.3), (-0.42, -2.3, 0.45), (0.42, -2.3, 0.45), (-0.36, -2.4, 1.05),
               (0.36, -2.4, 1.05), (0, -2.6, 0.75), (0, 0.2, 1.9)]))
    hull(m2, S([(-0.6, 0.4, -0.25), (0.6, 0.4, -0.25), (-0.55, 0.4, 0.3), (0.55, 0.4, 0.3), (-0.3, -2.1, 0.15),
                (0.3, -2.1, 0.15), (-0.28, -2.15, 0.45), (0.28, -2.15, 0.45)]))
    for sx in (-1, 1):
        box(eyes, (sx * 0.8 * s, -0.75 * s, 1.25 * s), (0.14 * s, 0.55 * s, 0.22 * s), (0, 0, -sx * 0.25))
        hull(m2, S([(sx * 0.45, -0.3, 1.62), (sx * 0.95, -0.3, 1.52), (sx * 0.45, -1.05, 1.48), (sx * 0.95, -0.95, 1.38),
                    (sx * 0.7, -0.55, 1.95)]))
        p0 = V(sx * 0.7, 0.5, 1.5) * s
        p1 = p0 + V(sx * 0.6, 0.9, 0.7) * s
        p2 = p1 + V(sx * 0.35, 1.0, -0.3) * s
        p3 = p2 + V(-sx * 0.1, 0.45, -0.85) * s
        limb(m2, p0, p1, 0.32 * s, 0.25 * s, 6)
        limb(m2, p1, p2, 0.25 * s, 0.16 * s, 6)
        limb(m2, p2, p3, 0.16 * s, 0.0, 5)
        box('rzezba', (sx * 0.2 * s, -2.45 * s, 0.88 * s), (0.14 * s, 0.08 * s, 0.1 * s))
    hull(m2, S([(-0.08, -0.7, 1.8), (0.08, -0.7, 1.8), (-0.08, 1.3, 1.35), (0.08, 1.3, 1.35), (0, -0.1, 2.55), (0, 0.9, 2.3)]))


# ---------------------------------------------------------------- avenue sentinels
def jagged_top(m, hx, hy, z0, z1, z2, seed, cx=0.0, cy=0.0):
    """Prism hx x hy from z0 with a broken top between z1 and z2."""
    rr = random.Random(seed)
    pts = [(cx + sx * hx, cy + sy * hy, z0) for sx in (-1, 1) for sy in (-1, 1)]
    for sx, sy in ((-1, -1), (0, -1), (1, -1), (1, 0), (1, 1), (0, 1), (-1, 1), (-1, 0)):
        pts.append((cx + sx * hx, cy + sy * hy, rr.uniform(z1, z2)))
    hull(m, pts)


def sentinel_base(stub, seed):
    """Plinth, feet, legs and kilt of a standing sentinel (local, facing -Y, origin at the plinth bottom)."""
    boxr('piaskowiec2', -1.9, 1.9, -1.9, 1.9, 0, 1.4)
    boxr('piaskowiec', -2.1, 2.1, -2.1, 2.1, 1.4, 1.8)
    glyph((0, -1.92, 0.72), *FRONT, kind=seed, s=0.85)
    z0 = 1.8
    for sx in (-1, 1):
        boxr('piaskowiec', sx * 0.6 - 0.42, sx * 0.6 + 0.42, -1.1, 0.4, z0, z0 + 0.5)
        if stub == 'feet':
            jagged_top('piaskowiec', 0.36, 0.4, z0 + 0.5, z0 + 0.9, z0 + 2.2, seed * 7 + sx, sx * 0.6, -0.2)
            continue
        hull('piaskowiec', [(sx * 0.6 + dx, -0.2 + dy, z0 + 0.5) for dx in (-0.36, 0.36) for dy in (-0.42, 0.42)]
             + [(sx * 0.6 + dx, -0.1 + dy, z0 + 3.2) for dx in (-0.32, 0.32) for dy in (-0.38, 0.38)])
    if stub == 'feet':
        return
    hull('piaskowiec2', [(sx * 1.25, sy * 0.78, z0 + 2.8) for sx in (-1, 1) for sy in (-1, 1)]
         + [(sx * 0.95, sy * 0.62, z0 + 4.6) for sx in (-1, 1) for sy in (-1, 1)] + [(0, -0.95, z0 + 3.0)])
    boxr('rzezba', -1.02, 1.02, -0.68, 0.68, z0 + 4.35, z0 + 4.75)
    # linen strips hanging from the belt
    for k, (dx, ln) in enumerate(((-0.4, 2.2), (0.35, 1.6))):
        box('plotno', (dx, -0.84, z0 + 4.4 - ln / 2), (0.32, 0.05, ln), (0.12, 0, 0.15 * (k * 2 - 1)))
    if stub == 'waist':
        jagged_top('piaskowiec', 0.95, 0.62, z0 + 4.75, z0 + 4.9, z0 + 6.3, seed * 13)


def sentinel_upper(eyes='zar', head=True, spear=True):
    """Torso, arms and head; origin at the waist."""
    hull('piaskowiec', [(sx * 0.95, sy * 0.62, 0) for sx in (-1, 1) for sy in (-1, 1)]
         + [(sx * 1.4, sy * 0.75, 2.4) for sx in (-1, 1) for sy in (-1, 1)]
         + [(sx * 1.7, sy * 0.7, 3.15) for sx in (-1, 1) for sy in (-1, 1)] + [(sx * 0.9, -0.86, 2.2) for sx in (-1, 1)])
    hull('piaskowiec2', [(1.85 * math.cos(a), 0.98 * math.sin(a), z) for a in [2 * math.pi * i / 10 for i in range(10)]
                         for z in (2.75, 3.25)])
    boxr('rzezba', -1.5, 1.5, -0.86, 0.8, 2.5, 2.72)
    cyl('piaskowiec', (0, 0, 3.1), 0.55, 1.0, 6)
    hull('piaskowiec2', [(sx * 0.9, y, 3.2) for sx in (-1, 1) for y in (0.45, 0.95)]
         + [(sx * 0.62, y, z) for sx in (-1, 1) for y, z in ((0.55, 5.3), (1.15, 4.9))])
    limb('piaskowiec', (1.75, 0, 2.95), (1.98, -0.1, 1.05), 0.5, 0.42, 6)
    limb('piaskowiec', (1.98, -0.1, 1.05), (2.0, -0.92, 0.2), 0.42, 0.36, 6)
    box('piaskowiec2', (2.0, -1.0, 0.1), (0.62, 0.62, 0.62))
    limb('piaskowiec', (-1.75, 0, 2.95), (-1.98, 0.0, 1.25), 0.5, 0.42, 6)
    limb('piaskowiec', (-1.98, 0.0, 1.25), (-0.6, -0.9, 1.9), 0.42, 0.36, 6)
    box('piaskowiec2', (-0.45, -0.95, 1.95), (0.62, 0.55, 0.62))
    if spear:
        limb('bazalt', (2.0, -1.0, -4.55), (2.0, -1.0, 5.6), 0.15, 0.13, 6)
        cyl('braz', (2.0, -1.0, 5.4), 0.22, 0.35, 6)
        hull('braz', [(2.0, -1.0, 5.75), (1.62, -1.0, 6.5), (2.38, -1.0, 6.5), (2.0, -1.0, 7.7), (2.0, -1.1, 6.5),
                      (2.0, -0.9, 6.5)])
    if head:
        with place((0, 0, 3.9)):
            drake_head(1.1, eyes)


def sentinel(state, seed):
    """state: full / headless / waist / feet. Local frame: facing -Y (into the avenue), x along the wall."""
    sentinel_base(state if state in ('waist', 'feet') else None, seed)
    z_w = 1.8 + 4.6
    if state in ('full', 'headless'):
        with place((0, 0, z_w)):
            sentinel_upper('zar' if state == 'full' else 'czern', head=state == 'full')
    if state == 'headless':
        with place((-1.6, -4.2, 0.95), rz=0.9, ry=1.35):
            drake_head(1.1, 'czern')
    if state in ('waist', 'feet'):
        # the upper body lies face-up on the paving, the spear snapped beside it
        with place((1.2, -4.6, 0.82), rz=-1.35 if seed % 2 else -1.75, rx=-math.pi / 2):
            sentinel_upper('czern', head=state == 'waist', spear=False)
        limb('bazalt', (-1.0, -2.6, 0.15), (4.5, -3.4, 0.15), 0.15, 0.13, 6)
        if state == 'feet':
            with place((-2.2, -6.2, 0.95), rz=2.4, ry=-1.3):
                drake_head(1.1, 'czern')
            jagged_top('piaskowiec2', 1.1, 0.7, 0.0, 0.9, 1.6, seed * 3, -3.6, -3.2)   # the kilt chunk


# ---------------------------------------------------------------- the sunken processional avenue
def slab(m, x0, x1, y0, y1, ztop, th, rr, split=False, rx=0.0):
    g = 0.09
    if split:
        # a diagonal crack: two pieces, the smaller one sunk and tilted
        t = rr.uniform(0.3, 0.7)
        xa = x0 + g + (x1 - x0 - 2 * g) * t
        xb = x0 + g + (x1 - x0 - 2 * g) * (1 - t)
        a = [(x0 + g, y0 + g), (xa - 0.06, y0 + g), (xb - 0.06, y1 - g), (x0 + g, y1 - g)]
        b = [(xa + 0.06, y0 + g), (x1 - g, y0 + g), (x1 - g, y1 - g), (xb + 0.06, y1 - g)]
        dz = rr.uniform(0.05, 0.14)
        hull(m, [(x, y, ztop - th) for x, y in a] + [(x, y, ztop + rr.uniform(-0.03, 0.02)) for x, y in a])
        hull(m, [(x, y, ztop - th - dz) for x, y in b] + [(x, y, ztop - dz + (0.08 if i == 1 else 0)) for i, (x, y) in enumerate(b)])
        return
    box(m, ((x0 + x1) / 2, (y0 + y1) / 2, ztop - th / 2 + rr.uniform(-0.04, 0.03)), (x1 - x0 - 2 * g, y1 - y0 - 2 * g, th),
        (rx + rr.uniform(-0.015, 0.015), rr.uniform(-0.015, 0.015), rr.uniform(-0.012, 0.012)))


STATUES = []   # (x, y, rz, state, seed)


def avenue():
    global G
    G = 'aleja'
    rr = random.Random(11)
    # dark bed under the paving (shows in the cracks and holes)
    boxr('szczelina', -AVX, AVX, AV_S, AV_N, FLOOR - 0.75, FLOOR - 0.25)
    cols = ((-10, -6, 'plyta'), (-6, -2, 'plyta2'), (-2, 2, 'bazalt2'), (2, 6, 'plyta2'), (6, 10, 'plyta'))
    rows = 12
    st = (AV_N - AV_S) / rows
    for j in range(rows):
        y0 = AV_S + j * st
        for x0, x1, m in cols:
            k = rr.random()
            if k < 0.05 and m != 'bazalt2':
                hull('popiol3', [(x0 + 0.3, y0 + 0.3, FLOOR - 0.3), (x1 - 0.3, y0 + 0.4, FLOOR - 0.3),
                                 (x0 + 0.4, y0 + st - 0.3, FLOOR - 0.3), (x1 - 0.4, y0 + st - 0.4, FLOOR - 0.3),
                                 ((x0 + x1) / 2, y0 + st / 2, FLOOR - 0.12)])
                continue
            mm = m if m == 'bazalt2' else rr.choice(('plyta', 'plyta2', 'plyta3'))
            slab(mm, x0, x1, y0, y0 + st, FLOOR, 0.35, rr, split=k > 0.82)
        if j % 3 == 1:      # inlaid glyph on the basalt runner
            glyph((0, y0 + st / 2, FLOOR - 0.03), (1, 0, 0), (0, 1, 0), (0, 0, 1), j, 1.3, 'piaskowiec3')
    # ramp from the road down into the avenue
    nR = 4
    stR = (AV_S - AV_RAMP) / nR
    ang = math.atan2(-FLOOR, AV_S - AV_RAMP)
    hull('szczelina', [(sx * AVX, AV_RAMP, -0.4) for sx in (-1, 1)] + [(sx * AVX, AV_S, FLOOR - 0.4) for sx in (-1, 1)]
         + [(sx * AVX, AV_RAMP, -0.8) for sx in (-1, 1)] + [(sx * AVX, AV_S, FLOOR - 0.8) for sx in (-1, 1)])
    for j in range(nR):
        y0 = AV_RAMP + j * stR
        zc = -(j + 0.5) / nR * (-FLOOR)
        for x0, x1, m in cols:
            mm = m if m == 'bazalt2' else rr.choice(('plyta', 'plyta2', 'plyta3'))
            box(mm, ((x0 + x1) / 2, y0 + stR / 2, zc - 0.17), (x1 - x0 - 0.18, stR / math.cos(ang) - 0.18, 0.35),
                (-ang + rr.uniform(-0.01, 0.01), rr.uniform(-0.015, 0.015), 0))
    # north stairs up to the forecourt
    n = 6
    for i in range(n):
        ya = AV_N + i * (-10 - AV_N) / n
        boxr('piaskowiec2' if i % 2 else 'piaskowiec', -AVX, AVX, ya, -10.0, FLOOR - 0.4, FLOOR + (i + 1) * (-FLOOR / n))
        boxr('rzezba', -AVX, AVX, ya - 0.05, ya + 0.08, FLOOR + (i + 1) * (-FLOOR / n) - 0.12, FLOOR + (i + 1) * (-FLOOR / n) - 0.02)
    # retaining walls: dark core + coursed blocks + coping, glyph plaques between the statues
    for sx in (-1, 1):
        xi, xo = sx * AVX, sx * (AVX + AVT)
        boxr('szczelina', min(xi, xo) + (0.15 if sx > 0 else 0), max(xi, xo) - (0.15 if sx < 0 else 0), AV_S, -10.0, FLOOR - 0.5, 0.3)
        for c, (z0, z1) in enumerate(((FLOOR - 0.4, -1.5), (-1.5, -0.6), (-0.6, 0.3))):
            y = AV_S
            while y < -10.0 - 0.5:
                L = min(rr.uniform(2.4, 4.4), -10.0 - y)
                if not (c == 2 and rr.random() < 0.07):
                    boxr('piaskowiec' if rr.random() < 0.6 else 'piaskowiec2', min(xi, xo), max(xi, xo),
                         y + 0.05, y + L - 0.05, z0 + 0.04, z1 - 0.04)
                y += L
        y = AV_S
        while y < -10.0 - 0.5:
            L = min(rr.uniform(3.0, 5.0), -10.0 - y)
            if rr.random() > 0.12:
                boxr('piaskowiec2', min(xi, xo) - 0.3, max(xi, xo) + 0.3, y + 0.04, y + L - 0.04, 0.3, 0.9)
            else:   # a fallen coping stone lying on the paving
                box('piaskowiec2', (sx * (AVX - 2.0), y + L / 2, FLOOR + 0.35), (2.0, L - 0.4, 0.6), (0.1, 0.15, rr.uniform(-0.5, 0.5)))
            y += L
        for k in range(4):
            yy = -49.5 + k * 9
            xa = xi - sx * 0.12
            boxr('piaskowiec3', min(xa, xi), max(xa, xi), yy - 1.5, yy + 1.5, -1.65, -0.35)
            with place((xi - sx * 0.12, yy, -1.0), rz=-sx * math.pi / 2):
                glyph_row((0, 0, 0), *FRONT, kinds=[k + 2 * sx, k + 3], s=0.9, step=1.25)
        # ramp walls: lower, stepping down to the mouth
        for j in range(4):
            y0 = AV_RAMP + j * stR
            zb = -(j + 1) / nR * (-FLOOR) - 0.4
            top = 0.3 + 0.15 * j
            boxr('piaskowiec' if j % 2 else 'piaskowiec2', min(xi, xo), max(xi, xo), y0 + 0.05, y0 + stR - 0.05, zb, top)
            boxr('piaskowiec2', min(xi, xo) - 0.25, max(xi, xo) + 0.25, y0 + 0.08, y0 + stR - 0.08, top, top + 0.45)
        # gate posts at the mouth
        px = sx * (AVX + AVT / 2)
        boxr('piaskowiec2', px - 1.7, px + 1.7, AV_RAMP - 3.2, AV_RAMP + 0.2, -0.3, 0.9)
        hull('piaskowiec', [(px + dx * 1.35, AV_RAMP - 1.5 + dy * 1.35, 0.9) for dx in (-1, 1) for dy in (-1, 1)]
             + [(px + dx * 1.0, AV_RAMP - 1.5 + dy * 1.0, 6.4) for dx in (-1, 1) for dy in (-1, 1)])
        boxr('piaskowiec2', px - 1.45, px + 1.45, AV_RAMP - 2.95, AV_RAMP - 0.05, 6.4, 7.1)
        if sx > 0:
            jagged_top('piaskowiec', 0.95, 0.95, 7.1, 7.3, 8.2, 5, px, AV_RAMP - 1.5)
        else:
            hull('piaskowiec', [(px + dx * 1.2, AV_RAMP - 1.5 + dy * 1.2, 7.1) for dx in (-1, 1) for dy in (-1, 1)]
                 + [(px, AV_RAMP - 1.5, 9.0)])
        glyph((px, AV_RAMP - 2.8, 4.2), *FRONT, kind=2 if sx < 0 else 6, s=1.3)
        glyph((px, AV_RAMP - 2.75, 2.3), *FRONT, kind=0 if sx < 0 else 3, s=1.1)
    # ash spilled in over the walls
    ash_drift((-7.0, -52.0, FLOOR), 4.5, 2.4, 0.8, 1.5, 71, 'popiol2')
    ash_drift((7.5, -31.0, FLOOR), 4.0, 2.2, 0.8, -1.6, 72, 'popiol3')


def statues():
    global G
    rr = random.Random(5)
    plan = {-1: ('full', 'headless', 'waist', 'full', 'feet'), 1: ('waist', 'full', 'feet', 'headless', 'full')}
    for sx in (-1, 1):
        G = 'straznicy_z' if sx < 0 else 'straznicy_w'
        for k, state in enumerate(plan[sx]):
            y = -54.0 + k * 9.0
            seed = k * 2 + (sx > 0)
            with place((sx * (AVX - 2.3), y, FLOOR - 0.05), rz=-sx * math.pi / 2 + rr.uniform(-0.04, 0.04)):
                sentinel(state, seed)
            STATUES.append((sx * (AVX - 2.3), y, state))


# ---------------------------------------------------------------- the forecourt and its colonnade
def drum(c, r, h, rot, m='piaskowiec'):
    cyl(m, c, r, h, 8, r * 0.97, rot)


def column(x, y, state, seed, z=PAVE):
    """state: full (12.6), broken (jagged at ~5-7), stub (plinth + one drum)."""
    rr = random.Random(seed)
    boxr('piaskowiec2', x - 1.45, x + 1.45, y - 1.45, y + 1.45, z, z + 0.8)
    n = {'full': 5, 'broken': 2, 'stub': 1}[state]
    zz = z + 0.8
    for k in range(n):
        drum((x, y, zz), 1.05, 2.0, (0, 0, rr.uniform(0, 0.4)), 'piaskowiec' if k % 2 == 0 else 'piaskowiec3')
        zz += 2.0
    if state == 'full':
        cyl('piaskowiec2', (x, y, zz), 1.05, 0.9, 8, 1.55)
        boxr('piaskowiec', x - 1.65, x + 1.65, y - 1.65, y + 1.65, zz + 0.9, zz + 1.5)
        boxr('rzezba', x - 1.66, x + 1.66, y - 1.66, y + 1.66, zz + 1.05, zz + 1.2)
        return zz + 1.5
    jag = [(x + 1.0 * math.cos(2 * math.pi * (i + 0.5) / 8), y + 1.0 * math.sin(2 * math.pi * (i + 0.5) / 8), zz + rr.uniform(0.1, 1.4))
           for i in range(8)]
    hull('piaskowiec', jag + [(x + 1.0 * math.cos(2 * math.pi * (i + 0.5) / 8), y + 1.0 * math.sin(2 * math.pi * (i + 0.5) / 8), zz)
                              for i in range(8)])
    return zz


def fallen_column(x, y, rz, n, seed, cap=True):
    """Toppled column: a row of drums rolled slightly apart, the capital at the end."""
    rr = random.Random(seed)
    d = V(math.cos(rz), math.sin(rz), 0)
    side = V(-d.y, d.x, 0)
    for k in range(n):
        p = V(x, y, 0) + d * (k * 2.15 + rr.uniform(0, 0.3)) + side * rr.uniform(-0.35, 0.35)
        rot = d.to_track_quat('Z', 'Y').to_euler()
        drum((p.x, p.y, 1.05), 1.05, 2.0, (rot.x, rot.y, rot.z + rr.uniform(-0.12, 0.12)), 'piaskowiec' if k % 2 == 0 else 'piaskowiec3')
    if cap:
        p = V(x, y, 0) + d * (n * 2.15 + 1.2)
        box('piaskowiec', (p.x, p.y, 1.2), (3.3, 3.3, 0.6), (0.25, 1.3, rz))
        cyl('piaskowiec2', (p.x - d.x * 0.5, p.y - d.y * 0.5, 1.0), 1.05, 0.9, 8, 1.55, (math.pi / 2 + 0.2, 0, rz - math.pi / 2))


def forecourt():
    global G
    G = 'dziedziniec'
    rr = random.Random(21)
    boxr('szczelina', -FC_X, FC_X, -FC_Y, FC_Y, -0.45, PAVE - 0.3)
    nx, ny = 12, 5
    sx_, sy_ = 2 * FC_X / nx, 2 * FC_Y / ny
    for i in range(nx):
        for j in range(ny):
            x0, y0 = -FC_X + i * sx_, -FC_Y + j * sy_
            k = rr.random()
            if k < 0.04:
                hull('popiol3', [(x0 + 0.4, y0 + 0.4, -0.25), (x0 + sx_ - 0.4, y0 + 0.5, -0.25), (x0 + 0.5, y0 + sy_ - 0.4, -0.25),
                                 (x0 + sx_ - 0.5, y0 + sy_ - 0.5, -0.25), (x0 + sx_ / 2, y0 + sy_ / 2, 0.05)])
                continue
            slab(rr.choice(('plyta', 'plyta2', 'plyta3', 'plyta3')), x0, x0 + sx_, y0, y0 + sy_, PAVE, 0.45, rr, split=k > 0.8)
    # inlaid seal-ring in the middle (three-fold: rings and outward chevrons)
    zi = PAVE + 0.06
    n = 18
    for i in range(n):
        if i == 7:
            continue        # one stone of the ring is missing
        a0, a1 = 2 * math.pi * (i + 0.06) / n, 2 * math.pi * (i + 0.94) / n
        hull('bazalt2', [(r * math.cos(a), r * math.sin(a), z) for r in (6.4, 7.8) for a in (a0, a1) for z in (PAVE - 0.05, zi)])
    for i in range(12):
        a0, a1 = 2 * math.pi * (i + 0.05) / 12, 2 * math.pi * (i + 0.95) / 12
        hull('piaskowiec3', [(r * math.cos(a), r * math.sin(a), z) for r in (3.9, 4.5) for a in (a0, a1) for z in (PAVE - 0.05, zi)])
    cyl('bazalt', (0, 0, PAVE - 0.05), 1.9, 0.13, 3, None, (0, 0, math.pi / 2))
    for k in range(3):
        a = math.pi / 2 + k * 2 * math.pi / 3
        d, s = V(math.cos(a), math.sin(a), 0), V(-math.sin(a), math.cos(a), 0)
        for r0 in (2.0, 5.2):
            tip = d * (r0 + 0.9)
            for sg in (-1, 1):
                beam('bazalt2' if r0 > 3 else 'piaskowiec3', d * r0 + s * (sg * 0.8) + V(0, 0, zi - 0.02), tip + V(0, 0, zi - 0.02), 0.1, 0.4)
    # kerb round the edges (open at the avenue stairs and the tomb steps)
    for sx in (-1, 1):
        x0, x1 = sorted((sx * 10.2, sx * (FC_X + 0.8)))
        boxr('piaskowiec2', x0, x1, FC_Y, FC_Y + 0.8, -0.3, PAVE + 0.25)
        x0, x1 = sorted((sx * (AVX + AVT), sx * (FC_X + 0.8)))
        boxr('piaskowiec2', x0, x1, -FC_Y - 0.8, -FC_Y, -0.3, PAVE + 0.25)
        x0, x1 = sorted((sx * FC_X, sx * (FC_X + 0.8)))
        boxr('piaskowiec2', x0, x1, -FC_Y, FC_Y, -0.3, PAVE + 0.25)


def colonnade():
    global G
    G = 'kolumny'
    cx = 24.0
    # east: two columns carrying an architrave, the third snapped with its drums rolled out east
    t1 = column(cx, -7, 'full', 1)
    column(cx, 0, 'full', 2)
    boxr('piaskowiec2', cx - 1.4, cx + 1.4, -8.8, 1.8, t1, t1 + 1.6)
    boxr('piaskowiec', cx - 1.55, cx + 1.55, -9.0, 2.0, t1 + 1.6, t1 + 2.1)
    with place((cx - 1.42, -3.5, t1 + 0.8), rz=math.pi / 2):
        glyph_row((0, 0, 0), *FRONT, kinds=[1, 0, 2, 0, 1], s=0.9, step=1.9)
    column(cx, 7, 'broken', 3)
    fallen_column(cx + 3.5, 9.5, 0.35, 3, 31)
    # west: a snapped column, a stub with the toppled shaft across the west plaza, and one whole column
    column(-cx, -7, 'broken', 4)
    column(-cx, 0, 'stub', 5)
    fallen_column(-cx - 3.0, -0.6, math.pi + 0.28, 4, 32)
    column(-cx, 7, 'full', 6)
    box('piaskowiec2', (-cx - 4.5, 12.0, 0.8), (10.4, 2.8, 1.6), (0.06, 0.0, 0.5))      # its fallen architrave
    with place((-cx - 4.5, 12.0, 0.8), rz=0.5):
        glyph_row((0, -1.42, 0.0), *FRONT, kinds=[2, 0, 1, 0, 2], s=0.8, step=1.8)
    # loose drums and blocks
    rr = random.Random(33)
    for x, y, rz in ((-31.0, 7.5, 0.4), (30.5, -9.0, 1.9), (-18.0, -13.0, 0.9)):
        drum((x, y, 1.05), 1.05, 2.0, (math.pi / 2, 0, rz), 'piaskowiec3')
    for k in range(6):
        x = rr.choice((-1, 1)) * rr.uniform(26, 33)
        y = rr.uniform(-12, 12)
        box('piaskowiec2', (x, y, 0.5), (rr.uniform(1.2, 2.2), rr.uniform(1.0, 1.6), rr.uniform(0.7, 1.1)),
            (rr.uniform(-0.2, 0.2), rr.uniform(-0.2, 0.2), rr.uniform(0, 3)))


# ---------------------------------------------------------------- braziers
def brazier(c, h=3.0, s=1.0, energy=420, tripod=False):
    x, y, z = c
    if tripod:
        for k in range(3):
            a = 2 * math.pi * k / 3 + 0.5
            limb('braz', (x + 1.3 * s * math.cos(a), y + 1.3 * s * math.sin(a), z), (x + 0.5 * s * math.cos(a), y + 0.5 * s * math.sin(a), z + h - 0.5 * s), 0.13 * s, 0.1 * s, 5)
        cyl('braz', (x, y, z + h * 0.45), 0.6 * s, 0.15, 6)
    else:
        cyl('piaskowiec2', (x, y, z), 1.0 * s, 0.55 * s, 8, 0.95 * s)
        cyl('piaskowiec', (x, y, z + 0.55 * s), 0.62 * s, h - 1.05 * s, 8, 0.5 * s)
        cyl('piaskowiec2', (x, y, z + h - 0.5 * s), 0.55 * s, 0.5 * s, 8, 0.95 * s)
        glyph((x, y - 0.6 * s, z + h * 0.5), *FRONT, kind=int(x * 7 + y) % 8, s=0.55 * s, m='rzezba')
    zb = z + h
    cyl('braz', (x, y, zb - 0.3 * s), 0.85 * s, 0.95 * s, 8, 1.6 * s)
    hull('braz', [(1.75 * s * math.cos(a) + x, 1.75 * s * math.sin(a) + y, zb + dz) for a in [2 * math.pi * (i + 0.5) / 8 for i in range(8)]
                  for dz in (0.55 * s, 0.75 * s)])
    cyl('zar', (x, y, zb + 0.35 * s), 1.4 * s, 0.35 * s, 8, 1.05 * s)
    for k in range(4):
        a = k * 1.7
        blob('wegiel' if k % 2 else 'zar', (x + 0.6 * s * math.cos(a), y + 0.6 * s * math.sin(a), zb + 0.8 * s), (0.35 * s, 0.3 * s, 0.22 * s), 400 + k + int(x), 6)
    flame((x, y, zb + 0.75 * s), 1.15 * s)
    flame((x + 0.45 * s, y - 0.3 * s, zb + 0.7 * s), 0.7 * s)
    LIGHTS.append((tuple(XF @ Vector((x, y, zb + 2.6 * s))), energy * s * s, (1.0, 0.55, 0.25)))


def braziers():
    global G
    G = 'paleniska'
    for sx in (-1, 1):
        brazier((sx * 19.0, -7.5, PAVE), 3.2)
        brazier((sx * 19.0, 7.0, PAVE), 3.2)
        brazier((sx * 6.2, 16.4, 1.2), 2.4, 0.85, 360)
        brazier((sx * 13.6, AV_RAMP - 2.6, 0.0), 2.8, 0.9, 380, tripod=True)
    brazier((0.0, 40.0, 25.04), 1.0, 1.7, 520)     # beacon on the crown of the great tomb


# ---------------------------------------------------------------- the great tomb
def lying_beast(eyes='zar'):
    """Lying guardian beast on a plinth (local, facing -Y, origin plinth bottom)."""
    boxr('piaskowiec2', -2.7, 2.7, -4.8, 4.8, 0, 1.4)
    boxr('piaskowiec', -2.9, 2.9, -5.0, 5.0, 1.4, 1.8)
    glyph_row((0, -4.82, 0.72), *FRONT, kinds=[2, 7, 2], s=0.85, step=1.6)
    z = 1.8

    def sec(y, hw, top):
        return [(sx * hw, y, z) for sx in (-1, 1)] + [(sx * hw, y, top - 0.6) for sx in (-1, 1)] + [(sx * hw * 0.6, y, top) for sx in (-1, 1)]

    hull('piaskowiec', sec(4.4, 1.5, z + 2.9) + sec(1.5, 1.35, z + 2.5) + sec(-1.6, 1.55, z + 3.4) + sec(-2.6, 1.3, z + 3.2))
    for sx in (-1, 1):
        blob('piaskowiec2', (sx * 1.45, 3.0, z + 1.35), (0.65, 1.7, 1.3), 50 + sx, 10)
        hull('piaskowiec', [(sx * 1.0 + dx, -1.6, z) for dx in (-0.45, 0.45)] + [(sx * 1.0 + dx, -1.6, z + 1.5) for dx in (-0.45, 0.45)]
             + [(sx * 1.0 + dx, -4.3, z) for dx in (-0.42, 0.42)] + [(sx * 1.0 + dx, -4.3, z + 0.8) for dx in (-0.42, 0.42)])
        boxr('piaskowiec2', sx * 1.0 - 0.6, sx * 1.0 + 0.6, -4.9, -4.0, z, z + 0.7)
        for k in (-1, 0, 1):
            boxr('rzezba', sx * 1.0 + k * 0.32 - 0.05, sx * 1.0 + k * 0.32 + 0.05, -4.93, -4.88, z + 0.05, z + 0.55)
    hull('piaskowiec', [(sx * 1.1, y, z + 2.6) for sx in (-1, 1) for y in (-1.2, -2.7)] + [(sx * 0.8, y, z + 4.6) for sx in (-1, 1) for y in (-2.2, -3.4)])
    hull('piaskowiec2', [(sx * 1.25, y, z + 3.0) for sx in (-1, 1) for y in (-2.0, -0.9)] + [(sx * 0.8, y, z + 5.9) for sx in (-1, 1) for y in (-2.2, -1.3)])
    with place((0, -3.0, z + 4.3)):
        drake_head(1.35, eyes)
    for k in range(4):
        y = 0.2 + k * 1.05
        hull('piaskowiec2', [(sx * 0.12, y + dy, z + 2.6 - k * 0.12) for sx in (-1, 1) for dy in (-0.45, 0.45)] + [(0, y + 0.25, z + 3.4 - k * 0.15)])
    pts = [V(1.3, 4.4, z + 0.5), V(2.15, 3.2, z + 0.4), V(2.3, 0.8, z + 0.35), V(2.05, -1.6, z + 0.3)]
    for a, b, r1, r2 in zip(pts, pts[1:], (0.48, 0.36, 0.25), (0.36, 0.25, 0.12)):
        limb('piaskowiec2', a, b, r1, r2, 6)


def niche(x, y, z0, z1, face, w=2.4):
    """Tall dark niche with a pilaster frame on a wall facing `face` ('-y', '-x', '+x')."""
    if face == '-y':
        boxr('czern', x - w / 2, x + w / 2, y - 0.12, y, z0, z1)
        for sx in (-1, 1):
            boxr('piaskowiec2', x + sx * (w / 2 + 0.3) - 0.3, x + sx * (w / 2 + 0.3) + 0.3, y - 0.35, y, z0 - 0.2, z1 + 0.2)
        boxr('piaskowiec2', x - w / 2 - 0.7, x + w / 2 + 0.7, y - 0.4, y, z1, z1 + 0.8)
        boxr('sadza', x - 0.5, x + 0.4, y - 0.05, y + 0.0, z1 + 0.8, z1 + 3.2)
    else:
        sgn = -1 if face == '-x' else 1
        boxr('czern', min(x, x + sgn * 0.12), max(x, x + sgn * 0.12), y - w / 2, y + w / 2, z0, z1)
        for sy in (-1, 1):
            boxr('piaskowiec2', min(x, x + sgn * 0.35), max(x, x + sgn * 0.35), y + sy * (w / 2 + 0.3) - 0.3, y + sy * (w / 2 + 0.3) + 0.3, z0 - 0.2, z1 + 0.2)
        boxr('piaskowiec2', min(x, x + sgn * 0.4), max(x, x + sgn * 0.4), y - w / 2 - 0.7, y + w / 2 + 0.7, z1, z1 + 0.8)


def great_tomb():
    global G
    G = 'grobowiec'
    rr = random.Random(41)
    # podium and its front steps
    boxr('piaskowiec2', -24, 24, 12, 56, 0, 1.2)
    boxr('piaskowiec', -24.3, 24.3, 11.7, 56.3, 1.0, 1.35)
    for i in range(3):
        boxr('piaskowiec' if i % 2 else 'piaskowiec2', -10, 10, 10 + i * 0.67, 12, 0, 0.4 * (i + 1))
    # tier 1 with coursing, niches and soot
    boxr('piaskowiec', -19, 19, 22, 54, 1.2, 11)
    boxr('piaskowiec2', -19.3, 19.3, 21.7, 54.3, 1.2, 2.3)
    boxr('piaskowiec2', -19.6, 19.6, 21.4, 54.6, 10.2, 11.0)
    boxr('piaskowiec', -19.4, 19.4, 21.6, 54.4, 11.0, 11.3)
    for z in (4.2, 6.6, 8.6):
        for x0, x1 in ((-19.05, -8.6), (8.6, 19.05)):
            boxr('piaskowiec2', x0, x1, 21.93, 22.0, z, z + 0.14)
        for sx in (-1, 1):
            boxr('piaskowiec2', sx * 19.0 - 0.07, sx * 19.0 + 0.07, 22.0, 54.0, z, z + 0.14)
    for x in (-15.5, -11.2, 11.2, 15.5):
        niche(x, 21.98, 3.0, 8.0, '-y', 2.2)
    for sx in (-1, 1):
        for y in (29.0, 38.0, 47.0):
            niche(sx * 19.0, y, 3.0, 8.0, '+x' if sx > 0 else '-x', 2.4)
    # tier 2, its front-west corner collapsed
    boxr('piaskowiec', -6, 14, 27, 51, 11.3, 17.5)
    boxr('piaskowiec', -14, -6, 33, 51, 11.3, 17.5)
    jagged_top('piaskowiec', 3.0, 3.0, 11.3, 11.8, 13.6, 7, -11.0, 30.0)
    jagged_top('piaskowiec2', 1.0, 3.0, 11.3, 13.5, 16.0, 8, -7.0, 30.0)
    boxr('piaskowiec2', -6.0, 14.6, 26.4, 27.0, 16.8, 17.54)
    boxr('piaskowiec2', 14.0, 14.6, 26.4, 51.6, 16.8, 17.54)
    boxr('piaskowiec2', -14.6, -14.0, 33.0, 51.6, 16.8, 17.54)
    boxr('piaskowiec2', -14.6, 14.6, 51.0, 51.6, 16.8, 17.54)
    boxr('piaskowiec2', -14.6, -6.0, 32.6, 33.2, 16.8, 17.54)
    with place((3.0, 26.95, 14.4)):
        glyph_row((0, 0, 0), *FRONT, kinds=[1, 0, 5, 3, 5, 0, 1], s=1.2, step=2.3)
    # tier 3 and the crown
    boxr('piaskowiec', -9, 9, 32, 48, 17.5, 22.5)
    boxr('piaskowiec2', -9.5, 9.5, 31.5, 48.5, 21.8, 22.54)
    with place((0, 31.95, 19.6)):
        glyph_row((0, 0, 0), *FRONT, kinds=[2, 7, 2], s=1.3, step=3.0)
    boxr('piaskowiec2', -4.5, 4.5, 36, 44, 22.5, 25.0)
    boxr('piaskowiec', -5.0, 5.0, 35.5, 44.5, 24.4, 25.04)
    # pylon portal: battered jambs, top block, cornice
    for sx in (-1, 1):
        hull('piaskowiec', [(sx * 3.6, y, 1.2) for y in (19.2, 22.2)] + [(sx * 8.6, y, 1.2) for y in (19.2, 22.2)]
             + [(sx * 3.6, y, 14.5) for y in (19.8, 22.2)] + [(sx * 7.3, y, 14.5) for y in (19.8, 22.2)])
        boxr('sadza', sx * 3.6 - (0.04 if sx > 0 else -0.04), sx * 3.6, 19.5, 21.0, 1.2, 9.3)
    hull('piaskowiec', [(sx * 3.7, y, 9.2) for sx in (-1, 1) for y in (19.45, 22.2)] + [(sx * 3.7, y, 14.5) for sx in (-1, 1) for y in (19.8, 22.2)])
    boxr('piaskowiec2', -8.0, 8.0, 19.3, 22.6, 14.5, 15.6)
    boxr('piaskowiec', -8.4, 8.4, 19.0, 22.8, 15.6, 16.2)
    boxr('rzezba', -7.0, 7.0, 19.25, 19.32, 14.9, 15.2)
    boxr('piaskowiec2', -4.6, 4.6, 19.1, 19.6, 9.2, 10.6)          # lintel
    with place((0, 19.08, 9.9)):
        glyph_row((0, 0, 0), *FRONT, kinds=[1, 1, 1], s=0.9, step=2.4)
    with place((0, 19.55, 12.3)):
        glyph_row((0, 0, 0), *FRONT, kinds=[2, 7, 2], s=1.5, step=2.6)
    for sx in (-1, 1):
        with place((sx * 6.0, 19.35, 7.5), rx=-0.045):
            for k, kd in enumerate((0, 4, 6) if sx < 0 else (3, 5, 0)):
                glyph((0, 0, -k * 2.0), *FRONT, kind=kd, s=1.1)
        boxr('sadza', sx * 6.0 - 0.6, sx * 6.0 + 0.5, 19.38, 19.42, 9.5, 13.5)
    # the sealed basalt door with its cold seal-ring; robbers chipped its corner
    boxr('bazalt', -3.6, 3.6, 20.9, 21.6, 1.2, 9.2)
    for r, k in ((1.55, 14), (0.95, 10), (0.4, 6)):
        for i in range(k):
            a0, a1 = 2 * math.pi * i / k, 2 * math.pi * (i + 1) / k
            beam('tur', (r * math.cos(a0), 20.86, 5.6 + r * math.sin(a0)), (r * math.cos(a1), 20.86, 5.6 + r * math.sin(a1)), 0.16, 0.16)
    glyph((0, 20.88, 3.2), *FRONT, kind=2, s=1.3)
    glyph_row((0, 20.88, 8.1), *FRONT, kinds=[0, 7, 0], s=0.6, step=1.6)
    hull('czern', [(2.4, 20.86, 1.2), (3.62, 20.86, 1.2), (3.62, 20.86, 2.7), (3.62, 21.3, 1.2), (2.9, 21.2, 1.2), (3.62, 21.2, 2.2)])
    for k in range(4):
        beam('rzezba', (1.8 + k * 0.3, 20.85, 1.6 + k * 0.5), (2.1 + k * 0.3, 20.85, 2.0 + k * 0.5), 0.08, 0.08)
    beam('metal', (1.8, 17.0, 1.32), (4.2, 18.4, 1.32), 0.16, 0.16)                # a dropped crowbar
    # the lying guardian beasts flanking the steps
    for sx in (-1, 1):
        with place((sx * 14.0, 17.0, 1.2)):
            lying_beast('zar')
    # rubble of the collapsed corner down the front
    for k in range(16):
        if k < 7:
            x, y, z = rr.uniform(-14, -6), rr.uniform(22.8, 26.5), 11.8
        else:
            x, y, z = rr.uniform(-23, -18), rr.uniform(13, 21.5), 1.7
        box('piaskowiec' if k % 3 else 'piaskowiec2', (x, y, z), (rr.uniform(1.2, 2.6), rr.uniform(1.0, 2.0), rr.uniform(0.8, 1.5)),
            (rr.uniform(-0.4, 0.4), rr.uniform(-0.4, 0.4), rr.uniform(0, 3)))
    for k in range(5):
        rock('piaskowiec2', (-25.5 - rr.uniform(0, 2), 14 + k * 2.5, 0.4), (1.4, 1.1, 0.8), 900 + k, 9)


# ---------------------------------------------------------------- smaller mausoleums
def mausoleum(W, D, broken, seed):
    rr = random.Random(seed)
    hw, hd = W / 2, D / 2
    boxr('piaskowiec2', -hw - 1.2, hw + 1.2, -hd - 1.2, hd + 1.2, 0, 0.8)
    if broken:
        # the right half has caved in: a jagged stump of wall and a spill of blocks
        boxr('piaskowiec', -hw, 3.6, -hd, hd, 0.8, 8.0)
        for z in (2.8, 4.6, 6.2):
            boxr('piaskowiec2', -hw - 0.06, 3.6, -hd - 0.06, hd + 0.06, z, z + 0.12)
        jagged_top('piaskowiec', (hw - 3.6) / 2, hd, 0.8, 2.4, 5.6, seed, (hw + 3.6) / 2, 0.0)
        boxr('piaskowiec2', -hw - 0.5, 3.6, -hd - 0.5, hd + 0.5, 7.4, 8.2)
        jagged_top('piaskowiec', hw / 2 - 1.2, hd - 2.6, 8.2, 8.8, 11.0, seed + 1, -hw / 2, 0.6)
        for k in range(16):
            x = rr.uniform(2.0, hw + 6.0)
            box('piaskowiec' if k % 2 else 'piaskowiec2', (x, rr.uniform(-hd - 1, hd + 1), rr.uniform(0.6, 1.2) + max(0.0, (hw - x) * 0.5)),
                (rr.uniform(1.3, 2.6), rr.uniform(1.0, 2.0), rr.uniform(0.8, 1.6)), (rr.uniform(-0.5, 0.5), rr.uniform(-0.5, 0.5), rr.uniform(0, 3)))
    else:
        boxr('piaskowiec', -hw, hw, -hd, hd, 0.8, 8.0)
        for z in (2.8, 4.6, 6.2):
            boxr('piaskowiec2', -hw - 0.06, hw + 0.06, -hd - 0.06, hd + 0.06, z, z + 0.12)
        boxr('piaskowiec2', -hw - 0.5, hw + 0.5, -hd - 0.5, hd + 0.5, 7.4, 8.2)
        boxr('piaskowiec', -hw + 2.5, hw - 2.5, -hd + 2.5, hd - 2.5, 8.2, 12.4)
        boxr('piaskowiec2', -hw + 2.1, hw - 2.1, -hd + 2.1, hd - 2.1, 11.8, 12.5)
        hull('piaskowiec', [(sx * (hw - 4.2), sy * (hd - 4.2), 12.5) for sx in (-1, 1) for sy in (-1, 1)] + [(0, 0, 16.0)])
        with place((0, -hd + 2.45, 10.3)):
            glyph_row((0, 0, 0), *FRONT, kinds=[seed, seed + 3, seed + 6], s=1.1, step=2.2)
    # portal and dark doorway
    for sx in (-1, 1):
        hull('piaskowiec2', [(sx * 1.9, y, 0.8) for y in (-hd - 1.1, -hd + 0.1)] + [(sx * 3.5, y, 0.8) for y in (-hd - 1.1, -hd + 0.1)]
             + [(sx * 1.9, y, 7.2) for y in (-hd - 0.8, -hd + 0.1)] + [(sx * 3.1, y, 7.2) for y in (-hd - 0.8, -hd + 0.1)])
        boxr('sadza', sx * 1.9 - (0.04 if sx > 0 else -0.04), sx * 1.9, -hd - 1.0, -hd, 0.8, 6.0)
    boxr('piaskowiec', -3.9, 3.9, -hd - 1.25, -hd + 0.1, 6.0, 7.6)
    glyph_row((0, -hd - 1.27, 6.8), *FRONT, kinds=[seed + 1, seed + 4], s=0.75, step=2.6)
    boxr('czern', -1.9, 1.9, -hd - 0.05, -hd + 0.02, 0.8, 6.0)
    boxr('czern', -1.9, 1.9, -hd - 1.0, -hd, 0.79, 0.82)
    for i in range(2):
        boxr('piaskowiec2' if i else 'piaskowiec', -3.2, 3.2, -hd - 3.3 + i * 1.0, -hd - 1.2, 0, 0.4 * (i + 1))
    # the door slab lies broken in front
    box('bazalt2', (-1.6, -hd - 5.2, 0.35), (3.0, 2.8, 0.7), (0.05, -0.12, 0.3))
    box('bazalt2', (1.5, -hd - 5.8, 0.5), (2.2, 2.8, 0.7), (0.0, 0.35, -0.4))
    # side walls: niches
    for sx in (-1, 1):
        niche(sx * hw, 0.0, 2.6, 6.2, '+x' if sx > 0 else '-x', 1.8)
    return hd


TOMBS = [(-50.0, 30.0, math.pi / 2, 16, 14, False, 1), (50.0, 32.0, -math.pi / 2, 16, 14, False, 2),
         (-46.0, -44.0, math.pi / 2, 15, 13, True, 3)]


def mausoleums():
    global G
    for i, (x, y, rz, W, D, broken, seed) in enumerate(TOMBS):
        G = ('mauzoleum_z', 'mauzoleum_w', 'mauzoleum_pd')[i]
        with place((x, y, 0), rz=rz):
            hd = mausoleum(W, D, broken, seed)
            urn((-4.4, -hd - 2.0, 0.0), 0.9, m='alabaster', seed=seed)
            urn((4.6, -hd - 1.6, 0.0), 0.8, m='dzban', seed=seed + 10, broken=broken)
            if not broken:
                urn((5.6, -hd - 3.0, 0.4), 0.85, rot=(math.pi / 2 - 0.1, 0, 0.6), m='dzban', seed=seed + 20)


# ---------------------------------------------------------------- obelisks
def obelisk(c, h, w, rz=0.0, rx=0.0, ry=0.0, sink=1.5, seed=0, m='piaskowiec', gm='rzezba', cap='sadza', faces=2, base=False):
    z1 = 0.88 * h
    with place(c, rz=rz, rx=rx, ry=ry):
        if base:
            boxr('piaskowiec2', -w * 0.95, w * 0.95, -w * 0.95, w * 0.95, -0.4, 1.0)
            boxr(m if m != 'bazalt' else 'bazalt2', -w * 0.75, w * 0.75, -w * 0.75, w * 0.75, 1.0, 1.6)
        hull(m, [(sx * w / 2, sy * w / 2, -sink) for sx in (-1, 1) for sy in (-1, 1)]
             + [(sx * w * 0.33, sy * w * 0.33, z1) for sx in (-1, 1) for sy in (-1, 1)])
        hull(cap, [(sx * w * 0.35, sy * w * 0.35, z1 - 0.05) for sx in (-1, 1) for sy in (-1, 1)] + [(0, 0, h)])

        def hw(z):
            return w / 2 + (w * 0.33 - w / 2) * (z + sink) / (z1 + sink)

        z = 2.2 if base else 1.0
        k = seed
        while z < z1 - 1.4:
            s = hw(z) * 1.35
            glyph((0, -hw(z) - 0.02, z), *FRONT, kind=k, s=s, m=gm)
            if faces > 1:
                glyph((hw(z) + 0.02, 0, z), (0, 1, 0), (0, 0, 1), (1, 0, 0), kind=k + 3, s=s, m=gm)
            z += s * 1.25
            k += 1


def obelisks():
    global G
    G = 'obeliski'
    obelisk((-18.5, -79.0, 0.0), 16.0, 2.8, rz=0.05, seed=0, m='bazalt', gm='piaskowiec3', cap='braz', base=True)
    # its partner snapped: the stump on its base, the top lying in the ash
    with place((18.5, -79.0, 0.0), rz=-0.04):
        boxr('piaskowiec2', -2.66, 2.66, -2.66, 2.66, -0.4, 1.0)
        boxr('bazalt2', -2.1, 2.1, -2.1, 2.1, 1.0, 1.6)
        hull('bazalt', [(sx * 1.4, sy * 1.4, 1.6) for sx in (-1, 1) for sy in (-1, 1)]
             + [(-1.3, -1.3, 6.8), (1.3, -1.3, 5.2), (1.3, 1.3, 4.6), (-1.3, 1.3, 6.2), (0, -1.3, 6.1), (1.3, 0, 4.9)])
        glyph((0, -1.42, 3.0), *FRONT, kind=4, s=1.8, m='piaskowiec3')
        glyph((0, -1.38, 5.0), *FRONT, kind=2, s=1.6, m='piaskowiec3')
    obelisk((27.0, -70.0, 1.25), 9.0, 2.4, rz=1.9, rx=0.0, ry=math.pi / 2 - 0.08, sink=0.0, seed=3, m='bazalt', gm='piaskowiec3', cap='braz', faces=1)
    for sx in (-1, 1):    # a tall basalt pair on the front corners of the tomb podium
        obelisk((sx * 21.0, 15.5, 1.2), 19.0, 2.6, rz=sx * 0.02, sink=0.0, seed=1 + (sx > 0) * 3, m='bazalt', gm='piaskowiec3', cap='braz', base=True)
    obelisk((36.0, 57.0, 0.0), 14.0, 2.6, rz=0.6, rx=0.22, ry=0.1, sink=2.5, seed=2)
    obelisk((-35.0, 58.0, 0.0), 12.5, 2.4, rz=-0.3, rx=-0.12, ry=-0.26, sink=2.5, seed=5, m='bazalt', gm='piaskowiec3', cap='braz')
    obelisk((-61.0, -12.0, 0.0), 11.0, 2.2, rz=0.9, rx=0.08, ry=0.3, sink=2.0, seed=4)
    obelisk((62.0, -8.0, 0.0), 10.0, 2.2, rz=-0.6, rx=-0.15, ry=-0.12, sink=3.0, seed=6)


# ---------------------------------------------------------------- urns
def urn(c, s=1.0, rot=(0, 0, 0), m='dzban', broken=False, seed=0):
    M = mtx(c, rot)
    rr = random.Random(seed)
    lid = 'piaskowiec2' if m == 'alabaster' else 'dzban2'
    prof = [(0, 0.42), (0.25, 0.7), (0.9, 0.86), (1.6, 0.78), (2.1, 0.52), (2.3, 0.5), (2.45, 0.62)]
    n = 7
    rings = [[(r * s * math.cos(2 * math.pi * (i + 0.5) / n), r * s * math.sin(2 * math.pi * (i + 0.5) / n), z * s) for i in range(n)]
             for z, r in prof]
    if broken:
        top = [(p[0], p[1], s * rr.uniform(0.8, 1.6)) for p in rings[2]]
        hull(m, rings[0] + rings[1] + top, M)
        hull('dzban_c', [(p[0] * 0.9, p[1] * 0.9, p[2] + 0.02) for p in rings[1]], M)
        for k in range(3):
            a = rr.uniform(0, 6.28)
            d = rr.uniform(1.2, 2.2) * s
            sh = Vector(c) + Vector((math.cos(a) * d, math.sin(a) * d, 0.02))
            hull(m, [(sh.x + rr.uniform(-0.4, 0.4) * s, sh.y + rr.uniform(-0.4, 0.4) * s, sh.z + rr.uniform(0, 0.15)) for _ in range(5)])
        return
    hull(m, [p for r_ in rings[0:3] for p in r_], M)
    hull(m, [p for r_ in rings[2:5] for p in r_], M)
    hull(lid, rings[4] + rings[5] + rings[6], M)
    hull(lid, rings[6] + [(0, 0, 3.05 * s)], M)
    if m != 'alabaster':
        hull('rzezba', [(r * 1.02 * s * math.cos(2 * math.pi * (i + 0.5) / n), r * 1.02 * s * math.sin(2 * math.pi * (i + 0.5) / n), z * s)
                        for i in range(n) for z, r in ((1.15, 0.85), (1.3, 0.84))], M)


def urns():
    global G
    G = 'urny'
    rr = random.Random(61)
    spots = [(-21.5, 13.0), (-20.0, 14.6), (21.0, 13.5), (22.4, 15.0), (-26.0, -11.5), (25.5, 11.5), (-9.0, -12.0),
             (12.5, -13.0), (-33.0, 22.0), (-34.5, 24.0), (34.0, 26.0), (35.0, 36.0), (-36.0, -36.0), (-31.0, -50.0),
             (-5.5, -57.0), (6.5, -42.0), (-6.5, -33.0), (14.0, -63.0), (-14.0, -64.0), (28.0, 46.0), (-27.0, 44.0),
             (5.0, 9.0), (-23.0, 52.0), (23.0, 54.0)]
    for i, (x, y) in enumerate(spots):
        z = FLOOR if (abs(x) < AVX and AV_S < y < AV_N) else (1.2 if (abs(x) < 24 and 12 < y < 56) else 0.0)
        if abs(x) < AVX and y < AV_S:
            z = -(y - AV_RAMP) / (AV_S - AV_RAMP) * (-FLOOR)
        if abs(x) < FC_X and -FC_Y < y < FC_Y:
            z = PAVE
        m = 'alabaster' if i % 3 == 0 else 'dzban'
        s = rr.uniform(0.75, 1.0)
        k = rr.random()
        if k < 0.3:
            urn((x, y, z), s, m=m, broken=True, seed=i)
        elif k < 0.5:
            urn((x, y, z + 0.62 * s), s, rot=(math.pi / 2 - 0.12, 0, rr.uniform(0, 6.28)), m=m, seed=i)
        else:
            urn((x, y, z), s, rot=(0, 0, rr.uniform(0, 6.28)), m=m, seed=i)


# ---------------------------------------------------------------- the grave-robbers' dig
DIG = (40.0, -46.0, 0.35)


def loop(r, z, n, seed, jit=0.08):
    rr = random.Random(seed)
    return [(r * (1 + rr.uniform(-jit, jit)) * math.cos(2 * math.pi * i / n), r * (1 + rr.uniform(-jit, jit)) * math.sin(2 * math.pi * i / n), z)
            for i in range(n)]


def dig():
    global G
    G = 'wykop'
    with place((DIG[0], DIG[1], 0.0), rz=DIG[2]):
        n = 14
        cyl('czern', (0, 0, 0.0), 3.75, 0.06, 14)
        strip('ziemia', loop(5.0, 1.0, n, 1), loop(3.65, 0.05, n, 2, 0.03))
        strip('ziemia2', loop(7.4, -0.1, n, 3), loop(5.0, 1.0, n, 1))
        # the top of a buried tomb lintel the robbers dug down to
        boxr('piaskowiec2', -2.8, 2.8, 1.5, 3.4, -0.2, 0.9)
        glyph_row((0, 1.48, 0.45), *FRONT, kinds=[0, 2, 0], s=0.55, step=1.5)
        blob('ziemia2', (6.8, 3.2, 0.2), (3.2, 2.3, 1.7), 11, 12)
        blob('ziemia', (4.8, 6.2, 0.1), (2.4, 1.8, 1.2), 12, 10)
        blob('ziemia2', (-6.6, 2.6, 0.0), (2.2, 1.6, 1.0), 13, 10)
        # pole tripod hoist with a rope and a basket
        apex = V(0.2, 0.0, 7.4)
        for k in range(3):
            a = math.pi / 2 + k * 2 * math.pi / 3 + 0.2
            limb('drewno', (5.6 * math.cos(a), 5.6 * math.sin(a), 0.0), apex + V(0.25 * math.cos(a), 0.25 * math.sin(a), 0.2), 0.2, 0.15, 5)
        cyl('metal', (apex.x, apex.y - 0.25, apex.z - 0.35), 0.4, 0.5, 8, None, (math.pi / 2, 0, 0))
        beam('lina', (0.2, 0.0, 7.0), (0.2, 0.0, 2.6), 0.08)
        cyl('belki', (0.2, 0.0, 1.4), 0.65, 1.2, 7, 0.8)
        beam('lina', apex + V(0, 0, -0.2), (6.0, -4.8, 0.9), 0.08)
        limb('belki', (6.0, -4.8, -0.2), (6.1, -4.9, 1.3), 0.16, 0.12, 5)
        # a ladder leaning out of the pit
        a, b = V(-1.6, -0.9, 0.0), V(-4.4, -2.1, 4.6)
        d = (b - a).normalized()
        side = V(-d.y, d.x, 0).normalized() * 0.5
        for sg in (-1, 1):
            beam('drewno', a + side * sg - d * 0.6, b + side * sg, 0.18)
        L = (b - a).length
        t = 0.4
        while t < L - 0.2:
            p = a + d * t
            beam('belki', p - side * 1.05, p + side * 1.05, 0.12)
            t += 0.62
        # shovel stuck in the spoil heap, a pick lying flat, rope coils
        limb('drewno', (4.9, 6.6, 1.0), (5.6, 7.7, 4.4), 0.1, 0.09, 5)
        cyl('belki', (5.6, 7.7, 4.4), 0.16, 0.3, 5)
        hull('metal', [(4.9 + dx, 6.6 + dy, 1.2 + dz) for dx, dy, dz in ((-0.45, 0.1, 0.0), (0.45, -0.1, 0.0), (-0.4, 0.15, -1.0),
                                                                          (0.4, -0.05, -1.0), (0.0, 0.05, -1.4), (0.0, 0.2, -0.5))])
        beam('drewno', (-5.6, 5.2, 0.14), (-3.3, 6.8, 0.14), 0.16)
        pd = V(-3.3, 6.8, 0.0) - V(-5.6, 5.2, 0.0)
        pd.normalize()
        ps = V(-pd.y, pd.x, 0)
        hp = V(-3.3, 6.8, 0.18)
        beam('metal', hp, hp + ps * 1.1 - pd * 0.25, 0.14, 0.2)
        beam('metal', hp, hp - ps * 1.0 - pd * 0.15, 0.14, 0.2)
        for k in range(2):
            for i in range(8):
                a0, a1 = 2 * math.pi * i / 8, 2 * math.pi * (i + 1) / 8
                beam('lina', (-4.8 + 0.7 * math.cos(a0), -2.6 + 0.7 * math.sin(a0), 0.12 + k * 0.17),
                     (-4.8 + 0.7 * math.cos(a1), -2.6 + 0.7 * math.sin(a1), 0.12 + k * 0.17), 0.16)
        # crate with the lantern, sacks
        crate((-4.6, -5.4, 1.2), 2.4, rz=0.4)
        lantern((-4.6, -5.4, 2.4 + 0.42), 0.85)
        crate((-6.7, -4.2, 0.9), 1.8, rz=1.1)
        sack((-2.6, -6.6, 0.0), 1.0, seed=1)
        sack((-7.4, -6.6, 0.0), 0.9, (0.3, 0.2, 0.0), seed=2)
        # what they dragged out: urns on a sheet, a cracked sarcophagus lid
        box('plotno2', (3.2, -6.6, 0.04), (4.6, 2.8, 0.08), (0, 0, 0.12))
        urn((2.0, -6.4, 0.08), 0.75, m='alabaster', seed=71)
        urn((3.4, -6.2, 0.08), 0.8, m='dzban', seed=72)
        urn((4.6, -7.2, 0.55), 0.7, rot=(math.pi / 2, 0, 0.8), m='alabaster', seed=73)
        with place((9.6, -2.5, 0.0), rz=0.6):
            box('piaskowiec3', (0, 0, 0.45), (2.8, 6.4, 0.9), (0.0, 0.08, 0.0))
            glyph_row((0, -3.22, 0.45), *FRONT, kinds=[4], s=0.6, step=1)
            boxr('czern', -0.04, 0.04, -3.25, 3.25, 0.88, 0.98)


# ---------------------------------------------------------------- dunes and rubble
def dunes():
    global G
    G = 'wydmy'
    rr = random.Random(81)
    D = [((0.0, 64.0), 34, 8, 4.5, 0.0), ((-44.0, 52.0), 18, 7, 3.6, 0.4), ((44.0, 54.0), 18, 8, 3.8, -0.3),
         ((-64.0, -28.0), 12, 7, 3.0, 1.4), ((64.0, -30.0), 10, 7, 2.8, -1.3), ((-58.0, -66.0), 16, 8, 3.2, 0.6),
         ((56.0, -70.0), 14, 7, 3.0, -0.5), ((-17.0, -42.0), 8, 3.2, 1.4, 1.57), ((17.5, -28.0), 9, 3.0, 1.3, -1.57),
         ((-26.0, 38.0), 7, 4, 2.4, 1.2), ((27.0, 40.0), 8, 4, 2.6, -1.1), ((36.0, 57.0), 6, 4.5, 3.0, 0.6),
         ((-35.0, 58.0), 6, 4.5, 2.8, -0.3), ((-61.0, -12.0), 5.5, 4, 2.4, 0.9), ((62.0, -8.0), 5, 4, 2.6, -0.6),
         ((28.0, -69.5), 6, 3.0, 1.3, 1.9), ((-58.0, 30.0), 6, 6, 2.6, 1.6), ((58.0, 32.0), 6, 7, 2.6, -1.5),
         ((-54.0, -36.0), 7, 4, 2.2, 1.0), ((0.0, 50.0), 14, 4, 3.0, 0.0)]
    for i, ((x, y), L, W, h, rz) in enumerate(D):
        ash_drift((x, y, 0.0), L * 1.1, W * 1.15, h * 0.6, rz, 500 + i, ('popiol2', 'popiol4', 'popiol2', 'popiol')[i % 4])


def rubble():
    global G
    G = 'gruz'
    rr = random.Random(91)
    for k in range(26):
        a = rr.uniform(0, 6.28)
        x, y = rr.uniform(-62, 62), rr.uniform(-66, 60)
        if abs(x) < 30 and -16 < y < 58:
            continue
        if abs(x) < 13 and y < -10:
            continue
        if math.hypot(x - DIG[0], y - DIG[1]) < 9:
            continue
        if any(math.hypot(x - tx, y - ty) < 11 for tx, ty, *_ in TOMBS):
            continue
        if rr.random() < 0.55:
            box('piaskowiec' if k % 2 else 'piaskowiec2', (x, y, 0.4), (rr.uniform(1.4, 2.8), rr.uniform(1.0, 2.0), rr.uniform(0.9, 1.5)),
                (rr.uniform(-0.3, 0.3), rr.uniform(-0.3, 0.3), a))
        else:
            rock('bazalt' if k % 3 == 0 else 'piaskowiec2', (x, y, 0.3), (rr.uniform(1.2, 2.4), rr.uniform(1.0, 2.0), rr.uniform(0.8, 1.4)), 950 + k, 9, flat=0.3)
    for k in range(5):
        thorn_bush((rr.uniform(-60, 60), rr.uniform(-60, -30) if k % 2 else rr.uniform(40, 60), 0.0), rr.uniform(0.8, 1.1), 970 + k)


# ---------------------------------------------------------------- render-only context
FIGS = [(-5.0, -3.0, PAVE, 2.3), (2.5, -40.0, FLOOR, 0.2), (33.5, -40.0, 0.0, 3.6)]


def context_scene():
    global G
    G = 'ctx'
    rr = random.Random(9)
    # ground with the avenue cut open
    HX, Y0, Y1 = AVX + AVT, AV_RAMP, -10.0
    E = 900
    for x0, x1, y0, y1 in ((-E, E, Y1, E), (-E, E, -E, Y0), (-E, -HX, Y0, Y1), (HX, E, Y0, Y1)):
        poly('c_ash', [(x0, y0, 0), (x1, y0, 0), (x1, y1, 0), (x0, y1, 0)])
    # the old approach road from the south (worn trail)
    poly('c_trail', [(-8, -300, 0.03), (8, -300, 0.03), (9, AV_RAMP, 0.03), (-9, AV_RAMP, 0.03)])
    k = 0
    while k < 40:
        a = rr.uniform(0, 2 * math.pi)
        d = rr.uniform(95, 230)
        x, y = math.cos(a) * d * 1.1, math.sin(a) * d
        if y < -70 and abs(x) < 30:
            continue
        ash_drift((x, y, 0), rr.uniform(25, 50), rr.uniform(9, 16), rr.uniform(3, 7), rr.uniform(0, 3), 3000 + k,
                  'c_ash2' if k % 2 else 'c_ash3')
        k += 1
    k = 0
    while k < 18:
        a = rr.uniform(0.2, math.pi - 0.2)
        d = rr.uniform(120, 260)
        x, y = math.cos(a) * d * 1.3, math.sin(a) * d
        rock('c_rock' if k % 2 else 'c_rock2', (x, y, 2), (rr.uniform(8, 16), rr.uniform(6, 12), rr.uniform(6, 15)), 3100 + k, 11, flat=0.3)
        k += 1
    for k in range(14):  # dead charred trees in the distance
        a = rr.uniform(0, 6.28)
        d = rr.uniform(85, 160)
        x, y = math.cos(a) * d, math.sin(a) * d
        if y < -70 and abs(x) < 30:
            continue
        limb('c_dead', (x, y, -0.5), (x + rr.uniform(-1, 1), y + rr.uniform(-1, 1), 9), 0.8, 0.3, 5)
        for j in range(3):
            aa = rr.uniform(0, 6.28)
            limb('c_dead', (x, y, 5 + j * 1.5), (x + 3 * math.cos(aa), y + 3 * math.sin(aa), 8 + j * 1.5), 0.3, 0.05, 4)
    for k in range(14):
        x = -1500 + k * 230 + rr.uniform(-60, 60)
        y = 1250 + rr.uniform(-150, 150)
        h = rr.uniform(90, 200)
        cyl('c_far' if k % 2 else 'c_far2', (x, y, -5), rr.uniform(180, 260), h, 6, 0.0, (0, 0, rr.uniform(0, 3)))
    VX, VY = 320.0, 1700.0
    cyl('c_volc', (VX, VY, -10), 520, 420, 12, 85)
    cyl('c_lava', (VX, VY, 407), 80, 4, 12, 72)
    for k in range(5):
        a = -math.pi / 2 + (k - 2) * 0.28 + rr.uniform(-0.08, 0.08)
        p0 = Vector((VX + 78 * math.cos(a), VY + 78 * math.sin(a), 404))
        p1 = Vector((VX + 330 * math.cos(a), VY + 330 * math.sin(a), 140 + rr.uniform(-30, 30)))
        beam('c_lava', p0, p1, 4.0, 10.0)
    for k in range(6):
        blob('c_smoke' if k % 2 else 'c_smoke2', (VX + k * 55 + rr.uniform(-15, 15), VY + 40 + k * 30, 470 + k * 70),
             (80 + k * 18, 70 + k * 12, 50 + k * 8), 3300 + k, 14)
    for (fx, fy, fz, frz) in FIGS:
        with place((fx, fy, fz), rz=frz):
            boxr('c_man', -0.55, -0.05, -0.3, 0.3, 0, 2.2)
            boxr('c_man', 0.05, 0.55, -0.3, 0.3, 0, 2.2)
            boxr('c_man', -0.65, 0.65, -0.38, 0.38, 2.2, 4.0)
            boxr('c_man', -1.0, -0.68, -0.3, 0.3, 2.0, 3.9)
            boxr('c_man', 0.68, 1.0, -0.3, 0.3, 2.0, 3.9)
            box('c_man', (0, 0, 4.5), (0.8, 0.8, 1.0))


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
    stops = [(0.0, '#C08A64'), (0.05, '#94706A'), (0.16, '#5A5068'), (0.4, '#2E2C48'), (1.0, '#16172A')]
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
    sun.data.energy = 2.6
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
        ((-64.0, -84.0, 58.0), (2.0, -6.0, 4.0), 24, 'PERSP'),       # (1) 3/4 game camera
        ((26.0, -140.0, 30.0), (0.0, -8.0, 6.0), 24, 'PERSP'),        # (2) approach along the old road
        ((0.0, -8.0, 300.0), (0.0, -7.9999, 0.0), 0, 'ORTHO'),         # (3) top-down footprint
        ((3.0, -100.0, 4.6), (0.0, 20.0, 9.0), 18, 'PERSP'),           # (4) player eye on the approach road
    ]
    only = [int(c) for c in arg('--shots', '1234')]
    for i, (loc, tgt, lens, kind) in enumerate(shots, 1):
        if i not in only:
            continue
        cam.location = loc
        look_at(cam, tgt)
        cam.data.type = kind
        if kind == 'ORTHO':
            cam.data.ortho_scale = 240.0
            cam.rotation_euler = (0, 0, 0)
        else:
            cam.data.lens = lens
        cam.data.clip_end = 4000
        sc.render.filepath = os.path.join(HERE, '%s_%d.png' % (VER, i))
        bpy.ops.render.render(write_still=True)
        print('RENDER', sc.render.filepath)


def main():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    avenue()
    statues()
    forecourt()
    colonnade()
    braziers()
    great_tomb()
    mausoleums()
    obelisks()
    urns()
    dig()
    dunes()
    rubble()
    sc = bpy.context.scene
    model = bpy.data.collections.new('grobowce_pustyni')
    sc.collection.children.link(model)
    objs = []
    for g in sorted(BM):
        o = build_group(g, BM[g], model)
        objs.append(o)
        print('  %-22s %6d tris  %d mats' % (o.name, tris([o]), len(o.data.materials)))
    BM.clear()
    n = tris(objs)
    ref = marker(model)
    bpy.context.view_layer.update()
    vs = [(o.matrix_world @ v.co) for o in objs for v in o.data.vertices]
    print('TRIS', n, 'OBJECTS', len(objs), 'BBOX', [round(min(v[i] for v in vs), 1) for i in range(3)],
          [round(max(v[i] for v in vs), 1) for i in range(3)])
    print('LIGHTS', [tuple(round(c, 1) for c in p) for p, _, _ in LIGHTS])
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
